# Verification: Risha spine firmware, revision C (protocol 2.1)

Every number in the revision C part below was measured on 2026-12-16 in this container, while installing
revision C (`design/rev-c/APPLY.md` step 7) in a private copy. Machine: Linux x86-64, shared CPUs,
g++ 13.3, CMake 3.28, Python 3, arm-none-eabi-gcc 13 (no pico-sdk). `$S` is a scratch directory outside
the repository holding the private copy, its build and the logs.

**Nothing was run on hardware.** All of this is the control logic against a simulated robot.

## C. Revision C summary

| Check | Result |
|---|---|
| Full suite (`ctest`) | 187 of 187 pass (CHECK-MIND round 4.1, 2026-12-17: no test added or removed; `revc_edge_reflex_by_pose` also reads the reverse decision, `last_edge_backoff_dir() == -1`, of a moving bow trip, M405). Round 4: 187 of 187 (CHECK-MIND round 4, 2026-12-17: Release with ASan + UBSan; one test added, `revc_edge_observer_after_a_second_trip`, M304: the observer `last_edge_backoff_dir()` is cleared at each new trip and recorded before `start_reflex_sit`'s early return while held). Round 3: 186 of 186 (CHECK-MIND round 3, 2026-12-16: Release with ASan + UBSan, `ctest -j2`, 23.5 s; `revc_no_backoff_toward_a_row_with_no_floor_each_layer` now trips each side sensor too, M202; the observer `last_edge_backoff_dir()` moved into `start_reflex_sit`, M204; no test added or removed). Round 2: 186 of 186 (CHECK-MIND round 2, 2026-12-16, after SPEC_ISSUES C-14; Release, `ctest -j2`, 23.7 s; figures block below). Added by that round: `revc_no_backoff_toward_a_row_with_no_floor_each_layer` (M103); `revc_no_backoff_in_tall_each_layer` gained its whole-chain cases (M102). Before it: 185 of 185 (CHECK-MIND fix round, 2026-12-16, after SPEC_ISSUES C-13; Release, `ctest -j2`, 22.2 s; figures block below). The two added by that round: `revc_wheel_move_waits_the_start_settle_after_tall_to_stand` (M1, M5) and `revc_no_backoff_in_tall_each_layer` (M3). Before it: 183 of 183 (integration lane, after SPEC_ISSUES C-10, C-11, C-12; Release; 37.2 s). Before those fixes (Release with ASan + UBSan, `ctest -j1`, 38.4 s) the suite had 3 tests fewer, all passing: 106 tests unchanged, 42 rewritten, 1 rewritten under a new name, 27 new, 4 new header checks. The three added by the integration lane: `revc_state_speed_is_the_body_not_the_hold_hub`, `revc_timed_lights_end_in_the_tick_their_time_runs_out`, `revc_arc_to_spin_keeps_the_arc_cap_and_the_acceleration_rule` |
| Before this work (APPLY step 7 as written: the 3 diffs, the new protocol) | 27 of 149 failed |
| Compiler warnings, clean full build (every target has `-Werror`) | 0 (build exit 0) |
| `gen_headers.py` negative tests | limits.json with H2 3300, edge-to-brake 70 or single gap 15: each stops the build naming the figure; the unchanged copy generates |
| End-to-end smoke over TCP (`host_smoke.py`, speeds read from limits.json) | passes |
| Protocol scenarios over TCP (31, 3 times each) | 88 of 93 passed with the protocol vectors as bundled (2 scenarios whose vectors did not fit revision C, SPEC_ISSUES C-9). After the protocol fix of those vectors (integration lane, 2026-12-16): 92 of 93; the one miss was `scn_b_slope_rule` in one run (SLOPE_MODE event at 37.9 ms, window 0 to 25 ms), which then passed 3 of 3 run alone |
| Edge to brake, tick search (400 runs, 40 tick patterns the loop rule allows, 10 phases) | worst 54 ms = 29 ms (last reading before the edge to the first braking tick, measured) + 5 ms sensor latency + 20 ms reaction (spec 55 ms) |
| Cliff read schedule (3,001 tick sequences, gaps 1 to 10 ms) | no 10 ms mark ever skipped; a read at most 11 ms after its mark |
| Brain lost, every allowed driving case, 5, 6 and 7 ms ticks (180 runs) | worst 1,288 ms (tall, parked, 7 ms ticks); budget 1,400 ms |
| Brain lost, uneven ticks the loop rule allows (12 patterns, tall and standing at 180 mm/s) | worst 1,303 ms; spec 1,500 ms |
| Loop rule (Q1) | 5, 6, 7 ms and 6/7 alternating (6.5 ms): never INTERNAL; 8 ms: after 19 ticks (152 ms); 10 ms: 190 ms; one 11 ms gap: at once, one 10 ms gap: never |
| Rule removals (one per safety rule, in a copy, full suite each) | 46 rules: 46 caught (round 4 added M45 and M46, the two details of the observer, CHECK-MIND M304; a test aid, they move nothing). Before round 4: 44 rules: 44 caught (round 3 added M43, the forward back-off's stop on the side row, and M44, the sit given another decision than `edge_backoff_dir`'s; CHECK-MIND M202, M204). Before round 3: 42 rules: 42 caught (round 2 added M38 to M42, one layer each of the two edge rules, CHECK-MIND M102 and M103). Before round 2: 37 rules: 37 caught. (34 before the CHECK-MIND fix round, 2 of them surviving because another layer held the same limit; each layer now has its own test, and M35 to M37 are new) |
| Knock compiled out (robot build) | core builds with `RISHA_WITH_KNOCK=0` on the host and for Cortex-M33, 0 warnings, no knock code in it |

### C.1 Commands

```
$ cmake -S robot/firmware -B $S/build -DCMAKE_BUILD_TYPE=Release -DRISHA_SANITIZE=ON
$ cmake --build $S/build -j1 && (cd $S/build && ctest -j1)
# CHECK-MIND round 4, 2026-12-17 (Release, ASan + UBSan):
100% tests passed, 0 tests failed out of 187
# CHECK-MIND round 3, 2026-12-16 (Release, ASan + UBSan, ctest -j2): 186 of 186
# CHECK-MIND round 2, 2026-12-16, after SPEC_ISSUES C-14 (Release build, ctest -j2): 186 of 186
# CHECK-MIND fix round, 2026-12-16, after SPEC_ISSUES C-13: 185 of 185
# integration lane, 2026-12-16, after SPEC_ISSUES C-10 to C-12: 183 of 183
# before C-10 to C-12 (ASan + UBSan): every test passed, 3 fewer tests
Total Test time (real) =  38.40 sec
$ $S/build/risha_mcu_host --port 27391 --quiet & python3 robot/firmware/tools/host_smoke.py --port 27391
host smoke test passed
$ python3 robot/firmware/tools/run_scenarios.py --host $S/build/risha_mcu_host --repeat 3
88 of 93 scenario runs passed
# after the C-9 vectors were regenerated (integration lane, 2026-12-16), three runs: 31, 30 and 31 of 31
$ python3 robot/firmware/tools/gen_headers_negative.py --protocol robot/protocol --work $S/build --case h2_3300
gen_headers.py exit 1: AssertionError: limits.json env_h2_max_base_cdeg = 3300 but design/spec.json says 2900
PASS
```

(`edge_to_brake_70`: "limits.json cliff_edge_to_brake_ms = 70 but design/spec.json says 55";
`single_gap_15`: "limits.json rules_max_single_gap_ms = 15 but design/spec.json says 10". The copy keeps
its LIMITS_EXT stored values in step, so only the comparison with the spec can stop it.)

### C.2 Figures from `test_revc` (its own output)

```
146 LIMITS_EXT values in 6 pages; limits_ext_crc32 0x6B891F21 (generated 0x6B891F21)
one gap of 10 ms: INTERNAL not raised / one gap of 11 ms: INTERNAL latched
side row, standing: 34 mm floor, 54 mm tripped (trigger 53.8); tall: 53 mm floor, 74 mm tripped (trigger 73.0)
allowance 200 mm after 300 mm forward; retraced 150.1 mm; 49.9 mm left
reverse run with 80.2 mm allowance: ended RETRACE_LIMIT after 79.7 mm
heading drift 10 deg/s: allowance cleared after 305 ms (tolerance 3.0 deg)
arc asked 180 mm/s at 50 deg/s: top turn 29.4 deg/s, faster wheel 150 mm/s
slope mode on at the first 2.0 deg reading; off 505 ms after the slope fell under 1.5 deg
slope mode: top speed 120 mm/s, brake step 9 mm/s per 5 ms tick (1.8 m/s2), spin 29.4 deg/s
tall on a slope: lowered to STAND in 680 ms, ground travel -0.46 mm
drive sent as STAND was reached: wheels start 195 ms after
wheel hold, ground travel: sit to stand 0.13 mm, stand to tall -0.09 mm, tall to sit -0.06 mm, reflex sit 0.06 mm
  (tall to sit with the hubs at rest would roll the tyres 35.1 mm)
POSTURE TALL at 180 mm/s: wheels at rest 185 ms, hips start 195 ms
edge reflex: standing at 150 mm/s, bow trip: backed off 20.3 mm; side trip: 20.3 mm (CLIFF_SIDE);
  15 mm/s from rest (allowance 11.8 mm): 11.3 mm; parked bow: 0.0 mm; parked stern: forward 20.1 mm;
  tall parked, bow, stern or side: 0.06 mm, seated
side sensor stale: braking 15 ms, CLIFF_SENSOR 65 ms after its last reading
knock (host build): N1 capped from 61.0 deg (the approach start), largest step 0.05 deg per tick
jammed hip: motors off 1265 ms after the sit began (planned 957 + margin 300 + no progress 500)
Q12: hip silent after answering: SERVO_BUS 355 to 364 ms after MOTOR_ENABLE (silent from 300 ms);
  hub never answering: WHEEL_BUS 504 to 505 ms, also with the posture halted (grace 500 ms)
brain lost: stand_straight_confirmed 938, stand_straight_cap 924, stand_spin_cap 882, stand_arc_rule 924,
  stand_arc_asked_at_caps 924, tall_still 1288, slope_straight 918, slope_spin 870, slope_asked_at_caps 918,
  slope_entry_while_at_top 918 ms (worst of 18 runs each)
```

### C.3 Rule removals

Each line: one rule removed in a copy of the firmware (`$S/mut`, never the working tree), rebuild,
full suite, rule restored (`design/rev-c/apply/firmware/mutate.py`). After all of them the restored copy passes the full suite.

| # | Rule removed (in a copy) | Tests that fail (of the full suite) |
|---|---|---|
| M01 | G4 single loop gap above max_single_gap_ms latches INTERNAL | 6 of 179: safety.loop_overrun_latches_internal_fault, fixes.fix_p01_brain_lost_sit_finishes_at_every_tick_period, fixes.fix_p01_joint_move_stop_and_wheel_move_by_tick_period, fixes.fix_p08_c6_fault_latched_refuses_with_fault_active, and 2 more |
| M02 | Q1 20-tick window above its sum latches INTERNAL | 3 of 179: fixes.fix_p01_slow_loop_latches_internal_and_still_sits, fixes.fix_p01_late_ticks_latch_internal, revc.ctrl_q1_late_rule_by_period |
| M03 | cliff reads on the 10 ms time base | 8 of 179: safety.cliff_bow_stops_backs_off_and_sits, safety.cliff_no_reading_acts_as_cliff, revb.revb_cliff_needs_two_consecutive_readings, revb.revb_no_floor_needs_two_no_readings_and_mix_is_cliff, and 4 more |
| M04 | side row trips (CLIFF_SIDE) | 3 of 179: revc.revc_cliff_side_row_expected_floor_by_pose, revc.revc_edge_reflex_by_pose, revc.revc_stale_cliff_reading_counts_as_no_floor |
| M05 | stale cliff reading counts as no floor | 1 of 179: revc.revc_stale_cliff_reading_counts_as_no_floor |
| M06 | reverse refused unless a retrace (ERR_REVERSE_NOT_RETRACE) | 2 of 179: fixes.fix_p08_c8_battery_low_and_on_pad_block_wheels_without_their_flags, revc.revc_retrace_allowance_and_reverse_refused |
| M07 | retrace allowance at most 200 mm | 1 of 179: revc.revc_retrace_allowance_and_reverse_refused |
| M08 | retrace allowance cleared off heading (3 deg) or on slip | 1 of 179: revc.revc_retrace_cleared_by_turn_heading_and_tall |
| M09 | reverse run ends at the allowance (RETRACE_LIMIT) | 1 of 179: revc.revc_retrace_velocity_run_ends_at_the_allowance |
| M10 | arc limiter 30 deg/s | 1 of 179: revc.revc_arc_limiter_30dps_and_no_boost |
| M11 | WHEEL_* only in STAND (TALL refused) | 5 of 179: link.s2_check_order_and_refusal_changes_nothing, safety.heartbeat_loss_sits_within_1500ms_from_tall, revb.revb_brain_lost_from_tall_250_20_runs, revc.revc_wheels_refused_outside_stand, and 1 more |
| M12 | slope mode on at the first 2.0 deg reading | 6 of 179: safety.tilt_stops_and_sits, soak.soak_one_hour_random_valid_commands, revc.revc_slope_mode_on_at_once_off_after_persistence, revc.revc_slope_mode_speed_yaw_and_brake_caps, and 2 more |
| M13 | slope mode off only after 500 ms under 1.5 deg | 2 of 179: soak.soak_one_hour_random_valid_commands, revc.revc_slope_mode_on_at_once_off_after_persistence |
| M14 | slope mode speed cap 120 mm/s | 1 of 179: revc.revc_slope_mode_speed_yaw_and_brake_caps |
| M15 | slope mode spin cap 30 deg/s | 1 of 179: revc.revc_slope_mode_speed_yaw_and_brake_caps |
| M16 | slope mode brake 1.8 m/s2 | 1 of 179: revc.revc_slope_mode_speed_yaw_and_brake_caps |
| M17 | slope mode refuses TALL | 2 of 179: soak.soak_one_hour_random_valid_commands, revc.revc_slope_mode_tall_refused_and_tall_lowered |
| M18 | slope mode lowers TALL to STAND | 2 of 179: soak.soak_one_hour_random_valid_commands, revc.revc_slope_mode_tall_refused_and_tall_lowered |
| M19 | wheels wait 200 ms of a valid slope figure (settle) | 4 of 185 (fix round): safety.cliff_bow_stops_backs_off_and_sits, safety.cliff_no_reading_acts_as_cliff, revc.revc_wheel_start_settle_after_hip_move_and_imu_loss, revc.revc_wheel_move_waits_the_start_settle_after_tall_to_stand |
| M20 | wheel hold during every hip move | 9 of 185 (fix round): motion.wheel_compensation_during_hip_swing, fixes.fix_p07_cliff_backoff_distance_and_direction, fixes.fix_p07_backoff_stops_when_floor_again, fixes.fix_p07_backoff_stops_when_the_other_row_triggers, and 5 more |
| M21 | hips wait for the wheels to stop | 2 of 179: fixes.fix_p13_tall_while_driving_hips_wait_for_rest, revc.revc_hips_wait_for_the_wheels_posture |
| M22 | back-off in reverse only inside the retrace allowance | 1 of 179: revc.revc_edge_reflex_by_pose |
| M23 | back-off after a side-row stop too (bow or side row) | 1 of 179: revc.revc_edge_reflex_by_pose |
| M24 | parked bow trip: no back-off (bench gate shut) | 1 of 179: revc.revc_edge_reflex_by_pose |
| M25 | wheels move by themselves only standing (tall: held) | 1 of 185 (fix round): revc.revc_no_backoff_in_tall_each_layer (survived before, 0 of 179) |
| M26 | knock behind the bench gate | 2 of 179: revb.revb_knock_missed_tap_stops_tapping, revc.revc_knock_bench_gate |
| M27 | Q2 sit-done bound (no progress 500 ms / give up 10 s) | 1 of 179: fixes.fix_p02_slow_hip_servo_not_powered_off_raised |
| M28 | Q8 stop sense normally closed | 1 of 179: revc.revc_q8_stop_sense_normally_closed_default |
| M29 | Q12 never-answering hip/hub faults at the grace end | 1 of 180: revc.revc_q12_grace_end_without_a_posture_waiting |
| M30 | Q22 limits_ext_crc32 over the LIMITS_EXT values | 3 of 179: vectors.k8_limits_crc32, link.s4_hello_ack_report_and_version, revc.revc_q22_limits_ext_pages_and_crc |
| M31 | Q24 SIM_STATUS every 10 ms | 1 of 179: revc.revc_q24_sim_input_bits_and_sim_status |
| M32 | tall: no back-off (STAND-only rule and the tall figure 0 both removed) | 1 of 185 (fix round): revc.revc_no_backoff_in_tall_each_layer (survived before, 0 of 180) |
| M33 | tall: no back-off, all three layers removed (safety.cpp STAND-only rule, motion.cpp tall figure, controller.h config default) | 2 of 185 (fix round): revc.revc_edge_reflex_by_pose, revc.revc_no_backoff_in_tall_each_layer |
| M34 | Q21 brain lost: heartbeat_lost_ms then the reflex sit | 10 of 179: link.s8_commands_do_not_keep_the_link_alive, link.s16_telemetry_rates_and_counters, link.lights_follow_link, safety.heartbeat_loss_sits_within_1500ms_from_tall, and 6 more |
| M35 | tall: back-off figure from STAND alone (motion.cpp; CHECK-MIND F17) | 1 of 185: revc.revc_no_backoff_in_tall_each_layer |
| M36 | WHEEL_MOVE waits the wheel start settle (CHECK-MIND F24) | 1 of 185: revc.revc_wheel_move_waits_the_start_settle_after_tall_to_stand |
| M37 | a wheel hold braking out under a new drive is the posture's, not travel (C-13, CHECK-MIND M5) | 1 of 185: revc.revc_wheel_move_waits_the_start_settle_after_tall_to_stand |
| M38 | the edge reflex asks `edge_backoff_dir` (the decision inline without the posture check; C-14, CHECK-MIND M102) | 1 of 186 (round 2): revc.revc_no_backoff_in_tall_each_layer (survived before, 185 of 185) |
| M39 | no reverse back-off with the stern row off, layer 1 (C-14, M103) | 1 of 186 (round 2): revc.revc_no_backoff_toward_a_row_with_no_floor_each_layer (survived before) |
| M40 | no forward back-off with the bow or side row off, layer 1 (C-14, M103) | 1 of 186 (round 2): revc.revc_no_backoff_toward_a_row_with_no_floor_each_layer (survived before) |
| M41 | a reverse back-off stops when the stern row trips, layer 2 | 1 of 186 (round 2): fixes.fix_p07_backoff_stops_when_the_other_row_triggers |
| M42 | a forward back-off stops when the bow or side row trips, layer 2 (C-14, M103) | 1 of 186 (round 2): revc.revc_no_backoff_toward_a_row_with_no_floor_each_layer |
| M43 | a forward back-off stops when a side sensor trips, layer 2 (C-14, CHECK-MIND M202) | 1 of 186 (round 3): revc.revc_no_backoff_toward_a_row_with_no_floor_each_layer (survived before, 186 of 186) |
| M44 | the sit is given `edge_backoff_dir`'s decision (an inline one without the posture check, observer set from the decision; C-14, CHECK-MIND M204) | 1 of 186 (round 3): revc.revc_no_backoff_in_tall_each_layer (survived before, 186 of 186) |
| M45 | the reflex clears the observer at each new trip (CHECK-MIND M304, the check's S11; a test aid, it moves nothing) | 1 of 187 (round 4): revc.revc_edge_observer_after_a_second_trip (survived before, 186 of 186) |
| M46 | the observer is recorded before `start_reflex_sit`'s early return while held (CHECK-MIND M304; a test aid, it moves nothing) | 1 of 187 (round 4): revc.revc_edge_observer_after_a_second_trip |
| M47 | the observer records the reverse decision too (CHECK-MIND M405, the re-check's F01; a test aid, it moves nothing) | 1 of 187 (round 4.1): revc.revc_edge_reflex_by_pose (survived before: 187 of 187, the re-check's F01) |

The table was run before two late fixes (SPEC_ISSUES C-8 and C-9: the ERR_POSTURE detail value and the REFLEX `b` of a stale sensor), which change no rule's condition; M28 and M33 were run again with the bundled `mutate.py` on the fresh copy made from the bundle (REGENERATE.md section 5).

Before the CHECK-MIND fix round, M25 and M32 survived because the same limit is held twice more: the tall
back-off figure is 0 both in the generated rules and in the build configuration's default
(`BuildConfig::backoff_mm`), and only M33 (all three removed) made `revc_edge_reflex_by_pose` fail. The fix round
gave each layer its own test (`revc_no_backoff_in_tall_each_layer`: the decision, now `edge_backoff_dir`, and the
figure, `backoff_limit_mm`) and re-ran M19, M20, M25, M32, M33 and the new M35 to M37 with the bundled `mutate.py`
(Release with ASan + UBSan, full suite each; 8 of 8 caught; the restored copy passes 185 of 185). An earlier M29 (Q12) survived because the posture's own
500 ms power-up wait raised the same fault; the new test `revc_q12_grace_end_without_a_posture_waiting`
halts the posture first and catches it.

### C.4 Not done here

- The chip image: no pico-sdk in this container, so `targets/rp2350` was not linked and the image check
  did not run. The portable core cross-compiles (Cortex-M33, `-Werror`, knock off).
- Nothing on hardware. Timing on the chip was not measured.

### C.5 The builds behind the newest figures (round 6, added 2026-12-19)

The newest round in the full-suite row above (CHECK-MIND round 4.1) does not say which build it ran. This section
names the two revision C builds that the records of 2026-12-18 hold. It adds no new measurement: each figure is
copied from the record named beside it. No file under `firmware/` has changed since the landing commit (`git log`
shows no later commit for `robot/firmware`).

- **The landing's host build (2026-12-18, the official files).** `cmake -S firmware -B $B -DCMAKE_BUILD_TYPE=Release`
  with the memory-error detectors on (`RISHA_SANITIZE:BOOL=ON`, read from the build's `CMakeCache.txt`), then
  `ctest`: "100% tests passed, 0 tests failed out of 187" (Total Test time 36.62 sec); "host smoke test passed";
  the protocol scenarios over TCP, 3 repeats: "93 of 93 scenario runs passed". Record:
  `design/rev-c/landing/landing.log` lines 225 to 236 and 255 (blocks `s03a_firmware` and `s03b_scenarios`),
  summed up in `design/rev-c/landing/LANDING-RECORD.md` line 29.
- **The production chip image (round 6, built 2026-12-18 in a scratch folder; the image is not kept).** pico-sdk tag
  2.1.1 (commit `bddd20f928ce76142793bef434d4f75f4af6e433`), arm-none-eabi-gcc 13.2.1 (package 15:13.2.rel1-2),
  cmake 3.28.3, `-DPICO_BOARD=pico2` (platform rp2350-arm-s), `-DCMAKE_BUILD_TYPE=Release`. No picotool was
  installed, so the SDK built one from source; it reports itself as "picotool v2.3.2-develop", built without USB
  support. cmake exit 0, make exit 0 (40 s at `-j3`), 0 compiler warnings (one CMake note that picotool is built
  from source), and the image check: "check_image: no USB reset path, no test-only handler". Size
  (`arm-none-eabi-size`): text 113,548 bytes, data 0, bss 13,440 (revision B: 109,044 bytes, section 5). sha256:
  `risha_spine.uf2` `8f9707a0a6a2ee1a907f78ff80ad2ee64cc6c176208a798b2afd82251b92f122`, `risha_spine.elf`
  `2f31772be2f2bb175e0fa9ce65e77aeccc894066847a5cbfee06135bcb6c2d26`, `risha_spine.bin`
  `ff2eff2e369b63b5b2b7d71a850df0130dc04d8058c34f48e2e4198ec705f0ac`. Log:
  `design/rev-c/round6/evidence-open/chip_image_build.log`; record: `design/rev-c/round6/ROUND-6-OPEN.md` row 17.
  The review `design/rev-c/round6/CHECK-OPEN-6.md` (row 17) built it again the same way: the `.uf2` and `.bin` are
  the same bytes; the `.elf` differs (`d7c5740d...`) because it carries the build folder's path in its debug data.
- **This image has never run on a chip.** It was not flashed; nothing was measured on hardware; there is no timing on
  the chip. The drivers under `targets/rp2350/` are written without hardware and marked "untested on hardware"
  (`README.md`). C.4's first point (no pico-sdk on 2026-12-16) is the record of that day; its second point still holds.

The sections below are the revision B verification (2026-12-04), kept as history. Their figures are
revision B figures unless section 1's generated block says otherwise: that block was regenerated on
2026-12-16 by `make_figures.py` from the revision C build.

# History: revision B (protocol 2.0), with the review fixes

## 0. Summary

| Check | Result |
|---|---|
| Full test suite, memory-error detectors on (ASan + UBSan, Debug) | 149 of 149 pass (28.4 s) |
| Full test suite, fast build, no detectors (Release) | 149 of 149 pass |
| Compiler warnings (host and chip builds; warnings are errors in the core) | 0 |
| Fuzz: 1,000,000 random frames into the decoder; 1,000,000 frames with a valid CRC against an oracle; 1,000,010 framed random commands into the controller | No crash, no memory error, 0 wrong verdicts, 0 outputs outside a limit, with and without detectors |
| One-hour simulated soak (720,000 ticks of 5 ms), with and without detectors | 0 outputs outside a limit at any tick |
| Protocol behaviour scenarios (21, from `protocol/vectors.json`), over TCP, 3 times each | 63 of 63 runs pass |
| End-to-end smoke test over TCP | passes |
| The 37 new tests against the old core (scratch copy, new tests and simulator) | 12 fail (P-01, P-02, P-04, P-07, P-13, P-14, P-17); the rest guard rules the old code already kept, shown by the rule-breaking edits |
| Rule-breaking edits (one edit per run, full suite): 43 edits | 41 make a test fail; 2 survive because another layer still holds the limit (section 2) |
| Brain lost, tall pose, top speed, 5 ms ticks | 1,395 ms in simulation; over TCP min 1,400.2, median 1,400.8, max 1,405.0 ms (3 runs of 20). Limit 1,500 ms. Not the worst case: see section 6 |
| Cross-compile for the real chip (RP2350, Pico 2 board) | builds, 0 warnings, 109,044 bytes; the image check passes |

## 1. Build, the full suite, and the measured figures

```
$ cmake -S robot/firmware -B $W/asan -DCMAKE_BUILD_TYPE=Debug       # detectors on (default)
$ make -C $W/asan -j3 && (cd $W/asan && ctest -j2)
100% tests passed, 0 tests failed out of 149
Total Test time (real) =  28.43 sec

$ cmake -S robot/firmware -B $W/rel -DRISHA_SANITIZE=OFF -DCMAKE_BUILD_TYPE=Release
$ make -C $W/rel -j3 && python3 robot/firmware/tools/make_figures.py --build $W/rel
```

Revision B had 111 tests (108 in its own record, plus 3 integration tests). The 38 new ones are the
37 in `test_fixes` and 1 in `test_fuzz` (valid-CRC frames). No test was removed. One was tightened:
`revb_yaw_rate_cap_applied_by_controller_at_slow_step` used to allow 1.5 deg/s over the SLOW cap; it
now allows none (the figure is 31.8 deg/s against a 32.5 cap).

<!-- BEGIN GENERATED FIGURES (tools/make_figures.py) -->
```
Generated 2026-12-17 from build (06:26:52 up 22 min,  0 user,  load average: 3.37, 2.70, 1.54)
ctest: 187 of 187 pass
test_vectors        12 test(s), 0 failed
  171 frame vectors
  10 limit vectors compared
  35 envelope vectors, 11 through check C14
test_link           12 test(s), 0 failed
test_safety         41 test(s), 0 failed
  H1 0 -> 90 deg took 300 ms (cap gives 300)
  stall to limp: 105 ms (spec 100)
  0 -> 180 mm/s took 295 ms (cap gives 300)
  STOP: wheels at rest after 85 ms (spec 100), seated 740 ms later
  velocity run ended at 999.0 mm, at rest at 999.0 mm
  lease ran out 2185 ms after LEASE
  cliff bit after 15 ms, seated after 1315 more ms
  tilt detected after 105 ms (spec 100)
  held after 65 ms (spec 60); released after 1005 ms
  link lost 100 ms after last heartbeat (tick 55); seated 1170 ms after loss (limit 1500)
test_motion         10 test(s), 0 failed
  sit to stand: 815 ms (spec 800)
  compensation peak rim speed 24 mm/s
  asked 300 mm: reported 300, plant moved 300.2 mm
test_state_machine  2 test(s), 0 failed
  320000 checks of the table; transition coverage 43/49
  not exercised: BOOT->READY BOOT->MOVING BOOT->DOCKED FAULT->SAFE_SIT ESTOP->SAFE_SIT ESTOP->MOVING
  matrix (rows from, columns to):
  BOOT           0     67      0      0      6      0      1      4
  SAFE_SIT       0      0    153      3    239     38    114    131
  READY          0    257      0    349    113    134     61     79
  MOVING         0     64    314      0     23     27     15     15
  HELD           0    233     57     83      0     39    208    191
  DOCKED         0     65     94     22     47      0     25     17
  FAULT          0      0     65      1     58      6      0    320
  ESTOP          0      0    315      0    330     26     39      0
  reachable transitions covered: 43/43
test_revb           28 test(s), 0 failed
  second reading 15 ms after the first; reflex then
  floor lost: at 150 mm/s after 20 ms
  HALT: at rest after 185 ms, first tick -1 mm/s
  STOP: at rest after 85 ms, first tick -10 mm/s
  top turning rate 49.3 deg/s
  SLOW step: top turning rate 24.7 deg/s (cap 25.0)
  rest to preen_left 470 ms; return within 1 cdeg of the line
  where the time goes (ms from the last heartbeat): link lost 100, wheels at 0 mm/s 100, hips start 110, hips at the sit angle 1065 (43.1 deg at 45 deg/s), MOTOR_ENABLE low 1270
  tall, parked: last heartbeat to seated, motors off: min 1270 ms, median 1270 ms, max 1270 ms (budget 1400 ms, limit 1500 ms)
  where the time goes (ms from the last heartbeat): link lost 100, wheels at 0 mm/s 185, hips start 200, hips at the sit angle 720 (23.6 deg at 45 deg/s), MOTOR_ENABLE low 925
  standing at the top speed: last heartbeat to seated, motors off: min 925 ms, median 925 ms, max 925 ms (budget 1400 ms, limit 1500 ms)
test_integration    3 test(s), 0 failed
  top turning rate 49.34 deg/s (cap 50), at SLOW 24.67; 180 deg turn reported b = 18008 cdeg
  slowing 1800, speeding up 400 mm/s2; second turn b = -8923 cdeg
  variant 0: slowing 1800, speeding up 400 mm/s2; a = 106 mm, b = 4514 cdeg
  variant 1: slowing 1800, speeding up 400 mm/s2; a = 99 mm, b = 0 cdeg
  variant 2: slowing 1800, speeding up 400 mm/s2; a = 100 mm, b = 89 cdeg
test_fixes          37 test(s), 0 failed
  tick  5 ms: brain lost tall and parked, seated with motors off 1270 ms after the last heartbeat; measured hips -10.1 deg at motors off (sit -10.1)
  tick  5 ms: brain lost standing at the top speed, seated with motors off 925 ms after the last heartbeat; measured hips -10.1 deg at motors off (sit -10.1)
  tick  6 ms: brain lost tall and parked, seated with motors off 1278 ms after the last heartbeat; measured hips -10.1 deg at motors off (sit -10.1)
  tick  6 ms: brain lost standing at the top speed, seated with motors off 936 ms after the last heartbeat; measured hips -10.1 deg at motors off (sit -10.1)
  tick  7 ms: brain lost tall and parked, seated with motors off 1288 ms after the last heartbeat; measured hips -10.1 deg at motors off (sit -10.1)
  tick  7 ms: brain lost standing at the top speed, seated with motors off 938 ms after the last heartbeat; measured hips -10.1 deg at motors off (sit -10.1)
  tick 10 ms: brain lost tall and parked, seated with motors off 1280 ms after the last heartbeat; measured hips -10.1 deg at motors off (sit -10.1)
  tick 10 ms: brain lost standing at the top speed, seated with motors off 940 ms after the last heartbeat; measured hips -10.1 deg at motors off (sit -10.1)
  tick 15 ms: INTERNAL latched (one gap above 10 ms)
  tall and parked, ticks of  5 ms from the moment of loss: seated 1270 ms after the last heartbeat, INTERNAL not raised
  standing at the top speed, ticks of  5 ms from the moment of loss: seated 925 ms after the last heartbeat, INTERNAL not raised
  tall and parked, ticks of  6 ms from the moment of loss: seated 1277 ms after the last heartbeat, INTERNAL not raised
  standing at the top speed, ticks of  6 ms from the moment of loss: seated 938 ms after the last heartbeat, INTERNAL not raised
  tall and parked, ticks of  7 ms from the moment of loss: seated 1288 ms after the last heartbeat, INTERNAL not raised
  standing at the top speed, ticks of  7 ms from the moment of loss: seated 937 ms after the last heartbeat, INTERNAL not raised
  tall and parked, ticks of 10 ms from the moment of loss: seated 1285 ms after the last heartbeat, INTERNAL latched
  standing at the top speed, ticks of 10 ms from the moment of loss: seated 940 ms after the last heartbeat, INTERNAL latched
  6 and 7 ms ticks: no fault in 2000 ticks; 8 ms ticks: INTERNAL after 14 ticks (112 ms)
  tick  5 ms: H1 asked 90 deg reached 90.0 deg in 300 ms; STOP from the top speed 8.6 mm in 90 ms; WHEEL_MOVE 300 mm moved 300.3 mm
  tick  6 ms: H1 asked 90 deg reached 90.0 deg in 300 ms; STOP from the top speed 8.6 mm in 90 ms; WHEEL_MOVE 300 mm moved 300.4 mm
  tick  7 ms: H1 asked 90 deg reached 90.0 deg in 301 ms; STOP from the top speed 8.7 mm in 91 ms; WHEEL_MOVE 300 mm moved 300.5 mm
  tick 10 ms: H1 asked 90 deg reached 90.0 deg in 300 ms; STOP from the top speed 9.0 mm in 90 ms; WHEEL_MOVE 300 mm moved 300.8 mm
  hip servo ideal: motors off after 1170 ms with the measured hips at -10.1 deg (sit -10.1); SERVO_STALL not raised
  hip servo 30 deg/s: motors off after 1550 ms with the measured hips at -10.1 deg (sit -10.1); SERVO_STALL at 1265 ms
  hip servo 20 deg/s: motors off after 2215 ms with the measured hips at -10.1 deg (sit -10.1); SERVO_STALL at 1265 ms
  hip servo 5 deg/s: motors off after 8230 ms with the measured hips at -8.1 deg (sit -10.1); SERVO_STALL at 1265 ms
  hip servo 1 deg/s: motors off after 1510 ms with the measured hips at 31.5 deg (sit -10.1); SERVO_STALL at 1265 ms
  POSTURE SIT with 5 deg/s hips: motors off after 4325 ms at -8.1 deg
  encoders stuck at 0, WHEEL_VELOCITY 180 mm/s: WHEEL_BUS after 290 ms, plant moved 32 mm
  encoders 20 % low: velocity run ended after 5845 ms, plant moved 999.0 mm (cap 1000 mm)
  port stopped reading: its buffer full 25 ms later, link loss 100 ms after that (limit 100); 120 frames written whole, 0 bad; seated 815 ms later
  slow reader (4 bytes/ms): 165 frames written, 246 dropped, link kept
  bow edge at 150 mm/s: reversed 20.1 mm (limit 20), at up to 50 mm/s
  floor again when the back-off starts: reversed 0.1 mm
  stern edge when the back-off starts: reversed 0.2 mm
  allowance stand 10 mm, tall 0 mm: reversed 10.1 mm standing, 0.0 mm tall
  thermal SLOW: forward top 90 mm/s (cap 90), reverse -25 mm/s (cap 25)
  WHEEL_VELOCITY 0 -> 180 mm/s took 300 ms, largest step 3 mm/s per tick
  hub motor silent: WHEEL_BUS after 55 ms; hip silent 300 ms after power-up: SERVO_BUS 355 ms after MOTOR_ENABLE
  hub motor silent from power-up: WHEEL_BUS 505 ms after MOTOR_ENABLE
  brain lost at 180 mm/s: wheels at rest 165 ms, hips start 180 ms
  knock against a surface at 60 deg: command 61.00 deg at contact, highest 64.00 deg
  POSTURE TALL at 250 mm/s: wheels at rest 190 ms, hips start 195 ms (wheel 0 mm/s then)
  cliff sensor stuck on its last reading: CLIFF_SENSOR after 70 ms
  thermal SLOW: back-off reversed 20.0 mm at up to 25 mm/s (cap in force 25)
test_fuzz           3 test(s), 0 failed
  1000000 frames: 251884 accepted, 835597 rejected (oversize 64923 truncated 0 stuffing 495912 short 2859 crc 271903 unknown 0 direction 0 length 0)
  1000000 frames with a valid CRC: accepted 236319, unknown id 291621, wrong direction 265129, bad length 206931; verdicts differing from PROTOCOL.md 3.5: 0
  1000016 frames in 400061 bursts over 10 rigs; states seen mask 0xfe; output violations 0
test_soak           1 test(s), 0 failed
  720000 ticks = 3600 s simulated; 1603 behaviours; 175 hazards; 16 faults cleared; 6 link losses
  time in state: BOOT 0 s SAFE_SIT 0 s READY 2025 s MOVING 1145 s HELD 24 s DOCKED 38 s FAULT 365 s ESTOP 2 s
  reflexes by reason: 8:11 10:23 11:11 12:25 13:11 14:9 17:1 18:265 22:12 24:9 26:28
  command results: 0:355 20:29 22:2 25:48 26:1 100:85 118:39 120:1 122:5 125:12 200:94 218:27 220:1 222:5 225:6 300:26 301:7 400:20 401:7 420:1 500:33 600:14 601:7 620:2 622:12 625:15 631:73 700:20 701:5 720:2 722:9 725:19 731:76 800:24 801:6 820:2 822:8 825:18 831:85 900:46 920:1 922:2 925:12 926:81 1000:122 1100:138
  travelled 11.5 m; battery min 15 %; hottest servo 68 C; highest thermal step 3
  output-limit violations 0
  Controller::tick() wall time over 723835 ticks: mean 4.75 us, p99 12.15 us, p99.99 126.87 us, worst 2764.21 us
  sizeof(Controller) 8992 bytes, sizeof(SimHal) 496 bytes
test_revc           34 test(s), 0 failed
  146 LIMITS_EXT values in 6 pages; limits_ext_crc32 0x6B891F21 (generated 0x6B891F21)
  one gap of 10 ms: INTERNAL not raised
  one gap of 11 ms: INTERNAL latched
  Q1 P 5 ms: INTERNAL never after 2000 ticks (10000 ms)
  Q1 P 6 ms: INTERNAL never after 2000 ticks (12000 ms)
  Q1 P 7 ms: INTERNAL never after 2000 ticks (14000 ms)
  Q1 P 8 ms: INTERNAL latched after 19 ticks (152 ms)
  Q1 P 10 ms: INTERNAL latched after 19 ticks (190 ms)
  Q1 P 6/7 alternating: INTERNAL never after 4000 ticks
  Q1 P 7/9 alternating (mean 8): INTERNAL latched after 19 ticks
  3001 tick sequences, 120236 reads: no mark skipped; a read at most 11 ms after its mark, 21 ms after the read before
  400 runs over 40 tick patterns and 10 phases: last reading before the edge to braking at most 29 ms; + latency 5 + reaction 20 = edge-to-brake 54 ms (spec 55 ms); worst pattern starts 2 10 6 1 2 4 (phase 0)
  standing, side reading 34 mm (floor 33.8, trigger 53.8): floor
  standing, side reading 54 mm (floor 33.8, trigger 53.8): tripped
  tall, side reading 53 mm (floor 53.0, trigger 73.0): floor
  tall, side reading 74 mm (floor 53.0, trigger 73.0): tripped
  allowance 200 mm after 300 mm forward; retraced 150.1 mm; 49.9 mm left
  reverse run with 80.2 mm allowance: ended RETRACE_LIMIT after 79.7 mm
  heading drift 10 deg/s: allowance cleared after 305 ms (tolerance 3.0 deg)
  arc asked 180 mm/s at 50 deg/s: top turn 29.4 deg/s, faster wheel 150 mm/s
  arc to spin: largest speed-up of a wheel 3 mm/s in one 5 ms tick (accel step 3.0), largest turn while moving forward 29.0 deg/s
  slope mode on at the first 2.0 deg reading; off 505 ms after the slope fell under 1.5 deg
  slope mode: top speed 120 mm/s, brake step 9 mm/s per tick, spin 29.4 deg/s
  tall on a slope: lowered to STAND in 680 ms, ground travel -0.46 mm
  drive sent as STAND was reached: wheels start 195 ms after
  [phase 0] WHEEL_MOVE 0 ticks after TALL to STAND: wheels out at 195 ms, drive at 195 ms (settle 200 ms); STATE frames with speed inside the settle: 0 (max 0 mm/s)
  [phase 0] WHEEL_MOVE 1 ticks after TALL to STAND: wheels out at 195 ms, drive at 195 ms (settle 200 ms); STATE frames with speed inside the settle: 0 (max 0 mm/s)
  [phase 0] WHEEL_MOVE 2 ticks after TALL to STAND: wheels out at 195 ms, drive at 195 ms (settle 200 ms); STATE frames with speed inside the settle: 0 (max 0 mm/s)
  [phase 0] WHEEL_MOVE 3 ticks after TALL to STAND: wheels out at 195 ms, drive at 195 ms (settle 200 ms); STATE frames with speed inside the settle: 0 (max 0 mm/s)
  [phase 1] WHEEL_MOVE 0 ticks after TALL to STAND: wheels out at 195 ms, drive at 195 ms (settle 200 ms); STATE frames with speed inside the settle: 0 (max 0 mm/s)
  [phase 1] WHEEL_MOVE 1 ticks after TALL to STAND: wheels out at 195 ms, drive at 195 ms (settle 200 ms); STATE frames with speed inside the settle: 0 (max 0 mm/s)
  [phase 1] WHEEL_MOVE 2 ticks after TALL to STAND: wheels out at 195 ms, drive at 195 ms (settle 200 ms); STATE frames with speed inside the settle: 0 (max 0 mm/s)
  [phase 1] WHEEL_MOVE 3 ticks after TALL to STAND: wheels out at 195 ms, drive at 195 ms (settle 200 ms); STATE frames with speed inside the settle: 0 (max 0 mm/s)
  sit to stand: ground travel 0.13 mm, hub turned 19.1 mm
  stand to tall: ground travel -0.09 mm, hub turned 35.1 mm
  tall to sit: ground travel -0.06 mm, hub turned 70.3 mm
  reflex sit from tall: ground travel 0.06 mm, hub turned 140.6 mm
  (tall to sit with the hubs at rest would roll the tyres 35.1 mm)
  sit to tall: 168 STATE frames, largest |wheel_v_mm_s| 0 mm/s; hubs turned 35.2 mm
  LIGHTS for 100 ms: on for 20 ticks of 5 ms
  POSTURE TALL at 180 mm/s: wheels at rest 185 ms, hips start 195 ms
  standing at 150 mm/s, bow trip: backed off 20.3 mm, sat 1
  standing parked after 8 mm forward, bow trip: backed off 0.0 mm (no bench-gated back-off)
  standing driving 15 mm/s from rest (allowance 11.8 mm at the trip), bow trip: backed off 11.3 mm
  standing driving 40 mm/s from rest, bow trip: backed off 20.3 mm
  standing at 150 mm/s, side trip: backed off 20.3 mm, reason 24
  standing parked, stern trip: moved +20.1 mm
  tall parked, sensor 0 trip: moved +0.06 mm, sat 1
  tall parked, sensor 2 trip: moved +0.06 mm, sat 1
  tall parked, sensor 4 trip: moved +0.06 mm, sat 1
  tall: 0 of 128 trip cases give a back-off direction; figure forward 0 mm, reverse 0 mm (allowance 0 mm)
  whole chain: standing parked stern trip decided +1, moved +20.1 mm
  whole chain: tall parked, sensor 0 trip decided +0, moved +0.06 mm, sat 1
  whole chain: tall parked, sensor 2 trip decided +0, moved +0.06 mm, sat 1
  whole chain: tall parked, sensor 4 trip decided +0, moved +0.06 mm, sat 1
  stern row off, bow trip at 150 mm/s: decided +0, reversed 0.00 mm, sat 1
  bow row off, parked stern trip: decided +0, moved +0.00 mm, sat 1
  parked stern trip, sensor 0 trips as the forward back-off starts: decided +1, moved +0.38 mm (full back-off 20 mm)
  parked stern trip, sensor 4 trips as the forward back-off starts: decided +1, moved +0.38 mm (full back-off 20 mm)
  parked stern trip, sensor 5 trips as the forward back-off starts: decided +1, moved +0.38 mm (full back-off 20 mm)
  parked stern trip decided +1; the bow trip as the back-off starts: observer +0, then +0, sat 1
  held, parked stern trip: observer +1, still standing 1, moved +0.00 mm; let go: sat after 1745 ms
  side sensor stale: braking 15 ms, CLIFF_SENSOR 65 ms after its last reading
  knock: N1 capped from 61.0 deg (approach starts 61.0 deg), largest step 0.05 deg per tick
  jammed hip: motors off 1265 ms after the sit began (planned 957 + margin 300 + no progress 500)
  Q12 P 5 ms: hip silent 300 ms after MOTOR_ENABLE: SERVO_BUS 355 ms; hub silent from power-up: WHEEL_BUS 505 ms after MOTOR_ENABLE
  Q12 P 6 ms: hip silent 300 ms after MOTOR_ENABLE: SERVO_BUS 360 ms; hub silent from power-up: WHEEL_BUS 504 ms after MOTOR_ENABLE
  Q12 P 7 ms: hip silent 300 ms after MOTOR_ENABLE: SERVO_BUS 364 ms; hub silent from power-up: WHEEL_BUS 504 ms after MOTOR_ENABLE
  P 5 ms: hub silent from power-up, posture halted at 200 ms: WHEEL_BUS 505 ms after MOTOR_ENABLE
  P 7 ms: hub silent from power-up, posture halted at 200 ms: WHEEL_BUS 504 ms after MOTOR_ENABLE
  stand_straight_confirmed   worst 938 ms
  stand_straight_cap         worst 924 ms
  stand_spin_cap             worst 882 ms
  stand_arc_rule             worst 924 ms
  stand_arc_asked_at_caps    worst 924 ms
  tall_still                 worst 1288 ms
  slope_straight             worst 918 ms
  slope_spin                 worst 870 ms
  slope_asked_at_caps        worst 918 ms
  slope_entry_while_at_top   worst 918 ms
  180 runs at 5, 6 and 7 ms: worst 1288 ms (tall_still at 7 ms), budget 1400 ms
  uneven ticks (12 patterns, tall parked and standing at 180 mm/s): worst 1303 ms (spec 1500 ms)
```
<!-- END GENERATED FIGURES -->

Reaction times move in 5 ms steps (one control tick). A figure 5 ms over its spec number means the
condition lasted the spec time and was acted on in the next tick, which the protocol allows.

Where `test_fixes` gives a figure per tick period ("tick 5 ms" to "tick 15 ms"), the test ran the
control loop at that period with the late-tick rule (proposal Q1) turned off, to show that the moves
no longer depend on the loop speed. "ticks of N ms from the moment of loss" runs with the rule on.

## 2. Rule-breaking edits (does each test really guard its rule?)

`$W/mut/run_mut.py` applies one edit to a copy of the firmware, rebuilds (Release), runs the full
suite and restores the file. The edits are in `$W/mut/muts.json`, the results in `$W/mut/final.txt`.
The first 32 rows are the review's own list (P-06, P-07, P-08, P-11), every one of which survived
before these fixes.

| Edit | Result | Caught by |
|---|---|---|
| C8: CLIFF_BOW no longer blocks forward | caught | `fix_p06_cliff_bow_blocks_forward_after_standing_again` |
| C8: BUMPER no longer blocks forward | caught | `fix_p06_bumper_blocks_forward` |
| C8: CLIFF_STERN no longer blocks reverse; no longer blocks turns | caught (both) | `fix_p06_cliff_stern_blocks_reverse_and_turns` |
| R10: no back-off; back-off 3 times as far; wrong direction | caught (all) | `fix_p07_cliff_backoff_distance_and_direction` and 2 more |
| R10: back-off ignores floor again; ignores the other row | caught (both) | `fix_p07_backoff_stops_when_floor_again`, `..._the_other_row_triggers` |
| Q5: per-pose allowance ignored | caught | `fix_p07_backoff_limit_by_posture` |
| C6, C7, C9 knock, C12 reach, C12 freshness removed | caught (all) | `fix_p08_c6_*`, `fix_p08_c7_*`, `fix_p08_c9_*`, `fix_p11_*`, `fix_p08_c12_*` |
| C8: TILT, BACK_TOUCH, BATTERY_LOW (wheels), ON_PAD (wheels, stand), HELD on JOINT_MOVE, DEV_HIP_MOVE blocks removed | caught (all 7) | `fix_p08_c8_*` |
| R5 SLOW halving removed, forward; reverse | caught (both) | `fix_p08_r5_slow_halves_wheel_speed_both_ways` |
| R6 velocity-run acceleration doubled | caught | `fix_p08_r6_velocity_run_acceleration` |
| R13 roll ignored; R14 joints driven while HELD; R17 no neck return | caught (all) | `fix_p08_r13_*`, `fix_p08_r14_*`, `fix_p08_r17_*` |
| R23 hub silent ignored; grace 500 ms raised to 5,000 ms | caught (both) | `fix_p08_r23_hub_silent_and_hip_grace` |
| 13.1 hips start before the wheels stop; 8.7 press 10 deg past contact; 8.2 HALT keeps the lease | caught (all) | `fix_p08_reflex_sit_*`, `fix_p08_knock_press_*`, `fix_p08_halt_*` |
| Simulator reach error back to 0 (P-11) | caught | `fix_p11_knock_refused_beyond_reach_tolerance` |
| P-13 hips do not wait; P-02 sit judged by the command; P-14 no staleness | caught (all) | `fix_p13_*`, `fix_p02_*`, `fix_p14_*` |
| P-17 output guard and back-off both at table speed; guard and velocity run both at the table turning rate | caught (both) | `fix_p17_*`; `integ_yaw_cap_not_exceeded_by_output_rounding`, `revb_yaw_rate_cap_*` |
| P-19 decoder: length check off by one; minimum length ignored | caught (both) | `fuzz_decoder_valid_crc_1M_frames` (and 2 vector tests). The old fuzz test passes with either edit |
| P-17 back-off speed alone at table speed | **survives** | The output guard still clamps to the reverse cap in force; the outputs never exceed it |
| P-17 output-guard turning cap alone at table rate | **survives** | The velocity run still caps the turning rate itself; the outputs never exceed it |

The two survivors are single layers of a two-layer limit; breaking both layers is caught (rows above).

Earlier record (2026-12-03, revision B, not re-run here): 16 edits, one per revision B rule, all
caught; the list is in this file's history.

## 3. Protocol behaviour scenarios over TCP

```
$ python3 robot/firmware/tools/run_scenarios.py --host $W/rel/risha_mcu_host --repeat 3
...
63 of 63 scenario runs passed                         (also 21 of 21 in a single pass)

$ $W/rel/risha_mcu_host --port 27455 --seconds 120 &
$ python3 robot/firmware/tools/host_smoke.py --port 27455
...
ok   reconnect and HELLO
ok   spine sat the robot by itself (posture 0)
host smoke test passed
```

The host program advances simulated time by exactly 5 ms per tick, so the late-tick rule (Q1) cannot
fire there.

## 4. Fuzz, soak and the controller's cost per tick

`test_fuzz` and `test_soak` were also run alone, one at a time, with `nice -n 10`:

| Program | Detectors on | Detectors off |
|---|---|---|
| `test_fuzz` (3 tests) | 24.4 s, pass | 6.2 s, pass |
| `test_soak` (1 test) | 12.1 s, pass | 2.1 s, pass |

Their figures are in the generated block (section 1). The soak also times `Controller::tick()` on
this PC. Three runs each, load average 2.1 to 2.2:

| Build | Mean | 99th percentile | Worst |
|---|---|---|---|
| With the fixes | 1.43, 1.55, 1.46 us | 3.68, 4.43, 4.03 us | 1,679, 1,648, 393 us |
| Before the fixes (same machine, same minute) | 1.46, 1.46, 1.51 us | 3.74, 3.67, 4.11 us | 2,171, 279, 224 us |

The fixes do not change the cost of a tick measurably. The worst figures are PC scheduling, not the
code; they say nothing about the chip.

On every tick of every test, fuzz and soak included, the checker asserts that every output is inside
its limit: joint range and speed (half speed at thermal step SLOW, except the 45 deg/s reflex sit,
which is allowed at any step but never above the full hip cap), torque, wheel speed, turning rate,
wheel speed change per tick at most the brake rate, no wheel torque without MOTOR_ENABLE, MOTOR_ENABLE
only for Glide, no rail on in ESTOP, and the state in the table. The joint and wheel step checks now
use the real time since the last tick, so tests can run the loop at other periods.

## 5. Cross-compile for the RP2350 (Pico 2)

```
$ cmake -S robot/firmware/targets/rp2350 -B $W/rp-new -DPICO_SDK_PATH=... -DPICO_BOARD=pico2
$ make -C $W/rp-new -j3            # exit 0, 0 warnings from firmware sources
-- check_image: no USB reset path, no test-only handler
$ arm-none-eabi-size risha_spine.elf
   text  data   bss
 109044     0 13184
```

| Resource | Used | Pico 2 has | Share |
|---|---|---|---|
| Flash (image) | 109,044 B | 4 MB | 2.6 % |
| RAM, static (.data 5,856 + .bss 12,912 + vector table 272) | 19,040 B | 520 KB | 3.6 % |
| The controller object `g_ctrl` | 8,716 B | | |

Before the fixes the same build gave 108,028 B of flash and an 8,644 B controller.

**The image check can fail.** Run on the image built from the old sources, `check_image.cmake` stops
with 10 forbidden symbols: the vendor reset interface (`resetd_*`, 6 symbols),
`rom_reset_usb_boot_extra`, `tud_cdc_line_coding_cb` (the 1200-baud reset), `unpack(..., SimInput&)`
and `Controller::start_dev_hip`. On the new image it passes. A development image
(`-DRISHA_DEV_BUILD=ON`) contains `start_dev_hip` and passes only because the check is told it is a
development image; the same ELF checked as a release image fails.

**The headers follow spec.json.** In a scratch copy, touching `design/spec.json` and running make
regenerates the message and limit headers ("Generating message and limit headers"). The old build does
nothing (P-16).

**The stop-sense option builds both ways.** With `-DRISHA_STOP_SENSE_NC=ON` the image differs from the
default, and the stop interrupt tests bit 3 (rising edge) instead of bit 2 (falling edge). Not run on
hardware.

Timing on the chip was not measured (section 7).

## 6. Brain lost: tall pose, top speed

The brain stops sending heartbeats while the robot drives at 250 mm/s in the tall pose. Measured from
the last heartbeat the spine received to "seated with motors off" (posture SIT and MOTOR_ENABLE low).

| Measurement | Min | Median | Max | Limit |
|---|---|---|---|---|
| Simulation, 5 ms ticks, 20 runs (`revb_brain_lost_from_tall_250_20_runs`) | 1,395 ms | 1,395 ms | 1,395 ms | 1,500 ms |
| Simulation at 6, 7, 10 and 15 ms ticks (`fix_p01_*`) | 1,402 ms | | 1,440 ms | 1,500 ms |
| Over TCP against `risha_mcu_host` (`$W/brain_lost_tcp.py`, wall clock), 3 runs of 20 | 1,400.2 ms | 1,400.8 ms | 1,405.0 ms | 1,500 ms |

**1,395 ms is not the worst case.** It is the straight-ahead case with an ideal plant and a 5 ms loop.
A loop running at 15 ms gives 1,440 ms; the review found that losing the brain while turning takes
longer (P-03); a slow hip servo now makes the sit wait for the hips and miss the deadline, with
SERVO_STALL raised (P-02; with a 30 deg/s hip servo, motors off after 1,565 ms). Where the 1,395 ms
goes is in the generated block ("where the time goes").

## 7. What was not tested, and why

- **Everything on hardware.** No servo, motor, sensor, USB link, watchdog, PIO UART or I2C device has
  run this code. The drivers in `targets/rp2350/drivers/` were written from memory, without
  datasheets in this container. The hub-motor frame is marked UNVERIFIED.
- **The non-blocking USB writes (P-05)** are tested with the same pump code against a simulated port in
  `test_fixes`. The chip's own USB stack was not run.
- **The brown-out reset reason** (powman `HAD_BOR`) compiles; it was not triggered.
- **Timing on the chip (5 ms cycle).** Not measured. An estimate from bit rates for the blocking bus
  reads is about 6.5 ms on a tick that reads everything, over the 5 ms period. With the fixes, such a
  loop no longer slows the moves (P-01), and after 20 late ticks in a row (about 130 ms) it latches
  fault INTERNAL and sits (proposal Q1). Bus traffic must still move to DMA, interrupts or the second
  core before any bench test, or the robot will fault on every start.
- **The depth sensor on the chip** is a stub that reports "no frame". So on the chip the floor is never
  confirmed, the top speed stays 200 mm/s, and KNOCK is always refused. This is the safe direction.
  No depth plausibility check was added (P-14): with no real sensor it could not be tested, and a
  simple one would trip near edges.
- **Cliff readings on the chip** are now numbered only when the read succeeded (P-14), so a failed
  read looks stale to the core. A sensor that keeps returning a latched value would still get new
  numbers; the driver should number a reading only when the sensor flags a new sample. Not done
  (no datasheet here).
- **The stop-button latch on the chip** is an edge interrupt that sets a flag; it is untested. The
  normally-closed option (Q8) needs a hardware change before it can be used.
- **Knock contact** on the chip is detected by the neck lagging its target by 1 deg or more. The host
  build has a perfect plant, so there contact is taken at 72 deg (SPEC_ISSUES B-12).
- **Servo power-up**: the neck and head servos have no grace (SPEC_ISSUES B-11); the hips and hub
  motors have 500 ms (B-16, proposal Q12). The bench must confirm both.
- **The simulated robot is still mostly ideal.** It can now model a slow hip servo, wrong wheel
  encoders, a stale cliff sensor and a knock reach error, but not noise, slip or servo lag in general.

## History

Revision A (protocol 1.0) passed 78 tests; its record is in the history of this file. The
integration fixes cpp-1 and cpp-2 (`robot/integration/REPORT.md`) are kept, and their test
`battery_critical_no_sit_and_step_event_on_clear` still passes.

## Integration note (2026-12-03, revision B)

Added by the integration work (`robot/integration/REPORT.md`, fixes cpp-3 and cpp-4), each found by
the differential test against the virtual controller:

- **cpp-3, yaw cap at the outputs**: `core/src/motion.cpp` `yaw_rim_cap()` turns the 65 deg/s cap
  into a whole-mm/s rim speed rounded down (81 mm/s, not 81.68 rounded to 82). Before, the robot
  turned at 65.25 deg/s and a 180 deg turn ended 0.86 deg long. Now 64.46 deg/s.
- **cpp-4, a wheel motion that takes over another (brain F-1)**: WHEEL_MOVE phases 0 and 1 brake
  what the new motion does not keep (straight speed, a turn the other way, a reverse run, a turn
  still running) at the brake rate first, then speed up at 600 mm/s2. Before: 1800 mm/s2 speeding
  up; a 90 deg turn replacing a turn the other way ended at -85.2 deg.
- New file `tests/test_integration.cpp` (3 tests, in `tests/CMakeLists.txt`). Built in a scratch copy
  with the three changes undone, all three fail (each of the three variants fails). After the fix:
  ctest 111 of 111 passed.
