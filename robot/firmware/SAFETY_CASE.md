# Risha spine: safety case

This table lists each hazard the design names: the `safety_limits` entries in `spec.json`, the
spine-related entries in `spec.json` `risks` (the desk fall, getting stuck), and the fault rows of
PROTOCOL.md 14.1. For each one it gives the rule that covers it, where the code is, and the test that
shows the rule working against the simulated hardware.

Code locations are function names in `core/src/` (line numbers drift). Tests are ctest names: run
`ctest -R <name>` in the build directory. Every test runs under AddressSanitizer and
UndefinedBehaviorSanitizer. The harness (`tests/harness.cpp`, `Rig::check_outputs`) also checks every
output invariant on every tick of every test.

**What these tests do and do not prove.** They prove that the control logic does the right thing, at
the right tick, when the simulated sensors report a condition. They do not prove that real sensors
report it, that real motors carry out the outputs, or that the timing holds on the RP2350. The last
column lists what only real hardware can show. Nothing here has been tested on hardware.

| # | Hazard | Rule (spec key; protocol row) | Code | Test(s) | Only hardware can prove |
|---|---|---|---|---|---|
| 1 | Fall from a desk: 18.7 J from 0.75 m (`risks`) | `safety_limits.cliff.trigger`; R10. The trigger distance depends on the pose: bow 44.0/68.4/90.1 mm, stern 44.0/41.8/39.8 mm, interpolated during changes. The robot brakes at 2 m/s2, backs off up to 20 mm, then sits | `safety_step` (R10/R11 block), `cliff_trigger_dmm`, `start_reflex_sit`, `step_reflex_sit` | `test_safety.cliff_bow_stops_backs_off_and_sits` (bit set 15 ms after the drop appears, braking in the same tick), `test_safety.cliff_trigger_depends_on_pose` | Sensor latency and noise. Whether the robot stops in the distance between sensor and wheel (40 mm ahead of the wheel contact). Whether the motor can brake at 2 m/s2: spec has 0.2 N-m rated and a 0.25 N-m placeholder; research 06 lists 0.25 N-m rated and 0.85 N-m locked rotor. Neither figure is used in code |
| 2 | Edge on glass or gloss black: the sensor gets no return | `cliff.no_reading`; R11 | as row 1 | `test_safety.cliff_no_reading_acts_as_cliff` | Whether the proposed VL6180X reports "no return" on these surfaces (the spec names no part) |
| 3 | Driving too fast into people or objects | `wheels.speed_m_s` 0.20, `speed_floor_confirmed_m_s` 0.35 with 300 mm of floor seen ahead, `reverse_m_s` 0.10, `yaw_rate_deg_s` 90; R6 | `wheel_v_cap_fwd`, `wheel_v_cap_rev`, `wheel_yaw_cap_dps`, `start_wheel_move`, `start_wheel_vel`, plus a final clamp in `output_guard` | `test_safety.wheel_speed_capped_without_floor_confirmation`, `wheel_speed_floor_confirmed_cap`, `wheel_reverse_capped`, `wheel_yaw_rate_capped`; the harness checks body speed and yaw rate on every tick of every test | How closely the hub motor follows its speed command. The depth sensor driver is missing on the target, so the 0.35 m/s cap never applies there (the safe direction) |
| 4 | Jerky starts that tip the body | `wheels.accel_m_s2` 0.6 | `ramp_wheels`, `step_wheels` | `test_safety.wheel_acceleration_capped` (0 to 200 mm/s took 320 ms; the cap gives 333 ms) | Real wheel slip and body pitch |
| 5 | Stopping too slowly | `wheels.brake_m_s2` 2.0 | `ramp_wheels` (brake rate); `output_guard` limits every wheel step to the brake rate | `test_safety.wheel_brake_on_stop` (200 mm/s to rest in 95 ms; the spec gives 100 ms) | Whether the motor can actually decelerate this hard (see row 1) |
| 6 | One command drives the robot too far | `wheels.travel_per_command_m` 1.0; R7. WHEEL_MOVE range limits the request; WHEEL_VELOCITY runs are capped | `step_motion` (WheelVel, abort reason TRAVEL_CAP) | `test_safety.wheel_travel_cap_ends_velocity_run` (ended at 1001.9 mm, at rest at 1011.4 mm) | Odometry error on real floors |
| 7 | Collision | Bumpers; R12 | `safety_step` (R12) | `test_safety.bumper_stops_forward_drive_without_sit` | Switch placement and travel |
| 8 | Brain wrong or slow: motion continues after the brain stops asking | `command_expiry.spine_frame_ms` 250; R8 intent | `safety_step` (R8/R9), `expire` | `test_safety.intent_expiry_brakes` (MOTION_END within 250 ms, wheels at rest 110 ms later) | None beyond timing on the chip |
| 9 | Brain keeps a motion alive for ever | `command_expiry.bodyd_lease_s` 2; R9 lease | `safety_step` (R8/R9) | `test_safety.lease_expiry_ends_motion` (ended 2000 ms after LEASE) | Whether the brain obeys the rule that the model cannot cause a second lease. The spine cannot tell who sends a lease; that rule belongs to the brain |
| 10 | Brain or network gone | `brain_heartbeat.lost_ms` 100, sit within 1.5 s, neck to rest; R17; brain-alive line 20 ms | `Controller::tick` (link timers), `link_lost`, `start_reflex_sit`, `start_neck_rest` | `test_safety.heartbeat_loss_sits_within_1500ms_from_tall` (loss detected at 100 ms; seated, with MOTOR_ENABLE low, 1345 ms after loss from tall at 350 mm/s), `test_safety.brain_alive_line_low_is_link_loss`, `test_link.transport_close_is_link_loss`, `test_link.s8_commands_do_not_keep_the_link_alive`; `tools/host_smoke.py` over TCP | USB CDC latency and jitter. Pause times of a Python process on the Pi (a 100 ms loss forgives one late heartbeat). The Pi-side brain-alive GPIO |
| 11 | Joint driven past its end stop | `joint_range`, joint table less 2 deg; R1 | `output_guard` (`soft_clamp`), `plan_joints` | `test_safety.joint_range_soft_clamp`; harness range check on every tick (fuzz and soak included) | Servo zero calibration (`targets/rp2350/rp2350_hal.cpp` offsets are placeholders) |
| 12 | Fast joint pinches a finger | `joint_speed_deg_s`; R2; halved at thermal SLOW | `step_joints` (per-tick rate limit), `joint_cap_cdps` | `test_safety.joint_speed_capped` (H1 0 to 90 deg in 300 ms; the cap gives 300 ms); harness step check, at half caps while the thermal step is SLOW or higher (soak) | Servo tracking |
| 13 | Excess force on a hand or the robot | `torque`: neck 50 % of stall, hips 60 % (25 % retracting), XL330 0.6 A; R3 | `output_guard` | `test_safety.torque_caps_programmed`; harness cap check on every tick | Whether the servo registers mean what the drivers assume. The force at the head. The neck clutch release at 1.6 N-m is mechanical |
| 14 | Stalled joint grinding ("it got stuck", `risks`) | `torque.stall_ms_to_limp` 100; R4 | `safety_step` (R4), `raise_fault` | `test_safety.stall_goes_limp_and_latches` (limp 105 ms after the stall started) | The servo's load reading at its cap |
| 15 | Hot servo: burn or damage | `servo_temperature_C` 55/62/68; R5 | `safety_step` (R5), `joint_cap_cdps` | `test_safety.thermal_slow_halves_caps`, `thermal_sit_aborts_and_sits`, `thermal_cut_torque_off_fault`; soak reaches step CUT with the temperature model on | Servo temperature sensor accuracy and lag |
| 16 | Tip-over | `tilt`, 15 deg for 100 ms; R13 | `safety_step` (R13), `pitch_reference` | `test_safety.tilt_stops_and_sits` (105 ms) | IMU mounting and filter lag |
| 17 | Picked up or falling with wheels spinning; neck pinches the hand | `free_fall_or_pick_up`; R14 | `safety_step` (R14), `step_joints` (no joint is driven while held), `output_guard` (neck soft) | `test_safety.pickup_low_acceleration_holds` (HELD 65 ms after low acceleration), `pickup_wheel_load_gone_while_standing`, `pickup_grip_touched` | How "wheel load gone" is sensed (open in the spec; a GPIO-expander bit is proposed). Grip electrode sensitivity |
| 18 | Hand on the back | `hand_on_back`; R15 | `safety_step` (R15) | `test_safety.hand_on_back_sits` | Electrode sensitivity |
| 19 | Pack withdrawn while standing | `hatch_switch`; R16 | `safety_step` (R16) | `test_safety.hatch_open_sits` | That the hold-up capacitors really cover one sit |
| 20 | Battery sags under load or is drained | `battery`: 15 % or 10.2 V, dock only; R18. 9.6 V rails off; R19 | `safety_step` (R18, R19), `battery_step` | `test_safety.battery_low_sits_and_dock_only`, `battery_low_voltage_sits`, `battery_critical_rails_off`; soak with the battery model drains to 15 % and docks | INA226 calibration. Voltage sag. The target's charge estimate is a straight line from voltage (rough) |
| 21 | Unknown or missing body driven | `unknown_body`; R20 | `output_guard` (MOTOR_ENABLE blocked), `check_motion` | `test_safety.unknown_body_refuses_all_motion` (unknown, none, wade), `test_safety.body_removed_after_boot_latches_for_ever` | Identity memory layout (proposed here; see SPEC_ISSUES.md) |
| 22 | Emergency stop | `stop_button`; R21. The button opens the rails in hardware; firmware latches ESTOP and keeps power off after release until FAULT_CLEAR | `safety_step` (R21), `output_guard`, `clear_faults` | `test_safety.stop_button_cuts_power_until_cleared`; harness checks on every tick that no rail is on while ESTOP is latched | Everything that matters most here: the button's own hardware path, which has no firmware in it |
| 23 | Robot left standing | `idle_rule` 20 s; R22 | `safety_step` (R22) | `test_safety.idle_sits_after_20s` | - |
| 24 | A sensor or bus goes quiet and the spine acts on stale data | R23; faults SERVO_BUS, WHEEL_BUS, IMU, CLIFF_SENSOR | `safety_step` (R23) | `test_safety.servo_silent_faults_and_sits`, `imu_and_cliff_sensor_silent_fault` | Real bus error rates |
| 25 | A fault clears itself and the robot moves again | Fault latch: only FAULT_CLEAR, and only once the cause has gone (14.1) | `clear_faults` | `test_safety.fault_latch_needs_explicit_clear_after_cause_gone`, plus the clear checks in the stall, thermal, battery and stop tests | - |
| 26 | Firmware hangs or overruns | INTERNAL fault when a tick comes more than two periods late (14.1); 50 ms hardware watchdog on the target | `Controller::tick` (overrun check), `targets/rp2350/main.cpp` (watchdog) | `test_safety.loop_overrun_latches_internal_fault` | The watchdog reset path, and the time the blocking bus drivers really take per tick (see VERIFICATION.md) |
| 27 | Boot with a broken sensor | Self-test (14.1 bit 9) | `Controller::begin`, `boot_step` | `test_safety.self_test_failure_latches` | What the target's self-test checks: only the IMU and the battery monitor today |
| 28 | Malformed or hostile frames from the brain | Framing checks in the order of PROTOCOL.md 3.5; range and cross-field checks C1-C9 | `codec.cpp`, `Controller::on_frame`, `handle_command`, `check_motion` | `test_vectors.*` (all 163 golden vectors), `test_fuzz.fuzz_decoder_1M_frames`, `test_fuzz.fuzz_command_handler_1M_frames` (no crash, no output outside limits, state always the table's) | - |
| 29 | Brain raises a limit | The limits are compiled in from limits.json; nothing on the link can change them (9.4) | `risha_gen/limits.h` (generated at build time), `joint_limits`, `motion_limits` | `test_vectors.k8_limits_crc32`, `test_vectors.s5_limit_readback_equals_vectors` | - |
| 30 | State machine reaches a state its inputs do not give | Section 12 priority table | `compute_state` | `test_state_machine.table_holds_every_tick_and_transition_coverage` (320,000 checks; 43 of 43 reachable transitions covered), `common_paths_from_section_12`; the fuzz test checks the table on every tick too | - |

## Gaps stated plainly

- **Not tested on hardware.** Nothing in this package has run on an RP2350 or touched a servo, motor or
  sensor. The RP2350 image builds; that is all.
- **Signed firmware update** (`safety_limits.firmware_update`) is not implemented. The prototype uses
  the physical button and the RP2350 boot ROM.
- **Speculum light output** on the target is not written. The core keeps the LIGHTS state; the PIO
  WS2812 driver is missing.
- **DOCK_POWER on the target** reads false: the spec gives no charger-status line to the spine. So
  DOCKED, and the battery rules that DOCK_POWER clears, cannot happen on the target until a pin is added.
- **Depth sensor on the target** is a stub (ST's ULD driver and firmware blob are not in the repo), so
  the forward cap there stays 0.20 m/s.
- **Steady gaze** (WORLD_HOLD) is simplified. H2 cancels changes in torso pitch and H3 changes in roll.
  It does not use the full neck geometry and does not hold yaw. This affects comfort, not safety.
- **Waddle and bank** (MASTER_SPEC 8.1) are not in the protocol and are not implemented.
- **Timing on the chip.** Bus I/O is blocking in the skeleton. The worst case per tick has not been
  measured; the estimate in VERIFICATION.md is close to the 5 ms period. Moving bus traffic to core 1 or
  to DMA is the next step before any bench test.
