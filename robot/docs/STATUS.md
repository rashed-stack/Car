# Status: where Risha stands

**What this means for you.**
- Risha exists today as a complete design on paper and in the computer: a corrected specification (revision B), a 3D model, a drawing set, a physics simulation, a safety-controller firmware, a body protocol, a brain and a character. **No part of it has been built or tested on hardware.**
- Revision B fixed the conflicts the 3D model and the simulation found in the first design, apart from a few it lists as open (for example, the tall pose sits exactly at the hip's limit, with no margin). The price was a slower duck (0.25 m/s at most, about 5.5 s for a full turn on the spot) and a gentler knock.
- The character passes 67 percent of an unseen test (145 of 216 scenario-trials on set r7). That is better than the previous set (58 percent on r6) but not yet good enough to put in front of customers.
- The next step is to buy the parts nobody has measured, and put them on a bench in weeks 1-2.

Written 2026-12-03. Figures for cad, drawings, sim and docs were measured in their revision B runs. Protocol, firmware, brain, persona and integration were being updated to revision B at the same time; their lines say "as of this writing" and come from each package's own README and VERIFICATION.

## 1. What exists today, by package

| Package | What it is | Latest measured result |
|---|---|---|
| [design/](../design/) | The specification, revision B, and its change record | `budgets.py`: PASS with its 3 known warnings. Design mass 2,505 g (cap 2,750 g); with the Wade legs 2,640 g (cap 2,800 g). Passed an independent audit after fixes |
| [cad/](../cad/) | 3D model of the duck on wheels, and of the duck on legs | 67 robot parts and 24 leg parts, 0 broken solids. Checks: 23 pass, 1 warning (a map of folded-neck positions the spine refuses), 0 fail. Heights, crest up: sitting 308.8 mm, standing 315.6 mm, tall 318.1 mm (spec 309.0 / 316.0 / 318.2). Head sweep 350 of 350 positions free; 15 of 15 named poses free; neck and head safe range 9,135 positions, 0 collisions. Speaker chamber 61.4 cc (spec 60). Print guide: 22 printed parts, about 19 h of printing (estimate) |
| [drawings/](../drawings/) | 15 drawing sheets and a PDF | `check.py`: 141 passed, 0 failed, 0 warnings. 407 spec figures on the sheets, 0 differ from the spec; 67 of 67 spot checks agree |
| [sim/](../sim/) | Physics model of the robot | Model masses 2,505.0 / 2,360.0 / 2,640.0 g. Tests: 22 passed. 89 claims compared: 60 agree, 20 cannot be compared, 1 beyond a rating, 8 disagree (each explained; none is a safety problem at revision B limits). Desk edge, worst case: 20.1 mm forward, 10.1 mm reversing, 17.2 mm turning; nothing fell, also on slippery floors |
| [docs/](./) | These founder documents | `check_docs.py`: PASS. 550 figures checked against the spec and sources, 79 labelled figures against named spec fields, 0 mismatches |
| [protocol/](../protocol/) | The message format between brain and safety controller | As of this writing: protocol 2.0 for revision B; 258 tests passed, 0 failed |
| [firmware/](../firmware/) | The safety controller's code (runs on a computer here, not on the chip) | As of this writing: being updated to revision B. Its last full record shows 77 of 77 tests passed; the revision B changes (two-reading cliff rule, slope stop, 65 deg/s turn, knock profile, CRC-32 identity, safe-range check) are written and 21 of 21 scenario runs pass, with the new tests still in progress |
| [brain/](../brain/) | The robot computer's software: voice loop, body tools, safety policy | As of this writing: its record (dated 2026-12-01, revision A) shows 362 tests passed; being updated to revision B |
| [persona/](../persona/) | Risha's character, skills and memory rules | As of this writing: all offline checks pass (13 tests). Unseen test set r7: **145 of 216 scenario-trials passed, 67 percent** (58 percent on r6, a different set). 12 skills written; the spec says 6 ship (decision 16) |
| [integration/](../integration/) | Brain and firmware run together | As of this writing: its last report (2026-12-03) ran against revision A limits: 20 of 20 integration tests and 5 of 5 end-to-end runs passed; not yet re-run on revision B |

## 2. What is proven only in simulation (or only on paper)

Everything above. In particular, these revision B limits rest on the physics model or on assumptions, and each has a bench test in [BUILD_GUIDE.md](BUILD_GUIDE.md) section 6.1:

- **The desk-edge stop.** It assumes 45 ms from edge to brake, which nobody has measured. The reversing margin is 10.1 mm against a 10 mm rule.
- **The knock.** 6.4 N held and 6.5 N at impact in the model (limits 8 N and 12 N), with an estimated bill-tip stiffness.
- **The slope rule (7 degrees).** The model slides at 10 degrees on a slippery floor (friction 0.3); real floor friction is unknown.
- **The neck and head safe range.** Checked in the 3D model at sampled positions; the week-2 neck rig must confirm it.
- **The wheel motor, the servos and the camera.** Every torque, speed, noise and price figure is from memory or listings.
- **The keel connector layout.** 3.0 mm pin pitch from memory; check a real connector.
- **The character.** 67 percent on unseen tests, run against a simulated body.

## 3. The path to a physical prototype, in order

1. **Buy first (week 0).** The parts nobody has measured, or that are scarce: three hub motors (USD 40 each, unverified), the robot computer (USD 155), five small head servos (sold out at the maker's US store when checked), four leg-servo samples, four cliff sensors with their multiplexer, one real Micro-Fit 3.0 housing and header, and two candidate split camera modules. Full list and dates: [BOM.md](BOM.md), section 4. The whole first robot is USD 1,360.84 in parts, about USD 1,565 with 15% contingency.
2. **Decide the week-1 questions** ([FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md)): the name, owner mode and the letter to Anthropic, renting GPU time, and accepting the slower duck.
3. **Weeks 1-2: bench gates.** Hub motor torque, speed, noise and low-voltage runs (gate G0); the mule on a flat plate with a 2.5 kg dummy, which also gives the first edge-to-brake time; the neck rig, which confirms the safe range.
4. **Weeks 3-5: the talking duck.** Revision B head and neck, torso, seated on its tub (milestones M1 and M2).
5. **Weeks 6-8: wheels and the desk.** Undercarriage, first sit, stand and glide; the edge programme (400 approaches, zero falls); docking; floor friction for the slope rule (milestone M3, gate G1).
6. **Week 9: safety week.** Fault injection and the knock on a force plate (M4).
7. **Weeks 10-12: looks, home soak, film** (M5). The leg segment stays internal.

Hire before week 1: three people (mechanical, electronics and firmware, software). With three, the spec puts the chance of reaching demo day at about 75% (an estimate).
