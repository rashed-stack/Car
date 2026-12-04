# Spec issues found by the integration work

`robot/design/spec.json` is the source of truth for numbers and rules. This file lists places where
the integration work found it unclear, and the reading taken. The design package was not edited.

## Earlier entries (revision A)

The integration package had no SPEC_ISSUES.md before revision B. Its revision A questions were all
about the protocol text and are in [PROTOCOL_ISSUES.md](PROTOCOL_ISSUES.md) (I-1 to I-8). Revision B
settles all eight in PROTOCOL.md section 19; each entry there names the section. No spec entry was
open, so none needed marking as resolved.

## Revision B

### SI-B1 What the brain-lost 1.5 s deadline is measured from

- **Text**: spec `realtime_controller` heartbeat: `lost_ms` 100, action "stop wheels; sit within
  1.5 s", and `sit_budget_ms` brake 125 + hips 958 + motors off 200 = total 1283, deadline 1500.
  It does not say whether the 1.5 s starts at the last heartbeat or at the moment the loss is
  detected (100 ms later). The budget total (1283 ms) leaves out the 100 ms detection.
- **Reading taken (the safer one)**: from the last heartbeat. The whole-stack test
  (`tools/brain_lost.py`) times from the moment the brain sent its last heartbeat to the first
  STATUS that shows the robot seated with MOTOR_ENABLE low. Measured in the final run: at most
  1412.1 ms in 20 runs on the C++ host, so it passes under either reading (87.9 ms of margin under
  the stricter one).
- **Proposal**: write "1.5 s from the last heartbeat (detection 100 ms + budget 1283 ms = 1383 ms)".
- **Update 2026-12-04 (review P-03, I-12)**: the pytest now also measures from the last heartbeat.
  Straight, 20 runs: at most 1409.0 ms, lower bounds 1388.9 to 1394.3 ms, so the sit itself takes
  at least about 1289 ms from detection, over the 1283 ms budget. Turning at 65 deg/s (`brain_lost.py
  --turn`), 20 runs: at most 1454.0 ms, lower bounds from 1433.8 ms; 46 ms under 1500 ms. The
  1500 ms rule holds; the budget does not cover turning or loop-tick rounding. Proposal Q21 in
  `review/mind/SPEC_CHANGES_PROPOSED.md`; the tool prints a WARNING with that name.

### SI-B2 The `look` tool's argument ranges are wider than the head envelope

- **Text**: spec `body_tools` look: `yaw_deg` -150..150 and `pitch_deg` -30..35. The neck and head
  envelope (`safety_limits.neck_head_keepout`, AF2) allows H1 only within +/-148 deg and H2 only from
  -28 deg up to 33 - |H1|/5 - |H3|/2 deg. The same entry says "the tool clamps to the envelope first
  and says so", so the spec is consistent, but a reader of the argument ranges alone would think
  150 deg and 35 deg are reachable.
- **Reading taken**: the argument ranges are what the tool accepts; the envelope is what the robot
  does. The brain clamps to the envelope before sending and says so; the spine refuses anything
  outside it (ERR_OUT_OF_ENVELOPE). The paid run `look_outside` (e2e/REPORT.md) asks for both
  limits at once and checks every STATE frame stays inside.
- **Proposal**: either narrow the argument ranges to the envelope's outer box (yaw -148..148, pitch
  -28..33) or add "the reachable range is smaller; see neck_head_keepout" to the argument text.

## Review fixes, 2026-12-04

Design questions found while fixing the review findings went to
`review/mind/SPEC_CHANGES_PROPOSED.md` as Q21 to Q31. The integration package names each one where
it shows (run_all.sh output, `tools/cross_check.py`, `tools/brain_lost.py`, `diff/run_diff.py`):

| Proposal | Finding | Where it is named | Figure from this run |
|---|---|---|---|
| Q21 brain-lost budget: turning and ticks | P-03, I-12 | `brain_lost.py --turn` WARNING | 1434 ms lower bound against 1383 ms nominal |
| Q22 limits checksum coverage | P-09 | `cross_check limits_outside_crc` | covers motion 32/32, safety 63/63, reflex 0/12, link 0/16, poses 0/37, bodies 0/9 |
| Q23 (with Q16) H2 envelope and spine poses | P-10, I-1 | `cross_check head_pitch` | limits.json H2 -28..33 deg; preen -28, knock 32 deg; head range -20..22.5 deg |
| Q24 what the link cannot show | I-5, B25 | `diff/scenarios_review.py`, README | stall and knock torque cap mutants agree over the link |
| Q25 guests and security house tools | B07, S4 | `cross_check guest_house_controls` (FAIL, not WARN, since 2026-12-04 leftovers: Q25 is implemented in the brain) | before: a guest may use 7 of 7 security tools tried; after: 0 of 7 |
| Q26 who may answer a confirmation | S5 | `cross_check confirm_question` | the question names recipient and text; any voice can answer |
| Q27 to Q30 setupd login, card secrets, eye-board radios, USB-C data | S8, S11, S15, S16 | proposals only | none (no code in this package) |
| Q31 guest memory | S20 | `cross_check guest_memory` | persona memory README now matches the brain |

Also named, not a spec question: **Q2** (firmware fix P-02 not copied by the virtual controller):
servo_bus_silent motors off at 1090 ms on the C++ host against 790 ms on the virtual controller;
the only known difference in the differential test besides I-11.
