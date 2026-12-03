# M verdicts: independent check of the mechanical findings (cad, drawings)

Checked on 2026-12-03 on a private copy of `robot/` (tar copy, outputs as committed in `cad/out/`). All scripts are my own, in the scratchpad under `review-body/v-mech/vt/`: `mesh_all.py` (own tessellation of the 67 STEP parts at 0.04 mm), `pairs.py` (all-pairs boolean overlap), `ov.py` (overlap pieces and their extents), `screwcol.py` (driver columns), `h2.py` (H2 sweep with the wrist bracket), `keel.py` (point probes on the keel plates), `thick.py` (ray-cast wall thickness on sampled surface points), plus a mutation build of a separate CAD copy (`vt/mut/`). Nothing was tested on hardware. Nothing in the repository was changed except this file.

| id | verdict | severity |
|---|---|---|
| M1 | confirmed | major |
| M2 | confirmed | major |
| M3 | confirmed | major |
| M4 | partly | major |
| M5 | partly | minor |
| M6 | confirmed | major |
| M7 | confirmed | minor |
| M8 | partly | minor |
| M9 | confirmed | minor |
| M10 | partly | minor |
| M11 | partly | minor |

## M1. Keel M4 screws cannot be fitted or reached (confirmed, major)

Spec: core plate tapped M4, undercarriage plate 4.5 mm clearance holes, "M4 x 10 captive". So the screws go in from below, through the Glide plate (z 41 to 44) into the core plate.
- 6 mm column from z 0 to 40.9 at (+40, +/-25): `servo_HL_hip_left` / `servo_HR_hip_right` 705 mm3 each, which is the whole column from z 15.1 to 40.1. The servo top (z 40.1) is 0.9 mm under the Glide plate (z 41.0), so **even the screw head does not fit**. A tool cannot reach it either. This is not only a question of access.
- At (-40, +/-25) from below: `battery_L` 705 mm3 (z 12 to 37), liner, and the tub floor (z 6.3 to 8.4) with no hole. The battery slides out, so these two only need holes in the tub floor.
- From above, the core plate is tapped, so a screw driven from above would not clamp. The columns are also blocked by `compute_pi5` 620 mm3, `power_board` 211 mm3 and the `torso_frame` floor.
- I searched the cad, drawings and docs Markdown files and MASTER_SPEC for access notes. None were found. BUILD_GUIDE step 4 just says "Bolt the core to the tub through the keel".
Fix: this needs a spec change, because the hip servo position (26, +/-32, 27.6) and the bolt pattern are both spec values: move the hip servos or the front bolt positions so that each screw has a head pocket and a clear column of at least 8 mm. Package side: add access holes in the tub floor under the rear screws, and add a check of a screw-and-driver column.

## M2. Head pitch is not free at its range ends (confirmed, major)

My own sweep (other joints 0), with the wrist link parts against the head link parts:
- `servo_H2_head_pitch` / `servo_H3_head_roll`: 24.9 mm3 at -30, 18.0 at -28, 8.4 at -25, 0.2 at -20, 0.6 at +22.5, 12.7 at +30, 27.3 at +35. In the head frame, the H2 body enters the H3 output boss and horn (x 48.5 to 52) by 1.7 mm at -30 and 2.0 mm at +35. Two purchased bodies, both rigid.
- `wrist_bracket` / `servo_H3_head_roll`: 210.6 at -30, 199.3 at -28, 147.3 at -20, 32.8 at -10, 5.7 at -5, about 4.5 mm deep at -30. In the reference pose the bracket ends exactly on the H3 boss face (x 48.5), with no gap.
- `look_down` (H2 -28) is a named pose and is reported FREE. check.py's head sweep uses only `servo_H2_head_pitch` for the wrist (`WRIST = part_mf["servo_H2_head_pitch"]`) and a 50 mm3 threshold. So the CHECK_REPORT line "350 of 350 free" is not true for contact.
- Mitigation: the wrist bracket is a documented placeholder (README: "should be redrawn before printing"). The purchased-servo contact is not explained by that. I did not re-run the 800 random poses; the one-joint sweep is enough to show the fault.
Fix: package changes are to include wrist_bracket and head_cradle in the head sweep, keepout.py and expressive.py, and to use a near-zero threshold for rigid pairs. To clear the servos, either the H3 position (spec) or the H2 range (spec, also used by the spine keep-out) has to change, about 2 mm forward or about -20/+22 deg. The boss and horn sizes are CAD choices, but the real servo has them. So it needs a spec change, unless bench parts show a smaller boss.

## M3. Microphone board passes through the head shell (confirmed, major)

`head_shell_upper` / `mic_array` = 848.3 mm3 (reviewer 848). Pieces: two eye-turret walls (x 40 to 59, |y| 19 to 32, z 267 to 272, 260 mm3 each), the front crown wall over the full board width (x 41 to 68.5, z 272.6 to 275, 207 mm3) and the crest pocket (x 3.5 to 10, 120 mm3). The board is at its spec position (36, 0, 271), 65 mm across. check.py skips this pair because both parts are on the "head" link and one is printed (lines 249 to 253). The containment check only tests against the outer solid. So cad SPEC_ISSUES entry 5 ("Resolved ... 0 internal parts outside their shell") is technically true but misleading: the board does not fit.
Fix: the front crown wall hit means the board at the spec position and size meets the spec head shape, so the spec needs a smaller or lower or rearward board. The turret bosses and crest pocket can be trimmed in the package. Add a zero-tolerance check of each purchased part against the shell it lives in.

## M4. check.py blind spots (partly, major)

Reproduced:
- The code (check.py 249 to 253) compares only purchased-purchased pairs and different-link pairs.
- With my own all-pairs run, the unreported same-link overlaps are torso_shell/fan 341, bow bumper/bumper switches 360 (4.8 mm deep), tub/liner 312, tub/glide_board 195 (2.2 mm into the wall, not 4), torso_shell/T1 174 (2.1 mm), skeg/cliff sensors 155 (3 mm), head_shell_lower/speaker chamber 142, torso_shell/depth sensor 130 (3.1 mm, not 4), head shells/H3 servo 111 + 51 (5 mm in z), tub/battery 112 (0.5 mm over the full 34 x 10.5 mm face), fenders/cliff sensors 20 each, plus the microphone board (M3).
- Collisions only ever give WARN, and the exit code is 1 only on FAIL.

Different from the report:
- (a) The WARN-not-FAIL policy is documented (CHECK_REPORT: "a WARN is a finding about the design ... a FAIL is a defect in the CAD package"). It is a design choice, not a hidden flaw.
- (b) My mutation build (Pi +10 z, N1 +5 x, microphone board 70, glide board 16, bill 50; `build.py --no-wade --no-assemblies`, `check.py --quick`): 12 PASS, 3 WARN, 0 FAIL, exit 0. The WARNs did catch four of the five changes: compute_pi5/fan 3720, battery_L/glide_board 2320, and mic_array, glide_board and N1 outside their shells.
- (c) "N1 into the torso frame not reported" did not reproduce. In the mutated build, N1/torso_frame and Pi/torso_frame are 0 mm3, because the placeholder frame is built around the parts.
- (d) The bill change has no effect: confirmed (bill_core box unchanged; it is built from landmarks). That is arguably correct.
- (e) The 50 mm3 threshold is documented in VERIFICATION ("Not tested"). I did not independently reproduce the sub-50 containment figures (43.5 / 13.4 / 8.0).
- Several of the same-link hits are 0.5 to 0.8 mm surface fits (battery, liner, fan) that may be modelling tolerances. The deeper ones (bumper switches, depth sensor, T1, skeg cliff sensors, head shell/H3, microphone board) are real fit problems.
Why major: the same-link blind spot hides M3 while the package says the problem is resolved.
Fix: package only. Check every rigid pair with a list of intended nestings, use near-zero tolerance for purchased-in-printed pairs, and report the depth of each overlap. Optionally exit non-zero on new collisions.

## M5. Keel dowel slot opens into the lightening window (partly, minor)

My point probes on both STEP plates at mid-thickness agree. At y = 0 the plate is void from x -33.4 to -5.0, so the slot (nominal -33.5 to -26.5, 4 mm wide) runs straight into the window that starts at x -28.9. (-30, 0) is void, and (-30, +/-2.4) is solid.
Different from the report: a 4 mm pin in a 4 mm slot touches the walls along the line x = -30, and the walls at |y| = 2 exist from x -33.4 to -28.9. So the pin is still located sideways, which is the slot's job. "1 mm unsupported" does not stop it working; what is lost is a closed slot end and any web between the features.
Sheet 06 (`s06_keel.py` line 26) draws a closed 7 x 4 oblong over a CAD outline that shows the open notch, so the drawing contradicts the STEP. The windows are CAD choices (params.json `_m3_note`).
Fix: package only. Move the window edge to about x -24 or shorten it, so there is at least 3 mm of web. Draw the slot from the CAD outline. Add a check that the spec holes and slots sit in solid plate.

## M6. Battery liner (confirmed, major)

- `battery_bay_liner.stl`: volume 7,853 mm3 over 31,743 mm2, so a 0.49 mm wall. My ray probe finds 0.50 mm everywhere.
- PRINT_GUIDE lists it as PETG, wall 1.2, "Prototype stand-in only". Sheet 13b says "PETG; wall 1.2 mm".
- The spec row `battery_bay_and_hatch` asks for a "0.5 mm flame-rated sheet" and has no prototype exception. MASTER_SPEC line 240 allows PETG for the prototype body, but the liner is the one flame barrier the spec puts around the 54 Wh pack.
So the guide asks for a part that cannot be printed as modelled, at a wall it does not have, and drops the specified flame barrier on the build that will be charged on a desk. I kept it at major rather than blocker because the PETG tub surrounds the pack in either case and the cartridge has its own shell, but it is safety-relevant.
Fix: package only. Take the liner out of the printed parts (PRINT_GUIDE, parts.json printable flag, sheet 13b) and specify a cut and folded UL94 V-0 sheet for the prototype too, with a printed carrier of 1.2 mm or more if one is wanted.

## M7. Thin fender walls (confirmed, minor)

On sampled surface points of fender_left, the area-weighted wall percentiles 5/25/50/75/95 are 0.86/1.09/1.21/1.56/3.88 mm, with about 7,100 of 14,560 mm2 under 1.2 mm (fender_right the same). PRINT_GUIDE gives the wall as "solid". The torso_shell has about 3,900 mm2 under 1.2 mm and head_shell_upper about 1,600 mm2. These are local thin spots on the designed 1.8 and 1.6 mm shells.
Fix: package only. Give the fender arch a wall of at least 1.6 mm and print the real wall figure in the guide.

## M8. Loose plate in neck_upper_link; torso_frame mesh (partly, minor)

- Confirmed: the STL splits into an 11,326 mm3 body (top z 215.4) and a 356 mm3 plate, 9.9 x 36 x 2 mm at z 217.4 to 219.4. The plate floats 0.4 mm above the H1 servo top (z 217) and 2 mm above the link.
- `torso_frame.stl` is not watertight (16 broken faces). The STEP is valid.
- Different from the report: the guide does disclose "2 separate pieces" and "the two clamp walls print as separate pieces". The disclosure is wrong about what the piece is, though: it is a cap plate above the servo, not a side clamp wall, and it has no attachment features. The frame is a documented placeholder.
Fix: package only. Join the cap to the link or delete it, correct the note, and repair the frame mesh before export.

## M9. Printed sizes include steel pins (confirmed, minor)

parts.json, PRINT_GUIDE and sheet 13b give crest_blade 37.7 x 11 x 31.9 and swing arms 63.2 x 8 x 24.3. The STLs are 37.7 x 5.0 x 31.9 and 63.2 x 6.0 x 24.3. The difference is the pivot pin and the axle stub bodies. Those were the only three mismatches over 0.5 mm in a scan of every STL.
Fix: package only. Report the printed-body size.

## M10. Drawings check is spec against spec (partly, minor)

The check.py docstring and VERIFICATION state exactly this: texts are re-evaluated from spec.json, and 13 figures are compared with the CAD at 0.6 mm. Dimension endpoints on sheet 06, for example, are spec coordinates (`s06_keel.py`), so those dimensions cannot disagree with their own text. That is by design and documented, but it means a drawing-against-CAD disagreement on any other feature cannot fail.
The reviewer's examples, checked:
- Sheet 01 "114 eyes": the spec says "about 114 across the eyes". The CAD eye domes measure 114.7, and the shell turrets 118.5 (at x 44, z 244 to 257). That is a real 4.5 mm overrun that nothing flags.
- Sheet 12 "width 150": the CAD VERIFICATION already documents 146 inside a 150 envelope, so this is not a miss.
- The keel slot: real (M5).
Fix: package only. Add CAD measurements for the features behind each dimension where a CAD feature exists.

## M11. Sitting side-tip angle with the omni-wheel contact (partly, minor)

- The CAD tail wheel's lowest rollers sit at y -8.6 to -4.4, centre -6.5. The spec row says "double-row omni wheel", so an off-centre contact is real.
- My own centre of mass from the meshes and parts.json masses is (13.1, -0.5, 81.7), and the reviewer's is (12.6, -0.2, 80.0). Pad centres are at (48.1, +/-46). The first-lift angle is 22.0 to 22.8 deg with a centreline contact, and the worst is 20.9 to 21.5 deg with the contact at y = -/+6.5 on the side away from the tip. That is still at least 20 deg.
- Different from the report: the 22.7 deg figure and the word "conservative" are in design/spec.json (`stability.side_tip_basis`), MASTER_SPEC and budgets.py, not in the CAD package. Also, the spec's figure is for tipping on the pads, after which "a wheel or the hull edge takes over".
Fix: needs a spec change (stability figures and basis text), which the fixers may not make. Log it as a spec issue for the next revision.
