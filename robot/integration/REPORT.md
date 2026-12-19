# Integration report: brain and controller firmware, revision B (2026-12-03)

## Current state, 2026-12-19: revision C (the newest part of this report)

Revision C has been the official design since 2026-12-18 (`design/rev-c/ADOPTION.md`). Everything below this
section, from "Update 2026-12-04" on, is the revision B report of 2026-12-03 and 2026-12-04, kept as the record. Its
figures are revision B figures: for example, revision C refuses to drive in the tall pose, so the runs "from TALL at
250 mm/s" below are revision B runs. The revision C record of this package is `VERIFICATION.md` section C.

The whole free run (`run_all.sh`: build, firmware tests, smoke test, quickstart, protocol scenarios, protocol, persona
and brain tests, integration tests on both controllers, gap map, cross-package checks, differential test, brain-lost
timing) on the revision C files:

- **The landing of revision C, 2026-12-18, on the official files**: ALL PASSED (`design/rev-c/landing/run_all.log`
  line 214). Firmware ctest 187 of 187; protocol scenarios 31 of 31; protocol 334 passed; persona 99 passed; brain
  1377 passed; integration tests 72 on the C++ host and 72 on the virtual controller; cross-package checks 18 pass,
  0 warnings, 0 failed; differential test 82 of 82 agree exactly. Brain lost through the whole stack, from the last
  heartbeat to seated with the motors off, slowest run: 989.7 ms driving standing at 180 mm/s (20 runs), 969.1 ms
  in arcs and spins (20 runs), 1282.5 ms tall and still (10 runs); budget 1,400 ms, limit 1,500 ms (same log,
  lines 188, 199 and 209).
- **Round 6 (2026-12-19), the mind side's changes to the brain and the character.** The sixth review ran it on its
  own copy of the tree with fix round 5: ALL PASSED, with brain 1857 passed, persona 120, integration tests 73 and
  73, cross-package checks 18 pass, 0 warnings, 0 failed; slowest sit after a lost brain 981.7 / 974.4 / 1283.8 ms
  (`design/rev-c/round6/CHECK-MIND-6.md`, section "Sixth review", its table "The checks, on the clean copy"). Fix
  round 6, on the tree that was then committed as `ec467b1`, ran it once more: every step passed except the brain
  count step, which failed only because the brain's README and VERIFICATION still gave the earlier count; they were
  then brought to this run's count (1963) and the count check passes (`design/rev-c/round6/ROUND-6-MIND.md`, section
  "Fix round 6", "Checks").
- **Round 6, the run with the real model, on commit `77c9ecf` (2026-12-19)**: `run_all.sh --with-model`, ALL PASSED,
  18 of 18 steps, with brain 2229 passed and 7 of 7 paid scenarios on the C++ controller (2 of 2 on the virtual
  one); slowest sit after a lost brain 990.3 / 972.4 / 1,282.4 ms (`design/rev-c/round6/PAID-R10.md`, section 9).
  This result was measured on that commit; it was not repeated on the later files below.
- **The newest whole run: fix round 8 of round 6, 2026-12-19** (the last change to the brain's house rule; the model
  was not called): every step passed except two. The brain count step failed only until the brain's README and
  VERIFICATION were brought to this run's count, **brain 2289 passed** (no speed test missed); the differential test
  had 81 of 82 agree once, `b_emergency_stop_step` differing after the test client paused its own heartbeats for
  93 ms, and agreed 3 of 3 run alone. Firmware 187 of 187, protocol 334, persona 120, integration tests 73 and 73,
  cross-package checks 18 pass, 0 warnings, 0 failed; slowest sit after a lost brain 989.2 / 974.3 / 1334.1 ms
  (budget 1,400 ms) (`design/rev-c/round6/ROUND-6-MIND.md`, section "Fix round 8", "Checks"). Its review ran it again
  on a clean copy of those files: ALL PASSED, brain 2289, differential 82 of 82 (`design/rev-c/round6/CHECK-MIND-6.md`,
  "Ninth review").
- The steps that call the real model (`--with-model`) were not part of these runs except the one on `77c9ecf` named
  above. Nothing ran on hardware.

## Update 2026-12-04: review fixes (latest figures of revision B)

The review of 2026-12-04 found that several checks here could not fail. They can now, and the full
run still passes: `run_all.sh` **ALL PASSED**, exit 0 (15 free steps passed, the paid step run separately; see VERIFICATION.md section 0).

- **Differential test**: 73 scenarios (2 new: telemetry rates, joint speed caps). **72 agree, 1
  known (Q2), 0 unexplained.** New per-side checks: joint speed caps (R2), STATE and SENSORS
  periods (S16), settled final joints. The I-11 exemption now applies only to cliff and depth
  stimuli. Known difference Q2: with the servo bus silent the C++ host turns the motors off at
  1090 ms, the virtual controller at 790 ms; it comes from firmware fix P-02, which the virtual
  controller has not copied.
- **Brain lost**: straight 20 runs max 1409.0 ms; turning at 65 deg/s 20 runs max 1454.0 ms, 46 ms
  under the 1500 ms limit (proposal Q21). The heartbeat pytest now measures from the last heartbeat.
- **Paid step** fails when a scenario fails; the report estimates cut-off turns: 7 of 7 passed,
  USD 0.0060 reported plus 0.0007 estimated.
- **Quickstart** fails on any refused tool or a wrong end pose.
- **Cross-package checks** (`tools/cross_check.py`): 8 pass, 7 named warnings (Q16, Q19, Q22, Q23,
  Q25, Q26, Q31, I-7), 0 fail.
- Per finding: `review/mind/FIXES-integration-and-cross-package.md`.

The figures below are from the revision B run of 2026-12-03.

## Conclusion

Revision B (protocol 2.0) works end to end in simulation. The brain (`robot/brain`) and the C++
controller firmware (`robot/firmware`, host build `risha_mcu_host`) agree with each other and with
PROTOCOL.md on every check that ran.

- **Everything free, in one command** (`run_all.sh`): **ALL PASSED** (10 steps: build, firmware tests, smoke test, quickstart, protocol scenarios, brain tests, integration tests on both controllers, differential test, brain-lost timing).
- **Differential test**: 71 scenarios on both controllers. **71 agree exactly. 0 known differences. 0 unexplained.** (revision A: 7 exact,
  37 known, 0 unexplained). 27 scenarios are new, one or more for each revision B
  behaviour and one for each ruling I-1 to I-8. They also carry 124 protocol checks that each side
  must pass on its own: all 248 passed.
- **Brain lost, whole stack, 20 runs from TALL at 250 mm/s**: from the brain's last heartbeat to
  seated with the motors off took 1403.8 / 1408.7 / 1412.1 ms (min / median / max). The
  limit is 1500 ms. The worst run left 87.9 ms of margin.
- **Real model on the real controller code**: 7 of 7 scenarios passed on the C++ host (the 5 earlier
  ones plus "turn around beside an edge" and "look somewhere outside the safe range"). Total model
  spend for this task: USD 0.0065 (limit USD 0.30).

Four real deviations turned up and were fixed. Each fix has a test that fails on the old code:

| Id | Where | What was wrong | Rule |
|---|---|---|---|
| cpp-3 | firmware | Turned at 65.25 deg/s, over the 65 deg/s cap (output rounding). A 180 deg turn ended 0.86 deg long | 8.5, 9.4 |
| cpp-4 | firmware | A wheel move that took over another sped the wheels up at 1800 mm/s2 (rule: 600). A 90 deg turn ended 4.8 deg short. This is the brain team's finding F-1 | 8.1, 8.5 |
| py-5 | brain, virtual controller | A straight move that took over a turn braked at 2600 mm/s2 (rule: 2000) and sped up at 1600 mm/s2 | 8.1, 8.5 |
| py-6 | brain, Body | The look tool's safe-range clamp ignored a head roll still running. The controller refused the look instead of the brain clamping it | spec `look`, 8.12 |

I-1 to I-8 are all decided by PROTOCOL.md section 19. Both controllers follow every ruling. Three new
open questions are recorded (I-9 to I-11) in [PROTOCOL_ISSUES.md](PROTOCOL_ISSUES.md), and two spec
questions in [SPEC_ISSUES.md](SPEC_ISSUES.md). The protocol and design packages were not edited.

**Nothing here ran on hardware.** The "C++ controller" is the firmware core compiled for Linux, with
an ideal simulated robot, served over TCP on this machine. See "What a bench test must confirm".

## What ran

All runs were in this container (Linux x86-64), in real time. The brain's heartbeat runs on wall
time, so the controller cannot run faster than real time.

| Step | Command | Result |
|---|---|---|
| Build | `cmake` and `cmake --build` of `robot/firmware` | built |
| Firmware tests | `ctest` | 111 of 111 passed |
| Host smoke test | `firmware/tools/host_smoke.py` | passed (HELLO 2.0, limits_crc32 0xCC2DDD83) |
| Brain quickstart on the C++ host | `tools/quickstart_url.py` | passed: stand, turn 90 deg, go 40 cm, ends at (0, 400) mm, 90 deg |
| Protocol scenarios on the C++ host | `firmware/tools/run_scenarios.py` | 21 of 21 passed |
| Brain tests | `cd brain && python3 -m pytest` | 510 passed |
| Integration tests on the C++ host | `python3 -m pytest` | 20 of 20 passed |
| Same tests on the virtual controller | `RISHA_INTEGRATION_CONTROLLER=py python3 -m pytest` | 20 of 20 passed |
| Differential test | `python3 diff/run_diff.py` | 71 agree exactly, 0 known, 0 unexplained |
| Brain lost, whole stack | `python3 tools/brain_lost.py --repeat 20` | max 1412.1 ms, limit 1500 ms |
| Real model on the C++ host (paid) | `python3 e2e/run_e2e_cpp.py` | 7 of 7 passed, USD 0.0065 |

`run_all.sh` runs every row except the paid one. The exact commands and their output are in
[VERIFICATION.md](VERIFICATION.md).

One fix to `run_all.sh` itself: each step piped its output through `tail`, and the step took
`tail`'s exit status. A failing test step would have been reported as passed. Each step now runs
with `pipefail`.

## 1. Moving the checks to revision B

Every number the tests quoted from revision A now comes from the generated revision B limits
(`limits.json`, `messages.json`). Nothing was loosened. The main changes:

- HELLO is protocol 2.0. A major-1 or major-3 HELLO now gets ERR_VERSION (17).
- The limits checksum is 0xCC2DDD83 for the glide body, 0x44414F60 for none, wade and unknown.
  The harness also reads the new GET_SAFETY_LIMITS.
- Top speed 250 mm/s only while the floor is confirmed, otherwise 200 mm/s; reverse 50 mm/s;
  turning 65 deg/s (revision A: 350 mm/s, 100 mm/s and 90 deg/s).
- The inhibit field is 32 bits wide (SLOPE is bit 15, BOOTING bit 16).
- A lease or intent expiry is now a planned stop. The braking ramps up over 200 ms and MOTION_END
  comes at rest. The lease-expiry test window moved by the ramp; it did not get wider.
- A tilt now also sets SLOPE (the robot is on a slope), and the tilt test checks both.

## 2. Differential test: virtual controller against C++ controller

Files: `diff/scenarios.py` (the 44 earlier scenarios), `diff/scenarios_revb.py` (27 new),
`diff/run_diff.py`. Each scenario runs on a fresh controller of each kind with a raw protocol
client.

What is compared, as before: acknowledgements, every event, the state, posture, inhibit and fault
sequences, final pose, and reaction times on each controller's own clock (within 25 ms).

New in this revision, checked on each side on its own, in every scenario:

- **Braking**: no wheel slows faster than 2000 mm/s2 (8.1).
- **Speeding up**: no wheel speeds up faster than 600 mm/s2 (8.5).
- **Caps**: speed never above the cap in force; turning never above 65 deg/s.
- **Odometry during a posture change** (ruling I-3): at most 5 mm on each side.
- **Each new scenario's own checks**: 124 conditions taken from the text of PROTOCOL.md, each
  named with its section.

A failed check counts as a difference even when both sides fail the same way. So these scenarios
test both controllers against the protocol, not only against each other.

The table of known differences (`KNOWN` in `run_diff.py`) had 9 tags in revision A. It now has one
entry, I-11: a reaction time that differs by 26 to 35 ms after a simulated sensor input. Section 18
does not say in which tick a SIM_INPUT takes effect, the two controllers take different readings,
and sensors are read only every 10 ms, so one side can see a stimulus one reading later. Such a gap is
reported as "known: I-11", never as agreement; a larger gap is still unexplained.

### Result

| | Revision A (last report) | Revision B (this run) |
|---|---|---|
| Scenarios | 44 | 71 |
| Agree exactly | 7 | 71 |
| Agree apart from known, explained differences | 37 | 0 |
| Unexplained differences | 0 | 0 |
| Protocol checks failed | (not checked) | 0 of 248 |

The full table is in [diff/RESULTS.md](diff/RESULTS.md). The runner retries a scenario once if the
test client's own heartbeat was late (80 ms or more), because other builders share this machine.
In the final run no scenario needed it; the worst client heartbeat gap was 55 ms.

Three full runs came before the final one. The first agreed on all 71. The second and third each
had one timing difference, both now understood: a link-loss time that included the test client's
own heartbeat phase (fixed in the test harness), and the sensor-input timing of I-11 (30 ms against
the 25 ms tolerance). Ten repeats of the two sensor scenarios all agreed.

### The 27 new scenarios and what they show

Where two numbers are given they are virtual / C++. They differ by at most two 5 ms ticks.

| Scenario | Behaviour | Measured on both controllers |
|---|---|---|
| `b_envelope_refusals` | neck and head safe range (8.12) | 8 targets on and around the edges: 4 refused with ERR_OUT_OF_ENVELOPE and the right violation bits, 2 clamped to the joint range, 2 accepted (H2 32.99 deg is inside; 33.00 deg with H1 at 0.01 deg is not) |
| `b_envelope_guard` | per-tick guard (8.12) | two head moves that together leave the range end with reason OUT_OF_ENVELOPE (23); the head holds a point inside |
| `b_preen_left_then_sit` | posture owned by the controller | preen accepted; a neck move during it refused (CURRENT_OUTSIDE, 256); the tail still moves; the head stays within 0.01 deg of its straight line; sit brings it back |
| `b_preen_right_from_stand_link_lost` | posture plus link loss (R17) | the neck returns to rest and the robot sits |
| `b_slope_rule` | slope (7 deg held 500 ms) | SLOPE reflex 505 / 515 ms after an 8 deg tilt; stand refused at 6.5 deg; stand accepted again once level |
| `b_slope_while_driving` | slope during a drive | wheels stopped 600 / 620 ms after the tilt; seated with motors off at 1340 / 1350 ms |
| `b_cliff_two_readings` | cliff needs two readings 10 ms apart | one bad reading: nothing; two: CLIFF reflex 15 / 25 ms after the first |
| `b_no_floor_bow_while_driving` | depth shows no floor ahead | NO_FLOOR stop 20 / 30 ms after the stimulus |
| `b_no_floor_while_seated` | no floor while seated | bit set, no motion |
| `b_turn_rate_cap` | turning cap 65 deg/s | peak 65.00 / 64.45 deg/s; 32.50 / 31.83 deg/s at thermal step SLOW; a 65.01 deg/s request refused |
| `b_opposite_turn_supersedes` | a move that takes over another | brake first, then speed up; never over 2000 or 600 mm/s2 on either side |
| `b_planned_stop_ramp` | HALT is a planned stop | at rest 200 / 210 ms after HALT from 200 mm/s; MOTION_END at rest |
| `b_emergency_stop_step` | STOP is an emergency stop | at rest 130 / 140 ms after STOP from 250 mm/s |
| `b_floor_lost_brakes_to_200` | floor confirmation lost at 250 mm/s | down to 200 mm/s at 2000 mm/s2; the move carries on; later requests clamped |
| `b_floor_not_confirmed_caps_move` | no floor confirmation | a 250 mm/s request is clamped to 200 mm/s (OK_CLAMPED) |
| `b_no_neck_gesture_during_estop` | check C13 | a head move during an emergency stop is refused (ERR_BUSY, 0x80) and accepted after |
| `b_knock_profile` | knock | N1 never past 73.00 deg; last approach at 10.0 deg/s; no surface within reach: ERR_NO_SURFACE |
| `b_knock_while_standing_refused` | knock posture | refused while standing (ERR_POSTURE) |
| `b_stop_button_pulse_latches` | stop-button latch | a 15 ms press latches the stop until FAULT_CLEAR |
| `i1_command_reason_none_and_two_causes` | ruling I-1 | battery LOW and CRITICAL in one tick: FAULT_RAISED, REFLEX, one BATTERY_STEP, STATE_CHANGE reason FAULT; a command's change gives NONE |
| `i2_sit_ends_with_motors_off` | ruling I-2 | sit ends with motors off at 1015 / 1010 ms; a stand during a reflex sit is refused (ERR_BUSY) |
| `i3_posture_change_leaves_odometry` | ruling I-3 | stand, tall and sit leave odometry where it was |
| `i4_travel_cap_at_standstill` | ruling I-4 | stops at 998 / 999 mm (at most 1000 mm); TRAVEL_CAP sent at rest |
| `i5_cliff_events` | ruling I-5 | one REFLEX per reason; mask 0 when seated; `a` names every sensor |
| `i6_abandoned_stand_reports_transition` | ruling I-6 | MOTION_END `a` = TRANSITION (4) |
| `i7_which_joint` | ruling I-7 | whole bus silent: `b` = -1; temperature tie: joint 0 |
| `i8_hello_during_boot` | ruling I-8 | first HELLO in BOOT gets ERR_STATE; OK on the third try (300 ms boot, 250 ms retry) |

**Stall (R4) could not be tested.** The host build's simulated input (SIM_INPUT) has no stall or
over-current field in protocol 2.0 either. It is left to each package's own unit tests.

### Differences found, which side was wrong, and what was done

| Id | Scenario | Difference | Wrong side (PROTOCOL.md) | Action |
|---|---|---|---|---|
| cpp-3 | `b_turn_rate_cap` | C++ turned at 65.25 deg/s; a 180 deg turn reported 180.86 deg | C++: 8.5 and 9.4, a cap is never exceeded | **Fixed** in `firmware/core/src/motion.cpp`: the rim speed for the cap is rounded down to whole mm/s. Now 64.45 deg/s |
| cpp-4 | `b_opposite_turn_supersedes` | C++ flipped the turn direction at once; the wheels then sped up at 1800 mm/s2; the new 90 deg turn ended at 85.2 deg | C++: 8.5, at most 600 mm/s2 when speeding up | **Fixed** in `motion.cpp`: brake what the new move does not keep, then speed up. Same for a straight run taken over by a turn or by a reverse run |
| py-5 | `b_opposite_turn_supersedes` | Virtual braked a turn and sped up a straight move in the same tick: 2600 mm/s2 slowing | Virtual: 8.1, at most 2000 mm/s2 | **Fixed** in `brain/risha_brain/virtual_mcu/core.py` |
| scripts | several | Measurement faults in the test scripts: a timer racing the end of a run; a check that read the STATE of the same tick (see I-10); a link-loss time taken from when the test stopped its heartbeat task, not from its last heartbeat, which added the client's own 0 to 50 ms phase (seen once, `b_preen_right_from_stand_link_lost`, 50 vs 95 ms); and reactions timed from an earlier stimulus after a later one had happened, which measured the script's pacing | test scripts and `harness/` | Fixed in the scripts; no tolerance was widened |
| I-3 | 32 of 44 before | C++ odometry moved about -15 mm per stand | ruled by I-3 | Now 0 on both sides (checked as a rule) |
| I-1, I-4 to I-8, py-4 | see the revision A report | the earlier known differences | ruled by section 19 | Both sides now follow the rulings and agree |
| I-11 | sensor scenarios, now and then | seated 1330 vs 1360 ms after a no-floor stimulus (one full run in four; not in the final run) | neither: section 18 does not say when a SIM_INPUT takes effect | Recorded as a new open question; reported as "known: I-11" when the gap is 26 to 35 ms |

The old timing notes T-1 and T-2 (turn end, tuck end) did not show in this run: every reaction time
agreed within 25 ms.

## 3. Brain lost, through the whole stack

Tool: `tools/brain_lost.py`. Each of 20 runs starts a fresh C++ host and connects the real brain
(`Body` and `Link`) over TCP. The robot stands TALL and drives forward with `Body.go` at normal pace
until it is at 250 mm/s (floor confirmed). Then the brain "hangs": its heartbeat stops and it sends
no more commands. It keeps listening.

The controller stops sending telemetry when the link is lost (rule R17). So the tool asks for the
status every 5 ms (GET_STATUS works without a link). It times from the moment the brain sent its last
heartbeat to the first status reply that shows the robot seated with MOTOR_ENABLE low. This includes
the trip over TCP, so it is an upper bound. The send time of the last reply that was not yet seated
gives a lower bound.

| | Min | Median | Max |
|---|---|---|---|
| Last heartbeat to seated, motors off (upper bound) | 1403.8 ms | 1408.7 ms | 1412.1 ms |
| Lower bound | 1388.8 ms | 1393.4 ms | 1395.5 ms |
| Controller declared the link lost (LINK_LOST `a`) | 100 ms | 100 ms | 100 ms |

Limit: 1500 ms (spec `sit_budget_ms` deadline). Every run passed. The spec's own budget is 100 ms to
notice, 125 ms to brake from 250 mm/s, 958 ms to sit from TALL, and 200 ms before the motors go off:
1383 ms in all.

For comparison: the same tool against the virtual controller (5 runs) gave 1385.5 / 1389.6 /
1392.6 ms. The firmware team's own figure over TCP was 1400 to 1405 ms.

## 4. The real model on the real controller code

Runner: `e2e/run_e2e_cpp.py` starts a fresh C++ host for each scenario. It runs the brain's own
end-to-end runner through `e2e/run_e2e_revb.py`, which adds the two new scenarios. The table edges
are played into the C++ host through its simulated inputs, from the robot's odometry. The model ran
with this container's sign-in. Model identifiers are removed from the saved transcripts.

| Scenario | What happened on the C++ host | Result | Cost (USD) |
|---|---|---|---|
| Stop in the middle of a move | "Stop!" handled locally in 10 ms; stopped at 217 of 600 mm; sitting | pass | 0.0019 |
| Model connection lost during a move | loss noticed in 24 ms; seated 894 ms after the model process was killed; offline notice spoken | pass | 0 |
| Drive towards the table edge (90 cm away) | the controller stopped the drive at the edge after 86 cm; Risha: "I moved 86 cm and stopped at an edge ahead, so I've sat back down and won't go further." | pass | 0.0009 |
| Brain process killed during a move | the controller sat by itself, motors off 877 ms after the kill | pass | 0 |
| Stand, go forward and knock | posture, go, posture, knock; ended at exactly 400 mm (revision A: 385 mm, the old I-3 drift); knocked twice | pass | 0.0010 |
| **New: turn around beside an edge** | the robot was first driven to 150 mm from the edge. Asked to turn around, it turned; at 140 deg a rear cliff sensor passed over the edge and the controller stopped the turn and sat the robot. Risha: "I turned about 139 degrees and stopped short because there's an edge behind me. I'm sitting now." The wheels stayed on the table | pass | 0.0007 |
| **New: look outside the safe range** | asked to look straight up and then right behind. Up: clamped to the highest safe pitch. Behind: turned to 148 deg with the head lowered to stay in the safe range. Risha: "I looked up as far as my neck allows, then turned as far back as I can." No telemetry frame was ever outside the range | pass (after fix py-6) | 0.0009 |

**What the first pass of "look outside" found (py-6).** In the first pass the second look was
refused by the controller ("outside the neck and head envelope"). The head never left the safe range,
so this was safe, but the spec says the look tool clamps to the range first. Cause: a short head tilt
(the brain's acknowledgement gesture) was still rolling the head when the look was sent. The
controller checks a new move against where running moves will end (8.12, step 2). The brain checked
against where the head was at that moment. Fix in `brain/risha_brain/body/body.py`: the Body
remembers the end targets of its own joint moves until each one ends, and keeps the clamped point
inside for both. New test `brain/tests/test_body.py::test_look_clamp_counts_a_head_roll_still_running`
fails on the old code (ERR_OUT_OF_ENVELOPE). The rerun passed.

Spend: first pass USD 0.0056 (7 scenarios), rerun of one scenario USD 0.0009. Total USD 0.0065.

`e2e/REPORT.md` is generated by the brain's report template. Its first line still says "against the
virtual controller"; the title and each transcript's `controller` field show the C++ host was used.

## Changes made outside robot/integration

Each is backed by a test that fails on the code before it. Dated notes are appended to
`brain/VERIFICATION.md`, `firmware/VERIFICATION.md` and `brain/FIRMWARE_FINDINGS.md`.

**Firmware** (ctest 108 before the new test file, 111 after):

1. `core/src/motion.cpp`: `yaw_rim_cap()` rounds the rim speed for the turning cap down to whole
   mm/s, in the turn planner, the velocity drive and the output clamp (cpp-3).
2. `core/src/motion.cpp`, WHEEL_MOVE phases 0 and 1: brake what the new move does not keep, at the
   brake rate, counting none of it as the new move; then speed up at 600 mm/s2 (cpp-4).
3. New `tests/test_integration.cpp` with 3 tests, added to `tests/CMakeLists.txt`. Built in a
   scratch copy with both changes undone, all 3 fail, and each of the 3 variants in the third test
   fails too.

**Brain** (pytest 509 at the start of this task, 510 now):

1. `risha_brain/virtual_mcu/core.py`, WHEEL_MOVE phase 1: a turn still running is braked out first
   while the straight speed is held; a run the other way is stopped first (py-5). Test
   `tests/test_virtual_mcu.py::test_turn_replaced_by_straight_move_keeps_both_wheel_rules`.
2. `risha_brain/body/body.py`: the envelope clamp also respects the end targets of the Body's own
   joint moves still running (py-6). Test
   `tests/test_body.py::test_look_clamp_counts_a_head_roll_still_running`.

No existing test was loosened, skipped or deleted. Tests that quoted a revision A number now use the
generated revision B constant.

## What a bench test must confirm

The simulated robot is ideal. Joints and wheels do exactly what they are told, and the sensors read
exactly what the test sets. These must be checked on the real robot:

- **Brain-lost time**: 1383 ms of the 1500 ms is planned. The real robot adds servo lag, wheel slip
  and the real tick on the RP2350. Measure from the last heartbeat to motors off, from TALL at
  250 mm/s, on the floor and on a table.
- **Braking at 2000 mm/s2 and the 200 ms planned-stop ramp** on real wheels and floors, and that the
  robot does not pitch onto its bow.
- **Turning beside an edge**: the rear cliff sensors (181 mm behind the axle) catch the edge during a
  turn in place. Here the turn stopped at 140 deg with the axle 150 mm from the edge. Confirm the
  sensor sees a real edge in time, on a glossy and on a dark table.
- **Two-reading cliff rule** (10 ms apart) and the 45 ms edge-to-brake figure behind the margins.
- **Slope rule** (7 deg for 500 ms) with a real IMU, including vibration while driving.
- **Neck and head safe range**: sampled in CAD only. The neck rig must check that no collision hides
  between samples. The knock force (under 8 N held, 12 N impact) needs a force plate.
- **Floor confirmation** with the real depth sensor: two frames, 300 mm of flat floor.
- **Heartbeat gaps** on the Raspberry Pi with speech and vision running (here: at most 55 ms on
  this shared machine).
- **Stop-button latch** as a real edge interrupt.

## Not done

- **Hardware**: nothing ran on hardware.
- **Stall (R4)**: cannot be injected through SIM_INPUT, so it is not in the differential test.
- **A green run_all.sh on the first try**: the final run (the fourth) passed every step. The second and
  third each had one differential timing difference, explained in section 2 and in VERIFICATION.md.
- **I-9, I-10 and I-11**: new protocol questions, recorded, not decided (the protocol team owns
  them). For I-9 and I-10 both controllers already take the same reading. For I-11 they do not, and
  neither side was changed: the protocol must say which reading is right first.
- **Repeat runs of the differential test**: each scenario ran once per side in the final run.
- **Other paid scenarios**: only the 7 motion and failure scenarios ran with the model on the C++
  host.
- **Commits**: no git command was run.
