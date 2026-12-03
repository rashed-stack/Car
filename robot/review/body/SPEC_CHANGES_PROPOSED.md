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
