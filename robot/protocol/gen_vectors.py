#!/usr/bin/env python3
"""Generate vectors.json, the golden test vectors for the Risha brain-to-spine link.

Every vector is produced by ref_codec.py from messages.json and limits.json, so
the file is reproducible:

    python3 gen_vectors.py            # writes vectors.json
    python3 gen_vectors.py --check    # exit 1 if vectors.json is out of date

Vector kinds (the "kind" key):

  frame   A valid frame. encode(message, fields) must give exactly "hex", and
          decode("hex") must give exactly (message, fields). "fields" includes
          the header sequence number as "seq". "raw_hex" is the frame before
          stuffing (id, seq, payload, CRC low byte first), given to help when
          debugging; "direction" is who sends it.

  range   A frame that is well formed on the wire but breaks a catalogue range
          or cross-field rule. decode("hex") gives (message, fields); the
          spine must answer ACK with result "expect_result" and detail
          "expect_detail" (the 1-based index of the first offending field).
          encode(message, fields) with strict checks must refuse it.

  error   One frame that must be rejected. decode("hex", direction) must fail
          with the frame-level error code in "error". The codes are the
          ERROR_CODES of ref_codec.py (PROTOCOL.md section 3.5).

  stream  A byte stream cut into "chunks" (hex). Feeding the chunks in order
          to a fresh FrameReader (with "direction" if given) must give, in
          order, exactly the items in "expect": {"message", "fields"} for a
          good frame or {"error": code} for a rejected one. "pending" is the
          number of bytes the reader still holds at the end.

  envelope  The neck and head envelope test of PROTOCOL.md section 8.12.
          "point_cdeg" (N1, N2, H1, H2, H3) must give "violation" (bits of
          bitfield envelope_violation, 0 = inside). Vectors with "command"
          also give the commanded positions ("current_cdeg"), the end targets
          of running motions ("ends_cdeg") and the JOINT_MOVE fields; check
          C14 must answer "expect_result" with "expect_detail".

  identity  Header bytes of a keel identity memory ("image_hex"; null when
          the memory does not answer) with the BODY_PRESENT pin ("present").
          HELLO_ACK must report exactly "expect" (PROTOCOL.md section 17.1).

  version   The version rule at HELLO (PROTOCOL.md 5.1 to 5.3). With "brain":
          the spine answers a HELLO of that [major, minor] (brain-alive line
          "alive") with HELLO_ACK result "expect_result". With
          "hello_ack_payload_hex": a protocol 2.1 brain given that HELLO_ACK
          payload reaches "expect_verdict" (ref_codec.brain_hello_ack_verdict).

  checksum  limits_crc32 and limits_ext_crc32 of limits.json for one body
          type (PROTOCOL.md 9.3 and 9.5).

  wheel_check  Checks C8, C9, C9a and the caps of a WHEEL_MOVE or
          WHEEL_VELOCITY ("command", "fields") in spine state "state"
          (inhibit bits, posture, slope_mode, floor_confirmed,
          allowance_mm): ACK "expect_result" with "expect_detail"; for an
          accepted command "caps" gives the speed and turn caps in force
          (PROTOCOL.md 7.3, 8.5, 8.6, 13.3, 13.4).

  cliff     One evaluation of the six cliff sensors (PROTOCOL.md 13.5):
          posture, readings "cliff_mm" and per-sensor "stale_ms" give the
          tripped sensors, the inhibit bits, the reason and whether the
          CLIFF_SENSOR fault is due.

  scenario  A behaviour script for the host build (PROTOCOL.md section 16.1).
          Run from the named "setup"; send "steps" at their times (ms after
          the setup ends); the frames the spine sends must contain the
          "expect" items in order, each inside its window, and every "counts"
          item exactly that many times. Checked here for form only: this
          package has no controller to run them on.
"""
import argparse
import json
import math
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ref_codec as rc  # noqa: E402

OUT = os.path.join(HERE, "vectors.json")
LIMITS = os.path.join(HERE, "limits.json")


SETUPS = {
    "host_start": "Host build started with --body glide and no jumper. at_ms 0 is the moment its TCP port accepts the "
                  "connection; the client sends one 0x00 byte at once and nothing else before step 0.",
    "seated": "Host build, --body glide, no jumper. BOOT over; the client sent 0x00 and HELLO (2.1), got HELLO_ACK OK, then "
              "sent SIM_INPUT with the values of vector sim_input_defaults and got ACK OK. Posture SIT, MOTOR_ENABLE low, no "
              "lease, no motion, neck at rest. at_ms 0 is when that ACK arrives.",
    "standing": "As 'seated', then LEASE 0xC0 2000 ms, POSTURE STAND ttl 250 with RENEW 0xC0 ttl 250 every 100 ms until "
                "MOTION_END (DONE, a = STAND), then HALT 0xFF (no motion, so it only revokes the leases), then waits %d ms "
                "(longer than wheel_start_settle_ms, so the wheels may start at once). at_ms 0 is the end of that wait. The idle "
                "rule sits the robot 20 s after the STAND ended; every scenario ends sooner.",
}
SCENARIO_RULES = [
    "The client sends HEARTBEAT every 50 ms from HELLO_ACK OK to the end; it is not listed in 'steps'.",
    "Steps are sent at at_ms; an 'every' step is sent at from_ms, from_ms + every_ms, ... up to and including until_ms.",
    "The client numbers seq as PROTOCOL.md section 6.1 says; matches never use seq.",
    "window_ms is inclusive and counts from at_ms 0, on the client's clock when the frame arrives.",
    "A 'match' value is an exact integer, {min, max} (inclusive), or {bits_set: n} (every bit of n is set). A key "
    "'name[i]' matches element i of an array field.",
    "An 'expect' item is met by the first frame of that message inside its window that matches, after the frame that met "
    "the item before it; with 'all': true every frame of that message inside the window must match (and there is at least one).",
    "A 'counts' item: exactly 'count' frames of that message inside the window match.",
    "Times assume localhost TCP. A scenario whose setup could not be reached is reported as not run, never as passed.",
]


def _hex(b):
    return bytes(b).hex()


def standing_wait_ms(limits):
    """Wait after the standing setup's HALT: the start settle after a hip move plus 50 ms."""
    return limits["rules"]["wheel_start_settle_ms"] + 50


def wheel_move_ms(distance_mm, v_mm_s, a_mm_s2):
    """Time of a straight move from rest to rest at cruise speed v with acceleration a (trapezoid, or triangle when short)."""
    d = abs(distance_mm)
    d_ramp = v_mm_s * v_mm_s / float(a_mm_s2)
    if d >= d_ramp:
        return 1000.0 * (2 * v_mm_s / float(a_mm_s2) + (d - d_ramp) / v_mm_s)
    return 1000.0 * 2 * (d / float(a_mm_s2)) ** 0.5


def line_ms(limits, a, b):
    """Time of a straight-line neck move between two five-joint points at the joint speed caps (slowest joint)."""
    caps = [limits["joints"][i]["speed_cap_dps"] for i in range(5)]
    return max(abs(b[i] - a[i]) / (caps[i] * 100.0) for i in range(5)) * 1000.0


def knock_ms(limits):
    """Host-build times of one KNOCK tap (PROTOCOL.md 8.7): approach, final approach, press, lift, return."""
    s = limits["safety"]
    rest = limits["poses"]["neck_rest_cdeg"][:5]
    pose = s["pose_knock_cdeg"]
    appr = [pose[0] - s["knock_approach_cdeg"]] + list(pose[1:])
    n1_max = limits["safety"]["env_n1_max_cdeg"]
    pressed = min(pose[0] + s["knock_press_cdeg"], n1_max)
    t = {"approach": line_ms(limits, rest, appr),
         "final": s["knock_approach_cdeg"] / (s["knock_approach_dps"] * 100.0) * 1000.0,
         "press": (pressed - pose[0]) / (s["knock_approach_dps"] * 100.0) * 1000.0,
         "lift": (pressed - appr[0]) / (limits["joints"][0]["speed_cap_dps"] * 100.0) * 1000.0,
         "back": line_ms(limits, appr, rest)}
    t["total"] = sum(t.values())
    return t


def h2_max_cdeg(safety, h1, h3):
    """Highest H2 inside the envelope for H1 and H3 (the integer test of PROTOCOL.md 8.12)."""
    return (1000 * safety["env_h2_max_base_cdeg"] - safety["env_h2_per_abs_h1_permille"] * abs(h1)
            - safety["env_h2_per_abs_h3_permille"] * abs(h3)) // 1000


def build(limits):
    vectors = []
    names = set()
    E = rc.ENUMS
    B = rc.BITFIELDS
    glide = limits["body_types"]["glide"]
    wade = limits["body_types"]["wade"]

    def add(v):
        assert v["name"] not in names, v["name"]
        names.add(v["name"])
        vectors.append(v)

    def frame(name, message, fields, note=None):
        wire = rc.encode(message, fields)
        got = rc.decode(wire)
        full = dict(fields)
        full.setdefault("seq", 0)
        assert got == (message, full), (name, got, full)
        stuffed = wire[:-1]
        raw = rc.cobs_decode(stuffed)
        v = {"name": name, "kind": "frame", "message": message,
             "direction": rc.MESSAGES_BY_NAME[message]["direction"],
             "fields": full, "raw_hex": _hex(raw), "hex": _hex(wire)}
        if note:
            v["note"] = note
        add(v)
        return wire

    def boundary(message, which, seq):
        """All fields at the low or high end of their catalogue range."""
        msg = rc.MESSAGES_BY_NAME[message]
        fields = {"seq": seq}
        for f in msg["fields"]:
            if f["type"] == "text":
                fields[f["name"]] = "" if which == 0 else "".join(chr(0x20 + (i % 95)) for i in range(f["max_len"]))
            else:
                val = f["range"][which]
                fields[f["name"]] = [val] * f["count"] if "count" in f else val
        if message == "JOINT_MOVE" and which == 0:
            # mask 0x01 names N1 only; targets of joints outside the mask must be 0
            fields["target_cdeg"] = [fields["target_cdeg"][0], 0, 0, 0, 0, 0]
        return fields

    # ------------------------------------------------ 1. typical frames, every message
    crc_glide = rc.limits_crc32(limits, glide)
    crc_none = rc.limits_crc32(limits, limits["body_types"]["none"])
    ext_glide = rc.limits_ext_crc32(limits, glide)
    ext_none = rc.limits_ext_crc32(limits, limits["body_types"]["none"])
    m = limits["motion"]
    ru = limits["rules"]
    v_fwd, v_conf, v_rev, yaw_cap = m["wheel_speed_fwd_mm_s"], m["wheel_speed_fwd_confirmed_mm_s"], m["wheel_speed_rev_mm_s"], \
        m["yaw_rate_dps"]
    n_cliff = ru["cliff_sensor_count"]
    jm = limits["joints"]
    sit_hip = limits["poses"]["hips"]["sit_cdeg"]
    rest = limits["poses"]["neck_rest_cdeg"]

    frame("hello_v2_1", "HELLO", {"seq": 1, "proto_major": rc.PROTO_MAJOR, "proto_minor": rc.PROTO_MINOR},
          "The worked example in PROTOCOL.md section 3.6.")
    frame("hello_v2_0_old_brain", "HELLO", {"seq": 1, "proto_major": 2, "proto_minor": 0},
          "A protocol 2.0 brain. A 2.1 spine answers HELLO_ACK with result ERR_VERSION (minor below proto_minor_min) and the "
          "link stays down; the 2.0 brain cannot read that 31-byte answer and keeps repeating HELLO (PROTOCOL.md 5.3).")
    frame("hello_v1_0_old_brain", "HELLO", {"seq": 1, "proto_major": 1, "proto_minor": 0},
          "A protocol 1.0 brain. A 2.x spine answers HELLO_ACK with result ERR_VERSION and the link stays down.")
    frame("heartbeat", "HEARTBEAT", {"seq": 2})
    frame("get_status", "GET_STATUS", {"seq": 3})
    frame("get_joint_limits_h1", "GET_JOINT_LIMITS", {"seq": 4, "joint": 2})
    frame("get_motion_limits", "GET_MOTION_LIMITS", {"seq": 5})
    frame("get_safety_limits", "GET_SAFETY_LIMITS", {"seq": 5})
    frame("get_limits_ext_page_0", "GET_LIMITS_EXT", {"seq": 5, "page": 0})
    frame("lease_head_2s", "LEASE", {"seq": 6, "mask": 0x1C, "lease_ms": limits["motion"]["lease_max_ms"]},
          "Lease on H1, H2, H3 for the longest time allowed.")
    frame("lease_hips_wheels", "LEASE", {"seq": 7, "mask": 0xC0, "lease_ms": 2000})
    frame("renew_wheels", "RENEW", {"seq": 8, "mask": 0x80, "ttl_ms": 250})
    frame("joint_move_look_left", "JOINT_MOVE",
          {"seq": 9, "mask": 0x1C, "flags": 0, "duration_ms": 400, "ttl_ms": 250,
           "target_cdeg": [0, 0, 4500, -1000, 0, 0]},
          "Head yaw +45.00 deg, pitch -10.00 deg, roll 0 over 400 ms.")
    frame("joint_move_world_hold", "JOINT_MOVE",
          {"seq": 10, "mask": 0x1C, "flags": 1, "duration_ms": 0, "ttl_ms": 200, "target_cdeg": [0, 0, 0, 0, 0, 0]},
          "Steady gaze: WORLD_HOLD with all three head joints in the mask.")
    frame("joint_move_tail_only", "JOINT_MOVE",
          {"seq": 11, "mask": 0x20, "flags": 0, "duration_ms": 150, "ttl_ms": 250, "target_cdeg": [0, 0, 0, 0, 0, -2500]})
    frame("joint_move_neck_rest", "JOINT_MOVE",
          {"seq": 12, "mask": 0x3F, "flags": 0, "duration_ms": 1000, "ttl_ms": 250, "target_cdeg": list(rest)},
          "All six core joints to the rest pose from limits.json poses.neck_rest_cdeg.")
    for i, pose in enumerate(("SIT", "STAND", "TALL", "TUCK", "PREEN_LEFT", "PREEN_RIGHT")):
        frame("posture_" + pose.lower(), "POSTURE", {"seq": 13 + i, "pose": E["pose"][pose], "flags": 0, "ttl_ms": 250})
    frame("posture_stand_leave_dock", "POSTURE", {"seq": 17, "pose": E["pose"]["STAND"], "flags": 2, "ttl_ms": 250},
          "flags = LEAVE_DOCK.")
    frame("wheel_move_forward_300", "WHEEL_MOVE",
          {"seq": 18, "distance_mm": 300, "turn_cdeg": 0, "speed_mm_s": v_fwd, "yaw_rate_dps": yaw_cap, "flags": 0, "ttl_ms": 250},
          "Speed and turn rate at the level caps (limits.json motion).")
    frame("wheel_move_turn_right_90", "WHEEL_MOVE",
          {"seq": 19, "distance_mm": 0, "turn_cdeg": -9000, "speed_mm_s": 100, "yaw_rate_dps": yaw_cap, "flags": 0, "ttl_ms": 200},
          "Turn on the spot: 90 deg right at the turn-on-the-spot cap. It clears the retrace allowance.")
    frame("wheel_move_retrace_back_100", "WHEEL_MOVE",
          {"seq": 19, "distance_mm": -100, "turn_cdeg": 0, "speed_mm_s": v_rev, "yaw_rate_dps": yaw_cap, "flags": 0, "ttl_ms": 200},
          "Reverse is retrace only: straight back 100 mm at the reverse cap, accepted only within the retrace allowance "
          "(PROTOCOL.md 13.4). The yaw_rate_dps field is not used by a straight reverse.")
    frame("wheel_velocity_forward_turning", "WHEEL_VELOCITY",
          {"seq": 20, "v_mm_s": v_fwd, "yaw_rate_cdps": -ru["arc_yaw_dps"] * 100, "flags": 1, "ttl_ms": 100},
          "An arc at the arc caps (forward cap, arc yaw cap); flags = DOCK_APPROACH.")
    frame("wheel_velocity_retrace", "WHEEL_VELOCITY",
          {"seq": 20, "v_mm_s": -v_rev, "yaw_rate_cdps": 0, "flags": 0, "ttl_ms": 100},
          "Straight reverse at the reverse cap: a retrace; the spine stops it at the end of the allowance (reason RETRACE_LIMIT).")
    frame("wheel_velocity_zero", "WHEEL_VELOCITY", {"seq": 21, "v_mm_s": 0, "yaw_rate_cdps": 0, "flags": 0, "ttl_ms": 100})
    frame("knock_3", "KNOCK", {"seq": 22, "taps": 3, "ttl_ms": 250})
    frame("halt_wheels", "HALT", {"seq": 23, "mask": 0x80})
    frame("stop", "STOP", {"seq": 24})
    frame("lights_teal_ripple", "LIGHTS",
          {"seq": 25, "pattern": E["light_pattern"]["RIPPLE"], "colour": E["light_colour"]["TEAL"],
           "brightness_pct": 60, "param": 0, "duration_ms": 2000})
    frame("lights_off", "LIGHTS",
          {"seq": 26, "pattern": 0, "colour": 0, "brightness_pct": 0, "param": 0, "duration_ms": 0},
          "All-zero payload: exercises runs of stuffed zeros.")
    frame("fault_clear_stop_button", "FAULT_CLEAR", {"seq": 27, "faults": 0x0001})
    frame("dev_hip_move", "DEV_HIP_MOVE", {"seq": 28, "left_cdeg": 1350, "right_cdeg": 1350, "duration_ms": 800, "ttl_ms": 250})

    frame("sim_input_defaults", "SIM_INPUT",
          {"seq": 29, "inputs": 0, "cliff_mm": [0] * n_cliff, "depth_floor_mm": rc.CONSTANTS["sim_default_depth_floor_mm"],
           "battery_mV": rc.CONSTANTS["sim_default_battery_mV"], "battery_pct": rc.CONSTANTS["sim_default_battery_pct"],
           "servo_temp_C": rc.CONSTANTS["sim_default_servo_temp_C"], "pitch_err_cdeg": 0, "roll_err_cdeg": 0,
           "stalled": 0, "cliff_stale": 0},
          "The values the host build starts with.")
    frame("sim_input_bow_left_cliff", "SIM_INPUT",
          {"seq": 30, "inputs": 0, "cliff_mm": [131] + [0] * (n_cliff - 1), "depth_floor_mm": 1000, "battery_mV": 11800,
           "battery_pct": 76, "servo_temp_C": 30, "pitch_err_cdeg": 0, "roll_err_cdeg": 0, "stalled": 0, "cliff_stale": 0},
          "Bow-left cliff sensor reads 131 mm: past the trigger distance in every pose.")
    frame("ack_ok", "ACK", {"seq": 6, "cmd_id": 0x10, "result": E["result"]["OK"], "detail": 0})
    frame("ack_clamped_wheel_speed", "ACK", {"seq": 18, "cmd_id": 0x14, "result": E["result"]["OK_CLAMPED"], "detail": 1},
          "detail bit 0 = SPEED clamped.")
    frame("ack_err_range_field_2", "ACK", {"seq": 6, "cmd_id": 0x10, "result": E["result"]["ERR_RANGE"], "detail": 2})
    frame("ack_err_no_lease_wheels", "ACK", {"seq": 18, "cmd_id": 0x14, "result": E["result"]["ERR_NO_LEASE"], "detail": 0x80})
    frame("ack_err_unknown_id", "ACK", {"seq": 200, "cmd_id": 0x7F, "result": E["result"]["ERR_UNKNOWN_ID"], "detail": 0})
    frame("hello_ack_glide", "HELLO_ACK",
          {"seq": 1, "result": 0, "proto_major": rc.PROTO_MAJOR, "proto_minor": rc.PROTO_MINOR,
           "fw_major": 0, "fw_minor": 1, "fw_patch": 0, "build_flags": 0,
           "body_type": glide, "identity_status": E["identity_status"]["OK"], "body_hw_rev": 1,
           "body_serial": [0x00, 0x04, 0xA3, 0x12, 0x34, 0x56, 0x78, 0x9A],
           "limits_crc32": crc_glide, "uptime_ms": 2345, "reset_reason": 0, "limits_ext_crc32": ext_glide},
          "limits_crc32 and limits_ext_crc32 are the real checksums of limits.json for the Glide body (PROTOCOL.md 9.3, 9.5).")
    frame("hello_ack_unknown_body_host_build", "HELLO_ACK",
          {"seq": 1, "result": 0, "proto_major": rc.PROTO_MAJOR, "proto_minor": rc.PROTO_MINOR,
           "fw_major": 0, "fw_minor": 1, "fw_patch": 0, "build_flags": 0x05,
           "body_type": 255, "identity_status": E["identity_status"]["BAD_CHECKSUM"], "body_hw_rev": 0,
           "body_serial": [0] * 8, "limits_crc32": crc_none, "uptime_ms": 100, "reset_reason": E["reset_reason"]["HOST_BUILD"],
           "limits_ext_crc32": ext_none},
          "Identity chip with a bad checksum: body_type 255, MOTOR_ENABLE stays low. limits_crc32 is the checksum with the hip joints absent.")
    frame("hello_ack_err_version", "HELLO_ACK",
          {"seq": 9, "result": E["result"]["ERR_VERSION"], "proto_major": rc.PROTO_MAJOR, "proto_minor": rc.PROTO_MINOR,
           "fw_major": 0, "fw_minor": 1, "fw_patch": 0, "build_flags": 0,
           "body_type": wade, "identity_status": 0, "body_hw_rev": 1, "body_serial": [1, 2, 3, 4, 5, 6, 7, 8],
           "limits_crc32": crc_none, "uptime_ms": 4000000000, "reset_reason": 1, "limits_ext_crc32": ext_none})
    status_seated = {
        "seq": 3, "state": E["state"]["READY"], "posture": E["posture"]["SIT"], "inhibit": 0, "faults": 0,
        "fault_joints": 0, "body_type": glide, "identity_status": 0, "battery_mV": 11800, "battery_pct": 76,
        "io": (1 << 10) | (1 << 12) | (1 << 13) | (1 << 14), "thermal_step": 0, "max_servo_temp_C": 38,
        "last_fault": 255, "last_reflex": 0, "uptime_s": 3600, "rx_errors": 0,
        "lease_ms_left": [0] * 8, "intent_ms_left": [0] * 8}
    frame("status_ready_seated", "STATUS", status_seated)
    st2 = dict(status_seated)
    st2.update({"seq": 30, "state": E["state"]["ESTOP"], "inhibit": 1 << 14, "faults": 1, "io": (1 << 6) | (1 << 10) | (1 << 14),
                "last_fault": 0, "last_reflex": E["reason"]["ESTOP"]})
    frame("status_estop", "STATUS", st2)
    for j in range(len(jm)):
        frame("joint_limits_%s_glide" % jm[j]["id"].lower(), "JOINT_LIMITS",
              dict(rc.joint_limits_fields(limits, j, glide), seq=40 + j),
              "Exactly the values of limits.json joints[%d]; the spine's read-back must match byte for byte apart from seq." % j)
    frame("joint_limits_hl_no_body", "JOINT_LIMITS", dict(rc.joint_limits_fields(limits, 6, 0), seq=48),
          "No undercarriage: the hip joint is absent and every field is 0.")
    frame("motion_limits", "MOTION_LIMITS", dict(rc.motion_limits_fields(limits), seq=5),
          "Exactly the values of limits.json motion; the spine's read-back must match byte for byte apart from seq.")
    frame("state_seated_idle", "STATE",
          {"seq": 0, "t_ms": 123450, "state": E["state"]["READY"], "posture": E["posture"]["SIT"], "inhibit": 0, "faults": 0,
           "active_mask": 0, "lease_mask": 0, "joint_pos_cdeg": list(rest) + [sit_hip, sit_hip],
           "wheel_v_mm_s": 0, "wheel_yaw_cdps": 0, "odom_x_mm": 0, "odom_y_mm": 0, "odom_heading_cdeg": 0,
           "pitch_cdeg": 0, "roll_cdeg": 0, "hb_age_ms": 12})
    frame("state_moving_forward", "STATE",
          {"seq": 1, "t_ms": 123460, "state": E["state"]["MOVING"], "posture": E["posture"]["STAND"], "inhibit": 0, "faults": 0,
           "active_mask": 0x80, "lease_mask": 0xC0,
           "joint_pos_cdeg": list(rest) + [limits["poses"]["hips"]["stand_cdeg"]] * 2,
           "wheel_v_mm_s": v_fwd - 2, "wheel_yaw_cdps": -15, "odom_x_mm": 1234, "odom_y_mm": -56, "odom_heading_cdeg": -320,
           "pitch_cdeg": limits["poses"]["body_pitch_cdeg"]["stand"], "roll_cdeg": 12, "hb_age_ms": 37})
    frame("state_no_undercarriage", "STATE",
          {"seq": 2, "t_ms": 5000, "state": E["state"]["READY"], "posture": E["posture"]["SIT"], "inhibit": 2, "faults": 0,
           "active_mask": 0, "lease_mask": 0, "joint_pos_cdeg": list(rest) + [32767, 32767],
           "wheel_v_mm_s": 0, "wheel_yaw_cdps": 0, "odom_x_mm": 0, "odom_y_mm": 0, "odom_heading_cdeg": 0,
           "pitch_cdeg": 0, "roll_cdeg": 0, "hb_age_ms": 0},
          "Hip positions 32767 = not available; inhibit bit 1 = BODY_UNKNOWN.")
    frame("sensors_typical", "SENSORS",
          {"seq": 0, "t_ms": 123500, "battery_mV": 11800, "battery_mA": 850, "battery_pct": 76, "pack_temp_C": 27,
           "servo_temp_C": [36, 35, 33, 33, 32, 31, 34, 34], "servo_load_pct": [22, 10, 3, -8, 0, 0, 41, 39],
           "cliff_mm": [24, 25, 24, 23, 12, 13], "depth_floor_mm": 420, "io": (1 << 9) | (1 << 10) | (1 << 11) | (1 << 12) | (1 << 13) | (1 << 14),
           "thermal_step": 0})
    frame("event_motion_end_done", "EVENT",
          {"seq": 0, "t_ms": 125000, "event": E["event"]["MOTION_END"], "reason": E["reason"]["DONE"], "mask": 0x80,
           "cmd_id": 0x14, "cmd_seq": 18, "a": 300, "b": 0},
          "WHEEL_MOVE seq 18 finished: 300 mm covered, heading change 0.")
    frame("event_reflex_cliff", "EVENT",
          {"seq": 1, "t_ms": 126000, "event": E["event"]["REFLEX"], "reason": E["reason"]["CLIFF"], "mask": 0xC0,
           "cmd_id": 0, "cmd_seq": 0, "a": 0x01, "b": 131},
          "Bow-left cliff sensor read 131 mm.")
    frame("event_link_lost", "EVENT",
          {"seq": 2, "t_ms": 130000, "event": E["event"]["LINK_LOST"], "reason": E["reason"]["LINK_LOST"], "mask": 0xFF,
           "cmd_id": 0, "cmd_seq": 0, "a": 100, "b": 0})
    frame("event_state_change", "EVENT",
          {"seq": 3, "t_ms": 130005, "event": E["event"]["STATE_CHANGE"], "reason": E["reason"]["NONE"], "mask": 0,
           "cmd_id": 0, "cmd_seq": 0, "a": E["state"]["READY"], "b": E["state"]["MOVING"]})
    frame("event_negative_args", "EVENT",
          {"seq": 4, "t_ms": 130100, "event": E["event"]["MOTION_END"], "reason": E["reason"]["BUMPER"], "mask": 0x80,
           "cmd_id": 0x14, "cmd_seq": 19, "a": -42, "b": -9000},
          "Negative i16 arguments.")
    frame("log_info", "LOG", {"seq": 0, "level": E["log_level"]["INFO"], "text": "spine 0.1.0 host build"})
    frame("log_empty_text", "LOG", {"seq": 1, "level": 0, "text": ""}, "Shortest LOG: level only.")

    # ------------------------------------------------ 1b. revision B frames (protocol 2.0)
    frame("safety_limits", "SAFETY_LIMITS", dict(rc.safety_limits_fields(limits), seq=5),
          "Exactly the values of limits.json safety; the spine's read-back must match byte for byte apart from seq.")
    frame("ack_err_out_of_envelope_n2", "ACK",
          {"seq": 9, "cmd_id": 0x12, "result": E["result"]["ERR_OUT_OF_ENVELOPE"], "detail": 1 << B["envelope_violation"]["N2_RANGE"]},
          "JOINT_MOVE refused: the N2 target is outside the envelope (detail bit N2_RANGE).")
    frame("ack_err_out_of_envelope_current_outside", "ACK",
          {"seq": 9, "cmd_id": 0x12, "result": E["result"]["ERR_OUT_OF_ENVELOPE"],
           "detail": 1 << B["envelope_violation"]["CURRENT_OUTSIDE"]},
          "JOINT_MOVE refused after a TUCK or PREEN posture: the neck is outside the envelope; only POSTURE SIT, STOP or a lost link "
          "bring it back.")
    frame("ack_err_inhibit_slope", "ACK",
          {"seq": 14, "cmd_id": 0x13, "result": E["result"]["ERR_INHIBIT"], "detail": 1 << B["inhibit"]["SLOPE"]},
          "POSTURE STAND refused while the slope rule holds (inhibit bit SLOPE).")
    frame("ack_err_busy_emergency_brake", "ACK",
          {"seq": 9, "cmd_id": 0x12, "result": E["result"]["ERR_BUSY"], "detail": 1 << B["resource_mask"]["WHEELS"]},
          "JOINT_MOVE on the neck refused while the wheels make an emergency stop (check C13): detail = WHEELS.")
    frame("ack_err_state_in_boot", "ACK",
          {"seq": 1, "cmd_id": 0x01, "result": E["result"]["ERR_STATE"], "detail": 0},
          "HELLO during BOOT (section 19, I-8): the brain repeats HELLO every hello_retry_ms.")
    frame("hello_ack_err_version_old_brain", "HELLO_ACK",
          {"seq": 1, "result": E["result"]["ERR_VERSION"], "proto_major": rc.PROTO_MAJOR, "proto_minor": rc.PROTO_MINOR,
           "fw_major": 0, "fw_minor": 2, "fw_patch": 0, "build_flags": 0,
           "body_type": glide, "identity_status": 0, "body_hw_rev": 1, "body_serial": [0x00, 0x04, 0xA3, 0x12, 0x34, 0x56, 0x78, 0x9A],
           "limits_crc32": crc_glide, "uptime_ms": 2345, "reset_reason": 0, "limits_ext_crc32": ext_glide},
          "Answer to hello_v1_0_old_brain and to hello_v2_0_old_brain: the major versions differ, or the minor is below "
          "proto_minor_min; the link stays down.")
    state_slope = {"seq": 3, "t_ms": 200000, "state": E["state"]["MOVING"], "posture": E["posture"]["TRANSITION"],
                   "inhibit": 1 << B["inhibit"]["SLOPE"], "faults": 0, "active_mask": 0xC0, "lease_mask": 0,
                   "joint_pos_cdeg": list(rest) + [500, 500], "wheel_v_mm_s": 0, "wheel_yaw_cdps": 0, "odom_x_mm": 10,
                   "odom_y_mm": 0, "odom_heading_cdeg": 0, "pitch_cdeg": 1500, "roll_cdeg": 0, "hb_age_ms": 20}
    frame("state_slope_sitting", "STATE", state_slope, "Slope rule fired: inhibit bit SLOPE (15), reflex sit running.")
    st3 = dict(status_seated)
    st3.update({"seq": 31, "state": E["state"]["BOOT"], "inhibit": 1 << B["inhibit"]["BOOTING"], "body_type": 0,
                "identity_status": E["identity_status"]["NOT_PRESENT"], "battery_pct": 255})
    frame("status_boot", "STATUS", st3, "STATUS in BOOT: inhibit bit BOOTING is bit 16 since protocol 2.0 (inhibit is u32).")
    frame("posture_preen_left_seq", "POSTURE", {"seq": 40, "pose": E["pose"]["PREEN_LEFT"], "flags": 0, "ttl_ms": 250},
          "PREEN_LEFT = 6: pose values equal the posture they lead to.")

    def ev(name, note, **f):
        base = {"seq": 0, "t_ms": 0, "event": 0, "reason": 0, "mask": 0, "cmd_id": 0, "cmd_seq": 0, "a": 0, "b": 0}
        base.update(f)
        frame(name, "EVENT", base, note)

    ev("event_reflex_cliff_seated", "I-5: a cliff while seated still sends one REFLEX; mask 0 because nothing was stopped.",
       seq=5, t_ms=140000, event=E["event"]["REFLEX"], reason=E["reason"]["CLIFF"], mask=0, a=0x01, b=131)
    ev("event_reflex_cliff_both_rows", "I-5: bow-left and stern-left in the same tick: one REFLEX, a = both sensor bits (0x05).",
       seq=6, t_ms=140500, event=E["event"]["REFLEX"], reason=E["reason"]["CLIFF"], mask=0xC0, a=0x05, b=131)
    ev("event_motion_end_posture_abandoned", "I-6: STAND abandoned on intent expiry; a = TRANSITION (4) because the reflex sit runs.",
       seq=7, t_ms=141000, event=E["event"]["MOTION_END"], reason=E["reason"]["INTENT_EXPIRED"], mask=0xC0, cmd_id=0x13, cmd_seq=14,
       a=E["posture"]["TRANSITION"])
    ev("event_fault_servo_bus_whole", "I-7: more than one joint silent: b = -1. Seated with nothing moving: mask 0 (nothing was stopped).",
       seq=8, t_ms=142000, event=E["event"]["FAULT_RAISED"], reason=E["reason"]["FAULT"], mask=0, a=B["faults"]["SERVO_BUS"], b=-1)
    ev("event_thermal_step_tie", "I-7: every servo at 56 C: the hottest joint is the lowest index, N1 (mask bit 0).",
       seq=9, t_ms=143000, event=E["event"]["THERMAL_STEP"], reason=E["reason"]["THERMAL"], mask=0x01, a=E["thermal_step"]["SLOW"], b=56)
    ev("event_state_change_after_halt", "I-1: MOVING to READY caused by HALT: reason NONE.",
       seq=10, t_ms=144000, event=E["event"]["STATE_CHANGE"], reason=E["reason"]["NONE"], a=E["state"]["MOVING"], b=E["state"]["READY"])
    ev("event_state_change_fault_priority", "I-1: R19 and R18 in one tick: READY to FAULT with reason FAULT (R19 comes first).",
       seq=11, t_ms=145000, event=E["event"]["STATE_CHANGE"], reason=E["reason"]["FAULT"], a=E["state"]["READY"], b=E["state"]["FAULT"])
    ev("event_reflex_slope", "Slope rule: pitch error 8.00 deg for 500 ms; a = pitch error, b = roll error (cdeg).",
       seq=12, t_ms=146000, event=E["event"]["REFLEX"], reason=E["reason"]["SLOPE"], mask=0xC0, a=800, b=0)
    ev("event_motion_end_out_of_envelope", "Per-tick envelope guard stopped a head move whose path would leave the envelope.",
       seq=13, t_ms=147000, event=E["event"]["MOTION_END"], reason=E["reason"]["OUT_OF_ENVELOPE"], mask=0x08, cmd_id=0x12, cmd_seq=9)

    # ------------------------------------------------ 1c. revision C frames (protocol 2.1)
    for page in range(limits["limits_ext"]["pages"]):
        frame("limits_ext_page_%d" % page, "LIMITS_EXT", dict(rc.limits_ext_page_fields(limits, page), seq=5),
              "Exactly the figures of limits.json limits_ext.fields %d to %d, read from their paths; unused values are 0."
              % (page * limits["limits_ext"]["page_values"],
                 min(limits["limits_ext"]["count"], (page + 1) * limits["limits_ext"]["page_values"]) - 1))
    frame("ack_err_posture_wheels_tall", "ACK",
          {"seq": 18, "cmd_id": 0x14, "result": E["result"]["ERR_POSTURE"], "detail": E["posture"]["TALL"]},
          "WHEEL_MOVE refused in TALL: wheels move only standing (check C9); detail = the posture.")
    frame("ack_err_reverse_not_retrace", "ACK",
          {"seq": 19, "cmd_id": 0x14, "result": E["result"]["ERR_REVERSE_NOT_RETRACE"], "detail": 80},
          "A reverse with a turn, or longer than the allowance (check C9a): detail = the retrace allowance left, here 80 mm.")
    frame("ack_clamped_arc_yaw", "ACK",
          {"seq": 20, "cmd_id": 0x15, "result": E["result"]["OK_CLAMPED"], "detail": 1 << B["clamp_detail_wheels"]["YAW_RATE"]},
          "WHEEL_VELOCITY arc whose turn rate is above the arc cap: clamped (YAW_RATE).")
    frame("sim_input_side_left_cliff", "SIM_INPUT",
          {"seq": 31, "inputs": 0, "cliff_mm": [0, 0, 0, 0, 131, 0], "depth_floor_mm": 1000, "battery_mV": 11800,
           "battery_pct": 76, "servo_temp_C": 30, "pitch_err_cdeg": 0, "roll_err_cdeg": 0, "stalled": 0, "cliff_stale": 0},
          "Side-left cliff sensor reads 131 mm: past its trigger in every pose.")
    frame("sim_input_stalled_h2_stale_stern_right", "SIM_INPUT",
          {"seq": 32, "inputs": 0, "cliff_mm": [0] * n_cliff, "depth_floor_mm": 1000, "battery_mV": 11800, "battery_pct": 76,
           "servo_temp_C": 30, "pitch_err_cdeg": 0, "roll_err_cdeg": 0, "stalled": 1 << B["joint_bits"]["H2"],
           "cliff_stale": 1 << B["cliff_sensors"]["STERN_RIGHT"]},
          "H2's simulated servo reports a stall; the stern-right cliff sensor stops refreshing.")
    ev("event_reflex_cliff_side", "A side-row trip: reason CLIFF_SIDE, a = the side sensor bits, b = the largest reading.",
       seq=14, t_ms=150000, event=E["event"]["REFLEX"], reason=E["reason"]["CLIFF_SIDE"], mask=0xC0,
       a=1 << B["cliff_sensors"]["SIDE_LEFT"], b=131)
    ev("event_reflex_slope_mode", "Slope mode started (first reading of 2 deg or more): a = pitch error, b = roll error; "
       "mask HIPS and WHEELS because the robot was lowered from TALL to STAND.",
       seq=15, t_ms=151000, event=E["event"]["REFLEX"], reason=E["reason"]["SLOPE_MODE"], mask=0xC0, a=250, b=0)
    ev("event_motion_end_retrace_limit", "A reversing WHEEL_VELOCITY run stopped at the end of the retrace allowance: "
       "a = signed distance (mm), b = heading change (cdeg).",
       seq=16, t_ms=152000, event=E["event"]["MOTION_END"], reason=E["reason"]["RETRACE_LIMIT"], mask=0x80, cmd_id=0x15,
       cmd_seq=20, a=-ru["retrace_allowance_max_mm"], b=0)
    st_sm = dict(state_slope)
    st_sm.update({"seq": 4, "state": E["state"]["READY"], "posture": E["posture"]["STAND"],
                  "inhibit": 1 << B["inhibit"]["SLOPE_MODE"], "active_mask": 0, "lease_mask": 0xC0,
                  "joint_pos_cdeg": list(rest) + [limits["poses"]["hips"]["stand_cdeg"]] * 2, "pitch_cdeg": 950})
    frame("state_slope_mode", "STATE", st_sm, "Slope mode on (inhibit bit SLOPE_MODE, 17): a status flag that blocks "
          "nothing through ERR_INHIBIT; the caps are lower and TALL is refused (ERR_POSTURE).")
    sim_status = {"seq": 0, "t_ms": 160000,
                  "torque_cap_permille": [j["torque_cap_permille"] for j in jm],
                  "current_cap_mA": [j["current_cap_mA"] for j in jm],
                  "light_pattern": E["light_pattern"]["RIPPLE"], "light_colour": E["light_colour"]["TEAL"],
                  "light_brightness_pct": 60, "light_param": 0, "light_ms_left": 1500,
                  "stop_kind": E["stop_kind"]["NONE"], "brake_mm_s2": 0, "flags": 0, "retrace_allowance_mm": 120}
    frame("sim_status_idle", "SIM_STATUS", sim_status, "Host build: the caps of limits.json joints, a light pattern running.")
    ss2 = dict(sim_status)
    tq = list(sim_status["torque_cap_permille"])
    tq[0] = limits["safety"]["knock_n1_torque_permille"]
    ss2.update({"seq": 1, "t_ms": 160500, "torque_cap_permille": tq, "retrace_allowance_mm": 0})
    frame("sim_status_knock_final_approach", "SIM_STATUS", ss2,
          "During the knock's final approach N1's torque cap is knock_n1_torque_permille.")
    ss3 = dict(sim_status)
    ss3.update({"seq": 2, "t_ms": 161000, "stop_kind": E["stop_kind"]["EMERGENCY"], "brake_mm_s2": ru["slope_mode_brake_mm_s2"],
                "flags": (1 << B["sim_status_flags"]["SLOPE_MODE"]) | (1 << B["sim_status_flags"]["BACKOFF"]),
                "retrace_allowance_mm": 60})
    frame("sim_status_slope_emergency_stop", "SIM_STATUS", ss3,
          "Emergency stop in slope mode: the brake is the slope-mode brake; the cliff back-off follows.")

    # ---------------------------------------------- 2. boundary values, every message
    for msg in rc.CATALOGUE["messages"]:
        nm = msg["name"]
        if msg["fields"]:
            frame("min_" + nm.lower(), nm, boundary(nm, 0, 0), "Every field at the low end of its range; seq 0.")
            frame("max_" + nm.lower(), nm, boundary(nm, 1, 255), "Every field at the high end of its range; seq 255.")
        else:
            frame("seq0_" + nm.lower(), nm, {"seq": 0}, "No payload; seq 0.")
            frame("seq255_" + nm.lower(), nm, {"seq": 255}, "No payload; seq 255.")

    # a frame whose CRC contains a zero byte, found by search so the stuffing of the CRC itself is covered
    for seq in range(256):
        raw = struct.pack("<BB", rc.MESSAGES_BY_NAME["HEARTBEAT"]["id"], seq)
        c = rc.crc16(raw)
        if (c & 0xFF) == 0 or (c >> 8) == 0:
            frame("heartbeat_crc_with_zero_byte", "HEARTBEAT", {"seq": seq},
                  "CRC is 0x%04X: one of the CRC bytes is zero and is stuffed." % c)
            break
    else:
        raise AssertionError("no HEARTBEAT seq gives a CRC with a zero byte")

    # --------------------------------------------- 3. range and cross-field violations
    def bad_range(name, message, fields, note):
        wire = rc.encode(message, fields, strict=False)
        full = dict(fields)
        full.setdefault("seq", 0)
        assert rc.decode(wire) == (message, full)
        problems = rc.validate(message, full)
        assert problems, name
        try:
            rc.encode(message, fields)
            raise AssertionError("strict encode accepted " + name)
        except ValueError:
            pass
        add({"name": name, "kind": "range", "message": message, "direction": rc.MESSAGES_BY_NAME[message]["direction"],
             "fields": full, "hex": _hex(wire), "expect_result": "ERR_RANGE", "expect_detail": problems[0][0],
             "offending_field": problems[0][1], "note": note})

    bad_range("range_lease_too_long", "LEASE", {"seq": 60, "mask": 0x80, "lease_ms": m["lease_max_ms"] + 1},
              "The brain can never raise a limit: a lease one millisecond over the maximum is refused, not shortened.")
    bad_range("range_lease_empty_mask", "LEASE", {"seq": 61, "mask": 0, "lease_ms": 1000}, "Empty resource mask.")
    bad_range("range_ttl_over_250", "WHEEL_VELOCITY", {"seq": 62, "v_mm_s": 100, "yaw_rate_cdps": 0, "flags": 0,
                                                       "ttl_ms": m["intent_ttl_max_ms"] + 1},
              "Intent time-to-live over the maximum.")
    bad_range("range_ttl_zero", "POSTURE", {"seq": 63, "pose": 1, "flags": 0, "ttl_ms": 0}, "Intent time-to-live of zero.")
    bad_range("range_wheel_move_too_far", "WHEEL_MOVE",
              {"seq": 64, "distance_mm": m["travel_per_command_mm"] + 1, "turn_cdeg": 0, "speed_mm_s": v_fwd,
               "yaw_rate_dps": yaw_cap, "flags": 0, "ttl_ms": 250}, "Distance over the travel cap per command.")
    bad_range("range_wheel_velocity_reverse_too_fast", "WHEEL_VELOCITY",
              {"seq": 65, "v_mm_s": -(m["wheel_speed_rev_mm_s"] + 1), "yaw_rate_cdps": 0, "flags": 0, "ttl_ms": 100},
              "Reverse speed beyond the field range.")
    bad_range("range_knock_6_taps", "KNOCK", {"seq": 66, "taps": m["knock_taps_max"] + 1, "ttl_ms": 250}, "Too many taps.")
    bad_range("range_posture_unknown_pose", "POSTURE", {"seq": 67, "pose": 4, "flags": 0, "ttl_ms": 250},
              "Pose 4 (TRANSITION is a posture, not a pose) is inside the field range but not in the enum: ERR_RANGE, detail 1.")
    bad_range("range_posture_pose_5", "POSTURE", {"seq": 67, "pose": 5, "flags": 0, "ttl_ms": 250},
              "Pose 5 (UNKNOWN is a posture, not a pose): ERR_RANGE, detail 1.")
    bad_range("range_posture_pose_8", "POSTURE", {"seq": 67, "pose": 8, "flags": 0, "ttl_ms": 250}, "Pose 8 is above the field range.")
    bad_range("range_wheel_move_yaw_over_cap", "WHEEL_MOVE",
              {"seq": 74, "distance_mm": 0, "turn_cdeg": 9000, "speed_mm_s": 100, "yaw_rate_dps": m["yaw_rate_dps"] + 1,
               "flags": 0, "ttl_ms": 250}, "Turn rate one degree per second over the turn-on-the-spot cap (%d deg/s)." % yaw_cap)
    bad_range("range_wheel_velocity_yaw_over_cap", "WHEEL_VELOCITY",
              {"seq": 75, "v_mm_s": 0, "yaw_rate_cdps": m["yaw_rate_dps"] * 100 + 1, "flags": 0, "ttl_ms": 100},
              "Turn rate 0.01 deg/s over the turn-on-the-spot cap.")
    bad_range("range_wheel_move_speed_over_confirmed_cap", "WHEEL_MOVE",
              {"seq": 76, "distance_mm": 300, "turn_cdeg": 0, "speed_mm_s": m["wheel_speed_fwd_confirmed_mm_s"] + 1,
               "yaw_rate_dps": 30, "flags": 0, "ttl_ms": 250},
              "Speed 1 mm/s over the floor-confirmed cap (%d mm/s)." % v_conf)
    bad_range("range_get_limits_ext_page_past_end", "GET_LIMITS_EXT", {"seq": 77, "page": limits["limits_ext"]["pages"]},
              "Pages run from 0 to pages - 1.")
    bad_range("range_sim_input_cliff_stale_bit_6", "SIM_INPUT",
              {"seq": 78, "inputs": 0, "cliff_mm": [0] * n_cliff, "depth_floor_mm": 1000, "battery_mV": 11800, "battery_pct": 76,
               "servo_temp_C": 30, "pitch_err_cdeg": 0, "roll_err_cdeg": 0, "stalled": 0, "cliff_stale": 1 << n_cliff},
              "There are %d cliff sensors: bit %d of cliff_stale is outside the range." % (n_cliff, n_cliff))
    bad_range("range_joint_move_hip_bit", "JOINT_MOVE",
              {"seq": 68, "mask": 0x40, "flags": 0, "duration_ms": 100, "ttl_ms": 250, "target_cdeg": [0] * 6},
              "JOINT_MOVE may not name the hips (bit 6).")
    bad_range("range_joint_move_world_hold_without_head", "JOINT_MOVE",
              {"seq": 69, "mask": 0x04, "flags": 1, "duration_ms": 100, "ttl_ms": 250, "target_cdeg": [0] * 6},
              "Cross-field rule: WORLD_HOLD needs H1, H2 and H3 in the mask. Reported against field 2 (flags).")
    bad_range("range_joint_move_target_outside_mask", "JOINT_MOVE",
              {"seq": 70, "mask": 0x04, "flags": 0, "duration_ms": 100, "ttl_ms": 250, "target_cdeg": [0, 0, 100, 0, 0, 5]},
              "Cross-field rule: a target for a joint outside the mask must be 0. Reported against field 5 (target_cdeg).")
    bad_range("range_get_joint_limits_joint_8", "GET_JOINT_LIMITS", {"seq": 71, "joint": 8}, "There are joints 0 to 7.")
    bad_range("range_fault_clear_no_bits", "FAULT_CLEAR", {"seq": 72, "faults": 0}, "No fault bit named.")
    bad_range("range_lights_brightness_101", "LIGHTS",
              {"seq": 73, "pattern": 1, "colour": 0, "brightness_pct": 101, "param": 0, "duration_ms": 0}, "Brightness over 100 percent.")

    # ------------------------------------------------------- 4. frames that must be rejected
    def error(name, wire, code, note, direction=None):
        try:
            rc.decode(wire, direction)
            raise AssertionError("decode accepted " + name)
        except rc.ProtocolError as e:
            assert e.code == code, (name, e.code, code)
        v = {"name": name, "kind": "error", "hex": _hex(wire), "error": code, "note": note}
        if direction:
            v["direction"] = direction
        add(v)

    good = rc.encode("LEASE", {"seq": 6, "mask": 0x1C, "lease_ms": 2000})
    raw = bytearray(rc.cobs_decode(good[:-1]))

    flipped = bytearray(raw)
    flipped[2] ^= 0x01
    error("bad_crc_payload_bit_flipped", rc.cobs_encode(bytes(flipped)) + b"\x00", "CRC",
          "lease_head_2s with one payload bit flipped and the CRC left as it was.")
    swapped = bytes(raw[:-2]) + bytes([raw[-1], raw[-2]])
    error("bad_crc_high_byte_first", rc.cobs_encode(swapped) + b"\x00", "CRC",
          "lease_head_2s with the two CRC bytes in the wrong order (high byte first).")
    wrong_init = bytes(raw[:-2]) + struct.pack("<H", rc.crc16(bytes(raw[:-2]), 0x0000))
    error("bad_crc_initial_value_zero", rc.cobs_encode(wrong_init) + b"\x00", "CRC",
          "CRC computed with initial value 0x0000 (XMODEM) instead of 0xFFFF.")
    error("truncated_no_delimiter", good[:-1], "TRUNCATED", "lease_head_2s without its 0x00 delimiter.")
    error("truncated_mid_frame_then_delimiter", good[:4] + b"\x00", "STUFFING",
          "lease_head_2s cut after four bytes, then a delimiter: the first code byte now points past the end.")
    error("stuffing_code_past_end", bytes([0x05, 0x01, 0x02, 0x00]), "STUFFING",
          "Code byte 5 promises four more bytes; only two follow.")
    error("stuffing_code_0xff", bytes([0xFF]) + bytes([0x11] * 20) + b"\x00", "STUFFING",
          "Code byte 0xFF can never be valid here because no frame is 254 bytes long.")
    error("too_short_three_raw_bytes", rc.cobs_encode(bytes([0x02, 0x00, 0x55])) + b"\x00", "TOO_SHORT",
          "Three raw bytes: less than id + seq + CRC.")
    error("too_short_empty_frame", b"\x00", "TOO_SHORT",
          "A lone delimiter given to decode(). A FrameReader ignores empty frames instead (see stream_empty_frames_ignored).")
    error("unknown_id_0x7f", rc.encode_raw(0x7F, 9, b"\x01\x02"), "UNKNOWN_ID",
          "Good CRC, id 0x7F is not in the catalogue. The spine answers ACK ERR_UNKNOWN_ID with cmd_id 0x7F, seq 9.")
    error("unknown_id_0x00", rc.encode_raw(0x00, 0, b""), "UNKNOWN_ID", "Id 0x00 is never used.")
    error("unknown_id_max_payload_120", rc.encode_raw(0x7E, 1, bytes(range(1, 121))), "UNKNOWN_ID",
          "Largest frame that passes the size check (120 payload bytes, 126 on the wire); it fails later, on the id.")
    error("oversize_payload_121", rc.encode_raw(0x7E, 1, bytes(range(1, 122)), check_size=False), "OVERSIZE",
          "121 payload bytes: one over the limit. Rejected on size before anything else is looked at.")
    error("oversize_no_delimiter", bytes([0x11] * 200), "OVERSIZE",
          "200 non-zero bytes with no delimiter: size is checked before the missing delimiter.")
    error("bad_length_hello_short", rc.encode_raw(0x01, 1, b"\x01"), "BAD_LENGTH",
          "HELLO with one payload byte instead of two. The spine answers ACK ERR_BAD_LENGTH, detail 1.")
    error("bad_length_ack_long", rc.encode_raw(0x80, 1, b"\x10\x00\x00\x00\x00"), "BAD_LENGTH", "ACK with five payload bytes instead of four.")
    error("bad_length_stop_with_payload", rc.encode_raw(0x18, 1, b"\x00"), "BAD_LENGTH", "STOP carries no payload.")
    error("bad_length_log_empty", rc.encode_raw(0xA3, 1, b""), "BAD_LENGTH", "LOG needs at least the level byte.")
    v20 = rc.encode_payload("HELLO_ACK", {"result": 0, "proto_major": 2, "proto_minor": 0, "fw_major": 0, "fw_minor": 1,
                                          "fw_patch": 0, "build_flags": 0, "body_type": glide, "identity_status": 0,
                                          "body_hw_rev": 1, "body_serial": [0] * 8, "limits_crc32": crc_glide, "uptime_ms": 1,
                                          "reset_reason": 0, "limits_ext_crc32": 0})[:rc.HELLO_ACK_V20_SIZE]
    error("bad_length_hello_ack_from_2_0_spine", rc.encode_raw(0x81, 1, v20), "BAD_LENGTH",
          "A 2.0 spine's HELLO_ACK (27 bytes, no limits_ext_crc32). The frame check rejects it; a 2.1 brain recognises the "
          "27-byte length as an old spine, stops sending HELLO and heartbeats and refuses to run (PROTOCOL.md 5.3).",
          direction="spine_to_brain")
    error("bad_length_log_102", rc.encode_raw(0xA3, 1, b"\x01" + b"x" * 101), "BAD_LENGTH", "LOG text longer than 100 characters.")
    error("wrong_direction_ack_to_spine", rc.encode("ACK", {"seq": 1, "cmd_id": 0x10, "result": 0, "detail": 0}),
          "WRONG_DIRECTION", "A valid ACK arriving at the spine.", direction="brain_to_spine")
    error("wrong_direction_stop_to_brain", rc.encode("STOP", {"seq": 1}),
          "WRONG_DIRECTION", "A valid STOP arriving at the brain.", direction="spine_to_brain")

    # ------------------------------------------------------------------ 5. streams
    def stream(name, chunks, note, direction=None):
        r = rc.FrameReader(direction)
        expect = []
        for c in chunks:
            for item in r.feed(c):
                if isinstance(item, rc.ProtocolError):
                    expect.append({"error": item.code})
                else:
                    expect.append({"message": item[0], "fields": item[1]})
        v = {"name": name, "kind": "stream", "chunks": [_hex(c) for c in chunks], "expect": expect,
             "pending": r.pending, "note": note}
        if direction:
            v["direction"] = direction
        add(v)
        return expect

    hb = rc.encode("HEARTBEAT", {"seq": 2})
    stop = rc.encode("STOP", {"seq": 24})
    ack = rc.encode("ACK", {"seq": 24, "cmd_id": 0x18, "result": 0, "detail": 0})
    state = rc.encode("STATE", {"seq": 7, "t_ms": 1000, "state": 2, "posture": 0, "inhibit": 0, "faults": 0, "active_mask": 0,
                                "lease_mask": 0, "joint_pos_cdeg": [0] * 8, "wheel_v_mm_s": 0, "wheel_yaw_cdps": 0,
                                "odom_x_mm": 0, "odom_y_mm": 0, "odom_heading_cdeg": 0, "pitch_cdeg": 0, "roll_cdeg": 0, "hb_age_ms": 0})

    e = stream("stream_two_frames_one_chunk", [hb + stop], "Two frames delivered in one read.")
    assert [x.get("message") for x in e] == ["HEARTBEAT", "STOP"]
    e = stream("stream_three_frames_one_chunk", [ack + state + ack], "Three frames in one read, the middle one long.")
    assert len(e) == 3
    e = stream("stream_frame_split_in_two", [good[:5], good[5:]], "One frame split across two reads.")
    assert [x.get("message") for x in e] == ["LEASE"]
    e = stream("stream_frame_byte_by_byte", [state[i:i + 1] for i in range(len(state))], "One frame delivered a byte at a time.")
    assert [x.get("message") for x in e] == ["STATE"]
    e = stream("stream_split_before_delimiter", [stop[:-1], stop[-1:] + hb[:2], hb[2:]],
               "The delimiter of the first frame arrives with the start of the second.")
    assert [x.get("message") for x in e] == ["STOP", "HEARTBEAT"]
    e = stream("stream_empty_frames_ignored", [b"\x00\x00" + hb + b"\x00\x00\x00" + stop],
               "Extra delimiters between frames produce nothing.")
    assert [x.get("message") for x in e] == ["HEARTBEAT", "STOP"]
    e = stream("stream_resync_after_garbage", [bytes([0x31, 0x32, 0x33, 0x0D, 0x0A]) + b"\x00" + hb],
               "Text left in the serial buffer, then a delimiter, then a good frame: one error, then the frame.")
    assert "error" in e[0] and e[1].get("message") == "HEARTBEAT"
    cut = good[:6]
    e = stream("stream_frame_cut_by_next_frame", [cut + b"\x00" + hb],
               "A frame cut short (bytes lost) and closed by the next delimiter is rejected; the frame after it is good.")
    assert "error" in e[0] and e[1].get("message") == "HEARTBEAT"
    bad = rc.cobs_encode(bytes(flipped)) + b"\x00"
    e = stream("stream_bad_crc_between_good_frames", [hb + bad + stop], "A corrupt frame does not disturb its neighbours.")
    assert [x.get("message", x.get("error")) for x in e] == ["HEARTBEAT", "CRC", "STOP"]
    e = stream("stream_oversize_then_good", [bytes([0x22] * 100), bytes([0x22] * 100), b"\x00" + hb],
               "200 bytes without a delimiter: one OVERSIZE error when byte 126 arrives, the rest is discarded up to the "
               "next delimiter, then decoding resumes.")
    assert [x.get("message", x.get("error")) for x in e] == ["OVERSIZE", "HEARTBEAT"]
    e = stream("stream_truncated_tail_pending", [hb + good[:7]], "A good frame, then the start of another: the tail stays pending.")
    assert len(e) == 1
    e = stream("stream_wrong_direction", [ack + stop], "A reader on the spine side accepts STOP and rejects ACK.",
               direction="brain_to_spine")
    assert [x.get("message", x.get("error")) for x in e] == ["WRONG_DIRECTION", "STOP"]

    # ------------------------------------------------------- 6. neck and head envelope (section 8.12)
    S = limits["safety"]
    EV = B["envelope_violation"]

    def env_point(name, point, note):
        add({"name": name, "kind": "envelope", "point_cdeg": list(point), "violation": rc.envelope_violation(S, point),
             "note": note})

    def env_cmd(name, current, ends, fields, note, jumper=False):
        full = {"seq": 9, "flags": 0, "duration_ms": 0, "ttl_ms": 250}
        full.update(fields)
        rc.encode("JOINT_MOVE", full)
        assert not rc.validate("JOINT_MOVE", full), name
        result, detail, point = rc.joint_move_envelope(limits, current, ends, full, jumper)
        add({"name": name, "kind": "envelope", "current_cdeg": list(current), "ends_cdeg": list(ends), "jumper": jumper,
             "command": full, "point_cdeg": point, "violation": rc.envelope_violation(S, point),
             "expect_result": result, "expect_detail": detail, "note": note})
        return result, detail

    r5 = list(rest[:5])
    n1r, n2r = r5[0], r5[1]
    env_point("env_rest_inside", r5, "The rest pose (neutral S-neck, head level) is inside.")
    for pname in ("tuck", "preen_left", "preen_right", "knock"):
        env_point("env_pose_%s_outside" % pname, S["pose_%s_cdeg" % pname],
                  "The %s pose is outside the envelope; it runs only as a spine-owned sequence." % pname)
    env_point("env_n1_at_max", [S["env_n1_max_cdeg"], S["env_n2_min_cdeg"], 0, 0, 0], "N1 at its envelope maximum: inside.")
    env_point("env_n1_over_max", [S["env_n1_max_cdeg"] + 1, S["env_n2_min_cdeg"], 0, 0, 0], "N1 0.01 deg over: N1_RANGE.")
    dg = lambda c: "%.2f" % (c / 100.0)
    env_point("env_n2_under_min", [n1r, S["env_n2_min_cdeg"] - 1, 0, 0, 0], "N2 0.01 deg under %s deg: N2_RANGE." % dg(S["env_n2_min_cdeg"]))
    env_point("env_n2_over_max", [n1r, S["env_n2_max_cdeg"] + 1, 0, 0, 0], "N2 0.01 deg over %s deg: N2_RANGE." % dg(S["env_n2_max_cdeg"]))
    env_point("env_sum_at_max", [S["env_n1_n2_sum_max_cdeg"] - S["env_n2_max_cdeg"], S["env_n2_max_cdeg"], 0, 0, 0],
              "N1 + N2 exactly %s deg: inside." % dg(S["env_n1_n2_sum_max_cdeg"]))
    env_point("env_sum_over_max", [S["env_n1_n2_sum_max_cdeg"] - S["env_n2_max_cdeg"] + 1, S["env_n2_max_cdeg"], 0, 0, 0],
              "N1 + N2 = %s deg: N1_N2_SUM." % dg(S["env_n1_n2_sum_max_cdeg"] + 1))
    hm = h2_max_cdeg(S, S["env_h1_max_cdeg"], 0)
    env_point("env_h1_max_h2_at_coupled_limit", [n1r, n2r, S["env_h1_max_cdeg"], hm, 0],
              "H1 %s deg: highest H2 = %s - %s x %s = %s deg (integer test). H2 %s: inside."
              % (dg(S["env_h1_max_cdeg"]), dg(S["env_h2_max_base_cdeg"]), S["env_h2_per_abs_h1_permille"] / 1000.0,
                 dg(S["env_h1_max_cdeg"]), dg(hm), dg(hm)))
    env_point("env_h1_max_h2_over_coupled_limit", [n1r, n2r, S["env_h1_max_cdeg"], hm + 1, 0], "H2 %s deg: H2_HIGH." % dg(hm + 1))
    hm = h2_max_cdeg(S, 0, S["env_h3_max_cdeg"])
    env_point("env_h3_max_h2_at_coupled_limit", [n1r, n2r, 0, hm, S["env_h3_max_cdeg"]],
              "H3 %s deg: highest H2 = %s - %s x %s = %s deg. H2 %s: inside."
              % (dg(S["env_h3_max_cdeg"]), dg(S["env_h2_max_base_cdeg"]), S["env_h2_per_abs_h3_permille"] / 1000.0,
                 dg(S["env_h3_max_cdeg"]), dg(hm), dg(hm)))
    env_point("env_h3_max_h2_over_coupled_limit", [n1r, n2r, 0, hm + 1, S["env_h3_max_cdeg"]], "H2 %s: H2_HIGH." % dg(hm + 1))
    hm = h2_max_cdeg(S, -10000, -1000)
    env_point("env_negative_h1_h3", [n1r, n2r, -10000, hm, -1000],
              "H1 -100, H3 -10: highest H2 = %s deg; absolute values are used. Inside." % dg(hm))
    env_point("env_negative_h1_h3_over", [n1r, n2r, -10000, hm + 1, -1000], "As above with H2 %s: H2_HIGH." % dg(hm + 1))
    base = S["env_h2_max_base_cdeg"]
    assert h2_max_cdeg(S, 1, 0) == base - 1
    env_point("env_integer_rounding_h1_1", [n1r, n2r, 1, base, 0],
              "H1 0.01 deg: 1000 x %d > %d - %d x 1, so H2 %s is outside (H2_HIGH). A controller that rounds the "
              "limit to whole cdeg first gets this wrong; use the integer test of section 8.12 exactly."
              % (base, 1000 * base, S["env_h2_per_abs_h1_permille"], dg(base)))
    env_point("env_integer_rounding_h1_1_inside", [n1r, n2r, 1, base - 1, 0], "H1 0.01 deg, H2 %s deg: inside." % dg(base - 1))
    env_point("env_h2_at_min", [n1r, n2r, 0, S["env_h2_min_cdeg"], 0], "H2 at %s deg: inside." % dg(S["env_h2_min_cdeg"]))
    env_point("env_h2_under_min", [n1r, n2r, 0, S["env_h2_min_cdeg"] - 1, 0], "H2 %s deg: H2_LOW." % dg(S["env_h2_min_cdeg"] - 1))
    env_point("env_h3_over_max", [n1r, n2r, 0, 0, S["env_h3_max_cdeg"] + 1],
              "H3 %s deg: H3_RANGE (and H2 0 is still under its limit)." % dg(S["env_h3_max_cdeg"] + 1))
    env_point("env_h1_under_min", [n1r, n2r, S["env_h1_min_cdeg"] - 1, 0, 0], "H1 %s deg: H1_RANGE." % dg(S["env_h1_min_cdeg"] - 1))
    env_point("env_several_bits", [7000, 6100, 0, 3300, 1800], "N2_RANGE, N1_N2_SUM and H2_HIGH together: detail carries every bit.")

    zero6 = [0] * 6
    env_cmd("env_cmd_look_inside", r5, r5, {"mask": 0x1C, "target_cdeg": [0, 0, 4500, -1000, 0, 0]}, "A look to the left: accepted.")
    r, d = env_cmd("env_cmd_n2_outside", r5, r5, {"mask": 0x02, "target_cdeg": [0, 8000, 0, 0, 0, 0]},
                   "N2 80 deg is inside the soft range (%s to %s) but outside the envelope (%s to %s): refused."
                   % (dg(jm[1]["min_cdeg"]), dg(jm[1]["max_cdeg"]), dg(S["env_n2_min_cdeg"]), dg(S["env_n2_max_cdeg"])))
    assert (r, d) == ("ERR_OUT_OF_ENVELOPE", 1 << EV["N2_RANGE"])
    r, d = env_cmd("env_cmd_h2_coupled", r5, r5, {"mask": 0x0C, "target_cdeg": [0, 0, 9000, 2000, 0, 0]},
                   "H1 90 deg allows H2 up to %s deg; 20 deg is refused." % dg(h2_max_cdeg(S, 9000, 0)))
    assert r == "ERR_OUT_OF_ENVELOPE"
    r, d = env_cmd("env_cmd_clamp_then_inside", r5, r5, {"mask": 0x04, "target_cdeg": [0, 0, 16000, 0, 0, 0]},
                   "H1 160 deg is clamped to the soft limit %s first (clamp bit 2); the clamped point is inside: OK_CLAMPED."
                   % dg(jm[2]["max_cdeg"]))
    assert (r, d) == ("OK_CLAMPED", 1 << 2)
    r, d = env_cmd("env_cmd_clamp_then_outside", r5, r5, {"mask": 0x0C, "target_cdeg": [0, 0, 16000, 1000, 0, 0]},
                   "H1 160 deg clamps to %s, which allows H2 only up to %s deg: 10 deg is refused (no clamping into the "
                   "envelope)." % (dg(jm[2]["max_cdeg"]), dg(h2_max_cdeg(S, jm[2]["max_cdeg"], 0))))
    assert r == "ERR_OUT_OF_ENVELOPE"
    running = list(r5)
    running[2] = 9000
    r, d = env_cmd("env_cmd_uses_running_end_target", r5, running, {"mask": 0x08, "target_cdeg": [0, 0, 0, 2000, 0, 0]},
                   "H1 is still moving to 90 deg under an earlier command. H2 20 deg is checked against H1's end target (90): refused.")
    assert r == "ERR_OUT_OF_ENVELOPE"
    env_cmd("env_cmd_running_end_target_inside", r5, r5, {"mask": 0x08, "target_cdeg": [0, 0, 0, 2000, 0, 0]},
            "The same H2 20 deg with H1 at rest: accepted.")
    tuck5 = list(S["pose_tuck_cdeg"])
    r, d = env_cmd("env_cmd_current_outside", tuck5, tuck5, {"mask": 0x04, "target_cdeg": [0, 0, 0, 0, 0, 0]},
                   "After POSTURE TUCK the neck is outside; any JOINT_MOVE naming N1 to H3 is refused with CURRENT_OUTSIDE.")
    assert (r, d) == ("ERR_OUT_OF_ENVELOPE", 1 << EV["CURRENT_OUTSIDE"])
    env_cmd("env_cmd_tail_while_outside", tuck5, tuck5, {"mask": 0x20, "target_cdeg": [0, 0, 0, 0, 0, 1500]},
            "The tail is not in the envelope: a T1 move is accepted even while tucked.")
    env_cmd("env_cmd_jumper_fitted", r5, r5, {"mask": 0x02, "target_cdeg": [0, 8000, 0, 0, 0, 0]},
            "Development build with the jumper fitted: the envelope is not applied (soft range only).", jumper=True)
    r, d = env_cmd("env_cmd_two_bits", r5, r5, {"mask": 0x03, "target_cdeg": [5000, 6001, 0, 0, 0, 0]},
                   "N2 60.01 and N1 + N2 110.01 (over %s): detail N2_RANGE | N1_N2_SUM." % dg(S["env_n1_n2_sum_max_cdeg"]))
    assert d == (1 << EV["N2_RANGE"]) | (1 << EV["N1_N2_SUM"])
    del zero6

    # ------------------------------------------------------- 7. keel identity memory (section 17.1)
    lay = limits["identity_chip"]
    serial = [0x00, 0x04, 0xA3, 0x12, 0x34, 0x56, 0x78, 0x9A]

    def ident(name, image, note, present=True):
        got = rc.identity_parse(lay, image, present=present, answered=image is not None)
        exp = dict(got)
        exp["identity_status"] = E["identity_status"][got["identity_status"]]
        add({"name": name, "kind": "identity", "present": present, "image_hex": None if image is None else _hex(image),
             "expect": exp, "expect_status_name": got["identity_status"], "note": note})
        return got

    g = ident("identity_glide_ok", rc.identity_image(lay, glide, 1, serial),
              "Glide, hardware revision 1: 'R' 'B', layout 1, type 1, revision, 8 serial bytes, CRC-32 low byte first.")
    assert g["identity_status"] == "OK" and g["body_type"] == glide
    assert ident("identity_wade_ok", rc.identity_image(lay, wade, 3, serial), "Wade, hardware revision 3.")["body_type"] == wade
    assert ident("identity_bad_crc", rc.identity_image(lay, glide, 1, serial, crc_xor=1),
                 "Lowest CRC bit flipped: BAD_CHECKSUM, body_type 255.")["identity_status"] == "BAD_CHECKSUM"
    good_img = rc.identity_image(lay, glide, 1, serial)
    be = good_img[:13] + good_img[13:17][::-1]
    assert ident("identity_crc_high_byte_first", be, "CRC-32 stored high byte first: BAD_CHECKSUM.")["identity_status"] == "BAD_CHECKSUM"
    assert ident("identity_bad_magic", rc.identity_image(lay, glide, 1, serial, magic=[0x52, 0x41]),
                 "Magic 'R' 'A' with a correct CRC over it: BAD_CHECKSUM.")["identity_status"] == "BAD_CHECKSUM"
    assert ident("identity_bad_layout_version", rc.identity_image(lay, glide, 1, serial, version=2),
                 "Layout version 2 with a correct CRC: BAD_CHECKSUM (this firmware knows layout 1 only).")["identity_status"] == "BAD_CHECKSUM"
    assert ident("identity_unknown_type_3", rc.identity_image(lay, 3, 1, serial),
                 "Type 0x03 with a good CRC: UNKNOWN_TYPE, body_type 255.")["identity_status"] == "UNKNOWN_TYPE"
    assert ident("identity_unknown_type_0", rc.identity_image(lay, 0, 1, serial),
                 "Type 0x00 in the memory is not 'no body': UNKNOWN_TYPE.")["identity_status"] == "UNKNOWN_TYPE"
    assert ident("identity_short_read", good_img[:16], "Only 16 of the 17 header bytes read: READ_ERROR.")["identity_status"] == "READ_ERROR"
    assert ident("identity_no_answer", None, "No answer at I2C 0x50: READ_ERROR, body_type 255.")["identity_status"] == "READ_ERROR"
    assert ident("identity_not_present", good_img, "BODY_PRESENT pin not grounded: NOT_PRESENT, body_type 0, memory not read.",
                 present=False)["identity_status"] == "NOT_PRESENT"

    # ----------------------------------------------------------- 8. behaviour scenarios (section 16.1)
    MSG = rc.MESSAGES_BY_NAME
    defaults = {"inputs": 0, "cliff_mm": [0] * n_cliff, "depth_floor_mm": rc.CONSTANTS["sim_default_depth_floor_mm"],
                "battery_mV": rc.CONSTANTS["sim_default_battery_mV"], "battery_pct": rc.CONSTANTS["sim_default_battery_pct"],
                "servo_temp_C": rc.CONSTANTS["sim_default_servo_temp_C"], "pitch_err_cdeg": 0, "roll_err_cdeg": 0,
                "stalled": 0, "cliff_stale": 0}
    cliff_at = lambda i, mm: [mm if k == i else 0 for k in range(n_cliff)]
    acc = m["wheel_accel_mm_s2"]

    def sim(**over):
        f = dict(defaults)
        f.update(over)
        return f

    def at(t, message, **fields):
        return {"at_ms": t, "send": message, "fields": fields}

    def every(period, start, end, message, **fields):
        return {"every_ms": period, "from_ms": start, "until_ms": end, "send": message, "fields": fields}

    def want(message, window, all_frames=False, **match):
        d = {"message": message, "window_ms": list(window), "match": match}
        if all_frames:
            d["all"] = True
        return d

    def count(message, window, n, **match):
        return {"message": message, "window_ms": list(window), "match": match, "count": n}

    def rng(lo, hi):
        return {"min": lo, "max": hi}

    def check_match(message, match):
        fields = dict((f["name"], f) for f in MSG[message]["fields"])
        for key, val in match.items():
            m_ = re.match(r"^([a-z_0-9A-Z]+)(?:\[(\d+)\])?$", key)
            fname, idx = m_.group(1), m_.group(2)
            assert fname in fields, (message, key)
            f = fields[fname]
            assert (idx is not None) == ("count" in f), (message, key)
            if idx is not None:
                assert int(idx) < f["count"], (message, key)
            lo, hi = f["range"]
            if isinstance(val, dict) and "bits_set" in val:
                assert set(val) == {"bits_set"} and 0 < val["bits_set"] <= hi
            elif isinstance(val, dict):
                assert set(val) == {"min", "max"} and val["min"] <= val["max"], key
            else:
                assert isinstance(val, int) and lo <= val <= hi, (message, key, val)

    def scenario(name, issue, setup, steps, expect, counts, note):
        for st in steps:
            assert st["send"] in MSG and MSG[st["send"]]["direction"] == "brain_to_spine"
            f = dict(st["fields"], seq=0)
            rc.encode(st["send"], f)
            assert not rc.validate(st["send"], f), (name, st)
        last = None
        for ex in expect:
            check_match(ex["message"], ex["match"])
            assert ex["window_ms"][0] <= ex["window_ms"][1]
            if last is not None:
                assert ex["window_ms"][1] >= last, name       # items are in order
            last = ex["window_ms"][0]
        for c in counts:
            check_match(c["message"], c["match"])
        add({"name": name, "kind": "scenario", "issue": issue, "setup": setup, "steps": steps, "expect": expect,
             "counts": counts, "note": note})

    R, ST, EVN, P = E["result"], E["state"], E["event"], E["posture"]
    RS = E["reason"]
    ev_ = lambda name: EVN[name]

    scenario("scn_i1_halt_ends_move_reason_none", "I-1", "seated",
             [at(0, "LEASE", mask=0x1C, lease_ms=2000),
              at(20, "JOINT_MOVE", mask=0x04, flags=0, duration_ms=2000, ttl_ms=250, target_cdeg=[0, 0, 9000, 0, 0, 0]),
              every(100, 100, 400, "RENEW", mask=0x04, ttl_ms=250),
              at(500, "HALT", mask=0x1C)],
             [want("ACK", (0, 25), cmd_id=0x10, result=R["OK"]),
              want("ACK", (20, 45), cmd_id=0x12, result=R["OK"]),
              want("EVENT", (20, 45), event=ev_("STATE_CHANGE"), reason=RS["NONE"], a=ST["READY"], b=ST["MOVING"]),
              want("ACK", (500, 525), cmd_id=0x17, result=R["OK"]),
              want("EVENT", (500, 525), event=ev_("MOTION_END"), reason=RS["HALTED"], mask=0x04, cmd_id=0x12),
              want("EVENT", (500, 525), event=ev_("STATE_CHANGE"), reason=RS["NONE"], a=ST["MOVING"], b=ST["READY"])],
             [count("EVENT", (0, 1000), 2, event=ev_("STATE_CHANGE"))],
             "A change caused by a command (here the JOINT_MOVE starting and the HALT ending it) carries reason NONE. The "
             "response comes before the events the command causes.")
    scenario("scn_i1_two_causes_one_tick", "I-1", "seated",
             [at(0, "SIM_INPUT", **sim(battery_mV=9500))],
             [want("ACK", (0, 25), cmd_id=0x70, result=R["OK"]),
              want("EVENT", (995, 1030), event=ev_("FAULT_RAISED"), reason=RS["FAULT"], mask=0, a=B["faults"]["BATTERY_CRITICAL"], b=-1),
              want("EVENT", (995, 1030), event=ev_("REFLEX"), reason=RS["BATTERY"], mask=0, a=76, b=9500),
              want("EVENT", (995, 1030), event=ev_("BATTERY_STEP"), reason=RS["BATTERY"], a=E["battery_step"]["CRITICAL"], b=9500),
              want("EVENT", (995, 1030), event=ev_("STATE_CHANGE"), reason=RS["FAULT"], a=ST["READY"], b=ST["FAULT"])],
             [count("EVENT", (0, 2000), 1, event=ev_("BATTERY_STEP")), count("EVENT", (0, 2000), 1, event=ev_("STATE_CHANGE"))],
             "R19 and R18 latch in the same tick. Events in the order of section 10.3, rows in the order of section 13.2 "
             "(R19 before R18); one BATTERY_STEP with the highest step; STATE_CHANGE reason = the first cause in row order (FAULT).")
    scenario("scn_i2_commanded_sit_ends_with_motors_off", "I-2", "standing",
             [at(0, "POSTURE", pose=E["pose"]["SIT"], flags=0, ttl_ms=250)],
             [want("ACK", (0, 25), cmd_id=0x13, result=R["OK"]),
              want("STATE", (850, 950), posture=P["TRANSITION"]),
              want("EVENT", (995, 1040), event=ev_("MOTION_END"), reason=RS["DONE"], mask=0xC0, cmd_id=0x13, a=P["SIT"]),
              want("EVENT", (995, 1040), event=ev_("STATE_CHANGE"), reason=RS["DONE"], a=ST["MOVING"], b=ST["READY"])],
             [count("EVENT", (0, 990), 0, event=ev_("MOTION_END"))],
             "Stand to sit at 29.5 deg/s is 800 ms, then MOTOR_ENABLE goes low 200 ms later; MOTION_END comes only then.")
    scenario("scn_i2_reflex_sit_busy_until_motors_off", "I-2", "standing",
             [at(0, "STOP"),
              at(400, "LEASE", mask=0xC0, lease_ms=2000),
              at(420, "POSTURE", pose=E["pose"]["STAND"], flags=0, ttl_ms=250),
              at(800, "POSTURE", pose=E["pose"]["STAND"], flags=0, ttl_ms=250),
              every(100, 900, 1700, "RENEW", mask=0xC0, ttl_ms=250)],
             [want("ACK", (0, 25), cmd_id=0x18, result=R["OK"]),
              want("ACK", (400, 425), cmd_id=0x10, result=R["OK"]),
              want("ACK", (420, 445), cmd_id=0x13, result=R["ERR_BUSY"], detail=0xC0),
              want("STATE", (600, 700), posture=P["TRANSITION"]),
              want("ACK", (800, 825), cmd_id=0x13, result=R["OK"]),
              want("EVENT", (1595, 1680), event=ev_("MOTION_END"), reason=RS["DONE"], cmd_id=0x13, a=P["STAND"])],
             [],
             "The reflex sit from stand takes 524 ms at 45 deg/s plus 200 ms to MOTOR_ENABLE low; HIPS and WHEELS stay busy "
             "until then.")
    t3 = 820 + ru["wheel_start_settle_ms"] + 80
    e3 = t3 + int(round(wheel_move_ms(400, v_fwd, acc)))
    scenario("scn_i3_posture_change_leaves_odometry", "I-3", "seated",
             [at(0, "LEASE", mask=0xC0, lease_ms=2000),
              at(20, "POSTURE", pose=E["pose"]["STAND"], flags=0, ttl_ms=250),
              every(100, 100, 800, "RENEW", mask=0xC0, ttl_ms=250),
              at(1000, "LEASE", mask=0xC0, lease_ms=2000),
              at(t3, "WHEEL_MOVE", distance_mm=400, turn_cdeg=0, speed_mm_s=v_fwd, yaw_rate_dps=yaw_cap, flags=0, ttl_ms=250),
              every(100, t3 + 100, e3 + 100, "RENEW", mask=0x80, ttl_ms=250),
              at(2500, "LEASE", mask=0xC0, lease_ms=2000)],
             [want("EVENT", (815, 880), event=ev_("MOTION_END"), reason=RS["DONE"], cmd_id=0x13, a=P["STAND"]),
              want("STATE", (900, 1000), all_frames=True, odom_x_mm=0, odom_y_mm=0),
              want("EVENT", (e3 - 15, e3 + 75), event=ev_("MOTION_END"), reason=RS["DONE"], mask=0x80, cmd_id=0x14,
                   a=rng(399, 401), b=rng(-10, 10)),
              want("STATE", (e3 + 110, e3 + 210), all_frames=True, odom_x_mm=rng(399, 401), odom_y_mm=rng(-1, 1))],
             [],
             "The wheel compensation during sit and stand keeps the tyre contact in place and is not odometry: STAND leaves "
             "odometry at 0; a 400 mm move then reads 400 mm. The move is sent %d ms after the stand ends (later than the "
             "wheel start settle, %d ms) and takes %d ms at %d mm/s and %d mm/s2." % (t3 - 820, ru["wheel_start_settle_ms"],
                                                                                    e3 - t3, v_fwd, acc))
    e4 = 20 + int(round(wheel_move_ms(m["travel_per_command_mm"], v_fwd, acc)))
    scenario("scn_i4_travel_cap_never_exceeded", "I-4", "standing",
             [at(0, "LEASE", mask=0xC0, lease_ms=2000),
              every(1000, 1000, (e4 // 1000) * 1000, "LEASE", mask=0xC0, lease_ms=2000),
              at(20, "WHEEL_VELOCITY", v_mm_s=v_fwd, yaw_rate_cdps=0, flags=0, ttl_ms=250),
              every(100, 100, ((e4 - 150) // 100) * 100, "WHEEL_VELOCITY", v_mm_s=v_fwd, yaw_rate_cdps=0, flags=0, ttl_ms=250)],
             [want("EVENT", (e4 - 50, e4 + 100), event=ev_("MOTION_END"), reason=RS["TRAVEL_CAP"], mask=0x80, cmd_id=0x15,
                   a=rng(990, 1000))],
             [count("STATE", (0, e4 + 650), 0, odom_x_mm=rng(1001, 2147483647))],
             "The run plans its stop at the planned slowing rate (wheel_accel_mm_s2) so that the body comes to rest at or "
             "before travel_per_command_mm; MOTION_END a is measured at rest. Frames during the planned stop refresh the "
             "intent but do not raise the speed.")
    scenario("scn_i5_cliff_while_seated", "I-5", "seated",
             [at(0, "SIM_INPUT", **sim(cliff_mm=cliff_at(0, 131)))],
             [want("ACK", (0, 25), cmd_id=0x70, result=R["OK"]),
              want("EVENT", (10, 35), event=ev_("REFLEX"), reason=RS["CLIFF"], mask=0, a=0x01, b=131)],
             [count("EVENT", (0, 1000), 1, event=ev_("REFLEX"))],
             "A REFLEX is sent in the tick a row's inhibit bit sets, whatever the posture; mask 0 when nothing was stopped.")
    scenario("scn_i5_both_rows_one_tick", "I-5", "standing",
             [at(0, "SIM_INPUT", **sim(cliff_mm=[131, 0, 131, 0, 0, 0]))],
             [want("EVENT", (10, 35), event=ev_("REFLEX"), reason=RS["CLIFF"], mask=0xC0, a=0x05, b=131)],
             [count("EVENT", (0, 1000), 1, event=ev_("REFLEX"))],
             "Both rows in the same tick, same reason: one REFLEX with a = every sensor that meets the condition.")
    scenario("scn_i6_abandoned_stand_reports_transition", "I-6", "seated",
             [at(0, "LEASE", mask=0xC0, lease_ms=2000),
              at(20, "POSTURE", pose=E["pose"]["STAND"], flags=0, ttl_ms=100)],
             [want("ACK", (20, 45), cmd_id=0x13, result=R["OK"]),
              want("EVENT", (115, 150), event=ev_("MOTION_END"), reason=RS["INTENT_EXPIRED"], mask=0xC0, cmd_id=0x13,
                   a=P["TRANSITION"])],
             [],
             "MOTION_END a = the posture STATE reports in that tick after the tick's actions: the reflex sit is running, so "
             "TRANSITION.")
    scenario("scn_i7_servo_bus_silent_whole_bus", "I-7", "seated",
             [at(0, "SIM_INPUT", **sim(inputs=1 << B["sim_inputs"]["SERVO_BUS_SILENT"]))],
             [want("EVENT", (45, 80), event=ev_("FAULT_RAISED"), reason=RS["FAULT"], mask=0, a=B["faults"]["SERVO_BUS"], b=-1),
              want("EVENT", (45, 80), event=ev_("STATE_CHANGE"), reason=RS["FAULT"], a=ST["READY"], b=ST["FAULT"])],
             [],
             "Every powered servo silent: b = -1 (more than one joint concerned).")
    scenario("scn_i7_thermal_tie_lowest_index", "I-7", "seated",
             [at(0, "SIM_INPUT", **sim(servo_temp_C=56))],
             [want("EVENT", (0, 30), event=ev_("THERMAL_STEP"), reason=RS["THERMAL"], mask=0x01, a=E["thermal_step"]["SLOW"], b=56)],
             [],
             "Every servo at 56 C: the hottest joint is the lowest index (N1).")
    scenario("scn_i8_hello_during_boot", "I-8", "host_start",
             [at(0, "HELLO", proto_major=rc.PROTO_MAJOR, proto_minor=rc.PROTO_MINOR),
              at(400, "HELLO", proto_major=rc.PROTO_MAJOR, proto_minor=rc.PROTO_MINOR)],
             [want("ACK", (0, 25), cmd_id=0x01, result=R["ERR_STATE"], detail=0),
              want("HELLO_ACK", (400, 425), result=R["OK"], proto_major=rc.PROTO_MAJOR)],
             [],
             "The host build stays in BOOT for host_boot_ms = 300 ms; a HELLO then gets ACK ERR_STATE and the client repeats it. "
             "Run only when the client connected within 100 ms of the host starting.")

    h2_in = (h2_max_cdeg(S, 9000, 0) // 100) * 100
    assert not rc.envelope_violation(S, [n1r, n2r, 9000, h2_in, 0]) and rc.envelope_violation(S, [n1r, n2r, 9000, 2000, 0])
    scenario("scn_b_envelope_refusals", "rev B envelope", "seated",
             [at(0, "LEASE", mask=0x1F, lease_ms=2000),
              at(20, "JOINT_MOVE", mask=0x02, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0, 8000, 0, 0, 0, 0]),
              at(40, "JOINT_MOVE", mask=0x0C, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0, 0, 9000, 2000, 0, 0]),
              at(60, "JOINT_MOVE", mask=0x0C, flags=0, duration_ms=300, ttl_ms=250, target_cdeg=[0, 0, 9000, h2_in, 0, 0]),
              every(100, 160, 360, "RENEW", mask=0x0C, ttl_ms=250)],
             [want("ACK", (20, 45), cmd_id=0x12, result=R["ERR_OUT_OF_ENVELOPE"], detail=1 << EV["N2_RANGE"]),
              want("ACK", (40, 65), cmd_id=0x12, result=R["ERR_OUT_OF_ENVELOPE"], detail=1 << EV["H2_HIGH"]),
              want("ACK", (60, 85), cmd_id=0x12, result=R["OK"]),
              want("EVENT", (355, 400), event=ev_("MOTION_END"), reason=RS["DONE"], mask=0x0C, cmd_id=0x12)],
             [count("EVENT", (0, 1000), 0, event=ev_("MOTION_END"), reason=RS["OUT_OF_ENVELOPE"])],
             "N2 80 deg refused; H1 90 with H2 20 refused (limit %s); H1 90 with H2 %s accepted and its straight path stays "
             "inside." % (dg(h2_max_cdeg(S, 9000, 0)), dg(h2_in)))
    # Revision C (integration lane, firmware SPEC_ISSUES C-9): the start pitch was 30 deg, outside the revision C
    # band (env_h2_max_base_cdeg 2900), so the first move was refused and the guard never ran. The start is now
    # read from the envelope (4 deg under the band at H1 0, as the brain's own guard test), and the windows are
    # computed: the first move at H2's speed cap, the guard at the first 5 ms tick whose next commanded point
    # (H1 at its cap toward 90 deg, H2 sinking to 0 over 2 s) breaks the envelope.
    g_h2 = h2_max_cdeg(S, 0, 0) - 400
    g_up_ms = int(math.ceil(g_h2 / (jm[3]["speed_cap_dps"] * 100.0) * 1000.0))
    g_t = 0
    while g_t < 300:
        g_t += 5
        g_h1 = min(9000, jm[2]["speed_cap_dps"] * 100 * g_t // 1000)
        if rc.envelope_violation(S, [n1r, n2r, g_h1, g_h2 - g_h2 * g_t // 2000, 0]):
            break
    assert 0 < g_t < 300 and not rc.envelope_violation(S, [n1r, n2r, 0, g_h2, 0])
    scenario("scn_b_envelope_guard_stops_two_motions", "rev B envelope", "seated",
             [at(0, "LEASE", mask=0x1C, lease_ms=2000),
              at(20, "JOINT_MOVE", mask=0x08, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0, 0, 0, g_h2, 0, 0]),
              at(300, "JOINT_MOVE", mask=0x08, flags=0, duration_ms=2000, ttl_ms=250, target_cdeg=[0, 0, 0, 0, 0, 0]),
              at(320, "JOINT_MOVE", mask=0x04, flags=0, duration_ms=300, ttl_ms=250, target_cdeg=[0, 0, 9000, 0, 0, 0]),
              every(100, 400, 900, "RENEW", mask=0x1C, ttl_ms=250)],
             [want("EVENT", (20 + g_up_ms - 5, 20 + g_up_ms + 35), event=ev_("MOTION_END"), reason=RS["DONE"], mask=0x08,
                   cmd_id=0x12),
              want("ACK", (300, 325), cmd_id=0x12, result=R["OK"]),
              want("ACK", (320, 345), cmd_id=0x12, result=R["OK"]),
              want("EVENT", (320 + g_t - 20, 320 + g_t + 40), event=ev_("MOTION_END"), reason=RS["OUT_OF_ENVELOPE"],
                   mask=0x08, cmd_id=0x12),
              want("EVENT", (320 + g_t - 20, 320 + g_t + 40), event=ev_("MOTION_END"), reason=RS["OUT_OF_ENVELOPE"],
                   mask=0x04, cmd_id=0x12)],
             [count("STATE", (320 + g_t + 60, 1000), 0, **{"joint_pos_cdeg[2]": rng(8000, 32766)})],
             "H2 sinks slowly from %s deg (4 deg under the band at H1 0) while H1 turns fast to 90 deg. Both end points are "
             "inside, but about %d ms after H1 starts the next commanded point would break the H2 limit: both motions end "
             "(OUT_OF_ENVELOPE) and the joints hold." % (dg(g_h2), g_t))
    scenario("scn_b_preen_and_return", "rev B postures", "seated",
             [at(0, "LEASE", mask=0x1F, lease_ms=2000),
              at(20, "POSTURE", pose=E["pose"]["PREEN_LEFT"], flags=0, ttl_ms=250),
              every(100, 100, 500, "RENEW", mask=0x1F, ttl_ms=250),
              at(700, "JOINT_MOVE", mask=0x04, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0, 0, 0, 0, 0, 0]),
              at(720, "POSTURE", pose=E["pose"]["SIT"], flags=0, ttl_ms=250),
              at(1400, "JOINT_MOVE", mask=0x04, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0, 0, 1000, 0, 0, 0])],
             [want("ACK", (20, 45), cmd_id=0x13, result=R["OK"]),
              want("EVENT", (475, 525), event=ev_("MOTION_END"), reason=RS["DONE"], mask=0xDF, cmd_id=0x13, a=P["PREEN_LEFT"]),
              want("STATE", (550, 650), all_frames=True, posture=P["PREEN_LEFT"]),
              want("ACK", (700, 725), cmd_id=0x12, result=R["ERR_OUT_OF_ENVELOPE"], detail=1 << EV["CURRENT_OUTSIDE"]),
              want("ACK", (720, 745), cmd_id=0x13, result=R["OK"]),
              want("EVENT", (1175, 1225), event=ev_("MOTION_END"), reason=RS["DONE"], mask=0xDF, cmd_id=0x13, a=P["SIT"]),
              want("ACK", (1400, 1425), cmd_id=0x12, result=R["OK"])],
             [],
             "Rest to preen_left in one straight line (460 ms, N2 the slowest joint); JOINT_MOVE refused while outside; "
             "POSTURE SIT returns along the same line.")
    kt = knock_ms(limits)
    ek = 20 + int(round(kt["total"]))
    n1_cap = limits["safety"]["env_n1_max_cdeg"]
    scenario("scn_b_knock_profile", "rev B knock", "seated",
             [at(0, "LEASE", mask=0x1F, lease_ms=2000),
              at(20, "KNOCK", taps=1, ttl_ms=250),
              every(100, 100, ek - 90, "RENEW", mask=0x1F, ttl_ms=250),
              at(1000, "LEASE", mask=0x1F, lease_ms=2000),
              at(ek + 210, "SIM_INPUT", **sim(depth_floor_mm=65535)),
              at(ek + 260, "KNOCK", taps=1, ttl_ms=250)],
             [want("ACK", (20, 45), cmd_id=0x16, result=R["OK"]),
              want("EVENT", (ek - 15, ek + 65), event=ev_("MOTION_END"), reason=RS["DONE"], mask=0x1F, cmd_id=0x16, a=1),
              want("ACK", (ek + 260, ek + 285), cmd_id=0x16, result=R["ERR_NO_SURFACE"], detail=65535)],
             [count("STATE", (0, ek + 360), 0, **{"joint_pos_cdeg[0]": rng(n1_cap + 1, 32766)})],
             "Host build (the knock is bench-gated off in real firmware, rules.knock_enabled = 0, and runs in the host build): "
             "rest to the approach point %d ms, final %s deg of N1 at %d deg/s %d ms, press to N1 %s (the soft limit, past the "
             "simulated contact) %d ms, lift %d ms, back to rest %d ms. N1 never passes %s deg."
             % (kt["approach"], dg(limits["safety"]["knock_approach_cdeg"]), limits["safety"]["knock_approach_dps"], kt["final"],
                dg(n1_cap), kt["press"], kt["lift"], kt["back"], dg(n1_cap)))
    scenario("scn_b_slope_rule", "rev B slope", "standing",
             [at(0, "SIM_INPUT", **sim(pitch_err_cdeg=800)),
              at(1000, "SIM_INPUT", **sim(pitch_err_cdeg=650)),
              at(1100, "LEASE", mask=0xC0, lease_ms=2000),
              at(1120, "POSTURE", pose=E["pose"]["STAND"], flags=0, ttl_ms=250),
              at(1200, "SIM_INPUT", **sim()),
              at(1800, "POSTURE", pose=E["pose"]["STAND"], flags=0, ttl_ms=250),
              every(100, 1900, 2700, "RENEW", mask=0xC0, ttl_ms=250)],
             [want("EVENT", (0, 25), event=ev_("REFLEX"), reason=RS["SLOPE_MODE"], mask=0, a=800, b=0),
              want("EVENT", (495, 530), event=ev_("REFLEX"), reason=RS["SLOPE"], mask=0xC0, a=800, b=0),
              want("STATE", (600, 900), inhibit={"bits_set": 1 << B["inhibit"]["SLOPE"]}),
              want("ACK", (1120, 1145), cmd_id=0x13, result=R["ERR_INHIBIT"], detail=1 << B["inhibit"]["SLOPE"]),
              want("ACK", (1800, 1825), cmd_id=0x13, result=R["OK"])],
             [count("EVENT", (0, 1000), 1, event=ev_("REFLEX"), reason=RS["SLOPE"]),
              count("EVENT", (0, 3000), 0, event=ev_("REFLEX"), reason=RS["TILT"])],
             "8 deg: slope mode starts at the first reading (revision C), then after 500 ms the stop-and-sit rule fires. "
             "6.5 deg keeps STAND refused; 0 deg for 500 ms clears it (and slope mode).")
    scenario("scn_b_cliff_needs_two_readings", "rev B cliff timing", "standing",
             [at(0, "SIM_INPUT", **sim(cliff_mm=cliff_at(0, 131)))],
             [want("EVENT", (10, 35), event=ev_("REFLEX"), reason=RS["CLIFF"], mask=0xC0, a=0x01, b=131)],
             [count("EVENT", (0, 9), 0, event=ev_("REFLEX"))],
             "Readings every 10 ms; two consecutive readings beyond the trigger: the reflex can fire no sooner than 10 ms "
             "and no later than 20 ms plus a tick after the change.")
    scenario("scn_b_no_neck_gesture_during_emergency_stop", "rev B brake rule", "standing",
             [at(0, "LEASE", mask=0x9F, lease_ms=2000),
              at(20, "WHEEL_VELOCITY", v_mm_s=v_fwd, yaw_rate_cdps=0, flags=0, ttl_ms=250),
              every(100, 100, 1000, "WHEEL_VELOCITY", v_mm_s=v_fwd, yaw_rate_cdps=0, flags=0, ttl_ms=250),
              at(1000, "SIM_INPUT", **sim(cliff_mm=cliff_at(0, 131))),
              at(1035, "JOINT_MOVE", mask=0x04, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0, 0, 1000, 0, 0, 0]),
              at(1300, "JOINT_MOVE", mask=0x04, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0, 0, 1000, 0, 0, 0]),
              at(1800, "JOINT_MOVE", mask=0x04, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0, 0, 1000, 0, 0, 0])],
             [want("EVENT", (1010, 1035), event=ev_("MOTION_END"), reason=RS["CLIFF"], mask=0x80, cmd_id=0x15),
              want("ACK", (1035, 1060), cmd_id=0x12, result=R["ERR_BUSY"], detail=0x80),
              want("ACK", (1300, 1325), cmd_id=0x12, result=R["ERR_BUSY"], detail=0x80),
              want("ACK", (1800, 1825), cmd_id=0x12, result=R["OK"])],
             [],
             "Emergency braking from %d mm/s at %d mm/s2 lasts %d ms, then the %d mm back-off (standing, inside the retrace "
             "allowance the run built) at up to %d mm/s takes about 485 ms; the emergency stop lasts until the wheels are at "
             "rest after the back-off (about %d ms). A neck or head JOINT_MOVE in that time is refused (ERR_BUSY, detail "
             "WHEELS); at 1800 it is accepted." % (v_fwd, m["wheel_brake_mm_s2"], 1000 * v_fwd // m["wheel_brake_mm_s2"],
                                                   ru["backoff_stand_mm"], v_rev,
                                                   1025 + 1000 * v_fwd // m["wheel_brake_mm_s2"] + 485))
    scenario("scn_b_floor_lost_step_brake", "rev B floor confirmation", "standing",
             [at(0, "LEASE", mask=0xC0, lease_ms=2000),
              at(20, "WHEEL_VELOCITY", v_mm_s=v_conf, yaw_rate_cdps=0, flags=0, ttl_ms=250),
              every(100, 100, 900, "WHEEL_VELOCITY", v_mm_s=v_conf, yaw_rate_cdps=0, flags=0, ttl_ms=250),
              at(600, "SIM_INPUT", **sim(depth_floor_mm=65535))],
             [want("STATE", (550, 595), all_frames=True, wheel_v_mm_s=rng(v_conf - 5, v_conf)),
              want("STATE", (650, 700), all_frames=True, wheel_v_mm_s=rng(0, v_fwd)),
              want("ACK", (700, 725), cmd_id=0x15, result=R["OK_CLAMPED"], detail=1 << B["clamp_detail_wheels"]["SPEED"])],
             [],
             "Floor confirmation lost at %d mm/s: the spine brakes to %d mm/s at the brake rate at once (%d ms), not at the "
             "planned rate or with the planned-stop ramp; later frames asking %d are clamped."
             % (v_conf, v_fwd, 1000 * (v_conf - v_fwd) // m["wheel_brake_mm_s2"], v_conf))
    jerk = m["wheel_brake_mm_s2"] / (S["planned_stop_ramp_ms"] / 1000.0)        # mm/s3 while the deceleration ramps up
    t_stop = (2.0 * v_fwd / jerk) ** 0.5
    assert t_stop <= S["planned_stop_ramp_ms"] / 1000.0, "the planned stop now ends after the ramp: extend ps_v"
    ps_v = lambda s: v_fwd - jerk * s * s / 2.0
    ps_end = 1000 + int(round(1000 * t_stop))
    ps_ramp_mm = int(round(v_fwd * t_stop - jerk * t_stop ** 3 / 6.0))
    ps_a = int(round(v_fwd * v_fwd / (2.0 * acc) + v_fwd * ((1000 - 20) / 1000.0 - v_fwd / float(acc)) + ps_ramp_mm))
    scenario("scn_b_planned_stop_ramp", "rev B brake rule", "standing",
             [at(0, "LEASE", mask=0xC0, lease_ms=2000),
              at(20, "WHEEL_VELOCITY", v_mm_s=v_fwd, yaw_rate_cdps=0, flags=0, ttl_ms=250),
              every(100, 100, 900, "WHEEL_VELOCITY", v_mm_s=v_fwd, yaw_rate_cdps=0, flags=0, ttl_ms=250),
              at(1000, "HALT", mask=0x80)],
             [want("ACK", (1000, 1025), cmd_id=0x17, result=R["OK"]),
              want("STATE", (1085, 1115), all_frames=True, wheel_v_mm_s=rng(int(ps_v(0.115)) - 10, int(ps_v(0.085)) + 10)),
              want("EVENT", (ps_end - 5, ps_end + 45), event=ev_("MOTION_END"), reason=RS["HALTED"], mask=0x80, cmd_id=0x15,
                   a=rng(int(ps_a) - 15, int(ps_a) + 15))],
             [],
             "HALT is a planned stop: the deceleration ramps from 0 to %d mm/s2 over %d ms, so from %d mm/s the wheels stop "
             "%d ms later after about %d mm of ramp (a step stop would take %d ms); MOTION_END a is about %d mm."
             % (m["wheel_brake_mm_s2"], S["planned_stop_ramp_ms"], v_fwd, ps_end - 1000, ps_ramp_mm,
                1000 * v_fwd // m["wheel_brake_mm_s2"], ps_a))

    # ---------------------------------------------- revision C scenarios (protocol 2.1)
    tall_ms = int(round(abs(limits["poses"]["hips"]["tall_cdeg"] - limits["poses"]["hips"]["stand_cdeg"])
                        / (S["hip_pose_rate_cdps"] / 1000.0)))
    scenario("scn_c_wheels_refused_in_tall", "rev C travel poses", "standing",
             [at(0, "LEASE", mask=0xC0, lease_ms=2000),
              at(20, "POSTURE", pose=E["pose"]["TALL"], flags=0, ttl_ms=250),
              every(100, 100, 700, "RENEW", mask=0xC0, ttl_ms=250),
              at(20 + tall_ms + 120, "WHEEL_MOVE", distance_mm=100, turn_cdeg=0, speed_mm_s=100, yaw_rate_dps=30, flags=0, ttl_ms=250),
              at(20 + tall_ms + 140, "WHEEL_VELOCITY", v_mm_s=0, yaw_rate_cdps=3000, flags=0, ttl_ms=100)],
             [want("EVENT", (20 + tall_ms - 5, 20 + tall_ms + 60), event=ev_("MOTION_END"), reason=RS["DONE"], cmd_id=0x13,
                   a=P["TALL"]),
              want("ACK", (20 + tall_ms + 120, 20 + tall_ms + 145), cmd_id=0x14, result=R["ERR_POSTURE"], detail=P["TALL"]),
              want("ACK", (20 + tall_ms + 140, 20 + tall_ms + 165), cmd_id=0x15, result=R["ERR_POSTURE"], detail=P["TALL"])],
             [count("STATE", (0, 20 + tall_ms + 400), 0, wheel_v_mm_s=rng(1, 32767))],
             "Wheels move only standing: in TALL both wheel commands are refused with ERR_POSTURE (detail TALL); the brain "
             "lowers to STAND first (%d ms)." % tall_ms)
    fwd_end = 40 + int(round(wheel_move_ms(100, v_fwd, acc)))
    rev_t = fwd_end + 150
    rev_end = rev_t + 40 + int(round(wheel_move_ms(100, v_rev, acc)))
    scenario("scn_c_reverse_is_retrace", "rev C reverse rule", "standing",
             [at(0, "LEASE", mask=0xC0, lease_ms=2000),
              at(20, "WHEEL_VELOCITY", v_mm_s=-v_rev, yaw_rate_cdps=0, flags=0, ttl_ms=100),
              at(40, "WHEEL_MOVE", distance_mm=100, turn_cdeg=0, speed_mm_s=v_fwd, yaw_rate_dps=30, flags=0, ttl_ms=250),
              every(100, 140, fwd_end, "RENEW", mask=0x80, ttl_ms=250),
              at(rev_t, "WHEEL_MOVE", distance_mm=-150, turn_cdeg=0, speed_mm_s=v_rev, yaw_rate_dps=30, flags=0, ttl_ms=250),
              at(rev_t + 20, "WHEEL_MOVE", distance_mm=-100, turn_cdeg=1000, speed_mm_s=v_rev, yaw_rate_dps=30, flags=0, ttl_ms=250),
              at(rev_t + 40, "WHEEL_MOVE", distance_mm=-100, turn_cdeg=0, speed_mm_s=v_rev, yaw_rate_dps=30, flags=0, ttl_ms=250),
              every(100, rev_t + 140, rev_end + 100, "RENEW", mask=0x80, ttl_ms=250),
              every(1000, 1000, rev_end + 200, "LEASE", mask=0xC0, lease_ms=2000),
              at(rev_end + 300, "WHEEL_VELOCITY", v_mm_s=-v_rev, yaw_rate_cdps=0, flags=0, ttl_ms=100)],
             [want("ACK", (20, 45), cmd_id=0x15, result=R["ERR_REVERSE_NOT_RETRACE"], detail=0),
              want("ACK", (40, 65), cmd_id=0x14, result=R["OK"]),
              want("EVENT", (fwd_end - 15, fwd_end + 75), event=ev_("MOTION_END"), reason=RS["DONE"], mask=0x80, cmd_id=0x14,
                   a=rng(99, 101)),
              want("SIM_STATUS", (fwd_end + 80, rev_t - 10), all_frames=True, retrace_allowance_mm=rng(99, 101)),
              want("ACK", (rev_t, rev_t + 25), cmd_id=0x14, result=R["ERR_REVERSE_NOT_RETRACE"], detail=rng(99, 101)),
              want("ACK", (rev_t + 20, rev_t + 45), cmd_id=0x14, result=R["ERR_REVERSE_NOT_RETRACE"], detail=rng(99, 101)),
              want("ACK", (rev_t + 40, rev_t + 65), cmd_id=0x14, result=R["OK"]),
              want("EVENT", (rev_end - 15, rev_end + 75), event=ev_("MOTION_END"), reason=RS["DONE"], mask=0x80, cmd_id=0x14,
                   a=rng(-101, -98)),
              want("ACK", (rev_end + 300, rev_end + 325), cmd_id=0x15, result=R["ERR_REVERSE_NOT_RETRACE"], detail=rng(0, 2))],
             [],
             "No forward travel yet: any reverse is refused (allowance 0). After 100 mm straight forward the allowance is "
             "100 mm: 150 mm back, or 100 mm back with a turn, is refused (detail = allowance); 100 mm straight back at "
             "%d mm/s is accepted and uses it up." % v_rev)
    scenario("scn_c_arc_caps", "rev C arc rule", "standing",
             [at(0, "LEASE", mask=0xC0, lease_ms=2000),
              at(20, "WHEEL_VELOCITY", v_mm_s=100, yaw_rate_cdps=(ru["arc_yaw_dps"] + 10) * 100, flags=0, ttl_ms=100),
              at(40, "WHEEL_VELOCITY", v_mm_s=v_conf, yaw_rate_cdps=1000, flags=0, ttl_ms=100),
              at(60, "WHEEL_VELOCITY", v_mm_s=0, yaw_rate_cdps=(ru["arc_yaw_dps"] + 10) * 100, flags=0, ttl_ms=100),
              at(300, "HALT", mask=0x80)],
             [want("ACK", (20, 45), cmd_id=0x15, result=R["OK_CLAMPED"], detail=1 << B["clamp_detail_wheels"]["YAW_RATE"]),
              want("ACK", (40, 65), cmd_id=0x15, result=R["OK_CLAMPED"], detail=1 << B["clamp_detail_wheels"]["SPEED"]),
              want("ACK", (60, 85), cmd_id=0x15, result=R["OK"])],
             [],
             "An arc is capped at %d deg/s and the forward cap without the floor-confirmed boost (%d mm/s even with floor "
             "confirmed); turning on the spot keeps its own cap (%d deg/s), so %d deg/s is accepted there."
             % (ru["arc_yaw_dps"], ru["arc_wheel_speed_mm_s"], yaw_cap, ru["arc_yaw_dps"] + 10))
    sm_p = ru["slope_mode_on_cdeg"] + 50
    scenario("scn_c_slope_mode_caps", "rev C slope mode", "standing",
             [at(0, "SIM_INPUT", **sim(pitch_err_cdeg=sm_p)),
              at(100, "LEASE", mask=0xC0, lease_ms=2000),
              at(120, "WHEEL_VELOCITY", v_mm_s=v_fwd, yaw_rate_cdps=0, flags=0, ttl_ms=100),
              at(140, "POSTURE", pose=E["pose"]["TALL"], flags=0, ttl_ms=250),
              at(160, "WHEEL_VELOCITY", v_mm_s=0, yaw_rate_cdps=yaw_cap * 100, flags=0, ttl_ms=100),
              at(300, "HALT", mask=0x80),
              at(400, "SIM_INPUT", **sim())],
             [want("EVENT", (0, 25), event=ev_("REFLEX"), reason=RS["SLOPE_MODE"], mask=0, a=sm_p, b=0),
              want("STATE", (30, 100), all_frames=True, inhibit={"bits_set": 1 << B["inhibit"]["SLOPE_MODE"]}),
              want("SIM_STATUS", (30, 100), all_frames=True, flags={"bits_set": 1 << B["sim_status_flags"]["SLOPE_MODE"]}),
              want("ACK", (120, 145), cmd_id=0x15, result=R["OK_CLAMPED"], detail=1 << B["clamp_detail_wheels"]["SPEED"]),
              want("ACK", (140, 165), cmd_id=0x13, result=R["ERR_POSTURE"], detail=P["STAND"]),
              want("ACK", (160, 185), cmd_id=0x15, result=R["OK_CLAMPED"], detail=1 << B["clamp_detail_wheels"]["YAW_RATE"]),
              want("SIM_STATUS", (400 + ru["slope_mode_off_persist_ms"] + 50, 400 + ru["slope_mode_off_persist_ms"] + 150),
                   all_frames=True, flags=0)],
             [count("STATE", (125, 300), 0, wheel_v_mm_s=rng(ru["slope_mode_speed_mm_s"] + 1, 32767))],
             "Slope mode starts on the first reading of %s deg or more: forward cap %d mm/s, spin cap %d deg/s, TALL refused "
             "(ERR_POSTURE, detail = the posture). It ends %d ms after the slope falls under %s deg."
             % (dg(ru["slope_mode_on_cdeg"]), ru["slope_mode_speed_mm_s"], ru["slope_mode_spin_dps"],
                ru["slope_mode_off_persist_ms"], dg(ru["slope_mode_off_cdeg"])))
    tall_end = 20 + tall_ms
    scenario("scn_c_slope_mode_lowers_tall", "rev C slope mode", "standing",
             [at(0, "LEASE", mask=0xC0, lease_ms=2000),
              at(20, "POSTURE", pose=E["pose"]["TALL"], flags=0, ttl_ms=250),
              every(100, 100, tall_end - 40, "RENEW", mask=0xC0, ttl_ms=250),
              at(tall_end + 100, "SIM_INPUT", **sim(pitch_err_cdeg=sm_p))],
             [want("EVENT", (tall_end - 5, tall_end + 60), event=ev_("MOTION_END"), reason=RS["DONE"], cmd_id=0x13, a=P["TALL"]),
              want("EVENT", (tall_end + 100, tall_end + 125), event=ev_("REFLEX"), reason=RS["SLOPE_MODE"], mask=0xC0, a=sm_p, b=0),
              want("STATE", (tall_end + 150, tall_end + 100 + tall_ms - 50), posture=P["TRANSITION"]),
              want("STATE", (tall_end + 100 + tall_ms + 60, tall_end + 100 + tall_ms + 200), all_frames=True, posture=P["STAND"])],
             [count("EVENT", (0, tall_end + tall_ms + 400), 0, event=ev_("REFLEX"), reason=RS["SLOPE"])],
             "Slope mode starting in TALL lowers the robot to STAND (%d ms at the posture rate); it does not sit." % tall_ms)
    scenario("scn_c_side_cliff", "rev C six cliff sensors", "standing",
             [at(0, "SIM_INPUT", **sim(cliff_mm=cliff_at(B["cliff_sensors"]["SIDE_LEFT"], 131))),
              at(1500, "LEASE", mask=0x80, lease_ms=2000),
              at(1520, "WHEEL_VELOCITY", v_mm_s=0, yaw_rate_cdps=1000, flags=0, ttl_ms=100)],
             [want("EVENT", (10, 35), event=ev_("REFLEX"), reason=RS["CLIFF_SIDE"], mask=0xC0,
                   a=1 << B["cliff_sensors"]["SIDE_LEFT"], b=131),
              want("STATE", (40, 100), all_frames=True,
                   inhibit={"bits_set": (1 << B["inhibit"]["CLIFF_BOW"]) | (1 << B["inhibit"]["CLIFF_STERN"])}),
              want("ACK", (1520, 1545), cmd_id=0x15, result=R["ERR_INHIBIT"], detail=1 << B["inhibit"]["CLIFF_STERN"])],
             [count("EVENT", (0, 1000), 1, event=ev_("REFLEX"))],
             "A side-row trip raises CLIFF_BOW and CLIFF_STERN together (every wheel command is blocked: the wheels cannot "
             "move the robot sideways), reason CLIFF_SIDE.")
    st_ms = ru["cliff_stale_ms"]
    scenario("scn_c_stale_cliff_reading", "rev C six cliff sensors", "seated",
             [at(0, "SIM_INPUT", **sim(cliff_stale=1 << B["cliff_sensors"]["STERN_RIGHT"]))],
             # The stale time counts from the sensor's last fresh reading (spec cliff.stale_reading,
             # ref_codec.cliff_evaluate), which came up to one read period before the SIM_INPUT: the reflex comes
             # from st_ms - cliff_read_period_ms after it (integration lane, firmware SPEC_ISSUES C-9; was st_ms).
             [want("EVENT", (st_ms - ru["cliff_read_period_ms"], st_ms + 30), event=ev_("REFLEX"), reason=RS["NO_FLOOR"],
                   mask=0,
                   a=1 << B["cliff_sensors"]["STERN_RIGHT"], b=255),
              want("EVENT", (st_ms - ru["cliff_read_period_ms"] + ru["cliff_stale_fault_ms"] - 5,
                             st_ms + ru["cliff_stale_fault_ms"] + 40),
                   event=ev_("FAULT_RAISED"), reason=RS["FAULT"], a=B["faults"]["CLIFF_SENSOR"])],
             [],
             "A sensor whose reading does not refresh counts as giving no reading after %d ms (NO_FLOOR under the normal "
             "trigger); %d ms later the spine raises CLIFF_SENSOR." % (st_ms, ru["cliff_stale_fault_ms"]))
    h2_stall = jm[3]["stall_ms"]
    scenario("scn_c_stalled_joint", "rev C host build", "seated",
             [at(0, "SIM_INPUT", **sim(stalled=1 << B["joint_bits"]["H2"]))],
             [want("EVENT", (h2_stall - 5, h2_stall + 40), event=ev_("FAULT_RAISED"), reason=RS["FAULT"],
                   a=B["faults"]["SERVO_STALL"], b=3)],
             [],
             "SIM_INPUT stalled: H2's simulated servo reports its cap with a frozen position; after stall_ms (%d ms) R4 makes "
             "it limp (fault SERVO_STALL, b = the joint)." % h2_stall)
    k_fin = 20 + int(kt["approach"])
    scenario("scn_c_sim_status_knock_cap", "rev C knock", "seated",
             [at(0, "LEASE", mask=0x1F, lease_ms=2000),
              at(20, "KNOCK", taps=1, ttl_ms=250),
              every(100, 100, ek - 90, "RENEW", mask=0x1F, ttl_ms=250),
              at(1000, "LEASE", mask=0x1F, lease_ms=2000)],
             [want("SIM_STATUS", (40, k_fin - 30), all_frames=True, **{"torque_cap_permille[0]": jm[0]["torque_cap_permille"]}),
              want("SIM_STATUS", (k_fin + 30, k_fin + int(kt["final"]) - 30), all_frames=True,
                   **{"torque_cap_permille[0]": limits["safety"]["knock_n1_torque_permille"]}),
              want("EVENT", (ek - 15, ek + 65), event=ev_("MOTION_END"), reason=RS["DONE"], mask=0x1F, cmd_id=0x16, a=1)],
             [],
             "SIM_STATUS shows the N1 torque cap: the normal cap on the approach, knock_n1_torque_permille (%d) on the "
             "final approach." % limits["safety"]["knock_n1_torque_permille"])
    scenario("scn_c_old_brain_hello", "rev C versions", "host_start",
             [at(0, "HELLO", proto_major=2, proto_minor=0),
              at(400, "HELLO", proto_major=2, proto_minor=0),
              at(700, "HELLO", proto_major=rc.PROTO_MAJOR, proto_minor=rc.PROTO_MINOR)],
             [want("ACK", (0, 25), cmd_id=0x01, result=R["ERR_STATE"], detail=0),
              want("HELLO_ACK", (400, 425), result=R["ERR_VERSION"], proto_major=rc.PROTO_MAJOR, proto_minor=rc.PROTO_MINOR),
              want("HELLO_ACK", (700, 725), result=R["OK"], proto_major=rc.PROTO_MAJOR, proto_minor=rc.PROTO_MINOR)],
             [count("STATE", (0, 695), 0)],
             "A 2.0 brain is refused (ERR_VERSION): the link stays down and no telemetry flows until a 2.1 HELLO.")

    # ---------------------------------------------- 9. version rule, checksums, wheel checks, cliff (revision C)
    for (bm, bn, alive) in ((rc.PROTO_MAJOR, rc.PROTO_MINOR, True), (2, 0, True), (1, 0, True), (3, 0, True),
                            (rc.PROTO_MAJOR, rc.PROTO_MINOR + 1, True), (rc.PROTO_MAJOR, rc.PROTO_MINOR, False), (2, 0, False)):
        add({"name": "version_brain_%d_%d%s" % (bm, bn, "" if alive else "_line_low"), "kind": "version", "brain": [bm, bn],
             "alive": alive, "expect_result": rc.spine_hello_result(bm, bn, alive),
             "note": "The spine's answer to HELLO %d.%d%s." % (bm, bn, "" if alive else " with the brain-alive line low")})
    ack_ok = {"result": 0, "proto_major": rc.PROTO_MAJOR, "proto_minor": rc.PROTO_MINOR, "fw_major": 0, "fw_minor": 1, "fw_patch": 0,
              "build_flags": 0, "body_type": glide, "identity_status": 0, "body_hw_rev": 1, "body_serial": [0] * 8,
              "limits_crc32": crc_glide, "uptime_ms": 1000, "reset_reason": 0, "limits_ext_crc32": ext_glide}
    for name, over, cut, note in (
            ("ok", {}, None, "Both checksums equal the brain's: motion allowed."),
            ("old_spine_2_0", {}, rc.HELLO_ACK_V20_SIZE, "27 bytes: a 2.0 spine. The brain stops HELLO and heartbeats and refuses to run."),
            ("refused_version", {"result": E["result"]["ERR_VERSION"]}, None, "ERR_VERSION: the link stays down."),
            ("limits_mismatch", {"limits_crc32": crc_glide ^ 1}, None, "limits_crc32 differs: no motion lease (PROTOCOL.md 9.3)."),
            ("limits_ext_mismatch", {"limits_ext_crc32": ext_glide ^ 1}, None,
             "Only limits_ext_crc32 differs: no motion lease (PROTOCOL.md 9.5).")):
        pl = rc.encode_payload("HELLO_ACK", dict(ack_ok, **over))
        if cut:
            pl = pl[:cut]
        add({"name": "version_hello_ack_%s" % name, "kind": "version", "hello_ack_payload_hex": _hex(pl), "body_type": glide,
             "expect_verdict": rc.brain_hello_ack_verdict(pl, limits, glide), "note": note})
    for bname in ("glide", "none"):
        bt = limits["body_types"][bname]
        add({"name": "checksum_%s" % bname, "kind": "checksum", "body_type": bt, "limits_crc32": rc.limits_crc32(limits, bt),
             "limits_ext_crc32": rc.limits_ext_crc32(limits, bt),
             "note": "limits_crc32 over %d bytes; limits_ext_crc32 over those bytes and %d i32 values."
                     % (len(rc.limits_blob(limits, bt)), limits["limits_ext"]["count"])})
    stand, tall, sitp = E["posture"]["STAND"], E["posture"]["TALL"], E["posture"]["SIT"]
    inh = B["inhibit"]

    def wheel(name, command, fields, state, note):
        full = {"flags": 0, "ttl_ms": 100}
        full.update(fields)
        rc.encode(command, dict(full, seq=0))
        st = {"inhibit": 0, "posture": stand, "slope_mode": False, "floor_confirmed": False, "allowance_mm": 0}
        st.update(state)
        res, det, caps = rc.wheel_command_check(limits, command, full, st)
        add({"name": "wheel_" + name, "kind": "wheel_check", "command": command, "fields": full, "state": st,
             "expect_result": res, "expect_detail": det, "caps": caps, "note": note})
        return res, det, caps

    WM = lambda d, turn, v, y: {"distance_mm": d, "turn_cdeg": turn, "speed_mm_s": v, "yaw_rate_dps": y}
    WV = lambda v, y: {"v_mm_s": v, "yaw_rate_cdps": y}
    assert wheel("forward_level", "WHEEL_MOVE", WM(300, 0, v_fwd, yaw_cap), {}, "Forward at the level cap.")[0] == "OK"
    assert wheel("forward_over_level_cap", "WHEEL_MOVE", WM(300, 0, v_conf, yaw_cap), {},
                 "Floor not confirmed: the floor-confirmed speed is clamped to the level cap.")[1] == 1
    assert wheel("forward_confirmed", "WHEEL_MOVE", WM(300, 0, v_conf, yaw_cap), {"floor_confirmed": True},
                 "Floor confirmed: the higher cap.")[0] == "OK"
    assert wheel("tall_refused", "WHEEL_MOVE", WM(300, 0, v_fwd, yaw_cap), {"posture": tall},
                 "TALL: ERR_POSTURE (check C9), detail TALL.")[:2] == ("ERR_POSTURE", tall)
    assert wheel("sit_refused", "WHEEL_VELOCITY", WV(0, 1000), {"posture": sitp}, "SIT: ERR_POSTURE.")[0] == "ERR_POSTURE"
    assert wheel("velocity_tall_refused", "WHEEL_VELOCITY", WV(100, 0), {"posture": tall}, "TALL: ERR_POSTURE.")[0] == "ERR_POSTURE"
    assert wheel("reverse_no_allowance", "WHEEL_MOVE", WM(-50, 0, v_rev, 30), {},
                 "No allowance: ERR_REVERSE_NOT_RETRACE, detail 0.")[:2] == ("ERR_REVERSE_NOT_RETRACE", 0)
    assert wheel("reverse_within_allowance", "WHEEL_MOVE", WM(-80, 0, v_rev, 30), {"allowance_mm": 80},
                 "Straight back 80 mm with 80 mm of allowance: accepted at the reverse cap.")[0] == "OK"
    assert wheel("reverse_past_allowance", "WHEEL_MOVE", WM(-81, 0, v_rev, 30), {"allowance_mm": 80},
                 "81 mm back with 80 mm of allowance: refused, detail 80.")[:2] == ("ERR_REVERSE_NOT_RETRACE", 80)
    assert wheel("reverse_with_turn", "WHEEL_MOVE", WM(-50, 100, v_rev, 30), {"allowance_mm": 200},
                 "A turn before a reverse is not a retrace: refused.")[0] == "ERR_REVERSE_NOT_RETRACE"
    assert wheel("reverse_velocity_arc", "WHEEL_VELOCITY", WV(-v_rev, 100), {"allowance_mm": 200},
                 "Reversing arc: refused.")[0] == "ERR_REVERSE_NOT_RETRACE"
    assert wheel("reverse_velocity_straight", "WHEEL_VELOCITY", WV(-v_rev, 0), {"allowance_mm": 200},
                 "Straight reverse with an allowance: accepted; the spine stops it at the end of the allowance "
                 "(RETRACE_LIMIT).")[0] == "OK"
    r_, d_, c_ = wheel("arc_yaw_clamped", "WHEEL_VELOCITY", WV(100, (ru["arc_yaw_dps"] + 1) * 100), {},
                       "Arc: turn rate above the arc cap is clamped (YAW_RATE).")
    assert (r_, d_, c_["yaw_dps"]) == ("OK_CLAMPED", 2, ru["arc_yaw_dps"])
    r_, d_, c_ = wheel("arc_no_boost", "WHEEL_VELOCITY", WV(v_conf, 100), {"floor_confirmed": True},
                       "Arc with floor confirmed: no boost, speed clamped to the level cap.")
    assert (r_, d_, c_["speed_mm_s"]) == ("OK_CLAMPED", 1, ru["arc_wheel_speed_mm_s"])
    assert wheel("spin_level_cap", "WHEEL_VELOCITY", WV(0, yaw_cap * 100), {}, "Turn on the spot at its cap.")[0] == "OK"
    assert wheel("slope_mode_speed", "WHEEL_MOVE", WM(300, 0, v_fwd, 30), {"slope_mode": True, "floor_confirmed": True},
                 "Slope mode: forward cap and no boost.")[2]["speed_mm_s"] == ru["slope_mode_speed_mm_s"]
    assert wheel("slope_mode_spin", "WHEEL_VELOCITY", WV(0, yaw_cap * 100), {"slope_mode": True},
                 "Slope mode: spin clamped to the slope-mode cap.")[1] == 2
    assert wheel("cliff_bow_blocks_forward", "WHEEL_MOVE", WM(100, 0, 100, 30), {"inhibit": 1 << inh["CLIFF_BOW"]},
                 "CLIFF_BOW blocks forward (check C8).")[:2] == ("ERR_INHIBIT", 1 << inh["CLIFF_BOW"])
    assert wheel("cliff_stern_blocks_spin", "WHEEL_VELOCITY", WV(0, 1000), {"inhibit": 1 << inh["CLIFF_STERN"]},
                 "CLIFF_STERN blocks any turn.")[0] == "ERR_INHIBIT"
    assert wheel("slope_mode_bit_blocks_nothing", "WHEEL_MOVE", WM(100, 0, 100, 30), {"inhibit": 1 << inh["SLOPE_MODE"],
                                                                                   "slope_mode": True},
                 "Inhibit bit SLOPE_MODE is a status flag: it never blocks through ERR_INHIBIT.")[0] == "OK"
    assert wheel("inhibit_before_posture", "WHEEL_MOVE", WM(100, 0, 100, 30), {"inhibit": 1 << inh["CLIFF_BOW"], "posture": tall},
                 "C8 comes before C9: ERR_INHIBIT, not ERR_POSTURE.")[0] == "ERR_INHIBIT"

    rows = [("seated", sitp), ("standing", stand), ("tall", tall)]

    def cliff(name, posture, mm, stale, note):
        got = rc.cliff_evaluate(limits, posture, mm, stale)
        add({"name": "cliff_" + name, "kind": "cliff", "posture": posture, "cliff_mm": list(mm), "stale_ms": list(stale),
             "expect": got, "note": note})
        return got

    z6 = [0] * n_cliff
    for pname, pc in rows:
        for i, row in enumerate(rc.CLIFF_ROWS):
            trig = rc.cliff_trigger_dmm(limits, row, pc)
            at_mm = trig // 10
            g = cliff("%s_%s_at_trigger" % (pname, list(B["cliff_sensors"])[i].lower()), pc,
                      [at_mm if k == i else 0 for k in range(n_cliff)], z6,
                      "%s, %s sensor at %d mm (trigger %s mm): no trip." % (pname, row, at_mm, trig / 10.0))
            assert g["sensors"] == 0 or trig % 10, (pname, i)
            g = cliff("%s_%s_past_trigger" % (pname, list(B["cliff_sensors"])[i].lower()), pc,
                      [at_mm + 1 if k == i else 0 for k in range(n_cliff)], z6,
                      "%s, %s sensor 1 mm further: trip." % (pname, row))
            assert g["sensors"] == 1 << i
    g = cliff("side_sets_both_rows", stand, [0, 0, 0, 0, 131, 0], z6, "A side trip raises CLIFF_BOW and CLIFF_STERN, reason CLIFF_SIDE.")
    assert g["reason"] == "CLIFF_SIDE" and g["inhibit"] == (1 << inh["CLIFF_BOW"]) | (1 << inh["CLIFF_STERN"])
    g = cliff("side_no_reading", stand, [0, 0, 0, 0, 0, 255], z6, "A side sensor with no reading: NO_FLOOR.")
    assert g["reason"] == "NO_FLOOR"
    g = cliff("stale_counts_as_no_reading", stand, z6, [0, 0, 0, st_ms, 0, 0],
              "Stale for %d ms: counts as no reading (NO_FLOOR), no fault yet." % st_ms)
    assert g["reason"] == "NO_FLOOR" and not g["fault"]
    g = cliff("stale_just_fresh", stand, z6, [0, 0, 0, st_ms - 1, 0, 0], "Stale for %d ms: still counts." % (st_ms - 1))
    assert g["sensors"] == 0
    g = cliff("stale_fault", stand, z6, [0, 0, 0, st_ms + ru["cliff_stale_fault_ms"], 0, 0],
              "Stale for %d ms: CLIFF_SENSOR fault due." % (st_ms + ru["cliff_stale_fault_ms"]))
    assert g["fault"]

    kinds = {}
    for v in vectors:
        kinds[v["kind"]] = kinds.get(v["kind"], 0) + 1
    covered = sorted(set(v["message"] for v in vectors if v["kind"] == "frame"))
    assert covered == sorted(rc.MESSAGES_BY_NAME), "every message needs a frame vector"
    return {
        "about": "Golden vectors for the Risha brain-to-spine link, generated by gen_vectors.py from messages.json and "
                 "limits.json with ref_codec.py. Do not edit by hand.",
        "protocol": dict(rc.CATALOGUE["protocol"]),
        "format": {
            "frame": "encode(message, fields) == hex and decode(hex) == (message, fields); fields includes seq",
            "range": "decode(hex) == (message, fields); the spine answers ACK expect_result with detail expect_detail",
            "error": "decode(hex, direction) fails with the frame-level error code in 'error'",
            "stream": "feed 'chunks' in order to a fresh FrameReader(direction); the results equal 'expect'; "
                      "'pending' bytes remain buffered",
            "hex": "lower-case hexadecimal, wire order, including the 0x00 delimiter where the frame has one",
            "envelope": "envelope_violation(point_cdeg) == violation; with 'command': check C14 gives expect_result and "
                        "expect_detail for current_cdeg, ends_cdeg, jumper (PROTOCOL.md 8.12)",
            "identity": "HELLO_ACK reports 'expect' for the identity memory image_hex (null = no answer) and the BODY_PRESENT "
                        "pin 'present' (PROTOCOL.md 17.1)",
            "version": "spine_hello_result(brain, alive) == expect_result, or brain_hello_ack_verdict(hello_ack_payload_hex) == "
                       "expect_verdict (PROTOCOL.md 5.3)",
            "checksum": "limits_crc32 and limits_ext_crc32 for body_type (PROTOCOL.md 9.3, 9.5)",
            "wheel_check": "checks C8, C9, C9a and the caps on command/fields in state give expect_result, expect_detail and "
                           "caps (PROTOCOL.md 7.3)",
            "cliff": "cliff_evaluate(posture, cliff_mm, stale_ms) == expect (PROTOCOL.md 13.5)",
            "scenario": "host-build behaviour script (PROTOCOL.md 16.1): from 'setup', send 'steps' at their times; the spine's "
                        "frames contain the 'expect' items in order inside their windows; 'counts' items occur exactly 'count' "
                        "times in their windows",
        },
        "scenario_setups": dict(SETUPS, standing=SETUPS["standing"] % standing_wait_ms(limits)),
        "scenario_rules": SCENARIO_RULES,
        "error_codes": list(rc.ERROR_CODES),
        "counts": dict(kinds, total=len(vectors)),
        "vectors": vectors,
    }


def render(doc):
    # one vector per line keeps the file small and diffs readable
    head = dict(doc)
    vecs = head.pop("vectors")
    text = json.dumps(head, indent=1)
    assert text.endswith("\n}")
    lines = ",\n".join("  " + json.dumps(v, separators=(", ", ": ")) for v in vecs)
    return text[:-2] + ',\n "vectors": [\n' + lines + "\n ]\n}\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--limits", default=LIMITS)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    with open(a.limits) as f:
        limits = json.load(f)
    text = render(build(limits))
    json.loads(text)
    if a.check:
        try:
            with open(a.out) as f:
                same = f.read() == text
        except OSError:
            same = False
        print("vectors.json is %s" % ("up to date" if same else "OUT OF DATE"))
        return 0 if same else 1
    with open(a.out, "w") as f:
        f.write(text)
    doc = json.loads(text)
    print("wrote %s: %d vectors %s" % (a.out, doc["counts"]["total"],
                                       ", ".join("%s %d" % (k, v) for k, v in sorted(doc["counts"].items()) if k != "total")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
