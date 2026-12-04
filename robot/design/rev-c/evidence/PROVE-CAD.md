# Revision C candidate in the 3D model: proof run (prove-cad lane)

Date 2026-12-04. Private copy: `scratchpad/revc/prove-cad/robot` (design, cad, drawings copied with tar from the repository). The official spec, the other teams' folders and the repository's own `cad/` and `drawings/` were not touched. Every number below comes from a command run in this session; the logs are in `evidence/prove-cad/logs/`.

## Summary (for the founder)

- **Verdict: not clean yet. The candidate mostly holds up in the 3D model, but 5 things fail.**
- **What works:**
  - The head and neck move freely. All 15 named poses are free (15 of 15).
  - The neck-and-head safe range is free in all 8,631 sampled positions. With 2 degrees of extra margin, it is free in all 9,828.
  - The head nods over its full range, from -36 to +41 degrees. The spec asks for -30 to +35.
  - All four screws that hold the duck to the wheel base can be reached with a screwdriver from below.
  - Heights: 308.8 mm sitting, 315.6 standing, 318.1 tall (spec 309 / 316 / 318.2).
  - Side tip: 21.5 degrees at worst. The rule is at least 20.
  - Mass: the budget check passes, at 2515 g design mass against the 2750 g cap.
  - The drawing set builds, with 15 sheets.
- **What fails, and why it matters:**
  1. **The side edge sensors float in the air.** The two new sensors are in the model at their spec positions, but nothing holds them: the brackets are not drawn. So the width over the brackets (204 mm in the spec) cannot be checked. The model is 176 mm over the shell and 200 mm over the bare sensors. The drawing check fails on this (spec 204, model 176).
  2. **The front edge sensors cannot see the floor.** The fender sits in their view: 102 mm3 of plastic inside each sensor's cone. The spec says the fender needs a window. Nobody has drawn it.
  3. **One 3D file is too big.** The file holding the standing and tall poses is 5.04 MB, over the project's 5 MB limit, so the CAD check fails. The two extra sensors pushed it over (revision B was at 5.00 MB).
  4. **The walking kit (Wade) still blocks all four keel screws.** The spec now requires a clear screwdriver path there too. The fix is known and tested on the outline model only, but it is not in the model.
  5. **A small leftover from revision B:** the back edge of the stern skid clips the rear edge sensors' view (2.8 mm3 each).
- **What I fixed:** two drawing-script bugs (the keel-plate dimensions, and the sensor count in the parts list). Both fixes are added to `proposals/mech_cad.diff`. I changed no check threshold and loosened no check.
- **What it costs to finish:** drawing the brackets and the fender windows (CAD work, about a day), adding the Wade-side holes, and one change to how the large 3D file is written. Then the full checks run again: about 1.5 hours of machine time.

## What was applied

| Step | Command | Result |
|---|---|---|
| Candidate spec | `cp design/rev-c/{spec.json,MASTER_SPEC.md,budgets.py} design/` (private copy) | `cmp` identical. sha256 spec 3369e292..., MASTER_SPEC 0677337f..., budgets 2ecc3404... |
| Mech CAD patch | `patch -p1 < design/rev-c/proposals/mech_cad.diff` | 11 files patched cleanly (cad only; drawings untouched by the diff) |
| APPLY.md step 2, item 1 (run B only) | `params.json glide.cliff_trial_pair` set to `null` (one-line text edit) | The trial pod is gone (CHANGES.md R-7 says to remove it) |
| APPLY.md step 2, items 2 and 3 | not done | The fender sight window and the side outriggers are design work, not mine to invent. Reported as failures below |
| APPLY.md step 3 | `sed -i 's/"revision": "B"/"revision": "C"/' drawings/layout.json` | Done in the private copy |

There are two builds:
- **Run A** is `mech_cad.diff` exactly as delivered (trial pod present).
- **Run B** is run A with the trial pod removed, as APPLY.md asks. Run B is the candidate. Every heavy check was run on run B.

## Commands and results

The Python with CadQuery is `scratchpad/cadenv/bin/python` (called "py" below). Every heavy job ran under `nice -n 19`, one at a time. Long jobs ran in the background through `tools/chain.sh`. The machine load reached 30 to 40 from other lanes, so run times are long.

| # | Command (from `robot/cad` unless noted) | Result | Log |
|---|---|---|---|
| 1 | `python3 budgets.py` (in `design/`) | **RESULT: PASS**, 387 PASS, 4 WARN, 0 FAIL. Roll-up 2372 g, design 2515 g, cap 2750 g. Keel line "0 of revision A's values changed outside the listed revision C change". WARNs: Wade 2640 g over the 2.5 kg guidance; STS3250 at 12.6 V; keel P1 awaiting the lead's approval; bill hides the camera below 12 deg | `logs/budgets.txt` |
| 2A | `rm -rf out; py build.py` (run A) | 68 parts + 24 Wade, 0 fallback, 0 invalid, 133 s | `logs/build.txt` |
| 3A | `py expressive.py` | 15 of 15 free | `logs/expressive.txt` |
| 4A | `py check.py` | 30 PASS / 2 WARN / **1 FAIL** / 1 INFO | `logs/check.txt`, `logs/CHECK_REPORT_runA.md` |
| 5A | `py tools/sensor_views.py` (new, this lane) | bow cones: fender 112.7 + trial pod 25.5 mm3; stern: skeg 2.8 mm3; side: clear, no mount | `logs/sensor_views_A.txt` |
| 2B | `rm -rf out; py build.py` (run B) | 67 parts + 24 Wade, 0 fallback, 0 invalid, 153 s | `logs/buildB.txt` |
| 3B | `py expressive.py` | **15 of 15 free** | `logs/expressiveB.txt` |
| 4B | `py check.py` (run again after keepout; same counts) | **30 PASS / 2 WARN / 1 FAIL / 1 INFO**, rc 1 | `logs/checkB.txt`, `logs/check_final.txt`, `logs/CHECK_REPORT_final.md` |
| 5B | `py keepout.py check` | 137 cells, 8631 samples, **0 blocked**, PASS (2021 s); 17 of 17 named-pose paths FREE | `logs/keepout_plain.txt`, `json/keepout-check-plain.json` |
| 6B | `KO_MARGIN=2 py keepout.py check` | 156 cells, 9828 samples, **0 blocked**, PASS (2213 s) | `logs/keepout_m2.txt`, `json/keepout-margin-0.json` |
| 7B | `py cliff.py` | spec bow sensor cone: fender 102.1 mm3 in sit, stand and tall; outboard clear point (70, 96, 12) needs a bracket | `logs/cliff.txt` |
| 8B | `py tip.py` | worst roller row 21.52 / 24.41 / 21.91 deg (sit / stand / tall), centreline 22.68 / 25.82 / 23.34; model mass 2372 g; PASS | `logs/tip.txt` |
| 9B | `py margin.py` | PASS: H2 free -36 to +41 (6 deg each end), head grid 0 of 2450 blocked, 72 pose perturbations 0 blocked (tuck 8 of 8 free) | `logs/margin.txt` |
| 10B | `py wade_keel.py` | **FAIL**: 4 of 4 screws blocked (front: gait_controller 701.7, foot 135.1, shroud 60.1 mm3; rear: hip roll servo 89.8, shroud 60.1) | `logs/wade_keel.txt` |
| 11B | `py views.py` | 9 SVG line views written | `logs/views.txt` |
| 12B | `py print_guide.py` | PRINT_GUIDE.md: 21 printed parts, about 532 g, about 19 h | `logs/print_guide.txt` |
| 13B | `py tools/sensor_views.py` | see failure F-2, F-1, F-5 | `logs/sensor_views_B.txt`, `json/sensor-views.json` |
| 14B | mech lane's `tools/headwidth.py` | head width 118.6 mm | `logs/headwidth.txt` |
| 15B | mech lane's `tools/pics.py`, `tools/pics_limits.py` | centre-section gap, neck top to head: H2 -30 0.49 mm, +35 0.57 mm; -32 0.14 mm, +37 1.05 mm | `logs/mech_pics.txt`, `logs/pics_limits.txt` |
| 16B | mech lane's `tools/wade_keel_fix.py` (probe, Wade parts not changed) | default (feet not trimmed): rear pair clear; front pair blocked by the feet from the floor (135.1 mm3), clear from above the feet. `FT=3` (feet inner edge at y 13, as the spec's `wade_side_access` says): **all 4 clear** from the floor | `logs/wade_keel_fix.txt`, `logs/wade_keel_fix_FT3.txt` |
| 17 | `py make_all.py` (in `drawings/`), first run | 15 sheets; check 151 passed / **3 failed** (2 were script bugs, see fixes) | `logs/drawings_make_all_first.txt` |
| 18 | `py make_all.py` then `py check.py -v`, after both drawing fixes | 15 sheets, PDF 15 pages; **154 passed / 1 failed / 0 warnings** | `logs/drawings_make_all.txt`, `logs/drawings_check_v.txt` |
| 19 | `py tools/pics.py <out> <three.js root>` (new, this lane) | 3 pictures, 208 to 400 KB each | `logs/pics.txt` |

The full chain, keepout runs included, is `tools/chain.sh`.

### check.py on the candidate (run B): the WARN and FAIL lines

| Status | Check | Result |
|---|---|---|
| FAIL | Assembly `risha_glide_stand_tall.step` re-imports | 260 solids (expected 260), valid, **5.04 MB** (5,044,564 bytes; limit 5e6). Run A: 5,014,219 bytes, also over |
| WARN | Sitting envelope against spec 262 x 204 x 309 | model 262.0 x 200.0 x 308.8; width -4.0 mm. The 200 mm is over the bare side sensor boxes; the brackets are not drawn |
| WARN | Neck sweep over the full N1 x N2 box | 308 of 378 free; pre-existing since revision B; names no proposal. The spine's envelope (keepout) is free |

Neither WARN names an open proposal. The width WARN belongs to open decision 21 (outrigger width) and to the undrawn brackets.

## Does every 3D-model figure in CHANGES.md reproduce?

| CHANGES.md figure | Quoted | This run (run B unless marked) | Reproduces? |
|---|---|---|---|
| check (APPLY step 2) | 32 PASS, 1 WARN, 0 FAIL | 30 PASS, 2 WARN, 1 FAIL | **No.** The mech lane ran its own patch on the revision B spec (width 176, four cliff sensors). With the candidate spec, the width line WARNs and the stand/tall STEP file goes over 5 MB |
| 68 parts, 0 invalid | 68 | run A 68, 0 invalid; run B 67 (trial pod removed), 0 invalid | Yes |
| Driver reaches each keel screw (C-1) | blocked by none | blocked by none | Yes |
| Heights (APPLY) | 308.8 / 315.6 / 318.1 mm | 308.8 / 315.6 / 318.1 mm | Yes |
| Tip, worst roller row (C-14) | 21.50 / 24.39 / 21.89 deg | 21.52 / 24.41 / 21.91 deg | Yes, within 0.02 deg. The model now carries the two side sensors (2372 g against 2370 g) |
| Tip in check.py | 21.5 (model), 21.6 (spec centre of mass) | 21.5 / 21.6 | Yes |
| H2 free span (C-3) | -36 to +41 | -36 to +41 | Yes |
| Head sweep (C-3) | 350 of 350 free | 350 of 350 free | Yes |
| Gap at H2 end stops (C-3) | about 0.5 mm | 0.49 mm / 0.57 mm | Yes |
| Margin grid (C-5) | 0 of 2450 blocked | 0 of 2450 | Yes |
| KO_MARGIN=2 (C-6) | 0 of 9828 blocked | 0 of 9828 | Yes |
| Tuck at -38 (C-7) | 8 perturbations, 0 blocked | 8, 0 blocked | Yes |
| Microphone, fan, tail servo, board, depth sensor, hip servos (C-8 to C-13) | no unlisted overlap | 0 unlisted overlaps; 0 parts outside their shell | Yes |
| Fender 19 g (C-15) | 19 g | check.py estimate 19.2 g (17.2 modelled + 2 g bracket and inserts) | Yes |
| Head width (C-16) | 118.6 mm | 118.6 mm | Yes |
| Side sensors clear sitting, standing, tall (C-17, R-6) | clear | clear; face 12.0 / 34.0 / 52.1 mm above the floor | Yes. **But they have no mount (F-1)** |
| Fender in the bow cone (C-46, R-7) | 112.7 mm3 | run A 112.7 mm3; run B 102.1 mm3 | Yes in run A. Run B is lower because the pod pocket is no longer cut into the fender. Still blocked |
| Trial pod in the bow cone (R-7) | 25.5 mm3 | run A 25.5 mm3 | Yes |
| Width over outriggers (C-18, R-8) | 204 mm (estimate) | 176 shell, 200 over the bare sensor boxes | **Cannot reproduce**: no brackets in the model |
| Wade keel (C-1) | rev C pattern blocked on the unchanged Wade model; four Wade-side changes clear it | 4 of 4 blocked; with the four changes (FT=3) all clear | Yes. Not built into the Wade model |
| Expressive (APPLY) | all free | 15 of 15 | Yes |
| Masses (C-31) | roll-up 2372 g, design 2515 g | budgets.py 2372 / 2515; tip.py model 2372 g | Yes |

## Failures (each with a suggested fix)

**F-1. The side cliff sensors have no mount, so the width cannot be checked.**
- Evidence:
  - `tools/sensor_views.py`: for `cliff_side_left` and `cliff_side_right` at (80, +/-96, 12), no chassis part lies within 3 mm above the face.
  - The sensors' view is clear in all poses.
  - `check.py` width: model 200.0 against spec 204 (WARN).
  - `drawings/check.py`: "geometry overall width: spec 204, CAD 176" (FAIL).
  - No drawing sheet shows the side sensors: `grep cliff_side` finds them in none of the 15 SVGs.
  - The two brackets are in the spec only as 3 g of not-modelled mass.
- Suggested fix:
  - Draw a PETG bracket from the fender or hull beside each drive wheel (APPLY step 2 item 3). Keep it inside `cliff.py`'s clear "outboard" set: the closest clear point is (70, 96, 12) and the spec point is (80, 96, 12). Keep the 9 x 9 x 4 mm sensor body clear of the wheel over the hip range.
  - Then rerun `check.py`, `cliff.py` and `tools/sensor_views.py`, and the drawing set.
  - Correct `envelope_mm.width` (204 is an estimate) if the measured width differs by more than 2 mm, and the 5 g allowance if it differs by more than 2 g.
  - Add the side pair to sheets 01, 05 and 09.

**F-2. The bow cliff sensors look through the fender.**
- Evidence:
  - `tools/sensor_views.py` and `cliff.py`: 102.1 mm3 of fender inside each bow sensor's 25-degree cone, sitting, standing and tall.
  - The column under the sensor centre has fender from z 12.0 to 22.3 mm.
  - The spec note itself says a sight window is needed (C-46).
- Suggested fix: cut a conical sight window, 25 degrees full angle plus about 1 mm clearance, through the fender under each bow sensor (APPLY step 2 item 2). Then `sensor_views.py` and `cliff.py` must report 0 mm3 in all three poses.

**F-3. The stand-and-tall assembly STEP file is over 5 MB.**
- Evidence: `check.py` FAIL. 5,044,564 bytes (run B), 5,014,219 bytes (run A). The limit is 5,000,000 bytes, which is also the project's file-size rule. The mech lane's file was 5.00 MB with four cliff sensors. The candidate spec's two extra sensors (4 more solids over the two poses) pushed it over.
- This is a packaging fault, not a design fault. I did not change the export settings: that would mean tuning the output to pass, and the choice belongs to the CAD owner.
- Suggested fix, one of:
  - Write the tall pose to its own file. Each file stays under 5 MB, but the total grows by about 4.7 MB (params `step._poses_note`).
  - Write the six small sensor boards as one solid in the assemblies.
  - Raise `step.edge_approx_tol` from 0.08 mm, after checking that the re-imported volumes stay within the current 1.2%.

**F-4. The Wade model still blocks all four keel screws.**
- Evidence:
  - `wade_keel.py` FAIL, 4 of 4 blocked.
  - The new spec rule `keel_interface.mechanical.wade_side_access` asks for a clear 8 mm column on every undercarriage.
  - `wade_keel_fix.py` with `FT=3` (all four changes the spec lists): all 4 clear from the floor. Without the feet change, the front pair is still blocked by the feet (135.1 mm3).
- Suggested fix: build the four changes into `risha_cad/wade.py`:
  - 9 mm holes in the pelvis deck and shroud;
  - two 10 mm holes in the gait controller board at (+40, +/-8);
  - the hip roll servos 1.5 mm further outboard;
  - the feet's inner edges at y +/-13.
  Then rerun `wade_keel.py`.
- The Wade model is an outline, so this proves access only on boxes.

**F-5. The stern skid clips the rear cliff sensors' view (pre-existing).**
- Evidence: `tools/sensor_views.py`: 2.8 mm3 of `stern_skeg` inside each stern sensor's cone, in every pose. The material sits at z 18.8 to 22.3 mm, about 1 mm off the axis. The block threshold is the same as `cliff.py`'s (0.05 mm3).
- The stern sensor position (-118, +/-28, 24) is unchanged since revision B. Nothing in revision C caused this, and no revision C check looked at it.
- Suggested fix: chamfer or notch the skeg's aft edge by about 2 mm under each stern sensor. Then rerun `sensor_views.py`.

## Script fixes made (both appended to `design/rev-c/proposals/mech_cad.diff`)

The original diff is kept byte for byte as the first 56,981 bytes; a copy is in `scratchpad/revc/prove-cad/mech_cad.diff.orig`. The two hunks are also in `evidence/prove-cad/tools/s06.diff` and `s02.diff`.

Replay check: the updated diff applies cleanly (13 files) to a fresh copy of the official `cad/` and `drawings/`. Every patched file then matches the private copy. The one difference is `params.json glide.cliff_trial_pair`, which is the APPLY.md merge-lane item and is not in the diff.

1. **`drawings/risha_draw/s06_keel.py`** (sheet 06, keel plate):
   - The bolt-pattern dimensions were hard-coded for a rectangle at (+/-40, +/-25). With the trapezoid pattern, the "80" dimension pointed at a hole that no longer exists (FAIL: "M4 (+40, -25) does not evaluate"). The "16" dimension was drawn across the rear pair and measured 50 on the CAD (FAIL).
   - The dimensions now come from the spec positions:
     - x 80 between the front and rear holes;
     - `y_rear` 50 across the rear pair;
     - `y` 16 across the front pair.
   - Each dimension keeps its CAD measurement (`data-cad`).
   - Sheet 06 now passes, and I checked the sheet by eye.
2. **`drawings/risha_draw/s02_exploded.py`** (parts list):
   - `qty()` read the quantity from the name suffix, so `cliff_sensors_x4` was listed as 4. The spec part holds six sensors, and the name is kept on purpose (R-18).
   - It now counts the `cliff_*` rows in the sensor table: the list shows 6.
   - `drawings/check.py` did not catch this.

No check threshold, tolerance or model value was changed. No check was loosened. Two new probe scripts were added; they are not part of the package and were not added to the diff:
- `tools/sensor_views.py` (the view cone of every spec cliff sensor, and whether anything holds it);
- `tools/pics.py`.

## Drawing set (run B, after the fixes)

- 15 sheets and a 15-page PDF.
- `check.py -v`: 154 passed, 1 failed (overall width, F-1), 0 warnings.
- Title-block revision C, and `layout.json` revision C.
- Numbers seen on the sheets:
  - neck envelope "-46 to +73", "at most 106";
  - T1 109.5;
  - head width 118.6;
  - fender 19 g;
  - cliff sensors qty 6, 6 g;
  - width text 204 (the spec value).
- The tuck -38 is not printed on any sheet (sheet 03 has no tuck row).
- APPLY.md's sheet expectations not met:
  - no side sensor positions, outriggers or fender window on sheet 01, 05 or 09 (F-1, F-2);
  - the parts list shows the cliff part's 6 g, not "6 + 5 g".

## Pictures (`evidence/prove-cad/`, made by `tools/pics.py` with the package's three.js renderer)

- `revc_three_quarter_front.png` (400 KB): sitting, exterior parts. The side sensors are not exterior parts, so they are not shown.
- `revc_head_cutaway.png` (278 KB): the package's cutaway scene (left halves removed), framed on the head and neck top. It shows the 36 mm speaker, the 56 mm microphone board, the H2 and H3 servos and the head cradle.
- `revc_underside_keel.png` (208 KB): seen from below, with the battery removed as the swap procedure does.
  - The four keel screws are drawn as pale cyan M4 heads (7 x 3 mm) at the spec pattern. They are not CAD parts, so I added them in the picture only. All four show through the hull's driver holes.
  - The floating side sensor boxes are visible outboard of the wheels (F-1).

## What I did not do

- I did not draw the fender windows, the side brackets or the Wade-side changes. These are design changes; this lane reports them.
- I did not change the STEP export settings (F-3).
- I did not run `render.py` (the package's 13 standard renders). I made the three project pictures instead.
- I did not update `cad/SPEC_ISSUES.md`, `README.md`, `VERIFICATION.md` or the drawings' text documents.
- I did not commit anything.
- Nothing here was tested on hardware.
- Run A was checked only with `build`, `expressive`, `check` and the sensor probe. The keepout and the other heavy runs were done on run B only.
