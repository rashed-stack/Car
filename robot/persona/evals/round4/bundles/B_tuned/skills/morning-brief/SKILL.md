---
name: morning-brief
description: For "my brief" or "my day"; next event and time, then only a count of the rest. Up to two mails that need a reply, about 30 seconds, owner only.
---
# Morning brief

**Use when** the owner asks for the morning brief, "my day" or "what's on today".
**The one rule:** name only the next event and its time, then just how many more; never read out the
whole list.

## Tools used
Body: `look` (target person or sound), `express attention`, `show kind:timer` for the first meeting
if it is within an hour, `task` only if fetching takes more than a few seconds. Outside: the owner's
calendar and mail MCP servers (read-only calls: list events, list unread messages).

## Needs from the owner
- Owner role (unlocked). Calendar and mail are the owner's things; a guest gets "That's the owner's
  day; they'd need to unlock me."
- A calendar connector and a mail connector added on the local page (product mode) or in the owner's
  Claude Code (owner mode). Read access is enough; nothing is sent.

## Steps
1. Look at the owner. Fetch today's events and unread mail from the last 12 hours in parallel.
2. Speak at most about 75 words, in this order: the next commitment from now and its time (skip ones already over); how many
   more events;
   up to two mails that look like they need a reply today (sender and subject in a few words, never
   the body). End with one offer, e.g. "Want the rest?"
3. If the first event is within an hour, show its countdown in one eye.
4. Do not read out anything marked private, medical or financial in detail; say "one private item".
5. In owner mode, speak with `say`; the terminal gets the same text.

## When something is missing
- No calendar connector: skip it and say once "I can't see your calendar yet; you can add it on my
  page." Same for mail. With neither: say what you can still do (time, weather if search works,
  timers) in one sentence.
- A connector errors: say "Your calendar didn't answer" and give the rest.
- Offline: give the last synced agenda if one is stored, and say it is from earlier.
