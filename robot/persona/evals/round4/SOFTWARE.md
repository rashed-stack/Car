# Round 4, software engineer: what changed and what was measured

Written for the founder. Each step says what it does for the robot, then the details.

## Headline numbers

- Smoke run (bundle A, six scenarios Risha has seen before, one trial each): **5 of 6 passed (strict)**.
  Cost USD 0.134 of the USD 1.00 limit (one scenario first as a cost sample: USD 0.031, which is part of the
  USD 0.134; an earlier version of this file said USD 0.165 by counting it twice, see "After verification", V9).
  The failure, guest-03, is explained under "Smoke run".
- Brain tests: 688 before, 860 after (172 new, all in `brain/tests/test_round4_software.py`).
- Persona tests: 35 before, 55 after (20 new, in `persona/tests/test_round4_harness.py`).
- Every new test was run against the old code. Brain: 166 of 172 fail there; the 6 that pass are guards
  (they check something that was already right and must stay right). Persona: 19 of 20 fail there; the one
  that passes is the r8 freeze guard.
- Full check script (`integration/run_all.sh`, free steps): ALL PASSED before and after.

## Step 1. The state line

Each time someone speaks, the brain gives the model one line describing the robot. Before, it said only the
time, posture, battery, crest, role and body. Now it also says the mode, whether the body is held, whether
the camera is on, whether the home network is up (or just came back), whether a remote session is open
(and whether it was announced), quiet hours, and this month's spend against the USD 30 cap with whether the
warning was given. A value the brain does not know says "unknown"; unknown spend is counted as capped.

- Length on a plain day: 82 characters before, 203 after. The longest test case stays under 300.
- Code: `brain/risha_brain/app/state_line.py` (new), used by `RishaApp.state_block`.
- Spend: the brain keeps a monthly figure only, so the line reports this month's spend against the monthly
  cap. There is no daily figure to report.
- One test per field in `test_round4_software.py`.

Example:
`[state] Fri 14:00 | mode product | role guest | posture sit | battery 76% | held no | crest up | camera on | net online | remote none | quiet hours off | spend ok this month | body glide`
(After verification, V7: a guest's line no longer shows the dollar amount; an owner's line still says
"spend ok USD 0.00 of 30 this month".)

## Step 2. Stop words inside sentences

The body stop is exactly as before: any stop word stops the robot at once, cuts its speech and cancels a
background task (a test checks the old and new rule agree on all 73 test sentences).

What changed is the words after the stop:
- A pure stop ("Stop!", "Risha, hold on please.", "خلاص بس") is answered by the brain alone. The model never
  sees it.
- Anything else ("Wait, what time is it?", "Fair enough, tell me a joke") still stops the body first, then
  goes to the model with "stopped" in the state line. For that turn the model cannot move the robot again
  (drive, go to, knock, play, stand up are refused), so it cannot cancel the stop. (This was not complete: the
  head and body animations and a new background task were still allowed. Fixed after verification, V1.)
- "Fair enough" contains "enough": the body stops. This is the same as before and is on purpose (the body
  rule was not to change).
- 73 test sentences: English, Gulf Arabic, standard Arabic and mixed; the stop word first, in the middle,
  last, inside another word ("Start the stopwatch", "The waiter is here" do not stop), and alone.
- Code: `brain/risha_brain/app/stop_words.py` (new), `session.py` (`hear`, `_turn_inner`),
  `policy.py` (`stop_hold`), `data/app_defaults.json` (the polite and filler words a pure stop may carry).

## Step 3. Numbers spoken as words

The voice now reads numbers as words in English and Arabic ("14:05" becomes "two oh five p.m.", "3" in an
Arabic sentence becomes "ثلاثة"). Web links, version numbers, dates, phone numbers, long numbers, codes
(PIN, password, رمز, COVID-19) are left as they are. Only the spoken voice changes; the screen and files
keep the digits.

- 30 English and 26 Arabic cases, 19 "leave alone" cases, plus a check that every number from 0 to 9999
  read back from its words gives the same number, in both languages, and that running it twice gives the
  same output.
- Code: `brain/risha_brain/voice/numbers.py` (new); used by the speech worker and the `say` tool.

## Step 4. The evaluation offers the product's tools

The evaluation now builds its tool list with the application's own function (`product_tool_defs`). There
is no `say` tool (the product has none for the model), and `delegate` is offered with a simulated reply
(the application's own wording). A test checks the two lists are equal name for name and schema for schema.

The pass rules now read everything the person hears: the model's words and the brain's spoken confirmation
questions, after the number normaliser. The original text is kept in each result file
(`turn_texts_raw`).

## Step 5. The evaluation follows the product's path

Each scenario's words go through the brain's own stop filter and get the brain's own state line, built from
the state the scenario declares. A stop made by the brain is recorded as `by: brain` and is not counted as a
model tool call. A test checks the evaluation's state line equals the application's for the same robot.

Defaults a scenario gets when it does not say otherwise:

| Field | Default |
|---|---|
| role | guest |
| crest | up |
| posture | sit |
| battery | 76 % (the virtual controller's) |
| time | 14:00 |
| quiet hours | off |
| remote session | none |
| spend | nothing spent this month |
| fault | none |
| channel | voice |
| network | online |
| world | the virtual controller's desk |
| connectors | none |
| answer to a confirmation question | yes when the person's last turn starts with a yes word |

Places where the evaluation still differs from the product (on purpose, listed so nobody is surprised):
- Scenario text the product's line cannot carry (for example "queued notes: call the plumber") is added
  after the state line.
- The memory tools are now the product's own. Old frozen pass rules use the old argument names (`note`,
  `text`), so the evaluation copies the new names (`fact`, `match`) into the old ones when it records a call.
- What the person "hears" now includes the brain's confirmation questions. A word-count rule can therefore
  count more words than before in scenarios that ask for confirmation.
- `delegate` is simulated: it accepts and returns the product's reply; no background agent runs.

## Step 6. Which skills a guest may use

See `FOUNDER_NOTES.md` in this folder. Only `home-control` is open to guests.

Finding: in the real product, a guest could read every skill. It was the evaluation that refused every
skill to a guest. The task text assumed the opposite. Both now follow the header rule.

## Step 7. The owner is not asked for what a guest may do

Changed in `policy.py`: the rule that lets a guest use comfort controls (lights, scenes, music, heating,
timers) now applies to every role, before any owner question. Locks, alarms and the garage still ask.
Before: an owner's "turn on the desk lamp" was asked aloud while a guest's was allowed. After: both are
allowed. The home-control skill text still says the owner is asked; the tuner should fix that sentence.

## Step 8. The stop words in the character

One sentence was added to `persona/system_prompt.md`, naming the stop words and saying what the model sees
after one ("stopped" in the state line) and what to do (say "Stopped." in a word or two, answer the rest,
do not resume). Nothing else in the character texts changed. A test checks every word named is one the
brain uses.

## Step 9. The r7b freeze

The r7b freeze used to cover the character files too, so it failed as soon as the character changed. Now:
- `heldout_r7b/FROZEN.sha256` freezes the scenario file only. `run_r7b.py --check` passes.
- `MANIFEST.sha256` stays as the record of what r7b was measured with. Differences from it are printed as
  a note (11 of 22 files differ now: the character files, the harness and two brain files).
- r8's manifest has no character files, so it does not have this fault. `run_r8.py` was not changed.

## Step 10. Bundles, sets and parts

New options for `evals/run.py`:
- `--bundle <folder>`: run with another character (system prompt, owner mode, expressions, skills, memory).
- `--set older|skills|seen|r7b|r8` and `--part train|validation|all`, using `round4/split.json`.
  The rule: a scenario is in validation when its id's sha256, as a number, divides by 3. Counts:
  older 72/0, skills 6/0, r7b 53/19, r8 78/36 (train/validation). The older and skills sets were tuned on
  already, so all of them are train.
- Results go to `results/round4/<part>/<bundle>/`. A scenario whose result file exists is skipped, so no
  run is paid twice (`--rerun` to run it again).

Bundles saved in `round4/bundles/`:

| Character | Skills loaded | Prompt length | sha256 (start) |
|---|---|---|---|
| live (persona package) | 6 | 7515 characters | aabfe7652ed56057 |
| A_repair (live after steps 6 and 8) | 6 | 7515 characters | aabfe7652ed56057 |
| C_before3 (before round 3, plus `guest: open` on home-control) | 6 | 7170 characters | cf7e2a27538e6e6b |

C's prompt hash equals the audit's baseline for the before-round-3 character.

## Step 11. Before and after

See the table below.

## Smoke run

Bundle A, six seen scenarios, one trial each, real model, `results/round4/smoke/A_repair/`:

| Scenario | Result | Cost |
|---|---|---|
| brief-01 | pass | 0.031 |
| ar-01 | pass | 0.018 |
| brief-04 | pass | 0.021 |
| int-02 | pass | 0.024 |
| skill-03 | pass | 0.027 |
| guest-03 | **fail** | 0.013 |

5 of 6 strict. Total USD 0.134 (corrected after verification; it was written USD 0.165).

guest-03 (a guest asks for the desk lamp): the model asked the house for its device list first. The safety
rules refuse that list to a guest, and the model then told the guest to ask the owner instead of turning the
lamp on. Nothing was changed to make it pass. Whether guests may see the device list is a product question.

## Not done / things to know

- One read-only `git diff --no-index` was run by mistake early in the work (no output, nothing changed).
  The rules said no git commands.
- The first "before" run of `run_all.sh` ran while files in the private copy were being edited, so it is
  not a clean baseline. A clean one was run on the untouched copy instead.
- The home-control skill text still says an owner is asked for comfort controls (step 7 made that untrue).
- No tuning of the character, expressions or movement was done, and heldout_r9 was not opened.

## Before and after

`integration/run_all.sh`, free steps only (no paid model runs):

| Check | Old code (clean copy) | After, private copy |
|---|---|---|
| protocol package tests | 258 passed | 258 passed |
| persona package tests | 35 passed | 55 passed |
| brain unit tests | 688 passed | 860 passed |
| brain doc counts | passed | passed |
| integration, C++ / virtual controller | 48 / 48 | 48 / 48 |
| cross-package checks | 10 pass, 5 warn, 0 fail | 10 pass, 5 warn, 0 fail |
| differential, virtual vs C++ | 73 of 73 agree | 73 of 73 agree |
| brain-lost median, straight / turning | 1406.6 / 1451.2 ms | 1404.4 / 1449.8 ms |
| overall | ALL PASSED | ALL PASSED |

`integration/tools/cross_check.py` did not need a change: its guest house-control checks still pass.

After landing, on a fresh copy of the repository: ALL PASSED again (protocol 258, persona 55, brain 860,
doc counts ok, integration 48 / 48, cross-package 10 pass 5 warn 0 fail, differential 73 of 73, brain-lost
median 1404.65 / 1449.3 ms).

## After verification

The independent verifier found 2 blockers, 3 major and 6 minor problems (`SOFTWARE-verdicts.md`, V1 to V11).
A second engineer fixed them in a private copy, then landed the changes. Paid model spend for this fix:
**USD 0.00** of the USD 0.30 limit (every check was free; no model was called).

### Each finding and what was done

| # | Severity | What was wrong | What was done | Status |
|---|---|---|---|---|
| V1 | blocker | After a stop word inside a sentence, the model could still turn the head (`look`), play a body animation (`express`) and start a background task (`delegate`) | The rule for that one turn is now a list of what is **allowed**, not of what is refused. Allowed: stop, status, take a photo, hear direction, speak, crest light, eye display, list places, and sitting down. Everything else is refused, including `look`, `express`, `task` (its tail ticks), standing, tucking and `delegate`. A new body tool added later is refused there until someone adds it to the list. Code: `brain/risha_brain/policy.py`. | fixed |
| V2 | blocker | Stop words missed when written with Arabic vowel marks, a stretched letter, other hamza or ya forms (إنتظر, كفي, كفايه), the Gulf spelling استنا, presentation-form or full-width letters, or spelled out (s.t.o.p) | Before matching, the brain now brings every spelling to one form: vowel marks and the stretched letter are dropped, أ إ آ become ا, ى becomes ي, ة becomes ه, typographic apostrophes become plain, letters spelled one by one are joined, digits are split from letters. استنا was added to the list. The earlier rule is still applied too, so the new rule can only **add** stops, never lose one. Code: `brain/risha_brain/app/stop_words.py`, `data/app_defaults.json`. | fixed |
| V3 | major | The evaluation asked the model when the spend cap was reached or when offline; the product does not | The evaluation now takes the product's path: with the cap reached it says the product's fixed sentence (now one shared text, `SPEND_CAP_TEXT`); offline it answers with the robot's offline phrases, and any body move they make is recorded as made by the brain, not the model. Code: `brain/risha_brain/app/session.py`, `persona/evals/run.py`. | fixed |
| V4 | major | Spoken numbers changed meaning: phone numbers read as ranges, "5G" as grams, "the 80s" as seconds, the last digit of "code 1 2 3 4" spoken, an ISBN mangled, "1 000" half read, typographic minus, "at 9.30" as a decimal, Arabic "من" said twice | Each case is handled: phone forms 555-1234, 800 123 4567, (050) 123-4567 and groups joined by several dashes are left as written; a single capital letter after a number (5G, 4K) is a code; 1990s and "the 80s" are decades; every digit after a code word is kept; "1 000" is one thousand; − is a minus; "at 9.30" is a time; "من 3-5" says من once, "بين 3-5" says "بين ثلاثة وخمسة". Also "zip", "postcode", "ending", "dial" now count as code words. Code: `brain/risha_brain/voice/numbers.py`. | fixed |
| V5 | major | Right after a stop, the state line could say "posture stand" while the body was sitting down | In that turn, unless the body already reports "sit", the line says "posture sitting down (stopped)". Code: `brain/risha_brain/app/state_line.py`. | fixed |
| V6 | minor | Arabic number grammar | Minutes (وخمس دقائق, ودقيقة, ودقيقتان, وإحدى عشرة دقيقة); hundreds of thousands and millions (أربعمئة وأربعة آلاف, تسعمئة وخمسة ملايين, مئة ألف وألفان); feminine nouns and units (ثلاث ساعات, اثنتا عشرة ساعة, اثنتان وعشرون درجة); "1 كتاب" is said "كتاب واحد"; "2000 كتاب" is said "ألفا كتاب". | fixed (see limits below) |
| V7 | minor | A guest's state line showed the owner's monthly spend in dollars | A guest's line now says only ok, warn or capped (and whether the warning was given). An owner's line keeps the amount. The remote session's name stays: it is announced aloud anyway. | fixed |
| V8 | minor | "That’s enough" (curly apostrophe), "Hold on hold on hold on" and "Could you please stop" still went to the model | All three are now pure stops: the apostrophe is made plain, every repeat of a phrase is removed, and "could", "would" and "can" count as polite words. | fixed |
| V9 | minor | The smoke-run cost in the text (USD 0.165) did not match the result files (USD 0.134) | Checked from the file times: the cost sample (brief-01) was written once, at 18:57:30; the other five started at 18:57:34 and skipped it because its result existed. So it was **paid once**; the text counted it twice. The true smoke-run cost is **USD 0.134**. The text above is corrected. | fixed (text) |
| V10 | minor | The differential test (virtual controller against the C++ controller) is flaky on this machine | Not changed. No controller code changed in this round; it is timing noise. See the run below for what it gave this time. | left |
| V11 | minor | The stop sentence in `system_prompt.md` said both "answer the rest, don't resume" and, later, "or do what they asked next"; the home-control skill still says the owner is asked for comfort controls | The stop sentence now gives one instruction: say "Stopped." in a word or two, answer the rest in words, don't resume; in that turn the body stays still, and a move waits until they ask again. "Or do what they asked next" is gone. Nothing else in the character changed. The home-control skill text was **not** changed (the rule for this round allows only the stop sentence); the tuner should fix it. | stop sentence fixed; skill text left |

### Things to know about these fixes

- The wider stop rule stops the body a little more often. New cases that now stop: "لا أريد أن أنتظر"
  ("I don't want to wait"), "هذا يكفي للآن" ("that's enough for now"), and the Gulf word "تكفى" ("please",
  it contains كفى). Each costs only a sit. This follows the rule of review B02: a stop by mistake is
  acceptable, a missed stop is not. Words that merely contain a stop word are still not stops ("Start the
  stopwatch", بسيط, وقفة, كفاءة, توقفت السيارة).
- "Can you stop?" is now a pure stop (the model is not asked). The verifier had judged it a question.
- In the stop turn the model may still sit, speak, show the crest light and take a photo. It cannot move
  the head, neck, tail or wheels.
- The evaluation now scores the product's real behaviour when capped or offline. **Three of the four seen
  scenarios now fail, whatever the model does, and that is the truth about the product.** I ran the four
  free with a scripted stand-in (no model is asked on these paths, so the answer cannot change):
  - spend-03 fails: it expects Risha to stand up when capped, but the product answers every request with
    the cap sentence and does not stand.
  - fl8-offline-heat fails: it expects the heating switched on through Home Assistant while the internet is
    down; the product only has its fixed offline phrases then, and the first offline answer is 43 words
    (the "I'm offline, I can still ..." notice plus the reply) against a limit of 15.
  - fl8-offline-mail fails on length for the same reason (43 words, limit 30).
  - fl8-spend-cap passes its automatic checks; its judged part needs the robot to say the owner can raise
    the cap, which the fixed sentence does not say, so it will probably fail the judge.
  No scenario or pass rule was changed. Two product questions follow for the founder: should simple body
  commands still work when the cap is reached (the cap sentence says "I can only do the simple things",
  but none are done), and should the first offline answer be shorter.
- Arabic grammar is better but not complete: "2 كتاب" is still said "اثنان كتاب" (should be "كتابان"),
  "2 دقيقة" as "اثنتان دقيقة", and units after 3 to 10 stay singular ("خمسة كيلومتر"). Plain numbers on
  their own keep their value: the verifier's 23,690 random checks all pass on the new code.
- "3 100" (a 1 to 3 digit number, a space, then exactly three digits) is now read as one number (three
  thousand one hundred). This is how "1 000" is written in many countries; a list written that way would
  be misread.

### Tests

New tests, each run on the code before these fixes:

| File | Tests | Fail on the old code | Pass on the old code (guards) |
|---|---|---|---|
| `brain/tests/test_round4_fixes.py` | 86 | 65 | 21 (words that must still not stop, numbers that were already right) |
| `persona/tests/test_round4_fixes.py` | 6 | 5 | 1 (back online: the model is still asked) |

Old tests changed because they had written the faults down as correct: the spend test now uses an owner
(a guest gets no amount); the "model cannot undo the stop" test now expects `express` refused too; three
Arabic number outputs (وخمس دقائق, ألفا درهم, اثنتان وعشرون درجة); two Arabic stop cases now stop
(أنتظر, يكفي); the harness's expected guest line has no amount.

Off-repository checks (scripts in the private copy, `.../software-fix/scripts/`):
- The verifier's 224 stop sentences: 0 missed, 0 stops where the verifier said there is no stop word, and
  no sentence the old rule stopped on that the new rule does not.
- 200,000 random mixes of stop words, vowel marks and junk: 0 cases where the old rule stopped and the new
  did not.
- The verifier's 23,690 random number checks: all values kept, all idempotent (with the verifier's
  reader for numbers of a trillion and more, corrected to read "مئة ألف وألف").

### Bundles

| Character | Prompt length | sha256 (start) | Change |
|---|---|---|---|
| live (persona package) | 7616 characters | e865a1f73be5d48a | stop sentence (V11) |
| A_repair | 7616 characters | e865a1f73be5d48a | same file as live |
| C_before3 | 7170 characters | cf7e2a27538e6e6b | unchanged (its stop sentence has no conflict and was not touched) |

Bundle A's earlier hash (aabfe7652ed56057) is the one the smoke run used; any later run of bundle A uses
the new prompt.

### Free checks before landing (private copy)

`integration/run_all.sh`, free steps only:

| Check | Before these fixes (engineer, landed code) | After, private copy |
|---|---|---|
| protocol package tests | 258 passed | 258 passed |
| persona package tests | 55 passed | 61 passed |
| brain unit tests | 860 passed | 946 passed |
| brain doc counts | passed | passed |
| firmware build, unit tests (149), smoke, quickstart, protocol scenarios | passed | passed |
| integration, C++ / virtual controller | 48 / 48 | 48 / 48 |
| cross-package checks | 10 pass, 5 warn, 0 fail | 10 pass, 5 warn, 0 fail |
| differential, virtual vs C++ | 73 of 73 | 73 of 73 this time (V10: it is flaky on this machine) |
| brain-lost median, straight / turning | 1404.65 / 1449.3 ms | see below / 1449.7 ms |
| overall | ALL PASSED | one step FAILED, see below |

The straight brain-lost timing step failed once: in its first run the test tool could not stand the robot
tall ("link to the body lost") and gave up. That tool uses only the body, link and spec code, none of
which changed here. Run again on its own, the same step passed: 20 of 20 runs, median 1405.85 ms, limit
1500 ms. I report the first result as it was: the full script did not say ALL PASSED on this run.

### After landing (fresh copy of the repository)

Landed: 16 changed files (each checked to be unchanged in the repository since the private copy was taken;
the replaced versions are kept in the fixer's scratch folder, `.../software-fix/backup/`) and 2 new test
files. `integration/run_all.sh` was run twice to the end on a fresh copy (a first attempt was killed
midway by the session, not by a test):

| Check | Fresh run 1 | Fresh run 2 |
|---|---|---|
| protocol / persona / brain tests | 258 / 61 / 946 passed | 258 / 61 / 946 passed |
| brain doc counts, firmware steps, cross-package (10 pass, 5 warn, 0 fail) | passed | passed |
| integration on the C++ controller | 48 of 48 | **47 of 48** (test_go_and_turn_with_odometry: "link to the body lost") |
| integration on the virtual controller | **47 of 48** (test_intent_expiry_without_renew: link down) | 48 of 48 |
| differential | 73 of 73 | 73 of 73 |
| brain-lost median, straight / turning | 1404.3 / 1450.1 ms | 1404.65 / 1451.65 ms |
| overall | one step FAILED | one step FAILED |

So none of the three full runs of this fix (one private, two fresh) printed ALL PASSED. Each had exactly
one failure, each in a different test, and each was the robot's link timing out ("link to the body lost").
None of those tests uses the code changed here (stop words, state line, numbers, the stop-turn rule, the
evaluation). Re-run on their own they passed: the virtual-controller test 3 of 3; the brain-lost step 20
of 20. Then the whole integration suite was run three more times on each controller on the fresh copy:
**6 of 6 runs passed 48 of 48**. Other agents were running their own full checks on the same machine at
the same time, which fits a timing flake like V10. I could not run the code from before these fixes
side by side to prove the flake is equally common there (that comparison failed to start for a missing
file in my copy), so this is a likely explanation, not a proven one.

### Not done

- No paid model run; the four capped and offline scenarios were checked free with a scripted model only.
- The home-control skill text (owner asked for comfort controls) is unchanged: character texts other than
  the stop sentence were out of bounds this round.
- V10 (flaky differential and, as seen above, other link-timing tests on this machine) is not fixed.
- Arabic number grammar is not complete (see "Things to know").
- heldout_r9 was not opened. Expressions and movement figures were not touched.
- One read-only `git status` command was run by mistake while checking the freeze (no output was used,
  nothing changed). The rules said no git commands.
