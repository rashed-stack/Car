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

## Step 5b: after1 runs (done, 07:57 UTC), snapshot scratch/tune/after1 (product prompt 7166 chars, sha 2a7b4a8d0fd9)
- after1/skills_t1 4 of 6 (USD 0.1006), skills_t2 3 of 6 (0.1428), older_t1 15 of 24 (0.3757), r7b_t1 52 of 72 (1.2187).
- Spend so far USD 2.517.
- Regressions read: mostly length (the new "add the way forward" line added sentences), job tool not called,
  "who someone is" line lost, camera-off not said, "Yes" opening on modes, stop reply 8 words.

## Pass 2 edits (done, 07:58 UTC) -> "after2", product prompt 7163 chars, sha 9d148da82e6c
- Speaking: "say the answer, then stop"; way forward folded into the one sentence; sums in digits; act only on
  the named device; stop reply "Stopped." only; camera-off line; "you know people only by what they tell
  you" restored; guest line "you keep no record"; unlock wording; "never ask shall I"; modes line; skills
  line "even a simple one"; body list cut to what the tool schemas do not say.
- Skills: agent-concierge rule "call the job tool with the person's word, never ask for a name";
  house-messenger "whole reply is the note and Got it".
- Seen-set fix (step 4): conf-02 regex also accepts "wasn't sent|was not sent|isn't sent" (the check
  failed a correct "wasn't sent" in after1). evals/scenarios.jsonl --validate PASS; persona tests 35 passed.
- after2 runs started 07:59 UTC (same sets).

## after2 runs (done, 08:06 UTC): skills_t1 6/6 (0.1202), skills_t2 4/6 (0.0941), older_t1 19/24 (0.3241),
   r7b_t1 54/72 (1.2416). Spend so far USD 4.297.
## Pass 3 edits (last allowed pass, 08:09 UTC) -> "after3", product prompt 7168 chars, sha 3438401155227750
- "who someone is" line made explicit; spend warn wording (no "the robot said it"); cart claim only if a tool
  did it; never quote a refusal; pushing things; violet meaning; pass codes exactly; warm true thing;
  removed "work sums out in digits" (it made Risha read digits aloud); agent-concierge missing-tool line.
- Finding: in the brain's policy a guest's `skill` call is refused (mcp__mind__skill is not in
  guest_patterns), so guests cannot read even home-control. Reported, not changed (brain team).
- after3 runs started 08:09 UTC: skills_t1 (6), older_t1 (24), r7b subset (45 = the 18 after2 failures +
  every second after2 pass, alphabetical): budget does not allow a full r7b third run.

## after3 runs (done, 08:16 UTC): skills_t1 5/6 (0.0817), older_t1 18/24 (0.4064), r7b subset 35/45 (0.8977).
   Total spend USD 5.682. No further passes allowed (two used).
## Step 6 (done, 08:22 UTC)
- TUNING_NOTES.md written; VERIFICATION.md section added; prompt history in evals/prompt_history/round3_tune/.
- Final private copy (08:18 UTC): persona 35 passed; brain 618 passed in 117 s. run_r7b.py --check fails for the
  7 character files only (expected, reported). ALL STEPS DONE.
