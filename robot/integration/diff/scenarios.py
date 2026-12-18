"""Scripted scenarios for the differential test. Each one is run unchanged against the Python virtual
controller and the C++ host build, over TCP, in real time, by the same raw client.

A scenario is `async def fn(c) -> dict` (extra observations) registered with @scenario(name, rows,
body=...). `rows` names the PROTOCOL.md rows and sections it exercises.
"""
from __future__ import annotations

import asyncio

from harness.rig import CONSTANTS, codec, mask
from harness.rig import ROBOT

import json
import os

LIMITS = json.load(open(os.path.join(ROBOT, "protocol", "limits.json")))
MOTION = LIMITS["motion"]
SAFETY = LIMITS["safety"]
TOP = MOTION["wheel_speed_fwd_confirmed_mm_s"]      # 180 mm/s at revision C (floor confirmed; 250 at B)
FWD = MOTION["wheel_speed_fwd_mm_s"]                # 150 mm/s at revision C (200 at B)
REV = MOTION["wheel_speed_rev_mm_s"]                # 50 mm/s
YAW = MOTION["yaw_rate_dps"]                        # 50 deg/s at revision C (65 at B)
MAJOR, MINOR = codec.PROTO_MAJOR, codec.PROTO_MINOR  # 2.1
from harness.scen import (HIPS, HIPS_WHEELS, NA, NECK_HEAD, POSE, WHEELS, Keeper, connect, go, stand,
                          wait_ev, wait_state)

SCENARIOS: dict = {}


def scenario(name, rows, body="glide", dev_jumper=False):
    def deco(fn):
        SCENARIOS[name] = {"fn": fn, "rows": rows, "body": body, "dev_jumper": dev_jumper}
        return fn
    return deco


async def poll_status(c, seconds, period=0.05):
    """GET_STATUS works without the link: poll it to watch what happens after a link loss."""
    out = []
    t_end = c.now() + seconds
    while c.now() < t_end:
        r = await c.send("GET_STATUS", quiet=True)
        if r and r[0] == "STATUS":
            f = r[1]
            out.append((round(c.now(), 3), f["state"], f["posture"], bool(f["io"] >> 11 & 1)))
        await asyncio.sleep(period)
    return out


def first_seated(polls, t0):
    """ms from t0 to the first STATUS with posture SIT and MOTOR_ENABLE low."""
    for t, state, posture, me in polls:
        if posture == 0 and not me:
            return round((t - t0) * 1000)
    return None


# ------------------------------------------------------------------ link and identity

@scenario("hello_limits_glide", "5.2, 9.2, 9.3, K8, S4, S5")
async def hello_glide(c):
    await c.open()
    h = await c.hello()
    jl = []
    for j in range(8):
        r = await c.send("GET_JOINT_LIMITS", joint=j)
        jl.append({k: v for k, v in r[1].items() if k != "seq"})
    r = await c.send("GET_MOTION_LIMITS")
    ml = {k: v for k, v in r[1].items() if k != "seq"}
    r = await c.send("GET_SAFETY_LIMITS")
    sl = {k: v for k, v in r[1].items() if k != "seq"}
    return {"hello": {k: h[k] for k in ("result", "proto_major", "proto_minor", "build_flags", "body_type",
                                        "identity_status", "limits_crc32", "reset_reason")},
            "crc_of_reported_limits": codec.reported_limits_crc32(jl, ml, sl),
            "joint_limits": jl, "motion_limits": ml, "safety_limits": sl}


async def _other_body(c):
    await c.open()
    h = await c.hello()
    await asyncio.sleep(0.1)
    await c.cmd("LEASE", mask=0xFF, lease_ms=2000)
    await c.cmd("POSTURE", pose=POSE["STAND"], flags=0, ttl_ms=250)
    await c.cmd("WHEEL_MOVE", distance_mm=100, turn_cdeg=0, speed_mm_s=100, yaw_rate_dps=YAW, flags=0, ttl_ms=250)
    i = len(c.frames)
    await c.cmd("POSTURE", pose=POSE["SIT"], flags=0, ttl_ms=250)
    await wait_ev(c, "MOTION_END", start=i, timeout=1)
    i = len(c.frames)
    await c.cmd("JOINT_MOVE", mask=0x04, flags=0, duration_ms=200, ttl_ms=250, target_cdeg=[0, 0, 1000, 0, 0, 0])
    await wait_ev(c, "MOTION_END", start=i, timeout=1)
    r = await c.send("GET_JOINT_LIMITS", joint=6)
    st = await c.send("GET_STATUS")
    return {"hello": {k: h[k] for k in ("result", "body_type", "identity_status", "limits_crc32")},
            "hip_limits_present": r[1]["present"],
            "status_inhibit": st[1]["inhibit"], "status_io_motor_enable": bool(st[1]["io"] >> 11 & 1)}


for _b in ("none", "wade", "unknown"):
    scenario(f"body_{_b}", "9.1, R20, S13, C5", body=_b)(_other_body)


@scenario("hello_wrong_version_and_no_link", "5.2, C2, S4")
async def hello_version(c):
    await c.open()
    c.write(b"\x00")
    for _ in range(40):                                             # wait out BOOT (its length differs)
        st = await c.send("GET_STATUS", quiet=True)
        if st and st[1]["state"] != 0:
            break
        await asyncio.sleep(0.05)
    r0 = await c.cmd("LEASE", mask=WHEELS, lease_ms=500)           # before any HELLO
    s0 = await c.cmd("GET_STATUS")
    for _ in range(20):                                             # through BOOT
        # revision A brain (major 1) against a revision B spine: must be refused (ERR_VERSION)
        r = await c.send("HELLO", proto_major=MAJOR - 1, proto_minor=0, quiet=True)
        if r and r[0] == "HELLO_ACK":
            break
        await asyncio.sleep(0.25)
    r1 = await c.cmd("LEASE", mask=WHEELS, lease_ms=500)
    r3 = await c.send("HELLO", proto_major=MAJOR + 1, proto_minor=0, quiet=True)
    h = await c.hello()
    return {"lease_before_hello": r0, "hello_old_major_result": r[1]["result"] if r else None,
            "lease_after_old_major": r1, "hello_current_result": h["result"] if h else None,
            "hello_next_major_result": r3[1]["result"] if r3 else None, "status": s0[0]}


@scenario("malformed_frames", "3.5, K7, S2")
async def malformed(c):
    await connect(c)
    st0 = (await c.send("GET_STATUS"))[1]["rx_errors"]
    good = codec.encode("GET_STATUS", {"seq": 200})
    raw = bytearray(good)
    raw[3] ^= 0x55                                                  # CRC error
    c.write(bytes(raw))
    c.write(codec.encode_raw(0x30, 201, b""))                       # unknown id
    c.write(codec.encode_raw(0x80, 202, b"\x10\x00\x00\x00"))       # wrong direction (an ACK)
    c.write(codec.encode_raw(0x10, 203, b"\x80\x00"))               # LEASE with 2 bytes
    c.write(codec.encode_raw(0x02, 204, b"\x01"))                   # HEARTBEAT with a payload
    c.write(b"\x05\x01\x02\x00")                                    # stuffing error
    c.write(b"\x02\x01\x00")                                        # too short
    c.write(b"\x00\x00")                                            # empty frames: ignored
    c.write(bytes([0x11] * 140) + b"\x00")                          # oversize
    await asyncio.sleep(0.15)
    st1 = (await c.send("GET_STATUS"))[1]
    acks = [(r.f["cmd_id"], r.f["seq"], r.f["result"], r.f["detail"]) for r in c.frames
            if r.name == "ACK" and r.f["seq"] in (201, 202, 203, 204)]
    return {"rx_errors_added": st1["rx_errors"] - st0, "error_acks": acks, "state_after": st1["state"]}


@scenario("out_of_range_and_duplicates", "4, 6.3, 7.3 C3, 8.2, 8.3, S3, S9, K5")
async def out_of_range(c):
    await connect(c)
    res = {}
    res["lease_2001"] = await c.cmd("LEASE", mask=WHEELS, lease_ms=2001)
    res["lease_mask_0"] = await c.cmd("LEASE", mask=0, lease_ms=100)
    res["wheel_ttl_0"] = await go(c, 100, ttl=0)
    res["wheel_ttl_251"] = await go(c, 100, ttl=251)
    res["wheel_dist_1001"] = await go(c, 1001)
    res["wheel_speed_0"] = await go(c, 100, speed=0)
    res["jm_target_not_in_mask"] = await c.cmd("JOINT_MOVE", mask=0x04, flags=0, duration_ms=0, ttl_ms=100,
                                               target_cdeg=[5, 0, 0, 0, 0, 0])
    res["jm_world_hold_without_head"] = await c.cmd("JOINT_MOVE", mask=0x04, flags=1, duration_ms=0, ttl_ms=100,
                                                    target_cdeg=[0, 0, 100, 0, 0, 0])
    res["jm_target_18001"] = await c.cmd("JOINT_MOVE", mask=0x04, flags=0, duration_ms=0, ttl_ms=100,
                                         target_cdeg=[0, 0, 18001, 0, 0, 0])
    res["posture_pose_4"] = await c.cmd("POSTURE", pose=4, flags=0, ttl_ms=100)
    res["knock_taps_6"] = await c.cmd("KNOCK", taps=6, ttl_ms=100)
    res["wv_v_over_reverse_range"] = await c.cmd("WHEEL_VELOCITY", v_mm_s=-REV - 1, yaw_rate_cdps=0, flags=0,
                                                 ttl_ms=100)
    res["wv_v_over_top_speed"] = await c.cmd("WHEEL_VELOCITY", v_mm_s=TOP + 1, yaw_rate_cdps=0, flags=0, ttl_ms=100)
    res["wheel_yaw_over_cap"] = await go(c, 100, yaw=YAW + 1)
    res["wheel_speed_over_top"] = await go(c, 100, speed=TOP + 1)
    res["fault_clear_unnamed_bit"] = await c.cmd("FAULT_CLEAR", faults=1 << 15)
    # duplicates (6.3): the same LEASE bytes twice within 500 ms, and a JOINT_MOVE twice
    seq = c.next_seq()
    res["lease_dup_1"] = await c.cmd("LEASE", seq=seq, mask=0x04, lease_ms=2000)
    res["lease_dup_2"] = await c.cmd("LEASE", seq=seq, mask=0x04, lease_ms=2000)
    seq = c.next_seq()
    i = len(c.frames)
    res["jm_dup_1"] = await c.cmd("JOINT_MOVE", seq=seq, mask=0x04, flags=0, duration_ms=300, ttl_ms=250,
                                  target_cdeg=[0, 0, 2000, 0, 0, 0])
    res["jm_dup_2"] = await c.cmd("JOINT_MOVE", seq=seq, mask=0x04, flags=0, duration_ms=300, ttl_ms=250,
                                  target_cdeg=[0, 0, 2000, 0, 0, 0])
    await asyncio.sleep(0.6)
    res["jm_motion_ends"] = sum(1 for r in c.frames[i:] if r.name == "EVENT" and r.f["event"] == 1)
    # clamping (7.2): beyond the soft range, and a duration the cap cannot meet
    res["jm_clamp_soft"] = await c.cmd("JOINT_MOVE", mask=0x04, flags=0, duration_ms=0, ttl_ms=250,
                                       target_cdeg=[0, 0, 15000, 0, 0, 0])
    await c.cmd("LEASE", mask=0x01, lease_ms=2000)
    res["jm_clamp_duration"] = await c.cmd("JOINT_MOVE", mask=0x01, flags=0, duration_ms=10, ttl_ms=250,
                                           target_cdeg=[8000, 0, 0, 0, 0, 0])
    return res


@scenario("refusals_by_state", "7.3 C9 C10, 8.4, 11.2")
async def refusals(c):
    await connect(c)
    res = {}
    res["stand_no_lease"] = await c.cmd("POSTURE", pose=POSE["STAND"], flags=0, ttl_ms=250)
    await c.cmd("LEASE", mask=HIPS_WHEELS, lease_ms=2000)
    res["go_seated"] = await go(c, 100)
    res["knock_no_lease"] = await c.cmd("KNOCK", taps=1, ttl_ms=250)
    i = len(c.frames)
    res["sit_when_seated"] = await c.cmd("POSTURE", pose=POSE["SIT"], flags=0, ttl_ms=250)
    e = await wait_ev(c, "MOTION_END", start=i, timeout=1)
    res["sit_when_seated_end"] = (e["reason"], e["a"]) if e else None
    return res


# ------------------------------------------------------------------ postures and moves

@scenario("stand_then_sit", "8.4, 13.1")
async def stand_sit(c):
    await connect(c)
    c.mark("stand")
    k = await stand(c)
    k.cancel()
    c.mark("sit")
    i = len(c.frames)
    await c.cmd("POSTURE", pose=POSE["SIT"], flags=0, ttl_ms=250)
    await wait_ev(c, "MOTION_END", start=i, timeout=3)
    await asyncio.sleep(0.4)
    return {}


@scenario("tall_then_tuck", "8.4 TALL, TUCK")
async def tall_tuck(c):
    await connect(c)
    c.mark("tall")
    k = await stand(c, "TALL")
    k.cancel()
    await c.cmd("LEASE", mask=NECK_HEAD, lease_ms=2000)
    k2 = Keeper(c, NECK_HEAD | HIPS_WHEELS, NECK_HEAD)
    c.mark("tuck")
    i = len(c.frames)
    await c.cmd("POSTURE", pose=POSE["TUCK"], flags=0, ttl_ms=250)
    await wait_ev(c, "MOTION_END", start=i, timeout=4)
    await asyncio.sleep(0.1)
    # TUCK while seated is reported until a motion on N1, N2 or H1
    await c.cmd("JOINT_MOVE", mask=0x20, flags=0, duration_ms=100, ttl_ms=250, target_cdeg=[0, 0, 0, 0, 0, 1000])
    await asyncio.sleep(0.2)
    p1 = c.last_state["posture"]
    await c.cmd("JOINT_MOVE", mask=0x04, flags=0, duration_ms=100, ttl_ms=250, target_cdeg=[0, 0, 1000, 0, 0, 0])
    await asyncio.sleep(0.6)                                       # H1 at 300 deg/s needs 0.46 s
    k2.cancel()
    return {"posture_after_tail_move": p1, "posture_after_h1_move": c.last_state["posture"],
            "joints_after_moves": c.last_state["joint_pos_cdeg"][:6]}


@scenario("go_forward_600", "8.5, 11.4")
async def go600(c):
    await connect(c)
    k = await stand(c)
    c.mark("go")
    i = len(c.frames)
    await go(c, 600)
    await wait_ev(c, "MOTION_END", start=i, timeout=6)
    peak = max(abs(r.f["wheel_v_mm_s"]) for r in c.frames[i:] if r.name == "STATE")
    k.cancel()
    return {"peak_speed_mm_s": peak}


@scenario("turn_then_go", "8.5 turn")
async def turn_go(c):
    await connect(c)
    k = await stand(c)
    c.mark("go")
    i = len(c.frames)
    await go(c, 200, turn_cdeg=9000, speed=150, yaw=YAW)
    await wait_ev(c, "MOTION_END", start=i, timeout=6)
    peak = max(abs(r.f["wheel_yaw_cdps"]) for r in c.frames[i:] if r.name == "STATE")
    k.cancel()
    return {"peak_yaw_cdps": peak}


@scenario("reverse_speed_cap", "8.5 reverse cap, OK_CLAMPED")
async def reverse(c):
    await connect(c)
    k = await stand(c)
    # revision C (PROTOCOL.md 13.4): a reverse is a retrace or nothing, so drive 300 mm forward first; at revision
    # B the reverse came straight from the stand, which is now refused (ERR_REVERSE_NOT_RETRACE)
    j = len(c.frames)
    await go(c, 300, speed=TOP)
    await wait_ev(c, "MOTION_END", start=j, timeout=6)
    await asyncio.sleep(0.1)
    i = len(c.frames)
    r = await go(c, -200, speed=TOP)                               # clamped to the 50 mm/s reverse cap
    await wait_ev(c, "MOTION_END", start=i, timeout=6)
    peak = max(abs(r.f["wheel_v_mm_s"]) for r in c.frames[i:] if r.name == "STATE")
    k.cancel()
    return {"ack": r, "peak_speed_mm_s": peak,
            "checks": {"the retrace is accepted and clamped (revision C)": bool(r) and r[0] == "OK_CLAMPED",
                       "never above the reverse cap": peak <= MOTION["wheel_speed_rev_mm_s"]}}


@scenario("intent_expiry", "R8, 11.3, S9")
async def intent_expiry(c):
    await connect(c)
    k = await stand(c)
    k.renew = False
    c.mark("go_no_renew")
    i = len(c.frames)
    await go(c, 600)
    await wait_ev(c, "MOTION_END", start=i, timeout=2)
    await asyncio.sleep(0.4)
    k.cancel()
    return {}


@scenario("lease_expiry", "R9, 11.2, S9")
async def lease_expiry(c):
    await connect(c)
    k = await stand(c)
    k.cancel()
    await c.cmd("LEASE", mask=WHEELS, lease_ms=600)
    k = Keeper(c, WHEELS, lease=False)
    c.mark("go_lease_600")
    i = len(c.frames)
    await go(c, 600)
    await wait_ev(c, "MOTION_END", start=i, timeout=2)
    await asyncio.sleep(0.4)
    k.cancel()
    return {}


@scenario("halt_mid_move", "8.2 HALT")
async def halt(c):
    await connect(c)
    k = await stand(c)
    i = len(c.frames)
    await go(c, 600)
    await asyncio.sleep(1.0)
    c.mark("halt")
    await c.cmd("HALT", mask=WHEELS)
    await wait_ev(c, "MOTION_END", start=i, timeout=2)
    await asyncio.sleep(0.4)
    k.cancel()
    r = await go(c, 100)                                           # the lease was revoked
    return {"go_after_halt": r}


@scenario("stop_mid_move", "8.2 STOP, 13.1")
async def stop_mid(c):
    await connect(c)
    # revision C (spec wheels.travel_poses): drives only standing; at revision B this stood TALL, where a
    # WHEEL_MOVE is now refused (ERR_POSTURE) and the STOP stopped nothing
    k = await stand(c, "STAND")
    i = len(c.frames)
    r_go = await go(c, 600, speed=TOP)
    await asyncio.sleep(1.2)
    k.cancel()
    c.mark("stop")
    await c.cmd("STOP")
    await wait_ev(c, "MOTION_END", start=i, timeout=2)
    await asyncio.sleep(1.6)
    return {"go": r_go,
            "checks": {"the move standing at the confirmed top speed is accepted (revision C)": bool(r_go) and r_go[0] == "OK"}}


@scenario("hello_restart_mid_move", "5.2 restart, R17")
async def hello_restart(c):
    await connect(c)
    k = await stand(c)
    await go(c, 600)
    await asyncio.sleep(0.8)
    k.cancel()
    c.mark("hello")
    r = await c.send("HELLO", proto_major=MAJOR, proto_minor=MINOR)
    busy = await c.cmd("LEASE", mask=HIPS_WHEELS, lease_ms=2000)
    busy2 = await c.cmd("POSTURE", pose=POSE["STAND"], flags=0, ttl_ms=250)
    await asyncio.sleep(1.6)
    after = await c.cmd("POSTURE", pose=POSE["STAND"], flags=0, ttl_ms=250)
    return {"hello_result": r[1]["result"] if r else None, "lease_during_sit": busy,
            "stand_during_sit": busy2, "stand_after_sit": after}


# ------------------------------------------------------------------ link loss

@scenario("heartbeat_loss_mid_move", "11.1, R17, S7, S8")
async def hb_loss(c):
    await connect(c)
    # revision C (spec wheels.travel_poses): the robot drives only standing, so the move is in STAND; at revision B
    # this scenario stood TALL, and a WHEEL_MOVE in TALL is now refused (ERR_POSTURE), so nothing moved
    k = await stand(c, "STAND")
    r_go = await go(c, 800, speed=TOP)
    await asyncio.sleep(1.0)
    k.cancel()
    c.stop_heartbeat()
    t_last_hb = c.last_hb[0]                  # the link-loss timer runs from the last heartbeat sent
    c.mark_last_heartbeat("hb_stopped")
    # keep sending commands: they must not keep the link alive (S8)
    for _ in range(3):
        await c.send("GET_STATUS", quiet=True)
        await asyncio.sleep(0.03)
    # polled every 10 ms (one STATE period), not 50: the seated time is compared within 30 ms, and a 50 ms poll
    # alone moved it by up to one poll on each side (1265 against 1304 ms for a true 1262 against 1281 ms)
    polls = await poll_status(c, 1.8, period=LIMITS["link"]["state_period_ms"] / 1000.0)
    ll = next((r for r in c.frames if r.name == "EVENT" and r.f["event"] == 8), None)
    return {"go": r_go, "link_lost_after_last_hb_ms": round((ll.t - t_last_hb) * 1000) if ll else None,
            "link_lost_hb_age": ll.f["a"] if ll else None,
            "seated_motor_off_after_last_hb_ms": first_seated(polls, t_last_hb),
            "final_status": polls[-1][1:] if polls else None,
            "checks": {"the move standing at the confirmed top speed is accepted (revision C)": bool(r_go) and r_go[0] == "OK"}}


@scenario("tcp_close_mid_move", "2.5, 18.1, R17")
async def tcp_close(c):
    await connect(c)
    k = await stand(c)
    await go(c, 600)
    await asyncio.sleep(1.0)
    k.cancel()
    await c.close()
    await asyncio.sleep(1.6)
    c2 = type(c)(c.port)
    await connect(c2)
    s = c2.last_state
    st = (await c2.send("GET_STATUS"))[1]
    await c2.close()
    return {"after_reconnect": {"posture": s["posture"], "state": s["state"], "x_mm": s["odom_x_mm"],
                                "motor_enable": s["joint_pos_cdeg"][6] != NA,
                                "neck": s["joint_pos_cdeg"][:6], "last_reflex": st["last_reflex"]}}


@scenario("brain_alive_line_low", "2.3, R17 BRAIN_ALIVE_LINE")
async def alive_low(c):
    await connect(c)
    k = await stand(c)
    k.cancel()
    c.mark("alive_low")
    await c.sim(["BRAIN_ALIVE_LOW"])
    await asyncio.sleep(0.3)
    ll = next((r.f for r in c.frames if r.name == "EVENT" and r.f["event"] == 8), None)
    r = await c.send("HELLO", proto_major=MAJOR, proto_minor=MINOR)
    await c.sim([])
    await asyncio.sleep(0.1)
    r2 = await c.send("HELLO", proto_major=MAJOR, proto_minor=MINOR)
    await asyncio.sleep(1.5)
    return {"link_lost_reason": ll["reason"] if ll else None, "hello_while_low": r[1]["result"] if r else None,
            "hello_after": r2[1]["result"] if r2 else None}


# ------------------------------------------------------------------ cliffs, bumper

@scenario("cliff_bow_while_driving", "R10, back-off")
async def cliff_bow(c):
    await connect(c)
    k = await stand(c)
    i = len(c.frames)
    await go(c, 600)
    await asyncio.sleep(0.8)
    c.mark("cliff")
    await c.sim(cliff_mm=[120, 0, 0, 0, 0, 0])
    e = await wait_ev(c, "REFLEX", start=i, timeout=1)
    await asyncio.sleep(1.5)
    k.cancel()
    await c.cmd("LEASE", mask=HIPS_WHEELS, lease_ms=2000)
    r = await c.cmd("POSTURE", pose=POSE["STAND"], flags=0, ttl_ms=250)   # stand is not blocked by a cliff
    await asyncio.sleep(1.0)
    fwd = await go(c, 100)
    rev = await go(c, -50, speed=100)
    await asyncio.sleep(0.2)
    await c.sim()
    await asyncio.sleep(0.1)
    return {"reflex": (e["reason"], e["mask"], e["a"], e["b"]) if e else None, "stand_with_cliff": r,
            "forward_with_cliff": fwd, "reverse_with_cliff": rev}


@scenario("no_floor_stern_while_reversing", "R11, back-off")
async def no_floor(c):
    await connect(c)
    k = await stand(c)
    # revision C (PROTOCOL.md 13.4): a reverse is a retrace of at most the allowance (200 mm), so drive 300 mm
    # forward first and retrace 200; at revision B this reversed 400 mm straight from the stand
    j = len(c.frames)
    await go(c, 300, speed=TOP)
    await wait_ev(c, "MOTION_END", start=j, timeout=6)
    await asyncio.sleep(0.1)
    i = len(c.frames)
    r_rev = await go(c, -200, speed=100)
    await asyncio.sleep(0.8)
    c.mark("no_floor")
    await c.sim(cliff_mm=[0, 0, 255, 0, 0, 0])
    e = await wait_ev(c, "REFLEX", start=i, timeout=1)
    await asyncio.sleep(1.5)
    k.cancel()
    await c.sim()
    await asyncio.sleep(0.1)
    return {"reverse": r_rev, "reflex": (e["reason"], e["mask"], e["a"], e["b"]) if e else None,
            "checks": {"the retrace is accepted (revision C)": bool(r_rev) and r_rev[0] in ("OK", "OK_CLAMPED")}}


@scenario("cliff_while_seated", "R10 seated: bit only")
async def cliff_seated(c):
    await connect(c)
    c.mark("cliff")
    await c.sim(cliff_mm=[0, 120, 0, 0, 0, 0])
    await asyncio.sleep(0.3)
    await c.sim()
    await asyncio.sleep(0.1)
    return {}


@scenario("both_rows_cliff", "R10 both rows: no back-off")
async def cliff_both(c):
    await connect(c)
    k = await stand(c)
    await go(c, 600)
    await asyncio.sleep(0.8)
    c.mark("cliff")
    await c.sim(cliff_mm=[120, 0, 120, 0, 0, 0])
    await asyncio.sleep(1.5)
    k.cancel()
    await c.sim()
    await asyncio.sleep(0.1)
    return {}


@scenario("bumper_while_driving", "R12")
async def bumper(c):
    await connect(c)
    k = await stand(c)
    i = len(c.frames)
    await go(c, 600)
    await asyncio.sleep(0.8)
    c.mark("bumper")
    await c.sim(["BUMPER_LEFT"])
    await wait_ev(c, "REFLEX", start=i, timeout=1)
    await asyncio.sleep(0.5)
    fwd = await go(c, 100)
    i = len(c.frames)
    rev = await go(c, -50, speed=100)
    await wait_ev(c, "MOTION_END", start=i, timeout=2)
    await c.sim()
    await asyncio.sleep(0.1)
    k.cancel()
    return {"forward_with_bumper": fwd, "reverse_with_bumper": rev}


# ------------------------------------------------------------------ tilt, held, touch, hatch

@scenario("tilt_while_standing", "R13")
async def tilt(c):
    await connect(c)
    k = await stand(c)
    k.cancel()
    c.mark("tilt")
    await c.sim(pitch_err_cdeg=2000)
    await asyncio.sleep(1.5)
    await c.cmd("LEASE", mask=HIPS_WHEELS, lease_ms=2000)
    r = await c.cmd("POSTURE", pose=POSE["STAND"], flags=0, ttl_ms=250)
    c.mark("level")
    await c.sim()
    await asyncio.sleep(1.2)
    return {"stand_while_tilted": r}


@scenario("pickup_while_moving", "R14 low acceleration, deferred sit")
async def pickup(c):
    await connect(c)
    k = await stand(c)
    await go(c, 600)
    await asyncio.sleep(0.8)
    c.mark("lifted")
    await c.sim(["LOW_ACCELERATION"])
    await asyncio.sleep(0.6)
    k.cancel()
    held = c.last_state
    r = await c.cmd("JOINT_MOVE", mask=0x04, flags=0, duration_ms=100, ttl_ms=250, target_cdeg=[0, 0, 500, 0, 0, 0])
    lease = await c.cmd("LEASE", mask=0x04, lease_ms=500)
    c.mark("put_down")
    await c.sim()
    await asyncio.sleep(2.4)
    return {"while_held": {"state": held["state"], "wheel_v": held["wheel_v_mm_s"],
                           "hips": held["joint_pos_cdeg"][6:]},
            "joint_move_while_held": r, "lease_while_held": lease}


@scenario("grip_while_standing", "R14 grip")
async def grip(c):
    await connect(c)
    k = await stand(c)
    k.cancel()
    c.mark("grip")
    await c.sim(["GRIP_RIGHT"])
    await asyncio.sleep(0.4)
    c.mark("release")
    await c.sim()
    await asyncio.sleep(2.3)
    return {}


@scenario("wheel_load_gone", "R14 wheel load")
async def load_gone(c):
    await connect(c)
    k = await stand(c)
    k.cancel()
    c.mark("load_gone")
    await c.sim(["WHEEL_LOAD_GONE"])
    await asyncio.sleep(0.4)
    await c.sim()
    await asyncio.sleep(2.3)
    return {}


@scenario("back_touch_while_driving", "R15")
async def back_touch(c):
    await connect(c)
    k = await stand(c)
    await go(c, 600)
    await asyncio.sleep(0.6)
    c.mark("touch")
    await c.sim(["TOUCH_BACK"])
    await asyncio.sleep(1.4)
    k.cancel()
    await c.cmd("LEASE", mask=HIPS_WHEELS, lease_ms=2000)
    r = await c.cmd("POSTURE", pose=POSE["STAND"], flags=0, ttl_ms=250)
    await c.sim()
    await asyncio.sleep(0.1)
    return {"stand_while_touched": r}


@scenario("hatch_open_while_standing", "R16")
async def hatch(c):
    await connect(c)
    k = await stand(c, "TALL")
    k.cancel()
    c.mark("hatch")
    await c.sim(["HATCH_OPEN"])
    await asyncio.sleep(1.4)
    await c.sim()
    await asyncio.sleep(0.1)
    return {}


# ------------------------------------------------------------------ battery, thermal

@scenario("battery_low_while_standing", "R18")
async def battery_low(c):
    await connect(c)
    k = await stand(c)
    c.mark("battery_12pct")
    await c.sim(battery_pct=12)
    await asyncio.sleep(1.6)
    k.cancel()
    await c.cmd("LEASE", mask=HIPS_WHEELS, lease_ms=2000)
    r = await c.cmd("POSTURE", pose=POSE["STAND"], flags=0, ttl_ms=250)
    k = Keeper(c, HIPS_WHEELS)
    i = len(c.frames)
    r2 = await c.cmd("POSTURE", pose=POSE["STAND"], flags=1, ttl_ms=250)        # DOCK_APPROACH
    await wait_ev(c, "MOTION_END", start=i, timeout=2)
    k.cancel()
    await c.sim(battery_pct=21)
    await asyncio.sleep(0.2)
    return {"stand_low": r, "stand_low_dock_approach": r2}


@scenario("battery_critical", "R19, fault BATTERY_CRITICAL")
async def battery_critical(c):
    await connect(c)
    k = await stand(c)
    c.mark("9500mV")
    await c.sim(battery_mV=9500, battery_pct=5)
    await asyncio.sleep(1.4)
    k.cancel()
    r1 = await c.cmd("FAULT_CLEAR", faults=1 << 7)
    await c.sim(battery_mV=11800, battery_pct=76)
    await asyncio.sleep(1.2)
    r2 = await c.cmd("FAULT_CLEAR", faults=1 << 7)
    await asyncio.sleep(0.2)
    return {"clear_while_low": r1, "clear_after": r2}


@scenario("thermal_steps", "R5 SLOW, SIT, CUT; fault SERVO_OVERTEMP")
async def thermal(c):
    await connect(c)
    k = await stand(c)
    c.mark("56C")
    await c.sim(servo_temp_C=56)
    await asyncio.sleep(0.2)
    i = len(c.frames)
    r_go = await go(c, 300, speed=TOP)       # was speed 200 (under revision B's 250 cap; over revision C's 180)
    await wait_ev(c, "MOTION_END", start=i, timeout=5)
    peak = max(abs(r.f["wheel_v_mm_s"]) for r in c.frames[i:] if r.name == "STATE")
    c.mark("63C")
    await c.sim(servo_temp_C=63)
    await asyncio.sleep(1.4)
    k.cancel()
    c.mark("69C")
    await c.sim(servo_temp_C=69)
    await asyncio.sleep(0.3)
    r1 = await c.cmd("FAULT_CLEAR", faults=1 << 1)
    await c.sim(servo_temp_C=51)
    await asyncio.sleep(0.2)
    r2 = await c.cmd("FAULT_CLEAR", faults=1 << 1)
    await asyncio.sleep(0.2)
    return {"go_at_slow": r_go, "peak_speed_at_slow": peak, "clear_at_69": r1, "clear_at_51": r2}


# ------------------------------------------------------------------ stop button, faults

@scenario("stop_button_while_driving", "R21, fault STOP_BUTTON")
async def estop(c):
    await connect(c)
    k = await stand(c)
    await go(c, 600)
    await asyncio.sleep(0.8)
    k.cancel()
    c.mark("button")
    await c.sim(["STOP_BUTTON"])
    await asyncio.sleep(0.4)
    r0 = await c.cmd("STOP")
    r1 = await c.cmd("FAULT_CLEAR", faults=1)
    await c.cmd("LEASE", mask=HIPS_WHEELS, lease_ms=2000)
    r_stand = await c.cmd("POSTURE", pose=POSE["STAND"], flags=0, ttl_ms=250)
    await c.sim()
    await asyncio.sleep(0.1)
    r2 = await c.cmd("FAULT_CLEAR", faults=1)
    await asyncio.sleep(0.2)
    return {"stop_in_estop": r0, "clear_pressed": r1, "stand_in_estop": r_stand, "clear_released": r2}


@scenario("servo_bus_silent", "R23, fault SERVO_BUS")
async def servo_bus(c):
    await connect(c)
    k = await stand(c)
    k.cancel()
    c.mark("silent")
    await c.sim(["SERVO_BUS_SILENT"])
    await asyncio.sleep(1.4)
    r1 = await c.cmd("FAULT_CLEAR", faults=1 << 3)
    await c.sim()
    await asyncio.sleep(0.2)
    r2 = await c.cmd("FAULT_CLEAR", faults=1 << 3)
    await asyncio.sleep(0.2)
    return {"clear_silent": r1, "clear_after": r2}


@scenario("wheel_bus_silent", "R23, fault WHEEL_BUS")
async def wheel_bus(c):
    await connect(c)
    k = await stand(c)
    await asyncio.sleep(0.3)
    k.cancel()
    c.mark("silent")
    await c.sim(["WHEEL_BUS_SILENT"])
    await asyncio.sleep(1.4)
    r1 = await c.cmd("FAULT_CLEAR", faults=1 << 4)
    await c.sim()
    await asyncio.sleep(0.2)
    return {"clear_after_sit": r1}


@scenario("body_removed", "fault BODY_CHANGED (never clears)")
async def body_removed(c):
    await connect(c)
    c.mark("removed")
    await c.sim(["BODY_REMOVED"])
    await asyncio.sleep(0.3)
    await c.sim()
    await asyncio.sleep(0.1)
    r = await c.cmd("FAULT_CLEAR", faults=1 << 8)
    st = (await c.send("GET_STATUS"))[1]
    return {"clear": r, "status_faults": st["faults"]}


# ------------------------------------------------------------------ idle, travel cap, dock, knock

@scenario("idle_sit_after_20s", "R22")
async def idle(c):
    await connect(c)
    k = await stand(c)
    k.cancel()
    c.mark("standing_idle")
    await asyncio.sleep(21.0)
    return {}


@scenario("velocity_travel_cap", "8.6, R7")
async def travel_cap(c):
    await connect(c)
    k = await stand(c)
    k.renew = False
    c.mark("run")
    i = len(c.frames)
    first = None
    reached = False
    for n in range(60):
        # Revision B (I-4): the run plans its stop and ends at rest. Stop sending frames once the wheels
        # are less than 120 ms from rest, so that no frame can arrive just after MOTION_END and start a
        # second run on one side only (a race in this script, not a controller difference). The last
        # frame's 250 ms intent still covers the rest of the slowing.
        v = abs(c.last_state["wheel_v_mm_s"]) if c.last_state else 0
        reached = reached or v >= TOP - 5
        if reached and v / MOTION["wheel_accel_mm_s2"] < 0.12:
            break
        r = await c.send("WHEEL_VELOCITY", quiet=True, v_mm_s=TOP, yaw_rate_cdps=0, flags=0, ttl_ms=250)
        if first is None:
            first = r[1]["result"] if r else None
        if any(x.name == "EVENT" and x.f["event"] == 1 for x in c.frames[i:]):
            break
        await asyncio.sleep(0.1)
    await wait_ev(c, "MOTION_END", start=i, timeout=1)
    await asyncio.sleep(0.5)
    after = await c.send("WHEEL_VELOCITY", quiet=True, v_mm_s=100, yaw_rate_cdps=0, flags=0, ttl_ms=250)
    await asyncio.sleep(0.4)
    k.cancel()
    peak = max(abs(r.f["wheel_v_mm_s"]) for r in c.frames[i:] if r.name == "STATE")
    return {"first_frame": first, "peak_speed": peak, "frame_after_cap": after[1]["result"] if after else None}


@scenario("dock_and_leave", "on_pad, DOCKED, ON_PAD inhibit, LEAVE_DOCK")
async def dock(c):
    await connect(c)
    await c.sim(["DOCK_POWER"])
    await asyncio.sleep(0.2)
    await c.cmd("LEASE", mask=HIPS_WHEELS, lease_ms=2000)
    r1 = await c.cmd("POSTURE", pose=POSE["STAND"], flags=0, ttl_ms=250)
    k = Keeper(c, HIPS_WHEELS)
    i = len(c.frames)
    r2 = await c.cmd("POSTURE", pose=POSE["STAND"], flags=2, ttl_ms=250)
    await wait_ev(c, "MOTION_END", start=i, timeout=2)
    await asyncio.sleep(0.2)
    r3 = await go(c, 100)
    r4 = await go(c, 100, flags=2)
    await asyncio.sleep(0.8)
    i = len(c.frames)
    await c.cmd("POSTURE", pose=POSE["SIT"], flags=0, ttl_ms=250)
    await wait_ev(c, "MOTION_END", start=i, timeout=2)
    k.cancel()
    await asyncio.sleep(0.4)
    await c.sim()
    await asyncio.sleep(0.1)
    return {"stand_on_pad": r1, "stand_leave_dock": r2, "go_on_pad": r3, "go_leave_dock": r4}


@scenario("knock_and_no_surface", "8.7 KNOCK, C12")
async def knock(c):
    await connect(c)
    await c.cmd("LEASE", mask=NECK_HEAD, lease_ms=2000)
    k = Keeper(c, NECK_HEAD)
    c.mark("knock")
    i = len(c.frames)
    r1 = await c.cmd("KNOCK", taps=2, ttl_ms=250)
    e = await wait_ev(c, "MOTION_END", start=i, timeout=5)
    await c.sim(depth_floor_mm=100)
    await asyncio.sleep(0.1)
    r2 = await c.cmd("KNOCK", taps=1, ttl_ms=250)
    await c.sim(depth_floor_mm=65535)
    await asyncio.sleep(0.1)
    r3 = await c.cmd("KNOCK", taps=1, ttl_ms=250)
    k.cancel()
    await c.sim()
    return {"knock": r1, "taps": e["a"] if e else None, "knock_depth_100": r2, "knock_no_reading": r3}


@scenario("lights_and_stop_when_seated", "8.8, 8.2 STOP")
async def lights(c):
    await connect(c)
    r1 = await c.cmd("LIGHTS", pattern=1, colour=0, brightness_pct=60, param=0, duration_ms=0)
    i = len(c.frames)
    r2 = await c.cmd("STOP")
    await asyncio.sleep(0.2)
    ends = [(r.f["event"], r.f["reason"]) for r in c.frames[i:] if r.name == "EVENT"]
    return {"lights": r1, "stop": r2, "events_after_stop": ends}


# revision B scenarios (registered into SCENARIOS on import)
import scenarios_revb  # noqa: E402,F401
import scenarios_review  # noqa: E402,F401  (review fixes 2026-12-04: telemetry rates, joint speed caps)
import scenarios_revc  # noqa: E402,F401  (revision C: Q24 host-build telemetry, wheels standing, retrace, arc)
