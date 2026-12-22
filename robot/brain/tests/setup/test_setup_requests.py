"""Round 7, stage S1 (set-up side): the request checks (design 2.9; spec brain.local_page.request_checks,
transport). The table test walks every state-changing route of ROUTES."""
import asyncio
import json
import re

import pytest

from risha_setup import config as C
from risha_setup.app import build_app, build_router, redirect_app
from risha_setup.checks import json_depth_ok
from risha_setup.routes import ROUTES
from setup_rig import Phone, Rig, asgi_call, pair_first, pair_later, run, unlock

HEADERS = ("content-security-policy", "x-frame-options", "x-content-type-options", "referrer-policy",
           "cache-control", "cross-origin-opener-policy", "cross-origin-resource-policy")

# A valid body for every POST route; the test fails when a POST route is added without one here.
BODIES = {
    "/api/pair/start": {},
    "/api/pair/code": {"code": "000000", "name": "Probe", "fingerprint_checked": True},
    "/api/pair/finish": {},
    "/api/unlock": {},
    "/api/lock": {},
    "/api/phones/rename": {"phone": "SELF", "name": "Renamed"},
    "/api/phones/pair-new": {},
    "/api/phones/approve": {"attempt": "a_00000000", "allow": False},
    "/api/phones/remove": {"phone": "p_00000000"},
    "/api/phones/sign-out-all": {"confirm": True},
    "/api/question/answer": {"question": "0" * 16, "allow": False},
    "/api/notices/seen": {"upto": "2026-01-01T00:00:00Z"},
}
CHECK_WHYS = {"session", "attempt", "token", "origin", "origin_missing", "host", "content_type", "body_size",
              "body_json", "body_shape", "body_fields", "peer", "fetch_site"}


def scenario(fn, **kw):
    async def go():
        rig = Rig(**kw)
        try:
            await rig.start_mind()
            return await fn(rig)
        finally:
            await rig.close()
            rig.cleanup()
    return run(go())


def test_every_state_changing_route_refuses_each_missing_check():
    posts = [r for r in ROUTES if r.method == "POST"]
    assert {r.path for r in posts} == set(BODIES), "every POST route needs a sample body here"

    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        att = Phone(rig, "192.168.1.30")
        att.token = (await att.post("/api/pair/start")).json["token"]
        att2 = Phone(rig, "192.168.1.31")
        att2.token = (await att2.post("/api/pair/start")).json["token"]
        aid = next(p["id"] for p in rig.core.phones.entries() if p["name"] == "A")
        phones_before = json.dumps(rig.core.phones.entries(), sort_keys=True)
        tried = 0
        for r in posts:
            body = {k: (aid if v == "SELF" else v) for k, v in BODIES[r.path].items()}
            if r.access == "ATTEMPT":
                me, other = att, att2
            else:
                me, other = a, b
            cases = {
                "form body": dict(raw=b"confirm=true", ctype="application/x-www-form-urlencoded", want=415),
                "text body": dict(raw=b"{}", ctype="text/plain", want=415),
                "no body": dict(raw=b"", want=400),
                "oversize body": dict(raw=b"{" + b" " * (C.BODY_MAX + 1) + b"}", want=413),
                "missing Origin": dict(origin=None, want=403),
                "foreign Origin": dict(origin="https://attacker.example", want=403),
                "http Origin": dict(origin="http://risha.local", want=403),
                "foreign Host": dict(host="attacker.example", origin="https://attacker.example", want=421),
                "Sec-Fetch-Site cross-site": dict(extra=[("sec-fetch-site", "cross-site")], want=403),
            }
            if r.access != "PAIR_START":          # CH-13: pair/start comes before any session or attempt
                cases.update({
                    "no cookie": dict(cookies={}, want=401),
                    "wrong cookie": dict(cookies={C.COOKIE: "x" * 43, C.PAIR_COOKIE: "y" * 43}, want=401),
                    "no token": dict(token="", want=403),
                    "another session's token": dict(token=other.token, want=403),
                })
            for name, case in cases.items():
                want = case.pop("want")
                kw = dict(case)
                if "token" in kw and kw["token"] == "":
                    kw["extra"] = list(kw.get("extra", []))
                    saved, me.token = me.token, ""
                    resp = await me.post(r.path, body, **{k: v for k, v in kw.items() if k != "token"})
                    me.token = saved
                else:
                    resp = await me.post(r.path, body, **kw)
                assert resp.status == want, (r.path, name, resp.status, resp.json)
                assert resp.json["why"] in CHECK_WHYS, (r.path, name, resp.json)
                tried += 1
        assert json.dumps(rig.core.phones.entries(), sort_keys=True) == phones_before
        assert rig.core.holder is not None and rig.core.window is None and rig.core.presence is None
        # review S1A-01 (2026-12-22): refusals past 3 a minute per address are counted, not written one by one; at
        # the end of the minute one summary line per address carries the count. Every refusal is still recorded:
        rig.core.audit.roll(force=True)
        lines = rig.core.audit.lines()
        refused = [l for l in lines if l["kind"] == "request_refused"]
        counted = sum(l["count"] for l in lines if l["kind"] == "audit_summary" and l["of_kind"] == "request_refused")
        assert len(refused) + counted >= tried
        # and with every check right, each route gets past the checks
        for r in posts:
            await unlock(a)
            body = {k: (aid if v == "SELF" else v) for k, v in BODIES[r.path].items()}
            me = att if r.access == "ATTEMPT" else a
            resp = await me.post(r.path, body)
            assert (resp.json or {}).get("why") not in CHECK_WHYS, (r.path, resp.status, resp.json)
            if rig.core.presence:
                rig.core._drop_presence("test")
            if rig.core.window:
                rig.core._end_window("test")
            await rig.settle()
    scenario(t)


def test_no_cross_origin_header_on_any_answer():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        for r in ROUTES:
            for origin in ("https://attacker.example", "null"):
                extra = [("origin", origin)]
                resp = await (a.get(r.path, extra=extra) if r.method == "GET" else a.post(r.path, {}, origin=origin))
                assert not [k for k, v in resp.headers if k.startswith("access-control-")], r.path
    scenario(t)


def test_options_is_refused():
    async def t(rig):
        a = await pair_first(rig)
        for r in ROUTES:
            resp = await a.req("OPTIONS", r.path, extra=[("origin", "https://attacker.example"),
                                                         ("access-control-request-method", "POST")])
            assert resp.status == 405 and not resp.header("allow"), r.path
            assert not [k for k, v in resp.headers if k.startswith("access-control-")]
        for m in ("PUT", "DELETE", "PATCH", "TRACE"):
            assert (await a.req(m, "/api/unlock")).status == 405
    scenario(t)


@pytest.mark.parametrize("peer,ok", [
    ("8.8.8.8", False), ("2001:4860:4860::8888", False), ("::ffff:8.8.8.8", False), ("100.64.1.1", False),
    ("203.0.113.9", False), ("2a00:1450::1", False), ("192.168.1.20", True), ("::ffff:192.168.1.20", True),
    ("10.1.2.3", True), ("172.16.5.5", True), ("169.254.3.3", True), ("fe80::1", True), ("fd12:3456::1", True)])
def test_public_peer_is_refused(peer, ok):
    async def t(rig):
        r = await Phone(rig, peer).get("/api/facts")
        assert (r.status == 200) == ok, (peer, r.status)
        if not ok:
            assert r.json["why"] == "peer"
            assert any(l["kind"] == "request_refused" and l["check"] == "peer" for l in rig.core.audit.lines())
    scenario(t)


def test_foreign_host_is_refused_before_routing():
    async def t(rig):
        ph = Phone(rig)
        for host in ("attacker.example", "risha.local.attacker.example", "risha.local:8443", "8.8.8.8", ""):
            for path in ("/", "/api/facts", "/no/such/path"):
                r = await ph.get(path, host=host)
                assert r.status == 421, (host, path, r.status)
        for host in ("risha.local", "RISHA.LOCAL.", "risha.local:443", "192.168.1.50"):
            assert (await ph.get("/api/facts", host=host)).status == 200, host
        assert (await ph.get("/no/such/path")).status == 404
    scenario(t)


def test_http_listener_answers_only_a_fixed_redirect():
    async def t(rig):
        app = redirect_app(rig.core)
        for method, host, path in (("GET", "risha.local", "/api/session?x=<script>"), ("POST", "evil.example", "/a/b"),
                                   ("GET", "192.168.1.50", "/"), ("DELETE", "", "/x"), ("GET", "RISHA.local.", "/y")):
            r = await asgi_call(app, method, path, headers=[("host", host), ("cookie", "__Host-risha=abc")],
                                body=b"x=1", peer="192.168.1.20")
            assert r.status == 308 and r.raw == b""
            want = "https://192.168.1.50/" if host == "192.168.1.50" else "https://risha.local/"
            assert r.header("location") == want, (host, r.header("location"))
            assert not r.set_cookies and "x=" not in r.header("location") and "evil" not in r.header("location")
    scenario(t)


def test_security_headers_on_every_answer():
    async def t(rig):
        a = await pair_first(rig)
        answers = [await a.get(r.path) if r.method == "GET" else await a.post(r.path, {}) for r in ROUTES]
        answers += [await a.get("/nope"), await Phone(rig, "8.8.8.8").get("/"), await a.get("/", host="x.example")]
        for resp in answers:
            for h in HEADERS:
                assert resp.header(h), (h, resp.status)
            assert "frame-ancestors 'none'" in resp.header("content-security-policy")
            assert resp.header("x-frame-options") == "DENY"
            assert resp.header("strict-transport-security") is None           # CH-10
            assert resp.header("server") is None
    scenario(t)


def test_route_table_is_the_router():
    async def t(rig):
        router = build_router(rig.core)
        got = {(m, r.path) for r in router.routes for m in r.methods if m != "HEAD"}
        assert got == {(r.method, r.path) for r in ROUTES}
    scenario(t)


def test_no_terminal_no_command_no_sign_in_route():
    for r in ROUTES:
        assert not re.search(r"term|shell|exec|command|cmd|login|sign-in|signin|oauth|token|enrol|ssh|console|eval",
                             r.path, re.I), r.path


def test_body_counted_while_received_chunked_and_oversize_refused():
    async def t(rig):
        a = await pair_first(rig)
        pulled = []
        chunks = [b"{" + b" " * 8191] + [b" " * 8192] * 20 + [b"}"]

        async def receive():
            pulled.append(1)
            if len(pulled) <= len(chunks):
                return {"type": "http.request", "body": chunks[len(pulled) - 1], "more_body": len(pulled) < len(chunks)}
            await asyncio.sleep(3600)
        sent = {}

        async def send(m):
            if m["type"] == "http.response.start":
                sent["status"] = m["status"]
        cookie = "; ".join(f"{k}={v}" for k, v in a.cookies.items())
        scope = {"type": "http", "method": "POST", "path": "/api/lock", "query_string": b"", "headers": [
            (b"host", b"risha.local"), (b"origin", b"https://risha.local"), (b"content-type", b"application/json"),
            (b"transfer-encoding", b"chunked"), (b"cookie", cookie.encode()), (b"x-risha-token", a.token.encode())],
            "client": ("192.168.1.20", 1), "server": ("192.168.1.50", 443), "scheme": "https", "root_path": ""}
        await rig.app(scope, receive, send)
        assert sent["status"] == 413
        assert len(pulled) <= C.BODY_MAX // 8192 + 1                           # stopped as soon as it passed 64 KiB
        r = await a.post("/api/lock", raw=b"{}", extra=[("content-length", "70000")])
        assert r.status == 413
    scenario(t)


def test_deep_nesting_is_400_not_500():
    async def t(rig):
        a = await pair_first(rig)
        deep = b"[" * 30000 + b"]" * 30000
        assert len(deep) < C.BODY_MAX
        r = await a.post("/api/lock", raw=deep)
        assert r.status == 400
        nine = {"confirm": True}
        x = 1
        for i in range(9):
            x = [x]
        r = await a.post("/api/notices/seen", {"upto": x})
        assert r.status == 400
        assert json_depth_ok({"a": [[[[[[1]]]]]]}, 8) and not json_depth_ok([[[[[[[[[1]]]]]]]]], 8)
    scenario(t)


def test_string_false_is_not_a_boolean():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        for body in ({"question": "0" * 16, "allow": "false"}, {"question": "0" * 16, "allow": 0},
                     {"question": "0" * 16, "allow": None}):
            r = await a.post("/api/question/answer", body)
            assert r.status == 400 and r.json["why"] == "body_fields"
        assert not [x for x in rig.link.sent if x[0] == "answer"]
        r = await a.post("/api/phones/sign-out-all", {"confirm": "true"})
        assert r.status == 400
    scenario(t)


def test_unknown_field_refused():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        r = await a.post("/api/phones/sign-out-all", {"confirm": True, "also": 1})
        assert r.status == 400 and r.json["why"] == "body_fields"
        r = await a.post("/api/lock", {"x": 1})
        assert r.status == 400
    scenario(t)


def test_refusal_audited_even_when_a_handler_fails():
    async def t(rig):
        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(m):
            raise ConnectionResetError("the phone went away")
        scope = {"type": "http", "method": "GET", "path": "/api/session", "query_string": b"",
                 "headers": [(b"host", b"risha.local")], "client": ("192.168.1.20", 1)}
        with pytest.raises(ConnectionResetError):
            await rig.app(scope, receive, send)
        assert any(l["kind"] == "request_refused" and l["check"] == "session" for l in rig.core.audit.lines())
        assert rig.core.inflight_total == 0
    scenario(t)


def test_own_address_and_loopback_refused_in_product():
    async def t(rig):
        rig.core.cfg.allow_loopback = False
        for peer in ("127.0.0.1", "::1", "::ffff:127.0.0.1", "192.168.1.50", "127.8.9.10"):
            r = await Phone(rig, peer).get("/api/facts")
            assert r.status == 403 and r.json["why"] == "peer", peer
        assert (await Phone(rig, "192.168.1.20").get("/api/facts")).status == 200
    from risha_setup.config import SetupConfig
    assert SetupConfig().allow_loopback is False
    scenario(t)


def test_session_slots_kept_under_a_flood():
    async def t(rig):
        a = await pair_first(rig)
        stuck = []

        async def slow(peer):
            """A request that holds its slot: its answer is not read. (Until S1A-R202 this was a POST whose body never
            comes; such a body holds no slot any more, test_setup_review3.py::test_s1ar202_*.)"""
            async def send(m):
                await asyncio.sleep(3600)
            scope = {"type": "http", "method": "GET", "path": "/api/facts", "query_string": b"",
                     "headers": [(b"host", b"risha.local")], "client": (peer, 1)}
            await rig.app(scope, None, send)
        for i in range(C.SLOTS - C.SLOTS_KEPT_FOR_SESSIONS):
            stuck.append(asyncio.create_task(slow(f"192.168.9.{i + 1}")))
        await asyncio.sleep(0.05)
        assert rig.core.inflight_total == C.SLOTS - C.SLOTS_KEPT_FOR_SESSIONS
        r = await Phone(rig, "192.168.8.1").get("/api/facts")
        assert r.status == 503 and r.header("retry-after") == "5"
        assert (await a.get("/api/session")).status == 200                    # a paired phone still gets in
        for i in range(C.INFLIGHT_PER_PEER):
            stuck.append(asyncio.create_task(slow("192.168.1.99")))
        await asyncio.sleep(0.05)
        for s in stuck:
            s.cancel()
        await asyncio.gather(*stuck, return_exceptions=True)
        assert rig.core.inflight_total == 0
        held = []
        for i in range(C.INFLIGHT_PER_PEER):
            held.append(asyncio.create_task(slow("192.168.1.98")))
        await asyncio.sleep(0.05)
        r = await Phone(rig, "192.168.1.98").get("/api/facts")
        assert r.status == 503                                                  # at most 4 in flight per peer
        for s in held:
            s.cancel()
        await asyncio.gather(*held, return_exceptions=True)
    scenario(t)
