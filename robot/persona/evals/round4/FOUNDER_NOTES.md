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
