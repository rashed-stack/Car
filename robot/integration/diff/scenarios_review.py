"""Scenarios added by the review fixes of 2026-12-04 (findings I-5 and B25).

The differential test used to be blind to the telemetry rates (a SENSORS stream at 5 Hz passed 71 of
71) and compared no joint speeds. These scenarios run on both controllers like the others and carry
their own `checks`, which run_diff.py applies to each side on its own. Every summary now also carries
the peak speed of every joint and the STATE and SENSORS periods, checked per side in run_diff.py.

Not testable over this link (proposal Q24 in review/mind/SPEC_CHANGES_PROPOSED.md): R4 stall (SIM_INPUT
has no way to hold a servo at its cap) and the knock N1 torque cap S23 (no message reports the torque
cap in force). The firmware's own ctest covers both (stall_goes_limp_and_latches, revb_knock_profile).
"""
from __future__ import annotations

import asyncio

from harness.scen import NA, NECK_HEAD, Keeper, connect, wait_ev

from scenarios import scenario
from scenarios_revb import JOINTS, REST, Checks, env, evs, states

T1_MASK = 0x20
CAP = {j["id"]: j["speed_cap_dps"] for j in JOINTS}


def _arrival_ms(c, start, joint, target, tol=60):
    """Controller-clock time from the first STATE after frame `start` to the first STATE with the joint
    within `tol` cdeg of `target`."""
    st = [r.f for r in states(c, start)]
    if not st:
        return None
    for f in st:
        p = f["joint_pos_cdeg"][joint]
        if p != NA and abs(p - target) <= tol:
            return f["t_ms"] - st[0]["t_ms"]
    return None


@scenario("r_telemetry_rates", "S16 STATE 100 Hz, SENSORS 10 Hz (review I-5)")
async def telemetry_rates(c):
    ck = Checks()
    await connect(c)
    i = len(c.frames)
    await asyncio.sleep(2.5)
    st = [r.f["t_ms"] for r in c.frames[i:] if r.name == "STATE"]
    se = [r.f["t_ms"] for r in c.frames[i:] if r.name == "SENSORS"]
    span_st = (st[-1] - st[0]) if len(st) > 1 else 0
    span_se = (se[-1] - se[0]) if len(se) > 1 else 0
    st_hz = round((len(st) - 1) * 1000.0 / span_st, 1) if span_st else 0
    se_hz = round((len(se) - 1) * 1000.0 / span_se, 1) if span_se else 0
    # 10.2: STATE every state_period_ms (10), SENSORS every sensors_period_ms (100), on the controller clock
    ck("S16 SENSORS at 10 Hz (9.5 to 10.5 over 2.5 s)", 9.5 <= se_hz <= 10.5)
    ck("S16 STATE at 100 Hz (95 to 105 over 2.5 s)", 95 <= st_hz <= 105)
    ck("S16 SENSORS counter goes up by one per frame",
       all((b["seq"] - a["seq"]) & 0xFF == 1 for a, b in zip(
           [r.f for r in c.frames[i:] if r.name == "SENSORS"], [r.f for r in c.frames[i:] if r.name == "SENSORS"][1:])))
    return {"sensors_hz": se_hz, "state_hz": st_hz, "checks": ck}


@scenario("r_joint_speed_caps", "R1 soft range clamp, R2 joint speed caps (review I-5, B25)")
async def joint_speed_caps(c):
    """H1 to 90 deg, H3 to 15 deg and the tail T1 past its soft range, each asked with duration 0 (as
    fast as allowed). R2 caps each joint's speed: H1 300, H3 240, T1 400 deg/s. Each move must take at
    least distance / cap, and the tail must stop at its soft limit (R1)."""
    ck = Checks()
    await connect(c)
    await c.cmd("LEASE", mask=NECK_HEAD | T1_MASK, lease_ms=2000)
    k = Keeper(c, NECK_HEAD | T1_MASK)          # RENEW every 100 ms (intent TTL 250 ms), LEASE every 1 s
    out = {}
    plan = [("H1", 2, 0x04, 9000), ("H3", 4, 0x10, 1500), ("T1", 5, T1_MASK, 4000)]
    for name, j, m, target in plan:
        tgt = [0] * 6
        tgt[j] = target
        point = list(REST)
        if j < 5:
            point[j] = target
            ck(f"plan: {name} target inside the 8.12 envelope", env(point) == 0)
        soft = max(JOINTS[j]["min_cdeg"], min(JOINTS[j]["max_cdeg"], target))
        i = len(c.frames)
        c.mark(f"move_{name}")
        r = await c.cmd("JOINT_MOVE", mask=m, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=tgt)
        e = await wait_ev(c, "MOTION_END", start=i, timeout=2)
        await asyncio.sleep(0.05)
        start_pos = next((f.f["joint_pos_cdeg"][j] for f in states(c, i)), None)
        dist = abs(soft - (start_pos if start_pos not in (None, NA) else 0))
        need_ms = dist / 100.0 / CAP[name] * 1000.0
        got_ms = _arrival_ms(c, i, j, soft)
        end_pos = c.last_state["joint_pos_cdeg"][j]
        ck(f"R2 {name} took at least distance / cap ({need_ms:.0f} ms less one STATE period)",
           got_ms is not None and got_ms >= need_ms - 20)
        ck(f"R1 {name} ends inside its soft range", JOINTS[j]["min_cdeg"] <= end_pos <= JOINTS[j]["max_cdeg"])
        ck(f"{name} reaches the (clamped) target", abs(end_pos - soft) <= 60)
        out[name] = {"ack": r, "end_reason": e["reason"] if e else None, "end_cdeg": end_pos,
                     "arrival_ms": got_ms}
    # back to rest, then one move with a stated duration slower than the cap: the cap must not bind
    i = len(c.frames)
    await c.cmd("JOINT_MOVE", mask=0x04 | 0x10 | T1_MASK, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0] * 6)
    await wait_ev(c, "MOTION_END", start=i, timeout=2)
    await asyncio.sleep(0.05)
    i = len(c.frames)
    await c.cmd("JOINT_MOVE", mask=0x04, flags=0, duration_ms=600, ttl_ms=250, target_cdeg=[0, 0, 3000, 0, 0, 0])
    await wait_ev(c, "MOTION_END", start=i, timeout=2)
    slow_ms = _arrival_ms(c, i, 2, 3000)
    ck("H1 30 deg asked in 600 ms takes about 600 ms (not the cap's 100 ms)", slow_ms is not None and 520 <= slow_ms <= 700)
    out["h1_600ms_arrival_ms"] = slow_ms
    await asyncio.sleep(0.1)
    k.cancel()
    out["checks"] = ck
    return out
