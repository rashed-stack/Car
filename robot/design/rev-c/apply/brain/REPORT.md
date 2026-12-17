# Brain install for revision C: report

## For the founder

**Update after the re-check (2026-12-16, round 3).**
- If the power is cut while the brain writes a log line with a letter such as "ü", half a letter can be left at
  the end of the file. Until now that half letter stopped the brain from starting, at every start, until someone
  repaired the file (this dates from revision B). Now the brain drops that one broken line and starts. The
  owner-mode helper and the daily clear-up do the same, and a clear-up error can no longer stop the brain's
  watch on its own timing. The robot was safe either way: with no brain, the controller sits it down.
- The once-a-day clear-up now has a test that it runs once a day and not every 10 ms (which would keep one
  processor core busy).
- In the stand-in controller, backing forward away from an edge now has a test for each side sensor too, not only
  the front one (the robot stops after a fraction of a millimetre in each case).
- Tests: 1,344 pass (was 1,338). All 68 rule removals in the bundle's list are caught (was 58).
- Cost: no money; no change to how the robot moves or what it remembers.

**Update after the re-check (2026-12-16, round 2).**
- The 30-day audit log (decision 29), the 90-day journal and the 7-day messages and undo copies were cleared
  only when the brain started. A brain left running for 40 days kept 40 days. Now the brain also clears them
  once a day while it runs, and so does the owner-mode helper. A line can now outlive its limit by at most one
  day. This was already so before revision C; it is fixed now.
- In the stand-in controller, "no backing away toward a second edge" is held in two places. Removing either
  one, or both, went unnoticed by the brain's tests. Each place now has its own test, in both directions.
- One older test still had the braking figures typed in (2,000 mm/s² and 200 ms). It now reads them from the
  limits file, like its twin.
- Tests: 1,338 pass (was 1,332). All 58 rule removals are caught (was 47).
- Cost: no money. The daily clear-up reads the log files once a day (a few MB at most).

**Update after the independent check (2026-12-16, fix round 1).**
- You chose to keep the audit log for 30 days (decision 29). The brain did apply 30 days, but only after it had
  tidied the log once at start with the old figure, 90 days. The owner-mode helper used 90 days and never tidied.
  Now 30 days is the one setting everywhere, applied before the first tidy, and three tests check it.
- Four rules of the stand-in controller (the one the brain uses in tests) had no test of their own: the wheels
  held still while the hips move; the sit that gives up when a hip stops moving; backing away only along the path
  just driven; no backing away while tall. Each has its own test now.
- Tests: 1,332 pass (was 1,324). All 47 rule removals are caught (was 37 of 37 plus 4 that slipped through).
- Cost: no money; the test suite still takes about 8 minutes.

**What changed.** The robot's brain now follows revision C. In short:
- It drives slower: 0.15 m/s normally, 0.18 m/s only when it can see 30 cm of floor ahead. "Slow" is always 0.075 m/s.
- It drives only when standing. Seated or tall, it says "posture stand first". "Go to" stands up by itself first.
- It backs up only along the path it just drove, and at most 20 cm.
- It turns while driving only gently, at most 30 degrees per second.
- It knows its six edge sensors. It tells you when an edge is "beside me".
- It checks that the body's safety settings match its own. If they do not, it talks but does not move.
- Guests get no home controls until you switch them on.
- Anything that sends, costs money or touches a lock needs a 1-second hold on the crown, or your phone. A spoken "yes" now only counts for "forget that".
- Money fields are never sent. The developer switch is gone.
- The camera in a remote session needs a crown hold at the robot, and each photo makes a shutter sound.
- Guests can leave you a message or ask to be forgotten.
- Its expressions (nod, head shake, tail wag, "working", "sorry" and the others) now come from the persona team's file, the one place where they are written. Before, the brain kept its own copy with slightly different movements.

**What it means for behaviour.** These changes make the robot safer near table edges and more private at home.
- It moves a little slower. It will refuse some requests it used to accept, for example driving while tall, or a long reverse.
- Each refusal comes with one plain sentence that says what to do instead.

**What it costs.**
- No hardware or money cost.
- The test suite takes about 8 minutes on this machine: 1,320 tests, up from 1,223.
- The expressions look a little different from before. Examples: "yes" nods 10 degrees down instead of 12; "ask" no longer tips the head (the persona file keeps the head still); "sorry" also lowers the neck a little and dips the tail; "refuse" plays no sound of its own (the robot says the refusal in words). The persona team should look at three small points in its own file (see "Not done").

## Results

| | Before (revision B base) | After the step 8 patches, before this work | After |
|---|---|---|---|
| Brain test suite | 1223 passed | 408 failed, 858 passed | **1320 passed, 0 failed, 0 skipped** |
| Quickstart, virtual controller | stand, glide, sit | - | exit 0: stand, glide 40 cm, tall, `go` refused in tall (0 mm moved), sit |
| Quickstart, C++ host build | - | - | exit 0, the same answers; protocol 2.1; both checksums agree |
| Mutations (one per new refusal, privacy and expression rule) | - | - | 37 of 37 caught |
| Expressions from the persona file | - | brain's own copy | `gen_expressions.py --check` exit 0: the generated copy (13 expressions) |
| Tool description lines | 40 | - | 8 changed (from the revision C spec), checked against limits.json by a test |

Logs: `logs/base_pytest.log`, `logs/before_pytest_summary.txt` and `logs/before_failed.txt`, `logs/run8_pytest.log` (before Q19/Q23, 1313 passed), `logs/run9_pytest.log` (after, 1320 passed), `logs/quickstart_virtual.log`, `logs/quickstart_cpp_host.log` with `logs/quickstart_host_server.log` (1808 ticks, worst tick 431 us), `logs/mutations.log`, `logs/tool_descriptions_changed.txt`.

**Fresh check.** A fresh copy of the base was built by applying, in order:
1. The design steps 0 and 1: spec `7c9fa276...`, budgets PASS.
2. The protocol bundle: the generated files have the protocol bundle's sha256.
3. The firmware bundle.
4. APPLY step 8's two patches, then `brain.diff` and `persona_STOP_DESIGN.diff`.

Each step exits 0. The result is byte for byte the private copy for `brain/`, `persona/`, `protocol/` and `firmware/`. Logs: `logs/fresh_design.log`, `logs/fresh_protocol_firmware.log`, `logs/fresh_brain_apply.log`, `logs/fresh_brain_pytest.log` (1313 passed, before the Q19/Q23 work).

**Second fresh check (after Q19/Q23).** A new copy of the base, with `design/`, `protocol/` and `firmware/` taken from the first fresh copy (built from their bundles; 0 differences from the private copy), then APPLY step 8's two patches, the new `brain.diff` (47 files), `persona_STOP_DESIGN.diff` and `scripts/gen_expressions.py` (REGENERATE.md step 4). Each exits 0; `brain/`, `persona/`, `protocol/`, `firmware/` and `design/` are byte for byte the private copy. Logs: `logs/fresh2_brain_apply.log`, `logs/fresh2_brain_pytest.log`.

**The quickstart log, described.**
1. HELLO: result 0, protocol 2.1, `limits_ok=True limits_ext_ok=True`.
2. `posture stand`: "Now in posture stand."
3. `go 40 cm, turn 90`: "Turned 90 deg left, moved 40 cm forward. Stopped: done."
4. `posture tall`: "Now in posture tall."
5. `go 20 cm`: "Did not move: I drive only when standing, not tall; I have to lower myself to standing first. Use posture stand first." The robot did not move.
6. `posture sit`: "Now in posture sit."
7. Status and the final state: sit, (0 mm, 400 mm, 90 deg), no faults.

The C++ host and the virtual controller give the same answers. The only difference is under 1 mm of odometry.

## Work items: file and proving test

| Item | Files | Test that proves it (mutation) |
|---|---|---|
| go speeds 0.15 / 0.18 m/s, true ranges in the descriptions | `body/body.py` (`_speed_for`); descriptions from `design/spec.json` | `test_revc_body.py::test_tool_descriptions_state_the_true_ranges`, `test_body.py::test_stand_go_and_leases_only_while_the_move_is_watched` |
| Slow pace fixed at 75 mm/s (reverse 25, yaw 25 / 15) | `body/body.py` (`_speed_for`, `_yaw_for`) | `test_body.py::test_pace_slow_is_fixed_at_half_the_level_cap_and_half_the_yaw_rate` (M17) |
| go distance -20..100; reverse only as a retrace of at most 20 cm | `body/body.py`, `virtual_mcu/core.py` (C9a, retrace allowance) | `test_revc_body.py::test_go_back_only_as_a_retrace_of_what_was_driven` (M15), `test_revc_motion.py::test_reverse_is_a_retrace_capped_at_the_allowance_max` (M2, M3), `test_a_turn_on_the_spot_spends_the_retrace_allowance` |
| go refused seated or tall; go_to stands first | `body/body.py`, `tools/toolbox.py`, `virtual_mcu/core.py` (C9 travel posture) | `test_revc_body.py::test_go_is_refused_tall_in_plain_words_and_go_to_stands_first` (M14, M16), `test_revc_motion.py::test_wheels_move_only_in_stand_and_say_the_posture` (M1) |
| Speed and yaw together only inside the arc rule (30 deg/s) | `body/body.py` (`_yaw_for` arc), `virtual_mcu/core.py` | `test_revc_motion.py::test_speed_and_yaw_together_only_inside_the_arc_caps` (M4) |
| Six cliff readings, the side row named | `link/codec.py`, `body/body.py` (`ROW_WORDS`, `_reason_text`), `virtual_mcu/core.py` | `test_revc_motion.py::test_side_cliff_stops_both_ways_with_its_own_reason` (M7), `test_revc_body.py::test_the_side_row_has_a_spoken_name` (M18), `test_body.py::test_snapshot_has_what_the_brain_needs` |
| REVERSE_NOT_RETRACE and ERR_POSTURE in plain words | `body/body.py` (`_posture_refusal_text`, refusal texts) | `test_revc_body.py` (both refusal tests), `test_tools.py::test_posture_go_and_stop` |
| Knock time from the new profile; the knock stays bench-gated | `body/body.py` (`knock_time_s`), `virtual_mcu/core.py` (knock gate) | `test_revc_motion.py::test_knock_is_refused_dev_only_on_the_robot_build` (M9); knock tests still run on the host build |
| No TALL in slope mode; slope caps | `virtual_mcu/core.py`, `body/body.py` (text) | `test_revc_motion.py::test_slope_mode_lowers_tall_refuses_tall_and_caps_speed_and_spin` (M6) |
| VM: settle, stale cliff, stalled joint, HELLO minor, LIMITS_EXT, SIM_STATUS, envelope guard | `virtual_mcu/core.py`, `link/link.py` | `test_revc_motion.py` (M5, M8, M10), `test_protocol_scenarios.py::test_revc_envelope_guard_stops_two_motions` (M11) |
| Q22 limits_ext_crc32; every motion tool refused on a mismatch | `link/link.py`, `link/codec.py`, `body/body.py` | `test_revc_body.py::test_q22_a_spine_with_other_settings_gets_no_lease_and_no_motion` (M12, M13) |
| Q25 house classes per entity, guest switch off, three lines | `policy.py`, `data/policy_defaults.json` | `test_revc_privacy.py::test_q25_*` (M19, M20, M21), `test_fix_leftovers.py::test_q25_*` |
| Q26 crown hold of at least 1.0 s or the phone; spoken yes only for forget | `policy.py`, `app/session.py` | `test_app_session.py::test_confirm_question_answered_by_a_crown_hold_not_a_spoken_yes` (M22, M23), `test_confirm_by_phone_and_a_spoken_yes_only_for_forget`, `test_revc_privacy.py::test_q26_*` (M32) |
| Q17 money fields and values denied; owner table read-only | `policy.py`, `app/session.py` | `test_revc_privacy.py::test_q17_*` (M24, M25) |
| Q13 retention 90 / 7 / 30, messages 7, undo never under 7, audit redacts outside tools | `data/app_defaults.json`, `app/memory.py`, `policy.py` | `test_revc_privacy.py::test_q13_*` (M26, M27) |
| Q15 developer switch removed | `policy.py`, `app/session.py`, `data/policy_defaults.json` | `test_revc_privacy.py::test_q15_no_developer_switch` (M28), `test_fix_review_app.py::test_b17_*` |
| Q18 no `--local-console`; camera after a crown hold after the announcement; chime and eye flash | `mcp_stdio.py`, `policy.py`, `tools/toolbox.py`, `body/devices.py` | `test_revc_privacy.py::test_q18_*` (M29), `test_policy.py::test_policy_in_front_of_the_tools` (M30) |
| Q31 leave_message and forget_me for guests | `app/memory.py`, `app/session.py`, `data/policy_defaults.json`, `data/tool_motion.json`, `reflex.py` | `test_revc_privacy.py::test_q31_*` (M31) |
| STOP_DESIGN figures from a command | `scripts/stop_design_figures.py`; `persona/evals/round4/STOP_DESIGN.md` (`persona_STOP_DESIGN.diff`) | `logs/stop_design_figures.log` |
| Q19/Q23 expressions from `persona/expressions.json` | new `scripts/gen_expressions.py`, new `data/expression_map.json` (every brain-side mapping choice), `data/expressions.json` generated; `open_proposals.py` (Q19 removed) | `test_revc_expressions.py` (7 tests; M33 to M37), `test_fix_review_app.py::test_b14_*` and `test_tools.py::test_express_all_thirteen_states_within_six_seconds` play every expression |
| Round 4 stop design intact | untouched: `Body._send` gate, the hold on speech, stop words | all `test_round4_fixes*.py` pass, 2 rewritten for revision C figures only |

The founder decisions still open use the safe default. Each is one named constant:
- `policy.py`: `GUEST_HOUSE_CONTROLS_DEFAULT = False`, `SPOKEN_YES_ANSWERS = ("mcp__memory__forget",)`, `CROWN_HOLD_MIN_S = 1.0`, `REMOTE_CAMERA_WITHOUT_PERSON = False`, `POLICY_TABLE_DIR = "/var/lib/risha/policy"`.
- `app/memory.py`: `UNDO_DAYS_MIN = 7`.

## Mutation table

37 mutations. Each removed one rule in a copy of the package; the named test failed every time. The full table is in `logs/mutations.log`, and the script is `mutations.py`.

| id | rule removed | failing test |
|---|---|---|
| M1 | wheels only in STAND | test_revc_motion::test_wheels_move_only_in_stand_and_say_the_posture |
| M2 | reverse only as a retrace | test_revc_motion::test_reverse_is_a_retrace_capped_at_the_allowance_max |
| M3 | retrace capped at 200 mm | same |
| M4 | arc caps | test_revc_motion::test_speed_and_yaw_together_only_inside_the_arc_caps |
| M5 | start settle 200 ms | test_revc_motion::test_wheels_wait_the_start_settle_after_the_hips_stop |
| M6 | no TALL in slope mode | test_revc_motion::test_slope_mode_lowers_tall_refuses_tall_and_caps_speed_and_spin |
| M7 | side cliff reason | test_revc_motion::test_side_cliff_stops_both_ways_with_its_own_reason |
| M8 | stale cliff = no floor | test_revc_motion::test_a_stale_cliff_sensor_counts_as_no_floor_then_raises_a_fault |
| M9 | knock bench gate | test_revc_motion::test_knock_is_refused_dev_only_on_the_robot_build |
| M10 | HELLO minor check | test_revc_motion::test_hello_below_proto_minor_min_is_refused |
| M11 | envelope guard | test_protocol_scenarios::test_revc_envelope_guard_stops_two_motions |
| M12 | Q22 link compare | test_revc_body::test_q22_a_spine_with_other_settings_gets_no_lease_and_no_motion |
| M13 | Q22 body refusal | same |
| M14 | go refused seated or tall | test_revc_body::test_go_is_refused_tall_in_plain_words_and_go_to_stands_first |
| M15 | no turning reverse | test_revc_body::test_go_back_only_as_a_retrace_of_what_was_driven |
| M16 | go_to stands first | test_revc_body::test_go_is_refused_tall_in_plain_words_and_go_to_stands_first |
| M17 | slow pace fixed | test_body::test_pace_slow_is_fixed_at_half_the_level_cap_and_half_the_yaw_rate |
| M18 | side row words | test_revc_body::test_the_side_row_has_a_spoken_name |
| M19 | Q25 guest switch default off | test_revc_privacy::test_q25_guest_switch_is_off_until_the_owner_answers |
| M20 | Q25 security owner-only | test_revc_privacy::test_q25_guest_house_calls_follow_the_owner_table[True] |
| M21 | Q25 switch respected | test_revc_privacy::test_q25_guest_house_calls_follow_the_owner_table[False] |
| M22 | Q26 spoken yes ignored | test_app_session::test_confirm_question_answered_by_a_crown_hold_not_a_spoken_yes |
| M23 | Q26 hold at least 1.0 s | same |
| M24 | Q17 money values | test_revc_privacy::test_q17_money_fields_and_values_are_refused_whatever_the_table_says |
| M25 | Q17 table read-only | test_revc_privacy::test_q17_owner_table_writable_by_the_brain_is_refused |
| M26 | Q13 audit redaction | test_revc_privacy::test_q13_audit_log_redacts_outside_tools_and_keeps_body_tools |
| M27 | Q13 undo at least 7 days | test_revc_privacy::test_q13_retention_defaults_and_tidy |
| M28 | Q15 developer tools refused | test_revc_privacy::test_q15_no_developer_switch |
| M29 | Q18 hold after announcement | test_revc_privacy::test_q18_camera_only_after_a_crown_hold_after_the_announcement |
| M30 | Q18 shutter chime | test_policy::test_policy_in_front_of_the_tools |
| M31 | Q31 guest message | test_revc_privacy::test_q31_guest_memory_calls |
| M32 | Q26 confirm_by in policy | test_revc_privacy::test_q26_confirm_by_follows_the_kind_of_call |
| M33 | Q19 offsets measured from the rest pose (generator) | test_revc_expressions::test_every_persona_pose_is_reached_by_the_brain_frames |
| M34 | Q19 the brain file is the generated copy (hand edit) | test_revc_expressions::test_brain_expressions_are_the_generated_copy_of_the_persona_file |
| M35 | Q19 thinking played up to its hold (map) | same |
| M36 | Q19 spoken cues play no sound (generator) | same |
| M37 | Q19 a gesture lasts at most 6 s (generator) | test_revc_expressions::test_the_generator_refuses_a_state_longer_than_the_express_tool_allows |

## Tests before and after, by name

The full lists are in `logs/test_inventory.txt`. Test functions: 413 before, 459 after.
- 350 unchanged.
- 54 rewritten. Each one now reads limits.json or the vectors, or follows a rule that changed by design; each carries a comment.
- 9 renamed.
- 46 new.
- None deleted, skipped or marked xfail.

**Renamed (old → new)**, each because the rule changed by design:
- `test_app_mcp_stdio::test_owner_at_the_robot_console_is_not_a_remote_session` → `..._is_a_remote_session_too` (Q18)
- `test_app_session::test_confirm_question_answered_by_a_spoken_yes` → `..._by_a_crown_hold_not_a_spoken_yes` (Q26)
- `test_app_session::test_think_hard_needs_owner_and_a_spoken_yes` → `..._and_a_crown_hold` (Q26)
- `test_body::test_pace_slow_is_half_the_cap_in_force_and_half_the_yaw_rate` → `test_pace_slow_is_fixed_at_half_the_level_cap_and_half_the_yaw_rate` (Q14)
- `test_fix_leftovers::test_c_a_lagging_hip_that_answers_raises_servo_stall_and_keeps_power` → `..._and_gives_up` (Q2)
- `test_fix_review_app::test_b14_..._revision_b_head_pitch_range` → `test_b14_..._head_pitch_range` (limits range)
- `test_fix_review_app::test_b17_developer_switch_asks_per_command_and_never_reaches_the_key` → `test_b17_no_developer_switch_and_never_the_key` (Q15)
- `test_fix_review_app::test_b17_s03_guest_session_offers_no_builtin_tools_even_with_the_switch` → `test_b17_s03_no_session_offers_builtin_tools` (Q15)
- `test_protocol_scenarios::test_there_are_21_scenarios` → `test_every_scenario_of_the_vectors_is_run` (count read from the vectors)

**Rewritten (54):** see `logs/test_inventory.txt`, section REWRITTEN. They are spread across these files:
- `test_virtual_mcu.py` 15
- `test_body.py` 6
- `test_policy.py` 5
- `test_fix_leftovers.py` 5
- `test_fix_review_app.py` 5
- `test_codec_vectors.py` 3
- `test_tools.py` 3
- `test_fix_firmware_alignment.py`, `test_reflex.py` and `test_round4_software.py` 2 each
- `test_app_mcp_stdio.py`, `test_link.py`, `test_open_proposals.py`, `test_protocol_scenarios.py`, `test_round4_fixes.py` and `test_round4_fixes8.py` 1 each

Some to note:
- `test_protocol_scenarios::test_scenario[scn_b_envelope_guard_stops_two_motions]` now checks the refusal of a stale vector (SPEC_ISSUES RC-1, firmware C-9). The guard itself runs in the new revision C test.
- `test_round4_fixes::test_v1` matches the audit input in its redacted form (Q13).
- `test_open_proposals::test_warn_open_returns_one_line_per_proposal` also checks that Q19 has left the open list.
- `test_round4_fixes8::test_g4` waits for 3/4 of the level cap read from limits instead of a fixed 150 mm/s, which a 150 mm/s cap never passes.

**New (46):**
- `test_revc_expressions.py`: 7 (Q19/Q23)
- `test_revc_motion.py`: 13
- `test_revc_body.py`: 5
- `test_revc_privacy.py`: 19 functions, 20 cases
- `test_protocol_scenarios.py::test_revc_envelope_guard_stops_two_motions`
- `test_app_session.py::test_confirm_by_phone_and_a_spoken_yes_only_for_forget`

**Timing tests.** None failed in the final runs (run 7 and run 8: 1313 passed each; run 9: 1320 passed), so no rerun was needed.

## Not done

- **Q19/Q23 is done as a generated copy; the mapping is the brain team's proposal.** The persona file (absolute-time frames from rest, eye objects, persona sound names) and the brain's player (segments, eye state names, speaker sound ids) keep their formats. Every choice of the mapping is in `brain/risha_brain/data/expression_map.json` (SPEC_ISSUES RC-2); the persona team should read it once. Not played: working's tail metronome, looping, and light details (segments, second colour, blink count).
- **Three points for the persona team in `persona/expressions.json`** (not changed here): `sorry` ends with the neck at N2 30 deg, not at rest (25.3 deg); `attention` and `sleepy` end away from rest. Played as offsets from where the head starts, a repeated gesture adds the offset again (the spine's soft ranges and envelope still hold). `asking_permission` keeps the head at rest, so `ask` moves no joint.
- **Integration (for that team):** `integration/tests/test_review_fixes.py::test_cross_head_pitch_fails_on_a_planted_brain_frame` and `::test_cross_head_pitch_warns_by_name_for_the_spine_poses` fail in the private copy both before and after the Q19/Q23 work (`integration/collision_free.json` is still the revision B range); the `cross_check.py` warning "the brain plays its own copy, clamped" is now out of date.
- **`persona_STOP_DESIGN.diff` changes a persona file.** The persona team should carry it in its own bundle; it is in this folder only because the figures came from the brain's script.
- **Tuck.** The brain holds no tuck angle. The spine owns the poses, so "tuck from limits.json" needed no brain change.
- **The stale vector `scn_b_envelope_guard_stops_two_motions`** is for the protocol team to regenerate.
- **Steps that would call a real model** (`e2e/run_e2e.py`) were not run: no paid model calls in this stage.
- **Hardware.** Nothing was run on hardware.

## Integration lane update (2026-12-16): `brain.diff` re-made

Running the brain's virtual controller and the firmware side by side (APPLY step 10, the differential test) found
three differences that were faults of the virtual controller; the integration lane fixed each at its cause and
re-made `brain.diff` (allowed by its task; previous sha256 `0d6bfeac...`). Recorded in brain `SPEC_ISSUES.md`
RC-6 to RC-9.

| Entry | Change | Test (fails without it) |
|---|---|---|
| RC-6 | the protocol re-made the stale vector (protocol C-8), so `test_protocol_scenarios.py` runs every scenario in full; the `STALE_REV_B` special case is gone | new `test_envelope_guard_vector_starts_inside_the_revision_c_envelope` |
| RC-7 | arc to spin: the arc cap holds while the body still moves forward (`(tv > 0 or v_c > 0) and td != 0`) | new `test_revc_motion.py::test_arc_to_spin_keeps_the_arc_cap_while_moving_forward` (`apply/integration/logs/mut_brain_arc.log`) |
| RC-8 | turn caps as whole mm/s rim speeds rounded down, as the firmware (`yaw_rim_cap`): 49.34 deg/s for the 50 deg/s cap | new `test_revc_motion.py::test_turn_caps_are_whole_mm_s_rim_speeds_rounded_down_as_the_firmware` (`mut_brain_rounding.log`); rewritten `test_virtual_mcu.py::test_wheel_speed_caps_by_direction_and_floor` (was: spin at exactly 50.00 deg/s; now: the rounded cap, never above 50) |
| RC-9 | slope mode compares the pitch reading with the reference that made it, so cutting the motors while standing on a level floor no longer starts slope mode | new `test_revc_motion.py::test_motors_cut_standing_on_a_level_floor_do_not_start_slope_mode` (`mut_brain_slope_ref.log`) |

- Files in the diff that changed: `risha_brain/virtual_mcu/core.py`, `tests/test_protocol_scenarios.py`,
  `tests/test_revc_motion.py`, `tests/test_virtual_mcu.py`, `README.md`, `VERIFICATION.md`, `SPEC_ISSUES.md`.
  The file list (47 files) is unchanged.
- Expected results that change from `REGENERATE.md`: pytest `1324 passed`, 0 failed, 0 skipped (README and
  VERIFICATION written by `scripts/doc_counts.py`; `--check` exit 0). Test functions 463 (351 unchanged, 53
  rewritten, 9 renamed, 50 new).
- The 37-entry mutation table of this bundle (`mutations.py`) was not re-run; the three new rules have their own
  removals above.
- New diff: `brain.diff` sha256 `1f87dc468284e05f46e7aa372daf65c5edbf6e9002fcd5770827ba00d7f1280a`, 316666 bytes. Applied on a fresh copy of the base by following `apply/LANDING-MIND.md`
  (`apply/integration/logs/fresh_landing.log`).

## CHECK-MIND fix round 1 (2026-12-16): `brain.diff` re-made

The independent check (`apply/CHECK-MIND.md`) found M2, M3, M4 and M7 in the brain. Each was fixed at its cause.

| Finding | Cause and fix | File | Test (fails without it; bundle mutation) |
|---|---|---|---|
| M4: decision 29's 30-day audit retention rested on one untested line; `AuditLog` default 90 days; `mcp_stdio.py` used the default and never tidied | `policy.AUDIT_RETENTION_DAYS` is read from `app_defaults.json` "audit_retention_days" (the one value) and is every AuditLog's default. Found on the way: the app set the figure only **after** its tidy at start, so that tidy used 90 days; it now sets it first. The stdio server tidies at start. Brain SPEC_ISSUES RC-10 | `risha_brain/policy.py`, `risha_brain/app/session.py`, `risha_brain/mcp_stdio.py` | `test_revc_privacy.py::test_q13_audit_log_default_is_the_app_figure` (M46), `::test_q13_the_app_applies_its_audit_figure_before_the_first_tidy` (M44 = check B17, M45 the old order), `test_app_mcp_stdio.py::test_stdio_server_tidies_its_audit_log_to_the_app_figure` (M47) |
| M2: wheel hold during hip moves (check V01) unguarded | test gap | `tests/test_revc_motion.py` | `test_wheel_hold_during_every_hip_move_posture_and_reflex_sit`: WHEEL_HOLD in the property and in SIM_STATUS during SIT to STAND and on every tick of a reflex sit's hip phase (M38, M39) |
| M2: sit-done bound (check V11) unguarded | test gap; the virtual controller had no slow-servo input. Added `Inject.hip_rate_cdps` (the firmware test hal's `hip_rate_cdps`) | `risha_brain/virtual_mcu/core.py`, `tests/test_revc_motion.py` | `test_sit_done_bound_ends_a_sit_whose_hips_stop_progressing`: hips at 1 deg/s, motors off at most `sit_no_progress_ms` + 2 ticks after the deadline, hips short of the sit angle (M42) |
| M2: back-off inside the retrace allowance (check V13) unguarded | test gap | `tests/test_revc_motion.py` | `test_edge_backoff_in_reverse_stays_inside_the_retrace_allowance`: driving 15 mm/s from rest, allowance under `backoff_stand_mm` at the trip, back-off between half the allowance and the allowance + 1 mm (M43) |
| M3: "no back-off in TALL" only as a whole (check V10) | the decision moved, unchanged, into `VirtualMCU.edge_backoff_dir` (as the firmware's) | `risha_brain/virtual_mcu/core.py`, `tests/test_revc_motion.py` | `test_no_backoff_in_tall_layer_1_the_decision` (with the TALL figure raised to the STAND one for that test, a stern trip in TALL still does not move; M40) and `test_no_backoff_in_tall_layer_2_the_figure` (M41) |
| M7: `test_round4_fixes8` typed J = 2000/0.2 | the brake rate and the planned-stop ramp read from limits.json (`motion.wheel_brake_mm_s2`, `safety.planned_stop_ramp_ms`); same values today | `tests/test_round4_fixes8.py` | the file's 9 test functions (11 cases) pass with the read figures |

- The bundle's `mutations.py`: M38 to M47 added (10). It also counted a pytest collection error as a catch; now
  only a failing test counts, and the docstring says the brain folder must sit in a copy of the robot tree (as
  REGENERATE step 6 does). All 47 run in such a copy: **47 of 47 caught** (`logs/fix1_mutations.log`). The
  check's own run with V01+V11+V13 applied to the full suite (1,323 passed) is answered by M38, M42 and M43.
- Tests before and after: 1,324 passed, then **1,332 passed in 506 s** (`logs/fix1_pytest_tail.log`; README and
  VERIFICATION written by `scripts/doc_counts.py`, `--check` exit 0). Test functions 471 (413 in revision B):
  351 unchanged, 53 rewritten, 9 renamed, 58 new (`logs/fix1_test_inventory.txt`). New in this round: 8 (5 in
  `test_revc_motion.py`, 2 in `test_revc_privacy.py`, 1 in `test_app_mcp_stdio.py`). None removed, skipped or
  marked xfail; no limit or check loosened.
- Files in the diff that changed: `risha_brain/policy.py`, `risha_brain/app/session.py`, `risha_brain/mcp_stdio.py`,
  `risha_brain/virtual_mcu/core.py`, `tests/test_revc_motion.py`, `tests/test_revc_privacy.py`,
  `tests/test_app_mcp_stdio.py`, `tests/test_round4_fixes8.py`, `README.md`, `VERIFICATION.md`, `SPEC_ISSUES.md`
  (RC-10). The file list (47 files) is unchanged.
- **For the landing team:** `tests/test_round4_fixes8.py` belongs to character round 4. It is unchanged in the
  official tree since the base (checked 2026-12-16). If round 4 changes it before landing, the hunk around `J = `
  may need carrying by hand: read the brake rate and the ramp from limits.json as above.
- New diff: `brain.diff` sha256 `2859a7f34798d1bcfc6f4f7e23b3b71bc36a3daf54d3451841d98065804941ad`, 330611
  bytes (previous `1f87dc46...`). Applied on a fresh copy of the base by following `apply/LANDING-MIND.md`
  (`apply/integration/logs/fix1_fresh_landing.log`: every step as expected; its `run_all.sh` ALL PASSED).
- Behaviour: the robot moves exactly as before. The audit log now keeps 30 days from the first tidy, and the
  owner-mode helper's log too.

## CHECK-MIND round 2 (2026-12-16): `brain.diff` re-made

The re-check of the fix round (`apply/CHECK-MIND.md`, "Re-check, round 1") found M101, M103 and M104 in the brain
(M102 is the firmware's). Each is fixed; brain SPEC_ISSUES RC-11 and RC-12. Progress:
`design/rev-c/PROGRESS-install-mind-fix-2.md`.

| Finding | Cause and fix | File | Test (fails without it; bundle mutation) |
|---|---|---|---|
| M104: decision 29's 30 days (and the journal, undo and message figures) applied only at start; a brain running 40 days keeps 40 days (older than revision C) | nothing tidied while running (`MemoryBook.tidy` even said "at start and nightly"). Fixed at the cause: the figures are applied at start and once a day while running. One period, `policy.RETENTION_TIDY_PERIOD_S` (86,400 s). `AuditLog.tidy_if_due()` tidies when a day has passed on the log's own clock; the app's lag watch (it runs every 10 ms) calls `RishaApp.retention_tidy_if_due()` (memory and audit; one subtraction when not due); the owner-mode stdio server runs a retention loop that asks its log every `mcp_stdio.RETENTION_CHECK_S` (3,600 s). The check's alternative (record "applied at each start" in decision 29) was not needed | `risha_brain/policy.py`, `risha_brain/app/session.py`, `risha_brain/mcp_stdio.py` (`app/memory.py` is not touched: its docstring already says "at start and nightly", which is now true; a docstring edit there was tried and undone, because `memory.py` is in the r7b measurement record and persona `test_i13_r7b_manifest_verifies_and_catches_a_planted_change` allows no drift in it) | `test_revc_privacy.py::test_m104_audit_log_tidies_once_a_day_on_its_own_clock` (31 days later: due, the old line goes; half a day: not due; a day and a bit: runs; M55), `::test_m104_the_app_applies_the_retention_figures_once_a_day_while_running` (an audit line and a journal day past their figures: kept 0.9 day after start, gone after 1.1 day, by the app's own lag watch; M53, M56, M57, M58), `test_app_mcp_stdio.py::test_stdio_server_tidies_its_audit_log_once_a_day_while_running` (M54) |
| M103: "no back-off toward a row that has no floor": layer 1 (the decision) alone (N07), and both layers (N07b), survived the whole brain suite; only the differential `both_rows_cliff` saw it | test gap. With layer 2 in place a wrong decision moves no wheel, so the controller now records the decision of its last cliff trip (`VirtualMCU.edge_dir_last`, observer only, as the firmware's `last_edge_backoff_dir()`) | `risha_brain/virtual_mcu/core.py`, `tests/test_revc_motion.py` | `test_no_backoff_toward_a_row_with_no_floor_layer_1_the_decision` (direct calls, each beside the call that does give a direction), `::test_no_backoff_toward_a_row_with_no_floor_layer_1_whole_chain` (stern row off before the drive, bow trip: decided 0, no reverse; bow row off before standing, parked stern trip: decided 0, no forward; M48 the reflex not asking `edge_backoff_dir`, M49 = N07, M50), `::test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2` (forward and reverse; without the second trip the forward back-off goes over half of `backoff_stand_mm`; M51, M52) |
| M101: `test_round4_fixes6.py::brake_mm` typed 2000 / 0.2, 200 and 4000 | the brake rate and the planned-stop ramp read from limits.json (`motion.wheel_brake_mm_s2`, `safety.planned_stop_ramp_ms`), as `test_round4_fixes8` does; 200 and 4000 are derived (the speed shed in the ramp, twice the brake rate). Same values today: largest difference to the typed formula over 0 to 399 mm/s 3e-14 mm | `tests/test_round4_fixes6.py` | the file's tests pass with the read figures (56 passed with `test_revc_privacy.py` and `test_app_mcp_stdio.py`) |

Mutations of this round (`logs/fix2_mutations.jsonl`, the round's own tool `logs/fix2_mut.py`, each applied alone in a
copy of the private tree, the named test files run whole):

| Mutation | Rule removed | Result |
|---|---|---|
| N06 | the virtual reflex does not ask `edge_backoff_dir` (inline, no posture check) | CAUGHT: `test_no_backoff_in_tall_layer_1_the_decision` |
| V10 | back-off decided in any posture but SIT | CAUGHT: the same |
| N07 | layer 1: a moving bow trip reverses with the stern row off | CAUGHT: both layer 1 tests (survived the whole suite in the re-check) |
| N04py | layer 1: a parked stern trip drives forward with the bow row off | CAUGHT: both layer 1 tests |
| P2R | layer 2, reverse: no stop when the stern row trips | CAUGHT: `test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2` |
| P2F | layer 2, forward: no stop when the bow or side row trips | CAUGHT: the same |
| N07b | both layers | CAUGHT: all three new tests (survived the whole suite in the re-check) |
| D1 | the app's lag watch no longer applies the figures | CAUGHT: `test_m104_the_app_applies_the_retention_figures_once_a_day_while_running` |
| D2 | the stdio server does not start its retention loop | CAUGHT: `test_stdio_server_tidies_its_audit_log_once_a_day_while_running` |
| D3 | `AuditLog.tidy_if_due` never due | CAUGHT: `test_m104_audit_log_tidies_once_a_day_on_its_own_clock` and the stdio test |
| D4, D5 | the app's daily tidy skips the audit log; skips the journal and messages | CAUGHT: the app test |
| D6 | the app's check every 100 days instead of every day | CAUGHT: the app test |

- The bundle's `mutations.py`: M48 to M58 added (11; N07b needs two edits, which the bundle tool's one-edit
  format does not take: it is in `logs/fix2_mutations.jsonl`). Run on M48 to M58 in a copy of the robot tree:
  **11 of 11 caught** (`logs/fix2_bundle_mutations.log`).
- Tests before and after: 1,332 passed, then **1,338 passed** (`logs/fix2_pytest_tail.log`, 537 s; a first run had 1 failed, 1,337 passed: see "Not done" below; README and
  VERIFICATION written by `scripts/doc_counts.py`, `--check` exit 0). New in this round: 6 (3 in
  `test_revc_motion.py`, 2 in `test_revc_privacy.py`, 1 in `test_app_mcp_stdio.py`). Test functions 477 (413 in
  revision B): 351 unchanged, 53 rewritten, 9 renamed, 64 new (`logs/fix2_test_inventory.txt`). Changed: `brake_mm` in
  `test_round4_fixes6.py` (a helper; the rule it computes is unchanged). Kept unchanged:
  `test_q13_retention_defaults_and_tidy` (it calls `tidy()` itself and still passes). None removed, skipped or
  marked xfail; no limit or check loosened.
- Files in the diff that changed: `risha_brain/policy.py`, `risha_brain/app/session.py`,
  `risha_brain/mcp_stdio.py`, `risha_brain/virtual_mcu/core.py`, `tests/test_revc_motion.py`,
  `tests/test_revc_privacy.py`, `tests/test_app_mcp_stdio.py`, `README.md` and `VERIFICATION.md` (counts),
  `SPEC_ISSUES.md` (RC-11, RC-12), and one file new to the diff: `tests/test_round4_fixes6.py`. The diff now
  patches **48 files** (was 47).
- **For the landing team:** `tests/test_round4_fixes6.py` belongs to character round 4, as `test_round4_fixes8.py`
  does. Both are unchanged in the official tree since the base (checked 2026-12-16). If round 4 changes
  `test_round4_fixes6.py` before landing, carry the `brake_mm` hunk by hand: read the brake rate and the ramp from
  limits.json as above.
- New diff: `brain.diff` sha256 `337b93ac22a168fd46646bdc5e8b8866aaad84277e392ffb17d8eef64b6fd370`, 349100 bytes (previous `2859a7f3...`). Applied on a fresh copy of
  the base by following `apply/LANDING-MIND.md` (`apply/integration/logs/fix2_fresh_landing.log`).
- Behaviour: the robot moves exactly as before. The brain now clears its logs once a day while running, as well as
  at start.
- Not done: the differential test was not given a new scenario for M103 (the three tests above catch each layer on
  the virtual controller, and the firmware's own test on the C++ one).
- Not done, open since fix round 1: the heartbeat helper's link drop. The first full run of this round had one
  failure, `tests/test_round4_fixes4.py::test_r1_the_hold_comes_before_the_model_turn_and_tells_the_model_what_was_interrupted`
  (no "hold" event), right after the log line "the heartbeat helper stopped: the event loop had not checked in for
  58333129 ms" (`logs/fix2_pytest_run1_failure.log`). That figure is the machine's uptime at the time (`/proc/uptime`
  58660 s about five minutes later): the helper read a check-in time of 0. It is the same signature as the one
  skill-clip miss of fix round 1 (integration VERIFICATION C.0). Alone the test passed 3 of 3
  (`logs/fix2_r1_hold_alone.log`); the second full run passed 1,338 of 1,338. I read `link/hb_helper.py` and the
  helper code in `link/link.py` (unchanged since the base, untouched by revision C) and did not find how the
  check-in field can read 0; the cause is still not found. The fault errs on the safe side (the link drops and the
  spine sits the robot), but it is a real fault and belongs to the brain team before landing.

## CHECK-MIND round 3 (2026-12-16): `brain.diff` re-made

The re-check of round 2 (`apply/CHECK-MIND.md`, "Re-check, round 2") found M201, M202, M203 and M204. M201 and M203
are the brain's; M202 and M204 have a virtual-controller side here and a firmware side in `../firmware/REPORT.md`.
Brain SPEC_ISSUES RC-13 (new) and RC-12 (round 3 paragraph). Progress: `design/rev-c/PROGRESS-install-mind-fix-3.md`.

| Finding | Cause and fix | File | Test (fails without it; bundle mutation) |
|---|---|---|---|
| M201 (minor): a torn UTF-8 sequence at the end of `audit.jsonl` made `AuditLog.tidy` raise `UnicodeDecodeError`; callers caught only `OSError`: the app did not start (since revision B), the stdio server's start failed, the daily tidy ended the lag watch | fixed at the cause: `tidy` reads bytes and decodes line by line; a line that does not decode goes like any other unreadable line, the good lines stay (splitting bytes also stops a raw U+2028 inside a text from cutting its line in two). Then, at every caller of a retention tidy, `except (OSError, ValueError)`: app start (`_attach_state`), `start()`'s memory tidy, the daily tidy's memory and audit parts, the stdio server's start and its retention loop. The lag watch logs any error of the daily tidy and keeps running (`except Exception`, so the loop-stall report can never be ended by a tidy) | `risha_brain/policy.py`, `risha_brain/app/session.py`, `risha_brain/mcp_stdio.py` | `test_revc_privacy.py::test_m201_audit_tidy_drops_a_torn_last_line_and_keeps_the_rest` (M61), `::test_m201_the_app_starts_and_its_lag_watch_keeps_running_with_a_torn_audit_line`, `::test_m201_a_tidy_error_never_stops_the_app_or_its_daily_tidy` (a tidy that raises `ValueError`: the app starts, the daily tidy runs the other half and returns True, the lag watch outlives any error; M62 to M65), `test_app_session.py::test_m201_app_start_survives_a_tidy_that_raises_value_error` (M66), `test_app_mcp_stdio.py::test_stdio_server_starts_and_keeps_its_daily_tidy_with_a_torn_audit_line`, `::test_stdio_server_survives_a_tidy_that_raises_value_error` (M67, M68). The check's probe `logs/torn_line.py` now prints "AuditLog.tidy: 1", "RishaApp start: ok", "lag watch ended by itself: False" (`logs/fix3_torn_line_probe.log`) |
| M203 (minor): "once a day" of the app's daily tidy was not tested (R09: never recording the time passed) | test gap | `tests/test_revc_privacy.py` | `test_m104_the_app_applies_the_retention_figures_once_a_day_while_running` rewritten: it counts the audit and memory tidies during 0.3 s of the app's lag watch (about 30 loop periods) and requires exactly 1 each, then calls `retention_tidy_if_due()` again and requires False and still 1 (M60) |
| M202 (minor), virtual side: the forward back-off's stop on the side row untested (R08 passed 605) | test gap | `tests/test_revc_motion.py` | `test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2`: the forward case now runs with the second trip on sensor 0 (bow), 4 and 5 (side), each under `0.4 x backoff_stand_mm` (read from limits.json) (M59) |
| M204 (nit), virtual side | none needed (the virtual test already caught R06), but the observer is mirrored so the two controllers keep the same meaning: `VirtualMCU.start_reflex_sit` records the direction it is given; the reflex clears `edge_dir_last` at each trip | `risha_brain/virtual_mcu/core.py` | `test_no_backoff_in_tall_layer_1_the_decision` (R06), `test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2` (O2: the observer dead) |

Mutations of this round (`logs/fix3_mutations.jsonl`, tool `logs/fix3_mut.py`, each alone in a copy of the private
tree; the named test files run whole: 605 tests for the motion set, 418 for the privacy set):

| Mutation | Rule removed | Result |
|---|---|---|
| R08 | the check's survivor: the virtual forward back-off stops on the bow row only | CAUGHT: `test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2` |
| R08b | stops on the side row only | CAUGHT: the same |
| R06 | the sit given an inline decision without the posture check | CAUGHT: `test_no_backoff_in_tall_layer_1_the_decision` |
| O2 | `start_reflex_sit` no longer records the direction | CAUGHT: `test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2` |
| R09 | the check's survivor: the app's daily tidy never records when it ran | CAUGHT: `test_m104_the_app_applies_the_retention_figures_once_a_day_while_running` |
| R09b | R09 with a second edit that changes nothing (an equivalent copy of R09; listed because it ran) | CAUGHT: the same |
| T1 | `AuditLog.tidy` reads the file as text again | CAUGHT: 3 torn-line tests. In the same run `test_fix_review_app.py::test_b14_every_expression_keyframe_and_look_stay_in_the_head_pitch_range` failed too; it reads no audit file, is a real-time test (20 s alone), and passed 3 of 3 alone afterwards (`logs/fix3_b14_alone.log`): a timing miss under load, reported, not changed |
| T1b | decode with `errors="replace"` instead of dropping the line | **SURVIVED** (418 passed). Not a gap in the safety of the fix: a torn tail is not valid JSON with or without the replacement character, so it goes either way (the check itself offered `errors="replace"` as a fix). It would differ only for a line with a bad byte inside a text whose JSON still parses: kept with a replacement character instead of dropped. No test was added for that; stated here |
| T2 to T8 | each caller back to `except OSError` (app start, daily audit, daily memory, `start()`), the lag watch's guard removed, the stdio server's start and loop back to `except OSError` | CAUGHT, each by the test named in the table above |

- The bundle's `mutations.py`: M59 to M68 added; the anchors of M53 and M57 follow the round 3 code (the lag watch's
  `try`, the new `except`). Run on M48 to M68 in a copy of the robot tree: **21 of 21 caught**
  (`logs/fix3_bundle_mutations.log`).
- Tests before and after: 1,338 passed, then **1,344 passed** in 507 s (`logs/fix3_pytest_tail.log`; README and
  VERIFICATION written by `scripts/doc_counts.py`, `--check` exit 0). New: 6 (3 in `test_revc_privacy.py`, 1 in
  `test_app_session.py`, 2 in `test_app_mcp_stdio.py`). Rewritten (the rule unchanged, the test stricter):
  `test_m104_the_app_applies_the_retention_figures_once_a_day_while_running` (counts the tidies),
  `test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2` (side sensors). Test functions 483 (413 in
  revision B): 351 unchanged, 53 rewritten against the base, 9 renamed, 70 new (`logs/fix3_test_inventory.txt`).
  None removed, skipped or marked xfail; no limit or check loosened.
- Files in the diff that changed: `risha_brain/policy.py`, `risha_brain/app/session.py`, `risha_brain/mcp_stdio.py`,
  `risha_brain/virtual_mcu/core.py`, `tests/test_revc_privacy.py`, `tests/test_app_session.py`,
  `tests/test_app_mcp_stdio.py`, `tests/test_revc_motion.py`, `README.md` and `VERIFICATION.md` (counts and the
  round 3 note), `SPEC_ISSUES.md` (RC-12 paragraph, RC-13). Still **48 files**. `app/memory.py` (in the r7b
  measurement record) is not touched: its tidy reads file names only, so it had no decode fault.
- New diff: `brain.diff` sha256 `289c27ffd8e08592dab3bbd87194a1442a4663223d7acb5445be0eaf9faaab73`, 362819 bytes (previous `337b93ac...`).
  Applied to the base after APPLY step 8's two patches it gives the private tree byte for byte; applied on a fresh
  copy of the base by following `apply/LANDING-MIND.md` (`apply/integration/logs/fix3_fresh_landing.log`).
- Behaviour: the robot moves exactly as before. The brain now starts with a torn last log line (it dropped out
  before) and keeps its stall watch running whatever the tidy meets.
- Not done: the T1b variant above (a line with a bad byte inside a text whose JSON parses) is not tested. The
  heartbeat helper's link drop, open since fix round 1, was not seen in this round's runs and its cause is still
  not found.

## CHECK-MIND round 4, closing stage 2 (2026-12-17): `brain.diff` re-made

The re-check of round 3 (`apply/CHECK-MIND.md`, "Re-check, round 3") found M301 (minor) and M302 to M304 (nits), and
two questions stayed open from earlier rounds: T1b and the heartbeat helper's unexplained link drop. All are closed
here. Brain SPEC_ISSUES RC-14 (new). Progress: `design/rev-c/PROGRESS-close-mind.md`. Nothing changes a limit, a
speed, a time budget or the way the robot moves.

**For the founder.** If the power goes while the robot writes a note or a message, the last line can be left half
written. Before this round such a line made the brain fail on every sentence like "I'm Ana" or "it's cold in here"
(no answer, no message given) and made "forget me" fail. Now a half-written line is skipped and everything else
still works; a new note written after it is kept. The same kind of fault was looked for in every file the robot
writes while it runs (table below): three more were closed. The link drop seen twice in tests had a real cause,
found and fixed: the brain's "I'm alive" time could be read half-written, as zero, by the helper that sends the
heartbeat. Cost USD 0; no paid model call; nothing run on hardware.

| Finding | Cause and fix | File | Test (fails without it; bundle mutation) |
|---|---|---|---|
| M301 (minor): a torn last letter in `people.md`, a journal day or a message day made `recall`, `forget`, `forget_me`, the prompt excerpt and `take_messages` raise; through `deliver_messages_on_name` (it caught only `OSError`) every heard "I'm ...", "it's ...", "this is ..." sentence raised out of `hear` | at the cause: every `MemoryBook` read path uses `policy.read_lines` (bytes, split at line ends, each line decoded alone; a line that does not decode is dropped); `deliver_messages_on_name` catches `(OSError, ValueError)` | `risha_brain/policy.py`, `app/memory.py`, `app/session.py` | `test_m301_every_memory_read_drops_a_torn_line_and_keeps_the_rest` (M70, M73), `test_m301_the_app_answers_and_gives_the_message_with_a_torn_message_file` (full app stack: both sentences answered, Ana's message given; M72), `test_m301_a_message_delivery_error_never_takes_the_answer_away` (M75), `test_m301_with_torn_notes_the_app_recalls_and_a_guest_is_forgotten` (full app stack: recall works, `forget_me` removes Zoë's notes from `people.md` and the journal day, the owner gets the notice; M71, M74) |
| M301, a line written after a torn tail | chosen: an append first ends a torn last line (`policy.open_append`: when the file does not end in a line end, one is written first), so the torn line stays a line of its own and is dropped, the new line is whole. Used by the memory book, the audit log and the owner notices. (The other choice, joining, would lose the new line with the torn one.) | `policy.py`, `app/memory.py`, `app/session.py` | `test_m301_a_note_written_after_a_torn_line_is_not_lost_with_it` (a note, a message, an audit record and an owner notice after a torn tail each survive; M76) |
| M301, a rewrite cut by a power cut | `forget` and `take_messages` wrote the file in place (emptied first); now each writes a new file and renames it over the old one (`_atomic_write`) | `app/memory.py` | `test_m301_a_rewrite_cut_by_a_power_cut_leaves_the_old_notes` (M77, M78) |
| M301, the checker's question: when the delivery raises, is the speech hold that `hear` set released? | answered by a test: `hear` raises the hold count by one before the delivery; if the delivery raised (now only an error that is neither `OSError` nor `ValueError` can), `hear` ends with that error, no turn runs and the count stays one higher. Nothing stays held: the count is raised again by each new utterance and the next words' turn moves the body (the look is not dropped); nothing moved in between | none (behaviour pinned) | `test_m301_when_the_delivery_raises_the_speech_hold_does_not_stay_on` |
| T1b (rule) | a line with a byte that is not UTF-8 inside its text is **dropped**, never kept with a replacement character, even when its JSON would still parse; the brain writes only whole UTF-8, so such a line is damaged and is not what was recorded. Same rule in the audit log and the memory book (`read_lines`) | `policy.py` (comment in `AuditLog.tidy`, `read_lines`) | `test_t1b_a_bad_byte_inside_a_line_drops_the_line_even_when_its_json_would_parse` (M69: `errors="replace"` fails it) |
| Same class: a torn `SKILL.md` (install_skill or owner mode writing it when the power went) raised `UnicodeDecodeError` in `find_skills`: the brain did not start | `find_skills` leaves that skill out (as an unapproved one); `read_skill` answers a plain error | `app/persona.py` | `test_round4_a_torn_skill_file_never_stops_the_brain` (M79, M80) |
| Same class: `install_skill` wrote `SKILL.md` and the clips in place | clips first, then `SKILL.md`, each written whole and renamed into place: a cut leaves no half skill (a folder without `SKILL.md` is no skill) | `app/skills.py` | `test_round4_install_skill_leaves_no_half_written_skill` (M83) |
| Same class (latent): the place markers file was written in place and read without a guard; no running build gives `Places` a file today | written whole and renamed; a file that does not read as a JSON object leaves no places, the body starts | `body/devices.py` | `test_round4_a_cut_places_file_never_stops_the_body` (M81, M82) |
| M302 (nit) | test added as recommended: right after a failed daily tidy, `retention_tidy_if_due()` returns False | `tests/test_revc_privacy.py` | `test_m201_a_tidy_error_never_stops_the_app_or_its_daily_tidy` (M84 = the checker's S07) |
| M303 (nit) | test added as recommended: the stdio server's tidies are counted over about 10 checks inside a day (0) and 10 after it (1) | `tests/test_app_mcp_stdio.py` | `test_stdio_server_tidies_its_audit_log_once_a_day_while_running` (M85 = S08) |
| M304 (nit), virtual side | the two-trip observer test (the firmware twin is `revc_edge_observer_after_a_second_trip`) | `tests/test_revc_motion.py` | `test_m304_the_edge_observer_after_a_second_trip` (M86 = S12; M87: the observer lost at the early return while held) |
| Heartbeat helper link drop ("the event loop had not checked in for N ms", N = the machine's uptime; seen twice, never explained) | **cause found**: `struct.pack_into` fills the 8 bytes with zeros before it writes the number, and the helper read the check-in time without the lock while the loop wrote it, so it could read 0.0 (a check-in time of 0 = an age equal to the uptime). Probe `hb_zero_probe.py` (5 s per mode): writer with `pack_into`, 8,014 reads of 0.0 in 20,662,366; writer with one 8-byte copy, 0 in 17,107,001. Fixed at the cause: the loop writes the time under the device lock (`Link._check_in`) and the helper reads it under the same lock, after any wait for it. The watch is not weakened: the same comparison, the same limit (`LOOP_STALL_LIMIT_S` 1.0 s), the age taken after the lock | `link/link.py`, `link/hb_helper.py` | `test_round4_the_loop_checks_in_under_the_device_lock` (M88), `test_round4_the_helper_never_stops_on_a_check_in_time_caught_mid_write` (the test holds the lock with 0.0 in place for 0.3 s: the helper waits and keeps sending; round 3 code: fails 3 of 3; M89), `test_round4_the_helper_still_stops_a_silent_loop_within_the_stated_bound` (new: the time was pinned by no test before: the heartbeat stops within 1.0 s + one 50 ms period of the last check-in, and the recorded silence is about 1 s, not the uptime) |

### Files the robot writes while running: what a power cut in the middle of a write does

| Path | How it is written | How it is read | A torn file (cut last line, empty file, half JSON) | Test |
|---|---|---|---|---|
| memory `people.md`, `places.md`, `preferences.md`, `journal/<day>.md` | append (`open_append`); `forget` and `forget_me` rewrite: new file, then rename | `read_lines` in recall, forget, forget_me, the prompt excerpt | before: recall, forget, forget_me and the prompt raised; now the torn line is dropped, the rest read, a later note kept | M301 tests above |
| memory `messages/<day>.md` | append; delivery rewrites: new file, then rename | `read_lines` in `take_messages`, on every heard "I'm/it's/this is" sentence | before: every such sentence raised out of `hear` for up to 7 days; now dropped line, answer and message given | M301 tests above |
| memory `.forgotten/<day>.md` (undo copies) | append (`open_append`) | not read by the brain (the owner restores by hand); the tidy goes by file name | none for the brain | none needed |
| memory `CLAUDE.md` (copy of the persona prompt for the model) | rewritten in place at every start | not read by the brain | a cut copy lasts until the next start, which writes it whole; reported, not changed (the copy is not the robot's rules; the brain sends the prompt itself) | none |
| state `audit.jsonl` (and `.1` to `.3`), owner mode `audit-owner.jsonl` | append (`open_append` since this round); the tidy rewrites: new file, then rename | `AuditLog.tidy`: bytes, line by line (round 3) | torn line dropped (round 3); now a record written after it is kept too | `test_m201_*` (round 3), `test_m301_a_note_written_after_a_torn_line_is_not_lost_with_it` |
| state `owner_notices.jsonl` | append (`open_append` since this round) | not read by the brain (for the local page) | a new notice after a torn one is kept whole | the same test |
| state `spend.json` | new file, fsync, rename (`_atomic_write`) | `json.loads` guarded | cannot be torn; if unreadable anyway: the month's cap counts as reached (no paid calls; the safe side) | `test_b04_unreadable_spend_file_counts_as_capped` |
| state `skills_approved.json` | new file, fsync, rename | guarded; unreadable = no approvals | cannot be torn; unreadable: unapproved skills are not listed (the safe side) | `test_b18_unapproved_or_changed_skills_are_not_listed_and_install_is_checked` |
| skills folder `<skill>/SKILL.md`, `moves/*.json` (install_skill) | since this round: each file new, then rename; clips first, `SKILL.md` last | `find_skills`, `read_skill`, the clip check | before: a torn `SKILL.md` stopped the brain's start; now that skill is left out, a torn clip is refused as "not valid JSON" | `test_round4_a_torn_skill_file_never_stops_the_brain`, `test_round4_install_skill_leaves_no_half_written_skill` |
| policy folder `connectors.json` (the owner table) | written by the set-up daemon, not by the brain | guarded (`OSError`, `ValueError`, ...) | refused, the defaults stay: guests get no house control (the safe side) | `test_q17_owner_table_writable_by_the_brain_is_refused` and the Q17 tests |
| place markers (`Places`) | since this round: new file, then rename (no running build gives it a file yet) | guarded | no places; the body starts | `test_round4_a_cut_places_file_never_stops_the_body` |
| heartbeat shared memory (not a file; the same kind of fault: a value read while another process writes it) | under the device lock since this round | under the same lock | a half-written check-in time can no longer be read | the three `test_round4_*` helper tests |
| retention marks (`_tidied_at`, `tidied_at`) | kept in memory only | — | after a restart the tidy runs at start | — |
| pairing | no pairing file in the brain (the phone side is not built) | — | — | — |

The persona harness and the integration tools run on the development computer, not on the robot, and read no file
the robot writes while running. The owner's API key file is written by the owner, not by the robot.

- Mutations: the bundle's `mutations.py` gained M69 to M89 (one per new rule; M89 needs two edits in one file, so
  the runner now takes an optional second edit). Run on all 89 entries in a copy of the private tree: **89 of 89 caught** (`logs/close4_bundle_mutations.log`); M69 to M89 each by the test named in the table above; M84, M85 and M86 are the check's S07, S08 and S12, which survived round 3. The copy's code equals the private copy afterwards (`diff -rq`). The probe for the check's S13 (the virtual observer recorded only after the early return for motors that are off) is not caught; see the firmware REPORT, round 4: no test input reaches that state, and the observer moves nothing.
- Tests before and after: 1,344 passed, then **1,359 passed** in 518 s on the private copy
  (`logs/close4_pytest_tail.log`; README and VERIFICATION written by `scripts/doc_counts.py`, `--check` exit 0).
  New: 15 (11 in `test_revc_privacy.py`, 3 in `test_fix_leftovers.py`, 1 in `test_revc_motion.py`); one line added
  to `test_m201_a_tidy_error_never_stops_the_app_or_its_daily_tidy` (M302) and a count to
  `test_stdio_server_tidies_its_audit_log_once_a_day_while_running` (M303). Test functions 498 (413 in revision B):
  351 unchanged, 53 rewritten against the base, 9 renamed, 94 new or renamed (`logs/close4_test_inventory.txt`).
  None removed, skipped or marked xfail; no limit or check loosened. On the round 3 code, 8 of the 9 first new
  privacy tests fail (the speech hold test passes either way, by design), and the helper mid-write test fails
  3 of 3 (`logs/close4_new_tests_on_round3_code.log`, `logs/close4_helper_tests_on_round3_code.log`). The probe of the
  check (`torn_memory.py`, re-run as `logs/close4_torn_memory_probe.log`): before, recall and forget raise on a torn
  `people.md` and journal day and `take_messages` on a torn message day, and a record written after a torn audit
  tail is lost with it; after, every call is ok and the record is kept. The heartbeat probe: `logs/hb_zero_probe.py`,
  `logs/close4_hb_zero_probe.log`.
- Files in the diff that changed: `risha_brain/policy.py`, `app/memory.py`, `app/session.py`, `app/persona.py` (new
  in the diff), `app/skills.py` (new in the diff), `body/devices.py`, `link/link.py`, `link/hb_helper.py` (new in the
  diff), `tests/test_revc_privacy.py`, `tests/test_fix_leftovers.py`, `tests/test_app_mcp_stdio.py`,
  `tests/test_revc_motion.py`, `README.md` and `VERIFICATION.md` (counts), `SPEC_ISSUES.md` (RC-14). Now **51 files**.
- New diff: `brain.diff` sha256 `a41d9cb8165e61b0ffea3c2514d95f8968914ae171c3bb97bafae4259c929bca`, 403552 bytes (previous `289c27ff...`). Applied to the base after APPLY step 8's two patches it gives the private
  tree byte for byte; applied on a fresh copy of the base by following `apply/LANDING-MIND.md`
  (`apply/integration/logs/close4_fresh_landing.log`).
- Behaviour: the robot moves exactly as before. The brain now answers, delivers and forgets with a torn memory or
  message file, starts with a torn skill file, and its heartbeat is no longer stopped by a half-read check-in time.

## CHECK-MIND round 4.1, closing stage 2 (2026-12-17): `brain.diff` re-made

The re-check of round 4 (`apply/CHECK-MIND.md`, "Re-check, round 4 (closing stage 2)") found M401 (minor, privacy)
and M402 to M406 (nits; M405 is the firmware's, M407 is a timing note). All brain items are closed here.
Progress: `design/rev-c/PROGRESS-close-fix-mind-1.md`. Nothing changes a limit, a speed, a time budget or the way the
robot moves; the brain-lost sit, the edge reflex, the emergency stop and round 4's stop design keep every test.

**For the founder.** After a power cut at the wrong moment, a guest's words could stay on the robot's storage
after she said "forget me", and an old message could stay past its 7 days: a half-written line nobody could
read, and the spare copy a rewrite leaves behind when the power goes before it is finished. The robot never said
them, but it kept them. Now the robot clears both every time it starts and once a day. Four test gaps the
checker found are closed with tests, and a skill whose install was cut by a power cut no longer blocks
installing it again. Cost USD 0; no paid model call; nothing run on hardware.

| Finding | Cause and fix | File | Test (fails without it; bundle mutation) |
|---|---|---|---|
| M401 (1): a guest's note torn while it was appended could not be read, so `forget_me` did not find it ("I have no notes about Zoë") and it stayed in `people.md` | the memory tidy (run at start and once a day) rewrites each file of the book that holds a line that does not decode without that line (`policy.scrub_unreadable_lines`, called by `MemoryBook.clean_power_cut_leftovers` from `tidy()`): `people.md`, `places.md`, `preferences.md`, each journal day, message day and undo copy. A file that decodes is not touched. (Chosen over letting `forget_me` match bytes: a torn line cannot be shown to the owner as an undo copy, and it is not a note the robot can say; it is damage) | `risha_brain/policy.py`, `app/memory.py` | `test_m401_a_guests_torn_note_is_gone_after_the_tidy_at_start` (M94 no clean-up in tidy, M96 the scrub, M100 the scrub only in the three main files), `test_m401_the_app_cleans_the_leftovers_when_it_starts` (through the app) |
| M401 (2), (3): a rewrite cut before its rename leaves `.<name>.tmp<pid>` (notes after a forget, messages after a delivery, the audit log after a tidy, `spend.json`); nothing read or deleted it | `policy.remove_leftover_temps(folder)` deletes those files; the memory tidy runs it on the memory, journal, message and undo folders, the audit tidy (at start and once a day, app and owner-mode server) on the state folder. A temp file is a leftover when its writer is gone, it was written before this computer started (`/proc/stat` btime: a power cut), or it is older than 60 s (a rewrite takes milliseconds). A fresh temp file of another live process (a rewrite under way, for example the owner-mode server's audit tidy in the same state folder) is left alone | `policy.py`, `app/memory.py` | `test_m401_temp_files_a_power_cut_left_are_deleted_by_the_tidy` (M94, M98 the live-process guard, M99 the 60 s rule, M101 every folder), `test_m401_a_temp_file_from_before_the_restart_goes_even_if_its_process_id_is_reused` (M104), `test_m401_the_audit_tidy_deletes_temp_files_left_in_the_state_folder` (M95, M97), `test_m401_the_app_cleans_the_leftovers_when_it_starts` |
| M402 (nit): M302 and M303 half tested | the two lines the check recommended: after the failing memory tidy, `retention_tidy_if_due()` again gives False; the stdio server's log clock two hours further gives no second tidy | `tests/test_revc_privacy.py`, `tests/test_app_mcp_stdio.py` | `test_m201_a_tidy_error_never_stops_the_app_or_its_daily_tidy` (M92 = the re-check's T01), `test_stdio_server_tidies_its_audit_log_once_a_day_while_running` (M93 = T03) |
| M403 (nit): the helper's age taken after its wait for the lock was untested | test as recommended: the loop checks in and holds the lock 1.2 s; the helper stops as soon as the lock is free, sends no heartbeat after it, and records an age over 1.0 s | `tests/test_fix_leftovers.py` | `test_m403_the_helper_measures_the_silence_after_its_wait_for_the_lock` (M91 = H04) |
| M404 (nit): the owner notice's `open_append` was tested only by calling `open_append` | test as recommended: a torn notice on disk, the app's own `_notice_file` writes one, the new line is whole and parses | `tests/test_revc_privacy.py` | `test_m404_the_apps_owner_notice_ends_a_torn_line_first` (M90 = A02) |
| M406 (nit): a power cut inside `install_skill` after its folder was made blocked that name ("already exists") although no skill was listed | a folder without `SKILL.md` is no skill, so its name is free: the cut install's clips and temp files are removed and the install goes on; a folder with `SKILL.md` is still refused | `app/skills.py` | `test_m406_a_skill_folder_a_power_cut_left_without_skill_md_does_not_block_the_name` (M102, M103) |

Probes (`logs/close41_forget_leftovers_after.log`): the re-check's three cases, each followed by what the robot
does next. (1) torn note, then the tidy at start: `people.md` no longer holds "12 Elm Street"; (2) a forget cut
before its rename, the leftover written before the restart and its process id alive again (pid 1): the tidy at
start deletes it, and after her "forget me" no file outside the undo copies holds her note; (3) a delivery cut,
the tidy 30 days later: `messages/` is empty. The re-check's own probe unchanged
(`logs/close41_forget_leftovers_recheck_probe.log`) still shows the leftovers, because it never runs the tidy at
start and its case 3 leftover belongs to the probe's own running process and is seconds old; a live, fresh temp file is
by design left alone (it could be a rewrite under way).

- Mutations: `mutations.py` gained M90 to M104 (15 entries, one per rule above). A first run of all entries in a
  copy of the private tree gave 101 of 104 (`logs/close41_bundle_mutations_first_run.log`): M71, M72 and M74 (round
  4's read rules of `forget`, `take_messages` and `forget`'s re-read) were no longer caught by the full-app tests they
  named, because the app's tidy at start now removes the torn lines before those reads run. The rules themselves
  still hold. M71 and M72 are caught by the unit test `test_m301_every_memory_read_drops_a_torn_line_and_keeps_the_rest`
  (`logs/close41_which_catch_m71_m72_m74.log`); M74 had no other test, so one was added,
  `test_m301_forget_rewrites_a_file_with_a_torn_line_without_a_tidy_first` (a book used before any tidy). The three
  entries now name those tests. Second run of all entries: **104 of 104 caught**
  (`logs/close41_bundle_mutations.log`). The fix round's own tool (`r41_mut.py`: the re-check's runner with its five
  surviving mutations and 11 removals of a part of this round's fix, 235 or 236 tests each): **18 of 18 caught**
  (`logs/close41_mutations.jsonl`). The copy's code equals the private copy afterwards (`diff -rq`).
- Tests before and after: 1,359 passed, then **1,368 passed** in 535 s on the private copy
  (`logs/close41_pytest_tail.log`; README and VERIFICATION written by `scripts/doc_counts.py`, `--check` exit 0).
  New: 9 test functions (8 in `test_revc_privacy.py`, 1 in `test_fix_leftovers.py`); one assertion added to
  `test_m201_a_tidy_error_never_stops_the_app_or_its_daily_tidy` and one step and assertion to
  `test_stdio_server_tidies_its_audit_log_once_a_day_while_running`. None removed, skipped or marked xfail; no limit
  or check loosened. On the round 4 code (`r41_mut.py` N01 to N10 remove each part of the fix): every new test fails
  where its part is missing.
- Files in the diff that changed: `risha_brain/policy.py`, `app/memory.py`, `app/skills.py`,
  `tests/test_revc_privacy.py`, `tests/test_fix_leftovers.py`, `tests/test_app_mcp_stdio.py`, `README.md` and
  `VERIFICATION.md` (counts). Still **51 files**.
- New diff: `brain.diff` sha256 `03c9fa3a05706581ed284aeddc673e6f407f5c9c1a7af5a90d9be2d1d38d9d7c`, 423,780 bytes (previous `a41d9cb8...`). Applied to the base after APPLY
  step 8's two patches it gives the private tree byte for byte (`logs/close41_brain_diff_check.log`); applied on a
  fresh copy of the base by following `apply/LANDING-MIND.md` (`apply/integration/logs/close41_fresh_landing.log`).
- The persona's r7b measurement record lists `app/memory.py`: its line follows the file again (persona REPORT,
  "Closing stage 2, round 4.1").
- Behaviour: the robot moves exactly as before. At start and once a day it now also deletes what a power cut left
  half done in its memory and state folders.

## CHECK-MIND round 5, closing stage 2 (2026-12-17): `brain.diff` re-made

The re-check of the closing fixes (`apply/CHECK-MIND.md`, "Re-check of the closing fixes, round 1") found M501 (privacy,
same family as M401) and M502 (two parts of round 4.1's fix without a test that fails without them); M503 is the guide's
text (`LANDING-MIND.md`), M504 the lead's. Progress: `design/rev-c/PROGRESS-close5-mind.md`. Nothing changes a limit, a
speed, a time budget or the way the robot moves; the brain-lost sit, the edge reflex, the emergency stop and round 4's
stop design keep every test.

**For the founder.** If the power went off at the exact moment the robot was writing down a note about a guest, the
half-written piece could stay on its storage. If the cut came before her name, the piece held her address but not her
name, so her "forget me" could not find it and the robot could still read it out. Now each note, message and undo copy
is written to a spare file first and swapped in only when complete, so a power cut leaves the old file or the new one,
never a piece; the spare file is deleted when the robot starts again. Two tests the checker asked for were added. Cost
USD 0; no paid model call; nothing run on hardware.

| Finding | Cause and fix | File | Test (fails without it; bundle mutation) |
|---|---|---|---|
| M501: a note cut by a power cut between two plain letters can be read, so the tidy keeps it; cut before the guest's name, her `forget_me` cannot find it and `recall` says it | **The cause is the writer**: the book appended in place, so a cut could leave a piece of a note. Now a note (`remember`: people, places, preferences, journal), a message (`leave_message`) and an undo copy (`forget`) are written all or nothing: `policy.append_whole` writes the file's bytes and the new line to `.<name>.tmp<pid>`, syncs it and renames it over the file (`_atomic_write`, which now also takes bytes). A cut leaves the old file and a temp file, which the tidy at start already deletes (round 4.1). **The re-check's rule was checked first and not taken**: "a last line without a line end is always cut off, so delete it" is true of the brain's own writers (every one writes whole lines: the header at creation, each note, message and undo line, every rewrite), but the owner may edit these files by hand ("over SSH with any text editor", `persona/memory/README.md`; the local page is not built), and an editor can save the last line without a line end: that rule would delete a good note. So a last line without a line end is still ended and kept (as `open_append` did) | `risha_brain/policy.py`, `app/memory.py` | `test_m501_a_note_cut_before_the_guests_name_leaves_nothing_after_a_restart_and_her_forget_me` (the re-check's probe P2 on the full app stack: the app's `remember` cut just before "Zoë", then a restart and her "forget me": no file under the memory folder holds "Elm", `recall` finds nothing; M105), `test_m501_the_books_appends_are_all_or_nothing_and_keep_an_owners_line_without_a_line_end` (a cut note, journal note, message and undo copy each leave the file as it was; the owner's last line without a line end is kept, ended and found; M106 to M109) |
| M502 (a): the scrub's "keep the whole notes after a torn line" had no test (re-check Z07 survived) | test as recommended: in the M401 test a whole note follows the cut-off line and must stay | `tests/test_revc_privacy.py` | `test_m401_a_guests_torn_note_is_gone_after_the_tidy_at_start` (M110 = Z07) |
| M502 (b): removing a cut install's `.SKILL.md.tmp` had no test (Z09 survived: the new install's own temp file has the same process id and is renamed over it) | test as recommended: a `.SKILL.md.tmp<id of an ended process>` is planted after the cut and must be gone after the next install | `tests/test_revc_privacy.py` | `test_m406_a_skill_folder_a_power_cut_left_without_skill_md_does_not_block_the_name` (M111 = Z09) |
| owner notices (the fixer's own open note) | **Left as it is, on purpose.** `owner_notices.jsonl` is never read by the brain; its three kinds (spend warning, spend cap, a guest's "forget me" with her name and a count) never hold a note's words, so a torn notice holds at most the start of a notice the owner keeps whole anyway; the next notice is whole (M404). Deleting a torn notice could delete the only record the owner gets that a guest asked to be forgotten. Keeping it is the safe side | none changed | `test_m404_the_apps_owner_notice_ends_a_torn_line_first` (unchanged) |

Also changed: `test_m301_a_rewrite_cut_by_a_power_cut_leaves_the_old_notes` cut every rename; since `forget` now writes
the undo copy whole first, that cut stopped `forget` before the rewrite it is there to test, and bundle mutation M77 (the
rewrite in place) was no longer caught (first full run, 110 of 111, `logs/close5_bundle_mutations_first_run.log`). The
test now cuts only the rename of the notes; M77 is caught again.

Probe (`logs/close5_rc1_probe_on_round5.log`): the re-check's `rc1_probe.py`, unchanged, on the round 5 brain. P1, P3
and P4 as before (P1: her "forget me" removes the cut note that holds her name). P2 still shows "- 12 Elm Street is
where " in `people.md`: the probe writes that piece into the file directly. The round 5 brain can no longer leave such
a piece (the new P2 test cuts the brain's own write), but a piece left by an earlier brain version, or a line the owner
typed, looks the same and is kept: see "Not closed" below.

- Mutations: `mutations.py` gained M105 to M111 (one per rule above). All entries in a copy of the private tree:
  **111 of 111 caught** (`logs/close5_bundle_mutations.log`). This round's own tool (`close5_r5_mut.py`, the re-check's runner, 239
  tests each): Z07, Z09 and R01 to R05 (each part of the M501 fix removed once): **7 of 7 caught**
  (`logs/close5_r5_mutations.log`).
- Tests before and after: 1,368 passed, then **1,370 passed** in 559 s on the private copy
  (`logs/close5_pytest_tail.log`; README and VERIFICATION written by `scripts/doc_counts.py`, `--check` exit 0). New: 2
  test functions; two lines of the M401 test and the cut of the M301 rewrite test made stronger (`logs/close5_test_hygiene.log`).
  None removed, skipped or marked xfail; no limit or check loosened.
- Files in the diff that changed: `risha_brain/policy.py`, `app/memory.py`, `tests/test_revc_privacy.py`, `README.md` and
  `VERIFICATION.md` (counts). Still **51 files**.
- New diff: `brain.diff` sha256 `649aa1994f47250b92e574c2d05bf2197eade4857f07a2aa4672f39f70491e1b`, 434,247 bytes (previous `03c9fa3a...`, 423,780). Applied to the base after
  APPLY step 8's two patches it gives the private tree byte for byte (`logs/close5_brain_diff_check.log`); applied on a
  fresh copy of the base by following `apply/LANDING-MIND.md` (`apply/integration/logs/close5_fresh_landing.log`).
- The persona's r7b measurement record lists `app/memory.py`: its line follows the file again (persona REPORT,
  "Closing stage 2, round 5"; `ead606af...` -> `b4ba14b2...`).
- Not closed: a cut-off piece already on the storage from before this version (a revision B brain, or a revision C
  brain of round 4.1, cut by a power cut while appending) looks exactly like an owner's own line without a line end, so
  it is kept. It needs a power cut inside one short write before this version is installed. Stated, not changed.
- Behaviour: the robot moves exactly as before. A note now costs one small file rewrite instead of an append
  (the book's files are a few kilobytes).

## Closing stage 2, last round (2026-12-17, CHECK-MIND "Re-check, last round"): `brain.diff` re-made

The last re-check (`apply/CHECK-MIND.md`, "Re-check, last round") found M602 (minor, older than round 5: rule T1b of
rounds 4 and 4.1), M601 and M603 (nits). Progress: `design/rev-c/PROGRESS-close5-fix-mind.md`. Nothing changes a limit,
a speed, a time budget or the way the robot moves; the brain-lost sit, the edge reflex, the emergency stop and round 4's
stop design keep every test.

**For the founder.** The owner may edit the robot's notes with any text editor. If that editor saved a note in an old
Western text format (so "café" keeps its accent as one byte), the robot could not read the line and deleted it for good
when it started. Now such a line is moved to the undo copy of the day, where the owner can still read it for at least
7 days, and the owner gets a notice naming the file (never the note's words). A piece of a note cut off by a power cut
is still deleted, as before, so a guest's "forget me" still leaves nothing behind. Cost USD 0; no paid model call;
nothing run on hardware.

| Finding | Cause and fix | File | Test (fails without it; bundle mutation) |
|---|---|---|---|
| M602: a line in another text format (Latin-1, cp1252, UTF-16's first line) does not decode, so the tidy at start (and `forget`, a message delivery) deleted it for good | **The cause**: rule T1b treated every line that does not decode as power-cut debris. A power cut only shortens whole UTF-8, so a tear ends inside its last letter (the strict decoder's "unexpected end of data"). Now `policy.foreign_lines` tells the two apart: a line that ends inside a letter is a tear when a UTF-8 letter comes before the cut (a Latin-1 line never holds one) or when it is the file's last line without a line end (where a cut stops an append; it counts as foreign when the file holds another foreign line, a file being saved in one format); every other line that does not decode is foreign. `scrub_unreadable_lines(path, set_aside=...)` hands the foreign lines over before the rewrite; the memory book (`_scrub` for the tidy, `_set_aside` before `forget`'s and a delivery's own rewrite) appends them to today's undo copy, escaped (`caf\xe9`, so the copy decodes and the bytes can be read back), and calls `notify` (the app sets it to its owner notice, kind `memory_not_utf8`: file and count, never the words). In the undo copies a bad line is only removed, as before. Torn lines still simply go (M401). The persona memory README now says "Save them as UTF-8" (persona bundle) | `risha_brain/policy.py`, `app/memory.py`, `app/session.py` | `test_m602_a_note_saved_in_another_text_format_is_kept_in_the_undo_copy_and_the_owner_is_told` (the re-check's Latin-1 lines, a Latin-1 line ending on its accent, UTF-16; M112, M113, M119, M122, M123), `test_m602_an_owners_last_line_without_a_line_end_with_an_accent_inside_is_kept` (M114), `test_m602_forget_and_a_delivery_keep_a_line_in_another_text_format_too` (M116, M117), `test_m602_a_line_is_never_lost_when_its_undo_copy_cannot_be_written` (M121), `test_m602_a_bad_line_in_an_undo_copy_goes_without_a_notice` (M120), `test_m602_the_app_tells_the_owner_when_it_keeps_a_line_in_another_text_format` (M118), `test_m602_a_guests_note_torn_by_a_power_cut_is_not_kept_in_the_undo_copy` (both kinds of tear; M115, M124, M125) |
| M601 (nit): a write error without a restart (a full disk) leaves `.people.md.tmp<pid>` with the start of a guest's note until the next write, a daily tidy after 60 s or the next start | **Not changed in this round**: the round's rule fixes a nit only when it is a text or a missing test; this one needs a code change. The re-check's recommended fix stands for the next round: `policy._atomic_write` deletes its temp file when the write fails (try, unlink, raise), with a test that an `OSError` in the temp write leaves no temp file. It would re-make `brain.diff` (`policy.py`, `tests/test_revc_privacy.py`, README and VERIFICATION counts), `mutations.py`, this REGENERATE's figures and the guide's brain count; `policy.py` is not in the persona's r7b record | none | none |

Found in this round's own work: the first run of every bundle mutation gave 122 of 125. M74, M77 and M78 (round 4's
`forget` and delivery rewrites) were no longer caught, because `forget` and `take_messages` first rewrote the file
through the scrub, so the round 4 tests met the scrub's rename and read a clean file. Fixed at the cause: before their
own rewrite they now only copy the foreign lines aside (`_set_aside`, no second rewrite); the tidy keeps the scrub. Then
M74, M77, M78 and M112 to M125: 17 of 17 caught, and every entry once more: **125 of 125 caught** (`logs/closelast_bundle_mutations.log`).

- Probes (`logs/closelast_kept_probe.log`, this round's `closelast_kept_probe.py`): every owner case keeps its words (Latin-1 with
  the accent inside or at the end of a line, two Latin-1 lines, cp1252 quotes, UTF-16), every tear leaves nothing (a
  revision B cut at the end of the file, a round 4.1 cut with a UTF-8 letter, then ended). The re-check's
  `latin1_probe.py`: "'Sam' anywhere under the memory folder: ['.forgotten/2026-12-17.md']" (before: none;
  `logs/closelast_latin1_probe.log`). The re-check's `cut_probe.py` (a power cut at every byte of every write of a
  guest's note, then a restart, her "forget me" and a recall): "cases 1412, cut 1412, failed 0", as on round 5
  (`logs/closelast_cut_probe.log`).
- Not closed (stated): (1) an owner's Latin-1 file whose only non-UTF-8 letter is the very last letter of its last line,
  saved without a line end, looks exactly like a revision B power-cut tear and is deleted as before; (2) a revision B
  tear glued to the next note (revision B appended without ending the torn line) is now kept in the undo copy with that
  next note (before: both deleted); its readable part stays there for the undo days. The round 5 and later brains
  cannot tear a line.
- Mutations: `mutations.py` gained M112 to M125 (one per part of the fix). This round's own tool (`closelast_r6fix_mut.py`,
  the privacy file, 55 tests each): 14 of 14 caught (`logs/closelast_r6fix_mutations.log`).
- Tests: 1,370 passed before; now **1,377 passed** in 528 s on the final code (run 6; exit 0) (`logs/closelast_pytest_tail.log`; README and VERIFICATION written by
  `scripts/doc_counts.py`, `--check` exit 0). New: 7 test functions, all in `tests/test_revc_privacy.py`; none
  rewritten, removed, skipped or marked xfail (`logs/closelast_test_hygiene.log`). Of the five earlier full runs (the fix
  before the `_set_aside` change; the timed code is not touched by this round), four failed only at one or two of the
  three named 5 ms speed tests (r1_r2 7.90 ms; w3 6.00 and r1_r2 5.44 ms; w3 5.92 ms; n1 5.31 and w3 5.0005 ms) and one
  passed whole (`logs/closelast_pytest_tail.log`; that run's own log was overwritten, its line is in the progress
  file); each failed one alone 5 times: r1_r2 5 of 5 and 4 of 5, w3 5 of 5, 2 of 5 and 4 of 5, n1 4 of 5
  (`logs/closelast_timing_alone.log`). No limit or check loosened.
- Files in the diff that changed: `risha_brain/policy.py`, `app/memory.py`, `app/session.py`,
  `tests/test_revc_privacy.py`, `README.md` and `VERIFICATION.md` (counts). Still **51 files**.
- New diff: `brain.diff` sha256 `3b852c28249eaaa3d7d1e9caa13279a00c7f1e26a330c111f9154ec097892361`, 450,043 bytes (previous `649aa199...`, 434,247). Applied to the base after
  APPLY step 8's two patches it gives the private tree byte for byte (`logs/closelast_brain_diff_check.log`); applied on
  a fresh copy of the base by following `apply/LANDING-MIND.md` (`apply/integration/logs/closelast_fresh_landing.log`).
- The persona's r7b record lists `app/memory.py`: its line follows the file again (persona REPORT, "Closing stage 2,
  last round"; `b4ba14b2...` -> `9feb22fd690b1c089af9d4fdbadf395565f8cc1b8773cca34c221c55b31d8137`).
- Behaviour: the robot moves exactly as before.
