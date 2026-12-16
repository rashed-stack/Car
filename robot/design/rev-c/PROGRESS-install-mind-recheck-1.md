# Progress: independent re-check, round 1, of the CHECK-MIND fixes (install-mind-recheck-1)

Private copy: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-mind-recheck-1/
Output: section "Re-check, round 1" appended to design/rev-c/apply/CHECK-MIND.md.

- 2026-12-16 17:45 step A done: candidate spec sha256 9c21c9eb... labelled C = 7c9fa276..., same as install-mind/robot/design/spec.json (no lead change). Fresh copy of official tree (no heldout_r9). Guide steps 0-3: step0 persona 2 files as expected; merge 229807 bytes 129 steps; budgets PASS 5 warnings; protocol 13 files, 379 vectors, limits 9dc2e59b, vectors 75e0e796, 334 passed; firmware 36 files, build ok, ctest 185/185, smoke passed, scenarios 93 of 93.
- 2026-12-16 17:44 step 4 brain: 2, 3, 47 files; STOP_DESIGN patched; 13 expressions matches; 1332 passed (502.8 s); doc_counts rc 0; quickstart stood, glided, refused to drive in tall, sat.
- 2026-12-16 17:47 step 5 persona (cp skipped, official copy): 18 files, no rej/orig, 13 expressions matches, RESULT PASS x3, 99 passed.
- 2026-12-16 17:47 step 6: integration 20 files, collision_free matches (rc 0); run_all.sh started in background (log work/run_all.log).
- 2026-12-16 18:04 run_all so far: build, ctest 185, smoke, quickstart, scenarios, protocol, persona, brain 1332 (529.9 s) + count, integration 72/72 cpp and py, collision_free, cross-package 18 pass 0 warn 0 failed all passed; differential running.
- 2026-12-16 18:20 run_all ALL PASSED (EXIT 0): differential 82 of 82 agree; brain lost max 990.1 / 971.4 / 1284.1 ms; 17 steps passed, paid skipped. Step 7 budgets PASS, backups removed.
