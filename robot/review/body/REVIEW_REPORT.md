# Body review: final independent check

Date: 2026-12-03. Checked from a fresh private copy of `robot/` at commit d72760c (working tree clean), rebuilt from
clean: CAD with Wade and its three checks, drawings, simulation, documents and `design/budgets.py`. Nothing was fixed
by this check. Nothing has been built or tested on hardware.

## In plain words

The 3D model and the drawings were fixed properly. The simulation and the founder documents were not changed at all.

- **3D model and drawings: honest now.** The old checks could not see parts running into each other. The new checks
  look at every pair of parts and fail on any overlap that is not on a named list. I re-ran everything from scratch
  and got the same numbers the fixers reported. A separate overlap tool written by a reviewer agrees that no real
  overlap is hidden. Seven of the eleven model findings are fixed. The other four need a change to the spec. Each has
  a written proposal (P1, P2, P3, P8), and the model warns about each one by name.
- **The honest model shows real problems.** The head cannot nod through its full stated range: the head pitch is
  clear only from -20 to +22.5 degrees, not -30 to +35. Six of the 15 named head poses collide, and 3,770 of the
  9,135 positions in the spine's safe range are blocked. The two front screws that hold the duck to its wheeled
  base cannot be reached. The microphone board does not fit in the top of the head. These are design problems that
  were always there, not damage done by the fixes.
- **Simulation and documents: nothing landed.** All 21 findings there (D1 to D10, F1 to F11) are still open. The
  fixer's work exists only in a private copy that was never copied back, and proposals P11 onward were never written.
  That includes the three blockers. In the tall pose, **reversing toward a desk edge stops 6 mm from it against a
  10 mm rule**, and at a glancing angle it **goes past the edge**. The report and the documents still say 10.1 mm.
- **The documents now contradict the model.** STATUS, SAFETY_AND_COMPLIANCE and FOUNDER_DECISIONS still say the
  safe range has "0 collisions", "all 15 named poses free" and "head pitch -30 to +35", with 22 printed parts. The
  model now says otherwise. The documents' own checker still prints PASS because it does not test these claims.

Overall: **not clean.** Do not take the safety figures in the simulation report or the founder documents at face
value until the simulation and document fixes land.

## Every finding

Status key:
- fixed: gone, and a check now guards it.
- not-fixed: nothing changed in the package.
- open-needs-spec-change: recorded in SPEC_CHANGES_PROPOSED.md and stated plainly in the package.

| id | package | severity | verdict | status | evidence (this run) |
|---|---|---|---|---|---|
| M1 | cad | major | confirmed | open-needs-spec-change (P1) | The tub floor now has 9 mm access holes and keel_screw_length passes. The rear pair are clear from below once the battery is out. The front pair are still blocked by the hip servos (1,253 mm3 each; the reviewer's tool gives 702 mm3), and keel_screw_access warns naming P1. |
| M2 | cad | major | confirmed | open-needs-spec-change (P2) | The head sweep now includes the wrist bracket and cradle and uses the contact rule. H2 is free only from -20 to +22.5 of -30 to +35; 210 of 350 poses free; no placeholder contacts. expressive.py: 9 of 15 free. keepout.py: 3,770 of 9,135 blocked (FAIL). |
| M3 | cad | major | confirmed | open-needs-spec-change (P3) | The eye turrets and crest pocket are trimmed. head_shell_upper/mic_array is 275 mm3 (0.71 mm deep), a WARN naming P3. The crest blade touches the mic at the 5 deg detent (23 mm3). cad SPEC_ISSUES entry 5 is marked "Reopened". |
| M4 | cad | major | partly | fixed | All rigid pairs are tested, same link included; an unlisted overlap FAILs (exit code 1). This run: 0 unlisted, 7 listed spec conflicts (WARN), 4 parts outside their shell, all listed. The reviewer's independent pairs.py finds nothing else beyond thin surface fits under 0.13 mm. |
| M5 | cad | minor | partly | fixed | keel_plate_features passes on 24 features with a 3 mm web round the slot. The drawings check passes "every hole and slot drawn on sheet 06 is cut in the CAD". |
| M6 | cad | major | confirmed | fixed | The liner is kind 'sheet', UL94 V-0 PC 0.5 mm, printed False; battery_liner and stated_walls pass. PRINT_GUIDE says "Do not print it". Sheets 13 and 13b say "not printed". No liner STL. |
| M7 | cad | minor | confirmed | fixed | The wall check passes for the fenders. PRINT_GUIDE shows a fender wall of 1.64 / 1.76 mm (p5 / median). The fender mass of 19 g against 14 g is a WARN naming P9. |
| M8 | cad | minor | partly | fixed | stl_bodies passes: all 21 printed STLs are one watertight body each. |
| M9 | cad | minor | confirmed | fixed | print_sizes passes: 21 parts within 0.3 mm of their STL. |
| M10 | drawings | minor | partly | fixed | data-cad comparison added. The eye-turret width (118.56) and the sheet 06 keel dimensions are now checked against the CAD: 154 pass, 0 fail, 1 WARN naming P10. Coverage is still a short required list, not every dimension. |
| M11 | cad | minor | partly | open-needs-spec-change (P8) | The side_tip_sitting check gives 21.4 / 21.5 deg on the worst roller row against the spec's 22.7 "conservative"; WARN naming P8. The spec, MASTER_SPEC, budgets and SAFETY A3 still say 22.7. |
| D1 | sim | blocker | confirmed | not-fixed | sim/ is byte-identical to before. The rebuilt SIM_REPORT still has worst reversing 10.1 mm, and glancing approaches are not simulated. |
| D2 | sim | blocker | confirmed | not-fixed | Tall-pose reversing is not simulated in robot/sim, and no proposal was written. |
| D3 | sim | major | confirmed | not-fixed | Slope first-failure figures 10 / 12 / 14 unchanged. |
| D4 | sim | major | partly | not-fixed | The cliff sensor is still a zero-width ray. The beam width is unknown (needs a bench measurement). |
| D5 | sim | major | confirmed | not-fixed | There are no surface-error knock rows. No proposal. |
| D6 | sim | major | confirmed | not-fixed | There is no slope-plus-edge case. |
| D7 | sim | major | confirmed | not-fixed | report_text.py and make_report.py are unchanged. There is still no knock test: 22 tests, same as before. |
| D8 | design | minor | confirmed | not-fixed | Not in SPEC_CHANGES_PROPOSED.md (P17 was only drafted). The spec still says 2.38. |
| D9 | sim | minor | confirmed | not-fixed | The margins are still taken after the robot settles. |
| D10 | sim | minor | partly | not-fixed | The 20 "not comparable" rows are unchanged. |
| F1 | sim/docs | blocker | confirmed | not-fixed | 10.1 mm reversing is still in SIM_REPORT, STATUS, SAFETY and the spec. |
| F2 | docs | major | partly | not-fixed | The PRD and BUILD_GUIDE still say "50 unattended ... dock cycles" with no supervision rule. |
| F3 | docs | major | confirmed | not-fixed | check_docs.py is unchanged. It still prints PASS, with 573 figures and 90 labelled. |
| F4 | docs | major | partly | not-fixed | SAFETY_AND_COMPLIANCE has no rows for crush gaps, small parts or touch temperature. |
| F5 | docs | major | partly | not-fixed | BUSINESS section 6 is unchanged. |
| F6 | docs | major | confirmed | not-fixed | BUSINESS line 84 still says "covered by the USD 90 reserve". |
| F7 | docs | major | confirmed | not-fixed | PRD P4 still says "a working day" against 4 h. |
| F8 | docs | minor | confirmed | not-fixed | STATUS still says 550 / 79; the checker gives 573 / 90. |
| F9 | docs | minor | partly | not-fixed | The BOM ordering table is unchanged. |
| F10 | design | minor | partly | not-fixed | MASTER_SPEC still says "input e-fuse" (lines 365, 549). Not in SPEC_CHANGES_PROPOSED (P19 drafted only). |
| F11 | docs | minor | partly | not-fixed | FOUNDER_DECISIONS is unchanged. |

## Refuted findings

None were refuted by the verifiers. Some findings were partly upheld:
- M4: the claim about N1 against the frame did not reproduce.
- M10: the sheet 12 width is already documented.
- D10: no disagreement was hidden.
- F10: item 4 was refuted.

## Proposed spec changes (review/body/SPEC_CHANGES_PROPOSED.md)

| id | finding | change |
|---|---|---|
| P1 | M1 | Move the front keel bolts to (+40, +/-8) and the boost board forward. |
| P2 | M2 | Set H2 to [-20, 22], with the envelope and named poses clamped to [-18, 20]. The other team's controller clamps and persona frames must follow. |
| P3 | M3 | A 56 mm microphone board at x 38.5. About 0.18 mm still needs settling. |
| P4 | M4 | Fan and tail servo positions against the torso shell. |
| P5 | M4 | Glide board position. |
| P6 | M4 | Depth sensor position. |
| P7 | M4 | Hip servos 0.7 mm through the hull bilge. |
| P8 | M11 | Sitting side-tip 21.4 deg, with its basis stated. |
| P9 | M7 | Fender spec mass 14 g raised to about 19 g. |
| P10 | M10 | Head width about 114 raised to 118.6 across the eye turrets. |

The fixers report that a variant build with P1 to P7 applied gives 15 of 15 poses free, 0 of 9,135 positions
blocked and all four keel screws reachable. I did not re-run that variant.

Not recorded, though the simulation fixer's notes name them: P11 to P20 (D1 to D9, F6, F10). Until they are
appended, D8 and F10 have no proposal.

## Headline numbers after the fixes (this run, from clean)

| item | before the review | now | explained by |
|---|---|---|---|
| CAD build | 67 + 24 parts, 0 invalid | 67 + 24, 0 invalid; STEP 4.71 / 4.90 / 3.84 MB; GLB 1.82 MB | - |
| CAD check | 23 pass, 1 warn, 0 fail | 24 pass, 9 warn, 0 fail, 1 info | M1 to M11 (new checks; each WARN names a proposal or a measured finding) |
| Expressive poses | 15 of 15 | 9 of 15 | M2 (bracket, H3 and contact rule now in the test) |
| Safe range (keepout) | 9,135 samples, 0 blocked | 9,135 samples, 3,770 blocked (FAIL) | M2 |
| Head sweep | 350 of 350 | 210 of 350; H2 free -20 to +22.5 | M2 |
| Heights | 308.8 / 315.6 / 318.1; Wade 464.8 | same | - |
| Print guide | 22 parts | 21 parts, about 534 g, about 19 h | M6 (liner is sheet) |
| Drawings check | 141 pass | 154 pass, 0 fail, 1 warn (P10); PDF 15 pages | M5 and M10 (new checks) |
| Simulation | 22 tests; 89 claims 60 / 20 / 1 / 8 | identical; SIM_REPORT byte-identical | nothing changed |
| Documents check | PASS | PASS (573 figures, 90 labelled, 0 mismatches); bom.py and gen_risks.py unchanged output | nothing changed |
| budgets.py | PASS, 3 warnings | PASS: 377 passed, 3 warnings, 0 failures | - |

**No check was loosened.** I compared the check scripts with 846d310 using read-only git.
- cad check.py, expressive.py and keepout.py: the 50 mm3 threshold was replaced by a stricter contact rule (over
  0.5 mm3 and 0.1 mm deep), same-link pairs were added, and an unlisted overlap now FAILs with exit code 1.
- params.json: the intended-nesting list was pruned, not widened.
- drawings check.py: only additions.

## Regressions and new observations

1. **The documents now contradict the CAD package.** This is not a broken check, but it is a regression in what the
   documents tell the founder.
   - STATUS line 16 still gives the old CAD row: 23 pass, 1 warning, 350 of 350, 15 of 15, 0 collisions, 22 printed parts.
   - SAFETY_AND_COMPLIANCE line 96: "9,135 positions: 0 collisions; all 15 named poses free". Line 32: "head pitch
     -30 to +35 ... (never free of the head's own parts)".
   - FOUNDER_DECISIONS line 108: "found 0 collisions".
   - SAFETY line 57: side tip 22.7.
   - BUILD_GUIDE line 127: head pitch -30 to +35.

   check_docs.py does not read the CAD results, so it still passes.
2. Local thin walls under 0.8 mm (WARN, not fixed): battery_hatch 5.9%, head_shell_lower 5.5%, neck_upper_link 8.6%
   of their area.
3. The 0.1 mm depth part of the contact rule sits near tessellation noise. With the reviewer's own meshing,
   head_shell_lower/speaker chamber (142 mm3, 0.13 mm) and torso_shell/fender_right (6 mm3, 0.13 mm) come just over
   it. check.py's meshing puts them under. Both are surface fits, not real interference. The left/right asymmetry of
   the fender contact is worth a look.

## Still open

Needs a spec decision: P1, P2, P3, P4 to P7, P8, P9 and P10, plus the unwritten proposals for D1 to D9, F6 and F10.

Needs the simulation and document fixes to land:
- every D finding;
- every F finding;
- the documents brought into line with the CAD results.

Needs hardware:
- the 45 ms time from desk edge to brake, which nobody has measured;
- the cliff sensor beam spot and how it behaves at a partial edge (D4);
- the real floor friction behind the slope rule (D3, D6);
- the knock forces with the real depth error (D5);
- the STS3250 at 12.6 V;
- printed fit of the keel screws, the head and the microphone board;
- the hand-built pack and how charging is supervised (F2).

---

## Second re-check (simulation and document fixes, D1-D10 and F1-F11)

Date: 2026-12-04. Lane: recheck2. A fresh private copy of all of `robot/` (`scratchpad/revc/recheck2/robot`), rebuilt from
clean. I did not write the fixes and did not use their numbers: every figure below comes from a command I ran. I did not
edit `sim/` or `docs/`. Progress log: `review/body/PROGRESS-recheck2.md`. My scripts: `scratchpad/revc/recheck2/work/`
(`plant_docs.py`, `plant_sim.py`).

### In plain words

- **The simulation fixes are real.** I re-ran the whole simulation from nothing (about 61 minutes). It gives exactly the
  report and results the fixer landed. It now tests every approach angle, both poses, slopes, wider sensor beams and the
  knock on a higher desk, and it measures the closest the wheel gets to the edge. It shows the robot breaking 21 of its
  43 safety rules in the model. Each break is listed openly and tied to a written spec proposal (P11 to P18). I planted
  three broken safety results in a copy, and the simulation checks failed on all three.
- **The documents are mostly fixed, and they now tell the truth about the broken rules.** The old "10.1 mm reversing",
  "every case", "0 collisions" and "working day" claims are gone or explained. The battery, hazard, budget, reserve,
  counsel and parts-list fixes are there.
- **But the document checker still cannot be trusted with safety figures.** I changed three safety figures to wrong
  values: a desk-edge gap from 12.3 to 22.3 mm, the safety sit deadline from 1.5 to 2.5 s, and a reversing gap from
  8.6 to 10.6 mm (which would make a broken rule look met). The checker printed PASS all three times. It caught only 2
  of my 9 planted errors. It catches the 45 errors its own test plants, because it was written for those.
- **The document check fails today on the official files.** The firmware team rewrote its results file at 04:00 (now
  149 of 149 tests). STATUS.md still says 108 of 108, so `check_docs.py` prints FAIL and 2 of its own 47 tests fail.
  One of those failures is a new blind spot: a wrong materials cost (USD 625) is no longer caught, because the number
  625 now appears in the firmware file.
- **Overall: not clean.** 20 of 21 findings are fixed or carried properly to a revision C proposal. F3 (the checker
  misses wrong safety figures) is not fixed, and the documents check is failing in the official tree. Fixing this costs
  no parts: a few hours to tie each safety figure in the documents to its named spec field or result file, and one
  STATUS.md update.

### What I ran (all in the private copy, heavy jobs under `nice -n 19`, one at a time)

| command | result |
|---|---|
| `sim/run_all.sh` from clean (results/ and models/ emptied first) | finished, about 61 min wall (13:03-14:04; the first attempt was killed by a machine reboot). make_report: 121 claims = 67 agree / 1 beyond a rating / 34 disagree / 19 not comparable; 21 of 43 safety rows disagree, 21 listed with a proposal, 0 unlisted, 0 stale. pytest 35 passed, 5 xfailed |
| compare with the repository | `SIM_REPORT.md` byte-identical; every `results/*.json` identical except the `wall_s` field of edge_sweep and edge_turn |
| `design/budgets.py` | 377 passed, 3 warnings, 0 failures, RESULT: PASS |
| `docs/bom.py --check` | prototype USD 1,360.84, Wade 1,336.94, materials 575: OK; BOM.md and BOM.csv byte-identical |
| `docs/gen_risks.py` | 19 risks; RISKS.md byte-identical |
| `docs/check_docs.py` (current official files) | **RESULT: FAIL**: 895 figures, 161 labelled, 66 measured with **2 mismatches** (STATUS.md firmware "108 of 108" and "1,395 ms" no longer match firmware/VERIFICATION.md) |
| `docs/check_docs.py` with firmware/VERIFICATION.md taken from commit 9d1875b (the version the docs fix was written against) | PASS: 895 / 161 / 66, 0 mismatches |
| `docs/test_check_docs.py` (current files) | **2 failed, 45 passed**: the clean copy fails (above), and planted error R4 (materials 575 -> 625) is no longer caught |
| same, with the 9d1875b firmware record | 47 passed |

### Planted errors

Documents (`work/plant_docs.py`; one change per copy; with the 9d1875b firmware record so the clean copy passes;
"caught" = a FAIL line naming the changed file). None of these is in `test_check_docs.py`.

| plant | caught? |
|---|---|
| **K1** SAFETY A6b: depth-fault worst case 12.3 -> 22.3 mm | **no** (PASS) |
| **K2** SAFETY: safety sit from tall, deadline 1.5 s -> 2.5 s | **no** (PASS) |
| **K3** SAFETY A6: reversing arc standing 8.6 -> 10.6 mm (would read as meeting the 10 mm rule) | **no** (PASS) |
| X1 SAFETY: cone shortfall 15.0 -> 5.0 mm | no |
| X2 SAFETY A6b: brake margin on a 7 deg slope 1.88 -> 2.18 | no |
| X3 BUILD_GUIDE: step tail lift 4.75 -> 5.75 m/s2 | no |
| X4 SAFETY: slope rule label 7 -> 9 degrees | yes |
| X5 STATUS: edge-to-brake time 45 -> 25 ms | no |
| X6 SAFETY: held force on a higher surface 8.47 -> 7.47 N | yes |

Why: a figure with no labelled or measured rule falls to the broad scan, which accepts any number that appears anywhere in
spec.json or in about 30 source files (including other teams' VERIFICATION files). Most safety figures in the prose are
not tied to a rule.

Simulation (`work/plant_sim.py`; one change per copy of `sim/results`, then `make_report.py` and the result tests in
`tests/test_claims.py`; run on the repository's results and again on my fresh results, same outcome):

| plant | make_report | tests | check_docs |
|---|---|---|---|
| **K1** knock nominal impact 6.45 -> 15.0 N (limit 12), verdict "disagrees" | exit 1 (unlisted) | 2 fail | - |
| **K2** brain-lost sit 1,288 -> 1,650 ms (deadline 1,500), verdict "disagrees" | exit 1 (unlisted) | 2 fail | - |
| **K3** forward worst edge 19.2 -> 12.0 mm (rule 15), verdict left "agrees" | exit 0 | 1 fails (no-band test), so run_all.sh fails | PASS (4 documents quote 19.2 mm; not tied to the result) |
| X1 listed conflict made worse: tall glancing reverse -3.3 -> -30 mm | exit 0 | pass | FAIL (caught) |
| X2 an agreeing safety row deleted (knock bill-tip speed) | exit 0 | pass | - |
| X3 tall spin 13.1 -> 8.0 mm, "disagrees" | exit 1 | 2 fail | FAIL (caught) |

All three required simulation plants are caught by the full run. Two minor gaps: a listed conflict can get much worse
without failing any simulation check (only the documents catch it), and a deleted safety row goes unnoticed.

### Per finding

Status key: **fixed**; **fixed, design open (Pn)** = fixed in the package, the design fault stays for revision C under
that proposal; **not fixed**.

| id | status | evidence (this run) |
|---|---|---|
| D1 | fixed, design open (P11) | edge_sweep, 48 angles: reversing closest -0.3 mm standing, -3.3 mm tall at 76.25 deg; forward 12.5 / 12.7 mm at 88.75 deg (rule 15). Listed in known_conflicts; SIM_REPORT opens with them |
| D2 | fixed, design open (P12) | cliff.json reverses in both poses: closest 9.3 standing, 5.3 tall (6.0 at rest). Tall reversing also in edge_sweep, edge_turn (arc 5.7 mm), lowmu_cliff |
| D3 | fixed, design open (P13) | lowmu_tilt uses held slopes (bisection); first slide 13.0 / 11.25 / 9.0 deg at friction 0.5 / 0.4 / 0.3; strict xfail against the spec's 14 / 12 / 10 |
| D4 | fixed, design open (P14) | edge_cone: thin ray, 15 and 25 deg cones over seven cases; worst 15.0 and 19.3 mm under the rule; two safety rows listed |
| D5 | fixed, design open (P15) | knock surface -10 to +12 mm: +10 mm gives 26.3 N (limit 12); five knock tests incl. strict xfail at +10 mm. My plant K1 failed make_report and tests |
| D6 | fixed, design open (P16) | edge_slope at friction 0.3 to 9 deg, both poses; 5 and 7 deg rows listed |
| D7 | fixed | report prose generated from results (SIM_REPORT byte-identical after a clean run); make_report exits 1 on unlisted safety disagreement; 19 claim tests. My three plants all failed the run (two at make_report, one at pytest). Minor gaps: X1 and X2 above |
| D8 | fixed, design open (P17) | brake.json: margin 2.38 level, 2.00 at 5 deg, 1.88 at 7 deg; listed |
| D9 | fixed, spec wording open (P18) | every edge figure is the closest approach (`min_over_run_mm`), resting figure kept beside it (e.g. 9.3 / 10.1 mm) |
| D10 | fixed | reflex sit 0.963 vs 0.958 s "agrees"; 90 deg/s 9.49 vs 9.5 mm "agrees"; knock fault case stays "not comparable", as the verdict advised; new brain-lost sit safety row 1,288 ms vs 1,500 ms |
| F1 | fixed, design open (P11, P12, P18) | no document gives 10.1 mm except as "the spec's figure, at rest"; SAFETY A6/A6b, BUILD_GUIDE 3.3, RISKS, STATUS, FOUNDER_DECISIONS 13 and 20 quote 9.3 / 5.3 / -0.3 / -3.3 / 5.7 mm with an interim bench rule |
| F2 | fixed (founder decision 19 still to be taken) | PRD P3, BUILD_GUIDE G1 row and rule 8, decision 19: "unattended" = nobody touches it, a person stays in the room; fire-safe tray |
| F3 | **not fixed** | my three planted safety figures (K1-K3) all pass; 2 of 9 plants caught. The checker also fails today on the official files, and its own test R4 is no longer caught (see above) |
| F4 | fixed | SAFETY A10 hazard table: crush gaps (ISO 13854, EN 71-1), small parts, touch temperature (about 48 C), battery abuse; pets, emitters and magnets named as not assessed |
| F5 | fixed | BUSINESS 6: second-unit row (USD 1,360.84 / about 1,565), unpriced equipment row, reconciliation (about 3,050 / 4,600 vs 5,000-15,000); BUILD_GUIDE budget line |
| F6 | fixed, design open (P20) | BUSINESS 5: USD 90 = USD 1.50 a month; at USD 3 a month 374 (25%) and 283 |
| F7 | fixed | PRD P4: "about 4 hours of mixed use, then docks itself"; "working day" appears nowhere |
| F8 | fixed (but see regression R1) | STATUS edge figures from results; self-count 895 / 161 / 66 equals the run |
| F9 | fixed | BOM 4.2: camera 2 in week 0, Micro-Fit line, flex-rig drive; hub motor marked memory, quote asked for. Shutter hardware stays inside the crest lever kit (disclosed) |
| F10 | carried to revision C (P19) | P19 lists input e-fuse, shutter blade, 18.7 J with line numbers; spec not edited (ground rule) |
| F11 | fixed | decision 2 carries a week-1 counsel budget (owner: founder); decision 10 points to it |

### Regressions and stale figures

- **R1 (major, docs): the document check fails on the official tree.** `firmware/VERIFICATION.md` was rewritten at 04:00
  (149 of 149 tests, new layout). STATUS.md still quotes "108 of 108" and "1,395 ms", and check_docs.py prints FAIL.
  The checker is right to fail; STATUS.md needs the firmware line updated (and the rule's pattern updated to the new layout).
- **R2 (major, docs): the broad scan's whitelist grows with other teams' files.** The same firmware file now contains
  "625:8", so a wrong materials cost of USD 625 passes. Any figure written as a bare number is only as safe as the
  union of every number in about 30 files.
- **R3 (minor, docs):** the forward desk-edge figure 19.2 mm (BUILD_GUIDE, RISKS, SAFETY twice) is not tied to
  `cliff.json`; changing the result to 12.0 mm does not fail the documents check.
- **R4 (minor, sim):** a listed conflict has no bound (X1), and a deleted safety row is not noticed (X2).
- No document I read quotes a simulation or 3D-model figure that the current results contradict, apart from R1
  (another package's figure). No check was loosened that I could find; I did not diff every line of check_docs.py.

### Overall verdict

**Not clean.** 20 of 21 findings are fixed or correctly carried to a revision C proposal (P11-P20); the simulation fixes
reproduce exactly from clean. F3 is not fixed, and the documents check fails on the official tree today (R1, R2).

### Not done

- I did not re-run the CAD build or the drawings (not in this lane's scope); the documents' CAD figures were checked only
  through check_docs.py's measured rules against the committed `cad/out` and `drawings` result files.
- I did not re-render media or re-run the reviewers' own scripts. I did not check prices or any hardware figure.
- I did not edit sim/ or docs/, and did not re-check P11-P20 for engineering merit, only that each finding has one.
