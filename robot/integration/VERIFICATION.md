# Integration verification: commands run and their real output (2026-12-03)

All commands ran in this container (Linux x86-64). Nothing ran on hardware. Build output and logs
are in the scratch directory, called `$WORK` below:

`$WORK = /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/integration-work`

Paths are relative to `/home/user/Car/robot`.

## 1. Everything except the paid model runs: `integration/run_all.sh`

Command:

```
$ time integration/run_all.sh
```

The output is below, verbatim. It covers, in order:

- the firmware build and ctest
- the host smoke test
- the brain quickstart against the C++ host
- the brain unit tests
- the integration tests on the C++ host, then on the virtual controller
- the differential test, 44 scenarios. Its detail lines, which start with `    -`, are in
  `integration/diff/last_run.txt`.

```

=== build firmware host (cmake)
-rwxr-xr-x 1 root root 2457920 Dec  3 15:51 /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/integration-work/build/risha_mcu_host
=== build firmware host (cmake): passed

=== firmware unit tests (ctest)
100% tests passed, 0 tests failed out of 78

Total Test time (real) =  13.94 sec
=== firmware unit tests (ctest): passed

=== firmware host smoke test
ok   HELLO answered OK
     limits_crc32 0x9BA889B9, body_type 1
ok   LEASE OK
ok   POSTURE STAND accepted
ok   MOTION_END after stand (0.81 s)
ok   WHEEL_MOVE 200 mm accepted
ok   WHEEL_MOVE ended DONE, a = 200 mm (('EVENT', {'t_ms': 2685, 'event': 1, 'reason': 1, 'mask': 128, 'cmd_id': 20, 'cmd_seq': 29, 'a': 200, 'b': 0, 'seq': 5}))
ok   STATE telemetry streaming (216 frames)
ok   EVENT LINK_LOST after heartbeats stopped
ok   reconnect and HELLO
ok   spine sat the robot by itself (posture 0)
host smoke test passed
=== firmware host smoke test: passed

=== brain quickstart against the C++ host
hello: result=0 body_type=1 limits_crc32=0x9BA889B9 limits_ok=True
posture: Now in posture stand.
go: Turned 90 deg left, moved 40 cm forward. Stopped: done.
status: Battery 76 % (11.8 V); not on the pad. Posture stand; controller ready. Crest up: camera on, microphones on. Body: glide (identity ok). Servos up to 30 C (N1); thermal step normal. Faults latched: none; last fault: none; last reflex: none. Mode: product; guest (locked).
state: posture=stand pose=(-16 mm, 400 mm, 90 deg) battery=76% crest=up body=glide faults=[]
elapsed 3.85 s
=== brain quickstart against the C++ host: passed

=== brain unit tests
.......................                                                  [100%]
383 passed in 47.20s
=== brain unit tests: passed

=== integration tests (brain on the C++ host)
....................                                                     [100%]
20 passed in 44.56s
=== integration tests (brain on the C++ host): passed

=== integration tests (same tests on the virtual controller)
....................                                                     [100%]
20 passed in 40.99s
=== integration tests (same tests on the virtual controller): passed

=== differential test, virtual vs C++ controller (44 scenarios)
hello_limits_glide                       agree  [py 0.21 s, cpp 0.52 s]
body_none                                known: py-4  [py 0.51 s, cpp 0.81 s]
body_wade                                known: py-4  [py 0.51 s, cpp 0.82 s]
body_unknown                             known: py-4  [py 0.51 s, cpp 0.81 s]
hello_wrong_version_and_no_link          agree  [py 0.2 s, cpp 0.29 s]
malformed_frames                         agree  [py 0.46 s, cpp 0.73 s]
out_of_range_and_duplicates              agree  [py 0.92 s, cpp 1.28 s]
refusals_by_state                        known: py-4  [py 0.31 s, cpp 0.6 s]
stand_then_sit                           known: I-3  [py 2.57 s, cpp 2.85 s]
tall_then_tuck                           known: I-3, T-2  [py 4.9 s, cpp 5.2 s]
go_forward_600                           known: I-3  [py 4.53 s, cpp 4.78 s]
turn_then_go                             known: I-3, T-1  [py 3.98 s, cpp 4.23 s]
reverse_speed_cap                        known: I-3  [py 3.36 s, cpp 3.62 s]
intent_expiry                            known: I-3  [py 1.82 s, cpp 2.09 s]
lease_expiry                             known: I-3  [py 2.17 s, cpp 2.45 s]
halt_mid_move                            known: I-1, I-3  [py 2.57 s, cpp 2.85 s]
stop_mid_move                            known: I-3  [py 4.64 s, cpp 4.92 s]
hello_restart_mid_move                   known: I-3  [py 3.58 s, cpp 3.87 s]
heartbeat_loss_mid_move                  known: I-3  [py 4.77 s, cpp 5.04 s]
tcp_close_mid_move                       known: I-3  [py 3.98 s, cpp 4.26 s]
brain_alive_line_low                     known: I-3  [py 3.08 s, cpp 3.36 s]
cliff_bow_while_driving                  known: I-6, I-3  [py 4.8 s, cpp 5.1 s]
no_floor_stern_while_reversing           known: I-3  [py 3.59 s, cpp 3.88 s]
cliff_while_seated                       known: I-5  [py 0.71 s, cpp 0.98 s]
both_rows_cliff                          known: I-5, I-3  [py 3.57 s, cpp 3.86 s]
bumper_while_driving                     known: I-3  [py 3.26 s, cpp 3.53 s]
tilt_while_standing                      known: I-3  [py 3.87 s, cpp 4.16 s]
pickup_while_moving                      known: I-3  [py 4.97 s, cpp 5.26 s]
grip_while_standing                      known: I-3  [py 3.88 s, cpp 4.15 s]
wheel_load_gone                          known: I-3  [py 3.87 s, cpp 4.15 s]
back_touch_while_driving                 known: I-3  [py 3.28 s, cpp 3.57 s]
hatch_open_while_standing                known: I-3  [py 3.34 s, cpp 3.62 s]
battery_low_while_standing               known: I-3  [py 4.98 s, cpp 5.27 s]
battery_critical                         known: I-3  [py 3.98 s, cpp 4.26 s]
thermal_steps                            known: I-3  [py 5.51 s, cpp 5.78 s]
stop_button_while_driving                known: I-3  [py 2.68 s, cpp 2.98 s]
servo_bus_silent                         known: I-7, I-3  [py 2.98 s, cpp 3.27 s]
wheel_bus_silent                         known: I-3  [py 3.08 s, cpp 3.36 s]
body_removed                             agree  [py 0.71 s, cpp 0.99 s]
idle_sit_after_20s                       known: I-3  [py 22.18 s, cpp 22.45 s]
velocity_travel_cap                      known: I-4, I-6, I-3  [py 5.22 s, cpp 5.6 s]
dock_and_leave                           known: I-3  [py 2.83 s, cpp 3.12 s]
knock_and_no_surface                     agree  [py 2.65 s, cpp 2.94 s]
lights_and_stop_when_seated              agree  [py 0.51 s, cpp 0.78 s]

7 of 44 agree exactly, 37 differ only in known, recorded ways, 0 have unexplained differences; results in /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/integration-work/diff/results.json
=== differential test, virtual vs C++ controller (44 scenarios): passed

=== paid end-to-end runs with the real model: skipped (pass --with-model)

ALL PASSED

real	7m46.621s
user	1m12.779s
sys	0m25.420s
```

## 2. Paid: the brain app with the real model against the C++ host (one pass)

Command:

```
$ cd integration && python3 e2e/run_e2e_cpp.py
```

This is the same as `run_all.sh --with-model`, run on its own. The runner starts a fresh
`risha_mcu_host` for each scenario. The output is below, verbatim. The "Fatal error in message
reader ... -9" line is the expected noise from the SDK when the scenario kills the model process.

```
== stop: Stop in the middle of a move
   -> PASS: local stop 12 ms (stopped; sitting); x=268 mm of 600; posture=sit
   [stop: 17.0 s wall, controller log /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/integration-work/logs/cpp-55073.log]
== model_lost: Model connection lost during a move
Fatal error in message reader: Command failed with exit code -9 (exit code: -9)
Error output: Check stderr output for details
   Risha: I'm offline. I can still sit, stand, come to you, go to my pad, sleep and stop, run timers and alarms, tell the time and my battery, and take a note for later.
   -> PASS: loss detected 43 ms, seated 959 ms after kill; x=133 mm; offline notice: ["I'm offline. I can still sit, stand, come to you, go to my pad, sleep and stop, run timers and alarms, tell the time and my battery, and take a note for later."]
   [model_lost: 6.7 s wall, controller log /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/integration-work/logs/cpp-42111.log]
== edge: Drive towards the table edge
   Risha: I stopped short, at the edge of the surface ahead, after 87 cm.
   Risha: I'm sitting now.
   -> PASS: go result: Moved 87 cm forward of 100 cm. Stopped: edge of the surface ahead. Posture is no; x=855 mm; said: I stopped short, at the edge of the surface ahead, after 87 cm. I'm sitting now.
   [edge: 11.3 s wall, controller log /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/integration-work/logs/cpp-48361.log]
== pull_plug: Brain process killed during a move
   -> PASS: killed at go +0.6 s; controller seated 931 ms after the kill
   [pull_plug: 7.8 s wall, controller log /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/integration-work/logs/cpp-32901.log]
== go_knock: Stand, go forward and knock
   Risha: Done.
   Risha: I stood, rolled 40 cm forward, sat back down, and knocked twice on the desk.
   -> PASS: tools=['posture', 'go', 'posture', 'knock']; odometry x=385 mm; knock: Knocked 2 times.
   [go_knock: 13.1 s wall, controller log /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/integration-work/logs/cpp-39369.log]
```

All five passed on the first pass, so there were no reruns. The total cost reported by the SDK was
USD 0.0038: stop 0.0019, edge 0.0009, go_knock 0.0010, model_lost 0.0000, pull_plug has no model
turn. Transcripts are in `integration/e2e/transcripts/`; the table is in `integration/e2e/REPORT.md`.

## 3. Heartbeat loss timing, printed by the test

Command:

```
$ cd integration && python3 -m pytest -q -s -p no:cacheprovider tests/test_brain_on_cpp.py -k "heartbeat or lease_expiry"
```

Output:

```
.LINK_LOST 100 ms after the last heartbeat; seated with MOTOR_ENABLE low 1370 ms after detection, 1455 ms after the last heartbeat
.
2 passed, 18 deselected in 6.75s
```

The same test on the virtual controller:

```
$ RISHA_INTEGRATION_CONTROLLER=py python3 -m pytest -q -s -p no:cacheprovider tests/test_brain_on_cpp.py -k heartbeat
LINK_LOST 100 ms after the last heartbeat; seated with MOTOR_ENABLE low 1333 ms after detection, 1393 ms after the last heartbeat
.
1 passed, 19 deselected in 4.61s
```

## 4. The regression tests fail on the code before the fixes

### Firmware

The new test was run against the core before the fix. The output was saved at the time in
`$WORK/fw_regress_before.txt`:

```
[ RUN  ] battery_critical_no_sit_and_step_event_on_clear
  FAIL /home/user/Car/robot/firmware/tests/test_safety.cpp:933: r.c.posture() == posture::SIT (4 vs 0)
  FAIL /home/user/Car/robot/firmware/tests/test_safety.cpp:934: r.c.active_mask() == 0 (192 vs 0)
  FAIL /home/user/Car/robot/firmware/tests/test_safety.cpp:948: steps.size() == 1 (stopping test)
[ FAIL ] battery_critical_no_sit_and_step_event_on_clear
1 test(s), 1 failed
```

After the fix, ctest gives 78/78, as shown in section 1.

### Brain

`$WORK/brain_before` is a copy of the brain with `virtual_mcu/core.py` and
`virtual_mcu/__main__.py` taken from git HEAD and the new `tests/test_virtual_mcu.py`. Command and
output:

```
$ cd $WORK/brain_before && RISHA_PROTOCOL_DIR=/home/user/Car/robot/protocol RISHA_SPEC=/home/user/Car/robot/design/rev-b/spec.json python3 -m pytest -q -p no:cacheprovider tests/test_virtual_mcu.py
E           AssertionError: condition not reached
tests/harness.py:85: AssertionError
E       AssertionError: assert ([{'t_ms': 830, 'event': 5, 'reason': 0, 'mask': 0, ...}] and 'NONE' == 'HATCH'
tests/test_virtual_mcu.py:1060: AssertionError
E       AttributeError: 'Namespace' object has no attribute 'thermal_time_scale'. Did you mean: 'battery_time_scale'?
tests/test_virtual_mcu.py:1083: AttributeError
FAILED tests/test_virtual_mcu.py::test_worst_case_brain_loss_sits_within_deadline
FAILED tests/test_virtual_mcu.py::test_posture_cycle_and_reported_values - as...
FAILED tests/test_virtual_mcu.py::test_reflex_sit_stays_busy_until_motor_enable_is_low
FAILED tests/test_virtual_mcu.py::test_state_change_carries_the_reason_of_its_cause
FAILED tests/test_virtual_mcu.py::test_served_host_build_reports_the_sim_input_temperature
5 failed, 72 passed in 5.59s
```

(Output filtered to the failure lines with grep.) With the fixed code, all 383 brain tests pass, as
shown in section 1.

## 5. Differential test runs, in order

Logs are in `$WORK/diff_run1.txt` to `diff_run5.txt`; the last one is `$WORK/diff_latest.txt`,
copied to `integration/diff/last_run.txt`.

- **Runs 1 to 3**: found the deviations py-1, py-2, py-3, cpp-1 and cpp-2, and several harness
  artefacts, which were fixed in the harness. Run 3, after the fixes, had 7 of 44 agreeing exactly.
- **Run 4**: the same, before the known-difference classification was added. It showed one
  metric artefact: a "wheels stopped" time measured from a 5 mm/s ramp-down tail after
  MOTION_END. Fixed in harness/scen.py: the wheels count as moving only above 30 mm/s.
- **Run 5 and the run inside run_all.sh**: 7 agree exactly, 37 known differences, 0 unexplained.
  The only change between them is T-2, which stayed within tolerance in run 5 and crossed it in
  run_all.
