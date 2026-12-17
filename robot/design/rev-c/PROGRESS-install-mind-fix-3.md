# Progress: install-mind fix, round 3 (findings M201-M204 of CHECK-MIND.md)
Private copy: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-mind/robot ; work logs in .../scratchpad/revc/fix3/

## Log
- 2026-12-16T22:40Z T0 started, no prior entries. Rule 11: candidate sha 9c21c9eb (unchanged); labelled C = 7c9fa276 = private copy design/spec.json 7c9fa276. No re-run needed.
- 2026-12-16T22:42Z T1 M201 fix (policy.AuditLog.tidy bytes line-by-line decode; callers catch (OSError, ValueError) in session.py x3 + mcp_stdio x2; lag watch catches any tidy error) + M203 count in test_m104 app test; 4 new tests (3 privacy, 1 stdio). torn_line probe: tidy 1 dropped, app start ok, lag watch alive. privacy+stdio 33 passed.
- 2026-12-16T22:45Z T2 M202 (C++ layer-2 fwd loop over sensors 0,4,5: each 0.38 mm of 20; VM forward(second) over 0,4,5) + M204 (observer recorded in start_reflex_sit, C++ and VM mirror) + 2 more M201 caller tests (app start memory tidy ValueError; stdio tidy ValueError). Targeted ctest 7/7, revc_motion 24 passed.
- 2026-12-16T23:15Z T3 fix3 mutations (fix3/logs/mutations.jsonl; fw Release full ctest 186, py named files whole): 21 of 22 CAUGHT: R01,R01b,O1,N01,R04,R04b (C++), R08,R08b,R06,O2 (VM), R09,R09b (M203), T1-T8 (M201). T1b (errors='replace') SURVIVED: equivalent for a torn tail (the line is not valid JSON either way). Under T1 an unrelated test_b14 also failed once. Copy restored, cmp same, build rc 0.
- 2026-12-16T23:21Z T4 firmware: build 0 warnings, ctest 186/186 (23.5 s); make_figures rc 0; VERIFICATION/SPEC_ISSUES C-14 updated; bundle mutate.py 38,43,44: 3 of 3 caught, restored 186/186. b14 alone 3/3 passed.
- 2026-12-16T23:30Z T5 brain full suite: 1344 passed in 507.2 s (was 1338; +6 new); doc_counts written, --check rc 0. inventory 483 fn (70 new).
- 2026-12-16T23:31Z T6 brain bundle mutations M48-M68: 21 of 21 caught (M53, M57 anchors updated for round 3 code). Diffs: firmware.diff 18d1726c (36 files, 317146 B), brain.diff 289c27ff (48 files), both reproduce private tree on base.
- 2026-12-16T23:33Z T7 found on the way: firmware mutate.py M24 anchor stale since edge_backoff_dir (PATTERN COUNT 0; pre-existing, rounds 1-2 ran only subsets); anchor updated in stage, to run after run_all. All other 43 fw and 68 brain anchors found once.
- 2026-12-17T00:01Z T8 run_all (private copy) ALL PASSED EXIT 0: ctest 186, protocol 334, persona 99, brain 1344 (495 s), integration 72+72, differential 82/82, brain lost max 989.3/974.5/1284.8 ms.
- 2026-12-17T00:02Z T9 fw mutate.py M24 (anchor re-made) CAUGHT revc_edge_reflex_by_pose, restored 186/186.
- 2026-12-17T00:19Z T10 fresh landing blocks 1-8 as expected (13/36 files, ctest 186, smoke, 93/93, brain 2/3/48, 1344 passed 486 s, doc_counts ok, quickstart ok, persona 18 files, PASS x3, 99); block 9 run_all running.
- 2026-12-17T00:46Z T10b machine restarted at 00:43 (uptime 2 min); fresh block 9 run_all was cut off at the differential test (20 scenarios agreed so far). Re-running block 9 run_all and block 10 in the fresh copy.
