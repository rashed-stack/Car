"""VirtualMCU: a Python model of the Risha safety controller ("the spine").

It follows protocol/PROTOCOL.md and enforces protocol/limits.json by itself, whatever the brain
sends. It is a pure stepped model: `feed(bytes)` handles frames from the brain, `tick()` advances
one control period (5 ms), `take_output()` returns the bytes to send. `server.py` puts it on a TCP
port or an in-process pipe. Nothing here has been compared with real hardware.

Simulation beyond the protocol's "ideal plant" (section 18): a flat world with an optional table
edge, wall and charging pad (`World`), battery drain and servo warming (simple first-order models,
see BatteryModel and `_update_thermal`), and a fault injector (`mcu.inject`).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from ..link import codec
from ..link.codec import BITFIELDS, ENUMS, MESSAGES_BY_NAME, ProtocolError
from ..paths import load_limits, load_spec

FW_VERSION = (0, 1, 0)

ST = ENUMS["state"]
PO = ENUMS["posture"]
POSE = ENUMS["pose"]
RES = ENUMS["result"]
EV = ENUMS["event"]
RE = ENUMS["reason"]
TH = ENUMS["thermal_step"]
BA = ENUMS["battery_step"]
BODY = ENUMS["body_type"]
IDS = ENUMS["identity_status"]
INH = {k: 1 << v for k, v in BITFIELDS["inhibit"].items()}
FLT = {k: 1 << v for k, v in BITFIELDS["faults"].items()}
IO = {k: 1 << v for k, v in BITFIELDS["io"].items()}
SIMB = {k: 1 << v for k, v in BITFIELDS["sim_inputs"].items()}
RESB = {k: 1 << v for k, v in BITFIELDS["resource_mask"].items()}
MFLAG = {k: 1 << v for k, v in BITFIELDS["motion_flags"].items()}
BUILD = {k: 1 << v for k, v in BITFIELDS["build_flags"].items()}

HIPS, WHEELS = RESB["HIPS"], RESB["WHEELS"]
HW = HIPS | WHEELS
CORE = 0x3F                      # N1, N2, H1, H2, H3, T1
NECK_HEAD = 0x1F                 # N1, N2, H1, H2, H3
TUCK_BREAKERS = RESB["N1"] | RESB["N2"] | RESB["H1"]
NOT_AVAILABLE = 32767
NO_SIT_FAULTS = FLT["STOP_BUTTON"] | FLT["BATTERY_CRITICAL"] | FLT["BODY_CHANGED"]
NEVER_CLEAR = FLT["BODY_CHANGED"] | FLT["SELF_TEST"] | FLT["INTERNAL"]
NOT_DUPLICATED = ("HELLO", "GET_STATUS", "GET_JOINT_LIMITS", "GET_MOTION_LIMITS")


def _clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def _i16(v):
    return int(_clamp(round(v), -32768, 32767))


def _wrap_cdeg(deg: float) -> int:
    c = int(round(deg * 100))
    return (c + 18000) % 36000 - 18000


class Persist:
    """True once a condition has held continuously for a given time (checked once per tick)."""

    def __init__(self):
        self.since = None

    def update(self, cond: bool, now: int, ms: int) -> bool:
        if not cond:
            self.since = None
            return False
        if self.since is None:
            self.since = now
        return now - self.since >= ms


@dataclass
class World:
    """The floor the simulated robot stands on. Coordinates are mm in the frame the robot boots in
    (the odometry frame), measured at the axle midpoint; the robot starts at (0, 0) heading 0.

    table  (x_min, x_max, y_min, y_max): the surface ends there and the floor is drop_mm lower.
    wall_x a wall across the path at this x: the bow bumper closes on it and the robot cannot pass.
    pad    (x, y) of the charging pad centre: pad power appears when the robot's dock point is
           within the spec's position tolerance of it and the robot is seated.
    """
    table: tuple | None = None
    drop_mm: float = 700.0
    wall_x: float | None = None
    pad: tuple | None = None

    def on_surface(self, x: float, y: float) -> bool:
        if self.table is None:
            return True
        x0, x1, y0, y1 = self.table
        return x0 <= x <= x1 and y0 <= y <= y1

    def floor_ahead(self, x: float, y: float, heading_deg: float, limit: float) -> float:
        """Distance along the heading from (x, y) to the table edge, at most `limit`."""
        if self.table is None:
            return limit
        if not self.on_surface(x, y):
            return 0.0
        x0, x1, y0, y1 = self.table
        c, s = math.cos(math.radians(heading_deg)), math.sin(math.radians(heading_deg))
        d = limit
        if c > 1e-9:
            d = min(d, (x1 - x) / c)
        elif c < -1e-9:
            d = min(d, (x0 - x) / c)
        if s > 1e-9:
            d = min(d, (y1 - y) / s)
        elif s < -1e-9:
            d = min(d, (y0 - y) / s)
        return max(0.0, d)


@dataclass
class SimInputs:
    """The simulated inputs that SIM_INPUT replaces all at once (PROTOCOL.md section 18)."""
    bits: int = 0
    cliff_mm: list = field(default_factory=lambda: [0, 0, 0, 0])
    depth_floor_mm: int = codec.CONSTANTS["sim_default_depth_floor_mm"]
    battery_mV: int = codec.CONSTANTS["sim_default_battery_mV"]
    battery_pct: int = codec.CONSTANTS["sim_default_battery_pct"]
    servo_temp_C: int = codec.CONSTANTS["sim_default_servo_temp_C"]
    pitch_err_cdeg: int = 0
    roll_err_cdeg: int = 0

    def as_fields(self) -> dict:
        return {"inputs": self.bits, "cliff_mm": list(self.cliff_mm), "depth_floor_mm": self.depth_floor_mm,
                "battery_mV": self.battery_mV, "battery_pct": self.battery_pct,
                "servo_temp_C": self.servo_temp_C, "pitch_err_cdeg": self.pitch_err_cdeg,
                "roll_err_cdeg": self.roll_err_cdeg}


class Inject:
    """Fault injection for tests, beyond what SIM_INPUT can do."""

    def __init__(self):
        self.blocked_joints: set[int] = set()     # joint cannot move: leads to SERVO_STALL (R4)
        self.servo_temp: dict[int, float] = {}    # per-joint temperature override, C
        self.imu_silent = False                   # fault IMU (R23)
        self.cliff_sensor_silent = False          # fault CLIFF_SENSOR (R23)
        self.wheel_slip = False                   # wheels turn but the robot does not move
        self.internal_fault = False               # fault INTERNAL at the next tick
        self.drop_responses = 0                   # the next n responses are lost on the way out
        self.drop_commands = 0                    # the next n command frames are lost on the way in
        self.mute = False                         # nothing at all is sent (dead link)


class BatteryModel:
    """Charge and voltage. A simulation assumption, not a measured pack model: charge falls with
    the current drawn, voltage falls 25 mV per percent from the last values set by SIM_INPUT."""
    MV_PER_PCT = 25.0

    def __init__(self, spec: dict, inputs: SimInputs, time_scale: float):
        self.capacity_mAh = spec["power"]["capacity_Ah"] * 1000.0
        self.charge_mA = spec["power"]["charger"]["charge_current_A"] * 1000.0
        self.time_scale = time_scale
        self.set(inputs.battery_mV, inputs.battery_pct)
        self.mA = 0.0

    def set(self, mV: int, pct: int):
        self.ref_mV, self.ref_pct, self.pct = float(mV), float(pct), float(pct)

    @property
    def mV(self) -> int:
        return int(round(_clamp(self.ref_mV - (self.ref_pct - self.pct) * self.MV_PER_PCT, 0, 65535)))

    def step(self, dt_s: float, load_mA: float, charging: bool):
        self.mA = -self.charge_mA if charging else load_mA
        self.pct = _clamp(self.pct - self.mA * dt_s * self.time_scale / 3600.0 / self.capacity_mAh * 100.0,
                          0.0, 100.0)


# ---------------------------------------------------------------- motions

class Seg:
    """Straight-line move of several joints over one common duration (PROTOCOL.md 8.3 rules 1 to 4)."""

    def __init__(self, m: "VirtualMCU", targets: dict, duration_ms: int = 0):
        self.start = {j: m.cmd[j] for j in targets}
        self.target = {j: float(_clamp(t, m.J[j]["min_cdeg"], m.J[j]["max_cdeg"])) for j, t in targets.items()}
        self.clamped = {j for j, t in targets.items() if self.target[j] != t}
        need = 0
        for j in targets:
            dist = abs(self.target[j] - self.start[j])
            need = max(need, m.ceil_tick(dist * 10.0 / m.joint_cap_dps(j)))
        self.need_ms = need
        self.T = max(int(duration_ms), need)
        self.t0 = m.now

    def step(self, m: "VirtualMCU", only=None) -> bool:
        frac = 1.0 if self.T <= 0 else min(1.0, (m.now - self.t0) / self.T)
        done = frac >= 1.0
        for j in self.target:
            if only is not None and j not in only:
                continue
            m.drive_joint(j, self.start[j] + (self.target[j] - self.start[j]) * frac)
            if abs(m.cmd[j] - self.target[j]) > 0.5 and not (m.limp >> j) & 1:
                done = False
        return done


class Motion:
    composite = False          # True: losing any resource ends the whole motion
    posture_seq = False

    def __init__(self, m, cmd_id, seq, mask, ttl_ms, flags=0):
        self.cmd_id, self.seq, self.mask, self.flags = cmd_id, seq, mask, flags
        self.intent_until = None if ttl_ms is None else m.now + ttl_ms
        self.lease_mask = mask

    def step(self, m): ...
    def result(self, m): return 0, 0
    def on_end(self, m, mask, reason): ...


class JointMotion(Motion):
    def __init__(self, m, cmd_id, seq, mask, ttl, targets, duration_ms, hold):
        super().__init__(m, cmd_id, seq, mask, ttl)
        self.seg = Seg(m, targets, duration_ms)
        self.hold = hold
        self.hold_ref = None

    def step(self, m):
        if self.hold_ref is not None:
            h, p, r, j2, j3, j4 = self.hold_ref
            dh = (m.heading - h + 180.0) % 360.0 - 180.0
            for j, want in ((2, j2 - dh * 100.0), (3, j3 - (m.pitch_cdeg - p)), (4, j4 - (m.roll_cdeg - r))):
                if (self.mask >> j) & 1:
                    m.drive_joint(j, want)
            return
        active = [j for j in self.seg.target if (self.mask >> j) & 1]
        if self.seg.step(m, only=set(active)):
            done_mask = self.mask
            if self.hold:
                self.hold_ref = (m.heading, m.pitch_cdeg, m.roll_cdeg, m.cmd[2], m.cmd[3], m.cmd[4])
                done_mask &= ~0x1C
            if done_mask:
                m.end(self, done_mask, RE["DONE"])


class DevHipMotion(Motion):
    composite = True

    def __init__(self, m, cmd_id, seq, ttl, left, right, duration_ms):
        super().__init__(m, cmd_id, seq, HW, ttl)
        self.seg = Seg(m, {6: left, 7: right}, duration_ms)

    def step(self, m):
        if self.seg.step(m):
            m.end(self, self.mask, RE["DONE"])


class PostureMotion(Motion):
    composite = True
    posture_seq = True

    def __init__(self, m, cmd_id, seq, mask, ttl, pose, flags):
        super().__init__(m, cmd_id, seq, mask, None if pose == POSE["SIT"] else ttl, flags)
        self.pose = pose
        self.lease_mask = {POSE["SIT"]: 0, POSE["TUCK"]: NECK_HEAD}.get(pose, HW) & mask
        self.neck = None
        self.wait_since = m.now
        hips = m.L["poses"]["hips"]
        self.hip_target = float({POSE["STAND"]: hips["stand_cdeg"], POSE["TALL"]: hips["tall_cdeg"]}
                                .get(pose, hips["sit_cdeg"]))
        self.needs_hips = m.glide and (pose in (POSE["STAND"], POSE["TALL"]) or m.motor_enable)
        self.phase = "enable" if self.needs_hips else ("neck" if pose == POSE["TUCK"] else "done")
        if self.needs_hips and pose in (POSE["STAND"], POSE["TALL"]):
            m.set_motor_enable(True)

    def reached(self):
        return {POSE["SIT"]: PO["SIT"], POSE["STAND"]: PO["STAND"], POSE["TALL"]: PO["TALL"],
                POSE["TUCK"]: PO["TUCK"]}[self.pose]

    def result(self, m):
        return (self.reached() if self.phase == "done" else m.posture_now(ignore=self)), 0

    def step(self, m):
        if self.phase == "enable":
            if not m.motor_enable:             # seated with the motors off and asked to sit or tuck
                self.phase = "neck" if self.pose == POSE["TUCK"] else "done"
            elif m.now - m.motor_enable_since < m.motor_settle_ms:
                return
            elif m.bus_silent():
                if m.now - self.wait_since >= 500:
                    m.raise_fault(FLT["SERVO_BUS"] if m.sim.bits & SIMB["SERVO_BUS_SILENT"] else FLT["WHEEL_BUS"])
                return
            else:
                self.phase = "brake"
        if self.phase == "brake":
            m.wheel_brake = True
            if m.vl == 0.0 and m.vr == 0.0:
                self.phase = "hips"
            else:
                return
        if self.phase == "hips":
            rate = min(m.L["reflex"]["hip_pose_rate_cdps"] * m.slow_factor(), m.joint_cap_dps(6) * 100.0)
            if m.drive_hips(self.hip_target, rate):
                if self.pose in (POSE["SIT"], POSE["TUCK"]):
                    # 8.4 SIT: MOTOR_ENABLE goes low 200 ms after the hips arrive; that is part of
                    # the sequence (posture TRANSITION, HIPS and WHEELS active until then)
                    self.off_at = m.now + m.L["reflex"]["motor_enable_off_after_sit_ms"]
                    self.phase = "motor_off"
                else:
                    self.phase = "done"
            else:
                return
        if self.phase == "motor_off":
            if m.now < self.off_at:
                return
            if m.hips_down():
                m.set_motor_enable(False)
            self.phase = "neck" if self.pose == POSE["TUCK"] else "done"
        if self.phase == "neck":
            if self.neck is None:
                self.neck = Seg(m, dict(enumerate(m.L["poses"]["tuck_cdeg"][:5])))
            if self.neck.step(m):
                self.phase = "done"
                m.tuck_latched = True
            else:
                return
        if self.phase == "done":
            m.end(self, self.mask, RE["DONE"])

    def on_end(self, m, mask, reason):
        mid_change = self.needs_hips and self.phase in ("enable", "brake", "hips", "motor_off")
        if mid_change and reason in (RE["INTENT_EXPIRED"], RE["LEASE_EXPIRED"]):
            m.request_sit()
        elif mid_change and reason == RE["SUPERSEDED"] and not m.taking_hips:
            m.request_sit()                    # a neck command cut a tuck short: finish sitting


class KnockMotion(Motion):
    composite = True

    def __init__(self, m, cmd_id, seq, ttl, taps):
        super().__init__(m, cmd_id, seq, NECK_HEAD, ttl)
        p = m.L["poses"]
        knock = dict(enumerate(float(x) for x in p["knock_cdeg"][:5]))
        up = dict(knock)
        up[1] = knock[1] - p["knock_lift_cdeg"]
        half = m.L["reflex"]["knock_tap_period_ms"] // 2
        self.plan = [(up, 0, False)]
        for _ in range(taps):
            self.plan += [({1: knock[1]}, half, True), ({1: up[1]}, half, False)]
        self.plan.append((dict(enumerate(float(x) for x in p["neck_rest_cdeg"][:5])), 0, False))
        self.i = 0
        self.seg = None
        self.taps_done = 0

    def result(self, m):
        return self.taps_done, 0

    def step(self, m):
        if self.seg is None:
            targets, dur, _ = self.plan[self.i]
            self.seg = Seg(m, targets, dur)
        if self.seg.step(m):
            if self.plan[self.i][2]:
                self.taps_done += 1
            self.i += 1
            self.seg = None
            if self.i >= len(self.plan):
                m.end(self, self.mask, RE["DONE"])


class WheelMotion(Motion):
    """Shared by WHEEL_MOVE and WHEEL_VELOCITY: keeps the measured distance and heading change."""

    def __init__(self, m, cmd_id, seq, ttl, flags):
        super().__init__(m, cmd_id, seq, WHEELS, ttl, flags)
        self.dist = 0.0        # signed, along the path, mm
        self.path = 0.0        # unsigned path length, mm
        self.dh = 0.0          # heading change, degrees
        m.wheel_brake = False

    def account(self, v, w_dps, dt):
        self.dist += v * dt
        self.path += abs(v) * dt
        self.dh += w_dps * dt

    def result(self, m):
        return _i16(self.dist), _i16(self.dh * 100.0)

    def on_end(self, m, mask, reason):
        if reason != RE["DONE"]:
            m.wheel_brake = True


def _approach(rem: float, s: float, cap: float, a: float, dt: float) -> float:
    """Next speed (>= 0) toward a point `rem` away: never above cap, never speeding up faster than
    a, and always able to stop at the point with deceleration a."""
    stop = a * (-dt + math.sqrt(dt * dt + 2.0 * max(rem, 0.0) / a))
    nxt = min(cap, s + a * dt, stop)
    return max(nxt, s - a * dt, 0.0) if nxt < s else nxt


class WheelMove(WheelMotion):
    def __init__(self, m, cmd_id, seq, ttl, flags, distance, turn_deg, speed, yaw_rate):
        super().__init__(m, cmd_id, seq, ttl, flags)
        self.distance, self.turn, self.speed, self.yaw_rate = float(distance), float(turn_deg), speed, yaw_rate
        self.phase = "settle"

    def step(self, m):
        dt, a = m.dt, float(m.M["wheel_accel_mm_s2"])
        if self.phase == "settle":             # take over from whatever the wheels were doing
            m.rim_toward(0.0, 0.0, m.M["wheel_brake_mm_s2"])
            if m.vl == 0.0 and m.vr == 0.0:
                self.phase = "turn"
            else:
                return
        if self.phase == "turn":
            rem = (self.turn - self.dh) * (1 if self.turn >= 0 else -1)
            if rem <= 1e-6:
                m.vl = m.vr = 0.0
                self.phase = "straight"
            else:
                sgn = 1.0 if self.turn >= 0 else -1.0
                cap = math.radians(min(self.yaw_rate, m.yaw_cap_dps())) * m.half_track
                s = abs(m.vr)
                s = _approach(math.radians(rem) * m.half_track, s, cap, a, dt)
                if s * dt >= math.radians(rem) * m.half_track:
                    s = math.radians(rem) * m.half_track / dt
                m.vl, m.vr = -sgn * s, sgn * s
                return
        if self.phase == "straight":
            sgn = 1.0 if self.distance >= 0 else -1.0
            rem = (self.distance - self.dist) * sgn
            if rem <= 1e-6:
                m.vl = m.vr = 0.0
                m.end(self, WHEELS, RE["DONE"])
                return
            cap = min(self.speed, m.speed_cap(sgn))
            s = _approach(rem, abs(m.vl), cap, a, dt)
            if s * dt >= rem:
                s = rem / dt
            m.vl = m.vr = sgn * s

    def result(self, m):
        d = self.distance if abs(self.dist - self.distance) < 0.01 else self.dist
        t = self.turn if abs(self.dh - self.turn) < 0.0001 else self.dh
        return _i16(d), _i16(t * 100.0)


class WheelVelocity(WheelMotion):
    def __init__(self, m, cmd_id, seq, ttl, flags, v, w_dps):
        super().__init__(m, cmd_id, seq, ttl, flags)
        self.v, self.w = float(v), float(w_dps)

    def step(self, m):
        v = _clamp(self.v, -m.speed_cap(-1.0), m.speed_cap(1.0))
        w = _clamp(self.w, -m.yaw_cap_dps(), m.yaw_cap_dps())
        off = math.radians(w) * m.half_track
        m.rim_toward(v - off, v + off, m.M["wheel_accel_mm_s2"])
        speed = abs((m.vl + m.vr) / 2.0)
        brake_dist = speed * speed / (2.0 * m.M["wheel_brake_mm_s2"])
        if self.path + brake_dist + speed * m.dt >= m.M["travel_per_command_mm"]:
            m.end(self, WHEELS, RE["TRAVEL_CAP"])          # R7: brake and wait


class ReflexSit:
    """PROTOCOL.md 13.1, with the cliff back-off of 13.2 in front when asked for."""

    def __init__(self, backoff_dir: float = 0.0, row: str | None = None):
        self.phase = "brake"
        self.backoff_dir = backoff_dir     # +1 drive forward, -1 drive back, 0 none
        self.row = row                     # the cliff row that triggered
        self.moved = 0.0


# ================================================================ the MCU

class VirtualMCU:
    def __init__(self, body: str = "glide", *, dev_jumper: bool = False, host_build: bool = True,
                 boot_ms: int = 0, world: World | None = None, limits: dict | None = None,
                 self_test_ok: bool = True, battery_time_scale: float = 1.0,
                 thermal_time_scale: float = 1.0, motor_settle_ms: int = 20):
        self.L = limits or load_limits()
        self.M = self.L["motion"]
        self.J = self.L["joints"]
        self.spec = load_spec()
        self.tick_ms = self.L["link"]["loop_period_ms"]
        self.dt = self.tick_ms / 1000.0
        self.body_name = body
        self.body_type = {"glide": BODY["GLIDE"], "wade": BODY["WADE"], "none": BODY["NONE"],
                          "unknown": BODY["UNKNOWN"]}[body]
        self.identity_status = {"glide": IDS["OK"], "wade": IDS["OK"], "none": IDS["NOT_PRESENT"],
                                "unknown": IDS["BAD_CHECKSUM"]}[body]
        self.glide = self.body_type == BODY["GLIDE"]
        self.dev_jumper, self.host_build = dev_jumper, host_build
        self.boot_ms, self.self_test_ok = boot_ms, self_test_ok
        self.motor_settle_ms = motor_settle_ms
        self.thermal_time_scale = thermal_time_scale
        self.world = world or World()
        self.half_track = self.L["bodies"]["glide"]["track_um"] / 2000.0
        pos = {s["name"]: s["position_mm"] for s in self.spec["sensors"]}
        self.axle_x = pos["wheel_encoders"][0]
        self.cliff_xy = [(pos[n][0] - self.axle_x, pos[n][1]) for n in
                         ("cliff_bow_left", "cliff_bow_right", "cliff_stern_left", "cliff_stern_right")]
        self.depth_x = pos["depth_8x8"][0] - self.axle_x
        self.bumper_x = pos["bumper_left"][0] - self.axle_x
        self.dock_x = self.spec["dock"]["dock_point_on_robot_mm"][0] - self.axle_x
        self.dock_tol = self.spec["dock"]["contacts"]["position_tolerance_mm"]
        self.sim = SimInputs()
        self.inject = Inject()
        self.battery = BatteryModel(self.spec, self.sim, battery_time_scale)
        self.limits_crc32 = codec.limits_crc32(self.L, self.body_type)
        self.reader = codec.FrameReader(codec.BRAIN_TO_SPINE)
        self.out = bytearray()
        self.event_log: list[dict] = []        # every event, sent or not, for tests
        self.rx_errors = 0
        self.odom_x = self.odom_y = self.heading = 0.0
        self.t = 0
        self.proto_major, self.proto_minor = codec.PROTO_MAJOR, codec.PROTO_MINOR
        self.reset("HOST_BUILD" if host_build else "POWER_ON")

    # ------------------------------------------------------------ reset

    def reset(self, reason: str = "SOFTWARE"):
        """T0: a reset. Everything off, state BOOT. Odometry is kept only across HELLO, not reset."""
        hips = self.L["poses"]["hips"]
        self.reset_reason = ENUMS["reset_reason"][reason]
        self.t0_ticks = self.t
        self.boot_done = False
        self.state = ST["BOOT"]
        self.link_up = False
        self.hb_ms = 0
        self.faults = self.fault_joints = self.limp = 0
        self.last_fault, self.last_reflex = 255, 0
        self.thermal_step = self.battery_step = 0
        self.inh_cliff = {"bow": False, "stern": False}
        self.inh_bumper = self.inh_tilt = self.inh_back = self.inh_hatch = False
        self.inh_held = self.inh_batt = False
        self.motor_enable = False
        self.motor_enable_since = 0
        self.rails_on = False
        self.cmd = [float(j["rest_cdeg"]) for j in self.J]
        self.cmd[6] = self.cmd[7] = float(hips["sit_cdeg"])
        self.meas = list(self.cmd)
        self.vl = self.vr = 0.0
        self.lease_until = [0] * 8
        self.motions: list[Motion] = []
        self.rsit: ReflexSit | None = None
        self.sit_deferred = False
        self.rest_seq: Seg | None = None
        self.rest_deferred = False
        self.wheel_brake = False
        self.motor_off_at = None
        self.tick_reason = 0
        self.tuck_latched = False
        self.taking_hips = False
        self.lights = {"pattern": 0, "colour": 0, "brightness_pct": 0, "param": 0, "until_ms": None}
        self.dup = None
        self.counters = {"STATE": 0, "SENSORS": 0, "EVENT": 0, "LOG": 0}
        self.link_up_tick = 0
        self.last_hw_ms = 0
        self.temp_rise = [0.0] * 8
        self.joint_moved = [False] * 8
        self.cliff_read = [0, 0, 0, 0]
        self.depth_eff = self.sim.depth_floor_mm
        self.dock_power = False
        self.pitch_cdeg = self.roll_cdeg = 0
        self.v_body = self.w_body = 0.0
        self.at_wall = False
        self._pending_ends: dict = {}
        self._p = {k: Persist() for k in ("alive", "tilt", "tilt_clear", "accel", "held_clear", "batt_low",
                                          "batt_crit", "imu", "cliff_sens", "servo_bus", "wheel_bus")}
        self._p_cliff = [Persist() for _ in range(4)]
        self._p_stall = [Persist() for _ in range(8)]
        self.posture = PO["SIT"]
        if self.boot_ms <= 0:                    # boot_ms 0: the self-test is over at once
            self._finish_boot()

    # ------------------------------------------------------- small helpers

    @property
    def now(self) -> int:
        """Milliseconds since the last reset."""
        return (self.t - self.t0_ticks) * self.tick_ms

    def ceil_tick(self, ms: float) -> int:
        return int(math.ceil(ms / self.tick_ms - 1e-9)) * self.tick_ms

    def slow_factor(self) -> float:
        return self.M["thermal_slow_pct"] / 100.0 if self.thermal_step >= TH["SLOW"] else 1.0

    def joint_cap_dps(self, j: int) -> float:
        return self.J[j]["speed_cap_dps"] * self.slow_factor()

    def yaw_cap_dps(self) -> float:
        return self.M["yaw_rate_dps"] * self.slow_factor()

    def floor_confirmed(self) -> bool:
        return self.depth_eff != 65535 and self.depth_eff >= self.M["floor_confirm_mm"]

    def speed_cap(self, direction: float) -> float:
        if direction < 0:
            cap = self.M["wheel_speed_rev_mm_s"]
        elif self.floor_confirmed():
            cap = self.M["wheel_speed_fwd_confirmed_mm_s"]
        else:
            cap = self.M["wheel_speed_fwd_mm_s"]
        return cap * self.slow_factor()

    def joint_present(self, j: int) -> bool:
        return j < 6 or self.glide

    def bus_silent(self) -> bool:
        return bool(self.sim.bits & (SIMB["SERVO_BUS_SILENT"] | SIMB["WHEEL_BUS_SILENT"]))

    def drive_joint(self, j: int, desired: float):
        """Move joint j toward `desired`, inside the soft range and under the speed cap in force."""
        if (self.limp >> j) & 1 or not self.rails_on or (j >= 6 and not self.motor_enable):
            return
        desired = _clamp(desired, self.J[j]["min_cdeg"], self.J[j]["max_cdeg"])
        step = self.joint_cap_dps(j) * 100.0 * self.dt
        new = _clamp(desired, self.cmd[j] - step, self.cmd[j] + step)
        if new != self.cmd[j]:
            self.joint_moved[j] = True
        self.cmd[j] = new

    def drive_hips(self, target: float, rate_cdps: float) -> bool:
        """Both hips together at a pose rate; True on arrival."""
        step = rate_cdps * self.dt
        for j in (6, 7):
            if (self.limp >> j) & 1:
                continue
            new = _clamp(target, self.cmd[j] - step, self.cmd[j] + step)
            new = _clamp(new, self.J[j]["min_cdeg"], self.J[j]["max_cdeg"])
            if new != self.cmd[j]:
                self.joint_moved[j] = True
            self.cmd[j] = new
        return all(abs(self.cmd[j] - target) < 0.5 or (self.limp >> j) & 1 for j in (6, 7))

    def rim_toward(self, vl_t: float, vr_t: float, rate: float):
        step = rate * self.dt
        self.vl = _clamp(vl_t, self.vl - step, self.vl + step)
        self.vr = _clamp(vr_t, self.vr - step, self.vr + step)
        if abs(self.vl) < 1e-9:
            self.vl = 0.0
        if abs(self.vr) < 1e-9:
            self.vr = 0.0

    def set_motor_enable(self, on: bool):
        if on and not self.motor_enable:
            self.motor_enable = True
            self.motor_enable_since = self.now
            self.motor_off_at = None
        elif on:
            self.motor_off_at = None
        elif self.motor_enable:
            sit = float(self.L["poses"]["hips"]["sit_cdeg"])
            self.motor_enable = False
            self.motor_off_at = None
            self.cmd[6] = self.cmd[7] = sit      # unpowered hips: the body rests on its tub
            self.vl = self.vr = 0.0
            self.wheel_brake = False

    def hip_mean(self) -> float:
        return (self.cmd[6] + self.cmd[7]) / 2.0

    def hips_down(self) -> bool:
        return not self.motor_enable or abs(self.hip_mean() - self.L["poses"]["hips"]["sit_cdeg"]) \
            <= self.L["reflex"]["hip_pose_tolerance_cdeg"]

    def _interp_pose(self, sit, stand, tall) -> float:
        h = self.L["poses"]["hips"]
        a = self.hip_mean() if self.motor_enable else h["sit_cdeg"]
        pts = [(h["sit_cdeg"], sit), (h["stand_cdeg"], stand), (h["tall_cdeg"], tall)]
        if a <= pts[0][0]:
            return pts[0][1]
        if a >= pts[2][0]:
            return pts[2][1]
        lo, hi = (pts[0], pts[1]) if a <= pts[1][0] else (pts[1], pts[2])
        return lo[1] + (hi[1] - lo[1]) * (a - lo[0]) / (hi[0] - lo[0])

    def cliff_trigger_dmm(self, sensor: int) -> float:
        t = self.M["cliff_trigger_dmm"]
        return self._interp_pose(*(t[0:3] if sensor < 2 else t[3:6]))

    def pitch_ref_cdeg(self) -> float:
        p = self.L["poses"]["body_pitch_cdeg"]
        return self._interp_pose(p["sit"], p["stand"], p["tall"])

    def posture_now(self, ignore=None) -> int:
        if not self.glide:
            return PO["TUCK"] if self.tuck_latched else PO["SIT"]
        if self.rsit is not None or any(mo.posture_seq and mo is not ignore for mo in self.motions):
            return PO["TRANSITION"]
        h = self.L["poses"]["hips"]
        tol = self.L["reflex"]["hip_pose_tolerance_cdeg"]
        seated = not self.motor_enable or abs(self.hip_mean() - h["sit_cdeg"]) <= tol
        if seated:
            return PO["TUCK"] if self.tuck_latched else PO["SIT"]
        if abs(self.hip_mean() - h["stand_cdeg"]) <= tol:
            return PO["STAND"]
        if abs(self.hip_mean() - h["tall_cdeg"]) <= tol:
            return PO["TALL"]
        return PO["UNKNOWN"]

    @property
    def seated(self) -> bool:
        return self.posture in (PO["SIT"], PO["TUCK"])

    @property
    def inhibit(self) -> int:
        v = 0
        if not self.link_up:
            v |= INH["NO_LINK"]
        if self.identity_status != IDS["OK"]:
            v |= INH["BODY_UNKNOWN"]
        if self.inh_batt:
            v |= INH["BATTERY_LOW"]
        if self.dock_power:
            v |= INH["ON_PAD"]
        if self.inh_cliff["bow"]:
            v |= INH["CLIFF_BOW"]
        if self.inh_cliff["stern"]:
            v |= INH["CLIFF_STERN"]
        if self.inh_bumper:
            v |= INH["BUMPER"]
        if self.inh_tilt:
            v |= INH["TILT"]
        if self.inh_back:
            v |= INH["BACK_TOUCH"]
        if self.inh_hatch:
            v |= INH["HATCH_OPEN"]
        if self.thermal_step >= TH["SLOW"]:
            v |= INH["THERMAL_SLOW"]
        if self.thermal_step >= TH["SIT"]:
            v |= INH["THERMAL_SIT"]
        if self.inh_held:
            v |= INH["HELD"]
        if self.faults & ~FLT["STOP_BUTTON"]:
            v |= INH["FAULT"]
        if self.faults & FLT["STOP_BUTTON"]:
            v |= INH["ESTOP"]
        if not self.boot_done:
            v |= INH["BOOTING"]
        return v

    @property
    def io(self) -> int:
        b = self.sim.bits
        v = b & 0xFF                                   # sim bits 0..7 are the io bits 0..7
        v = (v & ~IO["DOCK_POWER"]) | (IO["DOCK_POWER"] if self.dock_power else 0)
        if self.at_wall:
            v |= IO["BUMPER_LEFT"] | IO["BUMPER_RIGHT"]
        if self.dock_power and self.battery.pct < 100.0:
            v |= IO["CHARGING"]
        if self.floor_confirmed():
            v |= IO["FLOOR_CONFIRMED"]
        if not self.alive_low():
            v |= IO["BRAIN_ALIVE_LINE"]
        if self.motor_enable:
            v |= IO["MOTOR_ENABLE"]
        if self.rails_on:
            v |= IO["NECK_RAIL_ON"] | IO["SMALL_SERVO_RAIL_ON"]
        if self.body_type != BODY["NONE"] and not b & SIMB["BODY_REMOVED"]:
            v |= IO["BODY_PRESENT"]
        if self.dev_jumper:
            v |= IO["DEV_JUMPER"]
        return v

    def alive_low(self) -> bool:
        return bool(self.sim.bits & SIMB["BRAIN_ALIVE_LOW"])

    @property
    def reflex_mask(self) -> int:
        v = HW if self.rsit is not None else 0
        if self.rest_seq is not None:
            v |= CORE
        return v

    @property
    def active_mask(self) -> int:
        v = self.reflex_mask
        for mo in self.motions:
            v |= mo.mask
        return v

    @property
    def lease_mask(self) -> int:
        return sum(1 << r for r in range(8) if self.lease_until[r] > self.now)

    def temps(self) -> list[float]:
        return [self.inject.servo_temp.get(j, self.sim.servo_temp_C + self.temp_rise[j]) for j in range(8)]

    def hottest(self) -> tuple[int, float]:
        t = self.temps()
        js = [j for j in range(8) if self.joint_present(j)]
        j = max(js, key=lambda k: t[k])
        return j, t[j]

    # -------------------------------------------------------------- output

    def _send(self, name: str, fields: dict):
        if self.inject.mute:
            return
        self.out += codec.encode(name, fields, strict=False)

    def take_output(self) -> bytes:
        data = bytes(self.out)
        self.out.clear()
        return data

    def _unsolicited(self, name: str, fields: dict):
        fields["seq"] = self.counters[name] & 0xFF
        self.counters[name] += 1
        self._send(name, fields)

    def _event(self, event: str, reason: int, mask: int = 0, cmd_id: int = 0, cmd_seq: int = 0,
               a: int = 0, b: int = 0):
        f = {"t_ms": self.now & 0xFFFFFFFF, "event": EV[event], "reason": reason, "mask": mask & 0xFF,
             "cmd_id": cmd_id, "cmd_seq": cmd_seq, "a": _i16(a), "b": _i16(b)}
        self.event_log.append(dict(f, name=event))
        if self.link_up:
            self._unsolicited("EVENT", f)

    def log(self, level: str, text: str):
        if self.link_up:
            self._unsolicited("LOG", {"level": ENUMS["log_level"][level], "text": text[:100]})

    # -------------------------------------------------- ending of motions

    def end(self, motion: Motion, mask: int, reason: int):
        """Resources of a motion end. Events are grouped per command and reason until flushed."""
        mask &= motion.mask
        if not mask:
            return
        if motion.composite:
            mask = motion.mask
        a, b = motion.result(self)
        motion.mask &= ~mask
        key = (id(motion), reason)
        if key in self._pending_ends:
            self._pending_ends[key][1] |= mask
        else:
            self._pending_ends[key] = [motion, mask, a, b]
        if not motion.mask and motion in self.motions:
            self.motions.remove(motion)
        motion.on_end(self, mask, reason)
        if reason not in (RE["DONE"], RE["SUPERSEDED"]):
            self.tick_reason = reason            # 10.3: STATE_CHANGE names the reason of its cause

    def flush_ends(self):
        pending, self._pending_ends = self._pending_ends, {}
        for (_, reason), (motion, mask, a, b) in pending.items():
            self._event("MOTION_END", reason, mask, motion.cmd_id, motion.seq, a, b)

    def abort(self, mask: int, reason: int, keep_flag: int = 0) -> int:
        """End the running motions on `mask` and revoke those leases. Returns the resources stopped."""
        stopped = kept = 0
        self.tick_reason = reason
        for mo in list(self.motions):
            if not mo.mask & mask:
                continue
            if keep_flag and mo.flags & keep_flag:
                kept |= mo.mask
                continue
            stopped |= mo.mask if mo.composite else mo.mask & mask
            self.end(mo, mo.mask & mask, reason)
        self.flush_ends()
        for r in range(8):
            if (mask >> r) & 1 and not (kept >> r) & 1:
                self.lease_until[r] = 0
        return stopped

    def request_sit(self, backoff_dir: float = 0.0, row: str | None = None):
        """Ask for a reflex sit. A sit asked for twice runs once; while HELD it is remembered."""
        if not self.glide or not self.motor_enable:
            return
        if self.rsit is not None:
            return
        if self.inh_held:
            self.sit_deferred = True
            return
        self.wheel_brake = True
        self.rsit = ReflexSit(backoff_dir, row)

    def _reflex(self, reason: str, mask: int, a: int = 0, b: int = 0):
        self.last_reflex = RE[reason]
        self.tick_reason = RE[reason]
        self._event("REFLEX", RE[reason], mask, a=a, b=b)

    def raise_fault(self, bit: int, joint: int = -1):
        if self.faults & bit:
            return
        self.faults |= bit
        number = bit.bit_length() - 1
        self.last_fault = number
        reason = RE["ESTOP"] if bit == FLT["STOP_BUTTON"] else RE["FAULT"]
        stopped = self.abort(0xFF, reason)
        if joint >= 0:
            self.limp |= 1 << joint
            self.fault_joints |= 1 << joint
            self.cmd[joint] = self.meas[joint]
        if bit & (FLT["STOP_BUTTON"] | FLT["BATTERY_CRITICAL"]):
            self.rsit = self.rest_seq = None
            self.sit_deferred = self.rest_deferred = False
            self.set_motor_enable(False)
            self.rails_on = False
        elif bit == FLT["BODY_CHANGED"]:
            self.rsit = None
            self.sit_deferred = False
            self.set_motor_enable(False)
        self._event("FAULT_RAISED", reason, stopped, a=number, b=joint)
        if not bit & NO_SIT_FAULTS:
            self.request_sit()

    # ------------------------------------------------------------- link

    def _link_lost(self, reason: str):
        """R17."""
        if not self.link_up:
            return
        self.abort(0xFF, RE["LINK_LOST"])
        age = self.now - self.hb_ms
        self._event("LINK_LOST", RE[reason], 0xFF, a=min(age, 32767))
        self.link_up = False
        self.dup = None
        self.lights = {"pattern": 0, "colour": 0, "brightness_pct": 0, "param": 0, "until_ms": None}
        self.wheel_brake = True
        self._start_rest()
        self.request_sit()

    def _start_rest(self):
        if not self.rails_on:
            return
        if self.inh_held:
            self.rest_deferred = True
            return
        self.rest_seq = Seg(self, {j: float(self.L["poses"]["neck_rest_cdeg"][j]) for j in range(6)})
        self.tuck_latched = False

    def connection_closed(self):
        """Host build: the TCP client went away (a link loss at once)."""
        self._link_lost("LINK_LOST")
        self.reader = codec.FrameReader(codec.BRAIN_TO_SPINE)
        if self.boot_done:
            self.posture = self.posture_now()
            self._update_state()

    # ------------------------------------------------------------ frames

    def feed(self, data: bytes):
        """Bytes from the brain."""
        for item in self.reader.feed(data):
            if isinstance(item, ProtocolError):
                self._frame_error(item)
            else:
                self._on_frame(*item)

    def _ack(self, cmd_id: int, seq: int, result: int, detail: int = 0) -> tuple[str, dict]:
        return "ACK", {"seq": seq, "cmd_id": cmd_id, "result": result, "detail": detail & 0xFFFF}

    def _frame_error(self, e: ProtocolError):
        if e.code in codec.COUNTED_ERRORS:
            self.rx_errors = min(65535, self.rx_errors + 1)
        elif e.code == "BAD_LENGTH":
            self._send(*self._ack(e.msg_id, e.seq, RES["ERR_BAD_LENGTH"], e.payload_len or 0))
        elif e.code in ("UNKNOWN_ID", "WRONG_DIRECTION"):
            self._send(*self._ack(e.msg_id, e.seq, RES["ERR_UNKNOWN_ID"], 0))

    def _on_frame(self, name: str, f: dict):
        msg = MESSAGES_BY_NAME[name]
        seq = f.pop("seq")
        if name == "HEARTBEAT":
            if self.link_up:
                self.hb_ms = self.now
            return
        if self.inject.drop_commands > 0:
            self.inject.drop_commands -= 1
            return
        dupable = msg["retry"] and name not in NOT_DUPLICATED
        if dupable and self.dup and self.dup[0] == (name, seq, f) and \
                self.now - self.dup[2] <= self.L["link"]["dup_window_ms"]:
            self._respond(self.dup[1])
            return
        # the response goes out before the events the command caused (HELLO: after, because the
        # events of a restart belong to the old link)
        held, self.out = self.out, bytearray()
        response = self._execute(name, msg, seq, f)
        events, self.out = self.out, held
        if name == "HELLO":
            self.out += events
            events = b""
        if dupable:
            self.dup = ((name, seq, dict(f)), response, self.now)
        self._respond(response)
        self.out += events
        if self.boot_done:                       # the state follows its inputs at once
            self.posture = self.posture_now()
            self._update_state()

    def _respond(self, response):
        if self.inject.drop_responses > 0:
            self.inject.drop_responses -= 1
            return
        self._send(*response)

    def _execute(self, name: str, msg: dict, seq: int, f: dict) -> tuple[str, dict]:
        cid = msg["id"]
        if not self.boot_done and name != "GET_STATUS":                     # C1
            return self._ack(cid, seq, RES["ERR_STATE"], 0)
        if msg["needs_link"] and not self.link_up:                          # C2
            return self._ack(cid, seq, RES["ERR_NO_LINK"], 0)
        problems = codec.validate(name, f)                                  # C3
        if problems:
            return self._ack(cid, seq, RES["ERR_RANGE"], problems[0][0])
        out = getattr(self, "_cmd_" + name.lower())(cid, seq, f)
        if isinstance(out, tuple) and isinstance(out[0], str):
            return out
        result, detail = out if isinstance(out, tuple) else (out, 0)
        return self._ack(cid, seq, result, detail)

    # ---- queries

    def _cmd_hello(self, cid, seq, f):
        if self.link_up:
            self._link_lost("LINK_LOST")            # a restart: everything a lost link does, first
        result = RES["OK"]
        if f["proto_major"] != self.proto_major:
            result = RES["ERR_VERSION"]
        elif self.alive_low():
            result = RES["ERR_NO_LINK"]
        if result == RES["OK"]:
            self.link_up = True
            self.dup = None
            self.counters = dict.fromkeys(self.counters, 0)
            self.hb_ms = self.now
            self.link_up_tick = self.t
        flags = 0
        if self.host_build:
            flags |= BUILD["DEV_BUILD"] | BUILD["HOST_BUILD"]
        if self.dev_jumper:
            flags |= BUILD["DEV_JUMPER"]
        ok = self.identity_status == IDS["OK"]
        return "HELLO_ACK", {
            "seq": seq, "result": result, "proto_major": self.proto_major, "proto_minor": self.proto_minor,
            "fw_major": FW_VERSION[0], "fw_minor": FW_VERSION[1], "fw_patch": FW_VERSION[2],
            "build_flags": flags, "body_type": self.body_type, "identity_status": self.identity_status,
            "body_hw_rev": 1 if ok else 0, "body_serial": [0x52, 0x49, 0x53, 0x48, 0, 0, 0, 1] if ok else [0] * 8,
            "limits_crc32": self.limits_crc32, "uptime_ms": self.now & 0xFFFFFFFF,
            "reset_reason": self.reset_reason}

    def status_fields(self) -> dict:
        j, temp = self.hottest()
        intent = [0] * 8
        for mo in self.motions:
            if mo.intent_until is not None:
                left = int(_clamp(mo.intent_until - self.now, 0, 250))
                for r in range(8):
                    if (mo.mask >> r) & 1:
                        intent[r] = left
        booting = not self.boot_done
        return {
            "state": self.state, "posture": self.posture, "inhibit": self.inhibit, "faults": self.faults,
            "fault_joints": self.fault_joints,
            "body_type": 0 if booting else self.body_type,
            "identity_status": IDS["NOT_PRESENT"] if booting else self.identity_status,
            "battery_mV": self.battery.mV, "battery_pct": int(round(self.battery.pct)), "io": self.io,
            "thermal_step": self.thermal_step, "max_servo_temp_C": int(_clamp(round(temp), -127, 127)),
            "last_fault": self.last_fault, "last_reflex": self.last_reflex, "uptime_s": self.now // 1000,
            "rx_errors": self.rx_errors,
            "lease_ms_left": [int(_clamp(self.lease_until[r] - self.now, 0, 2000)) for r in range(8)],
            "intent_ms_left": intent}

    def _cmd_get_status(self, cid, seq, f):
        return "STATUS", dict(self.status_fields(), seq=seq)

    def _cmd_get_joint_limits(self, cid, seq, f):
        return "JOINT_LIMITS", dict(codec.joint_limits_fields(self.L, f["joint"], self.body_type), seq=seq)

    def _cmd_get_motion_limits(self, cid, seq, f):
        return "MOTION_LIMITS", dict(codec.motion_limits_fields(self.L), seq=seq)

    def _cmd_sim_input(self, cid, seq, f):
        if not self.host_build:                                             # C4
            return RES["ERR_DEV_ONLY"]
        self.set_inputs(f)
        return RES["OK"]

    def set_inputs(self, f: dict | None = None, **kw):
        """What SIM_INPUT does. With keyword arguments only the named inputs change;
        bits may be given by name: set_inputs(bits=["STOP_BUTTON"])."""
        if f is None:
            f = self.sim.as_fields()
            for k, v in kw.items():
                if k == "bits":
                    v = v if isinstance(v, int) else sum(SIMB[n] for n in v)
                    k = "inputs"
                f[k] = v
        self.sim.bits = f["inputs"]
        self.sim.cliff_mm = list(f["cliff_mm"])
        self.sim.depth_floor_mm = f["depth_floor_mm"]
        if (f["battery_mV"], f["battery_pct"]) != (self.sim.battery_mV, self.sim.battery_pct):
            self.battery.set(f["battery_mV"], f["battery_pct"])
        self.sim.battery_mV, self.sim.battery_pct = f["battery_mV"], f["battery_pct"]
        self.sim.servo_temp_C = f["servo_temp_C"]
        self.sim.pitch_err_cdeg, self.sim.roll_err_cdeg = f["pitch_err_cdeg"], f["roll_err_cdeg"]
        if self.boot_done:
            self._read_sensors()             # readings follow at once; reflexes act at the next tick

    # ---- link-level commands

    def _cmd_stop(self, cid, seq, f):
        self.abort(0xFF, RE["STOPPED"])
        self.wheel_brake = True
        self.request_sit()
        return RES["OK"]

    def _cmd_lease(self, cid, seq, f):
        if self.state not in (ST["READY"], ST["MOVING"], ST["DOCKED"]):     # C7
            return RES["ERR_STATE"], self.state
        for r in range(8):
            if (f["mask"] >> r) & 1:
                self.lease_until[r] = self.now + f["lease_ms"]
        return RES["OK"]

    def _cmd_renew(self, cid, seq, f):
        for mo in self.motions:
            if mo.mask & f["mask"] and mo.intent_until is not None:
                mo.intent_until = self.now + f["ttl_ms"]
        return RES["OK"]

    def _cmd_halt(self, cid, seq, f):
        self.abort(f["mask"], RE["HALTED"])
        return RES["OK"]

    def _cmd_lights(self, cid, seq, f):
        self.lights = {k: f[k] for k in ("pattern", "colour", "brightness_pct", "param")}
        self.lights["until_ms"] = self.now + f["duration_ms"] if f["duration_ms"] else None
        return RES["OK"]

    def _fault_clearable(self, bit: int) -> bool:
        b = self.sim.bits
        if bit == FLT["STOP_BUTTON"]:
            return not b & SIMB["STOP_BUTTON"]
        if bit == FLT["SERVO_OVERTEMP"]:
            lim = self.J[0]["temp_slow_C"] - self.L["reflex"]["thermal_hysteresis_C"]
            t = self.temps()
            return all(t[j] < lim for j in range(8) if (self.fault_joints >> j) & 1)
        if bit == FLT["SERVO_STALL"]:
            return True
        if bit == FLT["SERVO_BUS"]:
            return not b & SIMB["SERVO_BUS_SILENT"]
        if bit == FLT["WHEEL_BUS"]:
            return not self.motor_enable or not b & SIMB["WHEEL_BUS_SILENT"]
        if bit == FLT["IMU"]:
            return not self.inject.imu_silent
        if bit == FLT["CLIFF_SENSOR"]:
            return not self.inject.cliff_sensor_silent
        if bit == FLT["BATTERY_CRITICAL"]:
            return self.battery.mV > self.M["battery_sit_mV"] or self.dock_power
        return False

    def _cmd_fault_clear(self, cid, seq, f):
        cleared = 0
        for name, bit in FLT.items():
            if f["faults"] & bit and self.faults & bit and not bit & NEVER_CLEAR and self._fault_clearable(bit):
                cleared |= bit
        self.faults &= ~cleared
        if cleared & (FLT["SERVO_STALL"] | FLT["SERVO_OVERTEMP"]) and \
                not self.faults & (FLT["SERVO_STALL"] | FLT["SERVO_OVERTEMP"]):
            self.limp = self.fault_joints = 0
            self.cmd = list(self.meas)
        if cleared & (FLT["STOP_BUTTON"] | FLT["BATTERY_CRITICAL"]) and \
                not self.faults & (FLT["STOP_BUTTON"] | FLT["BATTERY_CRITICAL"]):
            self.rails_on = True                 # core rails on, joints hold where they are, posture SIT
        if cleared:
            self._event("FAULT_CLEARED", RE["NONE"], 0, a=cleared)
        left = f["faults"] & self.faults
        return (RES["ERR_FAULT_ACTIVE"], left) if left else RES["OK"]

    # ---- motion commands: checks C5 to C12, then start

    def _motion_checks(self, uses: int, leases: int, blocking: int, glide: bool = False,
                       posture_ok=None, flags: int = 0):
        if glide and not self.glide:                                         # C5
            return RES["ERR_UNSUPPORTED_BODY"], self.body_type
        if self.faults:                                                      # C6
            return RES["ERR_FAULT_ACTIVE"], self.faults
        inh = self.inhibit
        if flags & MFLAG["DOCK_APPROACH"]:
            blocking &= ~INH["BATTERY_LOW"]
        if flags & MFLAG["LEAVE_DOCK"]:
            blocking &= ~INH["ON_PAD"]
        if inh & blocking:                                                   # C8
            return RES["ERR_INHIBIT"], inh & blocking
        if posture_ok is not None and self.posture not in posture_ok:        # C9
            return RES["ERR_POSTURE"], self.posture
        missing = leases & ~self.lease_mask
        if missing:                                                          # C10
            return RES["ERR_NO_LEASE"], missing
        busy = uses & self.reflex_mask
        if busy:                                                             # C11
            return RES["ERR_BUSY"], busy
        return None

    STANDING_BLOCKS = (INH["HELD"] | INH["TILT"] | INH["BACK_TOUCH"] | INH["HATCH_OPEN"] | INH["THERMAL_SIT"]
                       | INH["BATTERY_LOW"] | INH["ON_PAD"])

    def _start(self, motion: Motion, uses: int):
        self.taking_hips = bool(uses & HIPS)
        for mo in list(self.motions):
            if mo.mask & uses:
                self.end(mo, mo.mask & uses, RE["SUPERSEDED"])
        self.flush_ends()
        self.taking_hips = False
        if uses & TUCK_BREAKERS:
            self.tuck_latched = False
        self.motions.append(motion)

    def _cmd_joint_move(self, cid, seq, f):
        mask = f["mask"]
        refuse = self._motion_checks(mask, mask, INH["HELD"])
        if refuse:
            return refuse
        targets = {j: float(f["target_cdeg"][j]) for j in range(6) if (mask >> j) & 1}
        motion = JointMotion(self, cid, seq, mask, f["ttl_ms"], targets, f["duration_ms"],
                             bool(f["flags"] & 1))
        detail = sum(1 << j for j in motion.seg.clamped)
        if f["duration_ms"] and motion.seg.need_ms > f["duration_ms"]:
            detail |= 1 << BITFIELDS["clamp_detail_joints"]["DURATION"]
        self._start(motion, mask)
        return (RES["OK_CLAMPED"], detail) if detail else RES["OK"]

    def _cmd_dev_hip_move(self, cid, seq, f):
        if not (self.host_build and self.dev_jumper):                        # C4
            return RES["ERR_DEV_ONLY"]
        refuse = self._motion_checks(HW, HW, self.STANDING_BLOCKS, glide=True)
        if refuse:
            return refuse
        self.set_motor_enable(True)
        motion = DevHipMotion(self, cid, seq, f["ttl_ms"], float(f["left_cdeg"]), float(f["right_cdeg"]),
                              f["duration_ms"])
        detail = (1 if 6 in motion.seg.clamped else 0) | (2 if 7 in motion.seg.clamped else 0)
        if f["duration_ms"] and motion.seg.need_ms > f["duration_ms"]:
            detail |= 1 << BITFIELDS["clamp_detail_hips"]["DURATION"]
        self._start(motion, HW)
        return (RES["OK_CLAMPED"], detail) if detail else RES["OK"]

    def _cmd_posture(self, cid, seq, f):
        pose = f["pose"]
        if pose in (POSE["STAND"], POSE["TALL"]):
            uses, leases, blocking, glide = HW, HW, self.STANDING_BLOCKS, True
        elif pose == POSE["SIT"]:
            uses, leases, blocking, glide = HW, 0, INH["HELD"], False
        else:
            uses = (HW | NECK_HEAD) if self.glide else NECK_HEAD
            leases, blocking, glide = NECK_HEAD, INH["HELD"], False
        refuse = self._motion_checks(uses, leases, blocking, glide=glide, flags=f["flags"])
        if refuse:
            return refuse
        self._start(PostureMotion(self, cid, seq, uses, f["ttl_ms"], pose, f["flags"]), uses)
        return RES["OK"]

    def _wheel_checks(self, forward: bool, reverse_or_turn: bool, flags: int):
        blocking = self.STANDING_BLOCKS
        if forward:
            blocking |= INH["CLIFF_BOW"] | INH["BUMPER"]
        if reverse_or_turn:
            blocking |= INH["CLIFF_STERN"]
        return self._motion_checks(WHEELS, WHEELS, blocking, glide=True,
                                   posture_ok=(PO["STAND"], PO["TALL"]), flags=flags)

    def _cmd_wheel_move(self, cid, seq, f):
        d, turn = f["distance_mm"], f["turn_cdeg"]
        refuse = self._wheel_checks(d > 0, d < 0 or turn != 0, f["flags"])
        if refuse:
            return refuse
        detail = 0
        if d != 0 and f["speed_mm_s"] > self.speed_cap(1.0 if d > 0 else -1.0):
            detail |= 1
        if turn != 0 and f["yaw_rate_dps"] > self.yaw_cap_dps():
            detail |= 2
        self._start(WheelMove(self, cid, seq, f["ttl_ms"], f["flags"], d, turn / 100.0, f["speed_mm_s"],
                              f["yaw_rate_dps"]), WHEELS)
        return (RES["OK_CLAMPED"], detail) if detail else RES["OK"]

    def _cmd_wheel_velocity(self, cid, seq, f):
        v, w = f["v_mm_s"], f["yaw_rate_cdps"] / 100.0
        refuse = self._wheel_checks(v > 0, v < 0 or w != 0, f["flags"])
        if refuse:
            return refuse
        detail = 0
        if (v > 0 and v > self.speed_cap(1.0)) or (v < 0 and -v > self.speed_cap(-1.0)):
            detail |= 1
        if abs(w) > self.yaw_cap_dps():
            detail |= 2
        run = next((mo for mo in self.motions if isinstance(mo, WheelVelocity)), None)
        if run is None:
            self._start(WheelVelocity(self, cid, seq, f["ttl_ms"], f["flags"], v, w), WHEELS)
        else:
            run.v, run.w, run.flags = float(v), w, f["flags"]
            run.intent_until = self.now + f["ttl_ms"]
        return (RES["OK_CLAMPED"], detail) if detail else RES["OK"]

    def _cmd_knock(self, cid, seq, f):
        refuse = self._motion_checks(NECK_HEAD, NECK_HEAD, INH["HELD"], posture_ok=(PO["SIT"],))
        if refuse:
            return refuse
        if self.depth_eff == 65535 or self.depth_eff < self.L["reflex"]["knock_surface_min_mm"]:   # C12
            return RES["ERR_NO_SURFACE"], self.depth_eff
        self._start(KnockMotion(self, cid, seq, f["ttl_ms"], f["taps"]), NECK_HEAD)
        return RES["OK"]

    # ---------------------------------------------------------------- tick

    def tick(self):
        """One control period."""
        self.t += 1
        now = self.now
        self.tick_reason = RE["NONE"]
        if not self.boot_done:
            if now < self.boot_ms:
                return
            self._finish_boot()
        self._read_sensors()
        self._reflexes()
        self._advance()
        self._integrate()
        self._read_attitude()
        self.posture = self.posture_now()
        self._update_state()
        self._telemetry()

    def _finish_boot(self):
        self.boot_done = True
        self.rails_on = True                     # T4 from BOOT: core rails on, joints hold
        self.hb_ms = self.last_hw_ms = self.now
        if not self.self_test_ok:
            self.raise_fault(FLT["SELF_TEST"])
        self._read_sensors()
        self.posture = self.posture_now()
        self._update_state()

    def run(self, ms: int):
        """Advance by ms of controller time (a whole number of ticks)."""
        for _ in range(int(round(ms / self.tick_ms))):
            self.tick()

    # ---- sensors

    def _sensor_world(self, sx: float, sy: float) -> tuple[float, float]:
        c, s = math.cos(math.radians(self.heading)), math.sin(math.radians(self.heading))
        return self.odom_x + sx * c - sy * s, self.odom_y + sx * s + sy * c

    def _read_sensors(self):
        w = self.world
        for i, (sx, sy) in enumerate(self.cliff_xy):
            ov = self.sim.cliff_mm[i]
            if ov:
                self.cliff_read[i] = ov
                continue
            flat = (self.cliff_trigger_dmm(i) - self.M["cliff_drop_mm"] * 10) / 10.0
            if not w.on_surface(*self._sensor_world(sx, sy)):
                flat += w.drop_mm
            self.cliff_read[i] = int(_clamp(round(flat), 1, 254))
        if self.sim.depth_floor_mm == 65535:
            self.depth_eff = 65535
        else:
            ahead = w.floor_ahead(*self._sensor_world(self.depth_x, 0.0), self.heading, 65534.0)
            self.depth_eff = int(min(self.sim.depth_floor_mm, ahead))
        near_pad = False
        if w.pad is not None:
            dx, dy = self._sensor_world(self.dock_x, 0.0)
            near_pad = math.hypot(dx - w.pad[0], dy - w.pad[1]) <= self.dock_tol
        self.dock_power = bool(self.sim.bits & SIMB["DOCK_POWER"]) or (near_pad and self.hips_down())
        self._read_attitude()
        wall = w.wall_x is not None and self._sensor_world(self.bumper_x, 0.0)[0] >= w.wall_x
        self.at_wall = wall

    def _read_attitude(self):
        """Ideal plant: the pitch commanded for the pose plus the injected error."""
        self.pitch_cdeg = int(round(self.pitch_ref_cdeg())) + self.sim.pitch_err_cdeg
        self.roll_cdeg = self.sim.roll_err_cdeg

    # ---- reflexes, in the order of PROTOCOL.md 13.2

    def _reflexes(self):
        now, b, R, Lr = self.now, self.sim.bits, self.L["reflex"], self.L["link"]
        # R21 stop button
        if b & SIMB["STOP_BUTTON"]:
            self.raise_fault(FLT["STOP_BUTTON"])
        # R23, R4, R19 and the other fault rows
        if self.inject.internal_fault:
            self.raise_fault(FLT["INTERNAL"])
        if b & SIMB["BODY_REMOVED"]:
            self.raise_fault(FLT["BODY_CHANGED"])
        silent = R["servo_silent_fault_ms"]
        if self._p["imu"].update(self.inject.imu_silent, now, silent):
            self.raise_fault(FLT["IMU"])
        if self._p["cliff_sens"].update(self.glide and self.inject.cliff_sensor_silent, now, silent):
            self.raise_fault(FLT["CLIFF_SENSOR"])
        if self._p["servo_bus"].update(bool(b & SIMB["SERVO_BUS_SILENT"]) and self.rails_on, now, silent):
            self.raise_fault(FLT["SERVO_BUS"])
        if self._p["wheel_bus"].update(bool(b & SIMB["WHEEL_BUS_SILENT"]) and self.motor_enable
                                       and now - self.motor_enable_since > 500, now, silent):
            self.raise_fault(FLT["WHEEL_BUS"])
        for j in range(8):
            stuck = j in self.inject.blocked_joints and abs(self.cmd[j] - self.meas[j]) > 50.0
            if self._p_stall[j].update(stuck, now, self.J[j]["stall_ms"]):
                self.raise_fault(FLT["SERVO_STALL"], j)
        mV = self.battery.mV
        crit = self._p["batt_crit"].update(mV <= self.M["battery_rails_off_mV"], now, R["battery_persist_ms"])
        if crit:
            self.raise_fault(FLT["BATTERY_CRITICAL"])
        # R14 held
        causes = 0
        if self._p["accel"].update(bool(b & SIMB["LOW_ACCELERATION"]), now, self.M["pickup_persist_ms"]):
            causes |= 1
        if b & SIMB["WHEEL_LOAD_GONE"] and not self.seated:
            causes |= 2
        if b & SIMB["GRIP_LEFT"]:
            causes |= 4
        if b & SIMB["GRIP_RIGHT"]:
            causes |= 8
        any_cause = causes or b & SIMB["LOW_ACCELERATION"]
        if causes and not self.inh_held:
            stopped = self.abort(0xFF, RE["HELD"])
            self.inh_held = True
            self.tuck_latched = False
            self.vl = self.vr = 0.0
            self.wheel_brake = False
            if self.rsit is not None:            # a sit in progress waits until the robot is put down
                self.rsit, self.sit_deferred = None, True
            if self.rest_seq is not None:
                self.rest_seq, self.rest_deferred = None, True
            self._reflex("HELD", stopped, a=causes)
        elif self.inh_held and self._p["held_clear"].update(not any_cause, now, R["held_clear_ms"]):
            self.inh_held = False
            self._p["held_clear"].since = None
            if self.rest_deferred:
                self.rest_deferred = False
                self._start_rest()
            if self.sit_deferred:
                self.sit_deferred = False
                self.request_sit()
        # R17 link loss
        if self.link_up:
            if now - self.hb_ms >= self.M["heartbeat_lost_ms"]:
                self._link_lost("LINK_LOST")
            elif self._p["alive"].update(self.alive_low(), now, Lr["brain_alive_low_ms"]):
                self._link_lost("BRAIN_ALIVE_LINE")
        # R10, R11 cliff
        if self.glide:
            v = (self.vl + self.vr) / 2.0
            for row, idx in (("bow", (0, 1)), ("stern", (2, 3))):
                tripped, sensors, reason, largest = False, 0, "CLIFF", 0
                over_any = False
                for i in idx:
                    r = self.cliff_read[i]
                    none = r == 255
                    over = none or r * 10 > self.cliff_trigger_dmm(i)
                    over_any |= over
                    if self._p_cliff[i].update(over, now, self.M["cliff_persist_ms"]):
                        tripped = True
                        sensors |= 1 << i
                        if none and not largest:
                            reason = "NO_FLOOR"
                        else:
                            reason, largest = "CLIFF", max(largest, r)
                if tripped and not self.inh_cliff[row]:
                    self.inh_cliff[row] = True
                    stopped = 0
                    if not self.seated:
                        toward = (row == "bow" and v > 0) or (row == "stern" and v < 0)
                        stopped = self.abort(HW, RE[reason])
                        other = self.inh_cliff["stern" if row == "bow" else "bow"]
                        back = 0.0 if (not toward or other) else (-1.0 if row == "bow" else 1.0)
                        self.request_sit(back, row)
                    self._reflex(reason, stopped, a=sensors, b=largest)
                elif self.inh_cliff[row] and not over_any:
                    self.inh_cliff[row] = False
        # R12 bumper
        pressed = (b & 3) | (3 if self.at_wall else 0)
        if pressed and not self.inh_bumper:
            self.inh_bumper = True
            stopped = 0
            if (self.vl + self.vr) > 0 or any(isinstance(mo, WheelMotion) and self._wants_forward(mo)
                                               for mo in self.motions):
                stopped = self.abort(WHEELS, RE["BUMPER"])
                self.wheel_brake = True
            self._reflex("BUMPER", stopped, a=pressed)
        elif not pressed:
            self.inh_bumper = False
        # R13 tilt (not evaluated while held)
        if not self.inh_held:
            lim = self.M["tilt_limit_cdeg"]
            perr, rerr = self.sim.pitch_err_cdeg, self.sim.roll_err_cdeg
            off = abs(perr) > lim or abs(rerr) > lim
            if self._p["tilt"].update(off, now, self.M["tilt_persist_ms"]) and not self.inh_tilt:
                self.inh_tilt = True
                stopped = self.abort(HW, RE["TILT"])
                self.request_sit()
                self._reflex("TILT", stopped, a=perr, b=rerr)
            elif self.inh_tilt and self._p["tilt_clear"].update(not off, now, R["tilt_clear_ms"]):
                self.inh_tilt = False
        # R15 back touch, R16 hatch
        for bit, attr, reason in ((SIMB["TOUCH_BACK"], "inh_back", "BACK_TOUCH"),
                                  (SIMB["HATCH_OPEN"], "inh_hatch", "HATCH")):
            on = bool(b & bit)
            if on and not getattr(self, attr):
                setattr(self, attr, True)
                stopped = self.abort(HW, RE[reason])
                self.request_sit()
                self._reflex(reason, stopped)
            elif not on:
                setattr(self, attr, False)
        # R18 battery low
        pct = self.battery.pct
        low = pct <= self.M["battery_dock_only_pct"] or mV <= self.M["battery_sit_mV"]
        if self._p["batt_low"].update(low, now, R["battery_persist_ms"]) and not self.inh_batt:
            self.inh_batt = True
            stopped = self.abort(HW, RE["BATTERY"], keep_flag=MFLAG["DOCK_APPROACH"])
            if not any(mo.flags & MFLAG["DOCK_APPROACH"] and mo.mask & HW for mo in self.motions):
                self.request_sit()
            self._reflex("BATTERY", stopped, a=int(round(pct)), b=mV)
        elif self.inh_batt and ((pct >= R["battery_low_clear_pct"] and mV > self.M["battery_sit_mV"])
                                or self.dock_power):
            self.inh_batt = False
        step = BA["CRITICAL"] if self.faults & FLT["BATTERY_CRITICAL"] else BA["LOW"] if self.inh_batt else BA["NORMAL"]
        if step != self.battery_step:
            self.battery_step = step
            self._event("BATTERY_STEP", RE["BATTERY"], 0, a=step, b=mV)
        # R5 thermal ladder
        j, temp = self.hottest()
        thr = [self.J[j]["temp_slow_C"], self.J[j]["temp_sit_C"], self.J[j]["temp_cut_C"]]
        new = self.thermal_step
        while new < 3 and temp >= thr[new]:
            new += 1
        while new > 0 and temp <= thr[new - 1] - R["thermal_hysteresis_C"]:
            new -= 1
        if new != self.thermal_step:
            old, self.thermal_step = self.thermal_step, new
            if new >= TH["SIT"] > old:
                stopped = self.abort(HW, RE["THERMAL"])
                self.request_sit()
                self._reflex("THERMAL", stopped, a=j, b=int(round(temp)))
            if new == TH["CUT"]:
                self.raise_fault(FLT["SERVO_OVERTEMP"], j)
            self._event("THERMAL_STEP", RE["THERMAL"], HIPS if j >= 6 else 1 << j, a=new, b=int(round(temp)))
        # R22 idle sit
        if self.seated or self.active_mask & HW:
            self.last_hw_ms = now
        elif now - self.last_hw_ms >= self.M["idle_sit_s"] * 1000 and not self.sit_deferred:
            self.last_hw_ms = now
            self.abort(HW, RE["IDLE"])
            self.request_sit()
            self._reflex("IDLE", HW)

    @staticmethod
    def _wants_forward(mo) -> bool:
        if isinstance(mo, WheelMove):
            return mo.distance > 0
        return isinstance(mo, WheelVelocity) and mo.v > 0

    # ---- motions and reflex sequences

    def _advance(self):
        now = self.now
        self.joint_moved = [False] * 8
        # R8 intent, R9 lease
        for mo in list(self.motions):
            if mo.intent_until is not None and now >= mo.intent_until:
                self.end(mo, mo.mask, RE["INTENT_EXPIRED"])
                continue
            expired = sum(1 << r for r in range(8) if (mo.lease_mask >> r) & 1 and (mo.mask >> r) & 1
                          and self.lease_until[r] <= now)
            if expired:
                self.end(mo, expired, RE["LEASE_EXPIRED"])
        self.flush_ends()
        if not self.inh_held:
            for mo in list(self.motions):
                if mo in self.motions:
                    mo.step(self)
            self.flush_ends()
            if self.rest_seq is not None and self.rest_seq.step(self):
                self.rest_seq = None
            self._step_reflex_sit()
        # wheels with nothing driving them: brake to rest, then hold zero
        if not any(isinstance(mo, WheelMotion) for mo in self.motions) and \
                not (self.rsit is not None and self.rsit.phase == "backoff"):
            self.rim_toward(0.0, 0.0, self.M["wheel_brake_mm_s2"])
            if self.vl == 0.0 and self.vr == 0.0:
                self.wheel_brake = False
        if self.motor_off_at is not None and now >= self.motor_off_at and not self.active_mask & HW:
            if self.hips_down():
                self.set_motor_enable(False)
            self.motor_off_at = None
        if self.lights["until_ms"] is not None and now >= self.lights["until_ms"]:
            self.lights = {"pattern": 0, "colour": 0, "brightness_pct": 0, "param": 0, "until_ms": None}

    def _step_reflex_sit(self):
        rs = self.rsit
        if rs is None:
            return
        if not self.motor_enable:
            self.rsit = None
            return
        if rs.phase == "brake":
            if self.vl != 0.0 or self.vr != 0.0:
                return
            rs.phase = "backoff" if rs.backoff_dir else "hips"
        if rs.phase == "backoff":
            other = "stern" if rs.row == "bow" else "bow"
            rem = self.M["cliff_backoff_mm"] - rs.moved
            clear = not self.inh_cliff[rs.row]
            if rem <= 1e-6 or clear or self.inh_cliff[other]:
                rs.phase = "brake2"
            else:
                s = _approach(rem, abs(self.vl), self.M["wheel_speed_rev_mm_s"],
                              float(self.M["wheel_accel_mm_s2"]), self.dt)
                if s * self.dt >= rem:
                    s = rem / self.dt
                rs.moved += s * self.dt
                self.vl = self.vr = rs.backoff_dir * s
                return
        if rs.phase == "brake2":
            self.rim_toward(0.0, 0.0, self.M["wheel_brake_mm_s2"])
            if self.vl != 0.0 or self.vr != 0.0:
                return
            rs.phase = "hips"
        if rs.phase == "hips":
            sit = float(self.L["poses"]["hips"]["sit_cdeg"])
            if self.drive_hips(sit, self.L["reflex"]["hip_reflex_sit_dps"] * 100.0):
                rs.phase = "motor_off"
                rs.off_at = self.now + self.L["reflex"]["motor_enable_off_after_sit_ms"]
        if rs.phase == "motor_off" and self.now >= rs.off_at:
            # step 3 is part of the sit: HIPS and WHEELS stay busy, posture TRANSITION, until here
            self.set_motor_enable(False)
            self.rsit = None

    # ---- plant

    def _integrate(self):
        dt = self.dt
        if not self.motor_enable or self.inh_held:
            self.vl = self.vr = 0.0
        v = (self.vl + self.vr) / 2.0
        w = math.degrees((self.vr - self.vl) / (2.0 * self.half_track))
        if self.at_wall and v > 0 and math.cos(math.radians(self.heading)) > 0:
            v = 0.0                                  # pressed against the wall
        if self.inject.wheel_slip:
            v, w = 0.0, 0.0
        for mo in self.motions:
            if isinstance(mo, WheelMotion):
                mo.account(v, w, dt)
        self.v_body, self.w_body = v, w
        self.heading = (self.heading + w * dt + 180.0) % 360.0 - 180.0
        self.odom_x += v * math.cos(math.radians(self.heading)) * dt
        self.odom_y += v * math.sin(math.radians(self.heading)) * dt
        for j in range(8):
            if j not in self.inject.blocked_joints:
                self.meas[j] = self.cmd[j]
        self._update_thermal(dt)
        load = 600.0 + (300.0 if self.motor_enable else 0.0) + abs(v) * 4.0 + 150.0 * sum(self.joint_moved)
        self.battery.step(dt, load, self.dock_power)

    def _update_thermal(self, dt: float):
        """Servo warming: a first-order rise toward 10 C above ambient while a joint moves (6 C for
        hips holding a stand), time constant 60 s. A simulation assumption, not measured."""
        k = dt * self.thermal_time_scale / 60.0
        for j in range(8):
            target = 10.0 if self.joint_moved[j] else (6.0 if j >= 6 and self.motor_enable else 0.0)
            self.temp_rise[j] += (target - self.temp_rise[j]) * min(1.0, k)

    # ---- state and telemetry

    def _update_state(self):
        if self.faults & FLT["STOP_BUTTON"]:
            new = ST["ESTOP"]
        elif self.faults:
            new = ST["FAULT"]
        elif self.inh_held:
            new = ST["HELD"]
        elif not self.link_up:
            new = ST["SAFE_SIT"]
        elif self.dock_power and self.seated:
            new = ST["DOCKED"]
        elif self.active_mask:
            new = ST["MOVING"]
        else:
            new = ST["READY"]
        if new != self.state:
            old, self.state = self.state, new
            self._event("STATE_CHANGE", self.tick_reason, 0, a=old, b=new)

    def joint_pos_fields(self) -> list[int]:
        out = []
        for j in range(8):
            ok = self.rails_on and self.joint_present(j) and (j < 6 or self.motor_enable)
            out.append(_i16(self.meas[j]) if ok else NOT_AVAILABLE)
        return out

    def state_fields(self) -> dict:
        return {"t_ms": self.now & 0xFFFFFFFF, "state": self.state, "posture": self.posture,
                "inhibit": self.inhibit, "faults": self.faults, "active_mask": self.active_mask,
                "lease_mask": self.lease_mask, "joint_pos_cdeg": self.joint_pos_fields(),
                "wheel_v_mm_s": _i16(self.v_body), "wheel_yaw_cdps": _i16(self.w_body * 100.0),
                "odom_x_mm": int(round(self.odom_x)), "odom_y_mm": int(round(self.odom_y)),
                "odom_heading_cdeg": _wrap_cdeg(self.heading), "pitch_cdeg": _wrap_cdeg(self.pitch_cdeg / 100.0),
                "roll_cdeg": _wrap_cdeg(self.roll_cdeg / 100.0), "hb_age_ms": min(255, self.now - self.hb_ms)}

    def sensors_fields(self) -> dict:
        t = self.temps()
        present = [self.joint_present(j) for j in range(8)]
        return {"t_ms": self.now & 0xFFFFFFFF, "battery_mV": self.battery.mV,
                "battery_mA": _i16(self.battery.mA), "battery_pct": int(round(self.battery.pct)),
                "pack_temp_C": 25,
                "servo_temp_C": [int(_clamp(round(t[j]), -127, 127)) if present[j] else -128 for j in range(8)],
                "servo_load_pct": [(30 if self.joint_moved[j] else 10 if j < 6 or self.motor_enable else 0)
                                   if present[j] else -128 for j in range(8)],
                "cliff_mm": list(self.cliff_read) if self.glide else [255] * 4,
                "depth_floor_mm": self.depth_eff, "io": self.io, "thermal_step": self.thermal_step}

    def _telemetry(self):
        if not self.link_up:
            return
        k = self.t - self.link_up_tick
        if k == 1:
            self.log("INFO", "virtual spine %d.%d.%d body %s" % (*FW_VERSION, self.body_name))
        if k % max(1, self.L["link"]["state_period_ms"] // self.tick_ms) == 0:
            self._unsolicited("STATE", self.state_fields())
        if k % max(1, self.L["link"]["sensors_period_ms"] // self.tick_ms) == 0:
            self._unsolicited("SENSORS", self.sensors_fields())
