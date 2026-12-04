# Spec changes proposed

Proposals for the spec and protocol owners. Numbered Q1 and up; a number is never reused or changed.
Each says what the firmware does now, so that the owners can accept it, change it, or reject it.
Nothing in `robot/design` or `robot/protocol` was edited. The firmware package names every proposal
where it is used (code comments and README "Open spec proposals").

## From the firmware fixes (2026-12-04, review findings P-01 to P-19 and S2)

### Q1. A loop that runs late on many ticks in a row is a fault (P-01)

- **Today the spec says:** fault INTERNAL when the loop overruns by more than two ticks (PROTOCOL.md 14.1).
  A loop that is late by 1 to 10 ms on every tick never faults.
- **The firmware now does:** rate limits, ramps and travel use the measured time between ticks, so a
  slow loop no longer slows every move. It also latches INTERNAL when 20 ticks in a row each come more
  than 5 ms after the one before. At a 6 ms loop that is 120 ms.
- **Asked of the owners:** accept a "persistently late" rule and choose the count (20 now) and the
  slack (0 ms now).
- **Firmware:** `kLateTickSlackMs`, `kLateTicksToFault` in `core/include/risha/controller.h`.
  Test: `fix_p01_late_ticks_latch_internal`.

### Q2. The sit counts as done only when the hips are measured there (P-02)

- **Today:** the reflex sit and POSTURE SIT turn MOTOR_ENABLE off 200 ms after the hips are *commanded*
  to the sit angle. A slow hip servo was switched off at -1.7 deg (verifier).
- **The firmware now does:** waits until both hips are *measured* within the pose tolerance. If they
  are not there 300 ms after the planned arrival, it raises SERVO_STALL for the lagging hip and keeps
  the hips powered until they arrive. With a hip servo at 5 deg/s the motors go off after 8,245 ms
  with the hips at -8.1 deg (sit is -10.1).
- **Asked:** accept the rule, and the 300 ms margin. Note that a slow hip now makes the brain-lost
  sit miss its 1,500 ms deadline; that is the honest outcome, and the fault says why.
- **Firmware:** `kSitArriveMarginMs`. Tests: `fix_p02_*`.

### Q3. Wheel speed plausibility (P-04)

- **Today:** nothing checks that the hub motors' reported speed matches the command. With the
  encoders stuck at 0, the travel cap never ends a run.
- **The firmware now does:** raises WHEEL_BUS when the measured speed of either wheel is more than
  50 mm/s from the speed commanded on the previous tick, for 200 ms. The travel cap counts the larger
  of measured and commanded travel.
- **Asked:** accept the rule and the two figures. They need the bench: real hub motors lag and slip,
  and a false WHEEL_BUS stops the robot.
- **Firmware:** `kWheelMismatchMmS`, `kWheelMismatchMs`. Tests: `fix_p04_*`.

### Q4. A cliff sensor that repeats its last reading is a sensor fault (P-14)

- **Today:** R23 faults a cliff sensor only if it stops answering. One that answers with the same
  stale reading forever is trusted.
- **The firmware now does:** a sensor whose reading number has not changed for 20 ms (two sample
  periods) counts as not answering; R23 then raises CLIFF_SENSOR 50 ms later. Measured: 65 ms.
- **Asked:** accept, and add a reading counter (or a "fresh" bit) to the cliff sensor's driver
  contract.
- **Firmware:** `kCliffStaleMs`. Test: `fix_p14_cliff_sensor_stale_reading_faults`.

### Q5. Cliff back-off distance by pose (P-07, a revision C hook)

- **Today:** the cliff back-off reverses up to `cliff_backoff_mm` (20 mm) in every pose. Revision C
  has open questions about reversing near an edge in the tall pose.
- **The firmware now does:** keeps 20 mm in every pose by default, but takes a per-pose allowance
  (sit, stand, tall) from its build settings. 0 turns the back-off off in that pose. The allowance can
  never be above `cliff_backoff_mm`.
- **Asked:** put the per-pose allowance into `limits.json` (and SAFETY_LIMITS) for revision C.
- **Firmware:** `BuildConfig::backoff_mm`, `Controller::backoff_limit_mm()`.
  Test: `fix_p07_backoff_limit_by_posture`.

### Q6. Hips wait for the wheels before a posture change (P-13)

- **Today:** the protocol says a POSTURE takes the wheels over, but not whether the hips wait. TALL
  sent at 250 mm/s started the hips 5 ms later at 244 mm/s.
- **The firmware now does:** brakes (planned stop) and starts the hips only once the wheels are at
  rest. Measured: wheels at rest 225 ms, hips start 230 ms.
- **Asked:** write the rule into PROTOCOL.md 8.4.
- **Firmware:** `motion.cpp`, posture phase `kPhPower`. Test: `fix_p13_tall_while_driving_hips_wait_for_rest`.

### Q7. Knock reach tolerance (P-11)

- **Today:** `knock_reach_tolerance_mm` is 10 mm. The firmware now has a test that refuses KNOCK at
  11 mm and admits it at 10 mm, and the simulator now models the reach error.
- **Asked:** revision C should tighten the tolerance or the approach. The firmware did not change the
  figure, because it is a spec limit.
- **Firmware:** check C12. Test: `fix_p11_knock_refused_beyond_reach_tolerance`.

### Q8. A normally-closed stop-button sense contact (P-18)

- **Today:** the sense line has a pull-up and is low while the button is pressed. A broken sense wire
  reads as "released", so STOP_BUTTON never latches and power returns as soon as the button is
  released. (The button still cuts the rails in hardware while pressed.)
- **The firmware now has:** a build option `RISHA_STOP_SENSE_NC`. Off (default): today's wiring. On:
  a normally-closed contact, so a broken wire reads as pressed and STOP_BUTTON latches.
- **Asked:** change the contact to normally closed (or add a second sense line checked for
  agreement), and bench-test it. Then turn the option on.
- **Firmware:** `targets/rp2350/pin_map.h`, `rp2350_hal.cpp`, `targets/rp2350/CMakeLists.txt`.
  Not tested at run time (no hardware).

### Q9. A stale-sensor bit in SIM_INPUT (P-14)

- **Today:** SIM_INPUT cannot tell the host build "this cliff sensor answers but its reading does not
  change", so the protocol's scenarios cannot test Q4 over TCP. The firmware's own tests do it inside
  the simulator.
- **Asked:** add a per-sensor "stale" bit to SIM_INPUT in the next protocol version.

### Q10. Firmware update and secure boot (S2)

- **Today:** the spec names no way to update the spine's firmware and no image signing. The pico-sdk
  USB reset paths (1200-baud reset, vendor reset interface) were compiled in, so any process on the Pi
  that could open the port could reboot the spine into its bootloader and load an image with no
  limits.
- **The firmware now does:** compiles both reset paths out, and the chip build fails if they come
  back (`targets/rp2350/check_image.cmake`). Updating the spine now needs the BOOTSEL button.
- **Asked:** a firmware-update procedure, and whether the RP2350's signed boot should be used.
  Until then the reflash hazard is in SAFETY_CASE.md.

### Q11. A transmit queue that cannot drain is link loss (P-05)

- **Today:** the USB writes could block the control loop for up to 500 ms (pico-sdk default), past
  the 50 ms watchdog. The protocol has no rule for a brain that stops reading.
- **The firmware now does:** never blocks on a write. It writes whole frames only while the USB
  buffer has room, drops telemetry when it does not, and treats 100 ms with no room as link loss (R17,
  reflex sit).
- **Asked:** add the rule and the 100 ms figure to PROTOCOL.md 11.
- **Firmware:** `kTxBlockedLinkLossMs`, `core/include/risha/tx_pump.h`. Tests: `fix_p05_*`.

### Q12. Power-up grace for the hips and hub motors (P-08, P-12)

- **Today:** SPEC_ISSUES B-11 says "no grace" for silent core servos. That is true for the neck and
  head. The hip servos and hub motors still have 500 ms after MOTOR_ENABLE goes high before a silent
  one raises SERVO_BUS or WHEEL_BUS. This was undocumented and untested.
- **The firmware now:** documents it (SPEC_ISSUES B-16) and tests it: a hip silent from 300 ms after
  power-up gives SERVO_BUS 555 ms after MOTOR_ENABLE.
- **Asked:** accept the 500 ms figure or give another, and have the bench confirm the hips and hub
  motors answer within it.
- **Firmware:** `safety.cpp` R23 loop. Test: `fix_p08_r23_hub_silent_and_hip_grace`.
