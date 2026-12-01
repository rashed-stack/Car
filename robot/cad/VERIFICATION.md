# Verification

Everything below was run in the build container (Linux x86-64, no GPU, no display) on 2026-12-01. The outputs are copied from the logs of the last clean run (`out/` deleted first); long lines are cut at 230 characters and marked `...`. **Nothing was tested on hardware, and nothing was printed.**

Environment for the runs: Python 3.13 virtual environment with cadquery 2.8.0, trimesh 5.2.2, numpy, scipy, shapely 2.2.0, manifold3d, pillow; Node with Playwright and Chromium (software WebGL); three.js 0.170 in a scratch directory. `RISHA_TMP`, `RISHA_SCRATCH` and `RISHA_THREE_ROOT` pointed at the scratch directory so that caches stay out of the repository.

## 1. `python build.py`

```
Building the default robot (duck core on Glide), sitting reference pose
  torso             5 parts   12.5 s
  tail              1 parts    0.1 s
  tub               4 parts    3.6 s
  fenders           2 parts    0.5 s
  skeg              1 parts    1.1 s
  bumper            1 parts    0.3 s
  head             18 parts   10.5 s
  neck              9 parts    0.3 s
  torso internals  10 parts    0.2 s
  glide            15 parts    0.7 s
  default robot: 66 parts exported  (41 s)
  assembly risha_glide_sit.step: 4.61 MB  (46 s)
  assembly risha_glide_stand_tall.step: 4.80 MB  (47 s)
  GLB: 1.68 MB at tolerance 0.16 mm / 0.35 rad  (48 s)
  Wade kit: 24 parts exported  (49 s)
  Wade assembly: 3.77 MB  (50 s)
Done: 66 parts (+24 Wade), 0 fallback log entries, 0 invalid solids , 50 s

real	0m52.688s
user	1m12.736s
sys	0m4.345s
```

Result: 66 default-robot parts and 24 Wade parts built; no kernel operation fell back (`out/build-log.json` is empty); no invalid solid.

## 2. `python check.py`

```
[PASS] Every part STEP re-imports as valid solids with positive volume: 90 STEP files re-imported; 0 problem(s). Largest volume difference between the re-imported STEP and the build solid: 5.56 % (neck_gaiter)
[PASS] Every solid valid in the kernel at build time: 66 parts, 108 bodies; invalid: none
[PASS] Assembly risha_glide_sit.step re-imports: 126 solids (expected 126), valid=True, 4.61 MB
[PASS] Assembly risha_glide_stand_tall.step re-imports: 252 solids (expected 252), valid=True, 4.80 MB
[PASS] Sitting envelope against spec 262 x 176 x 300 (depth x width x height), crest up: model 262.0 x 176.0 x 300.0; differences depth +0.0, width +0.0, height +0.0 mm; crest flat 286.0 against 286
[WARN] Height standing, crest up, against spec 316: model 306.3 mm (difference -9.7); width 176.0, depth 247.8; highest part crest_blade. The spec figure is the sitting height plus the rise at the collar; the model rotates the who ...
[WARN] Height in the tall pose, crest up, against spec 332: model 314.8 mm (difference -17.2); width 176.0, depth 253.4; highest part camera_module. The spec figure is the sitting height plus the rise at the collar; the model rota ...
[PASS] Every printed part fits a 256 x 256 x 256 mm bed: 22 printed parts; largest is torso_shell at [170.0, 138.64, 86.0] mm; not fitting: none
[WARN] Estimated mass of printed, machined and moulded parts against the spec part masses: 23 spec rows compared; sum of estimates 639 g against 830 g in the spec for the same rows. Over 25% off (rows fully modelled): tail -44% (9 ...
[WARN] Overlap between purchased-part envelopes, sitting pose (over 50 mm3): 5 pair(s): stop_button_power_usbc / servo_T1_tail 2715 mm3; servo_T1_tail / fan_and_duct 1800 mm3; power_board / fan_and_duct 1215 mm3; servo_N2_neck_elb ...
[WARN] Overlap between parts on different links, sitting pose (over 50 mm3, intended nestings excluded): 2 pair(s): crest_blade / mic_array 122 mm3; crest_blade / speaker_driver 73 mm3
[INFO] Intended nestings found (listed in params.json): 7 pair(s): servo_H3_head_roll / head_cradle 677 mm3; neck_lower_link / servo_N1_neck_base 619 mm3; servo_N2_neck_elbow / neck_upper_link 595 mm3; servo_H1_head_yaw / wrist_br ...
[WARN] Internal parts that reach outside the outer surface of their shell (over 50 mm3): 8 part(s): camera_module 6085 mm3 outside the head (59%); mic_array 3420 mm3 outside the head (13%); servo_N1_neck_base 1730 mm3 outside the  ...
[WARN] Speaker chamber volume against the 60 cc in the spec: modelled rear compartment: 51.2 cc inside its walls, 29.2 cc after the driver
[WARN] Crest blade against the head shell and head contents at the 5, 35 and 65 degree detents: 5 deg: speaker_driver 865 mm3, mic_array 256 mm3; 35 deg: speaker_driver 340 mm3, mic_array 164 mm3; 65 deg: speaker_driver 73 mm3, mi ...
[PASS] Sitting: belly clearance against spec 6 mm; wheels and pads on the ground: belly 6.0 mm, lowest fixed point 4.9 mm (belly_contact_board), pads 0.00, drive wheels 0.00, tail wheel 0.00
[PASS] Standing: clearance against spec (stern 7.6, amidships 18.3, under pads 18.2 mm): model: hull stern 9.1, amidships 18.3, under the pad centres 18.2, skeg 11.4, lowest fixed point 9.1 mm (glide_tub); pitch 7.01 deg (spec 7.0 ...
[PASS] Tall pose: lowest fixed point at least 4 mm off the ground (the audit's limit): model: hull stern 11.9, amidships 29.0, under pads 34.8, skeg 13.5, lowest fixed point 11.9 mm (glide_tub); pitch 13.34 deg (spec 13.3), collar ...
[WARN] Skeg underside against the spec text 'keeps 15 mm or more in every pose': lowest skeg point: sitting 9.2, standing 11.4, tall 13.5 mm. The modelled skeg starts at the stern (x = -88) with the spec rake (6 mm at x = -72 to 2 ...
[WARN] Wheel and swing arm against the fender over the hip range [-20, 35] deg: clear from -14 to 35 deg; wheel or arm meets the fender at: -20 to -15 deg
[PASS] Wade envelope model with the duck fitted, ready stance: height crest up 456.0 mm against 456 in the spec; kit width 146.0 mm against 150; lowest point 0.00 mm; 24 kit parts drawn; file 3.77 MB. Envelope level only: boxes an ...
[WARN] Head sweep: neck top (upper link, H1 and H2 servos) against the head shell and head contents: 25 of 315 sampled (H1, H2, H3) poses are free of collision. At the reference pose: no contact. Free span through zero with the ot ...
[WARN] N1 sweep: lower neck link and N2 servo against the torso shell, frame and torso contents: free at -50 to +60 deg of range [-50, 85]; first contacts: +65 deg: torso_shell 125 mm3; +70 deg: torso_shell 207 mm3; +75 deg: torso ...
[WARN] N2 sweep: upper link, H1 and H2 servos against the lower link and N2 servo: free at no sample deg of range [-45, 120]; worst at +120 deg: servo_H1_head_yaw / servo_N2_neck_elbow 4080 mm3, servo_H1_head_yaw / neck_lower_link ...
[WARN] Neck sweep: head, bill, crest and neck top against the body, tail, lower neck and ground over N1 x N2 (six head settings): 206 of 336 sampled poses are free of collision; with the head joints at zero 43 of 56 (N1, N2) cells ...
checks: {'PASS': 10, 'WARN': 14, 'FAIL': 0, 'INFO': 1}  (31 s)

real	0m32.457s
user	0m51.320s
sys	0m11.182s
```

Result: 10 pass, 14 findings (WARN), 0 fail, 1 information. Full tables are in `CHECK_REPORT.md` and `out/check-report.json`.

What passed: every part STEP and both Glide assembly STEP files re-import as valid solids with the expected solid counts; sitting envelope 262.0 x 176.0 x 300.0 mm and crest-flat height 286.0 mm match the spec; every printed part fits a 256 mm bed; sitting, standing and tall ground clearances meet the spec figures or the audit limit; the Wade model is 456.0 mm tall with the duck, as in the spec.

What the WARN lines mean: they are findings about the design that the model exposes, not defects in the CAD files. They are explained, with the values used, in `SPEC_ISSUES.md`. The mass WARN is partly the model's own simplification (no bosses, ribs or clutch parts); `CHECK_REPORT.md` has a note against each row.

## 3. `python views.py`

```
  risha_glide_sit_side_left.svg        1.4 s    38730 bytes  {'outline': 64, 'sharp': 678, 'smooth': 26}
  risha_glide_sit_front.svg            0.2 s    24755 bytes  {'outline': 70, 'sharp': 438, 'smooth': 44}
  risha_glide_sit_top.svg              0.3 s    23555 bytes  {'outline': 43, 'sharp': 300, 'smooth': 55}
  risha_glide_sit_rear.svg             0.2 s    41903 bytes  {'outline': 101, 'sharp': 707, 'smooth': 86}
  risha_glide_sit_iso.svg              0.3 s    39260 bytes  {'outline': 64, 'sharp': 437, 'smooth': 83}
  risha_glide_stand_side_left.svg      0.3 s    37872 bytes  {'outline': 64, 'sharp': 661, 'smooth': 26}
  risha_glide_tall_side_left.svg       0.3 s    38151 bytes  {'outline': 75, 'sharp': 669, 'smooth': 25}
  risha_glide_exploded_iso.svg         0.3 s    86345 bytes  {'outline': 133, 'sharp': 612, 'smooth': 135}
  risha_wade_ready_side_left.svg       0.2 s    27247 bytes  {'outline': 48, 'sharp': 579, 'smooth': 20}
```

All nine SVG files were rasterised with headless Chromium and looked at. The largest is 86 kB (limit 2 MB).

## 4. `python render.py`

```
rendered hero_three_quarter_front.png 6.9 s
rendered side_left.png 4.0 s
rendered front.png 4.1 s
rendered top.png 6.8 s
rendered rear_three_quarter.png 4.8 s
rendered standing_three_quarter_front.png 4.1 s
rendered standing_side_left.png 4.0 s
rendered exploded.png 4.0 s
rendered cutaway_left.png 4.8 s
rendered cutaway_three_quarter.png 4.2 s
rendered wade_ready_three_quarter_front.png 4.0 s
real	1m4.473s
```

All eleven PNG files (1760 x 1320, top 1600 x 1600, exploded 1600 x 2160, Wade 1600 x 1980) were looked at. Problems found and fixed during the work: base colours were written as sRGB where glTF expects linear (washed-out first renders); the hemisphere default of the sphere primitive had halved the eye domes and tail-wheel rollers; coarse facets on the head; an open servo window in the hull; a wing outline with wobbles; a stray ground shadow in the exploded view.

## 5. `python print_guide.py`

```
PRINT_GUIDE.md: 22 printed parts, about 541 g, about 19 h (estimates)
```

## 6. Other checks run

- `out/risha_glide.glb` loaded in three.js (GLTFLoader, one test render) and in trimesh: 108 mesh nodes, 45,936 triangles, bounds (-130, -88, 0) to (132, 88, 300) mm.
- Kinematics against the spec: seated hip angle -10.08 deg; stand pitch 7.01 deg, collar rise 16.1 mm; tall pitch 13.34 deg, collar rise 29.2 mm (spec: 7.0 / 16.1 / 13.3 / 29.3).
- Repository hygiene, from `du` and `ls` after the run:

```
25M  .
1677832 out/risha_glide.glb
4613636 out/risha_glide_sit.step
4804935 out/risha_glide_stand_tall.step
3766222 out/risha_wade_ready.step
0
```

The last line is the number of files over 5 MB (none). The two largest files are the assembly STEP files at 4.6 and 4.8 MB.

## Not tested, and why

- **Hardware**: nothing printed, machined, assembled or measured. Every fit, clearance and mass figure is from the model.
- **Other CAD programs**: the STEP files were re-imported only with the kernel that wrote them (OpenCascade through CadQuery). They are written without parametric curves, with rounded reals and re-approximated intersection curves, so a first import elsewhere should be checked.
- **Slicing**: no slicer was run. Print times and filament masses in `PRINT_GUIDE.md` are estimates from volume.
- **Exact interference volumes**: overlaps and sweeps are computed on triangle meshes (0.04 mm tolerance) with a mesh boolean library, not on the exact solids.
- **Soft parts**: the knit sleeve and gaiters are drawn as rigid envelopes and left out of the collision checks.
- **Sweep density**: the neck and head sweep is a coarse grid (2.5 to 10 deg steps one joint at a time, 315 head poses, 336 neck poses). Contacts between grid points can be missed.

## Dropped or reduced, in priority order

- Standing and tall assemblies are one STEP file with two sub-assemblies instead of two files, to stay inside the file-size and directory-size limits.
- Kernel shelling and kernel fillets on the lofted body were dropped after they failed; walls are made by cutting an inner offset copy, and the body ends are rounded with extra loft stations.
- Hidden-line views use the polygonal algorithm (polylines), not the exact one (arcs and splines).
- Screw bosses, insert pockets, clutches, the crest cam, the crown mesh and cooling intake slots are not modelled. Four internal parts are placeholders.
- The Wade kit is an envelope model only: one STEP, one render, one side view.
- A transparent-shell render was not made; the two cutaway renders cover the internals.
