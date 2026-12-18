"""The brain (risha_brain Body, Link and the body tools) driving the real controller code: the C++ host
build risha_mcu_host, over TCP, in real time.

Sensor inputs are changed with SIM_INPUT (host build only). Times are wall-clock or the controller's
own clock (STATE t_ms) as stated in each test. Nothing here runs on hardware.

Set RISHA_INTEGRATION_CONTROLLER=py to run the same tests against the Python virtual controller.
"""
from __future__ import annotations

import asyncio
import json
import os
import time

import pytest

from harness.rig import ROBOT, RawClient, codec
from risha_brain.link import Link

pytestmark = pytest.mark.asyncio

LIMITS = json.load(open(os.path.join(ROBOT, "protocol", "limits.json")))
NA = 32767
TOP = LIMITS["motion"]["wheel_speed_fwd_confirmed_mm_s"]                   # 180 mm/s (revision C; 250 at B)
FWD = LIMITS["motion"]["wheel_speed_fwd_mm_s"]                             # 150 mm/s (revision C; 200 at B)
YAW = LIMITS["motion"]["yaw_rate_dps"]                                     # 50 deg/s (revision C; 65 at B)
RULES = LIMITS["rules"]                                                    # revision C wheel rules
# The pinned checksums, read from the protocol package's generated vectors (gen_vectors.py computes them on
# its own), not typed here: revision B pinned 0xCC2DDD83 (Glide) and 0x44414F60 (no hips).
_VEC = json.load(open(os.path.join(ROBOT, "protocol", "vectors.json")))["vectors"]
CRC = {v["body_type"]: v for v in _VEC if v["kind"] == "checksum"}
CRC_GLIDE = CRC[LIMITS["body_types"]["glide"]]
CRC_NO_HIPS = CRC[LIMITS["body_types"]["none"]]


def motor_off(body) -> bool:
    j = body.state.joints_deg
    return j["HL"] is None


async def seated_and_off(rig, timeout=2.0):
    return await rig.wait(lambda s: s.posture == "sit" and s.joints_deg["HL"] is None, timeout)


# ------------------------------------------------------------------ hello and limits

async def test_hello_and_limits_checksum(rig):
    r = await rig("glide")
    h = r.body.link.hello
    assert h["result"] == 0 and h["proto_major"] == codec.PROTO_MAJOR == 2 and h["proto_minor"] == codec.PROTO_MINOR
    # rewritten (revision C): was `== 0xCC2DDD83`, the revision B table; now the protocol's generated vector
    assert h["limits_crc32"] == CRC_GLIDE["limits_crc32"]                    # 308 bytes
    assert h["limits_crc32"] == codec.limits_crc32(LIMITS, 1)             # the brain's own computation
    assert r.body.link.limits_ok is True                                     # read back and checked (B9)
    # Q22 (protocol 2.1): the second checksum over the 146 LIMITS_EXT figures, checked by the brain
    assert h["limits_ext_crc32"] == CRC_GLIDE["limits_ext_crc32"]
    assert r.body.link.limits_ext_ok is True
    assert r.body.limits["motion"]["wheel_speed_fwd_mm_s"] == LIMITS["motion"]["wheel_speed_fwd_mm_s"]
    assert [j["present"] for j in r.body.link.limits["joints"]] == [1] * 8
    st = r.body.state
    assert st.body_type == "glide" and st.identity_status == "OK" and st.controller_state == "READY"
    await r.body.close()


# ------------------------------------------------------------------ postures

async def test_stand_tall_sit_with_tools(rig):
    r = await rig()
    t0 = time.monotonic()
    res = await r.tools.call_tool("posture", {"pose": "stand"})
    t_stand = time.monotonic() - t0
    assert not res.is_error, res.text
    assert r.body.state.posture == "stand" and not motor_off(r.body)
    assert 0.7 < t_stand < 1.6
    res = await r.tools.call_tool("posture", {"pose": "tall"})
    assert not res.is_error and r.body.state.posture == "tall"
    assert abs(r.body.state.joints_deg["HL"] - 33.0) < 0.5
    res = await r.tools.call_tool("posture", {"pose": "sit"})
    assert not res.is_error and r.body.state.posture == "sit"
    assert await seated_and_off(r, 1.0)                                       # MOTOR_ENABLE low after sitting
    await r.body.close()


# ------------------------------------------------------------------ go and turn

async def test_go_and_turn_with_odometry(rig):
    r = await rig()
    await r.body.posture("stand")
    x0, y0 = r.body.state.x_mm, r.body.state.y_mm
    res = await r.tools.call_tool("go", {"distance_cm": 40, "turn_deg": 90})
    assert not res.is_error, res.text
    s = r.body.state
    assert abs(s.heading_deg - 90) < 1.5
    assert abs((s.y_mm - y0) - 400) < 5 and abs(s.x_mm - x0) < 5
    res2 = await r.body.go(-150)
    assert res2.ok and abs(res2.distance_mm + 150) < 5
    assert abs(r.body.state.y_mm - y0 - 250) < 6
    await r.body.close()


async def test_stop_during_move(rig):
    r = await rig()
    await r.body.posture("stand")
    task = asyncio.ensure_future(r.body.go(800))
    await asyncio.sleep(0.8)
    t0 = time.monotonic()
    res = await r.tools.call_tool("stop", {})
    assert not res.is_error
    g = await task
    assert not g.ok and g.code == "STOPPED"
    assert 30 < g.distance_mm < 400
    assert await seated_and_off(r, 1.5)
    assert time.monotonic() - t0 < 1.5
    await r.body.close()


# ------------------------------------------------------------------ lease and intent

async def test_lease_expiry_ends_the_move(rig):
    """The Body never lets a lease lapse, so this drives the Link directly: a 600 ms lease, RENEW
    every 100 ms, no second LEASE. The move must end LEASE_EXPIRED within a tick of 600 ms."""
    r = await rig()
    await r.body.posture("stand")
    link = r.body.link
    ack = await link.command("LEASE", mask=0x80, lease_ms=600)
    assert ack.ok
    ack = await link.command("WHEEL_MOVE", distance_mm=900, turn_cdeg=0, speed_mm_s=FWD, yaw_rate_dps=YAW,
                             flags=0, ttl_ms=250)                            # was speed 200 (revision B)
    assert ack.ok
    t0 = time.monotonic()

    async def renew():
        while True:
            await asyncio.sleep(0.1)
            await link.stream("RENEW", mask=0x80, ttl_ms=250)

    rn = asyncio.ensure_future(renew())
    ev = await r.body.wait_event(lambda e: e["event"] == "MOTION_END", 2.0)
    rn.cancel()
    assert ev and ev["reason"] == "LEASE_EXPIRED"
    # Revision B: a lease expiry is a planned stop (PROTOCOL.md 8.1), the deceleration ramps up over
    # planned_stop_ramp_ms = 200 ms, and MOTION_END comes at rest (protocol scenario
    # scn_b_planned_stop_ramp). So: 600 ms lease + the ramped stop (200 ms) + a tick.
    ramp = LIMITS["safety"]["planned_stop_ramp_ms"] / 1000
    assert 0.6 + ramp - 0.05 < time.monotonic() - t0 < 0.6 + ramp + 0.15
    # Distance (rewritten for revision C, was 50 < a < 170 at 200 mm/s): the wheels wait up to
    # rules.wheel_start_settle_ms after the stand, then speed up at wheel_accel_mm_s2 toward FWD; at most
    # 600 ms of driving at FWD plus the ramped stop, at least 600 ms less the settle at the acceleration.
    acc = LIMITS["motion"]["wheel_accel_mm_s2"]
    drive_min = 0.6 - RULES["wheel_start_settle_ms"] / 1000
    least = 0.5 * acc * min(drive_min, FWD / acc) ** 2 + FWD * max(0.0, drive_min - FWD / acc)
    most = FWD * (0.6 + ramp)
    assert least - 10 < ev["a"] < most + 10, (ev["a"], least, most)
    await r.body.close()


async def test_intent_expiry_without_renew(rig):
    r = await rig()
    await r.body.posture("stand")
    link = r.body.link
    assert (await link.command("LEASE", mask=0x80, lease_ms=2000)).ok
    assert (await link.command("WHEEL_MOVE", distance_mm=900, turn_cdeg=0, speed_mm_s=FWD, yaw_rate_dps=YAW,
                               flags=0, ttl_ms=150)).ok                       # was speed 200 (revision B)
    ev = await r.body.wait_event(lambda e: e["event"] == "MOTION_END", 1.0)
    assert ev and ev["reason"] == "INTENT_EXPIRED"
    await r.body.close()


# ------------------------------------------------------------------ heartbeat loss

async def test_heartbeat_loss_during_move_sits_with_motors_off_inside_1500ms(host):
    """A brain that hangs: its heartbeat stops while the robot drives at the top speed (floor-confirmed
    cap, 180 mm/s at revision C, 250 at B).
    Rewritten for revision C: the robot drives only standing (spec wheels.travel_poses; a WHEEL_MOVE in TALL
    is refused ERR_POSTURE, checked first), so the drive is standing; was tall.
    Measured with the raw client, which keeps polling GET_STATUS (it needs no link)."""
    ctl = host()
    c = RawClient(ctl.port)
    await c.open()
    assert (await c.hello())["result"] == 0
    await c.cmd("LEASE", mask=0xC0, lease_ms=2000)
    await c.cmd("POSTURE", pose=2, flags=0, ttl_ms=250)
    for _ in range(20):                                                       # RENEW through the 1.5 s rise
        await asyncio.sleep(0.1)
        await c.send("RENEW", quiet=True, mask=0xC0, ttl_ms=250)
    assert c.last_state["posture"] == 2, ("not tall", c.last_state, round(getattr(c, "hb_gap_max_ms", 0), 1),
                                          [(round(x.t, 3), x.f) for x in c.frames if x.name == "EVENT"])
    await c.cmd("LEASE", mask=0xC0, lease_ms=2000)
    refused = await c.cmd("WHEEL_MOVE", distance_mm=900, turn_cdeg=0, speed_mm_s=TOP, yaw_rate_dps=YAW,
                          flags=0, ttl_ms=250)
    assert refused[0] == "ERR_POSTURE", refused                               # no wheels in TALL (revision C)
    await c.cmd("POSTURE", pose=1, flags=0, ttl_ms=250)
    for _ in range(15):                                                       # RENEW through the lowering
        await asyncio.sleep(0.1)
        await c.send("RENEW", quiet=True, mask=0xC0, ttl_ms=250)
    assert c.last_state["posture"] == 1, ("not standing", c.last_state)
    await asyncio.sleep(RULES["wheel_start_settle_ms"] / 1000)
    await c.cmd("LEASE", mask=0xC0, lease_ms=2000)
    assert (await c.cmd("WHEEL_MOVE", distance_mm=900, turn_cdeg=0, speed_mm_s=TOP, yaw_rate_dps=YAW,
                        flags=0, ttl_ms=250))[0] == "OK"
    for _ in range(10):
        await asyncio.sleep(0.1)
        await c.send("RENEW", quiet=True, mask=0xC0, ttl_ms=250)
    assert c.last_state["wheel_v_mm_s"] == TOP and c.last_state["posture"] == 1
    c.stop_heartbeat()
    t_hb = c.now()
    t_last_hb = c.last_hb[0]          # when the last HEARTBEAT actually went out (0 to 50 ms before t_hb)
    seated = None
    while c.now() - t_hb < 2.5:
        r = await c.send("GET_STATUS", quiet=True)
        f = r[1]
        if f["posture"] == 0 and not (f["io"] >> 11) & 1:
            seated = c.now() - t_hb
            break
        await asyncio.sleep(0.02)
    lost = [x for x in c.frames if x.name == "EVENT" and x.f["event"] == 8]
    assert lost and lost[0].f["a"] <= 110                                     # heartbeat age at detection
    assert seated is not None
    from_detection = seated - (lost[0].t - t_hb)
    from_last_hb = seated + (t_hb - t_last_hb)
    # SPEC_ISSUES SI-B1 adopts the stricter reading of 11.1 (review I-12): seated, with MOTOR_ENABLE low
    # (200 ms after the hips arrive), within brain_lost_sit_ms of the LAST HEARTBEAT, not of the tick that
    # detects the loss 100 ms later. "seated" here is when the first seated STATUS arrived (an upper bound).
    assert from_last_hb < 1.5, (from_last_hb, from_detection)
    print(f"LINK_LOST {lost[0].f['a']} ms after the last heartbeat; seated with MOTOR_ENABLE low "
          f"{from_last_hb * 1000:.0f} ms after the last heartbeat ({from_detection * 1000:.0f} ms after detection)")
    await c.close()


async def test_body_reconnects_after_link_loss(rig):
    """The brain's event loop stalls (no heartbeat): the controller drops the link and sits; the Link
    notices, says HELLO again and the Body is usable afterwards.

    Changed 2026-12-04 (FIXES-leftovers-brain.md item b): the heartbeat now comes from a helper process
    that keeps going while the loop checks in, and stops when the loop has not checked in for
    Link.LOOP_STALL_LIMIT_S (1.0 s). A 300 ms stall therefore no longer drops the link (checked first,
    as a new assertion); the stall that must drop it is now 1.3 s."""
    r = await rig()
    await r.body.posture("stand")
    downs = []
    r.body.link.subscribe(lambda n, f: downs.append(n) if n in ("LINK_DOWN", "LINK_UP") else None)
    time.sleep(0.3)                                       # a short stall: the helper keeps the heartbeat
    await asyncio.sleep(0.3)
    assert "LINK_DOWN" not in downs and r.body.link.is_up
    time.sleep(r.body.link.LOOP_STALL_LIMIT_S + 0.3)      # a blocking stall past the limit
    assert await r.wait(lambda s: s.link_up and s.posture == "sit", 4.0)
    assert "LINK_DOWN" in downs and "LINK_UP" in downs
    assert r.body.link.stats["reconnects"] >= 1
    res = await r.body.posture("stand")
    assert res.ok, res.reason
    await r.body.close()


async def test_body_reconnects_after_controller_restart(host):
    """The controller process dies and comes back on the same port: the Link reconnects by itself."""
    from risha_brain.body import Body
    ctl = host()
    b = Body(ctl.url)
    await b.start()
    port = ctl.port
    ctl.stop()
    await asyncio.sleep(0.5)
    assert not b.state.link_up
    from harness import rig as rigmod
    ctl2 = rigmod.Controller("cpp", port, None, "")
    import subprocess
    p = subprocess.Popen([rigmod.HOST_BIN, "--port", str(port), "--quiet"])
    try:
        t_end = time.monotonic() + 8
        while time.monotonic() < t_end and not b.state.link_up:
            await asyncio.sleep(0.05)
        assert b.state.link_up
        res = await b.posture("stand")
        assert res.ok
        await b.close()
    finally:
        p.terminate()
        p.wait(5)
    del ctl2


# ------------------------------------------------------------------ reflexes through SIM_INPUT

async def test_cliff_appears_during_move(rig):
    r = await rig()
    await r.body.posture("stand")
    peak = {"x": -1e9}
    unsub = r.body.link.subscribe(lambda n, f: peak.update(x=max(peak["x"], f["odom_x_mm"])) if n == "STATE" else None)
    task = asyncio.ensure_future(r.body.go(600))
    await asyncio.sleep(0.8)
    x_at = r.body.state.x_mm
    cliff = [0] * RULES["cliff_sensor_count"]                                 # six sensors at revision C (was four)
    cliff[0] = 120
    await r.body.sim_input(cliff_mm=cliff)
    g = await task
    assert not g.ok and g.code == "CLIFF"
    assert await seated_and_off(r, 1.6)
    s = r.body.state
    assert "CLIFF_BOW" in s.inhibits
    assert s.x_mm < x_at + 50                                                 # braked (and backed off)
    # revision C (Q5, spec cliff.backoff_rule): standing, the back-off is backoff_stand_mm, inside the retrace
    # allowance; the reflex then sits with the wheels held: the robot ends behind the point where it stopped
    unsub()
    back = peak["x"] - s.x_mm
    assert RULES["backoff_stand_mm"] - 5 <= back <= RULES["backoff_stand_mm"] + 5, (peak["x"], s.x_mm)
    res = await r.tools.call_tool("go", {"distance_cm": 10})
    assert res.is_error                                                       # seated, and a cliff ahead
    await r.body.sim_input()
    assert await r.wait(lambda s: "CLIFF_BOW" not in s.inhibits, 0.5)
    await r.body.close()


async def test_tilt(rig):
    r = await rig()
    await r.body.posture("stand")
    t0 = time.monotonic()
    await r.body.sim_input(pitch_err_cdeg=2000)
    assert await r.wait(lambda s: "TILT" in s.inhibits, 0.5)
    assert time.monotonic() - t0 > 0.09                                       # 100 ms persistence
    assert await seated_and_off(r, 1.5)
    # 20 deg is also over the slope rule (7 deg for 500 ms), so R24 SLOPE latches 400 ms after TILT and is the
    # last reflex; TILT must have come first. Revision C (R25): slope mode comes on at once at 2 deg
    # (rules.slope_mode_on_cdeg, no delay), so a REFLEX SLOPE_MODE comes before both (rewritten: was
    # reflexes[:2] == ["TILT", "SLOPE"]).
    reflexes = [e["reason"] for e in r.body.events if e["event"] == "REFLEX"]
    st = await r.body.status()
    assert st["last_reflex"] in ("TILT", "SLOPE")
    assert "SLOPE" in r.body.state.inhibits
    assert RULES["slope_mode_on_persist_ms"] == 0 and 2000 >= RULES["slope_mode_on_cdeg"]
    assert reflexes[:1] == ["SLOPE_MODE"], reflexes
    assert [x for x in reflexes if x != "SLOPE_MODE"][:2] == ["TILT", "SLOPE"], reflexes
    await r.body.sim_input()
    assert await r.wait(lambda s: "TILT" not in s.inhibits, 1.6)              # 1000 ms inside the limit
    assert await r.wait(lambda s: "SLOPE" not in s.inhibits, 1.0)             # under 6 deg for 500 ms
    await r.body.close()


async def test_pick_up_during_move(rig):
    r = await rig()
    await r.body.posture("stand")
    task = asyncio.ensure_future(r.body.go(600))
    await asyncio.sleep(0.7)
    await r.body.sim_input(bits=["LOW_ACCELERATION"])
    g = await task
    assert g.code == "HELD"
    assert await r.wait(lambda s: s.controller_state == "HELD", 0.5)
    s = r.body.state
    assert s.speed_mm_s == 0 and s.posture != "sit"                            # wheels off, hips hold
    res = await r.tools.call_tool("look", {"yaw_deg": 20, "pitch_deg": 0})
    assert res.is_error
    await r.body.sim_input()
    t0 = time.monotonic()
    assert await r.wait(lambda s: s.controller_state == "READY", 1.5)         # 1000 ms after put down
    assert time.monotonic() - t0 > 0.9
    assert r.body.state.posture == "stand"            # R14 itself asks for no sit; the hips held
    res = await r.body.go(100)
    assert res.ok, res.reason                                                 # usable again
    await r.body.close()


async def test_fault_latches_and_clears(rig):
    r = await rig()
    await r.body.posture("stand")
    await r.body.sim_input(bits=["SERVO_BUS_SILENT"])
    assert await r.wait(lambda s: "SERVO_BUS" in s.faults and s.controller_state == "FAULT", 0.5)
    assert await seated_and_off(r, 1.5)
    res = await r.body.posture("stand")
    assert not res.ok
    ok, still = await r.body.clear_faults(["SERVO_BUS"])
    assert not ok and still == ["SERVO_BUS"]                                  # the bus is still silent
    await r.body.sim_input()
    await asyncio.sleep(0.1)
    ok, still = await r.body.clear_faults(["SERVO_BUS"])
    assert ok and not still
    assert await r.wait(lambda s: s.controller_state == "READY" and not s.faults, 0.5)
    assert (await r.body.posture("stand")).ok
    await r.body.close()


async def test_stop_button(rig):
    r = await rig()
    await r.body.posture("stand")
    await r.body.sim_input(bits=["STOP_BUTTON"])
    assert await r.wait(lambda s: s.controller_state == "ESTOP" and s.stop_latched, 0.5)
    assert motor_off(r.body)                                                  # outputs off at once
    res = await r.tools.call_tool("stop", {})
    assert not res.is_error                                                   # stop is always allowed
    ok, still = await r.body.clear_faults(["STOP_BUTTON"])
    assert not ok                                                             # still pressed
    await r.body.sim_input()
    ok, still = await r.body.clear_faults(["STOP_BUTTON"])
    assert ok
    assert await r.wait(lambda s: s.controller_state == "READY" and s.posture == "sit", 0.5)
    await r.body.close()


# ------------------------------------------------------------------ undercarriages

# rewritten (revision C): crc was 0x44414F60, the revision B table without hips; now the generated vector
@pytest.mark.parametrize("body,crc,ident", [("none", CRC_NO_HIPS["limits_crc32"], "NOT_PRESENT"),
                                            ("unknown", CRC_NO_HIPS["limits_crc32"], "BAD_CHECKSUM")])
async def test_missing_or_unknown_undercarriage(rig, body, crc, ident):
    r = await rig(body)
    h = r.body.link.hello
    assert h["limits_crc32"] == crc and r.body.link.limits_ok
    assert h["limits_ext_crc32"] == CRC_NO_HIPS["limits_ext_crc32"] and r.body.link.limits_ext_ok
    s = r.body.state
    assert s.body_type == body and s.identity_status == ident
    res = await r.tools.call_tool("posture", {"pose": "stand"})
    assert res.is_error
    ack = await r.body.link.command("POSTURE", pose=1, flags=0, ttl_ms=250)
    assert ack.result == "ERR_UNSUPPORTED_BODY"
    res = await r.tools.call_tool("look", {"yaw_deg": 30, "pitch_deg": 10})  # a seated talker still looks
    assert not res.is_error, res.text
    assert abs(r.body.state.joints_deg["H1"] - 30) < 1
    assert motor_off(r.body)
    await r.body.close()


async def test_wade_body_refused(rig):
    r = await rig("wade")
    assert r.body.state.body_type == "wade" and r.body.link.hello["limits_crc32"] == CRC_NO_HIPS["limits_crc32"]
    for args in ({"pose": "stand"}, {"pose": "tall"}):
        res = await r.tools.call_tool("posture", args)
        assert res.is_error
    assert (await r.body.link.command("LEASE", mask=0x80, lease_ms=500)).ok
    ack = await r.body.link.command("WHEEL_MOVE", distance_mm=100, turn_cdeg=0, speed_mm_s=100,
                                    yaw_rate_dps=YAW, flags=0, ttl_ms=250)
    assert ack.result == "ERR_UNSUPPORTED_BODY" and ack.detail == 2
    assert motor_off(r.body)
    await r.body.close()


# ------------------------------------------------------------------ bad input

async def test_malformed_frame(rig):
    r = await rig()
    link = r.body.link
    st0 = await r.body.status()
    good = codec.encode("GET_STATUS", {"seq": 77})
    bad = bytearray(good)
    bad[2] ^= 0xFF
    link._write(bytes(bad))                                                  # CRC error: dropped, counted
    link._write(codec.encode_raw(0x30, 78, b""))                              # unknown id: ACK ERR_UNKNOWN_ID
    link._write(bytes([0x22] * 200) + b"\x00")                                # oversize
    await asyncio.sleep(0.1)
    st1 = await r.body.status()
    assert st1["rx_errors"] - st0["rx_errors"] == 2
    assert r.body.state.link_up and r.body.state.controller_state == "READY"
    assert (await r.body.posture("stand")).ok                                 # the link carries on (K7)
    await r.body.close()


async def test_out_of_range_command(rig):
    r = await rig()
    link = r.body.link
    with pytest.raises(ValueError):                                           # the brain refuses to send it
        await link.command("LEASE", mask=0x80, lease_ms=2001)
    # what the spine does with it, seen from the raw client (the Link would not send it)
    c = RawClient(r.ctl.port)
    await r.body.close()
    await c.open()
    await c.hello()
    assert await c.cmd("LEASE", mask=0x80, lease_ms=2001) == ("ERR_RANGE", 2)
    assert await c.cmd("WHEEL_MOVE", distance_mm=100, turn_cdeg=0, speed_mm_s=100, yaw_rate_dps=YAW,
                       flags=0, ttl_ms=251) == ("ERR_RANGE", 6)
    assert await c.cmd("JOINT_MOVE", mask=0x04, flags=0, duration_ms=0, ttl_ms=100,
                       target_cdeg=[0, 0, 18001, 0, 0, 0]) == ("ERR_RANGE", 5)
    res_status = (await c.send("GET_STATUS"))[1]
    assert res_status["lease_ms_left"][7] == 0                                # nothing was granted
    await c.close()


async def test_tool_clamps_out_of_range_arguments(rig):
    r = await rig()
    await r.body.posture("stand")
    res = await r.tools.call_tool("look", {"yaw_deg": 400, "pitch_deg": 0})
    assert not res.is_error and "outside" in res.text.lower()
    assert r.body.state.joints_deg["H1"] <= 148.0
    await r.body.close()


# ------------------------------------------------------------------ owner mode on the real controller (review S1)

def _is_error(r) -> bool:
    """CallToolResult.isError (mcp 1.x) or .is_error (mcp 2.x)."""
    return bool(getattr(r, "is_error", None) if hasattr(r, "is_error") else getattr(r, "isError", None))


async def test_owner_mode_server_discloses_on_the_controller_before_any_tool(host, tmp_path):
    """Review S1: the owner-mode body server (brain/risha_brain/mcp_stdio.py, what Claude Code and Remote
    Control talk to) must make the remote-session disclosure on the controller itself before serving a
    tool: the announcement, the violet light accepted by the controller (LIGHTS acknowledged), the eyes'
    violet ring, and `see` refused. Before the fix `see` returned a photo with nothing disclosed."""
    from risha_brain.mcp_stdio import BodyToolServer
    ctl = host()
    bts = BodyToolServer(ctl.url, audit_path=str(tmp_path / "audit.jsonl"))
    try:
        st = await asyncio.wait_for(bts.call("status", {}), 15)
        assert not _is_error(st)
        for _ in range(100):                     # the lights are retried every 1 s until acknowledged
            if bts.policy.remote_disclosed:
                break
            await asyncio.sleep(0.05)
        assert bts.policy.remote_active and bts.policy.remote_disclosed
        assert bts.body.devices.eyes.remote_ring
        spoken = [x["text"] for x in bts.body.devices.speaker.spoken]
        assert any("Remote session" in t for t in spoken), spoken
        lights = [x for x in bts.body.lights_log if x.get("colour") == "VIOLET"]
        assert lights, bts.body.lights_log
        see = await bts.call("see", {"mode": "glance"})
        assert _is_error(see) and not any(getattr(c, "type", "") == "image" for c in see.content), see
        off = await bts.call("light", {"pattern": "off", "colour": "teal"})
        assert _is_error(off)                    # the violet cannot be switched off from the session
    finally:
        await bts.close()
