"""SetupCore: setupd's whole state and its rules, apart from HTTP (design 2.6 to 2.8, 2.11, 2.14, 3.2).

Everything here is synchronous and driven by an injected Clock, so tests run it with a fake clock and call tick()
themselves. Eye pictures and other link verbs are queued in `outbox` by the eyes port (OutboxEyes) and sent by
flush() over the link; replies come back into the state (a ring refused because a question is pending is down)."""
from __future__ import annotations

import asyncio
import fcntl
import hashlib
import hmac
import json
import os
import secrets
from collections import deque

from . import config as C
from . import certs, linkproto, store
from .audit import SetupAudit, open_append_nofollow
from .clock import LapseClock
from .phones import PhoneStore, clean_name, iso, name_problem


class MindDown(Exception):
    """The link to mindd is down (the page says "the brain is not running")."""


class AlreadyRunning(Exception):
    """Another setupd holds the data root's lock (review S1A-10): this one does not start."""


class MindRefused(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class OutboxEyes:
    """The product's eyes port: each call queues the link verb for mindd, which owns the eyes (design 3.6)."""

    def __init__(self, outbox: list):
        self.outbox = outbox

    def ring(self, on, seconds=0, kind="ring", text=None):
        args = {"on": bool(on), "seconds": int(seconds), "kind": kind}
        if text is not None:
            args["text"] = text
        self.outbox.append(("setup_ring", args))

    def code(self, code, seconds):
        self.outbox.append(("show_code", {"code": code, "seconds": max(1, min(120, int(seconds)))}))

    def fingerprint(self, text, seconds):
        self.outbox.append(("show_fingerprint", {"text": text, "seconds": max(1, min(120, int(seconds)))}))

    def clear(self):
        self.outbox.append(("clear_setup", {}))


class Attempt:
    __slots__ = ("id", "cookie_sha", "token", "created_mono", "state", "code_busy", "why", "name", "peer", "tag",
                 "code_entered_mono", "code_entered_wall", "pending", "two_devices", "approver", "finished")

    def __init__(self, aid, cookie_sha, token, created_mono, peer):
        self.id, self.cookie_sha, self.token, self.created_mono, self.peer = aid, cookie_sha, token, created_mono, peer
        self.state, self.why, self.name, self.tag = "wait", None, None, None
        self.code_entered_mono = self.code_entered_wall = None
        self.pending, self.two_devices, self.approver, self.finished = None, False, None, False
        self.code_busy = False                      # S1A-R108: a code of this attempt is being answered


class SetupCore:
    def __init__(self, cfg: C.SetupConfig, clock, ports, *, fault=None, eyes=None):
        self.cfg, self.clock, self.ports, self.fault = cfg, clock, ports, fault
        store.ensure_dir(cfg.data_root, 0o755) if not cfg.data_root.exists() else None
        self.dir = store.ensure_dir(cfg.setup_dir, 0o700)
        self._lock_fd = self._take_lock()           # S1A-10: one setupd per data root, before anything is touched
        try:
            self._init(cfg, clock, ports, fault, eyes)
        except BaseException:                      # a failed start (or a test's power cut) lets the lock go
            self.release_lock()
            raise

    def _take_lock(self) -> int:
        fd = os.open(self.dir / "lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            raise AlreadyRunning(str(self.dir))
        return fd

    def release_lock(self):
        """What the end of the process does (tests call it when they model a restart)."""
        fd, self._lock_fd = getattr(self, "_lock_fd", None), None
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass

    def _init(self, cfg, clock, ports, fault, eyes):
        store.remove_temps(self.dir)
        folder_bad, fixed = store.check_folder(self.dir)      # S1A-11
        store.set_aside(self.dir, folder_bad)                 # S1A-R110: nothing below meets a FIFO, link or folder
        self.audit = SetupAudit(self.dir / "audit.jsonl", clock, fault=fault)
        for name, mode in fixed:
            self.audit.record("file_mode_fixed", file=name, was=oct(mode))
        self.audit.tidy()
        self.phones = PhoneStore(self.dir, clock, lambda: self.lapse.counted(), self.audit, fault=fault)
        if folder_bad and not self.phones.damaged:
            self.phones.damaged = True
            self.audit.record("store_damaged", file=",".join(folder_bad)[:200], why="not_a_plain_file")
        self.lapse = LapseClock(clock, self.dir / "clock.json", audit=self.audit,
                                store_floor=self.phones.max_counted, fault=fault)
        self.cert_path, self.key_path, made = certs.make_or_load(self.dir / "tls", clock, fault=fault)
        pem = self.cert_path.read_bytes()
        self.fingerprint_hex = certs.fingerprint_hex(pem)
        self.fingerprint_eye = certs.fingerprint_for_eye(pem)
        self.secret = self._secret_key()
        self.outbox: list = []
        self.eyes = eyes if eyes is not None else OutboxEyes(self.outbox)
        self.gate, self.gates = None, []      # the listeners' connection gates (server.make_gates; S1A-R109)
        self.link = None
        self.mind_up = False
        self.mind_status: dict = {}
        self.mode = "product"
        # pairing (2.7)
        self.attempts: dict = {}
        self.starts: deque = deque()
        self.window = None            # {"approver": id, "end": mono}
        self.code = None              # {"value", "born", "end"}  (memory only)
        self.used_code = None         # {"sha", "until", "attempt"}
        self.wrong, self.lockout_left, self.lockout_peer = 0, 0.0, None
        self._load_pairing()
        self._lockout_mark = clock.mono()
        self._lockout_saved = clock.mono()
        # the eyes as setupd believes them (from mindd's replies and events)
        self.layer, self.layer_up_mono, self.layer_until = None, None, None
        self.question = None          # the last `asked` event while a question is pending
        # unlock (2.8)
        self.holder, self.unlocked_mono, self.deadline_mono = None, None, None
        self.presence = None          # {"action", "phone", "asked", "until"}
        self.post_counts: dict = {}
        self.inflight: dict = {}
        self.inflight_total = 0
        self.changes: deque = deque(maxlen=64)
        self.change_seq = 0
        self._waiters: list = []
        self._last_lapse_check = None
        self._last_clock_save = clock.mono()
        self.audit.record("setup_start", phones=self.phones.count(), damaged=self.phones.damaged, new_certificate=made,
                          off_gap_s=round(self.lapse.start_gap, 3))
        self._lapse_at_start()
        self._apply_ring_state()
        self._start_mdns()

    def _start_mdns(self):
        """Publish risha.local (IPv4 only, CH-11) and listen for a name conflict; the robot never renames itself
        (DS17). On the robot the responder is the MdnsPort's (needs the robot)."""
        from .ports import NeedsRobot
        try:
            self.ports.mdns.on_conflict(self.name_conflict)
            for a in self.ports.network.addresses():
                if ":" not in a:
                    self.ports.mdns.publish(self.cfg.own_names[0], a)
        except NeedsRobot:
            pass

    def name_conflict(self, other=None):
        self.audit.record("name_conflict", name=self.cfg.own_names[0], other=str(other)[:64] if other else None)
        self.notice("all", "name_conflict", name=self.cfg.own_names[0])
        self.sign("name_conflict")
        self._kick()

    # ------------------------------------------------------------------ files
    def _secret_key(self) -> bytes:
        p = self.dir / "secret.key"
        try:
            data = store.read_plain(p)
            if len(data) == 32:
                return data
        except OSError:
            pass
        data = secrets.token_bytes(32)
        store.write_atomic(p, data, 0o600, fault=self.fault)
        return data

    def _load_pairing(self):
        def ok(d):
            return (isinstance(d, dict) and type(d.get("wrong")) is int and 0 <= d["wrong"] <= C.WRONG_MAX
                    and type(d.get("lockout_left_s")) in (int, float) and 0 <= d["lockout_left_s"] <= C.LOCKOUT_S)
        d, how = store.read_json(self.dir / "pairing.json", ok)
        if d is None and how == "bad":                       # stricter: a spoiled file is a full lockout
            self.audit.record("store_fallback", file="pairing.json", taken="lockout")
            self.wrong, self.lockout_left = 0, float(C.LOCKOUT_S)
            self._save_pairing()
        elif d is not None:
            self.wrong, self.lockout_left = d["wrong"], float(d["lockout_left_s"])

    def _save_pairing(self):
        store.write_atomic(self.dir / "pairing.json",
                           json.dumps({"wrong": self.wrong, "lockout_left_s": round(self.lockout_left, 3)}).encode(),
                           0o600, fault=self.fault)

    def notice(self, to: str, kind: str, **args):
        line = json.dumps({"ts": iso(self.clock.wall()), "to": to, "kind": kind, "args": args}, ensure_ascii=False)
        try:
            fd = open_append_nofollow(self.dir / "notices.jsonl")       # S1A-11: never through a link
            try:
                os.write(fd, (line + "\n").encode("utf-8"))
            finally:
                os.close(fd)
        except OSError:
            pass
        self.bump("notice")

    def notices_for(self, pid: str) -> list:
        me = self.phones.by_id(pid)
        seen = (me or {}).get("seen_upto") or ""
        out = []
        try:
            text = store.read_plain(self.dir / "notices.jsonl").decode("utf-8", "replace")
        except OSError:
            text = ""
        for line in text.splitlines():
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if isinstance(d, dict) and d.get("to") in ("all", pid) and str(d.get("ts", "")) > seen:
                out.append({"ts": d["ts"], "kind": d.get("kind"), "args": d.get("args") or {}})
        for n in self.phones.untold(pid):
            out.append({"ts": n["paired_at"], "kind": "phone_paired", "seq": n["seq"],
                        "args": {"name": n["name"], "by": n["by"], "paired_at": n["paired_at"]}})
        return out

    # ------------------------------------------------------------------ changes (long poll)
    def bump(self, kind: str):
        self.change_seq += 1
        self.changes.append((self.change_seq, kind))
        for fut in self._waiters:
            if not fut.done():
                fut.set_result(None)
        self._waiters = []

    async def wait_change(self, since: int, timeout: float) -> list:
        if self.change_seq <= since:
            fut = asyncio.get_running_loop().create_future()
            self._waiters.append(fut)
            try:
                await asyncio.wait_for(fut, timeout)
            except asyncio.TimeoutError:
                pass
        return sorted({k for s, k in self.changes if s > since})

    # ------------------------------------------------------------------ state
    def state(self) -> str:
        if self.phones.damaged:
            return "DAMAGED"
        if self.lockout_left > 0:
            return "LOCKED_OUT"
        if self.phones.count() == 0:
            return "NO_PHONE"
        if self.window:
            return "WINDOW"
        return "IDLE"

    def code_live(self) -> bool:
        return self.code is not None and self.clock.mono() < self.code["end"]

    def ring_wanted(self) -> bool:
        return self.state() in ("NO_PHONE", "WINDOW") and self.question is None

    def _ring_seconds(self) -> int:
        if self.state() == "WINDOW":
            return max(1, int(round(self.window["end"] - self.clock.mono())))
        return 0

    def _apply_ring_state(self):
        if self.ring_wanted() and self.layer != "ring":
            self.eyes.ring(True, self._ring_seconds(), "ring")

    def unlocked(self, pid) -> bool:
        return pid is not None and self.holder == pid and self.clock.mono() < self.deadline_mono

    def fresh(self, pid) -> bool:
        return self.unlocked(pid) and self.clock.mono() - self.unlocked_mono <= C.FRESH_S

    def token_for(self, cred_sha: str) -> str:
        return hmac.new(self.secret, cred_sha.encode(), hashlib.sha256).hexdigest()

    def sign(self, text: str):
        """A sign on the eyes for 10 s (2.8), skipped while a question is pending or the pairing ring is up."""
        if self.question is not None or self.layer == "ring" or self.presence is not None:
            return
        self.eyes.ring(True, C.SIGN_S, "frame", text)

    # ------------------------------------------------------------------ pairing (2.7)
    def pair_start(self, peer: str):
        """-> (status, attempt or why)."""
        now = self.clock.mono()
        self._expire_attempts()
        st = self.state()
        if st == "DAMAGED" or self.phones.count() + len(self.phones.pending) >= C.MAX_PHONES:
            return 409, "not_now"
        while self.starts and now - self.starts[0][0] >= 60:
            self.starts.popleft()
        live = [a for a in self.attempts.values() if not a.finished]
        if (len(live) >= C.ATTEMPTS_HELD_MAX or sum(1 for a in live if a.peer == peer) >= C.ATTEMPTS_LIVE_PER_PEER
                or sum(1 for t, p in self.starts if p == peer) >= C.STARTS_PER_PEER_MIN
                or len(self.starts) >= C.STARTS_ROBOT_MIN):
            self.audit.record("peer_limit", peer=peer, held=len(live))
            return 429, "busy"
        self.starts.append((now, peer))
        cookie = secrets.token_urlsafe(32)
        a = Attempt("a_" + secrets.token_hex(4), hashlib.sha256(cookie.encode()).hexdigest(), secrets.token_hex(32),
                    now, peer)
        self.attempts[a.id] = a
        self.audit.record("pair_start", attempt=a.id, peer=peer, state=st)
        return 200, (a, cookie)

    def attempt_by_cookie(self, cookie: str | None):
        if not cookie or len(cookie) > 64:
            return None
        h = hashlib.sha256(cookie.encode()).hexdigest()
        found = None
        for a in self.attempts.values():
            if hmac.compare_digest(a.cookie_sha, h) and not a.finished:
                found = a
        if found and self.clock.mono() - found.created_mono >= C.ATTEMPT_S:
            self._end_attempt(found, "timeout")
            return None
        return found

    def attempt_view(self, a) -> dict:
        state = a.state
        if state == "wait_approval" and a.two_devices:
            return {"state": "ended", "why": "two_devices", "tag": a.tag}
        return {"state": state, "why": a.why, "tag": a.tag}

    def _end_attempt(self, a, why):
        if not a.finished:
            a.finished, a.why = True, why
            if a.state not in ("paired",):
                a.state = "ended"
            self.audit.record("pair_attempt_ended", attempt=a.id, peer=a.peer, why=why)

    def _expire_attempts(self):
        now = self.clock.mono()
        for a in list(self.attempts.values()):
            if not a.finished and now - a.created_mono >= C.ATTEMPT_S:
                self._end_attempt(a, "timeout")
            if a.finished and now - a.created_mono >= C.ATTEMPT_S:
                self.attempts.pop(a.id, None)

    def on_crown(self, ev: dict):
        """A `crown` event from mindd (3.3, 3.6). Only holds of at least 3.0 s that started after the layer that
        asked for them went up do anything."""
        if (not linkproto.crown_event_ok(ev, self.clock.mono()) or ev["held_s"] < C.HOLD_S
                or self.question is not None):
            return "ignored"
        started, layer = float(ev["started"]), ev["layer"]
        if layer == "ring":
            if (self.layer != "ring" or self.layer_up_mono is None or started < self.layer_up_mono
                    or self.state() not in ("NO_PHONE", "WINDOW")):
                return "ignored"
            return self._new_code()
        if layer == "frame":
            p = self.presence
            if p is None or started < p["asked"] or self.clock.mono() >= p["until"]:
                return "ignored"
            return self._run_presence()
        # layer null: an idle hold (DS02, DS14)
        if self.state() == "IDLE" and self.presence is None:
            self.audit.record("idle_fingerprint")
            self.eyes.ring(True, C.IDLE_FINGERPRINT_S, "frame", "fingerprint")
            self.eyes.fingerprint(self.fingerprint_eye, C.IDLE_FINGERPRINT_S)
            return "fingerprint"
        return "ignored"

    def _new_code(self):
        if self.phones.count() + len(self.phones.pending) >= C.MAX_PHONES:       # S1A-09: no code past 4
            return "ignored"
        now = self.clock.mono()
        end = now + C.CODE_VALID_S
        if self.window:
            end = min(end, self.window["end"])                    # CH-06
        value = f"{secrets.randbelow(10 ** C.CODE_DIGITS):0{C.CODE_DIGITS}d}"
        self.code = {"value": value, "born": now, "end": end}
        secs = max(1, int(end - now))
        self.audit.record("pair_hold", state=self.state())
        self.eyes.code(value, secs)
        self.eyes.fingerprint(self.fingerprint_eye, secs)
        self.audit.record("pair_code_shown", seconds=secs)
        return "code"

    def submit_code(self, a: Attempt, given, name, fingerprint_checked):
        """-> (status, answer dict, cookie_to_set or None)."""
        if a.state != "wait":
            return 409, {"ok": False, "why": "not_now"}, None
        if fingerprint_checked is not True:
            return 400, {"ok": False, "why": "fingerprint_step"}, None
        others = self.phones.names() + [p.entry["name"] for p in self.phones.pending.values()]
        why = name_problem(name, others)
        if why:
            return 400, {"ok": False, "why": why}, None
        wrong_answer = {"ok": False, "why": "wrong_code"}
        given_s = given if type(given) is str else ""
        if not self.code_live() or self.state() not in ("NO_PHONE", "WINDOW"):
            # DS24: the same answer as a wrong code, after the same constant-time compare; not counted
            dummy = f"{secrets.randbelow(10 ** C.CODE_DIGITS):06d}"
            hmac.compare_digest(given_s.encode()[:16], dummy.encode())
            u = self.used_code
            if u and self.clock.mono() < u["until"] and hmac.compare_digest(
                    hashlib.sha256(given_s.encode()[:16]).hexdigest(), u["sha"]):
                return self._used_code_again(a, u)
            self.audit.record("pair_no_code", attempt=a.id, peer=a.peer)
            return 200, wrong_answer, None
        shape_ok = len(given_s) == C.CODE_DIGITS and given_s.isascii() and given_s.isdigit()
        right = hmac.compare_digest(given_s.encode()[:16], self.code["value"].encode()) and shape_ok
        if not right:
            self.wrong += 1
            self._save_pairing()                                    # DS21: before the answer
            self.audit.record("pair_code_wrong", attempt=a.id, peer=a.peer, count=self.wrong)
            if self.wrong >= C.WRONG_MAX:
                self._lockout(a.peer)
                return 200, {"ok": False, "why": "locked_out"}, None
            return 200, wrong_answer, None
        # the right code: dead for every other use; its hash kept until the window ends (DS06)
        until = self.window["end"] if self.window else self.code["born"] + C.CODE_VALID_S
        self.used_code = {"sha": hashlib.sha256(self.code["value"].encode()).hexdigest(), "until": until,
                          "attempt": a.id, "told": set()}
        self.code = None
        self.wrong = 0
        self._save_pairing()
        a.name = clean_name(name)
        a.code_entered_mono, a.code_entered_wall = self.clock.mono(), self.clock.wall()
        if self.state() == "NO_PHONE":
            pend = self.phones.add_pending(clean_name(name), "crown", a.id)
            a.pending, a.state = pend, "paired"
            self._end_attempt(a, "paired")
            return 200, {"ok": True, "state": "paired"}, pend.cred
        a.tag = "".join(secrets.choice(C.TAG_ALPHABET) for _ in range(4))
        a.state, a.approver = "wait_approval", self.window["approver"]
        self.bump("approval")
        return 200, {"ok": True, "state": "wait_approval", "tag": a.tag}, None

    def _used_code_again(self, b: Attempt, u: dict):
        x = self.attempts.get(u["attempt"])
        # S1A-R102: the first use by each other attempt is always written in full, whatever else is being sent; past
        # TWO_DEVICES_FULL of them for one code, and for a repeat, the line is `pair_used_code`, an attempt line
        kind = "pair_used_code"
        if b.id not in u["told"] and len(u["told"]) < C.TWO_DEVICES_FULL:
            u["told"].add(b.id)
            kind = "pair_two_devices"
        self.audit.record(kind, attempt=b.id, first=u["attempt"], peer=b.peer)
        if x is not None:
            if x.pending is not None and x.pending.cred_sha in self.phones.pending:
                self.phones.drop_pending(x.pending, "two_devices")
                x.state = "ended"
            elif x.state in ("wait_approval", "approved"):
                x.two_devices = True
                self.bump("approval")
        return 200, {"ok": False, "why": "used_code"}, None

    def _lockout(self, peer):
        self.code = None
        self.lockout_left = float(C.LOCKOUT_S)
        self.lockout_peer = peer
        self._lockout_mark = self.clock.mono()
        self._save_pairing()
        self.audit.record("pair_lockout", peer=peer, seconds=C.LOCKOUT_S)
        if self.window:
            self._end_window("lockout")
        self.eyes.clear()
        self.layer = None
        self.eyes.ring(True, C.SIGN_S, "frame", "pairing_closed")
        self.notice("all", "pairing_closed", address=peer, minutes=C.LOCKOUT_S // 60)

    def finish(self, a: Attempt):
        if a.finished or a.state != "approved":
            return 409, {"ok": False, "why": "not_now"}, None
        if self.phones.count() + len(self.phones.pending) >= C.MAX_PHONES:      # S1A-09: never past 4
            self.audit.record("pair_finish_refused", attempt=a.id, why="full")
            self._end_attempt(a, "full")
            self.bump("approval")
            return 409, {"ok": False, "why": "full"}, None
        pend = self.phones.add_pending(a.name, a.approver, a.id)
        a.pending, a.state = pend, "paired"
        self._end_attempt(a, "paired")
        return 200, {"ok": True, "state": "paired"}, pend.cred

    def confirm_pending(self, pend):
        """The new phone's first request with its cookie (DS12): the entry becomes real."""
        if self.clock.mono() - pend.created_mono > C.PENDING_S:
            self.phones.drop_pending(pend, "late")
            return None
        if self.phones.count() >= C.MAX_PHONES:                                 # S1A-09: dropped, audited
            self.phones.drop_pending(pend, "full")
            self.bump("pairing")
            return None
        entry = self.phones.confirm_pending(pend)
        self.used_code = None
        if self.window:
            self._end_window("paired")
        self.eyes.clear()
        self.layer = None
        self.sign("phone_paired")
        self.bump("phones")
        return entry

    def approve(self, pid: str, aid: str, allow: bool, tag: str):
        a = self.attempts.get(aid)
        if (not self.window or self.window["approver"] != pid or a is None or a.finished
                or a.state != "wait_approval"):
            return 409, {"ok": False, "why": "not_now"}
        if a.two_devices:
            return 409, {"ok": False, "why": "two_devices"}
        if allow is False:
            self.audit.record("pair_refused", attempt=a.id, by=pid)
            self._end_attempt(a, "refused")
            return 200, {"ok": True}
        if not hmac.compare_digest(str(tag).encode()[:8], (a.tag or "").encode()):
            self.audit.record("pair_tag_wrong", attempt=a.id, by=pid)
            return 409, {"ok": False, "why": "tag_wrong"}
        a.state = "approved"
        self.audit.record("pair_approved", attempt=a.id, by=pid)
        return 200, {"ok": True}

    def waiting_for(self, pid: str) -> list:
        if not self.window or self.window["approver"] != pid:
            return []
        out = []
        for a in self.attempts.values():
            if not a.finished and a.state in ("wait_approval", "approved"):
                out.append({"attempt": a.id, "name": a.name, "address": a.peer, "state": a.state,
                            "entered_at": iso(a.code_entered_wall), "two_devices": a.two_devices})
        return out

    def open_window(self, pid: str):
        if self.state() != "IDLE" or self.phones.count() + len(self.phones.pending) >= C.MAX_PHONES:
            return 409, "not_now"
        self.window = {"approver": pid, "end": self.clock.mono() + C.WINDOW_S}
        self.audit.record("pair_window", by=pid, seconds=C.WINDOW_S)
        self.presence = None
        self._apply_ring_state()
        self.bump("pairing")
        return 200, None

    def _end_window(self, why):
        self.window = None
        self.code = None
        self.audit.record("pair_window_end", why=why)
        for a in self.attempts.values():
            if not a.finished and a.state in ("wait", "wait_approval", "approved"):
                self._end_attempt(a, "window_end")
        if self.layer == "ring":
            self.eyes.clear()
            self.layer = None
        self.bump("pairing")

    # ------------------------------------------------------------------ unlock (2.8) and presence
    def unlock(self, pid: str):
        prev = self.holder if self.unlocked(self.holder) else None
        now = self.clock.mono()
        if prev and prev != pid:
            self.audit.record("holder_change", old=prev, new=pid)
            if self.window and self.window["approver"] == prev:
                self._end_window("holder_change")
        if self.presence and self.presence["phone"] != pid:                    # S1A-03: not the new holder's
            self._drop_presence("holder_change")
        self.holder, self.unlocked_mono, self.deadline_mono = pid, now, now + C.UNLOCK_S
        self.audit.record("unlock", phone=pid)
        kind = "unlock_moved" if prev and prev != pid else "unlocked"
        self.notice("all", kind, phone=self.phones.by_id(pid)["name"])
        self.sign(kind)
        self.bump("unlock")

    def lock(self, by: str):
        """POST /api/lock (S1A-04): only the holder ends its own unlock; another phone takes the unlock first."""
        if self.holder is None or not self.unlocked(self.holder):
            return 200, None
        if by != self.holder:
            self.audit.record("lock_refused", phone=self.holder, by=by, why="not_holder")
            return 409, "not_holder"
        self.clear_unlock("lock", by=by)
        return 200, None

    def clear_unlock(self, why: str, send_lock=True, by=None):
        pid = self.holder
        if pid is None:
            return
        self.holder = self.unlocked_mono = self.deadline_mono = None
        self.audit.record("lock" if why == "lock" else "unlock_ended", phone=pid, why=why, by=by)
        if self.window and self.window["approver"] == pid:
            self._end_window("unlock_ended")
        if self.presence and self.presence["phone"] == pid:
            self._drop_presence("unlock_ended")
        if send_lock:
            self.outbox.append(("lock", {"phone": pid}))
        self.bump("unlock")

    def ask_presence(self, pid: str, action: str):
        if self.layer == "ring" or self.question is not None or self.state() in ("NO_PHONE", "WINDOW"):
            return 409, "not_now"
        now = self.clock.mono()
        self.presence = {"action": action, "phone": pid, "asked": now, "until": now + C.PRESENCE_S}
        self.audit.record("presence_asked", action=action, phone=pid)
        self.eyes.ring(True, C.PRESENCE_S, "frame", "presence")
        self.bump("presence")
        return 202, None

    def _drop_presence(self, why):
        if self.presence:
            self.audit.record("presence_dropped", action=self.presence["action"], why=why)
            self.presence = None
            if self.layer == "frame":
                self.eyes.clear()
                self.layer = None
            self.bump("presence")

    def _run_presence(self):
        p, self.presence = self.presence, None
        if not self.fresh(p["phone"]):                                         # S1A-03: FRESH, then the hold
            self.audit.record("presence_dropped", action=p["action"], why="not_fresh")
            if self.layer == "frame":
                self.eyes.clear()
                self.layer = None
            self.bump("presence")
            return "ignored"
        self.audit.record("presence_ok", action=p["action"], phone=p["phone"])
        if p["action"] == "sign_out_all":
            if not self.phones.by_id(p["phone"]):
                return "ignored"
            gone = self.phones.sign_out_others(p["phone"])
            self.audit.record("phones_signed_out", by=p["phone"], count=len(gone))
            self.clear_unlock("signed_out")
            self.notice("all", "phones_signed_out", count=len(gone))
            self.eyes.clear()
            self.layer = None
            self.sign("phones_signed_out")
            self.bump("phones")
        return "presence"

    def remove_phone(self, by: str, pid: str):
        p = self.phones.by_id(pid)
        if p is None:
            return 404, "no_phone"
        if self.phones.count() <= 1:
            return 409, "last_phone"                                  # CH-32
        self.phones.remove(pid)
        self.audit.record("phone_removed", phone=pid, by=by)
        if self.holder == pid:
            self.clear_unlock("unpaired")
        self.notice("all", "phone_removed", name=p["name"])
        self.sign("phone_removed")
        self.bump("phones")
        return 200, None

    def lapse_phone(self, p):
        self.phones.lapse(p)
        self.audit.record("session_lapsed", phone=p["id"])
        if self.holder == p["id"]:
            self.clear_unlock("lapsed")
        self.notice("all", "phone_lapsed", name=p["name"])

    def _lapse_at_start(self):
        for p in self.phones.entries():
            if not p.get("lapsed") and p.get("cred_sha256") and self.phones.is_lapsed(p):
                self.audit.record("lapse_at_start", phone=p["id"], gap_s=round(self.lapse.start_gap, 3))
                self.lapse_phone(p)

    # ------------------------------------------------------------------ the 1 s tick (2.14)
    def tick(self):
        now = self.clock.mono()
        self.audit.roll()
        self.audit.tidy_if_due()                                                 # S1A-R103
        for g in self.gates:
            g.tick()
        if self.code and now >= self.code["end"]:
            self.code = None
        if self.used_code and now >= self.used_code["until"]:
            self.used_code = None
        if self.window and now >= self.window["end"]:
            self._end_window("timeout")
        self._expire_attempts()
        for pend in list(self.phones.pending.values()):
            if now - pend.created_mono > C.PENDING_S:
                self.phones.drop_pending(pend, "never_confirmed")
                self.bump("pairing")
        if self.lockout_left > 0:
            self.lockout_left = max(0.0, self.lockout_left - (now - self._lockout_mark))
            self._lockout_mark = now
            if self.lockout_left == 0:
                self.wrong = 0
                self._save_pairing()
                self.audit.record("pair_lockout_end")
                self._apply_ring_state()
            elif now - self._lockout_saved >= C.LOCKOUT_SAVE_S:
                self._save_pairing()
                self._lockout_saved = now
        else:
            self._lockout_mark = now
        if self.holder and now >= self.deadline_mono:
            self.clear_unlock("deadline")
        if self.presence and now >= self.presence["until"]:
            self._drop_presence("timeout")
        if self.layer == "frame" and self.layer_until is not None and now >= self.layer_until:
            self.layer = None
        if self._last_lapse_check is None or now - self._last_lapse_check >= 3600:
            self._last_lapse_check = now
            for p in self.phones.entries():
                if not p.get("lapsed") and p.get("cred_sha256") and self.phones.is_lapsed(p):
                    self.lapse_phone(p)
        if now - self._last_clock_save >= C.CLOCK_SAVE_S:
            self.lapse.save()
            self._last_clock_save = now

    def stop(self):
        self._save_pairing()
        self.lapse.save()
        self.audit.roll(force=True)
        self.audit.record("setup_stop")
        self.release_lock()

    # ------------------------------------------------------------------ the link (3.2)
    async def mind(self, op: str, **args) -> dict:
        if self.link is None or not self.mind_up:
            raise MindDown()
        reply = await self.link.request(op, **args)
        if not reply.get("ok"):
            raise MindRefused(reply.get("error"))
        return reply

    def _kick(self):
        """After an event: send what it queued now, not at the next tick."""
        if self.outbox:
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                return
            loop.create_task(self.flush())

    async def flush(self):
        """Send the queued eye pictures and lock verbs, in order. With the link down they are dropped: mindd owns
        the eyes and a brain restart locks; on reconnect setupd re-sends the ring its state needs."""
        if getattr(self, "_flush_lock", None) is None:
            self._flush_lock = asyncio.Lock()
        async with self._flush_lock:
            await self._flush()

    async def _flush(self):
        while self.outbox:
            op, args = self.outbox.pop(0)
            if self.link is None or not self.mind_up:
                if op == "setup_ring" and args.get("on"):
                    self.layer = None
                continue
            try:
                reply = await self.link.request(op, **args)
            except MindDown:
                self.layer = None
                continue
            if op == "setup_ring":
                if reply.get("ok") and args["on"]:
                    self.layer = args.get("kind", "ring")
                    self.layer_up_mono = self.clock.mono()
                    secs = args.get("seconds", 0)
                    self.layer_until = (self.clock.mono() + secs) if (secs and self.layer == "frame") else None
                    if self.presence and args.get("text") == "presence":
                        self.presence["asked"] = self.clock.mono()
                elif reply.get("ok"):
                    self.layer = None
                else:
                    self.layer = None
            elif op == "clear_setup" and reply.get("ok"):
                self.layer = None

    async def ping(self):
        """Review S1A-12: every MIND_PING_S ask mindd for its status; no answer within the link's timeout closes
        the link (MindLink), so a brain that went silent shows as "the brain is not running"."""
        now = self.clock.mono()
        if self.link is None or not self.mind_up or now - getattr(self, "_last_ping", -1e18) < C.MIND_PING_S:
            return
        self._last_ping = now
        try:
            st = await self.link.request("status")
        except MindDown:
            return
        if st.get("ok"):
            self._take_status(st)

    def _take_status(self, st: dict) -> dict:
        """mindd's status, checked like its events (S1A-R106): a value of the wrong shape is dropped and audited."""
        st, bad = linkproto.status_checked(st)
        st.setdefault("question", None)
        if bad:
            self._link_refused("status:" + ",".join(bad))
        self.mind_status = st
        return st

    def _link_refused(self, what: str):
        self._bad_events = getattr(self, "_bad_events", 0) + 1
        if self._bad_events in (1, 10, 100, 1000):
            self.audit.record("link_event_refused", ev=what, count=self._bad_events)

    async def on_link_up(self):
        self.mind_up = True
        self.audit.record("link_up")
        try:
            st = await self.link.request("status")
            if st.get("ok"):
                self.question = self._take_status(st)["question"]
        except MindDown:
            pass
        self.layer = None
        self._apply_ring_state()
        await self.flush()
        self.bump("mind")

    def on_link_down(self):
        if self.mind_up:
            self.audit.record("link_down")
        self.mind_up = False
        self.layer = None
        self.question = None
        self.bump("mind")

    def on_event(self, ev: dict):
        if not linkproto.event_ok(ev, self.clock.mono()):                      # S1A-08: shapes and values first
            self._link_refused(str(ev.get("ev"))[:32])
            return
        name = ev.get("ev")
        if name == "asked":
            self.question = ev
            self.code = None
            self._drop_presence("question")
            self.layer = None
            self.bump("question")
        elif name == "ring_down":
            self.layer = None
            if ev.get("why") == "question":
                self.code = None
                self._drop_presence("question")
        elif name in ("answered", "question_ended"):
            self.question = None
            if name == "question_ended" and ev.get("why") == "holder_change":
                self.notice("all", "question_ended_holder_change")
            self._apply_ring_state()                            # DC11, DS08: the ring comes back
            self.bump("question")
        elif name == "unlock_ended":
            if self.holder:
                self.clear_unlock("mind_" + str(ev.get("why") or "ended"), send_lock=False)
        elif name == "crown":
            self.on_crown(ev)
        elif name == "notice":
            self.notice("all", "brain_notice", what=str(ev.get("kind") or ""))
        self._kick()
