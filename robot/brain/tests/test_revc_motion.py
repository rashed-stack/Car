"""Revision C motion rules on the virtual safety controller (APPLY.md step 8). Every figure is read from
limits.json ("motion", "rules") or from the regenerated vectors; none is quoted here."""
from harness import H, HW, N1, NECK_HEAD, WHEELS
from risha_brain.link import codec
from risha_brain.paths import load_limits
from risha_brain.virtual_mcu.core import FLT, INH, PO, POSE, ROW_BOW, ROW_SIDE, ROW_STERN, SSF

L = load_limits()
M = L["motion"]
R = L["rules"]
TICK = L["link"]["loop_period_ms"]
RE_SLOPE_MODE = codec.ENUMS["reason"]["SLOPE_MODE"]


def _drive(h, mm):
    """Drive mm forward and wait for the end of the move."""
    n = len(h.m.event_log)
    assert h.wheel_move(distance=mm)[0] == "OK"
    h.run_until(lambda: any(e["name"] == "MOTION_END" for e in h.m.event_log[n:]), renew=WHEELS, lease=HW)


# ------------------------------------------------------------------ link

def test_hello_below_proto_minor_min_is_refused():
    h = H(hello=False)
    lo = codec.CONSTANTS["proto_minor_min"] - 1
    assert lo >= 0
    assert h.hello(minor=lo)[1]["result"] == codec.ENUMS["result"]["ERR_VERSION"] and not h.m.link_up
    assert h.hello()[1]["result"] == 0 and h.m.link_up


def test_limits_ext_pages_carry_the_figures_the_checksum_covers():
    h = H()
    first = h.cmd("GET_LIMITS_EXT", page=0)
    assert first[0] == "LIMITS_EXT"
    pages, values, got = first[1]["pages"], [], []
    for p in range(pages):
        name, f = h.cmd("GET_LIMITS_EXT", page=p)
        assert name == "LIMITS_EXT" and f["page"] == p and f["pages"] == pages
        values += f["values"][:f["count"]]
        got.append(f)
    assert values == codec.limits_ext_values(L)
    assert codec.reported_limits_ext_crc32(codec.limits_crc32(L, 1), got) == codec.limits_ext_crc32(L, 1)


# ------------------------------------------------------------------ posture for travel (C9)

def test_wheels_move_only_in_stand_and_say_the_posture():
    assert R["travel_posture_mask"] == 1 << PO["STAND"]
    h = H()
    h.lease(HW)
    assert h.wheel_move(distance=50) == ("ERR_POSTURE", PO["SIT"])
    h.stand("TALL")
    assert h.wheel_move(distance=50) == ("ERR_POSTURE", PO["TALL"])
    assert h.ack("WHEEL_VELOCITY", v_mm_s=50, yaw_rate_cdps=0, flags=0, ttl_ms=250) == ("ERR_POSTURE", PO["TALL"])
    h.stand()
    assert h.wheel_move(distance=50)[0] == "OK"


# ------------------------------------------------------------------ reverse only as a retrace (C9a)

def test_reverse_is_a_retrace_capped_at_the_allowance_max():
    h = H()
    h.stand()
    assert h.wheel_move(distance=-10, speed=M["wheel_speed_rev_mm_s"]) == ("ERR_REVERSE_NOT_RETRACE", 0)
    _drive(h, R["retrace_allowance_max_mm"] + 200)
    allow = int(h.m.retrace_mm)
    assert allow == R["retrace_allowance_max_mm"]
    assert h.wheel_move(distance=-(allow + 1), speed=M["wheel_speed_rev_mm_s"]) == \
        ("ERR_REVERSE_NOT_RETRACE", allow)
    # a turning reverse is never a retrace
    assert h.wheel_move(distance=-10, turn=500, speed=M["wheel_speed_rev_mm_s"])[0] == "ERR_REVERSE_NOT_RETRACE"
    assert h.wheel_move(distance=-allow, speed=M["wheel_speed_rev_mm_s"])[0] == "OK"


def test_a_turn_on_the_spot_spends_the_retrace_allowance():
    h = H()
    h.stand()
    _drive(h, 100)
    assert h.m.retrace_mm >= 99
    n = len(h.m.event_log)
    assert h.wheel_move(turn=9000)[0] == "OK"
    h.run_until(lambda: any(e["name"] == "MOTION_END" for e in h.m.event_log[n:]), renew=WHEELS, lease=HW)
    assert int(h.m.retrace_mm) == 0
    assert h.wheel_move(distance=-10, speed=M["wheel_speed_rev_mm_s"]) == ("ERR_REVERSE_NOT_RETRACE", 0)


# ------------------------------------------------------------------ arc rule

def test_speed_and_yaw_together_only_inside_the_arc_caps():
    h = H()
    h.stand()
    arc_v = R["arc_wheel_speed_mm_s"]
    res, det = h.ack("WHEEL_VELOCITY", v_mm_s=arc_v, yaw_rate_cdps=(R["arc_yaw_dps"] + 10) * 100, flags=0,
                     ttl_ms=250)
    assert res == "OK_CLAMPED" and det & (1 << codec.BITFIELDS["clamp_detail_wheels"]["YAW_RATE"])
    top = 0.0
    for _ in range(int(600 / TICK)):
        h.run(TICK, renew=WHEELS)
        top = max(top, h.m.v_body)
    assert 0 < top <= h.m.arc_speed_cap() + 0.01


def test_arc_to_spin_keeps_the_arc_cap_while_moving_forward():
    """SPEC_ISSUES RC-7 (firmware C-12; found by the integration differential scenario c_arc_and_spin_caps): from an
    arc to a spin the other way, the turn stays at the arc cap while the body still moves forward, and no wheel
    speeds up faster than the acceleration rule."""
    import math
    h = H()
    h.stand()
    for _ in range(int(1200 / 50)):
        h.ack("WHEEL_VELOCITY", v_mm_s=M["wheel_speed_fwd_confirmed_mm_s"], yaw_rate_cdps=M["yaw_rate_dps"] * 100,
              flags=0, ttl_ms=250)
        h.run(50, renew=WHEELS)
    worst_yaw, worst_up = 0.0, 0.0
    prev = (h.m.vl, h.m.vr)
    for k in range(int(1000 / TICK)):
        if k % (50 // TICK) == 0:
            h.ack("WHEEL_VELOCITY", v_mm_s=0, yaw_rate_cdps=-M["yaw_rate_dps"] * 100, flags=0, ttl_ms=250)
        h.run(TICK, renew=WHEELS)
        if h.m.v_c > 0 and h.m.d_c != 0:
            worst_yaw = max(worst_yaw, abs(math.degrees(h.m.d_c / h.m.half_track)))
        for a, b in zip(prev, (h.m.vl, h.m.vr)):
            if a * b >= 0 and abs(b) > abs(a):
                worst_up = max(worst_up, (abs(b) - abs(a)) * 1000.0 / TICK)
        prev = (h.m.vl, h.m.vr)
    assert 0 < worst_yaw <= R["arc_yaw_dps"] + 0.01
    assert worst_up <= M["wheel_accel_mm_s2"] + 0.5


def test_turn_caps_are_whole_mm_s_rim_speeds_rounded_down_as_the_firmware():
    """SPEC_ISSUES RC-8: the spin cap and a WHEEL_MOVE turn cap are rim speeds in whole mm/s rounded down
    (firmware yaw_rim_cap), so a 90 deg spin takes as long on both controllers (it was 50 ms shorter here)."""
    import math
    h = H()
    h.stand()
    for _ in range(int(1500 / 50)):
        h.ack("WHEEL_VELOCITY", v_mm_s=0, yaw_rate_cdps=M["yaw_rate_dps"] * 100, flags=0, ttl_ms=250)
        h.run(50, renew=WHEELS)
    want = math.floor(math.radians(M["yaw_rate_dps"]) * h.m.half_track)
    assert abs(h.m.d_c) == want
    h2 = H()
    h2.stand()
    assert h2.wheel_move(turn=9000, yaw=M["yaw_rate_dps"])[0] == "OK"
    top = 0.0
    for _ in range(int(1500 / TICK)):
        h2.run(TICK, renew=WHEELS, lease=HW)
        top = max(top, abs(h2.m.d_c))
    assert top == want


def test_motors_cut_standing_on_a_level_floor_do_not_start_slope_mode():
    """SPEC_ISSUES RC-9 (integration differential scenarios stop_button_while_driving, battery_critical): the
    stop button cuts the motors while standing; the hips fold, but the floor is level, so no slope mode."""
    h = H()
    h.stand()
    h.run(300)
    n = len(h.m.event_log)
    h.sim(bits=["STOP_BUTTON"])
    h.run(200)
    assert not h.m.slope_mode
    assert not any(e["name"] == "REFLEX" and e.get("reason") == RE_SLOPE_MODE for e in h.m.event_log[n:])


# ------------------------------------------------------------------ wheel start settle

def test_wheels_wait_the_start_settle_after_the_hips_stop():
    h = H()
    h.stand()                                   # a hip move restarts the settle (spec slope_mode.entry_rule)
    t_hips = h.m.settle_t0
    assert h.wheel_move(distance=200)[0] == "OK" and h.m.settling()
    h.run_until(lambda: h.m.v_body > 0, renew=WHEELS, lease=HW)
    assert h.m.now - t_hips >= R["wheel_start_settle_ms"]


def test_sim_status_shows_settle_slope_mode_and_retrace():
    h = H()
    h.stand()
    _drive(h, 100)
    f = h.m.sim_status_fields()
    assert f["flags"] & SSF["RETRACE_ACTIVE"] and f["retrace_allowance_mm"] == int(h.m.retrace_mm)
    h.sim(pitch_err_cdeg=R["slope_mode_on_cdeg"] + 10)
    h.run(R["slope_mode_on_persist_ms"] + 3 * TICK)
    assert h.m.sim_status_fields()["flags"] & SSF["SLOPE_MODE"]
    assert any(x[0] == "SIM_STATUS" for x in h.frames)


# ------------------------------------------------------------------ slope mode (13.3)

def test_slope_mode_lowers_tall_refuses_tall_and_caps_speed_and_spin():
    h = H()
    h.stand("TALL")
    h.sim(pitch_err_cdeg=R["slope_mode_on_cdeg"] + 10)
    h.run(R["slope_mode_on_persist_ms"] + 3 * TICK)
    assert h.m.slope_mode and h.m.inhibit & INH["SLOPE_MODE"]
    r = h.events("REFLEX")[-1]
    assert h.reason(r) == "SLOPE_MODE"
    h.run_until(lambda: h.m.rsit is None and h.posture_name() == "STAND")
    h.lease(HW)
    assert h.ack("POSTURE", pose=POSE["TALL"], flags=0, ttl_ms=250) == ("ERR_POSTURE", PO["STAND"])
    assert h.m.speed_cap(1.0) <= R["slope_mode_speed_mm_s"]
    assert h.m.yaw_cap_dps() == R["slope_mode_spin_dps"]
    # off again only after slope_mode_off_persist_ms under slope_mode_off_cdeg
    h.sim(pitch_err_cdeg=R["slope_mode_off_cdeg"] - 10)
    h.run(R["slope_mode_off_persist_ms"] - 2 * TICK)
    assert h.m.slope_mode
    h.run(4 * TICK)
    assert not h.m.slope_mode


# ------------------------------------------------------------------ six cliffs, the side row, stale readings

def test_side_cliff_stops_both_ways_with_its_own_reason():
    assert R["cliff_sensor_count"] == 6
    h = H()
    h.stand()
    assert h.wheel_move(distance=600)[0] == "OK"
    h.run(800, renew=WHEELS, lease=HW)
    assert h.m.v_body > 0
    trig = h.m.cliff_trigger_dmm(4) / 10.0
    h.sim(cliff_mm=[0, 0, 0, 0, int(trig) + 2, 0])
    h.run_until(lambda: h.events("REFLEX"), limit_ms=200, renew=WHEELS)
    r = h.events("REFLEX")[-1]
    assert h.reason(r) == "CLIFF_SIDE" and r["a"] == 1 << 4
    assert h.reason(h.ends()[-1]) == "CLIFF_SIDE"            # the drive ends with the side reason too
    assert h.m.inhibit & INH["CLIFF_BOW"] and h.m.inhibit & INH["CLIFF_STERN"]


def test_a_stale_cliff_sensor_counts_as_no_floor_then_raises_a_fault():
    h = H()
    h.stand()
    h.sim(cliff_stale=1 << 4)
    h.run(R["cliff_stale_ms"] + 3 * TICK)
    assert h.m.cliff_stale_now & (1 << 4)
    assert h.events("REFLEX") and h.m.inhibit & (INH["CLIFF_BOW"] | INH["CLIFF_STERN"])
    h.run(R["cliff_stale_fault_ms"] + 2 * TICK)
    assert h.m.faults & FLT["CLIFF_SENSOR"]


def test_sim_input_stalled_joint_raises_servo_stall_and_goes_limp():
    h = H()
    h.sim(stalled=1 << 0)
    h.joint_move({0: 3000})
    h.run_until(lambda: h.m.faults & FLT["SERVO_STALL"], renew=N1, limit_ms=L["joints"][0]["stall_ms"] + 200)
    assert h.m.limp & 1 and h.status()["fault_joints"] & 1


# ------------------------------------------------------------------ knock bench gate

def test_knock_is_refused_dev_only_on_the_robot_build():
    assert R["knock_enabled"] == 0
    h = H(host_build=False)
    h.lease(NECK_HEAD)
    assert h.ack("KNOCK", taps=2, ttl_ms=250) == ("ERR_DEV_ONLY", 0)


# ------------------------------------------------------------------ CHECK-MIND M2, M3: one test per rule and layer

def test_wheel_hold_during_every_hip_move_posture_and_reflex_sit():
    """M2 (mutation V01): the wheels are held, and SIM_STATUS says WHEEL_HOLD, through every hip move: a commanded
    posture change and the hip phase of a reflex sit."""
    h = H()
    h.lease(HW)
    h.ok("POSTURE", pose=POSE["STAND"], flags=0, ttl_ms=250)
    seen = []
    h.run_until(lambda: seen.append((h.m.wheel_hold, h.m.sim_status_fields()["flags"] & SSF["WHEEL_HOLD"]))
                or (h.m.posture == PO["STAND"] and not h.m.wheel_hold), renew=HW, lease=HW)
    assert any(a and b for a, b in seen), "no wheel hold seen during SIT to STAND"
    assert h.cmd("STOP")[0] == "ACK"
    hips = []
    h.run_until(lambda: hips.append((h.m.wheel_hold, h.m.sim_status_fields()["flags"] & SSF["WHEEL_HOLD"]))
                if h.m.rsit is not None and h.m.rsit.phase == "hips" else h.m.rsit is None and h.m.posture == PO["SIT"])
    assert hips and all(a and b for a, b in hips), "the reflex sit's hip move must hold the wheels on every tick"


def test_sit_done_bound_ends_a_sit_whose_hips_stop_progressing():
    """M2 (mutation V11), spec posture.sit_done_rule, as the firmware's fix_p02 test: hip servos at 1 deg/s move
    under 1 deg in sit_no_progress_ms, so past the planned arrival + margin the sit ends unpowered where the hips
    stopped, at most sit_no_progress_ms (+ two ticks) later; not sit_give_up_ms later."""
    h = H()
    h.stand()
    h.m.inject.hip_rate_cdps = 100.0
    assert h.cmd("STOP")[0] == "ACK"
    h.run_until(lambda: h.m.rsit is not None and h.m.rsit.planned, limit_ms=2000)
    deadline = h.m.rsit.deadline
    h.run_until(lambda: not h.m.motor_enable, limit_ms=R["sit_give_up_ms"] + 5000)
    assert h.m.now <= deadline + R["sit_no_progress_ms"] + 2 * TICK, (h.m.now, deadline)
    # rests unpowered where the hips stopped, short of the sit angle (the hips stay where they are)
    assert abs(h.m.meas[6] - L["poses"]["hips"]["sit_cdeg"]) > L["reflex"]["hip_pose_tolerance_cdeg"]


def test_edge_backoff_in_reverse_stays_inside_the_retrace_allowance():
    """M2 (mutation V13), spec cliff.backoff_rule: driving slowly from rest, the retrace allowance at a bow trip is
    under backoff_stand_mm; the reflex backs off no further than that allowance."""
    h = H()
    h.stand()
    assert h.wheel_move(distance=600, speed=15)[0] == "OK"
    h.run_until(lambda: h.m.retrace_mm >= R["backoff_stand_mm"] / 2, renew=WHEELS, lease=HW)
    allow = h.m.retrace_mm
    assert allow < R["backoff_stand_mm"]
    assert h.m.backoff_limit_mm(-1) == min(R["backoff_stand_mm"], int(allow))
    h.sim(cliff_mm=[int(h.m.cliff_trigger_dmm(0) / 10.0) + 2, 0, 0, 0, 0, 0])
    h.run_until(lambda: h.m.inhibit & INH["CLIFF_BOW"], renew=WHEELS)
    h.run_until(lambda: h.m.v_body == 0)
    x_peak = h.m.odom_x
    h.run_until(lambda: h.m.rsit is None)
    back = x_peak - h.m.odom_x
    assert 0.5 * allow < back <= allow + 1.0, (back, allow)


def test_no_backoff_in_tall_layer_1_the_decision():
    """M3 (mutation V10): in TALL no cliff trip of any row, moving or parked, gives a back-off direction; standing,
    a parked stern trip does (the call is live). Tested without the figure: with a TALL figure the size of the
    STAND one, a parked stern trip in TALL still does not move the wheels."""
    h = H()
    h.stand()
    assert h.m.edge_backoff_dir(False, ROW_STERN, ROW_STERN) == 1
    h.stand("TALL")
    assert all(h.m.edge_backoff_dir(bool(mv), r, n) == 0 for mv in (0, 1) for r in range(8) for n in range(8))
    h.m.R = dict(h.m.R, backoff_tall_mm=R["backoff_stand_mm"])        # layer 2 taken away for this test only
    x0 = h.m.odom_x
    h.sim(cliff_mm=[0, 0, int(h.m.cliff_trigger_dmm(2) / 10.0) + 2, 0, 0, 0])
    h.run_until(lambda: h.m.inhibit & INH["CLIFF_STERN"])
    h.run_until(lambda: h.m.rsit is None)
    assert abs(h.m.odom_x - x0) < 0.5 and h.posture_name() == "SIT"


def _cliffs(h, *sensors):
    """SIM_INPUT cliff readings: the named sensors (0, 1 bow; 2, 3 stern; 4, 5 side) read 200 mm, beyond their
    trigger in every posture (as the firmware tests); the others read 0."""
    assert all(200 * 10 > max(h.m.M["cliff_trigger_dmm"] + h.m.R["cliff_trigger_side_dmm"]) for _ in sensors)
    return [200 if s in sensors else 0 for s in range(6)]


def test_no_backoff_toward_a_row_with_no_floor_layer_1_the_decision():
    """CHECK-MIND M103, spec cliff.backoff_rule and cliff.stationary_trip, layer 1 by direct call: standing, a
    moving bow or side trip with the stern row off gives no reverse, a parked stern trip with the bow or side row
    off gives no forward (each beside the same call that does give a direction: the calls are live)."""
    h = H()
    h.stand()
    assert h.m.edge_backoff_dir(False, ROW_STERN, ROW_STERN) == 1
    assert h.m.edge_backoff_dir(False, ROW_STERN, ROW_STERN | ROW_BOW) == 0
    assert h.m.edge_backoff_dir(False, ROW_STERN, ROW_STERN | ROW_SIDE) == 0
    assert h.wheel_move(distance=600)[0] == "OK"
    h.run_until(lambda: h.m.v_c > 0, renew=WHEELS, lease=HW)
    assert h.m.edge_backoff_dir(True, ROW_BOW, ROW_BOW) == -1
    assert h.m.edge_backoff_dir(True, ROW_BOW, ROW_BOW | ROW_STERN) == 0
    assert h.m.edge_backoff_dir(True, ROW_SIDE, ROW_SIDE | ROW_STERN) == 0
    assert h.m.edge_backoff_dir(True, ROW_BOW | ROW_STERN, ROW_BOW | ROW_STERN) == 0


def test_no_backoff_toward_a_row_with_no_floor_layer_1_whole_chain():
    """CHECK-MIND M103, layer 1 through the whole chain, as the firmware's
    revc_no_backoff_toward_a_row_with_no_floor_each_layer: (a) the stern row is off before the drive; a bow trip
    while driving forward decides no back-off and the wheels do not reverse; (b) the bow row is off before standing;
    a parked stern trip decides no back-off and the wheels do not drive forward. With layer 2 in place a wrong
    decision moves no wheel, so the test also reads the decision the reflex took (edge_dir_last)."""
    h = H()
    h.sim(cliff_mm=_cliffs(h, 2))                                    # no floor behind, seen while seated
    h.run(60)
    h.stand()
    assert h.m.cliff_rows & ROW_STERN
    assert h.wheel_move(distance=800)[0] == "OK"
    h.run(1000, renew=WHEELS, lease=HW)
    assert h.m.v_body > 0 and h.m.retrace_mm > R["backoff_stand_mm"]   # a reverse would be allowed but for the row
    h.sim(cliff_mm=_cliffs(h, 0, 2))
    h.run_until(lambda: h.m.inhibit & INH["CLIFF_BOW"], renew=WHEELS)
    h.run_until(lambda: h.m.v_body == 0)
    x_peak = h.m.odom_x
    h.run_until(lambda: h.m.rsit is None)
    assert h.m.edge_dir_last == 0
    assert x_peak - h.m.odom_x < 0.5 and h.posture_name() == "SIT"
    h = H()
    h.sim(cliff_mm=_cliffs(h, 1))                                    # no floor ahead, seen while seated
    h.run(60)
    h.stand()
    assert h.m.cliff_rows & ROW_BOW
    x0 = h.m.odom_x
    h.sim(cliff_mm=_cliffs(h, 1, 3))
    h.run_until(lambda: h.m.inhibit & INH["CLIFF_STERN"])
    h.run_until(lambda: h.m.rsit is None)
    assert h.m.edge_dir_last == 0
    assert abs(h.m.odom_x - x0) < 0.5 and h.posture_name() == "SIT"


def test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2():
    """CHECK-MIND M103, layer 2 (the back-off's own stop on the other row), both ways: a parked stern trip drives
    forward, and stops short when the bow row or a side sensor (M202) trips as the wheels start; a moving bow trip reverses, and stops
    short when the stern row trips as the wheels start reversing. Without the second trip the forward back-off
    goes most of backoff_stand_mm (the case is live)."""
    def forward(second):
        h = H()
        h.stand()
        x0, d1 = h.m.odom_x, None
        h.sim(cliff_mm=_cliffs(h, 2))
        for _ in range(3000):
            h.run(h.m.tick_ms)
            if d1 is None and h.m.v_c > 0:
                d1 = h.m.edge_dir_last
                if second is not None:
                    h.sim(cliff_mm=_cliffs(h, second, 2))
            if d1 is not None and h.m.rsit is None:
                break
        return d1, h.m.odom_x - x0, h.posture_name()
    d1, full, pose = forward(None)
    assert d1 == 1 and full > 0.5 * R["backoff_stand_mm"] and pose == "SIT"
    for second in (0, 4, 5):                     # the bow row, and each side sensor (CHECK-MIND M202)
        d1, short, pose = forward(second)
        assert d1 == 1 and 0.0 <= short < 0.4 * R["backoff_stand_mm"] and pose == "SIT", (second, short)
    h = H()
    h.stand()
    assert h.wheel_move(distance=800)[0] == "OK"
    h.run(1000, renew=WHEELS, lease=HW)
    h.sim(cliff_mm=_cliffs(h, 0))
    h.run_until(lambda: h.m.inhibit & INH["CLIFF_BOW"], renew=WHEELS)
    h.run_until(lambda: h.m.v_body == 0)
    x_peak = h.m.odom_x
    h.run_until(lambda: h.m.v_c < 0)
    assert h.m.edge_dir_last == -1
    h.sim(cliff_mm=_cliffs(h, 0, 2))
    h.run_until(lambda: h.m.rsit is None)
    assert x_peak - h.m.odom_x < 0.4 * R["backoff_stand_mm"] and h.posture_name() == "SIT", x_peak - h.m.odom_x



def test_m304_the_edge_observer_after_a_second_trip():
    """CHECK-MIND M304, as the firmware's revc_edge_observer_after_a_second_trip: the observer (edge_dir_last, the
    direction the reflex sit is given; it moves nothing) is cleared at each new trip and recorded before the sit's
    early return. (a) A parked stern trip gives +1; the bow row trips as the forward back-off starts: that trip
    decides no back-off, so the observer reads 0 (not the first trip's +1). (b) Standing and held (a hand on the
    left grip): a parked stern trip decides +1 and the sit is only remembered (start_reflex_sit's early return while
    held): the observer reads +1 although nothing moves; the sit runs when the hand lets go."""
    h = H()
    h.stand()
    h.sim(cliff_mm=_cliffs(h, 2))
    h.run_until(lambda: h.m.v_c > 0)
    assert h.m.edge_dir_last == 1
    h.sim(cliff_mm=_cliffs(h, 0, 2))
    h.run_until(lambda: h.m.inhibit & INH["CLIFF_BOW"])
    assert h.m.edge_dir_last == 0
    h.run_until(lambda: h.m.rsit is None)
    assert h.m.edge_dir_last == 0 and h.posture_name() == "SIT"
    h = H()
    h.stand()
    h.sim(bits=["GRIP_LEFT"])
    h.run_until(lambda: h.m.inh_held)
    x0 = h.m.odom_x
    h.sim(bits=["GRIP_LEFT"], cliff_mm=_cliffs(h, 2))
    h.run_until(lambda: h.m.cliff_rows & ROW_STERN)
    assert h.m.rsit is None and h.m.sit_pending and h.posture_name() == "STAND"     # the early return
    assert h.m.edge_dir_last == 1
    h.run(200)
    assert abs(h.m.odom_x - x0) < 0.5                            # held: nothing moved for it
    h.sim(bits=[], cliff_mm=_cliffs(h, 2))
    h.run_until(lambda: h.posture_name() == "SIT", limit_ms=10000)

def test_no_backoff_in_tall_layer_2_the_figure():
    """M3: in TALL the back-off may go rules.backoff_tall_mm (0), forward or in reverse; standing, backoff_stand_mm."""
    h = H()
    h.stand()
    assert h.m.backoff_limit_mm(1) == R["backoff_stand_mm"]
    h.stand("TALL")
    assert h.m.backoff_limit_mm(1) == R["backoff_tall_mm"] == 0
    assert h.m.backoff_limit_mm(-1) == 0
