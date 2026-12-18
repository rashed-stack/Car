"""Tests for gen_limits.py, gen_messages.py and gen_vectors.py, and for the files they produce."""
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

from conftest import ROOT, SPEC


# ------------------------------------------------------------- files are up to date

def test_generated_files_are_up_to_date():
    assert gen_limits.main(["--check"]) == 0
    assert gen_messages.main(["--check"]) == 0
    assert gen_vectors.main(["--check"]) == 0


def test_generators_are_deterministic(spec, limits):
    a = gen_limits.render(gen_limits.build(copy.deepcopy(spec)))
    b = gen_limits.render(gen_limits.build(copy.deepcopy(spec)))
    assert a == b
    assert gen_messages.render(gen_messages.build(limits)) == gen_messages.render(gen_messages.build(limits))
    assert gen_vectors.render(gen_vectors.build(limits)) == gen_vectors.render(gen_vectors.build(limits))


# ------------------------------------------------- limits.json against spec.json

def test_joint_limits_match_spec(spec, limits):
    sl = spec["safety_limits"]
    by_prefix = dict((j["name"].split("_")[0], j) for j in spec["joints"])
    assert limits["joint_order"] == ["N1", "N2", "H1", "H2", "H3", "T1", "HL", "HR"]
    for i, j in enumerate(limits["joints"]):
        sj = by_prefix[j["id"]]
        assert j["joint"] == i
        assert j["hard_min_cdeg"] == round(sj["range_deg"][0] * 100)
        assert j["hard_max_cdeg"] == round(sj["range_deg"][1] * 100)
        # "Joint table less 2 degrees"
        assert j["min_cdeg"] == j["hard_min_cdeg"] + 200 and j["max_cdeg"] == j["hard_max_cdeg"] - 200
        key = "hips" if j["id"] in ("HL", "HR") else j["id"]
        assert j["speed_cap_dps"] == sl["joint_speed_deg_s"][key]
        assert (j["temp_slow_C"], j["temp_sit_C"], j["temp_cut_C"]) == (55, 62, 68)
        assert (j["temp_slow_C"], j["temp_sit_C"], j["temp_cut_C"]) == tuple(
            sl["servo_temperature_C"][k] for k in ("slow", "sit", "cut"))
        assert j["stall_ms"] == sl["torque"]["stall_ms_to_limp"]
        assert j["min_cdeg"] <= j["rest_cdeg"] <= j["max_cdeg"]
    jl = dict((j["id"], j) for j in limits["joints"])
    assert jl["N1"]["torque_cap_permille"] == 500 and jl["N1"]["current_cap_mA"] == 0
    assert jl["H1"]["current_cap_mA"] == 600 and jl["H1"]["torque_cap_permille"] == 0
    assert jl["HL"]["torque_cap_permille"] == 600 and jl["HL"]["torque_cap_retract_permille"] == 250
    assert jl["HL"]["assembly"] == "glide" and jl["N1"]["assembly"] == "core"


def test_motion_limits_match_spec(spec, limits):
    sl = spec["safety_limits"]
    m = limits["motion"]
    assert m["heartbeat_period_ms"] == 50                      # "20 Hz heartbeat"
    assert "20 Hz heartbeat" in spec["realtime_controller"]["link_to_brain"]
    assert m["heartbeat_lost_ms"] == sl["brain_heartbeat"]["lost_ms"] == 100
    assert m["intent_ttl_max_ms"] == sl["command_expiry"]["spine_frame_ms"] == 250
    assert m["lease_max_ms"] == sl["command_expiry"]["bodyd_lease_s"] * 1000 == 2000
    assert m["brain_lost_sit_ms"] == 1500 and "1.5 s" in sl["brain_heartbeat"]["action"]
    assert m["idle_sit_s"] == 20
    w = sl["wheels"]
    assert m["wheel_speed_fwd_mm_s"] == round(w["speed_m_s"] * 1000)
    assert m["wheel_speed_fwd_confirmed_mm_s"] == round(w["speed_floor_confirmed_m_s"] * 1000)
    assert m["wheel_speed_fwd_mm_s"] < m["wheel_speed_fwd_confirmed_mm_s"]
    assert m["wheel_speed_rev_mm_s"] == round(w["reverse_m_s"] * 1000) == 50
    assert m["wheel_accel_mm_s2"] == round(w["accel_m_s2"] * 1000) == 600
    assert m["wheel_brake_mm_s2"] == round(w["brake_m_s2"] * 1000) == 2000
    assert m["yaw_rate_dps"] == w["yaw_rate_deg_s"]
    assert m["travel_per_command_mm"] == round(w["travel_per_command_m"] * 1000) == 1000
    assert m["floor_confirm_mm"] == w["floor_confirm_mm"] == 300
    exp = sl["cliff"]["expected_floor_distance_mm"]
    want = [round((exp[e][p] + sl["cliff"]["drop_beyond_expected_mm"]) * 10)
            for e in ("bow", "stern") for p in ("seated", "standing", "tall")]
    assert m["cliff_trigger_dmm"] == want == [440, 684, 882, 440, 418, 400]
    assert limits["cliff_trigger_order"] == ["bow_sit", "bow_stand", "bow_tall", "stern_sit", "stern_stand", "stern_tall"]
    assert (m["cliff_drop_mm"], m["cliff_persist_ms"], m["cliff_backoff_mm"]) == (20, 10, 20)
    assert (m["tilt_limit_cdeg"], m["tilt_persist_ms"], m["pickup_persist_ms"]) == (1500, 100, 60)
    b = sl["battery"]
    assert m["battery_dock_only_pct"] == b["sit_and_dock_only_percent"] == 15
    assert m["battery_sit_mV"] == round(b["sit_under_load_V"] * 1000) == 10200
    assert m["battery_rails_off_mV"] == round(b["rails_off_V"] * 1000) == 9600
    assert m["battery_protect_mV"] == round(b["pack_protection_V"] * 1000) == 9000
    assert m["knock_taps_max"] == 5
    assert m["thermal_slow_pct"] == 50


def test_link_rates_and_bodies(spec, limits):
    link = limits["link"]
    assert link["loop_period_ms"] * spec["realtime_controller"]["loop_hz"] == 1000
    assert link["servo_bus_period_ms"] * spec["realtime_controller"]["servo_bus_hz"] == 1000
    assert link["state_period_ms"] == 10                       # "100 Hz state"
    assert limits["body_types"] == {"none": 0, "glide": 1, "wade": 2, "unknown": 255}
    assert spec["undercarriages"]["glide"]["body_type_code"] == "0x01"
    assert spec["undercarriages"]["wade"]["body_type_code"] == "0x02"
    assert limits["bodies"]["glide"]["wheel_radius_um"] == 36000 and limits["bodies"]["glide"]["track_um"] == 144000
    assert limits["poses"]["hips"]["sit_cdeg"] == -1010 and limits["poses"]["hips"]["stand_cdeg"] == 1350
    # revision B moved the tall pose to 33.00, inside the soft range: nothing is clamped and nothing is reported
    assert limits["poses"]["hips"]["tall_cdeg"] == 3300 and limits["poses"]["hips"]["spec_tall_cdeg"] == 3300
    assert limits["spec_inconsistencies"] == []
    assert limits["poses"]["body_pitch_cdeg"] == {"sit": 0, "stand": 701, "tall": 1276}
    m, w = limits["motion"], spec["safety_limits"]["wheels"]
    assert limits["wheel_modes"]["forward"]["speed_mm_s"] == m["wheel_speed_fwd_mm_s"]
    assert limits["wheel_modes"]["forward_floor_confirmed"]["speed_mm_s"] == m["wheel_speed_fwd_confirmed_mm_s"]
    assert limits["wheel_modes"]["reverse"]["speed_mm_s"] == m["wheel_speed_rev_mm_s"]
    # revision C: while the wheels move the yaw cap is the arc rule's; reversing never turns (retrace only)
    for mode in ("forward", "forward_floor_confirmed"):
        assert limits["wheel_modes"][mode]["yaw_rate_dps"] == w["arc_rule"]["yaw_rate_deg_s"] == limits["rules"]["arc_yaw_dps"]
    assert limits["wheel_modes"]["reverse"]["yaw_rate_dps"] == 0 == limits["rules"]["reverse_yaw_dps"]
    assert w["reverse_rule"]["mode"] == "retrace"
    for mode in ("forward", "forward_floor_confirmed", "reverse"):
        assert limits["wheel_modes"][mode]["accel_mm_s2"] == 600 and limits["wheel_modes"][mode]["brake_mm_s2"] == 2000


def test_reflex_sit_fits_the_brain_lost_deadline(spec, limits):
    # revision C rule: brake from the highest wheel speed at the LOWEST brake rate of any mode (slope mode), then the hips
    # tall to sit, then motor enable off, plus six ticks of the design-limit loop; every term is read from the spec
    r, m, s, hips, ru = limits["reflex"], limits["motion"], limits["safety"], limits["poses"]["hips"], limits["rules"]
    budget = spec["safety_limits"]["brain_heartbeat"]["sit_budget_ms"]
    low_brake = min(m["wheel_brake_mm_s2"], ru["slope_mode_brake_mm_s2"])
    assert low_brake == ru["slope_mode_brake_mm_s2"] < m["wheel_brake_mm_s2"]
    brake_ms = m["wheel_speed_fwd_confirmed_mm_s"] * 1000.0 / low_brake
    sit_ms = (hips["tall_cdeg"] - hips["sit_cdeg"]) * 10.0 / s["hip_reflex_sit_dps"]
    ticks_ms = 6 * ru["loop_design_limit_ms"]
    assert round(brake_ms) == budget["brake_from_highest_wheel_speed"] and round(sit_ms) == budget["hips_tall_to_sit_at_45_deg_s"]
    assert ticks_ms == budget["tick_allowance"]
    assert round(brake_ms + sit_ms) == r["worst_case_reflex_sit_hips_ms"]
    total = round(brake_ms + sit_ms + r["motor_enable_off_after_sit_ms"] + ticks_ms)
    assert total == r["worst_case_reflex_sit_ms"] == budget["total"]
    assert m["heartbeat_lost_ms"] + total <= m["brain_lost_sit_ms"] - 100 and m["brain_lost_sit_ms"] == budget["deadline"]
    # the reflex sit runs at 45 deg/s, which is under the 60 deg/s hip cap
    assert s["hip_reflex_sit_dps"] == spec["safety_limits"]["brain_heartbeat"]["reflex_sit_rate_deg_s"] == 45
    assert s["hip_reflex_sit_dps"] <= limits["joints"][6]["speed_cap_dps"] == 60
    assert s["hip_pose_rate_cdps"] == round((hips["stand_cdeg"] - hips["sit_cdeg"]) * 1000 / s["sit_stand_ms"]) == 2950
    assert s["hip_pose_rate_cdps"] <= limits["joints"][6]["speed_cap_dps"] * 100


def test_every_decision_names_a_real_key(limits):
    assert limits["decisions"]
    for d in limits["decisions"]:
        node = limits
        for part in d["key"].split("."):
            assert part in node, d["key"]
            node = node[part]
        assert len(d["why"]) > 20


def test_all_limit_values_are_integers(limits):
    def walk(o, path):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, path + "." + k)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, "%s[%d]" % (path, i))
        else:
            assert not isinstance(o, float), path
    for key in ("joints", "poses", "motion", "link", "reflex", "wheel_modes", "safety"):
        walk(limits[key], key)


def test_spec_changes_flow_through_at_run_time(spec):
    s = copy.deepcopy(spec)
    s["safety_limits"]["wheels"]["speed_m_s"] = 0.15
    s["safety_limits"]["command_expiry"]["spine_frame_ms"] = 200
    s["safety_limits"]["joint_speed_deg_s"]["H1"] = 250
    lim = gen_limits.build(s)
    assert lim["motion"]["wheel_speed_fwd_mm_s"] == 150
    assert lim["motion"]["intent_ttl_max_ms"] == 200
    assert lim["joints"][2]["speed_cap_dps"] == 250
    assert any("H1" in i for i in lim["spec_inconsistencies"])      # joints[] still says 300: reported
    cat = gen_messages.build(lim)
    ttl = [f for m in cat["messages"] if m["name"] == "POSTURE" for f in m["fields"] if f["name"] == "ttl_ms"][0]
    assert ttl["range"] == [1, 200]


def test_generator_fails_loudly_when_a_spec_sentence_changes(spec):
    s = copy.deepcopy(spec)
    s["safety_limits"]["tilt"] = "Too much tilt: stop and sit"
    with pytest.raises(gen_limits.SpecError):
        gen_limits.build(s)
    s = copy.deepcopy(spec)
    s["safety_limits"]["wheels"]["speed_m_s"] = 0.2004      # not a whole number of mm/s
    with pytest.raises(gen_limits.SpecError):
        gen_limits.build(s)
    s = copy.deepcopy(spec)
    s["safety_limits"]["brain_heartbeat"]["action"] = "Stop wheels; sit within 0.9 s; neck to rest"
    with pytest.raises(gen_limits.SpecError):                # the reflex sit no longer fits the deadline
        gen_limits.build(s)


# --------------------------------------------------------------- messages.json

def test_catalogue_structure(catalogue):
    msgs = catalogue["messages"]
    assert len(set(m["id"] for m in msgs)) == len(msgs)
    assert len(set(m["name"] for m in msgs)) == len(msgs)
    fr = catalogue["framing"]
    assert fr["max_raw_frame"] == fr["max_payload"] + 4
    assert fr["max_stuffed_frame"] == fr["max_raw_frame"] + 1 and fr["max_wire_frame"] == fr["max_stuffed_frame"] + 1
    assert fr["max_raw_frame"] < 254           # so COBS never needs a 0xFF block and overhead is exactly one byte
    names = set(m["name"] for m in msgs)
    for m in msgs:
        assert m["id_hex"] == "0x%02X" % m["id"] and 0 < m["id"] < 256
        if m["direction"] == "brain_to_spine":
            assert m["id"] < 0x80 and m["kind"] in ("command", "heartbeat")
            assert m["response"] is None or m["response"] in names
            assert isinstance(m["needs_link"], bool) and isinstance(m["retry"], bool)
        else:
            assert m["direction"] == "spine_to_brain" and m["id"] >= 0x80
            assert m["kind"] in ("response", "telemetry", "event")
        assert m["payload_size_max"] <= fr["max_payload"]
        size = 0
        for i, f in enumerate(m["fields"]):
            assert re.match(r"^[a-z][A-Za-z0-9_]*$", f["name"]) and f["name"] != "seq"
            assert f["meaning"]
            if f["type"] == "text":
                assert i == len(m["fields"]) - 1 and f["max_len"] > 0
                continue
            t = catalogue["types"][f["type"]]
            assert t["min"] <= f["range"][0] <= f["range"][1] <= t["max"]
            size += t["size"] * f.get("count", 1)
            if "enum" in f:
                vals = catalogue["enums"][f["enum"]].values()
                assert min(vals) >= f["range"][0] and max(vals) <= f["range"][1]
            if "bitfield" in f:
                bits = catalogue["bitfields"][f["bitfield"]]
                assert max(bits.values()) < t["size"] * 8
                assert f["range"][1] <= sum(1 << b for b in bits.values()) or f["range"][1] == t["max"]
        assert size == m["payload_size_min"]
    for table in list(catalogue["enums"].values()) + list(catalogue["bitfields"].values()):
        assert len(set(table.values())) == len(table)


def test_command_ranges_never_exceed_the_limits(catalogue, limits):
    """The brain can never raise a limit: no command field can even express a value above the cap."""
    m = limits["motion"]
    f = {}
    for msg in catalogue["messages"]:
        for fld in msg["fields"]:
            f[(msg["name"], fld["name"])] = fld
    assert f[("LEASE", "lease_ms")]["range"] == [1, m["lease_max_ms"]]
    for name in ("RENEW", "JOINT_MOVE", "POSTURE", "WHEEL_MOVE", "WHEEL_VELOCITY", "KNOCK", "DEV_HIP_MOVE"):
        assert f[(name, "ttl_ms")]["range"] == [1, m["intent_ttl_max_ms"]]
    assert f[("WHEEL_MOVE", "distance_mm")]["range"] == [-m["travel_per_command_mm"], m["travel_per_command_mm"]]
    assert f[("WHEEL_MOVE", "speed_mm_s")]["range"][1] == m["wheel_speed_fwd_confirmed_mm_s"]
    assert f[("WHEEL_MOVE", "yaw_rate_dps")]["range"][1] == m["yaw_rate_dps"]
    assert f[("WHEEL_VELOCITY", "v_mm_s")]["range"] == [-m["wheel_speed_rev_mm_s"], m["wheel_speed_fwd_confirmed_mm_s"]]
    assert f[("WHEEL_VELOCITY", "yaw_rate_cdps")]["range"] == [-m["yaw_rate_dps"] * 100, m["yaw_rate_dps"] * 100]
    assert f[("KNOCK", "taps")]["range"] == [1, m["knock_taps_max"]]
    # no brain-to-spine message carries a limit value: there is no "set limit" message at all
    for msg in catalogue["messages"]:
        if msg["direction"] == "brain_to_spine":
            assert not re.search(r"SET|LIMIT_WRITE|CONFIG", msg["name"])
            for fld in msg["fields"]:
                assert not re.search(r"cap|limit", fld["name"])
    c = catalogue["constants"]
    assert c["heartbeat_period_ms"] == m["heartbeat_period_ms"] and c["heartbeat_lost_ms"] == m["heartbeat_lost_ms"]
    assert c["lease_max_ms"] == m["lease_max_ms"] and c["intent_ttl_max_ms"] == m["intent_ttl_max_ms"]
    assert c["default_tcp_port"] == 27182


def test_lights_are_routed_here_and_eyes_are_not(spec, catalogue):
    renders = dict((d["name"], d["render"]) for d in spec["displays"])
    assert renders["speculum_left"] == renders["speculum_right"] == "brain via spine"
    assert "local" in renders["eye_left"] and "spine" not in renders["eye_left"]
    names = [m["name"] for m in catalogue["messages"]]
    assert "LIGHTS" in names and not any("EYE" in n for n in names)


def test_limit_read_back_is_filled_straight_from_limits_json(limits, catalogue):
    glide, none = limits["body_types"]["glide"], limits["body_types"]["none"]
    for j in range(8):
        f = rc.joint_limits_fields(limits, j, glide)
        assert f["present"] == 1 and f["min_cdeg"] == limits["joints"][j]["min_cdeg"]
        rc.encode("JOINT_LIMITS", f)
    for j in (6, 7):
        f = rc.joint_limits_fields(limits, j, none)
        assert f["present"] == 0 and all(v == 0 for k, v in f.items() if k not in ("joint",))
    assert rc.joint_limits_fields(limits, 0, none)["present"] == 1
    mf = rc.motion_limits_fields(limits)
    assert set(mf) == set(limits["motion"])                       # every motion limit is readable, none is left out
    rc.encode("MOTION_LIMITS", mf)
    a, b = rc.limits_crc32(limits, glide), rc.limits_crc32(limits, none)
    assert a != b and a == rc.limits_crc32(limits, glide)
    changed = json.loads(json.dumps(limits))
    changed["motion"]["wheel_speed_fwd_mm_s"] += 1
    assert rc.limits_crc32(changed, glide) != a


def test_vectors_carry_the_real_limits(vectors, limits):
    v = dict((x["name"], x) for x in vectors["vectors"])
    assert v["hello_ack_glide"]["fields"]["limits_crc32"] == rc.limits_crc32(limits, limits["body_types"]["glide"])
    assert v["motion_limits"]["fields"]["lease_max_ms"] == 2000
    assert v["joint_limits_h1_glide"]["fields"]["speed_cap_dps"] == 300
    assert vectors["counts"]["total"] == len(vectors["vectors"]) >= 60
    assert dict((k, x) for k, x in v["safety_limits"]["fields"].items() if k != "seq") == rc.safety_limits_fields(limits)
    assert v["hello_ack_glide"]["fields"]["proto_major"] == 2
    assert os.path.getsize(os.path.join(ROOT, "vectors.json")) < 5 * 1024 * 1024


def test_no_model_identifier_or_personal_data_in_this_package():
    pat = re.compile(r"claude-[a-z0-9]|sonnet|opus|haiku|@[a-z0-9-]+\.(com|org|net)", re.I)
    for name in sorted(os.listdir(ROOT)):
        path = os.path.join(ROOT, name)
        if os.path.isfile(path) and name.endswith((".py", ".json", ".md")):
            with open(path) as f:
                assert not pat.search(f.read()), name
