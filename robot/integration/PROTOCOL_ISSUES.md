# Protocol issues found by the integration work

Places where `robot/protocol/PROTOCOL.md` (with messages.json and limits.json) did not decide a
behaviour, so the virtual controller (Python, `risha_brain.virtual_mcu`) and the C++ controller
(`risha_mcu_host`) each took a reading and the differential test saw two answers. I did not edit
the protocol package: another team owns it.

**Revision B status (protocol 2.0).** I-1 to I-8 are all **decided**: PROTOCOL.md section 19
("Rulings on the integration questions I-1 to I-8") settles each one, and the sections named in
each entry below now carry the rule. Both controllers follow every ruling: the differential test has
one scenario per ruling (`diff/scenarios_revb.py`, `i1_*` to `i8_*`), each with protocol checks run
on each side, and its table of known differences (`KNOWN` in `diff/run_diff.py`) is empty since 2026-12-04 (it held
only I-11, below).
I-9, I-10 and I-11 were found in this run. They are **decided** since 2026-12-19 (round 7): PROTOCOL.md
section 19 now writes each down as both controllers already behave (sections 8.1, 8.5, 10.1 and 18
item 6a carry the rule); no message, field, figure or limit changed and neither controller was edited.

The text under each decided entry is the original finding (protocol 1.0), kept for the record.

## I-1 STATE_CHANGE "reason of the cause" for command-caused and multi-cause transitions

- **Decided (revision B)**: PROTOCOL.md section 19 I-1, also written into 10.3 (EVENT table, row 5
  STATE_CHANGE), 13.2 (row order is the priority order) and 7.3 (a command's response comes before
  the STATE_CHANGE it causes). The reason is the highest-priority cause in row order; NONE when an
  accepted command caused the change. Checked by `i1_command_reason_none_and_two_causes` (agree).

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

- **Decided (revision B)**: section 19 I-2, also in 8.4 and 13.1. A commanded or reflex sit ends
  in the tick MOTOR_ENABLE goes low, 200 ms after the hips arrive; MOTION_END is sent then. This is
  the reading both sides already took. Checked by `i2_sit_ends_with_motors_off` (agree).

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

- **Decided (revision B)**: section 19 I-3, also in 8.1 (last bullet). The wheel compensation
  during a posture change is not odometry. Checked by `i3_posture_change_leaves_odometry`, and in
  every scenario by the rule in `diff/run_diff.py` (posture drift at most 5 mm on each side).
  Remaining: the C++ STATE `wheel_v_mm_s` shows the compensation speed (up to 24 mm/s during a
  stand) while the virtual controller shows 0. The odometry rule is met on both sides; STATE wheel
  speed is a measurement, so both readings are allowed (see I-10).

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

- **Decided (revision B)**: section 19 I-4, also in 8.6. "Never exceeds", measured at
  standstill: the stop is planned at 600 mm/s2 and MOTION_END TRAVEL_CAP is sent at rest. Checked by
  `velocity_travel_cap` and `i4_travel_cap_at_standstill` (agree; both at most 1000 mm).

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

- **Decided (revision B)**: section 19 I-5, also in 13.2 (after the table). One REFLEX per row
  reason in the tick the bit sets, also when seated (mask 0); rows setting together share one event
  with `a` = every sensor that meets the condition. Checked by `i5_cliff_events`, `cliff_while_seated`
  and `both_rows_cliff` (agree).

- **Text**: R10 for a cliff while seated says "no motion". It does not say whether a REFLEX event
  with an empty mask is still sent, or whether there is one event per row or per tick.
- **Virtual**: sends REFLEX CLIFF mask 0 while seated. When the bow and stern rows trigger in the
  same tick it sends two REFLEX events (a=1, then a=4).
- **C++**: sends no REFLEX while seated, and one REFLEX with a=5 (both rows) in the same tick.
- **Seen in**: cliff_while_seated, both_rows_cliff.
- **Proposal**: "one REFLEX per tick per row group, a = the bitmask of sensors; none when the
  reflex has nothing to do."

## I-6 MOTION_END a for a posture change cut off by intent expiry

- **Decided (revision B)**: section 19 I-6, also in 8.4. `a` = the posture STATE reports in that
  tick after its actions: TRANSITION (4) for an abandoned stand. Checked by
  `i6_abandoned_stand_reports_transition` (agree).

- **Text**: MOTION_END a is "the posture reached". A posture change abandoned part-way has no
  posture.
- **Virtual**: a = 5 (UNKNOWN).
- **C++**: a = 4 (TRANSITION).
- **Seen in**: cliff_bow_while_driving, velocity_travel_cap.
- **Proposal**: name the value. TRANSITION matches what STATE reports.

## I-7 SERVO_BUS fault: which joint, and ties for the hottest joint

- **Decided (revision B)**: section 19 I-7 (with 10.3 FAULT_RAISED `b`). `b` = -1 when more than
  one joint is concerned; thermal ties go to the lowest joint index. Checked by `i7_which_joint`,
  `servo_bus_silent` and `thermal_steps` (agree).

- **Text**: FAULT_RAISED b is "the joint concerned". The text does not say what b is when the
  whole bus is silent, or which joint THERMAL_STEP names when several have the same temperature.
- **Virtual**: b = -1 when the whole bus is silent. In a temperature tie it took the hips (mask
  0x40, joint 6) until fix py-3 stopped the warming model in the host build.
- **C++**: b = 0 when the whole bus is silent. In a tie it takes the lowest index (mask 0x01,
  joint 0).
- **Seen in**: servo_bus_silent, thermal_steps (before fix py-3).
- **Proposal**: "-1 for the whole bus; ties go to the lowest joint index."

## I-8 Boot length

- **Decided (revision B)**: section 19 I-8, also in 5.2 (HELLO retry every 250 ms while ACK
  ERR_STATE) and 18 (host build stays in BOOT exactly 300 ms). Checked by `i8_hello_during_boot`
  (agree).

- **Text**: boot may last up to boot_max = 2000 ms.
- **C++**: spends about 275 ms in BOOT and answers HELLO with ERR_STATE meanwhile.
- **Virtual**: boots at once.
- **Effect**: both are allowed. A client that does not retry HELLO works on one and fails on the
  other. The brain's Link retries every 250 ms, so it works on both.
- **Proposal**: say that a client must retry HELLO during BOOT. Optionally add a boot time to
  limits.json for the host build.

## I-9 (decided 2026-12-19) A WHEEL_MOVE that takes over a running wheel motion

- **Decided (round 7)**: PROTOCOL.md section 19 I-9, with the row "Superseded" in the 8.1 table and
  the 8.5 sentence that `a` and `b` count from acceptance: the reading taken below. Checked by firmware
  `integ_opposite_turn_brakes_first_then_turns` and `integ_straight_superseded_by_turn_or_reversal`
  and differential `b_opposite_turn_supersedes` (agree).

- **Text**: 8.1 says a new motion takes over the resources and the old one ends SUPERSEDED. It does
  not say how the wheels get from the old motion to the new one. The three stop kinds in the 8.1
  table (emergency, planned stop, planned slowing) do not list "superseded". 8.5 says MOTION_END `a`
  and `b` are "measured", but not from when.
- **What was wrong**: the C++ controller turned a 90 deg turn into a turn the other way in one tick
  set (the turn command flipped sign at once). Its output stage held the change to the brake rate,
  so the wheels then sped up the other way at 1800 mm/s2, three times the 600 mm/s2
  speed-up rule of 8.5, and the new turn ended about 4 deg short (b = -8518 cdeg for -9000). The
  virtual controller had the same fault for a turn replaced by a straight move (2600 mm/s2 slowing,
  1600 mm/s2 speeding up). Both were fixed (REPORT.md, cpp-4 and py-5), because 8.1 and 8.5 are
  clear on the rates.
- **Reading taken** (the safer one): the old motion is first brought to rest, or to the part the
  new motion keeps, at no more than the brake rate (2000 mm/s2); the new motion then speeds up at
  no more than 600 mm/s2. MOTION_END `a` and `b` of the new motion are measured from the moment it
  was accepted, so they include the run-out of the old one (about 1.3 deg of the old turn in
  `b_opposite_turn_supersedes`). Both controllers now do this and agree.
- **Proposal**: add a row "Superseded by a new wheel motion: brake the part the new motion does not
  keep at up to 2000 mm/s2, then speed up at 600 mm/s2" to the 8.1 table, and say in 8.5 that `a`
  and `b` count from acceptance.

## I-10 (decided 2026-12-19) STATE wheel speed in the tick a stop ends

- **Decided (round 7)**: PROTOCOL.md section 19 I-10 and 10.1: "at rest" is judged on the commanded
  speed; the STATE of the tick that sends the MOTION_END may still show the last reading (at most one
  tick of planned slowing, 3 mm/s); the next STATE shows 0; a client checks rest on a later STATE.
  Both controllers meet this (differential `i4_travel_cap_at_standstill`, agree). Since this entry was
  written the C++ controller also takes the wheel hold's share out of the reported speed
  (`firmware/core/src/motion.cpp`, the comment before `posture_v_mm_s_`), so the "up to 24 mm/s during
  a stand" below is history.

- **Text**: 10.1 says STATE `wheel_v_mm_s` is the wheel speed; I-6 says STATE reports the posture
  "after the tick's actions". It does not say whether `wheel_v_mm_s` is the speed measured at the
  start of the tick or the commanded speed after it.
- **C++**: `wheel_v_mm_s` is the measured speed at the start of the tick. In the tick that sends
  MOTION_END TRAVEL_CAP "at rest" (I-4), STATE still shows 2 mm/s; the next STATE shows 0. During a
  stand it shows the compensation speed of I-3 (up to 24 mm/s).
- **Virtual**: shows 0 in the tick the run ends, and 0 during a posture change.
- **Effect**: a client that checks "at rest" with the STATE of the same tick sees 2 mm/s on C++.
  The differential test checks the next tick on both sides (`i4_travel_cap_at_standstill`).
- **Proposal**: say that `wheel_v_mm_s` is the measured speed at the start of the tick, and that "at
  rest" for MOTION_END is judged on the commanded speed.

## I-11 (decided 2026-12-19) In which tick a SIM_INPUT takes effect in the host build

- **Decided (round 7)**: PROTOCOL.md section 18 item 6a and section 19 I-11 write down the C++ reading
  that both controllers follow since 2026-12-04 (the entry's last paragraph): the cliff and depth values
  of a SIM_INPUT are first read at the first sampling instant not earlier than the tick after the one
  that handled it; the virtual controller may apply the other inputs up to one tick sooner. Checked by
  differential `b_no_floor_bow_while_driving` and `b_cliff_two_readings` (agree).

- **Text**: section 18 item 6 says SIM_INPUT "replaces all simulated inputs at once"; item 4a says
  cliff readings and depth frames come in every tick whose `t_ms` is a multiple of 10. It does not
  say whether a SIM_INPUT that arrives between two ticks is seen by the next tick's readings.
- **C++**: the tick reads the simulated inputs first and handles received commands after, so a
  SIM_INPUT is seen from the tick after the one that handled it.
- **Virtual**: applies SIM_INPUT on receipt, so the next tick sees it.
- **Effect**: with readings only every 10 ms, a cliff or no-floor stimulus is sometimes judged one
  10 ms sample later on the C++ side. Measured over 10 repeats of `b_no_floor_bow_while_driving`
  and `b_cliff_two_readings`: reflex 15 to 25 ms after the stimulus on the virtual controller, 20
  to 25 ms on the C++ one; seated with motors off 1330 to 1340 vs 1350 ms. In one full run in four
  the seated time differed by 30 ms (1330 vs 1360), over the 25 ms tolerance of the differential
  test. Both sides meet every protocol rule (the reflex within the 45 ms edge-to-brake budget).
- **Classification**: the differential test reports a reaction-time gap of 26 to 35 ms as "known:
  I-11" (25 ms plus one 10 ms sample); anything larger is still unexplained.
- **Proposal**: say in section 18 that a SIM_INPUT takes effect at the next tick that reads inputs
  (the virtual controller's reading), so that both host builds sample the same values.
- **2026-12-04 (review/mind/FIXES-leftovers-brain.md item c)**: the virtual controller now takes the C++
  reading for cliff and depth values (they reach the readings from the tick after the one that handled
  the SIM_INPUT), so both controllers sample the same values in the same tick and the "known: I-11" entry
  is removed. Measured after the change: 11 cliff and depth scenarios plus servo_bus_silent, 3 runs each,
  33 of 33 agree, largest reaction gap 20 ms. The section 18 wording is still open; the proposal is now
  to write down the C++ reading (the tick after the one that handled it), which both follow.

## Smaller timing differences, inside what the protocol allows (not protocol issues)

Revision A notes. In this run neither crossed the 25 ms tolerance (see diff/RESULTS.md).

- **T-1, turn end**: the C++ controller decelerates linearly, overshoots by 0.22 deg and reports
  b = 9022. The virtual controller creeps to exactly 9000 and finishes later. In turn_then_go the
  following go ends 2815 ms (virtual) vs 2785 ms (C++) after the mark, 30 ms apart. The tolerance
  is 25 ms.
- **T-2, tuck after tall**: the C++ tuck ends 10 to 30 ms later than the virtual one: seated with
  the motors off 2490 vs 2470 ms after the tuck, and 4030 vs 4000 ms in the tall-then-tuck total.
  Not root-caused. It crossed the 25 ms tolerance in the final run but not in the run before it.
