#!/usr/bin/env python3
"""Generate limits.json from design/spec.json (revision B).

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
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}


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
    approach_cdeg = _int(kn["final_approach_mm"] / tip_mm_s * kn["final_approach_n1_deg_s"] * 100, "knock approach angle")
    _same(_num(r"at most (\d+) taps", kn["profile"], "knock taps in the profile"), kn["taps_max"], "the most knock taps (profile)")
    _same(_num(r"last (\d+) mm", kn["profile"], "knock final approach"), kn["final_approach_mm"], "the knock final approach")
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
        "knock_contact_lag_cdeg": 100,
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
    decide("safety.knock_approach_cdeg", "Derived, not a free choice: the final 10 mm at the tip speed limit 25 mm/s takes 0.4 s, "
           "which is 4.00 deg of N1 at 10 deg/s. The approach point is 4.00 deg of N1 short of the knock pose along the straight "
           "line from rest to the knock pose.")
    decide("safety.knock_n1_torque_permille", "Derived: 0.48 N-m / %.2f N-m (N1 stall, actuators) = %.4f, rounded down to %d per mille."
           % (n1_stall, kn["n1_cap_Nm"] / n1_stall, knock_n1_permille))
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
    for name, fr in sl["neck_head_keepout"].get("extra_frames_checked", {}).items():
        p = [rest6[0], rest6[1], cd(fr.get("H1", 0), "frame"), cd(fr.get("H2", 0), "frame"), cd(fr.get("H3", 0), "frame")]
        if not in_envelope(safety, p):
            raise SpecError("extra frame %s %r lies outside the envelope" % (name, p))

    # Worst-case reflex sit (PROTOCOL.md 13.1, section 19 I-2: it ends when MOTOR_ENABLE is low).
    brake_ms = m_brake_ms(motion)
    hips_ms = (hip_poses["tall_cdeg"] - hip_poses["sit_cdeg"]) * 10.0 / safety["hip_reflex_sit_dps"]
    worst_hips = brake_ms + hips_ms
    worst_total = worst_hips + reflex["motor_enable_off_after_sit_ms"]
    if worst_total > motion["brain_lost_sit_ms"]:
        raise SpecError("reflex sit from tall at full speed takes %.0f ms to motors off, over the %d ms deadline"
                        % (worst_total, motion["brain_lost_sit_ms"]))
    budget = hbt["sit_budget_ms"]
    for got, key in ((brake_ms, "brake_from_floor_confirmed_cap"), (hips_ms, "hips_tall_to_sit_at_45_deg_s"), (worst_total, "total")):
        if abs(got - budget[key]) > 1.0:
            raise SpecError("worst-case sit part %s: computed %.1f ms, spec sit_budget_ms says %r" % (key, got, budget[key]))
    _same(budget["deadline"], motion["brain_lost_sit_ms"], "the brain-lost sit deadline")
    reflex["worst_case_reflex_sit_hips_ms"] = _int(round(worst_hips), "worst-case sit")
    reflex["worst_case_reflex_sit_ms"] = _int(round(worst_total), "worst-case sit")
    if safety["hip_reflex_sit_dps"] > jmap["HL"]["speed_cap_dps"]:
        raise SpecError("reflex sit rate exceeds the hip speed cap")
    if safety["hip_pose_rate_cdps"] > jmap["HL"]["speed_cap_dps"] * 100:
        raise SpecError("posture rate exceeds the hip speed cap")

    def mode(speed):
        return {"speed_mm_s": speed, "accel_mm_s2": motion["wheel_accel_mm_s2"], "brake_mm_s2": motion["wheel_brake_mm_s2"],
                "yaw_rate_dps": motion["yaw_rate_dps"]}
    wheel_modes = {
        "forward": mode(motion["wheel_speed_fwd_mm_s"]),
        "forward_floor_confirmed": mode(motion["wheel_speed_fwd_confirmed_mm_s"]),
        "reverse": mode(motion["wheel_speed_rev_mm_s"]),
        "note": "Same numbers as 'motion', grouped per mode. accel is the cap on speeding up and on the planned slowing at the end "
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

    return {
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
    print("wrote %s: %d joints, %d motion fields, %d safety fields, %d decisions, %d spec inconsistencies"
          % (a.out, len(lim["joints"]), len(lim["motion"]), len(lim["safety"]), len(lim["decisions"]),
             len(lim["spec_inconsistencies"])))
    for i in lim["spec_inconsistencies"]:
        print("  spec inconsistency: " + i)
    return 0


if __name__ == "__main__":
    sys.exit(main())
