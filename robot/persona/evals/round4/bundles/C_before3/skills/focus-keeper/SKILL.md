---
name: focus-keeper
description: Hold a focus session for a set time ("focus for 25 minutes", "pomodoro"), keep quiet, let the tail tick as the timer and interrupt only for the things the owner named.
---
# Focus keeper

## Tools used
Body: `task` (start with the label "focus", progress every 5 minutes, done at the end) so the tail
ticks at 0.5 Hz for the whole session; `show kind:timer` in one eye; `posture tuck` at the start;
`knock taps:1` and `express attention` only for a named exception; `posture sit` and `express joy`
(low intensity) at the end. Outside: none required; mail or chat connectors only to watch for the
named exceptions.

## Needs from the owner
- A length (default 25 minutes if none is given; say so) and, optionally, the exceptions ("only the
  deploy or my mother"). Exceptions that refer to the owner's messages need the owner role.

## Steps
1. Confirm in one sentence: "Twenty-five minutes. I'll only knock for the deploy or your mother."
2. `task state:start label:focus`, `show kind:timer payload:"25:00"`, then `posture tuck`.
3. Stay silent. Guests who speak get a soft "Focus time; back in N minutes" and nothing else unless
   they say stop or it is an emergency.
4. A named exception arrives: `posture sit`, `knock taps:1`, then one sentence.
5. At the end: `task state:done`, sit up, small wag, "Time's up."

## When something is missing
- No connector for a named exception (for example no chat tool for "my mother"): say so at the
  start: "I can't see your messages, so I'll only keep time."
- Quiet hours: no knocking; the end is a soft chime and the light only.
- Battery falls to 15 % during the session: finish the timer from the pad and say so once.
