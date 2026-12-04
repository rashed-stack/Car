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

Budgets pass, with 4 warnings. The cost is USD 16 more per prototype, 10 g more mass, a slower robot (decision 20) and a wider one (decision 21).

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

- **Why:** a finer simulation of the desk edge showed revision B's speeds left too little room. Some cases came within 6 mm of going over; the rule is at least 10 mm. With revision C's limits, the worst case stops 12.7 mm from the edge.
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
