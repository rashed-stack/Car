# Progress: engineering fixes M1 to M11

Work was done on private copies in the session scratch area (`fix-eng/`). Only robot/cad, robot/drawings and the named review files were changed in the repo.

- [x] Old state rebuilt in scratch and every finding reproduced. The new check.py on the old state gives 11 FAIL (`fix-eng/proof_oldstate_check.txt`).
- [x] check.py rewritten: contact rule, every pair, unlisted overlap = FAIL; keel, print, STL, wall and side-tip checks; head sweep with the bracket and cradle.
- [x] Model fixes: M1 (package side), M3 (turrets, crest pin bore), M2 (wrist bracket), M5, M6, M7, M8, M9.
- [x] Spec proposals tested on mutated spec copies. Variant A: check 25 PASS / 5 WARN, expressive 15 of 15, keepout 0 of 9,135 blocked. Variant B rejected.
- [x] review/body/SPEC_CHANGES_PROPOSED.md written (P1 to P10).
- [x] Sources copied to robot/cad; out/ removed; clean full build with Wade. The STEP stand/tall assembly hit 5.09 MB and was fixed by lossless entity compaction (now 4.90 MB).
- [x] expressive.py (9/15), keepout.py check in 3 parts one after another (3,770 of 9,135 blocked, M2/P2), check.py (24 PASS, 9 WARN, 0 FAIL, 1 INFO), views.py, render.py, print_guide.py.
- [x] cad docs updated: README, VERIFICATION, SPEC_ISSUES, CHECK_REPORT (generated), PRINT_GUIDE (generated), PROGRESS_REVB.
- [x] Drawings:
  - sheet 01 head widths from the CAD; sheet 06 slot and hole from the CAD; sheet 13 uses print_bbox_mm and drops the liner; sheet 04 uses the new check ids.
  - M10 data-cad check, which fails on the old sheets.
  - make_all from scratch: 154 pass, 0 fail, 1 warn (P10); PDF 2.57 MB.
  - Docs updated.
- [x] FIXES-engineering.md written.
- [x] No file over 5 MB; design/ untouched; no git writes.
