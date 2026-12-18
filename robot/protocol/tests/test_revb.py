"""Revision B: tests that pin every new rule. Each one fails if the rule it names is taken out of the generators,
the reference codec or the vectors."""
import copy
import json
import os
import random
import re
import struct
import zlib

import pytest

import gen_limits
import gen_messages
import gen_vectors
import ref_codec as rc

from conftest import ROOT

ENV_ORDER = ("N1", "N2", "H1", "H2", "H3")


def _by_name(vectors):
    return dict((v["name"], v) for v in vectors["vectors"])


# ------------------------------------------------------------ safety block against spec.json

def test_envelope_numbers_come_from_the_spec(spec, limits):
    e = spec["safety_limits"]["neck_head_keepout"]["envelope_deg"]
    s = limits["safety"]
    for j in ("N1", "N2", "H1", "H3"):
        assert [s["env_%s_min_cdeg" % j.lower()], s["env_%s_max_cdeg" % j.lower()]] == [round(x * 100) for x in e[j]]
    assert s["env_n1_n2_sum_max_cdeg"] == round(e["N1_plus_N2_max"] * 100)
    assert s["env_h2_min_cdeg"] == round(e["H2"][0] * 100)
    assert s["env_h2_max_base_cdeg"] == round(e["H2_max_base"] * 100)
    assert s["env_h2_per_abs_h1_permille"] == round(e["H2_per_abs_H1"] * 1000)
    assert s["env_h2_per_abs_h3_permille"] == round(e["H2_per_abs_H3"] * 1000)
    # the envelope lies inside the soft ranges, so clamping first never moves a point that was inside
    jl = dict((j["id"], j) for j in limits["joints"])
    for j in ENV_ORDER:
        lo = s.get("env_%s_min_cdeg" % j.lower(), s["env_h2_min_cdeg"])
        assert jl[j]["min_cdeg"] <= lo
    assert jl["N1"]["max_cdeg"] >= s["env_n1_max_cdeg"] and jl["H2"]["max_cdeg"] >= s["env_h2_max_base_cdeg"]


def test_other_rev_b_limits_come_from_the_spec(spec, limits):
    sl = spec["safety_limits"]
    s = limits["safety"]
    c, w, fc = sl["cliff"], sl["wheels"], sl["wheels"]["floor_confirmation"]
    assert (s["cliff_sample_period_ms"], s["cliff_confirm_readings"]) == (c["sensor_sample_period_ms"], c["confirm_readings"]) == (10, 2)
    assert (s["cliff_reaction_ms"], s["cliff_edge_to_brake_ms"]) == (c["reaction_ms"], c["worst_case_edge_to_brake_ms"])
    # revision C: the edge-to-brake time includes one late loop tick (realtime_controller.loop_timing.max_single_gap_ms)
    ru = limits["rules"]
    assert s["cliff_edge_to_brake_ms"] == (s["cliff_sample_period_ms"] * s["cliff_confirm_readings"] + ru["max_single_gap_ms"]
                                           + c["sensor_latency_ms"] + s["cliff_reaction_ms"])
    assert s["floor_frames"] == fc["consecutive_frames"] == 2
    assert s["floor_frame_age_max_ms"] == fc["max_frame_age_ms"] == 100
    assert s["floor_tolerance_mm"] == fc["tolerance_mm"] == 10
    assert s["floor_tolerance_permille"] == round(fc["tolerance_fraction"] * 1000) == 30
    assert s["floor_bow_agree_mm"] == 10 and "within 10 mm" in fc["cross_check"]
    assert limits["motion"]["floor_confirm_mm"] == fc["distance_ahead_of_wheel_contact_mm"] == 300
    assert s["planned_stop_ramp_ms"] == round(w["planned_stop_ramp_s"] * 1000) == 200
    sp = sl["slope"]
    assert s["slope_stop_cdeg"] == sp["stop_and_sit_deg"] * 100 == 700
    assert s["slope_persist_ms"] == sp["persistence_ms"] == 500
    assert s["slope_clear_cdeg"] == 600 and "under 6 degrees" in sp["rule"]
    k = sl["knock"]
    assert s["knock_approach_dps"] == k["final_approach_n1_deg_s"] == 10
    assert s["knock_press_cdeg"] == round(k["press_past_contact_deg"] * 100) == 300
    assert s["knock_held_force_dN"] == round(k["held_force_max_N"] * 10) == 80
    assert s["knock_impact_force_dN"] == round(k["impact_force_max_N"] * 10) == 120
    assert s["knock_surface_min_mm"] == 150 and "150 mm" in k["surface_rule"]
    assert s["knock_reach_tolerance_mm"] == 10
    # the spec's N1 cap (n1_cap_Nm) as a fraction of the N1 servo's stall torque, rounded down so the cap is never above it
    stall = _n1_stall_nm(spec)
    assert 0 < s["knock_n1_torque_permille"] <= 1000 * k["n1_cap_Nm"] / stall < s["knock_n1_torque_permille"] + 1
    assert limits["joints"][0]["torque_cap_permille"] >= s["knock_n1_torque_permille"]


def _n1_stall_nm(spec):
    found = [a["stall_torque_Nm"] for a in spec["actuators"] if "N1" in a["used_at"]]
    assert len(found) == 1
    return found[0]


def test_named_poses_come_from_the_spec(spec, limits):
    ep = spec["expressive_poses_deg"]
    s = limits["safety"]
    neutral = [round(ep["neutral"]["N1"] * 100), round(ep["neutral"]["N2"] * 100), 0, 0, 0]
    assert s["pose_rest_cdeg"] == neutral == [-1330, 2530, 0, 0, 0]
    for name in ("tuck", "preen_left", "preen_right", "knock"):
        want = [round(ep[name].get(j, ep["neutral"].get(j, 0)) * 100) for j in ENV_ORDER]
        assert s["pose_%s_cdeg" % name] == want, name
        assert limits["poses"]["%s_cdeg" % name][:5] == want
    kp = ep["knock"]
    assert s["pose_knock_cdeg"] == [round(kp["N1"] * 100), round(kp["N2"] * 100), 0, round(kp["H2"] * 100), 0]
    assert "knock_lift_cdeg" not in limits["poses"]          # revision A's 15 degree N2 lift is gone (SPEC_ISSUES B-1)


def test_safety_limits_list_matches_the_message(limits, catalogue):
    msg = [m for m in catalogue["messages"] if m["name"] == "SAFETY_LIMITS"][0]
    names = []
    for f in msg["fields"]:
        names += [f["name"]] if "count" not in f else [f["name"]]
    assert names == list(limits["safety"])
    assert msg["id"] == 0x85 and msg["payload_size_min"] == 112 <= catalogue["framing"]["max_payload"]
    get = [m for m in catalogue["messages"] if m["name"] == "GET_SAFETY_LIMITS"][0]
    assert get["id"] == 0x06 and get["fields"] == [] and get["needs_link"] is False


def test_limits_crc_covers_the_safety_block(limits):
    glide = limits["body_types"]["glide"]
    blob = b"".join(rc.encode_payload("JOINT_LIMITS", rc.joint_limits_fields(limits, j, glide)) for j in range(8))
    blob += rc.encode_payload("MOTION_LIMITS", rc.motion_limits_fields(limits))
    assert len(blob) == 196
    safety = rc.encode_payload("SAFETY_LIMITS", rc.safety_limits_fields(limits))
    assert len(blob + safety) == 308
    assert rc.limits_crc32(limits, glide) == zlib.crc32(blob + safety) & 0xFFFFFFFF
    assert rc.limits_crc32(limits, glide) != zlib.crc32(blob) & 0xFFFFFFFF
    changed = copy.deepcopy(limits)
    changed["safety"]["env_h2_max_base_cdeg"] += 1
    assert rc.limits_crc32(changed, glide) != rc.limits_crc32(limits, glide)


def test_spec_change_to_the_envelope_flows_through(spec):
    s = copy.deepcopy(spec)
    s["safety_limits"]["neck_head_keepout"]["envelope_deg"]["N2"] = [12, 60]
    lim = gen_limits.build(s)
    assert lim["safety"]["env_n2_min_cdeg"] == 1200
    s = copy.deepcopy(spec)
    s["safety_limits"]["wheels"]["yaw_rate_deg_s"] = 50.0
    lim = gen_limits.build(s)
    cat = gen_messages.build(lim)
    f = [f for m in cat["messages"] if m["name"] == "WHEEL_MOVE" for f in m["fields"] if f["name"] == "yaw_rate_dps"][0]
    assert f["range"] == [1, 50] or f["range"][1] == 50


def test_generator_refuses_a_spec_pose_that_moved_into_the_envelope(spec):
    s = copy.deepcopy(spec)
    s["expressive_poses_deg"]["knock"]["N2"] = 30          # N1 72 + N2 30 = 102: now inside; the list would be wrong
    with pytest.raises(gen_limits.SpecError):
        gen_limits.build(s)


def test_generator_refuses_a_spec_that_states_a_figure_twice_differently(spec):
    s = copy.deepcopy(spec)
    s["safety_limits"]["brain_heartbeat"]["sit_budget_ms"]["total"] = 1200
    with pytest.raises(gen_limits.SpecError):
        gen_limits.build(s)


# --------------------------------------------------------------------- the envelope test

def test_envelope_function_agrees_with_the_codec(limits):
    s = limits["safety"]
    rnd = random.Random(20261203)
    for _ in range(20000):
        p = [rnd.randint(-6000, 9000), rnd.randint(-5000, 9000), rnd.randint(-16000, 16000), rnd.randint(-3500, 4000),
             rnd.randint(-2500, 2500)]
        assert gen_limits.in_envelope(s, p) == (rc.envelope_violation(s, p) == 0), p


def test_envelope_vectors(limits, vectors):
    s = limits["safety"]
    ev = [v for v in vectors["vectors"] if v["kind"] == "envelope"]
    assert len(ev) >= 30
    for v in ev:
        assert rc.envelope_violation(s, v["point_cdeg"]) == v["violation"], v["name"]
        if "command" in v:
            got = rc.joint_move_envelope(limits, v["current_cdeg"], v["ends_cdeg"], v["command"], v["jumper"])
            assert list(got[:2]) == [v["expect_result"], v["expect_detail"]], v["name"]
    d = _by_name(vectors)
    for p in ("tuck", "preen_left", "preen_right", "knock"):
        assert d["env_pose_%s_outside" % p]["violation"] != 0
    assert d["env_rest_inside"]["violation"] == 0
    assert d["env_integer_rounding_h1_1"]["violation"] == 1 << rc.BITFIELDS["envelope_violation"]["H2_HIGH"]
    assert d["env_cmd_current_outside"]["expect_detail"] == 256
    assert d["env_cmd_jumper_fitted"]["expect_result"] == "OK"
    assert d["env_cmd_n2_outside"]["expect_result"] == "ERR_OUT_OF_ENVELOPE"


def test_expressive_poses_inside_and_outside(spec, limits):
    ep, s = spec["expressive_poses_deg"], limits["safety"]
    for name, pose in ep.items():
        if not isinstance(pose, dict):
            continue
        p = [round(pose.get(j, ep["neutral"].get(j, 0)) * 100) for j in ENV_ORDER]
        inside = rc.envelope_violation(s, p) == 0
        assert inside == (name not in ("tuck", "preen_left", "preen_right", "knock")), name


# ------------------------------------------------------------------------- identity memory

def test_identity_vectors(limits, vectors, catalogue):
    lay = limits["identity_chip"]
    assert lay["magic"] == [0x52, 0x42] and lay["header_len"] == 17 and lay["records_from"] == 20
    status = catalogue["enums"]["identity_status"]
    iv = [v for v in vectors["vectors"] if v["kind"] == "identity"]
    assert len(iv) >= 10
    seen = set()
    for v in iv:
        img = None if v["image_hex"] is None else bytes.fromhex(v["image_hex"])
        got = rc.identity_parse(lay, img, present=v["present"], answered=img is not None)
        assert got["identity_status"] == v["expect_status_name"], v["name"]
        assert status[got["identity_status"]] == v["expect"]["identity_status"]
        seen.add(v["expect_status_name"])
        if img is not None and v["expect_status_name"] == "OK":
            # independent check: CRC-32 of bytes 0..12, low byte first
            assert struct.unpack("<I", img[13:17])[0] == zlib.crc32(img[:13]) & 0xFFFFFFFF
    assert seen == {"OK", "BAD_CHECKSUM", "UNKNOWN_TYPE", "READ_ERROR", "NOT_PRESENT"}


# ------------------------------------------------------------- catalogue: version, enums, inhibit

def test_version_is_2_1_and_old_brains_are_refused(catalogue, vectors):
    # revision C (protocol 2.1): a 2.0 brain is refused as well as a 1.x brain (proto_minor_min = 1, PROTOCOL.md 5.1)
    assert rc.PROTO_MAJOR == 2 and rc.PROTO_MINOR == 1 and catalogue["constants"]["proto_minor_min"] == 1
    d = _by_name(vectors)
    assert d["hello_v2_1"]["fields"]["proto_major"] == 2 and d["hello_v2_1"]["fields"]["proto_minor"] == 1
    assert d["hello_ack_err_version_old_brain"]["fields"]["result"] == catalogue["enums"]["result"]["ERR_VERSION"]
    assert rc.spine_hello_result(2, 0) == rc.spine_hello_result(1, 0) == "ERR_VERSION"
    assert rc.spine_hello_result(2, 1) == "OK"


def test_inhibit_is_u32_and_command_bits_fit_the_ack_detail(catalogue):
    inh = catalogue["bitfields"]["inhibit"]
    # revision C adds SLOPE_MODE (17), a status flag above bit 15 because it never blocks a command through ERR_INHIBIT
    assert inh["SLOPE"] == 15 and inh["BOOTING"] == 16 and inh["SLOPE_MODE"] == 17
    for name in ("STATE", "STATUS"):
        m = [m for m in catalogue["messages"] if m["name"] == name][0]
        f = [f for f in m["fields"] if f["name"] == "inhibit"][0]
        assert f["type"] == "u32" and f["range"][1] == (1 << len(inh)) - 1
    ack = [m for m in catalogue["messages"] if m["name"] == "ACK"][0]
    detail = [f for f in ack["fields"] if f["name"] == "detail"][0]
    assert detail["type"] == "u16"
    assert max(b for n, b in inh.items() if n not in ("BOOTING", "SLOPE_MODE")) < 16


def test_pose_gaps_and_new_codes(catalogue):
    e = catalogue["enums"]
    assert e["pose"] == {"SIT": 0, "STAND": 1, "TALL": 2, "TUCK": 3, "PREEN_LEFT": 6, "PREEN_RIGHT": 7}
    assert e["result"]["ERR_OUT_OF_ENVELOPE"] == 0x1F
    assert e["reason"]["SLOPE"] == 22 and e["reason"]["OUT_OF_ENVELOPE"] == 23
    for pose in (4, 5):
        assert rc.validate("POSTURE", {"seq": 1, "pose": pose, "flags": 0, "ttl_ms": 250})
    for pose in (0, 1, 2, 3, 6, 7):
        assert not rc.validate("POSTURE", {"seq": 1, "pose": pose, "flags": 0, "ttl_ms": 250})


def test_speed_and_yaw_caps_on_the_wire(catalogue, vectors, limits):
    m = limits["motion"]
    d = _by_name(vectors)
    assert d["range_wheel_move_yaw_over_cap"]["expect_result"] == "ERR_RANGE"
    assert d["range_wheel_move_yaw_over_cap"]["fields"]["yaw_rate_dps"] == m["yaw_rate_dps"] + 1
    assert d["range_wheel_move_speed_over_confirmed_cap"]["fields"]["speed_mm_s"] == m["wheel_speed_fwd_confirmed_mm_s"] + 1
    with pytest.raises(ValueError):
        rc.encode("WHEEL_VELOCITY", {"seq": 1, "v_mm_s": -(m["wheel_speed_rev_mm_s"] + 1), "yaw_rate_cdps": 0, "flags": 0,
                                     "ttl_ms": 250})


# ------------------------------------------------------------------------------ scenarios

def test_scenarios_are_well_formed(catalogue, vectors):
    msgs = dict((m["name"], m) for m in catalogue["messages"])
    setups = vectors["scenario_setups"]
    assert len(vectors["scenario_rules"]) >= 5
    sc = [v for v in vectors["vectors"] if v["kind"] == "scenario"]
    issues = set(v["issue"] for v in sc)
    for i in range(1, 9):
        assert "I-%d" % i in issues
    for v in sc:
        assert v["setup"] in setups, v["name"]
        for st in v["steps"]:
            assert msgs[st["send"]]["direction"] == "brain_to_spine"
            assert ("at_ms" in st) != ("every_ms" in st)
            f = dict(st["fields"], seq=0)
            assert not rc.validate(st["send"], f), (v["name"], st)
        for ex in v["expect"] + v["counts"]:
            m = msgs[ex["message"]]
            assert m["direction"] == "spine_to_brain"
            names = dict((f["name"], f) for f in m["fields"])
            for key in ex["match"]:
                assert re.sub(r"\[\d+\]$", "", key) in names, (v["name"], key)
            assert ex["window_ms"][0] <= ex["window_ms"][1]


def test_scenarios_quote_generated_limits(limits, vectors, catalogue):
    d = _by_name(vectors)
    r = catalogue["enums"]["reason"]
    # revision C: slope mode starts on the first reading (persistence 0), then the stop-and-sit rule after slope_persist_ms
    m = d["scn_b_slope_rule"]["expect"][0]
    assert m["match"]["reason"] == r["SLOPE_MODE"] and m["window_ms"][0] <= limits["rules"]["slope_mode_on_persist_ms"]
    m = d["scn_b_slope_rule"]["expect"][1]
    assert m["match"]["reason"] == r["SLOPE"] and m["window_ms"][0] >= limits["safety"]["slope_persist_ms"] - 5
    m = d["scn_b_cliff_needs_two_readings"]
    assert m["counts"][0]["window_ms"] == [0, limits["safety"]["cliff_sample_period_ms"] - 1]
    m = d["scn_i8_hello_during_boot"]["steps"][1]
    assert m["at_ms"] > limits["link"]["host_boot_ms"]
