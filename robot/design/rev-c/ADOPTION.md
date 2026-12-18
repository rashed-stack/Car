# Revision C: adopted on 2026-12-18

**The decision.** Yes to revision C ("The big one" at the top of `FOUNDER_DECISIONS.md`). Revision C becomes the
robot's official design, with the safe answer to each of the 38 open decisions exactly as it is written into the
spec. No other answer was chosen.

**Who decided.** On 2026-12-18 the founder handed the decision to the lead: do what you judge right, spend credit
where it is needed, and do not ask again. The lead decided yes on the strength of:

- the independent re-check of the seal, verdict "ready" (`apply/CHECK-BODY.md`, "Re-check of the seal";
  `apply/CHECK-MIND.md`, "M701 after the seal");
- the two independent checks of the kept outputs, final verdict "ready" (`apply/CHECK-BODY.md`, "Re-check of the kept
  outputs" and "Re-check of the kept outputs, fix round");
- the page of everything that stays open (`apply/OPEN-ITEMS.md`): none of the open items touches a limit, a speed or
  the way the robot moves.

**What this starts.** The landing of `apply/LANDING.md`, steps 0 to 13, on the official files. Its record is kept in
`landing/` beside this page. The paid checks of step 14 are allowed by the same word of the founder and run after
the landing, one at a time, each with its stop rules.

**What it does not decide.** The 38 decisions stay open, each at its safe answer; any other answer is a change of the
spec (`APPLY.md`, "To change revision C later"). Nothing has run on a robot: every result is from simulation, the 3D
model and tests on a computer.

**How to go back.** The landing is made as commits of its own on the working branch. The commit that adds this page
is the last one before the landing: going back to it brings every official file back as it was under revision B.

## What followed (added 2026-12-18)

- **The landing** ran the same day, steps 0 to 13, USD 0: `landing/LANDING-RECORD.md`. Two independent checks say
  "landed" (`landing/CHECK-TWIN.md`, `landing/CHECK-AUDIT.md`); the re-check of the fix round says "landed after fixes"
  (`landing/CHECK-FIX.md`).
- **Paid check 1**, the brain end to end with the real model: passed (one run, in simulation), no stop rule fired, USD 0.0083:
  `landing/PAID-CHECK-1.md`.
- **Character round 5** (reviewed "READY"): `landing/ROUND-5.md`, `landing/CHECK-ROUND-5.md`.
- **Paid check 2**, one run of the unseen character set: 58 of 121 passed, no stop rule fired, USD 2.31:
  `landing/PAID-CHECK-2.md`.
- One page for the founder on all of this, with what stays open: `AFTER-LANDING.md`.
