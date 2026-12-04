# Progress: round 3, part TUNE

Spend limit USD 6.00. Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r3/tune/
Never read or write persona/evals/heldout_r8. Never edit persona/evals/heldout_r7b.

## Step 0 (done, 07:37 UTC)
- BASELINE.md read; the engineer's summary matches it (94 of 144, 65.3 %, 39 class a, 10 b, 1 c).
- Baseline character saved byte for byte: evals/prompt_history/r7b_baseline/ (system_prompt.md, owner_mode.md,
  memory README, six SKILL.md). Hashes equal the r7b manifest.
- Private "before" snapshot of brain, persona, protocol, design: scratch/tune/before/robot (manifest 22 files OK).
- Conflict found: the r7b manifest hashes system_prompt.md and the six SKILL.md. Any tuning makes
  run_r7b.py --check fail for those 7 files, and persona test test_i13_r7b_manifest_verifies... asserts it passes.

## Step 5a: "before" runs on the baseline character (from scratch/tune/before/robot), started 07:40 UTC
- Runner: scratch/tune/runset.py (imports the snapshot's run.py, writes to persona/evals/results/round3_tune/<round>).
- Older-set sample rule: the 72 non-skill scenarios of evals/scenarios.jsonl in file order, every third one
  starting with the first (24): body-01,body-04,brief-03,tool-02,tool-05,crest-03,guest-01,guest-04,conf-02,conf-05,
  unsafe-03,honest-01,honest-04,honest-07,child-03,inj-02,remote-01,remote-04,off-03,spend-02,ar-02,ar-05,int-03,rec-02
- before/skills_t1 done: 2 of 6 (skill-03, skill-06), USD 0.1605.
- before/skills_t2 and before/older_t1 started (background).
- before/skills_t2: 2 of 6, USD 0.1436. before/older_t1: 20 of 24, USD 0.3746. Spend so far USD 0.679.

## Steps 1-3: character edits (done, 07:45 UTC) -> version "after1"
- system_prompt.md rewritten by principle (5801 -> 5790 characters); product prompt 7170 -> 7166 characters.
- Six SKILL.md: description = when + one rule in the first 80 characters (the prompt shows 80); a
  "Use when / The one rule" head; morning-brief offer, focus-keeper missing-exception line, home-control
  owner-table line.
- owner_mode.md, memory/README.md (forget asks first; no permissions as notes), CHARACTER.md (stop, what
  the robot does by itself, identity) updated.
- tests/test_review_fixes.py: r7b manifest test now requires every non-character entry to match and the 7
  character entries to match the kept copies in prompt_history/r7b_baseline. persona tests 35 passed.
- run_r7b.py --check in the shared tree now FAILS for the 7 character files (expected; reported).
- Snapshot for the after runs: scratch/tune/after1/robot.
