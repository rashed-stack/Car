# CAD (`cad/`): how to apply this bundle and rebuild the generated outputs

All paths are relative to `robot/`. "Py-cad" is the Python environment with CadQuery, trimesh and manifold3d (here: `scratchpad/cadenv/bin/python`). `render.py` also needs Node with Playwright and its Chromium (`NODE_PATH` pointing at the `node_modules` that holds `playwright`) and a three.js directory in `RISHA_THREE_ROOT` (see `cad/README.md`, "Environment"); the pinned package list of Py-cad and its install lines: `../PREPARED-OUTPUTS.md`, "Tools a landing team must install". Run every heavy command at low priority (`nice -n 19`), one at a time. Total run time here: about 32 minutes (4 shared cores).

## 0. Before you start

1. Revision C design files are installed: APPLY step 1 is done and `sha256sum design/spec.json` prints `7c9fa276442d314586af05a4d58c400a8ea370070bc9c825b1998711a2ce1059`. Every CAD script reads `design/spec.json`.
2. The official `cad/` has not moved since this bundle was made:
   ```sh
   sha256sum -c design/rev-c/apply/cad/base.sha256 | grep -v ': OK$'     # prints nothing
   ```
   `base.sha256` lists the 172 files under `cad/` of the base copy (made 2026-12-16 00:17 UTC from the official tree; `__pycache__` left out). Checked against the official tree on 2026-12-16 03:35 UTC: 0 lines not OK (`logs/official_vs_base.log`). If a line prints, look at that change before going on: `cad.diff` may still apply, but the figures below were made without it.

## 1. Apply the diff (under 1 s)

**`cad.diff` replaces the three `patch` lines of APPLY step 2.** It already contains `proposals/mech_cad.diff` (its `cad/` part) and `proposals/auditfix_cad.diff`, plus this install's own changes (`render.py` underside view, `README.md`, `SPEC_ISSUES.md`, `VERIFICATION.md`). The `drawings/` part of `mech_cad.diff` is in the drawings bundle (`../drawings/drawings.diff`). So do **not** also apply `mech_cad.diff` or `auditfix_cad.diff`: the patches would be applied twice and fail.

```sh
patch -p1 --dry-run < design/rev-c/apply/cad/cad.diff     # 17 "checking file cad/..." lines, exit 0
patch -p1           < design/rev-c/apply/cad/cad.diff     # 17 "patching file" lines, exit 0
```

Expected: exit 0 both times, no `.rej` or `.orig` files. Files: `README.md`, `SPEC_ISSUES.md`, `VERIFICATION.md`, `check.py`, `keepout.py`, `params.json`, `render.py`, `risha_cad/{body,core,duck,glide,model,wade}.py`, and new `cliff.py`, `margin.py`, `tip.py`, `wade_keel.py`. Afterwards `sha256sum cad/params.json` = `a04a64df67a9ef4f94e895414b072b1b916e81ce9bdb91ada81b7051e89b2093`, `cad/check.py` = `399865333eecba2f2555025c3a295b356340fc36e2503c153c0bb3456a3adb47`, `cad/render.py` = `def862e1c6e42e43150483918b0857a8543c889b98b4f4e4b94f215d28d6f0fb`. Tested on a fresh copy of the base with the design step applied: `logs/bundle_test.log`.

(Equivalent route: APPLY step 2's three `patch` lines give the same code except `render.py` and the three documents; checked in `logs/apply_route_vs_bundle.log`.)

## 2. Rebuild the generated outputs (in this order)

```sh
cd cad
nice -n 19 python build.py           # 1
nice -n 19 python views.py           # 2  (must run before the drawings)
nice -n 19 python check.py           # 3
nice -n 19 python expressive.py      # 4
nice -n 19 python cliff.py           # 5
nice -n 19 python tip.py             # 6
nice -n 19 python margin.py          # 7
cd ..
KO_MARGIN=2 nice -n 19 python cad/keepout.py check    # 8  (long)
nice -n 19 python cad/wade_keel.py                    # 9
cd cad
KO_PART=0/3 nice -n 19 python keepout.py check        # 10a  plain safe-range check, three parts
KO_PART=1/3 nice -n 19 python keepout.py check        # 10b
KO_PART=2/3 nice -n 19 python keepout.py check        # 10c
nice -n 19 python check.py           # 11  again, so CHECK_REPORT.md copies the revision C keepout result
nice -n 19 python render.py          # 12  14 renders (needs Node, Playwright, RISHA_THREE_ROOT)
nice -n 19 python print_guide.py     # 13
cd ..
```

Steps 1 to 9 are APPLY step 2 exactly. Steps 10 and 11 are not in APPLY: without them the tracked `out/keepout-check-0.json` to `-2.json` stay at revision B (the margin run writes `out/keepout-margin-0.json` instead) and `CHECK_REPORT.md` quotes the revision B result "blocked: 3770". Steps 12 and 13 are APPLY step 2's "check by eye" line.

| # | Command | Run time here | Expected result (this run, log in `logs/`) |
|---|---|---|---|
| 1 | `build.py` | 95 s | exit 0; "Done: 67 parts (+24 Wade), 0 fallback log entries, 0 invalid solids"; `risha_glide_sit.step` 4.15 MB, `risha_glide_stand_tall.step` 4.32 MB, Wade 3.31 MB, GLB 1.86 MB (`cad_build.log`) |
| 2 | `views.py` | 6 s | exit 0; 9 SVG files (`cad_views.log`) |
| 3 | `check.py` | 53 s | exit 0; `checks: {'PASS': 32, 'WARN': 1, 'FAIL': 0, 'INFO': 1}`; envelope 262.0 x 204.4 x 308.8 mm; standing 315.6, tall 318.1; "blocked by parts that are not removed for the swap: none"; side tip within 0.3 deg of 21.7 (`cad_check.log`) |
| 4 | `expressive.py` | 4 s | "expressive poses: 15 of 15 free" (`cad_expressive.log`) |
| 5 | `cliff.py` | 27 s | "spec bow sensor (100, 84, 24): view cone blocked by {'sit': {}, 'stand': {}, 'tall': {}}" (`cad_cliff.log`) |
| 6 | `tip.py` | 3 s | worst roller row 21.59 / 24.48 / 21.98 deg, mass 2379 g, "tip rule ... PASS" (`cad_tip.log`) |
| 7 | `margin.py` | 65 s | "margin check (2 deg): PASS", H2 free [-36.0, 41.0], 0 of 2450 head-grid samples blocked (`cad_margin.log`) |
| 8 | `KO_MARGIN=2 keepout.py check` | 872 s | "envelope part 0/1: 156 cells, 9828 samples, 0 blocked"; "keepout check part 0/1: PASS" (`cad_keepout.log`) |
| 9 | `wade_keel.py` | 3 s | "Wade keel screw access (battery removed): PASS", 4 screws blocked by nothing (`cad_wade_keel.log`) |
| 10 | `keepout.py check`, KO_PART 0/3, 1/3, 2/3 | 254 + 246 + 196 s | each "PASS"; 46 + 46 + 45 cells, 2898 + 2898 + 2835 samples, 0 blocked (`cad_keepout_plain_{0,1,2}.log`) |
| 11 | `check.py` again | 45 s | the same 32 / 1 / 0 / 1; `CHECK_REPORT.md` now reads 137 cells, 8631 samples, blocked 0 (`cad_check2.log`) |
| 12 | `render.py` | 38 s | 14 PNG in `out/renders/` (13 revision B views plus `underside`) (`cad_render.log`) |
| 13 | `print_guide.py` | 1 s | "PRINT_GUIDE.md: 21 printed parts, about 536 g, about 19 h (estimates)" (`cad_print_guide.log`) |

Run times are wall clock at `nice -n 19` on 4 shared cores; they vary. Any other figure that differs must be explained before going on (APPLY rule). The one WARN is the combined N1 x N2 neck map, as in revision B.

**Check by eye** (APPLY step 2): `out/renders/underside.png` shows four keel screws reachable from below (front pair 16 mm apart behind the bill, rear pair 50 mm apart); `out/renders/cutaway_left.png` shows the boost board across the hull, the low-profile fan in the stern and the smaller speaker in the head.

## 3. What the rebuild changes (generated files the repository tracks)

Compared with the base (`logs/cad_generated_vs_base.txt`, `diff -rq`, `out/_tmp/` and `__pycache__` left out):

- changed: `CHECK_REPORT.md`, `PRINT_GUIDE.md`; `out/check-report.json`, `out/expressive-poses.json`, `out/keepout-check-0.json`, `-1.json`, `-2.json`, `out/parts.json`; `out/risha_glide.glb`, `out/risha_glide_sit.step`, `out/risha_glide_stand_tall.step`, `out/risha_wade_ready.step`; all 91 files in `out/step/`; 13 of 21 files in `out/stl/`; all 13 revision B files in `out/renders/`; all 10 files in `out/views/` (9 SVG and `views.json`).
- new: `out/cliff-study.json` (635 KB), `out/margin-check.json`, `out/tip.json`, `out/wade-keel.json`, `out/keepout-margin-0.json`, `out/renders/underside.png`. Commit them with the rest: they are the evidence for the new revision C checks (the official tree had no such files because the scripts are new).
- unchanged: `out/build-log.json`, `out/poses.json`.
- not tracked: `out/_tmp/` (build cache; `cad/.gitignore`).

The largest file is `out/risha_glide_stand_tall.step`, 4.32 MB (under the 5 MB limit). `out/` is 24 MB in all without `_tmp/`.

STEP, GLB and PNG files are not expected to be byte-identical between runs (not tested); compare the figures above, not the bytes.
Measured since (2026-12-18): the first body checker's clean rebuild differs from `logs/cad_generated.sha256` in 101 of 155 files (time stamps and run times; in the three assembly STEP files also the order of the colour records), with the same figures; after a rebuild make the hash list again (`../PREPARED-OUTPUTS.md`, "The remaining risk").

## 4. The finished outputs of this run

In the private copy: `scratchpad/revc/install-body/robot/cad/out/` (with `CHECK_REPORT.md` and `PRINT_GUIDE.md` in `scratchpad/revc/install-body/robot/cad/`), where `scratchpad` is `/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad`. `logs/cad_generated.sha256` lists the sha256 of each of those 155 files. If that copy still exists, copying those files in is a shortcut for step 2 (after section 1; instead of section 2). Run from `robot/`:

```sh
IB=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-body/robot
sed 's/^[0-9a-f]\{64\}  //' design/rev-c/apply/cad/logs/cad_generated.sha256 > /tmp/cad_files.txt     # the 155 paths
wc -l < /tmp/cad_files.txt                                                                           # 155
tar -C "$IB" -cf - -T /tmp/cad_files.txt | tar -xmf -                                                # exit 0; -m gives the files today's date, so step 8 re-makes the part views (round 6, T02a)
sha256sum -c design/rev-c/apply/cad/logs/cad_generated.sha256 | grep -v ': OK$'                      # prints nothing
rm /tmp/cad_files.txt
```

The paths in the list are relative to `robot/` (`cad/CHECK_REPORT.md`, `cad/PRINT_GUIDE.md` and 153 files under `cad/out/`), so
the second `tar` writes them in place; files under `cad/out/` that the list does not name are left as they are. Run once by
the close5-body lane on 2026-12-17 on a fresh copy of the base with `cad.diff` applied: 155 paths, both `tar` exit 0, 155 of
155 OK (`../design/logs/close5_body_fresh_proof.log`). The scratchpad may have been cleared, so the commands above are the
install path.
The same 155 files are also kept in the repository since 2026-12-17: `design/rev-c/apply/cad/cad-outputs-revC.tar.gz` (sha256 `8a45a1ba...`, 7,895,456 bytes); if the private copy is gone, use the step 7 fallback in `../PREPARED-OUTPUTS.md` instead of rebuilding.

## 5. Then

APPLY step 3 (drawings): see `../drawings/REGENERATE.md`. The drawings read `cad/out/views/` and `cad/out/parts.json`, so step 2 here must be finished first.
