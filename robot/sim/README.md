# Risha physics simulation (revision C)

A computer check of the Risha design, and moving pictures of the robot. `design/budgets.py` checks the
design with hand formulas; this directory checks the same claims with a physics engine (MuJoCo) and says
where the two disagree. Everything is generated from `design/spec.json` (revision C) at run time, and every
result carries a stamp of the spec values it was made from: `make_report.py` refuses a result made from other values.
**Nothing here is tested on hardware.**

Start with **SIM_REPORT.md** (a short summary, the claims table, the low-friction results and what a
simulation cannot show), then **SPEC_ISSUES.md**.

## Result of the last run (revision C, spec sha256 7c9fa276..., 2026-12-16)

- Models: 2,522 g (Glide, design mass), 2,379 g (parts roll-up), 2,640 g (Wade with the duck). Each
  equals the spec; the centre of mass is within 0.05 mm of the spec sitting and standing.
- 272 claims compared: 214 agree, 1 goes beyond a rating, 25 cannot be compared, 32 disagree (information-only rows:
  cases the revision C motion rules refuse, and pose changes without the wheel hold). 159 rows check a safety rule;
  **1 disagrees**, and it is listed: backing off with no path to retrace, on a shelf with a second edge close behind,
  ends 8.6 mm from the back edge (rule 10 mm); revision C keeps that back-off off until the week-7 edge bench (C-22).
  `revc_claims.py`: 143 rows. Spec stamp: 0 of 52 results made from other spec values.
- Desk edge, revision C motion rules (standing only, retrace-only reversing, side cliff sensors, worst of thin ray and
  25-degree cone, 45 and 60 ms edge-to-brake; `results/derived_dyn.json`): forward at 0.15 m/s 15.5 mm (rule 15);
  depth rule at 0.18 m/s 16.2 mm; depth-sensor fault at 0.18 m/s 12.2 mm (rule 10); reversing back along the path 17.5 mm
  (rule 10); arcs 17.9 mm (17.5 on slopes); turning on the spot at 50 deg/s 15.2 mm level, 13.0 mm on slopes (rule 10).
  Nothing fell in any run.
- Slope, held with the wheels braked, standing: first slide at 14.0 / 12.0 / 9.25 degrees at floor friction 0.5 / 0.4 / 0.3
  (spec 14 / 12 / 9.25). The 7 degree stop-and-sit rule is below all of them.
- Pose changes on a desk sloping 6.9 degrees toward an edge, nearest wheel 15 mm from it, wheel hold on: tall to sit
  7.84 mm, tall to stand 8.94 mm, stand to sit 12.76 mm closest; no falls. Slope rising under a moving robot: 16.66 mm.
- Knock (pose H2 28 deg, revision C profile): 7.74 N held, 8.39 N impact with a 3x stiffer tip and the surface 10 mm
  higher (limits 8 and 12 N).
- Brake margin (step brake, standing): 2.48 level, at least 2.14 up to 7 degrees (rule at least 2.0).
- `run_all.sh` exit 0; tests 48 passed, 2 expected failures (strict xfail, each a listed conflict); with the four report
  tests added on 2026-12-17 (`tests/test_report_explanations.py`, same results, report text only) 52 passed, 2 expected failures. Full run 9,665 s
  (2 h 41 min) at `nice -n 19` on a shared 4-core machine; `derive_dyn.py` and `plot_revc.py` exit 0 after it.
- The figures of the revision B run (2,505 g model, 21 safety rows disagreeing) are kept in VERIFICATION.md section
  "Revision B record".

## How to run

```
. <python env with mujoco 4.0.1, numpy, scipy, matplotlib, pytest>/bin/activate
cd robot/sim
./run_all.sh                    # models + checks, all experiments, the revision C experiments, SIM_REPORT.md, tests (about 2 h 40 min)
python derive_dyn.py results/derived_dyn.json   # the figures the spec quotes, from the results (156 values)
python plot_revc.py results/edge_margins.png results/spin.png   # needs results/edge_sweep_revB.json and revc_spin_65_slope7_rejected.json, see below
MUJOCO_GL=egl python media.py   # stills, MP4 clips and poster JPEGs in media/ (needs ffmpeg and EGL)
```

`plot_revc.py` draws revision B against revision C. Its revision B curves need the revision B `edge_sweep.json`
(copy it to `results/edge_sweep_revB.json` before a revision C run replaces it; the script refuses a file stamped with
another revision) and the dyn lane's rejected 65 deg/s case (`design/rev-c/evidence/dyn/results/revc_spin_65_slope7_rejected.json`).
Copy both in for the plot only, then remove them (they carry no revision C stamp).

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
| `exp_revc.py` | Revision C motion rules: straight runs, retrace reversing, arcs, spin, slopes, slope entry, pose changes, back-off, knock pose, brake by slope (`results/revc_*.json`); runs only when the spec has the retrace rule. |
| `revc_claims.py` | The revision C rows of the report, including one row per figure the spec quotes from the results (143 rows). |
| `derive_dyn.py`, `plot_revc.py` | The figures the spec quotes (`results/derived_dyn.json`); the revision B against revision C plots (`results/edge_margins.png`, `results/spin.png`). |
| `exp_wade.py` | Wade experiments (static and quasi-static only; nothing walks). |
| `results/` | JSON results and PNG plots of the last run (kept in the repository). |
| `make_report.py`, `report_text.py` | Build `SIM_REPORT.md`: the table and every sentence from `results/`. |
| `known_conflicts.py` | The safety rows known to break a spec rule, each with a proposal id and a plain sentence (revision C: one, the bench-gated back-off). |
| `checks/` | Small stand-alone checks quoted in SPEC_ISSUES.md and the proposals. |
| `media.py`, `media/` | Still renders (PNG), clips (H.264 MP4, 1280x720, 30 fps, each under 3 MB) and a poster JPEG per clip; `reverse_glancing_edge.mp4` shows the revision C retrace (the revision B free-reversing fault, D1, is the extra job `reverse_glancing_revb`). Speeds, yaw cap, beam and knock pose come from the spec. |
| `wade_rl/` | Learning scaffold for the leg kit: environment class and smoke test. **No walking policy has been trained.** |
| `tests/` | `test_gen.py`, `test_lowmu.py`, `test_claims.py`, `test_stamp.py` (spec stamp: a result made from other spec values is refused), `test_report_explanations.py` (every disagreeing row of SIM_REPORT.md is explained, each in its own words; "In short" quotes the revision C rows): 53 tests in all (51 pass, 2 strict xfail with their proposal id). |
| `SPEC_ISSUES.md` | Errors and gaps found in the spec, with what revisions B and C did about each (revision C: its `design/rev-c/CHANGES.md` row), and R1 to R10 for the review findings. |
| `VERIFICATION.md` | The commands run, their output, what passed and failed, what was not tested. |
| `run_all.sh` | Runs everything except the media. |
| `PROGRESS.md`, `PROGRESS_REVB.md` | Work logs for interrupted runs (first build; revision B update). |

## Part-to-body mapping (Glide, design mass)

Produced by `python gen_mjcf.py --print-mapping` (revision C). The contingency (2,522 g design mass over the
2,379 g roll-up, factor 1.060) is spread uniformly over every part; `--mass rollup` and `--mass cap`
give the other two cases. The generator asserts that the parts sum to the spec roll-up and the model
total to the spec design mass.

| Model body | Spec parts in it | Roll-up mass (g) | Model mass (g) |
|---|---|---|---|
| torso | torso shell, frame, keel plates and connector, Pi 5, power board, spine controller and IMU, N1 and T1 servos, fan, depth sensor, lights, stop button and USB-C, wiring and fasteners; and from the Glide: tub, fenders, bow skirt, HL and HR servos, skeg, battery, bay and hatch, boost converter, Glide board, cliff sensors, bumper switches, belly contacts, front pads, wiring, fasteners | 1301.0 | 1379.2 |
| tail | tail | 16.0 | 17.0 |
| neck_lower_link | neck lower link, N2 servo, half of the neck sleeve and trunk cable | 101.0 | 107.1 |
| neck_upper_link | neck upper link, H1 servo, half of the neck sleeve and trunk cable | 64.0 | 67.8 |
| wrist | H2 servo | 18.0 | 19.1 |
| head_cradle | H3 servo | 18.0 | 19.1 |
| head | head shell, bill, head frame and speaker chamber, eyes, microphones, speaker, amplifier, camera and camera bridge board, USB hub, head lights, wiring | 235.0 | 249.1 |
| crest | crest lever assembly (fixed: the lever is manual, no degree of freedom) | 14.0 | 14.8 |
| swing_arm_left / right | swing arm | 20.0 each | 21.2 each |
| wheel_left / right | hub motor | 260.0 each | 275.6 each |
| tail_wheel | tail wheel | 52.0 | 55.1 |
| **total** | 62 parts | **2379.0** | **2522.0** |

Wade: the duck core as above, the pelvis parts, battery, controller and hip-yaw servo bodies on the
torso, and per leg: hip yoke (+ roll servo), hip cross (+ pitch servo), thigh (+ knee servo, knee
boot), shank (+ ankle servo, ankle boot), foot. Total 2,640 g (spec design mass with duck); centre of
mass 200.3 mm high (spec estimate 201.0).

## Modelling choices that matter

- **Servos:** `intvelocity` actuators: the control is the setpoint speed, clamped to the spine's speed
  cap (from the spec's joint speed table); the setpoint is clamped to the joint range less 2 degrees; force is
  clamped to stall x the spec cap (STS3215 50% neck, 60% hips, 25% while the hips retract; XL330 at
  0.6 A; Wade legs 80%). The motor's torque-speed line is joint damping (stall / no-load speed).
- **Hub motors:** velocity actuators (spec 0.25 N-m assumed figure, 210 rpm no-load; unverified) with an
  integral correction standing in for the motor's internal speed loop. Wheels limited to the spec's caps
  (revision C: 0.15 m/s, 0.18 m/s with floor confirmed, 0.05 m/s reversing (retrace only), 50 deg/s turning on the spot,
  30 deg/s in an arc, 2.0 m/s2 braking; slope mode 0.12 m/s, 30 deg/s, 1.8 m/s2).
- **Cliff sensors:** ray casts sampled every 10 ms, 5 ms latency, two confirming readings, 20 ms reaction
  (45 ms on an even loop; the spec's worst case, 55 ms, adds loop jitter, and the sweeps also run 60 ms, which covers it);
  the revision C experiments run every case with the thin ray and the spec's 25 degree cone and quote the worse. Depth sensor 8 x 4 rays at 15 Hz.
- **Edge figures:** the closest a wheel centre comes to the edge at any time during the stop (the resting figure is
  kept alongside).
- **Tail wheel:** a sphere on a ball joint, so it rolls freely forward and sideways like the omni wheel.
- **Contacts:** tyre friction 0.7 (spec assumption; the edge sweeps try 0.3, 0.5 and 0.8, the spec's cases 0.5 to 1.0), pads 0.9, shells
  0.35, bill 0.6, soles 0.8 (estimates); 3% rolling resistance on the tyres (MASTER_SPEC 6.6).
- **Colours:** from spec `colours` (Limestone, Oat, Saffron, Basalt, Soot, Teal, Amber, Gloss black).

## Bench tests that must confirm the assumptions

The cliff-sensor edge-to-brake time (55 ms worst case) and the cone beam and readings on dark and glossy desks; hub-motor torque,
speed and braking; the yaw stop when turning; hip servo command at 60 deg/s at the heaviest mass; knock
impact on a force plate; the slope at which the robot slides on a slippery surface; real floor friction.
