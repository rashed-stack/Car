# Risha spine link: protocol package

The wire protocol between the brain (`bodyd`, Python on the Raspberry Pi) and the safety controller
("the spine", C++ on the RP2350), with its machine-readable catalogue, the limit table, a reference
codec, golden vectors and tests. Two implementations are built from this directory: a Python client
and a C++17 controller (firmware and host build).

Nothing here has been run on hardware. See `VERIFICATION.md` for what was run and what was not.

## Layout

| File | What it is | Made by |
|---|---|---|
| `PROTOCOL.md` | The protocol: transport, framing, versions, acknowledgement, lease and heartbeat, state machine, reflexes, faults, conformance checklist. Normative for behaviour | hand |
| `messages.json` | Message catalogue: ids, directions, fields (type, unit, scale, range, meaning), enums, bit fields, framing constants. Normative for layout | `gen_messages.py` |
| `MESSAGES.md` | The same catalogue as tables, for reading | `gen_messages.py` |
| `limits.json` | The limit table the firmware compiles in and the simulator loads. Integers only; the unit is in each key name and in the `units` block | `gen_limits.py` |
| `vectors.json` | 163 golden vectors: 116 valid frames, 14 range violations, 21 frames that must be rejected, 12 streams | `gen_vectors.py` |
| `ref_codec.py` | Reference encoder, decoder and streaming reader. Standard library only | hand |
| `gen_limits.py` | `design/spec.json` to `limits.json` | hand |
| `gen_messages.py` | `limits.json` to `messages.json` and `MESSAGES.md` | hand |
| `gen_vectors.py` | `messages.json` and `limits.json` to `vectors.json` | hand |
| `tests/` | pytest suite (207 tests) and a small C++17 cross-check of the framing rules | hand |
| `SPEC_ISSUES.md` | Problems and gaps found in the spec, and what was done instead | hand |
| `VERIFICATION.md` | Commands run and their output | hand |

## Regenerating

Order matters: limits, then messages, then vectors.

```
python3 gen_limits.py      # reads ../design/spec.json (and one sentence of ../design/MASTER_SPEC.md)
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
rc.limits_crc32(limits, body_type=1)                    # the value a Glide spine reports in HELLO_ACK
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
  field by name and `limits.json["motion"]` every MOTION_LIMITS field by name.
- Run every vector of `vectors.json`; the four kinds and what each demands are described at the top
  of `gen_vectors.py` and under `format` in the file.
- A client accepts a serial device path (anything starting with `/`) or `tcp://host:port`. The host
  build listens on TCP port 27182 by default.
- The conformance checklist is `PROTOCOL.md` section 16.
