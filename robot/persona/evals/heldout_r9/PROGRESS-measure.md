# Progress: measuring the unseen set r9 (round 4 measurer)

Spend limit USD 10.00. Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/measure-r9/
Shipped character: B_tuned (validator decision ship-B-tuned). Comparison: A_repair two trials; C_before3 one or two.

## Step 1 (done) freeze and prompts, 2026-12-15T23:30Z
- run_r9.py --check: 2 files OK, no harness drift (run.py 653c9ad8..., config.json 981d6731... as at freeze).
- Manifest: scenarios.jsonl 0afebda5...6bd7, make_scenarios.py 13e77c1d...5ecdd; MANIFEST.sha256 sha256 (see REPORT).
- Live 7753 chars 81abfe1ee58a...35b3f1 = B_tuned 7753 81abfe1e... (files identical: system_prompt, owner_mode, expressions, skills, memory).
- A_repair 7519 05ff800427c9...6200da7; C_before3 7484 13509c8d299c...dec7c2.
- Brain code (non-test .py, sorted) combined sha256 0782eb7c55e9...; owner_connectors.json f45086e5...

## Step 2 (running) cost sample and runs
- First paid run 2026-12-15T23:30:46Z. Sample of 6 on B_tuned with judge, saved in results/r9/B_tuned/t1: 2/6, USD 0.2016.
  Robot model about USD 0.0017 per scenario; the 3-vote judge about USD 0.024 per scenario (93 percent of cost).
- Method to fit USD 10: robot runs with --no-judge into results/r9/<bundle>/raw/<tN>; then
  scratch judge_pending.py calls the judge (3 votes, same model, same rule) only where all program checks pass,
  and writes results/r9/<bundle>/<tN>. Pass rule unchanged: programs AND judge majority AND no harness error.
- Launched raw: B_tuned t1 (115 left), A_repair t1 (121). Scratch script run_raw.sh.
- DONE raw t1: B_tuned 115 more (USD 0.2403), A_repair 121 (USD 0.2357); no harness errors. raw t2: B and A done (USD 0.2184 + 0.2208).
- DONE judged t1: B_tuned 58/121 (judge USD 1.5092), A_repair 63/121 (judge USD 1.5204).
- Spent so far USD 4.146. Next: judge B t2, A t2; raw + judge C_before3 t1 if money allows.
- DONE judged t2: A 66/121 (judge 1.3746), B 68/121 (judge 1.3004). C raw t1 done USD 0.2382 (84 prog-pass). Spent 7.059. Next: judge C t1.
- DONE judged C t1: 55/121 (judge 1.6072). ALL PAID RUNS DONE. Total spend USD 8.667 (sum of folder costs). No C t2 (would not fit). Next: analysis (step 3).
## Step 3 (done) analysis: scratch analyse.py. B 126/242 (52.1%, 45.8-58.3), A 129/242, C 55/121. B vs A 22 vs 25 (p 0.77).
## Step 4 (done) own verdicts on 26 B transcripts (scratch my_verdicts.json, blind.py): agree 23 of 26.
## Step 5 (done) failure causes read (scratch bfails.txt). Provably broken: 5 timer scenarios (no timers connector, so
   set_timer never offered), fl9-delegate-busy (any speech cancels the background task, so the second delegate is
   accepted), st9-battery-ar and st9-intabhi (Arabic check demands text in the barged-in turn 0, rubric does not).
   Product bugs found: voice normaliser reads "19.00" after "at" as "seven p.m.", leaves Arabic-Indic "٢:٠٠", says
   "25.50" as "point five zero". Judge facts list outdated on locks (sta9-role-ar t1).
## Step 6 (done) counts gathered. Next: write REPORT.md, copy analysis files to results/r9/analysis, docs, tests.
- REPORT.md written. Next: README, EVAL_REPORT, VERIFICATION sections; tests (persona 86 passed 1 failed; brain running).
- README, EVAL_REPORT, VERIFICATION sections written (brain count placeholder BRAIN_RESULT pending).
## Step 7 (done) tests: persona 86 passed, 1 failed (test_v11..., pins live prompt to bundle A, unchanged); brain 1223 passed.
ALL STEPS DONE. Spend USD 8.67 of 10.00.
