"""The test rig for setupd (round 7, stage S1 part A): an in-process ASGI driver that builds the scope by hand (no
httpx is installed here, so starlette's TestClient cannot be used), a fake clock, the fakes of every port and a
FakeMind on a real Unix socket, with the real MindLink between them."""
from __future__ import annotations

import asyncio
import json
import shutil
import tempfile
from pathlib import Path

from risha_setup import config as C
from risha_setup.app import build_app
from risha_setup.clock import FakeClock
from risha_setup.core import SetupCore
from risha_setup.fakes import FakeMind, FakeNetwork, fake_ports
from risha_setup.link import MindLink

HOST = "risha.local"
ORIGIN = "https://risha.local"


def run(coro):
    return asyncio.run(coro)


class Resp:
    def __init__(self, status, headers, body):
        self.status, self.headers, self.raw = status, headers, body
        self.set_cookies = [v for k, v in headers if k == "set-cookie"]

    @property
    def json(self):
        try:
            return json.loads(self.raw.decode("utf-8"))
        except ValueError:
            return None

    def header(self, name):
        name = name.lower()
        return next((v for k, v in self.headers if k == name), None)

    def headers_named(self, name):
        return [v for k, v in self.headers if k == name.lower()]


async def asgi_call(app, method, path, *, headers=(), body=b"", chunks=None, peer="192.168.1.20", query=""):
    sent_body = chunks if chunks is not None else [body]
    queue = [{"type": "http.request", "body": c, "more_body": i < len(sent_body) - 1} for i, c in enumerate(sent_body)]
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": method, "scheme": "https",
             "path": path, "raw_path": path.encode(), "query_string": query.encode(), "root_path": "",
             "headers": [(k.lower().encode("latin-1"), v.encode("latin-1") if isinstance(v, str) else v)
                         for k, v in headers],
             "client": (peer, 50000), "server": ("192.168.1.50", 443)}
    out = {"status": None, "headers": [], "body": b""}

    async def receive():
        if queue:
            return queue.pop(0)
        await asyncio.sleep(3600)
        return {"type": "http.disconnect"}

    async def send(msg):
        if msg["type"] == "http.response.start":
            out["status"] = msg["status"]
            out["headers"] = [(k.decode("latin-1").lower(), v.decode("latin-1")) for k, v in msg.get("headers", [])]
        elif msg["type"] == "http.response.body":
            out["body"] += msg.get("body", b"")
    await app(scope, receive, send)
    return Resp(out["status"], out["headers"], out["body"])


class Phone:
    """A browser on one phone: its cookie jar, its anti-forgery token, its address."""

    def __init__(self, rig, peer="192.168.1.20"):
        self.rig, self.peer = rig, peer
        self.cookies = {}
        self.token = ""

    def _take_cookies(self, r):
        for c in r.set_cookies:
            k, v = c.split(";", 1)[0].split("=", 1)
            if "Max-Age=0" in c:
                self.cookies.pop(k, None)
            else:
                self.cookies[k] = v

    async def req(self, method, path, body=None, *, origin=ORIGIN, host=HOST, token=None, ctype="application/json",
                  raw=None, chunks=None, extra=(), cookies=None, query="", peer=None):
        headers = [("host", host)]
        jar = self.cookies if cookies is None else cookies
        if jar:
            headers.append(("cookie", "; ".join(f"{k}={v}" for k, v in jar.items())))
        if method == "POST":
            if origin is not None:
                headers.append(("origin", origin))
            if ctype is not None:
                headers.append(("content-type", ctype))
            tok = self.token if token is None else token
            if tok:
                headers.append(("x-risha-token", tok))
        headers += list(extra)
        data = raw if raw is not None else (json.dumps(body if body is not None else {}).encode()
                                            if method == "POST" else b"")
        r = await asgi_call(self.rig.app, method, path, headers=headers, body=data, chunks=chunks,
                            peer=peer or self.peer, query=query)
        self._take_cookies(r)
        await self.rig.settle()
        return r

    async def get(self, path, **kw):
        return await self.req("GET", path, **kw)

    async def post(self, path, body=None, **kw):
        return await self.req("POST", path, body, **kw)

    async def session(self):
        r = await self.get("/api/session")
        if r.status == 200:
            self.token = r.json["token"]
        return r


class Rig:
    def __init__(self, data_root=None, *, network=None, clock=None, fault=None):
        self.tmp = Path(tempfile.mkdtemp(prefix="rs"))
        self.data_root = Path(data_root) if data_root else self.tmp / "data"
        self.clock = clock or FakeClock()
        self.network = network or FakeNetwork(addresses=["192.168.1.50"])
        self.cfg = C.SetupConfig(data_root=self.data_root, run_dir=self.tmp / "run", https_port=443,
                                 allow_loopback=True, wait_s=0.05)
        self.cfg.run_dir.mkdir(parents=True, exist_ok=True)
        self.ports = fake_ports(network=self.network)
        self.fault = fault
        self.core = SetupCore(self.cfg, self.clock, self.ports, fault=fault)
        self.app = build_app(self.core)
        self.mind = None
        self.link = None

    async def start_mind(self, **kw):
        self.mind = FakeMind(self.cfg.mind_socket, self.clock, **kw)
        await self.mind.start()
        await self.connect()

    async def connect(self):
        self.link = MindLink(self.cfg.mind_socket, on_event=self.core.on_event, on_up=self.core.on_link_up,
                             on_down=self.core.on_link_down, timeout=1.0, reconnect_s=0.02)
        self.core.link = self.link
        await self.link.start()
        for _ in range(200):
            if self.core.mind_up:
                break
            await asyncio.sleep(0.01)
        await self.settle()

    async def settle(self, n=4):
        for _ in range(n):
            await asyncio.sleep(0.005)
        await self.core.flush()
        for _ in range(2):
            await asyncio.sleep(0.005)

    async def tick(self, seconds=0.0, step=1.0):
        """Move the fake clock on and run the 1 s ticks of setupd and the fake mind."""
        left = float(seconds)
        n = 0
        while True:
            d = min(step, left)
            self.clock.advance(d)
            left -= d
            self.core.tick()
            if self.mind:
                self.mind.tick()
            n += 1
            if self.core.outbox or n % 20 == 0:
                await self.settle(1)
            if left <= 0:
                break
        await self.settle(2)

    async def hold(self, held_s=3.0, started=None, advance=True):
        """A person holds the crown for held_s: the time passes first, then the eye board reports the hold."""
        if advance and started is None:
            await self.tick(held_s)
        out = self.mind.crown_hold(held_s, started)
        await self.settle()
        return out

    def code(self):
        return self.mind.left[1] if self.mind and self.mind.left else None

    async def close(self):
        if self.link:
            await self.link.close()
        if self.mind:
            await self.mind.stop()
        self.core.release_lock()                    # the process ends (review S1A-10: its lock goes with it)

    def restart(self):
        """A new setupd process on the same data root (memory gone, files kept). The link, when there is one, is
        handed to the new process as a fresh connection would be: its events go to the new core, which raises the
        ring its state needs (call settle() to send it)."""
        self.core.release_lock()                    # the old process is gone, and its lock with it (S1A-10)
        self.core = SetupCore(self.cfg, self.clock, self.ports, fault=None)
        self.app = build_app(self.core)
        if self.link is not None:
            self.link.on_event, self.link.on_down = self.core.on_event, self.core.on_link_down
            self.link.on_up = self.core.on_link_up
            self.core.link = self.link
            self.core.mind_up = self.link.up

    def cleanup(self):
        self.core.release_lock()
        shutil.rmtree(self.tmp, ignore_errors=True)


async def pair_first(rig, name="Owner phone", peer="192.168.1.20"):
    """The first phone, paired at the robot: start, hold 3 s, fingerprint step, code; then its first request."""
    ph = Phone(rig, peer)
    r = await ph.post("/api/pair/start")
    assert r.status == 200, r.json
    ph.token = r.json["token"]
    await rig.hold(3.0)
    code = rig.code()
    assert code is not None
    r = await ph.post("/api/pair/code", {"code": code, "name": name, "fingerprint_checked": True})
    assert r.json == {"ok": True, "state": "paired"}, r.json
    r = await ph.session()
    assert r.status == 200
    return ph


async def unlock(ph):
    r = await ph.post("/api/unlock")
    assert r.status == 200, r.json
    return r


async def pair_later(rig, approver, name="Second phone", peer="192.168.1.21"):
    """A later phone: the approver (fresh) opens the window, a hold, the code, the tag, the approval, finish."""
    r = await approver.post("/api/phones/pair-new")
    assert r.status == 200, r.json
    ph = Phone(rig, peer)
    r = await ph.post("/api/pair/start")
    assert r.status == 200, r.json
    ph.token = r.json["token"]
    await rig.hold(3.0)
    r = await ph.post("/api/pair/code", {"code": rig.code(), "name": name, "fingerprint_checked": True})
    assert r.json["state"] == "wait_approval", r.json
    tag = r.json["tag"]
    w = await approver.get("/api/phones/waiting")
    aid = w.json[0]["attempt"]
    r = await approver.post("/api/phones/approve", {"attempt": aid, "allow": True, "tag": tag})
    assert r.status == 200, r.json
    r = await ph.post("/api/pair/finish")
    assert r.json == {"ok": True, "state": "paired"}, r.json
    r = await ph.session()
    assert r.status == 200
    return ph
