# Founder's document set

This folder holds the founder's documents for Risha, a small duck-like home robot with Claude as its brain ("Risha, Powered by Claude"). They are written for a non-engineer who is deciding where to put money and time and is briefing new hires. Each document starts with "What this means for you".

**What this means for you.**
- The design is now **revision C**, the robot's official design since 2026-12-18: you said yes ([design/rev-c/ADOPTION.md](../design/rev-c/ADOPTION.md)) and it was landed on the official files the same day ([design/rev-c/landing/LANDING-RECORD.md](../design/rev-c/landing/LANDING-RECORD.md)). Revision B is history. It is the same duck, made slower and more careful near desk edges. Every document here is updated to it.
- Round 6 (2026-12-18 and 2026-12-19) changed the robot's mind, not its body: a shorter spoken question in the person's language, the owner's comfort devices with no question, guests only when the owner allows them. What it changed, how it was checked and what it measured: [design/rev-c/ROUND-6.md](../design/rev-c/ROUND-6.md); the current figures are in [STATUS.md](STATUS.md).
- Top speed 0.18 m/s, and only where the depth camera confirms floor ahead; otherwise 0.15 m/s. The robot does not drive in the tall pose. It reverses only back along the path it has just driven.
- Six edge sensors (two on small side brackets) make it 204 mm wide over the brackets. It is rated only for desks with a square edge and a top it grips.
- Prototype parts USD 1,376.84; budget USD 1,580 for the first robot.
- 38 decisions are open. Each has a safe answer that is already built into the design, so nothing waits on you to stay safe. See [FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md).
- Nothing has been tested on hardware. The safety figures come from the 3D model and the simulation.

Everything comes from [design/spec.json](../design/spec.json) and [design/MASTER_SPEC.md](../design/MASTER_SPEC.md) (both **revision C**; the change record is [design/rev-c/CHANGES.md](../design/rev-c/CHANGES.md), and revision B's is [design/rev-b/CHANGES.md](../design/rev-b/CHANGES.md)), the research briefs in [research/](../research/), and the simulation report [sim/SIM_REPORT.md](../sim/SIM_REPORT.md). Nothing has been tested on hardware; the robot has not been built. Estimates are marked as estimates and unverified figures as unverified.

Revision C in one line: the same duck with a slower top speed (0.18 m/s with floor confirmation, 0.15 m/s otherwise), turning on the spot at 50 deg/s and arcs at 30 deg/s, no driving in the tall pose, reversing only as a retrace, six edge sensors, a head that can nod over its whole joint range, front keel screws that can be reached, edge to brake at most 55 ms, and the knock switched off until the week-7 bench. Design mass 2,522 g.

**What changed from revision B.** An independent review found that revision B broke some of its own safety rules in the model (reversing near a desk edge, a knock on a higher surface, a sloping desk near an edge, braking on a slope, the head pitch range, the front keel screws, the microphone board). Revision C fixes them; two audits and a re-check followed. One rule is still broken in the model, in a move that stays switched off until a bench test passes (the shelf back-off, see [SAFETY_AND_COMPLIANCE.md](SAFETY_AND_COMPLIANCE.md) section A6b).

## Read in this order

| # | Document | What it answers |
|---|---|---|
| 0 | [STATUS.md](STATUS.md) | One page: what exists in each package, what is proven only in simulation, and the path to a physical prototype |
| 1 | [FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md) | The 38 open decisions in the spec's numbering, each with its decide-by date, the safe answer already built, and what each choice costs |
| 2 | [BUILD_GUIDE.md](BUILD_GUIDE.md) | Team, tools, week-by-week plan and gates, assembly order (revision C head, neck and side sensor brackets), first power-on, safety checks, the bench tests revision C depends on, leg track, what the film shows |
| 3 | [BOM.md](BOM.md) and [BOM.csv](BOM.csv) | Parts and prices, Wade kit, production estimate, ordering plan |
| 4 | [PRD.md](PRD.md) | Who it is for, testable promises, day one against later, the two ways it connects to Claude, privacy, offline, running cost, acceptance criteria |
| 5 | [SAFETY_AND_COMPLIANCE.md](SAFETY_AND_COMPLIANCE.md) | Safety concept, the revision C limits with their simulation evidence, the assumptions a bench must confirm, contact forces, battery; regulatory path by market; what goes to a lawyer |
| 6 | [COMPETITIVE.md](COMPETITIVE.md) | Risha against every robot in research brief 01; wins, losses, plans |
| 7 | [BUSINESS.md](BUSINESS.md) | Price, unit economics, founders' batch, one-off and running costs, cash by phase, assumptions that would break it |
| 8 | [WIRING.md](WIRING.md) | Rails, fuses, buses, connectors, keel pins and their positions, identity chip, neck cable, bring-up order |
| 9 | [RISKS.md](RISKS.md) | The 19 risks with early test, week tested and fallback, and notes from the simulation |
| 10 | [ANTHROPIC_QUESTIONS.md](ANTHROPIC_QUESTIONS.md) | Draft letter to Anthropic with the five open questions |
| 11 | [NAME.md](NAME.md) | The name, alternates, names ruled out, checks to commission |
| 12 | [WEEK_12_FILM.md](WEEK_12_FILM.md) | Shot list and script for the demo-day film |
| 13 | [GLOSSARY.md](GLOSSARY.md) | Terms in one line each |
| | [SPEC_ISSUES.md](SPEC_ISSUES.md) | Gaps and conflicts found in the sources, what revisions B and C did with each, and what was used instead |
| | [VERIFICATION.md](VERIFICATION.md) | Commands run, their output, what passed, what was not checked |

Engineering detail is in the sibling directories, which other builders produce: [cad/](../cad/), [drawings/](../drawings/), [sim/](../sim/), [protocol/](../protocol/), [brain/](../brain/), [firmware/](../firmware/) and [persona/](../persona/).

## Scripts (Python 3 standard library only)

| Script | What it does |
|---|---|
| `bom.py` | Reads `spec.json` and writes `BOM.csv` and `BOM.md`. Asserts each line equals quantity times unit price, the lines add to the spec's group totals and prototype total, the Wade lines add to the Wade total, the production lines add to the materials figure, and the contribution figures follow. `--check` asserts without writing |
| `gen_risks.py` | Reads `spec.json` `risks` and writes `RISKS.md`. It fails if the number of risks in the spec changes. One spec risk text still quotes a revision B figure (the design mass); it adds the revision C figure in brackets and fails if that spec text changes. The notes from the simulation are read from `sim/results/*.json`, so they follow the latest simulation run |
| `check_docs.py` | Self-check, in seven parts. (1) A broad scan extracts every figure with a unit (g, kg, mm, USD, h, min, N-m, C, V, ms, J, m/s) and looks it up in `spec.json`, then the sources (MASTER_SPEC, the simulation report, the CAD check report and print guide, the drawings verification, the research briefs), then its own derived-value table. This scan alone proves little: a wrong figure that happens to appear anywhere in the spec passes it. (2) Labelled rules tie each key figure to one named spec field: design mass, hard cap, runtime, battery, prices, contribution, brake margin, speeds, turn and hip rates, knock forces, slope rule, Wade mass, and every safety limit in SAFETY_AND_COMPLIANCE.md A2 and BUILD_GUIDE.md section 6 (servo temperatures, neck clutch, stall limp, heartbeat, spine frame, battery voltages, fall energy, the three edge-gap rules, tilt, torque caps). (3) The BUSINESS.md cost tables are checked cell by cell. (4) Superseded figures (revision B values that the review, the latest runs or revision C replaced: for example 0.25 m/s, 65 deg/s, USD 1,360.84, 2,505 g, 45 ms edge to brake) fail unless the line says so. (5) Every relative link, model identifiers, and "confirm with counsel" on legal dates. (6) Figures quoted from the 3D model and the simulation (check counts, head pitch span, safe-range and named-pose counts, side tip, printed parts, claim counts, every edge, knock, slope and brake figure the documents quote) are read from the result files themselves (`cad/out/*.json`, `drawings/check-report.json`, `sim/results/*.json`) and must match to the precision written; the figures STATUS.md quotes from protocol, firmware, brain, persona and integration must match those packages' own README, VERIFICATION or REPORT, and its design line the counts in `design/budgets-report.txt`; superseded figures are flagged only while the results contradict them; STATUS.md's quote of this checker's own counts must match the run; and a rule that no longer matches any document fails, so a reworded sentence cannot switch a check off silently. (7) FOUNDER_DECISIONS.md must list every open decision in the spec once, with the spec's decide-by date and the same safe answer as [design/rev-c/FOUNDER_DECISIONS.md](../design/rev-c/FOUNDER_DECISIONS.md). **PASS means: every figure it can read matches its source. It does not mean the design is safe** (see SAFETY_AND_COMPLIANCE.md A6b). `-v` lists every figure |
| `test_check_docs.py` | Planted-error test of `check_docs.py`: 64 single-figure errors, each in its own private copy; each must make `check_docs.py` fail with a FAIL line naming the changed file, and the clean copy must pass. The list holds the review's 13 planted errors verbatim, 4 from the verifier (stall limp, edge gaps, servo cut), and 47 for figures read from the 3D model, the simulation and the other packages (including putting back the superseded figures the documents used to quote; the list is in the test file). Two more tests change the firmware record's full-suite row (the memory-error-detector phrase taken out; a newer round without the detectors put in front) and expect the firmware count to fail (68 tests in all). `python3 -m pytest -q test_check_docs.py` |

```
cd robot/docs
python3 bom.py          # regenerate the parts list after a spec change
python3 gen_risks.py    # regenerate the risk register
python3 check_docs.py   # must print RESULT: PASS
python3 -m pytest -q test_check_docs.py   # every planted error must be caught
```

When `spec.json` changes, run all four. Then fix every document that `check_docs.py` flags. The hand-written documents copy some spec figures, so they do not update themselves.

## Layout

```
docs/
  README.md  STATUS.md  VERIFICATION.md  SPEC_ISSUES.md  PROGRESS.md  PROGRESS_REVB.md
  FOUNDER_DECISIONS.md  BUILD_GUIDE.md  PRD.md  SAFETY_AND_COMPLIANCE.md
  COMPETITIVE.md  BUSINESS.md  WIRING.md  ANTHROPIC_QUESTIONS.md
  NAME.md  WEEK_12_FILM.md  GLOSSARY.md
  BOM.md  BOM.csv        (generated by bom.py)
  RISKS.md               (generated by gen_risks.py)
  bom.py  gen_risks.py  check_docs.py  test_check_docs.py
  .gitignore
```
