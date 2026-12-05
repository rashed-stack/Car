> Replaced by `design/rev-c/FOUNDER_DECISIONS.md` (final-merge lane, 2026-12-05). Kept as the record; do not use for decisions.

# Revision C: decisions for the founder

Revision C is a candidate. Nothing in it is in force until you say yes. These are the choices it needs from you. Each has a plain description, what it costs, and a recommendation.

- Numbers 13 to 23 match `open_decisions` in the candidate `spec.json`. 13 to 18 came from the spec text sweep; 19 to 23 are new in revision C.
- Decisions 1 to 12 from revision B are unchanged and are not repeated here.
- The last two items (E-1, E-2) are engineering approvals. Ask the lead to sign them.

All safety margins quoted here come from simulation, with an assumed sensor beam. None has been tested on the real robot.

---

## The big one first: adopt revision C at all?

**Recommendation: yes.** Revision B has four faults that revision C fixes:
- the keel screws cannot be reached;
- the head cannot nod its full range;
- several parts overlap;
- desk edges met almost side-on are not caught.

Budgets pass, with 4 warnings. The cost is USD 16 more per prototype, 17 g more mass (design mass 2505 to 2522 g), a slower robot (decision 20) and a wider one (decision 21).

---

## What the independent audit changed (audit-fix lane)

An independent engineer attacked the candidate (`AUDIT.md`) and found six things to fix before adoption. They are now fixed in the candidate, or stated openly where a design change cannot cure them. Details: `evidence/AUDIT-FIX.md`. None of this adds parts or money.

**Five new firmware rules for you and the lead to approve (they cost firmware work, not parts):**

| # | Rule | Why | What it costs |
|---|---|---|---|
| A-1 | **Wheels held still while the robot changes pose.** When the hips move (sit, stand, tall, the reflex sit), the wheel motors turn just enough to keep the tyres from rolling. | Without it, sitting down next to an edge rolled a wheel about 11 mm toward the edge (26 mm when sitting straight from tall), and the edge reflex itself ends with a sit. With the hold, sitting down moves a wheel about 1 mm. After a real edge stop, the back-off and a sit, the robot stays 16.7 mm from the edge (rule 15 mm). One leftover: going from tall to sitting right at an edge still shifts the tail wheel up to 6 mm, because the body itself changes shape. The robot stays on the desk, and its rear edge sensors then see the edge. Parked 15 mm from an edge, that move leaves it 8.9 mm from the edge on a level desk and 7.8 mm on a desk sloping 7 degrees toward the edge (about 1 mm worse; still on the desk; checked in 256 simulated runs, 0 falls). | About a day of firmware work in the spine. |
| A-2 | **Slope mode starts on the first tilt reading** over 2 degrees (it waited 0.2 s), and the wheels wait 0.2 s for a valid tilt figure after power-up or being set down. | In that 0.2 s on a 7 degree slope the robot stopped 14.1 mm from an edge (rule 15 mm) and braked harder than is safe. With the change, a robot starting on a 7 degree slope stops 16.6 mm from the edge, and one that drives onto a slope stops 16.7 mm from it (rule 15 mm). | Slope mode may switch on a little more often on bumpy desks (a slower robot for half a second). |
| A-3 | **What the robot does when an edge sensor trips while it is parked:** it holds its wheels, refuses to drive toward that edge, and if the rear sensors tripped it drives forward away from the edge. | Nothing in the spec covered it. | Not simulated; tested on the bench in week 7. |
| A-4 | **The knock stays switched off until the bill tip's stiffness is measured** on the week-7 bench. | If the tip is 10 times stiffer than estimated, a knock hits at 12.9 N (limit 12 N). | The knock may arrive a few weeks later than the other moves. |
| A-5 | **The desk the robot is rated for:** a square edge and a non-slippery top (tyre grip 0.3 or more). | A bevel or rounding of up to 1 mm is fine (15.3 mm). A 2 mm bevel leaves 14.3 mm and a 3 mm bevel 13.3 mm against the 15 mm rule (no fall), and driving slower does not help. On a very slippery desk, a steady 5 N push for a second or more can slide a parked robot off. | A line in the user guide. Rounded edges are added to the week-7 bench test. |

**Thin margin, said plainly.** The main forward case stops 15.4 mm from the edge against a 15 mm rule: less than half a millimetre to spare (0.47 mm in the finest search). A sensor beam 5 degrees wider than assumed, or a sensor 20 ms slower, breaks the rule (the robot still does not fall). That is why the week-7 edge bench test decides the speeds.

**Fixed without a decision:** the parts list in the spec document now shows six edge sensors and USD 1,376.84; the brain can read the new "go" distance again; the install steps now work; the automatic checks now catch wrong safety values (nine wrong values were typed in on purpose; all nine are now caught, where three passed every check before).

---

## 19. Keel screw pattern (a hard limit)

- **What it is:** Four screws hold the duck to its wheel base. In revision B a screwdriver cannot reach the front two: the hip motors are in the way.
- **The change:** move those two screws 17 mm closer to the middle, so all four can be driven from below.
- **Why it needs you:** the keel is a fixed interface between every duck and every base, so it should almost never change. The Wade (walking) base parts must be drilled on the new pattern.
- **Cost:**
  - The joint is held more by the rear screws and the two dowels. Its stiffness is not analysed.
  - Four small changes on the Wade side, checked only on a simple model.
- **Recommendation: approve, with the lead.** It is better to change it now, before any keel plate is cut (week 4), than after.
- Until it is approved, the budget check shows a warning for it.
- **Decide by:** week 3.

## 20. Driving limits

| | Revision B | Revision C |
|---|---|---|
| Forward speed | 0.20 m/s | 0.15 m/s |
| Forward, depth camera sees clear floor | 0.25 m/s | 0.18 m/s |
| Turn on the spot | 65 degrees a second | 50 (30 on a slope) |
| Sweeping turns | no rule | 30 degrees a second |
| Reverse | 0.05 m/s, anywhere | 0.05 m/s, only back along the line just driven, at most 20 cm |
| Pose while driving | standing or tall | standing only |
| On a slope (over 2 degrees) | no rule | 0.12 m/s, gentler braking |

- **Why:** a finer simulation of the desk edge showed revision B's speeds left too little room. Some cases came within 6 mm of going over; the rule is at least 10 mm. With revision C's limits the robot stops 15.4 mm from the edge in the worst forward case (rule 15 mm), and 11.9 mm if the depth sensor fails at the higher speed (rule 10 mm).
- **Cost:** the robot feels calmer and slower. One metre takes 6.7 s (was 5.0), and a half turn 3.6 s (was 2.8). It cannot back away freely.
- **Recommendation: accept.** Plan to raise the speeds after the week-7 edge bench, if the real sensor beam is as narrow as assumed. The figures are set in the spec, so they are easy to raise later.
- **Decide by:** week 6.

## 21. Side edge sensors on small brackets (wider robot)

- **What it is:** two more edge sensors, one beside each wheel, on brackets.
- **Cost:**
  - Width over the brackets 204 mm (the shell stays 176 mm).
  - USD 16 more in the prototype, USD 15 more in the first-unit budget.
  - About 9 g more (reconcile lane, with the brackets drawn: sensors 2 g, outriggers about 4.4 g, leads 2 g).
  - The brackets could catch on things.
- **The alternative:** keep 176 mm and accept that an edge met almost side-on is not seen in time. The simulation shows the robot going over in that case.
- **Recommendation: accept the brackets.** Ask the designer for a rounded bracket shape that matches the duck.
- **Decide by:** week 6.

## 22. Smaller speaker

- **What it is:** the speaker gets smaller, 36 mm across (was 40), so the head can nod down and up over its full range.
- **Cost:** somewhat quieter, with less bass. This is not measured.
- **The alternative:** keep 40 mm and limit the head's nod. Seven expressions would then change.
- **Recommendation: accept 36 mm,** with a listening test on the head v1 in week 3.
- **Decide by:** week 3, with the audio owner.

## 23. The week-12 desk-edge film

- **What it is:** the robot now backs away from an edge on its own only along floor it has just driven over. If it is set down with its nose already over the edge, it does not back away. That stays off until the week-7 bench test passes.
- **Recommendation: accept.** Film it driving up to the edge and stopping, not being set down over the edge.
- **Decide by:** week 7.

---

## Decisions 13 to 18 (from the spec text sweep)

| # | Decision | Recommendation | Decide by |
|---|---|---|---|
| 13 | Keel connector pin layout: approve it after checking a real connector | Approve after the check; it costs one connector sample | week 3 |
| 14 | Neck and head moves in normal use: allow every move inside the checked envelope (looser than revision A's development-only rule) | Allow. The envelope is checked by CAD and enforced by the spine; revision C narrowed it by 2 to 4 degrees for margin | week 2 |
| 15 | Skills at launch: 6 or 12 | Launch with 6 and add the rest after testing at home; fewer things to make reliable | week 10 |
| 16 | Identity memory layout on the keel chip | Approve the layout; fix the record format before week 6 | week 6 |
| 17 | Security-update reserve: USD 90 or USD 180 per unit | USD 180, if pricing allows. The robot runs on the internet for years; USD 90 is the low end of the brief | month 4 |
| 18 | Legal budget for weeks 1 to 10 (name check, design rights) | Set a small fixed budget now; the name check is in week 1 | week 1 |

---

## Engineering approvals (ask the lead)

**E-1. Depth-sensor check basis.**
- The budget check for "is the depth sensor at the chest surface" now measures the sensor's front face against the chest window. Before, it measured the sensor's centre against the widest point of the body.
- The new basis fits the sloped chest better. But measured the old way, the check would fail, so it can be read as a loosening.
- **Recommendation:** the lead looks at the CAD cross-section and signs it.

**E-2. Bow sensors keep their place.**
- The front edge sensors stay where every simulation put them.
- The fender gets a small window so the sensors can see. The mechanical lane's trial position is dropped.
- **Recommendation: approve.** Moving them would mean running the edge simulations again.
