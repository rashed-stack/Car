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

  scenario  A behaviour script for the host build (PROTOCOL.md section 16.1).
          Run from the named "setup"; send "steps" at their times (ms after
          the setup ends); the frames the spine sends must contain the
          "expect" items in order, each inside its window, and every "counts"
          item exactly that many times. Checked here for form only: this
          package has no controller to run them on.
"""
import argparse
import json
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
    "seated": "Host build, --body glide, no jumper. BOOT over; the client sent 0x00 and HELLO (2.0), got HELLO_ACK OK, then "
              "sent SIM_INPUT with the values of vector sim_input_defaults and got ACK OK. Posture SIT, MOTOR_ENABLE low, no "
              "lease, no motion, neck at rest. at_ms 0 is when that ACK arrives.",
    "standing": "As 'seated', then LEASE 0xC0 2000 ms, POSTURE STAND ttl 250 with RENEW 0xC0 ttl 250 every 100 ms until "
                "MOTION_END (DONE, a = STAND), then HALT 0xFF (no motion, so it only revokes the leases). at_ms 0 is when the "
                "HALT's ACK arrives. The idle rule sits the robot 20 s after the STAND ended; every scenario ends sooner.",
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
    jm = limits["joints"]
    sit_hip = limits["poses"]["hips"]["sit_cdeg"]
    rest = limits["poses"]["neck_rest_cdeg"]

    frame("hello_v2_0", "HELLO", {"seq": 1, "proto_major": rc.PROTO_MAJOR, "proto_minor": rc.PROTO_MINOR},
          "The worked example in PROTOCOL.md section 3.6.")
    frame("hello_v1_0_old_brain", "HELLO", {"seq": 1, "proto_major": 1, "proto_minor": 0},
          "A protocol 1.0 brain. A 2.x spine answers HELLO_ACK with result ERR_VERSION and the link stays down.")
    frame("heartbeat", "HEARTBEAT", {"seq": 2})
    frame("get_status", "GET_STATUS", {"seq": 3})
    frame("get_joint_limits_h1", "GET_JOINT_LIMITS", {"seq": 4, "joint": 2})
    frame("get_motion_limits", "GET_MOTION_LIMITS", {"seq": 5})
    frame("get_safety_limits", "GET_SAFETY_LIMITS", {"seq": 5})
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
          {"seq": 18, "distance_mm": 300, "turn_cdeg": 0, "speed_mm_s": 200, "yaw_rate_dps": 60, "flags": 0, "ttl_ms": 250})
    frame("wheel_move_turn_right_90_back_100", "WHEEL_MOVE",
          {"seq": 19, "distance_mm": -100, "turn_cdeg": -9000, "speed_mm_s": 100, "yaw_rate_dps": 45, "flags": 0, "ttl_ms": 200})
    frame("wheel_velocity_forward_turning", "WHEEL_VELOCITY",
          {"seq": 20, "v_mm_s": 150, "yaw_rate_cdps": -3000, "flags": 1, "ttl_ms": 100},
          "flags = DOCK_APPROACH.")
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
          {"seq": 29, "inputs": 0, "cliff_mm": [0, 0, 0, 0], "depth_floor_mm": rc.CONSTANTS["sim_default_depth_floor_mm"],
           "battery_mV": rc.CONSTANTS["sim_default_battery_mV"], "battery_pct": rc.CONSTANTS["sim_default_battery_pct"],
           "servo_temp_C": rc.CONSTANTS["sim_default_servo_temp_C"], "pitch_err_cdeg": 0, "roll_err_cdeg": 0},
          "The values the host build starts with.")
    frame("sim_input_bow_left_cliff", "SIM_INPUT",
          {"seq": 30, "inputs": 0, "cliff_mm": [131, 0, 0, 0], "depth_floor_mm": 1000, "battery_mV": 11800, "battery_pct": 76,
           "servo_temp_C": 30, "pitch_err_cdeg": 0, "roll_err_cdeg": 0},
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
           "limits_crc32": crc_glide, "uptime_ms": 2345, "reset_reason": 0},
          "limits_crc32 is the real checksum of limits.json for the Glide body (PROTOCOL.md section 9.3).")
    frame("hello_ack_unknown_body_host_build", "HELLO_ACK",
          {"seq": 1, "result": 0, "proto_major": rc.PROTO_MAJOR, "proto_minor": rc.PROTO_MINOR,
           "fw_major": 0, "fw_minor": 1, "fw_patch": 0, "build_flags": 0x05,
           "body_type": 255, "identity_status": E["identity_status"]["BAD_CHECKSUM"], "body_hw_rev": 0,
           "body_serial": [0] * 8, "limits_crc32": crc_none, "uptime_ms": 100, "reset_reason": E["reset_reason"]["HOST_BUILD"]},
          "Identity chip with a bad checksum: body_type 255, MOTOR_ENABLE stays low. limits_crc32 is the checksum with the hip joints absent.")
    frame("hello_ack_err_version", "HELLO_ACK",
          {"seq": 9, "result": E["result"]["ERR_VERSION"], "proto_major": rc.PROTO_MAJOR, "proto_minor": rc.PROTO_MINOR,
           "fw_major": 0, "fw_minor": 1, "fw_patch": 0, "build_flags": 0,
           "body_type": wade, "identity_status": 0, "body_hw_rev": 1, "body_serial": [1, 2, 3, 4, 5, 6, 7, 8],
           "limits_crc32": crc_none, "uptime_ms": 4000000000, "reset_reason": 1})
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
           "wheel_v_mm_s": 198, "wheel_yaw_cdps": -15, "odom_x_mm": 1234, "odom_y_mm": -56, "odom_heading_cdeg": -320,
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
           "cliff_mm": [24, 25, 24, 23], "depth_floor_mm": 420, "io": (1 << 9) | (1 << 10) | (1 << 11) | (1 << 12) | (1 << 13) | (1 << 14),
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
           "limits_crc32": crc_glide, "uptime_ms": 2345, "reset_reason": 0},
          "Answer to hello_v1_0_old_brain: major versions differ, the link stays down.")
    state_slope = {"seq": 3, "t_ms": 200000, "state": E["state"]["MOVING"], "posture": E["posture"]["TRANSITION"],
                   "inhibit": 1 << B["inhibit"]["SLOPE"], "faults": 0, "active_mask": 0xC0, "lease_mask": 0,
                   "joint_pos_cdeg": list(rest) + [500, 500], "wheel_v_mm_s": 0, "wheel_yaw_cdps": 0, "odom_x_mm": 10,
                   "odom_y_mm": 0, "odom_heading_cdeg": 0, "pitch_cdeg": 1500, "roll_cdeg": 0, "hb_age_ms": 20}
    frame("state_slope_sitting", "STATE", state_slope, "Slope rule fired: inhibit bit SLOPE (15), reflex sit running.")
    st3 = dict(status_seated)
    st3.update({"seq": 31, "state": E["state"]["BOOT"], "inhibit": 1 << B["inhibit"]["BOOTING"], "body_type": 0,
                "identity_status": E["identity_status"]["NOT_PRESENT"], "battery_pct": 255})
    frame("status_boot", "STATUS", st3, "STATUS in BOOT: inhibit bit BOOTING is bit 16 in protocol 2.0 (inhibit is u32).")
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

    m = limits["motion"]
    bad_range("range_lease_too_long", "LEASE", {"seq": 60, "mask": 0x80, "lease_ms": m["lease_max_ms"] + 1},
              "The brain can never raise a limit: a lease one millisecond over the maximum is refused, not shortened.")
    bad_range("range_lease_empty_mask", "LEASE", {"seq": 61, "mask": 0, "lease_ms": 1000}, "Empty resource mask.")
    bad_range("range_ttl_over_250", "WHEEL_VELOCITY", {"seq": 62, "v_mm_s": 100, "yaw_rate_cdps": 0, "flags": 0,
                                                       "ttl_ms": m["intent_ttl_max_ms"] + 1},
              "Intent time-to-live over the maximum.")
    bad_range("range_ttl_zero", "POSTURE", {"seq": 63, "pose": 1, "flags": 0, "ttl_ms": 0}, "Intent time-to-live of zero.")
    bad_range("range_wheel_move_too_far", "WHEEL_MOVE",
              {"seq": 64, "distance_mm": m["travel_per_command_mm"] + 1, "turn_cdeg": 0, "speed_mm_s": 200, "yaw_rate_dps": 60,
               "flags": 0, "ttl_ms": 250}, "Distance over the travel cap per command.")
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
               "flags": 0, "ttl_ms": 250}, "Turn rate one degree per second over the revision B yaw cap (65 deg/s).")
    bad_range("range_wheel_velocity_yaw_over_cap", "WHEEL_VELOCITY",
              {"seq": 75, "v_mm_s": 0, "yaw_rate_cdps": m["yaw_rate_dps"] * 100 + 1, "flags": 0, "ttl_ms": 100},
              "Turn rate 0.01 deg/s over the revision B yaw cap.")
    bad_range("range_wheel_move_speed_over_confirmed_cap", "WHEEL_MOVE",
              {"seq": 76, "distance_mm": 300, "turn_cdeg": 0, "speed_mm_s": m["wheel_speed_fwd_confirmed_mm_s"] + 1,
               "yaw_rate_dps": 30, "flags": 0, "ttl_ms": 250}, "Speed 1 mm/s over the revision B floor-confirmed cap (250 mm/s).")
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
    env_point("env_n2_under_min", [n1r, S["env_n2_min_cdeg"] - 1, 0, 0, 0], "N2 0.01 deg under 10 deg: N2_RANGE.")
    env_point("env_n2_over_max", [n1r, S["env_n2_max_cdeg"] + 1, 0, 0, 0], "N2 0.01 deg over 60 deg: N2_RANGE.")
    env_point("env_sum_at_max", [S["env_n1_n2_sum_max_cdeg"] - S["env_n2_max_cdeg"], S["env_n2_max_cdeg"], 0, 0, 0],
              "N1 + N2 exactly 110 deg: inside.")
    env_point("env_sum_over_max", [S["env_n1_n2_sum_max_cdeg"] - S["env_n2_max_cdeg"] + 1, S["env_n2_max_cdeg"], 0, 0, 0],
              "N1 + N2 = 110.01 deg: N1_N2_SUM.")
    env_point("env_h1_max_h2_at_coupled_limit", [n1r, n2r, S["env_h1_max_cdeg"], 340, 0],
              "H1 148 deg: highest H2 = 33 - 148/5 = 3.40 deg. H2 3.40: inside.")
    env_point("env_h1_max_h2_over_coupled_limit", [n1r, n2r, S["env_h1_max_cdeg"], 341, 0], "H2 3.41 deg: H2_HIGH.")
    env_point("env_h3_max_h2_at_coupled_limit", [n1r, n2r, 0, 2400, S["env_h3_max_cdeg"]],
              "H3 18 deg: highest H2 = 33 - 18/2 = 24.00 deg. H2 24.00: inside.")
    env_point("env_h3_max_h2_over_coupled_limit", [n1r, n2r, 0, 2401, S["env_h3_max_cdeg"]], "H2 24.01: H2_HIGH.")
    env_point("env_negative_h1_h3", [n1r, n2r, -10000, 800, -1000],
              "H1 -100, H3 -10: highest H2 = 33 - 20 - 5 = 8.00 deg. Absolute values are used. Inside.")
    env_point("env_negative_h1_h3_over", [n1r, n2r, -10000, 801, -1000], "As above with H2 8.01: H2_HIGH.")
    env_point("env_integer_rounding_h1_1", [n1r, n2r, 1, 3300, 0],
              "H1 0.01 deg: 1000 x 3300 > 3300000 - 200 x 1, so H2 33.00 is outside (H2_HIGH). A controller that rounds the "
              "limit to whole cdeg first gets this wrong; use the integer test of section 8.12 exactly.")
    env_point("env_integer_rounding_h1_1_inside", [n1r, n2r, 1, 3299, 0], "H1 0.01 deg, H2 32.99 deg: inside.")
    env_point("env_h2_at_min", [n1r, n2r, 0, S["env_h2_min_cdeg"], 0], "H2 at -28 deg: inside.")
    env_point("env_h2_under_min", [n1r, n2r, 0, S["env_h2_min_cdeg"] - 1, 0], "H2 -28.01 deg: H2_LOW.")
    env_point("env_h3_over_max", [n1r, n2r, 0, 0, S["env_h3_max_cdeg"] + 1], "H3 18.01 deg: H3_RANGE (and H2 0 is still under its limit).")
    env_point("env_h1_under_min", [n1r, n2r, S["env_h1_min_cdeg"] - 1, 0, 0], "H1 -148.01 deg: H1_RANGE.")
    env_point("env_several_bits", [7000, 6100, 0, 3300, 1800], "N2_RANGE, N1_N2_SUM and H2_HIGH together: detail carries every bit.")

    zero6 = [0] * 6
    env_cmd("env_cmd_look_inside", r5, r5, {"mask": 0x1C, "target_cdeg": [0, 0, 4500, -1000, 0, 0]}, "A look to the left: accepted.")
    r, d = env_cmd("env_cmd_n2_outside", r5, r5, {"mask": 0x02, "target_cdeg": [0, 8000, 0, 0, 0, 0]},
                   "N2 80 deg is inside the soft range (-43 to 88) but outside the envelope (10 to 60): refused.")
    assert (r, d) == ("ERR_OUT_OF_ENVELOPE", 1 << EV["N2_RANGE"])
    r, d = env_cmd("env_cmd_h2_coupled", r5, r5, {"mask": 0x0C, "target_cdeg": [0, 0, 9000, 2000, 0, 0]},
                   "H1 90 deg allows H2 up to 15 deg; 20 deg is refused.")
    assert r == "ERR_OUT_OF_ENVELOPE"
    r, d = env_cmd("env_cmd_clamp_then_inside", r5, r5, {"mask": 0x04, "target_cdeg": [0, 0, 16000, 0, 0, 0]},
                   "H1 160 deg is clamped to the soft limit 148 first (clamp bit 2); the clamped point is inside: OK_CLAMPED.")
    assert (r, d) == ("OK_CLAMPED", 1 << 2)
    r, d = env_cmd("env_cmd_clamp_then_outside", r5, r5, {"mask": 0x0C, "target_cdeg": [0, 0, 16000, 1000, 0, 0]},
                   "H1 160 deg clamps to 148, which allows H2 only up to 3.40 deg: 10 deg is refused (no clamping into the envelope).")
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
                   "N2 60.01 and N1 + N2 110.01: detail N2_RANGE | N1_N2_SUM.")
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
    defaults = {"inputs": 0, "cliff_mm": [0, 0, 0, 0], "depth_floor_mm": rc.CONSTANTS["sim_default_depth_floor_mm"],
                "battery_mV": rc.CONSTANTS["sim_default_battery_mV"], "battery_pct": rc.CONSTANTS["sim_default_battery_pct"],
                "servo_temp_C": rc.CONSTANTS["sim_default_servo_temp_C"], "pitch_err_cdeg": 0, "roll_err_cdeg": 0}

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
    scenario("scn_i3_posture_change_leaves_odometry", "I-3", "seated",
             [at(0, "LEASE", mask=0xC0, lease_ms=2000),
              at(20, "POSTURE", pose=E["pose"]["STAND"], flags=0, ttl_ms=250),
              every(100, 100, 800, "RENEW", mask=0xC0, ttl_ms=250),
              at(1000, "LEASE", mask=0xC0, lease_ms=2000),
              at(1020, "WHEEL_MOVE", distance_mm=400, turn_cdeg=0, speed_mm_s=200, yaw_rate_dps=60, flags=0, ttl_ms=250),
              every(100, 1100, 3500, "RENEW", mask=0x80, ttl_ms=250),
              at(2500, "LEASE", mask=0xC0, lease_ms=2000)],
             [want("EVENT", (815, 880), event=ev_("MOTION_END"), reason=RS["DONE"], cmd_id=0x13, a=P["STAND"]),
              want("STATE", (900, 1000), all_frames=True, odom_x_mm=0, odom_y_mm=0),
              want("EVENT", (3340, 3430), event=ev_("MOTION_END"), reason=RS["DONE"], mask=0x80, cmd_id=0x14, a=rng(399, 401),
                   b=rng(-10, 10)),
              want("STATE", (3450, 3550), all_frames=True, odom_x_mm=rng(399, 401), odom_y_mm=rng(-1, 1))],
             [],
             "The wheel compensation during sit and stand keeps the tyre contact in place and is not odometry: STAND leaves "
             "odometry at 0; a 400 mm move then reads 400 mm.")
    scenario("scn_i4_travel_cap_never_exceeded", "I-4", "standing",
             [at(0, "LEASE", mask=0xC0, lease_ms=2000),
              every(1000, 1000, 5000, "LEASE", mask=0xC0, lease_ms=2000),
              at(20, "WHEEL_VELOCITY", v_mm_s=200, yaw_rate_cdps=0, flags=0, ttl_ms=250),
              every(100, 100, 5200, "WHEEL_VELOCITY", v_mm_s=200, yaw_rate_cdps=0, flags=0, ttl_ms=250)],
             [want("EVENT", (5300, 5450), event=ev_("MOTION_END"), reason=RS["TRAVEL_CAP"], mask=0x80, cmd_id=0x15, a=rng(990, 1000))],
             [count("STATE", (0, 6000), 0, odom_x_mm=rng(1001, 2147483647))],
             "The run plans its stop at the planned slowing rate (wheel_accel_mm_s2) so that the body comes to rest at or "
             "before travel_per_command_mm; MOTION_END a is measured at rest. Frames during the planned stop refresh the "
             "intent but do not raise the speed.")
    scenario("scn_i5_cliff_while_seated", "I-5", "seated",
             [at(0, "SIM_INPUT", **sim(cliff_mm=[131, 0, 0, 0]))],
             [want("ACK", (0, 25), cmd_id=0x70, result=R["OK"]),
              want("EVENT", (10, 35), event=ev_("REFLEX"), reason=RS["CLIFF"], mask=0, a=0x01, b=131)],
             [count("EVENT", (0, 1000), 1, event=ev_("REFLEX"))],
             "A REFLEX is sent in the tick a row's inhibit bit sets, whatever the posture; mask 0 when nothing was stopped.")
    scenario("scn_i5_both_rows_one_tick", "I-5", "standing",
             [at(0, "SIM_INPUT", **sim(cliff_mm=[131, 0, 131, 0]))],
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

    scenario("scn_b_envelope_refusals", "rev B envelope", "seated",
             [at(0, "LEASE", mask=0x1F, lease_ms=2000),
              at(20, "JOINT_MOVE", mask=0x02, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0, 8000, 0, 0, 0, 0]),
              at(40, "JOINT_MOVE", mask=0x0C, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0, 0, 9000, 2000, 0, 0]),
              at(60, "JOINT_MOVE", mask=0x0C, flags=0, duration_ms=300, ttl_ms=250, target_cdeg=[0, 0, 9000, 1500, 0, 0]),
              every(100, 160, 360, "RENEW", mask=0x0C, ttl_ms=250)],
             [want("ACK", (20, 45), cmd_id=0x12, result=R["ERR_OUT_OF_ENVELOPE"], detail=1 << EV["N2_RANGE"]),
              want("ACK", (40, 65), cmd_id=0x12, result=R["ERR_OUT_OF_ENVELOPE"], detail=1 << EV["H2_HIGH"]),
              want("ACK", (60, 85), cmd_id=0x12, result=R["OK"]),
              want("EVENT", (355, 400), event=ev_("MOTION_END"), reason=RS["DONE"], mask=0x0C, cmd_id=0x12)],
             [count("EVENT", (0, 1000), 0, event=ev_("MOTION_END"), reason=RS["OUT_OF_ENVELOPE"])],
             "N2 80 deg refused; H1 90 with H2 20 refused (limit 15); H1 90 with H2 15 accepted and its straight path stays inside.")
    scenario("scn_b_envelope_guard_stops_two_motions", "rev B envelope", "seated",
             [at(0, "LEASE", mask=0x1C, lease_ms=2000),
              at(20, "JOINT_MOVE", mask=0x08, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0, 0, 0, 3000, 0, 0]),
              at(300, "JOINT_MOVE", mask=0x08, flags=0, duration_ms=2000, ttl_ms=250, target_cdeg=[0, 0, 0, 0, 0, 0]),
              at(320, "JOINT_MOVE", mask=0x04, flags=0, duration_ms=300, ttl_ms=250, target_cdeg=[0, 0, 9000, 0, 0, 0]),
              every(100, 400, 900, "RENEW", mask=0x1C, ttl_ms=250)],
             [want("EVENT", (140, 180), event=ev_("MOTION_END"), reason=RS["DONE"], mask=0x08, cmd_id=0x12),
              want("ACK", (300, 325), cmd_id=0x12, result=R["OK"]),
              want("ACK", (320, 345), cmd_id=0x12, result=R["OK"]),
              want("EVENT", (370, 430), event=ev_("MOTION_END"), reason=RS["OUT_OF_ENVELOPE"], mask=0x08, cmd_id=0x12),
              want("EVENT", (370, 430), event=ev_("MOTION_END"), reason=RS["OUT_OF_ENVELOPE"], mask=0x04, cmd_id=0x12)],
             [count("STATE", (450, 1000), 0, **{"joint_pos_cdeg[2]": rng(8000, 32766)})],
             "H2 sinks slowly from 30 deg while H1 turns fast to 90 deg. Both end points are inside, but about 70 ms after H1 "
             "starts the next commanded point would break the H2 limit: both motions end (OUT_OF_ENVELOPE) and the joints hold.")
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
    scenario("scn_b_knock_profile", "rev B knock", "seated",
             [at(0, "LEASE", mask=0x1F, lease_ms=2000),
              at(20, "KNOCK", taps=1, ttl_ms=250),
              every(100, 100, 1700, "RENEW", mask=0x1F, ttl_ms=250),
              at(1800, "SIM_INPUT", **sim(depth_floor_mm=65535)),
              at(1850, "KNOCK", taps=1, ttl_ms=250)],
             [want("ACK", (20, 45), cmd_id=0x16, result=R["OK"]),
              want("EVENT", (1630, 1710), event=ev_("MOTION_END"), reason=RS["DONE"], mask=0x1F, cmd_id=0x16, a=1),
              want("ACK", (1850, 1875), cmd_id=0x16, result=R["ERR_NO_SURFACE"], detail=65535)],
             [count("STATE", (0, 2000), 0, **{"joint_pos_cdeg[0]": rng(7301, 32766)})],
             "Host build: rest to the approach point 545 ms, final 4 deg of N1 at 10 deg/s 400 ms, press to N1 73 (the soft "
             "limit, 1 deg past the simulated contact) 100 ms, lift 35 ms, back to rest 545 ms. N1 never passes 73 deg.")
    scenario("scn_b_slope_rule", "rev B slope", "standing",
             [at(0, "SIM_INPUT", **sim(pitch_err_cdeg=800)),
              at(1000, "SIM_INPUT", **sim(pitch_err_cdeg=650)),
              at(1100, "LEASE", mask=0xC0, lease_ms=2000),
              at(1120, "POSTURE", pose=E["pose"]["STAND"], flags=0, ttl_ms=250),
              at(1200, "SIM_INPUT", **sim()),
              at(1800, "POSTURE", pose=E["pose"]["STAND"], flags=0, ttl_ms=250),
              every(100, 1900, 2700, "RENEW", mask=0xC0, ttl_ms=250)],
             [want("EVENT", (495, 530), event=ev_("REFLEX"), reason=RS["SLOPE"], mask=0xC0, a=800, b=0),
              want("STATE", (600, 900), inhibit={"bits_set": 1 << B["inhibit"]["SLOPE"]}),
              want("ACK", (1120, 1145), cmd_id=0x13, result=R["ERR_INHIBIT"], detail=1 << B["inhibit"]["SLOPE"]),
              want("ACK", (1800, 1825), cmd_id=0x13, result=R["OK"])],
             [count("EVENT", (0, 1000), 1, event=ev_("REFLEX"), reason=RS["SLOPE"]),
              count("EVENT", (0, 3000), 0, event=ev_("REFLEX"), reason=RS["TILT"])],
             "8 deg for 500 ms: stop and sit. 6.5 deg keeps STAND refused; 0 deg for 500 ms clears it.")
    scenario("scn_b_cliff_needs_two_readings", "rev B cliff timing", "standing",
             [at(0, "SIM_INPUT", **sim(cliff_mm=[131, 0, 0, 0]))],
             [want("EVENT", (10, 35), event=ev_("REFLEX"), reason=RS["CLIFF"], mask=0xC0, a=0x01, b=131)],
             [count("EVENT", (0, 9), 0, event=ev_("REFLEX"))],
             "Readings every 10 ms; two consecutive readings beyond the trigger: the reflex can fire no sooner than 10 ms "
             "and no later than 20 ms plus a tick after the change.")
    scenario("scn_b_no_neck_gesture_during_emergency_stop", "rev B brake rule", "standing",
             [at(0, "LEASE", mask=0x9F, lease_ms=2000),
              at(20, "WHEEL_VELOCITY", v_mm_s=200, yaw_rate_cdps=0, flags=0, ttl_ms=250),
              every(100, 100, 1000, "WHEEL_VELOCITY", v_mm_s=200, yaw_rate_cdps=0, flags=0, ttl_ms=250),
              at(1000, "SIM_INPUT", **sim(cliff_mm=[131, 0, 0, 0])),
              at(1035, "JOINT_MOVE", mask=0x04, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0, 0, 1000, 0, 0, 0]),
              at(1300, "JOINT_MOVE", mask=0x04, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0, 0, 1000, 0, 0, 0]),
              at(1800, "JOINT_MOVE", mask=0x04, flags=0, duration_ms=0, ttl_ms=250, target_cdeg=[0, 0, 1000, 0, 0, 0])],
             [want("EVENT", (1010, 1035), event=ev_("MOTION_END"), reason=RS["CLIFF"], mask=0x80, cmd_id=0x15),
              want("ACK", (1035, 1060), cmd_id=0x12, result=R["ERR_BUSY"], detail=0x80),
              want("ACK", (1300, 1325), cmd_id=0x12, result=R["ERR_BUSY"], detail=0x80),
              want("ACK", (1800, 1825), cmd_id=0x12, result=R["OK"])],
             [],
             "Emergency braking from 200 mm/s at 2000 mm/s2 lasts 100 ms, then the 20 mm back-off at up to 50 mm/s takes "
             "about 485 ms; the emergency stop lasts until the wheels are at rest after the back-off (about 1610 ms). A neck "
             "or head JOINT_MOVE in that time is refused (ERR_BUSY, detail WHEELS); at 1800 it is accepted.")
    scenario("scn_b_floor_lost_step_brake", "rev B floor confirmation", "standing",
             [at(0, "LEASE", mask=0xC0, lease_ms=2000),
              at(20, "WHEEL_VELOCITY", v_mm_s=250, yaw_rate_cdps=0, flags=0, ttl_ms=250),
              every(100, 100, 900, "WHEEL_VELOCITY", v_mm_s=250, yaw_rate_cdps=0, flags=0, ttl_ms=250),
              at(600, "SIM_INPUT", **sim(depth_floor_mm=65535))],
             [want("STATE", (550, 595), all_frames=True, wheel_v_mm_s=rng(245, 250)),
              want("STATE", (650, 700), all_frames=True, wheel_v_mm_s=rng(0, 200)),
              want("ACK", (700, 725), cmd_id=0x15, result=R["OK_CLAMPED"], detail=1 << B["clamp_detail_wheels"]["SPEED"])],
             [],
             "Floor confirmation lost at 250 mm/s: the spine brakes to 200 mm/s at the brake rate at once (25 ms), not at the "
             "planned rate or with the planned-stop ramp; later frames asking 250 are clamped.")
    scenario("scn_b_planned_stop_ramp", "rev B brake rule", "standing",
             [at(0, "LEASE", mask=0xC0, lease_ms=2000),
              at(20, "WHEEL_VELOCITY", v_mm_s=200, yaw_rate_cdps=0, flags=0, ttl_ms=250),
              every(100, 100, 900, "WHEEL_VELOCITY", v_mm_s=200, yaw_rate_cdps=0, flags=0, ttl_ms=250),
              at(1000, "HALT", mask=0x80)],
             [want("ACK", (1000, 1025), cmd_id=0x17, result=R["OK"]),
              want("STATE", (1085, 1115), all_frames=True, wheel_v_mm_s=rng(120, 190)),
              want("EVENT", (1195, 1245), event=ev_("MOTION_END"), reason=RS["HALTED"], mask=0x80, cmd_id=0x15, a=rng(175, 205))],
             [],
             "HALT is a planned stop: the deceleration ramps from 0 to 2000 mm/s2 over 200 ms, so from 200 mm/s the wheels stop "
             "200 ms later after about 27 mm (a step stop would take 100 ms and 10 mm).")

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
            "scenario": "host-build behaviour script (PROTOCOL.md 16.1): from 'setup', send 'steps' at their times; the spine's "
                        "frames contain the 'expect' items in order inside their windows; 'counts' items occur exactly 'count' "
                        "times in their windows",
        },
        "scenario_setups": SETUPS,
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
