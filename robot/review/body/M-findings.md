# Mechanical review of cad/ and drawings/ (revision B) - findings M1 to M11

Reviewer: independent mechanical review, 2026-12-03. All work was done in a private copy
(`<scratchpad>/review-body/mech/robot`); nothing in the repository was built or changed except this file.
`<scratchpad>` = `/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad`.
Helper scripts are in `<scratchpad>/review-body/mech/tools/`. `PY` = the cadquery environment
(`<scratchpad>/cadenv/bin/python`). Every heavy command was run with `nice -n 19`, one at a time.

What reproduced exactly: `build.py` (67 + 24 parts, 0 fallbacks, 0 invalid), `expressive.py` (15 of 15 free),
`check.py` (23 PASS, 1 WARN, 0 FAIL, identical figures to cad/VERIFICATION.md), `views.py`, drawings `check.py -v`
(141 passed, 0 failed), PDF 15 pages A3. Centre of mass from the CAD volumes with the spec masses:
(12.6, -0.2, 80.0) mm against the spec (13.1, -0.1, 80.1). Sitting side-tip 22.7 deg reproduces when the tail wheel
is a point on the centreline. 1,500 random poses inside the spine's neck/head envelope at the package's own 50 mm3
threshold: 0 blocked (the keep-out claim holds at that threshold; see M2 for what the threshold hides).
About 30 printed dimensions on sheets 01, 05, 06, 12 and 13 were measured on the CAD; all agree within 1 mm
except those named in M10.

---

## M1 - No tool can reach the four keel screws; the duck core cannot come off Glide as specified
- Package: cad (also drawings sheet 06). Severity: **major**.
- Claim contradicted: MASTER_SPEC "One duck ... that bolts to a swappable undercarriage"; keel interface "M4 x 10
  captive, 2.0 N-m" on the 80 x 50 pattern; README "keel plates with the 80 x 50 M4 pattern". Nothing in
  cad/SPEC_ISSUES.md or VERIFICATION.md mentions tool access.
- Evidence: a 6 mm driver column (cylinder) on each screw axis, from the ground up to the glide plate underside
  (z -5 to 40.9) and from the core plate top upwards (z 48.1 to 140), intersected with every STEP part
  (`tools/screws.py`):
  - (+40, +25): below = `servo_HL_hip_left` 702 mm3 (the full column), glide_tub; above = N1 servo, torso_frame, sleeve.
  - (+40, -25): below = `servo_HR_hip_right` 702 mm3; above = torso_frame, sleeve.
  - (-40, +/-25): below = `battery_L` 702 mm3, battery_bay_liner, tub floor; above = `compute_pi5` 618 mm3,
    `power_board` 211 mm3, torso_frame.
  The front screws sit directly over the hip servo bodies and the rear screws directly over the battery. The tub floor
  has no access holes under any screw. The swap needs the hip servos and the battery removed first, and even then a
  straight driver has no path through the floor.
- Reproduce: `PY tools/screws.py` (needs `tools/meshes.pkl` from `PY tools/pairs.py robot/cad tools/meshes.pkl`).
- Suggested fix: decide the screw direction (from above through the torso, or from below) and keep a clear 8 mm
  column with access holes in the tub floor and the torso frame; move the hip servos or the bolt pattern so the
  columns are clear; add a CAD check that sweeps a driver column for every keel screw.

## M2 - The head-pitch range is not free: the H2 servo and its bracket run into the H3 servo
- Package: cad (also drawings sheet 03, which prints H2 -30 to +35). Severity: **major**.
- Claim contradicted: CHECK_REPORT "Head sweep ... 350 of 350 sampled poses are free ... H2 [-30.0, 35.0] of
  [-30, 35]"; SPEC_ISSUES entry 1 "Resolved in revision B". The report says overlaps under 50 mm3 count as free and
  that the placeholder brackets are left out. It does not say what that hides.
- Evidence (`tools/h2.py`, other joints at zero, overlap in mm3; nested pairs from params.json excluded):

  | H2 deg | H2 servo / H3 servo | wrist_bracket / H3 servo |
  |---|---|---|
  | -30 | 24.9 | 210.8 |
  | -28 (spine limit, `look_down`, persona frame) | 18.1 | 199.5 |
  | -20 | 0.2 | 147.5 |
  | -10 | 0.0 | 32.8 |
  | 0 | 0.0 | 0.0 |
  | +22.5 | 0.6 | 2.1 |
  | +35 | 27.3 | 0.0 |

  The H2 servo corner enters the H3 output boss by about 1.8 mm (overlap box x 44.7 to 46.5 mm). The wrist bracket,
  which carries the H2 servo, enters it by about 4 mm (x 44.4 to 48.5). The rigid servo bodies are clear only from
  about -20 to +22 deg. Random poses inside the spine envelope with a 1 mm3 threshold instead of 50: 275 of 800
  (34%) are in contact, almost all neck-top/head-contents at H2 near -28 deg.
- Reproduce: `PY tools/h2.py $PWD/robot/cad`; `TH=1 PY tools/ko_rand.py $PWD/robot/cad 800`.
- Suggested fix: add `wrist_bracket` and `head_cradle` to the head sweep and to `keepout.py`. Use a contact threshold
  near 0 mm3 for rigid-on-rigid pairs (keep 50 mm3 only for soft parts). Then either move H3 forward about 2 mm or cut
  H2 to about -20 / +22 deg in the spec envelope.

## M3 - The microphone board does not fit in the head: it runs through the eye turrets and the crest pocket
- Package: cad. Severity: **major**.
- Claim contradicted: SPEC_ISSUES entry 5 "Resolved in revision B ... 0 internal parts outside their shell";
  CHECK_REPORT "Internal parts that reach outside the outer surface of their shell: 0".
- Evidence: own all-pairs boolean on the re-imported STEP files (`tools/pairs.py`): `head_shell_upper` /
  `mic_array` = 848 mm3. The horizontal sections at z = 268 and 274 (`tools/sect_mic_z.png`) show the inward eye
  turret walls cutting into the 65 mm board circle at x 40 to 60, y +/-25 to 35, the crest pocket ending at the board
  edge, and the front crown wall crossing the board edge at x 62 to 68. Lowering the board does not cure it: 756 mm3 at
  -1 mm, 761 mm3 at -5 mm, 578 mm3 at -8 mm (and it then meets the eye modules). The package's containment check only
  asks whether a part pokes outside the outer surface. Its interference check skips pairs on the same link unless both
  parts are purchased (check.py lines 249-253). So a board inside the shell wall is never tested.
- Reproduce: `PY tools/pairs.py robot/cad tools/meshes.pkl`, then `PY tools/sect2.py` and look at `tools/sect_mic_z.png`.
- Suggested fix: shrink the board or move it aft or down, and trim the turret bosses. Add a same-link check:
  purchased part against its own shell, with zero tolerance.

## M4 - check.py leaves out the pairs that matter and cannot fail on a collision; 12 more hidden overlaps
- Package: cad. Severity: **major**.
- Claim contradicted: README and VERIFICATION "0 fail"; CHECK_REPORT "Overlap ... 0 pair(s)" and "0 internal parts
  outside their shell".
- Evidence:
  1. Pairs skipped: the interference loop (check.py 249-253) only compares parts on different links or two purchased
     parts. My all-pairs run over the sitting STEP files finds these same-link overlaps of rigid parts, none of them
     reported: torso_shell/fan_and_duct 341 mm3 (stern wall); bow_skirt_bumper/bumper_switches_x2 360; glide_tub/
     battery_bay_liner 312; glide_tub/glide_board 198 (board 4 mm into the hull wall); torso_shell/servo_T1_tail 173
     (2 mm into the top of the back); stern_skeg/cliff_sensors 156; head_shell_lower/speaker_chamber 142;
     torso_shell/depth_sensor 130 (4 mm into the wall above its window, `tools/sect_bow.png`); head_shell_upper+lower/
     servo_H3 161; glide_tub/battery_L 112 (0.5 mm along the whole slide-out path, `tools/battery.py`);
     fender/cliff_sensors 20 each. Sections: `tools/sect_stern.png`, `sect_bow.png`, `sect_board.png`.
  2. Threshold: the containment check passes parts that do poke out through the outer surface, because each is under
     50 mm3: depth_sensor 43.5 mm3, servo_T1_tail 13.4, glide_board 8.0 (own run of the same booleans with 0.5 mm3).
  3. No teeth: only file validity, assembly re-import and print bed can return FAIL; every geometry check returns WARN
     at worst, and the exit status is 0. Mutation test (spec copy: Pi 5 raised 10 mm, N1 servo 5 mm forward, mic board
     70 mm, glide board 16 mm thick, bill box 50 mm long) gave 19 PASS, 4 WARN, **0 FAIL**. The N1 servo moved into
     the torso frame was not reported as an overlap. The bill change had no effect at all, because the bill is built
     from the landmarks and not from the spec part box.
- Reproduce: `PY tools/pairs.py robot/cad tools/meshes.pkl`. For the mutation: the mutated spec is kept at
  `<scratchpad>/review-body/mech/mut/spec_mut.json` (compute_pi5 z +10, servo_N1 x +5, mic_array 70 x 70, glide_board y 16, bill x 50); then `RISHA_SPEC=../spec_mut.json PY build.py --no-wade && PY check.py` in a separate copy.
- Suggested fix: test every pair of rigid parts, using a zero threshold for purchased-in-printed pairs. Make design
  collisions return FAIL (or a non-zero exit code) so the headline cannot read "0 fail" while parts intersect.

## M5 - Keel plate dowel slot breaks into the lightening window; the drawing shows a closed slot
- Package: cad and drawings (sheet 06). Severity: **major**.
- Claim contradicted: spec keel interface "two 4 mm steel pins on the centreline: a round hole at x = +30 and a slot at
  x = -30"; sheet 06 note "Outline, lightening windows and M3 holes from the CAD".
- Evidence: top-face wire of `keel_plate_core.step` and `keel_plate_glide.step` (`tools/keel4.py`): the slot runs
  from x -33.5 to x -29.0 and opens straight into the lightening window, whose edge is at x = -29.0. A 4 mm pin
  centred at x = -30 spans x -32 to -28, so its forward 1 mm sits in the window. Only 2.5 mm of slot wall each side
  guides it. Point tests: (-30, 0) void, (-20, 0) void. The plot is in `tools/keel.png`. Sheet 06 draws a closed oblong
  slot on top of the window outline (`tools/s06_tl.png`). A workshop cutting from the STEP gets an open notch, and one
  cutting from the drawing gets something else.
- Reproduce: `PY tools/keel3.py` and `PY tools/keel4.py`, then look at `tools/keel.png`.
- Suggested fix: keep at least 3 mm of material around the slot. Start the window at x = -24 or shorten the slot.
  Add a drawings check that every spec hole and slot lies inside plate material in the CAD.

## M6 - Battery liner: 0.5 mm walls that cannot be printed, and the print guide swaps the fire barrier for PETG
- Package: cad (PRINT_GUIDE.md) and drawings (sheet 13b). Severity: **major**.
- Claim contradicted: spec `battery_bay_and_hatch` "Battery tunnel liner (0.5 mm flame-rated sheet)";
  PRINT_GUIDE "battery_bay_liner ... PETG ... 1.2 mm skin over the surface plus 15% infill ... Prototype stand-in only".
- Evidence: `battery_bay_liner.stl` is watertight, 7,853 mm3 over 31,743 mm2 of surface, so the walls average
  0.49 mm. The thickness probe (`tools/thick.py`) flags essentially the whole surface as under 1.2 mm. A 0.4 mm
  nozzle cannot print that as a closed wall, and the guide's own "1.2 mm skin" is impossible on a 0.49 mm wall. The
  guide tells the builder to put a 54 Wh lithium-ion pack in a thin PETG sleeve, where the spec asks for a flame-rated
  liner.
- Reproduce: `PY tools/thick.py`; the trimesh volume and area of `out/stl/battery_bay_liner.stl`.
- Suggested fix: take the liner out of the printed-part list. Specify a cut and folded flame-rated sheet (for example
  0.5 mm UL94 V-0 PC or FR-4) for the prototype as well. Print only a carrier with walls of 1.2 mm or more.

## M7 - Fender walls are thinner than 1.2 mm over much of the part
- Package: cad. Severity: minor.
- Claim contradicted: README "Small parts are solid and meant to be printed with perimeters and infill"; PRINT_GUIDE
  lists the fenders as "solid".
- Evidence: the opposed-wall thickness on `fender_left.stl` (`tools/thick.py` variant, 60,000 samples) has percentiles
  5/25/50/75/95 = 0.93 / 1.12 / 1.23 / 1.48 / 2.13 mm. About 6,400 mm2 per fender is under 1.2 mm. The torso shell
  (about 3,000 mm2), head shells (about 2,500 mm2) and neck upper link (about 1,400 mm2) also have local regions under
  1.2 mm.
- Reproduce: `PY tools/thick.py`.
- Suggested fix: thicken the fender to at least 1.6 mm (four 0.4 mm lines), and state wall thicknesses in the guide.

## M8 - neck_upper_link.stl holds a loose 2 mm plate; torso_frame.stl is not watertight
- Package: cad. Severity: minor.
- Evidence: trimesh split of `neck_upper_link.stl` gives two bodies: 11,326 mm3, and a 356 mm3 plate
  10 x 36 x 2 mm at z 217.4 to 219.4 that touches nothing ("the servo pocket separates the clamp walls"). A slicer will
  print a loose 2 mm wafer. `torso_frame.stl`: is_watertight False, 16 broken faces, Euler number -10.
- Reproduce: `trimesh.load(...).split()` and `.is_watertight` on the two files.
- Suggested fix: join the clamp wall to the link with a bridge, or export it as its own part. Repair the frame mesh.

## M9 - Bounding sizes in PRINT_GUIDE include steel pins that are not printed
- Package: cad (PRINT_GUIDE.md, parts.json) and drawings (sheet 13 takes sizes from parts.json). Severity: minor.
- Evidence: parts.json and PRINT_GUIDE give crest_blade as 38 x **11** x 32 and the swing arms as 63 x **8** x 24.
  The STL files the builder prints are 37.7 x **5.0** x 31.9 and 63.2 x **6.0** x 24.3. The difference is the steel
  pivot or axle body, which is in the STEP but not in the STL.
- Reproduce: compare `parts.json` `bbox_mm.size` with the trimesh extents of `out/stl/*.stl`.
- Suggested fix: report printed-body sizes for printed parts.

## M10 - The drawings check proves that text equals the spec, not that dimensions equal the model
- Package: drawings. Severity: minor.
- Evidence: every dimension text carries `data-expr` from the spec, and the dimension line is drawn at that same
  spec value (line length divided by text equals the sheet scale exactly on sheets 01, 05, 06, 11 and 12;
  `tools/dims.py`). So "407 texts checked, 0 differ" compares the spec with itself. Only 13 overall CAD figures are
  measured. Disagreements with the CAD that the check cannot see: sheet 01 "114 eyes", where the CAD head is 118.5 mm
  wide because the shell's eye turrets stand 2 mm proud of the domes; sheet 12 "width 150" over a model that is
  146 mm wide; "144 track" against 144.6 mm; and M5 (slot over window).
- Reproduce: `python3 tools/dims.py robot/drawings/svg/sheet-01-*.svg`; CAD extents from `tools/meshes.pkl`.
- Suggested fix: for each dimension, also measure the CAD feature it points at and fail beyond 0.5 mm.

## M11 - "Conservative" side-tip figure assumes a centreline tail-wheel contact
- Package: cad/design (stability as used by the drawings). Severity: minor.
- Evidence: the modelled tail wheel (26 mm wide, 16 rollers) touches the ground at y = -6.5 mm (contact patch y -8.6
  to -4.4). With the CAD centre of mass (12.6, -0.2, 80.0) and the pad centres (48, +/-46), the pad-to-tail edge gives
  22.8 deg with the contact at y = 0, but 21.4 deg with the contact at y = +/-6.5. The spec's "conservative reading"
  is 22.7 deg. Still above the 20 deg rule.
- Reproduce: `PY tools/com.py`.
- Suggested fix: take the tail-wheel contact at its worst lateral position (+/-6.5 mm, or half the roller width).

---

## Not done
- `keepout.py check` was not rerun in full (40 minutes). It was replaced by 1,500 random samples at 50 mm3 and 800
  at 1 mm3.
- No render was redone. The original renders were looked at (cutaway_left), but not all 13 at full size.
- Trunk cable pinch: the cable is not modelled. Sheet 04 routes it through the collar, both clutches and the hollow
  H1 horn. This was not tested.
- Standing and tall tip angles (26.0 and 23.3 deg) were not recomputed from the posed CAD; only sitting was.
- Not every sheet was inspected at full size; looked at: 01 (front and top views), 04 (reduced), 06 (top left).
