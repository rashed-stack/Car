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
