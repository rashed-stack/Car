#!/usr/bin/env python3
"""Generate limits.json from design/spec.json.

limits.json is the limit table the safety controller ("spine") firmware
compiles in and the simulator loads. Every number is an integer in the wire
unit named by the key suffix (see the "units" block in the output), so the
C++ side can use it without floating point and the two read-back messages
(JOINT_LIMITS and MOTION_LIMITS) can be filled straight from it:

  * limits["joints"][i] holds every JOINT_LIMITS payload field by name.
  * limits["motion"]    holds every MOTION_LIMITS payload field by name.

Values come from spec.json at run time. Where the spec gives a number only
inside a sentence it is parsed out of that sentence, and the script stops
with an error if the sentence no longer matches. Values the spec does not
fix are protocol decisions; each one is listed under "decisions" in the
output with its key path so nobody mistakes it for a spec value.

Usage:
    python3 gen_limits.py                 # writes limits.json next to this file
    python3 gen_limits.py --check         # exit 1 if limits.json is out of date
    python3 gen_limits.py --spec PATH --prose PATH --out PATH
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SPEC = os.path.normpath(os.path.join(HERE, "..", "design", "spec.json"))
DEFAULT_PROSE = os.path.normpath(os.path.join(HERE, "..", "design", "MASTER_SPEC.md"))
DEFAULT_OUT = os.path.join(HERE, "limits.json")

# Wire joint order. Index = bit number in every joint mask and array index in
# every per-joint array on the wire. Never reorder.
JOINT_IDS = ["N1", "N2", "H1", "H2", "H3", "T1", "HL", "HR"]


class SpecError(Exception):
    pass


def _num(pattern, text, what):
    """Pull one number out of a spec sentence; fail loudly if it moved."""
    m = re.search(pattern, text)
    if not m:
        raise SpecError("cannot find %s in spec text %r (pattern %r)" % (what, text, pattern))
    return float(m.group(1))


def _int(x, what):
    r = int(round(x))
    if abs(r - x) > 1e-6:
        raise SpecError("%s = %r is not a whole number in its wire unit" % (what, x))
    return r


def build(spec, prose_path=None):
    prose_path = prose_path or DEFAULT_PROSE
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
    poses = {
        "hips": hip_poses,
        "neck_rest_cdeg": [jmap[i]["rest_cdeg"] for i in JOINT_IDS[:6]],
        "tuck_cdeg": [jmap["N1"]["min_cdeg"], jmap["N2"]["min_cdeg"], jmap["H1"]["max_cdeg"], 0, 0, 0],
        "knock_cdeg": [jmap["N1"]["max_cdeg"], 4500, 0, max(jmap["H2"]["min_cdeg"], -4000), 0, 0],
        "knock_lift_cdeg": 1500,
        "body_pitch_cdeg": {
            "sit": 0,
            "stand": _int(spec["stability"]["stand_pitch_deg"] * 100, "stand pitch"),
            "tall": _int(spec["stability"]["tall_pitch_deg"] * 100, "tall pitch"),
        },
    }
    decide("poses.knock_lift_cdeg", "Not in the spec. Between taps the elbow N2 lifts 15.00 degrees off the knock pose.")
    decide("poses.body_pitch_cdeg.sit", "Spec gives the chest-up pitch standing and tall (stability.stand_pitch_deg, tall_pitch_deg); "
           "seated is taken as 0. These are the commanded attitudes the tilt reflex compares against.")
    decide("poses.tuck_cdeg", "Spec section 8.1 says the head yaws 150 degrees and both neck links lean back; "
           "it gives no angles. Provisional: H1 at its soft maximum, N1 and N2 at their soft minimum. Confirm on the neck rig.")
    decide("poses.knock_cdeg", "Spec section 8.1: N1 leans to its limit, the elbow adds about 45 degrees and the head pitches "
           "about 40 degrees down. Encoded as N1 soft maximum, N2 = 45.00, H2 = -40.00. Estimate in the spec; confirm on the neck rig.")

    # ---------------------------------------------------------------- motion
    w = sl["wheels"]
    cliff = sl["cliff"]
    bat = sl["battery"]
    exp = sl["command_expiry"]
    hb_hz = _num(r"(\d+) Hz heartbeat", rc["link_to_brain"], "heartbeat rate")
    state_hz = None
    for b in spec["electronics"]["buses"]:
        if b["bus"] == "Brain to spine":
            state_hz = _num(r"(\d+) Hz state", b["rate"], "state rate")
    if state_hz is None:
        raise SpecError("no 'Brain to spine' bus in electronics.buses")
    exp_floor = cliff["expected_floor_distance_mm"]
    drop = cliff["drop_beyond_expected_mm"]
    trig = []
    for end in ("bow", "stern"):
        for pose in ("seated", "standing", "tall"):
            trig.append(_int((exp_floor[end][pose] + drop) * 10, "cliff trigger"))
    knock_max = None
    for t in spec["body_tools"]:
        if t["name"] == "knock":
            knock_max = int(_num(r"\.\.(\d+)", t["args"]["taps"], "knock taps"))
    motion = {
        "heartbeat_period_ms": _int(1000.0 / hb_hz, "heartbeat period"),
        "heartbeat_lost_ms": sl["brain_heartbeat"]["lost_ms"],
        "intent_ttl_max_ms": exp["spine_frame_ms"],
        "lease_max_ms": _int(exp["bodyd_lease_s"] * 1000, "lease"),
        "brain_lost_sit_ms": _int(_num(r"sit within (\d+(?:\.\d+)?) s", sl["brain_heartbeat"]["action"], "sit deadline") * 1000, "sit deadline"),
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
        "thermal_slow_pct": 50,
        "knock_taps_max": knock_max,
    }
    decide("motion.thermal_slow_pct", "Spec says 'slow' at the first temperature step without a figure. "
           "Decision: every joint speed cap and the wheel speed and yaw caps are multiplied by 50 percent.")
    brake_in_action = _num(r"Brake at (\d+(?:\.\d+)?) m/s2", cliff["action"], "cliff brake")
    if abs(brake_in_action - w["brake_m_s2"]) > 1e-9:
        issues.append("cliff.action brake %r differs from wheels.brake_m_s2 %r" % (brake_in_action, w["brake_m_s2"]))

    # ------------------------------------------------- link and reflex timing
    link = {
        "loop_period_ms": _int(1000.0 / rc["loop_hz"], "loop period"),
        "servo_bus_period_ms": _int(1000.0 / rc["servo_bus_hz"], "servo bus period"),
        "state_period_ms": _int(1000.0 / state_hz, "state period"),
        "sensors_period_ms": 100,
        "ack_deadline_ms": 20,
        "ack_timeout_ms": 50,
        "max_retries": 2,
        "brain_alive_low_ms": 20,
        "joint_move_max_ms": 10000,
        "lights_max_ms": 60000,
        "boot_max_ms": 2000,
        "hello_retry_ms": 250,
        "dup_window_ms": 500,
        "log_max_per_s": 10,
    }
    decide("link.boot_max_ms", "Not in the spec. The spine leaves BOOT within 2000 ms of reset.")
    decide("link.dup_window_ms", "Not in the spec. A repeated command counts as a retry only within 500 ms of the first copy "
           "(three attempts 50 ms apart take 100 ms).")
    decide("link.hello_retry_ms", "Not in the spec. The brain repeats HELLO every 250 ms until it is answered with HELLO_ACK.")
    decide("link.log_max_per_s", "Not in the spec. The spine sends at most 10 LOG frames per second.")
    decide("link.sensors_period_ms", "Spec fixes 100 Hz state only. Slow sensor telemetry (battery, temperatures, cliff) is sent at 10 Hz.")
    decide("link.ack_deadline_ms", "Not in the spec. The spine answers every command within 20 ms (four control ticks).")
    decide("link.ack_timeout_ms", "Not in the spec. The brain waits 50 ms for a response before retrying.")
    decide("link.max_retries", "Not in the spec. Two retries, three attempts in total, same sequence number.")
    decide("link.brain_alive_low_ms", "Spec names a hardware brain-alive line but no timing. Low for 20 ms counts as brain lost.")
    decide("link.joint_move_max_ms", "Not in the spec. Longest duration field accepted by JOINT_MOVE.")
    decide("link.lights_max_ms", "Not in the spec. Longest timed light pattern; 0 means until replaced.")
    reflex = {
        "thermal_hysteresis_C": 3,
        "battery_persist_ms": 1000,
        "battery_low_clear_pct": 20,
        "held_clear_ms": 1000,
        "tilt_clear_ms": 1000,
        "servo_silent_fault_ms": 50,
        "knock_tap_period_ms": 400,
        "sit_stand_ms": None,
        "motor_enable_off_after_sit_ms": 200,
        "hip_pose_rate_cdps": None,
        "hip_reflex_sit_dps": 45,
        "hip_pose_tolerance_cdeg": 300,
        "pickup_accel_mg": 500,
        "neck_soft_torque_permille": 150,
        "knock_surface_min_mm": 150,
    }
    reflex["sit_stand_ms"] = _int(_num(r"(\d+(?:\.\d+)?) s each way",
                                       _prose_sit_stand(prose_path), "sit to stand time") * 1000, "sit to stand time")
    issues.append("sit-to-stand time (reflex.sit_stand_ms) is given only in MASTER_SPEC.md section 8.1, not in spec.json; read from the prose")
    # Commanded posture changes move the hips at the rate that takes sit to stand in sit_stand_ms.
    reflex["hip_pose_rate_cdps"] = _int(round((hip_poses["stand_cdeg"] - hip_poses["sit_cdeg"]) * 1000.0 / reflex["sit_stand_ms"]),
                                        "hip pose rate")
    worst_sit_ms = (m_brake_ms(motion) + (hip_poses["tall_cdeg"] - hip_poses["sit_cdeg"]) * 10.0 / reflex["hip_reflex_sit_dps"])
    if worst_sit_ms > motion["brain_lost_sit_ms"]:
        raise SpecError("reflex sit from tall at full speed takes %.0f ms, over the %d ms deadline"
                        % (worst_sit_ms, motion["brain_lost_sit_ms"]))
    reflex["worst_case_reflex_sit_ms"] = _int(round(worst_sit_ms), "worst-case sit")
    if reflex["hip_reflex_sit_dps"] > jmap["HL"]["speed_cap_dps"]:
        raise SpecError("reflex sit rate exceeds the hip speed cap")
    for k, why in (
        ("thermal_hysteresis_C", "Not in the spec. A thermal step is left when the hottest servo is 3 C below the step's threshold."),
        ("battery_persist_ms", "Not in the spec. Battery thresholds must hold for 1000 ms before the spine acts."),
        ("battery_low_clear_pct", "Not in the spec. BATTERY_LOW clears at 20 percent or when pad power is present."),
        ("held_clear_ms", "Not in the spec. HELD clears after grips released and wheel load back for 1000 ms."),
        ("tilt_clear_ms", "Not in the spec. TILT clears after attitude within the limit for 1000 ms."),
        ("servo_silent_fault_ms", "Not in the spec. A servo silent for five bus cycles (50 ms) raises SERVO_BUS."),
        ("knock_tap_period_ms", "Not in the spec. One tap of the KNOCK sequence takes 400 ms."),
        ("motor_enable_off_after_sit_ms", "Spec: hips and hub motors are off when seated. Decision: MOTOR_ENABLE drops 200 ms after the sit completes."),
        ("hip_pose_rate_cdps", "Derived, not a free choice: (stand - sit) / sit_stand_ms. Commanded posture changes move the hips at this rate."),
        ("hip_reflex_sit_dps", "Not in the spec. Reflex sits and STOP retract the hips at 45 deg/s (half the hip speed cap) so that braking from "
                               "the top speed and sitting from the tall pose fit inside brain_lost_sit_ms; see reflex.worst_case_reflex_sit_ms."),
        ("hip_pose_tolerance_cdeg", "Not in the spec. The hips count as being at a named pose within 3.00 degrees of it."),
        ("pickup_accel_mg", "Spec says 'low acceleration' without a figure. Below 0.5 g measured for pickup_persist_ms counts as free fall or pick-up."),
        ("neck_soft_torque_permille", "Spec says 'neck soft' without a figure. While held, N1 and N2 are limited to 15 percent of stall torque."),
        ("knock_surface_min_mm", "Spec refuses a knock when the depth sensor shows no surface in reach, without a figure. "
                                 "KNOCK needs at least 150 mm of surface confirmed ahead."),
    ):
        decide("reflex." + k, why)

    def mode(speed):
        return {"speed_mm_s": speed, "accel_mm_s2": motion["wheel_accel_mm_s2"], "brake_mm_s2": motion["wheel_brake_mm_s2"],
                "yaw_rate_dps": motion["yaw_rate_dps"]}
    wheel_modes = {
        "forward": mode(motion["wheel_speed_fwd_mm_s"]),
        "forward_floor_confirmed": mode(motion["wheel_speed_fwd_confirmed_mm_s"]),
        "reverse": mode(motion["wheel_speed_rev_mm_s"]),
        "note": "Same numbers as 'motion', grouped per mode. accel is the cap on speeding up and on planned slowing; "
                "brake is the deceleration of every stop that is not the planned end of a move. At the SLOW thermal step "
                "speed and yaw_rate are multiplied by motion.thermal_slow_pct / 100.",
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
        "locomotion": "none in protocol 1.x",
        "note": "Wade is recognised in HELLO_ACK. Its ten leg joints belong to the gait controller in the pelvis and are not "
                "addressed by protocol 1.x: POSTURE stand/tall, WHEEL_* and DEV_HIP_MOVE answer ERR_UNSUPPORTED_BODY. "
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

    return {
        "about": "Limit table for the Risha safety controller, generated by gen_limits.py from design/spec.json. Do not edit by hand.",
        "source": {"file": "design/spec.json", "schema_version": spec.get("schema_version"), "date": spec.get("date")},
        "units": {
            "_cdeg": "0.01 degree",
            "_dps": "degree per second",
            "_permille": "thousandths of the servo stall torque",
            "_mA": "milliampere",
            "_mV": "millivolt",
            "_C": "degree Celsius",
            "_ms": "millisecond",
            "_s": "second",
            "_mm": "millimetre",
            "_dmm": "0.1 millimetre",
            "_um": "micrometre",
            "_mm_s": "millimetre per second",
            "_mm_s2": "millimetre per second squared",
            "_pct": "percent",
            "frame": "x forward, y to the robot's left, z up; positive yaw turns left",
        },
        "joint_order": list(JOINT_IDS),
        "body_types": {"none": 0, "glide": glide["body_type"], "wade": wade["body_type"], "unknown": 255},
        "joints": joints,
        "poses": poses,
        "motion": motion,
        "wheel_modes": wheel_modes,
        "cliff_trigger_order": ["bow_sit", "bow_stand", "bow_tall", "stern_sit", "stern_stand", "stern_tall"],
        "link": link,
        "reflex": reflex,
        "bodies": {"glide": glide, "wade": wade},
        "decisions": decisions,
        "spec_inconsistencies": issues,
    }


def m_brake_ms(motion):
    """Time to brake from the highest speed cap at the reflex deceleration, in ms."""
    return motion["wheel_speed_fwd_confirmed_mm_s"] * 1000.0 / motion["wheel_brake_mm_s2"]


def _prose_sit_stand(prose_path):
    """The sit-to-stand time is only in MASTER_SPEC.md section 8.1, not in spec.json."""
    with open(prose_path) as f:
        for line in f:
            if "Sit to stand" in line and "each way" in line:
                return line
    raise SpecError("cannot find the 'Sit to stand ... each way' sentence in %s" % prose_path)


def render(limits):
    return json.dumps(limits, indent=1, sort_keys=False) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--spec", default=DEFAULT_SPEC)
    ap.add_argument("--prose", default=DEFAULT_PROSE, help="MASTER_SPEC.md, read for the one value spec.json lacks")
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--check", action="store_true", help="do not write; exit 1 if the file on disk differs")
    a = ap.parse_args(argv)
    with open(a.spec) as f:
        spec = json.load(f)
    text = render(build(spec, a.prose))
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
    print("wrote %s: %d joints, %d motion fields, %d decisions, %d spec inconsistencies"
          % (a.out, len(lim["joints"]), len(lim["motion"]), len(lim["decisions"]), len(lim["spec_inconsistencies"])))
    for i in lim["spec_inconsistencies"]:
        print("  spec inconsistency: " + i)
    return 0


if __name__ == "__main__":
    sys.exit(main())
