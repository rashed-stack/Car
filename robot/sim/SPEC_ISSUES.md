# Spec issues found while building the simulation

Each item gives the evidence, what the model uses instead, and whether it changes a result.
Nothing here was changed in spec.json or MASTER_SPEC.md. Items 1 to 9 were written against revision A;
each now says what revision B did about it.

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

- Evidence: `safety_limits.slope.first_failure_by_friction_deg` (14.0 / 12.0 / 10.0 deg at friction
  0.5 / 0.4 / 0.3) was copied from the audit's run of this simulation (`evidence/audit/lowmu_tilt.py`).
  The new `lowmu_tilt` experiment reproduces it exactly, so the three "agrees" rows show the result is
  repeatable, not that it is independently confirmed.
- Effect: none on the rule (7 deg stays below 10 deg). A bench tilt test on a slippery surface should
  confirm the 10 deg figure before the slope rule is relied on.

## B2. Spinning beside a desk edge was only stated for friction 0.5 and 1.0

- Evidence: `stability.tail_swing_simulated_mm` (17.2 mm at 65 deg/s) covers friction 0.5 and 1.0.
  The low-friction desk-edge results cover straight stops only.
- Model: `lowmu_cliff` now also turns on the spot at the 65 deg/s cap at friction 0.3 and 0.4 (40 runs):
  worst 16.6 mm, rule 10 mm, nothing fell. No spec change needed; the spec could quote this figure.

## B3. Reversing margin has no room for error at any friction

- Evidence: reversing at 0.05 m/s leaves 10.1 mm against the 10 mm rule at friction 0.3 to 1.0 alike
  (`cliff`, `lowmu_cliff`). The spec records this (`safety_limits.cliff.bench_confirmation`, CHANGES.md
  AF5): each extra 10 ms of sensor-to-brake time costs 0.5 mm.
- Effect: none in the model. The bench must measure the edge-to-brake time before the reverse cap is
  trusted.
