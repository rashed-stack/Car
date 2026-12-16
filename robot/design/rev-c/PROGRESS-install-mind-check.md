# Progress: independent check of the mind-side bundles (install-mind-check)

Private copy: scratchpad/revc/install-mind-check/. Output: design/rev-c/apply/CHECK-MIND.md.

## Log
- 2026-12-16 12:35Z K0 started, no prior entries. Rule 11: candidate rev-c/spec.json sha 9c21c9eb... (unchanged); labelled C in memory = 7c9fa276..., equal to install-mind/robot/design/spec.json. No re-run needed. Integration lane log says finished 12:33Z.
- 2026-12-16T12:34Z K1 fresh copy of official tree (no heldout_r9). base.sha256: firmware/brain/integration/sim/docs/cad/drawings 0 changed; persona 2 changed (round4 PROGRESS-audit.md, tests/test_round4_fixes.py) + 1 new (evals/round4/AUDIT.md); design 3 (progress files, evidence/recheck/tools/mut_lead.sh). Guide step 0 as expected; step 1 merge 229807 B 129 steps, budgets PASS 5 warn, spec 7c9fa276; step 2: 13 files, 379 vectors, limits 9dc2e59b, vectors 75e0e796, checks up to date, selftest ok, 334 passed.
- 2026-12-16T12:44Z K2 step 3: 36 files, build ok, ctest 183/183, smoke passed, scenarios 93/93 (twice; a first attempt inside a piped brace group printed no line, re-run alone rc 0).
- 2026-12-16T12:54Z K3 step 4: patches 2, 3, 47, STOP_DESIGN; gen_expressions 13, matches; brain pytest 1324 passed in 494 s; see doc_counts/quickstart in logs/landing_step4b.log
- 2026-12-16T12:56Z K4 doc_counts rc 0, quickstart 'stood, glided, refused to drive in tall, sat'. step 5: dry 0, 18 files, no rej/orig, 13 expr matches, RESULT: PASS x3, persona 99 passed.
- 2026-12-16T13:00Z K5 step 6: integration dry 0, 20 files, collision_free check rc 0; run_all.sh run 1 started (W/run_all.log). Hygiene: test names base vs after listed (protocol 1, brain 9, integration 2, firmware 1 renamed: all match REPORTs); no added skip/xfail except 2 integration skip-if-no-host; wrote tools/mutate_check.py (55 mutations F01-F26, V01-V13, B01-B16).
- 2026-12-16T13:27Z K6 run_all run 1: 15 of 17 steps passed; brain 1 failed/1323 (timing test_w3 5000 chars 6.10 ms vs 5 ms) and doc count step failed with it; ctest, smoke, quickstart, scenarios, protocol 334, persona 99, integration 72+72, collision_free, cross_check, diff 81/81, brain lost 990.6/974.3/1285.0 ms passed. w3 alone x3: see logs/timing_w3_alone*.log
