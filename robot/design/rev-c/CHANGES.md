Update 2026-12-18: revision C was adopted and landed on the official files; see design/rev-c/ADOPTION.md and design/rev-c/landing/LANDING-RECORD.md. The text below is the record as it was written.

# Revision C candidate: changes

Merge lane, 2026-12-04. This is a **candidate**. The official spec (`design/spec.json`, `MASTER_SPEC.md`, `budgets.py`) is still revision B and was not touched. `APPLY.md` says how to put revision C in place.

## In short (for the founder)

- Revision C fixes the design faults the review found. It joins three proposals: the mechanical one, the motion-safety one and the text one.
- **What changes for you to see:**
  - The robot drives more slowly: 0.15 m/s (was 0.20), and up to 0.18 m/s (was 0.25) when its depth camera sees clear floor ahead.
  - It turns on the spot at 50 degrees a second (was 65).
  - It backs up only along the line it just drove, at most 20 cm.
  - It drives only when standing, not in the tall pose.
  - It gets two more edge sensors, on small brackets beside the wheels. Over those brackets it is 204 mm wide (was 176). Its shell is unchanged.
  - The speaker gets smaller, 36 mm (was 40), so the head has room to nod again. (Final audit F9: the head may still look up only to 29 degrees, decision 26; the smaller speaker alone does not give the full range.)
  - The four screws that hold the duck to its wheel base can all be reached from below. This changes the keel, which is a hard limit, so the lead must approve it.
- **Mass:** 2522 g (was 2505), under the 2750 g cap. (The merge lane had 2515 g; the reconcile lane drew the side brackets and counted the sensor leads, +7 g.)
- **Side tip:** worst 21.7 degrees sitting (was quoted as 22.7). The rule is 20 degrees, so it holds.
- **Proof results (reconcile lane, `evidence/RECONCILE.md`):** the 3D model and simulation proofs found 7 failures. All 7 are now fixed and re-proved. The one simulated rule still failing is the no-retrace back-off, which stays switched off until the week-7 bench test, as before.
- **New rule:** on any slope of 2 degrees or more the robot does not stay in its tall pose; it lowers to standing. Tall slid slightly earlier than standing on a held slope.
- **Heights:** unchanged: 309 mm sitting, 316 standing, 318.2 tall.
- **Parts cost:** the prototype parts list goes up by USD 16, to USD 1,376.84. The first-unit budget goes up by USD 15, to USD 1,580.
- **Safety:** the automatic budget check (budgets.py) **passes**, with 4 warnings:
  - the same 3 as revision B;
  - 1 new one, which says the keel change waits for the lead's approval.
- **Evidence:** every safety margin quoted comes from simulation, with an assumed sensor beam. None has been tested on hardware yet. The week-7 edge bench test confirms or changes them.
- **Independent audit (`AUDIT.md`) and its fixes (`evidence/AUDIT-FIX.md`):** the audit found 6 must-fix faults; all are answered (C-62 to C-73). Two need new firmware rules: the wheels are held still while the robot changes pose (sitting at an edge moved a wheel 11 mm; now about 1 mm), and slope mode starts on the first tilt reading (on a 7 degree slope the robot now stops 16.6 mm from an edge, rule 15). The spec now states the desk it is rated for (square edge, grip 0.3 or more), keeps the knock off until the bill tip is measured, and quotes the lower margins a finer search found: forward 15.4 mm (rule 15) and depth-sensor fault 11.9 mm (rule 10). No new parts, no new money.
- **Re-audit close-out (`evidence/CLOSEOUT.md`, C-74 to C-80):** the install guide now gives the firmware team the right slope rule (slope mode on the first tilt reading, not after 0.2 s). The simulation's "stale result" stamp now covers every spec value the simulation uses, and every figure the spec quotes from a simulation run is checked. On a desk sloping 7 degrees toward an edge, the tall-to-sitting move leaves the robot 7.8 mm from the edge (8.9 mm on a level desk; still on the desk); the spec and the founder page now say so. No new parts, no new money.
- **Brain-side part (final merge, C-81 to C-120, `evidence/FINAL.md`):** the brain team's 31 decisions (Q1 to Q31) are now in the candidate: a 1.4 s brain-lost budget inside the 1.5 s promise, a stricter loop and sit rule, head look-up 29 degrees (was 33) with the knock at 28, guests limited to comfort devices, confirmations by crown hold or phone, an encrypted data partition, a charge-only USB port. Where an audit fix and a brain-side decision touched the same rule, one rule was made (C-112 to C-117): for example a parked robot now moves by itself only when standing. Budgets PASS with 5 warnings (new: the knock's held force leaves only 0.26 N to its 8 N limit). Ten new founder decisions (24 to 33) plus four from the audits (34 to 37): `FOUNDER_DECISIONS.md`. No new parts; the stop-button change may cost up to USD 2 once quoted.
- **Final audit fixes (`AUDIT-FINAL.md`, C-121 to C-134):** the safety chip's timing rule is tighter (one slow tick of at most 10 ms, was 15), so the robot brakes at most 55 ms after an edge appears (the margins were simulated at 60 ms; the old rule allowed 70). The stop button cuts the wheel power and the wheels coast: this is now written down, and decision 38 asks whether it should brake first. Four privacy and security rules now have checks. The other teams' work list no longer gives old figures.
- **Re-check closure (C-135 to C-138, install lead):** the four small leftovers of the re-check are closed without touching the spec: the simulation report now says that the 60 ms runs cover the 55 ms worst case; the privacy and security texts must match their approved wording word for word, so an added sentence that opens a back door fails the checks (20 of 20 planted wrong values caught); the tail-swing margin (15.5 mm against a 10 mm rule) is checked; the firmware team has two more must-pass items. Checks: 457 PASS, 5 warnings, 0 fail.
- **Changes:** C-1 to C-138 below (C-121 to C-134: final-fix lane, 31 more edits in `proposals/finalfix.patch.json`). The lanes' four patches hold 194 single edits, the reconcile patch 37, the audit-fix patch 28 and the close-out patch 5 more, to the spec, which change 215 paths in it (`changed_paths.json`, 408 values).
- **Conflicts:** the three proposals disagreed in 19 places. Each one is resolved and written down (R-1 to R-19).

## How the candidate was built (commands run in this session)

All work was done on a private copy (`scratchpad/revc/merge/design`), then copied here.

1. `tools/apply_patch.py --selftest`: PASS (6 good operations, 7 refusals). The merge lane extended the tool so that a key containing a dot can be written quoted, as in `stability["fall_energy_from_0.75m_desk_J"]`.
2. The patches were applied in order to the official spec: `proposals/mech.patch.json` (49 operations), then `proposals/dyn.patch.json` (73), then the text patch.
   - The text patch was refused at operation 25, because its "old" value no longer matched (see R-2).
   - It was re-based as `merge/text.rebased.patch.json` (36 operations).
3. `tools/build_merge_patch.py` wrote `merge/merge.patch.json` (36 operations). It reads every "old" value from the spec, and it computes the derived numbers.
4. All four patches are in `merge/revc.patch.json` (194 operations).
   - `apply_patch.py --check design/spec.json merge/revc.patch.json`: CHECK OK.
   - Applying it to the official spec gives this `spec.json` exactly.
5. Derived values:
   - The mechanical lane's `derive.py` (in `evidence/mech/tools/`) was run again on the candidate's budgets output. All 16 derived values match: masses, centres of mass, the three tip angles, the inboard distance, the pad share, the pitch-over and the quasi-static brake margin.
   - Other derived values are re-checked by `budgets.py` on the candidate: BOM totals, wheel rpm, sit budget, stop distances, tail swing, kinetic and fall energy.
6. `tools/merge_master.py spec.json MASTER_SPEC.md --report merge/merge_master.log`: 58 logged steps, 184,897 bytes. The steps are in the "MASTER_SPEC.md" section below.
7. `budgets.py --save` in this folder: **RESULT: PASS, 387 PASS lines, 4 WARN, 0 FAIL** (`budgets-report.txt`).
8. `tools/changed_paths.py`:
   - 170 paths: 135 changed, 34 added, and 1 set to the value it already had.
   - 316 changed values in the file, all covered by the listed paths (`changed_paths.json`).
9. `tools/text_issues.py` (the text lane's issue table) on the candidate: "SPEC rows still True after the patch: none".
10. The official `protocol/gen_limits.py` was run read-only, with `--spec` pointed at the candidate and the output in scratch. It **refuses**, on the knock sentence (see the ripple list).
    - A private copy with that one pattern changed produced the limit table whose differences are in the ripple list.

## budgets.py warnings (candidate)

1. Wade design mass 2640 g, 140 g over brief 02's 2.5 kg guidance (revision B, unchanged).
2. STS3250 at a full 3S pack (12.6 V) unconfirmed (revision B, unchanged).
3. The bill hides the camera's view below 12 degrees (revision B, unchanged).
4. **New:** keel interface, revision C hard-limit change awaiting the lead's approval (P1): the bolt pattern positions, `y` and the two plate descriptions.

## Checks changed (budgets.py, full diff `merge/budgets.diff`; K-5 to K-11 from the audit-fix lane also cover `cad/check.py`, the simulation report and APPLY.md)

| # | Check | Change | Stricter or looser | Why |
|---|---|---|---|---|
| K-1 | Side tip angles (mech lane, `proposals/mech_budgets.diff`) | Tail wheel taken on its roller row away from the tip (6.5 mm off the centreline), not on the centreline | **Stricter** (about 1.1 to 1.4 degrees lower) | P8; the omni wheel stands on one roller row |
| K-2 | Depth sensor at the chest surface (mech lane) | Compares the sensor's tilted front face with the chest window (x 80); revision B compared the box centre with the torso's largest x (82) | **Change of basis; can be read as a loosening.** With the sensor 4 mm aft, the old test reads 10 mm and fails | P6. The sloping chest does not reach x 82 at the sensor's height. A reviewer should confirm (decision listed in FOUNDER_DECISIONS_REVC.md, engineering items) |
| K-3 | Keel interface hard limit (merge lane) | Revision B ran it only in a folder named `rev-b`, so in `design/` and here it was skipped without a word. It now runs wherever `spec.revA.json` is found. The P1 values are reported as WARN while the revision label starts with C; any other changed keel value FAILs | **Stricter** than before (it was not running). The P1 exemption is a declared, listed exception | AF3 hard-limit rule; P1 is awaiting approval |
| K-4 | Cliff sensors (merge lane) | Every sensor named `cliff_*` is checked, not a fixed list of four: clear view down; expected floor per pose within 2 mm of the geometry (side 12.0/34.0/52.1 against the table's 12.0/33.8/53.0); side sensor 24.0 mm outboard of the wheel centre; side floor spot 24.3 mm ahead of the contact against 24.1 stated (1 mm tolerance); prototype BOM cliff quantity equals the sensor table (6 = 6) | **Stricter** (new checks) | D-1 |
| K-5 | Keel exemption (audit-fix, A7) | `REVC_KEEL_CHANGES_AWAITING_APPROVAL` holds the exact proposed values, not only the paths; any other value at those paths FAILs. New check: the pattern's `x`, `y` and `y_rear` equal the spacings of the four positions | **Stricter** | A7: front screw (40, 3) passed with a WARN |
| K-6 | Prose: parts table (audit-fix, A5) | Every parts line is quantity x unit price; rows equal `bom_prototype`; each group total is its rows and the spec's group total; the total is the groups and `prototype_bom_usd`; the first-unit budget line; the at-a-glance parts row; the floor-confirmation and noise-test speeds quote `speed_m_s` | **Stricter** (new checks, at FAIL level) | A5: revision B's table survived |
| K-7 | `cad/check.py` envelope (audit-fix, A6) | PASS within 1.5 mm, WARN 1.5 to 3 mm, **FAIL over 3 mm** (was WARN for any difference over 1.5 mm) | **Stricter** | A6: a 190 mm width passed the CAD check with a WARN |
| K-8 | `cad/check.py` sitting side tip (audit-fix, A6, A13) | FAIL when the spec quotes more than 0.3 deg above the posed model or the model is under 20 deg (was WARN); WARN when the spec is more than 0.3 deg below (cautious) | **Stricter** | A6: 23.5 deg passed with a WARN |
| K-9 | `sim/make_report.py` stale results (audit-fix, A6) | Each result file carries a stamp (sha256 of the simulation's spec inputs: parts, joints, actuators, sensors, undercarriages, masses, poses, the safety limits the experiments read); the report FAILs on a result made from other inputs or with no stamp. Figures the spec quotes from the results are outside the stamp. New test `tests/test_stamp.py` | **Stricter** | A6: the sim checks only re-read old files |
| K-10 | `sim/revc_claims.py` quoted figures (audit-fix, A6, A12) | One safety row per figure the spec quotes from the results (every edge margin, brake margin, knock forces, the new pose-change and slope-entry figures). A quoted distance may be up to 0.5 mm below the result (cautious) and at most 0.05 mm above; margins 0.05 below / 0.01 above; forces up to 0.5 N above, 0.05 below | **Stricter** (new) | A6: a stated margin of 18 mm passed every check |
| K-11 | APPLY.md's derive_dyn comparison (audit-fix, A12) | "equal" becomes "within 0.5 mm (0.05 for margins)" | **Looser** than the old wording; the old "equal" could not hold between runs of the grid. K-10 now does this check in code | A12 |
| K-12 | `sim/simlib.py` spec stamp (closeout, R2) | Covers every spec path the simulation reads as an input (recorded in a traced quick-mode run of gen_mjcf, exp_glide, exp_wade, exp_revc and on full results of revc_claims, derive_dyn, make_report): adds `torque_checks` (model tyre friction, step table, budgets figures), `stability.brake_decel_m_s2` and five geometry-derived stability figures, `stop_distance_mm`, `centre_of_mass_mm`, `controls_and_ports`, `landmarks`, `frame.keel_plane_z_mm`, `safety_limits.battery`, `brain_heartbeat.sit_budget_ms`, `contact_forces_N` (less the simulated forces); ten read paths left out, each with its reason (`STAMP_NOT_READ_AS_INPUT`) | **Stricter**: more changes make results stale. Every result made before it is stale until the next full run | R2 (re-audit r10, r11 and its stamp-hole list) |
| K-13 | `sim/revc_claims.py` quoted figures (closeout, R2, R4) | Rows added for the pose-change leftovers (with and without the hold), the slope leftovers (2, 5, 6.9 deg) and the level one, the slope-entry figures by slope, its run count, falls and brake margin before the first reading, the pitch-over step, the brake margin by slope, tail swing by case, the yaw caps and run count, the placed and back-off changes, the knock forces by surface and the rule echoes. New kinds: "toward" (movement toward the edge: quoted may be up to 0.5 mm above the result, 0.05 below) and "count" (must equal) | **Stricter** (143 rows, was 70) | R2, R4 (re-audit r14) |
| K-14 | `budgets.py` section 7 prose (closeout, R1, R3) | Three checks: the chest-speaker fallback line equals the spec's `audio.fallback`; the stranded-robot sentence gives the spec's centre of mass inboard of the wheel line; the safety table states the wheel hold, slope entry, parked edge trip, desk rating and knock bench gate texts | **Stricter** | R1, R3 |
| K-15 | `budgets.py` brain-lost checks (`proposals-mind/mind_budgets.diff`) | The sum is brake from the highest wheel speed at the lowest brake rate + hips + motor enable off + six design-limit ticks; detection plus the sum must leave at least 100 ms of the 1500 ms deadline (was: the level brake sum inside the deadline); the kept level brake is checked but not added; `total_terms` names the terms. The look-tool check compares with the envelope instead of the joint table | **Stricter** (100 ms reserve); the look check compares with a narrower range | Q21, Q19, Q23 |
| K-16 | `budgets.py` new section "Brain-side rules" (final merge) | 26 checks: heartbeat periods, transmit-blocked time, loop window sum and periods, edge-to-brake at a 7 ms loop (arithmetic, 53 ms of 60; **replaced by K-18**: the worst case the loop rule allows, 55 ms), stale-reading time, back-off only in travel poses and never above 20 mm, parked trip standing only (D2), edge action keeps the wheel hold (D1), hips wait then hold (D4), sit-done bounds and the 5 deg/s hip, wheel-check persistence over the longest brake, knock approach within 15 % of 25 mm and one source, knock forces inside limits and worst of the rows, held margin under 0.5 N is a WARN, a stiffer tip over 12 N needs the bench gate, every named pose inside the head band, envelope top equals H2_max_base, retention undo floor 7 days, guest messages kept, every open decision ends with "[Decide by ... Owner: ...]" | **Stricter** (new); one new WARN (knock held margin 0.26 N) | APPLY_MIND.md step 2, final-merge D1 to D6 |
| K-18 | `budgets.py` edge-to-brake (final-fix lane, F1) | The edge-to-brake check adds the loop rule's single-gap limit (`max_single_gap_ms`, 10 ms) and must equal `worst_case_edge_to_brake_ms` (55 ms); the gap must be at most the 10 ms sample period; the late rule must state it; the loop and cliff texts may quote no other worst-case figure; the brain-lost total with six uneven ticks (6 x 10 ms) must stay inside the deadline and `deadline_basis` must say so (F7) | **Stricter** (the old check took an even 7 ms loop: 53 ms) | AUDIT-FINAL.md F1, F7 |
| K-19 | `budgets.py` brain-side security rules (final-fix lane, F3) | Four new checks: journal, undo and audit days equal decision 29's safe default and the journal default is under the owner's maximum; pairing text requires approval on a paired phone during an owner unlock; `confirmation_valid_s` at most 30 s and equal to the grant text; a spoken yes does not approve sends, shares, deletes, the deep model or the knock, as decision 27 states | **Stricter** (new) | F3: these four passed every check when set to the unsafe value |
| K-20 | `budgets.py` stop button (final-fix lane, F5) | No rule may list the stop button as a braked stop while `stop_button` opens MOTOR_ENABLE; `stop_button` must say what the wheels do | **Stricter** (new) | F5 |
| K-21 | `tools/make_founder_page.py --check` (final-fix lane, F8) | Besides the figure scan, the page must equal a rebuild from the spec byte for byte, and the build refuses when the spec no longer holds a safe answer the page states in words (decision 27, pairing, decision 38) | **Stricter** | F8: the scan caught 1 of 3 planted wrong figures; now 3 of 3 |
| K-22 | `budgets.py` approved privacy and security wording (install lead, re-check G2) | 15 fields (`brain.local_page` pairing, unlock, lost_phone, ssh; `brain.policy_defaults.confirmation` who_may_answer, physical, grant, spoken_yes, spoken_no, phone_only, crown_or_phone, timeout; `brain.retention` audit_content, never_kept, owner_may_change) must each equal the approved wording in `budgets.py` (`APPROVED_PRIVACY_TEXT`, security lane Q13, Q26, Q27) exactly, with only the figures filled in: the undo floor and the owner's longest periods from decision 29, the validity from `confirmation_valid_s`. The owner's longest periods (365 / 30 / 90 days) must equal decision 29's other option and `implemented_before`. The answer window is at most 20 s and not over the validity. 17 new checks | **Stricter** (new). A change to any of these texts is now also a `budgets.py` change: the founder or the security lane decides it, and the approved wording is changed in the same patch | Re-check G2: a sentence added to open a back door passed every check; 20 of 20 wrong values now fail (`evidence/FINAL.md`, section "Re-check closure") |
| K-23 | `budgets.py` tail swing margin (install lead, re-check G3) | `stability.tail_swing_margin_mm` must equal the stern lead less the closed-form tail-swing stop at the yaw cap (55 ms; 28 - 12.5 = 15.47, stated 15.5, within 0.06 mm), and `tail_swing_rule` must quote the same margin at the yaw cap and the 10 mm reversing rule. 2 new checks | **Stricter** (new) | Re-check G3: the field was read by no check (16.9 passed) |
| K-17 | `budgets.py` section 7 prose (final merge) | The document states the brain-lost budget, the loop rule, the sit-done rule, the head band, the knock forces at H2 28 and the parked-trip rule as the spec has them | **Stricter** | brain-side MASTER edits (C-119) |

My first version of K-4 compared the sensor's own position (20.1 mm ahead of the wheel contact) with the spec's figure. The spec figure is where the sensor's floor spot lands (24.1 mm), so that version failed. I fixed the definition, not the number: the check now finds where the beam meets the floor.

No rule threshold was changed. The candidate's `budgets.py` was also run on the official revision B spec, in `design/` and in a `rev-c` folder: both PASS with 3 warnings.

## Changes

"Patch" names the operations by lane and index (mech#3 = `proposals/mech.patch.json` operation 3). "Evidence" is relative to `design/rev-c/`. Every path, with its old and new value, is in `changed_paths.json`.

### Mechanical (proposal MECH.md, evidence `evidence/mech/`)

| # | What (old -> new) | Why | Patch | Evidence | Cost |
|---|---|---|---|---|---|
| C-1 | Keel bolt pattern: front pair (40, +/-25) -> (40, +/-8); rear pair unchanged; `y` 50 -> 16, new `y_rear` 50, note; both plate texts; Wade-side access rule | M1: an 8 mm driver could not reach the front screws (1253 mm3 into each hip servo) | mech#0-6 | MECH.md P1; `check.py` "driver can reach each keel screw ... blocked: none"; `wade_keel.py` / `wade_keel_fix.py` | Hard-limit change (lead approval). The joint relies more on the rear pair and the dowels (not analysed). Wade parts to be re-drilled; four Wade-side changes, tested only on the Wade outline model |
| C-2 | Boost board turned across the hull and moved to (61, 0, 18) | It sat over the new screw columns | mech#7 | MECH.md P1 | Wiring lengths |
| C-3 | H2 axis x 37 -> 34; H2 servo 3 mm aft | M2: head pitch was free only from -20 to +22.5 degrees | mech#8-9 | `margin.py` PASS, H2 free -36..+41; check head sweep 350 of 350 free | **Superseded (final audit F2):** not "about 0.5 mm". The gap map gives 0.44 mm at -30 and 0.00 mm (a touch) at the +35 end stop; commanded pitch is held to -28..+29, where the gap is at least 0.61 mm (C-103, decision 26) |
| C-4 | Speaker 40 mm x 18 deep -> 36 mm x 15 deep (part, `audio.speaker.driver`, BOM text, history notes) | With H2 at +35 the neck met the 40 mm driver (50 of 85 head settings) | mech#10-11; merge (R-10) | `probe_h2max.py`, `probe_driver2.py` | Somewhat less loudness and bass (not measured); price not re-quoted |
| C-5 | H3 servo and axis up 1 mm (origin z 239 -> 240) | H1 servo corner met H3 servo 2 degrees beyond the limits | mech#12-13 | margin run (0 of 2450 blocked) | none measured |
| C-6 | Neck envelope: N1 floor -48 -> -46; N1 + N2 max 110 -> 106; summary text | 2-degree-margin keepout run found contacts at the corners | mech#14-16 | `KO_MARGIN=2 keepout.py`: 0 of 9828 blocked | 2 degrees less lean-back, 4 less combined lean; no named expression changes |
| C-7 | Tuck N1 -40 -> -38 | At -40 the head reaches the tail with 2 degrees more | mech#17 | `margin.py` 8 perturbations, 0 blocked | Tuck pose 2 degrees different |
| C-8 | Microphone board 65 -> 56 mm at (38.5, 0, 270.5); microphone sensor position | M3: board 275 mm3 into the crown wall | mech#18-19 | `check.py` no unlisted overlap | Microphones closer together (audio owner must confirm beam-forming) |
| C-9 | Fan 30 x 30 x 20 -> low-profile 29 x 30 x 17 at (-71.5, 0, 87.6) | M4: through the stern wall | mech#20 | `check.py` | Thermal check needed |
| C-10 | Tail servo and T1 axis z 112 -> 109.5 | M4 | mech#21-22 | `check.py` | Tail pivots 2.5 mm lower |
| C-11 | Glide board moved to (-32.5, -45, 28) | M4/P5: into the recess wall | mech#23 | `check.py` | Wiring |
| C-12 | Depth sensor x 76 -> 72 (part and sensor) | M4/P6: through the chest shell | mech#24-25 | `check.py`; budgets K-2 | Check basis change K-2 |
| C-13 | Hip servos 0.8 mm inboard (y 32 -> 31.2) | M4/P7 | mech#26-27 | `check.py` | none measured |
| C-14 | Side tip basis: tail wheel on its roller row (new field 6.5 mm) and basis text | M11: tip angles were stated on a basis the wheel does not have | mech#28-29 | `cad/tip.py` 21.50 / 24.39 / 21.89 deg; budgets K-1 | Stated tip angles fall 1.0 to 1.3 degrees |
| C-15 | Fender mass 14 -> 19 g each | M7 made the walls thicker | mech#30-31 | `check.py` mass estimate | +10 g |
| C-16 | Head width across the eyes 114 -> 118.6 mm (field and landmark note) | M10 | mech#32; merge (R-10) | `tools/headwidth.py` | none |

### Motion safety (proposal DYN.md, evidence `evidence/dyn/`)

| # | What (old -> new) | Why | Patch | Evidence | Cost |
|---|---|---|---|---|---|
| C-17 | Two side cliff sensors on outriggers at (80, +/-96, 12) mm; six in all; trigger text; expected floor side 12.0 / 33.8 / 53.0 mm; sensor lead figures; cliff part mass 4 -> 6 g, plus 5 g of brackets and leads not modelled | D1/D-1: near-parallel edges always failed with four sensors | dyn#0-4, 9-10, 31 | DYN.md D-1; `explore1.py`; mech `cliff-study.json` (position clear in all poses, see R-6) | +USD 16, about 7 g, 2 more multiplexer channels |
| C-18 | Width 176 -> 204 mm (new width basis note) | Brackets stick out | dyn#7-8 | estimate (not in CAD) | Brackets can catch; doorway and case sizes |
| C-19 | BOM cliff breakouts 4 -> 6 (USD 32 -> 48); Brain and electronics group 494.45 -> 510.45; prototype BOM 1,360.84 -> 1,376.84; first-unit budget 1,565 -> 1,580; production line renamed (USD 13 kept) | D-1 | dyn#5-6, 69-72 | budgets.py: group and total PASS; first unit 1583.4 rounds to 1580 | +USD 16 prototype, +USD 15 budget; production not re-priced |
| C-20 | Cliff beam assumption (25 degree cone, partial-edge rule, spot radii, bench gate); bench confirmation text | D4/P14 | dyn#12, 37 | ST AN4545 (not measured) | Week-7 bench gate |
| C-21 | Forward cap 0.20 -> 0.15 m/s; floor-confirmed 0.25 -> 0.18 m/s; floor-confirmation rule and residual risk; DL/DR caps; wheel rpm 66.3 -> 47.75 | D-2: 0.16 m/s left 14.63 mm with the finer search | dyn#14-15, 21-22, 62-66 | `forward_fine` 15.53 mm at 0.15; depth fault 12.71 at 0.18 | Top speed -25% (1 m takes 6.7 s, was 5.0) |
| C-22 | Reverse only by retracing (at most 200 mm, heading within 3 degrees); back-off 20 mm; no-allowance back-off at 0.02 m/s and off until the bench gate | D2, D-3: reversing into unseen floor gave 6.1 mm | dyn#11, 17 | `retrace` worst 17.5 mm (60 ms) | No free reversing; "turn, then back up" not possible |
| C-23 | Arc rule: yaw 30 deg/s, faster wheel at the cap (0.112 m/s body) | D-4: outer wheel ran 0.24 m/s, 5.8 mm | dyn#18 | `arcs` worst 18.0 mm (now 17.9, C-70) | Sweeping turns slower |
| C-24 | Turn on the spot 65 -> 50 deg/s; tail swing speed 0.181 -> 0.1395 m/s; tail swing margin 11.6 -> 16.9 mm; tail swing rule text; simulated spin figures | D-5: 65 deg/s on a slippery 7 degree slope slid the tail 28-30 mm past the edge | dyn#33-36, 43 | `spin` 14.8 mm level; slopes 12.9 (now 15.2 / 13.0, C-70) | Half turn 3.6 s (was 2.8) |
| C-25 | Wheels move only standing (`travel_poses`) | D-6: tall forward 12.7 mm | dyn#16 | `straight` info case | 0.66 s to lower before driving |
| C-26 | Slope mode from 2 degrees (0.12 m/s, 30 deg/s, brake 1.8 m/s2); brake rule text; slope rule text; brake margin 2.38 -> 2.48; brake margin by slope (new); brake basis; step tail lift 4.75 -> 4.95 m/s2 | D-7: margin 1.93 at 7 degrees with the 2.0 brake | dyn#19-20, 23, 39-42 | `brake`; `brakeprobe.py` | Slower on slopes |
| C-27 | Held-slope figures: first failure at friction 0.3 10.0 -> 9.25 deg; basis | D3/P13 | dyn#24-26 (dyn#24 sets 14.0 to 14.0, no change) | `hold` | none |
| C-28 | Knock: approach 10 -> 25 mm; N1 cap 0.48 -> 0.40 N-m for the whole descent; press from measured contact; surface tolerance 10 mm (new); contact-force limit text and simulated forces (held 6.4 -> 7.81 N, impact 6.5 -> 8.14 N, both under 8 / 12) | D5: a surface 10 mm high met at 36.7 N | dyn#27-30, 44-45 | `knock` | 0.6 s longer per knock; N1 must report contact |
| C-29 | Edge margins restated (closest approach, cone, 60 ms): forward 20.1 -> 15.5, depth fault 17.5 -> 12.7 (both quoted lower since C-70: 15.4 and 11.9), depth rule 25.5 -> 16.2, reversing 10.1 -> 17.5 mm, new rows for arcs, spin and slopes; worst-case basis text; stop distances for 0.15 / 0.18 / slope mode | P11, P18 | dyn#13, 32, 38 | `derive_dyn.py` | Tighter margins than revision B quoted (the method is stricter) |
| C-30 | Sit budget: brake from the confirmed cap 125 -> 90 ms; total 1283 -> 1248 ms | Derived from the 0.18 m/s cap | dyn#67-68 | budgets.py PASS (1248 of 1500 ms) | none |
| C-31 | Mass roll-up 2360 -> 2372 g; design 2505 -> 2515 g; target; Glide 1288 -> 1300 g; chassis link 676 -> 688 g; head share; centre of mass sitting (13.1, -0.1, 80.1) -> (13.4, -0.1, 79.9), standing (5.8, -0.1, 89.0) -> (6.2, -0.1, 88.9); side tip 26.0/22.7/23.3 -> 24.7/21.7/22.0 deg; inboard 55 -> 53.8 mm; pad share 0.76 -> 0.77; pitch-over 5.98 -> 5.94 m/s2; quasi-static margin 2.99 -> 2.97 | Derived (C-15, C-17, C-14) | mech#33-48 then dyn#46-61 (R-1) | mech `derive.py` re-run on the candidate: 16 of 16 match | +10 g mass |

### Spec text sweep (proposal TEXT.md)

| # | What | Why | Patch | Evidence | Cost |
|---|---|---|---|---|---|
| C-32 | Power board "Pi-branch e-fuse"; camera "shutter slide" (ports, BOM, demo 3); desk-fall energy text | P19 (F10) | text#0-4 (text#4 then superseded by R-12) | TEXT.md | none |
| C-33 | Mobility and plan text: day-one list (superseded by R-3), slope line "stops and sits above 7", waddle and bank deferred in protocol 1.0 and 2.0, week-7 plan | docs 13, 16; firmware 12 | text#5-9 | TEXT.md | none |
| C-34 | Head link size 120 x 98 x 84 -> 130 x 98 x 88; decision-log note | docs 17 | text#10-11 | TEXT.md | none |
| C-35 | Wade mass 2.66 -> 2.64 kg in decisions, risks, decision log; 160 -> 140 g over; 203 -> 196 g contingency; torque-check mass basis note (2.66 kept, conservative) | cad B5 | text#12-17 | TEXT.md | none |
| C-36 | Wade walking heights marked unconfirmed; new note on heights in named poses | cad B2, B3 | text#18-19 | TEXT.md | none |
| C-37 | Dock contacts "3 mm proud, no boss"; camera view under the bill 20 -> 12 degrees in dock text | drawings B1, B5 | text#20-21 | budgets.py camera figure | none |
| C-38 | Knock "what" text: N1 lifts back to the approach point between taps | protocol B-1 | text#22 | consistent with C-28 (R-13) | none |
| C-39 | New `wheels.stop_kinds` (re-based, R-4), new `slope.measurement`, floor tolerance "the smaller of 10 mm and 3%" | protocol B-2, B-5, B-6; firmware B-2, B-4 | text#23-25 (text#25 re-based, R-2) | TEXT.md | none |
| C-40 | New heartbeat `deadline_basis` (re-derived R-5: 100 + 1248 = 1348 ms of 1500, 152 to spare) | SI-B1 | text#26; merge | budgets.py | none |
| C-41 | Identity chip text (CRC-32 since B; record format open) | protocol B-7 | text#27 | TEXT.md | none |
| C-42 | Security reserve text (USD 1.50 a month; open decision 17) | P20 | text#28 | TEXT.md | none |
| C-43 | Neck rig pass rule (week 2) | docs 21 | text#29 | TEXT.md | none |
| C-44 | Open decisions 13 to 18 (keel connector, neck moves in normal builds, skills count, identity memory, security reserve, counsel budget) | docs 20 and others | text#30-35 | TEXT.md | none |

### Merge lane (this lane; `merge/merge.patch.json`, built by `tools/build_merge_patch.py`)

| # | What | Why | Patch | Evidence | Cost |
|---|---|---|---|---|---|
| C-45 | Day-one mobility line, `go` tool limits and reverse range (-30..100 -> -20..100 cm, retrace only), depth sensor "use", sensor lead note, risk 6 fallback (0.20 -> 0.15 m/s, inboard 55 -> 54 mm), decision-log yaw note, audit still-open note, hub-motor bench-gate texts (boost-removal test 0.25 m/s / 66 rpm -> 0.18 m/s / 47.75 rpm; noise test at 0.15 m/s), Glide summary and keel I2C bus "six cliff sensors", week-7 plan names the bench gates, stern note per pose, height basis notes the revision C CAD agreement | Text described values C-17 to C-29 changed (R-3, R-4, R-11) | merge | stale-text search (`work/stale.py`) | The boost stage might become removable at 0.18 m/s (bench gate G0 decides) |
| C-46 | Bow cliff sensors: the fender needs a sight window for the 25 degree cone (drawn by the reconcile lane, C-54) | R-7 | merge | mech `cliff-study.json`: 112.7 mm3 of fender inside the cone | CAD change |
| C-47 | Fall energy 18.4 -> 18.5 J (spec and risk 6); kinetic energies recomputed, adding 0.15 and 0.18 m/s | Derived from the 2515 g design mass (R-12) | merge | budgets.py: 18.50 recomputed; 0.028 / 0.041 J PASS | none |
| C-48 | Speaker 36 mm in the prototype and production BOM lines and history notes; head width in the landmark note | Mech prose left for the editor (R-10) | merge | MECH.md | none |
| C-49 | Open decisions 19 to 23 (keel approval, driving limits, outrigger width, speaker, week-12 film setup) | What revision C asks of the founder | merge | FOUNDER_DECISIONS_REVC.md | none |
| C-50 | Revision label "C (candidate ...)"; date 2026-12-04 | | merge | | `drawings/check.py` compares the layout revision with the spec revision |
| C-51 | budgets.py: K-1 to K-4 above | | `merge/budgets.diff` | budgets-report.txt | K-2 is a possible loosening |
| C-52 | MASTER_SPEC.md rebuilt for revision C (`tools/merge_master.py`); tools: `apply_patch.py` quoted keys, `make_master_c.py` sentinel shim, `build_merge_patch.py`, `changed_paths.py` | Consistency of the prose with spec.json | | budgets.py section 7 prose checks PASS at FAIL level | none |

### Reconcile lane (proof failures; `proposals/reconcile.patch.json`, 37 operations; evidence `evidence/RECONCILE.md`, `evidence/reconcile/`)

The 3D-model proof (`evidence/PROVE-CAD.md`, F-1 to F-5) and the simulation proof (`evidence/PROVE-SIM.md`, F1, F2) failed. Each failure is fixed below and the failed checks were run again on the changed candidate.

| # | What | Why | Patch | Evidence | Cost |
|---|---|---|---|---|---|
| C-53 | Side outriggers drawn: a PETG beam printed with each fender, outboard of the tyre (1.6 mm clear), from the side sensor's pocket (open underneath) to the fender nose. Width over them 204.4 mm (spec 204 kept). Fender 19 -> 21.5 g; cliff part 6 -> 8 g (2 g of leads; its 3 g of brackets are now in the fenders). Notes and decision 21 updated | PROVE-CAD F-1 | reconcile, F-1 ops; `mech_cad.diff` (body.py, params `glide.cliff_side_bracket`) | check.py envelope 262.0 x 204.4 x 308.8 PASS; drawings check "overall width: spec 204, CAD 204.4" PASS; sensor views: both side sensors mounted, view clear sitting/standing/tall; hip range clear -14 to 35 deg | About 4.4 g of PETG; +7 g on the roll-up in all (it had left the 5 g listed as not modelled out of the cliff part's mass) |
| C-54 | Conical sight window (25 deg cone, radius +1 mm) through each fender under the bow sensors | PROVE-CAD F-2 | reconcile notes; `mech_cad.diff` (params `glide.cliff_sight_window`) | cliff.py and sensor views: 0 mm3 in the bow cones in all three poses (was 102.1 mm3) | none |
| C-55 | Same window through the skeg under the stern sensors | PROVE-CAD F-5 (from revision B) | reconcile notes | sensor views: stern cones clear in all three poses (was 2.8 mm3) | none |
| C-56 | STEP writer merges identical point, direction and vector entities after rounding (lossless) | PROVE-CAD F-3 (stand-and-tall file 5.04 MB, limit 5 MB) | `mech_cad.diff` (core.py, params `step.merge_identical_points`) | 5,044,564 -> 4,314,619 bytes on the same file, re-import 260 of 260 solids, volumes and centroids identical; rebuilt: sit 4.15, stand-and-tall 4.32, Wade 3.31 MB | none. No check was changed |
| C-57 | Wade model: 9 mm holes in pelvis deck and shroud, two 10 mm holes in the gait board, hip roll servos 1.5 mm outboard (spec position y +/-52.0), a notch in each foot's inner edge to y +/-13 at the front screws (not the whole edge: the foot width and tip figures stay) | PROVE-CAD F-4 | reconcile, F-4 ops; `mech_cad.diff` (wade.py, params `wade.keel_access`) | wade_keel.py PASS, 4 of 4 screws clear (was 4 blocked) | Envelope model only |
| C-58 | Slope mode holds only SIT or STAND: TALL is refused from 2 deg, and a robot in TALL is lowered to STAND (0.66 s) | PROVE-SIM F1 (finding D3 not closed: tall slid at 9.0 / 11.5 / 13.25 deg against the standing 9.25 / 12 / 14) | reconcile, `slope_mode.rule`, `poses_allowed` (new) | lowmu_tilt re-run: sit/stand first failure 9.25 / 12 / 14 = spec, factor 2.00; new safety row: tall holds to 8.75 deg at friction 0.3 >= the 7 deg stop-and-sit slope; make_report 0 unlisted, the 4 held-slope known_conflicts entries removed; pytest 39 passed, 2 xfailed | No hardware. Tall is not available on slopes of 2 deg or more |
| C-59 | Slope basis text re-derived by derive_dyn.py: tall "slides at 13.25 / 11.5 / 9 (holds at 13 / 11.25 / 8.75)" read from the result file | PROVE-SIM F2 (the typed "13.0 / 11.25 / 9.0" mixed holds and slides) | reconcile, derived | derive_dyn output = spec (70 of 70) | none |
| C-60 | Derived values after +7 g: roll-up 2372 -> 2379 g, design 2515 -> 2522 g, Glide 1300 -> 1307, chassis link 688 -> 695, CoM sitting (13.5, -0.1, 79.8), standing (6.3, -0.1, 88.8), pitch-over 5.93 m/s2, inboard 53.7 mm, fall energy 18.5 -> 18.6 J; sim re-run: brake margin at 1.99/2 deg (cap) 2.35 -> 2.325 and 2.611 -> 2.583, knock impact 8.14 -> 8.12 N | Derived | reconcile, derived (derive.py, derive_dyn.py, budgets.py) | budgets PASS, 4 WARN | none |
| C-61 | `tools/merge_master.py`: the string sync no longer writes a new text twice when the old text is part of it | Found here: the candidate MASTER_SPEC had 4 doubled passages (bow sensor note, slope rule, terrain line, an open-items line) | tool | MASTER_SPEC rebuilt; budgets prose checks PASS | none |

### Audit-fix lane (findings A1 to A13 of `AUDIT.md`; `proposals/auditfix.patch.json`, 28 (14 rule inputs, 14 derived) operations; code `proposals/auditfix_sim.diff`, `proposals/auditfix_cad.diff`; evidence `evidence/AUDIT-FIX.md`)

The independent audit found 6 major and 6 minor faults and 1 nit. Each is answered below. Simulation figures are from one full `run_all.sh` on the fixed candidate (2522 g), run from empty results; attack figures from `tools/auditfix_attack.py` (the audit's attack functions) in the private copy.

| # | What | Why | Patch | Evidence | Cost |
|---|---|---|---|---|---|
| C-62 | Wheel hold during every hip move (`posture.wheel_hold`): the hub speed command is offset by minus the hip rate and minus the torso pitch rate, so the tyres do not roll; cliff reflex and no-reading actions say "sit with the wheels held" | A1: a pose change 15 mm from an edge rolled a wheel 9 to 14 mm toward it; the reflex ends in a sit | auditfix (A1 ops) ; `simlib.py` hold | `exp_revc.py pose_change`: with the hold, 15 mm from an edge, the most a wheel moves toward it is stand->sit 1.14 mm (11.05 without), sit->stand 0.37 (10.27), stand->tall 0.06 (8.78); forward edge stop + back-off + sit, stand, tall, stand: closest 16.71 mm (rule 15); retrace stop + same: 29.09 mm (rule 10); no falls | Firmware rule in the spine (about a day). Residual: the tail contact still moves with the body geometry (tall->stand 4.92 mm, tall->sit at the reflex rate 6.04 mm toward an edge behind; from 15 mm a parked robot ends 8.94 mm from it, on the desk; without the hold the reflex sit from tall put the tail 11.29 mm over the edge) |
| C-63 | Slope mode starts on the first R24 reading of 2 deg (`persistence_ms` 0); leaving keeps 500 ms below 1.5 deg (`release_persistence_ms`); wheels wait `start_settle_ms` 200 for a valid slope figure after power-up, a set-down, a body change or a hip move; `entry_rule` text | A2: the 200 ms window ran the level caps on a slope (6.9 deg: 14.09 mm, brake margin 1.95) | auditfix (A2 ops) | `exp_revc.py slope_entry`: starting on a slope (slope caps from rest): 2 / 5 / 6.9 deg 16.7 / 16.6 / 16.6 mm (rule 15); a slope rising under a robot at the level cap, slope mode on the first reading: 16.66 mm worst of 672 runs, 0 falls, 0 untriggered; brake margin at the level brake on the steepest slope reachable before the first reading (3.04 deg): 2.25 (rule 2.0) | Slope mode can switch on for a single bump (0.12 m/s until 500 ms below 1.5 deg) |
| C-64 | `go.args.distance_cm` is the plain range "-20..100"; the retrace note moves to `go.limits` | A3: the brain read the old text as free text and refused every go | auditfix (A3 ops) | brain tests (copy, fixed spec): 9 failed / 847 passed against 14 / 842 on the candidate and 6 / 850 on revision B; no go refusal left (3 remaining failures are intended rev C behaviour, ripple list) | none |
| C-65 | Cliff stationary-trip response (`cliff.stationary_trip`): wheels held at zero, CLIFF raised, wheel commands toward the tripped row refused; stern trip drives forward away from the edge | A10: undefined; a 5 N push for 1 s or more slid a parked robot off a friction-0.3 desk in the audit | auditfix (A10 op) | not simulated (firmware rule); shove figures in `stability.edge_outside_rating_mm` | Firmware rule; the sideways-push limit is stated, not cured |
| C-66 | Desk assumptions (`cliff.desk_assumptions`): square edge, tyre friction 0.3 or more; rounded edges and lower friction are outside the rating until the week-7 bench; new spec block `stability.edge_outside_rating_mm` with the chamfer, low-friction and shove results | A9 | auditfix (A9 ops, derived) | `auditfix_attack.py chamfer_sizes slope shove`: 45 deg chamfer, closest to where the flat top ends at 0.15 m/s: 0.5 mm 15.76, 1 mm 15.26, 2 mm 14.26, 3 mm 13.26 mm (0.13 m/s: 16.10 / 15.60 / 14.60 / 13.60, so slowing down does not cure it); friction 0.25: 1.99 deg forward 15.65 to 16.07, depth fault 10.98 to 13.07; 6.9 deg downhill with slope caps 14.26 mm; shove 5 N at friction 0.3: 5 of 12 cases pushed off (1 s or longer); friction 0.5: 0.14 to 2.18 mm, none | User-guide line; week-7 bench adds a 3 mm chamfered edge |
| C-67 | Knock bench gate (`knock.bench_gate`): measure bill-tip stiffness at week 7; the knock stays off until impact <= 12 N and held <= 8 N at the measured stiffness; `stability.knock_stiffer_tip_N` | A11: a 10x stiffer tip gives 12.9 N | auditfix (A11 ops) | `auditfix_attack.py knock`: 3x 9.08 / 7.80 N, 10x on a 10 mm surface 12.9 / 7.88 N | Knock possibly later than the other moves |
| C-68 | Chest fallback names the 36 mm driver | A5 | auditfix (A5 op) | spec text | none |
| C-69 | `tools/merge_master.py`: writes the adopted wording when the label is "C" (candidate wording otherwise); rebuilds the prototype parts table, group totals, total and budget from `bom_prototype`; at-a-glance parts row; floor-confirmation and noise-test speeds read from the spec (0.15 m/s); width line no longer "estimate" | A4 (merge before the text edit), A5 (rev B parts table USD 1,360.84, 0.20 m/s texts) | tool | budgets.py new prose checks: 6 FAIL on the candidate MASTER_SPEC, PASS on the rebuilt one | none |
| C-70 | Edge figures re-derived from the full run at 2522 g (spin, arcs, slopes, forward_fine to 10 mm start offsets) and new blocks `stability.pose_change_edge_mm`, `stability.slope_entry_edge_mm` | A8, A12 | auditfix (derived, `build_auditfix_patch.py derived` from `derive_dyn.py` output) | full run_all.sh at 2522 g; derive_dyn.py: 11 of 70 values differ from `derived_dyn_final.json` (spin 14.8 -> 15.2, spin on slopes 12.9 -> 13.0, arcs 18.0 -> 17.9, arcs on slopes 17.3 -> 17.5, depth fault 12.7 -> 12.2, spin by case); forward_fine to 10 mm offsets: forward 15.53, depth fault 12.16 mm; `tools/attack.py fine` (0.5 deg, 1 ms): 15.47 / 11.98 mm, quoted 15.4 / 11.9; revc_claims 70 rows, all quoted figures agree | none |
| C-71 | APPLY.md: `views.py` after `build.py`; label-driven merge (no hand edit); one `run_all.sh` (no second exp_revc); plot name `edge_margins.png` and the 15 mm line; 12 files in `dyn_sim.diff`; audit-fix diffs and patch; derive_dyn compared within 0.5 mm, not "equal" | A4, A12 | APPLY.md | step 2 chain run in the private copy: drawings 155 passed / 0 failed ('overall width' PASS) after views.py and the layout revision; CAD check 32 PASS / 1 WARN / 0 FAIL | none |
| C-72 | CAD check report no longer calls the 21.7 deg sitting side tip "conservative"; it states the difference to the model (+0.10 deg, allowed 0.3) | A13 | `auditfix_cad.diff` | `cad/check.py` PASS, 'The spec figure is 0.10 deg above the model'; check 32 PASS / 1 WARN (the old neck-sweep warning) / 0 FAIL; `tip.py` 21.59 / 24.48 / 21.98 deg | none |
| C-73 | FOUNDER_DECISIONS_REVC.md: 17 g (not 10 g); audit-fix rules A-1 to A-5; the thin forward margin (0.47 mm over the rule) said plainly | A5, A9 | text | - | none |

### Closeout lane (re-audit findings R1 to R5 of `AUDIT.md`; `proposals/closeout.patch.json`, 5 operations; code `proposals/closeout_sim.diff`; evidence `evidence/CLOSEOUT.md`)

| # | What | Why | Patch | Evidence | Cost |
|---|---|---|---|---|---|
| C-74 | APPLY.md step 5 and the protocol and firmware rows of the ripple list give the slope rule as it is: on at the first reading of 2.0 deg (`persistence_ms` 0), off below 1.5 deg for 500 ms, 200 ms start settle; `cliff.bench_confirmation` quotes the current margins (15.4 / 11.9 / 17.5 / 15.2 mm, was 15.5 / 12.7 / 17.5 / 14.8); C-23, C-24, C-29 and DYN.md carry pointers to the newer figures | R1 | closeout (1 op) | stale-rule search (`evidence/closeout/logs/stale_rules_before.txt`) | none |
| C-75 | MASTER_SPEC safety table: rows for the parked edge trip (A10) and the desk rating (A9); the knock row says the knock is off until the bench gate (A11); the revision C block names the desk assumption and the knock gate | R1 | `tools/merge_master.py` | budgets PASS (K-14) | none |
| C-76 | MASTER_SPEC: the chest fallback names the 36 mm driver; the stranded-robot sentence says 54 mm (spec 53.7, was 55); `tools/stale_figures.py` lists the remaining revision B figures (22 hits, all history or unrelated) | R3 | `tools/merge_master.py` | budgets: FAIL on the old document, PASS on the rebuilt one | none |
| C-77 | Spec stamp and quoted-figure rows (K-12, K-13); `exp_revc.py` print fix for quick mode (placed_forward used the 60 ms key, which quick mode does not make) | R2 | `closeout_sim.diff` | stamp unit tests 7 passed (4 fail on the audit-fix stamp); make_report rc 0 with the new rows on the re-audit's full results; four mutations caught | every earlier result is stale: one full run |
| C-78 | `stability.pose_change_edge_mm.closest_with_hold_mm` (level 8.94 mm; 6.9 deg toward the edge: tall->sit 7.84, tall->stand 8.94, stand->sit 12.76, sit->stand 13.31; 5 and 2 deg) and its basis; new job `exp_revc.py pose_change_slope` | R4 | closeout (2 ops) | `exp_revc.py pose_change_slope` 256 runs, 0 falls; identical rows from the re-audit's `reaudit_attack.py slope_pose` | about 1.5 min more per full run |
| C-79 | `edge_outside_rating_mm.basis` and new `stability.knock_stiffer_tip_N_basis` say these attack-only figures are checked by nothing automatic and how to re-run them | R2 | closeout (2 ops) | spec text | none |
| C-80 | `dyn_sim.diff` re-made with one section per file (same result byte for byte); APPLY step 6 says what each dry run prints; the "To change revision C later" code block repaired; FOUNDER page A-1 gives the slope figure | R5, R4 | text, diff | `evidence/closeout/logs/sim_diff_chain_check.log` | none |

### Brain-side part (proposals Q1 to Q31, decided by the brain-side team; re-based and merged by the final-merge lane: `proposals-mind/mind.rebased.patch.json`, 96 operations; `proposals/final.patch.json`, 4 operations; evidence `evidence/FINAL.md`, `proposals-mind/evidence-final/`)

One row per brain-side decision, in question order. The longer story is in `proposals-mind/MIND.md` section 2.

| # | Q | What (one plain sentence) | Patch | Evidence |
|---|---|---|---|---|
| C-81 | Q1 | A late spine loop is a fault when the mean of the last 20 ticks is above 7 ms or one gap is above 15 ms (**10 ms since C-121**, final audit F1); cliff sensors are read on a 10 ms time base. | mind.rebased | proposals-mind/CTRL.md Q1; evidence-ctrl/q1_rule.txt, sweep_q1on_window.txt, q1_window_rule.diff |
| C-82 | Q2 | A sit counts as done only when both hips are measured within 3 deg of the sit angle; motors go off at the latest 500 ms without progress or 10 s after the planned arrival. | mind.rebased | proposals-mind/CTRL.md Q2 |
| C-83 | Q3 | A wheel whose measured speed is more than 50 mm/s from its command for 200 ms raises WHEEL_BUS (bench-gated figures). | mind.rebased | proposals-mind/CTRL.md Q3 |
| C-84 | Q4 | A cliff sensor that has not updated for two readings (20 ms) counts as giving no reading, so the edge reflex runs at once. | mind.rebased | proposals-mind/CTRL.md Q4 |
| C-85 | Q5 | The edge back-off depends on the pose: 20 mm standing, none seated or tall, and only inside the retrace allowance. | mind.rebased | proposals-mind/CTRL.md Q5; final-merge D1, D2 |
| C-86 | Q6 | Before the hips move, the spine brakes the wheels to rest; then it holds them during the move. | mind.rebased | proposals-mind/CTRL.md Q6; final-merge D4 |
| C-87 | Q7 | The spine's knock figures: approach 11 deg of N1 (25 mm), N1 cap 0.40 N-m (13.6 % of stall), contact = 1 deg lag or a load rise. | mind.rebased | proposals-mind/CTRL.md Q7, POSES.md section 3 |
| C-88 | Q8 | The stop button's sense wire moves to the normally-closed contact, so a broken wire reads as pressed (cost 0 to 2 USD, not yet in the parts list). | mind.rebased | proposals-mind/CTRL.md Q8; open decision 25 |
| C-89 | Q9 | The host build gets one stale bit per cliff sensor in SIM_INPUT, to test the stale-reading rule. | mind.rebased | proposals-mind/CTRL.md Q9 |
| C-90 | Q10 | Prototype spines update only with BOOTSEL held (shell opened); production spines run only our signed images until the founder decides. | mind.rebased | proposals-mind/CTRL.md Q10; open decision 24 |
| C-91 | Q11 | A spine transmit queue that cannot drain for 100 ms counts as a lost link. | mind.rebased | proposals-mind/CTRL.md Q11 |
| C-92 | Q12 | Hip servos and hub motors get up to 500 ms after motor enable for their first answer; after that 50 ms of silence is a fault. | mind.rebased | proposals-mind/CTRL.md Q12; evidence-ctrl/q12.txt |
| C-93 | Q13 | Retention: journal 90 days, forgotten notes restorable 7 days (never less), audit log 30 days. | mind.rebased | proposals-mind/SEC.md Q13; open decision 29 |
| C-94 | Q14 | 'Slow' pace is fixed: 0.075 m/s forward, 0.025 back, 25 deg/s on the spot, 15 deg/s in an arc. | mind.rebased | proposals-mind/SEC.md Q14; evidence-sec/q14_pace.txt |
| C-95 | Q15 | Product mode has no developer switch; developers use owner mode. | mind.rebased | proposals-mind/SEC.md Q15; open decision 30 |
| C-96 | Q16 | The knock holds the head at 28 deg (was 32): simulated 7.74 N held (limit 8) and 8.39 N impact (limit 12); re-run on the merged simulation with the same rows. | mind.rebased | proposals-mind/POSES.md section 3; evidence-final/revc_knock_h2_28_merged.json |
| C-97 | Q17 | The owner's per-connector table is edited only on the paired local page and stored where the agent cannot write; tools that can pay are locked to never. | mind.rebased | proposals-mind/SEC.md Q17 |
| C-98 | Q18 | Every owner-mode session is announced and violet; the camera works only after a person at the robot holds the crown, once per session. | mind.rebased | proposals-mind/SEC.md Q18; open decision 32 |
| C-99 | Q19 | The look tool and every expression stay inside the head envelope (look pitch -28..29). | mind.rebased | proposals-mind/POSES.md section 4; expressions.diff |
| C-100 | Q20 | A truthful privacy sentence and box text say what is sent where. | mind.rebased | proposals-mind/SEC.md Q20; evidence-sec/q20_banned.txt |
| C-101 | Q21 | Brain-lost budget rebuilt: 100 ms detection + 1300 ms sit budget = 1400 ms of the 1500 ms deadline; worst simulated case 1288 ms. | mind.rebased | proposals-mind/CTRL.md Q21; evidence-ctrl/test_ctrl_revc.cpp, sweep_*.txt |
| C-102 | Q22 | A second limits checksum covers every figure the spine acts on; on a mismatch the brain refuses all motion. | mind.rebased | proposals-mind/CTRL.md Q22 |
| C-103 | Q23 | Head look-up limit 29 deg (was 33): the pitch and roll motors keep at least 0.61 mm apart in the 3D model. | mind.rebased | proposals-mind/POSES.md sections 1, 2, 6; evidence-poses/pc_*.json; open decision 26 |
| C-104 | Q24 | The host build reports stall, torque cap, lights, stop kind, slope flag and retrace allowance for the differential test. | mind.rebased | proposals-mind/CTRL.md Q24 |
| C-105 | Q25 | Guests may use comfort devices (lights, heating, music, blinds) only when the owner allows it; locks, alarms, garage, gates and cameras are owner only. | mind.rebased | proposals-mind/SEC.md Q25; evidence-sec/q25_rule.txt; open decision 28 |
| C-106 | Q26 | A send, delete or share is confirmed by a 1-second crown hold or the paired phone, not by a spoken yes. | mind.rebased | proposals-mind/SEC.md Q26; open decision 27 |
| C-107 | Q27 | The first phone pairs at the robot; later phones need approval on a paired phone; clearing all pairings is a factory reset. | mind.rebased | proposals-mind/SEC.md Q27; evidence-sec/q27_pairing.txt; open decision 33 |
| C-108 | Q28 | Keys, memory and logs live on an encrypted partition keyed to the computer; no new hardware. | mind.rebased | proposals-mind/SEC.md Q28; evidence-sec/q28_inventory.txt |
| C-109 | Q29 | Prototype eye boards carry no radio code; the production eye driver has no radio. | mind.rebased | proposals-mind/SEC.md Q29 |
| C-110 | Q30 | The stern USB-C port charges only; servicing is over the network. | mind.rebased | proposals-mind/SEC.md Q30 |
| C-111 | Q31 | Guests may leave a message and say 'forget me', nothing else; offline notes and recall are for the unlocked owner only. | mind.rebased | proposals-mind/SEC.md Q31; open decision 31 |

Where an audit fix and a brain-side decision spoke about the same thing, the final-merge lane made one rule (decided by content; the log is `proposals-mind/evidence-final/rebase_final.json`, the story `evidence/FINAL.md` section 2):

| # | Decision | What | Patch | Evidence |
|---|---|---|---|---|
| C-112 | D1 (Q5 x A1) | The edge reflex sentence keeps the audit-fix wheel hold and adds the brain-side back-off conditions. | mind.rebased | proposals-mind/evidence-final/rebase_final.json; budgets 'edge reflex action sits with the wheels held' |
| C-113 | D2 (Q5 x A10) | One back-off rule for moving and parked trips: a parked robot moves its wheels by itself only when standing (was: in any pose). | mind.rebased | wheels.travel_poses; budgets 'parked edge trip moves the wheels only in the travel poses' |
| C-114 | D3 (Q4, Q5 x A1) | The no-reading sentence names the stale reading and the per-pose back-off. | mind.rebased | rebase_final.json |
| C-115 | D4 (Q6 x A1) | Hips wait for the wheels to stop, then hold them during the move. | mind.rebased | budgets 'hips wait for the wheels, then hold them' |
| C-116 | D5 (Q21 x A1, A2) | The brain-lost budget basis says the first-reading slope mode and the wheel hold do not change its terms. | mind.rebased | budgets brain-lost checks |
| C-117 | D6 (Q16 x A11) | Knock forces re-run at H2 28 on the merged simulation (identical rows); the stiffer-tip figures re-run at H2 28: a 10x stiffer tip now gives 14.81 N impact (was 12.9 at H2 32), 3x stiffer 9.16 N. | mind.rebased | proposals-mind/evidence-final/knock_stiffer_tip_h2_28.json, knock_stiff_h2_32.log (control: reproduces the old figures) |
| C-118 | open decisions | Four decisions the audits raised are now in the spec (34 desk rating, 35 knock bench gate, 36 pose change from tall at an edge, 37 parked robot at an edge). | `proposals/final.patch.json` (4 ops, `tools/build_final_patch.py`) | FOUNDER_DECISIONS.md |
| C-119 | MASTER_SPEC | The three brain-side edit files are folded into `tools/merge_master.py` (`mind_md_edits`): 24 edits written from the spec, 21 checked as already made by the generator; new section 10.11. | `tools/merge_master.py` | rebuild identical; budgets prose check PASS |
| C-120 | budgets.py | `mind_budgets.diff` applied; a new 'Brain-side rules' section (the checks APPLY_MIND.md described but nobody wrote) and a brain-side prose check. | budgets.py | budgets PASS, 428 PASS, 5 WARN (new: knock held margin 0.26 N), 0 FAIL |

### Final-fix lane (findings F1 to F12 of `AUDIT-FINAL.md`; `proposals/finalfix.patch.json`, 31 operations, built by `tools/build_finalfix_patch.py`; code `proposals/finalfix_sim.diff`, `finalfix_protocol.diff`, `finalfix_firmware.diff`, a re-made `mech_cad.diff`; evidence `evidence/FINAL.md` section "Final fix", `evidence/finalfix/`)

| # | Finding | What (one plain sentence) | Patch | Evidence |
|---|---|---|---|---|
| C-121 | F1 | The spine's loop rule faults on any single gap above 10 ms (was 15 ms); the limit is a spec figure, `realtime_controller.loop_timing.max_single_gap_ms`. | finalfix (loop_timing) | `evidence/finalfix/tools/e2b_rule.py`: 15 ms allowed 69.5 ms edge-to-brake; 10 ms gives 54.5 ms at worst (bound 55) |
| C-122 | F1 | One edge-to-brake figure: `cliff.worst_case_edge_to_brake_ms` 45 -> 55 ms (2 readings x 10 + 10 ms loop jitter + 5 + 20), in the spec, MASTER_SPEC.md and limits.json; the edge margins stay simulated at 60 ms, which covers it. | finalfix (cliff, loop_timing.why, timing_basis, basis texts, decision_log[7]) | budgets K-18 |
| C-123 | F1 | Closed-form stopping distances with 55 ms: 13.9 mm from 0.15 m/s, 18.0 from 0.18, 10.6 in slope mode, 3.4 reversing; tail swing 12.5 mm, leaving 15.5 mm of the 28 mm stern lead (rule 10). | finalfix (derived by the tool) | budgets stopping-distance and lead checks PASS |
| C-124 | F1 | The simulation's longer-delay model now starts from its own 45 ms sampling, not from the spec's worst case (otherwise the 60 ms runs would have simulated 50 ms). | `finalfix_sim.diff` | full re-run, `evidence/FINAL.md` |
| C-125 | F7 | The brain-lost basis states the uneven-tick worst case: six ticks of up to 10 ms give 1,418 ms, inside the 1,500 ms deadline (1,400 ms at an even loop). | finalfix (deadline_basis) | budgets K-18 |
| C-126 | F5 | The stop button is a power cut, not a braked stop: the hub motors coast; `brake_rule`, `stop_kinds` and `stop_button` say so; new open decision 38 (brake first, or keep the plain cut). | finalfix (wheels, stop_button, open_decisions[37]) | budgets K-20; not simulated |
| C-127 | F9 | Decision 22 no longer says the smaller speaker gives the full nod; `audit.still_open[2]` names the revision C CAD check. | finalfix | MASTER_SPEC.md lines rebuilt |
| C-128 | F10 | Decision 26 names the H2 servo's own +35 degree end stop (a touch, 0.00 mm; 0.44 mm at -30). | finalfix (open_decisions[25]) | founder page decision 26 |
| C-129 | F3 | Budgets checks for the four security and privacy rules (K-19). | budgets.py | wrong-value tests n6, n7, n10, n15 now fail budgets |
| C-130 | F8 | The founder page check rebuilds the page and compares it byte for byte (K-21). | tools/make_founder_page.py | planted figures 3 of 3 caught |
| C-131 | F6 | limits.json `wheel_modes`: yaw 30 deg/s moving forward (arc rule), 0 reversing; turning on the spot keeps 50. | `finalfix_protocol.diff` (protocol) | gen_limits in a copy: 0 inconsistencies |
| C-132 | F1, F12 | Firmware: one loop gap above 10 ms latches INTERNAL (was above 15 ms), with a new 11 ms test; the two tick-period tests that ran a whole run at 15 ms now check that INTERNAL is latched there; gen_headers compares `cliff_edge_to_brake_ms` with the spec. | `finalfix_firmware.diff` (firmware) | a limits.json with 70 now stops gen_headers; ctest in APPLY step 7 |
| C-133 | F4 | `mech_cad.diff` re-made with one section per file: the dry run in APPLY step 2 now exits 0. | proposals/mech_cad.diff | dry run 16 files rc 0; same tree as the old diff (diff -r) |
| C-134 | F2 | Superseded figures in this file's rows are marked or corrected (C-3, protocol limit row, brain head-range row). | CHANGES.md | this file |

### Re-check closure (install lead, 2026-12-15; findings G1 to G4 of `AUDIT-FINAL.md`, section "Re-check"; no spec change)

| # | Finding | What (one plain sentence) | Carried by | Evidence |
|---|---|---|---|---|
| C-135 | G1 | The simulation report calls 45 ms the even-loop sampling figure and says that the 60 ms runs cover the spec's 55 ms worst case (read from the spec); the 60 ms rows no longer say "not the spec's timing". Text only: no simulation input changes. | `proposals/recheck_sim.diff` (after `finalfix_sim.diff`, APPLY step 4) | make_report on the final-fix lane's results: spec stamp 0 of 52 stale, same counts; `edge_sweep` re-run alone: same figures (`evidence/FINAL.md`, "Re-check closure") |
| C-136 | G2 | The privacy and security texts must equal their approved wording; the owner's longest journal is tied to decision 29 (K-22). | budgets.py | 20 of 20 wrong values fail budgets, including the re-check's three and the audit's n6, n7, n10, n15 |
| C-137 | G3 | The tail swing margin (15.5 mm, rule 10 mm) is checked against its own arithmetic (K-23); the final-fix response called its rule 15 mm and `evidence/FINAL.md` called the 15.5 mm forward edge margin "stern": both corrected where they stand. | budgets.py, AUDIT-FINAL.md, evidence/FINAL.md | 16.9 and a rule text of 15 mm now fail budgets |
| C-138 | G4 | Two firmware must-pass items in APPLY step 7: the single-gap limit generated from `max_single_gap_ms` and compared by gen_headers; the 10 ms cliff read schedule written and tested before the edge bench. | APPLY.md step 7 | not written (firmware team) |

## Conflicts and how each was resolved

| # | Conflict | Resolution |
|---|---|---|
| R-1 | 16 derived paths (mass roll-up, design mass, target, Glide and chassis masses, head share, both centres of mass, three tip angles, inboard distance, pad share, pitch-over, quasi-static margin) were set by mech and again by dyn | Kept as a chain (dyn's "old" values are mech's "new" ones). Verified by re-running the mech lane's `derive.py` on the candidate's budgets output: 16 of 16 equal |
| R-2 | `safety_limits.wheels.floor_confirmation.rule`: the text lane changed the tolerance wording on revision B's 0.20/0.25 sentence; dyn changed the speeds | Text operation 25 re-based on dyn's sentence; only "the smaller of 10 mm and 3%" kept from the text lane |
| R-3 | `mobility.day_one[1]`: the text lane rewrote it with revision B limits (0.20/0.25 m/s, 65 deg/s) | Replaced from the spec's revision C limits (0.15/0.18, arcs 30, retrace 200 mm, 50 deg/s, slope mode, standing only) |
| R-4 | `wheels.stop_kinds` (text lane) quoted "above 0.20 m/s" and a single 2.0 m/s2 brake | 0.15 m/s; 1.8 m/s2 in slope mode added |
| R-5 | `brain_heartbeat.deadline_basis` (text lane) quoted the sit total 1283 ms; dyn changed it to 1248 | Recomputed: 100 + 1248 = 1348 ms, 152 ms to spare; the MASTER_SPEC heartbeat row rebuilt the same way |
| R-6 | Side cliff sensors (dyn) against the mechanical envelope | (80, +/-96, 12) is a clear point of the mech lane's "outboard of the wheel" envelope (`cliff-study.json`: clear sitting, standing and tall; body clear of the wheel over the hip range; needs a bracket; widens the body). CAD floor heights 12.0/34.0/52.1 against the sim's 12.0/33.8/53.0 mm (0.9 mm at most, trigger 20 mm): sim values kept, budgets K-4 checks them within 2 mm |
| R-7 | The mech lane's trial pod at (102.5, +/-80, 12) is in `mech_cad.diff` and blocks the bow sensors' cone (25.5 mm3); the fender itself blocks it (112.7 mm3); MECH.md suggests moving the bow sensors there | Bow sensors kept at (100, +/-84, 24), because every revision C edge margin was simulated with them. CAD must set `params.json glide.cliff_trial_pair` to null and cut a fender sight window; the spec says so (C-46). Moving the bow sensors would need the dyn runs again |
| R-8 | Width over the side sensors: dyn says 204 mm (estimate), mech says "at least 192" | 204 kept as the stated estimate; CAD measures it when the brackets are drawn |
| R-9 | Side sensor lead: dyn 24.1 mm (floor spot), budgets geometry 20.1 mm (sensor body) | Both right for their definitions; spec keeps the floor-spot figure; K-4 checks the floor spot (24.3) |
| R-10 | MECH.md left prose for the editor (keel table, speaker, head width, keepout sentence, boost board, mic board, fan, side tip basis) | Spec texts and MASTER_SPEC edited (C-48, MASTER_SPEC steps). Fan and mic rows come from the parts table; the fan is still "30 mm class" in the BOM line |
| R-11 | Spec texts that still described revision B speeds, sensor count, speaker size or head width (found by a search of every spec string) | C-45 |
| R-12 | The text lane set the desk-fall energy to 18.4 J (2505 g); the mass is now 2515 g | 18.5 J, computed |
| R-13 | Knock text (text lane, between taps) against dyn's knock profile | Checked: consistent; no change |
| R-14 | Two of the text lane's MASTER_SPEC edits quoted text dyn changed (slope row, heartbeat row) | Rebuilt from the spec in `merge_master.py` |
| R-15 | TEXT.md says "no change to the wire format; protocol 2.0 stays valid"; dyn needs new reasons and a 6-sensor field | True for the text patch alone; revision C as a whole changes the protocol (ripple list) |
| R-16 | Revision B's MASTER_SPEC generator reads three figures dyn removed (`cliff_only_0.20_nominal`, `depth_fault_at_0.35_worst`, `worst_at_90_deg_s_revision_A`) | Filled with sentinel numbers for generation only; the paragraphs that use them are rewritten from revision C figures; the tool refuses to write a file containing a sentinel |
| R-17 | The revision B summary block in MASTER_SPEC is history, but the generator fills it with current numbers | Frozen to the official revision B text; a "Revision C" block added before it |
| R-18 | The part `cliff_sensors_x4` now holds six sensors | Name kept (CAD, the Glide part list and spec selectors use it); role and mass changed. Rename at the next revision if wanted |
| R-19 | `mech_cad.diff` (cad, drawings untouched) and `dyn_sim.diff` (sim) touch different packages; the sim must also follow mech's joint origins (H2, H3, T1) and the depth sensor | No file conflict. The sim reads spec.json at run time (dyn ran with the mech patch applied), so the order in APPLY.md is spec, then cad, then sim |

## Ripple list: what protocol, firmware, brain and persona must change

None of these packages was edited.

### Protocol (`robot/protocol`)

| Change | Spec paths | Detail |
|---|---|---|
| `gen_limits.py` refuses the candidate | `safety_limits.knock.profile`, `final_approach_mm` | It reads the approach from "last (\d+) mm"; the profile now says "bill tip 25 mm above". With that one pattern changed (private copy), the table changes as below |
| Limit values | `safety_limits.wheels.speed_m_s`, `speed_floor_confirmed_m_s`, `yaw_rate_deg_s`; `neck_head_keepout.envelope_deg`; `expressive_poses_deg.tuck`; `knock`; `brain_heartbeat.sit_budget_ms` | motion.wheel_speed_fwd_mm_s 200 -> 150; wheel_speed_fwd_confirmed_mm_s 250 -> 180; yaw_rate_dps 65 -> 50; wheel_modes forward/confirmed speeds the same, yaws **30** (the arc rule; `proposals/finalfix_protocol.diff`, final audit F6); safety.env_n1_min_cdeg -4800 -> -4600; env_n1_n2_sum_max_cdeg 11000 -> 10600; poses.tuck_cdeg[0] and pose_tuck -4000 -> -3800; knock_approach_cdeg 400 -> **1100** (corrected by the final-fix lane, F2; this row said 1000 before the brain-side knock pose); knock_n1_torque_permille 163 -> 136; reflex worst sit 1283 -> **1300** ms (hips 1083 -> **1058**) (corrected by the final-fix lane, F2; this row said 1248 / 1048 before the brain-side budget). A decision note still writes "0.48 N-m" by hand (generator bug) |
| `wheel_modes.reverse.yaw_rate_dps` comes out as 50 | `wheels.reverse_rule` | Must be 0: no yaw while reversing. Written as `proposals/finalfix_protocol.diff` (final-fix lane, F6): forward modes 30 (arc rule), reverse 0 |
| New limit fields | `wheels.arc_rule` (30 deg/s, outer wheel at the cap), `wheels.slope_mode` (on at the first reading of 2.0 deg, `persistence_ms` 0; off below 1.5 deg for 500 ms; 200 ms start settle, `start_settle_ms`; 0.12 m/s, 30 deg/s, 1.8 m/s2, no boost), `wheels.reverse_rule` (200 mm, 3 deg, cleared-by list, back-off 0.02 m/s, bench-gated), `wheels.travel_poses`, `cliff.backoff_max_mm`, `knock.surface_tolerance_mm`, `cliff.expected_floor_distance_mm.side` | MOTION_LIMITS / SAFETY_LIMITS payloads and vectors |
| Cliff readings: 4 -> 6 | `sensors[cliff_side_*]`, `cliff.trigger` | `cliff_mm` arrays (two messages) carry bow L, bow R, stern L, stern R; add side L, side R. `cliff_sensors` bit field 4 -> 6 bits. A wire change: needs a protocol minor version and new vectors |
| New reason or refusal codes | `cliff`, `wheels.reverse_rule`, `travel_poses` | CLIFF_SIDE (or CLIFF with a row field) beside CLIFF_BOW / CLIFF_STERN; REVERSE_NOT_RETRACE refusal; ERR_POSTURE (already exists) for WHEEL_* in TALL. Optional status flag SLOPE_MODE |
| Text | `wheels.travel_poses` | The posture for WHEEL_* becomes "STAND" (was "STAND or TALL"); PROTOCOL.md 8.5 floor tolerance wording (text lane); DEV_HIP_MOVE inhibit list includes SLOPE |

### Firmware (`robot/firmware`)

| Change | Spec paths |
|---|---|
| Regenerate the limit headers (`tools/gen_headers.py`) from the new limits.json; limits CRC constants in tests change | all of the above |
| Two more cliff reads in the 100 Hz loop (multiplexer channels 5 and 6) and a third expected-floor row (side 12.0 / 33.8 / 53.0 mm) | `sensors`, `cliff.expected_floor_distance_mm.side` |
| Retrace log: last straight forward leg (odometry and IMU yaw), allowance state, the clearing events, heading hold within 3 deg during reverse; refuse other reverses | `wheels.reverse_rule` |
| Arc limiter: yaw <= 30 deg/s and faster wheel <= the forward cap whenever v and yaw are both non-zero | `wheels.arc_rule` |
| Slope-mode state on R24 (on at the first reading of 2.0 deg, no time to enter; off below 1.5 deg for 500 ms; wheels wait 200 ms for a valid slope figure after power-up, a set-down, a body change or a hip move; audit-fix C-63, was 200 ms to enter): cap 0.12 m/s, spin 30 deg/s, brake 1.8 m/s2 on every path, no boost | `wheels.slope_mode`, `wheels.brake_rule` |
| Refuse WHEEL_MOVE and WHEEL_VELOCITY in TALL | `wheels.travel_poses` |
| In slope mode refuse TALL (ERR_POSTURE) and lower a robot that is in TALL to STAND (reconcile lane, C-58) | `wheels.slope_mode.poses_allowed` |
| Knock: torque cap 0.40 N-m from 25 mm above the estimate; N1 contact detection from load or position error; press 3 deg past measured contact | `knock.profile` |
| No-allowance back-off compiled off until the bench gate is recorded | `wheels.reverse_rule.reflex_backoff_without_allowance` |
| Neck envelope N1 -46, N1 + N2 106; tuck N1 -38 | `neck_head_keepout`, `expressive_poses_deg.tuck` |

### Brain (`robot/brain`)

| Change | Spec paths |
|---|---|
| `go` tool: speeds 0.15 / 0.18 m/s; slow pace fixed at 0.075 m/s (Q14, C-94); distance -20..100 cm and negative only as "back out the way you came"; refused while seated or tall; arcs at 30 deg/s with the outer wheel at the cap; slope mode | `body_tools[go]`, `wheels.*` |
| Navigation (`body.py` go-to): stand before driving (lower from tall, 0.66 s); split turns from forward moves or keep arcs inside the arc rule; never plan a reverse except as a retrace | `wheels.travel_poses`, `arc_rule`, `reverse_rule` |
| Body state: `cliff_mm` has six entries; names for the side row (for example "edge of the surface to the side") | `sensors` |
| New refusal handling: REVERSE_NOT_RETRACE, ERR_POSTURE for wheels in TALL | `wheels.*` |
| `knock_time_s` from the new profile (25 mm approach, about 0.6 s longer) | `knock` |
| Limits read from limits.json: yaw 50 deg/s, tuck -38 | protocol |

### Audit-fix additions (all packages)

**Added by the audit-fix lane (audit A3).** Owners in brackets.

| Package | Change | Owner | Evidence |
|---|---|---|---|
| Brain | With the fixed spec the brain parses `go.distance_cm` "-20..100" again. Update `tests/test_tools.py::test_posture_go_and_stop`: a -50 cm request is now clamped to -20 (it expects -30, revision B) | brain team | brain tests in a copy: 9 failed / 847 passed; 6 of the 9 also fail on revision B (copy layout) |
| Brain | The `head_pitch_rev_b` clamp (H2 -20 to +22.5) lifts by itself once the revision label starts with "C". **Superseded (final audit F2):** expressions and looks may use only the brain-side head band, H2 -28 to +29 degrees (`safety_limits.neck_head_keepout.envelope_deg`, C-103; the spine refuses anything above), not the CAD's free range -36 to +41, where the pitch and roll motors come within 0.61 mm and touch at +35. Tests `test_b14` and `test_b15` assert the revision B range and fail with revision C: update them, and check the expressions on the head v1 | brain team, with persona | same run |
| Protocol | `gen_limits.py`: change the knock pattern `last (\d+) mm` to `bill tip (\d+) mm above`; rewrite the stale `knock_contact_lag_cdeg` decision note (contact is now detected from N1 load or position error) | protocol team | copy: with that one pattern, limits.json written, 0 inconsistencies |
| Protocol | `gen_vectors.py` hard-codes revision B example values (`speed_mm_s` 200, yaw 60 / 65, a reverse-with-turn frame); on the revision C limits it stops (`range_wheel_move_yaw_over_cap`, line 411; the audit saw "value 200 outside catalogue range [1, 180]" at line 176). Take vector speeds and yaws from limits.json and make the reverse example straight | protocol team | copy: AssertionError at line 411 |
| Firmware | Wheel hold during hip moves (`posture.wheel_hold`); slope mode on the first reading, 500 ms to leave, 200 ms start settle (`slope_mode.entry_rule`); stationary cliff trip (`cliff.stationary_trip`); knock disabled until the bench gate (`knock.bench_gate`) | firmware team | spec rules; wheel hold and slope entry simulated (`evidence/AUDIT-FIX.md`) |
| Protocol | New limit fields: `slope_mode.persistence_ms` 0, `release_persistence_ms` 500, `start_settle_ms` 200 | protocol team | spec |

### Persona (`robot/persona`)

| Change | Spec paths |
|---|---|
| Any expression or skill text that drives in the tall pose, backs away freely or turns fast must change: driving is standing only, reverse is a retrace, turns are calmer (50 deg/s, 30 on slopes) | `wheels.*` |
| Tuck pose N1 -38 in `expressions.json` (and the brain's copy) if it is stored there | `expressive_poses_deg.tuck` |
| Knock clip timing (about 0.6 s longer per knock) | `knock` |
| The week-12 desk-edge film is set down at or just short of the edge (open decision 23) | `wheels.reverse_rule` |

### Brain-side additions (all packages; final-merge lane)

Every change each package must make for the brain-side part (Q1 to Q31) and the final-merge decisions (C-112 to C-117), with the file that carries it and the owner. "Not written" means the work is described here and in `proposals-mind/APPLY_MIND.md`, but no code exists yet. Results of applying the diffs in scratch copies: `evidence/FINAL.md` section 6.

| Package | Change | Carried by | Owner |
|---|---|---|---|
| Protocol | gen_limits: new budget keys (brake from the highest wheel speed, tick allowance, total 1300 ms), knock approach 11 deg (`knock_approach_cdeg` 1100), head band H2 2900 and slope 175, knock pose H2 2800, the knock regex fix (once; replaces APPLY step 4 item 1) | `proposals-mind/mind_protocol.diff` | protocol team |
| Protocol | gen_limits negative test: a knock at H2 30 is refused | not written | protocol team |
| Protocol | SIM_INPUT: one stalled bit per joint, one stale bit per cliff sensor (Q9, Q24); new host-build message SIM_STATUS (torque cap, lights, stop kind and brake rate, slope flag, retrace allowance left); minor version step | not written (spec `realtime_controller.host_build_telemetry`) | protocol team |
| Protocol | LIMITS_EXT and `limits_ext_crc32` in HELLO_ACK over every figure in `limits_checksum.must_also_cover` (Q22) | not written | protocol team |
| Protocol | PROTOCOL.md: 11.1 brain-lost chain (100 + 1300 = 1400 ms), 13.1 sit-done rule, 14.1 loop rule, stale-reading rule, transmit-blocked link loss, power-up grace; the parked-trip rule says only a standing robot moves (D2) | not written | protocol team |
| Protocol | `test_revb.py::test_named_poses_come_from_the_spec` hard-codes the knock pose H2 3200: read it from the spec | not written | protocol team |
| Firmware | gen_headers checks every envelope figure and spine pose against the spec; one test value | `proposals-mind/poses_firmware.diff` | firmware team |
| Firmware | Q1 loop rule (mean of 20 ticks above 7 ms, or one gap above 15 ms; **10 ms since C-121**: `proposals/finalfix_firmware.diff` changes the single-gap line) and its tests | `proposals-mind/evidence-ctrl/q1_window_rule.diff` (the tests are not written) | firmware team |
| Firmware | Q1 cliff sensors on a 10 ms time base (`rp2350_hal.cpp`); Q2 sit-done bound; Q3 wheel-speed plausibility; Q4 stale reading (NO_FLOOR first, then CLIFF_SENSOR); Q5 back-off by pose and D2 parked trip (standing only); Q6 hips wait for the wheels, then hold them (with audit A1); Q8 `RISHA_STOP_SENSE_NC`; Q11 transmit blocked; Q12 grace to first answer; Q22 `limits_ext_crc32`; Q24 SIM bits and SIM_STATUS | not written (spec rules; `APPLY_MIND.md` step 5 lists each test) | firmware team |
| Firmware | Q21: the brain-lost budget is claimed only after the spine refuses WHEEL_* in TALL and enforces the arc rule; then `test_ctrl_revc.ctrl_brain_lost_sweep_*` (every allowed case at 5, 6, 7 ms at or under 1,400 ms) | `proposals-mind/evidence-ctrl/test_ctrl_revc.cpp` (to move in) | firmware team |
| Firmware | `revb_envelope_guard_ends_joint_moves` commands H2 30, now refused; the limits-checksum tests (`test_vectors`, `test_link`) take the new value | not written | firmware team |
| Brain | Two tests read the envelope from limits.json | `proposals-mind/poses_brain.diff` | brain team |
| Brain | Expression data (brain copy) inside the envelope; one copy loaded from persona | `proposals-mind/expressions.diff` | brain team, with persona |
| Brain | Q14 fixed slow pace; Q22 checksum compare and motion refusal; Q25 house classes and the guest switch; Q26 crown-hold or phone confirm; Q17 money fields and the read-only policy table; Q13 retention 90 / 7 / 30 and audit redaction; Q15 remove `developer_switch`; Q18 remove `--local-console`, crown-hold camera, chime; Q31 guest `leave_message` and `forget_me`, owner-only offline notes; Q19/Q23 no code change | not written (`APPLY_MIND.md` step 6 names the files and tests) | brain team |
| Persona | Expression keyframes inside the head band (look up 29, knock H2 28); persona test | `proposals-mind/expressions.diff` | persona team |
| Persona | Q26 lines (CHARACTER.md 191 and 338, home-control and agent-concierge skills): "hold my crown or use your phone"; Q13 PRIVACY.md 90 / 7 / 30 and memory README 7 days; Q31 guest calls; Q18 the chime; Q20 box text in the judge's product facts; re-freeze the manifest hash (i13) | not written | persona team |
| Integration | `collision_free.json` H2 -2800..2900, revision "C"; `cross_check.py head_pitch` revision-aware; `e2e/run_e2e_revb.py` outside bits only when revisions match; `brain_lost.py` standing at 0.18 m/s, arcs and spins at the revision C caps, "tall, not moving", warns above 1,400 ms; coverage of the second checksum; the Q24 differential scenarios; `cross_check guest_house_controls`, `confirm_question`, `guest_memory` | not written, not tested | integration team |
| App | There is no `robot/app` package in this tree. The phone side of the local page (pairing at the robot, approval of later phones on a paired phone, the "Allow" confirm, the guest switch question, the retention settings with the 7-day undo floor) lives in `brain` (setupd and RishaApp) today; whoever builds the phone app takes these rules from `brain.local_page`, `brain.policy_defaults.confirmation`, `house_controls` and `brain.retention` | none | app owner (not yet named; founder to assign) |
| Docs | `RUN_ON_ROBOT.md` (encrypted `/var/lib/risha`, users `setup` and `mcp`, polkit rules, lost-robot list); `OWNER_MODE.md` lines 64, 71, 106 (Q18); the pairing guide (Q27); the compliance line (Q29); the user guide's desk rating (decision 34) and the knock bench gate (decision 35); decisions 24 to 37 with their decide-by dates in the decisions document | not written | docs owner |
| Sim (body team) | Nothing required: `brake_from_floor_confirmed_cap` (90 ms) is kept for `exp_glide.py`. The knock runs at H2 28 automatically (the model reads the spec). The stiffer-tip figures are attack-only: re-run `evidence/auditfix/tools/auditfix_attack.py knock` after a knock change | none | body team |
| Mechanical | `CHANGES.md` C-3 end-stop gap text (0.44 mm at -30, 0.00 mm at +35) and the H2 joint range (-30..31) or a part move (decision 26) | none yet | mechanical owner |

### Final-fix additions (all packages; final-fix lane)

| Package | Change | Carried by | Owner |
|---|---|---|---|
| Firmware | Single-gap limit 10 ms (two ticks) instead of 15 ms; a test that an 11 ms gap latches INTERNAL; gen_headers compares `cliff_edge_to_brake_ms` (55) with the spec. Apply after `poses_firmware.diff` and `q1_window_rule.diff` | `proposals/finalfix_firmware.diff` | firmware team |
| Firmware | The cliff 10 ms time base (C-81) must read on the first tick at or after each mark; with the 10 ms gap limit that bounds edge-to-brake at 55 ms. Measure the worst tick on the chip (loop_timing.bench_gate): a gap above 10 ms now stops and sits | not written | firmware team |
| Protocol | `wheel_modes` yaw: forward and floor-confirmed 30 (arc rule), reverse 0; `cliff_edge_to_brake_ms` becomes 55 by itself (gen_limits reads the spec). `tests/test_revb.py::test_other_rev_b_limits_come_from_the_spec` pins (20, 45) and fails: read it from the spec. PROTOCOL.md section 13: 55 ms worst case | `proposals/finalfix_protocol.diff`; tests and PROTOCOL.md not written | protocol team |
| Sim | `_delay_rules` base from the model's own sampling (45 ms), not the spec's worst case | `proposals/finalfix_sim.diff` | body team |
| Docs | Stop button: it cuts wheel power and the wheels coast (decision 38); edge to brake at most 55 ms; brain lost up to 1,418 ms with uneven ticks | not written | docs owner |
| Mechanical | Bench G0: measure the hub motors' coast-down from 0.15 and 0.18 m/s with power removed (decision 38). C-3's end-stop note is superseded (0.00 mm at +35) | not written | mechanical owner, with the lead |
| Sim | Re-check G1: the report text calls 45 ms the even-loop sampling figure and the 60 ms runs the ones that cover the 55 ms worst case. Apply after `finalfix_sim.diff` | `proposals/recheck_sim.diff` | body team |
| Firmware | Re-check G4, must pass before the edge bench: (1) the single-gap limit comes from the spec's `realtime_controller.loop_timing.max_single_gap_ms` through `limits.json` and the generated header, not typed as `2u * kTickMs`, and gen_headers compares it with the spec; (2) the 10 ms cliff read schedule (first tick at or after each mark) is written and tested | not written | firmware team |

## What I did not do

- I ran no CAD, drawing or simulation proofs. Two other engineers do that next on this candidate (APPLY.md steps 2 to 4).
- (Merge lane, later closed by the reconcile lane, C-53 and C-54:) the side outrigger brackets and the fender sight window were not drawn.
- `torque_checks.wheels` (weight 24.57 N and the step table) still uses 2505 g. The mass rose 0.4%; budgets.py passes them within its tolerance. I did not recompute them.
- The power table does not include the two extra cliff sensors. They draw a few milliamps, and the runtime is unchanged by budgets.py (idle 6.23 h against 6.2 stated).
- I did not change `cliff_sensors_x4`'s name (R-18).
- Speaker, microphone spacing, fan and keel-joint stiffness are not checked acoustically, thermally or structurally.
- The production BOM is not re-priced. The 36 mm speaker is not re-quoted.

Audit-fix lane (C-62 to C-73):
- The stationary cliff-trip response (C-65) and the 200 ms start settle (C-63) are firmware rules that no simulation exercises. The wheel hold (C-62) is simulated with the exact hip and torso pitch rates fed into the wheel speed loop; encoder and gyro lag and noise are not modelled.
- The tail-contact travel left under the wheel hold (up to 6.04 mm from tall to sit) is stated, not cured.
- The knock was not re-run with a measured tip stiffness: nothing has been measured.
- No hardware was used. The brain and protocol fixes in the ripple list were tried only in scratch copies; no other team's folder was edited.

Final-fix lane (C-121 to C-134):
- The stop button's coast-down is not measured or simulated; decision 38 asks the founder.
- The 55 ms edge-to-brake bound and the 1,418 ms uneven-tick figure are arithmetic and a search over tick sequences, not a firmware run. The firmware diff was compiled and its tests run only as `evidence/FINAL.md` says.
- The package tests of protocol, brain and persona still fail on revision B figures, as before; I did not edit those packages.

Final-merge lane (C-81 to C-120, the brain-side part):
- The CAD, drawing and simulation proofs were run from clean on the merged candidate (`evidence/FINAL.md`): all pass. The package tests of protocol, firmware, brain, persona and integration were run in a scratch copy and still fail, almost all on revision B figures in the tests; I did not change those packages.
- The brain-side code (firmware Q1 to Q24 rules, brain Q13 to Q31, protocol SIM_STATUS and LIMITS_EXT) is described in the ripple tables, not written.
- The parked-trip rule (D2) and the stale-reading rule (D3) are firmware rules no simulation exercises.
- The knock's held force (7.74 N against 8 N) and the 1,400 ms brain-lost budget are not measured; the host build gave up to 1,423 ms while it still lets the robot drive in TALL.
