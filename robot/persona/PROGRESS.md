# PROGRESS (persona builder)

Done:
- Read inputs (spec keys, MASTER_SPEC 1-5,10,11, brief 04 s7, brain API.md, policy.py). Model access works through the Agent SDK (probe call succeeded).

In progress:
- CHARACTER.md

Next (priority order): system_prompt.md + owner_mode.md; expressions.json + validate_expressions.py;
skills/ + check_skills.py; memory/; evals/scenarios.jsonl + run.py; round 1, fix, round 2; EVAL_REPORT.md;
TRAINING.md; README.md, VERIFICATION.md, SPEC_ISSUES.md.

Update 1: CHARACTER.md, system_prompt.md (866 words excl. markup), owner_mode.md, expressions.json
(+ validate_expressions.py PASS), skills/ 12 skills + check_skills.py PASS done. Next: memory/, evals.

Update 2: memory/ done; evals/scenarios.jsonl (72 scenarios, 16 categories) and evals/run.py working
(--validate, --selftest pass; debug runs OK). Next: round r1 (python3 run.py --round r1 --pick 20),
then fix prompt, round r2 = failures + 4 fresh, EVAL_REPORT.md, TRAINING.md, README, VERIFICATION, SPEC_ISSUES.

Update 3: rounds run: r1 (20, 7 pass), r2 (17, 11), r3 (28, 18), r4a (32, 23), r4b (32, 28), r5 (32, 26, judge with
product facts). Prompt snapshots in scratch only. Next: EVAL_REPORT.md, TRAINING.md, README, VERIFICATION,
SPEC_ISSUES, tests, update CHARACTER example 13.
