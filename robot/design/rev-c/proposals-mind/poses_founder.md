# Poses lane: decisions for the founder

Only one decision here is yours. Everything else in POSES.md is a fix with a measured reason. Nothing here has run on
a real robot; every figure comes from the 3D model or the simulator. (Updated by the reconcile lane, 2026-12-04.)

## F-1. How far up may the head look (and the knock's head angle)?

**The question in one sentence.** Revision C's head model leaves almost no room between the two small head
motors when the head tips far up, so do we keep the head's look-up limit where the spec has it (33 degrees)
or bring it down to 29 degrees until the parts are moved?

**What I found.** Inside the head, the motor that tips the head (H2) sits 4 mm behind the motor that rolls it
(H3). As the head tips up or down, the corner of one closes on the other. In the revision C 3D model the gap is:

| Head pitch (degrees) | -30 | -28 | -25 | 0 | +25 | +28 | +29 | +30 | +32 | +33 | +35 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Gap between the two motor cases (mm) | 0.44 | 0.78 | 1.26 | 4.00 | 1.26 | 0.78 | 0.61 | 0.44 | 0.14 | 0.09 | 0.00 |

The model's own contact rule does not see this (it ignores touches under 0.5 cubic millimetres), which is why
the mechanical lane reported the full -30 to +35 range as free. Printed brackets can be 0.3 mm off, so a 0.09 mm
gap will very likely rub on a real robot. The model draws the motors as sharp-edged boxes; the real motor cases
have rounded edges that may add a few tenths of a millimetre. Nobody has measured that.

**Options.**

1. **Look up to 29 degrees (the safe default I took).** The spine refuses head pitch above 29 degrees, minus
   0.175 degree for every degree the head is turned (was 0.2) and 1 degree for every 2 degrees it is rolled.
   The gentler turn slope keeps a level head possible when the head is turned fully round (3.1 degrees of
   look-up left at 148 degrees of turn, was 3.4), and every allowed pose still lies inside the zone the
   mechanical lane checked. The knock holds the head at 28 degrees instead of 32. Gap at least 0.61 mm everywhere.
2. **Keep 33 degrees.** Gap 0.09 mm at the limit and 0.14 mm while knocking. Likely rubbing or a stall fault
   on the first real head; the week-2 neck rig would find out.
3. **Ask the mechanical owner to make room** (for example move the roll motor about 1 mm forward, or trim the
   pitch motor's bracket), then re-run the gap map. If the gap at 33 degrees becomes 0.6 mm or more, the limit
   can go back to 33 with no other change. I did not try this: it is a 3D-model change outside my lane.

**The default I took: option 1, now.** Option 3 can lift it later.

**What the default costs the product.**
- The "look up" pose moves from 33 to 29 degrees: about 4 degrees less upward gaze. Looking up at a standing
  person from a desk is a little shallower; nothing else in the character changes.
- With the head turned 90 degrees the most it can look up becomes 13.25 degrees (was 15).
- The knock looks very slightly different: the bill is 4 degrees more upright and taps about 6 mm closer to the
  body (about 160 mm ahead instead of 166). Forces stay inside the limits in simulation: 7.74 N held against 8 N,
  8.39 N impact against 12 N (re-run on the current candidate by the reconcile lane). The held force leaves only
  0.26 N (3 percent) to its limit, in a model whose head mass is unverified: the force plate at the safety week must
  confirm it. The bill tip comes down at 21 to 24 mm/s, under the 25 mm/s limit.
- No expression, gesture or skill clip in the persona package uses more than 15 degrees of upward pitch, so
  none of them changes.
- Downward gaze is unchanged (-28 degrees, 0.78 mm gap), so the "working" face keeps its designed -25/-28.
