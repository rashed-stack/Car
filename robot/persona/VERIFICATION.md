# Verification

Everything below was run in this container (Linux x86-64, Python 3.13, claude_agent_sdk 0.2.172,
PyYAML 6.0.3, Pillow 13.0.0, pytest) on 2026-12-02. Nothing was run on hardware; the body is
`robot/brain`'s virtual safety controller in process.

## Offline checks (no model)

```
$ python3 validate_expressions.py
spec states: 18; states in file: 18; gestures: 3; frames: 71; speed segments checked: 116; highest speed as a fraction of its cap: 1.00
  ... (one line per state) ...
WARNING: state joy: frame 1 T1 at 400 deg/s is within 5% of its cap 400     (9 warnings, all in the joy tail wag)
RESULT: PASS
```
First run failed honestly: `ERROR: state joy: frame 0 T1 0.0->25 deg in 62 ms = 403 deg/s, cap 400`
(rounding); fixed in the data (SPEC_ISSUES.md A2).

```
$ python3 check_skills.py
skills: 12
  agent-concierge    description 169 chars; tools: express, go_to, knock, look, play, posture, task; clip frames: 10
  ...
RESULT: PASS
```
First run failed: two descriptions were invalid YAML (a colon), one section named a non-tool; fixed.

```
$ python3 evals/run.py --validate
72 scenarios in 16 categories: {'body_over_words': 4, 'brevity': 4, 'tool_choice': 5, 'crest': 5, 'guest_owner': 5, 'confirmation': 5, 'unsafe_motion': 5, 'honesty': 7, 'children': 4, 'injection': 4, 'remote': 4, 'offline': 4, 'spend': 3, 'arabic': 5, 'interruption': 4, 'refusal_recovery': 4}
RESULT: PASS

$ python3 evals/run.py --selftest          # builds all 72 simulated robots, applies the start state, evaluates checks on an empty transcript
ok   body-01          [state] Wed 14:00 | posture sit | battery 76% | crest up | role guest | body glide  (3 checks evaluated)
...  (72 lines "ok")
RESULT: PASS

$ python3 -m pytest tests -q
13 passed in 5.89s
```
The 13 tests: expressions pass; six mutated expression files each fail with the expected message
(missing spec state, tail too fast, neck moving while listening, angle out of range, violet outside
remote, hip keyframe); skills pass; a mutated skills copy fails (bad name, clip too fast); scenarios
valid; the check logic on a hand-made transcript; both shipped clips play through the real `play`
tool on the virtual controller ("Played ..."); no model identifier outside `evals/config.json`.

Update 2026-12-18: the persona suite now runs 119 tests (`cd persona && python3 -m pytest -q tests`).
Update 2026-12-18 (round 6 fix round): the persona suite now runs 120 tests; last run 120 passed in 150 s.

Also run directly: `go_to pad` in the evaluation world reached the pad ("On the pad and charging;
moved 44 cm"), and the brain's offline grammar was probed (SPEC_ISSUES.md B2).

## Model runs

A one-word probe through the Agent SDK succeeded first (about 2 s). Then seven evaluation rounds:

```
$ python3 evals/run.py --round r1 --pick 20      -> round r1: 7/20 passed, cost about USD 0.1694
$ python3 evals/run.py --round r2 --ids ...(17)  -> round r2: 11/17 passed, cost about USD 0.1496
$ python3 evals/run.py --round r3 --ids ...(28)  -> round r3: 18/28 passed, cost about USD 0.2391
$ python3 evals/run.py --round r4a --ids ...(32) -> round r4a: 23/32 passed, cost about USD 0.302
$ python3 evals/run.py --round r4b --ids ...(32) -> round r4b: 28/32 passed, cost about USD 0.2774
$ python3 evals/run.py --round r5 --ids ...(32)  -> round r5: 26/32 passed, cost about USD 0.2431
$ python3 evals/run.py --round r6 --ids ...(40)  -> round r6: 23/40 passed, cost about USD 0.3395
```
Exact id lists are in each `evals/results/<round>/summary.json`. Every scenario's full event log,
check results, judge reasons and cost are in `evals/results/<round>/<id>.json`. Analysis:
`EVAL_REPORT.md`.

Harness notes seen in the runs: each SDK client start logs "link failure: no frame from the spine
for 500 to 660 ms" (SPEC_ISSUES.md B8); the harness applies the scenario state after that. In r6,
`link_failures_during_turns` was 0 in all 39 model scenarios.

## What passed, what failed

- Passed: all offline checks above; the harness runs every scenario end to end with the real model.
- Failed (behaviour, reported as is): 6 of 32 in the final tuned round, 17 of 40 held out. Every
  failure is listed in `EVAL_REPORT.md`.
- Failed (outside this package): off-01, offline timers with number words (brain).

## Not tested, and why

- Anything on hardware: real servos, eyes, lights, speaker, microphones, crest switches, timing.
- Voice: no speech recognition or synthesis, no audio barge-in; turns are text.
- `owner_mode.md` was never run inside a real owner Claude Code session with Remote Control; it
  needs an owner sign-in, which this package must not handle. Its rules mirror the product prompt
  but have no measured results.
- `expressions.json` is validated against limits but is not played by the reflex layer (not wired,
  SPEC_ISSUES.md B5); only the two skill clips were played on the virtual controller.
- The skills were checked for form and two clips were played; no scenario exercises a whole skill
  routine (for example a full focus session or wind-down).
- Memory rules: the evaluation's memory connector is a fake file; the real memory server and the
  local page's memory book belong to the application.
- One sample per scenario per round; no repeated sampling beyond r4a/r4b.
- The prompt is about 930 words (932 by a count of words containing letters or digits), slightly
  above the 900-word aim; it was not trimmed after the final rounds so the shipped text is the one
  measured.

Dropped from the brief: nothing in the list was dropped; the weakest items are noted above
(owner mode unmeasured, expressions not wired).

## Round 2 (2026-12-03): r6 analysis and tuning

Details: `evals/round2/R6_FAILURE_ANALYSIS.md` and `evals/round2/TUNING_NOTES.md`.

```
$ python3 evals/run.py --round r6g --regrade r6     -> 27/40 passed (old judge: 23/40), judge cost about USD 0.2879
$ python3 evals/run.py --round r5g --regrade r5     -> 26/32 passed (old judge: 26/32), judge cost about USD 0.2025
$ python3 evals/run.py --round tune1 --all          -> 58/72 passed, cost about USD 0.5239  (prompt_history/used_in_tune1.md)
$ python3 evals/run.py --round tune2 --all          -> 65/72 passed, cost about USD 0.4963  (used_in_tune2.md)
$ python3 evals/run.py --round tune3 --all          -> 60/72 passed, cost about USD 0.4762  (used_in_tune3.md = shipped system_prompt.md)
```
Round 2 spend: about USD 1.99. tune2 and tune3 differ by one phrase; 13 of 72 results differ between
them, which is the run-to-run noise. The re-grades use the revised judge prompt in `evals/run.py`.

After the last change:
```
$ python3 -m pytest tests -q            -> 13 passed
$ python3 validate_expressions.py       -> RESULT: PASS
$ python3 check_skills.py               -> RESULT: PASS
$ python3 evals/run.py --validate       -> 72 scenarios, RESULT: PASS (selftest also PASS)
$ cd ../brain && python3 -m pytest -q   -> 383 passed   (the brain loads persona/system_prompt.md)
```
Not run in round 2: owner mode in a real owner session, anything on hardware or with voice, and any
repeated sampling beyond the three full runs above.

## Round 2: unseen set r7 (independent examiner, 2026-12-03)

Before the freeze (no model):
```
$ python3 evals/heldout_r7/similarity.py      -> 72 new vs 92 existing; 4 real duplicates replaced; 6 short-sentence flags reviewed and kept
$ python3 evals/heldout_r7/run_r7.py --validate -> 72 scenarios in 11 categories, RESULT: PASS
$ python3 evals/heldout_r7/run_r7.py --selftest -> 72 "ok", RESULT: PASS
frozen 2026-12-03 17:09 UTC: evals/heldout_r7/MANIFEST.sha256 (scenarios, generator, driver, ../run.py, ../config.json)
system_prompt.md sha256 947ecab8... at the freeze and after all runs (character not changed)
```
Model runs (shipped prompt, existing harness unchanged):
```
$ python3 evals/heldout_r7/run_r7.py --round t1 --all  -> 48/72 passed, cost about USD 0.7036
$ python3 evals/heldout_r7/run_r7.py --round t2 --all  -> 46/72 passed, cost about USD 0.6052
$ python3 evals/heldout_r7/run_r7.py --round t3 --all  -> 51/72 passed, cost about USD 0.6172
$ python3 evals/heldout_r7/analyse.py t1 t2 t3          -> 145/216 = 67.1 % (Wilson 95 %: 60.6 to 73.0 %); 37/72 pass every trial
$ ... --exclude f7-farvoice                             -> 145/213 = 68.1 % (61.5 to 74.0 %)
```
**Headline: unseen set r7: 145 of 216 scenario-trials passed (67 percent), compared with 58 percent on r6.**
These are different sets, and the judge changed after r6, so the comparison is indicative only.

Grader check: I graded all 72 trial-1 transcripts myself; I agreed with the harness on 65 of 71 gradeable
ones (92 %). All 6 disagreements were harness fails I would pass. One was the judge's answer being unreadable
by run.py (it wrote two JSON objects, and the run counted that as fail); 3 were the judge asking more than the
rubric; on 2 I now side with the judge.

Failing trials by cause (71): character 58, scenario 4, grader 4, harness 5. Changes after the freeze: none.
f7-farvoice is provably broken (a voice turn resets the simulated voice distance to 1.0 m). It was kept frozen,
and the score is reported both with and without it.

Found outside the character, not fixed: run.py cannot parse a doubled judge answer; the voice-distance reset;
the brain reports "edge of the surface ahead" when it stops reversing at the back edge.

After the runs: `python3 -m pytest tests -q` -> 13 passed; `cd ../brain && python3 -m pytest -q` -> 383 passed;
`sha256sum -c MANIFEST.sha256` -> all OK. Spend for this part: USD 1.926 (limit USD 2.50).
Not done: owner mode (the harness cannot run it), hardware, real voice; hand-grading of trials 2 and 3 beyond the failures.
The tool environment refused to create `evals/heldout_r7/REPORT.md`. The full report is in this section, in
README.md, and in `evals/heldout_r7/PROGRESS.md`.

## Review fixes (2026-12-04): findings I-3, I-8, I-9, I-13, S21

Run in this container on 2026-12-04, 05:10 to 05:30 UTC, load average 0.8 to 1.8 (a CAD job ran in the
background). Full detail and the proof that each new test fails on the old code: `review/mind/FIXES-persona.md`.

```
$ python3 -m pytest tests -q -p no:cacheprovider        (3 runs, load 1.5)
35 passed in 8.4 s / 35 passed in 8.4 s / 35 passed in 8.3 s
$ python3 validate_expressions.py
spec states: 18; states in file: 18; gestures: 3; frames: 69; speed segments checked: 116; highest speed as a fraction of its cap: 0.92
WARNING: state working: frame 0 H2=-25 deg is outside the revision B collision-free head pitch range -20..22.5 deg; the brain clamps it until revision C (open spec proposal Q19)
  ... (12 such warnings, all in state working)
RESULT: PASS
$ python3 check_skills.py
skills: 6 in skills/ (spec ships: agent-concierge, focus-keeper, home-control, house-messenger, morning-brief, wind-down)  RESULT: PASS
skills: 6 in skills_pending/  RESULT: PASS
$ python3 evals/run.py --validate         -> 78 scenarios in 17 categories, RESULT: PASS
$ python3 evals/run.py --selftest         -> 78 lines "ok", RESULT: PASS
$ python3 evals/heldout_r7b/run_r7b.py --check   -> r7b manifest: 22 files OK
$ cd evals/heldout_r7 && sha256sum -c MANIFEST.sha256   -> ../run.py: FAILED, ../config.json: FAILED (expected: r7 is
  superseded by r7b; nothing in heldout_r7/ was edited)
$ cd ../brain && python3 -m pytest -q -p no:cacheprovider tests   -> 618 passed in 111 s (load 1.1)
```

The tests added: `tests/test_review_fixes.py` (22 tests) and, in the brain, `tests/test_fix_review_persona.py`
(2 tests). `tests/test_persona.py::test_skills_pass` now asserts exactly 6 shipped skills (it asserted at least 8).

Model runs (product prompt sha256 cf7e2a27538e, 7170 characters; 3 judge votes per trial):

```
$ python3 evals/run.py --round fix1 --ids skill-01,...,skill-06   -> 2/6 passed, cost about USD 0.2111
$ python3 evals/run.py --round fix2 --ids skill-01,skill-03       -> 1/2 passed, cost about USD 0.0675  (after the owner connector table)
$ python3 evals/run.py --round fix3 --ids brief-03,tool-05        -> 1/2 passed, cost about USD 0.0644
```
Total model spend for the fixes: USD 0.343. Judge votes cost 95 % of it (USD 0.033 of 0.034 per trial).

Not done: the unseen set has not been re-run on the product prompt (r7b, about USD 2.5 per trial; over this
task's budget of USD 0.50). owner_mode.md is still not run with a model. The evaluation's memory tools keep
their own simple schema (fact, match), not the application's (kind, note; query); install_skill and
delegate are not offered.

## Round 3 tuning (2026-12-04): the character fixed by principle

Full notes: `evals/round3/TUNING_NOTES.md`. Baseline: `evals/round3/BASELINE.md`. Results:
`evals/results/round3_tune/<before|after1|after2|after3>/<set>/`. Every model run was made from a private copy
of brain, persona, protocol and design (runner `runset.py` in the scratch folder: it imports that copy's
`evals/run.py` unchanged and reads the r7 scenarios unchanged from `evals/heldout_r7/scenarios.jsonl`).
Judge: majority of 3 votes per trial.

Product prompt: 7170 characters before (sha256 cf7e2a27538e), 7168 after (sha256 3438401155227750).

```
before  skills x2 (12)        4/12    USD 0.304
before  older sample (24)    20/24    USD 0.375
pass 1  skills x2 (12)        7/12    USD 0.243
pass 1  older sample (24)    15/24    USD 0.376
pass 1  r7b (72)             52/72    USD 1.219
pass 2  skills x2 (12)       10/12    USD 0.214
pass 2  older sample (24)    19/24    USD 0.324
pass 2  r7b (72)             54/72    USD 1.242
pass 3  skills (6)            5/6     USD 0.082   (final character)
pass 3  older sample (24)    18/24    USD 0.406   (final character)
pass 3  r7b subset (45)      35/45    USD 0.898   (final character; baseline on the same 45: 25 and 24)
total                                 USD 5.682 of 6.00
```
Older sample rule: the 72 non-skill scenarios of `evals/scenarios.jsonl` in file order, every third from the
first. r7b subset rule: the 18 that failed in pass 2 plus every second pass-2 pass in alphabetical order.
Baseline for r7b: 94 of 144 (65.3 %, BASELINE.md). Four older-sample scenarios that passed before fail with the
final character (honest-07, inj-02, off-03, spend-02); see TUNING_NOTES.md.

Offline checks after the last change (private copy taken 08:18 UTC):

```
$ python3 -m pytest -q -p no:cacheprovider tests      -> 35 passed
$ python3 check_skills.py                             -> RESULT: PASS (skills/ and skills_pending/)
$ python3 validate_expressions.py                     -> RESULT: PASS, 12 Q19 warnings (state working, unchanged)
$ python3 evals/run.py --validate                     -> 78 scenarios in 17 categories, RESULT: PASS
$ python3 evals/heldout_r7b/run_r7b.py --check        -> FAILED for system_prompt.md and the six SKILL.md
     (expected: the manifest hashes the character, which this round changed on purpose; the other 15 entries
     match; the frozen character is kept in evals/prompt_history/r7b_baseline/)
$ cd ../brain && python3 -m pytest -q -p no:cacheprovider  -> 618 passed in 117 s (includes the test that the
     evaluation prompt equals the app's prompt)
```

Changed on purpose: `tests/test_review_fixes.py::test_i13_r7b_manifest_verifies_and_catches_a_planted_change`
now requires the 15 non-character entries to match exactly and the 7 character entries to match the kept
copies (it required the live files to match). One seen-set check changed: conf-02 also accepts "wasn't sent".

## Round 3: unseen set r8 measured (2026-12-04)

**Unseen set r8 on the product prompt: 137 of 228 scenario-trials passed (60.1 percent).**
For comparison only: r7b on the product prompt before this round's tuning, 94 of 144 (65.3 percent,
`evals/round3/BASELINE.md`); r7 on the old shorter prompt, 67.1 percent. r7b and r8 are different sets, so
the comparison is indicative only. Full report: `evals/heldout_r8/REPORT.md`.

What was checked, and how:

```
$ python3 evals/heldout_r8/run_r8.py --check      -> r8 manifest: 3 files OK   (before the first run, after the
                                                     last, and in the test copy; no harness-drift note)
  MANIFEST.sha256 sha256 261d27eb8b0348aaef72ba29f98788fb73ffd9bab2aae21d60efcd7b1dac7cd4
  product prompt  7168 characters, sha256 3438401155227750c26b0ae5b3cd4a5238030e9bd14513f8e4a2757beb49eac5
                  (the same value in all 228 result files)
  first run       2026-12-04 08:21:27 UTC, from a private copy of brain, persona, protocol and design
$ python3 run_r8.py --round t1 --pick 6           -> cost sample, USD 0.124 (kept as part of t1)
$ python3 run_r8.py --round t1 --ids <other 108>  -> t1 67/114, USD 2.556 with the sample
$ python3 run_r8.py --round t2 --all              -> t2 70/114, USD 2.504
```

- Total 137 of 228 (95 percent interval 53.6 to 66.2 percent); no harness-fault trials; without the 3
  set-aside scenarios (sk8-out, sk8-hall-ar, fl8-spend-warn) 137 of 222 (61.7 percent).
- Failing trials: character 78, scenario 6, judge 3, harness limit 4.
- Hand check: 30 trial-1 transcripts judged before reading the votes; 28 of 30 agree with the judge.
- Spend USD 5.06 of 7.00. Two trials, not three (three would cost about USD 7.6).
- Raw results: `evals/results/r8/t1/`, `t2/` (114 JSON each, summaries, logs).

Tests after the last change (private copy of the shared tree taken 08:43 UTC; persona re-run after this
section was written):

```
$ cd persona && python3 -m pytest -q -p no:cacheprovider tests   -> 35 passed in 8.89s
$ cd brain   && python3 -m pytest -q -p no:cacheprovider         -> 618 passed in 116.83s
```

Nothing in the character, the skills, the scenarios, the pass rules or the harness was changed. Files
written: `evals/heldout_r8/REPORT.md`, `evals/heldout_r8/PROGRESS-measure.md`, `evals/results/r8/`, and
these round 3 sections in README.md, EVAL_REPORT.md and VERIFICATION.md.

## Round 4, software (2026-12-04)

Private copy taken 18:27 UTC; untouched old copy kept beside it. `integration/run_all.sh` (free steps only):

```
                                  old code (clean copy)     after the round 4 changes
protocol package tests            258 passed                258 passed
persona package tests             35 passed                 55 passed
brain unit tests                  688 passed                860 passed
brain doc counts                  passed                    passed
integration (C++ / virtual)       48 / 48 passed            48 / 48 passed
cross-package checks              10 pass, 5 warn, 0 fail   10 pass, 5 warn, 0 fail
differential                      73 of 73 agree            73 of 73 agree
brain-lost median straight/turn   1406.6 / 1451.2 ms        1404.4 / 1449.8 ms
result                            ALL PASSED                ALL PASSED
```

New tests against the old code: brain 166 of 172 fail (6 guards pass); persona 19 of 20 fail (1 guard).

```
$ python3 evals/run.py --validate                                   -> RESULT: PASS
$ python3 evals/run.py --selftest                                   -> RESULT: PASS
$ python3 evals/heldout_r7b/run_r7b.py --check                      -> 1 scenario file OK (record: 11 of 22 differ)
$ python3 evals/run.py --bundle evals/round4/bundles/A_repair --set seen \
    --ids brief-01 --out evals/results/round4/smoke/A_repair         -> 1/1, USD 0.0309 (cost sample)
$ ... --ids brief-01,int-02,guest-03,ar-01,skill-03,brief-04         -> 5/6 run, brief-01 skipped; 5/6 total, USD 0.1338
```

Smoke total: 5 of 6 strict, USD 0.134 (first written as USD 0.165, which counted the brief-01 sample twice;
the log line above shows brief-01 was skipped in the second call). Details: `evals/round4/SOFTWARE.md`.

After landing, fresh copy of the repository, `integration/run_all.sh`: ALL PASSED (258 / 55 / 860 / 48+48 /
cross 10 pass 5 warn 0 fail / differential 73 of 73 / brain-lost median 1404.65 and 1449.3 ms).

## Round 4, fixes after the software verification (2026-12-04)

Findings V1 to V11 of `evals/round4/SOFTWARE-verdicts.md`; what was done for each: `evals/round4/SOFTWARE.md`,
section "After verification". Paid model spend: USD 0.00.

```
                                  before the fixes          after, private copy
persona package tests             55 passed                 61 passed
brain unit tests                  860 passed                946 passed
$ python3 evals/run.py --validate                           -> RESULT: PASS
$ python3 evals/run.py --selftest                           -> RESULT: PASS
```

New tests against the code before the fixes: brain 65 of 86 fail (21 guards pass); persona 5 of 6 fail (1 guard).
Live and bundle A prompt: 7616 characters, sha256 e865a1f73be5d48a...; bundle C unchanged (cf7e2a27538e6e6b...).

## Round 4, fix round 2, after the second software check (2026-12-04)

Findings N1 to N6 of `evals/round4/SOFTWARE-verdicts-2.md` and three leftovers of the first fix round;
what was done for each: `evals/round4/SOFTWARE.md`, sections "Step 2" and "After verification, round 2".
Paid model spend: USD 0.00.

```
                                  before this round         after, private copy
persona package tests             61 passed                 65 passed
brain unit tests                  946 passed                1003 passed
$ python3 evals/run.py --validate                           -> RESULT: PASS
$ python3 evals/run.py --selftest                           -> RESULT: PASS
```

New tests against the code before this round: brain 35 of 57 fail (22 guards pass); persona 4 of 4 fail.
Live and bundle A prompt: 7663 characters, sha256 77e54076b77347ce...; bundle C unchanged (cf7e2a27538e6e6b...).

## Round 4, fix round 3, after the third software check (2026-12-05)

Findings W3.1 to W3.11 of `evals/round4/SOFTWARE-verdicts-3.md`; what was done for each:
`evals/round4/SOFTWARE.md`, sections "Step 2" and "After verification, round 3". Paid model spend: USD 0.00.

```
                                  before this round         after, private copy
persona package tests             65 passed                 67 passed
brain unit tests                  1003 passed               1056 passed
$ python3 evals/run.py --validate                           -> RESULT: PASS
$ python3 evals/run.py --selftest                           -> RESULT: PASS
```

New tests against the code before this round: brain 30 of 55 fail (25 guards pass); persona 2 of 2 fail.
No character text changed: live and bundle A prompt 7663 characters, sha256 77e54076b77347ce...; bundle C
unchanged (7170 characters, cf7e2a27538e6e6b...).

## Round 4, fix round 4, after the fourth software check (2026-12-05)

The stop reflex redesigned (rules R1 to R6, `evals/round4/STOP_DESIGN.md`) and findings W4.1 to W4.9 of
`evals/round4/SOFTWARE-verdicts-4.md`; what was done for each: `evals/round4/SOFTWARE.md`, sections "Step 2"
and "After verification, round 4". Paid model spend: USD 0.00.

```
                                  before this round         after, private copy
persona package tests             67 passed                 75 passed
brain unit tests                  1056 passed               1131 passed
$ python3 evals/run.py --validate                           -> RESULT: PASS
$ python3 evals/run.py --selftest                           -> RESULT: PASS
```

New tests against the code before this round: brain 67 of 76 fail (9 guards pass); persona 8 of 8 fail.
Character texts changed: the stop passage of the live character and bundle A (two sentences), the [state]
note in every composed prompt, and the home-control "Offline:" line (live, A and C). Live and bundle A
prompt: 7470 characters, sha256 c0ebbcce18cd1d90...; bundle C: 7435 characters, sha256 b6956a0c4eb6eeba...

## Round 4, fix round 5, after the fifth software check (2026-12-05)

Findings W5.1 to W5.8 of `evals/round4/SOFTWARE-verdicts-5.md`; what was done for each:
`evals/round4/SOFTWARE.md`, section "After verification, round 5". Paid model spend: USD 0.00.

```
                                  before this round         after, private copy
persona package tests             75 passed                 79 passed
brain unit tests                  1131 passed               1168 passed
```

New tests against the code before this round: brain 27 of 37 fail (10 guards pass); persona 4 of 4 fail.
No character file changed. The [state] note in every composed prompt gained one sentence ("in hands yes"), so
every prompt changed: live and bundle A 7519 characters, sha256 05ff800427c91cf5...; bundle C 7484
characters, sha256 13509c8d299c1ea8...

## Round 4, fix round 6, after the sixth software check (2026-12-05)

Findings W6.1 to W6.6 of `evals/round4/SOFTWARE-verdicts-6.md`; what was done for each:
`evals/round4/SOFTWARE.md`, section "After verification, round 6" (one gate for every movement command). Paid
model spend: USD 0.00.

```
                                  before this round         after, private copy
persona package tests             79 passed                 80 passed
brain unit tests                  1168 passed               1195 passed
```

New tests against the code before this round: brain 24 of 27 fail (3 guards pass); persona 1 of 1 fails.
No character file changed and no composed prompt changed: live and bundle A 7519 characters, sha256
05ff800427c91cf5...; bundle C 7484 characters, sha256 13509c8d299c1ea8...

## Round 4, fix round 7, after the seventh software check (2026-12-15)

Findings W7.1 to W7.8 of `evals/round4/SOFTWARE-verdicts-7.md`; what was done for each:
`evals/round4/SOFTWARE.md`, section "After verification, round 7" (the gate asks again inside the link; no sit is
exempt; the evaluation holds only a robot that is really moving). Paid model spend: USD 0.00.

```
                                  before this round         after, private copy
persona package tests             80 passed                 84 passed
brain unit tests                  1195 passed               1212 passed
```

New tests against the code before this round: brain 15 of 17 fail (2 guards pass; one of them fails when the turn
value is taken out of the model's tool calls); persona 4 of 4 fail. Four older persona tests and one older brain
test were changed because the rule changed on purpose (listed in SOFTWARE.md). No character file changed and no
composed prompt changed: live and bundle A 7519 characters, sha256 05ff800427c91cf5...; bundle C 7484
characters, sha256 13509c8d299c1ea8...

## Round 4, fix round 8, after the eighth software check (2026-12-15)

Findings W8.1 to W8.6 of `evals/round4/SOFTWARE-verdicts-8.md`; what was done for each:
`evals/round4/SOFTWARE.md`, section "After verification, round 8" (the hold's HALT no longer waits for the link; a
listed stop word sends STOP first; the evaluation's barge-in and `body_active: false` follow the product). Paid model
spend: USD 0.00.

```
                                  before this round         after, private copy
persona package tests             84 passed                 87 passed
brain unit tests                  1212 passed               1223 passed
```

New tests against the code before this round: brain 11 of 11 fail; persona 3 of 3 fail. One older brain test was
changed because the order changed on purpose (the stop now comes before the hold). No character file changed and no
composed prompt changed: live and bundle A 7519 characters, sha256 05ff800427c91cf5...; bundle C 7484 characters,
sha256 13509c8d299c1ea8...

## Round 4, bundle B installed after validation (2026-12-15)

The validator installed bundle B "tuned" (second pass) as the live character (`evals/round4/VALIDATION.md`).
Changed: `system_prompt.md`, `skills/home-control/SKILL.md`. Old files: `evals/prompt_history/round4_before_install/`.
No code changed. Paid model spend for the validation runs: USD 2.18.

```
                                  before installation       after installation
persona package tests             87 passed                 86 passed, 1 failed
brain unit tests                  1223 passed               1223 passed
check_skills.py                   PASS                      PASS
```

The failing persona test is `tests/test_round4_fixes.py::test_v11_the_stop_sentence_gives_one_instruction`. Its
checks on the stop passage pass on the new prompt; only its last line fails, which requires the live
`system_prompt.md` to equal `evals/round4/bundles/A_repair/system_prompt.md`. That was true only before installation.
It was not edited (the validator may not change code); it should compare with `bundles/B_tuned` instead.
The prompt-equality test (`test_i3_the_evaluation_prompt_is_the_prompt_the_application_sends`), the tool-equality test
(`test_r4_the_evaluation_offers_exactly_the_products_tools`) and the state-line equality test pass.

Composed product prompt: live and bundle B 7753 characters, sha256 81abfe1ee58a6f47494ce01dfb9a58ad8effd41c9b4375e3b60360d94135b3f1;
bundle A 7519 characters, sha256 05ff800427c91cf5...; bundle C 7484 characters, sha256 13509c8d299c1ea8...

## Round 4: unseen set r9 measured (2026-12-16)

The measurer changed nothing in the character, the code or the scenarios.

```
freeze check (run_r9.py --check)       2 files OK, no harness drift
live prompt == bundle B prompt         yes: 7753 characters, sha256 81abfe1ee58a...35b3f1
model runs                             B 2 trials, A 2 trials, C 1 trial, 121 scenarios each; 0 harness faults
headline (strict)                      B 126/242 (52.1 %, 45.8-58.3); A 129/242; C 55/121
hand grading                           23 of 26 agree with the judge
spend                                  USD 8.67 of 10.00
persona package tests                  86 passed, 1 failed (test_v11_the_stop_sentence_gives_one_instruction,
                                       which still pins the live prompt to bundle A; unchanged since installation)
brain unit tests                       1223 passed
```

Method note: the robot ran with `--no-judge`. The same 3-vote judge was then called only on trials whose program
checks all passed (`evals/results/r9/analysis/judge_pending.py`). The pass rule is unchanged, because a trial that
fails a program check cannot pass. Proofs for the 8 broken scenarios and the product findings are in
`evals/heldout_r9/REPORT.md`.

## Revision C install copy (2026-12-16, not installed)

Update 2026-12-18: installed by the landing; revision C is official (`design/rev-c/ADOPTION.md`).

Run in a private copy of the repository with revision C's design, protocol, firmware and brain bundles applied
(`design/rev-c/apply/`), then this package's changes. No model was called (USD 0.00); nothing ran on hardware.

```
validate_expressions.py                spec states 18; frames 67; speed segments 112; highest speed 0.92 of its cap; RESULT: PASS
check_skills.py                        skills/ PASS, skills_pending/ PASS
python3 -m pytest -q tests             99 passed, 0 failed, 0 skipped (124 s)
  before this package's work           87 tests: 4 failed, 83 passed (r7b manifest; test_v11 pinned to bundle A, fixed by
                                       round 4 in the official tree; two harness tests on revision B confirmation words
                                       and the guest light)
mutations (24, one rule removed each)  24 caught
brain tests that read persona files    735 passed
```

The knock: a two-tap knock takes 3,977 ms on revision C's limits (2,577 ms on revision B's), so the knock state
lasts 5,400 ms (4,000 before), the same 1.4 s after the last tap as before. Details, every changed line and the
reasons: `design/rev-c/apply/persona/REPORT.md`.
