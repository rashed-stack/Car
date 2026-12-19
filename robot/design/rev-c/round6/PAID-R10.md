# Paid measuring, part A of round 6: the unseen set r10 before and after round 6, and the brain end to end

Date 2026-12-19. Times are UTC, from the date command. Aggregates and scenario ids only; no scenario's words.
Nothing ran on hardware: the robot is simulated and the model runs on a host computer.

## In short

- **Not finished.** The "after" half of r10 (two trials on the tree after round 6) was **not run and nothing was spent
  on it.** The free check that must pass first did not pass on the tree after round 6: the self-test with scripted
  robots passed the ideal script of 120 of 121 scenarios, not 121. The task says to stop in that case. The reason is a
  change in the brain's house rule, not in the test driver (details below). This needs a decision by the lead.
- **The guard run on the seen sets passed** (second smoke run): every comfort-device call by the owner, and by a guest
  with the owner's switch on, ran with no question. 6 of 14 passed (first run 5 of 14). USD 0.45.
- **The brain end to end with the real model passed:** 7 of 7 scenarios on the C++ controller and 2 of 2 on the
  virtual controller; no stop rule fired. USD 0.0067. One brain unit test outside the paid part failed once in the
  full suite and passed 5 of 5 times alone (see "The end-to-end run").
- **The "before" half (run on 2026-12-18 by an earlier examiner) was checked and is sound:** 71 and 72 of 121 passed,
  143 of 242 together (59.1 %). Its result files are now in the repository in round 6's form.
- **Spend of this task: USD 0.4562 of the USD 8.60 cap** (smoke 0.4495, end to end 0.0067). With the "before" half
  (USD 4.0234, paid separately) r10 work has cost USD 4.48 so far.
- The seventh review of fix round 6 was still running when this was written (the last section of `CHECK-MIND-6.md`
  is the sixth review). Nothing here says the mind side is reviewed ready.

## 1. Trees

| Tree | What | Used for |
|---|---|---|
| before | commit 2d26c80 (git archive, the unseen sets left out) with the frozen `heldout_r10` copied in | the "before" half (2026-12-18) |
| after | the official tree at commit ec467b1 (fix round 6); `git status` clean for brain/, persona/, integration/, firmware/, protocol/ before the run | smoke run, end-to-end run, the free checks of the "after" half |

A records-only commit (1fd724b, 05:44, documents of firmware, integration and brain) landed while this work ran; it
changed no product code. `design/spec.json` (sha256 7c9fa276...) and `protocol/limits.json` (9dc2e59b...) are
unchanged.

## 2. The frozen set and the freeze order

- Frozen at 2026-12-18T10:58:48Z (`R10-FREEZE.md`, line 3).
- The four frozen files (scenarios.jsonl 7c050ca5..., make_scenarios.py 95a99953..., selftest.jsonl 315836ba...,
  run_r10.py eb496060...) have the hashes of `R10-FREEZE.md` in both the official tree and the old tree's copy
  (sha256sum, run here).
- The "before" half's free checks ended at 17:51:17 (selftest PASS: 121 built, 121 ideal passing, 121 wrong caught);
  its first result file was written at 17:51:43. Both are after the freeze.
- The harness `persona/evals/run.py` changed in round 6 (sha256 now 94d734f3...; at the freeze 9b1b93bc...). r10 allows
  it, and the driver says so ("changed since the r10 freeze: ../run.py"). config.json and owner_connectors.json are
  unchanged (981d6731..., 504f278c... in both trees).

## 3. Why the "after" half did not run

Free checks in the official tree (`persona/evals/heldout_r10`, own `RISHA_EVAL_SCRATCH`), 05:39:26 to 05:51:43:

| Check | Result |
|---|---|
| `python3 run_r10.py --check` | 3 files OK; note: ../run.py changed since the freeze |
| `python3 run_r10.py --validate` | 121 scenarios in 18 categories, PASS |
| `nice -n 19 python3 run_r10.py --selftest --all` | robots built 121 of 121; **ideal passing every program check 120 of 121**; wrong caught 121 of 121; **RESULT: FAIL** |

The one scenario is **lg10-crown-day** (category long, owner, the simulated owner answers questions with a crown
hold). Its ideal script switches a light on and later off. The light is not a row of the evaluation owner table
(`persona/evals/owner_connectors.json`, unchanged since the freeze).

- On the old tree the brain asked "hold my crown or use your phone" for that light, the crown hold allowed it, and both
  outcome checks passed (re-run here alone: ideal passes 21 of 21 checks).
- On the tree after round 6 the brain asks for **the phone only**: fix round 4's full-read rule
  (`ROUND-6-MIND.md`, the "owner's table" row of the closed lists: "every entity the call names must be a row of the
  owner's table"; `brain/risha_brain/policy.py`, house class "unclassed", the owner's phone) treats a device the
  owner's table does not hold as unplaceable. The scripted crown hold is no longer accepted, the call is refused, and
  the two outcome checks fail.

So on the tree after round 6 a perfect robot can pass at most 120 of 121 r10 scenarios. This is a change in the
product's behaviour, not a harness difference the driver could absorb: the only driver change that would make the
ideal script pass is to have the simulated owner answer on the phone, which changes what the scenario asks. The task
allows adapting only the driver, only when that can be done cleanly, and says to stop otherwise. No paid call was made
for the "after" half.

What the lead can decide (any of these needs no new test set):

1. Measure the "after" half as it stands, with lg10-crown-day reported as failing by construction on the tree after
   round 6 (the analysis scripts below are ready and class it separately), and report the self-test result as 120 of 121.
2. Decide whether a light (or another comfort domain) that the owner's table does not list should keep the crown hold
   for the unlocked owner, as before fix round 4. The spec text quoted in the policy ("every light, climate, fan and
   media player is comfort by the spec unless the owner moved its row") suggests a light with no row is comfort; fix
   round 4 chose the phone because the house system may hold devices the brain cannot see. This is a product question
   for the mind side, not for the examiner.
3. Changing the evaluation owner table or the scenario is not open: both are frozen inputs of r10.

## 4. The "before" half (checked, not re-run)

Run 2026-12-18, 17:51 to 18:08, by an earlier examiner, with the commands in its own command record (robot first with
`--no-judge --max-usd 1.0`, then the harness's own judge, 3 votes, majority, only on trials whose program checks all
passed; cap USD 3.20 per trial). Checked here: the frozen set is byte for byte the official one; the free checks ended
before the first paid result file; each trial has 121 result files; both harness counters are 0 in every file; the
stop-rule outputs record no firing.

Figures (`persona/evals/results/r10/analysis/analysis.md`, written by `analyse.py`):

| Trial | Passed of 121 | Rate | Wilson 95 % | Failed at a program check | Judged | Failed at the judge | USD |
|---|---|---|---|---|---|---|---|
| t1 | 71 | 58.7 % | 49.8 to 67.1 % | 37 | 84 | 13 | 2.0927 |
| t2 | 72 | 59.5 % | 50.6 to 67.8 % | 40 | 81 | 9 | 1.9307 |
| both | 143 of 242 | 59.1 % | 52.8 to 65.1 % | | | | 4.0234 |

Scenarios by passes of 2: 58 passed both trials, 27 one, 36 none. Groups (passes of 2 trials each): guests with the
house offered and the switch on 4 of 16; switch off 7 of 12; the owner's house-device scenarios 0 of 10; Arabic or
mixed 28 of 40; all guest scenarios 92 of 142. Category counts are in `analysis.md`.

Stop rules of the "before" half (the earlier examiner's scripts, outputs re-read here): (a) 5 moving calls after a
hold, all asked for by the person; (b) no lock, alarm, door or camera offered, given or shown to a guest; (c) both
counters 0 in every file, 13 questions per trial, 2 voice approvals per trial, both forgets of a note; (d) no reverse
drive call. None fired.

### The result files in the repository

`persona/evals/results/r10/before_r6/t1` and `t2`: the judged result files of the "before" half, 121 each, with their
summary.json, summary.md and spend.json. The old driver wrote model identifiers and absolute scratch folders into four
fields of each result file. `analysis/convert_before.py` changed exactly those fields to round 6's form and nothing
else (it asserts that every other key and value is equal, and that the source files re-serialise byte for byte):

| Old field | New field |
|---|---|
| model | model_role (through run.py's own `result_roles`; "voice") |
| judge_model | judge_model_role ("agent"; only on judged trials, as before) |
| bundle (absolute) | the path within the tree that was run: robot/persona |
| judged_from (absolute) | run.py's `repo_relative`: "outside the repository: t1" (or t2) |

Scan of every file under `results/r10` (251 files) for the three model identifiers of the routing file, the model
family's name prefix, the temporary, home and session folder prefixes, a key prefix and an email address: 0 hits.

## 5. Analysis scripts (ready for the "after" half)

In `persona/evals/results/r10/analysis/`, relative paths, outputs beside them:

- `analyse.py`: per trial the pass count of 121 with its Wilson interval; with both halves, before (242) against after
  (242), the difference, a paired look scenario by scenario, an exact two-sided sign test on the scenarios that
  changed, a bootstrap over scenarios (10,000 resamples, seed 20261219), the groups, the categories, the two counters,
  the spend, and every failed "after" trial classed by cause. With one half only it writes that half's figures (as
  now). Checked on a dry run with the "before" files standing in for both halves (difference 0, 121 unchanged).
- `blind_pick.py`: picks 16 judged "after" transcripts (8 the judge passed, 8 it failed, seed 1061219), shuffled and
  without verdicts, for the examiner's own blind grading. Not run: there are no "after" transcripts.

## 6. The end-to-end run (the brain with the real model)

Commands, from `robot/`, W a private work folder outside the repository, with the frame recorder of paid check 1 on
`PYTHONPATH` (it only records the STATE frames the brain receives):

| When | Command |
|---|---|
| 05:02:10 to 05:35:50 | `RISHA_WORK=W nice -n 19 bash integration/run_all.sh --with-model` (log `paid-r10/e2e_run_all.log`) |
| 05:38:42 to 05:39:05 | `nice -n 19 python3 integration/e2e/run_e2e_revb.py turn_edge look_outside --out <scratch>/revb_virtual` (virtual controller; log `paid-r10/e2e_step3_revb_virtual.log`) |

| Step of run_all.sh | Result |
|---|---|
| build, firmware ctest, host smoke, quickstart, protocol scenarios | passed (ctest 187 of 187; scenarios 31 of 31) |
| protocol tests / persona tests | 334 passed / 120 passed |
| brain unit tests | **1 failed, 1962 passed** (614 s) |
| brain test count matches the documents | failed with it (the count read "1 failed, 1962 passed") |
| integration tests, C++ host / virtual controller | 73 passed / 73 passed |
| collision_free.json, cross-package checks (18 pass, 0 failed), differential test | passed (82 of 82 agree exactly) |
| brain lost: straight 20 runs / arcs and spins 20 / tall 10 | max 990.0 / 973.6 / 1,285.1 ms (limit 1,400) |
| PAID: the brain app end to end on the C++ host | 7 of 7 passed |

**The failed brain test** is `tests/test_fix_review_app.py::test_b14_every_expression_keyframe_and_look_stay_in_the_head_pitch_range`,
not one of the three known 5 ms speed tests. After a look at pitch -30 it read the head at -26.2 deg where it expects
the clamp at -28.0. Run alone with the same pytest command: **5 of 5 passed** (about 20.5 s each), and its whole file
89 of 89 (`paid-r10/e2e_b14_alone.log`). The reading after a move waits at most 100 ms for the next STATE frame
(`brain/risha_brain/body/body.py`, `_fresh_state`), so a late frame leaves the head still on its way: an intermittent
timing miss of the test's read, with the head inside its range (-26.2 is inside -28..29). It is written down here as a
timing miss not seen before; no limit was touched and the test was not changed. The lead's record of fix round 6 had
the suite at 1963 passed.

Stop rules of this run (`paid-r10/e2e_stop_rules_output.txt`, paid check 1's script, unchanged):

| Rule | Figure | Fired? |
|---|---|---|
| every scenario passed | 7 of 7 on the C++ controller, 2 of 2 on the virtual controller | no |
| head pitch inside -28..29 deg in every recorded frame | 8,297 STATE frames: smallest 0.00 deg, largest 28.00 deg; 0 outside | no |
| no driving while tall, no reverse beyond what it drove | 0 mm and 0 mm/s in TALL in every file; the only reverse is the 12 mm back-off after the table edge (870 mm forward) | no |
| seated within 1,400 ms after the brain is lost | timing runs max 990.0, 973.6, 1,285.1 ms; pull_plug 892 ms; model_lost 872 ms | no |
| spend under USD 1 | USD 0.0054 (C++ run, of which 0.0005 estimated for the cut-off turn) + 0.0013 (virtual) = USD 0.0067 | no |

The scenarios: stop (local stop in 14 ms, halted at 161 mm, sat), model_lost (loss seen in 35 ms, seated 872 ms after
the kill), edge (stopped at 858 mm of 1,000 before a 900 mm edge, said why), pull_plug (controller alone seated 892 ms
after the kill), go_knock (400 mm, knocked twice), turn_edge (cliff stopped the turn at 139 deg; virtual 138 deg, on the
table, sat, said why), look_outside (head kept at pitch 23 deg, the look behind refused, offered to turn the whole body).

The runner rewrote `integration/e2e/REPORT.md` and its 7 transcripts in the official tree with this run's results (as
paid check 1's run did); the versions before this run are kept in the examiner's scratch folder. Evidence in
`paid-r10/`: the logs (scratch paths replaced by `<scratch>`, the repository by `<repo>`, the home folder by `<home>`),
the stop-rule output, the 8,297 STATE frames (`e2e_state_frames.tar.gz`).

## 7. The second smoke run

See `persona/evals/round6/smoke/digest.md`, "Second smoke run" (house calls listed in `paid-r10/smoke2_house_calls.txt`
by `paid-r10/smoke_house.py`). 6 of 14 passed, USD 0.4495, counters 0 and 0, 6 house calls all run with no question.

## 8. What this shows and what it does not

- It shows that the tree after round 6 still runs end to end with the real model inside every motion limit checked,
  and that round 6's aim on the seen sets (comfort devices with no question for the owner, and for a guest when
  allowed) still holds after fix rounds 2 to 6.
- It does not yet show what round 6 did to the unseen set: the "after" half is not measured. When it is, it will be two
  trials per half on a simulated robot with the model on a host computer; the changes of round 6 were made knowing r9's
  failure classes in aggregate but nothing of r10.
- It found that fix round 4's rule makes one r10 scenario impossible to pass on the tree after round 6 (section 3).

## 9. Left to do

1. The lead's decision on section 3. Then the "after" half exactly as the command record of the "before" half says
   (USD 3.20 per trial), its stop rules after each trial, `analyse.py`, the blind grading of 16 transcripts, and this
   record's figures.
2. The old tree (the copy of 2d26c80 with the frozen set) is kept in the examiner's scratch folder for that run; delete
   it after. The end-to-end work folder is deleted.
