"""Revision C (protocol 2.1): every new field, message, refusal and checksum.

Each figure is read from design/spec.json, limits.json or messages.json; no revision C number is typed here except the
wire positions the protocol itself assigns (ids, enum values, bit numbers), which are what the firmware and the brain
must agree on."""
import copy
import json
import os
import struct
import subprocess
import sys
import zlib

import pytest

import gen_limits
import ref_codec as rc
from conftest import ROOT, SPEC


def vec(vectors, kind):
    return [v for v in vectors["vectors"] if v["kind"] == kind]


def by_name(vectors):
    return dict((v["name"], v) for v in vectors["vectors"])


def stand_state(**kw):
    st = {"inhibit": 0, "posture": rc.ENUMS["posture"]["STAND"], "slope_mode": False, "floor_confirmed": False, "allowance_mm": 0}
    st.update(kw)
    return st


def move(distance, turn=0, speed=None, yaw=None, limits=None):
    return {"flags": 0, "ttl_ms": 100, "distance_mm": distance, "turn_cdeg": turn,
            "speed_mm_s": speed if speed is not None else limits["motion"]["wheel_speed_fwd_mm_s"],
            "yaw_rate_dps": yaw if yaw is not None else limits["motion"]["yaw_rate_dps"]}


def velocity(v, yaw_cdps=0):
    return {"flags": 0, "ttl_ms": 100, "v_mm_s": v, "yaw_rate_cdps": yaw_cdps}


# ---------------------------------------------------------------- version step 2.0 -> 2.1

def test_protocol_is_2_1_with_minimum_minor_1(catalogue):
    assert (catalogue["protocol"]["major"], catalogue["protocol"]["minor"]) == (2, 1)
    assert catalogue["constants"]["proto_minor_min"] == 1
    assert rc.spine_hello_result(2, 0) == "ERR_VERSION"
    assert rc.spine_hello_result(2, 1) == "OK"
    assert rc.spine_hello_result(2, 2) == "OK"
    assert rc.spine_hello_result(1, 9) == "ERR_VERSION"
    assert rc.spine_hello_result(2, 1, alive=False) == "ERR_NO_LINK"
    assert rc.spine_hello_result(2, 0, alive=False) == "ERR_VERSION"


def test_version_vectors(vectors, limits):
    vs = vec(vectors, "version")
    assert len(vs) == 12
    for v in vs:
        if "brain" in v:
            assert rc.spine_hello_result(v["brain"][0], v["brain"][1], v["alive"]) == v["expect_result"], v["name"]
        else:
            got = rc.brain_hello_ack_verdict(bytes.fromhex(v["hello_ack_payload_hex"]), limits, v["body_type"])
            assert got == v["expect_verdict"], v["name"]
    verdicts = set(v.get("expect_verdict") for v in vs) - {None}
    assert verdicts == {"OK", "OLD_SPINE", "REFUSED", "LIMITS_MISMATCH", "LIMITS_EXT_MISMATCH"}


def test_hello_ack_grows_by_limits_ext_crc32_at_the_end(catalogue, vectors, limits):
    m = rc.MESSAGES_BY_NAME["HELLO_ACK"]
    assert m["fields"][-1]["name"] == "limits_ext_crc32" and m["fields"][-1]["type"] == "u32"
    n20 = catalogue["constants"]["hello_ack_v20_size"]
    assert m["payload_size_max"] == n20 + 4
    # every 2.0 field keeps its offset: the 2.0 HELLO_ACK is a prefix of the 2.1 one
    v = by_name(vectors)
    new = bytes.fromhex(v["version_hello_ack_ok"]["hello_ack_payload_hex"])
    old = bytes.fromhex(v["version_hello_ack_old_spine_2_0"]["hello_ack_payload_hex"])
    assert len(new) == n20 + 4 and len(old) == n20 and new[:n20] == old
    assert new[-4:] == struct.pack("<I", rc.limits_ext_crc32(limits, 1))
    assert struct.pack("<I", rc.limits_crc32(limits, 1)) in old


def test_old_spine_hello_ack_is_recognised(limits, catalogue):
    n = catalogue["constants"]["hello_ack_v20_size"]
    assert rc.brain_hello_ack_verdict(b"\x00" * n, limits, 1) == "OLD_SPINE"
    assert rc.brain_hello_ack_verdict(b"\x00" * (n + 1), limits, 1) == "BAD_LENGTH"


# ---------------------------------------------------------------- LIMITS_EXT and limits_ext_crc32

def test_limits_ext_covers_every_must_also_cover_group(spec, limits):
    ext = limits["limits_ext"]
    cover = spec["realtime_controller"]["limits_checksum"]["must_also_cover"]
    assert [g["group"] for g in ext["groups"]] == [line.split(":")[0] for line in cover]
    assert sum(g["count"] for g in ext["groups"]) == ext["count"] == len(ext["fields"])
    first = 0
    for g in ext["groups"]:
        assert g["first"] == first and g["count"] > 0
        first += g["count"]
    assert ext["pages"] == -(-ext["count"] // ext["page_values"])
    paths = [p for p, _ in ext["fields"]]
    assert len(set(paths)) == len(paths)
    # every value is the figure at its path, and every revision C rule figure is covered
    for path, value in ext["fields"]:
        assert rc.limits_path_get(limits, path) == value, path
    for key in limits["rules"]:
        if isinstance(limits["rules"][key], list):
            for i in range(len(limits["rules"][key])):
                assert "rules.%s[%d]" % (key, i) in paths, key
        else:
            assert "rules." + key in paths, key
    for key in limits["reflex"]:
        assert "reflex." + key in paths
    for key in limits["link"]:
        assert "link." + key in paths


def test_limits_ext_pages_and_message(limits, vectors, catalogue):
    ext = limits["limits_ext"]
    m = rc.MESSAGES_BY_NAME["LIMITS_EXT"]
    assert (m["id"], rc.MESSAGES_BY_NAME["GET_LIMITS_EXT"]["id"]) == (0x86, 0x07)
    assert rc.MESSAGES_BY_NAME["GET_LIMITS_EXT"]["response"] == "LIMITS_EXT"
    assert catalogue["constants"]["limits_ext_page_values"] == ext["page_values"]
    assert catalogue["constants"]["limits_ext_pages"] == ext["pages"]
    assert catalogue["constants"]["limits_ext_count"] == ext["count"]
    assert m["payload_size_max"] <= catalogue["framing"]["max_payload"]
    v = by_name(vectors)
    got = []
    for page in range(ext["pages"]):
        f = v["limits_ext_page_%d" % page]["fields"]
        assert f == dict(rc.limits_ext_page_fields(limits, page), seq=f["seq"])
        assert f["pages"] == ext["pages"]
        got += f["values"][:f["count"]]
        assert all(x == 0 for x in f["values"][f["count"]:])
    assert got == [val for _, val in ext["fields"]]
    assert "limits_ext_page_%d" % ext["pages"] not in v


def test_limits_ext_crc32_covers_the_308_bytes_and_every_figure(limits, vectors):
    blob = rc.limits_blob(limits, 1)
    assert len(blob) == 308
    vals = [val for _, val in limits["limits_ext"]["fields"]]
    assert rc.limits_ext_crc32(limits, 1) == zlib.crc32(blob + struct.pack("<%di" % len(vals), *vals)) & 0xFFFFFFFF
    for v in vec(vectors, "checksum"):
        assert v["limits_crc32"] == rc.limits_crc32(limits, v["body_type"])
        assert v["limits_ext_crc32"] == rc.limits_ext_crc32(limits, v["body_type"])
    assert rc.limits_ext_crc32(limits, 1) != rc.limits_ext_crc32(limits, 0)
    # changing one extended figure changes limits_ext_crc32 and leaves limits_crc32 alone
    for path, _ in limits["limits_ext"]["fields"][::7]:
        changed = copy.deepcopy(limits)
        node, key = changed, path
        parts = path.split(".")
        for part in parts[:-1]:
            node = node[part.split("[")[0]]
            for idx in part.split("[")[1:]:
                node = node[int(idx.rstrip("]"))]
        last = parts[-1]
        if "[" in last:
            node = node[last.split("[")[0]]
            node[int(last.split("[")[1].rstrip("]"))] += 1
        else:
            node[last] += 1
        assert rc.limits_ext_crc32(changed, 1) != rc.limits_ext_crc32(limits, 1), path


def test_hello_ack_vectors_carry_both_checksums(limits, vectors):
    for v in vectors["vectors"]:
        if v["kind"] == "frame" and v["message"] == "HELLO_ACK" and v["fields"]["result"] == 0 \
                and not v["name"].startswith(("min_", "max_")):
            bt = v["fields"]["body_type"]
            assert v["fields"]["limits_crc32"] == rc.limits_crc32(limits, bt), v["name"]
            assert v["fields"]["limits_ext_crc32"] == rc.limits_ext_crc32(limits, bt), v["name"]


# ---------------------------------------------------------------- new enum values, bits and messages

def test_new_codes_have_their_wire_values(catalogue):
    E, B = catalogue["enums"], catalogue["bitfields"]
    assert E["result"]["ERR_REVERSE_NOT_RETRACE"] == 0x20
    assert (E["reason"]["CLIFF_SIDE"], E["reason"]["RETRACE_LIMIT"], E["reason"]["SLOPE_MODE"]) == (24, 25, 26)
    assert B["inhibit"]["SLOPE_MODE"] == 17
    assert (B["cliff_sensors"]["SIDE_LEFT"], B["cliff_sensors"]["SIDE_RIGHT"]) == (4, 5)
    assert E["stop_kind"] == {"NONE": 0, "EMERGENCY": 1, "PLANNED": 2, "SLOWING": 3, "POWER_CUT": 4}
    assert B["sim_status_flags"] == {"SLOPE_MODE": 0, "RETRACE_ACTIVE": 1, "BACKOFF": 2, "WHEEL_HOLD": 3, "SETTLE": 4}
    # the old values did not move
    assert E["result"]["ERR_OUT_OF_ENVELOPE"] == 0x1F and B["inhibit"]["BOOTING"] == 16
    assert (B["cliff_sensors"]["BOW_LEFT"], B["cliff_sensors"]["STERN_RIGHT"]) == (0, 3)


def test_six_cliff_readings_on_the_wire(catalogue, limits):
    n = catalogue["constants"]["cliff_sensor_count"]
    assert n == limits["rules"]["cliff_sensor_count"] == len(catalogue["bitfields"]["cliff_sensors"])
    for name in ("SENSORS", "SIM_INPUT"):
        f = [x for x in rc.MESSAGES_BY_NAME[name]["fields"] if x["name"] == "cliff_mm"][0]
        assert f["count"] == n, name
    si = [x["name"] for x in rc.MESSAGES_BY_NAME["SIM_INPUT"]["fields"]]
    assert si[-2:] == ["stalled", "cliff_stale"]


def test_sim_input_stalled_and_cliff_stale_ranges(vectors):
    v = by_name(vectors)
    f = v["sim_input_stalled_h2_stale_stern_right"]["fields"]
    assert f["stalled"] == 1 << rc.BITFIELDS["joint_bits"]["H2"]
    assert f["cliff_stale"] == 1 << rc.BITFIELDS["cliff_sensors"]["STERN_RIGHT"]
    assert rc.decode(bytes.fromhex(v["sim_input_stalled_h2_stale_stern_right"]["hex"])) == ("SIM_INPUT", f)
    r = v["range_sim_input_cliff_stale_bit_6"]
    assert r["kind"] == "range"
    bad = dict(v["sim_input_defaults"]["fields"])
    bad.pop("seq")
    bad["cliff_stale"] = 1 << 6
    idx = [f["name"] for f in rc.MESSAGES_BY_NAME["SIM_INPUT"]["fields"]].index("cliff_stale") + 1
    assert [p[0] for p in rc.validate("SIM_INPUT", bad)] == [idx] == [r["expect_detail"]]
    bad["cliff_stale"] = (1 << 6) - 1
    assert rc.validate("SIM_INPUT", bad) == []
    bad["stalled"] = 1 << len(rc.BITFIELDS["joint_bits"])
    assert rc.validate("SIM_INPUT", bad) != []


def test_sim_status_is_host_only_and_periodic(catalogue, limits, vectors):
    host_first = catalogue["constants"]["host_id_first"]
    hosted = [m["name"] for m in catalogue["messages"] if m["id"] >= host_first]
    assert hosted == ["SIM_STATUS"]
    m = rc.MESSAGES_BY_NAME["SIM_STATUS"]
    assert m["id"] == host_first and m["direction"] == "spine_to_brain"
    assert catalogue["constants"]["sim_status_period_ms"] == 2 * limits["link"]["loop_period_ms"]
    names = [f["name"] for f in m["fields"]]
    for want in ("t_ms", "torque_cap_permille", "current_cap_mA", "light_pattern", "light_ms_left", "stop_kind",
                 "brake_mm_s2", "flags", "retrace_allowance_mm"):
        assert want in names
    v = by_name(vectors)
    knock = v["sim_status_knock_final_approach"]["fields"]
    assert knock["torque_cap_permille"][0] == limits["safety"]["knock_n1_torque_permille"]
    slope = v["sim_status_slope_emergency_stop"]["fields"]
    assert slope["stop_kind"] == rc.ENUMS["stop_kind"]["EMERGENCY"]
    assert slope["brake_mm_s2"] == limits["rules"]["slope_mode_brake_mm_s2"]
    assert slope["flags"] & (1 << rc.BITFIELDS["sim_status_flags"]["SLOPE_MODE"])
    idle = v["sim_status_idle"]["fields"]
    assert idle["torque_cap_permille"] == [j.get("torque_cap_permille", 0) for j in limits["joints"]]
    assert idle["current_cap_mA"] == [j.get("current_cap_mA", 0) for j in limits["joints"]]


def test_message_count_and_ids_are_unique(catalogue):
    ids = [m["id"] for m in catalogue["messages"]]
    assert len(ids) == len(set(ids)) == 32
    assert sum(1 for m in catalogue["messages"] if m["direction"] == "brain_to_spine") == 20


# ---------------------------------------------------------------- rules block: every figure from the spec

def test_rules_block_reads_the_spec(spec, limits):
    sl = spec["safety_limits"]
    w, c, kn = sl["wheels"], sl["cliff"], sl["knock"]
    r, m = limits["rules"], limits["motion"]
    # arc rule
    assert r["arc_yaw_dps"] == w["arc_rule"]["yaw_rate_deg_s"]
    assert r["arc_wheel_speed_mm_s"] == m["wheel_speed_fwd_mm_s"] and r["arc_boost"] == 0
    # slope mode
    sm = w["slope_mode"]
    assert r["slope_mode_on_cdeg"] == round(sm["threshold_deg"] * 100)
    assert r["slope_mode_off_cdeg"] == round(sm["release_deg"] * 100)
    assert r["slope_mode_on_persist_ms"] == sm["persistence_ms"]
    assert r["slope_mode_off_persist_ms"] == sm["release_persistence_ms"]
    assert r["slope_mode_speed_mm_s"] == round(sm["speed_m_s"] * 1000)
    assert r["slope_mode_spin_dps"] == sm["turn_on_the_spot_yaw_deg_s"]
    assert r["slope_mode_brake_mm_s2"] == round(sm["brake_m_s2"] * 1000)
    assert r["slope_mode_boost"] == (1 if sm["floor_confirmed_boost"] else 0)
    assert r["wheel_start_settle_ms"] == sm["start_settle_ms"]
    code = gen_limits.POSTURE_CODE
    assert r["slope_mode_posture_mask"] == sum(1 << code[p] for p in sm["poses_allowed"])
    # retrace rule and back-off
    rv = w["reverse_rule"]
    assert rv["mode"] == "retrace" and r["reverse_yaw_dps"] == 0
    assert r["retrace_allowance_max_mm"] == rv["allowance_max_mm"]
    assert r["retrace_heading_tol_cdeg"] == round(rv["heading_tolerance_deg"] * 100)
    bp = c["backoff_by_pose_mm"]
    assert (r["backoff_sit_mm"], r["backoff_stand_mm"], r["backoff_tall_mm"]) == (bp["seated"], bp["standing"], bp["tall"])
    assert r["backoff_no_allowance_mm_s"] == round(rv["reflex_backoff_speed_m_s"] * 1000)
    # travel poses
    assert r["travel_posture_mask"] == sum(1 << code[p] for p in w["travel_poses"]["poses"])
    # knock surface tolerance
    assert r["knock_surface_tolerance_mm"] == kn["surface_tolerance_mm"]
    assert (r["knock_reach_below_mm"], r["knock_reach_above_mm"]) == (kn["reach_band_mm"]["below"], kn["reach_band_mm"]["above"])
    # side expected floor and trigger
    side = c["expected_floor_distance_mm"]["side"]
    poses = ("seated", "standing", "tall")
    assert r["cliff_floor_side_dmm"] == [round(side[p] * 10) for p in poses]
    assert r["cliff_trigger_side_dmm"] == [round((side[p] + c["drop_beyond_expected_mm"]) * 10) for p in poses]
    # stale readings
    st = c["stale_reading"]
    assert (r["cliff_stale_readings"], r["cliff_stale_ms"]) == (st["stale_after_readings"], st["stale_after_ms"])
    # finding G4: the single-gap limit and the cliff read schedule are in limits.json
    lt = spec["realtime_controller"]["loop_timing"]
    assert r["max_single_gap_ms"] == lt["max_single_gap_ms"]
    assert r["cliff_read_period_ms"] == c["sensor_sample_period_ms"]
    assert r["loop_design_limit_ms"] == lt["design_limit_period_ms"]


def test_posture_codes_match_the_catalogue():
    for name, code in gen_limits.POSTURE_CODE.items():
        assert rc.ENUMS["posture"][name.upper()] == code


def test_bench_gated_values_are_named_decisions(limits, spec):
    r = limits["rules"]
    assert r["knock_enabled"] == 0 and r["backoff_no_allowance_enabled"] == 0
    decided = dict((d["key"], d["why"]) for d in limits["decisions"])
    assert "rules.knock_enabled" in decided and "rules.backoff_no_allowance_enabled" in decided
    assert "knock stays disabled" in spec["safety_limits"]["knock"]["bench_gate"]
    assert spec["safety_limits"]["wheels"]["reverse_rule"]["reflex_backoff_without_allowance"] == "disabled until bench gate"


# ---------------------------------------------------------------- wheels: STAND only, retrace, arc, slope mode

def test_wheel_check_vectors(limits, vectors):
    vs = vec(vectors, "wheel_check")
    assert len(vs) >= 20
    for v in vs:
        res, detail, caps = rc.wheel_command_check(limits, v["command"], v["fields"], v["state"])
        assert (res, detail) == (v["expect_result"], v["expect_detail"]), v["name"]
        assert caps == v.get("caps"), v["name"]


def test_wheels_refused_outside_stand(limits, spec):
    P = rc.ENUMS["posture"]
    travel = spec["safety_limits"]["wheels"]["travel_poses"]["poses"]
    assert travel == ["stand"]
    for name, code in P.items():
        for cmd, f in (("WHEEL_MOVE", move(100, limits=limits)), ("WHEEL_VELOCITY", velocity(100))):
            res, detail, _ = rc.wheel_command_check(limits, cmd, f, stand_state(posture=code))
            if name == "STAND":
                assert res == "OK", (cmd, name)
            else:
                assert (res, detail) == ("ERR_POSTURE", code), (cmd, name)


def test_reverse_is_retrace_only(limits):
    rmax = limits["rules"]["retrace_allowance_max_mm"]
    rev = limits["motion"]["wheel_speed_rev_mm_s"]
    # no allowance: any reverse refused, detail 0
    assert rc.wheel_command_check(limits, "WHEEL_MOVE", move(-10, speed=rev, limits=limits), stand_state())[:2] == \
        ("ERR_REVERSE_NOT_RETRACE", 0)
    assert rc.wheel_command_check(limits, "WHEEL_VELOCITY", velocity(-rev), stand_state())[:2] == ("ERR_REVERSE_NOT_RETRACE", 0)
    # within the allowance and straight: allowed at the reverse cap
    res, _, caps = rc.wheel_command_check(limits, "WHEEL_MOVE", move(-rmax, speed=rev, limits=limits), stand_state(allowance_mm=rmax))
    assert res == "OK" and caps["speed_mm_s"] == rev
    # longer than the allowance
    assert rc.wheel_command_check(limits, "WHEEL_MOVE", move(-81, speed=rev, limits=limits), stand_state(allowance_mm=80))[:2] == \
        ("ERR_REVERSE_NOT_RETRACE", 80)
    # a reverse with a turn
    assert rc.wheel_command_check(limits, "WHEEL_MOVE", move(-50, turn=1000, speed=rev, limits=limits),
                                  stand_state(allowance_mm=rmax))[:2] == ("ERR_REVERSE_NOT_RETRACE", rmax)
    assert rc.wheel_command_check(limits, "WHEEL_VELOCITY", velocity(-rev, 100), stand_state(allowance_mm=rmax))[:2] == \
        ("ERR_REVERSE_NOT_RETRACE", rmax)


def test_retrace_allowance_builds_and_clears(limits):
    r = limits["rules"]
    t = rc.Retrace(limits)
    assert t.allowance == 0
    assert t.forward(150) == 150
    assert t.forward(500) == r["retrace_allowance_max_mm"]
    assert t.reverse(50) == r["retrace_allowance_max_mm"] - 50
    assert t.forward(100, heading_change_cdeg=r["retrace_heading_tol_cdeg"]) == r["retrace_allowance_max_mm"]
    assert t.forward(10, heading_change_cdeg=r["retrace_heading_tol_cdeg"] + 1) == 0
    for cause in rc.Retrace.CLEARED_BY:
        t.forward(100)
        t.clear(cause)
        assert t.allowance == 0, cause
    t.forward(100)
    # slip beyond the percentage clears it; within it keeps it
    pct = r["retrace_slip_permille"] // 10
    assert t.odometry_check(100 + pct, 100, 0, 0) == 100
    assert t.odometry_check(100 + pct + 1, 100, 0, 0) == 0
    t.forward(100)
    assert t.odometry_check(100, 100, 0, r["retrace_slip_cdeg"] + 1) == 0


def test_arc_caps(limits):
    r, m = limits["rules"], limits["motion"]
    yaw = (m["yaw_rate_dps"]) * 100
    res, detail, caps = rc.wheel_command_check(limits, "WHEEL_VELOCITY", velocity(m["wheel_speed_fwd_confirmed_mm_s"], yaw),
                                               stand_state(floor_confirmed=True))
    assert res == "OK_CLAMPED" and detail == 3
    assert caps == {"speed_mm_s": r["arc_wheel_speed_mm_s"], "yaw_dps": r["arc_yaw_dps"], "boost": 0}
    assert r["arc_wheel_speed_mm_s"] < m["wheel_speed_fwd_confirmed_mm_s"]
    # turning on the spot keeps the full yaw cap
    res, detail, caps = rc.wheel_command_check(limits, "WHEEL_VELOCITY", velocity(0, yaw), stand_state())
    assert res == "OK" and caps["yaw_dps"] == m["yaw_rate_dps"]
    # straight with the floor confirmed keeps the boost
    res, _, caps = rc.wheel_command_check(limits, "WHEEL_VELOCITY", velocity(m["wheel_speed_fwd_confirmed_mm_s"]),
                                          stand_state(floor_confirmed=True))
    assert res == "OK" and caps["boost"] == 1


def test_slope_mode_caps(limits):
    r, m = limits["rules"], limits["motion"]
    st = stand_state(slope_mode=True, floor_confirmed=True)
    res, detail, caps = rc.wheel_command_check(limits, "WHEEL_VELOCITY", velocity(m["wheel_speed_fwd_confirmed_mm_s"]), st)
    assert res == "OK_CLAMPED" and caps["speed_mm_s"] == r["slope_mode_speed_mm_s"] and caps["boost"] == 0
    res, detail, caps = rc.wheel_command_check(limits, "WHEEL_VELOCITY", velocity(0, m["yaw_rate_dps"] * 100), st)
    assert res == "OK_CLAMPED" and caps["yaw_dps"] == r["slope_mode_spin_dps"]
    res, detail, caps = rc.wheel_command_check(limits, "WHEEL_MOVE", move(0, turn=9000, limits=limits), st)
    assert caps["yaw_dps"] == r["slope_mode_spin_dps"]
    assert r["slope_mode_brake_mm_s2"] < m["wheel_brake_mm_s2"]


def test_slope_mode_refuses_tall(limits):
    P = rc.ENUMS["posture"]
    assert rc.posture_slope_check(limits, P["TALL"], True) == ("ERR_POSTURE", P["TALL"])
    assert rc.posture_slope_check(limits, P["TALL"], False) is None
    assert rc.posture_slope_check(limits, P["STAND"], True) is None
    assert rc.posture_slope_check(limits, P["SIT"], True) is None


def test_slope_mode_starts_at_once_and_ends_after_the_hold(limits):
    r = limits["rules"]
    on, off = r["slope_mode_on_cdeg"], r["slope_mode_off_cdeg"]
    s = rc.SlopeMode(limits)
    assert not s.step(on - 1, 0, 5)
    assert s.step(on, 0, 5)                      # the first reading at the threshold starts it
    assert s.step(off, 0, 5)                     # at the release angle it stays on
    t = 0
    while t + 5 < r["slope_mode_off_persist_ms"]:
        assert s.step(off - 1, 0, 5)
        t += 5
    assert not s.step(off - 1, 0, 5)
    # roll counts too (the sum of squares)
    s2 = rc.SlopeMode(limits)
    assert s2.step(int(on / 2 ** 0.5) + 1, int(on / 2 ** 0.5) + 1, 5)


def test_wheel_inhibit_bits_still_apply(limits):
    B = rc.BITFIELDS["inhibit"]
    st = stand_state(inhibit=1 << B["CLIFF_BOW"])
    assert rc.wheel_command_check(limits, "WHEEL_MOVE", move(100, limits=limits), st)[0] == "ERR_INHIBIT"
    st = stand_state(inhibit=1 << B["SLOPE_MODE"])
    assert rc.wheel_command_check(limits, "WHEEL_MOVE", move(100, limits=limits), st)[0] == "OK"


# ---------------------------------------------------------------- cliff: six sensors, side row, stale readings

def test_cliff_vectors(limits, vectors):
    vs = vec(vectors, "cliff")
    assert len(vs) >= 40
    for v in vs:
        assert rc.cliff_evaluate(limits, v["posture"], v["cliff_mm"], v["stale_ms"]) == v["expect"], v["name"]


def test_cliff_trigger_for_every_sensor_and_pose(limits):
    m, r = limits["motion"], limits["rules"]
    for posture in range(3):
        for i, row in enumerate(rc.CLIFF_ROWS):
            trig = (r["cliff_trigger_side_dmm"][posture] if row == "side"
                    else m["cliff_trigger_dmm"][(0 if row == "bow" else 3) + posture])
            at = [0] * 6
            at[i] = trig // 10
            past = list(at)
            past[i] = trig // 10 + 1
            assert rc.cliff_evaluate(limits, posture, at, [0] * 6)["sensors"] == 0, (posture, i)
            assert rc.cliff_evaluate(limits, posture, past, [0] * 6)["sensors"] == 1 << i, (posture, i)


def test_side_row_sets_both_row_bits(limits):
    B = rc.BITFIELDS["inhibit"]
    both = (1 << B["CLIFF_BOW"]) | (1 << B["CLIFF_STERN"])
    for i in (4, 5):
        mm = [0] * 6
        mm[i] = 200
        out = rc.cliff_evaluate(limits, 1, mm, [0] * 6)
        assert out["inhibit"] == both and out["reason"] == "CLIFF_SIDE"
        mm[i] = 255
        assert rc.cliff_evaluate(limits, 1, mm, [0] * 6)["reason"] == "NO_FLOOR"
    # a side trip blocks every wheel command, forward, reverse and turn
    st = stand_state(inhibit=both, allowance_mm=100)
    for cmd, f in (("WHEEL_MOVE", move(100, limits=limits)), ("WHEEL_MOVE", move(0, turn=9000, limits=limits)),
                   ("WHEEL_VELOCITY", velocity(-20))):
        assert rc.wheel_command_check(limits, cmd, f, st)[0] == "ERR_INHIBIT"


def test_stale_reading_counts_as_no_reading_then_faults(limits):
    r = limits["rules"]
    stale = [0] * 6
    stale[2] = r["cliff_stale_ms"] - 1
    assert rc.cliff_evaluate(limits, 1, [0] * 6, stale)["sensors"] == 0
    stale[2] = r["cliff_stale_ms"]
    out = rc.cliff_evaluate(limits, 1, [0] * 6, stale)
    assert out["sensors"] == 1 << 2 and out["reason"] == "NO_FLOOR" and not out["fault"]
    stale[2] = r["cliff_stale_ms"] + r["cliff_stale_fault_ms"]
    assert rc.cliff_evaluate(limits, 1, [0] * 6, stale)["fault"]
    assert r["cliff_stale_ms"] == r["cliff_stale_readings"] * r["cliff_read_period_ms"]


def test_edge_to_brake_includes_one_late_tick(limits, spec):
    s, r = limits["safety"], limits["rules"]
    c = spec["safety_limits"]["cliff"]
    assert s["cliff_edge_to_brake_ms"] == (r["cliff_read_period_ms"] * s["cliff_confirm_readings"] + r["max_single_gap_ms"]
                                           + c["sensor_latency_ms"] + s["cliff_reaction_ms"])
    assert r["max_single_gap_ms"] == 2 * limits["link"]["loop_period_ms"]


def test_backoff_by_pose(limits):
    r = limits["rules"]
    assert rc.backoff_mm(limits, 0, 100) == r["backoff_sit_mm"] == 0
    assert rc.backoff_mm(limits, 1, 100) == min(r["backoff_stand_mm"], 100)
    assert rc.backoff_mm(limits, 1, 5) == 5
    assert rc.backoff_mm(limits, 2, 100) == r["backoff_tall_mm"] == 0
    # without an allowance the back-off is compiled off (bench gate)
    assert rc.backoff_mm(limits, 1, 0) == 0
    on = copy.deepcopy(limits)
    on["rules"]["backoff_no_allowance_enabled"] = 1
    assert rc.backoff_mm(on, 1, 0) == r["backoff_stand_mm"]


# ---------------------------------------------------------------- knock gate

def test_knock_is_bench_gated_off_outside_the_host_build(limits):
    bf = rc.BITFIELDS["build_flags"]
    assert rc.knock_gate(limits, 0) == ("ERR_DEV_ONLY", 0)
    assert rc.knock_gate(limits, 1 << bf["DEV_BUILD"]) == ("ERR_DEV_ONLY", 0)
    assert rc.knock_gate(limits, 1 << bf["DEV_JUMPER"]) == ("ERR_DEV_ONLY", 0)
    assert rc.knock_gate(limits, (1 << bf["DEV_BUILD"]) | (1 << bf["DEV_JUMPER"])) is None
    assert rc.knock_gate(limits, 1 << bf["HOST_BUILD"]) is None
    on = copy.deepcopy(limits)
    on["rules"]["knock_enabled"] = 1
    assert rc.knock_gate(on, 0) is None


# ---------------------------------------------------------------- scenarios and frames of revision C

def test_revision_c_scenarios_quote_the_rules(limits, vectors):
    v = by_name(vectors)
    E = rc.ENUMS
    names = [x["name"] for x in vec(vectors, "scenario") if x["name"].startswith("scn_c_")]
    assert len(names) == 10
    tall = v["scn_c_wheels_refused_in_tall"]
    assert any(e["message"] == "ACK" and e["match"].get("result") == E["result"]["ERR_POSTURE"]
               and e["match"].get("detail") == E["posture"]["TALL"] for e in tall["expect"])
    side = v["scn_c_side_cliff"]
    assert any(e["message"] == "EVENT" and e["match"].get("reason") == E["reason"]["CLIFF_SIDE"] for e in side["expect"])
    slope = v["scn_c_slope_mode_caps"]
    assert any(e["message"] == "EVENT" and e["match"].get("reason") == E["reason"]["SLOPE_MODE"] for e in slope["expect"])
    retr = v["scn_c_reverse_is_retrace"]
    assert any(e["message"] == "ACK" and e["match"].get("result") == E["result"]["ERR_REVERSE_NOT_RETRACE"] for e in retr["expect"])
    old = v["scn_c_old_brain_hello"]
    assert any(e["message"] == "HELLO_ACK" and e["match"].get("result") == E["result"]["ERR_VERSION"] for e in old["expect"])


def test_c9_scenarios_fit_the_revision_c_rules(limits, vectors):
    """Firmware hand-over C-9 (fixed by the integration lane, 2026-12-16). The envelope guard scenario must start
    inside the revision C envelope (it started at H2 30 deg, refused, so the guard was never exercised), and its
    end window must follow the guard tick the reference envelope gives. The stale-cliff reflex window counts from
    the sensor's last fresh reading: it opens one read period before cliff_stale_ms after SIM_INPUT, never more."""
    v = by_name(vectors)
    S, ru = limits["safety"], limits["rules"]
    g = v["scn_b_envelope_guard_stops_two_motions"]
    first = next(s for s in g["steps"] if s["send"] == "JOINT_MOVE")
    h2 = first["fields"]["target_cdeg"][3]
    n1r, n2r = limits["poses"]["neck_rest_cdeg"][:2]       # the seated setup holds the neck at rest
    assert rc.envelope_violation(S, [n1r, n2r, 0, h2, 0]) == 0
    assert h2 > S["env_h2_max_base_cdeg"] - 1000          # high enough that the sinking H2 meets the H1 limit
    ends = [e for e in g["expect"] if e["match"].get("reason") == rc.ENUMS["reason"]["OUT_OF_ENVELOPE"]]
    assert len(ends) == 2 and all(e["window_ms"][0] > 320 for e in ends)
    st = v["scn_c_stale_cliff_reading"]
    reflex = next(e for e in st["expect"] if e["match"].get("reason") == rc.ENUMS["reason"]["NO_FLOOR"])
    assert reflex["window_ms"][0] == ru["cliff_stale_ms"] - ru["cliff_read_period_ms"]
    assert reflex["window_ms"][1] <= ru["cliff_stale_ms"] + 30


def test_revision_c_frames(vectors, limits):
    v = by_name(vectors)
    E = rc.ENUMS
    assert v["ack_err_posture_wheels_tall"]["fields"]["result"] == E["result"]["ERR_POSTURE"]
    assert v["ack_err_reverse_not_retrace"]["fields"]["result"] == E["result"]["ERR_REVERSE_NOT_RETRACE"]
    assert v["event_reflex_cliff_side"]["fields"]["reason"] == E["reason"]["CLIFF_SIDE"]
    assert v["event_reflex_slope_mode"]["fields"]["reason"] == E["reason"]["SLOPE_MODE"]
    assert v["event_motion_end_retrace_limit"]["fields"]["reason"] == E["reason"]["RETRACE_LIMIT"]
    assert v["state_slope_mode"]["fields"]["inhibit"] & (1 << rc.BITFIELDS["inhibit"]["SLOPE_MODE"])
    # the straight reverse example is straight and inside the allowance
    f = v["wheel_move_retrace_back_100"]["fields"]
    assert f["distance_mm"] < 0 and f["turn_cdeg"] == 0 and -f["distance_mm"] <= limits["rules"]["retrace_allowance_max_mm"]
    for name in ("ack_err_posture_wheels_tall", "ack_err_reverse_not_retrace", "event_reflex_cliff_side", "sim_status_idle",
                 "limits_ext_page_0", "hello_v2_1"):
        x = v[name]
        assert rc.encode(x["message"], x["fields"]).hex() == x["hex"], name


def test_wheel_frames_never_ask_above_the_caps(vectors, limits):
    m = limits["motion"]
    for x in vectors["vectors"]:
        if x["kind"] == "frame" and x["message"] == "WHEEL_MOVE" and not x["name"].startswith(("min_", "max_")):
            assert x["fields"]["speed_mm_s"] <= m["wheel_speed_fwd_confirmed_mm_s"], x["name"]
            assert x["fields"]["yaw_rate_dps"] <= m["yaw_rate_dps"], x["name"]
            if x["fields"]["distance_mm"] < 0:
                assert x["fields"]["turn_cdeg"] == 0, x["name"]


# ---------------------------------------------------------------- generator negative tests

def _run_gen_limits(tmp_path, spec):
    p = tmp_path / "spec.json"
    p.write_text(json.dumps(spec))
    out = tmp_path / "limits.json"
    return subprocess.run([sys.executable, os.path.join(ROOT, "gen_limits.py"), "--spec", str(p), "--out", str(out)],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)


def test_gen_limits_refuses_a_knock_at_h2_30(tmp_path, spec):
    bad = copy.deepcopy(spec)
    bad["expressive_poses_deg"]["knock"]["H2"] = 30
    r = _run_gen_limits(tmp_path, bad)
    assert r.returncode != 0
    assert "knock has H2 3000 cdeg, outside the head clearance band" in r.stderr


@pytest.mark.parametrize("plant,message", [
    (lambda s: s["safety_limits"]["knock"]["firmware_figures"].__setitem__("reach_tolerance_mm", 12), "knock reach tolerance"),
    (lambda s: s["realtime_controller"]["loop_timing"].__setitem__("max_single_gap_ms", 12), "single-gap"),
    (lambda s: s["safety_limits"]["cliff"].__setitem__("worst_case_edge_to_brake_ms", 45), "edge-to-brake"),
    (lambda s: s["safety_limits"]["wheels"]["reverse_rule"].__setitem__("mode", "free"), "retrace"),
    (lambda s: s["safety_limits"]["knock"].__setitem__("bench_gate", "enabled"), "knock_enabled"),
    (lambda s: s["realtime_controller"]["limits_checksum"]["must_also_cover"].pop(), "must_also_cover"),
    (lambda s: s["realtime_controller"]["limits_checksum"]["must_also_cover"].reverse(), "the groups moved"),
], ids=["knock_reach_tolerance", "single_gap", "edge_to_brake", "reverse_mode", "knock_bench_gate", "cover_group_missing",
        "cover_groups_moved"])
def test_gen_limits_stops_on_a_planted_spec_mismatch(tmp_path, spec, plant, message):
    bad = copy.deepcopy(spec)
    plant(bad)
    r = _run_gen_limits(tmp_path, bad)
    assert r.returncode != 0 and message in r.stderr, r.stderr[-400:]
    assert not (tmp_path / "limits.json").exists()


def test_gen_limits_output_is_byte_identical_on_a_second_run(tmp_path, spec):
    a = _run_gen_limits(tmp_path, spec)
    assert a.returncode == 0
    first = (tmp_path / "limits.json").read_bytes()
    b = _run_gen_limits(tmp_path, spec)
    assert b.returncode == 0 and (tmp_path / "limits.json").read_bytes() == first
    with open(os.path.join(ROOT, "limits.json"), "rb") as f:
        assert f.read() == first
    assert "0 spec inconsistencies" in a.stdout
