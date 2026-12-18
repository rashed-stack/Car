#!/usr/bin/env python3
"""Reference encoder and decoder for the Risha brain-to-spine link.

Dependency-free (standard library only) and driven entirely by messages.json,
which must sit next to this file. PROTOCOL.md is the normative text; this file
is the executable form of its sections 3 (framing), 4 (types), 5 (the version
rule at HELLO), 7.3 (the revision C wheel checks C8, C9, C9a and the caps),
8.12 (the neck and head envelope test), 9.3 and 9.5 (limit-table checksums),
13.3 to 13.5 (slope mode, retrace allowance, six cliff sensors) and 17.1
(identity chip layout).

Public interface
    encode(name, fields=None, strict=True) -> bytes
        One complete wire frame, including the trailing 0x00 delimiter.
        The header sequence number is the field "seq" (default 0).
    decode(frame, direction=None) -> (name, fields)
        Decodes exactly one wire frame. Raises ProtocolError.
        fields always contains "seq".
    FrameReader(direction=None).feed(chunk) -> list
        Streaming decoder. Accepts arbitrary chunks and returns, in wire
        order, one item per frame completed in that chunk: (name, fields)
        for a good frame, a ProtocolError instance for a bad one.
    validate(name, fields) -> list of (field_index, field_name, problem)
        Catalogue range and cross-field checks; field_index is 1-based and is
        the value the spine puts in ACK.detail with ERR_RANGE.
    crc16(data), cobs_encode(raw), cobs_decode(stuffed)
    encode_raw(msg_id, seq, payload, check_size=True) -> bytes   (no catalogue checks)
    joint_limits_fields(limits, joint, body_type), motion_limits_fields(limits),
    safety_limits_fields(limits), limits_crc32(limits, body_type)
    limits_path_get(limits, path), limits_ext_values(limits), limits_ext_page_fields(limits, page),
    limits_ext_crc32(limits, body_type)
    spine_hello_result(brain_major, brain_minor, alive=True) -> result name
    brain_hello_ack_verdict(payload, limits, body_type) -> verdict name   (PROTOCOL.md 5.3)
    wheel_command_check(limits, name, fields, st) -> (result name, detail, caps)
    SlopeMode(limits), Retrace(limits), cliff_evaluate(limits, posture, cliff_mm, stale_ms)
    knock_gate(limits, build_flags), posture_slope_check(limits, pose, slope_mode), backoff_mm(limits, posture, allowance)
    envelope_violation(safety, point) -> int        (0 = inside; PROTOCOL.md 8.12)
    joint_move_envelope(limits, current, ends, fields, jumper=False) -> (result, detail, point)
    identity_image(layout, body_type, hw_rev, serial), identity_parse(layout, image, present, answered)
    parse_transport_url(url) -> dict

Run "python3 ref_codec.py --selftest" for a quick check.
"""
import json
import os
import struct
import zlib

_HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(_HERE, "messages.json")) as _f:
    CATALOGUE = json.load(_f)

_FR = CATALOGUE["framing"]
DELIMITER = _FR["delimiter"]
MAX_PAYLOAD = _FR["max_payload"]
MAX_RAW_FRAME = _FR["max_raw_frame"]            # id + seq + payload + crc
MAX_STUFFED_FRAME = _FR["max_stuffed_frame"]    # after COBS, without delimiter
MAX_WIRE_FRAME = _FR["max_wire_frame"]          # with delimiter
MIN_RAW_FRAME = _FR["min_raw_frame"]
PROTO_MAJOR = CATALOGUE["protocol"]["major"]
PROTO_MINOR = CATALOGUE["protocol"]["minor"]
CONSTANTS = CATALOGUE["constants"]
DEFAULT_TCP_PORT = CONSTANTS["default_tcp_port"]
ENUMS = CATALOGUE["enums"]
BITFIELDS = CATALOGUE["bitfields"]
MESSAGES_BY_NAME = dict((m["name"], m) for m in CATALOGUE["messages"])
MESSAGES_BY_ID = dict((m["id"], m) for m in CATALOGUE["messages"])

_FMT = {"u8": "<B", "i8": "<b", "u16": "<H", "i16": "<h", "u32": "<I", "i32": "<i"}
_TYPES = CATALOGUE["types"]

# Frame-level error codes, in the order the checks are made (PROTOCOL.md 3.5).
ERROR_CODES = ("OVERSIZE", "TRUNCATED", "STUFFING", "TOO_SHORT", "CRC",
               "UNKNOWN_ID", "WRONG_DIRECTION", "BAD_LENGTH")


class ProtocolError(Exception):
    """A frame that cannot be decoded.

    code    one of ERROR_CODES
    msg_id  message id, when the CRC was good (UNKNOWN_ID, WRONG_DIRECTION, BAD_LENGTH); else None
    seq     header sequence number, under the same condition; else None
    """

    def __init__(self, code, detail="", msg_id=None, seq=None):
        Exception.__init__(self, "%s: %s" % (code, detail) if detail else code)
        self.code = code
        self.detail = detail
        self.msg_id = msg_id
        self.seq = seq


# --------------------------------------------------------------------- CRC

def crc16(data, crc=0xFFFF):
    """CRC-16/CCITT-FALSE: poly 0x1021, init 0xFFFF, MSB first, no reflection, no final XOR."""
    for byte in bytearray(data):
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


# -------------------------------------------------------------------- COBS

def cobs_encode(raw, check_size=True):
    """Consistent Overhead Byte Stuffing. Output has no zero byte and is len(raw)+1 long
    for every raw frame this protocol allows (runs are always shorter than 254).

    check_size=False lets tests build frames longer than the protocol allows (up to 253 bytes)."""
    raw = bytearray(raw)
    if check_size and len(raw) > MAX_RAW_FRAME:
        raise ValueError("raw frame of %d bytes exceeds %d" % (len(raw), MAX_RAW_FRAME))
    if len(raw) > 253:
        raise ValueError("this encoder does not split runs; raw frame of %d bytes exceeds 253" % len(raw))
    out = bytearray([0])
    code_at = 0
    code = 1
    for b in raw:
        if b == 0:
            out[code_at] = code
            code_at = len(out)
            out.append(0)
            code = 1
        else:
            out.append(b)
            code += 1
    out[code_at] = code
    return bytes(out)


def cobs_decode(stuffed):
    """Inverse of cobs_encode. Raises ProtocolError('STUFFING')."""
    stuffed = bytearray(stuffed)
    out = bytearray()
    i = 0
    n = len(stuffed)
    while i < n:
        code = stuffed[i]
        if code == 0:
            raise ProtocolError("STUFFING", "zero byte inside a frame")
        if i + code > n:
            raise ProtocolError("STUFFING", "code byte %d at offset %d runs past the end of the frame" % (code, i))
        out += stuffed[i + 1:i + code]
        i += code
        if i < n:
            out.append(0)
    return bytes(out)


# ---------------------------------------------------------------- payloads

def _pack_field(f, value, strict):
    typ = f["type"]
    name = f["name"]
    if typ == "text":
        if not isinstance(value, str):
            raise ValueError("field %s must be str" % name)
        data = value.encode("ascii", "strict") if all(ord(c) < 128 for c in value) else None
        if data is None or any(b < 0x20 or b > 0x7E for b in bytearray(data)):
            raise ValueError("field %s must be printable ASCII" % name)
        if len(data) > f["max_len"]:
            raise ValueError("field %s longer than %d" % (name, f["max_len"]))
        return data
    count = f.get("count")
    values = value if count is not None else [value]
    if count is not None and (not isinstance(value, (list, tuple)) or len(value) != count):
        raise ValueError("field %s needs a list of %d values" % (name, count))
    out = b""
    lo, hi = _TYPES[typ]["min"], _TYPES[typ]["max"]
    for v in values:
        if isinstance(v, bool) or not isinstance(v, int):
            raise ValueError("field %s must be an integer, got %r" % (name, v))
        if v < lo or v > hi:
            raise ValueError("field %s value %d does not fit %s" % (name, v, typ))
        if strict and (v < f["range"][0] or v > f["range"][1]):
            raise ValueError("field %s value %d outside catalogue range %r" % (name, v, f["range"]))
        out += struct.pack(_FMT[typ], v)
    return out


def encode_payload(name, fields, strict=True):
    msg = MESSAGES_BY_NAME[name]
    known = set(f["name"] for f in msg["fields"])
    extra = set(fields) - known - set(["seq"])
    if extra:
        raise ValueError("%s has no field(s) %s" % (name, ", ".join(sorted(extra))))
    out = b""
    for f in msg["fields"]:
        if f["name"] not in fields:
            raise ValueError("%s: missing field %s" % (name, f["name"]))
        out += _pack_field(f, fields[f["name"]], strict)
    if strict:
        problems = validate(name, fields)
        if problems:
            raise ValueError("%s: %s" % (name, "; ".join("%s %s" % (p[1], p[2]) for p in problems)))
    return out


def decode_payload(msg, payload):
    payload = bytes(payload)
    if not (msg["payload_size_min"] <= len(payload) <= msg["payload_size_max"]):
        raise ProtocolError("BAD_LENGTH", "%s payload is %d bytes, expected %s" % (
            msg["name"], len(payload),
            msg["payload_size_min"] if msg["payload_size_min"] == msg["payload_size_max"]
            else "%d to %d" % (msg["payload_size_min"], msg["payload_size_max"])))
    fields = {}
    off = 0
    for f in msg["fields"]:
        typ = f["type"]
        if typ == "text":
            fields[f["name"]] = "".join(chr(b) if 0x20 <= b <= 0x7E else "?" for b in bytearray(payload[off:]))
            off = len(payload)
            continue
        size = _TYPES[typ]["size"]
        count = f.get("count")
        vals = []
        for _ in range(count if count is not None else 1):
            vals.append(struct.unpack(_FMT[typ], payload[off:off + size])[0])
            off += size
        fields[f["name"]] = vals if count is not None else vals[0]
    return fields


def validate(name, fields):
    """Catalogue checks the spine applies before acting (result ERR_RANGE, detail = field index).

    Returns a list of (field_index, field_name, problem); empty when the message is acceptable.
    field_index counts payload fields from 1 in catalogue order."""
    msg = MESSAGES_BY_NAME[name]
    problems = []
    for idx, f in enumerate(msg["fields"], 1):
        if f["type"] == "text" or f["name"] not in fields:
            continue
        v = fields[f["name"]]
        for x in (v if isinstance(v, (list, tuple)) else [v]):
            if x < f["range"][0] or x > f["range"][1]:
                problems.append((idx, f["name"], "value %d outside %r" % (x, f["range"])))
                break
    if msg["direction"] == "brain_to_spine" and not problems:
        # a command field with an enum must hold one of the enum's values (POSTURE pose 4 and 5 are not poses)
        for idx, f in enumerate(msg["fields"], 1):
            if "enum" in f and f["name"] in fields and fields[f["name"]] not in ENUMS[f["enum"]].values():
                problems.append((idx, f["name"], "value %d is not in enum %s" % (fields[f["name"]], f["enum"])))
                break
    if name == "JOINT_MOVE" and not problems:
        mask = fields["mask"]
        if fields["flags"] & 1 and (mask & 0x1C) != 0x1C:
            problems.append((2, "flags", "WORLD_HOLD needs H1, H2 and H3 in the mask"))
        for j, t in enumerate(fields["target_cdeg"]):
            if not (mask >> j) & 1 and t != 0:
                problems.append((5, "target_cdeg", "entry %d is not in the mask and must be 0" % j))
                break
    problems.sort(key=lambda p: p[0])
    return problems


# ------------------------------------------------------------------ frames

def encode_raw(msg_id, seq, payload=b"", check_size=True):
    """Frame arbitrary header and payload bytes. No catalogue checks; used for tests and negative vectors.
    check_size=False allows a payload longer than MAX_PAYLOAD (to build oversize test frames)."""
    raw = struct.pack("<BB", msg_id & 0xFF, seq & 0xFF) + bytes(payload)
    raw += struct.pack("<H", crc16(raw))
    return cobs_encode(raw, check_size) + bytes(bytearray([DELIMITER]))


def encode(name, fields=None, strict=True):
    """Build one wire frame. fields may carry "seq" (0..255, default 0)."""
    fields = dict(fields or {})
    if name not in MESSAGES_BY_NAME:
        raise ValueError("unknown message %r" % (name,))
    seq = fields.get("seq", 0)
    if isinstance(seq, bool) or not isinstance(seq, int) or not 0 <= seq <= 255:
        raise ValueError("seq must be 0..255")
    payload = encode_payload(name, fields, strict)
    return encode_raw(MESSAGES_BY_NAME[name]["id"], seq, payload)


def _decode_stuffed(stuffed, direction):
    """stuffed: the bytes between two delimiters (no zero byte)."""
    if len(stuffed) > MAX_STUFFED_FRAME:
        raise ProtocolError("OVERSIZE", "%d stuffed bytes, limit %d" % (len(stuffed), MAX_STUFFED_FRAME))
    raw = cobs_decode(stuffed)
    if len(raw) < MIN_RAW_FRAME:
        raise ProtocolError("TOO_SHORT", "%d raw bytes, need at least %d" % (len(raw), MIN_RAW_FRAME))
    body, got = raw[:-2], struct.unpack("<H", raw[-2:])[0]
    want = crc16(body)
    if got != want:
        raise ProtocolError("CRC", "frame carries 0x%04X, computed 0x%04X" % (got, want))
    msg_id, seq = struct.unpack("<BB", body[:2])
    msg = MESSAGES_BY_ID.get(msg_id)
    if msg is None:
        raise ProtocolError("UNKNOWN_ID", "id 0x%02X" % msg_id, msg_id, seq)
    if direction is not None and msg["direction"] != direction:
        raise ProtocolError("WRONG_DIRECTION", "%s is %s" % (msg["name"], msg["direction"]), msg_id, seq)
    try:
        fields = decode_payload(msg, body[2:])
    except ProtocolError as e:
        e.msg_id, e.seq = msg_id, seq
        raise
    fields["seq"] = seq
    return msg["name"], fields


def decode(frame, direction=None):
    """Decode exactly one wire frame (stuffed bytes followed by one 0x00).

    direction, when given, is "brain_to_spine" or "spine_to_brain": the direction the
    receiver expects. A valid frame for the other direction raises WRONG_DIRECTION.
    """
    frame = bytes(frame)
    body = frame[:-1] if frame[-1:] == b"\x00" else frame
    if b"\x00" in body:
        raise ValueError("decode() takes exactly one frame; use FrameReader for a byte stream")
    if len(body) > MAX_STUFFED_FRAME:
        raise ProtocolError("OVERSIZE", "%d stuffed bytes, limit %d" % (len(body), MAX_STUFFED_FRAME))
    if frame[-1:] != b"\x00":
        raise ProtocolError("TRUNCATED", "no 0x00 delimiter at the end")
    return _decode_stuffed(body, direction)


class FrameReader(object):
    """Streaming decoder. Feed it whatever the transport delivers.

    Empty frames (two delimiters in a row) are ignored. A frame longer than the
    limit produces one OVERSIZE error and everything up to the next delimiter is
    discarded. Counters: frames_ok, frames_bad.
    """

    def __init__(self, direction=None):
        self.direction = direction
        self._buf = bytearray()
        self._discard = False
        self.frames_ok = 0
        self.frames_bad = 0

    def feed(self, chunk):
        out = []
        for b in bytearray(chunk):
            if b == DELIMITER:
                if self._discard:
                    self._discard = False
                elif self._buf:
                    try:
                        out.append(_decode_stuffed(bytes(self._buf), self.direction))
                        self.frames_ok += 1
                    except ProtocolError as e:
                        out.append(e)
                        self.frames_bad += 1
                del self._buf[:]
            elif self._discard:
                pass
            elif len(self._buf) >= MAX_STUFFED_FRAME:
                del self._buf[:]
                self._discard = True
                self.frames_bad += 1
                out.append(ProtocolError("OVERSIZE", "more than %d bytes without a delimiter" % MAX_STUFFED_FRAME))
            else:
                self._buf.append(b)
        return out

    @property
    def pending(self):
        """Bytes of an incomplete frame held so far."""
        return len(self._buf)


# ------------------------------------------------- limit-table read-back

def joint_limits_fields(limits, joint, body_type):
    """JOINT_LIMITS payload fields the spine reports for one joint and body type."""
    msg = MESSAGES_BY_NAME["JOINT_LIMITS"]
    j = limits["joints"][joint]
    glide = limits["body_types"]["glide"]
    present = 1 if (j["assembly"] == "core" or body_type == glide) else 0
    out = {}
    for f in msg["fields"]:
        if f["name"] == "joint":
            out["joint"] = joint
        elif f["name"] == "present":
            out["present"] = present
        else:
            out[f["name"]] = j[f["name"]] if present else 0
    return out


def motion_limits_fields(limits):
    """MOTION_LIMITS payload fields, straight from limits.json 'motion'."""
    return dict((f["name"], limits["motion"][f["name"]]) for f in MESSAGES_BY_NAME["MOTION_LIMITS"]["fields"])


def safety_limits_fields(limits):
    """SAFETY_LIMITS payload fields, straight from limits.json 'safety'."""
    return dict((f["name"], limits["safety"][f["name"]]) for f in MESSAGES_BY_NAME["SAFETY_LIMITS"]["fields"])


def limits_blob(limits, body_type):
    """The 308 bytes limits_crc32 covers: JOINT_LIMITS payloads for joints 0..7, MOTION_LIMITS, SAFETY_LIMITS."""
    blob = b""
    for j in range(len(limits["joints"])):
        blob += encode_payload("JOINT_LIMITS", joint_limits_fields(limits, j, body_type))
    blob += encode_payload("MOTION_LIMITS", motion_limits_fields(limits))
    blob += encode_payload("SAFETY_LIMITS", safety_limits_fields(limits))
    return blob


def limits_crc32(limits, body_type):
    """CRC-32 (ISO-HDLC, as zlib.crc32) over the JOINT_LIMITS payloads for joints 0..7,
    then the MOTION_LIMITS payload, then the SAFETY_LIMITS payload, for the given body type."""
    return zlib.crc32(limits_blob(limits, body_type)) & 0xFFFFFFFF


# ------------------------------------------------- extended limits (PROTOCOL.md 9.5)

def limits_path_get(limits, path):
    """The limits.json figure at a LIMITS_EXT path such as 'joints[3].hard_min_cdeg' or 'poses.tuck_cdeg[2]'."""
    node = limits
    for part in path.split("."):
        key = part.split("[")[0]
        node = node[key]
        for idx in part.split("[")[1:]:
            node = node[int(idx.rstrip("]"))]
    return node


def limits_ext_values(limits):
    """Every LIMITS_EXT figure, in wire order, read from its path (not from the copy stored next to the path)."""
    return [limits_path_get(limits, path) for path, _ in limits["limits_ext"]["fields"]]


def limits_ext_page_fields(limits, page):
    """LIMITS_EXT payload fields for one page."""
    ext = limits["limits_ext"]
    n = ext["page_values"]
    vals = limits_ext_values(limits)[page * n:(page + 1) * n]
    return {"page": page, "pages": ext["pages"], "count": len(vals), "values": vals + [0] * (n - len(vals))}


def limits_ext_crc32(limits, body_type):
    """CRC-32 (zlib) over the limits_crc32 bytes followed by every LIMITS_EXT value as little-endian i32."""
    vals = limits_ext_values(limits)
    return zlib.crc32(limits_blob(limits, body_type) + struct.pack("<%di" % len(vals), *vals)) & 0xFFFFFFFF


# ------------------------------------------------- versions at HELLO (PROTOCOL.md 5.1 to 5.3)

PROTO_MINOR_MIN = CONSTANTS["proto_minor_min"]
HELLO_ACK_V20_SIZE = CONSTANTS["hello_ack_v20_size"]


def spine_hello_result(brain_major, brain_minor, alive=True):
    """HELLO_ACK result the spine gives to a HELLO in any state but BOOT."""
    if brain_major != PROTO_MAJOR or brain_minor < PROTO_MINOR_MIN:
        return "ERR_VERSION"
    if not alive:
        return "ERR_NO_LINK"
    return "OK"


def brain_hello_ack_verdict(payload, limits, body_type):
    """What a protocol 2.1 brain does with a HELLO_ACK payload (bytes after the header).

    OLD_SPINE: a 27-byte HELLO_ACK is a 2.0 spine; the brain stops HELLO and heartbeats and refuses to run.
    BAD_LENGTH: any other wrong length (dropped, HELLO repeated).
    REFUSED: result is not OK (ERR_VERSION, ERR_NO_LINK); HELLO repeated.
    LIMITS_MISMATCH / LIMITS_EXT_MISMATCH: the link is up, but the brain takes no motion lease.
    OK: the link is up and both checksums equal the brain's own limits.json."""
    msg = MESSAGES_BY_NAME["HELLO_ACK"]
    if len(payload) == HELLO_ACK_V20_SIZE:
        return "OLD_SPINE"
    if len(payload) != msg["payload_size_max"]:
        return "BAD_LENGTH"
    f = decode_payload(msg, payload)
    if f["result"] != ENUMS["result"]["OK"]:
        return "REFUSED"
    if f["proto_major"] != PROTO_MAJOR or f["proto_minor"] < PROTO_MINOR_MIN:
        return "OLD_SPINE"
    if f["limits_crc32"] != limits_crc32(limits, body_type):
        return "LIMITS_MISMATCH"
    if f["limits_ext_crc32"] != limits_ext_crc32(limits, body_type):
        return "LIMITS_EXT_MISMATCH"
    return "OK"


# ------------------------------------------------- revision C wheel rules (PROTOCOL.md 7.3, 8.5, 8.6, 13.3, 13.4)

POSTURE_NAMES = dict((v, k) for k, v in ENUMS["posture"].items())


def _inhibit(*names):
    b = BITFIELDS["inhibit"]
    out = 0
    for n in names:
        out |= 1 << b[n]
    return out


def wheel_blocking_bits(name, fields):
    """Inhibit bits that block this WHEEL_MOVE or WHEEL_VELOCITY (check C8)."""
    flags = fields.get("flags", 0)
    mf = BITFIELDS["motion_flags"]
    bits = _inhibit("HELD", "TILT", "SLOPE", "BACK_TOUCH", "HATCH_OPEN", "THERMAL_SIT")
    if not (flags >> mf["DOCK_APPROACH"]) & 1:
        bits |= _inhibit("BATTERY_LOW")
    if not (flags >> mf["LEAVE_DOCK"]) & 1:
        bits |= _inhibit("ON_PAD")
    if name == "WHEEL_MOVE":
        fwd, rev, turn = fields["distance_mm"] > 0, fields["distance_mm"] < 0, fields["turn_cdeg"] != 0
    else:
        fwd, rev, turn = fields["v_mm_s"] > 0, fields["v_mm_s"] < 0, fields["yaw_rate_cdps"] != 0
    if fwd:
        bits |= _inhibit("CLIFF_BOW", "BUMPER")
    if rev or turn:
        bits |= _inhibit("CLIFF_STERN")
    return bits


def wheel_command_check(limits, name, fields, st):
    """Checks C8, C9 and C9a and the caps of a WHEEL_MOVE or WHEEL_VELOCITY that passed C1 to C7.

    st: {"inhibit": bits, "posture": enum value, "slope_mode": bool, "floor_confirmed": bool, "allowance_mm": int}.
    Returns (result name, detail, caps) with caps = {"speed_mm_s", "yaw_dps", "boost"} in force for this command;
    result is OK or OK_CLAMPED (detail = clamp_detail_wheels bits) when the command passes these checks."""
    m, r = limits["motion"], limits["rules"]
    blocking = st.get("inhibit", 0) & wheel_blocking_bits(name, fields)
    if blocking:
        return "ERR_INHIBIT", blocking & 0xFFFF, None
    posture = st["posture"]
    if not (r["travel_posture_mask"] >> posture) & 1 or posture > 2:
        return "ERR_POSTURE", posture, None
    allowance = st.get("allowance_mm", 0)
    if name == "WHEEL_MOVE":
        v, turn = fields["distance_mm"], fields["turn_cdeg"]
        rev = v < 0
        if rev and (turn != 0 or -v > allowance):
            return "ERR_REVERSE_NOT_RETRACE", allowance, None
        want_v, want_yaw = fields["speed_mm_s"], fields["yaw_rate_dps"]
        arc = False
    else:
        v, yaw_c = fields["v_mm_s"], fields["yaw_rate_cdps"]
        rev = v < 0
        if rev and (yaw_c != 0 or allowance <= 0):
            return "ERR_REVERSE_NOT_RETRACE", allowance, None
        want_v = abs(v)
        want_yaw = abs(yaw_c)
        arc = v > 0 and yaw_c != 0
    slope = st.get("slope_mode", False)
    if rev:
        speed_cap, boost = m["wheel_speed_rev_mm_s"], 0
    elif slope:
        speed_cap, boost = r["slope_mode_speed_mm_s"], r["slope_mode_boost"]
    elif arc:
        speed_cap, boost = r["arc_wheel_speed_mm_s"], r["arc_boost"]
    elif st.get("floor_confirmed", False):
        speed_cap, boost = m["wheel_speed_fwd_confirmed_mm_s"], 1
    else:
        speed_cap, boost = m["wheel_speed_fwd_mm_s"], 0
    if name == "WHEEL_MOVE":
        # the yaw field of WHEEL_MOVE is the rate of its turn on the spot (a reverse WHEEL_MOVE has no turn, C9a)
        yaw_cap = r["slope_mode_spin_dps"] if slope else m["yaw_rate_dps"]
    elif rev:
        yaw_cap = r["reverse_yaw_dps"]
    elif arc:
        yaw_cap = min(r["arc_yaw_dps"], r["slope_mode_spin_dps"]) if slope else r["arc_yaw_dps"]
    else:
        yaw_cap = r["slope_mode_spin_dps"] if slope else m["yaw_rate_dps"]
    cw = BITFIELDS["clamp_detail_wheels"]
    clamped = 0
    if want_v > speed_cap:
        clamped |= 1 << cw["SPEED"]
    yaw_scale = 1 if name == "WHEEL_MOVE" else 100
    if want_yaw > yaw_cap * yaw_scale:
        clamped |= 1 << cw["YAW_RATE"]
    caps = {"speed_mm_s": speed_cap, "yaw_dps": yaw_cap, "boost": boost}
    return ("OK_CLAMPED" if clamped else "OK"), clamped, caps


def knock_gate(limits, build_flags):
    """KNOCK while the knock is bench-gated off (rules.knock_enabled = 0): refused with ERR_DEV_ONLY (check C4) unless the
    host build, or a development build with the jumper fitted. Returns None when the knock may run."""
    bf = BITFIELDS["build_flags"]
    if limits["rules"]["knock_enabled"]:
        return None
    if (build_flags >> bf["HOST_BUILD"]) & 1:
        return None
    if (build_flags >> bf["DEV_BUILD"]) & 1 and (build_flags >> bf["DEV_JUMPER"]) & 1:
        return None
    return "ERR_DEV_ONLY", 0


def posture_slope_check(limits, pose, slope_mode):
    """POSTURE in slope mode: a pose outside slope_mode_posture_mask is refused with ERR_POSTURE (detail = pose).
    Returns None when slope mode does not refuse it."""
    if slope_mode and pose <= 2 and not (limits["rules"]["slope_mode_posture_mask"] >> pose) & 1:
        return "ERR_POSTURE", pose
    return None


class SlopeMode(object):
    """Slope mode (PROTOCOL.md 13.3). step() takes the R24 errors e_p, e_r in cdeg and the time step in ms."""

    def __init__(self, limits):
        r = limits["rules"]
        self.on2 = r["slope_mode_on_cdeg"] ** 2
        self.off2 = r["slope_mode_off_cdeg"] ** 2
        self.on_ms = r["slope_mode_on_persist_ms"]
        self.off_ms = r["slope_mode_off_persist_ms"]
        self.on = False
        self._over = 0
        self._under = 0

    def step(self, e_p, e_r, dt_ms):
        s2 = e_p * e_p + e_r * e_r
        if not self.on:
            self._over = self._over + dt_ms if s2 >= self.on2 else 0
            if s2 >= self.on2 and self._over >= self.on_ms:
                self.on, self._under = True, 0
        else:
            self._under = self._under + dt_ms if s2 < self.off2 else 0
            if self._under >= self.off_ms:
                self.on, self._over = False, 0
        return self.on


class Retrace(object):
    """Retrace allowance (PROTOCOL.md 13.4): straight forward driving builds it, up to retrace_allowance_max_mm;
    reversing uses it; a turn, slip, TALL, sit, pick-up, power-up or body change clears it."""

    CLEARED_BY = ("TURN", "ARC", "SLIP", "TALL", "SIT", "PICK_UP", "MOTOR_ENABLE_LOW", "POWER_UP", "BODY_CHANGE")

    def __init__(self, limits):
        r = limits["rules"]
        self.max = r["retrace_allowance_max_mm"]
        self.tol = r["retrace_heading_tol_cdeg"]
        self.slip_permille = r["retrace_slip_permille"]
        self.slip_cdeg = r["retrace_slip_cdeg"]
        self.allowance = 0

    def forward(self, mm, heading_change_cdeg=0):
        if abs(heading_change_cdeg) > self.tol:
            self.allowance = 0
        else:
            self.allowance = min(self.max, self.allowance + mm)
        return self.allowance

    def reverse(self, mm):
        self.allowance = max(0, self.allowance - mm)
        return self.allowance

    def odometry_check(self, odo_mm, imu_mm, odo_cdeg, imu_cdeg):
        """Wheel slip: odometry and inertial figures differ by more than 10 percent or 3 deg."""
        if abs(odo_mm - imu_mm) * 1000 > self.slip_permille * max(abs(imu_mm), 1) or abs(odo_cdeg - imu_cdeg) > self.slip_cdeg:
            self.allowance = 0
        return self.allowance

    def clear(self, cause):
        assert cause in self.CLEARED_BY, cause
        self.allowance = 0


CLIFF_ROWS = ("bow", "bow", "stern", "stern", "side", "side")   # cliff_sensors bit order


def cliff_trigger_dmm(limits, row, posture):
    """Trigger distance (0.1 mm) of one sensor row for posture SIT 0, STAND 1 or TALL 2."""
    if row == "side":
        return limits["rules"]["cliff_trigger_side_dmm"][posture]
    return limits["motion"]["cliff_trigger_dmm"][(0 if row == "bow" else 3) + posture]


def cliff_evaluate(limits, posture, cliff_mm, stale_ms):
    """One evaluation of the six cliff sensors after the confirming reading (PROTOCOL.md 13.5).

    cliff_mm: six readings in mm, 255 = no reading. stale_ms: per sensor, time since its counter last advanced.
    Returns {"sensors": cliff_sensors bits that trip, "inhibit": bits raised, "reason": reason name or None,
    "fault": True when a stale sensor has reached the CLIFF_SENSOR fault time}."""
    r = limits["rules"]
    tripped = 0
    no_reading = 0
    fault = False
    for i, mm in enumerate(cliff_mm):
        stale = stale_ms[i] >= r["cliff_stale_ms"]
        if stale_ms[i] >= r["cliff_stale_ms"] + r["cliff_stale_fault_ms"]:
            fault = True
        if mm == 255 or stale:
            tripped |= 1 << i
            no_reading |= 1 << i
        elif mm * 10 > cliff_trigger_dmm(limits, CLIFF_ROWS[i], posture):
            tripped |= 1 << i
    inh = 0
    if tripped & 0b000011:
        inh |= _inhibit("CLIFF_BOW")
    if tripped & 0b001100:
        inh |= _inhibit("CLIFF_STERN")
    if tripped & 0b110000:
        inh |= _inhibit("CLIFF_BOW", "CLIFF_STERN")
    if not tripped:
        reason = None
    elif tripped & ~no_reading & 0b110000:
        reason = "CLIFF_SIDE"
    elif tripped & ~no_reading:
        reason = "CLIFF"
    else:
        reason = "NO_FLOOR"
    return {"sensors": tripped, "inhibit": inh, "reason": reason, "fault": fault}


def backoff_mm(limits, posture, allowance_mm):
    """Longest reflex back-off after a cliff stop (PROTOCOL.md 13.5): by pose, inside the retrace allowance; without an
    allowance only when backoff_no_allowance_enabled (bench gate, 0 in this build)."""
    r = limits["rules"]
    by_pose = (r["backoff_sit_mm"], r["backoff_stand_mm"], r["backoff_tall_mm"])[posture]
    if allowance_mm > 0:
        return min(by_pose, allowance_mm)
    return by_pose if r["backoff_no_allowance_enabled"] else 0


# ------------------------------------------------- neck and head envelope (PROTOCOL.md 8.12)

ENVELOPE_JOINTS = ("N1", "N2", "H1", "H2", "H3")   # wire indices 0 to 4


def envelope_violation(safety, point):
    """Bits of bitfield 'envelope_violation' that the five-joint point (cdeg: N1, N2, H1, H2, H3) breaks; 0 = inside.
    Integer arithmetic only. safety is limits.json 'safety' (or a SAFETY_LIMITS payload as a dict)."""
    b = BITFIELDS["envelope_violation"]
    n1, n2, h1, h2, h3 = point
    s = safety
    bits = 0
    if not s["env_n1_min_cdeg"] <= n1 <= s["env_n1_max_cdeg"]:
        bits |= 1 << b["N1_RANGE"]
    if not s["env_n2_min_cdeg"] <= n2 <= s["env_n2_max_cdeg"]:
        bits |= 1 << b["N2_RANGE"]
    if n1 + n2 > s["env_n1_n2_sum_max_cdeg"]:
        bits |= 1 << b["N1_N2_SUM"]
    if not s["env_h1_min_cdeg"] <= h1 <= s["env_h1_max_cdeg"]:
        bits |= 1 << b["H1_RANGE"]
    if h2 < s["env_h2_min_cdeg"]:
        bits |= 1 << b["H2_LOW"]
    if 1000 * h2 > 1000 * s["env_h2_max_base_cdeg"] - s["env_h2_per_abs_h1_permille"] * abs(h1) \
            - s["env_h2_per_abs_h3_permille"] * abs(h3):
        bits |= 1 << b["H2_HIGH"]
    if not s["env_h3_min_cdeg"] <= h3 <= s["env_h3_max_cdeg"]:
        bits |= 1 << b["H3_RANGE"]
    return bits


def joint_move_envelope(limits, current, ends, fields, jumper=False):
    """Reference for check C14 of PROTOCOL.md section 7.3 on a JOINT_MOVE that passed C1 to C13.

    current: commanded positions of N1, N2, H1, H2, H3 (cdeg) in the tick the command is processed.
    ends:    for each of those joints, the target its running motion ends at (equal to current when none runs).
    fields:  the JOINT_MOVE fields. jumper: True when both DEV_BUILD and DEV_JUMPER are set.
    Returns (result name, detail, check point). The check point is what the test was applied to."""
    mask = fields["mask"]
    joints = limits["joints"]
    point = []
    clamped = 0
    for i in range(5):
        if (mask >> i) & 1:
            t = fields["target_cdeg"][i]
            c = max(joints[i]["min_cdeg"], min(joints[i]["max_cdeg"], t))
            if c != t:
                clamped |= 1 << i
            point.append(c)
        else:
            point.append(ends[i])
    if mask & 0x1F and not jumper:
        if envelope_violation(limits["safety"], current):
            return "ERR_OUT_OF_ENVELOPE", 1 << BITFIELDS["envelope_violation"]["CURRENT_OUTSIDE"], point
        bad = envelope_violation(limits["safety"], point)
        if bad:
            return "ERR_OUT_OF_ENVELOPE", bad, point
    t1 = fields["target_cdeg"][5]
    if mask & 0x20 and t1 != max(joints[5]["min_cdeg"], min(joints[5]["max_cdeg"], t1)):
        clamped |= 1 << 5
    return ("OK_CLAMPED" if clamped else "OK"), clamped, point


# ------------------------------------------------- keel identity memory (PROTOCOL.md section 17)

def identity_image(layout, body_type, hw_rev, serial, magic=None, version=None, crc_xor=0):
    """Header bytes 0 to 16 of a keel identity memory. magic, version and crc_xor let tests build bad images."""
    head = bytes(magic if magic is not None else layout["magic"])
    head += bytes([layout["layout_version"] if version is None else version, body_type, hw_rev]) + bytes(serial)
    assert len(head) == layout["offset_crc32"]
    crc = (zlib.crc32(head) & 0xFFFFFFFF) ^ crc_xor
    return head + struct.pack("<I", crc)


def identity_parse(layout, image, present=True, answered=True):
    """What HELLO_ACK reports for an identity memory: dict identity_status, body_type, body_hw_rev, body_serial."""
    none = {"body_hw_rev": 0, "body_serial": [0] * layout["serial_len"]}
    if not present:
        return dict(none, identity_status="NOT_PRESENT", body_type=0)
    if not answered or image is None or len(image) < layout["header_len"]:
        return dict(none, identity_status="READ_ERROR", body_type=255)
    image = bytes(image)
    n = layout["offset_crc32"]
    crc_ok = struct.unpack("<I", image[n:n + 4])[0] == (zlib.crc32(image[:n]) & 0xFFFFFFFF)
    if list(image[:2]) != list(layout["magic"]) or image[layout["offset_layout_version"]] != layout["layout_version"] or not crc_ok:
        return dict(none, identity_status="BAD_CHECKSUM", body_type=255)
    t = image[layout["offset_body_type"]]
    if t not in (1, 2):
        return dict(none, identity_status="UNKNOWN_TYPE", body_type=255)
    o = layout["offset_serial"]
    return {"identity_status": "OK", "body_type": t, "body_hw_rev": image[layout["offset_hw_rev"]],
            "body_serial": list(image[o:o + layout["serial_len"]])}


# -------------------------------------------------------------- transport

def parse_transport_url(url):
    """Accepted forms:
        /dev/ttyACM0            a serial device path (anything starting with "/")
        tcp://host:port         the host-built controller; port defaults to DEFAULT_TCP_PORT
        tcp://[::1]:port        IPv6 literal
    Returns {"kind": "serial", "path": ...} or {"kind": "tcp", "host": ..., "port": ...}."""
    if not isinstance(url, str) or not url:
        raise ValueError("empty transport URL")
    if url.startswith("/"):
        return {"kind": "serial", "path": url}
    if url.startswith("tcp://"):
        rest = url[len("tcp://"):]
        if rest.startswith("["):
            end = rest.find("]")
            if end < 0:
                raise ValueError("bad IPv6 literal in %r" % url)
            host, rest = rest[1:end], rest[end + 1:]
            port = rest[1:] if rest.startswith(":") else ""
            if rest and not rest.startswith(":"):
                raise ValueError("bad transport URL %r" % url)
        else:
            host, _, port = rest.partition(":")
        if not host:
            raise ValueError("no host in %r" % url)
        if port == "":
            port_n = DEFAULT_TCP_PORT
        else:
            if not port.isdigit() or not 1 <= int(port) <= 65535:
                raise ValueError("bad port in %r" % url)
            port_n = int(port)
        return {"kind": "tcp", "host": host, "port": port_n}
    raise ValueError("transport must be a device path starting with '/' or tcp://host:port, got %r" % url)


# ---------------------------------------------------------------- selftest

def _selftest():
    assert crc16(b"123456789") == 0x29B1
    assert cobs_decode(cobs_encode(b"\x00\x01\x00\x00\x02")) == b"\x00\x01\x00\x00\x02"
    f = encode("HELLO", {"seq": 1, "proto_major": PROTO_MAJOR, "proto_minor": PROTO_MINOR})
    assert decode(f) == ("HELLO", {"seq": 1, "proto_major": PROTO_MAJOR, "proto_minor": PROTO_MINOR})
    r = FrameReader()
    got = r.feed(f[:3]) + r.feed(f[3:] + f)
    assert len(got) == 2 and got[0] == got[1]
    lim = json.load(open(os.path.join(_HERE, "limits.json")))
    assert len(limits_blob(lim, 1)) == 308
    assert limits_ext_values(lim) == [v for _, v in lim["limits_ext"]["fields"]]
    print("ref_codec selftest ok: protocol %d.%d, %d messages, HELLO frame %s"
          % (PROTO_MAJOR, PROTO_MINOR, len(MESSAGES_BY_NAME), f.hex()))


if __name__ == "__main__":
    import sys
    if "--selftest" in sys.argv:
        _selftest()
    else:
        print(__doc__)
