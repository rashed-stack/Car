# Verification

Everything below was run in the build container (Linux x86-64, Python 3.13.18, g++ 13.3.0) on
2026-12-16, for protocol 2.1 (design revision C), in a private copy of the repository: the official
base with APPLY.md steps 0 and 1 run as written, then step 6 (`mind_protocol.diff`,
`finalfix_protocol.diff`) and the protocol 2.1 work. Output is copied from the logs and trimmed where
marked. Nothing was run on a Raspberry Pi, an RP2350, a USB link or any motor: **not tested on
hardware**. The revision B record this file held before is replaced; its figures are superseded by
revision C.

## 1. Before the protocol 2.1 work (APPLY.md step 6 as written)

```
$ patch -p1 < design/rev-c/proposals-mind/mind_protocol.diff ; patch -p1 < design/rev-c/proposals/finalfix_protocol.diff
(dry run and both applies exit 0)
$ python3 gen_limits.py && python3 gen_messages.py && python3 gen_vectors.py
... 8 joints, 27 motion fields, 43 safety fields, 15 decisions, 0 spec inconsistencies
... 29 messages (19 brain to spine, 10 spine to brain)
ValueError: field speed_mm_s value 200 outside catalogue range [1, 180]
$ python3 -m pytest -q tests
20 failed, 238 passed in 1.15s
```

The 20 tests that failed then (each passes now):

- `test_codec.py::test_vector_frame[wheel_move_forward_300]`
- `test_codec.py::test_vector_frame[max_wheel_move]`
- `test_codec.py::test_vector_frame[min_wheel_velocity]`
- `test_codec.py::test_vector_frame[max_wheel_velocity]`
- `test_codec.py::test_boundary_vectors_really_sit_on_the_range_ends`
- `test_codec.py::test_little_endian_and_signed_fields`
- `test_docs.py::test_every_quoted_limit_matches_limits_json`
- `test_docs.py::test_other_quoted_numbers`
- `test_docs.py::test_rev_b_figures_are_quoted`
- `test_generators.py::test_generated_files_are_up_to_date`
- `test_generators.py::test_generators_are_deterministic`
- `test_generators.py::test_motion_limits_match_spec`
- `test_generators.py::test_link_rates_and_bodies`
- `test_generators.py::test_reflex_sit_fits_the_brain_lost_deadline`
- `test_generators.py::test_vectors_carry_the_real_limits`
- `test_revb.py::test_envelope_numbers_come_from_the_spec`
- `test_revb.py::test_other_rev_b_limits_come_from_the_spec`
- `test_revb.py::test_named_poses_come_from_the_spec`
- `test_revb.py::test_envelope_vectors`
- `test_revb.py::test_scenarios_are_well_formed`

## 2. Generators run from clean and are reproducible

```
$ rm limits.json messages.json MESSAGES.md vectors.json
wrote limits.json: 8 joints, 27 motion fields, 43 safety fields, 46 rule fields, 146 LIMITS_EXT figures in 6 pages, 17 decisions, 0 spec inconsistencies
exit 0
wrote messages.json: 32 messages (20 brain to spine, 12 spine to brain)
exit 0
wrote vectors.json: 379 vectors checksum 2, cliff 41, envelope 35, error 22, frame 171, identity 11, range 21, scenario 31, stream 12, version 12, wheel_check 21
exit 0
9dc2e59be23aac36ebc850c6a0a868ef521a249f0a4d6f6401bdf9e4fffc2204  limits.json
796c21120fbfd5d09689815db352e2fc89298aa2ea085d45bbf03127273955bd  messages.json
272d10c0d283b5f6b05b555f31da4cc95a99404beb7f4e54dfb5d815b6de2f36  MESSAGES.md
75e0e7969431812095f043153893992938a2934b8ce2f63ce040bb7432eb7abf  vectors.json
# run 2
wrote limits.json: 8 joints, 27 motion fields, 43 safety fields, 46 rule fields, 146 LIMITS_EXT figures in 6 pages, 17 decisions, 0 spec inconsistencies
wrote messages.json: 32 messages (20 brain to spine, 12 spine to brain)
wrote vectors.json: 379 vectors checksum 2, cliff 41, envelope 35, error 22, frame 171, identity 11, range 21, scenario 31, stream 12, version 12, wheel_check 21
9dc2e59be23aac36ebc850c6a0a868ef521a249f0a4d6f6401bdf9e4fffc2204  limits.json
796c21120fbfd5d09689815db352e2fc89298aa2ea085d45bbf03127273955bd  messages.json
272d10c0d283b5f6b05b555f31da4cc95a99404beb7f4e54dfb5d815b6de2f36  MESSAGES.md
75e0e7969431812095f043153893992938a2934b8ce2f63ce040bb7432eb7abf  vectors.json
limits.json is up to date
messages.json and MESSAGES.md are up to date
vectors.json is up to date
checks exit 0
ref_codec selftest ok: protocol 2.1, 32 messages, HELLO frame 070101020107b300
```

The `vectors.json` sha256 above is after the C-8 fix (SPEC_ISSUES C-8, two scenario vectors; it was `e272e8b8...`).

Passed: two runs from clean give byte-identical files, and `--check` passes. `gen_limits.py` reports 0 spec inconsistencies; the two new decisions are the bench gates `rules.knock_enabled` = 0 and `rules.backoff_no_allowance_enabled` = 0.

## 3. Checksums per body

```
# checksums per body
none     limits_crc32 0xAAF2AC17  limits_ext_crc32 0x4A41C1CD
glide    limits_crc32 0x229E3EF4  limits_ext_crc32 0x6B891F21
wade     limits_crc32 0xAAF2AC17  limits_ext_crc32 0x4A41C1CD
unknown  limits_crc32 0xAAF2AC17  limits_ext_crc32 0x4A41C1CD
blob bytes 308 ext figures 146 pages 6 ext crc bytes 892
```

Glide has hips and wheels, so its tables differ; the three other bodies agree. `limits_ext_crc32` covers the 308 bytes of `limits_crc32` and the 146 LIMITS_EXT figures (892 bytes). Revision B was Glide 0xCC2DDD83, others 0x44414F60 (no extended checksum).

## 4. Test suite

```
$ python3 -m pytest -q tests
334 passed in 2.66s
```

Failed: none. Skipped: none (the C++ cross-check runs; g++ is installed). Expected-to-fail: none. No test was deleted or loosened.

Tests per file: `test_codec.py` 245, `test_revc.py` 45 (new; 44 before the C-8 vector fix), `test_revb.py` 18, `test_generators.py` 16, `test_docs.py` 9, `test_cpp_crosscheck.py` 1. Before: 258 (`test_codec.py` 214).

Unchanged test functions: 54. Rewritten (13) to read the figure from the generated constants or the spec, or to test the revision C rule:

- `test_codec.py::test_little_endian_and_signed_fields`
- `test_docs.py::test_rev_b_figures_are_quoted`
- `test_docs.py::test_worked_examples_match_the_vectors`
- `test_generators.py::test_link_rates_and_bodies`
- `test_generators.py::test_motion_limits_match_spec`
- `test_generators.py::test_reflex_sit_fits_the_brain_lost_deadline`
- `test_revb.py::test_envelope_numbers_come_from_the_spec`
- `test_revb.py::test_inhibit_is_u32_and_command_bits_fit_the_ack_detail`
- `test_revb.py::test_named_poses_come_from_the_spec`
- `test_revb.py::test_other_rev_b_limits_come_from_the_spec`
- `test_revb.py::test_scenarios_quote_generated_limits`
- `test_revb.py::test_speed_and_yaw_caps_on_the_wire`
- `test_revb.py::test_version_is_2_0_and_old_brains_are_refused -> renamed test_version_is_2_1_and_old_brains_are_refused`

New (38, all in `test_revc.py`):

- `test_arc_caps`
- `test_backoff_by_pose`
- `test_bench_gated_values_are_named_decisions`
- `test_cliff_trigger_for_every_sensor_and_pose`
- `test_cliff_vectors`
- `test_edge_to_brake_includes_one_late_tick`
- `test_gen_limits_output_is_byte_identical_on_a_second_run`
- `test_gen_limits_refuses_a_knock_at_h2_30`
- `test_gen_limits_stops_on_a_planted_spec_mismatch`
- `test_hello_ack_grows_by_limits_ext_crc32_at_the_end`
- `test_hello_ack_vectors_carry_both_checksums`
- `test_knock_is_bench_gated_off_outside_the_host_build`
- `test_limits_ext_covers_every_must_also_cover_group`
- `test_limits_ext_crc32_covers_the_308_bytes_and_every_figure`
- `test_limits_ext_pages_and_message`
- `test_message_count_and_ids_are_unique`
- `test_new_codes_have_their_wire_values`
- `test_old_spine_hello_ack_is_recognised`
- `test_posture_codes_match_the_catalogue`
- `test_protocol_is_2_1_with_minimum_minor_1`
- `test_retrace_allowance_builds_and_clears`
- `test_reverse_is_retrace_only`
- `test_revision_c_frames`
- `test_revision_c_scenarios_quote_the_rules`
- `test_rules_block_reads_the_spec`
- `test_side_row_sets_both_row_bits`
- `test_sim_input_stalled_and_cliff_stale_ranges`
- `test_sim_status_is_host_only_and_periodic`
- `test_six_cliff_readings_on_the_wire`
- `test_slope_mode_caps`
- `test_slope_mode_refuses_tall`
- `test_slope_mode_starts_at_once_and_ends_after_the_hold`
- `test_stale_reading_counts_as_no_reading_then_faults`
- `test_version_vectors`
- `test_wheel_check_vectors`
- `test_wheel_frames_never_ask_above_the_caps`
- `test_wheel_inhibit_bits_still_apply`
- `test_wheels_refused_outside_stand`

Two parametrized cases have new ids because their vectors were replaced by design: `test_codec.py::test_vector_frame[hello_v2_0]`, `test_codec.py::test_vector_frame[wheel_move_turn_right_90_back_100]` became `hello_v2_1` (with `hello_v2_0_old_brain` kept as a refused frame) and the straight `wheel_move_retrace_back_100` plus `wheel_move_turn_right_90` (a reverse with a turn is now refused, C9a).

## 5. C++17 cross-check of the framing rules

```
# C++17 framing cross-check, 2026-12-16T00:30:07Z
g++ exit 0
ok 171
crosscheck exit 0
```

Passed: all 171 valid frames decode, check and re-encode identically in C++. Framing only.

## 6. The generator stops on a planted spec mismatch

```
# gen_limits negative runs, 2026-12-16T00:29:54Z; each writes to a scratch folder, never to protocol/
--- planted: knock_h2_30
SpecError: spine-owned pose knock has H2 3000 cdeg, outside the head clearance band [-2800, 2900]
exit 1; limits written: 0
--- planted: edge_to_brake_45
SpecError: the spec states the worst edge-to-brake time (readings + one late tick + latency + reaction, cliff.worst_case_edge_to_brake_ms) twice and the two disagree: 55 and 45
exit 1; limits written: 0
--- planted: reach_tol_12
SpecError: the spec states the knock reach tolerance (firmware_figures) twice and the two disagree: 12 and 10
exit 1; limits written: 0
limits.json is up to date
working-tree limits.json still up to date: exit 0
```

In each case nothing is written. The same cases, and four more, are tests (`test_gen_limits_refuses_a_knock_at_h2_30`, `test_gen_limits_stops_on_a_planted_spec_mismatch`).

## 7. Each revision C rule, removed once, is caught (mutations on a scratch copy)

Each line is one deliberate removal in a scratch copy of `design/` and `protocol/`, then the three generators (a generator that stops is noted) and the full suite. The copy is deleted afterwards. Script: `design/rev-c/apply/protocol/mutate.py`.

| # | Rule removed | Where | Generators | Suite | Tests that fail |
|---|---|---|---|---|---|
| M01 | Wheels only in STAND (C9) | `ref_codec.py` | gen_vectors.py stops: AssertionError | 4 failed, 329 passed | `test_generators.py::test_generated_files_are_up_to_date`, `test_generators.py::test_generators_are_deterministic`, `test_revc.py::test_wheel_check_vectors`, `test_revc.py::test_wheels_refused_outside_stand` |
| M02 | Reverse WHEEL_MOVE only as a straight retrace within the allowance (C9a) | `ref_codec.py` | gen_vectors.py stops: AssertionError | 4 failed, 329 passed | `test_generators.py::test_generated_files_are_up_to_date`, `test_generators.py::test_generators_are_deterministic`, `test_revc.py::test_reverse_is_retrace_only`, `test_revc.py::test_wheel_check_vectors` |
| M03 | Reverse WHEEL_VELOCITY only straight with an allowance (C9a) | `ref_codec.py` | gen_vectors.py stops: AssertionError | 4 failed, 329 passed | `test_generators.py::test_generated_files_are_up_to_date`, `test_generators.py::test_generators_are_deterministic`, `test_revc.py::test_reverse_is_retrace_only`, `test_revc.py::test_wheel_check_vectors` |
| M04 | Arc rule: 30 deg/s, level speed cap, no boost | `ref_codec.py` | gen_vectors.py stops: AssertionError | 4 failed, 329 passed | `test_generators.py::test_generated_files_are_up_to_date`, `test_generators.py::test_generators_are_deterministic`, `test_revc.py::test_arc_caps`, `test_revc.py::test_wheel_check_vectors` |
| M05 | Slope-mode speed cap and no boost | `ref_codec.py` | gen_vectors.py stops: AssertionError | 4 failed, 329 passed | `test_generators.py::test_generated_files_are_up_to_date`, `test_generators.py::test_generators_are_deterministic`, `test_revc.py::test_slope_mode_caps`, `test_revc.py::test_wheel_check_vectors` |
| M06 | Slope-mode spin cap | `ref_codec.py` | generators run | 1 failed, 332 passed | `test_revc.py::test_slope_mode_caps` |
| M07 | TALL refused in slope mode | `ref_codec.py` | generators run | 1 failed, 332 passed | `test_revc.py::test_slope_mode_refuses_tall` |
| M08 | Slope mode starts on the first reading | `ref_codec.py` | generators run | 1 failed, 332 passed | `test_revc.py::test_slope_mode_starts_at_once_and_ends_after_the_hold` |
| M09 | Slope mode ends only after the release hold | `ref_codec.py` | generators run | 1 failed, 332 passed | `test_revc.py::test_slope_mode_starts_at_once_and_ends_after_the_hold` |
| M10 | Retrace allowance capped and cleared by a turn | `ref_codec.py` | generators run | 1 failed, 332 passed | `test_revc.py::test_retrace_allowance_builds_and_clears` |
| M11 | Retrace allowance cleared by wheel slip | `ref_codec.py` | generators run | 1 failed, 332 passed | `test_revc.py::test_retrace_allowance_builds_and_clears` |
| M12 | Side cliff row sets CLIFF_BOW and CLIFF_STERN | `ref_codec.py` | gen_vectors.py stops: AssertionError | 4 failed, 329 passed | `test_generators.py::test_generated_files_are_up_to_date`, `test_generators.py::test_generators_are_deterministic`, `test_revc.py::test_cliff_vectors`, `test_revc.py::test_side_row_sets_both_row_bits` |
| M13 | Stale cliff reading counts as no reading | `ref_codec.py` | gen_vectors.py stops: AssertionError | 4 failed, 329 passed | `test_generators.py::test_generated_files_are_up_to_date`, `test_generators.py::test_generators_are_deterministic`, `test_revc.py::test_cliff_vectors`, `test_revc.py::test_stale_reading_counts_as_no_reading_then_faults` |
| M14 | Stale cliff sensor raises CLIFF_SENSOR | `ref_codec.py` | gen_vectors.py stops: AssertionError | 4 failed, 329 passed | `test_generators.py::test_generated_files_are_up_to_date`, `test_generators.py::test_generators_are_deterministic`, `test_revc.py::test_cliff_vectors`, `test_revc.py::test_stale_reading_counts_as_no_reading_then_faults` |
| M15 | Edge reflex trigger distance (cliff beyond trigger) | `ref_codec.py` | gen_vectors.py stops: AssertionError | 4 failed, 329 passed | `test_generators.py::test_generated_files_are_up_to_date`, `test_generators.py::test_generators_are_deterministic`, `test_revc.py::test_cliff_trigger_for_every_sensor_and_pose`, `test_revc.py::test_cliff_vectors` |
| M16 | No back-off without a retrace allowance (bench gate) | `ref_codec.py` | generators run | 1 failed, 332 passed | `test_revc.py::test_backoff_by_pose` |
| M17 | Back-off by pose (sit and tall 0) | `gen_limits.py` | generators run | 3 failed, 330 passed | `test_docs.py::test_every_quoted_limit_matches_limits_json`, `test_revc.py::test_backoff_by_pose`, `test_revc.py::test_rules_block_reads_the_spec` |
| M18 | Knock bench gate in the reference (ERR_DEV_ONLY) | `ref_codec.py` | generators run | 1 failed, 332 passed | `test_revc.py::test_knock_is_bench_gated_off_outside_the_host_build` |
| M19 | Knock gate value from the spec bench gate | `gen_limits.py` | generators run | 3 failed, 330 passed | `test_docs.py::test_every_quoted_limit_matches_limits_json`, `test_revc.py::test_bench_gated_values_are_named_decisions`, `test_revc.py::test_knock_is_bench_gated_off_outside_the_host_build` |
| M20 | Version floor: 2.0 brains refused (proto_minor_min) | `gen_messages.py` | generators run | 2 failed, 331 passed | `test_revb.py::test_version_is_2_1_and_old_brains_are_refused`, `test_revc.py::test_protocol_is_2_1_with_minimum_minor_1` |
| M21 | Brain recognises a 2.0 spine (27-byte HELLO_ACK) | `ref_codec.py` | generators run | 2 failed, 331 passed | `test_revc.py::test_old_spine_hello_ack_is_recognised`, `test_revc.py::test_version_vectors` |
| M22 | limits_ext_crc32 covers the extended figures | `ref_codec.py` | generators run | 1 failed, 332 passed | `test_revc.py::test_limits_ext_crc32_covers_the_308_bytes_and_every_figure` |
| M23 | Brain checks limits_ext_crc32 before any lease | `ref_codec.py` | generators run | 1 failed, 332 passed | `test_revc.py::test_version_vectors` |
| M24 | gen_limits refuses a spine-owned pose outside the head band (knock at H2 30) | `gen_limits.py` | generators run | 1 failed, 332 passed | `test_revc.py::test_gen_limits_refuses_a_knock_at_h2_30` |
| M25 | gen_limits: edge-to-brake time includes one late tick (G4) | `gen_limits.py` | generators run | 1 failed, 332 passed | `test_revc.py::test_gen_limits_stops_on_a_planted_spec_mismatch[edge_to_brake]` |
| M26 | gen_limits: every must_also_cover group is mapped | `gen_limits.py` | generators run | 1 failed, 332 passed | `test_revc.py::test_gen_limits_stops_on_a_planted_spec_mismatch[cover_groups_moved]` |
| M27 | Brain-lost sit budget uses the slope-mode brake | `gen_limits.py` | gen_limits.py stops: SpecError: worst-case sit part brake_from_highest_wheel_speed: computed 90.0 ms, spec sit_budget_ms says 100 | 12 failed, 321 passed | `test_generators.py::test_generated_files_are_up_to_date`, `test_generators.py::test_generators_are_deterministic`, `test_generators.py::test_spec_changes_flow_through_at_run_time`, `test_revb.py::test_spec_change_to_the_envelope_flows_through`, `test_revc.py::test_gen_limits_output_is_byte_identical_on_a_second_run`, `test_revc.py::test_gen_limits_stops_on_a_planted_spec_mismatch[cover_group_missing]`, `test_revc.py::test_gen_limits_stops_on_a_planted_spec_mismatch[cover_groups_moved]`, `test_revc.py::test_gen_limits_stops_on_a_planted_spec_mismatch[edge_to_brake]`, `test_revc.py::test_gen_limits_stops_on_a_planted_spec_mismatch[knock_bench_gate]`, `test_revc.py::test_gen_limits_stops_on_a_planted_spec_mismatch[knock_reach_tolerance]`, `test_revc.py::test_gen_limits_stops_on_a_planted_spec_mismatch[reverse_mode]`, `test_revc.py::test_gen_limits_stops_on_a_planted_spec_mismatch[single_gap]` |
| M28 | SIM_STATUS alone in the host-only id range | `gen_messages.py` | generators run | 1 failed, 332 passed | `test_revc.py::test_sim_status_is_host_only_and_periodic` |
| M29 | Slope-mode brake cap in limits | `gen_limits.py` | generators run | 4 failed, 329 passed | `test_docs.py::test_every_quoted_limit_matches_limits_json`, `test_generators.py::test_reflex_sit_fits_the_brain_lost_deadline`, `test_revc.py::test_rules_block_reads_the_spec`, `test_revc.py::test_slope_mode_caps` |

All 29 removals are caught by at least one named test.

## 8. Not tested, and why

| What | Why |
|---|---|
| Anything on hardware | No hardware in this container. **Not tested on hardware** |
| The 31 behaviour scenarios, among them the 10 revision C ones (`scn_c_*`) | They need the host build (firmware team). Here they are checked for form, for valid commands and for the revision C codes they quote; their windows are computed from `limits.json` |
| The behaviour sections of `PROTOCOL.md` | Specification; the controller implements them. Machine-checked here: layout, ranges, checksums, the reference checks in `ref_codec.py` (versions, wheel checks, slope mode, retrace, cliff, back-off, knock gate) and every quoted number |
| The firmware and brain against protocol 2.1 | Their generators and codecs still read 2.0 files (`firmware/tools/gen_headers.py`, the brain codec); expected to break until those teams apply their steps |

## 9. What a bench test must confirm

1. The envelope and the head band (H2 -28 to +29 deg) are clear on the real neck (week-2 neck rig).
2. Knock contact at 1 deg of N1 lag, the 13.6 % cap (0.40 N-m) keeps the tip under 8 N held and 12 N at
   impact; until then the knock stays off in real firmware (`rules.knock_enabled` = 0).
3. Each of the six cliff sensors gives a fresh reading every 10 ms with at most 5 ms latency; edge to
   brake at most 55 ms with one late loop tick; the side sensors see the floor at 12.0 / 33.8 / 53.0 mm.
4. Slope mode on the real IMU: on from 2 deg on the first reading, off below 1.5 deg for 500 ms, and no
   nuisance entries on normal floors.
5. The retrace allowance against wheel slip on the real desk (10 % or 3 deg).
6. The worst-case sit finishes in 1300 ms or less (1400 ms with detection, of 1500).
7. USB answer time under 20 ms on the Pi, and heartbeat gaps under 80 ms.

## 10. Left open

- The identity memory record format and the lead's approval (`SPEC_ISSUES.md` B-7); the slope clearing
  time (B-5); floor confirmation zones (B-8).
- Wade is recognised but not driven.
