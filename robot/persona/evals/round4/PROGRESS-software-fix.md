# Progress: software fix after verification, round 4
Private copy: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/software-fix/robot
Untouched copy (taken before any change): .../software-fix/orig
- [x] private copy and untouched copy made (brain, persona, protocol, integration, firmware, review, sim, design/spec.json)
- [x] V9 checked from file times: brief-01 written once at 18:57:30 (engineer's copy), batch of the other five started 18:57:34 and skipped it; paid once. The USD 0.165 in the text counted the sample twice; the true total is USD 0.134.
- [x] code fixes written in the private copy: V1 (policy.py allow-list in the stop turn + delegate refused), V2+V8 (stop_words.py fold(), app_defaults.json: استنا, could/would/can), V3 (session.py SPEND_CAP_TEXT; evals/run.py brain_without_model), V4+V6 (voice/numbers.py), V5+V7 (state_line.py), V11 (system_prompt.md stop sentence; bundle A copy). Off-repo checks: verifier's 224 stop cases 0 missed, 200,000 random utterances old-rule-stops-new-does-not 0; verifier's 23,690 number checks all pass.
- [ ] tests, suites, docs, landing
- [x] new tests: brain/tests/test_round4_fixes.py 86 (old code: 65 fail, 21 guards pass); persona/tests/test_round4_fixes.py 6 (old code: 5 fail, 1 guard). Old tests updated where they encoded a verified fault (spend line, express allowed, 3 Arabic outputs, أنتظر and يكفي now stop).
- [x] private copy: brain 946 passed, persona 61 passed, run.py --validate PASS, --selftest PASS. Bundle A prompt now 7616 chars, sha256 e865a1f73be5d48a...; C unchanged (cf7e2a27538e6e6b...).
- [ ] run_all.sh on private copy (log .../software-fix/logs/run_all_new.log), docs, landing, fresh-copy run
- [x] run_all.sh on private copy: all steps passed except brain-lost straight (setup error "could not stand tall: link to the body lost" in run 1; the tool uses no file changed here). That step alone re-run: PASS, median 1405.85 ms. Turning 1449.7 ms PASS. diff 73/73, cross 10-5-0, brain 946, persona 61, protocol 258, integration 48/48.
- [x] docs (SOFTWARE.md "After verification", persona VERIFICATION.md + README, brain README/VERIFICATION counts) and landed 16 changed files (each checked unchanged since the copy; backups in .../software-fix/backup) and 2 new test files
- [ ] fresh-copy run_all after landing (log .../software-fix/logs/run_all_fresh.log)
- [x] fresh-copy run_all #1 killed midway (exit 144, not by a test; log run_all_fresh_killed.log). #2: all steps passed except "integration tests on the virtual controller": 1 of 48 failed (test_intent_expiry_without_renew, LinkDown on LEASE); that test alone re-run 3 times: 3 passed. diff 73/73, brain-lost 1404.3 / 1450.1 ms, brain 946, persona 61.
- [ ] fresh-copy run_all #3 (log run_all_fresh2.log), then final SOFTWARE.md lines
- [x] fresh-copy run_all #3 (= fresh run 2): one failure (C++ integration test_go_and_turn_with_odometry, link lost); integration suite then 6 of 6 runs 48/48 on the fresh copy. SOFTWARE.md "After landing" and "Not done" written. All steps done.
