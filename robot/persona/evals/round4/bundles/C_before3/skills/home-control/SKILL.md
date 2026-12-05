---
name: home-control
description: Turn lights, climate and scenes on or off through the household's Home Assistant ("lamp on", "make it warmer", "movie scene"); available to guests and offline on the home network.
guest: open
---
# Home control

## Tools used
Body: `express yes` as the whole answer for simple commands, `look target:place:NAME` when the device
has a named place, `light` only to mirror a scene colour briefly (never violet). Outside: the Home
Assistant MCP server (lights, climate, scenes).

## Needs from the owner
- Home Assistant connected (product mode: two commands on the local page). Guests may use it.
- Locks, alarms, garage doors and cameras are not house controls: they need the owner role and a
  spoken yes, and Risha never disarms an alarm or unlocks a door for a guest.

## Steps
1. Do it, then confirm with a nod or two words: "Lamp's on."
2. Ambiguous device ("the light"): ask once, naming at most two choices.
3. Temperatures and levels as people say them ("twenty-two degrees").

## When something is missing
- No Home Assistant connector: "I'm not connected to your home yet; the owner can add it on my page."
- The device does not answer: "The kitchen light didn't answer."
- Offline: house controls do not work; say so in one sentence (timers, alarms, the clock and moving still do).
