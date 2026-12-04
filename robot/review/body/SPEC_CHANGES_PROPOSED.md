# Spec changes proposed by the engineering fixes (M1 to M11)

The engineering fixes did not edit `design/spec.json`, `design/MASTER_SPEC.md` or `design/budgets.py`.
Each entry below is a change the model needs but which only the spec owner can make. Until the change is made,
the CAD package lists the conflict in `cad/params.json` -> `known_spec_conflicts` and `cad/check.py` reports it as a WARN
naming the proposal id. No entry hides a FAIL.

Evidence for entries P1 to P7: a private build of the CAD package from a copy of spec.json with all of P1 to P7 applied
(variant A). Under the current `cad/check.py` it gives 25 PASS, 5 WARN and 0 model FAIL. The only FAILs in that run came from
assembly STEP files left over from an earlier run (it was built with `--no-assemblies`). Also:
- `expressive.py`: 15 of 15 named poses are free of contact (the current spec gives 9 of 15).
- `keepout.py check`: 0 of 9,135 samples blocked, PASS (the current spec gives 3,770 blocked).
- These listed conflicts no longer overlap: fan/torso shell, T1/torso shell, depth sensor/torso shell, glide board/tub,
  mic/head shell upper, mic/speaker chamber, H3/head shell lower.
- The driver column clears all four keel screws.

What stays in variant A:
- The head sweep passes: every sampled (H1, H2, H3) pose inside the proposed ranges is free of contact.
- Neck sweep: 336 of 378 poses free (WARN, as now).
- Two listed contacts remain under the spec copy:
  - head_shell_upper/mic_array 5.5 mm3 (0.18 mm deep, see P3)
  - head_shell_lower/servo_H3 0.6 mm3 (0.17 mm deep, the chin; it needs 0.2 mm in the shell or the H3 envelope)
- Mass: fenders +37% (P9), speaker chamber +30%.
- Side tip: P8 was not applied in that copy, so it still warns.

## P1 (finding M1): front keel screws sit under the hip servos

- **Spec path:** `keel_interface.mechanical.bolt_pattern_mm.positions`
  - Current: `[[40, 25], [40, -25], [-40, 25], [-40, -25]]`
  - Proposed: `[[40, 8], [40, -8], [-40, 25], [-40, -25]]`. The front pair moves inboard, between the hip servos.
  - Also update `bolt_pattern_mm.y`, now 50, so it describes the mixed pattern; for example, add a note "front pair 16, rear pair 50".
- **Spec path:** `parts[name=boost_18v_and_motor_switch]`. The board sits over the new front bolt positions.
  - Current: `position_mm [26, 0, 16]`, `bbox_mm [45, 22, 12]`
  - Proposed: `position_mm [61, 0, 18]`, `bbox_mm [22, 45, 12]`. The board turns 90 deg and moves forward, ahead of the hips.
- **MASTER_SPEC:** the keel interface section and its bolt-pattern table, plus the power-layout text that places the boost board.
- **Regenerate:** cad, drawings (sheets 05, 06 and 08), sim (`parts` positions), docs. The keel plates and the Wade dock interface change, so the Wade model must be rebuilt.
- **Why:** on the current spec, an 8 mm driver column up from under the tub at (40, ±25) runs into the hip servo bodies (1253 mm3 each). Those screws cannot be reached without taking the hips off. The rear pair is reachable now that the tub floor and battery liner have access holes.

## P2 (finding M2): the H2 head-pitch range is not free

- **Spec path:** `joints[name^=H2].range_deg`
  - Current: `[-30, 35]`
  - Proposed: `[-20, 22]`
- **Spec path:** `safety_limits.neck_head_keepout.envelope_deg.H2`
  - Current: `[-28, 33]`, with `H2_max_base 33`
  - Proposed: `[-18, 20]`, with `H2_max_base 20`
- **Spec path:** `safety_limits.neck_head_keepout.extra_frames_checked.*.H2`
  - Current: -28 and -25
  - Proposed: -18 and -18
- **Spec path:** `expressive_poses_deg.*.H2`. Each value is clamped to [-18, 20]:

  | Pose | Current H2 | Proposed H2 |
  |---|---|---|
  | look_up | 33 | 20 |
  | look_down | -28 | -18 |
  | sleepy_droop | -25 | -18 |
  | preen_left | -28 | -18 |
  | preen_right | -28 | -18 |
  | knock | 32 | 20 |
  | tuck | -20 | -18 |

  attention 5, thinking 15 and nod -10 are unchanged.
- **MASTER_SPEC:** the joint table (H2 row), the neck/head keep-out section and the expressive pose table.
- **Regenerate:** cad (`expressive.py`, `keepout.py`), drawings (sheet 03, the joints sheet), sim (joint limits). The other team's controller clamps and persona/brain frames also take H2 limits from the spec, so they need the same change. This review did not look at those packages.
- **Why:**
  - With the wrist bracket and head cradle now in the sweep, the H2 servo body hits the H3 servo body beyond about -20 and +22.5 deg (24.9 mm3 at -30, 27.3 mm3 at +35).
  - At +35 the upper link also reaches the speaker chamber.
  - The old 50 mm3 threshold hid these contacts.
- **Rejected alternative (option B): move H3 forward to x 67.6.** In a test build, H3 then cut into bill_core (1347 mm3) and stuck out of the head. Lowering the microphone board to make room brings it into the H2 servo's sweep.

## P3 (finding M3): the microphone board passes through the head

- **Spec path:** `parts[name=mic_array]`
  - Current: `position_mm [36, 0, 271]`, `bbox_mm [65, 65, 8]`
  - Proposed: `position_mm [38.5, 0, 271]`, `bbox_mm [56, 56, 8]`
- **Spec path:** `sensors[name=microphones_x4].position_mm`
  - Current: `[36, 0, 288]`
  - Proposed: `[38.5, 0, 288]`
- **MASTER_SPEC:** the head layout and sensor table rows for the microphone board.
- **Regenerate:** cad, drawings (sheets 04, 09 and 10), sim, docs. The audio team should confirm that the 4-mic spacing still meets their beam-forming need on a 56 mm board.
- **Why:**
  - The model now trims the eye turrets and the crest pocket clear of the board, so those overlaps are gone.
  - The 65 mm board still cuts through the crown wall of head_shell_upper (275 mm3, listed as a spec conflict) and touches the speaker chamber (14 mm3).
  - The crest blade reaches it at the 5 deg detent (23 mm3).
  - With P3 applied, a contact of 5.5 mm3 (0.18 mm deep) remains against the shell's inner fillet. The shell inner surface or the board needs a further 0.3 mm.

## P4 (finding M4, stern): the fan and the tail servo pass through the torso shell

- **Spec path:** `parts[name=fan_and_duct]`
  - Current: `position_mm [-72, 0, 89]`, `bbox_mm [30, 30, 20]`
  - Proposed: `position_mm [-71.5, 0, 87.6]`, `bbox_mm [29, 30, 17]`. This needs a lower-profile fan.
- **Spec path:** `parts[name=servo_T1_tail].position_mm` and `joints[name^=T1].origin_mm`
  - Current: `[-70, 0, 112]`
  - Proposed: `[-70, 0, 109.5]`
- **MASTER_SPEC:** the stern/tail section and the thermal section (fan size).
- **Regenerate:** cad, drawings (sheets 03 and 04), sim (T1 joint origin), docs. The thermal budget should be rechecked for the smaller fan.
- **Why:** check.py now reports every same-link overlap. On the current spec:
  - The fan cuts into the torso shell by 340.7 mm3.
  - T1 cuts into it by 143.3 mm3, and 13.4 mm3 of T1 sits outside the shell.

## P5 (finding M4, glide board)

- **Spec path:** `parts[name=glide_board].position_mm`
  - Current: `[-28, -45, 22]`
  - Proposed: `[-32.5, -45, 28]`
- **Regenerate:** cad, drawings (sheet 05), sim.
- **Why:** the board passes through the tub wall (189.6 mm3) and out of the hull.

## P6 (finding M4, depth sensor)

- **Spec path:** `parts[name=depth_sensor].position_mm` and `sensors[name=depth_8x8].position_mm`
  - Current: `[76, 0, 84]`
  - Proposed: `[72, 0, 84]`. The sensor window stays flush with the shell; the window in the shell is unchanged.
- **Regenerate:** cad, drawings (sheet 09), sim (sensor frame), docs.
- **Why:** the sensor passes through the torso shell (126.3 mm3), and 4.7% of the sensor sits outside it.

## P7 (finding M4, hip servos)

- **Spec path:** `parts[name=servo_HL_hip_left].position_mm` and `parts[name=servo_HR_hip_right].position_mm`
  - Current: `[26, ±32, 27.6]`
  - Proposed: `[26, ±31.2, 27.6]`
- **Regenerate:** cad, drawings (sheets 03 and 05), sim (hip joint origins if they follow the servo).
- **Why:** the servo envelopes stick out of the hull side.

## P8 (finding M11): the sitting side-tip figure is not conservative

- **Spec path:** `stability.side_tip_sitting_deg`
  - Current: `22.7`
  - Proposed: `21.5`
- **Spec path:** `stability.side_tip_basis`
  - Current: "Support taken at the contact centres (pad centres, tyre centres, tail wheel as a point): the conservative reading"
  - Proposed: "Pads at their centres; the tail wheel on the roller row away from the tip (y ±6.5 mm), which is the worst case"
- **MASTER_SPEC:** line 11 (the summary) and the stability section near line 464, with the same wording.
- **budgets.py:** the sitting tip computation (line 840 compares against the spec value) must use the worst roller row. The standing and tall figures should be re-derived on the same basis.
- **Regenerate:** docs, sim (if it asserts the figure), drawings (any sheet that quotes the angle).
- **Why:** with the spec centre of mass at (13.1, -0.1, 80.1) and the tail wheel touching on its outer roller row (y ±6.5 mm at x -100), the tip angle is 21.5 deg (21.4 deg with the CAD centre of mass). It is 22.7 deg only with the tail wheel as a point on the centreline. Both figures pass the 20 deg rule.

## P9 (finding M7): the fender spec mass is too low once the walls are printable

- **Spec path:** `parts[name=fender_left].mass_g` and `parts[name=fender_right].mass_g`
  - Current: `14`
  - Proposed: `19`
- **budgets.py / MASTER_SPEC:** the mass roll-up gains 10 g (2360 g becomes about 2370 g, and the 2505 g design figure about 2516 g; still under the 2750 g cap).
- **Regenerate:** docs, sim (link masses), budgets.
- **Why:** the fender walls were 0.9 to 1.5 mm. They now have a 1.8 mm minimum wall (measured p5 1.64 mm), which raises the estimate from 12.4 g to 19.2 g each.

## P10 (finding M10): the head is wider across the eyes than the spec says

- **Spec path:** `envelope_mm.notes.head_width_across_eye_bezels`
  - Current: `114`
  - Proposed: `118.6`
- **Spec path:** `parts[name=head_shell].note` (and MASTER_SPEC section 3, head row, line 117)
  - Current: "The eye bezels stand up to 8 mm proud of the egg (about 114 across the eyes)"
  - Proposed: "The eye turrets stand up to 10.3 mm proud of the egg (118.6 across the turrets, 114.7 across the eye domes)"
- **Regenerate:** drawings (sheet 01), docs.
- **Why:** the eye positions and the 41 mm eye sockets are spec values. A 22.5 mm turret (socket plus 1.6 mm wall), tilted to the eye axis, reaches y ±59.3. The domes reach ±57.4. Narrowing the turret to ±57 would cut into the socket wall.
- **Alternative:** move the eyes inboard by 2.3 mm each. This changes the face, so it is the designer's call.
- **Current state:** drawings check.py now dimensions both widths from the CAD. It warns, naming this proposal, while the spec says 114.


# Spec changes proposed by the simulation fixes (D1 to D9)

Written by the simulation fixer, 2026-12-04. Nothing in `design/spec.json`, `design/MASTER_SPEC.md` or `design/budgets.py`
was changed. Every figure below comes from the full run of `robot/sim/run_all.sh` recorded in `robot/sim/VERIFICATION.md`
(results in `robot/sim/results/*.json`). Each open conflict is listed in `robot/sim/known_conflicts.py` with the proposal id
below; `make_report.py` and the tests fail if a safety row disagrees without such an entry. Desk-edge figures are the closest a
wheel centre comes to the edge at any time during the stop (P18), worst over design and hard-cap mass, tyre friction 0.3 / 0.5
/ 0.8 and three sensor sampling phases, at the spec's 45 ms edge-to-brake time unless stated. None of the recommended designs
below has been simulated: each needs a spec copy with the change and a re-run before it is adopted.

## P11 (finding D1): glancing approaches to a desk edge

- **Finding.** The spec's worst case (`safety_limits.cliff.worst_case_basis`) tried forward at 0, 45 and 70 degrees and
  reversing at 0 and 30 degrees, yet says "every approach". Almost parallel to an edge the first sensor to see the drop is a
  bow sensor, which leads the drive wheel by only its small outboard offset going forward, and trails it when reversing.
- **Evidence** (`results/edge_sweep.json`, 48 angles from 0 to 88.75 deg, 10,368 runs; `results/edge_turn.json`):

  | Case (rule) | Standing | Tall | Angles under the rule |
  |---|---|---|---|
  | Forward 0.20 m/s (15 mm) | 12.5 mm at 88.75 deg | 12.7 mm at 88.75 deg | standing 82.5-88.75, tall 85-88.75 |
  | Forward 0.25 m/s, depth-sensor fault (10 mm) | 12.3 mm | 12.6 mm | none |
  | Reversing 0.05 m/s (10 mm) | **-0.3 mm at 76.25 deg** | **-3.3 mm at 76.25 deg** | standing 0 and 72.5-87.5; tall 0-7.5 and 71.25-87.5 |
  | Arc forward at 0.20 m/s and 65 deg/s (15 mm) | 13.5 mm | 18.3 mm | |
  | Arc reversing at 0.05 m/s and 65 deg/s (10 mm) | 8.6 mm | 5.7 mm | |

  Below zero the wheel centre is past the edge (the spec's own definition of tipping); the model did not fall in any run.
  Reversing by angle, standing: 72.5 deg 9.0, 75 deg 1.3, 77.5 deg 0.8, 80 deg 3.1, 85 deg 7.6, 87.5 deg 9.8 mm. A 60 ms
  edge-to-brake time costs a further 0.1 to 0.2 mm at the worst angles (reversing -0.5 / -3.5 mm).
- **Options.**
  1. Hardware: one more cliff sensor beside and just behind each drive wheel (outboard of the tyre), so a glancing edge is
     seen before the wheel reaches it whichever way the robot travels. Costs two sensors, two harness legs and a shell change.
  2. Spine rule: reverse only straight back along the path just driven (the floor behind was seen by the bow sensors on the way
     in), at most about 20 deg off that path, and never in an arc. Costs freedom of movement; nothing to buy.
  3. Forward: move the bow sensors outboard of the tyres, or lower the forward cap near edges. The forward shortfall is
     2.5 mm at 88.75 deg.
  4. Change the rules (for example 10 mm forward). Not recommended: it hides a real loss of margin.
- **Recommended.** Option 2 for revision C (no new parts), plus option 1 as a design study for the next shell revision;
  option 3 for the forward case. Re-run `edge_sweep` and `edge_turn` on a spec copy before adopting.
- **Spec paths.** `safety_limits.cliff.worst_case_basis` (every approach angle 0 to 90 deg, forward, reversing, arcs and
  turning on the spot, standing and tall); `safety_limits.wheels` (new `reverse_rule`: straight back along the path just
  driven); `stability.edge_stop_margin_mm` (restated from the sweep); `stability.sensor_lead_mm` (if the bow sensors move);
  `sensors` (if sensors are added); MASTER_SPEC safety-limits cliff row and the stability section.

## P12 (findings D2, F1): reversing in the tall pose

- **Finding.** Raising the hips tilts the body nose-up, so the stern sensors' spots move towards the tail wheel. The spec states
  one stern lead (18 mm) for every pose and its reversing worst case covered only the standing pose.
- **Evidence.** Stern sensor spot behind the tail-wheel centre (settled model, `exp_glide._edge_points`): seated 18.0,
  standing 15.2, tall 13.1 mm (`checks/lead.py`). Reversing square-on at 0.05 m/s, closest approach: standing 9.3 mm, **tall 5.3 mm**
  (at rest 10.1 and 6.0 mm; `results/cliff.json`), the same at friction 0.3-0.4 (`results/lowmu_cliff.json`); tall at a
  glancing angle -3.3 mm (P11); tall reversing arcs 5.7 mm; on a 7 deg down-slope at friction 0.3, 3.7 mm (`edge_slope`).
- **Options.** (1) The spine lowers the hips to the standing pose before any reverse move (costs about 0.33 s: 19.5 degrees of hip travel,
  33 to 13.5 deg, at the 60 deg/s hip cap); (2) a lower reverse cap in tall (does not work alone: closest approach tall at 0.04 / 0.03 / 0.02 m/s is 6.1 / 6.8 / 7.5 mm, standing 10.1 / 10.9 / 11.6 mm; `checks/slowrev.py`); (3) move the stern sensors further back (how far needs a re-run on a spec copy).
- **Recommended.** Option 1: no reversing in the tall pose; state the stern lead per pose. Standing reversing then still needs
  P18 (9.3 mm closest approach).
- **Spec paths.** `safety_limits.wheels` (new `reverse_pose_rule`: reverse only in the standing pose); `stability.sensor_lead_mm.stern_behind_tail_contact`
  (per pose instead of 18); `stability.edge_stop_margin_mm.reversing_worst` (10.1, at rest, standing only) and
  `safety_limits.cliff.bench_confirmation` (quotes 10.1 mm); MASTER_SPEC stability section. The other team's firmware must
  enforce the pose rule.

## P13 (finding D3): the slope figures

- **Finding.** The spec's first-failure figures came from a tilt table ramped at 3 deg/s, which flags a failure only after the
  slide has started.
- **Evidence** (`results/lowmu_tilt.json`, bisection on slopes held 15 s, 0.25 deg resolution, every pose; nose-up and
  nose-down too at friction 0.3): first slide at friction 0.5 / 0.4 / 0.3 = **13.00 / 11.25 / 9.00 deg** (holds at 12.75 /
  11.00 / 8.75), always the tall pose on a side slope, against the spec's 14.0 / 12.0 / 10.0. The ramped table in the same run
  gives the spec's figures. Ratio to the 7 deg rule: 1.86 at 0.5 (spec: "a factor of 2"), 1.29 at 0.3.
- **Options.** (1) Restate the figures and drop "a factor of 2 at friction 0.5"; keep the 7 deg rule (still below every failure);
  (2) lower the rule to 6.5 deg to keep a factor of 2 at friction 0.5 (costs usable slopes; the day-one rating stays 5 deg).
- **Recommended.** Option 1.
- **Spec paths.** `safety_limits.slope.first_failure_by_friction_deg` (0.5: 13.0, 0.4: 11.25, 0.3: 9.0);
  `safety_limits.slope.first_failure_simulated_deg` (14.0 -> 13.0); `safety_limits.slope.basis` (method: held slopes; ratios
  1.86 / 1.29); MASTER_SPEC slope row.

## P14 (finding D4): the cliff sensor's beam width

- **Finding.** The spec gives the cliff sensors no field of view and no partial-edge behaviour; the model used a thin ray.
- **Evidence** (`results/edge_cone.json`; a cone that reads the desk while any part of its spot is on it, the worst reading;
  closest approach): forward square 23.0 / 17.1 / 12.5 mm for the thin ray / 15 deg / 25 deg full-angle cone; forward 70 deg
  19.3 / 12.8 / 8.4; depth-sensor fault 15.4 / 8.9 / 4.7; forward 85 deg 14.0 / 7.6 / 3.3; reversing standing 9.3 / 8.8 / 6.8;
  reversing tall 5.3 / 5.3 / 5.0; reversing standing at 77.5 deg 0.8 / -5.0 / -9.3. The worst case is 15.0 mm (15 deg) and
  19.3 mm (25 deg) under its rule.
- **Options.** (1) State an assumed field of view and partial-edge behaviour, add a bench test, and re-derive the caps from the
  measured figure; (2) narrow the beam with an aperture; (3) a sensor whose reported range is the far part of the spot.
- **Recommended.** Option 1 now (it costs a bench afternoon): drive a sensor slowly over an edge at the bow and stern heights of
  each pose (stern about 20-24 mm, bow about 24-68 mm) and record where it reports "no floor" relative to its axis. Then
  option 2 if the measured offset exceeds about 2 mm.
- **Spec paths.** `sensors[name^=cliff_]` (new `field_of_view_deg` and `partial_edge` fields, marked assumed);
  `safety_limits.cliff.timing_basis` and `bench_confirmation` (add the edge-offset measurement); `safety_limits.cliff.worst_case_basis`.

## P15 (finding D5): the knock on a surface that is higher than estimated

- **Finding.** The knock profile moves at the normal caps to 10 mm above the estimated surface, and the surface rule accepts a
  surface within 10 mm of the reach. A surface up to 10 mm high is therefore met during the fast move, before the torque cap.
- **Evidence** (`results/knock.json`, force recorded in every phase): surface error -10 / 0 / +2.5 / +5 / +8 / +10 / +12 mm:
  impact 0.0 / 6.5 / 8.5 / 8.6 / 22.2 / **26.3** / 30.3 N (limit 12), held 0.00 / 6.43 / **8.47** / 8.43 / 8.28 / 8.14 / 7.85 N
  (limit 8); at -10 mm the bill never touches. With the move at half speed, +10 mm still gives 18.1 N.
  Proposed profile (slow approach from 25 mm above the estimate, N1 capped for the whole descent and lift, press 3 deg past the
  measured first contact), surface -10 to +12 mm: with a 0.40 N-m cap at most 7.9 N impact and 7.86 N held; with the 0.48 N-m
  cap kept, held up to 8.47 N (over 8).
- **Options.** (1) The proposed profile with N1 capped at 0.40 N-m; (2) the same with 0.48 N-m and a held limit raised to 9 N
  (not recommended); (3) refuse knocks unless the depth sensor's surface estimate is within 3 mm.
- **Recommended.** Option 1. The press must end on measured contact (servo load or position error), which is firmware work.
- **Spec paths.** `safety_limits.knock.final_approach_mm` (10 -> 25); `safety_limits.knock.profile` (N1 capped from the start
  of the descent until lifted clear; press from measured contact); `safety_limits.knock.n1_cap_Nm` (0.48 -> 0.40);
  `safety_limits.knock.surface_rule` (state that the profile covers the full 10 mm tolerance); `contact_forces_N` bill tip row;
  MASTER_SPEC knock section.

## P16 (finding D6): a slippery desk sloping down towards an edge

- **Finding.** The drive tyres carry most but not all of the weight (the tail wheel rolls freely), so the 2.0 m/s2 brake needs
  more grip on a down-slope; at friction 0.3 the margins fall inside the permitted slope range.
- **Evidence** (`results/edge_slope.json`, square-on, friction 0.3, closest approach, slope 0 / 3 / 5 / 7 / 9 deg):
  depth-sensor fault standing 15.3 / 12.4 / 10.0 / **4.7** / fell (rule 10); reversing standing 9.3 / 9.2 / 8.9 / 8.2 / 3.6;
  reversing tall 5.3 / 5.1 / 4.8 / 3.7 / fell; forward standing 23.0 / 21.8 / 20.3 / 16.9 / 9.5 (rule 15). At 7 deg with
  friction 0.5 and 1.0 the margins return to the level figures (15.0, 9.3 mm), so it is low friction and slope together.
- **Options.** (1) The spine drops the floor-confirmed cap (0.25 m/s) to the cliff-only cap and the reverse cap stays where P12
  puts it whenever the IMU reads a down-slope over 3 deg; (2) state that the edge margins hold on level floors only.
- **Recommended.** Option 1 (firmware only). It needs a re-run with the IMU rule modelled.
- **Spec paths.** `safety_limits.wheels` (new `down_slope_rule`); `safety_limits.slope.rule`; `stability.edge_stop_margin_mm.basis`
  (state the slope and friction range covered); MASTER_SPEC slope and cliff rows.

## P17 (finding D8): the brake margin on a slope

- **Finding.** `stability.brake_margin` 2.38 has no slope condition; a slope adds g sin(theta) to the braking load.
- **Evidence** (`results/brake.json`, step brake, tail unloaded 30 ms or more): first tail lift tall / standing hard-cap mass:
  level 4.75 / 5.00, 5 deg down 4.00 / 4.25, 7 deg down 3.75 / 4.00 m/s2. Margin over 2.0 m/s2: 2.38 level, **2.00** at 5 deg,
  **1.88** at 7 deg (rule at least 2.0).
- **Options.** (1) Cap the emergency brake at 1.85 m/s2 when the IMU reads a down-slope over 5 deg (keeps 2.0 at 7 deg; costs
  about 0.8 mm of extra stop from 0.20 m/s, v squared over 2a); (2) state the margin as 1.88 at the 7 deg rule and lower the rule minimum
  (not recommended).
- **Recommended.** Option 1, with P16.
- **Spec paths.** `stability.brake_margin` (add the slope condition and the 5 / 7 deg figures); `stability.brake_margin_min_rule`
  (state "at every slope up to the stop-and-sit slope"); `safety_limits.wheels.brake_rule` (down-slope cap);
  MASTER_SPEC stability section.

## P18 (finding D9): edge margins are the closest approach during the stop

- **Finding.** The spec's margins are where the wheel comes to rest; the wheel overshoots and rolls back first.
- **Evidence** (`results/cliff.json`, closest / at rest): forward worst 19.2 / 20.1 mm; depth-sensor fault 14.8 / 17.5;
  reversing standing **9.3** / 10.1; reversing tall 5.3 / 6.0; nominal 0.20 m/s 24.0 / 25.9. Square-on standing reversing
  therefore goes under the 10 mm rule during the stop.
- **Options.** (1) Restate every margin as the closest approach, and re-derive the reverse cap so it holds 10 mm (with P12);
  (2) keep the resting figure (not recommended: the wheel is over the edge at the moment that matters).
- **Recommended.** Option 1.
- **Spec paths.** `safety_limits.cliff.worst_case_basis` ("closest approach of any wheel centre at any time during the stop");
  `stability.edge_stop_margin_mm.*` (values from `results/cliff.json` `summary_mm`) and its `basis`;
  `safety_limits.cliff.bench_confirmation`; MASTER_SPEC edge-stop paragraph.

## P19 (finding F10): revision A leftovers in the wording

Written by the documents fixer (findings F1 to F11). Line numbers checked with grep against the official spec on 2026-12-04.

- **Spec path / MASTER_SPEC (e-fuse):**
  - MASTER_SPEC power section, line 549: current "VBAT -> input e-fuse -> 5V1_PI converter -> Raspberry Pi 5"; proposed "VBAT -> Pi-branch e-fuse -> 5V1_PI converter -> Raspberry Pi 5 (the e-fuse guards the Pi branch only)", as spec.json `power` (line 5464) already says.
  - `parts[name=power_board].role` (spec.json line 614) and MASTER_SPEC line 365: current "Charger, three 5 V buck converters, input e-fuse, ..."; proposed "Charger, three 5 V buck converters, Pi-branch e-fuse, ...".
- **Spec path / MASTER_SPEC (camera shutter):**
  - spec.json `landmarks` item (line 5343) and MASTER_SPEC line 172: current "Camera window and shutter blade"; proposed "Camera window and shutter slide".
  - MASTER_SPEC line 188: "It moves the camera blade with a cam" -> "It pulls the camera shutter slide with a wire from a cam". Line 242: "The shutter blade shows Saffron" -> "The shutter slide shows Saffron".
  - The BOM line "Crest lever kit: ... shutter blade" (spec.json line 3161, MASTER_SPEC line 1062) is docs SPEC_ISSUES item 18; same change. The crest itself keeps the word "blade" (the crest lever's blade is a real part).
- **Risk table:** MASTER_SPEC line 1190 and spec.json `risks[5]` (line 6258): "A fall from a desk: 18.7 J from 0.75 m" -> "18.4 J", the value of `stability.fall_energy_from_0.75m_desk_J`. This is the same issue as docs SPEC_ISSUES item 15 (the verifier marked it a duplicate); `docs/gen_risks.py` keeps its printed correction until the spec changes.
- **Not proposed:** F10 item 4 (contingency 2,360 x 1.06 = 2,501.6 g against 2,505 g) was refuted by the verifier: budgets.py accepts a design mass up to 10 g above the computed value.
- **Regenerate:** docs (`gen_risks.py`); drawings sheet text only if it quotes the power path.
- **Why:** revision B moved the e-fuse to the Pi branch and replaced the camera blade with a wire-pulled slide, but these lines were not updated. Wording only; the one figure change is 18.7 -> 18.4 J.

## P20 (finding F6): the five-year running-cost reserve

Written by the documents fixer (findings F1 to F11).

- **Spec path:** `price.per_unit_usd.security_update_reserve_5_years`
  - Current: `90`, which is USD 1.50 a month over five years (90 / 60).
  - Proposed: `180` (USD 3 a month, the top of brief 05's "USD 1-3 a month" for updates, accounts and telemetry), or keep 90 and state in the spec that it covers USD 1.50 a month only.
- **Dependent paths if 180 is adopted:** `price.contribution_usd` (528 / 464 / 367 -> 438 / 374 / 277) and `price.contribution_usd_at_1399` (437 / 373 / 276 -> 347 / 283 / 186); `price.retail_multiple_of_materials` is unchanged; MASTER_SPEC business section, same figures.
- **Regenerate:** docs (BUSINESS.md; `check_docs.py` DERIVED recomputes the USD 3 a month case from the spec); budgets.py if it checks contribution.
- **Why:** BUSINESS.md said the USD 90 reserve covers USD 1-3 a month; it covers USD 1.50. The documents now state this and show the USD 3 a month case (USD 374 a robot at USD 1,499, USD 283 at USD 1,399) without changing the spec figure.
