# Lines that follow the close5-fix-body lane's numbers (2026-12-17)

Every number this lane changed, old and new, and where it is quoted. Lines marked "done" were corrected by this lane.

| Number | Old | New | Where | State |
|---|---|---|---|---|
| `budgets.py` PASS count | 572 | 583 | `design/REGENERATE.md` steps 1 and 12 | done |
| | | | `LANDING.md` step table (step 1) | done |
| | | | `LANDING-MIND.md` step 1 | done |
| | | | `docs/STATUS.md` (inside `docs.diff`), read by `check_docs.py` against `design/budgets-report.txt` | done (docs bundle re-made) |
| | | | `docs/test_check_docs.py` D10 (needle 583, planted stale 572) | done |
| | | | `design/rev-c/APPLY.md` lines 92 and 324 (already stale at 505; B202) | not this lane's file: deferred |
| privacy parts covered | 110 | 120 | `design/REGENERATE.md` step 1; `design/rev-c/APPLY.md` line 349 (already stale at 45; B202) | REGENERATE done; APPLY deferred |
| exclusions named | 347 | 336 | `design/REGENERATE.md` step 1 | done |
| `design/rev-c/budgets.py` sha256, bytes | `1936715e...`, 255,661 | `161860a3...`, 262,596 | `design/REGENERATE.md` "Before you start" and step 1; `LANDING.md` bundle table | done |
| `design/rev-c/budgets-report.txt` sha256, bytes | `48bfedc6...`, 76,892 | `04c2e479...`, 78,722 | `design/REGENERATE.md` "Before you start", step 1, outputs table | done |
| `design.diff` sha256, bytes, files | `42d53677...`, 755,398, 8 | `2f0bc504...`, 773,108, 8 | `design/REGENERATE.md` dated section; `LANDING.md` bundle table | done |
| `docs.diff` sha256, bytes, files | `64161fb8...`, 339,188, 23 | `31e37215...`, 339,188, 23 | `docs/REGENERATE.md` section 7; `LANDING.md` "Before you start", step 11, bundle table | done |

Unchanged (checked in the fresh proof): `merge_master.py` "229807 bytes, 129 steps logged"; spec `7c9fa276...` labelled,
`9c21c9eb...` unlabelled; MASTER_SPEC `7dde1882...`; the five warnings; `check_docs.py` 1,026 / 232 / 74 / 38; `test_check_docs.py`
68 passed; cad 155 of 155; drawings 155 passed; sim 97 of 97, stamp 0 of 52, 52 passed 2 xfailed; every mind figure.
