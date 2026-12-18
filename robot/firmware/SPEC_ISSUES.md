# Spec and protocol issues found by the firmware builder

Each entry gives the evidence and what the firmware does instead. Nothing in `design/` or `protocol/`
was edited.

Revision B (design/rev-b/CHANGES.md) settles most of the revision A entries below. Each one now says
whether it is resolved, and by which CHANGES.md row. New questions found while building revision B
are in the "Revision B" section at the end.

## Gaps in spec.json

1. **Resolved by D5a** (pin map adopted as a proposal). **No RP2350 pin map.** `electronics.buses` and `keel_interface.pins` name the signals but give no
   GPIO numbers. *Done instead:* `targets/rp2350/pin_map.h` proposes one: UART0 and UART1 for servo
   buses A and B, each with a direction pin; a PIO UART for the undercarriage serial; I2C0 for the
   spine bus and I2C1 for the keel bus; GPIO 16 to 22 for MOTOR_ENABLE, both rail enables, stop
   sense, brain-alive, BODY_PRESENT and the development jumper; ADC on GPIO 26 and 27.
2. **Resolved by D5f** (charger power-good on GPIO 7; the target now reads it, active low assumed). **No charger-status line to the spine.** DOCK_IN (keel pin 5) goes to the charger, but PROTOCOL.md
   needs `io` DOCK_POWER for DOCKED, R18 and fault bit 7. *Done instead:* the target reports
   DOCK_POWER as false and this is listed as a gap. A charger "power good" GPIO needs adding.
3. **Resolved by D5f** for the part choice. Still open: the VL6180X private register settings. **Cliff sensor part.** The spec says only "single-zone time-of-flight" behind a multiplexer.
   *Done instead:* VL6180X behind a TCA9548A is proposed (`drivers/i2c_devices.*`). Its init omits the
   vendor's mandatory private register settings, which I do not have here.
4. **Resolved by AF3** (CRC-32 kept; the firmware now uses CRC-32 and the layout in PROTOCOL.md 17.1; the CRC-16 proposal below is withdrawn). **Identity memory byte layout** is open (PROTOCOL.md 17). *Proposed:* bytes 0-1 'R' 'B';
   2 layout version 1; 3 body_type; 4 hardware revision; 5-12 serial; 13-14 CRC-16/CCITT-FALSE of
   bytes 0-12, low byte first. A wrong magic, version or CRC gives BAD_CHECKSUM, and a type other than
   GLIDE or WADE gives UNKNOWN_TYPE. Either way MOTOR_ENABLE stays low.
5. **Resolved by D5f** (expander bit 3 reserved). **"Wheel load gone" sensing** is open. *Proposed:* bit 3 of the undercarriage GPIO expander
   (PCA9555), alongside the bumpers (bits 0, 1) and the hatch (bit 2).
6. **Resolved by D5c** (the sense contact latches STOP_BUTTON) **and D5a** (GPIO 19). **The stop-button sense input** is assumed by the protocol but not in the spec. *Proposed:* GPIO 19,
   low while pressed.
7. **Still open** (AF13c: waits for bench gate G0). **Hub motor protocol and baud rate are unverified** (spec: "115,200 baud (unverified for the hub
   motor)"). *Done instead:* `drivers/ddsm_hub.*` uses a 10-byte DDSM-series frame with CRC-8/MAXIM,
   written from memory and marked UNVERIFIED in the file.
8. **Resolved by D6** (listing figures recorded; the bench gate is kept, so the 2.0 m/s2 brake still needs the bench). **Hub motor torque.** spec.json has 0.2 N-m rated, a 0.25 N-m stall placeholder and 250 g.
   Research note 06 lists 0.25 N-m rated, 0.85 N-m locked rotor and about 260 g. *Used:* neither. The
   firmware has no torque-based logic for the wheels; it commands speeds and takes the brake rate
   (2.0 m/s2) from the limits. Whether the motor can brake that hard needs a bench test. As a rough
   check at the 0.25 N-m rated figure: two wheels at 36 mm radius give about 13.9 N on 2.54 kg, which
   is 5.5 m/s2.
9. **Still open** (AF13c: safe as written; the driver is still missing). **Depth sensor.** The VL53L8CX needs ST's ULD driver and a firmware upload of about 80 KB. Neither
   is in the repository. *Done instead:* the target reports "not available", which keeps the forward
   cap at 0.20 m/s.
10. **Still open** (AF13c: marked for the bench). **Wheel compensation during sit and stand.** MASTER_SPEC 8.1 says the arms swing and "the wheels
    take the load" but gives no rule for the wheels. *Done instead:* while the hips swing, the core
    turns both wheels at `-(L sin(theta) + r) * dtheta/dt` (README, "Wheel compensation"), limited by
    the acceleration cap. This needs checking against the CAD and a bench test.
11. **Still open** (AF13c: stage 1 only, marked for the bench). **Steady gaze** (MASTER_SPEC 8.1: hold the head's orientation using the neck geometry). *Done
    instead:* a simplified WORLD_HOLD. H2 cancels changes in torso pitch and H3 changes in roll; yaw
    is not held and the full neck geometry is not used.
12. **Deferred by D7g** (not implemented; no message in protocol 2.0 either). **Waddle and bank** (MASTER_SPEC 8.1) have no message in protocol 1.0. They are not implemented,
    so as not to invent behaviour.

## Protocol observations (protocol/PROTOCOL.md)

13. **Still open** (AF13c: a wording point in PROTOCOL.md section 12). **Section 12 says "every state can be left for any other except BOOT"**, but six transitions
    cannot happen under the protocol's own rules. The transition test excludes them by name:
    - BOOT to READY, MOVING or DOCKED: the link is down at the end of BOOT.
    - FAULT to SAFE_SIT and ESTOP to SAFE_SIT: only FAULT_CLEAR leaves FAULT or ESTOP. FAULT_CLEAR
      needs the link, and link loss is evaluated before commands in the same tick (11.1).
    - ESTOP to MOVING: LEASE is refused in ESTOP (C7), and every lease was revoked.

    All 43 other transitions are exercised. This is a wording point, not a safety problem.
14. **Resolved by D5b and D3f** (the 1283 ms budget includes the 200 ms motor-enable delay). **Reflex-sit timing.** Section 11.1 quotes a worst case of 1133 ms from the tall pose at 350 mm/s.
    The simulation measures 1345 ms from loss detection to "seated", where seated means posture SIT and
    MOTOR_ENABLE low. The difference is the 200 ms `motor_enable_off_after_sit_ms`, which the 1133 ms
    figure appears to leave out. Both are inside the 1500 ms deadline.
15. **Resolved by D3f, and reversed.** The hip cap is now 60 deg/s, so the halved cap is 30 deg/s and the 45 deg/s reflex sit is above it. The invariant checker now allows 45 deg/s on the hips during a reflex sit at any thermal step, and never more than the full table cap. **Hips at thermal step SLOW.** Reflex sits are "not slowed", and they run at 45 deg/s. That is
    exactly half of the 90 deg/s hip cap, so a reflex sit never exceeds the halved cap. The harness
    therefore checks halved caps on all joints without an exception.

## Errors found in this package's own earlier run, and fixed

- `tests/test_link.cpp` packed a WHEEL_MOVE into an 8-byte buffer (stack overflow, found by
  AddressSanitizer). The buffer is now the 120-byte payload limit.
- `host/main.cpp` served the listening socket before the client socket. A client that closed and
  reconnected within one poll was refused as a second client. The client socket is now served first.
- The core did not raise fault INTERNAL on a loop overrun (14.1 bit 10). It does now, with a test.
  (Review P-01, 2026-12-04: that rule fires only above 15 ms. A loop late by 1 to 10 ms on every
  tick used to slow every move and never fault. Fixed; see B-17 and proposal Q1.)

## Revision B

Each entry: what is unclear, the reading taken (always the safer one), and where it is tested.

- **B-1. Frame age in the floor rule.** PROTOCOL.md 8.5 asks for the last two depth frames "under
  `floor_frame_age_max_ms`". It does not say from what. *Taken:* each frame's capture time to now, at
  every tick. So the floor stops being confirmed 100 ms after the frames stop, even mid-motion.
  Test: `revb_floor_confirmation_rule` step 5.
- **B-2. Floor tolerance "10 mm or 3 %".** Read as an either-or, it would pass the looser of the two.
  *Taken:* the smaller one, min(10 mm, 3 % of the expected range). At a 250 mm range that is 7.5 mm.
  Test: `revb_floor_confirmation_rule` steps 1 and 2.
- **B-3. When a planned stop reports MOTION_END.** HALT, intent expiry and lease expiry now ramp the
  brake over 0.2 s. *Taken:* MOTION_END is sent when the wheels are at rest, not when the stop starts.
  Scenario `scn_b_planned_stop_ramp` passes this way. Test: `revb_planned_stop_ramps_emergency_does_not`.
- **B-4. Which stops ramp.** *Taken:* only HALT, intent expiry, lease expiry and a new command that
  replaces a wheel motion (SUPERSEDED, including a SIT) use the 0.2 s ramp. Every reflex, STOP, fault
  and link loss brakes at the full 2000 mm/s2 from the first tick. A lower speed the brain asks for is
  reached at 600 mm/s2. A speed cap that drops (for example the floor is lost at 250 mm/s) brakes at
  2000 mm/s2 down to the new cap. Test: `revb_floor_lost_brings_speed_to_200_at_brake_rate`.
- **B-5. DEV_HIP_MOVE on a slope.** The slope rule refuses standing until the slope is under 6 deg. It
  does not name DEV_HIP_MOVE. *Taken:* SLOPE blocks DEV_HIP_MOVE too, since it raises the hips.
- **B-6. DOCKED and the owned postures.** The state table names SIT and TUCK as the seated postures for
  DOCKED. *Taken:* PREEN_LEFT and PREEN_RIGHT count too (the hips are down in all four), so a robot
  preening on the pad reads DOCKED, not READY. The ON_PAD inhibit bit is set from pad power alone, in
  every posture, so nothing is loosened.
- **B-7. NO_FLOOR `b`.** *Taken:* `b` is the largest reading of the sensors named in `a`, so 255
  for "no reading". Test: `revb_no_floor_needs_two_no_readings_and_mix_is_cliff`.
- **B-8. An interrupted TUCK or PREEN.** If a TUCK or PREEN is stopped half way (a new neck command,
  HALT, a reflex), the neck holds where it is, on the CAD-checked straight line. It does not jump to the
  rest pose by another path. STOP and link loss return it to rest along the same line.
  Test: `revb_tuck_from_stand_sits_first_and_stop_returns`.
- **B-9. Posture while tucked or preening and the hips stand.** STAND from TUCK is allowed. *Taken:*
  the owned posture (TUCK, PREEN) is reported only while the hips are seated. Once the hips rise the
  hip posture is reported.
- **B-10. C14 and joints in motion.** A neck or head target is checked against the envelope together
  with the end points of the other neck and head joints. *Taken:* for a joint that is still moving
  (owned or returning) its segment end point is used, not its present point. Tested by the 35
  envelope vectors (`test_vectors` K9).
- **B-11. Servo power-up grace.** Revision A allowed 500 ms after a rail comes on before a silent core
  servo raised SERVO_BUS. Revision B (I-7) and scenario `scn_i7_servo_bus_silent` expect the fault
  within the normal 50 ms. *Taken:* no grace for the neck and head servos (N1 to H3). **Bench must
  confirm:** each of them answers within 50 ms of its rail coming on. If not, the spine will raise
  SERVO_BUS at every power-up. The hip servos and hub motors are different: see B-16.
- **B-12. Knock contact in the host build.** The host build has an ideal plant that never lags, so
  contact by lag cannot happen. *Taken:* in the host build only, a target at or past 72.00 deg counts as
  contact. On the chip only the measured lag (1.00 deg or more) counts.
  Test: `revb_knock_missed_tap_stops_tapping` runs the chip rule.
- **B-13. REFLEX mask when a sit is taken.** *Taken:* the mask includes HIPS and WHEELS (0xC0) whenever
  the reflex starts a sit, even if no hip or wheel motion was running.
- **B-14. End of wheel posture compensation.** When a sit or stand ends, the compensation speed is
  brought to 0 at the 2000 mm/s2 brake rate (a "settle" stop), without the emergency-stop flag. The
  spec gives no rate for this.
- **B-15. Brain-lost margin.** Straight ahead from tall at 250 mm/s with a 5 ms loop: 1,395 ms in the
  simulation and at most 1,405.0 ms over TCP (2026-12-04), against 1,500 ms. **This is not the worst
  case** (review P-03, P-12): a 15 ms loop gives 1,440 ms, losing the brain while turning takes
  longer, and a slow hip servo now makes the sit wait for the hips (B-17). The spec's own budget
  (1283 ms from detection, plus 100 ms to detect) leaves only 117 ms. See VERIFICATION.md section 6.
  No limit was changed.

## Review fixes (2026-12-04)

The review's findings and the fixes are in `robot/review/mind/FIXES-firmware.md`; the spec changes
they need are proposals Q1 to Q12 in `robot/review/mind/SPEC_CHANGES_PROPOSED.md`.

- **B-16. Power-up grace for the hips and hub motors.** B-11 removed the grace for the neck and head.
  The hip servos and hub motors still get 500 ms after MOTOR_ENABLE goes high before a silent one
  raises SERVO_BUS or WHEEL_BUS (`safety.cpp`, R23). This was undocumented and untested (P-08, P-12).
  *Taken:* kept, documented, and tested: a hip silent from 300 ms after power-up gives SERVO_BUS
  555 ms after MOTOR_ENABLE (`fix_p08_r23_hub_silent_and_hip_grace`). Proposal Q12.
- **B-17. Loop timing.** The spec assumes a 5 ms loop. *Taken:* rate limits, ramps and travel use the
  measured time since the last tick (at most 20 ms for limits, 100 ms for travel), and 20 late ticks
  in a row latch INTERNAL (proposal Q1). Tests: `fix_p01_*`.
- **B-18. When the sit is done.** The spec says motors go off 200 ms after the sit; it does not say
  whether "the sit" is the command or the measured hips. *Taken:* the measured hips, with SERVO_STALL
  300 ms after the planned arrival (proposal Q2). Tests: `fix_p02_*`.
- **B-19. The robot's own figures.** Wheel plausibility (Q3), cliff staleness (Q4), back-off by pose
  (Q5), hips wait for the wheels (Q6), a full transmit queue as link loss (Q11): each is a firmware
  choice the spec does not make yet.

## Revision C (2026-12-16, protocol 2.1)

Revision C (`design/rev-c/`) settles Q1 to Q12 and B-16 to B-19 above: each figure now comes from
`limits.json` `rules`, which `tools/gen_headers.py` compares with `design/spec.json` before the build
(a mismatch stops it; `gen_headers_negative.*` prove it for H2 3300, edge-to-brake 70 and single gap 15).
New readings taken while installing it, each the safer one:

- **C-1. A WHEEL_VELOCITY stream kept alive by RENEW.** RENEW renews a wheel intent, so a brain that
  stops sending frames at 100 mm/s keeps driving until it asks for zero or stops renewing. That is
  the protocol as written (section 7). *Taken:* the 200 ms wheel start settle (spec
  `slope_mode.entry_rule`) applies to every start from rest, not only to the first frame of an intent:
  a stream held at zero that asks to move again while the slope figure is missing waits too. Found by
  `revc_wheel_start_settle_after_hip_move_and_imu_loss`; before the fix the wheels started at 18 mm/s
  during a 40 ms IMU dropout.
- **C-2. Back-off after a side-row stop.** Spec `cliff.backoff_rule` backs off after a forward stop on
  the bow *or side* row. The first revision C build backed off only for the bow row (the side trip
  braked and sat with 0 mm of back-off). *Fixed:* the back-off phase treats bow and side as the tripped
  rows and the stern as the other row. Test: `revc_edge_reflex_by_pose` (side trip at 150 mm/s backs off
  20.3 mm, reason CLIFF_SIDE).
- **C-3. A side-row trip blocks every wheel command.** PROTOCOL.md 13.5 sets CLIFF_BOW and CLIFF_STERN
  together; the spec only says the trip is held. Kept as the protocol says (stricter). The reflex
  itself still backs off (C-2): the inhibit bits block the brain's commands, not the spine's own reflex.
- **C-4. The loop window across a change of pace.** The 20-gap window (140 ms) also covers the
  change from steady 5 ms ticks to a burst of 10 ms gaps: ten 10 ms gaps straight after 5 ms ticks add
  up to 150 ms and latch INTERNAL, although ten 10 ms and ten 4 ms gaps repeated never do. The
  firmware does exactly what the rule says. The tick-search tests therefore start each pattern at a
  rotation the rule allows from a 5 ms history (`lead_in` in `test_revc.cpp`).
- **C-5. The wheel hold needs a plant model.** The revision B simulator rolled the tyres with the hub
  only, so the hold could not be seen. The simulator now moves the tyre contact at hub speed plus
  arm radius x (hip rate + body pitch rate), the physics in spec `posture.wheel_hold`. With the hold the
  ground travel in every hip move is under 0.5 mm; tall to sit with the hubs at rest would roll 35 mm.
- **C-6. Q2 with a jammed hip.** A hip that cannot move turns the motors off 1,265 ms after the sit
  began (planned arrival 957 ms + 300 ms margin, then the stall), inside the bound planned + 300 + 500 ms.
- **C-8. ERR_POSTURE detail for TALL in slope mode.** PROTOCOL.md (C9 and the error table, 0x1A) and
  scenario `scn_c_slope_mode_caps` say detail = the present posture (STAND, 1); `ref_codec.posture_slope_check`
  returns the requested pose (TALL, 2). *Taken:* the text and the scenario (the first build followed the
  reference code and failed the scenario). The protocol owner should align `posture_slope_check`.
- **C-9. Protocol scenario windows that do not fit revision C (protocol package, not changed here). Fixed in the protocol package by the integration lane (2026-12-16, protocol SPEC_ISSUES C-8): the envelope guard scenario now starts 4 deg under the band and the stale-cliff reflex window opens at 10 ms; both pass on this build.**
  `run_scenarios.py` (93 runs: the 31 scenarios 3 times) passes 88. Two scenarios fail, both on the
  vector, not on the rule:
  - `scn_b_envelope_guard_stops_two_motions` (3 of 3 runs) still commands H2 to 30.00 deg, the revision B
    head band. Revision C lowered `env_h2_max_base_cdeg` to 2900, so the first JOINT_MOVE is refused
    ERR_OUT_OF_ENVELOPE, as `ref_codec.envelope_violation` also says (bits 34 for that point). The
    scenario needs a target under 29 deg.
  - `scn_c_stale_cliff_reading` (2 of 3 runs) expects REFLEX NO_FLOOR from 20 ms after SIM_INPUT sets
    `cliff_stale`. The rule (spec `cliff.stale_reading`, `ref_codec.cliff_evaluate`) counts from the
    sensor's last fresh reading, which came up to one read period (10 ms) before the SIM_INPUT, so the
    reflex comes 10 to 20 ms after it (17.5 ms measured). The window should start at 10 ms. Not loosened
    here: the firmware keeps the earlier, safer time.
- **C-10. STATE reported the hub speed of a wheel hold as the body's speed (fixed by the integration lane,
  2026-12-16).** MESSAGES.md: `wheel_v_mm_s` is the "measured forward speed of the body". During a hip move the
  wheel hold turns the hubs against the arm (spec `posture.wheel_hold`) while the body stays put, and
  `send_state` reported the hub speed: the differential test saw a 1,800 mm/s2 "speed-up" in STATE during every
  stand and sit, which the virtual controller (body speed about 0) did not show. `step_wheels` now records the
  hold's share of the interval just measured (`posture_v_mm_s_`, the same intervals odometry already leaves out
  under I-3) and `send_state` subtracts it. No output to a motor changes. Test:
  `revc_state_speed_is_the_body_not_the_hold_hub` (largest |wheel_v_mm_s| 0 mm/s while the hubs turn 35.2 mm;
  it fails with the subtraction removed).
- **C-11. A timed LIGHTS pattern stayed on one tick past its duration (fixed by the integration lane,
  2026-12-16).** The timer was checked after `hal_->write`, so the strips kept the pattern for one more 5 ms
  tick and SIM_STATUS showed it with `light_ms_left` 0, which MESSAGES.md reads as "until replaced"; the
  virtual controller turned it off in time (differential scenario `c_q24_every_light_pattern`). The timer is now
  checked right after the inputs are read, before any output is computed. Test:
  `revc_timed_lights_end_in_the_tick_their_time_runs_out` (on for 20 ticks of 5 ms = 100 ms; 21 ticks with the
  old order).
- **C-12. From an arc to a spin the turn jumped at the brake rate (fixed by the integration lane, 2026-12-16).**
  The arc cap (`rules.arc_yaw_dps`) was applied to the WHEEL_VELOCITY target only while the new frame was an arc,
  and to the output while the body moved forward. A spin frame after an arc let the internal turn target rise to
  the spin cap while the output was still held at the arc cap, so when the forward speed reached 0 the turn
  jumped from 29.4 to 45.4 deg/s in one 10 ms STATE (one wheel sped up at about 1,800 mm/s2 against the 600 mm/s2
  acceleration rule of PROTOCOL.md 8.5). The arc cap now applies to the target while the body still moves
  forward, then the turn rises at the acceleration rate. Test:
  `revc_arc_to_spin_keeps_the_arc_cap_and_the_acceleration_rule` (largest speed-up 3 mm/s per 5 ms tick; it fails
  with the old condition).
- **C-13. A wheel hold's last mm/s were reported as travel when a drive came at once (fixed in the CHECK-MIND fix
  round, 2026-12-16).** A WHEEL_MOVE or WHEEL_VELOCITY accepted in the tick a hip move ended took the wheels out
  of the hold at once, so the hold's last few mm/s, braked out in the next tick, counted as the body's speed: one
  STATE frame of 4 mm/s inside the wheel start settle (and about 0.04 mm in odometry). The virtual controller
  reported 0 (CHECK-MIND M5). Now the braking out stays the posture's until the wheels are at rest; the drive
  itself still waits `rules.wheel_start_settle_ms`. Test: `revc_wheel_move_waits_the_start_settle_after_tall_to_stand`
  (the drive sent 0 to 3 ticks after the end, STATE frames on even and odd ticks; it fails with the old condition,
  1 STATE frame of 4 mm/s, and when the WHEEL_MOVE settle is removed, CHECK-MIND M1). The differential scenario
  `c_hip_move_with_the_wheels_commanded` checks the same on both controllers.
- **C-14. Two edge rules were held by a second layer that hid the first (CHECK-MIND round 2, M102 and M103, test
  gaps, 2026-12-16).** "No back-off in TALL" and "no back-off toward a row that has no floor" are each built in two
  layers: the decision (`edge_backoff_dir`) and a second layer (the TALL figure 0 mm; the back-off's own stop when
  the row it drives toward trips). With the second layer in place a wrong decision moves no wheel, so the reflex
  could stop asking `edge_backoff_dir` (the decision written inline without the posture check), or the decision
  could lose its row condition, with every test passing. No behaviour changed. The core now records the direction
  the reflex decided at its last cliff trip (`Controller::last_edge_backoff_dir()`, an observer nothing in the
  core reads; the figure cannot be raised for a test, because `BuildConfig::backoff_mm` only lowers the generated
  figures, a rule kept). Tests: `revc_no_backoff_in_tall_each_layer` gained the whole chain (a parked trip of each
  row in TALL decides 0 and moves under 0.5 mm; standing, a parked stern trip decides +1);
  `revc_no_backoff_toward_a_row_with_no_floor_each_layer` (new): layer 1 by direct call and through the whole chain
  (stern row off before the drive, then a bow trip at 150 mm/s: decided 0, reversed 0 mm; bow row off before
  standing, then a parked stern trip: decided 0, moved 0 mm), layer 2 forward (the bow row trips as the forward
  back-off starts: it stops after 0.4 mm of the 20). Layer 2 in reverse stays
  `fix_p07_backoff_stops_when_the_other_row_triggers`. The virtual controller has the same observer
  (`edge_dir_last`) and the same tests (brain `test_revc_motion.py`).
  CHECK-MIND round 3 (M202, M204, 2026-12-16; tests and the observer only, no behaviour changed): the forward
  back-off stops on the bow **or side** row (`other = kRowBow | kRowSide`), but only the bow row was tested; the
  layer 2 forward case now runs for sensor 0 (bow), 4 and 5 (side): each stops after 0.38 mm of the 20. The
  observer is now set inside `start_reflex_sit` (the direction the sit is given when a back-off is allowed, before
  the posture's figure and before any early return; the reflex clears it at each trip), so a reflex that keeps
  asking `edge_backoff_dir` but hands the sit some other decision shows in the tests too. `sizeof(Controller)`
  unchanged.
- **C-7. Not checked here.** The chip image was not linked: the pico-sdk is not in this container. The
  portable core cross-compiles for Cortex-M33 with the knock compiled out and 0 warnings
  (`fwlogs/knock_off_build.log` in the bundle). Nothing was run on hardware.
