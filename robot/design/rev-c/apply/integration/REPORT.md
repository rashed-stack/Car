# Integration bundle for revision C (APPLY.md step 10): report

## For the founder

- **What this is.** The checks that run the brain and the body's controller together, brought to revision C,
  ready to install. Nothing is installed: the official `integration/` folder is untouched. This bundle and the
  landing guide (`design/rev-c/apply/LANDING-MIND.md`) are what the landing team applies.
- **Result.** In a private copy with all six bundles applied, the one command that runs every free check
  (`integration/run_all.sh`) passed completely, twice: every package's tests, the cross-package checks with no
  failure and no warning, and the side-by-side test of the two controllers (the real controller code and the
  brain's simulated one), 81 of 81 scenarios equal. Before this work the same command failed 9 of its 15 free steps (it has 17 now: the collision_free check and the tall brain-lost timing are new).
- **Safety.** When the brain is lost, the robot sits with its motors off within the spec's budget of 1.4 s in
  every run: at most 0.99 s driving at full speed, 0.97 s while turning, 1.28 s standing tall (run 1; run 2 in
  `VERIFICATION.md`). The edge reflex, the emergency stop, slope mode and the stop design all checked equal on
  both controllers.
- **Fixed at the cause, in other packages.** Running everything together found seven real faults, now fixed
  in their own packages with a test each: two protocol test frames that did not fit revision C; three in the
  controller (it reported the wheels' holding turn as driving speed; a timed light stayed on 5 ms too long; going
  from an arc straight into a spin let the turn jump); and three in the brain's simulated controller (the same arc
  fault; turn caps rounded differently from the real controller; slope mode starting on a level floor when the
  motors were cut). Those three bundles' diffs were re-made; each REPORT says so.
- **Update, CHECK-MIND fix round 1 (2026-12-16).** The independent check found eight small gaps, none a
  blocker. All are fixed: one more side-by-side scenario (82 now, all equal), the body no longer reports a 4 mm/s
  blip for 10 ms after a hip move, and the 30-day audit log now holds everywhere. The whole guide was followed
  again on a fresh copy: every step as expected and the full check run `ALL PASSED`. One test missed once in the
  private copy's full run after a link drop in old heartbeat code (safe side; passed 3 of 3 alone); its cause is
  not found yet (section "CHECK-MIND fix round 1").
- **Your decisions.** None new. The open founder defaults stay in one named constant each (guest house controls
  off; the knock compiled off on the robot until the week-7 bench).
- **Cost.** USD 0: no paid model call. The two paid checks after landing are in the landing guide (about USD 2 to
  3 in all), with what would stop them.

## Work items (APPLY.md step 10, "Integration work not written")

| # | Item | Carried by | Proved by |
|---|---|---|---|
| 1 | `collision_free.json` for revision C (H2 -2800..2900 cdeg), made by the tool that made it | `integration/tools/gapmap.py` (the poses lane's gap-map tool, run on the revision C CAD: 1188 poses) -> `integration/gapmap.json`; `integration/tools/make_collision_free.py` -> `integration/collision_free.json` (revision "C", gap at least 0.6 mm, soft range -28..33 deg) | `test_revc_integration.py`: `test_collision_free_json_is_for_the_spec_revision_and_its_band`, `..._band_follows_its_own_gap_table_and_the_spec_rule`, `..._is_the_tool_output_of_the_stored_revision_c_gap_map`, `test_make_collision_free_stops_at_the_first_degree_under_the_minimum_gap`, `..._refuses_a_map_of_another_revision_and_check_finds_a_changed_file`; `run_all.sh` step "collision_free.json is the tool output"; M1, M2 |
| 2 | `cross_check.py head_pitch` and the other checks at revision C | `integration/tools/cross_check.py` (the head range only from a file of the spec's revision; the brain's revision B range only while the spec is B; spine poses, envelope, brain and persona frames inside the range; ctest count) | `test_review_fixes.py`: `test_cross_head_pitch_refuses_a_collision_free_file_of_another_revision`, `..._uses_the_brain_revision_b_range_only_at_revision_b`, `..._fails_by_name_for_a_spine_pose_outside_the_range`, `..._fails_on_a_planted_brain_frame`, `test_i11_stale_firmware_test_count_fails`; M3 |
| 3 | The end-to-end runner uses `collision_free.json` only when the revisions match | `integration/e2e/run_e2e_revb.py` (`collision_free_h2` stops the run on another revision) | `test_review_fixes.py::test_e2e_uses_collision_free_only_for_the_spec_revision`, `test_i1_look_outside_check_counts_a_pitch_outside_the_collision_free_range`; M5 |
| 4 | `brain_lost.py`: standing at 0.18 m/s; arcs and spins at the revision C caps; "tall, not moving"; warns above 1,400 ms | `integration/tools/brain_lost.py`; `run_all.sh` (three steps with `--budget`) | `test_revc_integration.py`: `test_brain_lost_budget_is_detection_plus_the_spec_sit_total`, `..._turn_runs_arcs_and_spins_at_the_revision_c_caps`, `..._warns_above_the_budget_and_fails_with_budget`, `test_run_all_times_brain_lost_standing_turning_and_tall_against_the_budget`, `test_brain_lost_drives_standing_not_tall`; the run itself (20 + 20 + 10 runs, all under 1,400 ms); M6 to M9 |
| 5 | The second checksum's coverage | `cross_check.py ext_crc_coverage`: `limits_ext_crc32` covers 100 % of every `must_also_cover` group (146 figures); the build's LIMITS_EXT table equals limits.json's in order; every header figure the controller core uses is under one of the two checksums | `test_revc_integration.py::test_ext_crc_coverage_is_100_percent_and_fails_on_a_figure_left_out`, `..._fails_when_the_core_uses_a_figure_neither_checksum_covers`; M4 |
| 6 | The Q24 differential scenarios; both controllers agree within one tick | `integration/diff/scenarios_revc.py` (8 scenarios: `c_q24_stall_n1_at_the_cap`, `c_q24_knock_on_a_surface`, `c_q24_every_light_pattern` (patterns 0 to 10), `c_q24_slope_mode_on_and_off`, `c_q24_cliff_stop_with_backoff`, plus `c_wheels_refused_in_tall`, `c_reverse_is_a_retrace`, `c_arc_and_spin_caps`); `diff/run_diff.py` compares `_tick_ms` within one STATE period (10 ms) and `_seq` exactly; `harness/rig.py`, `harness/scen.py` at revision C | the differential run, 81 of 81 agree, twice; M13 to M15 (the rule removed in the virtual controller makes its scenario differ) |
| 7 | `cross_check guest_house_controls`, `confirm_question`, `guest_memory` (SEC.md) | `cross_check.py`: Q25 guest switch off by default with the spec's refusal lines, security tools never for guests; Q26 the question names account, recipient and count and ends with the crown line, and no persona text promises a spoken yes; Q31 guests make exactly `leave_message` and `forget_me` | `test_revc_integration.py`: four `test_guest_house_controls_*`, two `test_confirm_question_*`, two `test_guest_memory_*`; M10 to M12 |

The "surface 10 mm high" part of item 6 cannot be set over the link (the reach error is not a SIM_INPUT field);
the scenario checks the surface limit by depth instead, and the firmware ctest covers the reach tolerance
(integration SPEC_ISSUES SI-C1).

## Fixes in other packages of this lane (each at its cause, with a test)

| Package | Entry | Fault | Test that fails without the fix |
|---|---|---|---|
| protocol | C-8 | `scn_b_envelope_guard_stops_two_motions` commanded H2 30 deg (revision C band 29); the stale-cliff window opened at 20 ms | `tests/test_revc.py::test_c9_scenarios_fit_the_revision_c_rules` (fails on the old vectors, `logs/proto_c9_old_vectors.log`) |
| firmware | C-10 | STATE reported the wheel hold's hub speed as body speed (35 mm of hub travel during a posture change) | `revc_state_speed_is_the_body_not_the_hold_hub` (`logs/mut_fw_state_speed.log`) |
| firmware | C-11 | a timed light stayed on one 5 ms tick past its duration (105 ms for 100) | `revc_timed_lights_end_in_the_tick_their_time_runs_out` (`logs/mut_fw_lights.log`) |
| firmware | C-12 | arc straight into a spin: the turn jumped at the brake rate and passed the arc cap while still moving | `revc_arc_to_spin_keeps_the_arc_cap_and_the_acceleration_rule` (`logs/mut_fw_arc.log`) |
| brain | RC-6 | the stale-vector special case (`STALE_REV_B`) removed: every scenario runs in full | `test_protocol_scenarios.py::test_envelope_guard_vector_starts_inside_the_revision_c_envelope` |
| brain | RC-7 | virtual controller: arc to spin passed the arc cap while moving | `test_revc_motion.py::test_arc_to_spin_keeps_the_arc_cap_while_moving_forward` (`logs/mut_brain_arc.log`) |
| brain | RC-8 | virtual controller: exact turn caps, the firmware's are whole mm/s rim speeds rounded down | `test_revc_motion.py::test_turn_caps_are_whole_mm_s_rim_speeds_rounded_down_as_the_firmware` (`logs/mut_brain_rounding.log`) |
| brain | RC-9 | virtual controller: slope mode on a level floor when the motors were cut standing | `test_revc_motion.py::test_motors_cut_standing_on_a_level_floor_do_not_start_slope_mode` (`logs/mut_brain_slope_ref.log`) |

Re-made diffs (allowed by the task; each bundle's REPORT has a section "Integration lane update"):
`apply/protocol/protocol.diff` (5 files differ from the earlier diff: `gen_vectors.py`, `tests/test_revc.py` and
the three notes), `apply/firmware/firmware.diff` (7: `controller.h`, `controller.cpp`, `motion.cpp`,
`tests/test_revc.cpp`, notes), `apply/brain/brain.diff` (7: `virtual_mcu/core.py`, `tests/test_protocol_scenarios.py`,
`tests/test_revc_motion.py`, `tests/test_virtual_mcu.py`, notes). The file lists of the three diffs are unchanged.

## Tests before and after, by name

### Integration package tests (`integration/tests/`; `logs/test_inventory.txt`)

Functions: 46 before, 70 after (72 test cases collected: some functions run once per case): 35 unchanged,
9 rewritten, 26 new, 2 renamed. None deleted, skipped or marked to fail.

Rewritten (the rule changed by design; each has a comment naming the revision C rule):

| Test | Old | New |
|---|---|---|
| `test_brain_on_cpp.py::test_hello_and_limits_checksum` | `limits_crc32 == 0xCC2DDD83` (revision B table) | the protocol's generated vector (`0x229E3EF4`), plus the second checksum `limits_ext_crc32` and `limits_ext_ok` (Q22) |
| `test_brain_on_cpp.py::test_lease_expiry_ends_the_move` | WHEEL_MOVE at 200 mm/s; distance 50 < a < 170 mm | the forward cap read from limits.json; distance bounds from the wheel start settle, the acceleration and the ramp |
| `test_brain_on_cpp.py::test_intent_expiry_without_renew` | WHEEL_MOVE at 200 mm/s | the forward cap read from limits.json |
| `test_brain_on_cpp.py::test_heartbeat_loss_during_move_sits_with_motors_off_inside_1500ms` | drove in TALL at 250 mm/s | a WHEEL_MOVE in TALL is refused ERR_POSTURE (checked), then drives standing at 180 mm/s |
| `test_brain_on_cpp.py::test_cliff_appears_during_move` | four cliff readings; no back-off check | six readings; the back-off standing is `backoff_stand_mm` (20 mm, within 5 mm) |
| `test_brain_on_cpp.py::test_tilt` | reflexes start TILT, SLOPE | slope mode at once at 2 deg: REFLEX SLOPE_MODE first, then TILT, SLOPE |
| `test_brain_on_cpp.py::test_missing_or_unknown_undercarriage` | checksum `0x44414F60` (revision B, no hips) | the generated vector's, plus the second checksum |
| `test_brain_on_cpp.py::test_wade_body_refused` | checksum `0x44414F60` | the generated vector's checksum for a body without hips |
| `test_review_fixes.py::test_cross_head_pitch_fails_on_a_planted_brain_frame` | planted H2 -25 deg (outside revision B's -20) | a frame 3 deg outside the revision C range |

Renamed: `test_cross_head_pitch_warns_by_name_for_the_spine_poses` (WARN Q23 "knock 32") ->
`test_cross_head_pitch_fails_by_name_for_a_spine_pose_outside_the_range` (revision C took Q23: a pose outside is a
FAIL); `test_i1_look_outside_check_refuses_h2_27_deg` -> `test_i1_look_outside_check_counts_a_pitch_outside_the_collision_free_range`
(27 deg is inside the revision C range).

New: 21 in `test_revc_integration.py` (listed in the work-item table), and in `test_review_fixes.py`
`test_cross_head_pitch_refuses_a_collision_free_file_of_another_revision`,
`test_cross_head_pitch_uses_the_brain_revision_b_range_only_at_revision_b`,
`test_e2e_uses_collision_free_only_for_the_spec_revision`.

### Differential scenarios (`integration/diff/`)

73 scenarios before, 81 after (8 new in `scenarios_revc.py`). Before this work 13 of 73 agreed; after, 81 of 81.
Revision B scenarios rewritten because their rule changed by design (old check -> new check):

| Scenario | Old | New |
|---|---|---|
| `b_envelope_refusals` | keys `h1_90_h2_15`, `h2_3299` | `h1_90_h2_at_its_limit` (H2 edge at H1 90 deg: 1325 cdeg), `h2_band_less_001` (2899) |
| `b_envelope_guard` | start at H2 3000 | start at the vector's guard figure (2500) |
| `b_slope_rule` | "R24 6.9 deg for 800 ms: no reflex"; "R24 8 deg for 300 ms: no reflex" | "...: no REFLEX SLOPE" (both) and new "revision C: one REFLEX SLOPE_MODE" |
| `b_turn_rate_cap` | "8.5 turn 180 at 65 deg/s accepted"; "4 yaw_rate_cdps over 6500 is ERR_RANGE" | "... at the yaw cap accepted"; "... over the yaw cap x 100 is ERR_RANGE"; the WHEEL_VELOCITY stream paced on a fixed schedule |
| `b_planned_stop_ramp` | "8.1 at 200 mm/s before HALT"; "100 ms after HALT still 120..190 mm/s"; "at rest 190..240 ms" | "8.1 at the forward cap before HALT"; "ramped: 100 ms after HALT still near v0 - B x 0.01 / 2T"; "at rest when the ramp says" (windows from the ramp physics) |
| `b_emergency_stop_step` | "8.1 at 250 mm/s with floor confirmed"; "at rest 120..150 ms after STOP" | "... at the confirmed top speed ..."; "at rest TOP / BRAKE after STOP" |
| `i3_posture_change_leaves_odometry` | "I-3 tall to sit leaves odometry" (drove in TALL) | "I-3 stand to tall to sit leaves odometry", new "I-3 tall to stand: odometry still 0" (drives in STAND) |
| `heartbeat_loss_mid_move`, `stop_mid_move` | stood TALL (the move was refused, nothing moved) | stand in STAND; new check "the move standing at the confirmed top speed is accepted"; seated time polled every 10 ms |
| `reverse_speed_cap`, `no_floor_stern_while_reversing` | reversed straight from the stand (refused ERR_REVERSE_NOT_RETRACE) | drive 300 mm first, then a retrace; new checks "the retrace is accepted (and clamped)", "never above the reverse cap" |
| `thermal_steps` | speed 200 mm/s (over the 180 cap: ERR_RANGE) | the confirmed top speed (clamped to 90 mm/s at SLOW) |

A revision B figure quoted in a test or scenario is read from `limits.json` (TOP, FWD, YAW, the brake, the ramp,
the envelope), never typed in; a comment names the old figure.

## Rule-removal table (`mutate_integration.py`, `logs/mutation.log`)

Each rule removed alone in a copy of the tree; the named test (or scenario) run before and after.

| # | Item | Rule | File | Test or scenario | Mutated | Verdict |
|---|---|---|---|---|---|---|
| M1 | 1 | collision_free.json is the tool output of the revision C gap map | `integration/collision_free.json` | `test_collision_free_json_is_the_tool_output_of_the_stored_revision_c_gap_map` | 1 failed in 0.04s | CAUGHT |
| M2 | 1 | the band stops at the first degree under the minimum gap | `integration/tools/make_collision_free.py` | `test_make_collision_free_stops_at_the_first_degree_under_the_minimum_gap` | 1 failed in 0.03s | CAUGHT |
| M3 | 2 | head_pitch: a collision_free.json of another revision is a FAIL | `integration/tools/cross_check.py` | `test_cross_head_pitch_refuses_a_collision_free_file_of_another_revision` | 1 failed in 0.16s | CAUGHT |
| M4 | 2, 5 | ext checksum covers 100 % of must_also_cover | `integration/tools/cross_check.py` | `test_ext_crc_coverage_is_100_percent_and_fails_on_a_figure_left_out` | 1 failed in 0.30s | CAUGHT |
| M5 | 3 | the e2e run uses collision_free.json only at the spec's revision | `integration/e2e/run_e2e_revb.py` | `test_e2e_uses_collision_free_only_for_the_spec_revision` | 1 failed in 0.70s | CAUGHT |
| M6 | 4 | budget = detection 100 + sit total 1300 = 1400 ms | `integration/tools/brain_lost.py` | `test_brain_lost_budget_is_detection_plus_the_spec_sit_total` | 1 failed in 0.03s | CAUGHT |
| M7 | 4 | warning above 1,400 ms | `integration/tools/brain_lost.py` | `test_brain_lost_warns_above_the_budget_and_fails_with_budget` | 1 failed in 0.05s | CAUGHT |
| M8 | 4 | arcs at the arc cap (30 deg/s) | `integration/tools/brain_lost.py` | `test_brain_lost_turn_runs_arcs_and_spins_at_the_revision_c_caps` | 1 failed in 0.03s | CAUGHT |
| M9 | 4 | drives standing, not tall | `integration/tools/brain_lost.py` | `test_brain_lost_drives_standing_not_tall` | 1 failed in 0.03s | CAUGHT |
| M10 | 7 | guest house controls: the guest switch starts off | `integration/tools/cross_check.py` | `test_guest_house_controls_fail_when_the_switch_starts_on` | 1 failed in 0.05s | CAUGHT |
| M11 | 7 | confirm question: no persona text promises a spoken yes | `integration/tools/cross_check.py` | `test_confirm_question_fails_on_a_persona_text_that_promises_a_spoken_yes` | 1 failed in 0.69s | CAUGHT |
| M12 | 7 | guest memory: exactly leave_message and forget_me | `integration/tools/cross_check.py` | `test_guest_memory_allows_exactly_two_calls` | 1 failed in 0.06s | CAUGHT |
| M13 | 6 | Q24 cliff stop: back-off 20 mm standing (virtual controller) | `brain/risha_brain/virtual_mcu/core.py` | `c_q24_cliff_stop_with_backoff` | DIFFER (13 unexplained) | CAUGHT |
| M14 | 6 | Q24 slope mode off after 500 ms under 1.5 deg (virtual controller) | `brain/risha_brain/virtual_mcu/core.py` | `c_q24_slope_mode_on_and_off` | DIFFER (2 unexplained) | CAUGHT |
| M15 | 6 | Q24 stall on N1 after stall_ms at the cap (virtual controller) | `brain/risha_brain/virtual_mcu/core.py` | `c_q24_stall_n1_at_the_cap` | DIFFER (2 unexplained) | CAUGHT |

15 of 15 caught. The safety rules of this lane (the brain-lost sit, the edge reflex and back-off, the emergency
stop, slope mode) are each covered: brain lost by M6 to M9 and the run itself; the edge reflex and back-off by
M13; the emergency stop in slope mode and slope mode itself by M14; the stall by M15. The round 4 stop design is
the brain bundle's (its REPORT, M33 and M34) and passed in the brain suite here.

## Runs

| Run | What | Result |
|---|---|---|
| before | `run_all.sh` before this work (`logs/run_all_before.log`) | exit 1: 9 steps failed (protocol scenarios 29 of 31; brain 1 timing failure; brain count; integration 12 failed, 36 passed on each controller; cross_check 2 FAIL, 6 WARN; differential 13 of 73 agree; brain lost straight and turning drove in TALL) |
| 1 | `run_all.sh` after (`logs/run_all_run1.log`) | ALL PASSED: ctest 183/183, protocol 334, persona 99, brain 1324, integration 72 + 72, cross_check 18/0/0, differential 81 of 81, brain lost max 989.8 / 973.8 / 1284.2 ms |
| 2 | the same again (`logs/run_all_run2.log`) | ALL PASSED, the same counts; brain lost max 990.5 / 969.8 / 1285.0 ms |
| timing | the baseline's one timing failure (brain `test_w3_the_check_on_5000_characters_stays_under_5_ms`) alone, three times (`logs/timing_w3_alone.log`) | 3 passed (and passed inside both full runs) |
| timing | firmware scenario `scn_b_slope_rule` (window 25 ms), which missed once (37.9 ms) in nine runs during the work (`logs/scenarios_cpp_run2.log`) | alone 3 of 3 (`logs/scenarios_slope_rule_alone.log`); 31 of 31 inside both full runs |
| differential | full run before the last scenario fixes (`logs/diff_try3.log`) | 80 of 81: `heartbeat_loss_mid_move` 1265 against 1304 ms, the 50 ms poll on a scenario whose move was refused; rewritten (SI-C3, SI-C4), then 3 of 3 and 81 of 81 in both full runs |
| guide | `LANDING-MIND.md` followed on a fresh copy of the base (`logs/fresh_landing.log`) | every step as expected (byte for byte the private copy afterwards, `logs/fresh_compare.log`), except two timing misses inside its `run_all.sh`: brain `test_r1_r2_..._are_fast` 5.96 ms against 5 ms (alone: 3 passed; the brain count step failed with it) and `b_slope_while_driving` 111 against 117 mm, tolerance 5 mm (alone: 3 of 3 agree). Two earlier attempts found a misplaced base check in the guide and a stale `firmware.diff`; both fixed (`logs/fresh_landing_try1.log`, `try2`) |

Paid steps skipped in every run (no paid model calls in this stage).

## CHECK-MIND fix round 1 (2026-12-16): `integration.diff` re-made

The independent check of the mind-side bundles (`apply/CHECK-MIND.md`) asked for a differential scenario with the
wheels commanded during and right after a hip move (M2, M5), the half track read from limits.json (M7) and three
changes to the landing guide (M6, M8; the answer to each finding is at the end of `CHECK-MIND.md`).

| Finding | Change | File | Proved by |
|---|---|---|---|
| M2, M5 | New scenario `c_hip_move_with_the_wheels_commanded` (the 82nd; adapted from the check's own `k_hip_move_with_the_wheels_commanded`): WHEEL_MOVE sent during TALL to STAND and again right after it ends. It returns when the drive starts after the hip move ends (`_tick_ms`, compared within 10 ms), whether any body speed was reported inside the start settle, and whether SIM_STATUS showed WHEEL_HOLD; checks on each side: "no body speed reported inside the settle", "SIM_STATUS showed WHEEL_HOLD" | `integration/diff/scenarios_revc.py` | alone three times: 3 of 3 agree, the drive starting 195 to 200 ms after the hip move (settle 200 ms), no speed inside the settle (`logs/fix1_diff_hip_move.log`); with the wheel hold removed from the virtual controller (brain mutation V01): DIFFER (`logs/fix1_diff_hip_move_V01_removed.log`); `mutate_integration.py` entry 16, the same removal: CAUGHT (`logs/fix1_mutation.log`) |
| M7 | `HALF_TRACK_MM` is `bodies.glide.track_um` / 2000 from limits.json (72.0, as typed before) | `integration/harness/scen.py` | `python3 -c "from harness.scen import HALF_TRACK_MM; print(HALF_TRACK_MM)"` prints 72.0; the differential 82 of 82 |
| M6, M8 | The guide lists `test_w3_...` (and every known miss) with its alone-run command; step 3's scenario line is its own block | `apply/LANDING-MIND.md` | the fresh landing below: that block printed `93 of 93 scenario runs passed` |

The C++ side of M5 (one STATE frame of 4 mm/s, 10 ms after a hip move ends) was fixed at its cause in the firmware
(`firmware/SPEC_ISSUES.md` C-13, firmware REPORT); the scenario's settle check now holds on both controllers.

**run_all.sh in the private copy** (`logs/fix1_run_all.log`, integration VERIFICATION C.0), exit 1: every step
passed (ctest 185, protocol scenarios 31 of 31, protocol 334, persona 99, brain 1332, integration on the C++ host
72, cross-package 18 pass 0 warnings 0 failed, differential 82 of 82, brain lost max 994.1 / 973.8 / 1285.2 ms)
except the integration tests on the virtual controller: 1 failed, 71 passed.
`tests/test_skill_clips.py::test_shipped_clip_plays_through_the_app[wind-down/moves/settle.json]` read the head
at 0.0 against -6.65 deg after the brain's heartbeat helper dropped the link mid-test ("the event loop had not
checked in for 45932754 ms": that is the machine's uptime clock at the time, so the helper read a check-in time
near zero). The helper (`brain/risha_brain/link/hb_helper.py` and its record in `link.py`) is unchanged since the
base and not touched by revision C; the fault is on the safe side (the link drops and the robot sits). **Not fixed
in this round: the cause is not found.** Run alone three times: 3 passed (`logs/fix1_skill_clips_settle_alone.log`);
the whole virtual-controller suite alone: 72 passed (`logs/fix1_integration_py_alone.log`). No limit changed.

**The landing guide on a fresh copy of the base** (`logs/fix1_fresh_landing.log`): every ```sh block of the new
`LANDING-MIND.md` run in order; every step gave its expected result, with no miss this time: 36 files, ctest 185 of
185, 93 of 93 scenario runs (step 3's line on its own), brain 2, 3, 47 files and 1332 passed, persona 18 files,
integration 20 files, and its `run_all.sh` ended `ALL PASSED` (`logs/fix1_fresh_run_all.log`: protocol scenarios
31 of 31, protocol 334, persona 99, brain 1332, integration 72 and 72, cross-package 18 pass 0 warnings 0 failed,
differential 82 of 82, brain lost max 990.0 / 974.5 / 1288.7 ms). Afterwards `protocol/`, `firmware/`, `brain/`,
`persona/`, `integration/` and `design/` are byte for byte the private copy, apart from the four revision B
backups that step 7 removes (`logs/fix1_fresh_compare.log`).

- Files in the diff that changed: `README.md` (82 scenarios), `VERIFICATION.md` (section C.0),
  `diff/scenarios_revc.py`, `harness/scen.py`. The file list (20 files) is unchanged. Test functions of the
  integration package unchanged (no test file changed).
- New diff: `integration.diff` sha256 `19277d19917caa87a5a943b17bd8753c1decc4cc04d00f760a35436f00e5a6db`, 301872
  bytes (previous `9562b218...`).

## CHECK-MIND round 2 (2026-12-16): no change to `integration.diff`

Round 2 (findings M101 to M104, `apply/CHECK-MIND.md`) changed the firmware and brain bundles only; no file under
`integration/` changed, and `integration.diff` is still `19277d19...`. The new figures the whole-stack run sees:
ctest 186, brain 1,338. This bundle gained two logs of that round:

- `logs/fix2_run_all.log`: `run_all.sh` (free steps) in the private copy: `ALL PASSED`, exit 0. ctest 186,
  protocol scenarios 31 of 31, protocol 334, persona 99, brain 1,338 (522 s) and its count, integration 72 on the
  C++ host and 72 on the virtual controller, collision_free, cross-package 18 pass 0 warnings 0 failed,
  differential 82 of 82 agree, brain lost max 988.5 ms standing, 974.0 ms in arcs and spins, 1,284.1 ms tall
  (budget 1,400 ms). A first attempt was stopped by me at the persona step (`logs/fix2_run_all_try1_stopped.log`):
  a docstring edit of brain `app/memory.py` had drifted the r7b measurement record; the edit was undone.
- `logs/fix2_fresh_landing.log` and `logs/fix2_fresh_run_all.log`: `LANDING-MIND.md` followed on a fresh copy of
  the base (the guide's section "Proof").

The heartbeat helper's link drop (below, "Not done") was seen once more in round 2, in a brain test
(`test_round4_fixes4.py::test_r1_the_hold_comes_before_the_model_turn_and_tells_the_model_what_was_interrupted`,
first full brain run; brain REPORT round 2): the same signature, a check-in time read as 0.

## CHECK-MIND round 3 (2026-12-16/17): no change to `integration.diff`

Round 3 (findings M201 to M204, `apply/CHECK-MIND.md`) changed the firmware and brain bundles only; no file under
`integration/` changed, and `integration.diff` is still `19277d19...`. The new figures the whole-stack run sees:
ctest 186, brain 1,344. This bundle gained the logs of that round:

- `logs/fix3_run_all.log`: `run_all.sh` (free steps) in the private copy: `ALL PASSED`, exit 0. ctest 186,
  protocol 334, persona 99, brain 1,344 (495 s) and its count, integration 72 on the C++ host and 72 on the
  virtual controller, collision_free, cross-package 18 pass 0 warnings 0 failed, differential 82 of 82 agree,
  brain lost max 989.3 ms standing, 974.5 ms in arcs and spins, 1,284.8 ms tall (budget 1,400 ms).
- `logs/fix3_fresh_landing.log`, `logs/fix3_fresh_run_all.log`, `logs/fix3_fresh_compare.log`: `LANDING-MIND.md`
  followed on a fresh copy of the base (the guide's section "Proof"). The first `run_all.sh` try there was cut by
  a machine restart (`logs/fix3_fresh_run_all_cut_by_restart.log`); the second passed every step but the host
  smoke test, which stopped at "LEASE OK" when a host control tick came 237.6 ms late under load; alone 3 of 3
  passed, twice (`logs/fix3_fresh_smoke_alone.log`). Reported, not changed. `LANDING-MIND.md` step 6 now lists
  it with the other known timing misses and gives the command to run it alone.

## CHECK-MIND round 4 (2026-12-17, closing stage 2): no change to `integration.diff`

Round 4 (findings M301 to M304, T1b, the heartbeat helper's link drop and two stale texts; `apply/CHECK-MIND.md`)
changed the firmware, brain and persona bundles; no file under `integration/` changed, and `integration.diff` is
still `19277d19...`. The new figures the whole-stack run sees: ctest 187, brain 1,359. The cross-package check's
guest memory line already read "guests make exactly leave_message and forget_me (remember, recall and forget stay
owner only)"; the old phrase is left only in `integration/VERIFICATION.md` section 0.1, a dated record of a
revision B run, not changed. The heartbeat helper's link drop (VERIFICATION C.0) has its cause found and fixed in
the brain bundle (brain REPORT, "CHECK-MIND round 4"). This bundle gained the logs of that round:

- `logs/close4_run_all.log`: `run_all.sh` (free steps) in the private copy, exit 1: every step passed (build,
  ctest 187, host smoke, quickstart, protocol scenarios, protocol 334, persona 99, integration 72 on the C++ host
  and 72 on the virtual controller, collision_free, cross-package 18 pass 0 warnings 0 failed, differential 82 of
  82 agree, brain lost max 990.9 ms standing, 973.0 ms in arcs and spins, 1,283.0 ms tall, budget 1,400 ms) but the
  brain step, 1 failed and 1,358 passed (521.9 s): the known 5 ms timing test
  `test_r1_r2_the_hold_decision_and_the_list_check_on_5000_characters_are_fast` at 5.0095 ms, and with it the
  brain count step. Alone 3 of 3 passed (`logs/close4_timing_alone.log`). The full brain suite alone passed, 1,359
  (brain bundle). Reported, not widened.
- `logs/close4_fresh_landing.log`, `logs/close4_fresh_run_all.log`, `logs/close4_fresh_compare.log`,
  `logs/close4_fresh_timing_alone.log`: `LANDING-MIND.md` followed on a fresh copy of the base (the guide's section
  "Proof"). Every guide step gave its expected result; its `run_all.sh` passed every step but the same timing test
  (5.38 ms; 3 of 3 alone) and its count step. The host smoke test passed in both runs this round. The fresh copy
  equals the private copy but for the four step 0 backups and the body lane's new `design/rev-c/budgets.py` (with its report).

## Not done

- **Not installed.** Stage 2: the bundle is ready; the official `integration/` folder is untouched.
- **Paid checks.** The brain app end to end with the real model, and one run of the unseen character set on
  the installed product, need the founder's go-ahead; the landing guide says how and when to stop.
- **The knock on a surface 10 mm high** cannot be set over the link (SI-C1); covered by the firmware ctest.
- **`cliff_bow_while_driving`** asks for a reverse after the robot has sat, at revision B and C alike; left as
  is (SI-C3).
- **`turn_edge`** geometry not re-checked at revision C (paid; SI-C6).
- Hardware: nothing was run on the robot.
- **The heartbeat helper's one link drop** in the fix round's run (a check-in time read as near zero;
  `test_skill_clips` settle clip on the virtual controller): cause found and fixed in the brain bundle on
  2026-12-17 (CHECK-MIND round 4; section "CHECK-MIND round 4" below).

## Files in this bundle

- `integration.diff`: `diff -ruN` of `integration/` against the base, text only (20 files, 301,872 bytes, sha256 19277d19917caa87a5a943b17bd8753c1decc4cc04d00f760a35436f00e5a6db; re-made in the CHECK-MIND fix round 1).
- `base.sha256`: the base's `integration/` files (38 files).
- `REGENERATE.md`: commands in order with the expected result of each.
- `mutate_integration.py`: the rule-removal table (16 entries since the fix round). `test_inventory.py`: the test inventory.
- `logs/`: every log quoted here, each under 1 MB; `$WORK` stands for the private work folder, `$FRESH` for the fresh copy of the base.

## CHECK-MIND round 4.1 (2026-12-17, closing stage 2): no change to `integration.diff`

Round 4.1 (findings M401 to M407 of "Re-check, round 4"; `apply/CHECK-MIND.md`, "Response to the re-check, round
4.1") changed the firmware, brain and persona bundles; no file under `integration/` changed, and `integration.diff`
is still `19277d19...` (20 files). The new figure the whole-stack run sees: brain 1,368 (ctest stays 187). REGENERATE
now prints that figure. Progress: `design/rev-c/PROGRESS-close-fix-mind-1.md`. This bundle gained the logs of the
fresh landing:

- `logs/close41_fresh_landing.log`, `logs/close41_fresh_run_all.log`, `logs/close41_fresh_compare.log`:
  `LANDING-MIND.md` followed on a fresh copy of the base (the guide's section "Proof"). Every guide step gave its
  expected result (step 4: 1,368 passed). Its `run_all.sh` passed every step (build, ctest 187, host smoke,
  quickstart, protocol scenarios, protocol 334, persona 99, integration 72 on the C++ host and 72 on the virtual
  controller, collision_free, cross-package 18 pass 0 warnings 0 failed, differential 82 of 82 agree, brain lost max
  990.3 ms standing, 975.8 ms in arcs and spins, 1,284.3 ms tall, budget 1,400 ms) but the brain step, 2 failed and
  1,366 passed (552.7 s), both 5 ms timing tests: `test_round4_fixes2.py::test_n1_...` (5.32 ms) and
  `test_round4_fixes4.py::test_r1_r2_...` (8.05 ms), and the count step that fails with them. The fresh copy equals
  the private copy but for the step 0 backups and `design/budgets.py` with its report (as in round 4).
- `logs/close41_fresh_timing_alone.log`, `logs/close41_r1r2_compare.log`: alone, on a quiet machine (load 0.03):
  test_n1 3 of 3; test_r1_r2 1 of 3, then 5 of 5 in the fresh copy, 3 of 5 in the private copy and 4 of 5 in the
  re-check's landed round 4 tree (misses 5.03 to 5.48 ms). The code it times is unchanged by round 4.1; the test sits
  at its limit on this machine (CHECK-MIND M407). Reported, not widened; `LANDING-MIND.md` step 6 now names test_n1
  too and gives its run-alone command.

## Closing stage 2, round 5 (2026-12-17): no change to `integration.diff`

Round 5 (M501 to M503 of "Re-check of the closing fixes, round 1"; `apply/CHECK-MIND.md`, "Response to the re-check of
the closing fixes (round 5)") changed the brain and persona bundles; no file under `integration/` changed, and
`integration.diff` is still `19277d19...` (20 files). The new figure the whole-stack run sees: brain 1,370. REGENERATE
now prints it, and its step 4 now says what to expect from the three brain speed tests with a 5 ms limit on this test
machine (CHECK-MIND M503): they miss here even when the machine is quiet, and on the revision B brain too; a run that
fails only there (and at the count step with them) is the expected result here; each failed one is run alone 5 times
and the counts recorded; any other failure is a real failure. Progress: `design/rev-c/PROGRESS-close5-mind.md`. This
bundle gained the logs of the fresh landing:

- `logs/close5_fresh_landing.log`, `logs/close5_fresh_run_all.log`, `logs/close5_fresh_compare.log`: `LANDING-MIND.md`
  followed on a fresh copy of the base (the guide's section "Proof"). Every guide step gave its expected result (step 4:
  1,370 passed in 541.1 s) and `run_all.sh` ended **ALL PASSED**: build, ctest 187, host smoke, quickstart, 31 of 31
  protocol scenario runs, protocol 334, persona 99, brain 1,370 (544.0 s) and its count step, integration 72 on the C++
  host and 72 on the virtual controller, collision_free, cross-package 18 pass 0 warnings 0 failed, differential 82 of
  82 agree, brain lost max 988.5 ms standing, 975.0 ms in arcs and spins, 1,285.3 ms tall (budget 1,400 ms). No speed
  test missed in this run. The fresh copy equals the private copy in protocol, firmware, brain, persona and
  integration; in `design/` only the step 0 backups and `budgets.py` with its report differ (as in rounds 4 and 4.1).

## Closing stage 2, last round (2026-12-17): no change to `integration.diff`

The last re-check (`apply/CHECK-MIND.md`, "Re-check, last round") found M603 in this bundle's `REGENERATE.md`: four
mentions of `../../LANDING-MIND.md` (from `apply/integration/` that is `design/rev-c/LANDING-MIND.md`, which does not
exist) and a figures heading that still named round 4.1's brain count. Both corrected: `../LANDING-MIND.md` (lines 4,
73, 76, 106) and "with the brain count of the last round of stage 2"; the table's brain figure is now 1377 (the brain
bundle's M602 fix added 7 tests). No file under `integration/` changed, and `integration.diff` is still `19277d19...`
(20 files). Progress: `design/rev-c/PROGRESS-close5-fix-mind.md`. This bundle gained the logs of the fresh landing:

- `logs/closelast_fresh_landing.log`, `logs/closelast_fresh_run_all.log`, `logs/closelast_fresh_compare.log`:
  `LANDING-MIND.md` followed on a fresh copy of the base (the guide's section "Proof"). Every guide step gave its
  expected result (step 4: 1,377 passed in 516.5 s) and `run_all.sh` ended **ALL PASSED**: build, ctest 187, host
  smoke, quickstart, 31 of 31 protocol scenario runs, protocol 334, persona 99, brain 1,377 (512.6 s) and its count
  step, integration 72 on the C++ host and 72 on the virtual controller, collision_free, cross-package 18 pass 0
  warnings 0 failed (its `guest_memory` check reads the changed memory README), differential 82 of 82 agree, brain lost
  max 990.1 ms standing, 973.8 ms in arcs and spins, 1,283.4 ms tall (budget 1,400 ms). No speed test missed in this
  run. The fresh copy equals the private copy in protocol, firmware, brain, persona and integration; in `design/` only
  the step 0 backups and `budgets.py` with its report differ (as in rounds 4, 4.1 and 5).
