# Putting revision C in place

These are the steps, in order, to replace revision B with revision C and regenerate every package.

- Run them only after the founder decisions in `FOUNDER_DECISIONS_REVC.md` are taken. Decision 19 (the keel) needs the lead as well.
- Run them only when no other builder is reading `design/spec.json`.
- Paths are relative to `robot/`.
- "Py-cad" is the Python environment with CadQuery. "Py-sim" is the one with MuJoCo.
- Nothing here has been tested on hardware.
- I ran only these steps, on scratch copies or as dry runs: step 1's budget check (in `design/rev-c`), the two `patch --dry-run` commands (both apply cleanly), and step 4's generator (read-only, output to scratch).
- The audit-fix lane (`evidence/AUDIT-FIX.md`) ran steps 1 (spec, merge_master, budgets), 2 (CAD chain with views.py), 3 (drawings) and 6 (one full run_all.sh, derive_dyn, the plots) on a private copy, and the brain tests and protocol generators of steps 4 and 7 in copies, with its own two diffs on top (`proposals/auditfix_cad.diff`, `proposals/auditfix_sim.diff`). Its expected figures below replace the earlier ones where they differ.
- The closeout lane (`evidence/CLOSEOUT.md`, re-audit R1 to R5) corrected step 5's slope-mode rule, re-made `dyn_sim.diff` so step 6's dry run is clean, repaired the code block under "To change revision C later", and added `proposals/closeout.patch.json` (spec, 5 operations) and `proposals/closeout_sim.diff` (sim). It ran step 1 (spec, merge_master, budgets) in `design/rev-c` and the step 6 patches on a clean copy of the official `sim/`, but not the full simulation: the next engineer runs `run_all.sh` once, from empty results.
- Do not commit until every step's expected result is met, or the difference is written down.

## 0. Freeze and back up

```sh
git status                                   # clean tree, nobody else building
cp design/spec.json      design/spec.revB.json
cp design/MASTER_SPEC.md design/MASTER_SPEC.revB.md
cp design/budgets.py     design/budgets.revB.py
ls design/spec.revA.json                     # must stay: budgets.py compares the keel with it
```

## 1. Design files

First, set the revision label to the adopted one. The candidate's label reads "C (candidate, not adopted: ...)". Change it to plain "C" in both files:

```sh
cd design/rev-c
python3 - <<'EOF'
import json
s = json.load(open("spec.json"))
s["revision"] = "C"
json.dump(s, open("spec.json", "w"), indent=2, ensure_ascii=False); open("spec.json", "a").write("\n")
EOF
python3 tools/merge_master.py spec.json MASTER_SPEC.md --report merge/merge_master.log
cd ../..
```

`merge_master.py` reads the label (audit A4): with `revision` "C" it writes the adopted heading, introduction and header by itself. No hand edit is needed. Check: `grep -n "not yet adopted\|candidate, not adopted\|revision C candidate" MASTER_SPEC.md` prints nothing.

```sh
cp design/rev-c/spec.json       design/spec.json
cp design/rev-c/MASTER_SPEC.md  design/MASTER_SPEC.md
cp design/rev-c/budgets.py      design/budgets.py
cd design && python3 budgets.py --save && cd ..
```

**Expected:** `RESULT: PASS (no failures; 4 warnings)`. Section 7 now also checks the prose against the spec (audit A5): the parts table rows and totals, the at-a-glance parts row, the first-unit budget, the floor-confirmation speed and the noise-test speed. The warnings:
1. Wade over brief 02's 2.5 kg guidance.
2. STS3250 at 12.6 V unconfirmed.
3. The bill hides the camera's view below 12 degrees.
4. The keel P1 change is awaiting approval.

Section 7 also checks (closeout lane, re-audit R1 and R3) that the chest-speaker fallback line names the spec's driver, that the stranded-robot sentence gives the spec's centre of mass inboard of the wheel line (54 mm), and that the safety table states the audit-fix rules (wheel hold, slope entry, parked edge trip, desk rating, knock bench gate). `tools/stale_figures.py` lists any other revision B figure left in the document (22 hits on the candidate, all history or unrelated: `evidence/closeout/logs/stale_figures.txt`).

The report's mass line reads 2522 g design and 2379 g roll-up (reconcile lane: the drawn outriggers and the cliff leads add 7 g; it was 2515 / 2372). The "keel interface" line must say "0 of revision A's values changed outside the listed revision C change". This check now runs in `design/`; in revision B it was silently skipped there.

**Clearing warning 4 after the lead approves decision 19:**
- In `design/budgets.py`, rename `REVC_KEEL_CHANGES_AWAITING_APPROVAL` to `KEEL_CHANGES_APPROVED`. It is a table of the approved values (front screws at y +/-8, `y` 16, the two plate texts), not only of the paths (audit A7): any other value at those paths FAILs.
- Change the WARN line to an INFO note that names the approval: who approved it, and the date.
- Record the approval in `spec.json` `decision_log`, and remove decision 19 from `open_decisions`.
- Budgets then shows 3 warnings.
- Do not widen the set. Any other keel change must still FAIL.

## 2. CAD (mech lane's `proposals/mech_cad.diff`)

```sh
patch -p1 --dry-run < design/rev-c/proposals/mech_cad.diff     # checked (reconcile lane): applies cleanly to the official cad/ and drawings/
patch -p1           < design/rev-c/proposals/mech_cad.diff
patch -p1           < design/rev-c/proposals/auditfix_cad.diff  # audit A6, A13: cad/check.py only
```

The diff changes `cad/params.json`, `risha_cad/{body,core,duck,glide,model}.py`, `keepout.py`, `margin.py` and `tip.py`. It also adds `cliff.py` and `wade_keel.py`.

The diff now also holds what used to be three hand steps here, plus the other proof fixes (reconcile lane, `evidence/RECONCILE.md`). Nothing is left to do by hand in `cad/`:

1. The mech lane's trial cliff pod is removed (`glide.cliff_trial_pair` is `null`).
2. A conical sight window is cut through each fender under the bow sensor and through the skeg under each stern sensor (`glide.cliff_sight_window`).
3. The side outriggers are drawn, printed with the fenders (`glide.cliff_side_bracket`). Measured width 204.4 mm (spec 204 kept); fender 21.5 g (spec updated).
4. The Wade model carries the keel-screw access changes (`wade.keel_access`, and the hip roll servos at y +/-52 from the spec).
5. STEP files merge identical point, direction and vector entities (`step.merge_identical_points`): lossless, and the stand-and-tall assembly drops from 5.04 to 4.32 MB.
6. Drawing sheets 05 and 09 draw all six cliff sensors; sheets 02b and 06 carry the prove-cad lane's fixes.

```sh
cd cad && python build.py && python views.py && python check.py && python expressive.py && python cliff.py && python tip.py && python margin.py && cd ..   # Py-cad
KO_MARGIN=2 python cad/keepout.py check     # long: about 30 min on one core; KO_PART=i/3 splits it
python cad/wade_keel.py                     # the Wade side of the new keel pattern
```

**Expected (reconcile lane's run on the candidate spec, `evidence/reconcile/logs/cad_c3/` and `logs/final/`; keepout and margin from the prove-cad lane, whose geometry is unchanged there):**
- `views.py` must run before the drawings (audit A4): the repository's `cad/out/views/` is revision B, and the drawings check then fails on width 176;
- check 32 PASS, 1 WARN (the combined N1 x N2 workspace map, as in revision B), 0 FAIL; sitting envelope 262.0 x 204.4 x 308.8 mm (PASS);
- with `auditfix_cad.diff`, the envelope check FAILs when the model and the spec differ by more than 3 mm (PASS within 1.5 mm), and the sitting side-tip check FAILs when the spec quotes more than 0.3 degrees above the model (audit A6, A13);
- assemblies: sit 4.15 MB, stand-and-tall 4.32 MB, Wade 3.31 MB (all under 5 MB);
- "8 mm driver can reach each keel screw: blocked by none";
- 67 parts + 24 Wade, 0 invalid;
- heights 308.8 / 315.6 / 318.1 mm;
- `tip.py` 21.59 / 24.48 / 21.98 degrees (sitting / standing / tall), model mass 2379 g;
- `cliff.py`: the spec bow sensor's cone is clear sitting, standing and tall;
- `wade_keel.py`: PASS, 4 of 4 screws clear;
- `margin.py` H2 free from -36 to +41 degrees;
- keepout with a 2-degree margin: 0 of 9828 cells blocked;
- all expressive poses free.

**The envelope line** compares the model's width with the spec: 204.4 against 204, PASS (0.4 mm).

**Check by eye:**
- `python render.py underside cutaway_left`: four keel screws reachable from below;
- the boost board lies across the hull;
- the fan is the low-profile one;
- the speaker is smaller.

Then regenerate `print_guide.py` / `PRINT_GUIDE.md`, and update `cad/SPEC_ISSUES.md`, `README.md` and `VERIFICATION.md`.

## 3. Drawings

```sh
sed -i 's/"revision": "B"/"revision": "C"/' drawings/layout.json
cd drawings && python make_all.py && python check.py -v && cd ..      # Py-cad
```

**Expected:** 15 sheets, check PASS: 155 passed, 0 failed, 0 warnings, including "overall width: spec 204, CAD 204.4" (the title-block revision is "C").

Sheets whose numbers change:
- keel plates and keel pattern: front screws at (40, +/-8), `y` 16 front / 50 rear;
- neck: N1 floor -46, N1 + N2 106, tuck -38;
- head: H2 axis x 34, H3 axis z 240, 36 mm speaker, mic board 56 mm, head 118.6 mm across the eyes;
- general arrangement: width 204 over the outriggers, six cliff sensors, side cliff positions, fender window;
- tail: T1 z 109.5;
- the parts list: fenders 19 g, cliff sensors 6 + 5 g.

Check by eye: the plan view shows the two outriggers.

## 4. Protocol limits, messages and vectors

**Code change needed first (described here, not supplied as code).**

1. `protocol/gen_limits.py` stops on the knock sentence. It reads the approach with `last (\d+) mm`, and the profile now says "bill tip 25 mm above". The merge lane tested replacing that pattern with `bill tip (\d+) mm above` (private copy). Everything else then generates. A decision note in the generator still writes "0.48 N-m" by hand: read it from `knock.n1_cap_Nm`.
   `gen_vectors.py` also stops on the candidate (audit A3): it hard-codes revision B example frames (`speed_mm_s` 200 at lines 176, 400, 789, 803-804 and 928-929, and a reverse-with-turn frame at line 178). Read the speeds from `limits.json`, and make the reverse example straight.
2. `wheel_modes.reverse.yaw_rate_dps` comes out as 50. It must be 0 (`wheels.reverse_rule`: heading held, no yaw while reversing).
3. Add the new fields from the spec:
   - arc rule (`wheels.arc_rule`);
   - slope mode (`wheels.slope_mode`);
   - retrace rule and back-off (`wheels.reverse_rule`, `cliff.backoff_max_mm`);
   - travel poses (`wheels.travel_poses`);
   - knock surface tolerance (`knock.surface_tolerance_mm`);
   - side expected floor (`cliff.expected_floor_distance_mm.side`).
4. **Wire format.**
   - The `cliff_mm` arrays and the `cliff_sensors` bit field grow from 4 to 6 (bow L, bow R, stern L, stern R, side L, side R).
   - Add the stop reason CLIFF_SIDE and the refusal REVERSE_NOT_RETRACE.
   - WHEEL_* is refused in TALL with ERR_POSTURE.
   - An optional SLOPE_MODE status flag.
   - This is a protocol minor version step. The text lane's "no wire change" holds only for its own patch.
5. Update PROTOCOL.md:
   - section 8.5: floor tolerance "the smaller of 10 mm and 3%";
   - the cliff section: six readings;
   - the wheel section: standing only, retrace, arcs, slope mode.

```sh
cd protocol
python3 gen_limits.py && python3 gen_messages.py && python3 gen_vectors.py
python3 -m pytest -q tests
cd ..
```

**Expected changes in `limits.json`** (this session's run of the private copy, `scratchpad/.../work/limits_revc.json`):

| Limit | Revision B | Revision C |
|---|---|---|
| wheel_speed_fwd_mm_s | 200 | 150 |
| wheel_speed_fwd_confirmed_mm_s | 250 | 180 |
| yaw_rate_dps | 65 | 50 |
| env_n1_min_cdeg | -4800 | -4600 |
| env_n1_n2_sum_max_cdeg | 11000 | 10600 |
| tuck N1 | -4000 | -3800 |
| knock_approach_cdeg | 400 | 1000 |
| knock_n1_torque_permille | 163 | 136 |
| worst reflex sit | 1283 ms | 1248 ms |

Tests that quote revision B numbers fail until updated: 200 / 250 mm/s, 65 deg/s, the 4-entry `cliff_mm`, and the limits CRC. Update them to read the generated constants.

## 5. Firmware limits

```sh
B=/tmp/risha-fw; cmake -S firmware -B $B && cmake --build $B -j && (cd $B && ctest -j3)
python3 firmware/tools/host_smoke.py --port 27199     # with the host build running
```

Regenerate the headers from the new `limits.json`. Update the limits CRC constants in `test_vectors` and `test_link`.

New behaviour to add, each with a test:
- two more cliff reads (multiplexer channels 5 and 6) in the 100 Hz loop, and the side expected-floor row (12.0 / 33.8 / 53.0 mm);
- the retrace log and allowance: at most 200 mm, heading within 3 degrees, the clearing events; refuse any other reverse;
- the arc limiter: 30 deg/s, faster wheel at the cap;
- slope mode on R24: on at the first reading of 2.0 deg or more (`wheels.slope_mode.persistence_ms` 0, no time to enter; audit A2), off below 1.5 deg for 500 ms (`release_persistence_ms`); the wheels do not start until the slope figure has been valid for 200 ms after power-up, a set-down, a body change or a hip move (`start_settle_ms`, `entry_rule`); 0.12 m/s, 30 deg/s, brake 1.8 m/s2 on every path, no boost. Do not add a 200 ms delay before slope mode starts: that was the old rule and brings back the slope-entry problem;
- in slope mode, TALL refused (ERR_POSTURE), and a robot in TALL when slope mode starts is lowered to STAND (0.66 s) (`wheels.slope_mode.poses_allowed`, reconcile lane);
- WHEEL_* refused in TALL;
- knock: 0.40 N-m cap from 25 mm above the estimate; N1 contact detection; press 3 degrees past the measured contact;
- the no-allowance back-off compiled off until the week-7 bench is recorded;
- envelope N1 -46, N1 + N2 106; tuck -38.

**Expected:** every existing test passes after the constants change, the new tests pass, and the host smoke test PASSes.

## 6. Simulation (dyn lane's `proposals/dyn_sim.diff`)

```sh
patch -p2 --dry-run < design/rev-c/proposals/dyn_sim.diff      # prints 12 "checking file sim/..." lines and nothing else; exit status 0
patch -p2           < design/rev-c/proposals/dyn_sim.diff
patch -p2           < design/rev-c/proposals/auditfix_sim.diff  # audit A1, A2, A6, A8, A12
patch -p2           < design/rev-c/proposals/closeout_sim.diff  # re-audit R2, R4: spec stamp covers every input read, more quoted-figure rows, pose_change_slope job
cd sim && ./run_all.sh && cd ..                                                    # Py-sim; MUJOCO_GL=egl; runs exp_revc.py and revc_claims.py itself
cd sim && python derive_dyn.py results/derived_dyn.json && cd ..
# plot_revc.py also reads the dyn lane's rejected 65 deg/s case, which run_all does not make: copy it in for the plot only, then remove it
# (it carries no spec stamp, so make_report.py would refuse it)
cp design/rev-c/evidence/dyn/results/revc_spin_65_slope7_rejected.json sim/results/
cd sim && python plot_revc.py results/edge_margins.png results/spin.png && rm results/revc_spin_65_slope7_rejected.json && cd ..
```

The dry run checks `dyn_sim.diff` against the official `sim/` only: the two later diffs patch files that `dyn_sim.diff` creates, so dry-run each one only after the one before it is applied (each then prints its "checking file" lines and exits 0). The closeout lane re-made `dyn_sim.diff` as one section per file (re-audit R5): the earlier file patched four files twice, so its dry run printed "1 out of 1 hunk FAILED" and "can't find file" although the real apply was clean. The new file gives exactly the same `sim/` (checked byte for byte, `evidence/closeout/logs/sim_diff_chain_check.log`).

`auditfix_sim.diff` adds: the wheel hold during pose changes (`simlib.py`); a spec stamp in every result file, and `make_report.py` fails on a result made from a different spec (A6); the pose-change and slope-entry jobs in `exp_revc.py` (A1, A2); finer forward offsets (A8); and rows in `revc_claims.py` that compare every edge figure the spec quotes with the result (A6, A12).

`closeout_sim.diff` (re-audit R2, R4; `evidence/CLOSEOUT.md`) adds: the spec stamp now covers every spec value the simulation reads as an input (found by recording every read in a quick-mode run), with a written reason for each value left out (`simlib.STAMP_NOT_READ_AS_INPUT`); quoted-figure rows for the pose-change leftovers, the slope-entry figures, the pitch-over step, the brake margin by slope, the tail-swing cases and the knock forces by surface; the `pose_change_slope` job in `exp_revc.py` (about 1.5 min); four stamp unit tests. **All results made before this diff are stale under the new stamp**: run `run_all.sh` once, from empty results.

- The diff changes `exp_glide.py` and `media.py`. It adds `exp_revc.py`, `derive_dyn.py` and `plot_revc.py`.
- The model reads `design/spec.json` at run time, so it picks up the mech lane's joint and sensor positions (H2, H3, T1, depth sensor, side cliff sensors).
- **Order:** step 1 (spec) must be done before this step.
- `run_all.sh` runs `exp_revc.py` with every job. It is long (about 3 hours on 4 cores): run it alone, at low priority. Do not run `exp_revc.py` a second time.

**Expected:**
- models 2522 g (Glide), 2379 g (roll-up), 2640 g (Wade);
- `derive_dyn.py` output within 0.5 mm (0.05 for margins) of `design/rev-c/evidence/auditfix/json/derived_dyn.json` (audit A12: "equal" cannot hold; the audit-fix lane's full run at 2522 g gave these). The spec quotes the lower figure where the finer grid (`tools/attack.py fine`) found one:
  - forward 15.5 mm in the run (15.47 on the finer grid; spec 15.4);
  - depth fault at 0.18 m/s 12.2 mm in the run (11.98 on the finer grid; spec 11.9);
  - retrace reverse 17.5 mm;
  - arcs 17.9 mm (17.5 on slopes);
  - spin 15.2 mm level, 13.0 mm on slopes;
  - brake margin 2.48;
  - held-slope first failure 14.0 / 12.0 / 9.25 degrees at friction 0.5 / 0.4 / 0.3;
  - knock forces 7.81 N held, 8.12 N impact;
  - pose changes with the wheel hold, after an edge stop: 16.71 mm forward, 29.09 mm retrace; slope entry 16.6 mm (start on a slope), 16.66 mm (rising slope);
  - pose changes on a desk sloping toward the edge (`pose_change_slope`, closeout): 6.9 degrees, tall to sit 7.84 mm, tall to stand 8.94 mm, stand to sit 12.76 mm, 256 runs, 0 falls;
  - `make_report.py`: safety rows disagreeing 1, listed (the bench-gated shelf back-off, C-22), 0 unlisted, "spec stamp: 0 of 52 results run with other spec values or unstamped"; `revc_claims.py` 143 rows; `pytest`: 48 passed, 2 xfailed (the closeout lane's expectation: its own run with the audit-fix stamp gave 43 passed plus the 5 new stamp tests, which need the new stamp, and with the new stamp 47 passed plus the stale-results test, which fails until this full run).
- Any difference over 0.5 mm or 0.05 must be explained before going on. `revc_claims.py` now checks this itself: a quoted edge figure more than 0.05 mm above the simulated one, or more than 0.5 mm below it (0.01 / 0.05 for the brake margin), is a disagreeing safety row and `make_report.py` fails.
- The audit-fix figures (pose changes, slope entry, finer forward offsets) are in `evidence/AUDIT-FIX.md`; use those where they differ from the list above.

**Check by eye:** `results/edge_margins.png` has every revision C point above the dashed 15 mm rule line.

## 7. Brain

```sh
cd brain && python3 -m pytest tests -q && cd ..
```

Update:
- the `go` speeds: 0.15 / 0.18 m/s; pace halves them;
- `go.distance_cm` is now the plain range "-20..100" (audit A3); the candidate's text "-20..100 (negative = ...)" made `schema.py` refuse every `go` with a number;
- reverse: -20 cm at most, and only as a retrace;
- `go` refused while seated or tall; `go_to` stands first (lowers from tall, 0.66 s);
- `body.py`: send combined v and yaw only inside the arc rule, or split turns from straight moves;
- body state: six `cliff_mm` entries, and a spoken name for the side row;
- new refusal handling: REVERSE_NOT_RETRACE, and ERR_POSTURE for wheels in TALL;
- `knock_time_s` from the new profile (about 0.6 s longer per knock);
- no TALL while slope mode is on (ERR_POSTURE): rise to TALL only after it clears;
- the yaw and tuck limits are read from `limits.json` (50 deg/s, -38 degrees).

**Expected:** every test passes after the tests quoting revision B numbers are updated.

**Check by eye:** `python3 examples/quickstart.py` stands, glides and sits, and does not drive in tall.

## 8. Persona

```sh
cd persona && python3 validate_expressions.py && python3 check_skills.py && python3 -m pytest tests -q && cd ..
```

Change:
- any expression or skill that drives in the tall pose, backs away freely, or turns faster than 50 deg/s;
- the tuck N1 to -38 in `persona/expressions.json` and `brain/risha_brain/data/expressions.json`, where it is stored;
- the knock clip timing;
- any expression that rises to TALL on a slope of 2 degrees or more (refused in slope mode);
- the week-12 film script: set down at or short of the edge (decision 23).

**Expected:** all PASS.

## 9. Documentation

```sh
cd docs && python3 bom.py && python3 gen_risks.py && python3 check_docs.py && cd ..
```

**Expected:** `RESULT: PASS`, after fixing the hand-written documents where `check_docs.py` flags them:
- design mass 2522 g;
- top speed 0.18 m/s (0.15 without floor confirmation);
- turning 50 deg/s;
- six cliff sensors;
- width 204 mm over the outriggers;
- prototype BOM USD 1,376.84 and first-unit budget USD 1,580;
- side tip 21.7 degrees;
- fall energy 18.6 J;
- the new decisions 19 to 23 with their decide-by dates.

Check that no AI model name or identifier appears in any document.

## 10. Close the SPEC_ISSUES files

- In each package's `SPEC_ISSUES.md`, mark each entry resolved by revision C with its CHANGES.md row (for example "resolved in revision C, C-21").
- Where a lane listed the entry in its proposal, give the issue id.
- The text lane's table in `proposals/TEXT.md` maps each issue to its patch operation.

## 11. Finish

```sh
cd design && python3 budgets.py && cd ..          # still PASS; 4 warnings, or 3 once decision 19 is recorded (step 1)
rm design/spec.revB.json design/MASTER_SPEC.revB.md design/budgets.revB.py
```

Keep `design/rev-c/` as the record: CHANGES.md, evidence/, merge/ and tools/.

**To change revision C later:**
1. Edit `tools/build_merge_patch.py` (or a lane patch).
2. Rebuild from the official revision B spec:
   ```sh
   python3 tools/apply_patch.py ../spec.revB.json merge/revc.patch.json spec.json
   python3 tools/apply_patch.py spec.json proposals/reconcile.patch.json spec.json
   python3 tools/apply_patch.py spec.json proposals/auditfix.patch.json spec.json
   python3 tools/apply_patch.py spec.json proposals/closeout.patch.json spec.json
   ```
   `merge/revc.patch.json` holds the merge lane's 194 operations; `proposals/reconcile.patch.json` (37 operations, built by `tools/build_reconcile_patch.py` and `tools/add_derived.py`) goes on top, then `proposals/auditfix.patch.json` (built by `tools/build_auditfix_patch.py`: its `inputs` part by hand, its `derived` part from `derive_dyn.py` and the audit-fix attack results), then `proposals/closeout.patch.json` (5 operations, built by `tools/build_closeout_patch.py` from `sim/results/revc_pose_change_slope.json` and `revc_pose_change.json`). To rebuild the merge lane's own part, apply the mech, dyn and re-based text patches in turn to a scratch spec, then run `tools/build_merge_patch.py <that spec> merge/merge.patch.json`.
3. Then run `python3 tools/merge_master.py spec.json MASTER_SPEC.md --report merge/merge_master.log`, `python3 tools/changed_paths.py ../spec.revB.json spec.json changed_paths.json proposals/mech.patch.json proposals/dyn.patch.json merge/text.rebased.patch.json merge/merge.patch.json proposals/reconcile.patch.json proposals/auditfix.patch.json proposals/closeout.patch.json` and `python3 budgets.py --save` from `design/rev-c`.
4. Repeat from step 1.
