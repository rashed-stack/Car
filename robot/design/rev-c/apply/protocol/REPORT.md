# Protocol install, stage 2 (prepare, do not install): report

## For the founder

- The link between the robot's brain and its safety controller now speaks version 2.1, which knows the
  revision C rules. Everything is ready to install as one patch file; nothing was installed in the
  official folders.
- What the new version makes the controller enforce by itself: wheels only while standing; backing up
  only straight back along the last 20 cm or less it drove; gentle turns at most 30 deg/s while moving;
  a "slope mode" from 2 degrees of floor tilt (slower, softer brake, no tall pose); six edge sensors
  instead of four; a sensor that stops updating counts as "no floor" after 20 ms.
- The knock stays switched off on the real robot until the week-7 bench test, as decided (decision 35).
  The back-off without a known path stays off too (decision 23). Each is one named setting.
- An old brain and a new controller, or the other way round, refuse each other at start-up. In every
  mix the robot stays seated and does not move.
- A second checksum now covers every safety figure, so a brain with mismatched figures refuses to move
  the robot.
- Checks: 333 tests pass, 0 fail (258 before; 20 of them failed after the design step). Each of 29
  safety rules was removed once on purpose and a named test caught every removal.
- Cost: no money and no hardware. Not tested on the robot or the controller board.
- What it means for others: the firmware and brain engineers must update their code to 2.1 (list
  below). Until they do, their own tests fail; that is expected (the brain's protocol tests: 35 of 324
  fail against 2.1).

## Numbers

| Item | Value |
|---|---|
| Spec installed (`design/spec.json`, label C) | sha256 `7c9fa276442d314586af05a4d58c400a8ea370070bc9c825b1998711a2ce1059` |
| Candidate before labelling | `9c21c9ebe5e6c8a4322801056c489dc643cd59da57803cd057a90feeb160c8ce` (final: AUDIT-FINAL.md has "Response to the re-check") |
| Protocol version | 2.0 before, 2.1 after; `proto_minor_min` = 1 |
| `limits_crc32` (308 bytes) | Glide 0x229E3EF4, no hips 0xAAF2AC17 (revision B: 0xCC2DDD83 / 0x44414F60) |
| `limits_ext_crc32` (308 bytes + 146 figures, 892 bytes) | Glide 0x6B891F21, no hips 0x4A41C1CD |
| Messages | 32 (20 brain to spine, 12 spine to brain); 2.0 had 29 |
| Vectors | 379 (2.0 had 262) |
| `gen_limits.py` | 0 spec inconsistencies; 46 rule fields; 146 LIMITS_EXT figures in 6 pages; 17 decisions |
| Tests | before (after the design step and the two step-6 diffs): 20 failed, 238 passed; after: 333 passed, 0 failed, 0 skipped |
| Mutations | 29 of 29 caught |
| Budgets after step 1 | 457 PASS, 5 WARN, 0 FAIL |

## What the firmware and brain engineers must know

| Kind | Name | Value | Note |
|---|---|---|---|
| message | GET_LIMITS_EXT | 0x07, brain to spine, 1 byte: `page` | answered with LIMITS_EXT; works in every state but BOOT |
| message | LIMITS_EXT | 0x86, 115 bytes: `page`, `pages`, `count`, `values` i32[28] | value i of page p is figure 28p + i of `limits.json` `limits_ext.fields` |
| message | SIM_STATUS | 0xF0, 48 bytes, host build only, every 10 ms | `t_ms`, `torque_cap_permille[8]`, `current_cap_mA[8]`, `light_pattern`, `light_colour`, `light_brightness_pct`, `light_param`, `light_ms_left`, `stop_kind`, `brake_mm_s2`, `flags`, `retrace_allowance_mm`. Ids 0xF0 and up are host-only |
| field | HELLO_ACK `limits_ext_crc32` | u32, last 4 bytes; HELLO_ACK 27 to 31 bytes | a 27-byte HELLO_ACK means a 2.0 spine: the 2.1 brain stops and refuses to run |
| field | SENSORS `cliff_mm[6]` | 35 to 37 bytes | order bow L, bow R, stern L, stern R, side L, side R |
| field | SIM_INPUT `cliff_mm[6]`, `stalled`, `cliff_stale` | 16 to 20 bytes | `stalled`: bit per joint N1..HR; `cliff_stale`: bit per cliff sensor (0 to 63) |
| result | ERR_REVERSE_NOT_RETRACE | 0x20 | detail = retrace allowance left, mm |
| result | ERR_POSTURE (existing 0x1A) | new uses | WHEEL_MOVE / WHEEL_VELOCITY outside STAND; POSTURE TALL in slope mode; detail = present posture |
| result | ERR_DEV_ONLY (existing 0x18) | new use | KNOCK while `rules.knock_enabled` = 0, unless host build or DEV_BUILD + DEV_JUMPER |
| result | OK_CLAMPED (existing) | new caps | arc 30 deg/s and 150 mm/s no boost; slope mode 120 mm/s, 30 deg/s |
| reason | CLIFF_SIDE, RETRACE_LIMIT, SLOPE_MODE | 24, 25, 26 | |
| inhibit bit | SLOPE_MODE | 17 | status only; blocks nothing through ERR_INHIBIT |
| cliff_sensors bits | SIDE_LEFT, SIDE_RIGHT | 4, 5 | a side trip sets CLIFF_BOW and CLIFF_STERN |
| enum | `stop_kind` | NONE 0, EMERGENCY 1, PLANNED 2, SLOWING 3, POWER_CUT 4 | |
| bit field | `sim_status_flags` | SLOPE_MODE 0, RETRACE_ACTIVE 1, BACKOFF 2, WHEEL_HOLD 3, SETTLE 4 | |
| constants | `proto_minor_min` 1, `host_id_first` 0xF0, `sim_status_period_ms` 10, `cliff_sensor_count` 6, `limits_ext_pages` 6, `limits_ext_page_values` 28, `limits_ext_count` 146, `hello_ack_v20_size` 27 | | in `messages.json` `constants` |
| limits | `limits.json` `rules` (46 fields) and `limits_ext` | | generate firmware constants from them, never type them: `max_single_gap_ms` 10, `cliff_read_period_ms` 10, `cliff_stale_ms` 20, `retrace_allowance_max_mm` 200, `arc_yaw_dps` 30, `slope_mode_*`, `knock_enabled` 0 |
| reference | `ref_codec.py` | `wheel_command_check`, `cliff_evaluate`, `SlopeMode`, `Retrace`, `backoff_mm`, `knock_gate`, `spine_hello_result`, `brain_hello_ack_verdict`, `limits_ext_crc32` | the `version`, `checksum`, `wheel_check` and `cliff` vectors pin them |

## Detail: work item, file, test

Rule mutations M01 to M29 are in `logs/mutations.log` and `protocol/VERIFICATION.md` section 7.

| Work item (APPLY.md step 6, "Protocol work not written") | Files | Tests (mutation) |
|---|---|---|
| Minor version step 2.1; old and new at HELLO | `gen_messages.py` (PROTO_MINOR 1, `proto_minor_min`), `ref_codec.py` (`spine_hello_result`, `brain_hello_ack_verdict`), `PROTOCOL.md` 5.1 to 5.3 | `test_protocol_is_2_1_with_minimum_minor_1`, `test_version_vectors`, `test_old_spine_hello_ack_is_recognised`, `test_hello_ack_grows_by_limits_ext_crc32_at_the_end`, `test_revb.py::test_version_is_2_1_and_old_brains_are_refused` (M20, M21) |
| Six cliff readings, 6-bit `cliff_sensors` | `gen_messages.py` (SENSORS, SIM_INPUT, bit field) | `test_six_cliff_readings_on_the_wire`, `test_cliff_trigger_for_every_sensor_and_pose`, `test_cliff_vectors` (M15) |
| Stop reason CLIFF_SIDE | `gen_messages.py`, `ref_codec.cliff_evaluate`, `PROTOCOL.md` 13.5 | `test_side_row_sets_both_row_bits`, `test_new_codes_have_their_wire_values` (M12) |
| Refusal REVERSE_NOT_RETRACE | `gen_messages.py`, `ref_codec.wheel_command_check` (C9a) | `test_reverse_is_retrace_only`, `test_wheel_check_vectors` (M02, M03) |
| WHEEL_* refused in TALL (ERR_POSTURE) | `ref_codec.wheel_command_check` (C9), `rules.travel_posture_mask` | `test_wheels_refused_outside_stand` (M01) |
| SLOPE_MODE status flag | inhibit bit 17 | `test_new_codes_have_their_wire_values`, `test_wheel_inhibit_bits_still_apply`, `test_revb.py::test_inhibit_is_u32_and_command_bits_fit_the_ack_detail` |
| Arc rule | `gen_limits.build_rules` (`arc_*`), `ref_codec` | `test_arc_caps`, `test_rules_block_reads_the_spec` (M04) |
| Slope mode | `rules.slope_mode_*`, `ref_codec.SlopeMode`, `posture_slope_check` | `test_slope_mode_caps` (M05, M06, M29), `test_slope_mode_refuses_tall` (M07), `test_slope_mode_starts_at_once_and_ends_after_the_hold` (M08, M09) |
| Retrace rule and back-off | `rules.retrace_*`, `rules.backoff_*`, `ref_codec.Retrace`, `backoff_mm` | `test_retrace_allowance_builds_and_clears` (M10, M11), `test_backoff_by_pose` (M16, M17) |
| Travel poses | `rules.travel_posture_mask` | `test_wheels_refused_outside_stand`, `test_rules_block_reads_the_spec` (M01, M17) |
| Knock surface tolerance; knock bench gate | `rules.knock_surface_tolerance_mm`, `knock_reach_*`, `knock_enabled`; `ref_codec.knock_gate` | `test_rules_block_reads_the_spec`, `test_gen_limits_stops_on_a_planted_spec_mismatch[knock_reach_tolerance]`, `test_knock_is_bench_gated_off_outside_the_host_build` (M18, M19), `test_bench_gated_values_are_named_decisions` |
| Side expected floor | `rules.cliff_floor_side_dmm`, `cliff_trigger_side_dmm` | `test_rules_block_reads_the_spec`, `test_cliff_trigger_for_every_sensor_and_pose` |
| SIM_INPUT stalled and cliff-stale bits | `gen_messages.py`, `PROTOCOL.md` 18 | `test_sim_input_stalled_and_cliff_stale_ranges`, `test_stale_reading_counts_as_no_reading_then_faults` (M13, M14) |
| SIM_STATUS | `gen_messages.py` | `test_sim_status_is_host_only_and_periodic` (M28), `test_revision_c_frames` |
| LIMITS_EXT and `limits_ext_crc32` over `must_also_cover` | `gen_limits.build_limits_ext`, `ref_codec.limits_ext_*`, `PROTOCOL.md` 9.5 | `test_limits_ext_covers_every_must_also_cover_group`, `test_limits_ext_pages_and_message`, `test_limits_ext_crc32_covers_the_308_bytes_and_every_figure` (M22), `test_hello_ack_vectors_carry_both_checksums`, `test_version_vectors` (M23), planted `[cover_group_missing]`, `[cover_groups_moved]` (M26) |
| `max_single_gap_ms` and cliff read schedule in `limits.json` (G4) | `rules.max_single_gap_ms`, `cliff_read_period_ms`, `loop_*` | `test_edge_to_brake_includes_one_late_tick`, `test_revb.py::test_other_rev_b_limits_come_from_the_spec`, planted `[single_gap]`, `[edge_to_brake]` (M25) |
| gen_limits negative test: knock at H2 30 refused | `gen_limits.py` (head band check from `mind_protocol.diff`) | `test_gen_limits_refuses_a_knock_at_h2_30` (M24); `logs/proto_negative.log` |
| gen_vectors reads speeds and rates from `limits.json`; straight reverse example | `gen_vectors.py` | `test_wheel_frames_never_ask_above_the_caps`, `test_revision_c_frames`, every frame vector in `test_codec.py` |
| Brain-lost safe sit budget (1300 ms, slope brake) | `gen_limits.py` | `test_generators.py::test_reflex_sit_fits_the_brain_lost_deadline` (M27) |
| PROTOCOL.md and MESSAGES.md to revision C | `PROTOCOL.md` (sections 1 to 19), `MESSAGES.md` generated | the 9 `test_docs.py` tests (all quoted limits, tables, codes, worked examples) |
| ref_codec follows the new messages | `ref_codec.py` | `ref_codec.py --selftest`, 245 `test_codec.py` cases |
| Docs (APPLY step 11) | `README.md`, `VERIFICATION.md`, `SPEC_ISSUES.md` (B-1, B-2, B-3, B-4, B-6, B-12 marked with their CHANGES.md rows; B-5, B-7 still open; new C-1 to C-7) | |

Generators run from clean twice give byte-identical files; a planted spec mismatch stops `gen_limits.py`
and writes nothing (`logs/proto_generators.log`, `logs/proto_negative.log`).

## Tests before and after, by name

From `logs/tests_inventory.txt`; full lists in `logs/tests_before.txt` (258) and `logs/tests_after.txt` (333).

- Unchanged: 54 test functions (every function not named below), among them the 7 `test_docs.py`
  tests that failed in the dev copy until PROTOCOL.md was brought to revision C.
- Rewritten (13): `test_codec.py::test_little_endian_and_signed_fields` (cap read from the spec, not
  250); `test_docs.py::test_rev_b_figures_are_quoted` (180, 1300 and 55 read from the spec, not
  250/1283/45); `test_docs.py::test_worked_examples_match_the_vectors` (HELLO 2.1 example, CRC computed
  from the vector); `test_generators.py::test_motion_limits_match_spec`, `test_link_rates_and_bodies`
  (arc 30 and reverse 0 from the spec), `test_reflex_sit_fits_the_brain_lost_deadline` (new rule: slope
  brake plus six loop ticks); `test_revb.py::test_envelope_numbers_come_from_the_spec`,
  `test_other_rev_b_limits_come_from_the_spec` (55 ms with one late tick),
  `test_named_poses_come_from_the_spec`, `test_inhibit_is_u32_and_command_bits_fit_the_ack_detail`,
  `test_speed_and_yaw_caps_on_the_wire`, `test_scenarios_quote_generated_limits`, and
  `test_version_is_2_0_and_old_brains_are_refused` renamed `test_version_is_2_1_and_old_brains_are_refused`.
- New (38, `tests/test_revc.py`): listed in `protocol/VERIFICATION.md` section 4.
- Removed, skipped or marked expected-to-fail: none. Two parametrized cases changed id because their
  vectors were replaced by design: `test_vector_frame[hello_v2_0]` (now `hello_v2_1` and
  `hello_v2_0_old_brain`) and `test_vector_frame[wheel_move_turn_right_90_back_100]` (a reverse with a
  turn is now refused; now `wheel_move_turn_right_90` and `wheel_move_retrace_back_100`).
- The 20 that failed before: see `protocol/VERIFICATION.md` section 1; each passes now.

## Bundle check on a second fresh copy

A new copy of the official tree (same exclusions) had APPLY steps 0 and 1 run as in
`../design-mind/REGENERATE.md` (spec `7c9fa276...`, budgets RESULT PASS), then this bundle: base check
exit 0, `patch --dry-run` and apply exit 0 (13 files), the three generators the same four sha256,
`--check` exit 0, self-test ok, 333 passed. The `protocol/` folders of the fresh copy and the working
tree are identical; the whole trees differ only in files other lanes wrote meanwhile (two progress
files) and the `apply/` bundles themselves (`logs/verify_bundle.log`, `logs/verify_tree_compare.log`).

## Not done

- Nothing ran on hardware or on the firmware host build. The 10 revision C scenarios (`scn_c_*`) are
  checked for form and for the codes they quote; the firmware team must run them.
- Other teams' code still reads protocol 2.0 and will fail until their steps: the brain's codec and
  scenario tests give 35 failed, 289 passed against 2.1 (`logs/brain_against_2_1.log`; 283 passed on
  the base); `firmware/tools/gen_headers.py`, `firmware/tools/run_scenarios.py`, firmware
  `test_vectors.cpp` and `test_revb.cpp`, and `integration/` (harness, cross-check, diff scenarios) read
  `messages.json`, `limits.json` or `vectors.json` and were not run here.
- Firmware items of APPLY step 7 (G4: the single-gap limit and the 10 ms cliff read schedule in code)
  are the firmware team's; this step only puts the figures in `limits.json`.
- Open spec points: B-5 (slope clearing time), B-7 (identity record format), B-8 (floor zones).
- Nothing was written in the official `protocol/` folder; the bundle is ready for the lead to apply.

## Integration lane update (2026-12-16): `protocol.diff` re-made

Running every package together (APPLY step 10) found that two vectors did not fit revision C; the integration lane
fixed them at their cause, in `gen_vectors.py`, and re-made `protocol.diff` (allowed by its task; previous sha256
`961cc276...`). Recorded as protocol `SPEC_ISSUES.md` C-8.

- `scn_b_envelope_guard_stops_two_motions` commanded H2 30 deg, outside the revision C head band (29 deg); it now
  starts at H2 2500 cdeg, 4 deg under the band. `scn_c_stale_cliff_reading`'s reflex window now opens at 10 ms
  (the rule counts from the last fresh reading).
- New test `tests/test_revc.py::test_c9_scenarios_fit_the_revision_c_rules`: every scenario's commanded joint
  positions lie inside the revision C envelope, the rest pose read from `poses.neck_rest_cdeg`. It fails on the
  old vectors (`apply/integration/logs/proto_c9_old_vectors.log`: envelope violation 32).
- Files in the diff that changed: `gen_vectors.py`, `tests/test_revc.py`, `README.md`, `VERIFICATION.md`,
  `SPEC_ISSUES.md`. The file list (13 files) is unchanged.
- Expected results that change from `REGENERATE.md`: `vectors.json` sha256
  `75e0e7969431812095f043153893992938a2934b8ce2f63ce040bb7432eb7abf` (379 vectors, as before); pytest
  `334 passed`. `limits.json`, `messages.json` and `MESSAGES.md` are unchanged.
- Firmware protocol scenarios on the C++ host with the new vectors: 31 of 31 in each full integration run.
- New diff: `protocol.diff` sha256 `8ba071ea17a2829a87e3819af7ed8d74be6548385517fda869f3d07adcaec7c0`, 339546 bytes. Applied on a fresh copy of the base by following `apply/LANDING-MIND.md`
  (`apply/integration/logs/fresh_landing.log`).

## Closing stage 2, round 5 (2026-12-17): `REGENERATE.md` corrected, diff unchanged

The independent check (`CHECK-BODY.md`, B107) found that `REGENERATE.md` still printed `vectors.json` `e272e8b8...`
and `333 passed`, the figures from before the integration lane's update above. Its commands were run again in order
on a fresh copy of the base `design/` and `protocol/` after the spec step (`logs/close5_regenerate_run.log`): base
check exit 0, 13 files patched, the three generator lines as printed, `limits.json` `9dc2e59b...`, `messages.json`
`796c2112...`, `MESSAGES.md` `272d10c0...`, `vectors.json` `75e0e796...` (the same bytes on a second run), the three
checks "up to date", selftest ok, **334 passed**. `REGENERATE.md` now prints these. `protocol.diff` is unchanged
(`8ba071ea...`, 339,546 bytes, 13 files); no code or test changed, so the mutation run was not repeated.
