# Progress: round 3, part BASELINE

Spend limit USD 5.50. Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r3/baseline/
Runs are made from a private snapshot of brain, persona, protocol and design taken 2026-12-04 07:10 UTC
(scratch/snap/robot), so edits by other teams cannot change a run half way. Results are written straight
to persona/evals/results/r7b_product/<trial>/ in the shared tree.

## Step 1 (done, 07:11 UTC)
- run_r7b.py --check: "r7b manifest: 22 files OK" (shared tree and snapshot). --validate: 72 scenarios, 11 categories, PASS.
- Product prompt: 7170 characters, sha256 cf7e2a27538e6e6bd44930bbed45678cdeac38757d4c03ca4acbafba23603803
  (same in the snapshot and the shared tree).

## Step 2 (in progress)
- Sample (07:12): 6 scenarios (--pick 6) as part of t1: USD 0.110, about USD 0.018 per trial. Plan: 2 full trials (about USD 3.1).
- t1 done (07:13-07:3x UTC): 48 of 72 passed, USD 1.5294 (includes the sample). Files: results/r7b_product/t1/ (72 json + summary), t1.log.
  Machine load was 7 to 10 during t1 (other teams' CAD and evaluation jobs); heartbeat-gap warnings were printed.
- t2 started 07:3x UTC from the snapshot (--all into results/r7b_product/t2).
## Step 4 (in progress)
- All 24 t1 failures read and classed; 10 random t1 passes read (seed 20261204). Classes kept in scratch classes_t1.json.
- t2 done: 46 of 72, USD 1.3952. Total both trials 94 of 144, USD 2.9247 (agent 0.2506, judge the rest). No third trial (task asks for two).
- t2 failures read (6 new ones in full, 20 repeats in short form). Next: write BASELINE.md, then run the tests from a private copy.
## Steps 3 to 6 (done, 07:30 UTC)
- 50 failures classed: (a) 39, (b) 10, (c) 1, (d) 0. 60 transcripts judged by hand, 59 agree with the judge.
- BASELINE.md written (persona/evals/round3/BASELINE.md).
- Tests from a private copy: persona 35 passed, brain 618 passed. Manifest check still 22 files OK.
- Spend USD 2.925 of 5.50. ALL STEPS DONE.
