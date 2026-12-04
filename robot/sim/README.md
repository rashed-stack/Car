# Risha physics simulation (revision B)

A computer check of the Risha design, and moving pictures of the robot. `design/budgets.py` checks the
design with hand formulas; this directory checks the same claims with a physics engine (MuJoCo) and says
where the two disagree. Everything is generated from `design/spec.json` (revision B) at run time.
**Nothing here is tested on hardware.**

Start with **SIM_REPORT.md** (a short summary, the claims table, the low-friction results and what a
simulation cannot show), then **SPEC_ISSUES.md**.

## Result of the last run (revision B, after the body review D1 to D10)

- Models: 2,505 g (Glide, design mass), 2,360 g (parts roll-up), 2,640 g (Wade with the duck). Each
  equals the spec; the centre of mass is within 0.05 mm of the spec sitting and standing.
- 121 claims compared: 67 agree, 1 goes beyond a rating, 19 cannot be compared, 34 disagree. 43 rows check
  a safety rule; **21 of them disagree**. SIM_REPORT.md lists all 21 at the top, each tied to a spec-change proposal
  (P11 to P18 in `review/body/SPEC_CHANGES_PROPOSED.md`) through `known_conflicts.py`.
- Desk edge, every approach angle, closest a wheel centre comes to the edge during the stop (45 ms edge-to-brake):
  forward 12.5 mm standing / 12.7 mm tall at 88.75 deg (rule 15 mm); depth-sensor fault 12.3 / 12.6 mm (rule 10 mm);
  **reversing -0.3 mm standing / -3.3 mm tall at 76.25 deg** (rule 10 mm; below zero the wheel centre is past the edge);
  reversing square-on 9.3 mm standing, 5.3 mm tall; turning on the spot at 65 deg/s 15.9 mm standing, 13.1 mm tall
  (rule 10 mm). Nothing fell in any run.
- Slope, held with the wheels braked: first slide at 13.0 / 11.25 / 9.0 degrees at floor friction 0.5 / 0.4 / 0.3
  (spec 14 / 12 / 10). The 7 degree stop-and-sit rule is below all of them.
- Knock: 6.5 N impact, 6.43 N held with the surface where the depth sensor says (limits 12 and 8 N); 26.3 N if the
  surface is 10 mm higher, which the spec's surface tolerance allows.
- Brake margin: 2.38 level, 2.00 facing down 5 degrees, 1.88 at 7 degrees (rule at least 2.0).
- `run_all.sh` exit 0 (every broken rule is listed with a proposal); tests 35 passed, 5 expected failures (strict xfail,
  each a listed conflict). Full run 4,154 s (69 min) on a shared 4-core machine.

## How to run

```
. <python env with mujoco 4.0.1, numpy, scipy, matplotlib, pytest>/bin/activate
cd robot/sim
./run_all.sh                    # models + checks, all experiments, learning smoke test, SIM_REPORT.md, tests (about 45-70 minutes)
MUJOCO_GL=egl python media.py   # stills, MP4 clips and poster JPEGs in media/ (needs ffmpeg and EGL)
```

`run_all.sh` stops with a non-zero exit code if `make_report.py` finds a safety row that disagrees with the spec and is
not listed in `known_conflicts.py` with a proposal id, or a listed row that no longer disagrees. `RISHA_SIM_QUICK=1`
runs the edge sweeps with a few cases only (to check the code; its figures are not the results).

Single pieces:

```
python gen_mjcf.py --all --check          # write the four models, print mass / centre-of-mass / settle checks (results/models.json)
python gen_mjcf.py --print-mapping        # part-to-body table
python exp_glide.py brake tilt            # some Glide experiments (names: sit_stand glide20 glide25 turn brake thresholds tilt
                                          #   cliff edge_sweep edge_turn edge_cone edge_slope spin_edge lowmu_cliff lowmu_tilt
                                          #   neck knock static)
python exp_wade.py                        # Wade: ready, squat, rig, tilt
python wade_rl/smoke_test.py 1500         # learning scaffold smoke test
python -m pytest -q tests                 # about 12 s; needs results/ from the experiments
python make_report.py                     # rebuild SIM_REPORT.md from results/ (exit code as above)
python checks/lead.py .                   # sensor spots relative to the wheels, per pose
python checks/slowrev.py .                # reversing square-on at lower reverse caps (about 30 s)
python checks/instab.py .                 # which slope runs hit MuJoCo's instability warning (about 5 minutes)
```

## Layout

| Path | What it is |
|---|---|
| `gen_mjcf.py` | Model generator. One body per link, mass and inertia rolled up from the spec parts, joints at the spec origins, axes and ranges, servo and hub-motor actuators with the spec limits, coloured primitives. Assumptions not in the spec are in its `ASSUMED` dictionary. |
| `models/` | Generated MJCF: `risha_glide.xml` (design mass, with sit/stand/tall keyframes), `risha_glide_rollup.xml` (parts roll-up, no contingency), `risha_wade.xml`, `risha_wade_leg_rig.xml` (the spec's single-leg rig). Do not edit by hand. |
| `simlib.py` | Shared simulation helpers: the spine-like servo and wheel control, contact force readers, camera and video writer. |
| `exp_glide.py` | Glide experiments; each writes `results/<name>.json` and, for most, a plot. Desk edge: `cliff` (the spec's cases), `edge_sweep` (every approach angle), `edge_turn` (turning on the spot and arcs), `edge_cone` (cone-shaped sensor beam), `edge_slope` (desk sloping down to the edge), `spin_edge`, `lowmu_cliff`; slope: `lowmu_tilt` (held slopes); `knock` (surface higher or lower than estimated); `brake` (level and down-slope). |
| `exp_wade.py` | Wade experiments (static and quasi-static only; nothing walks). |
| `results/` | JSON results and PNG plots of the last run (kept in the repository). |
| `make_report.py`, `report_text.py` | Build `SIM_REPORT.md`: the table and every sentence from `results/`. |
| `known_conflicts.py` | The safety rows known to break a revision B rule, each with a proposal id and a plain sentence. |
| `checks/` | Small stand-alone checks quoted in SPEC_ISSUES.md and the proposals. |
| `media.py`, `media/` | Still renders (PNG), clips (H.264 MP4, 1280x720, 30 fps, each under 3 MB) and a poster JPEG per clip; `reverse_glancing_edge.mp4` shows the D1 fault. |
| `wade_rl/` | Learning scaffold for the leg kit: environment class and smoke test. **No walking policy has been trained.** |
| `tests/` | `test_gen.py` (15 tests: mass, joints, ranges, actuators, settling), `test_lowmu.py` (6: held slopes, low-friction edge, spin), `test_claims.py` (19: every safety disagreement listed, list not stale, report generated from results, exit code, edge-case coverage, ray and cone, knock limits). Tests that the revision B design cannot pass are strict xfail with their proposal id. |
| `SPEC_ISSUES.md` | Errors and gaps found in the spec, with what revision B did about each, and R1 to R10 for the review findings. |
| `VERIFICATION.md` | The commands run, their output, what passed and failed, what was not tested. |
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
  (45 ms worst case, the spec's assumed figure; the sweeps also run 60 ms); `edge_cone` repeats the worst cases with a
  15 and 25 degree cone. Depth sensor 8 x 4 rays at 15 Hz.
- **Edge figures:** the closest a wheel centre comes to the edge at any time during the stop (the resting figure is
  kept alongside).
- **Tail wheel:** a sphere on a ball joint, so it rolls freely forward and sideways like the omni wheel.
- **Contacts:** tyre friction 0.7 (spec assumption; the edge sweeps try 0.3, 0.5 and 0.8, the spec's cases 0.5 to 1.0), pads 0.9, shells
  0.35, bill 0.6, soles 0.8 (estimates); 3% rolling resistance on the tyres (MASTER_SPEC 6.6).
- **Colours:** from spec `colours` (Limestone, Oat, Saffron, Basalt, Soot, Teal, Amber, Gloss black).

## Bench tests that must confirm the assumptions

The cliff-sensor edge-to-brake time (45 ms) and readings on dark and glossy desks; hub-motor torque,
speed and braking; the yaw stop when turning; hip servo command at 60 deg/s at the heaviest mass; knock
impact on a force plate; the slope at which the robot slides on a slippery surface; real floor friction.
