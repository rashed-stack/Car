# Review P: protocol and firmware (revision B, protocol 2.0)

Reviewer's private copy: `/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/review-mind/pf/robot`
(called `$PF` below). Tools and raw outputs: `.../scratchpad/review-mind/tools/` (`mut.py`, `pmut.py`,
`protomut.py`, `mutlist.sh`, `mutlist2.sh`, `mut_results1.txt`, `mut_results2.txt`). Probe tests written for this
review: `$PF/firmware/tests/test_review.cpp` (plus two review-only switches in `$PF/firmware/hal_sim/sim_hal.*`:
`review_hip_rate_cdps`, a hip servo that follows at most a given rate, and `review_wheel_meas_zero`, wheel encoders
stuck at 0). Nothing was run on hardware. No real-model runs: spend USD 0.00.

## For the founder, in short

The builders' numbers reproduce: 111 of 111 firmware tests and 258 of 258 protocol tests pass, the fuzz and the
one-hour soak find no output outside a limit, and brain-lost from tall at 250 mm/s takes 1,395 ms in simulation.
The protocol package is in good shape. The firmware has one serious design flaw and several untested safety rules:

- **The safety controller assumes every control step lasts exactly 5 ms.** The builder's own estimate for the real
  chip is about 6.5 ms. With steps of 6, 7 or 10 ms the robot never finishes sitting down when the brain is lost: 30
  seconds later it is still standing with its motors on. Joint moves stop short, and at 10 ms the stopping distance
  doubles. No fault is raised until a step takes more than 15 ms.
- If a hip servo is slow or blocked, the controller switches the motors off anyway, with the hips still raised (31.8
  degrees instead of -10.1). The robot reports "seated" when it is not.
- When the robot turns while driving, brain-lost takes 1,440 ms, not 1,395 ms: the margin to the 1.5 s limit is 60
  ms, not 105 ms.
- A stuck wheel encoder lets a "1 metre at most" drive go on without limit (2 m in a 10 s test).
- 30 rule-breaking edits to the firmware go unnoticed by its test suite, including the rule that stops the robot
  from driving forward again after it has seen a desk edge, and the whole cliff back-off.

## Headline numbers reproduced (commands run in this session)

| Check | Command | Result | Builders said |
|---|---|---|---|
| Firmware suite, detectors on | `cmake -S $PF/firmware -B build/asan && make -j3 && ctest -j3` | 111/111 passed, 5.7 s | 108/108 (VERIFICATION 0, README); 111 in the integration note |
| Fuzz (detectors on), builders' seeds | `build/asan/tests/test_fuzz` | 1,000,010 frames, 0 output violations, states 0xfe | same |
| Fuzz, three new seeds (0xA11CE, 0xB0B0, 0xC0FFEE) | `FUZZ_SEED=... nice -n 10 test_fuzz` (seed made selectable in the private copy) | 0 violations, no memory error | not run |
| Soak, detectors on | `build/asan/tests/test_soak` | 0 violations, 15.8 m travelled | 15.9 m |
| Protocol suite | `python3 -m pytest tests -q` | 258 passed | 258 |
| Generators up to date | `gen_limits.py --check` etc. | up to date | up to date |
| Brain lost, tall, 250 mm/s | `test_revb revb_brain_lost_from_tall_250_20_runs` | 1,395 ms every run | 1,395 ms |
| Boundary sweep (new) | `test_review review_boundary_sweep_all_states` (ASan) | 1,180 frames: every field at min, max, min-1, max+1 and the type's ends, in 4 states; every out-of-range value refused with ERR_RANGE; 0 output violations | not run |

Load during runs: `uptime` load average 2.5 to 7.5 on 4 cores (background CAD jobs). All timing results below are in
simulated time, so the load does not affect them.

## Findings

### P-01 (firmware, blocker) The control loop assumes every tick is exactly 5 ms; on a slower tick the brain-lost sit never finishes

**Statement.** `core/src/motion.cpp` uses a fixed `kDt = kTickMs / 1000` (5 ms) for every per-tick step: joint rate
limit (`step = cap * kDt`), wheel ramps (`accel * kDt`), the output guard's brake step, odometry and the travel cap
(`v * kDt`). Segment timing, however, uses the real clock (`now_ - seg_t0_`). When a tick takes longer than 5 ms the
segment "ends" on the clock before the rate-limited command has arrived, `seg_active_` goes false, and the joint
stays where it is. The reflex sit then waits for `hips_at(sit)` for ever. The overrun fault INTERNAL fires only when
the gap between two ticks exceeds 15 ms (`t - now_ > 3u * kTickMs`), and the chip loop (`targets/rp2350/main.cpp`,
`sleep_until`) simply runs late when a tick overruns. The builder estimates about 6.5 ms per tick on the chip
(VERIFICATION 7, SAFETY_CASE known risk 2) and states that the spine "will latch fault INTERNAL for late ticks"; that
is false for ticks of 5 to 15 ms.

Measured (simulated time, `tickP` in `test_review.cpp` advances the clock by P ms per tick):

| Tick | Brain lost from tall at 250 mm/s | JOINT_MOVE H1 0 to 90 deg | STOP from 250 mm/s | WHEEL_MOVE 300 mm | INTERNAL fault |
|---|---|---|---|---|---|
| 5 ms | seated, motors off, 1,395 ms | 90.0 deg | at rest 130 ms, 16.2 mm | 300.4 mm | no |
| 6 ms | **never: 30 s later standing, MOTOR_ENABLE high, hips stuck at -3.0 deg** | 75.0 deg | - | - | no |
| 7 ms | **never: hips stuck at 1.9 deg** | 64.5 deg | (200 mm/s) 154 ms, 15.1 mm | 382.3 mm | no |
| 10 ms | **never: hips stuck at 11.4 deg** | 45.0 deg | 260 ms, **32.5 mm** | 367.7 mm | no |
| 15 ms | - | - | 390 ms, 48.8 mm | - | no |
| 16 ms | - | - | - | - | yes |

For a person: if the real chip runs at the speed the builder expects, a robot whose brain crashes stays standing
with its motors powered instead of sitting down, and it stops in twice the distance at a desk edge.

**Reproduce.** `cd $PF/firmware && cmake -S . -B ../../build/rel -DRISHA_SANITIZE=OFF -DCMAKE_BUILD_TYPE=Release &&
make -C ../../build/rel -j3 && ../../build/rel/tests/test_review review_slow_tick_sit_never_finishes` prints
`tick  6 ms, 30 s after brain loss: state 1 posture 4 MOTOR_ENABLE 1 hip cmd -3.0 deg ...`; also
`review_slow_tick_joint_move_short`, `review_stop_distance_and_overrun_by_tick_period`,
`review_wheel_move_distance_by_tick_period`, `review_brain_lost_arc_and_tick_period`.

**Fix.** Compute dt from the measured time since the last tick (clamped to a sane maximum) for every rate limit,
ramp and integral; or make segments advance by ticks, not by clock. When a segment ends, set the command to the
segment end only through the rate limit and keep the segment active until the command arrives. Lower the INTERNAL
threshold to a tick over, say, 6 ms persisting for N ticks. Add the tick-period sweep above as a permanent test.
Measure the worst tick on the chip before any bench run.

### P-02 (firmware, major) "Seated" is decided from the command, not from the measured hips; a slow or blocked hip servo is powered off while raised

**Statement.** `step_reflex_sit` phase 3 waits for `hips_at(sit)`, which compares the *commanded* hip angle `cmd_`
with the sit angle. 200 ms later MOTOR_ENABLE goes low, and `compute_posture` reports SIT whenever MOTOR_ENABLE is
low. Nothing compares the measured hip position with the target. With a hip servo that follows at most 30, 20, 5 or 1
deg/s, motors go off with the measured hips at -1.8, 9.8, 27.2 and 31.8 deg (sit is -10.1 deg) and the brain-lost time
still reads 1,395 ms. The body then drops on unpowered arms, and the reported posture is false. No fault is raised,
because R4 (stall) needs the load at its cap.

**Reproduce.** `build/rel/tests/test_review review_brain_lost_slow_hip_servo` prints for example
`at MOTOR_ENABLE low: hip command -10.1 deg, measured hip 31.8 deg (sit is -10.1)` and `last heartbeat to seated 1395 ms`.

**Fix.** Require the measured hips within `hip_pose_tolerance_cdeg` of the sit angle (both servos answering) before
starting the 200 ms hold; if they do not arrive within a deadline (for example the planned time plus 300 ms) raise a
fault and keep torque at the retract cap rather than cutting power with the body raised. Report posture from the
measured hips. Add a test with a lagging hip.

### P-03 (design, major) The brain-lost worst case ignores turning: 1,440 ms, not 1,395 ms

**Statement.** The spec budget `sit_budget_ms` and PROTOCOL.md 11.1 take the worst case as straight driving at
250 mm/s (braking 125 ms). Driving an arc at 250 mm/s and 65 deg/s puts the outer wheel at 331 mm/s; braking the wheels
at 2,000 mm/s2 then takes about 166 ms. Measured: 1,440 ms from the last heartbeat to seated and motors off (10 runs,
moment of loss moved across ticks), against 1,395 ms straight. The margin to 1,500 ms is 60 ms, not 105 ms, before any
USB delay or servo lag. VERIFICATION 6 and SAFETY_CASE row 12 present 1,395 ms as the worst case.

**Reproduce.** `build/rel/tests/test_review review_brain_lost_arc_and_tick_period` prints
`brain lost, tall, 250 mm/s, yaw 6500 cdeg/s, tick 5 ms: min 1440 max 1440 ms (limit 1500)`.

**Fix.** Add the turning case to the spec budget (brake time = (v + yaw rim speed) / brake rate) and to the 20-run
test; consider capping speed plus rim speed in tall, or starting the hips during braking (VERIFICATION 6 option 1).

### P-04 (firmware, major) A stuck wheel encoder defeats the 1 m travel cap, with no fault

**Statement.** R7 counts the distance of a velocity run from the *measured* wheel speeds (`m.path += |v| * kDt`,
`step_wheels`). If the encoders read 0 while the wheels turn (stuck sensor, wrong hub frame, wrong scale), the run
never reaches 1,000 mm. Nothing compares commanded and measured wheel speed, and `wheel_ok` stays true. Measured: a
brain renewing 200 mm/s for 10 s drove 1,975 mm with no fault (cap 1,000 mm). WHEEL_MOVE is not affected (it
integrates the commanded profile).

**Reproduce.** `build/rel/tests/test_review review_encoder_stuck_travel_cap` prints
`encoders stuck at 0, WHEEL_VELOCITY 200 mm/s for 10 s: plant travelled 1975 mm (travel cap 1000 mm); faults 0x0`.

**Fix.** Count R7 from the larger of commanded and measured travel; raise WHEEL_BUS (or a new fault) when measured
speed stays far from commanded speed for, say, 200 ms while torque is on. Add the test.

### P-05 (firmware, major) A USB write can block for 500 ms inside the 5 ms loop, under a 50 ms watchdog

**Statement.** The chip loop writes every frame with `putchar_raw` (stdio_usb). In pico-sdk 2.1.1
(`src/rp2_common/pico_stdio_usb/stdio_usb.c` lines 101-131, `PICO_STDIO_USB_STDOUT_TIMEOUT_US` default 500000),
a write blocks up to 500 ms while the host is connected but not reading (for example a Pi whose kernel has hung with
the port open). The 50 ms watchdog then resets the chip in the middle of a drive. After the reset every output is off:
the robot gets no controlled brake or reflex sit; the hub motors and hips lose power at once. Not run (needs the
chip); found by reading the code and the SDK source.

**Reproduce.** `grep -n 'putchar_raw\|watchdog_enable' $PF/firmware/targets/rp2350/main.cpp`;
`sed -n 101,131p .../scratchpad/firmware-build/pico-sdk/src/rp2_common/pico_stdio_usb/stdio_usb.c`.

**Fix.** Write to the USB endpoint without blocking (check `tud_cdc_write_available`, drop telemetry when full) or set
`PICO_STDIO_USB_STDOUT_TIMEOUT_US` to 0; treat a full transmit buffer for 100 ms as link loss (R17). Bench test: stop
reading the port while driving.

### P-06 (firmware, major) The rules that stop the robot driving back towards a seen edge or obstacle are not tested

**Statement.** Removing each of these checks from `handle_command` (C8) leaves all 111 tests passing:
CLIFF_BOW blocks forward drive; BUMPER blocks forward drive; CLIFF_STERN blocks reverse; CLIFF_STERN blocks turns.
After a cliff reflex the robot sits; POSTURE STAND is not blocked by CLIFF_BOW, and R10 fires only on the rising edge
of the row bit, so with the forward block gone nothing would stop a brain from standing and driving off the desk. The
existing test `cliff_bow_stops_backs_off_and_sits` checks the forward refusal while the robot is still seated, so C9
(posture) refuses it first.

**Reproduce.** `python3 tools/mut.py pf/mut C8-cliffbow firmware/core/src/controller.cpp 'if (fwd) req.block |=
B(inhibit::CLIFF_BOW) | B(inhibit::BUMPER);' 'if (fwd) req.block |= B(inhibit::BUMPER);'` prints `SURVIVED`
(results in `mut_results1.txt` and `mut_results2.txt`, rows C8-cliffbow-blocks-fwd, C8-bumper-blocks-fwd,
C8-cliffstern-blocks-rev, C8-cliffstern-blocks-turn).

**Fix.** Tests that stand the robot with the row bit still set and then try forward, reverse and turning commands,
expecting ERR_INHIBIT with the right detail.

### P-07 (firmware, major) The cliff back-off is not tested at all, and it is the reversing-at-an-edge manoeuvre revision C questions

**Statement.** Removing the back-off (`start_reflex_sit(false, 0)` instead of `(dir != 0, dir)`), tripling its 20 mm
limit, ignoring "stop when the other row triggers" or ignoring "stop when the row reads floor again": every one
survives the suite. The test named `cliff_bow_stops_backs_off_and_sits` never checks that a back-off happened or how
far. The back-off reverses toward the stern at the edge in every pose, including tall and at glancing angles, which
is exactly the case the body review found unsafe (revision C). Nothing in the firmware can gate it by pose.

**Reproduce.** Rows R10-no-backoff, R10-backoff-x3, R10-backoff-ignore-other, R10-backoff-ignore-floor in
`mut_results1.txt`/`mut_results2.txt`: `SURVIVED`.

**Fix.** Test the back-off distance (at most 20 mm on the plant), its direction, and both early stops. For revision
C, add a limit-table switch to disable or limit the back-off by pose (see "Revision C hooks").

### P-08 (firmware, major) Further safety rules with no test that fails when the rule is removed

Each edit below leaves all 111 tests passing (`mut_results1.txt`, `mut_results2.txt`):

| Rule | Edit that survived |
|---|---|
| C6 no motion while a fault is latched | check removed (other checks happen to refuse most commands) |
| C7 LEASE only in READY, MOVING, DOCKED | check removed |
| C8 TILT and BACK_TOUCH block stand and drive | each bit removed from the block list |
| C8 BATTERY_LOW and ON_PAD block WHEEL_* (without the flags); ON_PAD blocks STAND | each removed |
| C8 HELD blocks JOINT_MOVE; DEV_HIP_MOVE blocks | removed |
| C9 KNOCK only when seated | removed |
| C12 knock surface within 10 mm of reach; depth frame fresh | each removed |
| R5 thermal SLOW halves forward and reverse wheel speed | each removed |
| R6 acceleration cap of a WHEEL_VELOCITY run | doubled (only WHEEL_MOVE's ramp is tested) |
| R13 tilt by roll | roll ignored |
| R14 no joint driven while HELD | removed |
| R17 neck and head to rest on link loss | removed |
| R23 hub motor silent gives WHEEL_BUS | removed |
| R23 grace for hips and hub motors | 500 ms raised to 5,000 ms |
| 13.1 wheels stop before the hips move | hips start at once |
| 8.7 knock press at most 3 deg past contact | 10 deg past contact |
| 8.2 HALT revokes the lease | removed |
| Output guard: MOTOR_ENABLE only for Glide | removed (C5 refuses first) |

**Fix.** One test per row that fails when the rule is removed; re-run the mutation lists to confirm.

### P-09 (cross, major) The limit checksum does not cover several safety figures, and the simulator shares them with the controller

**Statement.** `limits_crc32` covers JOINT_LIMITS x 8, MOTION_LIMITS and SAFETY_LIMITS (308 bytes). Not covered: the
whole `reflex` block (`motor_enable_off_after_sit_ms`, `servo_silent_fault_ms`, `pickup_accel_mg`,
`neck_soft_torque_permille`, `tilt_clear_ms`, `held_clear_ms`, `hip_pose_tolerance_cdeg`, thermal hysteresis, battery
persistence), the `link` block, the hip pose angles (sit, stand, tall), the body-pitch references for tilt and slope,
wheel radius, track and swing-arm length. A brain checking the checksum cannot see a change in any of them. Changing
these in `limits.json` and rebuilding: body pitch for tall 12.76 to 0 deg, wheel radius 36 to 72 mm, pick-up
threshold 0.5 to 0.05 g, tilt clear 1,000 to 0 ms, answer deadline 20 to 200 ms: all 111 tests still pass. The body
pitch survives because `hal_sim/sim_hal.cpp` computes the simulated IMU pitch from the same `k_body_pitch_*`
constants the controller compares against, so the test cannot fail. The wheel radius is used only by the chip's rpm
conversion, which has no test: doubling it would double the real speed for the same command.

On the positive side: every planted change to a value inside the 308 bytes, by hand in `limits.json` or in
`gen_limits.py`, was caught (9 of 9 hand edits by the pinned checksum `0xCC2DDD83` in `test_link`/`test_vectors`; 12 of
12 generator edits by pytest or a generator stop).

**Reproduce.** `python3 tools/mut.py pf/mut U2 protocol/limits.json '"tall": 1276' '"tall": 0'` prints `SURVIVED`;
likewise U3 (`"wheel_radius_um": 36000` to 72000), U6, U10, U14.

**Fix.** Extend the checksum (or a second one) to every value the spine acts on, and report them in a read-back
message. In the simulator, model the plant pitch from geometry (or a fixed independent table), not from the
controller's reference. Add a chip-side test of the mm/s-to-rpm conversion.

### P-10 (design, major) Spine-owned preen and knock poses, and the envelope, depend on the H2 range that revision C narrows

**Statement.** `limits.json` safety: `env_h2_min_cdeg` -2800 and `env_h2_max_base_cdeg` 3300 (H2 -28 to +33 deg);
`pose_preen_left/right_cdeg` H2 = -2800 (-28 deg), `pose_knock_cdeg` H2 = 3200 (+32 deg), `pose_tuck_cdeg` H2 = -2000
(-20 deg, on the edge). The body review found H2 collision-free only from -20 to +22.5 deg. Preen and knock therefore
drive the head into the body; the envelope lets the brain do the same with JOINT_MOVE. The firmware's build-time spec
check (`spec_checks` in `tools/gen_headers.py`) does not include the H2 figures, and the tests pin the checksum
`0xCC2DDD83`, so the revision C change will need test updates.

**Reproduce.** `python3 -c "import json;s=json.load(open('$PF/protocol/limits.json'))['safety'];print(s['env_h2_min_cdeg'],
s['env_h2_max_base_cdeg'],s['pose_preen_left_cdeg'],s['pose_knock_cdeg'],s['pose_tuck_cdeg'])"`.

**Fix.** Revision C: move the H2 envelope to -20 to +22.5 deg, re-pose preen and knock inside it (or re-check their
paths in CAD), add the H2 figures to `spec_checks`.

### P-11 (firmware, major) The knock's 10 mm reach tolerance is unchecked in every test, and that is the error revision C says hits too hard

**Statement.** C12 accepts a knock when the depth sensor's surface is within `knock_reach_tolerance_mm` = 10 mm of
the knock pose's reach. The host build sets the reach error to 0 always (`sim_hal.cpp`: `surface_reach_err_mm = ... 0`),
and removing the reach check survives the suite (row C12-knock-reach). The body review found that a surface 8 to 10 mm
higher than estimated is hit too hard: this tolerance admits exactly that case. The 3 deg press-past-contact limit is
also untested (P-08).

**Fix.** Model reach error in the simulator and test refusal at 11 mm; revision C must tighten the tolerance or the
approach.

### P-12 (firmware, major) Figures and claims in VERIFICATION.md, README.md and SAFETY_CASE.md do not match this build

- Test count: "108 of 108" (VERIFICATION 0 and 1, README) but `ctest` runs 111.
- "top turning rate 65.3 deg/s" (VERIFICATION 1, SAFETY_CASE row 3): now 64.5 deg/s.
- "SLOW step: top turning rate 32.6 deg/s (cap 32.5)": a figure *above* its cap reported as a pass; now 31.8.
- "0 -> 200 mm/s took 320 ms": now 335 ms.
- "the spine will latch fault INTERNAL for late ticks": only above 15 ms (P-01).
- "no grace" for silent servos (SPEC_ISSUES B-11, the code comment): the hips and hub motors still have a 500 ms grace
  after MOTOR_ENABLE (`safety.cpp` R23 loop, `now_ - me_on_since_ > 500`), untested (P-08).
- "1,395 ms ... worst case" (P-03).
- `test_safety.cpp` comment "not at tall (90.1)": now 88.2 mm.

**Reproduce.** `build/asan/tests/test_revb 2>&1 | grep turning`; `build/asan/tests/test_safety 2>&1 | grep '0 -> 200'`;
`ctest -N | tail -1`.

**Fix.** Generate the summary tables from the test output instead of copying them.

### P-13 (firmware, minor) Standing up to TALL while driving starts the hips at once

POSTURE TALL sent at 250 mm/s is accepted; the hips start rising in the first tick with the body at 244 mm/s, and the
wheels reach rest 680 ms later. The protocol says the posture takes the wheels over but not whether the hips wait. With
revision C's concerns about the tall pose near edges, a test and a rule (hips wait for rest) are worth adding.
Reproduce: `build/rel/tests/test_review review_tall_while_moving`.

### P-14 (firmware, minor) Sensor faults the controller cannot see

A cliff sensor stuck at a "floor" reading, or whose sequence number stops advancing while `cliff_ok` stays true, is
never detected: `safety.cpp` keeps "the judgement of the last" reading for ever (line ~326), with no age limit.
On the chip `rp2350_hal.cpp` increments `cliff_seq_` on every read attempt whether or not it succeeded. Brown-out is
reported as POWER_ON. A stall cannot be injected over TCP (SIM_INPUT has no stall bit; the unit tests use
`inject_stall`). Fix: an age limit on cliff readings, a plausibility check against the depth sensor's bow zones, a
brown-out reset reason, a SIM_INPUT stall bit.

### P-15 (firmware, minor) Test-only handlers are compiled into the chip image

The chip image contains no TCP listener and no simulated hardware (`targets/rp2350/CMakeLists.txt` lists only
`main.cpp`, `rp2350_hal.cpp`, the drivers and the core; `arm-none-eabi-nm` on the builder's ELF shows only the
`kF_SIM_INPUT` descriptor). SIM_INPUT and DEV_HIP_MOVE are still handled by the core and refused at run time by
`cfg.host_build = false` and `RISHA_DEV_BUILD` 0. A DEV_BUILD image with the jumper fitted also skips C14 and the
brain-alive line. Fix: compile the handlers out of the chip build (`#if`), and make the HELLO_ACK DEV_BUILD flag a
refusal condition for the production brain.

### P-16 (firmware, minor) The chip build does not regenerate when the spec or vectors change

`targets/rp2350/CMakeLists.txt` line 25 DEPENDS lists `gen_headers.py`, `messages.json`, `limits.json` but not
`design/spec.json` (the host build lists it), so the `kSpec_*` cross-check does not re-run on a spec change.

### P-17 (firmware, minor) The output guard's last clamp allows 250 mm/s whatever the floor and thermal state

`output_guard` clamps body speed to `k_wheel_speed_fwd_confirmed_mm_s` (250) and reverse to 50, not to the cap in force
(200 without floor confirmation, halved at thermal SLOW). The motion layer applies those, but the last line of defence
is looser than the rule.

### P-18 (firmware, minor) The stop-button sense input fails towards "not pressed"

`STOP_SENSE` has a pull-up and is "low while pressed" (`pin_map.h`, `rp2350_hal.cpp`). A broken sense wire reads as
released, so the spine never latches STOP_BUTTON and power returns as soon as the button is released. The hardware
path still cuts power while pressed. Fix: a normally-closed sense contact, or a second sense line checked for
agreement; bench-test both.

### P-19 (firmware, minor) The decoder fuzz never reaches the checks after the CRC

In 1,000,000 fuzzed frames per run the decoder saw 0 unknown ids, 0 wrong directions and 0 or 1 bad lengths (all
three seeds), because random frames almost never pass CRC-16. Those checks are covered by the 21 error vectors only.
Fix: fuzz with a valid CRC recomputed after mutation.

## Rule table: rule, code, test, mutation result

Mutation results: each edit applied alone to a scratch copy (`pf/mut`), Release build, full `ctest` (111 tests).
CAUGHT = at least one test failed. "Equivalent" = another layer enforces the same rule, so removing this one changes
nothing observable (noted, not a finding unless stated).

### Command checks (PROTOCOL.md 7.3)

| Rule | Code | Catching test | Mutation |
|---|---|---|---|
| C1 BOOT answers only GET_STATUS | `handle_command` | test_link.boot_answers_only_get_status | CAUGHT |
| C2 needs link | `handle_command` | test_link.s2_check_order... | CAUGHT |
| C3 ranges; unmasked target must be 0 | `check_range`, `handle_command` | test_vectors.k5_range_vectors... | CAUGHT, CAUGHT |
| C4 DEV_HIP_MOVE, SIM_INPUT gates | `handle_command` | test_link.s17_dev_only_messages | CAUGHT, CAUGHT |
| C5 needs Glide (Wade never driven) | `handle_command` | revb_wade_recognised_never_driven | CAUGHT |
| C6 fault latched | `handle_command` | none | SURVIVED (P-08) |
| C7 LEASE state | `handle_command` | none | SURVIVED (P-08) |
| C8 all inhibits at once | `handle_command` | thermal_sit, battery_low, hatch, slope tests | CAUGHT |
| C8 SLOPE, HATCH, THERMAL_SIT, BATTERY_LOW (posture) | `kStandBlock` | slope/hatch/thermal/battery tests | CAUGHT each |
| C8 TILT, BACK_TOUCH, CLIFF_BOW, BUMPER, CLIFF_STERN (rev, turn), BATTERY_LOW and ON_PAD (wheels), ON_PAD (posture), HELD (JOINT_MOVE), DEV_HIP | `handle_command` | none | SURVIVED each (P-06, P-08) |
| C9 wheels need STAND/TALL | `handle_command` | test_link.s2 | CAUGHT |
| C9 KNOCK needs SIT | `handle_command` | none | SURVIVED (P-08) |
| C10 lease | `handle_command` | test_link.s2 | CAUGHT |
| C11 busy | `handle_command` | hello_while_up_is_a_restart | CAUGHT |
| C12 surface present, at least 150 mm | `handle_command` | revb_knock_refused_without_surface | CAUGHT |
| C12 reach within 10 mm; frame fresh | `handle_command` | none | SURVIVED (P-11, P-08) |
| C13 no neck gesture in emergency stop | `handle_command` | revb_no_neck_gesture_during_emergency_stop | CAUGHT |
| C14 envelope refusal; current point outside | `check_envelope_cmd` | k9_envelope_vectors, revb_preen... | CAUGHT, CAUGHT |
| Envelope arithmetic H2 low, N1+N2 sum | `envelope_violation` | k9_envelope_vectors | CAUGHT |
| Envelope guard every tick | `envelope_guard` | revb_envelope_guard_ends_joint_moves | CAUGHT |
| Version refusal 1.x vs 2.0 | HELLO in `handle_command` | test_link.s4_hello_ack_report_and_version | CAUGHT |

### Reflex table (PROTOCOL.md 13.2)

| Rule | Code | Catching test | Mutation |
|---|---|---|---|
| R1 soft range clamp (all three clamps removed) | `output_guard`, `step_joints`, `plan_joints` | none | SURVIVED; equivalent: `start_joint_move` clamps too, and the checker would flag an excess |
| R2 joint speed cap x1.2, x2 | `step_joints` | test_state_machine, test_soak (checker) | CAUGHT |
| R3 retract cap; neck soft while HELD; knock torque | `output_guard` | torque_caps_programmed; pickup_low_acceleration_holds; revb_knock_profile | CAUGHT each |
| R4 stall x10; stall off | `safety_step_early` | stall_goes_limp_and_latches | CAUGHT both |
| R5 SIT step; CUT step; SLOW joints; hysteresis | `safety_step` | thermal_* tests | CAUGHT each |
| R5 SLOW halves wheel speed (fwd, rev) | `wheel_v_cap_*` | none | SURVIVED (P-08) |
| R6 floor confirmation cap | `wheel_v_cap_fwd` | wheel_speed_* | CAUGHT |
| R6 reverse cap; output guard speed; brake step | motion layer, `output_guard` | none alone | SURVIVED alone; both layers together CAUGHT (wheel_reverse_capped) |
| R6 forward and yaw caps, both layers | motion + guard | wheel_speed_*, revb_yaw... | CAUGHT |
| R6 velocity-run acceleration x2 | `step_motion` WheelVel | none | SURVIVED (P-08) |
| R7 travel cap x2 | `step_motion` WheelVel | wheel_travel_cap_ends_velocity_run | CAUGHT (but see P-04) |
| R8 intent expiry | `safety_step` | intent_expiry_brakes and 4 more | CAUGHT |
| R9 lease expiry | `safety_step` | lease_expiry_ends_motion | CAUGHT |
| R10 trigger +10 mm; pose dependence; one reading; no sit; stern row | `safety_step`, `cliff_trigger_dmm` | cliff_* and revb_cliff_* | CAUGHT each |
| R10 back-off; distance; early stops | `step_reflex_sit` | none | SURVIVED each (P-07) |
| R11 no reading is a cliff | `safety_step` | cliff_no_reading_acts_as_cliff | CAUGHT |
| R12 bumper stops forward drive | `safety_step` | bumper_stops_forward_drive_without_sit | CAUGHT |
| R13 tilt; persistence x3 | `safety_step` | tilt_stops_and_sits | CAUGHT |
| R13 roll | `safety_step` | none | SURVIVED (P-08) |
| R14 low acceleration; wheel load; grip; wheels off | `safety_step_early`, `output_guard` | pickup_* | CAUGHT each |
| R14 no joint driven while HELD | `step_joints` | none | SURVIVED (P-08) |
| R15 back touch; R16 hatch | `safety_step` | hand_on_back_sits; hatch_open_sits | CAUGHT |
| R17 heartbeat timeout; x2; alive line; transport close; sit; lights | `tick`, `link_lost` | heartbeat_loss_*, brain_alive_*, transport_close_*, lights_follow_link | CAUGHT each |
| R17 neck to rest | `link_lost` | none | SURVIVED (P-08) |
| R17 heartbeat ignored while link down | `on_frame` | none | SURVIVED (minor: a heartbeat before HELLO would reset the timer) |
| R18 battery low; DOCK_APPROACH exemption | `safety_step` | battery_low_sits_and_dock_only | CAUGHT |
| R19 battery critical | `safety_step_early` | battery_critical_* | CAUGHT |
| R20 unknown body keeps MOTOR_ENABLE low (guard) | `output_guard` | none | SURVIVED; equivalent (`!glide` also blocks) |
| R21 stop button; clear needs release | `safety_step_early`, `clear_faults` | stop_button_cuts_power_until_cleared | CAUGHT |
| R21 rails off in `raise_fault` | `raise_fault` | none | SURVIVED; equivalent (`output_guard` blocks rails) |
| R22 idle sit | `safety_step` | idle_sits_after_20s | CAUGHT |
| R23 servo, IMU, cliff silent | `safety_step_early` | servo_silent_*, imu_and_cliff_sensor_silent_fault | CAUGHT each |
| R23 hub motor silent; hip/wheel grace | `safety_step_early` | none | SURVIVED (P-08, P-12) |
| R24 slope; roll part; clear at 6 deg; clear persistence; persistence x2; SLOPE blocks stand | `safety_step` | revb_slope_stops_and_sits_above_7_deg | CAUGHT each |

### Stops, sit, knock, floor, link, faults

| Rule | Code | Catching test | Mutation |
|---|---|---|---|
| Emergency stop is full brake from tick 1 | `stop_resource` | bumper_stops_forward_drive_without_sit | CAUGHT |
| Planned stop ramps over 0.2 s (ramp x3) | `step_wheels` | intent_expiry_brakes, lease_expiry..., revb_planned_stop... | CAUGHT |
| Planned kind chosen in `stop_resource` | `stop_resource` | none | SURVIVED; equivalent (`end_resources` brakes planned itself) |
| STOP sits | `handle_command` | wheel_brake_on_stop | CAUGHT |
| Reflex sit rate 45 deg/s (60 or 35) | `step_reflex_sit` | thermal_sit..., revb_reflex_sit..., brain_lost | CAUGHT |
| Wheels at rest before hips | `step_reflex_sit` | none | SURVIVED (P-08) |
| Motor off 200 ms after sit | `step_reflex_sit` | test_state_machine, revb_i2 | CAUGHT |
| Knock approach rate x3; approach 1 deg; missed tap; taps limit | `step_motion` Knock | revb_knock_* | CAUGHT each |
| Knock press 3 deg past contact; N1 73 deg cap | `step_motion` Knock | none | SURVIVED; the 73 deg cap is equivalent to the N1 soft range, the press limit is not (P-08) |
| Floor: two frames; age; bow agreement; 300 mm reach; tolerance x3 | `depth_step`, `depth_frame_flat` | revb_floor_confirmation_rule | CAUGHT each |
| INTERNAL on overrun | `tick` | loop_overrun_latches_internal_fault | CAUGHT (threshold too high: P-01) |
| Fault clears only when the cause has gone | `clear_faults` | 7 tests | CAUGHT |
| BODY_CHANGED; SELF_TEST | `safety_step_early`, `begin` | body_removed_..., self_test_failure_latches | CAUGHT |
| Duplicate window | `on_frame` | s3_duplicates_lease_and_wheel_move | CAUGHT |
| HALT revokes lease | `handle_command` | none | SURVIVED (P-08) |
| Identity CRC-32; Wade recognised | `parse_identity` | k10_identity_vectors (builders' mutation) | not repeated |

### Limit chain

| Stage | Plants | Result |
|---|---|---|
| `limits.json` values inside the 308-byte checksum, by hand | N1 torque, N1 max, tilt, lease, H2 envelope, knock torque, hip speed, motor-off delay, heartbeat (does not fit u8) | 9/9 caught (pinned checksum, readback vectors, rule tests) or build stops |
| `gen_limits.py` conversions, regenerated | tilt, stall, temp cut, heartbeat, soft margin, cliff drop, neck torque, lease, intent TTL, XL330 current, idle, motor-off | 12/12: pytest fails or generator stops; firmware also fails |
| `limits.json` values outside the checksum | tall/stand hip angle, track, neck soft torque, servo silent, hysteresis, held clear, hip tolerance, battery persistence, dup window | caught by rule tests |
| same | body pitch (tall), wheel radius, pick-up threshold, tilt clear, answer deadline | **SURVIVED** (P-09) |
| Protocol `ref_codec` | range check, enum check, WORLD_HOLD rule, H2 high coefficients, H1/H3/N2 ranges | 8/8 caught by pytest |

## Timing (task item 4)

- Budget 1,283 ms is counted from detection: brake 125 + hips 958 + 200 = 1,283. Measured 1,295 ms from detection
  (1,395 from the last heartbeat): the extra 12 ms is three 5 ms hand-over ticks between "wheels at rest" and the
  first hip step, less rounding. Over TCP the builders' 1,400 to 1,404.5 ms adds polling and scheduling.
- The 100 ms detection is measured from the last heartbeat *received*. Measuring from there is the right
  conservative point inside the spine; USB latency from the brain (up to the 20 ms answer budget) comes on top and is
  in no measurement.
- Turning adds about 45 ms (P-03); a slow hip servo hides lateness by cutting power early (P-02); ticks of 6 to 15 ms
  break the sit entirely (P-01).
- Watchdog: 50 ms hardware watchdog in `targets/rp2350/main.cpp`, fed once per loop. A reset turns every output off
  (`begin`: T0). It does not protect against 6 to 15 ms ticks (P-01) and can be tripped by a blocked USB write (P-05).

## Stop button and motor enable (task item 7)

Hardware (spec `stop_button`): the button opens MOTOR_ENABLE and both core rail gates with no firmware in the path.
Firmware: a second contact on GPIO 19 (pull-up, low = pressed) with a falling-edge interrupt latch; it raises
STOP_BUTTON, which turns MOTOR_ENABLE and both rails off until FAULT_CLEAR with the button released. MOTOR_ENABLE is
also pulled low in the undercarriage. The firmware assumes the sense contact works (P-18) and that the hardware cut
happens regardless. The interrupt latch is tested only in the simulated HAL.

## Revision C hooks (task item 9)

What exists: one reverse speed cap (`wheel_speed_rev_mm_s`, halved at thermal SLOW) with no dependence on pose; the
cliff back-off reverses up to 20 mm in every pose; speed caps depend only on floor confirmation and the thermal step;
the tilt and slope rules act only as reflexes (no speed derating by tilt); four cliff sensors in two rows are
hard-coded (arrays of 4, row masks 0x03/0x0C, `cliff_trigger_dmm` 2 rows x 3 poses, SIM_INPUT `cliff_mm[4]`, the STATE
message). What would have to be added: a per-pose reverse allowance (allowed or not, speed and distance) in the limit
table and SAFETY_LIMITS, checked in C8/C9 and in the back-off; a speed cap that is a function of measured pitch and
roll; a configurable number of cliff channels (protocol message fields, limits, the core loops and the HAL);
the H2 envelope and owned poses re-cut (P-10); a tighter knock reach rule (P-11).

## Not checked

- Anything on hardware; timing on the RP2350; the drivers against datasheets.
- The 21 protocol scenarios over TCP and the TCP brain-lost measurement were not re-run (the in-process tests that
  cover the same rules were).
- The identity-CRC and Wade mutations were not repeated (the builders report them caught).
- Lease expiry mid-knock, a STOP followed by commands in the same tick, and opposite turns were probed only partly
  (lease expiry mid-knock: the neck returned to rest, no fault; opposite turns are the integration team's cpp-4).
- The brain and integration packages.

## Re-check after machine restart (2026-12-04 01:42Z)

Re-ran in the private copy, load average 0.1 to 1.6: `ctest` on the detector build shows 121 tests, made of the
builders' 111 (all pass) and 10 review probes. 5 of the probes fail on purpose because they assert the rule the
firmware breaks: P-01 (sit never finishes at 6, 7 and 10 ms ticks; joint move and wheel move distances wrong), P-03
(1,440 ms turning against 1,395 ms straight, same in 3 repeats) and P-04 (1,975 mm against a 1,000 mm cap). The P-02
probe prints hips at 27.2 deg and 31.8 deg when motors go off. No background process left running. Spend USD 0.00.
