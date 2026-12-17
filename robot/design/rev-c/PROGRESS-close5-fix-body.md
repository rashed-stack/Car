# Progress: close5-fix-body lane (last closing round, body side)

Task: close B201 (minor) and the nits B202 to B206 of the "Re-check, last round" section of apply/CHECK-BODY.md.
Private copy: scratchpad/revc/close5-fix-body. Spec must stay 9c21c9eb...

- 2026-12-17 19:09 UTC: started; read CHECK-BODY "Re-check, last round"; spec 9c21c9eb; disk free 7.1G.
- 2026-12-17 19:12 UTC: budgets.py fix written in private copy (scripts/make_budgets_fix.py): 10 parts covered (110->120), 60 approved values, 336 exclusions (was 347), new B205 check; candidate 583 PASS 5 WARN 0 FAIL rc 0; before: X plants 11 of 12 pass (logs/before_plants_x.log).
- 2026-12-17 19:14 UTC: plants on fixed budgets (checker's plant.py): G 12/12, N 37/37, D 7/7 caught; S 9 caught + s10 crash (B206); T 15 caught + 5 crash (B206); X 10 of 12 caught (x6 Wade camera, x9 heartbeat pass: exact reasons written). Mutations M1-M5 (logs/mutations_fix.log): M2/M4 FAIL on new B205 line, M3 passes, M5 X 11 of 12 pass again.
- 2026-12-17 19:20 UTC: excluded-part plants 336: 242 pass by design (was 252 of 347), 81 caught by other checks, 13 crash. budgets.py 161860a3 (262,596 B), report 04c2e479 (78,722 B); steps 0+1 on base copy: merge 229807/129, spec 7c9fa276, 583/5/0; design.diff 8 files 773,108 B 2f0bc504 (was 42d53677 755,398), reproduces tree. docs: STATUS 572->583, test D10 needle 583/plant 572; docs.diff 31e37215 339188 B.
- 2026-12-17 19:23 UTC: staged apply/design (REGENERATE, logs), LANDING.md (583, docs 31e37215, B204 blocks steps 7, 8, 10), LANDING-MIND step 1; fresh proof started in background (scripts/fresh_proof.sh).
- 2026-12-17 19:25 UTC: fresh proof done 19:23:08-19:25:06 UTC (logs/close5_fix_body_fresh_proof.log): step0 six FAILED + 24 cache; step1 583/5/0, spec 7c9fa276, budgets 161860a3, report 04c2e479; cad comparison rc0, 155 OK; drawings 155 passed (NODE_PATH); sim blocks: 97 OK, stamp 0 of 52, 52 passed 2 xfailed, report byte-identical; docs 31e37215: check_docs PASS 1026/232/74/38, 68 passed (58.0 s); old 64161fb8 fails 1 line (design count 572 vs 583); step12 all pass; step13 backups removed.
- 2026-12-17 19:27 UTC: published to repo: budgets.py 161860a3, budgets-report.txt 04c2e479, apply/design (design.diff 2f0bc504), apply/docs (docs.diff 31e37215), LANDING.md, LANDING-MIND.md step 1. Spec 9c21c9eb unchanged.
- 2026-12-17 19:27 UTC: CHECK-BODY 'Response to the re-check, last round' appended.
- 2026-12-17 19:28 UTC: cleanup: fresh copy, base, install copy, docs trees and work design copy deleted (2.5M left: scripts, logs, small files); no background job; spec 9c21c9eb unchanged; 0 official files outside design/rev-c changed. Lane finished.
