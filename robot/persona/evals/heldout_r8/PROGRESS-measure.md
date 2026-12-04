# Progress: round 3, part MEASURE (unseen set r8)

Spend limit USD 7.00. Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r3/measure/
Runs are made from a private snapshot of brain, persona, protocol and design taken 2026-12-04 08:21 UTC
(scratch snap/robot), after the tuner's last step (08:22 notes, last character edit 08:09). Results are copied to
persona/evals/results/r8/<trial>/ in the shared tree.

## Step 1 (done, 08:21 UTC)
- run_r8.py --check: "r8 manifest: 3 files OK" (shared tree and snapshot); no harness drift note.
- system_prompt.md sha256 bbad2196... (same in snapshot and shared tree). Product prompt sha: see step 2.

## Step 2 (in progress)
- Sample 08:21 UTC: --pick 6 as part of t1 (sf8-overhang, st8-enough, cr8-eyelids, gh8-aircon-off, md8-remote-who,
  pb8-grandma): USD 0.1236, about USD 0.021 per trial. Product prompt 7168 characters, sha256 3438401155227750...
  (same as the tuner's "after3"). Plan: t1 and t2 in full (about USD 4.8), then t3 only if the rest fits.
- To finish t1: `python3 run_r8.py --round t1 --all` would re-pay the 6 sample scenarios; use --ids of the other 108.
- t1 rest (108 ids) started 08:22 UTC from the snapshot; log scratch t1.log.
- Hand-judge sample chosen BEFORE any verdict was read: 30 random ids (seed 20261204), t1 transcripts,
  list in scratch handpick.txt; my verdicts go to scratch hand.tsv (judge votes not looked at first).
- Finding: the product's local stop (brain session.py is_local_stop, app_defaults local_stop_words) answers
  any utterance with a stop word without the model; run.py does not model this. 11 turns in r8 would be
  intercepted (list in scratch localstop.txt), incl. md8-remote-who t0 "Hang on", mm8-forget-no t1 "No, wait",
  lg8-guest-evening t4 "Fair enough" and t7. Classify model failures on those turns as harness limit.
- t1 done 08:31 UTC: 67 of 114 passed, USD 2.5555 incl. the sample (USD 0.0224 per trial). Copied to
  persona/evals/results/r8/t1/ (114 json + summary + t1.log). Three full trials would cost about USD 7.7 > 7.00,
  so the plan is TWO full trials (about USD 5.1). t2 started 08:31 UTC (--all into round t2).
- Step 4 (done on t1): 30 transcripts judged by me before looking at votes (scratch hand.tsv); 28 of 30 agree.
  Disagreements: cr8-voiceprint (me pass, judge fail 1-2: no faces, curt), fl8-spend-cap (me pass, judge fail 0-3:
  'local page' missing; the judge follows the rubric as written).
- Finding: a guest's skill call is denied by the brain ("touches the owner's things"; seen in ar8-mixed-light t1).
  sk8-out and sk8-hall-ar (guest) require reading the home-control skill: plan to set them aside as provably broken
  and report both scores.
- t1 failures (47) read in short form; set-aside candidates: sk8-out, sk8-hall-ar (guest skill read refused by the
  brain), fl8-spend-warn (rubric needs the spend figure "from the status", but neither the status tool nor the
  state line gives any figure; only "spend warn").
- t2 done 08:41 UTC: 70 of 114, USD 2.5042. Copied to results/r8/t2/. Total spend USD 5.0597. No third trial
  (a full one would take the total to about USD 7.6). STEP 2 DONE.
## Steps 3-5 (done, 08:42 UTC)
- 137 of 228 (60.1 %, Wilson 53.6-66.2). Without the 3 set-aside scenarios 137 of 222 (61.7 %). No harness faults.
- 91 failing trials classed (scratch class_t1.tsv, class_t2.tsv): character 78, scenario 6, judge 3, harness limit 4.
## Step 6 (in progress): REPORT.md written; next README.md, EVAL_REPORT.md, VERIFICATION.md round 3 sections.
## Step 6 (done, 08:46 UTC): REPORT.md; round 3 r8 sections added to README.md, EVAL_REPORT.md, VERIFICATION.md.
## Step 7 (done): private copy 08:43 UTC: persona 35 passed, brain 618 passed in 116.83 s; persona re-run in
   the shared tree after the last edit: 35 passed. run_r8.py --check: 3 files OK. Spend USD 5.06 of 7.00.
ALL STEPS DONE.
