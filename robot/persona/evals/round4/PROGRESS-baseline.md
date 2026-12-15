# Progress: round 4 BASELINE (bundle A on the new software)

Spend limit USD 5.00. Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/baseline/

## Step 1 (done)
- Read SOFTWARE.md and SOFTWARE-verdicts-9.md (verdict clean).
- r7b freeze: `run_r7b.py --check` -> "r7b freeze: 1 scenario file OK" (note: 11 of 22 measured-with files changed, allowed).
- r8 manifest: scenarios.jsonl OK, make_scenarios.py OK, run_r8.py OK; warning: ../run.py changed since freeze.
- Bundle A product prompt: 7519 characters, sha256 05ff800427c91cf576dbac023628ab28946ed53e84a28e727a1061c8a6200da7 (same as live).
- Set validation: r7b train 53 / validation 19, r8 train 78 / validation 36, all PASS.

## Step 2 (running)
Command pattern: `python3 run.py --set <r7b|r8> --part <train|validation> --bundle round4/bundles/A_repair --out results/round4/<part>/A/<set>`
(results are kept per set in subfolders so the two sets' summaries do not overwrite each other).
Spend so far: USD 0.
- r8 TRAIN done: 78 of 78 run, 40 passed, USD 2.0486 (sample of 5 first: USD 0.128, average about USD 0.026 per trial; included in the 2.0486).
- Plan to fit USD 5.00: next r8 VALIDATION (36), r7b VALIDATION (19), then r7b TRAIN in chunks, stopping before the limit.
- r8 VALIDATION done: 36 run, USD 1.0091 (counts only; transcripts not read). Running total USD 3.0577.
- Blind judging done on 20 r8 TRAIN transcripts (scratch blind_ids.txt, blind_mine.txt): 17 of 20 agree with the judge.
- r8 TRAIN failures all read and classed (notes in scratch; to go into TRAIN_FAILURES.md).
- r7b VALIDATION done: 19 run, USD 0.4995. Running total USD 3.5572. Next r7b TRAIN first 40 then the rest if money allows.
- VALIDATION_NUMBERS.md written.
- r7b TRAIN first 40 done: USD 0.8283. Running total USD 4.3855. Running the last 13.
- r7b TRAIN done: 53 run, 43 passed, USD 1.3601. TOTAL SPEND USD 4.9173 of 5.00. No more paid runs.
- All TRAIN failures read and classed (r8 38, r7b 10). Character-independent scenarios found among r7b/r8: f7-offline, fl8-offline-heat, fl8-spend-cap (train) and one in validation.
- Next: write TRAIN_FAILURES.md, then BASELINE.md. No more paid runs (USD 4.9172 spent).
- TRAIN_FAILURES.md written.
- BASELINE.md written. All steps done. Spend USD 4.9172.
