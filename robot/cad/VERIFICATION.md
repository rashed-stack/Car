# Verification (revision C; revision B record kept below)

The first section was run on 2026-12-16 in a private copy of the repository, against `design/spec.json` revision C (sha256 `7c9fa276442d314586af05a4d58c400a8ea370070bc9c825b1998711a2ce1059`), following the install guide `design/rev-c/APPLY.md` step 2 exactly as written:
- Linux x86-64, 4 cores shared with other work, no GPU, no display. Every heavy step under `nice -n 19`, one at a time.
- `out/` was not deleted first: `build.py` rewrote every file it makes, and the other steps rewrote theirs (the run order is below).
- Python 3.13.18, cadquery 2.8.0, trimesh 5.2.2, numpy 2.5.5; Node 22.23.5 with Playwright and Chromium (software WebGL); three.js in a scratch directory.
- Long lines are cut and marked `...`.

**Nothing was tested on hardware, and nothing was printed.** What revision C changed and why: `../design/rev-c/CHANGES.md`, rows C-1 to C-16 (mechanical) and C-53 to C-57 (outriggers, sight windows, STEP writer, Wade). The revision B record (2026-12-03) follows this section for history; its numbers are revision B numbers.

## Revision C run, 2026-12-16

### What changed in the package

From `design/rev-c/proposals/mech_cad.diff` and `auditfix_cad.diff` (APPLY step 2):
- `params.json`; `risha_cad/body.py`, `core.py`, `duck.py`, `glide.py`, `model.py`, `wade.py`; `check.py` (audit A6, A13); `keepout.py` (`KO_MARGIN`).
- New scripts: `cliff.py`, `tip.py`, `margin.py`, `wade_keel.py`.

Made in this install (not in the guide's diffs):
- `render.py`: a new `underside` view, because APPLY step 2 asks for `python render.py underside cutaway_left` and revision B's `render.py` had no such view. Sitting, seen from straight below; the parts the battery swap removes first are left out; the four keel screws (not CAD parts) are drawn at the spec bolt pattern. No check reads it.
- `README.md`, `SPEC_ISSUES.md`, this file, and the regenerated `CHECK_REPORT.md` and `PRINT_GUIDE.md`.

### Commands, in order, and results

```
$ patch -p1 --dry-run < design/rev-c/proposals/mech_cad.diff      16 "checking file" lines, exit 0
$ patch -p1           < design/rev-c/proposals/mech_cad.diff      16 files patched, exit 0
$ patch -p1           < design/rev-c/proposals/auditfix_cad.diff  patching file cad/check.py, exit 0
$ cd cad && python build.py && python views.py && python check.py && python expressive.py && python cliff.py && python tip.py && python margin.py && cd ..
    build 95 s, views 6 s, check 53 s, expressive 4 s, cliff 27 s, tip 3 s, margin 65 s; every exit 0
$ KO_MARGIN=2 python cad/keepout.py check                         exit 0, 872 s
$ python cad/wade_keel.py                                         exit 0, 3 s
```

After the guide's commands, to bring the tracked outputs to revision C (see "Differences from the guide" below):

```
$ cd cad
$ KO_PART=0/3 python keepout.py check; KO_PART=1/3 ...; KO_PART=2/3 ...   each exit 0; 251, 246, 196 s
$ python check.py                                                         exit 0, 45 s
$ python render.py underside cutaway_left                                 exit 0, 11 s
$ python render.py                                                        exit 0, 38 s
$ python print_guide.py                                                   exit 0, 1 s
```

### `build.py`

```
  default robot: 67 parts exported  (68 s)
  assembly risha_glide_sit.step: 4.15 MB  (78 s)
  assembly risha_glide_stand_tall.step: 4.32 MB  (83 s)
  GLB: 1.86 MB at tolerance 0.16 mm / 0.35 rad  (85 s)
  Wade kit: 24 parts exported  (88 s)
  Wade assembly: 3.31 MB  (91 s)
Done: 67 parts (+24 Wade), 0 fallback log entries, 0 invalid solids , 92 s
```

As the guide expects: 67 parts + 24 Wade, 0 invalid solids, 4.15 / 4.32 / 3.31 MB, all under 5 MB. `out/risha_glide.glb` loaded in trimesh: 113 mesh nodes, 50,186 triangles, bounds (-130.0, -102.2, 0) to (132.0, 102.2, 308.8) mm. `out/` is 24 MB without the ignored cache `out/_tmp/`; no tracked file is over 5 MB.

### `check.py` (the second run, after the plain keepout run)

```
[PASS] Every part STEP re-imports as valid solids with positive volume: 91 STEP files re-imported; 0 problem(s) ...
[PASS] Every solid valid in the kernel at build time: 67 parts, 113 bodies; invalid: none
[PASS] Assembly risha_glide_sit.step re-imports: 130 solids (expected 130), valid=True, 4.15 MB
[PASS] Assembly risha_glide_stand_tall.step re-imports: 260 solids (expected 260), valid=True, 4.32 MB
[PASS] Sitting envelope against spec 262 x 204 x 309 (depth x width x height), crest up (PASS within 1.5 mm, FAIL over 3 mm): model 262.0 x 204.4 x 308.8 ...
[PASS] Height standing, crest up, against spec 316: model 315.6 mm (difference -0.4); width 204.4, depth 247.8 ...
[PASS] Height in the tall pose, crest up, against spec 318: model 318.1 mm (difference -0.1); width 204.4, depth 252.8 ...
[PASS] Every printed part fits a 256 x 256 x 256 mm bed: 21 printed parts; largest is torso_shell at [170.0, 138.64, 86.0] mm ...
[PASS] Estimated mass ...: 23 spec rows compared; sum of estimates 728 g (of which 82 g are items the spec rows name as not modelled) against 793 g ... Over 25% off (rows fully modelled): none
[PASS] Every pair of rigid parts, sitting pose: no unlisted overlap (contact rule: over 0.5 mm3 and 0.1 mm deep): 61 rigid parts ...; unlisted overlaps: 0
[PASS] Overlaps caused by spec positions or sizes ...: 0 pair(s): none
[INFO] Intended nestings found (listed in params.json): 8 pair(s) ...
[PASS] Internal parts that reach outside the outer surface of their shell (contact rule): 0 unlisted part(s); 0 caused by spec positions: none
[PASS] Each M4 x 10 keel screw has room for its full length above the Glide plate ...: screw tips meet: nothing
[PASS] A 8 mm driver can reach each keel screw from below (screws M4, into the tapped core plate; removed first: battery_L): 4 screws; blocked by parts that are not removed for the swap: none; blocked because of spec positions: none
[PASS] Keel plates: every spec hole and slot is cut and keeps plate all round (2.0 mm; 3.0 mm round the dowel slot): 24 features on 2 plates; problems: none
[PASS] Speaker chamber volume against the 60 cc in the spec: modelled rear compartment: 79.0 cc inside its walls, 64.1 cc after the driver
[PASS] Crest blade against the head shell and head contents at the 5, 35 and 65 degree detents: 5 deg: free; 35 deg: free; 65 deg: free ...
[PASS] Sitting: belly clearance against spec 6 mm ...: belly 6.0 mm, lowest fixed point 4.9 mm (belly_contact_board) ...
[PASS] Standing: clearance against spec (stern 7.6, amidships 18.3, under pads 18.2 mm): model: hull stern 9.1, amidships 18.3, under the pad centres 18.2, skeg 11.4 ...
[PASS] Tall pose: lowest fixed point at least 4 mm off the ground ...: lowest fixed point 11.6 mm (glide_tub); pitch 12.76 deg (spec 12.8) ...
[PASS] Skeg underside against the spec clearance_mm (sitting 9.2, standing 11.4, tall 13.3; at least 4 mm) ...
[PASS] Wheel and swing arm against the fender over the hip range [-14, 35] deg: clear from -14 to 35 deg; wheel or arm meets the fender at: nowhere
[PASS] Wade envelope model with the duck fitted, ready stance: height crest up 464.8 mm against 465 in the spec; kit width 149.0 mm against 150 ...; file 3.31 MB ...
[PASS] Printed-part sizes in parts.json (and so in PRINT_GUIDE.md and drawing sheet 13) are the sizes of the STL that is printed: 21 printed parts; differences over 0.3 mm: none
[PASS] Stated wall thickness of single-wall parts matches the model (within 20%): problems: none
[PASS] The battery tunnel liner is the spec's flame-rated sheet, not a printed part ...
[PASS] Every printed STL is one watertight body: 21 STL files; problems: none
[PASS] Printed walls: ... solid parts thinner than the 1.2 mm skin over more than a quarter of their area: none; local regions under 0.8 mm (over 5% of the area): none
[PASS] Sitting side-tip angle with the tail wheel on its worst roller row, against the spec 21.7 deg (within 0.3 deg of the model) and the 20 deg rule: ... 21.6 deg with the model's centre of mass [13.2, -0.2, 79.7], 21.7 deg with the spec's [13.5, -0.1, 79.8] ... The spec figure is 0.10 deg above the model
[PASS] Head sweep: ...: 350 of 350 sampled (H1, H2, H3) poses are free of contact ... H2 [-30.0, 35.0] of [-30, 35], H3 [-20.0, 20.0] of [-20, 20], H1 [-150.0, 150.0] of [-150, 150] deg ...
[PASS] N1 sweep: ...: free at -50 to +75 deg of range [-50, 75]; first contacts: none
[PASS] N2 sweep: ...: free at -45 to +90 deg of range [-45, 90]; worst at -45 deg: none
[WARN] Neck sweep: head, bill, crest and neck top against the body, tail, lower neck and ground over N1 x N2 (six head settings; contact rule): 308 of 378 sampled poses are free of collision; with the head joints at zero 56 of 63 (N1, N2) cells are free ...
checks: {'PASS': 32, 'WARN': 1, 'FAIL': 0, 'INFO': 1}  (42 s)
```

As the guide expects: 32 PASS, 1 WARN, 0 FAIL; envelope 262.0 x 204.4 x 308.8 mm; 315.6 standing, 318.1 tall; driver blocked by none; side tip within 0.3 deg of the spec's 21.7. The one WARN is the combined neck map, as in revision B; it is a map of where the neck and head may not go together, which the spine's safe range (`keepout.py`, below) keeps out of. The first `check.py` run in the guide's chain gave the same 32 / 1 / 0 / 1 (50 s).

Before and after, both run on 2026-12-16: the same `build.py` and `check.py` on a copy of the untouched revision B tree gave 67 + 24 parts, 0 invalid, and **24 PASS, 9 WARN, 0 FAIL, 1 INFO** (the nine revision B findings: mass, spec-placed overlaps, containment, keel access, crest, printed walls, side tip, head sweep, neck sweep). Revision C clears eight of the nine; the neck map stays a WARN. No check was loosened, skipped or removed; the audit-fix diff (A6, A13) makes `check.py` stricter.

### Other checks

| Command | Result (this run) | Guide expects |
|---|---|---|
| `expressive.py` | 15 of 15 named expressive poses free (the knock included) | 15 of 15 |
| `cliff.py` | the spec bow sensor (100, 84, 24): view cone blocked by nothing sitting, standing and tall; wheel contact x 60.9 / 60.3 / 55.3 mm | clear in all three |
| `tip.py` | worst roller row 21.59 / 24.48 / 21.98 deg (sitting / standing / tall), model mass 2379 g; rule 20 deg PASS. Forward 23.58 / 31.50 / 30.86 deg | 21.59 / 24.48 / 21.98, 2379 g, PASS |
| `margin.py` | PASS; H2 free from -36 to +41 deg (6 deg beyond each end of -30 to +35); 0 of 2450 head-grid samples blocked; N1 and N2 over range +/- 2: 0 blocked; 72 pose perturbations, 0 blocked (62 s) | PASS, -36..+41, 0 of 2450 |
| `KO_MARGIN=2 keepout.py check` | envelope 156 cells, 9828 samples, 0 blocked: PASS (870 s) | PASS, 0 of 9828 |
| `keepout.py check`, plain, three parts | 46 + 46 + 45 = 137 cells, 2898 + 2898 + 2835 = 8631 samples, 0 blocked, each part PASS. Straight paths from neutral to all 15 named poses and the two persona working frames: free. preen_left, preen_right, knock and tuck lie outside the safe range ("inside envelope False" in the log); their straight paths from neutral are free too | (not in the guide; see below) |
| `wade_keel.py` | PASS: all 4 screws blocked by nothing; plan gap from the 8 mm driver column to the nearest hip yaw servo box 14.2 mm (front pair) and 26.0 mm (rear pair) | PASS, 4 of 4 |

Every figure equals the guide's expected figure. Run times differ (the machine was shared).

### Differences from the guide, found while running it

1. Step 2 as written runs `keepout.py check` only with `KO_MARGIN=2`, which writes `out/keepout-margin-0.json`. The tracked `out/keepout-check-0.json` to `-2.json` stayed at revision B, and `CHECK_REPORT.md` copies them: after the guide's chain it still quoted the revision B result (3,770 blocked). The plain run in three parts and a second `check.py` fixed that: `CHECK_REPORT.md` now reads "137 (N1, N2) cells x 63 head settings = 8631 samples ... blocked: 0". The landing team should run these too (`REGENERATE.md` in the apply bundle).
2. `render.py` had no `underside` view (above). Added.

### Looked at

- `underside`: sitting, from below, bill at the bottom of the picture. Four keel screws are visible through the tub floor: the front pair close together (16 mm apart) just behind the bill, the rear pair wider apart (50 mm) further back. Nothing is in front of them. The two side outriggers stand outboard of the wheels.
- `cutaway_left`: the boost board lies low across the hull at the front; the fan in the stern is the low-profile one; the speaker at the back of the head is smaller. The sizes from `out/parts.json`, against revision B: boost board 22 x 45 x 12 mm (was 45 x 22 x 12, along the hull), fan and duct 29 x 30 x 17 mm (was 30 x 30 x 20), speaker driver 36 mm across, 15 deep (was 40, 18 deep), microphone board 56 x 56 mm (was 65 x 65).
- The founder-page renders (three-quarter front, side, rear, standing, tall, cutaway, exploded, underside) were made from `out/renders/`; the same duck as revision B, with the outriggers beside the wheels.

### `views.py`, `render.py`, `print_guide.py`

- `views.py`: 9 SVG files, 6 s (side, front, top, rear, iso sitting; standing and tall side; exploded iso; Wade side).
- `render.py`: 14 PNG files, 38 s (the revision B 13 plus `underside`).
- `print_guide.py`: "PRINT_GUIDE.md: 21 printed parts, about 536 g, about 19 h (estimates)". Changed against revision B: the fenders (83.3 x 62.2 x 72.5 mm with the outrigger beam, about 19 g each), battery hatch, lower head shell, speaker chamber, upper neck link, wrist bracket and head cradle sizes.

### Not tested, and why (revision C)

- Hardware: nothing was printed, machined, assembled or measured. Every fit, clearance and mass figure comes from the model.
- The H2 end stops: the CAD's free range with the 2-degree margin is -36 to +41 deg, but the final audit's gap map puts the pitch and roll servo bodies 0.44 mm apart at -30 and touching at +35. Commanded pitch is held to -28 to +29 deg (decision 26). Open for the mechanical owner (`SPEC_ISSUES.md` C1).
- The low-profile fan's cooling, the smaller speaker's loudness and the 56 mm microphone board's beam-forming: not measured (CHANGES.md C-4, C-8, C-9).
- `keepout.py map` (the denser map used to set the safe range) was not re-run. Update 2026-12-18 (round 6): re-run on revision C in a scratch copy (a fresh `build.py`, 103 s, then `keepout.py map`, 722 s): 210 neck cells x 45 head settings = 9,450 tests. Of them, the 1,872 with both the neck cell (72) and the head setting (26) inside the spine's envelope (`safety_limits.neck_head_keepout`) are all free; every blocked test lies outside the envelope. Map and logs: `design/rev-c/round6/evidence-open/keepout-map.json`, `keepout_map_*.log`; `cad/out/` is unchanged.
- The STEP files were re-imported only with the kernel that wrote them; no slicer was run.


# Revision B record (after the engineering review fixes M1 to M11), kept for history

Everything below was run in the build container on 2026-12-03, against `design/spec.json` revision B:
- Linux x86-64, 4 cores, no GPU, no display.
- Every heavy step ran under `nice -n 19`, one at a time.
- `out/` was deleted first, so every output is from this run.
- Long lines are cut at 230 characters and marked `...`.

**Nothing was tested on hardware, and nothing was printed.** What changed and why is in `../review/body/FIXES-engineering.md`. The spec changes this package needs are in `../review/body/SPEC_CHANGES_PROPOSED.md`.

Environment:
- Python 3.13 virtual environment with cadquery 2.8.0, trimesh, numpy, scipy, shapely, manifold3d and pillow.
- Node with Playwright and Chromium (software WebGL).
- three.js 0.170 in a scratch directory.
- `RISHA_TMP`, `RISHA_SCRATCH` and `RISHA_THREE_ROOT` pointed at scratch, so that caches stay out of the repository.

## 0. What changed in the package

Sources:
- `risha_cad/duck.py`, `body.py`, `glide.py`, `export.py` and `core.py`.
- `params.json`.
- `build.py`, `check.py`, `expressive.py`, `keepout.py` and `print_guide.py`.

`FIXES-engineering.md` lists each change against its finding. In short:
- `check.py` uses a contact rule: over 0.5 mm3 and over 0.1 mm mean depth. The old rule was a 50 mm3 threshold.
- It tests every rigid pair, same link or not, and fails any overlap that is not listed.
- It gains checks for:
  - keel screw length, keel screw access and keel plate features
  - printed sizes, stated walls, the battery liner, STL bodies and wall thickness
  - the side tip on the worst roller row
- The head sweep includes the wrist bracket and head cradle.

The STEP writer drops the spaces round `=` in each entity line. This is lossless; the stand-and-tall assembly is 4.90 MB instead of 5.09 MB.

## 1. `python build.py` (full build, with the Wade model)

```
Building the default robot (duck core on Glide), sitting reference pose
  torso             5 parts   10.3 s
  tail              1 parts    0.0 s
  tub               4 parts    3.0 s
  fenders           2 parts    0.5 s
  skeg              1 parts    1.0 s
  bumper            1 parts    0.4 s
  head             19 parts   12.4 s
  neck              9 parts    0.2 s
  torso internals  10 parts    0.1 s
  glide            15 parts    0.6 s
  default robot: 67 parts exported  (42 s)
  assembly risha_glide_sit.step: 4.71 MB  (50 s)
  assembly risha_glide_stand_tall.step: 4.90 MB  (54 s)
  GLB: 1.82 MB at tolerance 0.16 mm / 0.35 rad  (56 s)
  Wade kit: 24 parts exported  (58 s)
  Wade assembly: 3.84 MB  (61 s)
Done: 67 parts (+24 Wade), 0 fallback log entries, 0 invalid solids , 61 s
```

Result:
- 67 robot parts and 24 Wade parts.
- No kernel operation fell back.
- 0 invalid solids.
- No file over 5 MB.

## 2. `python check.py` (after `expressive.py` and `keepout.py check`)

```
[PASS] Every part STEP re-imports as valid solids with positive volume: 91 STEP files re-imported; 0 problem(s). Largest volume difference between the re-imported STEP and the build solid: 1.20 % (neck_gaiter)
[PASS] Every solid valid in the kernel at build time: 67 parts, 111 bodies; invalid: none
[PASS] Assembly risha_glide_sit.step re-imports: 128 solids (expected 128), valid=True, 4.71 MB
[PASS] Assembly risha_glide_stand_tall.step re-imports: 256 solids (expected 256), valid=True, 4.90 MB
[PASS] Sitting envelope against spec 262 x 176 x 309 (depth x width x height), crest up: model 262.0 x 176.0 x 308.8; differences depth +0.0, width +0.0, height -0.2 mm; crest flat 290.0 against 290
[PASS] Height standing, crest up, against spec 316: model 315.6 mm (difference -0.4); width 176.0, depth 247.8; highest part crest_blade. The spec figure is the sitting height plus the rise at the collar; the model rotates the  ...
[PASS] Height in the tall pose, crest up, against spec 318: model 318.1 mm (difference -0.1); width 176.0, depth 252.8; highest part crest_blade. The spec figure is the sitting height plus the rise at the collar; the model rota ...
[PASS] Every printed part fits a 256 x 256 x 256 mm bed: 21 printed parts; largest is torso_shell at [170.0, 138.64, 86.0] mm; not fitting: none
[WARN] Estimated mass of printed, machined and moulded parts against the spec part masses: 23 spec rows compared; sum of estimates 725 g (of which 82 g are items the spec rows name as not modelled) against 778 g in the spec for ...
[PASS] Every pair of rigid parts, sitting pose: no unlisted overlap (contact rule: over 0.5 mm3 and 0.1 mm deep): 61 rigid parts, all pairs on the same link and on different links; unlisted overlaps: 0
[WARN] Overlaps caused by spec positions or sizes (known_spec_conflicts in params.json; proposals in review/body/SPEC_CHANGES_PROPOSED.md): 7 pair(s): torso_shell / fan_and_duct 340.7 mm3 (0.65 mm deep) [M4-fan]; head_shell_upp ...
[INFO] Intended nestings found (listed in params.json): 8 pair(s): servo_H3_head_roll / head_cradle 678.7 mm3 (1.62 mm deep); neck_lower_link / servo_N1_neck_base 619.0 mm3 (1.71 mm deep); servo_N2_neck_elbow / neck_upper_link  ...
[WARN] Internal parts that reach outside the outer surface of their shell (contact rule): 0 unlisted part(s); 4 caused by spec positions: servo_T1_tail 13.4 mm3 outside the torso (0.38 mm deep) [M4-T1]; depth_sensor 43.5 mm3 ou ...
[PASS] Each M4 x 10 keel screw has room for its full length above the Glide plate (only the two keel plates in its way): screw tips meet: nothing
[WARN] A 8 mm driver can reach each keel screw from below (screws M4, into the tapped core plate; removed first: battery_L): 4 screws; blocked by parts that are not removed for the swap: none; blocked because of spec positions: ...
[PASS] Keel plates: every spec hole and slot is cut and keeps plate all round (2.0 mm; 3.0 mm round the dowel slot): 24 features on 2 plates; problems: none
[PASS] Speaker chamber volume against the 60 cc in the spec: modelled rear compartment: 81.5 cc inside its walls, 61.4 cc after the driver
[WARN] Crest blade against the head shell and head contents at the 5, 35 and 65 degree detents: 5 deg: mic_array 23.2 mm3; 35 deg: free; 65 deg: free. Crown reference line 31.0 deg below horizontal (see SPEC_ISSUES.md). The mic ...
[PASS] Sitting: belly clearance against spec 6 mm; wheels and pads on the ground: belly 6.0 mm, lowest fixed point 4.9 mm (belly_contact_board), pads 0.00, drive wheels 0.00, tail wheel 0.00
[PASS] Standing: clearance against spec (stern 7.6, amidships 18.3, under pads 18.2 mm): model: hull stern 9.1, amidships 18.3, under the pad centres 18.2, skeg 11.4, lowest fixed point 9.1 mm (glide_tub); pitch 7.01 deg (spec  ...
[PASS] Tall pose: lowest fixed point at least 4 mm off the ground (the audit's limit): model: hull stern 11.6, amidships 28.0, under pads 33.3, skeg 13.3, lowest fixed point 11.6 mm (glide_tub); pitch 12.76 deg (spec 12.8), col ...
[PASS] Skeg underside against the spec clearance_mm (sitting 9.2, standing 11.4, tall 13.3; at least 4 mm): lowest skeg point: sitting 9.2, standing 11.4, tall 13.3 mm
[PASS] Wheel and swing arm against the fender over the hip range [-14, 35] deg: clear from -14 to 35 deg; wheel or arm meets the fender at: nowhere
[PASS] Wade envelope model with the duck fitted, ready stance: height crest up 464.8 mm against 465 in the spec; kit width 146.0 mm against 150; lowest point 0.00 mm; 24 kit parts drawn; file 3.84 MB. Envelope level only: boxes ...
[PASS] Printed-part sizes in parts.json (and so in PRINT_GUIDE.md and drawing sheet 13) are the sizes of the STL that is printed: 21 printed parts; differences over 0.3 mm: none
[PASS] Stated wall thickness of single-wall parts matches the model (within 20%): problems: none
[PASS] The battery tunnel liner is the spec's flame-rated sheet, not a printed part (spec battery_bay_and_hatch): battery_bay_liner: material UL94 V-0 PC sheet 0.5 mm, printed False, kind sheet
[PASS] Every printed STL is one watertight body: 21 STL files; problems: none
[WARN] Printed walls: parts the guide prints as solid have walls of at least 1.2 mm over 75% of their area; parts with over 5% of their area under 0.8 mm are reported: solid parts thinner than the 1.2 mm skin over more than a q ...
[WARN] Sitting side-tip angle with the tail wheel on its worst roller row, against the spec 22.7 deg ('conservative') and the 20 deg rule: tail-wheel rollers touch at y = +/-6.5 mm (x -100.0); pads at [[48, 46], [48, -46]]. Edg ...
[WARN] Head sweep: neck top (upper link, H1 and H2 servos, wrist bracket, head cradle) against the head shell and head contents (contact rule): 210 of 350 sampled (H1, H2, H3) poses are free of contact. At the reference pose: n ...
[PASS] N1 sweep: lower neck link and N2 servo against the torso shell, frame and torso contents (contact rule): free at -50 to +75 deg of range [-50, 75]; first contacts: none
[PASS] N2 sweep: upper link, H1 and H2 servos and wrist bracket against the lower link and N2 servo (contact rule): free at -45 to +90 deg of range [-45, 90]; worst at -45 deg: none
[WARN] Neck sweep: head, bill, crest and neck top against the body, tail, lower neck and ground over N1 x N2 (six head settings; contact rule): 302 of 378 sampled poses are free of collision; with the head joints at zero 56 of  ...
checks: {'PASS': 24, 'WARN': 9, 'FAIL': 0, 'INFO': 1}  (44 s)
```

All 9 WARNs, and what each one means:

| WARN | What it means |
|---|---|
| Mass | The fenders now estimate 19.2 g each, against 14 g in the spec, because the walls were raised to a printable 1.8 mm (proposal P9). |
| Spec-placed overlaps | These are where the spec puts the parts (P3 to P6): fan/torso shell 340.7 mm3, mic/crown 275.3, glide board/tub 189.6, T1/torso shell 143.3, depth sensor/torso shell 126.3, mic/speaker chamber 14.4 and H3/chin 0.6 mm3. |
| Containment | T1, depth sensor, hip servo and glide board, all at spec positions (P4 to P7). |
| Keel access | The front pair of screws sits under the hip servos (P1). |
| Crest | The blade touches the microphone board at the 5 deg detent (P3). |
| Printed walls | battery_hatch 5.9%, head_shell_lower 5.5% and neck_upper_link 8.6% of their area are under 0.8 mm. These are local thin regions, found by the new measurement and not fixed here. |
| Side tip | 21.4 deg on the worst roller row, against the 22.7 deg the spec calls conservative (P8). |
| Head sweep | H2 is free only from -20 to +22.5 deg (P2). |
| Neck sweep | 302 of 378 combinations are free, as before the fixes. |

The same `check.py`, run on a copy of the package as it was before the fixes, gives 18 PASS, 3 WARN, 11 FAIL (`FIXES-engineering.md` quotes it).

## 3. `python expressive.py`

```
neutral                FREE  
attention              FREE  
listening              FREE  
thinking               FREE  
doubt                  FREE  
scrutiny_side_on       FREE  
look_up                BLOCKED  {'neck top / H3 servo': 21.4}
look_down              BLOCKED  {'neck top / H3 servo': 18.1}
nod                    FREE  
head_shake             FREE  
sleepy_droop           BLOCKED  {'neck top / H3 servo': 8.4}
preen_left             BLOCKED  {'neck top / H3 servo': 18.1}
preen_right            BLOCKED  {'neck top / H3 servo': 18.1}
knock                  BLOCKED  {'neck top / H3 servo': 18.4}
tuck                   FREE  
expressive poses: 9 of 15 free
```

The six blocked poses meet the H3 servo at H2 beyond -20 or +22.5 deg; this is finding M2. The revision B run reported 15 of 15, because its test left the H3 servo inside the head group and used the 50 mm3 threshold. With proposal P2 applied to a copy of the spec, the result is 15 of 15 free.

## 4. `python keepout.py check` (three parts, run one after another)

    envelope part 0/3: 49 cells, 3087 samples, 1274 blocked
    keepout check part 0/3: FAIL (246 s)
    envelope part 1/3: 48 cells, 3024 samples, 1248 blocked
    keepout check part 1/3: FAIL (222 s)
    envelope part 2/3: 48 cells, 3024 samples, 1248 blocked
    keepout check part 2/3: FAIL (244 s)

In total, 145 cells and 9,135 samples, of which 3,770 are blocked: FAIL. Every blocked sample is "neck top / H3 servo" at the H2 corners of the envelope (-28 or +33 deg), 1.7 to 21.4 mm3.

The straight paths from neutral are blocked for look_up, look_down, sleepy_droop, preen_left, preen_right, knock and the two persona working frames, at about H2 -22.4 and +23.1 deg. They are free for the others.

The revision B result (0 blocked) did not test the H3 servo against the neck top. The fix is the spec's H2 envelope (proposal P2).

## 5. Wade envelope model

From `check.py`:
- Height crest up in the ready stance: 464.8 mm (spec 465).
- Kit width: 146.0 mm (spec 150).
- Lowest point: 0.00 mm.
- 24 kit parts drawn.
- STEP file: 3.84 MB.

The mass and other-pose tables from the revision B run were not measured again. The only Wade part these fixes touched is the keel plate, whose lightening windows were moved to keep a 3 mm web round the dowel slot.

## 6. `python views.py`

```
  risha_glide_sit_side_left.svg        1.3 s    40278 bytes  {'outline': 64, 'sharp': 733, 'smooth': 31}
  risha_glide_sit_front.svg            0.2 s    25552 bytes  {'outline': 73, 'sharp': 450, 'smooth': 51}
  risha_glide_sit_top.svg              0.4 s    22190 bytes  {'outline': 41, 'sharp': 248, 'smooth': 49}
  risha_glide_sit_rear.svg             0.3 s    42074 bytes  {'outline': 99, 'sharp': 710, 'smooth': 104}
  risha_glide_sit_iso.svg              0.3 s    40714 bytes  {'outline': 61, 'sharp': 445, 'smooth': 81}
  risha_glide_stand_side_left.svg      0.2 s    39420 bytes  {'outline': 63, 'sharp': 715, 'smooth': 31}
  risha_glide_tall_side_left.svg       0.3 s    40248 bytes  {'outline': 78, 'sharp': 724, 'smooth': 31}
  risha_glide_exploded_iso.svg         0.3 s    90280 bytes  {'outline': 131, 'sharp': 662, 'smooth': 132}
  risha_wade_ready_side_left.svg       0.2 s    28196 bytes  {'outline': 48, 'sharp': 619, 'smooth': 25}
real	0m5.901s
user	0m7.305s
sys	0m0.272s
```

## 7. `python render.py`

```
rendered hero_three_quarter_front.png 3.0 s
rendered side_left.png 1.6 s
rendered front.png 1.4 s
rendered top.png 2.1 s
rendered rear_three_quarter.png 1.8 s
rendered standing_three_quarter_front.png 1.4 s
rendered standing_side_left.png 1.5 s
rendered tall_three_quarter_front.png 1.4 s
rendered tall_side_left.png 1.4 s
rendered exploded.png 1.9 s
rendered cutaway_left.png 2.3 s
rendered cutaway_three_quarter.png 1.7 s
rendered wade_ready_three_quarter_front.png 2.0 s
real	0m37.116s
user	0m13.934s
sys	0m0.843s
```

All 13 PNG files were written, and these were looked at: `hero_three_quarter_front`, `cutaway_left`, `side_left` and `front`.
- Same duck. The fenders are a little thicker.
- Small notches show at the fender lower edges where the cliff sensors sit.
- The wrist bracket is now a plate with a single rear cheek.

## 8. `python print_guide.py`

```
PRINT_GUIDE.md: 21 printed parts, about 534 g, about 19 h (estimates)
```

- The battery-bay liner is no longer printed. It is listed as cut 0.5 mm flame-rated sheet.
- Sizes are the printed body alone (`print_bbox_mm`), without steel pins or inserts.
- The guide shows the measured wall (p5 and median) of every printed part.
- Filament mass and time are estimates; no slicer was run.

## 9. Other checks run

- `out/risha_glide.glb` loaded in trimesh: 111 mesh nodes, 49,376 triangles, bounds (-130, -88, 0) to (132, 88, 308.8) mm.
- Files:
  - `out/` is 26 MB, and no file is over 5 MB.
  - The largest are `risha_glide_stand_tall.step` (4,902,894 bytes), `risha_glide_sit.step` (4,712,108 bytes), `risha_wade_ready.step` (3,843,963 bytes) and `risha_glide.glb` (1,820,564 bytes).
- Spec proposals P1 to P7 were tested on a private copy built from a modified spec (variant A in `SPEC_CHANGES_PROPOSED.md`): 25 PASS, 5 WARN, and no FAIL from the model.

## Not tested, and why

- **Hardware**: nothing was printed, machined, assembled or measured. Every fit, clearance and mass figure comes from the model.
- **Other CAD programs**: the STEP files were re-imported only with the kernel that wrote them.
- **Slicing**: no slicer was run.
- **Interference** uses triangle meshes (0.04 mm tolerance) with the contact rule, not the exact solids. Touching faces (under 0.1 mm mean depth) are not counted.
- **Wall thickness** is sampled with 2,000 inward rays per part, not the full surface.
- **Sampling**: the neck and head checks are sampled grids, so a thin collision between samples cannot be ruled out.
- **Soft parts** (knit sleeve and gaiters) are left out of the collision checks.

## What a bench test must confirm

1. Servo sizes and shaft positions. Also confirm that the H2 servo clears the H3 servo over whatever H2 range the spec settles on (P2).
2. The keel screws: driver access from below through the tub floor holes, and the screw length against the torso frame reliefs.
3. The printed walls: the fenders at 1.8 mm, and the thin local regions in battery_hatch, head_shell_lower and neck_upper_link.
4. Masses. The fenders are now 19.2 g each by estimate.
5. The split camera module, the speaker chamber volume (61.4 cc net modelled) and the Wade kit, as before.

## Dropped or reduced

- Standing and tall assemblies are one STEP file with two sub-assemblies, to stay under 5 MB.
- Hidden-line views use polylines, not arcs.
- Screw bosses, insert pockets, clutches, the crest cam, the camera shutter, the crown mesh and cooling slots are not modelled.
- Four parts are placeholders.
