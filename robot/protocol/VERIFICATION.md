# Verification

Everything below was run in the build container (Linux x86-64, Python 3.13.18, g++ 13.3.0) on
2026-12-01. Output is copied from the terminal and trimmed where marked. Nothing was run on a
Raspberry Pi, an RP2350, a USB link or any motor: **not tested on hardware**.

## 1. Generators are reproducible and up to date

```
$ sha256sum limits.json messages.json MESSAGES.md vectors.json | cut -c1-16,65-
e763e9306b650e6d  limits.json
dbf42da4eac8ee9d  messages.json
f273fb668cada240  MESSAGES.md
14e84aa5ef55387c  vectors.json
$ python3 gen_limits.py && python3 gen_messages.py && python3 gen_vectors.py
wrote /home/user/Car/robot/protocol/limits.json: 8 joints, 27 motion fields, 30 decisions, 2 spec inconsistencies
  spec inconsistency: hip pose tall = 3500 cdeg lies outside the soft range [-1800, 3300] cdeg (joint table less 2 degrees); the pose is clamped to the soft limit in limits.json
  spec inconsistency: sit-to-stand time (reflex.sit_stand_ms) is given only in MASTER_SPEC.md section 8.1, not in spec.json; read from the prose
wrote /home/user/Car/robot/protocol/messages.json: 27 messages (18 brain to spine, 9 spine to brain)
wrote /home/user/Car/robot/protocol/vectors.json: 163 vectors error 21, frame 116, range 14, stream 12
$ sha256sum limits.json messages.json MESSAGES.md vectors.json | cut -c1-16,65-
e763e9306b650e6d  limits.json
dbf42da4eac8ee9d  messages.json
f273fb668cada240  MESSAGES.md
14e84aa5ef55387c  vectors.json
$ python3 gen_limits.py --check && python3 gen_messages.py --check && python3 gen_vectors.py --check
limits.json is up to date
messages.json and MESSAGES.md are up to date
vectors.json is up to date
```

Passed: regenerating gives byte-identical files. The generators also work when started from another
directory (`cd / && python3 /home/user/Car/robot/protocol/gen_limits.py --check` printed
`limits.json is up to date`).

## 2. Reference codec self-test

```
$ python3 ref_codec.py --selftest
ref_codec selftest ok: protocol 1.0, 27 messages, HELLO frame 040101010375f600
```

## 3. Test suite

```
$ python3 -m pytest tests -q
........................................................................ [ 34%]
........................................................................ [ 69%]
...............................................................          [100%]
207 passed in 0.66s
```

Tests per file: `test_codec.py` 182 (163 of them are one test per golden vector), `test_generators.py`
16, `test_docs.py` 8, `test_cpp_crosscheck.py` 1. Failed: none. Skipped: none.

What the suite covers:

- CRC-16: the check value 0x29B1, and agreement with a second, table-driven implementation on random data.
- COBS: known cases, round trip for every raw length 0 to 124 at four zero densities, agreement with
  a second implementation written differently, no zero byte in the output, exactly one byte of overhead.
- Every `frame` vector: `encode` gives the exact bytes, `decode` gives the exact fields, the raw frame
  re-checked with the independent CRC and COBS.
- Every `range` vector: decodes, `validate` names the expected field index, strict `encode` refuses it.
- Every `error` vector: rejected with the expected code (CRC, TRUNCATED, OVERSIZE, UNKNOWN_ID,
  BAD_LENGTH, STUFFING, TOO_SHORT, WRONG_DIRECTION).
- Every `stream` vector, including two and three frames in one chunk, a frame split in two, a frame
  delivered a byte at a time, garbage before a frame, and oversize input.
- `FrameReader`: all 116 valid frames concatenated and fed in chunks of 1, 2, 3, 7, 64, 125, 126,
  127, 4096 bytes and 20 random chunkings give the same frames; recovery after every kind of damaged
  frame; 10 000 non-zero bytes give one OVERSIZE and an empty buffer.
- Single-bit errors: every single flipped bit in 37 frames (6512 cases) is rejected.
- `limits.json` against `spec.json`, value by value: joint ranges less 2 degrees, speed caps, torque
  and current caps, temperature ladder, wheel caps, lease, intent, heartbeat, cliff trigger distances
  per pose, tilt and battery thresholds, body type codes.
- The generator reads the spec at run time (a changed copy of the spec changes the output) and stops
  with an error when a spec sentence it parses no longer matches, or when the reflex sit would no
  longer fit the brain-lost deadline.
- The catalogue: unique ids and names, id ranges by direction, payload sizes, ranges inside their
  types, enum and bit tables; no command field can express a value above its limit; there is no
  message that sets a limit; lights are on this link and eyes are not, as the spec routes them.
- `PROTOCOL.md` against the json files: the catalogue table, 64 quoted limit values, result codes,
  fault, inhibit, io and simulated-input bit numbers, state and event numbers, the worked examples,
  the limit-table checksums, the vector count and the default port.

## 4. C++17 cross-check of the framing rules

`tests/cpp/crosscheck.cpp` uses the CRC function printed in `PROTOCOL.md` section 3.2 and a COBS
encoder and decoder written from section 3.3, with fixed-size arrays and no heap.

```
$ g++ -std=c++17 -O1 -Wall -Wextra -Werror -fno-exceptions -o crosscheck tests/cpp/crosscheck.cpp
$ python3 -c "(prints 'wire_hex raw_hex' for every frame vector)" | ./crosscheck
ok 116
```

Passed: all 116 valid frames decode, check and re-encode identically in C++. This checks framing
only; it is not the controller.

## 5. The tests notice changes (run on a scratch copy, not on this directory)

```
== A: one hex digit changed in vectors.json
FAILED tests/test_codec.py::test_vector_frame[lease_head_2s] - AssertionError...
FAILED tests/test_codec.py::test_reader_any_chunking_gives_the_same_frames - ...
FAILED tests/test_cpp_crosscheck.py::test_cpp_framing_matches_every_frame_vector
FAILED tests/test_generators.py::test_generated_files_are_up_to_date - Assert...
4 failed, 203 passed in 0.71s
== B: spec wheel speed 0.20 -> 0.25 without regenerating
limits.json is OUT OF DATE
exit 1
FAILED tests/test_generators.py::test_generated_files_are_up_to_date - Assert...
FAILED tests/test_generators.py::test_motion_limits_match_spec - assert 200 =...
2 failed, 205 passed in 0.64s
== C: regenerate in the copy, limit follows the spec
wheel_speed_fwd_mm_s = 250
```

After a real spec change: regenerate (README), then update the numbers quoted in `PROTOCOL.md` and
pinned in `tests/test_generators.py`. The failing tests name each one.

## 6. Not tested, and why

| What | Why |
|---|---|
| Anything on hardware: USB CDC on a Pi and an RP2350, the brain-alive line, answer time under load, heartbeat jitter of a Python process, the reflexes themselves | No hardware in this container. **Not tested on hardware** |
| The behaviour sections of `PROTOCOL.md` (state machine, lease and intent timing, reflex table, command checks) | They are a specification. No controller exists yet; the C++ builder implements them and the checklist in section 16 is how they get tested. Only framing, layout, ranges and the numbers quoted are machine-checked here |
| A serial device or a TCP socket | `ref_codec.py` does no input or output; `parse_transport_url` only parses. The stream tests feed byte chunks directly |
| C++ beyond framing | Field packing in C++ is the C++ builder's job; the vectors give the expected bytes |
| Burst errors | CRC-16 detects every single-bit error and every burst up to 16 bits in the raw frame; one flipped bit on the wire can change more than one raw byte after unstuffing, so detection there is tested (section 3), not proven |

## 7. Dropped or left open

- No separate formal model of the state machine: the state is defined as a priority table over six
  inputs (section 12), which is small enough to implement directly.
- The identity memory layout, the brain-alive GPIO pins and the way wheel load is sensed are left
  open (`PROTOCOL.md` section 17, `SPEC_ISSUES.md`).
- Wade is recognised but not driven in protocol 1.x.
- Housekeeping for the project lead: `__pycache__/ref_codec.cpython-313.pyc` was committed before
  this run and is still tracked by git. `.gitignore` now excludes `__pycache__/`; untrack the file
  with `git rm --cached robot/protocol/__pycache__/ref_codec.cpython-313.pyc` (not done here, because
  this builder does not run git commands that change the index).
