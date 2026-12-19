# Verification log (sim, revision C)

Run on 2026-12-16 in a private copy of the repository (Linux x86-64, 4 shared cores, no GPU, EGL software rendering), in the
provided Python environment (mujoco 4.0.1, numpy, scipy, matplotlib, pytest), against `design/spec.json` revision C
(sha256 `7c9fa276442d314586af05a4d58c400a8ea370070bc9c825b1998711a2ce1059`). Heavy jobs ran under `nice -n 19`, one at a
time. **Nothing was tested on hardware.** Every figure in README.md and SIM_REPORT.md is from this run. The revision B log
follows below as the record ("Revision B record").

## 0. Report text only, second round (close5-body lane, 2026-12-17; the current record)

The body re-check (B104) found four wording slips in the new explanations, every figure right: rows 4 and 5 printed "(18 mm
stern lead for every pose)" as a fact (the result says "the spec states"); rows 16 to 18 said "sitting and standing first
slide at" the standing figure, but sitting slides later (`results/lowmu_tilt.json`, `held`: 10.25 / 13.00 / 15.00 degrees at
friction 0.3 / 0.4 / 0.5); rows 28 and 30 said "4.93 mm less than the starting 15 mm" (the robot is placed 14.99 mm from
the edge, `results/revc_pose_change.json`). `report_text.py` now says "the spec states an 18 mm stern lead", "standing first
slides at ... and sitting later, at ...", and "placed 14.99 mm from the edge behind, moves ... towards it". The simulation
was **not** re-run: `make_report.py` rewrote the report from the same stamped results (sha256 of all 69 files in `results/`
the same before and after). Only those 7 rows of SIM_REPORT.md changed. New test:
`test_b104_explanations_say_what_the_results_say` (4 tests in `tests/test_report_explanations.py`).

```
$ nice -n 19 python make_report.py
revc_claims: 143 rows, 1 safety rows disagree
wrote SIM_REPORT.md: {'agrees (exceeds rating)': 1, 'agrees': 214, 'disagrees': 32, 'not comparable': 25}; safety rows
  disagreeing: 1 listed with a proposal, 0 unlisted; stale list entries: 0; missing results: none
spec stamp: 0 of 52 results run with other spec values or unstamped
$ nice -n 19 python -m pytest -q -p no:cacheprovider tests
52 passed, 2 xfailed in 14.34s
```

## 0a. Report text only (close-body lane, 2026-12-17)

The body check (B4) found 24 of the 32 disagreeing rows of SIM_REPORT.md marked "No explanation written yet", and "In
short" quoting the older sweeps' refused cases (tall reversing 5.3 mm, a reversing arc 4.8 mm) and the older brake margins
(2.50 / 2.22). `report_text.py` now builds one explanation per information-only row from the row itself, its source and
the spec rule that refuses or changes the move (`explain_row`), and "In short" from the Revision C rows
(`results/revc_*.json`). The simulation was **not** re-run: the results are the stamped results of the run below
(sha256 of every file in `results/` the same before and after). New tests: `tests/test_report_explanations.py` (3).

```
$ nice -n 19 python make_report.py
revc_claims: 143 rows, 1 safety rows disagree
wrote SIM_REPORT.md: {'agrees (exceeds rating)': 1, 'agrees': 214, 'disagrees': 32, 'not comparable': 25}; safety rows
  disagreeing: 1 listed with a proposal, 0 unlisted; stale list entries: 0; missing results: none
spec stamp: 0 of 52 results run with other spec values or unstamped
$ nice -n 19 python -m pytest -q -p no:cacheprovider tests
51 passed, 2 xfailed in 10.46s
$ grep -c "No explanation written yet" SIM_REPORT.md
0
```

The same 32 rows with the same figures; the claims table and every section other than "In short" and "All 32
disagreements" are byte-identical to the 2026-12-16 report. Each new test fails when its part of the fix is removed
(mutations: explanations removed, one generic sentence for every row, the old "In short").

## 1. Code: the five revision C diffs, in the order of APPLY.md step 4

```
$ patch -p2 --dry-run < design/rev-c/proposals/dyn_sim.diff       # 12 "checking file sim/..." lines, rc 0
$ patch -p2 < design/rev-c/proposals/dyn_sim.diff                 # rc 0
$ patch -p2 < design/rev-c/proposals/auditfix_sim.diff            # dry run rc 0 (6 files), apply rc 0
$ patch -p2 < design/rev-c/proposals/closeout_sim.diff            # dry run rc 0 (4 files), apply rc 0
$ patch -p2 < design/rev-c/proposals/finalfix_sim.diff            # dry run rc 0 (1 file), apply rc 0
$ patch -p2 < design/rev-c/proposals/recheck_sim.diff             # dry run rc 0 (2 files: exp_glide.py, report_text.py), apply rc 0
```

Each dry run was made only after the diff before it was applied. Then this install's own changes (all text, none an
input of a result): `media.py` (clips follow the spec: see section 5), `report_text.py` (the report's title and first
heading name the spec revision instead of a typed "revision B"; one "In short" line on the revision C motion rules; the
media list), `plot_revc.py` (see section 4), README.md, SPEC_ISSUES.md, this file.

## 2. Full run from empty results

```
$ cd sim && rm -rf results && mkdir results && nice -n 19 ./run_all.sh      # rc 0, 9,665 s (2 h 41 min)
wrote models/risha_glide.xml          total_mass_g 2522.0; com_error_mm [0.04, 0.05, -0.0]; com_standing_mm [6.29, -0.05, 88.8]
wrote models/risha_glide_rollup.xml   total_mass_g 2379.0
wrote models/risha_wade.xml           total_mass_g 2639.9999; com z 200.29 mm (spec 201.0)
== sit_stand 3.0 s | glide20 0.8 | glide25 1.0 | turn 1.0 | brake 31.1 | thresholds 20.8 | tilt 18.6 | cliff 118.6
== edge_sweep 1822.9 s | edge_turn 924.0 | edge_cone 42.6 | edge_slope 32.7 | spin_edge 15.6 | lowmu_cliff 49.5
== lowmu_tilt 201.1 s | neck 1.1 | knock 15.7 | static 0.4 | Wade: ready 0.3 | squat 0.8 | rig 0.4 | tilt 2.2
exp_revc.py (straight 1,753 s, retrace, arcs, spin, slopes, slope entry, pose changes, back-off, brake, hold, knock pose)
revc_claims: 143 rows, 1 safety rows disagree
wrote SIM_REPORT.md: {'agrees (exceeds rating)': 1, 'agrees': 214, 'disagrees': 32, 'not comparable': 25}; safety rows
  disagreeing: 1 listed with a proposal, 0 unlisted; stale list entries: 0; missing results: none
spec stamp: 0 of 52 results run with other spec values or unstamped
48 passed, 2 xfailed in 9.33s
$ nice -n 19 python derive_dyn.py results/derived_dyn.json     # rc 0, 156 numeric values
$ nice -n 19 python plot_revc.py results/edge_margins.png results/spin.png   # rc 0 (with the two revision B inputs, section 4)
```

Revision C lines from the log (closest approach of a wheel centre, worst over mass, friction 0.3 / 0.5 / 0.8, phase):

```
straight forward      stand  worst 16.2 mm at 51.25 deg (rule 15)      straight depth_rule  stand 16.2 mm at 52.5 deg (rule 15)
straight depth_fault  stand  worst 12.8 mm at 0 deg (rule 10)          (finer grid, derive_dyn: forward 15.5, depth fault 12.2)
straight info_reverse_unrestricted 6.1 mm, info_forward_tall 12.7 mm   (cases revision C refuses; information only)
retrace (reverse back along the path), worst 17.5 mm                   arcs 17.9 mm (17.5 on slopes); spin 15.2 level, 13.0 slopes
```

## 3. Comparison with the expected figures of APPLY.md step 4 and with the final-fix lane

Every expected figure of APPLY step 4 was met: report 214 / 32 / 25 / 1 exceeds; safety rows 1 listed (C-22 back-off,
8.6 mm against 10), 0 unlisted; stamp 0 of 52; `revc_claims.py` 143 rows; pytest 48 passed, 2 xfailed; models 2522 / 2379 /
2640 g; `derive_dyn.py` 156 values, of the audit-fix lane's 83: 63 identical, 20 different, all knock rows (held 7.74 N,
impact 8.39 N); forward 15.5, depth rule 16.2, depth fault 12.2, retrace 17.5, arcs 17.9 (17.5 slopes), spin 15.2 / 13.0,
brake margin 2.48 level / 2.14 at 7 degrees, held slope 14.0 / 12.0 / 9.25 degrees, pose changes on 6.9 degrees 7.84 / 8.94 /
12.76 mm, no falls, rising slope 16.66 mm. Differences: none (0.0 mm). `grep -c "spec's 45 ms\|spec assumes 45" SIM_REPORT.md`
prints 0. The G1 sentence ("45 ms edge-to-brake (the even-loop sampling figure; the 60 ms runs cover the spec's 55 ms worst
case)") is on line 16, not 15, because this install added one "In short" line above it.

All 52 result files against the final-fix lane's run (`scratchpad/revc/final-fix/robot/sim/results`), every JSON leaf
compared: 42,892 leaves, 37 differ: 30 run times and 7 texts (the G1 wording of `edge_sweep.json`); 0 numbers. The model
is deterministic. `results/spin.png` is byte-identical to that lane's.

## 4. The revision B curves of `edge_margins.png` (found and fixed in this install)

`plot_revc.py` drew `results/edge_sweep.json` as "rev B: 0.20 m/s, thin ray". After revision C is installed that file is the
revision C run (0.15 m/s, six sensors), so the orange curves were not revision B (forward 24 to 32 mm instead of revision B's
12.5 to 26). The final-fix lane's PNG has the same fault (identical bytes). Fixed: the script reads the revision B sweep from
`results/edge_sweep_revB.json` (or `RISHA_REVB_EDGE_SWEEP`), takes the speed in the label from that file, and stops (exit 1)
if the file is stamped with another revision; tested both ways. Re-plotted with the official revision B `edge_sweep.json`.
Checked by eye: every revision C point is above the dashed 15 mm line (lowest about 16.3 mm) and every retrace point above
the 10 mm line; the revision B curve falls to 12.5 mm at 88.75 degrees forward and below zero reversing near 76 degrees.

## 5. Media (2026-12-16)

```
$ MUJOCO_GL=egl nice -n 19 python media.py glide turn cliff spin_edge reverse_glancing knock threshold    # rc 0, 183 s
stand_and_glide.mp4      180 frames 192,822 bytes   floor-confirmed top speed from the spec (0.18 m/s), standing
turn_on_the_spot.mp4     240 frames 260,007 bytes   50 deg/s, standing
desk_edge_stop.mp4       101 frames  70,420 bytes   cliff-only cap from the spec (0.15 m/s; was a typed 0.20), standing, 25 deg cone
spin_at_desk_edge.mp4    189 frames 178,916 bytes   50 deg/s, edge 115 mm, cone: closest 19.0 mm, stopped by cliff_stern_right
reverse_glancing_edge.mp4 272 frames 139,001 bytes  revision C retrace at 102.5 deg: forward leg 23.2 mm, back 23.0 mm, no fall
knock_half_speed.mp4     255 frames  93,921 bytes   spec knock pose (H2 28) and profile: held 7.73 N
threshold_6mm_square.mp4 107 frames 102,886 bytes   6 mm square edge at the spec's top speed (0.18 m/s; was a typed 0.20)
$ MUJOCO_GL=egl nice -n 19 python media.py stills    # rc 0, 10 s (6 PNG)
```

Free reversing at a glancing edge (the revision B clip) is refused in revision C, so `reverse_glancing_edge.mp4` now shows the
nearest revision C case: the robot drives almost alongside the edge, stops and retraces its path. The revision B clip stays
available as `python media.py reverse_glancing_revb` (written as `reverse_glancing_edge_revB.mp4`, not run by default).
`wade_squat_sim.mp4` was not re-rendered (Wade is unchanged). Every clip is under 400 KB. I looked at three frames of each
of the six clips the report shows: the robot travels standing in all of them, the edge clips stop on the desk.

## 6. Not done or not verified

- Nothing on hardware. The cliff timing (55 ms worst case), the cone beam and every hub-motor figure are assumptions until
  the week-7 edge bench and gate G0.
- The older experiments (`edge_sweep`, `edge_turn`, `edge_slope`, `edge_cone`, `lowmu_cliff`, `brake`) still also run
  the cases revision C refuses (tall travel, free reversing, arcs reversing); their rows are information only. They were
  not removed (no test or case was deleted).
- The desk-edge clip ends at the stop; the back-off and sit that follow in revision C are not shown.

# Revision B record (sim, after the body review, 2026-12-04)

Everything below was run in this container (Linux x86-64, 4 shared cores, no GPU, EGL software rendering) on 2026-12-04,
in the provided Python environment (mujoco 4.0.1, numpy, scipy, matplotlib, pytest), against `design/spec.json` revision B.
Heavy jobs ran under `nice -n 19`, one at a time. Output is trimmed. **Nothing was tested on hardware.** This log
replaces the 2026-12-03 log: every figure in README.md, SIM_REPORT.md and SPEC_ISSUES.md R1 to R10 is from the run below.

### 1. Full run (run 3)

```
$ nohup nice -n 19 sh -c 'echo START $(date +%s); sh run_all.sh; echo EXIT $?; echo END $(date +%s)' > run3.log
START 1796348545
wrote models/risha_glide.xml          total_mass_g 2505.0; com_error_mm [-0.04, 0.05, -0.0]; com_standing_mm [5.78, -0.05, 89.0]
wrote models/risha_glide_rollup.xml   total_mass_g 2360.0
wrote models/risha_wade.xml           total_mass_g 2639.9999; com z 200.29 mm
wrote models/risha_wade_leg_rig.xml   total_mass_g 2660.5401
== sit_stand 3.1 s | glide20 0.9 | glide25 0.8 | turn 1.0 | brake 26.6 | thresholds 20.3 | tilt 20.7 | cliff 116.5
== edge_sweep 2174.8 s | edge_turn 1261.9 | edge_cone 73.1 | edge_slope 52.1 | spin_edge 25.8 | lowmu_cliff 66.5
== lowmu_tilt 260.6 s | neck 1.4 | knock 17.6 | static 0.5 | Wade: ready 0.4 | squat 1.1 | rig 0.6 | tilt 3.0
wade_rl smoke test: zero action stood 5.0 s, final tilt 0.45 deg; 1500 random-action steps, 376 steps/s, 27 episodes ended
wrote SIM_REPORT.md: {'agrees (exceeds rating)': 1, 'agrees': 67, 'disagrees': 34, 'not comparable': 19}; safety rows
  disagreeing: 21 listed with a proposal, 0 unlisted; stale list entries: 0; missing results: none
35 passed, 5 xfailed in 11.76s
EXIT 0
END 1796352699                        -> 4,154 s (69.2 min)
```

The same code ran once before (run 1, 2,747 s, 45.8 min, a quieter machine; a second attempt was cut off by a machine
restart). Every result value of run 3 equals run 1 (compared field by field, ignoring wall times and the two metadata
fields `direction` and `tol` added to claim rows between the runs): the model is deterministic.

Edge lines from the log (closest approach during the stop, worst over mass, tyre friction 0.3 / 0.5 / 0.8 and phase):

```
edge sweep forward     stand: worst 12.5 mm at 88.75 deg (rule 15); 60 ms: 12.4 mm; under the rule at 82.5-88.75
edge sweep forward     tall : worst 12.7 mm at 88.75 deg (rule 15); 60 ms: 12.7 mm; under the rule at 85-88.75
edge sweep depth_fault stand: worst 12.3 mm at 88.75 deg (rule 10); 60 ms: 11.6 mm at 0 deg; none under
edge sweep depth_fault tall : worst 12.6 mm at 88.75 deg (rule 10); 60 ms: 12.5 mm; none under
edge sweep reverse     stand: worst -0.3 mm at 76.25 deg (rule 10); 60 ms: -0.5 mm; under at 0 and 72.5-87.5
edge sweep reverse     tall : worst -3.3 mm at 76.25 deg (rule 10); 60 ms: -3.5 mm; under at 0-7.5 and 71.25-87.5
edge turn: spin stand at 65 deg/s: worst 15.9 mm at approach 37.5 deg; spin tall 13.1 mm at 75 deg (rule 10)
edge turn: arcs forward stand 13.5 / tall 18.3 mm (rule 15); reverse stand 8.6 / tall 5.7 mm (rule 10)
edge cone (ray / 15 deg / 25 deg full angle): forward square 23.0 / 17.1 / 12.5; reverse stand 77.5 deg 0.8 / -5.0 / -9.3
edge slope (mu 0.3, 0/3/5/7/9 deg): depth fault stand 15.3 / 12.4 / 10.0 / 4.7 / fell; reverse tall 5.3 / 5.1 / 4.8 / 3.7 / fell
slope held: first slide mu 0.5 / 0.4 / 0.3 = 13.0 / 11.25 / 9.0 deg (tall, side)
knock surface -10 / 0 / +2.5 / +5 / +8 / +10 / +12 mm: impact 0.0 / 6.5 / 8.5 / 8.6 / 22.2 / 26.3 / 30.3 N
brake margin (step, worst of tall and hard-cap mass): level 2.38, 5 deg down 2.00, 7 deg down 1.88
```

Wall times for the sweeps are over 40 minutes, so `RISHA_SIM_QUICK=1` gives a quick mode and the tests use a cut-down
case set; `run_all.sh` runs the full sweeps.

### 2. One numerical warning, traced

MuJoCo logged one "Nan, Inf or huge value in QACC at DOF 18" warning (sim time 13.421 s) in every run, inside `lowmu_tilt`.
`python checks/instab.py .` re-runs the held-slope bisections with a counter: the only unstable run is in friction 0.3,
tall, nose-down; that bisection's trials are 20 deg (fails), **12 deg (slid 36 m, yaw 51 deg: the unstable one)**, 8
(holds), 10 (fails), 9 (holds), 9.5 (fails), 9.25 (holds). The unstable trial fails by any measure and is far above the
threshold; no reported figure depends on it.

### 3. Extra checks quoted in the proposals

```
$ python checks/lead.py .        # stern sensor spot behind the tail-wheel centre, settled model
sit 18.0 mm, stand 15.2 mm, tall 13.1 mm (bow spot 12.0 mm outboard of the wheel centre in every pose)
$ python checks/slowrev.py .     # reversing square-on, placed edge, worst over mass / friction (0.5 / 0.7 / 1.0) / phase
0.05 m/s: stand 9.3 mm (rest 10.1), tall 5.3 (6.1)    0.04: 10.1 / 6.1    0.03: 10.9 / 6.8    0.02: 11.6 / 7.5 mm
all triggered, none fell                                                    (27 s)
```

(A first version of `slowrev.py` used the spec's fixed 0.40 m edge; at 0.03 m/s and below the robot did not reach it in
the 8 s run, so those figures were meaningless and were discarded. The placed edge fixes that.)

### 4. Copy into the repository and re-test

```
$ cd scratchpad/revc/simfix/robot/sim && tar cf - --exclude=__pycache__ --exclude=.pytest_cache --exclude=MUJOCO_LOG.TXT . \
    | (cd robot/sim && tar xf -)
$ diff -rq (same excludes) robot/sim scratchpad/revc/simfix/robot/sim        -> identical
$ cd robot/sim && nice -n 19 python -m pytest -q tests
35 passed, 5 xfailed in 10.17s          (test_claims 19, test_gen 15, test_lowmu 6)
$ nice -n 19 python make_report.py
wrote SIM_REPORT.md: ... 21 listed with a proposal, 0 unlisted; stale list entries: 0   exit 0
$ cmp SIM_REPORT.md <the report before this command>                     -> identical
```

The five expected failures are strict xfails, each a listed conflict with its proposal: tall reversing square-on (P12),
reversing at a glancing angle (P11), knock with the surface 10 mm high (P15), held-slope figures against the spec (P13),
reversing at low friction against 10 mm (P12/P18). If one of them starts passing, the test fails, so the list has to be
updated.

### 5. Checks that changed (none loosened to make a result pass)

- A safety row with a direction has no tolerance band (before, 9.3 mm against the 10 mm rule read "agrees" under the
  general 15 percent band). Stricter.
- The reflex-sit row is a model row (general 15 percent band) plus a new safety row with no band on the 1,500 ms
  brain-lost deadline (1,288 ms).
- The old spin row (compared with the spec's 11.6 mm closed form) is now a safety row against the 10 mm rule (closest
  approach) plus a model row against the spec's simulated 17.2 mm.
- `tests/test_lowmu.py`: the ramped-table slope test (1 deg tolerance) is replaced by a held-slope test and a strict xfail
  against the spec figures; the old "every claim in three experiments agrees" test is replaced by the known-conflict check
  over every safety row in every experiment.

### 6. Media

```
$ MUJOCO_GL=egl nice -n 19 python media.py reverse_glancing      (24 s)
  wrote media/reverse_glancing_edge.mp4 (148 frames, 4.9 s, 1280x720 H.264, 328,069 bytes)
  wrote media/reverse_glancing_edge.jpg (poster at 4.79 s, 43,672 bytes)
  reverse stand 77.5 deg: closest 0.9 mm, at rest 1.1 mm, trigger cliff_bow_right, fell False
```

Seen from above at half speed with a tracking camera: the duck reverses in the standing pose almost alongside the edge
(77.5 deg), the left drive wheel reaches the edge and only then does a bow sensor see the drop. One case (hard-cap mass,
tyre friction 0.5, sampling phase 6.7 ms); the sweep's worst at 77.5 deg is 0.8 mm. The first render (fixed camera) cut
the robot off at the top of the frame and was replaced. I looked at the poster and a frame at 1 s.

#### Clips rendered on 2026-12-03 (unchanged)

```
$ MUJOCO_GL=egl python media.py           (then media.py spin_edge after changing its camera and geometry)
clip                      codec  size      frames  s     bytes    poster bytes
desk_edge_stop.mp4        h264 1280x720    85   2.8   60,868   21,973
knock_half_speed.mp4      h264 1280x720   213   7.1   71,261   24,673
spin_at_desk_edge.mp4     h264 1280x720   167   5.6  160,274   45,770
stand_and_glide.mp4       h264 1280x720   180   6.0  214,924   28,461
threshold_6mm_square.mp4  h264 1280x720    99   3.3  100,874   25,334
turn_on_the_spot.mp4      h264 1280x720   211   7.0  229,482   25,568
wade_squat_sim.mp4        h264 1280x720   154   5.1  100,045   27,996
```

Every clip is under 3 MB (largest 0.23 MB) and has a poster JPEG. Revision B limits: the glide clip
drives at 0.25 m/s (measured cruise 0.244 m/s), the turn clip at 65 deg/s (peak 65.4 deg/s, 6.0 s from
start to the stop command), the knock clip uses the revision B slow final approach (10 deg/s for the last
10 mm), the desk-edge clip stops from 0.20 m/s on the cliff sensors alone. The spin clip turns at 65 deg/s
beside an edge 115 mm from the turn centre; the stern right cliff sensor triggers and 18.6 mm remains.
The first spin clip (the worst-case geometry, 90 mm and 30 degrees) lasted 1.6 s and the edge was hard to
see, so it was re-rendered from above, in half-speed slow motion, with a longer turn.

I looked at a 3 x 3 frame sheet from every clip: wheels and pads stay on the surface, the poses are right
(sit, stand, glide, sit; a full turn; the neck folding to knock the bill on the floor; climbing the 6 mm
edge; stopping before the desk edge; the tail swinging towards the edge and stopping; the Wade squat), and
nothing comes apart. Stills: six PNGs, re-rendered at revision B. `media/` is 1.8 MB, `results/` 1.0 MB.

### 7. Not done or not verified

- Nothing tested on hardware; every servo and hub-motor dynamic figure is a placeholder (see `gen_mjcf.ASSUMED`,
  SPEC_ISSUES.md item 9). The cliff-sensor beam, the edge-to-brake time and floor friction are assumptions.
- No proposed design change (P11 to P17) was simulated on a spec copy.
- The IMU slope and tilt rules, pick-up detection and bumper switches are not modelled.
- Exactly parallel travel (90 deg) is not an edge case (the robot never reaches the edge); the sweep stops at 88.75 deg.
  Arcs use 7.5 deg heading steps.
- Waddle and bank gestures, docking, cable crossing and rugs were not simulated.
- Wade: no walking, no stepping; no policy was trained.
- The knock impact depends on the assumed reflected rotor inertia (0.028 kg m2) and contact stiffness.

## Update 2026-12-18 (round 6): report wording B203 and the "candidate" rows

- `report_text.py`: the pose-change rows beside an edge now say the robot "comes within X mm" of the edge (the
  simulated figure, the closest approach) and add "(it ends Y mm from it)" from the same result
  (`results/revc_pose_change.json`, `worst.end_mm`); "the revision C candidate's behaviour" is now "the behaviour of the
  earlier revision C draft". `revc_claims.py`: the row label "off (revision C candidate)" is now "off (earlier
  revision C draft)". No simulation was re-run.
- `make_report.py` re-wrote `SIM_REPORT.md` and `results/revc_claims.json` from the stored results: "revc_claims: 143
  rows", counts agrees 214, disagrees 32, not comparable 25, agrees (exceeds rating) 1; "spec stamp: 0 of 52 results
  run with other spec values or unstamped". `tests`: 52 passed, 2 xfailed.
- Every figure of the old report is still in the new one (2,815 numbers, none missing); the 14 added are the end
  distances from the results. "revision C candidate" now appears 0 times in `SIM_REPORT.md` (was 12). Six rows of
  `revc_claims.json` changed, in their label only.
- Not changed: spec decision 36 and the pages written from it (`docs/FOUNDER_DECISIONS.md` line 162,
  `docs/SAFETY_AND_COMPLIANCE.md` line 103, `design/MASTER_SPEC.md`) keep "ends 8.94 mm", because the spec may not
  change this round. The closest approach is 8.94 mm and the robot ends 9.35 mm from the edge.
- These two files now differ from the kept archive `design/rev-c/apply/sim/sim-outputs-revC-close5.tar.gz` and its hash
  list `design/rev-c/apply/sim/logs/sim_generated.sha256`, which stay as the record of what was landed:
  `SIM_REPORT.md` sha256 `ae4fdef7...` (was `214767d5...`), `results/revc_claims.json` `db429b24...` (was `1c9eae20...`).

## Update 2026-12-19 (round 7): the desk-edge clip shows the back-off and the sit (row 21)

- Round 6 left row 21 open: `media/desk_edge_stop.mp4` showed the stop but not the back-off and the sit, because the
  run behind the clip had no recording hook. `exp_revc.py` now takes an optional `record` callback: `_hip_move` and
  `_backoff_then_poses` call it after every physics step (back-off, settle and pose moves). With no callback the code
  path is unchanged.
- New part `clip_case` (`python exp_revc.py clip_case`): the clip's own head-on case at the cliff-only cap (stand,
  edge 0.40 m ahead, 60 ms edge-to-brake, 25 deg beam), then the back-off by the bow rule and the sit. It writes
  `results/desk_edge_clip.json` (no wall-clock field; two runs gave the same bytes, sha256 `9fa4c025...`): trigger
  `cliff_bow_left`, closest during the stop 20.11 mm, at rest 21.73 mm, backs off 11.8 mm, after the sit the nearest
  wheel centre is 34.34 mm from the edge, no fall, 5.517 s simulated. The same file holds 18 head-on rows over mass,
  tyre friction and sampling phase as context (stop 17.02 to 18.10 mm, back-off 13.5 to 14.4 mm, end 34.02 to
  34.03 mm, no fall).
- `media.py clip_cliff` records that case through the hook (0.5 s tail) and refuses to keep the clip if the replayed
  figures differ from `results/desk_edge_clip.json` (it deletes the mp4 and stops). Planted fault in a scratch copy
  (stored end changed to 35.34 mm): refused, mp4 deleted. The real clip: 169 frames, 5.633 s, 1280x720, 89,631 bytes;
  poster `desk_edge_stop.jpg` 21,579 bytes. A contact sheet shows the drive and the stop; the 11.8 mm back-off and the
  sit are small at this camera distance, so a person should watch the clip.
- `report_text.py`: the clip's line in the media section is written from `results/desk_edge_clip.json` (the old wording
  when that file is missing). `make_report.py` re-wrote `SIM_REPORT.md`: only that line changed (2 lines of text);
  `results/revc_claims.json` the same bytes; "spec stamp: 0 of 52".
- Nothing else moved: against the hash list `design/rev-c/apply/sim/logs/sim_generated.sha256`, 93 OK and 4 FAILED:
  the 2 known since round 6 (`SIM_REPORT.md`, `results/revc_claims.json`) plus the clip and its poster. Every other
  file of `results/`, `models/` and `media/` has the same sha256 as before this round. `pose_change` run again in a
  scratch copy with the hooked code (614 s): `results/revc_pose_change.json` equal to the official one with `wall_s`
  removed. `tests`: 52 passed, 2 xfailed. The simulation count stays 52.
- No limit, speed, time budget or controller rule changed; spec.json and limits.json keep their sha256.

### Fix round 2026-12-19 (round 7, check finding B7-05)

- The desk-edge clip now carries a truth label on every frame: "Simulation, not a real robot" (top left, white on a
  dark box, Liberation Sans Bold). `media.py`: new `caption()` and a `label` argument of `Recorder`, used only by
  `clip_cliff`; every other clip is made exactly as before. The physics and the figures are unchanged: the replay
  gave stop 20.11 mm, at rest 21.73 mm, back-off 11.8 mm, after the sit 34.34 mm, no fall, equal to
  `results/desk_edge_clip.json`.
- The re-made clip: 169 frames, 5.633 s, 1280x720, 91,953 bytes (sha256 `da74d7c4...`); poster 25,921 bytes
  (`e885369b...`). Made twice: the same bytes. Of the 96 files of `results/`, `models/` and `media/`, only the clip and
  its poster differ from before this fix. `make_report.py` re-wrote `SIM_REPORT.md` with the same bytes. `tests`:
  52 passed, 2 xfailed. The back-off and the sit are still small at this camera distance: a person should watch it.
