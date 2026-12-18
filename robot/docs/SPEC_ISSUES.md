# Spec issues found while writing the founder documents

Each item: what the sources say, the evidence, and what these documents did instead. Nothing in `design/` was edited.

**What this means for you.** Revision C closed the issues the body review raised (items 25 to 29 below). Three small new ones were found while bringing these documents to revision C (items 30 to 32): none changes a safety figure, and the documents say what they used. Only the spec owner can change the spec.

## Revision A entries and what revision B did with them

Status refers to the rows of [design/rev-b/CHANGES.md](../design/rev-b/CHANGES.md).

1. **Open decisions have no dates or owners.** **Resolved in revision B, row D7e:** every open decision now ends with a decide-by date and "Owner: founder". FOUNDER_DECISIONS.md uses the spec's dates. *Revision A text:* `spec.json` `open_decisions` was a list of plain strings; dates were read from the twelve-week plan.

2. **Legs in public: two rules conflicted.** **Resolved in revision B, row AF13:** the stricter rule takes precedence. Legs are not mentioned in public until gate GL5; the leg segment of the week-12 film stays internal unless the founder decides open decision 1 otherwise. "Waddles" was also removed from the film list. FOUNDER_DECISIONS.md (decision 1), WEEK_12_FILM.md and BUILD_GUIDE.md section 8 follow this. *Revision A text:* `open_decisions[0]` and `mobility.week_12_video` offered the leg film as public proof while MASTER_SPEC 9.9 said legs are not mentioned in public until GL5.

3. **Wheel motor figures.** **Resolved in revision B, row D6:** the spec now records the brief 06 listing figures beside its assumed ones, uses the listed 260 g in the mass roll-up, keeps the conservative torque assumptions (0.2 N-m rated, 0.25 N-m placeholder) until gate G0, and adds to the gate a run without the 18 V boost at 9.0, 10.8 and 12.6 V and a noise test (at most 35 dB(A) at 1 m at 0.20 m/s). The supply-range conflict between listings stays open until the bench. *Revision A text:* spec 250 g and assumed torque; brief 06 listings 0.25 N-m rated, 0.85 N-m locked-rotor, about 260 g, up to 48 dB(A).

4. **Desk-edge margin at the old floor-confirmed speed.** **Resolved in revision B, rows D1a-D1f** (cliff timing stated, margin rules added, floor-confirmed cap 0.35 -> 0.25 m/s, reverse 0.10 -> 0.05 m/s, floor-confirmation rule defined) **and AF1** (turn rate 90 -> 65 deg/s). Simulated worst cases are in SAFETY_AND_COMPLIANCE.md section A6. *Revision A text:* spec stop distance 37.6 mm against a 40 mm sensor lead at the 0.35 m/s cap, which applied only while the depth sensor confirmed floor; the simulation left 0.7 mm.

5. **Knock force.** **Resolved in revision B, rows D2a, D2b and D2c:** separate limits, 8 N held and 12 N at impact; slow last 10 mm; silicone cap on the bill tip; a numeric surface rule. *Revision A text:* one 8 N figure; the simulation found 9.1 N steady and an 18-31 N peak on contact.

6. **Brake margin.** **Resolved in revision B, rows D3a and D3b:** the spec now states the step-brake figure (2.38 in revision B; revision C restates it, see item 25; rule at least 2.0), keeps the quasi-static figure separately, caps braking at 2.0 m/s2 on every path and ramps planned stops over 0.2 s. *Revision A text:* spec 2.99 quasi-static only; simulation 2.5 for a step.

7. **Gateway running cost is missing.** **Not resolved; deferred in revision B, row AF13c:** no source gives a figure; the founder must get quotes. FOUNDER_DECISIONS.md (decision 7) and BUSINESS.md still say "not given in the sources".

8. **Trademark search, counsel and workstation costs are missing.** **Not resolved; deferred in revision B, row AF13c:** not in any source; get quotes. Still "not in our sources; get a quote" in decisions 2, 9 and 10.

9. **Model identifiers in the spec and briefs.** **Resolved in revision B, row D7f:** the spec now says "the small fast model", "the mid-size model" and so on. The research briefs still name model tiers; these documents do not quote them.

10. **Gulf certification figure.** **Not resolved; deferred in revision B, row AF13c:** it is an inconsistency inside research brief 05, not the spec. SAFETY_AND_COMPLIANCE.md B1 still quotes both figures with the brief's own note.

11. **Founders' batch inventory cash was not stated.** **Resolved in revision B, row D7e:** `price.founders_batch_inventory_cash_usd` (landed cost x 200 and x 300). The figures equal our earlier arithmetic; BUSINESS.md now cites the spec.

12. **Contribution at USD 1,399 was not given.** **Resolved in revision B, row D7e:** `price.contribution_usd_at_1399` (437 / 373 / 276). The figures equal our earlier arithmetic; BUSINESS.md and FOUNDER_DECISIONS.md now cite the spec.

## Revision B

New issues found while bringing the documents up to revision B. In each case the documents use the safer or the more specific reading.

13. **Turn rate in the day-one list.** `mobility.day_one[1]` still lets the robot turn on the spot at up to 90 degrees a second, while `safety_limits.wheels.yaw_rate_deg_s` is 65 (row AF1) and `decision_log[7]` says 65. Used: 65 deg/s everywhere (the limit the spine enforces).

14. **Wade mass in three spec texts.** `open_decisions[4]` ("accept 2.66 kg"), `risks[13].why` ("the kit is 2.66 kg") and `decision_log[13].why` still quote the revision A figure; `undercarriages.wade.mass_g.design_mass_with_duck` is 2640 (row M22). Used: 2,640 g. `gen_risks.py` copies the risk text as written and adds the revision B figure in brackets; it fails if the spec text changes, so the note cannot outlive a fix.

15. **Fall energy in the risk list.** `risks[5]` says "18.7 J from 0.75 m"; `stability.fall_energy_from_0.75m_desk_J` is 18.4 (row M23). Used: 18.4 J; RISKS.md annotates as in item 14.

16. **Waddle and bank in the week plan.** `plan.weeks[6].body` still lists a "waddle and bank generator" in week 7, while row D7g defers waddle and bank (no protocol message; margins not checked with it running) and `mobility.day_one[1]` marks it deferred. Used: deferred; BUILD_GUIDE.md week 7 says so.

17. **Head size in the links table.** `links` (Head) and MASTER_SPEC's link table still say "120 x 98 x 84, plus 40 bill"; the revision B head is 130 x 98 x 88 (row M4; CAD). Used: 130 x 98 x 88 mm in BUILD_GUIDE.md.

18. **Crest wording in the demonstration script.** `demonstrations[2].script` and the BOM line "shutter blade" still speak of a blade closing over the camera; row AF8 says the camera is covered by the shutter slide. Used: "the shutter closes" in WEEK_12_FILM.md and PRD.md. The BOM line keeps the spec's item name.

19. **Dock ramp in MASTER_SPEC prose.** MASTER_SPEC section 10 still says the pad rim has "a 12 degree ramp"; `dock.size_mm.rim_ramp_deg` is 16 (row M26). These documents do not quote the ramp; if quoted, use 16.

20. **The new revision B decisions have no decide-by dates in the spec.** Revision B asks the founder to approve the keel connector layout (`keel_interface.connector_layout.status`), to accept neck and head moves in normal use (row AF2), to choose six or twelve skills (`brain.skills[3]`, row AF13b) and to confirm CRC-32 (row AF3), but these are not in `open_decisions`, so they carry no date. Used: dates read from the twelve-week plan, marked "ours" in FOUNDER_DECISIONS.md (then numbered 13-18; revision C renumbers them to follow the spec's 38, see the table at the end of that page).

21. **The week-2 neck rig has no pass rule in the spec.** `safety_limits.neck_head_keepout` says the envelope is to be confirmed "on the week-2 neck rig", and `plan.weeks[1]` names the rig, but no pass rule or method is given. Used: BUILD_GUIDE.md section 6.1 proposes one (drive the real neck slowly along the edges of the range with contact paint or a feeler; no contact allowed; shrink the range, never widen it, on a fail). It is our proposal, not a spec figure.

22. **Tall pose has no margin.** Hip 33 degrees is exactly the clamp (35 less 2); CHANGES.md lists it as not resolved. Used: stated as such in BUILD_GUIDE.md section 6; no figure changed.

23. **Wade walking-carriage heights.** `undercarriages.wade.envelope_with_duck_mm` keeps revision A's 406 / 392 mm because the Wade CAD was not rebuilt in revision B. These documents do not quote them. The CAD package rebuilt the Wade model in this round (ready stance 464.8 mm, spec 465); the walking-carriage heights are still to be recomputed by the CAD builder.

24. **Checker rule added for revision B.** Not a spec issue, recorded for traceability: `check_docs.py` had two rules that quoted revision A numbers (an allowance of 2.5 for the brake margin, taken from the revision A simulation, and a derived 20 g wheel-motor difference against the old 250 g). Both now follow the spec. Ten labelled revision B checks were added (top speed, reverse, turn rate, hip speed, knock held and impact, slope rule, Wade mass); see VERIFICATION.md.

## After the body review (findings F1 to F11, and the regenerated model and simulation)

These are recorded as spec-change proposals in `review/body/SPEC_CHANGES_PROPOSED.md`; revision C of the spec has now adopted them (the earlier "adopt revision C" question is closed, see the table at the end of [FOUNDER_DECISIONS.md](FOUNDER_DECISIONS.md)). The documents state the measured figures and name the proposal wherever the spec's figure no longer holds.

25. **Items 6 and 22 reopened.** Item 6, the brake margin, holds on level ground but not facing down a 7 degree slope (proposal P17). The tall pose (item 22) also loses the reversing edge margin (P12).
26. **Edge, knock and slope figures the model contradicts.** `stability.edge_stop_margin_mm` (reversing, and the resting basis), `slope.first_failure_by_friction_deg`, the knock surface tolerance and the sitting side-tip figure: proposals P8, P11 to P18.
27. **Head pitch range, keel screws, microphone board and part positions in the 3D model.** Proposals P1 to P7, P9 and P10.
28. **Input e-fuse and camera "blade" wording (finding F10).** MASTER_SPEC and `parts` still say "input e-fuse" where revision B has a Pi-branch e-fuse, and the camera landmark still says "shutter blade". Proposal P19, which also covers items 15 and 18 above.
29. **Running-cost reserve (finding F6).** `price.per_unit_usd.security_update_reserve_5_years` (USD 90) covers USD 1.50 a month, not brief 05's USD 1-3. BUSINESS.md section 5 states this; proposal P20 raises it to USD 180 or states the assumption.

## Revision C (the install of revision C into these documents)

Items 25 to 29 were closed by revision C ([design/rev-c/CHANGES.md](../design/rev-c/CHANGES.md)):

- **25 closed.** Brake margin: revision C restates it as 2.48 on level ground (rule at least 2.0) and per slope (`stability.brake_margin_by_slope`); facing down the 7 degree slope the simulation gives 2.14 (C-26). The tall pose no longer drives at all (`safety_limits.wheels.travel_poses`, C-25), so it has no reversing edge margin to lose.
- **26 closed.** Edge, knock and slope figures restated from the revision C runs (C-20 to C-29, C-62 to C-80); reversing is a retrace only (C-22). The one rule still broken in the model is the bench-gated shelf back-off (8.6 mm against 10, C-22), which stays off until the week-7 bench.
- **27 closed.** Head pitch free over its whole joint range in the 3D model, front keel screws reachable, microphone board inside the crown (C-1 to C-16); the commanded head pitch is held to -28 to +29 degrees (decision 26).
- **28 closed.** "Pi-branch e-fuse" and "shutter slide" (C-32).
- **29 closed as a decision.** The reserve text now says USD 1.50 a month; raising it is open decision 17 (C-42).

New, found while writing revision C into these documents:

30. **Risk 13 still quotes the revision B design mass.** `risks[12].risk` says "Mass creep: 2.505 kg design against a 2.75 kg cap", while `mass_g_target` is 2522 g. Used: RISKS.md keeps the spec's words and adds "[revision C: 2.522 kg, spec mass_g_target]"; `gen_risks.py` fails once the spec text changes, so the note cannot outlive the fix. For the spec owner: change the risk text.
31. **Decide-by wording.** Open decisions 24, 25 and 38 end "[Decide before ...]" where the others end "[Decide by ...]". Not wrong, but a reader or a script looking for "Decide by" misses three. Used: `check_docs.py` reads both forms.
32. **Home-soak charging is not an open decision.** The earlier docs page asked how the self-docking prototype charges during the home soak (a hand-built pack is never left charging unattended, risk 15 fallback in `risks`; gate G1 asks for 50 unattended docking cycles). Revision C's 38 decisions do not include it. Used: FOUNDER_DECISIONS.md keeps it in a section of its own. For the spec owner: add it as decision 39, or state the rule for the soak in the plan.

