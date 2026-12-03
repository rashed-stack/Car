# Verification

Everything below was run in the build container (Linux x86-64, Python 3.13.18, g++ 13.3.0) on
2026-12-03, for protocol 2.0 (design revision B). Output is copied from the terminal and trimmed
where marked. Scratch copies and build output went to a scratch folder outside the repository.
Nothing was run on a Raspberry Pi, an RP2350, a USB link or any motor: **not tested on hardware**.

## 1. Generators are reproducible and up to date

```
$ sha256sum limits.json messages.json MESSAGES.md vectors.json | cut -c1-16,65-
9c12151587b83b6f  limits.json
996c148679329235  messages.json
ef9c4c89b886858f  MESSAGES.md
df0c7db95f59a014  vectors.json
$ python3 gen_limits.py && python3 gen_messages.py && python3 gen_vectors.py
wrote .../limits.json: 8 joints, 27 motion fields, 43 safety fields, 15 decisions, 0 spec inconsistencies
wrote .../messages.json: 29 messages (19 brain to spine, 10 spine to brain)
wrote .../vectors.json: 262 vectors envelope 35, error 21, frame 143, identity 11, range 19, scenario 21, stream 12
$ sha256sum limits.json messages.json MESSAGES.md vectors.json | cut -c1-16,65-
9c12151587b83b6f  limits.json
996c148679329235  messages.json
ef9c4c89b886858f  MESSAGES.md
df0c7db95f59a014  vectors.json
$ python3 gen_limits.py --check && python3 gen_messages.py --check && python3 gen_vectors.py --check
limits.json is up to date
messages.json and MESSAGES.md are up to date
vectors.json is up to date
$ cd / && python3 /home/user/Car/robot/protocol/gen_limits.py --check
limits.json is up to date
```

Passed: regenerating gives byte-identical files. The spec now gives every figure the package needs,
so the generator no longer reads `MASTER_SPEC.md` and reports 0 spec inconsistencies (revision A had 2).

## 2. Limit-table checksum per body (`limits_crc32`, 308 bytes)

```
$ python3 -c "...print('0x%08X' % rc.limits_crc32(limits, b)) for each body type"
none     0x44414F60
glide    0xCC2DDD83
wade     0x44414F60
unknown  0x44414F60
```

Glide has hips and wheels, so its table differs; the other three bodies have the same joints and the
same checksum. Revision A was Glide 0x9BA889B9, others 0x76DA83AB.

## 3. Reference codec self-test

```
$ python3 ref_codec.py --selftest
ref_codec selftest ok: protocol 2.0, 29 messages, HELLO frame 040101020326a300
```

## 4. Test suite

```
$ python3 -m pytest tests -q
........................................................................ [ 83%]   (trimmed)
258 passed in 0.76s
```

Tests per file: `test_codec.py` 214 (one per frame, range, error and stream vector, plus the codec
tests), `test_generators.py` 16, `test_revb.py` 18 (new), `test_docs.py` 9, `test_cpp_crosscheck.py` 1.
Failed: none. Skipped: none. No test was removed or loosened. Tests that quoted a revision A number
now quote the revision B value and, where possible, read it from the generated file: speed cap
350 to 250 mm/s, reverse 100 to 50 mm/s, yaw 90 to 65 deg/s, hips 90 to 60 deg/s, tall-pose bow
cliff trigger 90.1 to 88.2 mm, tall body pitch 13.30 to 12.76 deg, worst-case sit 1133 to 1283 ms.
One codec test used a speed of 290 mm/s to show byte order; it now uses the 250 mm/s cap and also
checks that 251 mm/s is refused.

What the new tests cover:

- Every new limit against `spec.json`, value by value: envelope, cliff timing, floor confirmation,
  slope, planned-stop ramp, knock profile and forces, the named poses.
- The sit budget: 125 ms braking + 958 ms hips = 1083 ms, + 200 ms = 1283 ms, equal to the spec's
  own total and under the 1500 ms deadline.
- The envelope: 20 000 random points give the same answer from `gen_limits.in_envelope` and
  `ref_codec.envelope_violation`; all 35 envelope vectors; every expressive pose in the spec is inside
  except tuck, preen_left, preen_right and knock.
- The generator stops when the spec states one figure twice with two values, or when a spine-owned
  pose moves inside the envelope.
- SAFETY_LIMITS: field list equals `limits.json` `safety` in order; 112 bytes; the checksum covers
  exactly 196 + 112 = 308 bytes and changes when a safety value changes.
- Identity memory: all 11 images, with the CRC checked by a second, independent call to zlib.
- Version 2.0, ERR_VERSION for a 1.0 brain, `inhibit` u32 with every blocking bit under 16, the pose
  gaps 4 and 5, the new codes, yaw and speed refused above the cap.
- Scenarios: every step is a valid command, every matched field exists, every setup is defined, and
  I-1 to I-8 each have at least one scenario.
- `PROTOCOL.md`: 90 quoted limit values match `limits.json`; the 250 mm/s cap, 1283 ms, "two readings
  10 ms apart" and 45 ms appear where they apply; section 8.12 has the integer test; section 19 has
  I-1 to I-8.
- Single-bit errors: every single flipped bit in 50 frames (9568 cases) is rejected.

## 5. C++17 cross-check of the framing rules

```
$ g++ -std=c++17 -O1 -Wall -Wextra -Werror -fno-exceptions -o crosscheck tests/cpp/crosscheck.cpp
$ python3 -c "(prints 'wire_hex raw_hex' for every frame vector)" | ./crosscheck
ok 143
```

Passed: all 143 valid frames decode, check and re-encode identically in C++. This checks framing
only; it is not the controller.

## 6. The tests notice when a revision B rule is taken out (run on a scratch copy)

Each line is one deliberate break, then the full suite.

| Break | Result |
|---|---|
| A. Envelope test always says "inside" | 5 failed, 253 passed |
| B. Spec yaw cap set back to 90 deg/s, files regenerated | 6 failed, 252 passed |
| C. Checksum leaves out SAFETY_LIMITS | 4 failed, 254 passed |
| D. Identity reader ignores the CRC | 3 failed, 255 passed |
| E. Section 19 (I-1 to I-8) deleted from `PROTOCOL.md` | 2 failed, 256 passed |
| F. The I-5 scenarios deleted from the vectors | 3 failed, 255 passed |
| G. Spec knock pose moved inside the envelope | generator stops; 6 failed, 252 passed |

## 7. Not tested, and why

| What | Why |
|---|---|
| Anything on hardware | No hardware in this container. **Not tested on hardware** |
| The 21 behaviour scenarios (I-1 to I-8 and the revision B rules) | They need the host build, which is not in this package. They are checked for form only. The firmware builder must run them and report each as passed, failed or not run |
| The behaviour sections of `PROTOCOL.md` (state machine, timers, reflexes, braking, knock) | Specification only; the controller implements them. Only layout, ranges, envelope arithmetic, identity parsing, checksums and the quoted numbers are machine-checked here |
| Scenario time windows | Worked out by hand from the limits (for example rest to preen_left 460 ms; HALT ramp from 200 mm/s stops in 200 ms after about 27 mm). Not run |

## 8. What a bench test must confirm

These are assumptions in the protocol that only hardware can settle:

1. The envelope is safe on the real neck: no part touches with N1, N2, H1, H2, H3 anywhere inside it,
   and the tuck, preen and knock paths from rest are clear (week-2 neck rig).
2. Knock contact shows as a 1 deg lag of N1 behind its command, and the 16.3 % torque cap (0.48 N-m)
   keeps the tip under 8 N held and 12 N at impact (force plate).
3. Each cliff sensor gives a reading every 10 ms with at most 5 ms latency, and "no floor" shows as no
   convergence; edge to brake at most 45 ms.
4. Braking at 2000 mm/s2 does not pitch the robot onto its bow, and the 200 ms planned-stop ramp
   feels smooth.
5. The IMU measures slope well enough that 7 deg for 0.5 s does not fire on normal floors, and that
   pose pitch is subtracted correctly while standing and tall.
6. The depth sensor's floor confirmation (two frames, 10 mm or 3 %) is reliable at 250 mm/s.
7. USB answer time under 20 ms on the Pi, and heartbeat gaps under 80 ms from `bodyd`.
8. The identity memory reads in the 17.1 layout with CRC-32 (the lead must still approve the layout).
9. The worst-case sit from tall at 250 mm/s finishes in 1283 ms or less.

## 9. Dropped or left open

- The identity memory records after byte 20, the brain-alive GPIO pins and how wheel load is sensed
  stay open (`PROTOCOL.md` section 17, `SPEC_ISSUES.md` B-7).
- Wade is recognised but not driven in protocol 2.x.
- Files outside this package that must follow are listed in `CHANGES_REVB.md` section 7 (for example
  `firmware/tools/gen_headers.py`, which still reads keys that moved or were removed).
