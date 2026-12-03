# Verification log (sim)

Everything below was run in this container (Linux x86-64, no GPU, EGL software rendering) on
2026-12-02, in the provided Python environment (mujoco 4.0.1, numpy, scipy, matplotlib; pytest was
already available to that interpreter). Output is trimmed. **Nothing was tested on hardware.**

## 1. Model generation and checks

```
$ python gen_mjcf.py --all --check
wrote models/risha_glide.xml  (16597 bytes; glide, mass mode design)
  total_mass_g                 2540.0          (spec design mass 2540)
  com_reference_pose_mm        [12.66, -0.43, 80.66]   spec sitting [12.7, -0.4, 80.7]
  com_standing_mm              [5.29, -0.43, 89.73]    spec standing [5.3, -0.4, 89.7]
  settle_max_penetration_mm    0.024
  settle_speed_m_s             0.0
  contacts_at_rest             ['pad_left', 'pad_right', 'tail_roller', 'tyre_left', 'tyre_right']
wrote models/risha_glide_rollup.xml (glide, mass mode rollup)   total_mass_g 2392.0 (spec roll-up 2392)
wrote models/risha_wade.xml (wade, design)   total_mass_g 2660.0; com z 201.43 (spec estimate 201.0);
  settle_max_penetration_mm 0.018; contacts_at_rest ['sole_left', 'sole_right']
wrote models/risha_wade_leg_rig.xml   total 2661.3 g (carriage 2.33 kg + hip cross + leg); contacts ['sole_left']
```

Passed: mass equals the spec to 0.05 g in all modes (asserted), centre of mass within 0.6 mm sitting
and 0.8 mm standing (asserted), the robot settles sitting on both pads and the tail wheel with under
1 mm penetration and no drift (asserted). Note: the standing centre-of-mass check uses the core rigid
(neck at its reference angle), which is how budgets.py computes it; the `stand` keyframe used for
driving levels the head instead.

The earlier interrupted run's check failed here (standing centre of mass 7.66 vs 5.3 mm) because it
compared a head-levelled pose with the spec's rigid-core figure; fixed by comparing like with like.

## 2. Experiments, tests, report

```
$ time ./run_all.sh          (gen --all --check; exp_glide.py; exp_wade.py; smoke test; pytest; make_report.py)
== sit_stand (0.5 s wall) ... == static (0.2 s wall)      11 Glide experiments
== ready ... == tilt (1.9 s wall)                          4 Wade experiments
15 passed in 0.23s
wrote SIM_REPORT.md: {'agrees': 34, 'disagrees': 17, 'not comparable': 15, 'agrees (exceeds rating)': 1}
real 0m43.8s
```

The claims table in SIM_REPORT.md is generated from `results/*.json` of this run. Headline rows
(spec / simulated): stop from 0.20 m/s 14.0 / 14.5 mm; from 0.35 m/s 37.6 / 40.0 mm; quasi-static
pitch-over 5.98 / 5.65 m/s2; step pitch-over 5.98 / 5.0 m/s2; wheel axle to desk edge after a 0.35 m/s
stop 2.4 / 0.7 mm; knock steady 8 / 9.1 N, peak 8 / 31.4 N; hip static standing 0.392 / 0.244 N-m;
N1 worst static 0.488 / 0.498 N-m; Wade tip rear/front/side 10.7/15.0/18.1 vs 10.8/15.3/18.7 deg.

"Disagrees" rows are results, not test failures: the model was not tuned to make them pass.

### Problems found and fixed during the run (so the numbers above are not artefacts)

- Tail wheel chatter: with rolling friction (condim 6) the ball-joint tail sphere bounced off the floor
  (30% of samples at zero load while cruising). Changed the tail roller to condim 3; load then stays
  6.5 to 10.1 N while cruising (500 samples at 0.35 m/s).
- Pitch-over sweep: a first version imposed decelerations by ramping the wheel speed, which runs out of
  speed before high decelerations are reached; replaced by tilting gravity (equivalent steady
  deceleration in the robot frame) with the wheels held.
- Side tilt: the first lift-off detector fired on single-sample contact bounces; now needs 30 ms. The
  remaining early failure was traced (contact forces printed at each degree) to the uphill tyre reaching
  its friction limit and the robot yawing about the free tail wheel; reported as a finding, and the
  static tip angle is reported separately.
- Knock: the first pose search put N1 at its clamp, leaving no room to press (0 N measured); the search
  now leaves 12 deg of travel.

## 3. Learning scaffold

```
$ python wade_rl/smoke_test.py 1500
 "zero_action_no_randomisation": {"stood_s": 5.0, "terminated": false, "final_tilt_deg": 0.44},
 "policy_steps_per_s": 550.7, "sim_seconds_per_wall_second": 11.01, "obs_dim": 46, "act_dim": 10,
 "substeps": 20, "episodes_ended": 30, "mean_episode_len_steps": ~49
```

Passed: the environment steps, observations and rewards are finite, zero action holds the ready stance
for 5 s. Random actions fall within about a second, as expected. Rates vary between runs (550 to 600
steps/s) because the CPUs are shared. **No policy was trained.**

## 4. Media

```
$ MUJOCO_GL=egl python media.py           (then media.py glide cliff wade, and media.py knock, after camera fixes)
$ ffprobe ...  (codec, size, frames, duration s, bytes)
desk_edge_stop.mp4        h264 1280x720  70 frames  2.3 s   51,664
knock_half_speed.mp4      h264 1280x720 198 frames  6.6 s   70,014
stand_and_glide.mp4       h264 1280x720 180 frames  6.0 s  196,220
threshold_6mm_square.mp4  h264 1280x720 100 frames  3.3 s   98,827
turn_on_the_spot.mp4      h264 1280x720 161 frames  5.4 s  192,571
wade_squat_sim.mp4        h264 1280x720 154 frames  5.1 s   96,558
```

All clips are H.264, 720p, under 4 MB. Stills: six PNGs (Glide sit, stand, tall three-quarter; stand
side and front; Wade ready). I looked at every still, every plot in `results/`, and frame sheets
from every clip. Fixed after looking: rangefinder rays drawn as yellow lines (hidden), shadow speckle
at the far floor (shadow clip distance), camera views from behind and too far away, the cliff clip
cutting off the robot, the knock clip's slow-motion running at double speed, a brake plot whose two
panels shared an x axis in different units, a tilt-plot legend over the bars. Directory size 2.9 MB;
no file over 4 MB.

## 5. Not done or not verified

- Nothing tested on hardware; every servo and hub-motor dynamic figure is a placeholder (see
  `gen_mjcf.ASSUMED`, SPEC_ISSUES.md item 9).
- The depth sensor, the IMU tilt rule, pick-up detection and bumper switches are not modelled; the cliff
  test exercises only the cliff-sensor rule.
- Waddle and bank gestures, docking, cable crossing and rugs were not simulated.
- Wade: no walking, no stepping, no single-leg standing on the full robot; the learning scaffold has
  no backlash model and no bench servo fits; its reference gait is a stand-in. The spec's GPU training
  stack (mjlab on MuJoCo Warp) was not installed or run (no GPU here).
- The knock peak force and the hip speed results depend on the assumed reflected rotor inertia
  (0.028 kg m2) and contact stiffness; they are not measurements.
