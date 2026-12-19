# Verification

Section C.4 is the record of round 6's closing update (2026-12-19, after fix round 8). Section C.3 is the record of round 6's update (2026-12-19). Section C.2 is the record of the last closing round of 2026-12-17 (the status lines brought up to the last brain, firmware and body bundles). Section C.1 is the record of 2026-12-17 (closing stage 2: the status lines brought up to the last protocol, firmware, brain and integration bundles). Section C is the record of 2026-12-16, the revision C install of the docs (prepared in a private copy, not installed). Section 0 is the record of 2026-12-04, after the independent review of the body packages (findings F1 to F11 in `review/body/F-findings.md`) and after the simulation and 3D-model fixes landed. Sections 1 to 5 are the record of 2026-12-03 and are kept as they were, except section 4, which now describes where STATUS.md's figures come from.

## C.4 Round 6, closing update after fix round 8 (2026-12-19)

STATUS.md brought to the end of round 6. Each figure from the package's own record:

- brain: 2229 to 2289 tests passed (`brain/VERIFICATION.md`, suite-count, 2026-12-19, fix round 8 of round 6); the
  2229 of the commit the paid runs used is kept beside it;
- the round 6 bullet: the house rule's ninth review ("ready after fixes", R01 open) and the replay check of the paid
  runs on the final files (`design/rev-c/round6/CHECK-MIND-6.md`, "Ninth review"; `design/rev-c/round6/PAID-R10.md`,
  last section);
- integration: the free whole run of the ninth review on the final files (brain 2289, integration tests 73 and 73).

`test_check_docs.py`: the needle of D7 follows the new STATUS.md text ("revision C, 2289 tests passed"); it still
plants the stale 1963 that must be caught. No rule of `check_docs.py` changed; the figure count stays 1,029.

Before: `check_docs.py` RESULT: FAIL, only STATUS.md's brain count (2229 against 2289). After: `check_docs.py`
RESULT: PASS (1,029 figures, 232 labelled, 74 measured, 0 mismatches; 38 decisions); `test_check_docs.py` 68 passed.

## C.3 Round 6 (2026-12-19)

STATUS.md and README.md brought up to round 6 (`design/rev-c/ROUND-6.md`). Each count from the package's own record:

- brain: 1377 to 2229 tests passed (`brain/VERIFICATION.md`, suite-count, 2026-12-19, fix round 7 of round 6);
- drawings: 155 to 156 passed (`drawings/check-report.json`: 156 passed, 0 failed, 0 warnings; round 6 leftovers);
- persona: 120 tests passed (`persona/VERIFICATION.md`, update of the round 6 fix round), the r10 figures of
  `design/rev-c/round6/PAID-R10.md` and the r9 figure of `design/rev-c/round6/PAID-R9.md`;
- integration: round 6's end-to-end run with the real model (`design/rev-c/round6/PAID-R10.md`, section 9);
- a first bullet on round 6 at the top of STATUS.md and one line in README.md. The one new figure with a unit
  ("about USD 13", round 6's paid total of USD 13.08) raises the figure count from 1,028 to 1,029.

`test_check_docs.py`: the needles of C8 and D7 follow the new STATUS.md text ("drawings check: 156 passed",
"revision C, 2229 tests passed"); each still plants a wrong figure (141, and the stale 1963) that must be caught.
No rule of `check_docs.py` changed.

Before: `check_docs.py` RESULT: FAIL, only the two STATUS.md lines (brain 1377 against 2229, drawings 155 against 156);
`test_check_docs.py` 67 passed, 1 failed (`test_clean_copy_passes`). After: `check_docs.py` RESULT: PASS (1,029
figures, 232 labelled, 74 measured, 0 mismatches; 38 decisions); `test_check_docs.py` 68 passed.

## C.2 Closing stage 2, last round (2026-12-17)

Run from `robot/docs/` in a private tree with every revision C bundle applied in the order of `design/rev-c/apply/LANDING.md` (design.diff 42d53677 with `design/rev-c/budgets.py` 1936715e, protocol.diff 8ba071ea, firmware.diff 48755390, brain.diff 649aa199, persona.diff ec7122af, integration.diff 19277d19, cad.diff 6d6cf242, drawings.diff b3e7bc70, sim.diff 29b6bdd0 with the outputs archive 28071542), spec sha256 prefix 7c9fa276 (labelled C). Nothing was run on hardware; no paid model was called.

Before (this bundle as of C.1): `check_docs.py` RESULT: FAIL on four lines: STATUS.md's simulation tests "53 (51 pass" against the record's 54 and 52 (two lines), the firmware line "187 of 187" could not be read, and brain 1359 against the record's 1370. Two causes: the brain and sim bundles were re-made after this bundle, and the firmware record's newest round (CHECK-MIND round 4.1) no longer names its build, so the reader, which wanted "Release with ASan + UBSan" in the newest round's own bracket, found no count. The design line's "505 checks passed" was also stale (now 572) but no rule read it.

What changed:
- STATUS.md: design `budgets.py` 572 checks (was 505), simulation tests 54 (52 pass, 2 expected failures; was 53 and 51), brain 1370 tests (was 1359), this checker's counts (74 measured figures, 64 planted errors). Each figure was read from a command run in this round (the landed tree's `design/budgets-report.txt`, `sim` pytest, `brain/VERIFICATION.md` suite-count marker, and the brain suite of the fresh landing), none from a report text.
- `check_docs.py`, firmware count (`_fw_suite`): the count STATUS.md calls "with memory-error detectors" is the newest count of the full-suite row, and it must equal the count of the newest round in that row whose own bracket says "Release with ASan + UBSan" (today round 4, 187 of 187; round 4.1, also 187 of 187, added no test). A newer count without that phrase, or a row with no such round, fails. Not looser: a stale count fails as before, a count without the detectors fails as before, and a newer count with no build named now fails too, where the reader of C.1 found no row at all.
- `check_docs.py`, new rule (`_budgets`): STATUS.md's design line "`budgets.py`: PASS, N checks passed, W known warnings, F failures" must equal the counts in `design/budgets-report.txt` (written by `budgets.py --save` in landing step 1): the "  [PASS]", "  [WARN]" and "  [FAIL]" check lines (the four-space summary list of the warnings is not counted twice).
- `test_check_docs.py`: D7 plants the stale brain count 1359; new D9 (simulation tests 53 / 51) and D10 (`budgets.py` 505); new `test_firmware_count_must_be_the_newest_round_with_the_detectors` (a round "188 of 188 pass (... Release ...)" put in front of the row must fail). 64 planted errors, 68 tests.

```
$ python3 check_docs.py
TOTAL figures: 1026  spec 968  source 55  derived 3  spec/source 0  FAIL 0
labelled key figures checked against named spec fields: 232, mismatches 0
measured figures checked against the CAD, drawings, simulation and package records: 74, mismatches 0
founder decisions checked against the spec and the revision C decisions page: 38, mismatches 0
RESULT: PASS
$ python3 -m pytest -q -p no:cacheprovider test_check_docs.py
68 passed                                                 (about 50 s: 64 planted errors, the clean copy, the count, two firmware-row tests)
```

Each fix removed once (`design/rev-c/apply/docs/logs/close5_docs_mutations.log`): every one makes at least one test fail; the list is in `design/rev-c/apply/docs/REPORT.md`, last section.

## C.1 Closing stage 2 (2026-12-17)

Run from `robot/docs/` in a private tree with every revision C bundle applied in the order of `design/rev-c/apply/LANDING.md` (protocol.diff 8ba071ea, firmware.diff 4015cca9, brain.diff a41d9cb8, persona.diff e4d09c67, integration.diff 19277d19), spec sha256 prefix 7c9fa276 (labelled C). Nothing was run on hardware; no paid model was called.

Before: `check_docs.py` RESULT: FAIL on three STATUS.md lines (protocol 333 tests against the record's 334; the firmware line "180 of 180" could not be read; brain 1320 against 1359), and `test_check_docs.py` 59 passed, 1 failed (the clean copy). The cause: the protocol, firmware and brain bundles were re-made after this bundle.

What changed:
- STATUS.md: protocol 334 tests, firmware 187 of 187 (and 93 of 93 behaviour-scenario runs), brain 1359 tests, design `budgets.py` 505 checks, persona 99 tests, and the integration line now quotes the revision C record (integration/VERIFICATION.md section C: 82 of 82 scenarios agree; brain lost to seated 994.1 / 973.8 / 1,285.2 ms) and the landing run of 2026-12-17 (`run_all.sh` ALL PASSED; slowest sit 990.4 / 972.7 / 1,330.1 ms). Each count was taken from the landing run's logs of 2026-12-17 or from a command run now; none from a report text.
- `check_docs.py`, firmware count: the firmware record renamed its row from "Full suite, Release with ASan + UBSan ... | N of N pass" to "| Full suite (`ctest`) | N of N pass (<round>, <date>: Release with ASan + UBSan; ...". The reader now reads the new row. It still requires the newest round in that cell to say "Release with ASan + UBSan" before the next bracket, so the check is not looser (new test `test_firmware_count_needs_the_memory_error_detectors`).
- `check_docs.py`, integration figures: the two rules read `integration/VERIFICATION.md` section C (the revision C record; its newest table comes first) instead of `integration/REPORT.md`, which is still the revision B report.
- `test_check_docs.py`: D4 moved to the revision C integration times; D5 to D8 plant the stale protocol, firmware, brain and integration counts back; the firmware test above. 62 planted errors, 65 tests.

```
$ python3 check_docs.py
TOTAL figures: 1026  spec 968  source 55  derived 3  spec/source 0  FAIL 0
labelled key figures checked against named spec fields: 232, mismatches 0
measured figures checked against the CAD, drawings, simulation and package records: 73, mismatches 0
founder decisions checked against the spec and the revision C decisions page: 38, mismatches 0
RESULT: PASS
$ python3 -m pytest -q -p no:cacheprovider test_check_docs.py
65 passed                                                 (about 43 s: 62 planted errors, the clean copy, the count, the firmware row)
```

Each fix removed once (`design/rev-c/apply/docs/logs/close_docs_mutations.log`): the old firmware reader, the firmware reader without the ASan + UBSan condition, the integration readers back on REPORT.md, each of the three STATUS.md counts put back, the old checker counts: every one makes at least one test fail (the clean copy, the firmware-row test or D5 to D7).

The integration line's broad-scan entry for "1,330.1 ms" is matched by chance to a derived value in this checker's table (a known limit of the broad scan, part 1 in README.md); the figure itself is from the landing run's log and is not read by a rule.

## C. Revision C (2026-12-16)

Run in this container (Linux x86-64, Python 3.13, standard library plus pytest), from `robot/docs/`, against `design/spec.json` revision C (sha256 prefix 7c9fa276) in a private tree where every package carried its revision C bundle: design, cad and drawings with their outputs (`cad/out`, `drawings/check-report.json`), sim with `sim/results`, protocol 2.1 (generated files rebuilt), firmware, brain and persona patches. Integration was not re-run for revision C; STATUS.md says so. Nothing was run on hardware.

### Commands and their real output

```
$ python3 bom.py
prototype total USD 1376.84 == spec 1376.84: OK
  group Brain and electronics: 510.45 OK
  group Power and dock: 217.94 OK
  group Actuators: 404.45 OK
  group Structure and finish: 244.00 OK
wade total USD 1336.94 == spec 1336.94: OK
production materials USD 575 == spec 575: OK
contribution at three landed costs matches spec: OK; unverified lines 37/37
wrote BOM.csv and BOM.md                                  (rc 0, 0.05 s; a second run is byte-identical)
$ python3 gen_risks.py
wrote RISKS.md with 19 risks                              (rc 0, 0.05 s; byte-identical on a second run)
$ python3 check_docs.py
spec numbers indexed: 789; source numbers: 1857; derived: 30
TOTAL figures: 1024  spec 968  source 54  derived 2  spec/source 0  FAIL 0
labelled key figures checked against named spec fields: 232, mismatches 0
measured figures checked against the CAD, drawings, simulation and package records: 73, mismatches 0
founder decisions checked against the spec and the revision C decisions page: 38, mismatches 0
RESULT: PASS                                              (rc 0, 0.6 s)
$ python3 -m pytest -q test_check_docs.py
60 passed                                                 (about 33 s: 58 planted errors, the clean copy, the count)
```

### Before the changes (same private tree)

| Command | Result before |
|---|---|
| `bom.py` | AssertionError: it required the first-unit budget to be within USD 1 of the parts total times 1.15 (1,583.37), but revision C's spec rounds to USD 10 (1,580) |
| `gen_risks.py` | AssertionError: "spec no longer says '18.7 J from 0.75 m': remove the correction" |
| `check_docs.py` | RESULT: FAIL, 122 FAIL lines with every package at revision C (121 with the revision B packages) |
| `pytest test_check_docs.py` | 1 failed (the clean copy), 46 passed; the 46 passed only because the copy already failed on each file |
| `check_docs.py` on the untouched revision B tree | RESULT: FAIL, 2 FAIL lines: the firmware record changed format (test count and brain-lost time) |

### Script changes

- `bom.py`: the first-unit budget is checked as the parts total times 1.15 rounded to USD 10, the spec's rule (`round(total * 1.15, -1) == prototype_first_unit_budget_usd`); a founder bullet on the two side sensors (USD 16, decision 21); the keel connector order line now names decision 13 (was 14 in the revision B numbering).
- `gen_risks.py`: the two revision B corrections (18.7 J, 2.66 kg) are removed because the spec no longer says them; one new correction for risk 13, which still says 2.505 kg (it prints the spec's `mass_g_target` and asserts the spec still differs); the simulation notes now read the revision C claims, with prefixes built from the spec's own caps.
- `check_docs.py`, new checks: edge to brake (55 ms), brain lost to seated (lost_ms + sit budget, 1,400 ms), the deadline (1,500 ms), width over the side sensors (204 mm), the first-unit budget (USD 1,580), arc yaw (30 deg/s), the retrace allowance (200 mm), the materials row in BUSINESS.md (USD 575; planted error R4 had been let through by a stray 625 in another package's log); six superseded revision B figures flagged unless the sentence says revision B or "was" (0.25 m/s, 65 deg/s, USD 1,360.84 / 1,565, 2,505 g, 45 ms edge-to-brake, 1,283 ms), each live only while the spec differs; section 7, the 38 founder decisions (numbers, decide-by and safe answer against the spec and `design/rev-c/FOUNDER_DECISIONS.md`, a section per decision, "already built").
- `check_docs.py`, measured rules replaced (old, revision B -> new, revision C): reversing square-on standing and tall, glancing reverse, forward almost parallel, reversing arc tall, turning standing and tall, knock with the surface 10 mm higher, held force when higher, brake margin on a 7 degree slope, knock nominal and sensitivity -> forward at the cliff-only cap every approach angle, depth sensor wrongly confirming floor, retrace, unrestricted reverse (information), arcs, turning on the spot, shelf back-off, knock with the surface up to 10 mm off (impact and held), brake margin facing downhill, knock (revision C) and its sensitivity, slope rising under the robot. Head pitch "free only from X to Y" -> "free over its whole range, X to Y". Package records: protocol 2.0 -> 2.1, the firmware test count and brain-lost lines read the new record format, the brain count reads its `suite-count` marker, and the firmware brain-lost rule also accepts a capital B.
- `test_check_docs.py`: every mutation moved to the revision C text with the same intent (the count of reviewer mutations stays 13); C9, C10 and S12 now plant a superseded speed, the old 1,283 ms budget and the shelf back-off, because the figures they used to plant became true in revision C; N1 to N13 added for the new rules. 47 tests before, 60 now.

### Checks loosened (or that can be read as loosened)

1. The depth-sensor-fault KEY rule ("N mm if the depth sensor fails") now also accepts the spec's simulated worst case (`stability.edge_stop_margin_mm.depth_fault_worst`, 11.9 mm) as well as the rule (10 mm).
2. "Checks (tightened after the review): N pass, N warnings, N fail" now also accepts "warning" (one warning in revision C). Wording only.
3. The 17.5 mm stale rule is live only while the spec's depth-fault worst case is 17.5 mm (revision C's is 11.9 mm, and 17.5 mm is now the retrace result).
4. The revision B measured rule for a depth-sensor fault on a 7 degree down-slope was removed with no revision C replacement quoted by any document (the revision C slope rows are checked through the slope-rising rule and the spec's own fields).
5. The firmware brain-lost rule reads the minimum of "tall, parked" from the new record format (1,270 ms); the worst case (1,288 ms) is the spec's own field.

### Not checked by a script

The plain-language "What this means for you" openings were read by hand against the spec. VERIFICATION.md itself is not scanned for figures. The integration figures in STATUS.md are revision B's, marked as such. (Superseded 2026-12-17: see section C.1.)

## 0. After the body review (2026-12-04)

Run in this container (Linux x86-64, Python 3.13, standard library plus pytest), from `robot/docs/`, against `design/spec.json` revision B (unchanged), `cad/out/*.json` and `drawings/check-report.json` as the 3D-model fixes left them, and `sim/results/*.json` from the simulation fixes' full run. Nothing was run on hardware. The work was done in a private copy and copied back.

### Commands and their real output

```
$ python3 bom.py --check
contribution at three landed costs matches spec: OK; unverified lines 37/37      (BOM.md and BOM.csv regenerated byte-identical to the copy)
$ python3 gen_risks.py
wrote RISKS.md with 19 risks
$ python3 check_docs.py
spec numbers indexed: 653; source numbers: 1529; derived: 30
...
TOTAL figures: 895  spec 814  source 79  derived 2  spec/source 0  FAIL 0
labelled key figures checked against named spec fields: 161, mismatches 0
measured figures checked against the CAD, drawings, simulation and package records: 66, mismatches 0
RESULT: PASS
$ python3 -m pytest -q test_check_docs.py
47 passed in 25.28s          (45 planted errors each caught, the clean copy passes, the count test)
$ cd ../design && python3 budgets.py
  checks passed 377, warnings 3, failures 0
  RESULT: PASS (no failures; 3 warnings listed above)
```

### The checker before and after (finding F3)

The old `check_docs.py` on the old documents, with each planted error of the new test applied one at a time where its text exists (script `scratchpad/revc/docs/oldcheck/run_old.py`, outside the repository):

```
old checker, original docs, no mutation: exit 0 RESULT: PASS
old checker: 5 of 21 applicable planted errors caught
```

It caught 5 of the review's 13 errors (design mass, prototype budget, materials, contribution, held force), as the reviewer found, and none of the safety limits. It passed the old documents although they said "0 collisions", "all 15 named poses free", "head pitch -30 to +35" and "10.1 mm reversing". The new checker catches all 45 planted errors, and each failure names the file that was changed.

The new checker on the old documents (before this fix): exit 1, with 43 superseded-figure lines, 30 measured-figure failures (most of them rules whose sentence did not yet exist) and 2 labelled-figure mismatches.

### What the checker now does that it did not

- Extracts C, V, ms, J and m/s figures, and ties every safety limit in SAFETY_AND_COMPLIANCE.md A2 and BUILD_GUIDE.md section 6 to its named `safety_limits` field (previous fixer's work, reviewed and kept).
- Checks the BUSINESS.md unit-economics table cell by cell, and recomputes the USD 1.50 a month reserve, the USD 3 a month case and the twelve-week cash totals (DERIVED).
- **Reads the results.** 24 rules read `cad/out/check-report.json`, `expressive-poses.json`, the three `keepout-check-*.json`, `drawings/check-report.json` and `sim/results/*.json`, and 7 rules read the other packages' README, VERIFICATION or REPORT. A quoted figure must equal the result to the precision it is written with. If a result file is missing, the check fails.
- **Superseded figures.** 13 rules flag the old figures (10.1, 20.1, 17.5 and 17.2 mm edge figures; 14 / 12 / 10 degree slopes; side tip 22.7; 0 collisions and 15 of 15 poses; head pitch -30 to +35; 6.5 N impact; brake margin 2.38; "nothing fell"; 22 printed parts; reachable keel screws). Each rule is live only while the result file still contradicts the figure. The figure may stay only if the same sentence or table cell gives the reason (its proposal id, "at rest", "the spec states", "revision A").
- **No dead rules.** A results rule that matches no document fails, so rewording a sentence cannot switch a check off silently.
- **STATUS.md quotes this checker's own counts**, and they must equal the run (finding F8).

### Checks loosened

None of the earlier checks was loosened. Two choices that a reader should know about:
- `STALE_OK` (the general markers that let an old figure stay) no longer accepts the bare word "was" or any proposal id; each rule names its own proposals. Stricter than the previous fixer's draft.
- The previous fixer's draft let a reason anywhere on the line excuse an old figure. Now it must be in the same sentence or table cell. Stricter.

### Not checked by a script

- A results rule checks only the sentences written in its pattern. The same figure written another way elsewhere is caught only by the broad scan, which accepts any number found in the spec or the sources. The planted-error test shows the patterns work where the documents use them; it does not prove every sentence is covered.
- Prose claims (for example "revision C is being designed", what the other teams' reviews found) are checked by reading against the sources named in STATUS.md, not by a script.
- The figures quoted from protocol, firmware, brain, persona and integration are checked against their own records, not re-run. Those packages are being worked on (a firmware fix started on 2026-12-04).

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

- design: `design/budgets.py`, run on 2026-12-04 (377 passed, 3 warnings, 0 failures).
- cad and drawings: the result files `cad/out/check-report.json`, `expressive-poses.json`, `keepout-check-0/1/2.json` and `drawings/check-report.json`; `check_docs.py` checks each quoted figure against them. Heights, mass and print figures from `cad/CHECK_REPORT.md` and `cad/PRINT_GUIDE.md`.
- sim: `sim/results/*.json` (claims de-duplicated by name, as `sim/make_report.py` does) and the test count in `sim/VERIFICATION.md`.
- docs: this checker's own run.
- protocol, firmware, brain, persona, integration: each package's own VERIFICATION.md, README.md or REPORT.md as of 2026-12-04, checked by the quoted-figure rules; the review findings from `review/mind/*-verdicts.md` and the firmware fixer's progress file `review/mind/PROGRESS-fix-firmware.md`.

## 5. What was not checked, and why

- **Figures in table cells without a unit or "USD" prefix** are not extracted (for example the unit-economics table in BUSINESS.md). They were checked by hand against the spec.
- **Prose claims** (who does what, what a rule says) are checked only by reading against the spec, CHANGES.md and the sibling packages. No script checks them.
- **Decide-by dates for decisions 13-18** are our reading of the twelve-week plan; the spec gives none ([SPEC_ISSUES.md](SPEC_ISSUES.md), item 20).
- **The week-2 neck rig pass rule** and the other bench-test pass rules in BUILD_GUIDE.md section 6.1 are our proposals where the spec gives no rule (item 21).
- **Legal dates and costs** are copied from research brief 05 and carry "confirm with counsel". Not legal advice.
- **Sibling packages being updated in parallel** (protocol, firmware, brain, persona, integration) were not re-run here.
- **Hardware.** Nothing. The assumptions a bench must confirm are listed in SAFETY_AND_COMPLIANCE.md section A7 and BUILD_GUIDE.md section 6.1.
