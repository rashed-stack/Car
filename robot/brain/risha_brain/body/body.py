"""Body: what the rest of the brain uses to move the robot and read its state.

It talks to the safety controller only through a Link. It is the middle safety layer (spec
brain.safety_layers, item 2): it checks arguments again, refuses what the robot's situation rules
out, and grants motion in leases that only its own local behaviours renew. The controller remains
the authority and enforces every limit by itself.

    body = Body("tcp://127.0.0.1:27182")
    await body.start()
    r = await body.posture("stand")          # MotionResult
    r = await body.go(600, 0)                # r.distance_mm, r.reason
    print(body.state)                        # BodyState snapshot
    await body.close()
"""
from __future__ import annotations

import asyncio
import functools
import logging
import math
from collections import deque
from dataclasses import dataclass, field

from ..link import Ack, GateHeld, Link, LinkError
from ..link.codec import (BITFIELDS, CONSTANTS, ENUMS, ENVELOPE_JOINTS, MESSAGES_BY_NAME, bit_names, enum_name,
                          envelope_h2_max_cdeg, envelope_violation, mask_of)
from ..paths import load_limits, load_spec
from .devices import Devices, bearing_to
from .gate import (_IN_GATE, ALWAYS_PASS, GATE_HELD, HELD_TEXT, MOTION_COMMANDS, current_request, open_request)

log = logging.getLogger("risha.body")

JOINTS = ("N1", "N2", "H1", "H2", "H3", "T1", "HL", "HR")
CORE_JOINTS = JOINTS[:6]
LARGE_JOINTS = ("N1", "N2", "T1")           # frozen while a person is speaking (expression_rules)
SPEAKING_HEAD_FRACTION = 0.2                # spec body_tools look: each head joint at most 20 % of its cap
                                            # while a person speaks (H1 60, H2 and H3 48 deg/s)
HIPS = 1 << BITFIELDS["resource_mask"]["HIPS"]
WHEELS = 1 << BITFIELDS["resource_mask"]["WHEELS"]
HW = HIPS | WHEELS
NECK_HEAD = 0x1F
NOT_AVAILABLE = 32767


def head_pitch_safe_range() -> tuple[float, float] | None:
    """(min, max) deg for H2 while the spec is at revision B (body review H2 finding; review B14), else None:
    revision C changes the head and its limits come from the spec and the spine again."""
    from ..paths import load_data
    cfg = load_data("tool_defaults.json").get("head_pitch_rev_b")
    rev = str(load_spec().get("revision", ""))
    if not cfg or not rev.startswith(cfg.get("applies_while_spec_revision_starts_with", "B")):
        return None
    return float(cfg["H2_min_deg"]), float(cfg["H2_max_deg"])


H2_SAFE = head_pitch_safe_range()
# Q22: the one sentence for the owner when the body's safety settings do not match this brain's
LIMITS_MISMATCH_TEXT = ("my body's safety settings do not match mine, so I will not move until the robot's "
                        "software is updated")
DRIVER_PRIORITY = {"owner": 3, "agent": 2, "reflex": 2, "idle": 1}

REASON_TEXT = {
    "DONE": "done", "SUPERSEDED": "replaced by a newer command", "INTENT_EXPIRED": "timed out",
    "LEASE_EXPIRED": "timed out", "HALTED": "halted", "STOPPED": "stopped", "LINK_LOST": "link to the body lost",
    "CLIFF": "edge of the surface ahead", "NO_FLOOR": "no floor reading (glass or glossy black surface)",
    "BUMPER": "bumped into something", "TILT": "tilted", "HELD": "picked up", "BACK_TOUCH": "hand on my back",
    "HATCH": "battery hatch opened", "TRAVEL_CAP": "reached the distance limit for one move",
    "FAULT": "fault", "BATTERY": "battery low", "THERMAL": "motors too warm", "ESTOP": "stop button pressed",
    "IDLE": "sat down after standing idle", "BRAIN_ALIVE_LINE": "link to the body lost",
    "SLOPE": "the floor slopes too much", "OUT_OF_ENVELOPE": "outside the neck and head envelope",
    # revision C
    "CLIFF_SIDE": "edge of the surface beside me",
    "RETRACE_LIMIT": "backed up as far as the path I had just driven",
    "SLOPE_MODE": "the floor slopes, so I lowered myself to standing and slowed down",
}
INHIBIT_TEXT = {
    "NO_LINK": "no link to the body", "BODY_UNKNOWN": "undercarriage not recognised", "BATTERY_LOW": "battery low",
    "ON_PAD": "on the charging pad", "CLIFF_BOW": "edge of the surface ahead", "CLIFF_STERN": "edge of the surface behind",
    "BUMPER": "bumper pressed", "TILT": "tilted", "BACK_TOUCH": "hand on my back", "HATCH_OPEN": "battery hatch open",
    "THERMAL_SLOW": "motors warm", "THERMAL_SIT": "motors too warm", "HELD": "being held",
    "FAULT": "fault latched", "ESTOP": "stop button latched", "BOOTING": "controller starting",
    "SLOPE": "the floor slopes too much", "SLOPE_MODE": "on a slope (slow mode)",
}
# Revision C: the side row of cliff sensors has a spoken name (bitfield cliff_sensors SIDE_LEFT, SIDE_RIGHT)
ROW_WORDS = {"BOW": "ahead", "STERN": "behind", "SIDE": "beside me"}


def one_request(label: str):
    """Fix round 6 (G1): a public motion of the body is one movement request, unless it runs inside one already
    (a tool call, a model turn, a gesture): then it carries that request's value."""
    def deco(fn):
        @functools.wraps(fn)
        async def inner(self, *a, **k):
            with self.request(label):
                return await fn(self, *a, **k)
        return inner
    return deco


@dataclass
class MotionResult:
    ok: bool
    reason: str                              # plain words: "done", "edge of the surface ahead", ...
    code: str = "DONE"                       # protocol name: a reason, an ERR_ result, or a local code
    clamped: list = field(default_factory=list)
    distance_mm: float | None = None
    turn_deg: float | None = None
    posture: str | None = None
    taps: int | None = None
    envelope: list = field(default_factory=list)   # joints the tool moved back inside the envelope (8.12)


@dataclass(frozen=True)
class BodyState:
    link_up: bool
    controller_state: str
    posture: str
    joints_deg: dict
    x_mm: float
    y_mm: float
    heading_deg: float
    speed_mm_s: float
    yaw_rate_dps: float
    pitch_deg: float
    roll_deg: float
    battery_pct: int | None
    battery_mV: int | None
    charging: bool
    on_pad: bool
    crest: str
    faults: tuple
    inhibits: tuple
    body_type: str
    identity_status: str
    thermal_step: str
    servo_temp_C: dict
    cliff_mm: tuple
    floor_ahead_mm: int | None
    floor_confirmed: bool
    active: tuple
    leases: tuple
    age_ms: float | None                    # age of the STATE frame this was built from

    @property
    def seated(self) -> bool:
        return self.posture in ("sit", "tuck")

    @property
    def held(self) -> bool:
        return "HELD" in self.inhibits

    @property
    def stop_latched(self) -> bool:
        return "ESTOP" in self.inhibits

    @property
    def pose(self) -> tuple:
        return (self.x_mm, self.y_mm, self.heading_deg)


class Behaviour:
    """A local behaviour that wants a motion to continue. Leases and intents are renewed only while
    one is active: not cancelled and before its deadline (PROTOCOL.md 11.2, checklist B5)."""

    def __init__(self, name: str, driver: str, resources: int, deadline: float):
        self.name, self.driver, self.resources, self.deadline = name, driver, resources, deadline
        self.cancelled = False

    def cancel(self):
        self.cancelled = True

    def active(self, now: float) -> bool:
        return not self.cancelled and now < self.deadline


class StuckDetector:
    """True when the robot was asked to move but has made no progress for `window_s`."""

    def __init__(self, window_s: float = 3.0, min_mm: float = 5.0, min_deg: float = 2.0):
        self.window_s, self.min_mm, self.min_deg = window_s, min_mm, min_deg
        self._ref = None

    def update(self, now: float, x: float, y: float, heading: float, trying: bool) -> bool:
        if not trying or self._ref is None:
            self._ref = (now, x, y, heading)
            return False
        t0, x0, y0, h0 = self._ref
        dh = abs((heading - h0 + 180.0) % 360.0 - 180.0)
        if math.hypot(x - x0, y - y0) >= self.min_mm or dh >= self.min_deg:
            self._ref = (now, x, y, heading)
            return False
        return now - t0 >= self.window_s


class Body:
    RENEW_PERIOD_S = 0.1          # twice the rate a 250 ms intent needs (PROTOCOL.md 11.3)
    LEASE_PERIOD_S = 1.0          # half of the longest lease
    NAV_PERIOD_S = 0.1

    def __init__(self, link: Link | str, devices: Devices | None = None):
        self.link = link if isinstance(link, Link) else Link(link)
        self.devices = devices or Devices.simulated()
        self._own_limits = load_limits()                 # poses and wheel geometry; caps come from the spine
        spec = load_spec()
        axle_x = next(x["position_mm"][0] for x in spec["sensors"] if x["name"] == "wheel_encoders")
        self.dock_offset_mm = spec["dock"]["dock_point_on_robot_mm"][0] - axle_x   # dock point, from the axle
        self._state: dict | None = None
        self._state_t = 0.0
        self._sensors: dict | None = None
        self._status: dict | None = None
        self._events: deque = deque(maxlen=256)
        self._event_n = 0
        self._event_waiters: list = []
        self._event_subs: list = []
        self._stuck_subs: list = []
        self._behaviours: list[Behaviour] = []
        self._first = None
        self._state_waiters: list = []
        self.person_speaking = False
        self.remote_session = False                      # set by the policy; violet is reserved for it
        self.lights_log: list[dict] = []
        self.lease_log: list[dict] = []                  # every LEASE this body sent, for audits and tests
        self._joint_goals: dict = {}                     # joint -> (end target cdeg, cmd_seq) of a JOINT_MOVE still running
        # fix round 5 (W5.1): every stop or halt is counted, with the resources it covered, so that a motion of
        # several steps (a gesture, a clip) can tell that it was stopped between two of its steps
        self._halt_n = 0
        self._halt_log: deque = deque(maxlen=64)         # (number, resource mask)
        # fix round 6 (G1): the hold counter of the one gate. Up on every utterance (R1), every report that speech
        # began and every stop (R2); a movement command of a request that started before the last rise is refused
        self._hold_n = 0
        self.hold_log: deque = deque(maxlen=256)         # (number, why)
        self.last_stop_n = 0                             # the counter's value the last stop() set
        self.gate_log: deque = deque(maxlen=256)         # every command the gate refused
        self.gate_refused = 0
        self.ungated = 0                                 # movement commands that went around the gate (must stay 0)
        self._unsub = self.link.subscribe(self._on_frame)
        try:
            self.link.motion_tripwire = self._tripwire
        except AttributeError:                           # a stand-in link without the attribute (tests)
            pass

    # ----------------------------------------------------------- life cycle

    async def start(self, timeout: float = 10.0) -> "BodyState":
        """Connect, read the limits and wait for the first telemetry."""
        loop = asyncio.get_running_loop()
        self._first = loop.create_future()
        if not self.link.is_up:
            await self.link.connect(timeout)
        await asyncio.wait_for(self._first, timeout)
        try:
            self._status = await self.link.status()
        except LinkError:
            pass
        return self.state

    async def close(self):
        for b in self._behaviours:
            b.cancel()
        self._unsub()
        await self.link.close()

    # ---------------------------------------------------------------- state

    def _on_frame(self, name: str, f: dict):
        if name == "STATE":
            self._state = f
            self._state_t = asyncio.get_running_loop().time()
            waiters, self._state_waiters = self._state_waiters, []
            for fut in waiters:
                if not fut.done():
                    fut.set_result(True)
        elif name == "SENSORS":
            self._sensors = f
        elif name == "STATUS":
            self._status = f
        elif name == "EVENT":
            self._on_event(f)
        elif name == "LINK_DOWN":
            self._joint_goals.clear()                    # R17 returns the neck to rest; STATE shows it
            for b in self._behaviours:
                b.cancel()
        if self._first is not None and not self._first.done() and self._state and self._sensors:
            self._first.set_result(True)

    def _on_event(self, f: dict):
        ev = {"n": self._event_n, "event": enum_name("event", f["event"]), "reason": enum_name("reason", f["reason"]),
              "mask": f["mask"], "cmd_id": f["cmd_id"], "cmd_seq": f["cmd_seq"], "a": f["a"], "b": f["b"],
              "t_ms": f["t_ms"]}
        self._event_n += 1
        self._events.append(ev)
        if f["event"] == ENUMS["event"]["MOTION_END"] and f["cmd_id"] == MESSAGES_BY_NAME["JOINT_MOVE"]["id"]:
            for j in bit_names("resource_mask", f["mask"]):
                if self._joint_goals.get(j, (None, None))[1] == f["cmd_seq"]:
                    del self._joint_goals[j]
        for fut, pred in list(self._event_waiters):
            if not fut.done() and pred(ev):
                fut.set_result(ev)
        for fn in list(self._event_subs):
            try:
                fn(ev)
            except Exception:
                log.exception("event subscriber failed")

    def on_event(self, fn):
        """fn(event dict) for every controller event: keys event, reason, mask, a, b, cmd_id, cmd_seq."""
        self._event_subs.append(fn)
        return lambda: self._event_subs.remove(fn) if fn in self._event_subs else None

    def on_stuck(self, fn):
        """fn(what) when a move was stopped because the robot made no progress."""
        self._stuck_subs.append(fn)

    @property
    def events(self) -> list[dict]:
        return list(self._events)

    async def wait_event(self, pred, timeout: float, since: int | None = None) -> dict | None:
        """The first event matching pred, looking back to event number `since` first."""
        if since is not None:
            for ev in self._events:
                if ev["n"] >= since and pred(ev):
                    return ev
        fut = asyncio.get_running_loop().create_future()
        entry = (fut, pred)
        self._event_waiters.append(entry)
        try:
            return await asyncio.wait_for(fut, timeout)
        except asyncio.TimeoutError:
            return None
        finally:
            self._event_waiters.remove(entry)

    @property
    def limits(self) -> dict:
        """The limits the controller reports (B9), or this build's limits.json before the link is up."""
        if self.link.limits:
            return self.link.limits
        return {"joints": self._own_limits["joints"], "motion": self._own_limits["motion"],
                "safety": self._own_limits["safety"]}

    @property
    def state(self) -> BodyState:
        s, n, hello = self._state or {}, self._sensors or {}, self.link.hello or {}
        io = n.get("io", 0)
        io_names = set(bit_names("io", io))
        pos = s.get("joint_pos_cdeg", [NOT_AVAILABLE] * 8)
        temps = n.get("servo_temp_C", [-128] * 8)
        now = asyncio.get_running_loop().time() if self._state else None
        return BodyState(
            link_up=self.link.is_up,
            controller_state=enum_name("state", s["state"]) if s else "UNKNOWN",
            posture=enum_name("posture", s["posture"]).lower() if s else "unknown",
            joints_deg={j: (None if pos[i] == NOT_AVAILABLE else pos[i] / 100.0) for i, j in enumerate(JOINTS)},
            x_mm=float(s.get("odom_x_mm", 0)), y_mm=float(s.get("odom_y_mm", 0)),
            heading_deg=s.get("odom_heading_cdeg", 0) / 100.0,
            speed_mm_s=float(s.get("wheel_v_mm_s", 0)), yaw_rate_dps=s.get("wheel_yaw_cdps", 0) / 100.0,
            pitch_deg=s.get("pitch_cdeg", 0) / 100.0, roll_deg=s.get("roll_cdeg", 0) / 100.0,
            battery_pct=None if n.get("battery_pct", 255) == 255 else n["battery_pct"],
            battery_mV=n.get("battery_mV"),
            charging="CHARGING" in io_names,
            on_pad="DOCK_POWER" in io_names and s.get("posture") in (ENUMS["posture"]["SIT"], ENUMS["posture"]["TUCK"]),
            crest=self.devices.crest.position,
            faults=tuple(bit_names("faults", s.get("faults", 0))),
            inhibits=tuple(bit_names("inhibit", s.get("inhibit", 0))),
            body_type=enum_name("body_type", hello["body_type"]).lower() if hello else "unknown",
            identity_status=enum_name("identity_status", hello["identity_status"]) if hello else "UNKNOWN",
            thermal_step=enum_name("thermal_step", n.get("thermal_step", 0)),
            servo_temp_C={j: (None if temps[i] == -128 else temps[i]) for i, j in enumerate(JOINTS)},
            cliff_mm=tuple(n.get("cliff_mm", ())),
            floor_ahead_mm=None if n.get("depth_floor_mm", 65535) == 65535 else n["depth_floor_mm"],
            floor_confirmed="FLOOR_CONFIRMED" in io_names,
            active=tuple(bit_names("resource_mask", s.get("active_mask", 0))),
            leases=tuple(bit_names("resource_mask", s.get("lease_mask", 0))),
            age_ms=None if now is None else (now - self._state_t) * 1000.0)

    async def status(self) -> dict:
        """A fresh GET_STATUS with names instead of numbers, for the status tool."""
        f = await self.link.status()
        self._status = f
        return {
            "state": enum_name("state", f["state"]), "posture": enum_name("posture", f["posture"]).lower(),
            "inhibits": bit_names("inhibit", f["inhibit"]), "faults": bit_names("faults", f["faults"]),
            "fault_joints": [JOINTS[i] for i in range(8) if (f["fault_joints"] >> i) & 1],
            "body_type": enum_name("body_type", f["body_type"]).lower(),
            "identity_status": enum_name("identity_status", f["identity_status"]),
            "battery_pct": None if f["battery_pct"] == 255 else f["battery_pct"], "battery_mV": f["battery_mV"],
            "io": bit_names("io", f["io"]), "thermal_step": enum_name("thermal_step", f["thermal_step"]),
            "max_servo_temp_C": None if f["max_servo_temp_C"] == -128 else f["max_servo_temp_C"],
            "last_fault": None if f["last_fault"] == 255 else enum_name_bit("faults", f["last_fault"]),
            "last_reflex": None if f["last_reflex"] == 0 else enum_name("reason", f["last_reflex"]),
            "uptime_s": f["uptime_s"], "rx_errors": f["rx_errors"]}

    def set_person_speaking(self, speaking: bool):
        """Told by the voice layer. While true: N1, N2 and the tail hold still and the head moves at
        no more than 20 % of its speed (60 deg/s for the look tool)."""
        self.person_speaking = bool(speaking)

    # ------------------------------------------------------------ plumbing

    def _now(self) -> float:
        return asyncio.get_running_loop().time()

    async def _fresh_state(self, timeout: float = 0.1):
        """Wait for the next STATE frame, so that body.state reflects what just happened."""
        if not self.link.is_up:
            return
        fut = asyncio.get_running_loop().create_future()
        self._state_waiters.append(fut)
        try:
            await asyncio.wait_for(fut, timeout)
        except asyncio.TimeoutError:
            pass

    def _refused(self, code: str, reason: str) -> MotionResult:
        return MotionResult(False, reason, code)

    def _refusal_from_ack(self, ack: Ack) -> MotionResult:
        if ack.result == GATE_HELD:                      # fix round 6 (G1): the gate refused it; nothing was sent
            return MotionResult(False, HELD_TEXT, "HALTED")
        d = ack.detail
        text = {
            "ERR_INHIBIT": lambda: ", ".join(INHIBIT_TEXT.get(n, n.lower()) for n in bit_names("inhibit", d)),
            "ERR_POSTURE": lambda: self._posture_refusal_text(ack.command, d),
            "ERR_REVERSE_NOT_RETRACE": lambda: (
                "I only back up straight along the path I just drove, and "
                + ("there is none to retrace now" if d <= 0 else f"only {d / 10:.0f} cm of it is left")),
            "ERR_FAULT_ACTIVE": lambda: "fault latched: " + ", ".join(bit_names("faults", d)).lower(),
            "ERR_UNSUPPORTED_BODY": lambda: "this undercarriage cannot do that (" + enum_name("body_type", d).lower() + ")",
            "ERR_BUSY": lambda: "the body is finishing a safety move",
            "ERR_NO_SURFACE": lambda: "no surface in reach",
            "ERR_STATE": lambda: "not possible in state " + enum_name("state", d).lower(),
            "ERR_NO_LINK": lambda: "no link to the body",
            "ERR_NO_LEASE": lambda: "the motion lease ran out",
            "ERR_OUT_OF_ENVELOPE": lambda: ("the neck is in a tucked or preening pose; sit first to bring it back"
                                            if "CURRENT_OUTSIDE" in bit_names("envelope_violation", d)
                                            else "outside the neck and head envelope ("
                                            + ", ".join(bit_names("envelope_violation", d)).lower() + ")"),
        }.get(ack.result, lambda: ack.result.lower())()
        return self._refused(ack.result, text)

    @staticmethod
    def _posture_refusal_text(command: str, posture_number: int) -> str:
        """ERR_POSTURE in plain words (revision C: the wheels move only standing; no TALL in slope mode)."""
        now = enum_name("posture", posture_number).lower()
        if command in ("WHEEL_MOVE", "WHEEL_VELOCITY"):
            if now == "tall":
                return "I drive only when standing, not tall; I have to lower myself to standing first"
            return f"I have to be standing to move (now: {now})"
        if command == "POSTURE":
            return "I cannot stand tall on a slope; standing is as high as I go here"
        return f"wrong posture for that ({now})"

    @property
    def rules(self) -> dict:
        """The revision C rules of this build's limits.json (Q22 checks that the spine's are the same)."""
        return self._own_limits["rules"]

    @property
    def limits_mismatch(self) -> bool:
        """Q22: the spine's limits_ext_crc32 differs from this brain's (link.limits_ext_ok False)."""
        return getattr(self.link, "limits_ext_ok", True) is False

    def _precheck(self, uses: int, driver: str) -> MotionResult | None:
        """Layer 2 refusals from what the body already knows."""
        if not self.link.is_up:
            return self._refused("NO_LINK", "no link to the body")
        if self.limits_mismatch:
            # Q22: no lease on wheels, hips or neck and no motion; eyes, lights and voice keep working
            return self._refused("LIMITS_MISMATCH", LIMITS_MISMATCH_TEXT)
        s = self.state
        if s.stop_latched:
            return self._refused("ESTOP", "the stop button is latched")
        if s.held:
            return self._refused("HELD", "being held")
        now = self._now()
        mine = DRIVER_PRIORITY.get(driver, 1)
        for b in self._behaviours:
            if b.active(now) and b.resources & uses and DRIVER_PRIORITY.get(b.driver, 1) > mine:
                return self._refused("BUSY", f"busy with {b.name} for a higher-priority driver ({b.driver})")
        return None

    def _take(self, name: str, driver: str, uses: int, expect_s: float) -> Behaviour:
        now = self._now()
        self._behaviours = [b for b in self._behaviours if b.active(now)]
        for b in self._behaviours:
            if b.resources & uses:
                b.cancel()                     # the older behaviour stops renewing; the spine supersedes
        beh = Behaviour(name, driver, uses, now + expect_s * 2.2 + 2.0)
        self._behaviours.append(beh)
        return beh

    def busy(self, resources: int = 0xFF) -> str | None:
        """Name of the active behaviour holding any of these resources, if any."""
        now = self._now()
        for b in self._behaviours:
            if b.active(now) and b.resources & resources:
                return b.name
        return None

    async def _lease(self, mask: int, why: str) -> Ack:
        ms = self.limits["motion"]["lease_max_ms"]
        self.lease_log.append({"t": self._now(), "mask": mask, "why": why})
        return await self._send("LEASE", mask=mask, lease_ms=ms)

    # ------------------------------------------------------------- the gate (fix round 6, G1)

    @property
    def hold_count(self) -> int:
        """The hold counter: how many holds and stops there have been."""
        return self._hold_n

    def note_hold(self, why: str) -> int:
        """Raise the hold counter (an utterance, the start of speech, a stop). Every movement request that started
        before this can send no more movement command. Returns the new value. Synchronous."""
        self._hold_n += 1
        self.hold_log.append((self._hold_n, why))
        return self._hold_n

    def request(self, label: str, *, token: int | None = None, fresh: bool = False):
        """Context manager: the code inside is one movement request (gate.open_request)."""
        return open_request(self, label, token=token, fresh=fresh)

    def request_held(self) -> bool:
        """True when the movement request running here started before the last hold or stop (an early exit for
        tools; the gate refuses its next movement command anyway)."""
        req = current_request()
        return req is not None and req.body_id == id(self) and req.token < self._hold_n

    def _tripwire(self, name: str) -> None:
        if name in MOTION_COMMANDS and not _IN_GATE.get():
            self.ungated += 1
            log.warning("movement command %s sent around the gate", name)

    def _held(self, cmd: str, req, where: str) -> Ack:
        self.gate_refused += 1
        self.gate_log.append({"t": self._now(), "cmd": cmd, "request": req.label if req else None,
                              "token": req.token if req else None, "count": self._hold_n, "where": where})
        return Ack(cmd, GATE_HELD, 0, -1)

    async def _send(self, cmd: str, *, _stream: bool = False, _urgent: bool = False, **fields):
        """THE ONE GATE (fix round 6, G1). Every command this brain sends to the body leaves through here. A
        movement command (gate.MOTION_COMMANDS) of a request that started before the last hold or stop is not sent:
        the answer is a refusal (result GATE_HELD) and the caller ends, reporting that it was held. STOP and HALT
        always pass (STOP makes the controller sit by itself: that is the safety sit). Lights and the rest are not
        movement.

        Fix round 7: the same check is handed to the link, which asks it again once the command holds the link's
        lock, right before the frame is written, and before each retry (W7.1: words heard while the command waited
        behind a light or a status read). A STOP sent meanwhile also gives the command up. No sit is exempt (W7.2):
        a POSTURE sit is a movement command of the request that asked for it, held like any other.

        Fix round 8 (W8.1): `_urgent` (the hold's HALT only) goes to the link the way STOP goes: it does not wait
        behind a light or a status read; the command waiting for its answer is given up (a movement command for good,
        anything else is sent again after the HALT)."""
        check = None
        req = None
        if cmd in MOTION_COMMANDS and cmd not in ALWAYS_PASS:
            req = current_request()
            if req is not None and req.body_id == id(self):
                if req.token < self._hold_n:
                    return self._held(cmd, req, "gate")
                token = req.token

                def check() -> bool:
                    return token >= self._hold_n
        mark = _IN_GATE.set(True)
        try:
            if cmd == "STOP":
                return await self.link.stop()
            if _stream:
                return await self.link.stream(cmd, _gate=check, **fields)
            if _urgent and cmd == "HALT":                 # (W8.1) the hold's HALT: sent the way STOP is sent
                return await self.link.command(cmd, _gate=check, _urgent=True, **fields)
            return await self.link.command(cmd, _gate=check, **fields)
        except GateHeld:
            if cmd not in MOTION_COMMANDS:
                raise
            return self._held(cmd, req, "link")
        finally:
            _IN_GATE.reset(mark)

    async def _keeper(self, beh: Behaviour, renew_mask: int, lease_mask: int, done: asyncio.Event):
        """The local behaviour that watches a motion: RENEW every 100 ms, LEASE every second, only
        while the behaviour is active. When it stops, the spine ends the motion by itself."""
        ttl = self.limits["motion"]["intent_ttl_max_ms"]
        last_lease = self._now()
        try:
            while not done.is_set():
                await asyncio.sleep(self.RENEW_PERIOD_S)
                now = self._now()
                if done.is_set() or not beh.active(now) or not self.link.is_up:
                    break
                asyncio.ensure_future(self._quiet(self._send("RENEW", mask=renew_mask, ttl_ms=ttl, _stream=True)))
                if lease_mask and now - last_lease >= self.LEASE_PERIOD_S:
                    last_lease = now
                    await self._quiet(self._lease(lease_mask, beh.name + " (watch)"))
        except asyncio.CancelledError:
            pass

    @staticmethod
    async def _quiet(coro):
        try:
            return await coro
        except (LinkError, ValueError):
            return None

    async def _motion(self, name: str, cmd: str, fields: dict, uses: int, leases: int, driver: str,
                      expect_s: float, wait_mask: int | None = None,
                      started: asyncio.Future | None = None) -> tuple[MotionResult, list[dict], Ack | None]:
        """Lease once, send the command, keep it alive while the local behaviour is active, and
        collect its MOTION_END events. Returns (result, events, ack)."""
        refuse = self._precheck(uses, driver)
        if refuse is not None:
            return refuse, [], None
        beh = self._take(name, driver, uses, expect_s)
        wait_mask = uses if wait_mask is None else wait_mask
        cmd_id = MESSAGES_BY_NAME[cmd]["id"]
        mark = self._event_n
        # fix round 7 (W7.2): no sit is exempt from the gate; the safety sit is the controller's own, part of STOP
        try:
            if leases:
                ack = await self._lease(leases, name)
                if not ack.ok:
                    beh.cancel()
                    return self._refusal_from_ack(ack), [], ack
            if beh.cancelled:
                # round 4, fix round 4 (R1): a halt or stop came while the lease was on its way; the command
                # is never sent (no await between this check and the send)
                if leases:
                    await self._quiet(self._send("HALT", mask=leases))
                return MotionResult(False, "cancelled before it began", "HALTED"), [], None
            ack = await self._send(cmd, **fields)
        except LinkError as e:
            beh.cancel()
            return self._refused("NO_LINK", f"no answer from the body ({e})"), [], None
        if ack.ok and cmd == "JOINT_MOVE":
            self._note_joint_goals(fields, ack)
        if not ack.ok:
            beh.cancel()
            if leases:
                await self._quiet(self._send("HALT", mask=leases))     # leave no lease behind
            return self._refusal_from_ack(ack), [], ack
        if started is not None and not started.done():
            started.set_result(MotionResult(True, "started", "STARTED"))
        done = asyncio.Event()
        keeper = asyncio.ensure_future(self._keeper(beh, uses, leases, done))
        ended, events = 0, []
        try:
            while ended & wait_mask != wait_mask:
                left = beh.deadline + 1.0 - self._now()
                since = (events[-1]["n"] + 1) if events else mark
                ev = await self.wait_event(
                    lambda e: e["event"] == "MOTION_END" and e["cmd_id"] == cmd_id and e["cmd_seq"] == ack.seq,
                    max(0.05, left), since=since)
                if ev is None:
                    await self._quiet(self._send("HALT", mask=uses))
                    return MotionResult(False, "took too long and was halted", "TIMEOUT"), events, ack
                events.append(ev)
                ended |= ev["mask"]
        finally:
            done.set()
            beh.cancel()
            keeper.cancel()
        await self._fresh_state()
        bad = [e for e in events if e["reason"] != "DONE"]
        code = bad[0]["reason"] if bad else "DONE"
        return MotionResult(not bad, self._reason_text(code, mark), code), events, ack

    def _reason_text(self, code: str, since: int) -> str:
        """Plain words for a stop reason. For CLIFF and NO_FLOOR the REFLEX event names the sensors,
        so the words say which edge: a stop while reversing at a back edge is the edge behind, not ahead."""
        text = REASON_TEXT.get(code, code.lower())
        if code not in ("CLIFF", "NO_FLOOR", "CLIFF_SIDE"):
            return text
        ev = next((e for e in reversed(self._events) if e["n"] >= since and e["event"] == "REFLEX"
                   and e["reason"] == code), None)
        if ev is None:
            return text
        rows = {n.split("_")[0] for n in bit_names("cliff_sensors", ev["a"])}
        where = self._rows_words(rows)
        if code == "CLIFF_SIDE":
            sides = {n.split("_")[1].lower() for n in bit_names("cliff_sensors", ev["a"]) if n.startswith("SIDE")}
            return "edge of the surface beside me" + (f" on my {sides.pop()}" if len(sides) == 1 else "")
        if code == "CLIFF":
            if rows == {"BOW"} or not rows:
                return text
            return ("edge of the surface " if len(rows) == 1 else "edges of the surface ") + where
        return f"no floor reading {where} (glass or glossy black surface)"

    @staticmethod
    def _rows_words(rows: set) -> str:
        """'ahead', 'behind', 'beside me', or two or three of them joined with 'and'."""
        words = [ROW_WORDS[r] for r in ("BOW", "STERN", "SIDE") if r in rows] or ["ahead"]
        return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]

    # ------------------------------------------------------------- motions

    def _joint_caps(self) -> dict:
        slow = 0.5 if self.state.thermal_step != "NORMAL" else 1.0
        return {j: self.limits["joints"][i]["speed_cap_dps"] * slow for i, j in enumerate(JOINTS)}

    def _note_joint_goals(self, fields: dict, ack) -> None:
        """Remember the end targets of an accepted JOINT_MOVE until its MOTION_END: the spine checks a
        new JOINT_MOVE against them for the joints it does not name (PROTOCOL.md 8.12, C14 step 2)."""
        for i, j in enumerate(ENVELOPE_JOINTS):
            if fields["mask"] >> i & 1:
                self._joint_goals[j] = (int(fields["target_cdeg"][i]), ack.seq)

    def _envelope_clamp(self, targets: dict) -> list:
        """Moves the end point of a JOINT_MOVE back inside the neck and head envelope (PROTOCOL.md 8.12,
        checklist B11) before it is sent; the spine refuses a point outside (C14). Works in whole cdeg
        with the spine's own integer test. Joints not named keep their present position; H2 is added
        to the move when a new H1 or H3 would put the present H2 over its sloping limit. Returns the
        joints changed. Nothing is done while the present point is itself outside (a spine-owned
        posture): the spine then refuses with ERR_OUT_OF_ENVELOPE and only POSTURE SIT brings it back."""
        if not any(j in targets for j in ENVELOPE_JOINTS):
            return []
        S = self.limits.get("safety") or self._own_limits["safety"]
        now = self.state.joints_deg
        cur = {j: int(round((now.get(j) or 0.0) * 100)) for j in ENVELOPE_JOINTS}
        if envelope_violation(S, [cur[j] for j in ENVELOPE_JOINTS]):
            return []
        p = dict(cur)
        p.update({j: int(round(targets[j] * 100)) for j in ENVELOPE_JOINTS if j in targets})
        changed = []

        def put(j, v):
            if p[j] != v:
                p[j] = v
                if j not in changed:
                    changed.append(j)
        put("N1", min(S["env_n1_max_cdeg"], max(S["env_n1_min_cdeg"], p["N1"])))
        put("N2", min(S["env_n2_max_cdeg"], max(S["env_n2_min_cdeg"], p["N2"])))
        over = p["N1"] + p["N2"] - S["env_n1_n2_sum_max_cdeg"]
        if over > 0:                                     # take it off the joint that was asked to move
            j = "N2" if "N2" in targets else "N1"
            put(j, p[j] - over)
        put("H1", min(S["env_h1_max_cdeg"], max(S["env_h1_min_cdeg"], p["H1"])))
        put("H3", min(S["env_h3_max_cdeg"], max(S["env_h3_min_cdeg"], p["H3"])))
        # A joint not named here may still be moving: the spine checks its end target (8.12, C14 step 2),
        # this side sees its present position. Keep the point inside for both.
        alt = dict(p)
        alt.update({j: g for j, (g, _) in self._joint_goals.items() if j in ENVELOPE_JOINTS and j not in targets})
        over = alt["N1"] + alt["N2"] - S["env_n1_n2_sum_max_cdeg"]
        if over > 0 and any(j in targets for j in ("N1", "N2")):
            j = "N2" if "N2" in targets else "N1"
            put(j, p[j] - over)
            alt[j] = p[j]
        h2max = min(envelope_h2_max_cdeg(S, p["H1"], p["H3"]), envelope_h2_max_cdeg(S, alt["H1"], alt["H3"]))
        put("H2", max(S["env_h2_min_cdeg"], min(h2max, p["H2"])))
        if envelope_violation(S, [p[j] for j in ENVELOPE_JOINTS]):
            return []                                    # cannot happen with the limits above; the spine decides
        for j in changed:
            targets[j] = p[j] / 100.0
        return changed

    @one_request("move_joints")
    async def move_joints(self, targets_deg: dict, *, duration_ms: int = 0, hold_gaze: bool = False,
                          max_speed_dps: float | None = None, driver: str = "agent",
                          name: str = "move", _started: asyncio.Future | None = None) -> MotionResult:
        """Move neck, head and tail joints (names N1, N2, H1, H2, H3, T1) to angles in degrees.

        Targets are clamped to the soft range the controller reports, then into the neck and head
        envelope (result.envelope names the joints that moved back inside). While a person is
        speaking the large joints (N1, N2, T1) are left out and each head joint moves at 20 % of its
        cap at most (H1 60, H2 and H3 48 deg/s)."""
        s = self.state
        clamped, targets = [], {}
        for j, deg in targets_deg.items():
            if j not in CORE_JOINTS:
                return self._refused("BAD_JOINT", f"{j} is not a joint this call can move")
            lim = self.limits["joints"][JOINTS.index(j)]
            lo, hi = lim["min_cdeg"] / 100.0, lim["max_cdeg"] / 100.0
            if j == "H2" and H2_SAFE is not None:          # revision B head: collision-free range only
                lo, hi = max(lo, H2_SAFE[0]), min(hi, H2_SAFE[1])
            if deg < lo or deg > hi:
                clamped.append(j)
            targets[j] = min(hi, max(lo, float(deg)))
        caps = self._joint_caps()
        limit_dps = {j: (min(caps[j], max_speed_dps) if max_speed_dps else caps[j]) for j in CORE_JOINTS}
        if self.person_speaking:
            frozen = [j for j in targets if j in LARGE_JOINTS]
            for j in frozen:
                del targets[j]
            if not targets:
                return self._refused("SPEAKING", "holding still while a person is speaking")
            for j in ("H1", "H2", "H3"):
                cap = SPEAKING_HEAD_FRACTION * self.limits["joints"][JOINTS.index(j)]["speed_cap_dps"]
                limit_dps[j] = min(limit_dps[j], cap)
        envelope = self._envelope_clamp(targets)
        need_ms = 0.0
        for j, deg in targets.items():
            cur = s.joints_deg.get(j)
            dist = abs(deg - (cur if cur is not None else 0.0))
            need_ms = max(need_ms, dist / limit_dps[j] * 1000.0)
            if limit_dps[j] < caps[j]:                   # slower than the cap: the duration sets the speed
                duration_ms = max(duration_ms, int(math.ceil(dist / limit_dps[j] * 1000.0)))
        duration_ms = int(min(duration_ms, self._own_limits["link"]["joint_move_max_ms"]))
        mask = mask_of("joint_mask", targets)
        hold = hold_gaze and all(j in targets for j in ("H1", "H2", "H3"))
        cdeg = [0] * 6
        for j, deg in targets.items():
            cdeg[JOINTS.index(j)] = int(round(deg * 100))
        ttl = self.limits["motion"]["intent_ttl_max_ms"]
        fields = dict(mask=mask, flags=1 if hold else 0, duration_ms=duration_ms, ttl_ms=ttl, target_cdeg=cdeg)
        expect = max(need_ms, duration_ms) / 1000.0 + 0.2
        wait = mask & ~0x1C if hold else mask
        if hold:
            res, events, ack = await self._hold_move(name, fields, mask, driver, expect)
        else:
            res, events, ack = await self._motion(name, "JOINT_MOVE", fields, mask, mask, driver, expect, wait,
                                                  started=_started)
        if ack is not None and ack.clamped:
            clamped += [n for n in bit_names("clamp_detail_joints", ack.detail) if n not in clamped and n != "DURATION"]
        res.clamped = clamped
        res.envelope = envelope
        return res

    @one_request("start_move")
    async def start_move(self, targets_deg: dict, *, duration_ms: int = 0, driver: str = "reflex",
                         name: str = "nudge") -> MotionResult:
        """Start a joint move and return as soon as the controller has accepted it (code STARTED) or
        refused it. The move is watched to its end in the background."""
        started = asyncio.get_running_loop().create_future()
        task = asyncio.ensure_future(self.move_joints(targets_deg, duration_ms=duration_ms, driver=driver,
                                                      name=name, _started=started))

        def finished(t):
            if not started.done():
                ok = not t.cancelled() and t.exception() is None
                started.set_result(t.result() if ok else MotionResult(False, "failed", "ERROR"))
        task.add_done_callback(finished)
        return await started

    async def _hold_move(self, name, fields, mask, driver, expect):
        """A steady-gaze move: the head part has no natural end, so wait for arrival and let the
        behaviour keep renewing in the background until something replaces it (at most 30 s)."""
        refuse = self._precheck(mask, driver)
        if refuse is not None:
            return refuse, [], None
        beh = self._take(name + " (steady gaze)", driver, mask, expect)
        beh.deadline = self._now() + 30.0
        try:
            ack = await self._lease(mask, name)
            if ack.ok and beh.cancelled:                  # fix round 4 (R1): halted while the lease was sent
                await self._quiet(self._send("HALT", mask=mask))
                return MotionResult(False, "cancelled before it began", "HALTED"), [], None
            if ack.ok:
                ack = await self._send("JOINT_MOVE", **fields)
                if ack.ok:
                    self._note_joint_goals(fields, ack)
        except LinkError as e:
            beh.cancel()
            return self._refused("NO_LINK", f"no answer from the body ({e})"), [], None
        if not ack.ok:
            beh.cancel()
            return self._refusal_from_ack(ack), [], ack
        asyncio.ensure_future(self._keeper(beh, mask, mask, asyncio.Event()))
        await asyncio.sleep(expect)
        await self._fresh_state()
        return MotionResult(True, "done", "DONE"), [], ack

    @one_request("look")
    async def look(self, yaw_deg: float, pitch_deg: float, roll_deg: float | None = None, *,
                   hold_gaze: bool = False, driver: str = "agent") -> MotionResult:
        """Point the head: yaw positive left, pitch positive up. Head joints only."""
        targets = {"H1": yaw_deg, "H2": pitch_deg}
        if roll_deg is not None or hold_gaze:
            targets["H3"] = roll_deg or 0.0
        return await self.move_joints(targets, hold_gaze=hold_gaze, driver=driver, name="look")

    @one_request("posture")
    async def posture(self, pose: str, *, owner_asked: bool = False, dock_approach: bool = False,
                      driver: str = "agent") -> MotionResult:
        """sit | stand | tall | tuck. LEAVE_DOCK is set only when owner_asked (checklist B6)."""
        pose = pose.lower()
        if pose not in ("sit", "stand", "tall", "tuck"):
            return self._refused("BAD_POSE", f"unknown pose {pose!r}")
        s = self.state
        up = pose in ("stand", "tall")
        if up:
            if s.body_type != "glide":
                return self._refused("ERR_UNSUPPORTED_BODY", f"this undercarriage cannot stand ({s.body_type})")
            if s.on_pad and not owner_asked:
                return self._refused("ON_PAD", "on the charging pad; I leave it only when the owner asks")
            low = self.limits["motion"]["battery_dock_only_pct"]
            if s.battery_pct is not None and s.battery_pct < low and not dock_approach:
                return self._refused("BATTERY", f"battery under {low} %")
        if pose == "tall" and "SLOPE_MODE" in s.inhibits:
            # revision C slope mode: TALL is refused (the spine refuses it too, ERR_POSTURE)
            return self._refused("ERR_POSTURE", self._posture_refusal_text("POSTURE", ENUMS["posture"][s.posture.upper()]
                                                                           if s.posture.upper() in ENUMS["posture"]
                                                                           else 0))
        if s.posture == pose and not s.active:
            return MotionResult(True, "already there", "DONE", posture=pose)
        flags = (mask_of("motion_flags", ["LEAVE_DOCK"]) if up and owner_asked else 0) | \
                (mask_of("motion_flags", ["DOCK_APPROACH"]) if dock_approach else 0)
        uses = HW if pose != "tuck" else HW | NECK_HEAD      # 8.4 table: on every body (the spine reports it)
        leases = HW if up else NECK_HEAD if pose == "tuck" else 0
        ttl = self.limits["motion"]["intent_ttl_max_ms"]
        res, events, _ = await self._motion("posture " + pose, "POSTURE",
                                            dict(pose=ENUMS["pose"][pose.upper()], flags=flags, ttl_ms=ttl),
                                            uses, leases, driver, expect_s=4.0)
        if events:
            res.posture = enum_name("posture", events[-1]["a"]).lower()
        return res

    def _cap_in_force(self, distance_mm: float) -> int:
        """The wheel speed cap the spine applies now: reverse 50 mm/s; forward 180 mm/s while the floor
        ahead is confirmed, otherwise 150 mm/s; 120 mm/s in slope mode (revision C, spec body_tools go)."""
        m = self.limits["motion"]
        if distance_mm < 0:
            return m["wheel_speed_rev_mm_s"]
        if "SLOPE_MODE" in self.state.inhibits:
            return min(m["wheel_speed_fwd_mm_s"], self.rules["slope_mode_speed_mm_s"])
        return m["wheel_speed_fwd_confirmed_mm_s"] if self.state.floor_confirmed else m["wheel_speed_fwd_mm_s"]

    # Q14 (revision C): the slow pace is a fixed fraction of the LEVEL caps, never raised by floor confirmation.
    SLOW_DIVISOR = 2

    def _speed_for(self, pace: str, distance_mm: float) -> int:
        """normal = the cap in force (forward asks for the confirmed-floor top speed and the spine grants
        what is in force); slow = half the level forward cap, 75 mm/s, fixed for the whole move; 25 mm/s in
        reverse (Q14, spec body_tools go, revision C)."""
        m = self.limits["motion"]
        if pace == "slow":
            cap = m["wheel_speed_rev_mm_s"] if distance_mm < 0 else m["wheel_speed_fwd_mm_s"]
            return max(1, cap // self.SLOW_DIVISOR)
        return m["wheel_speed_rev_mm_s"] if distance_mm < 0 else m["wheel_speed_fwd_confirmed_mm_s"]

    def _yaw_for(self, pace: str, arc: bool = False) -> int:
        """normal = the yaw cap on the spot (50 deg/s), arc_yaw_dps (30 deg/s) in an arc; slow = half of it,
        25 deg/s on the spot and 15 deg/s in an arc, rounded down (Q14, revision C)."""
        yaw = self.rules["arc_yaw_dps"] if arc else self.limits["motion"]["yaw_rate_dps"]
        return max(1, math.floor(yaw / self.SLOW_DIVISOR)) if pace == "slow" else yaw

    @one_request("go")
    async def go(self, distance_mm: float, turn_deg: float = 0.0, *, pace: str = "normal",
                 dock_approach: bool = False, driver: str = "agent", stuck_s: float = 3.0) -> MotionResult:
        """Turn in place by turn_deg (positive left), then drive straight by distance_mm.

        pace: 'normal' asks for the top speed and the controller grants what is in force (150 mm/s,
        180 mm/s only while the floor ahead is confirmed, 120 mm/s in slope mode, 50 mm/s in reverse; turns
        at 50 deg/s); 'slow' is 75 mm/s forward and 25 mm/s back, fixed, and half the yaw rate (Q14).
        Revision C: refused unless standing (seated or tall: "posture stand first"); a negative distance only
        backs straight along the path just driven, at most retrace_allowance_max_mm (the spine refuses
        anything else, REVERSE_NOT_RETRACE).
        The result carries the distance and turn actually covered, from odometry, and why it stopped."""
        m = self.limits["motion"]
        cap = m["travel_per_command_mm"]
        back = self.rules["retrace_allowance_max_mm"]
        distance_mm = max(-back, min(cap, float(distance_mm)))
        turn_deg = max(-180.0, min(180.0, float(turn_deg)))
        if round(distance_mm) == 0 and round(turn_deg * 100) == 0:
            return MotionResult(True, "nothing to do", "DONE", distance_mm=0.0, turn_deg=0.0)
        s0 = self.state
        if self.limits_mismatch:                 # Q22 first: the posture words would hide the real reason
            return self._refused("LIMITS_MISMATCH", LIMITS_MISMATCH_TEXT)
        if s0.posture != "stand":
            return self._refused("ERR_POSTURE", self._posture_refusal_text(
                "WHEEL_MOVE", ENUMS["posture"].get(s0.posture.upper(), ENUMS["posture"]["UNKNOWN"])))
        if distance_mm < 0 and round(turn_deg * 100) != 0:
            return self._refused("ERR_REVERSE_NOT_RETRACE",
                                 "I only back up straight along the path I just drove; I cannot turn while reversing")
        speed = self._speed_for(pace, distance_mm)
        yaw = self._yaw_for(pace)
        flags = mask_of("motion_flags", ["DOCK_APPROACH"]) if dock_approach else 0
        fields = dict(distance_mm=int(round(distance_mm)), turn_cdeg=int(round(turn_deg * 100)), speed_mm_s=speed,
                      yaw_rate_dps=max(1, yaw), flags=flags, ttl_ms=m["intent_ttl_max_ms"])
        accel = m["wheel_accel_mm_s2"]
        expect = abs(turn_deg) / max(1, yaw) + abs(distance_mm) / speed + speed / accel + 1.0
        watch = asyncio.ensure_future(self._watch_stuck(stuck_s, "go"))
        try:
            res, events, _ = await self._motion("go", "WHEEL_MOVE", fields, WHEELS, HW, driver, expect)
        finally:
            watch.cancel()
        if events:
            await self._settle()
            s1 = self.state
            dx, dy = s1.x_mm - s0.x_mm, s1.y_mm - s0.y_mm
            sign = -1.0 if distance_mm < 0 else 1.0
            res.distance_mm = round(sign * math.hypot(dx, dy), 1)
            res.turn_deg = events[-1]["b"] / 100.0 if events else 0.0
        if watch.done() and not watch.cancelled() and watch.result():
            res.ok, res.reason, res.code = False, "stuck: no progress for %.0f s" % stuck_s, "STUCK"
        elif res.ok and events and self._fell_short(distance_mm, turn_deg, res):
            # the spine ends a WHEEL_MOVE on its commanded distance (as the C++ does); MOTION_END a and b are
            # measured, so a move that "finished" well short of what was asked was slipping or blocked
            res.ok, res.code = False, "STUCK"
            res.reason = "stuck: the wheels turned but I did not move as far as asked (slipping or blocked)"
            for fn in list(self._stuck_subs):
                try:
                    fn("go")
                except Exception:
                    log.exception("stuck subscriber failed")
        return res

    SHORT_MM, SHORT_FRACTION, SHORT_DEG = 50.0, 0.2, 10.0

    def _fell_short(self, distance_mm: float, turn_deg: float, res: MotionResult) -> bool:
        """True when a finished move's measured distance or turn misses the asked one by more than
        max(50 mm, 20 %) or 10 deg: a decision of this package (wheel slip or a blocked wheel)."""
        d_err = abs(abs(distance_mm) - abs(res.distance_mm or 0.0))
        t_err = abs(abs(turn_deg) - abs(res.turn_deg or 0.0))
        return d_err > max(self.SHORT_MM, self.SHORT_FRACTION * abs(distance_mm)) or t_err > self.SHORT_DEG

    async def _settle(self, timeout: float = 2.5):
        """Wait until the wheels are at rest and no reflex sequence (back-off, sit) still holds them,
        so that a result measured afterwards is final."""
        end = self._now() + timeout
        await asyncio.sleep(0.02)
        while self._now() < end:
            s = self.state
            if s.speed_mm_s == 0 and s.yaw_rate_dps == 0 and "WHEELS" not in s.active:
                break
            await asyncio.sleep(0.02)

    async def _watch_stuck(self, window_s: float, what: str) -> bool:
        det = StuckDetector(window_s)
        while True:
            await asyncio.sleep(0.1)
            s = self.state
            if det.update(self._now(), s.x_mm, s.y_mm, s.heading_deg, "WHEELS" in s.active):
                await self._quiet(self._send("HALT", mask=WHEELS))
                for fn in list(self._stuck_subs):
                    try:
                        fn(what)
                    except Exception:
                        log.exception("stuck subscriber failed")
                return True

    @one_request("drive_to")
    async def drive_to(self, x_mm: float, y_mm: float, *, stop_short_mm: float = 0.0, max_path_mm: float = 3000.0,
                       dock_approach: bool = False, driver: str = "agent", stuck_s: float = 3.0,
                       tolerance_mm: float = 6.0, pace: str = "normal") -> MotionResult:
        """Local navigation to a point in the odometry frame with a WHEEL_VELOCITY stream.

        Line of sight only: no path planning. Stops `stop_short_mm` before the point, after
        `max_path_mm` of path, when a reflex stops the wheels, or when stuck for `stuck_s`."""
        s0 = self.state
        if s0.posture != "stand":
            return self._refused("ERR_POSTURE", self._posture_refusal_text(
                "WHEEL_VELOCITY", ENUMS["posture"].get(s0.posture.upper(), ENUMS["posture"]["UNKNOWN"])))
        refuse = self._precheck(WHEELS, driver)
        if refuse is not None:
            return refuse
        m = self.limits["motion"]
        beh = self._take("go_to", driver, WHEELS, max_path_mm / m["wheel_speed_fwd_mm_s"] + 8.0)
        flags = mask_of("motion_flags", ["DOCK_APPROACH"]) if dock_approach else 0
        ttl = m["intent_ttl_max_ms"]
        det = StuckDetector(stuck_s)
        path, last = 0.0, (s0.x_mm, s0.y_mm)
        mark, last_lease = self._event_n, -1e9
        result = None
        try:
            while result is None:
                now = self._now()
                if beh.cancelled:                         # fix round 4 (R1): halted or stopped from outside
                    result = MotionResult(False, "halted", "HALTED")
                    break
                if not beh.active(now):
                    result = MotionResult(False, "took too long", "TIMEOUT")
                    break
                if now - last_lease >= self.LEASE_PERIOD_S:
                    last_lease = now
                    ack = await self._lease(HW, "go_to (navigation)")
                    if not ack.ok:
                        result = self._refusal_from_ack(ack)
                        break
                s = self.state
                path += math.hypot(s.x_mm - last[0], s.y_mm - last[1])
                last = (s.x_mm, s.y_mm)
                bearing, dist = bearing_to(s.x_mm, s.y_mm, s.heading_deg, x_mm, y_mm)
                remaining = dist - stop_short_mm
                if remaining <= tolerance_mm:
                    result = MotionResult(True, "arrived", "DONE")
                    break
                if path >= max_path_mm:
                    result = MotionResult(False, f"gave up after {max_path_mm / 1000:.0f} m of path", "PATH_LIMIT")
                    break
                if abs(bearing) > 15.0:
                    v, w = 0.0, math.copysign(min(self._yaw_for(pace), max(12.0, abs(bearing) * 2.0)), bearing)
                else:
                    v, w = self._arc(min(self._speed_for(pace, 1.0) if pace == "slow" else m["wheel_speed_fwd_mm_s"],
                                         max(25.0, remaining * 1.5)), bearing * 3.0, pace)
                if beh.cancelled:                         # fix round 4 (R1): halted during the lease above;
                    result = MotionResult(False, "halted", "HALTED")   # no await between check and send
                    break
                ack = await self._quiet(self._send("WHEEL_VELOCITY", v_mm_s=int(v), yaw_rate_cdps=int(w * 100),
                                                   flags=flags, ttl_ms=ttl, _stream=True))
                blocked = ack is not None and not ack.ok
                ev = next((e for e in self._events if e["n"] >= mark and e["reason"] != "BUMPER"
                           and (e["event"] in ("REFLEX", "FAULT_RAISED") and (e["mask"] & HW or e["event"] != "REFLEX"))),
                          None)
                if ev is not None:
                    result = MotionResult(False, self._reason_text(ev["reason"], mark), ev["reason"])
                    break
                if blocked and ack.result not in ("ERR_INHIBIT", "ERR_BUSY", "ERR_NO_LEASE") or \
                        (ack is not None and ack.result == GATE_HELD):
                    result = self._refusal_from_ack(ack)
                    break
                if det.update(now, s.x_mm, s.y_mm, s.heading_deg, True):
                    why = self._refusal_from_ack(ack).reason if blocked else "wheels not making progress"
                    result = MotionResult(False, f"stuck for {stuck_s:.0f} s ({why})", "STUCK")
                    for fn in list(self._stuck_subs):
                        fn("go_to")
                    break
                await asyncio.sleep(self.NAV_PERIOD_S)
        except LinkError as e:
            result = self._refused("NO_LINK", f"no answer from the body ({e})")
        finally:
            beh.cancel()
            if self.link.is_up:
                await self._quiet(self._send("HALT", mask=WHEELS))
        await self._settle()
        await self._fresh_state()
        s1 = self.state
        result.distance_mm = round(math.hypot(s1.x_mm - s0.x_mm, s1.y_mm - s0.y_mm), 1)
        result.turn_deg = round((s1.heading_deg - s0.heading_deg + 180.0) % 360.0 - 180.0, 1)
        return result

    def _arc(self, v: float, w_dps: float, pace: str = "normal") -> tuple[float, float]:
        """Revision C arc rule (spec wheels.arc_rule) before sending: the yaw rate at most arc_yaw_dps (half of it
        at the slow pace) and the outer wheel at most the arc wheel speed, so the spine never has to clamp."""
        wmax = self._yaw_for(pace, arc=True)
        w = max(-wmax, min(wmax, w_dps))
        rim = math.radians(abs(w)) * self._own_limits["bodies"]["glide"]["track_um"] / 2000.0
        vmax = max(0.0, self.rules["arc_wheel_speed_mm_s"] - math.ceil(rim))
        return min(v, vmax), w

    def knock_time_s(self, taps: int) -> float:
        """How long a knock of `taps` takes at most, from the revision C profile (PROTOCOL.md 8.7, spec
        safety_limits.knock): rest to the approach point (the knock pose with N1 knock_approach_cdeg short of it,
        11 deg in revision C) at the caps; per tap the final approach and the press at knock_approach_dps (at
        most approach + press degrees) and the lift back to the approach point at the N1 cap; then the approach
        point back to rest. Every figure is read from the limits."""
        S = self.limits.get("safety") or self._own_limits["safety"]
        caps = {j: self.limits["joints"][i]["speed_cap_dps"] for i, j in enumerate(JOINTS)}
        rest = S["pose_rest_cdeg"]
        approach = list(S["pose_knock_cdeg"])
        approach[0] -= S["knock_approach_cdeg"]
        line = max(abs(approach[i] - rest[i]) / 100.0 / caps[j] for i, j in enumerate(ENVELOPE_JOINTS))
        slow = (S["knock_approach_cdeg"] + S["knock_press_cdeg"]) / 100.0 / S["knock_approach_dps"]
        lift = (S["knock_approach_cdeg"] + S["knock_press_cdeg"]) / 100.0 / caps["N1"]
        return 2 * line + taps * (slow + lift)

    @one_request("knock")
    async def knock(self, taps: int, *, driver: str = "agent") -> MotionResult:
        """Tap the surface with the bill tip. Only when sitting, and only when the depth sensor shows a
        surface at least knock_surface_min_mm (150 mm) ahead (the spine checks the same, C12, and also
        the knock pose's reach). Taps are clamped to 1..knock_taps_max (5)."""
        top = self.limits["motion"]["knock_taps_max"]
        taps = max(1, min(top, int(taps)))
        if self.state.posture != "sit":
            return self._refused("ERR_POSTURE", f"I knock only when sitting (now: {self.state.posture})")
        S = self.limits.get("safety") or self._own_limits["safety"]
        ahead = self.state.floor_ahead_mm
        if ahead is None or ahead < S["knock_surface_min_mm"]:
            seen = "no surface seen ahead" if ahead is None else f"surface only {ahead} mm ahead"
            return self._refused("ERR_NO_SURFACE", f"{seen}; I knock only on a surface at least "
                                                   f"{S['knock_surface_min_mm']} mm ahead")
        ttl = self.limits["motion"]["intent_ttl_max_ms"]
        res, events, _ = await self._motion("knock", "KNOCK", dict(taps=taps, ttl_ms=ttl), NECK_HEAD, NECK_HEAD,
                                            driver, expect_s=1.0 + self.knock_time_s(taps))
        res.taps = events[-1]["a"] if events else 0
        return res

    def halt_mark(self) -> int:
        """A mark to pass to halted_since() later (fix round 5, W5.1)."""
        return self._halt_n

    def halted_since(self, mark: int, resources: int = 0xFF) -> bool:
        """True when a stop, or a halt of any of these resources, was sent after `mark` (fix round 5, W5.1). A
        motion of several steps checks this before each step, so the hold on speech ends the whole of it."""
        if self._halt_n <= mark:
            return False
        if self._halt_n - mark > len(self._halt_log):
            return True                                  # (more halts than the log keeps: count it as halted)
        return any(n > mark and m & resources for n, m in self._halt_log)

    def _note_halt(self, resources: int) -> None:
        self._halt_n += 1
        self._halt_log.append((self._halt_n, resources))

    async def stop(self) -> MotionResult:
        """Stop everything and sit. Always allowed; every local behaviour is cancelled first. Raises the hold counter
        (fix round 6, G1): no movement request that started before the stop sends anything more."""
        self.last_stop_n = self.note_hold("stop")
        self._note_halt(0xFF)
        for b in self._behaviours:
            b.cancel()
        try:
            ack = await self._send("STOP")
        except LinkError as e:
            return self._refused("NO_LINK", f"no answer from the body ({e}); it stops and sits by itself")
        return MotionResult(ack.ok, "stopped; sitting" if ack.ok else ack.result.lower(), ack.result)

    async def halt(self, resources: int = 0xFF, *, urgent: bool = False) -> bool:
        """Stop motion in place on these resources (no sit) and drop their leases. urgent (fix round 8, W8.1; the
        hold on speech): the HALT is sent the way STOP is sent, ahead of a command waiting on the link."""
        self._note_halt(resources)
        for b in self._behaviours:
            if b.resources & resources:
                b.cancel()
        ack = await self._quiet(self._send("HALT", _urgent=urgent, mask=resources))
        return bool(ack and ack.ok)

    # --------------------------------------------------------------- others

    async def lights(self, pattern: str, colour: str = "teal", *, brightness_pct: int = 60, param: int = 0,
                     duration_ms: int = 0, remote: bool = False) -> MotionResult:
        """Show a pattern on the speculum strips. Violet is reserved for remote sessions."""
        pattern, colour = pattern.upper(), colour.upper()
        if pattern not in ENUMS["light_pattern"] or colour not in ENUMS["light_colour"]:
            return self._refused("BAD_ARG", "unknown light pattern or colour")
        if colour == "VIOLET" and not (remote or self.remote_session):
            return self._refused("RESERVED", "violet is reserved for remote sessions")
        if self.remote_session and not remote:
            # the whole session shows violet, with no silent mode (review B11/S7): a local behaviour that
            # turns the light off puts the session's violet back instead
            # (a timed pattern would end in OFF, so every request becomes steady solid violet)
            pattern, colour, brightness_pct, duration_ms = "SOLID", "VIOLET", max(int(brightness_pct), 60), 0
        top = MESSAGES_BY_NAME["LIGHTS"]["fields"][4]["range"][1]
        fields = dict(pattern=ENUMS["light_pattern"][pattern], colour=ENUMS["light_colour"][colour],
                      brightness_pct=max(0, min(100, int(brightness_pct))), param=max(0, min(255, int(param))),
                      duration_ms=max(0, min(top, int(duration_ms))))
        try:
            ack = await self._send("LIGHTS", **fields)
        except LinkError as e:
            return self._refused("NO_LINK", f"no answer from the body ({e})")
        self.lights_log.append(dict(t=self._now(), pattern=pattern, colour=colour, ok=ack.ok,
                                    brightness_pct=fields["brightness_pct"], param=fields["param"],
                                    duration_ms=fields["duration_ms"]))
        return MotionResult(True, "done", "DONE") if ack.ok else self._refusal_from_ack(ack)

    async def clear_faults(self, names=None) -> tuple[bool, list[str]]:
        """FAULT_CLEAR. Returns (all cleared, names still latched)."""
        mask = mask_of("faults", names) if names else (1 << len(BITFIELDS["faults"])) - 1
        ack = await self._send("FAULT_CLEAR", faults=mask)
        return ack.ok, ([] if ack.ok else bit_names("faults", ack.detail))

    async def sim_input(self, **changes) -> Ack:
        """Host build only: change simulated inputs. Unnamed inputs keep their defaults, so pass
        everything that should stay asserted. bits is a list of names from bitfield sim_inputs."""
        c = CONSTANTS
        f = {"inputs": 0, "cliff_mm": [0] * self.rules["cliff_sensor_count"],
             "depth_floor_mm": c["sim_default_depth_floor_mm"],
             "battery_mV": c["sim_default_battery_mV"], "battery_pct": c["sim_default_battery_pct"],
             "servo_temp_C": c["sim_default_servo_temp_C"], "pitch_err_cdeg": 0, "roll_err_cdeg": 0,
             "stalled": 0, "cliff_stale": 0}
        for k, v in changes.items():
            if k == "bits":
                f["inputs"] = mask_of("sim_inputs", v)
            else:
                f[k] = v
        return await self._send("SIM_INPUT", **f)


def enum_name_bit(table: str, number: int) -> str:
    names = {v: k for k, v in BITFIELDS[table].items()}
    return names.get(number, f"BIT{number}")
