# Progress: install stage 2, firmware team

Private copy: scratchpad/revc/install-mind/{base/robot,robot}; build in scratchpad/revc/install-mind/build. Bundle: design/rev-c/apply/firmware/.

## Checklist (ticked with test names as done)
- [x] F0 rule 11: candidate labelled C vs private copy spec
- [x] F1 baseline: APPLY step 7 as written (3 diffs, build, ctest counts, host_smoke)
- [x] F2 headers from new limits.json (protocol 2.1 messages, LIMITS_EXT, limits_ext_crc32); checksum tests read generated value (test_vectors, test_link)
- [x] F3 G4: single-gap limit from generated max_single_gap_ms; gen_headers compares loop figures with spec; negative tests (H2 3300, edge-to-brake 70, single gap 15)
- [x] F4 six cliff reads on a 10 ms time base, no mark skipped; tick-search test edge-to-brake <= 55 ms; side expected-floor row
- [x] F5 retrace log and allowance (200 mm, 3 deg), other reverse refused ERR_REVERSE_NOT_RETRACE
- [x] F6 arc limiter 30 deg/s
- [x] F7 WHEEL_* refused outside STAND (TALL) ERR_POSTURE
- [x] F8 slope mode (on >= 2.0 deg, off < 1.5 deg for 500 ms, 200 ms valid-figure wait, speed/yaw/brake caps, TALL refused, TALL lowered to STAND)
- [x] F9 wheel hold during every hip move; hips wait for wheels to stop
- [x] F10 edge reflex by pose (brake; back off only standing inside retrace allowance; sit with wheels held; parked trip holds wheels; stale reading = no floor)
- [x] F11 knock profile behind bench gate (compiled off for robot build; host tests run)
- [x] F12 Q1 loop rule tests rewritten + ctrl_q1_late_rule_by_period
- [x] F13 Q2 sit-done bound
- [x] F14 Q8 stop sense
- [x] F15 Q12 grace
- [x] F16 Q22 limits_ext_crc32 / LIMITS_EXT
- [x] F17 Q24 SIM_INPUT bits and SIM_STATUS
- [x] F18 Q21 brain-lost sweep (5/6/7 ms <= 1400 ms; uneven ticks <= spec figure)
- [x] F19 the 25 failing tests rewritten to read generated limits; host_smoke.py reads limits.json
- [x] F20 all ctest pass, host_smoke PASS, no new warning
- [x] F21 mutation table (one per safety rule)
- [x] F22 README.md, VERIFICATION.md, SPEC_ISSUES.md updated
- [x] F23 bundle written and checked on a fresh base copy (design + protocol + firmware bundles)

## Log
- 2026-12-16T00:35Z Started. Rule 11: candidate 9c21c9eb labelled C gives 7c9fa276..., equal to private copy design/spec.json: no change since protocol lane. Firmware in private copy equal to base (diff -rq rc 0).
- 2026-12-16T00:36Z F1 baseline: 3 diffs dry+apply exit 0; Release build exit 0; ctest 27 failed, 122 passed of 149 (APPLY's 25 plus k1,k2,k3,k5 from protocol 2.1 vectors/messages, minus k9,s5 now passing); host_smoke see fw_baseline_smoke.log. Logs scratchpad/revc/install-mind/fwlogs/.
- 2026-12-16T00:52Z Resumed. Rule 11 re-checked: candidate still 9c21c9eb (label C -> 7c9fa276 = private copy). Found F2 partly done in the working tree (gen_headers.py: rules block, LIMITS_EXT table, expected ext CRCs, rules_spec_pairs incl. max_single_gap_ms); the 3 APPLY diffs reproduce the rest of the tree exactly. Next: core changes (loop rule from rules::, six cliffs + 10 ms schedule, wheel rules, slope mode, retrace, hold, knock gate, Q2/Q8/Q12/Q22/Q24), then tests.
- 2026-12-16 core: revision C code in the private copy (six cliffs on the 10 ms schedule, stop sense NC default, G4 gap from max_single_gap_ms, Q1 window from rules, slope mode, settle, arc, retrace, back-off by pose, wheel hold, Q2 bound, Q12 grace, Q22 LIMITS_EXT, Q24 SIM_STATUS, knock gate). Release build exit 0, no warnings. ctest: 41 failed of 149 (log fwlogs/ctest_c1.log); triage next.
- 2026-12-16T03:40Z Resumed. Rule 11: candidate still 9c21c9eb = private copy 7c9fa276 (label C). Rebuild exit 0, 0 warnings; ctest 33 failed of 149 (fwlogs/ctest_c2.log). Triage next.
- 2026-12-16T04:30Z Core fixes: wheel start settle no longer started by a wheel-hold residual (drive started at -8 mm/s and ended RETRACE_LIMIT); retrace cap only for a reverse set-point; SIM_STATUS brake_mm_s2 = decel in use (0 when not stopping). SimHal plant: tyre contact speed = hub + r x (hip rate + pitch rate) (spec posture.wheel_hold physics; without it the hold showed as 19 mm creep toward the edge). Tests rewritten to read limits: test_vectors k1 k2 k3 k5 k8 (gen_headers now emits vectors.json counts and catalogue split), test_link s4, test_safety thermal_sit/wheel_reverse/heartbeat_from_tall, test_motion 2, test_revb 6 (yaw test renamed revb_yaw_rate_cap_on_the_wire_and_at_the_wheels), test_integration superseded, test_soak brain obeys rev C (travelled 11.5 m). ctest before test_fixes work: 14 failed of 149 (fwlogs/ctest_c4.log), all in test_fixes + old yaw name.
- 2026-12-16T05:05Z test_fixes rewritten (P01 x3 with the tall-parked and standing-top cases, P02 Q2 bound, P04 x2, P06 bumper retrace, C8 on-pad, R6, R23 Q12, knock with jumper, reflex_sit_hips_wait now drives standing - was vacuous). Q12: never-answered hip/hub faults at grace end (505 ms). ctest: 100% tests passed, 0 tests failed out of 149
- 2026-12-16T06:10Z New tests/test_revc.cpp (26 tests: Q22, G4, Q1 by period, cliff schedule search, edge-to-brake tick search, side row, retrace x3, arc, travel poses, slope x3, settle, wheel hold, hips wait, edge reflex by pose, stale reading, knock gate, Q2, Q8, Q12, Q24, brain-lost sweep and uneven ticks). Core fix found by it: a running WHEEL_VELOCITY stream at zero no longer restarts the wheels during the 200 ms settle. Tick search: 400 runs, edge-to-brake worst 54 ms (spec 55). gen_headers: -O refused; edge-to-brake composition checked against spec; tools/gen_headers_negative.py + 4 ctest entries (unchanged passes; H2 3300, edge 70, single gap 15 each stop with "limits.json X but design/spec.json says"). host_smoke.py reads speed/yaw/proto from limits.json+messages.json: PASS (fwlogs/host_smoke.log). Full ctest running (fwlogs/ctest_c6.log).
- 2026-12-16T07:30Z Full ctest 179/179 (fwlogs/ctest_c6.log) before the last fixes. Fixes found by new tests: side-row stop now backs off (spec cliff.backoff_rule says bow or side; first build backed off 0 mm); back-off measured from the stop point. New test revc_q12_grace_end_without_a_posture_waiting (the R23 grace alone; the posture's 500 ms power wait had masked it). Mutation run on a copy (S/mut, never the working tree): 33 entries, every rule caught except where another layer holds it (fwlogs/mutation_run1.log + mutation.log). Knock-off core builds on host and arm-none-eabi (Cortex-M33), 0 warnings, no knock code (fwlogs/knock_off_build.log); pico-sdk absent so no chip image. Docs: README and SPEC_ISSUES (C-1..C-7) updated; VERIFICATION next, then final ctest and bundle.
- 2026-12-16T08:30Z Scenarios over TCP: run_scenarios.py now HELLOs with the catalogue version and waits the 250 ms the 2.1 "standing" setup asks. Two firmware fixes from them: ERR_POSTURE detail for TALL in slope mode = present posture (PROTOCOL C9; ref_codec disagrees, SPEC_ISSUES C-8); a stale sensor's REFLEX b = 255. 88/93 pass; 2 scenarios fail on stale protocol vectors (H2 30 deg now outside the envelope; stale window starts 20 ms but the rule gives 10-20 ms) - SPEC_ISSUES C-9, not loosened. Final ctest 180/180 (38.4 s), host_smoke PASS, clean build 0 warnings, make_figures regenerated VERIFICATION block. VERIFICATION.md revision C section written. Next: bundle + fresh-copy check.
- 2026-12-16T09:10Z Bundle written in design/rev-c/apply/firmware: firmware.diff (36 files, diff -ruN, text only, sha256 83ede29d...), base.sha256 (56 files, official tree matches), mutate.py (34 entries), REGENERATE.md, REPORT.md, logs/ (sanitized, all under 1 MB; mutation_table.md rebuilt from VERIFICATION C.3 with all 34 rows). Fresh-copy check: design steps 0-1, protocol bundle, firmware bundle all exit 0; tree identical to private copy; build 0 warnings; ctest 180/180 (34.96 s); host_smoke PASS. After the last VERIFICATION.md note the diff was regenerated and re-applied on a fresh base firmware folder: base check, dry run, apply rc 0, 36 files, no .orig/.rej, diff -rq rc 0 (logs/fresh_recheck.log). Bundle mutate.py on the fresh copy: M28 and M33 caught. All F0-F23 done. Not done: chip image (no pico-sdk), hardware runs, 2 stale protocol scenario vectors (protocol owner, SPEC_ISSUES C-9).
