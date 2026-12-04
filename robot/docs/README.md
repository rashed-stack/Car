# Founder's document set

This folder holds the founder's documents for Risha, a small duck-like home robot with Claude as its brain ("Risha, Powered by Claude"). They are written for a non-engineer who is deciding where to put money and time and is briefing new hires. Each document starts with "What this means for you".

Everything comes from [design/spec.json](../design/spec.json) and [design/MASTER_SPEC.md](../design/MASTER_SPEC.md) (both **revision B**; the change record is [design/rev-b/CHANGES.md](../design/rev-b/CHANGES.md)), the research briefs in [research/](../research/), and the simulation report [sim/SIM_REPORT.md](../sim/SIM_REPORT.md). Nothing has been tested on hardware; the robot has not been built. Estimates are marked as estimates and unverified figures as unverified.

Revision B in one line: the same duck, a repacked head and respaced neck, a slower top speed (0.25 m/s), slower reversing (0.05 m/s) and turning (65 deg/s), a gentler knock (8 N held, 12 N impact), a slope rule (7 degrees) and a safe range for the neck and head. Design mass 2,505 g.

**After the review.** A later independent review and fuller model runs found that revision B still breaks some of its own safety rules (reversing near a desk edge, a knock on a higher surface, a sloping desk near an edge, braking on a slope, the head pitch range, the front keel screws, the microphone board). Every document says so where it matters, and [SAFETY_AND_COMPLIANCE.md](SAFETY_AND_COMPLIANCE.md) section A6b lists them. Revision C of the spec is being designed to fix them (decision 20).

## Read in this order

| # | Document | What it answers |
|---|---|---|
| 0 | [STATUS.md](STATUS.md) | One page: what exists in each package, what is proven only in simulation, and the path to a physical prototype |
| 1 | [FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md) | The 20 decisions (12 from the spec, 6 new in revision B, 2 from the body review), each with a decide-by date, options, costs and a recommendation |
| 2 | [BUILD_GUIDE.md](BUILD_GUIDE.md) | Team, tools, week-by-week plan and gates, assembly order (revision B head and neck), first power-on, safety checks, the bench tests revision B depends on, leg track, what the film shows |
| 3 | [BOM.md](BOM.md) and [BOM.csv](BOM.csv) | Parts and prices, Wade kit, production estimate, ordering plan |
| 4 | [PRD.md](PRD.md) | Who it is for, testable promises, day one against later, the two ways it connects to Claude, privacy, offline, running cost, acceptance criteria |
| 5 | [SAFETY_AND_COMPLIANCE.md](SAFETY_AND_COMPLIANCE.md) | Safety concept, the revision B limits with their simulation evidence, the assumptions a bench must confirm, contact forces, battery; regulatory path by market; what goes to a lawyer |
| 6 | [COMPETITIVE.md](COMPETITIVE.md) | Risha against every robot in research brief 01; wins, losses, plans |
| 7 | [BUSINESS.md](BUSINESS.md) | Price, unit economics, founders' batch, one-off and running costs, cash by phase, assumptions that would break it |
| 8 | [WIRING.md](WIRING.md) | Rails, fuses, buses, connectors, keel pins and their positions, identity chip, neck cable, bring-up order |
| 9 | [RISKS.md](RISKS.md) | The 19 risks with early test, week tested and fallback, and notes from the simulation |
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
| `gen_risks.py` | Reads `spec.json` `risks` and writes `RISKS.md`. It fails if the number of risks in the spec changes. Two spec risk texts still quote revision A figures; it adds the revision B figure in brackets and fails if that spec text changes. The notes from the simulation are read from `sim/results/*.json`, so they follow the latest simulation run |
| `check_docs.py` | Self-check, in six parts. (1) A broad scan extracts every figure with a unit (g, kg, mm, USD, h, min, N-m, C, V, ms, J, m/s) and looks it up in `spec.json`, then the sources (MASTER_SPEC, the simulation report, the CAD check report and print guide, the drawings verification, the research briefs), then its own derived-value table. This scan alone proves little: a wrong figure that happens to appear anywhere in the spec passes it. (2) Labelled rules tie each key figure to one named spec field: design mass, hard cap, runtime, battery, prices, contribution, brake margin, speeds, turn and hip rates, knock forces, slope rule, Wade mass, and every safety limit in SAFETY_AND_COMPLIANCE.md A2 and BUILD_GUIDE.md section 6 (servo temperatures, neck clutch, stall limp, heartbeat, spine frame, battery voltages, fall energy, the three edge-gap rules, tilt, torque caps). (3) The BUSINESS.md cost tables are checked cell by cell. (4) Superseded figures (revision B values that the review or the latest runs showed are no longer true) fail unless the line says so. (5) Every relative link, model identifiers, and "confirm with counsel" on legal dates. (6) Figures quoted from the 3D model and the simulation (check counts, head pitch span, safe-range and named-pose counts, side tip, printed parts, claim counts, every edge, knock, slope and brake figure the documents quote) are read from the result files themselves (`cad/out/*.json`, `drawings/check-report.json`, `sim/results/*.json`) and must match to the precision written; the figures STATUS.md quotes from protocol, firmware, brain, persona and integration must match those packages' own README, VERIFICATION or REPORT; superseded figures are flagged only while the results contradict them; STATUS.md's quote of this checker's own counts must match the run; and a rule that no longer matches any document fails, so a reworded sentence cannot switch a check off silently. **PASS means: every figure it can read matches its source. It does not mean the design is safe** (see SAFETY_AND_COMPLIANCE.md A6b). `-v` lists every figure |
| `test_check_docs.py` | Planted-error test of `check_docs.py`: 45 single-figure errors, each in its own private copy; each must make `check_docs.py` fail with a FAIL line naming the changed file, and the clean copy must pass. The list holds the review's 13 planted errors verbatim, 4 from the verifier (stall limp, edge gaps, servo cut), and 28 for figures read from the 3D model, the simulation and the other packages (including putting back the superseded figures the documents used to quote; the list is in the test file). `python3 -m pytest -q test_check_docs.py` |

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
