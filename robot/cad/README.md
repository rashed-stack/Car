# Risha CAD (prototype, design intent), revision B

Parametric CadQuery model of the default robot: the duck core on the Glide undercarriage. It is driven by `../design/spec.json` (revision B: part boxes and positions, joints, landmarks, keel interface, colours) plus `params.json` for the shape details the spec does not carry. An envelope-level model of the Wade leg kit with the duck fitted is included.

Status: design-intent geometry for looking at, checking fit and making first prints. It is not a released mechanical design. **Nothing here has been printed, assembled or tested on hardware.** Revision B fixed the conflicts that revision A's model found (head pitch, crowded head, neck elbow, chest, heights, crest); `SPEC_ISSUES.md` says which revision B change resolved each one and lists what is still open.

In short, from the run of 2026-12-03 after the engineering review fixes (M1 to M11; full details in `VERIFICATION.md`, changes in `../review/body/FIXES-engineering.md`):

- 67 robot parts and 24 Wade parts built; 0 invalid solids; every STEP file re-imports as valid solids.
- `check.py`: 24 pass, 9 WARN, 0 fail, 1 INFO.
  - Checks now use a contact rule: an overlap counts when it is over 0.5 mm3 and over 0.1 mm deep, against the old 50 mm3 threshold.
  - Every pair of rigid parts is tested, same link or not.
  - An unlisted overlap fails.
  - Each WARN names either a spec conflict, with its proposal in `../review/body/SPEC_CHANGES_PROPOSED.md`, or a measured finding.
- **Open, waiting for spec decisions:**
  - The H2 head pitch is free only from -20 to +22.5 deg, against the spec's -30 to +35 (proposal P2).
  - 9 of 15 named expressive poses are free; the other 6 meet the H3 servo.
  - The spine's neck and head safe range (`keepout.py check`) finds 3,770 of 9,135 samples blocked, all by the H3 servo at the H2 corners of the envelope.
  - The front pair of keel screws cannot be reached past the hip servos (P1).
  - The microphone board still cuts the crown wall (P3).
- Heights, crest up: sitting 308.8 mm, standing 315.6 mm, tall 318.1 mm (spec 309.0 / 316.0 / 318.2). On the Wade legs: 464.8 mm (spec 465).
- Sitting side tip on the tail wheel's worst roller row: 21.4 deg (spec states 22.7, proposal P8).

## Use

```
. <path to the Python environment>/bin/activate      # cadquery 2.8, trimesh, numpy, scipy, shapely, manifold3d
python build.py          # rebuilds everything under out/ (about 1 minute)
python expressive.py     # named expressive poses; writes out/expressive-poses.json (about 5 s)
python keepout.py check  # neck and head safe range; writes out/keepout-check-0.json (about 12 minutes on one core)
python check.py          # checks; writes out/check-report.json and CHECK_REPORT.md (about 45 s)
python views.py          # hidden-line SVG views and out/views/views.json (about 7 s)
python render.py         # shaded renders in out/renders/ (about 40 s; needs Node, Playwright and three.js)
python print_guide.py    # writes PRINT_GUIDE.md from out/parts.json
```

`build.py` is the only step the others depend on. Options: `--no-wade`, `--no-assemblies`. Run `expressive.py` and `keepout.py check` before `check.py` if you want their results copied into `CHECK_REPORT.md` (they are not counted in its totals). `keepout.py check` can be split: `KO_PART=0/3`, `1/3`, `2/3` run a third each, side by side, and write `out/keepout-check-0.json` to `-2.json`. `keepout.py map` (a denser map over the full joint ranges, used to set the safe range) was not re-run here.

Environment variables (all optional):

- `RISHA_SPEC`, `RISHA_PARAMS`: other spec or params files.
- `RISHA_TMP`: where `build.py` puts its mesh and BREP caches (default `out/_tmp/`, ignored by git, about 13 MB).
- `RISHA_SCRATCH`: where `render.py` writes its scene files. `RISHA_THREE_ROOT`: a directory containing `node_modules/three` (three.js 0.170 was used; `npm install three` in any directory outside the repository).

## Layout

```
build.py  check.py  expressive.py  keepout.py  views.py  render.py  print_guide.py
params.json            shape details, tolerances, print settings, display colours, intended nestings
risha_cad/
  core.py              spec and params loading, part record, kernel helpers with fallbacks, compact STEP writer
  kin.py               link tree, joint senses, sit / stand / tall poses
  body.py              body loft, torso shell, tail, Glide tub, fenders, skeg, bumper, hatch, pads
  duck.py              head, bill, eyes, crest, neck links and sleeve, torso contents, keel plates, servo envelopes
  glide.py             hip servos, swing arms, hub wheels, tail wheel, battery, boards
  wade.py              Wade envelope model
  model.py  export.py  part list; tessellation, STEP / STL / GLB writers (with a re-import check), mass estimate
render/render.js       three.js renderer run in headless Chromium
out/
  step/<part>.step     67 default-robot parts and 24 Wade parts, robot frame, sitting pose
  stl/<part>.stl       22 printed parts, robot frame (see PRINT_GUIDE.md for print orientation)
  risha_glide_sit.step         full assembly, sitting (4.78 MB)
  risha_glide_stand_tall.step  standing and tall poses as two sub-assemblies (4.97 MB; see below)
  risha_glide.glb              coloured mesh, sitting, 46,846 triangles (1.72 MB)
  risha_wade_ready.step        Wade envelope model with the duck fitted, ready stance (3.95 MB)
  parts.json  poses.json  build-log.json  check-report.json  expressive-poses.json  keepout-check-*.json
  renders/*.png        13 shaded renders (sitting, standing, tall, exploded, cutaways, Wade)
  views/*.svg          9 line views, with views.json
CHECK_REPORT.md  PRINT_GUIDE.md  SPEC_ISSUES.md  VERIFICATION.md  PROGRESS.md  PROGRESS_REVB.md
```

## Conventions

- Frame as in the spec: x forward, y to the robot's left, z up, origin on the ground under the keel centre, mm. Reference pose: sitting, neck in the neutral S-pose (N1 -13.3, N2 +25.3 deg), crest up (65 deg).
- Joint senses: right-hand about the spec axis. In revision B the H2 axis is (0, -1, 0), so positive H2 looks up by the same rule (it was a CAD exception in revision A). `out/poses.json` holds the 4 x 4 link transforms for sit, stand and tall.
- Stand and tall: hips at 13.5 and 33 deg, body pitched about the tail-wheel axle until the wheels touch the ground (7.01 and 12.76 deg, solved the same way as `design/budgets.py`). The neck keeps its sitting pose.
- `risha_glide_stand_tall.step` holds both poses as sub-assemblies `risha_glide_stand` (at the origin) and `risha_glide_tall` (shifted +300 mm in y so the two do not overlap). They share one copy of the part geometry, which keeps the file under 5 MB.

## What is in the model

Every part in `out/parts.json` has a `kind` and a `fidelity`.

- **Shaped parts** (30): head shells (upper and lower, split at z = 244), bill core and soft tip, eye domes, crest blade, torso shell with wing strakes, flank grip pockets, stern saddle scoops, collar slot (48 mm wide, running down the chest so N1 can reach +75 deg; covered by the knit gaiter), tail slot and stern ports, tail, neck links, Glide tub with swing-arm recesses, tail-wheel well and hatch opening, battery hatch, fenders, stern skeg, bow bumper, swing arms, keel plates with the 80 x 50 M4 pattern, dowel hole and closed slot (3 mm web to the lightening windows) and the 24 x 12 connector window, keel-screw access holes in the tub floor, fenders with a 1.8 mm minimum wall, sensor pockets in the fenders, skeg and bumper, speaker chamber (full head width, cut around the neck top's sweep), pads, speculum windows, knit sleeve and gaiters (envelopes).
- **Purchased-part envelopes** (33): spec boxes at spec positions; servos carry an output boss and horn on the joint axis; hub motors are drawn as wheels with tyres, the tail wheel as a hub with sixteen rollers, the eye modules as round boards on the eye axes. Revision B adds the camera bridge board (the camera is now a small lens head plus a separate board).
- **Placeholders** (4, `fidelity`): torso frame, wrist bracket, head cradle, battery-bay liner. They show intent and should be redrawn before making them. The wrist bracket was redrawn in the review fixes: a plate and one rear cheek, clear of the H3 servo over the head sweep. The liner's `kind` is now `sheet`: it is cut from 0.5 mm UL94 V-0 PC sheet as the spec's battery row says, not printed, and it has holes for the keel screws.
- **Not modelled** (8 spec rows, listed in `parts.json`): wiring, fasteners, light strips and electrodes, the neck trunk cable. Also not modelled: screw bosses and heat-set insert pockets, clutches K1 and K2, crest cam and switches, the camera shutter slide and its wire, the silicone cap on the bill tip, crown mesh, cooling intake slots, battery rails and latch, bearing seats.

Wall thickness: the three large shells are true thin walls (head 1.6, torso 1.8, tub 2.0 mm), made by cutting an inner copy of the outer surface offset by the wall. Small parts are solid and meant to be printed with perimeters and infill.

## Things to know before using the files

- **STEP files are compacted**: no parametric curves on surfaces; point coordinates rounded to 0.001 mm in part files and 0.01 mm in the assemblies; the spaces round '=' in each entity line dropped; long boolean intersection curves re-approximated within 0.08 mm (`params.json`, `step`). Each file is re-imported as it is written and rewritten with more decimals if it does not come back valid. `check.py` re-imports every file with the same kernel and finds them valid; volumes after re-import differ from the build solids by at most 1.20% (`neck_gaiter`, a thin soft part). They have not been opened in any other CAD program.
- **Mass figures are estimates** from modelled volume, handbook densities and a perimeter-plus-infill rule. Purchased parts carry the spec mass. Where a spec row includes items the CAD does not draw (ribs, inserts, shafts), the spec names them in `mass_not_modelled_g` and `check.py` adds them before comparing.
- **Neck and head**: the head sweep now includes the wrist bracket and head cradle, and uses the contact rule.
  - The H2 servo body meets the H3 servo body beyond H2 -20 and +22.5 deg (spec -30 to +35), and at +35 the upper link reaches the speaker chamber: 210 of 350 sampled head poses are free.
  - N1, N2, H1 and H3 are free over their whole ranges.
  - Neck folded far with the head turned: 302 of 378 sampled combinations free.
  - The spine's safe range (`safety_limits.neck_head_keepout`) is not free at its H2 corners. Spec proposal P2 (H2 -20 to +22, envelope -18 to +20) was built and tested on a copy of the spec: all 15 named poses free and the head sweep clean.
- **Printed sizes and walls**: `parts.json` `print_bbox_mm` is the printed body alone, without steel pins or inserts. `check.py` compares it with the STL, checks that each STL is one watertight body, and measures wall thickness by inward rays.
- **Renders**: exterior renders show exterior parts only. Internal parts are shown in display colours that are not product colours. The eye iris ring is a drawn stand-in for the display image.
- **Line views**: polygonal hidden-line removal on a 0.1 mm mesh of the exact solids, exterior parts only. Lines are polylines, not arcs. Three classes per SVG: `outline`, `sharp`, and thin grey `smooth` (tangent edges and facet edges of curves the model approximates with flat faces, such as the fender arches; safe to hide). `views.json` gives, per file, the scale (4 px per mm), the pixel position of the frame origin, the model axes for page right and page up, and the model bounding box. Side views are from the robot's left, so the robot faces left on the page. The top view keeps the same left-facing direction.
- **Wade** is boxes and plates at the spec positions, for size and proportion only. It draws 24 of the spec's 30 Wade rows (not drawn: the two hip cross brackets, battery bay, harness, fasteners, joint boots).
- The kernel's fillet on the body loft ends and its solid-offset shell were tried and dropped in revision A (they failed or were not usable here); the body ends are rounded with extra loft stations instead. `out/build-log.json` lists any operation that fell back during a build; the current build has none.

## Colours

Spec colours by role: Limestone body, head and tail; Saffron bill, crest, stop button and hatch fastener; Oat sleeve and gaiters; Basalt hull band, fenders, skeg and swing arms; Soot tyres and pads; Gloss black eye domes; Teal speculum windows (shown lit).
