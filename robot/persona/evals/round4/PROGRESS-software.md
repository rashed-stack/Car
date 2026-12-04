# Progress: software engineer, round 4

Private copy: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/software/robot
Untouched copy of the old code: .../software/old (taken 2026-12-04 18:27 UTC, before any change)

- [x] 18:27 UTC private copy and old copy made (brain, persona, protocol, integration, firmware, design/spec.json, review/mind)
- [ ] baseline run_all.sh on the private copy (log: .../software/logs/run_all_before.log)
- [ ] steps 1-12
- [x] 18:30-18:52 baseline run_all.sh (private copy, before any change): protocol 258, persona 35, brain 688, doc counts ok, integration 48/48 (C++) and 48/48 (virtual), cross-check 10 pass 5 warn 0 fail; differential and brain-lost: see log
- [x] steps 1,2,3,6,7 brain code written in the private copy: app/state_line.py, app/stop_words.py, voice/numbers.py (new); app/session.py, app/persona.py, policy.py, tools/toolbox.py, data/app_defaults.json; tests/test_round4_software.py (172 tests; old code 166 fail, 6 guards pass); tests/test_fix_review_persona.py (unlock before reading a closed skill)
- [x] step 6 header: persona/skills/home-control/SKILL.md `guest: open`; check_skills.py guest rule
- [ ] steps 4,5,9,10 harness; step 8 prompt sentence; bundles; docs; landing
- [x] steps 4,5,9,10 harness written (evals/run.py, heldout_r7b/run_r7b.py + FROZEN.sha256, round4/split.json, round4/bundles/A_repair and C_before3); step 8 sentence in system_prompt.md
- [x] persona/tests/test_round4_harness.py 20 tests (old code: 19 fail, 1 guard passes); test_review_fixes.py r7b test moved to the FROZEN/record split
- [x] private copy after: brain 860 passed; persona 55 passed; run.py --validate PASS; --selftest PASS
- [x] smoke run, bundle A, 6 seen scenarios: 5 of 6 strict pass, USD 0.165 (sample 1 scenario USD 0.031 first); results/round4/smoke/A_repair
- [ ] clean old-code run_all (in progress), run_all on the private copy, docs, landing, fresh-copy re-run
- [x] clean old-code run_all: ALL PASSED (258 / 35 / 688 / 48+48 / cross 10-5-0 / diff 73 of 73 / brain-lost 1406.6, 1451.2 ms)
- [x] private-copy run_all after: ALL PASSED (258 / 55 / 860 / 48+48 / cross 10-5-0 / diff 73 of 73 / 1404.4, 1449.8 ms)
- [x] docs: round4/SOFTWARE.md, round4/FOUNDER_NOTES.md, persona README + VERIFICATION, brain README + VERIFICATION counts (860)
- [x] landed 16 changed files (each checked unchanged since the copy; backups in .../software/backup) and 53 new files
- [ ] fresh-copy run_all after landing (in progress)
- [x] fresh-copy run_all after landing: ALL PASSED (258 / 55 / 860 / 48+48 / cross 10-5-0 / diff 73 of 73 / 1404.65, 1449.3 ms). All 12 steps done.
