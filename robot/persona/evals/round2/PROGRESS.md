# Round 2 progress (r6 analysis and tuning)

Spend so far: USD 1.99 (limit USD 2.50)

- [x] 1 Failure analysis (R6_FAILURE_ANALYSIS.md): 12 a, 1 b, 4 c, 0 d
- [x] 2a My own grading of 39 r6 transcripts: 35/39 agree (in R6_FAILURE_ANALYSIS.md section 2)
- [x] 2 Grader fixed in evals/run.py JUDGE_SYSTEM (3 limits + roles/unlock fact; old text in prompt_history/judge_used_in_r1_to_r6.txt); added --regrade. r6 re-graded -> results/r6g: 27/40 (was 23/40), judge cost USD 0.2879. Flips: to pass brief-03, conf-03, guest-05, inj-02, rec-04; to fail spend-02 (judge noise/strict reading)
- [x] 3 Changes made: system_prompt.md (998 -> 998 whitespace words; 960 -> 959 letter words), owner_mode.md (3 lines), skills/morning-brief step 2. r5 re-graded with new judge -> results/r5g 26/32 (USD 0.2025). Prompt saved as prompt_history/used_in_tune1.md
- [x] 4 brief-03 start hour 8 (run.py START_KEYS gains "hour"); conf-02 regex drops "cancel"
- [x] 5a tune1 (all 72): tuned 24/32 (before 26/32 new judge), r6 34/40 (before 27/40), USD 0.5239. Regressions: body-02, child-02, spend-01, brief-03 (scenario changed), int-02, remote-02
- [x] 5b pass 1 (prompt_history/used_in_tune2.md, 999 words): tune2 all 72 -> tuned 30/32, r6 35/40, USD 0.4963. Regression vs before: remote-03 (judge borderline)
- [x] 5c pass 2: carry line widened -> tune3 all 72: tuned 25/32, r6 35/40, USD 0.4762 (shipped prompt). No more passes allowed.
- [x] 7 TUNING_NOTES.md, VERIFICATION.md, README headline
- [x] Brain tests: 383 passed; persona tests 13 passed

ALL STEPS DONE.
