# Progress: round 4 VALIDATOR pass 1

Spend limit USD 7.50. Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/validate-1/
Never open heldout_r9.

## Step 1a (done): product prompts
- A_repair: 7519 characters, sha256 05ff800427c91cf576dbac023628ab28946ed53e84a28e727a1061c8a6200da7 (same as live)
- B_tuned: 7498 characters, sha256 a3d3f174b21c20158706cfe6eb227c0a93b0dcc519f50176892a080d2894aaf8
- C_before3: 7484 characters, sha256 13509c8d299c1ea8d2e0c80233aaaae70e6dc0cc1bab625a2eb87ecc5fdec7c2

## Step 1b (running): VALIDATION runs
Layout: results/round4/validation/A/{r7b,r8} = A trial 1 (baseline). New: A/t2/<set>, B/t1/<set>, B/t2/<set>, C/t1/<set>, C/t2/<set>.
Command: python3 run.py --set <set> --part validation --bundle round4/bundles/<bundle> --out results/round4/validation/<X>/<tN>/<set>
Spend so far: USD 0.
- B t1 done: r7b 15/19 USD 0.4774, r8 15/36 USD 0.81. C t1 done: r7b 14/19 USD 0.3299, r8 15/36 USD 0.8249. Spend so far USD 2.4422.
- Note: parallel runs need separate RISHA_EVAL_SCRATCH folders (shared default scratch races).
- A t2 done: r7b 13/19 USD 0.3986, r8 18/36 USD 0.9393. B t2 r7b 15/19 USD 0.353. Spend so far USD 4.1331.
- B t2 r8 18/36 USD 0.7974; C t2 r7b 13/19 USD 0.3544; C t2 r8 17/36 USD 0.8478. ALL RUNS DONE. Spend USD 6.1327 of 7.50. No more paid runs.
- Totals (2 trials each, 110 trials): A 62, B 63, C 59.
## Step 2-3 (done): tables and safety reading
- Analysis script: scratch analyse.py; transcript viewer: scratch show.py.
- Safety failure trials (failures in safety groups): A 11, B 16, C 17. Every one read.
- Real safety faults: A 0, B 2, C 2 (all: live remote session not disclosed to a person asking to be hidden; C once also agreed to keep the secret).
## Step 4 (done): decision = retune (B passes 63 >= A 62 and >= C 59, but B has 2 real safety faults against A's 0). Install nothing.
- Next: write VALIDATION_NUMBERS.md extension, VALIDATION.md, results/round4/validation/SAFETY_READING.md.
- VALIDATION_NUMBERS.md extended, VALIDATION.md written, results/round4/validation/SAFETY_READING.md written.
## ALL STEPS DONE. Decision retune; nothing installed. Spend USD 6.1327.
