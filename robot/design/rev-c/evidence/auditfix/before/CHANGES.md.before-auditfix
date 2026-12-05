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
  - The speaker gets smaller, 36 mm (was 40), so the head can nod over its full range again.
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
- **Changes:** C-1 to C-61 below. The lanes' four patches hold 194 single edits, and the reconcile patch 37 more, to the spec, which change 186 places in it (`changed_paths.json`).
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

## Checks changed in budgets.py (full diff: `merge/budgets.diff`)

| # | Check | Change | Stricter or looser | Why |
|---|---|---|---|---|
| K-1 | Side tip angles (mech lane, `proposals/mech_budgets.diff`) | Tail wheel taken on its roller row away from the tip (6.5 mm off the centreline), not on the centreline | **Stricter** (about 1.1 to 1.4 degrees lower) | P8; the omni wheel stands on one roller row |
| K-2 | Depth sensor at the chest surface (mech lane) | Compares the sensor's tilted front face with the chest window (x 80); revision B compared the box centre with the torso's largest x (82) | **Change of basis; can be read as a loosening.** With the sensor 4 mm aft, the old test reads 10 mm and fails | P6. The sloping chest does not reach x 82 at the sensor's height. A reviewer should confirm (decision listed in FOUNDER_DECISIONS_REVC.md, engineering items) |
| K-3 | Keel interface hard limit (merge lane) | Revision B ran it only in a folder named `rev-b`, so in `design/` and here it was skipped without a word. It now runs wherever `spec.revA.json` is found. The P1 values are reported as WARN while the revision label starts with C; any other changed keel value FAILs | **Stricter** than before (it was not running). The P1 exemption is a declared, listed exception | AF3 hard-limit rule; P1 is awaiting approval |
| K-4 | Cliff sensors (merge lane) | Every sensor named `cliff_*` is checked, not a fixed list of four: clear view down; expected floor per pose within 2 mm of the geometry (side 12.0/34.0/52.1 against the table's 12.0/33.8/53.0); side sensor 24.0 mm outboard of the wheel centre; side floor spot 24.3 mm ahead of the contact against 24.1 stated (1 mm tolerance); prototype BOM cliff quantity equals the sensor table (6 = 6) | **Stricter** (new checks) | D-1 |

My first version of K-4 compared the sensor's own position (20.1 mm ahead of the wheel contact) with the spec's figure. The spec figure is where the sensor's floor spot lands (24.1 mm), so that version failed. I fixed the definition, not the number: the check now finds where the beam meets the floor.

No rule threshold was changed. The candidate's `budgets.py` was also run on the official revision B spec, in `design/` and in a `rev-c` folder: both PASS with 3 warnings.

## Changes

"Patch" names the operations by lane and index (mech#3 = `proposals/mech.patch.json` operation 3). "Evidence" is relative to `design/rev-c/`. Every path, with its old and new value, is in `changed_paths.json`.

### Mechanical (proposal MECH.md, evidence `evidence/mech/`)

| # | What (old -> new) | Why | Patch | Evidence | Cost |
|---|---|---|---|---|---|
| C-1 | Keel bolt pattern: front pair (40, +/-25) -> (40, +/-8); rear pair unchanged; `y` 50 -> 16, new `y_rear` 50, note; both plate texts; Wade-side access rule | M1: an 8 mm driver could not reach the front screws (1253 mm3 into each hip servo) | mech#0-6 | MECH.md P1; `check.py` "driver can reach each keel screw ... blocked: none"; `wade_keel.py` / `wade_keel_fix.py` | Hard-limit change (lead approval). The joint relies more on the rear pair and the dowels (not analysed). Wade parts to be re-drilled; four Wade-side changes, tested only on the Wade outline model |
| C-2 | Boost board turned across the hull and moved to (61, 0, 18) | It sat over the new screw columns | mech#7 | MECH.md P1 | Wiring lengths |
| C-3 | H2 axis x 37 -> 34; H2 servo 3 mm aft | M2: head pitch was free only from -20 to +22.5 degrees | mech#8-9 | `margin.py` PASS, H2 free -36..+41; check head sweep 350 of 350 free | About 0.5 mm real gap at the end stops (neck rig must confirm) |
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
| C-23 | Arc rule: yaw 30 deg/s, faster wheel at the cap (0.112 m/s body) | D-4: outer wheel ran 0.24 m/s, 5.8 mm | dyn#18 | `arcs` worst 18.0 mm | Sweeping turns slower |
| C-24 | Turn on the spot 65 -> 50 deg/s; tail swing speed 0.181 -> 0.1395 m/s; tail swing margin 11.6 -> 16.9 mm; tail swing rule text; simulated spin figures | D-5: 65 deg/s on a slippery 7 degree slope slid the tail 28-30 mm past the edge | dyn#33-36, 43 | `spin` 14.8 mm level; slopes 12.9 | Half turn 3.6 s (was 2.8) |
| C-25 | Wheels move only standing (`travel_poses`) | D-6: tall forward 12.7 mm | dyn#16 | `straight` info case | 0.66 s to lower before driving |
| C-26 | Slope mode from 2 degrees (0.12 m/s, 30 deg/s, brake 1.8 m/s2); brake rule text; slope rule text; brake margin 2.38 -> 2.48; brake margin by slope (new); brake basis; step tail lift 4.75 -> 4.95 m/s2 | D-7: margin 1.93 at 7 degrees with the 2.0 brake | dyn#19-20, 23, 39-42 | `brake`; `brakeprobe.py` | Slower on slopes |
| C-27 | Held-slope figures: first failure at friction 0.3 10.0 -> 9.25 deg; basis | D3/P13 | dyn#24-26 (dyn#24 sets 14.0 to 14.0, no change) | `hold` | none |
| C-28 | Knock: approach 10 -> 25 mm; N1 cap 0.48 -> 0.40 N-m for the whole descent; press from measured contact; surface tolerance 10 mm (new); contact-force limit text and simulated forces (held 6.4 -> 7.81 N, impact 6.5 -> 8.14 N, both under 8 / 12) | D5: a surface 10 mm high met at 36.7 N | dyn#27-30, 44-45 | `knock` | 0.6 s longer per knock; N1 must report contact |
| C-29 | Edge margins restated (closest approach, cone, 60 ms): forward 20.1 -> 15.5, depth fault 17.5 -> 12.7, depth rule 25.5 -> 16.2, reversing 10.1 -> 17.5 mm, new rows for arcs, spin and slopes; worst-case basis text; stop distances for 0.15 / 0.18 / slope mode | P11, P18 | dyn#13, 32, 38 | `derive_dyn.py` | Tighter margins than revision B quoted (the method is stricter) |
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
| Limit values | `safety_limits.wheels.speed_m_s`, `speed_floor_confirmed_m_s`, `yaw_rate_deg_s`; `neck_head_keepout.envelope_deg`; `expressive_poses_deg.tuck`; `knock`; `brain_heartbeat.sit_budget_ms` | motion.wheel_speed_fwd_mm_s 200 -> 150; wheel_speed_fwd_confirmed_mm_s 250 -> 180; yaw_rate_dps 65 -> 50; wheel_modes forward/confirmed speeds and yaws the same; safety.env_n1_min_cdeg -4800 -> -4600; env_n1_n2_sum_max_cdeg 11000 -> 10600; poses.tuck_cdeg[0] and pose_tuck -4000 -> -3800; knock_approach_cdeg 400 -> 1000; knock_n1_torque_permille 163 -> 136; reflex worst sit 1283 -> 1248 ms (hips 1083 -> 1048). A decision note still writes "0.48 N-m" by hand (generator bug) |
| `wheel_modes.reverse.yaw_rate_dps` comes out as 50 | `wheels.reverse_rule` | Must be 0: no yaw while reversing |
| New limit fields | `wheels.arc_rule` (30 deg/s, outer wheel at the cap), `wheels.slope_mode` (2.0 / 1.5 deg, 200 / 500 ms, 0.12 m/s, 30 deg/s, 1.8 m/s2, no boost), `wheels.reverse_rule` (200 mm, 3 deg, cleared-by list, back-off 0.02 m/s, bench-gated), `wheels.travel_poses`, `cliff.backoff_max_mm`, `knock.surface_tolerance_mm`, `cliff.expected_floor_distance_mm.side` | MOTION_LIMITS / SAFETY_LIMITS payloads and vectors |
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
| Slope-mode state on R24 with hysteresis (2.0 deg / 200 ms on, 1.5 deg / 500 ms off): cap 0.12 m/s, spin 30 deg/s, brake 1.8 m/s2 on every path, no boost | `wheels.slope_mode`, `wheels.brake_rule` |
| Refuse WHEEL_MOVE and WHEEL_VELOCITY in TALL | `wheels.travel_poses` |
| In slope mode refuse TALL (ERR_POSTURE) and lower a robot that is in TALL to STAND (reconcile lane, C-58) | `wheels.slope_mode.poses_allowed` |
| Knock: torque cap 0.40 N-m from 25 mm above the estimate; N1 contact detection from load or position error; press 3 deg past measured contact | `knock.profile` |
| No-allowance back-off compiled off until the bench gate is recorded | `wheels.reverse_rule.reflex_backoff_without_allowance` |
| Neck envelope N1 -46, N1 + N2 106; tuck N1 -38 | `neck_head_keepout`, `expressive_poses_deg.tuck` |

### Brain (`robot/brain`)

| Change | Spec paths |
|---|---|
| `go` tool: speeds 0.15 / 0.18 m/s, pace halves them; distance -20..100 cm and negative only as "back out the way you came"; refused while seated or tall; arcs at 30 deg/s with the outer wheel at the cap; slope mode | `body_tools[go]`, `wheels.*` |
| Navigation (`body.py` go-to): stand before driving (lower from tall, 0.66 s); split turns from forward moves or keep arcs inside the arc rule; never plan a reverse except as a retrace | `wheels.travel_poses`, `arc_rule`, `reverse_rule` |
| Body state: `cliff_mm` has six entries; names for the side row (for example "edge of the surface to the side") | `sensors` |
| New refusal handling: REVERSE_NOT_RETRACE, ERR_POSTURE for wheels in TALL | `wheels.*` |
| `knock_time_s` from the new profile (25 mm approach, about 0.6 s longer) | `knock` |
| Limits read from limits.json: yaw 50 deg/s, tuck -38 | protocol |

### Persona (`robot/persona`)

| Change | Spec paths |
|---|---|
| Any expression or skill text that drives in the tall pose, backs away freely or turns fast must change: driving is standing only, reverse is a retrace, turns are calmer (50 deg/s, 30 on slopes) | `wheels.*` |
| Tuck pose N1 -38 in `expressions.json` (and the brain's copy) if it is stored there | `expressive_poses_deg.tuck` |
| Knock clip timing (about 0.6 s longer per knock) | `knock` |
| The week-12 desk-edge film is set down at or just short of the edge (open decision 23) | `wheels.reverse_rule` |

## What I did not do

- I ran no CAD, drawing or simulation proofs. Two other engineers do that next on this candidate (APPLY.md steps 2 to 4).
- (Merge lane, later closed by the reconcile lane, C-53 and C-54:) the side outrigger brackets and the fender sight window were not drawn.
- `torque_checks.wheels` (weight 24.57 N and the step table) still uses 2505 g. The mass rose 0.4%; budgets.py passes them within its tolerance. I did not recompute them.
- The power table does not include the two extra cliff sensors. They draw a few milliamps, and the runtime is unchanged by budgets.py (idle 6.23 h against 6.2 stated).
- I did not change `cliff_sensors_x4`'s name (R-18).
- Speaker, microphone spacing, fan and keel-joint stiffness are not checked acoustically, thermally or structurally.
- The production BOM is not re-priced. The 36 mm speaker is not re-quoted.
