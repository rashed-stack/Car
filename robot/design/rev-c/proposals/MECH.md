# Revision C, mechanical lane: decisions and proof

## Summary (for the founder)

- All four screws that hold the duck to its wheeled base can now be fitted and driven from below with a plain screwdriver once the battery is out. The two front screws move 17 mm towards the middle, between the hip motors. The Wade leg kit uses the same new hole pattern; on Wade the screws were not reachable before either, and four small Wade changes make them reachable (holes in the pelvis and its circuit board, hip servos 1.5 mm outward, feet 3 mm narrower on the inside). Those Wade changes are tested on its rough model only.
- The head can again nod over the full range the spec promises (30 degrees down, 35 degrees up), with at least 6 degrees to spare at each end by the model's contact rule. This cost a slightly smaller loudspeaker (36 mm instead of 40 mm) and moving two head motors by 1 to 3 mm. No expression had to be cut. Caution: at the end stops the real gap is only about 0.5 mm, so the neck test rig must confirm it.
- The safe zone the controller enforces for neck moves shrinks a little (2 degrees less lean-back, 4 degrees less combined forward lean) so that every allowed move keeps 2 degrees of clearance. No named expression is affected. The "tuck" pose changes by 2 degrees.
- Every part that poked through a shell now fits inside it; every thin wall is fixed.
- The robot tips sideways at 21.5 degrees sitting, 24.4 standing and 21.9 tall (measured on the 3D model, worst case). The rule is 20 degrees, so it holds, with 1.5 degrees to spare at worst. I did not try to improve it.
- Robot mass: 2370 g of parts, 2513 g with the 6% allowance (was 2505 g), under the 2750 g cap. The fenders weigh 5 g more each than the spec said.
- Head width across the eyes is 118.6 mm, not 114; the spec now says so.
- Extra cliff sensors: positions near each drive wheel that see the floor while standing and in the tall pose exist behind, beside and ahead of the wheel. Only the one ahead of and outside the wheel fits inside the existing body; it is in fact where the spec's two front cliff sensors already are, but 12 mm lower, in a small pod under the fender nose. That pod was built into the trial model and passes all checks.
- Result of the trial build: 3D check 32 pass, 1 warning (an old one, not about these problems), 0 fail; 15 of 15 expressions free; the neck safe zone has 0 blocked samples, also 2 degrees beyond every limit; budgets PASS.
- Catch: the official budgets.py fails 3 of its checks on the new spec unless two of its checks are changed as proposed (see "Checks changed"). Those two changes are part of this proposal.

## What was run (final run, from clean, private copy)

All in `scratchpad/revc/mech/robot` (spec patched with `proposals/mech.patch.json`, CAD changed as in `proposals/mech_cad.diff`), one job at a time under `nice -n 19`, logs copied to `evidence/mech/logs/` (the final run is `final3`; `budgets_f4.txt` and `check_f4.txt` are the re-runs on the final 49-operation patch):

| Step | Command | Result |
|---|---|---|
| Build | `cad/build.py` (Glide + Wade, assemblies) | rc 0; 68 parts plus 24 Wade parts; 0 invalid solids |
| Check | `cad/check.py` | 32 PASS, 1 WARN (neck sweep over the whole N1 x N2 box, same as revision B, names no P), 0 FAIL, 1 INFO; re-run on the final patch (49 operations): same |
| Expressions | `cad/expressive.py` | 15 of 15 free |
| Neck keepout | `cad/keepout.py check` | 137 cells, 8631 samples, 0 blocked; all 17 straight paths from neutral free; PASS |
| Keepout, 2 deg beyond every limit | `KO_MARGIN=2 cad/keepout.py check` (new option) | 156 cells, 9828 samples, 0 blocked; PASS (before the two envelope changes: 5 and then 3 blocked, see P2) |
| Joint margins | `cad/margin.py 2` (new) | PASS: H2 free over the whole -36 to +41 scan; head grid of the ranges plus 2 deg 0 of 2450 blocked; N1 and N2 over their ranges plus 2 deg 0 blocked; every joint of every named pose moved 2 deg either way: 0 of 72 blocked |
| Tip angles, centre of mass | `cad/tip.py` (new) | side tip on the worst roller row: sitting 21.50, standing 24.39, tall 21.89 deg; PASS against 20 |
| Cliff sensor study | `cad/cliff.py` (new) | see section "Cliff sensors" |
| Pictures | `tools/pics.py`, `tools/cliffpic.py` | `evidence/mech/*.png` |
| Head width | `tools/headwidth.py` | 118.6 mm |
| Budgets | `design/budgets.py` (private copy, 2 checks changed) on the patched spec | PASS, 3 WARN (the same three as revision B) |
| Budgets, official file | unmodified `robot/design/budgets.py` on the patched spec | FAIL, 3 failures (see "Checks changed") |
| Wade keel access | `cad/wade_keel.py` (new) | FAIL on the Wade envelope model as drawn (4 of 4 columns blocked; also 4 of 4 with the revision B pattern); all 4 clear with the four Wade-side changes in P1 (`tools/wade_keel_fix.py`) |

Revision B baseline for comparison (official `cad/CHECK_REPORT.md`): 24 PASS, 9 WARN, 0 FAIL. Official budgets.py on revision B: PASS, 3 WARN (the same three as now).

## Decisions

### P1: keel screws (finding M1)

Problem: the front keel screws at (+40, +/-25) sit 0.9 mm above the hip servo bodies; an 8 mm driver column hits each servo (1253 mm3).

Options:
1. **Move the front pair inboard to (+40, +/-8), between the hip servos (chosen).** Rear pair unchanged at (-40, +/-25).
2. Move the front pair forward of the hips (x about +60): off the 96 x 64 mm plates, so both plates would grow 25 mm and the dowel and connector window would move; the bow electronics (boost board) sit there.
3. Drive the front pair from above (through the torso, head off): no column is needed under the core, but every base swap would mean opening the duck; rejected for usability.
4. Move or shorten the hip servos: changes the hip geometry and the standing heights; far larger change.

Choice and evidence: option 1. `check.py`: "A 8 mm driver can reach each keel screw from below ... 4 screws; blocked ... none" and "Each M4 x 10 keel screw has room for its full length" PASS; keel plate features (24 on 2 plates) keep 2 mm of plate all round, 3 mm round the dowel slot. The boost board (`boost_18v_and_motor_switch`) sat over the new columns: it turns 90 degrees and moves to (61, 0, 18).

What changes on each side:
- Core side: core plate tapped holes at (+40, +/-8) and (-40, +/-25). The duck core itself has no other change.
- Glide side: Glide keel plate clearance holes on the new pattern; access holes in tub floor and battery liner follow the columns (CAD keeps a 9 mm hole per column); boost board moved.
- Wade side: Wade keel plate holes on the new pattern; the pelvis deck (drawn as a plate in the envelope model) needs four 9 mm clearance holes under the screws. `wade_keel.py`: on the Wade envelope model as drawn, every column is blocked, with either pattern. With the revision B pattern the front columns ran through the knee servos (1253 mm3 each) and the feet (702 mm3); the plan gap to the hip yaw servos was 1.0 mm. With the revision C pattern the front columns pass the knees and are blocked only by the gait controller board (702 mm3), the inner edge of the feet (135 mm3) and the shroud (60 mm3); the rear columns (unchanged) clip the hip roll servos by about 1 mm (90 mm3) and the shroud. `tools/wade_keel_fix.py` shows all four columns clear from the floor, kit standing, with these Wade-side changes: (a) a 9 mm hole in the pelvis deck and the pelvis shroud under each screw; (b) two 10 mm holes in the gait controller board at (+40, +/-8), about 6.5% of the board's area (31407 of 33600 mm3 left); (c) the hip roll servos 1.5 mm further outboard (inner faces at y +/-29.5); (d) the feet's inner edges at y +/-13 instead of +/-10. These are written into the patch as a requirement (`keel_interface.mechanical.wade_side_access`); the Wade part positions themselves are not moved in the patch, because Wade is an outline and its owner should place them.
- Spec: `keel_interface.mechanical` (positions, y, new y_rear and note, both plate descriptions).

Cost: the front screws are 16 mm apart instead of 50, so the joint resists rolling loads mainly through the rear pair and the two dowels; I expect this to be minor for a 2.5 kg robot, but it is not analysed. Any Wade prototype parts already cut on the old pattern must be re-drilled.

### P2: head pitch range (finding M2)

Problem: H2 was free only from -20 to +22.5 degrees (H2 servo and bracket against the H3 servo), against -30 to +35 in the spec.

Options:
1. Narrow the range to -20/+22 (the fixer's proposal): 7 expressions and both persona frames change (look_up 33 -> 20, look_down -28 -> -18, sleepy_droop, preen_left/right, knock, tuck), the keepout H2 envelope becomes -18/+20, and the other team's controller and persona must change. Costs expression.
2. Move H3 forward to x 67.6 (the fixer's option B): cut into the bill core (1347 mm3); rejected by the fixer's trial.
3. **Move the H2 axis and servo 3 mm aft and change what then gets in the way (chosen).**

Choice: option 3, which keeps every joint range and every expression. What had to move, each found by a sweep in this lane (logs in `scratchpad/revc/mech/logs_v*`):
- H2 joint origin x 37 -> 34, H2 servo x 29.5 -> 26.5 (patch, P2).
- With H2 able to reach +35 the neck top meets the speaker driver's lower front edge when the head is also turned: `probe_h2max.py` found 50 of 85 (H1, H3) settings blocked at H2 +35 with the 40 x 18 mm driver. A 36 mm x 15 mm deep driver with the same top and rear clears H2 +37 at every H1 and H3 (`probe_driver2.py`). Patch: `speaker_driver` box and position, `audio.speaker.driver`.
- H3 servo and axis 1 mm up (and the servo 1 mm aft): the H1 servo corner reached the H3 servo 2 degrees beyond the H2 and H3 limits (4 of 2450 grid samples, margin run v5).
- CAD only: the neck opening in the lower shell and the chamber keep-out are cut for the ranges plus 2 degrees, centred on the H1 axis; the upper link's ears are shortened, its rear wall is an upright 1.2 mm plate, and its top front edge has a 3 mm chamfer.
- Tuck N1 -40 -> -38: at -40, 2 degrees more of N1 or N2 put the head on the tail (81 and 45 mm3); at -38 every joint can move 2 degrees either way (`margin.py`: 8 perturbations, 0 blocked).
- Keepout envelope (2 degree margin run of `keepout.py`): N1 floor -48 -> -46 (corner N1 -50 / N2 8 put the head on the tail with H1 +/-150 and on the body at H2 +35), and N1 + N2 maximum 110 -> 106 (at N1 50 / N2 62 with H2 -30 and H3 +/-20 the head met the body, 53 to 194 mm3; `probe_q.py`: a sum of 108 is free along the whole edge, 110 is not).

Evidence (final run): `expressive.py` 15 of 15 free; `keepout.py check` 0 of 8631 samples blocked; `KO_MARGIN=2 keepout.py check` 0 of 9828 blocked; `margin.py 2` PASS (0 of 2450 head-grid samples, 0 of 72 pose perturbations); `check.py` head sweep 350 of 350 free, free span H2 [-30, 35], H3 [-20, 20], H1 [-150, 150] (revision B: 210 of 350). Real clearance in the centre section (y = 0, H1 = H3 = 0; `tools/pics.py`): neck top to head 0.49 mm at H2 -30, 0.57 mm at +35, 0.14 mm at -32 and 1.05 mm at +37. So the parts clear by the contact rule with 2 degrees to spare, but the physical gap at the limits is only about half a millimetre. Printed parts can be 0.3 mm off; the neck rig (week 2) should confirm, and moving the H2 axis a further 1 mm aft is the next step if it rubs

H2 range: -30 to +35 (unchanged). Free span measured from the -36 to +41 scan limits with H1 = H3 = 0: free over the whole scan, so the margin is at least 6 degrees at each end. On the full H1 x H2 x H3 grid of the ranges plus 2 degrees: 0 of 2450 samples blocked.

Expressions and limits that change: only `expressive_poses_deg.tuck.N1` (-40 -> -38) and the keepout envelope's `N1` floor (-48 -> -46) and `N1_plus_N2_max` (110 -> 106), with its summary text. No pose inside the envelope uses N1 below -13.3 or N1 + N2 above 41.7 (tuck, preen and knock run as posture sequences outside the envelope). The other team's spine reads these two envelope numbers; they must pick them up when revision C is adopted.

Cost: a smaller loudspeaker (36 mm, 15 mm deep, instead of 40 mm, 18 mm deep): expect somewhat less low-end output and loudness; the chamber is still 64.1 cc after the driver (spec 60 cc). The audio owner must accept a 36 mm driver; I did not check a part number. Two degrees less backward lean and four degrees less combined forward lean in normal moves. The H2 servo moves the head's pitch axis 3 mm aft, which moves the head balance; budgets.py's head balance rule still passes (centre of mass 9.1 mm from the pitch axis, rule 15 mm).

### P3: microphone board (finding M3)

Options: (1) a 56 mm board at (38.5, 0, 270.5) (chosen; the fixer's proposal plus 0.5 mm lower); (2) keep 65 mm and thin or bulge the crown wall (changes the outside of the head; the crest pocket and eye turrets also sit there); (3) move the board to the chest (the spec's named fallback, a much bigger change).
Evidence: `check.py`: no unlisted overlap of any rigid pair; "Crest blade ... 5 deg: free; 35 deg: free; 65 deg: free" (revision B: 23.2 mm3 at 5 degrees); internal parts outside their shell: none (revision B: 275 mm3 into the crown wall).
Cost: the four microphones sit closer together (board 56 mm instead of 65); the audio owner must confirm beam-forming on the smaller spacing.

### P4 to P7: internal parts through shells (finding M4)

| Item | Options considered | Choice | Cost |
|---|---|---|---|
| P4 fan | thicker stern wall outward / lower-profile fan | 30 x 30 x 15 class fan at (-71.5, 0, 87.6) | thermal check needed for the smaller fan |
| P4 tail servo T1 | reshape the back / drop the servo | servo and T1 axis down 2.5 mm to z 109.5 | tail pivots 2.5 mm lower (cosmetic) |
| P5 Glide board | cut the recess wall / move the board | board to (-32.5, -45, 28) | wiring lengths change slightly |
| P6 depth sensor | bulge the chest / move the board | board and sensor frame 4 mm aft to x 72, window unchanged | budgets.py check basis changed (below) |
| P7 hip servos | widen the hull / move the servos | servos 0.8 mm inboard, axis unchanged; CAD carries the servo window through the recess wall | none measured |

Evidence: `check.py` "Internal parts that reach outside the outer surface of their shell": 0 unlisted, 0 caused by spec positions (revision B: 4 caused by spec positions); unlisted overlaps 0; known spec conflicts 0 (all 14 old entries pruned from params.json).

### P8: side tip angle (finding M11)

Two figures, both computed, neither typed:
- `cad/tip.py` on the posed CAD (centre of mass from the modelled parts, contacts from the posed meshes, tail wheel on the roller row away from the tip, y +/-6.5 mm): sitting 21.50 deg (centreline 22.66), standing 24.39 (25.80), tall 21.89 (23.32); centre of mass from the CAD sitting (13.0, -0.2, 79.9), standing (5.8, -0.2, 88.8), tall (-1.9, -0.2, 95.4) mm, 2370 g
- `budgets.py` (private, roller-row basis) from the parts table: sitting 21.7, standing 24.7, tall 22.0 degrees. These go into the spec.
The 20 degree rule holds in every pose; the smallest margin is 1.5 degrees (sitting, CAD figure).
Options to improve: (a) move the sitting pads outboard (now y +/-46; the fenders reach y +/-88); (b) a wider tail wheel row spacing; (c) lower the battery. None was tried; each changes parts other lanes own and the gain is not needed to meet the rule. I did not improve it.
Cost: the spec's sitting figure falls from 22.7 to 21.7 degrees and the basis text changes; budgets.py's tip computation must use the roller row (a stricter check).

### P9: fender mass

Options: (1) accept 19 g (chosen); (2) thin the fenders back to 14 g (would undo review fix M7, walls under 1.2 mm). Evidence: `check.py` mass estimate PASS (23 rows, none over 25% off). Cost: +10 g roll-up (2360 -> 2370 g), design mass 2505 -> 2513 g, headroom to the 2750 g cap 237 g.

### P10: head width

Options: (1) state 118.6 mm (chosen); (2) move the eyes inboard 2.3 mm each to reach about 114 (changes the face; the designer's call). Evidence: `tools/headwidth.py` on the built model: 118.6 mm across the exterior head parts. Cost: none in hardware. The head_shell part note and MASTER_SPEC section 3 prose ("about 114 across the eyes") still need the editor.

### Local walls under 0.8 mm

battery_hatch: lower edge trimmed square to the sloping bilge and the coin hole cut right through. head_shell_lower: the neck opening recut (P2). neck_upper_link: upright 1.2 mm rear wall, the wedge under the pocket floor removed. Evidence: `check.py` "Printed walls ... local regions under 0.8 mm (over 5% of the area): none" (revision B: WARN).

## Cliff sensors near the drive wheels (for the sensor designer)

Method: `cad/cliff.py` tests a grid of 636 candidate faces on the left side (right mirrors). A sensor of the spec's type (VL6180X class, cone half-angle 12.5 degrees assumed) looks straight down in the chassis frame; a candidate counts when its cone meets no part in the standing and the tall pose and its 9 x 9 x 4 mm body stays clear of the wheel and swing arm over the hip range -14 to +35 degrees. Wheel contact (left): standing (60.3, 72, 0), tall (55.3, 72, 0), chassis pitch 7.0 and 12.8 degrees.

| Position (left side; right mirrors) | Feasible area, robot x / y (z of face) | Height above floor: standing / tall | Offset from wheel contact (standing) dx / dy | Mount | Widens the body past y 88? |
|---|---|---|---|---|---|
| Behind the wheel | x -10 to +12.5, y 60 to 84 (z 12); 64 clear points | 23.1 to 25.8 mm / 32.2 to 37.1 mm | dx -69.5 to -47.2, dy -12 to +12 | needs a bracket (no chassis part above); nearest: (12.5, 72, 12), 47 mm behind the contact | only the y 84 row (10 points): the 9 mm sensor body would stand 0.5 mm past y 88 |
| Outboard of the wheel | x 40 to 80, y 96 to 100 (z 12); 22 clear points | 29.2 to 34.0 mm / 43.2 to 52.1 mm | dx -19.9 to +19.8, dy +24 to +28 | needs an outrigger bracket; nearest: (70, 96, 12) | yes, all: body width grows from 176 to at least 192 mm |
| Ahead and outboard of the wheel | x 82.5 to 120, y 80 to 100 (z 12); 68 clear points | 34.3 to 38.9 mm / 52.6 to 60.9 mm | dx +22.3 to +59.5, dy +8 to +28 | flush in a pod under the fender nose for x 102.5 to 107.5, y 80 to 84 (4 points, the trial pod); further forward or outboard needs a bracket | 59 of 64 bracket points do; of the 4 pod points only the trial position (102.5, 80) stays inside y 88 (the 9 mm sensor body is the test) |

Closer to the wheel than these (x 15 to 40 behind, y 76 to 92 beside, and the band ahead of the wheel inside y 88) the view is cut by the wheel, the swing arm or the fender, or the sensor body meets the wheel over the hip range (grey crosses in `cliff_envelope.png`). All clear points also see the floor sitting. Heights are well inside the VL6180X class range (up to about 100 mm); the tall-pose figure for the ahead-outboard pod, 57 to 58 mm, is the largest of the feasible flush positions.

Mass and wiring per extra pair: two sensors at 1 g each (the spec's 4 g for four), a printed pod or bracket each (the trial pod's envelope is 11.5 x 11 x 7 mm, at most 1.1 g of PETG solid), and a 4-wire I2C lead each (3.3 V, ground, SDA, SCL; about 0.2 m from the fender to the Glide board) on two free channels of the spec's TCA9548A multiplexer (an 8-channel part with 4 channels used). About 5 to 6 g per pair in all; these figures are estimates, not measured.

Trial fit: a pod on each fender nose with the sensor face at (102.5, +/-80, 12) (`params.json glide.cliff_trial_pair`), built into the final model. `check.py`: no overlap, wheel and arm clear the fender over the hip range, all fender checks pass. Finding for the sensor designer: the spec's bow cliff sensors at (100, +/-84, 24) sit inside the fender and their cone is cut by the fender's own material (112.7 mm3 in every pose) unless a window is cut; and the trial pod blocks their cone (25.5 mm3). So the trial pod is best read as the place the bow sensors themselves should move to (12 mm lower, 4 mm inboard), which adds no part; a separate extra pair must use one of the other positions.

## Spec patch

`proposals/mech.patch.json`: 49 operations. `tools/apply_patch.py --check design/spec.json proposals/mech.patch.json` applies cleanly to the official revision B spec. Derived values (16 operations, `source: derived`) are not typed: `derive.py` reads them from budgets.py run on the patched spec (mass roll-up, design mass and target, head share, Glide and chassis-link masses, centres of mass sitting and standing, the three tip angles, centre of mass inboard of the wheel line, pad load share, pitch-over deceleration, brake margin). Heights are not in the patch: `check.py` measures them on the posed model and they agree with the spec within 0.4 mm (sitting 308.8 against 309, standing 315.6 against 316, tall 318.1 against 318). Runtime is unchanged (budgets.py: idle 6.23 h against 6.2 stated).

MASTER_SPEC.md prose that the editor must update (not done here; the private copy was synced for the part rows, joint origins and headline figures only, 24 replacements by `sync_md.py`): keel interface section and bolt table; power layout (boost board); speaker driver size (lines on the 40 mm driver, about 590, 600, 1216, 1241); microphone board; fan size in the thermal section; side tip basis text; head width note (line 117); the keepout envelope sentence (line 542, synced in the private copy).

## Checks changed

- `cad/check.py`: not changed.
- `cad/keepout.py`: new `KO_MARGIN` option (stricter: widens every limit). The default run is unchanged.
- `design/budgets.py`, two checks (diff in `proposals/mech_budgets.diff`):
  1. Side tip angles: the tail wheel is taken on its roller row away from the tip instead of on the centreline. Stricter (about 1.1 to 1.4 degrees lower).
  2. "Depth sensor at the chest surface": revision B compared the sensor box centre with the torso's largest x (82), within 6 mm. It now compares the sensor's tilted front face with the chest window in `controls_and_ports` (x 80), within 6 mm: front face at x 76.6. This is a change of basis and can be read as a loosening: with the sensor moved 4 mm aft (P6) the old test reads 10 mm and fails. I believe the new basis is the right one (the sloping chest does not reach x 82 at the sensor's height), but this is a judgement the reviewer should confirm.
- With the official, unmodified budgets.py on the patched spec: FAIL, 3 failures: side tip standing (stated 24.7, recomputed 26.08 on the centreline basis), side tip sitting (21.7 against 22.80), depth sensor at the chest surface. The two budgets.py changes above must be adopted with the patch.
- check.py's remaining WARN (neck sweep over the full N1 x N2 box, 308 of 378 free) is the same as revision B (302 of 378); it covers poses outside the keepout envelope, which the spine refuses; it names no P.

## Not done

- No drawing script changes: the drawing package reads spec and CAD outputs; I did not run the drawing build or its check on the patched spec.
- Nothing in sim, docs, protocol, firmware, brain, persona or app was touched; the sim joint origins (H2, H3, T1) and sensor frames, and the spine keepout numbers, must follow the patch.
- Speaker and microphone changes are not checked acoustically; the smaller fan is not checked thermally; the narrower front screw pair is not checked structurally.
- Cliff sensor masses and lead lengths are estimates.
- Wade: the four Wade-side changes are tested only with a probe on the Wade envelope model (`tools/wade_keel_fix.py`); the Wade parts are not moved in the patch or the CAD, so `cad/wade_keel.py` still reports FAIL on the model as drawn.
- The neck-top-to-head gap at the H2 end stops is about 0.5 mm in the centre section; I did not add more clearance.
- Sampling: all collision results are sampled (steps stated in each tool's output) and use the CAD contact rule (over 0.5 mm3 and 0.1 mm deep); they cannot prove the space between samples is free.

## Files

- `proposals/mech.patch.json`, `proposals/mech_cad.diff` (CAD changes against `robot/cad`; drawings unchanged), `proposals/mech_budgets.diff`.
- `tools/apply_patch.py` (`--check`, `--selftest`).
- `evidence/mech/`: check report, key JSON results, run log, pictures.
