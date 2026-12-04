# Risha spine: safety case (revision B, protocol 2.0)

This table lists each hazard the design names: the `safety_limits` entries in `design/spec.json`
revision B, the spine-related `risks` (the desk fall, getting stuck), and the fault rows of
PROTOCOL.md 14.1. For each it gives the rule, where the code is, and the test that shows the rule
working against the simulated robot. Rows marked **B** are new or changed in revision B.

Code locations are function names in `core/src/` (line numbers drift). Tests are ctest names: run
`ctest -R <name>` in the build directory. Every test runs with the memory-error detectors on
(AddressSanitizer, UndefinedBehaviorSanitizer). The checker (`tests/harness.cpp`,
`Rig::check_outputs`) also checks every output limit on every tick of every test. Measured figures
below come from the run recorded in VERIFICATION.md (2026-12-04, with the review fixes). Rows marked
**R** are new or changed by the review fixes (`robot/review/mind/FIXES-firmware.md`); proposals Q1 to
Q12 are in `robot/review/mind/SPEC_CHANGES_PROPOSED.md`.

**What these tests do and do not prove.** They prove that the control logic does the right thing, at
the right tick, when the simulated sensors report a condition. They do not prove that real sensors
report it, that real motors carry out the outputs, or that the timing holds on the RP2350. The last
column lists what only real hardware can show. **Nothing here has been tested on hardware.**

| # | Hazard | Rule (spec key; protocol row) | Code | Test(s) | Only hardware can prove |
|---|---|---|---|---|---|
| 1 | Fall from a desk: 18.7 J from 0.75 m (`risks`) | **B** `cliff`: R10. Trigger depends on the pose: bow 44.0/68.4/88.2 mm, stern 44.0/41.8/40.0 mm (sit/stand/tall). Two readings in a row, 10 ms apart, must agree; worst case edge to brake 45 ms. Brake at 2 m/s2 at once, back off up to 20 mm (**R** per-pose allowance, Q5; at most the reverse cap in force), sit. **R** CLIFF_BOW blocks forward and CLIFF_STERN blocks reverse and turns until cleared | `safety_step` (R10/R11), `cliff_trigger_dmm`, `start_reflex_sit`, `step_reflex_sit`, `backoff_limit_mm`, C8 in `handle_command` | `test_safety.cliff_bow_stops_backs_off_and_sits` (bit after 15 ms, seated 1,325 ms later), `test_safety.cliff_trigger_depends_on_pose`, **R** `test_fixes.fix_p07_*` (20.1 mm back-off; stops at 0.1 mm on floor again, 0.2 mm on the other row), `fix_p06_*`, `test_revb.revb_cliff_needs_two_consecutive_readings`, scenario `scn_b_cliff_needs_two_readings` | Sensor latency and noise. Whether the 45 ms edge-to-brake assumption holds. Whether the robot stops in the gap the spec requires (15 mm forward). Whether the hub motor can brake at 2 m/s2 (spec bench gate) |
| 2 | Edge on glass or gloss black: no return | **B** R11 NO_FLOOR: two "no reading"s in a row; a mix of no-reading and too-far counts as a cliff | as row 1 | `test_safety.cliff_no_reading_acts_as_cliff`, `test_revb.revb_no_floor_needs_two_no_readings_and_mix_is_cliff` | Whether the VL6180X reports "no return" on these surfaces. Its private init registers are missing (no datasheet here) |
| 3 | Driving too fast into people or objects | **B** `wheels`: 200 mm/s; 250 mm/s only with floor confirmed; reverse 50 mm/s; turning 65 deg/s; R6 | `wheel_v_cap_fwd`, `wheel_v_cap_rev`, `wheel_yaw_cap_dps`, `start_wheel_move`, `start_wheel_vel`, final clamp in `output_guard` | `test_safety.wheel_speed_capped_without_floor_confirmation`, `wheel_speed_floor_confirmed_cap`, `wheel_reverse_capped`, `wheel_yaw_rate_capped`; `test_revb.revb_yaw_rate_65_on_the_wire_and_at_the_wheels` (top 64.5 deg/s), `revb_yaw_rate_cap_applied_by_controller_at_slow_step` (31.8 deg/s at step SLOW, cap 32.5); **R** `test_fixes.fix_p08_r5_slow_halves_wheel_speed_both_ways` (125 / 25 mm/s); the checker on every tick. **R** `output_guard` now clamps to the caps in force (thermal step, floor confirmation), not the table values (P-17) | How closely the hub motor follows its speed command |
| 4 | **B** Fast driving over floor the depth sensor has not seen | Floor confirmation: two frames, each under 100 ms old, every zone within min(10 mm, 3 %) of expected, 300 mm ahead, bow zones agree with bow cliff sensors within 10 mm. If lost: brake to 200 mm/s at 2 m/s2 | `depth_step`, `depth_frame_flat` (safety.cpp), `wheel_v_cap_fwd` | `test_revb.revb_floor_confirmation_rule`, `revb_floor_lost_brings_speed_to_200_at_brake_rate` (200 mm/s after 30 ms), scenario `scn_b_floor_lost_step_brake` | The depth sensor and its driver (a stub on the chip, so the chip never confirms the floor: the safe direction). Expected-range model against the real mounting |
| 5 | **B** Slope: tipping or rolling on a ramp | R24: pitch and roll error beyond 7 deg for 0.5 s: emergency brake, sit, inhibit SLOPE (stand, travel and DEV_HIP_MOVE refused) until under 6 deg | `safety_step` (R24) | `test_revb.revb_slope_stops_and_sits_above_7_deg`, `revb_slope_not_evaluated_while_held`, scenario `scn_b_slope_rule`; the soak reaches it 12 times | IMU mounting, filter lag, and whether 7 deg is the right figure for the real body |
| 6 | Jerky starts that tip the body | `wheels.accel_m_s2` 0.6 | `ramp_wheels`, `step_wheels` | `test_safety.wheel_acceleration_capped` (0 to 200 mm/s in 335 ms; the cap gives 333 ms); **R** `test_fixes.fix_p08_r6_velocity_run_acceleration` (velocity run: 360 ms, at most 3 mm/s per tick) | Real wheel slip and body pitch |
| 7 | Stopping too slowly, or too harshly | **B** Brake 2.0 m/s2 on every path. Emergency stops brake fully at once; planned stops (HALT, intent or lease expiry, a replaced wheel motion) ramp the brake up over 0.2 s | `brake`, `ramp_wheels`; `output_guard` limits every wheel step to the brake rate | `test_safety.wheel_brake_on_stop` (95 ms from 200 mm/s), `test_revb.revb_planned_stop_ramps_emergency_does_not` (HALT 195 ms, first step 1 mm/s; STOP 95 ms, first step 10 mm/s) | Whether the motor can decelerate this hard (bench gate G0) |
| 8 | One command drives the robot too far | `travel_per_command_m` 1.0; R7. **B** (I-4): the stop is planned so the body is at rest within 1,000 mm | `step_motion` (WheelVel, TRAVEL_CAP) | `test_safety.wheel_travel_cap_ends_velocity_run` (at rest at 998.7 mm), **R** `test_fixes.fix_p04_travel_cap_counts_commanded_travel` (encoders 20 % low: 999.1 mm), `test_revb.revb_i4_travel_cap_at_rest`, scenario `scn_i4_travel_cap_never_exceeded` | Odometry error on real floors |
| 9 | Collision | Bumpers; R12; **R** C8: BUMPER blocks forward | `safety_step` (R12), `handle_command` | `test_safety.bumper_stops_forward_drive_without_sit`, **R** `test_fixes.fix_p06_bumper_blocks_forward` | Switch placement and travel |
| 10 | Brain wrong or slow: motion continues | `command_expiry.spine_frame_ms` 250; R8 | `safety_step` (R8/R9), `expire` | `test_safety.intent_expiry_brakes` | Timing on the chip |
| 11 | Brain keeps a motion alive for ever | `bodyd_lease_s` 2; R9 | `safety_step` (R8/R9) | `test_safety.lease_expiry_ends_motion` (lease ran out at 2,000 ms; MOTION_END at rest 2,195 ms after LEASE, after the 0.2 s planned stop) | That the brain obeys its own lease rule; the spine cannot tell who sends a lease |
| 12 | Brain or network gone | `brain_heartbeat.lost_ms` 100, sit within 1.5 s, neck to rest; R17 | `Controller::tick` (link timers), `link_lost`, `start_reflex_sit`, `start_neck_rest` | `test_safety.heartbeat_loss_sits_within_1500ms_from_tall` (lost at 100 ms; seated, motors off, 1,295 ms after loss); `test_revb.revb_brain_lost_from_tall_250_20_runs` (20 runs: 1,395 ms from the last heartbeat, every run); over TCP 1,400.2 / 1,400.8 / 1,405.0 ms (min/median/max, 3 x 20 runs). **R** at 15 ms ticks 1,440 ms (`fix_p01_*`). **1,395 ms is the straight-ahead case, not the worst case** (turning, P-03; slow hips, P-02). **Margin to 1,500 ms: at most about 100 ms.** See VERIFICATION.md section 6 | USB latency and jitter. Pauses of the brain's process on the Pi. The Pi-side brain-alive line |
| 13 | Joint driven past its end stop | **B** `joint_range` (N1 to 73, N2 to 88, H2 -28 to 33, H3 +/-18, hips from -12 deg soft); R1 | `output_guard` (`soft_clamp`), `plan_joints` | `test_safety.joint_range_soft_clamp`; checker range test on every tick | Servo zero calibration (target offsets are placeholders) |
| 14 | **B** Neck or head hits the body or its own parts | Envelope (PROTOCOL.md 8.12): C14 refuses targets outside the CAD-checked range (ERR_OUT_OF_ENVELOPE); a guard each tick ends any neck or head move whose next point would leave it | `check_envelope_cmd`, `envelope_violation`, `envelope_guard` | `test_vectors.k9_envelope_vectors` (35 cases), `test_revb.revb_envelope_guard_ends_joint_moves` | That the CAD collision model matches the printed parts. Calibration offsets (a wrong zero moves the whole envelope) |
| 15 | **B** Tuck, preen and knock outside the safe range | Only as fixed sequences the spine owns: to rest along a straight line, then a straight line to the pose; leave only by POSTURE; brain cannot aim joints there; 4 and 5 refused as poses | `start_posture`, `path_start`, `path_step`, `start_neck_return` (motion.cpp) | `test_revb.revb_preen_owned_posture_and_return` (rest to preen 470 ms), `revb_tuck_from_stand_sits_first_and_stop_returns`, `revb_posture_values_4_and_5_refused`, scenario `scn_b_preen_and_return` | That the CAD-checked lines are clear on the real body |
| 16 | **B** Knock hurts a hand or the robot | Knock profile: approach to 4 deg short, last 4 deg at 10 deg/s or less with N1 torque at 16.3 %, at most 3 deg past contact, never past 73 deg, at most 5 taps, stop after a missed tap; refused unless a surface 150 mm or more ahead is within 10 mm of reach | `start_knock`, `step_motion` (knock phases, motion.cpp), C12 in `handle_command` | `test_revb.revb_knock_profile`, `revb_knock_missed_tap_stops_tapping`, `revb_knock_refused_without_surface`, scenario `scn_b_knock_profile` | Force at the bill (8 N held, 12 N impact) needs a force gauge. Contact detection by lag (1 deg) on real servos. On the host, contact is taken at 72 deg (SPEC_ISSUES B-12) |
| 17 | Fast joint pinches a finger | `joint_speed_deg_s`; R2; halved at thermal SLOW. **B** hips 60 deg/s; reflex sit 45 deg/s at any thermal step (never slowed) | `step_joints`, `joint_cap_cdps` | `test_safety.joint_speed_capped` (H1 0 to 90 deg in 300 ms), `test_revb.revb_reflex_sit_not_slowed_by_thermal_step`; checker on every tick | Servo tracking |
| 18 | **B** A new gesture during an emergency stop shifts weight | C13: no new neck or head gesture until the wheels are at rest | `handle_command` (C13) | `test_revb.revb_no_neck_gesture_during_emergency_stop`, scenario `scn_b_no_neck_gesture_during_emergency_stop` | - |
| 19 | Excess force on a hand | `torque`: neck 50 % of stall, hips 60 % (25 % retracting), XL330 0.6 A; R3 | `output_guard` | `test_safety.torque_caps_programmed`; checker on every tick | Whether the servo registers mean what the drivers assume (no datasheets here). Neck clutch at 1.6 N-m is mechanical |
| 20 | Stalled joint grinding | `stall_ms_to_limp` 100; R4 | `safety_step` (R4), `raise_fault` | `test_safety.stall_goes_limp_and_latches` (105 ms) | The servo's load reading at its cap |
| 21 | Hot servo | `servo_temperature_C` 55/62/68; R5 | `safety_step` (R5), `joint_cap_cdps` | `test_safety.thermal_*`; the soak reaches step CUT and fails if it does not | Temperature sensor accuracy and lag |
| 22 | Tip-over | `tilt`, 15 deg for 100 ms; R13 | `safety_step` (R13) | `test_safety.tilt_stops_and_sits` (105 ms) | IMU mounting and filter lag |
| 23 | Picked up; neck pinches the hand | `free_fall_or_pick_up`; R14 | `safety_step` (R14), `output_guard` | `test_safety.pickup_*` (held after 65 ms) | Wheel-load sensing (proposed expander bit). Grip sensitivity |
| 24 | Hand on the back | R15 | `safety_step` (R15) | `test_safety.hand_on_back_sits` | Electrode sensitivity |
| 25 | Pack withdrawn while standing | R16 | `safety_step` (R16) | `test_safety.hatch_open_sits` | That the hold-up capacitors cover one sit |
| 26 | Battery sags or drains | R18, R19 | `safety_step`, `battery_step` | `test_safety.battery_*`; soak drains to 15 % and docks | INA226 calibration; voltage sag |
| 27 | Unknown or missing body driven | `unknown_body`; R20. **B** identity memory with CRC-32 (PROTOCOL.md 17.1); Wade legs recognised and never driven | `parse_identity` (codec.cpp), `output_guard`, `handle_command` (C5) | `test_vectors.k10_identity_vectors` (11 images), `test_safety.unknown_body_refuses_all_motion`, `body_removed_after_boot_latches_for_ever`, `test_revb.revb_wade_recognised_never_driven` | The EEPROM part and its wiring |
| 28 | Emergency stop | `stop_button`; R21. The button opens the rails in hardware. **B** a second contact tells the spine; a short press is latched by an edge interrupt so it is not missed; ESTOP until FAULT_CLEAR. **R** hazard: with today's normally-open sense contact a broken sense wire reads as released, so ESTOP never latches and power returns when the button is let go. Build option `RISHA_STOP_SENSE_NC` (Q8) for a normally-closed contact | `safety_step` (R21); latch in the hardware layer (`stop_edge_irq` on the chip, `SimHal` on the host) | `test_safety.stop_button_cuts_power_until_cleared`, `test_revb.revb_stop_button_short_press_latched`; checker: no rail on in ESTOP | The button's own hardware path. The interrupt on GPIO 19 (untested). The normally-closed contact (Q8) needs a hardware change and a bench test |
| 29 | Robot left standing | `idle_rule` 20 s; R22 | `safety_step` (R22) | `test_safety.idle_sits_after_20s` | - |
| 30 | A sensor or bus goes quiet | R23. **B** (I-7, B-11) no power-up grace for the neck and head. **R** the hips and hub motors keep a 500 ms grace after MOTOR_ENABLE (B-16, Q12), now documented and tested. **R** a cliff sensor that answers but repeats its last reading counts as quiet (Q4) | `safety_step_early` (R23) | `test_safety.servo_silent_faults_and_sits`, `imu_and_cliff_sensor_silent_fault`, `test_revb.revb_i7_whole_bus_silent_joint_minus_one`, **R** `test_fixes.fix_p08_r23_hub_silent_and_hip_grace` (hub: WHEEL_BUS after 55 ms; hip: SERVO_BUS 555 ms after MOTOR_ENABLE), `fix_p14_cliff_sensor_stale_reading_faults` (65 ms) | Real bus error rates; that the neck and head answer within 50 ms and the hips and hub motors within 500 ms of power-up |
| 31 | A fault clears itself | Only FAULT_CLEAR, and only when the cause has gone | `clear_faults` | `test_safety.fault_latch_needs_explicit_clear_after_cause_gone` | - |
| 32 | Firmware hangs or overruns | INTERNAL fault when a tick comes more than 15 ms late (14.1). **R** moves use the measured time between ticks, so a slow loop does not slow them; 20 ticks in a row more than 5 ms apart latch INTERNAL (Q1). **R** USB writes never block the loop; a port with no room for 100 ms is link loss (Q11). 50 ms watchdog on the chip | `Controller::tick`, `core/include/risha/tx_pump.h`, `targets/rp2350/main.cpp` | `test_safety.loop_overrun_latches_internal_fault`, **R** `test_fixes.fix_p01_*` (6 ms ticks: INTERNAL after 120 ms), `fix_p05_*` (link loss 100 ms after the port fills; 0 bad frames) | The watchdog path, the chip's USB stack, and bus timing (see Known risks) |
| 33 | Boot with a broken sensor | Self-test | `Controller::begin`, `boot_step` | `test_safety.self_test_failure_latches` | What the chip's self-test checks (IMU and battery monitor only) |
| 34 | Malformed or hostile frames | Framing checks (3.5); range and cross-field checks C1 to C14 | `codec.cpp`, `on_frame`, `handle_command` | `test_vectors.*` (262 vectors), `test_fuzz.*` (3 x 1,000,000 frames; **R** one run with valid CRCs reaches the unknown-id, direction and length checks, 0 wrong verdicts; 0 outputs outside a limit; every state but BOOT reached) | - |
| 35 | Brain raises a limit, or replaces the firmware | Limits compiled in; **B** checked against `design/spec.json` at build time (**R** a change to spec.json now rebuilds the headers, P-16); `limits_crc32` over 308 bytes. **R** reflash hazard (S2): the pico-sdk USB reset paths let any process on the Pi that could open the port reboot the spine into its bootloader and load an image with no limits. They are now compiled out, and the build fails if they come back (`check_image.cmake`); the test-only SIM_INPUT and DEV_HIP_MOVE handlers are out of the release image too (P-15). **Still open:** anyone with the BOOTSEL button and a USB cable can reflash; there is no signed boot (Q10) | `risha_gen/limits.h`, `targets/rp2350/CMakeLists.txt`, `check_image.cmake` | `test_vectors.k8_limits_crc32` (0xCC2DDD83), `s5_limit_readback_equals_vectors`; **R** the image check fails on the old image (10 forbidden symbols) and passes on the new | That the RP2350's BOOTSEL path is the only way in; signed boot if adopted |
| 36 | State machine leaves its table | Section 12 table | `compute_state` | `test_state_machine.*` (320,000 checks; 43 of 43 reachable transitions) | - |
| 37 | **R** Hips switched off before they reach the sit (the body drops) | Motors go off only with both hips *measured* at the sit angle; 300 ms after the planned arrival SERVO_STALL, hips stay powered (Q2) | `step_reflex_sit`, posture phase `kPhSitHips` (motion.cpp) | `test_fixes.fix_p02_*` (hip servo at 5 deg/s: motors off after 8,245 ms at -8.1 deg, SERVO_STALL at 1,280 ms) | Real hip servo speed under load |
| 38 | **R** Wheel encoders wrong or stuck: the robot drives on | Measured wheel speed more than 50 mm/s from the command for 200 ms raises WHEEL_BUS (Q3); the travel cap counts the larger of measured and commanded travel | `safety_step_early`, odometry in `step_wheels` | `test_fixes.fix_p04_*` (stuck: WHEEL_BUS after 315 ms, 32 mm moved) | Real hub-motor lag and slip; the 50 mm/s and 200 ms figures |
| 39 | **R** Hips rise while the robot still drives | A posture change brakes to rest before the hips move (Q6), as the reflex sit already did | posture phase `kPhPower` | `test_fixes.fix_p13_tall_while_driving_hips_wait_for_rest` (wheels at rest 225 ms, hips 230 ms), `fix_p08_reflex_sit_hips_wait_for_the_wheels` | - |

## Known risks, stated plainly

1. **Not tested on hardware.** Nothing here has run on an RP2350 or moved a servo, motor or sensor.
   The chip image builds; that is all.
2. **Servo bus timing against the 5 ms cycle (high).** The chip skeleton reads its buses in blocking
   calls. Estimated from bit rates, not measured: servos about 2.9 ms, hub motor about 1.7 ms, cliff
   sensors about 1.4 ms every other tick, IMU about 0.5 ms. About 6.5 ms on a full tick, over the 5 ms
   period, before the depth sensor is added. The moves no longer slow down with the loop (P-01), but
   such a loop latches fault INTERNAL after 20 late ticks (about 130 ms, proposal Q1) and the robot
   sits; it could also trip the watchdog. Before any bench test, bus traffic must move to DMA, interrupts or the second core,
   and the worst tick must be measured on the chip.
3. **Drivers written without datasheets (high).** STS3215, XL330, the hub motor, BNO085, VL6180X,
   INA226, MPR121, PCA9555 and the identity EEPROM drivers were written from memory. Register maps,
   scales and frame formats may be wrong. The hub-motor frame is marked UNVERIFIED. The VL6180X lacks
   its vendor init registers. Each driver must be checked against its datasheet and on the bench
   before it is trusted with a safety rule.
4. **Brain-lost margin is thin (medium).** About 100 ms in simulation and 95.0 ms over TCP against the
   1,500 ms limit, straight ahead with a 5 ms loop. That is not the worst case: a 15 ms loop leaves
   60 ms, turning takes longer (P-03), and a slow hip servo now misses the deadline on purpose (the
   hips must arrive before power goes; SERVO_STALL says why). Real USB and servo lag will eat into it. VERIFICATION.md section 6 lists what would
   widen it; no limit was changed.
5. **Depth sensor driver missing on the chip.** Floor never confirmed there, so the top speed stays
   200 mm/s and KNOCK is always refused. Safe, but the revision B floor rule is untested on hardware.
6. **Servo power-up.** If a neck or head servo takes more than 50 ms to answer after its rail comes
   on, or a hip servo or hub motor more than 500 ms after MOTOR_ENABLE, the spine raises SERVO_BUS or
   WHEEL_BUS at every power-up (SPEC_ISSUES B-11, B-16).
7. **Knock contact by lag** (1 deg) is a guess about real servo behaviour; the bill force limits need
   a force gauge.
8. **Wheel compensation during sit and stand** has not been checked against the CAD or a bench.
9. **Not implemented:** signed firmware update and secure boot (Q10). The USB reset paths are now
   compiled out, so reflashing needs the BOOTSEL button; anyone with the button and a cable can still
   load any image. Also not implemented: the light driver on the chip, waddle and bank,
   full-geometry steady gaze, a depth-sensor plausibility check (P-14).
10. **A broken stop-sense wire is not noticed** with today's normally-open contact (P-18). The button
   still cuts power while pressed, but the spine does not latch ESTOP. The fix needs a normally-closed
   contact (build option `RISHA_STOP_SENSE_NC`, proposal Q8).
11. **The firmware's own figures** (Q1 to Q6, Q11, Q12) are choices the spec does not make yet. Each is
   named in README "Open spec proposals".

## Assumptions a bench test must confirm

- The worst control tick on the RP2350, with all buses, stays under 5 ms.
- Every neck and head servo answers within 50 ms of its rail coming on; the hips and hub motors
  within 500 ms of MOTOR_ENABLE.
- The hub motors follow their speed command within 50 mm/s after 200 ms (Q3), or WHEEL_BUS will
  trip in normal driving.
- The USB link never stays full for 100 ms while the brain is healthy (Q11).
- The hub motor brakes at 2.0 m/s2 from 250 mm/s, and its frame format is right.
- Cliff sensors give two valid readings 10 ms apart, and edge to brake is 45 ms or less.
- The VL6180X reports "no return" over glass and gloss black.
- The stop-button sense contact and its interrupt catch a short press.
- The neck lags its target by 1 deg or more on contact during a knock, and bill force stays under
  8 N held and 12 N impact.
- Servo zero offsets put the real neck inside the CAD envelope.
- From tall at 250 mm/s, brain lost to seated with motors off is under 1,500 ms on the real robot.
