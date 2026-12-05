# Audit fix: answers to the revision C audit

Audit-fix lane, 2026-12-04 to 12-05. This answers the 13 findings of `design/rev-c/AUDIT.md` (A1 to A13) on the revision C candidate. Work was done in a private copy (`scratchpad/revc/audit-fix/`: design, cad, drawings and sim copied with tar, the candidate's two diffs applied, then this lane's changes). Every number below comes from a command run in this lane; the script is named with each. Nothing was tested on hardware. The official spec files and the other teams' folders were not touched. Nothing was committed.

## In short (for the founder)

- **All six must-fix items are answered.** Four are fixed outright (A3 brain and protocol list, A4 install steps, A5 stale text, A6 checks that missed wrong values). Two are fixed by new firmware rules that the simulation now covers (A1 pose changes at an edge, A2 the first moment on a slope).
- **Pose changes at an edge (A1).** New rule: the wheel motors hold the tyres still while the robot sits, stands or rises. In the model, sitting next to an edge now moves a wheel about 1 mm (it was 11 mm). After a real edge stop, back-off and sit, the robot stays 16.7 mm from the edge (rule 15 mm). One leftover, stated openly: going from tall to sitting right at an edge still moves the tail wheel up to 6 mm, because the body changes shape. It stays on the desk.
- **Slopes (A2).** Slope mode now starts on the first tilt reading. Starting on a 7 degree slope the robot stops 16.6 mm from the edge, and driving onto a slope 16.7 mm (rule 15 mm). Braking before the first reading keeps a margin of 2.25 (rule 2.0).
- **Margins are thin.** The main forward case stops 15.4 mm from the edge (rule 15 mm), less than half a millimetre to spare (0.47 mm in the finest search). The depth-sensor fault case stops 11.9 mm (rule 10 mm).
- **Limits we cannot design away**, now written into the spec: the rating assumes a square desk edge (a bevel up to 1 mm is fine, 2 mm is not) and a desk that is not slippery (grip 0.3 or more). A steady sideways push on a slippery desk can slide a parked robot off. The knock stays off until the bill tip's stiffness is measured.
- **Cost:** no new parts and no money. Five firmware rules to write (about two to three days of firmware work in all) and two bench measurements added to week 7 (bill-tip stiffness, a bevelled desk edge).
- **What is not done:** none of it is tested on hardware. The stationary edge-trip response (A10) is a firmware rule that is not simulated.

## Response to each finding

| ID | State | What changed | Evidence (command) |
|---|---|---|---|
| A1 | fixed, with a stated limit | `posture.wheel_hold`; cliff action "sit with the wheels held" | `exp_revc.py pose_change` (full run) |
| A2 | fixed | slope mode on the first reading; 500 ms to leave; 200 ms start settle; `entry_rule` | `exp_revc.py slope_entry` (full run) |
| A3 | fixed (spec) and listed (other teams) | `go.distance_cm` "-20..100"; four ripple items with owners | brain pytest in a copy; protocol generators in a copy |
| A4 | fixed | APPLY.md: views.py, label-driven merge, one run_all, plot name and line, 12 files, 0.5 mm tolerance | CAD and drawings chain in the private copy |
| A5 | fixed | merge_master rebuilds the parts table and totals; 0.15 m/s texts; width line; 36 mm fallback; 17 g | budgets.py new prose checks |
| A6 | fixed | spec stamp in every result; make_report fails on stale results; claim rows for every quoted figure; CAD envelope and side-tip FAIL | mutation re-test (`tools/mut_run.sh`) |
| A7 | fixed | keel exemption pinned to values; pattern spacing check | budgets.py on mutated specs |
| A8 | fixed | forward_fine to 10 mm offsets; the finer grid's lower figure quoted | `exp_revc.py forward_fine`; `tools/attack.py fine` |
| A9 | limited (stated) | `cliff.desk_assumptions`; `stability.edge_outside_rating_mm`; founder told the forward margin (0.47 mm over the rule) | `auditfix_attack.py chamfer_sizes slope` |
| A10 | limited (rule, not simulated) | `cliff.stationary_trip` | `auditfix_attack.py shove` |
| A11 | limited (bench-gated) | `knock.bench_gate`; `stability.knock_stiffer_tip_N` | `auditfix_attack.py knock` |
| A12 | fixed | spin, arcs, slope_turns re-run at 2522 g; figures re-derived; APPLY tolerance 0.5 mm | full `run_all.sh`; `derive_dyn.py` |
| A13 | fixed | CAD report states the difference (+0.10 deg) instead of "conservative" | `cad/check.py` |

## How it was done (commands, in order)

1. Private copy: tar of `design`, `cad`, `drawings`, `sim`; candidate `spec.json`, `MASTER_SPEC.md`, `budgets.py` put in `design/`; `mech_cad.diff` (-p1) and `dyn_sim.diff` (-p2) applied cleanly; the post-patch tree kept as `base/` for the diffs.
2. Rule inputs: `tools/build_auditfix_patch.py inputs` on the candidate spec, 14 operations; `apply_patch.py` applies them (7 set, 7 add). budgets.py on the result: PASS, 4 WARN.
3. Code: `simlib.py` (wheel hold, spec stamp), `exp_revc.py` (`pose_change`, `slope_entry`, `forward_fine` offsets to 10 mm), `revc_claims.py` (rows per quoted figure, pose and slope-entry rows), `make_report.py` (stale results fail), `derive_dyn.py`, `tests/test_stamp.py`; `cad/check.py` (envelope and side-tip FAIL, A13 wording); `design/budgets.py` (A5, A7); `tools/merge_master.py` (A4, A5).
4. One full `nice -n 19 sh run_all.sh` from empty results on the inputs spec: 21:26 to 00:09 (2 h 42 min). It ended with rc 1, as designed: `make_report.py` found 6 safety rows where the spec did not yet quote the new results (depth fault 12.7 against 12.2, arcs 18.0 against 17.9, four new figures missing). Stamp: 0 of 51 results stale.
5. `derive_dyn.py`; then `tools/auditfix_attack.py chamfer_sizes slope shove` (37 min), CAD chain (`build`, `views`, `check`, `expressive`, `cliff`, `tip`, `margin`, `wade_keel`, drawings), then `auditfix_attack.py knock fine` (7 min). One heavy job at a time, all at nice 19.
6. `build_auditfix_patch.py derived`: 14 more operations from derive_dyn's output, the fine grid and the attack files; 28 in all. `apply_patch.py --check` on the candidate: CHECK OK.
7. On the final spec: budgets.py PASS 4 WARN; `revc_claims.py` 70 rows, 1 safety row disagreeing (the listed shelf back-off); `make_report.py` rc 0, 0 unlisted, 0 of 51 stale; sim pytest 42 passed, 2 xfailed; drawings 155 passed, 0 failed.
8. `merge_master.py` on the final spec (66 steps), `budgets.py --save`: PASS, 4 WARN.
9. Mutation re-test (`tools/mut_run.sh`, the audit's `mutate.py` on the final spec).
10. Brain tests and protocol generators in scratch copies with the fixed spec.

## Detail per finding

### A1 Pose changes near an edge: fixed, with a stated limit

New rule `safety_limits.posture.wheel_hold`: during every hip move the spine offsets each hub's speed command by minus the hip rate and minus the torso pitch rate, so the tyre does not roll. `cliff.action` and `cliff.no_reading` now end "sit with the wheels held".

`exp_revc.py pose_change` (full run; settled robot, nearest wheel 15 mm from an edge, eight edge directions, design and hard-cap mass, friction 0.3 and 0.8; worst case):

| Change | Rate (deg/s) | Toward the edge, hold on (mm) | Closest, hold on (mm) | Toward, hold off (mm) | Closest, hold off (mm) |
|---|---|---|---|---|---|
| stand -> sit | 45 (reflex) | 1.14 | 13.85 | 11.05 | 3.94 |
| stand -> sit | 29.5 | 1.13 | 13.86 | 11.01 | 3.98 |
| sit -> stand | 29.5 | 0.37 | 14.62 | 10.27 | 4.73 |
| stand -> tall | 29.5 | 0.06 | 14.95 | 8.78 | 6.23 |
| tall -> stand | 29.5 | 4.92 | 10.07 | 13.68 | 1.30 |
| tall -> sit | 45 (reflex) | 6.04 | 8.94 | 26.28 | -11.29 (over the edge) |

The hold-off figures reproduce the audit's (11.06 / 10.4 / 8.96 / 13.87 mm). The tall -> sit reflex case is new: without the hold the tail went 11.3 mm past the edge (no fall in the model; the hull caught).

Whole sequences, simulated as one run each (this closes the audit's "arithmetic from two runs"):
- forward edge stop (cone, 60 ms), reflex back-off, then sit, stand, tall, stand with the hold: closest after the stop 16.71 mm (rule 15);
- retrace (reverse) stop, back-off, same poses: 29.09 mm (rule 10).
- Round trips from standing: at most 1.16 mm toward an edge.

**Limit.** The hold stops the drive wheels; it cannot stop the tail contact moving when the body pitches. From TALL that is 4.92 mm (to stand) and 6.04 mm (to sit at the reflex rate). A robot parked in TALL with a wheel 15 mm from an edge behind it ends 8.94 mm from that edge after a sit: on the desk, under the 10 mm reversing rule. The stern row then reads past the edge and `cliff.stationary_trip` drives it forward (not simulated). No change costs less: TALL is only reached standing still, and every simulated stop sequence ends 16.7 mm or more from the edge.

Cost: a firmware rule in the spine (about a day); no parts.

### A2 Slope-mode entry: fixed

`slope_mode.persistence_ms` 200 -> 0 (start on the first reading of 2 deg); `release_persistence_ms` 500 (unchanged, now a field); `start_settle_ms` 200 (after power-up, a set-down, a body change or a hip move the wheels wait for a valid slope figure); `entry_rule` text; the slope rule text says "from the first reading".

`exp_revc.py slope_entry` (full run; cone, 60 ms, both masses):
- starting on a slope with the slope caps from rest: 2 / 5 / 6.9 deg: 16.7 / 16.6 / 16.6 mm (rule 15);
- a slope rising under a robot at the level cap (tilt read every 10 ms with 5 ms latency, slope mode from the first reading over 2 deg): worst 16.66 mm in 672 runs, 0 falls, 0 without a trigger;
- step brake at the level brake on the steepest slope reachable before the first reading (3.04 deg): margin 2.25 (rule 2.0).

The audit's window case (level caps for 200 ms on a 5 deg slope, 15.45 mm) was reproduced by the earlier session of this lane (`logs/attack.txt`); it was not re-run here because the rule it tests is gone. Cost: slope mode may switch on for a single bump (0.12 m/s until 500 ms below 1.5 deg).

### A3 Ripple list: fixed in the spec, listed for the other teams

- `go.args.distance_cm` is now "-20..100" (the retrace note moved to `go.limits`).
- Brain tests in a scratch copy (system python3 pytest): revision B spec 6 failed / 850 passed (copy layout: persona and firmware paths absent, judge tests); candidate spec 14 failed / 842; fixed spec 9 failed / 847. The three beyond the baseline are intended revision C behaviour: `test_posture_go_and_stop` expects revision B's -30 cm reverse (now clamped to -20), and `test_b14` / `test_b15` assert the revision B head range, which lifts with revision C. The audit counted 31 failures on its copy; my copy of the brain gives 14 on the same candidate, so the counts are not comparable, but the go refusal is gone in both.
- Protocol in a scratch copy: `gen_limits.py` with the one knock pattern changed writes limits.json (27 motion, 43 safety fields, 0 inconsistencies). `gen_vectors.py` on those limits stops at `AssertionError: range_wheel_move_yaw_over_cap` (line 411): it still builds revision B examples.
- Four items added to the ripple list in CHANGES.md with owners (brain go test and head-range tests; gen_limits pattern and note; gen_vectors values; firmware rules), plus the new slope fields.

### A4 APPLY.md: fixed

`views.py` after `build.py`; `merge_master.py` writes the adopted wording itself when the label is "C" (no hand edit; the candidate merge still says "candidate"); one `run_all.sh` (no second `exp_revc.py`); plot file `results/edge_margins.png` and the 15 mm line (checked: every revision C point is above it); 12 files in `dyn_sim.diff`; the two audit-fix diffs and the patch added; derive_dyn compared within 0.5 mm. Also found and fixed: `plot_revc.py` needs the dyn lane's `revc_spin_65_slope7_rejected.json`, which run_all does not make; APPLY now copies it in for the plot and removes it.

Run in the private copy: CAD chain with views.py: check 32 PASS / 1 WARN / 0 FAIL, envelope 262.0 x 204.4 x 308.8 mm; drawings 155 passed / 0 failed once the layout revision letter was set (APPLY step 3's sed, which I had first skipped: 154 / 1 without it).

### A5 Stale text: fixed

`merge_master.py` rebuilds the parts table, group totals, total (USD 1,376.84) and first-unit budget (USD 1,580) from `bom_prototype`, the at-a-glance parts row, the two 0.20 m/s sentences (now 0.15), and drops "estimate" from the 204 mm width. The spec's chest fallback names the 36 mm driver. FOUNDER_DECISIONS_REVC.md says 17 g (2505 to 2522 g). New budgets.py checks (K-6) on the candidate's MASTER_SPEC: FAIL, 6 failures; on the rebuilt one: PASS.

### A6 Checks that missed wrong values: fixed

- Every result file now carries a spec stamp (sha256 of the simulation's inputs); `make_report.py` fails on a stale or unstamped result; `tests/test_stamp.py` checks it.
- `revc_claims.py` has one safety row per figure the spec quotes from results (20 rows); the first full run showed they work: 6 rows failed until the spec quoted the new results.
- CAD envelope FAILs over 3 mm; sitting side tip FAILs more than 0.3 deg above the model.

Mutation re-test (`tools/mut_run.sh`; each mutated spec swapped in, then the final spec restored and byte-compared):

| Mutation | budgets.py | CAD check | Drawings | Sim report (make_report) | Sim tests | Audit result before | Now |
|---|---|---|---|---|---|---|---|
| m1 keel front screw (40, 3) | FAIL (2) | FAIL (keel screw access, plate features) | FAIL (keel plates) | rc 0 (not a sim input) | 42 passed | budgets WARN only | caught |
| m2 forward speed 0.20 m/s | FAIL (2) | - | pass | rc 1: 50 of 51 results stale | 1 failed (41 passed) | budgets only | caught (3 checks) |
| m3 side cliff sensor y 80 mm | FAIL (2) | - | pass | rc 1: 50 of 51 stale | 1 failed | budgets only | caught (3 checks) |
| m4 width 190 mm | PASS | FAIL (envelope, 14.4 mm off) | FAIL (overall width) | rc 0 (not a sim input) | 42 passed | CAD WARN, drawings FAIL | caught (2 checks) |
| m5 stated forward margin 18 mm | PASS | - | pass | rc 1: unlisted safety row "the spec quotes cliff_only_worst = 18.0; the results give 15.5" | 3 failed (39 passed) | **nothing** | caught |
| m6 TALL allowed on slopes | PASS | - | pass | rc 1: 50 of 51 stale | 1 failed | **nothing** | caught |
| m7 knock cap 0.60 N-m | PASS | - | pass | rc 1: 50 of 51 stale | 1 failed | **nothing** | caught |
| m8 side tip sitting 23.5 deg | FAIL (2) | FAIL (side tip, spec above the model) | pass | rc 0 (not a sim input) | 42 passed | budgets FAIL, CAD WARN | caught (2 checks) |
| m9 keel front screw x 60 | FAIL (2) | FAIL (keel) | FAIL (keel plates) | rc 0 | 42 passed | budgets FAIL | caught (3 checks) |

All nine wrong values are now caught by at least one check; the three that passed everything before (m5, m6, m7) fail the simulation report. After the test the final spec was restored and byte-compared (equal) and make_report re-run on it: rc 0. Note what the stale-result check means in practice: any change to a simulation input (m2, m3, m6, m7) is refused until the simulations are run again; it does not say whether the new value is safe. That is the intent: no result can be quoted for a spec it was not run with.

### A7 Keel exemption: fixed

`REVC_KEEL_CHANGES_AWAITING_APPROVAL` now maps each path to its approved value; a new check ties `x`, `y` and `y_rear` to the four positions. Mutation m1 (front screw at (40, 3)) now FAILs budgets (see A6 table). The exemption still keys on revision "C..." until the lead approves; APPLY step 1 then renames it, and it no longer accepts other values.

### A8 Finer grid: fixed

`forward_fine` now runs start offsets to 10 mm: forward 15.53 mm, depth fault 12.16 mm (start 10 mm). The audit's finer grid re-run here (`tools/attack.py fine`, 0.5 deg and 1 ms): forward 15.47 mm (2610 runs), depth fault 11.98 mm (910 runs), identical to the audit. The spec now quotes the lower figures, rounded down: 15.4 mm and 11.9 mm.

### A9 Sensitivities: limited, stated

`cliff.desk_assumptions` states the rating: square edge, tyre friction 0.3 or more. New block `stability.edge_outside_rating_mm` (all closest to where the flat top ends; no falls):

| Case | 0.15 m/s | 0.14 m/s | 0.13 m/s |
|---|---|---|---|
| 45 deg chamfer 0.5 mm | 15.76 | 16.09 | 16.10 |
| chamfer 1 mm | 15.26 | 15.59 | 15.60 |
| chamfer 2 mm | 14.26 | 14.59 | 14.60 |
| chamfer 3 mm | 13.26 | 13.59 | 13.60 |

Slowing down does not cure a 2 mm or larger chamfer: at lower speed the worst case moves to the side sensors near 90 deg. Friction 0.25: 1.99 deg forward 15.65 to 16.07 mm, depth fault 10.98 to 13.07; 6.9 deg downhill with slope caps 14.26 mm (rule 15). Delay and beam width stay on the week-7 bench gate (unchanged). The founder page now says the forward margin is about 0.5 mm. Cost: a user-guide line; the week-7 bench adds a 3 mm chamfered edge.

### A10 Push near an edge: limited (rule, not simulated)

`cliff.stationary_trip` defines the parked response (wheels held at zero, CLIFF raised, no drive toward the tripped row, a stern trip drives forward away). `auditfix_attack.py shove` (5 N, standing, hard-cap mass, 15 mm from the edge): friction 0.5 moved 0.14 to 2.18 mm, never fell; friction 0.3 pushed off in 5 of 12 cases (45 and 90 deg for 1 s and 3 s, 180 deg for 3 s). The hubs cannot resist a sideways push on a slippery desk; this is stated in the rule and in `edge_outside_rating_mm`, not cured. The response itself is not simulated.

### A11 Knock with a stiffer tip: limited (bench-gated)

`knock.bench_gate`: measure the bill-tip stiffness at week 7; the knock stays off until impact <= 12 N and held <= 8 N at the measured value. `auditfix_attack.py knock`: 12 mm surface, 3x stiffer 9.08 / 7.80 N; 10 mm surface, 10x stiffer 12.9 / 7.88 N; 15 mm 7.64 / 7.58 N (same as the audit). Recorded in `stability.knock_stiffer_tip_N`.

### A12 Derived figures: fixed

Full run at 2522 g; derive_dyn.py differs from `derived_dyn_final.json` in 11 of 70 values (spin 14.8 -> 15.2, spin on slopes 12.9 -> 13.0, arcs 18.0 -> 17.9, arcs on slopes 17.3 -> 17.5, depth fault 12.7 -> 12.2, spin by case). All are written back by the derived patch, and the K-10 rows check them. All rows meet their rules.

### A13 Side-tip wording: fixed

`cad/check.py` no longer calls the figure "conservative"; it reports "The spec figure is 0.10 deg above the model" (PASS, allowed 0.3). `cad/tip.py`: 21.59 / 24.48 / 21.98 deg (sit / stand / tall). The spec keeps 21.7 deg, the budgets.py figure.

## Checks changed (stricter unless said)

K-5 keel exemption by value; K-6 parts-table and speed prose checks; K-7 CAD envelope FAIL over 3 mm; K-8 CAD side tip FAIL over +0.3 deg; K-9 stale results fail the sim report; K-10 claim rows for every quoted figure. **One loosening:** K-11, APPLY's derive_dyn comparison goes from "equal" to "within 0.5 mm" (the audit's recommendation; K-10 enforces it in code). No rule threshold was changed and no model was tuned.

## What I did not do

- No hardware. Beam width, edge-to-brake time, friction, tip stiffness are model assumptions.
- The stationary cliff-trip response and the 200 ms start settle are not simulated. The wheel hold is simulated with exact hip and pitch rates (no encoder or gyro lag).
- The tail-contact travel under the hold (up to 6.04 mm from TALL) is stated, not cured.
- The protocol test suite with new vectors was not run (gen_vectors still stops; protocol team's fix). The firmware was not compiled. No other team's folder was edited.
- The keepout sweep (`KO_MARGIN=2 keepout.py`, about 19 min) was not re-run: nothing in this lane changes the geometry.
- `torque_checks.wheels` still uses 2505 g (as the candidate stated).

## Files

In `design/rev-c/`: `spec.json`, `MASTER_SPEC.md`, `budgets.py`, `budgets-report.txt`, `proposals/auditfix.patch.json`, `proposals/auditfix_sim.diff`, `proposals/auditfix_cad.diff`, `tools/build_auditfix_patch.py`, `tools/merge_master.py`, `APPLY.md`, `CHANGES.md`, `FOUNDER_DECISIONS_REVC.md`, the response section in `AUDIT.md`, and `evidence/auditfix/` (result JSON, logs, the attack and mutation scripts).
