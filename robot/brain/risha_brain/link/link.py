"""Link: the brain's end of the spine link (PROTOCOL.md sections 5, 6 and 11, checklist B1 to B10).

    link = Link("tcp://127.0.0.1:27182")        # or "/dev/ttyACM0", or Link(transport=...)
    hello = await link.connect()                  # 0x00, HELLO every 250 ms until HELLO_ACK OK
    ack = await link.command("LEASE", mask=0x1C, lease_ms=2000)
    link.subscribe(lambda name, fields: ...)      # STATE, SENSORS, EVENT, LOG, STATUS, LINK_UP, LINK_DOWN
    await link.close()

Heartbeat (B2; spec safety_limits.brain_heartbeat.jitter_rule: gaps under 80 ms, and "if bring-up shows
pauses over 50 ms, the heartbeat moves to a real-time helper thread or native process"). Over a real TCP
socket or serial device the heartbeat is sent by a helper process (hb_helper.py) with its own interpreter, so
that nothing the brain process does (a burst of model stream messages, a slow tool, the garbage collector,
logging, a long call that holds the interpreter lock) can delay it. The review re-check saw a 101 ms gap and a
spine link-lost report in a paid run; scripts/hb_stress.py reproduces such gaps without the helper.

The helper is not a free-running clock. The brain's event loop checks in every 20 ms (`_checkin_loop`), and the
helper sends a heartbeat only while the last check-in is younger than `loop_stall_limit_s` (1.0 s). A loop
that is dead or stuck therefore stops the heartbeat at most 1.0 s after its last check-in (plus one helper
tick of 50 ms at most), and the spine declares the link lost heartbeat_lost_ms (100 ms) after the last
heartbeat: 1.15 s at most, inside the 2 s motion lease. If the brain process dies, the helper ends at its next tick. Every frame written to the device, from
either process, holds one lock, so frames never interleave, and the shared stream counter (PROTOCOL.md 6.1) is
changed only under that lock. In-process transports (tests, simulated time), or a helper that does not start
within 2 s, keep the heartbeat on the event loop as before.
"""
from __future__ import annotations

import asyncio
import logging
import mmap
import os
import struct
import subprocess
import sys
import time
from dataclasses import dataclass

from . import codec
from .codec import CONSTANTS, ENUMS, MESSAGES_BY_NAME
from . import hb_helper as H
from .transport import open_transport
from ..paths import load_limits

log = logging.getLogger("risha.link")

RESPONSES = ("ACK", "HELLO_ACK", "STATUS", "JOINT_LIMITS", "MOTION_LIMITS", "SAFETY_LIMITS", "LIMITS_EXT")
UNSOLICITED = ("STATE", "SENSORS", "EVENT", "LOG")
_RES_OK = ENUMS["result"]["OK"]
_RES_CLAMPED = ENUMS["result"]["OK_CLAMPED"]


class LinkError(Exception):
    """Base class for link failures."""


class LinkDown(LinkError):
    """The link is not up, or it was lost while a command was waiting."""


class VersionMismatch(LinkError):
    """The spine speaks another major protocol version; the brain must not run (B1)."""


class CommandAbandoned(LinkError):
    """The command was given up because STOP was sent (it is never retried afterwards)."""


class Preempted(CommandAbandoned):
    """Fix round 8 (W8.1): the command waiting for its answer was given up because the hold on speech sent its HALT
    ahead of it (Link.request(..., _urgent=True)). Link.request sends a command that moves nothing (a light, a status
    read, a fault clear) again, as a new command, once the HALT is answered; a movement command is given up for good
    (GateHeld)."""


class GateHeld(CommandAbandoned):
    """Fix round 7 (W7.1): a movement command given up before it was written, because the body's gate no longer
    lets it through (someone spoke, or a stop came, while it waited for the link), or because a STOP was sent
    while it waited for the link. Nothing was written."""


# fix round 7 (W7.1): the commands that can make a motor move (PROTOCOL.md 8); body/gate.py uses the same set
MOTION_NAMES = frozenset({"LEASE", "RENEW", "JOINT_MOVE", "POSTURE", "WHEEL_MOVE", "WHEEL_VELOCITY", "KNOCK",
                          "DEV_HIP_MOVE"})


@dataclass(frozen=True)
class Ack:
    """The spine's answer to a command."""
    command: str
    result: str           # name from enum 'result', e.g. "OK", "ERR_NO_LEASE"
    detail: int
    seq: int

    @property
    def ok(self) -> bool:
        return self.result in ("OK", "OK_CLAMPED")

    @property
    def clamped(self) -> bool:
        return self.result == "OK_CLAMPED"


class _Pending:
    __slots__ = ("msg_id", "seq", "response", "fut")

    def __init__(self, msg_id, seq, response, fut):
        self.msg_id, self.seq, self.response, self.fut = msg_id, seq, response, fut


class Link:
    # Brain-side figures (not in the spec): how long the event loop may go without checking in before the
    # helper stops the heartbeat, and how often the loop checks in. The limit is longer than the loop stalls
    # the stress test measured (scripts/hb_stress.py: up to 0.64 s on a shared computer at load 8 to 16, the
    # brain at the lowest priority) and short enough that a stuck brain loses the link within
    # 1.0 + 0.05 + 0.1 = 1.15 s of its last check-in, inside the 2 s motion lease (spec bodyd_lease_s)
    # (FIXES-leftovers-brain.md item b).
    LOOP_STALL_LIMIT_S = 1.0
    LOOP_CHECKIN_S = 0.02
    HELPER_START_S = 2.0

    def __init__(self, url: str | None = None, *, transport=None, heartbeat: bool = True,
                 auto_reconnect: bool = True, alive_line=None, read_limits: bool = True,
                 heartbeat_helper: bool | None = None):
        if (url is None) == (transport is None):
            raise ValueError("give a url or a transport")
        self.url = url
        self._transport = transport if transport is not None else open_transport(url)
        self._heartbeat_enabled = heartbeat
        self.auto_reconnect = auto_reconnect
        self._alive_line = alive_line          # object with set(bool): the brain-alive GPIO (hardware only)
        self._read_limits = read_limits
        self.is_up = False
        self.hello: dict | None = None
        self.limits: dict | None = None        # {"joints": [8], "motion": MOTION_LIMITS, "safety": SAFETY_LIMITS} as reported
        self.limits_ok: bool | None = None     # reported limits match HELLO_ACK limits_crc32
        # Q22 (protocol 2.1): HELLO_ACK limits_ext_crc32 against the value this brain computes from its own
        # limits.json (and, with read_limits, against the LIMITS_EXT pages the spine reports). False or None after
        # a link-up: the body refuses every motion tool (Body.limits_mismatch).
        self.limits_ext_ok: bool | None = None
        self.limits_ext_own: int | None = None
        self.limits_ext_reported: int | None = None
        self._ext_override = False
        # fix round 6 (G1): the body installs a check here that counts any movement command sent around its gate
        # (Body._send). It only records: raw protocol tests send commands directly on purpose.
        self.motion_tripwire = None
        self.stats = {"tx_frames": 0, "rx_frames": 0, "rx_errors": 0, "retries": 0, "link_failures": 0,
                      "unmatched": 0, "gaps": {n: 0 for n in UNSOLICITED}, "reconnects": 0,
                      "hb_max_gap_ms": 0.0, "hb_late": 0}
        self._subs: list = []
        self._reader = codec.FrameReader(codec.SPINE_TO_BRAIN)
        self._cmd_seq = 0
        self._stream_seq = 0
        # fix round 8 (W8.1): "halt" is the slot of the hold's urgent HALT, sent the way STOP is sent
        self._slots: dict[str, _Pending | None] = {"cmd": None, "stop": None, "halt": None}
        self._stream_pending: dict[tuple, asyncio.Future] = {}
        self._stream_misses = 0
        self._cmd_lock = asyncio.Lock()
        self._stopping = 0
        self._stop_epoch = 0                   # fix round 7 (W7.1): how many STOPs have been sent
        # fix round 8 (W8.1): an urgent HALT (the hold on speech) does not wait for the command lock; while one is on
        # the link, no other retried command is written (stop-and-wait, PROTOCOL.md 6.2)
        self._halting = 0
        self._halt_lock = asyncio.Lock()
        self._halt_free = asyncio.Event()
        self._halt_free.set()
        self.preempted_by_halt = 0             # commands given up because an urgent HALT went first, counted
        self.gate_held_on_link = 0             # movement commands given up at the link (W7.1), counted
        self._closed = False
        self._open = False
        self._rx_task = self._hb_task = self._reconnect_task = None
        self._next_unsolicited: dict[str, int | None] = {n: None for n in UNSOLICITED}
        self._last_rx = 0.0
        self._ack_timeout = CONSTANTS["ack_timeout_ms"] / 1000.0
        self._max_retries = CONSTANTS["max_retries"]
        self._hello_retry = CONSTANTS["hello_retry_ms"] / 1000.0
        self._hb_period = CONSTANTS["heartbeat_period_ms"] / 1000.0
        # spec safety_limits.brain_heartbeat.jitter_rule: the brain keeps heartbeat gaps under 80 ms
        # (limits.json link.heartbeat_gap_max_ms); a longer gap is counted and logged, never hidden
        self.hb_gap_max_s = CONSTANTS["heartbeat_gap_max_ms"] / 1000.0
        self._last_hb: float | None = None
        self.silence_limit_s = 3 * CONSTANTS["heartbeat_lost_ms"] / 1000.0
        # the heartbeat helper process (see the module text); None: used when the transport has a descriptor
        self._helper_wanted = heartbeat_helper
        self.loop_stall_limit_s = self.LOOP_STALL_LIMIT_S
        self._helper: subprocess.Popen | None = None
        self._shm_fd: int | None = None
        self._lock: H.DevLock | None = None
        self._shm: mmap.mmap | None = None
        self._dev_fd: int | None = None           # the device descriptor while the helper is in use
        self._helper_seen = {"late": 0, "watchdog": 0, "werr": 0}
        self.stats.update(hb_helper=False, hb_stopped_by_watchdog=0, hb_helper_write_errors=0)

    # ------------------------------------------------------------ public

    def subscribe(self, fn):
        """fn(name, fields) for every unsolicited frame, for a STATUS fetched after an event gap, and
        for the pseudo-frames LINK_UP (fields: HELLO_ACK) and LINK_DOWN (fields: {"reason": str}).
        Returns a function that removes the subscription."""
        self._subs.append(fn)
        return lambda: self._subs.remove(fn) if fn in self._subs else None

    async def connect(self, timeout: float = 10.0) -> dict:
        """Open the transport and bring the link up. Returns the HELLO_ACK fields."""
        self._closed = False
        try:
            await asyncio.wait_for(self._open_transport(), timeout)
            return await asyncio.wait_for(self._hello_until_up(), timeout)
        except asyncio.TimeoutError:
            raise LinkDown(f"no HELLO_ACK within {timeout} s") from None

    async def close(self):
        self._closed = True
        self._set_down("closed", notify=self.is_up)
        self._stop_helper()
        for t in (self._reconnect_task, self._hb_task, self._rx_task):
            if t is not None and t is not asyncio.current_task():
                t.cancel()
        self._reconnect_task = self._hb_task = self._rx_task = None
        if self._alive_line is not None:
            self._alive_line.set(False)
        if self._open:
            self._open = False
            await self._transport.close()

    def stop_heartbeat(self):
        """Stop sending heartbeats now, until the next link comes up (the brain-lost tools use this to play a
        hung brain). Nothing else changes. With the helper, no heartbeat leaves after this returns."""
        if self._shm is not None:
            with self._dev_lock():
                self._shm[H.OFF_EN] = 0
        if self._hb_task is not None:
            self._hb_task.cancel()

    @property
    def heartbeat_helper_active(self) -> bool:
        return self._shm is not None

    async def request(self, name: str, *, _gate=None, _urgent: bool = False, **fields) -> tuple[str, dict]:
        """Send a retried command (stop-and-wait) and return (response name, fields).

        Raises ValueError for a field outside its catalogue range (the brain refuses to send it),
        LinkDown when the link is down or three attempts get no answer, CommandAbandoned when STOP
        was sent meanwhile.

        Fix round 7 (W7.1): `_gate` is the body's gate for this command (a function: may it still go?). It is asked
        again once the command holds the link, right before the frame is written, and before every retry. A
        movement command also gives up when a STOP was sent while it waited for the link. Either way GateHeld is
        raised and nothing is written.

        Fix round 8 (W8.1): `_urgent=True` (only for HALT: the hold on speech) sends the HALT the way STOP is sent: it
        does not wait for the command lock, and a command still waiting for its answer is given up (Preempted). That
        command, if it moves nothing, is sent again as a new command once the HALT is answered; a movement command is
        given up for good (GateHeld). While an urgent HALT is on the link no other retried command is written."""
        if self.motion_tripwire is not None:
            self.motion_tripwire(name)
        msg = MESSAGES_BY_NAME[name]
        if not msg.get("retry"):
            raise ValueError(f"{name} is not a retried command; use stream()")
        if name == "STOP":
            return await self._stop_request()
        if msg["needs_link"] and not self.is_up:
            raise LinkDown(f"{name}: the link is down")
        if _urgent:
            if name != "HALT":
                raise ValueError("only HALT may be sent urgently")
            return await self._halt_request(fields)
        epoch = self._stop_epoch
        async with self._cmd_lock:
            while True:
                while self._halting:                        # (W8.1) an urgent HALT goes first
                    await self._halt_free.wait()
                if self._stopping:
                    raise CommandAbandoned(f"{name} given up: STOP in progress")
                if name in MOTION_NAMES and self._stop_epoch != epoch:
                    self.gate_held_on_link += 1
                    raise GateHeld(f"{name} given up: STOP sent while it waited for the link")
                if _gate is not None and not _gate():
                    self.gate_held_on_link += 1
                    raise GateHeld(f"{name} given up: held while it waited for the link")
                try:
                    return await self._transact("cmd", name, fields, gate=_gate)
                except Preempted:
                    self.preempted_by_halt += 1
                    if name in MOTION_NAMES:
                        self.gate_held_on_link += 1
                        raise GateHeld(f"{name} given up: the hold's HALT went first") from None
                    if msg["needs_link"] and not self.is_up:
                        raise LinkDown(f"{name}: the link is down") from None
                    # a command that moves nothing (a light, a status read): sent again after the HALT

    async def command(self, name: str, *, _gate=None, _urgent: bool = False, **fields) -> Ack:
        """request() for commands answered by ACK."""
        rname, f = await self.request(name, _gate=_gate, _urgent=_urgent, **fields)
        if rname != "ACK":
            raise LinkError(f"{name} answered with {rname}")
        return Ack(name, codec.enum_name("result", f["result"]), f["detail"], f["seq"])

    async def stop(self) -> Ack:
        """STOP: allowed at any time. A command waiting for its answer is given up, not retried."""
        rname, f = await self._stop_request()
        return Ack("STOP", codec.enum_name("result", f["result"]), f["detail"], f["seq"])

    async def stream(self, name: str, *, _gate=None, **fields) -> Ack | None:
        """Send RENEW or WHEEL_VELOCITY (never retried). Returns the Ack, or None if none came in
        time; three misses in a row are a link failure. `_gate` as for request(): asked right before the write
        (a stream frame never waits for the link's lock)."""
        if self.motion_tripwire is not None:
            self.motion_tripwire(name)
        msg = MESSAGES_BY_NAME[name]
        if msg.get("retry") or msg["response"] is None:
            raise ValueError(f"{name} is not a stream command")
        if not self.is_up:
            raise LinkDown(f"{name}: the link is down")
        if _gate is not None and not _gate():
            self.gate_held_on_link += 1
            raise GateHeld(f"{name} given up: held before it was written")
        seq = self._next_stream_seq()
        frame = codec.encode(name, dict(fields, seq=seq))
        fut = asyncio.get_running_loop().create_future()
        key = (msg["id"], seq)
        self._stream_pending[key] = fut
        self._write(frame)
        try:
            f = await asyncio.wait_for(fut, self._ack_timeout)
        except asyncio.TimeoutError:
            self._stream_misses += 1
            if self._stream_misses >= 1 + self._max_retries:
                self._link_failure(f"{self._stream_misses} {name} frames in a row unanswered")
            return None
        except LinkDown:
            return None
        finally:
            self._stream_pending.pop(key, None)
        self._stream_misses = 0
        return Ack(name, codec.enum_name("result", f["result"]), f["detail"], seq)

    async def status(self) -> dict:
        """GET_STATUS (works without the link, even in BOOT)."""
        name, f = await self.request("GET_STATUS")
        if name != "STATUS":
            raise LinkError(f"GET_STATUS answered with {name} result {f.get('result')}")
        return f

    # ------------------------------------------------------- transactions

    def _next_cmd_seq(self) -> int:
        self._cmd_seq = (self._cmd_seq + 1) & 0xFF
        return self._cmd_seq

    async def _stop_request(self):
        self._stopping += 1
        self._stop_epoch += 1                  # (W7.1) a movement command still waiting for the link gives up
        try:
            for slot in ("cmd", "halt"):           # (W8.1) an urgent HALT waiting for its answer is given up too
                p = self._slots[slot]
                if p is not None and not p.fut.done():
                    p.fut.set_exception(CommandAbandoned("given up: STOP sent"))
            if not self._open:
                raise LinkDown("STOP: the transport is not open")
            while self._slots["stop"] is not None:          # two STOPs at once: one after the other
                await asyncio.sleep(0)
            return await self._transact("stop", "STOP", {})
        finally:
            self._stopping -= 1

    async def _halt_request(self, fields: dict):
        """Fix round 8 (W8.1): the hold's HALT, sent the way STOP is sent. A command waiting for its answer is given
        up first (Preempted), so that at most one retried command besides STOP waits for an answer (PROTOCOL.md
        6.2). Two urgent HALTs go one after the other. During a STOP the HALT is not sent (the STOP is stronger)."""
        if self._stopping:
            raise CommandAbandoned("HALT given up: STOP in progress")
        self._halting += 1
        self._halt_free.clear()
        try:
            p = self._slots["cmd"]
            if p is not None and not p.fut.done():
                p.fut.set_exception(Preempted("given up: the hold's HALT went first"))
            async with self._halt_lock:
                if self._stopping:
                    raise CommandAbandoned("HALT given up: STOP in progress")
                return await self._transact("halt", "HALT", fields)
        finally:
            self._halting -= 1
            if not self._halting:
                self._halt_free.set()

    async def _transact(self, slot: str, name: str, fields: dict, gate=None) -> tuple[str, dict]:
        msg = MESSAGES_BY_NAME[name]
        seq = self._next_cmd_seq()
        frame = codec.encode(name, dict(fields, seq=seq))    # ValueError: out of range, refused here
        fut = asyncio.get_running_loop().create_future()
        self._slots[slot] = _Pending(msg["id"], seq, msg["response"], fut)
        try:
            for attempt in range(1 + self._max_retries):
                if attempt:
                    if gate is not None and not gate():
                        # (W7.1) held since the first try: no retry; the hold's HALT is waiting for the link
                        self.gate_held_on_link += 1
                        raise GateHeld(f"{name} given up before a retry: held")
                    self.stats["retries"] += 1
                self._write(frame)
                try:
                    rname, f = await asyncio.wait_for(asyncio.shield(fut), self._ack_timeout)
                except asyncio.TimeoutError:
                    continue
                if rname == "ACK" and f["result"] == ENUMS["result"]["ERR_NO_LINK"] and self.is_up \
                        and name != "HELLO":
                    self._link_failure(f"{name} answered ERR_NO_LINK")
                return rname, f
            if name != "HELLO":
                self._link_failure(f"{name}: no response after {1 + self._max_retries} attempts")
            raise LinkDown(f"{name}: no response after {1 + self._max_retries} attempts")
        finally:
            if not fut.done():
                fut.cancel()
            elif not fut.cancelled():
                fut.exception()                                # mark retrieved
            self._slots[slot] = None

    def _write(self, data: bytes):
        try:
            if self._shm is not None:
                # with the helper every frame goes straight to the descriptor under the shared lock (the
                # asyncio transport's own buffer is never used then, so frames cannot interleave)
                with self._dev_lock():
                    H.fd_write(self._dev_fd, data)
            else:
                self._transport.write(data)
            self.stats["tx_frames"] += 1
        except (ConnectionError, OSError) as e:
            raise LinkDown(f"write failed: {e}") from e

    def _next_stream_seq(self) -> int:
        """The stream counter (HEARTBEAT, RENEW, WHEEL_VELOCITY); shared with the helper when it runs."""
        if self._shm is not None:
            with self._dev_lock():
                seq = (self._shm[H.OFF_SEQ] + 1) & 0xFF
                self._shm[H.OFF_SEQ] = seq
            self._stream_seq = seq
            return seq
        self._stream_seq = (self._stream_seq + 1) & 0xFF
        return self._stream_seq

    def _dev_lock(self):
        return self._lock

    # ----------------------------------------------------- heartbeat helper

    async def _start_helper(self):
        """Start hb_helper.py for the transport just opened. Falls back to the event-loop heartbeat when the
        transport has no descriptor, the loop runs in simulated time, or the helper is not ready in 2 s."""
        self._stop_helper()
        if self._helper_wanted is False or not self._heartbeat_enabled:
            return
        fileno = getattr(self._transport, "fileno", None)
        fd = fileno() if fileno is not None else None
        if not isinstance(fd, int) or fd < 0 or type(asyncio.get_running_loop()).__name__ == "SimLoop":
            return
        shm_fd = None
        try:
            shm_fd = os.memfd_create("risha-heartbeat", 0)
            os.ftruncate(shm_fd, H.SIZE)
            shm = mmap.mmap(shm_fd, H.SIZE)
            struct.pack_into("<d", shm, H.OFF_PERIOD, self._hb_period)
            struct.pack_into("<d", shm, H.OFF_STALL, self.loop_stall_limit_s)
            struct.pack_into("<d", shm, H.OFF_BEAT, time.monotonic())
            lock = H.DevLock(shm, shm_fd, create=True)
            root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            proc = subprocess.Popen([sys.executable, "-I", "-S", os.path.abspath(H.__file__), str(fd), str(shm_fd),
                                     root, str(CONSTANTS["heartbeat_gap_max_ms"])],
                                    pass_fds=(fd, shm_fd), stdin=subprocess.DEVNULL, close_fds=True)
        except (OSError, ValueError, AttributeError) as e:      # AttributeError: no memfd on this system
            log.warning("heartbeat helper not started (%s): heartbeat stays on the event loop", e)
            if shm_fd is not None:
                os.close(shm_fd)
            return
        end = time.monotonic() + self.HELPER_START_S
        while not shm[H.OFF_READY] and proc.poll() is None and time.monotonic() < end:
            await asyncio.sleep(0.01)
        if not shm[H.OFF_READY]:
            log.warning("heartbeat helper not ready in %.0f s: heartbeat stays on the event loop", self.HELPER_START_S)
            proc.kill()
            proc.wait()
            lock.release_buffer()
            shm.close()
            os.close(shm_fd)
            return
        shm[H.OFF_SEQ] = self._stream_seq
        self._helper, self._shm, self._shm_fd, self._dev_fd, self._lock = proc, shm, shm_fd, fd, lock
        self._helper_seen = {"late": 0, "watchdog": 0, "werr": 0}
        self.stats["hb_helper"] = True
        self.stats["hb_helper_sched"] = {2: "real-time", 1: "raised priority", 0: "ordinary"}[shm[H.OFF_SCHED]]
        self.stats["hb_helper_lock"] = "priority inheritance" if lock.pi else "record lock"
        self.stats["hb_helper_memory_locked"] = bool(shm[H.OFF_MLOCK])

    def _stop_helper(self):
        proc, shm, shm_fd, lock = self._helper, self._shm, self._shm_fd, self._lock
        self._helper = self._shm = self._shm_fd = self._dev_fd = self._lock = None
        self.stats["hb_helper"] = False
        if shm is not None:
            try:
                with lock:
                    shm[H.OFF_EN] = 0
                    shm[H.OFF_QUIT] = 1
            except OSError:
                pass
        if proc is not None:
            try:
                proc.wait(0.2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        if shm is not None:
            lock.release_buffer()
            shm.close()
        if shm_fd is not None:
            os.close(shm_fd)

    def _helper_sync(self):
        """Bring the helper's counters into self.stats (its gaps are measured where it sends)."""
        shm = self._shm
        if shm is None:
            return
        u32 = lambda off: struct.unpack_from("<I", shm, off)[0]          # noqa: E731
        late, wd, werr = u32(H.OFF_LATE), u32(H.OFF_WD), u32(H.OFF_WERR)
        seen = self._helper_seen
        self.stats["hb_late"] += late - seen["late"]
        self.stats["hb_stopped_by_watchdog"] += wd - seen["watchdog"]
        self.stats["hb_helper_write_errors"] += werr - seen["werr"]
        self._helper_seen.update(late=late, watchdog=wd, werr=werr)
        self.stats["hb_helper_lock_wait_ms"] = round(struct.unpack_from("<d", shm, H.OFF_LOCKWAIT)[0], 3)
        n_late = struct.unpack_from("<I", shm, H.OFF_LATE_N)[0]
        if n_late != self._helper_seen.get("late_n", 0):            # the ring changed (rare): copy it
            self._helper_seen["late_n"] = n_late
            self.stats["hb_helper_gaps_over_65ms"] = [(round(t, 3), round(g, 1)) for t, g in H.late_gaps(shm)]
        self.stats["hb_max_gap_ms"] = max(self.stats["hb_max_gap_ms"],
                                          round(struct.unpack_from("<d", shm, H.OFF_MAXGAP)[0], 3))
        last = struct.unpack_from("<d", shm, H.OFF_LAST)[0]
        if last > 0 and (self._last_hb is None or last > self._last_hb):
            self._last_hb = last

    def _helper_stop_reason(self, shm) -> str:
        """Why the helper cleared `enabled`, from its own records (a watchdog stop and a write error read
        differently; the old text named both and so did not say which)."""
        wd, werr = (struct.unpack_from("<I", shm, off)[0] for off in (H.OFF_WD, H.OFF_WERR))
        age, at = struct.unpack_from("<dd", shm, H.OFF_STOP_AGE)
        ago = (time.monotonic() - at) * 1000.0 if at else float("nan")
        if wd > self._helper_seen.get("wd_reported", 0):
            self._helper_seen["wd_reported"] = wd
            return ("the heartbeat helper stopped: the event loop had not checked in for %.0f ms (limit %.0f ms; "
                    "stopped %.0f ms ago)" % (age * 1000.0, self.loop_stall_limit_s * 1000, ago))
        if werr > self._helper_seen.get("werr_reported", 0):
            self._helper_seen["werr_reported"] = werr
            en = struct.unpack_from("<I", shm, H.OFF_STOP_ERRNO)[0]
            return ("the heartbeat helper stopped: a heartbeat write failed (%s; %.0f ms ago)"
                    % (os.strerror(en) if en else "blocked for 20 ms", ago))
        return "the heartbeat helper stopped (enabled cleared, no watchdog stop or write error recorded)"

    # ----------------------------------------------------------- bring-up

    async def _open_transport(self):
        if self._open:
            return
        await self._transport.open()
        self._open = True
        await self._start_helper()
        self._reader = codec.FrameReader(codec.SPINE_TO_BRAIN)
        self._rx_task = asyncio.get_running_loop().create_task(self._rx_loop())

    async def _hello_until_up(self) -> dict:
        """B1: 0x00 then HELLO, repeated every 250 ms until HELLO_ACK says OK."""
        if self._alive_line is not None:
            self._alive_line.set(True)
        loop = asyncio.get_running_loop()
        while True:
            started = loop.time()
            self._write(b"\x00")
            try:
                async with self._cmd_lock:
                    rname, f = await self._transact("cmd", "HELLO", {"proto_major": codec.PROTO_MAJOR,
                                                                    "proto_minor": codec.PROTO_MINOR})
            except (LinkDown, CommandAbandoned):
                rname, f = None, None
            if rname == "HELLO_ACK":
                result = codec.enum_name("result", f["result"])
                if result == "ERR_VERSION":
                    raise VersionMismatch(f"spine speaks protocol {f['proto_major']}.{f['proto_minor']}, "
                                          f"this brain {codec.PROTO_MAJOR}.{codec.PROTO_MINOR}")
                if result == "OK":
                    break
            await asyncio.sleep(max(0.0, self._hello_retry - (loop.time() - started)))
        self.hello = f
        self._check_limits_ext(f)
        self._stream_misses = 0
        self._last_rx = loop.time()
        self.is_up = True
        if self._heartbeat_enabled:
            if self._shm is not None:
                with self._dev_lock():                    # a new heartbeat series for the helper
                    struct.pack_into("<d", self._shm, H.OFF_BEAT, time.monotonic())
                    struct.pack_into("<I", self._shm, H.OFF_GEN, struct.unpack_from("<I", self._shm, H.OFF_GEN)[0] + 1)
                    self._shm[H.OFF_EN] = 1
            self._send_heartbeat()
            if self._hb_task is None or self._hb_task.done():
                self._hb_task = loop.create_task(self._hb_loop())
        if self._read_limits:
            await self._fetch_limits()
        self._notify("LINK_UP", dict(f))
        return f

    def _check_limits_ext(self, hello: dict):
        """Q22: compare the spine's limits_ext_crc32 with this brain's own (from limits.json). A spine without the
        field (a protocol 2.0 HELLO_ACK) cannot show its figures, so it counts as a mismatch. A development build
        with the hardware jumper fitted may go on (logged)."""
        self.limits_ext_own = codec.limits_ext_crc32(load_limits(), hello.get("body_type", 0))
        self.limits_ext_reported = hello.get("limits_ext_crc32")
        self.limits_ext_ok = self.limits_ext_reported == self.limits_ext_own
        self._ext_override = False
        if not self.limits_ext_ok:
            flags = codec.bit_names("build_flags", hello.get("build_flags", 0))
            if "DEV_BUILD" in flags and "DEV_JUMPER" in flags:
                log.warning("limits_ext_crc32 differs (spine %s, brain 0x%08X); development build with the jumper: "
                            "motion allowed", self._hex(self.limits_ext_reported), self.limits_ext_own)
                self.limits_ext_ok = self._ext_override = True
            else:
                log.error("the body's safety settings do not match this brain's: limits_ext_crc32 spine %s, brain "
                          "0x%08X; every motion tool is refused", self._hex(self.limits_ext_reported),
                          self.limits_ext_own)

    @staticmethod
    def _hex(v) -> str:
        return "none" if v is None else "0x%08X" % v

    async def _fetch_ext_pages(self) -> list[dict] | None:
        try:
            first = await self._transact_locked("GET_LIMITS_EXT", {"page": 0})
            pages = [first[1]]
            for p in range(1, first[1]["pages"]):
                pages.append((await self._transact_locked("GET_LIMITS_EXT", {"page": p}))[1])
            return pages
        except (LinkError, KeyError, ValueError):
            return None

    async def _fetch_limits(self):
        """B9: read the limits the spine enforces and check them against limits_crc32."""
        try:
            joints = []
            for j in range(8):
                name, f = await self._transact_locked("GET_JOINT_LIMITS", {"joint": j})
                joints.append({k: v for k, v in f.items() if k != "seq"})
            name, m = await self._transact_locked("GET_MOTION_LIMITS", {})
            motion = {k: v for k, v in m.items() if k != "seq"}
            name, s = await self._transact_locked("GET_SAFETY_LIMITS", {})
            safety = {k: v for k, v in s.items() if k != "seq"}
        except (LinkError, KeyError):
            self.limits_ok = None
            return
        self.limits = {"joints": joints, "motion": motion, "safety": safety}
        reported = codec.reported_limits_crc32(joints, motion, safety)
        self.limits_ok = reported == self.hello["limits_crc32"]
        if not self.limits_ok:
            log.warning("limits reported by the spine do not match its limits_crc32")
        if self.limits_ext_reported is not None:
            # Q22: the pages read back must give the checksum the spine reported, too
            pages = await self._fetch_ext_pages()
            self.limits["ext"] = pages
            if pages is None or codec.reported_limits_ext_crc32(reported, pages) != self.limits_ext_reported:
                if not self._ext_override:
                    if self.limits_ext_ok:
                        log.error("LIMITS_EXT read back does not give the spine's limits_ext_crc32; motion refused")
                    self.limits_ext_ok = False

    async def _transact_locked(self, name, fields):
        async with self._cmd_lock:
            return await self._transact("cmd", name, fields)

    def _send_heartbeat(self):
        self._write(codec.encode("HEARTBEAT", {"seq": self._next_stream_seq()}))
        self._note_heartbeat(time.monotonic())

    def _note_heartbeat(self, now: float):
        """Track the gap since the previous heartbeat: stats hb_max_gap_ms, and hb_late counts gaps of
        heartbeat_gap_max_ms (80 ms) or more, each logged as a warning."""
        if self._last_hb is not None:
            gap_ms = round((now - self._last_hb) * 1000.0, 3)          # to the microsecond
            self.stats["hb_max_gap_ms"] = max(self.stats["hb_max_gap_ms"], gap_ms)
            if gap_ms >= self.hb_gap_max_s * 1000.0:
                self.stats["hb_late"] += 1
                log.warning("heartbeat gap %.0f ms (the rule is under %.0f ms)", gap_ms, self.hb_gap_max_s * 1000)
        self._last_hb = now

    async def _hb_loop(self):
        if self._shm is not None:
            return await self._checkin_loop()
        loop = asyncio.get_running_loop()
        nxt = loop.time() + self._hb_period
        while self.is_up:
            await asyncio.sleep(max(0.0, nxt - loop.time()))
            if not self.is_up:
                break
            now = loop.time()
            nxt = max(nxt + self._hb_period, now)             # never burst to catch up
            if now - self._last_rx > self.silence_limit_s:
                self._link_failure("no frame from the spine for %.0f ms" % ((now - self._last_rx) * 1000))
                break
            try:
                self._send_heartbeat()
            except LinkDown as e:
                self._link_failure(str(e))
                break

    async def _checkin_loop(self):
        """With the helper: the event loop's side. Check in every LOOP_CHECKIN_S (the helper sends only while
        the check-in is fresh), copy its counters, and watch the spine's silence as the loop heartbeat did."""
        loop = asyncio.get_running_loop()
        prev = loop.time()
        while self.is_up and self._shm is not None:
            shm = self._shm
            self._check_in()
            self._helper_sync()
            now = loop.time()
            # after the loop was held (this round came late), the spine's frames that arrived meanwhile are not
            # read yet: the silence is judged on the next round, not now
            held, prev = now - prev > 5 * self.LOOP_CHECKIN_S, now
            if not held and now - self._last_rx > self.silence_limit_s:
                self._link_failure("no frame from the spine for %.0f ms" % ((loop.time() - self._last_rx) * 1000))
                break
            if not shm[H.OFF_EN] or self._helper.poll() is not None:
                why = "the heartbeat helper ended" if self._helper.poll() is not None else self._helper_stop_reason(shm)
                self._link_failure(why)
                break
            await asyncio.sleep(self.LOOP_CHECKIN_S)

    def _check_in(self):
        """Write the loop's check-in time for the helper, under the device lock. CHECK-MIND round 4 (the helper's
        link drop "had not checked in for N ms", N = the computer's uptime): struct.pack_into first fills the 8
        bytes with zeros and then writes the number, so a helper reading at that moment, without the lock, read a
        check-in time of 0.0 and stopped the heartbeat. Under the lock the helper sees only a whole value."""
        with self._dev_lock():
            struct.pack_into("<d", self._shm, H.OFF_BEAT, time.monotonic())

    # ------------------------------------------------------------ failure

    def _set_down(self, reason: str, notify: bool = True):
        was_up, self.is_up = self.is_up, False
        if self._shm is not None:
            with self._dev_lock():
                self._shm[H.OFF_EN] = 0                       # the helper's heartbeat stops with the link
        self._last_hb = None                                  # a new link starts a new heartbeat series
        for slot, p in self._slots.items():
            if p is not None and not p.fut.done() and p.response != "HELLO_ACK":
                p.fut.set_exception(LinkDown(reason))
        for fut in self._stream_pending.values():
            if not fut.done():
                fut.set_exception(LinkDown(reason))
        if was_up and notify:
            self._notify("LINK_DOWN", {"reason": reason})

    def _link_failure(self, reason: str):
        """B4: stop the heartbeat (the spine then makes the robot safe) and start again with HELLO."""
        if not self.is_up:
            return
        self.stats["link_failures"] += 1
        log.warning("link failure: %s", reason)
        self._set_down(reason)
        self._start_reconnect()

    def _start_reconnect(self):
        if self._closed or not self.auto_reconnect:
            return
        if self._reconnect_task is None or self._reconnect_task.done():
            self._reconnect_task = asyncio.get_running_loop().create_task(self._reconnect())

    async def _reconnect(self):
        while not self._closed:
            try:
                if not self._open:
                    await self._transport.open()
                    self._open = True
                    await self._start_helper()
                    self._reader = codec.FrameReader(codec.SPINE_TO_BRAIN)
                    self._rx_task = asyncio.get_running_loop().create_task(self._rx_loop())
                await self._hello_until_up()
                if not self.is_up:
                    # lost again while it was coming up (a LINK_LOST of the old link arriving late, say): the
                    # failure could not start a second reconnect while this one ran, so go round again
                    continue
                self.stats["reconnects"] += 1
                return
            except VersionMismatch:
                log.error("reconnect refused: protocol version mismatch")
                return
            except (LinkError, ConnectionError, OSError):
                await asyncio.sleep(self._hello_retry)

    # ------------------------------------------------------------ receive

    async def _rx_loop(self):
        transport = self._transport
        try:
            while True:
                data = await transport.read()
                if not data:
                    break
                self._last_rx = asyncio.get_running_loop().time()
                for item in self._reader.feed(data):
                    if isinstance(item, codec.ProtocolError):
                        self.stats["rx_errors"] += 1          # every bad frame is dropped (3.5, B8)
                    else:
                        self.stats["rx_frames"] += 1
                        self._on_frame(*item)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("receive loop failed")
        # the other side went away
        if self._open and not self._closed:
            self._open = False
            self._stop_helper()                     # it holds the device too: the connection must really close
            try:
                await transport.close()
            except Exception:
                pass
            if self.is_up:
                self.stats["link_failures"] += 1
            self._set_down("transport closed")
            self._start_reconnect()

    def _on_frame(self, name: str, f: dict):
        if name in RESPONSES:
            for p in self._slots.values():
                if p is None or p.fut.done() or p.seq != f["seq"]:
                    continue
                if (name == "ACK" and f["cmd_id"] == p.msg_id) or (name != "ACK" and name == p.response):
                    if name == "HELLO_ACK" and f["result"] == _RES_OK:
                        # the spine's counters restart here; frames may follow in the same read
                        self._next_unsolicited = {n: 0 for n in UNSOLICITED}
                    p.fut.set_result((name, f))
                    return
            if name == "ACK":
                fut = self._stream_pending.get((f["cmd_id"], f["seq"]))
                if fut is not None and not fut.done():
                    fut.set_result(f)
                    return
            self.stats["unmatched"] += 1
            return
        if name in UNSOLICITED:
            want = self._next_unsolicited[name]
            if want is not None and f["seq"] != want:
                self.stats["gaps"][name] += 1
                if name == "EVENT" and self.is_up:           # B7: catch up after a lost event
                    asyncio.get_running_loop().create_task(self._resync())
            self._next_unsolicited[name] = (f["seq"] + 1) & 0xFF
            self._notify(name, f)
            if name == "EVENT" and f["event"] == ENUMS["event"]["LINK_LOST"]:
                self._helper_sync()
                last = self._last_hb
                self._link_failure("the spine reported the link lost (heartbeat age %s ms at its t_ms %s; this side: last "
                                   "heartbeat sent %s ms ago, largest gap %.0f ms, gaps over 65 ms %s)" % (
                                       f.get("a"), f.get("t_ms"),
                                       "%.0f" % ((time.monotonic() - last) * 1000) if last else "?",
                                       self.stats.get("hb_max_gap_ms", 0),
                                       self.stats.get("hb_helper_gaps_over_65ms", [])))

    async def _resync(self):
        try:
            self._notify("STATUS", await self.status())
        except LinkError:
            pass

    def _notify(self, name: str, fields: dict):
        for fn in list(self._subs):
            try:
                fn(name, fields)
            except Exception:
                log.exception("link subscriber failed on %s", name)

