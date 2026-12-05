# Audit of the revision C candidate

Audit lane, 2026-12-04. Independent and adversarial: I designed none of revision C. Private copy: `scratchpad/revc/audit/robot` (design, cad, drawings and sim copied with tar from the repository; protocol, brain and persona copied to `scratchpad/revc/audit/ripple` for the ripple check only). Every number below comes from a command run in this lane; the logs are in `scratchpad/revc/audit/logs/` and the new cases in `scratchpad/revc/audit/results_audit/`. The attack script is `scratchpad/revc/audit/tools/attack.py`. Nothing was tested on hardware. The official spec files and the other teams' folders were not touched; nothing was committed.

## Verdict: sound after fixes

## In short (for the founder)

- **What holds up.** Every result the designers quote that I re-ran came out the same or within a hair:
  - the budget check passes (2522 g design mass, 4 warnings);
  - the 3D model passes 32 of its 33 checks (the other is an old warning);
  - the four keel screws can be reached;
  - the head nods its full range;
  - the neck and head are clear of each other with 2 degrees to spare;
  - all 155 drawing checks pass (once the missing install step is added);
  - the robot never fell off a desk in any run at its own speed limits.
- **What is wrong, in order of importance:**
  1. **Changing pose next to an edge moves the wheels.** Standing up, sitting down or rising to tall moves a wheel up to 14 mm along the desk without any driving. Near an edge this uses up the safety distance: in the model a wheel ended 1 to 5 mm from the edge (the rule is 10 to 15 mm). Nobody simulated it, and no rule stops it. The robot's own edge reflex ends with "sit", which moves the tail wheel 11 mm backwards.
  2. **The first 0.2 seconds on a slope are not covered.** The slower slope speeds start only after the slope has been seen for 0.2 s. In that moment, on a 7 degree slope, the robot stops 14.1 mm from an edge (rule 15) and its braking margin is 1.95 (rule 2.0).
  3. **The list of changes for the other teams is incomplete.** With revision C in place, the brain refuses every "go" command (it cannot read the new distance text), and the protocol's test-vector generator crashes. Neither is on the list.
  4. **The install steps do not work as written.** One 3D-view step is missing, so the drawing check fails (it sees the old 176 mm width). A few smaller slips too.
  5. **The spec document still shows revision B's parts list** (USD 1,360.84 total, four edge sensors) and two old speeds. The founder decisions page says "10 g more mass"; it is 17 g.
  6. **The automatic checks miss some wrong numbers.** I typed nine wrong values into copies of the spec. Three passed every check, including two safety values (allowing TALL on slopes, a 50 % stronger knock). The simulation checks only re-read old result files.
- **What it costs to fix:** about two days of design and simulation work, no new parts. Items 1 and 2 need a rule change and a re-run of the edge simulations (about 2 hours of machine time each). Items 3 to 5 are text and small code fixes. Item 6 is about half a day of check code.
- **Margins are thin, as the designers say.** The main forward case clears the 15 mm rule by 0.5 mm. A sensor beam 5 degrees wider than assumed (30 instead of 25 degrees), a sensor that reacts in 80 ms instead of 60, or a desk with a 3 mm rounded edge each break the rule (no fall). The beam and the timing are already gated by the week-7 bench test; rounded edges are not.

## Findings

Severity: **major** = must be fixed before adoption; **minor** = fix or state openly; **nit** = tidy-up.

| ID | Severity | Finding |
|---|---|---|
| A1 | major | Pose changes at an edge move the wheels up to 13.9 mm; no rule covers it |
| A2 | major | The first 200 ms on a slope run with level caps; at 6.9 deg three rules are missed |
| A3 | major | Ripple list misses the brain's go parser (31 brain tests fail) and the protocol vector generator (crashes) |
| A4 | major | APPLY.md is not executable as written (missing views.py step and 5 smaller slips) |
| A5 | major | MASTER_SPEC still carries revision B text: parts list and cost, old speeds, old width note |
| A6 | major | Three of nine wrong spec values pass every check (stated margin 18 mm, TALL on slopes, knock cap 0.60 N-m) |
| A7 | minor | The keel exemption in budgets.py is by path and by revision letter, not by value |
| A8 | minor | A finer grid lowers the quoted depth-fault margin by 0.72 mm (12.7 -> 11.98 mm) |
| A9 | minor | Margins break the rule (no fall) with a 30 deg beam, 80 ms delay or a 3 mm chamfered edge; rounded edges and friction under 0.3 are not stated |
| A10 | minor | A steady 5 N push on a slippery desk can push a parked robot off; parked behaviour is undefined |
| A11 | minor | Knock force exceeds 12 N with a 10x stiffer tip (unmeasured stiffness) |
| A12 | minor | derive_dyn output differs from the quoted file in 10 of 70 values (spin and arcs not re-run after +7 g) |
| A13 | nit | Side tip sitting is called "conservative" at 21.7 deg; the model gives 21.59 deg |

### A1 (major) Pose changes near an edge move the wheels toward it

- **Statement.** Sitting, standing and rising to TALL pivot the chassis on its wheels, so a wheel moves along the desk with no drive command. No revision C rule refuses or compensates a pose change near an edge, and no simulation covers it. The cliff reflex itself ends in "sit" ("Brake at 2 m/s2, back off up to 20 mm, sit"), and slope mode and go_to lower TALL automatically.
- **Evidence** (`tools/attack.py posture`, cap mass, edge 15 mm from the nearest wheel, pose change only; friction 0.3 and 0.8 gave the same figures):

  | Change | Edge on | Wheel moves toward edge | Ends at |
  |---|---|---|---|
  | stand -> sit | tail | 11.06 mm | 3.9 mm |
  | sit -> stand | nose | 10.4 mm | 4.6 mm |
  | stand -> tall | nose | 8.96 mm | 6.1 mm |
  | tall -> stand | tail | 13.87 mm | 1.1 mm |

  The retrace worst case (17.5 mm) followed by a sit with the tail toward the edge leaves about 6.4 mm. This is arithmetic from two separate runs, not one simulated sequence.
- **Fix.** Add a rule: no pose change while any cliff sensor on the side that moves is within its trigger margin, or drive the wheels to cancel the travel during the change. Simulate the whole stop-back-off-sit sequence and pose changes at 15 mm from an edge for all four directions. Cost: one firmware rule and about 1 hour of simulation.

### A2 (major) Slope-mode entry window

- **Statement.** Slope mode starts only after the tilt has stayed over 2.0 deg for 200 ms. Until then the level caps (0.15 m/s, 2.0 m/s2 brake) apply. The candidate tests level caps only up to 1.99 deg and slope caps at 2 deg and above, so this window is untested.
- **Evidence** (`tools/attack.py window`; level caps on a slope, 60 ms, cone, both masses, friction 0.3/0.5/0.8):
  - 6.9 deg: forward 14.09 mm (rule 15), depth fault 8.06 mm (rule 10), step-brake margin 1.95 (rule 2.0).
  - 5.0 deg: forward 15.45 mm, depth fault 10.43 mm, brake margin 2.10 (all pass, narrowly).
- **Fix.** Engage the slope caps on the first reading over 2.0 deg and keep the 200 ms persistence only for leaving slope mode, or show that a robot cannot reach 0.15 m/s on a slope over about 5 deg within 200 ms. Re-run `slopes`, `brake` and `slope_turns`. Cost: one firmware rule change and about 2 hours of simulation.

### A3 (major) The ripple list for other teams is incomplete

- **Statement.** CHANGES.md lists the generated limits and the persona error, but misses breaks that appear as soon as revision C is in the shared spec.
- **Evidence** (copies in `scratchpad/revc/audit/ripple/`, run against the candidate spec):
  - `brain/risha_brain/tools/schema.py` reads `go.distance_cm` as a number range; the new value is text ("-20..100 (negative = back along ...)"). Every go call is refused with "distance_cm must be text". Brain tests: 31 failed / 652 passed (1 failed before, from the copy layout).
  - `protocol/gen_vectors.py` hard-codes speed_mm_s 200 and yaw 60 (lines 176 and 400) and stops with "value 200 outside catalogue range [1, 180]". Line 178 also builds a reverse-with-turn example that revision C forbids.
  - `protocol/gen_limits.py`: its knock pattern needed `bill tip (\d+) mm above` to match the new text, and the decision note on knock_contact_lag is stale.
  - The brain's `head_pitch_rev_b` clamp lifts automatically once the revision label starts with "C". This changes behaviour and is not mentioned.
  - Listed and confirmed: persona 1 error (full_privacy N1 -40 against tuck -38). The `gen_limits` diff, once the pattern is fixed, matches the CHANGES ripple table exactly. Firmware `gen_headers.py` runs.
- **Fix.** Add the four items to the ripple list with owners. Ask the brain team to parse the new go text and the protocol team to take vector speeds from the catalogue.

### A4 (major) APPLY.md is not executable as written

- **Evidence** (run step by step in the private copy):
  1. Step 2 does not run `cad/views.py`. With the tracked revision B views, the drawing check fails with "overall width: spec 204, CAD 176" (`logs/draw_check_staleviews.txt`). After running views.py: 155 passed, 0 failed (`logs/draw_check.txt`).
  2. Step 1 runs `merge_master.py` before the instruction to change its "candidate" wording, so the first output says "is not yet adopted" (MASTER_SPEC line 9).
  3. Step 6 runs `exp_revc.py` and then `run_all.sh`, which runs `exp_revc.py` again (about 2.5 hours twice).
  4. The eye check names `edge_margins_revB_vs_revC.png`; the script writes `edge_margins.png`.
  5. The eye check draws a 10 mm line; the forward rule is 15 mm.
  6. It says "5 files"; the two diffs patch 12.
- **Fix.** Insert `python views.py` after `build.py`, move the merge-text edit before step 1, drop the separate exp_revc run, and correct the file name, the line and the count.

### A5 (major) Stale revision B text in the merged spec

- **Evidence** (MASTER_SPEC.md built by merge_master.py from the candidate, then searched):
  - Prototype parts table still lists 4 cliff breakouts (USD 32), a group total of 494.45, a total of USD 1,360.84 and "about USD 1,565" (around lines 1069-1112). The at-a-glance row (line 49) repeats USD 1,360.84 and 1,565.
  - About line 930: "Losing floor confirmation above 0.20 m/s ... 0.20"; spec.json says 0.15.
  - Line 333: the noise test runs at 0.20 m/s; spec says 0.15.
  - Line 41: "204 ... estimate", but 204 mm is now the CAD width.
  - Spec text near line 2202: chest fallback "40 mm driver".
  - FOUNDER_DECISIONS_REVC.md says "10 g more mass". Design mass goes 2505 -> 2522 g, which is 17 g.
  - budgets.py prose checks pass with all of these present.
- **Fix.** Re-derive the parts table and total with six sensors and the outriggers, correct the four lines, and state 17 g. Add a budgets prose check that the BOM total matches the BOM rows.

### A6 (major) The checks do not notice some wrong spec values

- **Statement.** I put nine wrong values into copies of the candidate spec and ran every check on each. Three wrong values were caught by nothing: a stated edge margin of 18 mm, TALL allowed on slopes, and a knock cap of 0.60 N-m. The simulation tests and the report read their results from files made earlier, so they never see a spec change unless someone re-runs the simulations. They also never check that the spec's quoted margins match the results.
- **Evidence** (`tools/mutate.py`; budgets.py, `cad/check.py` with RISHA_SPEC, `drawings/check.py` with RISHA_SPEC, and in `sim/` pytest, revc_claims.py and make_report.py with the mutated spec swapped into the private copy and then restored; `logs/sim_mutations.txt`, `logs/cad_mutations.txt`):

  | Mutation | budgets.py | CAD check | Drawings | Sim tests and report |
  |---|---|---|---|---|
  | m1 keel front screw (40, 3) | PASS, 1 extra WARN | not run | not run | not run |
  | m2 forward speed 0.20 m/s | FAIL | - | - | 39 passed, report rc 0 |
  | m3 side cliff sensor y 80 mm | FAIL | - | - | 39 passed, report rc 0 |
  | m4 width 190 mm | PASS | WARN only (14.4 mm off) | FAIL (4) | 39 passed, report rc 0 |
  | m5 stated forward margin 18 mm | PASS | - | - | 39 passed, report rc 0 |
  | m6 TALL allowed on slopes | PASS | - | - | 39 passed, report rc 0 |
  | m7 knock cap 0.60 N-m | PASS | - | - | 39 passed, report rc 0 |
  | m8 side tip sitting 23.5 deg | FAIL | WARN only | - | - |
  | m9 keel front screw x 60 | FAIL | - | - | - |

  m6 and m7 are safety values: the candidate's own evidence shows TALL slides at 9.0 deg (C-58), and the knock cap sets the contact force.
- **Fix.** Stamp each result file with the spec values it was run with (speeds, caps, poses allowed, knock profile) and make make_report fail when they differ from the current spec. Add revc_claims rows that compare the spec's quoted margins (edge_stop_margin_mm and the knock figures) with the results. Turn the CAD envelope and side-tip WARNs into FAILs above a stated tolerance.

### A7 (minor) Keel exemption by path

- **Evidence** (`tools/mutate.py`, budgets.py on mutated specs): keel front moved to (40, 3) passes with only a WARN (m1). The y = 16 mm value is not cross-checked against the hole positions. Moving x to 60 does FAIL (m9). The exemption `REVC_KEEL_CHANGES_AWAITING_APPROVAL` is active whenever the revision starts with "C", so it stays after adoption.
- **Fix.** Pin the exemption to the exact approved values, and remove it once the keel change is approved.

### A8 (minor) A finer grid moves the quoted margins

- **Evidence** (`tools/attack.py fine`; 0.5 deg angle steps, 1 ms phase steps, start offsets to 10 mm):
  - forward: 15.47 mm at 51.5 deg (quoted 15.5);
  - depth fault: 11.98 mm at 0 deg, start 10 mm (quoted 12.7). That is 0.72 mm lower, more than APPLY's 0.5 mm tolerance. The candidate grid stopped at a 6 mm start offset.
- **Fix.** Quote the finer-grid figure, or extend `forward_fine` to 10 mm offsets.

### A9 (minor) Sensitivities that cross the rule

- **Evidence** (`tools/attack.py delay cone chamfer friction slope`; all worst over both masses and frictions 0.3/0.5/0.8; no case fell):

  | Case | Forward (rule 15 mm) | Depth fault (rule 10 mm) |
  |---|---|---|
  | Delay 70 ms | 15.34 | 11.01 |
  | Delay 80 ms | 14.03 | 9.21 |
  | Beam cone 30 deg | 14.21 | 10.81 |
  | Beam cone 35 deg | 12.25 | 8.49 |
  | Beam cone 40 deg | 10.43 | 6.15 |
  | 45 deg chamfer 3 / 6 / 10 mm (to where the flat top ends) | 13.26 / 10.26 / 6.26 | 9.81 / 6.81 / 2.81 |
  | Friction 0.25, level | 16.0 | 11.9 |
  | Friction 0.25, 1.99 deg slope | 15.65 to 16.07 | 10.98 to 13.07 |
  | Friction 0.25, 6.9 deg downhill, slope caps | 14.26 | - |

  Delay and beam width are bench-gated in the spec. Rounded edges and friction below 0.3 are not mentioned. The founder is not told that the main forward case clears the rule by 0.5 mm.
- **Fix.** State the chamfer and friction limits in the spec ("square edge, friction 0.3 or more"), add a 3 mm chamfer row, and say the forward margin is 0.5 mm in the founder summary.

### A10 (minor) A push near an edge

- **Evidence** (`tools/attack.py shove`; standing, cap mass, nearest wheel 15 mm from the edge, 5 N on the chassis toward the edge, 0/45/90/180 deg):
  - friction 0.5: moves 0.1 to 2.2 mm, never falls;
  - friction 0.3, 0.2 s push: moves 2.1 to 7.0 mm;
  - friction 0.3, 1 s at 45 or 90 deg and 3 s at 45/90/180 deg: pushed off, 5 of 24 cases.
- **Fix.** Define what the robot does when a cliff sensor trips while it is parked (for example, drive away from the edge). Today nothing in the spec covers a stationary trip.

### A11 (minor) Knock force with a stiffer bill tip

- **Evidence** (`tools/attack.py knock`, revision C profile: 25 mm approach, 0.40 N-m cap):
  - 12 mm high surface, tip 3x stiffer: peak 9.08 N, held 7.80 N;
  - 10 mm high, tip 10x stiffer: peak 12.9 N, over the 12 N limit;
  - 15 mm high: 7.64 / 7.58 N.
  The tip stiffness is an estimate; nothing has been measured.
- **Fix.** Add a bench measurement of the bill tip stiffness to the week-7 gate, and re-run the knock at the measured value.

### A12 (minor) derive_dyn output is not "equal" as APPLY expects

- **Evidence** (`sim/derive_dyn.py` after a full `run_all.sh` at 2522 g): 10 of 70 values differ from `evidence/reconcile/json/derived_dyn_final.json`. Turn on the spot level 15.2 mm (quoted 14.8), on slopes 13.0 (12.9); arcs 17.9 (18.0); arcs on slopes 17.5 (17.3); 45 ms ray 19.3 (19.6). The candidate's spin and arc result files are dated 06:48, before the +7 g reconcile; the reconcile re-ran only brake and knock. All rows still agree with their rules.
- **Fix.** Re-run spin, arcs and slope_turns at 2522 g, update the quoted figures, and give APPLY a tolerance (0.5 mm) instead of "equal".

### A13 (nit) Side tip wording

- **Evidence** (`cad/tip.py`): side tip sitting 21.59 deg. The spec calls 21.7 deg "conservative", but it is 0.11 deg higher than the model.
- **Fix.** Quote 21.6 deg or drop "conservative".


## What reproduced

Set-up from clean: tar copy of design, cad, drawings and sim; candidate spec.json, MASTER_SPEC.md and budgets.py put in place; `mech_cad.diff` (-p1) and `dyn_sim.diff` (-p2) applied with no rejects. `apply_patch.py` selftest PASS, and rebuilding spec.json from revision B with revc.patch.json (194 operations) then reconcile.patch.json (37) gives a file identical to the candidate.

| Item | Candidate says | My run | Script | Same? |
|---|---|---|---|---|
| Budgets | PASS, 4 WARN | 387 PASS / 4 WARN / 0 FAIL; mass 2522 g design, 2379 g roll-up | budgets.py | yes |
| CAD build | 67 parts, 0 invalid | 67 parts + 24 Wade, 0 invalid | cad/build.py | yes |
| CAD check | 32 PASS, 1 WARN | 32 PASS / 1 WARN / 0 FAIL; envelope 262.0 x 204.4 x 308.8 mm | cad/check.py | yes |
| Keel screws reachable | none blocked | "screw tips meet: nothing" | cad/check.py | yes |
| Expressive poses | 15/15 | 15/15 | cad/expressive.py | yes |
| Bow cliff cone | clear | clear | cad/cliff.py | yes |
| Tip angles | side tip sitting 21.59 deg at 2379 g (tip.json) | 21.59 / 24.48 / 21.98 deg (sit / stand / tall worst) at 2379 g | cad/tip.py | yes |
| Head margin | H2 -36..+41, none blocked | H2 -36..+41, 0 of 2450 blocked | cad/margin.py | yes |
| Wade keel | PASS 4/4 | PASS 4/4 | cad/wade_keel.py | yes |
| Keepout, 2 deg margin | 0 blocked | 156 cells, 9828 samples, 0 blocked (1129 s) | cad/keepout.py KO_MARGIN=2 | yes |
| Drawings | all pass | 155 passed / 0 failed after views.py (fails without it, A4) | drawings/make_all.py, check.py | yes, with A4 |
| Forward 0.15 m/s | 15.5 mm | sweep 16.2; fine grid 15.53 mm | exp_revc straight, forward_fine | yes |
| Depth fault 0.18 m/s | 12.7 mm | 12.8; fine 12.71 mm | exp_revc | yes (but A8) |
| Depth rule working | 16.2 mm | 16.2 mm | exp_revc | yes |
| Retrace reverse | 17.5 mm | 17.5 mm | exp_revc retrace | yes |
| Arcs 30 deg/s | 18.0 mm | 17.9 mm | exp_revc arcs | 0.1 mm lower |
| Turn on the spot, level | 14.8 mm | 15.2 mm | exp_revc spin | 0.4 mm higher (A12) |
| Turn on the spot, slopes | 12.9 mm | 13.0 mm | exp_revc slope_turns | yes |
| Brake margin, level / 1.99 / 2 deg | 2.48 / 2.325 / 2.583 | 2.475 / 2.325 / 2.583; worst 2.139 at 7 deg | exp_revc brake | yes |
| Held slope, friction 0.3 / 0.4 / 0.5 | 9.25 / 12 / 14 deg | 9.25 / 12.0 / 14.0 deg | exp_revc hold | yes |
| Knock | 8.12 N impact, 7.81 N held | 8.12 / 7.81 N | exp_revc knock | yes |
| Information rows (refused moves) | reverse 6.1, tall 12.7 mm | 6.1 / 12.7 mm | run_all | yes |
| Sim report | 1 safety row disagreeing, listed | 1 listed, 0 unlisted, 0 stale | make_report.py | yes |
| Sim tests | 39 passed, 2 xfailed | 39 passed, 2 xfailed | pytest | yes |
| revc_claims | 28 rows | 28 rows, same verdicts; 6 figures differ by 0.1-0.4 mm | revc_claims.py | yes |
| derive_dyn | equal to derived_dyn_final.json | 10 of 70 values differ (A12) | derive_dyn.py | no |
| gen_limits ripple | the CHANGES ripple table | identical once the knock pattern is fixed (A3) | protocol/gen_limits.py (copy) | yes, with A3 |
| Firmware headers | regenerate | gen_headers.py runs | firmware gen_headers.py (copy) | yes |

No simulated run at the revision C limits fell off the desk.


## Adversarial cases the designers did not run (tools/attack.py)

All runs use `exp_glide.cliff_run` (cone beam, 60 ms unless stated, design and hard-cap mass, friction 0.3 / 0.5 / 0.8, several sensor phases). Figures are the closest approach of a wheel centre to the edge, worst case. Rule: 15 mm forward, 10 mm with a single sensor fault.

| Case | Result | Verdict |
|---|---|---|
| Finer angle and phase grid (0.5 deg, 1 ms, start to 10 mm), 2610 + 910 runs | forward 15.47 mm; depth fault 11.98 mm | passes; depth fault 0.72 mm under the quote (A8) |
| Tightening arc, yaw 1 -> 30 deg/s, 936 runs | worst 17.01 mm, no falls | passes |
| Pose change at an edge (no driving) | wheel moves 9.0-13.9 mm; ends 1.1-6.1 mm from the edge | fails (A1) |
| Reverse right after being placed | not simulatable here: the firmware clears the retrace allowance on pick-up; the candidate's `backoff` and `placed_forward` cover the rest | not checked |
| 5 N shove, wheel 15 mm from the edge | friction 0.5: 0.1-2.2 mm moved; friction 0.3, 1-3 s: pushed off in 5 of 24 | fails at low friction (A10) |
| 45 deg chamfer 3 / 6 / 10 mm | forward 13.26 / 10.26 / 6.26 mm to the flat top | fails from 3 mm (A9) |
| Mass +10 % (3025 g), centre of mass moved +/-10 mm | forward 16.03-16.16, depth fault 12.48-13.03 mm | passes |
| Delay 70 / 80 ms | forward 15.34 / 14.03; depth fault 11.01 / 9.21 mm | fails at 80 ms (A9; bench-gated) |
| Beam cone 30 / 35 / 40 deg | forward 14.21 / 12.25 / 10.43 mm | fails from 30 deg (A9; bench-gated) |
| Friction 0.25, level | forward 16.0, depth fault 11.9 mm | passes |
| Friction 0.25, 1.99 deg slope | forward 15.65-16.07, depth fault 10.98-13.07 mm | passes |
| Friction 0.25, 6.9 deg downhill, slope caps | forward 14.26 mm | fails by 0.7 mm (A9) |
| Slope 5 / 6.9 deg inside the 200 ms entry window (level caps) | forward 15.45 / 14.09; depth fault 10.43 / 8.06 mm; brake margin 2.10 / 1.95 | fails at 6.9 deg (A2) |
| Knock on a 12 mm surface, stiffer tip | 9.08 N peak; 10 mm with a 10x stiffer tip 12.9 N | fails only at 10x stiffness (A11) |
| Soft or tilted knock surface | soft modelled as 0.3x tip stiffness: 7.68 / 7.55 N; tilt not modelled | partly checked |
| One wheel motor at half strength | forward 16.15-16.36, depth fault 12.89-12.93 mm | passes |
| Head poses at every corner of the safe range plus 2 deg | keepout with a 2 deg margin: 0 of 9828 samples blocked | passes |

Raw results: `scratchpad/revc/audit/results_audit/*.json`; log `scratchpad/revc/audit/logs/attack.txt`.


## Checking the checks (step 4)

Nine wrong values were written into copies of the candidate spec (`tools/mutate.py`) and every relevant check was run on each. The full table is in A6. Summary: budgets.py caught 4 of 9 (m2, m3, m8, m9); the drawing check caught the width (m4); the CAD check only warned (m4, m8); the simulation tests and report caught none of the six I gave them (m2 to m7). Three mutations (m5 stated margin, m6 TALL on slopes, m7 knock cap) passed everything. After the test the candidate spec was restored and compared byte for byte.


## Honesty and completeness (step 5)

**Findings that needed a spec change: each one is cured or openly carried.** I traced every item to a CHANGES.md row and checked the row against spec.json.

| Review finding | Candidate change | State |
|---|---|---|
| M1 | C-1 (keel front screws; hard-limit change awaiting approval) | carried openly (see A7 on how the exemption is coded) |
| M2 | C-3 | cured (head range -36..+41 reproduced) |
| M3 | C-8 | cured |
| M11 | C-14 | carried: wording still says "conservative" (A13) |
| D1 | C-17 (six cliff sensors) | cured in simulation; beam width bench-gated |
| D2 / F1 | C-22, C-25 (retrace only, travel standing) | cured, relying on firmware refusals that are not simulated |
| D3 | C-27, C-58 | cured (held slopes 9.25 / 12 / 14 deg reproduced; TALL refused) |
| D4 | C-20 | cured |
| D5 | C-28 (knock) | cured at the nominal tip (A11 for stiffer tips) |
| D6 | C-26, edge_slope | cured on the slope-mode side; entry window open (A2) |
| D8 | C-26 | cured |
| D9 | C-29 | cured (margins restated; A8, A12 for small differences) |
| F6 | C-42 and founder decision 17 | carried openly |
| F10 | C-32, C-33 | cured |
| P4 to P10 | C-9 to C-16, C-53, K-2 | cured or carried as stated |

**Costs.** Each change row has a cost column, and FOUNDER_DECISIONS_REVC.md states the money, speed and width costs. Two costs are understated or missing: the mass increase is 17 g, not "10 g" (A5), and the thin forward margin (0.5 mm over the rule) is not told to the founder (A9).

**Ripple list.** Checked by running the generators against the candidate in copies: `protocol/gen_limits.py` (matches the table once its knock pattern is fixed), `firmware gen_headers.py` (runs), brain tests (31 new failures, not listed), `protocol/gen_vectors.py` (crashes, not listed), persona validator (1 error, listed). See A3.

**APPLY.md.** Executed step by step in the private copy. It works only with the fixes in A4; its derive_dyn expectation fails (A12).

**Stale text.** See A5. budgets.py prose checks do not catch any of it.

**Loosened checks.** No numeric tolerance in budgets.py, cad/check.py or the sim tests was widened (check.py is unchanged from revision B; I diffed it). These checks changed scope, each declared in CHANGES.md:
- three strict xfails in the sim tests became conditional (side cliff sensors present, revision C knock profile, poses_allowed named), so they now pass instead of expecting failure;
- the reversing assertion became "information only" because revision C refuses that move;
- held-slope rows cover SIT and STAND only; refused modes became information rows;
- brake rows use 1.8 m/s2 on slopes and drop TALL;
- K-2 moved to the depth-sensor basis; K-3 has the keel exemption (A7);
- the known-conflicts proposal pattern now accepts C-n numbers.
All of these depend on firmware refusals (no reverse into unseen floor, no TALL on slopes, travel standing only) that no simulation exercises. Pre-existing loose spots that A6 and A13 expose: the CAD envelope check is only a WARN above 1.5 mm, and the side-tip check allows the "conservative" figure to be 0.3 deg above the model.


## What I did not check

- Nothing was tested on hardware. Beam width, edge-to-brake time, tip stiffness and friction are all model assumptions.
- Reversing right after being placed: not simulated. The rule that clears the retrace allowance on pick-up lives in firmware.
- The full stop-then-sit sequence at an edge (A1) was computed by adding two runs, not simulated as one sequence.
- Tilted knock surfaces were not modelled; a soft surface only as a lower tip stiffness.
- Head poses at the corners of the safe range plus 2 deg were checked only through the keepout sampling at a 2 deg margin (9828 samples), not pose by pose.
- The protocol test suite with regenerated vectors was not run (the vector generator crashes, A3). The firmware was not compiled.
- The brain failures were counted, not diagnosed beyond the go parser.
- A CAD rebuild with the m1 keel mutation was not run.
- Simulation of the slope-entry window used a fixed tilt; the robot's real tilt filter and the 200 ms timer were not modelled.


## Response to findings

Audit-fix lane, 2026-12-05. Full detail, commands and figures: `evidence/AUDIT-FIX.md`; changes C-62 to C-73 and checks K-5 to K-11 in `CHANGES.md`; spec operations in `proposals/auditfix.patch.json` (28). Every figure below comes from the audit-fix lane's own runs (one full `run_all.sh` at 2522 g from empty results, `tools/auditfix_attack.py`, the CAD and drawing chain, `tools/mut_run.sh`). Nothing was tested on hardware.

| ID | State | Evidence |
|---|---|---|
| A1 | **fixed, with a stated limit** | New rule `posture.wheel_hold`. `exp_revc.py pose_change`, 15 mm from an edge: stand -> sit moves a wheel 1.14 mm toward it (11.05 without the hold), sit -> stand 0.37 (10.27), stand -> tall 0.06 (8.78). Full sequences, one run each: forward edge stop, back-off, sit, stand, tall, stand: closest 16.71 mm (rule 15); retrace stop and the same poses 29.09 mm (rule 10). Limit: from TALL the tail contact still moves 4.92 mm (to stand) and 6.04 mm (reflex sit), ending 8.94 mm from an edge behind, on the desk; without the hold the reflex sit from TALL put the tail 11.29 mm over the edge |
| A2 | **fixed** | Slope mode on the first reading (persistence 0, 500 ms to leave, 200 ms start settle). `exp_revc.py slope_entry`: starting on 2 / 5 / 6.9 deg 16.7 / 16.6 / 16.6 mm; rising slope 16.66 mm worst of 672 runs, 0 falls (rule 15); brake margin before the first reading 2.25 at 3.04 deg (rule 2.0) |
| A3 | **fixed in the spec; listed for the other teams** | `go.distance_cm` "-20..100". Brain tests (copy): candidate 14 failed / 842 passed, fixed spec 9 / 847, revision B 6 / 850; the 3 above baseline are intended revision C behaviour (reverse clamp -20, head range lift). Protocol (copy): gen_limits with the knock pattern fixed writes limits.json, 0 inconsistencies; gen_vectors still stops (line 411, revision B example values). Four ripple rows with owners added |
| A4 | **fixed** | APPLY.md: views.py, label-driven merge, one run_all, plot name and 15 mm line, 12 files, audit-fix diffs and patch, 0.5 mm tolerance; also the missing `revc_spin_65_slope7_rejected.json` for `plot_revc.py`. Private copy: CAD check 32 PASS / 1 WARN / 0 FAIL; drawings 155 passed / 0 failed |
| A5 | **fixed** | merge_master rebuilds the parts table (USD 1,376.84, budget 1,580), the at-a-glance row, the 0.15 m/s texts, the width line; chest fallback 36 mm; founder page 17 g. New budgets prose checks: 6 FAIL on the candidate MASTER_SPEC, PASS on the rebuilt one |
| A6 | **fixed** | Spec stamp in every result, stale results fail the report, claim rows for 20 quoted figures, CAD envelope and side-tip FAIL. Mutations re-run on the fixed spec: all 9 caught; m5 (margin 18), m6 (TALL on slopes), m7 (knock 0.60) now fail make_report; m4 and m8 FAIL the CAD check |
| A7 | **fixed** | Exemption pinned to the approved values plus a pattern spacing check: m1 (40, 3) now FAILs budgets (2 failures) |
| A8 | **fixed** | forward_fine to 10 mm offsets: 15.53 / 12.16 mm; finer grid re-run: 15.47 / 11.98 mm; spec quotes 15.4 and 11.9 |
| A9 | **limited (stated)** | `cliff.desk_assumptions` (square edge, friction 0.3 or more). Chamfer at 0.15 m/s: 0.5 / 1 / 2 / 3 mm give 15.76 / 15.26 / 14.26 / 13.26 mm; slower speeds do not cure 2 mm or more. Friction 0.25, 6.9 deg downhill 14.26 mm. Founder told the forward margin is 0.47 mm over the rule |
| A10 | **limited (rule, not simulated)** | `cliff.stationary_trip`. Shove 5 N: friction 0.3 pushed off in 5 of 12 cases (1 s or longer); friction 0.5 never. The sideways push on a slippery desk is stated, not cured |
| A11 | **limited (bench-gated)** | `knock.bench_gate`: knock off until the measured tip gives <= 12 N impact. Re-run: 10x stiffer tip 12.9 N, 3x 9.08 N |
| A12 | **fixed** | Full run at 2522 g; 11 of 70 derived values differed (spin 15.2, arcs 17.9, depth fault 12.2 ...); all written back; quoted-figure rows agree |
| A13 | **fixed** | CAD report: "The spec figure is 0.10 deg above the model" (PASS, allowed 0.3); no "conservative" |

After the fixes: budgets PASS (4 WARN); make_report rc 0 (1 listed safety row, 0 unlisted, 0 of 51 results stale); sim pytest 42 passed, 2 xfailed; drawings 155 / 0; CAD 32 PASS / 1 WARN / 0 FAIL.

## Re-audit

Re-audit lane, 2026-12-05. I wrote neither the design nor the fixes. Private copy: `scratchpad/revc/reaudit/robot` (tar of design, cad, drawings, sim from the repository; the candidate `spec.json`, `MASTER_SPEC.md`, `budgets.py` put in `design/`; `mech_cad.diff` and `auditfix_cad.diff` with -p1, `dyn_sim.diff` and `auditfix_sim.diff` with -p2 from `robot/`, no rejects). Logs: `scratchpad/revc/reaudit/logs/`. Step-by-step record: `PROGRESS-reaudit.md`. Nothing was tested on hardware; nothing in the official spec files or the other teams' folders was edited; nothing was committed.

### Verdict: sound after fixes

### In short (for the founder)

- **The fixes hold.** I re-ran everything from scratch: the budget check, the 3D model and drawings, the full 2 h 41 min simulation and its tests, and the audit's attack cases. Every safety figure the audit-fix lane quotes came out the same, to the hundredth of a millimetre.
  - Sitting down 15 mm from an edge now moves a wheel 1.1 mm (it was 11 mm). After an edge stop, back-off and sit, the robot is 16.7 mm from the edge (rule 15 mm).
  - Starting on a 7 degree slope, the robot stops 16.6 mm from an edge (rule 15 mm).
  - The forward margin is still thin: 15.47 mm in the finest search, 0.47 mm over the 15 mm rule.
  - All nine deliberately wrong spec values from the first audit are now caught.
- **One instruction must be corrected before anyone uses it.** The install guide (APPLY.md, step 5) still tells the firmware team to start slope mode after 200 ms. That is the old rule the audit-fix removed. The spec itself is right. Fixing the line takes a minute; if it is missed, the firmware brings back the slope problem.
- **Smaller loose ends:** some spec values the simulation reads are still not checked (I changed three of them and every check passed); one line in the spec document still names the 40 mm speaker; on a sloping desk the "tall to sit at an edge" leftover is about 1 mm worse than stated (7.8 mm from the edge, no fall).
- **Cost:** no parts, no money. About an hour of text and check-script edits.

### How it was run (commands, in order)

1. Spec rebuilt from the official revision B spec with `tools/apply_patch.py` (revc.patch 194, reconcile 37, auditfix 28 operations): byte-identical to `rev-c/spec.json`. `tools/merge_master.py` on the candidate label reproduces `rev-c/MASTER_SPEC.md` byte for byte.
2. APPLY step 1 in a scratch tree (label set to "C", `merge_master.py`, `budgets.py`): no "not yet adopted" text left; `RESULT: PASS (no failures; 4 warnings)`. `budgets.py` on the candidate: PASS, 4 warnings.
3. CAD chain, nice 19: `build.py`, `views.py`, `check.py`, `expressive.py`, `cliff.py`, `tip.py`, `margin.py`, `wade_keel.py`; then the layout revision sed, `drawings/make_all.py`, `drawings/check.py -v`. The keepout sweep was not re-run: no audit fix touched geometry or joint limits.
4. Full simulation, nice 19, from empty results: `sh run_all.sh` (01:18 to 03:59), `pytest -q tests`, `derive_dyn.py`.
5. Attack cases, nice 19: the audit-fix lane's `auditfix_attack.py knock fine` (copied to scratch, unchanged) and a new case of mine, `tools/reaudit_attack.py slope_pose` (pose changes with the wheel hold on a desk sloping toward the edge).
6. Mutation re-test (`tools/mut_run.sh`): the audit's nine mutations m1 to m9 (its `mutate.py`, unchanged) plus four of mine (r10 to r13) and one more by hand (r14). Spec restored and byte-compared afterwards; `make_report.py` rc 0 on it.
7. Ripple: brain schema and brain tests in a scratch copy (system python3), protocol generators in a scratch copy.

One slip, stated: I started the simulation about one minute before the drawings check had finished, so two heavy jobs overlapped for about a minute. I stopped the simulation, cleared its partial results and restarted it from empty results once the CAD chain had finished.

### Results of the re-run

| Check | Result | Expected (APPLY / AUDIT-FIX) |
|---|---|---|
| budgets.py, candidate and adopted label | PASS, 4 warnings (395 PASS lines) | PASS, 4 warnings |
| CAD build | 67 + 24 parts, 0 invalid; assemblies 4.15 / 4.32 / 3.31 MB | same |
| CAD check | 32 PASS / 1 WARN (neck sweep) / 0 FAIL; envelope 262.0 x 204.4 x 308.8 mm PASS; side tip "spec figure is 0.10 deg above the model" PASS | same |
| tip.py | 21.59 / 24.48 / 21.98 deg | same |
| margin.py | H2 free -36 to +41; head grid 0 of 2450 blocked | same |
| Keel | 4 screws, blocked by none; wade_keel PASS | same |
| Drawings | 155 passed, 0 failed ("overall width: spec 204, CAD 204.4") | same |
| run_all.sh | rc 0; 70 claim rows, 1 safety row disagreeing (listed shelf back-off 8.6 mm); 0 unlisted; "spec stamp: 0 of 51 results run with other spec values" | same |
| sim pytest | 42 passed, 2 xfailed | same |
| derive_dyn.py | equal to `evidence/auditfix/json/derived_dyn.json` in all 83 numeric values | within 0.5 mm |
| Brain tests (copy) | revision B spec 1 failed / 1055 passed (copy layout); revision C 4 failed / 1052: the same one plus `test_posture_go_and_stop`, `test_b14`, `test_b15`, all three on the ripple list | no go refusal |
| Protocol (copy) | `gen_limits.py` stops on the knock pattern as is; with the listed pattern: 27 motion, 43 safety fields, 0 inconsistencies; `gen_vectors.py` stops ("value 200 outside catalogue range [1, 180]") | listed ripple items |

### Per-finding table

| ID | Re-audit state | My evidence (command) | Anything broken by the fix |
|---|---|---|---|
| A1 | **fixed, limit stated; the limit is quoted for a level desk only (R4)** | `exp_revc.py pose_change` (full run): with the hold stand->sit 1.14 mm, sit->stand 0.37, stand->tall 0.06, tall->stand 4.92, tall->sit 6.04 (closest 8.94); without 11.05 / 10.27 / 8.78 / 13.68 / 26.28; forward stop, back-off, sit, stand, tall, stand 16.71 mm (rule 15); retrace sequence 29.09 mm. `reaudit_attack.py slope_pose` (192 runs): desk sloping 6.9 deg toward an edge behind, tall->sit 7.84 mm, tall->stand 8.94 mm (the move slope mode itself commands from TALL), stand->sit 12.76 mm; no falls | none found |
| A2 | **fixed in the spec and the simulation; APPLY step 5 still gives firmware the old 200 ms entry (R1)** | `exp_revc.py slope_entry`: start on 2 / 5 / 6.9 deg 16.7 / 16.6 / 16.6 mm; rising slope 16.66 mm; brake before the first reading 2.25 at 3.04 deg. Mutation r12 (persistence back to 200 ms) is caught. Step brake 2.0 m/s2 on level ground (`exp_glide.pitch_over_step`): torso pitch change 0.004 deg, so the braking pitch does not start the new first-reading slope mode in the model | R1 (text) |
| A3 | **fixed** | Brain schema with the candidate spec: `go.distance_cm` is a number -20..100; -30 is clamped, not refused. Brain tests as in the table above. Protocol generators fail exactly as the ripple list says | none |
| A4 | **fixed, two small slips (R5)** | APPLY steps 1 to 3 and 6 executed in the copy and give the expected results (above) | the step 6 dry run returns rc 1 ("1 out of 1 hunk FAILED", "can't find file") because `dyn_sim.diff` patches four files twice; the real apply is clean. The "To change revision C later" code block is broken |
| A5 | **fixed, one line left (R3)** | merged MASTER_SPEC (label "C"): parts table USD 1,376.84, budget USD 1,580, six sensors, 0.15 m/s texts, width line without "estimate"; the remaining 0.20 m/s line is in the frozen revision B block (history). FOUNDER page 17 g: revision B spec 2505 g, candidate 2522 g | MASTER_SPEC line 618: "40 mm driver in 70 cc"; the spec says the 36 mm driver |
| A6 | **fixed for the main quoted margins; not complete (R2)** | m1 to m9 all caught, exactly as the audit-fix table. r13 (forward pose sequence quoted 20 mm) caught. r10 `stability.brake_decel_m_s2` 1.5 (the brake the brake runs use and the margin's denominator), r11 model tyre friction 1.2 (`torque_checks.wheels.assumed_tyre_friction`, read by gen_mjcf) and r14 (stated A1 residual tall->sit 6.04 -> 1.0, tall->stand 4.92 -> 0.5) pass every check: budgets PASS, make_report rc 0, stamp 0 of 51 stale, pytest 42 passed. `simlib.spec_stamp` also ignores `safety_limits.battery.rails_off_V` and the bill-tip `lever_mm` in `contact_forces_N` (both read by exp_glide) | none |
| A7 | **fixed** | m1 (40, 3): budgets FAIL (2), CAD FAIL, drawings FAIL; m9 x 60 the same | none |
| A8 | **fixed** | `exp_revc.py forward_fine` 15.53 / 12.16 mm (start 10 mm); `auditfix_attack.py fine` 15.47 mm (2610 runs) / 11.98 mm (910 runs); spec quotes 15.4 / 11.9 | none |
| A9 | **limited, stated** | not re-run (chamfer and friction attack, 37 min); the founder page states the 0.47 mm margin, which I reproduced (`fine`) | none |
| A10 | **limited, stated (rule not simulated)** | not re-run; `cliff.stationary_trip` present in the spec | none |
| A11 | **limited, bench-gated** | `auditfix_attack.py knock`: 3x stiffer 9.08 / 7.80 N, 10x on a 10 mm surface 12.9 / 7.88 N, 15 mm 7.64 / 7.58 N | none |
| A12 | **fixed** | full run at 2522 g; derive_dyn equal to the audit-fix output; spin 15.2 / 13.0 mm, arcs 17.9 / 17.5 mm, brake 2.48 | none |
| A13 | **fixed** | CAD check text "The spec figure is 0.10 deg above the model" (PASS); m8 (23.5 deg) FAILs the CAD check | none |

### Still open (re-audit findings)

- **R1 (major, text only).** `APPLY.md` step 5 (firmware) says "slope mode on R24, with hysteresis 2.0 deg / 200 ms on". The protocol row of the ripple list in `CHANGES.md` says "`wheels.slope_mode` (2.0 / 1.5 deg, 200 / 500 ms ...)". The spec (`persistence_ms` 0, `entry_rule`) and C-63 say the first reading. A firmware team following APPLY would undo A2. Fix: "2.0 deg on the first reading (`persistence_ms` 0), 1.5 deg / 500 ms off, 200 ms start settle" in both places.
- **R2 (minor).** The spec stamp and the claim rows still miss some simulation inputs and quoted figures (r10, r11, r14 above). Fix: add `stability.brake_decel_m_s2` (or read the brake from `wheels.brake_m_s2` only), `torque_checks.wheels`, `safety_limits.battery.rails_off_V` and the bill-tip entry of `contact_forces_N` to `STAMP_PATHS`; add claim rows for `pose_change_edge_mm.toward_edge_with_hold_mm` and `slope_entry_edge_mm.started_on_slope_by_deg`. The attack-only blocks (`edge_outside_rating_mm`, `knock_stiffer_tip_N`) are checked by nothing; say so in the spec basis or add a check.
- **R3 (minor).** `MASTER_SPEC.md` line 618: "40 mm driver in 70 cc" (spec: the 36 mm driver). `merge_master.py` does not sync it because the wording differs; add a paragraph edit and a budgets prose check.
- **R4 (minor).** The A1 leftover is quoted on a level desk only (8.94 mm). On a desk sloping 6.9 deg toward an edge behind, tall->sit ends 7.84 mm from the edge and tall->stand, which slope mode itself commands, 8.94 mm (reverse rule 10 mm; no fall; about 1.1 mm of it is creep while the model settles on the slope). Fix: quote the slope figure in `pose_change_edge_mm.basis` and the founder page, or forbid TALL within the slope settle.
- **R5 (nit).** APPLY step 6's dry run reports a failed hunk (the diff patches `derive_dyn.py`, `exp_glide.py`, `known_conflicts.py` and `tests/test_lowmu.py` twice); say "the dry run reports a failure for the second section of these four files; the real apply is clean", or merge the sections. Repair the code fence in "To change revision C later".

### Spot checks

`CHANGES.md` (five): C-62 pose-change figures 1.14 / 16.71 / 29.09 mm (reproduced); C-63 16.6 / 16.66 mm and 2.25 (reproduced); C-67 knock 9.08 / 12.9 N (reproduced); C-70 forward_fine 15.53 / 12.16 mm, fine 15.47 / 11.98 mm, spin 15.2, arcs 17.9 (reproduced); C-72 tip 21.59 / 24.48 / 21.98 deg (reproduced). Also C-69: parts total USD 1,376.84 (sum of `bom_prototype` lines; revision B 1,360.84).

`FOUNDER_DECISIONS_REVC.md` (five): 17 g (2505 -> 2522 g in the two specs); USD 16 more per prototype (1,360.84 -> 1,376.84); 16.7 mm after the edge stop, back-off and sit (16.71); 16.6 mm starting on a 7 degree slope (16.6 at 6.9 deg); 0.47 mm forward margin (15.47 mm, `fine`); knock 12.9 N with a 10x stiffer tip. Also "one metre takes 6.7 s (was 5.0)" = 1 / 0.15 and 1 / 0.20. All correct.

### What I did not do

- No hardware. The wheel hold, the stationary edge trip, the 200 ms start settle and the R24 slope figure are firmware rules; the simulation feeds slope mode the desk tilt, not a modelled R24 reading with noise.
- Not re-run: the keepout sweep (no geometry change), the chamfer, low-friction and shove attacks (A9, A10), the firmware build, the protocol tests, persona checks.
- No checks were loosened and no model or threshold was changed. My mutations and attack cases are in `scratchpad/revc/reaudit/tools/`.

## Response to the re-audit

Close-out lane, 2026-12-05. Full record, commands and logs: `evidence/CLOSEOUT.md` and `evidence/closeout/`. Spec patch `proposals/closeout.patch.json` (5 operations), simulation code `proposals/closeout_sim.diff` (4 files, applied after `dyn_sim.diff` and `auditfix_sim.diff`). Changes C-74 to C-80, checks K-12 to K-14 in `CHANGES.md`.

| Finding | What was done | Evidence | State |
|---|---|---|---|
| R1 | APPLY step 5 and the protocol and firmware ripple rows now say: on at the first reading of 2.0 deg (`persistence_ms` 0), off below 1.5 deg for 500 ms, 200 ms start settle. A search of all candidate text files found the other stale items: `cliff.bench_confirmation` margins (now 15.4 / 11.9 / 17.5 / 15.2), C-23/24/29 and DYN.md (annotated), MASTER safety table (parked edge trip, desk rating and knock bench gate rows added), revision C block, founder page A-1 ("about 11 mm, 26 mm from tall"). `proposals-mind/` keeps the old cliff action as its `old` text; not edited, flagged for whoever merges it | `stale_rules_before.txt`; budgets K-14 PASS | fixed |
| R2 | Spec reads traced in quick mode (and on full results for the report scripts): uncovered reads 129 -> 76, all 76 explained in `STAMP_NOT_READ_AS_INPUT`, 0 unexplained. Stamp adds brake decel, `torque_checks` (tyre friction), battery (rails_off_V), `contact_forces_N` (bill-tip lever) and more. Claim rows 70 -> 143, including the pose-change and slope leftovers and slope entry. Unit tests: 4 input tests fail on the audit-fix stamp and pass on the new one (7 passed). Five quoted-figure mutations caught | `coverage_verdict.txt`, `pytest_stamp_units*.txt`, `mutations_closeout.txt` | fixed; the attack-only figures (`edge_outside_rating_mm`, stiffer-tip knock) and `hips.dynamic_simulated` are still not checked automatically, and the spec says so |
| R3 | `merge_master.py` writes the fallback from `audio.fallback` (36 mm) and the stranded sentence from the spec (54 mm, was 55). Three new budgets prose checks (old MASTER: FAIL; rebuilt: PASS). `tools/stale_figures.py`: 25 hits before (2 real), 22 after, none real | `stale_figures*.txt`, `budgets_oldmaster.txt` | fixed |
| R4 | `exp_revc.py pose_change_slope`: 256 runs, 0 falls. At 6.9 deg toward the edge: tall->sit 7.84 mm, tall->stand 8.94, stand->sit 12.76, sit->stand 13.31 (level tall->sit 8.94). Matches the re-audit's `slope_pose` row for row. In the spec (`closest_with_hold_mm`), MASTER and the founder page | `json/revc_pose_change_slope.json`, `r4_runs.log` | fixed |
| R5 | `dyn_sim.diff` re-made with one section per file (same resulting tree); dry run clean (12 files, rc 0); code block repaired; step 6 says what each dry run prints | `r5_dry_run_*.log`, `sim_diff_chain_check.log` | fixed |

Not done: the full simulation was not run (task rule). Every result is stale under the wider stamp until `run_all.sh` is run once; the expected figures are in APPLY step 6. Final checks run: budgets PASS (4 warnings), patch chain and MASTER rebuild identical, quick-mode sim tests 46 passed / 2 failed (stale results by design; one quick-mode grid test that failed before too) / 2 xfailed.
