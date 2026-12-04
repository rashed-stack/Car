# MASTER_SPEC.md edits: control and timing lane (Q1 to Q12, Q21, Q22, Q24)

Each edit names its section in the revision C candidate `design/rev-c/MASTER_SPEC.md`, the text to find (where a row
changes) and the new text. The figures come from `ctrl.patch.json`; if the merge rebuilds rows from spec.json with
`merge_master.py`, the rows below are what that rebuild must produce.

## Section 10.3 The safety layer (limit table)

1. **Row "Brain heartbeat lost", Action column.** Replace
   "(budget 1248 of 1500 ms). The 1.5 s runs from the last heartbeat the spine received: detection (lost_ms, 100 ms)
   plus sit_budget_ms.total (1248 ms) is 1348 ms, which must stay at or under the 1500 ms deadline (152 ms to spare)"
   with
   "(budget 1300 of 1500 ms). The 1.5 s runs from the last heartbeat the spine received: detection (lost_ms, 100 ms,
   two missed 50 ms beats) plus sit_budget_ms.total (1300 ms, tick allowance included) is 1400 ms, which must stay at
   or under the 1500 ms deadline (100 ms to spare at loop periods up to the 7 ms design limit)".

2. **New sentence after the limit table** (a short paragraph "Brain-lost budget"):
   "Brain-lost budget: brake from the highest wheel speed allowed (0.18 m/s) at the lowest brake rate (1.8 m/s2,
   slope mode), 100 ms; hips from tall to sit at 45 deg/s, 958 ms; motors off 200 ms after the hips are measured at
   sit; six ticks of the 7 ms design-limit loop, 42 ms; total 1300 ms. In simulation the worst case revision C allows
   (tall, not moving, 7 ms loop) took 1288 ms from the last heartbeat. The budget holds only while the spine refuses
   wheels in TALL and enforces the arc rule: a spine that let the outer wheel reach 0.24 m/s in TALL took 1428 ms. A
   slow hip servo can miss the deadline; the spine then raises SERVO_STALL and keeps the hips powered until they
   arrive."

3. **Row "Stop button", Action column.** Replace "A second contact on the same button is sensed by the spine (GPIO,
   low while pressed)" with "A second contact on the same button, normally closed, is sensed by the spine (GPIO held
   low by the closed contact while released; high while pressed or if the sense wire breaks)". Append: "Bench test:
   pressing, and pulling the sense wire, each latch STOP_BUTTON."

4. **Row "Firmware update", Action column.** Replace "Physical button on the prototype; signed image in production" with
   "Prototype: only with the spine's BOOTSEL button held at power-up (hatch open); the USB reset paths are compiled
   out, so no program on the Pi can put the spine into its bootloader. Production: RP2350 secure boot, images signed
   with a key held off the robot, anti-rollback counter in one-time memory; the Pi cannot update the spine."

5. **Row "Cliff", Action column.** Replace "Brake at 2 m/s2, back off up to 20 mm, sit." with "Brake at 2 m/s2 (1.8
   in slope mode), back off up to 20 mm (standing only, inside the retrace allowance, after a bow or side stop; none
   after a stern stop; none without an allowance until the bench gate), sit." Append to the Limit column: "A sensor
   whose reading has not changed for 20 ms counts as giving no reading."

6. **New rows** (after "Cliff"):
   - "Wheel speed check | Either wheel's measured speed more than 50 mm/s from the command for 200 ms (longer than the
     longest brake, 100 ms) | Fault WHEEL_BUS; the travel cap counts the larger of measured and commanded travel.
     Figures confirmed on the hub-motor bench"
   - "Loop timing | Nominal 5 ms; design limit 7 ms. Mean period over the last 20 ticks above 7 ms, or one gap above
     15 ms | Fault INTERNAL: stop and sit"
   - "Power-up grace | Hip servos and hub motors have up to 500 ms after motor enable for their first answer; after it,
     50 ms of silence is a fault. Neck and head: no grace | Fault SERVO_BUS or WHEEL_BUS"
   - "Spine transmit queue | No room in the USB buffer for 100 ms | Link lost: the same as a lost heartbeat"

7. **Row "Joint speed (deg/s)" in the limit table** (it carries the posture rates). Append: "A sit counts as done only when both hips are measured within 3 deg
   of the sit angle; 300 ms after the planned arrival a lagging hip raises SERVO_STALL. A posture change brakes the
   wheels to rest before the hips move."

8. **Row "Knock" in the limit table, Limit column.** Append: "Spine figures: the 25 mm approach is 10 deg of N1; N1 is capped at
   0.40 N-m (13.6 % of stall) for the whole descent; contact is N1 1.0 deg behind its command or a load rise; the
   surface must be within 10 mm of the reach."

## Section 7.1 Processors (paragraph under the processor table)

9. **New sentence** after "Link to the brain: USB serial, framed and checksummed, 20 Hz heartbeat, plus one hardware
   brain-alive line.":
   "The spine's limit table is checked at every connection: HELLO_ACK carries a checksum of today's three limit
   tables and a second checksum over every other figure the spine acts on (hard joint limits and rest angles, named
   poses and body pitches, wheel radius and track, reflex and link timings, the revision C wheel, cliff and knock
   rules, and the loop, sit, wheel-check, transmit and power-up figures). The spine computes it at boot from the
   figures it was built with. If either differs from the brain's own, the brain refuses all motion, keeps eyes,
   lights and voice, and tells the owner."

10. **New sentence** (same paragraph): "The spine's loop runs every 5 ms; every timing figure is proven up to 7 ms,
    and the estimated loop on the chip is 6.5 ms, to be measured before the first powered bench test."

## Section 7.2 Block diagram

11. **Line "spine --MOTOR_ENABLE, in series with the stop button--> undercarriage rail switch"**: add below it
    "stop button second pole (normally closed) --sense--> spine GPIO (pull-up; high = pressed or broken wire)".

## Section 12. Prototype bill of materials (for the merge's BOM run)

12. **BOM line "Battery monitor, e-fuse, rail MOSFETs, fuses, stop button, power switch"**: unit and line 22 -> 24 USD
    (2-pole stop button, estimate, not quoted), if the merge accepts the cost; group and totals follow (see CTRL.md Q8).

## Section 17. Open decisions for the founder

13. **New entry** (next free number after the merge's 23): "Spine firmware signing: production spines accept only
    images signed with the company key, and the owner cannot reflash the safety controller (the owner-key promise in
    section 10.7 applies to the Pi's software). Alternative: allow an owner key for the spine too. Default: company key
    only. [Decide before the production board. Owner: founder.]"

14. **Section 10.7 sentence** "The owner can enrol their own signing key with a physical action; our key is held in
    escrow for release if security updates stop." Append: "This covers the brain's software. The spine (safety
    controller) accepts only company-signed images; its signing key is part of the same escrow."
