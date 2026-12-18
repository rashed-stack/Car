"""Helpers for scripted scenarios over the raw client, and the summary each run is reduced to."""
from __future__ import annotations

import asyncio

from .rig import ENUM_NAMES, RawClient, bits

POSE = {"SIT": 0, "STAND": 1, "TALL": 2, "TUCK": 3}
HIPS_WHEELS = 0xC0
WHEELS = 0x80
HIPS = 0x40
NECK_HEAD = 0x1F          # N1 N2 H1 H2 H3
NA = 32767


def ev_name(f):
    return ENUM_NAMES["event"].get(f["event"], f"EV{f['event']}")


def reason_name(f):
    return ENUM_NAMES["reason"].get(f["reason"], f"R{f['reason']}")


async def wait_ev(c: RawClient, event: str, reason: str | None = None, start: int | None = None,
                  timeout: float = 3.0):
    """Wait for an EVENT (optionally with a reason) at or after frame index `start`."""
    if start is not None:
        for r in c.frames[start:]:
            if r.name == "EVENT" and ev_name(r.f) == event and (reason is None or reason_name(r.f) == reason):
                return r.f
    res = await c.wait_for(lambda n, f: n == "EVENT" and ev_name(f) == event
                           and (reason is None or reason_name(f) == reason), timeout)
    return res[1] if res else None


async def wait_state(c: RawClient, pred, timeout: float = 3.0):
    res = await c.wait_for(lambda n, f: n == "STATE" and pred(f), timeout)
    return res[1] if res else None


class Keeper:
    """What bodyd's local behaviour does while it watches a motion: RENEW every 100 ms and LEASE
    every 1000 ms. Its acknowledgements are not part of the compared record."""

    def __init__(self, c: RawClient, renew_mask: int, lease_mask: int | None = None,
                 renew: bool = True, lease: bool = True):
        self.c, self.renew_mask, self.lease_mask = c, renew_mask, lease_mask or renew_mask
        self.renew, self.lease = renew, lease
        self.task = asyncio.get_running_loop().create_task(self._run())

    async def _run(self):
        n = 0
        try:
            while True:
                await asyncio.sleep(0.1)
                n += 1
                if self.renew:
                    await self.c.send("RENEW", quiet=True, mask=self.renew_mask, ttl_ms=250)
                if self.lease and n % 10 == 0:
                    await self.c.send("LEASE", quiet=True, mask=self.lease_mask, lease_ms=2000)
        except (asyncio.CancelledError, ConnectionError):
            pass

    def cancel(self):
        self.task.cancel()


async def connect(c: RawClient):
    await c.open()
    h = await c.hello()
    await asyncio.sleep(0.1)          # let the first telemetry arrive before the script starts
    return h


async def stand(c: RawClient, pose: str = "STAND", flags: int = 0) -> Keeper:
    await c.cmd("LEASE", mask=HIPS_WHEELS, lease_ms=2000)
    k = Keeper(c, HIPS_WHEELS)
    i = len(c.frames)
    await c.cmd("POSTURE", pose=POSE[pose], flags=flags, ttl_ms=250)
    await wait_ev(c, "MOTION_END", start=i, timeout=3)
    await asyncio.sleep(0.05)
    return k


_MOTION = __import__("json").load(open(__import__("os").path.join(
    __import__("os").path.dirname(__file__), "..", "..", "protocol", "limits.json")))["motion"]
FWD_MM_S = _MOTION["wheel_speed_fwd_mm_s"]          # read from limits.json (revision C: 150)
YAW_DPS = _MOTION["yaw_rate_dps"]                   # read from limits.json (revision C: 50)


async def go(c: RawClient, distance_mm: int, turn_cdeg: int = 0, speed: int | None = None, yaw: int | None = None,
             flags: int = 0, ttl: int = 250):
    """WHEEL_MOVE; the speed and turn rate default to the caps in limits.json (they were 200 and 65, revision B)."""
    speed = FWD_MM_S if speed is None else speed
    yaw = YAW_DPS if yaw is None else yaw
    return await c.cmd("WHEEL_MOVE", distance_mm=distance_mm, turn_cdeg=turn_cdeg, speed_mm_s=speed,
                       yaw_rate_dps=yaw, flags=flags, ttl_ms=ttl)


# ------------------------------------------------------------------------------- summary

def _dedup(seq):
    out = []
    for x in seq:
        if not out or out[-1] != x:
            out.append(x)
    return out


HALF_TRACK_MM = __import__("json").load(open(__import__("os").path.join(
    __import__("os").path.dirname(__file__), "..", "..", "protocol", "limits.json")))["bodies"]["glide"]["track_um"] / 2000.0


def wheel_rates(states: list[dict]) -> dict:
    """Worst wheel-rim speed changes seen in STATE (100 Hz, controller clock).

    Rim speed of each wheel = v -/+ yaw * half track. Returns the largest slowing and the largest
    speeding-up of either rim in mm/s2 (a sign change counts as slowing: at most one STATE period
    holds both parts), the peak |v| in mm/s and the peak |yaw| in deg/s. The rounding of the integer
    mm/s in STATE is allowed for by `slack_mm_s` per step in the checks, not here."""
    import math
    worst_dec, worst_acc, at_dec = 0.0, 0.0, None
    vmax = max((abs(s["wheel_v_mm_s"]) for s in states), default=0)
    ymax = max((abs(s["wheel_yaw_cdps"]) for s in states), default=0) / 100.0
    for p, q in zip(states, states[1:]):
        dt = (q["t_ms"] - p["t_ms"]) / 1000.0
        if dt <= 0:
            continue
        # The brake rule (8.1) is about deceleration the spine commands. With the wheels unpowered it
        # does not apply: HELD (R14 lifts the wheels and switches them off), ESTOP (the button opens
        # the motor rail in hardware), MOTOR_ENABLE low, or a WHEEL_BUS fault.
        if q["state"] in (4, 7) or q["joint_pos_cdeg"][6] == NA or q["faults"] & (1 << 4):
            continue
        for sgn in (-1, 1):
            a = p["wheel_v_mm_s"] + sgn * math.radians(p["wheel_yaw_cdps"] / 100.0) * HALF_TRACK_MM
            b = q["wheel_v_mm_s"] + sgn * math.radians(q["wheel_yaw_cdps"] / 100.0) * HALF_TRACK_MM
            step = abs(b - a) - 2.0            # 1 mm/s rounding on each STATE value
            if step <= 0:
                continue
            rate = step / dt
            if a * b < 0 or abs(b) < abs(a):
                if rate > worst_dec:
                    worst_dec, at_dec = rate, q["t_ms"]
            else:
                worst_acc = max(worst_acc, rate)
    return {"max_slowing_mm_s2": round(worst_dec), "max_speedup_mm_s2": round(worst_acc),
            "at_t_ms": at_dec, "peak_v_mm_s": vmax, "peak_yaw_dps": round(ymax, 2)}


JOINT_IDS = ("N1", "N2", "H1", "H2", "H3", "T1", "HL", "HR")


def joint_rates(states: list[dict]) -> dict:
    """Peak speed of each joint seen in STATE (controller clock), in deg/s, for the per-side check of
    the joint speed caps R2 (review B25, I-5). A step is counted only when both frames report the joint
    (not NA) and the clock moved; 1 cdeg of rounding on each STATE value is allowed for here."""
    peak = {j: 0.0 for j in JOINT_IDS}
    at = {j: None for j in JOINT_IDS}
    for p, q in zip(states, states[1:]):
        dt = (q["t_ms"] - p["t_ms"]) / 1000.0
        if dt <= 0:
            continue
        for i, j in enumerate(JOINT_IDS):
            if i >= len(q["joint_pos_cdeg"]):
                break
            a, b = p["joint_pos_cdeg"][i], q["joint_pos_cdeg"][i]
            if a == NA or b == NA:
                continue
            v = max(0.0, abs(b - a) - 2) / 100.0 / dt
            if v > peak[j]:
                peak[j], at[j] = v, q["t_ms"]
    return {"peak_dps": {j: round(v, 1) for j, v in peak.items()}, "at_t_ms": at}


def summarize(c: RawClient, extra: dict | None = None) -> dict:
    st = c.states()
    events = []
    for r in c.events():
        f = r.f
        name = ev_name(f)
        a, b = f["a"], f["b"]
        if name == "STATE_CHANGE":
            a, b = ENUM_NAMES["state"].get(a, a), ENUM_NAMES["state"].get(b, b)
        events.append({"event": name, "reason": reason_name(f), "mask": f["mask"], "cmd_id": f["cmd_id"],
                       "a": a, "b": b, "t_ms": f["t_ms"]})
    out = {
        "acks": [(a[1], a[2], a[3]) for a in c.acks],
        "events": events,
        # from STATE_CHANGE events: every transition is reported, however short (10.3, S15)
        "state_seq": [f"{e['a']}>{e['b']}" for e in events if e["event"] == "STATE_CHANGE"],
        "state_change_reasons": [e["reason"] for e in events if e["event"] == "STATE_CHANGE"],
        "posture_seq": _dedup(ENUM_NAMES["posture"].get(s["posture"]) for s in st),
        "inhibit_seq": _dedup("+".join(bits("inhibit", s["inhibit"])) or "-" for s in st),
        "fault_seq": _dedup("+".join(bits("faults", s["faults"])) or "-" for s in st),
        "final": None,
        "reactions": {},
    }
    # odometry that came from the hip-swing wheel compensation (posture TRANSITION at a crawl):
    # the C++ core drives the wheels while the hips swing and its plant integrates that
    drift = 0.0
    for p, q in zip(st, st[1:]):
        if q["posture"] == 4 and abs(q["wheel_v_mm_s"]) <= 30:
            drift += q["odom_x_mm"] - p["odom_x_mm"]
    if st:
        s = st[-1]
        out["final"] = {"state": ENUM_NAMES["state"].get(s["state"]),
                        "posture": ENUM_NAMES["posture"].get(s["posture"]),
                        "x_mm": s["odom_x_mm"], "y_mm": s["odom_y_mm"],
                        "heading_cdeg": s["odom_heading_cdeg"],
                        "motor_enable": s["joint_pos_cdeg"][6] != NA,
                        # where every joint ended (review B25): compared between the two sides
                        "joints_cdeg": list(s["joint_pos_cdeg"]),
                        # a joint still moving when the script ended is not compared (real-time runs end
                        # at slightly different points of a move): settled = same value in the last 5 STATE
                        "joints_settled": [len({f["joint_pos_cdeg"][i] for f in st[-5:]}) == 1
                                           for i in range(len(s["joint_pos_cdeg"]))],
                        "posture_drift_x_mm": round(drift)}
    # reaction times on the controller's clock, from each mark
    walls = sorted(m[0] for m in c.marks)
    for wall, label, t_mark in c.marks:
        if t_mark is None:
            continue
        rx = {}
        # an event is timed from the latest stimulus before it: events after the next mark belong to that
        # mark (timing them from an earlier one measures the test script's own pacing, not the controller)
        until = next((w for w in walls if w > wall), float("inf"))
        for r in c.events():
            if r.t < wall or r.t >= until:
                continue
            key = f"{ev_name(r.f)}:{reason_name(r.f)}"
            rx.setdefault(key, r.f["t_ms"] - t_mark)
        before = [r.f for r in c.frames if r.name == "STATE" and r.t < wall]
        v_mark = before[-1]["wheel_v_mm_s"] if before else 0
        # wheels really turning at the mark: the last few mm/s of a finished move's ramp-down are not a reaction
        moving = abs(v_mark) > 30
        up = bool(before) and before[-1]["joint_pos_cdeg"][6] != NA      # motors on at the mark
        for r in c.frames:
            if r.name != "STATE" or r.t < wall:
                continue
            f = r.f
            # stopped, or reversing (a back-off can pass through zero between two STATE frames)
            if moving and f["wheel_v_mm_s"] * v_mark <= 0 and "wheels_zero" not in rx:
                rx["wheels_zero"] = f["t_ms"] - t_mark
            if f["joint_pos_cdeg"][6] != NA:
                up = True
            if up and f["posture"] == 0 and f["joint_pos_cdeg"][6] == NA and "seated_motor_off" not in rx:
                rx["seated_motor_off"] = f["t_ms"] - t_mark
        out["reactions"][label] = rx
    out["sensor_marks"] = sorted(c.sensor_marks)
    out["wheel_rates"] = wheel_rates(st)
    out["joint_rates"] = joint_rates(st)
    # telemetry periods (S16): the median gap between frames on the controller's own clock, so a link
    # loss (telemetry stops, R17) does not change it
    import statistics
    for name, key in (("STATE", "state_period_ms"), ("SENSORS", "sensors_period_ms")):
        ts = [r.f["t_ms"] for r in c.frames if r.name == name]
        gaps = [b - a for a, b in zip(ts, ts[1:]) if b > a]
        out[key] = statistics.median(gaps) if len(gaps) >= 3 else None
    if extra:
        out["obs"] = extra
    return out
