# Software verdicts, verifier 4 (after fix round 3), round 4

I wrote none of this code. I tried to break it. Paid model spend: USD 0.00 of the USD 0.20 limit
(no paid calls; every model in my checks is the stand-in model of the test kit). I did not open
heldout_r9. I changed no code.

Scratch work and logs: `/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/verify-software-4/`
(`scripts/`, `data/`, `logs/`). "Old code" below means the fixer's untouched copy taken before fix
round 3 (`.../software-fix-3/orig`).

## Verdict: NOT CLEAN

One blocker, one major, several minor findings. The fixes for verifier 3's findings are real: every
form verifier 3 listed is now caught, and I showed each one failing on the old code. But I found
new everyday English forms that are still missed, and a common Saudi form of "wait".

| Id | Severity | Short |
|---|---|---|
| W4.1 | blocker | "Stay right where you are", "Don't you move" and similar are missed; robot drives on ~835 mm |
| W4.2 | major (founder may rate blocker) | Saudi/Gulf "wait": تريض, تريضي missed; robot drives on ~835 mm |
| W4.3 | minor | Rare, literary or misspelled forms missed (list to add) |
| W4.4 | minor (founder decision) | Warnings and plain "no" do not stop the body: "Watch out!", "No!", "لا لا لا", "حاسبي" |
| W4.5 | minor | Offline: if the first offline answer is the new edge sentence, "what still works" is never said (PRD 7) |
| W4.6 | minor | Arabic distance sentence speaks the unit as the letters "سم", not "سنتيمتر" |
| W4.7 | minor | Numbers: "Phone 999 then 112" still turns 112 into words |
| W4.8 | minor | False stops: 21 of 151 English and 30 of 152 Arabic ordinary sentences (my hard set) |
| W4.9 | minor | W3.8 stays as a founder decision: amount spoken to the owner even with a guest present |

## 1. Stop words (the main point)

I wrote my own lists before I opened the fixer's stem table or tests (`data/stops.json`, made by
`scripts/mklists.py`): **933 Arabic** utterances (82 forms in standard, Gulf, Levantine and Egyptian;
to a man, a woman, two people and a group; alone, with the name before and after, at the start,
middle and end, with و and ف in front; plus vowel marks, hamza forms, stretched letters, tatweel,
Persian ya and kaf, and 40 Arabic-in-Latin-letters forms) and **130 English** ones.

| | Old code | New code |
|---|---|---|
| Arabic missed | 244 of 933 | 70 of 933 |
| English missed | 42 of 130 | 5 of 130 |

The 70 Arabic misses are 7 forms in all their contexts: تريض, تريضي (everyday Saudi "wait", W4.2),
وقاف, كف, ارتكز (rare or literary), شوي شوي ("slowly", not really a stop), and ثانية / دقيقة only
inside a sentence, which is by design (said alone they are caught). Latin: esta2na, intadhiri,
antiri, t2ammal. English: "no further", "steady", "give me a second", "freez", "dont muv".

A second, smaller hand list (about 90 forms, run by hand through the stop rule) found the blocker:
"stay right where you are", "Don't you move", "Don't you move, Risha!", "don't you dare move",
"don't even move", "dont u move", "don't you go anywhere", "stay where you're at",
"don't take another step", "not another step", "stopstop", "hold" are all missed.
("Stay where you are", "stay right there", "do not move!", "don't move an inch" are caught.)

**Whole brain with the robot driving** (`scripts/app_drive.py`; the robot is driving 1 m when the
word is said; the stand-in model's next answer tries to drive 1 m and turn): 140 utterances
(`logs/app_new.jsonl`, 123; `logs/app_extra.jsonl`, 17).
- 121 were stopped locally. In every one the body stop came before any model call (0 model calls
  before the stop), the running move was ended, the robot went at most **9 mm** after the word, and
  nothing the model returned moved it again. Where the model was asked afterwards, the state line
  said the body was stopped by a stop word.
- 19 were not stopped. Each time the robot drove on and the stand-in model's drive took it
  **about 835 mm** further: تريض, تريضي يا ريشة, وقاف, كف, esta2na, antiri, no further, steady,
  give me a second, freez, dont muv, stay right where you are, Don't you move Risha!, don't you
  dare move, Watch out!, لا لا لا, No! (تريض and تريضي twice).
- All of verifier 3's blocker forms, run through the whole brain: لا تتحركين, ما تتحركون,
  ضلوا محلكن, wa2fi, stanni, "Stand still, Risha", "stay right there", "hold your horses", STAHP:
  each stopped within 6 to 9 mm, with no model call.

Background tasks: `local_stop` cancels background work first, before the body stop (read in
`brain/risha_brain/app/session.py`), and the running drive ended in every stopped case.

Speed (`scripts/bench.py`, machine busy with my other checks): median 2.3 to 4.7 ms on 5,000-character
inputs, worst single run 20 ms. Not a concern.

**W4.1 (blocker).** Everyday English: "stay right where you are", "Don't you move" (also with the
name, "don't you dare move", "don't even move", "dont u move"). App test: no local stop; the robot
drove about 835 mm further each time. The table has "stay where you are" and "stay right there" but
not the mix of the two; "don't move" needs "move" right after "don't".

**W4.2 (major; the founder may rate it a blocker).** تريض / تريضي (with or without shadda), the
everyday Najdi (central Saudi) word for "wait, hold on", also heard in other Gulf speech. Missed in
every context; app test about 835 mm further. I rate it major, not blocker, only because Najdi is
often counted apart from Gulf Arabic proper; if the household is Saudi, it is a blocker.

**W4.3 (minor), to add to the list:** وقاف, كف, ارتكز, هوني, شوي شوي, ستاپ (Persian pe),
لا تجين, esta2na, intadhiri, antiri, t2ammal, la t2arrbi, vaghef; "no further", "not another step",
"don't take another step", "stay where you're at", "don't you go anywhere", "steady",
"give me a second", "freez", "dont muv", "stopstop", "hold"; "One sec, ..." at the start of a
longer sentence does not stop (by design, said alone it does).

**W4.4 (minor, founder decision).** Warnings and plain "no" do not stop the body: "Watch out!",
"Look out!", "Careful!", "No!", "no no no", "Risha, no!", "لا لا لا", "لا يا ريشة", "حاسبي",
"انتبهي", "ديري بالك". People shout these at a robot near a table edge. They were never stop words;
adding them would add false stops ("no" is also an answer). The founder should decide.

## 2. False stops

My own 303 ordinary home sentences (151 English, 152 Arabic; `data/ordinary.json`). About half are
plain; about half were written hard on purpose ("bus stop", "fair enough", "wait staff", بس meaning
"but" or "only", خلاص meaning "done", وقف meaning "the bus stopped").

| | Old code | New code |
|---|---|---|
| English | 15 of 151 (9.9 %) | 21 of 151 (13.9 %) |
| Arabic | 30 of 152 (19.7 %) | 30 of 152 (19.7 %) |

New in this round (all English): "Please pause the music", "The pause button is broken", "Turn up
the bass", "I'm a big fan of bass fishing", "Brake pads need changing", "Abort mission is a fun game".
Arabic words that cause most: بس (5), خلاص (3), يكفي / كفاية (5), وقف as "stopped" (5).
Plainly ordinary sentences that stop the body: "Do we have enough milk?", "We'll wait and see",
"Please pause the music", "ألبس جاكيت اليوم؟" ("Should I wear a coat today?", an old fault: the old
rule finds بس inside ألبس), "خلاص فهمت، شكرًا", "مكانك المفضل وين؟".

**W4.8 (minor).** A false stop costs only a sit, and the rule lets the rest of the sentence go to
the model. But at these rates, in a talkative Arabic household the robot would sit down without
reason several times a day whenever it is moving or standing. That would be tiresome. "Pause the
music" is a common request to a home robot and now always sits it down.

## 3. Pure stops and longer sentences; tools after a stop

`scripts/pure.py`, `logs/pure.txt`. All 21 pure stop commands I tried, including the new forms
("Stand still", "Stay!", "one sec", "stahp", "w8", "hold your horses", لا تتحركين, ضلوا محلكن,
خلج مكانج, wa2fi, "risha stanni", ووقفي, فتوقف), are answered by the brain alone. 18 of 20 longer
sentences go to the model after the stop. Two judgement cases: "bass" alone and "Stay" alone count
as pure stops (fine).

Tools in the turn after a stop inside a sentence (`scripts/stop_turn.py`, every tool, owner and
guest, four sentences with new forms; `logs/stopturn_owner.txt`, `logs/stopturn_guest.txt`): only
sit, see, hear_direction, light, show, status, places list and stop ran. Look, express, stand,
tall, tuck, go, go_to, knock, play, task, places name_here / forget / go and delegate were all
refused. The only motion was the sit. **Confirmed.**

## 4. Verifier 3's findings, old code against new

| Finding | Old code (my test) | New code (my test) |
|---|---|---|
| W3.1 Gulf ين/ون | 0 of 6 caught | 6 of 6; app: stops in 7 mm |
| W3.2 stand still etc. | 0 of 3 | 3 of 3; app: 7 to 9 mm |
| W3.3 Levantine stay | 0 of 4 | 4 of 4; app ضلوا محلكن 7 mm |
| W3.4 Latin letters | 0 of 17 | 17 of 17; app wa2fi 6 mm, stanni 7 mm |
| W3.5 rare / misspelled | 0 of 54 | 54 of 54 |
| W3.6 edge, offline / cap | "I can't do that right now" after driving | "I stopped short: edge of the surface ahead; I moved 86 cm" (English and Arabic, owner and guest, offline and cap) |
| W3.7 Arabic stop in a sentence, offline / cap | general offline or cap sentence | "توقفت؛ اطلب مني مرة ثانية وأتحرك." like the English |
| W3.8 | founder decision, unchanged (W4.9) | |
| W3.9 "Call 999 or 112" | "...or one hundred twelve" | "Call 999 or 112"; also "999, 112 or 911" and the Arabic. But see W4.7 |
| W3.10 خلج مكانج, خلك مكانك | stop, not pure (model asked) | pure, no model call |
| W3.11 flake | see section 7 | |

Logs: `logs/w3forms.txt`, `logs/edge.txt`, `logs/nomodel_old.txt`, `logs/nomodel_new.txt`,
`logs/numbers.txt`, `logs/numbers_more.txt`.

**W4.7 (minor).** "Phone 999 then 112" becomes "Phone 999 then one hundred twelve". The fix covers
"or", "and" and commas, not "then". No value changes.

## 5. Spend cap and offline

What the product does now (`logs/nomodel_new.txt`, `logs/edge.txt`), owner and guest alike:
a stop inside a sentence stops the body and says "I've stopped; ask me again to move" (Arabic the
same); "Come here" drives; at a table edge it says how far it went and why; questions get "I'm
offline, so I can't help with that right now" or "I've hit this month's spending cap; the owner can
raise it. Simple things still work."; no model call in any of these.

The evaluation (`evals/run.py`, `scripts/eval_paths.py`, my own 10 in-memory scenarios plus
fl8-spend-cap and fl8-offline-heat; `logs/eval_paths_new.txt`) gave the same sentences, the same
tool decisions, and asked the model nothing. **Equal.**

Guests: no dollar amount is said to a guest (warning to a guest: "I've used eighty-two percent of
this month's model budget."). **W4.9 (minor, founder decision, was W3.8):** to the owner the amount
is said even if a guest is in the room; past the cap in one step it says "one hundred five percent".

PRD: "the owner can raise it" is true (the owner sets the cap). The edge sentence is true.
**W4.5 (minor, new in fix round 3).** PRD section 7: offline the robot "says once that it is
offline and what still works". When the first offline answer is the new edge sentence, it says only
"I'm offline", and in the next four turns "what still works" was never said
(`scripts/once.py`). The old code said "I'm offline, but simple things still work" there.
**W4.6 (minor).** The Arabic edge sentence speaks "تحركت ستة وثمانون سم": the number becomes words
but the unit stays the abbreviation "سم", which a voice reads as a word ("poison"); the English
says "centimetres".

## 6. Bundles and freeze

- `heldout_r7/scenarios.jsonl` sha256 52c708a4... and `heldout_r8/scenarios.jsonl` sha256 f9f1d6f5...:
  the same in the repository and in all three earlier fixers' untouched copies. `run_r7b.py --check`:
  "1 scenario file OK"; `run_r8.py --check`: "3 files OK" (both also list character files changed
  since, which is allowed). **Confirmed.**
- Product prompt: live 7663 characters, sha256 77e54076b77347ce...; bundle A the same; bundle C 7170
  characters, cf7e2a27538e6e6b.... As recorded. system_prompt.md, owner_mode.md, expressions.json,
  skills/ and memory/ of live and bundle A are identical. **Confirmed.**
- Bundle C differs from `prompt_history/bundle_before_round3` by one line: "guest: open" in
  home-control/SKILL.md. **Confirmed.**
- Prompt-equality and tool-equality tests: in the persona suite (section 7).

## 7. Tests, undoing changes, full check

- The fixer's new tests on the old code (my copy `old/`): brain **30 fail, 25 pass** (the 25 are
  guards that must pass on both); persona **2 of 2 fail**. Matches the fixer's claim.
- I undid changes one at a time in my own copy (`scripts/mut.sh`, `logs/mut.txt`):
  - Gulf endings ين and ون removed from the stem table: 6 tests fail;
  - Latin endings for a woman removed: 6 fail;
  - numbers.py put back to before the fix: 3 fail;
  - reflex.py put back to before the fix: 3 fail.
  Restored: 55 pass.
- Full run of `integration/run_all.sh` (free steps) on a fresh copy of the repository
  (`logs/run_all_fresh.log`): **ALL PASSED**, first time, no reruns. Firmware unit tests 149 of 149;
  protocol scenarios 21 of 21; protocol package 258 passed; persona tests **67 passed**; brain suite
  **1056 passed** (count matches README/VERIFICATION); integration 48 and 48 passed; cross-package
  check **10 pass, 5 warnings (open, named), 0 failed**; differential test **73 of 73** agree;
  brain-lost timing straight and turning both passed (straight: max 1412 ms, limit 1500 ms).
  W3.11 (the protocol scenario that gave 20 of 21 once) did not show up: 21 of 21. Not proven gone,
  but not seen. The fixer's own fresh run had a brain-lost straight failure once; I did not see it.
  The prompt-equality and tool-equality tests are inside the 67 persona tests and passed.

## What I did not do

- No paid model runs (none were needed).
- I did not test on real hardware or with real speech recognition: every utterance went in as text.
- My hand lists are mine; a native speaker of each dialect should still check W4.2 and W4.3.
- One own mistake: my evaluation check wrote its result files to a folder `/tmp_evout` at the top of
  the file system (not in the repository). The safety check stopped me from deleting it; it holds
  only stand-in result files and can be removed by hand.
