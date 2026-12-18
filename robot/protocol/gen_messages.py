#!/usr/bin/env python3
"""Generate messages.json, the machine-readable message catalogue.

The catalogue is written here as Python data so that every range tied to a
limit (lease length, intent time-to-live, wheel speed, travel per command and
so on) is read from limits.json, which is itself generated from spec.json.
Both implementations generate or check their code against messages.json.

Usage:
    python3 gen_messages.py            # writes messages.json
    python3 gen_messages.py --check    # exit 1 if messages.json is out of date
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIMITS = os.path.join(HERE, "limits.json")
OUT = os.path.join(HERE, "messages.json")

PROTO_MAJOR = 2
PROTO_MINOR = 1
# Oldest minor the spine accepts in HELLO (same major). Protocol 2.1 changed existing payloads (HELLO_ACK, SENSORS,
# SIM_INPUT) to carry revision C, so a 2.0 brain is refused with ERR_VERSION; see PROTOCOL.md section 5.1.
PROTO_MINOR_MIN = 1
# Host-build telemetry ids start here (SIM_STATUS); real firmware never sends an id in this range.
HOST_ID_FIRST = 0xF0
DEFAULT_TCP_PORT = 27182
MAX_PAYLOAD = 120

TYPE_RANGE = {
    "u8": (0, 255), "i8": (-128, 127),
    "u16": (0, 65535), "i16": (-32768, 32767),
    "u32": (0, 4294967295), "i32": (-2147483648, 2147483647),
}
TYPE_SIZE = {"u8": 1, "i8": 1, "u16": 2, "i16": 2, "u32": 4, "i32": 4}


def F(name, typ, meaning, unit="", scale=1, rng=None, enum=None, bits=None, count=None, max_len=None):
    """One payload field. rng is in raw wire units, inclusive."""
    f = {"name": name, "type": typ}
    if count is not None:
        f["count"] = count
    if max_len is not None:
        f["max_len"] = max_len
    f["unit"] = unit
    f["scale"] = scale
    if typ == "text":
        f["range"] = None
    else:
        f["range"] = list(rng if rng is not None else TYPE_RANGE[typ])
    if enum:
        f["enum"] = enum
    if bits:
        f["bitfield"] = bits
    f["meaning"] = meaning
    return f


# SAFETY_LIMITS payload: (name, type, unit, scale, count, meaning). Order and names equal limits.json "safety".
SAFETY_FIELDS = [
    ("env_n1_min_cdeg", "i16", "deg", 0.01, None, "Envelope: lowest N1."),
    ("env_n1_max_cdeg", "i16", "deg", 0.01, None, "Envelope: highest N1."),
    ("env_n2_min_cdeg", "i16", "deg", 0.01, None, "Envelope: lowest N2."),
    ("env_n2_max_cdeg", "i16", "deg", 0.01, None, "Envelope: highest N2."),
    ("env_n1_n2_sum_max_cdeg", "i16", "deg", 0.01, None, "Envelope: highest N1 + N2."),
    ("env_h1_min_cdeg", "i16", "deg", 0.01, None, "Envelope: lowest H1."),
    ("env_h1_max_cdeg", "i16", "deg", 0.01, None, "Envelope: highest H1."),
    ("env_h2_min_cdeg", "i16", "deg", 0.01, None, "Envelope: lowest H2."),
    ("env_h2_max_base_cdeg", "i16", "deg", 0.01, None, "Envelope: highest H2 with the head straight and level."),
    ("env_h2_per_abs_h1_permille", "u16", "", 0.001, None, "Envelope: highest H2 falls by this times abs(H1)."),
    ("env_h2_per_abs_h3_permille", "u16", "", 0.001, None, "Envelope: highest H2 falls by this times abs(H3)."),
    ("env_h3_min_cdeg", "i16", "deg", 0.01, None, "Envelope: lowest H3."),
    ("env_h3_max_cdeg", "i16", "deg", 0.01, None, "Envelope: highest H3."),
    ("hip_pose_rate_cdps", "u16", "deg/s", 0.01, None, "Hip rate of commanded sit, stand and tall."),
    ("hip_reflex_sit_dps", "u8", "deg/s", 1, None, "Hip rate of every reflex sit (not slowed at thermal step SLOW)."),
    ("sit_stand_ms", "u16", "ms", 1, None, "Commanded sit to stand time."),
    ("cliff_sample_period_ms", "u8", "ms", 1, None, "Each cliff sensor is read once per this period."),
    ("cliff_confirm_readings", "u8", "", 1, None, "Consecutive readings beyond the trigger (or with no reading) that confirm a cliff."),
    ("cliff_reaction_ms", "u8", "ms", 1, None, "Longest time from the confirming reading to the start of braking."),
    ("cliff_edge_to_brake_ms", "u8", "ms", 1, None, "Worst-case time from the edge to braking that the edge margins assume."),
    ("floor_frames", "u8", "", 1, None, "Consecutive depth frames that must show flat floor to confirm it."),
    ("floor_frame_age_max_ms", "u8", "ms", 1, None, "Oldest depth frame that may count."),
    ("floor_tolerance_mm", "u8", "mm", 1, None, "Each zone within the smaller of this and the fraction below of the expected range."),
    ("floor_tolerance_permille", "u8", "", 0.001, None, "Each zone within this fraction of the expected range."),
    ("floor_bow_agree_mm", "u8", "mm", 1, None, "The two bow zones must agree with the bow cliff sensors within this."),
    ("slope_stop_cdeg", "u16", "deg", 0.01, None, "Floor slope above this for slope_persist_ms: stop and sit."),
    ("slope_clear_cdeg", "u16", "deg", 0.01, None, "Travel and standing stay refused until the slope is under this."),
    ("slope_persist_ms", "u16", "ms", 1, None, "Time the slope must persist to trigger, and to clear."),
    ("planned_stop_ramp_ms", "u16", "ms", 1, None, "A planned stop ramps the deceleration up to the brake cap over this time."),
    ("knock_approach_dps", "u8", "deg/s", 1, None, "Highest N1 speed on the knock's final approach and press."),
    ("knock_approach_cdeg", "u16", "deg", 0.01, None, "N1 travel of the final approach (the last 10 mm of the tip)."),
    ("knock_press_cdeg", "u16", "deg", 0.01, None, "Most N1 travel past first contact."),
    ("knock_contact_lag_cdeg", "u16", "deg", 0.01, None, "N1 lag behind its command that counts as first contact."),
    ("knock_n1_torque_permille", "u16", "", 0.001, None, "N1 torque cap during the final approach and press, as thousandths of stall."),
    ("knock_surface_min_mm", "u16", "mm", 1, None, "A surface must be confirmed at least this far ahead of the bow."),
    ("knock_reach_tolerance_mm", "u8", "mm", 1, None, "The surface must be within this of the knock pose's reach."),
    ("knock_held_force_dN", "u8", "N", 0.1, None, "Held tip force limit (for the force-plate test; bounded by the N1 cap)."),
    ("knock_impact_force_dN", "u8", "N", 0.1, None, "Impact tip force limit (for the force-plate test; bounded by the approach speed)."),
    ("pose_rest_cdeg", "i16", "deg", 0.01, 5, "Rest pose N1, N2, H1, H2, H3: start and end of every spine-owned neck sequence."),
    ("pose_tuck_cdeg", "i16", "deg", 0.01, 5, "TUCK pose N1, N2, H1, H2, H3."),
    ("pose_preen_left_cdeg", "i16", "deg", 0.01, 5, "PREEN_LEFT pose N1, N2, H1, H2, H3."),
    ("pose_preen_right_cdeg", "i16", "deg", 0.01, 5, "PREEN_RIGHT pose N1, N2, H1, H2, H3."),
    ("pose_knock_cdeg", "i16", "deg", 0.01, 5, "KNOCK pose N1, N2, H1, H2, H3 (nominal contact)."),
]


def build(lim):
    m = lim["motion"]
    link = lim["link"]
    nj = len(lim["joints"])
    ttl_max = m["intent_ttl_max_ms"]
    lease_max = m["lease_max_ms"]
    travel = m["travel_per_command_mm"]
    v_fast = m["wheel_speed_fwd_confirmed_mm_s"]
    v_rev = m["wheel_speed_rev_mm_s"]
    yaw = m["yaw_rate_dps"]
    rules = lim["rules"]
    ext = lim["limits_ext"]
    n_cliff = rules["cliff_sensor_count"]
    # SIM_STATUS goes out every second loop tick (10 ms at 200 Hz): fast enough for the tests to see a 20 ms cliff reaction.
    sim_status_period = 2 * link["loop_period_ms"]

    enums = {
        "state": {
            "BOOT": 0, "SAFE_SIT": 1, "READY": 2, "MOVING": 3, "HELD": 4, "DOCKED": 5, "FAULT": 6, "ESTOP": 7,
        },
        "posture": {
            "SIT": 0, "STAND": 1, "TALL": 2, "TUCK": 3, "TRANSITION": 4, "UNKNOWN": 5, "PREEN_LEFT": 6, "PREEN_RIGHT": 7,
        },
        # pose values equal the posture values they lead to; 4 and 5 are not poses (POSTURE refuses them, ERR_RANGE)
        "pose": {"SIT": 0, "STAND": 1, "TALL": 2, "TUCK": 3, "PREEN_LEFT": 6, "PREEN_RIGHT": 7},
        "body_type": dict((k.upper(), v) for k, v in lim["body_types"].items()),
        "identity_status": {"OK": 0, "NOT_PRESENT": 1, "READ_ERROR": 2, "BAD_CHECKSUM": 3, "UNKNOWN_TYPE": 4},
        "reset_reason": {"POWER_ON": 0, "WATCHDOG": 1, "BROWN_OUT": 2, "SOFTWARE": 3, "HOST_BUILD": 4},
        "result": {
            "OK": 0x00, "OK_CLAMPED": 0x01,
            "ERR_NO_LINK": 0x10, "ERR_VERSION": 0x11, "ERR_RANGE": 0x12, "ERR_STATE": 0x13,
            "ERR_INHIBIT": 0x14, "ERR_NO_LEASE": 0x15, "ERR_BUSY": 0x16, "ERR_UNSUPPORTED_BODY": 0x17,
            "ERR_DEV_ONLY": 0x18, "ERR_FAULT_ACTIVE": 0x19, "ERR_POSTURE": 0x1A, "ERR_NO_SURFACE": 0x1B,
            "ERR_BAD_LENGTH": 0x1C, "ERR_UNKNOWN_ID": 0x1D, "ERR_INTERNAL": 0x1E, "ERR_OUT_OF_ENVELOPE": 0x1F,
            "ERR_REVERSE_NOT_RETRACE": 0x20,
        },
        "event": {
            "MOTION_END": 1, "REFLEX": 2, "FAULT_RAISED": 3, "FAULT_CLEARED": 4,
            "STATE_CHANGE": 5, "THERMAL_STEP": 6, "BATTERY_STEP": 7, "LINK_LOST": 8,
        },
        "reason": {
            "NONE": 0, "DONE": 1, "SUPERSEDED": 2, "INTENT_EXPIRED": 3, "LEASE_EXPIRED": 4, "HALTED": 5,
            "STOPPED": 6, "LINK_LOST": 7, "CLIFF": 8, "NO_FLOOR": 9, "BUMPER": 10, "TILT": 11, "HELD": 12,
            "BACK_TOUCH": 13, "HATCH": 14, "TRAVEL_CAP": 15, "FAULT": 16, "BATTERY": 17, "THERMAL": 18,
            "ESTOP": 19, "IDLE": 20, "BRAIN_ALIVE_LINE": 21, "SLOPE": 22, "OUT_OF_ENVELOPE": 23,
            "CLIFF_SIDE": 24, "RETRACE_LIMIT": 25, "SLOPE_MODE": 26,
        },
        "thermal_step": {"NORMAL": 0, "SLOW": 1, "SIT": 2, "CUT": 3},
        "battery_step": {"NORMAL": 0, "LOW": 1, "CRITICAL": 2},
        "light_pattern": {
            "OFF": 0, "SOLID": 1, "LEVEL_BAR": 2, "TRAVEL": 3, "FILL": 4, "RIPPLE": 5,
            "FLICKER": 6, "BLINK": 7, "PULSE": 8, "REAR_BAR": 9, "SLOW_PULSE": 10,
        },
        "light_colour": {"TEAL": 0, "WHITE": 1, "AMBER": 2, "VIOLET": 3},
        "log_level": {"DEBUG": 0, "INFO": 1, "WARN": 2, "ERROR": 3},
        "stop_kind": {"NONE": 0, "EMERGENCY": 1, "PLANNED": 2, "SLOWING": 3, "POWER_CUT": 4},
    }
    bitfields = {
        "resource_mask": {
            "N1": 0, "N2": 1, "H1": 2, "H2": 3, "H3": 4, "T1": 5, "HIPS": 6, "WHEELS": 7,
        },
        "joint_mask": {"N1": 0, "N2": 1, "H1": 2, "H2": 3, "H3": 4, "T1": 5},
        "joint_move_flags": {"WORLD_HOLD": 0},
        "motion_flags": {"DOCK_APPROACH": 0, "LEAVE_DOCK": 1},
        "inhibit": {
            "NO_LINK": 0, "BODY_UNKNOWN": 1, "BATTERY_LOW": 2, "ON_PAD": 3, "CLIFF_BOW": 4, "CLIFF_STERN": 5,
            "BUMPER": 6, "TILT": 7, "BACK_TOUCH": 8, "HATCH_OPEN": 9, "THERMAL_SLOW": 10, "THERMAL_SIT": 11,
            "HELD": 12, "FAULT": 13, "ESTOP": 14, "SLOPE": 15, "BOOTING": 16, "SLOPE_MODE": 17,
        },
        "faults": {
            "STOP_BUTTON": 0, "SERVO_OVERTEMP": 1, "SERVO_STALL": 2, "SERVO_BUS": 3, "WHEEL_BUS": 4, "IMU": 5,
            "CLIFF_SENSOR": 6, "BATTERY_CRITICAL": 7, "BODY_CHANGED": 8, "SELF_TEST": 9, "INTERNAL": 10,
        },
        "io": {
            "BUMPER_LEFT": 0, "BUMPER_RIGHT": 1, "TOUCH_BACK": 2, "GRIP_LEFT": 3, "GRIP_RIGHT": 4,
            "HATCH_OPEN": 5, "STOP_BUTTON": 6, "DOCK_POWER": 7, "CHARGING": 8, "FLOOR_CONFIRMED": 9,
            "BRAIN_ALIVE_LINE": 10, "MOTOR_ENABLE": 11, "NECK_RAIL_ON": 12, "SMALL_SERVO_RAIL_ON": 13,
            "BODY_PRESENT": 14, "DEV_JUMPER": 15,
        },
        "build_flags": {"DEV_BUILD": 0, "DEV_JUMPER": 1, "HOST_BUILD": 2},
        "clamp_detail_wheels": {"SPEED": 0, "YAW_RATE": 1},
        "clamp_detail_joints": {"N1": 0, "N2": 1, "H1": 2, "H2": 3, "H3": 4, "T1": 5, "DURATION": 8},
        "clamp_detail_hips": {"LEFT": 0, "RIGHT": 1, "DURATION": 8},
        "envelope_violation": {
            "N1_RANGE": 0, "N2_RANGE": 1, "N1_N2_SUM": 2, "H1_RANGE": 3, "H2_LOW": 4, "H2_HIGH": 5, "H3_RANGE": 6,
            "CURRENT_OUTSIDE": 8,
        },
        "cliff_sensors": {"BOW_LEFT": 0, "BOW_RIGHT": 1, "STERN_LEFT": 2, "STERN_RIGHT": 3, "SIDE_LEFT": 4, "SIDE_RIGHT": 5},
        "joint_bits": {"N1": 0, "N2": 1, "H1": 2, "H2": 3, "H3": 4, "T1": 5, "HL": 6, "HR": 7},
        "sim_status_flags": {"SLOPE_MODE": 0, "RETRACE_ACTIVE": 1, "BACKOFF": 2, "WHEEL_HOLD": 3, "SETTLE": 4},
        "bumpers": {"LEFT": 0, "RIGHT": 1},
        "held_cause": {"LOW_ACCELERATION": 0, "WHEEL_LOAD_GONE": 1, "GRIP_LEFT": 2, "GRIP_RIGHT": 3},
        "sim_inputs": {
            "BUMPER_LEFT": 0, "BUMPER_RIGHT": 1, "TOUCH_BACK": 2, "GRIP_LEFT": 3, "GRIP_RIGHT": 4, "HATCH_OPEN": 5,
            "STOP_BUTTON": 6, "DOCK_POWER": 7, "LOW_ACCELERATION": 8, "WHEEL_LOAD_GONE": 9, "BRAIN_ALIVE_LOW": 10,
            "BODY_REMOVED": 11, "SERVO_BUS_SILENT": 12, "WHEEL_BUS_SILENT": 13,
        },
    }
    fault_all = (1 << len(bitfields["faults"])) - 1
    if len(bitfields["cliff_sensors"]) != n_cliff:
        raise SystemExit("bitfield cliff_sensors has %d sensors; limits.json rules.cliff_sensor_count is %d"
                         % (len(bitfields["cliff_sensors"]), n_cliff))
    cliff_all = (1 << n_cliff) - 1
    flags_all = (1 << len(bitfields["sim_status_flags"])) - 1
    ttl = lambda: F("ttl_ms", "u8", "Intent time-to-live. The motion this command starts stops unless a RENEW (or, for "
                    "WHEEL_VELOCITY, another WHEEL_VELOCITY) arrives within this time.", "ms", 1, (1, ttl_max))
    mflags = lambda: F("flags", "u8", "Motion flags asserted by bodyd; never set from a model request alone.", "", 1, (0, 3),
                       bits="motion_flags")

    msgs = []

    def msg(mid, name, direction, kind, summary, fields, response=None, needs_link=True, retry=True):
        d = {"id": mid, "id_hex": "0x%02X" % mid, "name": name, "direction": direction, "kind": kind}
        if kind in ("command", "heartbeat"):
            d["response"] = response
            d["needs_link"] = needs_link
            d["retry"] = retry
        d["summary"] = summary
        d["fields"] = fields
        fixed = 0
        var_max = 0
        for f in fields:
            if f["type"] == "text":
                var_max = f["max_len"]
            else:
                fixed += TYPE_SIZE[f["type"]] * f.get("count", 1)
        d["payload_size_min"] = fixed
        d["payload_size_max"] = fixed + var_max
        assert d["payload_size_max"] <= MAX_PAYLOAD, name
        msgs.append(d)

    B2S, S2B = "brain_to_spine", "spine_to_brain"

    # ------------------------------------------------------ brain to spine
    msg(0x01, "HELLO", B2S, "command",
        "Open or restart the link. Reports the protocol version the brain speaks.",
        [F("proto_major", "u8", "Protocol major version the brain implements.", rng=(1, 255)),
         F("proto_minor", "u8", "Protocol minor version the brain implements. The spine refuses a minor below "
           "proto_minor_min (%d) with ERR_VERSION." % PROTO_MINOR_MIN)],
        response="HELLO_ACK", needs_link=False)
    msg(0x02, "HEARTBEAT", B2S, "heartbeat",
        "Brain liveness, every %d ms. Not answered. Only this message resets the heartbeat timer. No payload." % m["heartbeat_period_ms"],
        [],
        response=None, needs_link=True, retry=False)
    msg(0x03, "GET_STATUS", B2S, "command", "Ask for a STATUS snapshot.", [], response="STATUS", needs_link=False)
    msg(0x04, "GET_JOINT_LIMITS", B2S, "command", "Read back the limits in force for one joint.",
        [F("joint", "u8", "Joint index: 0 N1, 1 N2, 2 H1, 3 H2, 4 H3, 5 T1, 6 HL, 7 HR.", rng=(0, nj - 1))],
        response="JOINT_LIMITS", needs_link=False)
    msg(0x05, "GET_MOTION_LIMITS", B2S, "command", "Read back the motion, timing and reflex limits in force.", [],
        response="MOTION_LIMITS", needs_link=False)
    msg(0x06, "GET_SAFETY_LIMITS", B2S, "command",
        "Read back the safety limits in force: neck and head envelope, spine-owned poses, posture rates, cliff "
        "timing, floor confirmation, slope rule, brake ramp and knock profile.", [],
        response="SAFETY_LIMITS", needs_link=False)
    msg(0x07, "GET_LIMITS_EXT", B2S, "command",
        "Read back one page of the extended limit figures (every figure limits_ext_crc32 covers, in its order).",
        [F("page", "u8", "Page to read, 0 to pages - 1 (%d pages of %d values)." % (ext["pages"], ext["page_values"]),
           rng=(0, ext["pages"] - 1))],
        response="LIMITS_EXT", needs_link=False)
    msg(0x10, "LEASE", B2S, "command",
        "Grant or renew the motion lease on the named resources. A lease permits motion; it does not start any.",
        [F("mask", "u8", "Resources the lease covers.", rng=(1, 255), bits="resource_mask"),
         F("lease_ms", "u16", "Lease length from the moment of acceptance. Replaces any earlier lease on the same resources.",
           "ms", 1, (1, lease_max))],
        response="ACK")
    msg(0x11, "RENEW", B2S, "command",
        "Refresh the intent expiry of the motion active on the named resources. Does not touch the lease.",
        [F("mask", "u8", "Resources whose active motion is renewed. Resources with no active motion are skipped.",
           rng=(1, 255), bits="resource_mask"),
         F("ttl_ms", "u8", "New intent time-to-live, counted from acceptance.", "ms", 1, (1, ttl_max))],
        response="ACK", retry=False)
    msg(0x12, "JOINT_MOVE", B2S, "command",
        "Move neck, head and tail joints to targets over a duration. Targets are clamped to the soft range; speed is capped; "
        "a neck or head target outside the envelope is refused (ERR_OUT_OF_ENVELOPE).",
        [F("mask", "u8", "Joints commanded (bits 0 to 5 only).", rng=(1, 0x3F), bits="joint_mask"),
         F("flags", "u8", "WORLD_HOLD: after arrival hold the head orientation fixed in space (steady gaze). "
           "Valid only when the mask contains H1, H2 and H3.", rng=(0, 1), bits="joint_move_flags"),
         F("duration_ms", "u16", "Requested time to reach the targets. 0 means as fast as the speed caps allow.",
           "ms", 1, (0, link["joint_move_max_ms"])),
         ttl(),
         F("target_cdeg", "i16", "Target angle per joint in the order N1, N2, H1, H2, H3, T1. Entries for joints not in the mask must be 0.",
           "deg", 0.01, (-18000, 18000), count=6)],
        response="ACK")
    msg(0x13, "POSTURE", B2S, "command",
        "Change the whole-body posture, or run a spine-owned neck posture (TUCK, PREEN_LEFT, PREEN_RIGHT). The spine owns the "
        "sequence. SIT needs no lease.",
        [F("pose", "u8", "Target posture. Values 4 and 5 are not poses and are refused (ERR_RANGE, detail 1). TUCK, PREEN_LEFT and "
           "PREEN_RIGHT are spine-owned sequences outside the neck and head envelope.", rng=(0, max(enums["pose"].values())),
           enum="pose"), mflags(), ttl()],
        response="ACK")
    msg(0x14, "WHEEL_MOVE", B2S, "command",
        "Bounded relative move: turn in place by turn_cdeg, then drive straight by distance_mm. Standing only "
        "(ERR_POSTURE otherwise). A negative distance is a retrace: turn_cdeg must be 0 and the distance within the retrace "
        "allowance (ERR_REVERSE_NOT_RETRACE otherwise).",
        [F("distance_mm", "i16", "Straight-line distance after the turn; positive is forward.", "mm", 1, (-travel, travel)),
         F("turn_cdeg", "i16", "Turn in place before driving; positive turns left (counter-clockwise seen from above).",
           "deg", 0.01, (-18000, 18000)),
         F("speed_mm_s", "u16", "Requested cruise speed. Clamped to the cap in force (reverse, slope mode, floor "
           "confirmation).", "mm/s", 1, (1, v_fast)),
         F("yaw_rate_dps", "u8", "Requested turn rate. Clamped to the cap in force.", "deg/s", 1, (1, yaw)),
         mflags(), ttl()],
        response="ACK")
    msg(0x15, "WHEEL_VELOCITY", B2S, "command",
        "Velocity set-point for local navigation behaviours. Each frame refreshes the intent expiry of the run. Standing "
        "only (ERR_POSTURE otherwise). Forward with a turn is an arc: the turn rate is clamped to the arc cap and the "
        "floor-confirmed boost is off. Reverse must be straight and within the retrace allowance (ERR_REVERSE_NOT_RETRACE).",
        [F("v_mm_s", "i16", "Forward speed; negative reverses. Clamped to the cap in force.", "mm/s", 1, (-v_rev, v_fast)),
         F("yaw_rate_cdps", "i16", "Turn rate; positive turns left. Clamped to the cap in force.", "deg/s", 0.01,
           (-yaw * 100, yaw * 100)),
         mflags(), ttl()],
        response="ACK", retry=False)
    msg(0x16, "KNOCK", B2S, "command",
        "Tap the surface with the bill tip along the spine-owned knock profile. Only when sitting.",
        [F("taps", "u8", "Number of taps.", rng=(1, m["knock_taps_max"])), ttl()],
        response="ACK")
    msg(0x17, "HALT", B2S, "command",
        "Stop motion in place on the named resources and revoke their leases. Posture is kept.",
        [F("mask", "u8", "Resources to halt.", rng=(1, 255), bits="resource_mask")],
        response="ACK")
    msg(0x18, "STOP", B2S, "command",
        "Stop everything and sit. Accepted in every state except BOOT, with or without a link. Needs no lease.", [],
        response="ACK", needs_link=False)
    msg(0x19, "LIGHTS", B2S, "command",
        "Show a pattern on the two speculum strips (the spec routes these through the spine). Eyes are not on this link.",
        [F("pattern", "u8", "Pattern.", rng=(0, 10), enum="light_pattern"),
         F("colour", "u8", "Colour.", rng=(0, 3), enum="light_colour"),
         F("brightness_pct", "u8", "Brightness.", "%", 1, (0, 100)),
         F("param", "u8", "Pattern parameter: LEVEL_BAR bar length, FILL progress (0 to 255 = empty to full); 0 for other patterns."),
         F("duration_ms", "u16", "0 = until replaced or the link is lost; otherwise the pattern ends after this time.",
           "ms", 1, (0, link["lights_max_ms"]))],
        response="ACK")
    msg(0x1A, "FAULT_CLEAR", B2S, "command",
        "Clear latched faults whose cause has gone.",
        [F("faults", "u16", "Fault bits to clear.", rng=(1, fault_all), bits="faults")],
        response="ACK")
    msg(0x1B, "DEV_HIP_MOVE", B2S, "command",
        "Development builds with the jumper fitted only: direct hip targets. Still clamped and speed-capped.",
        [F("left_cdeg", "i16", "Left hip target.", "deg", 0.01, (-18000, 18000)),
         F("right_cdeg", "i16", "Right hip target.", "deg", 0.01, (-18000, 18000)),
         F("duration_ms", "u16", "Requested time to reach the targets; 0 = as fast as the speed cap allows.",
           "ms", 1, (0, link["joint_move_max_ms"])),
         ttl()],
        response="ACK")

    msg(0x70, "SIM_INPUT", B2S, "command",
        "Host build only: set every simulated sensor input at once. Real firmware answers ERR_DEV_ONLY.",
        [F("inputs", "u16", "Simulated switch and sensor conditions; a set bit asserts the condition.", rng=(0, 0x3FFF),
           bits="sim_inputs"),
         F("cliff_mm", "u8", "Cliff sensor readings: bow left, bow right, stern left, stern right, side left, side right. "
           "0 = flat floor (the distance expected for the current pose), 1 to 254 = this reading, 255 = no reading.", "mm",
           count=n_cliff),
         F("depth_floor_mm", "u16", "Floor confirmed ahead by the depth sensor; 65535 = not available.", "mm"),
         F("battery_mV", "u16", "Pack voltage.", "V", 0.001, (0, 20000)),
         F("battery_pct", "u8", "State of charge.", "%", 1, (0, 100)),
         F("servo_temp_C", "i8", "Temperature reported by every servo.", "C", 1, (-40, 125)),
         F("pitch_err_cdeg", "i16", "Added to the simulated torso pitch (tilt off the commanded attitude).", "deg", 0.01, (-9000, 9000)),
         F("roll_err_cdeg", "i16", "Added to the simulated torso roll.", "deg", 0.01, (-9000, 9000)),
         F("stalled", "u8", "Joints whose simulated servo reports a stall (bit = joint index, N1 to HR).", bits="joint_bits"),
         F("cliff_stale", "u8", "Cliff sensors whose reading does not refresh (the sensor repeats its last value).",
           rng=(0, cliff_all), bits="cliff_sensors")],
        response="ACK", needs_link=False)

    # ------------------------------------------------- spine to brain: responses
    msg(0x80, "ACK", S2B, "response",
        "Answer to every command that has no dedicated response. The header seq echoes the command's seq.",
        [F("cmd_id", "u8", "Message id of the command being answered."),
         F("result", "u8", "0x00 OK, 0x01 OK_CLAMPED, 0x10 and above refused.", rng=(0, max(enums["result"].values())), enum="result"),
         F("detail", "u16", "Depends on result and command; see PROTOCOL.md section 7.2.")])
    msg(0x81, "HELLO_ACK", S2B, "response",
        "Answer to HELLO: versions, build, and the body read from the keel identity chip.",
        [F("result", "u8", "OK, ERR_VERSION (major versions differ, or the brain's minor is below proto_minor_min) or "
           "ERR_NO_LINK (brain-alive line low). The link is up only after OK.",
           rng=(0, max(enums["result"].values())), enum="result"),
         F("proto_major", "u8", "Protocol major version the spine implements."),
         F("proto_minor", "u8", "Protocol minor version the spine implements."),
         F("fw_major", "u8", "Firmware version, major."),
         F("fw_minor", "u8", "Firmware version, minor."),
         F("fw_patch", "u8", "Firmware version, patch."),
         F("build_flags", "u8", "Build and jumper flags.", rng=(0, 7), bits="build_flags"),
         F("body_type", "u8", "Body type from the keel identity chip: 0 none, 1 Glide, 2 Wade, 255 unknown.", enum="body_type"),
         F("identity_status", "u8", "Result of the identity check.", rng=(0, 4), enum="identity_status"),
         F("body_hw_rev", "u8", "Hardware revision from the identity chip; 0 when identity_status is not OK."),
         F("body_serial", "u8", "Undercarriage serial number from the identity chip; all 0 when not read.", count=8),
         F("limits_crc32", "u32", "CRC-32 of the limit table in force; see PROTOCOL.md section 9.3."),
         F("uptime_ms", "u32", "Spine time since boot.", "ms"),
         F("reset_reason", "u8", "Why the spine last booted.", rng=(0, 4), enum="reset_reason"),
         F("limits_ext_crc32", "u32", "CRC-32 over the limits_crc32 bytes followed by every LIMITS_EXT value; see PROTOCOL.md "
           "section 9.5.")])
    msg(0x82, "STATUS", S2B, "response",
        "Snapshot for the status tool and for resynchronising after a lost event.",
        [F("state", "u8", "Controller state.", rng=(0, 7), enum="state"),
         F("posture", "u8", "Body posture.", rng=(0, max(enums["posture"].values())), enum="posture"),
         F("inhibit", "u32", "Inhibit conditions in force.", rng=(0, (1 << len(bitfields["inhibit"])) - 1), bits="inhibit"),
         F("faults", "u16", "Latched faults.", rng=(0, fault_all), bits="faults"),
         F("fault_joints", "u8", "Joints that are limp or cut (bit = joint index).", ),
         F("body_type", "u8", "Body type.", enum="body_type"),
         F("identity_status", "u8", "Identity check result.", rng=(0, 4), enum="identity_status"),
         F("battery_mV", "u16", "Pack voltage.", "V", 0.001),
         F("battery_pct", "u8", "State of charge; 255 = not known.", "%"),
         F("io", "u16", "Inputs and outputs.", bits="io"),
         F("thermal_step", "u8", "Step of the thermal ladder.", rng=(0, 3), enum="thermal_step"),
         F("max_servo_temp_C", "i8", "Hottest servo; -128 = not known.", "C"),
         F("last_fault", "u8", "Bit index of the most recent fault raised since boot; 255 = none."),
         F("last_reflex", "u8", "Reason code of the most recent reflex since boot; 0 = none.", rng=(0, max(enums["reason"].values())), enum="reason"),
         F("uptime_s", "u32", "Spine time since boot.", "s"),
         F("rx_errors", "u16", "Frames dropped since boot for CRC, stuffing, size or length errors (saturates)."),
         F("lease_ms_left", "u16", "Lease time left per resource (bit order of resource_mask); 0 = no lease.", "ms", 1,
           (0, lease_max), count=8),
         F("intent_ms_left", "u8", "Intent time left per resource; 0 = no active motion.", "ms", 1, (0, ttl_max), count=8)])
    msg(0x83, "JOINT_LIMITS", S2B, "response",
        "Limits in force for one joint, as compiled into the spine for the identified body.",
        [F("joint", "u8", "Joint index.", rng=(0, nj - 1)),
         F("present", "u8", "1 if the identified body has this joint; 0 otherwise, and every other field is 0.", rng=(0, 1)),
         F("min_cdeg", "i16", "Lower soft limit (joint table less the margin).", "deg", 0.01),
         F("max_cdeg", "i16", "Upper soft limit.", "deg", 0.01),
         F("speed_cap_dps", "u16", "Speed cap.", "deg/s"),
         F("torque_cap_permille", "u16", "Torque cap as thousandths of stall torque; 0 = capped by current instead.", "", 0.001, (0, 1000)),
         F("torque_cap_retract_permille", "u16", "Hips: torque cap while retracting; 0 = not applicable.", "", 0.001, (0, 1000)),
         F("current_cap_mA", "u16", "Current cap; 0 = capped by torque fraction instead.", "A", 0.001),
         F("temp_slow_C", "u8", "Thermal ladder: slow.", "C"),
         F("temp_sit_C", "u8", "Thermal ladder: sit.", "C"),
         F("temp_cut_C", "u8", "Thermal ladder: cut this servo.", "C"),
         F("stall_ms", "u8", "Stall time before the joint goes limp.", "ms")])
    msg(0x84, "MOTION_LIMITS", S2B, "response",
        "Motion, timing and reflex limits in force. Field names match limits.json 'motion'.",
        [F("heartbeat_period_ms", "u8", "Nominal heartbeat period.", "ms"),
         F("heartbeat_lost_ms", "u8", "Heartbeat silence that counts as brain lost.", "ms"),
         F("intent_ttl_max_ms", "u8", "Longest intent time-to-live accepted.", "ms"),
         F("lease_max_ms", "u16", "Longest lease accepted.", "ms"),
         F("brain_lost_sit_ms", "u16", "Deadline to be seated after the brain is lost.", "ms"),
         F("idle_sit_s", "u8", "Sit after this long standing without wheel or hip motion.", "s"),
         F("wheel_speed_fwd_mm_s", "u16", "Forward speed cap.", "mm/s"),
         F("wheel_speed_fwd_confirmed_mm_s", "u16", "Forward speed cap while the depth sensor confirms floor ahead.", "mm/s"),
         F("floor_confirm_mm", "u16", "Floor that must be confirmed ahead for the higher cap.", "mm"),
         F("wheel_speed_rev_mm_s", "u16", "Reverse speed cap.", "mm/s"),
         F("wheel_accel_mm_s2", "u16", "Acceleration cap.", "mm/s2"),
         F("wheel_brake_mm_s2", "u16", "Braking deceleration used by reflexes.", "mm/s2"),
         F("yaw_rate_dps", "u16", "Turn rate cap.", "deg/s"),
         F("travel_per_command_mm", "u16", "Longest path per WHEEL_MOVE or velocity run.", "mm"),
         F("cliff_drop_mm", "u8", "Drop beyond the expected floor distance that triggers the cliff reflex.", "mm"),
         F("cliff_persist_ms", "u8", "Time the drop must persist.", "ms"),
         F("cliff_backoff_mm", "u8", "Longest back-off after a cliff stop.", "mm"),
         F("cliff_trigger_dmm", "u16", "Trigger distance per sensor row and pose: bow sit, bow stand, bow tall, stern sit, stern stand, stern tall.",
           "mm", 0.1, count=6),
         F("tilt_limit_cdeg", "u16", "Tilt off the commanded attitude that triggers the tilt reflex.", "deg", 0.01),
         F("tilt_persist_ms", "u8", "Time the tilt must persist.", "ms"),
         F("pickup_persist_ms", "u8", "Low-acceleration time that counts as pick-up or free fall.", "ms"),
         F("battery_dock_only_pct", "u8", "At or below this charge: sit, dock approach only.", "%"),
         F("battery_sit_mV", "u16", "At or below this voltage under load: sit, dock approach only.", "V", 0.001),
         F("battery_rails_off_mV", "u16", "At or below this voltage: actuator rails off.", "V", 0.001),
         F("battery_protect_mV", "u16", "Pack protection voltage (hardware in the pack; for display).", "V", 0.001),
         F("thermal_slow_pct", "u8", "Speed caps are multiplied by this at the SLOW thermal step.", "%"),
         F("knock_taps_max", "u8", "Most taps per KNOCK.")])
    msg(0x85, "SAFETY_LIMITS", S2B, "response",
        "Safety limits in force. Field names match limits.json 'safety'.",
        [F(name, typ, meaning, unit, scale, count=count) for (name, typ, unit, scale, count, meaning) in SAFETY_FIELDS])
    msg(0x86, "LIMITS_EXT", S2B, "response",
        "One page of the extended limit figures. Value i of page p is figure p x %d + i of limits.json 'limits_ext.fields'."
        % ext["page_values"],
        [F("page", "u8", "Page number.", rng=(0, ext["pages"] - 1)),
         F("pages", "u8", "Number of pages.", rng=(ext["pages"], ext["pages"])),
         F("count", "u8", "Values used on this page; the rest are 0.", rng=(0, ext["page_values"])),
         F("values", "i32", "Figures, as the integers in limits.json.", count=ext["page_values"])])
    got = [f[0] for f in SAFETY_FIELDS]
    if got != list(lim["safety"]):
        raise SystemExit("SAFETY_FIELDS in gen_messages.py and limits.json 'safety' differ: %r vs %r" % (got, list(lim["safety"])))

    # ----------------------------------------------- spine to brain: unsolicited
    msg(0xA0, "STATE", S2B, "telemetry",
        "Fast state, every %d ms while the link is up." % link["state_period_ms"],
        [F("t_ms", "u32", "Spine time since boot (wraps).", "ms"),
         F("state", "u8", "Controller state.", rng=(0, 7), enum="state"),
         F("posture", "u8", "Body posture.", rng=(0, max(enums["posture"].values())), enum="posture"),
         F("inhibit", "u32", "Inhibit conditions in force.", rng=(0, (1 << len(bitfields["inhibit"])) - 1), bits="inhibit"),
         F("faults", "u16", "Latched faults.", rng=(0, fault_all), bits="faults"),
         F("active_mask", "u8", "Resources with a motion in progress.", bits="resource_mask"),
         F("lease_mask", "u8", "Resources with an unexpired lease.", bits="resource_mask"),
         F("joint_pos_cdeg", "i16", "Measured joint angle in the order N1, N2, H1, H2, H3, T1, HL, HR; 32767 = not available.",
           "deg", 0.01, count=8),
         F("wheel_v_mm_s", "i16", "Measured forward speed of the body.", "mm/s"),
         F("wheel_yaw_cdps", "i16", "Measured turn rate; positive left.", "deg/s", 0.01),
         F("odom_x_mm", "i32", "Odometry position x since boot, in the frame the robot booted in.", "mm"),
         F("odom_y_mm", "i32", "Odometry position y.", "mm"),
         F("odom_heading_cdeg", "i16", "Odometry heading; positive left.", "deg", 0.01, (-18000, 17999)),
         F("pitch_cdeg", "i16", "Torso pitch from the inertial sensor; positive chest up.", "deg", 0.01, (-18000, 17999)),
         F("roll_cdeg", "i16", "Torso roll from the inertial sensor; positive left side up.", "deg", 0.01, (-18000, 17999)),
         F("hb_age_ms", "u8", "Time since the last valid HEARTBEAT; saturates at 255.", "ms")])
    msg(0xA1, "SENSORS", S2B, "telemetry",
        "Slow sensor telemetry, every %d ms while the link is up." % link["sensors_period_ms"],
        [F("t_ms", "u32", "Spine time since boot (wraps).", "ms"),
         F("battery_mV", "u16", "Pack voltage.", "V", 0.001),
         F("battery_mA", "i16", "Pack current; positive discharges.", "A", 0.001),
         F("battery_pct", "u8", "State of charge; 255 = not known.", "%"),
         F("pack_temp_C", "i8", "Pack thermistor; -128 = not known.", "C"),
         F("servo_temp_C", "i8", "Servo temperature in joint order; -128 = not available.", "C", count=8),
         F("servo_load_pct", "i8", "Servo load as a signed percentage of its cap in joint order; -128 = not available.", "%", count=8),
         F("cliff_mm", "u8", "Cliff sensor range: bow left, bow right, stern left, stern right, side left, side right; "
           "254 = 254 or more, 255 = no reading.", "mm", count=n_cliff),
         F("depth_floor_mm", "u16", "Floor confirmed ahead by the depth sensor; 65535 = not available.", "mm"),
         F("io", "u16", "Inputs and outputs.", bits="io"),
         F("thermal_step", "u8", "Step of the thermal ladder.", rng=(0, 3), enum="thermal_step")])
    msg(0xA2, "EVENT", S2B, "event",
        "Something happened: a motion ended, a reflex fired, a fault was raised or cleared, the state changed.",
        [F("t_ms", "u32", "Spine time since boot (wraps).", "ms"),
         F("event", "u8", "Event code.", rng=(1, 8), enum="event"),
         F("reason", "u8", "Reason code.", rng=(0, max(enums["reason"].values())), enum="reason"),
         F("mask", "u8", "Resources concerned.", bits="resource_mask"),
         F("cmd_id", "u8", "MOTION_END: message id of the command that started the motion; otherwise 0."),
         F("cmd_seq", "u8", "MOTION_END: seq of the command that started the motion; otherwise 0."),
         F("a", "i16", "Event argument A; see PROTOCOL.md section 10.3."),
         F("b", "i16", "Event argument B; see PROTOCOL.md section 10.3.")])
    msg(0xA3, "LOG", S2B, "telemetry",
        "Free text for developers. Never parsed by software.",
        [F("level", "u8", "Severity.", rng=(0, 3), enum="log_level"),
         F("text", "text", "Printable ASCII (0x20 to 0x7E), no terminator; length is the rest of the payload.", max_len=100)])
    nb = len(lim["joints"])
    msg(0xF0, "SIM_STATUS", S2B, "telemetry",
        "Host build only: what the spine is doing to the actuators, for the simulator and the tests, every %d ms while the "
        "link is up. Real firmware never sends it." % sim_status_period,
        [F("t_ms", "u32", "Spine time since boot (wraps).", "ms"),
         F("torque_cap_permille", "u16", "Torque cap in force per joint (N1 to HR), as thousandths of stall.", "", 0.001,
           (0, 1000), count=nb),
         F("current_cap_mA", "u16", "Current cap in force per joint; 0 = capped by torque instead.", "A", 0.001, count=nb),
         F("light_pattern", "u8", "Pattern shown on the strips.", rng=(0, 10), enum="light_pattern"),
         F("light_colour", "u8", "Colour shown.", rng=(0, 3), enum="light_colour"),
         F("light_brightness_pct", "u8", "Brightness shown.", "%", 1, (0, 100)),
         F("light_param", "u8", "Pattern parameter shown."),
         F("light_ms_left", "u16", "Time left of the pattern; 0 = until replaced.", "ms", 1, (0, link["lights_max_ms"])),
         F("stop_kind", "u8", "How the wheels are being stopped now.", rng=(0, 4), enum="stop_kind"),
         F("brake_mm_s2", "u16", "Deceleration in use now; 0 when not stopping.", "mm/s2", 1, (0, m["wheel_brake_mm_s2"])),
         F("flags", "u8", "Wheel rules in force.", rng=(0, flags_all), bits="sim_status_flags"),
         F("retrace_allowance_mm", "u16", "Reverse distance the robot may retrace now.", "mm", 1,
           (0, rules["retrace_allowance_max_mm"]))])
    for x in msgs:
        if (x["id"] >= HOST_ID_FIRST) != (x["name"] == "SIM_STATUS"):
            raise SystemExit("message %s is in the wrong id range" % x["name"])

    constants = {
        "default_tcp_port": DEFAULT_TCP_PORT,
        "heartbeat_period_ms": m["heartbeat_period_ms"],
        "heartbeat_lost_ms": m["heartbeat_lost_ms"],
        "intent_ttl_max_ms": ttl_max,
        "lease_max_ms": lease_max,
        "brain_lost_sit_ms": m["brain_lost_sit_ms"],
        "state_period_ms": link["state_period_ms"],
        "sensors_period_ms": link["sensors_period_ms"],
        "ack_deadline_ms": link["ack_deadline_ms"],
        "ack_timeout_ms": link["ack_timeout_ms"],
        "max_retries": link["max_retries"],
        "brain_alive_low_ms": link["brain_alive_low_ms"],
        "loop_period_ms": link["loop_period_ms"],
        "boot_max_ms": link["boot_max_ms"],
        "hello_retry_ms": link["hello_retry_ms"],
        "dup_window_ms": link["dup_window_ms"],
        "sim_default_depth_floor_mm": 1000,
        "sim_default_battery_mV": 11800,
        "sim_default_battery_pct": 76,
        "sim_default_servo_temp_C": 30,
        "log_max_per_s": link["log_max_per_s"],
        "host_boot_ms": link["host_boot_ms"],
        "heartbeat_gap_max_ms": link["heartbeat_gap_max_ms"],
        "proto_minor_min": PROTO_MINOR_MIN,
        "host_id_first": HOST_ID_FIRST,
        "sim_status_period_ms": sim_status_period,
        "cliff_sensor_count": n_cliff,
        "limits_ext_pages": ext["pages"],
        "limits_ext_page_values": ext["page_values"],
        "limits_ext_count": ext["count"],
        "hello_ack_v20_size": 27,
    }
    return {
        "about": "Message catalogue for the Risha brain-to-spine link, generated by gen_messages.py. Do not edit by hand.",
        "protocol": {"name": "risha-spine-link", "major": PROTO_MAJOR, "minor": PROTO_MINOR},
        "byte_order": "little-endian",
        "framing": {
            "stuffing": "COBS",
            "delimiter": 0,
            "header": [
                {"name": "id", "type": "u8", "meaning": "Message id."},
                {"name": "seq", "type": "u8", "meaning": "Sequence number; codecs expose it as the field 'seq'."},
            ],
            "crc": {
                "name": "CRC-16/CCITT-FALSE", "width": 16, "poly": "0x1021", "init": "0xFFFF",
                "refin": False, "refout": False, "xorout": "0x0000", "check_123456789": "0x29B1",
                "covers": "header and payload, before stuffing", "wire_order": "low byte first",
            },
            "max_payload": MAX_PAYLOAD,
            "max_raw_frame": MAX_PAYLOAD + 4,
            "max_stuffed_frame": MAX_PAYLOAD + 5,
            "max_wire_frame": MAX_PAYLOAD + 6,
            "min_raw_frame": 4,
        },
        "types": dict((k, {"size": TYPE_SIZE[k], "min": TYPE_RANGE[k][0], "max": TYPE_RANGE[k][1]}) for k in TYPE_SIZE),
        "field_keys": {
            "type": "u8, i8, u16, i16, u32, i32, or text (printable ASCII, only as the last field). No floating point on the wire.",
            "count": "present for fixed arrays: that many values of the type, in order",
            "unit": "physical unit after applying scale; empty for plain numbers, enums and bit fields",
            "scale": "physical value = raw value x scale",
            "range": "[min, max] of the raw value, inclusive; applies to each element of an array",
            "enum": "name of the table in 'enums' that gives the meaning of each raw value",
            "bitfield": "name of the table in 'bitfields' that gives the bit number of each flag",
        },
        "constants": constants,
        "enums": enums,
        "bitfields": bitfields,
        "messages": msgs,
    }


def render(cat):
    return json.dumps(cat, indent=1) + "\n"


def render_markdown(cat):
    """MESSAGES.md: the catalogue as tables, for people. messages.json stays the normative form."""
    o = []
    w = o.append
    w("# Message catalogue, protocol %d.%d" % (cat["protocol"]["major"], cat["protocol"]["minor"]))
    w("")
    w("Generated by `gen_messages.py` from `messages.json`. Do not edit by hand. `messages.json` is the normative form; "
      "`PROTOCOL.md` says what each message does.")
    w("")
    w("All integers are little-endian. Ranges are in raw wire units and inclusive. Physical value = raw value x scale.")
    w("")
    w("| Id | Name | Direction | Kind | Payload bytes | Response | Needs link | Retried |")
    w("|---|---|---|---|---|---|---|---|")
    for m in cat["messages"]:
        size = str(m["payload_size_min"]) if m["payload_size_min"] == m["payload_size_max"] else "%d to %d" % (
            m["payload_size_min"], m["payload_size_max"])
        yn = lambda k: "-" if k not in m else ("yes" if m[k] else "no")
        w("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            m["id_hex"], m["name"], m["direction"].replace("_", " "), m["kind"], size, m.get("response") or "-",
            yn("needs_link"), yn("retry")))
    for m in cat["messages"]:
        w("")
        w("## %s %s" % (m["id_hex"], m["name"]))
        w("")
        w(m["summary"])
        w("")
        if not m["fields"]:
            w("No payload.")
            continue
        w("| # | Offset | Field | Type | Unit | Scale | Range | Meaning |")
        w("|---|---|---|---|---|---|---|---|")
        off = 0
        for i, f in enumerate(m["fields"], 1):
            typ = f["type"] + ("[%d]" % f["count"] if "count" in f else "") + ("[0..%d]" % f["max_len"] if f["type"] == "text" else "")
            rng = "-" if f["range"] is None else "%d to %d" % tuple(f["range"])
            extra = ""
            if "enum" in f:
                extra = " Enum `%s`." % f["enum"]
            if "bitfield" in f:
                extra = " Bit field `%s`." % f["bitfield"]
            w("| %d | %d | %s | %s | %s | %s | %s | %s%s |" % (i, off, f["name"], typ, f["unit"] or "-", f["scale"], rng,
                                                              f["meaning"], extra))
            if f["type"] != "text":
                off += TYPE_SIZE[f["type"]] * f.get("count", 1)
    w("")
    w("## Enumerations")
    for name, table in cat["enums"].items():
        w("")
        w("**%s**: " % name + ", ".join("%s = %s" % (k, ("0x%02X" % v) if name == "result" else v)
                                         for k, v in sorted(table.items(), key=lambda kv: kv[1])))
    w("")
    w("## Bit fields (bit 0 is the least significant bit)")
    for name, table in cat["bitfields"].items():
        w("")
        w("**%s**: " % name + ", ".join("%d %s" % (v, k) for k, v in sorted(table.items(), key=lambda kv: kv[1])))
    w("")
    w("## Constants")
    w("")
    w("| Name | Value |")
    w("|---|---|")
    for k, v in cat["constants"].items():
        w("| %s | %s |" % (k, v))
    return "\n".join(o) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--limits", default=LIMITS)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    with open(a.limits) as f:
        lim = json.load(f)
    cat0 = build(lim)
    text = render(cat0)
    md = render_markdown(cat0)
    md_path = os.path.join(os.path.dirname(os.path.abspath(a.out)), "MESSAGES.md")
    if a.check:
        try:
            with open(a.out) as f:
                same = f.read() == text
            with open(md_path) as f:
                same = same and f.read() == md
        except OSError:
            same = False
        print("messages.json and MESSAGES.md are %s" % ("up to date" if same else "OUT OF DATE"))
        return 0 if same else 1
    with open(a.out, "w") as f:
        f.write(text)
    with open(md_path, "w") as f:
        f.write(md)
    cat = json.loads(text)
    print("wrote %s: %d messages (%d brain to spine, %d spine to brain)" % (
        a.out, len(cat["messages"]),
        sum(1 for x in cat["messages"] if x["direction"] == "brain_to_spine"),
        sum(1 for x in cat["messages"] if x["direction"] == "spine_to_brain")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
