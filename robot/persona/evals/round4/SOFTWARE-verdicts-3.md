# Round 4, software: verdicts of independent verifier 3 (after fix round 2)

Written for the founder. I wrote none of this code. I tried to break it. Anything I could not check
myself is marked "not confirmed".

**Verdict: NOT CLEAN.** 2 blockers, 2 major findings, 7 minor findings.

The fix round did a lot of real good. With the old code, 0 of the 11 stop forms the last verifier
found were caught. Now all 11 are caught. On my own list, the old code missed 530 of 662 Arabic stop
sentences. The new code misses 93. But everyday stop forms are still missed. One is the Gulf
"don't move" said to a woman or to a group (لا تتحركين). Another is English "stand still". When one of
these is missed, the stand-in model's next "go" ran, and the robot drove about 0.84 m further.

Paid model spend: **USD 0.00** (limit USD 0.20). Every check used the stand-in model.
I did not open heldout_r9.

All my scripts, word lists and logs are in
`/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/verify-software-3/`
(scripts/, data/, logs/). For "the code before the fix" I used the fixer's untouched copy:
`.../persona-r4/software-fix-2/orig`.

## 1. Stop words (my own lists, written before I read the fixer's table or tests)

My lists: 662 Arabic stop sentences and 124 English ones (`data/stops.json`).
- Arabic: standard, Gulf, Levantine and Egyptian forms. Each is said to a man, a woman, two people and
  a group. Each appears alone, with "!", with the name before or after, inside a sentence, and after
  "لحظة". There are also forms with و or ف in front, vowel marks, hamza forms, stretched letters,
  Persian and Urdu keyboard letters, and 58 forms in Latin letters.
- English: 79 everyday forms and 45 stretched or misspelled forms.

| | Old code (before fix round 2) | New code |
|---|---|---|
| Arabic stop sentences missed | 530 of 662 | **93 of 662** |
| English stop sentences missed | 58 of 124 | **34 of 124** |
| Stops the old code caught that the new code misses | none | none |

**Whole brain, robot driving (123 runs, new code).** In each run the robot drives 1 m because the
stand-in model asked it to. The person speaks. Then the stand-in model's next answer tries to drive
1 m again and turn 90 degrees. The script is `scripts/app_drive.py`, and the results are in
`logs/app_new_all.jsonl`.
- 94 runs stopped locally. In each one the body stopped **before** any model call. After the word the
  robot moved at most 12 mm (median 7 mm). The background task was cancelled.
- In 19 of those 94 the sentence went on to the model. In all 19, the model was asked only after the
  stop. The state line said "stopped". The model's drive and turn were refused, and the robot ended
  up sitting. **Nothing the model returned moved the robot again.**
- 29 runs did not stop. In every one, the stand-in model's drive ran and the robot went about 835 mm
  further. These are the misses listed below.

## 2. False stops (my own 300 ordinary home sentences, `data/ordinary.json`)

| | Old code | New code |
|---|---|---|
| English | 12 of 150 (8.0 %) | 12 of 150 (8.0 %) |
| Arabic | 9 of 150 (6.0 %) | 11 of 150 (7.3 %) |

- English causes: "stop" 4 times ("bus stop", "stop by", "couldn't stop laughing", "can't stop
  smiling"); "wait" 3 times ("can't wait", "hardly wait", "Wait until you see"); "enough" 3 times
  ("Fair enough" and two more); "freeze" once ("Freeze the leftovers"); "halt" once ("halt sign").
- Arabic causes: بس 4 times (meaning "only" or "but"); وقف 2 times ("المطر وقف", "ما وقف عن الضحك");
  خلص 2 times ("الحليب خلص", "خلص الدوام"; these two are new in this round); أنتظر once; كفاية once.

Plainly: about 1 ordinary sentence in 13 stops the body. While the robot sits and only talks, this
costs nothing. But a request that contains one of these words loses its movement for that turn. One
example is "بس تعالي هنا" ("just come here"): the robot will not come. In a Gulf home, where بس is one
of the most common words, people may notice this often. That is the accepted price, so it is not a
finding. The founder should still know it.

## 3. Pure stops and sentences; the turn after a stop

- I tried 34 pure stops in the new forms (توقفي يا ريشة, لا تتحركوا, استنوا يا جماعة, Stooop, "Risha,
  hold up", khalas, wa2ef...). The brain answered 33 alone. The one left, "خلج مكانج" (Gulf, to a woman:
  "stay where you are"), stops the body and then goes to the model. That is safe.
- I tried 14 sentences that hold a stop word ("توقفي، شو هذا؟", "Stop and come here", "khalas go home"...).
  All 14 stopped the body and went to the model. None was taken for a pure stop.
- The turn after a stop inside a sentence: the stand-in model tried every body tool, every places
  operation and delegate. I ran this as owner and as guest, with 3 sentences each (scripts/stop_turn.py,
  logs/stopturn_new_*.txt). Only these ran: sit, see, hearing direction, light, eye display, status,
  places "list" and stop. Refused: look, express, stand, tall, tuck, go, go_to, knock, play, task,
  places name_here, places forget, places go and delegate. No background task was left open.
  **Confirmed.**

## 4. The previous verifier's findings, before and after (my own tests)

| Finding | Before the fix (orig copy) | After (live code) |
|---|---|---|
| N1 feminine and plural Arabic, Persian keyboard | 0 of 8 caught. App: "توقفي", "قفي", "انتظري", "توقفوا", "کفی" each drove about 835 mm further | 8 of 8 caught. App: "توقفي" stopped, moved 6 mm |
| N2 Hold up, Don't move, Stooop, Waaait | 0 of 4 caught. App: "Hold up" and "Don't move" drove about 835 mm | 4 of 4 caught. App: moved 7 mm |
| N3 evaluation, offline, "Wait, come here" | evaluation: go_to **allowed** | evaluation: go_to **denied**, the same as the product. **Fixed** |
| N4 numbers | "Call 999" read as "nine hundred ninety-nine"; "between three to five"; "p.m.." | "Call 999", "Ambulance: 998", "اتصل على 999" kept as digits; "between three and five pm"; one full stop. **Fixed** (one leftover, W3.9) |
| N5 spend warning amount | guest hears "twenty-four US dollars and fifty cents of thirty" | guest hears only the percent; owner hears the amount. **Fixed** (see W3.8) |
| N6 places after a stop; offline wording | places name_here and forget allowed; offline, the robot says the policy reason aloud | places list only; says "I've stopped; ask me again to move". **Fixed** (side effect W3.6) |

## 5. Spend cap reached and offline (scripts/nomodel.py, scripts/eval_paths.py)

- Product, owner and guest alike, with the cap reached: "Stand up" stands, and "Come here" comes. A
  question gets the cap sentence: "I've hit this month's spending cap; the owner can raise it. Simple
  things still work." "Wait, come here" stops the robot, which says "I've stopped; ask me again to move."
  No model call is made.
- Product offline: the first answer is one sentence, "I'm offline and can't do that; I can still
  move, set timers, take notes." Later answers say "I'm offline, so I can't help with that right
  now." A stop inside a sentence keeps the robot still.
- The evaluation gives the same sentences and the same allow and deny decisions on the four free
  scenarios and on my own offline-stop scenario. **The evaluation equals the product: confirmed for
  these cases.**
- Nothing about spend amounts is said to a guest any more.
- PRD check: the PRD says the owner sets the cap, so "the owner can raise it" is true. The PRD says
  that offline the robot "says once that it is offline and what still works", and the sentences
  match that. The PRD's offline list includes "lights and scenes through a Home Assistant". The robot
  does not offer lights offline, and the sentence does not claim it, so the sentence is true. The
  feature itself is missing, as the fixer already wrote.

## 6. Bundles and freeze

- `heldout_r7/scenarios.jsonl` sha256 52c708a4... and `heldout_r8/scenarios.jsonl` sha256 f9f1d6f5...
  are byte for byte the same as before fix round 2. `run_r7b.py --check`: "1 scenario file OK".
  `run_r8.py --check`: "3 files OK". **Confirmed.**
- The prompt the product sends: live is 7663 characters, sha256 77e54076b77347ce...; bundle A is the
  same; bundle C is 7170 characters, cf7e2a27538e6e6b... These match SOFTWARE.md. The live
  system_prompt.md, owner_mode.md and expressions.json are the same files as bundle A's, and the
  skills and memory folders are identical. **Confirmed.**
- Bundle C differs from `prompt_history/bundle_before_round3` by one line only: "guest: open" in
  home-control/SKILL.md. **Confirmed.**
- The prompt-equality and tool-equality tests are inside the persona suite (65 passed, below).

## 7. Tests, mutations, full check

- The fixer's new tests on the code before the fix: brain **35 fail, 22 pass** (the 22 are guards:
  table size, 15 words that must not stop, timing, false-stop count, 3 numbers already right, the
  owner's warning). Persona: **4 of 4 fail**. This matches the fixer's claim.
- I undid changes one at a time, each in a separate copy:
  - stem rule switched off: 14 tests fail;
  - places in the stop turn opened again to name_here and forget: 1 fails;
  - warning amount spoken to everyone: 1 fails;
  - in evals/run.py, the stop hold no longer set before the offline step: 1 persona test fails.
  After each undo the code was put back, and all 57 tests passed again.
- Full free check script on my fresh copy of the repository (heldout_r9, cad and drawings left out):
  protocol tests 258 passed, persona **65 passed**, brain **1003 passed**, doc counts passed,
  firmware build and 149 unit tests passed, smoke and quickstart passed, integration 48 / 48 on both
  controllers, **cross-package check 10 pass, 5 warnings, 0 failed**, differential **73 of 73**,
  brain-lost 1406.1 / 1450.15 ms (limit 1500). **One step failed: the protocol behaviour scenarios
  gave 20 of 21.** I ran them again 5 times on the same build with the machine idle, and they passed
  21 of 21 each time. During the failed run I was running other tests at the same time. Firmware and
  protocol files are identical to the copy from before this round. I could not see which scenario
  failed, because the script prints only its last lines. I count it as the known timing flake V10,
  not as a finding, but it is not proven. This is the second fresh copy in a row to show it.
- Speed (my own, under some load): the stop check on 5,000 characters took a median of 3.6 to
  3.7 ms, with a worst single run of 9.1 ms. I did not re-run the fixer's 200,000 random mixes. In my
  own 786 stop sentences, the new code lost none that the old code caught.

## Findings

**W3.1 (blocker).** Gulf "don't move" said to a woman or a group is missed: لا تتحركين, ما تتحركين,
لا تتحركون, ما تتحركون. Gulf Arabic uses the ending ين or ون in this form, and the stem table only
knows ي and وا. App test: the robot drove about 835 mm further each time. Other Gulf negative forms
with this ending are missed too (لا تمشين, لا تقربين). The same holds for any negated verb whose
stem is in the table. The fixer's test table does not contain this ending, so the tests pass.
Old fault, still open.

**W3.2 (blocker).** Everyday English is missed: "stand still", "Risha, stand still" and "stay right
there". ("stay there", "stay still" and "stay put" are caught.) App test: about 835 mm further.

**W3.3 (major).** Levantine "stay where you are" is missed: ضل محلك, ضلي محلك, ضلوا محلكن and خليك محلك.
(خليك مكانك is caught.) App test: about 835 mm further.

**W3.4 (major).** Arabic in Latin letters is caught for a man but missed for a woman: wa2ef is caught
but wa2fi is missed; wagif is caught but wagfi and waqfi are missed; stanna is caught but stanni and
esteni are missed. Also missed: la tit7arak, la tet7arraki, ma tet7arak, mat7arakish, kafa, bass, bs,
entezer, intazri, yakfi, "risha wa2fi" and "risha stanni". App test: wa2fi, wagfi and stanni each
drove about 835 mm further. These arrive only as typed text, so I rated this major. If the household
types Arabic in Latin letters every day, the founder may rate it a blocker, because the miss is the
feminine form.

**W3.5 (minor; rare, borderline or misspelled forms, to add to the list).**
- Arabic: تمهل, تمهلي, تمهلوا ("slow down"); هد and هدي (Gulf "let go"); ستووب (stretched); کافی
  (Persian "enough"); 2ef, 2efi, ef, efi, w8f, wgf, o8af, ogfi, twaggaf, tawaqqafi, itsabbar, esber,
  isbiri, antir, intir.
- English: quit it, knock it off, pause, abort, cease, brake, hold your horses, not so fast, "easy,
  easy", don't go, stay.
- English misspelled: sstop, stahp, STAHP, stap, sotp, stpo, stoop, st0p, waitt, wiat, wate, wayt,
  w8, "w8 up", holdon, hangon, "hld on", haalt, enuf, "dnt move", stayyy.

**W3.6 (minor, new in this round).** Offline or at the cap, suppose "Come here" ends at the table
edge after the robot has driven 41 cm. The robot now says "I can't do that right now." The old code
said truthfully: "Did not reach the voice: edge of the surface ahead; moved forty-one centimetres."
The N6 change replaced every failed move with the "can't" sentence, so the person is not told that
the robot stopped at an edge.

**W3.7 (minor).** Offline or at the cap, an Arabic stop inside a sentence ("توقفي وتعالي هنا") gets
the general offline or cap sentence. The English equivalent gets "I've stopped; ask me again to move."
The body is correct (it stays still). The Arabic intent words do not accept و in front ("وتعالي").

**W3.8 (minor).** The amount in the spend warning is spoken whenever the speaker is the owner, even
when a guest is in the room. The robot cannot know who else is there. This is recorded as a founder
decision in FOUNDER_NOTES. When the cap is passed in one step, the warning says "103 percent".

**W3.9 (minor).** Numbers: "Call 999 or 112" becomes "Call 999 or one hundred twelve". Only the first
number of a pair is kept as digits. No value is changed.

**W3.10 (minor, nit).** "خلج مكانج" and "خلك مكانك" stop the body but are not treated as pure stops, so
the model is asked (in the stop turn, so it cannot move the robot). This is safe and costs one model
call.

**W3.11 (minor, noted, not a finding by the rules).** In a fresh copy, the protocol scenarios gave
20 of 21 once under load, and 21 of 21 five times idle. The failing scenario is not identified.
This is the second time in a row.

## What I did not do

- I did not re-run the fixer's 200,000-mix check or the bench script. I used my own lists and timing
  instead.
- I ran no paid model calls, so I tested how the real model behaves after a stop only with the
  stand-in model.
- My app tests use the stand-in model and the simulated body on a small table. Distances are those
  of the simulation.
- I did not open heldout_r9.
