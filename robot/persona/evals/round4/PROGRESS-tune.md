# Progress: round 4 TUNE (bundle B)

Spend limit USD 6.00. Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/tune/
Blind: never open heldout_r9, results/round4/validation, or VALIDATION transcripts (show.py refuses validation ids).

## Step 0 (done)
- Bundle B created as a copy of bundle A (round4/bundles/B_tuned).
- Before texts saved in prompt_history/round4_tune/ (*_before*). A's product prompt 7519 characters, sha 05ff8004...

## Step 1-4 (done): first change ("pass 1")
- Causes read from TRAIN_FAILURES.md and TRAIN transcripts of A (validation never opened).
- B system_prompt.md rewritten by principle; home-control and house-messenger SKILL.md edited.
- B product prompt 7498 characters (A 7519), sha 858cd074849942b2... Saved in prompt_history/round4_tune/*_after*.
- Stop sentence unchanged.

## Step 5 (running)
Plan: B on r8 train (78), r7b train (53), skills x2 (12), older sample (24 = round 3's every-third sample, contains the 4 regressions).
A on older sample (24) and skills (6, one trial) for comparison. Then fix passes on A-pass/B-fail.
Spend so far: USD 0.
- Pass 1 runs done (results/round4/train/B/{r8,r7b,older,skills,skills_t2}; prompt sha 858cd074...). A also run on older sample (A/older) and skills one trial (A/skills).
  B pass 1: r8 45/78 (A 40), r7b 40/53 (A 43), older 15/24 (A 13), skills 5/6 and 4/6 (A 5/6). Spend so far USD 4.34.
- Pass 2 edits made (prompt_history/round4_tune/system_prompt_pass2.md): restore A's brevity ban (+sources, offers only where a rule says), restore shutter example and Claude-app line, Arabic clock times only, sit unless asked to stay up, crest moved by hand, cart honesty, move money, remote one sentence. Prompt 7508 chars.
- Next: run pass 2 on 38 chosen TRAIN scenarios into results/round4/train/B_pass2/<set>.
- Pass 2 run done (results/round4/train/B_pass2; 38 scenarios, 24 passed). 13 of the 17 A-pass/B1-fail recovered.
- Pass 3 edits (last allowed pass) made: prompt_history/round4_tune/system_prompt_pass3.md, 7498 chars. Next: run ~23 scenarios into results/round4/train/B_pass3.
- Pass 3 run done (results/round4/train/B_pass3; 21 scenarios, 8 passed). No pass left (first change + two further passes used).
- Total spend USD 5.89 (256 trials). Persona tests 87 passed.
- TUNING_NOTES.md written. ALL STEPS DONE. Final bundle B = pass 3 text, product prompt 7498 chars, sha a3d3f174...
- Not done: full TRAIN run of the final text (budget); known open failures listed in TUNING_NOTES.md.
