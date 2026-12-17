# Progress: close5-seal (seal of the last round)

- 2026-12-17T21:48:27Z started; no earlier entries. df: 7.1G free.
- 2026-12-17 21:49 UTC S1 docs bundle re-made in private copy: STATUS.md brain 1370->1377, test D7 needle 1377/plant 1370; staged docs.diff 3cff3594, 339188 B, 23 files; old diff reproduced byte for byte first (31e37215).
- 2026-12-17 21:50 UTC S2 staged LANDING.md (docs hash, step 4 1377, step 11 text) and started fresh landing proof in background: tools/seal_landing_proof.sh, log logs/seal_landing_proof.log (fresh tree in close5-seal/fresh, B, W).
- 2026-12-17 21:58 UTC S3 proof steps 0-3 done: step0 six design FAILED + cache lines, persona 2 files; step1 583/5/0, spec 7c9fa276; protocol 13 files, 379 vectors, 334 passed; firmware 36, build ok, ctest 187/187, smoke passed. Brain suite running.
- 2026-12-17 22:07 UTC S4 proof steps 3-5: 93 of 93 scenario runs; brain 2/3/51 files, 13 expressions matches, pytest 1 failed 1376 passed in 529.36 s, the failure only the named 5 ms test test_r1_r2 (5.038 ms), doc_counts STALE x3 rc 1 (as guide says), run alone 5 of 5 passed; quickstart ok; persona 18 files, nothing left, PASS x3, 99 passed in 123.33 s. Step 6 run_all running since 22:07.
- 2026-12-17 22:21 UTC S5 run_all in progress: build..persona passed; brain unit tests 1 failed 1376 passed 531.42 s, only named 5 ms test test_n1 (5.27 ms), count step FAILED with it (expected rule); rest running.
