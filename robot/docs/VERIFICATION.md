# Verification (revision B)

Everything below was run in this container (Linux x86-64, Python 3.13, standard library only), from `robot/docs/`, on 2026-12-03, against `design/spec.json` revision B. No image was produced here, so no visual check was needed. Nothing here involves hardware; every robot figure in the documents is a spec estimate, a research-brief figure, a simulation result or a CAD measurement, labelled as such. **Not tested on hardware.**

## 1. Commands and their real output (trimmed)

### `python3 bom.py`

```
prototype total USD 1360.84 == spec 1360.84: OK
  group Brain and electronics: 494.45 OK
  group Power and dock: 217.94 OK
  group Actuators: 404.45 OK
  group Structure and finish: 244.00 OK
wade total USD 1336.94 == spec 1336.94: OK
production materials USD 575 == spec 575: OK
contribution at three landed costs matches spec: OK; unverified lines 37/37
wrote BOM.csv and BOM.md
```

Exit code 0. Revision B changed part masses but no price line, so the totals are the same as revision A's. The long-lead text in `bom.py` was updated: the hub motor mass is now the listed 260 g in the spec, and two notes were added (the split camera module and the silicone bill-tip cap).

### `python3 gen_risks.py`

```
wrote RISKS.md with 19 risks
```

Exit code 0. The simulation notes under the table were rewritten from the revision B simulation report. Two spec risk texts still quote revision A figures (18.7 J; 2.66 kg). The script copies them as written, adds the revision B figure in brackets (18.4 J; 2.64 kg), and fails if either phrase disappears from the spec ([SPEC_ISSUES.md](SPEC_ISSUES.md), items 14 and 15).

### `python3 check_docs.py`

First run against revision B, before any document was changed:

```
TOTAL figures: 412  spec 351  source 57  derived 0  spec/source 0  FAIL 4
labelled key figures checked against named spec fields: 28, mismatches 2
FAIL key figure: PRD.md: 'design mass of ... g' not in [2505, 2640]
FAIL key figure: SAFETY_AND_COMPLIANCE.md: 'Brake margin against pitching over | ...' not in [2.38, 2.5]
RESULT: FAIL
```

(The four figure failures were the revision A design mass in COMPETITIVE, GLOSSARY and PRD.) That first run missed most stale speeds and heights: the broad scan accepts any number found anywhere in the spec, and revision B keeps revision A's speeds as comparison figures. So the labelled checks were extended (section 2), and every document was read end to end.

Final run, after the documents were corrected:

```
spec numbers indexed: 653; source numbers: 1043; derived: 20
...
TOTAL figures: 573  spec 518  source 55  derived 0  spec/source 0  FAIL 0
labelled key figures checked against named spec fields: 90, mismatches 0
RESULT: PASS
```

Exit code 0. `python3 bom.py --check` also passes.

## 2. Changes to `check_docs.py`

Rules that quoted a revision A number, updated from the spec:

| Rule | Revision A | Revision B |
|---|---|---|
| Brake margin label | allowed the spec value or 2.5 (the revision A simulation's step-brake figure) | allowed `stability.brake_margin` (2.38) or `stability.brake_margin_min_rule` (2.0) only |
| Derived-value table | held "2 x (260 - 250) g", the revision A wheel-motor mass gap | removed: the spec now uses 260 g, so the gap no longer exists |
| Contribution label | allowed the hand-typed 437 / 373 / 276 for USD 1,399 | reads `price.contribution_usd_at_1399` (same numbers, now in the spec) |

New labelled checks added for revision B (each must equal its named spec field; none loosens anything): floor-confirmed and top speed (`speed_floor_confirmed_m_s`), reverse speed (`reverse_m_s`), turn rate (`yaw_rate_deg_s`), hip speed (`joint_speed_deg_s.hips` and the two posture rates), knock held and impact force (limits and the simulated figures stored in the spec), slope rule (`slope.stop_and_sit_deg`), and Wade mass with the duck (design, roll-up and hard cap). No rule was removed or loosened. No document figure was changed to make a check pass; where a sentence quotes a revision A figure on purpose (the history in SPEC_ISSUES.md, comparisons in FOUNDER_DECISIONS.md and SAFETY_AND_COMPLIANCE.md), it was worded so that a labelled check does not mistake it for a current value, and it says "revision A" or "was".

### Negative test of the new checks

A scratch copy of the checker, in a folder outside this directory, with one file of revision A figures (top speed 0.35 m/s, 0.35 m/s where the depth sensor confirms floor, reverse 0.10 m/s, turn 90 deg/s, hip 90 deg/s, knock 9.1 N held and 31 N impact, slope rule 5 degrees, Wade mass 2.66 kg, brake margin 2.5, design mass 2,540 g):

```
labelled key figures checked against named spec fields: 11, mismatches 11
...
RESULT: FAIL
```

All 11 were caught. The revision A negative test (design mass, hard cap, runtime, retail, battery, contribution, brake margin, unknown price, bad link, model name) still applies; its rules were not changed except as listed above. **The broad figure scan is still weak**: it accepts any number that appears anywhere in the spec or the sources, and revision B keeps several revision A figures for comparison. The labelled checks and the manual read are what catch stale values.

### Scratch scan for revision A phrases (one-off script, not kept)

A list of revision A figures and words (2,540 g, 2.66 kg, 0.35 m/s, 0.10 m/s, 90 deg/s, 332 mm, 286 mm, 2.99, 18.7 J, 22.3 degrees, blade, waddle, 9.1 N, 18-31 N, CRC-16, "input e-fuse" and others) was searched in every document. Every remaining hit was read: each is either a deliberate comparison labelled "revision A" or "was", a spec text quoted with its correction, the brain-to-spine link's own CRC-16 (which revision B keeps), or an unrelated number (for example the brief 05 2.5 price floor).

## 3. One-off checks (scripts not kept)

- Every Markdown table row has the same number of cells as its header: 0 mismatches.
- Each of the 14 founder documents (the 13 before plus STATUS.md) contains "What this means for you" exactly once.
- No model tier name or model identifier appears in any document (the only hits for the search are research-brief file names inside links, which the checker ignores).
- Size: the folder is 304 kB; the largest file is BUILD_GUIDE.md at 28.7 kB.

## 4. Where the STATUS.md figures come from

STATUS.md quotes each package's latest result as that package states it. The figures for design, cad, drawings and sim are from their revision B runs (cad: 23 pass, 1 warning, 0 fail; heights 308.8 / 315.6 / 318.1 mm; drawings: 141 passed; sim: 22 tests passed, 89 claims with 60 agree). Protocol, firmware, brain, persona and integration were being updated at the same time; their lines say "as of this writing" and were read from their own README, VERIFICATION or progress files late on 2026-12-03. The character's unseen-test score, 145 of 216 scenario-trials (67 percent) on set r7, is from persona/README.md.

## 5. What was not checked, and why

- **Figures in table cells without a unit or "USD" prefix** are not extracted (for example the unit-economics table in BUSINESS.md). They were checked by hand against the spec.
- **Prose claims** (who does what, what a rule says) are checked only by reading against the spec, CHANGES.md and the sibling packages. No script checks them.
- **Decide-by dates for decisions 13-18** are our reading of the twelve-week plan; the spec gives none ([SPEC_ISSUES.md](SPEC_ISSUES.md), item 20).
- **The week-2 neck rig pass rule** and the other bench-test pass rules in BUILD_GUIDE.md section 6.1 are our proposals where the spec gives no rule (item 21).
- **Legal dates and costs** are copied from research brief 05 and carry "confirm with counsel". Not legal advice.
- **Sibling packages being updated in parallel** (protocol, firmware, brain, persona, integration) were not re-run here.
- **Hardware.** Nothing. The assumptions a bench must confirm are listed in SAFETY_AND_COMPLIANCE.md section A7 and BUILD_GUIDE.md section 6.1.
