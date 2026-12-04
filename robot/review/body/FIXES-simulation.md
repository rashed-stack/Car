# Simulation fixes: findings D1 to D10 and the simulation side of F1

Date: 2026-12-04. Scope: `robot/sim` only. Progress log: `review/body/PROGRESS-fix-sim.md`.

## In plain words

- The simulation package now checks the desk edge the way the review asked: every approach angle, both travelling poses,
  forward, reverse, turning on the spot and arcs, slippery to grippy tyres, and a slower sensor. It measures the closest
  the wheel gets to the edge, not where it ends up.
- The honest result is worse than revision B said. **Reversing almost alongside a desk edge, the wheel centre goes past the
  edge: -0.3 mm standing and -3.3 mm tall** (the rule is 10 mm on the desk). Reversing square-on in the tall pose leaves 5.3
  mm. Driving forward almost parallel leaves 12.5 mm against a 15 mm rule. The model did not fall off in any run, but a
  wheel centre past the edge is the spec's own definition of tipping.
- Other rules the revision B design breaks in the model: the slope figures are about 1 degree too high (the robot slides at
  9.0 degrees on a slippery floor, not 10), the knock hits 26.3 N (limit 12 N) if the table is 10 mm higher than the sensor
  thinks, the brake margin is 1.88 on a 7 degree slope (rule 2.0), and a wider sensor beam or a slippery downhill desk costs
  more margin. 21 of 43 safety checks fail. Each one is listed openly at the top of the report and tied to a proposed spec
  change (P11 to P18).
- The report is now written from the results, so it cannot say "safe" when the numbers say otherwise. The full run fails
  (exit code 1) if a safety check breaks without being listed against a proposal.
- Cost: no parts. The full run now takes 69 minutes (4,154 s, on a shared machine; an earlier identical run took 46 minutes) instead of 3 minutes, because it does more than 10,000 edge runs (10,368 in the angle sweep alone). The tests use a quick mode and take about 12 s. Fixing the
  design itself needs the spec owner to decide P11 to P18; the firmware team then has rules to add.

## What was landed

`robot/sim` was replaced by the finished private copy (`scratchpad/revc/simfix/robot/sim`): sources, tests, results, report,
media and documents. The starting point was the previous fixer's unfinished copy (`scratchpad/fixsd/robot/sim`); I reviewed
every change in it (diff against the revision B package), kept what was sound, fixed the crash and the gaps below, and ran
everything again from scratch.

Commands (all under `nice -n 19`, one heavy job at a time, provided Python environment on PATH):

```
cd scratchpad/revc/simfix/robot/sim && sh run_all.sh        # full run, 4,154 s (69 min), exit 0
cd robot/sim && python -m pytest -q tests                    # in the repository after the copy: 35 passed, 5 xfailed (10.2 s)
cd robot/sim && python make_report.py                         # exit 0; SIM_REPORT.md byte-identical to the private copy's
```

The copy was checked with `diff -rq` (identical, caches and the MuJoCo log excluded). New files in `robot/sim`:
`known_conflicts.py`, `tests/test_claims.py`, `checks/` (lead, slowrev, instab), `results/edge_*.json`, `results/models.json`,
`results/edge_sweep.png`, `media/reverse_glancing_edge.mp4` and `.jpg`. Proposals P11 to P18 were appended to
`review/body/SPEC_CHANGES_PROPOSED.md`. Nothing in `design/`, `docs/` or the other teams' directories was touched.

## New report in numbers

121 claims: 67 agree, 1 beyond a rating, 19 not comparable, 34 disagree. 43 safety rows, 21 disagree, all 21 listed with a
proposal; 0 unlisted, 0 stale. Tests: 40 (35 pass, 5 strict expected failures, each a listed conflict).

## Per finding

Every result below is from the full run (`run_all.sh`, run 3, log in `robot/sim/VERIFICATION.md`), unless a `checks/`
script is named. "Closest" = the closest a wheel centre came to the edge at any time during the stop.

### D1 glancing edge (blocker) - measured; design fault open (P11)

- Changed: `exp_glide.cliff_run` has a placed-edge mode (the edge is put 15 mm plus the run-up distance from the first point
  of the robot to reach it, along the edge normal, on a large desk, so any angle up to 90 deg works) and arcs (`yaw_deg_s`).
  New experiment `edge_sweep`: approach angles 0 to 87.5 deg in 2.5 deg steps plus 61.25 to 88.75 deg in 1.25 deg steps
  (48 angles), standing and tall, forward at 0.20 m/s, depth-sensor fault at 0.25 m/s, reversing at 0.05 m/s; design and
  hard-cap mass; tyre friction 0.3 / 0.5 / 0.8; three sampling phases; 45 and 60 ms edge-to-brake: 10,368 runs. New
  experiment `edge_turn`: turning on the spot at 65 deg/s at every approach angle where the tail meets the edge (35 to 77.5
  deg; smaller angles would start the edge under a tyre or a sensor) and arcs forward and reversing, left and right,
  headings 0 to 90 deg in 7.5 deg steps, both poses, same friction / mass / delay set.
- Proof (`results/edge_sweep.json`, `results/edge_turn.json`), 45 ms: forward standing 12.5 mm at 88.75 deg, tall 12.7 mm at
  88.75 deg (rule 15); depth fault 12.3 / 12.6 mm at 88.75 deg (rule 10, met); **reversing standing -0.3 mm at 76.25 deg,
  tall -3.3 mm at 76.25 deg** (rule 10). 60 ms: 12.4 / 12.7 / 11.6 (at 0 deg) / 12.5 / -0.5 / -3.5 mm. Spin: standing 15.9 mm
  at 37.5 deg, tall 13.1 mm at 75 deg (60 ms: 13.5 / 11.8; rule 10, met). Arcs: forward standing 13.5 mm (rule 15),
  reversing standing 8.6 mm, tall 5.7 mm (rule 10). Nothing fell in any run.
- Not done: no design fix is simulated (P11 recommends a reverse-path rule and a study of extra sensors).

### D2 tall reversing (blocker) and F1 (simulation side) - measured; design fault open (P12)

- Changed: `cliff` reverses in every travelling pose (standing and tall); so do `edge_sweep`, `edge_turn`, `edge_cone`,
  `edge_slope`, `lowmu_cliff`. Sitting does not travel and is not an edge case.
- Proof: reversing square-on, closest 9.3 mm standing, **5.3 mm tall** (`results/cliff.json`; same at friction 0.3-0.4 in
  `lowmu_cliff`). Stern spot behind the tail wheel 18.0 / 15.2 / 13.1 mm seated / standing / tall (`checks/lead.py`; the
  spec says 18 for every pose). Slower reversing does not fix tall: 0.04 / 0.03 / 0.02 m/s give 6.1 / 6.8 / 7.5 mm
  (`checks/slowrev.py`).
- Not done: the founder documents (F1 document side) are another engineer's lane.

### D3 slope figures (major) - measured; spec figures wrong (P13)

- Changed: `lowmu_tilt` finds the first failure by bisection on slopes held 15 s (`slope_hold_run`, `slope_threshold`,
  0.25 deg). The ramped table is kept for the plot. `tests/test_lowmu.py`: a held-slope physics test, and a strict xfail
  against the spec figures.
- Proof (`results/lowmu_tilt.json`): first slide 13.0 / 11.25 / 9.0 deg at friction 0.5 / 0.4 / 0.3 (holds 12.75 / 11.0 /
  8.75), tall pose, side slope; spec 14 / 12 / 10. Ratio to the 7 deg rule 1.86 at 0.5 (spec says 2), 1.29 at 0.3. The one
  numerical-instability warning in the run is a 12 deg trial that had already slid 36 m; it fails either way
  (`checks/instab.py`).

### D4 beam width (major) - measured; spec gap (P14)

- Changed: `cliff_run(beam_half_deg=...)` models a cone that reads the desk while any part of its spot is on it (and never
  farther than the thin ray). New experiment `edge_cone` (thin ray, 15 deg and 25 deg full angle) over seven worst cases.
- Proof (`results/edge_cone.json`), ray / 15 / 25 deg: forward square 23.0 / 17.1 / 12.5 mm; forward 85 deg 14.0 / 7.6 /
  3.3; depth fault 15.4 / 8.9 / 4.7; reversing standing 9.3 / 8.8 / 6.8; tall 5.3 / 5.3 / 5.0; reversing standing 77.5 deg
  0.8 / -5.0 / -9.3. Worst under its rule: 15.0 mm (15 deg cone), 19.3 mm (25 deg cone).
- Not done: the real beam is unknown; P14 asks for a bench measurement.

### D5 knock on a higher surface (major) - measured, tested; design fault open (P15)

- Changed: `knock_tap(surface_mm=...)` records force in every phase; the knock experiment runs the revision B profile with
  the surface 10 mm lower and 0 to 12 mm higher than estimated, and a proposed profile. Tests: nominal, +10 mm (strict
  xfail), -10 mm, proposed profile, and the result rows.
- Proof (`results/knock.json`): impact at -10 / 0 / +2.5 / +5 / +8 / +10 / +12 mm = 0.0 / 6.5 / 8.5 / 8.6 / 22.2 / **26.3** /
  30.3 N (limit 12); held up to 8.47 N (limit 8). Proposed profile with a 0.40 N-m cap: at most 7.9 N impact, 7.86 N held.

### D6 slope plus edge (major) - measured; design fault open (P16)

- Changed: `cliff_run(slope_deg=...)`; new experiment `edge_slope` (forward, depth fault and reversing, standing and tall,
  friction 0.3, 0 to 9 deg down towards the edge; 7 deg also at friction 0.5 and 1.0).
- Proof (`results/edge_slope.json`): depth fault standing 15.3 / 12.4 / 10.0 / **4.7** mm at 0 / 3 / 5 / 7 deg, fell at 9;
  reversing tall 5.3 / 5.1 / 4.8 / 3.7, fell at 9. Worst under its rule: 5.2 mm at 5 deg, 6.3 mm at 7 deg.

### D7 report text and knock test (major) - fixed in the package

- Changed: `report_text.py` writes every sentence from `results/*.json` (the crash, a literal "15% of" inside a %-format
  string, is fixed); `make_report.py` exits 1 on an unlisted safety disagreement or a stale entry in `known_conflicts.py`
  (21 entries, each with a proposal id P11 to P18); `run_all.sh` runs the tests after the report and stops on the exit code.
  `tests/test_claims.py` (19 tests) checks the same and plants an unlisted conflict to prove the exit code works.
- Proof: run 3 `make_report.py`: 21 safety rows disagree, 21 listed, 0 unlisted, 0 stale, exit 0; `test_make_report_fails_on_an_unlisted_safety_conflict` passes.
  SIM_REPORT.md opens with the 21 broken rules.

### D8 brake margin on a slope (minor) - measured; design fault open (P17)

- Changed: `brake` measures the step tail lift facing down 5 and 7 deg slopes and adds two safety rows.
- Proof (`results/brake.json`): margin 2.38 level, 2.00 at 5 deg (exactly the rule), **1.88** at 7 deg (rule 2.0).

### D9 closest approach (minor) - fixed in the package; spec wording open (P18)

- Changed: every edge figure is the closest approach during the run (`min_over_run_mm`); the resting figure is kept beside
  it. `spin_edge` too.
- Proof (`results/cliff.json`), closest / at rest: forward worst 19.2 / 20.1 mm; depth fault 14.8 / 17.5; reversing standing
  9.3 / 10.1; tall 5.3 / 6.0; spin 16.7 / 17.2 (`spin_edge.json`).

### D10 rows that were "not comparable" (minor) - fixed in the package

- Reflex sit 0.963 s now compared with 0.958 s (agrees; a model row with the general 15 percent band), plus a new safety
  row: brain-lost brake + sit + motor off = 1,288 ms against the 1,500 ms deadline (agrees, no band). 90 deg/s spin 9.49 mm
  compared with the spec's 9.5 mm (agrees). The knock fault case (17.9 N) stays not comparable, as the verdict advised.

## Run time (requirement f)

Run 3, `run_all.sh` start to end: 4,154 s (69.2 min); `edge_sweep` 2,175 s, `edge_turn` 1,262 s, everything else about
12 min. Run 1 of the same code took 2,747 s (45.8 min) when the machine was quieter. Both are over 40 minutes, so the sweeps
have a quick mode (`RISHA_SIM_QUICK=1`: 4 angles, one mass, friction and phase, 45 ms only) and `tests/test_claims.py`
exercises the sweep code with a cut-down case set; `run_all.sh` always runs the full sweeps. pytest: 35 passed, 5 xfailed
in 11.8 s.

## Checks that changed (none was loosened to make a result pass)

- `claim()`: a safety row with a direction now has no tolerance band (before, 9.3 mm against the 10 mm rule read "agrees"
  under the general 15 percent band). This is stricter.
- The previous fixer had given the reflex-sit row a 5 percent band so that 0.963 s would pass against the 0.958 s budget
  term. I removed that band. The row is now a model row (general 15 percent band, as every other model row, with the
  +5 ms stated in its note), and a new safety row checks what matters: the brain-lost sit (brake 125 ms + simulated sit
  963 ms + motor off 200 ms = 1,288 ms) against the 1,500 ms deadline, with no band.
- Turning on the spot is now compared with the 10 mm rule (closest approach) as a safety row; the old comparison with the
  spec's 11.6 mm closed-form figure is replaced by a model row against the spec's simulated 17.2 mm (resting).
- `tests/test_lowmu.py`: the old slope test used the ramped tilt table with a 1 degree tolerance; it is replaced by a held-
  slope physics test and an xfail(strict) test against the spec figures (D3). `test_result_claims_agree` (every claim in
  lowmu_cliff, lowmu_tilt and spin_edge agrees) is replaced by the known-conflict check, which covers every safety row in
  every experiment, not three.
- Tests that cannot pass on the revision B design are `xfail(strict=True)` with their proposal id: they fail again if the
  problem goes away without the list being updated.

## Not done

- No design fix was simulated. Each of P11 to P17 needs a spec copy with the change and a re-run of the named experiments
  before revision C adopts it (that is the revision C team's work).
- The cone beam width, the edge-to-brake time, floor friction and every hub-motor figure are still assumptions; only a bench
  can confirm them.
- Exactly parallel travel (90 deg) is not a case: the robot never reaches the edge. The sweep stops at 88.75 deg.
- Arcs use 7.5 deg heading steps (not 2.5); the straight-line sweep, which has the finer steps, sets the worst figures.
- Turning on the spot covers approach angles 35 to 77.5 deg; outside that band the edge would start under a tyre or a
  sensor, so it is not a turning case.
- Only the new clip was rendered (`media.py reverse_glancing`); the older clips in `media/` were not re-rendered in this run.
- The founder documents and `robot/docs` are left to the documents fixer.
