# Verification: Risha spine firmware, revision B (protocol 2.0), with the review fixes

Every number in this file was measured on 2026-12-04 in this container, during the review fixes
(`robot/review/mind/FIXES-firmware.md`). Machine: Linux x86-64, 4 shared CPUs (load average 1.0 to
2.3 during the runs), g++ 13, CMake, Python 3, arm-none-eabi-gcc 13.2.1, pico-sdk 2.1.1.
`$W` is the scratch directory
`/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/review-mind/fix-firmware`.

**Nothing was run on hardware.** All of this is the control logic against a simulated robot.

The per-test figures in section 1 are written by `tools/make_figures.py` from the test programs' own
output. Do not copy them into sentences by hand; quote the block. `make_figures.py --check` fails if
this file no longer matches a fresh run.

## 0. Summary

| Check | Result |
|---|---|
| Full test suite, memory-error detectors on (ASan + UBSan, Debug) | 149 of 149 pass (28.4 s) |
| Full test suite, fast build, no detectors (Release) | 149 of 149 pass |
| Compiler warnings (host and chip builds; warnings are errors in the core) | 0 |
| Fuzz: 1,000,000 random frames into the decoder; 1,000,000 frames with a valid CRC against an oracle; 1,000,010 framed random commands into the controller | No crash, no memory error, 0 wrong verdicts, 0 outputs outside a limit, with and without detectors |
| One-hour simulated soak (720,000 ticks of 5 ms), with and without detectors | 0 outputs outside a limit at any tick |
| Protocol behaviour scenarios (21, from `protocol/vectors.json`), over TCP, 3 times each | 63 of 63 runs pass |
| End-to-end smoke test over TCP | passes |
| The 37 new tests against the old core (scratch copy, new tests and simulator) | 12 fail (P-01, P-02, P-04, P-07, P-13, P-14, P-17); the rest guard rules the old code already kept, shown by the rule-breaking edits |
| Rule-breaking edits (one edit per run, full suite): 43 edits | 41 make a test fail; 2 survive because another layer still holds the limit (section 2) |
| Brain lost, tall pose, top speed, 5 ms ticks | 1,395 ms in simulation; over TCP min 1,400.2, median 1,400.8, max 1,405.0 ms (3 runs of 20). Limit 1,500 ms. Not the worst case: see section 6 |
| Cross-compile for the real chip (RP2350, Pico 2 board) | builds, 0 warnings, 109,044 bytes; the image check passes |

## 1. Build, the full suite, and the measured figures

```
$ cmake -S robot/firmware -B $W/asan -DCMAKE_BUILD_TYPE=Debug       # detectors on (default)
$ make -C $W/asan -j3 && (cd $W/asan && ctest -j2)
100% tests passed, 0 tests failed out of 149
Total Test time (real) =  28.43 sec

$ cmake -S robot/firmware -B $W/rel -DRISHA_SANITIZE=OFF -DCMAKE_BUILD_TYPE=Release
$ make -C $W/rel -j3 && python3 robot/firmware/tools/make_figures.py --build $W/rel
```

Revision B had 111 tests (108 in its own record, plus 3 integration tests). The 38 new ones are the
37 in `test_fixes` and 1 in `test_fuzz` (valid-CRC frames). No test was removed. One was tightened:
`revb_yaw_rate_cap_applied_by_controller_at_slow_step` used to allow 1.5 deg/s over the SLOW cap; it
now allows none (the figure is 31.8 deg/s against a 32.5 cap).

<!-- BEGIN GENERATED FIGURES (tools/make_figures.py) -->
```
Generated 2026-12-04 from rel (03:57:28 up  2:16,  0 user,  load average: 1.33, 1.34, 1.59)
ctest: 149 of 149 pass
test_vectors        12 test(s), 0 failed
  143 frame vectors
  10 limit vectors compared
  35 envelope vectors, 11 through check C14
test_link           12 test(s), 0 failed
test_safety         41 test(s), 0 failed
  H1 0 -> 90 deg took 300 ms (cap gives 300)
  stall to limp: 105 ms (spec 100)
  0 -> 200 mm/s took 335 ms (cap gives 333)
  STOP: wheels at rest after 95 ms (spec 100), seated 740 ms later
  velocity run ended at 998.7 mm, at rest at 998.7 mm
  lease ran out 2195 ms after LEASE
  cliff bit after 15 ms, seated after 1325 more ms
  tilt detected after 105 ms (spec 100)
  held after 65 ms (spec 60); released after 1005 ms
  link lost 100 ms after last heartbeat (tick 100); seated 1295 ms after loss (limit 1500)
test_motion         10 test(s), 0 failed
  sit to stand: 815 ms (spec 800)
  compensation peak rim speed 24 mm/s
  asked 300 mm: reported 300, plant moved 300.4 mm
test_state_machine  2 test(s), 0 failed
  320000 checks of the table; transition coverage 43/49
  not exercised: BOOT->READY BOOT->MOVING BOOT->DOCKED FAULT->SAFE_SIT ESTOP->SAFE_SIT ESTOP->MOVING
  matrix (rows from, columns to):
  BOOT           0     67      0      0      6      0      1      4
  SAFE_SIT       0      0    153      3    239     38    114    131
  READY          0    257      0    349    113    134     61     79
  MOVING         0     64    314      0     23     27     15     15
  HELD           0    233     57     83      0     39    208    191
  DOCKED         0     65     94     22     47      0     25     17
  FAULT          0      0     65      1     58      6      0    320
  ESTOP          0      0    315      0    330     26     39      0
  reachable transitions covered: 43/43
test_revb           28 test(s), 0 failed
  second reading 20 ms after the first; reflex then
  floor lost: at 200 mm/s after 30 ms
  HALT: at rest after 195 ms, first tick -1 mm/s
  STOP: at rest after 95 ms, first tick -10 mm/s
  top turning rate 64.5 deg/s
  SLOW step: top turning rate 31.8 deg/s (cap 32.5)
  rest to preen_left 470 ms; return within 1 cdeg of the line
  where the time goes (ms from the last heartbeat): link lost 100, wheels at 0 mm/s 220, hips start 235, hips at the sit angle 1190 (43.1 deg at 45 deg/s), MOTOR_ENABLE low 1395
  last heartbeat to seated, motors off: min 1395 ms, median 1395 ms, max 1395 ms (limit 1500 ms)
test_integration    3 test(s), 0 failed
  top turning rate 64.46 deg/s (cap 65), at SLOW 31.83; 180 deg turn reported b = 18016 cdeg
  slowing 1800, speeding up 400 mm/s2; second turn b = -8867 cdeg
  variant 0: slowing 1800, speeding up 400 mm/s2; a = 111 mm, b = 4512 cdeg
  variant 1: slowing 1800, speeding up 400 mm/s2; a = 99 mm, b = 0 cdeg
  variant 2: slowing 1800, speeding up 400 mm/s2; a = 100 mm, b = 147 cdeg
test_fixes          37 test(s), 0 failed
  tick  5 ms: brain lost from tall at 250 mm/s, seated with motors off 1395 ms after the last heartbeat; measured hips -10.1 deg at motors off (sit -10.1)
  tick  6 ms: brain lost from tall at 250 mm/s, seated with motors off 1404 ms after the last heartbeat; measured hips -10.1 deg at motors off (sit -10.1)
  tick  7 ms: brain lost from tall at 250 mm/s, seated with motors off 1414 ms after the last heartbeat; measured hips -10.1 deg at motors off (sit -10.1)
  tick 10 ms: brain lost from tall at 250 mm/s, seated with motors off 1410 ms after the last heartbeat; measured hips -10.1 deg at motors off (sit -10.1)
  tick 15 ms: brain lost from tall at 250 mm/s, seated with motors off 1440 ms after the last heartbeat; measured hips -10.1 deg at motors off (sit -10.1)
  ticks of  5 ms from the moment of loss: seated 1395 ms after the last heartbeat, INTERNAL not raised
  ticks of  6 ms from the moment of loss: seated 1402 ms after the last heartbeat, INTERNAL latched
  ticks of  7 ms from the moment of loss: seated 1412 ms after the last heartbeat, INTERNAL latched
  ticks of 10 ms from the moment of loss: seated 1410 ms after the last heartbeat, INTERNAL latched
  6 ms ticks: INTERNAL after 20 late ticks in a row (120 ms)
  tick  5 ms: H1 asked 90 deg reached 90.0 deg in 300 ms; STOP from 200 mm/s 10.5 mm in 100 ms; WHEEL_MOVE 300 mm moved 300.2 mm
  tick  6 ms: H1 asked 90 deg reached 90.0 deg in 300 ms; STOP from 200 mm/s 10.6 mm in 102 ms; WHEEL_MOVE 300 mm moved 300.5 mm
  tick  7 ms: H1 asked 90 deg reached 90.0 deg in 301 ms; STOP from 200 mm/s 10.7 mm in 105 ms; WHEEL_MOVE 300 mm moved 300.7 mm
  tick 10 ms: H1 asked 90 deg reached 90.0 deg in 300 ms; STOP from 200 mm/s 11.0 mm in 100 ms; WHEEL_MOVE 300 mm moved 301.0 mm
  tick 15 ms: H1 asked 90 deg reached 90.0 deg in 300 ms; STOP from 200 mm/s 11.6 mm in 105 ms; WHEEL_MOVE 300 mm moved 301.3 mm
  hip servo ideal: motors off after 1185 ms with the measured hips at -10.1 deg (sit -10.1); SERVO_STALL not raised
  hip servo 30 deg/s: motors off after 1565 ms with the measured hips at -10.1 deg (sit -10.1); SERVO_STALL at 1280 ms
  hip servo 20 deg/s: motors off after 2230 ms with the measured hips at -10.1 deg (sit -10.1); SERVO_STALL at 1280 ms
  hip servo 5 deg/s: motors off after 8245 ms with the measured hips at -8.1 deg (sit -10.1); SERVO_STALL at 1280 ms
  hip servo 1 deg/s: motors off after 40320 ms with the measured hips at -7.3 deg (sit -10.1); SERVO_STALL at 1280 ms
  POSTURE SIT with 5 deg/s hips: motors off after 4335 ms at -8.1 deg
  encoders stuck at 0, WHEEL_VELOCITY 200 mm/s: WHEEL_BUS after 315 ms, plant moved 32 mm
  encoders 20 % low: velocity run ended after 5350 ms, plant moved 999.1 mm (cap 1000 mm)
  port stopped reading: its buffer full 40 ms later, link loss 100 ms after that (limit 100); 69 frames written whole, 0 bad; seated 815 ms later
  slow reader (4 bytes/ms): 166 frames written, 44 dropped, link kept
  bow edge at 150 mm/s: reversed 20.1 mm (limit 20), at up to 50 mm/s
  floor again when the back-off starts: reversed 0.1 mm
  stern edge when the back-off starts: reversed 0.2 mm
  allowance stand 10 mm, tall 0 mm: reversed 10.1 mm standing, 0.0 mm tall
  thermal SLOW: forward top 125 mm/s (cap 125), reverse -25 mm/s (cap 25)
  WHEEL_VELOCITY 0 -> 200 mm/s took 360 ms, largest step 3 mm/s per tick
  hub motor silent: WHEEL_BUS after 55 ms; hip silent 300 ms after power-up: SERVO_BUS 555 ms after MOTOR_ENABLE
  brain lost at 250 mm/s: wheels at rest 180 ms, hips start 195 ms
  knock against a surface at 60 deg: command 68.00 deg at contact, highest 71.00 deg
  POSTURE TALL at 250 mm/s: wheels at rest 225 ms, hips start 230 ms (wheel 0 mm/s then)
  cliff sensor stuck on its last reading: CLIFF_SENSOR after 65 ms
  thermal SLOW: back-off reversed 20.0 mm at up to 25 mm/s (cap in force 25)
test_fuzz           3 test(s), 0 failed
  1000000 frames: 251812 accepted, 835958 rejected (oversize 64922 truncated 0 stuffing 496085 short 3315 crc 271636 unknown 0 direction 0 length 0)
  1000000 frames with a valid CRC: accepted 247740, unknown id 295456, wrong direction 242720, bad length 214084; verdicts differing from PROTOCOL.md 3.5: 0
  1000010 frames in 399881 bursts over 10 rigs; states seen mask 0xfe; output violations 0
test_soak           1 test(s), 0 failed
  720000 ticks = 3600 s simulated; 1626 behaviours; 171 hazards; 11 faults cleared; 7 link losses
  time in state: BOOT 0 s SAFE_SIT 1 s READY 2349 s MOVING 872 s HELD 26 s DOCKED 118 s FAULT 232 s ESTOP 2 s
  reflexes by reason: 8:19 10:23 11:11 12:23 13:11 14:8 17:1 18:140 22:12
  command results: 0:235 20:32 25:39 100:96 118:44 120:3 122:2 125:8 200:87 218:38 220:3 225:8 300:30 301:17 320:9 326:32 400:23 401:19 420:5 426:30 500:78 600:22 601:4 620:1 625:8 631:88 700:16 701:6 720:1 725:12 731:86 800:25 801:5 820:2 822:1 825:10 831:111 900:42 920:1 925:3 926:83 1000:129 1100:132
  travelled 18.4 m; battery min 15 %; hottest servo 68 C; highest thermal step 3
  output-limit violations 0
  Controller::tick() wall time over 723597 ticks: mean 1.47 us, p99 3.80 us, p99.99 32.26 us, worst 606.90 us
  sizeof(Controller) 8760 bytes, sizeof(SimHal) 440 bytes
```
<!-- END GENERATED FIGURES -->

Reaction times move in 5 ms steps (one control tick). A figure 5 ms over its spec number means the
condition lasted the spec time and was acted on in the next tick, which the protocol allows.

Where `test_fixes` gives a figure per tick period ("tick 5 ms" to "tick 15 ms"), the test ran the
control loop at that period with the late-tick rule (proposal Q1) turned off, to show that the moves
no longer depend on the loop speed. "ticks of N ms from the moment of loss" runs with the rule on.

## 2. Rule-breaking edits (does each test really guard its rule?)

`$W/mut/run_mut.py` applies one edit to a copy of the firmware, rebuilds (Release), runs the full
suite and restores the file. The edits are in `$W/mut/muts.json`, the results in `$W/mut/final.txt`.
The first 32 rows are the review's own list (P-06, P-07, P-08, P-11), every one of which survived
before these fixes.

| Edit | Result | Caught by |
|---|---|---|
| C8: CLIFF_BOW no longer blocks forward | caught | `fix_p06_cliff_bow_blocks_forward_after_standing_again` |
| C8: BUMPER no longer blocks forward | caught | `fix_p06_bumper_blocks_forward` |
| C8: CLIFF_STERN no longer blocks reverse; no longer blocks turns | caught (both) | `fix_p06_cliff_stern_blocks_reverse_and_turns` |
| R10: no back-off; back-off 3 times as far; wrong direction | caught (all) | `fix_p07_cliff_backoff_distance_and_direction` and 2 more |
| R10: back-off ignores floor again; ignores the other row | caught (both) | `fix_p07_backoff_stops_when_floor_again`, `..._the_other_row_triggers` |
| Q5: per-pose allowance ignored | caught | `fix_p07_backoff_limit_by_posture` |
| C6, C7, C9 knock, C12 reach, C12 freshness removed | caught (all) | `fix_p08_c6_*`, `fix_p08_c7_*`, `fix_p08_c9_*`, `fix_p11_*`, `fix_p08_c12_*` |
| C8: TILT, BACK_TOUCH, BATTERY_LOW (wheels), ON_PAD (wheels, stand), HELD on JOINT_MOVE, DEV_HIP_MOVE blocks removed | caught (all 7) | `fix_p08_c8_*` |
| R5 SLOW halving removed, forward; reverse | caught (both) | `fix_p08_r5_slow_halves_wheel_speed_both_ways` |
| R6 velocity-run acceleration doubled | caught | `fix_p08_r6_velocity_run_acceleration` |
| R13 roll ignored; R14 joints driven while HELD; R17 no neck return | caught (all) | `fix_p08_r13_*`, `fix_p08_r14_*`, `fix_p08_r17_*` |
| R23 hub silent ignored; grace 500 ms raised to 5,000 ms | caught (both) | `fix_p08_r23_hub_silent_and_hip_grace` |
| 13.1 hips start before the wheels stop; 8.7 press 10 deg past contact; 8.2 HALT keeps the lease | caught (all) | `fix_p08_reflex_sit_*`, `fix_p08_knock_press_*`, `fix_p08_halt_*` |
| Simulator reach error back to 0 (P-11) | caught | `fix_p11_knock_refused_beyond_reach_tolerance` |
| P-13 hips do not wait; P-02 sit judged by the command; P-14 no staleness | caught (all) | `fix_p13_*`, `fix_p02_*`, `fix_p14_*` |
| P-17 output guard and back-off both at table speed; guard and velocity run both at the table turning rate | caught (both) | `fix_p17_*`; `integ_yaw_cap_not_exceeded_by_output_rounding`, `revb_yaw_rate_cap_*` |
| P-19 decoder: length check off by one; minimum length ignored | caught (both) | `fuzz_decoder_valid_crc_1M_frames` (and 2 vector tests). The old fuzz test passes with either edit |
| P-17 back-off speed alone at table speed | **survives** | The output guard still clamps to the reverse cap in force; the outputs never exceed it |
| P-17 output-guard turning cap alone at table rate | **survives** | The velocity run still caps the turning rate itself; the outputs never exceed it |

The two survivors are single layers of a two-layer limit; breaking both layers is caught (rows above).

Earlier record (2026-12-03, revision B, not re-run here): 16 edits, one per revision B rule, all
caught; the list is in this file's history.

## 3. Protocol behaviour scenarios over TCP

```
$ python3 robot/firmware/tools/run_scenarios.py --host $W/rel/risha_mcu_host --repeat 3
...
63 of 63 scenario runs passed                         (also 21 of 21 in a single pass)

$ $W/rel/risha_mcu_host --port 27455 --seconds 120 &
$ python3 robot/firmware/tools/host_smoke.py --port 27455
...
ok   reconnect and HELLO
ok   spine sat the robot by itself (posture 0)
host smoke test passed
```

The host program advances simulated time by exactly 5 ms per tick, so the late-tick rule (Q1) cannot
fire there.

## 4. Fuzz, soak and the controller's cost per tick

`test_fuzz` and `test_soak` were also run alone, one at a time, with `nice -n 10`:

| Program | Detectors on | Detectors off |
|---|---|---|
| `test_fuzz` (3 tests) | 24.4 s, pass | 6.2 s, pass |
| `test_soak` (1 test) | 12.1 s, pass | 2.1 s, pass |

Their figures are in the generated block (section 1). The soak also times `Controller::tick()` on
this PC. Three runs each, load average 2.1 to 2.2:

| Build | Mean | 99th percentile | Worst |
|---|---|---|---|
| With the fixes | 1.43, 1.55, 1.46 us | 3.68, 4.43, 4.03 us | 1,679, 1,648, 393 us |
| Before the fixes (same machine, same minute) | 1.46, 1.46, 1.51 us | 3.74, 3.67, 4.11 us | 2,171, 279, 224 us |

The fixes do not change the cost of a tick measurably. The worst figures are PC scheduling, not the
code; they say nothing about the chip.

On every tick of every test, fuzz and soak included, the checker asserts that every output is inside
its limit: joint range and speed (half speed at thermal step SLOW, except the 45 deg/s reflex sit,
which is allowed at any step but never above the full hip cap), torque, wheel speed, turning rate,
wheel speed change per tick at most the brake rate, no wheel torque without MOTOR_ENABLE, MOTOR_ENABLE
only for Glide, no rail on in ESTOP, and the state in the table. The joint and wheel step checks now
use the real time since the last tick, so tests can run the loop at other periods.

## 5. Cross-compile for the RP2350 (Pico 2)

```
$ cmake -S robot/firmware/targets/rp2350 -B $W/rp-new -DPICO_SDK_PATH=... -DPICO_BOARD=pico2
$ make -C $W/rp-new -j3            # exit 0, 0 warnings from firmware sources
-- check_image: no USB reset path, no test-only handler
$ arm-none-eabi-size risha_spine.elf
   text  data   bss
 109044     0 13184
```

| Resource | Used | Pico 2 has | Share |
|---|---|---|---|
| Flash (image) | 109,044 B | 4 MB | 2.6 % |
| RAM, static (.data 5,856 + .bss 12,912 + vector table 272) | 19,040 B | 520 KB | 3.6 % |
| The controller object `g_ctrl` | 8,716 B | | |

Before the fixes the same build gave 108,028 B of flash and an 8,644 B controller.

**The image check can fail.** Run on the image built from the old sources, `check_image.cmake` stops
with 10 forbidden symbols: the vendor reset interface (`resetd_*`, 6 symbols),
`rom_reset_usb_boot_extra`, `tud_cdc_line_coding_cb` (the 1200-baud reset), `unpack(..., SimInput&)`
and `Controller::start_dev_hip`. On the new image it passes. A development image
(`-DRISHA_DEV_BUILD=ON`) contains `start_dev_hip` and passes only because the check is told it is a
development image; the same ELF checked as a release image fails.

**The headers follow spec.json.** In a scratch copy, touching `design/spec.json` and running make
regenerates the message and limit headers ("Generating message and limit headers"). The old build does
nothing (P-16).

**The stop-sense option builds both ways.** With `-DRISHA_STOP_SENSE_NC=ON` the image differs from the
default, and the stop interrupt tests bit 3 (rising edge) instead of bit 2 (falling edge). Not run on
hardware.

Timing on the chip was not measured (section 7).

## 6. Brain lost: tall pose, top speed

The brain stops sending heartbeats while the robot drives at 250 mm/s in the tall pose. Measured from
the last heartbeat the spine received to "seated with motors off" (posture SIT and MOTOR_ENABLE low).

| Measurement | Min | Median | Max | Limit |
|---|---|---|---|---|
| Simulation, 5 ms ticks, 20 runs (`revb_brain_lost_from_tall_250_20_runs`) | 1,395 ms | 1,395 ms | 1,395 ms | 1,500 ms |
| Simulation at 6, 7, 10 and 15 ms ticks (`fix_p01_*`) | 1,402 ms | | 1,440 ms | 1,500 ms |
| Over TCP against `risha_mcu_host` (`$W/brain_lost_tcp.py`, wall clock), 3 runs of 20 | 1,400.2 ms | 1,400.8 ms | 1,405.0 ms | 1,500 ms |

**1,395 ms is not the worst case.** It is the straight-ahead case with an ideal plant and a 5 ms loop.
A loop running at 15 ms gives 1,440 ms; the review found that losing the brain while turning takes
longer (P-03); a slow hip servo now makes the sit wait for the hips and miss the deadline, with
SERVO_STALL raised (P-02; with a 30 deg/s hip servo, motors off after 1,565 ms). Where the 1,395 ms
goes is in the generated block ("where the time goes").

## 7. What was not tested, and why

- **Everything on hardware.** No servo, motor, sensor, USB link, watchdog, PIO UART or I2C device has
  run this code. The drivers in `targets/rp2350/drivers/` were written from memory, without
  datasheets in this container. The hub-motor frame is marked UNVERIFIED.
- **The non-blocking USB writes (P-05)** are tested with the same pump code against a simulated port in
  `test_fixes`. The chip's own USB stack was not run.
- **The brown-out reset reason** (powman `HAD_BOR`) compiles; it was not triggered.
- **Timing on the chip (5 ms cycle).** Not measured. An estimate from bit rates for the blocking bus
  reads is about 6.5 ms on a tick that reads everything, over the 5 ms period. With the fixes, such a
  loop no longer slows the moves (P-01), and after 20 late ticks in a row (about 130 ms) it latches
  fault INTERNAL and sits (proposal Q1). Bus traffic must still move to DMA, interrupts or the second
  core before any bench test, or the robot will fault on every start.
- **The depth sensor on the chip** is a stub that reports "no frame". So on the chip the floor is never
  confirmed, the top speed stays 200 mm/s, and KNOCK is always refused. This is the safe direction.
  No depth plausibility check was added (P-14): with no real sensor it could not be tested, and a
  simple one would trip near edges.
- **Cliff readings on the chip** are now numbered only when the read succeeded (P-14), so a failed
  read looks stale to the core. A sensor that keeps returning a latched value would still get new
  numbers; the driver should number a reading only when the sensor flags a new sample. Not done
  (no datasheet here).
- **The stop-button latch on the chip** is an edge interrupt that sets a flag; it is untested. The
  normally-closed option (Q8) needs a hardware change before it can be used.
- **Knock contact** on the chip is detected by the neck lagging its target by 1 deg or more. The host
  build has a perfect plant, so there contact is taken at 72 deg (SPEC_ISSUES B-12).
- **Servo power-up**: the neck and head servos have no grace (SPEC_ISSUES B-11); the hips and hub
  motors have 500 ms (B-16, proposal Q12). The bench must confirm both.
- **The simulated robot is still mostly ideal.** It can now model a slow hip servo, wrong wheel
  encoders, a stale cliff sensor and a knock reach error, but not noise, slip or servo lag in general.

## History

Revision A (protocol 1.0) passed 78 tests; its record is in the history of this file. The
integration fixes cpp-1 and cpp-2 (`robot/integration/REPORT.md`) are kept, and their test
`battery_critical_no_sit_and_step_event_on_clear` still passes.

## Integration note (2026-12-03, revision B)

Added by the integration work (`robot/integration/REPORT.md`, fixes cpp-3 and cpp-4), each found by
the differential test against the virtual controller:

- **cpp-3, yaw cap at the outputs**: `core/src/motion.cpp` `yaw_rim_cap()` turns the 65 deg/s cap
  into a whole-mm/s rim speed rounded down (81 mm/s, not 81.68 rounded to 82). Before, the robot
  turned at 65.25 deg/s and a 180 deg turn ended 0.86 deg long. Now 64.46 deg/s.
- **cpp-4, a wheel motion that takes over another (brain F-1)**: WHEEL_MOVE phases 0 and 1 brake
  what the new motion does not keep (straight speed, a turn the other way, a reverse run, a turn
  still running) at the brake rate first, then speed up at 600 mm/s2. Before: 1800 mm/s2 speeding
  up; a 90 deg turn replacing a turn the other way ended at -85.2 deg.
- New file `tests/test_integration.cpp` (3 tests, in `tests/CMakeLists.txt`). Built in a scratch copy
  with the three changes undone, all three fail (each of the three variants fails). After the fix:
  ctest 111 of 111 passed.
