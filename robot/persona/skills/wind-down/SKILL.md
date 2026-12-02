---
name: wind-down
description: Evening "goodnight" routine that runs the owner's goodnight scene, says tomorrow's first commitment, goes to the pad and tucks in to sleep.
---
# Wind-down

## Tools used
Body: `go_to target:pad`, `posture sit`, `play wind-down/moves/settle.json`, `posture tuck`, `light`
(off). Outside: Home Assistant scene "goodnight" if connected; calendar (owner role) for tomorrow's
first event.

## Needs from the owner
- Home Assistant for the scene (optional). Calendar only when the owner is unlocked.
- The pad within 1.5 m in line of sight.

## Steps
1. Run the goodnight scene if there is one: "Goodnight scene's on."
2. Owner unlocked: one sentence on tomorrow's first commitment. Guest: skip.
3. `go_to target:pad`; on arrival sit, play the settle clip, then tuck.
4. Say "Goodnight." and nothing more.

## When something is missing
- Pad not found or `go_to` stops: sit where it is and say "I can't see my pad; I'll sleep here."
- No scene: skip step 1 silently.
- Battery under 15 %: go straight to the pad; skip the clip.
