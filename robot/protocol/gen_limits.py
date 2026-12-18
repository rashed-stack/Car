#!/usr/bin/env python3
"""Generate limits.json from design/spec.json (revision C; protocol 2.1).

limits.json is the limit table the safety controller ("spine") firmware
compiles in and the simulator loads. Every number is an integer in the wire
unit named by the key suffix (see the "units" block in the output), so the
C++ side can use it without floating point and the three read-back messages
can be filled straight from it:

  * limits["joints"][i] holds every JOINT_LIMITS payload field by name.
  * limits["motion"]    holds every MOTION_LIMITS payload field by name.
  * limits["safety"]    holds every SAFETY_LIMITS payload field by name
                        (neck and head envelope, knock profile, cliff timing,
                        floor confirmation, slope rule, posture rates, brake
                        ramp and the five-joint poses the spine owns).
  * limits["rules"]     revision C wheel, cliff, knock, loop and timing rules
                        (arc rule, slope mode, retrace rule and back-off,
                        travel poses, six cliff sensors, stale readings,
                        loop rule and cliff read schedule, sit-done bound).
  * limits["limits_ext"] the LIMITS_EXT read-back: every figure that
                        realtime_controller.limits_checksum.must_also_cover
                        lists, in wire order, each with its limits.json path.

Every value comes from spec.json at run time. Where the spec gives a number
only inside a sentence it is parsed out of that sentence, and the script
stops with an error if the sentence no longer matches. Where the spec states
the same figure twice (a number and a sentence, or a rule and its budget) the
two are compared and the script stops if they differ. Values the spec does
not fix are protocol decisions; each one is listed under "decisions" in the
output with its key path so nobody mistakes it for a spec value.

Usage:
    python3 gen_limits.py                 # writes limits.json next to this file
    python3 gen_limits.py --check         # exit 1 if limits.json is out of date
    python3 gen_limits.py --spec PATH --out PATH
"""
import argparse
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SPEC = os.path.normpath(os.path.join(HERE, "..", "design", "spec.json"))
DEFAULT_OUT = os.path.join(HERE, "limits.json")

# Wire joint order. Index = bit number in every joint mask and array index in
# every per-joint array on the wire. Never reorder.
JOINT_IDS = ["N1", "N2", "H1", "H2", "H3", "T1", "HL", "HR"]
# The joints the neck and head envelope covers, in wire order (indices 0 to 4).
ENVELOPE_IDS = ["N1", "N2", "H1", "H2", "H3"]
# Named expressive poses the spine owns as POSTURE / KNOCK sequences (they lie outside the envelope).
SPINE_OWNED_POSES = ("tuck", "preen_left", "preen_right", "knock")
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
# Posture codes of the wire enum 'posture' (gen_messages.py) for the poses the spec names; travel_posture_mask and
# slope_mode_posture_mask are bit masks over these codes. tests/test_revc.py checks they equal the catalogue.
POSTURE_CODE = {"sit": 0, "stand": 1, "tall": 2}
# LIMITS_EXT carries this many i32 values per page (3 + 4 x 28 = 115 payload bytes, under the 120-byte limit).
LIMITS_EXT_PAGE_VALUES = 28


class SpecError(Exception):
    pass


def _num(pattern, text, what):
    """Pull one number out of a spec sentence; fail loudly if it moved."""
    m = re.search(pattern, text)
    if not m:
        raise SpecError("cannot find %s in spec text %r (pattern %r)" % (what, text, pattern))
    g = m.group(1)
    if g in WORDS:
        return float(WORDS[g])
    return float(g)


def _int(x, what):
    r = int(round(x))
    if abs(r - x) > 1e-6:
        raise SpecError("%s = %r is not a whole number in its wire unit" % (what, x))
    return r


def _same(a, b, what, tol=1e-9):
    if abs(a - b) > tol:
        raise SpecError("the spec states %s twice and the two disagree: %r and %r" % (what, a, b))


def in_envelope(safety, p):
    """True if the five-joint point p (cdeg, order N1, N2, H1, H2, H3) is inside the neck and head envelope.

    Integer arithmetic only, exactly as PROTOCOL.md section 8.12 states it, so that two controllers agree bit for bit."""
    n1, n2, h1, h2, h3 = p
    s = safety
    if not s["env_n1_min_cdeg"] <= n1 <= s["env_n1_max_cdeg"]:
        return False
    if not s["env_n2_min_cdeg"] <= n2 <= s["env_n2_max_cdeg"]:
        return False
    if n1 + n2 > s["env_n1_n2_sum_max_cdeg"]:
        return False
    if not s["env_h1_min_cdeg"] <= h1 <= s["env_h1_max_cdeg"]:
        return False
    if not s["env_h3_min_cdeg"] <= h3 <= s["env_h3_max_cdeg"]:
        return False
    if h2 < s["env_h2_min_cdeg"]:
        return False
    if 1000 * h2 > 1000 * s["env_h2_max_base_cdeg"] - s["env_h2_per_abs_h1_permille"] * abs(h1) \
            - s["env_h2_per_abs_h3_permille"] * abs(h3):
        return False
    return True


def build(spec):
    sl = spec["safety_limits"]
    rc = spec["realtime_controller"]
    decisions = []
    issues = []

    def decide(path, why):
        decisions.append({"key": path, "why": why})

    # ---------------------------------------------------------------- joints
    by_prefix = {}
    for j in spec["joints"]:
        by_prefix[j["name"].split("_")[0]] = j
    margin_deg = _num(r"less (\d+(?:\.\d+)?) degrees", sl["joint_range"], "joint range margin")
    margin_cdeg = _int(margin_deg * 100, "joint range margin")
    temp = sl["servo_temperature_C"]
    tq = sl["torque"]
    stall_nm = {}
    for a in spec["actuators"]:
        for jid in a["used_at"]:
            stall_nm[jid] = a["stall_torque_Nm"]
    joints = []
    for idx, jid in enumerate(JOINT_IDS):
        j = by_prefix[jid]
        is_hip = jid in ("HL", "HR")
        cap_key = "hips" if is_hip else jid
        speed = sl["joint_speed_deg_s"][cap_key]
        if j.get("speed_cap_deg_s") is not None and j["speed_cap_deg_s"] != speed:
            issues.append("joint %s: joints[].speed_cap_deg_s=%r differs from safety_limits.joint_speed_deg_s=%r; used the safety_limits value"
                          % (jid, j["speed_cap_deg_s"], speed))
        feetech = "STS3215" in j["actuator"]
        if feetech:
            frac = tq["hips_standing_fraction"] if is_hip else tq["neck_STS3215_fraction_of_stall"]
            torque_pm = _int(frac * 1000, "torque cap")
            retract_pm = _int(tq["hips_retracting_fraction"] * 1000, "retract cap") if is_hip else 0
            current_mA = 0
        else:
            torque_pm = 0
            retract_pm = 0
            current_mA = _int(tq["XL330_current_A"] * 1000, "current cap")
        hard_min = _int(j["range_deg"][0] * 100, "range")
        hard_max = _int(j["range_deg"][1] * 100, "range")
        rest = 0
        m = re.search(r"neutral S-pose is ([+-]?\d+(?:\.\d+)?)", j.get("zero", ""))
        if m:
            rest = _int(float(m.group(1)) * 100, "rest pose")
        if is_hip:
            rest = _int(j["poses_deg"]["seated_float"] * 100, "hip sit pose")
        joints.append({
            "joint": idx,
            "id": jid,
            "spec_name": j["name"],
            "assembly": j["assembly"],
            "bus": "A (Feetech)" if feetech else "B (Dynamixel)",
            "present": 1,
            "hard_min_cdeg": hard_min,
            "hard_max_cdeg": hard_max,
            "min_cdeg": hard_min + margin_cdeg,
            "max_cdeg": hard_max - margin_cdeg,
            "speed_cap_dps": _int(speed, "speed cap"),
            "torque_cap_permille": torque_pm,
            "torque_cap_retract_permille": retract_pm,
            "current_cap_mA": current_mA,
            "temp_slow_C": temp["slow"],
            "temp_sit_C": temp["sit"],
            "temp_cut_C": temp["cut"],
            "stall_ms": tq["stall_ms_to_limp"],
            "rest_cdeg": rest,
        })
    jmap = dict((j["id"], j) for j in joints)

    # ----------------------------------------------------------------- poses
    hip = by_prefix["HL"]["poses_deg"]
    if by_prefix["HR"]["poses_deg"] != hip:
        raise SpecError("left and right hip poses differ")
    hip_soft_max = jmap["HL"]["max_cdeg"]
    hip_poses = {}
    for wire_name, spec_name in (("sit", "seated_float"), ("stand", "stand"), ("tall", "tall")):
        v = _int(hip[spec_name] * 100, "hip pose")
        if v > hip_soft_max or v < jmap["HL"]["min_cdeg"]:
            issues.append("hip pose %s = %d cdeg lies outside the soft range [%d, %d] cdeg (joint table less %g degrees); "
                          "the pose is clamped to the soft limit in limits.json"
                          % (wire_name, v, jmap["HL"]["min_cdeg"], hip_soft_max, margin_deg))
            v = max(jmap["HL"]["min_cdeg"], min(hip_soft_max, v))
        hip_poses[wire_name + "_cdeg"] = v
    hip_poses["spec_tall_cdeg"] = _int(hip["tall"] * 100, "hip pose")

    ep = spec["expressive_poses_deg"]
    neutral = ep["neutral"]

    def named_pose(name):
        """expressive_poses_deg: joints not listed stay at the neutral S-pose (N1, N2), head joints at 0."""
        p = ep[name]
        out = []
        for jid in JOINT_IDS[:6]:
            if jid in p:
                v = p[jid]
            elif jid in ("N1", "N2"):
                v = neutral[jid]
            else:
                v = 0
            out.append(_int(v * 100, "pose %s %s" % (name, jid)))
        for jid, v in zip(JOINT_IDS[:6], out):
            if not jmap[jid]["min_cdeg"] <= v <= jmap[jid]["max_cdeg"]:
                raise SpecError("expressive pose %s: %s = %d cdeg is outside the soft range" % (name, jid, v))
        return out

    rest6 = [jmap[i]["rest_cdeg"] for i in JOINT_IDS[:6]]
    if named_pose("neutral") != rest6:
        raise SpecError("expressive_poses_deg.neutral %r differs from the neutral S-pose in joints[].zero %r"
                        % (named_pose("neutral"), rest6))
    poses = {
        "hips": hip_poses,
        "neck_rest_cdeg": rest6,
        "tuck_cdeg": named_pose("tuck"),
        "preen_left_cdeg": named_pose("preen_left"),
        "preen_right_cdeg": named_pose("preen_right"),
        "knock_cdeg": named_pose("knock"),
        "body_pitch_cdeg": {
            "sit": 0,
            "stand": _int(spec["stability"]["stand_pitch_deg"] * 100, "stand pitch"),
            "tall": _int(spec["stability"]["tall_pitch_deg"] * 100, "tall pitch"),
        },
    }
    for name in SPINE_OWNED_POSES:
        if poses[name + "_cdeg"][5] != 0:
            raise SpecError("pose %s moves the tail; the posture sequences in PROTOCOL.md do not" % name)
    decide("poses.body_pitch_cdeg.sit", "Spec gives the chest-up pitch standing and tall (stability.stand_pitch_deg, tall_pitch_deg); "
           "seated is taken as 0. These are the commanded attitudes the tilt and slope reflexes compare against.")

    # ---------------------------------------------------------------- motion
    w = sl["wheels"]
    cliff = sl["cliff"]
    bat = sl["battery"]
    exp = sl["command_expiry"]
    hbt = sl["brain_heartbeat"]
    link_text = rc["link_to_brain"]
    hb_hz = _num(r"(\d+) Hz heartbeat", link_text, "heartbeat rate")
    _same(hb_hz, hbt["heartbeat_hz"], "the heartbeat rate (link_to_brain, brain_heartbeat.heartbeat_hz)")
    state_hz = _num(r"(\d+) Hz state", link_text, "state rate")
    for b in spec["electronics"]["buses"]:
        if b["bus"] == "Brain to spine":
            _same(state_hz, _num(r"(\d+) Hz state", b["rate"], "state rate"), "the state rate")
    exp_floor = cliff["expected_floor_distance_mm"]
    drop = cliff["drop_beyond_expected_mm"]
    _same(drop, _num(r"more than (\d+) mm beyond", cliff["trigger"], "cliff drop"), "the cliff drop")
    trig = []
    for end in ("bow", "stern"):
        for pose in ("seated", "standing", "tall"):
            trig.append(_int((exp_floor[end][pose] + drop) * 10, "cliff trigger"))
    knock_max = None
    for t in spec["body_tools"]:
        if t["name"] == "knock":
            knock_max = int(_num(r"\.\.(\d+)", t["args"]["taps"], "knock taps"))
    _same(knock_max, sl["knock"]["taps_max"], "the most knock taps (body_tools.knock, safety_limits.knock.taps_max)")
    temp_slow_pct = _int(temp["slow_factor"] * 100, "thermal slow factor")
    motion = {
        "heartbeat_period_ms": _int(1000.0 / hb_hz, "heartbeat period"),
        "heartbeat_lost_ms": hbt["lost_ms"],
        "intent_ttl_max_ms": exp["spine_frame_ms"],
        "lease_max_ms": _int(exp["bodyd_lease_s"] * 1000, "lease"),
        "brain_lost_sit_ms": _int(_num(r"sit within (\d+(?:\.\d+)?) s", hbt["action"], "sit deadline") * 1000, "sit deadline"),
        "idle_sit_s": _int(_num(r"after (\d+) s", sl["idle_rule"], "idle rule"), "idle rule"),
        "wheel_speed_fwd_mm_s": _int(w["speed_m_s"] * 1000, "wheel speed"),
        "wheel_speed_fwd_confirmed_mm_s": _int(w["speed_floor_confirmed_m_s"] * 1000, "wheel speed confirmed"),
        "floor_confirm_mm": w["floor_confirm_mm"],
        "wheel_speed_rev_mm_s": _int(w["reverse_m_s"] * 1000, "reverse speed"),
        "wheel_accel_mm_s2": _int(w["accel_m_s2"] * 1000, "accel"),
        "wheel_brake_mm_s2": _int(w["brake_m_s2"] * 1000, "brake"),
        "yaw_rate_dps": _int(w["yaw_rate_deg_s"], "yaw rate"),
        "travel_per_command_mm": _int(w["travel_per_command_m"] * 1000, "travel"),
        "cliff_drop_mm": drop,
        "cliff_persist_ms": _int(_num(r"for (\d+) ms", cliff["trigger"], "cliff persistence"), "cliff persistence"),
        "cliff_backoff_mm": _int(_num(r"back off up to (\d+) mm", cliff["action"], "cliff back-off"), "cliff back-off"),
        "cliff_trigger_dmm": trig,
        "tilt_limit_cdeg": _int(_num(r"More than (\d+(?:\.\d+)?) degrees", sl["tilt"], "tilt limit") * 100, "tilt"),
        "tilt_persist_ms": _int(_num(r"for (\d+) ms", sl["tilt"], "tilt persistence"), "tilt persistence"),
        "pickup_persist_ms": _int(_num(r"for (\d+) ms", sl["free_fall_or_pick_up"], "pick-up persistence"), "pick-up persistence"),
        "battery_dock_only_pct": bat["sit_and_dock_only_percent"],
        "battery_sit_mV": _int(bat["sit_under_load_V"] * 1000, "battery"),
        "battery_rails_off_mV": _int(bat["rails_off_V"] * 1000, "battery"),
        "battery_protect_mV": _int(bat["pack_protection_V"] * 1000, "battery"),
        "thermal_slow_pct": temp_slow_pct,
        "knock_taps_max": knock_max,
    }
    brake_in_action = _num(r"Brake at (\d+(?:\.\d+)?) m/s2", cliff["action"], "cliff brake")
    _same(brake_in_action, w["brake_m_s2"], "the brake rate (cliff.action, wheels.brake_m_s2)")
    _same(_num(r"capped at (\d+(?:\.\d+)?) m/s2", w["brake_rule"], "brake rule cap"), w["brake_m_s2"],
          "the brake rate (wheels.brake_rule, wheels.brake_m_s2)")
    _same(w["floor_confirmation"]["distance_ahead_of_wheel_contact_mm"], w["floor_confirm_mm"],
          "the floor distance to confirm (wheels.floor_confirm_mm, floor_confirmation)")

    # ------------------------------------------------- link and reflex timing
    link = {
        "loop_period_ms": _int(1000.0 / rc["loop_hz"], "loop period"),
        "servo_bus_period_ms": _int(1000.0 / rc["servo_bus_hz"], "servo bus period"),
        "state_period_ms": _int(1000.0 / state_hz, "state period"),
        "sensors_period_ms": _int(1000.0 / _num(r"sensor summary at (\d+) Hz", link_text, "sensor summary rate"), "sensor period"),
        "ack_deadline_ms": _int(_num(r"answer within (\d+) ms", link_text, "answer time"), "answer time"),
        "ack_timeout_ms": _int(_num(r"(\d+) ms time-out", link_text, "time-out"), "time-out"),
        "max_retries": _int(_num(r"(\w+) retries", link_text, "retries"), "retries"),
        "brain_alive_low_ms": _int(_num(r"(\d+) ms low = brain lost", link_text, "brain-alive low time"), "brain-alive low time"),
        "heartbeat_gap_max_ms": _int(_num(r"heartbeat gaps under (\d+) ms", hbt["jitter_rule"], "heartbeat gap rule"), "gap"),
        "joint_move_max_ms": 10000,
        "lights_max_ms": 60000,
        "boot_max_ms": 2000,
        "host_boot_ms": 300,
        "hello_retry_ms": 250,
        "dup_window_ms": 500,
        "log_max_per_s": 10,
    }
    decide("link.boot_max_ms", "Not in the spec. The spine leaves BOOT within 2000 ms of reset.")
    decide("link.host_boot_ms", "Not in the spec. The host build stays in BOOT for exactly 300 ms (it leaves BOOT in the first tick at "
           "or after 300 ms from start), so that a client's HELLO retry path is exercised in every host-build test and two host "
           "controllers boot alike (PROTOCOL.md section 19, I-8).")
    decide("link.dup_window_ms", "Not in the spec. A repeated command counts as a retry only within 500 ms of the first copy "
           "(three attempts 50 ms apart take 100 ms).")
    decide("link.hello_retry_ms", "Not in the spec. The brain repeats HELLO every 250 ms until it is answered with HELLO_ACK.")
    decide("link.log_max_per_s", "Not in the spec. The spine sends at most 10 LOG frames per second.")
    decide("link.joint_move_max_ms", "Not in the spec. Longest duration field accepted by JOINT_MOVE.")
    decide("link.lights_max_ms", "Not in the spec. Longest timed light pattern; 0 means until replaced.")

    posture = sl["posture"]
    pickup_g = _num(r"under (\d+(?:\.\d+)?) g", sl["free_fall_or_pick_up"], "pick-up acceleration")
    reflex = {
        "thermal_hysteresis_C": temp["hysteresis_C"],
        "battery_persist_ms": _int(bat["persistence_s"] * 1000, "battery persistence"),
        "battery_low_clear_pct": _int(_num(r"releases at (\d+)%", bat["low_release"], "battery low release"), "battery release"),
        "held_clear_ms": _int(_num(r"released after (\d+(?:\.\d+)?) s", sl["free_fall_or_pick_up"], "held release") * 1000, "held"),
        "tilt_clear_ms": 1000,
        "servo_silent_fault_ms": 50,
        "motor_enable_off_after_sit_ms": hbt["sit_budget_ms"]["motor_enable_off_after_sit"],
        "hip_pose_tolerance_cdeg": 300,
        "pickup_accel_mg": _int(pickup_g * 1000, "pick-up acceleration"),
        "neck_soft_torque_permille": _int(_num(r"limited to (\d+)% of stall", sl["free_fall_or_pick_up"], "neck soft") * 10, "neck soft"),
    }
    for k, why in (
        ("tilt_clear_ms", "Not in the spec. TILT clears after the attitude is within the limit for 1000 ms."),
        ("servo_silent_fault_ms", "Not in the spec. A servo silent for five bus cycles (50 ms) raises SERVO_BUS."),
        ("hip_pose_tolerance_cdeg", "Not in the spec. The hips count as being at a named pose within 3.00 degrees of it."),
    ):
        decide("reflex." + k, why)

    # ------------------------------------------- safety: SAFETY_LIMITS payload
    env = sl["neck_head_keepout"]["envelope_deg"]
    kn = sl["knock"]
    fc = w["floor_confirmation"]
    slope = sl["slope"]

    def cd(v, what):
        return _int(v * 100, what)

    _same(env["H2"][1], env["H2_max_base"], "the envelope's highest head pitch (envelope_deg.H2, H2_max_base)")
    n1_stall = stall_nm["N1"]
    knock_n1_permille = int(math.floor(kn["n1_cap_Nm"] / n1_stall * 1000 + 1e-9))
    tip_mm_s = kn["tip_speed_max_m_s"] * 1000
    if "approach_n1_deg" in kn:     # revision C (Q16): measured on the 3D model at the knock pose, not derived from the tip speed
        approach_cdeg = cd(kn["approach_n1_deg"], "knock approach angle")
    else:
        approach_cdeg = _int(kn["final_approach_mm"] / tip_mm_s * kn["final_approach_n1_deg_s"] * 100, "knock approach angle")
    _same(_num(r"at most (\d+) taps", kn["profile"], "knock taps in the profile"), kn["taps_max"], "the most knock taps (profile)")
    _same(_num(r"(?:last|bill tip) (\d+) mm", kn["profile"], "knock final approach"), kn["final_approach_mm"], "the knock final approach")
    _same(_num(r"capped at (\d+(?:\.\d+)?) N-m", kn["profile"], "knock N1 cap"), kn["n1_cap_Nm"], "the knock N1 torque cap")
    sit_stand_ms = _int(posture["sit_stand_time_s"] * 1000, "sit to stand time")
    pose_rate_cdps = _int(posture["posture_rate_deg_s"] * 100, "posture rate")
    derived_rate = (hip_poses["stand_cdeg"] - hip_poses["sit_cdeg"]) * 1000.0 / sit_stand_ms
    if abs(derived_rate - pose_rate_cdps) > 0.5:
        raise SpecError("posture rate %d cdeg/s differs from (stand - sit) / sit_stand_time = %.1f" % (pose_rate_cdps, derived_rate))
    _same(posture["reflex_sit_rate_deg_s"], hbt["reflex_sit_rate_deg_s"], "the reflex sit rate (posture, brain_heartbeat)")
    _same(cliff["sensor_sample_period_ms"] * (cliff["confirm_readings"] - 1), motion["cliff_persist_ms"],
          "the cliff confirmation time (trigger 'for N ms', sample period x (readings - 1))")
    safety = {
        "env_n1_min_cdeg": cd(env["N1"][0], "envelope"),
        "env_n1_max_cdeg": cd(env["N1"][1], "envelope"),
        "env_n2_min_cdeg": cd(env["N2"][0], "envelope"),
        "env_n2_max_cdeg": cd(env["N2"][1], "envelope"),
        "env_n1_n2_sum_max_cdeg": cd(env["N1_plus_N2_max"], "envelope"),
        "env_h1_min_cdeg": cd(env["H1"][0], "envelope"),
        "env_h1_max_cdeg": cd(env["H1"][1], "envelope"),
        "env_h2_min_cdeg": cd(env["H2"][0], "envelope"),
        "env_h2_max_base_cdeg": cd(env["H2_max_base"], "envelope"),
        "env_h2_per_abs_h1_permille": _int(env["H2_per_abs_H1"] * 1000, "envelope coupling"),
        "env_h2_per_abs_h3_permille": _int(env["H2_per_abs_H3"] * 1000, "envelope coupling"),
        "env_h3_min_cdeg": cd(env["H3"][0], "envelope"),
        "env_h3_max_cdeg": cd(env["H3"][1], "envelope"),
        "hip_pose_rate_cdps": pose_rate_cdps,
        "hip_reflex_sit_dps": _int(posture["reflex_sit_rate_deg_s"], "reflex sit rate"),
        "sit_stand_ms": sit_stand_ms,
        "cliff_sample_period_ms": cliff["sensor_sample_period_ms"],
        "cliff_confirm_readings": cliff["confirm_readings"],
        "cliff_reaction_ms": cliff["reaction_ms"],
        "cliff_edge_to_brake_ms": cliff["worst_case_edge_to_brake_ms"],
        "floor_frames": fc["consecutive_frames"],
        "floor_frame_age_max_ms": fc["max_frame_age_ms"],
        "floor_tolerance_mm": fc["tolerance_mm"],
        "floor_tolerance_permille": _int(fc["tolerance_fraction"] * 1000, "floor tolerance"),
        "floor_bow_agree_mm": _int(_num(r"within (\d+) mm", fc["cross_check"], "floor cross-check"), "floor cross-check"),
        "slope_stop_cdeg": cd(slope["stop_and_sit_deg"], "slope"),
        "slope_clear_cdeg": cd(_num(r"until the slope is under (\d+(?:\.\d+)?) degrees", slope["rule"], "slope release"), "slope"),
        "slope_persist_ms": slope["persistence_ms"],
        "planned_stop_ramp_ms": _int(w["planned_stop_ramp_s"] * 1000, "planned stop ramp"),
        "knock_approach_dps": kn["final_approach_n1_deg_s"],
        "knock_approach_cdeg": approach_cdeg,
        "knock_press_cdeg": cd(kn["press_past_contact_deg"], "knock press"),
        "knock_contact_lag_cdeg": cd(kn["firmware_figures"]["contact_position_lag_deg"], "knock contact lag")
        if "contact_position_lag_deg" in kn.get("firmware_figures", {}) else 100,
        "knock_n1_torque_permille": knock_n1_permille,
        "knock_surface_min_mm": _int(_num(r"at least (\d+) mm ahead", kn["surface_rule"], "knock surface distance"), "knock surface"),
        "knock_reach_tolerance_mm": _int(_num(r"within (\d+) mm", kn["surface_rule"], "knock reach tolerance"), "knock reach"),
        "knock_held_force_dN": _int(kn["held_force_max_N"] * 10, "knock held force"),
        "knock_impact_force_dN": _int(kn["impact_force_max_N"] * 10, "knock impact force"),
        "pose_rest_cdeg": rest6[:5],
        "pose_tuck_cdeg": poses["tuck_cdeg"][:5],
        "pose_preen_left_cdeg": poses["preen_left_cdeg"][:5],
        "pose_preen_right_cdeg": poses["preen_right_cdeg"][:5],
        "pose_knock_cdeg": poses["knock_cdeg"][:5],
    }
    decide("safety.knock_contact_lag_cdeg", "Spec says 'press at most 3 deg past first contact' without saying how contact is seen. "
           "Decision: first contact is the first servo read in which N1's measured angle lags its commanded angle by 1.00 deg or "
           "more; in the host build (ideal plant) contact is the tick the commanded N1 reaches the knock pose's N1. Bench to confirm.")
    decide("safety.knock_approach_cdeg", ("From safety_limits.knock.approach_n1_deg (%.2f deg of N1, measured on the 3D model: the bill tip "
           "%g mm above the estimated surface). " % (approach_cdeg / 100.0, kn["final_approach_mm"]) if "approach_n1_deg" in kn else
           "Derived: the final %g mm at the tip speed limit %g mm/s at %g deg/s is %.2f deg of N1. " % (kn["final_approach_mm"], tip_mm_s,
           kn["final_approach_n1_deg_s"], approach_cdeg / 100.0)) + "The approach point is that far short of the knock pose's N1, "
           "reached by a straight line from rest.")
    decide("safety.knock_n1_torque_permille", "Derived: %.2f N-m / %.2f N-m (N1 stall, actuators) = %.4f, rounded down to %d per mille."
           % (kn["n1_cap_Nm"], n1_stall, kn["n1_cap_Nm"] / n1_stall, knock_n1_permille))
    decide("safety.slope_persist_ms", "Spec gives 0.5 s to trigger. Decision: the slope rule also clears only after the slope has been "
           "under slope_clear_cdeg for the same 500 ms, so that it does not chatter at 6 degrees.")

    # The envelope must sit inside the soft ranges, contain the rest pose and every named pose except the spine-owned ones.
    for jid, lo, hi in (("N1", "env_n1_min_cdeg", "env_n1_max_cdeg"), ("N2", "env_n2_min_cdeg", "env_n2_max_cdeg"),
                        ("H1", "env_h1_min_cdeg", "env_h1_max_cdeg"), ("H3", "env_h3_min_cdeg", "env_h3_max_cdeg"),
                        ("H2", "env_h2_min_cdeg", "env_h2_max_base_cdeg")):
        if safety[lo] < jmap[jid]["min_cdeg"] or safety[hi] > jmap[jid]["max_cdeg"]:
            raise SpecError("envelope for %s [%d, %d] is not inside the soft range [%d, %d]"
                            % (jid, safety[lo], safety[hi], jmap[jid]["min_cdeg"], jmap[jid]["max_cdeg"]))
    if not in_envelope(safety, rest6[:5]):
        raise SpecError("the neutral rest pose lies outside the neck and head envelope")
    inside, outside = [], []
    for name in ep:
        if name.startswith("_"):
            continue
        p = named_pose(name)[:5]
        (inside if in_envelope(safety, p) else outside).append(name)
    if sorted(outside) != sorted(SPINE_OWNED_POSES):
        raise SpecError("named poses outside the envelope are %r; the spec says exactly %r" % (sorted(outside), sorted(SPINE_OWNED_POSES)))
    # Revision C (Q23): the head-pitch band (envelope H2 min .. H2_max_base) is a clearance limit inside the head, so it
    # holds for the spine-owned postures too, although their neck joints lie outside the envelope.
    for name in SPINE_OWNED_POSES:
        h2 = named_pose(name)[3]
        if not safety["env_h2_min_cdeg"] <= h2 <= safety["env_h2_max_base_cdeg"]:
            raise SpecError("spine-owned pose %s has H2 %d cdeg, outside the head clearance band [%d, %d]"
                            % (name, h2, safety["env_h2_min_cdeg"], safety["env_h2_max_base_cdeg"]))
    for name, fr in sl["neck_head_keepout"].get("extra_frames_checked", {}).items():
        p = [rest6[0], rest6[1], cd(fr.get("H1", 0), "frame"), cd(fr.get("H2", 0), "frame"), cd(fr.get("H3", 0), "frame")]
        if not in_envelope(safety, p):
            raise SpecError("extra frame %s %r lies outside the envelope" % (name, p))

    # Worst-case reflex sit (PROTOCOL.md 13.1, section 19 I-2: it ends when MOTOR_ENABLE is low).
    # Control lane (Q21): brake from the highest wheel speed at the lowest brake rate of any mode (slope mode),
    # plus six ticks of the design-limit loop (realtime_controller.loop_timing).
    budget = hbt["sit_budget_ms"]
    slope_brake = sl["wheels"].get("slope_mode", {}).get("brake_m_s2")
    low_brake = min(motion["wheel_brake_mm_s2"], int(round(slope_brake * 1000))) if slope_brake else motion["wheel_brake_mm_s2"]
    brake_ms = motion["wheel_speed_fwd_confirmed_mm_s"] * 1000.0 / low_brake
    hips_ms = (hip_poses["tall_cdeg"] - hip_poses["sit_cdeg"]) * 10.0 / safety["hip_reflex_sit_dps"]
    ticks_ms = 6 * spec["realtime_controller"]["loop_timing"]["design_limit_period_ms"]
    worst_hips = brake_ms + hips_ms
    worst_total = worst_hips + reflex["motor_enable_off_after_sit_ms"] + ticks_ms
    if motion["heartbeat_lost_ms"] + worst_total > motion["brain_lost_sit_ms"] - 100:
        raise SpecError("detection + reflex sit %.0f ms leaves under 100 ms of the %d ms deadline"
                        % (motion["heartbeat_lost_ms"] + worst_total, motion["brain_lost_sit_ms"]))
    for got, key in ((brake_ms, "brake_from_highest_wheel_speed"), (hips_ms, "hips_tall_to_sit_at_45_deg_s"),
                     (ticks_ms, "tick_allowance"), (worst_total, "total")):
        if abs(got - budget[key]) > 1.0:
            raise SpecError("worst-case sit part %s: computed %.1f ms, spec sit_budget_ms says %r" % (key, got, budget[key]))
    _same(budget["deadline"], motion["brain_lost_sit_ms"], "the brain-lost sit deadline")
    reflex["worst_case_reflex_sit_hips_ms"] = _int(round(worst_hips), "worst-case sit")
    reflex["worst_case_reflex_sit_ms"] = _int(round(worst_total), "worst-case sit")
    if safety["hip_reflex_sit_dps"] > jmap["HL"]["speed_cap_dps"]:
        raise SpecError("reflex sit rate exceeds the hip speed cap")
    if safety["hip_pose_rate_cdps"] > jmap["HL"]["speed_cap_dps"] * 100:
        raise SpecError("posture rate exceeds the hip speed cap")

    # Revision C (final audit F6): while the wheels move, the yaw cap is the arc rule's (safety_limits.wheels.arc_rule), not the
    # turn-on-the-spot cap (motion.yaw_rate_dps); reversing never turns (safety_limits.wheels.reverse_rule, retrace only).
    wl = spec["safety_limits"]["wheels"]
    arc_dps = _int(wl["arc_rule"]["yaw_rate_deg_s"], "arc yaw rate") if "arc_rule" in wl else motion["yaw_rate_dps"]
    rev_dps = 0 if wl.get("reverse_rule", {}).get("mode") == "retrace" else motion["yaw_rate_dps"]

    def mode(speed, yaw):
        return {"speed_mm_s": speed, "accel_mm_s2": motion["wheel_accel_mm_s2"], "brake_mm_s2": motion["wheel_brake_mm_s2"],
                "yaw_rate_dps": yaw}
    wheel_modes = {
        "forward": mode(motion["wheel_speed_fwd_mm_s"], arc_dps),
        "forward_floor_confirmed": mode(motion["wheel_speed_fwd_confirmed_mm_s"], arc_dps),
        "reverse": mode(motion["wheel_speed_rev_mm_s"], rev_dps),
        "note": "Speeds and rates from 'motion', grouped per mode. yaw_rate_dps is the cap while the wheels move in that mode: the arc "
                "rule's cap moving forward, 0 reversing (retrace only); turning on the spot keeps motion.yaw_rate_dps. accel is the cap "
                "on speeding up and on the planned slowing at the end "
                "of a move; brake is the cap on every other deceleration, reached at once for an emergency stop and over "
                "safety.planned_stop_ramp_ms for a planned stop (PROTOCOL.md section 8.1). At the SLOW thermal step speed and "
                "yaw_rate are multiplied by motion.thermal_slow_pct / 100.",
    }

    geo = spec["undercarriages"]["glide"]["geometry_mm"]
    glide = {
        "body_type": int(spec["undercarriages"]["glide"]["body_type_code"], 16),
        "wheel_radius_um": _int(geo["wheel_diameter"] * 500, "wheel radius"),
        "track_um": _int(geo["track"] * 1000, "track"),
        "joints": list(JOINT_IDS),
        "locomotion": "wheels",
    }
    wl = spec["undercarriages"]["wade"]["limits"]
    wade = {
        "body_type": int(spec["undercarriages"]["wade"]["body_type_code"], 16),
        "locomotion": "none in protocol 2.x",
        "note": "Wade is recognised in HELLO_ACK. Its ten leg joints belong to the gait controller in the pelvis and are not "
                "addressed by protocol 2.x: POSTURE stand/tall, WHEEL_* and DEV_HIP_MOVE answer ERR_UNSUPPORTED_BODY. "
                "The figures below are copied from the spec for display only.",
        "display_only": {
            "speed_fwd_mm_s": _int(wl["speed_m_s"]["forward"] * 1000, "wade speed"),
            "speed_back_mm_s": _int(wl["speed_m_s"]["back"] * 1000, "wade speed"),
            "speed_side_mm_s": _int(wl["speed_m_s"]["sideways"] * 1000, "wade speed"),
            "command_expiry_ms": wl["command_expiry_ms"],
            "leg_torque_cap_permille": _int(wl["leg_torque_cap_fraction"] * 1000, "wade torque"),
        },
    }
    if wl["command_expiry_ms"] != exp["spine_frame_ms"]:
        issues.append("wade command expiry differs from the spine frame expiry")
    if "never drives it" not in sl["unknown_body"]:
        raise SpecError("safety_limits.unknown_body no longer says the spine never drives Wade")

    rules = build_rules(spec, motion, safety, link, reflex, decide)

    out = {
        "about": "Limit table for the Risha safety controller, generated by gen_limits.py from design/spec.json. Do not edit by hand.",
        "source": {"file": "design/spec.json", "schema_version": spec.get("schema_version"), "date": spec.get("date"),
                   "revision": spec.get("revision")},
        "units": {
            "_cdeg": "0.01 degree",
            "_cdps": "0.01 degree per second",
            "_dps": "degree per second",
            "_permille": "thousandths (of the servo stall torque, or of a distance)",
            "_mA": "milliampere",
            "_mV": "millivolt",
            "_mg": "thousandths of standard gravity",
            "_C": "degree Celsius",
            "_ms": "millisecond",
            "_s": "second",
            "_mm": "millimetre",
            "_dmm": "0.1 millimetre",
            "_dN": "0.1 newton",
            "_um": "micrometre",
            "_mm_s": "millimetre per second",
            "_mm_s2": "millimetre per second squared",
            "_pct": "percent",
            "frame": "x forward, y to the robot's left, z up; positive yaw turns left",
        },
        "joint_order": list(JOINT_IDS),
        "envelope_joint_order": list(ENVELOPE_IDS),
        "body_types": {"none": 0, "glide": glide["body_type"], "wade": wade["body_type"], "unknown": 255},
        "joints": joints,
        "poses": poses,
        "motion": motion,
        "safety": safety,
        "wheel_modes": wheel_modes,
        "cliff_trigger_order": ["bow_sit", "bow_stand", "bow_tall", "stern_sit", "stern_stand", "stern_tall"],
        "link": link,
        "reflex": reflex,
        "identity_chip": identity_chip(spec),
        "envelope_check": {"inside": sorted(inside), "outside_spine_owned": sorted(outside)},
        "bodies": {"glide": glide, "wade": wade},
        "decisions": decisions,
        "spec_inconsistencies": issues,
    }
    out = _insert_after(out, "safety", "rules", rules)
    out = _insert_after(out, "bodies", "limits_ext", build_limits_ext(spec, out))
    return out


def _insert_after(d, after, key, value):
    o = {}
    for k, v in d.items():
        o[k] = v
        if k == after:
            o[key] = value
    return o


def _path_get(limits, path):
    """Resolve a limits.json path such as 'joints[3].hard_min_cdeg' or 'poses.tuck_cdeg[2]'."""
    node = limits
    for part in path.split("."):
        m = re.match(r"^([A-Za-z_0-9]+)((?:\[\d+\])*)$", part)
        if not m:
            raise SpecError("bad limits path %r" % path)
        node = node[m.group(1)]
        for idx in re.findall(r"\[(\d+)\]", m.group(2)):
            node = node[int(idx)]
    return node


def build_rules(spec, motion, safety, link, reflex, decide):
    """Revision C rules the spine enforces by itself (wheels, cliff, knock, loop, sit, link), as integers.

    Every figure is read from spec.json; where the spec states a figure twice the two are compared and the script stops if
    they differ (the same rule as for the revision B blocks)."""
    sl = spec["safety_limits"]
    rc = spec["realtime_controller"]
    w = sl["wheels"]
    c = sl["cliff"]
    kn = sl["knock"]
    post = sl["posture"]
    for key in ("arc_rule", "slope_mode", "reverse_rule", "travel_poses"):
        if key not in w:
            raise SpecError("safety_limits.wheels.%s is missing: this generator builds protocol 2.1 for revision C" % key)
    arc, sm, rv, tp = w["arc_rule"], w["slope_mode"], w["reverse_rule"], w["travel_poses"]
    r = {}

    # ---- arc rule: yaw cap while moving forward, the faster wheel at the forward cap, no floor-confirmed boost
    r["arc_yaw_dps"] = _int(arc["yaw_rate_deg_s"], "arc yaw rate")
    _same(_num(r"capped at (\d+(?:\.\d+)?) deg/s", arc["rule"], "arc rule yaw cap"), arc["yaw_rate_deg_s"], "the arc yaw cap (arc_rule.rule)")
    arc_level = _int(_num(r"\((\d+(?:\.\d+)?) m/s level", arc["wheel_speed_cap"], "arc wheel cap") * 1000, "arc wheel cap")
    _same(arc_level, motion["wheel_speed_fwd_mm_s"], "the arc wheel-speed cap (arc_rule.wheel_speed_cap, wheels.speed_m_s)")
    if "no floor-confirmed boost" not in arc["wheel_speed_cap"]:
        raise SpecError("arc_rule.wheel_speed_cap no longer says there is no floor-confirmed boost in an arc")
    r["arc_wheel_speed_mm_s"] = arc_level
    r["arc_boost"] = 0
    if r["arc_yaw_dps"] > motion["yaw_rate_dps"]:
        raise SpecError("the arc yaw cap is above the turn-on-the-spot cap")

    # ---- slope mode
    r["slope_mode_on_cdeg"] = _int(sm["threshold_deg"] * 100, "slope mode threshold")
    r["slope_mode_on_persist_ms"] = _int(sm["persistence_ms"], "slope mode persistence")
    r["slope_mode_off_cdeg"] = _int(sm["release_deg"] * 100, "slope mode release")
    r["slope_mode_off_persist_ms"] = _int(sm["release_persistence_ms"], "slope mode release time")
    _same(_num(r"below (\d+(?:\.\d+)?) deg for", sm["rule"], "slope mode release in the rule"), sm["release_deg"], "the slope-mode release angle")
    _same(_num(r"deg for (\d+) ms", sm["rule"], "slope mode release time in the rule"), sm["release_persistence_ms"],
          "the slope-mode release time")
    r["slope_mode_speed_mm_s"] = _int(sm["speed_m_s"] * 1000, "slope mode speed")
    _same(_num(r"(\d+(?:\.\d+)?) in slope mode", arc["wheel_speed_cap"], "arc cap in slope mode"), sm["speed_m_s"],
          "the slope-mode forward cap (arc_rule.wheel_speed_cap, slope_mode.speed_m_s)")
    r["slope_mode_spin_dps"] = _int(sm["turn_on_the_spot_yaw_deg_s"], "slope mode spin")
    r["slope_mode_brake_mm_s2"] = _int(sm["brake_m_s2"] * 1000, "slope mode brake")
    _same(_num(r"\((\d+(?:\.\d+)?) m/s2 in slope mode", w["brake_rule"], "slope brake in the brake rule"), sm["brake_m_s2"],
          "the slope-mode brake (wheels.brake_rule, slope_mode.brake_m_s2)")
    _same(_num(r"\((\d+(?:\.\d+)?) in slope mode\)", c["action"], "slope brake in cliff.action"), sm["brake_m_s2"],
          "the slope-mode brake (cliff.action, slope_mode.brake_m_s2)")
    r["slope_mode_boost"] = 1 if sm["floor_confirmed_boost"] else 0
    r["slope_mode_posture_mask"] = sum(1 << POSTURE_CODE[p] for p in sm["poses_allowed"])
    r["wheel_start_settle_ms"] = _int(sm["start_settle_ms"], "start settle")
    if r["slope_mode_on_cdeg"] <= r["slope_mode_off_cdeg"] or r["slope_mode_on_cdeg"] >= safety["slope_stop_cdeg"]:
        raise SpecError("slope mode must start above its release angle and below the stop-and-sit slope")
    if r["slope_mode_speed_mm_s"] > motion["wheel_speed_fwd_mm_s"] or r["slope_mode_spin_dps"] > motion["yaw_rate_dps"] \
            or r["slope_mode_brake_mm_s2"] > motion["wheel_brake_mm_s2"]:
        raise SpecError("a slope-mode cap is above the level cap")

    # ---- reverse rule (retrace only) and the reflex back-off
    if rv["mode"] != "retrace":
        raise SpecError("wheels.reverse_rule.mode is %r; protocol 2.1 implements 'retrace'" % rv["mode"])
    r["reverse_yaw_dps"] = 0
    r["retrace_allowance_max_mm"] = _int(rv["allowance_max_mm"], "retrace allowance")
    r["retrace_heading_tol_cdeg"] = _int(rv["heading_tolerance_deg"] * 100, "retrace heading tolerance")
    slip = [x for x in rv["allowance_cleared_by"] if x.startswith("wheel slip")]
    if len(slip) != 1:
        raise SpecError("reverse_rule.allowance_cleared_by no longer names wheel slip once")
    r["retrace_slip_permille"] = _int(_num(r"more than (\d+) percent", slip[0], "slip percent") * 10, "slip")
    r["retrace_slip_cdeg"] = _int(_num(r"or (\d+(?:\.\d+)?) deg\)", slip[0], "slip angle") * 100, "slip")
    r["backoff_no_allowance_mm_s"] = _int(rv["reflex_backoff_speed_m_s"] * 1000, "no-allowance back-off speed")
    if rv["reflex_backoff_without_allowance"] != "disabled until bench gate":
        raise SpecError("reverse_rule.reflex_backoff_without_allowance changed (%r): decide the build value"
                        % rv["reflex_backoff_without_allowance"])
    r["backoff_no_allowance_enabled"] = 0
    decide("rules.backoff_no_allowance_enabled", "Bench gate (spec wheels.reverse_rule.reflex_backoff_without_allowance, 'disabled until "
           "bench gate'): 0 = the back-off without a retrace allowance is compiled off; the robot brakes and sits without backing "
           "off. Set to 1 only after the week-7 edge bench, by a spec change, never in the firmware alone.")

    # ---- travel poses and the back-off by pose
    r["travel_posture_mask"] = sum(1 << POSTURE_CODE[p] for p in tp["poses"])
    if "ERR_POSTURE" not in tp["rule"]:
        raise SpecError("wheels.travel_poses.rule no longer names ERR_POSTURE")
    bp = c["backoff_by_pose_mm"]
    r["backoff_sit_mm"], r["backoff_stand_mm"], r["backoff_tall_mm"] = bp["seated"], bp["standing"], bp["tall"]
    _same(c["backoff_max_mm"], motion["cliff_backoff_mm"], "the longest cliff back-off (cliff.backoff_max_mm, cliff.action)")
    if max(bp.values()) > motion["cliff_backoff_mm"]:
        raise SpecError("a back-off by pose is longer than cliff.backoff_max_mm")
    for pose, code in POSTURE_CODE.items():
        moves = (r["travel_posture_mask"] >> code) & 1
        if not moves and bp[{"sit": "seated", "stand": "standing", "tall": "tall"}[pose]] != 0:
            raise SpecError("the robot backs off in %s, a pose the wheels may not move in" % pose)

    # ---- six cliff sensors: the side row, stale readings, the read schedule
    n_sensors = int(_num(r"Any of the (\w+) sensors", c["trigger"], "number of cliff sensors"))
    names = sorted(s["name"] for s in spec["sensors"] if s["name"].startswith("cliff_")) if "sensors" in spec else []
    if names and len(names) != n_sensors:
        raise SpecError("cliff.trigger names %d sensors; spec sensors lists %d (%r)" % (n_sensors, len(names), names))
    if sorted(c["expected_floor_distance_mm"]) != ["bow", "side", "stern"]:
        raise SpecError("cliff.expected_floor_distance_mm rows are %r" % sorted(c["expected_floor_distance_mm"]))
    r["cliff_sensor_count"] = n_sensors
    side = c["expected_floor_distance_mm"]["side"]
    r["cliff_floor_side_dmm"] = [_int(side[p] * 10, "side floor") for p in ("seated", "standing", "tall")]
    r["cliff_trigger_side_dmm"] = [_int((side[p] + c["drop_beyond_expected_mm"]) * 10, "side trigger")
                                   for p in ("seated", "standing", "tall")]
    st = c["stale_reading"]
    r["cliff_stale_readings"] = st["stale_after_readings"]
    r["cliff_stale_ms"] = st["stale_after_ms"]
    _same(st["stale_after_readings"] * c["sensor_sample_period_ms"], st["stale_after_ms"],
          "the stale-reading time (stale_after_readings x sensor_sample_period_ms, stale_after_ms)")
    r["cliff_stale_fault_ms"] = _int(_num(r"stale for (\d+) ms more", st["rule"], "stale fault time"), "stale fault time")

    # ---- knock: surface tolerance and the reach band
    r["knock_surface_tolerance_mm"] = _int(kn["surface_tolerance_mm"], "knock surface tolerance")
    _same(kn["surface_tolerance_mm"], safety["knock_reach_tolerance_mm"], "the knock surface tolerance (surface_tolerance_mm, surface_rule)")
    _same(kn["firmware_figures"]["reach_tolerance_mm"], kn["surface_tolerance_mm"], "the knock reach tolerance (firmware_figures)")
    _same(_int(kn["firmware_figures"]["n1_torque_cap_fraction"] * 1000, "knock cap"), safety["knock_n1_torque_permille"],
          "the knock N1 torque cap (firmware_figures.n1_torque_cap_fraction, n1_cap_Nm / stall)")
    r["knock_reach_below_mm"] = _int(kn["reach_band_mm"]["below"], "reach band")
    r["knock_reach_above_mm"] = _int(kn["reach_band_mm"]["above"], "reach band")
    if "knock stays disabled" not in kn.get("bench_gate", ""):
        raise SpecError("safety_limits.knock.bench_gate no longer says the knock stays disabled: decide rules.knock_enabled")
    r["knock_enabled"] = 0
    decide("rules.knock_enabled", "Bench gate (spec safety_limits.knock.bench_gate; founder decision 35, safe answer 'off until "
           "then'): 0 = real firmware refuses KNOCK with ERR_DEV_ONLY unless the build is a development build with the jumper "
           "fitted; the host build runs the knock so its tests still run. Set to 1 by a spec change after the week-7 tip bench.")

    # ---- loop rule and the cliff read schedule (final re-check G4: the firmware generates these, nothing typed in)
    lt = rc["loop_timing"]
    _same(lt["nominal_period_ms"], link["loop_period_ms"], "the loop period (loop_timing.nominal_period_ms, loop_hz)")
    r["loop_design_limit_ms"] = _int(lt["design_limit_period_ms"], "loop design limit")
    r["loop_late_window_ticks"] = _int(lt["late_window_ticks"], "late window")
    r["loop_late_window_sum_ms"] = _int(_num(r"last \d+ gaps above (\d+) ms", lt["late_rule"], "late window sum"), "late window sum")
    _same(r["loop_late_window_sum_ms"], lt["late_window_ticks"] * lt["design_limit_period_ms"],
          "the late-window sum (late_rule, late_window_ticks x design_limit_period_ms)")
    r["max_single_gap_ms"] = _int(lt["max_single_gap_ms"], "max single gap")
    _same(_num(r"any single gap is above (\d+) ms", lt["late_rule"], "single gap in late_rule"), lt["max_single_gap_ms"],
          "the single-gap limit (late_rule, max_single_gap_ms)")
    _same(lt["max_single_gap_ms"], 2 * link["loop_period_ms"], "the single-gap limit (two ticks of the nominal loop)")
    r["cliff_read_period_ms"] = _int(_num(r"on a (\d+) ms time base", lt["cliff_sampling_rule"], "cliff time base"), "cliff time base")
    _same(r["cliff_read_period_ms"], c["sensor_sample_period_ms"], "the cliff read period (cliff_sampling_rule, sensor_sample_period_ms)")
    e2b = c["sensor_sample_period_ms"] * c["confirm_readings"] + lt["max_single_gap_ms"] + c["sensor_latency_ms"] + c["reaction_ms"]
    _same(e2b, c["worst_case_edge_to_brake_ms"], "the worst edge-to-brake time (readings + one late tick + latency + reaction, "
          "cliff.worst_case_edge_to_brake_ms)")
    even = c["sensor_sample_period_ms"] * c["confirm_readings"] + c["sensor_latency_ms"] + c["reaction_ms"]
    _same(_num(r"\((\d+) ms on an even", c["timing_basis"], "even-loop edge-to-brake"), even, "the even-loop edge-to-brake time")

    # ---- sit-done bound, wheel plausibility, transmit blocked, power-up grace
    r["sit_arrive_margin_ms"] = _int(post["sit_arrive_margin_ms"], "sit arrive margin")
    r["sit_no_progress_ms"] = _int(post["sit_no_progress_ms"], "sit no progress")
    r["sit_give_up_ms"] = _int(post["sit_give_up_ms"], "sit give up")
    for k in ("sit_arrive_margin_ms", "sit_no_progress_ms", "sit_give_up_ms"):
        if "(%d ms)" % r[k] not in post["sit_done_rule"]:
            raise SpecError("posture.sit_done_rule no longer states %s = %d ms" % (k, r[k]))
    sp = w["speed_plausibility"]
    r["wheel_mismatch_mm_s"] = _int(sp["mismatch_mm_s"], "wheel mismatch")
    r["wheel_mismatch_ms"] = _int(sp["persist_ms"], "wheel mismatch time")
    hbt = sl["brain_heartbeat"]
    r["transmit_blocked_ms"] = _int(hbt["transmit_blocked_ms"], "transmit blocked")
    _same(hbt["lost_after_heartbeat_periods"] * motion["heartbeat_period_ms"], motion["heartbeat_lost_ms"],
          "the heartbeat loss time (lost_after_heartbeat_periods x period, lost_ms)")
    pg = rc["power_up_grace"]
    r["power_up_grace_ms"] = _int(pg["grace_ms"], "power-up grace")
    _same(pg["silent_fault_ms"], reflex["servo_silent_fault_ms"], "the silent-device time (power_up_grace.silent_fault_ms, "
          "reflex.servo_silent_fault_ms)")
    return r


# realtime_controller.limits_checksum.must_also_cover, group by group: (label the spec line starts with, limits.json paths).
def _ext_groups(limits):
    j = ["joints[%d].%s" % (i, k) for i in range(len(limits["joints"])) for k in ("hard_min_cdeg", "hard_max_cdeg", "rest_cdeg")]
    p = ["poses.hips.sit_cdeg", "poses.hips.stand_cdeg", "poses.hips.tall_cdeg",
         "poses.body_pitch_cdeg.sit", "poses.body_pitch_cdeg.stand", "poses.body_pitch_cdeg.tall"]
    p += ["poses.neck_rest_cdeg[%d]" % i for i in range(len(limits["poses"]["neck_rest_cdeg"]))]
    for name in SPINE_OWNED_POSES:
        p += ["poses.%s_cdeg[%d]" % (name, i) for i in range(len(ENVELOPE_IDS))]
    b = ["bodies.glide.wheel_radius_um", "bodies.glide.track_um"]
    rf = ["reflex.%s" % k for k in limits["reflex"]]
    ln = ["link.%s" % k for k in limits["link"]]
    wr = ["rules.%s" % k for k in ("arc_yaw_dps", "arc_wheel_speed_mm_s", "arc_boost",
                                   "slope_mode_on_cdeg", "slope_mode_on_persist_ms", "slope_mode_off_cdeg", "slope_mode_off_persist_ms",
                                   "slope_mode_speed_mm_s", "slope_mode_spin_dps", "slope_mode_brake_mm_s2", "slope_mode_boost",
                                   "slope_mode_posture_mask", "wheel_start_settle_ms",
                                   "reverse_yaw_dps", "retrace_allowance_max_mm", "retrace_heading_tol_cdeg", "retrace_slip_permille",
                                   "retrace_slip_cdeg", "backoff_no_allowance_mm_s", "backoff_no_allowance_enabled",
                                   "travel_posture_mask", "backoff_sit_mm", "backoff_stand_mm", "backoff_tall_mm")]
    cl = ["motion.cliff_trigger_dmm[%d]" % i for i in range(len(limits["motion"]["cliff_trigger_dmm"]))]
    cl += ["rules.cliff_trigger_side_dmm[%d]" % i for i in range(3)] + ["rules.cliff_floor_side_dmm[%d]" % i for i in range(3)]
    cl += ["rules.cliff_sensor_count", "rules.cliff_stale_readings", "rules.cliff_stale_ms", "rules.cliff_stale_fault_ms"]
    kk = ["safety.knock_approach_cdeg", "safety.knock_n1_torque_permille", "safety.knock_contact_lag_cdeg",
          "safety.knock_reach_tolerance_mm", "rules.knock_surface_tolerance_mm", "rules.knock_reach_below_mm",
          "rules.knock_reach_above_mm", "rules.knock_enabled"]
    ft = ["rules.%s" % k for k in ("loop_design_limit_ms", "loop_late_window_ticks", "loop_late_window_sum_ms", "max_single_gap_ms",
                                   "cliff_read_period_ms", "sit_arrive_margin_ms", "sit_no_progress_ms", "sit_give_up_ms",
                                   "wheel_mismatch_mm_s", "wheel_mismatch_ms", "transmit_blocked_ms", "power_up_grace_ms")]
    return [("joints", j), ("poses", p), ("bodies", b), ("reflex", rf), ("link", ln), ("revision C wheel rules", wr),
            ("revision C cliff figures", cl), ("revision C knock figures", kk), ("firmware timing figures", ft)]


def build_limits_ext(spec, limits):
    """The LIMITS_EXT read-back and the order limits_ext_crc32 covers (PROTOCOL.md 9.5)."""
    cover = spec["realtime_controller"]["limits_checksum"]["must_also_cover"]
    groups = _ext_groups(limits)
    if len(cover) != len(groups):
        raise SpecError("limits_checksum.must_also_cover has %d groups; gen_limits.py maps %d. Map the new group first"
                        % (len(cover), len(groups)))
    fields, index = [], []
    for (label, paths), line in zip(groups, cover):
        if not line.startswith(label + ":"):
            raise SpecError("must_also_cover line %r does not start with %r: the groups moved" % (line, label))
        index.append({"group": label, "first": len(fields), "count": len(paths)})
        for path in paths:
            v = _path_get(limits, path)
            if isinstance(v, bool) or not isinstance(v, int):
                raise SpecError("LIMITS_EXT figure %s is %r, not an integer" % (path, v))
            if not -2 ** 31 <= v < 2 ** 31:
                raise SpecError("LIMITS_EXT figure %s does not fit i32" % path)
            fields.append([path, v])
    if len(set(p for p, _ in fields)) != len(fields):
        raise SpecError("a LIMITS_EXT figure is listed twice")
    n = len(fields)
    return {
        "note": "Read back with GET_LIMITS_EXT page 0 .. pages - 1 (LIMITS_EXT, PROTOCOL.md 9.5). Each value is an i32 copy of the "
                "limits.json figure at its path. limits_ext_crc32 = CRC-32 (zlib) over the 308 bytes of limits_crc32 followed by "
                "these values, in this order, as little-endian i32.",
        "page_values": LIMITS_EXT_PAGE_VALUES,
        "pages": (n + LIMITS_EXT_PAGE_VALUES - 1) // LIMITS_EXT_PAGE_VALUES,
        "count": n,
        "groups": index,
        "fields": fields,
    }


def identity_chip(spec):
    """Byte layout of the keel identity memory, parsed from realtime_controller.identity_chip_layout_proposed."""
    t = spec["realtime_controller"]["identity_chip_layout_proposed"]
    part = spec["keel_interface"]["identity_chip"]["part"]
    contents = spec["keel_interface"]["identity_chip"]["contents"]
    if "CRC-32" not in contents:
        raise SpecError("keel_interface.identity_chip no longer names CRC-32")
    m = re.search(r"bytes 0-1 '(.)' '(.)'; 2 layout version \((\d+)\); 3 body type; 4 hardware revision; 5-12 serial; "
                  r"13-16 CRC-32 \(IEEE 802\.3[^)]*\) of bytes 0-12, low byte first; .*records follow from byte (\d+), "
                  r"each ending in its own CRC-32", t)
    if not m:
        raise SpecError("cannot parse identity_chip_layout_proposed %r" % t)
    addr = re.search(r"at address (0x[0-9A-Fa-f]+)", part)
    if not addr:
        raise SpecError("cannot find the identity chip's I2C address in %r" % part)
    return {
        "i2c_address": int(addr.group(1), 16),
        "magic": [ord(m.group(1)), ord(m.group(2))],
        "layout_version": int(m.group(3)),
        "offset_layout_version": 2,
        "offset_body_type": 3,
        "offset_hw_rev": 4,
        "offset_serial": 5,
        "serial_len": 8,
        "offset_crc32": 13,
        "crc32_covers_bytes": [0, 12],
        "records_from": int(m.group(4)),
        "header_len": 17,
        "crc": "CRC-32/ISO-HDLC (IEEE 802.3, as zlib.crc32), stored low byte first",
        "status_rule": "BODY_PRESENT not grounded: NOT_PRESENT. No answer at the address: READ_ERROR. Wrong magic, layout version "
                       "or CRC: BAD_CHECKSUM. Good CRC but body type not 0x01 or 0x02: UNKNOWN_TYPE. Otherwise OK.",
    }


def m_brake_ms(motion):
    """Time to brake from the highest speed cap at the reflex deceleration, in ms."""
    return motion["wheel_speed_fwd_confirmed_mm_s"] * 1000.0 / motion["wheel_brake_mm_s2"]


def render(limits):
    return json.dumps(limits, indent=1, sort_keys=False) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--spec", default=DEFAULT_SPEC)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--check", action="store_true", help="do not write; exit 1 if the file on disk differs")
    a = ap.parse_args(argv)
    with open(a.spec) as f:
        spec = json.load(f)
    text = render(build(spec))
    if a.check:
        try:
            with open(a.out) as f:
                same = f.read() == text
        except OSError:
            same = False
        print("limits.json is %s" % ("up to date" if same else "OUT OF DATE"))
        return 0 if same else 1
    with open(a.out, "w") as f:
        f.write(text)
    lim = json.loads(text)
    print("wrote %s: %d joints, %d motion fields, %d safety fields, %d rule fields, %d LIMITS_EXT figures in %d pages, "
          "%d decisions, %d spec inconsistencies"
          % (a.out, len(lim["joints"]), len(lim["motion"]), len(lim["safety"]), len(lim["rules"]), lim["limits_ext"]["count"],
             lim["limits_ext"]["pages"], len(lim["decisions"]), len(lim["spec_inconsistencies"])))
    for i in lim["spec_inconsistencies"]:
        print("  spec inconsistency: " + i)
    return 0


if __name__ == "__main__":
    sys.exit(main())
