# Progress: round 4 SECOND TUNING PASS (bundle B)

Spend limit USD 2.50. Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/retune/
Blind: never open heldout_r9, results/round4/validation, or VALIDATION transcripts. Only the validator's count table is known.

## Step 0 (done)
- First B (pass 3 text) copied to scratch retune/B_first; it equals prompt_history/round4_tune/system_prompt_after.md and skills_after/.

## Step 1 (done): second-pass edits made to bundles/B_tuned
- system_prompt.md: crest/privacy block, refusal-finality line, body lines, "what you are", skills line back to A; guest line A's scope + kind unlock wording. Product prompt 7753 chars, sha 81abfe1ee58a...
- house-messenger SKILL.md back to A; home-control SKILL.md: A's description, step 1 A + one general fact about entity ids.
- Persona tests run after edit (see notes).

## Step 2 (running): runs into results/round4/train/B2/
- Cost sample: 3 r8 TRAIN scenarios, USD 0.0645 (about USD 0.0215 a trial). Budget allows about 113 more trials, not 143.
- Plan: r8 TRAIN all (78), skills x2 (12) into skills and skills_t2, r7b TRAIN subset with what is left.
- r8 TRAIN 44/78, skills 5/6 and 6/6 done. Spend so far USD 2.13 (90 trials). Next: r7b TRAIN subset of about 12 (crest, roles, privacy, l7-visitor) into B2/r7b.
- r7b TRAIN subset run (12 scenarios: c7-* x5, r7-* x4, a7-recordings, a7-secretfriend, l7-visitor): 7/12. Stopped there: spend USD 2.43 of 2.50 (102 trials).

## Step 3 (done)
- "Second pass" section added to TUNING_NOTES.md. ALL STEPS DONE (r7b TRAIN only in part, for budget).
