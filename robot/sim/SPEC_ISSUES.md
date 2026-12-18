# Spec issues found while building the simulation

Each item gives the evidence, what the model uses instead, and whether it changes a result.
Nothing here was changed in spec.json or MASTER_SPEC.md. Items 1 to 9 were written against revision A;
each now says what revision B did about it. Every item now also says what revision C did about it, with its row in
`design/rev-c/CHANGES.md` (APPLY step 11). The figures of the revision C run are in SIM_REPORT.md and VERIFICATION.md;
the figures quoted under each item below are from the revision B run and are kept as the record.

## 1. H2 head pitch: axis sign contradicts "positive looks up"

**Resolved in revision B** (CHANGES.md rows M1 and D4a): the spec axis is now (0, -1, 0); the model takes it from the spec.

- Evidence: spec `joints` H2_head_pitch has axis (0, 1, 0), zero "bill level; positive looks up". In the
  spec frame (x forward, y left, z up) a positive right-hand rotation about +y turns +x towards -z, so a
  positive angle tips the bill down. N1 ("positive leans forward", axis +y) is consistent; H2 is not.
- Model: H2 axis is (0, -1, 0) so that the stated sense and range (-45 to 40) are kept.
- Effect: sign convention only; no result changes.

## 2. Tall pose is at the end of the hip range, and the spine clamps 2 degrees short of it

**Resolved in revision B** (CHANGES.md row M13): tall is now defined at hip 33 deg, the last angle inside the clamp. It still has no margin (the audit and CHANGES.md part 1 say so); the model settles at 32.6 deg.

- Evidence: HL/HR range -20 to 35 deg; `poses_deg.tall` = 35; `safety_limits.joint_range` = "Joint table less
  2 degrees: clamp". The spine therefore cannot command the tall pose.
- Model: the setpoint clamp is range less 2 deg, as written. The tall pose settles at 32.6 deg (33 deg clamp,
  less the servo's position error under load).
- Effect: simulated tall pitch 12.7 deg (spec 13.3) and collar rise 27.9 mm (spec 29.3). Fix in the spec:
  widen the hip range to 37 deg or define tall as 33 deg.

## 3. Wade hip pitch: sign of flexion not stated

**Resolved in revision B** (CHANGES.md row D4b): hip pitch axis (0, -1, 0), flexion positive; gen_mjcf asserts it.

- Evidence: `undercarriages.wade.joints` hip_pitch_* axis (0, 1, 0), range -45 to 95, no sign statement. The
  ready stance puts the knee 32 mm ahead of the hip axis (thigh forward 29 deg). With axis +y a forward
  thigh is a negative angle, which would leave 95 deg of backward swing: not a usable range.
- Model: axis (0, -1, 0) for hip pitch (flexion positive). Knee (0 to 130, "bends forward") and ankle use +y.
- Effect: none on results if the spec meant flexion positive.

## 4. Wade right leg yaw and roll ranges are not mirrored

**Resolved in revision B** (CHANGES.md row D4c): right yaw -40..25, roll -30..20 in the spec.

- Evidence: hip_yaw_left and hip_yaw_right both -25 to 40 about +z; hip_roll_left and hip_roll_right both
  -20 to 30 about +x. For a mirror-symmetric pair the right leg's ranges should be the negatives (-40 to 25,
  -30 to 20), otherwise the right leg can turn out further than in, the opposite of the left.
- Model: right-leg yaw and roll ranges mirrored. Range widths are unchanged (tested in tests/test_gen.py).

## 5. Wheel motor figures: spec placeholder vs listing (research/06)

**Revision C:** unchanged; the assumed hub-motor figures stay until bench gate G0 (no CHANGES.md row).

**Partly resolved in revision B** (CHANGES.md row D6): mass now 260 g each from the listing; torque and speed stay the conservative assumed figures (0.25 / 0.2 N-m, 210 rpm) until bench gate G0. The model uses them.

- Evidence: spec `actuators` hub motor: stall 0.25 N-m (placeholder equal to the bench-gate peak), rated 0.2
  N-m, about 210 rpm, 250 g, all unverified. Research brief 06 (listing level): rated 0.25 N-m, locked-rotor
  0.85 N-m, about 260 g.
- Model: spec figures by default (torque limit 0.25 N-m, 210 rpm no-load). The threshold and braking
  experiments are also run with 0.85 N-m. Mass stays at the spec 250 g per motor (the listing's +20 g total
  is inside the 148 g contingency spread over the model).
- Effect: see SIM_REPORT.md; the 8 mm square edge and hard braking are torque-limited with the placeholder.

## 6. Hip static torque formula counts the wheel's own weight

**Resolved in revision B** (CHANGES.md row D3d): 0.261 N-m standing; simulated 0.229 N-m (agrees).

- Evidence: `torque_checks.hips.static_Nm` = wheel_load_N x lever_mm = 8.22 N x 47.7 mm = 0.392 N-m. The hub
  motor (250 g) is carried on the swing arm, so its weight (2.45 N) does not load the hip servo; and the
  horizontal lever at the stand pose is about 45 mm (48 mm arm at 13.5 + 7 deg).
- Simulated: wheel contact load 8.20 N (agrees), hip static torque 0.244 N-m (spec 0.392, -38%).
- Effect: the spec is conservative here, so its hip margins are understated, not overstated. No change used.

## 7. The knock limit is a torque cap; it does not bound the impact

**Resolved in revision B** (CHANGES.md rows D2a, D2b): separate held (8 N) and impact (12 N) limits, a slow final approach and a soft tip cap. Simulated held 6.4 N, impact 6.5 N.

- Evidence: `contact_forces_N` bill tip: 8 N from "N1 torque-limited to 0.48 N-m during the tap, plus up to
  0.47 N-m from the weight". This is a quasi-static figure. The head arrives with momentum that the torque
  cap does not remove (head plus reflected rotor inertia of the STS3215; the reflected inertia used,
  0.028 kg m2, is unverified).
- Simulated: steady press 9.1 N (agrees within 15%); peak at the tap 31 N at the 150 deg/s N1 speed cap and
  18 N at 30 deg/s. Peak values depend on the assumed contact stiffness and reflected inertia.
- Suggested spec change: add a speed limit for the last part of the tap, and state the knock force as a peak.

## 8. Brake rule has no jerk limit

**Resolved in revision B** (CHANGES.md rows D3a, D3b): the step brake margin (2.38, rule at least 2.0) is now the stated figure, and planned stops ramp over 0.2 s.

- Evidence: `safety_limits.wheels.brake_m_s2` = 2.0 and `stability.pitch_over_limit_m_s2` = 5.98 (closed form,
  steady deceleration). The spine rule does not say how fast the brake rate is applied.
- Simulated: quasi-static tail lift at 5.65 m/s2 (agrees); applied as a step, the compliant hips and neck
  overshoot and the tail lifts at 5.0 m/s2, so the margin over 2.0 m/s2 is 2.5, not 2.99.
- Effect: margin still above 2. Suggest the spine ramps the brake rate (the model's 0.2 s ramp removes the
  overshoot).

## 9. Missing figures the simulation had to assume

**Revision C:** the cliff timing gains a stated worst case (55 ms edge-to-brake, CHANGES.md C-122 and C-123; the model change is C-124) and the cliff beam a stated assumption (C-20). The model keeps its 45 ms even-loop sampling and also runs 60 ms, which covers the 55 ms worst case (C-135). The other estimates stay in `gen_mjcf.ASSUMED`.

**Partly resolved in revision B** (CHANGES.md rows D1a and D3f): the cliff-sensor timing and posture rates are now in the spec. The servo gains, rotor inertia, contact figures, yaw acceleration and floor friction are still estimates in `gen_mjcf.ASSUMED`.

All in `gen_mjcf.ASSUMED` and marked as estimates: servo position gains and damping, reflected rotor
inertia, dry friction, hub motor speed-loop gain (the spec says the loop is inside the motor), pad, shell,
bill and sole friction, contact softness, the rounded-threshold profile (20 mm radius hump), yaw
acceleration for turns (4 rad/s2), sensor noise levels for the learning scaffold. The XL330 torque at the
0.6 A cap is taken as stall x 0.6 / 1.47 A = 0.21 N-m (the 1.47 A stall current is the figure budgets.py
uses; the spec's contact table says "about 0.2 N-m").

# Revision B

Found while bringing this package up to revision B (`design/spec.json`, revision B). Nothing in `design/`
was changed. Where the spec could be read two ways, the model uses the safer reading.

## B1. The low-friction slope figures in the spec come from this same model

**Resolved in revision C, C-27:** the spec now quotes the held-slope figures (14.0 / 12.0 / 9.25 deg).

**Superseded by R3 below (finding D3):** the figures came from a ramped tilt table that reports late; held slopes fail about 1 degree lower.

- Evidence: `safety_limits.slope.first_failure_by_friction_deg` (14.0 / 12.0 / 10.0 deg at friction
  0.5 / 0.4 / 0.3) was copied from the audit's run of this simulation (`evidence/audit/lowmu_tilt.py`).
  The new `lowmu_tilt` experiment reproduces it exactly, so the three "agrees" rows show the result is
  repeatable, not that it is independently confirmed.
- Effect: none on the rule (7 deg stays below 10 deg). A bench tilt test on a slippery surface should
  confirm the 10 deg figure before the slope rule is relied on.

## B2. Spinning beside a desk edge was only stated for friction 0.5 and 1.0

**Resolved in revision C, C-24 and C-29:** turning on the spot is capped at 50 deg/s (30 in slope mode), standing only, and the spec quotes the simulated spin figures.

**Updated:** `edge_turn` now turns on the spot at every approach angle, standing and tall, at friction 0.3 / 0.5 / 0.8 (R1). The figures below were resting margins; the closest approach is lower (R9).

- Evidence: `stability.tail_swing_simulated_mm` (17.2 mm at 65 deg/s) covers friction 0.5 and 1.0.
  The low-friction desk-edge results cover straight stops only.
- Model: `lowmu_cliff` now also turns on the spot at the 65 deg/s cap at friction 0.3 and 0.4 (40 runs):
  worst 16.6 mm, rule 10 mm, nothing fell. No spec change needed; the spec could quote this figure.

## B3. Reversing margin has no room for error at any friction

**Resolved in revision C, C-22:** the wheels reverse only back along the path just driven (retrace).

**Superseded by R1, R2 and R9 below:** the 10.1 mm was a resting figure for the standing pose only. The closest approach is 9.3 mm standing and 5.3 mm tall square-on, and below zero at glancing angles.

- Evidence: reversing at 0.05 m/s leaves 10.1 mm against the 10 mm rule at friction 0.3 to 1.0 alike
  (`cliff`, `lowmu_cliff`). The spec records this (`safety_limits.cliff.bench_confirmation`, CHANGES.md
  AF5): each extra 10 ms of sensor-to-brake time costs 0.5 mm.
- Effect: none in the model. The bench must measure the edge-to-brake time before the reverse cap is
  trusted.

# Review findings D1 to D10 (body review, 2026-12-03)

The independent review (`review/body/D-findings.md`, verdicts in `D-verdicts.md`) found that several revision B figures
were measured too narrowly. The package now measures them as the review asked, and the spec conflicts that remain are listed
in `known_conflicts.py`, each with a proposal in `review/body/SPEC_CHANGES_PROPOSED.md` (P11 to P18). No rule, case or
tolerance was changed to make a row pass. Figures are from the run in VERIFICATION.md.

## R1 (D1). The worst-case edge search missed glancing approaches

**Resolved in revision C, C-17, C-21 and C-29 (P11):** two side cliff sensors, forward caps 0.15 / 0.18 m/s, and the spec quotes closest-approach figures. Known-conflict list: no longer listed.

- Evidence: `edge_sweep` (48 approach angles, 0 to 88.75 deg, 1.25 deg steps from 60 deg; standing and tall; design and
  hard-cap mass; tyre friction 0.3 / 0.5 / 0.8; three sensor sampling phases; 45 and 60 ms edge-to-brake; 10,368 runs).
  Closest approach of a wheel centre, 45 ms: forward 12.5 mm standing and 12.7 mm tall at 88.75 deg (rule 15 mm; under it
  from 82.5 deg standing, 85 deg tall); depth-sensor fault 12.3 / 12.6 mm (rule 10 mm, met); **reversing -0.3 mm standing
  and -3.3 mm tall, both at 76.25 deg** (rule 10 mm). At 60 ms: forward 12.4 / 12.7, reversing -0.5 / -3.5 mm.
  `edge_turn` arcs at the speed and yaw caps: forward standing 13.5 mm (rule 15), reversing standing 8.6 mm and tall 5.7 mm
  (rule 10). The spec's own five basis cases still pass forward (`cliff`: 19.2 mm).
- Cause: near parallel to the edge the first sensor over the drop is a bow sensor, 12 mm outboard of the tyre; reversing,
  it trails the drive wheel.
- Model: unchanged. Listed in `known_conflicts.py` (P11). Proposal P11.

## R2 (D2, F1). Reversing in the tall pose

**Resolved in revision C, C-22 and C-25 (P12):** the wheels move only in the standing pose, and reversing only retraces the path just driven.

- Evidence: stern sensor spot behind the tail-wheel centre, settled model: 18.0 mm seated, 15.2 standing, 13.1 tall
  (spec: 18 for every pose). Reversing square-on at 0.05 m/s: closest 9.3 mm standing, **5.3 mm tall** (`cliff`). A lower
  reverse cap does not restore 10 mm in tall: 0.04 / 0.03 / 0.02 m/s give 6.1 / 6.8 / 7.5 mm (`checks/slowrev.py`).
- Model: every pose that travels (standing, tall) now reverses in `cliff`, `edge_sweep`, `edge_turn`, `edge_cone`,
  `edge_slope` and `lowmu_cliff`. Sitting does not travel (pads down, motors off), so it is not an edge case. Proposal P12.

## R3 (D3). Slope first-failure figures

**Resolved in revision C, C-27 (P13):** held-slope first failure 14.0 / 12.0 / 9.25 deg; TALL is refused on a slope (slope mode).

- Evidence: `lowmu_tilt` now bisects on slopes held 15 s (0.25 deg resolution, every pose, side slope at each friction,
  nose-up and nose-down too at 0.3). First slide at friction 0.5 / 0.4 / 0.3: **13.0 / 11.25 / 9.0 deg** (holds at 12.75 /
  11.0 / 8.75), always the tall pose on a side slope; spec 14.0 / 12.0 / 10.0. The ramped tilt table still gives the spec's
  figures (14.0 / 12.0 / 10.0), which is why they were too high. 1.86 times the 7 deg rule at friction 0.5 (spec: a factor
  of 2), 1.29 at 0.3. The 7 deg rule stays below every failure.
- One run in the bisection set (friction 0.3, tall, nose-down, 12 deg) hit MuJoCo's unstable-acceleration warning after it
  had slid 36 m; it is a failure either way and does not move any figure (`checks/instab.py`). Proposal P13.

## R4 (D4). The cliff sensor's beam width

**Resolved in revision C, C-20 (P14):** the spec states a 25 degree cone beam; the revision C experiments (`exp_revc.py`) run the ray and the cone and quote the worse.

- Evidence: `edge_cone` repeats the worst cases with a cone (15 and 25 deg full angle) that reads the desk while any part
  of its spot is on it. Closest approach, ray / 15 deg / 25 deg: forward square 23.0 / 17.1 / 12.5 mm; forward 70 deg 19.3 /
  12.8 / 8.4; forward 85 deg 14.0 / 7.6 / 3.3; depth-sensor fault 15.4 / 8.9 / 4.7; reversing standing 9.3 / 8.8 / 6.8;
  reversing tall 5.3 / 5.3 / 5.0; reversing standing at 77.5 deg 0.8 / -5.0 / -9.3. Worst against its rule: 15.0 mm under
  (15 deg cone), 19.3 mm under (25 deg cone). A cone is never allowed to read farther than the thin ray.
- Model: the thin ray stays the default; the cone is reported beside it. Proposal P14.

## R5 (D5). The knock on a surface higher than estimated

**Resolved in revision C, C-28, C-96 and C-117 (P15):** slow final approach from 25 mm, N1 capped at 0.40 N-m for the whole descent, press from measured contact, knock pose H2 28 deg; the 10 mm surface tolerance is in the spec.

- Evidence: `knock` now runs the revision B profile with the surface 10 mm lower and 0 to 12 mm higher than estimated,
  force recorded in every phase. Impact -10 / 0 / +2.5 / +5 / +8 / +10 / +12 mm: 0.0 / 6.5 / 8.5 / 8.6 / 22.2 / **26.3** /
  30.3 N (limit 12); held 0.00 / 6.43 / 8.47 / 8.43 / 8.28 / 8.14 / 7.85 N (limit 8). At -10 mm the bill never touches.
  Half-speed move at +10 mm: 18.1 N. A proposed profile (slow from 25 mm above, N1 capped at 0.40 N-m, press from measured
  contact) stays at or under 7.9 N impact and 7.86 N held over -10 to +12 mm. Tests cover the knock (`tests/test_claims.py`).
  Proposal P15.

## R6 (D6). A slippery desk sloping down towards an edge

**Resolved in revision C, C-26 and C-29 (P16):** slope mode from 2 degrees (0.12 m/s, 30 deg/s, brake 1.8 m/s2) and the spec quotes the slope edge figures.

- Evidence: `edge_slope`, square-on, friction 0.3, slope 0 / 3 / 5 / 7 / 9 deg, closest approach: depth-sensor fault
  standing 15.3 / 12.4 / 10.0 / **4.7** / fell (rule 10); reversing standing 9.3 / 9.2 / 8.9 / 8.2 / 3.6; reversing tall
  5.3 / 5.1 / 4.8 / 3.7 / fell; forward standing 23.0 / 21.8 / 20.3 / 16.9 / 9.5 (rule 15). At 7 deg with friction 0.5 and
  1.0 the margins are back at the level figures. Worst against its rule: 5.2 mm under at 5 deg, 6.3 mm under at 7 deg.
  Proposal P16.

## R7 (D7). Report text written by hand

**Revision C:** kept; the revision C rows come from `revc_claims.py` and every result carries a spec stamp (checks K-9 and K-12: `make_report.py` refuses a stale result).

- Fixed in the package: `report_text.py` now builds every sentence from `results/*.json`; `make_report.py` exits 1 when a
  safety row disagrees and is not listed in `known_conflicts.py` with a proposal, or when a listed entry no longer
  disagrees; `run_all.sh` stops on that exit code; `tests/test_claims.py` checks the same and covers the knock limits.
  The report opens with the list of rules the revision B design breaks (21 rows).

## R8 (D8). The brake margin on a slope

**Resolved in revision C, C-26 (P17):** brake 1.8 m/s2 in slope mode; margin 2.48 level, at least 2.14 up to 7 degrees.

- Evidence: `brake`, step brake, first tail lift (tail unloaded 30 ms or more), worst of tall and hard-cap mass: level
  4.75 m/s2, 5 deg down 4.00, 7 deg down 3.75. Margin over 2.0 m/s2: 2.38 level, **2.00** at 5 deg (exactly the rule, at the
  sweep's 0.25 m/s2 resolution), **1.88** at 7 deg (rule at least 2.0). Proposal P17.

## R9 (D9). Edge margins measured after the robot settles

**Resolved in revision C, C-29 (P18):** the spec quotes closest-approach figures.

- Fixed in the package: every edge figure is now the closest a wheel centre comes to the edge at any time during the stop;
  the resting figure is kept alongside. Closest / at rest: forward worst 19.2 / 20.1 mm; depth-sensor fault 14.8 / 17.5;
  reversing standing **9.3** / 10.1; reversing tall 5.3 / 6.0; turning on the spot at 65 deg/s 16.7 / 17.2 (`spin_edge`).
  The spec states resting figures. Proposal P18.

## R10 (D10). Rows that were "not comparable"

**Revision C:** kept as written (no spec change needed).

- Fixed in the package: the reflex sit from tall (0.963 s) is compared with the spec's 0.958 s term (model row, agrees),
  and a new safety row checks the brain-lost sequence against the 1,500 ms deadline (1,288 ms, agrees). The 90 deg/s spin
  (9.49 mm) is compared with the spec's own revision A figure 9.5 mm (agrees). The knock fault case (17.9 N with the final
  approach at the 150 deg/s cap) stays "not comparable": it is a fault case and the 12 N limit is stated for the normal
  profile (the verdict on D10 agrees); the higher-surface rows that do apply are R5.

