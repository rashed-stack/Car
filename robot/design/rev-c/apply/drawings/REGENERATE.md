# Drawings (`drawings/`): how to apply this bundle and rebuild the sheets

All paths are relative to `robot/`. "Py-cad" is the Python environment with CadQuery and trimesh (here: `scratchpad/cadenv/bin/python`). `make_all.py` also needs Node with the `playwright` package and its Chromium for the PNG and PDF (`NODE_PATH` pointing at that `node_modules`; see `drawings/README.md`). Total run time here: about 25 s.

## 0. Before you start

1. APPLY step 1 (design files) is done: `sha256sum design/spec.json` prints `7c9fa276442d314586af05a4d58c400a8ea370070bc9c825b1998711a2ce1059`.
2. The CAD bundle is applied and its outputs rebuilt (`../cad/REGENERATE.md`, steps 1 and 2, at least `build.py` and `views.py`). The drawings read `cad/out/views/` and `cad/out/parts.json`; with the revision B views the check fails on width 176 (APPLY step 2 note).
3. The official `drawings/` has not moved since this bundle was made:
   ```sh
   sha256sum -c design/rev-c/apply/drawings/base.sha256 | grep -v ': OK$'     # prints nothing
   ```
   `base.sha256` lists the 79 files under `drawings/` of the base copy (made 2026-12-16 00:17 UTC; `__pycache__` left out). Checked against the official tree on 2026-12-16 03:35 UTC: 0 lines not OK (`logs/official_vs_base.log`).

## 1. Apply the diff (under 1 s)

**`drawings.diff` replaces the `sed` line of APPLY step 3 and the `drawings/` part of `proposals/mech_cad.diff` (APPLY step 2).** It contains: `layout.json` revision "B" -> "C" (the sed), the four sheet modules `mech_cad.diff` patches (`risha_draw/s02_exploded.py`, `s05_glide.py`, `s06_keel.py`, `s09_sensors.py`), and the updated `README.md`, `SPEC_ISSUES.md`, `VERIFICATION.md`. If `mech_cad.diff` was already applied to this tree, do not use this diff: run the sed of APPLY step 3 and copy the three documents from the private copy instead.

```sh
patch -p1 --dry-run < design/rev-c/apply/drawings/drawings.diff   # 8 "checking file drawings/..." lines, exit 0
patch -p1           < design/rev-c/apply/drawings/drawings.diff   # 8 "patching file" lines, exit 0
grep -n '"revision"' drawings/layout.json                         # 9:   "revision": "C",
```

Expected: exit 0, no `.rej` or `.orig`. Afterwards `sha256sum drawings/layout.json` = `484d095f1fb4822b6673a52597d331b213729751f932b3c94b419a6432d2dff8`, `drawings/risha_draw/s06_keel.py` = `44d63d26b4037ed0f49a064f0e80cec31f9e3d87a15c00e10f7f0529d5ce6bbb`. Tested on a fresh copy of the base with the design step applied: `logs/bundle_test.log`.

## 2. Rebuild the sheets, the PDF and the check (APPLY step 3)

```sh
cd drawings
nice -n 19 python make_all.py      # 21 s here
nice -n 19 python check.py -v      # under 1 s
cd ..
```

| Command | Expected result (this run; log in `logs/`) |
|---|---|
| `make_all.py` | exit 0; first "gen_views: 67 parts, 12 s, ... views/partviews.json.gz 0.17 MB"; 15 SVG sheets, 15 PNG (3000 x 2121) and thumbnails; "pdf ... risha-drawing-set.pdf 15 pages"; "index.html: 15 sheets"; its own check line "check.py: 155 passed, 0 failed, 0 warnings" (`draw_make.log`) |
| `check.py -v` | exit 0; **155 passed, 0 failed, 0 warnings**, including "PASS geometry overall width: spec 204, CAD 204.4" and the title-block revision "C" on every sheet (`draw_check.log`) |

`make_all.py` remakes the part line views only when `views/partviews.json.gz` is older than `cad/out/parts.json`. After the CAD rebuild it is, so the "gen_views: 67 parts" line must print. If it does not (for example because files were copied with their old dates), run `rm drawings/views/partviews.json.gz` and `make_all.py` again.

**Check by eye** (APPLY step 3): sheet 01 (general arrangement): the plan view shows the two outriggers beside the wheels, width 204; the title block says revision C. Sheets whose text changes beyond the title-block date: 01, 02b, 03, 04, 05, 06, 07, 08, 09, 11, 13, 13b; on 02, 10 and 12 only the date changes (list in `drawings/VERIFICATION.md`, "Revision C run").

## 3. What the rebuild changes (generated files the repository tracks)

Compared with the base (`logs/drawings_generated_vs_base.txt`, `diff -rq`):
- changed: all 15 `svg/sheet-*.svg`, all 15 `png/sheet-*.png`, all 15 `png/thumbs/sheet-*.png`, `risha-drawing-set.pdf` (2,574,693 bytes, 15 pages A3), `sheets.json`, `check-report.json`, `views/partviews.json.gz`;
- unchanged: `index.html`.

Sizes: `png/` 14 MB, `svg/` 1.6 MB; the largest single file is `png/sheet-02-exploded-view-and-parts-list-1-of-2.png`, 1.27 MB (under 5 MB). The PNG and PDF are not expected to be byte-identical between runs (not tested); compare the check result.

## 4. The finished outputs of this run

In the private copy `/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-body/robot/drawings/` (`svg/`, `png/`, `views/`, `risha-drawing-set.pdf`, `sheets.json`, `check-report.json`, `index.html`). `logs/drawings_generated.sha256` lists the sha256 of those 50 files. If the copy still exists, copying them in is a shortcut for step 2; afterwards `sha256sum -c design/rev-c/apply/drawings/logs/drawings_generated.sha256 | grep -v ': OK$'` run from `robot/` prints nothing, and `check.py -v` must still give 155 / 0 / 0. The scratchpad may have been cleared, so the commands above are the install path.
