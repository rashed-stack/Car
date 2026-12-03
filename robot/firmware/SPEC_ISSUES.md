# Spec and protocol issues found by the firmware builder

Each entry gives the evidence and what the firmware does instead. Nothing in `design/` or `protocol/`
was edited.

## Gaps in spec.json

1. **No RP2350 pin map.** `electronics.buses` and `keel_interface.pins` name the signals but give no
   GPIO numbers. *Done instead:* `targets/rp2350/pin_map.h` proposes one: UART0 and UART1 for servo
   buses A and B, each with a direction pin; a PIO UART for the undercarriage serial; I2C0 for the
   spine bus and I2C1 for the keel bus; GPIO 16 to 22 for MOTOR_ENABLE, both rail enables, stop
   sense, brain-alive, BODY_PRESENT and the development jumper; ADC on GPIO 26 and 27.
2. **No charger-status line to the spine.** DOCK_IN (keel pin 5) goes to the charger, but PROTOCOL.md
   needs `io` DOCK_POWER for DOCKED, R18 and fault bit 7. *Done instead:* the target reports
   DOCK_POWER as false and this is listed as a gap. A charger "power good" GPIO needs adding.
3. **Cliff sensor part.** The spec says only "single-zone time-of-flight" behind a multiplexer.
   *Done instead:* VL6180X behind a TCA9548A is proposed (`drivers/i2c_devices.*`). Its init omits the
   vendor's mandatory private register settings, which I do not have here.
4. **Identity memory byte layout** is open (PROTOCOL.md 17). *Proposed:* bytes 0-1 'R' 'B';
   2 layout version 1; 3 body_type; 4 hardware revision; 5-12 serial; 13-14 CRC-16/CCITT-FALSE of
   bytes 0-12, low byte first. A wrong magic, version or CRC gives BAD_CHECKSUM, and a type other than
   GLIDE or WADE gives UNKNOWN_TYPE. Either way MOTOR_ENABLE stays low.
5. **"Wheel load gone" sensing** is open. *Proposed:* bit 3 of the undercarriage GPIO expander
   (PCA9555), alongside the bumpers (bits 0, 1) and the hatch (bit 2).
6. **The stop-button sense input** is assumed by the protocol but not in the spec. *Proposed:* GPIO 19,
   low while pressed.
7. **Hub motor protocol and baud rate are unverified** (spec: "115,200 baud (unverified for the hub
   motor)"). *Done instead:* `drivers/ddsm_hub.*` uses a 10-byte DDSM-series frame with CRC-8/MAXIM,
   written from memory and marked UNVERIFIED in the file.
8. **Hub motor torque.** spec.json has 0.2 N-m rated, a 0.25 N-m stall placeholder and 250 g.
   Research note 06 lists 0.25 N-m rated, 0.85 N-m locked rotor and about 260 g. *Used:* neither. The
   firmware has no torque-based logic for the wheels; it commands speeds and takes the brake rate
   (2.0 m/s2) from the limits. Whether the motor can brake that hard needs a bench test. As a rough
   check at the 0.25 N-m rated figure: two wheels at 36 mm radius give about 13.9 N on 2.54 kg, which
   is 5.5 m/s2.
9. **Depth sensor.** The VL53L8CX needs ST's ULD driver and a firmware upload of about 80 KB. Neither
   is in the repository. *Done instead:* the target reports "not available", which keeps the forward
   cap at 0.20 m/s.
10. **Wheel compensation during sit and stand.** MASTER_SPEC 8.1 says the arms swing and "the wheels
    take the load" but gives no rule for the wheels. *Done instead:* while the hips swing, the core
    turns both wheels at `-(L sin(theta) + r) * dtheta/dt` (README, "Wheel compensation"), limited by
    the acceleration cap. This needs checking against the CAD and a bench test.
11. **Steady gaze** (MASTER_SPEC 8.1: hold the head's orientation using the neck geometry). *Done
    instead:* a simplified WORLD_HOLD. H2 cancels changes in torso pitch and H3 changes in roll; yaw
    is not held and the full neck geometry is not used.
12. **Waddle and bank** (MASTER_SPEC 8.1) have no message in protocol 1.0. They are not implemented,
    so as not to invent behaviour.

## Protocol observations (protocol/PROTOCOL.md)

13. **Section 12 says "every state can be left for any other except BOOT"**, but six transitions
    cannot happen under the protocol's own rules. The transition test excludes them by name:
    - BOOT to READY, MOVING or DOCKED: the link is down at the end of BOOT.
    - FAULT to SAFE_SIT and ESTOP to SAFE_SIT: only FAULT_CLEAR leaves FAULT or ESTOP. FAULT_CLEAR
      needs the link, and link loss is evaluated before commands in the same tick (11.1).
    - ESTOP to MOVING: LEASE is refused in ESTOP (C7), and every lease was revoked.

    All 43 other transitions are exercised. This is a wording point, not a safety problem.
14. **Reflex-sit timing.** Section 11.1 quotes a worst case of 1133 ms from the tall pose at 350 mm/s.
    The simulation measures 1345 ms from loss detection to "seated", where seated means posture SIT and
    MOTOR_ENABLE low. The difference is the 200 ms `motor_enable_off_after_sit_ms`, which the 1133 ms
    figure appears to leave out. Both are inside the 1500 ms deadline.
15. **Hips at thermal step SLOW.** Reflex sits are "not slowed", and they run at 45 deg/s. That is
    exactly half of the 90 deg/s hip cap, so a reflex sit never exceeds the halved cap. The harness
    therefore checks halved caps on all joints without an exception.

## Errors found in this package's own earlier run, and fixed

- `tests/test_link.cpp` packed a WHEEL_MOVE into an 8-byte buffer (stack overflow, found by
  AddressSanitizer). The buffer is now the 120-byte payload limit.
- `host/main.cpp` served the listening socket before the client socket. A client that closed and
  reconnected within one poll was refused as a second client. The client socket is now served first.
- The core did not raise fault INTERNAL on a loop overrun (14.1 bit 10). It does now, with a test.
