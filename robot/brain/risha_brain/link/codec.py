"""Codec for the Risha spine link, driven by protocol/messages.json.

Written from PROTOCOL.md sections 3, 4 and 9.3; it shares no code with protocol/ref_codec.py and is
checked against every vector in protocol/vectors.json (tests/test_codec_vectors.py).

    encode(name, fields, strict=True) -> bytes       one wire frame, 0x00 delimiter included
    decode(frame, direction=None) -> (name, fields)  raises ProtocolError(.code)
    FrameReader(direction).feed(chunk) -> [(name, fields) | ProtocolError, ...]
    validate(name, fields) -> [(index, field, problem)]   the ERR_RANGE check, 1-based index
"""
from __future__ import annotations

import struct
import zlib
from typing import Any

from ..paths import load_messages

CATALOGUE = load_messages()

_FR = CATALOGUE["framing"]
DELIMITER = _FR["delimiter"]
MAX_PAYLOAD = _FR["max_payload"]
MAX_RAW_FRAME = _FR["max_raw_frame"]
MAX_STUFFED_FRAME = _FR["max_stuffed_frame"]
MAX_WIRE_FRAME = _FR["max_wire_frame"]
MIN_RAW_FRAME = _FR["min_raw_frame"]
PROTO_MAJOR = CATALOGUE["protocol"]["major"]
PROTO_MINOR = CATALOGUE["protocol"]["minor"]
CONSTANTS = CATALOGUE["constants"]
DEFAULT_TCP_PORT = CONSTANTS["default_tcp_port"]
ENUMS: dict[str, dict[str, int]] = CATALOGUE["enums"]
BITFIELDS: dict[str, dict[str, int]] = CATALOGUE["bitfields"]
MESSAGES_BY_NAME = {m["name"]: m for m in CATALOGUE["messages"]}
MESSAGES_BY_ID = {m["id"]: m for m in CATALOGUE["messages"]}
BRAIN_TO_SPINE = "brain_to_spine"
SPINE_TO_BRAIN = "spine_to_brain"

_TYPES = CATALOGUE["types"]
_STRUCT = {"u8": "B", "i8": "b", "u16": "H", "i16": "h", "u32": "I", "i32": "i"}
_CRC = _FR["crc"]
_CRC_POLY = int(_CRC["poly"], 16)
_CRC_INIT = int(_CRC["init"], 16)

ERROR_CODES = ("OVERSIZE", "TRUNCATED", "STUFFING", "TOO_SHORT", "CRC",
               "UNKNOWN_ID", "WRONG_DIRECTION", "BAD_LENGTH")
# errors that add to the receive error counter (PROTOCOL.md 3.5)
COUNTED_ERRORS = frozenset(("OVERSIZE", "STUFFING", "TOO_SHORT", "CRC"))


class ProtocolError(Exception):
    """A frame that cannot be decoded. .code is one of ERROR_CODES.

    msg_id, seq and payload_len are set when the checksum was good (UNKNOWN_ID, WRONG_DIRECTION,
    BAD_LENGTH), so a receiver can answer the sender."""

    def __init__(self, code: str, detail: str = "", msg_id: int | None = None,
                 seq: int | None = None, payload_len: int | None = None):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code
        self.detail = detail
        self.msg_id = msg_id
        self.seq = seq
        self.payload_len = payload_len


# ------------------------------------------------------------------ enums

def enum_value(table: str, name: str) -> int:
    return ENUMS[table][name]


_ENUM_NAMES = {t: {v: k for k, v in d.items()} for t, d in ENUMS.items()}


def enum_name(table: str, value: int) -> str:
    """Name of an enum value; unknown values (a newer minor version) come back as 'UNKNOWN_<n>'."""
    return _ENUM_NAMES[table].get(value, f"UNKNOWN_{value}")


def bit(table: str, name: str) -> int:
    return 1 << BITFIELDS[table][name]


def mask_of(table: str, names) -> int:
    m = 0
    for n in names:
        m |= 1 << BITFIELDS[table][n]
    return m


def bit_names(table: str, value: int) -> list[str]:
    """Names of the set bits, lowest first; bits the catalogue does not name are 'BIT<n>'."""
    known = {v: k for k, v in BITFIELDS[table].items()}
    out = []
    n = 0
    while value >> n:
        if (value >> n) & 1:
            out.append(known.get(n, f"BIT{n}"))
        n += 1
    return out


# -------------------------------------------------------------------- CRC

def _crc_table() -> list[int]:
    table = []
    for i in range(256):
        c = i << 8
        for _ in range(8):
            c = ((c << 1) ^ _CRC_POLY) & 0xFFFF if c & 0x8000 else (c << 1) & 0xFFFF
        table.append(c)
    return table


_CRC_TABLE = _crc_table()


def crc16(data: bytes, crc: int = _CRC_INIT) -> int:
    """CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF, no reflection, no final XOR)."""
    for b in data:
        crc = ((crc << 8) & 0xFFFF) ^ _CRC_TABLE[(crc >> 8) ^ b]
    return crc


# ------------------------------------------------------------------- COBS

def cobs_encode(raw: bytes, check_size: bool = True) -> bytes:
    if check_size and len(raw) > MAX_RAW_FRAME:
        raise ValueError(f"raw frame of {len(raw)} bytes exceeds {MAX_RAW_FRAME}")
    out = bytearray()
    for piece in bytes(raw).split(b"\x00"):
        if len(piece) > 253:
            raise ValueError("a run of more than 253 non-zero bytes cannot occur in this protocol")
        out.append(len(piece) + 1)
        out += piece
    return bytes(out)


def cobs_decode(stuffed: bytes) -> bytes:
    out = bytearray()
    i, n = 0, len(stuffed)
    while i < n:
        code = stuffed[i]
        if code == 0:
            raise ProtocolError("STUFFING", "zero byte inside a frame")
        if i + code > n:
            raise ProtocolError("STUFFING", f"code byte {code} at offset {i} runs past the end")
        out += stuffed[i + 1:i + code]
        i += code
        if i < n:
            out.append(0)
    return bytes(out)


# --------------------------------------------------------------- payloads

def _check_int(f: dict, v: Any, strict: bool) -> int:
    if isinstance(v, bool) or not isinstance(v, int):
        raise ValueError(f"field {f['name']} must be an integer, got {v!r}")
    t = _TYPES[f["type"]]
    if not t["min"] <= v <= t["max"]:
        raise ValueError(f"field {f['name']} value {v} does not fit {f['type']}")
    if strict and not f["range"][0] <= v <= f["range"][1]:
        raise ValueError(f"field {f['name']} value {v} outside catalogue range {f['range']}")
    return v


def encode_payload(name: str, fields: dict, strict: bool = True) -> bytes:
    msg = MESSAGES_BY_NAME[name]
    extra = set(fields) - {f["name"] for f in msg["fields"]} - {"seq"}
    if extra:
        raise ValueError(f"{name} has no field(s) {', '.join(sorted(extra))}")
    out = bytearray()
    for f in msg["fields"]:
        if f["name"] not in fields:
            raise ValueError(f"{name}: missing field {f['name']}")
        v = fields[f["name"]]
        if f["type"] == "text":
            if not isinstance(v, str) or any(not 0x20 <= ord(c) <= 0x7E for c in v):
                raise ValueError(f"field {f['name']} must be printable ASCII text")
            if len(v) > f["max_len"]:
                raise ValueError(f"field {f['name']} longer than {f['max_len']}")
            out += v.encode("ascii")
            continue
        count = f.get("count")
        if count is None:
            out += struct.pack("<" + _STRUCT[f["type"]], _check_int(f, v, strict))
        else:
            if not isinstance(v, (list, tuple)) or len(v) != count:
                raise ValueError(f"field {f['name']} needs a list of {count} values")
            out += struct.pack(f"<{count}{_STRUCT[f['type']]}", *[_check_int(f, x, strict) for x in v])
    if strict:
        problems = validate(name, fields)
        if problems:
            raise ValueError(f"{name}: " + "; ".join(f"{p[1]} {p[2]}" for p in problems))
    return bytes(out)


def decode_payload(msg: dict, payload: bytes) -> dict:
    if not msg["payload_size_min"] <= len(payload) <= msg["payload_size_max"]:
        raise ProtocolError("BAD_LENGTH", f"{msg['name']} payload is {len(payload)} bytes",
                            payload_len=len(payload))
    fields: dict[str, Any] = {}
    off = 0
    for f in msg["fields"]:
        if f["type"] == "text":
            fields[f["name"]] = "".join(chr(b) if 0x20 <= b <= 0x7E else "?" for b in payload[off:])
            off = len(payload)
            continue
        size = _TYPES[f["type"]]["size"]
        count = f.get("count")
        n = count if count is not None else 1
        vals = struct.unpack_from(f"<{n}{_STRUCT[f['type']]}", payload, off)
        off += size * n
        fields[f["name"]] = list(vals) if count is not None else vals[0]
    return fields


def validate(name: str, fields: dict) -> list[tuple[int, str, str]]:
    """The checks behind ERR_RANGE: catalogue ranges, then the cross-field rules of section 8.

    Returns (1-based field index, field name, problem), lowest index first; empty when acceptable."""
    msg = MESSAGES_BY_NAME[name]
    problems = []
    for idx, f in enumerate(msg["fields"], 1):
        if f["type"] == "text" or f["name"] not in fields:
            continue
        v = fields[f["name"]]
        for x in (v if isinstance(v, (list, tuple)) else (v,)):
            if not f["range"][0] <= x <= f["range"][1]:
                problems.append((idx, f["name"], f"value {x} outside {f['range']}"))
                break
    if msg["direction"] == BRAIN_TO_SPINE and not problems:
        # a command field with an enum must hold one of its values (POSTURE pose 4 and 5 are posture
        # readings, not poses: PROTOCOL.md 8.4, ERR_RANGE detail 1)
        for idx, f in enumerate(msg["fields"], 1):
            if "enum" in f and f["name"] in fields and fields[f["name"]] not in ENUMS[f["enum"]].values():
                problems.append((idx, f["name"], f"value {fields[f['name']]} is not in enum {f['enum']}"))
                break
    if name == "JOINT_MOVE" and not problems:
        mask = fields["mask"]
        head = mask_of("joint_mask", ("H1", "H2", "H3"))
        if fields["flags"] & bit("joint_move_flags", "WORLD_HOLD") and (mask & head) != head:
            problems.append((2, "flags", "WORLD_HOLD needs H1, H2 and H3 in the mask"))
        for j, t in enumerate(fields["target_cdeg"]):
            if not (mask >> j) & 1 and t != 0:
                problems.append((5, "target_cdeg", f"entry {j} is not in the mask and must be 0"))
                break
    problems.sort(key=lambda p: p[0])
    return problems


# ----------------------------------------------------------------- frames

def encode_raw(msg_id: int, seq: int, payload: bytes = b"", check_size: bool = True) -> bytes:
    """Frame arbitrary bytes (no catalogue checks)."""
    raw = bytes((msg_id & 0xFF, seq & 0xFF)) + bytes(payload)
    raw += struct.pack("<H", crc16(raw))
    return cobs_encode(raw, check_size) + bytes((DELIMITER,))


def encode(name: str, fields: dict | None = None, strict: bool = True) -> bytes:
    fields = dict(fields or {})
    if name not in MESSAGES_BY_NAME:
        raise ValueError(f"unknown message {name!r}")
    seq = fields.get("seq", 0)
    if isinstance(seq, bool) or not isinstance(seq, int) or not 0 <= seq <= 255:
        raise ValueError("seq must be 0..255")
    return encode_raw(MESSAGES_BY_NAME[name]["id"], seq, encode_payload(name, fields, strict))


def _decode_stuffed(stuffed: bytes, direction: str | None) -> tuple[str, dict]:
    if len(stuffed) > MAX_STUFFED_FRAME:
        raise ProtocolError("OVERSIZE", f"{len(stuffed)} stuffed bytes")
    raw = cobs_decode(stuffed)
    if len(raw) < MIN_RAW_FRAME:
        raise ProtocolError("TOO_SHORT", f"{len(raw)} raw bytes")
    body = raw[:-2]
    got = raw[-2] | (raw[-1] << 8)
    want = crc16(body)
    if got != want:
        raise ProtocolError("CRC", f"frame carries 0x{got:04X}, computed 0x{want:04X}")
    msg_id, seq = body[0], body[1]
    plen = len(body) - 2
    msg = MESSAGES_BY_ID.get(msg_id)
    if msg is None:
        raise ProtocolError("UNKNOWN_ID", f"id 0x{msg_id:02X}", msg_id, seq, plen)
    if direction is not None and msg["direction"] != direction:
        raise ProtocolError("WRONG_DIRECTION", f"{msg['name']} is {msg['direction']}", msg_id, seq, plen)
    try:
        fields = decode_payload(msg, body[2:])
    except ProtocolError as e:
        e.msg_id, e.seq = msg_id, seq
        raise
    fields["seq"] = seq
    return msg["name"], fields


def decode(frame: bytes, direction: str | None = None) -> tuple[str, dict]:
    """Decode exactly one wire frame (stuffed bytes then one 0x00)."""
    frame = bytes(frame)
    body = frame[:-1] if frame[-1:] == b"\x00" else frame
    if b"\x00" in body:
        raise ValueError("decode() takes exactly one frame; use FrameReader for a byte stream")
    if len(body) > MAX_STUFFED_FRAME:
        raise ProtocolError("OVERSIZE", f"{len(body)} stuffed bytes")
    if frame[-1:] != b"\x00":
        raise ProtocolError("TRUNCATED", "no 0x00 delimiter at the end")
    return _decode_stuffed(body, direction)


class FrameReader:
    """Streaming decoder with a bounded buffer (125 bytes). Feed it whatever the transport delivers."""

    def __init__(self, direction: str | None = None):
        self.direction = direction
        self._buf = bytearray()
        self._discard = False
        self.frames_ok = 0
        self.frames_bad = 0
        self.counted_errors = 0      # the errors that count toward rx_errors (3.5)

    def feed(self, chunk: bytes) -> list:
        out: list = []
        for b in chunk:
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
                        if e.code in COUNTED_ERRORS:
                            self.counted_errors += 1
                self._buf.clear()
            elif self._discard:
                continue
            elif len(self._buf) >= MAX_STUFFED_FRAME:
                self._buf.clear()
                self._discard = True
                self.frames_bad += 1
                self.counted_errors += 1
                out.append(ProtocolError("OVERSIZE", f"more than {MAX_STUFFED_FRAME} bytes without a delimiter"))
            else:
                self._buf.append(b)
        return out

    @property
    def pending(self) -> int:
        return len(self._buf)


# ------------------------------------------------------ limit read-back

def joint_limits_fields(limits: dict, joint: int, body_type: int) -> dict:
    j = limits["joints"][joint]
    present = 1 if (j["assembly"] == "core" or body_type == limits["body_types"]["glide"]) else 0
    out = {}
    for f in MESSAGES_BY_NAME["JOINT_LIMITS"]["fields"]:
        if f["name"] == "joint":
            out["joint"] = joint
        elif f["name"] == "present":
            out["present"] = present
        else:
            out[f["name"]] = j[f["name"]] if present else 0
    return out


def motion_limits_fields(limits: dict) -> dict:
    return {f["name"]: limits["motion"][f["name"]] for f in MESSAGES_BY_NAME["MOTION_LIMITS"]["fields"]}


def safety_limits_fields(limits: dict) -> dict:
    """SAFETY_LIMITS payload fields, straight from limits.json 'safety' (protocol 2.0)."""
    return {f["name"]: limits["safety"][f["name"]] for f in MESSAGES_BY_NAME["SAFETY_LIMITS"]["fields"]}


def limits_crc32(limits: dict, body_type: int) -> int:
    """PROTOCOL.md 9.3: CRC-32 over JOINT_LIMITS x8, MOTION_LIMITS and SAFETY_LIMITS (308 bytes)."""
    blob = b"".join(encode_payload("JOINT_LIMITS", joint_limits_fields(limits, j, body_type))
                    for j in range(len(limits["joints"])))
    blob += encode_payload("MOTION_LIMITS", motion_limits_fields(limits))
    blob += encode_payload("SAFETY_LIMITS", safety_limits_fields(limits))
    return zlib.crc32(blob) & 0xFFFFFFFF


def reported_limits_crc32(joint_limits: list[dict], motion_limits: dict, safety_limits: dict) -> int:
    """CRC-32 over limits as a spine reported them (JOINT_LIMITS x8, MOTION_LIMITS, SAFETY_LIMITS)."""
    strip = lambda d: {k: v for k, v in d.items() if k != "seq"}
    blob = b"".join(encode_payload("JOINT_LIMITS", strip(j), strict=False) for j in joint_limits)
    blob += encode_payload("MOTION_LIMITS", strip(motion_limits), strict=False)
    blob += encode_payload("SAFETY_LIMITS", strip(safety_limits), strict=False)
    return zlib.crc32(blob) & 0xFFFFFFFF


# ------------------------------------------------- LIMITS_EXT (protocol 2.1, PROTOCOL.md 9.5, Q22)

def _read_path(limits: dict, path: str):
    """The limits.json value at a path such as 'joints[0].hard_min_cdeg' or 'rules.arc_yaw_dps'."""
    node = limits
    for part in path.split("."):
        name, _, rest = part.partition("[")
        if name:
            node = node[name]
        while rest:
            idx, _, rest = rest.partition("]")
            node = node[int(idx)]
            rest = rest[1:] if rest.startswith("[") else rest
    return node


def limits_ext_values(limits: dict) -> list[int]:
    """The LIMITS_EXT values, read from limits.json at each listed path (not from the listed copy)."""
    return [int(_read_path(limits, path)) for path, _ in limits["limits_ext"]["fields"]]


def _ext_crc(start: int, values) -> int:
    c = start
    for v in values:
        c = zlib.crc32(int(v).to_bytes(4, "little", signed=True), c)
    return c & 0xFFFFFFFF


def limits_ext_crc32(limits: dict, body_type: int) -> int:
    """PROTOCOL.md 9.5: CRC-32 continued from limits_crc32 over the LIMITS_EXT values as little-endian i32."""
    return _ext_crc(limits_crc32(limits, body_type), limits_ext_values(limits))


def limits_ext_page(limits: dict, page: int) -> dict:
    """The LIMITS_EXT payload for one page (count 0 past the last page)."""
    ext = limits["limits_ext"]
    per, vals = ext["page_values"], limits_ext_values(limits)
    first = page * per
    chunk = vals[first:first + per] if first < len(vals) else []
    return {"page": page, "pages": ext["pages"], "count": len(chunk), "values": chunk + [0] * (per - len(chunk))}


def reported_limits_ext_crc32(reported_limits_crc32_value: int, pages: list[dict]) -> int:
    """CRC-32 over the LIMITS_EXT pages as a spine reported them, continued from its reported limits CRC."""
    values = []
    for p in sorted(pages, key=lambda d: d["page"]):
        values += list(p["values"])[:p["count"]]
    return _ext_crc(reported_limits_crc32_value, values)


# ------------------------------------------------- neck and head envelope (PROTOCOL.md 8.12)

ENVELOPE_JOINTS = ("N1", "N2", "H1", "H2", "H3")      # wire indices 0 to 4


def envelope_violation(safety: dict, point) -> int:
    """Bits of 'envelope_violation' that the point (cdeg: N1, N2, H1, H2, H3) breaks; 0 = inside.
    Integer arithmetic only, exactly as section 8.12 writes it (written from the text; checked against
    the 'envelope' vectors). `safety` is limits.json 'safety' or a SAFETY_LIMITS payload."""
    b = BITFIELDS["envelope_violation"]
    n1, n2, h1, h2, h3 = (int(round(x)) for x in point)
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


def envelope_h2_max_cdeg(safety: dict, h1: int, h3: int) -> int:
    """Largest whole-cdeg H2 inside the envelope for this H1 and H3 (the H2_HIGH test, in integers)."""
    num = 1000 * safety["env_h2_max_base_cdeg"] - safety["env_h2_per_abs_h1_permille"] * abs(int(h1)) \
        - safety["env_h2_per_abs_h3_permille"] * abs(int(h3))
    return num // 1000


# ------------------------------------------------- keel identity memory (PROTOCOL.md 17.1)

def identity_image(layout: dict, body_type: int, hw_rev: int, serial, *, magic=None, version=None,
                   crc_xor: int = 0) -> bytes:
    """Header bytes 0 to 16 of an identity memory, CRC-32 low byte first. magic, version and crc_xor
    make bad images for tests."""
    head = bytes(magic if magic is not None else layout["magic"])
    head += bytes([layout["layout_version"] if version is None else version, body_type, hw_rev]) + bytes(serial)
    crc = (zlib.crc32(head) & 0xFFFFFFFF) ^ crc_xor
    return head + struct.pack("<I", crc)


def identity_parse(layout: dict, image, present: bool = True, answered: bool = True) -> dict:
    """What HELLO_ACK reports for an identity memory (section 17.1 table)."""
    none = {"body_hw_rev": 0, "body_serial": [0] * layout["serial_len"]}
    if not present:
        return dict(none, identity_status="NOT_PRESENT", body_type=0)
    if not answered or image is None or len(image) < layout["header_len"]:
        return dict(none, identity_status="READ_ERROR", body_type=255)
    image = bytes(image)
    n = layout["offset_crc32"]
    crc_ok = struct.unpack_from("<I", image, n)[0] == (zlib.crc32(image[:n]) & 0xFFFFFFFF)
    if list(image[:2]) != list(layout["magic"]) or image[layout["offset_layout_version"]] != layout["layout_version"] \
            or not crc_ok:
        return dict(none, identity_status="BAD_CHECKSUM", body_type=255)
    t = image[layout["offset_body_type"]]
    if t not in (ENUMS["body_type"]["GLIDE"], ENUMS["body_type"]["WADE"]):
        return dict(none, identity_status="UNKNOWN_TYPE", body_type=255)
    o = layout["offset_serial"]
    return {"identity_status": "OK", "body_type": t, "body_hw_rev": image[layout["offset_hw_rev"]],
            "body_serial": list(image[o:o + layout["serial_len"]])}


# -------------------------------------------------------------- transport

def parse_transport_url(url: str) -> dict:
    """'/dev/ttyACM0' -> serial; 'tcp://host[:port]' or 'tcp://[v6]:port' -> tcp (default port 27182)."""
    if not isinstance(url, str) or not url:
        raise ValueError("empty transport URL")
    if url.startswith("/"):
        return {"kind": "serial", "path": url}
    if url.startswith("tcp://"):
        rest = url[6:]
        if rest.startswith("["):
            end = rest.find("]")
            if end < 0:
                raise ValueError(f"bad IPv6 literal in {url!r}")
            host, rest = rest[1:end], rest[end + 1:]
            if rest and not rest.startswith(":"):
                raise ValueError(f"bad transport URL {url!r}")
            port = rest[1:]
        else:
            host, _, port = rest.partition(":")
        if not host:
            raise ValueError(f"no host in {url!r}")
        if port == "":
            return {"kind": "tcp", "host": host, "port": DEFAULT_TCP_PORT}
        if not port.isdigit() or not 1 <= int(port) <= 65535:
            raise ValueError(f"bad port in {url!r}")
        return {"kind": "tcp", "host": host, "port": int(port)}
    raise ValueError(f"transport must be a device path starting with '/' or tcp://host:port, got {url!r}")
