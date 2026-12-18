"""Tests for ref_codec.py: CRC, stuffing, encode/decode, the streaming reader and every golden vector."""
import json
import os
import random

import pytest

import ref_codec as rc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "vectors.json")) as _f:
    VECTORS = json.load(_f)["vectors"]
with open(os.path.join(ROOT, "limits.json")) as _f:
    LIMITS = json.load(_f)


def by_kind(kind):
    return [pytest.param(v, id=v["name"]) for v in VECTORS if v["kind"] == kind]


# ----------------------------------------------------------- independent re-implementations

def crc16_table_driven(data):
    """CRC-16/CCITT-FALSE written a second way (table driven) to cross-check the bitwise one."""
    table = []
    for i in range(256):
        c = i << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) if c & 0x8000 else (c << 1)
        table.append(c & 0xFFFF)
    crc = 0xFFFF
    for b in bytearray(data):
        crc = ((crc << 8) & 0xFFFF) ^ table[(crc >> 8) ^ b]
    return crc


def cobs_encode_by_split(raw):
    """COBS written a second way: split at zeros, prefix each piece with its length + 1."""
    out = bytearray()
    for piece in bytes(raw).split(b"\x00"):
        assert len(piece) < 254
        out.append(len(piece) + 1)
        out += piece
    return bytes(out)


# ------------------------------------------------------------------------------- CRC

def test_crc_check_value():
    assert rc.crc16(b"123456789") == 0x29B1
    assert rc.crc16(b"") == 0xFFFF
    assert rc.crc16(b"\x00") == 0xE1F0
    assert int(rc.CATALOGUE["framing"]["crc"]["check_123456789"], 16) == 0x29B1


def test_crc_matches_table_driven_version():
    rnd = random.Random(1)
    for n in list(range(0, 40)) + [124, 200]:
        data = bytes(rnd.randrange(256) for _ in range(n))
        assert rc.crc16(data) == crc16_table_driven(data)


def test_crc_of_frame_with_its_own_crc_is_not_assumed_zero():
    # CRC is appended low byte first, so the "residue is zero" shortcut does not apply; receivers must compare.
    raw = bytes([0x01, 0x01, 0x01, 0x00])
    crc = rc.crc16(raw)
    assert crc == 0xF675
    assert rc.crc16(raw + bytes([crc & 0xFF, crc >> 8])) != 0


# ------------------------------------------------------------------------------ COBS

def test_cobs_known_cases():
    assert rc.cobs_encode(b"") == b"\x01"
    assert rc.cobs_encode(b"\x00") == b"\x01\x01"
    assert rc.cobs_encode(b"\x11\x22\x00\x33") == b"\x03\x11\x22\x02\x33"
    assert rc.cobs_encode(b"\x11\x00\x00\x00") == b"\x02\x11\x01\x01\x01"
    assert rc.cobs_decode(b"\x03\x11\x22\x02\x33") == b"\x11\x22\x00\x33"


def test_cobs_round_trip_and_properties():
    rnd = random.Random(2)
    for n in range(0, rc.MAX_RAW_FRAME + 1):
        for zero_rate in (0.0, 0.1, 0.5, 1.0):
            raw = bytes(0 if rnd.random() < zero_rate else rnd.randrange(1, 256) for _ in range(n))
            enc = rc.cobs_encode(raw)
            assert 0 not in enc
            assert len(enc) == len(raw) + 1
            assert enc == cobs_encode_by_split(raw)
            assert rc.cobs_decode(enc) == raw


def test_cobs_encode_refuses_oversize():
    with pytest.raises(ValueError):
        rc.cobs_encode(bytes(rc.MAX_RAW_FRAME + 1))
    assert len(rc.cobs_encode(bytes([1]) * (rc.MAX_RAW_FRAME + 1), check_size=False)) == rc.MAX_RAW_FRAME + 2


def test_cobs_decode_errors():
    for bad in (b"\x05\x01\x02", b"\x02", b"\xff" + b"\x01" * 10, b"\x01\x00\x01"):
        with pytest.raises(rc.ProtocolError) as e:
            rc.cobs_decode(bad)
        assert e.value.code == "STUFFING"


# --------------------------------------------------------------------- golden vectors

@pytest.mark.parametrize("v", by_kind("frame"))
def test_vector_frame(v):
    wire = bytes.fromhex(v["hex"])
    assert rc.encode(v["message"], v["fields"]) == wire
    assert rc.decode(wire) == (v["message"], v["fields"])
    assert rc.decode(wire, v["direction"]) == (v["message"], v["fields"])
    # raw frame cross-checked with the independent CRC and COBS
    raw = bytes.fromhex(v["raw_hex"])
    assert cobs_encode_by_split(raw) + b"\x00" == wire
    assert raw[0] == rc.MESSAGES_BY_NAME[v["message"]]["id"] and raw[1] == v["fields"]["seq"]
    crc = crc16_table_driven(raw[:-2])
    assert raw[-2] == (crc & 0xFF) and raw[-1] == (crc >> 8)
    assert wire[-1] == 0 and 0 not in wire[:-1] and len(wire) <= rc.MAX_WIRE_FRAME
    assert rc.validate(v["message"], v["fields"]) == []
    assert rc.FrameReader().feed(wire) == [(v["message"], v["fields"])]


@pytest.mark.parametrize("v", by_kind("range"))
def test_vector_range(v):
    wire = bytes.fromhex(v["hex"])
    assert rc.decode(wire) == (v["message"], v["fields"])
    problems = rc.validate(v["message"], v["fields"])
    assert problems and problems[0][0] == v["expect_detail"] and problems[0][1] == v["offending_field"]
    assert v["expect_result"] == "ERR_RANGE"
    with pytest.raises(ValueError):
        rc.encode(v["message"], v["fields"])
    assert rc.encode(v["message"], v["fields"], strict=False) == wire


@pytest.mark.parametrize("v", by_kind("error"))
def test_vector_error(v):
    with pytest.raises(rc.ProtocolError) as e:
        rc.decode(bytes.fromhex(v["hex"]), v.get("direction"))
    assert e.value.code == v["error"]
    assert v["error"] in rc.ERROR_CODES


@pytest.mark.parametrize("v", by_kind("stream"))
def test_vector_stream(v):
    r = rc.FrameReader(v.get("direction"))
    got = []
    for chunk in v["chunks"]:
        for item in r.feed(bytes.fromhex(chunk)):
            if isinstance(item, rc.ProtocolError):
                got.append({"error": item.code})
            else:
                got.append({"message": item[0], "fields": item[1]})
    assert got == v["expect"]
    assert r.pending == v["pending"]


def test_vectors_cover_what_the_brief_asks():
    assert len(VECTORS) >= 60
    assert len(set(v["name"] for v in VECTORS)) == len(VECTORS)
    framed = set(v["message"] for v in VECTORS if v["kind"] == "frame")
    assert framed == set(rc.MESSAGES_BY_NAME)
    errors = set(v["error"] for v in VECTORS if v["kind"] == "error")
    assert set(["CRC", "TRUNCATED", "OVERSIZE", "UNKNOWN_ID", "BAD_LENGTH", "STUFFING", "TOO_SHORT", "WRONG_DIRECTION"]) <= errors
    assert errors <= set(rc.ERROR_CODES)
    names = set(v["name"] for v in VECTORS)
    for needed in ("stream_two_frames_one_chunk", "stream_frame_split_in_two", "stream_frame_byte_by_byte"):
        assert needed in names
    for m in rc.CATALOGUE["messages"]:
        if m["fields"]:
            assert "min_" + m["name"].lower() in names and "max_" + m["name"].lower() in names


def test_boundary_vectors_really_sit_on_the_range_ends():
    for v in VECTORS:
        if v["kind"] != "frame" or not (v["name"].startswith("min_") or v["name"].startswith("max_")):
            continue
        end = 0 if v["name"].startswith("min_") else 1
        for f in rc.MESSAGES_BY_NAME[v["message"]]["fields"]:
            val = v["fields"][f["name"]]
            if f["type"] == "text":
                assert len(val) == (0 if end == 0 else f["max_len"])
            elif v["message"] == "JOINT_MOVE" and f["name"] == "target_cdeg" and end == 0:
                assert val == [f["range"][0], 0, 0, 0, 0, 0]
            else:
                assert (val if "count" not in f else val[0]) == f["range"][end]
                if "count" in f:
                    assert len(val) == f["count"] and len(set(val)) == 1


# ---------------------------------------------------------------------- encode / decode

def test_encode_is_strict_by_default():
    with pytest.raises(ValueError):
        rc.encode("NOT_A_MESSAGE", {})
    with pytest.raises(ValueError):
        rc.encode("HELLO", {"proto_major": 1})                       # missing field
    with pytest.raises(ValueError):
        rc.encode("HELLO", {"proto_major": 1, "proto_minor": 0, "extra": 1})
    with pytest.raises(ValueError):
        rc.encode("HELLO", {"proto_major": 1.0, "proto_minor": 0})   # not an integer
    with pytest.raises(ValueError):
        rc.encode("HELLO", {"proto_major": True, "proto_minor": 0})
    with pytest.raises(ValueError):
        rc.encode("HELLO", {"proto_major": 1, "proto_minor": 0, "seq": 256})
    with pytest.raises(ValueError):
        rc.encode("HELLO", {"proto_major": 300, "proto_minor": 0}, strict=False)   # does not fit u8 even when not strict
    with pytest.raises(ValueError):
        rc.encode("JOINT_MOVE", {"mask": 1, "flags": 0, "duration_ms": 0, "ttl_ms": 1, "target_cdeg": [0] * 5})
    with pytest.raises(ValueError):
        rc.encode("LOG", {"level": 1, "text": "tab\there"})
    with pytest.raises(ValueError):
        rc.encode("LOG", {"level": 1, "text": "x" * 101})
    assert rc.encode("STOP") == rc.encode("STOP", {"seq": 0})


def test_decode_takes_exactly_one_frame():
    a = rc.encode("STOP", {"seq": 1})
    with pytest.raises(ValueError):
        rc.decode(a + a)
    assert rc.decode(a) == ("STOP", {"seq": 1})


def test_error_carries_id_and_seq_when_crc_was_good():
    with pytest.raises(rc.ProtocolError) as e:
        rc.decode(rc.encode_raw(0x7F, 9, b"\x01"))
    assert (e.value.code, e.value.msg_id, e.value.seq) == ("UNKNOWN_ID", 0x7F, 9)
    with pytest.raises(rc.ProtocolError) as e:
        rc.decode(rc.encode_raw(0x01, 44, b"\x01"))
    assert (e.value.code, e.value.msg_id, e.value.seq) == ("BAD_LENGTH", 0x01, 44)
    bad = bytearray(rc.encode("STOP", {"seq": 3}))
    bad[1] ^= 0x40
    with pytest.raises(rc.ProtocolError) as e:
        rc.decode(bytes(bad))
    assert (e.value.code, e.value.msg_id, e.value.seq) == ("CRC", None, None)


def test_little_endian_and_signed_fields():
    # the two-byte order is shown by turn_cdeg and the speed cap value, read from limits.json and checked against the spec
    cap = LIMITS["motion"]["wheel_speed_fwd_confirmed_mm_s"]
    with open(os.path.join(os.path.dirname(rc.__file__), "..", "design", "spec.json")) as f:
        assert cap == round(json.load(f)["safety_limits"]["wheels"]["speed_floor_confirmed_m_s"] * 1000)
    wire = rc.encode("WHEEL_MOVE", {"seq": 7, "distance_mm": -2, "turn_cdeg": 0x0102, "speed_mm_s": cap,
                                    "yaw_rate_dps": 5, "flags": 0, "ttl_ms": 9})
    raw = rc.cobs_decode(wire[:-1])
    assert raw[:11] == bytes([0x14, 7, 0xFE, 0xFF, 0x02, 0x01, cap & 0xFF, cap >> 8, 5, 0, 9])
    with pytest.raises(ValueError):
        rc.encode("WHEEL_MOVE", {"seq": 7, "distance_mm": -2, "turn_cdeg": 0, "speed_mm_s": cap + 1,
                                 "yaw_rate_dps": 5, "flags": 0, "ttl_ms": 9})
    wire = rc.encode("HELLO_ACK", dict(rc.decode(bytes.fromhex(
        next(v["hex"] for v in VECTORS if v["name"] == "hello_ack_glide")))[1], limits_crc32=0x11223344, uptime_ms=1))
    raw = rc.cobs_decode(wire[:-1])
    assert bytes([0x44, 0x33, 0x22, 0x11, 0x01, 0x00, 0x00, 0x00]) in raw


def test_single_bit_errors_never_decode_as_a_good_frame():
    checked = 0
    for v in VECTORS:
        if v["kind"] != "frame" or not v["name"].startswith(("min_", "hello", "wheel_move", "state_", "event_")):
            continue
        wire = bytes.fromhex(v["hex"])
        for i in range(len(wire) - 1):
            for bit in range(8):
                bad = bytearray(wire)
                bad[i] ^= 1 << bit
                items = rc.FrameReader().feed(bytes(bad))
                good = [x for x in items if not isinstance(x, rc.ProtocolError)]
                assert good == [], (v["name"], i, bit, good)
                checked += 1
    assert checked > 3000


# ------------------------------------------------------------------------ FrameReader

def _stream_of_everything():
    frames = [bytes.fromhex(v["hex"]) for v in VECTORS if v["kind"] == "frame"]
    expect = [(v["message"], v["fields"]) for v in VECTORS if v["kind"] == "frame"]
    return b"".join(frames), expect


def test_reader_any_chunking_gives_the_same_frames():
    blob, expect = _stream_of_everything()
    rnd = random.Random(3)
    for size in (1, 2, 3, 7, 64, 125, 126, 127, 4096, len(blob)):
        r = rc.FrameReader()
        got = []
        for i in range(0, len(blob), size):
            got += r.feed(blob[i:i + size])
        assert got == expect and r.pending == 0 and r.frames_ok == len(expect) and r.frames_bad == 0
    for _ in range(20):
        r = rc.FrameReader()
        got = []
        i = 0
        while i < len(blob):
            n = rnd.choice((0, 1, 1, 2, 5, 17, 60, 300))
            got += r.feed(blob[i:i + n])
            i += n
        assert got == expect


def test_reader_recovers_after_every_kind_of_damage():
    good = rc.encode("STOP", {"seq": 9})
    for v in VECTORS:
        if v["kind"] != "error" or v.get("direction"):
            continue
        r = rc.FrameReader()
        damaged = bytes.fromhex(v["hex"])
        if damaged.endswith(b"\x00"):
            items = r.feed(damaged + good)
        else:
            # no delimiter: the damaged bytes run into the next frame and take it down with them;
            # the frame after that is good again
            items = r.feed(damaged + good + good)
        assert items[-1] == ("STOP", {"seq": 9}), v["name"]
        assert all(isinstance(x, rc.ProtocolError) for x in items[:-1]), v["name"]
        # an empty frame is ignored by the reader; every other damaged frame is reported exactly once
        assert len(items) == (1 if v["name"] == "too_short_empty_frame" else 2), v["name"]


def test_reader_oversize_reports_once_and_bounds_memory():
    r = rc.FrameReader()
    items = r.feed(bytes([7]) * 10000)
    assert [x.code for x in items] == ["OVERSIZE"]
    assert r.pending == 0
    assert r.feed(b"\x00" + rc.encode("STOP")) == [("STOP", {"seq": 0})]
    # exactly at the limit is not oversize
    r = rc.FrameReader()
    assert r.feed(bytes([7]) * rc.MAX_STUFFED_FRAME) == [] and r.pending == rc.MAX_STUFFED_FRAME
    assert [x.code for x in r.feed(bytes([7]))] == ["OVERSIZE"]


def test_reader_direction_filter():
    stop = rc.encode("STOP")
    ack = rc.encode("ACK", {"cmd_id": 0x18, "result": 0, "detail": 0})
    spine_side = rc.FrameReader("brain_to_spine").feed(stop + ack)
    assert spine_side[0] == ("STOP", {"seq": 0}) and spine_side[1].code == "WRONG_DIRECTION"
    brain_side = rc.FrameReader("spine_to_brain").feed(stop + ack)
    assert brain_side[0].code == "WRONG_DIRECTION" and brain_side[1][0] == "ACK"


# ------------------------------------------------------------------- transport URL

def test_transport_url_forms():
    assert rc.parse_transport_url("/dev/ttyACM0") == {"kind": "serial", "path": "/dev/ttyACM0"}
    assert rc.parse_transport_url("/dev/serial/by-id/usb-x") == {"kind": "serial", "path": "/dev/serial/by-id/usb-x"}
    assert rc.parse_transport_url("tcp://127.0.0.1:5000") == {"kind": "tcp", "host": "127.0.0.1", "port": 5000}
    assert rc.parse_transport_url("tcp://localhost") == {"kind": "tcp", "host": "localhost", "port": rc.DEFAULT_TCP_PORT}
    assert rc.parse_transport_url("tcp://[::1]:7") == {"kind": "tcp", "host": "::1", "port": 7}
    assert rc.DEFAULT_TCP_PORT == 27182
    for bad in ("", "ttyACM0", "udp://x:1", "tcp://", "tcp://host:0", "tcp://host:99999", "tcp://host:abc", "tcp://[::1"):
        with pytest.raises(ValueError):
            rc.parse_transport_url(bad)
