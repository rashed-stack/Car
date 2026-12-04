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
