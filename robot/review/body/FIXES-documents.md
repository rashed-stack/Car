# Document fixes: findings F1 to F11, and the documents brought into line with the 3D model and simulation

Date: 2026-12-04. Scope: `robot/docs` only, plus proposals P19 and P20 appended to `review/body/SPEC_CHANGES_PROPOSED.md`. Progress log: `review/body/PROGRESS-fix-docs.md`.

## In plain words

- The founder documents now say plainly that **revision B breaks some of its own safety rules** in the model, and that **revision C of the spec is being designed to fix them**. The old reassuring figures are gone or marked: no document says any more that reversing leaves 10.1 mm, that the robot stops on the desk "in every case", that the neck range has "0 collisions", or that the head nods from -30 to +35 degrees.
- A new list in SAFETY_AND_COMPLIANCE.md (section A6b) names each broken rule in one line: reversing near an edge (a wheel centre goes 3.3 mm past it in the model), a knock on a higher desk (26.3 N against a 12 N limit), a slippery desk sloping towards an edge, braking on a slope (margin 1.88 against 2), the slope figures, the head pitch range, the front keel screws, the microphone board and the sitting side tip.
- STATUS.md was rewritten. Every package line now matches that package as it is today. That includes the second review of the protocol, firmware, brain, integration, character and security, and the firmware fix in progress.
- A new founder decision, **number 20: adopt revision C**, due by week 3, because the keel plates are cut in week 4. Until it is decided, there are interim bench rules: no reversing near an edge in the tall pose or at a slant, no knock on a real desk until the force plate passes, and the head pitch clamped. The founder now has **20 decisions**.
- The document checker now reads the 3D model and simulation result files themselves. It **fails on a wrong safety limit**. It caught all **45 of 45** planted wrong figures, against 5 of the review's 13 for the old checker. It passes on the finished documents.
- Cost: no parts. The document changes cost nothing to build. Revision C itself needs the spec owner's decisions, a re-run of the 3D model and the simulation, and new safety-controller rules (not costed in any source).

## What was landed

The previous fixer's private copy (`scratchpad/fixsd/robot/docs`) was reviewed file by file against the repository (which had not changed since). It was kept, finished and corrected in this lane's copy (`scratchpad/revc/docs/robot/docs`), then copied into `robot/docs`. After the copy, `diff -rq` against the lane copy shows the two are identical (caches excluded).

Files changed: BOM.csv, BOM.md, bom.py, BUILD_GUIDE.md, BUSINESS.md, FOUNDER_DECISIONS.md, GLOSSARY.md, PRD.md, README.md, RISKS.md, gen_risks.py, SAFETY_AND_COMPLIANCE.md, SPEC_ISSUES.md, STATUS.md, VERIFICATION.md, WEEK_12_FILM.md, check_docs.py. New: test_check_docs.py.

Commands run in `robot/docs` after the copy:

```
$ python3 bom.py --check          -> contribution at three landed costs matches spec: OK; unverified lines 37/37
$ python3 gen_risks.py            -> wrote RISKS.md with 19 risks
$ python3 check_docs.py           -> TOTAL figures: 895  spec 814  source 79  derived 2  spec/source 0  FAIL 0
                                     labelled key figures checked against named spec fields: 161, mismatches 0
                                     measured figures checked against the CAD, drawings, simulation and package records: 66, mismatches 0
                                     RESULT: PASS
$ python3 -m pytest -q -p no:cacheprovider test_check_docs.py   -> 47 passed in 26.88s
$ cd ../design && python3 budgets.py   -> checks passed 377, warnings 3, failures 0; RESULT: PASS
```

## Per finding

### F1. Reversing in the tall pose under the 10 mm rule (blocker): documents fixed; design fault open (P11, P12, P18)

- **Changed.** Every document that quoted 10.1 mm reversing (STATUS, SAFETY A6 and A7, BUILD_GUIDE 3.3, FOUNDER_DECISIONS 13, RISKS notes) now gives the figures in `sim/results`:
  - reversing square-on: closest 9.3 mm standing and 5.3 mm tall;
  - reversing at a glancing angle: closest -0.3 mm standing and -3.3 mm tall;
  - reversing arcs: 8.6 / 5.7 mm.

  Each figure is marked as breaking the 10 mm rule, with its proposal. The resting 10.1 mm appears only as "the spec's figure, at rest". SAFETY A6b, FOUNDER_DECISIONS 20 and BUILD_GUIDE 3.3 give an interim bench rule: never reverse near a desk edge in the tall pose or at a slant until revision C. `gen_risks.py` now reads its simulation notes from `sim/results/*.json`, so RISKS.md cannot drift again.
- **Proof.** The `check_docs.py` stale rule for 10.1 mm is live because `sim/results/cliff.json` `summary_mm.reversing_worst` = 5.26 < 10. Measured rules tie the 5.3, 9.3, -0.3 / -3.3 and 5.7 mm quotes to `results/cliff.json`, `edge_sweep.json` and `edge_turn.json`. These planted errors are caught: S3 (tall 5.3 -> 10.3), S4 (glancing -> 10.3 / 13.3), S5 (minus sign dropped) and S12 (10.1 mm put back on a line with no reason).
- **Not done.** No design fix: this needs revision C (P11, P12, P18) and new firmware rules. The tall-pose and slanted reversing cases in the week-7 edge programme are written into BUILD_GUIDE 3.3 and STATUS section 3, but there is no measured edge-to-brake time yet.

### F2. Unattended docking against "never charge the hand-built pack unattended" (major): fixed in the documents

- **Changed** (previous fixer, reviewed and kept). PRD P3 and the M3 / G1 line now define "unattended": nobody touches the robot, and a person stays in the room. BUILD_GUIDE has rule 8 (the self-docking robot counts), the G1 row, and a fire-safe tray on the equipment list. Decision 19 (home-soak charging, by week 9) offers a certified catalogue pack, or charging the hand-built pack only while someone is present. This lane added the home-soak charging rule to STATUS section 3, step 7, and the interim rule to decision 20.
- **Proof.** `grep -n -i unattended robot/docs/*.md`: every G1 use carries the definition (PRD 34, 148; BUILD_GUIDE 75, 116; FOUNDER_DECISIONS 242).
- **Not done.** The certified pack is not priced (no source gives a price); the founder must decide 19.

### F3. check_docs.py missed wrong safety figures (major): fixed

- **Changed.** In the previous fixer's draft, reviewed and kept:
  - C, V, ms, J and m/s figures are extracted;
  - labelled rules tie every `safety_limits` figure in SAFETY A2 and BUILD_GUIDE 6 to its field;
  - the BUSINESS table is checked cell by cell;
  - DERIVED recomputes the reserve and the cash totals.

  Added in this lane:
  - **Result files.** 24 rules read `cad/out/check-report.json`, `expressive-poses.json`, `keepout-check-0/1/2.json`, `drawings/check-report.json` and `sim/results/*.json`; 7 rules read the other packages' records. A quoted figure must match to the precision it is written with. A missing result file is a FAIL.
  - **Superseded figures.** 13 rules, each live only while its result still contradicts the figure. The reason must be in the same sentence or table cell.
  - **Dead rules.** A results rule that matches no document fails.
  - **Self-count.** STATUS's quote of the checker's own counts must equal the run.
  - **Two edge-rule labels** in prose.
  - **`test_check_docs.py`.** 45 planted errors, each in its own copy. Each must make the checker fail with a FAIL line naming the changed file; the clean copy must pass. The 45 are the review's 13 verbatim (from the reviewer's `mutate.py`), 4 from the verifier, and 28 for model, simulation and package figures.
- **Proof.**
  - New checker: 45 of 45 caught (pytest: 47 passed).
  - Old checker, on the old documents, same planted errors where their text exists (`scratchpad/revc/docs/oldcheck/run_old.py`): 5 of 21 caught, and 5 of the review's 13, as the review reported. The old checker passed the old documents, which said "0 collisions" and "10.1 mm".
  - New checker on the old documents: exit 1 (43 superseded-figure lines, 30 measured-figure failures, 2 labelled mismatches).
- **Checks loosened.** None. Two of the previous fixer's draft rules were made stricter:
  - the general excuse no longer accepts the bare word "was" or any proposal id;
  - the excuse must be in the same sentence, not anywhere on the line.
- **Not done.** A results rule checks only sentences written in its pattern. The same figure worded differently elsewhere falls to the broad scan, which accepts any number found in the spec or sources. Prose claims are not checked by a script.

### F4. Hazards missing from SAFETY_AND_COMPLIANCE.md (major): fixed in the documents

- **Changed** (previous fixer, reviewed and kept). A new section A10, a hazard table, covers:
  - crush gaps (ISO 13854; EN 71-1 5 / 12 mm);
  - small parts and sharp edges (EN 71-1 / ASTM F963);
  - touch temperature (about 48 C, IEC 62368-1). The servo limits are internal case temperatures, and the spec has no shell limit.
  - battery abuse (IEC 62133-2).

  Each row has the borrowed limit, the design response, a week-9 test and "needs counsel". Pets, light emitters and magnets are named as not assessed (they are not in brief 05, as the verifier noted). PRD positioning now says the robot is "meant to meet" these rules and that none is yet checked.
- **Proof.** `grep -n "A10\|13854\|62368\|62133" robot/docs/SAFETY_AND_COMPLIANCE.md`; check_docs resolves the borrowed figures to brief 05.
- **Not done.**
  - No crush-gap check in the CAD.
  - No shell temperature limit in the spec.
  - No measurements.

### F5. Twelve-week cash leaves out the second unit and the equipment (major): fixed in the documents

- **Changed.** BUSINESS section 6 (previous fixer) has:
  - a second-unit row (week 11, three-person team only: USD 1,360.84 in parts, about USD 1,565 with contingency);
  - an unpriced bench-equipment row;
  - a paragraph reconciling about USD 3,050 for one robot, about USD 4,600 with the second unit, and brief 05's USD 5,000-15,000.

  This lane added the same second-unit and equipment note to the BUILD_GUIDE budget line and to STATUS section 3.
- **Proof.** `check_docs.py` DERIVED recomputes 3,050 and 4,600 from the spec (the two "derived" figures in BUSINESS.md).
- **Not done.** The equipment is still not priced: no source gives prices.

### F6. The USD 90 reserve does not cover USD 1-3 a month (major): documents fixed; spec change proposed (P20)

- **Changed.** BUSINESS section 5 (previous fixer) states that USD 90 over five years is USD 1.50 a month, and gives the USD 3 a month case: USD 374 a robot (25%) at USD 1,499 and USD 283 at USD 1,399. **P20 appended** to SPEC_CHANGES_PROPOSED.md: raise `price.per_unit_usd.security_update_reserve_5_years` to 180, with dependent contributions 438 / 374 / 277 and 347 / 283 / 186. The alternative is to keep 90 and state the assumption.
- **Proof.** DERIVED recomputes 1.5, 180, 374 and 283 from the spec; the planted error R6 (contribution 464 -> 484) is caught.
- **Not done.** The spec is not edited (ground rule).

### F7. "Lasts a working day" tested against 4 h (major): fixed

- **Changed** (previous fixer). PRD P4 now reads "It runs about 4 hours of mixed use, then docks itself to recharge" (spec 4.3 h; 2.4 h moving all the time).
- **Proof.** `grep -c -i "working day" robot/docs/*.md`: 0 in every file.

### F8. STATUS misquoted counts and edge figures (minor): fixed, and guarded

- **Changed.** STATUS.md was rewritten:
  - the cad, drawings and sim rows have the current figures;
  - edge figures are the closest approach over every floor, pose and angle in `sim/results`;
  - "also on slippery floors" and "17.2 mm turning" are gone;
  - the docs row quotes this run's own counts (895 / 161 / 66), and the checker fails if they differ.
- **Proof.** Measured rules for the CAD counts (24 / 9 / 0), drawings (154 / 0 / 1), sim claims (121 compared, 67 agree; 21 of 43 safety rows) and sim tests (40 = 35 + 5). These planted errors are caught: C1, C8, S1, S2 and D2 (the self-count).

### F9. Buy-first parts missing from the BOM ordering plan (minor): fixed in the documents

- **Changed** (previous fixer, in `bom.py`, which generates BOM.md and BOM.csv):
  - the camera is ordered as 2 candidates in week 0 (the parts list still prices 1);
  - new week-0 line: Micro-Fit 3.0 housing and header;
  - new week-2 line: the flex-rig drive;
  - the hub-motor long-lead note says the USD 40 is from memory and asks for a written quote.

  BUILD_GUIDE's equipment table lists the flex-rig drive.
- **Proof.** `python3 bom.py --check` OK; prototype total unchanged at USD 1,360.84. BOM.md line 132 (camera, 2, week 0), line 148 (Micro-Fit), line 173 (flex-rig drive).
- **Not done.**
  - No DDSM210 quote was obtained (no web access was used).
  - The shutter wire, sleeve and spring, and the silicone kit, are not separate lines. The verifier found them already disclosed: they are inside the crest lever kit, and "not a separate line".

### F10. Revision A leftovers in spec.json and MASTER_SPEC.md (minor): proposal written (P19)

- **Changed.** **P19 appended** to SPEC_CHANGES_PROPOSED.md. Line numbers were checked with grep on the official spec today:
  - "input e-fuse" at MASTER_SPEC 365 and 549 and spec.json 614;
  - "shutter blade" at spec.json 5343 and 3161, and MASTER_SPEC 172, 188, 242 and 1062;
  - 18.7 J at MASTER_SPEC 1190 and spec.json 6258 (a duplicate of docs item 15).

  Item 4 is not proposed: the verifier refuted it. docs SPEC_ISSUES.md has a new section with items 25-29 that points to P1-P20.
- **Not done.** The spec is not edited (ground rule).

### F11. Counsel budget comes after the counsel work (minor): fixed in the documents

- **Changed** (previous fixer, reviewed). Decision 2 (week 1) now carries a small counsel budget owned by the founder. It covers the trademark search and the week-10 design-rights review, and asks counsel for a fixed quote. Decision 10 keeps the market choice in month 4 and points to decision 2.
- **Proof.** `grep -n -i counsel robot/docs/FOUNDER_DECISIONS.md`.
- **Not done.** No fee figure: no source gives one, so none is invented.

## The review's regressions list (REVIEW_REPORT.md), item by item

| Document said | Now | Guard |
|---|---|---|
| STATUS: CAD 23 pass, 1 warning; 350 of 350; 15 of 15; 0 collisions; 22 printed parts | 24 pass, 9 warnings, 0 fail; 210 of 350; 9 of 15; 3,770 of 9,135 blocked; 21 printed parts | Measured rules C1, C3, C4, C5, C7; stale rules for "0 collisions", "15 of 15" and "22 printed parts" |
| SAFETY A6: "9,135 positions: 0 collisions; all 15 named poses free" | "3,770 of 9,135 positions blocked; only 9 of 15 named poses are free" (P2) | C3, C4, C9 |
| SAFETY A2: head pitch -30 to +35 "never free of the head's own parts" | The spec's range, which P2 narrows; free only from -20 to +22.5 | C2, C10 |
| FOUNDER_DECISIONS 15: "found 0 collisions" | The tightened check finds the range not free; decision 15 is now conditional on P2 | Stale rule |
| SAFETY A3: side tip 22.7 | The spec's figure; the CAD gives 21.4-21.5 on the worst roller row (P8) | C6 |
| BUILD_GUIDE: head pitch -30 to +35 | Marked as the spec's range; clamp the bench rig to -20 to +22 | C10 |
| Reversing 10.1 mm everywhere | See F1 | S3, S4, S5, S12 |

## STATUS.md and the other packages

Each line quotes the package's own record, and `check_docs.py` checks the quoted figures against that record:
- protocol: 258 tests, 262 vectors;
- firmware: 108 of 108, then 111 after the integration fixes; brain lost to seated in 1,395 ms;
- brain: 508 tests; end-to-end 9 of 10;
- persona: 145 of 216;
- integration: 71 of 71 scenarios; brain lost 1,403.8 / 1,408.7 / 1,412.1 ms.

The second review (`review/mind/*-verdicts.md`) is quoted in each line it touches. Firmware is marked "fix started 2026-12-04, in progress", from `review/mind/PROGRESS-fix-firmware.md`; brain, persona and integration findings are marked open. Planted errors D1, D3 and D4 are caught.

## Founder decisions

20 decisions (`grep -c "^### [0-9]*\." FOUNDER_DECISIONS.md` = 20):
- 12 from the spec;
- 6 new in revision B;
- decision 19, home-soak charging (F2);
- decision 20, adopt revision C (new in this lane): by week 3, with interim bench rules.

## Not done

- No design was changed and no design fix was simulated. The rules revision B breaks stay broken until revision C (P1 to P20) is adopted and re-run.
- `design/spec.json`, `MASTER_SPEC.md` and `budgets.py` were not edited. Nothing in protocol, firmware, brain, integration, persona or app was touched; they were only read.
- The other packages' figures were quoted, not re-run. Their second-review fixes are in progress or open.
- No prices were found for the certified pack, the bench equipment, counsel or the hub motor.
- The previous fixer's simulation-side notes were not used here; the simulation fixes are recorded in `FIXES-simulation.md`.
- No git commit was made.
