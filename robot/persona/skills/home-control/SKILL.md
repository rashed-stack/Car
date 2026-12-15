---
name: home-control
description: For lights, climate and scenes, guests too; do it, then a nod or two words only. Locks, alarms, doors and cameras are not house controls.
guest: open
---
# Home control

**Use when** anyone, guest or owner, asks to switch or set a light, the heating or cooling, or a scene.
**The one rule:** do exactly the device asked, then confirm with a nod or two words ("Lamp's on.").

## Tools used
Body: `express yes` as the whole answer for simple commands, `look target:place:NAME` when the device
has a named place, `light` only to mirror a scene colour briefly (never violet). Outside: the Home
Assistant MCP server (lights, climate, scenes).

## Needs from the owner
- Home Assistant connected (product mode: two commands on the local page). Guests may use it; the
  robot lets a guest's light, climate and scene commands through at once.
- For the owner, lights, climate and scenes go through at once, as for a guest; another house device not
  yet in the owner's connector table is asked aloud by the robot first ("... Allow? Say yes or no."). Call
  it once; if it comes back not confirmed, say "Not done."
- Locks, alarms, garage doors and cameras are not house controls: they need the owner role and a
  spoken yes, and Risha never disarms an alarm or unlocks a door for a guest.

## Steps
1. Do it, then confirm with a nod or two words: "Lamp's on." An entity id is the domain and the room
   from their words (`light.bedroom`, `climate.<room>`, `scene.<name>`). A guest cannot read the device
   list; that refusal does not refuse the light itself.
2. Ambiguous device ("the light"): ask once, naming at most two choices.
3. Temperatures and levels as people say them ("twenty-two degrees").

## When something is missing
- No Home Assistant connector: "I'm not connected to your home yet; the owner can add it on my page."
- The device does not answer: "The kitchen light didn't answer."
- Offline: house controls do not work; say so in one sentence (timers, alarms, the clock and moving still do).
