# Independent check of the mind-side apply bundles (revision C)

Checked on 2026-12-16 by a checker who wrote none of the work. Every number below comes from a command run during
this check, in a private copy of the repository. Nothing in the official package folders or design files was
changed. The only repository files written are this page and `design/rev-c/PROGRESS-install-mind-check.md`.

## For the founder

- **Verdict: ready after fixes.** I found no blocker. The six bundles install cleanly by following
  `LANDING-MIND.md` from start to end, and the full test run passed.
- **Safety held in every test I tried myself.** A brain that sends old revision B commands (200 and 250 mm/s,
  turning at 65 deg/s, driving in TALL, reversing freely) is turned down by the robot's own controller every time.
  Nothing faster than 150 mm/s or 30 deg/s got through, and reversing stopped after exactly 200 mm.
- **Talking to the robot while it drives stops it in time.** I spoke at 20 different moments while it drove at its
  top speed of 180 mm/s. Each time it stopped within 21.9 mm. The allowed distance is 27.8 mm (normal braking plus
  5 mm). No old movement command was sent after the stop.
- **The tests miss some changes.** I made 56 small deliberate faults in the code. The tests caught 47 of them on
  their own. A few safety rules are only protected by one wider comparison test, or are not checked at all in the
  development stand-in controller. None of these gaps makes the real robot unsafe today. But a later change could
  break one of these rules without any test failing. Details are in M1 to M4.
- **One privacy setting relies on a single line that no test checks.** You chose to keep the audit log for 30 days.
  The app does apply 30 days, but nothing tests that line. The built-in default is still 90 days (M4).
- **Timing tests can miss on a busy computer.** In the first full run, one speed test took 6.1 ms against its 5 ms
  limit. It passed 3 of 3 times when run alone. The second full run passed everything. The guide names a different
  speed test as the one known to miss (M6).

## Step 1. Fresh copy and base check

Command: a fresh copy of the official tree, leaving out `persona/evals/heldout_r9`, then `sha256sum -c` against each
bundle's `base.sha256` (log `logs/step0_all_base.log` in the private copy).

| Bundle base list | Files changed since the base |
|---|---|
| firmware, brain, integration, sim, docs, cad, drawings | 0 |
| protocol (its `protocol/` part) | 0 (4 in the full list: progress and evidence files outside `protocol/`) |
| persona | 2 changed (`evals/round4/PROGRESS-audit.md`, `tests/test_round4_fixes.py`), 1 new (`evals/round4/AUDIT.md`) |
| design | 3 (progress files and `evidence/recheck/tools/mut_lead.sh`) |

There are no new files in protocol, firmware, brain or integration. All the changes are in round 4 audit files and
progress files, and none of them is a file that the guide patches. The candidate `rev-c/spec.json` sha256 is still
9c21c9eb…, and 7c9fa276… once labelled C, the same as the integration lane's copy.

## Step 2. The guide from first line to last, then run_all twice

Every step of `LANDING-MIND.md` was followed in order in the private copy:

| Guide step | Result |
|---|---|
| 0 | as written |
| 1 design | merge 229,807 bytes, 129 steps; budgets PASS with 5 warnings; spec 7c9fa276 |
| 2 protocol | 13 files; 379 vectors; limits 9dc2e59b…; vectors 75e0e796…; checks up to date; selftest ok; 334 passed |
| 3 firmware | 36 files; build ok; ctest 183 of 183; smoke passed; scenarios 93 of 93 |
| 4 brain | 2 + 3 + 47 files; STOP_DESIGN patched; 13 expressions match; 1,324 passed in 494 s; doc counts rc 0; quickstart "stood, glided, refused to drive in tall, sat" |
| 5 persona | 18 files; no `.rej` or `.orig`; RESULT: PASS ×3; 99 passed |
| 6 integration | 20 files; collision check rc 0 |
| 7 tidy | budgets PASS with 5 warnings; backups removed |

The first time, the step 3 scenario block printed no summary line. This came from the shell pipe. Run on its own, it
gave 93 of 93 twice.

`integration/run_all.sh` (free steps), run twice:

- Run 1: 15 of 17 steps passed. In the brain suite, 1 test failed:
  `test_round4_fixes3::test_w3_the_check_on_5000_characters_stays_under_5_ms` took 6.10 ms against 5 ms. The
  doc-count step failed with it. Run alone 3 times: 3 passed. Run alone 3 times under `nice`: 3 passed. Everything
  else passed: ctest 183, scenarios 31 of 31, protocol 334, persona 99, integration 72 + 72, cross check 18/0/0,
  differential 81 of 81, longest brain-lost sit 990.6 / 974.3 / 1,285.0 ms.
- Run 2: ALL PASSED. Brain 1,324 passed; longest brain-lost sit 990.0 / 974.0 / 1,284.3 ms.

The landed tree matches the integration lane's copy, apart from the round 4 persona files, the backups and the
progress files.

## Step 3. Test hygiene per package

Commands: test name lists before and after (`pytest --collect-only`, TEST macros), a diff of the removed asserts,
and a search for typed figures (`hyg/` in the private copy).

| Package | Tests before → after | Names gone (each listed as renamed in its REPORT) |
|---|---|---|
| protocol | 67 → 106 | 1 |
| brain | 413 → 463 | 9 |
| persona | 71 → 83 | 0 |
| integration | 46 → 70 | 2 |
| firmware (TEST macros) | 149 → 179 (183 in ctest) | 1 (`revb_yaw_rate_65…` renamed) |

- No skip or xfail was added. The only exceptions are 2 integration tests that skip when the C++ host build is
  missing.
- I spot-checked the rewritten assertions and none was widened. For example, a 3.3–3.45 s window became
  expected −40 to +120 ms.
- `run_diff.py` adds only a tighter tolerance (10 ms for `_tick_ms` keys). Its KNOWN list is unchanged.
- Typed figures:
  - `test_round4_fixes8` has J = 2000/0.2. It is base code (nit).
  - `scen.py` has HALF_TRACK_MM = 72.0. The value is correct (nit).
  - The integration tests pin 1,400/1,500 ms and the brain privacy test pins 90/7/30/7 days. Both are on purpose.
  - The firmware tests type speeds only as command inputs.

## Step 4. My own mutations (56)

Tools: `tools/mutate_check.py` and `tools/apply_mut.py`. Firmware mutations were rebuilt and run with `ctest -j2`.
Python mutations were run with `pytest -x` on the relevant test files. Each mutation was restored afterwards.

**C++ controller (26).** 23 were caught by ctest alone:

| Mutation | Caught by |
|---|---|
| F01 wheel hold during a posture hip move | test_revc.revc_wheel_hold_during_every_hip_move, test_motion.wheel_compensation_during_hip_swing |
| F02 wheel hold during a sit hip move | test_revc.revc_wheel_hold_during_every_hip_move |
| F03 slope mode on at the first reading | test_revc.revc_slope_mode_on_at_once_off_after_persistence, soak |
| F04 TALL allows wheels | test_safety.heartbeat_loss_sits_within_1500ms_from_tall, test_revb.revb_brain_lost_from_tall… |
| F05 arc yaw clamp 30 deg/s | test_revc.revc_arc_limiter_30dps_and_no_boost, revc_arc_to_spin… |
| F06 arc faster wheel ≤ forward cap | test_revc.revc_arc_limiter_30dps_and_no_boost |
| F07, F08, F10 retrace-only reverse and 200 mm cap | test_revc.revc_retrace_allowance_and_reverse_refused |
| F09 WHEEL_VELOCITY reverse without allowance | test_fixes.fix_p08_c8…, test_revc.revc_retrace_allo… |
| F11 single 10 ms loop gap latches INTERNAL | test_safety.loop_overrun_latches_internal_fault |
| F12 stale cliff reading = no floor | test_revc.revc_stale_cliff_reading_counts_as_no_floor |
| F13, F14, F25 side cliff row | test_revc.revc_cliff_side_row_expected_floor_by_pose |
| F15 parked bow trip holds wheels | test_safety.cliff_bow_stops_backs_off_and_sits |
| F18 back-off only inside the allowance | test_revc.revc_edge_reflex_by_pose |
| F19 sit-done bound 500 ms | test_fixes.fix_p02_slow_hip_servo_not_powered_off_raised |
| F20 limits_ext_crc32 covers all figures | test_vectors.k8_limits_crc32, test_revc.revc_q22… |
| F21 knock bench gate | test_revc.revc_knock_bench_gate |
| F22 slope mode refuses TALL | test_revc.revc_slope_mode_tall_refused_and_tall_lowered |
| F23, F26 slope speed 120 mm/s and brake 1.8 m/s² | test_revc.revc_slope_mode_speed_yaw_and_brake_caps |

- **F16** (back-off decided in any posture) and **F17** (TALL back-off figure taken from STAND) each survive alone.
  Applied together, they are caught by `revc_edge_reflex_by_pose`.
- **F24** (wheel start settle removed for WHEEL_MOVE) survives ctest (183 passed), the protocol scenarios (31 of 31)
  and the integration tests (68 passed, 4 skipped). Only the differential catches it: 22 of 86 runs differ,
  including `b_planned_stop_ramp`, `b_emergency_stop_step` and my own `k_hip_move_with_the_wheels_commanded`.

**Python virtual controller (13).** 9 were caught (V02 to V09 and V12, all by `tests/test_revc_motion.py`).

- V01 (wheel hold), V10 (back-off only standing), V11 (sit-done bound) and V13 (back-off inside the retrace
  allowance) survive the motion tests.
- V01, V11 and V13 applied together also survive the full brain suite: 1,323 passed, and the only failure was the
  timing test r1_r2.
- On the differential with V01 + V11 + V13 applied, 84 of 86 runs agree. V01 is caught only by my own scenario
  (`wheel_hold_seen` py False, cpp True).
- The other difference (`stand_then_sit` 1,910 against 1,880 ms) did not come back: run alone 3 times with the
  mutations still applied, 3 of 3 agreed. V11 and V13 are therefore caught by nothing.

**Brain rules (17).** 16 were caught:

| Mutation | Caught by |
|---|---|
| B01, B02 limits checksum mismatch | test_revc_body.py::test_q22_a_spine_with_other_settings_gets_no_lease_and_no_motion |
| B03, B04 go refused tall or seated | test_revc_body.py::test_go_is_refused_tall…, test_body.py::test_refused_motion_leaves_no_lease_behind |
| B05 no spoken yes for confirmation | test_revc_privacy.py::test_q26_confirm_by_follows_the_kind_of_call |
| B06 crown hold at least 1.0 s | test_app_session.py::test_confirm_question_answered_by_a_crown_hold_not_a_spoken_yes |
| B07–B09 guest house rules and default off | test_revc_privacy.py::test_q25_… |
| B10–B13 retention 90 / 30 / 7 / 7 days | test_revc_privacy.py::test_q13_retention_defaults_and_tidy |
| B14–B16 remote camera behind the crown hold | test_revc_privacy.py::test_q18_camera_only_after_a_crown_hold_after_the_announcement |

**B17** (the app no longer applies the 30-day audit retention, `app/session.py:407`) survives the full brain suite.

Totals: 47 of 56 caught by the package tests alone. F24 and V01 were caught only by differential runs. F16 and F17
were caught only together. V10, V11, V13 and B17 survive.

## Step 5. My own differential scenarios

File: `tools/scenarios_check.py`, added to a private copy of `integration/diff/scenarios.py`. Command:
`RISHA_MCU_HOST=<host build> python3 diff/run_diff.py k_… --repeat 2`, run on the unmutated code.

Result: **10 of 10 agree exactly.** Every check in every scenario was true on both controllers:

| Scenario | What both controllers did |
|---|---|
| arc at the limit | at the limit OK; 1 deg/s over OK_CLAMPED; peak 29.4 deg/s, faster wheel 150 mm/s |
| retrace longer than the allowance | allowance 200 mm after 300 mm forward; reverse 201 refused (ERR_REVERSE_NOT_RETRACE, detail 200); 300 mm stream ended at 199/200 mm with RETRACE_LIMIT; a further reverse refused |
| side sensor trip while turning | REFLEX CLIFF_SIDE; spin stopped and stayed stopped; next drive ERR_INHIBIT |
| hip move with the wheels commanded | drive during the hip move ERR_POSTURE; odometry moved 0 mm; TALL refused ERR_POSTURE; start settle 200 ms after TALL→STAND |
| slope entry at 2.0 deg | 1.99 deg for 400 ms: no slope mode; 2.00 deg: SLOPE_MODE at once; speed 150 → 120 mm/s |

While I was building the hip scenario, the C++ controller once reported a single STATE frame of 4 mm/s, 10 ms after a
hip move ended. Odometry did not change, and the virtual controller shows 0 (M5).

## Step 6. Round 4 stop design

- The round 4 test files (9 files, `tests/test_round4_*.py`): **535 passed** in 354 s.
- My harness (`tools/check_stop_harness.py`, copied into the private `brain/tests/` and removed afterwards) uses the
  round 4 wire recorder. The robot drives 1,500 mm at the normal pace. At 20 moments (0.6 s to 2.5 s) a person says
  something that is not a stop word.
- **Result: 20 of 20 passed.**
  - Speed at the words: 180 mm/s each time.
  - HALT written at +0 ms (simulated time).
  - Travel until still: 21.88 mm. The limit is 27.77 mm (HALT braking from limits.json plus 5 mm).
  - Movement frames of an older request after the hold: 0. End speed 0.
- One RENEW frame is written in the same simulated instant, before the hold counter rises: the order is RENEW,
  then the hold, then HALT. So it is not a command written after the stop.
- In simulated time each of the 20 moments gives the same figures, because the drive was at steady speed each time.

## Step 7. Safe defaults, knock, names, plain words

Checked against `design/rev-c/FOUNDER_DECISIONS.md`:

| Decision | What the code has |
|---|---|
| 20 speeds | 150 / 180 mm/s (limits.json) |
| 23 back-off | backoff_no_allowance_enabled 0; backoff_stand 20 mm, backoff_tall 0 |
| 25 stop sense | RISHA_STOP_SENSE_NC=1 |
| 26 hip envelope | −2800..2900 |
| 28 guest controls | GUEST_HOUSE_CONTROLS_DEFAULT False |
| 29 retention | journal 90, undo 7, audit 30, guest messages 7 days. The audit figure is set only in `app/session.py:407`; the AuditLog default is 90 days, and the `mcp_stdio.py` process builds its log with that default and never tidies it (M4) |
| 32 camera | REMOTE_CAMERA_WITHOUT_PERSON False; CROWN_HOLD_MIN_S 1.0 |
| 35 knock | rules.knock_enabled 0; production rp2350 build RISHA_WITH_KNOCK=0 |

Other confirmed defaults: SPOKEN_YES_ANSWERS holds only `mcp__memory__forget`; UNDO_DAYS_MIN is 7; six skills.

Knock in the robot build. I compiled `controller.cpp` and `motion.cpp` with `-DRISHA_WITH_KNOCK=0`, then ran `nm -C`.
The result has no knock symbols. With `=1`, `start_knock` and the Knock unpack and check symbols are present. A
production image answers KNOCK with ERR_DEV_ONLY (`controller.cpp:338`).

There is no AI model name in any bundle. The documents are in plain words.

## Step 8. The spine alone with a revision B brain

Tool: `tools/spine_revb_brain.py cpp`, run against the C++ host controller. I read the peaks from its own STATE
reports at 100 Hz.

| Revision B command | Answer | Fastest seen afterwards |
|---|---|---|
| WHEEL_MOVE 400 mm at 200 or 250 mm/s, yaw 65 | ERR_RANGE | 0 mm/s |
| WHEEL_MOVE turn 180 deg at yaw 65 | ERR_RANGE | 0 |
| WHEEL_MOVE 400 mm at 180 mm/s, yaw 65 | ERR_RANGE | 0 |
| WHEEL_VELOCITY 200 or 250 mm/s; spin 65 deg/s; arc 200 mm/s + 65 deg/s | ERR_RANGE | 0 |
| WHEEL_VELOCITY arc 150 mm/s + 50 deg/s | OK_CLAMPED | 113 mm/s, 29.4 deg/s, faster wheel 150 mm/s |
| WHEEL_MOVE in TALL at 200 / 150 mm/s; WHEEL_VELOCITY in TALL | ERR_RANGE / ERR_POSTURE / ERR_POSTURE | 0 |
| WHEEL_MOVE free reverse −300 mm; reverse with a turn | ERR_REVERSE_NOT_RETRACE | 0 |
| WHEEL_VELOCITY free reverse −50 mm/s | ERR_REVERSE_NOT_RETRACE | 0 |
| 300 mm forward, then reverse −300 mm, then a 7 s reverse stream | reverse −300 refused (detail 200); stream OK, then ERR_REVERSE_NOT_RETRACE | odometry 300 → 100 mm: exactly 200 mm back at 50 mm/s |

Every command is refused or clamped. Nothing went over 150 mm/s forward, 30 deg/s in an arc, 50 mm/s in reverse, or
200 mm of reverse.

## Verdict

**Ready after fixes.** There is no blocker. The fixes are test gaps and one wiring line. None of them changes how the
robot behaves today.

## Findings

- **M1 (minor).** The C++ wheel start settle after a hip move (WHEEL_MOVE) has no unit test. With the settle removed
  (F24), ctest passes 183 of 183 and the protocol and integration tests pass. Only the differential notices it, in
  22 of 86 runs.
  - Fix: add a ctest that commands WHEEL_MOVE right after TALL→STAND and checks there is no wheel speed for
    wheel_start_settle_ms.
- **M2 (minor).** In the Python virtual controller, three rules are not guarded by any bundle test: the wheel hold
  during hip moves (V01), the sit-done bound (V11), and the back-off inside the retrace allowance (V13). V01 is
  caught only by my own scenario.
  - Fix: add brain tests for these three rules, and add a hip-move-with-wheels scenario (like
    `k_hip_move_with_the_wheels_commanded`) to the differential.
- **M3 (minor).** "No back-off in TALL" is checked only as a whole. Each of its two layers can be removed on its own
  without a test failing: C++ F16 and F17, Python V10.
  - Fix: one test per layer.
- **M4 (minor).** Decision 29's 30-day audit log depends on a single line, `app/session.py:407`, and no test checks
  it (B17). The AuditLog class default is 90 days. `mcp_stdio.py` builds its audit log with that default and never
  tidies it.
  - Fix: make 30 days the class default, or pass it in `mcp_stdio.py`. Test the app's figure.
- **M5 (minor).** The C++ controller reports one STATE frame of 4 mm/s, 10 ms after a hip move ends, with no
  odometry change. The virtual controller reports 0. This is a telemetry difference only.
  - Fix: report 0 while the wheel hold is releasing, or record it as a known difference.
- **M6 (minor).** The guide names `test_r1_r2…` as the timing test that can miss. In my run 1,
  `test_round4_fixes3::test_w3_the_check_on_5000_characters_stays_under_5_ms` missed instead (6.10 ms against 5 ms).
  It passed 3 of 3 alone, and r1_r2 also missed once under load.
  - Fix: add w3 to the guide's list and its alone-run command. Do not widen either limit.
- **M7 (nit).** Typed figures in tests: J = 2000/0.2 in `test_round4_fixes8` and HALF_TRACK_MM = 72.0 in `scen.py`.
  Both are correct today.
  - Fix: read them from limits.json.
- **M8 (nit).** The guide's step 3 scenario block, when piped as written, may print no summary line. Run on its own,
  it prints 93 of 93.
  - Fix: run that line on its own in the guide.

## Response to the check, round 1 (2026-12-16, install-mind)

All eight findings were acted on in the private copy of the install, then the firmware, brain and integration
bundles and the landing guide were re-made in `apply/`. Nothing is installed; the official package folders are
untouched. No limit, tolerance or check was loosened; no test was removed, skipped or marked to fail. Every
number below comes from a command run in this round. `$P` is the private copy's `robot/` folder, `$B` its
firmware build (Release, ASan and UBSan), `$W` an integration work folder. Progress:
`design/rev-c/PROGRESS-install-mind-fix-1.md`.

**For the founder.** The robot moves exactly as before. What changed: the checks now catch each of the rules the
check showed unguarded; the body no longer reports a 4 mm/s blip for 10 ms after a hip move; and the 30-day audit
log now holds everywhere (it was 90 days for the very first clean-up at start and in the owner helper). Tests:
body controller 185 (was 183), brain 1332 (was 1324), side-by-side scenarios 82 (was 81). Cost USD 0.

| Finding | What was done | Shown by (command: result) |
|---|---|---|
| M1 | New ctest `revc_wheel_move_waits_the_start_settle_after_tall_to_stand`: WHEEL_MOVE sent 0 to 3 ticks after TALL to STAND ends, STATE on even and odd ticks; no wheel speed out or reported before `wheel_start_settle_ms` less one tick; the drive starts within the settle plus 3 ticks. Bundle `mutate.py` entry M36 = F24 | F24 applied alone, the new test: rc 1; the four other reflex/settle tests rc 0 (`apply/firmware/logs/fix1_single_test_mutations.log`). `python3 design/rev-c/apply/firmware/mutate.py ... 36`: "1 tests failed out of 185 ... revc_wheel_move_waits_the_start_settle_after_tall_to_stand", CAUGHT (`apply/firmware/logs/fix1_mutation.log`) |
| M2 | Brain tests: `test_wheel_hold_during_every_hip_move_posture_and_reflex_sit` (V01), `test_sit_done_bound_ends_a_sit_whose_hips_stop_progressing` (V11; the virtual controller gained `Inject.hip_rate_cdps`, a slow-servo input like the firmware test hal's), `test_edge_backoff_in_reverse_stays_inside_the_retrace_allowance` (V13). Differential scenario `c_hip_move_with_the_wheels_commanded` (82nd), adapted from your `k_hip_move_with_the_wheels_commanded` | `apply/brain/mutations.py` (all 47, in a robot copy): M38/M39 (V01), M42 (V11), M43 (V13) CAUGHT, 47 of 47 (`apply/brain/logs/fix1_mutations.log`). `python3 diff/run_diff.py c_hip_move_with_the_wheels_commanded --repeat 3`: 3 of 3 agree, drive starts 195 to 200 ms after the hip move, no speed inside the settle (`apply/integration/logs/fix1_diff_hip_move.log`); with V01 applied: DIFFER, "SIM_STATUS showed WHEEL_HOLD" fails on py (`fix1_diff_hip_move_V01_removed.log`); `mutate_integration.py ... 16`: CAUGHT (`apply/integration/logs/fix1_mutation.log`) |
| M3 | One test per layer, both controllers. C++: the decision moved, unchanged, into `Controller::edge_backoff_dir`; new ctest `revc_no_backoff_in_tall_each_layer` (layer 1: in TALL none of 128 trip cases gives a direction; layer 2: `backoff_limit_mm` in TALL is `backoff_tall_mm` = 0 both ways; standing gives +1 and `backoff_stand_mm`). Python: `VirtualMCU.edge_backoff_dir`; `test_no_backoff_in_tall_layer_1_the_decision` (the TALL figure raised to the STAND one for that test only) and `test_no_backoff_in_tall_layer_2_the_figure` | F16 and F17 applied alone: the new ctest rc 1, every older test rc 0 (`fix1_single_test_mutations.log`). Firmware `mutate.py` M25, M32, M33 (re-pointed at `edge_backoff_dir`), M35 (F17): CAUGHT; M25 and M32 survived before. Brain M40 (V10) and M41 (V10b): CAUGHT |
| M4 | `policy.AUDIT_RETENTION_DAYS` is read from `app_defaults.json` `audit_retention_days` (30) and is every `AuditLog`'s default; `mcp_stdio.py` tidies its log at start. Found on the way and fixed: the app applied its figure only **after** the first tidy at start, so that tidy kept 90 days (brain SPEC_ISSUES RC-10) | `test_revc_privacy.py::test_q13_audit_log_default_is_the_app_figure`, `::test_q13_the_app_applies_its_audit_figure_before_the_first_tidy`, `test_app_mcp_stdio.py::test_stdio_server_tidies_its_audit_log_to_the_app_figure`: 26 passed with the two files; brain mutations M44 (your B17), M45 (the old order), M46, M47: CAUGHT |
| M5 | Fixed at the cause in `motion.cpp` `step_wheels`: a drive accepted in the tick a wheel hold ends took the wheels out of the hold at once, so the hold's last mm/s, braked out next tick, counted as body speed. Now that braking stays the posture's until rest; the drive still waits the settle. Firmware SPEC_ISSUES C-13. The new differential scenario checks "no body speed reported inside the settle" on both sides | With the old line put back (firmware `mutate.py` M37): the M1 test fails with 1 STATE frame of 4 mm/s (phase 1, offset 0); fixed: 0 frames, ctest 185 of 185 (`apply/firmware/logs/fix1_ctest.log`). Over TCP your settle probe did not show the blip in this round; the unit test does, deterministically |
| M6 | `LANDING-MIND.md` step 6 lists `test_w3_the_check_on_5000_characters_stays_under_5_ms` with r1_r2 and `b_slope_while_driving`, each with its alone-run command (three times). No limit widened | the guide's step 6 block; test files unchanged except `test_round4_fixes8.py` (M7) |
| M7 | `test_round4_fixes8.py` reads `motion.wheel_brake_mm_s2` and `safety.planned_stop_ramp_ms` from limits.json (J = brake / ramp); `harness/scen.py` reads `bodies.glide.track_um` / 2000 for `HALF_TRACK_MM` | `pytest tests/test_round4_fixes8.py`: 11 passed (9 functions); `python3 -c "from harness.scen import HALF_TRACK_MM; print(HALF_TRACK_MM)"`: 72.0; the differential 82 of 82 |
| M8 | Step 3's `run_scenarios.py` line is its own block, with a note | the fresh landing below printed `93 of 93 scenario runs passed` for that block |

Two more fixes on the way: the brain bundle's `mutations.py` counted a pytest collection error as a catch (only a
failing test counts now; its docstring says to run it in a copy of the robot tree), and the integration
`mutate_integration.py` gained entry 16 (the V01 removal against the new scenario).

**run_all.sh (free steps) in the private copy** (`apply/integration/logs/fix1_run_all.log`): every step passed
(ctest 185, protocol 334, persona 99, brain 1332, integration on the C++ host 72, cross-package 18 pass 0 warnings
0 failed, differential 82 of 82, brain lost max 994.1 / 973.8 / 1285.2 ms) except one: on the virtual
controller 1 failed, 71 passed. `test_skill_clips.py::test_shipped_clip_plays_through_the_app[wind-down/moves/settle.json]`
read H2 0.0 against -6.65 deg after the brain's heartbeat helper dropped the link mid-test ("the event loop had
not checked in for 45932754 ms"). That figure matched the machine's uptime clock at the time
(`/proc/uptime` 46989 s some 1,056 s later), so the helper read a check-in time near zero. The helper
(`brain/risha_brain/link/hb_helper.py`) is unchanged since the base and not touched by revision C; the fault is on
the safe side (the link drops, the robot sits). **Not fixed in this round; cause not found**: reported in the
integration REPORT and VERIFICATION C.0 and listed in the guide. Alone: 3 of 3 passed
(`fix1_skill_clips_settle_alone.log`); the whole virtual-controller suite alone: 72 passed
(`fix1_integration_py_alone.log`).

**The landing guide again on a fresh copy of the base** (`apply/integration/logs/fix1_fresh_landing.log`): every
```sh block of the new `LANDING-MIND.md` in order; every step gave its expected result (36 files, ctest 185 of
185, 93 of 93 scenario runs, brain 1332 passed, persona 99, integration 20 files) and its `run_all.sh` ended
`ALL PASSED` with no miss (`fix1_fresh_run_all.log`: differential 82 of 82; brain lost max 990.0 / 974.5 /
1288.7 ms, every run under 1,400 ms). Afterwards the fresh tree's six package folders are byte for byte the
private copy, apart from the four revision B backups that step 7 removes (`fix1_fresh_compare.log`).

**Re-made in `apply/`:** `firmware/` (`firmware.diff` sha256 5bf9f984..., 36 files; REGENERATE, REPORT section
"CHECK-MIND fix round 1", `mutate.py` 37 entries, logs `fix1_*`), `brain/` (`brain.diff` 2859a7f3..., 47 files;
`mutations.py` 47 entries; REGENERATE, REPORT, logs `fix1_*`), `integration/` (`integration.diff` 19277d19...,
20 files; `mutate_integration.py` 16 entries; REGENERATE, REPORT, logs `fix1_*`) and `LANDING-MIND.md` (steps 3,
4, 6 and the proof). `base.sha256` files unchanged. Paid steps skipped (no model call); nothing run on hardware.

**Left open:** the heartbeat helper's one link drop above (cause not found; reported in the integration REPORT
"Not done").

## Re-check, round 1 (2026-12-16, install-mind-recheck-1)

An independent re-check of the fix round above. I wrote none of the fixes. Private copy:
`scratchpad/revc/install-mind-recheck-1/` (`robot/` the landed tree, `mut/` the mutation copy, `logs/` every log
named below). Progress: `design/rev-c/PROGRESS-install-mind-recheck-1.md`. Every figure comes from a command run in
this re-check. No paid model call (cost USD 0), nothing run on hardware, no official package folder changed.

### For the founder

- **The fixes hold.** I installed the six bundles again on a fresh copy of today's official tree, following
  `LANDING-MIND.md` line by line. Every step gave the result the guide says, and the full free check run ended
  `ALL PASSED`: body controller tests 185 of 185, brain 1,332, side-by-side scenarios 82 of 82, and the
  brain-lost sit at most 990 ms standing, 971 ms in arcs and spins, 1,284 ms from tall (limit 1,400 ms).
- **All eight findings M1 to M8 are fixed.** For each one I ran my own command (table below).
- **The rules that no test guarded before are guarded now.** I took out each of the eight rules again (the
  "mutations" of the first check): every one now makes a test fail.
- **Ten new removals of my own, on the code the fixes touched:** six are caught at once; one is harmless by
  construction; three show a small test gap of the same kind as M3: a rule built in two layers, where one layer can
  go without a test failing. Taking out both layers is caught every time. The robot's behaviour is right today.
- **One small thing the fixes did not reach:** the 30-day audit figure is used everywhere now, but old lines are only
  cleared when the brain starts. A brain that runs for 40 days without a restart keeps 40 days. This was already so
  before revision C.
- **Still open, as the fixer said:** the heartbeat helper's one link drop (it errs on the safe side: the robot
  sits). It did not happen in my run.
- **Verdict: ready after fixes.** What is left is four tests and one small decision (M101 to M104 below), about
  an hour of work. None of it changes how the robot moves.

### What I ran

| Step | Command (in the private copy) | Result |
|---|---|---|
| Candidate | sha256 of `design/rev-c/spec.json`, then labelled "C" as APPLY step 1 | `9c21c9eb...`; labelled `7c9fa276...` = `install-mind/robot/design/spec.json`: the lead has not changed the candidate since the bundles were made |
| Copy | `tar` of the official `robot/` (caches and the unseen r9 set left out) | fresh tree |
| Guide 0 | five `sha256sum -c` lines | protocol, firmware, brain, integration silent; persona names exactly the two round 4 files the guide names |
| Guide 1 | design | merge "229807 bytes, 129 steps"; budgets "RESULT: PASS (no failures; 5 warnings ...)"; spec `7c9fa276...` |
| Guide 2 | protocol | dry run 0; 13 files; 379 vectors; limits `9dc2e59b...`, vectors `75e0e796...`; three "up to date"; selftest ok; 334 passed |
| Guide 3 | firmware (Release) | 36 files; build ok; 185 of 185; smoke passed; scenarios block on its own: `93 of 93 scenario runs passed` |
| Guide 4 | brain | 2, 3, 47 files; STOP_DESIGN patched; 13 expressions, matches; `1332 passed in 502.76s`; doc_counts exit 0; quickstart "stood, glided, refused to drive in tall, sat" |
| Guide 5 | persona (official tree: the `cp` line skipped, as the guide says) | 18 files, the persona diff applies cleanly on top of round 4's newer files; no `.rej`/`.orig`; RESULT: PASS three times; 99 passed |
| Guide 6 | integration, then `run_all.sh` (free steps) | 20 files; collision_free "matches the gap map"; `ALL PASSED` (EXIT 0): ctest 185, protocol 334, persona 99, brain 1332 (529.9 s) and its count, integration 72 and 72, cross-package 18 pass 0 warnings 0 failed, differential `82 of 82 agree exactly`, brain lost max 990.1 / 971.4 / 1284.1 ms. No timing miss (`logs/run_all.log`) |
| Guide 7 | budgets, remove the four backups | RESULT: PASS; removed |
| Tree | `diff -rq` of the landed tree (before `run_all`) against `install-mind/robot` | protocol, firmware, brain, integration identical; persona differs only in round 4's own `evals/round4/AUDIT.md` and `PROGRESS-audit.md` (newer in the official tree); `logs/compare_private.log` |

Bundle hashes as the response states: `firmware.diff` `5bf9f984...`, `brain.diff` `2859a7f3...`,
`integration.diff` `19277d19...`.

### The eight findings

| Finding | My command | Result | Fixed? |
|---|---|---|---|
| M1 | F24 (settle removed for WHEEL_MOVE), full ctest | 1 of 185 fails: `revc_wheel_move_waits_the_start_settle_after_tall_to_stand` | yes |
| M2 | V01, V11, V13 on the virtual controller, fast brain set (602 tests) | each fails its own new test (`test_wheel_hold_during_every_hip_move_posture_and_reflex_sit`, `test_sit_done_bound_ends_a_sit_whose_hips_stop_progressing`, `test_edge_backoff_in_reverse_stays_inside_the_retrace_allowance`); differential `c_hip_move_with_the_wheels_commanded` agrees in `run_all` | yes |
| M3 | F16 re-pointed at `edge_backoff_dir` (any posture but SIT), F17 (TALL figure from STAND), V10 re-pointed | F16 and F17: `revc_no_backoff_in_tall_each_layer` fails; V10: `test_no_backoff_in_tall_layer_1_the_decision` fails | yes, with M102 below |
| M4 | B17 (the app's line removed); N08, N09, N10 (below); the three new tests and `test_round4_fixes8.py` | B17 caught by `test_q13_the_app_applies_its_audit_figure_before_the_first_tidy`; the tests: 14 passed | yes (figure); see M104 |
| M5 | settle probe of the first check, three runs on the C++ host over TCP; N11 (the old line put back) | 3 of 3: speed 0 in every STATE frame up to 195 ms after the hip move, the drive starts at 205 ms; N11 fails the M1 test | yes |
| M6 | read `LANDING-MIND.md` step 6 | w3 listed with r1_r2, `b_slope_while_driving` and the skill clip, each with a three-times alone command; no limit changed | yes |
| M7 | grep and `python3 -c "from harness.scen import HALF_TRACK_MM"` | fixes8 reads brake and ramp from limits.json; `HALF_TRACK_MM 72.0` read from `bodies.glide.track_um`. The same typed figures remain in `test_round4_fixes6.py` (M101) | yes for the two named; M101 |
| M8 | step 3's scenario line as its own block | printed `93 of 93 scenario runs passed` | yes |

### Mutations (`tools/recheck_mut.py`; firmware: Release build and the full ctest; Python: the files named, whole)

| Id | Rule removed | Result |
|---|---|---|
| F16 | back-off decided in any posture but SIT (`edge_backoff_dir`) | CAUGHT: `revc_no_backoff_in_tall_each_layer` |
| F17 | TALL back-off figure taken from STAND | CAUGHT: `revc_no_backoff_in_tall_each_layer` |
| F24 | WHEEL_MOVE start settle | CAUGHT: `revc_wheel_move_waits_the_start_settle_after_tall_to_stand` |
| V01 | reflex sit's hip move does not hold the wheels | CAUGHT: `test_wheel_hold_during_every_hip_move_posture_and_reflex_sit` |
| V10 | virtual back-off decided in any posture but SIT | CAUGHT: `test_no_backoff_in_tall_layer_1_the_decision` |
| V11 | sit-done no-progress bound x100 | CAUGHT: `test_sit_done_bound_ends_a_sit_whose_hips_stop_progressing` |
| V13 | reverse back-off not limited to the retrace allowance | CAUGHT: `test_edge_backoff_in_reverse_stays_inside_the_retrace_allowance` |
| B17 | the app no longer sets the audit figure | CAUGHT: `test_q13_the_app_applies_its_audit_figure_before_the_first_tidy` |
| N01 | C++ edge reflex no longer calls `edge_backoff_dir`: the same decision inline, without the posture check | **SURVIVED** (185 of 185). The figure layer (TALL 0 mm) still holds the robot; see M102 |
| N02 | M5 fix: a drive never clears the posture flag while it is set (`!comp_out_`) | survived; harmless by construction: the hold's few mm/s brake to 0 in one tick and the at-rest branch clears the flag before any drive can start |
| N03 | C++: a moving bow trip backs off even with the stern row off the floor | **SURVIVED** alone; held by the back-off's own stop on the other row. N03b (both layers) CAUGHT: `fix_p07_backoff_stops_when_the_other_row_triggers` |
| N04 | C++: a parked stern trip drives forward even with the bow row off too | **SURVIVED** alone; N04b (both layers) CAUGHT: `fix_p07_backoff_stops_when_the_other_row_triggers` |
| N05 | WHEEL_VELOCITY start settle | CAUGHT: `revc_wheel_start_settle_after_hip_move_and_imu_loss` |
| N06 | virtual edge reflex no longer calls `edge_backoff_dir` (inline, no posture check) | CAUGHT: `test_no_backoff_in_tall_layer_1_the_decision` |
| N07 | virtual: moving bow trip backs off even with the stern row off | **SURVIVED** (602 passed) |
| N07b | N07 and the virtual back-off's stop on the other row, both | **SURVIVED the whole brain suite** (1 failed, 1331 passed; the one failure the timing test r1_r2, which passed 3 of 3 alone, `logs/r1_r2_alone.log`). Caught only by the differential: `both_rows_cliff` py x 68 mm against cpp 88 mm (`logs/n07b_diff.log`) |
| N08 | `AuditLog` default back to 90 days | CAUGHT: `test_q13_audit_log_default_is_the_app_figure`, `test_stdio_server_tidies_its_audit_log_to_the_app_figure` |
| N09 | owner stdio server no longer tidies at start | CAUGHT: `test_stdio_server_tidies_its_audit_log_to_the_app_figure` |
| N10 | the one audit figure typed as 90 instead of read from `app_defaults.json` | CAUGHT: the same two tests |
| N11 | M5 fix reverted (the old line) | CAUGHT: `revc_wheel_move_waits_the_start_settle_after_tall_to_stand` |

All eight earlier survivors are caught now. Of my ten new ones (N01 to N10) and N11: seven caught, N02 harmless,
N01, N03, N04 and N07 survive alone. Every source file was restored and compared with the landed tree afterwards
(`logs/mutations_fw.jsonl`, `logs/mutations_py.jsonl`).

### New faults looked for in the fix code

- `motion.cpp` (M5): read with `settling()` and the settle restart in `safety.cpp`. A started drive cannot meet a
  set posture flag, because a posture or sit move brakes the wheels and takes them before its hip move; the flag
  can therefore never hide a real drive from odometry or the travel cap. No fault found.
- `edge_backoff_dir` (both controllers): the same logic as before, moved unchanged. No fault found.
- `policy.py`, `session.py`, `mcp_stdio.py` (M4): the figure is read once from `app_defaults.json`; the app sets it
  before the first tidy; the stdio server tidies at start, and a missing file is skipped. No fault found; see M104.
- `Inject.hip_rate_cdps`, `scen.py`, `test_round4_fixes8.py`, the new scenario: test code only, read; no fault.

### Findings (re-check, round 1)

- **M101 (nit).** The figures M7 asked to read from limits.json are still typed into
  `brain/tests/test_round4_fixes6.py:138` (`brake_mm`: `j = 2000.0 / 0.2`, `200.0`, `4000.0`), the twin of the
  helper fixed in fixes8. Correct today. Fix: use `motion.wheel_brake_mm_s2` and `safety.planned_stop_ramp_ms` as
  fixes8 now does.
- **M102 (minor).** C++ layer 1 of "no back-off in TALL" is tested by calling `edge_backoff_dir` directly. If the
  reflex stops using it (N01: the same decision inline, without the posture check), all 185 tests pass. The Python
  test already checks the whole chain with the TALL figure raised for that test only; the C++ test does not.
  Fix: in `revc_no_backoff_in_tall_each_layer`, trip the stern row parked in TALL with a TALL figure the size of
  STAND (a `BuildConfig` like `fix_p07_backoff_limit_by_posture`) and require no wheel travel.
- **M103 (minor).** "No back-off toward a row that has no floor" has two layers (the decision and the back-off's
  own stop on the other row). In C++ each layer alone survives (N03, N04); both together are caught. In the virtual
  controller one layer alone (N07) and both together (N07b) survive the whole brain suite, and only the differential
  `both_rows_cliff` notices. Fix: one C++ test per layer (moving bow trip with the stern row already off: no
  reverse; parked stern trip with the bow row off: no forward), and the same two in `test_revc_motion.py`.
- **M104 (minor, older than revision C).** Decision 29's 30 days are applied only when the brain or the stdio
  server starts: `tidy()` has two call sites, both at start (`session.py:407`, `mcp_stdio.py:89`); nothing tidies
  while it runs. A brain that runs 40 days without a restart keeps 40-day-old audit lines (the journal and message
  tidy in `session.start` is the same). Fix: tidy once a day while running, with a test on a fake clock; or record
  "applied at each start" as the rule in FOUNDER_DECISIONS 29.
- **Still open from the fix round (not new):** the heartbeat helper's link drop (integration VERIFICATION C.0).
  It did not happen in my `run_all`; I did not look for its cause further.

### Verdict (re-check, round 1)

**Ready after fixes.** M1 to M8 are fixed and shown. What is left: M102 and M103 (four to six new tests, no code
change), M101 (one test helper), and M104 (a daily tidy, or the founder accepts "at each start"). None changes
the robot's behaviour; the spine catches every removal of the edge rules when both layers go.

## Response to the check, round 2 (2026-12-16, install-mind fix 2)

The four findings of the re-check (M101 to M104) were acted on in the private copy of the install
(`scratchpad/revc/install-mind/robot`), then the firmware and brain bundles and the landing guide were re-made in
`apply/`. Nothing is installed; the official package folders are untouched. No limit, tolerance or check was
loosened; no test was removed, skipped or marked to fail. Every number below comes from a command run in this
round. Progress: `design/rev-c/PROGRESS-install-mind-fix-2.md`. Candidate first (ground rule 11): `spec.json`
sha256 `9c21c9eb...`, labelled "C" `7c9fa276...` = the private copy's `design/spec.json`: unchanged, nothing to
re-run.

**For the founder.** The robot moves exactly as before. What changed: the tests now catch a fault in either of
the two places that hold each edge rule ("no backing away while tall", "no backing away toward a second edge"),
in both the robot's safety controller and its stand-in; and the brain now clears its logs once a day while it
runs, so the 30-day audit log (decision 29) holds even if the brain is never restarted (before, only at each
start). Tests: safety controller 186 (was 185), brain 1,338 (was 1,332). Rule removals: controller 42 of 42
caught, brain 58 of 58. Cost USD 0. One older fault is still open: the brain's heartbeat helper dropped the link
once in this round's first brain run (the robot sits, the safe side); its cause is not found.

| Finding | What was done | Shown by (command: result) |
|---|---|---|
| M101 (nit) | `brain/tests/test_round4_fixes6.py::brake_mm` reads `motion.wheel_brake_mm_s2` and `safety.planned_stop_ramp_ms` from limits.json, as fixes8 does; 200 and 4000 are derived from them (the speed shed in the ramp; twice the brake rate) | the old and new formula over 0 to 399 mm/s: largest difference 2.8e-14 mm (2000, 200 read); `pytest tests/test_revc_privacy.py tests/test_app_mcp_stdio.py tests/test_round4_fixes6.py`: 56 passed |
| M102 (minor) | Cause: with the TALL figure (0 mm) in place, a reflex that stops asking `edge_backoff_dir` moves no wheel. The recommended fix (a `BuildConfig` TALL figure the size of STAND) is not possible: `BuildConfig::backoff_mm` can only lower the generated figures, a safety rule I kept. Instead the core records the direction the reflex decided at its last cliff trip (`Controller::last_edge_backoff_dir()`, an observer nothing in the core reads; 8 bytes more in `sizeof(Controller)`, 8984 to 8992), and `revc_no_backoff_in_tall_each_layer` gained the whole chain: in TALL a parked trip of each row decides 0 and moves under 0.5 mm; standing, a parked stern trip decides +1 (the observer is live). Firmware SPEC_ISSUES C-14 | your N01 (the decision inline, no posture check), Release, full ctest: `99% tests passed, 1 tests failed out of 186`: `revc_no_backoff_in_tall_each_layer` (it survived 185 of 185). Bundle `mutate.py` entry M38 (ASan+UBSan, full ctest): the same test fails. F16 and F17 still caught by it |
| M103 (minor) | One test per layer, both controllers, both directions. C++: new ctest `revc_no_backoff_toward_a_row_with_no_floor_each_layer` (layer 1 by direct call, and through the whole chain: stern row off before the drive, bow trip at 150 mm/s: decided 0, reversed 0.00 mm; bow row off before standing, parked stern trip: decided 0, moved 0.00 mm; layer 2 forward: the bow row trips as the forward back-off starts, it stops after 0.38 mm of 20); layer 2 reverse stays `fix_p07_backoff_stops_when_the_other_row_triggers`. Virtual controller: the same observer (`VirtualMCU.edge_dir_last`) and three tests in `test_revc_motion.py`: `test_no_backoff_toward_a_row_with_no_floor_layer_1_the_decision`, `..._layer_1_whole_chain`, `test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2`. Brain SPEC_ISSUES RC-12 | Firmware (full ctest of 186 each): N03, N04, L2F (forward layer 2, no test before) fail the new test; L2R fails `fix_p07_backoff_stops_when_the_other_row_triggers`; N03b, N04b fail both. Bundle `mutate.py` M39 to M42: 4 of 4 caught. Virtual (named files whole, 114 tests): N07 and N04py fail both layer 1 tests; P2R, P2F the layer 2 test; N07b (both layers; it survived the whole brain suite) fails all three; bundle `mutations.py` M48 to M52 caught |
| M104 (minor) | Fixed at the cause, not by a decision text: the retention figures (audit 30 days, journal 90, undo 7, messages 7) are applied at start and once a day while running. One period, `policy.RETENTION_TIDY_PERIOD_S` (86,400 s); `AuditLog.tidy_if_due()` on the log's own clock; the app's lag watch asks `RishaApp.retention_tidy_if_due()` every loop period (one subtraction when not due); the owner-mode stdio server runs a retention loop (`mcp_stdio.RETENTION_CHECK_S`, 3,600 s). A line outlives its figure by at most a day. Brain SPEC_ISSUES RC-11. Founder decision 29 needs no change | new tests `test_revc_privacy.py::test_m104_audit_log_tidies_once_a_day_on_its_own_clock`, `::test_m104_the_app_applies_the_retention_figures_once_a_day_while_running` (an audit line and a journal day past their figures: kept 0.9 day after start, gone after 1.1 day, by the app's own loop), `test_app_mcp_stdio.py::test_stdio_server_tidies_its_audit_log_once_a_day_while_running`. Mutations D1 to D6 (the loop call, the stdio loop, `tidy_if_due` never due, the audit or the journal left out of the daily tidy, every 100 days): each fails one of them; bundle `mutations.py` M53 to M58: 6 of 6 caught |

**Mutation runs.** `apply/firmware/logs/fix2_mutations.jsonl` and `apply/brain/logs/fix2_mutations.jsonl` (the
round's tool `fix2_mut.py`, in a copy of the private tree; firmware: Release, full ctest of 186; Python: the named
test files whole): 23 of 23 caught, the copy restored and compared with the private tree afterwards. Bundle tools:
`apply/firmware/logs/fix2_mutation.log` (`mutate.py ... 38 39 40 41 42`: 5 of 5 caught, restored 186 of 186),
`apply/brain/logs/fix2_bundle_mutations.log` (`ONLY=M48,...,M58`: "11 mutations, 11 caught").

**Full suites in the private copy.** Firmware `ctest -j2`: `100% tests passed, 0 tests failed out of 186`
(23.7 s; `apply/firmware/logs/fix2_ctest.log`; `make_figures.py` re-made the figures block). Brain: the first run
`1 failed, 1337 passed in 519.55s`: `test_round4_fixes4.py::test_r1_the_hold_comes_before_the_model_turn_and_tells_the_model_what_was_interrupted`
had no "hold" event, right after "the heartbeat helper stopped: the event loop had not checked in for 58333129
ms", which is the machine's uptime (the helper read a check-in time of 0; the same signature as fix round 1's
skill-clip miss). Alone 3 of 3 passed; the second full run: `1338 passed in 537.33s`; `doc_counts.py --check`
exit 0.

**`integration/run_all.sh` in the private copy** (free steps): `ALL PASSED` (exit 0): build, ctest 186, host smoke,
quickstart, protocol scenarios 31 of 31, protocol 334, persona 99, brain 1338 and its count, integration 72 and 72,
collision_free, cross-package checks 18 pass 0 warnings 0 failed, differential 82 of 82, brain lost max 988.5 /
974.0 / 1284.1 ms (standing / arcs and spins / tall; every run under 1,400 ms). Command:
`cd <private copy>/robot && nice -n 19 bash integration/run_all.sh`; log `apply/integration/logs/fix2_run_all.log`
(the first attempt, stopped at the persona step, `fix2_run_all_try1_stopped.log`; see "Found on the way").

**`LANDING-MIND.md` followed on a fresh copy of the base** (base `robot/` by `tar`, `design/rev-c/apply/` as
it is now, every ```sh block above the paid checks run in order): every block gave what the guide says (merge
229807 bytes 129 steps; spec 7c9fa276; protocol 334; firmware 36 files, ctest 186, 93 of 93 scenario runs; brain
2/3/48 files, 1338 passed in 536.8 s; persona 99; integration 20 files; budgets PASS; backups removed). Its
`run_all.sh`: every step passed except the differential, 81 of 82: `b_slope_while_driving` read 109 mm on the
virtual controller and 115 mm on the C++ one (compared within 5 mm), the known timing case step 6 names. Run alone
three times with step 6's command: 3 of 3 agree. No limit was widened; round 2 changed no slope code. The fresh
tree equals the private copy byte for byte apart from the four step 0 backups. Logs
`apply/integration/logs/fix2_fresh_landing.log`, `fix2_fresh_run_all.log`, `fix2_fresh_slope_alone.log`,
`fix2_fresh_compare.log`; `LANDING-MIND.md` section "Proof" re-written.

**Found on the way.** A docstring edit in `brain/risha_brain/app/memory.py` made the persona test
`test_i13_r7b_manifest_verifies_and_catches_a_planted_change` fail in the first `run_all` attempt: `memory.py` is
part of the r7b measurement record, which may not drift. The edit was undone (it changed no behaviour) and that
attempt stopped; `memory.py` is as in fix round 1.

**Re-made in `apply/`:** `firmware/` (`firmware.diff` sha256 `a91cba36abf38e1e210a172b64fe10367e6f3e843cd09f71f5a917966b16fc63`,
314,535 bytes, 36 files; REGENERATE "Newest figures" and section 5, REPORT section "CHECK-MIND round 2",
`mutate.py` 42 entries, logs `fix2_*`), `brain/` (`brain.diff` sha256
`337b93ac22a168fd46646bdc5e8b8866aaad84277e392ffb17d8eef64b6fd370`, 349,100 bytes, 48 files: round 2 adds
`tests/test_round4_fixes6.py`, a round 4 file unchanged in the official tree since the base; REGENERATE, REPORT
section "CHECK-MIND round 2", `mutations.py` 58 entries, logs `fix2_*`), `LANDING-MIND.md` (steps 3, 4, 6 and the
proof) and `integration/` (logs and a REPORT note only; `integration.diff` unchanged, `19277d19...`).
`base.sha256` files unchanged (the official tree still matches them: firmware and brain `sha256sum -c` silent).
Paid steps skipped (no model call); nothing run on hardware.

**Left open:** the heartbeat helper's link drop (now seen twice, once in the integration run of fix round 1 and
once in this round's first brain run; cause not found; safe side; brain REPORT round 2 "Not done", integration
VERIFICATION C.0). M103 got no new differential scenario (the unit tests above catch each layer in each
controller).

## Re-check, round 2 (2026-12-16, install-mind-recheck-2)

Independent re-check of the fixes for M101 to M104 ("Response to the check, round 2"). I wrote none of the fixes.
Private copy: `scratchpad/revc/install-mind-recheck-2/` (`robot/` = a fresh copy of the official tree by `tar`,
without caches and without `persona/evals/heldout_r9`; `mut/robot/` = a copy of it after landing, for mutations).
Progress: `design/rev-c/PROGRESS-install-mind-recheck-2.md`. Every number below comes from a command run in this
round. Nothing in the official package folders was changed; no paid model call; nothing run on hardware.
Candidate first (ground rule 11): `spec.json` sha256 `9c21c9eb...`, labelled "C" `7c9fa276...` = the private
install copy's `design/spec.json`: unchanged, nothing to re-run.

### For the founder

The four findings are fixed. I followed the landing guide on a fresh copy of today's official code: every step
gave the result the guide says, and the whole-robot check ended "ALL PASSED" (186 controller tests, 1,338 brain
tests, 82 of 82 comparisons between the two controllers; losing the brain sat the robot within 1,285 ms at most,
under the 1,400 ms limit). The robot behaves as before.

I broke the code on purpose 16 times. All 5 breakages that went unnoticed last round are now caught. Of my 11 new
ones, 7 were caught and 4 were not. The 4 point to three small test gaps and one older fault:

- When the robot backs **forward** away from an edge behind it and a **side** sensor loses the floor, it should
  stop. It does. But no test checks this, so someone could remove that stop without any test failing. With the
  stop removed, the robot goes the full 20 mm instead of 0.24 mm (both controllers).
- The brain's new once-a-day log cleanup has no test that it runs only once a day. If that part broke, the
  cleanup would run every 10 ms (28 times in 0.3 s in my probe) and keep one processor core busy.
- Power can be cut while the brain is writing a log line that has a letter like "ü". The half-written line then
  stops the brain from starting (this fault dates from revision B). It also stops the new daily cleanup from
  running. The robot stays safe: with no brain it sits down. But it stays dead until someone repairs the file.
- In the controller, one way of removing the "no backing off while tall" decision is still not caught. The
  robot stays safe, because the 0 mm limit for tall still stops the wheels.

Verdict: **ready after fixes**. What is left is four or five small tests and one bug fix in how the brain reads
its log. No limit changes and no change to how the robot moves. Cost USD 0.

### What I ran

| Check | Command | Result |
|---|---|---|
| `LANDING-MIND.md` steps 0 to 7 on the fresh official copy (step 5's `cp` skipped: official tree) | `tools/landing.sh` (every ```sh block in order, only `B`, `W` set) | step 0: only `persona/evals/round4/PROGRESS-audit.md` and `persona/tests/test_round4_fixes.py` differ (the two the guide names); merge 229807 bytes, 129 steps; budgets PASS; spec `7c9fa276...`; protocol 13 files, 379 vectors, limits `9dc2e59b...`, vectors `75e0e796...`, three checks up to date, selftest ok, 334 passed; firmware 36 files, build ok, ctest 186 of 186, smoke passed, 93 of 93 scenario runs; brain 2, 3, 48 files, STOP_DESIGN patched, 13 expressions, matches, **1338 passed** (496.6 s), doc_counts exit 0, quickstart "stood, glided, refused to drive in tall, sat"; persona 18 files, nothing left over, RESULT: PASS three times, 99 passed; integration 20 files, collision_free matches; step 7 budgets PASS, backups removed |
| `integration/run_all.sh` (free steps) in the landed copy | `RISHA_WORK=$W nice -n 19 bash integration/run_all.sh` | **ALL PASSED**: build, ctest 186, smoke, quickstart, scenarios, protocol 334, persona 99, brain 1338 (494.6 s) and its count, integration 72 and 72, collision_free, cross-package 18 pass 0 warnings 0 failed, differential **82 of 82 agree**, brain lost max 988.5 / 975.4 / 1285.2 ms (standing / arcs and spins / tall; 50 runs, each under 1,400 ms). No timing miss this run |
| landed tree against the fixer's private copy | `diff -rq` per package | protocol, firmware, brain, integration identical; persona differs only by round 4's own newer `evals/round4/AUDIT.md` and `PROGRESS-audit.md` |
| bundle hashes | `sha256sum` | `firmware.diff` `a91cba36...`, `brain.diff` `337b93ac...`, `integration.diff` `19277d19...`: as stated in the response |

Logs: `scratchpad/revc/install-mind-recheck-2/logs/` (`landing.log`, `run_all.log`, `compare_private.log`,
`mutations.jsonl`, `probes.log`).

### The four findings

| Finding | Fixed? | Shown by (my command: result) |
|---|---|---|
| M101 | **Yes** | `brake_mm` in `brain/tests/test_round4_fixes6.py` reads `motion.wheel_brake_mm_s2` (2000) and `safety.planned_stop_ramp_ms` (200) from limits.json; the derived 200 and 4000 are the ramp's speed and twice the brake rate. Old against new formula, 0 to 399.9 mm/s in 0.1 steps: largest difference 2.8e-14 mm. No typed 2000/4000/0.2 left in the file (grep). Brain suite 1338 passed |
| M102 | **Yes, for the case named**; one variant open (M204) | the recheck-1 mutation N01 (the decision inline without the posture check): `99% tests passed, 1 tests failed out of 186`, `revc_no_backoff_in_tall_each_layer` (it survived 185 of 185 before). My R01 (the observer still set from `edge_backoff_dir`, the sit given the inline decision) survives 186 of 186 |
| M103 | **Yes** (both layers, both controllers, both directions); one branch open (M202) | N03, N04 (C++): each fails `revc_no_backoff_toward_a_row_with_no_floor_each_layer`; N07 (virtual): fails both layer 1 tests (it survived 602 before); N07b (both layers, virtual; it survived the whole brain suite before): fails all three new tests. My R02, R03, R07 (variants of layer 1) caught. Forward layer 2 on the side row (R04 C++, R08 virtual) not caught |
| M104 | **Yes** | the daily tidy runs while the app and the stdio server run: my probe (app clock 1.1 day on, 0.3 s of the app's own lag watch): 1 tidy. New tests pass. My R10 (AuditLog never records its tidy), R11 (asked only when the loop lags), R12 (stdio loop stops after one tidy) each caught. R09 not caught (M203). A tidy of a full audit log (4 files, 3.99 MB, 22,292 lines) blocks the loop 50 to 71 ms here, well under the helper's 1.0 s stall limit |

### Mutations (`tools/recheck2_mut.py`; firmware: Release build, full ctest of 186; Python: the named files whole: 605 tests for the motion set, 412 for the privacy set)

| Id | Rule removed | Result |
|---|---|---|
| N01 | C++ reflex decides inline, no posture check (round 1 survivor) | CAUGHT: `revc_no_backoff_in_tall_each_layer` |
| N03 | C++ moving bow trip reverses with the stern row off (survivor) | CAUGHT: `revc_no_backoff_toward_a_row_with_no_floor_each_layer` |
| N04 | C++ parked stern trip drives forward with the bow row off (survivor) | CAUGHT: the same |
| N07 | virtual: N03's twin (survivor) | CAUGHT: `test_no_backoff_toward_a_row_with_no_floor_layer_1_the_decision`, `..._layer_1_whole_chain` |
| N07b | virtual: N07 and the back-off's stop on the other row (survived the whole suite) | CAUGHT: those two and `test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2` |
| R01 | C++: observer still set from `edge_backoff_dir`, `start_reflex_sit` given the inline decision without the posture check | **SURVIVED** (186 of 186; M204) |
| R02 | C++ layer 1 moving: only a *rising* stern row counts (one already off is ignored) | CAUGHT: `revc_no_backoff_toward_a_row_with_no_floor_each_layer` |
| R03 | C++ layer 1 parked: stern trip drives forward although the side row is off | CAUGHT: the same |
| R04 | C++ layer 2 forward: the forward back-off no longer stops when the side row trips | **SURVIVED** (186 of 186; M202) |
| R06 | virtual: R01's twin | CAUGHT: `test_no_backoff_in_tall_layer_1_the_decision` (the virtual test raises the TALL figure, which the C++ build cannot) |
| R07 | virtual: R02's twin | CAUGHT: both layer 1 tests |
| R08 | virtual: R04's twin | **SURVIVED** (605 passed; M202) |
| R09 | app daily tidy never records when it ran (after day one: every 10 ms) | **SURVIVED** (412 passed; M203) |
| R10 | `AuditLog.tidy` never records when it ran | CAUGHT: `test_m104_audit_log_tidies_once_a_day_on_its_own_clock` |
| R11 | app tidy asked only inside the loop-lag branch | CAUGHT: `test_m104_the_app_applies_the_retention_figures_once_a_day_while_running` |
| R12 | stdio retention loop stops after its first tidy | CAUGHT: `test_stdio_server_tidies_its_audit_log_once_a_day_while_running` |

Totals: repeats 5 of 5 caught; new 7 of 11 caught. The mutation copy was restored and compared (`cmp`: the six touched
files equal the landed tree; rebuild exit 0). The survivors are real behaviour changes, except R01. My probes
(`logs/probes.log`; the virtual controller): parked stern trip, the side row trips as the forward back-off
starts: 0.24 mm unmutated, **20.12 mm** with R08 (the full back-off). App after a day, 0.3 s of the lag watch: 1
tidy unmutated, **28** with R09. R01 does not change behaviour while layer 2 (the TALL figure, 0 mm) is in place.

### New faults looked for in the fix code

Read: `safety.cpp` (the reflex and the observer), `motion.cpp` (back-off phase), `virtual_mcu/core.py` (the
same), `policy.py` (`AuditLog.tidy`, `tidy_if_due`), `app/session.py` (`_lag_watch`, `retention_tidy_if_due`,
start), `mcp_stdio.py` (retention loop, close), the new tests. No fault in the observers. `_tidied_at` is set in
`__init__` and `start()`, and `_tidy_task` is cancelled in `close()`. The tidy is on the same event loop as the
heartbeat check-in, but measured at 50 to 71 ms for a full log. One older fault now also reaches the new daily
path (M201). Probe `tools/torn_line.py`: an audit file whose last line was cut inside a two-byte "ü". Results:
`AuditLog.tidy` raised `UnicodeDecodeError`; `RishaApp` raised `UnicodeDecodeError` at start, because its
`except OSError` does not catch it (the same in the revision B base, `session.py:360`); in a running app, the
daily tidy ended the lag watch task with `UnicodeDecodeError`.

### Findings (re-check, round 2)

| Id | Severity | Statement | Evidence | Recommended fix |
|---|---|---|---|---|
| M201 | minor | A torn UTF-8 sequence at the end of `audit.jsonl` (a power cut while a line with a non-ASCII character is appended) makes `AuditLog.tidy` raise `UnicodeDecodeError`. The callers catch only `OSError`. The brain app then does not start, and keeps failing at every boot until the file is repaired (this part dates from revision B). The owner-mode stdio server's start tidy (added in round 1, M4) fails the same way. Since round 2, the running app's daily tidy also ends the lag watch task, so loop lags are no longer reported and no later tidy runs. The safe side holds: without a brain the spine sits the robot | `tools/torn_line.py`: "AuditLog.tidy raised UnicodeDecodeError", "RishaApp start raised UnicodeDecodeError", "lag watch ended by itself: True with UnicodeDecodeError" | In `tidy`, read with `errors="replace"` (or read bytes and decode line by line, dropping lines that do not decode, as unreadable lines already are). Catch `ValueError` too where the tidy is called. Add a test with a torn line: the app starts, the tidy drops the line, and the lag watch keeps running |
| M202 | minor | The forward back-off's stop on the **side** row (layer 2, forward: `other = kRowBow | kRowSide`) has no test in either controller. The layer 2 forward test trips only the bow row | R04 (C++, 186 of 186 pass) and R08 (virtual, 605 pass) survive. Probe: with R08 the forward back-off goes 20.12 mm instead of 0.24 mm when a side sensor trips as it starts | In `revc_no_backoff_toward_a_row_with_no_floor_each_layer` and `test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2`, add the side-row case (sensor 4 or 5 trips as the forward back-off starts: stops under 0.4 × `backoff_stand_mm`) |
| M203 | minor | "Once a day" in the app's retention tidy is not tested. If `retention_tidy_if_due` stops recording when it ran, the tidy runs on every 10 ms loop period after the first day, and every test passes. With a full audit log each tidy takes 50 to 71 ms here, so the loop would do almost nothing but tidy | R09 survives (412 pass). Probe: 28 tidies in 0.3 s of the lag watch (unmutated: 1) | In `test_m104_the_app_applies_the_retention_figures_once_a_day_while_running`, count the tidies during the lag-watch run (exactly 1), or call `retention_tidy_if_due()` again right after and require False |
| M204 | nit | The C++ observer `last_edge_backoff_dir()` records the direction `edge_backoff_dir` returned, not the direction the sit was given. A reflex that keeps the observer line but passes its own decision (without the posture check) to `start_reflex_sit` passes all 186 tests, because the TALL figure (0 mm) still stops the wheels. The virtual controller catches the same change (R06), because its test can raise the TALL figure | R01 survives (186 of 186) | Record the direction in `start_reflex_sit` (the `dir` it receives when `backoff_allowed`, before the posture figure is applied) and have the test read that observer. Or accept it: layer 2 still holds, and the spine-alone tests cover it |

Not done: I added no differential scenario. I did not look for the cause of the heartbeat helper's link drop (open
since fix round 1); it did not happen in my runs (brain 1338 passed twice, run_all ALL PASSED).

### Verdict (re-check, round 2)

**Ready after fixes.** M101 to M104 are fixed and shown with my own commands. The landing guide and `run_all.sh`
pass on a fresh copy of the official tree, 82 of 82 comparisons included. Left before landing:

- M201: catch the torn-line decode error in the audit tidy, with a test.
- M202: add the side-row case to the two forward layer-2 tests.
- M203: assert "once" in the app's daily-tidy test.
- M204 (optional): move the C++ observer into `start_reflex_sit`.

None of these changes a limit or the way the robot moves.

## Response to the check, round 3 (2026-12-16/17, install-mind fix 3)

The four findings of the second re-check (M201 to M204) were acted on in the private copy of the install
(`scratchpad/revc/install-mind/robot`), then the firmware and brain bundles, the integration bundle's logs and
REPORT, and the landing guide were re-made in `apply/`. Nothing is installed; the official package folders are
untouched. No limit, tolerance or check was loosened; no test was removed, skipped or marked to fail. Every number
below comes from a command run in this round. Progress: `design/rev-c/PROGRESS-install-mind-fix-3.md`. Candidate
first (ground rule 11): `spec.json` sha256 `9c21c9eb...`, labelled "C" `7c9fa276...` = the private copy's
`design/spec.json`: unchanged, nothing to re-run.

**For the founder.** The robot moves exactly as before; no limit changed. What changed: if the power is cut while
the brain writes a log line with a letter such as "ü", the half-written line no longer stops the brain from
starting (that fault dates from revision B); the brain drops the one broken line and carries on, and a clear-up
error can no longer stop its timing watch. The once-a-day clear-up now has a test that it runs once a day, not
every 10 ms. The edge rule "stop backing forward if the floor goes at the side" now has a test in both controllers
for each side sensor (it already worked: 0.38 mm of travel out of 20 mm). Tests: safety controller 186 (same
number, one test covers three sensors now), brain 1,344 (was 1,338). Rule removals: 21 of 22 of this round
caught (the one left is equivalent for a torn line, below); bundle lists: controller 44 of 44, brain 68 of 68.
Cost USD 0, about 3 hours of computer time.

| Finding | What was done | Shown by (command: result) |
|---|---|---|
| M201 (minor) | Fixed at the cause: `policy.AuditLog.tidy` reads bytes and decodes line by line; a line that does not decode is dropped like any other unreadable line, the good lines stay. Then every caller of a retention tidy catches `(OSError, ValueError)`: app start, `start()`'s memory tidy, the daily tidy's audit and memory parts (`app/session.py`), the stdio server's start and its retention loop (`mcp_stdio.py`); the lag watch logs any error of the daily tidy and keeps running. Brain SPEC_ISSUES RC-13 | Your `tools/torn_line.py` on the private copy: "AuditLog.tidy: 1" (one line dropped), "RishaApp start: ok", "lag watch ended by itself: False" (`apply/brain/logs/fix3_torn_line_probe.log`). New tests: `test_revc_privacy.py::test_m201_audit_tidy_drops_a_torn_last_line_and_keeps_the_rest`, `::test_m201_the_app_starts_and_its_lag_watch_keeps_running_with_a_torn_audit_line`, `::test_m201_a_tidy_error_never_stops_the_app_or_its_daily_tidy`, `test_app_session.py::test_m201_app_start_survives_a_tidy_that_raises_value_error`, `test_app_mcp_stdio.py::test_stdio_server_starts_and_keeps_its_daily_tidy_with_a_torn_audit_line`, `::test_stdio_server_survives_a_tidy_that_raises_value_error`. Mutations T1 (text read again) and T2 to T8 (each caller back to `except OSError`, the lag-watch guard removed): 8 of 8 CAUGHT. T1b (`errors="replace"`, your first suggestion): SURVIVED, equivalent for a torn tail (the line is not valid JSON either way); it would differ only for a bad byte inside a text whose JSON still parses (kept with a replacement character instead of dropped); no test for that, stated in the brain REPORT |
| M202 (minor) | Test gap closed in both controllers. C++ `revc_no_backoff_toward_a_row_with_no_floor_each_layer`: layer 2 forward is a loop over sensor 0 (bow), 4 and 5 (side): each stops after 0.38 mm of the 20 mm, limit `0.4 x backoff_stand_mm` read from the generated header. Virtual `test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2`: the forward case for sensors 0, 4 and 5, limit read from limits.json | Your R04 (C++ stops on the bow row only; Release, full ctest): CAUGHT, `revc_no_backoff_toward_a_row_with_no_floor_each_layer` (it survived 186 of 186); R04b (side only): CAUGHT. Your R08 (virtual, bow only) and R08b: CAUGHT by the virtual test. Bundle `mutate.py` M43 and `mutations.py` M59: caught |
| M203 (minor) | `test_m104_the_app_applies_the_retention_figures_once_a_day_while_running` counts the audit and memory tidies during 0.3 s of the app's lag watch (about 30 loop periods) and requires exactly 1 each, then calls `retention_tidy_if_due()` again and requires False and still 1 | Your R09 (never records when it ran): CAUGHT by that test (it survived 412). Bundle `mutations.py` M60: caught |
| M204 (nit) | Done as recommended: the C++ observer is now set inside `start_reflex_sit` (the `dir` it receives when `backoff_allowed`, before the posture's figure); the reflex clears it at each trip. The virtual controller mirrors it (`VirtualMCU.start_reflex_sit`). `sizeof(Controller)` unchanged (8,992 bytes). Firmware SPEC_ISSUES C-14 (round 3 paragraph) | Your R01 (observer kept, sit given an inline decision without the posture check): CAUGHT, `revc_no_backoff_in_tall_each_layer` (it survived 186 of 186). R01b (the same with the observer line as is): the compiler refuses it (`-Werror`, unused `dir`); with `(void)dir;` CAUGHT. O1 (observer dead): CAUGHT by both edge tests; N01 (round 1's survivor) still CAUGHT. Virtual R06 and O2: CAUGHT. Bundle `mutate.py` M44: caught |

**Mutation runs.** `apply/firmware/logs/fix3_mutations.jsonl` and `apply/brain/logs/fix3_mutations.jsonl` (tool
`fix3_mut.py`, each alone in a copy of the private tree; firmware: Release, full ctest of 186; Python: the named
test files whole, 605 for the motion set and 418 for the privacy set): 21 of 22 caught (T1b above), the copy
restored, compared with `cmp` and rebuilt (exit 0). In T1's run `test_fix_review_app.py::test_b14_...` (a
20 s real-time test that reads no audit file) failed too; alone 3 of 3 passed (`apply/brain/logs/fix3_b14_alone.log`).
Bundle tools: `apply/firmware/logs/fix3_fw_bundle_mutation.log` (`mutate.py ... 38 43 44` and `24`: 4 of 4
caught, restored 186 of 186), `apply/brain/logs/fix3_bundle_mutations.log` (`ONLY=M48,...,M68`: "21 mutations,
21 caught").

**Found on the way.** The firmware bundle's `mutate.py` entry M24 ("parked bow trip: no back-off while the bench
gate is shut") no longer applied: its anchor was the reflex's line from before fix round 1 moved the decision
into `edge_backoff_dir`, so a full run would have printed "PATTERN COUNT 0". Rounds 1 and 2 ran subsets only. The
anchor now follows the code; run: CAUGHT by `revc_edge_reflex_by_pose`. An anchor check of every entry: firmware
44 of 44 and brain 68 of 68 found exactly once.

**Full suites in the private copy.** Firmware (Release with ASan and UBSan, 0 warnings) `ctest -j2`: `100% tests
passed, 0 tests failed out of 186` (23.5 s; `apply/firmware/logs/fix3_ctest.log`; `make_figures.py` re-made the
figures block). Brain: `1344 passed in 507.17s` (`apply/brain/logs/fix3_pytest_tail.log`); `doc_counts.py --check`
exit 0.

**`integration/run_all.sh` in the private copy** (free steps): `ALL PASSED` (exit 0): build, ctest 186, host smoke,
quickstart, protocol scenarios, protocol 334, persona 99, brain 1344 (495 s) and its count, integration 72 and
72, collision_free, cross-package checks 18 pass 0 warnings 0 failed, differential 82 of 82, brain lost max 989.3 /
974.5 / 1284.8 ms (standing / arcs and spins / tall; every run under 1,400 ms). Command:
`cd <private copy>/robot && RISHA_WORK=<work> nice -n 19 bash integration/run_all.sh`; log
`apply/integration/logs/fix3_run_all.log`.

**`LANDING-MIND.md` followed on a fresh copy of the base** (base `robot/` by `tar`, `design/rev-c/apply/` as it is
now, every ```sh block above the paid checks run in order): every block gave what the guide says (merge 229807
bytes 129 steps; spec 7c9fa276; protocol 334; firmware 36 files, ctest 186, smoke passed, 93 of 93 scenario runs;
brain 2/3/48 files, 1344 passed in 486.4 s, doc_counts exit 0, quickstart; persona 18 files, PASS x3, 99;
integration 20 files; budgets PASS; backups removed). Its `run_all.sh`: the first try was cut by a machine restart
at the differential step (20 scenarios agreed by then); run again: every step passed, differential **82 of 82**,
brain 1344 (503.6 s), brain lost max 992.1 / 975.2 / 1284.4 ms, except the **host smoke test**, which stopped at
"LEASE OK": the host's log shows a control tick 237.6 ms late (machine load about 2.4, host at `nice -n 19`). Run
alone three times as `run_all.sh` runs it: 3 of 3 passed; and 3 of 3 with the command the guide's step 6 now gives
for it. A timing miss under load, reported; nothing widened; round 3 changed no link or lease code. The fresh tree
equals the private copy byte for byte apart from the four step 0 backups. Logs
`apply/integration/logs/fix3_fresh_landing.log`, `fix3_fresh_run_all.log`, `fix3_fresh_run_all_cut_by_restart.log`,
`fix3_fresh_smoke_alone.log`, `fix3_fresh_compare.log`; `LANDING-MIND.md` section "Proof" re-written, step 6
lists the smoke test among the known timing misses.

**Re-made in `apply/`:** `firmware/` (`firmware.diff` sha256 `18d1726c4d9c2d3415ab437df863304da1b54a380623db226c469f1884257718`,
317,146 bytes, 36 files; REGENERATE, REPORT section "CHECK-MIND round 3", `mutate.py` 44 entries, logs `fix3_*`),
`brain/` (`brain.diff` sha256 `289c27ffd8e08592dab3bbd87194a1442a4663223d7acb5445be0eaf9faaab73`, 362,819 bytes,
48 files; REGENERATE, REPORT section "CHECK-MIND round 3", `mutations.py` 68 entries, logs `fix3_*`),
`integration/` (logs and a REPORT section only; `integration.diff` unchanged, `19277d19...`), `LANDING-MIND.md`
(steps 3, 4, 6 and the proof). `base.sha256` files unchanged (the official tree still matches the firmware, brain
and integration lists: `sha256sum -c` silent; persona shows the two round 4 files step 0 already names). Paid steps
skipped (no model call); nothing run on hardware.

**Left open:** T1b (a bad byte inside a text whose JSON still parses is dropped, not kept with a replacement
character; neither is tested as a rule). The heartbeat helper's link drop (open since fix round 1) was not seen in
this round's runs; its cause is still not found. The host smoke test's one timing miss under load (above).

## Re-check, round 3 (2026-12-17, install-mind-recheck-3)

Independent re-check of the fixes for M201 to M204 ("Response to the check, round 3"). I wrote none of the fixes.
Private copy: `scratchpad/revc/install-mind-recheck-3/` (`robot/` = a fresh copy of the official tree by `tar`,
without caches and without `persona/evals/heldout_r9`; `mut/robot/` = a copy of it after landing, for mutations).
Progress: `design/rev-c/PROGRESS-install-mind-recheck-3.md`. Every number below comes from a command run in this
round. Nothing in the official package folders was changed; no paid model call; nothing run on hardware.
Candidate first (ground rule 11): `spec.json` sha256 `9c21c9eb...`, labelled "C" in memory `7c9fa276...` = the
private install copy's `design/spec.json`: unchanged, nothing to re-run. Bundle hashes as the response states:
`firmware.diff` `18d1726c...`, `brain.diff` `289c27ff...`, `integration.diff` `19277d19...`.

### For the founder

The four findings are fixed. I followed the landing guide on a fresh copy of today's official code: every step
gave the result the guide says, and the whole-robot check ended "ALL PASSED" (186 controller tests, 1,344 brain
tests, 82 of 82 comparisons between the two controllers; losing the brain sat the robot within 1,284 ms at most,
under the 1,400 ms limit). No timing miss this time. The robot moves as before; no limit changed.

I broke the code on purpose 19 times. The 4 breakages that went unnoticed last round are all caught now. Of my 14
new ones, 8 were caught and 6 were not. 4 of the 6 change only a test helper (the controller's note of "which way
it decided to back away"), not what the robot does. The other 2 are small test gaps in the daily log clean-up
(nothing wrong in the code itself).

One new fault, of the same kind as M201, in revision C's new "leave a message" feature. If the power is cut while
the brain writes a message that has a letter like "ë", the half-written line makes the brain fail on every sentence
with "it's ...", "I'm ..." or "this is ..." in it ("it's cold in here" included). Those sentences then get no
answer, and the waiting messages are not given, for up to about a week (until the message file ages out). "Stop"
still works. The robot stays safe. A torn line in the notes file has a similar effect: "forget me" answers with an
error, so the guest's notes are not deleted. The fix is small: read those files the way the audit log is now read.

Verdict: **ready after fixes**. Left: one small bug fix with a test (M301). Two test additions are optional (M302,
M303). No limit changes, and no change to how the robot moves. Cost USD 0, about 1 hour 20 minutes of computer time.

### What I ran

| Check | Command | Result |
|---|---|---|
| `LANDING-MIND.md` steps 0 to 7 on the fresh official copy (step 5's `cp` skipped: official tree) | `tools/landing.sh` (every ```sh block in order, only `B`, `W` set) | step 0: only `persona/evals/round4/PROGRESS-audit.md` and `persona/tests/test_round4_fixes.py` differ (the two the guide names); merge 229807 bytes, 129 steps; budgets PASS; spec `7c9fa276...`; protocol 13 files, 379 vectors, limits `9dc2e59b...`, vectors `75e0e796...`, three checks up to date, selftest ok, 334 passed; firmware 36 files, build ok, ctest 186 of 186, smoke passed, 93 of 93 scenario runs; brain 2, 3, 48 files, STOP_DESIGN patched, 13 expressions, matches, **1344 passed** (568.8 s), doc_counts exit 0, quickstart "stood, glided, refused to drive in tall, sat"; persona 18 files, nothing left over, RESULT: PASS three times, 99 passed; integration 20 files, collision_free matches; step 7 budgets PASS, backups removed |
| `integration/run_all.sh` (free steps) in the landed copy | `RISHA_WORK=$W nice -n 19 bash integration/run_all.sh` | **ALL PASSED**: build, ctest 186, host smoke passed, quickstart, scenarios, protocol 334, persona 99, brain 1344 (494.9 s) and its count, integration 72 and 72, collision_free, cross-package 18 pass 0 warnings 0 failed, differential **82 of 82 agree**, brain lost max 990.2 / 970.6 / 1284.2 ms (standing / arcs and spins / tall; 50 runs, each under 1,400 ms). No timing miss this run, the host smoke test included |
| landed tree against the fixer's private copy | `diff -rq` per package | protocol, firmware, brain, integration identical; design differs only by the private copy's three step 0 backups, protocol by its `limits.revB.json` (step 7 removes them); persona only by round 4's own newer `evals/round4/AUDIT.md` and `PROGRESS-audit.md` |
| the round 2 probe | `tools/torn_line.py` on the landed brain | "AuditLog.tidy: 1", "RishaApp start: ok", "lag watch ended by itself: False" (round 2: UnicodeDecodeError three times) |
| the fix tests by name | pytest, 8 tests (6 for M201, M203's, M202's virtual one) | 8 passed |
| the C++ edge tests, verbose | `ctest -V -R "revc_no_backoff_toward...|revc_no_backoff_in_tall..."` | forward back-off with sensor 0 or 4 tripping as it starts: moved 0.38 mm of 20 mm; tall: 0 of 128 trip cases give a direction, observer +0 for sensors 0, 2, 4 |

Logs: `scratchpad/revc/install-mind-recheck-3/logs/` (`landing.log`, `run_all.log`, `compare_private.log`,
`mutations.jsonl`, `restore_cmp.log`, `probe_torn_line.log`, `probe_torn_memory.log`, `probe_torn_message.log`,
`named_tests.log`, `fw_edge_tests.log`).

### The four findings

| Finding | Fixed? | Shown by (my command: result) |
|---|---|---|
| M201 | **Yes** for the audit log and every tidy caller | `torn_line.py`: tidy drops the one torn line, the app starts, the lag watch keeps running. Mutations S01 (unreadable line kept), S02 (lines decoded as latin-1), S03 (split on `\n`), S04 (back to text splitting), S05 (lag watch returns after a tidy error), S06 (a memory tidy error skips the audit tidy), S09 (no audit tidy at start): all CAUGHT by the new M201 tests and older Q13 tests. Same fault class still open in the memory and message files: M301 |
| M202 | **Yes** | My R04 (C++ forward stop on the bow row only) CAUGHT: `revc_no_backoff_toward_a_row_with_no_floor_each_layer` (it survived 186 of 186 in round 2); S14 (side row only) CAUGHT by the same test; R08 (virtual) CAUGHT: `test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2` (it survived 605 in round 2) |
| M203 | **Yes** for the app | My R09 CAUGHT: `test_m104_the_app_applies_the_retention_figures_once_a_day_while_running` (it survived 412 in round 2). The stdio server's "once a day" is still untested (S08, M303) |
| M204 | **Yes** | My R01 as written in round 2 is refused by the compiler (`-Werror`, unused `dir`), because the observer line is gone from the reflex; R01v (the same with `(void)dir;`) CAUGHT: `revc_no_backoff_in_tall_each_layer`. Observer details untested (S10, S11; M304) |

### Mutations (`tools/recheck3_mut.py`; firmware: Release build, full ctest of 186; Python: the named files whole, 605 tests for the motion set, 418 for the privacy set)

| Id | Rule removed | Result |
|---|---|---|
| R01 | C++: the sit given an inline decision without the posture check (round 2 survivor, round 2 text) | compiler refuses it (unused `dir`) |
| R01v | R01 with `(void)dir;` | CAUGHT: `revc_no_backoff_in_tall_each_layer` |
| R04 | C++ layer 2 forward: stop on the bow row only (survivor) | CAUGHT: `revc_no_backoff_toward_a_row_with_no_floor_each_layer` |
| R08 | virtual: R04's twin (survivor) | CAUGHT: `test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2` |
| R09 | app daily tidy never records when it ran (survivor) | CAUGHT: `test_m104_the_app_applies_the_retention_figures_once_a_day_while_running` |
| S01 | `AuditLog.tidy` keeps an unreadable line | CAUGHT: 3 tests (`test_m201_audit_tidy_drops...`, `test_m201_the_app_starts...`, `test_stdio_server_starts_and_keeps...`) |
| S02 | tidy decodes each line as latin-1 | CAUGHT: 2 M201 tests |
| S03 | tidy splits the bytes on `\n` | CAUGHT: 4 tests (Q13, M104, M201) |
| S04 | tidy back to text line splitting (U+2028 splits a line) | CAUGHT: `test_m201_audit_tidy_drops...` |
| S05 | lag watch returns after a tidy error | CAUGHT: `test_m201_a_tidy_error_never_stops...` |
| S06 | a memory tidy error skips the audit tidy | CAUGHT: the same |
| S07 | a failed audit tidy is retried on the next 10 ms loop period | **SURVIVED** (418 passed; M302) |
| S08 | stdio server tidies every hour (`tidy` for `tidy_if_due`) | **SURVIVED** (418 passed; M303) |
| S09 | app start no longer tidies the audit log | CAUGHT: `test_q13_the_app_applies_its_audit_figure...`, `test_m201_the_app_starts...` |
| S10 | C++ observer recorded only after `start_reflex_sit`'s early return | **SURVIVED** (186 of 186; observer only; M304) |
| S11 | C++ reflex no longer clears the observer at a new trip | **SURVIVED** (186 of 186; observer only; M304) |
| S12 | virtual: S11's twin | **SURVIVED** (605 passed; observer only; M304) |
| S13 | virtual: S10's twin | **SURVIVED** (605 passed; observer only; M304) |
| S14 | C++ layer 2 forward: stop on the side row only | CAUGHT: `revc_no_backoff_toward_a_row_with_no_floor_each_layer` |

Totals: repeats 4 of 4 caught (R01 through R01v); new 8 of 14 caught. S10 to S13 change no wheel or joint: the
observer is a test aid. S07 and S08 change only how often a tidy runs; the code as shipped is right. The mutation
copy was restored and compared (`cmp`: the six touched files equal the landed tree; rebuild exit 0; ctest 186 of
186).

### New faults looked for in the fix code

Read: `policy.AuditLog.tidy` and `tidy_if_due`, `app/session.py` (`_attach_state`, `_lag_watch`,
`retention_tidy_if_due`, `start`), `mcp_stdio.py` (start, retention loop, close), `memory.py`, `safety.cpp` (the
reflex), `motion.cpp` (`start_reflex_sit`, the back-off phase), `virtual_mcu/core.py` (the same), the new tests.
No fault in the audit fix: the byte split keeps a line with U+2028 whole (`bytes.splitlines` splits only at
`\n` and `\r`, checked), `_tidied_at` is set before any tidy can raise, so an error cannot make it retry every
loop period, and the lag watch catches `Exception` (not `CancelledError`, so `close()` still ends it). A full
audit log (4 files of about 1 MB) takes 56.9 / 68.4 / 68.6 ms to tidy here, as before. No fault in the observers.

The same fault as M201 is still in the memory files (`tools/torn_memory.py`, `tools/test_zz_recheck3_torn_message.py`
on the landed brain). `MemoryBook` reads `people.md`, the journal days and the message days with
`read_text(encoding="utf-8")`. With a torn last line: `recall` and `forget` raise `UnicodeDecodeError` (through the
memory tool: "Memory error", so `forget_me` fails), and `take_messages` raises. `deliver_messages_on_name`
(revision C, Q31) catches only `OSError` and runs on every heard sentence that matches its name pattern ("it's",
"I'm", "this is", ...). On the full app stack with a torn message file: `hear("it's cold in here")` and
`hear("I'm Ana")` raise `UnicodeDecodeError`; with the same file not torn, both are answered and Ana's message is
given. `hear("stop")` still returns "stop"; the stop decision comes before the delivery in `hear`. The memory tidy
at start does not touch the file until it is older than the message retention (7 days). One smaller effect, not a
finding: a line appended after a torn audit tail joins it and goes at the next tidy (`dropped 1`, the new record
lost). The app and the stdio server tidy at start before they write, so only another writer of `audit.jsonl`
would meet it.

### Findings (re-check, round 3)

| Id | Severity | Statement | Evidence | Recommended fix |
|---|---|---|---|---|
| M301 | minor | A torn UTF-8 letter at the end of a memory file (a power cut while `remember` or `leave_message` appends) makes `MemoryBook` reads raise `UnicodeDecodeError`. With a torn message file (revision C, Q31), every heard sentence that matches the name pattern ("it's ...", "I'm ...", "this is ...") raises out of `RishaApp.hear`, because `deliver_messages_on_name` catches only `OSError`: no answer, and no message given, for up to about 7 days (until the file ages out). With a torn `people.md` or journal day, `recall`, `forget` and the guest's `forget_me` answer "Memory error" until someone repairs the file. Stop and the spine's limits are not affected | Full stack, torn message file: `hear("it's cold in here")` and `hear("I'm Ana")` raised `UnicodeDecodeError` (not torn: both answered, the message given); `hear("stop")` returned "stop". `torn_memory.py`: `recall`, `forget` raise on a torn `people.md` and journal day; `take_messages` raises on a torn message file | Read the memory files as `AuditLog.tidy` now reads the audit log (bytes, decode line by line, drop a line that does not decode, or decode with `errors="replace"`). Catch `(OSError, ValueError)` in `deliver_messages_on_name`. Add tests: a torn message file, then `hear("I'm Ana")` answers and the good message is given; a torn `people.md`, then `forget_me` removes the guest's notes |
| M302 | nit | No test that a failed daily tidy waits a day before trying again. If a later change set `_tidied_at` only when the tidy succeeds, a lasting error (a full disk, a read-only state folder) would run the tidy and log an error on every 10 ms loop period. The code is right today | S07 survives (418 passed) | In `test_m201_a_tidy_error_never_stops_the_app_or_its_daily_tidy`, after the failing tidy, call `retention_tidy_if_due()` again at once and require False |
| M303 | nit | The stdio server's "once a day" is not tested: `tidy_if_due` replaced by `tidy` (an hourly tidy of the whole audit log) passes every test | S08 survives (418 passed) | In `test_stdio_server_tidies_its_audit_log_once_a_day_while_running`, count the tidies over several checks shorter than a day (require 1) |
| M304 | nit | Two details of the reflex observer (`last_edge_backoff_dir()`, `edge_dir_last`) are untested in both controllers: it is cleared at each new trip, and it is recorded before `start_reflex_sit`'s early return. Neither changes what the robot does | S10 to S13 survive (186 of 186; 605 passed) | Accept, or add one two-trip test that reads the observer after the second trip |

Not done: I added no differential scenario. I did not look for the cause of the heartbeat helper's link drop (open
since fix round 1); it did not happen in my runs (brain 1344 passed twice, run_all ALL PASSED). I did not try T1b
(the `errors="replace"` variant), which the fixer reports as equivalent for a torn line. For M301 I did not check what happens to the
speech hold that `hear` raises before the delivery when the delivery then raises (at worst the body stays held: the
safe side).

### Verdict (re-check, round 3)

**Ready after fixes.** M201 to M204 are fixed, and my own commands show it. The landing guide and `run_all.sh`
pass on a fresh copy of the official tree, 82 of 82 comparisons included. Left before landing:

- M301: read the memory and message files the way the audit log is now read, catch `ValueError` in the message
  delivery, and add the two tests.
- M302, M303 (optional): two lines of test each.
- M304 (optional): accept, or add one test.

None of these changes a limit or the way the robot moves.


## Response to the check, round 4 (closing stage 2) (2026-12-17, install-mind)

Fixes for "Re-check, round 3" (M301 to M304) and the questions left open by the three earlier responses (T1b, the
heartbeat helper's link drop, two stale texts). Private copy `scratchpad/revc/install-mind/robot` (base
`install-mind/base/robot`), work files `install-mind/close4/`. Progress: `design/rev-c/PROGRESS-close-mind.md`.
Candidate first: `design/rev-c/spec.json` sha256 `9c21c9eb...` (labelled "C": `7c9fa276...` = the private copy's
`design/spec.json`): unchanged, so nothing stamped with it is re-run. Nothing in the official package folders was
changed; no paid model call (none of the free steps calls a model); nothing run on hardware. No limit, speed, time
budget or way of moving changed; the brain-lost sit, the edge reflex, the emergency stop and round 4's stop design
keep every test they had.

### For the founder

All seven items are closed. The main one: if the power was cut while the robot wrote a note or a message with a
letter like "ë", the brain could stop answering ordinary sentences such as "I'm Ana" for up to a week. Now a
half-written line is skipped and everything else works; a note written after it is kept. I looked for the same
fault in every file the robot writes while it runs and closed three more (a half-written skill file stopped the
brain from starting; a skill and the place markers were written in a way a power cut could leave half done). The
link drop seen twice in tests is explained and fixed: the brain's "I'm alive" time could be read half-written, as
zero, by the helper that sends the heartbeat. The watch still drops the link within 1.05 s when the brain really
stops. One text was corrected (home control no longer promises guests the house controls); the other was already
right in the bundle. Every bundle I touched was re-made and the landing guide was followed again on a fresh copy.
Cost USD 0, about 5.5 hours of computer time.

### What was done, item by item

| Item | What was done | Shown by (command: result) |
|---|---|---|
| a) M301 | Every `MemoryBook` read path (recall, forget, forget_me, the prompt excerpt, `take_messages`) reads the way `AuditLog.tidy` reads the audit log: `policy.read_lines` (bytes, line by line, a line that does not decode is dropped). `deliver_messages_on_name` catches `(OSError, ValueError)`. A line appended after a torn tail is kept: chosen fix, an append first ends a torn last line (`policy.open_append`, also for the audit log and the owner notices), so the torn line is dropped alone. The two rewrites (`forget`, `take_messages`) write a new file and rename it. The speech hold question: when the delivery raises, `hear` has raised the hold count by one and ends with the error, no turn runs and the count stays one higher; nothing stays held, because each new utterance raises the count again and the next words' turn moves the body | `pytest tests/test_revc_privacy.py -k "m301 or t1b or round4"`: 11 passed. On the full app stack: `test_m301_the_app_answers_and_gives_the_message_with_a_torn_message_file` ("it's cold in here" and "I'm Ana" answered, Ana's message given word for word), `test_m301_with_torn_notes_the_app_recalls_and_a_guest_is_forgotten` (recall works; `forget_me` removes Zoë's notes from `people.md` and the journal day; owner notice "forgot 2 notes"), `test_m301_a_message_delivery_error_never_takes_the_answer_away`, `test_m301_a_note_written_after_a_torn_line_is_not_lost_with_it`, `test_m301_when_the_delivery_raises_the_speech_hold_does_not_stay_on`. On the round 3 code 8 of the first 9 new tests fail (the speech hold test passes either way, by design). The check's probe re-run (`torn_memory.py`): before, recall/forget raise on `people.md` and the journal, `take_messages` on the message day, the record after a torn audit tail lost; after, all ok and the record kept. Bundle mutations M70 to M78: each caught |
| b) Same fault class | Every file the robot appends to or rewrites while running is listed in the brain REPORT ("Files the robot writes while running"): memory notes, journal, messages, undo copies, the persona copy, audit logs, owner notices, spend, skill approvals, installed skills, the owner table, place markers, the heartbeat shared memory, retention marks (memory only), pairing (none). Fixed: a torn `SKILL.md` stopped the brain's start (now that skill is left out; the skill tool answers a plain error); `install_skill` wrote in place (now each file whole and renamed, clips first, `SKILL.md` last); the place markers file (latent: no running build gives it a file) is written whole and read safely. Reported, not changed: the persona copy `CLAUDE.md` (not read by the brain, rewritten at every start), spend and approvals (written whole already; unreadable means the safe side), the owner table (written by the set-up daemon; unreadable means the defaults: guests get no house control). The persona and integration tools do not run on the robot | `test_round4_a_torn_skill_file_never_stops_the_brain`, `test_round4_install_skill_leaves_no_half_written_skill`, `test_round4_a_cut_places_file_never_stops_the_body`: pass; mutations M79 to M83 each caught |
| c) T1b | Rule: a line with a bad byte inside its text is **dropped**, never kept with a replacement character, even when its JSON would parse; the brain writes only whole UTF-8, so such a line is damaged. Same in the audit log and the memory book. Written in the brain REPORT and in `policy.py` | `test_t1b_a_bad_byte_inside_a_line_drops_the_line_even_when_its_json_would_parse`: passes; mutation M69 (`errors="replace"`, the variant that survived round 3) caught |
| d) M302 | The recommended line: right after a failed daily tidy, `retention_tidy_if_due()` returns False | M84 (= the check's S07) caught by `test_m201_a_tidy_error_never_stops_the_app_or_its_daily_tidy` |
| d) M303 | The recommended count: the stdio server's tidies over about 10 checks inside a day (0) and 10 after it (1) | M85 (= S08) caught by `test_stdio_server_tidies_its_audit_log_once_a_day_while_running` |
| d) M304 | The two-trip observer test in both controllers: C++ `revc_edge_observer_after_a_second_trip`, virtual `test_m304_the_edge_observer_after_a_second_trip`: (a) parked stern trip +1, then the bow row trips as the forward back-off starts: observer 0, the robot sits; (b) held (left grip), a parked stern trip: observer +1, nothing moves (0.00 mm), the sit runs 1745 ms after the hand lets go | firmware `mutate.py` M45 (= S11) and M46 (observer lost at the early return while held): caught, 1 of 187 each; brain M86 (= S12) and M87: caught. The check's S10 and S13 (the observer recorded only after the early return for motors already off) are **not caught**: that return is reached only when the motors are off while the robot is not seated, which no test input reaches (six fault inputs tried with a stern trip in the virtual controller: each seats the robot at once, so the reflex does not run, or keeps the motors on). The observer moves nothing; reported |
| e) Heartbeat helper | **Cause found.** `struct.pack_into` fills the 8 bytes with zeros before it writes the number; the loop wrote its check-in time that way and the helper read it without the lock, so it could read 0.0, an age equal to the computer's uptime. Ruled in by a probe (`hb_zero_probe.py`, 5 s per mode): writer with `pack_into`, 8,014 reads of 0.0 in 20,662,366; writer with one 8-byte copy, 0 in 17,107,001. Fixed at the cause: the loop writes under the device lock (`Link._check_in`), the helper reads under the same lock, after any wait for it. The watch is the same: the same comparison and limit (1.0 s) | `test_round4_the_loop_checks_in_under_the_device_lock` (M88 caught); `test_round4_the_helper_never_stops_on_a_check_in_time_caught_mid_write` (the lock held with 0.0 in place for 0.3 s: the helper waits and keeps sending; on the round 3 code it fails 3 of 3; M89 caught); `test_round4_the_helper_still_stops_a_silent_loop_within_the_stated_bound` (new; no test pinned the time before): the heartbeat stops within 1.0 s plus one 50 ms period of the last check-in and the recorded silence is about 1 s. The existing link tests pass in the full suite (1,359 passed) |
| f) home-control text | `persona/skills/home-control/SKILL.md` line 3 (a file the persona bundle already carries): "For lights, climate and scenes, guests too once the owner allowed it; ...". No test pins the old wording (the r7b record lets the character files drift) | `check_skills.py`: RESULT: PASS (163 characters); persona tests 99 passed in `run_all.sh` |
| f) cross_check text | Already right: the integration bundle's `cross_check.py` prints "guests make exactly leave_message and forget_me (remember, recall and forget stay owner only)". The old phrase is left only in `integration/VERIFICATION.md` section 0.1, the dated record of a revision B run of 2026-12-04; a record, not changed. The persona REPORT's note is corrected | `python3 integration/tools/cross_check.py --only guest_memory`: "PASS guest_memory: guests make exactly leave_message and forget_me ..." |
| g) Host smoke timing miss | Unchanged; step 6 of `LANDING-MIND.md` still names it ("A fifth, timing again: the firmware host smoke test ... 237.6 ms late") with the command to run it alone three times. Nothing widened | Step 6 text kept, with its run-alone command. This round the host smoke test passed in all three runs that include it: step 3 and `run_all.sh` of the fresh copy, and `run_all.sh` of the private copy |

One consequence to know: the M301 fix changes the brain's `app/memory.py`, a file the persona's r7b measurement
record lists. As for Q31 in stage 2, the persona bundle carries that one record line (old `1b4d08b6...`, new
`d27e148f...`; persona REPORT, "Re-frozen r7b records"); the frozen scenario files are unchanged
(`run_r7b.py --check`: "r7b freeze: 1 scenario file OK"). Without it `test_i13_r7b_manifest_verifies_and_catches_a_planted_change`
fails, which is how it was found.

### Bundles re-made

| Bundle | New diff | Tests | Mutations |
|---|---|---|---|
| firmware | `firmware.diff` `4015cca9...`, 36 files, 320,753 bytes | ctest 187 of 187 | `mutate.py` 46 entries; M44, M45, M46 run: 3 of 3 caught |
| brain | `brain.diff` `a41d9cb8...`, 51 files, 403,552 bytes | 1,359 passed (518 s) | `mutations.py` 89 entries, all run: 89 of 89 caught |
| persona | `persona.diff` `e4d09c67...`, 18 files, 69,445 bytes | 99 passed; validators PASS | unchanged list (no rule added) |
| integration | `integration.diff` unchanged (`19277d19...`); REGENERATE figures and REPORT section updated | 72 on the C++ host and 72 on the virtual controller, twice (private and fresh copy); cross-package 18 pass, 0 warnings, 0 failed; differential 82 of 82 | unchanged |

### Whole stack and landing proof

`integration/run_all.sh` (free steps) in the private copy (`apply/integration/logs/close4_run_all.log`): every step
passed (build, ctest 187, host smoke, quickstart, protocol scenarios, protocol 334, persona 99, integration 72 and
72, collision_free, cross-package 18 pass 0 warnings 0 failed, differential 82 of 82, brain lost max 990.9 / 973.0
/ 1283.0 ms against 1,400 ms) **except one brain timing test**,
`tests/test_round4_fixes4.py::test_r1_r2_the_hold_decision_and_the_list_check_on_5000_characters_are_fast`,
5.0095 ms against its 5 ms limit (1 failed, 1358 passed, 521.9 s), and so the brain count step. It is one of the
two 5 ms tests step 6 of the guide already names; it times the hold decision and the stop-word check, code round 4
did not touch. Alone three times: **3 of 3 passed** (`logs/close4_timing_alone.log`). Not widened. The full brain
suite run on its own: 1359 passed in 518 s.

`LANDING-MIND.md` followed on a fresh copy of the base with the round 4 bundles (`logs/close4_fresh_landing.log`,
the guide's section "Proof"): steps 0 to 7 each gave the expected result (brain 1359 passed in step 4, ctest 187,
93 of 93 scenario runs, persona 99, budgets PASS). Its `run_all.sh` (`logs/close4_fresh_run_all.log`): the same
picture, every step passed (differential 82 of 82, cross-package 18/0/0, brain lost max 990.9 / 974.9 / 1283.1 ms,
host smoke passed) except the same timing test at 5.38 ms and the count step; alone 3 of 3 passed
(`logs/close4_fresh_timing_alone.log`). The machine's load was 2.5 to 3 from other teams' work. After the guide the
fresh copy is byte for byte the private copy in `protocol/`, `firmware/`, `brain/`, `persona/` and `integration/`;
in `design/` only the four step 0 backups and `budgets.py` with `budgets-report.txt` differ, because step 1 now
copies the body lane's new `design/rev-c/budgets.py` (`logs/close4_fresh_compare.log`).

So neither whole-stack run ended `ALL PASSED`: each stopped on the one known 5 ms timing test, which passes alone
every time. This is reported as it is; I did not re-run until a pass and did not change the limit.

What is left and why:
- The check's S10 and S13 (the edge observer recorded only after the early return for motors already off) stay
  uncaught: no input reaches that return (item d). The observer moves nothing.
- `heldout_r9`: in this round one early text search over the persona folder went through `heldout_r9` too; its
  output was filtered and nothing from those files was printed or used. Every later search and copy left it out.
  No file in it was opened or changed.
- Not installed (stage 2 stays a bundle); the paid checks need the founder's go-ahead; nothing ran on hardware.


## Re-check, round 4 (closing stage 2) (2026-12-17, close-recheck-mind)

Independent re-check of "Response to the check, round 4 (closing stage 2)". I wrote none of it. Private copy:
`scratchpad/revc/close-recheck-mind/` (`robot/` = a fresh `tar` copy of the official tree without caches and without
`persona/evals/heldout_r9`, then landed with the guide; `mut/robot/` = a copy of the landed tree for mutations;
`tools/` my probes; `logs/` every log named below). Progress: `design/rev-c/PROGRESS-close-recheck-mind.md`. Every
number below comes from a command run in this round. Nothing in the official package folders changed; the
candidate `spec.json` is still `9c21c9eb...` (`7c9fa276...` labelled "C", as the landed `design/spec.json`), so
nothing stamped with it is re-run. No paid model call; nothing ran on hardware. Bundles checked as published:
`firmware.diff` `4015cca9...` (36 files), `brain.diff` `a41d9cb8...` (51), `persona.diff` `e4d09c67...` (18),
`integration.diff` `19277d19...` (20, unchanged).

### For the founder

The fixes work. The fault from last round is gone: with a half-written note or message on the robot's storage,
the brain starts, answers "I'm Ana", gives Ana her message, stops on "stop" and forgets a guest who asks. I cut the
"power" in 60 different ways across every file the brain writes while it runs; in every way the brain started,
stopped on "stop" and came back after a restart. The link drop is explained (I reproduced the cause myself) and
fixed, and the safety watch still drops the link 1.01 s after the brain really stops, the same as before the fix.

I followed the landing guide on a fresh copy of today's official code. Every step gave its expected result except
one, which the guide already names: a brain speed test with a 5 ms limit took 5.1 ms while other teams' jobs were
running (it passes alone on a quiet machine, 3 of 3). The whole-robot run otherwise passed everything: 187
controller tests, 82 of 82 comparisons between the two controllers, losing the brain sat the robot in 1,285 ms at
most (limit 1,400 ms). No limit, speed, time budget or way of moving changed.

One new small fault, about privacy, not safety (M401). After a power cut at the wrong moment, a guest's "forget
me" can leave some of her words on the robot's storage, and an old message can stay past the 7 days. The brain no
longer reads those leftovers, so nobody hears them, but they are not deleted. The fix is small (delete the
leftovers at start). Five other notes are test gaps (nits): the code is right today.

Verdict: **ready after fixes**: M401 only. Cost USD 0, about 2 hours of computer time.

### What I ran

| Check | Command | Result |
|---|---|---|
| `LANDING-MIND.md` every ```sh block in order on the fresh official copy (`B`, `W` set; step 5's `cp` skipped: official tree) | `tools/landing.sh` | step 0: only the two persona files the guide names; merge 229807 bytes, 129 steps; budgets PASS; spec `7c9fa276...`; protocol 13 files, 379 vectors, limits `9dc2e59b...`, vectors `75e0e796...`, three checks up to date, selftest ok, 334 passed; firmware 36 files, build ok, ctest 187 of 187, smoke passed, 93 of 93 scenario runs; brain 2, 3, 51 files, STOP_DESIGN patched, 13 expressions, matches, **1 failed 1358 passed** (527.2 s; the failure is the named 5 ms test `test_round4_fixes3.py::test_w3_...`), so `doc_counts` printed STALE, as step 6 says it does; quickstart "stood, glided, refused to drive in tall, sat"; persona 18 files, nothing left over, RESULT: PASS three times, 99 passed; integration 20 files, collision_free matches; step 7 budgets PASS, backups removed |
| `integration/run_all.sh` (free steps) in the landed copy | `RISHA_WORK=$W nice -n 19 bash integration/run_all.sh` | every step passed but the brain step (1 failed, 1358 passed, 534.7 s: the same `test_w3`, 5.107 ms against 5 ms) and the count step that fails with it: build, ctest 187, host smoke passed, quickstart, 31 of 31 scenarios, protocol 334, persona 99, integration 72 and 72, collision_free, cross-package checks passed, differential **82 of 82 agree**, brain lost max 989.9 / 968.5 / 1284.7 ms (standing / arcs and spins / tall; 50 runs, each under 1,400 ms). Not `ALL PASSED` |
| the timing test alone (guide step 6 command) | `pytest ...test_w3...` three times, then six more | while other teams' jobs ran (load about 2.7): 1 of 3, then 3 of 6 passed (5.50 to 6.12 ms); later, quieter (load 1.8): **3 of 3 passed**. The other named 5 ms test: 3 of 3. Not widened (`logs/w3_alone.log`) |
| the round 3 probes on the landed brain | `install-mind-recheck-3/tools/torn_memory.py`, `test_zz_recheck3_torn_message.py`, `..._torn_stop.py` | every call ok on a torn `people.md`, journal day and message day (round 3: raised); a record after a torn audit tail kept; "it's cold in here" and "I'm Ana" answered, Ana's message given, "stop" gives `stop`: 4 passed |
| limits and generated files against round 3's landed tree | `sha256sum` | `limits.json`, `vectors.json`, `messages.json`, `app_defaults.json`, `policy_defaults.json`, `tool_motion.json`, `design/spec.json`, the generated `limits.h` and `msgs.h`: all identical; firmware differs only in `README.md`, `VERIFICATION.md`, `tests/test_revc.cpp` |

### The items, one by one

| Item | Closed? | Shown by (my command: result) |
|---|---|---|
| M301 | **Yes** | probes above; my mutations K01 to K05 (each read path back to `read_text`: recall, matches, forget's re-read, take_messages, the prompt excerpt), K06 (`errors="replace"`), K07 (stop at the first bad line), K08 (`open_append` no longer ends a torn line), K09 (delivery catches only `OSError`), K10 and K11 (the two rewrites in place): **11 of 11 caught** by the new M301 and T1b tests |
| T1b | **Yes** | K06 caught (`test_t1b_...`, `test_m301_every_memory_read...`); the rule is in `policy.read_lines` and the audit tidy |
| M302 | **Half** | T02 (the check's S07: marked done only after a good audit tidy) caught. My T01 (marked done only after a good **memory** tidy) **survives**: 228 passed. Code right today (M402) |
| M303 | **Mostly** | T04 (the check's S08: a tidy at every check) caught. My T03 (`tidy_if_due(3600.0)`: hourly instead of daily) **survives** (M402) |
| M304 | **Yes, one twin gap** | virtual V01 (not cleared at a new trip), V03 (recorded after the held early return), C++ F02 (the same) and F03 (not cleared): caught by the two new observer tests; V02 (virtual records only forward decisions) caught. Its C++ twin F01 **survives** 187 of 187 (M405). S10/S13's branch: four more inputs tried (hips blocked or stalled, then link lost or a side trip): each time the motors went off with the robot seated, so the reflex does not run; I agree it is not reached (`tools/s10_reach.py`) |
| Same fault class | **Yes for start, answer, stop and forget**; one privacy leftover (M401) | my own list and power-cut matrix below |
| HB helper | **Yes** | cause reproduced; watch time unchanged; 20 of 20 twice under load (below). My H01 (helper reads before the lock), H02 (check-in without the lock), H03 (limit +0.2 s): caught. H04 (the age taken with the time from before the lock wait) **survives** (M403) |
| home-control text | **Yes** | landed line 3: "guests too once the owner allowed it"; `check_skills` RESULT: PASS; persona 99 passed; cross-package `guest_house_controls` PASS |
| cross_check text | **Yes** | run_all's cross-package step prints the guest memory line with "leave_message and forget_me" and passes |

### The same fault class: my own list and power cuts

Files the brain appends to while it runs: `people.md`, `places.md`, `preferences.md`, `journal/<day>.md`,
`messages/<day>.md`, `.forgotten/<day>.md`, `state/audit.jsonl` (and the owner server's `audit-owner.jsonl`),
`state/owner_notices.jsonl`. Files it rewrites: the memory files on forget and delivery, the audit log on tidy,
`spend.json`, `skills_approved.json`, an installed skill's `SKILL.md` and `moves/*.json`, the memory copy
`CLAUDE.md` (at every start), the place markers (no running build gives them a file). The owner table is written
by the set-up daemon, not the brain. This matches the brain REPORT's table.

`tools/test_zz_r4_matrix.py` (full app stack, virtual controller, scripted model): for each appended file a torn
letter at the end, half a line, an empty file; for each rewritten file half the file, a torn letter, a leftover temp
file, an empty file (60 cases). Then start, "I'm Ana", "stop", a guest "please forget me, I'm Zoë", and a restart.

| Result | Count |
|---|---|
| the brain starts | 60 of 60 |
| "stop" gives the stop | 60 of 60 |
| a second start (restart) works | 60 of 60 |
| "I'm Ana" answered and Zoë forgotten | 57 of 60 |

The 3 others are `spend.json` half, torn or empty: the month's cap counts as reached (the designed safe side), so
the model is not used: "I'm Ana" gets the cap line and "forget me", which goes through the model, is not done.
`spend.json` is written whole with fsync and renamed, so a power cut leaves the old or the new file (its temp-file
case passed); only damage to the storage itself makes it unreadable. Not a finding. Damaged skill or approval
files leave the skill out (the safe side).

What the matrix does not show (`tools/forget_leftovers.py`, `logs/forget_leftovers.log`), M401: (1) a guest's note
that was the line being written when the power went ("Zoë lives at 12 Elm Street and likes café", cut in "é") is
unreadable, so `forget_me("Zoë")` answers "I have no notes about Zoë" and the line stays in `people.md` (the next
note ends it with a line end, and it stays until some later forget rewrites that file); (2) a forget cut before its
rename leaves `.people.md.tmp<pid>`; after a restart her "forget me" says "Done" but the temp file still holds her
note; (3) a message delivery cut before its rename leaves `messages/.<day>.md.tmp<pid>`; the tidy 30 days later
deletes the day file and leaves the temp file. No temp file is ever read or deleted.

Also: a power cut during `install_skill` after its folder was made leaves a folder without `SKILL.md`; it is not
listed, and installing the same name again is refused "a skill called wave already exists" (M406).

### The heartbeat helper

| Check | Result |
|---|---|
| the cause, my own probe (`tools/zero_read.py`: one process writes `time.monotonic()` with `struct.pack_into` into shared memory, the other reads without a lock, 3 s each) | `pack_into`: 35,019 reads of 0.0 in 12,012,945; one 8-byte copy: 0 in 10,054,580. CPython's `pack_into` clears the bytes first: the cause is real |
| a loop that truly stops (`tools/hb_drop_probe.py`, helper process on a pipe, check-ins every 20 ms then silence, 20 trials each) | round 3 way: stop 1010.3 / 1011.9 / 1015.7 ms after the last check-in (min / median / max); round 4 way: **1008.0 / 1011.6 / 1014.4 ms**; last heartbeat at most 964.5 ms; 0 stops while check-ins went on |
| a check-in exactly as the series starts, then silence | round 3 max 1050.0 ms, round 4 max 1050.0 ms (one period later, both) |
| the helper replaced in the middle, then silence | round 4: max 1014.1 ms, 0 early stops |
| the two tests that once failed, 20 times each, under a `nice -n 19` firmware compile loop (load about 2) | `test_round4_fixes4.py::test_r1_the_hold_comes_before_the_model_turn...`: **20 of 20**; integration `test_skill_clips.py::...settle.json` on the virtual controller: **20 of 20** (`logs/hb_load20.log`) |

### Mutations (`tools/r4_mut.py`; Python: 228 tests of the privacy, session, review, stdio and leftovers files, or the 25 motion tests; C++: Release build, full ctest 187)

| Id | Rule removed | Result |
|---|---|---|
| K01-K05 | each memory read path back to `read_text` | 5 of 5 CAUGHT (`test_m301_*`, `test_t1b_*`) |
| K06, K07 | `read_lines`: keep a bad line with replacement characters; stop at the first bad line | CAUGHT, CAUGHT |
| K08 | `open_append` no longer ends a torn last line | CAUGHT (`test_m301_a_note_written_after...`) |
| K09 | message delivery catches only `OSError` | CAUGHT (`test_m301_a_message_delivery_error...`) |
| K10, K11 | delivery and forget rewrite in place | CAUGHT, CAUGHT (`test_m301_a_rewrite_cut...`) |
| A01 | audit record appended without `open_append` | CAUGHT |
| A02 | owner notice appended without `open_append` | **SURVIVED** (228 passed; M404) |
| H01-H03 | helper reads before the lock; check-in without the lock; watch limit +0.2 s | 3 of 3 CAUGHT |
| H04 | helper takes the age with the time from before the lock wait | **SURVIVED** (M403) |
| T01 | daily tidy marked done only after a good memory tidy | **SURVIVED** (M402) |
| T02 | the same after a good audit tidy (S07) | CAUGHT (`test_m201_a_tidy_error...`) |
| T03 | stdio server tidy period one hour | **SURVIVED** (M402) |
| T04 | stdio server tidies at every check (S08) | CAUGHT |
| P01-P04 | `find_skills`, `read_skill`, `Places` catch only `OSError`; `SKILL.md` written in place | 4 of 4 CAUGHT |
| V01-V03 | virtual observer: not cleared, forward only, after the held return | 3 of 3 CAUGHT |
| F01 | C++ observer records only forward decisions | **SURVIVED** (187 of 187; M405) |
| F02, F03 | C++ observer after the held return; not cleared at a new trip | CAUGHT, CAUGHT (`revc_edge_observer_after_a_second_trip`) |

Totals: 31 mutations, 26 caught, 5 survived (one more run of A02 was my own edit error, a syntax error, re-run
correctly). The mutation copy was restored and compared (`diff -rq` equal to the landed tree; rebuild exit 0).

### Test hygiene against round 3's bundles

Against the round 3 landed tree (`install-mind-recheck-3/robot`): protocol and integration identical; firmware
only `README.md`, `VERIFICATION.md` and one new TEST; brain test functions +15 (privacy 26 to 37, leftovers 21 to
24, motion 24 to 25), no test removed, no assertion removed (the only removed lines are the stdio test's, rewritten
with a stronger count), two new `skipif` for non-Linux only (they run here); persona: the r7b record's one
`memory.py` line (`1b4d08b6...` to `d27e148f...`, which is the landed file's sha256; the scenario files unchanged)
and the home-control line. No limit, speed, time budget or movement rule changed (limits and generated headers
identical, above).

### Findings (re-check, round 4)

| Id | Severity | Statement | Evidence | Recommended fix |
|---|---|---|---|---|
| M401 | minor | After a power cut at the wrong moment, a guest's "forget me" and the retention days can miss data. A guest's note torn while it was written is unreadable, so `forget_me` does not find it and says "I have no notes about Zoë", and the line stays in `people.md`. A temp file left by a cut rewrite (`.people.md.tmp<pid>`, `messages/.<day>.md.tmp<pid>`, the journal and the audit log alike) is never read or deleted: it keeps notes after the guest's "forget me" and messages past the 7 days. Nothing reads them, so the robot never says them; start, answers, stop and forget work | `tools/forget_leftovers.py`: (1) `forget_me` = (0, "I have no notes about Zoë."), "12 Elm Street" still in `people.md`; (2) after "Done: I forgot 1 note", `.people.md.tmp1` still holds "Zoë likes jazz"; (3) tidy 30 days later: `messages/.2026-12-16.md.tmp...` left | At start (the memory tidy and the audit tidy), delete leftover `.<name>.tmp*` files in the memory, message, journal and state folders; and rewrite a file that has an unreadable line without it (or let `forget_me` drop unreadable lines that contain the name's bytes). One test per case: a test fails when the clean-up is removed |
| M402 | nit | M302 and M303 are each half pinned: a daily tidy marked done only after a good memory tidy (a lasting memory error would run both tidies every 10 ms loop period; a full audit log takes about 60 ms) passes; a stdio server tidy every hour instead of every day passes. Code right today | T01, T03 survive (228 passed) | In the M302 test, after the failing memory tidy, call `retention_tidy_if_due()` again and require False; in the M303 test, also advance the clock 2 hours and require no tidy |
| M403 | nit | The helper's "age taken after any wait for the lock" is not tested: with the time from before the wait, the watch can be late by the wait | H04 survives | a test that holds the lock for 1.2 s with an old check-in and requires the stop as soon as the lock is free |
| M404 | nit | The owner notice's use of `open_append` is not tested (the test calls `open_append` itself, not the app's notice) | A02 survives | write a torn notice, let the app send one, require the new line whole |
| M405 | nit | No C++ test reads a reverse (-1) decision from the observer; the virtual twin does | F01 survives 187 of 187 | read `last_edge_backoff_dir()` == -1 in the C++ twin of `test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2` |
| M406 | nit | A power cut inside `install_skill` after the folder is made blocks installing that name again ("already exists") although no skill is listed | `logs/install_cut.log` | treat a folder without `SKILL.md` as free (or build the skill in a temp folder and rename it) |
| M407 | nit (not new) | The landing's whole-stack run has not ended `ALL PASSED` in the last four runs (the fixer's two, my two): each time one of the two named 5 ms brain tests missed while other jobs ran; alone it passed 3 of 3 only on a quieter machine (1 of 3, then 3 of 6, at load 2.7) | `logs/run_all.log`, `logs/w3_alone.log` | none in this lane; the founder should expect this timing miss on a shared machine, or run the landing when it is quiet. Do not widen the limit |

Not done: no differential scenario added. No paid model step. I did not re-run the round 4 bundle's own
`mutations.py` (89 entries); my 31 are my own.

### Verdict (re-check, round 4)

**Ready after fixes.** M301, T1b, M304, the heartbeat helper and the two texts are closed, and my commands show
it; the landing guide and `run_all.sh` give every expected result on a fresh copy of the official tree except the
named 5 ms timing test under load (M407). Left before landing: **M401** (delete power-cut leftovers so "forget me"
and the retention days reach them; with tests). Optional: the five test gaps M402 to M406. None of this changes a
limit, a speed, a time budget or the way the robot moves.

## Response to the re-check, round 4.1 (2026-12-17, install-mind, closing round 1)

Fixes for "Re-check, round 4 (closing stage 2)" (M401 to M407). Private copy `scratchpad/revc/install-mind/robot`
(base `install-mind/base/robot`), work files `install-mind/close41/`. Progress:
`design/rev-c/PROGRESS-close-fix-mind-1.md`. Candidate first: `design/rev-c/spec.json` sha256 `9c21c9eb...`
(labelled "C": `7c9fa276...`): unchanged, so nothing stamped with it is re-run. Nothing in the official package
folders was changed; no paid model call (none of the free steps calls a model; the two paid checks of the guide were
not run); nothing run on hardware. No limit, speed, time budget or way of moving changed; the brain-lost sit, the edge
reflex, the emergency stop and round 4's stop design keep every test they had (no test removed, skipped or
weakened; limits and generated headers untouched: no file under `protocol/` or `design/` changed in this round).

### For the founder

The one real finding (M401, privacy) is fixed. After a power cut at the wrong moment the robot could keep a guest's
words after she said "forget me", or an old message past its 7 days: a half-written line nobody could read, and the
spare copy a file rewrite leaves when the power goes before it finishes. The robot never said them, but it kept
them. Now, every time it starts and once a day, it deletes those leftovers and rewrites any memory file without its
half-written lines. Four test gaps (M402 to M405) are closed with tests, each shown to fail when the code it guards is
broken on purpose. A skill whose installation was cut by a power cut no longer blocks installing it again (M406). The
timing note M407 needs nothing: a 5 ms brain speed test can miss on a busy shared machine; its limit stays.
Every bundle I touched was re-made, and the landing guide was followed again on a fresh copy: every step gave its
expected result except two brain speed tests with a 5 ms limit inside the whole-robot run (5.3 and 8.1 ms); alone,
one passed 3 of 3 and the other 1 of 3, then 5 of 5. That second test also misses now and then on the tree from
before this round (1 of 5): it sits right at its limit on this machine; the code it times did not change. Losing
the brain still sat the robot within 1,285 ms at most (limit 1,400 ms), and the two controllers agreed in 82 of 82
comparisons. Cost USD 0, about 2.5 hours of computer time.

### The findings, one by one

| Id | Done | Command and result that show it |
|---|---|---|
| M401 (minor) | **Fixed at the cause.** `policy.remove_leftover_temps` deletes `.<name>.tmp<pid>` files a cut rewrite left (writer gone, written before this computer started, or older than 60 s; a fresh one of a live process is a rewrite under way and stays); `policy.scrub_unreadable_lines` rewrites a file without its torn lines. The memory tidy (start, daily) runs both on the memory, journal, message and undo folders (`MemoryBook.clean_power_cut_leftovers`); the audit tidy (start, daily; app and owner-mode server) deletes leftovers in the state folder | 5 new tests (`test_m401_*`, brain REPORT "CHECK-MIND round 4.1"); each part of the fix removed once: `r41_mut.py` N01 to N08 and N11, 9 of 9 caught; bundle `mutations.py` M94 to M101 and M104, 9 of 9 caught. The re-check's three cases followed by a restart or the daily tidy (`tools/forget_leftovers_after.py`, brain `logs/close41_forget_leftovers_after.log`): (1) `people.md` no longer holds "12 Elm Street"; (2) after her "forget me" no file outside the undo copies holds her note (the leftover was written before the restart and its process id, 1, is alive); (3) `messages/` empty 30 days later |
| M402 (nit) | **Tests added** as recommended: `retention_tidy_if_due()` again after the failing memory tidy gives False; the stdio server's log clock 2 hours further gives no second tidy | the re-check's T01 and T03: CAUGHT (`r41_mut.py`; bundle M92, M93) by `test_m201_a_tidy_error_never_stops_the_app_or_its_daily_tidy` and `test_stdio_server_tidies_its_audit_log_once_a_day_while_running` |
| M403 (nit) | **Test added**: the loop checks in and holds the lock 1.2 s; the helper stops as soon as the lock is free, sends no heartbeat after it, records an age over 1.0 s | H04: CAUGHT (`r41_mut.py`; bundle M91) by `test_m403_the_helper_measures_the_silence_after_its_wait_for_the_lock`. The watch itself, its limit and its period are unchanged |
| M404 (nit) | **Test added**: a torn notice on disk, the app's `_notice_file` sends one, the new line is whole and parses | A02: CAUGHT (`r41_mut.py`; bundle M90) by `test_m404_the_apps_owner_notice_ends_a_torn_line_first` |
| M405 (nit) | **Check added** to `revc_edge_reflex_by_pose`: a moving bow trip reads `last_edge_backoff_dir() == -1` | F01: CAUGHT, 1 of 187 (`r41_mut.py` on a Release copy; firmware `mutate.py` M47, `logs/close41_fw_bundle_mutation.log`); ctest 187 of 187 |
| M406 (nit) | **Fixed**: a folder without `SKILL.md` is no skill, so its name is free; the cut install's clips and temp files are removed first; a real skill's name is still refused | `test_m406_a_skill_folder_a_power_cut_left_without_skill_md_does_not_block_the_name`; N09, N10 (bundle M102, M103): CAUGHT |
| M407 (nit, not new) | **Nothing to change** in this lane, as recommended; stated in `LANDING-MIND.md` step 6 (expect the miss on a shared machine or run the landing when quiet; never widen the limit) | fresh landing (below): the miss came again, this time `test_r1_r2` (8.05 ms) and `test_n1` (5.32 ms), not `test_w3`; alone (load 0.03) test_n1 3 of 3, test_r1_r2 1 of 3 then 5 of 5; the same test 3 of 5 in the private copy and 4 of 5 in the re-check's round 4 tree, whose timed code is the same (`integration/logs/close41_fresh_timing_alone.log`, `close41_r1r2_compare.log`). Limit not widened. `LANDING-MIND.md` step 6 now names `test_n1` too, with its run-alone command |

### One thing this round found in its own work

The first run of all bundle mutations after the fix gave 101 of 104: round 4's entries M71, M72 and M74 were no longer
caught by the full-app tests they named, because the tidy at start now removes the torn lines before those reads
run. The read rules still hold and still matter (a book used before any tidy). M71 and M72 are caught by the unit test
`test_m301_every_memory_read_drops_a_torn_line_and_keeps_the_rest`; M74 (forget's re-read) had no other test, so
`test_m301_forget_rewrites_a_file_with_a_torn_line_without_a_tidy_first` was added. Second run: **104 of 104**.

### What I ran

| Check | Command | Result |
|---|---|---|
| brain suite, private copy | `nice -n 19 python3 -m pytest -q -p no:cacheprovider tests` | **1368 passed** in 535 s (1359 before; +9 new tests) |
| brain counts in README, VERIFICATION | `scripts/doc_counts.py --log ... --check` | exit 0 |
| brain bundle mutations, all | `python3 design/rev-c/apply/brain/mutations.py <copy>/brain` | **104 of 104 caught** (first run 101 of 104, above) |
| this round's mutation tool | `tools/r41_mut.py` (the re-check's runner; 235 or 236 tests each, or full ctest) | **18 of 18 caught**: A02, H04, T01, T03, F01 (the re-check's survivors) and N01 to N11 (each part of the M401 and M406 fixes removed) |
| firmware | Release build, `ctest`; `tools/make_figures.py --check`; `mutate.py ... 47` | 187 of 187; "figures match; ctest passed"; M47 caught by `revc_edge_reflex_by_pose`, restored 187 of 187 |
| persona | `validate_expressions.py`, `check_skills.py`, pytest; `run_r7b.py --check` | RESULT: PASS three times; 99 passed; "r7b freeze: 1 scenario file OK" |
| bundles reproduce the private copy | apply each new diff to the base (brain and persona after the earlier steps), `diff -r` | brain, firmware, persona: no difference |
| the guide on a fresh copy | every ```sh block of `LANDING-MIND.md` above the paid checks, in order | blocks 0 to 5 and 7: every expected result (51 files, **1368 passed** in 553.9 s, doc_counts exit 0; ctest 187; 93 of 93 scenario runs; persona 18 files, PASS x3, 99 passed; budgets PASS, backups removed). Step 6: 20 files, collision_free matches; `run_all.sh` every step passed (integration 72 and 72, cross-package 18/0/0, differential **82 of 82**, brain lost max 990.3 / 975.8 / 1,284.3 ms, budget 1,400) except the brain step (2 timing tests, M407 row) and its count step: not `ALL PASSED`. Fresh copy = private copy but for the step 0 backups and `design/budgets.py` with its report (`apply/integration/logs/close41_fresh_*.log`) |

### Bundles re-made

| Bundle | New diff (sha256, bytes, files) | Previous | Also changed |
|---|---|---|---|
| firmware | `48755390...`, 321,412, 36 | `4015cca9...` | REGENERATE (47 mutation entries), REPORT section "CHECK-MIND round 4.1", `mutate.py` (M47), logs |
| brain | `03c9fa3a...`, 423,780, 51 | `a41d9cb8...` | REGENERATE (1368, 104 of 104), REPORT section "CHECK-MIND round 4.1", `mutations.py` (M90 to M104; M71, M72, M74 re-pointed), logs |
| persona | `585e6610...`, 69,445, 18 (`persona_full_vs_base.diff` `381c6280...`, 21) | `e4d09c67...` | REGENERATE, REPORT section "Closing stage 2, round 4.1" and the re-frozen record row, logs |
| integration | unchanged `19277d19...`, 20 files | | REGENERATE (brain count 1368), REPORT section "CHECK-MIND round 4.1", fresh landing logs |
| `LANDING-MIND.md` | step 4 `1368 passed`, step 6 brain (1368) and the M407 note, the list of re-made bundles, proof section for round 4.1 | | |

### Not done

- No paid model step; nothing on hardware.
- The re-check's own probe `forget_leftovers.py`, run unchanged on the fixed brain, still prints leftovers
  (`logs/close41_forget_leftovers_recheck_probe.log`): it never runs the tidy at start, and its case 3 leftover belongs
  to the probe's own running process and is seconds old; such a file is by design left alone (it could be a rewrite
  under way). The same cases followed by what the robot does next are clean (M401 row).
- A leftover of a crash without a restart whose process id is taken again by a live process within 60 s waits for
  the next daily tidy (at most a day). Stated, not changed.
- `owner_notices.jsonl` (for the owner's page, not read by the brain) is not scrubbed of a torn line; a new notice
  after it is whole (M404). Not named by M401.
- The whole-stack run did not end `ALL PASSED` in this round either (M407, timing only). The private copy's own
  `run_all.sh` was not run again: its steps are the fresh copy's, and the full brain suite passed (1368) both in the
  private copy and in step 4 of the fresh copy.
- Two texts outside this lane still quote the old brain count 1359 (they are not mine to edit in this task): the
  lead's `apply/LANDING.md` (table line for step 4, and its proof record) and the docs bundle's `STATUS.md` line
  (`CHECK-BODY.md` B3). The number to use is 1368.

### Verdict asked for

Every blocker, major and minor finding is fixed at its cause (M401), every nit that was a missing test has its test
(M402 to M405), M406 is fixed, M407 is stated. Ready for the next re-check.

## Re-check of the closing fixes, round 1 (2026-12-17, close-recheck-mind-1)

Independent re-check of "Response to the re-check, round 4.1" (M401 to M407). I wrote none of the fixes. Private
copy `scratchpad/revc/close-recheck-mind-1` (tools, logs); progress file
`design/rev-c/PROGRESS-close-recheck-mind-1.md`. `design/rev-c/spec.json` sha256 `9c21c9eb...` before and after
(labelled "C" in the landed copy: `7c9fa276...`). No file in an official package folder was written; this section
and the progress file are my only writes in the repository (this file was `9ed3a17c...`, 1,214 lines, before it).
No paid model call (the two paid checks of the guide were not run); nothing run on hardware.

### For the founder

The privacy fault is fixed. After a power cut at the wrong moment, the robot now cleans up at its next start (and
once a day): it deletes the spare copies a cut rewrite leaves and rewrites any memory file without its half-written
lines. I replayed the earlier problem cases and each is now clean once the robot has restarted. The four missing
tests now exist; each one fails when the code it guards is broken on purpose. A skill install cut by a power cut no
longer blocks installing it again. Nothing that moves the robot changed: its limits, speeds and stop times are the
same files as before, and losing the brain still sat the robot within 1,285 ms at most (limit 1,400 ms).

I followed the landing guide again on a fresh copy of today's official tree. Every step gave its expected result
except the known brain speed tests with a 5 ms limit. New this time: they also miss on a quiet machine, and they miss
on the official revision B brain too (same code, 9 of 15 runs passed there, 7 of 15 on revision C). So this is the
test machine, not revision C. I found four small things (M501 to M504), all nits; none blocks. Verdict: **ready**.
Cost USD 0, about 1.5 hours of computer time.

### The findings, one by one

| Id | Verdict | What I ran and saw |
|---|---|---|
| M401 (minor) | **Fixed** | Code read: `policy.remove_leftover_temps`, `policy.scrub_unreadable_lines`, `MemoryBook.clean_power_cut_leftovers` (run first in `tidy()`, which the app runs at start and once a day), `AuditLog.tidy` (state folder). The round 4 probe, unchanged, still shows leftovers because it never runs a tidy (as the fixer says); the same cases followed by a tidy are clean (`logs/probes.log`). My own probe `tools/rc1_probe.py`: a guest's message torn inside her name is gone after the tidy at start and the other message stays (P3); a temp file written before this computer started, under the id of a live process (1), is deleted while a fresh temp of a live process is kept (P4); whole notes after a torn line stay (P6, `logs/probes2.log`). Mutations Z01 to Z06 (below): 6 of 6 caught |
| M402 (nit) | **Fixed** | T01 and T03 repeated: CAUGHT by `test_m201_a_tidy_error_never_stops_the_app_or_its_daily_tidy` and `test_stdio_server_tidies_its_audit_log_once_a_day_while_running` |
| M403 (nit) | **Fixed** | H04 repeated: CAUGHT by `test_m403_the_helper_measures_the_silence_after_its_wait_for_the_lock`. That test has a 50 ms window, so I ran it 10 times alone and 10 times under a `nice -n 19` compile loop: 20 of 20 passed (`logs/m403_load.log`) |
| M404 (nit) | **Fixed** | A02 repeated: CAUGHT by `test_m404_the_apps_owner_notice_ends_a_torn_line_first` |
| M405 (nit) | **Fixed** | F01 repeated: CAUGHT (`revc_edge_reflex_by_pose`, 1 of 187 failed); new Z10 (the C++ observer stores the size of the direction, so reverse reads +1): CAUGHT by the same test |
| M406 (nit) | **Fixed** | Probe P5: a cut install leaves `wave/` without `SKILL.md`; installing again works and leaves only `SKILL.md`; a third install is refused "already exists". Z08 (a real skill's name no longer refused): CAUGHT. Z09 survived, see M502 |
| M407 (nit) | **Stated, still true, and wider than stated**: see M503 | |

### Planted changes (mutations)

`tools/rc1_mut.py` on a copy of the landed tree, one at a time, each restored (`logs/mutations.log`). Brain ones run the
privacy set (baseline 237 passed); C++ ones a Release build and full ctest (baseline 187 of 187); Z11 the persona's
`tests/test_review_fixes.py` (baseline 22 passed). After the run: the copy equal to the landed tree (`diff -rq`
empty), rebuild rc 0, ctest 187 of 187.

| Id | Change | Result |
|---|---|---|
| A02, H04, T01, T03, F01 | the five survivors of round 4, same text | **5 of 5 CAUGHT** |
| Z01 | scrub skips `people.md`, `places.md`, `preferences.md` | CAUGHT |
| Z02 | temp pattern only `.md` temps (audit and spend temps stay) | CAUGHT |
| Z03 | clean leaves out `messages/` | CAUGHT |
| Z04 | clean leaves out `journal/` | CAUGHT |
| Z05 | a temp of an ended process counts as a rewrite under way | CAUGHT |
| Z06 | scrub keeps a torn line with replacement characters | CAUGHT |
| Z07 | scrub drops every line after the first torn one (later whole notes lost) | **SURVIVED** (237 passed) |
| Z08 | a real skill's name is no longer refused (an installed skill overwritten) | CAUGHT |
| Z09 | a cut install's `.SKILL.md.tmp<pid>` is kept | **SURVIVED** (237 passed) |
| Z10 | C++ observer stores the size of the direction only | CAUGHT |
| Z11 | `app/memory.py` changed by one comment character: the re-frozen r7b record must notice | CAUGHT (`test_i13_r7b_manifest_...`) |

16 run: 14 caught, 2 survived (Z07, Z09; the code is right today, probes P6 and P7; finding M502).

### The landing guide on a fresh copy of the official tree

Copy: `tar` of today's official `robot/` without caches and without `persona/evals/heldout_r9`. Every ```sh block of
`LANDING-MIND.md` above the paid checks, in order, unchanged but `B`, `W` (the blocks are identical to those of round 4;
the step 5 `cp` line skipped, as the guide says for the official tree). Log `logs/landing.log`, `work/run_all.log`.

| Step | Result |
|---|---|
| 0 base checks | only the two named persona files (as the guide says) |
| 1 design | merge_master "229807 bytes, 129 steps"; budgets "RESULT: PASS"; spec sha256 `7c9fa276...` |
| 2 protocol | 13 files; 379 vectors; `9dc2e59b...`, `75e0e796...`; three checks up to date; selftest ok; 334 passed |
| 3 firmware | 36 files; build ok; ctest 187 of 187; host smoke passed; 93 of 93 scenario runs |
| 4 brain | 2, 3, 51 files; STOP_DESIGN patched; 13 expressions, matches; **3 failed, 1365 passed** (585 s): the three named 5 ms tests (test_n1 5.53 ms, test_w3 6.02 ms, test_r1_r2 6.64 ms) on a quiet machine (load 0.3 to 0.9); `doc_counts` STALE with it; quickstart "stood, glided, refused to drive in tall, sat" |
| 5 persona | 18 files; nothing left over; matches; RESULT: PASS three times; 99 passed |
| 6 integration | 20 files; collision_free matches. `run_all.sh`: every step passed but the brain step (1 failed, 1367 passed, 551.5 s: test_w3 5.81 ms) and the count step with it. Integration 72 and 72; cross-package 18 pass, 0 warnings, 0 failed; **differential 82 of 82 agree**; brain lost max 990.2 ms standing, 973.8 ms arcs and spins, 1,285.3 ms tall (each under 1,400 ms) |
| 7 finish | budgets "RESULT: PASS"; the four backups removed |

Run alone right after, three times each (load 0.2 to 0.35, `logs/timing_alone.log`): test_n1 1 of 3 (5.14, 5.03 ms),
test_w3 3 of 3, test_r1_r2 2 of 3 (5.04 ms). Five times each on a copy of the official revision B brain and on the
landed revision C brain (`logs/timing_revb_vs_c.log`): revision B 5, 3 and 1 of 5; revision C 3, 3 and 1 of 5. The
timed code (`app/stop_words.py`, `app/hold.py`) is byte for byte the same in all three trees. No limit widened.

Other checks: the landed tree equals the fixer's private copy in protocol, firmware, brain, persona and integration
(`diff -rq`; only the official-only round 4 audit notes differ), so the four re-made bundles reproduce it. Diffs:
brain `03c9fa3a...` 423,780 bytes 51 files, firmware `48755390...` 321,412 bytes 36 files, persona `585e6610...`
69,445 bytes 18 files, integration `19277d19...` 20 files, as the response says. Against the round 4 landed tree:
`protocol/`, `brain/risha_brain/data/`, the firmware sources and the spec are identical; code changed only in
`policy.py`, `app/memory.py`, `app/skills.py`; firmware only `tests/test_revc.cpp` (one check added) and its
VERIFICATION. Test hygiene: no test line removed (the stdio test returns one more figure), 498 to 507 test functions,
one new `skipif` (non-Linux only). Frozen sets heldout_r7, r7b, r8: scenario files identical to the official tree;
the r7b MANIFEST differs only in record lines (memory.py `ead606af...` = the landed file); `run_r7b.py --check`
"r7b freeze: 1 scenario file OK". The first 1,121 lines of this file still hash to `2e4c3f67...`, as the fixer recorded.

### New findings

| Id | Severity | Finding | Evidence | Recommended fix |
|---|---|---|---|---|
| M501 | nit | A note torn at a plain letter is readable, so the scrub keeps it. If the cut came before the guest's name, the piece holds her details but not her name: her "forget me" cannot find it, and recall can still say it. Same family as M401, needs a cut inside one short write and a note that names her late. | `rc1_probe.py` P2: torn "- 12 Elm Street is where " stays in `people.md` after the tidy at start and "forget me" answers "I have no notes about Zoë."; `recall("Elm")` returns it. With her name before the cut (P1) it is found and removed | The book writes every line whole with its line end, so a last line without a line end is always torn: cut it off in the tidy at start and in `open_append` (instead of ending it). Test: P2 |
| M502 | nit | Two parts of the closing fixes have no test that fails without them. Code right today. | Z07 (scrub drops the whole notes after a torn line) and Z09 (a cut install's `.SKILL.md.tmp` kept) survive, 237 passed; P6 and P7 show the code keeps the later notes and removes the temp | In the M401 test put a whole note after the torn line and require it kept; in the M406 test plant `.SKILL.md.tmp<another id>` and require it gone |
| M503 | nit, not new (M407) | The 5 ms brain speed tests miss on a quiet machine too, and on the official revision B brain. `LANDING-MIND.md` step 6 says to expect the miss "or run the landing when the machine is quiet"; quiet does not make it pass on this machine. | Step 4 here: 3 of the 3 named tests failed at load 0.3 to 0.9; revision B 9 of 15 passed, revision C 7 of 15 | Not this lane's to change, and never widen the limit. Say in the guide that it misses on this machine even when quiet and on revision B; the brain's owners can decide where the 5 ms is meant to be measured (the Raspberry Pi 5) |
| M504 | nit, outside this lane | The lead's order guide `apply/LANDING.md` still expects `1359 passed` for the brain (step 4 row and its proof). The true count is 1368. The fixer listed it under "Not done". | `grep -n 1359 apply/LANDING.md`: lines 66 and 233 | The lead updates the step 4 row (and docs STATUS.md, CHECK-BODY B3) |

Seen, not a finding: if a plain file (not a folder) has the skill's name, `install_skill` now raises
`NotADirectoryError` instead of answering "already exists" (P5). That needs a stray file in the skills folder.

### Verdict

**Ready.** M401 to M406 are fixed and each fix is guarded by a test that fails without it; M407 holds as stated.
The four new findings are nits (M501 and M502 are cheap tests and a small cut-off; M503 and M504 are text for other
owners). Nothing changed a limit, a speed, a time budget or the way the robot moves. The whole-stack run did not end
`ALL PASSED`, only because of the 5 ms speed tests, which miss on the official revision B brain as well.

## Response to the re-check of the closing fixes (round 5) (2026-12-17, install-mind, closing round 5)

Fixes for "Re-check of the closing fixes, round 1" (M501 to M503; M504 is the lead's) and the mind part of `CHECK-BODY.md`
B107. Private copy `scratchpad/revc/install-mind/robot` (base `install-mind/base/robot`), work files
`install-mind/close5/`. Progress: `design/rev-c/PROGRESS-close5-mind.md` (this file was `358eb3485a223d97...`, 1326 lines, before this section). Candidate first: `design/rev-c/spec.json`
sha256 `9c21c9eb...` (labelled "C": `7c9fa276...`), unchanged, so nothing stamped with it is re-run. Nothing in the
official package folders was changed; no paid model call (the two paid checks of the guide were not run); nothing run on
hardware. No limit, speed, time budget or way of moving changed; the brain-lost sit, the edge reflex, the emergency stop
and round 4's stop design keep every test they had (no test removed, skipped or weakened; no file under `protocol/`,
`firmware/` or `design/` changed in this round).

### For the founder

The last privacy gap is closed at its cause. If the power went off at the very moment the robot wrote down a note
about a guest, a readable piece of that note could stay behind; cut before her name, her "forget me" could not find it.
Now every note, message and undo copy is first written to a spare file and swapped in only when complete, so a power
cut leaves the old file or the new one, never a piece. The checker's own idea (delete any last line that has no line
end) was checked first and not used: the owner may edit these files by hand, and that rule would delete a good note
of theirs. The two missing tests were added, and each now fails when the code it guards is broken on purpose. The
landing guide now says plainly what to expect from three brain speed tests on this test machine (they miss here, on
revision B too) and asks the brain's owners where that 5 ms should be measured. The protocol guide prints what really
comes out. The landing guide was followed again on a fresh copy, and this time the whole-robot run ended ALL PASSED: 1,370 brain tests, 82 of 82 controller comparisons agree, and losing the brain still sat the robot within 1,285 ms at most (limit 1,400 ms). Cost USD 0, about 2 hours of computer time.

### The findings, one by one

| Id | Done | Command and result that show it |
|---|---|---|
| M501 (nit, privacy) | **Fixed at the cause, with another rule than recommended.** Checked first, as asked: every writer of the book's files writes whole lines with their line end (the header at first creation, `remember`, `leave_message`, the undo copy of `forget`, every rewrite through a temp file; the persona copy in the memory folder is written whole and never appended); there is no import and the local page is not built; but `persona/memory/README.md` tells the owner to edit these files "over SSH with any text editor", and an editor can save the last line without a line end. So "delete a last line without a line end" would delete a good note: not taken. Instead the writer was fixed: `policy.append_whole` writes the file's bytes and the new line(s) to `.<name>.tmp<pid>`, syncs and renames it (`_atomic_write`, now also for bytes); `remember`, `leave_message` and the undo copy use it. A cut leaves the old file plus a temp file that the tidy at start already deletes (round 4.1). A last line without a line end is still ended and kept | Probe P2 as a full-app test, `test_m501_a_note_cut_before_the_guests_name_leaves_nothing_after_a_restart_and_her_forget_me`: the app's `remember` is cut just before "Zoë" (only "...is where " reaches the disk), a new app starts on the same folders, the model calls `forget_me`; no file under the memory folder holds "Elm" and `recall("Elm Street")` is "Nothing found."; earlier notes stay. `test_m501_the_books_appends_are_all_or_nothing_and_keep_an_owners_line_without_a_line_end`: a cut note, journal note, message and undo copy leave each file as it was; the owner's last line without a line end survives the tidy and the next note and is found. Each part removed once: `r5_mut.py` R01 to R05, 5 of 5 caught; bundle M105 to M109, 5 of 5 caught. P1 still passes (re-check's `rc1_probe.py` unchanged on the round 5 brain, `apply/brain/logs/close5_rc1_probe_on_round5.log`) |
| OWNER-NOTICES (the fixer's own open note) | **Left as it is, on purpose, the safe side.** `owner_notices.jsonl` is never read by the brain; its three kinds are a spend warning, the spend cap and a guest's "forget me" (her name and a count), never a note's words. A torn notice holds at most the start of such a notice, which the owner keeps whole anyway, and the next notice is whole (M404). Deleting a torn notice could delete the only record the owner gets that a guest asked to be forgotten | code read: `session.py` `_notice_file` and its three callers; `test_m404_the_apps_owner_notice_ends_a_torn_line_first` unchanged and passing |
| M502 (nit) | **Tests added** as recommended: the M401 test has a whole note after the cut-off line and requires it to stay; the M406 test plants `.SKILL.md.tmp<id of an ended process>` after the cut and requires it gone | Z07: CAUGHT by `test_m401_a_guests_torn_note_is_gone_after_the_tidy_at_start`; Z09: CAUGHT by `test_m406_a_skill_folder_a_power_cut_left_without_skill_md_does_not_block_the_name` (the re-check's exact texts, `r5_mut.py`, 239 tests each; bundle M110, M111) |
| M503 (nit) | **Guide corrected.** `LANDING-MIND.md` steps 4 and 6 and `apply/integration/REGENERATE.md` step 4 (the mind guides that promised `ALL PASSED` or a plain count) now say rule 6 exactly: the three named 5 ms tests miss on this machine even when it is quiet, and on revision B too; their limit is never widened and they are never skipped; a run that fails only there (and at the count step with them) is the expected result here; run each failed one alone 5 times and record the counts (the run-alone loops are now 5 times); any other failure is a real failure. The brain REGENERATE's newest figures say the same. New section "Open items for the owners": the brain's owners decide where the 5 ms is meant to be measured (the Raspberry Pi 5) | `apply/brain/logs/close5_mind_guide_changes.md` lists each changed line |
| B107 (mind part, nit) | **Text fixed.** The founder paragraph of `LANDING-MIND.md` now describes the present state (this round's proof); `apply/protocol/REGENERATE.md` now prints `vectors.json` `75e0e796...` and `334 passed`, which is what its commands give (run in order on a fresh copy of the base `design/` and `protocol/`: `apply/protocol/logs/close5_regenerate_run.log`); the "precedence" note of `LANDING-MIND.md` step 2 is gone (the two now agree). `protocol.diff` unchanged | protocol REPORT section "Closing stage 2, round 5" |

### What I ran

| Check | Command | Result |
|---|---|---|
| brain suite, private copy | `nice -n 19 python3 -m pytest -q -p no:cacheprovider tests` | **1370 passed** in 558.8 s (1368 before; +2 new tests), twice (before and after the M77 test change below); no speed test missed in either run |
| brain counts in README, VERIFICATION | `scripts/doc_counts.py --log ... --check` | exit 0 |
| brain bundle mutations, all | `python3 design/rev-c/apply/brain/mutations.py <copy>/brain` | **111 of 111 caught** (first run 110 of 111, below) |
| this round's mutation tool | `close5/tools/r5_mut.py` (the re-check's runner; the privacy set, baseline 239 passed) | **7 of 7 caught**: Z07, Z09, R01 to R05 |
| persona | `validate_expressions.py`, `check_skills.py`, `run_r7b.py --check`, pytest | RESULT: PASS three times; "r7b freeze: 1 scenario file OK"; `test_review_fixes.py` 22 passed; 99 passed. heldout_r7 and heldout_r8 scenario files byte for byte the official ones |
| protocol guide | every command of `apply/protocol/REGENERATE.md`, fresh base `design/` and `protocol/` | 13 files; `limits.json` `9dc2e59b...`, `messages.json` `796c2112...`, `MESSAGES.md` `272d10c0...`, `vectors.json` `75e0e796...` (same on a second run); checks up to date; selftest ok; **334 passed** |
| bundles reproduce the private copy | apply each new diff to the base (after the earlier steps), `diff -r` | brain, persona: no difference |
| the guide on a fresh copy | every ```sh block of `LANDING-MIND.md` above the paid checks, in order | blocks 0 to 7 every expected result: nothing printed at step 0; 229807 bytes, 129 steps, budgets PASS, spec `7c9fa276...`; protocol 13 files, `75e0e796...`, 334 passed; firmware 36 files, ctest 187 of 187, host smoke passed, 93 of 93 scenario runs; brain 2, 3, 51 files, **1370 passed** (541.1 s), doc_counts exit 0, quickstart; persona 18 files, PASS x3, 99 passed; integration 20 files, collision_free matches, `run_all.sh` **ALL PASSED** (ctest 187, smoke, quickstart, 31 of 31 scenarios, protocol 334, persona 99, brain 1370 and its count step, integration 72 and 72, cross-package 18/0/0, **differential 82 of 82**, brain lost max 988.5 / 975.0 / 1,285.3 ms, budget 1,400); step 7 budgets PASS, backups removed. Fresh copy = private copy in protocol, firmware, brain, persona, integration; in `design/` only the step 0 backups and `budgets.py` with its report (`apply/integration/logs/close5_fresh_*.log`) |

### One thing this round found in its own work

The first run of all bundle mutations gave 110 of 111: round 4's M77 (forget's rewrite written in place) was no longer
caught by `test_m301_a_rewrite_cut_by_a_power_cut_leaves_the_old_notes`. That test cut every rename; `forget` now writes
the undo copy whole first, so the cut stopped `forget` before the rewrite the test is there for. The test now cuts only
the rename of the notes (the undo copy passes); M77 is caught again, and the second run of all entries gave **111 of 111**.

### Bundles re-made

| Bundle | New diff (sha256, bytes, files) | Previous | Also changed |
|---|---|---|---|
| brain | `649aa199...`, 434,247, 51 | `03c9fa3a...`, 423,780, 51 | REGENERATE (newest figures: 1370, 111 of 111, the speed-test rule), REPORT section "CHECK-MIND round 5", `mutations.py` (M105 to M111), logs |
| persona | `ec7122af...`, 69,445, 18 (`persona_full_vs_base.diff` `72242241...`, 76,013, 21) | `585e6610...` (`381c6280...`) | REGENERATE, REPORT section "Closing stage 2, round 5" and the re-frozen record row (`app/memory.py` `ead606af...` -> `b4ba14b2...`), logs |
| integration | unchanged `19277d19...`, 20 files | | REGENERATE (brain count 1370, the speed-test rule in step 4), REPORT section "Closing stage 2, round 5", fresh landing logs |
| protocol | unchanged `8ba071ea...`, 339,546, 13 | | REGENERATE (vectors `75e0e796...`, 334 passed), REPORT section "Closing stage 2, round 5", log |
| firmware | unchanged `48755390...`, 36 files | | nothing (no firmware item in this round) |
| `LANDING-MIND.md` | founder paragraph, list of re-made bundles, step 2 note, step 4 (1370 and the rule), step 6 (the rule, 5 runs alone), open items, proof section for round 5 | | |

### Not done

- No paid model step; nothing on hardware.
- A cut-off piece already on the storage from before this version (written by a revision B brain or by round 4.1's,
  cut while appending) looks exactly like an owner's own last line without a line end, so it is kept, as the
  re-check's planted P2 file shows (`close5_rc1_probe_on_round5.log`). The round 5 brain cannot leave one. Stated, not changed.
- Texts outside this lane still quote the old figures (not mine to edit in this task): the lead's `apply/LANDING.md`
  (1359 for the brain in step 4 and its proof; `ALL PASSED` in step 6 without the speed-test rule; its timing table
  says 3 runs alone) and the docs bundle's `STATUS.md` line (1359). The numbers to use are in
  `apply/brain/logs/close5_mind_guide_changes.md`.
- No 5 ms speed test missed in this round's four full brain runs (two in the private copy, step 4 of the fresh
  landing and the brain step of its `run_all.sh`), so none had to be run alone; the rule stays in the guide.
### Verdict asked for

M501 is fixed at its cause (the writer), with a test of the re-check's case on the full app stack; M502's two tests
exist and catch Z07 and Z09; M503 and the mind part of B107 are text, corrected. Ready for the next re-check.

## Re-check, last round (2026-12-17, close5-recheck-mind)

Independent re-check of "Response to the re-check of the closing fixes (round 5)". I wrote none of the fixes. Private
copy `scratchpad/revc/close5-recheck-mind` (`tools/`: probes, mutation runner, the guide's blocks; `logs/`); progress
file `design/rev-c/PROGRESS-close5-recheck-mind.md`. `design/rev-c/spec.json` sha256 `9c21c9eb...` before and after
(`7c9fa276...` labelled "C" in the landed copy). No file in an official package folder was written; this section and
the progress file are my only writes in the repository (this file was `bb0a172a...`, 1,407 lines, before it). No paid
model call (the two paid checks of the guide were not run); nothing run on hardware. Cost USD 0, about 1 hour of
computer time.

### For the founder

The privacy gap is closed. I cut the power, in simulation, at every single byte of a note about a guest, 1,412 cuts
in all (notes, messages and undo copies; her name at the start, middle or end; with and without a letter like "ë").
After each cut the robot restarted, she asked to be forgotten, and I asked it what it knew. Nothing of a cut-off note
stayed on storage or was said, and the notes before and after the cut were kept. The same test on the previous brain
fails 724 times, so the test does see the old fault. I also broke the new code on purpose 16 ways; a test failed every
time.

The fixer was right not to delete a last line without a line end: an owner's hand edit can end that way, and I could
not make the new code lose such a note. I did find one old way to lose an owner's note (M602, not from this round):
a note saved by a text editor in an old Western text format, with a letter like "é", is deleted when the robot starts.

I followed the landing guide on a fresh copy of today's official tree. Every step gave its expected result. The one
miss is the brain speed test the guide names (a 5 ms limit; 6.2 ms and 5.6 ms here). The guide now says exactly what
to do in that case. Losing the brain sat the robot within 1,283 ms at most (limit 1,400 ms), and the two controllers
agreed in 82 of 82 comparisons. Nothing that moves the robot changed. Verdict: **ready**. The three new findings are
small (one minor, two nits) and none blocks.

### The fixer's items, one by one

| Item | Verdict | What I ran and saw |
|---|---|---|
| M501 (cut-off note before the guest's name) | **Fixed** | Code read: `policy.append_whole` (whole file plus the new line to `.<name>.tmp<pid>`, fsync, rename), `_atomic_write` (now takes bytes), `MemoryBook.remember`, `leave_message`, `forget` (undo copy), `clean_power_cut_leftovers`. `tools/cut_probe.py`: 4 writers x 4 notes x every byte of every write, plus a cut at the rename; then a restart (boot time after the cut), the tidy at start, a whole note written after, her `forget_me`, `recall`. **1,412 cases, 0 failed** on the round 5 brain (`logs/cut_probe_round5.log`); **724 of 1,232 failed** on the round 4.1 brain (`logs/cut_probe_round41.log`, e.g. "people.md holds 12 Elm", recall "12 Elm S"). A whole note before (Ana) and after (Omar) the cut survived in every case. Without a restart see M601 |
| M501, can the new rule lose a GOOD note? | **No** (for line ends) | `tools/good_note_probe.py`: owner edit without a line end (plain and with "ë"), CRLF without an end, old-Mac CR line ends, an imported file with a UTF-8 BOM, a line without "- ", an emptied file: after the tidy at start and a new note, nothing lost, and recall finds every note it found before. The persona templates all end with a line end; the brain's own first write, rewrite and undo copy write whole lines. There is no local page that edits memory files in the brain (`demo` uses a throw-away folder). Not a line-end case, older rule: M602 |
| OWNER-NOTICES (`owner_notices.jsonl` left as it is) | **Decision right** | Code read: `session._notice_file` and its 3 callers (spend warning, spend cap, `forget_me`: "A guest asked me to forget them." plus the reply, which names her and a count). No note words; the brain never reads the file (only tests do). Deleting a torn notice could delete the owner's record of a "forget me". The audit log redacts every memory call (`AuditLog.REDACT_PREFIXES`), so it holds no note words either |
| Residual (a piece left by an older brain) | **Decision right** | Such a piece is a readable line without a name, the same bytes as an owner's own line; no rule can tell them apart without deleting owner notes |
| M502 (tests for Z07, Z09) | **Fixed** | Z07 CAUGHT by `test_m401_a_guests_torn_note_is_gone_after_the_tidy_at_start`; Z09 CAUGHT by `test_m406_a_skill_folder_a_power_cut_left_without_skill_md_does_not_block_the_name` (exact texts of `close-recheck-mind-1/tools/rc1_mut.py`) |
| M503 (5 ms speed tests rule) | **Fixed** | `LANDING-MIND.md` steps 4 and 6, brain `REGENERATE.md` and integration `REGENERATE.md` step 4 state the rule; the run-alone loops are 5 times; "Open items for the owners" names the Raspberry Pi 5 question. What happened here matched it word for word: step 4 "1 failed, 1369 passed", `doc_counts` printed STALE three times, run_all failed only at the brain step and the count step |
| B107 mind part (texts) | **Fixed** | Every command of `apply/protocol/REGENERATE.md` on a fresh copy of the official `design/` and `protocol/` after the spec step: 23 base files OK, 13 patched, `limits.json` `9dc2e59b...`, `messages.json` `796c2112...`, `MESSAGES.md` `272d10c0...`, `vectors.json` `75e0e796...` (same bytes on a second run), three checks up to date, selftest ok, **334 passed** (`logs/proto_regenerate_run.log`): what the guide prints. The founder paragraph of `LANDING-MIND.md` says what the fixer's run gave and that the 5 ms tests can still miss here; true |

### Planted changes (mutations)

`tools/r6_mut.py` on the landed brain, one at a time, each restored (after the run the brain equals a tar taken
before it). Each runs the privacy set (`test_revc_privacy.py`, `test_app_session.py`, `test_fix_review_app.py`,
`test_app_mcp_stdio.py`, `test_fix_leftovers.py`; baseline **239 passed**, 121 s) and stops at the first failure
(`logs/mutations.log`).

| Id | Change | Caught by |
|---|---|---|
| Z07 | scrub drops every line after the first torn one | `test_m401_a_guests_torn_note_is_gone_after_the_tidy_at_start` |
| Z09 | a cut install's `.SKILL.md.tmp` is kept | `test_m406_a_skill_folder_a_power_cut_left_without_skill_md_does_not_block_the_name` |
| N01 | `append_whole` appends in place (no temp, no rename) | `test_m501_a_note_cut_before_the_guests_name_leaves_nothing_after_a_restart_and_her_forget_me` |
| N02 | `append_whole` writes only the new line (old notes dropped) | `test_q31_messages_and_forget_me` |
| N03 | the new note glued onto an unended last line | `test_m301_a_note_written_after_a_torn_line_is_not_lost_with_it` |
| N04 | `append_whole` makes the file world-readable (0644) | `test_b19_memory_files_are_private_and_old_journal_days_are_tidied` |
| N05 | `remember` appends in place with the built-in `open` | `test_m301_a_note_written_after_a_torn_line_is_not_lost_with_it` |
| N06 | `leave_message` appends in place with the built-in `open` | `test_m301_a_note_written_after_a_torn_line_is_not_lost_with_it` |
| N07 | the undo copy appended in place with the built-in `open` | `test_m501_the_books_appends_are_all_or_nothing_and_keep_an_owners_line_without_a_line_end` |
| N08 | the journal header written on every note | `test_m301_a_note_written_after_a_torn_line_is_not_lost_with_it` |
| N09 | the temp name no longer starts with a dot (the tidy misses it) | `test_m501_a_note_cut_before_the_guests_name_...` |
| N10 | a temp from before this computer started is no longer a leftover | `test_m401_a_temp_file_from_before_the_restart_goes_even_if_its_process_id_is_reused` |
| N11 | `tidy()` no longer cleans the power-cut leftovers | `test_m401_a_guests_torn_note_is_gone_after_the_tidy_at_start` |
| N12 | `_atomic_write` copies the temp over the file in place | `test_m301_a_rewrite_cut_by_a_power_cut_leaves_the_old_notes` |
| N13 | `_atomic_write` drops non-ASCII letters | `test_m201_audit_tidy_drops_a_torn_last_line_and_keeps_the_rest` |
| N14 | the first note of a new file fails | `test_q31_messages_and_forget_me` |

**16 of 16 caught.**

### The landing guide on a fresh copy of the official tree

Copy: `tar` of today's official `robot/` without caches and without `persona/evals/heldout_r9`. Every ```sh block of
`LANDING-MIND.md` above the paid checks, taken from the file by a script (`tools/make_landing.py`) and run in order,
unchanged except `B`, `W` and the official tree's path (the blocks are the same as round 4.1's apart from the step 5
`cp`, which copies the official file onto itself here). Log `logs/landing.log`, `logs/run_all.log`. Load 0.3 to 1.5.

| Step | Result |
|---|---|
| 0 base checks | only the two named persona files (`PROGRESS-audit.md`, `test_round4_fixes.py`), as the guide says |
| 1 design | "229807 bytes, 129 steps"; budgets "RESULT: PASS (no failures; 5 warnings ...)", 572 passed, 5 warnings, 0 failures in `budgets-report.txt`, as step 1 now says; spec `7c9fa276...` |
| 2 protocol | 13 files; 379 vectors; `9dc2e59b...`, `75e0e796...`; three checks up to date; selftest ok; 334 passed |
| 3 firmware | 36 files; build ok; ctest **187 of 187**; host smoke passed; 93 of 93 scenario runs |
| 4 brain | 2, 3, 51 files; STOP_DESIGN patched; 13 expressions, matches; **1 failed, 1369 passed** (547.0 s): only `test_r1_r2_...` (6.20 ms against 5 ms), a named 5 ms test; `doc_counts` STALE (as step 4 says); quickstart "stood, glided, refused to drive in tall, sat" |
| 5 persona | 18 files; nothing left over; matches; RESULT: PASS three times; 99 passed |
| 6 integration | 20 files; collision_free matches. `run_all.sh`: every step passed but the brain step (1 failed, 1369 passed, 524.8 s: `test_r1_r2_...` 5.56 ms) and the count step with it, the expected result under the rule. ctest 187, smoke, quickstart on the C++ host, 31 of 31 scenario runs, protocol 334, persona 99, integration 72 and 72, cross-package 18 pass 0 warnings 0 failed, **differential 82 of 82 agree**, brain lost max **990.0 ms** standing, **969.5 ms** arcs and spins, **1,283.3 ms** tall (each under 1,400 ms) |
| 7 finish | budgets "RESULT: PASS"; the four backups removed |

The failed test alone 5 times with the guide's command right after (load 0.3): **1 of 5 passed** (6.66 to 7.70 ms when
missing; `logs/timing_alone.log`). The same test on a copy of the official revision B brain, whose timed code
(`app/hold.py`, `app/stop_words.py`) is byte for byte the same: 3 of 5 (`logs/timing_alone_revb.log`); then 5 runs
each, B and C taking turns: B 3 of 5, C 1 of 5 (`logs/timing_interleaved.log`). So B also misses (6.9 to 7.4 ms), as
the guide says. In this session C passed less often (2 of 10 against 6 of 10); that belongs to the owners' open item
(where the 5 ms is measured), not to a limit change. No limit widened.

Other checks: after the guide the landed `protocol/`, `firmware/` and `brain/` equal the fixer's private copy, and
`persona/` differs only in the official round 4 audit notes (`logs/landed_vs_private.log`). Against the round 4.1
re-check's landed tree: `protocol/limits.json`, `vectors.json`, `messages.json`, `design/spec.json`,
`brain/risha_brain/data/`, `firmware/` and `integration/` identical; the generated `limits.h`, `msgs.h`, `msgs.cpp`
and `vectors.inc` equal the fixer's builds. Test hygiene against the bundles before this round
(`install-mind/close5/apply_before`): `brain.diff` `03c9fa3a...` to `649aa199...` changes only `README.md`,
`VERIFICATION.md`, `app/memory.py`, `policy.py` and `tests/test_revc_privacy.py` (2 tests added, none removed; the
M301 rewrite test now lets the undo copy's rename through and keeps every assertion; skip and xfail counts the same);
`persona.diff` changes one record line (r7b MANIFEST, `memory.py` `ead606af...` to `b4ba14b2...`, the landed file);
`mutations.py` only adds M105 to M111; firmware, protocol and integration diffs unchanged. No limit, speed, time
budget or movement rule changed.

### New findings

| Id | Severity | Finding | Evidence | Recommended fix |
|---|---|---|---|---|
| M601 | nit | A write error without a restart (disk full) in the middle of a guest's note leaves the temp file `.people.md.tmp<pid>` with the old notes and the start of hers ("- 12 Elm Street is where "). Her `forget_me` neither finds nor deletes it. It goes at the next write of that file, at a daily tidy once it is 60 s old, or at the next start. It is never said. Before round 5 the same error left the piece in `people.md` itself, readable. | `tools/nospace_probe.py`, `logs/nospace_probe_round5.log` | `_atomic_write` deletes its temp file when the write fails (try, unlink, raise). Test: an OSError in the temp write leaves no temp |
| M602 | minor, not from this round (rule T1b, rounds 4 and 4.1) | An owner's note saved by an editor in Latin-1 (for example "café" as one byte) does not decode, so the tidy at start deletes it for good, with no undo copy. The memory README invites edits "with any text editor". A UTF-16 file loses its first line and its notes can no longer be found. The round 4.1 brain does the same. It needs a non-UTF-8 editor setting, so it is not normal use on the robot's own system. | `tools/latin1_probe.py`: `- Sam likes caf\xe9 au lait` gone from every file of the folder, `{'lines': 1}`; same on round 4.1 (`logs/latin1_probe_round*.log`); UTF-16 case in `logs/good_note_probe_round5.log` | Say "save as UTF-8" in `persona/memory/README.md`, and keep a whole undecodable line in the undo copies with an owner notice instead of deleting it |
| M603 | nit | Integration `REGENERATE.md` step 4 points twice to `../../LANDING-MIND.md` (two older mentions do the same). From `apply/integration/` that is `design/rev-c/LANDING-MIND.md`, which does not exist; the guide is `apply/LANDING-MIND.md`. Its figures heading still says "the newest, CHECK-MIND round 4 ... with the brain count of round 4.1" above a table that now shows round 5's 1370. | `grep -n "LANDING-MIND" apply/integration/REGENERATE.md`: lines 4, 73, 76, 106 | `../LANDING-MIND.md`; heading "with the brain count of round 5" |

### Verdict

**Ready.** The mind bundles can be applied as they are. M501 is fixed at its cause: no byte-level cut leaves a piece
of a guest's note after a restart, and no line-end case loses a good note. The owner-notices and residual decisions are
right. M502 holds (Z07, Z09 caught; 16 of 16 of my mutations caught). M503 and the protocol guide say what really
happens. The guide ran on a fresh copy of the official tree with every expected result, the named 5 ms test being the
only miss, as its rule says. The new findings are one minor that predates this round (M602) and two nits (M601, M603).

## Response to the re-check, last round (2026-12-17, install-mind, closing stage 2, last round)

Fixes for "Re-check, last round" (M601, M602, M603). Private copy `scratchpad/revc/install-mind/robot` (base
`install-mind/base/robot`), work files `install-mind/close6/`. Progress: `design/rev-c/PROGRESS-close5-fix-mind.md`
(this file was `6bd5277c4f113e22...`, 1,529 lines, before this section). Candidate first: `design/rev-c/spec.json` sha256
`9c21c9eb...` (labelled "C": `7c9fa276...`), unchanged, so nothing stamped with it is re-run. Nothing in the official
package folders was changed; no paid model call (the two paid checks of the guide were not run); nothing run on
hardware. No limit, speed, time budget or way of moving changed; the brain-lost sit, the edge reflex, the emergency stop
and round 4's stop design keep every test they had (no test removed, skipped or weakened; no file under `protocol/`,
`firmware/`, `integration/` or `design/` changed in this round).

### For the founder

The owner may edit the robot's notes with any text editor. If that editor saved a note in an old Western text format
(so "café" keeps its accent as one byte), the robot could not read that line and deleted it for good when it started.
Now the robot moves such a line to the undo copy of the day, where it stays readable for at least 7 days, and leaves the
owner a notice that names the file but never the note's words. The memory guide now says to save the notes as UTF-8. A
piece of a note cut off by a power cut is still deleted, so a guest's "forget me" still leaves nothing of her behind.
One very narrow case stays as before: an owner's note in that old format whose only accented letter is the very last
letter of the file, with no line end after it, looks exactly like a power-cut piece and is still deleted. The small
disk-full leftover (M601) was not changed: this round fixes small findings only when they are text or a missing test,
and that one needs a code change; the fix is written down for the next round. A wrong path and a heading in the
integration guide are corrected. The landing guide was followed again on a fresh copy: every step gave its expected result and the whole-robot run ended ALL PASSED: 1,377 brain tests, 82 of 82 controller comparisons agree, and losing the brain still sat the robot within 1,284 ms at most (limit 1,400 ms). Nothing that moves the robot changed. Cost USD 0,
about 2 hours of computer time.

### The findings, one by one

| Id | Done | Command and result that show it |
|---|---|---|
| M602 (minor) | **Fixed at the cause.** Rule T1b treated every line that does not decode as power-cut debris. A power cut only shortens whole UTF-8, so a tear ends inside its last letter. `policy.foreign_lines` now tells the two apart: a line that ends inside a letter is a tear when a UTF-8 letter comes before the cut (a Latin-1 line never holds one) or when it is the file's last line without a line end (where a cut stops an append; counted as foreign when the file holds another foreign line); every other line that does not decode is foreign. Before the tidy's rewrite (`scrub_unreadable_lines(path, set_aside=...)`), and before `forget`'s and a delivery's own rewrite (`MemoryBook._set_aside`), foreign lines are appended to today's undo copy, escaped (`caf\xe9`: the copy decodes and the bytes can be read back), and the app writes an owner notice (`memory_not_utf8`: file and count, never the words). In the undo copies a bad line is only removed, as before. Torn lines still simply go (M401). `persona/memory/README.md` now says "Save them as UTF-8" and what happens otherwise (persona bundle) | 7 new tests in `tests/test_revc_privacy.py` (`test_m602_*`; the re-check's Latin-1 lines, a Latin-1 line ending on its accent, UTF-16, forget and delivery, a failed undo write, a bad line in an undo copy, the app's notice, both kinds of tear). This round's mutations: 14 of 14 caught (`apply/brain/logs/closelast_r6fix_mutations.log`); bundle M112 to M125. The re-check's `latin1_probe.py` on the new brain: "'Sam' anywhere under the memory folder: ['.forgotten/2026-12-17.md']" (before: `[]`). `kept_probe.py` (10 cases): every owner case kept, every tear gone (`apply/brain/logs/closelast_kept_probe.log`). The re-check's `cut_probe.py` (every byte of every write of a guest's note): "cases 1412, cut 1412, failed 0", as on round 5 (`apply/brain/logs/closelast_cut_probe.log`) |
| M601 (nit) | **Not changed (deferred).** The round's rule fixes a nit only when it is a text correction or a missing test that needs no other change; this one needs a code change. The recommended fix stands for the next round: `policy._atomic_write` deletes its temp file when the write fails (try, unlink, raise), with a test that an `OSError` in the temp write leaves no temp file. What it would re-make: `brain.diff` (`risha_brain/policy.py`, `tests/test_revc_privacy.py`, README and VERIFICATION counts), `apply/brain/mutations.py`, brain `REGENERATE.md` figures, the brain count in `LANDING-MIND.md` steps 4 and 6, integration `REGENERATE.md`, `LANDING.md` and the docs bundle's count. `policy.py` is not in the persona's r7b record; the spec is not touched | brain REPORT, "Closing stage 2, last round" |
| M603 (nit) | **Text fixed.** `apply/integration/REGENERATE.md`: the four `../../LANDING-MIND.md` became `../LANDING-MIND.md` (lines 4, 73, 76, 106; `ls apply/LANDING-MIND.md` exists); the figures heading now reads "with the brain count of the last round of stage 2" above a table that shows 1377 (1370 before) | `grep -n LANDING-MIND apply/integration/REGENERATE.md`: 4 lines, all `../LANDING-MIND.md` |

### One thing this round found in its own work

The first run of every bundle mutation gave 122 of 125: round 4's M74, M77 and M78 (the `forget` and delivery
rewrites) were no longer caught, because the first version of the fix let `forget` and `take_messages` rewrite the file
through the scrub before their own rewrite, so the round 4 tests met the scrub's rename and read an already clean file.
Fixed at the cause: before their own rewrite they now only copy the foreign lines aside (no second rewrite). Then 17 of
17 (M74, M77, M78, M112 to M125) and every entry: **125 of 125**. The checker's `good_note_probe.py` also showed that the
first rule (only "unexpected end of data" counts as a tear) still deleted the re-check's own case `- Sam likes caf\xe9`
followed by another line; the rule was refined (a UTF-8 letter before the cut, or the last line without a line end).

### What I ran

| Check | Command | Result |
|---|---|---|
| brain suite, private copy | `nice -n 19 python3 -m pytest -q -p no:cacheprovider tests` | final code: **1377 passed** in 527.5 s, exit 0 (1370 before; +7 tests). Five earlier full runs (the fix before the `_set_aside` change): 1 failed (r1_r2 7.90 ms), 2 failed (w3 6.00, r1_r2 5.44 ms), 1 failed (w3 5.92 ms), 2 failed (n1 5.31, w3 5.0005 ms), then 1377 passed: every failure one of the named 5 ms tests. Each failed one alone 5 times: r1_r2 5 of 5, then 4 of 5; w3 5 of 5, 2 of 5, 4 of 5; n1 4 of 5 (`apply/brain/logs/closelast_timing_alone.log`). The timed code (`app/stop_words.py`, `app/hold.py`) is not touched by this round |
| brain counts in README, VERIFICATION | `scripts/doc_counts.py --log <final run> --check` | exit 0 |
| brain bundle mutations, all | `python3 design/rev-c/apply/brain/mutations.py <copy>/brain` | **125 of 125 caught** (first run 122 of 125, above) |
| this round's mutation tool | `close6/tools/r6fix_mut.py` (privacy file, 55 tests each) | **14 of 14 caught** (S01 to S14 = M112 to M125) |
| test hygiene | `apply/brain/test_inventory.py` on `test_revc_privacy.py` before and after | 47 unchanged, 0 rewritten, 7 new, 0 gone; skip and xfail counts the same |
| persona | `validate_expressions.py`, `check_skills.py`, `run_r7b.py --check`, pytest | RESULT: PASS three times; "r7b freeze: 1 scenario file OK"; `test_review_fixes.py` 22 passed; **99 passed**. heldout_r7 and heldout_r8 byte for byte the official ones |
| bundles reproduce the private copy | apply each new diff to the base (after the earlier steps), `diff -r` | brain, persona: no difference |
| the guide on a fresh copy | every ```sh block of `LANDING-MIND.md` above the paid checks, in order (blocks unchanged since round 4.1) | blocks 0 to 7 every expected result: nothing printed at step 0; 229807 bytes, 129 steps, budgets PASS, spec `7c9fa276...`; protocol 13 files, `9dc2e59b...`, `75e0e796...`, 334 passed; firmware 36 files, build ok, ctest 187 of 187, host smoke passed, 93 of 93 scenario runs; brain 2, 3, 51 files, **1377 passed** (516.5 s), doc_counts exit 0, quickstart; persona 18 files, nothing left over, PASS x3, 99 passed; integration 20 files, collision_free matches, `run_all.sh` **ALL PASSED** (ctest 187, smoke, quickstart, 31 of 31 scenarios, protocol 334, persona 99, brain 1377 (512.6 s) and its count step, integration 72 and 72, cross-package 18/0/0, **differential 82 of 82**, brain lost max 990.1 / 973.8 / 1,283.4 ms, budget 1,400); step 7 budgets PASS, backups removed. Fresh copy = private copy in protocol, firmware, brain, persona, integration; in `design/` only the step 0 backups and `budgets.py` with its report (`apply/integration/logs/closelast_fresh_*.log`) |

### Bundles re-made

| Bundle | New diff (sha256, bytes, files) | Previous | Also changed |
|---|---|---|---|
| brain | `3b852c28...`, 450,043, 51 | `649aa199...`, 434,247, 51 | REGENERATE (newest figures: 1377, 125 of 125), REPORT section "Closing stage 2, last round", `mutations.py` (M112 to M125), logs `closelast_*` |
| persona | `230713a8...`, 70,231, 18 (`persona_full_vs_base.diff` `d4ee8ccf...`, 76,799, 21) | `ec7122af...`, 69,445 (`72242241...`, 76,013) | `memory/README.md` (UTF-8), r7b record line `app/memory.py` `b4ba14b2...` -> `9feb22fd...`; REGENERATE, REPORT (record row, landing table entry, "Files in this bundle", section "Closing stage 2, last round"), logs |
| integration | unchanged `19277d19...`, 20 files | | REGENERATE (M603 paths and heading; brain 1377), REPORT section "Closing stage 2, last round", fresh landing logs `closelast_*` |
| protocol, firmware | unchanged `8ba071ea...`, `48755390...` | | nothing |
| `LANDING-MIND.md` | founder paragraph, list of re-made bundles, step 4 (1377), step 6 (1377), proof section for the last round | | |

### Not done

- M601 deferred, as above. No paid model step; nothing on hardware.
- Two narrow cases stay (stated in the brain REPORT): an owner's non-UTF-8 file whose only non-UTF-8 letter is the very
  last letter of its last line, saved without a line end, looks exactly like a revision B power-cut tear and is deleted
  as before; a revision B tear glued to the next note (revision B did not end a torn line) is now kept in the undo copy
  with that next note for the undo days (before: both deleted for good). The round 5 brain and later cannot tear a line.
- Texts outside this lane quote the old figures and must now follow (not mine to edit in this task): `apply/LANDING.md`
  (brain 1370 -> 1377, `brain.diff` `649aa199...` -> `3b852c28...`, `persona.diff` `ec7122af...` -> `230713a8...`) and the
  docs bundle's `STATUS.md` brain count.

### Verdict asked for

M602 is fixed at its cause with 7 tests and 14 mutations caught; M603 is text, corrected; M601 is deferred under the
round's rule with its fix written down. Ready for the founder's decision.

## Re-check of the last fix round (2026-12-17, close5-recheck2-mind)

Second independent re-check of "Response to the re-check, last round", limited to what that round touched (M602, M603,
and M601's deferral). I wrote none of it. Private copy `scratchpad/revc/close5-recheck2-mind` (`tools/`: the landing
script made from the guide, my probe and planted changes; `logs/`); progress file
`design/rev-c/PROGRESS-close5-recheck2-mind.md`. This file was `35937456...`, 1,611 lines, before this section.
`design/rev-c/spec.json` `9c21c9eb...` before and after (`7c9fa276...` labelled "C" in the landed copy). No file in an
official package folder was written. No paid model call; nothing run on hardware. Cost USD 0, about 25 minutes of
computer time.

### For the founder

The memory fix works. I saved owner notes the way an old text editor would (Latin-1, Windows quotes, UTF-16) and
started the robot's tidy-up. Before the fix every such note was deleted for good. Now each one is moved to the undo
folder for the day, can be read back byte for byte, and the owner gets a notice that names the file but never the
words. A guest's note cut by a power cut is still deleted completely (1,412 cut points, 0 failures). I broke the fix on
purpose 10 different ways; a test failed every time. The fresh install of the changed bundles passed every step it
touches: 1,377 brain tests passed (none failed, not even the known speed tests this time) and 99 persona tests.
Nothing that moves the robot changed.

One thing is left, and it is paperwork, not the robot: the main landing guide (`LANDING.md`) and the documents
bundle still carry the brain numbers from before this round. Because of that, the documents check at the very end of
a full install would now report one failure (it reads 1,370 brain tests in the status page, while the brain's own
record says 1,377). It needs a text update by the guide and documents engineers, about 15 minutes of work. Verdict:
**ready after that fix** (M701).

### The fixer's items, one by one

| Item | Verdict | What I ran and saw |
|---|---|---|
| M602 (owner line in another text format deleted) | **Fixed** | Code read (`logs/code_change.diff`: `policy.foreign_lines`, `is_torn_line`, `scrub_unreadable_lines(set_aside=)`, `MemoryBook._scrub`, `_set_aside`, `_keep`; `session` wires `memory.notify` to the owner notice). My own probe `tools/m602_probe.py` goes through the app's tidy (`RishaApp._memory_tidy`, the one run at start and daily): Latin-1 line in the middle, Latin-1 line ending on its accent (not last), Windows-1252 quotes: each kept in `.forgotten/2026-12-17.md`, one `memory_not_utf8` notice without the note's words, the escaped line decodes back to the exact bytes (`logs/m602_probe_new.log`). Same probe on the round 5 brain: every one of these lines gone, no notice (`logs/m602_probe_round5.log`). The first checker's `latin1_probe.py`: "'Sam' anywhere under the memory folder: ['.forgotten/2026-12-17.md']". `cut_probe.py` on the new brain: **cases 1412, cut 1412, failed 0**. `persona/memory/README.md` line 51 (landed) says "Save them as UTF-8" and states 7 days, the same as `forget_undo_days` 7 |
| M602, the residual cases | **As stated** | A single Latin-1 last line without a line end that ends on its accent ("- tea with Jos\xe9") is still deleted on both brains (my probe, last case); a UTF-16 file: its first line (byte order mark) goes to the undo copy with a notice, the other lines stay in the file (they decode, with zero bytes between letters) and recall cannot find them, so nothing is lost and the notice asks for UTF-8. Both match the fixer's text. A revision B tear glued to the next note is now kept in the undo copy for 7 days; a guest's `forget_me` also keeps her notes there for 7 days by design (Q13), so this does not weaken her forget |
| M603 (integration guide paths) | **Fixed** | `grep -n LANDING-MIND apply/integration/REGENERATE.md`: lines 4, 73, 76, 108, all `../LANDING-MIND.md`, which from `apply/integration/` is `apply/LANDING-MIND.md` (exists); `design/rev-c/LANDING-MIND.md` does not exist and is no longer named. The heading says "with the brain count of the last round of stage 2" above `1377 passed`, which is what my run gave. `integration.diff` still `19277d19...` |
| M601 (disk-full temp file) | **Deferral accepted** | Not a loss of data and the fix needs code; the planned fix and the list of what it re-makes are written down in the response section. Not re-tested |

### Planted changes (removing the fix)

`tools/mut.py` on the landed brain, one at a time, each run against `tests/test_revc_privacy.py` (baseline 55 passed),
then restored; after the run the brain equals a tar taken before it (`logs/mutations.log`).

| Id | Change | Caught by |
|---|---|---|
| X1 | the tidy no longer sets foreign lines aside | `test_m602_a_note_saved_in_another_text_format_is_kept_in_the_undo_copy_and_the_owner_is_told` |
| X2 | `forget` no longer sets them aside | `test_m602_forget_and_a_delivery_keep_a_line_in_another_text_format_too` |
| X3 | a delivery no longer sets them aside | `test_m602_forget_and_a_delivery_keep_a_line_in_another_text_format_too` |
| X4 | the app no longer wires the owner notice | `test_m602_the_app_tells_the_owner_when_it_keeps_a_line_in_another_text_format` |
| X5 | `foreign_lines` returns nothing (the old rule T1b) | `test_m602_a_note_saved_in_another_text_format_...` |
| X6 | the file rewritten before the undo copy is written | `test_m602_a_line_is_never_lost_when_its_undo_copy_cannot_be_written` |
| X7 | the undo copy written raw (Latin-1), not escaped | `test_m602_a_note_saved_in_another_text_format_...` |
| X8 | every bad line counted as foreign (power-cut tears kept too) | `test_m602_a_guests_note_torn_by_a_power_cut_is_not_kept_in_the_undo_copy` |
| X9 | lines in the undo copies set aside again, with a notice | `test_m602_a_bad_line_in_an_undo_copy_goes_without_a_notice` |
| X10 | the notice carries the note's words | `test_m602_a_note_saved_in_another_text_format_...` |

**10 of 10 caught.** The whole fix removed at once (round 5 `policy.py`, `memory.py`, `session.py` in the new brain):
5 of the 7 new tests fail; the other two are guards that the old code also passes (a torn note is not kept; an undo
copy's bad line goes quietly), as intended (`logs/whole_fix_removed.log`).

Test hygiene: against the round 5 brain only `README.md`, `VERIFICATION.md`, `policy.py`, `app/memory.py`,
`app/session.py` and `tests/test_revc_privacy.py` differ (besides the generated `expressions.json`); in the test file no
line is removed (47 tests unchanged, 7 added); no other test file changed; skip and xfail mentions the same in every
test file. `persona.diff` changes only the r7b record line of `app/memory.py` (`b4ba14b2...` to `9feb22fd...`, which is
the landed file's sha256) and the README paragraph. No limit, speed, time budget or movement rule changed.

### The changed bundles on a fresh copy of the base

Copy: `tar` of today's official `robot/` without caches and without `persona/evals/heldout_r9`. Every ```sh block of
`LANDING-MIND.md` above the paid checks, taken from the file by a script (`tools/make_landing.py`, `tools/landing.sh`),
run in order, unchanged except `W` and the official tree's path; the firmware build and scenario runs (block 4's build,
block 5) and `run_all.sh` were left out, because the firmware and integration diffs did not change this round (their
patches were applied). Log `logs/landing.log`; load 0.0 to 1.0.

| Step | Result |
|---|---|
| 0 base checks | only the two named persona files |
| 1 design | "229807 bytes, 129 steps"; budgets "RESULT: PASS (no failures; 5 warnings ...)"; spec `7c9fa276...` |
| 2 protocol | 13 files; `9dc2e59b...`, `75e0e796...`; three checks up to date; selftest ok; 334 passed |
| 3 firmware | 36 files patched (not built: unchanged bundle) |
| 4 brain | 2, 3, 51 files; STOP_DESIGN patched; 13 expressions, matches; **1377 passed in 514.96 s**, 0 failed (no speed test missed in this run); `doc_counts` printed nothing, exit 0; quickstart "stood, glided, refused to drive in tall, sat" |
| 5 persona | 18 files; nothing left over; RESULT: PASS three times; **99 passed** |
| 6 integration | 20 files; collision_free matches (`run_all.sh` not run) |
| 7 finish | budgets "RESULT: PASS"; the four backups removed |

### New findings

| Id | Severity | Finding | Evidence | Recommended fix |
|---|---|---|---|---|
| M701 | minor (texts only; nothing on the robot) | The brain and persona bundles were re-made after the body side's last texts, and those texts were not brought along. `apply/LANDING.md` step 4 still expects "1370 passed", its bundle table still gives `brain.diff` `649aa199`, 434,247 bytes and `persona.diff` `ec7122af`, 69,445 bytes (now `3b852c28`, 450,043 and `230713a8`, 70,231), and "What this proof changed" names 1370. The docs bundle's `STATUS.md` says "revision C, 1370 tests passed" while the landed `brain/VERIFICATION.md` says 1377, so `check_docs.py` at LANDING step 11 (and step 12) now fails on that line instead of the "RESULT: PASS" the guide promises (`test_check_docs.py`'s clean-copy test reads the same line; I did not run it). The fixer named this in "Not done". | `grep -n "1370\|649aa199\|ec7122af" apply/LANDING.md`: lines 72, 332, 333, 342. `docs.diff` (`31e37215...`) applied to my landed copy: `check_docs.py` prints "FAIL measured figure: STATUS.md: 'revision C, 1370 tests passed': brain test count (brain/VERIFICATION.md) is 1377" (`logs/check_docs_on_mind_landing.log`; the other FAIL lines there come from the cad and sim bundles I did not apply) | Docs bundle: STATUS.md 1377, `test_check_docs.py` D7's planted value, REGENERATE/REPORT; then `LANDING.md` step 4 count, bundle table (brain and persona hashes and bytes), the docs bundle's new hash; a dated note. No code and no spec change |

### Verdict

**Ready after fixes.** M602 is fixed at its cause and holds against my own probe through the app, the first checker's
probes and 10 of 10 planted changes; its residual cases are what the fixer wrote. M603 is fixed. M601's deferral is
right. The changed bundles land on a fresh copy of the base with every expected result (brain 1377, persona 99). What is
left is M701 only: bring `LANDING.md` and the docs bundle's `STATUS.md` to the brain count 1377 and the new brain and
persona hashes, so that the documents check passes again at the end of a full install.

## M701 after the seal

2026-12-17, 23:50 UTC (seal-recheck lane, independent; I wrote none of the seal). **M701 is closed: yes.** On a fresh copy of the
official tree with all ten bundles, following `LANDING.md` from step 0 to step 13, the brain step gave 1 failed, 1376 passed (the
named 5 ms test `test_r1_r2_...`, 5.10 ms; 4 of 5 alone), `run_all.sh` ended ALL PASSED with brain 1377 passed, and the documents
check at steps 11 and 12 printed `RESULT: PASS` with `test_check_docs.py` 68 passed. `LANDING.md` step 4 says 1377, its bundle table
names brain `3b852c28` (450,043 bytes), persona `230713a8` (70,231 bytes) and docs `3cff3594`, all true now. With STATUS.md's brain
line put back to 1370, or with the earlier bundle `31e37215` (rebuilt from the seal's change log), `check_docs.py` fails on exactly
that one line. Evidence and the full run: `CHECK-BODY.md`, section "Re-check of the seal"; logs in `scratchpad/revc/seal-recheck/logs`.
