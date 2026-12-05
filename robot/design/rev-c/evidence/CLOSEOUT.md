# Revision C close-out: response to the re-audit (R1 to R5)

Date: 2026-12-05. Lane: close-out. Work copy: a private scratch copy of `robot/sim` and `robot/design`; only `design/rev-c` was written in the repository. Logs, traces, tools and result files are in `evidence/closeout/` (about 0.75 MB).

## In plain words

- The install guide told the firmware team to turn on slope mode after 0.2 s of tilt. The design says the first tilt reading. Both places now say the first reading. A search of every candidate text file found the other out-of-date safety numbers and rules; they are fixed or marked as history (list below).
- The simulation's "this result is out of date" stamp now covers every spec value the simulation actually reads. It was measured by tracing the reads, not guessed. Figures the spec copies from simulation runs are now checked against the results automatically (143 checks, was 70).
- The chest-speaker line in the master document named the old 40 mm speaker. It now names the 36 mm one. A new check fails if it drifts again, and a new script lists any other old figures.
- On a desk sloping 7 degrees toward an edge, the tall-to-sitting move leaves the robot 7.8 mm from the edge (8.9 mm on a level desk). It stays on the desk. The spec and the founder page now say so.
- The install guide's simulation step now applies cleanly, with no questions from the patch tool.
- Cost: no new parts and no money. The next engineer must run the full simulation once (about 1.5 minutes more than before), because the wider stamp makes every old result out of date.

## Spec patch chain (after this lane)

| Step | Command | Result |
|---|---|---|
| Rebuild | `tools/apply_patch.py` official -> `merge/revc.patch.json` (194) -> `proposals/reconcile.patch.json` (37) -> `auditfix.patch.json` (28) -> `closeout.patch.json` (5) | `cmp` with `spec.json`: identical. sha256 `fbaae90da274bbf5fbbc9b88835340a9acbfc05a107c7cef56080c190874249a` |
| Master | `tools/merge_master.py spec.json <tmp> --report ...` | rc 0; identical to `MASTER_SPEC.md` |
| Budgets | `python3 budgets.py` (rev-c copy) | **PASS**, 0 FAIL, 4 warnings (same as before), 399 lines with PASS; same as `budgets-report.txt` (`evidence/closeout/logs/final_budgets.txt`) |
| Changed places | `tools/changed_paths.py ../spec.json spec.json ... closeout.patch.json` | 215 paths (166 changed, 48 added, 1 unchanged in the end), 408 leaves, 0 not covered; identical to `changed_paths.json` |

`proposals/closeout.patch.json` (built by `tools/build_closeout_patch.py`), 5 operations:

1. set `safety_limits.cliff.bench_confirmation`: margins 15.4 / 11.9 / 17.5 / 15.2 mm (forward, single fault, reversing, turning), from the audit-fix results quoted in `edge_stop_margin_mm` (R1).
2. add `stability.pose_change_edge_mm.closest_with_hold_mm` (R4, table below).
3. set `stability.pose_change_edge_mm.basis`: adds the slope runs (R4).
4. set `stability.edge_outside_rating_mm.basis`: says nothing checks these attack figures automatically and how to re-run them (R2).
5. add `stability.knock_stiffer_tip_N_basis` (same, for the stiffer-tip knock figures) (R2).

## R1: slope-mode rule and other out-of-date rules

The true rule (spec `safety_limits.wheels.slope_mode`): on at the first reading of 2.0 deg (`persistence_ms` 0); off below 1.5 deg held for 500 ms; 200 ms settle at start-up only.

Search: `evidence/closeout/tools/stale_rules_search.py`, plus a wider `grep` after the first pattern missed a table row in DYN.md. Scope: every text file of the candidate (APPLY, CHANGES, FOUNDER page, DYN/MECH/RECONCILE notes, master_spec edit lists, patch texts, MASTER_SPEC, spec strings, budgets texts); evidence logs were excluded as the task asked. Output: `evidence/closeout/logs/stale_rules_before.txt`.

Every place found:

| Place | Stale item | Action |
|---|---|---|
| `APPLY.md` step 5 | "slope mode ... 2.0 deg / 200 ms on" | **fixed** (first reading, `persistence_ms` 0; 1.5 deg / 500 ms off; 200 ms start settle; "do not add a 200 ms delay") |
| `CHANGES.md` protocol ripple row | `wheels.slope_mode` 2.0 / 1.5 deg, 200 / 500 ms | **fixed** |
| `CHANGES.md` firmware ripple row | old slope entry, wheel hold not named | **fixed** |
| `CHANGES.md` C-23, C-24, C-29 | margins 17.9 / 15.5 / 12.7 / 14.8 from before C-70 | **annotated** with the current figures (pointer to C-70) |
| `proposals/DYN.md` slope-mode row (line 59) and header | 200 ms entry | **annotated** "superseded by C-63"; header note |
| spec `safety_limits.cliff.bench_confirmation` | margins 15.5 / 12.7 / 14.8 | **fixed** (patch op 1: 15.4 / 11.9 / 17.5 / 15.2) |
| `MASTER_SPEC.md` safety table | no parked edge trip (A10), no desk rating (A9), knock row without the bench gate (A11) | **fixed** through `tools/merge_master.py`; budgets check K-14 |
| `MASTER_SPEC.md` revision C block | desk edge bullet without the desk assumption; knock bullet without the gate | **fixed** through `merge_master.py` |
| `FOUNDER_DECISIONS_REVC.md` A-1 | "rolled a wheel up to 14 mm" (the spec's without-hold figures are 11.05 mm stand->sit, 26.28 mm tall->sit) | **fixed**: "about 11 mm (26 mm when sitting straight from tall)" |
| patch `old` / `why` fields, `AUDIT.md`, earlier evidence, `*before-reconcile*` files, `merge/master_spec_edits.md`, prove-sim and audit-fix SIM_REPORT values | old figures that were true at their time | **left as history** |
| `proposals-mind/ctrl_master_spec_edits.md` item 5, `mind.patch.json`, `ctrl.patch.json` | use the old cliff action "Brake at 2 m/s2, back off up to 20 mm, sit" as `old`; the replacement drops "with the wheels held" | **not edited** (another team's proposals). Whoever merges them: their `old` no longer matches the candidate, so those ops are refused; rewrite them against the current row and keep "with the wheels held" |

## R2: simulation stamp made systematic

Method (`evidence/closeout/tools/spec_trace.py`, `stamp_coverage.py`, `trace_chain.sh`): `json.load`/`json.loads` were wrapped so that the spec (found by its top-level keys) is returned as tracing dict/list objects that record every path read; reads made by `spec_stamp` itself are not counted. Traced runs, all in quick mode (`RISHA_SIM_QUICK=1`): `gen_mjcf` (0 s), `exp_glide` (586 s), `exp_wade` (6 s), `exp_revc` (260 s). `revc_claims`, `derive_dyn` and `make_report` cannot run on quick results (quick mode skips `depth_rule` and the info cases, a design limit that was there before), so they were traced on the re-audit's full results instead. Seven trace files: `evidence/closeout/trace/`.

| Measure | Old stamp | New stamp |
|---|---|---|
| Spec reads by the simulation not covered by the stamp | 129 (`coverage_sims_before.txt`) | 76, each explained (`coverage_all_after.txt`, `coverage_verdict.txt`: 1601 stamped reads, 76 explained, 0 unexplained, 1 excluded) |

Added to `STAMP_PATHS`: `torque_checks` (whole: model tyre friction, step table, budgets figures), `centre_of_mass_mm`, `controls_and_ports`, `landmarks`, `frame.keel_plane_z_mm`, `stability.brake_decel_m_s2`, `pitch_over_limit_m_s2`, `stand_pitch_deg`, `tall_pitch_deg`, the three `side_tip_*` figures, `rise_at_collar_mm`, `stop_distance_mm`, `tail_swing_speed_m_s_at_yaw_cap`, `safety_limits.battery`, `safety_limits.brain_heartbeat.sit_budget_ms`, `contact_forces_N`.

Excluded (`STAMP_EXCLUDE`, these are outputs the simulation writes back): `torque_checks.hips.dynamic_simulated`, `contact_forces_N[*].simulated_N`.

Read but not inputs (`STAMP_NOT_READ_AS_INPUT`, with the reason in the code): `revision` (label only), `colours` (render colour), `slope.first_failure_by_friction_deg`, `stability.brake_margin`, `pitch_over_step_m_s2`, `tail_swing_simulated_mm`, `edge_stop_margin_mm`, `sensor_lead_mm`, `pose_change_edge_mm`, `slope_entry_edge_mm`. These are quoted results, read only to compare against new results; they are checked by `revc_claims` instead.

Quoted figures now checked (`revc_claims.py`, 143 rows, was 70): pose-change leftovers with and without the hold, the new level and slope leftovers, slope entry by slope with its run count, falls and brake margin before the first reading, the pitch-over step, the brake margin by slope, tail swing by case, yaw caps and run count, the placed and back-off changes, knock forces by surface, and the rule echoes. New tolerance kinds: "toward" (quoted may be at most 0.5 mm above the result and 0.05 mm below) and "count" (must be equal). `_get` now matches the longest key, so keys with dots (for example "6.9") work.

Still not checked automatically (said so in the spec bases, patch ops 4 and 5): `edge_outside_rating_mm` and the stiffer-tip knock figures, which come from the auditors' attack scripts; re-run `auditfix_attack.py`. Hole: `torque_checks.hips.dynamic_simulated` is excluded from the stamp and no claim row compares it.

Unit tests (`sim/tests/test_stamp.py`, in `closeout_sim.diff`):

| Test | With the audit-fix `simlib.py` | With the close-out `simlib.py` |
|---|---|---|
| stamp changes with `stability.brake_decel_m_s2` | fail | pass |
| stamp changes with `torque_checks.wheels.assumed_tyre_friction` | fail | pass |
| stamp changes with `safety_limits.battery.rails_off_V` | fail | pass |
| stamp changes with `contact_forces_N[0].lever_mm` (bill-tip lever) | fail | pass |
| stamp ignores the quoted close-out figures | pass | pass |
| stamp ignores every listed non-input | fail (import) | pass |
| Total (`pytest_stamp_units_before.txt` / `pytest_stamp_units.txt`) | 5 failed, 2 passed | 7 passed |

Run A (audit-fix stamp, new claims code, close-out spec, the re-audit's full results): `make_report` rc 0, `revc_claims: 143 rows`, 1 safety row disagreeing and listed with a proposal, 0 unlisted, stamp: 0 of 52 results stale (`runA_make_report.log`). `derive_dyn`: 83 values, 0 differ, 73 new keys. Five mutations of quoted figures, each caught (`make_report` rc 1; `mutations_closeout.txt`): pose-change toward 6.04 -> 1.0 and 4.92 -> 0.5 (the re-audit's r14), slope leftover 7.84 -> 9.0, slope entry 6.9 deg 16.6 -> 18.0, pitch-over step 4.95 -> 5.5. With the spec restored, rc 0.

Run B (new stamp): `make_report` rc 1, 51 of 52 results stale; the stale reasons name the new inputs (brake decel, tyre friction 0.7, rails_off_V 9.6). That is the intended effect: old results must be re-run.

`proposals/closeout_sim.diff` (360 lines, 4 files: `exp_revc.py`, `revc_claims.py`, `simlib.py`, `tests/test_stamp.py`) is applied after `dyn_sim.diff` and `auditfix_sim.diff`; its dry run and apply on a clean official copy give rc 0, and the chain result equals the tested tree (`sim_diff_chain_check.log`).

## R3: speaker line and old figures

- `tools/merge_master.py`: the chest-speaker fallback line is now built from the spec's `audio.fallback` (36 mm driver); the stranded-robot sentence now says 54 mm inboard (spec 53.7, was 55).
- `budgets.py` (rev-c): three new section-7 checks (fallback line equals `audio.fallback`; centre of mass inboard of the wheel line; safety-table rules). On the old MASTER_SPEC: FAIL (`budgets_oldmaster.txt`). On the rebuilt one: PASS.
- `tools/stale_figures.py` (new): 54 queries of revision B figures over the paths in `changed_paths.json`, searched in the non-frozen part of `MASTER_SPEC.md`. Before: 25 hits, 2 real (line 618 "40 mm driver", line 488 "55 mm inboard"). After: 22 hits, all history (dated audit sections) or unrelated numbers (`stale_figures_before.txt`, `stale_figures.txt`).

## R4: slope pose-change case re-run

New job `exp_revc.py pose_change_slope` (quick mode: 6.9 deg only). Full job: slopes 0 / 2 / 5 / 6.9 deg toward the edge, 4 pose changes, both masses, tyre friction 0.3 and 0.5, wheels held, parked 15 mm from the edge: 256 runs, 0 falls, 86 s. The re-audit's own `reaudit_attack.py slope_pose` (unchanged copy, 192 runs, 68 s) gives the same rows (`r4_runs.log`, `json/revc_pose_change_slope.json`, `json/reaudit_attack_slope_pose.json`).

Closest approach to the edge (mm; rule for reversing 10 mm):

| Move | Level (spec, from the full run) | 2 deg | 5 deg | 6.9 deg |
|---|---|---|---|---|
| tall -> sit at 45 deg/s | 8.94 | 8.78 | 8.2 | **7.84** |
| tall -> stand | | 9.9 | 9.31 | 8.94 |
| stand -> sit | | 13.7 | 13.13 | 12.76 |
| sit -> stand | | 14.24 | 13.67 | 13.31 |

Level runs in this job's set-up give 9.14 for tall -> sit; the spec keeps the full-run level figure 8.94 (from the re-audit's result file; checked by the Run A claim rows). Slope makes it about 1.1 mm worse. Written in the spec (patch ops 2 and 3), in `MASTER_SPEC.md` (revision C block leftover sentence), and on the founder page (A-1).

## R5: install guide dry run and code block

- `proposals/dyn_sim.diff` re-made as one `diff -ruN` over the official and dyn trees: 12 files, one section per file (1784 lines, was 1839 with repeated sections). Before: the dry run asked "File to patch:" and skipped hunks (`r5_dry_run_before.log`). After: the dry run prints 12 "checking file" lines and rc 0, then `auditfix_sim.diff` and `closeout_sim.diff` apply with rc 0, and the tree equals the old chain's (`r5_dry_run_after.log`, `sim_diff_chain_check.log`).
- `APPLY.md`: the code block under "To change revision C later" is closed and now lists the audit-fix and close-out patches (28 fence lines, even). Step 6 says what each dry run prints, adds the close-out diff, says every old result is stale and gives the expected figures. Step 3 and the changed-paths command include `closeout.patch.json`.

## Checks run at the end (task step 6)

| Check | Result |
|---|---|
| `budgets.py` | PASS (0 FAIL, 4 warnings) |
| Rebuild (patch chain, merge_master, changed_paths) | all identical |
| Stamp unit tests | 7 passed (`pytest_stamp_units.txt`); final re-run of the close-out tests 6 passed (`final_pytest_stamp_units.txt`) |
| Sim tests, quick mode, on the work tree (`final_pytest_quick.txt`) | 46 passed, 2 failed, 2 xfailed. The 2 failures: `test_results_stamped_with_current_spec` (the results there are the re-audit's full results, stamped by the old stamp; stale by design until the full run) and `test_cliff_claims_cover_every_pose_and_angle` (asserts full-mode grids; fails in quick mode before this lane too) |
| Sim tests on full results (Run B) | 47 passed, 1 failed (`test_results_stamped`, same reason), 2 xfailed |

## Checks changed

All stricter, none loosened: the stamp (K-12), the claim rows (K-13), the budgets prose checks (K-14). The two new tolerance kinds are new rows, not a widening of old ones.

## Not done

- The full simulation (`run_all.sh`) was not run, as the task said. Every result is stale under the new stamp until it is run once from empty results; APPLY step 6 says so and gives the expected figures. "pytest 48 passed, 2 xfailed" after that run is an expectation, not a measurement.
- `revc_claims`, `derive_dyn` and `make_report` cannot run on quick-mode results (`KeyError 'depth_rule'`); this was there before and is not changed.
- `proposals-mind/` was not edited (see R1 table).
- No hardware tests. No CAD or drawing run: no CAD, drawing, protocol, brain, firmware, docs or persona file reads the changed spec paths (grep).
