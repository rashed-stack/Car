# Progress: install stage 2, firmware team

Private copy: scratchpad/revc/install-mind/{base/robot,robot}; build in scratchpad/revc/install-mind/build. Bundle: design/rev-c/apply/firmware/.

## Checklist (ticked with test names as done)
- [ ] F0 rule 11: candidate labelled C vs private copy spec
- [ ] F1 baseline: APPLY step 7 as written (3 diffs, build, ctest counts, host_smoke)
- [ ] F2 headers from new limits.json (protocol 2.1 messages, LIMITS_EXT, limits_ext_crc32); checksum tests read generated value (test_vectors, test_link)
- [ ] F3 G4: single-gap limit from generated max_single_gap_ms; gen_headers compares loop figures with spec; negative tests (H2 3300, edge-to-brake 70, single gap 15)
- [ ] F4 six cliff reads on a 10 ms time base, no mark skipped; tick-search test edge-to-brake <= 55 ms; side expected-floor row
- [ ] F5 retrace log and allowance (200 mm, 3 deg), other reverse refused ERR_REVERSE_NOT_RETRACE
- [ ] F6 arc limiter 30 deg/s
- [ ] F7 WHEEL_* refused outside STAND (TALL) ERR_POSTURE
- [ ] F8 slope mode (on >= 2.0 deg, off < 1.5 deg for 500 ms, 200 ms valid-figure wait, speed/yaw/brake caps, TALL refused, TALL lowered to STAND)
- [ ] F9 wheel hold during every hip move; hips wait for wheels to stop
- [ ] F10 edge reflex by pose (brake; back off only standing inside retrace allowance; sit with wheels held; parked trip holds wheels; stale reading = no floor)
- [ ] F11 knock profile behind bench gate (compiled off for robot build; host tests run)
- [ ] F12 Q1 loop rule tests rewritten + ctrl_q1_late_rule_by_period
- [ ] F13 Q2 sit-done bound
- [ ] F14 Q8 stop sense
- [ ] F15 Q12 grace
- [ ] F16 Q22 limits_ext_crc32 / LIMITS_EXT
- [ ] F17 Q24 SIM_INPUT bits and SIM_STATUS
- [ ] F18 Q21 brain-lost sweep (5/6/7 ms <= 1400 ms; uneven ticks <= spec figure)
- [ ] F19 the 25 failing tests rewritten to read generated limits; host_smoke.py reads limits.json
- [ ] F20 all ctest pass, host_smoke PASS, no new warning
- [ ] F21 mutation table (one per safety rule)
- [ ] F22 README.md, VERIFICATION.md, SPEC_ISSUES.md updated
- [ ] F23 bundle written and checked on a fresh base copy (design + protocol + firmware bundles)

## Log
- 2026-12-16T00:35Z Started. Rule 11: candidate 9c21c9eb labelled C gives 7c9fa276..., equal to private copy design/spec.json: no change since protocol lane. Firmware in private copy equal to base (diff -rq rc 0).
- 2026-12-16T00:36Z F1 baseline: 3 diffs dry+apply exit 0; Release build exit 0; ctest 27 failed, 122 passed of 149 (APPLY's 25 plus k1,k2,k3,k5 from protocol 2.1 vectors/messages, minus k9,s5 now passing); host_smoke see fw_baseline_smoke.log. Logs scratchpad/revc/install-mind/fwlogs/.
- 2026-12-16T00:52Z Resumed. Rule 11 re-checked: candidate still 9c21c9eb (label C -> 7c9fa276 = private copy). Found F2 partly done in the working tree (gen_headers.py: rules block, LIMITS_EXT table, expected ext CRCs, rules_spec_pairs incl. max_single_gap_ms); the 3 APPLY diffs reproduce the rest of the tree exactly. Next: core changes (loop rule from rules::, six cliffs + 10 ms schedule, wheel rules, slope mode, retrace, hold, knock gate, Q2/Q8/Q12/Q22/Q24), then tests.
- 2026-12-16 core: revision C code in the private copy (six cliffs on the 10 ms schedule, stop sense NC default, G4 gap from max_single_gap_ms, Q1 window from rules, slope mode, settle, arc, retrace, back-off by pose, wheel hold, Q2 bound, Q12 grace, Q22 LIMITS_EXT, Q24 SIM_STATUS, knock gate). Release build exit 0, no warnings. ctest: 41 failed of 149 (log fwlogs/ctest_c1.log); triage next.
