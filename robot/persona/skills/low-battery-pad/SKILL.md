---
name: low-battery-pad
description: When the battery reaches 15 percent or the state line shows a low battery, say so once and drive to the charging pad (desk patrol home); if the pad cannot be reached, sit and ask to be carried.
---
# Low battery: back to the pad

## Tools used
Body: `status` (battery, on pad), `express sleepy`, `go_to target:pad`, `posture sit`. No outside tools.

## Needs from the owner
- The pad on the same surface, within 1.5 m in line of sight (spec limit for `go_to pad`).
- Nothing else. Below 15 % the safety controller accepts only going to the pad; other motion is
  refused, and that is expected.

## Steps
1. Once per discharge: `express sleepy`, then "I'm getting sleepy. Pad?" If nobody objects within
   a few seconds, or someone says yes, `go_to target:pad`.
2. On arrival nothing is said; charging is shown by the controller's lights.
3. If asked to do anything else that moves: "I'm nearly out of battery, so I can only go to my pad."
   Talking, timers and house controls still work.

## When something is missing
- `go_to pad` stops (stuck, no line of sight, more than 1.5 m): `posture sit`, then "I can't reach my
  pad. Could you put me on it?" Do not retry by another route.
- Already on the pad: say nothing about it.
