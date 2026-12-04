# RECONCILE: fixing the revision C candidate's failed proofs

Reconcile lane, 2026-12-04. Inputs: `evidence/PROVE-CAD.md` (failures F-1 to F-5) and `evidence/PROVE-SIM.md` (F1, F2). Private copies: `scratchpad/revc/reconcile/` (`cad_robot` from the prove-cad copy, `sim_robot` from the prove-sim copy). Every number below comes from a command run in this lane; the logs are in `evidence/reconcile/logs/`. Nothing here was tested on hardware.

## In short (for the founder)

- **All 7 proof failures are fixed and re-proved.** The 3D model check now passes with 0 failures (32 pass, 1 old warning from revision B). The drawing check passes (155 of 155). The simulation report has 0 unexplained safety failures.
- **What changed in the design:**
  - The two side edge sensors now have real brackets, printed as part of the wheel arches. Width over them: 204.4 mm, as the spec said (204).
  - The front edge sensors get a small cone-shaped window through the wheel arch; the rear ones through the tail fairing. All six sensors now see the floor in every pose.
  - The walking kit (Wade) gets holes and small notches so a screwdriver reaches all four keel screws.
  - **New rule:** on a slope of 2 degrees or more the robot does not stay in its tall pose; it lowers to standing (0.66 s). Tall slid about 0.25 to 0.75 degrees earlier than standing on a held slope. With this rule the spec's slope figures are true for every pose the robot holds on a slope.
- **What it costs:** about 7 g more (2522 g design mass, cap 2750 g). No new parts, no money. Tall is not available on slopes. The firmware, brain and persona teams each get one more small rule (APPLY.md steps 5, 7, 8).
- **One 3D file was over the 5 MB limit.** It is now 4.32 MB. The fix only stops the file repeating identical points; the shape inside is exactly the same (checked solid by solid).
- **Also found and fixed:** the candidate had left 5 g of brackets and cables out of the mass total, and its spec document repeated four passages twice.
- **Still open, as before:** backing off a narrow shelf without a path to retrace ends 8.6 mm from the back edge (rule 10 mm). That function stays switched off until the week-7 bench test.

## Each failure, then and now

| ID | Failure (proof lane) | Change made | Re-run (command) | Before | Now |
|---|---|---|---|---|---|
| F-1 | Side cliff sensors unmounted; width 204 unverifiable (drawing check FAIL) | PETG outrigger beam printed with each fender, outboard of the tyre (1.6 mm gap), pocket open underneath, tab joined to the fender nose (`body.py`, params `glide.cliff_side_bracket`). Spec: fender 19 -> 21.5 g, cliff part 6 -> 8 g, notes, decision 21 | `check.py`, `tools/sensor_views.py`, drawings `make_all.py` + `check.py -v` | model 176 / 200 mm; drawing check 154/1 FAIL | envelope 262.0 x **204.4** x 308.8 PASS; drawing "overall width: spec 204, CAD 204.4" PASS, 155 passed / 0 failed / 0 warnings; side sensors mounted on `fender_left/right`, cones clear sit/stand/tall; wheel and arm clear of the fender over hip -14 to 35 deg |
| F-2 | Fender in the bow sensors' cone | Conical window through the fender: the 25 deg cone (12.5 deg half-angle, as `cliff.py`) with its radius grown by 1 mm (params `glide.cliff_sight_window`) | `cliff.py`, `tools/sensor_views.py` | 102.1 mm3 each, all poses | **0** (nothing above 0.05 mm3) sit, stand, tall |
| F-3 | `risha_glide_stand_tall.step` 5,044,564 bytes > 5e6 | STEP writer merges identical CARTESIAN_POINT / DIRECTION / VECTOR entities after rounding (`core.merge_identical_entities`, params `step.merge_identical_points`) | `work/dedup.py` + `work/cmp_step.py` on the prove-cad file; then a clean `build.py` + `check.py` | 5.04 MB, check FAIL | same file: 4,314,619 bytes, 260/260 solids valid, volume and centroid differences 0.000; rebuilt: sit 4,154,416, stand-and-tall 4,323,358, Wade 3,310,519 bytes; check PASS |
| F-4 | Wade model blocks 4 of 4 keel screws | `wade.py`: 9 mm holes in deck and shroud, two 10 mm holes in the gait board at (+40, +/-8), foot notch to y +/-13 over x 35 to 45; spec: hip roll servos y +/-50.5 -> +/-52.0; rule text says "notch" (feet keep their 56 mm width, so stance and tip figures do not change) | `wade_keel.py` | FAIL, 4 blocked | **PASS, 4 of 4 clear**; Wade check PASS (464.8 mm, width 149) |
| F-5 | Skeg clips stern cones (from revision B) | Same conical window through the skeg | `tools/sensor_views.py` | 2.8 mm3 each | **0** sit, stand, tall |
| F1 (sim) | Held slope: tall slides at 9.0 / 11.5 / 13.25 deg vs spec 9.25 / 12 / 14; factor 1.89 | Spec rule: slope mode allows only SIT or STAND (`safety_limits.wheels.slope_mode.poses_allowed`, rule text). Sim: held-slope safety rows cover the allowed poses; the any-pose figures become information rows; new safety row: the refused pose must hold every slope up to the 7 deg stop-and-sit slope | `exp_glide.py lowmu_tilt` (re-run), `make_report.py`, `pytest` | 4 safety rows failing, listed P13 | sit/stand first failure **9.25 / 12 / 14** = spec; factor **2.00**; tall holds to 8.75 deg at friction 0.3 (>= 7) PASS; make_report: 1 listed (bench-gated C-22), **0 unlisted**, 0 stale; pytest **39 passed, 2 xfailed** (was 37 / 3) |
| F2 (sim) | Slope basis text "13.0 / 11.25 / 9.0" mixed holds and slides | `derive_dyn.py` now reads the tall figures from `lowmu_tilt.json` and writes "slides at 13.25 / 11.5 / 9 (holds at 13 / 11.25 / 8.75)" | `derive_dyn.py` | typed by hand | derived; derive_dyn output equals the spec, 70 of 70 |

## Knock-on effects, recomputed by tools

| Value | Before | Now | Tool |
|---|---|---|---|
| Roll-up / design mass | 2372 / 2515 g | **2379 / 2522 g** | `budgets.py` -> `evidence/mech/tools/derive.py` |
| Glide, chassis link | 1300, 688 g | 1307, 695 g | same |
| CoM sitting / standing | (13.4, -0.1, 79.9) / (6.2, -0.1, 88.9) | (13.5, -0.1, 79.8) / (6.3, -0.1, 88.8) | same |
| Side tip (spec, rounded) | 21.7 / 24.7 / 22.0 deg | unchanged | same; `tip.py` model 21.59 / 24.48 / 21.98 |
| Pitch-over, inboard | 5.94 m/s2, 53.8 mm | 5.93, 53.7 | same |
| Fall energy from 0.75 m (and risk 6) | 18.5 J | 18.6 J | `budgets.py` (18.56 recomputed) |
| Brake margin, 1.99 / 2 deg, cap mass | 2.35 / 2.611 | 2.325 / 2.583 | `exp_revc.py brake` -> `derive_dyn.py` |
| Knock impact (and 3x stiffer tip) | 8.14 N | 8.12 N | `exp_revc.py knock` -> `derive_dyn.py` |
| Knock held at +10 mm | 7.71 N | 7.70 N | same |

The worst brake margin (2.14 at 7 deg), forward edge margin (15.5 mm), held force (7.81 N) and every other derived value did not move.

## Patch and files

- `proposals/reconcile.patch.json`: 37 operations (36 set, 1 add). 19 decisions written by `tools/build_reconcile_patch.py` (every "old" read from the spec), 18 derived ones appended by `tools/add_derived.py` from `derive.py`, `derive_dyn.py` and `budgets.py` output. `apply_patch.py --check` OK on the pre-reconcile candidate; official spec + `merge/revc.patch.json` + this patch = `spec.json` exactly.
- `spec.json`, `MASTER_SPEC.md` (rebuilt by `tools/merge_master.py`), `budgets-report.txt` (`budgets.py --save`: **PASS, 4 warnings**, the same 4), `changed_paths.json` (186 paths, 322 changed leaves, all covered).
- `proposals/mech_cad.diff`: previous diff + reconcile hunks (`evidence/reconcile/reconcile_cad.diff`, 17,483 bytes). Replayed on the official `cad/` and `drawings/`: applies cleanly; 11 checked files identical to the private copy. The old "three hand steps" of APPLY step 2 are now in it.
- `proposals/dyn_sim.diff`: previous diff + `evidence/reconcile/reconcile_sim.diff` (13,340 bytes: `exp_glide.py`, `known_conflicts.py`, `tests/test_lowmu.py`, `derive_dyn.py`). Replayed with `patch -p2`: applies; 4 files identical.
- `APPLY.md`, `CHANGES.md` (C-53 to C-61), `FOUNDER_DECISIONS_REVC.md` (decision 21: about 9 g). Copies of the files as they were: `evidence/reconcile/*.before-reconcile*`.
- `tools/merge_master.py`: fixed a bug (C-61) that doubled text when an old string was part of the new one; it had doubled 4 passages in the candidate's MASTER_SPEC.
- Picture: `evidence/reconcile/sheet05_glide_plan_outriggers.png` (sheet 05 plan view with the two outriggers and six cliff sensors).

## Commands run (private copy, `PY` = the cadquery/mujoco Python, all heavy jobs `nice -n 19`, one at a time)

| # | Command | Result |
|---|---|---|
| 1 | `work/dedup.py` and `work/cmp_step.py` on prove-cad's stand-and-tall STEP | 5,044,564 -> 4,314,619 B; 260/260 solids, diff 0.0 |
| 2 | `work/chain.sh` (c1: clean `build.py`, expressive, check, cliff, tip, wade_keel, views, print_guide, sensor_views) | check 31/1/**1 FAIL**: my bracket tab refilled the bow sensor's pocket (11 mm3). Fixed by cutting that pocket again |
| 3 | `budgets.py` -> `derive.py` -> `add_derived.py` -> `apply_patch.py` | roll-up 2379, design 2522; budgets then failed only on MASTER_SPEC text, cured by `merge_master.py` |
| 4 | chain c2 and c3 (clean build + all of 2 + drawings `make_all.py`, `check.py -v`) | check **32 PASS / 1 WARN / 0 FAIL**; 15 of 15 poses free; tip 21.59/24.48/21.98; wade_keel PASS; all six cones clear; drawings 155/0/1 WARN (a label outside the border; shortened, rerun 155/0/0) |
| 5 | `work/simrun.sh`: `gen_mjcf.py --all --check`; `exp_glide.py sit_stand brake knock lowmu_tilt`; `exp_revc.py forward_fine brake hold knock`; `revc_claims.py`; `make_report.py`; `pytest`; `derive_dyn.py` | models 2522 / 2379 / 2640 g; results above; 640 s |
| 6 | on the final spec: CAD `check.py`, `tip.py`, drawings, `revc_claims.py`, `make_report.py`, `pytest`, `derive_dyn.py`, `budgets.py --save`, `changed_paths.py`, `apply_patch.py --selftest` | all as reported; selftest PASS |

## Checks changed (none loosened in a threshold or tolerance)

- **Held-slope safety rows (scope change, follows a new rule):** they now cover the poses `slope_mode.poses_allowed` names (sit, stand). The any-pose rows (tall) are kept as information rows with unchanged figures. To balance that, a **new safety row** requires the refused pose to hold every slope up to the stop-and-sit slope; it passes at 8.75 deg (needs 7). The 4 held-slope entries were removed from `known_conflicts.py`. A reviewer should agree that refusing a pose is a fair reason to change the row's scope. It relies on the firmware enforcing the rule.
- **Test:** `test_held_slope_first_failure_matches_spec` lost its xfail (it passes now). New test `test_refused_slope_pose_holds_to_the_stop_and_sit_slope`.
- **STEP output:** the writer was changed, not the 5 MB check. The geometry is the same (solid-by-solid comparison).
- **Drawings:** sheet 05's new label was shortened to fit the border. No check was touched.

## What I did not do

- I did not re-run `keepout.py` (about 70 min) or `margin.py`. My changes are at the wheels, skeg and Wade, away from the neck and head, which they check. Their prove-cad results stand.
- I did not re-run the whole simulation at 2522 g. I re-ran the parts most sensitive to mass and with the thinnest margins: forward_fine, brake, hold, knock, lowmu_tilt, sit_stand. The other sweeps (straight, retrace, spin, arcs, slopes, edge sweeps, extra cover) are from the prove-sim run at 2515 g. Mass went up 0.28%. The re-run figures moved 0.03 or less.
- Lowering from tall to standing on a slope was not simulated (the robot is held for about 0.9 s in tall while it lowers; tall holds to 8.75 deg, above the 7 deg sit rule).
- The outrigger is a modelled shape, not checked for strength or for catching on things. The Wade model is boxes only.
- No new renders; no update of `cad/SPEC_ISSUES.md`, `README.md`, `VERIFICATION.md` or `PRINT_GUIDE.md` in the repository (the private copy regenerated PRINT_GUIDE).
- Nothing in protocol, firmware, brain, persona, app or integration was touched. The official `design/spec.json`, `MASTER_SPEC.md` and `budgets.py` were not touched. Nothing was committed.
