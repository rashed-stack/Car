# Progress of paid check 1 (the brain end to end with the real model)

Scratch: revc/stage4/paid1 in the session scratchpad (W = its subfolder W).

- 2026-12-18 05:40 UTC step 1 done: read LANDING-MIND paid item 1, run_all.sh, run_e2e_cpp.py, run_e2e_revb.py, run_e2e.py. Spend is reported per transcript (cost_usd per turn, from the model service) and summed in REPORT.md; transcripts and REPORT.md are written into integration/e2e/ of the official tree; STATE frames are NOT saved by any runner, so a recorder (scratch sitecustomize.py, records STATE frames the brain receives to scratch frames/, changes nothing else) is put on PYTHONPATH for the run. Tree clean at f7d05f9 before the run.
- 2026-12-18 05:40 UTC step 2 started: run_all.sh --with-model in background, log scratch run_all.log (started 05:40:07 UTC). Do not start it again: read the log.
- 2026-12-18 05:54 UTC step 2 in progress: build ok, ctest 187/187, smoke ok, quickstart ok, 31/31 protocol scenarios, protocol 334, persona 99, brain 1377 passed (none of the 3 speed tests missed), count step ok, integration cpp 72.
- 2026-12-18 06:11 UTC step 2 done: run_all ALL PASSED (18 steps + PAID 7 of 7, 06:09-06:10 UTC); brain 1377 passed, no speed-test miss; brain lost max 990.2 / 968.9 / 1285.3 ms; paid spend USD 0.0066 (0.0059 reported + 0.0007 est.). Stop rules after step 2: none fired (H2 0..2800 cdeg over 7604 frames; no TALL driving). Starting step 3 (virtual, --out scratch revb_virtual).
- 2026-12-18 06:12 UTC step 3 done: turn_edge + look_outside on the virtual controller 2 of 2 passed, USD 0.0017. Step 4: stop_rules.py over 9706 frames: none fired; total spend USD 0.0083.
- 2026-12-18 06:13 UTC step 5 done: PAID-CHECK-1.md written; logs in landing/paid1 (grep-checked, scratch path / skills folder / example email replaced).
- 2026-12-18 06:13 UTC finished: work folder W (53 MB build) and test folder deleted; no process left running. Result passed, no stop rule fired, spend USD 0.0083.
