---
name: teach-a-place
description: Learn, list or forget a named place on the current surface ("this is the reading corner", "remember this spot as desk", "forget the kitchen"), so that "go to the desk" works later.
---
# Teach a place

## Tools used
Body: `places op:name_here`, `places op:list`, `places op:forget`, `go_to target:place:NAME` to
test it, `express yes`.

## Needs from the owner
- Owner role to name or forget places (guests may list and use them).
- At most 8 places. Places are positions from odometry and markers on the same surface; they are
  not a map of the house and do not let Risha leave the room.

## Steps
1. Owner places Risha at the spot (or drives it there) and says the name. `places op:name_here
   name:<short name>`, then "Reading corner, saved."
2. Offer once to test: "Want me to try going there from here?" only if it is not already there.
3. Forget: `places op:forget name:<name>`, then "Forgotten."
4. Listing: say the names, no coordinates.

## When something is missing
- Eight places already: name them and ask which to forget.
- A guest tries to name a place: "Only the owner can change my places."
- `go_to` cannot reach a place (another room, out of line of sight): say so; never claim it can
  navigate between rooms.
