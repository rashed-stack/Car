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
"""
import argparse
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ref_codec as rc  # noqa: E402

OUT = os.path.join(HERE, "vectors.json")
LIMITS = os.path.join(HERE, "limits.json")


def _hex(b):
    return bytes(b).hex()


def build(limits):
    vectors = []
    names = set()
    E = rc.ENUMS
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

    frame("hello_v1_0", "HELLO", {"seq": 1, "proto_major": rc.PROTO_MAJOR, "proto_minor": rc.PROTO_MINOR},
          "The worked example in PROTOCOL.md section 3.6.")
    frame("heartbeat", "HEARTBEAT", {"seq": 2})
    frame("get_status", "GET_STATUS", {"seq": 3})
    frame("get_joint_limits_h1", "GET_JOINT_LIMITS", {"seq": 4, "joint": 2})
    frame("get_motion_limits", "GET_MOTION_LIMITS", {"seq": 5})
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
    for i, pose in enumerate(("SIT", "STAND", "TALL", "TUCK")):
        frame("posture_" + pose.lower(), "POSTURE", {"seq": 13 + i, "pose": E["pose"][pose], "flags": 0, "ttl_ms": 250})
    frame("posture_stand_leave_dock", "POSTURE", {"seq": 17, "pose": E["pose"]["STAND"], "flags": 2, "ttl_ms": 250},
          "flags = LEAVE_DOCK.")
    frame("wheel_move_forward_300", "WHEEL_MOVE",
          {"seq": 18, "distance_mm": 300, "turn_cdeg": 0, "speed_mm_s": 200, "yaw_rate_dps": 90, "flags": 0, "ttl_ms": 250})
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
              {"seq": 64, "distance_mm": m["travel_per_command_mm"] + 1, "turn_cdeg": 0, "speed_mm_s": 200, "yaw_rate_dps": 90,
               "flags": 0, "ttl_ms": 250}, "Distance over the travel cap per command.")
    bad_range("range_wheel_velocity_reverse_too_fast", "WHEEL_VELOCITY",
              {"seq": 65, "v_mm_s": -(m["wheel_speed_rev_mm_s"] + 1), "yaw_rate_cdps": 0, "flags": 0, "ttl_ms": 100},
              "Reverse speed beyond the field range.")
    bad_range("range_knock_6_taps", "KNOCK", {"seq": 66, "taps": m["knock_taps_max"] + 1, "ttl_ms": 250}, "Too many taps.")
    bad_range("range_posture_unknown_pose", "POSTURE", {"seq": 67, "pose": 4, "flags": 0, "ttl_ms": 250}, "Pose value not in the enum.")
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
        },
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
