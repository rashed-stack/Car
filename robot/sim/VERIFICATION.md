# Verification log (sim, revision B, after the body review)

Everything below was run in this container (Linux x86-64, 4 shared cores, no GPU, EGL software rendering) on 2026-12-04,
in the provided Python environment (mujoco 4.0.1, numpy, scipy, matplotlib, pytest), against `design/spec.json` revision B.
Heavy jobs ran under `nice -n 19`, one at a time. Output is trimmed. **Nothing was tested on hardware.** This log
replaces the 2026-12-03 log: every figure in README.md, SIM_REPORT.md and SPEC_ISSUES.md R1 to R10 is from the run below.

## 1. Full run (run 3)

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

## 2. One numerical warning, traced

MuJoCo logged one "Nan, Inf or huge value in QACC at DOF 18" warning (sim time 13.421 s) in every run, inside `lowmu_tilt`.
`python checks/instab.py .` re-runs the held-slope bisections with a counter: the only unstable run is in friction 0.3,
tall, nose-down; that bisection's trials are 20 deg (fails), **12 deg (slid 36 m, yaw 51 deg: the unstable one)**, 8
(holds), 10 (fails), 9 (holds), 9.5 (fails), 9.25 (holds). The unstable trial fails by any measure and is far above the
threshold; no reported figure depends on it.

## 3. Extra checks quoted in the proposals

```
$ python checks/lead.py .        # stern sensor spot behind the tail-wheel centre, settled model
sit 18.0 mm, stand 15.2 mm, tall 13.1 mm (bow spot 12.0 mm outboard of the wheel centre in every pose)
$ python checks/slowrev.py .     # reversing square-on, placed edge, worst over mass / friction (0.5 / 0.7 / 1.0) / phase
0.05 m/s: stand 9.3 mm (rest 10.1), tall 5.3 (6.1)    0.04: 10.1 / 6.1    0.03: 10.9 / 6.8    0.02: 11.6 / 7.5 mm
all triggered, none fell                                                    (27 s)
```

(A first version of `slowrev.py` used the spec's fixed 0.40 m edge; at 0.03 m/s and below the robot did not reach it in
the 8 s run, so those figures were meaningless and were discarded. The placed edge fixes that.)

## 4. Copy into the repository and re-test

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

## 5. Checks that changed (none loosened to make a result pass)

- A safety row with a direction has no tolerance band (before, 9.3 mm against the 10 mm rule read "agrees" under the
  general 15 percent band). Stricter.
- The reflex-sit row is a model row (general 15 percent band) plus a new safety row with no band on the 1,500 ms
  brain-lost deadline (1,288 ms).
- The old spin row (compared with the spec's 11.6 mm closed form) is now a safety row against the 10 mm rule (closest
  approach) plus a model row against the spec's simulated 17.2 mm.
- `tests/test_lowmu.py`: the ramped-table slope test (1 deg tolerance) is replaced by a held-slope test and a strict xfail
  against the spec figures; the old "every claim in three experiments agrees" test is replaced by the known-conflict check
  over every safety row in every experiment.

## 6. Media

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

### Clips rendered on 2026-12-03 (unchanged)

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

## 7. Not done or not verified

- Nothing tested on hardware; every servo and hub-motor dynamic figure is a placeholder (see `gen_mjcf.ASSUMED`,
  SPEC_ISSUES.md item 9). The cliff-sensor beam, the edge-to-brake time and floor friction are assumptions.
- No proposed design change (P11 to P17) was simulated on a spec copy.
- The IMU slope and tilt rules, pick-up detection and bumper switches are not modelled.
- Exactly parallel travel (90 deg) is not an edge case (the robot never reaches the edge); the sweep stops at 88.75 deg.
  Arcs use 7.5 deg heading steps.
- Waddle and bank gestures, docking, cable crossing and rugs were not simulated.
- Wade: no walking, no stepping; no policy was trained.
- The knock impact depends on the assumed reflected rotor inertia (0.028 kg m2) and contact stiffness.
