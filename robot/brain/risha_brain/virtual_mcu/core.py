"""VirtualMCU: a Python model of the Risha safety controller ("the spine").

It follows protocol/PROTOCOL.md (protocol 2.1, design revision C) and enforces protocol/limits.json
(including its revision C 'rules') by itself, whatever the brain sends. Where the protocol text leaves a
choice, it does what the firmware host build does (firmware/core/src/controller.cpp, motion.cpp,
safety.cpp), so the two answer every scenario vector of protocol/vectors.json alike
(tests/test_protocol_scenarios.py). It is a pure stepped model: `feed(bytes)` handles frames from the brain, `tick()` advances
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

FW_VERSION = (0, 2, 0)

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
SSF = {k: 1 << v for k, v in BITFIELDS["sim_status_flags"].items()}
STOPK = ENUMS["stop_kind"]
RESB = {k: 1 << v for k, v in BITFIELDS["resource_mask"].items()}
MFLAG = {k: 1 << v for k, v in BITFIELDS["motion_flags"].items()}
BUILD = {k: 1 << v for k, v in BITFIELDS["build_flags"].items()}

HIPS, WHEELS = RESB["HIPS"], RESB["WHEELS"]
HW = HIPS | WHEELS
CORE = 0x3F                      # N1, N2, H1, H2, H3, T1
NECK_HEAD = 0x1F                 # N1, N2, H1, H2, H3
NOT_AVAILABLE = 32767
NO_SIT_FAULTS = FLT["STOP_BUTTON"] | FLT["BATTERY_CRITICAL"] | FLT["BODY_CHANGED"]
NEVER_CLEAR = FLT["BODY_CHANGED"] | FLT["SELF_TEST"] | FLT["INTERNAL"]
NOT_DUPLICATED = ("HELLO", "GET_STATUS", "GET_JOINT_LIMITS", "GET_MOTION_LIMITS", "GET_SAFETY_LIMITS")
KNOCK_PATH = 0xFE                # owned_path value while a knock runs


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
    cliff_mm: list = field(default_factory=lambda: [0] * N_CLIFF)
    depth_floor_mm: int = codec.CONSTANTS["sim_default_depth_floor_mm"]
    battery_mV: int = codec.CONSTANTS["sim_default_battery_mV"]
    battery_pct: int = codec.CONSTANTS["sim_default_battery_pct"]
    servo_temp_C: int = codec.CONSTANTS["sim_default_servo_temp_C"]
    pitch_err_cdeg: int = 0
    roll_err_cdeg: int = 0
    stalled: int = 0                 # protocol 2.1: bit per joint, the joint is held and its load at the cap
    cliff_stale: int = 0             # protocol 2.1: bit per cliff sensor, it answers but gives no new reading

    def as_fields(self) -> dict:
        return {"inputs": self.bits, "cliff_mm": list(self.cliff_mm), "depth_floor_mm": self.depth_floor_mm,
                "battery_mV": self.battery_mV, "battery_pct": self.battery_pct,
                "servo_temp_C": self.servo_temp_C, "pitch_err_cdeg": self.pitch_err_cdeg,
                "roll_err_cdeg": self.roll_err_cdeg, "stalled": self.stalled, "cliff_stale": self.cliff_stale}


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
        self.hip_rate_cdps = 0.0                  # > 0: the hip servos follow their command at most this fast
                                                  # (a slow servo, as the firmware test hal's hip_rate_cdps)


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

JOINT, DEV_HIP, POSTURE_M, WHEEL_MOVE, WHEEL_VEL, KNOCK = ("joint", "dev_hip", "posture", "wheel_move",
                                                           "wheel_velocity", "knock")
# posture phases (PROTOCOL.md 8.4)
PH_POWER, PH_MOVE, PH_SIT_BRAKE, PH_SIT_HIPS, PH_SIT_MOTORS, PH_NECK_RETURN, PH_OWNED_PATH, PH_DONE = (
    "power", "move", "sit_brake", "sit_hips", "sit_motors_off", "neck_return", "owned_path", "done")
# knock phases (PROTOCOL.md 8.7)
KN_APPROACH, KN_FINAL, KN_PRESS, KN_LIFT, KN_RETURN = "approach", "final", "press", "lift", "return"
OWNED_POSES = (POSE["TUCK"], POSE["PREEN_LEFT"], POSE["PREEN_RIGHT"])
# Q2 (firmware fix P-02, open spec proposal; firmware core/include/risha/controller.h kSitArriveMarginMs):
# a sit switches the motors off only once both hips are MEASURED at the sit angle. If a hip servo does
# not answer, the hips cannot be measured, and the sit goes on this long after the planned arrival; if
# they answer but lag, SERVO_STALL is raised for the lagging hip and the hips stay powered. A
# firmware-chosen figure, not in limits.json; tests/test_fix_leftovers.py reads it from the header.
SIT_ARRIVE_MARGIN_MS = 300
# Revision C (limits.json 'rules', firmware controller.h): the sit-done bound and the cliff staleness.
SIT_PROGRESS_CDEG = 100            # "a hip moved under 1 deg" (spec posture.sit_done_rule; firmware kSitProgressCdeg)
ROW_BOW, ROW_STERN, ROW_SIDE = 1, 2, 4
N_CLIFF = 6                        # bow L, bow R, stern L, stern R, side L, side R (wire order)
CLIFF_NAMES = ("cliff_bow_left", "cliff_bow_right", "cliff_stern_left", "cliff_stern_right",
               "cliff_side_left", "cliff_side_right")
PLANNED_REASONS = (RE["HALTED"], RE["INTENT_EXPIRED"], RE["LEASE_EXPIRED"])
EMERGENCY, PLANNED, SLOWING = 0, 1, 2          # wheel stop kinds, hardest first (PROTOCOL.md 8.1)

# Priority of a cause for STATE_CHANGE `reason`: the row order of section 13.2 (section 19, I-1).
_RANK = {RE["ESTOP"]: 0, RE["FAULT"]: 1, RE["HELD"]: 2, RE["LINK_LOST"]: 3, RE["BRAIN_ALIVE_LINE"]: 3,
         RE["CLIFF"]: 4, RE["NO_FLOOR"]: 5, RE["BUMPER"]: 6, RE["TILT"]: 7, RE["SLOPE"]: 8,
         RE["BACK_TOUCH"]: 9, RE["HATCH"]: 10, RE["BATTERY"]: 11, RE["THERMAL"]: 12, RE["IDLE"]: 13,
         RE["TRAVEL_CAP"]: 14, RE["INTENT_EXPIRED"]: 15, RE["LEASE_EXPIRED"]: 16, RE["NONE"]: 100}
NOT_CAUSES = (RE["SUPERSEDED"], RE["HALTED"], RE["STOPPED"])


def reason_rank(r: int) -> int:
    return _RANK.get(r, 50)            # DONE, OUT_OF_ENVELOPE and others


class Motion:
    """One accepted motion command and the resources it still holds."""

    def __init__(self, m: "VirtualMCU", kind: str, cmd_id: int, seq: int, mask: int, ttl_ms, flags: int = 0):
        self.kind, self.cmd_id, self.seq, self.mask, self.flags = kind, cmd_id, seq, mask, flags
        self.lease_mask = mask
        self.intent_until = None if ttl_ms is None else m.now + ttl_ms
        m.motion_order += 1
        self.order = m.motion_order
        self.ending = None          # a wheel motion in its planned stop: the reason it will report
        self.phase = None
        self.phase_t = m.now
        # wheels
        self.meas_dist = 0.0        # signed distance along the heading, mm
        self.meas_heading = 0.0     # degrees
        self.path = 0.0             # unsigned path of the body centre, mm
        self.s_done = 0.0
        self.capping = False
        # knock
        self.taps = 0
        self.taps_done = 0
        self.contacts = 0
        self.missed = False
        # joint
        self.t_end = m.now
        self.world_hold = False
        self.hold_ref = None
        self.pose = None
        self.hip_target = 0.0

    @property
    def composite(self) -> bool:
        return self.kind in (DEV_HIP, POSTURE_M, KNOCK)

    # names some callers use
    @property
    def distance(self) -> float:
        return getattr(self, "_distance", 0.0)

    @property
    def v(self) -> float:
        return getattr(self, "v_set", 0.0)


def _trap_next(cur: float, cap: float, accel: float, brake: float, s_rem: float, dt: float) -> float:
    """One trapezoid step on a speed magnitude toward a point s_rem away (firmware trap_next). Above a
    cap that dropped (floor lost, thermal step) it comes down at the brake rate."""
    if s_rem <= 0:
        return max(0.0, cur - accel * dt)
    if cur > cap:
        return max(cap, cur - brake * dt)
    n = min(cap, cur + accel * dt, math.sqrt(2.0 * accel * s_rem))
    return max(n, cur - accel * dt)


class ReflexSit:
    """PROTOCOL.md 13.1, with the cliff back-off of 13.2 in front when asked for.
    phase: brake, backoff, hips, motor_off."""

    def __init__(self, now: int, backoff_dir: int = 0, backoff_max: float = 0.0, lower: bool = False,
                 lower_to: float = 0.0):
        self.phase = "brake"
        self.backoff_dir = backoff_dir     # +1 drive forward (stern row triggered), -1 back, 0 none
        self.backoff_max = backoff_max     # revision C: by the posture and the retrace allowance (13.5)
        self.lower = lower                 # revision C slope mode: TALL lowered to STAND, not a sit (13.3)
        self.lower_to = lower_to
        self.planned_at = now
        self.prog_ref = (0.0, 0.0)         # Q2 (revision C): the hips' last measured progress
        self.prog_t = now
        self.moved = 0.0
        self.planned = False
        self.t = now
        self.deadline = now               # Q2: hips planned at the sit angle + SIT_ARRIVE_MARGIN_MS
        self.late = False                 # Q2: the deadline passed, SERVO_STALL raised, waiting


class NeckPath:
    """A spine-owned path of N1 to H3: straight lines through way points (PROTOCOL.md 8.4, 8.7)."""

    def __init__(self):
        self.active = False
        self.points: list[list[float]] = []
        self.i = 0


# ================================================================ the MCU

class VirtualMCU:
    def __init__(self, body: str = "glide", *, dev_jumper: bool = False, host_build: bool = True,
                 boot_ms: int = 0, world: World | None = None, limits: dict | None = None,
                 self_test_ok: bool = True, battery_time_scale: float = 1.0,
                 thermal_time_scale: float = 1.0, motor_settle_ms: int = 20):
        self.L = limits or load_limits()
        self.M = self.L["motion"]
        self.S = self.L["safety"]
        self.J = self.L["joints"]
        self.R = self.L["rules"]                     # revision C rules
        self.spec = load_spec()
        self.tick_ms = self.L["link"]["loop_period_ms"]
        self.dt = self.tick_ms / 1000.0
        self.body_name = body
        lay = self.L["identity_chip"]
        serial = [0x00, 0x04, 0xA3, 0x52, 0x49, 0x53, 0x48, 0x01]
        image = {"glide": codec.identity_image(lay, BODY["GLIDE"], 1, serial),
                 "wade": codec.identity_image(lay, BODY["WADE"], 1, serial),
                 "unknown": codec.identity_image(lay, BODY["GLIDE"], 1, serial, crc_xor=1),
                 "none": None}[body]
        ident = codec.identity_parse(lay, image, present=body != "none")
        self.identity = ident
        self.body_type = ident["body_type"]
        self.identity_status = IDS[ident["identity_status"]]
        self.glide = self.body_type == BODY["GLIDE"]
        self.dev_jumper, self.host_build = dev_jumper, host_build
        self.boot_ms, self.self_test_ok = boot_ms, self_test_ok
        self.motor_settle_ms = motor_settle_ms
        self.thermal_time_scale = thermal_time_scale
        self.world = world or World()
        self.half_track = self.L["bodies"]["glide"]["track_um"] / 2000.0
        pos = {s["name"]: s["position_mm"] for s in self.spec["sensors"]}
        self.axle_x = pos["wheel_encoders"][0]
        self.cliff_xy = [(pos[n][0] - self.axle_x, pos[n][1]) for n in CLIFF_NAMES]
        self.depth_x = pos["depth_8x8"][0] - self.axle_x
        self.bumper_x = pos["bumper_left"][0] - self.axle_x
        self.dock_x = self.spec["dock"]["dock_point_on_robot_mm"][0] - self.axle_x
        self.dock_tol = self.spec["dock"]["contacts"]["position_tolerance_mm"]
        self.sim = SimInputs()
        # What the cliff and depth sampling reads (review I-11, see _cmd_sim_input): normally the same as
        # self.sim; after a SIM_INPUT over the wire it follows one tick later, as in the firmware host build.
        self._sense_cliff_mm = list(self.sim.cliff_mm)
        self._sense_depth_mm = self.sim.depth_floor_mm
        self._sense_pending = False
        self._sense_staged = False
        self.inject = Inject()
        self.battery = BatteryModel(self.spec, self.sim, battery_time_scale)
        self.limits_crc32 = codec.limits_crc32(self.L, self.body_type)
        self.limits_ext_crc32 = codec.limits_ext_crc32(self.L, self.body_type)
        self._sense_stale = 0
        self.reader = codec.FrameReader(codec.BRAIN_TO_SPINE)
        self.out = bytearray()
        self.event_log: list[dict] = []        # every event, sent or not, for tests
        self.rx_errors = 0
        self.odom_x = self.odom_y = self.heading = 0.0
        self.t = 0
        self.motion_order = 0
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
        self.thermal_step = self.thermal_reported = 0
        self.battery_low = False
        self.battery_reported = BA["NORMAL"]
        self.hot_joint, self.hot_C = 0, 0.0
        self.cliff_rows = 0                    # bit 0 bow, bit 1 stern, bit 2 side
        self.edge_dir_last = 0                 # observer: the edge reflex's last decision (CHECK-MIND M103)
        self.cliff_cls = [[0, 0] for _ in range(N_CLIFF)]      # latest, previous: 0 floor, 1 beyond, 2 none
        self.cliff_n = [0] * N_CLIFF
        self.cliff_last = [0] * N_CLIFF
        self.cliff_age_t = [None] * N_CLIFF    # Q8: time of each sensor's last new reading
        self.cliff_stale_now = 0               # sensors with no new reading for cliff_stale_ms
        # revision C state
        self.slope_mode = False
        self.slope_over_since = self.slope_under_since = None
        self.settle_t0 = 0
        self.settle_imu_ok = False
        self.held_was = False
        self.retrace_mm = 0.0
        self.retrace_ref = None
        self.keep_retrace = False              # the last reflex sit was a cliff sit (13.4)
        self.hip_vel = 0.0
        self.inh_bumper = self.inh_tilt = self.inh_slope = self.inh_back = self.inh_hatch = False
        self.inh_held = False
        self.motor_enable = False
        self.motor_enable_since = 0
        self.rails_on = False
        self.cmd = [float(j["rest_cdeg"]) for j in self.J]
        self.cmd[6] = self.cmd[7] = float(hips["sit_cdeg"])
        self.meas = list(self.cmd)
        self.seg: list[list | None] = [None] * 8          # [from, to, t0, duration_ms, rate_cdps or 0]
        self.seg_to = list(self.cmd)
        self.v_c = self.d_c = 0.0                         # body speed and half rim difference, mm/s
        self.wmode = "idle"                               # idle, brake, move, vel, backoff
        self.stop_kind = EMERGENCY
        self.stop_t0 = 0
        self.estop_wheels = False
        self.lease_until = [0] * 8
        self.motions: list[Motion] = []
        self.rsit: ReflexSit | None = None
        self.sit_pending = False
        self.neck_rest = False
        self.neck_rest_mask = 0
        self.neck_rest_pending = False
        self.neck_rest_pending_mask = 0
        self.seq_path = NeckPath()
        self.owned_path = 0                    # pose of a running spine-owned path, KNOCK_PATH, or 0
        self.owned_posture = 0                 # TUCK / PREEN reached and not yet left
        self.takeover_mask = 0
        self.lights = {"pattern": 0, "colour": 0, "brightness_pct": 0, "param": 0, "until_ms": None}
        self.dup = None
        self.counters = {"STATE": 0, "SENSORS": 0, "EVENT": 0, "LOG": 0, "SIM_STATUS": 0}
        self.link_up_tick = 0
        self.last_hw_ms = 0
        self.temp_rise = [0.0] * 8
        self.joint_moved = [False] * 8
        self.cliff_read = [0] * N_CLIFF
        self.depth_eff = self.sim.depth_floor_mm
        self.depth_frames: list[tuple[int, bool]] = []     # (time, flat floor out to 300 mm), newest first
        self.floor_ok = False
        self.dock_power = False
        self.pitch_cdeg = self.roll_cdeg = 0
        self.v_body = self.w_body = 0.0
        self.at_wall = False
        self._stage: list[list] = []
        self.knock_soft = False
        self.cliff_sampled = False
        self.noted_reason = RE["NONE"]
        self._since: dict[str, int | None] = {}
        self._p = {k: Persist() for k in ("alive", "imu", "cliff_sens", "servo_bus", "wheel_bus", "batt_crit",
                                          "batt_low", "accel", "held_clear", "tilt", "tilt_clear", "slope",
                                          "slope_clear")}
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
        """Turning on the spot: yaw_rate_dps, rules.slope_mode_spin_dps in slope mode (13.3)."""
        c = self.R["slope_mode_spin_dps"] if self.slope_mode else self.M["yaw_rate_dps"]
        return c * self.slow_factor()

    def floor_confirmed(self) -> bool:
        return self.floor_ok

    def speed_cap(self, direction: float) -> float:
        """The cap in force. Revision C: in slope mode rules.slope_mode_speed_mm_s and no floor boost."""
        if direction < 0:
            cap = self.M["wheel_speed_rev_mm_s"]
        else:
            boost = self.floor_ok and not (self.slope_mode and not self.R["slope_mode_boost"])
            cap = self.M["wheel_speed_fwd_confirmed_mm_s"] if boost else self.M["wheel_speed_fwd_mm_s"]
            if self.slope_mode:
                cap = min(cap, self.R["slope_mode_speed_mm_s"])
        return cap * self.slow_factor()

    def brake_rate(self) -> float:
        """Every brake, planned and emergency: rules.slope_mode_brake_mm_s2 in slope mode."""
        return float(self.R["slope_mode_brake_mm_s2"] if self.slope_mode else self.M["wheel_brake_mm_s2"])

    def arc_speed_cap(self) -> float:
        """Arc rule (spec wheels.arc_rule): the faster wheel at most the forward cap without the boost."""
        c = self.R["slope_mode_speed_mm_s"] if self.slope_mode else self.R["arc_wheel_speed_mm_s"]
        return c * self.slow_factor()

    def yaw_rim_cap(self, dps: float) -> float:
        """A yaw cap as a rim speed in whole mm/s rounded down (firmware yaw_rim_cap)."""
        return math.floor(math.radians(dps) * self.half_track)

    def arc_limit(self, v: float, d: float) -> tuple[float, float]:
        """Arc rule: |d| at most the rim speed of arc_yaw_dps and v at most the arc cap less |d| (v > 0)."""
        dmax = self.yaw_rim_cap(self.R["arc_yaw_dps"])
        d = _clamp(d, -dmax, dmax)
        vmax = self.arc_speed_cap() - abs(d)
        if v > vmax:
            v = max(0.0, vmax)
        return v, d

    @property
    def wheel_hold(self) -> bool:
        """A hip move holds the wheels (spec posture.wheel_hold; SIM_STATUS flag WHEEL_HOLD)."""
        if self.rsit is not None and self.rsit.phase == "hips":
            return True
        pm = self._owner(6)
        return pm is not None and pm.kind == POSTURE_M and pm.phase in (PH_MOVE, PH_SIT_HIPS)

    def settling(self) -> bool:
        """Wheel start settle (spec slope_mode.entry_rule): the wheels wait wheel_start_settle_ms."""
        return self.motor_enable and self.glide and \
            (not self.settle_imu_ok or self.now - self.settle_t0 < self.R["wheel_start_settle_ms"])

    def retrace_clear(self):
        self.retrace_mm = 0.0
        self.retrace_ref = None

    def backoff_limit_mm(self, direction: int) -> float:
        """13.5: the back-off by posture, in reverse only inside the retrace allowance."""
        v = {PO["SIT"]: self.R["backoff_sit_mm"], PO["STAND"]: self.R["backoff_stand_mm"],
             PO["TALL"]: self.R["backoff_tall_mm"]}.get(self.posture, 0)
        if direction > 0:
            return float(v)
        allow = int(self.retrace_mm)
        if allow > 0:
            return float(min(v, allow))
        return float(v if self.R["backoff_no_allowance_enabled"] else 0)

    def edge_backoff_dir(self, moving: bool, rising: int, now_rows: int) -> int:
        """13.5, layer 1 of "the wheels move by themselves only standing": which way a cliff trip backs off (0 none,
        -1 reverse, +1 forward), decided only standing. Layer 2 is the posture's figure (backoff_limit_mm). Each
        layer is tested on its own (CHECK-MIND M3), as in the firmware (Controller::edge_backoff_dir)."""
        if self.posture != PO["STAND"]:
            return 0
        if moving:
            return -1 if self.v_c > 0 and rising & (ROW_BOW | ROW_SIDE) and not now_rows & ROW_STERN else 0
        if now_rows == ROW_STERN:
            return 1
        if now_rows == ROW_BOW and self.R["backoff_no_allowance_enabled"]:
            return -1                            # cliff.stationary_trip: only with the bench-gated back-off
        return 0

    def joint_present(self, j: int) -> bool:
        return j < 6 or self.glide

    def bus_silent(self) -> bool:
        return bool(self.sim.bits & (SIMB["SERVO_BUS_SILENT"] | SIMB["WHEEL_BUS_SILENT"]))

    # wheels as two rim speeds (left, right) for callers and tests
    @property
    def vl(self) -> float:
        return self.v_c - self.d_c

    @property
    def vr(self) -> float:
        return self.v_c + self.d_c

    @property
    def wheel_brake(self) -> bool:
        return self.wmode == "brake"

    def set_motor_enable(self, on: bool):
        if on and not self.motor_enable:
            self.motor_enable = True
            self.motor_enable_since = self.now
        elif not on and self.motor_enable:
            sit = float(self.L["poses"]["hips"]["sit_cdeg"])
            self.motor_enable = False
            self.cmd[6] = self.cmd[7] = sit      # unpowered hips: the body rests on its tub
            self.seg_to[6] = self.seg_to[7] = sit
            self.seg[6] = self.seg[7] = None
            self.v_c = self.d_c = 0.0
            if self.wmode not in ("move", "vel"):
                self.wmode = "idle"

    def hip_mean(self) -> float:
        if not self.glide or not self.motor_enable:
            return float(self.L["poses"]["hips"]["sit_cdeg"])
        return (self.cmd[6] + self.cmd[7]) / 2.0

    def hips_down(self) -> bool:
        return not self.motor_enable or abs(self.hip_mean() - self.L["poses"]["hips"]["sit_cdeg"]) \
            <= self.L["reflex"]["hip_pose_tolerance_cdeg"]

    def _interp_pose(self, sit, stand, tall) -> float:
        h = self.L["poses"]["hips"]
        a = self.hip_mean()
        pts = [(h["sit_cdeg"], sit), (h["stand_cdeg"], stand), (h["tall_cdeg"], tall)]
        if a <= pts[0][0]:
            return pts[0][1]
        if a >= pts[2][0]:
            return pts[2][1]
        lo, hi = (pts[0], pts[1]) if a <= pts[1][0] else (pts[1], pts[2])
        return lo[1] + (hi[1] - lo[1]) * (a - lo[0]) / (hi[0] - lo[0])

    @property
    def seated_posture(self) -> bool:
        return self.posture in (PO["SIT"], PO["TUCK"], PO["PREEN_LEFT"], PO["PREEN_RIGHT"])

    seated = seated_posture

    def cliff_trigger_dmm(self, sensor: int) -> float:
        """13.2: by the posture; interpolated on the mean hip angle in TRANSITION and UNKNOWN. The side
        row (sensors 4, 5) has its own row, rules.cliff_trigger_side_dmm (revision C)."""
        t = self.M["cliff_trigger_dmm"]
        row = t[0:3] if sensor < 2 else (t[3:6] if sensor < 4 else self.R["cliff_trigger_side_dmm"])
        if self.seated_posture:
            return float(row[0])
        if self.posture == PO["STAND"]:
            return float(row[1])
        if self.posture == PO["TALL"]:
            return float(row[2])
        return self._interp_pose(*row)

    def pitch_ref_cdeg(self) -> float:
        p = self.L["poses"]["body_pitch_cdeg"]
        return self._interp_pose(p["sit"], p["stand"], p["tall"])

    def compute_posture(self) -> int:
        """Posture reported in STATE and STATUS (PROTOCOL.md 8.4 table)."""
        hips_seated = not self.glide or not self.motor_enable
        if self.owned_posture and hips_seated:
            return self.owned_posture
        if not self.glide:
            return PO["SIT"]
        pm = self._owner(6)
        seq = self.rsit is not None or (pm is not None and pm.kind == POSTURE_M and pm.phase != PH_DONE and
                                        not (pm.phase in (PH_NECK_RETURN, PH_OWNED_PATH) and hips_seated))
        if seq:
            return PO["TRANSITION"]
        if not self.motor_enable:
            return PO["SIT"]
        h = self.L["poses"]["hips"]
        tol = self.L["reflex"]["hip_pose_tolerance_cdeg"]
        for name in ("sit", "stand", "tall"):
            if abs(self.hip_mean() - h[name + "_cdeg"]) <= tol:
                return PO[name.upper()]
        return PO["UNKNOWN"]

    def posture_now(self, ignore=None) -> int:
        return self.compute_posture()

    @property
    def inhibit(self) -> int:
        v = 0
        if not self.link_up:
            v |= INH["NO_LINK"]
        if self.identity_status != IDS["OK"]:
            v |= INH["BODY_UNKNOWN"]
        if self.battery_low:
            v |= INH["BATTERY_LOW"]
        if self.dock_power:
            v |= INH["ON_PAD"]
        if self.cliff_rows & (ROW_BOW | ROW_SIDE):        # a side trip raises both (13.2, revision C)
            v |= INH["CLIFF_BOW"]
        if self.cliff_rows & (ROW_STERN | ROW_SIDE):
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
        if self.inh_slope:
            v |= INH["SLOPE"]
        if not self.boot_done:
            v |= INH["BOOTING"]
        if self.slope_mode:
            v |= INH["SLOPE_MODE"]                         # status only: blocks nothing (13.3)
        return v

    @property
    def inh_cliff(self) -> dict:
        return {"bow": bool(self.cliff_rows & ROW_BOW), "stern": bool(self.cliff_rows & ROW_STERN),
                "side": bool(self.cliff_rows & ROW_SIDE)}

    @property
    def io(self) -> int:
        b = self.sim.bits
        v = b & 0xFF                                   # sim bits 0..7 are the io bits 0..7
        v = (v & ~IO["DOCK_POWER"]) | (IO["DOCK_POWER"] if self.dock_power else 0)
        if self.at_wall:
            v |= IO["BUMPER_LEFT"] | IO["BUMPER_RIGHT"]
        if self.dock_power and self.battery.pct < 100.0:
            v |= IO["CHARGING"]
        if self.floor_ok:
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

    def _owner(self, r: int) -> Motion | None:
        for mo in self.motions:
            if (mo.mask >> r) & 1:
                return mo
        return None

    @property
    def reflex_mask(self) -> int:
        """Resources held by a reflex sequence (check C11)."""
        v = HW if (self.rsit is not None or self.sit_pending) else 0
        if self.neck_rest or self.neck_rest_pending:
            v |= self.neck_rest_mask | self.neck_rest_pending_mask
        if not self.glide:
            v &= ~HW
        return v

    @property
    def active_mask(self) -> int:
        v = HW if self.rsit is not None else 0
        if self.neck_rest:
            v |= CORE
        for mo in self.motions:
            v |= mo.mask
        return v

    @property
    def lease_mask(self) -> int:
        return sum(1 << r for r in range(8) if self.lease_until[r] > self.now)

    def temps(self) -> list[float]:
        return [self.inject.servo_temp.get(j, self.sim.servo_temp_C + self.temp_rise[j]) for j in range(8)]

    def hottest(self) -> tuple[int, float]:
        """The hottest present servo; ties go to the lowest joint index (section 19, I-7)."""
        t = self.temps()
        best = None
        for j in range(8):
            if self.joint_present(j) and (best is None or t[j] > t[best]):
                best = j
        return best, t[best]

    def envelope_point(self) -> list[int]:
        return [int(round(self.cmd[j])) for j in range(5)]

    def envelope_skipped(self) -> bool:
        """C14 and the per-tick guard are skipped only with DEV_BUILD and DEV_JUMPER (the host build
        always reports DEV_BUILD)."""
        return self.host_build and self.dev_jumper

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
               a: int = 0, b: int = 0, fix_posture: bool = False):
        """Stage an event (sent by flush_events: at the end of the tick and around each command)."""
        if event == "REFLEX":
            self.last_reflex = reason
        if event in ("MOTION_END", "REFLEX", "FAULT_RAISED", "LINK_LOST") and reason not in NOT_CAUSES:
            if reason_rank(reason) < reason_rank(self.noted_reason):
                self.noted_reason = reason
        f = {"t_ms": self.now & 0xFFFFFFFF, "event": EV[event], "reason": reason, "mask": mask & 0xFF,
             "cmd_id": cmd_id, "cmd_seq": cmd_seq, "a": a, "b": b}
        self._stage.append([f, fix_posture, self.link_up, event])

    def flush_events(self):
        stage, self._stage = self._stage, []
        for f, fix, send, name in stage:
            if fix:
                f["a"] = self.posture
            f["a"], f["b"] = _i16(f["a"]), _i16(f["b"])
            self.event_log.append(dict(f, name=name))
            if send:
                self._unsolicited("EVENT", f)

    def log(self, level: str, text: str):
        if self.link_up:
            self._unsolicited("LOG", {"level": ENUMS["log_level"][level], "text": text[:100]})

    # ----------------------------------------------------- joint segments

    def plan_joints(self, targets: dict, duration_ms: int = 0, rate_cdps: float = 0.0) -> int:
        """Straight-line move of several joints over one common duration (PROTOCOL.md 8.3 rules 1 to 4).
        rate_cdps > 0: that rate instead of the caps in force (pose rates, reflex sit, knock)."""
        tmax = 0.0
        for j, t in targets.items():
            cap = rate_cdps if rate_cdps > 0 else self.joint_cap_dps(j) * 100.0
            to = _clamp(float(t), self.J[j]["min_cdeg"], self.J[j]["max_cdeg"])
            tmax = max(tmax, abs(to - self.cmd[j]) / cap * 1000.0)
        T = self.ceil_tick(tmax)
        if duration_ms > T:
            T = int(duration_ms)
        for j, t in targets.items():
            to = _clamp(float(t), self.J[j]["min_cdeg"], self.J[j]["max_cdeg"])
            self.seg[j] = [self.cmd[j], to, self.now, T, rate_cdps]
            self.seg_to[j] = to
        return T

    def joints_at(self, joints) -> bool:
        return all(((self.limp >> j) & 1) or (self.seg[j] is None and abs(self.cmd[j] - self.seg_to[j]) <= 0.5)
                   for j in joints)

    def hips_at(self, target: float) -> bool:
        return self.seg[6] is None and self.seg[7] is None and \
            all(abs(self.cmd[j] - target) < 0.5 or (self.limp >> j) & 1 for j in (6, 7))

    def servo_ok(self, j: int) -> bool:
        """The servo of joint j answers on the bus (firmware in_.servo_ok): powered, present, bus not silent."""
        powered = self.rails_on if j < 6 else (self.rails_on and self.motor_enable)
        return powered and self.joint_present(j) and not self.sim.bits & SIMB["SERVO_BUS_SILENT"]

    def hips_measured_at(self, target: float) -> bool:
        """Q2 (firmware P-02): both hips answer and are measured within hip_pose_tolerance of the target."""
        tol = self.L["reflex"]["hip_pose_tolerance_cdeg"]
        return all(self.servo_ok(j) and abs(self.meas[j] - target) <= tol for j in (6, 7))

    def hip_lagging(self) -> int:
        tol = self.L["reflex"]["hip_pose_tolerance_cdeg"]
        e = [abs(self.meas[j] - self.cmd[j]) if self.servo_ok(j) else 1e9 for j in (6, 7)]
        lt, rt = e[0] > tol, e[1] > tol
        return 6 if lt and not rt else (7 if rt and not lt else -1)

    def _sit_arrived(self, target: float, deadline: int) -> str:
        """Q2, as the firmware: 'seated' when the hips are measured at the sit angle, or past the deadline
        when they cannot be measured; 'late' past the deadline when they can be measured but are not
        there; else 'wait'."""
        measurable = self.servo_ok(6) and self.servo_ok(7)
        past = self.now >= deadline
        if self.hips_measured_at(target) or (past and not measurable):
            return "seated"
        return "late" if past else "wait"

    def _step_joints(self):
        self.joint_moved = [False] * 8
        hip_before = self.cmd[6]
        for j in range(8):
            if self.inh_held:
                self.seg[j] = None                 # R14: no joint is driven anywhere
                continue
            powered = self.rails_on if j < 6 else (self.motor_enable and self.glide)
            if (self.limp >> j) & 1 or not powered:
                continue
            desired = self.cmd[j]
            sg = self.seg[j]
            rate = 0.0
            if sg is not None:
                el = self.now - sg[2]
                if el >= sg[3]:
                    desired = sg[1]
                    self.seg[j] = None
                else:
                    desired = sg[0] + (sg[1] - sg[0]) * el / sg[3]
                rate = sg[4]
            table = self.J[j]["speed_cap_dps"] * 100.0
            cap = min(rate, table) if rate > 0 else self.joint_cap_dps(j) * 100.0
            step = cap * self.dt
            new = _clamp(_clamp(desired, self.cmd[j] - step, self.cmd[j] + step),
                         self.J[j]["min_cdeg"], self.J[j]["max_cdeg"])
            if abs(new - self.cmd[j]) > 1e-9:
                self.joint_moved[j] = True
            self.cmd[j] = new
        self.hip_vel = (self.cmd[6] - hip_before) / self.dt

    def drive_joint(self, j: int, desired: float):
        """Kept for callers: a one-tick move of joint j toward `desired` at its cap in force."""
        self.seg[j] = [self.cmd[j], _clamp(desired, self.J[j]["min_cdeg"], self.J[j]["max_cdeg"]), self.now, 0, 0]
        self.seg_to[j] = self.seg[j][1]

    # ------------------------------------------------------------ wheels

    def ramp_wheels(self, tv: float, td: float, accel: float):
        dv, dd = tv - self.v_c, td - self.d_c
        tot = abs(dv) + abs(dd)
        lim = accel * self.dt
        if tot > lim:
            k = lim / tot
            dv, dd = dv * k, dd * k
        self.v_c += dv
        self.d_c += dd
        if abs(self.v_c) < 1e-3:
            self.v_c = 0.0
        if abs(self.d_c) < 1e-3:
            self.d_c = 0.0

    def brake(self, kind: int):
        if self.wmode == "backoff":
            return                       # the reflex sit's own sequence
        moving = self.v_c != 0.0 or self.d_c != 0.0
        if self.wmode != "brake":
            self.wmode, self.stop_kind, self.stop_t0 = "brake", kind, self.now
        elif kind < self.stop_kind:      # only ever harder
            self.stop_kind, self.stop_t0 = kind, self.now
        if kind == EMERGENCY and moving:
            self.estop_wheels = True

    def _stop_resources(self, mask: int, why: int):
        for j in range(6):
            if (mask >> j) & 1:
                self.seg[j] = None       # stop within one tick and hold the commanded position
        if mask & HIPS:
            self.seg[6] = self.seg[7] = None
        if mask & WHEELS:
            kind = EMERGENCY
            if why in PLANNED_REASONS or why == RE["SUPERSEDED"]:
                kind = PLANNED
            elif why in (RE["DONE"], RE["TRAVEL_CAP"]):
                kind = SLOWING
            if self.wmode not in ("idle", "backoff"):
                self.brake(kind)

    # -------------------------------------------------- ending of motions

    def _motion_a(self, mo: Motion) -> int:
        if mo.kind in (WHEEL_MOVE, WHEEL_VEL):
            return int(round(mo.meas_dist))
        if mo.kind == POSTURE_M:
            if mo.phase == PH_DONE:
                return {POSE["SIT"]: PO["SIT"], POSE["STAND"]: PO["STAND"], POSE["TALL"]: PO["TALL"],
                        POSE["TUCK"]: PO["TUCK"], POSE["PREEN_LEFT"]: PO["PREEN_LEFT"],
                        POSE["PREEN_RIGHT"]: PO["PREEN_RIGHT"]}[mo.pose]
            return self.posture
        if mo.kind == KNOCK:
            return mo.contacts
        return 0

    def _finish_wheels(self, mo: Motion):
        self._event("MOTION_END", mo.ending, mo.mask, mo.cmd_id, mo.seq, self._motion_a(mo),
                    int(round(mo.meas_heading * 100.0)))
        mo.mask = 0
        if mo in self.motions:
            self.motions.remove(mo)

    def end(self, mo: Motion, mask: int, why: int):
        """Resources of a motion end (firmware end_resources)."""
        em = mo.mask & mask
        if not em:
            return
        if mo.composite:
            em = mo.mask
        wheel = mo.kind in (WHEEL_MOVE, WHEEL_VEL)
        ev_why = why
        if wheel and mo.ending is not None:
            ev_why = mo.ending           # ended already (planned stop); anything else now reports it
        elif wheel and why in PLANNED_REASONS and (self.v_c != 0.0 or self.d_c != 0.0):
            # a planned stop: the deceleration ramps up over planned_stop_ramp_ms and MOTION_END comes
            # when the wheels are at rest (scn_b_planned_stop_ramp); the motion keeps the wheels till then
            mo.ending = why
            mo.intent_until = None
            self.brake(PLANNED)
            return
        b = int(round(mo.meas_heading * 100.0)) if wheel else 0
        fix = mo.kind == POSTURE_M and mo.phase != PH_DONE          # I-6
        self._event("MOTION_END", ev_why, em, mo.cmd_id, mo.seq, self._motion_a(mo), b, fix_posture=fix)
        mo.mask &= ~em
        if why != RE["DONE"]:
            self._stop_resources(em, why)
        if why != RE["DONE"] and (mo.kind == KNOCK or (mo.kind == POSTURE_M and mo.pose in OWNED_POSES)):
            self.seq_path.active = False
            if mo.kind == KNOCK:
                # 8.7: a knock that ends early returns the neck to rest along the line it came by
                ret = em & NECK_HEAD & ~self.takeover_mask
                if ret:
                    self.start_neck_return(ret)
            # an interrupted TUCK or PREEN holds the neck where it is on its line; POSTURE SIT, STOP
            # or R17 bring it back
        if not mo.mask and mo in self.motions:
            self.motions.remove(mo)

    def abort(self, mask: int, why: int, revoke: bool = True, keep_flag: int = 0) -> int:
        """End the running motions on `mask` (oldest first) and revoke those leases. Returns the
        resources stopped."""
        stopped = kept = 0
        for mo in sorted(self.motions, key=lambda x: x.order):
            if not mo.mask & mask:
                continue
            if keep_flag and mo.flags & keep_flag:
                kept |= mo.mask
                continue
            em = mo.mask if mo.composite else mo.mask & mask
            stopped |= em
            self.end(mo, em, why)
        if revoke:
            for r in range(8):
                if (mask >> r) & 1 and not (kept >> r) & 1:
                    self.lease_until[r] = 0
        return stopped

    def _expire(self, mo: Motion, mask: int, why: int):
        change = mo.kind == POSTURE_M and mask & HIPS
        self.end(mo, mask, why)
        if change:
            self.start_reflex_sit()          # 8.4: abandon the change and sit (nothing when seated)

    def start_reflex_sit(self, backoff_dir: int = 0, lower_only: bool = False):
        """Ask for a reflex sit. A sit asked for twice runs once; while HELD it is remembered.
        Revision C: the back-off is limited by the posture and the retrace allowance (13.5); lower_only
        is the slope-mode lowering of TALL to STAND (13.3), which a real sit takes over at once."""
        if backoff_dir:
            self.edge_dir_last = backoff_dir     # observer only, as the firmware's last_edge_backoff_dir() (M204)
        if not self.glide or not self.motor_enable:
            return
        if self.inh_held:
            if not lower_only:
                self.sit_pending = True
            return
        if self.rsit is not None:
            if self.rsit.lower and not lower_only:
                self.rsit.lower = False
                if self.rsit.phase in ("hips", "motor_off"):
                    self.rsit.phase, self.rsit.planned = "hips", False
            return
        bmax = self.backoff_limit_mm(backoff_dir) if backoff_dir else 0.0
        self.rsit = ReflexSit(self.now, backoff_dir if bmax > 0 else 0, bmax, lower_only,
                              float(self.L["poses"]["hips"]["stand_cdeg"]))
        self.keep_retrace = False
        backoff_dir = self.rsit.backoff_dir
        if self.wmode == "backoff":
            self.wmode = "brake"
        self.brake(EMERGENCY)                # 13.1 step 1: an emergency stop
        if backoff_dir:
            self.estop_wheels = True         # the back-off is part of the emergency stop (8.1)
        self.seg[6] = self.seg[7] = None

    request_sit = start_reflex_sit

    def start_neck_return(self, jmask: int):
        """N1..H3 (or all core joints) back to rest in one straight line."""
        self.owned_posture = 0
        if self.inh_held:
            self.neck_rest_pending = True
            self.neck_rest_pending_mask |= jmask
            return
        self.neck_rest = True
        self.neck_rest_mask |= jmask
        rest = self.L["poses"]["neck_rest_cdeg"]
        self.plan_joints({j: float(rest[j]) for j in range(6) if (jmask >> j) & 1})

    def start_neck_rest(self):
        self.seq_path.active = False
        self.start_neck_return(CORE)

    def _reflex(self, reason: str, mask: int, a: int = 0, b: int = 0):
        self._event("REFLEX", RE[reason], mask, a=a, b=b)

    def raise_fault(self, bit: int, joint: int = -1, *, limp: bool = True):
        """limp=False (Q2 late sit): the joint is named in the event but keeps its power and command,
        as the firmware's raise_fault does."""
        if self.faults & bit:
            return
        self.faults |= bit
        number = bit.bit_length() - 1
        self.last_fault = number
        reason = RE["ESTOP"] if bit == FLT["STOP_BUTTON"] else RE["FAULT"]
        stopped = self.abort(0xFF, reason)
        if joint >= 0 and limp:
            self.limp |= 1 << joint
            self.fault_joints |= 1 << joint
            self.cmd[joint] = self.meas[joint]
            self.seg[joint] = None
        self._event("FAULT_RAISED", reason, stopped, a=number, b=joint)
        if bit & NO_SIT_FAULTS:
            self.rsit = None
            self.sit_pending = False
            self.estop_wheels = False        # the wheels lose torque this tick
            self.set_motor_enable(False)
            if bit != FLT["BODY_CHANGED"]:
                self.rails_on = False
                self.neck_rest = self.neck_rest_pending = False
                self.neck_rest_mask = self.neck_rest_pending_mask = 0
                self.seq_path.active = False
                self.seg = [None] * 8
        else:
            self.start_reflex_sit()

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
        self.start_neck_rest()
        self.start_reflex_sit()

    def connection_closed(self):
        """Host build: the TCP client went away (a link loss at once)."""
        self.flush_events()
        self._link_lost("LINK_LOST")
        self.reader = codec.FrameReader(codec.BRAIN_TO_SPINE)
        self._after_command()
        self.flush_events()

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
            self._respond(self._ack(e.msg_id, e.seq, RES["ERR_BAD_LENGTH"], e.payload_len or 0))
        elif e.code in ("UNKNOWN_ID", "WRONG_DIRECTION"):
            self._respond(self._ack(e.msg_id, e.seq, RES["ERR_UNKNOWN_ID"], 0))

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
        # Events of earlier causes go out before this command's response; the events it causes follow
        # its response, after the state is recomputed (PROTOCOL.md 7.3, 10.3; section 19, I-1).
        self.flush_events()
        response = self._execute(name, msg, seq, f)
        if dupable:
            self.dup = ((name, seq, dict(f)), response, self.now)
        self._respond(response)
        self._after_command()
        self.flush_events()

    def _after_command(self):
        self.posture = self.compute_posture()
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
            self.flush_events()                      # LINK_LOST goes out under the old numbering
            self.noted_reason = RE["NONE"]           # the restart is the command's doing (I-1)
        result = RES["OK"]
        if f["proto_major"] != self.proto_major or f["proto_minor"] < codec.CONSTANTS["proto_minor_min"]:
            result = RES["ERR_VERSION"]          # protocol 2.1: a brain older than proto_minor_min too
        elif self.alive_low() and not self.envelope_skipped():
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
        return "HELLO_ACK", {
            "seq": seq, "result": result, "proto_major": self.proto_major, "proto_minor": self.proto_minor,
            "fw_major": FW_VERSION[0], "fw_minor": FW_VERSION[1], "fw_patch": FW_VERSION[2],
            "build_flags": flags, "body_type": self.body_type, "identity_status": self.identity_status,
            "body_hw_rev": self.identity["body_hw_rev"], "body_serial": list(self.identity["body_serial"]),
            "limits_crc32": self.limits_crc32, "uptime_ms": self.now & 0xFFFFFFFF,
            "reset_reason": self.reset_reason, "limits_ext_crc32": self.limits_ext_crc32}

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

    def _cmd_get_limits_ext(self, cid, seq, f):
        """Q22 (PROTOCOL.md 9.5): one page of the figures limits_ext_crc32 covers."""
        return "LIMITS_EXT", dict(codec.limits_ext_page(self.L, f["page"]), seq=seq)

    def _cmd_get_safety_limits(self, cid, seq, f):
        return "SAFETY_LIMITS", dict(codec.safety_limits_fields(self.L), seq=seq)

    def _cmd_sim_input(self, cid, seq, f):
        if not self.host_build:                                             # C4
            return RES["ERR_DEV_ONLY"]
        # Review I-11 (integration/PROTOCOL_ISSUES.md), aligned with the firmware host build: the C++ tick
        # reads its inputs first and handles the commands received since the last tick after that, so a
        # SIM_INPUT is first seen by the readings of the tick AFTER the one that handled it. Here frames are
        # handled on receipt, between ticks, so the next tick would see it one tick (5 ms) earlier, and with
        # cliff and depth sampled only every 10 ms that became one 10 ms sample (up to 35 ms in a reaction
        # time, the "known: I-11" entry). The cliff and depth values the sampling reads therefore follow a
        # wire SIM_INPUT one tick later (taken at the start of the next tick, applied at its end). Everything
        # else acts at once, as before (within one 5 ms tick of the firmware, inside every tolerance).
        # set_inputs() called directly (tests) still acts at once on the readings too.
        cliff, depth, stale = list(self._sense_cliff_mm), self._sense_depth_mm, self._sense_stale
        self.set_inputs(f)
        self._sense_cliff_mm, self._sense_depth_mm, self._sense_stale = cliff, depth, stale
        self._sense_pending = True
        return RES["OK"]

    def _apply_staged_sense(self):
        if self._sense_staged:
            self._sense_staged = False
            self._sense_cliff_mm = list(self.sim.cliff_mm)
            self._sense_depth_mm = self.sim.depth_floor_mm
            self._sense_stale = self.sim.cliff_stale

    def set_inputs(self, f: dict | None = None, **kw):
        """What SIM_INPUT does. With keyword arguments only the named inputs change;
        bits may be given by name: set_inputs(bits=["STOP_BUTTON"]). Cliff readings and depth frames
        follow at their next sampling instants (t_ms a multiple of 10, PROTOCOL.md 18 item 4a)."""
        if f is None:
            f = self.sim.as_fields()
            for k, v in kw.items():
                if k == "bits":
                    v = v if isinstance(v, int) else sum(SIMB[n] for n in v)
                    k = "inputs"
                f[k] = v
        self.sim.bits = f["inputs"]
        cl = list(f["cliff_mm"])
        self.sim.cliff_mm = cl + [0] * (N_CLIFF - len(cl))          # a 2.0-style list of four: no side override
        self.sim.depth_floor_mm = f["depth_floor_mm"]
        self.sim.stalled = f.get("stalled", 0)
        self.sim.cliff_stale = f.get("cliff_stale", 0)
        self._sense_cliff_mm, self._sense_depth_mm = list(self.sim.cliff_mm), self.sim.depth_floor_mm
        self._sense_stale = self.sim.cliff_stale
        if (f["battery_mV"], f["battery_pct"]) != (self.sim.battery_mV, self.sim.battery_pct):
            self.battery.set(f["battery_mV"], f["battery_pct"])
        self.sim.battery_mV, self.sim.battery_pct = f["battery_mV"], f["battery_pct"]
        self.sim.servo_temp_C = f["servo_temp_C"]
        self.sim.pitch_err_cdeg, self.sim.roll_err_cdeg = f["pitch_err_cdeg"], f["roll_err_cdeg"]

    # ---- link-level commands

    def _cmd_stop(self, cid, seq, f):
        if self.state not in (ST["FAULT"], ST["ESTOP"]):
            self.abort(0xFF, RE["STOPPED"])
            if self.owned_path:
                self.start_neck_return(NECK_HEAD)     # 8.4: STOP takes the neck back to rest
            self.start_reflex_sit()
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
            if mo.mask & f["mask"] and mo.intent_until is not None and mo.ending is None:
                mo.intent_until = self.now + f["ttl_ms"]
        return RES["OK"]

    def _cmd_halt(self, cid, seq, f):
        for mo in sorted(self.motions, key=lambda x: x.order):
            if mo.mask & f["mask"] and mo.ending is None:
                self.end(mo, mo.mask & f["mask"], RE["HALTED"])   # wheels: a planned stop, MOTION_END at rest
        for r in range(8):
            if (f["mask"] >> r) & 1:
                self.lease_until[r] = 0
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
            self.seg_to = list(self.cmd)
        if cleared & (FLT["STOP_BUTTON"] | FLT["BATTERY_CRITICAL"]) and \
                not self.faults & (FLT["STOP_BUTTON"] | FLT["BATTERY_CRITICAL"]):
            self.rails_on = True                 # core rails on, joints hold where they are, posture SIT
        if cleared:
            self._event("FAULT_CLEARED", RE["NONE"], 0, a=cleared)
        left = f["faults"] & self.faults
        return (RES["ERR_FAULT_ACTIVE"], left) if left else RES["OK"]

    # ---- motion commands: checks C5 to C14, then start

    STANDING_BLOCKS = (INH["HELD"] | INH["TILT"] | INH["SLOPE"] | INH["BACK_TOUCH"] | INH["HATCH_OPEN"]
                       | INH["THERMAL_SIT"] | INH["BATTERY_LOW"] | INH["ON_PAD"])

    def _motion_checks(self, uses: int, leases: int, blocking: int, glide: bool = False,
                       posture_ok=None, flags: int = 0, neck_gesture: bool = False, knock: bool = False,
                       envelope=None, after_c9=None):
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
        if after_c9 is not None:                                             # C9 slope mode, C9a
            refuse = after_c9()
            if refuse:
                return refuse
        missing = leases & ~self.lease_mask
        if missing:                                                          # C10
            return RES["ERR_NO_LEASE"], missing
        busy = uses & self.reflex_mask
        if busy:                                                             # C11
            return RES["ERR_BUSY"], busy
        if knock:                                                            # C12 (host build, 18 item 4a)
            fresh = bool(self.depth_frames) and \
                self.now - self.depth_frames[0][0] < self.S["floor_frame_age_max_ms"]
            ahead = self.depth_eff if fresh else 65535
            if ahead == 65535 or ahead < self.S["knock_surface_min_mm"]:
                return RES["ERR_NO_SURFACE"], ahead
        if neck_gesture and self.estop_wheels:                               # C13
            return RES["ERR_BUSY"], WHEELS
        if envelope is not None and not self.envelope_skipped():             # C14
            v = self._check_envelope(*envelope)
            if v:
                return RES["ERR_OUT_OF_ENVELOPE"], v
        return None

    def _check_envelope(self, mask: int, targets: list) -> int:
        cur = self.envelope_point()
        if codec.envelope_violation(self.S, cur):
            return 1 << BITFIELDS["envelope_violation"]["CURRENT_OUTSIDE"]
        pt = []
        for j in range(5):
            if (mask >> j) & 1:
                pt.append(int(_clamp(targets[j], self.J[j]["min_cdeg"], self.J[j]["max_cdeg"])))
            elif self._owner(j) is not None or (self.neck_rest and (self.neck_rest_mask >> j) & 1):
                pt.append(int(round(self.seg_to[j])))
            else:
                pt.append(cur[j])
        return codec.envelope_violation(self.S, pt)

    def take_over(self, mask: int):
        self.takeover_mask = mask
        for mo in sorted(self.motions, key=lambda x: x.order):
            if mo.mask & mask:
                self.end(mo, mo.mask & mask, RE["SUPERSEDED"])
        self.takeover_mask = 0
        if mask & NECK_HEAD:
            # an accepted command that moves N1 to H3 ends a spine-owned posture (8.4)
            self.owned_posture = 0
            self.owned_path = 0
            self.seq_path.active = False

    def _start(self, motion: Motion, uses: int):
        self.take_over(uses)
        self.motions.append(motion)

    def _cmd_joint_move(self, cid, seq, f):
        mask = f["mask"]
        refuse = self._motion_checks(mask, mask, INH["HELD"], neck_gesture=bool(mask & NECK_HEAD),
                                     envelope=(mask, f["target_cdeg"]) if mask & NECK_HEAD else None)
        if refuse:
            return refuse
        detail = 0
        targets = {}
        for j in range(6):
            if (mask >> j) & 1:
                t = f["target_cdeg"][j]
                c = _clamp(t, self.J[j]["min_cdeg"], self.J[j]["max_cdeg"])
                if c != t:
                    detail |= 1 << j
                targets[j] = float(c)
        self.take_over(mask)
        mo = Motion(self, JOINT, cid, seq, mask, f["ttl_ms"])
        mo.world_hold = bool(f["flags"] & 1)
        mo.phase = 0
        T = self.plan_joints(targets, f["duration_ms"])
        if f["duration_ms"] and T > f["duration_ms"]:
            detail |= 1 << BITFIELDS["clamp_detail_joints"]["DURATION"]
        mo.t_end = self.now + T
        self.motions.append(mo)
        return (RES["OK_CLAMPED"], detail) if detail else RES["OK"]

    def _cmd_dev_hip_move(self, cid, seq, f):
        if not (self.host_build and self.dev_jumper):                        # C4
            return RES["ERR_DEV_ONLY"]
        refuse = self._motion_checks(HW, HW, self.STANDING_BLOCKS, glide=True)
        if refuse:
            return refuse
        h = self.J[6]
        detail = 0
        tl = _clamp(f["left_cdeg"], h["min_cdeg"], h["max_cdeg"])
        tr = _clamp(f["right_cdeg"], h["min_cdeg"], h["max_cdeg"])
        if tl != f["left_cdeg"]:
            detail |= 1 << BITFIELDS["clamp_detail_hips"]["LEFT"]
        if tr != f["right_cdeg"]:
            detail |= 1 << BITFIELDS["clamp_detail_hips"]["RIGHT"]
        need = self.ceil_tick(max(abs(tl - self.cmd[6]), abs(tr - self.cmd[7])) / (self.joint_cap_dps(6) * 100.0)
                              * 1000.0)
        if f["duration_ms"] and need > f["duration_ms"]:
            detail |= 1 << BITFIELDS["clamp_detail_hips"]["DURATION"]
        self.take_over(HW)
        mo = Motion(self, DEV_HIP, cid, seq, HW, f["ttl_ms"])
        mo.phase = PH_POWER
        mo.dev_targets = (float(tl), float(tr), f["duration_ms"])
        self.motions.append(mo)
        self.set_motor_enable(True)
        return (RES["OK_CLAMPED"], detail) if detail else RES["OK"]

    def _cmd_posture(self, cid, seq, f):
        pose = f["pose"]
        own = pose in OWNED_POSES
        if pose in (POSE["STAND"], POSE["TALL"]):
            uses, leases, blocking, glide = HW, HW, self.STANDING_BLOCKS, True
        elif pose == POSE["SIT"]:
            uses, leases, blocking, glide = HW | (NECK_HEAD if self.owned_path else 0), 0, INH["HELD"], False
        else:
            uses, leases, blocking, glide = HW | NECK_HEAD, NECK_HEAD, INH["HELD"], False
        def slope_pose():
            # C9 in slope mode (13.3): a pose outside rules.slope_mode_posture_mask (TALL) is refused
            if self.slope_mode and pose <= POSE["TALL"] and not (self.R["slope_mode_posture_mask"] >> pose) & 1:
                return RES["ERR_POSTURE"], self.posture
            return None
        refuse = self._motion_checks(uses, leases, blocking, glide=glide, flags=f["flags"], neck_gesture=own,
                                     after_c9=slope_pose)
        if refuse:
            return refuse
        if pose != POSE["STAND"]:
            self.retrace_clear()                 # 13.4: a commanded sit, tuck or preen, and TALL
        was_owned = self.owned_path != 0
        if pose == POSE["SIT"] and was_owned:
            uses |= NECK_HEAD
        self.take_over(uses)
        mo = Motion(self, POSTURE_M, cid, seq, uses, f["ttl_ms"], f["flags"])
        mo.pose = pose
        self.motions.append(mo)
        seated = not self.glide or not self.motor_enable
        hips = self.L["poses"]["hips"]
        if pose == POSE["SIT"]:
            mo.intent_until = None               # a change to SIT needs no renewal
            mo.lease_mask = 0
            if was_owned:
                self.start_neck_return(NECK_HEAD)     # back to rest along the line it came by, then sit
                mo.phase = PH_NECK_RETURN
            elif seated:
                mo.phase = PH_DONE
                self.end(mo, mo.mask, RE["DONE"])
            else:
                mo.phase = PH_SIT_BRAKE
        elif own:
            mo.lease_mask = NECK_HEAD
            if seated:
                self._start_owned_path(mo)
            else:
                mo.phase = PH_SIT_BRAKE
        else:
            mo.lease_mask = HW
            mo.hip_target = float(hips["tall_cdeg"] if pose == POSE["TALL"] else hips["stand_cdeg"])
            mo.phase = PH_POWER
            self.set_motor_enable(True)
        return RES["OK"]

    def _owned_pose_cdeg(self, pose: int) -> list:
        key = {POSE["TUCK"]: "pose_tuck_cdeg", POSE["PREEN_LEFT"]: "pose_preen_left_cdeg",
               POSE["PREEN_RIGHT"]: "pose_preen_right_cdeg"}[pose]
        return [float(x) for x in self.S[key]]

    def _start_owned_path(self, mo: Motion):
        mo.phase = PH_OWNED_PATH
        self.path_start(self._owned_pose_cdeg(mo.pose), via_rest=True)
        self.owned_path = mo.pose

    def path_start(self, to: list, via_rest: bool):
        p = self.seq_path
        p.active, p.i, p.points = True, 0, []
        rest = [float(x) for x in self.S["pose_rest_cdeg"]]
        if via_rest and any(abs(self.cmd[j] - rest[j]) > 0.5 for j in range(5)):
            p.points.append(rest)
        p.points.append([float(x) for x in to])
        self.plan_joints(dict(enumerate(p.points[0])))

    def path_step(self) -> bool:
        p = self.seq_path
        if not p.active:
            return True
        if not self.joints_at(range(5)):
            return False
        p.i += 1
        if p.i < len(p.points):
            self.plan_joints(dict(enumerate(p.points[p.i])))
            return False
        p.active = False
        return True

    def travel_postures(self) -> tuple:
        """C9 (revision C): the wheels move only in a posture of rules.travel_posture_mask (STAND)."""
        return tuple(p for p in (PO["SIT"], PO["STAND"], PO["TALL"]) if (self.R["travel_posture_mask"] >> p) & 1)

    def _wheel_checks(self, forward: bool, reverse_or_turn: bool, flags: int, reverse_refused=None):
        blocking = self.STANDING_BLOCKS
        if forward:
            blocking |= INH["CLIFF_BOW"] | INH["BUMPER"]
        if reverse_or_turn:
            blocking |= INH["CLIFF_STERN"]

        def c9a():
            # C9a (13.4): a reverse is a retrace or nothing; detail the allowance in mm
            allow = int(self.retrace_mm)
            if reverse_refused(allow):
                return RES["ERR_REVERSE_NOT_RETRACE"], allow
            return None
        return self._motion_checks(WHEELS, WHEELS, blocking, glide=True, posture_ok=self.travel_postures(),
                                   flags=flags, after_c9=c9a if reverse_refused else None)

    def _cmd_wheel_move(self, cid, seq, f):
        d, turn = f["distance_mm"], f["turn_cdeg"]
        refuse = self._wheel_checks(d > 0, d < 0 or turn != 0, f["flags"],
                                    lambda allow: d < 0 and (turn != 0 or -d > allow))
        if refuse:
            return refuse
        detail = 0
        if d != 0 and f["speed_mm_s"] > self.speed_cap(1.0 if d > 0 else -1.0):
            detail |= 1 << BITFIELDS["clamp_detail_wheels"]["SPEED"]
        if turn != 0 and f["yaw_rate_dps"] > self.yaw_cap_dps():
            detail |= 1 << BITFIELDS["clamp_detail_wheels"]["YAW_RATE"]
        self.take_over(WHEELS)
        mo = Motion(self, WHEEL_MOVE, cid, seq, WHEELS, f["ttl_ms"], f["flags"])
        mo._distance = float(d)
        mo.turn_total = abs(turn) / 100.0 * math.pi / 180.0 * self.half_track      # rim mm
        mo.turn_sign = -1.0 if turn < 0 else 1.0
        mo.dist_total = abs(float(d))
        mo.dist_sign = -1.0 if d < 0 else 1.0
        mo.v_req, mo.yaw_req = float(f["speed_mm_s"]), float(f["yaw_rate_dps"])
        mo.phase = 0 if mo.turn_total > 0 else 1
        self.motions.append(mo)
        self.wmode = "move"
        return (RES["OK_CLAMPED"], detail) if detail else RES["OK"]

    def _cmd_wheel_velocity(self, cid, seq, f):
        v, w = f["v_mm_s"], f["yaw_rate_cdps"] / 100.0
        refuse = self._wheel_checks(v > 0, v < 0 or w != 0, f["flags"],
                                    lambda allow: v < 0 and (w != 0 or allow <= 0))
        if refuse:
            return refuse
        detail = 0
        fcap, ycap = self.speed_cap(1.0), self.yaw_cap_dps()
        if v > 0 and w != 0:                     # arc rule: the arc caps, no boost
            fcap, ycap = min(fcap, self.arc_speed_cap()), min(ycap, self.R["arc_yaw_dps"])
        if (v > 0 and v > fcap) or (v < 0 and -v > self.speed_cap(-1.0)):
            detail |= 1 << BITFIELDS["clamp_detail_wheels"]["SPEED"]
        if abs(w) > ycap:
            detail |= 1 << BITFIELDS["clamp_detail_wheels"]["YAW_RATE"]
        run = self._owner(7)
        if run is not None and run.kind == WHEEL_VEL and run.ending is None:
            # a later frame of the run: new set-point, new intent (while slowing for the travel cap it
            # cannot raise the speed)
            run.v_set, run.w_set, run.flags = float(v), w, f["flags"]
            run.intent_until = self.now + f["ttl_ms"]
        else:
            self.take_over(WHEELS)
            mo = Motion(self, WHEEL_VEL, cid, seq, WHEELS, f["ttl_ms"], f["flags"])
            mo.v_set, mo.w_set = float(v), w
            self.motions.append(mo)
            self.wmode = "vel"
        return (RES["OK_CLAMPED"], detail) if detail else RES["OK"]

    def _cmd_knock(self, cid, seq, f):
        # bench gate (rules.knock_enabled 0): only the host build, or a development build with the jumper
        # (the virtual spine is a development build only in its host build, so the host build decides)
        if not (self.R["knock_enabled"] or self.host_build):
            return RES["ERR_DEV_ONLY"]
        refuse = self._motion_checks(NECK_HEAD, NECK_HEAD, INH["HELD"], posture_ok=(PO["SIT"],),
                                     neck_gesture=True, knock=True)
        if refuse:
            return refuse
        self.take_over(NECK_HEAD)
        mo = Motion(self, KNOCK, cid, seq, NECK_HEAD, f["ttl_ms"])
        mo.taps = f["taps"]
        mo.phase = KN_APPROACH
        self.motions.append(mo)
        to = [float(x) for x in self.S["pose_knock_cdeg"]]
        to[0] -= self.S["knock_approach_cdeg"]
        self.path_start(to, via_rest=True)
        self.owned_path = KNOCK_PATH
        return RES["OK"]

    # ---------------------------------------------------------------- tick

    def tick(self):
        """One control period (firmware Controller::tick, without the frames: those arrive between
        ticks through feed())."""
        self.t += 1
        now = self.now
        # I-11: the cliff and depth values of a SIM_INPUT received before this tick follow at its end
        self._sense_staged, self._sense_pending = self._sense_staged or self._sense_pending, False
        if not self.boot_done:
            if now < self.boot_ms:
                self._apply_staged_sense()
                return
            self._finish_boot()
        self._read_sensors()
        self._safety_early()
        if self.link_up:
            if now - self.hb_ms >= self.M["heartbeat_lost_ms"]:
                self._link_lost("LINK_LOST")
            elif self._p["alive"].update(self.alive_low() and not self.envelope_skipped(), now,
                                         self.L["link"]["brain_alive_low_ms"]):
                self._link_lost("BRAIN_ALIVE_LINE")
        self._depth_step()
        self._safety()
        self._motion_step()
        self._integrate()
        self._read_attitude()
        self._emit_steps()
        self.posture = self.compute_posture()
        self._update_state()
        self.flush_events()
        if self.lights["until_ms"] is not None and now >= self.lights["until_ms"]:
            self.lights = {"pattern": 0, "colour": 0, "brightness_pct": 0, "param": 0, "until_ms": None}
        self._telemetry()
        self._apply_staged_sense()

    def _finish_boot(self):
        self.boot_done = True
        self.rails_on = True                     # T4 from BOOT: core rails on, joints hold
        self.hb_ms = self.last_hw_ms = self.now
        if not self.self_test_ok:
            self.raise_fault(FLT["SELF_TEST"])
        self._read_sensors()
        self.posture = self.compute_posture()
        self._update_state()
        self.flush_events()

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
        sample = self.now % self.S["cliff_sample_period_ms"] == 0
        self.cliff_sampled = sample
        self.cliff_new = 0
        if sample:
            for i, (sx, sy) in enumerate(self.cliff_xy):
                if self._sense_stale & (1 << i):
                    continue                     # protocol 2.1 cliff_stale: it answers, no new reading
                self.cliff_new |= 1 << i
                self.cliff_age_t[i] = self.now
                ov = self._sense_cliff_mm[i]
                if ov:
                    self.cliff_read[i] = ov
                    continue
                if i >= 4:                       # side row: its expected floor (rules.cliff_floor_side_dmm)
                    flat = self._interp_pose(*self.R["cliff_floor_side_dmm"]) / 10.0
                else:
                    flat = (self.cliff_trigger_dmm(i) - self.M["cliff_drop_mm"] * 10) / 10.0
                if not w.on_surface(*self._sensor_world(sx, sy)):
                    flat += w.drop_mm
                self.cliff_read[i] = int(_clamp(round(flat), 1, 254))
            if self._sense_depth_mm == 65535:
                self.depth_eff = 65535
            else:
                ahead = w.floor_ahead(*self._sensor_world(self.depth_x, 0.0), self.heading, 65534.0)
                self.depth_eff = int(min(self._sense_depth_mm, ahead))
            flat_ok = self.depth_eff != 65535 and self.depth_eff >= self.M["floor_confirm_mm"]
            self.depth_frames = [(self.now, flat_ok)] + self.depth_frames[:1]
        near_pad = False
        if w.pad is not None:
            dx, dy = self._sensor_world(self.dock_x, 0.0)
            near_pad = math.hypot(dx - w.pad[0], dy - w.pad[1]) <= self.dock_tol
        # Q8 (revision C): a sensor with no new reading for cliff_stale_ms counts as no floor (R10) and as
        # silent (R23)
        self.cliff_stale_now = 0
        if self.glide and not self.inject.cliff_sensor_silent:
            for i in range(N_CLIFF):
                if self.cliff_age_t[i] is not None and self.now - self.cliff_age_t[i] >= self.R["cliff_stale_ms"]:
                    self.cliff_stale_now |= 1 << i
        self.dock_power = bool(self.sim.bits & SIMB["DOCK_POWER"]) or (near_pad and self.hips_down())
        self._read_attitude()
        self.at_wall = w.wall_x is not None and self._sensor_world(self.bumper_x, 0.0)[0] >= w.wall_x

    def _depth_step(self):
        """Floor confirmation (PROTOCOL.md 8.5; host build 18 item 4a)."""
        n = self.S["floor_frames"]
        ok = len(self.depth_frames) >= n and all(
            good and self.now - t < self.S["floor_frame_age_max_ms"] for t, good in self.depth_frames[:n])
        self.floor_ok = ok and self.glide

    def _read_attitude(self):
        """Ideal plant: the pitch commanded for the pose plus the injected error."""
        self.pitch_read_ref_cdeg = int(round(self.pitch_ref_cdeg()))
        self.pitch_cdeg = self.pitch_read_ref_cdeg + self.sim.pitch_err_cdeg
        self.roll_cdeg = self.sim.roll_err_cdeg

    # ---- reflexes, in the order of PROTOCOL.md 13.2

    def _safety_early(self):
        """R21, BODY_CHANGED, R23, R4, R19, R14: before the link timers and any command."""
        now, b, R = self.now, self.sim.bits, self.L["reflex"]
        if b & SIMB["STOP_BUTTON"]:
            self.raise_fault(FLT["STOP_BUTTON"])
        if b & SIMB["BODY_REMOVED"]:
            self.raise_fault(FLT["BODY_CHANGED"])
        if self.inject.internal_fault:
            self.raise_fault(FLT["INTERNAL"])
        silent = R["servo_silent_fault_ms"]
        if self._p["servo_bus"].update(bool(b & SIMB["SERVO_BUS_SILENT"]) and self.rails_on, now, silent):
            self.raise_fault(FLT["SERVO_BUS"], -1)        # every powered servo: more than one joint (I-7)
        if self._p["wheel_bus"].update(bool(b & SIMB["WHEEL_BUS_SILENT"]) and self.motor_enable
                                       and now - self.motor_enable_since > 500, now, silent):
            self.raise_fault(FLT["WHEEL_BUS"])
        if self._p["imu"].update(self.inject.imu_silent, now, silent):
            self.raise_fault(FLT["IMU"])
        if self._p["cliff_sens"].update(self.glide and (self.inject.cliff_sensor_silent or bool(self.cliff_stale_now)),
                                        now, self.R["cliff_stale_fault_ms"] if self.cliff_stale_now else silent):
            self.raise_fault(FLT["CLIFF_SENSOR"])
        stall = []
        for j in range(8):
            stuck = j in self.inject.blocked_joints and abs(self.cmd[j] - self.meas[j]) > 50.0
            if (self.sim.stalled >> j) & 1:
                # protocol 2.1 SIM_INPUT stalled: the load is at the cap and the joint does not move (R4)
                stuck = self.servo_ok(j) and not (self.limp >> j) & 1
            if self._p_stall[j].update(stuck, now, self.J[j]["stall_ms"]):
                self._p_stall[j].since = None
                stall.append(j)
        if stall:
            for j in stall:
                self.limp |= 1 << j
                self.fault_joints |= 1 << j
            if not self.faults & FLT["SERVO_STALL"]:
                self.raise_fault(FLT["SERVO_STALL"], stall[0] if len(stall) == 1 else -1)
        mV = self.battery.mV
        if self._p["batt_crit"].update(mV <= self.M["battery_rails_off_mV"], now, R["battery_persist_ms"]):
            self.raise_fault(FLT["BATTERY_CRITICAL"])
        # R14 held
        causes = 0
        if self._p["accel"].update(bool(b & SIMB["LOW_ACCELERATION"]), now, self.M["pickup_persist_ms"]):
            causes |= 1
        if b & SIMB["WHEEL_LOAD_GONE"] and self.glide and self.motor_enable and not self.seated_posture:
            causes |= 2
        if b & SIMB["GRIP_LEFT"]:
            causes |= 4
        if b & SIMB["GRIP_RIGHT"]:
            causes |= 8
        any_cond = causes or b & SIMB["LOW_ACCELERATION"]
        if causes and not self.inh_held:
            self.inh_held = True
            stopped = self.abort(0xFF, RE["HELD"])
            if self.rsit is not None:            # a sit in progress waits until the robot is put down
                self.rsit, self.sit_pending = None, True
            self.estop_wheels = False            # wheels off (no torque), nothing left to brake
            self.v_c = self.d_c = 0.0
            self._reflex("HELD", stopped, a=causes)
        elif self.inh_held and self._p["held_clear"].update(not any_cond, now, R["held_clear_ms"]):
            self.inh_held = False
            self._p["held_clear"].since = None
            for j in range(8):                   # joints hold where they are
                self.seg[j] = None
                self.seg_to[j] = self.cmd[j]

    def _safety(self):
        now, b, R = self.now, self.sim.bits, self.L["reflex"]
        prev_thermal = self.thermal_step
        # R10, R11 cliffs (GLIDE only), six sensors in three rows: bow (0, 1), stern (2, 3), side (4, 5).
        # Each sensor is judged on its own readings, two in a row 10 ms apart; a reading is used once, in
        # the tick it arrives. Q8: a stale sensor counts as no floor at once. A side-row trip raises both
        # CLIFF_BOW and CLIFF_STERN (inhibit).
        if self.glide:
            meets = nofloor = 0
            stale = self.cliff_stale_now
            for s in range(N_CLIFF):
                if self.inject.cliff_sensor_silent:
                    self.cliff_n[s] = 0
                    continue
                if (self.cliff_new >> s) & 1:
                    r = self.cliff_read[s]
                    cls = 2 if r == 255 else (1 if r * 10 > self.cliff_trigger_dmm(s) else 0)
                    self.cliff_cls[s] = [cls, self.cliff_cls[s][0]]
                    self.cliff_n[s] = min(2, self.cliff_n[s] + 1)
                    self.cliff_last[s] = r
                if (stale >> s) & 1:
                    meets |= 1 << s
                    nofloor |= 1 << s
                    continue
                c0, c1 = self.cliff_cls[s]
                if self.cliff_n[s] >= self.S["cliff_confirm_readings"] and c0 and c1:
                    meets |= 1 << s
                    if c0 == 2 and c1 == 2:
                        nofloor |= 1 << s
            rows = (ROW_BOW if meets & 0x03 else 0) | (ROW_STERN if meets & 0x0C else 0) | \
                (ROW_SIDE if meets & 0x30 else 0)
            under = lambda s: self.cliff_n[s] >= 1 and self.cliff_cls[s][0] == 0 and not (stale >> s) & 1  # noqa: E731
            keep = 0
            for row, (s0, s1) in ((ROW_BOW, (0, 1)), (ROW_STERN, (2, 3)), (ROW_SIDE, (4, 5))):
                if self.cliff_rows & row and not (under(s0) and under(s1)):
                    keep |= row
            now_rows = rows | keep
            rising = now_rows & ~self.cliff_rows
            self.cliff_rows = now_rows
            if rising:
                in_rising = (0x03 if rising & ROW_BOW else 0) | (0x0C if rising & ROW_STERN else 0) | \
                    (0x30 if rising & ROW_SIDE else 0)
                sens = meets & in_rising
                s_cliff, s_nofloor = sens & ~nofloor, sens & nofloor
                # reason: CLIFF_SIDE when a side sensor trips on a real reading, else CLIFF, else NO_FLOOR
                first = RE["CLIFF_SIDE"] if s_cliff & 0x30 else (RE["CLIFF"] if s_cliff else RE["NO_FLOOR"])
                stopped = 0
                if not self.seated_posture:
                    # Edge reflex by pose (13.5): the wheels move by themselves only standing. Moving
                    # forward and stopped on the bow or side row: back off inside the retrace allowance;
                    # on the stern row while moving: none. Parked: a stern trip alone drives forward; a bow
                    # trip backs off only with the bench-gated no-allowance back-off; a side trip is held.
                    d = self.edge_backoff_dir(self.v_c != 0.0 or self.d_c != 0.0, rising, now_rows)
                    self.edge_dir_last = 0       # a new trip; start_reflex_sit records what it is given (M204)
                    stopped = self.abort(HW, first)
                    self.start_reflex_sit(d)
                    if self.rsit is not None:
                        stopped |= HW
                        self.keep_retrace = True     # 13.4: kept while seated and nothing moves
                # One REFLEX per reason (I-5): a = every sensor meeting it, b = the largest reading
                for sset, why in ((s_cliff & 0x30, RE["CLIFF_SIDE"]), (s_cliff & 0x0F, RE["CLIFF"]),
                                  (s_nofloor, RE["NO_FLOOR"])):
                    if not sset:
                        continue
                    largest = max(255 if (stale >> s) & 1 else self.cliff_last[s]
                                  for s in range(N_CLIFF) if (sset >> s) & 1)
                    self._event("REFLEX", why, stopped if why == first else 0, a=sset, b=largest)
        else:
            self.cliff_rows = 0
        # R12 bumper
        pressed = (b & 3) | (3 if self.at_wall else 0)
        if pressed and not self.inh_bumper:
            run = self._owner(7)
            fwd = run is not None and run.kind in (WHEEL_MOVE, WHEEL_VEL) and \
                (self.v_c > 0 or (run.kind == WHEEL_MOVE and run.distance > 0) or
                 (run.kind == WHEEL_VEL and run.v > 0))
            stopped = self.abort(WHEELS, RE["BUMPER"]) if fwd else 0
            self._reflex("BUMPER", stopped, a=pressed)
        self.inh_bumper = bool(pressed)
        # R13 tilt and R24 slope (neither while held)
        if not self.inh_held and not self.inject.imu_silent:
            # the error against the pose the reading was taken in (SPEC_ISSUES RC-9): when the motors cut, the
            # hips of this ideal plant fold at once, and the pose read later in the tick gave a 7 deg "error" that
            # started slope mode on a level floor (the C++ build does not; integration differential test)
            pe = int(round(self.pitch_cdeg - getattr(self, "pitch_read_ref_cdeg", self.pitch_ref_cdeg())))
            re_ = self.roll_cdeg
            lim = self.M["tilt_limit_cdeg"]
            off = abs(pe) > lim or abs(re_) > lim
            if self._p["tilt"].update(off, now, self.M["tilt_persist_ms"]) and not self.inh_tilt:
                self.inh_tilt = True
                stopped = self.abort(HW, RE["TILT"])
                self.start_reflex_sit()
                if self.rsit is not None:
                    stopped |= HW
                self._reflex("TILT", stopped, a=pe, b=re_)
            elif self.inh_tilt and self._p["tilt_clear"].update(not off, now, R["tilt_clear_ms"]):
                self.inh_tilt = False
            e2 = pe * pe + re_ * re_
            stop2 = self.S["slope_stop_cdeg"] ** 2
            clear2 = self.S["slope_clear_cdeg"] ** 2
            persist = self.S["slope_persist_ms"]
            if self._p["slope"].update(e2 > stop2, now, persist) and not self.inh_slope:
                self.inh_slope = True
                stopped = self.abort(HW, RE["SLOPE"])
                self.start_reflex_sit()
                if self.rsit is not None:
                    stopped |= HW
                self._reflex("SLOPE", stopped, a=pe, b=re_)
            if self._p["slope_clear"].update(e2 < clear2, now, persist) and self.inh_slope:
                self.inh_slope = False
            self._slope_mode_step(pe, re_)
        else:
            self._p["slope"].since = self._p["slope_clear"].since = None
            self.slope_over_since = self.slope_under_since = None
        # Wheel start settle (spec slope_mode.entry_rule): the wait restarts on power-up, a set-down, a
        # body change and every hip move, and while the slope figure is not valid.
        hip_move = self.seg[6] is not None or self.seg[7] is not None or self.rsit is not None
        imu_ok = not self.inject.imu_silent
        if not imu_ok or self.inh_held or hip_move or not self.motor_enable or \
                (self.held_was and not self.inh_held) or self.faults & FLT["BODY_CHANGED"]:
            self.settle_t0 = now
            self.settle_imu_ok = imu_ok and not self.inh_held
        else:
            self.settle_imu_ok = True
        self.held_was = self.inh_held
        self._retrace_step()
        # R15 back touch, R16 hatch
        for bit, attr, reason in ((SIMB["TOUCH_BACK"], "inh_back", "BACK_TOUCH"),
                                  (SIMB["HATCH_OPEN"], "inh_hatch", "HATCH")):
            on = bool(b & bit)
            if on and not getattr(self, attr):
                stopped = self.abort(HW, RE[reason])
                self.start_reflex_sit()
                if self.rsit is not None:
                    stopped |= HW
                self._reflex(reason, stopped)
            setattr(self, attr, on)
        # R18 battery low
        pct, mV = int(round(self.battery.pct)), self.battery.mV
        low = pct <= self.M["battery_dock_only_pct"] or mV <= self.M["battery_sit_mV"]
        persisted = self._p["batt_low"].update(low, now, R["battery_persist_ms"])
        if not self.battery_low and persisted and not self.dock_power:
            self.battery_low = True
            dock = any(mo.flags & MFLAG["DOCK_APPROACH"] and mo.mask & HW and
                       mo.kind in (POSTURE_M, WHEEL_MOVE, WHEEL_VEL) for mo in self.motions)
            stopped = 0
            if not dock:
                stopped = self.abort(HW, RE["BATTERY"])
                self.start_reflex_sit()
                if self.rsit is not None:
                    stopped |= HW
            self._reflex("BATTERY", stopped, a=pct, b=min(mV, 32767))
        elif self.battery_low and ((pct >= R["battery_low_clear_pct"] and mV > self.M["battery_sit_mV"])
                                   or self.dock_power):
            self.battery_low = False
        # R5 thermal ladder (ties: the lowest joint index, I-7)
        j, temp = self.hottest()
        self.hot_joint, self.hot_C = j, temp
        th = [-1000, self.J[j]["temp_slow_C"], self.J[j]["temp_sit_C"], self.J[j]["temp_cut_C"]]
        up = 3 if temp >= th[3] else 2 if temp >= th[2] else 1 if temp >= th[1] else 0
        st = max(self.thermal_step, up)
        while st > 0 and temp < th[st] - R["thermal_hysteresis_C"]:
            st -= 1
        if st >= TH["SIT"] > prev_thermal:
            self.thermal_step = st
            stopped = self.abort(HW, RE["THERMAL"])
            self.start_reflex_sit()
            if self.rsit is not None:
                stopped |= HW
            self._reflex("THERMAL", stopped, a=j, b=int(round(temp)))
        self.thermal_step = st
        if st >= TH["CUT"]:
            t = self.temps()
            cut = [k for k in range(8) if self.joint_present(k) and t[k] >= self.J[k]["temp_cut_C"]
                   and not (self.limp >> k) & 1]
            for k in cut:
                self.limp |= 1 << k
                self.fault_joints |= 1 << k
                self.seg[k] = None
            if cut and not self.faults & FLT["SERVO_OVERTEMP"]:
                self.raise_fault(FLT["SERVO_OVERTEMP"], cut[0] if len(cut) == 1 else -1)
        # R22 idle sit
        if self.glide and self.motor_enable and not self.seated_posture and self.rsit is None and \
                self._owner(6) is None and self._owner(7) is None and not self.sit_pending and \
                now - self.last_hw_ms >= self.M["idle_sit_s"] * 1000:
            self.start_reflex_sit()
            self._reflex("IDLE", HW if self.rsit is not None else 0)
        # R8 intent, R9 lease. A wheel motion already in its planned stop is not ended twice.
        for mo in sorted(self.motions, key=lambda x: x.order):
            if mo not in self.motions or mo.ending is not None:
                continue
            if mo.intent_until is not None and now >= mo.intent_until:
                self._expire(mo, mo.mask, RE["INTENT_EXPIRED"])
                continue
            gone = sum(1 << r for r in range(8) if (mo.mask & mo.lease_mask) >> r & 1
                       and self.lease_until[r] <= now)
            if gone:
                self._expire(mo, gone, RE["LEASE_EXPIRED"])

    def _slope_mode_step(self, pe: int, re_: int):
        """Slope mode (revision C, 13.3): on from the first reading at or over slope_mode_on_cdeg, off once
        under slope_mode_off_cdeg for slope_mode_off_persist_ms. Entering it, a robot in TALL (or rising to
        it) is lowered to STAND."""
        e2 = pe * pe + re_ * re_
        if not self.slope_mode:
            over = e2 >= self.R["slope_mode_on_cdeg"] ** 2
            if over and self.slope_over_since is None:
                self.slope_over_since = self.now
            if not over:
                self.slope_over_since = None
            if over and self.now - self.slope_over_since >= self.R["slope_mode_on_persist_ms"]:
                self.slope_mode = True
                self.slope_under_since = None
                stopped = 0
                pm = self._owner(6)
                rising_tall = pm is not None and pm.kind == POSTURE_M and pm.pose == POSE["TALL"]
                if self.rsit is None and self.glide and self.motor_enable and \
                        (self.posture == PO["TALL"] or rising_tall):
                    stopped = self.abort(HW, RE["SLOPE_MODE"])
                    self.start_reflex_sit(0, lower_only=True)
                    if self.rsit is not None:
                        stopped |= HW
                self._reflex("SLOPE_MODE", stopped, a=pe, b=re_)
        else:
            under = e2 < self.R["slope_mode_off_cdeg"] ** 2
            if under and self.slope_under_since is None:
                self.slope_under_since = self.now
            if not under:
                self.slope_under_since = None
            if under and self.now - self.slope_under_since >= self.R["slope_mode_off_persist_ms"]:
                self.slope_mode = False
                self.slope_over_since = None

    def _retrace_step(self):
        """Retrace allowance (revision C, 13.4): straight forward driving builds it (at most
        retrace_allowance_max_mm) while the heading stays within retrace_heading_tol_cdeg of the heading
        when the run began; reversing uses it up. Cleared by a turn or arc, TALL, a sit (except a cliff
        reflex sit while nothing moves), HELD, MOTOR_ENABLE low, power-up and a body change. The wheel
        speeds are those of the last tick, as the firmware reads its encoders."""
        if not self.glide or self.faults & FLT["BODY_CHANGED"] or self.inh_held:
            self.retrace_clear()
            return
        v, w = self.v_c, 2.0 * self.d_c
        if not self.motor_enable:
            if not self.keep_retrace or v != 0.0 or w != 0.0:
                self.retrace_clear()
            return
        if self.posture == PO["TALL"]:
            self.retrace_clear()
            return
        if self.rsit is not None and not self.keep_retrace and not self.rsit.lower:
            self.retrace_clear()
            return
        pm = self._owner(6)
        if pm is not None and pm.kind == POSTURE_M and pm.pose != POSE["STAND"]:
            self.retrace_clear()
            return
        if self.d_c != 0.0 or (abs(w) > 1.0 and not self.wheel_hold):
            self.retrace_clear()                 # a turn or an arc
            return
        if self.inject.imu_silent:
            self.retrace_clear()
            return
        if self.retrace_ref is None:
            self.retrace_ref = self.heading
        dh = (self.heading - self.retrace_ref + 180.0) % 360.0 - 180.0
        if abs(dh * 100.0) > self.R["retrace_heading_tol_cdeg"]:
            self.retrace_clear()
            return
        if self.wmode not in ("move", "vel", "backoff", "brake"):
            return                               # a wheel hold during a hip move is not travel
        if v > 0:
            self.retrace_mm = min(self.retrace_mm + v * self.dt, float(self.R["retrace_allowance_max_mm"]))
        elif v < 0:
            self.retrace_mm = max(0.0, self.retrace_mm + v * self.dt)

    def _emit_steps(self):
        """THERMAL_STEP and BATTERY_STEP: one each per tick with the step finally reached, after the
        MOTION_END / REFLEX / FAULT_RAISED events and before STATE_CHANGE (PROTOCOL.md 10.3)."""
        if self.thermal_step != self.thermal_reported:
            self.thermal_reported = self.thermal_step
            j = self.hot_joint
            self._event("THERMAL_STEP", RE["THERMAL"], HIPS if j >= 6 else 1 << j, a=self.thermal_step,
                        b=int(round(self.hot_C)))
        step = BA["CRITICAL"] if self.faults & FLT["BATTERY_CRITICAL"] else \
            BA["LOW"] if self.battery_low else BA["NORMAL"]
        if step != self.battery_reported:
            self.battery_reported = step
            self._event("BATTERY_STEP", RE["BATTERY"], 0, a=step, b=min(self.battery.mV, 32767))

    @property
    def battery_step(self) -> int:
        return self.battery_reported

    @property
    def inh_batt(self) -> bool:
        return self.battery_low

    # ---- motions and reflex sequences

    def _step_motion(self, mo: Motion):
        accel, brake_r = float(self.M["wheel_accel_mm_s2"]), self.brake_rate()
        hips = self.L["poses"]["hips"]
        if mo.kind == JOINT:
            if mo.phase == 0 and self.now >= mo.t_end and self.joints_at(j for j in range(6) if (mo.mask >> j) & 1):
                if mo.world_hold:
                    others = mo.mask & ~0x1C
                    if others:
                        self.end(mo, others, RE["DONE"])
                    mo.phase = 1
                    mo.hold_ref = (self.heading, self.pitch_cdeg, self.roll_cdeg, self.cmd[2], self.cmd[3],
                                   self.cmd[4])
                else:
                    self.end(mo, mo.mask, RE["DONE"])
            elif mo.phase == 1 and not self.inject.imu_silent:
                # steady gaze: cancel the body's turn, pitch and roll with H1, H2, H3
                h, p, r, j2, j3, j4 = mo.hold_ref
                dh = (self.heading - h + 180.0) % 360.0 - 180.0
                for j, want in ((2, j2 - dh * 100.0), (3, j3 - (self.pitch_cdeg - p)), (4, j4 - (self.roll_cdeg - r))):
                    if (mo.mask >> j) & 1:
                        self.drive_joint(j, want)
        elif mo.kind in (POSTURE_M, DEV_HIP):
            if mo.phase == PH_POWER:
                self.set_motor_enable(True)
                if self.motor_enable and self.now - self.motor_enable_since >= self.motor_settle_ms \
                        and not self.bus_silent():
                    if self.v_c != 0.0 or self.d_c != 0.0:
                        # firmware P-13 (proposal Q6): the hips wait until the wheels are at rest; a
                        # posture that took the wheels over brakes (planned stop) first
                        if self.wmode != "brake":
                            self.brake(PLANNED)
                        mo.phase_t = self.now
                    elif mo.kind == POSTURE_M:
                        mo.phase = PH_MOVE
                        rate = self.S["hip_pose_rate_cdps"] * self.slow_factor()
                        self.plan_joints({6: mo.hip_target, 7: mo.hip_target}, 0, rate)
                    else:
                        mo.phase = PH_MOVE
                        tl, tr, dur = mo.dev_targets
                        self.plan_joints({6: tl, 7: tr}, dur)
                elif self.now - mo.phase_t > 500:
                    self.raise_fault(FLT["SERVO_BUS"] if self.sim.bits & SIMB["SERVO_BUS_SILENT"]
                                     else FLT["WHEEL_BUS"])
            elif mo.phase == PH_MOVE:
                arrived = self.hips_at(mo.hip_target) if mo.kind == POSTURE_M else self.joints_at((6, 7))
                if arrived:
                    mo.phase = PH_DONE
                    self.end(mo, mo.mask, RE["DONE"])
            elif mo.phase == PH_NECK_RETURN:
                if not self.neck_rest and not self.neck_rest_pending:
                    if not self.glide or not self.motor_enable:
                        mo.phase = PH_DONE
                        self.end(mo, mo.mask, RE["DONE"])
                    else:
                        mo.phase = PH_SIT_BRAKE
            if mo.phase == PH_SIT_BRAKE:
                if self.wmode != "idle":
                    self.brake(PLANNED)
                if self.v_c == 0.0 and self.d_c == 0.0:
                    mo.phase = PH_SIT_HIPS
                    rate = self.S["hip_pose_rate_cdps"] * self.slow_factor()
                    sit = float(hips["sit_cdeg"])
                    T = self.plan_joints({6: sit, 7: sit}, 0, rate)
                    mo.t_end = self.now + T + self.R["sit_arrive_margin_ms"]     # Q2, firmware kPhSitHips
            elif mo.phase == PH_SIT_HIPS:
                if self.hips_at(float(hips["sit_cdeg"])):
                    arrived = self._sit_arrived(float(hips["sit_cdeg"]), mo.t_end)
                    if arrived == "seated":
                        mo.phase, mo.phase_t = PH_SIT_MOTORS, self.now
                    elif arrived == "late":
                        # Q2: the fault ends this motion; the reflex sit takes over and waits the same way
                        self.raise_fault(FLT["SERVO_STALL"], self.hip_lagging(), limp=False)
                        return
            elif mo.phase == PH_SIT_MOTORS:
                if self.now - mo.phase_t >= self.L["reflex"]["motor_enable_off_after_sit_ms"]:
                    self.set_motor_enable(False)
                    if mo.pose in OWNED_POSES:
                        self._start_owned_path(mo)
                    else:
                        mo.phase = PH_DONE            # I-2: the sit ends in the tick MOTOR_ENABLE goes low
                        self.end(mo, mo.mask, RE["DONE"])
            elif mo.phase == PH_OWNED_PATH:
                if self.path_step():
                    mo.phase = PH_DONE
                    self.owned_posture = mo.pose
                    self.end(mo, mo.mask, RE["DONE"])
        elif mo.kind == WHEEL_MOVE:
            if mo.ending is not None:
                return
            if not getattr(mo, "started", False) or (self.v_c == 0.0 and self.d_c == 0.0):
                if self.settling():              # wheel start settle (revision C)
                    self.ramp_wheels(0.0, 0.0, brake_r)
                    return
                mo.started = True
            if mo.phase == 0:                    # turn in place
                if self.v_c != 0.0:              # take over from a wheel motion still running
                    self.ramp_wheels(0.0, self.d_c, brake_r)
                    return
                if self.d_c * mo.turn_sign < 0:  # turning the other way: stop the turn first, never
                    self.ramp_wheels(0.0, 0.0, brake_r)      # faster than wheel_brake_mm_s2 (8.1)
                    return                       # (FIRMWARE_FINDINGS.md F-1: the C++ flips at once)
                ycap = self.yaw_rim_cap(min(mo.yaw_req, self.yaw_cap_dps()))   # whole mm/s down, as the firmware (SPEC_ISSUES RC-8)
                nx = _trap_next(abs(self.d_c), ycap, accel, brake_r, mo.turn_total - mo.s_done, self.dt)
                self.d_c, self.v_c = mo.turn_sign * nx, 0.0
                mo.s_done += nx * self.dt
                if mo.s_done >= mo.turn_total - 1e-6 and nx == 0:
                    mo.phase, mo.s_done = 1, 0.0
            elif mo.phase == 1:                  # straight
                if self.v_c * mo.dist_sign < 0:  # moving the other way: stop first
                    self.ramp_wheels(0.0, self.d_c, brake_r)
                    return
                if self.d_c != 0.0:              # a turn still running: brake it out first, holding (and
                    self.ramp_wheels(self.v_c, 0.0, brake_r)     # counting) the straight speed, so that no
                    mo.s_done += abs(self.v_c) * self.dt         # wheel slows faster than the brake rate or
                    return                       # speeds up faster than wheel_accel (8.1, 8.5)
                vcap = min(mo.v_req, self.speed_cap(mo.dist_sign))
                cur = abs(self.v_c)
                nx = _trap_next(cur, vcap, accel, brake_r, mo.dist_total - mo.s_done, self.dt)
                self.v_c = mo.dist_sign * nx
                mo.s_done += nx * self.dt
                if mo.s_done >= mo.dist_total - 1e-6 and nx == 0:
                    mo.phase = 2
                    self.wmode = "idle"
                    self.end(mo, mo.mask, RE["DONE"])
        elif mo.kind == WHEEL_VEL:
            if mo.ending is not None:
                return
            if not getattr(mo, "started", False) or (self.v_c == 0.0 and self.d_c == 0.0):
                if self.settling():              # wheel start settle (revision C)
                    self.ramp_wheels(0.0, 0.0, brake_r)
                    return
                mo.started = True
            cap_mm = float(self.M["travel_per_command_mm"])
            if not mo.capping:
                # I-4: start slowing when the path plus the distance needed to stop at wheel_accel
                # reaches the cap (two ticks of margin for the discrete steps)
                v = abs(self.v_c)
                stop_mm = v * v / (2.0 * accel) + 2.0 * v * self.dt
                if mo.path + stop_mm >= cap_mm:
                    mo.capping, mo.cap_reason = True, RE["TRAVEL_CAP"]
                # 13.4: a reverse run ends, slowing, where the retrace allowance runs out
                if not mo.capping and mo.v_set < 0 and self.v_c < 0 and self.retrace_mm <= stop_mm:
                    mo.capping, mo.cap_reason = True, RE["RETRACE_LIMIT"]
            if mo.capping:
                self.ramp_wheels(0.0, 0.0, accel)
                if self.v_c == 0.0 and self.d_c == 0.0:
                    self.wmode = "idle"
                    self.end(mo, mo.mask, getattr(mo, "cap_reason", RE["TRAVEL_CAP"]))   # R7 at rest; leases stay
                return
            vmax, vmin = self.speed_cap(1.0), -self.speed_cap(-1.0)
            dmax = self.yaw_rim_cap(self.yaw_cap_dps())   # whole mm/s down, as the firmware (SPEC_ISSUES RC-8)
            tv = _clamp(mo.v_set, vmin, vmax)
            td = _clamp(math.radians(mo.w_set) * self.half_track, -dmax, dmax)
            if tv < 0:
                td = 0.0                         # no reversing arcs (C9a; rules.reverse_yaw_dps 0)
            # arc rule: also while the body still moves forward under a spin frame (v 0), so the turn stays at the
            # arc cap until the forward speed is gone (firmware C-12, SPEC_ISSUES RC-7; integration lane 2026-12-16)
            if (tv > 0 or self.v_c > 0) and td != 0:
                tv, td = self.arc_limit(tv, td)
                vmax, dmax = self.arc_speed_cap(), self.yaw_rim_cap(self.R["arc_yaw_dps"])
            over = self.v_c > vmax + 0.01 or self.v_c < vmin - 0.01 or abs(self.d_c) > dmax + 0.01
            self.ramp_wheels(tv, td, brake_r if over else accel)
        elif mo.kind == KNOCK:
            self._step_knock(mo)

    def _step_knock(self, mo: Motion):
        S = self.S
        n1_max = float(S["env_n1_max_cdeg"])
        approach_n1 = float(S["pose_knock_cdeg"][0] - S["knock_approach_cdeg"])
        slow = S["knock_approach_dps"] * 100.0

        def lift():
            self.knock_soft = False
            self.plan_joints({0: approach_n1})      # at the normal cap, with the normal torque cap
            mo.taps_done += 1
            mo.phase = KN_LIFT

        def final_approach():
            self.knock_soft = True                   # N1 torque cap knock_n1_torque_permille
            self.plan_joints({0: n1_max}, 0, slow)
            mo.phase = KN_FINAL

        if mo.phase == KN_APPROACH:
            if self.path_step():
                final_approach()
        elif mo.phase == KN_FINAL:
            # contact: N1 lags its command by knock_contact_lag_cdeg; the host build's ideal plant never
            # lags, so contact is taken when the command reaches the knock pose (section 18 item 4)
            contact = self.cmd[0] - self.meas[0] >= S["knock_contact_lag_cdeg"]
            if self.host_build and self.cmd[0] >= S["pose_knock_cdeg"][0] - 0.5:
                contact = True
            if contact:
                mo.contacts += 1
                to = min(int(round(self.cmd[0])) + S["knock_press_cdeg"], n1_max)
                self.plan_joints({0: to}, 0, slow)
                mo.phase = KN_PRESS
            elif self.cmd[0] >= n1_max - 0.5:
                mo.missed = True                     # 73 deg with no contact: no further taps
                lift()
        elif mo.phase == KN_PRESS:
            if self.joints_at((0,)):
                lift()
        elif mo.phase == KN_LIFT:
            if self.joints_at((0,)):
                if mo.taps_done < mo.taps and not mo.missed:
                    final_approach()
                else:
                    self.path_start([float(x) for x in S["pose_rest_cdeg"]], via_rest=False)
                    mo.phase = KN_RETURN
        elif mo.phase == KN_RETURN:
            if self.path_step():
                self.owned_path = 0
                self.end(mo, mo.mask, RE["DONE"])

    def _step_reflex_sit(self):
        rs = self.rsit
        if rs is None:
            if self.sit_pending and not self.inh_held:
                self.sit_pending = False
                self.start_reflex_sit()
            return
        if not self.motor_enable:
            self.rsit = None
            return
        if self.inh_held:
            return                                   # hips hold; the sit waits
        accel, brake_r = float(self.M["wheel_accel_mm_s2"]), self.brake_rate()
        if rs.phase == "brake":
            if self.wmode not in ("brake", "idle"):
                self.brake(EMERGENCY)
            if self.v_c == 0.0 and self.d_c == 0.0:
                rs.phase = "backoff" if rs.backoff_dir else "hips"
        if rs.phase == "backoff":
            self.wmode = "backoff"
            rem = rs.backoff_max - rs.moved
            # reversing: the bow or side row triggered; forward: the stern row. Stop as soon as the triggered
            # rows read floor or another row triggers (13.5).
            trig, other = (ROW_BOW | ROW_SIDE, ROW_STERN) if rs.backoff_dir < 0 else (ROW_STERN, ROW_BOW | ROW_SIDE)
            if not self.cliff_rows & trig or self.cliff_rows & other:
                rem = 0.0
            # firmware P-17: the reverse cap in force (halved at thermal SLOW), as the output guard
            vcap = self.speed_cap(-1.0) if rs.backoff_dir < 0 else min(self.speed_cap(-1.0), self.speed_cap(1.0))
            nx = _trap_next(abs(self.v_c), vcap, accel, brake_r, rem, self.dt)
            self.ramp_wheels(rs.backoff_dir * nx, 0.0, brake_r if rem <= 0 else accel)
            rs.moved += abs(self.v_c) * self.dt
            if rem <= 0 and self.v_c == 0.0:
                rs.phase = "hips"
                self.wmode = "idle"
            else:
                return
        if rs.phase == "hips":
            sit = float(self.L["poses"]["hips"]["sit_cdeg"])
            target = rs.lower_to if rs.lower else sit
            if not rs.planned:
                self.wmode = "idle" if self.wmode == "backoff" else self.wmode
                if rs.lower:                         # slope mode: to STAND at the posture rate (13.3)
                    T = self.plan_joints({6: target, 7: target}, 0,
                                         self.S["hip_pose_rate_cdps"] * self.slow_factor())
                else:
                    T = self.plan_joints({6: sit, 7: sit}, 0, self.S["hip_reflex_sit_dps"] * 100.0)
                rs.planned_at = self.now + T
                rs.deadline, rs.late = rs.planned_at + self.R["sit_arrive_margin_ms"], False      # Q2
                rs.prog_ref, rs.prog_t = (self.meas[6], self.meas[7]), self.now
                rs.planned = True
                return
            if rs.lower:
                if self.hips_at(target) and (self.hips_measured_at(target) or self.now >= rs.deadline):
                    self.rsit = None                 # lowered to STAND: the robot stands
                return
            # Q2 (spec posture.sit_done_rule): MOTOR_ENABLE goes low at the latest, never before the deadline,
            # when a hip moved under 1 deg in sit_no_progress_ms, a hip went limp, or sit_give_up_ms after the
            # planned arrival.
            if any(abs(self.meas[6 + k] - rs.prog_ref[k]) >= SIT_PROGRESS_CDEG for k in (0, 1)):
                rs.prog_ref, rs.prog_t = (self.meas[6], self.meas[7]), self.now
            past = self.now >= rs.deadline
            give_up = past and (self.now - rs.prog_t >= self.R["sit_no_progress_ms"] or self.limp & HIPS or
                                self.now >= rs.planned_at + self.R["sit_give_up_ms"])
            if self.hips_at(sit):
                # Q2 (firmware P-02): seated only when the hips are measured at the sit angle; past the
                # deadline SERVO_STALL for the lagging hip (once) and the hips stay powered; if a hip servo
                # does not answer, past the deadline the command is all there is to go by
                arrived = self._sit_arrived(sit, rs.deadline)
                if arrived == "seated":
                    rs.phase, rs.t = "motor_off", self.now
                    return
                elif arrived == "late" and not rs.late:
                    rs.late = True
                    self.raise_fault(FLT["SERVO_STALL"], self.hip_lagging(), limp=False)
            if give_up and self.rsit is not None:
                self.set_motor_enable(False)         # rests unpowered where the hips stopped
                self.rsit = None
        elif rs.phase == "motor_off":
            if self.now - rs.t >= self.L["reflex"]["motor_enable_off_after_sit_ms"]:
                # step 3 is part of the sit: HIPS and WHEELS stay busy, posture TRANSITION, until here (I-2)
                self.set_motor_enable(False)
                self.rsit = None

    def _motion_step(self):
        now = self.now
        for mo in sorted(self.motions, key=lambda x: x.order):
            if mo in self.motions and not self.inh_held:
                self._step_motion(mo)
        self._step_reflex_sit()
        if self.neck_rest_pending and not self.inh_held:
            self.neck_rest_pending = False
            msk, self.neck_rest_pending_mask = self.neck_rest_pending_mask, 0
            if msk:
                self.start_neck_return(msk)
        if self.neck_rest and not self.inh_held and \
                self.joints_at(j for j in range(6) if (self.neck_rest_mask >> j) & 1):
            self.neck_rest = False
            if self.neck_rest_mask & NECK_HEAD == NECK_HEAD:
                self.owned_path = 0
            self.neck_rest_mask = 0
        if self.inh_held and self.neck_rest:
            self.neck_rest = False
            self.neck_rest_pending = True
            self.neck_rest_pending_mask |= self.neck_rest_mask
            self.neck_rest_mask = 0
        prev = list(self.cmd[:5])
        self._step_joints()
        self._envelope_guard(prev)
        if self.wmode == "backoff" and self.rsit is None:
            self.brake(EMERGENCY)
        self._step_wheels()
        if self._owner(6) is not None or self._owner(7) is not None or self.rsit is not None:
            self.last_hw_ms = now

    def _envelope_guard(self, prev: list):
        """PROTOCOL.md 8.12: if the next commanded point would leave the envelope, every JOINT_MOVE
        running on N1..H3 ends (OUT_OF_ENVELOPE, oldest first) and those joints hold the last point."""
        if self.envelope_skipped() or self.owned_path or self.neck_rest or self.seq_path.active:
            return
        if not any(mo.kind == JOINT and mo.mask & NECK_HEAD for mo in self.motions):
            return
        if not codec.envelope_violation(self.S, self.envelope_point()):
            return
        for j in range(5):
            self.cmd[j] = prev[j]
            self.seg[j] = None
            self.seg_to[j] = prev[j]
        for mo in sorted(self.motions, key=lambda x: x.order):
            if mo.kind == JOINT and mo.mask & NECK_HEAD and mo in self.motions:
                self.end(mo, mo.mask, RE["OUT_OF_ENVELOPE"])

    def _step_wheels(self):
        brake_r = self.brake_rate()
        if self.inh_held or not self.motor_enable or not self.glide:
            self.v_c = self.d_c = 0.0
            if self.wmode not in ("move", "vel"):
                self.wmode = "idle"
        elif self.wmode in ("idle", "brake"):
            a = brake_r
            if self.wmode == "brake" and self.stop_kind == PLANNED:
                # the deceleration rises in a straight line from 0 to the brake rate over 200 ms
                # (a command is taken in the tick before the first braking tick, so the first tick of the
                # ramp has el = one tick, as in the firmware, where the command and the first braking
                # step share a tick)
                el = max(self.tick_ms, self.now - self.stop_t0)
                a = brake_r * min(1.0, el / self.S["planned_stop_ramp_ms"])
            elif self.wmode == "brake" and self.stop_kind == SLOWING:
                a = float(self.M["wheel_accel_mm_s2"])
            self.ramp_wheels(0.0, 0.0, a)
            if self.v_c == 0.0 and self.d_c == 0.0:
                self.wmode = "idle"

    def _finish_planned_stops(self):
        if self.v_c == 0.0 and self.d_c == 0.0:
            for mo in sorted(self.motions, key=lambda x: x.order):
                if mo.ending is not None:
                    self._finish_wheels(mo)
        # an emergency stop lasts until the wheels are at rest, including the cliff back-off (8.1)
        if self.estop_wheels and self.v_c == 0.0 and self.d_c == 0.0 and self.wmode != "backoff" and \
                not (self.rsit is not None and self.rsit.phase in ("brake", "backoff")):
            self.estop_wheels = False
        if not self.motor_enable or self.inh_held:
            self.estop_wheels = self.estop_wheels and (self.v_c != 0.0 or self.d_c != 0.0)

    # ---- plant

    def _integrate(self):
        dt = self.dt
        if not self.motor_enable or self.inh_held or not self.glide:
            self.v_c = self.d_c = 0.0
        v = self.v_c
        w = math.degrees(self.d_c / self.half_track)
        if self.at_wall and v > 0 and math.cos(math.radians(self.heading)) > 0:
            v = 0.0                                  # pressed against the wall
        if self.inject.wheel_slip:
            v, w = 0.0, 0.0
        for mo in self.motions:
            if mo.kind in (WHEEL_MOVE, WHEEL_VEL):
                mo.meas_dist += v * dt
                mo.meas_heading += w * dt
                mo.path += abs(v) * dt
        self.v_body, self.w_body = v, w
        self.heading = (self.heading + w * dt + 180.0) % 360.0 - 180.0
        self.odom_x += v * math.cos(math.radians(self.heading)) * dt
        self.odom_y += v * math.sin(math.radians(self.heading)) * dt
        for j in range(8):
            if j not in self.inject.blocked_joints and not (self.sim.stalled >> j) & 1:
                if j >= 6 and self.inject.hip_rate_cdps > 0:
                    step = self.inject.hip_rate_cdps * dt
                    self.meas[j] += _clamp(self.cmd[j] - self.meas[j], -step, step)
                else:
                    self.meas[j] = self.cmd[j]
        self._finish_planned_stops()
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
        if not self.boot_done:
            new = ST["BOOT"]
        elif self.faults & FLT["STOP_BUTTON"]:
            new = ST["ESTOP"]
        elif self.faults:
            new = ST["FAULT"]
        elif self.inh_held:
            new = ST["HELD"]
        elif not self.link_up:
            new = ST["SAFE_SIT"]
        elif self.dock_power and self.seated_posture:
            new = ST["DOCKED"]
        elif self.active_mask:
            new = ST["MOVING"]
        else:
            new = ST["READY"]
        if new != self.state:
            old, self.state = self.state, new
            # I-1: the highest-priority cause noted since the last computation; a command gives NONE
            self._event("STATE_CHANGE", self.noted_reason, 0, a=old, b=new)
        self.noted_reason = RE["NONE"]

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
                "cliff_mm": list(self.cliff_read) if self.glide else [255] * N_CLIFF,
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
        if self.host_build and k % max(1, 10 // self.tick_ms) == 0:
            self._unsolicited("SIM_STATUS", self.sim_status_fields())     # Q24: host build, every 10 ms

    def torque_caps(self) -> list[int]:
        """The torque cap each servo is given now (firmware output_guard)."""
        out = []
        for j in range(8):
            tc = self.J[j]["torque_cap_permille"]
            if j >= 6 and self.hip_vel < -0.5:
                tc = self.J[j]["torque_cap_retract_permille"]          # hips retracting
            if self.inh_held and j < 2:
                tc = self.L["reflex"]["neck_soft_torque_permille"]               # R14: neck soft
            if self.knock_soft and j == 0 and tc > self.S["knock_n1_torque_permille"]:
                tc = self.S["knock_n1_torque_permille"]                # 8.7: final approach and press
            out.append(min(1000, tc))
        return out

    def sim_status_fields(self) -> dict:
        """SIM_STATUS (protocol 2.1, host build): what the simulated hardware cannot read back."""
        left = 0
        if self.lights["until_ms"] is not None:
            left = int(_clamp(self.lights["until_ms"] - self.now, 0, 60000))
        k = STOPK["NONE"]
        if self.faults & FLT["STOP_BUTTON"]:
            k = STOPK["POWER_CUT"]
        elif self.wmode in ("brake", "backoff") or self.estop_wheels:
            k = {EMERGENCY: STOPK["EMERGENCY"], PLANNED: STOPK["PLANNED"], SLOWING: STOPK["SLOWING"]}[self.stop_kind]
        brake = 0
        if k == STOPK["EMERGENCY"]:
            brake = int(self.brake_rate())
        elif k == STOPK["PLANNED"]:
            el = (self.now - self.stop_t0 + self.tick_ms) / self.S["planned_stop_ramp_ms"]
            brake = int(self.brake_rate() * min(1.0, el))
        elif k == STOPK["SLOWING"]:
            brake = int(self.M["wheel_accel_mm_s2"])
        flags = 0
        if self.slope_mode:
            flags |= SSF["SLOPE_MODE"]
        if self.retrace_mm >= 1.0:
            flags |= SSF["RETRACE_ACTIVE"]
        if self.wmode == "backoff":
            flags |= SSF["BACKOFF"]
        if self.wheel_hold:
            flags |= SSF["WHEEL_HOLD"]
        if self.settling():
            flags |= SSF["SETTLE"]
        return {"t_ms": self.now & 0xFFFFFFFF, "torque_cap_permille": self.torque_caps(),
                "current_cap_mA": [self.J[j]["current_cap_mA"] for j in range(8)],
                "light_pattern": self.lights["pattern"], "light_colour": self.lights["colour"],
                "light_brightness_pct": self.lights["brightness_pct"], "light_param": self.lights["param"],
                "light_ms_left": left, "stop_kind": k, "brake_mm_s2": brake, "flags": flags,
                "retrace_allowance_mm": int(_clamp(int(self.retrace_mm), 0, 200))}
