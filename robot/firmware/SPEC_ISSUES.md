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
