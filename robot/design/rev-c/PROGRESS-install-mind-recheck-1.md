# Progress: independent re-check, round 1, of the CHECK-MIND fixes (install-mind-recheck-1)

Private copy: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-mind-recheck-1/
Output: section "Re-check, round 1" appended to design/rev-c/apply/CHECK-MIND.md.

- 2026-12-16 17:45 step A done: candidate spec sha256 9c21c9eb... labelled C = 7c9fa276..., same as install-mind/robot/design/spec.json (no lead change). Fresh copy of official tree (no heldout_r9). Guide steps 0-3: step0 persona 2 files as expected; merge 229807 bytes 129 steps; budgets PASS 5 warnings; protocol 13 files, 379 vectors, limits 9dc2e59b, vectors 75e0e796, 334 passed; firmware 36 files, build ok, ctest 185/185, smoke passed, scenarios 93 of 93.
- 2026-12-16 17:44 step 4 brain: 2, 3, 47 files; STOP_DESIGN patched; 13 expressions matches; 1332 passed (502.8 s); doc_counts rc 0; quickstart stood, glided, refused to drive in tall, sat.
- 2026-12-16 17:47 step 5 persona (cp skipped, official copy): 18 files, no rej/orig, 13 expressions matches, RESULT PASS x3, 99 passed.
- 2026-12-16 17:47 step 6: integration 20 files, collision_free matches (rc 0); run_all.sh started in background (log work/run_all.log).
- 2026-12-16 18:04 run_all so far: build, ctest 185, smoke, quickstart, scenarios, protocol, persona, brain 1332 (529.9 s) + count, integration 72/72 cpp and py, collision_free, cross-package 18 pass 0 warn 0 failed all passed; differential running.
- 2026-12-16 18:20 run_all ALL PASSED (EXIT 0): differential 82 of 82 agree; brain lost max 990.1 / 971.4 / 1284.1 ms; 17 steps passed, paid skipped. Step 7 budgets PASS, backups removed.
- 2026-12-16 18:25 fw mutations (Release build, full ctest 185): F16 F17 F24 N05 CAUGHT; N01 N02 N03 N04 SURVIVED; running N03b N04b (both layers).
- 2026-12-16 18:28 fw combined: N03b, N04b CAUGHT (fix_p07_backoff_stops_when_the_other_row_triggers); N11 (M5 reverted) CAUGHT by the M1 test; N02 survived (equivalent: the hold residual brakes to 0 in a tick, cleared by the at-rest branch).
- 2026-12-16 18:43 py mutations: V01 V10 V11 V13 B17 N06 N08 N09 N10 CAUGHT; N07 and N07b SURVIVED the fast set; N07b on the full brain suite running (logs/n07b_full_brain.log).
- 2026-12-16 18:57 N07b full brain: 1 failed (r1_r2 timing; alone 3/3 passed), 1331 passed -> survives the suite; differential both_rows_cliff catches it (py x 68 vs cpp 88 mm). 
- 2026-12-16 18:58 settle probe cpp 3/3: no speed inside settle, drive at 205 ms; M4/M7 tests 14 passed; HALF_TRACK_MM 72.0 read from limits; typed J remains in test_round4_fixes6.py:138; audit tidy only at start (2 call sites). No background job left. Writing CHECK-MIND section next.
- 2026-12-16 18:59 section 'Re-check, round 1' appended to CHECK-MIND.md. Verdict ready-after-fixes; new findings M101-M104. Done.
