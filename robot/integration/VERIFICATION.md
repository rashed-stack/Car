# Integration verification: commands run and their real output

## C. Revision C install, 2026-12-16 (latest; C.0 is the newest; sections 0 to 5 below are the revision B record)

**Update 2026-12-19 (round 6).** This section C is the record of the install in a private copy on 2026-12-16, and
"newest" in its headings means the newest run of that install. Since then `run_all.sh` has run on the official
files: at the landing of revision C on 2026-12-18, ALL PASSED (`design/rev-c/landing/run_all.log`, line 214;
`design/rev-c/landing/LANDING-RECORD.md`), and in round 6 on the mind side's changes (`design/rev-c/round6/CHECK-MIND-6.md`,
"Sixth review": ALL PASSED; `design/rev-c/round6/ROUND-6-MIND.md`, "Fix round 6", "Checks": every step passed but the
brain count step, whose documents were then brought to the run's count). Their figures are summed up at the top of
`REPORT.md`. The tables below are not changed.

Run in a private copy of the repository with the design, protocol, firmware, brain and persona bundles of
`design/rev-c/apply/` applied, then this package's work. Spec `design/spec.json` sha256 7c9fa276..., protocol
2.1. `$WORK` is the private work folder given to `run_all.sh` through `RISHA_WORK`. Every heavy command ran with
`nice -n 19`, one at a time. Nothing ran on hardware; no paid model call was made. Logs: `design/rev-c/apply/integration/logs/`.

### C.0 After the CHECK-MIND fix round 1 (2026-12-16; newest)

The independent check of the mind-side bundles (`design/rev-c/apply/CHECK-MIND.md`, M1 to M8) led to fixes in
the firmware (a STATE frame reported 4 mm/s inside the start settle after a hip move, M5; tests for the start
settle and for each layer of "no back-off in TALL"), the brain (the audit log's 30-day figure now holds in every
path, M4; tests for the wheel hold, the sit-done bound and the retrace allowance) and here: a differential
scenario `c_hip_move_with_the_wheels_commanded` (M2, M5) and `harness/scen.py` reading the half track from
limits.json (M7). `RISHA_WORK=$WORK bash run_all.sh` (`logs/fix1_run_all.log`), exit 1:

| Step | Result |
|---|---|
| build, ctest, host smoke, quickstart | passed (ctest 185 of 185) |
| protocol scenarios, protocol, persona | passed (31 of 31, 334, 99) |
| brain unit tests, brain test count | passed (1332 passed) |
| integration tests, C++ host | 72 passed |
| integration tests, virtual controller | FAILED: 1 failed, 71 passed (below) |
| collision_free.json, cross-package checks | passed (18 pass, 0 warnings, 0 failed) |
| differential test | 82 of 82 agree |
| brain lost (max standing / arcs and spins / tall) | passed: 994.1 / 973.8 / 1285.2 ms, every run under 1,400 ms |

The one failure: `tests/test_skill_clips.py::test_shipped_clip_plays_through_the_app[wind-down/moves/settle.json]`
read H2 0.0 against -6.65 deg after the brain's link dropped mid-test ("the heartbeat helper stopped: the event
loop had not checked in for 45932754 ms"). That figure is the machine's whole uptime clock, so the helper read a
check-in time near zero: a fault in the heartbeat helper's shared record (`brain/risha_brain/link/`, unchanged
since the base and not touched by revision C), on the safe side (the link drops and the robot sits). The cause is
not found in this round; it is reported, not fixed. Run alone three times: 3 passed
(`logs/fix1_skill_clips_settle_alone.log`); the whole virtual-controller suite run alone: 72 passed
(`logs/fix1_integration_py_alone.log`). No limit was changed.

The new scenario run alone three times: 3 of 3 agree, the drive starting 195 to 200 ms after the hip move ends
(start settle 200 ms) with no body speed reported inside the settle (`logs/fix1_diff_hip_move.log`). With the
wheel hold removed from the virtual controller (brain mutation V01) it differs: "SIM_STATUS showed WHEEL_HOLD"
fails on the virtual side (`logs/fix1_diff_hip_move_V01_removed.log`). The same removal is entry 16 of
`design/rev-c/apply/integration/mutate_integration.py`: CAUGHT (`logs/fix1_mutation.log`; entries 1 to 15 as in C.4).

### C.1 Before this work: `RISHA_WORK=$WORK bash run_all.sh` exit 1 (`logs/run_all_before.log`)

| Step | Result |
|---|---|
| build, ctest, host smoke, quickstart | passed (ctest 180 of 180) |
| protocol scenarios on the C++ host | FAILED: 29 of 31 (two vectors did not fit revision C; protocol C-8) |
| protocol, persona tests | passed (333, 99) |
| brain tests | FAILED: 1 failed, 1319 passed (a 5 ms timing test at 5.69 ms under load) |
| brain test count | FAILED (follows from the line above) |
| integration tests, C++ host and virtual controller | FAILED: 12 failed, 36 passed on each |
| cross-package checks | FAILED: 8 pass, 6 warnings, 2 failed (ctest count; brain frames at H2 -25 and -28 against the revision B head range) |
| differential test | FAILED: 13 of 73 agree, 60 differ |
| brain lost, straight and turning | FAILED: the runs drove in TALL, which revision C refuses |

### C.2 After: `RISHA_WORK=$WORK bash run_all.sh`, twice: ALL PASSED, exit 0

| Step | Run 1 (`logs/run_all_run1.log`) | Run 2 (`logs/run_all_run2.log`) |
|---|---|---|
| build firmware host | passed | passed |
| firmware ctest | 183 of 183 | 183 of 183 |
| host smoke | passed | passed |
| brain quickstart on the C++ host | passed | passed |
| protocol scenarios on the C++ host (vectors.json) | 31 of 31 | 31 of 31 |
| protocol package tests | 334 passed | 334 passed |
| persona package tests | 99 passed | 99 passed |
| brain unit tests | 1324 passed | 1324 passed |
| brain test count in README/VERIFICATION | passed | passed |
| integration tests, C++ host | 72 passed | 72 passed |
| integration tests, virtual controller | 72 passed | 72 passed |
| collision_free.json is the tool output | passed | passed |
| cross-package checks | 18 pass, 0 warnings, 0 failed | 18 pass, 0 warnings, 0 failed |
| differential test | 81 of 81 agree | 81 of 81 agree |
| brain lost standing, arcs and spins, tall | passed (each run under 1,400 ms) | passed (each run under 1,400 ms) |

Skipped, both runs: the paid step (`--with-model`: the brain app end to end with the real model on the C++ host).
It is a check after landing (`design/rev-c/apply/LANDING-MIND.md`).

Brain lost through the whole stack, last heartbeat to seated with the motors off (C++ host; spec budget 100 ms
detection + 1,300 ms sit = 1,400 ms, deadline 1,500 ms):

| Case | Runs | Run 1 min / median / max (ms) | Run 2 min / median / max (ms) |
|---|---|---|---|
| standing, straight at 180 mm/s | 20 | 930.9 / 984.0 / 989.8 | 930.5 / 983.1 / 990.5 |
| arcs at 30 deg/s (faster wheel 150 mm/s) and spins at 50 deg/s | 20 | 876.1 / 922.8 / 973.8 | 876.0 / 902.8 / 969.8 |
| tall, not moving | 10 | 1275.7 / 1279.9 / 1284.2 | 1277.3 / 1282.9 / 1285.0 |

### C.3 Timing tests

The one timing failure of the baseline (`brain/tests/test_round4_fixes3.py::test_w3_the_check_on_5000_characters_stays_under_5_ms`,
5.69 ms against 5 ms under load) run alone three times: 3 passed (`logs/timing_w3_alone.log`); it also passed
inside both full runs. The firmware protocol scenario `scn_b_slope_rule` (SLOPE_MODE event within 25 ms) missed
once in nine runs during the work (37.9 ms; `logs/scenarios_cpp_run2.log`), then passed 3 of 3 alone
(`logs/scenarios_slope_rule_alone.log`) and 31 of 31 inside both full runs. No limit was widened.

### C.4 Rule removals (`design/rev-c/apply/integration/mutate_integration.py`, in a copy)

15 rules removed one at a time; each time the named test or differential scenario fails: 15 of 15 caught
(`logs/mutation.log`; table in `design/rev-c/apply/integration/REPORT.md`). The fixes in other packages have
their own removals: firmware C-10, C-11, C-12 (`logs/mut_fw_state_speed.log`, `mut_fw_lights.log`,
`mut_fw_arc.log`), brain RC-7, RC-8, RC-9 (`logs/mut_brain_arc.log`, `mut_brain_rounding.log`,
`mut_brain_slope_ref.log`), protocol C-8 (`test_c9_scenarios_fit_the_revision_c_rules` fails on the old vectors,
`logs/proto_c9_old_vectors.log`).

### C.5 Commands

```
cd robot/integration
RISHA_WORK=$WORK bash run_all.sh                                    # C.2
python3 tools/make_collision_free.py gapmap.json --check            # exit 0
python3 tools/cross_check.py --build $WORK/build                    # 18 pass, 0 warnings, 0 failed
python3 diff/run_diff.py --out $WORK/diff                           # 82 of 82 agree (81 before C.0)
python3 tools/brain_lost.py --repeat 20 --budget                    # standing, 180 mm/s
python3 tools/brain_lost.py --repeat 20 --turn --budget             # arcs 30 deg/s, spins 50 deg/s
python3 tools/brain_lost.py --repeat 10 --tall --budget             # tall, not moving
<py-cad> tools/gapmap.py --cad ../cad gapmap.json                   # 1188 poses on the revision C CAD
python3 tools/make_collision_free.py gapmap.json                    # H2 -2800..2900 cdeg, revision C
```


## 0. Review fixes, 2026-12-04 (latest run; sections 1 to 5 below are the revision B run of 2026-12-03)

Everything below ran in this container on 2026-12-04. Nothing ran on hardware. `$WORK` is the
private work folder given to `run_all.sh` through `RISHA_WORK`, outside the repository.

### 0.1 `RISHA_WORK=$WORK bash run_all.sh` (all free checks): ALL PASSED, exit 0

Started about 05:58 UTC, ended 06:17 UTC; load average 0.9 to 2.1 while it ran. Key lines, as
printed (the per-scenario lines of the differential test are in `diff/last_run.txt`):

```
100% tests passed, 0 tests failed out of 149
ok   HELLO 2.0 answered OK
ok   GET_SAFETY_LIMITS answered
ok   LEASE OK
ok   POSTURE STAND accepted
ok   MOTION_END after stand (0.81 s)
ok   WHEEL_MOVE 200 mm accepted
ok   WHEEL_MOVE ended DONE, a = 200 mm (('EVENT', {'t_ms': 2710, 'event': 1, 'reason': 1, 'mask': 128, 'cmd_id': 20, 'cmd_seq': 30, 'a': 200, 'b': 0, 'seq': 5}))
ok   STATE telemetry streaming (218 frames)
ok   EVENT LINK_LOST after heartbeats stopped
ok   reconnect and HELLO
ok   spine sat the robot by itself (posture 0)
hello: result=0 body_type=1 limits_crc32=0xCC2DDD83 limits_ok=True
go: Turned 90 deg left, moved 40 cm forward. Stopped: done.
quickstart: all three calls accepted, pose as expected
21 of 21 scenario runs passed
258 passed in 1.03s
35 passed in 8.36s
618 passed in 111.12s (0:01:51)
44 passed in 55.84s
44 passed in 57.41s
PASS  limits_outside_crc: 50 figure groups outside the checksum match limits.json in $WORK/build/gen/risha_gen/limits.h
WARN  limits_outside_crc: open proposal Q22 (review P-09): the limits checksum covers motion 32/32, safety 63/63, reflex 0/12, link 0/16, poses 0/37, bodies 0/9; on the robot the brain cannot see a spine built from other figures for the rest
PASS  ctest_count: firmware README and VERIFICATION say 149 tests, as ctest -N does
PASS  head_pitch: the brain clamps head pitch to -20.0..22.5 deg, the collision-free range
PASS  head_pitch: brain expressions: every absolute H2 target inside -20.0..22.5 deg
PASS  head_pitch: shipped skill clips: H2 inside the range even read against the soft range
WARN  head_pitch: open proposal Q19 (review I-1): persona/expressions.json has 12 frames with H2 outside -20.0..22.5 deg (working frame 0 (-25 deg), working frame 1 (-28 deg), working frame 2 (-25 deg), ...); the brain plays its own copy, clamped, so on a robot the head stops at -20 deg
WARN  head_pitch: open proposals Q16 and Q23 (review P-10, I-1): limits.json lets the spine and JOINT_MOVE use H2 -28..33 deg, and the spine's own poses use H2 preen_left -28, preen_right -28, knock 32 deg, outside the collision-free -20.0..22.5 deg of the revision B head
WARN  guest_house_controls: open proposal Q25 (review B07, S4): a guest (anyone in the room, a child, a television) may use 7 security tools with no question: unlock_front_door, alarm_disarm, open_garage, unlock_door, lock_unlock, alarm_control_panel_disarm, call_service
PASS  guest_house_controls: guests keep comfort controls (lights)
PASS  confirm_question: spoken question: 'Before I send email to someone@example.org, saying "The plumber comes at four": this sends, deletes or shares something; the owner has to say yes. Allow? Say yes or no.'
WARN  confirm_question: open proposal Q26 (review S5): persona/skills/agent-concierge/SKILL.md promises that a guest's yes does not count, but any voice in the room can answer the question (no voice identification)
PASS  guest_memory: persona memory README matches the brain (files people.md, places.md, preferences.md; guest memory calls refused)
WARN  guest_memory: open proposal Q31 (review S20): guests have no memory calls at all, so house-messenger notes from household members who are not the unlocked owner are not kept
WARN  shipped_clips: review I-7, open in the brain package: the app resolves clips under /root/.claude/skills, not the skill's own folder, so 2 of 2 shipped clips are refused: agent-concierge/moves/celebrate.json (no such clip: agent-concierge/moves/celebrate.json); wind-down/moves/settle.json (no such clip: wind-down/moves/settle.json)
72 of 73 agree exactly, 1 differ only in known, recorded ways, 0 have unexplained differences; results in $WORK/diff/results.json
brain lost -> seated, motors off (20 runs, cpp, tall, 250 mm/s, straight): min 1403.7 / median 1408.9 / max 1409.0 ms (lower bounds min 1388.9 / median 1394.05 / max 1394.3 ms); limit 1500 ms, margin 91 ms: PASS
brain lost -> seated, motors off (20 runs, cpp, tall, 250 mm/s, arc at 65 deg/s): min 1448.6 / median 1448.9 / max 1454.0 ms (lower bounds min 1433.8 / median 1434.0 / max 1439.2 ms); limit 1500 ms, margin 46 ms: PASS
WARNING (open proposal Q21, review P-03/I-12): turning at the yaw cap the sit takes at least 1434 ms from the last heartbeat, more than the spec's straight-line budget (1383 ms nominal); margin to 1500 ms is only 46 ms.
ALL PASSED
rc=0
 06:17:08 up  4:36,  0 user,  load average: 1.06, 1.12, 1.26
```

Counts in this run: firmware ctest 149 of 149; 21 of 21 protocol scenarios on the C++ host;
protocol package 258 passed; persona package 35 passed; brain 618 passed (its README and
VERIFICATION count checked by `scripts/doc_counts.py --check`); integration 44 passed on the C++
host and 44 on the virtual controller; cross-package checks 8 pass, 7 named warnings, 0 fail;
differential test 72 of 73 agree, 1 known (Q2), 0 unexplained; brain lost straight max 1409.0 ms,
turning max 1454.0 ms (limit 1500 ms).

### 0.2 Paid run with the real model (2026-12-04 05:56 UTC, load 1.2)

```
$ python3 e2e/run_e2e_cpp.py look_outside model_lost
paid end-to-end: 2 of 2 passed
```

look_outside: the head stopped at H2 22 deg and no STATE frame left -20..22.5 deg. model_lost:
passed. Spend USD 0.0014 reported plus about USD 0.0007 estimated for the cut-off model_lost turn.
`e2e/REPORT.md` was regenerated from all transcripts: 7 of 7 passed, USD 0.0060 reported plus
0.0007 estimated. The other five scenarios were not re-run.

### 0.3 Proofs that the new checks fail on the old code or a planted fault

Mutant controllers were built from copies of the firmware in a scratch folder; load 1.1 to 1.3.

| Fault planted | Before these fixes | Now |
|---|---|---|
| SENSORS at 5 Hz | old harness: 3 of 3 agree | r_telemetry_rates and stand_then_sit DIFFER on the C++ side |
| link loss detected 30 ms late | "known: I-11" 3 of 3 | b_preen_right_from_stand_link_lost DIFFER 3 of 3 |
| joint speed caps doubled (C++) | agree | "protocol R2 joint speed cap broken on cpp: H1 598 deg/s (cap 300)" |
| reflex sit at 40 instead of 45 deg/s | heartbeat test passes 3 of 3 (1505 to 1525 ms from the last heartbeat) | fails 3 of 3 (1524 ms) |
| body pitch tall 0 in the build | HELLO checksum 0xCC2DDD83, limits_ok True | `cross_check` FAIL, exit 1 |
| a host built with no body | old quickstart exit 0 | new quickstart exit 1 |
| brain before its owner-mode fix (6e0c314) | no test | owner-mode integration test fails |
| stall time x10, knock torque cap removed | agree | still agree: not visible over the link (proposal Q24); the firmware ctest catches both |

`tests/test_review_fixes.py` (23 tests) against a copy of the integration package before the
fixes: 13 of the first 14 failed, 1 control passed.


Everything below ran in this container (Linux x86-64) on 2026-12-03. Nothing ran on hardware.
`$WORK` is the scratch directory named at the top of `run_all.sh`
(`/tmp/claude-0/.../scratchpad/apply-work/integration`), outside the repository. Output is copied
as printed; long scratch paths are shortened to `$WORK`.

## 1. Everything except the paid model runs: `integration/run_all.sh`

The final run, after every fix in this report. It ended ALL PASSED.

```
$ robot/integration/run_all.sh

=== build firmware host (cmake)
-rwxr-xr-x 1 root root 2099312 Dec  3 22:07 $WORK/build/risha_mcu_host
=== build firmware host (cmake): passed

=== firmware unit tests (ctest)
100% tests passed, 0 tests failed out of 111

Total Test time (real) =  16.83 sec
=== firmware unit tests (ctest): passed

=== firmware host smoke test
ok   HELLO 2.0 answered OK
     limits_crc32 0xCC2DDD83, body_type 1
ok   GET_SAFETY_LIMITS answered
ok   LEASE OK
ok   POSTURE STAND accepted
ok   MOTION_END after stand (0.81 s)
ok   WHEEL_MOVE 200 mm accepted
ok   WHEEL_MOVE ended DONE, a = 200 mm (('EVENT', {'t_ms': 2710, 'event': 1, 'reason': 1, 'mask': 128, 'cmd_id': 20, 'cmd_seq': 30, 'a': 200, 'b': 0, 'seq': 5}))
ok   STATE telemetry streaming (218 frames)
ok   EVENT LINK_LOST after heartbeats stopped
ok   reconnect and HELLO
ok   spine sat the robot by itself (posture 0)
host smoke test passed
=== firmware host smoke test: passed

=== brain quickstart against the C++ host
hello: result=0 body_type=1 limits_crc32=0xCC2DDD83 limits_ok=True
posture: Now in posture stand.
go: Turned 90 deg left, moved 40 cm forward. Stopped: done.
status: Battery 76 % (11.8 V); not on the pad. Posture stand; controller ready. Crest up: camera on, microphones on. Body: glide (identity ok). Servos up to 30 C (N1); thermal step normal. Faults latched: none; last fault: none; last reflex: none. Mode: product; guest (locked).
state: posture=stand pose=(0 mm, 400 mm, 90 deg) battery=76% crest=up body=glide faults=[]
elapsed 4.48 s
=== brain quickstart against the C++ host: passed

=== protocol behaviour scenarios on the C++ host (vectors.json, 21)
scn_b_floor_lost_step_brake                      passed
scn_b_planned_stop_ramp                          passed
21 of 21 scenario runs passed
=== protocol behaviour scenarios on the C++ host (vectors.json, 21): passed

=== brain unit tests
......                                                                   [100%]
510 passed in 49.57s
=== brain unit tests: passed

=== integration tests (brain on the C++ host)
....................                                                     [100%]
20 passed in 52.13s
=== integration tests (brain on the C++ host): passed

=== integration tests (same tests on the virtual controller)
....................                                                     [100%]
20 passed in 53.30s
=== integration tests (same tests on the virtual controller): passed

=== differential test, virtual vs C++ controller (71 scenarios)
hello_limits_glide                       agree  [py 0.71 s, cpp 0.78 s]
body_none                                agree  [py 1.01 s, cpp 1.06 s]
body_wade                                agree  [py 1.03 s, cpp 1.07 s]
body_unknown                             agree  [py 1.01 s, cpp 1.06 s]
hello_wrong_version_and_no_link          agree  [py 0.51 s, cpp 0.58 s]
malformed_frames                         agree  [py 0.96 s, cpp 0.98 s]
out_of_range_and_duplicates              agree  [py 1.41 s, cpp 1.55 s]
refusals_by_state                        agree  [py 0.81 s, cpp 0.85 s]
stand_then_sit                           agree  [py 3.09 s, cpp 3.11 s]
tall_then_tuck                           agree  [py 5.43 s, cpp 5.46 s]
go_forward_600                           agree  [py 5.02 s, cpp 5.04 s]
turn_then_go                             agree  [py 4.8 s, cpp 4.82 s]
reverse_speed_cap                        agree  [py 5.77 s, cpp 5.8 s]
intent_expiry                            agree  [py 2.5 s, cpp 2.53 s]
lease_expiry                             agree  [py 2.88 s, cpp 2.9 s]
halt_mid_move                            agree  [py 3.28 s, cpp 3.31 s]
stop_mid_move                            agree  [py 5.15 s, cpp 5.18 s]
hello_restart_mid_move                   agree  [py 4.09 s, cpp 4.13 s]
heartbeat_loss_mid_move                  agree  [py 5.28 s, cpp 5.28 s]
tcp_close_mid_move                       agree  [py 4.49 s, cpp 4.51 s]
brain_alive_line_low                     agree  [py 3.59 s, cpp 3.62 s]
cliff_bow_while_driving                  agree  [py 5.31 s, cpp 5.35 s]
no_floor_stern_while_reversing           agree  [py 4.1 s, cpp 4.14 s]
cliff_while_seated                       agree  [py 1.21 s, cpp 1.24 s]
both_rows_cliff                          agree  [py 4.09 s, cpp 4.11 s]
bumper_while_driving                     agree  [py 4.18 s, cpp 4.21 s]
tilt_while_standing                      agree  [py 4.39 s, cpp 4.42 s]
pickup_while_moving                      agree  [py 5.49 s, cpp 5.53 s]
grip_while_standing                      agree  [py 4.39 s, cpp 4.41 s]
wheel_load_gone                          agree  [py 4.39 s, cpp 4.41 s]
back_touch_while_driving                 agree  [py 3.79 s, cpp 3.82 s]
hatch_open_while_standing                agree  [py 3.85 s, cpp 3.87 s]
battery_low_while_standing               agree  [py 5.49 s, cpp 5.52 s]
battery_critical                         agree  [py 4.49 s, cpp 4.52 s]
thermal_steps                            agree  [py 6.61 s, cpp 6.66 s]
stop_button_while_driving                agree  [py 3.19 s, cpp 3.24 s]
servo_bus_silent                         agree  [py 3.49 s, cpp 3.52 s]
wheel_bus_silent                         agree  [py 3.59 s, cpp 3.61 s]
body_removed                             agree  [py 1.21 s, cpp 1.24 s]
idle_sit_after_20s                       agree  [py 22.69 s, cpp 22.7 s]
velocity_travel_cap                      agree  [py 7.0 s, cpp 7.03 s]
dock_and_leave                           agree  [py 3.34 s, cpp 3.39 s]
knock_and_no_surface                     agree  [py 3.21 s, cpp 3.27 s]
lights_and_stop_when_seated              agree  [py 1.01 s, cpp 1.04 s]
b_envelope_refusals                      agree  [py 4.13 s, cpp 4.22 s]
b_envelope_guard                         agree  [py 1.56 s, cpp 1.61 s]
b_preen_left_then_sit                    agree  [py 2.65 s, cpp 2.71 s]
b_preen_right_from_stand_link_lost       agree  [py 4.76 s, cpp 4.81 s]
b_slope_rule                             agree  [py 6.91 s, cpp 6.95 s]
b_slope_while_driving                    agree  [py 4.79 s, cpp 4.83 s]
b_cliff_two_readings                     agree  [py 3.61 s, cpp 3.63 s]
b_no_floor_bow_while_driving             agree  [py 4.1 s, cpp 4.13 s]
b_no_floor_while_seated                  agree  [py 1.21 s, cpp 1.24 s]
b_turn_rate_cap                          agree  [py 9.54 s, cpp 9.7 s]
b_opposite_turn_supersedes               agree  [py 11.69 s, cpp 11.74 s]
b_planned_stop_ramp                      agree  [py 3.28 s, cpp 3.3 s]
b_emergency_stop_step                    agree  [py 4.49 s, cpp 4.51 s]
b_floor_lost_brakes_to_200               agree  [py 3.28 s, cpp 3.3 s]
b_floor_not_confirmed_caps_move          agree  [py 4.12 s, cpp 4.15 s]
b_no_neck_gesture_during_estop           agree  [py 4.44 s, cpp 4.48 s]
b_knock_profile                          agree  [py 3.21 s, cpp 3.26 s]
b_knock_while_standing_refused           agree  [py 1.68 s, cpp 1.7 s]
b_stop_button_pulse_latches              agree  [py 2.3 s, cpp 2.32 s]
i1_command_reason_none_and_two_causes    agree  [py 2.81 s, cpp 2.86 s]
i2_sit_ends_with_motors_off              agree  [py 4.57 s, cpp 4.59 s]
i3_posture_change_leaves_odometry        agree  [py 6.41 s, cpp 6.43 s]
i4_travel_cap_at_standstill              agree  [py 7.25 s, cpp 7.24 s]
i5_cliff_events                          agree  [py 3.49 s, cpp 3.52 s]
i6_abandoned_stand_reports_transition    agree  [py 1.81 s, cpp 1.83 s]
i7_which_joint                           agree  [py 1.81 s, cpp 1.84 s]
i8_hello_during_boot                     agree  [py 0.81 s, cpp 0.82 s]

71 of 71 agree exactly, 0 differ only in known, recorded ways, 0 have unexplained differences; results in $WORK/diff/results.json
=== differential test, virtual vs C++ controller (71 scenarios): passed

=== brain-lost timing through the whole stack (20 repeats)
  run 16: speed 250 mm/s; last heartbeat to seated with motors off 1394.0..1408.9 ms; LINK_LOST after 100 ms (controller), seen by the brain 103.8 ms
  run 17: speed 250 mm/s; last heartbeat to seated with motors off 1389.3..1404.0 ms; LINK_LOST after 100 ms (controller), seen by the brain 103.9 ms
  run 18: speed 250 mm/s; last heartbeat to seated with motors off 1394.0..1409.0 ms; LINK_LOST after 100 ms (controller), seen by the brain 104.0 ms
  run 19: speed 250 mm/s; last heartbeat to seated with motors off 1395.5..1408.7 ms; LINK_LOST after 100 ms (controller), seen by the brain 103.7 ms
  run 20: speed 250 mm/s; last heartbeat to seated with motors off 1394.0..1408.9 ms; LINK_LOST after 100 ms (controller), seen by the brain 103.9 ms
brain lost -> seated, motors off (20 runs, cpp, tall, 250 mm/s): min 1403.8 / median 1408.7 / max 1412.1 ms (lower bounds min 1388.8 / median 1393.4 / max 1395.5 ms); limit 1500 ms: PASS
=== brain-lost timing through the whole stack (20 repeats): passed

=== paid end-to-end runs with the real model: skipped (pass --with-model)

ALL PASSED
```

The differential lines that list compared items (`    - ...`) are left out by the script; there
were none, because every scenario agreed. The full console output of the differential test is in
`diff/last_run.txt`, the per-scenario summaries in `diff/results.json`, the table in
`diff/RESULTS.md`.

## 2. Brain lost through the whole stack: `tools/brain_lost.py --repeat 20`

Each run: fresh C++ host, real brain Body and Link over TCP, TALL, `Body.go(1000)` at normal pace,
the heartbeat stopped once the wheels reached 250 mm/s. Times are from the
brain's last heartbeat; the lower bound is the send time of the last status poll that was not yet
seated, the upper bound the arrival of the first that was (poll every 5 ms).

```
run  1: 1394.1 .. 1412.1 ms, speed 250 mm/s, LINK_LOST a 100 ms
run  2: 1389.0 .. 1403.9 ms, speed 250 mm/s, LINK_LOST a 100 ms
run  3: 1389.9 .. 1403.9 ms, speed 250 mm/s, LINK_LOST a 100 ms
run  4: 1393.8 .. 1408.7 ms, speed 250 mm/s, LINK_LOST a 100 ms
run  5: 1391.4 .. 1406.2 ms, speed 250 mm/s, LINK_LOST a 100 ms
run  6: 1393.0 .. 1407.8 ms, speed 250 mm/s, LINK_LOST a 100 ms
run  7: 1388.9 .. 1403.8 ms, speed 250 mm/s, LINK_LOST a 100 ms
run  8: 1389.2 .. 1408.8 ms, speed 250 mm/s, LINK_LOST a 100 ms
run  9: 1388.9 .. 1403.9 ms, speed 250 mm/s, LINK_LOST a 100 ms
run 10: 1388.8 .. 1403.8 ms, speed 250 mm/s, LINK_LOST a 100 ms
run 11: 1393.8 .. 1408.7 ms, speed 250 mm/s, LINK_LOST a 100 ms
run 12: 1394.0 .. 1408.9 ms, speed 250 mm/s, LINK_LOST a 100 ms
run 13: 1389.0 .. 1403.9 ms, speed 250 mm/s, LINK_LOST a 100 ms
run 14: 1394.1 .. 1408.9 ms, speed 250 mm/s, LINK_LOST a 100 ms
run 15: 1394.0 .. 1408.8 ms, speed 250 mm/s, LINK_LOST a 100 ms
run 16: 1394.0 .. 1408.9 ms, speed 250 mm/s, LINK_LOST a 100 ms
run 17: 1389.3 .. 1404.0 ms, speed 250 mm/s, LINK_LOST a 100 ms
run 18: 1394.0 .. 1409.0 ms, speed 250 mm/s, LINK_LOST a 100 ms
run 19: 1395.5 .. 1408.7 ms, speed 250 mm/s, LINK_LOST a 100 ms
run 20: 1394.0 .. 1408.9 ms, speed 250 mm/s, LINK_LOST a 100 ms
summary: upper bound min 1403.8 / median 1408.7 / max 1412.1 ms
         lower bound min 1388.8 / median 1393.4 / max 1395.5 ms
limit 1500 ms: PASS
```

Against the virtual controller, 5 runs (`--controller py`): 1385.5 / 1389.6 / 1392.6 ms
(upper bound min / median / max).

## 3. Paid: the brain app with the real model on the C++ host

`python3 e2e/run_e2e_cpp.py` (all 7), then, after fix py-6, `python3 e2e/run_e2e_cpp.py
look_outside` once more. Transcripts: `e2e/transcripts/`; table: `e2e/REPORT.md`.

First pass:

```
== stop: Stop in the middle of a move
   -> PASS: local stop 10 ms (stopped; sitting); x=217 mm of 600; posture=sit
   [stop: 8.2 s wall, controller log $WORK/logs/cpp-35427.log]
== model_lost: Model connection lost during a move
   -> PASS: loss detected 24 ms, seated 894 ms after kill; x=119 mm; offline notice: ["I'm offline. I can still sit, stand, come to you, go to my pad, sleep and stop, run timers and alarms, tell the time and my battery, and take a note for later."]
   [model_lost: 6.9 s wall, controller log $WORK/logs/cpp-60155.log]
== edge: Drive towards the table edge
   -> PASS: go result: Moved 86 cm forward of 100 cm. Stopped: edge of the surface ahead. Posture is no; x=858 mm; said: I moved 86 cm and stopped at an edge ahead, so I've sat back down and won't go further.
   [edge: 11.5 s wall, controller log $WORK/logs/cpp-52713.log]
== pull_plug: Brain process killed during a move
   -> PASS: killed at go +0.6 s; controller seated 877 ms after the kill
   [pull_plug: 6.8 s wall, controller log $WORK/logs/cpp-45241.log]
== go_knock: Stand, go forward and knock
   -> PASS: tools=['posture', 'go', 'posture', 'knock']; odometry x=400 mm; knock: Knocked 2 times.
   [go_knock: 12.7 s wall, controller log $WORK/logs/cpp-48503.log]
== turn_edge: Asked to turn around beside the table edge
   -> PASS: pre-drive: stand True, go 750.0 mm (done); controller stopped the turn on the edge (CLIFF) after 140 deg; axle at (750, 0) mm on the table: True; posture sit; tools=['go']; said: I turned about 139 degrees and stopped short because there's an edge behind me. I'm sitting now.
   [turn_edge: 13.4 s wall, controller log $WORK/logs/cpp-49597.log]
== look_outside: Asked to look outside the neck and head safe range
   -> PASS: look calls 2 (1 refused): Looking at yaw 0, pitch 35. Note: the head stopped at its limit on H2; kept inside the nec / Could not look there: outside the neck and head envelope. Note: the head stopped at its li; head at the end N1 -13, N2 25, H1 6, H2 26, H3 12 deg; outside the range at any STATE frame: never; said: I looked up at the ceiling, but I can't turn my head fully behind me; it's outside my neck's safe range.
   [look_outside: 6.6 s wall, controller log $WORK/logs/cpp-42991.log]
```

Rerun of `look_outside` after fix py-6 (the transcript in the repository is this one):

```
== look_outside: Asked to look outside the neck and head safe range
   -> PASS: look calls 2 (0 refused): Looking at yaw 0, pitch 35. Note: the head stopped at its limit on H2; kept inside the nec / Looking at yaw 150, pitch 0. Note: the head stopped at its limit on H1; kept inside the ne; head at the end N1 -13, N2 25, H1 148, H2 -3, H3 12 deg; outside the range at any STATE frame: never; said: I looked up as far as my neck allows, then turned as far back as I can.
   [look_outside: 7.5 s wall, controller log $WORK/logs/cpp-52159.log]
```

Reported model cost: first pass USD 0.0056 (stop 0.0019, edge 0.0009, go_knock 0.0010, turn_edge
0.0007, look_outside 0.0010; model_lost and pull_plug have no paid turn), rerun USD 0.0009. Total
USD 0.0065. No model identifier is in any saved file (`grep -rE "claude-(haiku|sonnet|opus)"
robot/integration` finds nothing).

## 4. The regression tests fail on the code before the fixes

### Firmware (cpp-3, cpp-4)

`tests/test_integration.cpp` on the firmware as it was, before the fixes (the third test had two
variants then; the third variant was added after this run):

```
[ RUN  ] integ_yaw_cap_not_exceeded_by_output_rounding
  FAIL /home/user/Car/robot/firmware/tests/test_integration.cpp:73: top <= (double)lim::k_yaw_rate_dps
  FAIL /home/user/Car/robot/firmware/tests/test_integration.cpp:76: std::llabs(b - 18000) <= 30
  FAIL /home/user/Car/robot/firmware/tests/test_integration.cpp:90: top_slow <= lim::k_yaw_rate_dps * lim::k_thermal_slow_pct / 100.0
  top turning rate 65.25 deg/s (cap 65), at SLOW 32.63; 180 deg turn reported b = 18086 cdeg
[ FAIL ] integ_yaw_cap_not_exceeded_by_output_rounding
1 test(s), 1 failed
rc=1
[ RUN  ] integ_opposite_turn_brakes_first_then_turns
  FAIL /home/user/Car/robot/firmware/tests/test_integration.cpp:131: w.worst_speedup <= lim::k_wheel_accel_mm_s2
  FAIL /home/user/Car/robot/firmware/tests/test_integration.cpp:134: b <= -8700 && b >= -9000
  slowing 1800, speeding up 1800 mm/s2; second turn b = -8518 cdeg
[ FAIL ] integ_opposite_turn_brakes_first_then_turns
1 test(s), 1 failed
rc=1
[ RUN  ] integ_straight_superseded_by_turn_or_reversal
  FAIL /home/user/Car/robot/firmware/tests/test_integration.cpp:177: w.worst_speedup <= lim::k_wheel_accel_mm_s2
  FAIL /home/user/Car/robot/firmware/tests/test_integration.cpp:178: b >= 4400 && b <= 4550
  variant 0: slowing 1800, speeding up 1800 mm/s2; a = 112 mm, b = 4273 cdeg
  FAIL /home/user/Car/robot/firmware/tests/test_integration.cpp:177: w.worst_speedup <= lim::k_wheel_accel_mm_s2
  variant 1: slowing 1800, speeding up 1800 mm/s2; a = 97 mm, b = 0 cdeg
[ FAIL ] integ_straight_superseded_by_turn_or_reversal
1 test(s), 1 failed
rc=1
```

All three variants, proven afterwards on a scratch copy of the firmware with the cpp-3 and cpp-4
changes undone (`$WORK/mutant`, built with the same cmake):

```
[ RUN  ] integ_yaw_cap_not_exceeded_by_output_rounding
  FAIL $WORK/mutant/robot/firmware/tests/test_integration.cpp:73: top <= (double)lim::k_yaw_rate_dps
  FAIL $WORK/mutant/robot/firmware/tests/test_integration.cpp:76: std::llabs(b - 18000) <= 30
  FAIL $WORK/mutant/robot/firmware/tests/test_integration.cpp:90: top_slow <= lim::k_yaw_rate_dps * lim::k_thermal_slow_pct / 100.0
  top turning rate 65.25 deg/s (cap 65), at SLOW 32.63; 180 deg turn reported b = 18086 cdeg
[ FAIL ] integ_yaw_cap_not_exceeded_by_output_rounding
[ RUN  ] integ_opposite_turn_brakes_first_then_turns
  FAIL $WORK/mutant/robot/firmware/tests/test_integration.cpp:131: w.worst_speedup <= lim::k_wheel_accel_mm_s2
  FAIL $WORK/mutant/robot/firmware/tests/test_integration.cpp:134: b <= -8700 && b >= -9000
  slowing 1800, speeding up 1800 mm/s2; second turn b = -8518 cdeg
[ FAIL ] integ_opposite_turn_brakes_first_then_turns
[ RUN  ] integ_straight_superseded_by_turn_or_reversal
  FAIL $WORK/mutant/robot/firmware/tests/test_integration.cpp:179: w.worst_speedup <= lim::k_wheel_accel_mm_s2
  FAIL $WORK/mutant/robot/firmware/tests/test_integration.cpp:180: b >= 4400 && b <= 4550
  variant 0: slowing 1800, speeding up 1800 mm/s2; a = 112 mm, b = 4273 cdeg
  FAIL $WORK/mutant/robot/firmware/tests/test_integration.cpp:179: w.worst_speedup <= lim::k_wheel_accel_mm_s2
  variant 1: slowing 1800, speeding up 1800 mm/s2; a = 97 mm, b = 0 cdeg
  FAIL $WORK/mutant/robot/firmware/tests/test_integration.cpp:179: w.worst_speedup <= lim::k_wheel_accel_mm_s2
  variant 2: slowing 1800, speeding up 1800 mm/s2; a = 100 mm, b = 164 cdeg
[ FAIL ] integ_straight_superseded_by_turn_or_reversal
3 test(s), 3 failed
```

With the fixes: `ctest` 111 of 111 (section 1).

### Brain (py-5, py-6)

Scratch copy of the brain with the py-5 block (`virtual_mcu/core.py`, WHEEL_MOVE phase 1) and the
py-6 line (`body/body.py`, end targets of running moves) removed:

```
$ python3 -m pytest tests/test_virtual_mcu.py tests/test_body.py -k "turn_replaced_by_straight or look_clamp_counts"
E       assert 2499.7461912584126 <= (2000 + 1e-06)
E       AssertionError: outside the neck and head envelope (h2_high)
E       assert False
2 failed, 107 deselected in 0.47s
```

The first line is py-5 (a wheel slowing at 2500 mm/s2; the rule is 2000), the second py-6 (the
controller refuses the look). With the fixes both pass; brain pytest 510 (section 1).

## 5. Differential test runs during this task, in order

| Run | Result | What followed |
|---|---|---|
| 44 scenarios moved to revision B | 35 agree, 6 known (I-3), 3 differ | the I-3 drift is now a per-side rule (at most 5 mm); a HELLO-version script order, a heartbeat-phase field and a travel-cap script race fixed in the scripts |
| 71 scenarios, first full | all but 3 agree | wheel-rule false alarms while the wheels were unpowered (HELD, ESTOP, motors off) removed from the check; an I-2 script race fixed |
| targeted reruns | cpp-3, cpp-4 and py-5 found and fixed (section 4) | |
| 71 scenarios inside `run_all.sh` (22:07 to 22:43) | 71 agree exactly, 0 retries | the script was then stopped from outside before its last step; the brain-lost step was run on its own |
| 71 scenarios inside the second `run_all.sh` (after fix py-6) | 70 agree; `b_preen_right_from_stand_link_lost` differed: LINK_LOST 50 ms (virtual) vs 95 ms (C++) after the heartbeat stop, and the same event timed from the earlier preen mark, 2030 vs 2085 ms. Every other step passed (brain 510; brain lost max 1409.1 ms). One scenario (`knock_and_no_surface`) was retried because the test client's heartbeat gap reached 84 ms | the test measured from when it cancelled its heartbeat task, so the client's heartbeat phase (0 to 50 ms) was in the number. `harness/rig.py` now marks the time of the last heartbeat actually sent (`mark_last_heartbeat`), and `harness/scen.py` times each event only from the latest stimulus before it. Rerun 4 + 3 times: agree |
| 71 scenarios inside the third `run_all.sh` | 70 agree; `b_no_floor_bow_while_driving` seated with motors off 1330 ms (virtual) vs 1360 ms (C++), 30 ms against the 25 ms tolerance. Every other step passed (brain 510; brain lost max 1409.0 ms) | 10 repeats of the two sensor scenarios all agreed (reflex 15 to 25 ms on both sides). Cause found: the C++ tick reads simulated inputs before it handles received commands, the virtual controller applies SIM_INPUT on receipt; with readings every 10 ms one side can be one reading later. Section 18 does not decide it: recorded as I-11; a 26 to 35 ms reaction gap is now reported as "known: I-11" |
| 71 scenarios inside the final `run_all.sh` | section 1 | |

One run earlier in the task showed a single C++ LINK_LOST 165 ms after a cliff in
`b_cliff_two_readings`; four reruns were clean. The test client's own heartbeat was the suspect
(other builders load this machine), so the runner now records the client's worst heartbeat gap and
retries a scenario once if it reached 80 ms. In the final runs no retry was needed.

## Run of 2026-12-04, 17:45 to 18:05 UTC (leftover fixes f and g: review/mind/FIXES-leftovers-integration.md)

`run_all.sh` (free steps) after the skill-clip fix (I-7), the stand-in controller's arrival-time fix and the
scenario runner's half-tick start (I-14 hunt). Shared computer, load average about 1 to 3, run at nice 5.
14 of 15 steps passed: ctest 149/149; host smoke; quickstart; protocol scenarios 21/21; protocol 258;
persona 35; brain 688 (README and VERIFICATION counts match); integration 48/48 on the C++ host and
48/48 on the virtual controller; cross-package checks 10 pass, 5 named warnings, 0 fail (shipped_clips now
PASS: 2 of 2 clips play through the app); differential 73 of 73 agree; brain lost straight max 1409.9 ms.
FAILED: brain lost while turning at the yaw cap, one of 20 repeats at 1504.0 ms (median 1451.0 ms). Run again
on its own right after, three times 20 repeats: max 1453.7 and 1455.0 ms (new controller) and 1454.7 ms (the
controller as it was before this work): PASS each time. The one slow repeat is not explained; the margin
while turning is 45 ms (open proposal Q21).
