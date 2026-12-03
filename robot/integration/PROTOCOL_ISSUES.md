# Protocol issues found by the integration work

Places where `robot/protocol/PROTOCOL.md` (with messages.json and limits.json) does not decide a
behaviour, so the virtual controller (Python, `risha_brain.virtual_mcu`) and the C++ controller
(`risha_mcu_host`) each took a reading and the differential test sees two answers. I did not edit
the protocol package: another team owns it. Each entry says what the two sides do, which
differential scenarios show it, and a proposed wording for the protocol owners to accept or reject.

Tags I-1 to I-8 are the ones the differential test prints (`diff/run_diff.py`, table `KNOWN`).
Deviations from a clear rule are not here: they were fixed, see REPORT.md.

## I-1 STATE_CHANGE "reason of the cause" for command-caused and multi-cause transitions

- **Text**: section 10.3 says STATE_CHANGE carries the reason of its cause. It does not say what
  the cause is when a command makes the change (HALT, STOP, a motion that ends in its first tick),
  or when several causes act in one tick.
- **C++**: the reason is reset after each received command and the last one set in the tick wins.
  When R19 and R18 latch together the reason is BATTERY. A HALT that ends a wheel move gives
  MOVING>READY with reason NONE.
- **Virtual**: the transition after HALT carries HALTED, because the Python side also recomputes
  the state between ticks, right after the command (see py-4 in REPORT.md).
- **Seen in**: halt_mid_move.
- **Proposal**: "reason is the reason code of the reflex, fault or motion end that caused the
  change in this tick; NONE when a command caused it. With several causes, the highest-priority
  reflex row wins."

## I-2 Is the 200 ms MOTOR_ENABLE delay part of the sit?

- **Text**: section 13.1 says brake, move the hips down at 45 deg/s, then drop MOTOR_ENABLE 200 ms
  later. Section 8.4 ends the SIT motion "when seated". The worst-case figure of 1133 ms (firmware
  SPEC_ISSUES 14) excludes the 200 ms. S7 says "seated with motors off within 1.5 s".
- **C++**: the sit is complete, and MOTION_END is sent, when MOTOR_ENABLE goes low.
- **Virtual (before the fix)**: the sit ended when the hips arrived. The motors went off 200 ms
  later while the controller already accepted new commands. A STAND 595 ms after a battery reflex
  got OK on the virtual controller and ERR_BUSY on the C++ one.
- **Decision taken**: I read 13.1 as one sequence that ends with MOTOR_ENABLE low, and changed the
  virtual controller (fix py-2). The 1.5 s bound in S7 holds either way: both sides measure
  1230 to 1455 ms from the cause to seated with the motors off.
- **Proposal**: say explicitly that MOTION_END for SIT/TUCK and the end of a reflex sit come
  after MOTOR_ENABLE is low, and that the 1133 ms worst case covers the hips only.

## I-3 Odometry during posture changes

- **Text**: section 8.4 says a posture change is done "controlling the wheels as the change
  needs". Section 18.4 says the host build's odometry integrates the wheel speed.
- **C++**: the wheels are driven to compensate the hip swing, and the plant integrates that.
  STAND moves odometry x by about -15 mm, SIT to TALL by about -34 mm, and the hatch scenario by
  about -29 mm.
- **Virtual**: the wheels stay still during a posture change, so x does not change.
- **Seen in**: 32 of 44 scenarios in the final run. It is the only difference in 25 of them.
- **Result**: the distances agree once this drift is taken out (within 10 mm). A brain that
  expects "stand then go 400 mm" to end at x = 400 mm sees 384 mm on the C++ build. The quickstart
  ends at (-16, 400) on C++ and (0, 400) on the virtual controller.
- **Proposal**: say whether the compensation moves the robot over the floor, or only holds the
  wheel contact point in place. If the latter, it should not appear in odometry.

## I-4 TRAVEL_CAP: "reaches" or "never exceeds"

- **Text**: section 8.6 and row R7 end a velocity drive when travel "reaches" the cap. Section 9.4
  and S10 say travel "never exceeds" it (1000 mm).
- **Virtual**: it stops early, at 968 mm, so that braking ends at about 1000 mm. That is "never
  exceeds".
- **C++**: it reports TRAVEL_CAP at 1001 mm and then brakes. That is "reaches".
- **Numbers (velocity_travel_cap)**: MOTION_END a = 968 vs 1001 mm; TRAVEL_CAP at 3060 vs 3160 ms;
  final x without drift 1094 vs 1124 mm.
- **Proposal**: decide whether the cap bounds the distance at the decision or at standstill. If
  at standstill, the C++ side must plan the stop.

## I-5 REFLEX events for R10 (cliff) when seated, and when both rows trigger

- **Text**: R10 for a cliff while seated says "no motion". It does not say whether a REFLEX event
  with an empty mask is still sent, or whether there is one event per row or per tick.
- **Virtual**: sends REFLEX CLIFF mask 0 while seated. When the bow and stern rows trigger in the
  same tick it sends two REFLEX events (a=1, then a=4).
- **C++**: sends no REFLEX while seated, and one REFLEX with a=5 (both rows) in the same tick.
- **Seen in**: cliff_while_seated, both_rows_cliff.
- **Proposal**: "one REFLEX per tick per row group, a = the bitmask of sensors; none when the
  reflex has nothing to do."

## I-6 MOTION_END a for a posture change cut off by intent expiry

- **Text**: MOTION_END a is "the posture reached". A posture change abandoned part-way has no
  posture.
- **Virtual**: a = 5 (UNKNOWN).
- **C++**: a = 4 (TRANSITION).
- **Seen in**: cliff_bow_while_driving, velocity_travel_cap.
- **Proposal**: name the value. TRANSITION matches what STATE reports.

## I-7 SERVO_BUS fault: which joint, and ties for the hottest joint

- **Text**: FAULT_RAISED b is "the joint concerned". The text does not say what b is when the
  whole bus is silent, or which joint THERMAL_STEP names when several have the same temperature.
- **Virtual**: b = -1 when the whole bus is silent. In a temperature tie it took the hips (mask
  0x40, joint 6) until fix py-3 stopped the warming model in the host build.
- **C++**: b = 0 when the whole bus is silent. In a tie it takes the lowest index (mask 0x01,
  joint 0).
- **Seen in**: servo_bus_silent, thermal_steps (before fix py-3).
- **Proposal**: "-1 for the whole bus; ties go to the lowest joint index."

## I-8 Boot length

- **Text**: boot may last up to boot_max = 2000 ms.
- **C++**: spends about 275 ms in BOOT and answers HELLO with ERR_STATE meanwhile.
- **Virtual**: boots at once.
- **Effect**: both are allowed. A client that does not retry HELLO works on one and fails on the
  other. The brain's Link retries every 250 ms, so it works on both.
- **Proposal**: say that a client must retry HELLO during BOOT. Optionally add a boot time to
  limits.json for the host build.

## Smaller timing differences, inside what the protocol allows (not protocol issues)

- **T-1, turn end**: the C++ controller decelerates linearly, overshoots by 0.22 deg and reports
  b = 9022. The virtual controller creeps to exactly 9000 and finishes later. In turn_then_go the
  following go ends 2815 ms (virtual) vs 2785 ms (C++) after the mark, 30 ms apart. The tolerance
  is 25 ms.
- **T-2, tuck after tall**: the C++ tuck ends 10 to 30 ms later than the virtual one: seated with
  the motors off 2490 vs 2470 ms after the tuck, and 4030 vs 4000 ms in the tall-then-tuck total.
  Not root-caused. It crossed the 25 ms tolerance in the final run but not in the run before it.
