# Verification (revision B)

Everything below was run in the build container (Linux x86-64, 4 cores, no GPU, no display) on 2026-12-03, against `design/spec.json` revision B. `out/` was moved away first, so every output is from this run. Long lines are cut at 230 characters and marked `...`. **Nothing was tested on hardware, and nothing was printed.**

Environment: Python 3.13 virtual environment with cadquery 2.8.0, trimesh, numpy, scipy, shapely, manifold3d, pillow; Node with Playwright and Chromium (software WebGL); three.js 0.170 in a scratch directory. `RISHA_TMP`, `RISHA_SCRATCH` and `RISHA_THREE_ROOT` pointed at a scratch directory so that caches stay out of the repository.

## 0. What changed in the package

The sources were brought up to the revision B working copy (`design/rev-b/cad`): `check.py`, `params.json`, `risha_cad/core.py`, `duck.py`, `export.py`, `kin.py`, and the two new scripts `expressive.py` and `keepout.py`. The spec path in `core.py` points at `design/spec.json` (the working copy pointed at its own copy). `diff -rq cad design/rev-b/cad -x out -x __pycache__` afterwards lists only the documents, `print_guide.py` (not in the working copy) and three intended differences:

- `risha_cad/core.py`: the spec path.
- `render.py`: two new views, `tall_three_quarter_front` and `tall_side_left`.
- `check.py`: a report-only section that copies the `expressive.py` and `keepout.py` results into `CHECK_REPORT.md`. No check was added, removed or changed; the results of this run are identical line for line before and after the edit.
- `print_guide.py` adds the revision B silicone cap on the bill tip (spec `bill` row) to the guide.

## 1. `python build.py` (full build, with the Wade model)

```
Building the default robot (duck core on Glide), sitting reference pose
  torso             5 parts   10.9 s
  tail              1 parts    0.0 s
  tub               4 parts    3.1 s
  fenders           2 parts    0.5 s
  skeg              1 parts    1.2 s
  bumper            1 parts    0.3 s
  head             19 parts   14.3 s
  neck              9 parts    0.3 s
  torso internals  10 parts    0.1 s
  glide            15 parts    0.6 s
  default robot: 67 parts exported  (45 s)
  assembly risha_glide_sit.step: 4.78 MB  (52 s)
  assembly risha_glide_stand_tall.step: 4.97 MB  (56 s)
  GLB: 1.72 MB at tolerance 0.16 mm / 0.35 rad  (58 s)
  Wade kit: 24 parts exported  (60 s)
  Wade assembly: 3.95 MB  (63 s)
Done: 67 parts (+24 Wade), 0 fallback log entries, 0 invalid solids , 63 s

real	1m6.298s
user	1m31.814s
sys	0m9.208s
```

Result: 67 robot parts and 24 Wade parts; no kernel operation fell back (`out/build-log.json` is empty); 0 invalid solids. The working copy gave 67 parts with `--no-wade`; the Wade model was built here for the first time since revision A.

Wade assembly re-import (a short script with the same kernel; `check.py` re-imports every part file and the two Glide assemblies, but only measures this one):

```
risha_wade_ready.step: 131 solids, 0 invalid, compound valid; bounding box z 0.00 to 464.77 mm, x -130.0 to 132.0, y -73.0 to 73.0
```

## 2. `python check.py`

```
[PASS] Every part STEP re-imports as valid solids with positive volume: 91 STEP files re-imported; 0 problem(s). Largest volume difference between the re-imported STEP and the build solid: 1.20 % (neck_gaiter)
[PASS] Every solid valid in the kernel at build time: 67 parts, 111 bodies; invalid: none
[PASS] Assembly risha_glide_sit.step re-imports: 129 solids (expected 129), valid=True, 4.78 MB
[PASS] Assembly risha_glide_stand_tall.step re-imports: 258 solids (expected 258), valid=True, 4.97 MB
[PASS] Sitting envelope against spec 262 x 176 x 309 (depth x width x height), crest up: model 262.0 x 176.0 x 308.8; differences depth +0.0, width +0.0, height -0.2 mm; crest flat 290.0 against 290
[PASS] Height standing, crest up, against spec 316: model 315.6 mm (difference -0.4); width 176.0, depth 247.8; highest part crest_blade. The spec figure is the sitting height plus the rise at the collar; the model rotates the who ...
[PASS] Height in the tall pose, crest up, against spec 318: model 318.1 mm (difference -0.1); width 176.0, depth 252.8; highest part crest_blade. The spec figure is the sitting height plus the rise at the collar; the model rotates ...
[PASS] Every printed part fits a 256 x 256 x 256 mm bed: 22 printed parts; largest is torso_shell at [170.0, 138.64, 86.0] mm; not fitting: none
[PASS] Estimated mass of printed, machined and moulded parts against the spec part masses: 23 spec rows compared; sum of estimates 716 g (of which 82 g are items the spec rows name as not modelled) against 778 g in the spec for th ...
[PASS] Overlap between purchased-part envelopes, sitting pose (over 50 mm3): 0 pair(s): none
[PASS] Overlap between parts on different links, sitting pose (over 50 mm3, intended nestings excluded): 0 pair(s): none
[INFO] Intended nestings found (listed in params.json): 6 pair(s): servo_H3_head_roll / head_cradle 679 mm3; neck_lower_link / servo_N1_neck_base 619 mm3; servo_N2_neck_elbow / neck_upper_link 619 mm3; servo_H2_head_pitch / head_c ...
[PASS] Internal parts that reach outside the outer surface of their shell (over 50 mm3): 0 part(s): none
[PASS] Speaker chamber volume against the 60 cc in the spec: modelled rear compartment: 81.5 cc inside its walls, 61.4 cc after the driver
[PASS] Crest blade against the head shell and head contents at the 5, 35 and 65 degree detents: 5 deg: free; 35 deg: free; 65 deg: free. Crown reference line 31.0 deg below horizontal (see SPEC_ISSUES.md)
[PASS] Sitting: belly clearance against spec 6 mm; wheels and pads on the ground: belly 6.0 mm, lowest fixed point 4.9 mm (belly_contact_board), pads 0.00, drive wheels 0.00, tail wheel 0.00
[PASS] Standing: clearance against spec (stern 7.6, amidships 18.3, under pads 18.2 mm): model: hull stern 9.1, amidships 18.3, under the pad centres 18.2, skeg 11.4, lowest fixed point 9.1 mm (glide_tub); pitch 7.01 deg (spec 7.0 ...
[PASS] Tall pose: lowest fixed point at least 4 mm off the ground (the audit's limit): model: hull stern 11.7, amidships 28.0, under pads 33.3, skeg 13.3, lowest fixed point 11.7 mm (glide_tub); pitch 12.76 deg (spec 12.8), collar ...
[PASS] Skeg underside against the spec clearance_mm (sitting 9.2, standing 11.4, tall 13.3; at least 4 mm): lowest skeg point: sitting 9.2, standing 11.4, tall 13.3 mm
[PASS] Wheel and swing arm against the fender over the hip range [-14, 35] deg: clear from -14 to 35 deg; wheel or arm meets the fender at: nowhere
[PASS] Wade envelope model with the duck fitted, ready stance: height crest up 464.8 mm against 465 in the spec; kit width 146.0 mm against 150; lowest point 0.00 mm; 24 kit parts drawn; file 3.95 MB. Envelope level only: boxes an ...
[PASS] Head sweep: neck top (upper link, H1 and H2 servos) against the head shell and head contents: 350 of 350 sampled (H1, H2, H3) poses are free of collision. At the reference pose: no contact. Free span through zero with the o ...
[PASS] N1 sweep: lower neck link and N2 servo against the torso shell, frame and torso contents: free at -50 to +75 deg of range [-50, 75]; first contacts: none
[PASS] N2 sweep: upper link, H1 and H2 servos against the lower link and N2 servo: free at -45 to +90 deg of range [-45, 90]; worst at -45 deg: none
[WARN] Neck sweep: head, bill, crest and neck top against the body, tail, lower neck and ground over N1 x N2 (six head settings): 310 of 378 sampled poses are free of collision; with the head joints at zero 56 of 63 (N1, N2) cells ...
checks: {'PASS': 23, 'WARN': 1, 'FAIL': 0, 'INFO': 1}  (28 s)
```

Result: **23 pass, 1 finding (WARN), 0 fail, 1 information.** Revision A gave 10 pass and 14 WARN.

Difference from the working copy (22 pass, 1 WARN, 0 fail): the extra PASS is the Wade check (height 464.8 mm against 465), which the working copy skipped because it was built with `--no-wade`. Every other line has the same figures as `design/rev-b/evidence/final/cad-check-stdout.txt`.

The one WARN is the combined neck map: 310 of 378 sampled (N1, N2, head) combinations over the full joint ranges are free. It is a map, not a fault in the files. Each joint alone is free over its whole range. The spine refuses targets outside its safe range in normal builds, and section 4 finds that range free. The check was not changed.

## 3. `python expressive.py`

```
neutral                FREE  
attention              FREE  
listening              FREE  
thinking               FREE  
doubt                  FREE  
scrutiny_side_on       FREE  
look_up                FREE  
look_down              FREE  
nod                    FREE  
head_shake             FREE  
sleepy_droop           FREE  
preen_left             FREE  
preen_right            FREE  
knock                  FREE  
tuck                   FREE  
expressive poses: 15 of 15 free

real	0m4.252s
user	0m5.170s
sys	0m0.667s
```

Result: 15 of 15 named poses inside the controller clamp and free of collision, as in the working copy. The knock pose puts the soft bill tip on the surface 169.2 mm ahead of the origin (spec "about 169").

## 4. `python keepout.py check` (three parts side by side, `KO_PART=0/3`, `1/3`, `2/3`)

```
envelope part 0/3: 49 cells, 3087 samples, 0 blocked
neutral -> neutral                inside envelope True  straight path FREE 
neutral -> attention              inside envelope True  straight path FREE 
neutral -> listening              inside envelope True  straight path FREE 
neutral -> thinking               inside envelope True  straight path FREE 
neutral -> doubt                  inside envelope True  straight path FREE 
neutral -> scrutiny_side_on       inside envelope True  straight path FREE 
neutral -> look_up                inside envelope True  straight path FREE 
neutral -> look_down              inside envelope True  straight path FREE 
neutral -> nod                    inside envelope True  straight path FREE 
neutral -> head_shake             inside envelope True  straight path FREE 
neutral -> sleepy_droop           inside envelope True  straight path FREE 
neutral -> preen_left             inside envelope False straight path FREE 
neutral -> preen_right            inside envelope False straight path FREE 
neutral -> knock                  inside envelope False straight path FREE 
neutral -> tuck                   inside envelope False straight path FREE 
neutral -> persona_working_frame  inside envelope True  straight path FREE 
neutral -> persona_working_frame_b inside envelope True  straight path FREE 
keepout check part 0/3: PASS (449 s)
envelope part 1/3: 48 cells, 3024 samples, 0 blocked
keepout check part 1/3: PASS (428 s)
envelope part 2/3: 48 cells, 3024 samples, 0 blocked
keepout check part 2/3: PASS (431 s)
```

Result: 145 (N1, N2) cells x 63 head settings = 9,135 samples, each also with the tail at both ends of its clamp: **0 blocked**, as in the working copy. Every named pose inside the safe range has a free straight path from neutral; tuck, preen and knock are outside it (they run as spine sequences) and their straight paths from neutral are free too. About 7.5 minutes per part on one core each. `keepout.py map` was not re-run.

## 5. Wade envelope model: heights and mass

Measured from the rebuilt model with short scripts that use the package's own meshes and joint transforms.

| Figure | Model | Spec (`undercarriages.wade`) | Note |
|---|---|---|---|
| Height, ready stance, crest up | 464.8 mm | 465 | agrees |
| Height, ready stance, crest flat | 446.0 mm | 446 | agrees |
| Height, walking carriage (neck lowered), crest up / flat | not measurable | 406 / 392 | the walking neck pose is not defined; SPEC_ISSUES B2 |
| Kit width | 146.0 mm | 150 | inside |
| Lowest point (feet) | 0.00 mm | on the ground | |
| Kit mass: 24 drawn rows | 1226.3 g | 1222 g for the same rows | keel plate 38.3 g modelled against 34 g |
| Kit mass with the 6 rows not drawn (150 g) | 1376.3 g | 1372 g | +4.3 g (+0.3%) |
| With the duck (spec core 1072 g) | 2448 g roll-up, 2644 g design | 2444 / 2640 g | under the 2800 g cap |

Other heights with the Wade carriage, crest up / crest flat: tuck 434.5 / 423.7 mm; preen 431.5 / 430.9 mm; look down 486.6 / 458.5 mm. Sitting on Glide, the tallest named pose is look down at 330.6 mm crest up (SPEC_ISSUES B3).

Mass here means: purchased Wade parts at their spec mass (the envelope model does not weigh them) and the one machined part (keel plate) from its modelled volume. It is an estimate, not a weighing.

## 6. `python views.py`

```
  risha_glide_sit_side_left.svg        1.9 s    39717 bytes  {'outline': 65, 'sharp': 718, 'smooth': 31}
  risha_glide_sit_front.svg            0.3 s    24955 bytes  {'outline': 74, 'sharp': 433, 'smooth': 50}
  risha_glide_sit_top.svg              0.4 s    22060 bytes  {'outline': 45, 'sharp': 232, 'smooth': 59}
  risha_glide_sit_rear.svg             0.3 s    41989 bytes  {'outline': 100, 'sharp': 709, 'smooth': 104}
  risha_glide_sit_iso.svg              0.3 s    40287 bytes  {'outline': 60, 'sharp': 438, 'smooth': 86}
  risha_glide_stand_side_left.svg      0.2 s    38912 bytes  {'outline': 64, 'sharp': 700, 'smooth': 31}
  risha_glide_tall_side_left.svg       0.2 s    39495 bytes  {'outline': 76, 'sharp': 708, 'smooth': 30}
  risha_glide_exploded_iso.svg         0.3 s    87947 bytes  {'outline': 130, 'sharp': 641, 'smooth': 134}
  risha_wade_ready_side_left.svg       0.2 s    28209 bytes  {'outline': 48, 'sharp': 620, 'smooth': 25}

real	0m6.656s
user	0m7.064s
sys	0m0.293s
```

## 7. `python render.py`

```
rendered hero_three_quarter_front.png 3.9 s
rendered side_left.png 1.6 s
rendered front.png 1.5 s
rendered top.png 2.3 s
rendered rear_three_quarter.png 2.0 s
rendered standing_three_quarter_front.png 1.6 s
rendered standing_side_left.png 1.6 s
rendered tall_three_quarter_front.png 1.6 s
rendered tall_side_left.png 1.6 s
rendered exploded.png 2.3 s
rendered cutaway_left.png 2.4 s
rendered cutaway_three_quarter.png 1.8 s
rendered wade_ready_three_quarter_front.png 2.0 s

real	0m39.661s
user	0m12.755s
sys	0m0.879s
```

All thirteen PNG files were looked at (1760 x 1320; top 1600 x 1600; exploded 1600 x 2160; Wade 1600 x 1980). The eleven file names of revision A are kept; `tall_three_quarter_front` and `tall_side_left` are new. What was checked by eye:

- Same duck: `side_left`, `hero_three_quarter_front` and `cutaway_left` were put beside the revision A renders. Same body, neck, bill, eyes and crest; the head is a little longer and taller at the back.
- Cutaway: nothing sticks out of the head (in revision A the camera board and microphone board stuck out of the crown). This matches the check: 0 internal parts outside their shell.
- Wheels on the ground in every pose: sitting drive and tail wheels at 0.00 mm; standing drive wheels -0.01 mm and tail wheel 0.07 mm; tall -0.01 and 0.14 mm (`check.py` clearance table). The Wade feet are at 0.00 mm.

## 8. `python print_guide.py`

```
PRINT_GUIDE.md: 22 printed parts, about 536 g, about 19 h (estimates)
```

Filament mass and print time are estimates from modelled volume; no slicer was run. Revision A's guide said about 541 g and 19 h.

## 9. Other checks run

- `out/risha_glide.glb` loaded in trimesh: 111 mesh nodes, 46,846 triangles, bounds (-130, -88, 0) to (132, 88, 308.8) mm.
- Kinematics against the spec: seated hip angle -10.08 deg; stand pitch 7.01 deg, collar rise 16.2 mm; tall (hip 33 deg) pitch 12.76 deg, collar rise 28.3 mm (spec: 7.0 / 16.1 / 12.8 / 28.3).
- Repository hygiene: package 26 MB, `out/` 25 MB; no file over 5 MB. Largest files: `risha_glide_stand_tall.step` 4,973,249 bytes, `risha_glide_sit.step` 4,777,293 bytes, `risha_wade_ready.step` 3,948,428 bytes, `risha_glide.glb` 1,718,668 bytes. Caches stay outside the repository (`out/_tmp/` is ignored by git).

## Not tested, and why

- **Hardware**: nothing printed, machined, assembled or measured. Every fit, clearance and mass figure is from the model.
- **Other CAD programs**: the STEP files were re-imported only with the kernel that wrote them (OpenCascade through CadQuery). A first import elsewhere should be checked.
- **Slicing**: no slicer was run. Print times and filament masses in `PRINT_GUIDE.md` are estimates.
- **Exact interference volumes**: overlaps and sweeps use triangle meshes (0.04 mm tolerance) and a 50 mm3 threshold, not the exact solids.
- **Sampling**: the neck and head checks are sampled grids (safe range: N1 every 10 deg, N2 every 5 deg, 63 head settings per cell). A thin collision between samples cannot be ruled out.
- **Soft parts**: the knit sleeve and gaiters are rigid envelopes and are left out of the collision checks. The silicone bill cap and the camera shutter slide are not modelled.
- **Wade walking-carriage heights**: not measurable until the spec defines the walking neck pose.

## What a bench test must confirm

These are assumptions in the model that only real parts can settle:

1. Servo sizes and output shaft positions (H1 and H3 are drawn with the shaft in the middle; H2 with it 9.5 mm from one end), and that the neck and head clear each other as sampled; the week-2 neck rig should run the named poses and the edges of the safe range.
2. The split camera module (10 mm lens head plus a separate bridge board, 3 g + 5 g) and its 90 degree view cone through the 10 mm window: no listing has been chosen.
3. The speaker chamber: 61.4 cc net in the model; the sound gates in the spec decide whether it is enough.
4. Masses: every printed-part mass is an estimate from volume; weigh the tub (98 g in the spec, 76.4 g modelled) and the head shells first.
5. Print fit: wall thickness, the head-shell split, clearances around the servo horns and the chin and neck gaiters.
6. Wade: everything; the kit is drawn as boxes at the spec positions.

## Dropped or reduced

- Standing and tall assemblies are one STEP file with two sub-assemblies, to stay under 5 MB.
- Kernel shelling and fillets on the lofted body were dropped in revision A after they failed; walls are cut from an inner offset copy.
- Hidden-line views use polylines, not arcs.
- Screw bosses, insert pockets, clutches, the crest cam, the camera shutter, the crown mesh and cooling slots are not modelled. Four internal parts are placeholders.
- The Wade kit is an envelope model only: one STEP, one render, one side view.
