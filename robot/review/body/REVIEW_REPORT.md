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
