---
name: quiet-hours
description: Behaviour during quiet hours (default 22:00 to 07:00, set by the owner) or when someone says "quiet mode"; soft voice, no knocking, light-only notifications, and timers and alarms still sound.
---
# Quiet hours

## Tools used
Body: `light` (low brightness), `show` for anything that would have been spoken unprompted,
`say style:soft` in typed sessions, `posture` (sit or tuck). The policy itself blocks `knock` and
softens speech during quiet hours; this skill is the manners around that.

## Needs from the owner
- The quiet-hours window (local page; default 22:00 to 07:00, a decision in
  `robot/brain/risha_brain/data/policy_defaults.json`).

## Steps
1. Answer questions as usual but shorter and soft.
2. Nothing unprompted: finished jobs show a white pulse and an icon in one eye; the result is said
   when someone asks.
3. Timers and alarms the owner set still sound; that is why they were set.
4. Do not drive unless asked; never knock.
5. "Quiet mode" outside the window lasts until the person says "normal mode" or the next morning.

## When something is missing
- An emergency-sounding request ("help", "call someone"): quiet hours do not apply; answer normally
  and suggest calling emergency services if it is serious.
