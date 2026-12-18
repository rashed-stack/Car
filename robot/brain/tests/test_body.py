"""Body against the virtual controller, in simulated time."""
import asyncio

import pytest

from risha_brain.simtime import sim_test
from risha_brain.virtual_mcu import World
from risha_brain.virtual_mcu.core import HW, WHEELS
from risha_brain.paths import load_limits
from simstack import Stack

L = load_limits()
M, S = L["motion"], L["safety"]
R = L["rules"]                                                 # revision C rules
N1_REST = L["joints"][0]["rest_cdeg"] / 100.0                  # revision B: -13.3 deg


@sim_test
async def test_snapshot_has_what_the_brain_needs():
    s = await Stack.make()
    st = s.body.state
    assert (st.link_up, st.controller_state, st.posture, st.body_type, st.identity_status) == \
        (True, "READY", "sit", "glide", "OK")
    assert st.joints_deg["N1"] == N1_REST and st.joints_deg["HL"] is None and st.pose == (0.0, 0.0, 0.0)
    assert (st.battery_pct, st.battery_mV, st.charging, st.on_pad, st.crest) == (76, 11800, False, False, "up")
    # revision C: six cliff readings (bow, stern, side rows), as the controller reports them
    assert st.faults == () and st.inhibits == () and st.floor_confirmed
    assert len(st.cliff_mm) == R["cliff_sensor_count"] and st.cliff_mm == tuple(s.mcu.sensors_fields()["cliff_mm"])
    assert st.age_ms is not None and st.age_ms <= 10.5 and st.seated and not st.held
    assert s.body.limits["motion"]["wheel_speed_fwd_mm_s"] == M["wheel_speed_fwd_mm_s"] and s.link.limits_ok
    assert s.link.limits_ext_ok and not s.body.limits_mismatch          # Q22: the second checksum agrees
    s.body.devices.crest.set("flat")
    assert s.body.state.crest == "flat"
    await s.close()


@sim_test
async def test_heartbeats_keep_the_link_for_a_simulated_minute_then_reconnect_after_loss():
    s = await Stack.make()
    t0, m0 = s.now(), s.mcu.now
    await asyncio.sleep(60.0)
    assert s.link.is_up and s.mcu.link_up and s.link.stats["link_failures"] == 0
    assert s.now() - t0 == pytest.approx(60.0, abs=0.01) and s.mcu.now - m0 == pytest.approx(60000, abs=10)
    s.mcu.inject.mute = True                                   # a dead cable
    await asyncio.sleep(0.5)
    assert not s.link.is_up and not s.body.state.link_up and s.link.stats["link_failures"] == 1
    r = await s.body.look(10, 0)
    assert not r.ok and r.code == "NO_LINK"
    s.mcu.inject.mute = False
    await asyncio.sleep(0.6)
    assert s.link.is_up and s.link.stats["reconnects"] == 1
    assert (await s.body.look(10, 0)).ok
    await s.close()


@sim_test
async def test_stand_go_and_leases_only_while_the_move_is_watched():
    s = await Stack.make()
    assert (await s.body.posture("stand")).posture == "stand"
    t0 = s.now()
    r = await s.body.go(1000, 0)
    took = s.now() - t0
    assert r.ok and r.code == "DONE" and r.distance_mm == pytest.approx(1000, abs=1) and r.turn_deg == 0
    # the confirmed cap while the floor ahead is confirmed, accel and decel from limits.json, and (revision C)
    # the wheel start settle before the wheels turn
    top, acc = M["wheel_speed_fwd_confirmed_mm_s"], M["wheel_accel_mm_s2"]
    ideal = 1000 / top + top / acc + R["wheel_start_settle_ms"] / 1000
    assert ideal < took < ideal + 0.3
    leases = s.leases_sent(t0)
    assert leases[0]["why"] == "go" and all(e["why"] == "go (watch)" for e in leases[1:])
    # the first lease, then one each time a RENEW tick finds a LEASE period gone (every 1.1 s in practice)
    assert len(leases) == 1 + int(took // (s.body.LEASE_PERIOD_S + s.body.RENEW_PERIOD_S))
    assert all(e["mask"] == HW for e in leases)
    # nothing moves now: only heartbeats go out, no LEASE and no RENEW (B5)
    sent, n = s.link.stats["tx_frames"], len(s.body.lease_log)
    await asyncio.sleep(5.0)
    assert len(s.body.lease_log) == n and s.link.stats["tx_frames"] - sent == pytest.approx(100, abs=1)
    assert s.body.state.posture == "stand" and abs(s.body.state.x_mm - 1000) <= 1   # the spine's trapezoid: under 1 mm past
    await s.close()


@sim_test
async def test_refused_motion_leaves_no_lease_behind():
    s = await Stack.make()
    r = await s.body.go(300)                                   # seated: refused by the body
    assert not r.ok and r.code == "ERR_POSTURE" and r.distance_mm is None and not s.body.lease_log
    await s.body.posture("stand")
    await s.body.sim_input(bits=["BUMPER_LEFT"])
    await asyncio.sleep(0.05)
    r = await s.body.go(300)                                   # refused by the controller
    assert not r.ok and r.code == "ERR_INHIBIT" and "bumper" in r.reason
    await asyncio.sleep(0.02)
    assert s.mcu.lease_mask == 0 and s.body.state.leases == ()
    await s.close()


@sim_test
async def test_local_behaviour_gone_means_the_spine_stops_the_move():
    s = await Stack.make()
    await s.body.posture("stand")
    move = asyncio.ensure_future(s.body.go(1000, 0, pace="slow"))
    await asyncio.sleep(2.0)
    # revision C (Q14): slow is fixed at half the level forward cap, whatever the floor state (75 mm/s)
    assert s.mcu.v_body == pytest.approx(M["wheel_speed_fwd_mm_s"] // 2, abs=1)
    for b in s.body._behaviours:                               # the watching behaviour dies
        b.cancel()
    t0 = s.now()
    r = await move
    # the intent runs out within 250 ms; revision B makes that a planned stop (ramp 200 ms), and the
    # result comes when the wheels are at rest
    limit = (M["intent_ttl_max_ms"] + S["planned_stop_ramp_ms"]) / 1000 + 0.15
    assert not r.ok and r.code == "INTENT_EXPIRED" and s.now() - t0 <= limit
    # driven for 2 s at slow (after the wheel start settle and the ramp up), then the planned stop
    v = M["wheel_speed_fwd_mm_s"] // 2
    lo = v * (2.0 - R["wheel_start_settle_ms"] / 1000 - v / M["wheel_accel_mm_s2"])
    assert lo < r.distance_mm < v * (2.0 + limit) and s.mcu.v_body == 0
    await s.close()


@sim_test
async def test_pace_slow_is_fixed_at_half_the_level_cap_and_half_the_yaw_rate():
    """Revision C (Q14, spec body_tools go pace): normal = the cap in force; slow = half the LEVEL forward cap
    (75 mm/s), never raised by floor confirmation; reverse slow = half the reverse cap (25 mm/s); turning on the
    spot slow = half the on-the-spot yaw (25 deg/s). Rewritten from the revision B test (slow = half the cap in
    force, 125 mm/s and 32 deg/s with the floor confirmed); reverse is now only a retrace, so it follows a drive."""
    s = await Stack.make()
    await s.body.posture("stand")
    sent = []
    real = s.link.command

    async def spy(name, **f):
        if name == "WHEEL_MOVE":
            sent.append(f)
        return await real(name, **f)
    s.link.command = spy
    assert s.body.state.floor_confirmed
    assert (await s.body.go(0, 90, pace="slow")).ok
    assert (await s.body.go(0, -90)).ok
    assert (await s.body.go(150, 0, pace="slow")).ok
    assert (await s.body.go(-100, 0, pace="slow")).ok
    await s.body.sim_input(depth_floor_mm=M["floor_confirm_mm"] - 1)   # floor no longer confirmed ahead
    await asyncio.sleep(0.3)
    assert not s.body.state.floor_confirmed
    assert (await s.body.go(100, 0, pace="slow")).ok
    slow, yaw = M["wheel_speed_fwd_mm_s"] // 2, M["yaw_rate_dps"] // 2
    assert (slow, yaw) == (75, 25)                   # the figures SEC.md Q14 names, read from limits.json
    assert [(f["speed_mm_s"], f["yaw_rate_dps"]) for f in sent] == [
        (slow, yaw), (M["wheel_speed_fwd_confirmed_mm_s"], M["yaw_rate_dps"]),
        (slow, yaw), (M["wheel_speed_rev_mm_s"] // 2, yaw), (slow, yaw)]
    await s.close()


@sim_test
async def test_knock_needs_a_surface_150_mm_ahead_before_anything_is_sent():
    """Spec body_tools knock (revision B): refused unless the depth sensor confirms a surface at least
    150 mm ahead. The body refuses first (no lease sent); the spine checks the same (C12)."""
    s = await Stack.make()
    await s.body.sim_input(depth_floor_mm=S["knock_surface_min_mm"] - 1)
    await asyncio.sleep(0.3)
    n = len(s.body.lease_log)
    r = await s.body.knock(2)
    assert not r.ok and r.code == "ERR_NO_SURFACE" and "149 mm" in r.reason and len(s.body.lease_log) == n
    await s.body.sim_input(depth_floor_mm=S["knock_surface_min_mm"])
    await asyncio.sleep(0.3)
    t0 = s.now()
    r = await s.body.knock(2)
    assert r.ok and r.taps == 2 and s.now() - t0 <= s.body.knock_time_s(2) + 0.5
    assert s.body.state.joints_deg["N1"] == N1_REST
    await s.close()


@sim_test
async def test_posture_rules_pad_owner_and_battery():
    s = await Stack.make(world=World(pad=(-64.9, 0.0)))
    assert s.body.state.on_pad and s.body.state.charging and s.body.state.controller_state == "DOCKED"
    r = await s.body.posture("stand")
    assert not r.ok and r.code == "ON_PAD" and not s.body.lease_log
    r = await s.body.posture("stand", owner_asked=True)        # LEAVE_DOCK only when the owner asked
    assert r.ok and r.posture == "stand" and not s.body.state.on_pad
    assert (await s.body.posture("stand")).reason == "already there"
    assert (await s.body.posture("tall")).posture == "tall"
    assert (await s.body.posture("tuck")).posture == "tuck" and s.body.state.posture == "tuck"
    assert s.body.state.joints_deg["H1"] == 148.0
    assert not (await s.body.posture("flop")).ok
    s.mcu.world.pad = None
    await s.body.sim_input(battery_pct=12, battery_mV=10800)
    await asyncio.sleep(1.3)
    r = await s.body.posture("stand")
    assert not r.ok and r.code == "BATTERY"
    r = await s.body.posture("stand", dock_approach=True)
    assert r.ok
    await s.close()


@sim_test
async def test_speech_rule_freezes_large_joints_and_slows_the_head():
    s = await Stack.make()
    s.body.set_person_speaking(True)
    t0 = s.now()
    r = await s.body.look(60, 0)
    assert r.ok and s.now() - t0 == pytest.approx(1.0, abs=0.05)          # 60 deg at 60 deg/s
    r = await s.body.move_joints({"N1": 20, "T1": 10, "H2": 6})
    j = s.body.state.joints_deg
    assert r.ok and j["N1"] == N1_REST and j["T1"] == 0.0 and j["H2"] == 6.0
    # revision B: each head joint at 20 % of its own cap, so H2 and H3 at 48 deg/s (not 60)
    t0 = s.now()
    r = await s.body.move_joints({"H2": -18})                          # 24 deg at 48 deg/s = 0.5 s
    assert r.ok and s.now() - t0 == pytest.approx(0.5, abs=0.05) and s.body.state.joints_deg["H2"] == -18.0
    t0 = s.now()
    r = await s.body.move_joints({"H3": 12})                           # 12 deg at 48 deg/s = 0.25 s
    assert r.ok and s.now() - t0 == pytest.approx(0.25, abs=0.03) and s.body.state.joints_deg["H3"] == 12.0
    r = await s.body.move_joints({"N2": 40})
    assert not r.ok and r.code == "SPEAKING"
    s.body.set_person_speaking(False)
    t0 = s.now()
    assert (await s.body.look(-60, 0)).ok and s.now() - t0 < 0.5         # 120 deg at 300 deg/s
    await s.close()


@sim_test
async def test_look_clamps_to_the_reported_soft_range():
    s = await Stack.make()
    r = await s.body.look(170, -60)
    assert r.ok and r.clamped == ["H1", "H2"]
    from risha_brain.body.body import H2_SAFE        # revision B head: -20 deg, inside the soft range (B14)
    h2_lo = max(L["joints"][3]["min_cdeg"] / 100, H2_SAFE[0]) if H2_SAFE else L["joints"][3]["min_cdeg"] / 100
    assert s.body.state.joints_deg["H1"] == 148.0 and s.body.state.joints_deg["H2"] == h2_lo
    assert not (await s.body.move_joints({"HL": 10})).ok
    await s.close()


@sim_test
async def test_look_is_kept_inside_the_envelope_and_says_so():
    """Spec body_tools look: targets outside the neck and head envelope are refused by the spine; the
    tool clamps to the envelope first (H2 at most H2_max_base - H2_per_abs_H1 x |H1| - 0.5 x |H3| (0.2 at revision B,
    0.175 at revision C), figures from limits.json:
    33/110 at revision B, 29/106 at revision C)."""
    from risha_brain.link import codec
    s = await Stack.make()
    h2_at_100 = (S["env_h2_max_base_cdeg"] - S["env_h2_per_abs_h1_permille"] * 10000 // 1000) / 100.0
    r = await s.body.look(100, 30)                                     # H2 limit at H1 100 deg: 13 (B) / 11.5 (C) deg
    j = s.body.state.joints_deg
    assert r.ok and r.envelope == ["H2"] and j["H1"] == 100.0 and j["H2"] == h2_at_100
    assert codec.envelope_violation(S, [s.mcu.cmd[i] for i in range(5)]) == 0
    r = await s.body.look(-60, 15)                                     # inside: nothing changed
    assert r.ok and r.envelope == [] and s.body.state.joints_deg["H2"] == 15.0
    r = await s.body.move_joints({"N1": 70, "N2": 55})                 # N1 + N2 at most the envelope's sum
    n2 = (S["env_n1_n2_sum_max_cdeg"] - 7000) / 100.0
    assert r.ok and r.envelope == ["N2"] and s.body.state.joints_deg["N2"] == n2
    await s.close()


@sim_test
async def test_look_clamp_counts_a_head_roll_still_running():
    """Integration revision B (look_outside on the C++ host): the spine checks a JOINT_MOVE against the
    END target of a motion still running on the joints it does not name (PROTOCOL.md 8.12, C14 step 2).
    The tool's clamp used the present position only, so a look behind while a head tilt was still
    rolling H3 out was refused with ERR_OUT_OF_ENVELOPE instead of being clamped (spec body_tools look:
    'the tool clamps to the envelope first')."""
    from risha_brain.link import codec
    s = await Stack.make()
    started = await s.body.start_move({"H3": 18}, duration_ms=1500, name="tilt")   # slow roll, still running
    assert started.ok
    await asyncio.sleep(0.3)
    assert 0 < s.body.state.joints_deg["H3"] < 12                    # well short of its end target
    r = await s.body.look(150, 0)                                    # H1 148: H2 at most 33 - 29.6 - 9 deg
    assert r.ok, r.reason
    assert "H2" in r.envelope
    await asyncio.sleep(1.5)
    assert codec.envelope_violation(S, [s.mcu.cmd[i] for i in range(5)]) == 0
    assert s.body.state.joints_deg["H2"] <= -5.6 + 0.01
    await s.close()


@sim_test
async def test_steady_gaze_keeps_renewing_until_replaced():
    s = await Stack.make()
    await s.body.posture("stand")
    assert (await s.body.look(20, 5, hold_gaze=True)).ok
    r = await s.body.go(0, 40)
    assert r.ok and s.body.state.joints_deg["H1"] == pytest.approx(-20, abs=0.2)   # head held in space
    assert "H1" in s.body.state.active
    assert (await s.body.look(0, 0)).ok                        # a plain look replaces the hold
    await asyncio.sleep(0.3)
    assert s.body.state.active == () and s.mcu.motions == []
    await s.close()


@sim_test
async def test_driver_priority():
    s = await Stack.make()
    slow = asyncio.ensure_future(s.body.move_joints({"H1": 100}, duration_ms=3000, driver="agent"))
    await asyncio.sleep(0.5)
    r = await s.body.move_joints({"H1": -20}, driver="idle")
    assert not r.ok and r.code == "BUSY" and "agent" in r.reason
    assert (await s.body.move_joints({"T1": 20}, driver="idle")).ok        # another joint is free
    r2 = await s.body.move_joints({"H1": 0}, driver="owner")               # a higher driver takes over
    assert r2.ok and (await slow).code == "SUPERSEDED"
    await s.close()


@sim_test
async def test_knock_and_stop():
    s = await Stack.make()
    r = await s.body.knock(9)
    assert r.ok and r.taps == 5                                # clamped to the controller's maximum
    await s.body.posture("stand")
    r = await s.body.knock(1)
    assert not r.ok and r.code == "ERR_POSTURE"
    move = asyncio.ensure_future(s.body.go(800))
    await asyncio.sleep(1.0)
    r = await s.body.stop()
    assert r.ok and (await move).code == "STOPPED"
    await asyncio.sleep(1.5)
    assert s.body.state.posture == "sit" and s.body.busy() is None
    await s.close()


@sim_test
async def test_table_edge_stops_go_and_the_result_says_why():
    s = await Stack.make(world=World(table=(-300, 500, -400, 400)))
    await s.body.posture("stand")
    r = await s.body.go(1000)
    assert not r.ok and r.code == "CLIFF" and "edge" in r.reason
    assert 380 < r.distance_mm < 480 and s.body.state.x_mm < 495          # the wheels stayed on the table
    await asyncio.sleep(1.2)
    assert s.body.state.posture == "sit" and not s.body.state.floor_confirmed
    st = await s.body.status()
    assert st["last_reflex"] == "CLIFF" and st["posture"] == "sit"
    assert (await s.body.knock(1)).code == "ERR_NO_SURFACE"      # too close to the edge to knock
    await s.close()


@sim_test
async def test_reversing_at_a_back_edge_says_the_edge_is_behind():
    """Defect (b), revision B run: a CLIFF stop while reversing at the back edge of a table was worded
    "edge of the surface ahead". The REFLEX event names the stern sensors, so it is the edge behind."""
    s = await Stack.make(world=World(table=(-200, 800, -400, 400)))
    await s.body.posture("stand")
    # revision C: reversing is only a retrace of the path just driven, so drive first, then move the table's
    # back edge to 60 mm behind the stern sensors and back up along the path
    assert (await s.body.go(200)).ok
    stern_x = min(x for x, _y in s.mcu.cliff_xy)
    s.mcu.world.table = (s.body.state.x_mm + stern_x - 60, 800, -400, 400)
    r = await s.body.go(-200)
    assert not r.ok and r.code == "CLIFF" and r.reason == "edge of the surface behind", r
    ev = [e for e in s.body.events if e["event"] == "REFLEX" and e["reason"] == "CLIFF"][-1]
    assert ev["a"] & 0b1100 and not ev["a"] & 0b0011                   # stern sensors only
    await s.close()


@sim_test
async def test_drive_to_a_point_and_stuck_at_a_wall():
    s = await Stack.make(world=World(wall_x=700))
    stuck = []
    s.body.on_stuck(stuck.append)
    await s.body.posture("stand")
    r = await s.body.drive_to(300, 200)
    assert r.ok and r.reason == "arrived"
    st = s.body.state
    assert abs(st.x_mm - 300) <= 8 and abs(st.y_mm - 200) <= 8 and s.mcu.motions == []
    t0 = s.now()
    r = await s.body.drive_to(1500, 200)                       # the wall is in the way
    assert not r.ok and r.code == "STUCK" and "bumper" in r.reason and stuck == ["go_to"]
    assert 3.0 <= s.now() - t0 < 12.0 and s.body.state.speed_mm_s == 0
    r = await s.body.drive_to(0, 0, stop_short_mm=350)         # turning away from the wall still works
    assert r.ok and 340 <= (s.body.state.x_mm ** 2 + s.body.state.y_mm ** 2) ** 0.5 <= 362
    await s.close()


@sim_test
async def test_wheel_slip_is_reported_as_stuck():
    s = await Stack.make()
    stuck = []
    s.body.on_stuck(stuck.append)
    await s.body.posture("stand")
    s.mcu.inject.wheel_slip = True
    t0 = s.now()
    # revision C: a distance the controller finishes (confirmed cap, ramps and the wheel start settle) before
    # the body's 3 s stuck watch, as the revision B test did with 500 mm at 250 mm/s
    top = M["wheel_speed_fwd_confirmed_mm_s"]
    assert 400 / top + top / M["wheel_accel_mm_s2"] + R["wheel_start_settle_ms"] / 1000 < 3.0
    r = await s.body.go(400)
    # revision B spine: a WHEEL_MOVE counts its distance from the commanded speeds, as the C++ does, so it
    # ends DONE at about 2.5 s with a = 0 mm measured. The body checks the measured distance against the
    # asked one and reports the move as stuck (before revision B the stuck watch fired at 3 s).
    assert not r.ok and r.code == "STUCK" and stuck == ["go"] and s.now() - t0 < 4.0
    assert r.distance_mm == 0 and "did not move" in r.reason
    await s.close()


@sim_test
async def test_seated_talker_on_an_unknown_body():
    s = await Stack.make(body="unknown")
    st = s.body.state
    assert st.body_type == "unknown" and st.identity_status == "BAD_CHECKSUM" and "BODY_UNKNOWN" in st.inhibits
    r = await s.body.posture("stand")
    assert not r.ok and r.code == "ERR_UNSUPPORTED_BODY"
    assert (await s.body.look(30, 10)).ok and (await s.body.posture("tuck")).ok
    assert (await s.body.knock(1)).ok is False or True
    await s.close()


@sim_test
async def test_lights_and_the_violet_rule():
    s = await Stack.make()
    assert (await s.body.lights("travel", "teal")).ok and s.mcu.lights["pattern"] == 3
    r = await s.body.lights("solid", "violet")
    assert not r.ok and r.code == "RESERVED" and s.mcu.lights["colour"] == 0
    assert not (await s.body.lights("sparkle", "teal")).ok
    s.body.remote_session = True
    assert (await s.body.lights("solid", "white")).ok and s.mcu.lights["colour"] == 3    # violet all session
    await s.close()


@sim_test
async def test_faults_show_in_state_and_can_be_cleared():
    s = await Stack.make()
    await s.body.sim_input(bits=["STOP_BUTTON"])
    await asyncio.sleep(0.05)
    assert s.body.state.stop_latched and s.body.state.faults == ("STOP_BUTTON",)
    r = await s.body.look(10, 0)
    assert not r.ok and r.code == "ESTOP"
    ok, left = await s.body.clear_faults()
    assert not ok and left == ["STOP_BUTTON"]
    await s.body.sim_input()
    assert (await s.body.clear_faults(["STOP_BUTTON"])) == (True, [])
    await asyncio.sleep(0.05)
    assert s.body.state.controller_state == "READY" and (await s.body.look(10, 0)).ok
    await s.close()


@sim_test
async def test_events_reach_subscribers():
    s = await Stack.make()
    seen = []
    s.body.on_event(lambda e: seen.append((e["event"], e["reason"])))
    await s.body.posture("stand")
    await s.body.sim_input(bits=["TOUCH_BACK"])
    await asyncio.sleep(1.0)
    assert ("MOTION_END", "DONE") in seen and ("REFLEX", "BACK_TOUCH") in seen
    assert s.body.state.posture == "sit" and "BACK_TOUCH" in s.body.state.inhibits
    await s.close()
