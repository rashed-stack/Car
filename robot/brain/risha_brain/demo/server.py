"""The live viewer's web server: standard library only (asyncio streams, server-sent events).

GET  /            the page (static/index.html)
GET  /events      server-sent events: {"k": "s", ...} state frames at 15 Hz and {"k": "e", ...} app events
POST /say         {"text": "..."}            an utterance, as if heard
POST /inject      {"what": "cliff" | "pickup" | "stop_button" | "clear" | "crest", "value": "half"}
GET  /timeline    the recording so far (JSON)

Access (review B13/S9): the server makes a random token at start and prints the page address with it
(http://127.0.0.1:PORT/?t=TOKEN). Every request needs the token (query `t` or header X-Risha-Token);
the Host header must name this server on a loopback address (no DNS rebinding); a request with an
Origin header must come from this page; a POST must be application/json. Only loopback addresses can
be served. A developer tool: it never runs on the robot.
"""
from __future__ import annotations

import asyncio
import hmac
import ipaddress
import json
import logging
import secrets
import time
from urllib.parse import parse_qs, urlsplit
from pathlib import Path

log = logging.getLogger("risha.demo")
STATIC = Path(__file__).resolve().parent / "static"
FORWARD = {"heard", "ack", "speech", "tool_start", "tool_end", "tool_intent", "policy", "permission", "local_stop",
           "model_lost", "safe_state", "turn_end", "delegate", "delegate_done", "confirm_asked", "confirm_answer",
           "barge_in", "model_connected", "model_connect_failed", "session_recycle", "first_token", "inject",
           "spend_warning", "turn_start", "app_start", "note", "delegate_cancelled", "turn_timeout",
           "confirm_ignored", "spend_capped"}
LOOPBACK_NAMES = ("127.0.0.1", "localhost", "::1", "[::1]")


def is_loopback(host: str) -> bool:
    if host in ("localhost",):
        return True
    try:
        return ipaddress.ip_address(host.strip("[]")).is_loopback
    except ValueError:
        return False


def world_of(stack) -> dict:
    w = stack.server.mcu.world if stack.server else None
    if w is None:
        return {}
    return {"table": list(w.table) if w.table else None, "pad": list(w.pad) if w.pad else None, "wall_x": w.wall_x}


def state_frame(stack) -> dict:
    s = stack.body.state
    d = stack.body.devices
    eyes = d.eyes
    light = stack.body.lights_log[-1] if stack.body.lights_log else {}
    j = {k: (round(v, 1) if v is not None else None) for k, v in s.joints_deg.items()}
    try:
        tasks = [t["label"] for t in d.tasks.open()]
    except Exception:  # noqa: BLE001
        tasks = []
    app = stack.app
    return {"k": "s", "j": j, "x": round(s.x_mm, 1), "y": round(s.y_mm, 1), "h": round(s.heading_deg, 1),
            "v": round(s.speed_mm_s or 0, 1), "pitch": round(s.pitch_deg or 0, 1), "posture": s.posture,
            "ctrl": s.controller_state, "batt": s.battery_pct, "crest": d.crest.position, "faults": list(s.faults),
            "inh": list(s.inhibits), "link": s.link_up, "body": s.body_type,
            "eyes": {"expr": eyes.expression, "lids": eyes.lids, "glyph": eyes.glyph, "ring": eyes.remote_ring,
                     "shown": (eyes.shown or {}).get("kind") if isinstance(eyes.shown, dict) else None},
            "light": {"pattern": str(light.get("pattern", "OFF")), "colour": str(light.get("colour", "TEAL"))},
            "tasks": tasks, "role": stack.policy.role, "online": app.connected,
            "thinking": bool(getattr(stack.reflex, "_thinking", False)), "busy": app._turn_active,
            "spend": round(stack.policy.spend.fraction, 4) if hasattr(stack.policy.spend, "fraction") else None}


class Recorder:
    def __init__(self, state_hz: float = 10.0):
        self.t0 = time.monotonic()
        self.items: list[dict] = []
        self.state_period = 1.0 / state_hz
        self._last_state = -1.0

    def add(self, item: dict, force: bool = False):
        t = round(time.monotonic() - self.t0, 3)
        if item.get("k") == "s" and not force:
            if t - self._last_state < self.state_period:
                return
            self._last_state = t
        self.items.append({"t": t, **item})


class DemoServer:
    def __init__(self, stack, *, host: str = "127.0.0.1", port: int = 8765, recorder: Recorder | None = None,
                 token: str | None = None):
        if not is_loopback(host):
            raise ValueError(f"the demo viewer serves loopback addresses only, not {host!r} (review B13)")
        self.token = token or secrets.token_urlsafe(18)
        self.stack = stack
        self.host, self.port = host, port
        self.clients: set[asyncio.Queue] = set()
        self.recorder = recorder
        self._server = None
        self._tasks: list[asyncio.Task] = []
        self._audit_seen = 0
        stack.app.on_event(self._on_app_event)

    # ------------------------------------------------------------ fan-out

    def publish(self, item: dict):
        if self.recorder is not None:
            self.recorder.add(item)
        for q in list(self.clients):
            if q.qsize() < 500:
                q.put_nowait(item)

    def _on_app_event(self, ev: dict):
        if ev["kind"] in FORWARD:
            item = {"k": "e", **{k: v for k, v in ev.items() if k != "prompt"}}
            if ev["kind"] == "turn_end":
                r = ev.get("result", {})
                item["result"] = {k: r.get(k) for k in ("ack_ms", "first_token_ms", "first_tool_ms", "first_speech_ms",
                                                        "end_ms", "cost_usd", "local", "error", "interrupted")}
            self.publish(item)

    async def _state_loop(self):
        world = world_of(self.stack)
        self.publish({"k": "w", **world})
        n = 0
        while True:
            try:
                self.publish(state_frame(self.stack))
                ents = list(self.stack.policy.audit.entries)
                total = len(ents)
                if total < self._audit_seen:
                    self._audit_seen = 0
                for e in ents[self._audit_seen:]:
                    if e.get("kind") in ("decision", "unlock", "lock", "remote_start"):
                        self.publish({"k": "a", "tool": e.get("tool"), "decision": e.get("decision"),
                                      "rule": e.get("rule"), "reason": e.get("reason"), "kind": e.get("kind"),
                                      "role": e.get("role"), "layer": e.get("layer")})
                self._audit_seen = total
                n += 1
                if n % 30 == 0:
                    self.publish({"k": "w", **world})
            except Exception:  # noqa: BLE001
                log.exception("state frame failed")
            await asyncio.sleep(1 / 15)

    # ------------------------------------------------------------ injections

    async def inject(self, what: str, value=None) -> str:
        mcu = self.stack.server.mcu if self.stack.server else None
        crest = self.stack.body.devices.crest
        self.stack.app.emit("inject", what=what, value=value)
        if what == "crest":
            order = ["up", "half", "flat"]
            nxt = value or order[(order.index(crest.position) + 1) % 3]
            crest.set(nxt)
            return f"crest {nxt}"
        if mcu is None:
            return "no virtual controller here"
        if what == "cliff":
            mcu.set_inputs(cliff_mm=[250, 250, 250, 250])
            await asyncio.sleep(1.2)
            mcu.set_inputs(cliff_mm=[0, 0, 0, 0])
            return "cliff for 1.2 s"
        if what == "pickup":
            mcu.set_inputs(bits=["GRIP_LEFT", "GRIP_RIGHT", "LOW_ACCELERATION"])
            await asyncio.sleep(2.5)
            mcu.set_inputs(bits=[])
            return "held for 2.5 s"
        if what == "stop_button":
            mcu.set_inputs(bits=["STOP_BUTTON"])
            await asyncio.sleep(0.3)
            mcu.set_inputs(bits=[])
            return "stop button pressed (latched until cleared)"
        if what == "clear":
            ok, left = await self.stack.body.clear_faults()
            return f"faults cleared: {ok}; still latched: {left}"
        if what == "unlock":
            self.stack.policy.unlock_owner("local_page")
            return "owner unlocked"
        if what == "lock":
            self.stack.policy.lock()
            return "locked (guest)"
        return f"unknown injection {what}"

    # ------------------------------------------------------------ HTTP

    @property
    def url(self) -> str:
        return f"http://{self.host}:{self.port}/?t={self.token}"

    def _refusal(self, method: str, target: str, headers: dict) -> str | None:
        """Why this request is refused, or None (review B13/S9)."""
        host = headers.get("host", "")
        name, _, port = host.rpartition(":") if host.count(":") == 1 or host.startswith("[") else (host, "", "")
        if not name or name not in LOOPBACK_NAMES + (self.host,) or (port and port != str(self.port)):
            return "bad host"
        origin = headers.get("origin")
        if origin is not None:
            o = urlsplit(origin)
            if o.scheme != "http" or o.hostname not in ("127.0.0.1", "localhost", "::1", self.host) or \
                    (o.port or 80) != self.port:
                return "foreign origin"
        q = parse_qs(urlsplit(target).query)
        given = headers.get("x-risha-token") or (q.get("t") or [""])[0]
        if not hmac.compare_digest(given.encode(), self.token.encode()):
            return "no token"
        if method == "POST" and headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
            return "not json"
        return None

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        try:
            head = await reader.readuntil(b"\r\n\r\n")
            lines = head.decode("latin-1").split("\r\n")
            method, target, _ = lines[0].split(" ", 2)
            headers = {ln.split(":", 1)[0].lower(): ln.split(":", 1)[1].strip() for ln in lines[1:] if ":" in ln}
            why = self._refusal(method, target, headers)
            if why:
                await self._send(writer, 403, json.dumps({"ok": False, "refused": why}).encode(), "application/json")
                return
            body = b""
            n = int(headers.get("content-length", "0") or 0)
            if n > 65536:
                await self._send(writer, 403, b'{"ok": false, "refused": "too large"}', "application/json")
                return
            if n:
                body = await reader.readexactly(n)
            path = target.split("?", 1)[0]
            if method == "GET" and path in ("/", "/index.html"):
                page = (STATIC / "index.html").read_bytes().replace(
                    b"<head>", b'<head>\n<meta name="risha-token" content="' + self.token.encode() + b'">', 1)
                await self._send(writer, 200, page, "text/html; charset=utf-8")
            elif method == "GET" and path == "/events":
                await self._sse(writer)
                return
            elif method == "POST" and path == "/say":
                text = json.loads(body or b"{}").get("text", "").strip()
                if text:
                    if not self.stack.app._turn_active:
                        await self.stack.app.person_started_speaking()
                    self.stack.app.submit(text, source="voice")
                await self._send(writer, 200, b'{"ok": true}', "application/json")
            elif method == "POST" and path == "/inject":
                req = json.loads(body or b"{}")
                msg = await self.inject(req.get("what", ""), req.get("value"))
                self.publish({"k": "e", "kind": "note", "text": msg, "t": round(time.monotonic(), 3)})
                await self._send(writer, 200, json.dumps({"ok": True, "result": msg}).encode(), "application/json")
            elif method == "GET" and path == "/timeline" and self.recorder is not None:
                await self._send(writer, 200, json.dumps(self.recorder.items).encode(), "application/json")
            else:
                await self._send(writer, 404, b"not found", "text/plain")
        except (asyncio.IncompleteReadError, ConnectionError, ValueError):
            pass
        finally:
            try:
                writer.close()
            except Exception:  # noqa: BLE001
                pass

    async def _send(self, writer, code: int, data: bytes, ctype: str):
        reason = {200: "OK", 403: "Forbidden", 404: "Not Found"}.get(code, "OK")
        writer.write(f"HTTP/1.1 {code} {reason}\r\nContent-Type: {ctype}\r\nContent-Length: {len(data)}\r\n"
                     f"Cache-Control: no-store\r\nConnection: close\r\n\r\n".encode() + data)
        await writer.drain()

    async def _sse(self, writer):
        q: asyncio.Queue = asyncio.Queue()
        self.clients.add(q)
        q.put_nowait({"k": "w", **world_of(self.stack)})
        for e in list(self.stack.policy.audit.entries)[-30:]:
            if e.get("kind") == "decision":
                q.put_nowait({"k": "a", "tool": e.get("tool"), "decision": e.get("decision"), "rule": e.get("rule"),
                              "reason": e.get("reason"), "kind": "decision", "role": e.get("role"),
                              "layer": e.get("layer")})
        for ev in self.stack.app.events[-60:]:
            if ev["kind"] in FORWARD:
                q.put_nowait({"k": "e", **{k: v for k, v in ev.items() if k not in ("prompt", "result")}})
        try:
            writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nCache-Control: no-store\r\n"
                         b"Connection: keep-alive\r\n\r\n")
            await writer.drain()
            while True:
                item = await q.get()
                writer.write(b"data: " + json.dumps(item, default=str).encode() + b"\n\n")
                await writer.drain()
        except (ConnectionError, asyncio.CancelledError):
            pass
        finally:
            self.clients.discard(q)
            try:
                writer.close()
            except Exception:  # noqa: BLE001
                pass

    async def start(self) -> int:
        self._server = await asyncio.start_server(self._handle, self.host, self.port)
        self.port = self._server.sockets[0].getsockname()[1]
        self._tasks.append(asyncio.create_task(self._state_loop()))
        return self.port

    async def close(self):
        for t in self._tasks:
            t.cancel()
        if self._server:
            self._server.close()
