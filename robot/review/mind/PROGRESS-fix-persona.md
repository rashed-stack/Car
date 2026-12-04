# Progress: fixing persona findings (I-3, I-8, I-9, I-13, S21)

- 2026-12-04 05:09 started; read findings and verdicts; brain fixer finished (its PROGRESS ends 05:09, task complete)
- 2026-12-04 05:13 I-9 code done: validator checks 8.12 envelope per frame and loop wrap, spine-owned pose_ref exempt but must end at that pose; full_privacy tuck frames corrected to limits safety.pose_tuck_cdeg; H2 Q19 warnings (working state, 12 frames); same checks in check_skills clips
- 2026-12-04 05:14 I-8 code done: 6 non-spec skills moved to persona/skills_pending; check_skills compares persona/skills with spec "Six ship" list
- 2026-12-04 05:17 I-3/I-13 code done: brain persona.py compose_system_prompt/read_skill/SKILL_TOOL shared by session and eval; eval uses product prompt + fixed memory + mind.skill; 6 skill scenarios; judge 3 votes, full raw text, harness-fault split in summaries
- 2026-12-04 05:20 S21 texts and see-by-mode done; persona tests 34 passed; new tests fail on the old tree (21 of 21 in a scratch copy)
- 2026-12-04 05:22 brain full suite 618 passed in 111 s (load 1.1)
- 2026-12-04 05:24 model runs: fix1 (6 skill scenarios) 2/6 USD 0.2111 (skill-01, skill-03 refused reads: no owner connector table); eval now lays evals/owner_connectors.json over the policy; fix2 (skill-01, skill-03) 1/2 USD 0.0675; fix3 (brief-03, tool-05) 1/2 USD 0.0644; total USD 0.343
- 2026-12-04 05:27 r7b manifest frozen (22 files, --check OK); persona suite 35 passed x3 (load 1.5); proposals Q19, Q20 appended
- 2026-12-04 05:31 docs updated (persona README, VERIFICATION, SPEC_ISSUES; brain VERIFICATION, SPEC_ISSUES, suite figure 618); FIXES-persona.md written; no background process left. Task complete.
