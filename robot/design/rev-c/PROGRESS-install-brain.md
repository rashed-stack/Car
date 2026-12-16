# Progress: install stage 2, brain team

Private copy: scratchpad/revc/install-mind/{base/robot,robot}; brain work in robot/brain. Bundle: design/rev-c/apply/brain/.

## Checklist
- [x] B0 rule 11: candidate labelled C vs private copy spec
- [x] B1 baseline: base brain pytest; APPLY step 8 as written (poses_brain.diff, expressions.diff), pytest counts
- [x] B2 speeds: go 0.15 / 0.18 m/s from limits.json; fixed slow pace (75 mm/s, reverse 25, yaw 25 spot / 15 arc)
- [x] B3 go distance -20..100; reverse only as retrace (<= 20 cm); REVERSE_NOT_RETRACE handled and said plainly
- [x] B4 go refused while seated or tall; go_to stands first; ERR_POSTURE handled and said plainly
- [x] B5 combined v + yaw only inside the arc rule (30 deg/s)
- [x] B6 six cliff readings, spoken name for the side row
- [x] B7 knock time from the new profile; no TALL in slope mode; yaw and tuck read from limits.json
- [x] B8 Q22 limits_ext_crc32 compared; mismatch refuses every motion tool
- [x] B9 Q25 house classes, guest switch, three refusal lines
- [x] B10 Q26 confirmation by crown hold or phone (spoken yes only for forget)
- [x] B11 Q17 money fields; Q13 retention; Q15 developer_switch removed
- [x] B12 Q18 --local-console removed, remote camera only after crown hold, shutter chime
- [x] B13 Q31 leave_message and forget_me for guests; Q19/Q23 expressions generated from persona/expressions.json (continuation 2)
- [x] B14 virtual controller (brain/risha_brain/virtual_mcu) + simulated body follow rev C rules, rule for rule with firmware
- [x] B15 every failing test rewritten to read limits.json / vectors; new tests; tool descriptions true
- [x] B16 stop design of round 4 intact; STOP_DESIGN figures updated from a command (in private copy)
- [x] B17 full pytest 0 failures; quickstart against C++ host; mutations (refusals + privacy)
- [x] B18 README, VERIFICATION, SPEC_ISSUES, RUN_ON_ROBOT, OWNER_MODE, API.md
- [x] B19 bundle apply/brain (+ other package bundles touched) checked on a fresh base copy

## Log
- 2026-12-16T05:04:33Z Started; no prior entries. B0: candidate 9c21c9eb labelled C in memory gives 7c9fa276... = private copy design/spec.json; no change since the protocol and firmware lanes. Brain, persona, integration in the private copy equal base (diff -rq empty).
- 2026-12-16T05:19:04Z B1 done: base copy (rev B, untouched) brain pytest 1223 passed / 0 failed in 431 s (brainlogs/base_pytest.log). Private copy after APPLY step 8 diffs (poses_brain, expressions; rc 0), before any brain code change: 1266 collected, 408 failed / 858 passed (brainlogs/before_pytest.log, list in brainlogs/before_failed.txt). Codec: limits_ext_crc32 computed independently = 0x6B891F21 Glide / 0x4A41C1CD no hips (matches protocol hand-over).
- 2026-12-16T05:33:23Z B14/B8/B2-B7 code in private copy: virtual controller to rev C (6 cliffs, side row, stale, slope mode, settle, retrace/C9a/RETRACE_LIMIT, arc caps, Q2 give-up, HELLO minor, LIMITS_EXT, SIM_STATUS); scenario vectors 31/32 pass (scn_b_envelope_guard_stops_two_motions: H2 30 deg now out of envelope, same refusal as C++, firmware C-9). link.py Q22 check, Body refuses motion on mismatch; Body speeds/slow pace/stand-only go/arc/side-row words/slope tall. Full pytest after VM only (run2): 117 failed / 1149 passed.
- 2026-12-16T05:33:23Z B9-B13 code in private copy: policy (house table per entity, guest switch off, 3 lines, confirm_by phone/crown/voice, money fields+values, table read-only from /var/lib/risha/policy, developer tools always refused, audit redacts outside tools), session (crown_hold, phone_answer, spoken yes only for forget, bounded events, retention 90/7/30/7 applied, message delivery), memory (leave_message, forget_me, messages tidy, undo >= 7 d), mcp_stdio --local-console removed, remote see chime + eye flash, offline remember refused for guests. Q19/Q23 (brain loads persona/expressions.json): formats differ (states/gestures vs expressions), not done.
- 2026-12-16T06:08:27Z run6 full pytest: 4 failed / 1290 passed (brainlogs/run6_pytest.log). Fixed: scn_b envelope vector (stale, firmware C-9) rewritten to check the refusal + new rev C guard test; round4_fixes v1 (audit redaction, Q13) and fixes8 g4 (wait reads the level cap) rewritten. New tests: test_revc_motion.py 13, test_revc_body.py 4 (Q22 refuses before posture words in go: body.py).
- 2026-12-16T06:18:28Z run7 full pytest 1313 passed / 0 failed (brainlogs/run7_pytest.log); quickstart vs C++ host exit 0 (brainlogs/quickstart_cpp_host.log); STOP_DESIGN figures from brain/scripts/stop_design_figures.py (private persona copy); docs patched; open_proposals: Q13/14/15/17 removed (answered).
- 2026-12-16T06:21:32Z mutations 32 of 32 caught (brainlogs/mutations.log, patchers/mutations.py); run8 full suite started
- 2026-12-16T06:32:24Z bundle written (brain.diff 44 files, persona_STOP_DESIGN.diff, base.sha256 145 files = official tree); fresh base copy: design steps 0/1, protocol, firmware bundles, APPLY 8 patches, brain.diff: rc 0, brain/persona/protocol/firmware identical to the private copy; fresh brain pytest running
- 2026-12-16T06:43:00Z DONE: fresh copy brain pytest 1313 passed (apply/brain/logs/fresh_brain_pytest.log); bundle in apply/brain (brain.diff 44 files, persona_STOP_DESIGN.diff, base.sha256 145, REGENERATE.md, REPORT.md, mutations.py, test_inventory.py, logs 15). Not done: Q19/Q23 (formats differ). No process of this lane left running.
- 2026-12-16 (continuation 2) Started. Candidate rev-c/spec.json still 9c21c9eb (unchanged), private copy spec 7c9fa276: no re-run needed. No process of this lane running. Plan: [ ] B20 Q19/Q23 brain expressions generated byte for byte from persona/expressions.json (scripts/gen_expressions.py + data/expression_map.json), tests + mutation; [ ] B21 full pytest; [ ] B22 bundle refresh + fresh-copy check.
- 2026-12-16 (cont. 2) B20 code done in private copy: scripts/gen_expressions.py + data/expression_map.json; data/expressions.json regenerated (13 expressions, 9169 bytes, --check matches); new tests/test_revc_expressions.py 7 passed; mutations M33-M37 5 of 5 caught (added to apply/brain/mutations.py, ONLY= env filter); open_proposals Q19 removed; SPEC_ISSUES RC-2, README, API updated. run9 full pytest started (brainlogs/run9_pytest.log).
- 2026-12-16 (cont. 2) B21 run9 full pytest 1320 passed / 0 failed in 477 s (logs/run9_pytest.log); doc_counts written, --check rc 0; inventory 459 functions (350 unchanged, 54 rewritten, 9 renamed, 46 new). B22: brain.diff refreshed (47 files; generated data/expressions.json left out, rebuilt by scripts/gen_expressions.py); fresh2 = base + bundle-applied design/protocol/firmware (0 diffs vs private copy) + step 8 + brain.diff + persona diff + generator: brain/persona/protocol/firmware/design identical to private copy; fresh2 pytest running. integration cross tests: 2 failed both before and after Q19 (integration lane, rev B collision_free.json).
- 2026-12-16 (cont. 2) DONE: fresh2 brain pytest 1320 passed in 489 s (apply/brain/logs/fresh2_brain_pytest.log); mutations 37 of 37 caught (logs/mutations.log); quickstart virtual rc 0, output identical to before (quickstart does not use express; C++ host run not repeated). Bundle updated: brain.diff 47 files, REGENERATE.md step 4 (gen_expressions), REPORT.md, mutations.py, logs. No process of this lane left running.
