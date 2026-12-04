# Differential test results (revision B, protocol 2.0)

Last full run: `python3 diff/run_diff.py` inside `run_all.sh`, 2026-12-04, ending 06:14 UTC (load
average 0.9 to 1.4 while it ran), in this container. 73 scenarios: the 44 earlier ones, 27 for revision B in
`diff/scenarios_revb.py`, and 2 added by the review fixes in `diff/scenarios_review.py`
(`r_telemetry_rates`, `r_joint_speed_caps`). Each ran once on a fresh virtual controller and a
fresh C++ host.

Result: **72 agree exactly. 1 known difference (servo_bus_silent, Q2). 0 unexplained.**

Retries: none (`"retried": null` for all 73). A scenario is run once more only when the test
client's own heartbeat gap reached 80 ms, which says the test machine stalled, not a controller.

"Agree" means every compared item matched within the tolerances in `run_diff.py`, and every
protocol check passed on each side separately: brake at most 2000 mm/s2, speed-up at most
600 mm/s2, speed and yaw caps, each joint at most 5 % over its speed cap (R2), STATE every 10 ms
and SENSORS every 100 ms within one 5 ms loop tick (S16), and each scenario's own `checks`. Final
joint positions are compared only when both sides have settled, within two loop ticks of travel at
the joint's cap (at least 1 deg).

Known differences:

- **I-11**: a reaction time 26 to 35 ms apart, only after a cliff or depth input the rig marked
  less than 50 ms before the reaction's stimulus, never for LINK_LOST. Not seen in this run.
- **Q2**: servo_bus_silent, motors off 270 to 330 ms later on the C++ host (this run: py 790 ms,
  cpp 1090 ms). It comes from firmware fix P-02 (review/mind/FIXES-firmware.md, proposal Q2); the
  host built from the firmware before that fix (6e0c314) agrees. The virtual controller in the
  brain package has not copied the change.

Reactions are in ms on each controller's own clock, from the stimulus.

| Scenario | Rows | Virtual (py) reactions, ms | C++ reactions, ms | Verdict | Differences |
|---|---|---|---|---|---|
| hello_limits_glide | 5.2, 9.2, 9.3, K8, S4, S5 |  |  | agree |  |
| body_none | 9.1, R20, S13, C5 |  |  | agree |  |
| body_wade | 9.1, R20, S13, C5 |  |  | agree |  |
| body_unknown | 9.1, R20, S13, C5 |  |  | agree |  |
| hello_wrong_version_and_no_link | 5.2, C2, S4 |  |  | agree |  |
| malformed_frames | 3.5, K7, S2 |  |  | agree |  |
| out_of_range_and_duplicates | 4, 6.3, 7.3 C3, 8.2, 8.3, S3, S9, K5 |  |  | agree |  |
| refusals_by_state | 7.3 C9 C10, 8.4, 11.2 |  |  | agree |  |
| stand_then_sit | 8.4, 13.1 | stand: MOTION_END:DONE 825, seated_motor_off 1890; sit: MOTION_END:DONE 1015, seated_motor_off 1020 | stand: MOTION_END:DONE 820, seated_motor_off 1880; sit: MOTION_END:DONE 1010, seated_motor_off 1010 | agree |  |
| tall_then_tuck | 8.4 TALL, TUCK | tall: MOTION_END:DONE 1490, seated_motor_off 3220; tuck: MOTION_END:DONE 2175, seated_motor_off 1680 | tall: MOTION_END:DONE 1485, seated_motor_off 3220; tuck: MOTION_END:DONE 2175, seated_motor_off 1680 | agree |  |
| go_forward_600 | 8.5, 11.4 | go: MOTION_END:DONE 3345 | go: MOTION_END:DONE 3340 | agree |  |
| turn_then_go | 8.5 turn | go: MOTION_END:DONE 3120 | go: MOTION_END:DONE 3125 | agree |  |
| reverse_speed_cap | 8.5 reverse cap, OK_CLAMPED |  |  | agree |  |
| intent_expiry | R8, 11.3, S9 | go_no_renew: MOTION_END:INTENT_EXPIRED 420 | go_no_renew: MOTION_END:INTENT_EXPIRED 425 | agree |  |
| lease_expiry | R9, 11.2, S9 | go_lease_600: MOTION_END:LEASE_EXPIRED 800 | go_lease_600: MOTION_END:LEASE_EXPIRED 800 | agree |  |
| halt_mid_move | 8.2 HALT | halt: MOTION_END:HALTED 200, wheels_zero 200 | halt: MOTION_END:HALTED 205, wheels_zero 210 | agree |  |
| stop_mid_move | 8.2 STOP, 13.1 | stop: MOTION_END:STOPPED 5, wheels_zero 130, seated_motor_off 1300 | stop: MOTION_END:STOPPED 5, wheels_zero 130, seated_motor_off 1300 | agree |  |
| hello_restart_mid_move | 5.2 restart, R17 | hello: MOTION_END:LINK_LOST 0, LINK_LOST:LINK_LOST 0, wheels_zero 100, seated_motor_off 840 | hello: MOTION_END:LINK_LOST 10, LINK_LOST:LINK_LOST 10, wheels_zero 110, seated_motor_off 850 | agree |  |
| heartbeat_loss_mid_move | 11.1, R17, S7, S8 | hb_stopped: MOTION_END:LINK_LOST 105, LINK_LOST:LINK_LOST 105 | hb_stopped: MOTION_END:LINK_LOST 105, LINK_LOST:LINK_LOST 105 | agree |  |
| tcp_close_mid_move | 2.5, 18.1, R17 |  |  | agree |  |
| brain_alive_line_low | 2.3, R17 BRAIN_ALIVE_LINE | alive_low: LINK_LOST:BRAIN_ALIVE_LINE 30, seated_motor_off 760 | alive_low: LINK_LOST:BRAIN_ALIVE_LINE 30, seated_motor_off 770 | agree |  |
| cliff_bow_while_driving | R10, back-off | cliff: MOTION_END:CLIFF 20, REFLEX:CLIFF 20, MOTION_END:INTENT_EXPIRED 1770, wheels_zero 120, seated_motor_off 1340 | cliff: MOTION_END:CLIFF 25, REFLEX:CLIFF 25, MOTION_END:INTENT_EXPIRED 1785, wheels_zero 130, seated_motor_off 1350 | agree |  |
| no_floor_stern_while_reversing | R11, back-off | no_floor: MOTION_END:NO_FLOOR 25, REFLEX:NO_FLOOR 25, wheels_zero 50, seated_motor_off 1270 | no_floor: MOTION_END:NO_FLOOR 25, REFLEX:NO_FLOOR 25, wheels_zero 50, seated_motor_off 1280 | agree |  |
| cliff_while_seated | R10 seated: bit only | cliff: REFLEX:CLIFF 15 | cliff: REFLEX:CLIFF 25 | agree |  |
| both_rows_cliff | R10 both rows: no back-off | cliff: MOTION_END:CLIFF 20, REFLEX:CLIFF 20, wheels_zero 120, seated_motor_off 850 | cliff: MOTION_END:CLIFF 30, REFLEX:CLIFF 30, wheels_zero 130, seated_motor_off 870 | agree |  |
| bumper_while_driving | R12 | bumper: MOTION_END:BUMPER 5, REFLEX:BUMPER 5, MOTION_END:DONE 1595, wheels_zero 100 | bumper: MOTION_END:BUMPER 15, REFLEX:BUMPER 15, MOTION_END:DONE 1610, wheels_zero 120 | agree |  |
| tilt_while_standing | R13 | tilt: REFLEX:TILT 110, REFLEX:SLOPE 510, seated_motor_off 840; level:  | tilt: REFLEX:TILT 110, REFLEX:SLOPE 510, seated_motor_off 850; level:  | agree |  |
| pickup_while_moving | R14 low acceleration, deferred sit | lifted: MOTION_END:HELD 70, REFLEX:HELD 70, wheels_zero 70; put_down:  | lifted: MOTION_END:HELD 75, REFLEX:HELD 75, wheels_zero 80; put_down:  | agree |  |
| grip_while_standing | R14 grip | grip: REFLEX:HELD 5; release:  | grip: REFLEX:HELD 10; release:  | agree |  |
| wheel_load_gone | R14 wheel load | load_gone: REFLEX:HELD 5 | load_gone: REFLEX:HELD 10 | agree |  |
| back_touch_while_driving | R15 | touch: MOTION_END:BACK_TOUCH 5, REFLEX:BACK_TOUCH 5, wheels_zero 100, seated_motor_off 840 | touch: MOTION_END:BACK_TOUCH 15, REFLEX:BACK_TOUCH 15, wheels_zero 120, seated_motor_off 850 | agree |  |
| hatch_open_while_standing | R16 | hatch: REFLEX:HATCH 10, seated_motor_off 1180 | hatch: REFLEX:HATCH 15, seated_motor_off 1190 | agree |  |
| battery_low_while_standing | R18 | battery_12pct: REFLEX:BATTERY 1010, BATTERY_STEP:BATTERY 1010, seated_motor_off 1740 | battery_12pct: REFLEX:BATTERY 1010, BATTERY_STEP:BATTERY 1010, seated_motor_off 1750 | agree |  |
| battery_critical | R19, fault BATTERY_CRITICAL | 9500mV: FAULT_RAISED:FAULT 1005, REFLEX:BATTERY 1005, BATTERY_STEP:BATTERY 1005, FAULT_CLEARED:NONE 2605, seated_motor_off 1010 | 9500mV: FAULT_RAISED:FAULT 1010, REFLEX:BATTERY 1010, BATTERY_STEP:BATTERY 1010, FAULT_CLEARED:NONE 2620, seated_motor_off 1010 | agree |  |
| thermal_steps | R5 SLOW, SIT, CUT; fault SERVO_OVERTEMP | 56C: THERMAL_STEP:THERMAL 10, MOTION_END:DONE 2820, seated_motor_off 3560; 63C: REFLEX:THERMAL 5, THERMAL_STEP:THERMAL 5, seated_motor_off 740; 69C: FAULT_RAISED:FAULT 5, THERMAL_STEP:THERMAL 5, FAULT_CLEARED:NONE 505 | 56C: THERMAL_STEP:THERMAL 10, MOTION_END:DONE 2820, seated_motor_off 3570; 63C: REFLEX:THERMAL 10, THERMAL_STEP:THERMAL 10, seated_motor_off 750; 69C: FAULT_RAISED:FAULT 15, THERMAL_STEP:THERMAL 15, FAULT_CLEARED:NONE 525 | agree |  |
| stop_button_while_driving | R21, fault STOP_BUTTON | button: MOTION_END:ESTOP 10, FAULT_RAISED:ESTOP 10, FAULT_CLEARED:NONE 510, wheels_zero 10, seated_motor_off 10 | button: MOTION_END:ESTOP 15, FAULT_RAISED:ESTOP 15, FAULT_CLEARED:NONE 540, wheels_zero 20, seated_motor_off 20 | agree |  |
| servo_bus_silent | R23, fault SERVO_BUS | silent: FAULT_RAISED:FAULT 60, FAULT_CLEARED:NONE 1605, seated_motor_off 790 | silent: FAULT_RAISED:FAULT 60, FAULT_CLEARED:NONE 1620, seated_motor_off 1090 | known: Q2 | reaction silent/seated_motor_off: py=790 ms cpp=1090 ms |
| wheel_bus_silent | R23, fault WHEEL_BUS | silent: FAULT_RAISED:FAULT 55, FAULT_CLEARED:NONE 1400, seated_motor_off 790 | silent: FAULT_RAISED:FAULT 60, FAULT_CLEARED:NONE 1410, seated_motor_off 800 | agree |  |
| body_removed | fault BODY_CHANGED (never clears) | removed: FAULT_RAISED:FAULT 5 | removed: FAULT_RAISED:FAULT 10 | agree |  |
| idle_sit_after_20s | R22 | standing_idle: REFLEX:IDLE 19950, seated_motor_off 20680 | standing_idle: REFLEX:IDLE 19945, seated_motor_off 20680 | agree |  |
| velocity_travel_cap | 8.6, R7 | run: MOTION_END:TRAVEL_CAP 4415, MOTION_END:INTENT_EXPIRED 5305 | run: MOTION_END:TRAVEL_CAP 4415, MOTION_END:INTENT_EXPIRED 5305 | agree |  |
| dock_and_leave | on_pad, DOCKED, ON_PAD inhibit, LEAVE_DOCK |  |  | agree |  |
| knock_and_no_surface | 8.7 KNOCK, C12 | knock: MOTION_END:DONE 2200 | knock: MOTION_END:DONE 2210 | agree |  |
| lights_and_stop_when_seated | 8.8, 8.2 STOP |  |  | agree |  |
| b_envelope_refusals | 8.12 C14, ERR_OUT_OF_ENVELOPE, ref_codec |  |  | agree |  |
| b_envelope_guard | 8.12 per-tick guard, OUT_OF_ENVELOPE (23) | h1_fast: MOTION_END:OUT_OF_ENVELOPE 75 | h1_fast: MOTION_END:OUT_OF_ENVELOPE 90 | agree |  |
| b_preen_left_then_sit | 8.4 PREEN_LEFT, SIT back along the line | posture: MOTION_END:DONE 465; sit: MOTION_END:DONE 475 | posture: MOTION_END:DONE 475; sit: MOTION_END:DONE 485 | agree |  |
| b_preen_right_from_stand_link_lost | 8.4 PREEN_RIGHT from stand; R17 returns to rest | posture: MOTION_END:DONE 1480, seated_motor_off 1020; hb_stopped: LINK_LOST:LINK_LOST 100 | posture: MOTION_END:DONE 1480, seated_motor_off 1020; hb_stopped: LINK_LOST:LINK_LOST 105 | agree |  |
| b_slope_rule | R24 SLOPE: 7 deg for 500 ms, clears under 6 deg for 500 ms | slope_8deg: REFLEX:SLOPE 510, seated_motor_off 1240; level: MOTION_END:DONE 1535 | slope_8deg: REFLEX:SLOPE 515, seated_motor_off 1250; level: MOTION_END:DONE 1525 | agree |  |
| b_slope_while_driving | R24 while moving: stop, sit; travel refused | slope: MOTION_END:SLOPE 510, REFLEX:SLOPE 510, wheels_zero 610, seated_motor_off 1340 | slope: MOTION_END:SLOPE 515, REFLEX:SLOPE 515, wheels_zero 620, seated_motor_off 1350 | agree |  |
| b_cliff_two_readings | R10 two readings 10 ms apart; single-reading glitch ignored | cliff: REFLEX:CLIFF 20, seated_motor_off 750 | cliff: REFLEX:CLIFF 25, seated_motor_off 760 | agree |  |
| b_no_floor_bow_while_driving | R10 NO_FLOOR (255 = no reading), back-off | no_floor: MOTION_END:NO_FLOOR 25, REFLEX:NO_FLOOR 25, wheels_zero 120, seated_motor_off 1340 | no_floor: MOTION_END:NO_FLOOR 25, REFLEX:NO_FLOOR 25, wheels_zero 130, seated_motor_off 1350 | agree |  |
| b_no_floor_while_seated | R10 NO_FLOOR seated: REFLEX with mask 0 (I-5) |  |  | agree |  |
| b_turn_rate_cap | 8.5/8.6 yaw cap 65 deg/s; halved at thermal SLOW |  |  | agree |  |
| b_opposite_turn_supersedes | 8.1 brake rule on every path: a turn replaced by one the other way | reverse_turn: MOTION_END:SUPERSEDED 0, MOTION_END:DONE 1575; turn_after_straight: MOTION_END:SUPERSEDED 0, MOTION_END:DONE 1775, wheels_zero 100; straight_after_turn: MOTION_END:SUPERSEDED 5, MOTION_END:DONE 1220 | reverse_turn: MOTION_END:SUPERSEDED 10, MOTION_END:DONE 1590; turn_after_straight: MOTION_END:SUPERSEDED 10, MOTION_END:DONE 1785, wheels_zero 110; straight_after_turn: MOTION_END:SUPERSEDED 10, MOTION_END:DONE 1220 | agree |  |
| b_planned_stop_ramp | 8.1 planned stop (HALT): ramp over 200 ms, MOTION_END at rest | halt: MOTION_END:HALTED 205, wheels_zero 210 | halt: MOTION_END:HALTED 205, wheels_zero 210 | agree |  |
| b_emergency_stop_step | 8.1 emergency stop (STOP from 250 mm/s): 2000 mm/s2 from the first tick | stop: MOTION_END:STOPPED 0, wheels_zero 130, seated_motor_off 860 | stop: MOTION_END:STOPPED 10, wheels_zero 140, seated_motor_off 870 | agree |  |
| b_floor_lost_brakes_to_200 | 8.5/8.1 floor confirmation lost at 250 mm/s: brake to 200 | halt: MOTION_END:HALTED 200, wheels_zero 200 | halt: MOTION_END:HALTED 200, wheels_zero 210 | agree |  |
| b_floor_not_confirmed_caps_move | 8.5 depth under 300 mm: WHEEL_MOVE at 250 clamped to 200 |  |  | agree |  |
| b_no_neck_gesture_during_estop | 8.1 C13: no neck gesture while an emergency stop lasts | cliff: MOTION_END:CLIFF 20, REFLEX:CLIFF 20, MOTION_END:DONE 1700, wheels_zero 120, seated_motor_off 1340 | cliff: MOTION_END:CLIFF 25, REFLEX:CLIFF 25, MOTION_END:DONE 1710, wheels_zero 130, seated_motor_off 1350 | agree |  |
| b_knock_profile | 8.7 knock profile, C12 surface |  |  | agree |  |
| b_knock_while_standing_refused | 8.7 only when seated |  |  | agree |  |
| b_stop_button_pulse_latches | R21 a short press latches STOP_BUTTON | press: FAULT_RAISED:ESTOP 5, FAULT_CLEARED:NONE 415, seated_motor_off 10 | press: FAULT_RAISED:ESTOP 10, FAULT_CLEARED:NONE 420, seated_motor_off 10 | agree |  |
| i1_command_reason_none_and_two_causes | 19 I-1 | battery_low_and_critical: FAULT_RAISED:FAULT 1010, REFLEX:BATTERY 1010, BATTERY_STEP:BATTERY 1010 | battery_low_and_critical: FAULT_RAISED:FAULT 1015, REFLEX:BATTERY 1015, BATTERY_STEP:BATTERY 1015 | agree |  |
| i2_sit_ends_with_motors_off | 19 I-2, 8.4 SIT, 13.1 | sit: MOTION_END:DONE 1010, seated_motor_off 1010; stop: seated_motor_off 740 | sit: MOTION_END:DONE 1010, seated_motor_off 1010; stop: seated_motor_off 740 | agree |  |
| i3_posture_change_leaves_odometry | 19 I-3, 8.1 |  |  | agree |  |
| i4_travel_cap_at_standstill | 19 I-4, 8.6, R7 |  |  | agree |  |
| i5_cliff_events | 19 I-5: seated mask 0; both rows one REFLEX |  |  | agree |  |
| i6_abandoned_stand_reports_transition | 19 I-6 |  |  | agree |  |
| i7_which_joint | 19 I-7: whole bus b = -1; thermal tie lowest index |  |  | agree |  |
| i8_hello_during_boot | 19 I-8, 18 item 3 |  |  | agree |  |
| r_telemetry_rates | S16 STATE 100 Hz, SENSORS 10 Hz (review I-5) |  |  | agree |  |
| r_joint_speed_caps | R1 soft range clamp, R2 joint speed caps (review I-5, B25) | move_H1: MOTION_END:DONE 310; move_H3: MOTION_END:DONE 70; move_T1: MOTION_END:DONE 75 | move_H1: MOTION_END:DONE 315; move_H3: MOTION_END:DONE 80; move_T1: MOTION_END:DONE 80 | agree |  |
