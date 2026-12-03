# Verification log (sim, revision B)

Everything below was run in this container (Linux x86-64, no GPU, EGL software rendering) on
2026-12-03, in the provided Python environment (mujoco 4.0.1, numpy, scipy, matplotlib, pytest), against
`design/spec.json` revision B. Output is trimmed. **Nothing was tested on hardware.**

## 0. Sources brought up to revision B

- `diff -rq sim design/rev-b/sim` (ignoring results, media, models and caches) listed five changed
  sources: `exp_glide.py`, `gen_mjcf.py`, `make_report.py`, `media.py`, `report_text.py` (the tests and
  the other sources were already the same). All five were copied. `exp_glide.py` brings the new
  `spin_edge` experiment (turn on the spot beside a desk edge).
- `gen_mjcf.py` spec path set back to `design/spec.json` (the working copy pointed at
  `design/rev-b/spec.json`); `cmp design/spec.json design/rev-b/spec.json`: identical.
- Added: experiments `lowmu_cliff` and `lowmu_tilt` in `exp_glide.py` (from the audit's
  `evidence/audit/lowmu.py` and `lowmu_tilt.py`, plus turning on the spot at friction 0.3 and 0.4),
  `tests/test_lowmu.py` (7 tests), the two experiments in the report order, and in `media.py` the glide
  clip at the 0.25 m/s top speed, a spin-at-desk-edge clip, poster JPEGs and a 3 MB size check.
- Removed `results/glide_035.*` (revision A speed; no experiment writes it any more).

## 1. Reproduction of the revision B working copy

First full `./run_all.sh` with only the copied sources (before the low-friction experiments were added):

```
models 2505.0 / 2360.0 / 2640.0 g; 15 passed
wrote SIM_REPORT.md: {'agrees': 51, 'not comparable': 20, 'agrees (exceeds rating)': 1, 'disagrees': 8}
real 2m19.5s
```

The 80-row claims table is line-for-line identical to `design/rev-b/evidence/final/sim-claims-table.md`,
and every `results/*.json` is byte-identical to `design/rev-b/sim/results/`. So the expected counts
(80 rows: 51 / 20 / 1 / 8) are met exactly.

## 2. Full run with the low-friction experiments (the numbers in SIM_REPORT.md)

```
$ time ./run_all.sh
wrote models/risha_glide.xml          total_mass_g 2505.0 (expected 2505)
  com_reference_pose_mm [13.06, -0.05, 80.1]  spec sitting  [13.1, -0.1, 80.1]
  com_standing_mm       [5.78, -0.05, 89.0]   spec standing [5.8, -0.1, 89.0]
  settle_max_penetration_mm 0.024; contacts_at_rest pad_left, pad_right, tail_roller, tyre_left, tyre_right
wrote models/risha_glide_rollup.xml   total_mass_g 2360.0 (expected 2360)
wrote models/risha_wade.xml           total_mass_g 2640.0; com z 200.29 (spec estimate 201.0); contacts sole_left, sole_right
wrote models/risha_wade_leg_rig.xml   total_mass_g 2660.5; contacts sole_left
== sit_stand .. static: 14 Glide experiments (cliff 59.8 s, lowmu_cliff 27.7 s, lowmu_tilt 17.0 s, spin_edge 14.7 s wall)
spin at edge 65 deg/s: 40 runs, worst 17.2 mm, fell False
spin at edge 90 deg/s: 40 runs, worst 9.5 mm, fell False
low friction edge forward_stand_square 25.6 / forward_tall_square 36.5 / forward_stand_70deg 20.1 /
  depth_fault_stand_square 17.4 / reverse_stand_square 10.1 / reverse_stand_30deg 22.7 mm, none fell
low friction spin at edge 65 deg/s: 40 runs, worst 16.6 mm, fell False
== ready, squat, rig, tilt: 4 Wade experiments
22 passed in 2.14s
wrote SIM_REPORT.md: {'agrees': 60, 'not comparable': 20, 'agrees (exceeds rating)': 1, 'disagrees': 8}
real 3m0.5s
```

89 rows: the 80 rows above (unchanged) and 9 low-friction rows, all "agrees". Headline rows (spec /
simulated): stop from 0.20 m/s with the 45 ms edge-to-brake time 19.0 / 19.2 mm; tail lift under a step
brake 4.75 / 5.0 m/s2 (quasi-static 5.98 / 5.63); edge margin worst forward 15 (rule) / 20.1 mm, reversing
10 / 10.1 mm, depth-sensor fault 10 / 17.5 mm; turning beside an edge at 65 deg/s 11.6 (closed form) /
17.2 mm; slope first failure at friction 0.3 / 0.4 / 0.5: 10.0 / 12.0 / 14.0 deg in both.

Low-friction tilt (`results/lowmu_tilt.json`): first failure always tall pose, side slope; ratio to the
7 deg rule 1.43 / 1.71 / 2.00; nose-up lift-off from 11.6 / 13.3 / 14.9 deg.

Checked by eye: `results/cliff.png` (every revision B bar right of the 15 mm line except reversing, 10.1,
and the depth-fault case, 17.5; the two 0.35 m/s bars that fail are left of zero); `results/sit_stand.png`
(title "hips at the 60 deg/s cap"); `results/lowmu_tilt.png` (three points 10 / 12 / 14 deg above the
7 deg line, meeting the twice-the-rule line only at 0.5).

"Disagrees" rows are results, not test failures: the model was not tuned to make them pass.

## 3. Tests

22 passed: `tests/test_gen.py` 15 (mass, centre of mass, joints, ranges, actuators, settling) and
`tests/test_lowmu.py` 7 (tall side-slope first failure at friction 0.3 within 1 deg of the spec's 10.0
and below the 0.5 figure; a reversing edge stop at friction 0.3, hard-cap mass, at least 10 mm; every
comparable claim in `lowmu_cliff`, `lowmu_tilt` and `spin_edge` agrees; nothing fell; spin at the yaw
cap at least 10 mm). No test was removed, skipped or loosened.

## 4. Learning scaffold

```
$ python wade_rl/smoke_test.py 1500
 zero action: stood 5.0 s, not terminated, final tilt 0.45 deg
 1500 policy steps, 2.57 s wall, 583 steps/s, 11.7 sim s per wall s, obs 46, act 10, 27 episodes ended
```

Rates vary between runs because the CPUs are shared. **No policy was trained.**

## 5. Media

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

## 6. Not done or not verified

- Nothing tested on hardware; every servo and hub-motor dynamic figure is a placeholder (see
  `gen_mjcf.ASSUMED`, SPEC_ISSUES.md item 9).
- The IMU slope and tilt rules, pick-up detection and bumper switches are not modelled; the slope results
  are tilt-table runs, not the robot reacting to its IMU.
- Floor friction 0.3 and 0.4 are assumptions, not measured surfaces. The spec's low-friction slope
  figures come from this same model (SPEC_ISSUES B1).
- Waddle and bank gestures, docking, cable crossing and rugs were not simulated.
- Wade: no walking, no stepping; the learning scaffold has no backlash model and no bench servo fits.
  The GPU training stack was not installed or run (no GPU here).
- The knock impact and the hip speed results depend on the assumed reflected rotor inertia
  (0.028 kg m2) and contact stiffness; they are not measurements.
