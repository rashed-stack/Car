"""Link: the brain's end of the spine link (PROTOCOL.md sections 5, 6 and 11, checklist B1 to B10).

    link = Link("tcp://127.0.0.1:27182")        # or "/dev/ttyACM0", or Link(transport=...)
    hello = await link.connect()                  # 0x00, HELLO every 250 ms until HELLO_ACK OK
    ack = await link.command("LEASE", mask=0x1C, lease_ms=2000)
    link.subscribe(lambda name, fields: ...)      # STATE, SENSORS, EVENT, LOG, STATUS, LINK_UP, LINK_DOWN
    await link.close()

Heartbeats run in the same event loop as everything else, so they stop if the loop hangs (B2).
"""
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass

from . import codec
from .codec import CONSTANTS, ENUMS, MESSAGES_BY_NAME
from .transport import open_transport

log = logging.getLogger("risha.link")

RESPONSES = ("ACK", "HELLO_ACK", "STATUS", "JOINT_LIMITS", "MOTION_LIMITS", "SAFETY_LIMITS")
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
    def __init__(self, url: str | None = None, *, transport=None, heartbeat: bool = True,
                 auto_reconnect: bool = True, alive_line=None, read_limits: bool = True):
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
        self.stats = {"tx_frames": 0, "rx_frames": 0, "rx_errors": 0, "retries": 0, "link_failures": 0,
                      "unmatched": 0, "gaps": {n: 0 for n in UNSOLICITED}, "reconnects": 0,
                      "hb_max_gap_ms": 0.0, "hb_late": 0}
        self._subs: list = []
        self._reader = codec.FrameReader(codec.SPINE_TO_BRAIN)
        self._cmd_seq = 0
        self._stream_seq = 0
        self._slots: dict[str, _Pending | None] = {"cmd": None, "stop": None}
        self._stream_pending: dict[tuple, asyncio.Future] = {}
        self._stream_misses = 0
        self._cmd_lock = asyncio.Lock()
        self._stopping = 0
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
        for t in (self._reconnect_task, self._hb_task, self._rx_task):
            if t is not None and t is not asyncio.current_task():
                t.cancel()
        self._reconnect_task = self._hb_task = self._rx_task = None
        if self._alive_line is not None:
            self._alive_line.set(False)
        if self._open:
            self._open = False
            await self._transport.close()

    async def request(self, name: str, **fields) -> tuple[str, dict]:
        """Send a retried command (stop-and-wait) and return (response name, fields).

        Raises ValueError for a field outside its catalogue range (the brain refuses to send it),
        LinkDown when the link is down or three attempts get no answer, CommandAbandoned when STOP
        was sent meanwhile."""
        msg = MESSAGES_BY_NAME[name]
        if not msg.get("retry"):
            raise ValueError(f"{name} is not a retried command; use stream()")
        if name == "STOP":
            return await self._stop_request()
        if msg["needs_link"] and not self.is_up:
            raise LinkDown(f"{name}: the link is down")
        async with self._cmd_lock:
            if self._stopping:
                raise CommandAbandoned(f"{name} given up: STOP in progress")
            return await self._transact("cmd", name, fields)

    async def command(self, name: str, **fields) -> Ack:
        """request() for commands answered by ACK."""
        rname, f = await self.request(name, **fields)
        if rname != "ACK":
            raise LinkError(f"{name} answered with {rname}")
        return Ack(name, codec.enum_name("result", f["result"]), f["detail"], f["seq"])

    async def stop(self) -> Ack:
        """STOP: allowed at any time. A command waiting for its answer is given up, not retried."""
        rname, f = await self._stop_request()
        return Ack("STOP", codec.enum_name("result", f["result"]), f["detail"], f["seq"])

    async def stream(self, name: str, **fields) -> Ack | None:
        """Send RENEW or WHEEL_VELOCITY (never retried). Returns the Ack, or None if none came in
        time; three misses in a row are a link failure."""
        msg = MESSAGES_BY_NAME[name]
        if msg.get("retry") or msg["response"] is None:
            raise ValueError(f"{name} is not a stream command")
        if not self.is_up:
            raise LinkDown(f"{name}: the link is down")
        self._stream_seq = (self._stream_seq + 1) & 0xFF
        seq = self._stream_seq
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
        try:
            p = self._slots["cmd"]
            if p is not None and not p.fut.done():
                p.fut.set_exception(CommandAbandoned("given up: STOP sent"))
            if not self._open:
                raise LinkDown("STOP: the transport is not open")
            while self._slots["stop"] is not None:          # two STOPs at once: one after the other
                await asyncio.sleep(0)
            return await self._transact("stop", "STOP", {})
        finally:
            self._stopping -= 1

    async def _transact(self, slot: str, name: str, fields: dict) -> tuple[str, dict]:
        msg = MESSAGES_BY_NAME[name]
        seq = self._next_cmd_seq()
        frame = codec.encode(name, dict(fields, seq=seq))    # ValueError: out of range, refused here
        fut = asyncio.get_running_loop().create_future()
        self._slots[slot] = _Pending(msg["id"], seq, msg["response"], fut)
        try:
            for attempt in range(1 + self._max_retries):
                if attempt:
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
            self._transport.write(data)
            self.stats["tx_frames"] += 1
        except (ConnectionError, OSError) as e:
            raise LinkDown(f"write failed: {e}") from e

    # ----------------------------------------------------------- bring-up

    async def _open_transport(self):
        if self._open:
            return
        await self._transport.open()
        self._open = True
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
        self._stream_misses = 0
        self._last_rx = loop.time()
        self.is_up = True
        if self._heartbeat_enabled:
            self._send_heartbeat()
            if self._hb_task is None or self._hb_task.done():
                self._hb_task = loop.create_task(self._hb_loop())
        if self._read_limits:
            await self._fetch_limits()
        self._notify("LINK_UP", dict(f))
        return f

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
        self.limits_ok = codec.reported_limits_crc32(joints, motion, safety) == self.hello["limits_crc32"]
        if not self.limits_ok:
            log.warning("limits reported by the spine do not match its limits_crc32")

    async def _transact_locked(self, name, fields):
        async with self._cmd_lock:
            return await self._transact("cmd", name, fields)

    def _send_heartbeat(self):
        self._stream_seq = (self._stream_seq + 1) & 0xFF
        self._write(codec.encode("HEARTBEAT", {"seq": self._stream_seq}))
        self._note_heartbeat(asyncio.get_running_loop().time())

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

    # ------------------------------------------------------------ failure

    def _set_down(self, reason: str, notify: bool = True):
        was_up, self.is_up = self.is_up, False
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
                    self._reader = codec.FrameReader(codec.SPINE_TO_BRAIN)
                    self._rx_task = asyncio.get_running_loop().create_task(self._rx_loop())
                await self._hello_until_up()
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
                self._link_failure("the spine reported the link lost")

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
