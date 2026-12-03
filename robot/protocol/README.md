# Risha spine link: protocol package

The wire protocol between the brain (`bodyd`, Python on the Raspberry Pi) and the safety controller
("the spine", C++ on the RP2350), with its machine-readable catalogue, the limit table, a reference
codec, golden vectors and tests. Two implementations are built from this directory: a Python client
and a C++17 controller (firmware and host build).

This is protocol 2.0, for design revision B. `CHANGES_REVB.md` lists every change from 1.0 for the
firmware and brain builders.

Nothing here has been run on hardware. See `VERIFICATION.md` for what was run and what was not.

## Revision B in short

- Version 2.0. A 1.0 brain and a 2.0 spine refuse each other, so a mixed pair cannot drive.
- Speed caps: forward 200 mm/s, 250 mm/s only while the floor ahead is confirmed, reverse 50 mm/s,
  turning 65 deg/s. Hips 60 deg/s.
- The neck and head may only be sent to points inside a safe envelope. The spine refuses others
  with a new code, OUT_OF_ENVELOPE. Tuck, preen and knock lie outside it, so only the spine moves
  the neck there, along fixed paths.
- New safety rules in the spine: the floor slope rule (stop and sit above 7 deg for 0.5 s), cliff
  confirmed by two readings 10 ms apart, gentler planned stops, a slow and soft knock.
- A new read-back message, SAFETY_LIMITS, so the brain can see every new limit. The limit checksum
  covers it: Glide 0xCC2DDD83, any body without hips 0x44414F60.
- Eight questions the integration run raised (I-1 to I-8) are settled in `PROTOCOL.md` section 19.
- The layout of the identity memory in the keel is written down (section 17.1).

## Layout

| File | What it is | Made by |
|---|---|---|
| `PROTOCOL.md` | The protocol: transport, framing, versions, acknowledgement, lease and heartbeat, state machine, reflexes, faults, conformance checklist. Normative for behaviour | hand |
| `messages.json` | Message catalogue: ids, directions, fields (type, unit, scale, range, meaning), enums, bit fields, framing constants. Normative for layout | `gen_messages.py` |
| `MESSAGES.md` | The same catalogue as tables, for reading | `gen_messages.py` |
| `limits.json` | The limit table the firmware compiles in and the simulator loads. Integers only; the unit is in each key name and in the `units` block | `gen_limits.py` |
| `vectors.json` | 262 golden vectors: 143 valid frames, 19 range violations, 21 frames that must be rejected, 12 streams, 35 envelope cases, 11 identity-memory images, 21 behaviour scenarios for the host build | `gen_vectors.py` |
| `ref_codec.py` | Reference encoder, decoder and streaming reader. Standard library only | hand |
| `gen_limits.py` | `design/spec.json` to `limits.json` | hand |
| `gen_messages.py` | `limits.json` to `messages.json` and `MESSAGES.md` | hand |
| `gen_vectors.py` | `messages.json` and `limits.json` to `vectors.json` | hand |
| `tests/` | pytest suite (258 tests) and a small C++17 cross-check of the framing rules | hand |
| `CHANGES_REVB.md` | Checklist of every change from protocol 1.0 to 2.0 | hand |
| `PROGRESS_REVB.md` | Working notes of the revision B update | hand |
| `SPEC_ISSUES.md` | Problems and gaps found in the spec, and what was done instead | hand |
| `VERIFICATION.md` | Commands run and their output | hand |

## Regenerating

Order matters: limits, then messages, then vectors.

```
python3 gen_limits.py      # reads ../design/spec.json only
python3 gen_messages.py    # reads limits.json
python3 gen_vectors.py     # reads messages.json and limits.json
python3 -m pytest tests -q
```

Each generator takes `--check` and exits 1 if its output file is out of date. The tests run all three
checks, so a change to the spec that is not regenerated fails the suite.

## Using the reference codec

```python
import ref_codec as rc

wire = rc.encode("LEASE", {"seq": 6, "mask": 0x1C, "lease_ms": 2000})   # bytes, with the 0x00 delimiter
name, fields = rc.decode(wire)                                          # ("LEASE", {"seq": 6, ...})

reader = rc.FrameReader(direction="spine_to_brain")    # direction is optional
for item in reader.feed(chunk):                        # any chunking
    if isinstance(item, rc.ProtocolError):
        print("bad frame:", item.code)                 # one of rc.ERROR_CODES
    else:
        name, fields = item

rc.validate("LEASE", {"mask": 0x80, "lease_ms": 2001})  # [(2, "lease_ms", "...")]: what the spine refuses, and the ACK detail
rc.parse_transport_url("tcp://127.0.0.1")               # {"kind": "tcp", "host": "127.0.0.1", "port": 27182}
rc.parse_transport_url("/dev/ttyACM0")                  # {"kind": "serial", "path": "/dev/ttyACM0"}
rc.limits_crc32(limits, body_type=1)                    # the value a Glide spine reports in HELLO_ACK (0xCC2DDD83)
rc.envelope_violation(limits["safety"], [-1330, 2530, 0, 0, 0])   # 0: the rest pose is inside the envelope
```

- `encode(name, fields=None, strict=True) -> bytes`. The header sequence number is the field `seq`
  (default 0). With `strict=True` it refuses values outside the catalogue ranges.
- `decode(frame, direction=None) -> (name, fields)`. Exactly one frame. Raises `ProtocolError` with
  `.code`; `fields` always includes `seq`.
- `FrameReader(direction=None).feed(chunk) -> list` of `(name, fields)` or `ProtocolError`, in wire
  order. `.pending` is the number of bytes of an unfinished frame.

## For the two implementers

- Generate or check your message code against `messages.json` (ids, field order, types, ranges,
  payload sizes). Do not copy numbers out of `PROTOCOL.md`.
- Load or compile limits from `limits.json`. `limits.json["joints"][i]` holds every JOINT_LIMITS
  field by name, `limits.json["motion"]` every MOTION_LIMITS field and `limits.json["safety"]` every
  SAFETY_LIMITS field, in order.
- Run every vector of `vectors.json`; the seven kinds and what each demands are described at the top
  of `gen_vectors.py` and under `format` in the file. The `scenario` vectors need the host build;
  they have not been run yet.
- The envelope test is `ref_codec.envelope_violation`; the identity-memory reader is
  `ref_codec.identity_parse`. Copy their integer arithmetic exactly.
- A client accepts a serial device path (anything starting with `/`) or `tcp://host:port`. The host
  build listens on TCP port 27182 by default.
- The conformance checklist is `PROTOCOL.md` section 16.
