# Firmware fixes: review findings P-01 to P-19 and S2

Date: 2026-12-04. Package: `robot/firmware` only. `robot/protocol`, `robot/design` (spec.json,
MASTER_SPEC.md, budgets.py), `robot/cad`, `robot/drawings`, `robot/sim` and `robot/docs` were not
edited. No commit was made. Model spend: USD 0.00 (no real-model runs).

`$F` below is the scratch directory
`/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/review-mind/fix-firmware`.
`$F/old` is a copy of the package as it was before these fixes (git HEAD 6e0c314; the firmware had no
local changes). Progress log: `PROGRESS-fix-firmware.md`. Spec proposals: `SPEC_CHANGES_PROPOSED.md`
(Q1 to Q12). Nothing was run on hardware.

## In short, for the founder

- **The worst problem is fixed.** If the chip runs a little slower than planned (6 or 7 ms per step
  instead of 5 ms), a robot whose brain crashed used to stay standing with its motors on. Now it sits
  down at every loop speed tried (5 to 15 ms) in 1.40 to 1.44 s. It also flags a fault after about
  0.1 s of running slow, so nobody mistakes a slow chip for a healthy one.
- **The robot no longer switches its hip motors off before the hips are down.** A slow hip servo now
  raises a fault and keeps power until the hips arrive.
- **Stuck wheel sensors, a stuck cliff sensor, and a computer that stops reading the cable** are now
  each caught and lead to a stop or a sit.
- **Linux can no longer reflash the safety chip** over the cable. Updating it now needs the button on
  the board. The build refuses to make an image that has the old back door.
- **37 new tests.** Each rule the review found unguarded now has a test that fails when the rule is
  removed: 41 of 43 deliberate rule-breaking edits are caught; the 2 that are not are each held by a
  second safety layer.
- **12 proposals for the spec owners** (Q1 to Q12): figures the firmware had to choose itself.
- **Still open:** nothing is tested on real hardware; the stop-button wiring needs a hardware change
  (Q8); signed firmware updates (Q10); a depth-sensor cross-check; the brain-side check for a
  development image.

## Suites after all changes (this run)

| Check | Result |
|---|---|
| Full suite, Release | 149 of 149 pass (6.1 s) |
| Full suite, ASan + UBSan (Debug) | 149 of 149 pass (31.2 s; 28.4 s on an earlier pass) |
| Before the fixes (`$F/b-old`) | 111 of 111 pass |
| New tests + new simulator against the old core (`$F/b-oldcore`) | 12 of 149 fail (list below) |
| Rule-breaking edits (`$F/mut/final.txt`) | 41 of 43 caught; 2 survive (P-17, explained) |
| `test_fuzz`, `test_soak` alone with `nice -n 10`, both builds | pass |
| Protocol scenarios over TCP, `--repeat 3` | 63 of 63 |
| `host_smoke.py` | passed |
| Chip image (RP2350) | builds, 0 warnings, 109,044 B flash; image check passes |
| `make_figures.py --check` on VERIFICATION.md | match; fails (exit 1) on a planted stale figure |

Commands: `cmake -S robot/firmware -B $F/rel -DRISHA_SANITIZE=OFF -DCMAKE_BUILD_TYPE=Release; make;
ctest -j2` and the same with `-B $F/asan -DCMAKE_BUILD_TYPE=Debug` (detectors on by default).

**Proof against the old code.** `$F/oldcore` holds the new tests, harness and simulator with the old
core sources (`controller.cpp`, `motion.cpp`, `safety.cpp`, `codec.cpp` from `$F/old`). The only
addition is a read-only `tx_peek()` so that the tests link. Result (`$F/oldcore_ctest.txt`):
"92% tests passed, 12 tests failed out of 149". Failing: `fix_p01_*` (all 4), `fix_p02_*` (both),
`fix_p04_*` (both), `fix_p07_backoff_limit_by_posture`, `fix_p13_*`, `fix_p14_*`, `fix_p17_*`. The
other 25 new tests guard rules the old code already kept but no test guarded (P-06, P-07, P-08,
P-11); their proof is the rule-breaking edits.

**Rule-breaking edits.** `$F/mut/run_mut.py` applies one edit (`$F/mut/muts.json`) to a copy, builds
Release, runs the full suite and restores the file. The copy was checked identical to the package
afterwards (`diff -r`: no output).

## Per finding

### P-01 (blocker) The loop assumed every tick is 5 ms

- **Changed:** `core/src/controller.cpp` `tick()` measures the time since the last tick. Rate
  limits, ramps and the output guard's brake step use it, clamped to 1 to 20 ms; odometry and the
  travel cap use it clamped to 100 ms. In `motion.cpp` a joint segment stays active until the
  rate-limited command arrives, so a move can no longer "end" short of its target. A new rule (Q1):
  20 ticks in a row each more than 5 ms after the last latch INTERNAL; the old "more than 15 ms" rule
  stays. Tests can turn Q1 off (`BuildConfig::late_ticks_to_fault`) to show the moves themselves.
  The harness checks joint and wheel steps against the real time per tick.
- **Proof:** `test_fixes.fix_p01_*` (4 tests). Old core: all 4 fail. New, brain lost from tall at
  250 mm/s, Q1 off: seated with motors off after 1,395 / 1,404 / 1,414 / 1,410 / 1,440 ms at 5 / 6 /
  7 / 10 / 15 ms ticks, hips measured at -10.1 deg every time (review: never, at 6, 7 and 10 ms).
  With Q1 on and the loop slowing at the moment of loss: 1,395 / 1,402 / 1,412 / 1,410 ms, INTERNAL
  latched at 6 ms and slower. 6 ms ticks: INTERNAL after 20 late ticks (120 ms). H1 asked 90 deg
  reaches 90.0 deg at every period (review: 75.0, 64.5, 45.0 deg). STOP from 200 mm/s: 10.5 to
  11.6 mm (review: up to 32.5 mm at 10 ms). WHEEL_MOVE 300 mm: 300.2 to 301.3 mm (review: up to
  382.3 mm).
- **Not done:** the worst tick on the chip is still not measured; with the estimated 6.5 ms loop the
  robot would now fault and sit at every start (SAFETY_CASE known risk 2). The 20-tick figure is a
  firmware choice (Q1).

### P-02 (major) "Seated" was decided from the command

- **Changed:** the reflex sit (`step_reflex_sit` phase 3) and POSTURE SIT (`kPhSitHips`) now need both
  hips *measured* within the pose tolerance (`hips_measured_at`). 300 ms after the planned arrival
  they raise SERVO_STALL for the lagging hip (`hip_lagging`) once and keep the hips powered. If a hip
  servo does not answer at all, the command is all there is, and past the deadline the sit goes on.
  Simulator: `SimHal::hip_rate_cdps` models a slow hip.
- **Proof:** `fix_p02_slow_hip_servo_not_powered_off_raised`, `fix_p02_posture_sit_waits_for_measured_hips`.
  Old core: both fail. New: hip servo ideal / 30 / 20 / 5 / 1 deg/s: motors off after 1,185 / 1,565 /
  2,230 / 8,245 / 40,320 ms with the hips measured at -10.1 / -10.1 / -10.1 / -8.1 / -7.3 deg (sit
  -10.1, tolerance within it), SERVO_STALL at 1,280 ms whenever the hip is slow. POSTURE SIT with
  5 deg/s hips: motors off after 4,335 ms at -8.1 deg. Edit "judge the sit by the command": caught by
  both tests.
- **Not done:** a slow hip now misses the 1,500 ms brain-lost deadline on purpose (motors stay on
  until the hips are down); the spec must accept this (Q2). The 300 ms margin is a firmware choice.

### P-04 (major) A stuck wheel encoder defeated the travel cap

- **Changed:** `safety.cpp`: a wheel whose measured speed is more than 50 mm/s from the speed
  commanded on the last tick, for 200 ms, raises WHEEL_BUS (Q3); clearing it needs the mismatch gone.
  `motion.cpp`: the travel cap counts the larger of measured and commanded travel each tick.
  Simulator: `wheel_meas_scale` (0 = stuck).
- **Proof:** `fix_p04_stuck_encoders_raise_wheel_bus`, `fix_p04_travel_cap_counts_commanded_travel`.
  Old core: both fail. New: encoders stuck, WHEEL_VELOCITY 200 mm/s: WHEEL_BUS after 315 ms, 32 mm
  moved. Encoders 20 % low: the run ends at 999.1 mm (cap 1,000 mm).
- **Not done:** the 50 mm/s and 200 ms figures need real hub motors (lag, slip). A false trip stops
  the robot; a bench run must confirm.

### P-05 (major) A USB write could block the loop for 500 ms

- **Changed:** new `core/include/risha/tx_pump.h`: writes whole frames only while the USB buffer has
  room for the next one (`Controller::tx_peek`), never waits, and reports link loss after 100 ms with
  no room (Q11). `targets/rp2350/main.cpp` uses it with `tud_cdc_write_available()` and
  `stdio_put_string`; on loss it calls `transport_closed()`, which takes the brain-lost path (sit).
  The old `putchar_raw` loop and `stdio_flush()` are gone. The build sets
  `PICO_STDIO_USB_STDOUT_TIMEOUT_US=0` and `main.cpp` stops with `#error` otherwise.
- **Proof:** the old chip loop (`$F/old/firmware/targets/rp2350/main.cpp` lines 39-42) is
  `for (...) putchar_raw(f[i]); ... stdio_flush();`; the new one has neither (grep). Tests with the
  same pump code against a simulated port: `fix_p05_tx_pump_whole_frames_and_full_buffer_is_link_loss`
  (port stops reading: buffer full 40 ms later, link loss exactly 100 ms after that, 69 frames all
  whole, 0 bad, seated 815 ms later) and `fix_p05_slow_reader_drops_telemetry_not_the_link`
  (4 bytes/ms reader: 166 frames written, 44 telemetry frames dropped, link kept). These two pass on
  the old core because the pump is new code; the old code had no pump to test.
- **Not done:** the chip's real USB stack was not run. Whether `tud_cdc_write_available()` behaves as
  assumed under a hung host needs the bench.

### P-06 (major) Driving back towards a seen edge or obstacle was untested

- **Changed:** tests only: `fix_p06_cliff_bow_blocks_forward_after_standing_again`,
  `fix_p06_bumper_blocks_forward`, `fix_p06_cliff_stern_blocks_reverse_and_turns`.
- **Proof:** the review's 4 edits (CLIFF_BOW, BUMPER, CLIFF_STERN on reverse, on turns), each of which
  survived 111/111 before, are now each caught.

### P-07 (major) The cliff back-off was untested

- **Changed:** tests (4), plus the revision C hook Q5: `BuildConfig::backoff_mm` gives the most the
  back-off may reverse in sit, stand and tall (default 20 mm in each, never above
  `cliff_backoff_mm`; 0 turns it off; a posture in between takes the smaller). The back-off now uses
  the reverse cap in force (see P-17).
- **Proof:** bow edge at 150 mm/s: reversed 20.1 mm at up to 50 mm/s. Floor again when the back-off
  starts: 0.1 mm. Other row triggers: 0.2 mm. Allowance 10 mm standing, 0 mm tall: 10.1 mm and
  0.0 mm. Edits caught: no back-off, 3 times as far, wrong direction, ignore floor again, ignore the
  other row, per-pose allowance ignored (6 of 6). `fix_p07_backoff_limit_by_posture` fails on the old
  core (no per-pose allowance).
- **Not done:** the revision C rule itself (allowed or not per pose, speed, distance) is for the spec
  (Q5). Reversing near an edge is one of the revision C body faults, not re-reported here.

### P-08 (major) Further safety rules with no guarding test

- **Changed:** 16 tests, one or more per row of the review's table.
- **Proof:** every row's edit is now caught (`$F/mut/final.txt`): C6, C7, C8 TILT, C8 BACK_TOUCH, C8
  BATTERY_LOW on wheels, C8 ON_PAD on wheels and on stand, C8 HELD on JOINT_MOVE, DEV_HIP_MOVE blocks,
  C9 knock only seated, C12 reach, C12 freshness, R5 forward and reverse, R6 velocity-run acceleration
  doubled, R13 roll, R14, R17 neck to rest, R23 hub silent, R23 grace raised to 5,000 ms, 13.1 hips
  wait for the wheels, 8.7 press 10 deg past contact, 8.2 HALT keeps the lease: 23 edits, 23 caught.
  Figures: SLOW 125 mm/s forward, 25 mm/s reverse; velocity run 0 to 200 mm/s in 360 ms, at most
  3 mm/s per tick; hub silent: WHEEL_BUS after 55 ms; hip silent from 300 ms after power-up:
  SERVO_BUS 555 ms after MOTOR_ENABLE; reflex sit: wheels at rest 180 ms, hips start 195 ms; knock:
  command 68.00 deg at contact, highest 71.00 deg.
- **Not done:** the row "MOTOR_ENABLE only for Glide" in the output guard has no edit run, because
  check C5 refuses first (as the review says); the per-tick checker covers the outputs.

### P-11 (major) The knock's reach tolerance was unchecked

- **Changed:** `hal_sim/sim_hal.cpp` now models the reach error (`reach_err_mm`; it was always 0).
  Test `fix_p11_knock_refused_beyond_reach_tolerance`: refused at 11 mm, admitted at 10 mm.
- **Proof:** edit "remove the C12 reach check": caught. Edit "simulator reach error back to 0":
  caught. The test passes on the old core because the old core had the check; the old simulator
  could not exercise it.
- **Not done:** the 10 mm tolerance is a spec figure; revision C should tighten it (Q7). Not changed.

### P-12 (major) Wrong figures in VERIFICATION.md, README.md, SAFETY_CASE.md

- **Changed:** new `tools/make_figures.py` runs ctest and every test program and writes their figure
  lines into a marked block of VERIFICATION.md; `--check` compares (wall-clock lines excluded).
  VERIFICATION.md, README.md, SPEC_ISSUES.md and SAFETY_CASE.md rewritten from this run: 149 tests;
  turning 64.5 deg/s, SLOW 31.8 deg/s (cap 32.5); 0 to 200 mm/s 335 ms; the INTERNAL claim corrected
  (P-01); the hip and hub-motor 500 ms grace documented as SPEC_ISSUES B-16 (and Q12) and tested;
  1,395 ms no longer called the worst case (15 ms loop: 1,440 ms; turning: P-03); the `test_safety`
  comment fixed (88.2 mm, not 90.1). The SLOW turning test used to allow 1.5 deg/s over its cap; it
  now allows none (a tightening).
- **Proof:** `make_figures.py --build $F/rel` wrote 101 figure lines; `--check` says "figures match".
  With "64.5 deg/s" changed back to "65.3 deg/s" in a copy, `--check` prints the differing line and
  exits 1.
- **Not done:** prose outside the generated block is still written by hand; `--check` guards only the
  block.

### P-13 (minor) TALL while driving started the hips at once

- **Changed:** `motion.cpp` posture phase `kPhPower`: while the wheels move, brake (planned stop) and
  wait; the hips start only at rest (Q6).
- **Proof:** `fix_p13_tall_while_driving_hips_wait_for_rest`: wheels at rest 225 ms, hips start
  230 ms. Old core: fails (review: hips started 5 ms after TALL at 244 mm/s). Edit "do not wait":
  caught.

### P-14 (minor) Sensor faults the controller could not see

- **Changed:** cliff staleness (Q4): a sensor whose reading number has not changed for 20 ms counts as
  not answering; R23 raises CLIFF_SENSOR; clearing it needs fresh readings. On the chip, cliff readings
  are numbered only when the read succeeded (`rp2350_hal.cpp`). Brown-out: `main.cpp` reads
  `powman_hw->chip_reset & POWMAN_CHIP_RESET_HAD_BOR_BITS` and reports BROWN_OUT.
- **Proof:** `fix_p14_cliff_sensor_stale_reading_faults`: CLIFF_SENSOR after 65 ms. Old core: fails.
  Edit "no staleness": caught. The brown-out code compiles into the chip image (build exit 0).
- **Not done:** (1) depth-against-cliff plausibility: not added. With the depth sensor a stub on the
  chip it cannot be tested, and a simple rule would trip near edges. (2) A SIM_INPUT stall or stale
  bit needs a protocol change: proposal Q9. (3) A sensor that keeps returning a latched value still
  gets new numbers on the chip; the driver should use the sensor's new-sample flag (no datasheet
  here). (4) Brown-out was not triggered on hardware.

### P-15 (minor) Test-only handlers in the chip image

- **Changed:** `controller.cpp`: the SIM_INPUT and DEV_HIP_MOVE handlers are compiled only with
  `RISHA_WITH_SIM_INPUT` / `RISHA_WITH_DEV_HIP` (host build: both on; chip: off unless
  `-DRISHA_DEV_BUILD=ON`). Without them the ids are refused ERR_DEV_ONLY before parsing. New
  `targets/rp2350/check_image.cmake` runs after linking and fails the build if the image holds
  `unpack(..., SimInput&)` or, outside a DEV build, `Controller::start_dev_hip`.
- **Proof:** on the image built from the old sources (`$F/rp-old`) the check fails and lists both
  symbols (with the 8 S2 symbols). On the new image it passes. The DEV image (`$F/rp-dev`) contains
  `start_dev_hip` and passes only as a DEV image; checked as a release image it fails. While doing
  this I found the check's own pattern for SimInput could match across lines; fixed to stay on one
  line, and re-run with the results above.
- **Not done:** the brain refusing a HELLO_ACK that reports DEV_BUILD belongs to the brain package.

### P-16 (minor) The chip build did not regenerate on a spec change

- **Changed:** `targets/rp2350/CMakeLists.txt` header generation DEPENDS now lists
  `design/spec.json` and `vectors.json`.
- **Proof:** in a scratch copy (`$F/p16`, its own `design/spec.json`; the real one was not touched),
  touching spec.json and running make printed "Generating message and limit headers from the
  protocol package". The old build (`$F/rp-old`) after the same touch regenerated nothing.

### P-17 (minor) The output guard allowed table speeds whatever the state

- **Changed:** `output_guard` clamps to `wheel_v_cap_rev()`, `wheel_v_cap_fwd()` and the turning cap
  in force (thermal step, floor confirmation). The back-off uses the reverse cap in force.
- **Proof:** `fix_p17_backoff_at_thermal_slow_within_reverse_cap`: back-off 20.0 mm at up to 25 mm/s
  (cap in force 25). Old core: fails. Edits that put both layers back to table values (guard and
  back-off speed; guard and velocity-run turning rate): caught. Edits to one layer alone: survive,
  because the other layer still holds the limit and the outputs never exceed it (2 survivors,
  reported as such).

### P-18 (minor) The stop-button sense fails towards "not pressed"

- **Changed:** `pin_map.h`, `rp2350_hal.cpp`, `targets/rp2350/CMakeLists.txt`: option
  `RISHA_STOP_SENSE_NC` (default OFF, today's wiring). ON reads a normally-closed contact, so a broken
  wire reads as pressed; the latch interrupt uses the rising edge. Proposal Q8; hazard added to
  SAFETY_CASE (row 28, known risk 10).
- **Proof:** both images build and pass the image check; the binaries differ, and the stop interrupt
  tests bit 3 (rising) instead of bit 2 (falling) in the disassembly (`lsls r3, r1, #28` vs `#29`).
- **Not done:** no run-time test (no hardware, and the host has no such pin). The default stays
  normally open until the hardware changes; until then a broken sense wire is still not noticed.

### P-19 (minor) The decoder fuzz never reached the checks after the CRC

- **Changed:** `test_fuzz.cpp`: new `fuzz_decoder_valid_crc_1M_frames` (seed 0x5EED0003). Every frame
  has a valid CRC; each verdict is compared with an oracle written from PROTOCOL.md 3.5.
- **Proof:** 1,000,000 frames: accepted 247,740, unknown id 295,456, wrong direction 242,720, bad
  length 214,084, 0 wrong verdicts (review: 0 / 0 / 0 or 1). Planted decoder faults (length check off
  by one; minimum length ignored): the new test fails both; the old `fuzz_decoder_1M_frames` passes
  both.

### S2 (blocker) The safety chip could be reflashed from Linux

- **Changed:** `targets/rp2350/CMakeLists.txt` sets `PICO_STDIO_USB_ENABLE_RESET_VIA_BAUD_RATE=0`
  and `..._VIA_VENDOR_INTERFACE=0`; `main.cpp` stops with `#error` if either is set; the image check
  fails on `resetd_*`, `rom_reset_usb_boot*` and `tud_cdc_line_coding_cb`. SAFETY_CASE row 35 and
  known risk 9 now state the reflash hazard and what is still open.
- **Proof:** old image: the check lists `_resetd_driver`, 5 `resetd_*` functions,
  `rom_reset_usb_boot_extra`, `tud_cdc_line_coding_cb` and exits 1. New image: "check_image: no USB
  reset path, no test-only handler". Planted fault: with the baud-rate define set back to 1 in a
  scratch copy, the build stops at `main.cpp:18: error: #error "USB reset-to-BOOTSEL must be disabled
  in the spine image (review S2)"`.
- **Not done:** signed boot and a firmware-update procedure are spec questions (Q10). Anyone with the
  BOOTSEL button and a USB cable can still load any image. Not run on hardware.

## Other changes made on the way

- `test_safety.cpp` comment: 88.2 mm, not 90.1.
- `safety.cpp` R23 comment names B-16, Q12 and the test that guards the grace.
- `hal_sim` can now inject: slow hips, wrong encoders, a stale cliff sensor, frozen depth frames, a
  knock reach error, a blocked N1. Cliff and depth samples are also taken when the tick period skips
  a 10 ms boundary.

## Timing and load

Wall-clock measurements, each 3 times, with `uptime`:

- `Controller::tick()` on this PC (soak): new mean 1.43 / 1.55 / 1.46 us; old 1.46 / 1.46 / 1.51 us
  (load average 2.1 to 2.2). No measurable change.
- Brain lost over TCP, 3 runs of 20: min 1,400.2 to 1,400.5 ms, median 1,400.8 to 1,401.0 ms, max
  1,404.9 to 1,405.0 ms (load average 1.1).
- Scenarios `--repeat 3`: 63 of 63 (load average 1.0 to 1.3).

The figures from simulated time (all of `test_fixes`) do not depend on load.

## Depends on the revision C body faults (not re-reported)

- The back-off per pose (Q5) is the firmware side of "reversing near an edge"; its figures wait for
  revision C.
- The H2 range narrowing affects the knock and preen poses (P-10, not in this task); the knock reach
  tolerance (Q7) is the firmware side of the 8 to 10 mm knock.

## Not fixed in this task

None of the 17 findings is left without a change. The parts left open are listed under each finding
("Not done") and in the StructuredOutput `notDone`.
