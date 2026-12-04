# MASTER_SPEC.md edits: control and timing lane (Q1 to Q12, Q21, Q22, Q24)

Each edit names its section in the revision C candidate `design/rev-c/MASTER_SPEC.md`, the text to find (where a row
changes) and the new text. The figures come from `ctrl.patch.json`; if the merge rebuilds rows from spec.json with
`merge_master.py`, the rows below are what that rebuild must produce.

## Section 10.3 The safety layer (limit table)

(Reconcile lane, 2026-12-04: edits 1, 2, 4, 5, 7, 8, 10, 12 and 14 corrected after the verifier; the values match the fixed `ctrl.patch.json` and `mind.patch.json`.)

1. **Row "Brain heartbeat lost", Action column.** Replace
   "(budget 1248 of 1500 ms). The 1.5 s runs from the last heartbeat the spine received: detection (lost_ms, 100 ms)
   plus sit_budget_ms.total (1248 ms) is 1348 ms, which must stay at or under the 1500 ms deadline (152 ms to spare)"
   with
   "(budget 1300 of 1500 ms). The 1.5 s runs from the last heartbeat the spine received: detection (lost_ms, 100 ms,
   two heartbeat periods: one missed beat brings the link down when the next beat is due and even slightly late) plus
   sit_budget_ms.total (1300 ms, tick allowance included) is 1400 ms, which must stay at or under the 1500 ms deadline
   (100 ms to spare at loop periods up to the 7 ms design limit). The budget is claimed only once the spine refuses
   wheels in TALL and enforces the arc rule". (Reconcile: "two missed 50 ms beats" was wrong; the verifier's test
   showed one missed beat is enough.)

2. **New sentence after the limit table** (a short paragraph "Brain-lost budget"):
   "Brain-lost budget: brake from the highest wheel speed allowed (0.18 m/s) at the lowest brake rate (1.8 m/s2,
   slope mode), 100 ms; hips from tall to sit at 45 deg/s, 958 ms; motors off 200 ms after the hips are measured at
   sit; six ticks of the 7 ms design-limit loop, 42 ms; total 1300 ms. In simulation the worst case revision C allows
   (tall, not moving, 7 ms loop) took 1288 ms from the last heartbeat. The budget holds only while the spine refuses
   wheels in TALL and enforces the arc rule: in simulation a spine that let the outer wheel reach 0.24 m/s in TALL took
   1428 ms. A slow or jammed hip servo can miss the deadline; the spine then raises SERVO_STALL, and motor enable goes
   low at the latest about 0.8 s after the planned arrival for a jammed hip, or 10 s for a slow one. Simulation only;
   nothing has run on hardware."

3. **Row "Stop button", Action column.** Replace "A second contact on the same button is sensed by the spine (GPIO,
   low while pressed)" with "A second contact on the same button, normally closed, is sensed by the spine (GPIO held
   low by the closed contact while released; high while pressed or if the sense wire breaks)". Append: "Bench test:
   pressing, and pulling the sense wire, each latch STOP_BUTTON."

4. **Row "Firmware update", Action column.** Replace "Physical button on the prototype; signed image in production" with
   "Prototype: only with the spine's BOOTSEL button held at power-up (reached only with the shell opened: factory and
   repair); the USB reset paths are compiled out, so no program on the Pi can put the spine into its bootloader.
   Production: RP2350 secure boot (signed images, key hash and anti-rollback counter in one-time memory: from memory,
   to confirm on the chip), images signed with a key held off the robot; the Pi cannot update the spine. Whether an
   owner may also enrol a key for the spine is an open decision for the founder."

5. **Row "Cliff", Action column.** Replace "Brake at 2 m/s2, back off up to 20 mm, sit." with "Brake at 2 m/s2 (1.8
   in slope mode), back off up to 20 mm (standing only, inside the retrace allowance, after a bow or side stop; none
   after a stern stop; none without an allowance until the bench gate), sit." Append to the Limit column: "A sensor
   whose reading counter has not advanced over two scheduled readings (20 ms at the 10 ms sampling) counts as giving
   no reading; cliff sensors are read on a 10 ms time base."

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
   of the sit angle; 300 ms after the planned arrival a lagging hip raises SERVO_STALL. Motor enable goes low at the
   latest when a hip has moved less than 1 deg in 500 ms, when the stall rule makes a hip limp, or 10 s after the
   planned arrival. A posture change brakes the wheels to rest before the hips move."

8. **Row "Knock" in the limit table, Limit column.** Append: "Spine figures: the 25 mm approach is 11 deg of N1
   (measured on the revision C 3D model, safety_limits.knock.approach_n1_deg); N1 is capped at 0.40 N-m (13.6 % of
   stall) for the whole descent; contact is N1 1.0 deg behind its command or a load rise; the knock is refused when
   the surface is more than 10 mm from the reach, and a surface more than about 2 mm below the reach is a harmless
   miss (N1 never goes past 73 deg)."

## Section 7.1 Processors (paragraph under the processor table)

9. **New sentence** after "Link to the brain: USB serial, framed and checksummed, 20 Hz heartbeat, plus one hardware
   brain-alive line.":
   "The spine's limit table is checked at every connection: HELLO_ACK carries a checksum of today's three limit
   tables and a second checksum over every other figure the spine acts on (hard joint limits and rest angles, named
   poses and body pitches, wheel radius and track, reflex and link timings, the revision C wheel, cliff and knock
   rules, and the loop, sit, wheel-check, transmit and power-up figures). The spine computes it at boot from the
   figures it was built with. If either differs from the brain's own, the brain refuses all motion, keeps eyes,
   lights and voice, and tells the owner."

10. **New sentence** (same paragraph): "The spine's loop runs every 5 ms. The brain-lost figures were measured in
    simulation at loops up to 7 ms; the edge-to-brake time at a 7 ms loop is about 53 ms by arithmetic (cliff
    readings up to 14 ms apart), inside the 60 ms the edge margins were simulated with, but not simulated. Cliff
    sensors are read on a 10 ms time base. The estimated loop on the chip is 6.5 ms, to be measured before the first
    powered bench test."

## Section 7.2 Block diagram

11. **Line "spine --MOTOR_ENABLE, in series with the stop button--> undercarriage rail switch"**: add below it
    "stop button second pole (normally closed) --sense--> spine GPIO (pull-up; high = pressed or broken wire)".

## Section 12. Prototype bill of materials (for the merge's BOM run)

12. **BOM line "Battery monitor, e-fuse, rail MOSFETs, fuses, stop button, power switch"**: unit and line 22 -> 24 USD
    only once the switch is quoted (cost 0 to 2 USD: the button may already have a spare normally-closed contact);
    group "Power and dock" and the prototype total follow. Until then the BOM is unchanged (see CTRL.md Q8).

## Section 17. Open decisions for the founder

13. **New entries** (numbered after the last entry; the text is the spec text in `ctrl.patch.json` `open_decisions[+]`):
    "Spine firmware signing: production spines accept only images signed with the company key, so owners cannot load their own safety-controller software (the owner-key promise in brain.no_brick then covers the Pi's software only); or an owner may enrol a key for the spine too. Default until decided: company key only for the spine, brain.no_brick text unchanged. [Decide before the production board. Owner: founder.]"
    and
    "Stop button sense contact: change it to normally closed so that a broken sense wire reads as 'pressed' (cost 0 to 2 USD a robot and up to about 2 g, to be quoted; CAD must check the 14 mm hole), or keep today's contact (the hardware cut is the same; only the software latch is lost if the wire breaks). Default: normally closed. [Decide before the spine carrier board. Owner: founder.]"

14. **Withdrawn by the reconcile lane.** Section 10.7 ("The owner can enrol their own signing key ...") stays as it is
    until the founder answers decision 13 / FOUNDER_DECISIONS_MIND.md M-1. Narrowing the owner's promise before then
    would decide the founder's question.
