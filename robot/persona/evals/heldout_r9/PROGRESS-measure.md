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
