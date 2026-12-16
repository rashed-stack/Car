# Progress: independent re-check, round 2 (install-mind-recheck-2)

Private copy: scratchpad/revc/install-mind-recheck-2/ (robot = fresh copy of the official tree, made by tar
without caches and without persona/evals/heldout_r9).

- 2026-12-16 21:35 start. Candidate spec.json sha256 9c21c9eb...; labelled "C" 7c9fa276... = install-mind/robot/design/spec.json: unchanged, nothing to re-run.
- 2026-12-16 21:36 fresh copy of the official tree made (tar, no caches, no heldout_r9).
- 2026-12-16 21:55 landing steps 0-3 on the fresh copy (tools/landing.sh, logs/landing.log): step 0 only the two named persona files differ; step 1 229807 bytes 129 steps, PASS, spec 7c9fa276; step 2 13 files, 379 vectors, limits 9dc2e59b, vectors 75e0e796, 334 passed; step 3 36 files, build ok, ctest 186/186, smoke passed; run_scenarios summary line empty inside the script (to re-run alone).
- 2026-12-16 22:00 M101 checked: brake_mm reads limits.json (2000, 200); old vs new formula max diff 2.8e-14 mm over 0..399.9 mm/s. Audit tidy of a full 4 MB log (4 files) blocks 50-71 ms on this machine (stall limit 1.0 s).
- 2026-12-16 22:25 landing steps 3-6 done: 93 of 93 scenario runs (line was only buffered); brain 2/3/48 files, STOP_DESIGN patched, 13 expressions matches, 1338 passed in 496.6 s, doc_counts rc 0, quickstart "stood, glided, refused to drive in tall, sat"; persona 18 files, nothing left over, PASS x3, 99 passed; integration 20 files, collision_free matches. Copy for mutations: mut/robot.
- 2026-12-16 22:20 new fault found: a torn UTF-8 line at the end of audit.jsonl raises UnicodeDecodeError in AuditLog.tidy (not caught: callers catch OSError only): RishaApp does not start; in the running app the daily tidy ends the lag watch task (tools/torn_line.py).
- 2026-12-16 22:50 run_all (fresh landed copy) so far: build, ctest 186/186, smoke, quickstart, scenarios, protocol 334, persona 99, brain 1338 (494.6 s), count, integration C++ 72 passed
- 2026-12-16 23:10 run_all on the fresh landed copy: ALL PASSED. cross-package 18 pass 0 warn 0 failed; integration 72 and 72; differential 82 of 82 agree; brain lost max 988.5 / 975.4 / 1285.2 ms (standing / arcs+spins / tall), all under 1400 ms. Landing step 7: budgets PASS, backups removed. Fresh tree = fixer's private copy (protocol, firmware, brain, integration identical; persona differs only by round 4's own newer AUDIT.md, PROGRESS-audit.md).
