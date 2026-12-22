"""Fakes for every port (design 2.13) and FakeMind, a stand-in for mindd's side of the link that speaks the
verbs of linkproto exactly as design 3.1 to 3.6 describe them (peer check, hello first, bad lines, the re-checks
mindd makes itself, the eyes and the crown). setupd's own tests run against it; the brain's real side (stage S1
part B) is built to the same module and is tested by the brain's own tests."""
from __future__ import annotations

import asyncio
import secrets
import socket
import struct

from . import config as C
from . import linkproto as L
from .ports import EyesPort, Ports


class FakeNetwork:
    def __init__(self, addresses=("192.168.1.50",), interfaces=None):
        self._addresses = list(addresses)
        self._interfaces = interfaces or {"wlan0": list(addresses)}
        self.calls = []

    def addresses(self):
        return list(self._addresses)

    def interfaces(self):
        return dict(self._interfaces)

    def ap_start(self, ssid, password):
        self.calls.append(("ap_start", ssid))

    def ap_stop(self):
        self.calls.append(("ap_stop",))

    def scan(self):
        return []

    def connect(self, ssid, password):
        self.calls.append(("connect", ssid))


class FakeMdns:
    def __init__(self):
        self.published, self.callbacks, self.renames = [], [], 0

    def publish(self, name, ipv4):
        self.published.append((name, ipv4))

    def on_conflict(self, callback):
        self.callbacks.append(callback)

    def conflict(self, other):
        for cb in self.callbacks:
            cb(other)


class FakeFactory:
    def ap_password(self):
        return "card-password-of-the-fake"

    def robot_name(self):
        return "Risha"


class FakeUnits:
    def __init__(self):
        self.calls, self.running = [], set()

    def start(self, unit):
        self.calls.append(("start", unit))
        self.running.add(unit)

    def stop(self, unit):
        self.calls.append(("stop", unit))
        self.running.discard(unit)

    def active(self, unit):
        return unit in self.running


class FakeSsh:
    def __init__(self):
        self.on, self.key = False, None

    def set_owner_key(self, line):
        self.key = line

    def enable(self):
        self.on = True

    def disable(self):
        self.on = False

    def state(self):
        return {"on": self.on}


class FakeReset:
    def __init__(self):
        self.calls = []

    def factory_reset(self):
        self.calls += ["erase key slots", "make afresh"]


class FakeOwner:
    def __init__(self):
        self.calls = []

    def chown(self, path, user, group):
        self.calls.append((str(path), user, group))


def fake_ports(**kw) -> Ports:
    return Ports(kw.get("network") or FakeNetwork(), FakeMdns(), FakeFactory(), FakeUnits(), FakeSsh(), FakeReset(),
                 FakeOwner())


class FakeEyes(EyesPort):
    """Records what the eyes were asked to show (unit tests of the core without a link)."""

    def __init__(self):
        self.calls = []

    def ring(self, on, seconds=0, kind="ring", text=None):
        self.calls.append(("ring", on, seconds, kind, text))

    def code(self, code, seconds):
        self.calls.append(("code", code, seconds))

    def fingerprint(self, text, seconds):
        self.calls.append(("fingerprint", text, seconds))

    def clear(self):
        self.calls.append(("clear",))


def peer_uid(sock) -> int:
    creds = sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
    return struct.unpack("3i", creds)[1]


class FakeMind:
    """mindd's side of the link, as the design says it behaves, for setupd's tests.

    State: the unlock (holder, unlocked_mono, deadline), the pending question, the set-up layer of the eyes
    (`layer`, `layer_up_at`), what each eye shows (`left`, `right`), every line received (`lines`), and an audit
    list of kind setup_link with op, ok, error and phone only (3.1)."""

    def __init__(self, path, clock, *, uid=None, name="Risha", battery=80, mode="product"):
        import os
        self.path, self.clock = str(path), clock
        self.uid = os.getuid() if uid is None else uid
        self.name, self.battery, self.mode = name, battery, mode
        self.server = None
        self.writers = []
        self.subscribers = []
        self.lines = []
        self.audit = []
        self.holder = self.unlocked_mono = self.deadline = None
        self.question = None
        self.layer, self.layer_up_at, self.layer_until, self.layer_text = None, None, None, None
        self.left = self.right = None
        self.eye_log = []
        self.refused_peers = 0
        self.answers = []
        self.locks = 0
        self.reloads = []
        self.silent = False
        self.remote_session = False

    async def start(self):
        self.server = await asyncio.start_unix_server(self._conn, path=self.path, limit=L.LINE_MAX + 1)

    async def stop(self):
        for w in list(self.writers):
            try:
                w.close()
            except Exception:
                pass
        if self.server:
            self.server.close()
            await self.server.wait_closed()
            self.server = None
        self.writers, self.subscribers = [], []

    async def drop_connections(self):
        for w in list(self.writers):
            w.close()
        self.writers, self.subscribers = [], []

    # ---- the socket
    async def _conn(self, reader, writer):
        sock = writer.get_extra_info("socket")
        if peer_uid(sock) != self.uid:
            self.refused_peers += 1
            writer.close()
            return
        for w in list(self.writers):            # one connection at a time: a new one closes the old
            w.close()
        self.writers, self.subscribers = [writer], []
        said_hello, bad = False, []
        while True:
            try:
                line = await reader.readline()
            except (ValueError, asyncio.LimitOverrunError, ConnectionError):
                break
            if not line:
                break
            self.lines.append(line)
            if self.silent:
                continue
            try:
                rid, op, args = L.decode_request(line.rstrip(b"\n"))
            except L.LinkError as e:
                self.audit.append({"kind": "link_bad_line", "why": e.code})
                writer.write(L.reply_error(e.rid, e.code))
                bad.append(self.clock.mono())
                bad = [t for t in bad if self.clock.mono() - t < L.BAD_LINES_WINDOW_S]
                if len(bad) >= L.BAD_LINES_MAX:
                    break
                continue
            if not said_hello and op != "hello":
                writer.write(L.reply_error(rid, "hello_first"))
                break
            said_hello = True
            ok, fields = self._verb(op, args, writer)
            self.audit.append({"kind": "setup_link", "op": op, "ok": ok, "error": None if ok else fields,
                               "phone": args.get("phone")})
            writer.write(L.reply_ok(rid, **fields) if ok else L.reply_error(rid, fields))
            try:
                await writer.drain()
            except ConnectionError:
                break
        try:
            writer.close()
        except Exception:
            pass
        if writer in self.writers:
            self.writers.remove(writer)
        if writer in self.subscribers:
            self.subscribers.remove(writer)

    def emit(self, name, **fields):
        data = L.event(name, **fields)
        for w in list(self.subscribers):
            try:
                w.write(data)
            except Exception:
                pass

    # ---- what mindd checks (3.3)
    def unlocked(self, phone):
        return self.holder == phone and self.deadline is not None and self.clock.mono() < self.deadline

    def fresh(self, phone):
        return self.unlocked(phone) and self.clock.mono() - self.unlocked_mono <= C.FRESH_S

    def _verb(self, op, a, writer):
        now = self.clock.mono()
        if op == "hello":
            return True, {"proto": L.PROTO, "mode": self.mode}
        if op == "status":
            left = max(0, int(self.deadline - now)) if self.unlocked(self.holder) else 0
            return True, {"name": self.name, "battery": self.battery, "mode": self.mode,
                          "unlock": {"active": bool(left), "left_s": left, "holder": self.holder if left else None},
                          "question": {"question": self.question["question"]} if self.question else None,
                          "ring": self.layer is not None}
        if op == "subscribe":
            if writer not in self.subscribers:
                self.subscribers.append(writer)
            return True, {}
        if op == "unlock":
            if self.mode != "product":
                return False, "refused"
            if self.question and self.holder and self.holder != a["phone"]:      # DS18
                q = self.question
                self.question = None
                self.answers.append((q["question"], False, a["phone"], "holder_change"))
                self.emit("question_ended", question=q["question"], why="holder_change")
            self.holder, self.unlocked_mono, self.deadline = a["phone"], now, now + C.UNLOCK_S
            return True, {"left_s": C.UNLOCK_S}
        if op == "lock":
            self.holder = self.unlocked_mono = self.deadline = None
            self.locks += 1
            return True, {}
        if op == "question":
            if not self.unlocked(a["phone"]):
                return False, "not_holder"
            q = self.question
            if q is None:
                return True, {"question": None}
            return True, {"question": {"question": q["question"], "phone_text": q["phone_text"],
                                       "confirm_by": q["confirm_by"], "lang": q["lang"], "expires": q["expires"],
                                       "left_s": max(0, int(q["expires"] - now))}}
        if op == "answer":
            if self.question is None or now >= self.question["expires"]:
                return False, "no_question"
            if a["question"] != self.question["question"]:
                return False, "stale_question"
            if self.holder != a["phone"]:
                return False, "not_holder"
            if not self.unlocked(a["phone"]):
                return False, "not_unlocked"
            q, self.question = self.question, None
            self.answers.append((q["question"], a["allow"], a["phone"], "phone"))
            self.emit("answered", question=q["question"], allow=a["allow"], by="phone")
            return True, {}
        if op == "reload":
            if not self.fresh(a["phone"]):
                return False, "not_fresh"
            self.reloads.append(list(a["what"]))
            return True, {"loaded": {w: True for w in a["what"]}, "why": ""}
        if op == "setup_ring":
            if a["on"]:
                if self.question is not None:
                    return False, "question_pending"
                self.left = self.right = None          # raising the ring clears any model picture first
                self.layer = a.get("kind", "ring")
                self.layer_text = a.get("text")
                self.layer_up_at = now
                secs = a.get("seconds", 0)
                self.layer_until = now + secs if secs else None
                self.eye_log.append(("layer", self.layer, self.layer_text, secs))
            else:
                self._layer_down("cleared")
            return True, {}
        if op == "show_code":
            if self.layer != "ring":
                return False, "ring_not_up"
            self.left = ("code", a["code"])
            self.eye_log.append(("left", "code", a["seconds"]))
            return True, {}
        if op == "show_fingerprint":
            if self.layer is None:
                return False, "ring_not_up"
            self.right = ("fingerprint", a["text"])
            self.eye_log.append(("right", "fingerprint", a["seconds"]))
            return True, {}
        if op == "clear_setup":
            self._layer_down("cleared", emit=False)
            return True, {}
        if op == "audit":
            return True, {"lines": [{"ts": "2026-12-19T10:00:00.000+00:00", "kind": "decision", "tool": "x"}]}
        if op == "notices_read":
            return True, {"notices": []}
        return False, "unknown_op"

    def _layer_down(self, why, emit=False):
        self.layer = self.layer_text = self.layer_until = None
        self.left = self.right = None
        self.eye_log.append(("layer", None, None, 0))
        if emit:
            self.emit("ring_down", why=why)

    # ---- things the robot does that the tests play
    def tick(self):
        if self.layer_until is not None and self.clock.mono() >= self.layer_until:
            self._layer_down("timeout", emit=True)
        if self.deadline is not None and self.clock.mono() >= self.deadline:
            self.holder = self.unlocked_mono = self.deadline = None
            self.emit("unlock_ended", why="deadline")

    def ask(self, *, confirm_by="crown_or_phone", phone_text="Allow it? Hold my crown to allow it, or say no.",
            seconds=30, lang="en", tool="mcp__mail__send"):
        """The brain asks a question: the set-up layer goes down first (CH-14), then `asked`."""
        if self.layer is not None:
            self._layer_down("question", emit=True)
        qid = secrets.token_hex(8)
        self.question = {"question": qid, "expires": self.clock.mono() + seconds, "left_s": seconds, "tool": tool,
                         "confirm_by": confirm_by, "lang": lang, "phone_text": phone_text, "text": phone_text}
        self.emit("asked", **self.question)
        return qid

    def end_question(self, why="timeout"):
        q, self.question = self.question, None
        if q:
            self.emit("question_ended", question=q["question"], why=why)

    def crown_hold(self, held_s, started=None):
        """The eye board reports a hold; the bridge forwards it as design 3.6 says. Returns what crown_hold would."""
        now = self.clock.mono()
        if started is None:
            started = now - held_s
        if self.question is not None:
            return "question_path"
        if self.layer is not None:
            if held_s < C.HOLD_S:
                return "setup_too_short"
            if started < self.layer_up_at:
                return "setup_hold_too_early"
            self.emit("crown", held_s=held_s, started=started, layer=self.layer)
            return "setup_hold"
        if self.remote_session:
            return "remote"
        if held_s >= C.HOLD_S:
            self.emit("crown", held_s=held_s, started=started, layer=None)
            return "setup_idle_hold"
        return "nothing_pending"
