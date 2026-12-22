"""The request checks of design 2.9, in this order, in one ASGI middleware, before routing:
(the connection gate of gate.py stands before all of them) peer address, connection slots (a POST takes its slot only
when its body is there: S1A-R202), Host, method and route, Origin (POST), body (POST), rate, cookie and token by the
route's access level. An answer that is not read for ANSWER_S ends its connection. Every refusal writes its audit line
(`request_refused`) before answering, inside try/finally.
Every answer carries the security headers; never an Access-Control-Allow-* header, never HSTS (CH-10)."""
from __future__ import annotations

import asyncio
import hmac
import ipaddress
import json
import logging
import re
from urllib.parse import urlsplit

from . import config as C
from . import linkproto as L

SECURITY_HEADERS = (
    (b"content-security-policy", b"default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
                                 b"connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'"),
    (b"x-frame-options", b"DENY"),
    (b"x-content-type-options", b"nosniff"),
    (b"referrer-policy", b"no-referrer"),
    (b"cache-control", b"no-store"),
    (b"cross-origin-opener-policy", b"same-origin"),
    (b"cross-origin-resource-policy", b"same-origin"),
)

PRIVATE_NETS = [ipaddress.ip_network(n) for n in (
    "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8", "169.254.0.0/16", "::1/128", "fe80::/10",
    "fc00::/7")]
LOOPBACK_NETS = [ipaddress.ip_network(n) for n in ("127.0.0.0/8", "::1/128")]
PORT_RE = re.compile(r"[0-9]{1,5}")          # ASCII digits only: str.isdigit() is True for "²" (review S1A-02)
STATIC_PATHS = ("/static/", "/i18n/")         # GET and HEAD (design 2.9 item 3)
log = logging.getLogger(__name__)


def digits_ok(text: str, most: int) -> bool:
    """ASCII digits only, 1 to `most` of them (never str.isdigit(), which accepts "²" and "١")."""
    return re.fullmatch(r"[0-9]{1,%d}" % most, text or "") is not None


def cookie_header(name: str, value: str, max_age: int) -> bytes:
    """Written by hand, exact spelling (design 2.6; starlette writes SameSite in lower case)."""
    return f"{name}={value}; Secure; HttpOnly; SameSite=Strict; Path=/; Max-Age={int(max_age)}".encode("ascii")


def parse_cookies(raw: str) -> dict:
    out = {}
    for part in raw.split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            k, v = k.strip(), v.strip()
            if k and k not in out:
                out[k] = v
    return out


def peer_address(host: str | None):
    try:
        ip = ipaddress.ip_address((host or "").split("%")[0])
    except ValueError:
        return None
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return ip


def peer_ok(host: str | None, *, own=(), allow_loopback=False) -> bool:
    ip = peer_address(host)
    if ip is None:
        return False
    if not any(ip in n for n in PRIVATE_NETS if n.version == ip.version):
        return False
    if any(ip in n for n in LOOPBACK_NETS if n.version == ip.version):
        return bool(allow_loopback)
    for a in own:
        o = peer_address(a)
        if o is not None and o == ip:
            return bool(allow_loopback)          # a program on the robot itself (DS13)
    return True


def norm_host(h: str) -> tuple:
    """-> (host, port or None) or (None, None) for anything malformed. Case folded, one trailing dot removed; an
    IPv6 address in brackets (and only an IPv6 address: "[192.168.1.50]" is refused, review S1A-12); the port ASCII
    digits only (review S1A-02). Never raises."""
    h = h.strip()
    if h.startswith("["):
        end = h.find("]")
        if end < 0:
            return None, None
        host, rest = h[1:end], h[end + 1:]
        if rest and not rest.startswith(":"):
            return None, None
        port = rest[1:] if rest.startswith(":") else None
        try:
            if not isinstance(ipaddress.ip_address(host.split("%")[0]), ipaddress.IPv6Address):
                return None, None
        except ValueError:
            return None, None
    elif h.count(":") == 1:
        host, port = h.split(":", 1)
    else:
        host, port = h, None
    host = host.casefold()
    if host.endswith("."):
        host = host[:-1]
    if port is not None:
        if not PORT_RE.fullmatch(port):
            return None, None
        port = int(port)
    return host, port


def json_depth_ok(obj, limit: int) -> bool:
    """An iterative walk with a stack, never a recursive one (DS07)."""
    stack = [(obj, 1)]
    while stack:
        o, d = stack.pop()
        if d > limit:
            return False
        if isinstance(o, dict):
            stack.extend((v, d + 1) for v in o.values())
        elif isinstance(o, list):
            stack.extend((v, d + 1) for v in o)
    return True


def body_ok(schema: dict, body: dict) -> bool:
    for k in body:
        if k not in schema:
            return False
    for k, (spec, required) in schema.items():
        if k not in body:
            if required:
                return False
            continue
        if not L._type_ok(spec, body[k]):
            return False
    return True


class Refused(Exception):
    def __init__(self, status: int, check: str, extra_headers=()):
        super().__init__(check)
        self.status, self.check, self.extra_headers = status, check, tuple(extra_headers)


class AnswerUnread(Exception):
    """The other side did not read its answer in time; its connection is ended (S1A-R202)."""


async def send_json(send, status: int, obj, headers=()):
    body = json.dumps(obj).encode()
    hdrs = [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]
    hdrs += list(headers)
    await send({"type": "http.response.start", "status": status, "headers": hdrs})
    await send({"type": "http.response.body", "body": body})


class RequestChecks:
    """The middleware. `routes` maps (method, path) to the Route; `core` is the SetupCore."""

    def __init__(self, app, core, routes):
        self.app, self.core, self.routes = app, core, routes
        self.paths = {}
        for r in routes:
            self.paths.setdefault(r.path, set()).add(r.method)

    def own_hosts(self) -> set:
        hosts = set(self.core.cfg.own_names)
        try:
            for a in self.core.ports.network.addresses():
                ip = peer_address(a)
                if ip is not None:
                    hosts.add(str(ip))
        except Exception:
            pass
        return hosts

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        core = self.core
        ctx = {"set_cookies": [], "peer": None, "phone": None, "attempt": None, "body": None, "cred_sha": None,
               "route": None}
        scope["risha"] = ctx

        client = scope.get("client") or (None, None)
        gate, ends = core.gate, (client, scope.get("server"))
        left, unread = [C.ANSWER_S], [False]         # the time this answer may still wait for its reader

        async def send_timed(msg):
            t0 = core.clock.real()
            try:
                if unread[0]:                        # an error page after it would wait again
                    raise asyncio.TimeoutError
                await asyncio.wait_for(send(msg), max(0.0, left[0]))
            except asyncio.TimeoutError:                           # uvicorn waits for the reader without an end
                if not unread[0]:
                    unread[0] = True
                    core.audit.record("request_refused", route=path[:64], method=method[:8], check="answer_unread",
                                      peer=str(peer)[:64], status=0)
                    if gate is not None:
                        gate.hang_up(*ends)
                raise AnswerUnread() from None
            left[0] -= core.clock.real() - t0

        async def send_wrapped(msg):
            if msg["type"] == "http.response.start":
                hdrs = [(k, v) for k, v in msg.get("headers", []) if not k.lower().startswith(b"access-control-")
                        and k.lower() != b"strict-transport-security" and k.lower() != b"server"]
                hdrs += list(SECURITY_HEADERS)
                hdrs += [(b"set-cookie", c) for c in ctx["set_cookies"]]
                msg = dict(msg, headers=hdrs)
            await send_timed(msg)

        peer = client[0]
        ctx["peer"] = peer
        method = scope.get("method", "")
        path = scope.get("path", "")
        hdr = {}
        for k, v in scope.get("headers", []):
            hdr.setdefault(k.decode("latin-1").lower(), v.decode("latin-1"))
        counted = [False]

        def release_slot():
            """Give the slot back early: a code's answer waits its 250 ms without one (review S1A-R108)."""
            if counted[0]:
                counted[0] = False
                self._release(peer)
        ctx["release_slot"] = release_slot
        if gate is not None:
            gate.begin(*ends)
        try:
            await self._checked(scope, receive, send, send_wrapped, ctx, core, peer, method, path, hdr, counted)
        except AnswerUnread:
            pass
        finally:
            release_slot()
            if ctx.get("code_attempt") is not None:
                ctx["code_attempt"].code_busy = False
            if gate is not None:
                gate.end(*ends)

    async def _refuse(self, send_wrapped, refused, path, method, peer):
        """Every refusal: its answer (with the security headers) and its audit line, inside try/finally."""
        try:
            await send_json(send_wrapped, refused.status, {"ok": False, "why": refused.check}, refused.extra_headers)
        finally:
            self.core.audit.record("request_refused", route=path[:64], method=method[:8], check=refused.check,
                                   peer=str(peer)[:64], status=refused.status)

    async def _checked(self, scope, receive, send, send_wrapped, ctx, core, peer, method, path, hdr, counted):
        refused = None
        try:
            receive = await self._checks(scope, receive, ctx, core, peer, method, path, hdr, counted)
        except Refused as r:
            refused = r
        except Exception:                      # review S1A-02: an unexpected error in a check is a refusal (400)
            log.warning("a request check failed unexpectedly; refused")
            refused = Refused(400, "check_error")
        if refused is not None:
            await self._refuse(send_wrapped, refused, path, method, peer)
            return
        if ctx["phone"] is not None and core.gate is not None:
            core.gate.trust(scope["client"], scope.get("server"))    # never dropped for a newcomer
        await self.app(scope, receive, send_wrapped)

    async def _checks(self, scope, receive, ctx, core, peer, method, path, hdr, counted):
        """The checks of design 2.9 in order; raises Refused; returns the receive the app must use."""
        # 1. peer
        if not peer_ok(peer, own=self._own_addrs(), allow_loopback=core.cfg.allow_loopback):
            raise Refused(403, "peer")
        # 6 (slots): before any other work, but a POST only when its body is there (below), so that a body that never
        # comes keeps no slot from a new visitor (S1A-R202); the gate limits how many such bodies can wait
        if method != "POST":
            self._take_slot(core, peer, hdr, counted)
        # 2. Host
        host, port = norm_host(hdr.get("host", ""))
        if host is None or host not in self.own_hosts() or (port is not None and port != core.cfg.https_port):
            raise Refused(421, "host")
        # 3. method and route
        if method not in ("GET", "HEAD", "POST"):
            raise Refused(405, "method")
        methods = self.paths.get(path)
        if methods is None:
            raise Refused(404, "path")
        want = "GET" if method == "HEAD" else method
        if want not in methods or (method == "HEAD" and not path.startswith(STATIC_PATHS)):
            raise Refused(405, "method")
        route = next(r for r in self.routes if r.path == path and r.method == want)
        ctx["route"] = route
        if method == "POST":
            # 4. Origin
            origin = hdr.get("origin")
            if not origin:
                raise Refused(403, "origin_missing")
            o = urlsplit(origin)
            try:
                o_port = o.port or 443
            except ValueError:
                raise Refused(403, "origin")
            if "@" in o.netloc or o.query or o.fragment or not o.netloc.isascii():   # review S1A-12: userinfo
                raise Refused(403, "origin")
            o_host = (o.hostname or "").casefold()
            if o_host.endswith("."):                            # one trailing dot, as for the Host (S1A-12)
                o_host = o_host[:-1]
            if o.scheme != "https" or o_host != host or o_port != (port or 443) or o.path not in ("",):
                raise Refused(403, "origin")
            sfs = hdr.get("sec-fetch-site")
            if sfs is not None and sfs != "same-origin":
                raise Refused(403, "fetch_site")
            # 5. body
            ctype = hdr.get("content-type", "").replace(" ", "").lower()
            if ctype not in ("application/json", "application/json;charset=utf-8"):
                raise Refused(415, "content_type")
            cl = hdr.get("content-length")
            if cl is not None and not digits_ok(cl, 12):            # review S1A-02: ASCII digits only
                raise Refused(400, "body_size")
            if cl is not None and int(cl) > C.BODY_MAX:
                raise Refused(413, "body_size")
            raw = bytearray()
            by = core.clock.real() + C.BODY_S
            while True:
                try:
                    msg = await asyncio.wait_for(receive(), max(0.0, by - core.clock.real()))
                except asyncio.TimeoutError:                       # review S1A-R109: never a body without an end
                    raise Refused(408, "body_slow")
                if msg["type"] == "http.disconnect":
                    raise Refused(400, "disconnect")
                raw += msg.get("body", b"")
                if len(raw) > C.BODY_MAX:
                    raise Refused(413, "body_size")
                if not msg.get("more_body"):
                    break
            try:
                body = json.loads(bytes(raw).decode("utf-8"))
            except (ValueError, RecursionError, UnicodeDecodeError):
                raise Refused(400, "body_json")
            if not isinstance(body, dict) or not json_depth_ok(body, C.BODY_DEPTH_MAX):
                raise Refused(400, "body_shape")
            if not body_ok(route.body or {}, body):
                raise Refused(400, "body_fields")
            ctx["body"] = body
            self._take_slot(core, peer, hdr, counted)

            async def receive_done():
                return {"type": "http.request", "body": b"", "more_body": False}
            receive = receive_done
        # 7. cookie and token, by access level
        self._access(route, hdr, ctx, method)
        return receive

    def _own_addrs(self):
        try:
            return self.core.ports.network.addresses()
        except Exception:
            return []

    def _take_slot(self, core, peer, hdr, counted):
        """Design 2.9 item 6: per peer, and the last 8 of 32 for valid sessions."""
        if core.inflight.get(peer, 0) >= C.INFLIGHT_PER_PEER:
            raise Refused(503, "slots_peer", [(b"retry-after", b"5")])
        if core.inflight_total >= C.SLOTS - C.SLOTS_KEPT_FOR_SESSIONS:
            kind, _ = core.phones.lookup(parse_cookies(hdr.get("cookie", "")).get(C.COOKIE))
            if kind is None or core.inflight_total >= C.SLOTS:
                raise Refused(503, "slots", [(b"retry-after", b"5")])
        core.inflight[peer] = core.inflight.get(peer, 0) + 1
        core.inflight_total += 1
        counted[0] = True

    def _release(self, peer):
        core = self.core
        core.inflight[peer] = core.inflight.get(peer, 1) - 1
        if core.inflight[peer] <= 0:
            core.inflight.pop(peer, None)
        core.inflight_total = max(0, core.inflight_total - 1)

    def _access(self, route, hdr, ctx, method):
        core = self.core
        access = route.access
        cookies = parse_cookies(hdr.get("cookie", ""))
        token = hdr.get("x-risha-token", "")
        if access == "PUBLIC":
            if method != "GET" and not (method == "HEAD" and route.path.startswith(STATIC_PATHS)):
                raise Refused(405, "method")
            kind, obj = core.phones.lookup(cookies.get(C.COOKIE))
            if kind == "pending":                      # DS12: the page reload after the code is the first request
                obj = core.confirm_pending(obj)
                kind = "phone" if obj is not None else None
            if kind == "phone" and not core.phones.is_lapsed(obj):
                ctx["phone"] = obj                     # the page shell shows the app to a paired phone
            return
        if access == "PAIR_START":
            return
        if access == "ATTEMPT":
            a = core.attempt_by_cookie(cookies.get(C.PAIR_COOKIE))
            if a is None:
                raise Refused(401, "attempt")
            if method == "POST" and not hmac.compare_digest(token.encode()[:128], a.token.encode()):
                raise Refused(403, "token")
            if method == "POST" and route.path == "/api/pair/code":
                if a.code_busy:                    # review S1A-R108: one code of an attempt in progress at a time
                    raise Refused(429, "code_busy")
                a.code_busy, ctx["code_attempt"] = True, a
            ctx["attempt"] = a
            return
        # SESSION and above
        cred = cookies.get(C.COOKIE)
        kind, obj = core.phones.lookup(cred)
        if kind is None:
            raise Refused(401, "session")
        if kind == "pending":
            entry = core.confirm_pending(obj)
            if entry is None:
                raise Refused(401, "session")
            obj = entry
        if core.phones.is_lapsed(obj):
            core.lapse_phone(obj)
            raise Refused(401, "lapsed")
        cred_sha = obj["cred_sha256"]
        if method == "POST":
            if not hmac.compare_digest(token.encode()[:128], core.token_for(cred_sha).encode()):
                raise Refused(403, "token")
            now = core.clock.mono()
            times = [t for t in core.post_counts.get(obj["id"], []) if now - t < 60]
            if len(times) >= C.POSTS_PER_SESSION_MIN:
                raise Refused(429, "rate")
            core.post_counts[obj["id"]] = times + [now]
        new = core.phones.deliver_rotation(obj)
        if new is not None:
            cred = new
            ctx["set_cookies"].append(cookie_header(C.COOKIE, new, C.COOKIE_MAX_AGE))
        elif core.phones.touch(obj):                                  # DS05: renewed in the browser on use
            ctx["set_cookies"].append(cookie_header(C.COOKIE, cred, C.COOKIE_MAX_AGE))
        ctx["phone"], ctx["cred_sha"] = obj, obj["cred_sha256"]
        pid = obj["id"]
        if access == "UNLOCKED" and not core.unlocked(pid):
            raise Refused(403, "not_unlocked")
        if access in ("FRESH", "PRESENCE") and not core.fresh(pid):
            raise Refused(403, "not_fresh")
