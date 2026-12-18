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

## Revision C (integration install, 2026-12-16)

Spec `design/spec.json` sha256 7c9fa276..., protocol 2.1. Each entry: what the text says, the reading taken,
and what would close it.

### SI-C1 The knock "on a surface 10 mm high" cannot be set over the link

- **Text**: the Q24 differential scenarios ask for a knock on a surface 10 mm high
  (`safety.knock_surface_tolerance_mm` 10: the knock goes ahead when the measured depth is within 10 mm of the
  expected surface). The surface height enters the firmware as the reach error of the bill, which is not a
  SIM_INPUT field in protocol 2.1 (SIM_INPUT carries the depth reading, the stalled bits and the stale bits).
- **Reading taken**: `diff/scenarios_revc.py::c_q24_knock_on_a_surface` sets the depth reading at the minimum
  surface distance (150 mm) and 1 mm under it (149 mm, refused ERR_NO_SURFACE on both controllers), and runs the
  knock on the host build, where the knock is allowed (it is compiled off only in the chip build, bench gate).
  The 10 mm reach tolerance itself is covered by the firmware ctest (`test_revc`), not by the differential test.
- **Proposal**: add a host-build-only `reach_err_mm` to SIM_INPUT (protocol minor step) if the differential test
  should cover it.

### SI-C2 "Within one tick" is one STATE period (10 ms)

- **Text**: APPLY step 10 asks both controllers to agree "within one tick". The control loop ticks every
  `link.loop_period_ms` (5 ms) but the link reports state every `link.state_period_ms` (10 ms); the brain sees
  nothing finer than one STATE frame.
- **Reading taken**: in `diff/run_diff.py`, a value whose key ends in `_tick_ms` is compared within
  `TICK_MS = limits.json link.state_period_ms` (10 ms). Both ends of each such time are taken from the controller's
  own clock (`t_ms` of STATE and EVENT frames), never from the test's wall clock. Sequences (`_seq`) are compared
  exactly.

### SI-C3 Revision B scenarios that no longer tested what they name

Six differential scenarios from revision B still ran and agreed, but at revision C the robot refused the move
they were built around, so they no longer tested their rule. Rewritten (old and new in REPORT.md):
`heartbeat_loss_mid_move` and `stop_mid_move` stood TALL to drive (refused ERR_POSTURE: wheels only standing);
`reverse_speed_cap` and `no_floor_stern_while_reversing` reversed straight from the stand (refused
ERR_REVERSE_NOT_RETRACE: a reverse is a retrace); `thermal_steps` asked for 200 mm/s (refused ERR_RANGE above
180); `i3_posture_change_leaves_odometry` drove in TALL. Each now checks that its move is accepted.
`cliff_bow_while_driving` asks for a reverse after the robot has sat (the stand intent of 250 ms has run out);
it gets ERR_POSTURE at revision B and C alike, so its `reverse_with_cliff` value says nothing about the cliff.
Left as is (both controllers agree, and the reverse after a cliff is covered by `c_q24_cliff_stop_with_backoff`).

### SI-C4 The two controllers differ by about 20 ms in the brain-lost sit

- **Measured** (10 ms polls, `intwork/hbloss_probe.py`): from STAND at 180 mm/s, seated with motors off
  925 ms after the last heartbeat on the virtual controller and 944 ms on the C++ host; from TALL, 1262 to
  1272 ms against 1289 ms. Inside the differential test's 30 ms tolerance for times, and both under the
  1,400 ms budget (detection 100 + sit 1,300). The C++ host is the slower one, and `tools/brain_lost.py` times the
  C++ host, so the budget check uses the slower of the two.

### SI-C5 Fixes made in other packages, at their cause (integration lane)

| Package | Entry | What |
|---|---|---|
| protocol | C-8 | two vectors did not fit revision C (envelope guard at H2 30 deg; stale-cliff window from 20 ms) |
| firmware | C-10 | STATE reported the wheel hold's hub speed as the body speed |
| firmware | C-11 | a timed light stayed on one tick (5 ms) past its duration |
| firmware | C-12 | from an arc into a spin the turn jumped at the brake rate, past the arc cap while still moving |
| brain | RC-6 | the stale-vector special case removed |
| brain | RC-7 | the virtual controller let an arc-to-spin pass the arc cap while moving forward |
| brain | RC-8 | the virtual controller's turn caps were exact; the firmware's are whole mm/s rim speeds rounded down |
| brain | RC-9 | the virtual controller started slope mode on a level floor when the motors were cut while standing |

Each has a test that fails when the fix is removed (REPORT.md, mutation table).

### SI-C6 Carried, not used; not checked here

- The generated firmware header carries `k_hip_spec_tall_cdeg`, which neither limits checksum covers. The
  controller core does not use it today; `cross_check ext_crc_coverage` FAILs the day a core source uses a figure
  that neither checksum covers (`test_revc_integration.py::test_ext_crc_coverage_fails_when_the_core_uses_a_figure_neither_checksum_covers`).
- The paid `turn_edge` scenario (how close to the table edge a turn ends) was not re-run at revision C: it needs
  the paid model run after landing (`design/rev-c/apply/LANDING-MIND.md`, paid checks).
