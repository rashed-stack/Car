# Drawings: revision C install bundle, report

Mechanical owner, install stage 2 (prepare, do not install), 2026-12-16. Nothing in the official `drawings/` folder was changed. All work was done in a private copy of the repository.

## For the founder

**What changed.** The 15 drawing sheets and the PDF drawing set were redrawn from the revision C model. The title block on every sheet now says revision C. The main sheet shows the robot 204 mm wide, with the two side arms that carry the extra cliff sensors. The screw-pattern sheet shows the front pair of screws 16 mm apart. The sensor and power sheets show six cliff sensors and the stop button that cuts power.

**What it means.** The drawing check passes cleanly: **155 passed, 0 failed, 0 warnings**. Revision B had 154 passed and 1 warning: the head was drawn wider than the spec said. Revision C writes the real width, 118.6 mm, into the spec, so that warning is gone. The extra pass is a check on the new 16 mm screw spacing. No check was loosened.

**What it costs.** No money. Rebuilding the sheets and the PDF takes about 25 seconds, after the 3D model is rebuilt.

**What is not done.** Nothing was printed on paper. The 67-value spot check by hand in `drawings/VERIFICATION.md` was not redone; its figures are still revision B.

## What is in this bundle

| File | What |
|---|---|
| `drawings.diff` | One unified diff of `drawings/` (text files only), base copy against the private copy, `diff -ruN`. 8 files. sha256 `b3e7bc70143410a44164eb39689279aa12f54a823ff688eb663228148b6bb2d9`. |
| `base.sha256` | sha256 of the 79 files under `drawings/` in the base copy (`__pycache__` left out). |
| `REGENERATE.md` | How to apply the diff; `make_all.py` and `check.py -v` with expected results and run times; the generated files; where the finished outputs lie. |
| `REPORT.md` | This file. |
| `logs/` | `draw_sed.log`, `draw_make.log`, `draw_check.log`, `draw_chain.txt`, `draw_chain.sh`, `before_draw_check.log`, `media.log`, `make_bundles.log`, `bundle_test.log`, `official_vs_base.log`, `drawings_generated_vs_base.txt`, `drawings_generated.sha256`. Every file is under 10 KB. |

**Use `drawings.diff` instead of the `sed` of APPLY step 3 and instead of the `drawings/` part of `mech_cad.diff` in APPLY step 2.** Details in `REGENERATE.md`.

### What `drawings.diff` changes

| File | Lines +/- | Source |
|---|---|---|
| `layout.json` | +1 / -1 | APPLY step 3 sed: `"revision": "B"` -> `"C"` |
| `risha_draw/s02_exploded.py`, `s05_glide.py`, `s06_keel.py`, `s09_sensors.py` | +6/-0, +6/-2, +14/-5, +1/-1 | `design/rev-c/proposals/mech_cad.diff` (its `drawings/` part) |
| `README.md` | +6 / -3 | this install: revision C figures from this run |
| `SPEC_ISSUES.md` | +13 / -11 | this install (APPLY step 11): B1, B2, B3, B5, B7, E1, E3 resolved by revision C, each with its CHANGES.md row; 11, 12, B4, B6 stay open |
| `VERIFICATION.md` | +73 / -4 | this install: a "Revision C run" section; the revision B record kept below it |

## Detail: every command run, with its result

Environment: the private copy `scratchpad/revc/install-body/robot`, after the CAD step (`../cad/REPORT.md`): `cad/out/` rebuilt at revision C, `views.py` run. Python `scratchpad/cadenv/bin/python`; `NODE_PATH=/opt/node-tools/node_modules` for Playwright. Commands under `nice -n 19` (`logs/draw_chain.sh`).

### APPLY step 3, exactly as written

| Command | Result | APPLY expects |
|---|---|---|
| `sed -i 's/"revision": "B"/"revision": "C"/' drawings/layout.json` | exit 0; line 9 now `"revision": "C"` (`logs/draw_sed.log`) | |
| `cd drawings && python make_all.py` | exit 0, 21 s; part views remade (67 parts, 12 s); 15 sheets as SVG and PNG; PDF 15 pages, 2,574,693 bytes; index.html 15 sheets (`logs/draw_make.log`) | 15 sheets and the PDF |
| `python check.py -v` | exit 0, under 1 s: **155 passed, 0 failed, 0 warnings**; "PASS geometry overall width: spec 204, CAD 204.4"; title block revision C on all 15 sheets (`logs/draw_check.log`) | 155 / 0 / 0 |

Every figure equals the guide's expected figure.

### Looked at by eye

- Sheet 01, general arrangement: the top (plan) view shows the two outriggers outboard of the wheels; width 204 dimensioned in the front and plan views; title block REV C; mass table roll-up 2379 g, design 2522 g.
- Sheet 06, keel interface: front screw pair 16 apart, rear pair 50 apart, both dimensioned; no text off the sheet.
- Sheets 02, 03, 04 and 08 were made into founder-page images but not read line by line; `check.py` found no overlapping text and no text outside the border on any sheet.

### Tests before and after

| | Revision B (copy of the untouched base, no rebuild) | Revision C (private copy) |
|---|---|---|
| `check.py -v` | 154 passed, 0 failed, 1 warning: head width across the eye turrets, CAD 118.56 against the spec's about 114 (`logs/before_draw_check.log`) | 155 passed, 0 failed, 0 warnings |

The check script itself was not changed. The warning went because the revision C spec gives 118.6 mm (CHANGES.md C-16); the extra pass is the new sheet 06 dimension "16" (C-1).

### Founder-page drawing images (not in the repository)

In `/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-body/media/`, made by `make_media.py` (`logs/media.log`): `sheet01.png` (general arrangement, 269 KB), `sheet02.png` (exploded view and parts list 1 of 2, 355 KB), `sheet03.png` (joint and motion layout, 288 KB), `sheet04.png` (core internal layout, 269 KB), `sheet06.png` (keel interface, 282 KB), `sheet08.png` (power tree and safety chain, 284 KB); each 2000 x 1414 px, reduced from the 3000 px sheets. The eight renders are listed in `../cad/REPORT.md`.

### Bundle made and checked (`logs/make_bundles.log`, `logs/bundle_test.log`)

1. `diff -ruN -x __pycache__ -x svg -x png -x views -x risha-drawing-set.pdf -x index.html -x sheets.json -x check-report.json base/robot/drawings robot/drawings > drawings.diff`.
2. The official tree's `drawings/` against `base.sha256` on 2026-12-16 03:35 UTC: all OK (`logs/official_vs_base.log`).
3. On a second fresh copy of the base with the design step applied (`design.diff`, exit 0) and `cad.diff` applied: `patch -p1 --dry-run < drawings.diff` exit 0 (8 files), `patch -p1 < drawings.diff` exit 0, no `.rej` or `.orig`; `diff -r` of the 29 text files of `drawings/` against the working tree: **0 differences**.

## Not done

- No print on paper.
- The 67-value hand spot check and the negative test in `VERIFICATION.md` were not redone (their figures are revision B and say so).
- Byte-for-byte reproducibility of the PNG and PDF was not tested.
- No git command was run; nothing was committed.
