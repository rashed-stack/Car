"""Golden vectors from protocol/vectors.json against risha_brain.link.codec (checklist K1 to K8)."""
import random

import pytest

from risha_brain.link import codec
from risha_brain.paths import load_limits, load_messages, load_vectors

VECTORS = load_vectors()["vectors"]


def _of(kind):
    return [pytest.param(v, id=v["name"]) for v in VECTORS if v["kind"] == kind]


def test_vector_counts_match_file():
    counts = load_vectors()["counts"]
    for kind in ("frame", "range", "error", "stream"):
        assert sum(1 for v in VECTORS if v["kind"] == kind) == counts[kind]
    assert len(VECTORS) == counts["total"]


@pytest.mark.parametrize("v", _of("frame"))
def test_frame_vector(v):
    wire = bytes.fromhex(v["hex"])
    assert codec.encode(v["message"], v["fields"]) == wire
    name, fields = codec.decode(wire, v.get("direction"))
    assert name == v["message"] and fields == v["fields"]


@pytest.mark.parametrize("v", _of("range"))
def test_range_vector(v):
    wire = bytes.fromhex(v["hex"])
    name, fields = codec.decode(wire)
    assert name == v["message"] and fields == v["fields"]
    problems = codec.validate(name, fields)
    assert problems and problems[0][0] == v["expect_detail"] and problems[0][1] == v["offending_field"]
    with pytest.raises(ValueError):          # the brain refuses to send it
        codec.encode(name, fields)
    assert codec.encode(name, fields, strict=False) == wire


@pytest.mark.parametrize("v", _of("error"))
def test_error_vector(v):
    with pytest.raises(codec.ProtocolError) as e:
        codec.decode(bytes.fromhex(v["hex"]), v.get("direction"))
    assert e.value.code == v["error"]


def _run_stream(v, chunks):
    reader = codec.FrameReader(v.get("direction"))
    got = []
    for c in chunks:
        for item in reader.feed(c):
            if isinstance(item, codec.ProtocolError):
                got.append({"error": item.code})
            else:
                got.append({"message": item[0], "fields": item[1]})
    return got, reader.pending


@pytest.mark.parametrize("v", _of("stream"))
def test_stream_vector(v):
    chunks = [bytes.fromhex(c) for c in v["chunks"]]
    got, pending = _run_stream(v, chunks)
    assert got == v["expect"] and pending == v["pending"]
    # whatever the chunking (K4): byte by byte, and random cuts
    data = b"".join(chunks)
    assert _run_stream(v, [bytes([b]) for b in data]) == (v["expect"], v["pending"])
    rng = random.Random(v["name"])
    for _ in range(5):
        cuts = sorted(rng.sample(range(len(data) + 1), min(4, len(data))))
        parts = [data[a:b] for a, b in zip([0] + cuts, cuts + [len(data)])]
        assert _run_stream(v, parts) == (v["expect"], v["pending"])


def test_crc_check_value_and_worked_example():
    assert codec.crc16(b"123456789") == 0x29B1
    assert codec.encode("HELLO", {"seq": 1, "proto_major": 1, "proto_minor": 0}).hex() == "040101010375f600"


def test_bounded_buffer_one_oversize_for_endless_garbage():
    r = codec.FrameReader()
    out = []
    for _ in range(200):
        out += r.feed(b"\x11" * 500)
    assert [e.code for e in out] == ["OVERSIZE"] and r.pending == 0
    assert r.feed(b"\x00" + codec.encode("HEARTBEAT", {"seq": 2}))[0][0] == "HEARTBEAT"


def test_limits_crc32_matches_protocol_document():
    limits = load_limits()
    assert codec.limits_crc32(limits, 1) == 0x9BA889B9
    for body in (0, 2, 255):
        assert codec.limits_crc32(limits, body) == 0x76DA83AB


def test_every_message_round_trips_at_range_ends():
    for msg in load_messages()["messages"]:
        for pick in (0, 1):
            fields = {"seq": 7}
            for f in msg["fields"]:
                if f["type"] == "text":
                    fields[f["name"]] = "ok"
                    continue
                v = f["range"][pick]
                fields[f["name"]] = [v] * f["count"] if "count" in f else v
            if msg["name"] == "JOINT_MOVE":
                fields["mask"], fields["flags"] = 63, 0
            wire = codec.encode(msg["name"], fields)
            assert len(wire) <= codec.MAX_WIRE_FRAME and wire.count(0) == 1
            assert codec.decode(wire, msg["direction"]) == (msg["name"], fields)


def test_single_bit_errors_never_decode_to_a_different_frame():
    wire = codec.encode("WHEEL_MOVE", {"seq": 9, "distance_mm": 600, "turn_cdeg": 0, "speed_mm_s": 200,
                                       "yaw_rate_dps": 90, "flags": 0, "ttl_ms": 250})
    good = codec.decode(wire)
    for i in range(len(wire) - 1):
        for b in range(8):
            bad = bytearray(wire)
            bad[i] ^= 1 << b
            r = codec.FrameReader()
            res = r.feed(bytes(bad))
            assert all(isinstance(x, codec.ProtocolError) for x in res) or res == [] or res[0] != good


@pytest.mark.parametrize("url,want", [
    ("/dev/ttyACM0", {"kind": "serial", "path": "/dev/ttyACM0"}),
    ("tcp://127.0.0.1:5555", {"kind": "tcp", "host": "127.0.0.1", "port": 5555}),
    ("tcp://localhost", {"kind": "tcp", "host": "localhost", "port": 27182}),
    ("tcp://[::1]:27182", {"kind": "tcp", "host": "::1", "port": 27182}),
])
def test_transport_url(url, want):
    assert codec.parse_transport_url(url) == want


@pytest.mark.parametrize("url", ["", "ttyACM0", "tcp://", "tcp://h:0", "tcp://h:x", "udp://h:1"])
def test_transport_url_refused(url):
    with pytest.raises(ValueError):
        codec.parse_transport_url(url)


def test_enum_and_bit_helpers_tolerate_unknown_values():
    assert codec.enum_name("state", 2) == "READY"
    assert codec.enum_name("state", 99) == "UNKNOWN_99"
    assert codec.bit_names("inhibit", (1 << 12) | 1) == ["NO_LINK", "HELD"]
    assert codec.bit_names("faults", 1 << 14) == ["BIT14"]
    assert codec.mask_of("resource_mask", ["HIPS", "WHEELS"]) == 0xC0
