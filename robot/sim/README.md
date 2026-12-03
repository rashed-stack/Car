# Risha physics simulation (revision B)

A computer check of the Risha design, and moving pictures of the robot. `design/budgets.py` checks the
design with hand formulas; this directory checks the same claims with a physics engine (MuJoCo) and says
where the two disagree. Everything is generated from `design/spec.json` (revision B) at run time.
**Nothing here is tested on hardware.**

Start with **SIM_REPORT.md** (a short summary, the claims table, the low-friction results and what a
simulation cannot show), then **SPEC_ISSUES.md**.

## Result of the last run (revision B)

- Models: 2,505 g (Glide, design mass), 2,360 g (parts roll-up), 2,640 g (Wade with the duck). Each
  equals the spec; the centre of mass is within 0.05 mm of the spec sitting and standing.
- 89 claims compared: 60 agree, 1 goes beyond a rating, 20 cannot be compared, 8 disagree (each explained
  in SIM_REPORT.md). Without the 9 new low-friction rows: 80 rows, 51 / 20 / 1 / 8, exactly as in the
  revision B working copy (`design/rev-b/sim`).
- Desk edge, worst case, revision B limits: forward 20.1 mm left on the desk (rule 15 mm), floor-confirmed
  0.25 m/s 25.5 mm, depth-sensor fault 17.5 mm (rule 10 mm), reversing 10.1 mm (rule 10 mm), turning on
  the spot at 65 deg/s 17.2 mm (rule 10 mm). On slippery floors (friction 0.3 and 0.4) the margins are
  about the same and nothing fell.
- Slope: the first slide is at 14.0 / 12.0 / 10.0 degrees at floor friction 0.5 / 0.4 / 0.3. The
  7 degree stop-and-sit rule is below all of them (1.4 times at friction 0.3).
- Tests: 22 passed.

## How to run

```
. <python env with mujoco 4.0.1, numpy, scipy, matplotlib, pytest>/bin/activate
cd robot/sim
./run_all.sh                    # models + checks, all experiments, learning smoke test, tests, SIM_REPORT.md (about 3 minutes)
MUJOCO_GL=egl python media.py   # stills, MP4 clips and poster JPEGs in media/ (about 2 minutes; needs ffmpeg and EGL)
```

Single pieces:

```
python gen_mjcf.py --all --check          # write the four models, print mass / centre-of-mass / settle checks
python gen_mjcf.py --print-mapping        # part-to-body table
python gen_mjcf.py --undercarriage wade   # models/risha_wade.xml
python gen_mjcf.py --hub-stall 0.85       # Glide with the research-brief-06 wheel motor torque
python exp_glide.py brake tilt            # some Glide experiments (names: sit_stand glide20 glide25 turn brake
                                          #   thresholds tilt cliff spin_edge lowmu_cliff lowmu_tilt neck knock static)
python exp_wade.py                        # Wade: ready, squat, rig, tilt
python wade_rl/smoke_test.py 1500         # learning scaffold smoke test
python -m pytest -q tests                 # generator and low-friction tests (about 2 s; needs results/ from the experiments)
python make_report.py                     # rebuild SIM_REPORT.md from results/
```

## Layout

| Path | What it is |
|---|---|
| `gen_mjcf.py` | Model generator. One body per link, mass and inertia rolled up from the spec parts, joints at the spec origins, axes and ranges, servo and hub-motor actuators with the spec limits, coloured primitives. Assumptions not in the spec are in its `ASSUMED` dictionary. |
| `models/` | Generated MJCF: `risha_glide.xml` (design mass, with sit/stand/tall keyframes), `risha_glide_rollup.xml` (parts roll-up, no contingency), `risha_wade.xml`, `risha_wade_leg_rig.xml` (the spec's single-leg rig). Do not edit by hand. |
| `simlib.py` | Shared simulation helpers: the spine-like servo and wheel control, contact force readers, camera and video writer. |
| `exp_glide.py` | Glide experiments; each writes `results/<name>.json` and, for most, a plot. `spin_edge` turns on the spot beside a desk edge; `lowmu_cliff` and `lowmu_tilt` repeat the desk-edge and slope tests at floor friction 0.3 and 0.4 (adopted from the revision B audit). |
| `exp_wade.py` | Wade experiments (static and quasi-static only; nothing walks). |
| `results/` | JSON results and PNG plots of the last run (kept in the repository). |
| `make_report.py`, `report_text.py` | Build `SIM_REPORT.md` (table from `results/`, prose from `report_text.py`). |
| `media.py`, `media/` | Still renders (PNG), clips (H.264 MP4, 1280x720, 30 fps, each under 3 MB, checked by `media.py`) and a poster JPEG per clip. |
| `wade_rl/` | Learning scaffold for the leg kit: environment class and smoke test. **No walking policy has been trained.** |
| `tests/` | `test_gen.py` (15 tests: mass, joint count, ranges, actuator limits) and `test_lowmu.py` (7 tests: slope and reversing at friction 0.3, and the low-friction and spin-at-edge results against the revision B rules). |
| `SPEC_ISSUES.md` | Errors and gaps found in the spec, with what revision B did about each. |
| `VERIFICATION.md` | The commands run in this container, their output, what passed and failed, what was not tested. |
| `run_all.sh` | Runs everything except the media. |
| `PROGRESS.md`, `PROGRESS_REVB.md` | Work logs for interrupted runs (first build; revision B update). |

## Part-to-body mapping (Glide, design mass)

Produced by `python gen_mjcf.py --print-mapping`. The contingency (2,505 g design mass over the
2,360 g roll-up, factor 1.061) is spread uniformly over every part; `--mass rollup` and `--mass cap`
give the other two cases. The generator asserts that the parts sum to the spec roll-up and the model
total to the spec design mass.

| Model body | Spec parts in it | Roll-up mass (g) | Model mass (g) |
|---|---|---|---|
| torso | torso shell, frame, keel plates and connector, Pi 5, power board, spine controller and IMU, N1 and T1 servos, fan, depth sensor, lights, stop button and USB-C, wiring and fasteners; and from the Glide: tub, fenders, bow skirt, HL and HR servos, skeg, battery, bay and hatch, boost converter, Glide board, cliff sensors, bumper switches, belly contacts, front pads, wiring, fasteners | 1282.0 | 1360.8 |
| tail | tail | 16.0 | 17.0 |
| neck_lower_link | neck lower link, N2 servo, half of the neck sleeve and trunk cable | 101.0 | 107.2 |
| neck_upper_link | neck upper link, H1 servo, half of the neck sleeve and trunk cable | 64.0 | 67.9 |
| wrist | H2 servo | 18.0 | 19.1 |
| head_cradle | H3 servo | 18.0 | 19.1 |
| head | head shell, bill, head frame and speaker chamber, eyes, microphones, speaker, amplifier, camera and camera bridge board, USB hub, head lights, wiring | 235.0 | 249.4 |
| crest | crest lever assembly (fixed: the lever is manual, no degree of freedom) | 14.0 | 14.9 |
| swing_arm_left / right | swing arm | 20.0 each | 21.2 each |
| wheel_left / right | hub motor | 260.0 each | 276.0 each |
| tail_wheel | tail wheel | 52.0 | 55.2 |
| **total** | 62 parts | **2360.0** | **2505.0** |

Wade: the duck core as above, the pelvis parts, battery, controller and hip-yaw servo bodies on the
torso, and per leg: hip yoke (+ roll servo), hip cross (+ pitch servo), thigh (+ knee servo, knee
boot), shank (+ ankle servo, ankle boot), foot. Total 2,640 g (spec design mass with duck); centre of
mass 200.3 mm high (spec estimate 201.0).

## Modelling choices that matter

- **Servos:** `intvelocity` actuators: the control is the setpoint speed, clamped to the spine's speed
  cap (revision B: hips 60 deg/s); the setpoint is clamped to the joint range less 2 degrees; force is
  clamped to stall x the spec cap (STS3215 50% neck, 60% hips, 25% while the hips retract; XL330 at
  0.6 A; Wade legs 80%). The motor's torque-speed line is joint damping (stall / no-load speed).
- **Hub motors:** velocity actuators (spec 0.25 N-m assumed figure, 210 rpm no-load; unverified) with an
  integral correction standing in for the motor's internal speed loop. Wheels limited to the revision B
  caps: 0.20 m/s, 0.25 m/s with floor confirmed, 0.05 m/s reversing, 65 deg/s turning, 2.0 m/s2 braking.
- **Cliff sensors:** ray casts sampled every 10 ms, 5 ms latency, two confirming readings, 20 ms reaction
  (45 ms worst case, the spec's assumed figure); depth sensor 8 x 4 rays at 15 Hz.
- **Tail wheel:** a sphere on a ball joint, so it rolls freely forward and sideways like the omni wheel.
- **Contacts:** tyre friction 0.7 (spec assumption; the worst cases try 0.3 to 1.0), pads 0.9, shells
  0.35, bill 0.6, soles 0.8 (estimates); 3% rolling resistance on the tyres (MASTER_SPEC 6.6).
- **Colours:** from spec `colours` (Limestone, Oat, Saffron, Basalt, Soot, Teal, Amber, Gloss black).

## Bench tests that must confirm the assumptions

The cliff-sensor edge-to-brake time (45 ms) and readings on dark and glossy desks; hub-motor torque,
speed and braking; the yaw stop when turning; hip servo command at 60 deg/s at the heaviest mass; knock
impact on a force plate; the slope at which the robot slides on a slippery surface; real floor friction.
