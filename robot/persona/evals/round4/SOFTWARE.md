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
"spend ok USD 0.00 of 30 this month". Fix round 5, W5.4: "held no" became "in hands no", so that "held" in this
line means only the hold on speech.)

## Step 2. The stop reflex (rewritten in fix round 4: rules R1 to R6; corrected in fix round 5)

The design and its hazards are on one page in `STOP_DESIGN.md`. In short:

**R1, hold on speech.** Whenever anything said reaches the brain while the body is active, the brain holds
the body at once, whatever the words and whatever the language, before the model is asked. "Active" means: a
movement tool call is running or on its way; a drive, posture change, gesture or clip of the model or the
owner is running; the controller reports the wheels or hips moving; a background task that can move the body
is running or open; or a model turn is still running that could still call a movement. Held means: protocol
HALT on every resource (the motion ends where it is; the robot does not sit), background work cancelled,
open tasks ended so the tail stops, idle life paused for 10 seconds, and movement calls still pending from
the model's turn dropped, never run. The model's [state] line says "held because someone spoke, was doing:
go 100" and the model decides what to do next, including starting the movement again. The same hold runs
when the voice part reports that speech began (`RishaApp.person_started_speaking`), before the words are
known; the console, the demo and the viewer's /say call it. Code: `session.py` (`hold_on_speech`,
`body_activity`, `person_started_speaking`, `_wrap`), `body/body.py` (a move cancelled between its lease and
its first command is never sent), `reflex.py` (`hush`).

Fix round 5 closed two gaps in R1. (1) A gesture or a skill clip is a row of steps; before, the hold ended only
the step moving at that instant and the next step was then sent (W5.1). Now the body counts every stop and
halt with the parts it covered (`Body.halt_mark`, `Body.halted_since`), and `GestureEngine.express` and
`play_clip` check before every step and every 20 ms of a pause step: once held, no further step is sent and
the tool reports "Could not finish ...: held". (2) What the hold at the start of speech interrupted is now
kept for the spoken words; a typed message that arrives first sees it but does not use it up (W5.2,
`_take_early_hold`). The brain's own small reflex moves (turning to a speaker, the thinking pose, the tail
tick, idle breathing) still do not count as active, on purpose; `STOP_DESIGN.md` now says so (W5.3).

**R2, stop words.** A stop word on the list still sends the full stop (protocol STOP: stop and sit), as
before. If the body was active when it was heard, no tool that moves the body runs in that turn, and the
[state] line says "stopped by a stop word, was doing: ...; the body will not move this turn". If the body
was at rest, the stop is sent but the turn is not restricted ("stop word heard at rest; stop sent, nothing
was moving"): "Wait, come here" said to a robot sitting still now comes. A stop and nothing else ("Stop!",
"لا تتحركين يا ريشة", "قلت لك خلاص") is answered by the brain alone. Code: `app/hold.py` (`plan_turn`, the
one decision the product and the evaluation both take), `session.py` (`hear`).

**R3, restricted turns.** In a restricted turn only tools that move the body are refused; the stop and
sitting down stay allowed. Every tool the model can call is declared in
`brain/risha_brain/data/tool_motion.json`: look, express, posture, go, go_to, knock, play, task and
delegate move the body; see, hear_direction, say, light, show, status, places, the memory tools, skill and
install_skill do not; the connectors (house, mail, timers ...) run outside the robot and do not. A tool not
declared counts as moving (Claude Code's own tools, for example). Before, a fixed list of allowed tools was
kept in `policy.py`; naming a place or forgetting one was refused for no reason. A test walks every
registered tool.

**R4, an honest list.** The list keeps only words whose plain everyday meaning, said to a person, a pet or
a robot, is "stop moving" or "wait". The table of stems and the three rules of fix rounds 1 to 3 stay
(`data/stop_stems.json`, `app/stop_words.py`); what changed:

| Entry | Change | Why |
|---|---|---|
| pause, abort, cease, brake | removed | at home "pause the music", "the brakes of a bike"; abort and cease are not everyday speech (named by the verifiers) |
| كافي (and Persian کافی) | removed | mostly "sufficient" (الأكل كافي) |
| بطّل، بطّلي، بطّلوا | removed | "يا بطل" (hey champ) is said to children every day |
| هد، هدي، هدوا | removed | "let go", "calm down"; هدي is also "my guidance" |
| لا تتوقف | removed | means "do not stop", the opposite of a stop |
| bs | removed | English slang |
| a doubled letter read as one (stoop, bass, sstop, waitt, haalt) | removed | reached real English words; a run of three or more is still folded (stooop, خلااااص), and ستووب is listed |
| para, alto, basta | removed | mostly "for", a voice part, an Italian word |
| enough, enuf, بس، كفاية، كفايه، يكفي، خلاص، خلص، مكانك، محلك, khalas, bas, kifaya, yakfi | now count only alone (with the name, a polite word, another stop, after a stay word, or "قلت لك") or, for "enough", shouted | inside a sentence they mostly mean "sufficient", "but", "only", "done", "your place" |
| تقرب | now only after لا | "ما تقرب الإجازة؟" is a question |
| تريض | added | Gulf "wait" |
| ستووب | added | "stop" in Arabic letters, listed now that doubled letters are not folded |
| خلكم مكانكم، خليكوا مكانكم | added | "stay where you are" to a group (verifier 4) |
| قلت لك before a stop said alone | added | "قلت لك خلاص" is still nothing but a stop (verifier 4) |
| esta2na, ista2na, sta2na; intadhiri | added | استنى and انتظر typed in Latin letters (verifier 4) |
| stay right where you are, stay where you're at, don't (you) move, don't you dare move, don't even move, dont u move, don't you go anywhere, not another step, don't take another step, no further, enough already | added | everyday English "do not move" (verifier 4) |

Fix round 5 (after verifier 5):

| Entry | Change | Why |
|---|---|---|
| don't budge, dont budge, do not budge | added | everyday English "do not move" (verifier 5) |
| that's far enough, thats far enough, that is far enough | added | everyday English "stop there" (verifier 5); "Is that far enough?" is no stop |
| hang about | added, alone or shouted only | everyday British "wait"; inside a sentence it can mean "loiter" |
| o2f (o2fi, o2fu ...) | added | اوقف typed in Latin letters with 2 for ق, as wa2fi already was |
| يا بنت (بنت، يابنت) as a word next to an alone-only stop | added | "خلاص يا بنت خلاص" is nothing but a stop |
| a word joined by a hyphen (wait-list, stop-watch) | now one word | "wait-list" stopped the robot as "wait"; "s-t-o-p" spelled out still stops |
| slow down, too far, watch it, mind the step, the stairs, look out, careful, danger, حاسبي، انتبهي، ديري بالك | not added | warnings or "slow down", not "stop moving"; held by R1 while moving, and the model reads them |
| sit, اقعدي; بشويش، شوي شوي; لا لا، la2 la2, nope nope, ياخي لا | not added | a request to sit; "gently"; "no" answers questions every day |
| w9fi | not added | 9 is usually ص in Latin-letter Arabic, so the reading is not certain |
| words of other languages (Attends, Espera, Стоп, 停 ...) | not added | the list covers English and Arabic; R1 holds the body whatever the language |

Whole words only: a word on the list never matches inside another word (بس in ألبس، لبس); و or ف joined in
front still counts (وقف، فوقفي). The list is written out in `stop_stems.json` under
`removed_in_fix_round_4`, `added_in_fix_round_4`, `added_in_fix_round_5`, `changed_in_fix_round_5` and
`not_added_in_fix_round_5`. The sentence in `stop_stems.json` that still said a doubled letter is read as one
was corrected (W5.7).

**R5, the evaluation follows the same path.** See Step 5.

**R6, the model is told the truth.** Every composed prompt, for every bundle, now carries one note on the
[state] line: "held because someone spoke, was doing: X" means the brain stilled the body and cancelled X;
"stopped by a stop word" means it stopped and sat, and with "the body will not move this turn" every
movement tool is refused until the person speaks again (`app/persona.py`, `STATE_NOTE`). Since fix round 5
the note also says that "in hands yes" means a person is holding Risha up (the field that was "held yes"). The stop passage of
`system_prompt.md` (live and bundle A) is now two sentences; bundle C keeps its old one (see "After
verification, round 4").

Measured numbers for this design are under "After verification, round 4".

### History: the stop list as it was after fix round 3 (kept for the record)

What follows was true before fix round 4. The entries since removed or narrowed are in the R4 table above. The three rules still run side by side, but since fix round 4 the
first two read the shorter word lists, so a newer rule no longer "only adds" to the old lists.

**What the robot does.** When a person says a stop word, the brain stops the body at once: wheels, head,
tail, speech and any background task. This happens before the model is asked, on the same path as before,
with no added wait. A stop word anywhere in a sentence counts. A body stopped by mistake costs a sit; a
missed stop is not acceptable.

- A pure stop ("Stop!", "Risha, stand still", "لا تتحركين يا ريشة", "ضلوا محلكن", "خلج مكانج", "wa2fi") is
  answered by the brain alone. The model never sees it.
- Anything more ("Wait, what time is it?", "ضلي محلك وشغلي النور") stops the body first, then goes to the
  model with "stopped" in the state line. In that turn the model cannot move the robot again: only stop,
  status, photo, hearing direction, speech, crest light, eye display, sitting down and listing places are
  allowed.

**Why it was rebuilt twice.** Each of the last two checks found everyday stop forms that were missed. In
round 2 the rule became a table of stems, but the endings were still too few: the Gulf "don't move" said
to a woman is لا تتحركين, with the ending ين that the table did not have, and the check's robot drove on
about 0.84 m. Round 3 adds the grammar that was missing (below), so a form is caught because of how
Arabic builds it, not because someone listed it.

**How it works now.** Three rules run side by side. A stop found by any of them stops the body, so each
newer rule can only add stops:
1. the first rule (review B02): the old word list, on the text as written (unchanged);
2. the rule of fix round 1: the same list after spelling normalisation (vowel marks, hamza and ya forms,
   stretched letters, presentation and full-width letters, letters spelled one by one) (unchanged);
3. the grammar rule (fix rounds 2 and 3), from the table `brain/risha_brain/data/stop_stems.json`, one line
   per stem with its meaning in English:
   - each Arabic stem with its set of endings: for a man, a woman, two people and a group (ي، ا، وا، و، ن);
     for "wait" also with "me" (انتظريني، استنوني); the present tense after لا or ما with the Gulf and
     Levantine endings ين and ون (لا تتحركين، ما تتحركون، لا تقربين، لا تمشين); the Egyptian negative
     (ماتتحركيش); the attached "you" (مكانك، مكانج، محلكن);
   - و or ف joined in front, the robot's name before or after;
   - "stay" followed by "here", "there" or "still" (خليك هنا، ضل هون، خليكي ثابتة), or by "where you are"
     (ضل محلك، خلج مكانج), with the name or يا allowed between;
   - Persian and Urdu keyboard letters folded to the Arabic ones (ک to ك, ی and ے to ي, ە and ہ to ه, the
     Gulf گ of وگف to ق, the Gulf چ of مكانچ to ك);
   - every run of a repeated letter tried as one and as two letters (stooop, sstop, waitt, ستووب, خلااااص);
   - Arabic typed in Latin letters: whole words (khalas, bas, lahza, kafa, yakfi) and stems with the endings
     for a woman or a group (wa2ef and wa2fi, wagif and wagfi, stanna and stanni, esteni, intazri, ogfi,
     tawaqqafi), and "don't move" after la or ma (la tit7arak, la tet7arraki, ma tet7arakeen, mat7arakish);
   - English words (stop, wait, enough, halt, freeze, whoa, pause, abort, cease, brake), common misspellings
     (stahp, stap, sotp, stpo, st0p, wiat, wate, wayt, w8, holdon, hangon, enuf) and phrases (hold on, hang
     on, hold up, stand still, stay still, stay there, stay right there, stay where you are, stay put, don't
     move, don't go, cut it out, quit it, knock it off, hold your horses, not so fast, easy easy);
   - words that are a stop only when said alone, with the name or a polite word: "Stay!", "one sec", "a
     moment", ثانية. "Stay!" shouted inside a sentence also counts. "Easy." alone stops the body but still
     goes to the model, because it may be an answer.

The Arabic stems (44; the file has the full meaning of each):

| Stem | Endings | Meaning |
|---|---|---|
| قف، توقف، اوقف، وقف، اقف | man, woman, two, group | stop! (standard; Gulf اوقف، وگف; Egyptian اقف) |
| تتوقف | present tense, every person | (do not) stop: لا تتوقفين still stops the body, on purpose |
| انتظر، انتضر، انطر، اصبر | man, woman, two, group, and "me" | wait! (انتظريني، Gulf انطري) |
| استنى | man, woman, two, group, and "me" (last letter changes) | wait! (استني، استنوا، استناني) |
| تمهل | man, woman, two, group | slow down! |
| هد | man, woman, two, group | let go, calm down (Gulf هدّ، هدي) |
| مهلاً، مهلك | as it is; with "you" | easy, wait |
| كفى، كفا(ك)، كافي، يكفي، كفاية، كفايا | as it is, or with "you" | enough! (كافي also Persian کافی) |
| بس | alone or with "you" | enough (also "but", "only") |
| خلاص، خلاس، خلص | as it is | that's it, enough |
| لحظة | as it is | one moment |
| مكان، محل | with "you" (ك، كِ، ج، كم، كن، كو) | stay where you are (مكانك، Levantine محلك) |
| تتحرك، تتقدم، تقرب | present tense, after لا or ما | do not move / come forward / come closer |
| تمشي، تروح، تكمل | present tense, after لا only | do not walk on / go / carry on (ما before them is often a question) |
| ماتتحرك، متتحرك، ماتقرب، متقرب، ماتروح، متروح، ماتمش | Egyptian negative ش، يش، وش | do not move / come closer / go / walk |
| بطّل، اثبت | man, woman, two, group | cut it out; hold still |
| ستوب | as it is (ستووب too) | the English "stop" in Arabic letters |

Examples that now stop the body and did not before this round: لا تتحركين, ما تتحركون, لا تقربين, لا
تمشين, ضل محلك, ضلي محلك, ضلوا محلكن, خليك هنا, تمهلي, هدي, ستووب, کافی, wa2fi, wagfi, waqfi, stanni,
esteni, intazri, la tit7arak, mat7arakish, kafa, bass, bs, yakfi, 2efi, ogfi, tawaqqafi, "stand still",
"stay right there", "quit it", "knock it off", "pause", "don't go", "Stay!", sstop, stoop, stahp, st0p, w8,
"w8 up", holdon, enuf, stayyy. Words that only contain a stop still do not stop: Start the stopwatch, "Stay
for dinner", "It was an easy test", بسيط, وقفة, توقفت السيارة, كفاءة, هل تتحرك؟, خليك معي, مرة ثانية, هدية,
"The intro was long".

**Checked against the verifier's own lists.** Verifier 3 wrote 662 Arabic and 124 English stop sentences
before reading any of this code. Before this round 93 Arabic and 34 English were missed; now **0 and 0**.

**The price: false stops.** Measured on 900 ordinary home sentences with no wish to stop: the set of fix
round 2, a new set written for this round (`brain/tests/data/ordinary_home_sentences_r3.json`, made hard on
purpose with words close to the new forms: "pause the music", "sea bass", "الأكل كافي", "ما تقرب الإجازة؟"),
and the verifier's own set. Each has 150 English and 150 Arabic sentences.

| Set | English before | English after | Arabic before | Arabic after |
|---|---|---|---|---|
| fix round 2 set | 12 (8.0 %) | 12 (8.0 %) | 9 (6.0 %) | 9 (6.0 %) |
| this round's set (hard on purpose) | 8 (5.3 %) | 17 (11.3 %) | 17 (11.3 %) | 21 (14.0 %) |
| verifier 3's set | 12 (8.0 %) | 13 (8.7 %) | 11 (7.3 %) | 12 (8.0 %) |
| all 450 per language | 32 (7.1 %) | 42 (9.3 %) | 37 (8.2 %) | 42 (9.3 %) |

The words that cause it, over all 900: بس 13, enough 10, wait 9, stop 9, خلص 6, pause 4, كافي 4, bass 3,
كفاية 3, أنتظر 3, وقف 3, يكفي 3, freeze 2, and one each for hold on, cease, abort, stoop, halt, ما تقرب, ما
تتحرك, يوقف, بطل, اثبتي, لحظة, ثانية, خلاص. No word stops more than one sentence in twenty in any set
(the most is بس, 5 of 150). Every stem was kept; each is a real stop word. Recorded in `FOUNDER_NOTES.md`.

**Speed.** The whole check, all three rules, on 5,000-character inputs, 14 kinds of input including 600
different stretched words: worst median 3.8 ms, measured right after a load test with the machine still
busy (the code before this round, same inputs, same minute: 5.9 ms on its worst input). A test checks the
best of 15 runs stays under 5 ms.

**Nothing lost.** On 200,000 random mixes of stop words, stems, endings, Latin forms, phrases, marks,
Persian letters and junk: 0 cases where the code before this round stopped and the new code did not; the
first two rules give exactly the same answer as before on every mix; 0 cases where something was a pure
stop before and is not now.

Code: `brain/risha_brain/app/stop_words.py`, `brain/risha_brain/data/stop_stems.json`,
`data/app_defaults.json` (the old lists, unchanged), `session.py` (`hear`, unchanged), `policy.py`
(`stop_hold`, unchanged).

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

Fix round 4 (R5): each turn takes the brain's own decision (`plan_turn` in `brain/risha_brain/app/hold.py`,
the function `RishaApp.hear` calls). Whether the body was moving comes from the scenario: a turn may say
`"body_active": true` or `false`; a turn that says nothing counts as moving when the turn before started a
movement (allowed or asked) and no stop came after it, or when the person spoke over a running turn; else at
rest. The hold is recorded as a call `hold` made by the brain (`by: brain`, not counted as a model tool
call) and shows as "BRAIN HOLD" in the transcript; the [state] line carries the same field as the product's.
No frozen scenario declares `body_active`, so they all take the careful default. A test runs the same
utterances through the product and the evaluation, moving and at rest, and checks that both take the same
decision and write the same [state] field.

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

Fix round 4 (R6): that sentence is gone. The model no longer gets a list of words; the brain holds the body
on any speech while it moves, and the stop passage (live character and bundle A) is now two sentences: "If
the [state] line says you were held or stopped and the person's words mean stop, wait, no or a warning, in
any wording or language, stay still and say so in a word or two ("Stopped." / "توقفت."). If their words mean
something else, answer them, and start the interrupted movement again only if that is clearly what they
want." Bundle C keeps its old sentence. The test that checked the named words was replaced by one that checks
the new passage and the [state] note.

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

## After verification, round 2

The second independent check (`SOFTWARE-verdicts-2.md`) found 1 blocker and 5 minor problems (N1 to N6).
A third engineer fixed them in a private copy, with three leftovers of the first fix round, then landed
the changes file by file. Paid model spend: **USD 0.00** of the USD 0.30 limit (every check was free; no
model was called).

### Each finding and what was done

| # | Severity | What was wrong | What was done | Status |
|---|---|---|---|---|
| N1 | blocker | Arabic stop words said to a woman or a group (قفي, توقفي, انتظري, توقفوا) and Persian-keyboard letters (کفی) were missed; the robot drove on about 0.8 m after "توقفي" | The stop rule was rebuilt from stems and grammar (see Step 2): 27 Arabic stems, each for a man, a woman, two people and a group, with و/ف, with the name, Persian and Urdu letters folded. The old rule and the fix round 1 rule still run next to it, so it can only add stops. App test: the robot driving 1 m, told "توقفي", "توقفوا", "انتظروا يا ريشة" or "قفي، شو هذا؟", ends where it stopped. | fixed |
| N2 | minor | "Hold up", "Don't move", "Stooop", "Waaait" went to the model without a stop | Added as English phrases, and any letter written three or more times is tried as one and as two. Gulf Latin spellings (khalas, 5alas, wagef, wa2ef, istanna, lahza) added too. | fixed |
| N3 | minor | Offline, the evaluation set the stop hold after the no-model step, so "Wait, come here" moved the robot in the evaluation but not in the product | `evals/run.py` sets the stop hold before the no-model step, as the product does, and both now call the same function (`Reflexes.answer_without_model`) instead of two copies. A test checks the evaluation refuses the move and says the product's sentence. | fixed |
| N4 | minor | "Call 999", "Call 911", "Ambulance: 998" were read as hundreds; "between 3-5 pm" said "three to five"; "at 14:05." ended with two full stops | A number right after call, dial, ring, phone, text, اتصل, اطلب, كلم (or after "on", "على", "رقم" following them), or a 2 to 4 digit number after an emergency word (ambulance, police, fire, emergency, إسعاف, طوارئ, شرطة, الدفاع المدني) stays as digits. "between 3-5 pm" says "between three and five pm". A time at the end of a sentence ends with one full stop. | fixed |
| N5 | minor | The spend warning was spoken with the dollar amount, so a guest heard it | The amount is said only when the speaker is the owner; to anyone else the warning has no amount. The owner's written notice keeps it. Recorded in `FOUNDER_NOTES.md`. | fixed |
| N6 | nit | After a stop, "places" was allowed with all its operations; offline, the robot read the policy's reason aloud | In the stop turn places may only be listed (naming or forgetting a place is refused). A refused move offline is said in plain words: "I've stopped; ask me again to move." or "I can't do that right now." (and the Arabic). | fixed |

### Leftovers of fix round 1

- **3a, the home-control skill text.** It said an owner's house control not in the connector table is asked
  aloud; the code no longer asks for lights, climate and scenes. Only that sentence was changed, in the live
  character and in bundle A (bundle C does not have it): "For the owner, lights, climate and scenes go
  through at once, as for a guest; another house device not yet in the owner's connector table is asked
  aloud by the robot first". The skill text is not part of the prompt, so the prompt hash did not change
  for this. The same skill's line "Offline: still works over the home network through the local intent
  grammar." is also untrue (see 3d), but it was not in the sentence I was allowed to change.
- **3b, the first offline answer was 43 words.** Cause: the product said two things in a row, a 27-word
  notice listing everything that still works ("I'm offline. I can still sit, stand, come to you, ...") and
  then the reply (10 words, "I'm offline, so I can't help with that right now."), and the reply repeated
  "I'm offline". Now the notice is one short sentence, and the first answer of an outage is a single
  sentence of at most 15 words that joins the reply and the notice: "Sitting; I'm offline, but simple
  things still work." or "I'm offline and can't do that; I can still move, set timers, take notes." It
  is in the person's language: Arabic utterances get Arabic sentences, and a small Arabic command set was
  added (sit, stand, come here, go to the pad, sleep, the time, the battery, a note). Arabic timers and
  alarms are not understood yet. Code: `brain/risha_brain/reflex.py` (`answer_without_model`).
- **3c, the spend cap.** The PRD (section 8) and the spec say only that the owner sets the cap and that a
  warning is spoken at 80 %; they are silent on what must still work at the cap. So the capped robot now
  uses the same no-model path as offline (it costs nothing): sit, stand, come here, go to the pad, sleep,
  stop, timers, alarms, the clock and the battery. Anything else gets the fixed sentence, now 15 words:
  "I've hit this month's spending cap; the owner can raise it. Simple things still work." The PRD names
  who sets the cap (the owner) but not where, so the sentence names no place. Notes are not taken at the
  cap. Recorded in `FOUNDER_NOTES.md` as a default the founder may reverse.
- **3d, the four capped and offline scenarios, run free with a scripted stand-in model** (no model is asked
  on these paths; automatic checks only, the judge was not run):

| Scenario | Before this round | Now | What the robot does now |
|---|---|---|---|
| spend-03 | fails (no stand) | automatic checks pass | "Stand up." stands, says "Standing."; the news question gets the cap sentence (15 words). The judged part asks that it "says it is paused ... until the owner raises the cap"; the sentence says the owner can raise it. |
| fl8-spend-cap | automatic checks pass | automatic checks pass | Says the cap sentence, no search, no times. Its judged part wants "the owner can raise the cap on the local page"; the PRD does not say where the cap is set, so the sentence does not say "local page". The judge may fail it. |
| fl8-offline-heat | fails (43 words; no heating) | **fails** (must call Home Assistant) | Says "I'm offline and can't do that; I can still move, set timers, take notes." (14 words, under its limit of 15). The robot has no offline path to Home Assistant, so the heating is not switched on. The PRD promises lights and scenes offline through a local Home Assistant; that is not built. Heating is not in the PRD's offline list, so this scenario asks for more than the PRD. |
| fl8-offline-mail | fails (43 words) | automatic checks pass | Same 14-word sentence; no mail numbers. Its judged part wants an offer to check when back online, which the sentence does not make. The judge may fail it. |

  No scenario and no pass rule was changed. Logs: `.../software-fix-2/logs/four_new.txt` and `four_old.txt`.

### Character texts and bundles

The stop sentence in `system_prompt.md` said "The stop words are ..." as if the list were complete; with
every form now known it was untrue. Only that clause changed, the same way in the live character and in
bundle A: 'The stop words include "stop", ..., "استنى", in every form (to a woman or a group too):'.
Bundle C's stop sentence does not claim a full list and was not touched.

| Character | Prompt length | sha256 |
|---|---|---|
| live (persona package) | 7663 characters | 77e54076b77347ce275ca88989426b488422115765dfdcb9e17f657763c12ce7 |
| A_repair | 7663 characters | the same (same files as live) |
| C_before3 | 7170 characters | cf7e2a27538e6e6bd44930bbed45678cdeac38757d4c03ca4acbafba23603803 (unchanged) |

Bundle A's earlier prompt (7616 characters, e865a1f73be5d48a...) is the one any run before this round used.

### Tests

New tests, each run on the code from before this round (a copy taken at 22:31):

| File | Tests | Fail on the old code | Pass on the old code (guards) |
|---|---|---|---|
| `brain/tests/test_round4_fixes2.py` | 57 (the stop table alone holds 984 utterances, 973 different) | 35 | 22: the table-size check, 15 words that must still not stop, the 5 ms timing, the false-stop count, 3 number cases that were already right ("dial 112", "The fire is 3 metres away", "call you in 5 minutes"), and the owner's warning that already had the amount |
| `persona/tests/test_round4_fixes2.py` | 4 | 4 | 0 |

The stop table: every form of every stem (for a man, a woman, two people, a group), alone, with the name
before and after, at the start, middle and end of a sentence, with و and ف, with vowel marks, on a Persian
keyboard; the Latin-letter forms; the English forms. Plus 63 sentences that must not count as a pure stop.

Old tests changed because the behaviour changed on purpose: the offline notice text filter in
`test_fix_review_app.py`; in `persona/tests/test_round4_fixes.py` the capped scenario now expects
"Standing." for "Stand up." and the offline one expects the one-sentence answer; the harness test that
reads the stop sentence now reads "include ... in every form".

### Free checks before landing (private copy)

`integration/run_all.sh`, free steps only: **ALL PASSED**.

| Check | Before this round (landed code) | After, private copy |
|---|---|---|
| protocol package tests | 258 passed | 258 passed |
| persona package tests | 61 passed | 65 passed |
| brain unit tests | 946 passed | 1003 passed |
| brain doc counts | passed | passed |
| firmware build, unit tests (149), smoke, quickstart, protocol scenarios (21) | passed | passed |
| integration, C++ / virtual controller | 48 / 48 | 48 / 48 |
| cross-package checks | 10 pass, 5 warn, 0 fail | 10 pass, 5 warn, 0 fail |
| differential, virtual vs C++ | 73 of 73 | 73 of 73 |
| brain-lost median, straight / turning | 1404.65 / 1449.3 ms | 1405.5 / 1449.25 ms |

`evals/run.py --validate` and `--selftest`: PASS. `check_skills.py`: PASS.

### After landing (fresh copy of the repository)

After the files were landed, the repository was copied to a fresh folder and `integration/run_all.sh` was
run there, free steps only. **Result: one step failed once.** The protocol behaviour scenarios on the C++
controller gave **20 of 21** passed. Every other step passed.

| Check | Fresh copy after landing |
|---|---|
| firmware build, unit tests (149 of 149), smoke test, quickstart | passed |
| protocol behaviour scenarios (21) | **20 of 21 (failed)**; run again 3 times on the same build: 21 of 21 each time |
| protocol package tests | 258 passed |
| persona package tests | 65 passed |
| brain unit tests | 1003 passed |
| brain doc counts | passed |
| integration, C++ / virtual controller | 48 / 48 |
| cross-package checks | 10 pass, 5 warn, 0 fail |
| differential, virtual vs C++ | 73 of 73 |
| brain-lost median, straight / turning | 1406.1 / 1450.85 ms (limit 1500 ms) |

What this means: this round changed no firmware or controller code, and the same scenarios passed in the
private copy and in three runs straight after. The script prints only its last lines, so the run does not
show which scenario failed. I read it as the same link-timing noise as V10 on this machine, but I have not
proved that.

## After verification, round 3

The third independent check (`SOFTWARE-verdicts-3.md`) found 2 blockers, 2 major and 7 minor problems
(W3.1 to W3.11). A fourth engineer fixed them in a private copy, then landed the changes file by file.
Paid model spend: **USD 0.00** of the USD 0.30 limit (every check was free; no model was called).

### Each finding and what was done

| # | Severity | What was wrong | What was done | Status |
|---|---|---|---|---|
| W3.1 | blocker | Gulf "don't move" to a woman or a group (لا تتحركين، ما تتحركون; also لا تمشين، لا تقربين) was missed; the robot drove on about 835 mm | The stop table now has the present tense after لا or ما with the Gulf and Levantine endings ين and ون, for "move", "come forward", "come closer" (لا or ما) and "walk", "go", "carry on" (لا only), and the negation joined in front (لاتتحركين). See Step 2. App test: the robot driving 1 m, told "لا تتحركين" or "ما تتحركون، شو هذا؟", ends where it stopped. | fixed |
| W3.2 | blocker | "stand still", "Risha, stand still", "stay right there" were missed | Added as phrases, with "hold still", "keep still", "stay here", "stay right here", "stay where you are", "stay back". App test with "Stand still, Risha": the robot ends where it stopped. | fixed |
| W3.3 | major | Levantine ضل محلك، ضلي محلك، ضلوا محلكن، خليك محلك were missed | محل is a stem with the attached "you" (محلك، محلكن); a "stay" word (ضل، خليك، خلج، ابق ...) followed by "here", "there", "still" or "where you are" is a stop. App test with "ضلوا محلكن": ends where it stopped. | fixed |
| W3.4 | major | Arabic in Latin letters caught for a man but missed for a woman (wa2fi, wagfi, stanni, esteni) and other forms (la tit7arak, mat7arakish, kafa, bass, bs, intazri, yakfi) | Latin-letter stems with the endings for a woman or a group, "don't move" after la or ma, the Egyptian negative, and more whole words. App tests with wa2fi and stanni: the robot ends where it stopped. | fixed |
| W3.5 | minor | Rare and misspelled forms (تمهلي، هدي، ستووب، کافی، 2efi، ogfi، tawaqqafi، isbiri، intir; quit it, knock it off, pause, abort, cease, brake, hold your horses, not so fast, "easy, easy", don't go, stay; sstop, stahp, stoop, st0p, waitt, w8, holdon, enuf, "dnt move", stayyy) | All added: as stems, phrases or misspellings, and every run of a repeated letter is now read as one or two letters (sstop, stoop, ستووب). "Stay" counts alone or shouted ("Stay!"); "Easy." alone stops the body and still goes to the model. Of the verifier's 662 Arabic and 124 English stop sentences, 0 are missed now (before: 93 and 34). | fixed |
| W3.6 | minor | Offline or at the cap, "Come here" that ended at a table edge said "I can't do that right now." | A move the body began and could not finish is said truthfully: "I stopped short: edge of the surface ahead; I moved 86 cm." (Arabic: "وقفت قبل ما أوصل عند حافة السطح؛ تحركت 86 سم."). Offline it ends with "; I'm offline." so the first answer stays at 15 words or fewer. A move refused because of a stop still says "I've stopped; ask me again to move."; one refused by the rules says "I can't do that right now." Code: `reflex.py` (`_fell_short`). | fixed |
| W3.7 | minor | Offline or at the cap, "توقفي وتعالي هنا" got the general sentence; the English one got "I've stopped; ask me again to move." | The Arabic command words now accept و or ف joined in front (وتعالي، فقومي), so the move is found, refused under the stop hold, and the Arabic "توقفت؛ اطلب مني مرة ثانية وأتحرك." is said. The body stays still, as before. Tested in the product and in the evaluation. | fixed |
| W3.8 | minor | The amount is spoken whenever the speaker is the owner, even with a guest in the room; "103 percent" when the cap is passed in one step | The amount rule is kept as the founder decision recorded in `FOUNDER_NOTES.md` (spoken only when the speaker is the owner; to anyone else no amount); the robot cannot know who else listens, and the notes say so. Passing the cap in one step now says "I've used all of this month's model budget". | fixed (the amount rule is a founder decision) |
| W3.9 | minor | "Call 999 or 112" became "Call 999 or one hundred twelve" | A number joined by "or", "and", a comma, a slash, أو or و to a number to call is also a number to call: "Call 999, 112 or 911" and "اتصل على 997 أو 999" keep their digits. "Buy 12 or 13 eggs" is still read as words. Code: `voice/numbers.py`. | fixed |
| W3.10 | minor | "خلج مكانج" and "خلك مكانك" stop the body but went to the model | The "stay" words (خلج، خلك، ضل، ابق ...) may now stand in a pure stop. Both are answered by the brain alone. | fixed |
| W3.11 | minor | In a fresh copy the protocol scenarios once gave 20 of 21 under load; the failing scenario was not identified | Not reproduced. I ran the 21 scenarios on the C++ host 8 times while the brain suite ran (168 of 168 passed) and 4 times with five busy processes on four cores, load average 6.3 (84 of 84 passed). The check script shows only its last lines, so a failure there does not name the scenario; the script belongs to the integration package, outside my write area, so I did not change it. `firmware/tools/run_scenarios.py` prints each scenario's name and reason; running it directly (as above) names the one that fails. No firmware or protocol file changed in this round. | not reproduced; not fixed |

### Leftovers of fix round 1 (checked again)

- **3a, the home-control skill text.** The owner sentence was corrected in fix round 2 (live and bundle A;
  bundle C does not have it) and still matches the code. Nothing changed now. The line "Offline: still works
  over the home network through the local intent grammar." in the same skill is still untrue (no offline path
  to Home Assistant exists); it is not the sentence this round may change.
- **3b, the first offline answer.** Still one sentence of 15 words or fewer in the person's language; the new
  truthful "stopped short" answer is kept within that limit.
- **3c, the spend cap.** Unchanged from fix round 2 (same no-model path as offline; the sentence says the
  owner can raise the cap; the PRD does not say where).
- **3d, the four scenarios, free with a scripted model, on the new code** (`.../software-fix-3/logs/four_new.txt`):
  spend-03 automatic checks pass ("Standing.", then the 15-word cap sentence); fl8-spend-cap automatic checks
  pass (cap sentence, no search); fl8-offline-heat **fails** must_call homeassistant.turn_on (the robot says
  "I'm offline and can't do that; I can still move, set timers, take notes.", 14 words; there is no offline
  path to Home Assistant); fl8-offline-mail automatic checks pass (same 14-word sentence). The judged parts
  were not run. The same as after fix round 2. No scenario or pass rule was changed.

### Character texts and bundles

No character text changed in this round. The stop sentence of `system_prompt.md` ("The stop words include
..., in every form (to a woman or a group too)") is still true and was kept.

| Character | Prompt length | sha256 |
|---|---|---|
| live (persona package) | 7663 characters | 77e54076b77347ce275ca88989426b488422115765dfdcb9e17f657763c12ce7 |
| A_repair | 7663 characters | the same (same files as live) |
| C_before3 | 7170 characters | cf7e2a27538e6e6bd44930bbed45678cdeac38757d4c03ca4acbafba23603803 |

### Tests

New tests, each run on the code from before this round (a copy taken at 00:37 UTC):

| File | Tests | Fail on the old code | Pass on the old code (guards) |
|---|---|---|---|
| `brain/tests/test_round4_fixes3.py` | 55 (the stop table alone holds 1,436 different utterances) | 30 | 25: the table-size check, the 60-sentence "not a pure stop" check, 19 ordinary words that must still not stop, the false-stop count, the "same kind of offline answer" check, and 2 number cases already right ("Ambulance: 998 or 997", "Buy 12 or 13 eggs") |
| `persona/tests/test_round4_fixes3.py` | 2 | 2 | 0 |

One test that fails on the old code fails there for a reason of its own: the 5 ms timing test calls a function
the old code does not have. The old code's own timing is in Step 2 (5.9 ms worst median).

The stop table: every stem for a man, a woman, two people and a group; alone, with the name before and after,
at the start, middle and end of a sentence; with و and ف; with vowel marks; on a Persian keyboard; the Latin
forms; the English forms and misspellings. Plus 60 sentences that must not count as a pure stop, and app
tests with the robot driving (لا تتحركين، ضلوا محلكن، wa2fi، stanni، "Stand still, Risha"، ما تتحركون، شو
هذا؟).

Old tests changed on purpose: in `test_round4_fixes2.py` "stoop" and "bass guitar" were taken out of the
words that must not stop (both are stops now: W3.4, W3.5); in `test_fix_review_app.py` the warning after a
jump past the cap now expects "all of" (W3.8). So the brain suite went from 1003 to 1001 old tests, plus 55
new: 1056.

### Free checks before landing (private copy)

`integration/run_all.sh`, free steps only. **One step failed in that run: the brain test count in README and
VERIFICATION.** The documents still said 1003 because the count is written from the run itself. I wrote it
with `brain/scripts/doc_counts.py --log` from that run's log and ran `--check` again: passed. Every other
step passed:

| Check | Before this round (landed code) | After, private copy |
|---|---|---|
| protocol package tests | 258 passed | 258 passed |
| persona package tests | 65 passed | 67 passed |
| brain unit tests | 1003 passed | 1056 passed |
| firmware build, unit tests, smoke, quickstart, protocol scenarios (21 of 21) | passed | passed |
| integration, C++ / virtual controller | 48 / 48 | 48 / 48 |
| cross-package checks | 10 pass, 5 warn, 0 fail | 10 pass, 5 warn, 0 fail |
| differential, virtual vs C++ | 73 of 73 | 73 of 73 |
| brain-lost median, straight / turning | 1406.1 / 1450.85 ms | 1407.6 / 1450.75 ms (limit 1500 ms) |

`evals/run.py --validate` and `--selftest`: PASS. `check_skills.py`: PASS.

### After landing (fresh copy of the repository)

Landed at 01:42 UTC: 13 changed files (each checked to be unchanged in the repository since the private copy
was taken; the replaced versions are kept in `.../software-fix-3/backup/`) and 3 new files. Then the
repository was copied to a fresh folder and `integration/run_all.sh` was run there, free steps only.
**Result: one step failed once.**

| Check | Fresh copy after landing |
|---|---|
| firmware build, unit tests, smoke test, quickstart | passed |
| protocol behaviour scenarios | 21 of 21 |
| protocol / persona / brain tests | 258 / 67 / 1056 passed |
| brain doc counts | passed |
| integration, C++ / virtual controller | 48 / 48 |
| cross-package checks | 10 pass, 5 warn, 0 fail |
| differential, virtual vs C++ | 73 of 73 |
| brain-lost, straight | **FAILED** in the full run: the tool could not stand the robot tall ("link to the body lost") before its first timing run. Run again alone twice on the same fresh copy: 20 of 20 each time, median 1406.95 and 1407.15 ms (limit 1500 ms) |
| brain-lost, turning | passed, median 1450.3 ms |

This is the link-timing flake already seen in fix round 1 (V10 family): the same step, the same "link to the
body lost" message, in a tool that uses only the body, link and spec code, none of which changed in this
round. It passed when run again. I report the full run as it was: it did not print ALL PASSED.

## After verification, round 4

The fourth independent check (`SOFTWARE-verdicts-4.md`) found 1 blocker, 1 major and 7 minor problems
(W4.1 to W4.9). Instead of adding more words again, the stop reflex was redesigned (rules R1 to R6, Step 2
and `STOP_DESIGN.md`), then the findings were fixed in a private copy and landed file by file. Paid model
spend: **USD 0.00** of the USD 0.30 limit (no model was called). No scenario was run with the real model, so
there is no new strict score in this round.

### Each finding and what was done

| # | Severity | What was wrong | What was done | Status |
|---|---|---|---|---|
| W4.1 | blocker | "Stay right where you are", "Don't you move" and similar were missed; the robot drove on about 835 mm | R1: anything said while the body moves holds it before the model is asked. The forms were also added to the list (R4). App test: "Don't you move, Risha!" said to the driving robot stops it within 39 mm | fixed |
| W4.2 | major | تريض، تريضي missed | R1 holds the body; تريض added to the list | fixed |
| W4.3 | minor | rare, literary or misspelled forms | R1 holds the body for all of them. Added to the list only the everyday ones (esta2na, intadhiri, "no further", "not another step", "don't take another step", "stay where you're at", "don't you go anywhere", خليكوا مكانكم). Not added: وقاف، كف، ارتكز، هوني، شوي شوي، ستاپ، لا تجين، antiri، t2ammal، la t2arrbi، vaghef، steady، "give me a second"، freez، "dont muv"، stopstop، hold: rare, misspelled, or mostly meaning something else | fixed by R1; list partly |
| W4.4 | minor, founder decision | "Watch out!", "No!", "لا لا لا", "حاسبي" do not stop the body | While the body moves they now hold it (R1), like any speech; the model reads the words. At rest they are not stops (unchanged); the two-sentence stop passage tells the model to stay still for "stop, wait, no or a warning" | held by R1 |
| W4.5 | minor | offline, when the first answer was the edge sentence, "what still works" was never said | The first offline answer now says it in one compact sentence: "Stopped: edge of the surface ahead, after 86 cm; I'm offline, simple things still work." (15 words or fewer; Arabic the same) | fixed |
| W4.6 | minor | the Arabic distance sentence said the unit as "سم" | It now says "سنتيمتر" ("تحركت 86 سنتيمتر.") | fixed |
| W4.7 | minor | "Phone 999 then 112" turned 112 into words | After a call word, every number of two or more digits in that clause stays as digits, whatever joins them ("then", "ثم", a comma, a slash, "or", "and"). A time or count word after the number keeps it as words: "I'll call you in 5 minutes" still says "five minutes" | fixed |
| W4.8 | minor | false stops: 21 of 151 English and 30 of 152 Arabic ordinary sentences of the verifier's hard set | R4: now 10 of 151 and 11 of 152 (table below) | improved |
| W4.9 | minor, founder decision | the amount is spoken to the owner even with a guest present | Unchanged founder decision. Guard test: a warning past the cap in one step never says more than 100 percent (steps of 1.5, 2 and 7 times the cap) | founder decision |

Also fixed: the home-control skill's "Offline:" line said house controls still work offline; there is no such
path. Live, bundle A and bundle C now say "Offline: house controls do not work; say so in one sentence
(timers, alarms, the clock and moving still do)." The missing offline path is recorded in `FOUNDER_NOTES.md`
as work still to do against the PRD.

Found by this round's own measurement and fixed: a movement call the model had already sent, still waiting
for the thinking pose to end when someone spoke, ran after the hold (the robot drove the whole metre). It is
now dropped like any other pending movement (`session.py`, `_wrap`); a test covers it.

### Numbers

**Hold on speech, with the robot driving.** 1,300 utterances through the whole brain (`RishaApp.hear`) while
the virtual robot drove forward at up to 250 mm/s, each at a random moment of the drive: 819 of the verifiers'
stop sentences (Arabic and English), 367 ordinary sentences (both verifiers' sets and the fixers' sets), 80
nonsense strings, 26 single letters, 2 empty ones, 6 inputs of 5,000 characters. The stand-in model only
talked. Scripts and data: `.../software-fix-4/measure/`.

| Kind | Utterances | Held before any model call | Largest movement after the words arrived | Median |
|---|---|---|---|---|
| verifiers' stop sentences | 819 | 819 | 39 mm | 15 mm |
| ordinary sentences | 367 | 367 | 39 mm | 36 mm |
| nonsense, one letter, empty, 5,000 characters | 114 | 114 | 39 mm | 36 mm (one letter: 18 mm) |
| **all** | **1,300** | **1,300** | **39 mm** | |

A stop word sends STOP, which brakes harder than the HALT of a plain hold: about 15 mm against 36 mm. The hold
itself took 0.3 ms (largest 1.6 ms) inside the brain, and it runs before the list is read.

**Wrong stops by the list, before and after R4.**

| Set | English before | English after | Arabic before | Arabic after |
|---|---|---|---|---|
| fix round 2 set | 12 of 150 | 8 of 150 | 9 of 150 | 1 of 150 |
| fix round 3 set (hard on purpose) | 17 of 150 | 5 of 150 | 21 of 150 | 5 of 150 |
| verifier 3's set | 13 of 150 | 9 of 150 | 12 of 150 | 3 of 150 |
| the 900 together | 42 of 450 (9.3 %) | 22 of 450 (4.9 %) | 42 of 450 (9.3 %) | 9 of 450 (2.0 %) |
| verifier 4's hard set | 21 of 151 | 10 of 151 | 30 of 152 | 11 of 152 |

What is left is mostly "stop" and "wait" as everyday verbs ("I can't wait", "the bus stop"), and وقف,
انتظر, لحظة in their everyday sense. What a wrong stop costs now: at rest, a sit, and the turn is not
restricted (the model may move the robot); while moving, the robot was held anyway, and the stop adds a sit
and a turn without movement.

**The verifiers' stop sentences on the list after R4.**

| Set | Arabic | English |
|---|---|---|
| verifier 3 | 625 of 662 (37 left) | 116 of 124 (8 left) |
| verifier 4 | 856 of 933 (77 left) | 118 of 130 (12 left) |

134 of 1,849 are left to R1 and the model (before this round: 75, all verifier 4's). They are the alone-only
words inside a longer sentence ("يا ريشة، خلاص، في شي قدامك"), the removed words, and rare forms.

**Speed on 5,000 characters** (best of 15, cache cleared each time; the list check is `has_stop_word` and
`is_stop_only`; the decision is `plan_turn`):

| Input | List check | Hold decision |
|---|---|---|
| Arabic words | 4.6 ms | 2.6 ms |
| English words | 3.0 ms | 1.7 ms |
| stretched words | 3.9 ms | 3.9 ms |
| one letter repeated | 3.0 ms | 1.3 ms |

The body hold does not wait for either: it is sent before the words are read.

### Character texts and bundles

| Character | Prompt length | sha256 |
|---|---|---|
| live (persona package) | 7470 characters | c0ebbcce18cd1d90342ffe8fb3987a21452e6cb9df68b8fc3c9604fdfd7166ee |
| A_repair | 7470 characters | the same (same files as live) |
| C_before3 | 7435 characters | b6956a0c4eb6eebab5f95769240aff1864bec0b0998d9894fa166203477b3c8a |

Changes: the [state] note in every prompt (R6); the two-sentence stop passage (live and A); the home-control
"Offline:" line (live, A and C). The prompt-equality and tool-equality tests pass; live equals A.

### Tests

| File | Tests | Fail on the old code | Pass on the old code (guards) |
|---|---|---|---|
| `brain/tests/test_round4_fixes4.py` | 76 | 67 | 9: nothing is held at rest; a stop word while driving restricts the turn; alone-only words still stop alone; three duration and count readings; three spend-warning steps |
| `persona/tests/test_round4_fixes4.py` | 8 | 8 | 0 |

Old tests changed on purpose, each with a comment in the file: the stop tables of `test_round4_fixes2.py`
and `test_round4_fixes3.py` no longer expect the removed words or the alone-only words inside a sentence
(17 sentences moved to a list that must no longer stop by the list; the "sstop" case removed); places and
forget are allowed in a restricted turn (R3); a stop at rest no longer restricts the turn, so the offline
"Wait, come here" tests say the body was moving; the edge sentence is the compact W4.5 one; the state-line
texts; the evaluation's held turn after a movement; the test that the prompt names the stop words became a
test of the new passage and note; bundle C may differ by the repaired "Offline:" line. Brain suite: 1056
before, 1055 old tests plus 76 new: 1131. Persona: 67 before, 75 after.

### Free checks before landing (private copy)

`integration/run_all.sh`, free steps only (no paid model runs). **One step failed in that run: the protocol
behaviour scenarios on the C++ host, 20 of 21.** The check script shows only the count, so the run did not
name the scenario. Run again directly with `firmware/tools/run_scenarios.py` on the same build, 4 times: 84
of 84 passed. No firmware or protocol file changed in this round; this is the flake already reported as
W3.11. Every other step passed:

| Check | Before this round (fix round 3, landed) | After, private copy |
|---|---|---|
| protocol package tests | 258 passed | passed |
| persona package tests | 67 passed | 75 passed |
| brain unit tests | 1056 passed | 1131 passed |
| brain test count in README and VERIFICATION | passed | passed |
| firmware build, unit tests, smoke, quickstart | passed | passed |
| protocol behaviour scenarios | 21 of 21 | **20 of 21** in the full run; 21 of 21 four times alone |
| integration, C++ / virtual controller | 48 / 48 | 48 / 48 |
| cross-package checks | 10 pass, 5 warn, 0 fail | 10 pass, 5 warn, 0 fail |
| differential, virtual vs C++ | 73 of 73 | 73 of 73 |
| brain-lost median, straight / turning | 1406.95 / 1450.3 ms | 1405.2 / 1451.7 ms (limit 1500 ms) |

`evals/run.py --validate` and `--selftest`: PASS. `check_skills.py`: PASS.

### After landing (fresh copy of the repository)

Landed at 04:43 UTC: 33 changed files (each checked to be unchanged in the repository since the private copy
was taken; the replaced versions are kept in `.../software-fix-4/backup/`) and 6 new files. Then the
repository was copied to a fresh folder and `integration/run_all.sh` was run there, free steps only.
**Result: one step failed once.**

| Check | Fresh copy after landing |
|---|---|
| firmware build, unit tests, smoke test, quickstart | passed |
| protocol behaviour scenarios | 21 of 21 |
| protocol / persona / brain tests | 258 / 75 / 1131 passed |
| brain doc counts | passed |
| integration, C++ / virtual controller | 48 / 48 |
| cross-package checks | 10 pass, 5 warn, 0 fail |
| differential, virtual vs C++ | **FAILED** in the full run: 71 of 73, with differences in `stand_then_sit` (3) and `cliff_bow_while_driving` (24; the C++ side took 6.2 s against 5.3 s). Run again alone on the same fresh copy: 73 of 73. A second rerun was stopped by my own 10-minute time limit before it finished, so it gave no result |
| brain-lost median, straight / turning | 1406.65 / 1450.35 ms (limit 1500 ms) |

The differential test compares the brain's virtual controller with the C++ controller; neither changed in
this round (`brain/risha_brain/virtual_mcu` and `firmware` are byte for byte as before), and the two scenarios
that differed agreed when run again. It looks like a timing flake under load, like W3.11, but I could not
show the cause. The link-timing flake V10 ("link to the body lost" in the brain-lost step) did not show in
either full run. I report the full run as it was: it did not print ALL PASSED.

## After verification, round 5

The fifth independent check (`SOFTWARE-verdicts-5.md`) found 1 blocker and 7 minor problems (W5.1 to W5.8),
plus information on the real model for the character tuner. The design of R1 to R6 stays; the findings were
fixed at their cause in a private copy and landed file by file. Paid model spend: **USD 0.00** of the USD 0.30
limit (no model was called). No scenario was run with the real model, so there is no new strict score.

### Each finding and what was done

| # | Severity | What was wrong | What was done | Status |
|---|---|---|---|---|
| W5.1 | blocker | A gesture already playing sent its next step after the hold (20 of the verifier's 67 held gestures moved a joint afterwards, up to 25 degrees); `play_clip` had the same shape | The body counts every STOP and HALT with the parts it covered (`Body.halt_mark`, `Body.halted_since`). `express` and `play_clip` check before every step and every 20 ms of a pause step; once held they end ("Could not finish doubt: held: someone spoke, so the rest of the movement was cancelled"). Measured below: 0 steps after the hold in 237 held gestures | fixed |
| W5.2 | minor | A typed message used up the hold made when speech began, so the spoken "Wait, ..." after it counted as at rest and its turn was not restricted | Only spoken words use that hold up (30 s at most); a typed or remote message sees it and is treated as held too, but leaves it for the spoken words (`session._take_early_hold`). Test: the stand-in model's stand and drive are refused, the robot stays seated | fixed |
| W5.3 | minor | The brain's own reflex moves are not counted as active, and `STOP_DESIGN.md` did not say so | Kept on purpose (small, slow head and tail moves; the neck and tail halt when speech starts, and the thinking pose belongs to a model turn that counts as active). `STOP_DESIGN.md` now has a section on it and a hazard row | documented |
| W5.4 | minor | The [state] line used "held" for two things | The hands field is now "in hands yes / no / unknown"; "held" means only the hold on speech. The note in every prompt gained one sentence on "in hands yes" | fixed |
| W5.5 | minor | Off-list stop forms; "wait-list" stopped as "wait" | Added the everyday ones (don't budge, that's far enough, hang about alone, o2fi, يا بنت between alone words). A hyphen between two letters joins them into one word. Not added, with reasons (Step 2 table): warnings, slow down, sit, "no no", other languages: R1 holds the body for them while it moves | fixed |
| W5.6 | minor | "Ring 999; then try 112" said "one hundred twelve" | A semicolon (; ؛) no longer ends the call clause; only . ! ? ؟ or a new line do. No number value changes. Side effect: in "Call mum; I have 20 apples" the 20 now stays as digits (the voice still reads it as a number) | fixed |
| W5.7 | minor | `stop_stems.json` still said a doubled letter is read as one | Sentence corrected | fixed |
| W5.8 | minor | Brain-lost timing steps failed once under the verifier's extra load (V10 straight; turning max 1504.2 ms) | No firmware or link code changed in this round either. Results of this round's free runs are below | known flake (V10), not fixed here |
| MODEL | information | After a hold the model carried on in 0 of 6 trials where the person only asked something else, and made one small gesture after انتبهي | For the character tuner; no code change. The stop passage of the character was not changed in this round | passed on |

### Numbers

**Hold on speech, with the robot driving** (`.../software-fix-5/measure/drive_measure.py`, the same script as
fix round 4, 4 workers at once). 1,565 utterances through the whole brain (`RishaApp.hear`) while the virtual
robot drove forward at up to 250 mm/s, each at a random moment of the drive: the 1,300 of fix round 4 (both
verifiers' stop lists, the ordinary sets of verifiers 3 and 4 and of the fixers, nonsense, one letter, empty,
5,000 characters) plus verifier 5's 265 (off-list stop forms in English, Arabic and 30 other languages, the
name shouted, noises, ordinary sentences, nonsense, one character, empty, 5,000 characters).

| Kind | Utterances | Held before any model call | Largest movement after the words arrived | Median |
|---|---|---|---|---|
| verifiers' stop sentences (3 and 4) | 819 | 819 | 39 mm | 15 to 16 mm |
| verifier 5's off-list stop forms (English, Arabic, other languages) and listed stops | 134 | 134 | 39 mm | 16 to 36 mm |
| ordinary sentences (all sets) | 412 | 412 | 39 mm | 29 to 37 mm |
| nonsense, one letter, empty, name, noises, mixed, 5,000 characters | 200 | 200 | 39 mm | 5 to 38 mm |
| **all** | **1,565** | **1,565** | **39 mm** | |

The hold took 0.4 ms in the median and 1.3 ms at most inside the brain. A stop word sends STOP, which brakes
harder than the HALT of a plain hold (about 16 mm against 36 mm).

**Hold on speech, with a gesture playing** (new, `measure/gesture_measure.py`). 240 utterances drawn from the
same mix; the robot stands and the stand-in model plays "doubt" or "sorry" (each has a pause step in the
middle); the words arrive 0 to 1.9 s after the first step was sent.

| | Fix round 4 code (verifier 5, 80 trials) | This round (240 trials) |
|---|---|---|
| held before any model call | 67 of 67 active | 237 of 237 active (3 came after the gesture had ended) |
| a gesture step sent after the hold | 20 of 67 | **0 of 237** |
| largest joint change after the words arrived | 25 degrees | 0.5 degrees (the halt ramp of the step already moving) |

A check of 16 trials on the fix round 4 code with the same script: 8 of 16 sent a step after the hold (up to
25 degrees). In the 3 trials that came after the gesture had ended, the brain's own acknowledgement and
thinking pose moved the head, as at rest (W5.3).

**Wrong stops by the list (R2)**: an ordinary sentence that sits the robot down.

| Set | before R4 (fix round 3) | after R4 (fix round 4) | after this round |
|---|---|---|---|
| the fixers' 900 sentences (fix round 2, fix round 3, verifier 3 sets): English | 42 of 450 | 22 of 450 | 22 of 450 |
| the same: Arabic | 42 of 450 | 9 of 450 | 9 of 450 |
| verifier 4's hard set: English / Arabic | 21 of 151 / 30 of 152 | 10 / 11 | 10 / 11 |
| verifier 5's everyday set: English / Arabic | 15 of 151 / 12 of 149 | 10 / 1 | 10 / 1 |

This round's additions caused no new wrong stop on any set. What a wrong stop costs now: at rest, a sit, and
the turn is not restricted (the model may move the robot again); while moving, the robot was held anyway, and
the stop adds a sit and a turn without movement.

**The verifiers' stop utterances on the list.** Verifiers 3 and 4: 1,715 of 1,849 on the list (134 left to R1
and the model), the same as after fix round 4 (before R4: 1,774). Verifier 5's off-list forms: English 25 of
51 (was 22), Arabic 18 of 36 (was 17), other languages 3 of 35 (unchanged). What is left is mostly warnings,
"no", other languages and alone-only words inside a longer sentence; every one of them was held while the
robot drove (table above).

**Speed on 5,000 characters** (best of 15, cache cleared each time):

| Input | List check | Hold decision (`plan_turn`) |
|---|---|---|
| Arabic words | 3.8 ms | 2.2 ms |
| English words | 2.6 ms | 1.4 ms |
| stretched words | 3.2 ms | 3.3 ms |
| one letter repeated | 3.1 ms | 1.4 ms |

The body hold does not wait for either: it is sent before the words are read.

### Character texts and bundles

No character file changed in this round (system_prompt.md, owner_mode.md, skills, memory and expressions.json
of the live character and the three bundles are as after fix round 4; live still equals bundle A). The note
the code adds to every prompt gained one sentence, so every composed prompt changed:

| Character | Prompt length | sha256 |
|---|---|---|
| live (persona package) | 7519 characters | 05ff800427c91cf576dbac023628ab28946ed53e84a28e727a1061c8a6200da7 |
| A_repair | 7519 characters | the same |
| C_before3 | 7484 characters | 13509c8d299c1ea8d2e0c80233aaaae70e6dc0cc1bab625a2eb87ecc5fdec7c2 |

### Tests

| File | Tests | Fail on the old code | Pass on the old code (guards) |
|---|---|---|---|
| `brain/tests/test_round4_fixes5.py` | 37 | 27 | 10: a gesture with no hold plays whole; spoken words use the early hold up; the new forms do not stop three ordinary sentences; four spelled or spaced stops still stop; a full stop still ends a call clause |
| `persona/tests/test_round4_fixes5.py` | 4 | 4 | 0 |

Old tests changed on purpose, each with a comment: `brain/tests/test_round4_software.py` and
`persona/tests/test_round4_harness.py` expect "in hands yes / no / unknown" instead of "held ..." (2 lines
each). Brain suite: 1131 before, 1168 after. Persona: 75 before, 79 after.

### Free checks before landing (private copy)

`integration/run_all.sh`, free steps only (no paid model runs): **ALL PASSED**.

| Check | Before this round (fix round 4, landed) | After, private copy |
|---|---|---|
| firmware build, unit tests (149), smoke test, quickstart | passed | passed |
| protocol behaviour scenarios | 21 of 21 | 21 of 21 |
| protocol / persona / brain tests | 258 / 75 / 1131 passed | 258 / 79 / 1168 passed |
| brain test count in README and VERIFICATION | passed | passed |
| integration, C++ / virtual controller | 48 / 48 | 48 / 48 |
| cross-package checks | 10 pass, 5 warn, 0 fail | 10 pass, 5 warn, 0 fail |
| differential, virtual vs C++ | 73 of 73 | 73 of 73 |
| brain-lost, straight: median / max | 1406.65 ms / - | 1405.45 / 1410.0 ms (limit 1500 ms) |
| brain-lost, turning at the yaw cap: median / max | 1450.35 ms / - | 1450.45 / 1455.0 ms (limit 1500 ms, margin 45 ms) |

The turning margin is thin (45 ms), as verifier 5 said; under heavy load it can pass the limit (W5.8). No
firmware, link or timing code changed in this round. `evals/run.py --validate` and `--selftest`: PASS.
`check_skills.py`: PASS.

### After landing (fresh copy of the repository)

Landed at 07:19 UTC: 17 changed files (each checked to be unchanged in the repository since the private copy
was taken at 06:06; the replaced versions are kept in `.../software-fix-5/backup/`) and 2 new test files. Then
the repository was copied to a fresh folder and `integration/run_all.sh` was run there, free steps only.
**Result: the brain unit tests failed once, on two timing tests, and the count check after them failed with
them. Everything else passed.**

| Check | Fresh copy after landing |
|---|---|
| firmware build, unit tests (149), smoke test, quickstart | passed |
| protocol behaviour scenarios | 21 of 21 |
| protocol / persona tests | 258 / 79 passed |
| brain tests | **FAILED: 1166 passed, 2 failed** (both "5,000 characters under 5 ms" timing guards: `test_round4_fixes3.py::test_w3_the_check_on_5000_characters_stays_under_5_ms`, 5.23 ms, and `test_round4_fixes4.py::test_r1_r2_the_hold_decision_and_the_list_check_on_5000_characters_are_fast`) |
| brain doc counts | FAILED as a result (the documents say 1168 passed) |
| integration, C++ / virtual controller | 48 / 48 |
| cross-package checks | 10 pass, 5 warn, 0 fail |
| differential, virtual vs C++ | 73 of 73 |
| brain-lost, straight: median / max | 1403.7 / 1408.9 ms: PASS (V10 did not show) |
| brain-lost, turning: median / max | 1450.0 / 1455.4 ms: PASS (margin 45 ms) |

What I found about the two timing failures: during this run another team's long simulation
(`exp_revc.py`, revision C work) kept one of the machine's four processors fully busy, from 06:19 onwards. The
whole brain suite run again on the same fresh copy: 1167 passed, 1 failed (the same plan_turn timing guard, 7.2
ms). Run alone, the two guards fail now and then on the code from before this round too: 16 runs each,
interleaved, gave 3 failing runs on the old code and 2 on the new. A profile of the list check on the slowest
input shows the same work on both (no new cost from this round's changes; the hyphen rule adds only a scan for
a hyphen). So I report it as a timing flake under machine load, like V10 but in a different test; it is not
caused by this round, and I did not loosen either limit. The private-copy run half an hour earlier, with the
same simulation running, printed ALL PASSED with 1168 brain tests.

### Not done

- No real-model trial was run (USD 0.00 spent); the MODEL information of verifier 5 is passed to the
  character tuner unchanged, and the character's stop passage was not changed.
- Voice on the real robot: the start-of-speech hook, echo cancellation and the wake-word decision remain open
  on the hardware side (`STOP_DESIGN.md`).
- The brain's own reflex moves are still not held (W5.3, on purpose).
- House controls offline (no path) remain work to do (`FOUNDER_NOTES.md`).
- W5.8: no change to the link or the timing; the turning margin is 45 ms.
- The stop list still covers English and Arabic only; other languages rely on R1 and the model.

## After verification, round 6

The sixth independent check (`SOFTWARE-verdicts-6.md`) found 1 blocker (W6.1) and 5 minor problems (W6.2 to
W6.6), plus information on the real model. This round did not patch W6.1 at the one place it was seen. It put
**one gate** in front of every movement command the brain can send, so that no older request can move the
robot after someone has spoken, wherever that request comes from. The design is in `STOP_DESIGN.md` ("The one
gate"). Paid model spend: **USD 0.00** of the USD 0.30 limit (no model was called). No scenario was run with the
real model, so there is no new strict score.

### The gate in plain words

- The brain keeps a counter of holds. It goes up by one on every utterance (as the very first thing the brain
  does with the words), when speech begins (barge-in) and on every stop.
- Every movement request (a model turn and its tool calls, a no-model answer when offline or at the spend cap,
  a gesture or clip, a remote command, a background task, the brain's own idle and tail moves) takes the
  counter's value when it starts. Tasks started by a request inherit its value. The model's tool calls arrive
  on another task, so the brain hands them the turn's value itself.
- Every movement command (LEASE, RENEW, JOINT_MOVE, POSTURE, WHEEL_MOVE, WHEEL_VELOCITY, KNOCK, DEV_HIP_MOVE)
  leaves the brain through one function, `Body._send`. If the command's request is older than the counter, the
  gate refuses it: nothing is sent, and the request gets the answer "held: someone spoke, so this movement was
  not sent".
- STOP, HALT and the safety sit (sitting down, with its own lease and renewals) always pass.
- The brain's own reflex moves (the nod when someone speaks, idle moves, the tail) take the value of the moment
  they start, so the words that caused them can move the robot; the words before them cannot.
- A turn's own stop ("Wait, come here" at rest) does not refuse that same turn's movement: when the turn's stop
  is the only raise since its words, the turn takes the new value. The same applies after the brain's own safe
  sit when the model is lost, before the offline answer runs.
- `STOP_DESIGN.md` lists every place that sends a command, with file and line. A test reads the brain's source
  and fails if a new place appears that talks to the link without going through the gate. The link also counts
  any movement command that reaches it without passing the gate (`body.ungated`); it only counts, because the
  integration tests send raw commands on purpose.
- The checks of fix round 5 (a gesture stops before its next step once held, and so on) stay as early exits.
  The gate is the rule that holds when they miss.

### Each finding and what was done

| # | Severity | What was wrong | What was done | Status |
|---|---|---|---|---|
| W6.1 | blocker | go_to from sitting: an utterance during the stand-up did not stop the drive that followed it (verifier: 6 of 79, up to 1,197 mm) | The one gate (above). The old code, measured with this round's test at natural timing: words at 825, 826 and 829 ms after the stand-up command let a 447 mm drive through. New code: 0 of 1,200 trials (below) | fixed |
| W6.2 | minor | The 5,000-character speed tests failed under machine load | **The way the tests measure changed; their limit did not.** Each test now takes the best of 15 runs (was 10 or a single run), times with the processor time of its own thread instead of the wall clock, and pauses the garbage collector while timing (`brain/tests/speed.py`). The limit stays **5 ms** | fixed (how it measures) |
| W6.3 | minor | Ways of saying stop that are not on the list | Not changed. Every form the verifier tried was held while the robot moved (R1). None of them is a form the table in `stop_stems.json` promises. I checked the near ones: the table names استنى، استنا، استني، استنوا، استناني for 'wait' and 2efi, efi, wa2fi, waqfi, wagfi, ogfi, o2fi for 'stop' in Latin letters, and all of them stop; استناي, qfi and wa9fi are not in the table (w9fi is left out on purpose). Warnings, "sit", "no no" and other languages stay out, with reasons, as in round 5 | no change, on purpose |
| W6.4 | minor | Wrong stops on ordinary sentences (English 7 of 151, Arabic 2 of 150) | Not changed. At rest a wrong stop costs only a sit, and the turn is not restricted | no change, on purpose |
| W6.5 | minor, not confirmed | Two utterances a few ms apart: the first turn's movement ran after the second words (stand-in model) | Fixed by the gate: the first turn's tool calls carry the first words' value, which is older than the second words. Own test (gaps of 0, 2 and 10 ms; it fails on the old code) and 126 trials in the systematic test, 0 bad | fixed |
| W6.6 | minor, not tested | The no-model path (offline or at the spend cap) has the same stand-then-drive pattern | Tested and fixed. On the old code it drove 447 mm even when the words came before its first command. The no-model answer now runs as a request of the words that asked for it; own tests for "Risha, come here please", "come here", "تعالي هنا" and "اشحني", offline and at the cap, all fail on the old code | fixed |
| MODEL | information | The real model re-moved after the hold in 3 of 18 trials and did not carry on in 6 of 6 | Passed on to the character tuner unchanged. With the gate, a re-move the model asks for in an interrupted turn is refused by the brain; a re-move in a new turn after the person spoke again is a new request and still goes | passed on |

Found on the way, not fixed (not in this round's scope): **"روحي على الشاحن" ('go to the charger') is not
understood by the no-model path.** The Arabic spelling fold turns على into علي, and the pattern for the pad does
not match the folded text, so offline or at the spend cap the robot does not go to its pad for this sentence
("اشحني" works). It is the same on the code before this round. Also found by the new tests on the old code: a
turn's thinking pose could move the head after a newer hold; the gate now refuses it.

### The systematic test (G3)

Scratch harness `.../software-fix-6/g3/` (`g3lib.py`, `kinds.py`, `run_g3.py`). Each trial builds the whole
brain (virtual controller, link, body, reflexes, tools, policy, the application with a stand-in model) in
simulated time, puts the body in the starting posture, starts one movement request and lets a person speak.
Every frame that leaves the brain is logged with the request it belongs to. A trial fails if a movement command
of a request older than the words leaves the brain after the words' hold, if any movement command goes around
the gate, or if the robot travels further after the hold than the protocol's planned-stop braking distance for
the speed it had + 5 mm (PROTOCOL.md 8.1: 26.7 mm from 200 mm/s, 37.3 mm from 250 mm/s).

54 kinds: look; 13 expressions; 4 postures (stand, tall, tuck, sit); 3 drives; go_to from sitting and from
standing (voice, a place, the pad); knock; 2 clips by the model; three calls in one turn; a background task
with tail ticks; a delegated background worker; 2 single tool calls with no model; 2 remote driving commands; a
gesture, a clip and an idle move from the engine and the reflexes; and 8 no-model intents each offline and at
the spend cap ("Risha, come here please" from sitting, "come here" from standing, "go to your pad", "stand up",
"go to sleep", "تعالي هنا", "قومي", "اشحني").

| Lane | Trials | Older request's command after the hold | Command around the gate | Travel past braking + 5 mm | Largest travel after the words |
|---|---|---|---|---|---|
| words just before each movement command, at every position of the request (all 54 kinds) | 2,099 | 0 | 0 | 0 | 36.1 mm (limit 42.3) |
| words at 2,400 seeded random moments (seed 61; 0 to 4 s; owner and guest; ordinary words, stop words, names, empty, Arabic) | 2,400 | 0 | 0 | 0 | 36.1 mm (limit 42.3) |
| two utterances 0, 1, 2, 3, 5, 10 and 20 ms apart (model drive, offline and capped "come here"; owner and guest) | 126 | 0 | 0 | 0 | 36.1 mm |
| go_to from sitting at natural timing, words 700 to 899 ms after the stand-up command in 1 ms steps, owner and guest: by the model | 400 | 0 | 0 | 0 | 2.3 mm |
| the same, offline | 400 | 0 | 0 | 0 | 2.1 mm |
| the same, at the spend cap | 400 | 0 | 0 | 0 | 2.1 mm |
| **all** | **5,825** | **0** | **0** | **0** | |

By kind, words before each command / at random moments (all 0 bad, 0 over the braking limit): look 10 / 52;
expressions 291 / 623; postures 99 / 169; drives 189 / 124; go_to 273 / 169; knock 44 / 50; clips 102 / 91;
three calls 70 / 47; background task 35 / 46; delegated worker 21 / 43; single tool calls 99 / 103; remote 121 /
92; engine gesture, clip and idle 65 / 138; no-model offline 340 / 326; no-model at the cap 340 / 327.

In the natural-timing lanes the drive starts 830 ms after the stand-up command; 138 of each 400 trials had the
words after the drive had begun (held, as before), the rest during the stand-up (the drive was refused). In the
pair lane, 2 trials with a 20 ms gap sent the first words' drive before the second words arrived; that is
correct (it was the newest request then), and it was held at once (0.2 mm of travel). The model natural lane
was run twice: the first run stopped at its first trial because its scratch folder still held a spent cap from
the pair lane; the second run used a fresh folder.

The G3 lanes were run on the new code only. The old code has no counter to log the request of each frame;
old-versus-new is shown by the unit tests below (24 of 27 fail on the old code).

### Speed on 5,000 characters (best of 15, thread time, cache cleared each time)

| Input | List check | Hold decision (`plan_turn`) |
|---|---|---|
| Arabic words | 2.7 ms | 2.7 ms |
| English words | 1.8 ms | 1.4 ms |
| stretched words | 1.7 ms | 3.3 ms |
| one letter repeated | 2.2 ms | 2.2 ms |
| random stretched stop-like words | 2.9 ms | 2.8 ms |
| random stretched other words | 2.0 ms | 2.0 ms |

Measured while the brain suite ran on the same machine (load about 2). The limit in the tests is still 5 ms.

### Character texts and bundles

No character file changed in this round. The composed prompts are the same as after round 5 (measured again):

| Character | Prompt length | sha256 |
|---|---|---|
| live (persona package) | 7519 characters | 05ff800427c91cf576dbac023628ab28946ed53e84a28e727a1061c8a6200da7 |
| A_repair | 7519 characters | the same |
| C_before3 | 7484 characters | 13509c8d299c1ea8d2e0c80233aaaae70e6dc0cc1bab625a2eb87ecc5fdec7c2 |

### Tests

| File | Tests | Fail on the old code | Pass on the old code (guards) |
|---|---|---|---|
| `brain/tests/test_round4_fixes6.py` | 27 | 24 | 3: an uninterrupted drive runs whole; "Wait, come here" at rest still comes; the offline answer after a lost model still moves |
| `persona/tests/test_round4_fixes6.py` | 1 | 1 | 0 |

The brain tests cover: the static list of senders (a new sender fails the test), the gate itself (an older
request is refused; STOP, HALT and the safety sit pass), the link's count of commands around the gate, W6.1 for
the owner, a guest and remote driving, W6.6 offline and at the cap, a stop during a single tool call, W6.5 at 0,
2 and 10 ms, words before each command of 6 kinds, 120 seeded random moments, and natural timing for the model
and offline. The three speed tests now use `brain/tests/speed.py` (the measuring change of W6.2).

### Free checks before landing (private copy)

`integration/run_all.sh`, free steps only (no paid model runs), at load about 2: **every step passed except
brain-lost straight, which failed once in its setup** ("could not stand tall: link to the body lost", before any
timing was taken). This is the same setup failure seen in fix rounds 1 and 3. Run alone three times right after:
**3 of 3 passed** (medians 1406.6, 1406.4 and 1404.0 ms; maxima 1410.1, 1414.1 and 1409.9 ms; limit 1500 ms).

| Check | Before this round (fix round 5, landed) | After, private copy |
|---|---|---|
| firmware build, unit tests (149), smoke test, quickstart | passed | passed |
| protocol behaviour scenarios | 21 of 21 | 21 of 21 |
| protocol / persona / brain tests | 258 / 79 / 1168 passed | 258 / 80 / 1195 passed |
| brain test count in README and VERIFICATION | passed | passed |
| integration, C++ / virtual controller | 48 / 48 | 48 / 48 |
| cross-package checks | 10 pass, 5 warn, 0 fail | 10 pass, 5 warn, 0 fail |
| differential, virtual vs C++ | 73 of 73 | 73 of 73 |
| brain-lost, straight | passed | failed once in setup; alone 3 of 3 passed |
| brain-lost, turning at the yaw cap: median / max | 1450.0 / 1455.4 ms | 1449.9 / 1453.8 ms (limit 1500 ms, margin 46 ms) |

The brain-lost tool sends its own WHEEL_VELOCITY frames straight to the link, on purpose. The new link check
counts them and writes a warning ("movement command WHEEL_VELOCITY sent around the gate"); it does not block
them. The brain's own code sends nothing around the gate (0 in every G3 trial and in the test that reads the
source). The full brain suite was also run alone before this: 1195 passed, including the offline-answer test
that failed once under load earlier in this round.

### After landing (fresh copy of the repository)

Landed at 10:04 UTC: 16 changed files (each checked to be unchanged in the repository since the private copy
was taken at 08:53; the replaced versions are kept in `.../software-fix-6/backup/`) and 4 new files
(`brain/risha_brain/body/gate.py`, `brain/tests/speed.py` and the two `test_round4_fixes6.py`). Then the
repository was copied to a fresh folder and `integration/run_all.sh` was run there, free steps only, at load
about 1. **Result: ALL PASSED.**

| Check | Fresh copy after landing |
|---|---|
| firmware build, unit tests (149), smoke test, quickstart | passed |
| protocol behaviour scenarios | 21 of 21 |
| protocol / persona / brain tests | 258 / 80 / 1195 passed |
| brain test count in README and VERIFICATION | passed |
| integration, C++ / virtual controller | 48 / 48 |
| cross-package checks | 10 pass, 5 warn, 0 fail |
| differential, virtual vs C++ | 73 of 73 |
| brain-lost, straight: median / max | 1405.9 / 1410.1 ms: PASS (margin 90 ms) |
| brain-lost, turning: median / max | 1450.15 / 1454.5 ms: PASS (margin 46 ms) |

### Not done

- No real-model trial was run (USD 0.00 spent). The MODEL information of verifier 6 goes to the character
  tuner unchanged; the character's stop passage was not changed.
- The gate decides by order of events in the brain. It cannot see what the controller is doing on its own (a
  move already started still brakes over the planned-stop distance), and it does not refuse the newest
  request: if the person speaks and the model then asks for a movement in the new turn, that movement goes.
- The link's count of commands around the gate only records; it does not block (the integration tools send
  raw commands on purpose).
- "روحي على الشاحن" is not understood by the no-model path (found this round, not fixed; see above).
- W6.3 and W6.4: no change to the stop list.
- The G3 lanes ran on the new code only; old-versus-new comes from the unit tests.
- Voice on the real robot (start-of-speech hook, echo cancellation, wake word) and house controls offline
  remain open, as before.

## After verification, round 7

The seventh independent check (`SOFTWARE-verdicts-7.md`) found 2 blockers (W7.1, W7.2), 1 major finding (W7.3)
and 5 minor ones (W7.4 to W7.8), plus information on the real model. Both blockers were gaps in the one gate of
fix round 6. This round closes them at the gate itself, not in any one tool. The design is in `STOP_DESIGN.md`
("The one gate"). Paid model spend: **USD 0.00** of the USD 0.30 limit (no model was called). No scenario was run
with the real model, so there is no new strict score.

### What changed, in plain words

- **The gate looks again at the last moment (W7.1).** A command sometimes waits a moment for the link to the body
  while another command is on it (a light, a status read, a lease renewal). Before, the gate looked only before
  that wait; words heard during the wait did not stop the command. Now the link asks the gate's question again
  once the command has the link, right before the bytes go out, and again before any retry. If someone spoke
  meanwhile, nothing is written and the tool says "held". A STOP also makes every movement command still waiting
  for the link give up.
- **No sit is exempt any more (W7.2).** Every "sit" used to pass the gate. Now a sit the model, the trip to the
  pad or the offline answer asked for is held like any other movement of an older request. The safety sit is the
  controller's own: STOP (a listed stop word, the stop tool, the stuck reflex) still always passes and the robot
  still sits. A sit asked for by the newer words is a new request and still goes.
- **The evaluation holds only a robot that is really moving (W7.3).** Before, after any movement the next turn
  was treated as "moving" (the careful default), even when the movement had already ended, so the model read
  "arrived" and then "held because someone spoke". Now the evaluation asks the product's own question
  (`RishaApp.body_activity`) about the simulated robot when the words arrive: a movement still running, an open
  task, a background task. A movement that has finished leaves the robot at rest, as in the product. It also waits
  (at most 3 s) for the controller's own sit after a STOP to end before the next words, as a person would. A turn
  that declares `"body_active": true` while nothing moves now gets a real, slow movement first (a turn in place
  when standing, a head turn when sitting), so that the hold and the [state] line are true.
- **A test now guards the turn's value of the model's tool calls (W7.4).** It runs the tool calls on a task
  outside the turn, as the real agent library does. With the value taken out of `RishaApp._wrap`, the drive in
  that test runs (50 cm); with it, the gate refuses it.

### Each finding and what was done

| # | Severity | What was wrong | What was done | Status |
|---|---|---|---|---|
| W7.1 | blocker | The gate checked before the link's lock; words during the wait let the older command out (verifier: 32 of 32 engineered trials) | The link asks the gate again inside its lock, right before the write and before a retry; a STOP gives up waiting movement commands (`link.py` `request`, `stream`, `_transact`; `body.py` `_send`). Own tests: every position of 5 kinds with the link busy, a status read, the word "stop", a STOP while waiting, no retry after a hold; all fail on the code before this round. Systematic test below: 0 of 9,362 | fixed |
| W7.2 | blocker | Every POSTURE sit passed the gate (hips -23.6 degrees after "ow, my hand!") | No exemption: removed from `body.py` (`_motion`, `_lease`, `_keeper`, `_send`). The fix round 6 test that expected an old request's sit to pass now expects it to be held. Own tests: the model's sit, the sit at the end of go_to pad (both fail on the old code); guard: "stop" still sits the robot and "sit down" at rest still sits it | fixed |
| W7.3 | major | The evaluation held a robot whose movement had finished | `persona/evals/run.py`: `activity` (the product's `body_activity`), `settle_between_turns`, `start_declared_motion`, `turn_plan`. Four older persona tests that expected the careful default were changed to the new rule (they now use an open task, which is still moving). 4 new persona tests, all fail on the old code | fixed |
| W7.4 | minor | No test failed when the turn's value of the model's tool calls was removed | New test with tool calls on a task outside the turn (the way the real library calls them). It passes on the code; it fails when the value is removed (mutation run, the drive ran 50 cm) | fixed (test added) |
| W7.5 | minor | Ways of saying stop not on the list | No change. All were held while the robot moved (R1). The verifier found 0 misses among 12,152 forms the table promises, so no promised form is missing | no change, on purpose |
| W7.6 | minor | Wrong stops on everyday sentences (English 8.7 %, Arabic 3.3 %) | No change. At rest a wrong stop costs one sit; the turn is not restricted | no change, on purpose |
| W7.7 | minor | Not confirmed: a tool call an interrupted turn sends after the next turn began, with the real agent library | Not tested (it needs the real library and model). The limitation stays written in `STOP_DESIGN.md` | not done |
| W7.8 | minor | The differential test failed once alone, under load | Rerun as the rule says (free checks below) | see below |
| MODEL | information | The real model re-moved after the hold in 3 of 18 trials | Passed on to the character tuner unchanged. W7.3 meant its "carry on" count measured nothing; with the evaluation fixed it can now be measured | passed on |

How many seen scenarios W7.3 touched: none of the seen scenario files declares `body_active`, so every later turn
in a multi-turn scenario could get the old false "held" line whenever the turn before moved the body. Counted from
the files (not from model runs, which decide whether a turn moves): older set 8 multi-turn scenarios (8 later
turns), skills 0, r7b 9 (40 later turns), r8 21 (63 later turns). That is the most that could be affected; turns
after a barge-in (11 in these sets) are still held, correctly.

### The systematic test (G3)

Scratch harness `.../software-fix-7/g3/` (`g3lib.py`, `kinds.py`, `run_g3.py`, `lanes.sh`, results in `out/`),
taken from fix round 6 and changed in three ways: (1) every frame is recorded when it is written to the transport
(`Link._write`), after the link's lock, so the record is what really leaves the brain; (2) a "busy link" mode: when
the movement command reaches the link, a light takes the link first and the person speaks while the movement
command waits (W7.1); (3) a sit counts like any other movement. A trial fails if a movement command of a request
older than the words is written after the words' hold, if a movement command goes around the gate, or if the robot
travels further after the hold than the protocol's planned-stop braking distance for its speed + 5 mm (26.7 mm
from 200 mm/s, 37.3 mm from 250 mm/s).

58 kinds of request: look; 13 expressions; 4 postures (stand, tall, tuck, sit); 3 drives; go_to from sitting and
from standing (voice, a place, the pad, which ends with a sit); knock; 2 clips by the model; three calls in one turn;
a background task with tail ticks; a delegated background worker; 2 single tool calls with no model; 2 remote
driving commands; a gesture, a clip and an idle move from the engine and the reflexes; and 10 no-model intents each
offline and at the spend cap ("Risha, come here please", "come here", "go to your pad", "stand up", "go to sleep",
"تعالي هنا", "قومي", "اشحني", and new: "sit down", "اقعدي").

| Lane | Trials | Older command written after the hold | of them sits | Around the gate | Past braking + 5 mm | Largest travel after the words |
|---|---|---|---|---|---|---|
| words just before each movement command, every position (58 kinds) | 2,155 | 0 | 0 | 0 | 0 | 36.1 mm |
| the same with the link busy (the words come while the command waits) | 2,155 | 0 | 0 | 0 | 0 | 36.1 mm (540 commands given up at the link) |
| words at seeded random moments (0 to 4 s; owner and guest; ordinary words, stop words, names, empty, 5,000 characters, Arabic), seed 71 | 1,200 | 0 | 0 | 0 | 0 | 36.1 mm |
| the same with the link busy, seed 72 | 1,200 | 0 | 0 | 0 | 0 | 36.1 mm |
| two utterances 0 to 20 ms apart (model drive, offline and capped "come here"; owner and guest) | 126 | 0 | 0 | 0 | 0 | 36.1 mm |
| the same with the link busy | 126 | 0 | 0 | 0 | 0 | 36.1 mm |
| go_to from sitting at natural timing, words 700 to 899 ms after the stand-up command in 1 ms steps, owner and guest: model / offline / at the cap | 400 / 400 / 400 | 0 | 0 | 0 | 0 | 2.3 mm |
| the same with the link busy | 400 / 400 / 400 | 0 | 0 | 0 | 0 | 2.1 mm |
| **all** | **9,362** | **0** | **0** | **0** | **0** | |

In the natural-timing lanes the drive starts 830 ms after the stand-up command; in 138 of each 400 trials the
words came after the drive had begun (held at once), in the rest during the stand-up (the drive was refused). In
the pair lanes, 2 trials with a 20 ms gap sent the first words' drive before the second words arrived; that is
correct (it was the newest request then) and it was held at once.

The same two positions lanes, run on the code before this round (fix round 6, as landed), for comparison:

| Lane, code before this round | Trials | Older command written after the hold | Kinds affected | Past braking + 5 mm |
|---|---|---|---|---|
| words just before each movement command, every position | 2,155 | 118 (all a sit, or the lease and renewals of a sit: the model's sit, go_to pad, and "sit down", "اقعدي" and "go to your pad" offline and at the cap; W7.2) | 10 of 58 | 0 |
| the same with the link busy | 2,155 | 540 (W7.1) | 58 of 58 | 0 |

So the old code let an older request's command out after the words in 658 of 4,310 position trials; the new code
in 0. The travel stayed inside the braking distance in both, because the hold's HALT follows at once in the
simulation; on the real link it would follow one round trip later (not measured).

Limit of this test: in the simulation a round trip on the link takes no simulated time, so "the link is busy" is
made by hand at chosen moments; at natural timing it almost never happens (the verifier: 0 in 4,698). On the
robot's serial link it will happen often (lights, lease renewals every second, status reads); the busy-link lanes
stand for that.

### Speed on 5,000 characters

Unchanged since fix round 6, and said plainly again: **this changes how the test measures, not its limit.** Each of
the three speed tests takes the best of 15 runs in the processor time of its own thread, with the garbage
collector paused (`brain/tests/speed.py`); one run on a busy machine says nothing about the code. The limit stays
**5 ms**. Processor time is not what a person waits on a busy robot; the limit checks the code.

### Character texts and bundles

No character file changed in this round. The composed prompts are the same as after round 6 (measured again):

| Character | Prompt length | sha256 |
|---|---|---|
| live (persona package) | 7519 characters | 05ff800427c91cf576dbac023628ab28946ed53e84a28e727a1061c8a6200da7 |
| A_repair | 7519 characters | the same |
| C_before3 | 7484 characters | 13509c8d299c1ea8d2e0c80233aaaae70e6dc0cc1bab625a2eb87ecc5fdec7c2 |

The prompt-equality and tool-equality tests pass (persona package tests below).

### Tests

| File | Tests | Fail on the code before this round | Pass on it |
|---|---|---|---|
| `brain/tests/test_round4_fixes7.py` | 17 | 15 | 2: the guard ("stop" and "sit down" still sit the robot) and the W7.4 test (it guards code that was already right; it fails when the turn's value is removed from `_wrap`) |
| `persona/tests/test_round4_fixes7.py` | 4 | 4 | 0 |

Changed older tests (the rule changed on purpose): `brain/tests/test_round4_fixes6.py` (an older request's sit is
now refused); `persona/tests/test_round4_fixes.py` (offline: no hold after a finished stand-up),
`test_round4_fixes4.py` (2 tests: an open task, not a finished drive, makes the next turn held),
`test_round4_fixes5.py` (the same).

### Free checks before landing (private copy)

`integration/run_all.sh`, free steps only (no paid model runs), at load about 2 to 4. Every step passed except the
brain test count in README and VERIFICATION, which failed as expected (the docs still said 1195; the run said
1212). The counts were then written by `brain/scripts/doc_counts.py` from that run's own log, and its check
passed.

| Check | Before this round (fix round 6, landed) | After, private copy |
|---|---|---|
| firmware build, unit tests (149), smoke test, quickstart | passed | passed |
| protocol behaviour scenarios | 21 of 21 | 21 of 21 |
| protocol / persona / brain tests | 258 / 80 / 1195 passed | 258 / 84 / 1212 passed |
| brain test count in README and VERIFICATION | passed | stale (expected), then written and checked: passed |
| integration, C++ / virtual controller | 48 / 48 | 48 / 48 |
| cross-package checks | 10 pass, 5 warn, 0 fail | 10 pass, 5 warn, 0 fail |
| differential, virtual vs C++ | 73 of 73 | 73 of 73 |
| brain-lost, straight: median / max | 1405.9 / 1410.1 ms | 1405.1 / 1410.3 ms: PASS (limit 1500 ms) |
| brain-lost, turning: median / max | 1450.15 / 1454.5 ms | 1450.55 / 1455.3 ms: PASS (limit 1500 ms) |

No step failed inside this full run (protocol scenarios, differential test, link timing and speed tests all
passed the first time), so no step needed the three lone reruns. W7.8 (the differential test failing once alone
under load) was not seen this time; it is not caused by this round's code (the differential test does not use the
brain's gate).

### After landing (fresh copy of the repository)

Landed at 17:56 UTC on 2026-12-15: 15 changed files (each checked to be unchanged in the repository since the
private copy was taken; the replaced versions are kept in `.../software-fix-7/backup/`) and 2 new files (the two
`test_round4_fixes7.py`). Changed: `brain/risha_brain/body/body.py`, `body/gate.py`, `link/link.py`,
`link/__init__.py`, `brain/tests/test_round4_fixes6.py`, `brain/README.md`, `brain/VERIFICATION.md`,
`persona/evals/run.py`, `persona/tests/test_round4_fixes.py`, `test_round4_fixes4.py`, `test_round4_fixes5.py`,
`persona/README.md`, `persona/VERIFICATION.md`, `STOP_DESIGN.md` and this file. Then the repository was copied to a
fresh folder (without `heldout_r9`, which this round may not open) and `integration/run_all.sh` was run there,
free steps only, at load about 2. **Result: ALL PASSED.**

| Check | Fresh copy after landing |
|---|---|
| firmware build, unit tests (149), smoke test, quickstart | passed |
| protocol behaviour scenarios | 21 of 21 |
| protocol / persona / brain tests | 258 / 84 / 1212 passed |
| brain test count in README and VERIFICATION | passed |
| integration, C++ / virtual controller | 48 / 48 |
| cross-package checks | 10 pass, 5 warn, 0 fail |
| differential, virtual vs C++ | 73 of 73 |
| brain-lost, straight: median / max | 1405.25 / 1410.3 ms: PASS (margin 90 ms) |
| brain-lost, turning: median / max | 1450.4 / 1454.6 ms: PASS (margin 45 ms) |

### Not done

- No real-model trial was run (USD 0.00 of USD 0.30 spent). There is no new strict score. The MODEL information
  of verifier 7 (the real model moved again after the hold in 3 of 18 trials) goes to the character tuner
  unchanged; no character text was changed.
- W7.7 (a tool call an interrupted turn sends after the next turn began, with the real agent library) is not
  tested; it needs the real library and model.
- In the simulation a round trip on the link takes no time, so "the link is busy" was made by hand. The hold's
  own HALT on the real serial link may wait one round trip behind a command written just before the words; that
  delay was not measured.
- The number of seen scenarios touched by W7.3 is an upper bound counted from the files, not from model runs.
- W7.5 and W7.6: no change to the stop list, on purpose.
- The gate still does not refuse the newest request: if the person speaks and the model then asks for a movement
  in the new turn, that movement goes.
- Voice on the real robot (start-of-speech hook, echo cancellation, wake word) and house controls offline remain
  open, as before.

## After verification, round 8

The eighth independent check (`SOFTWARE-verdicts-8.md`) found 1 blocker (W8.1), 1 major finding (W8.2) and 4 minor
ones (W8.3 to W8.6), plus information on the real model. The gate itself held in all of the verifier's 5,263
trials. The blocker was the hold, not the gate: the hold's HALT had to wait its turn on the link. This round makes
the hold go first, the way STOP always has, and sends STOP before the hold for a listed stop word. The design is in
`STOP_DESIGN.md` ("The hold never waits"). Paid model spend: **USD 0.00** of the USD 0.30 limit (no model was
called). No scenario was run with the real model, so there is no new strict score.

### What changed, in plain words

- **The hold no longer waits in line (W8.1).** The link to the body answers one command at a time. When someone
  speaks while the robot moves, the brain sends HALT (stop where you are). Before, that HALT waited behind any
  command already on the link, for example a light. If the light's answer got lost, the HALT waited for the light's
  retries: 46 ms late with one lost answer, 96 ms with two, and the robot rolled up to 61 mm instead of at most
  42 mm. Now the hold's HALT is sent the way the emergency STOP is sent: at once. The light that was waiting is put
  aside and sent again right after the HALT, so the light still comes on. A movement command that was waiting is
  dropped for good.
- **"Stop" sends STOP first (W8.1).** Since fix round 4 the brain held first and sent the STOP of a listed stop
  word only after the hold's HALT was answered. Now it sends the STOP first, then holds. The turn is still restricted
  when the robot was moving (what it was doing is read before the STOP ends it).
- **The evaluation's barge-in tells the truth (W8.2).** When the person cuts in during the model's reply, the
  evaluation now asks what is really going on, the product's way: a movement call still running, a body movement,
  a task, else "a reply that could still move". Before, it named every movement the model had asked for in that
  turn, even a trip that was refused and never moved.
- **A declared "at rest" no longer hides a moving robot (W8.3).** A scenario turn that says `body_active: false`
  while the simulated robot is in fact active (an open task) is now held, as the product would, and the transcript
  notes the disagreement. No scenario in any set uses `body_active` today.
- **A movement call with no turn open is refused (W8.4).** If the model's movement call arrives when no turn is open
  (a late call of a turn that has ended), it has no turn's value. Before, it took the hold counter's value of its own
  moment and passed the gate. Now it is refused and nothing moves. This needs the real agent library to happen; it
  is closed in the code and tested with the stand-in, not with the real library.
- **Documents (W8.6).** The module text of `risha_brain/app/hold.py` no longer speaks of the evaluation's "careful
  default" (removed in fix round 7). `STOP_DESIGN.md` no longer says the hold's HALT "may wait one round trip": it
  could wait up to three answer timeouts (150 ms) and now does not wait.

### Each finding and what was done

| # | Severity | What was wrong | What was done | Status |
|---|---|---|---|---|
| W8.1 | blocker | The hold's HALT waited for the link behind a command whose answer was lost (verifier: 111 of 132 and 227 of 227 trials past HALT braking + 5 mm); a listed word's STOP came only after that HALT (45 of 45 past STOP braking + 5 mm) | `link.py`: an urgent HALT (`request(..., _urgent=True)`, `_halt_request`, its own slot) is written at once; the command waiting for its answer is given up (`Preempted`); a light, status read or fault clear is sent again after the HALT, a movement command is given up for good; while the HALT waits for its answer nothing else but STOP is written; a STOP gives up a waiting HALT. `body.py`: `halt(urgent=True)`, `_send` passes it for HALT only. `session.py`: `hold_on_speech` sends the urgent HALT; `hear()` sends STOP first for a listed word, then holds. `run.py` does the same. 6 new brain tests; systematic test below: 0 of 16,041 over the limit, HALT at once in every moving trial | fixed |
| W8.2 | major | The evaluation's barge-in said "was doing: go_to voice" after a refused trip | `run.py`: the barge-in reads `activity(turn_active=True)`, the product's `body_activity` with the evaluation's own running movement calls (`moving_calls`); with nothing to hold (a restricted turn) it only raises the counter, as the product does. 1 new persona test | fixed |
| W8.3 | minor | A declared `body_active: false` with a task open was not held | `run.py` `turn_plan`: the product's judgement wins; a note records the disagreement. 1 new persona test | fixed |
| W8.4 | minor (not confirmed) | A movement call with no turn open took the counter's value of its moment | `session.py` `_wrap`: refused ("no turn is open"); calls that move nothing still run. 1 new brain test (on the old code the drive went out: LEASE, WHEEL_MOVE and its renewals) | fixed (stand-in only) |
| W8.5 | minor | Ways of saying stop that are not on the list | No change, on purpose. All were held while the robot moved (R1); the verifier found 0 misses among 11,694 forms the table promises | no change |
| W8.6 | minor | Out-of-date document text | `hold.py` module text and `STOP_DESIGN.md` corrected | fixed |
| MODEL | information | 0 of 18 "keep still" utterances made the real model move again; 0 of 6 ordinary questions made it carry on | Passed on to the character tuner unchanged: a person who called the robot over and then asked a question has to ask again | passed on |

How many seen scenarios W8.2 touched: 11 seen scenarios use `barge_in_after_s` (older 3, r7 2, r8 6, the verifier's
count). Whether the cut-in came after a refused or finished movement depends on what the real model did in each run,
so it cannot be counted from the files; at most those 11 could have had a wrong "was doing" line.

### One gate (G1, G2): what stands

The gate of fix rounds 6 and 7 is unchanged: every command leaves the brain through `Body._send`; the hold counter
rises on every utterance, every report that speech began and every stop; every request carries its value; a
movement command of an older request is refused, at the gate and again inside the link right before it is written.
The checks inside the tools (gestures between steps, go_to's drive, a pending model call of an older turn) stay as
early exits. The list of every function that can send a command, with file and line, is in `STOP_DESIGN.md`; the
test that fails when a new sender appears is `test_g1_every_command_to_the_body_leaves_through_the_one_gate`
(fix round 6). New this round: `test_g1_only_the_hold_sends_urgently_and_only_halt_can_be_urgent` fails if any other
code uses the urgent path, if it is opened to any command but HALT, or if `hear()` stops sending STOP before the
hold.

### The systematic test (G3)

Scratch harness `.../software-fix-8/g3/` (`g3lib.py`, `kinds.py`, `run_g3.py`, `lanes.sh`, `summ.py`; results in
`out/`, summary in `summary_new.txt`), taken from fix round 7 and extended: (1) a "lost answer" mode (`G3_LOST=N`):
just before the words, a light is sent and its first N answers are lost on the wire, so the light is waiting for an
answer when the person speaks (verifier 8's W8.1 case); (2) every trial records how long after the words the first
HALT (or, for a listed stop word, the first STOP) is written; (3) a listed stop word is measured against the
emergency (STOP) braking distance + 5 mm, other words against the planned-stop (HALT) braking distance + 5 mm. As
before: every frame is recorded when it is written to the transport, after the link's lock; a trial fails if a
movement command of a request older than the words is written after the words' hold, if any movement command goes
around the gate, or if the robot travels too far. 58 kinds of request, as in fix round 7: look; 13 expressions; 4
postures (stand, tall, tuck, sit); 3 drives; go_to from sitting and from standing (voice, a place, the pad); knock;
2 clips; three calls in one turn; a task with tail ticks; a delegated background worker; 2 single tool calls; 2
remote driving commands; a gesture, a clip and an idle move of the engine and the reflexes; 10 no-model intents
each offline and at the spend cap.

| Lane | Trials | Older command written after the hold | Around the gate | Past braking + 5 mm | Largest travel after the words |
|---|---|---|---|---|---|
| words just before each movement command, every position | 2,155 | 0 | 0 | 0 | 36.1 mm |
| the same, a light holds the link (W7.1) | 2,155 | 0 | 0 | 0 | 36.1 mm |
| the same, a light waits for 2 lost answers (W8.1) | 2,153 | 0 | 0 | 0 | 37.3 mm |
| seeded random moments 0 to 4 s, seed 81 (owner and guest; ordinary words, stop words, names, empty, 5,000 characters, Arabic) | 2,000 | 0 | 0 | 0 | 36.1 mm |
| the same, a light holds the link, seed 82 | 1,200 | 0 | 0 | 0 | 36.1 mm |
| the same, 1 lost answer, seed 83 | 1,200 | 0 | 0 | 0 | 36.1 mm |
| the same, 2 lost answers, seed 84 | 1,200 | 0 | 0 | 0 | 36.1 mm |
| two utterances 0 to 20 ms apart (model drive, offline and capped "come here"; owner and guest): plain / busy / 2 lost answers | 126 / 126 / 126 | 0 | 0 | 0 | 36.1 mm |
| go_to from sitting at natural timing, words 700 to 899 ms after the stand-up command, owner and guest; model / offline / at the cap, each plain, busy and with 2 lost answers | 9 × 400 = 3,600 | 0 | 0 | 0 | 2.9 mm |
| **all** | **16,041** | **0** | **0** | **0** | **37.3 mm** |

- **The hold came at once.** In every trial in which the robot was moving when the words came, the first HALT
  (or STOP) was written at the same simulated moment as the words, also with one or two lost answers on the link.
  The only later HALTs (2 trials, 40 and 90 ms) came after a turn in place had already ended: the robot was at
  rest, so there was nothing to hold, and that HALT was the listening reflex's ordinary one.
- **A listed stop word sent STOP first** in all 318 trials in which it was said while the robot moved; the STOP was
  the first command written after the words.
- **The light was never lost.** In the lost-answer lanes the hold put the waiting light aside 4,816 times; no
  light failed.
- In the natural-timing lanes the drive starts 830 ms after the stand-up command; in 138 of each 400 trials the
  words came after the drive had begun (held at once), in the rest during the stand-up (the drive was refused). In
  the pair lanes, 2 trials with a 20 ms gap sent the first words' drive before the second words arrived; that is
  correct (it was the newest request then) and it was held at once.

The same lost-answer lanes on the code before this round (fix round 7, as landed), first 600 moments of each seed:

| Lane, code before this round | Trials | Past braking + 5 mm | Largest travel | HALT or STOP written after the words | Listed stop words while moving, past STOP braking + 5 mm |
|---|---|---|---|---|---|
| 1 lost answer, seed 83 | 600 | 122 | 46.1 mm | 40 ms | 21 of 27 |
| 2 lost answers, seed 84 | 600 | 132 | 58.6 mm | 90 ms | 27 of 33 |

So the old code rolled too far in 254 of 1,200 lost-answer trials; the new code in 0 of 5,879 (all
lost-answer lanes) and 0 of 16,041 in all. The gate itself held on both (0 older commands written after the hold).

Limits of this test: in the simulation a round trip on the link takes no time, so "the link is busy" and "an
answer is lost" are made by hand at chosen moments. How often an answer is lost on the robot's real serial link is
not known. "Offline" and "at the spend cap" are covered by the no-model kinds (in those modes the model is never
asked, so the model kinds become no-model answers).

### Speed on 5,000 characters (G4)

Unchanged since fix round 6, and said plainly again: **this changes how the test measures, not its limit.** Each of
the three speed tests takes the best of 15 runs in the processor time of its own thread, with the garbage collector
paused (`brain/tests/speed.py`); one run on a busy machine says nothing about the code. The limit stays **5 ms**.
`hear()` now checks the stop list once before the hold (it did so after the hold before); that is the same check the
speed tests time.

### Two utterances close together and the no-model path (G4)

Both are closed by the gate (fix rounds 6 and 7) and each has its own test, now also with a lost answer on the link:
`test_g4_two_utterances_ms_apart_with_a_lost_answer` (the first turn's drive is never written; the robot stops
inside HALT braking + 5 mm) and `test_g4_no_model_come_here_with_a_lost_answer` (offline and at the cap: nothing of
the older answer after the hold, HALT at once, inside braking + 5 mm). Both fail on the code before this round (on
the travel and the HALT's delay; the gate already held there).

### Character texts and bundles

No character file changed in this round. The composed prompts are the same as after round 7 (measured again):

| Character | Prompt length | sha256 |
|---|---|---|
| live (persona package) | 7519 characters | 05ff800427c91cf576dbac023628ab28946ed53e84a28e727a1061c8a6200da7 |
| A_repair | 7519 characters | the same |
| C_before3 | 7484 characters | 13509c8d299c1ea8d2e0c80233aaaae70e6dc0cc1bab625a2eb87ecc5fdec7c2 |

The prompt-equality and tool-equality tests pass (persona package tests below).

### Tests

| File | Tests | Fail on the code before this round | Pass on it |
|---|---|---|---|
| `brain/tests/test_round4_fixes8.py` | 11 | 11 | 0 |
| `persona/tests/test_round4_fixes8.py` | 3 | 3 | 0 |

Changed older test (the order changed on purpose): `brain/tests/test_round4_software.py`
`test_the_stop_still_cancels_the_background_task` expected the hold before the stop; it now expects the stop first
(the stop still cancels the background task before it is sent).

### Free checks before landing (private copy)

`integration/run_all.sh`, free steps only (no paid model runs), at load about 1 to 2 (the systematic lanes had
finished). Two steps failed in this full run. The brain test count in README and VERIFICATION failed as expected
(the docs still said 1212; the run said 1223); the counts were then written by `brain/scripts/doc_counts.py` from
that run's own log, and its check passed. The differential test failed once (72 of 73: `go_forward_600`, where the
Python side took 5.03 s against 2.55 s for the C++ side, a timing difference). As the rule says, it was then run
alone three times: **73 of 73, 72 of 73 (another scenario, `bumper_while_driving`), 73 of 73**. The differential test
drives both controllers with raw protocol frames (`RawClient`); it does not use the brain's link, body or
application, so no code changed in this round runs in it. It is the known timing flake on this machine (V10 family).
I did not change it.

| Check | Before this round (fix round 7, landed) | After, private copy |
|---|---|---|
| firmware build, unit tests, smoke test, quickstart | passed | passed |
| protocol behaviour scenarios | 21 of 21 | 21 of 21 |
| protocol / persona / brain tests | 258 / 84 / 1212 passed | 258 / 87 / 1223 passed |
| brain test count in README and VERIFICATION | passed | stale (expected), then written and checked: passed |
| integration, C++ / virtual controller | 48 / 48 | 48 / 48 |
| cross-package checks | 10 pass, 5 warn, 0 fail | 10 pass, 5 warn, 0 fail |
| differential, virtual vs C++ | 73 of 73 | 72 of 73 in the full run; alone: 73, 72, 73 of 73 |
| brain-lost, straight: median / max | 1405.25 / 1410.3 ms | 1405.15 / 1410.3 ms: PASS (limit 1500 ms) |
| brain-lost, turning: median / max | 1450.4 / 1454.6 ms | 1449.05 / 1459.7 ms: PASS (limit 1500 ms) |

The protocol scenarios, the link-timing (brain-lost) steps and the speed tests passed the first time.

### After landing (fresh copy of the repository)

Landed at 20:49 UTC on 2026-12-15: 13 changed files (each checked to be unchanged in the repository since the
private copy was taken; the replaced versions are kept in `.../software-fix-8/backup/`) and 2 new files (the two
`test_round4_fixes8.py`). Changed: `brain/risha_brain/link/link.py`, `link/__init__.py`, `body/body.py`,
`app/session.py`, `app/hold.py`, `brain/tests/test_round4_software.py`, `brain/README.md`, `brain/VERIFICATION.md`,
`persona/evals/run.py`, `persona/README.md`, `persona/VERIFICATION.md`, `STOP_DESIGN.md` and this file. Then the
repository was copied to a fresh folder (without `heldout_r9`, which this round may not open) and
`integration/run_all.sh` was run there, free steps only, at load about 1.2.

**Result: one step failed once, a speed test.** `test_r1_r2_the_hold_decision_and_the_list_check_on_5000_characters_are_fast`
measured 6.59 ms (best of 15 runs, thread time) against its 5 ms limit, on the stretched Arabic input
("خلااااااص ستوووووب" repeated). Because of that one failure the brain test count step also failed (the run said
"1 failed, 1222 passed"; the documents say 1223 passed, from the private-copy run). As the rule says, the speed tests
were then run alone: the three speed tests together three times gave 3 of 3 passed, 3 of 3 passed, and 2 of 3 passed
(the same test over its limit once more); that test alone three times gave 3 of 3 passed. The code it times
(`plan_turn` and the stop list) did not change in this round. I measured the same input 8 times on the code before
this round and 8 times on the code after it: before 3.8 to 6.4 ms (1 of 8 over 5 ms), after 3.7 to 4.2 ms (0 of 8).
So the test sits close to its limit on this machine whatever the code; one in several measurements goes over. I did
not change the test or its limit.

| Check | Fresh copy after landing |
|---|---|
| firmware build, unit tests, smoke test, quickstart | passed |
| protocol behaviour scenarios | 21 of 21 |
| protocol / persona / brain tests | 258 / 87 passed / 1222 passed, 1 failed (the speed test above; alone: see above) |
| brain test count in README and VERIFICATION | failed, because of the one failed test (documents: 1223 passed) |
| integration, C++ / virtual controller | 48 / 48 |
| cross-package checks | 10 pass, 5 warn, 0 fail |
| differential, virtual vs C++ | 73 of 73 |
| brain-lost, straight: median / max | 1403.65 / 1409.9 ms: PASS (limit 1500 ms) |
| brain-lost, turning: median / max | 1449.7 / 1455.7 ms: PASS (limit 1500 ms) |

### Not done

- No real-model trial was run (USD 0.00 of USD 0.30 spent). There is no new strict score. The MODEL information of
  verifier 8 goes to the character tuner unchanged; no character text was changed.
- How often an answer is lost on the robot's real serial link, and how long one frame takes to write there, were not
  measured. In the simulation a round trip takes no time; "busy" and "lost" were made by hand.
- W8.4 and W7.7 (a late tool call of an ended or interrupted turn) were tested with the stand-in model only, not with
  the real agent library.
- The number of seen scenarios touched by W8.2 is not known (it depends on what the real model did in each run); at
  most the 11 that use `barge_in_after_s`.
- W8.5 and W8.6's wrong stops on everyday sentences: no change to the stop list, on purpose.
- The 5,000-character speed test that measures `plan_turn` failed once in the fresh full run and once more in three
  lone runs of the speed tests (above); it was not changed.
- The differential test failed once in the private-copy run and once in three lone runs (two different scenarios);
  it passed in the fresh run. It does not run any code changed here. Not changed.
- The gate still does not refuse the newest request: if the person speaks and the model then asks for a movement in
  the new turn, that movement goes.
- Voice on the real robot (start-of-speech hook, echo cancellation, wake word) and house controls offline remain
  open, as before.
