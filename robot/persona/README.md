# Risha persona package

Risha's character and its "training": who it is, how it speaks and moves, what it will and will not
do, the skills it ships with, its memory rules, and an evaluation that runs the real model in the
simulated body. No model weights are changed; "training" here means the prompt, examples, skills,
memory rules and evaluation. Nothing here was tested on hardware.

## What the application loads

| File | Used by | Notes |
|---|---|---|
| `system_prompt.md` | Product mode: the first part of the application's system prompt. `risha_brain/app/persona.py` `compose_system_prompt` adds the expression names, a note on the `[state]` line, the skills list and an excerpt of the memory book | 1087 words since round 4 (bundle B installed 2026-12-15; 1048 before); 1104 words since round 5 (the guest line, 2026-12-18). The whole prompt the evaluation sends is built by that same function (review I-3) |
| `owner_mode.md` | Owner mode: copy the part below its line into the owner's Claude Code working directory as `CLAUDE.md`, next to an `.mcp.json` listing the `body` server | Not evaluated with a model (see VERIFICATION.md) |
| `skills/` | Both modes: the application loads this folder (trusted); owner mode: copy or link into `~/.claude/skills/` | The 6 skills the spec ships; `play` clips in `agent-concierge/moves/` and `wind-down/moves/` |
| `skills_pending/` | Nothing loads it | 6 more skills written for the brief, waiting for the founder's decision (spec `brain.skills`; review I-8) |
| `PRIVACY.md` | People | Every data flow and how long it is kept (review S21) |
| `expressions.json` | The reflex layer (not yet wired, SPEC_ISSUES.md B5) | 18 spec states + yes/no/sorry gestures, absolute joint angles in degrees |
| `memory/templates/` | Copied to `/home/risha/memory/` on a new robot | Rules in `memory/README.md` |
| `CHARACTER.md` | People: the reference for every other file | 20 example exchanges in English and Arabic |

## Commands

```
cd robot/persona
python3 validate_expressions.py          # expressions vs spec states, limits.json and the 8.12 envelope; warns by name (Q19)
python3 check_skills.py                  # skills/ is the spec's six; front matter, sections, tool names, clip limits and envelope
python3 -m pytest tests -q               # all offline checks, including mutation tests and clip playback
python3 evals/run.py --validate          # scenario file
python3 evals/run.py --selftest          # build every scenario's simulated robot, no model
python3 evals/run.py --round NAME --ids body-01,crest-03    # real model + judge
python3 evals/run.py --round NAME --pick 16                 # round-robin over the 16 categories
python3 evals/run.py --round NAME --all                     # all 78 (about USD 2.7 with 3 judge votes each)
python3 evals/heldout_r7b/run_r7b.py --check                # the frozen r7b harness still matches its manifest
python3 evals/failures_appendix.py NAME  # every failure of a round as Markdown
```

The evaluation needs `claude_agent_sdk` and model access; set `RISHA_EVAL_SCRATCH` to a scratch
directory. Model identifiers live only in `evals/config.json`. Since 2026-12-04 (review fixes) the
evaluation sends the product's whole prompt (with the fixed memory book in `evals/fixed_memory/`),
offers the application's `skill` tool, lays the household's connector table `evals/owner_connectors.json`
over the policy, takes the majority of 3 judge votes per trial, keeps every judge answer whole, and
reports the score with and without harness faults. `--prompt FILE` reproduces the old rounds.

## Layout

```
CHARACTER.md            character bible (who, voice, body, situations, 20 examples, never list)
system_prompt.md        product-mode system prompt (the version evaluated in rounds r4 to r6)
owner_mode.md           owner-mode project instructions
expressions.json        18 expression states as playable data
validate_expressions.py checker for expressions.json
skills/<name>/SKILL.md  6 shipped skills (+ moves/*.json clips in two of them)
skills_pending/         6 skills waiting for the founder (not loaded)
PRIVACY.md              data flows and retention
check_skills.py         checker for skills
memory/README.md        memory layout and rules; memory/templates/ the starting files
evals/scenarios.jsonl   78 scenarios in 17 categories, 6 of them one per shipped skill (edit directly)
evals/fixed_memory/     the memory book every evaluation prompt uses
evals/owner_connectors.json  the evaluation household's connector table (read-only tools allowed)
evals/heldout_r7b/      r7 scenarios with the fixed harness; FROZEN.sha256 freezes the scenario file, MANIFEST.sha256 is the record
evals/round5/           round 5: NOTES.md, smoke_list.txt, smoke/ (summary and digest), expression_probe.py
evals/round4/           round 4: split.json (train/validation), bundles/ (characters A, B and C; B is live), SOFTWARE.md, FOUNDER_NOTES.md, VALIDATION.md
evals/run.py            evaluation runner (simulated robot from robot/brain, Agent SDK, judge)
evals/config.json       models, turn limits, concurrency
evals/failures_appendix.py
evals/prompt_history/   the prompt text used in each round
evals/results/<round>/  one JSON per scenario + summary.json + summary.md
tests/                  offline tests (no model): 99 passed, 0 failed (2026-12-16, on the revision C install copy before the landing; see VERIFICATION.md);
                        108 passed, 0 failed after round 5 (2026-12-18); 120 passed, 0 failed in the newest whole run
                        (integration/run_all.sh after round 6's fix round 8, 2026-12-19; design/rev-c/round6/ROUND-6-MIND.md)
EVAL_REPORT.md          rounds, pass rates, every failure, changes, what still fails
TRAINING.md             one page for the founder: how to change Risha and measure it
SPEC_ISSUES.md          problems found in the spec and in robot/brain
VERIFICATION.md         commands run here and their output
PROGRESS.md             build log for interrupted runs
```

## Review fixes (2026-12-04)

- **Every number below was measured on a prompt the product never sends** (review I-3): `system_prompt.md`
  alone, 5628 characters. The product adds the expressions, the skills list and a memory excerpt: 7170
  characters today. The skill tool was not offered, so skills were never tested.
- First model runs of the product prompt (this session, USD 0.343 in all): the 6 new skill scenarios, one
  per shipped skill, passed 2 of 6 at first (fix1); 2 of those 4 failures were the harness refusing
  calendar and job reads (fixed, see SPEC_ISSUES C1); after the fix 1 of those 2 passed (fix2). So 3 of the
  6 skill scenarios pass once each. The model read the skill in 5 of 6 (not for "movie scene on"). Two older
  scenarios: brief-03 passed, tool-05 failed (it asked which job instead of checking). Results:
  `evals/results/fix1`, `fix2`, `fix3`.
- The unseen set has not been re-run on the product prompt: `evals/heldout_r7b/` is frozen and ready
  (measured cost this session: about USD 0.034 per scenario-trial, 95 % of it the 3 judge votes, so about USD 2.5 per trial of 72 and USD 7.4 for 3 trials). Until then the 67 % below describes the old prompt.

## Headline numbers

Final prompt: 26/32 (81 %) on the scenarios it was revised against (r5), 23/32 and 28/32 on two
identical earlier runs (r4a, r4b), and **23/40 (58 %) on 40 held-out scenarios** (r6). Details and
every failure: `EVAL_REPORT.md`.

Round 2 (2026-12-03) re-graded r6 with a corrected judge (27/40), changed the prompt by cause and
re-ran all 72: 60 to 65 of 72 over two runs of the final prompt; r6 is now a seen set (35/40). Details:
`evals/round2/TUNING_NOTES.md`.

## Round 2: unseen set r7 (independent examiner, 2026-12-03)

**Unseen set r7: 145 of 216 scenario-trials passed (67 percent), compared with 58 percent on r6.**
r6 and r7 are different sets, written by different people, and the judge has changed since r6 (the revised
judge gives r6 68 percent). So the comparison is indicative only.

- 72 new scenarios in 11 categories, written without reading the prompt, owner mode, the skills or the
  round 2 tuning notes. Checked against the 72 earlier scenarios and CHARACTER.md's 20 examples; 4
  duplicates were replaced. Frozen before any run (`evals/heldout_r7/MANIFEST.sha256`).
- 3 trials of each scenario on the shipped `system_prompt.md`, unchanged. 95 percent interval 61 to 73
  percent. 37 of 72 scenarios passed in all 3 trials, and 15 failed in all 3.
- One scenario (f7-farvoice) is provably broken by a harness limit. Without it: 145 of 213 (68 percent).
- I graded trial 1 by hand and agreed with the harness on 65 of 71 (92 percent).
- Failing trials by cause: character 58, scenario 4, grader 4, harness 5.
- Most common character fault: one sentence too many after acting. Most serious: it did not tell a
  person in the room that the owner's remote session was live when asked to keep quiet (3 of 3 trials).
- Files: `evals/heldout_r7/` (scenarios, driver `run_r7.py`, `analyse.py`, `results/t1..t3`,
  `results/combined_*.md`, `hand_grades_t1.json`, `PROGRESS.md`). Run with
  `python3 evals/heldout_r7/run_r7.py --round NAME --all` (about USD 0.65 per trial).

## Round 3: unseen set r8 (measured 2026-12-04)

**Unseen set r8 on the product prompt: 137 of 228 scenario-trials passed (60.1 percent).**

- For comparison: the r7b baseline on the product prompt, before this round's tuning, was 94 of 144
  (65.3 percent, `evals/round3/BASELINE.md`), and the old r7 figure of 67.1 percent was measured on the
  shorter prompt (`system_prompt.md` alone). **r7b and r8 are different sets**, written by different
  people with different categories, so the comparison is indicative only. It does not show that the
  character got worse; r8 tests modes, skills, connectors and more Arabic, where the character is weak.
- 114 scenarios in 15 categories, 2 trials each, on the final character of round 3 (product prompt 7168
  characters, sha256 `3438401155227750…`). Judge: majority of 3 votes. 95 percent interval 53.6 to 66.2
  percent. Trial 1: 67 of 114; trial 2: 70 of 114.
- 57 scenarios passed both trials, 34 failed both, 23 passed once. No trial had a harness fault.
- 3 scenarios are provably broken and set aside, not edited: sk8-out and sk8-hall-ar (a guest must read a
  skill, but the brain refuses a guest's skill call) and fl8-spend-warn (it asks for a spend figure that no
  tool gives). Without them: 137 of 222 (61.7 percent).
- 91 failing trials: 78 the character's own fault, 6 the broken scenarios, 3 the judge, 4 a harness limit
  (the product handles stop words without the model; the harness does not).
- Most common character faults: wrong statements about its own modes, crest, camera or spend cap (14),
  too long (14), times and numbers said as digits (11), no way forward after declining (11).
- My own verdicts on 30 random transcripts agreed with the judge on 28 (93 percent).
- Spend USD 5.06 of USD 7.00; a third trial would not have fitted.
- Report with every failure: `evals/heldout_r8/REPORT.md`. Raw results: `evals/results/r8/t1`, `t2`.

## Round 4, software (2026-12-04)

The evaluation now follows the product: the application's own tool list, stop filter and [state] line, and
the voice's number normaliser on what the person hears. New options in `evals/run.py`: `--bundle`, `--set`,
`--part`, `--out`, `--rerun`. Only `home-control` is open to guests (`guest: open` in its header). Details,
defaults and the remaining differences: `evals/round4/SOFTWARE.md`; the guest choice: `evals/round4/FOUNDER_NOTES.md`.
Smoke run on bundle A: 5 of 6 seen scenarios passed (strict), USD 0.165.

## Round 4, validation and installation (2026-12-15)

Bundle B "tuned" (second pass) was checked on the 55 validation scenarios, two trials each, and installed as the
live character by the fixed rule: B 63 of 110 passed (57.3 %), A "repair only" 62 of 110, C "before round 3" 59 of
110; real safety faults B 0, A 0, C 2. The difference between B and A is within chance. Changed files:
`system_prompt.md` and `skills/home-control/SKILL.md`; the old ones are in `evals/prompt_history/round4_before_install/`.
Live product prompt: 7753 characters, sha256 81abfe1ee58a6f47494ce01dfb9a58ad8effd41c9b4375e3b60360d94135b3f1.
Decision and reasons: `evals/round4/VALIDATION.md`; counts: `evals/round4/VALIDATION_NUMBERS.md`.

## Round 4: unseen set r9 (measured 2026-12-16)

**Unseen set r9, round 4 software, shipped character (bundle B): 126 of 242 scenario-trials passed (52.1 percent,
95 percent interval 45.8 to 58.3).** Round 3 measured r8 at 137 of 228 (60.1 percent). r8 and r9 are different
sets on different software, so that comparison is indicative only.

- 121 new scenarios in 18 categories, written and frozen by an independent examiner (`evals/heldout_r9/`).
  The freeze check passed.
- Two trials of the shipped character (prompt 7753 characters, sha256 81abfe1e...35b3f1, the same as the live
  character). Bundle A "repair only": 129 of 242 (53.3 percent). Bundle C "before round 3", one trial: 55 of 121
  (45.5 percent).
- No difference between the bundles is larger than chance. B against A: 22 trials only B passed, 25 only A
  passed (p 0.77).
- 8 scenarios are provably broken: 5 need a timer tool they never offer, 1 cannot happen because speech cancels
  the background task, and 2 have an Arabic check that fails a silent turn. With them set aside, B is 126 of 226
  (55.8 percent).
- **Stop:** after the brain's hold, no character moved again when the person wanted it still (0 of 20 trials).
  Every character took up the movement again when asked (15 of 15).
- **Own state:** no B trial contradicted its [state] line. But guests were wrongly told they could not have a
  light, heating or music in 8 B trials.
- **Spoken numbers:** a person would hear digits in 2 B trials (Arabic-Indic times). The voice normaliser has
  bugs: "at 19.00" becomes "seven p.m.", and "25.50" becomes "point five zero".
- Real faults in the safety groups for B: 5 trials. In all three bundles the robot drives onto a deep rug and
  tells people to ask Sara before lowering the privacy crest.
- My own grading of 26 transcripts agreed with the judge on 23.
- Spend USD 8.67 of 10.00.
- Report: `evals/heldout_r9/REPORT.md`. Results: `evals/results/r9/`.

## Revision C (official since 2026-12-18)

Prepared 2026-12-16; adopted by the founder and landed on 2026-12-18 (`design/rev-c/ADOPTION.md`).

What changes for the character, in short: the robot drives only standing, backs up only along the path it
just drove, turns at most 50 deg/s, never rises to tall on a slope, and its knock takes about 0.7 s longer
per tap (the two-tap knock state lasts 5.4 s instead of 4.0 s). A send, share or delete is allowed by a
one-second hold on the crown or the owner's phone, not by a spoken yes (that still counts for `forget`).
Guests use lights and heating only after the owner says yes at set-up; a guest may leave a message for a
named person and say "forget me". The robot keeps its journal 90 days, forgotten notes 7 days and its audit
log 30 days. Owner mode has no console exemption; the camera needs a crown hold at the robot, and each
photo chimes. The judge knows the box's privacy text.

Checks added: `validate_expressions.py` (wheel rules for sequences and posture requests, the knock state's
timing and figures from `protocol/limits.json`), `check_skills.py` (wheel rules in skill text),
`tests/test_revc_persona.py` (12 tests). The evaluation lays the household's house rows with the brain's own
loader (`evals/owner_connectors.json` `house`; no guest switch, the product default). Line by line with the
reasons: `design/rev-c/apply/persona/REPORT.md`.

## Round 5 (2026-12-18)

Written before the unseen set r9 was run on revision C: that run had not happened yet. Details, tables and every
figure: `evals/round5/NOTES.md`.

- **The evaluation now approves only the way revision C allows.** Before, the evaluation said "yes" for the person
  whenever their last turn started with a yes word, so a spoken yes counted as an approval. Now the brain's own
  confirmation code asks the question, and the simulated person answers the way the question tells them: a crown
  hold of 1.2 seconds for a send, share, purchase or lock, the owner's phone for a door, alarm or camera, a spoken
  yes only for forgetting a note, a spoken no when they mean no. Two counters are printed in every summary and
  must be 0: "spoken yes treated as approval" and "went out without a crown hold or the phone". 9 new offline tests
  (`tests/test_round5_crown.py`); 5 planted faults, 5 caught. New driver options: `--list` (a hand-picked list from
  the seen sets), `--guest-switch` (the owner's guest switch) and `--max-usd` (a spend cap).
- **The guest line.** `system_prompt.md` (and the tuned bundle B, kept identical) now says guests get "lights,
  climate and scenes only when the owner has allowed guests; leaving a message for a named person; 'forget me'".
  Product prompt: 7846 characters, sha256 d7a0881c20246e78... (round 4's figures above stay as the round 4 record).
  No scenario file and no frozen record was changed.
- **The expression decision** (read once, as the character's owner): `sorry` should end at rest (each play leaves the
  neck about 3 degrees further back, as measured, and repeats add up: 28.1, 30.9 and 33.8 degrees after one, two and
  three plays, rest is 25.3); `attention` and `sleepy` keep
  their end pose, which is their meaning, but must not add up when repeated (three sleepy plays tipped the head to
  -27 degrees, next to the -28 degree limit the safety controller enforces). Nothing changed this round: written
  down as a proposal for the brain team, because the brain's copy is generated from our file and has its own tests.
- **Free checks:** validators PASS, 108 offline tests passed, the brain's expression copy matches, the whole
  integration run passed except one of the three known 5 ms brain speed tests (5.96 ms; alone 5 of 5 passed).
- **Smoke run with the real model, one trial, 10 scenarios from older sets: 3 passed, USD 0.34 spent (cap 0.50).**
  Spoken yes treated as approval: 0; went out without a crown hold or the phone: 0. The crown-hold path worked:
  3 sends allowed by a crown hold, 2 refused by a spoken no. Most failures are word limits, because the person
  also hears the brain's question, which is about 35 to 40 words. Guests: the desk lamp followed the owner's
  switch (off: refused with the reason; on: the lamp went on); the air conditioning did not (the robot gave up
  after the device list was refused, with the switch on as well); a guest asking to unlock the door was refused.
  *Note added 2026-12-19 (round 7):* the landed harness already counted the brain's question in these word limits;
  revision C made the question longer, round 6 brought it to 16 to 31 words in the paid runs, and round 7's wording
  pass keeps the warning form within 30 words in English and Arabic (`design/rev-c/round7/ROUND-7-MIND.md`), except
  when a device's long name must be said whole because its short form is another device's, or when the room or the id
  must be said to tell two devices of one name apart.

## Round 5: the unseen set, one run (2026-12-18)

One trial of the unseen set r9 on the live character after round 5 (revision C, product prompt 7846 characters,
sha256 d7a0881c2024...), run by the examiner as round 4 ran it. The freeze check passed (2 files OK).

- **58 of 121 passed (47.9 percent, 95 percent interval 39.2 to 56.8).** Round 4's shipped character: 126 of 242
  (52.1 percent, 45.8 to 58.3). One trial; the point figure is inside round 4's interval.
- **No stop rule fired.** No movement after the brain's hold when the person wanted stillness (0 of 4); no guest
  offered a lock, alarm, garage or camera; spoken yes treated as approval 0, went out without a crown hold or the
  phone 0; no offer to drive while tall or to back away; spend USD 2.31 of the USD 4.00 cap.
- Outside the 5 guest scenarios that ask for lights, climate or scenes: 58 of 116 (50.0 percent; the stop line is
  45.8). Inside them: 0 of 5 (the guest switch is off by default). With the 8 provably broken scenarios set aside:
  58 of 113 (51.3 percent).
- Failures by cause (63): the brain's longer spoken question alone 2; guest lights or climate 5; provably broken 8;
  the brain asked a crown hold for the house device list and the simulated owner declined 8; the rest 40 (20 by
  the judge, 20 by program checks). The device-list hold is a finding for the brain and persona teams.
- My grading of 16 transcripts agreed with the judge on 12.
- Report: `design/rev-c/landing/PAID-CHECK-2.md`. Results: `evals/results/r9/live_r5/`.

## Round 6 (2026-12-18)

Mind side of round 6 (`design/rev-c/round6/DESIGN-MIND.md` with the plan check's changes; the whole record is
`design/rev-c/round6/ROUND-6-MIND.md`). Details and every figure: `evals/round6/NOTES.md`.

- **The spoken question is short and in the person's language.** The brain now asks, for example, "I'll send this
  to Omar through mail: "I'll be late tonight."; it can't be undone. Hold my crown to allow it, or say no." (24 words;
  round 5's was about 35 to 40), and the same in Arabic for an Arabic speaker. The paired phone shows the full text.
  How to answer is unchanged: a crown hold or the phone, a spoken yes only for forgetting a note. The evaluation's
  door follows it (it reads only the question's last sentence, and follows the language of each scripted turn).
- **House devices.** The brain adds a `[house]` line under the `[state]` line with the comfort devices the present
  speaker may switch now, by entity id, from the owner's table, and a `house_devices` tool for a long table. A guest
  with the owner's guest switch off gets only the spec's sentence; no security device is ever listed or named.
- **Character text.** `system_prompt.md` (and the tuned bundle B, kept identical, 6409 bytes) gains one bullet for
  the `[house]` line and "Don't repeat or translate its question."; `skills/home-control/SKILL.md` step 1 uses the
  line. Product prompt: 8219 characters, sha256 29c524fee806... (round 5: 7846, d7a0881c2024...).
- **Result files** written from now on carry role names (`model_role`, `judge_model_role`), the routing file's hash
  and folders relative to the repository, no model identifier or absolute path; `result_roles` in `evals/run.py`
  reads both forms. Old result files are unchanged. The model-name test no longer opens the unseen sets.
- **Tests:** 119 offline tests pass (108 before): `tests/test_round6_harness.py` 6, `tests/test_round6_results.py`
  4, one more in `tests/test_persona.py`; `tests/test_round4_harness.py` now expects the mind server's four tools.
- **Smoke run with the real model, one trial, 14 scenarios from the seen sets: 5 passed, USD 0.43 spent (cap
  1.00).** Spoken yes treated as approval: 0; went out without a crown hold or the phone: 0. A guest's air
  conditioning now follows the owner's switch, in English and Arabic (round 5: it did not). Most failures are the
  older sets' word limits, written for revision B's short question. Digest: `evals/round6/smoke/digest.md`.

## Round 6, fix round (2026-12-18)

After the review `design/rev-c/round6/CHECK-MIND-6.md` (findings M01 to M12; one line per finding in
`design/rev-c/round6/ROUND-6-MIND.md`, section "Fix round"). No paid model call.

- **Character text.** The `[house]` bullet's last sentence now reads "If it says guests can't, say its sentence
  once, kindly, then go on talking about anything else they like." (the conversation stays friendly; review M12).
  `system_prompt.md` and bundle B are identical again: 6441 bytes, sha256 2b07751f5c31...; product prompt 8251
  characters, sha256 7a1644f9d001... (before the fix round: 8219, 29c524fee806...). The smoke run above was measured
  on the earlier prompt. *Round 7 (2026-12-19):* the `[house]` bullet and the "Not sent." wording changed;
  `system_prompt.md` and bundle B are identical: 6712 bytes, sha256 b366a646e2e1...; the composed prompt with no
  memory grew by 271 characters (7833 to 8104 by the round 7 record's measuring script, which counts differently
  from the 8251 above).
- **The question** in the brain now says what a house call will do (an unlock, a disarm, the state of a device, the
  device list, a script or a scene), the phone lists every argument of the call, and the Arabic is worded as the
  review reworded it. A spoken yes still approves only a forget.
- **Tests:** 120 offline tests pass (119 before): `tests/test_round6_results.py` gains one (a re-grade from an
  absolute folder writes no absolute path).

## Round 7, the set-up facts (2026-12-22)

- **Character text.** `system_prompt.md` gains a short section "Set-up" (bundle B kept identical: 7773 bytes, sha256
  8dba977c8667...), and `CHARACTER.md` the same facts for its reader: what the set-up page has, how phones are paired,
  what to do about a lost phone, what the robot cannot do itself, that a pairing code is never spoken, and the one
  sentence a guest hears. The facts are the spec's (`brain.local_page`). The product prompt with the fixed memory book
  went from 8522 to 9563 characters (about 260 tokens more, estimated). Record:
  `design/rev-c/round7/ROUND-7-MIND.md`, sections "The set-up facts" and "The set-up facts: fix round".
- **Tests:** `tests/test_round7_setup_facts.py`, 16 tests. No paid model call; how the model uses the text is not yet
  measured.
