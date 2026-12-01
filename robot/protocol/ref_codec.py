#!/usr/bin/env python3
"""Reference encoder and decoder for the Risha brain-to-spine link.

Dependency-free (standard library only) and driven entirely by messages.json,
which must sit next to this file. PROTOCOL.md is the normative text; this file
is the executable form of its sections 3 (framing), 4 (types) and 9.3
(limit-table checksum).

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
    limits_crc32(limits, body_type)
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


def limits_crc32(limits, body_type):
    """CRC-32 (ISO-HDLC, as zlib.crc32) over the JOINT_LIMITS payloads for joints 0..7
    followed by the MOTION_LIMITS payload, for the given body type."""
    blob = b""
    for j in range(len(limits["joints"])):
        blob += encode_payload("JOINT_LIMITS", joint_limits_fields(limits, j, body_type))
    blob += encode_payload("MOTION_LIMITS", motion_limits_fields(limits))
    return zlib.crc32(blob) & 0xFFFFFFFF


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
    print("ref_codec selftest ok: protocol %d.%d, %d messages, HELLO frame %s"
          % (PROTO_MAJOR, PROTO_MINOR, len(MESSAGES_BY_NAME), f.hex()))


if __name__ == "__main__":
    import sys
    if "--selftest" in sys.argv:
        _selftest()
    else:
        print(__doc__)
