# Verification (drawing set, revision C)

Everything in the first section was run on 2026-12-16 in a private copy of the repository, against `design/spec.json` revision C (sha256 `7c9fa276...`) and the CAD builder's revision C outputs in `cad/out/` (`cad/VERIFICATION.md`, section "Revision C run"). Linux x86-64, 4 cores shared, no display; every heavy step under `nice -n 19`, one at a time. **Nothing here runs on hardware.** Nothing on the sheets has been built, printed or tested. The drawings show design intent only. The revision B record follows the first section, for history; its numbers are revision B numbers.

## Revision C run, 2026-12-16

Install guide `design/rev-c/APPLY.md` step 3, exactly as written, from `robot/` (after step 2: the CAD built and `cad/views.py` run on the revision C spec):

```
$ sed -i 's/"revision": "B"/"revision": "C"/' drawings/layout.json      exit 0
  layout.json line 9: "revision": "B"  ->  "revision": "C"
$ cd drawings && python make_all.py && python check.py -v && cd ..
gen_views: 67 parts, 12 s, .../drawings/views/partviews.json.gz 0.17 MB
sheets: 15 written (14.6 s)
png ... (15 PNG, 3000 px wide)
pdf .../drawings/risha-drawing-set.pdf 15 pages
index.html: 15 sheets
check.py: 155 passed, 0 failed, 0 warnings          make_all.py exit 0, 21 s
check.py -v                                          exit 0, under 1 s: 155 passed, 0 failed, 0 warnings
```

The expected result in the guide (155 passed, 0 failed, 0 warnings; "overall width: spec 204, CAD 204.4"; revision "C" in every title block) is met. Selected lines of `check.py -v`:

```
  PASS 01: title block revision ['C'] matches the spec revision C      (one line per sheet, 15 sheets)
  PASS layout.json revision C = spec revision C
  PASS spec value texts: 407 checked, 0 differ
  PASS parts list holds all 62 spec parts (missing: none)
  PASS geometry overall height: spec 309, CAD 308.76
  PASS geometry overall depth: spec 262, CAD 262
  PASS geometry overall width: spec 204, CAD 204.4
  PASS geometry keel plate core 96 long: spec 96, CAD 96
  PASS geometry keel plate core width: spec 64, CAD 64
  PASS geometry keel plane z: spec 44, CAD 44
  PASS geometry hub wheel centre x: spec 60.9, CAD 60.9
  PASS geometry hub wheel diameter: spec 72, CAD 72
  PASS geometry tail wheel centre x: spec -100, CAD -100
  PASS geometry tail wheel diameter: spec 48, CAD 48
  PASS geometry track (wheel centres): spec 144, CAD 144.6
  PASS geometry Wade height with duck: spec 465, CAD 464.76
  PASS geometry standing height: spec 316, CAD 315.63
  PASS geometry tall height: spec 318.2, CAD 318.06
  PASS CAD feature 01 '114.7 eyes': shown 114.72, CAD 114.72 (within 0.5 mm)
  PASS CAD feature 01 '118.6 turrets': shown 118.56, CAD 118.56 (within 0.5 mm)
  PASS CAD feature 06 '80': shown 80, CAD 80 (within 0.5 mm)
  PASS CAD feature 06 '50': shown 50, CAD 50 (within 0.5 mm)
  PASS CAD feature 06 '16': shown 16, CAD 16 (within 0.5 mm)
  PASS CAD feature 06 '30': shown 30, CAD 30 (within 0.5 mm)
  PASS CAD feature 06 '30': shown 30, CAD 30 (within 0.5 mm)
  PASS keel plates: every hole and slot drawn on sheet 06 is cut in the CAD with its web (24 features; problems: none)
  PASS PDF exists
  PASS PDF pages 15 = sheets 15
  PASS PDF size 2.57 MB under 5 MB
  PASS no file over 5 MB (none)
```

Before and after (both run on 2026-12-16):
- Before, on a copy of the untouched revision B tree (no rebuild): `check.py -v` 154 passed, 0 failed, 1 warning (the head width across the eye turrets, CAD 118.56 against the spec's about 114).
- After: 155 passed, 0 failed, 0 warnings. The extra pass is the new sheet 06 dimension "16" (the front screw pair, revision C C-1), checked against the CAD. The warning is gone because the spec now gives 118.6 (C-16); the check itself was not changed.

No check was loosened, skipped or removed. The drawing scripts changed by revision C are `risha_draw/s02_exploded.py`, `s05_glide.py`, `s06_keel.py` and `s09_sensors.py` (from `design/rev-c/proposals/mech_cad.diff`, applied in APPLY step 2); `layout.json` changed its revision letter only.

PDF: `pdfinfo` reports 15 pages, A3 (1191.12 x 841.92 pt); the file is 2,574,693 bytes. `pdffonts` lists Liberation Sans and Liberation Sans Bold, embedded. Size: `png/` 14 MB, `svg/` 1.6 MB, `views/` 176 KB; no file over 5 MB.

Looked at (as 2000 px wide reductions of the 3000 px PNG):
- Sheet 01, general arrangement: the top (plan) view shows the two side outriggers outboard of the wheels; the front view and the plan view are dimensioned 204 overall; the title block reads REV C; the mass table reads roll-up 2379 g, design mass 2522 g.
- Sheet 06, keel interface: the front screw pair is drawn 16 apart and the rear pair 50 apart, both dimensioned; the dowel hole and closed slot at x +30 and -30; no text runs off the sheet. A dimension line of the "16" runs close to the left screw circles; legible.
- Sheets 02, 03, 04 and 08 were not looked at by eye in this run; `check.py` found no overlapping text boxes and no text outside the border on any sheet (0 warnings).

What changed on the sheets (every `<text>` of each revision C sheet compared with the revision B sheet; the dates differ on every sheet because the spec date changed): 01 width 204, masses and centre of mass; 02b fenders 21.5 g and roll-up 2379 g; 03 joint origins (H2 (34, 0, 240), T1 z 109.5) and the neck envelope (N1 -46 to +73); 04 CAD check results (speaker chamber 64.1 cc net); 05 six cliff sensors and the side sensor; 06 the front screw spacing 16; 07 and 08 six cliff sensors, the eye-board radio note and the normally closed stop button; 09 microphone and depth-sensor positions and the six-sensor cliff rule; 11 the dock contacts; 13 and 13b printed sizes. On 02, 10 and 12 only the title-block date changed.

Not re-done in this run: the 67-value hand spot check below (its figures are revision B), the negative test, and a print on paper.

## Revision B record: run after the engineering review fixes (M5, M9, M10), 2026-12-03

This section (revision B) supersedes the revision B run below for every number it gives. Both are kept for history; the revision C run above supersedes them.
- The CAD package was rebuilt from clean first, with the fixes (`cad/VERIFICATION.md`).
- The drawings were then rebuilt from scratch, part views included.
- What changed: `../review/body/FIXES-engineering.md`.

```
$ rm -f views/partviews.json.gz && time python make_all.py
gen_views: 67 parts, 13 s, .../drawings/views/partviews.json.gz 0.17 MB
sheets: 15 written (15.2 s)
pdf .../drawings/risha-drawing-set.pdf 15 pages
index.html: 15 sheets
check.py: 154 passed, 0 failed, 1 warnings
  WARN head width across the eye turrets: CAD 118.56 against the spec's about 114 (bezels 10.3 mm proud of the 98 mm egg, spec says up to 8); spec conflict, proposal P10 in review/body/SPEC_CHANGES_PROPOSED.md
real 0m21.5s

$ python check.py -v | grep -E "CAD feature|against the CAD|keel plates|spec value|PDF|5 MB"
  PASS spec value texts: 406 checked, 0 differ
  PASS CAD feature 01 '114.7 eyes': shown 114.72, CAD 114.72 (within 0.5 mm)
  PASS CAD feature 01 '118.6 turrets': shown 118.56, CAD 118.56 (within 0.5 mm)
  PASS CAD feature 06 '80': shown 80, CAD 80 (within 0.5 mm)
  PASS CAD feature 06 '50': shown 50, CAD 50 (within 0.5 mm)
  PASS CAD feature 06 '30': shown 30, CAD 30 (within 0.5 mm)
  PASS CAD feature 06 '30': shown 30, CAD 30 (within 0.5 mm)
  PASS sheet 01: the dimension CADP("eye_dome_left") is checked against the CAD (1 found, 1 with data-cad)
  PASS sheet 01: the dimension CADP("head_shell_upper")["bbox_mm"]["size"][1] is checked against the CAD (1 found, 1 with data-cad)
  PASS sheet 06: the dimension ["bolt_pattern_mm"]["x"] is checked against the CAD (1 found, 1 with data-cad)
  PASS sheet 06: the dimension ["bolt_pattern_mm"]["y"] is checked against the CAD (1 found, 1 with data-cad)
  PASS sheet 06: the dimension ["dowel_x_mm"][0] is checked against the CAD (1 found, 1 with data-cad)
  PASS sheet 06: the dimension ["dowel_x_mm"][1] is checked against the CAD (1 found, 1 with data-cad)
  PASS keel plates: every hole and slot drawn on sheet 06 is cut in the CAD with its web (24 features; problems: none)
  PASS PDF exists
  PASS PDF pages 15 = sheets 15
  PASS PDF size 2.57 MB under 5 MB
  PASS no file over 5 MB (none)
```

New checks (review fix M10):
- A dimension of a feature that exists in the CAD carries `data-cad`, and must agree with that CAD measurement within 0.5 mm.
- Required dimensions must carry it.
- Every keel hole and slot must be cut in the CAD with its web.
- The spec's head width is compared with the CAD; this is a warning, proposal P10.

No check was loosened or removed. Run on the old sheet sources, the new check gives 6 failed, because the required dimensions carry no CAD measurement. With the old sheet 01 measured against the CAD, it gives "FAIL CAD feature 01 '114 eyes': shown 114, CAD 114.72".

Looked at:
- Sheet 01 top view: both head widths, clear of the outline.
- Sheet 06: the slot drawn from the CAD as 7 x 4 and closed; the label clear of the pin table.
- Sheet 13: swing arm 6.0 and crest 5.0 mm, without pins.

Revision B record (kept below for history): the numbers in it are from the revision B run. The spec-value count is now 406, because sheet 01's eye width now comes from the CAD, not the spec.

## Commands and output (trimmed)

Environment: the CAD builder's Python environment (CadQuery/OCP, trimesh with networkx, shapely, numpy, Pillow) and Node with the pre-installed Playwright Chromium.

Full rebuild, with the part views made again from scratch:

```
$ rm -f views/partviews.json.gz && time python make_all.py
gen_views: 67 parts, 13 s, .../drawings/views/partviews.json.gz 0.17 MB
sheets: 15 written (15.5 s)
png ... (15 PNG, 3000 px wide)
pdf .../drawings/risha-drawing-set.pdf 15 pages
index.html: 15 sheets
check.py: 141 passed, 0 failed, 0 warnings
real 0m21.7s          exit status 0
```

Revision A ended with 123 passed and 1 warning (the standing height). That warning is now a real check, and new checks were added. No check was loosened, skipped or removed.

```
$ python check.py -v | grep -E "revision|geometry|spec value|parts list|PDF|5 MB"
  PASS 01: title block revision ['B'] matches the spec revision B      (one line per sheet, 15 sheets)
  PASS layout.json revision B = spec revision B
  PASS spec value texts: 407 checked, 0 differ
  PASS parts list holds all 62 spec parts (missing: none)
  PASS geometry overall height: spec 309, CAD 308.76
  PASS geometry overall depth: spec 262, CAD 262
  PASS geometry overall width: spec 176, CAD 176
  PASS geometry keel plate core 96 long: spec 96, CAD 96
  PASS geometry keel plate core width: spec 64, CAD 64
  PASS geometry keel plane z: spec 44, CAD 44
  PASS geometry hub wheel centre x: spec 60.9, CAD 60.9
  PASS geometry hub wheel diameter: spec 72, CAD 72
  PASS geometry tail wheel centre x: spec -100, CAD -100
  PASS geometry tail wheel diameter: spec 48, CAD 48
  PASS geometry track (wheel centres): spec 144, CAD 144.6
  PASS geometry Wade height with duck: spec 465, CAD 464.76
  PASS geometry standing height: spec 316, CAD 315.63
  PASS geometry tall height: spec 318.2, CAD 318.06
  PASS PDF exists / PDF pages 15 = sheets 15 / PDF size 2.56 MB under 5 MB / no file over 5 MB (none)
```

The geometry checks allow 0.6 mm. The track is 144.6 because the CAD hub model's bounding box is not centred on the wheel.

New checks in this revision:
- Every title block must show the spec's revision letter (15 checks).
- `layout.json` must carry the same letter (1 check).
- Standing and tall heights are measured on the CAD views and compared with the spec (2 checks; revision A only warned).

Negative test. This proves the checks catch a stale sheet. I used a scratch copy of the spec with three changes: height 310, one part renamed, revision C. The sheets were not regenerated:

```
$ RISHA_SPEC=<scratch>/spec_mut.json python check.py      exit status 1
check.py: 122 passed, 21 failed, 0 warnings
  FAIL 01: title block revision ['B'] matches the spec revision C      (and the same for the other 14 sheets)
  FAIL 01: text '309' != '310' from S["envelope_mm"]["height"]
  FAIL 02: text '5': expression P("camera_bridge_board")["mass_g"] no longer evaluates (KeyError)
  FAIL layout.json revision B = spec revision C
  FAIL spec value texts: 407 checked, 2 differ
  FAIL parts list holds all 62 spec parts (missing: camera_bridge_board_renamed)
  FAIL geometry overall height: spec 310, CAD 308.76
```

After the test, `check.py` was run again on the real spec: 141 passed, 0 failed.

PDF: `pdfinfo` reports 15 pages, A3 (1191 x 842 pt), 2.56 MB. `pdffonts` shows Liberation Sans and Liberation Sans Bold embedded, so the text is real text, not pictures. I rendered page 7 (sheet 06) back with `pdftoppm` and looked at it; it matches the PNG.

Size: the folder is about 18 MB in total: PNG 14 MB, SVG 1.5 MB, PDF 2.5 MB, part views 0.17 MB. The largest file is the PDF at 2.5 MB. No file is over 5 MB. The package's rule on generated files is unchanged: SVG, PNG, thumbnails, PDF, index.html, part views and check-report.json are kept; caches are ignored.

## Looked at

I opened every sheet as a 1800 px wide reduction of the 3000 px PNG (about 60% of full size), then fixed what I saw. I opened the changed sheets (02b, 05, 06, 07, 08, 09, 11, 13) again after the fixes. Fixed in this revision:
- Labels off the border: 03 crest lever label, 05 boost label.
- The new envelope table on 03 ran into the title block; it was moved to the right-hand column.
- On 06, the pin text overlapped a leader, and extension lines crossed the pins.
- 05: the track dimension crossed leaders.
- 07: labels crossed wires.
- 08: KEEL text sat on a dashed line; the power-good text touched a wire.
- 09: the camera leader crossed its label.
- 11: a dimension touched the view label.

In the final round no text overlaps, no dimension is off the sheet and nothing is too small to read. `check.py` also estimates every text box and warns on overlaps, text outside the border and text in the title block. The final run has none. It cannot see text crossing lines, so that was judged by eye on the reductions, not at full size.

## Hand spot checks against spec.json (67 values)

Each row was checked like this:
- A short script read the spec value by its path, written out by hand. It does not use the sheet's own `data-expr`.
- I wrote the text the sheet should show.
- The script confirmed that exact text is on the sheet's SVG.
- Where the text is a substring of a longer note, it says so.

The script is in the session's scratch folder, not in the package. All 67 agree. One first attempt failed because "0.2 / 0.25 m/s" wraps over two lines in the table cell. The value is right, and the row checks the first line.

| Sheet | Spec path | Spec value | Text on the sheet | Result |
|---|---|---|---|---|
| 01 | `envelope_mm.height` | 309.0 | 309 | agrees |
| 01 | `envelope_mm.notes.height_sitting_crest_flat` | 290 | 290 crest flat | agrees |
| 01 | `envelope_mm.notes.height_standing_crest_up` | 316.0 | 316 | agrees |
| 01 | `envelope_mm.notes.height_tall_pose_crest_up` | 318.2 | 318.2 | agrees |
| 01 | `stability.rise_at_collar_mm.tall` | 28.3 | collar +28.3 | agrees |
| 01 | `joints HL poses_deg.tall` | 33.0 | hip 33 deg | agrees |
| 01 | `stability.tall_pitch_deg` | 12.76 | pitch 12.8 deg | agrees |
| 01 | `stability.wheelbase_sitting_mm` | 160.9 | 160.9 wheel to tail wheel, sitting | agrees |
| 01 | `mass_rollup_g.design_mass` | 2505 | 2505 | agrees |
| 01 | `mass_rollup_g.rollup` | 2360 | 2360 | agrees |
| 01 | `centre_of_mass_mm.sitting` | [13.1, -0.1, 80.1] | (13.1, -0.1, 80.1) | agrees |
| 01 | `N1 zero text 'neutral S-pose is -13.3' (note 1)` | lower link vertical; positive leans forward; neutral S-pose  | (N1 -13.3, N2 +25.3) | agrees |
| 02 | `parts.camera_bridge_board.mass_g` | 5 | 5 | agrees |
| 02 | `parts.head_shell.mass_g` | 70 | 70 | agrees |
| 02b | `parts.hub_motor_left.mass_g` | 260 | 260 | agrees |
| 02b | `parts.bill.material (full text)` | PETG core, TPU 95A tip with a bonded silicone cap (Shore 30A | bonded silicone cap (Shore 30A, 4 mm thick over the tip) | agrees |
| 02b | `sum of parts mass_g` | 2360 | 2360 | agrees |
| 03 | `joints N2 origin_mm` | [23.6, 0, 173.9] | (23.6, 0, 173.9) | agrees |
| 03 | `joints N1 origin_mm` | [38, 0, 113] | (38, 0, 113) | agrees |
| 03 | `joints N1 range_deg` | [-50, 75] | N1 -50 to +75 deg | agrees |
| 03 | `joints N2 range_deg` | [-45, 90] | N2 -45 to +90 deg | agrees |
| 03 | `joints H2 range_deg` | [-30, 35] | H2 -30 to +35 deg | agrees |
| 03 | `joints H3 range_deg` | [-20, 20] | -20 to +20 | agrees |
| 03 | `joints HL range_deg` | [-14, 35] | HL/HR hips -14 to +35 deg | agrees |
| 03 | `joints HL speed_cap_deg_s` | 60 | 60 deg/s | agrees |
| 03 | `joints DL speed caps` | (0.2, 0.25) | 0.2 / 0.25 | agrees |
| 03 | `joints C1 origin_mm` | [6, 0, 287] | (6, 0, 287) | agrees |
| 03 | `safety_limits.neck_head_keepout.envelope_deg.N2` | [10, 60] | +10 to +60 | agrees |
| 03 | `safety_limits.neck_head_keepout.envelope_deg (H2 rule)` | N1 -48 to 73, N2 10 to 60, N1 + N2 at most 110; H1 -148 to 1 | 33 - 0.2 |H1| - 0.5 |H3| | agrees |
| 04 | `CAD check speaker chamber net cc (cad/out/check-report.json)` | 61.4 | 61.4 cc after the driver, against 60 cc in the spec | agrees |
| 05 | `parts.stern_skeg.clearance_mm.standing` | 11.36 | 11.4 | agrees |
| 05 | `parts.stern_skeg.clearance_mm.tall` | 13.28 | 13.3 | agrees |
| 05 | `stability.track_mm` | 144.0 | track 144 | agrees |
| 05 | `joints HL origin x` | 13.6 | 13.6 | agrees |
| 05 | `power capacity_Wh / cells / pack_name` | ('L pack', '3S1P', 54.0) | L pack 3S1P 54 Wh | agrees |
| 05 | `safety_limits.slope.stop_and_sit_deg` | 7 | above 7 degrees for 0.5 s | agrees |
| 06 | `keel_interface.mechanical.numbers.dowel_x_mm[0]` | 30 | 30 | agrees |
| 06 | `keel_interface.mechanical.numbers.dowel_d_mm` | 4 | Ø4 dowel, round hole x = +30 | agrees |
| 06 | `keel_interface.connector_layout.pitch_mm` | 3.0 | 3 pitch | agrees |
| 06 | `keel_interface.connector_layout.pin_1_mm` | [9.0, 24.5] | pin 1 x = 9 | agrees |
| 06 | `keel_interface.connector_layout.pin_1_mm[1]` | 24.5 | row 1, y = 24.5 | agrees |
| 06 | `keel_interface.connector_layout.pin_8_mm[1]` | 27.5 | row 2, y = 27.5 | agrees |
| 06 | `keel_interface.mechanical.numbers.core_plate_t_mm` | 4 | 4 | agrees |
| 06 | `keel_interface.identity_chip.contents[5]` | CRC-32 | CRC-32 | agrees |
| 07 | `realtime_controller.pin_map_rp2350_proposed.charger_power_good` | 7 | 7 charger power good | agrees |
| 07 | `sensors.cliff_bow_left.part` | Single-zone time-of-flight, VL6180X class behind a TCA9548A  | VL6180X class, TCA9548A | agrees |
| 08 | `electronics.block_diagram[0] (power-good)` | PAD (15 V; dead until magnet and identity check) -> belly co | GPIO 7 (DOCK_POWER) | agrees |
| 08 | `power.rails 5V1_PI` | {'name': '5V1_PI', 'V': 5.1, 'A': 5, 'feeds': 'Raspberry Pi' | 5.1 V, 5 A | agrees |
| 08 | `power.budget_W.moving` | 19.2 | 19.2 | agrees |
| 09 | `sensors.camera.fov_deg` | {'horizontal': 80, 'vertical': 60, 'basis': 'Assumed for a w | FOV 80 x 60 deg | agrees |
| 09 | `sensors.depth_8x8.fov_deg` | {'horizontal': 45, 'vertical': 45, 'diagonal': 65, 'basis':  | FOV 45 x 45 deg | agrees |
| 09 | `safety_limits.cliff.expected_floor_distance_mm.bow.tall` | 68.2 | 68.2 | agrees |
| 09 | `safety_limits.cliff.expected_floor_distance_mm.stern.standing` | 21.8 | 21.8 | agrees |
| 09 | `sensors.camera.position_mm` | [89, 0, 255] | (89, 0, 255) | agrees |
| 10 | `joints C1 blade_mm` | {'length_pivot_to_tip': 40, 'height_root': 12, 'height_tip': | Blade 40 long, 12 tall at the root, 4 at the tip | agrees |
| 10 | `landmarks Head x/z (130 x 88)` | Smooth egg 130 long, | egg 130 x 88 | agrees |
| 10 | `landmarks Crest z 'tip at 309.4 when up'` | 287; tip at 309.4 when up | Tip z = 309.4 when up | agrees |
| 11 | `dock.profile.rim_ramp_deg` | 16 | rim ramp 16 deg | agrees |
| 11 | `dock.profile.flat_top_to_radius_mm` | 105.6 | flat top to R105.6 | agrees |
| 11 | `dock.size_mm.diameter` | 260 | Ø260 | agrees |
| 11 | `dock.wheel_groove.radius_mm` | 96 | R96 | agrees |
| 12 | `undercarriages.wade.envelope_with_duck_mm.height_ready_stance` | 465.0 | 465 ready stance | agrees |
| 12 | `undercarriages.wade.envelope_with_duck_mm.height_ready_stance_crest_flat` | 446.0 | 446 mm | agrees |
| 12 | `undercarriages.wade.mass_g.design_mass_with_duck` | 2640 | 2640 g | agrees |
| 12 | `undercarriages.wade.mass_g.kit` | 1372.0 | 1372 g | agrees |
| 13 | `CAD parts.json head_shell_upper size x (cad builder)` | 130 | 130 | agrees |
| 13 | `parts.bill.material (silicone cap note on bill_tip)` | PETG core, TPU 95A tip with a bonded silicone cap (Shore 30A | After printing: bonded silicone cap | agrees |

Several rows are not plain spec numbers:
- "egg 130 x 88" and "Tip z = 309.4" come from the spec landmark text.
- 61.4 cc is the CAD check-report figure.
- 130 on sheet 13 is the CAD bounding size of the upper head shell, from `cad/out/parts.json`.

## What is checked and what is not

- **Checked by script:**
  - Every spec number shown (407 texts) equals the spec now.
  - All 62 spec part rows are in the parts list.
  - 14 dimensions agree with the CAD geometry within 0.6 mm, now including the standing and tall heights.
  - Every title block shows revision B.
  - Sheet format, file counts and sizes.
- **Not checked by script:**
  - That dimension lines land exactly on CAD edges. They are placed from spec coordinates in the same frame and scale.
  - Text crossing drawn lines (checked by eye only).
- **Not tested:**
  - Opening the SVG or PDF in CAD or drawing-office software.
  - Printing on paper.

## Assumptions a bench test must confirm

These are drawn as the spec states them. None has been measured on a real part:
- **Fields of view:** camera 80 x 60 deg, depth sensor 45 x 45 deg (sheet 09). The spec marks both as assumed until the parts are chosen.
- **Camera module:** split lens head and bridge board (sheets 04, 07, 13). Size, 3 + 5 g mass and field of view are assumptions. The camera shutter is described only in words.
- **Keel connector:** 3.0 mm pitch and the pin positions (sheet 06). Check them against a real Micro-Fit 3.0 class housing before plates are cut. The connector current rating is from memory; no pin should carry more than 5 A.
- **Dock groove:** whether it centres the robot (sheet 11, gate G1). The contacts stand 3 mm proud of the flat top.
- **Cliff sensors:** the trigger distances by pose (sheet 09) and the 10 ms trigger timing. Glossy black floors read as "no floor".
- **Neck and head envelope (sheet 03):** it comes from the CAD collision map. A neck rig must confirm it before the spine enforces it.
- **Hub motor figures:** 260 g, rated and locked torque. These are listing figures, not measured; bench gate on sheet 03.
- **Tall pose:** hip 33 deg is exactly the controller clamp, with no margin (CHANGES.md "Not resolved").
- **Measured heights:** they assume the body pitches rigidly about the tail-wheel axle.

## Dropped or simplified

- Sheet 04 internals and sheet 12 legs are drawn from spec boxes and CAD envelopes. No wiring or fasteners are drawn, because those spec rows have no solids (SPEC_ISSUES 11).
- The Wade walking-carriage heights (406 / 392 mm) are still revision A figures, marked on sheet 12 (SPEC_ISSUES B2).
- The head cradle and wrist bracket have no part rows (SPEC_ISSUES 12).
- There are no per-sheet PDF files; thumbnails are in `png/thumbs/`.
