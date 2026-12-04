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
