# Progress: drawings to revision B

Task: APPLY.md step 3. Spec: design/spec.json (revision B). Scratch: the session scratchpad apply-work folder.

## Done
- Step 0: read APPLY.md, CHANGES.md, AUDIT.md, README, VERIFICATION, SPEC_ISSUES.

## Next
- 1. Regenerate sheets (make_all.py), fix sheet modules for rev B, check.py -v passes.
- 2. Notes for resolved issues; 3. look at sheets, 40+ hand spot checks; 4. PDF/PNG; 5. README/VERIFICATION/SPEC_ISSUES.
- First regeneration done with unchanged code: 123 pass, 0 fail, 3 warnings (03 and 05 text outside border; standing height now 316 vs CAD 315.6). Rev A copy of the package kept in scratch apply-work/drw/revA-backup.
- Found hard-coded rev A content to fix: s01 notes, s03 N2 zero/H2 note, s04 notes, s05 labels, s06 connector/dowels, s07 blocks, s08 power-good, s09 FOV from layout.json, s10 crest geometry, s11 dock profile, s12 Wade heights, check.py standing warn, REV letter.
- Edited (code): draft.py REV from spec, check.py (rev check, standing/tall height checks), layout.json (rev B, fov removed), s01, s03 (envelope table), s04 notes, s05 (track dim, skeg col, slope), s06 (numbers, connector layout). Not yet looked at.
- Sheets 01, 03, 05, 06 code done and looked at once (03 envelope table moved to right column). Next: 07, 08, 09, 10, 11, 12, 13, then full run.
- All sheet modules edited (07 labels/pins, 08 power-good, 09 FOV from spec, 10 crest from spec, 11 dock profile, 12 Wade footnote). Full make_all: 141 pass, 0 fail, 0 warn. Next: look at every sheet, fix layout; spot checks; docs.
- Round 1 visual review done on all 15 sheets; fixes applied to 02b (full material texts), 04, 05, 06, 07, 08, 09, 11, 13 (bill silicone cap). make_all: 141 pass, 0 fail, 0 warn. Next: round 2 look at changed sheets, then spot checks, docs.
- Round 2 look at changed sheets (05, 06, 07, 08, 09, 11) at 1800 px: no overlaps, nothing off the sheet. PDF page 7 rendered back with pdftoppm and matches.
- 67 hand spot checks against spec.json: all agree (table in VERIFICATION.md).
- Negative test: mutated spec copy (height 310, part renamed, revision C) gives 21 failures, exit 1.
- Full rebuild from scratch (part views too): 21.7 s, 141 pass, 0 fail, 0 warn; PDF 15 pages 2.56 MB; largest file 2.5 MB.
- SPEC_ISSUES.md: 1-10, 13, 14 marked resolved with CHANGES rows; 11, 12 still open; Revision B section B1-B7 added.
- README.md, VERIFICATION.md, PROGRESS.md updated. All steps done.
- Engineering review fixes (M5, M9, M10), 2026-12-03:
  - draft.py: `data-cad` on values, and CADF for keel openings measured by cad/check.py.
  - check.py: CAD-feature check (0.5 mm), required list, keel features cut, and a head-width spec warning (P10).
  - s01: head widths from the CAD. s06: hole and slot drawn from the CAD; dimensions carry data-cad.
  - s13: print_bbox_mm (no pins); the liner is not printed.
  - s04: new check ids.
  - Full make_all: 154 pass, 0 fail, 1 warn (P10); PDF 2.57 MB.
  - The new check on the old sheet sources: 6 failed (7 with the eye width measured against the CAD: 114 shown, 114.72 CAD).
