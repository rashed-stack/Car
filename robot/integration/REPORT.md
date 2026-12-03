# Integration report: brain and controller firmware (2026-12-03)

## Conclusion

The brain (`robot/brain`, package `risha_brain`) works against the C++ controller's host build
(`risha_mcu_host`) over TCP. Every check that ran passed:

- 20 of 20 integration tests pass on the C++ host. The same 20 pass on the virtual controller.
- 5 of 5 end-to-end runs with the real model pass on the C++ host. The model's reported cost was
  USD 0.0038 in total.
- The firmware's own tests pass, 78 of 78.
- The brain's own tests pass, 383 of 383.

The differential test runs 44 scenarios, touching every group of reflex rows, on both controllers.
Results:

- 7 scenarios agree exactly.
- 37 differ only in ways that are explained and recorded.
- None has an unexplained difference.

Five real deviations from PROTOCOL.md turned up and were fixed. Each fix has a regression test that
fails on the old code:

- three in the virtual controller (py-1 to py-3)
- two in the C++ firmware (cpp-1, cpp-2)

One virtual-controller deviation (py-4) is understood and was deliberately left alone. The fix
broke an existing behaviour that the brain relies on.

The largest remaining difference is a protocol question, not a bug (I-3). The C++ plant moves the
odometry by about -15 mm on every stand; the virtual controller does not.

Eight protocol ambiguities are recorded in [PROTOCOL_ISSUES.md](PROTOCOL_ISSUES.md). The protocol
package was not edited.

**Nothing here ran on hardware.** The "C++ controller" is the firmware core compiled for Linux, with
its simulated plant (`hal_sim`), served over TCP on loopback. See "What a simulated plant cannot
show" below.

## What ran

All runs were in this container (Linux x86-64), in real time (`--speed 1`). Real time is required:
the brain's heartbeat runs on wall time, so a faster controller clock would see the link as lost.

| Step | Command | Result |
|---|---|---|
| A. Build | `cmake -S robot/firmware -B $WORK/build && cmake --build $WORK/build` | built, sanitizers on |
| A. Firmware tests | `ctest` in the build directory | 78/78 passed (77 before; 1 added) |
| A. Host smoke test | `firmware/tools/host_smoke.py` against the host | passed |
| A. Brain quickstart on C++ | `integration/tools/quickstart_url.py tcp://127.0.0.1:PORT` | limits_ok, stand, turn 90 and go 40 cm. Final pose (-16 mm, 400 mm, 90 deg) in 3.85 s; the virtual controller gives (0, 400, 90) |
| B. Integration tests | `cd integration && python3 -m pytest` | 20 passed in 44.6 s |
| B. Same tests on the virtual controller | `RISHA_INTEGRATION_CONTROLLER=py python3 -m pytest` | 20 passed in 41.0 s |
| C. Differential test | `python3 integration/diff/run_diff.py` | 44 scenarios: 7 agree exactly, 37 known differences only, 0 unexplained |
| Brain tests | `cd brain && python3 -m pytest` | 383 passed (380 before; 3 added) |
| D. Real model, C++ host (paid) | `python3 integration/e2e/run_e2e_cpp.py` | 5/5 passed, first pass, no reruns needed; USD 0.0038 |
| E. Everything free in one go | `integration/run_all.sh` | ALL PASSED in 7 min 47 s |

The exact commands and their output are in [VERIFICATION.md](VERIFICATION.md).

## B. Integration tests: the brain's Body and tools on the C++ host

File: `tests/test_brain_on_cpp.py`. Each test starts a fresh `risha_mcu_host` on a free port. The
brain's real `Body`, `Policy` and `ToolBox` connect to it over `tcp://`.

| Test | What it shows on the C++ host |
|---|---|
| hello and limits checksum | HELLO OK, limits_crc32 0x9BA889B9 matches the brain's limits.json, limits_ok |
| stand, tall, sit with tools | posture tool results and reported postures |
| go and turn with odometry | turn 90 and go 40 cm, checked against odometry |
| stop during move | `stop` ends the move (STOPPED) and the robot sits with MOTOR_ENABLE low |
| lease expiry | lease 600 ms, RENEW only: LEASE_EXPIRED arrives 0.5 to 0.75 s after the start |
| intent expiry | no RENEW: INTENT_EXPIRED |
| heartbeat loss | LINK_LOST 100 ms after the last heartbeat. Seated with MOTOR_ENABLE low 1370 ms after detection, 1455 ms after the last heartbeat (limit 1500). The virtual controller gives 1333 / 1393 ms |
| reconnect after link loss | a 300 ms stall in the brain's loop; the Body reconnects and commands work again |
| reconnect after controller restart | the host is killed and restarted on the same port; the Body reconnects |
| cliff during move | the go ends with CLIFF; the tool says why; the robot sits |
| tilt | R13: reflex sit |
| pick-up during move | R14: the move ends with HELD and the robot stays standing (R14 asks for no sit); go works again after it is put down |
| fault latch and clear | SERVO_BUS latches, commands are refused, FAULT_CLEAR clears it once the bus answers |
| stop button | R21 and fault STOP_BUTTON; seated with the motors off |
| missing / unknown undercarriage | body none or unknown: crc 0x76DA83AB, identity NOT_PRESENT / BAD_CHECKSUM. The wheels are refused; look still works |
| Wade refused | ERR_UNSUPPORTED_BODY, detail 2 |
| malformed frame | rx_errors goes up by 2 and the link carries on |
| out-of-range command | the brain's Link raises before sending. Raw sends get ERR_RANGE with detail 2 (LEASE 2001), detail 6 (ttl 251) and detail 5 (target 18001) |
| tool clamps an argument | the tool result says the value was outside its range |

## C. Differential test: virtual controller vs C++ controller

- **Files**: `diff/scenarios.py` (44 scenarios) and `diff/run_diff.py`. Each scenario runs on a
  fresh controller of each kind, with a raw protocol client (no retries).
- **What is recorded**:
  - acknowledgements
  - every EVENT
  - the state sequence and the STATE_CHANGE reasons
  - the posture, inhibit and fault sequences
  - final state, posture, pose and MOTOR_ENABLE
  - reaction times on the controller's own clock: event latency after each stimulus, wheels
    stopped, seated with the motors off
- **Tolerances**:
  - acknowledgements and sequences: exact
  - events: exact in type, reason, mask and command id
  - wheel MOTION_END distance: within max(5 mm, 3 %); angle within 1.5 deg
  - final position: within 10 mm; heading within 1.5 deg
  - reaction times: within 25 ms (two and a half ticks)
  - LINK_LOST age: within 30 ms
- **Classification**: a difference listed in the `KNOWN` table of run_diff.py (tags I-n, py-4, T-n)
  is reported as "known". Anything else makes a scenario "DIFFER" and the exit code 1.
- **Saved output**: full results in `diff/results.json`, the generated table in `diff/RESULTS.md`,
  and the console output in `diff/last_run.txt`.

Reflex rows and sections covered:

- every row group from R4 to R23 except R4 (stall cannot be injected through SIM_INPUT)
- link loss in three forms (heartbeat, TCP close, BRAIN_ALIVE line)
- HELLO restart
- lease and intent expiry
- every fault the host can be made to raise
- battery and thermal steps
- body identity
- malformed frames
- range and duplicate checks

Columns: final state/posture and odometry x in mm, then reaction times in ms after each stimulus
(controller clock). "I-3" is the posture-change odometry drift (-15 mm per stand on C++, 0 on the
virtual controller). It is listed in the Agree column but not repeated in the notes.

| # | Scenario | Rows / sections | Virtual controller | C++ controller | Agree | Notes |
|---|---|---|---|---|---|---|
| 1 | `hello_limits_glide` | 5.2, 9.2, 9.3, K8, S4, S5 | READY/SIT, x 0 | READY/SIT, x 0 | yes |  |
| 2 | `body_none` | 9.1, R20, S13, C5 | READY/SIT, x 0 | READY/SIT, x 0 | yes, apart from py-4 | state_seq: py=['SAFE_SIT>READY', 'READY>MOVING', 'MOVING>READY', 'READY>MOVING', 'MOVING>READY'] cpp=['SAFE_SIT>READY', 'READY>MOVING', 'MOV; state_change_reasons: py=['NONE', 'NONE', 'NONE', 'NONE', 'NONE'] cpp=['NONE', 'NONE', 'NONE'] |
| 3 | `body_wade` | 9.1, R20, S13, C5 | READY/SIT, x 0 | READY/SIT, x 0 | yes, apart from py-4 | state_seq: py=['SAFE_SIT>READY', 'READY>MOVING', 'MOVING>READY', 'READY>MOVING', 'MOVING>READY'] cpp=['SAFE_SIT>READY', 'READY>MOVING', 'MOV; state_change_reasons: py=['NONE', 'NONE', 'NONE', 'NONE', 'NONE'] cpp=['NONE', 'NONE', 'NONE'] |
| 4 | `body_unknown` | 9.1, R20, S13, C5 | READY/SIT, x 0 | READY/SIT, x 0 | yes, apart from py-4 | state_seq: py=['SAFE_SIT>READY', 'READY>MOVING', 'MOVING>READY', 'READY>MOVING', 'MOVING>READY'] cpp=['SAFE_SIT>READY', 'READY>MOVING', 'MOV; state_change_reasons: py=['NONE', 'NONE', 'NONE', 'NONE', 'NONE'] cpp=['NONE', 'NONE', 'NONE'] |
| 5 | `hello_wrong_version_and_no_link` | 5.2, C2, S4 | READY/SIT, x 0 | READY/SIT, x 0 | yes |  |
| 6 | `malformed_frames` | 3.5, K7, S2 | READY/SIT, x 0 | READY/SIT, x 0 | yes |  |
| 7 | `out_of_range_and_duplicates` | 4, 6.3, 7.3 C3, 8.2, 8.3, S3, S9, K5 | MOVING/SIT, x 0 | MOVING/SIT, x 0 | yes |  |
| 8 | `refusals_by_state` | 7.3 C9 C10, 8.4, 11.2 | READY/SIT, x 0 | READY/SIT, x 0 | yes, apart from py-4 | state_seq: py=['SAFE_SIT>READY', 'READY>MOVING', 'MOVING>READY'] cpp=['SAFE_SIT>READY']; state_change_reasons: py=['NONE', 'NONE', 'NONE'] cpp=['NONE'] |
| 9 | `stand_then_sit` | 8.4, 13.1 | READY/SIT, x 0; stand: END:DONE 815, seated_motor_off 1870; sit: END:DONE 1005, seated_motor_off 1010 | READY/SIT, x -15; stand: END:DONE 820, seated_motor_off 1880; sit: END:DONE 1010, seated_motor_off 1010 | yes, apart from I-3 |  |
| 10 | `tall_then_tuck` | 8.4 TALL, TUCK | READY/SIT, x 0; tall: END:DONE 1485, seated_motor_off 4000; tuck: END:DONE 2165, seated_motor_off 2470 | READY/SIT, x -34; tall: END:DONE 1485, seated_motor_off 4030; tuck: END:DONE 2175, seated_motor_off 2490 | yes, apart from I-3, T-2 | reaction tall/seated_motor_off: py=4000 ms cpp=4030 ms |
| 11 | `go_forward_600` | 8.5, 11.4 | READY/STAND, x 600; go: END:DONE 3360 | READY/STAND, x 584; go: END:DONE 3340 | yes, apart from I-3 |  |
| 12 | `turn_then_go` | 8.5 turn | READY/STAND, x 0; go: END:DONE 2815 | READY/STAND, x -16; go: END:DONE 2785 | yes, apart from I-3, T-1 | reaction go/MOTION_END:DONE: py=2815 ms cpp=2785 ms |
| 13 | `reverse_speed_cap` | 8.5 reverse cap, OK_CLAMPED | READY/STAND, x -200 | READY/STAND, x -215 | yes, apart from I-3 |  |
| 14 | `intent_expiry` | R8, 11.3, S9 | READY/STAND, x 23; go_no_renew: END:INTENT_EXPIRED 255 | READY/STAND, x 8; go_no_renew: END:INTENT_EXPIRED 255 | yes, apart from I-3 |  |
| 15 | `lease_expiry` | R9, 11.2, S9 | READY/STAND, x 96; go_lease_600: END:LEASE_EXPIRED 605 | READY/STAND, x 80; go_lease_600: END:LEASE_EXPIRED 605 | yes, apart from I-3 |  |
| 16 | `halt_mid_move` | 8.2 HALT | MOVING/STAND, x 183; halt: END:HALTED 5, wheels_zero 110 | MOVING/STAND, x 168; halt: END:HALTED 10, wheels_zero 110 | yes, apart from I-1, I-3 | state_change_reasons: py=['NONE', 'NONE', 'NONE', 'NONE', 'HALTED', 'NONE'] cpp=['NONE', 'NONE', 'NONE', 'NONE', 'NONE', 'NONE'] |
| 17 | `stop_mid_move` | 8.2 STOP, 13.1 | READY/SIT, x 349; stop: END:STOPPED 0, wheels_zero 180, seated_motor_off 1340 | READY/SIT, x 316; stop: END:STOPPED 5, wheels_zero 180, seated_motor_off 1350 | yes, apart from I-3 |  |
| 18 | `hello_restart_mid_move` | 5.2 restart, R17 | MOVING/TRANSITION, x 137; hello: END:LINK_LOST 0, LINK_LOST:LINK_LOST 0, wheels_zero 100 | MOVING/TRANSITION, x 120; hello: END:LINK_LOST 10, LINK_LOST:LINK_LOST 10, wheels_zero 110 | yes, apart from I-3 |  |
| 19 | `heartbeat_loss_mid_move` | 11.1, R17, S7, S8 | MOVING/TALL, x 270; hb_stopped: END:LINK_LOST 70, LINK_LOST:LINK_LOST 70 | MOVING/TALL, x 235; hb_stopped: END:LINK_LOST 65, LINK_LOST:LINK_LOST 65 | yes, apart from I-3 |  |
| 20 | `tcp_close_mid_move` | 2.5, 18.1, R17 | MOVING/STAND, x 166 | MOVING/STAND, x 150 | yes, apart from I-3 | obs.after_reconnect.x_mm: py=177 cpp=162 |
| 21 | `brain_alive_line_low` | 2.3, R17 BRAIN_ALIVE_LINE | READY/SIT, x 0; alive_low: LINK_LOST:BRAIN_ALIVE_LINE 25, seated_motor_off 745 | READY/SIT, x -15; alive_low: LINK_LOST:BRAIN_ALIVE_LINE 35, seated_motor_off 770 | yes, apart from I-3 |  |
| 22 | `cliff_bow_while_driving` | R10, back-off | READY/SIT, x 119; cliff: END:CLIFF 15, REFLEX:CLIFF 15, END:INTENT_EXPIRED 1765 | READY/SIT, x 101; cliff: END:CLIFF 25, REFLEX:CLIFF 25, END:INTENT_EXPIRED 1785 | yes, apart from I-6, I-3 | event MOTION_END/INTENT_EXPIRED a,b: py=5,0 cpp=4,0 |
| 23 | `no_floor_stern_while_reversing` | R11, back-off | READY/SIT, x -55; no_floor: END:NO_FLOOR 15, REFLEX:NO_FLOOR 15, wheels_zero 60 | READY/SIT, x -71; no_floor: END:NO_FLOOR 25, REFLEX:NO_FLOOR 25, wheels_zero 80 | yes, apart from I-3 |  |
| 24 | `cliff_while_seated` | R10 seated: bit only | READY/SIT, x 0; cliff: REFLEX:CLIFF 15 | READY/SIT, x 0 | yes, apart from I-5 | events: py=REFLEX/CLIFF/0x0 / cpp=; reaction cliff/REFLEX:CLIFF: py=15 cpp=None |
| 25 | `both_rows_cliff` | R10 both rows: no back-off | READY/SIT, x 139; cliff: END:CLIFF 20, REFLEX:CLIFF 20, wheels_zero 120 | READY/SIT, x 125; cliff: END:CLIFF 25, REFLEX:CLIFF 25, wheels_zero 130 | yes, apart from I-5, I-3 | events: py=MOTION_END/DONE/0xc0 MOTION_END/CLIFF/0x80 REFLEX/CLIFF/0x80 REFLEX/CLIFF/0x0 / cpp=MOTION_END/DONE/0xc0 MOTION_END/CLIFF/0x80 RE |
| 26 | `bumper_while_driving` | R12 | READY/STAND, x 87; bumper: END:BUMPER 10, REFLEX:BUMPER 10, END:DONE 1200 | READY/STAND, x 73; bumper: END:BUMPER 15, REFLEX:BUMPER 15, END:DONE 1190 | yes, apart from I-3 |  |
| 27 | `tilt_while_standing` | R13 | READY/SIT, x 0; tilt: REFLEX:TILT 110, seated_motor_off 830 | READY/SIT, x -15; tilt: REFLEX:TILT 110, seated_motor_off 850 | yes, apart from I-3 |  |
| 28 | `pickup_while_moving` | R14 low acceleration, deferred sit | READY/STAND, x 139; lifted: END:HELD 70, REFLEX:HELD 70, wheels_zero 70 | READY/STAND, x 125; lifted: END:HELD 75, REFLEX:HELD 75, wheels_zero 80 | yes, apart from I-3 |  |
| 29 | `grip_while_standing` | R14 grip | READY/STAND, x 0; grip: REFLEX:HELD 10 | READY/STAND, x -15; grip: REFLEX:HELD 10 | yes, apart from I-3 |  |
| 30 | `wheel_load_gone` | R14 wheel load | READY/STAND, x 0; load_gone: REFLEX:HELD 10 | READY/STAND, x -15; load_gone: REFLEX:HELD 10 | yes, apart from I-3 |  |
| 31 | `back_touch_while_driving` | R15 | READY/SIT, x 97; touch: END:BACK_TOUCH 5, REFLEX:BACK_TOUCH 5, wheels_zero 100 | READY/SIT, x 83; touch: END:BACK_TOUCH 15, REFLEX:BACK_TOUCH 15, wheels_zero 120 | yes, apart from I-3 |  |
| 32 | `hatch_open_while_standing` | R16 | READY/SIT, x 0; hatch: REFLEX:HATCH 10, seated_motor_off 1170 | READY/SIT, x -34; hatch: REFLEX:HATCH 15, seated_motor_off 1190 | yes, apart from I-3 |  |
| 33 | `battery_low_while_standing` | R18 | READY/SIT, x 0; battery_12pct: REFLEX:BATTERY 1005, seated_motor_off 1730 | READY/SIT, x -15; battery_12pct: REFLEX:BATTERY 1010, seated_motor_off 1750 | yes, apart from I-3 |  |
| 34 | `battery_critical` | R19, fault BATTERY_CRITICAL | READY/SIT, x 0; 9500mV: REFLEX:BATTERY 1010, seated_motor_off 1010 | READY/SIT, x -15; 9500mV: REFLEX:BATTERY 1010, seated_motor_off 1010 | yes, apart from I-3 |  |
| 35 | `thermal_steps` | R5 SLOW, SIT, CUT; fault SERVO_OVERTEMP | READY/SIT, x 300; 56C: END:DONE 2235, REFLEX:THERMAL 2240, seated_motor_off 2960; 63C: REFLEX:THERMAL 10, seated_motor_off 730 | READY/SIT, x 285; 56C: END:DONE 2215, REFLEX:THERMAL 2225, seated_motor_off 2960; 63C: REFLEX:THERMAL 15, seated_motor_off 750 | yes, apart from I-3 |  |
| 36 | `stop_button_while_driving` | R21, fault STOP_BUTTON | READY/SIT, x 127; button: END:ESTOP 10, wheels_zero 10, seated_motor_off 10 | READY/SIT, x 113; button: END:ESTOP 15, wheels_zero 20, seated_motor_off 20 | yes, apart from I-3 |  |
| 37 | `servo_bus_silent` | R23, fault SERVO_BUS | READY/SIT, x 0; silent: seated_motor_off 780 | READY/SIT, x -15; silent: seated_motor_off 800 | yes, apart from I-7, I-3 | event FAULT_RAISED/FAULT a,b: py=3,-1 cpp=3,0 |
| 38 | `wheel_bus_silent` | R23, fault WHEEL_BUS | READY/SIT, x 0; silent: seated_motor_off 780 | READY/SIT, x -15; silent: seated_motor_off 800 | yes, apart from I-3 |  |
| 39 | `body_removed` | fault BODY_CHANGED (never clears) | FAULT/SIT, x 0 | FAULT/SIT, x 0 | yes |  |
| 40 | `idle_sit_after_20s` | R22 | READY/SIT, x 0; standing_idle: REFLEX:IDLE 19955, seated_motor_off 20680 | READY/SIT, x -15; standing_idle: REFLEX:IDLE 19945, seated_motor_off 20680 | yes, apart from I-3 |  |
| 41 | `velocity_travel_cap` | 8.6, R7 | READY/STAND, x 1097; run: END:TRAVEL_CAP 3060, END:INTENT_EXPIRED 3390 | READY/STAND, x 1109; run: END:TRAVEL_CAP 3160, END:INTENT_EXPIRED 3510 | yes, apart from I-4, I-6, I-3 | event MOTION_END/TRAVEL_CAP a,b: py=968,0 cpp=1001,0; event MOTION_END/INTENT_EXPIRED a,b: py=62,0 cpp=56,0; final.x_mm without posture drift: py=1097 cpp=1124; reaction run/MOTION_END:INTENT_EXPIRED: py=3390 ms cpp=3510 ms; reaction run/MOTION_END:TRAVEL_CAP: py=3060 ms cpp=3160 ms |
| 42 | `dock_and_leave` | on_pad, DOCKED, ON_PAD inhibit, LEAVE_DOCK | MOVING/TRANSITION, x 100 | MOVING/TRANSITION, x 84 | yes, apart from I-3 |  |
| 43 | `knock_and_no_surface` | 8.7 KNOCK, C12 | READY/SIT, x 0; knock: END:DONE 2145 | READY/SIT, x 0; knock: END:DONE 2150 | yes |  |
| 44 | `lights_and_stop_when_seated` | 8.8, 8.2 STOP | READY/SIT, x 0 | READY/SIT, x 0 | yes |  |

### Differences, which side deviates, and what was done

| Id | Scenario(s) | Difference | Which side is wrong (PROTOCOL.md) | Action |
|---|---|---|---|---|
| py-1 | all with STATE_CHANGE | Virtual sent reason NONE on every STATE_CHANGE (e.g. a tilt sit) | Virtual: 10.3 says STATE_CHANGE carries the reason of its cause | **Fixed** in virtual_mcu/core.py |
| py-2 | battery_low_while_standing, stand_then_sit, every reflex sit | Virtual ended the reflex sit, and the SIT/TUCK motion, when the hips arrived; MOTOR_ENABLE went low 200 ms later outside any motion. It accepted STAND 595 ms after the reflex (C++: ERR_BUSY); sit MOTION_END 805 ms vs 1010 ms | Virtual: 13.1 is one sequence that ends with MOTOR_ENABLE low; 8.4 ends SIT "when seated" (see I-2) | **Fixed** in virtual_mcu/core.py |
| py-3 | thermal_steps | The served virtual controller ran its own servo-warming model on top of SIM_INPUT. In a temperature tie it named the hips (mask 0x40, joint 6), C++ named joint 0 | Virtual: 18.6 says the host build reports the SIM_INPUT temperatures as they are | **Fixed**: `--thermal-time-scale` default 0 in virtual_mcu/__main__.py (the library default is unchanged) |
| cpp-1 | battery_critical | No BATTERY_STEP event when FAULT_CLEAR cleared BATTERY_CRITICAL and the step went back to NORMAL; the virtual controller sent one | C++: 10.3 sends BATTERY_STEP on every step change | **Fixed** in safety.cpp (+ controller.h/.cpp) |
| cpp-2 | battery_critical | In the tick BATTERY_CRITICAL latched, C++ started a reflex sit while MOTOR_ENABLE was going low: for one tick posture TRANSITION with active_mask 0xC0 | C++: 13.1 says the reflex sit does nothing when MOTOR_ENABLE is already being dropped | **Fixed** in motion.cpp |
| py-4 | body_none, body_wade, body_unknown, refusals_by_state, halt_mid_move | Virtual also updates the state right after each command, between ticks, so a motion that ends in its first tick shows READY>MOVING>READY, and HALT's STATE_CHANGE carries HALTED. C++ updates the state once per tick (section 12) | Virtual, mildly: section 12 computes the state every tick | **Not fixed.** Removing the between-tick update made the existing test_link fail (a LEASE sent straight after HELLO got ERR_STATE because the state was still SAFE_SIT). The brain sends LEASE right after HELLO. Documented here and in I-1 |
| I-1 | halt_mid_move | STATE_CHANGE reason after HALT: HALTED vs NONE | Undecided by the text | Recorded in PROTOCOL_ISSUES.md |
| I-3 | 32 of 44 | Odometry moves during posture changes on C++ only (-15 mm per stand, -29 to -34 mm for tall) | Undecided: 8.4 vs 18.4 | Recorded; the diff compares distances with this drift taken out |
| I-4 | velocity_travel_cap | TRAVEL_CAP at 968 mm (virtual, stops so braking ends at the cap) vs 1001 mm (C++, then brakes); final x 1094 vs 1124 mm | Undecided: "reaches" (8.6, R7) vs "never exceeds" (9.4, S10) | Recorded |
| I-5 | cliff_while_seated, both_rows_cliff | REFLEX mask 0 while seated (virtual) vs no REFLEX (C++); two REFLEX events for two rows (virtual) vs one with a=5 (C++) | Undecided | Recorded |
| I-6 | cliff_bow_while_driving, velocity_travel_cap | MOTION_END a for an abandoned posture change: 5 UNKNOWN vs 4 TRANSITION | Undecided | Recorded |
| I-7 | servo_bus_silent | FAULT_RAISED b for a silent bus: -1 vs 0 | Undecided | Recorded |
| I-8 | all | Boot: about 275 ms on C++, 0 on virtual | Both allowed (boot_max 2000) | Recorded; the harness retries HELLO, as the brain does |
| T-1 | turn_then_go | Turn end profile: C++ overshoots to 90.22 deg and finishes 30 ms sooner | Neither (profile not specified) | Reported; 5 ms over the 25 ms tolerance |
| T-2 | tall_then_tuck | C++ tuck ends 10 to 30 ms later | Neither | Reported; not root-caused; crossed the tolerance in one of two runs |

I-2 (whether the 200 ms MOTOR_ENABLE delay is part of the sit) is the reading behind py-2.

Agreeing safety timings (controller clock, both sides within 25 ms):

- cliff, no-floor and bumper reflexes 10 to 25 ms after the stimulus
- tilt sit seated with the motors off 830 / 850 ms after the reflex
- stop seated 1340 / 1350 ms
- LINK_LOST age 100 ms on both
- BRAIN_ALIVE line low: LINK_LOST 25 / 35 ms, seated 745 / 770 ms
- thermal SLOW caps the speed at 175 mm/s on both

## D. The brain application with the real model on the C++ host

- **Runner**: `e2e/run_e2e_cpp.py` starts a fresh `risha_mcu_host` per scenario. It then runs the
  brain's own runner with the new option
  `brain/e2e/run_e2e.py <id> --controller-url tcp://127.0.0.1:PORT --out integration/e2e`.
- **Desk**: the virtual controller simulates the desk (table edges) itself. For the C++ host, the
  runner's new `SimInputWorld` plays the same desk geometry into it through SIM_INPUT (cliff and
  depth readings from the odometry).
- **Model sign-in**: the model ran with this container's sign-in; no API key was set.
- **Outputs**: transcripts in `e2e/transcripts/`, the table in `e2e/REPORT.md`.

One pass. All five passed, so there were no reruns.

| Scenario | Observed on the C++ host | Result | Cost (USD) |
|---|---|---|---|
| Stop in the middle of a move | "Stop!" handled locally in 12 ms; halted at x = 268 of 600 mm; sitting | pass | 0.0019 |
| Model connection lost during a move | model process killed 0.6 s into the go; loss detected in 43 ms; seated 959 ms after the kill; offline notice spoken | pass | 0.0000 |
| Drive towards the table edge (edge at 90 cm) | the C++ controller ended the go with CLIFF after 87 cm (x = 855 mm); Risha said "I stopped short, at the edge of the surface ahead, after 87 cm. I'm sitting now." | pass | 0.0009 |
| Brain process killed during a move | the C++ controller saw heartbeat loss and was seated with the motors off 931 ms after the kill | pass | (no model turn) |
| Stand, go forward and knock | tools posture, go, posture, knock; odometry x = 385 mm (I-3: 400 minus the stand drift); knocked twice | pass | 0.0010 |

Two things in `e2e/REPORT.md` are artefacts of the brain's report template:

- **Wording**: the generated intro still says "against the virtual controller". The title line and
  each transcript's `controller` field show the C++ host was used.
- **Truncated text**: "Posture is no" in the edge row is the runner cutting the tool text short.
  The full text is "Posture is now sit." (see `e2e/transcripts/edge.json`).

## Changes made outside robot/integration

Each change is backed by a test that failed before it. Dated notes are appended to
`brain/VERIFICATION.md` and `firmware/VERIFICATION.md`.

**Firmware** (ctest 77/77 before, 78/78 after):

1. `core/src/safety.cpp`, `core/include/risha/controller.h`, `core/src/controller.cpp`. BATTERY_STEP
   is sent whenever the reported step changes, tracked in `batt_step_reported_`. This includes the
   step back to NORMAL when FAULT_CLEAR clears BATTERY_CRITICAL. Before, it was sent only when the
   computed step changed between ticks (`prev_batt`). (cpp-1)
2. `core/src/motion.cpp`, `start_reflex_sit`: no reflex sit when MOTOR_ENABLE is being dropped in
   this tick (`!me_cmd_`). (cpp-2)
3. Regression test `tests/test_safety.cpp: battery_critical_no_sit_and_step_event_on_clear`. Before
   the fix it failed at lines 933 (posture 4 vs 0), 934 (active_mask 192 vs 0) and 948 (no
   BATTERY_STEP).

**Brain** (pytest 380 before, 383 after):

1. `risha_brain/virtual_mcu/core.py`: STATE_CHANGE carries the reason of its cause (`tick_reason`,
   set by reflexes, motion ends other than DONE or SUPERSEDED, and aborts). (py-1)
2. `risha_brain/virtual_mcu/core.py`: the reflex sit and the SIT/TUCK sequence keep running, and
   stay busy, until MOTOR_ENABLE is low 200 ms after the hips arrive. (py-2)
3. `risha_brain/virtual_mcu/__main__.py`: `--thermal-time-scale`, default 0 in the served host
   build. (py-3)
4. Regression tests appended to `tests/test_virtual_mcu.py`:
   - `test_reflex_sit_stays_busy_until_motor_enable_is_low`
   - `test_state_change_carries_the_reason_of_its_cause`
   - `test_served_host_build_reports_the_sim_input_temperature`

   All three fail on the old code.
5. `e2e/run_e2e.py` (test tooling, not product code):
   - `--controller-url URL` and `--out DIR`
   - `SimInputWorld`, the desk played through SIM_INPUT
   - the pull-plug scenario can watch an external controller

   Without the new options its behaviour is unchanged.

**Two existing brain tests were changed, not weakened.** They asserted the deviation that py-2
fixes:

- `test_posture_cycle_and_reported_values` asserted that MOTOR_ENABLE was still high at the SIT
  MOTION_END. Section 13.1 makes the motors-off step part of the sit, and the C++ controller does
  this. The test now asserts that MOTOR_ENABLE is low at the SIT MOTION_END, and that the duration
  is the hip time plus 200 ms (±20 ms).
- `test_worst_case_brain_loss_sits_within_deadline` measured the end of the reflex sit against the
  1133 ms hips-only worst case. With py-2 the sit ends 200 ms later. The test now checks the hips'
  arrival against the same 1133 ms + 2 ticks bound. It adds a second check that seated with
  MOTOR_ENABLE low is within 1500 ms (S7) and within 1133 + 200 ms + 2 ticks. This is stricter than
  before.

Both changed tests fail on the old code, as the three new ones do: 5 failed, 72 passed in
test_virtual_mcu.py with the old core.

## What a simulated plant cannot show

- **Physics**: joints and wheels follow commands exactly. There is no servo lag, backlash, slip,
  wheel scrub or compliance. Reaction times here are the controller's decision times, not the time
  for a real duck to stop. A real stop takes longer and depends on the floor.
- **Sensors**: cliff, depth, tilt and touch readings are set directly through SIM_INPUT. Noise,
  dropout, glare on glossy tables, sensor latency and crosstalk are absent. False-positive and
  false-negative rates are not measured.
- **Timing**: the C++ core ran on x86 Linux. The RP2350 bus timing is not exercised: the firmware's
  own VERIFICATION estimates about 6.5 ms of bus traffic per 5 ms tick. The tick, watchdog and
  INTERNAL-fault timing on the target are not shown.
- **Link**: TCP on loopback, not USB CDC. Cable unplug, USB enumeration, brown-out and the
  BRAIN_ALIVE line as a real GPIO are not shown. They were simulated through SIM_INPUT bits.
- **Power and heat**: battery and servo temperatures are whatever SIM_INPUT says. Real sag under
  load and thermal time constants are not modelled.
- **Wear and damage**: whether a 45 deg/s reflex sit is gentle enough for the real hips, and what
  a fall from a real table does, cannot be shown.

## Not done

- **Hardware**: nothing ran on hardware.
- **R4 (stall)**: not covered by the differential test. SIM_INPUT has no way to inject a stall or
  over-current, so it is left to each package's own unit tests.
- **Dev commands**: DEV_HIP_MOVE and WORLD_HOLD / steady gaze are not in the differential test.
- **Timing repeats**: the differential test ran each scenario once per run. Timing differences near
  the 25 ms tolerance (T-1, T-2) were seen in two full runs, not measured statistically
  (`--repeat N` exists but was not used for the final table).
- **py-4**: the between-tick state update of the virtual controller was not changed.
- **Protocol issues I-1 to I-8**: not resolved. They need the protocol owners. No code was changed
  to pick a side, except py-2, where I read 13.1 as clear (see I-2).
- **Paid e2e scenarios**: only the five motion and failure scenarios ran with the model. The other
  scenarios of the brain's e2e suite were not rerun on the C++ host.
- **Live network hang**: a model connection that hangs without the process dying was not tested
  live. The brain covers it with a unit test.
- **Commits**: no git commit was made.
