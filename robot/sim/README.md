# Risha physics simulation

An independent rigid-body check of the Risha design, and moving pictures of the robot. The audit in
`design/budgets.py` is closed-form arithmetic; this directory checks the same claims with MuJoCo
dynamics and says where they disagree. Everything is generated from `design/spec.json` at run time.
Nothing here is tested on hardware.

Start with **SIM_REPORT.md** (claims table and the three findings), then **SPEC_ISSUES.md**.

## How to run

```
. <python env with mujoco 4.0.1, numpy, scipy, matplotlib, pytest>/bin/activate
cd robot/sim
./run_all.sh                 # models + checks, all experiments, learning smoke test, tests, SIM_REPORT.md (about 45 s)
MUJOCO_GL=egl python media.py   # stills and MP4 clips in media/ (about 90 s; needs ffmpeg and EGL)
```

Single pieces:

```
python gen_mjcf.py --all --check          # write the four models, print mass / centre-of-mass / settle checks
python gen_mjcf.py --print-mapping        # part-to-body table
python gen_mjcf.py --undercarriage wade   # models/risha_wade.xml
python gen_mjcf.py --hub-stall 0.85       # Glide with the research-brief-06 wheel motor torque
python exp_glide.py brake tilt            # some Glide experiments (names: sit_stand glide20 glide35 turn brake
                                          #   thresholds tilt cliff neck knock static)
python exp_wade.py                        # Wade: ready, squat, rig, tilt
python wade_rl/smoke_test.py 1500         # learning scaffold smoke test
python -m pytest -q tests                 # generator tests (< 1 s)
python make_report.py                     # rebuild SIM_REPORT.md from results/
```

## Layout

| Path | What it is |
|---|---|
| `gen_mjcf.py` | Model generator. One body per link, mass and inertia rolled up from the spec parts, joints at the spec origins, axes and ranges, servo and hub-motor actuators with the spec limits, coloured primitives. Assumptions not in the spec are in its `ASSUMED` dictionary. |
| `models/` | Generated MJCF: `risha_glide.xml` (design mass, with sit/stand/tall keyframes), `risha_glide_rollup.xml` (parts roll-up, no contingency), `risha_wade.xml`, `risha_wade_leg_rig.xml` (the spec's single-leg rig). Do not edit by hand. |
| `simlib.py` | Shared simulation helpers: the spine-like servo and wheel control, contact force readers, camera and video writer. |
| `exp_glide.py` | Glide experiments; each writes `results/<name>.json` and a plot. |
| `exp_wade.py` | Wade experiments (static and quasi-static only; nothing walks). |
| `results/` | JSON results and PNG plots of the last run. |
| `make_report.py`, `report_text.py` | Build `SIM_REPORT.md` (table from `results/`, prose from `report_text.py`). |
| `media.py`, `media/` | Still renders (PNG) and clips (H.264 MP4, 1280x720, 30 fps). |
| `wade_rl/` | Learning scaffold for the leg kit: environment class and smoke test. **No walking policy has been trained.** |
| `tests/` | pytest tests for the generator (mass, joint count, ranges, actuator limits). |
| `SPEC_ISSUES.md` | Errors and gaps found in the spec, with the value used instead. |
| `VERIFICATION.md` | The commands run in this container, their output, what passed and failed, what was not tested. |
| `run_all.sh` | Runs everything except the media. |
| `PROGRESS.md` | Work log for interrupted runs. |

## Part-to-body mapping (Glide, design mass)

Produced by `python gen_mjcf.py --print-mapping`. The contingency (2,540 g design mass over the
2,392 g roll-up, factor 1.0619) is spread uniformly over every part; `--mass rollup` and `--mass cap`
give the other two cases. The generator asserts that the parts sum to the spec roll-up and the model
total to the spec design mass.

| Model body | Spec parts in it | Roll-up mass (g) | Model mass (g) |
|---|---|---|---|
| torso | torso shell, frame, keel plates and connector, Pi 5, power board, spine controller and IMU, N1 and T1 servos, fan, depth sensor, lights, stop button and USB-C, wiring and fasteners; and from the Glide: tub, fenders, bow skirt, HL and HR servos, skeg, battery, bay and hatch, boost converter, Glide board, cliff sensors, bumper switches, belly contacts, front pads, wiring, fasteners | 1326.0 | 1408.0 |
| tail | tail | 16.0 | 17.0 |
| neck_lower_link | neck lower link, N2 servo, half of the neck sleeve and trunk cable | 101.0 | 107.2 |
| neck_upper_link | neck upper link, H1 servo, half of the neck sleeve and trunk cable | 72.0 | 76.5 |
| wrist | H2 servo | 18.0 | 19.1 |
| head_cradle | H3 servo | 18.0 | 19.1 |
| head | head shell, bill, head frame and speaker chamber, eyes, microphones, speaker, amplifier, camera, USB hub, head lights, wiring | 235.0 | 249.5 |
| crest | crest lever assembly (fixed: the lever is manual, no degree of freedom) | 14.0 | 14.9 |
| swing_arm_left / right | swing arm | 20.0 each | 21.2 each |
| wheel_left / right | hub motor | 250.0 each | 265.5 each |
| tail_wheel | tail wheel | 52.0 | 55.2 |
| **total** | 61 parts | **2392.0** | **2540.0** |

Wade: the duck core as above, the pelvis parts, battery, controller and hip-yaw servo bodies on the
torso, and per leg: hip yoke (+ roll servo), hip cross (+ pitch servo), thigh (+ knee servo, knee
boot), shank (+ ankle servo, ankle boot), foot. Total 2,660 g (spec design mass with duck).

## Modelling choices that matter

- **Servos:** `intvelocity` actuators: the control is the setpoint speed, clamped to the spine's speed
  cap; the setpoint is clamped to the joint range less 2 degrees; force is clamped to stall x the spec
  cap (STS3215 50% neck, 60% hips, 25% while the hips retract; XL330 at 0.6 A; Wade legs 80%). The
  motor's torque-speed line is joint damping (stall / no-load speed).
- **Hub motors:** velocity actuators (spec 0.25 N-m placeholder, 210 rpm no-load; unverified) with an
  integral correction standing in for the motor's internal speed loop.
- **Tail wheel:** a sphere on a ball joint, so it rolls freely forward and sideways like the omni wheel.
- **Contacts:** tyre friction 0.7 (spec assumption), pads 0.9, shells 0.35, bill 0.6, soles 0.8
  (estimates); 3% rolling resistance on the tyres (MASTER_SPEC 6.6).
- **Colours:** from spec `colours` (Limestone, Oat, Saffron, Basalt, Soot, Teal, Amber, Gloss black).
