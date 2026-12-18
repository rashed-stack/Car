"""Revision B scenarios for the differential test (protocol 2.0).

Each scenario runs unchanged on the Python virtual controller and on the C++ host build, like the
44 in scenarios.py. In addition, each one returns `checks`: named conditions taken from the text of
PROTOCOL.md (section numbers in the names). run_diff.py reports a failed check on either side as a
protocol deviation, so these scenarios test both controllers against the protocol, not only against
each other.

Groups:
- b_*  : new revision B behaviour (envelope, slope, two-reading cliff, no floor, yaw cap, knock
         profile, spine-owned postures, floor confirmation, braking, stop-button latch).
- i<n>_: the rulings on I-1 to I-8 (PROTOCOL.md section 19).
"""
from __future__ import annotations

import asyncio
import math
import os
import sys

from harness.rig import ROBOT, codec
from harness.scen import HIPS_WHEELS, NA, NECK_HEAD, POSE, WHEELS, Keeper, connect, go, stand, wait_ev

from scenarios import FWD, LIMITS, MAJOR, MINOR, MOTION, REV, SAFETY, TOP, YAW, scenario

sys.path.insert(0, os.path.join(ROBOT, "protocol"))
import ref_codec  # noqa: E402  (the protocol's reference codec: envelope_violation is the reference)

POSE["PREEN_LEFT"], POSE["PREEN_RIGHT"] = 6, 7
REST = SAFETY["pose_rest_cdeg"]
EV = {k: v for k, v in codec.ENUMS["event"].items()}
RS = {k: v for k, v in codec.ENUMS["reason"].items()}
INH = {k: 1 << v for k, v in codec.BITFIELDS["inhibit"].items()}
ENV_BITS = {k: 1 << v for k, v in codec.BITFIELDS["envelope_violation"].items()}
BRAKE = MOTION["wheel_brake_mm_s2"]
NECK_T1 = NECK_HEAD | 0x20


class Checks(dict):
    def __call__(self, name, cond):
        self[name] = bool(cond)
        return bool(cond)


def evs(c, start=0, event=None, reason=None):
    out = []
    for r in c.frames[start:]:
        if r.name != "EVENT":
            continue
        if event is not None and r.f["event"] != EV[event]:
            continue
        if reason is not None and r.f["reason"] != RS[reason]:
            continue
        out.append(r)
    return out


def states(c, start=0):
    return [r for r in c.frames[start:] if r.name == "STATE"]


def neck(st):
    return st["joint_pos_cdeg"][:5]


def env(point):
    return ref_codec.envelope_violation(SAFETY, point)


JOINTS = __import__("json").load(open(os.path.join(ROBOT, "protocol", "limits.json")))["joints"]


def h2_edge(h1, h3):
    """The highest H2 inside the envelope at this H1 and H3 (PROTOCOL.md 8.12, figures from limits.json)."""
    return (1000 * SAFETY["env_h2_max_base_cdeg"] - SAFETY["env_h2_per_abs_h1_permille"] * abs(h1)
            - SAFETY["env_h2_per_abs_h3_permille"] * abs(h3)) // 1000


_VEC = __import__("json").load(open(os.path.join(ROBOT, "protocol", "vectors.json")))["vectors"]
GUARD_H2 = next(st["fields"]["target_cdeg"][3] for v in _VEC if v["name"] == "scn_b_envelope_guard_stops_two_motions"
                for st in v["steps"] if st.get("send") == "JOINT_MOVE")


def clamp_soft(j, v):
    return max(JOINTS[j]["min_cdeg"], min(JOINTS[j]["max_cdeg"], v))


# ------------------------------------------------------------------ envelope (8.12, C14)

@scenario("b_envelope_refusals", "8.12 C14, ERR_OUT_OF_ENVELOPE, ref_codec")
async def b_envelope_refusals(c):
    ck = Checks()
    await connect(c)
    await c.cmd("LEASE", mask=NECK_HEAD, lease_ms=2000)
    k = Keeper(c, NECK_HEAD)
    i0 = len(c.frames)
    res = {}
    # (label, mask, target[6]); the other envelope joints stay at the rest pose
    tries = [
        ("n2_80", 0x02, [0, 8000, 0, 0, 0, 0]),
        ("h1_90_h2_20", 0x0C, [0, 0, 9000, 2000, 0, 0]),
        ("n1_60_n2_55_sum", 0x03, [6000, 5500, 0, 0, 0, 0]),
        ("h3_19", 0x10, [0, 0, 0, 0, 1900, 0]),
        ("h1_001_h2_33", 0x0C, [0, 0, 1, 3300, 0, 0]),
        ("n1_74", 0x01, [7400, 0, 0, 0, 0, 0]),
    ]
    for label, m, tgt in tries:
        # C14: clamp to the soft range first, then test the clamped point (8.3 rule 1, 8.12)
        point = [clamp_soft(j, tgt[j]) if m >> j & 1 else REST[j] for j in range(5)]
        clamped = any(m >> j & 1 and clamp_soft(j, tgt[j]) != tgt[j] for j in range(5))
        want = env(point)
        i = len(c.frames)
        r = await c.cmd("JOINT_MOVE", mask=m, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=tgt)
        res[label] = r
        if want:
            ck(f"8.12 {label}: refused with the reference violation bits {want}", r == ("ERR_OUT_OF_ENVELOPE", want))
        else:
            ck(f"8.12 {label}: clamped into the soft range, then inside: accepted",
               r[0] == ("OK_CLAMPED" if clamped else "OK"))
            await wait_ev(c, "MOTION_END", start=i, timeout=2)
            back = [REST[j] if m >> j & 1 and j < 2 else 0 for j in range(6)]
            await c.cmd("JOINT_MOVE", mask=m, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=back)
            await asyncio.sleep(0.6)
    # inside: H1 90 with H2 at the H2 limit there, then H2 0.01 deg under the band with H1 0. Read from limits.json
    # (revision C: 11.00 and 28.99 deg; they were 15.00 and 32.99 at revision B, labels h1_90_h2_15 and h2_3299)
    for label, m, tgt, back in (("h1_90_h2_at_its_limit", 0x0C, [0, 0, 9000, h2_edge(9000, 0), 0, 0], [0, 0, 0, 0, 0, 0]),
                                ("h2_band_less_001", 0x08, [0, 0, 0, h2_edge(0, 0) - 1, 0, 0], [0, 0, 0, 0, 0, 0])):
        i = len(c.frames)
        r = await c.cmd("JOINT_MOVE", mask=m, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=tgt)
        res[label] = r
        ck(f"8.12 {label}: inside, accepted", r[0] == "OK")
        e = await wait_ev(c, "MOTION_END", start=i, timeout=2)
        ck(f"8.12 {label}: ends DONE", e is not None and e["reason"] == RS["DONE"])
        await c.cmd("JOINT_MOVE", mask=m, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=back)
        await asyncio.sleep(0.5)
    k.cancel()
    outside = [s.f["t_ms"] for s in states(c, i0) if env(neck(s.f))]
    ck("8.12 every STATE neck point inside the envelope", not outside)
    return {"acks": res, "checks": ck}


@scenario("b_envelope_guard", "8.12 per-tick guard, OUT_OF_ENVELOPE (23)")
async def b_envelope_guard(c):
    """Two moves that each end inside but together would leave the envelope (protocol scenario
    scn_b_envelope_guard_stops_two_motions)."""
    ck = Checks()
    await connect(c)
    await c.cmd("LEASE", mask=0x1C, lease_ms=2000)
    i = len(c.frames)
    # the start pitch of the protocol vector (revision C: 4 deg under the band, 25.00 deg; it was 30.00 at revision B)
    await c.cmd("JOINT_MOVE", mask=0x08, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0, 0, 0, GUARD_H2, 0, 0])
    await wait_ev(c, "MOTION_END", start=i, timeout=1)
    k = Keeper(c, 0x1C)
    i = len(c.frames)
    r1 = await c.cmd("JOINT_MOVE", mask=0x08, flags=0, duration_ms=2000, ttl_ms=250, target_cdeg=[0, 0, 0, 0, 0, 0])
    await asyncio.sleep(0.02)
    c.mark("h1_fast")
    r2 = await c.cmd("JOINT_MOVE", mask=0x04, flags=0, duration_ms=300, ttl_ms=250, target_cdeg=[0, 0, 9000, 0, 0, 0])
    await asyncio.sleep(0.6)
    k.cancel()
    ends = [(e.f["mask"], e.f["reason"]) for e in evs(c, i, "MOTION_END")]
    ck("8.12 H2 move accepted", r1[0] == "OK")
    ck("8.12 H1 move accepted (its end point is inside)", r2[0] == "OK")
    ck("8.12 guard ends both moves with OUT_OF_ENVELOPE",
       sorted(ends) == [(0x04, RS["OUT_OF_ENVELOPE"]), (0x08, RS["OUT_OF_ENVELOPE"])])
    ck("8.12 every STATE neck point inside the envelope", all(env(neck(s.f)) == 0 for s in states(c, i)))
    last = c.last_state["joint_pos_cdeg"]
    # held at the H2_HIGH edge, within one tick of H1's motion (300 deg/s x 5 ms = 1.5 deg -> 0.3 deg of H2)
    h2max = ref_codec.envelope_h2_max_cdeg(SAFETY, last[2], last[4]) if hasattr(ref_codec, "envelope_h2_max_cdeg") \
        else (1000 * SAFETY["env_h2_max_base_cdeg"] - SAFETY["env_h2_per_abs_h1_permille"] * abs(last[2])
              - SAFETY["env_h2_per_abs_h3_permille"] * abs(last[4])) // 1000
    ck("8.12 held inside, at most 0.6 deg below the H2 edge", 0 <= h2max - last[3] <= 60)
    return {"ends": ends, "checks": ck}


# ------------------------------------------------------------------ spine-owned postures (8.4)

async def _owned(c, pose_name, from_stand):
    ck = Checks()
    await connect(c)
    if from_stand:
        k = await stand(c)
        k.cancel()
    await c.cmd("LEASE", mask=NECK_T1 | HIPS_WHEELS, lease_ms=2000)
    k = Keeper(c, NECK_HEAD | HIPS_WHEELS, NECK_T1 | HIPS_WHEELS)
    c.mark("posture")
    i = len(c.frames)
    r = await c.cmd("POSTURE", pose=POSE[pose_name], flags=0, ttl_ms=250)
    e = await wait_ev(c, "MOTION_END", start=i, timeout=4)
    await asyncio.sleep(0.1)
    k.cancel()
    pose = SAFETY[f"pose_{pose_name.lower()}_cdeg"]
    st = c.last_state
    ck("8.4 POSTURE accepted", r[0] == "OK")
    ck("8.4 MOTION_END DONE with a = the pose", e is not None and e["reason"] == RS["DONE"] and e["a"] == POSE[pose_name])
    ck("8.4 posture reported", st["posture"] == POSE[pose_name])
    ck("8.4 neck and head at the pose", all(abs(st["joint_pos_cdeg"][j] - pose[j]) <= 5 for j in range(5)))
    ck("8.4 seated with motors off first", st["joint_pos_cdeg"][6] == NA)
    path = [neck(s.f) for s in states(c, i)]
    # 8.4: rest -> pose in one straight line: every point on the segment rest..pose (within 0.6 deg)
    def off_line(p):
        d = [pose[j] - REST[j] for j in range(5)]
        L = math.sqrt(sum(x * x for x in d))
        v = [p[j] - REST[j] for j in range(5)]
        t = max(0.0, min(1.0, sum(v[j] * d[j] for j in range(5)) / (L * L)))
        return math.sqrt(sum((v[j] - t * d[j]) ** 2 for j in range(5)))
    worst = max((off_line(p) for p in path), default=0)
    ck("8.4 rest -> pose along the straight line", worst <= 60)
    jm = await c.cmd("JOINT_MOVE", mask=0x04, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0, 0, 1000, 0, 0, 0])
    ck("8.4/8.12 JOINT_MOVE on the neck refused CURRENT_OUTSIDE",
       jm == ("ERR_OUT_OF_ENVELOPE", ENV_BITS["CURRENT_OUTSIDE"]))
    t1 = await c.cmd("JOINT_MOVE", mask=0x20, flags=0, duration_ms=200, ttl_ms=250, target_cdeg=[0, 0, 0, 0, 0, 1000])
    ck("8.4 JOINT_MOVE on T1 alone accepted", t1[0] == "OK")
    await asyncio.sleep(0.4)
    ck("8.4 posture kept after a T1 move", c.last_state["posture"] == POSE[pose_name])
    return ck, i, {"posture": r, "jm_neck": jm, "jm_tail": t1, "worst_off_line_cdeg": round(worst)}


@scenario("b_preen_left_then_sit", "8.4 PREEN_LEFT, SIT back along the line")
async def b_preen_left(c):
    ck, i, obs = await _owned(c, "PREEN_LEFT", from_stand=False)
    c.mark("sit")
    j = len(c.frames)
    await c.cmd("HALT", mask=0xFF)                                   # SIT needs no lease (11.2)
    r = await c.cmd("POSTURE", pose=POSE["SIT"], flags=0, ttl_ms=250)
    e = await wait_ev(c, "MOTION_END", start=j + 1, timeout=3)
    await asyncio.sleep(0.1)
    st = c.last_state
    ck("8.4 SIT without a lease accepted", r[0] == "OK")
    ck("8.4 SIT ends DONE a = SIT", e is not None and e["reason"] == RS["DONE"] and e["a"] == 0)
    ck("8.4 neck back at rest", all(abs(st["joint_pos_cdeg"][j] - REST[j]) <= 5 for j in range(5)))
    await c.cmd("LEASE", mask=NECK_HEAD, lease_ms=2000)
    jm = await c.cmd("JOINT_MOVE", mask=0x04, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0, 0, 1000, 0, 0, 0])
    ck("8.4 JOINT_MOVE accepted again at rest", jm[0] == "OK")
    await asyncio.sleep(0.3)
    obs.update({"sit": r, "jm_after": jm, "checks": ck})
    return obs


@scenario("b_preen_right_from_stand_link_lost", "8.4 PREEN_RIGHT from stand; R17 returns to rest")
async def b_preen_right(c):
    ck, i, obs = await _owned(c, "PREEN_RIGHT", from_stand=True)
    c.stop_heartbeat()
    c.mark_last_heartbeat("hb_stopped")
    await asyncio.sleep(1.0)
    polls = []
    for _ in range(3):
        r = await c.send("GET_STATUS", quiet=True)
        polls.append(r[1]["posture"] if r else None)
    ll = [e.f for e in evs(c, i, "LINK_LOST")]
    ck("R17 LINK_LOST sent", len(ll) == 1)
    ck("R17 posture no longer PREEN_RIGHT", polls[-1] is not None and polls[-1] != POSE["PREEN_RIGHT"])
    # telemetry stops with the link (10.3); say HELLO again and read where the neck is
    h = await c.hello()
    await asyncio.sleep(0.1)
    st = c.last_state
    ck("R17 link back after HELLO", h is not None and h["result"] == 0)
    ck("R17 neck back at rest (13.2: the line it came by)",
       st is not None and all(abs(st["joint_pos_cdeg"][j] - REST[j]) <= 5 for j in range(5)))
    obs.update({"status_posture_after": polls, "checks": ck})
    return obs


# ------------------------------------------------------------------ slope (R24)

@scenario("b_slope_rule", "R24 SLOPE: 7 deg for 500 ms, clears under 6 deg for 500 ms")
async def b_slope(c):
    ck = Checks()
    await connect(c)
    k = await stand(c)
    k.cancel()
    i = len(c.frames)
    await c.sim(pitch_err_cdeg=SAFETY["slope_stop_cdeg"] - 10)        # just under the rule: no R24 stop
    await asyncio.sleep(0.8)
    # revision C: slope mode starts at slope_mode_on_cdeg (2 deg), so REFLEX SLOPE_MODE comes once here; the
    # rule of this scenario is R24 (was "no reflex" at revision B, when nothing reacted under 7 deg)
    ck("R24 6.9 deg for 800 ms: no REFLEX SLOPE", not evs(c, i, "REFLEX", "SLOPE"))
    ck("revision C: one REFLEX SLOPE_MODE", len(evs(c, i, "REFLEX", "SLOPE_MODE")) == 1)
    await c.sim(pitch_err_cdeg=800)
    await asyncio.sleep(0.3)
    await c.sim(pitch_err_cdeg=0)                                    # 300 ms: under the 500 ms persistence
    await asyncio.sleep(0.3)
    ck("R24 8 deg for 300 ms: no REFLEX SLOPE", not evs(c, i, "REFLEX", "SLOPE"))
    c.mark("slope_8deg")
    j = len(c.frames)
    await c.sim(pitch_err_cdeg=800)
    await asyncio.sleep(1.5)                                         # 500 ms + reflex sit 524 + 200 ms
    rf = evs(c, j, "REFLEX", "SLOPE")
    ck("R24 8 deg: one REFLEX SLOPE, a = the slope", len(rf) == 1 and rf[0].f["a"] == 800)
    ck("R24 seated with motors off", c.last_state["posture"] == 0 and c.last_state["joint_pos_cdeg"][6] == NA)
    await c.sim(pitch_err_cdeg=650)                                  # between 6 and 7: stays latched
    await asyncio.sleep(0.8)
    await c.cmd("LEASE", mask=HIPS_WHEELS, lease_ms=2000)
    r1 = await c.cmd("POSTURE", pose=POSE["STAND"], flags=0, ttl_ms=250)
    ck("R24 6.5 deg: STAND refused ERR_INHIBIT SLOPE", r1 == ("ERR_INHIBIT", INH["SLOPE"]))
    c.mark("level")
    await c.sim(pitch_err_cdeg=0)
    await asyncio.sleep(0.7)
    ck("R24 clears after 500 ms under 6 deg", not c.last_state["inhibit"] & INH["SLOPE"])
    k = Keeper(c, HIPS_WHEELS)
    j = len(c.frames)
    r2 = await c.cmd("POSTURE", pose=POSE["STAND"], flags=0, ttl_ms=250)
    await wait_ev(c, "MOTION_END", start=j, timeout=2)
    k.cancel()
    ck("R24 STAND accepted after it cleared", r2[0] == "OK")
    ck("R24 no TILT reflex at these angles", not evs(c, i, "REFLEX", "TILT"))
    return {"stand_at_6_5": r1, "stand_level": r2, "checks": ck}


@scenario("b_slope_while_driving", "R24 while moving: stop, sit; travel refused")
async def b_slope_drive(c):
    ck = Checks()
    await connect(c)
    k = await stand(c)
    i = len(c.frames)
    await go(c, 800, speed=FWD)
    await asyncio.sleep(0.6)
    c.mark("slope")
    await c.sim(roll_err_cdeg=900)                                   # sideways slope
    e = await wait_ev(c, "MOTION_END", start=i, timeout=1.5)
    await asyncio.sleep(1.4)
    k.cancel()
    ck("R24 move ends with SLOPE", e is not None and e["reason"] == RS["SLOPE"])
    await c.cmd("LEASE", mask=HIPS_WHEELS, lease_ms=2000)
    r = await go(c, 100)
    ck("R24 travel refused while SLOPE is set", r[0] in ("ERR_INHIBIT", "ERR_POSTURE"))
    await c.sim()
    await asyncio.sleep(0.6)
    return {"go_on_slope": r, "checks": ck}


# ------------------------------------------------------------------ cliff timing (R10, 13.2, 18 4a)

@scenario("b_cliff_two_readings", "R10 two readings 10 ms apart; single-reading glitch ignored")
async def b_cliff_two(c):
    ck = Checks()
    await connect(c)
    k = await stand(c)
    k.cancel()
    i = len(c.frames)
    base = {"inputs": 0, "cliff_mm": [0, 0, 0, 0, 0, 0], "depth_floor_mm": 1000, "battery_mV": 11800,
            "battery_pct": 76, "servo_temp_C": 30, "pitch_err_cdeg": 0, "roll_err_cdeg": 0, "stalled": 0, "cliff_stale": 0}
    for n in range(5):                     # a cliff for about 3 ms: at most one 10 ms reading sees it
        c.write(codec.encode("SIM_INPUT", dict(base, cliff_mm=[131, 0, 0, 0, 0, 0], seq=c.next_seq()), strict=False))
        await asyncio.sleep(0.003)
        c.write(codec.encode("SIM_INPUT", dict(base, seq=c.next_seq()), strict=False))
        await asyncio.sleep(0.1)
    ck("R10 five single-reading glitches: no REFLEX", not evs(c, i, "REFLEX"))
    ck("R10 no CLIFF_BOW inhibit from a glitch", not any(s.f["inhibit"] & INH["CLIFF_BOW"] for s in states(c, i)))
    c.mark("cliff")
    await c.sim(cliff_mm=[131, 0, 0, 0, 0, 0])
    await asyncio.sleep(1.2)
    rf = evs(c, i, "REFLEX", "CLIFF")
    t_mark = c.marks[-1][2]
    dt = rf[0].f["t_ms"] - t_mark if rf else None
    # the stimulus lands within a tick of the mark; 18 4a + R10: second reading 10..20 ms later
    ck("R10 a held cliff fires after two readings (10 to 35 ms)", dt is not None and 5 <= dt <= 35)
    await c.sim()
    await asyncio.sleep(0.2)
    return {"reflex_after_ms": dt, "checks": ck}


@scenario("b_no_floor_bow_while_driving", "R10 NO_FLOOR (255 = no reading), back-off")
async def b_no_floor_bow(c):
    ck = Checks()
    await connect(c)
    k = await stand(c)
    i = len(c.frames)
    await go(c, 600)
    await asyncio.sleep(0.8)
    c.mark("no_floor")
    await c.sim(cliff_mm=[0, 255, 0, 0, 0, 0])
    e = await wait_ev(c, "REFLEX", start=i, timeout=1)
    await asyncio.sleep(1.5)
    k.cancel()
    me = evs(c, i, "MOTION_END")
    ck("R10 REFLEX NO_FLOOR, a = bow right", e is not None and e["reason"] == RS["NO_FLOOR"] and e["a"] == 2)
    ck("R10 move ends NO_FLOOR", any(x.f["reason"] == RS["NO_FLOOR"] for x in me))
    ck("R10 inhibit CLIFF_BOW", bool(c.last_state["inhibit"] & INH["CLIFF_BOW"]))
    await c.sim()
    await asyncio.sleep(0.1)
    return {"reflex": (e["reason"], e["mask"], e["a"], e["b"]) if e else None, "checks": ck}


@scenario("b_no_floor_while_seated", "R10 NO_FLOOR seated: REFLEX with mask 0 (I-5)")
async def b_no_floor_seated(c):
    ck = Checks()
    await connect(c)
    i = len(c.frames)
    await c.sim(cliff_mm=[255, 0, 0, 0, 0, 0])
    await asyncio.sleep(0.3)
    rf = evs(c, i, "REFLEX")
    ck("I-5 one REFLEX NO_FLOOR with mask 0 while seated",
       len(rf) == 1 and rf[0].f["reason"] == RS["NO_FLOOR"] and rf[0].f["mask"] == 0)
    await c.sim()
    await asyncio.sleep(0.1)
    return {"checks": ck}


# ------------------------------------------------------------------ yaw cap (8.5, 8.6, 8.1 SLOW)

@scenario("b_turn_rate_cap", "8.5/8.6 yaw cap (limits.json; 50 deg/s at revision C); halved at thermal SLOW")
async def b_turn_cap(c):
    ck = Checks()
    await connect(c)
    k = await stand(c)
    i = len(c.frames)
    r1 = await go(c, 0, turn_cdeg=18000, speed=FWD, yaw=YAW)
    e = await wait_ev(c, "MOTION_END", start=i, timeout=6)
    peak1 = max(abs(s.f["wheel_yaw_cdps"]) for s in states(c, i))
    ck("8.5 turn 180 at the yaw cap accepted", r1[0] == "OK")
    ck("8.5 turn ends DONE, b about 18000", e is not None and e["reason"] == RS["DONE"] and abs(abs(e["b"]) - 18000) <= 50)
    ck("8.5 peak yaw reaches and never passes the cap", YAW * 100 - 100 <= peak1 <= YAW * 100 + 5)
    await c.sim(servo_temp_C=56)                                     # thermal step SLOW
    await asyncio.sleep(0.2)
    j = len(c.frames)
    r2 = await go(c, 0, turn_cdeg=-9000, speed=FWD, yaw=YAW)
    await wait_ev(c, "MOTION_END", start=j, timeout=6)
    peak2 = max(abs(s.f["wheel_yaw_cdps"]) for s in states(c, j))
    ck("8.1 at SLOW the yaw cap is halved", peak2 <= YAW * 50 + 5)
    j = len(c.frames)
    # frames every 100 ms on a fixed schedule (they used to wait for each answer and then sleep, so the run lasted
    # longer on the side that answers later: 12 x about 4 ms on the C++ build, 160 cdeg of heading at revision C)
    loop = asyncio.get_running_loop()
    t_next = loop.time()
    for _ in range(12):
        r3 = await c.send("WHEEL_VELOCITY", quiet=True, v_mm_s=0, yaw_rate_cdps=YAW * 100, flags=0, ttl_ms=250)
        t_next += 0.1
        await asyncio.sleep(max(0.0, t_next - loop.time()))
    k.cancel()                                   # no more RENEW: the run ends on its intent
    await wait_ev(c, "MOTION_END", start=j + 1, timeout=1.5)
    await asyncio.sleep(0.2)
    peak3 = max(abs(s.f["wheel_yaw_cdps"]) for s in states(c, j))
    ck("8.6 WHEEL_VELOCITY yaw clamped to the SLOW cap", peak3 <= YAW * 50 + 5)
    r4 = await c.cmd("WHEEL_VELOCITY", v_mm_s=0, yaw_rate_cdps=YAW * 100 + 1, flags=0, ttl_ms=100)
    ck("4 yaw_rate_cdps over the yaw cap x 100 is ERR_RANGE", r4[0] == "ERR_RANGE")
    await c.sim()
    await asyncio.sleep(0.2)
    return {"turn": r1, "turn_slow": r2, "wv_slow_result": r3[1]["result"] if r3 else None, "wv_6501": r4,
            "peak_yaw_cdps": [peak1, peak2, peak3], "checks": ck}


# ------------------------------------------------------------------ braking (8.1)

@scenario("b_opposite_turn_supersedes", "8.1 brake rule on every path: a turn replaced by one the other way")
async def b_opposite_turn(c):
    """FIRMWARE_FINDINGS F-1 (from the brain builder): a WHEEL_MOVE turning one way, superseded by one
    turning the other way, and a straight move superseded by one that starts with a turn."""
    ck = Checks()
    await connect(c)
    k = await stand(c)
    i = len(c.frames)
    await go(c, 0, turn_cdeg=9000, yaw=YAW)
    await asyncio.sleep(0.8)                                          # turning at the full 65 deg/s
    c.mark("reverse_turn")
    r = await go(c, 0, turn_cdeg=-9000, yaw=YAW)
    await asyncio.sleep(2.5)
    j = len(c.frames)
    await go(c, 600, speed=FWD)
    await asyncio.sleep(1.2)                                          # straight at 200 mm/s
    c.mark("turn_after_straight")
    r2 = await go(c, 100, turn_cdeg=4500, yaw=YAW)
    await asyncio.sleep(2.5)
    j2 = len(c.frames)
    await go(c, 0, turn_cdeg=-18000, yaw=YAW)
    await asyncio.sleep(1.2)
    c.mark("straight_after_turn")
    r3 = await go(c, 100, speed=100)
    await asyncio.sleep(1.8)
    k.cancel()
    ends = [e.f for e in evs(c, i, "MOTION_END") if e.f["cmd_id"] == 0x14 and e.f["reason"] == RS["DONE"]]
    from harness.scen import wheel_rates
    w1 = wheel_rates([r.f for r in c.frames[i:j] if r.name == "STATE"])
    w2 = wheel_rates([r_.f for r_ in c.frames[j:j2] if r_.name == "STATE"])
    w3 = wheel_rates([s.f for s in states(c, j2)])
    acc = MOTION["wheel_accel_mm_s2"]
    for label, w in (("opposite turn", w1), ("turn after straight", w2), ("straight after turn", w3)):
        ck(f"8.1 {label}: no wheel slows faster than 2000 mm/s2", w["max_slowing_mm_s2"] <= BRAKE)
        ck(f"8.5 {label}: no wheel speeds up faster than 600 mm/s2", w["max_speedup_mm_s2"] <= acc)
    b = [e["b"] for e in ends]
    # MOTION_END b is the heading change since acceptance: the old turn runs on for about 1.3 deg
    # while it brakes, then the new turn is made in full (see PROTOCOL_ISSUES I-9)
    ck("8.5 opposite turn ends 87..90 deg the other way", len(b) >= 1 and -9000 <= b[0] <= -8700)
    ck("8.5 turn after straight: about 45 deg", len(b) >= 2 and 4400 <= b[1] <= 4600)
    return {"second_turn": r, "turn_after_straight": r2, "straight_after_turn": r3, "checks": ck}


@scenario("b_planned_stop_ramp", "8.1 planned stop (HALT): ramp over 200 ms, MOTION_END at rest")
async def b_planned_ramp(c):
    ck = Checks()
    await connect(c)
    k = await stand(c)
    i = len(c.frames)
    await go(c, 900, speed=FWD)
    await asyncio.sleep(1.2)
    c.mark("halt")
    t_halt = c.last_state["t_ms"]
    v0 = c.last_state["wheel_v_mm_s"]
    await c.cmd("HALT", mask=WHEELS)
    e = await wait_ev(c, "MOTION_END", start=i, timeout=1)
    await asyncio.sleep(0.2)
    k.cancel()
    st = [s.f for s in states(c, i) if s.f["t_ms"] >= t_halt]
    v100 = next((s["wheel_v_mm_s"] for s in st if s["t_ms"] >= t_halt + 100), None)
    rest = next((s["t_ms"] - t_halt for s in st if s["wheel_v_mm_s"] == 0), None)
    # The deceleration rises from 0 to the brake rate over planned_stop_ramp_ms: v(t) = v0 - B t^2 / (2 T) inside the
    # ramp. Windows around the figures from limits.json with the margins of revision B (-30/+40 mm/s at 100 ms,
    # -10/+40 ms for rest; revision B: v0 200, 150 mm/s at 100 ms, at rest 200 ms; revision C: 150, 100, 173)
    T = SAFETY["planned_stop_ramp_ms"] / 1000.0
    v100_ref = FWD - BRAKE * 0.1 ** 2 / (2 * T)
    rest_ref = 1000.0 * (2 * FWD * T / BRAKE) ** 0.5 if FWD <= BRAKE * T / 2 else 1000.0 * (T / 2 + FWD / BRAKE)
    ck("8.1 at the forward cap before HALT", v0 == FWD)
    ck("8.1 ramped: 100 ms after HALT still near v0 - B x 0.01 / 2T",
       v100 is not None and v100_ref - 30 <= v100 <= v100_ref + 40)
    ck("8.1 at rest when the ramp says", rest is not None and rest_ref - 10 <= rest <= rest_ref + 40)
    ck("8.1 MOTION_END HALTED at rest", e is not None and e["reason"] == RS["HALTED"]
       and rest is not None and abs((e["t_ms"] - t_halt) - rest) <= 15)
    return {"rest_ms": rest, "checks": ck}


@scenario("b_emergency_stop_step", "8.1 emergency stop (STOP from the confirmed top speed): the brake rate from the first tick")
async def b_estop_step(c):
    ck = Checks()
    await connect(c)
    k = await stand(c)
    i = len(c.frames)
    await go(c, 900, speed=TOP)
    await asyncio.sleep(1.2)
    t0 = c.last_state["t_ms"]
    v0 = c.last_state["wheel_v_mm_s"]
    k.cancel()
    c.mark("stop")
    await c.cmd("STOP")
    await asyncio.sleep(1.6)
    st = [s.f for s in states(c, i) if s.f["t_ms"] >= t0]
    v30 = next((s["wheel_v_mm_s"] for s in st if s["t_ms"] >= t0 + 30), None)
    rest = next((s["t_ms"] - t0 for s in st if s["wheel_v_mm_s"] == 0), None)
    ck("8.1 at the confirmed top speed with floor confirmed", v0 == TOP)
    # a step stop from TOP takes TOP / BRAKE (revision B 125 ms from 250; revision C 90 ms from 180); within 30 ms
    # (STOP lands within a tick) at least 20 mm/s gone; at rest in the window of revision B (-5/+25 ms)
    step_ms = 1000.0 * TOP / BRAKE
    ck("8.1 step: already slowing hard 30 ms after STOP", v30 is not None and v30 <= TOP - 20)
    ck("8.1 at rest TOP / BRAKE after STOP", rest is not None and step_ms - 5 <= rest <= step_ms + 25)
    return {"rest_ms": rest, "checks": ck}


@scenario("b_floor_lost_brakes_to_200", "8.5/8.1 floor confirmation lost at 250 mm/s: brake to 200")
async def b_floor_lost(c):
    ck = Checks()
    await connect(c)
    k = await stand(c)
    k.renew = False
    i = len(c.frames)
    acks = []
    loop = asyncio.get_running_loop()
    t_next = loop.time()
    for n in range(12):
        if n == 6:
            t_lost = c.last_state["t_ms"]
            await c.sim(depth_floor_mm=65535)
        r = await c.send("WHEEL_VELOCITY", quiet=True, v_mm_s=TOP, yaw_rate_cdps=0, flags=0, ttl_ms=250)
        acks.append((r[1]["result"], r[1]["detail"]) if r else None)
        t_next += 0.1
        await asyncio.sleep(max(0.0, t_next - loop.time()))
    c.mark("halt")
    await c.cmd("HALT", mask=WHEELS)
    await asyncio.sleep(0.4)
    k.cancel()
    st = [s.f for s in states(c, i)]
    before = [s["wheel_v_mm_s"] for s in st if t_lost - 60 <= s["t_ms"] < t_lost]
    after = [s["wheel_v_mm_s"] for s in st if t_lost + 50 <= s["t_ms"] <= t_lost + 600]
    ck("8.5 at 250 mm/s while the floor is confirmed", before and min(before) >= TOP - 5)
    ck("8.5 brought to 200 mm/s within 50 ms of the loss", after and max(after) <= FWD)
    ck("8.6 frames asking 250 now OK_CLAMPED SPEED", acks[-1] == (1, 1))
    ck("8.6 the run carries on at 200 mm/s", after and min(after) >= FWD - 5)
    await c.sim()
    return {"acks": acks, "checks": ck}


@scenario("b_floor_not_confirmed_caps_move", "8.5 depth under 300 mm: WHEEL_MOVE at 250 clamped to 200")
async def b_floor_short(c):
    ck = Checks()
    await connect(c)
    k = await stand(c)
    await c.sim(depth_floor_mm=MOTION["floor_confirm_mm"] - 1)
    await asyncio.sleep(0.1)
    i = len(c.frames)
    r = await go(c, 400, speed=TOP)
    await wait_ev(c, "MOTION_END", start=i, timeout=4)
    k.cancel()
    peak = max(abs(s.f["wheel_v_mm_s"]) for s in states(c, i))
    ck("8.5 OK_CLAMPED SPEED", r == ("OK_CLAMPED", 1))
    ck("8.5 never above 200 mm/s", peak <= FWD)
    await c.sim()
    return {"ack": r, "peak": peak, "checks": ck}


@scenario("b_no_neck_gesture_during_estop", "8.1 C13: no neck gesture while an emergency stop lasts")
async def b_c13(c):
    ck = Checks()
    await connect(c)
    k = await stand(c)
    await c.cmd("LEASE", mask=NECK_HEAD | HIPS_WHEELS, lease_ms=2000)
    i = len(c.frames)
    await go(c, 600, speed=FWD)
    await asyncio.sleep(0.8)
    c.mark("cliff")
    await c.sim(cliff_mm=[131, 0, 0, 0, 0, 0])
    await asyncio.sleep(0.05)
    r1 = await c.cmd("JOINT_MOVE", mask=0x04, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0, 0, 1000, 0, 0, 0])
    await asyncio.sleep(1.6)
    await c.cmd("LEASE", mask=NECK_HEAD, lease_ms=2000)
    r2 = await c.cmd("JOINT_MOVE", mask=0x04, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0, 0, 1000, 0, 0, 0])
    k.cancel()
    ck("C13 neck gesture refused during the emergency stop (ERR_BUSY WHEELS)", r1 == ("ERR_BUSY", WHEELS))
    ck("C13 accepted once the wheels are at rest", r2[0] == "OK")
    await c.sim()
    await asyncio.sleep(0.3)
    return {"during": r1, "after": r2, "checks": ck}


# ------------------------------------------------------------------ knock profile (8.7)

@scenario("b_knock_profile", "8.7 knock profile, C12 surface")
async def b_knock(c):
    ck = Checks()
    await connect(c)
    await c.cmd("LEASE", mask=NECK_HEAD, lease_ms=2000)
    k = Keeper(c, NECK_HEAD)
    i = len(c.frames)
    r = await c.cmd("KNOCK", taps=2, ttl_ms=250)
    e = await wait_ev(c, "MOTION_END", start=i, timeout=6)
    await asyncio.sleep(0.1)
    st = [s.f for s in states(c, i)]
    n1 = [(s["t_ms"], s["joint_pos_cdeg"][0]) for s in st]
    knock = SAFETY["pose_knock_cdeg"]
    approach = knock[0] - SAFETY["knock_approach_cdeg"]
    # N1 speed while above the approach point and rising (the final approach and the press), over
    # 50 ms windows so that the 0.01 deg rounding of STATE does not count
    fast = 0.0
    for q0 in range(len(n1) - 5):
        seg = n1[q0:q0 + 6]
        if all(seg[q + 1][1] > seg[q][1] for q in range(5)) and seg[0][1] >= approach:
            fast = max(fast, (seg[-1][1] - seg[0][1]) / (seg[-1][0] - seg[0][0]) * 10)   # cdeg/ms -> deg/s
    peak = max(p for _, p in n1)
    ck("8.7 KNOCK accepted", r[0] == "OK")
    ck("8.7 MOTION_END DONE, a = 2 taps with contact", e is not None and e["reason"] == RS["DONE"] and e["a"] == 2)
    ck("8.7 N1 never past 73 deg", peak <= SAFETY["env_n1_max_cdeg"])
    ck("8.7 final approach and press at 10 deg/s or less", fast <= SAFETY["knock_approach_dps"] + 0.6)
    ck("8.7 reaches the knock pose N2 and H2", any(abs(s["joint_pos_cdeg"][1] - knock[1]) <= 5
                                                  and abs(s["joint_pos_cdeg"][3] - knock[3]) <= 5 for s in st))
    ck("8.7 back to rest at the end", all(abs(c.last_state["joint_pos_cdeg"][j] - REST[j]) <= 5 for j in range(5)))
    await c.sim(depth_floor_mm=SAFETY["knock_surface_min_mm"] - 1)
    await asyncio.sleep(0.1)
    r2 = await c.cmd("KNOCK", taps=1, ttl_ms=250)
    ck("C12 surface 149 mm: ERR_NO_SURFACE detail 149", r2 == ("ERR_NO_SURFACE", SAFETY["knock_surface_min_mm"] - 1))
    k.cancel()
    await c.sim()
    return {"knock": r, "n1_peak": peak, "n1_final_rate_dps": round(fast, 1), "short": r2, "checks": ck}


@scenario("b_knock_while_standing_refused", "8.7 only when seated")
async def b_knock_standing(c):
    ck = Checks()
    await connect(c)
    k = await stand(c)
    await c.cmd("LEASE", mask=NECK_HEAD | HIPS_WHEELS, lease_ms=2000)
    r = await c.cmd("KNOCK", taps=1, ttl_ms=250)
    k.cancel()
    ck("8.7 KNOCK refused while standing (ERR_POSTURE)", r[0] == "ERR_POSTURE")
    return {"knock": r, "checks": ck}


# ------------------------------------------------------------------ stop button latch (R21)

@scenario("b_stop_button_pulse_latches", "R21 a short press latches STOP_BUTTON")
async def b_stop_pulse(c):
    ck = Checks()
    await connect(c)
    k = await stand(c)
    k.cancel()
    c.mark("press")
    base = {"inputs": 0, "cliff_mm": [0, 0, 0, 0, 0, 0], "depth_floor_mm": 1000, "battery_mV": 11800,
            "battery_pct": 76, "servo_temp_C": 30, "pitch_err_cdeg": 0, "roll_err_cdeg": 0, "stalled": 0, "cliff_stale": 0}
    stop_bit = 1 << codec.BITFIELDS["sim_inputs"]["STOP_BUTTON"]
    c.write(codec.encode("SIM_INPUT", dict(base, inputs=stop_bit, seq=c.next_seq()), strict=False))
    await asyncio.sleep(0.015)                                       # pressed for about three ticks
    c.write(codec.encode("SIM_INPUT", dict(base, seq=c.next_seq()), strict=False))
    await asyncio.sleep(0.4)
    st = c.last_state
    ck("R21/14.1 ESTOP stays latched after a 15 ms press is released", ENUM_STATE(st["state"]) == "ESTOP")
    ck("R21 motors off at once", st["joint_pos_cdeg"][6] == NA)
    r = await c.cmd("FAULT_CLEAR", faults=1)
    ck("14.1 FAULT_CLEAR after release clears STOP_BUTTON", r[0] == "OK")
    await asyncio.sleep(0.2)
    return {"clear": r, "checks": ck}


def ENUM_STATE(v):
    return {x: k for k, x in codec.ENUMS["state"].items()}.get(v)


# ------------------------------------------------------------------ I-1 to I-8 (section 19)

@scenario("i1_command_reason_none_and_two_causes", "19 I-1")
async def i1(c):
    ck = Checks()
    await connect(c)
    await c.cmd("LEASE", mask=0x1C, lease_ms=2000)
    i = len(c.frames)
    await c.cmd("JOINT_MOVE", mask=0x04, flags=0, duration_ms=2000, ttl_ms=250, target_cdeg=[0, 0, 9000, 0, 0, 0])
    k = Keeper(c, 0x04, 0x1C)
    await asyncio.sleep(0.4)
    k.cancel()
    await c.cmd("HALT", mask=0x1C)
    await asyncio.sleep(0.2)
    sc = [(e.f["a"], e.f["b"], e.f["reason"]) for e in evs(c, i, "STATE_CHANGE")]
    ck("I-1 JOINT_MOVE start and HALT: STATE_CHANGE reason NONE", sc == [(2, 3, 0), (3, 2, 0)])
    # the response before the STATE_CHANGE it causes
    order = [r.name if r.name != "EVENT" else "EV" for r in c.frames[i:] if r.name in ("ACK", "EVENT")]
    ck("I-1 response before the STATE_CHANGE", order[:2] == ["ACK", "EV"])
    j = len(c.frames)
    c.mark("battery_low_and_critical")
    await c.sim(battery_mV=9500)                                     # LOW and CRITICAL in one tick
    await asyncio.sleep(1.4)
    seq = [(ev_name(e.f), reason_name(e.f)) for e in evs(c, j)]
    sc2 = [e.f for e in evs(c, j, "STATE_CHANGE")]
    ck("I-1 two causes in one tick: STATE_CHANGE READY>FAULT reason FAULT",
       len(sc2) == 1 and sc2[0]["reason"] == RS["FAULT"])
    ck("I-1 one BATTERY_STEP", sum(1 for e in evs(c, j, "BATTERY_STEP")) == 1)
    ck("I-1 event order FAULT_RAISED, REFLEX, BATTERY_STEP, STATE_CHANGE",
       [x[0] for x in seq] == ["FAULT_RAISED", "REFLEX", "BATTERY_STEP", "STATE_CHANGE"])
    await c.sim()
    return {"events": seq, "checks": ck}


def ev_name(f):
    return {v: k for k, v in EV.items()}.get(f["event"])


def reason_name(f):
    return {v: k for k, v in RS.items()}.get(f["reason"])


@scenario("i2_sit_ends_with_motors_off", "19 I-2, 8.4 SIT, 13.1")
async def i2(c):
    ck = Checks()
    await connect(c)
    k = await stand(c)
    k.cancel()
    i = len(c.frames)
    c.mark("sit")
    await c.cmd("POSTURE", pose=POSE["SIT"], flags=0, ttl_ms=250)
    e = await wait_ev(c, "MOTION_END", start=i, timeout=2)
    await asyncio.sleep(0.1)                     # let the STATE of that tick arrive before standing again
    off = next((s.f["t_ms"] for s in states(c, i) if s.f["joint_pos_cdeg"][6] == NA), None)
    ck("I-2 commanded sit: MOTION_END in the tick MOTOR_ENABLE goes low", e is not None and off is not None
       and abs(e["t_ms"] - off) <= 10)
    t_sit = e["t_ms"] - c.marks[-1][2] if e else None
    ck("I-2 stand to sit 1000 ms (800 + 200)", t_sit is not None and 980 <= t_sit <= 1050)
    k = await stand(c)
    k.cancel()
    j = len(c.frames)
    c.mark("stop")
    await c.cmd("STOP")
    await asyncio.sleep(0.4)
    await c.cmd("LEASE", mask=HIPS_WHEELS, lease_ms=2000)
    r1 = await c.cmd("POSTURE", pose=POSE["STAND"], flags=0, ttl_ms=250)
    ck("I-2 reflex sit busy until motors off: STAND at +400 ms ERR_BUSY HIPS|WHEELS", r1 == ("ERR_BUSY", HIPS_WHEELS))
    await asyncio.sleep(0.5)
    off2 = next((s.f["t_ms"] - c.marks[-1][2] for s in states(c, j) if s.f["joint_pos_cdeg"][6] == NA), None)
    ck("I-2 reflex sit from stand: motors off 700..760 ms after STOP", off2 is not None and 690 <= off2 <= 770)
    return {"sit_ms": t_sit, "stand_during_reflex_sit": r1, "reflex_sit_motor_off_ms": off2, "checks": ck}


@scenario("i3_posture_change_leaves_odometry", "19 I-3, 8.1")
async def i3(c):
    ck = Checks()
    await connect(c)
    # Revision C drives only standing (wheels.travel_posture_mask): the drive is made in STAND, between posture
    # changes sit -> tall -> stand and stand -> tall -> sit (at revision B it drove in TALL).
    k = await stand(c, "TALL")
    s1 = c.last_state
    ck("I-3 sit to tall: odometry still 0", (s1["odom_x_mm"], s1["odom_y_mm"], s1["odom_heading_cdeg"]) == (0, 0, 0))
    i = len(c.frames)
    await c.cmd("POSTURE", pose=POSE["STAND"], flags=0, ttl_ms=250)
    await wait_ev(c, "MOTION_END", start=i, timeout=3)
    await asyncio.sleep(LIMITS["rules"]["wheel_start_settle_ms"] / 1000.0 + 0.05)
    s2 = c.last_state
    ck("I-3 tall to stand: odometry still 0", (s2["odom_x_mm"], s2["odom_y_mm"], s2["odom_heading_cdeg"]) == (0, 0, 0))
    i = len(c.frames)
    await go(c, 400)
    e = await wait_ev(c, "MOTION_END", start=i, timeout=5)
    await asyncio.sleep(0.05)
    ck("I-3 go 400: MOTION_END a 399..401", e is not None and 399 <= e["a"] <= 401)
    ck("I-3 go 400: odom_x 399..401", 399 <= c.last_state["odom_x_mm"] <= 401)
    i = len(c.frames)
    await c.cmd("POSTURE", pose=POSE["TALL"], flags=0, ttl_ms=250)
    await wait_ev(c, "MOTION_END", start=i, timeout=3)
    await asyncio.sleep(0.1)                     # let a STATE in TALL arrive before the next command (as stand())
    k.cancel()
    i = len(c.frames)
    await c.cmd("POSTURE", pose=POSE["SIT"], flags=0, ttl_ms=250)
    await wait_ev(c, "MOTION_END", start=i, timeout=3)
    ck("I-3 stand to tall to sit leaves odometry", 399 <= c.last_state["odom_x_mm"] <= 401 and c.last_state["odom_y_mm"] == 0)
    return {"checks": ck}


@scenario("i4_travel_cap_at_standstill", "19 I-4, 8.6, R7")
async def i4(c):
    ck = Checks()
    await connect(c)
    k = await stand(c)
    k.renew = False
    i = len(c.frames)
    reached = False
    for _ in range(80):
        v = abs(c.last_state["wheel_v_mm_s"])
        if any(x.f["event"] == EV["MOTION_END"] for x in evs(c, i)):
            break
        reached = reached or v >= FWD - 5
        if reached and v / MOTION["wheel_accel_mm_s2"] < 0.12:
            break                      # under 120 ms from rest: no frame may start a second run
        await c.send("WHEEL_VELOCITY", quiet=True, v_mm_s=FWD, yaw_rate_cdps=0, flags=0, ttl_ms=250)
        await asyncio.sleep(0.1)
    await asyncio.sleep(0.3)
    k.cancel()
    e = next((x.f for x in evs(c, i, "MOTION_END")), None)
    xmax = max(s.f["odom_x_mm"] for s in states(c, i))
    # "at rest": the STATE of the event's tick may still show the speed read at the start of that tick
    # (at most one tick of planned slowing, 600 mm/s2 x 5 ms = 3 mm/s); the next one shows 0
    at_end = next((s.f for s in states(c, i) if e and s.f["t_ms"] >= e["t_ms"] + 5), None)
    ck("I-4 MOTION_END TRAVEL_CAP", e is not None and e["reason"] == RS["TRAVEL_CAP"])
    ck("I-4 a 990..1000 mm", e is not None and 990 <= e["a"] <= MOTION["travel_per_command_mm"])
    ck("I-4 odometry never above 1000 mm", xmax <= MOTION["travel_per_command_mm"])
    ck("I-4 sent at rest", at_end is not None and at_end["wheel_v_mm_s"] == 0)
    return {"a": e["a"] if e else None, "x_max": xmax, "checks": ck}


@scenario("i5_cliff_events", "19 I-5: seated mask 0; both rows one REFLEX")
async def i5(c):
    ck = Checks()
    await connect(c)
    i = len(c.frames)
    await c.sim(cliff_mm=[131, 0, 0, 0, 0, 0])
    await asyncio.sleep(0.3)
    rf = [e.f for e in evs(c, i, "REFLEX")]
    ck("I-5 seated: one REFLEX CLIFF, mask 0, a = bow left, b = 131",
       [(f["reason"], f["mask"], f["a"], f["b"]) for f in rf] == [(RS["CLIFF"], 0, 1, 131)])
    await c.sim()
    await asyncio.sleep(0.2)
    k = await stand(c)
    j = len(c.frames)
    await c.sim(cliff_mm=[131, 0, 140, 0, 0, 0])
    await asyncio.sleep(1.2)
    k.cancel()
    rf = [e.f for e in evs(c, j, "REFLEX")]
    ck("I-5 both rows in one tick: one REFLEX, a = 5, b = 140",
       [(f["reason"], f["a"], f["b"]) for f in rf] == [(RS["CLIFF"], 5, 140)])
    await c.sim()
    await asyncio.sleep(0.1)
    return {"checks": ck}


@scenario("i6_abandoned_stand_reports_transition", "19 I-6")
async def i6(c):
    ck = Checks()
    await connect(c)
    await c.cmd("LEASE", mask=HIPS_WHEELS, lease_ms=2000)
    i = len(c.frames)
    await c.cmd("POSTURE", pose=POSE["STAND"], flags=0, ttl_ms=100)
    await asyncio.sleep(1.0)
    e = next((x.f for x in evs(c, i, "MOTION_END")), None)
    ck("I-6 MOTION_END INTENT_EXPIRED a = TRANSITION (4)",
       e is not None and e["reason"] == RS["INTENT_EXPIRED"] and e["a"] == 4 and e["mask"] == HIPS_WHEELS)
    return {"checks": ck}


@scenario("i7_which_joint", "19 I-7: whole bus b = -1; thermal tie lowest index")
async def i7(c):
    ck = Checks()
    await connect(c)
    i = len(c.frames)
    await c.sim(servo_temp_C=56)
    await asyncio.sleep(0.2)
    ts = [e.f for e in evs(c, i, "THERMAL_STEP")]
    ck("I-7 tie: THERMAL_STEP mask 1 (N1), a = SLOW", ts and ts[0]["mask"] == 1 and ts[0]["a"] == 1)
    await c.sim()
    await asyncio.sleep(0.3)
    j = len(c.frames)
    await c.sim(["SERVO_BUS_SILENT"])
    await asyncio.sleep(0.3)
    fr = [e.f for e in evs(c, j, "FAULT_RAISED")]
    ck("I-7 whole bus silent: FAULT_RAISED SERVO_BUS b = -1", fr and fr[0]["a"] == 3 and fr[0]["b"] == -1)
    await c.sim()
    await asyncio.sleep(0.2)
    return {"checks": ck}


@scenario("i8_hello_during_boot", "19 I-8, 18 item 3")
async def i8(c):
    """Connect as soon as the controller listens; HELLO every 250 ms until HELLO_ACK OK. The host
    build and the virtual controller both stay in BOOT for host_boot_ms = 300 ms after they start."""
    ck = Checks()
    await c.open()
    c.write(b"\x00")
    results = []
    for _ in range(12):
        r = await c.send("HELLO", proto_major=MAJOR, proto_minor=MINOR, timeout=0.25, quiet=True)
        results.append(None if r is None else ("HELLO_ACK", r[1]["result"]) if r[0] == "HELLO_ACK"
                       else (r[0], r[1]["result"], r[1]["detail"]))
        if r and r[0] == "HELLO_ACK":
            break
        await asyncio.sleep(0.25)
    c.start_heartbeat()
    await asyncio.sleep(0.1)
    ck("I-8 first HELLO in BOOT gets ACK ERR_STATE", results[0] == ("ACK", codec.ENUMS["result"]["ERR_STATE"], 0))
    ck("I-8 a repeated HELLO gets HELLO_ACK OK", results[-1] == ("HELLO_ACK", 0))
    ck("I-8 two or three tries (300 ms boot, 250 ms retry)", 2 <= len(results) <= 3)
    return {"tries": len(results), "checks": ck}
