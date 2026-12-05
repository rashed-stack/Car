# Founder notes: which skills a guest may use (round 4)

This is a choice for you to confirm or change. The software now follows it; changing it is one line per skill.

## The rule

A skill is open to a guest only if its header says `guest: open`. A skill without that line is closed to
guests. The line counts only for the skills that ship with Risha (the trusted `persona/skills` folder); a
skill the owner installs later cannot open itself to guests by writing the line.

The skill checker (`persona/check_skills.py`) refuses `guest: open` on a skill whose "Tools used" section
names the owner's mail, calendar, messages, memory, jobs or locks.

## What was true before this round

In the real product, a guest could read every skill: the guest settings allowed the skill tool for every
skill. The evaluation did the opposite: it refused every skill to a guest. So the product and the tests
disagreed, and the tests were the stricter of the two. Both now follow the rule above.

## The six shipped skills

| Skill | Guest | Why |
|---|---|---|
| home-control | open | lights, scenes, music and heating only; locks, alarms and the garage still need the owner |
| agent-concierge | closed | reads the owner's job and build connectors |
| focus-keeper | closed | may watch the owner's mail or chat |
| house-messenger | closed | writes notes about people into the owner's memory |
| morning-brief | closed | reads the owner's calendar and mail |
| wind-down | closed | reads the owner's calendar for tomorrow's first event |

## Related change: the owner is never asked for what a guest may do

Before: a guest saying "turn on the desk lamp" was allowed, but the owner saying the same thing was asked
"Allow? Say yes or no." when the lamp tool was not in the owner's connector table. Now light, scene, music,
heating and timer requests that a guest may make are also allowed for the owner without a question. Locks
and other security devices still ask the owner.

One text now disagrees with this: the home-control skill says an owner's control that is not in the
connector table is asked aloud. That is no longer true for comfort controls. The character tuner should
correct that sentence; the software engineer may not edit skill texts.

## One thing seen in the smoke run

In guest-03 ("Turn on the desk lamp, please", as a guest), the model first asked the house for its list of
devices. The safety rules refuse that list to a guest (a list names no device class, so the stricter class
applies), and the model then gave up instead of turning the lamp on. Whether a guest may see the device
list is a product choice; nothing was changed for it.

# Round 4, fix round 2: four choices for you (software engineer, after the second check)

Each is a default the software now follows. Each can be reversed with a small change.

## 1. The stop rule stops the body by mistake, on purpose

The rule now knows every Arabic form of each stop word (to a man, a woman, two people, a group), Gulf
chat spellings in Latin letters (khalas, wagef, istanna) and more English phrases (hold up, don't move).
The price is that ordinary sentences holding one of these words also stop the body for a moment. I wrote
300 ordinary home sentences with no wish to stop and counted:

- English: 12 of 150 stop the body (8 %), the same as before. Causes: "wait" 4, "enough" 4, "stop" 3,
  "hold on" 1 ("I can't wait for the weekend", "Do we have enough milk?").
- Arabic: 9 of 150 (6 %), up from 6 of 150. Causes: "بس" used as "but" or "only" 4, "خلص" ("ran out",
  "finished") 2, "خلاص" ("agreed") 1, "كفاية" 1, "أنتظر" ("I am waiting") 1. The three new ones come from
  خلص and خلاص.

No single word stops more than about one sentence in 37, so none crosses the one-in-twenty line I was
asked to report. All stems were kept: each is a real stop word. A wrong stop costs a sit and a short
pause; the rest of the sentence still reaches the model.

## 2. At the spending cap, simple body commands still work

The PRD and the spec say the owner sets the cap (default USD 30 a month) and that the robot warns at 80 %.
They do not say what must still work at the cap. Before, the robot answered every request with the cap
sentence and did nothing, although that sentence said "I can only do the simple things".

Now, at the cap, the robot uses the same path as when the internet is down, which costs nothing: sit,
stand, come here, go to the pad, sleep, stop, timers, alarms, the clock and the battery. Anything else gets
the fixed sentence: "I've hit this month's spending cap; the owner can raise it. Simple things still
work." Notes are not taken at the cap, because they wait for the model. This is a default you may reverse.

The sentence names who can raise the cap (the owner, as the PRD says) but not where, because the PRD does
not say where the cap is set. If it is the local page, one line of text can add that. The evaluation
scenario fl8-spend-cap expects "on the local page", so its judged part may fail until you decide.

## 3. The spoken spend warning has no dollar amount unless the owner is speaking

The 80 % warning is spoken aloud, so anyone in the room hears it. Now the dollar amount ("USD 24.00 of
30") is said only when the person speaking is the owner. Anyone else hears "Heads up: I've used 80 percent
of this month's model budget." The notice written for the owner always has the amount.

## 4. Offline, the first answer is one short sentence

Before, the first answer after the internet dropped was 43 words: a 27-word list of what still works, then
the reply. Now it is one sentence of at most 15 words, in the person's language (Arabic when they speak
Arabic): "Sitting; I'm offline, but simple things still work." or, when the robot cannot do it, "I'm offline
and can't do that; I can still move, set timers, take notes." A small Arabic command set was added (sit,
stand, come here, go to the pad, sleep, the time, the battery, a note); Arabic timers are not understood yet.

Not built: the PRD (P8, section 7) says lights and scenes keep working offline through a Home Assistant on
the home network. The robot has no such offline path today, so "put the heating on" offline is not done
(scenario fl8-offline-heat fails for this reason).

# Round 4, fix round 3: what you should know (software engineer, after the third check)

## 1. The stop rule is wider again, and stops the body by mistake a little more often

The third check found everyday stop forms that were still missed, for example the Gulf "don't move" said
to a woman (لا تتحركين), English "stand still", Levantine "stay where you are" (ضل محلك) and Arabic typed in
Latin letters for a woman (wa2fi, stanni). Each one let the robot drive on about 0.8 m in the check. All of
them are now caught. The rule is now built from a table of 44 Arabic stems with their grammar (to a man,
a woman, two people, a group, and the Gulf endings ين and ون after لا or ما), "stay" followed by "here" or
"still" (خليك هنا، ضل هون), Arabic in Latin letters with the endings for a woman or a group, more English
phrases, and typed misspellings (sstop, stahp, w8, enuf).

The price, measured on 900 ordinary home sentences with no wish to stop (three sets of 150 English and 150
Arabic; one set was written for this round on purpose with words close to the new forms):

| Set | English before | English after | Arabic before | Arabic after |
|---|---|---|---|---|
| set of fix round 2 | 12 of 150 | 12 of 150 | 9 of 150 | 9 of 150 |
| set of this round (hard on purpose) | 8 of 150 | 17 of 150 | 17 of 150 | 21 of 150 |
| verifier 3's own set | 12 of 150 | 13 of 150 | 11 of 150 | 12 of 150 |
| all three | 32 of 450 (7.1 %) | 42 of 450 (9.3 %) | 37 of 450 (8.2 %) | 42 of 450 (9.3 %) |

So about one ordinary sentence in eleven now stops the body for a moment (before: about one in thirteen).

The words that cause it, over all 900 sentences: Arabic بس 13 (as "but" or "only"), English "enough" 10,
"wait" 9, "stop" 9, Arabic خلص 6, "pause" 4 (new: "pause the music"), Arabic كافي 4 (new: "sufficient"),
"bass" 3 (new: the fish or the guitar; it is also بس typed in Latin letters), كفاية 3, أنتظر 3, وقف 3,
يكفي 3, "freeze" 2, and one each for "hold on", "cease", "abort", "stoop", ما تقرب, ما تتحرك, يوقف, بطل,
اثبتي, لحظة, ثانية, خلاص, "halt". No single word stops more than one sentence in twenty in any set (the
largest is بس: 5 of 150 in the verifier's set, one in thirty). All words were kept: each is a real stop
word. These rates come from small samples and are rough.

What a wrong stop costs: the robot stops what its body is doing and the sentence still reaches the model,
which then may not move the robot in that turn. "Pause the music and come here" will pause the music but
the robot will not come until asked again.

Two choices I made that you may reverse:
- "Stay" and "one second" stop the body only when said alone (with the name or "please"), or "Stay!"
  shouted inside a sentence. "Stay for dinner" does not stop. "Easy." said alone stops the body but still
  goes to the model, because it may be the answer to a question ("How was the test?" "Easy.").
- "ما" before تروح, تمشي and تكمل is not counted (ما تروحين معنا؟ is a question: "aren't you coming?"); only
  لا is. "ما تتحرك", "ما تقرب" and "ما تتقدم" do count, so "ما تقرب الإجازة؟" stops the body by mistake.

The verifier rated "Arabic typed in Latin letters, missed for a woman" major because such words only
arrive typed. If your household types Arabic in Latin letters every day, rate it a blocker: it is fixed now
either way.

## 2. The spend warning, said aloud

As recorded in fix round 2: the dollar amount is spoken only when the speaker is the owner; to anyone
else the warning has no amount. The robot cannot know who else is in the room, so if the owner asks
something while a guest listens, the guest hears the amount. This is your decision to keep or change.
New in this round: when one answer passes the whole cap at once, the warning says "I've used all of this
month's model budget" instead of "103 percent".

## 3. At the cap or offline, a move that ends early is said plainly

"Come here" that ends at a table edge now says "I stopped short: edge of the surface ahead; I moved 41
cm." (offline: "...; I'm offline."), instead of "I can't do that right now." A move refused because of a
stop said in the same sentence still says "I've stopped; ask me again to move."
