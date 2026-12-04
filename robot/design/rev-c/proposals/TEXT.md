# Revision C, text lane: every recorded spec issue, decided

## In short (for the founder)

- We collected **191 issue entries** from 16 issue files (each package's SPEC_ISSUES.md, the review, the audit). Some entries group several small items.
- **64** of them are still visible in the revision B spec text, by a check run against the spec itself. Another 65 are not about spec text (they live in the protocol, firmware, brain or on the bench).
- **44** are fixed by this lane: 36 changes to spec.json and 21 text edits to MASTER_SPEC.md, plus 4 MASTER_SPEC sections now rebuilt from spec.json so they cannot drift again.
- **12** need you (the founder). They are now six new dated open decisions (13 to 18) plus existing decisions 1, 7 and 9.
- **3** need the mechanical designer (blade material, the tall-pose margin, the neck pose for walking).
- **22** are fixes inside one package only. **39** belong to the mechanical and motion-safety proposals P1 to P18 (other lanes). **71** need no action, each with a reason.
- **No change to the wire format.** Protocol 2.0 stays valid. Three protocol sentences should follow the spec wording (listed below).
- The safety budget check (budgets.py) still **passes**, with the same 3 warnings as revision B, both for this patch alone and after the mechanical patch.

## What you are asked to decide

| # | Question | Recommendation | By |
|---|---|---|---|
| 13 | Approve the keel connector pin layout added at revision B | Approve as drawn; it is checked against the keel drawing | week 3 |
| 14 | Accept neck and head moves in normal (not development) builds, inside the checked envelope | Accept; the spine refuses anything outside the envelope | week 2 |
| 15 | Ship six skills (spec) or twelve (persona package) | Six at launch, the other six after the first month of use | week 10 |
| 16 | Approve the identity chip layout and fix the record format | Approve the CRC-32 layout the firmware already reads | week 6 |
| 17 | Five-year running-cost reserve: USD 90 (covers USD 1.50 a month) or USD 180 (covers USD 3) | USD 180 until real usage is measured | month 4 |
| 18 | Counsel and trademark budget for weeks 1 to 10 | Get two quotes now; the counsel work starts in week 1 | week 1 |
| 7, 9 | Gateway running cost; workstation cost (already open) | Get quotes before month 4 | as dated |

## Method

1. **Issue table.** `rev-c/tools/text_issues.py` holds every issue with a check written in Python against spec.json and MASTER_SPEC.md. "Open at B" is computed, not copied from the issue notes. The same check is run on the patched files: every row this lane fixes must read closed.
2. **Stale revision A text.** A scratch script flattened spec.revA.json and spec.json and listed every changed leaf: 334 changed (225 numeric), 1 removed, 385 added. A second script searched the 139 old numeric values in every spec string and in MASTER_SPEC.md (73 with hits) and each hit was read by hand.
3. **Spec against MASTER_SPEC.** A third script took every spec string of 25 characters or more (1155) and looked for it in MASTER_SPEC.md: 991 verbatim, 60 near misses, 104 with no near match (tables and rebuilt sections). After the patch: 1167 strings, 1023 verbatim, 40 near misses; the 40 left are formatting or paraphrase, read one by one.
4. **Decisions.** Each row is SPEC (this lane changes text), FOUNDER, DESIGNER, PKG (one package fixes it), REF (belongs to P1-P18) or NONE (with the reason).

## Files

- `proposals/text.patch.json`: 36 operations (24 set, 12 add, 0 delete). Old values are read from the spec by tools; the derived numbers (2.64 kg, 140 g, 196 g, 1383 ms, USD 1.50 a month) are computed from spec fields, not typed.
- `proposals/master_spec_edits.json` and `.md`: the 21 MASTER_SPEC edits, how to build, and the resulting diff.
- `tools/make_master_c.py`: the revision C generator (revision B's generator unchanged, then 4 sections rebuilt from spec, then the edits). `--selftest` reproduces revision B's MASTER_SPEC.md byte for byte.
- `tools/text_issues.py`: the issue table with its checks.

## Protocol and wire format

Wire-format changes: **0**. No message, field or frame changes. Protocol text should follow in three places:
- PROTOCOL.md 8.5: floor tolerance is "the smaller of 10 mm and 3%" (limits.json fields unchanged).
- The DEV_HIP_MOVE inhibit list should include SLOPE (behaviour; same frames).
- The identity record format, once open decision 16 is decided (HELLO_ACK fields unchanged).
The new `safety_limits.wheels.stop_kinds` and `safety_limits.slope.measurement` only copy protocol 2.0 section 8.1 and rule R24 into the spec.

## For other lanes (not changed here)

- Mechanical: `landmarks[10].note` still says "about 114 across the eyes" (P10). MECH.md lists MASTER_SPEC prose its patch does not change (keel bolt table, boost board, speaker driver, mic board, fan, keep-out sentence); add them as edits in master_spec_edits.json format. P1 changes keel_interface, a hard-limit interface, so the lead must approve it.
- Mechanical: the mech patch fails budgets.py unless `mech_budgets.diff` is applied too (tested: with it, mech + text PASS, 3 WARN). That diff changes a check; the mechanical lane must list it as such.
- Motion safety (P11-P18): the knock `surface_rule` is read two ways (brain R-B7 against protocol); P15's owner should state "floor confirmed for 150 mm ahead of the bow". The cliff sentence rounds 48.4/21.8 to 48/22; P12 may restate it.
- Integrator: MASTER_SPEC needs a "Revision C" summary block once all lanes are decided. docs/gen_risks.py must be regenerated after the patch (it checks risk wording; the risk count stays 19).

## Checks run (this session)

- `python3 rev-c/tools/apply_patch.py --check spec.json rev-c/proposals/text.patch.json` on the official spec: CHECK OK, 36 operations.
- `python3 rev-c/tools/make_master_c.py --selftest`: IDENTICAL (169454 bytes).
- Fresh copy of design/, text patch, make_master_c.py, `nice -n 19 python3 budgets.py`: RESULT PASS, 3 WARN (Wade 140 g over 2.5 kg, STS3250 at 12.6 V, camera view 12 degrees under the bill), 378 PASS lines.
- Fresh copy, mech.patch.json + mech_budgets.diff + text patch + make_master_c.py, budgets.py: RESULT PASS, same 3 WARN.
- `python3 rev-c/tools/text_issues.py` (output below).
- No check was loosened by this lane.

## Not done

- docs/gen_risks.py and the drawings were not regenerated (other packages; this lane edits none).
- The 40 remaining spec/MASTER near misses were read and left (wording only).
- The dynamics lane had no patch when this was written; overlaps with P11-P18 text (wheels, slope, knock, cliff) must be merged by the integrator. apply_patch refuses any operation whose "old" no longer matches, so a clash cannot pass silently.

## Issue table

Computed by `python3 rev-c/tools/text_issues.py spec.json MASTER_SPEC.md <patched spec> <patched MASTER_SPEC>`:

```
rows 191; checkable 126; open at B (check True) 64; not checkable 65
categories SPEC 44, FOUNDER 12, DESIGNER 3, PKG 22, REF 39, NONE 71
SPEC rows whose check was not True at B: none
SPEC rows still True after the patch: none
```

| Id | Source | Issue | Open at B (computed) | Decision | What |
|---|---|---|---|---|---|
| cad-1 | cad/SPEC_ISSUES.md 1 | H2 head pitch has no free travel (servo boxes share a face); reopened by review M2 | yes | REF | P2 (mechanical lane). Rev B fixed the boxes (M1-M3); the review reopened the range. Not decided here. |
| cad-2 | cad/SPEC_ISSUES.md 2 | Head pitch limited by the rear speaker compartment and shell | no | NONE | Resolved at B (M3-M5): chamber 60 cc stated, ranges set to what clears. |
| cad-3 | cad/SPEC_ISSUES.md 3 | N2 and H1 servo boxes collide over the whole N2 range | no | NONE | Resolved at B (M10): upper link 57.4 mm. |
| cad-4 | cad/SPEC_ISSUES.md 4 | N1 forward range stops at the chest | no | NONE | Resolved at B (M10, M11): N1 -50..75. |
| cad-5 | cad/SPEC_ISSUES.md 5 | Camera and microphone board outside the 120 x 98 x 84 head; mic board reopened by review M3 | yes | REF | P3 (mechanical lane) for the mic board. Camera resolved at B (M6). |
| cad-6 | cad/SPEC_ISSUES.md 6 | Crest geometry cannot meet its own numbers | no | NONE | Resolved at B (M9). |
| cad-7 | cad/SPEC_ISSUES.md 7 | Standing and tall heights overstated | no | NONE | Resolved at B (M13): 316 / 318.2, turned about the tail-wheel axle. |
| cad-8 | cad/SPEC_ISSUES.md 8 | H2 axis sign contradicts 'positive looks up' | no | NONE | Resolved at B (M1, D4a). |
| cad-9 | cad/SPEC_ISSUES.md 9 | Speaker chamber volume short of 60 cc | no | NONE | Resolved at B (M4); CAD reports 61.4 cc net (cad CHECK_REPORT). |
| cad-10 | cad/SPEC_ISSUES.md 10 | Tail servo, fan and power board share volume | no | NONE | Resolved at B (M15); the fan/shell overlap is review M4 = P4. |
| cad-11 | cad/SPEC_ISSUES.md 11 | No depth for the stop button | no | NONE | Resolved at B (M15): button at (-55, 0, 129). |
| cad-12 | cad/SPEC_ISSUES.md 12 | Stern panel box past the stern | no | NONE | Resolved at B (M16). |
| cad-13 | cad/SPEC_ISSUES.md 13 | N1 and T1 boxes outside the rounded torso | no | NONE | Resolved at B (M10, M15); T1 reopened by review M4 = P4. |
| cad-14 | cad/SPEC_ISSUES.md 14 | Depth sensor box orientation | no | NONE | Resolved at B (M17); shell overlap is review M4 = P6. |
| cad-15 | cad/SPEC_ISSUES.md 15 | Boards in the hull corner | no | NONE | Resolved at B (M18); glide board/tub overlap is P5. |
| cad-16 | cad/SPEC_ISSUES.md 16 | Bow bumper box runs into the wheels | no | NONE | Resolved at B (M19). |
| cad-17 | cad/SPEC_ISSUES.md 17 | Hip lower limit lifts the tyre above the fender | no | NONE | Resolved at B (M14): -14..35. |
| cad-18 | cad/SPEC_ISSUES.md 18 | Skeg '15 mm or more in every pose' is wrong | no | NONE | Resolved at B (M20). |
| cad-19 | cad/SPEC_ISSUES.md 19 | No room for a hull wall between hip servo and swing arm (CAD window); review adds M1, M4 | n/a (not spec text) | REF | CAD choice kept; screw access and hull overlap are P1 and P7 (mechanical lane). |
| cad-20 | cad/SPEC_ISSUES.md 20 | Items the spec does not give (outline points, radii, cradle, horns...) | n/a (not spec text) | PKG | cad: kept in params.json as CAD choices. No spec text contradicts them. |
| cad-21 | cad/SPEC_ISSUES.md 21 | Hub motor mass and wheel diameter | no | NONE | Resolved at B (D6): 260 g; diameter waits for gate G0. |
| cad-22 | cad/SPEC_ISSUES.md 22 | Small servo shaft offset not modelled | n/a (not spec text) | PKG | cad: CAD choice; revisit when real XL330 drawings are in hand. |
| cad-B1 | cad/SPEC_ISSUES.md B1 | Wade ready-stance heights agree | no | NONE | No conflict reported. |
| cad-B2 | cad/SPEC_ISSUES.md B2 | Wade walking-carriage heights 406/392 cannot be checked: 'neck lowered' undefined | yes; after patch: closed | SPEC | Basis text marks 406/392 as unconfirmed revision A estimates that nothing depends on; the walking neck pose is an open question for the mechanical designer (then cad measures it). |
| cad-B3 | cad/SPEC_ISSUES.md B3 | Some named poses are taller than the sitting envelope (look_down) | yes; after patch: closed | SPEC | New envelope_mm.notes.height_in_named_poses: clearance uses the tallest named pose measured by cad/expressive.py (no number typed by hand). |
| cad-B4 | cad/SPEC_ISSUES.md B4 | Wade kit mass: model agrees within 5 g | no | NONE | No conflict; keel plate weighed when cut. |
| cad-B5 | cad/SPEC_ISSUES.md B5 | Revision A Wade mass (2.66 kg, 160 g over, 203 g) still in spec text | yes; after patch: closed | SPEC | open_decisions[4], risks[13].why -> 2.64 kg; decision_log[13] bracket; still_open 140 g / 196 g; torque_checks keeps 2.66 kg with a stated basis (conservative). |
| cad-B6 | cad/SPEC_ISSUES.md B6 | Wade hip crosses not drawn | n/a (not spec text) | NONE | Not a spec issue. |
| cad-E1 | cad/SPEC_ISSUES.md E1 | Front keel screws unreachable (M1) | yes | REF | P1 (mechanical lane). Note: P1 changes keel_interface, a hard-limit interface: the lead must approve it. |
| cad-E2 | cad/SPEC_ISSUES.md E2 | H2 free only -20..+22.5 (M2) | yes | REF | P2. |
| cad-E3 | cad/SPEC_ISSUES.md E3 | Microphone board against the crown wall (M3) | yes | REF | P3. |
| cad-E4 | cad/SPEC_ISSUES.md E4 | Same-link overlaps hidden by the 50 mm3 threshold (M4) | yes | REF | P4-P7. |
| cad-E5 | cad/SPEC_ISSUES.md E5 | Sitting side tip 21.5, not 22.7 (M11) | yes | REF | P8; make_master_c.py now quotes stability.side_tip_basis so the new basis reaches MASTER_SPEC. |
| cad-E6 | cad/SPEC_ISSUES.md E6 | Fender mass 14 g too low (M7) | yes | REF | P9. |
| cad-E7 | cad/SPEC_ISSUES.md E7 | Head width across the eyes (M10) | yes | REF | P10. Follow-on text for the mechanical lane: landmarks[10].note still says 'about 114 across the eyes'. |
| drw-1 | drawings/SPEC_ISSUES.md 1 | Standing/tall heights vs posed geometry | no | NONE | Resolved at B (M13). |
| drw-2 | drawings/SPEC_ISSUES.md 2 | Standing stern clearance differs | no | NONE | Resolved at B (M20). |
| drw-3 | drawings/SPEC_ISSUES.md 3 | Wheelbase 160 is the standing figure | no | NONE | Resolved at B (M25). |
| drw-4 | drawings/SPEC_ISSUES.md 4 | Camera and depth fields of view missing | no | NONE | Resolved at B (M28); still assumed values. |
| drw-5 | drawings/SPEC_ISSUES.md 5 | Dock section under-defined | no | NONE | Resolved at B (M26); see drw-B1 and docs-19 for leftover text. |
| drw-6 | drawings/SPEC_ISSUES.md 6 | Keel connector pin layout and pitch | no | FOUNDER | Layout added at B (M27) as an addition awaiting approval: open decision 13 (new) gives the date. |
| drw-7 | drawings/SPEC_ISSUES.md 7 | Keel numbers only in prose | no | NONE | Resolved at B (M27). |
| drw-8 | drawings/SPEC_ISSUES.md 8 | Crest geometry inconsistent | no | NONE | Resolved at B (M9). |
| drw-9 | drawings/SPEC_ISSUES.md 9 | Hub motor figures | no | NONE | Resolved at B (D6). |
| drw-10 | drawings/SPEC_ISSUES.md 10 | Input e-fuse scope | yes; after patch: closed | SPEC | Marked resolved at B, but the part row and MASTER_SPEC 7.2 still said 'input e-fuse': fixed with P19. |
| drw-11 | drawings/SPEC_ISSUES.md 11 | Six spec rows have no solid (distributed items) | n/a (not spec text) | NONE | Bookkeeping of a few grams; distributed items have no shape by nature. |
| drw-12 | drawings/SPEC_ISSUES.md 12 | head_cradle and wrist_bracket have no spec row | yes | NONE | A few grams inside the 6% contingency; adding rows would move the roll-up (mechanical lane's derive step). Left for the mechanical lane if it wants them. |
| drw-13 | drawings/SPEC_ISSUES.md 13 | Speaker chamber volume | no | NONE | Resolved at B (M4). |
| drw-14 | drawings/SPEC_ISSUES.md 14 | Camera and mic board do not fit | no | REF | Camera resolved (M6); mic board is P3. |
| drw-B1 | drawings/SPEC_ISSUES.md B1 | Dock contacts 'raised 3 mm on a boss' vs dock.profile 'no boss' | yes; after patch: closed | SPEC | dock.contacts.on_pad and MASTER_SPEC 6.10: contacts stand 3 mm proud of the flat top, no boss. |
| drw-B2 | drawings/SPEC_ISSUES.md B2 | Wade walking-carriage heights are revision A figures | yes; after patch: closed | SPEC | As cad-B2. |
| drw-B3 | drawings/SPEC_ISSUES.md B3 | Wade torque checks use 2.66 kg | yes; after patch: closed | SPEC | Kept on purpose (20 g conservative); new design_mass_basis says so. |
| drw-B4 | drawings/SPEC_ISSUES.md B4 | Crest blade material: CAD TPU 95A vs spec 'Silicone blade' | yes | DESIGNER | Mechanical designer chooses the blade material (recommend TPU 95A as modelled: it holds its shape at the detents). Then one set op on parts[name=crest_lever_assembly].material. |
| drw-B5 | drawings/SPEC_ISSUES.md B5 | Camera view under the bill: 20 deg (dock text) vs 12 deg (budgets) | yes; after patch: closed | SPEC | dock.finding quotes the budgets.py figure (12 deg), the safer one for docking. |
| drw-B6 | drawings/SPEC_ISSUES.md B6 | Cliff trigger text rounds 48.4/21.8 to 48/22 | n/a (not spec text) | NONE | Rounded expected readings in a sentence; the numeric fields (cliff.expected_floor_distance_mm) are the authority. Dyn lane (P12) may restate per-pose leads. |
| drw-B7 | drawings/SPEC_ISSUES.md B7 | Height looking down 330.6 mm | yes; after patch: closed | SPEC | As cad-B3. |
| drw-E1 | drawings/SPEC_ISSUES.md E1 | Head wider across the eyes | yes | REF | P10. |
| drw-E2 | drawings/SPEC_ISSUES.md E2 | Keel dowel slot into window | n/a (not spec text) | PKG | Fixed in cad and drawings. |
| drw-E3 | drawings/SPEC_ISSUES.md E3 | Sheets change when P1-P9 are decided | n/a (not spec text) | REF | P1-P9; drawings regenerate with make_all.py. |
| sim-1 | sim/SPEC_ISSUES.md 1 | H2 axis sign | no | NONE | Resolved at B. |
| sim-2 | sim/SPEC_ISSUES.md 2 | Tall pose at the end of the hip range (no margin at 33 deg) | no | DESIGNER | Defined at B as hip 33 (resolved), but it sits on the clamp with no margin (also docs-22). Mechanical designer: widen the hip stop to 37 deg if the fender clears, or accept. Not a text change. |
| sim-3 | sim/SPEC_ISSUES.md 3 | Wade hip pitch sign | no | NONE | Resolved at B (D4b). |
| sim-4 | sim/SPEC_ISSUES.md 4 | Wade right yaw/roll not mirrored | no | NONE | Resolved at B (D4c). |
| sim-5 | sim/SPEC_ISSUES.md 5 | Wheel motor figures | no | NONE | Resolved at B (D6) for mass; torque waits for gate G0. |
| sim-6 | sim/SPEC_ISSUES.md 6 | Hip static torque formula | no | NONE | Resolved at B (D3d). |
| sim-7 | sim/SPEC_ISSUES.md 7 | Knock limit is a torque cap; impact unbounded | no | REF | Resolved at B (D2a/b); reopened by D5 = P15. |
| sim-8 | sim/SPEC_ISSUES.md 8 | Brake rule has no jerk limit | no | REF | Resolved at B (D3a/b); slope case is D8 = P17. |
| sim-9 | sim/SPEC_ISSUES.md 9 | Figures the simulation had to assume | n/a (not spec text) | NONE | Stated as estimates in sim/gen_mjcf.py ASSUMED; bench gates replace them. |
| sim-B1 | sim/SPEC_ISSUES.md B1 | Low-friction slope figures come from the same model | n/a (not spec text) | REF | Superseded by D3 = P13. |
| sim-B2 | sim/SPEC_ISSUES.md B2 | Spinning beside an edge at low friction | n/a (not spec text) | REF | P18 restates edge figures (dyn lane). |
| sim-B3 | sim/SPEC_ISSUES.md B3 | Reversing margin has no room | n/a (not spec text) | REF | P12, P18. |
| sim-R1 | sim/SPEC_ISSUES.md R1 (D1) | Worst-case edge search missed glancing approaches | yes | REF | P11. |
| sim-R2 | sim/SPEC_ISSUES.md R2 (D2, F1) | Reversing in the tall pose | n/a (not spec text) | REF | P12. |
| sim-R3 | sim/SPEC_ISSUES.md R3 (D3) | Slope first-failure figures too high | yes | REF | P13. |
| sim-R4 | sim/SPEC_ISSUES.md R4 (D4) | Cliff sensor beam width | n/a (not spec text) | REF | P14. |
| sim-R5 | sim/SPEC_ISSUES.md R5 (D5) | Knock on a higher surface | yes | REF | P15. |
| sim-R6 | sim/SPEC_ISSUES.md R6 (D6) | Slippery desk sloping to an edge | n/a (not spec text) | REF | P16. |
| sim-R7 | sim/SPEC_ISSUES.md R7 (D7) | Report text written by hand | n/a (not spec text) | PKG | sim: fixed in the package. |
| sim-R8 | sim/SPEC_ISSUES.md R8 (D8) | Brake margin on a slope | yes | REF | P17. |
| sim-R9 | sim/SPEC_ISSUES.md R9 (D9) | Edge margins measured after settling | n/a (not spec text) | REF | P18. |
| sim-R10 | sim/SPEC_ISSUES.md R10 (D10) | Not-comparable rows | n/a (not spec text) | PKG | sim: fixed in the package. |
| docs-1 | docs/SPEC_ISSUES.md 1 | Open decisions have no dates or owners | no | NONE | Resolved at B (D7e) in spec.json; MASTER_SPEC 17 lacked the dates: rebuilt from spec by make_master_c.py. |
| docs-2 | docs/SPEC_ISSUES.md 2 | Legs in public: two rules conflicted | yes; after patch: closed | SPEC | Resolved at B (AF13) in spec; MASTER_SPEC 8.3 film list lacked the 'internal only' sentence: added. |
| docs-3 | docs/SPEC_ISSUES.md 3 | Wheel motor figures | no | NONE | Resolved at B (D6). |
| docs-4 | docs/SPEC_ISSUES.md 4 | Desk-edge margin at the old speed | no | NONE | Resolved at B (D1a-f, AF1). |
| docs-5 | docs/SPEC_ISSUES.md 5 | Knock force | no | REF | Resolved at B; reopened as P15. |
| docs-6 | docs/SPEC_ISSUES.md 6 | Brake margin | no | REF | Resolved at B; slope case is P17. |
| docs-7 | docs/SPEC_ISSUES.md 7 | Gateway running cost missing | n/a (not spec text) | FOUNDER | Open decision 7 (gateway at launch) already asks; the founder gets quotes before month 4. |
| docs-8 | docs/SPEC_ISSUES.md 8 | Trademark, counsel and workstation costs missing | n/a (not spec text) | FOUNDER | Counsel/trademark: new open decision 18 (week 1); workstation: open decision 9. Quotes needed. |
| docs-9 | docs/SPEC_ISSUES.md 9 | Model identifiers in spec | n/a (not spec text) | NONE | Resolved at B (D7f). |
| docs-10 | docs/SPEC_ISSUES.md 10 | Gulf certification figure inconsistent in brief 05 | n/a (not spec text) | NONE | Inside a research brief, not the spec. |
| docs-11 | docs/SPEC_ISSUES.md 11 | Founders' batch inventory cash | no | NONE | Resolved at B (D7e). |
| docs-12 | docs/SPEC_ISSUES.md 12 | Contribution at USD 1,399 | no | NONE | Resolved at B (D7e). |
| docs-13 | docs/SPEC_ISSUES.md 13 | Day-one list: 90 deg/s turns and waddle | yes; after patch: closed | SPEC | mobility.day_one[1] now 65 deg/s and reverse 0.05 m/s; waddle moved to mobility.later[4] (deferred). |
| docs-14 | docs/SPEC_ISSUES.md 14 | Wade 2.66 kg in three texts | yes; after patch: closed | SPEC | As cad-B5. |
| docs-15 | docs/SPEC_ISSUES.md 15 | 18.7 J in risks[5] | yes; after patch: closed | SPEC | risks[5] and MASTER_SPEC 15: 18.4 J (P19). |
| docs-16 | docs/SPEC_ISSUES.md 16 | Week 7 plans a waddle generator | yes; after patch: closed | SPEC | plan.weeks[6].body: waddle and bank deferred (MASTER already said so). |
| docs-17 | docs/SPEC_ISSUES.md 17 | Links table head 120 x 98 x 84 | yes; after patch: closed | SPEC | links[4].size_mm 130 x 98 x 88, plus 40 bill (from the head_shell and bill rows); decision_log[5] bracket. |
| docs-18 | docs/SPEC_ISSUES.md 18 | Demo script and BOM say the blade closes over the camera | yes; after patch: closed | SPEC | Shutter slide wording (P19). |
| docs-19 | docs/SPEC_ISSUES.md 19 | MASTER_SPEC says 12 degree pad ramp | yes; after patch: closed | SPEC | MASTER_SPEC 6.10: 16 degree ramp (prose only; spec.json already 16). |
| docs-20 | docs/SPEC_ISSUES.md 20 | New revision B founder decisions have no decide-by dates | yes | FOUNDER | Open decisions 13-16 added with proposed dates (connector layout wk 3, neck/head moves wk 2, skills wk 10, identity memory wk 6). The founder decides each. |
| docs-21 | docs/SPEC_ISSUES.md 21 | Week-2 neck rig has no pass rule | yes; after patch: closed | SPEC | New neck_head_keepout.rig_pass_rule (the documents' rule: no contact; shrink, never widen). |
| docs-22 | docs/SPEC_ISSUES.md 22 | Tall pose has no margin | n/a (not spec text) | DESIGNER | As sim-2. |
| docs-23 | docs/SPEC_ISSUES.md 23 | Wade walking-carriage heights | yes; after patch: closed | SPEC | As cad-B2. |
| docs-24 | docs/SPEC_ISSUES.md 24 | Checker rule note | n/a (not spec text) | NONE | Traceability note, not a spec issue. |
| docs-25 | docs/SPEC_ISSUES.md 25 | Brake margin and tall pose reopened | n/a (not spec text) | REF | P12, P17. |
| docs-26 | docs/SPEC_ISSUES.md 26 | Edge, knock, slope, side-tip figures contradicted | n/a (not spec text) | REF | P8, P11-P18. |
| docs-27 | docs/SPEC_ISSUES.md 27 | Head pitch, keel screws, mic board, part positions | n/a (not spec text) | REF | P1-P7, P9, P10. |
| docs-28 | docs/SPEC_ISSUES.md 28 | Input e-fuse and camera blade wording (F10) | yes; after patch: closed | SPEC | P19 (this lane). |
| docs-29 | docs/SPEC_ISSUES.md 29 | Running-cost reserve covers USD 1.50/month, not 1-3 | yes | FOUNDER | P20: the amount is open decision 17 (USD 90 or 180); the spec text now says what USD 90 covers. |
| pro-1 | protocol/SPEC_ISSUES.md 1 | Tall hip pose outside the soft range | no | NONE | Resolved at B (M13). |
| pro-2 | protocol/SPEC_ISSUES.md 2 | Sit from tall misses the brain-lost deadline | no | NONE | Resolved at B (D3f, D5b); see int-SI-B1 for the start of the 1.5 s. |
| pro-3 | protocol/SPEC_ISSUES.md 3 | H2 sign and axis disagree | no | NONE | Resolved at B. |
| pro-4 | protocol/SPEC_ISSUES.md 4 | Raw joint targets only in development builds vs tools | no | FOUNDER | Resolved at B (D5d, AF2) as a declared loosening; acceptance is new open decision 14. |
| pro-5 | protocol/SPEC_ISSUES.md 5 | Sit-to-stand time only in prose | no | NONE | Resolved at B (D3f). |
| pro-6 | protocol/SPEC_ISSUES.md 6-8 | Brain-alive line, framing, slow telemetry | no | NONE | Resolved at B (D5a). |
| pro-9 | protocol/SPEC_ISSUES.md 9 | Light patterns not named | n/a (not spec text) | NONE | Resolved at B (D5e). |
| pro-10 | protocol/SPEC_ISSUES.md 10 | go pace slow has no speed | no | NONE | Resolved at B (D5e); rounding is brain R-B1. |
| pro-11 | protocol/SPEC_ISSUES.md 11-16, 19-21 | Thermal slow factor, pick-up figures, no reading, interpolation, idle, battery, stop sense, Wade, hub thermal | no | NONE | Resolved at B (D5c). |
| pro-17 | protocol/SPEC_ISSUES.md 17 | Knock 'no surface in reach' figure | no | REF | Resolved at B (D2c); the wording is read two ways (brain R-B7 vs protocol C12): P15's owner should say 'floor confirmed for 150 mm ahead of the bow'. |
| pro-18 | protocol/SPEC_ISSUES.md 18 | Identity layout not given | n/a (not spec text) | FOUNDER | See pro-B7. |
| pro-22 | protocol/SPEC_ISSUES.md 22 | Nuisance sits from heartbeat jitter | no | NONE | Resolved at B (D5b); measured at gate M1. |
| pro-B1 | protocol/SPEC_ISSUES.md B-1 | Two different knock lifts (pose text N2 15 deg vs safety rule) | yes; after patch: closed | SPEC | Pose text follows safety_limits.knock.profile (N1 lifts, N2 holds). Protocol 2.0 already does this: wire unchanged. |
| pro-B2 | protocol/SPEC_ISSUES.md B-2 | Which stops are emergency stops | yes; after patch: closed | SPEC | New safety_limits.wheels.stop_kinds copies protocol 2.0 section 8.1. Wire unchanged. |
| pro-B3 | protocol/SPEC_ISSUES.md B-3 | How knock contact is detected | n/a (not spec text) | REF | P15 (press ends on measured contact). |
| pro-B4 | protocol/SPEC_ISSUES.md B-4 | Final 10 mm given as tip distance | n/a (not spec text) | REF | P15 (final approach 10 -> 25 mm); protocol recomputes its angle. |
| pro-B5 | protocol/SPEC_ISSUES.md B-5 | Slope rule has no clearing time | yes; after patch: closed | SPEC | New safety_limits.slope.measurement: clears after 0.5 s under 6 deg (as protocol R24). |
| pro-B6 | protocol/SPEC_ISSUES.md B-6 | Slope measured from a torso that pitches with the pose | yes; after patch: closed | SPEC | Same key: attitude error from the commanded pose pitch (as protocol R24). |
| pro-B7 | protocol/SPEC_ISSUES.md B-7 | Identity layout only a proposal; record format open | yes | FOUNDER | New open decision 16 (approve layout, fix records; week 6). Stale 'firmware must change to CRC-32' sentence removed (firmware already reads CRC-32). HELLO_ACK fields unchanged: wire unchanged. |
| pro-B8 | protocol/SPEC_ISSUES.md B-8 | Floor confirmation zones not named | n/a (not spec text) | PKG | firmware: zones follow the depth sensor's geometry and mounting (P6 moves the sensor). |
| pro-B9 | protocol/SPEC_ISSUES.md B-9..B-11, B-13 | Return path, emergency-stop duration, mixed cliff readings, envelope integers | n/a (not spec text) | NONE | Settled in protocol 2.0 text; spec rules are not contradicted. |
| pro-B12 | protocol/SPEC_ISSUES.md B-12 | Knock torque cap per mille | n/a (not spec text) | REF | P15 changes the cap (0.48 -> 0.40 N-m); protocol recomputes per mille. |
| pro-rul | protocol/CHANGES_REVB.md B26 (rulings I-1..I-8) | Binding rulings on integration questions | n/a (not spec text) | NONE | Protocol text; the spec sit budget already counts the 200 ms of I-2. No spec contradiction found. |
| fw-1 | firmware/SPEC_ISSUES.md 1, 2, 5, 6 | Pin map, charger power-good, wheel-load bit, stop sense | yes; after patch: closed | SPEC | Resolved at B (D5a, D5f) in spec.json; MASTER_SPEC 7.2 block diagram lacked power-good and bit 3: rebuilt from spec. |
| fw-3 | firmware/SPEC_ISSUES.md 3 | VL6180X private register settings | n/a (not spec text) | PKG | firmware: vendor init settings. |
| fw-4 | firmware/SPEC_ISSUES.md 4 | Identity memory byte layout (CRC) | yes; after patch: closed | SPEC | Stale sentence fixed (see pro-B7). |
| fw-7 | firmware/SPEC_ISSUES.md 7 | Hub motor protocol unverified | n/a (not spec text) | PKG | firmware: bench gate G0. |
| fw-8 | firmware/SPEC_ISSUES.md 8 | Hub motor torque | n/a (not spec text) | NONE | Resolved at B (D6); braking needs the bench. |
| fw-9 | firmware/SPEC_ISSUES.md 9 | Depth sensor driver missing | n/a (not spec text) | PKG | firmware: without it the floor is never confirmed and the cap stays 0.20 m/s (safe). |
| fw-10 | firmware/SPEC_ISSUES.md 10 | Wheel compensation during sit and stand | n/a (not spec text) | PKG | firmware + bench; protocol I-3 rules it is not odometry. |
| fw-11 | firmware/SPEC_ISSUES.md 11 | Steady gaze stage 1 | n/a (not spec text) | PKG | firmware: stage 1, marked for the bench. |
| fw-12 | firmware/SPEC_ISSUES.md 12 | Waddle and bank have no message | yes; after patch: closed | SPEC | Text says 'protocol 1.0 or 2.0'; day-one list fixed (docs-13). |
| fw-13 | firmware/SPEC_ISSUES.md 13 | PROTOCOL.md 12 transitions wording | n/a (not spec text) | PKG | protocol: wording. |
| fw-14 | firmware/SPEC_ISSUES.md 14-15 | Reflex-sit timing; hips at thermal SLOW | n/a (not spec text) | NONE | Resolved at B (D3f, D5b). |
| fw-B1 | firmware/SPEC_ISSUES.md B-1 | Frame age measured from what | n/a (not spec text) | PKG | protocol: say 'from capture time'. |
| fw-B2 | firmware/SPEC_ISSUES.md B-2 | Floor tolerance '10 mm or 3%' read as either-or | yes; after patch: closed | SPEC | floor_confirmation.rule: 'the smaller of 10 mm and 3%'. limits.json fields unchanged: wire unchanged; PROTOCOL.md 8.5 wording should follow. |
| fw-B3 | firmware/SPEC_ISSUES.md B-3, B-4 | When a planned stop reports MOTION_END; which stops ramp | yes; after patch: closed | SPEC | As pro-B2. |
| fw-B5 | firmware/SPEC_ISSUES.md B-5 | DEV_HIP_MOVE on a slope | yes; after patch: closed | SPEC | slope.measurement: SLOPE blocks any hip raise including development hip moves. Protocol 2.0's inhibit table must add SLOPE to DEV_HIP_MOVE (behaviour, no frame change). |
| fw-B6 | firmware/SPEC_ISSUES.md B-6..B-14 | DOCKED with preen, NO_FLOOR b, interrupted tuck, envelope end points, servo grace, host knock contact, reflex mask, settle stop | n/a (not spec text) | PKG | firmware/protocol; B-11 (50 ms servo answer at power-up) must be confirmed on the bench. |
| fw-B15 | firmware/SPEC_ISSUES.md B-15 | Brain-lost margin 95-105 ms | yes; after patch: closed | SPEC | As int-SI-B1. |
| br-A | brain/SPEC_ISSUES.md A1-A13 | Protocol behaviour points (LEASE after HELLO, MOTION_END distances, travel cap, clamp bits, event order, counters, HALT on wheels, slowing on cap fall, host jumper, rails off, settle, thermal slow, heartbeat) | n/a (not spec text) | PKG | protocol/brain: settled by protocol 2.0 or open in PROTOCOL.md; the spec's floor-loss rule (brake rate) is stated in stop_kinds. |
| br-B | brain/SPEC_ISSUES.md B14-B23, B25-B26 | Tool defaults, go pace, go seated, light names, play format, express map, guests, spend cap, hooks | no | NONE | Resolved at B (D5e, D7d). |
| br-B24 | brain/SPEC_ISSUES.md B24 | SDK schema checks ranges | n/a (not spec text) | PKG | brain: ranges in descriptions (body_tools_defaults.schema_note exists). |
| br-D | brain/SPEC_ISSUES.md D1-D13 | Application layer points | n/a (not spec text) | PKG | brain/persona (D12 output style is persona's); D1, D3, D4, D6-D9, D11 resolved at B. |
| br-RB1 | brain/SPEC_ISSUES.md R-B1 | Slow yaw 32 not 32.5 deg/s | n/a (not spec text) | NONE | Wire carries whole deg/s; rounding down is the slower reading. No spec text needed. |
| br-RB2 | brain/SPEC_ISSUES.md R-B2 | Slow pace fixed at move start | n/a (not spec text) | PKG | brain: the spine's caps still hold; product choice inside the brain. |
| br-RB3 | brain/SPEC_ISSUES.md R-B3 | WHEEL_MOVE ends DONE when wheels slip | n/a (not spec text) | PKG | brain (STUCK thresholds). |
| br-RB4 | brain/SPEC_ISSUES.md R-B4..R-B8 | TUCK mask, head speed per joint, look clip, knock surface, firmware deviations | n/a (not spec text) | NONE | Consistent with the spec at B (look limits say the tool clamps; head speed 20% per joint). |
| br-FF1 | brain/FIRMWARE_FINDINGS.md F-1 | Opposite turn flips wheel speed in one tick | n/a (not spec text) | PKG | firmware: fixed (cpp-4). |
| int-SI-B1 | integration/SPEC_ISSUES.md SI-B1 | Where the 1.5 s brain-lost deadline starts | yes; after patch: closed | SPEC | New brain_heartbeat.deadline_basis: from the last heartbeat; 100 + 1283 = 1383 ms of 1500. Wire unchanged. |
| int-SI-B2 | integration/SPEC_ISSUES.md SI-B2 | look argument ranges wider than the envelope | no | NONE | The look limits text already says the tool clamps to the envelope and says so; the arg ranges are what the tool accepts. |
| int-I1 | integration/PROTOCOL_ISSUES.md I-1..I-8 | Eight protocol readings | n/a (not spec text) | NONE | Decided in protocol 2.0 section 19. |
| int-I9 | integration/PROTOCOL_ISSUES.md I-9..I-11 | Superseded wheel motion, STATE wheel speed tick, SIM_INPUT tick | n/a (not spec text) | PKG | protocol: open, protocol wording; no spec rule involved. |
| int-T | integration/PROTOCOL_ISSUES.md T-1, T-2 | Timing differences inside the protocol | n/a (not spec text) | NONE | Not protocol issues. |
| per-A1 | persona/SPEC_ISSUES.md A1-A6, A9 | Spend cap, joy wag, express map, listening speed, joy bounce, Arabic gender, motor figures | no | NONE | Resolved at B (D7a-D7d, D6). |
| per-A7 | persona/SPEC_ISSUES.md A7 | Six skills in spec, twelve shipped | n/a (not spec text) | FOUNDER | brain.skills says the founder decides; new open decision 15 dates it. |
| per-A8 | persona/SPEC_ISSUES.md A8 | Tuck angles provisional | n/a (not spec text) | REF | Mechanical lane changes tuck N1 (-40 -> -38); confirmed on the neck rig. |
| per-B | persona/SPEC_ISSUES.md B1-B8 | Brain interface points | n/a (not spec text) | PKG | brain/persona. |
| P1-P10 | review/body/SPEC_CHANGES_PROPOSED.md P1-P10 | Mechanical proposals | n/a (not spec text) | REF | Mechanical lane (proposals/mech.patch.json, 49 ops). The text patch composes after it. |
| P11-P18 | review/body/SPEC_CHANGES_PROPOSED.md P11-P18 | Motion-safety proposals | n/a (not spec text) | REF | Dynamics lane. |
| P19 | review/body/SPEC_CHANGES_PROPOSED.md P19 | Revision A leftovers: e-fuse, camera blade, 18.7 J | yes; after patch: closed | SPEC | Adopted in full (spec ops + MASTER edits). |
| P20 | review/body/SPEC_CHANGES_PROPOSED.md P20 | Five-year reserve USD 90 vs USD 1-3 a month | n/a (not spec text) | FOUNDER | Open decision 17; text states the USD 1.50 coverage meanwhile. |
| F10-1 | review/body/F-findings.md F10.1 | Input e-fuse in MASTER and parts | yes; after patch: closed | SPEC | P19. |
| F10-2 | review/body/F-findings.md F10.2 | Camera 'blade' wording | yes; after patch: closed | SPEC | P19. |
| F10-3 | review/body/F-findings.md F10.3 | 18.7 J in MASTER risk table | yes; after patch: closed | SPEC | P19 (verdict: duplicate of docs 15). |
| F10-4 | review/body/F-findings.md F10.4 | Contingency 2,360 x 1.06 = 2,501.6 vs 2,505 g | n/a (not spec text) | NONE | Refuted by the verifier: budgets.py allows rounding up by 10 g. |
| F11 | review/body/F-findings.md F11 | Counsel budget dated after the counsel work | yes | FOUNDER | New open decision 18: counsel and trademark budget by week 1. |
| AUD-MF1 | design/rev-b/AUDIT.md MF1 | Tail swing at 90 deg/s | no | NONE | Resolved at B (AF1). |
| AUD-MF2 | design/rev-b/AUDIT.md MF2 | Joint targets in normal builds | no | FOUNDER | Resolved at B (AF2) as a declared loosening; open decision 14. |
| AUD-MF3 | design/rev-b/AUDIT.md MF3 | Keel interface CRC-16 | no | NONE | Resolved at B (AF3). |
| AUD-s4 | design/rev-b/AUDIT.md section 4 | Stale values: stop distances, KE, risks[12], +/-45 pitch, Wade heights, privacy crest | no | NONE | Resolved at B (AF1b, AF1c, AF6, AF7, AF9, AF8) except Wade walking heights (cad-B2). |
| AUD-s4b | design/rev-b/AUDIT.md section 4 | Sit budget leaves out the 100 ms detection | yes; after patch: closed | SPEC | As int-SI-B1. |
| AUD-sf | design/rev-b/AUDIT.md should-fix | Slope basis, reverse margin, head minimums, APPLY, missed SPEC_ISSUES, glide_tub | n/a (not spec text) | REF | Resolved at B (AF4-AF13); slope and reverse reopened as P13, P12, P18. |
| AUD-open | design/rev-b/CHANGES.md 'Still not done after the audit' | Hardware unmeasured, envelope sampled, neck map WARN, APPLY steps untried | n/a (not spec text) | NONE | Not text issues; bench and package work. |
| TXT-1 | this lane: stale.py (spec.revA -> spec diff) | MASTER_SPEC side-view sketch shows revision A heights 300 / 286 | yes; after patch: closed | SPEC | Sketch labels 309 / 290 (from envelope_mm). |
| TXT-2 | this lane: specmd.py (spec vs MASTER) | MASTER_SPEC 17 open decisions lack decide-by dates and the legs precedence | yes; after patch: closed | SPEC | Section 17 rebuilt from spec.open_decisions by make_master_c.py. |
| TXT-3 | this lane: specmd.py | MASTER_SPEC 'Still open after the audit' list differs from spec.audit.still_open | yes; after patch: closed | SPEC | List rebuilt from spec. |
| TXT-4 | this lane: specmd.py | MASTER_SPEC lacks the revision B fail-closed hook sentence and the six-more-skills sentence | yes; after patch: closed | SPEC | Added to MASTER_SPEC 10.3 and 10.5. |
| TXT-5 | this lane: specmd.py | Spec day-one/later lists and week 7 disagree with MASTER_SPEC 8.2 and 14 | yes; after patch: closed | SPEC | Spec brought to MASTER's revision B wording. |
| TXT-6 | this lane: stale.py | Decision log reason says head lengthened to 120 mm | yes; after patch: closed | SPEC | Bracket '(130 mm since revision B)'; history kept. |
| TXT-7 | this lane: specmd.py | MASTER side-tip basis is a paraphrase that would not follow P8 | yes; after patch: closed | SPEC | make_master_c.py quotes stability.side_tip_basis. |
