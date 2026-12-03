# Verification: Risha spine firmware, revision B (protocol 2.0)

Every number in this file was measured on 2026-12-03 in this container, during the revision B
update. Machine: Linux x86-64, 4 shared CPUs, g++ 13, CMake, Python 3, arm-none-eabi-gcc 13.2.1.
`$W` is the scratch directory
`/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/apply-work`.

**Nothing was run on hardware.** All of this is the control logic against a simulated robot.

## 0. Summary

| Check | Result |
|---|---|
| Full test suite, memory-error detectors on (ASan + UBSan) | 108 of 108 pass |
| Full test suite, fast build, no detectors | 108 of 108 pass |
| Compiler warnings (host and chip builds; warnings are errors in the core) | 0 |
| Fuzz run 1 and run 2: 1,000,000 random frames into the decoder, and 1,000,010 framed random commands into the controller | No crash, no memory error, 0 outputs outside a limit, both runs |
| One-hour simulated soak (720,000 ticks of 5 ms), with and without detectors | 0 outputs outside a limit at any tick |
| Protocol behaviour scenarios (21, from `protocol/vectors.json`), over TCP, 3 times each | 63 of 63 runs pass |
| End-to-end smoke test over TCP | passes |
| Rule-breaking edits (mutation check): 16 edits, each removes one revision B rule | 16 of 16 make a test fail |
| Brain lost, tall pose, top speed, 20 repeats: last heartbeat to seated with motors off | min 1,395 ms, median 1,395 ms, max 1,395 ms in simulation; over TCP min 1,400.0, median 1,400.7, max 1,404.5 ms. Limit 1,500 ms |
| Cross-compile for the real chip (RP2350, Pico 2 board) | builds, 0 warnings, 107,316 bytes |

## 1. Build and the full test suite

```
$ cmake -S robot/firmware -B $W/asan                                  # detectors on (default)
$ cmake --build $W/asan -j8 && (cd $W/asan && ctest -j8)
100% tests passed, 0 tests failed out of 108
Total Test time (real) =  22.23 sec

$ cmake -S robot/firmware -B $W/rel -DRISHA_SANITIZE=OFF -DCMAKE_BUILD_TYPE=Release
$ cmake --build $W/rel -j8 && (cd $W/rel && ctest -j8)
100% tests passed, 0 tests failed out of 108
Total Test time (real) =   3.80 sec
```

Revision A had 78 tests. The 30 new ones are 28 in the new suite `test_revb` and 2 in
`test_vectors` (K9 envelope, K10 identity memory). No test was removed or loosened. Tests that
quoted a revision A number now read the generated constant (for example `lim::k_yaw_rate_dps`,
`lim::kExpectedCrcGlide`); the old value is kept only in a comment.

### Per-suite output (detectors on; trimmed)

```
test_vectors        12 test(s), 0 failed
  143 frame vectors; 10 limit vectors compared; 35 envelope vectors, 11 through check C14
test_link           12 test(s), 0 failed
test_safety         41 test(s), 0 failed
  H1 0 -> 90 deg took 300 ms (cap gives 300)
  stall to limp: 105 ms (spec 100)
  0 -> 200 mm/s took 320 ms (cap gives 333)
  STOP: wheels at rest after 95 ms (spec 100), seated 740 ms later
  velocity run ended at 998.7 mm, at rest at 998.7 mm          (I-4: the cap is met at rest)
  lease ran out 2195 ms after LEASE                            (2000 ms, then the 0.2 s planned stop)
  cliff bit after 15 ms, seated after 1325 more ms
  tilt detected after 105 ms (spec 100)
  held after 65 ms (spec 60); released after 1005 ms
  link lost 100 ms after last heartbeat (tick 100); seated 1295 ms after loss (limit 1500)
test_motion         10 test(s), 0 failed
  sit to stand: 815 ms (spec 800); compensation peak rim speed 24 mm/s
  asked 300 mm: reported 300, plant moved 300.3 mm
test_state_machine  2 test(s), 0 failed
  320000 checks of the table; reachable transitions covered: 43/43
test_revb           28 test(s), 0 failed
  cliff: second reading 20 ms after the first; reflex then
  floor lost: at 200 mm/s after 30 ms
  HALT: at rest after 195 ms, first tick -1 mm/s      (planned stop: brake ramps up over 0.2 s)
  STOP: at rest after 95 ms, first tick -10 mm/s      (emergency stop: full 2000 mm/s2 at once)
  top turning rate 65.3 deg/s
  SLOW step: top turning rate 32.6 deg/s (cap 32.5)
  rest to preen_left 470 ms; return within 1 cdeg of the line
  brain lost: min 1395 ms, median 1395 ms, max 1395 ms (limit 1500 ms)
test_fuzz           2 test(s), 0 failed
test_soak           1 test(s), 0 failed
```

Reaction times move in 5 ms steps (one control tick). A figure 5 ms over its spec number means the
condition lasted the spec time and was acted on in the next tick, which the protocol allows.

### What `test_revb` covers (one or more tests per new rule)

| Revision B rule | Test |
|---|---|
| Cliff needs two readings in a row, 10 ms apart | `revb_cliff_needs_two_consecutive_readings` |
| No floor (glass, gloss black) needs two "no reading"s; a mix of no-reading and too-far is a cliff | `revb_no_floor_needs_two_no_readings_and_mix_is_cliff` |
| Floor confirmation from the depth sensor (two fresh frames, 10 mm or 3 %, whichever is smaller, bow zones agree with the bow cliff sensors) | `revb_floor_confirmation_rule` |
| Floor lost at 250 mm/s: back to 200 mm/s at the full brake rate | `revb_floor_lost_brings_speed_to_200_at_brake_rate` |
| Slope over 7 deg for 0.5 s: stop and sit; travel and standing refused until under 6 deg | `revb_slope_stops_and_sits_above_7_deg`, `revb_slope_not_evaluated_while_held` |
| Knock: last 4 deg at 10 deg/s or less, torque cap, at most 3 deg past contact, never past 73 deg, stop after a missed tap, refused with no surface | `revb_knock_profile`, `revb_knock_missed_tap_stops_tapping`, `revb_knock_refused_without_surface` |
| Stop button: a short press between two reads is still caught (latch) | `revb_stop_button_short_press_latched` |
| Brake rate on every path; planned stops ramp over 0.2 s, emergency stops do not | `revb_planned_stop_ramps_emergency_does_not` |
| No new neck gesture during an emergency wheel stop (C13) | `revb_no_neck_gesture_during_emergency_stop` |
| Turning rate 65 deg/s, on the wire and in the controller | `revb_yaw_rate_65_on_the_wire_and_at_the_wheels`, `revb_yaw_rate_cap_applied_by_controller_at_slow_step` |
| Neck and head targets outside the safe range refused (C14), and the per-tick guard | `test_vectors.k9_envelope_vectors` (35 cases), `revb_envelope_guard_ends_joint_moves` |
| Tuck and preen as postures the controller owns; 4 and 5 refused as poses | `revb_preen_owned_posture_and_return`, `revb_tuck_from_stand_sits_first_and_stop_returns`, `revb_posture_values_4_and_5_refused` |
| Identity memory with CRC-32 | `test_vectors.k10_identity_vectors` (11 images) |
| Wade legs recognised, never driven | `revb_wade_recognised_never_driven` |
| Reflex sit at 45 deg/s at any thermal step, and the checker allows it | `revb_reflex_sit_not_slowed_by_thermal_step` |
| Rulings I-1 to I-8 | `revb_i1_*`, `revb_i2_*`, `revb_i3_*`, `revb_i4_*`, `revb_i6_*`, `revb_i7_*`, `revb_i8_*`, plus the 21 scenarios over TCP (section 3). I-5 is covered by `revb_cliff_*` and the scenarios |

## 2. Rule-breaking edits (does each new test really guard its rule?)

`$W/mutate.py` copies the firmware, makes one edit that breaks one rule, rebuilds and runs the test
that should catch it. Output (`$W/mutation_final.txt`):

```
cliff one reading      revb_cliff_needs_two_consecutive_readings          FAILS (good)
slope threshold        revb_slope_stops_and_sits_above_7_deg              FAILS (good)
floor tolerance 3%     revb_floor_confirmation_rule                       FAILS (good)
floor bow agree        revb_floor_confirmation_rule                       FAILS (good)
planned ramp           revb_planned_stop_ramps_emergency_does_not         FAILS (good)
knock torque           revb_knock_profile                                 FAILS (good)
envelope guard         revb_envelope_guard_ends_joint_moves               FAILS (good)
C13                    revb_no_neck_gesture_during_emergency_stop         FAILS (good)
C5 wade                revb_wade_recognised_never_driven                  FAILS (good)
pose 4/5               revb_posture_values_4_and_5_refused                FAILS (good)
reflex sit 45          revb_reflex_sit_not_slowed_by_thermal_step         FAILS (good)
stop latch (sim HAL)   revb_stop_button_short_press_latched               FAILS (good)
floor frame age        revb_floor_confirmation_rule                       FAILS (good)
identity crc32         k10_identity_vectors                               FAILS (good)
C14 refusal            k9_envelope_vectors                                FAILS (good)
yaw cap 65 (cmd)       revb_yaw_rate_cap_applied_by_controller_at_slow_step FAILS (good)
```

Two weaknesses were found this way and fixed in this run:

- The first turning-rate test passed even with the controller's own 65 deg/s cap removed, because the
  wire range (also 65) refuses anything higher first. A second test now checks the controller's cap at
  thermal step SLOW, where it is 32.5 deg/s.
- The stop-button latch lives in the hardware layer, not in the core. On the host it is tested in the
  simulated hardware layer (`hal_sim`). On the chip it is an edge interrupt on GPIO 19, which no test
  here can reach.

## 3. Protocol behaviour scenarios over TCP

```
$ python3 robot/firmware/tools/run_scenarios.py --host $W/rel/risha_mcu_host --repeat 3
...
63 of 63 scenario runs passed
```

The 21 scenarios are the protocol package's own (PROTOCOL.md 16.1): the eight rulings I-1 to I-8 and
the revision B rules (preen, knock, slope, two-reading cliff, C13, floor lost, planned-stop ramp).

```
$ $W/rel/risha_mcu_host --port 27450 &
$ python3 robot/firmware/tools/host_smoke.py --port 27450
ok   HELLO 2.0 answered OK       limits_crc32 0xCC2DDD83, body_type 1
ok   GET_SAFETY_LIMITS answered
ok   LEASE OK / POSTURE STAND / MOTION_END after stand (0.81 s)
ok   WHEEL_MOVE 200 mm ended DONE, a = 200 mm
ok   STATE telemetry streaming; EVENT LINK_LOST after heartbeats stopped
ok   reconnect and HELLO; spine sat the robot by itself (posture 0)
host smoke test passed
```

`limits_crc32` 0xCC2DDD83 matches the protocol package's value for Glide (0x44414F60 for no hips).
The build also stops if any generated limit differs from `design/spec.json` (`kSpec_*` checks in
`tools/gen_headers.py`).

## 4. Fuzz and soak

```
$ $W/asan/tests/test_fuzz          (run 1 and run 2 give the same output: fixed seeds)
  1000000 frames: 251812 accepted, 835958 rejected (oversize 64922 stuffing 496085 short 3315 crc 271636)
  1000010 frames in 399881 bursts over 10 rigs; states seen mask 0xfe; output violations 0
2 test(s), 0 failed

$ $W/rel/tests/test_soak           (and the same under the detectors)
  720000 ticks = 3600 s simulated; 1644 behaviours; 171 hazards; 10 faults cleared; 7 link losses
  time in state: SAFE_SIT 1 s READY 2333 s MOVING 953 s HELD 26 s DOCKED 85 s FAULT 199 s ESTOP 2 s
  reflexes by reason: 8:19 10:23 11:11 12:23 13:10 14:9 17:1 18:166 22:12
  travelled 15.9 m; battery min 15 %; hottest servo 68 C; highest thermal step 3
  output-limit violations 0
  sizeof(Controller) 8688 bytes
```

Reason 22 is the new SLOPE reflex (12 times in the hour). The soak now also injects slopes, floor
loss, depth-frame dropouts and all postures 0 to 7.

"states seen mask 0xfe" means the fuzz reached every state except BOOT. Two stale revision A numbers
were found in the test programs in this run and fixed: the fuzz sent HELLO with major version 1, so
after revision B it never reached MOVING or DOCKED (mask 0xd6); and the soak asked for speeds up to
350 mm/s and reverse to 100 mm/s, which revision B refuses. After the soak fix it reached only thermal
step 2, so its simulated heating was raised from 3.0 to 4.0 C/s and the soak now fails if it does not
reach thermal step CUT and the SLOPE reflex.

On every tick of every test, fuzz and soak included, the checker asserts that every output is inside
its limit: joint range and speed (half speed at thermal step SLOW, except the 45 deg/s reflex sit,
which is allowed at any step but never above the full hip cap), torque, wheel speed, turning rate,
wheel speed change per tick at most the brake rate, no wheel torque without MOTOR_ENABLE, MOTOR_ENABLE
only for Glide, no rail on in ESTOP, and the state in the table.

## 5. Cross-compile for the RP2350 (Pico 2)

```
$ cmake -S robot/firmware/targets/rp2350 -B $W/rp2350 -DPICO_SDK_PATH=... -DPICO_BOARD=pico2 -DCMAKE_BUILD_TYPE=Release
$ make -C $W/rp2350 -j8            # exit 0, 0 warnings from firmware sources
$ arm-none-eabi-size risha_spine.elf
   text  data   bss
 107316     0 13100
```

| Resource | Used | Pico 2 has | Share |
|---|---|---|---|
| Flash (image) | 107,316 B | 4 MB | 2.6 % |
| RAM, static (.data 5,856 + .bss 12,828 + vector table 272) | 18,956 B | 520 KB | 3.6 % |
| The controller object `g_ctrl` | 8,644 B | | |

Timing on the chip was not measured (section 7).

## 6. Brain lost: tall pose, top speed, 20 repeats

The brain stops sending heartbeats while the robot drives at 250 mm/s in the tall pose. Measured from
the last heartbeat the spine received to "seated with motors off" (posture SIT and MOTOR_ENABLE low).
The 20 runs move the moment of loss across the heartbeat, sensor and command cycles.

| Measurement | Min | Median | Max | Limit | Margin |
|---|---|---|---|---|---|
| Simulation (`revb_brain_lost_from_tall_250_20_runs`) | 1,395 ms | 1,395 ms | 1,395 ms | 1,500 ms | 105 ms |
| Over TCP against `risha_mcu_host` (`$W/brain_lost_tcp.py`, wall clock, includes a 5 ms poll) | 1,400.0 ms | 1,400.7 ms | 1,404.5 ms | 1,500 ms | 95.5 ms |

Before revision B one run through the full stack gave 1,455 ms (from 350 mm/s). Revision B's lower top
speed (250 mm/s) and the 45 deg/s reflex sit bring it to about 1,400 ms. **The margin is about 100 ms,
and over TCP slightly under it.** Where the time goes, from the last heartbeat:

| Step | Ends at | Takes | Set by |
|---|---|---|---|
| Notice the brain is gone | 100 ms | 100 ms | `brain_heartbeat.lost_ms` |
| Brake 250 to 0 mm/s at 2.0 m/s2 | 220 ms | 120 ms | `wheels.brake_m_s2` |
| Hand-over from braking to the hip move | 235 ms | 15 ms | the firmware: three 5 ms ticks of step changes |
| Hips 43.1 deg from tall to sit at 45 deg/s | 1,190 ms | 955 ms | `hip_reflex_sit_dps` |
| Hold, then motors off | 1,395 ms | 205 ms | `motor_enable_off_after_sit_ms` (200 ms) + one tick |

The protocol budget (I-2) is 1,283 ms from detection; measured 1,295 ms from detection. The 12 ms
difference is the hand-over ticks and tick rounding. Over TCP a further 5 to 10 ms comes from the
polling client and the host's scheduling.

What would widen the margin (none of these was done; each changes a limit or a rule the spec owns):

1. **Lower the hips while braking.** The hips wait for the wheels to stop. Starting the hip move at
   detection would save up to about 135 ms. It needs the physics simulation to show that sitting
   while braking does not tip the body.
2. **A faster reflex sit.** 50 deg/s instead of 45 saves about 95 ms; 55 deg/s about 175 ms. It must
   stay under the 60 deg/s hip cap and be checked for the force on a hand under the arms.
3. **A shorter hold before motors off.** Each 50 ms cut from the 200 ms hold is 50 ms of margin. The
   hold exists so the hips settle before torque goes; the bench must show how long they need.
4. **Inside the firmware, without changing any limit:** the 15 ms hand-over between braking and the
   hip move could become 5 ms. That is worth 10 ms. It was not changed in this run.

## 7. What was not tested, and why

- **Everything on hardware.** No servo, motor, sensor, USB link, watchdog, PIO UART or I2C device has
  run this code. The drivers in `targets/rp2350/drivers/` were written from memory, without
  datasheets in this container (STS3215, XL330, the hub motor, BNO085, VL6180X, INA226, MPR121,
  PCA9555, the identity EEPROM). The hub-motor frame is marked UNVERIFIED.
- **Timing on the chip (5 ms cycle).** Not measured. An estimate from bit rates for the blocking bus
  reads: servos about 2.9 ms, hub motor about 1.7 ms, four cliff sensors about 1.4 ms (now every
  other tick, 10 ms apart, for the two-reading rule), IMU about 0.5 ms. That is about 6.5 ms on a tick
  that reads everything, over the 5 ms period. The depth sensor adds a large read per frame (its
  driver is not written; the frame size depends on the outputs chosen). Bus traffic must move to
  DMA, interrupts or the second core before any bench test. If it does not, the spine will latch
  fault INTERNAL for late ticks.
- **The depth sensor on the chip** is a stub that reports "no frame". So on the chip the floor is never
  confirmed, the top speed stays 200 mm/s, and KNOCK is always refused. This is the safe direction.
- **The stop-button latch on the chip** is an edge interrupt that sets a flag; it is untested.
- **Knock contact** on the chip is detected by the neck lagging its target by 1 deg or more. The host
  build has a perfect plant, so there contact is taken at 72 deg (SPEC_ISSUES B-12). The real lag
  threshold needs the bench.
- **Servo power-up**: revision B removed the 500 ms grace (SPEC_ISSUES B-11). Every core servo must
  answer within 50 ms of its rail coming on, or the spine raises SERVO_BUS at every power-up.
- **The simulated robot is ideal**: joints and wheels follow commands exactly. Battery and temperature
  models are rough; noise, slip and servo lag are not modelled.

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
