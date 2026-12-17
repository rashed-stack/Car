# Simulation package: revision C install, prepared (not installed)

## For the founder

- **What this is.** The physics simulation of Risha, brought up to revision C in a private copy. Nothing official was
  changed. A later team can install it in under a second and re-run it in about 2 hours 45 minutes.
- **Result.** The full simulation ran from scratch on revision C and gave exactly the figures the install guide expects.
  Of 159 safety checks, 158 agree with the rules. The one that fails is the known one: backing away from an edge with no path to retrace,
  on a narrow shelf, ends 8.6 mm from the back edge instead of 10 mm. Revision C keeps that move switched off until the
  week-7 edge bench test, as planned.
- **Key safety figures (simulated, not on hardware).** At a desk edge the closest a wheel comes is 15.5 mm driving forward
  (rule 15 mm), 17.5 mm reversing along its own path (rule 10 mm), 15.2 mm turning on the spot (rule 10 mm). Nothing fell
  off the desk in any run. The knock presses with 7.7 N (limit 8 N). Braking would have to be at least 2.14 times harder
  before the robot tips onto its bill (rule: 2 times).
- **Same answer twice.** This run equals the previous team's run on every number (about 43,000 values compared). The model
  is repeatable.
- **One fault found and fixed.** The chart that compares revision B with revision C would have drawn the wrong
  revision B line after the install (it would have looked twice as safe as it really was). The chart now uses the real
  revision B data and refuses the wrong file.
- **Videos.** Seven short clips were made again with revision C behaviour (the six founder-page scenes and the 6 mm
  threshold climb, each with a poster image): the robot drives only standing, at the new speeds, and reverses only back along
  its own path. Each is under 300 KB.
- **Cost.** No money, no parts. The run takes about 2 h 45 min of computer time. Nothing was tested on hardware.

## Detail

### What the bundle holds

| File | What |
|---|---|
| `sim.diff` | One unified diff of `sim/` (18 files, 280,296 bytes, sha256 `fc5b2cf8...`; before the close-body lane 17 files, 244,594 bytes, `249eda4b...`): the five proposal diffs of APPLY step 4 plus this install's changes and the close-body report fix. Text only. |
| `base.sha256` | sha256 of the 92 files of `sim/` in the base copy (`__pycache__` left out). |
| `REGENERATE.md` | How to apply and rebuild, with expected results and run times. |
| `data/edge_sweep_revB.json` | The revision B desk-edge sweep (official `sim/results/edge_sweep.json`, sha256 `0027e16f...`), needed by the comparison plot. |
| `logs/` | Run log (`run_all.txt`, full, 101 KB; `run_all_tail.txt`), report summary, `derived_dyn.json`, `SIM_REPORT.revC.md`, `edge_margins.revC.png`, comparisons, bundle test, scripts. |

### Commands run (all in `scratchpad/revc/install-body/robot`, nice -n 19 for the heavy ones, one at a time)

| Step | Command | Result |
|---|---|---|
| Before | `pytest -q tests` on a copy of the base (revision B) | 35 passed, 5 xfailed (21 s) (`sim_pytest_before.log`) |
| Before | `make_report.py` on the base copy | 67 agree, 1 exceeds, 19 not comparable, 34 disagree; safety 21 listed, 0 unlisted (`sim_make_report_before.log`) |
| 1 | five `patch -p2` of APPLY step 4, dry run of each after the one before | all rc 0; dyn_sim 12 files, auditfix 6, closeout 4, finalfix 1, recheck (G1) 2 (`sim_patch.log`) |
| 2 | copy the final-fix lane's results? | **No.** The tree differs from that lane's in `exp_glide.py` and `report_text.py` (the G1 diff came later), so the full run was made. |
| 3 | `rm -rf results; ./run_all.sh` | rc 0, 9,665 s; 214 / 1 / 25 / 32; safety 1 listed, 0 unlisted; stamp 0 of 52; revc_claims 143 rows; 48 passed, 2 xfailed (`run_all.txt`) |
| 4 | `derive_dyn.py results/derived_dyn.json` | rc 0; 156 values; vs audit-fix lane's 83: 63 same, 20 differ, all knock (7.74 / 8.39 N) |
| 5 | `plot_revc.py` (APPLY as written) | rc 0, but wrong revision B curve (see below) |
| 6 | `cmp_results.py` final-fix results vs this run | 42,892 leaves, 37 differ: 30 run times, 7 G1 texts, 0 numbers (`results_vs_finalfix.txt`) |
| 7 | `plot_revc.py` fixed, without / with the revision B sweep | rc 1 (refuses a revision C file) / rc 0 (`plot_fix.log`) |
| 8 | `media.py glide turn cliff spin_edge reverse_glancing knock threshold`, then `stills` | rc 0, 183 s + 10 s (`media_sim.txt`, `media_stills.txt`) |
| 9 | `make_report.py` and `pytest` after the text changes | rc 0, same counts, stamp 0 of 52; 48 passed, 2 xfailed (`sim_after_final.log`) |
| 10 | `gen_mjcf.py --print-mapping` | rc 0; 62 parts, 2379.0 / 2522.0 g (README table) |
| 11 | `make_sim_bundle.sh`, `sha256sum -c base.sha256` in the official tree | 17 files; 0 lines not OK |
| 12 | `sim_bundle_test.sh`: fresh base, `design.diff`, `sim.diff` | dry run rc 0, apply rc 0, 29 text files equal; with this run's results: make_report rc 0, stamp 0 of 52, pytest 48 passed 2 xfailed, SIM_REPORT identical (`sim_bundle_test.log`) |

### Expected figures of APPLY step 4 against this run

| Figure | APPLY | This run | Difference |
|---|---|---|---|
| Report rows agree / disagree / not comparable / exceeds | 214 / 32 / 25 / 1 | 214 / 32 / 25 / 1 | none |
| Safety rows disagreeing listed / unlisted | 1 (C-22, 8.6 vs 10) / 0 | 1 (8.6 vs 10) / 0 | none |
| Spec stamp | 0 of 52 | 0 of 52 | none |
| revc_claims rows | 143 | 143 | none |
| pytest | 48 passed, 2 xfailed | 48 passed, 2 xfailed | none |
| Models (g) | 2522 / 2379 / 2640 | 2522.0 / 2379.0 / 2639.9999 | none |
| derive_dyn values; vs audit-fix same / differ | 156; 63 / 20 knock | 156; 63 / 20 knock | none |
| Knock held / impact (N) | 7.74 / 8.39 | 7.74 / 8.39 | none |
| Forward, depth rule, depth fault, retrace (mm) | 15.5, 16.2, 12.2, 17.5 | 15.5, 16.2, 12.2, 17.5 | none |
| Arcs (slopes), spin level / slopes (mm) | 17.9 (17.5), 15.2 / 13.0 | 17.9 (17.5), 15.2 / 13.0 | none |
| Brake margin level / 7 deg | 2.48 / 2.14 | 2.48 / 2.139 | none |
| Held slope first failure (deg) | 14.0 / 12.0 / 9.25 | 14.0 / 12.0 / 9.25 | none |
| Pose changes on 6.9 deg (mm); falls | 7.84 / 8.94 / 12.76; none | 7.84 / 8.94 / 12.76; none (272 runs) | none |
| Rising slope (mm) | 16.66 | 16.66 | none |
| G1 grep count; G1 line | 0; line 15 | 0; line 16 | one line lower: this bundle adds an "In short" line above it |
| Run time | 2 h 54 min | 2 h 41 min | machine load only |

### Found in this install

1. **Comparison plot drew the wrong revision B curve** (`plot_revc.py`). After the revision C run, `results/edge_sweep.json`
   holds revision C data (0.15 m/s, six sensors); the plot labelled it "rev B: 0.20 m/s". The final-fix lane's PNG has the
   same fault (identical bytes, md5 `196e8dda...`). Fixed as described in REGENERATE.md section 2; the corrected PNG shows
   revision B falling to 12.5 mm forward and below zero reversing, revision C above every rule line.
2. **Clips used typed revision B speeds** (`media.py`): the desk-edge clip drove at 0.20 m/s and the threshold clip at
   0.20 m/s; revision C allows at most 0.15 (cliff-only) and 0.18 m/s. Both now read the spec. The reverse clip showed free
   reversing, which revision C refuses; it now shows the retrace.
3. **The report's title and first heading said "revision B"** whatever the spec. They now take the revision from the spec.

### Checks loosened

None. No test, case, threshold or tolerance was changed or removed. `plot_revc.py` is now stricter (it refuses a
non-revision-B file as its revision B input).

### Media (in `scratchpad/revc/install-body/media/sim/`, sha256 in `logs/media_sim.sha256`)

| Founder-page scene | File | Bytes | Revision C behaviour shown |
|---|---|---|---|
| Stand and glide | `stand_and_glide.mp4` | 192,822 | stands, glides standing at 0.18 m/s (floor confirmed), stops, sits |
| Turn on the spot | `turn_on_the_spot.mp4` | 260,007 | 360 degrees at 50 deg/s, standing |
| Desk edge stop | `desk_edge_stop.mp4` | 70,420 | standing at 0.15 m/s, stops on the cliff sensors (25 deg beam); back-off and sit not shown |
| Spin at desk edge | `spin_at_desk_edge.mp4` | 178,916 | 50 deg/s beside an edge, stern sensor stops it, closest 19.0 mm |
| Reverse glancing edge | `reverse_glancing_edge.mp4` | 139,001 | **the revision B scene (free reversing at an edge) no longer exists**; nearest revision C case: drives almost alongside the edge, stops, retraces 120 mm, closest 23.0 mm |
| Knock at half speed | `knock_half_speed.mp4` | 93,921 | spec knock pose (H2 28) and profile, 7.73 N held |
| (also) 6 mm threshold | `threshold_6mm_square.mp4` | 102,886 | at 0.18 m/s (was 0.20) |

Each clip has a poster JPEG (20 to 46 KB). I looked at three frames of each of the six founder-page clips (the seven listed
above less the threshold clip).

### Not done

- Nothing was installed in the official tree; nothing was tested on hardware.
- The older sweeps still also run the cases revision C refuses (tall travel, free reversing); their rows are information only.
  Removing them was not in scope.
- The desk-edge clip does not show the back-off and sit after the stop. `wade_squat_sim.mp4` was not re-rendered (Wade unchanged).
- Other packages' texts that quote simulation figures (docs, founder page) were not touched.

## 2026-12-17: closing stage 2 (close-body lane)

### For the founder

- **The simulation report now explains every disagreement.** 24 of its 32 disagreeing rows said "No explanation written yet".
  Each now says in its own words what was asked, why the two figures differ, which revision C rule refuses or changes the move,
  and what the allowed move achieves. All 24 are information only: moves revision C refuses (driving tall, reversing freely)
  or pose changes without the wheel hold that the spec now requires. None is a safety row.
- **"In short" now quotes revision C's own runs.** It used to quote older sweeps: 5.3 mm reversing tall and 4.8 mm for a
  reversing arc (both refused moves) and a brake margin of 2.50 / 2.22. It now says: forward 15.5 mm (rule 15), retrace
  17.5 mm (rule 10), turning 15.2 mm (rule 10), brake margin 2.48 level and 2.14 at 7 degrees (rule 2), knock 7.74 N held
  (limit 8 N). The 14 refused-move rows are named as such (up to 6.2 mm inside their rules).
- **No simulation was re-run and no figure changed.** Only the report text was rebuilt from the stamped results. Cost: a few
  minutes of computer time. Nothing tested on hardware.

### What changed and how it was checked

| Item | Change | Proof |
|---|---|---|
| B4 | `report_text.py`: `explain_row()` (one explanation per information-only row, from the row, its source data and the spec rule); "In short" built from the Revision C rows on revision C | `make_report.py` rc 0: 214 / 32 / 25 / 1, safety 1 listed 0 unlisted, stamp 0 of 52; "No explanation written yet" 0 times (was 24); the same 31 numbered rows with the same figures (`diff` of the row lines: equal); claims table and every other section byte-identical; every file in `results/` the same sha256 before and after |
| B4 test | new `tests/test_report_explanations.py`: every disagreement explained; the information-only explanations all different and each quoting its row's own figure; "In short" quotes the Revision C rows | sim pytest **51 passed, 2 xfailed** (was 48 + 2). Mutations (`logs/mut_b4.log`, `logs/scripts/mut_b4.sh`): explanations removed -> `test_every_disagreement_is_explained` fails (24 rows unexplained); one generic sentence for every row -> `test_information_rows_have_their_own_explanation` fails; old "In short" -> `test_in_short_quotes_the_revision_c_rows` fails |
| B4 trace | every figure of "In short" traced to a results file or the stamped spec | `logs/in_short_trace.txt`: 26 figures, 0 missing (script `logs/scripts/trace_in_short.py`) |
| B7 | this report: seven clips, not six; REGENERATE: `sim_generated.sha256` runs from `sim/` | text |
| Records | `README.md` (test list, 53 tests), `VERIFICATION.md` new section 0 (the current record, first count 51 passed, 2 xfailed, which `docs/check_docs.py` reads) | the docs bundle's STATUS.md line moved with it (53, 51 pass) |
| Outputs | new archive `scratchpad/revc/close-body/sim-outputs-revC-close.tar.gz` (sha256 `fe24c61b...`): 96 of 97 files the same bytes as `sim-outputs-revC.tar.gz`, `SIM_REPORT.md` new (`1f189933...`); `logs/sim_generated.sha256`, `logs/SIM_REPORT.revC.md` updated | fresh copy of the base, design steps 0 and 1, cad, drawings, then `sim.diff`: dry run and apply rc 0, 18 files, text tree equal to the private copy; archive unpacked: 97 of 97 OK; `make_report.py` rewrites `SIM_REPORT.md` byte-identical; pytest 51 passed, 2 xfailed |

Not done: the 2 h 45 min sweep was not re-run (rule: its results are stamped with the spec, which did not change);
`media.py` and `plot_revc.py` were not run (no input changed). `logs/make_sim_bundle.log` and `logs/sim_bundle_test.log`
are the 2026-12-16 records; the 2026-12-17 proof is in `scratchpad/revc/close-body/logs/fresh_proof.log`.

## 2026-12-17: closing stage 2, last round (close5-body lane): B104

### For the founder

- **Three report sentences said a little more than the results show; they now say exactly what the results show.** Rows 4
  and 5 quoted an "18 mm stern lead" as if measured: they now say the spec states it. Rows 16 to 18 said sitting and
  standing both first slide at the same angle: the results show standing slides first (9.25, 12.00, 14.00 degrees) and
  sitting later (10.25, 13.00, 15.00 degrees), and the text now says so. Rows 28 and 30 said the wheel started "15 mm" from
  the edge: the results place it 14.99 mm away, and the text now quotes that figure.
- **No simulation was re-run and no figure changed.** The report was rebuilt from the same stamped results; all 69 results
  files are byte-identical. Cost: a few minutes of computer time. Nothing tested on hardware.

### What changed and how it was checked

| Item | Change | Proof |
|---|---|---|
| B104 | `report_text.py`: rows 4 and 5 "(the spec states an 18 mm stern lead ...)"; rows 16 to 18 compute the sitting pose's first-slide angle from `results` (`lowmu_tilt`, held) and say "standing first slides at X degrees, equal to the spec (the row before this one), and sitting later, at Y degrees"; rows 28 and 30 quote the start distance from the results ("placed 14.99 mm from the edge behind, moves ... towards it and ends ... from it") instead of a fixed 15 mm | `make_report.py` rc 0: 214 / 32 / 25 / 1, stamp 0 of 52; only rows 4, 5, 16, 17, 18, 28, 30 of `SIM_REPORT.md` differ (`1f189933...` to `214767d5...`); all 69 files of `results/` the same sha256 before and after |
| B104 test | new `test_b104_explanations_say_what_the_results_say` in `tests/test_report_explanations.py` (4 tests now) | sim pytest **52 passed, 2 xfailed** (was 51 + 2; `logs/sim_close5_body.log`). Mutations (`logs/mut_b104_close5.log`, script `logs/scripts/mut_b104_close5.py`): stern lead as measured, sitting and standing sliding together, fixed 15 mm start: each makes that test fail (1 failed, 3 passed); restored, 4 passed |
| Records | `README.md` (four report tests, 52 passed); `VERIFICATION.md` new section 0 "Report text only, second round" (first count 52 passed, 2 xfailed, which `docs/check_docs.py` reads; the close-body section is now 0a) | the docs bundle's STATUS.md line "Simulation tests: 53 (51 pass ...)" is now stale: 54 (52 pass); listed in `../design/logs/close5_body_guide_changes.md` |
| Bundle | `sim.diff` re-made against the same base: 18 files, 284,317 bytes, sha256 `29b6bdd0...` (was `fc5b2cf8...`, 280,296 bytes); new archive `scratchpad/revc/close5-body/sim-outputs-revC-close5.tar.gz` (3,253,730 bytes, sha256 `28071542...`, 97 files): 96 the same bytes as the close-body archive, `SIM_REPORT.md` new; `logs/sim_generated.sha256` and `logs/SIM_REPORT.revC.md` updated; diff of the report: `logs/sim_report_close5.diff` | fresh copy of the base: `logs/close5_body_fresh_proof.log` (sim.diff dry run and apply rc 0, 18 files, text tree equal to the private copy, archive 97 of 97 OK, `make_report.py` byte-identical, stamp 0 of 52, pytest 52 passed, 2 xfailed) |

Known and left: row 30 reads "placed 14.99 mm ... moves 6.04 mm ... ends 8.94 mm", a 0.01 mm rounding gap between three
figures each rounded from the results; the figures are the results' own.

Not done: the 2 h 45 min sweep was not re-run (the spec did not change, so the stamped results stand); `media.py` and
`plot_revc.py` were not run (no input changed).
