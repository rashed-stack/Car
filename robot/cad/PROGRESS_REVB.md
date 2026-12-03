# CAD: revision B progress

Scratch: `apply-work/cad/` in the session scratchpad (logs, caches, scene files; revision A outputs moved to `apply-work/cad/out_revA`).
Run with RISHA_TMP=apply-work/cad/cache RISHA_SCRATCH=apply-work/cad/scenes RISHA_THREE_ROOT=<scratchpad>/cad-work/three, cadenv python.

## Done
- Step 1: sources copied from design/rev-b/cad (check.py, params.json, expressive.py, keepout.py, risha_cad/core.py, duck.py, export.py, kin.py). Spec path in core.py points at design/spec.json. Recursive diff now shows only docs, print_guide.py and core.py (spec path) differ.
- Step 2: clean build with Wade: 67 parts (+24 Wade), 0 fallbacks, 0 invalid solids, 63 s. Assemblies 4.78 / 4.97 / 3.95 MB, GLB 1.72 MB. Log: apply-work/cad/build.log

## Next
- Step 3: check.py, expressive.py, keepout.py check
- Step 3 (part): check.py 23 PASS, 1 WARN, 0 FAIL, 1 INFO (extra PASS = Wade check, skipped by --no-wade in the working copy); expressive.py 15 of 15 free. keepout.py check running in 3 parts in the background (logs apply-work/cad/keepout-{0,1,2}.log, outputs out/keepout-check-{0,1,2}.json).
- Step 4: Wade measured (apply-work/cad/scripts/wade_measure.py -> apply-work/cad/wade_measure.json; pose_tops.txt): ready 464.8 crest up, 446.0 crest flat; kit 1226.3 g drawn + 150 g not drawn = 1376.3 g; walking carriage pose undefined. Not yet written to SPEC_ISSUES.
- Step 5: render.py now also renders tall_three_quarter_front and tall_side_left (13 PNGs); views.py 9 SVGs. Looked at all renders (contact sheets in apply-work/cad/sheet_*.jpg, cmp_*.jpg against revision A): same duck, nothing out of the head in the cutaway, wheels on the ground (stand/tall drive wheel bottom -0.01 mm, tail wheel 0.07/0.14 mm).
- Step 6: print_guide.py regenerated PRINT_GUIDE.md: 22 printed parts, about 536 g, about 19 h (estimates). print_guide.py now adds the revision B silicone cap on the bill tip (spec bill row) to the bill_tip section and the not-printed list.
- Step 7 (part): SPEC_ISSUES.md: entries 1-22 marked (1-18, 21 resolved with CHANGES rows; 19, 20, 22 open); "Revision B" section B1-B6 added. Wade assembly STEP re-import: 131 solids, 0 invalid (apply-work/cad/wade_step_check.log).
- Step 7 (part): README.md rewritten with revision B numbers. check.py gained a report-only section that copies expressive.py and keepout.py results into CHECK_REPORT.md (not counted in totals; no check changed). Still to do: merge keepout results, rerun check.py, write VERIFICATION.md.
- Step 3 (rest): keepout.py check, 3 parts: 145 cells, 9,135 samples, 0 blocked, PASS (out/keepout-check-{0,1,2}.json). check.py rerun after the report-only edit: same 23 PASS, 1 WARN, 0 FAIL, 1 INFO; CHECK_REPORT.md now includes the expressive and keepout tables.
- Step 7: VERIFICATION.md rewritten from this run's logs. All steps finished.

## Next (if someone continues)
- Nothing required. Optional: `python keepout.py map` (not re-run); measure the Wade walking-carriage heights once the spec names the walking neck pose (SPEC_ISSUES B2).

## Engineering review fixes (M1 to M11), 2026-12-03

Scratch: `fix-eng/` in the session scratchpad. It holds:
- the old-state copy, the dev copy and the spec-proposal copy
- logs `log_build.txt`, `log_check.txt`, `log_ko_{0,1,2}.txt`, `log_expr.txt`, `log_views.txt`, `log_render.txt`, `log_pg.txt`
- proof files `proof_oldstate_check.txt` and `proof_m10_*.txt`

- Done:
  - check.py rewritten (contact rule; every pair; unlisted overlap = FAIL; keel, print, STL, wall and side-tip checks; head sweep with the bracket and cradle).
  - Model fixes for M1 (package side), M3 (turrets and crest pin bore), M5, M6, M7, M8 and M9.
  - Spec conflicts listed with proposal ids.
  - STEP entity compaction.
  - A clean full build with Wade, then expressive, keepout (3 parts in sequence), check, views, render and print_guide.
  - README, VERIFICATION and SPEC_ISSUES updated from this run.
- Result:
  - check 24 PASS, 9 WARN, 0 FAIL, 1 INFO.
  - Expressive 9 of 15.
  - Keepout 3,770 of 9,135 blocked (H3 servo at the H2 corners; proposal P2).
  - The old state under the same check: 11 FAIL.
- Next (needs the spec owner): decide proposals P1 to P10 in `review/body/SPEC_CHANGES_PROPOSED.md`, then rebuild this package and the drawings.
