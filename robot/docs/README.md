# Founder's document set

This folder holds the founder's documents for Risha, a small duck-like home robot with Claude as its brain ("Risha, Powered by Claude"). They are written for a non-engineer who is deciding where to put money and time and is briefing new hires. Each document starts with "What this means for you".

Everything comes from [design/spec.json](../design/spec.json) and [design/MASTER_SPEC.md](../design/MASTER_SPEC.md) (both **revision B**; the change record is [design/rev-b/CHANGES.md](../design/rev-b/CHANGES.md)), the research briefs in [research/](../research/), and the simulation report [sim/SIM_REPORT.md](../sim/SIM_REPORT.md). Nothing has been tested on hardware; the robot has not been built. Estimates are marked as estimates and unverified figures as unverified.

Revision B in one line: the same duck, a repacked head and respaced neck, a slower top speed (0.25 m/s), slower reversing (0.05 m/s) and turning (65 deg/s), a gentler knock (8 N held, 12 N impact), a slope rule (7 degrees) and a checked safe range for the neck and head. Design mass 2,505 g.

## Read in this order

| # | Document | What it answers |
|---|---|---|
| 0 | [STATUS.md](STATUS.md) | One page: what exists in each package, what is proven only in simulation, and the path to a physical prototype |
| 1 | [FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md) | The 18 decisions (12 from the spec, 6 new in revision B), each with a decide-by date, options, costs and a recommendation |
| 2 | [BUILD_GUIDE.md](BUILD_GUIDE.md) | Team, tools, week-by-week plan and gates, assembly order (revision B head and neck), first power-on, safety checks, the bench tests revision B depends on, leg track, what the film shows |
| 3 | [BOM.md](BOM.md) and [BOM.csv](BOM.csv) | Parts and prices, Wade kit, production estimate, ordering plan |
| 4 | [PRD.md](PRD.md) | Who it is for, testable promises, day one against later, the two ways it connects to Claude, privacy, offline, running cost, acceptance criteria |
| 5 | [SAFETY_AND_COMPLIANCE.md](SAFETY_AND_COMPLIANCE.md) | Safety concept, the revision B limits with their simulation evidence, the assumptions a bench must confirm, contact forces, battery; regulatory path by market; what goes to a lawyer |
| 6 | [COMPETITIVE.md](COMPETITIVE.md) | Risha against every robot in research brief 01; wins, losses, plans |
| 7 | [BUSINESS.md](BUSINESS.md) | Price, unit economics, founders' batch, one-off and running costs, cash by phase, assumptions that would break it |
| 8 | [WIRING.md](WIRING.md) | Rails, fuses, buses, connectors, keel pins and their positions, identity chip, neck cable, bring-up order |
| 9 | [RISKS.md](RISKS.md) | The 19 risks with early test, week tested and fallback |
| 10 | [ANTHROPIC_QUESTIONS.md](ANTHROPIC_QUESTIONS.md) | Draft letter to Anthropic with the five open questions |
| 11 | [NAME.md](NAME.md) | The name, alternates, names ruled out, checks to commission |
| 12 | [WEEK_12_FILM.md](WEEK_12_FILM.md) | Shot list and script for the demo-day film |
| 13 | [GLOSSARY.md](GLOSSARY.md) | Terms in one line each |
| | [SPEC_ISSUES.md](SPEC_ISSUES.md) | Gaps and conflicts found in the sources, what revision B did with each, and what was used instead |
| | [VERIFICATION.md](VERIFICATION.md) | Commands run, their output, what passed, what was not checked |

Engineering detail is in the sibling directories, which other builders produce: [cad/](../cad/), [drawings/](../drawings/), [sim/](../sim/), [protocol/](../protocol/), [brain/](../brain/), [firmware/](../firmware/) and [persona/](../persona/).

## Scripts (Python 3 standard library only)

| Script | What it does |
|---|---|
| `bom.py` | Reads `spec.json` and writes `BOM.csv` and `BOM.md`. Asserts each line equals quantity times unit price, the lines add to the spec's group totals and prototype total, the Wade lines add to the Wade total, the production lines add to the materials figure, and the contribution figures follow. `--check` asserts without writing |
| `gen_risks.py` | Reads `spec.json` `risks` and writes `RISKS.md`. It fails if the number of risks in the spec changes. Two spec risk texts still quote revision A figures; it adds the revision B figure in brackets and fails if that spec text changes |
| `check_docs.py` | Self-check. It extracts mass, size, price, runtime and torque figures from every document and looks each one up in `spec.json`, then the sources, then its own derived-value table. It also checks labelled key figures against named spec fields (design mass, hard cap, runtime, battery, prices, contribution, brake margin, and since revision B: top speed, reverse speed, turn rate, hip speed, knock held and impact force, slope rule, Wade mass), every relative link, model identifiers, and "confirm with counsel" on legal dates. `-v` lists every figure |

```
cd robot/docs
python3 bom.py          # regenerate the parts list after a spec change
python3 gen_risks.py    # regenerate the risk register
python3 check_docs.py   # must print RESULT: PASS
```

When `spec.json` changes, run all three. Then fix every document that `check_docs.py` flags. The hand-written documents copy some spec figures, so they do not update themselves.

## Layout

```
docs/
  README.md  STATUS.md  VERIFICATION.md  SPEC_ISSUES.md  PROGRESS.md  PROGRESS_REVB.md
  FOUNDER_DECISIONS.md  BUILD_GUIDE.md  PRD.md  SAFETY_AND_COMPLIANCE.md
  COMPETITIVE.md  BUSINESS.md  WIRING.md  ANTHROPIC_QUESTIONS.md
  NAME.md  WEEK_12_FILM.md  GLOSSARY.md
  BOM.md  BOM.csv        (generated by bom.py)
  RISKS.md               (generated by gen_risks.py)
  bom.py  gen_risks.py  check_docs.py
  .gitignore
```
