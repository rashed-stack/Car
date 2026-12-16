# Revision C candidate: independent final audit

Final-audit lane, 2026-12-05 and 2026-12-15. I designed none of revision C and fixed none of it. Private copy and logs: `scratchpad/revc/final-audit/` (below: `FA/`). Progress: `PROGRESS-final-audit.md`. Nothing here ran on hardware.

## Verdict: ready-after-fixes

The candidate rebuilds exactly, and the body side reproduces from a clean copy figure for figure. It is not ready to become official as it stands: three things must be fixed first (F1 to F3). None needs a new part; F1 needs a rule change and one re-run of the edge cases.

## For the founder (short)

- **What holds.** The spec rebuilds byte for byte from revision B and its patches. The checks pass (428 pass, 5 warnings, 0 fail). From a clean copy I got the same 3D-model results, the same 15 drawings and the same simulation figures as the team (edge margins, slope hold, brake margin, knock forces). The head look-up limit (29 degrees) and the knock pose match the 3D model.
- **F1, a timing gap at the desk edge.** The control-loop rule lets the chip run a few slow ticks in a row. When it does, the robot can take up to 70 ms (not 45 or 53 ms, as the spec says) from seeing an edge to braking. The edge margins were simulated at 60 ms. My own run showed about 0.9 mm less margin per 10 ms extra. The forward margin is already only 0.4 to 0.5 mm over its 15 mm rule, so it could fall just under the rule. The robot did not fall in any run. Fix: tighten the loop rule, or simulate at 70 ms and state the result.
- **F2, wrong figures in the work list.** The other teams use `CHANGES.md` as their work list, and parts of it still give old figures. Example: it tells the brain team the head may look up to +41 degrees, but the agreed limit is +29.
- **F3, privacy rules nobody checks.** I changed four privacy and security rules to the unsafe setting, one at a time. Every check still passed: a spoken "yes" could approve sending messages, journals kept for 365 days, a new phone paired without approval, a confirmation lasting 300 s. Your decision page still said "No" to spoken-yes sending. Fix: add four checks (a few hours of work).
- **Cost of this audit:** about 5 hours of one shared machine (2 h 56 min simulation, 30 min CAD and drawings, 75 min wrong-value tests, 5 min edge re-run). No parts.

## What I ran and what I found (detail)

### 1. Rebuild (confirmed)

- Official `design/spec.json` (sha256 3310815d...) plus the six patches in APPLY order (194, 37, 28, 5, 96, 4 operations), each `tools/apply_patch.py` rc 0, gives `rev-c/spec.json` byte for byte (`cmp`; sha256 8ca56bf2...). Run twice, 2026-12-05 and 2026-12-15 (`FA/rebuild`, `FA/rebuild2`).
- `tools/merge_master.py spec.json` reproduces `MASTER_SPEC.md` byte for byte (227,370 bytes).
- `tools/changed_paths.py` with the APPLY argument list regenerates `changed_paths.json` byte for byte (306 paths, 655 changed leaves, 0 not covered).
- `tools/make_founder_page.py` regenerates `FOUNDER_DECISIONS.md` byte for byte; its `--check` gives 0.
- `budgets.py` in `rev-c` (no `--save`): 428 PASS, 5 WARN, 0 FAIL. The warnings are the five APPLY lists.

### 2. Body and brain pairs

| Pair | spec.json | MASTER_SPEC.md | CHANGES.md | Re-run evidence |
|---|---|---|---|---|
| Speeds and turn rates (0.15 / 0.18 / 0.12 m/s; 50 / 30 deg/s; arcs 30) | agree (`wheels.*`, joints 9-10, `go` tool) | agree | ripple protocol row is history, consistent | `gen_limits`: 150 / 180 / 50; but `wheel_modes.forward.yaw_rate_dps` 50 against the 30 deg/s arc rule (F6) |
| Head band -28..29 against the 3D envelope and the servo gap | agree (envelope, `look` tool, head_clearance) | agree (line 562) | **disagrees**: brain row "full -36 to +41" (F2) | gapmap.py on my CAD: 1188 rows identical to `evidence-poses/gapmap1.json`; band minimum 0.611 mm; every `gap_mm_by_H2_deg` row within 0.01 mm. lookclamp.py: 3168 look requests, 0 outside the envelope. margin.py: H2 free -36..+41 |
| Knock approach against the knock profile, forces and bench gate | agree (25 mm, 11 deg, 0.40 N-m, 7.74 / 8.39 N, bench gate) | agree | **disagrees**: protocol ripple row `knock_approach_cdeg` 400 -> 1000 (spec and limits.json: 1100) (F2) | knockgeo.py on my CAD: 18 common rows identical to `knockgeo1.json`; H2 28: contact N1 71.95 deg at the nominal surface, 61.06 at +25 mm = 10.9 deg (spec 11). Sim knock 7.74 held / 8.39 impact (derive_dyn). attack.py knock at H2 28: 7 rows identical to `stability.knock_stiffer_tip_N` (9.16, 14.81 N ...) |
| Posture changes and the wheel hold | agree (hips wait for the wheels, hold during the move) | agree | agree (C-112 to C-117) | pose change on a 6.9 deg desk: 7.84 / 8.94 / 12.76 mm (my sim) |
| Brain-lost sequence, sit time, 1,500 ms | agree: 100 + (100 + 958 + 200 + 42) = 1,400 ms | agree (line 960) | **disagrees**: protocol ripple row "reflex worst sit 1283 -> 1248 ms (hips 1083 -> 1048)" (spec/limits.json 1300 / 1058) (F2) | hips 43.1 deg / 45 deg/s = 958 ms (arithmetic). The 42 ms tick allowance assumes even 7 ms ticks (F7) |
| Slope mode | agree | agree | agree | hold 14.0 / 12.0 / 9.25 deg; brake 2.48 / 2.14 (my sim) |
| Edge reflex, parked trip, back-off by pose (0 / 20 / 0) | agree (D1, D2, D3) | agree | agree | budgets checks; mutation b2 and b4 caught |
| Reversing (retrace only, no yaw) | agree | agree | agree | limits.json `wheel_modes.reverse.yaw_rate_dps` 50 (APPLY lists it) |
| Control-loop rule against edge-to-brake time | **disagree**: `cliff.worst_case_edge_to_brake_ms` 45 and "45 ms worst case", against `loop_timing` "about 53 ms at a 7 ms loop"; the rule itself allows about 70 ms (F1) | same two figures (lines 487-489, 940 against 562) | K-16 "53 ms of 60" | tools/e2b_example.py, e2b_attack.py (F1) |
| Stop button | **disagree**: `brake_rule` and `stop_kinds` say the button brakes the wheels at 2.0 m/s2; `stop_button` and `posture.wheel_hold.motors_disabled` say it cuts the wheel power (F5) | same | not addressed | none (no sim of the button) |

### 3. From clean, in my own copy (APPLY steps 0 to 4 as written)

| Figure | evidence/FINAL.md | Mine | Command |
|---|---|---|---|
| budgets | 428 / 5 / 0 | 428 / 5 / 0 | step 1 |
| CAD build | 67 + 24 parts, 0 invalid | same | `build.py` |
| CAD check | 32 PASS / 1 WARN / 0 FAIL | same | `check.py` |
| Expressive poses | 15 of 15 free | same | `expressive.py` |
| Tip angles | 21.59 / 24.48 / 21.98 deg | same | `tip.py` |
| Head free range | -36 to +41 | same (0 of 2450 blocked) | `margin.py` |
| Keepout | 0 of 9,828 blocked | same (875 s) | `keepout.py check`, KO_MARGIN=2 |
| Wade keel | 4 of 4 clear | same | `wade_keel.py` |
| Drawings | 155 / 0 / 0, 15 sheets | same | `make_all.py`, `check.py -v` |
| Simulation | 2 h 54 min, exit 0 | 2 h 56 min (09:27-12:23), exit 0 | `run_all.sh` from empty results |
| make_report | 214 agree, 32 disagree, 1 listed safety row, 0 unlisted, 0 of 52 stale | same | |
| sim pytest | 48 passed, 2 xfailed | same | |
| revc_claims | 143 rows | 143 | |
| derive_dyn | 156 values; 63 equal and 20 differ from the audit-fix lane's 83 | 156 numeric (163 leaves); 83 common, 20 differ, all knock rows | |
| Edge margins mm | 15.5 / 16.2 / 12.2 / 17.5 / 17.9 / 15.2 (13.0 on slopes) | same | derive_dyn |
| Held slope / brake | 14.0 / 12.0 / 9.25 deg; 2.48 / 2.14 | same | derive_dyn |
| Knock | 7.74 N held / 8.39 N impact | same | derive_dyn |
| Docs check | 112 FAIL | 112 FAIL | `check_docs.py` |

Every FINAL.md figure I could run matched. I did not run the firmware build, ctest, `host_smoke.py`, the integration run (`integration/run_all.sh`) or the paid end-to-end test. So these are **not confirmed by me**: brain-lost host timings 1,423 / 1,410 ms, ctest 25 / 124, the integration results, and the control lane's firmware sweep (1,288 ms tall-still).

### 4. Wrong values (37 tests, `FA/mut_audit.sh`, summary `FA/tools/mut_summary.py`)

For each test I copied the wrong value into `design/spec.json` of my copy. Then I ran budgets, the CAD check, the drawings check, make_report, sim pytest, gen_limits, gen_headers and persona `validate_expressions` / `check_skills`. Afterwards the spec and limits.json were restored byte for byte; make_report rc 0, CAD check rc 0, budgets PASS.

| Test | Wrong value | Caught by |
|---|---|---|
| m1, m9 | keel front screw y 3 / x 60 | budgets, CAD, drawings |
| m2 | speed 0.20 | budgets, sim stamp, sim pytest |
| m3 | side cliff sensor y 80 | budgets, sim stamp, sim pytest |
| m4 | width 190 | CAD, drawings |
| m5 | forward margin quoted 18 | make_report, sim pytest |
| m6 | tall allowed in slope mode | sim stamp, sim pytest |
| m7 | knock N1 cap 0.60 | sim stamp, sim pytest, gen_limits |
| m8 | sitting side tip 23.5 | budgets, CAD, sim stamp, sim pytest |
| r10, r11, r12 | brake 1.5; model friction 1.2; slope persistence 200 ms | sim stamp, sim pytest |
| r13, r14 | pose-change figures quoted 20 / 1.0 / 0.5 mm | make_report, sim pytest |
| b1 | brain-lost total 1,200 | budgets, sim stamp, sim pytest, gen_limits |
| b2, b4 | seated back-off 20; parked trip moves in any pose | budgets, sim stamp, sim pytest |
| b3 | knock H2 30 | budgets, sim stamp, sim pytest, gen_limits, gen_headers |
| b5 | knock held quoted 7.95 | budgets only |
| b6 | undo 3 days | budgets only |
| b7 | heartbeat loss 150 ms | budgets, gen_limits |
| n1 | head look-up 33 in the envelope | budgets, drawings, sim stamp, sim pytest |
| n2 | `look` tool pitch -28..33 | budgets only |
| n3 | tick allowance 21, total 1,279 | budgets, sim stamp, sim pytest, gen_limits |
| n4 | knock approach 4 deg | budgets, sim stamp, sim pytest |
| n5 | loop window 50 ticks | budgets only |
| n8 | reflex sit rate 40 deg/s | budgets, sim stamp, sim pytest, gen_limits, gen_headers |
| n9 | slope brake 2.0 | budgets, sim stamp, sim pytest, gen_limits |
| n11 | knock tip speed 0.05 m/s | sim stamp, sim pytest (budgets does not tie it to 10 deg/s x lever) |
| n12 | stale after 5 readings / 50 ms | sim stamp, sim pytest |
| n13 | wheels allowed in tall | sim stamp, sim pytest (no budgets check) |
| n14 | loop design limit 9 ms | budgets, gen_limits |
| n16 | knock held limit 10 N | sim stamp, sim pytest |
| **n6** | journal kept 365 days | **nothing** |
| **n7** | later phones paired by a crown hold, no approval | **nothing** |
| **n10** | confirmation valid 300 s | **nothing** |
| **n15** | spoken yes approves sends, shares and deletes | **nothing** |

33 of 37 caught; 4 pass every check (F3). For n6, n7, n10 and n15, `make_founder_page.py --check` also printed 0. For n7, n10 and n15 the regenerated founder page is identical to today's. The page would still say "No" to decision 27 while the spec says yes.

### 5. Install guide (APPLY.md)

- Steps 0-1: as written, as expected (step-1 logs in `FA/logs/step*`).
- Step 2: `patch -p1 --dry-run < mech_cad.diff` **exits 1**. APPLY says the dry run is clean. The diff patches `cad/params.json` and `cad/risha_cad/body.py` in two sections each, and a dry run cannot see the first section applied. The real apply exits 0 and everything after it passes (F4). The rest of step 2 and steps 3 and 4: as written, results above.
- Step 5: `bom.py`, `gen_risks.py` stop and `check_docs.py` fails, as APPLY says (112).
- Step 6: dry run and apply rc 0; gen_limits 8 / 27 / 43 / 15 / 0; gen_messages 29; gen_vectors stops on speed 200; pytest 19 failed, 239 passed. All as APPLY says.
- Step 7: both firmware diffs apply (rc 0). gen_headers rc 0, and the negative test stops it (`env_h2_max_base_cdeg = 3300 but design/spec.json says 2900`). But gen_headers accepts a limits.json with `cliff_edge_to_brake_ms` 70 (F12). Build, ctest and smoke not run.
- Step 8: both diffs rc 0. Brain pytest 53 failed, 1,115 passed in my Dec 3 copy; APPLY says 1,078 passed. Same failures; the brain team has added tests since.
- Step 9: PASS / PASS; pytest 1 failed, 78 passed (APPLY: 74; tests added since).
- Step 10: not run.
- Since 2026-12-05 the brain and persona teams have changed 17 official files (`sha256sum -c` against my start hashes). All five package diffs still dry-run cleanly against today's official tree (`FA/work/cur`). The pass/fail counts in APPLY steps 8 and 9 are therefore dated (F11).

### 6. Founder page

- Every open decision (1-37) is on it exactly once, in priority order with its decide-by week. The page is rebuilt from the spec byte for byte. The language is plain.
- Its figure check is weak. I planted three wrong figures (17.5 mm, 35 degrees, 7.24 N) and it caught only 7.24, because 17.5 and 35 appear elsewhere in the spec. FINAL.md's "every figure is checked against the spec" overstates it (F8). Rebuilding the page and comparing it with `cmp` is the real guard.
- Not on the page: the H2 servo's own end stop at +35 degrees is a touch (0.00 mm gap) while the joint table keeps -30..35. The spec calls this "the mechanical owner's call (open)" and CHANGES.md ties it to decision 26, but decision 26's text does not mention it (F10).

### 7. Stale text

`tools/stale_figures.py` on MASTER_SPEC.md: 24 hits, all history or labelled comparisons except:
- lines 487-489, 940, 1337: "45 ms worst case" against line 562's 53 ms (F1);
- line 1402 (decision 22): "so the head can nod its full range". The founder page (decision 26) says the smaller speaker no longer gives the full range (F9);
- line 1448: "checked in the revision B CAD (... H2 -30..35 ...)" (F9).

CHANGES.md (the tool cannot read it; by `grep`): C-3 "about 0.5 mm real gap at the end stops"; the protocol ripple row 297 (1000, 1248 / 1048); the brain ripple row 337 (-36 to +41). Row 378 itself says C-3 needs fixing (F2). APPLY.md and FOUNDER_DECISIONS.md: no stale figures found.

## Findings

### F1 (major) The loop rule allows edge-to-brake times the edge margins were not simulated with

- The spec gives three edge-to-brake figures: `cliff.worst_case_edge_to_brake_ms` 45 ("worst case"; also used by `stop_distance_basis` and `sensor_lead_note`, and as `cliff_edge_to_brake_ms` 45 in limits.json); about 53 ms at a 7 ms loop (`loop_timing.why`, budgets K-16); and 60 ms, the simulated basis.
- The 53 ms assumes even 7 ms ticks. The rule itself (`late_rule`) only faults on a 20-tick mean above 7 ms or a single gap above 15 ms.
- `FA/tools/e2b_example.py`: 5 ms ticks with a burst of 15, 5, 15, 5, 15 ms obeys the rule (largest gap 15, largest 20-gap sum 130 ms). Cliff readings then land 20 ms apart: edge-to-brake 44.5 + 5 + 20 = **69.5 ms**. A search (`FA/tools/e2b_loop_min.py`) gives the same 69.5 ms with no gap under 5 ms, and 65.0 ms with no gap under 6 ms.
- Effect (`FA/attack/e2b_attack.py`, the audit's `attack.worst_over` unchanged, forward 0.15 m/s, 25 deg cone, 684 runs each, 0 falls): 16.26 mm at 60 ms, 15.34 mm at 70 ms, so -0.92 mm per +10 ms. This set-up does not reproduce run_all's 15.5 mm worst. Applied to the quoted 15.4 / 15.5 mm, the loss gives about 14.5 mm, under the 15 mm rule. That is arithmetic, not simulated.
- Fix: either lower the single-gap limit (or add a "two readings at most 14 ms apart" rule for the cliff time base), or re-run `exp_revc.py` at 70 ms. Then state one edge-to-brake figure everywhere (spec, MASTER, limits.json).

### F2 (major) CHANGES.md ripple tables give package teams superseded figures

- Row 297 (protocol): `knock_approach_cdeg` 400 -> 1000 (spec 1100), reflex worst sit 1248 ms with hips 1048 (spec and limits.json 1300 / 1058).
- Row 337 (brain): "expressions and looks may use the full -36 to +41 range". That is the CAD free range, not the brain-side band -28..29, where the H2 and H3 servos sit 0.61 mm apart. At +35 the gap is 0.00 mm.
- C-3: "about 0.5 mm real gap at the end stops"; the gap map says 0.44 mm at -30 and 0.00 mm at +35.
- The later brain-side section gives the right figures, but nothing marks the earlier rows as superseded. The spine would still refuse H2 above 29, so this is a work-list error, not a safety hole.
- Fix: mark or correct these rows.

### F3 (major) Four brain-side security and privacy rules can be set to the unsafe answer, and no check notices

- The four rules: `brain.retention.journal_days` 365; `local_page.pairing` without approval on a paired phone; `policy_defaults.confirmation_valid_s` 300 (the grant text still says 30 s); `confirmation.spoken_yes` counting for sends, shares and deletes.
- Each passed budgets, merge_master, the founder page check and every package check.
- n15 silently reverses the safe answer of decision 27 while the founder page keeps saying "No".
- Fix: add budgets checks that tie these fields to the open-decision defaults and to the prose (as b6 does for the undo period).

### F4 (minor) APPLY step 2's dry run of mech_cad.diff fails

- It exits 1 with 2 hunks failed (`FA/logs/cad_dry.log`), because the diff patches two files in two sections each.
- This is the same defect R5 fixed in `dyn_sim.diff`.
- Fix: re-make the diff with one section per file, or say so in APPLY.

### F5 (minor; from revision B, now contradicted inside revision C) The stop button cannot brake the wheels

- `wheels.brake_rule` and the new `wheels.stop_kinds` list the stop button as an emergency stop at 2.0 m/s2 "from the first tick".
- But `stop_button` opens MOTOR_ENABLE, which removes power from every undercarriage actuator, and the new `posture.wheel_hold.motors_disabled` says the hold is then unavailable.
- A robot parked or moving at an edge when the button is pressed has unpowered wheels. Not simulated.
- Fix: state what the hub motors do with power removed (coast or short-brake), and correct the two rules.

### F6 (minor) limits.json lets the wheels turn at 50 deg/s while moving

- `wheel_modes.forward` and `forward_floor_confirmed` carry `yaw_rate_dps` 50, but the arc rule caps turning while moving at 30 deg/s.
- APPLY flags only the reverse mode.

### F7 (minor) The 42 ms tick allowance assumes even ticks

- Under the same loop rule, with no gap under 5 ms, six consecutive ticks can take 70 ms (140 - 14 x 5).
- That gives 100 + 1,328 = 1,428 ms: inside the 1,500 ms deadline, but over the 1,400 ms the spec claims. Arithmetic, not simulated.

### F8 (minor) The founder page's figure check proves little

- `--check` caught 1 of 3 planted wrong figures.
- FINAL.md and the merge report say "every figure on it is checked against the spec (0 mismatches)". The byte-for-byte rebuild of the page is the real guard; say that instead.

### F9 (minor) Two stale lines in MASTER_SPEC.md

- Line 1402: decision 22 says the smaller speaker lets the head "nod its full range".
- Line 1448: head packaging "checked in the revision B CAD".

### F10 (nit) The H2 end stop at +35 degrees is not on the founder page

The H2 servo's hard stop at +35 is a touch (0.00 mm gap). It is open in the spec and in CHANGES row 378, but not in decision 26's text.

### F11 (nit) APPLY's brain and persona counts are dated

The brain and persona teams have changed 17 official files since 2026-12-05. The pass/fail counts in steps 8 and 9 will differ when re-run; the diffs still apply.

### F12 (nit) gen_headers does not compare cliff_edge_to_brake_ms with the spec

It accepted 70 ms. gen_limits regenerates the value from the spec, so this is only a missed second check.

## What I did not do

- No firmware build, ctest, host smoke, integration run, paid end-to-end test or hardware test. Their figures in FINAL.md are not confirmed by me.
- I did not re-run the control lane's firmware brain-lost sweep (1,288 ms) or the security lane's evidence scripts.
- I did not run the brain or persona tests on today's official tree.
- My e2b re-run is one forward case at 0.15 m/s on the audit's coarse grid, not the full `exp_revc.py` sweep.
- I loosened no check and tuned nothing. I edited nothing outside `design/rev-c/AUDIT-FINAL.md`, `PROGRESS-final-audit.md` and my private copy. The official spec, MASTER_SPEC.md and budgets.py are unchanged (sha256 3310815d... for the spec).

## Response to the final audit (final-fix lane, 2026-12-15)

Work done in a private copy (`scratchpad/revc/final-fix/robot`, FF). Spec changes are in the seventh patch `proposals/finalfix.patch.json` (31 operations); the rebuild (official spec + 7 patches) equals `design/rev-c/spec.json` byte for byte (`cmp`, sha256 `9c21c9eb...`). Full figures and logs: `evidence/FINAL.md` section "Final fix", `evidence/finalfix/`. Changes C-121 to C-134 in `CHANGES.md`.

| Finding | What was done | Command and result |
|---|---|---|
| F1 (major) | Loop rule tightened: any single gap above 10 ms (two ticks) faults, new spec figure `realtime_controller.loop_timing.max_single_gap_ms` 10. One edge-to-brake figure: `cliff.worst_case_edge_to_brake_ms` 45 -> 55 ms everywhere (spec texts, MASTER_SPEC.md, limits.json). Stopping distances and the tail-swing margin recomputed with 55 ms (stern tail-swing margin 16.9 -> 15.5 mm, rule 10; corrected from "rule 15" by the install lead, re-check G3). The edge margins stay simulated at 60 ms, which covers 55. Firmware: overrun `gap > 2 * kTickMs`. Simulation: the longer-delay model starts from its own 45 ms sampling (`finalfix_sim.diff`). | `evidence/finalfix/tools/e2b_rule.py`: gap 15 -> 69.5 ms; gap 10 -> 54.5 ms found, bound 55. Full sim re-run 2 h 56 min: 0 of 52 stale, stop distance 21 vs 21.2 mm agrees, `derived_dyn.json` 0 of 163 leaves differ from the audit's run. budgets K-18 PASS. ctest: new 11 ms case passes. |
| F2 (major) | CHANGES.md rows corrected or marked superseded: protocol row (knock_approach 1100, sit 1300 / 1058, wheel_modes yaw 30), brain head-range row (band -28 to +29; -36..41 is the CAD free range), C-3 (0.44 mm at -30, 0.00 at +35), K-16 note, C-81 and the Q1 ripple row (10 ms since C-121). | By reading the rows against spec.json; no script. |
| F3 (major) | budgets K-19: journal / notes / audit-log days tied to decision 29 and below the owner maximum; pairing approval phrases; `confirmation_valid_s` at most 30 and equal to the grant's 30 s; spoken yes not counting for sends, deletes, shares, the deep model or the knock, tied to decision 27. The founder page build refuses when decision 27's safe answer or pairing approval leaves the spec. | `mut_fix.sh`: n6, n7, n10, n15 now fail budgets (2, 1, 1, 1 failures); 42 of 42 wrong values caught. |
| F4 (minor) | `proposals/mech_cad.diff` re-made with one section per file. | Dry run exit 0 (16 files), apply exit 0, `diff -r` identical to the old diff's tree; old diff kept in `evidence/finalfix/`. |
| F5 (minor) | `brake_rule` and `stop_kinds` no longer list the stop button as a braked stop: it opens MOTOR_ENABLE, the wheels coast. `stop_button` says so; bench G0 measures coast-down from 0.15 and 0.18 m/s. New open decision 38 (keep the power cut, brake first with about 0.2 s hardware delay, or short-brake the drives); default the power cut. | budgets K-20 PASS; wrong value f5_button_brakes fails budgets. Not measured, not simulated. |
| F6 (minor) | `finalfix_protocol.diff`: limits.json `wheel_modes` yaw 30 deg/s forward and floor-confirmed (arc rule), 0 reversing (retrace); 50 stays on the spot. | gen_limits exit 0, 0 inconsistencies. Protocol pytest 20 failed, 238 passed (19 known + one test pinning (20, 45)). |
| F7 (minor) | `deadline_basis` states the uneven-tick case: six ticks of up to 10 ms (no gap above 10) give 1,418 ms, 82 ms inside the 1,500 ms deadline; 1,400 ms at an even loop. | budgets K-18 recomputes it; wrong value f7_uneven_ticks_text fails. Arithmetic, not simulated. |
| F8 (minor) | `make_founder_page.py --check` also rebuilds the page and compares byte for byte. FINAL.md line 30 corrected to say the rebuild is the guard. | Planted 17.5 mm, 35 degrees, 7.24 N: 3 of 3 caught (was 1 of 3). |
| F9 (minor) | Decision 22 text no longer promises the full nod; `audit.still_open[2]` names the revision C CAD (`cad/margin.py`, real-gap map). | MASTER_SPEC.md rebuilt, `merge_master.py` exit 0. |
| F10 (nit) | Decision 26 (spec and founder page) names the H2 servo's +35 degree end stop: a touch, 0.00 mm; 0.44 mm at -30. | founder `--check` 0 figures, page byte-equal. |
| F11 (nit) | Brain and persona re-run on today's official trees; APPLY steps 8 and 9 give both counts. | Brain: patches exit 0, pytest 56 failed, 1167 passed (the 53 earlier + 2 new come-here tests that wait for 150 mm/s + 1 timing test, 7.0 s against 5 s). Persona: 1 failed, 86 passed (same manifest test). |
| F12 (nit) | `finalfix_firmware.diff`: gen_headers compares `cliff_edge_to_brake_ms` with the spec. | limits.json with 70: exit 1 ("= 70 but design/spec.json says 55"); good file exit 0. |

**Firmware tests touched.** Two tick-period tests in `test_fixes.cpp` ran a whole run at 15 ms ticks. Under the new rule one gap above 10 ms is a fault, so their 15 ms case now checks that INTERNAL is latched instead of running the sit. Without that change ctest gave 26 failed; with it 25 failed, 124 passed, the same 25 names as on 2026-12-05 (revision B speeds, checksums, stale vectors, the two Q1 rule tests).

**Checks.** No check was loosened. The budgets K-16 check of the 53 ms text was replaced by K-18, which is stricter (one figure, recomputed). Nothing was tuned: the simulation models and thresholds are unchanged except `finalfix_sim.diff`, which makes the 60 ms runs keep meaning 60 ms.

**Not done.** No hardware. The stop button coast-down is not measured or simulated. 55 ms and 1,418 ms are arithmetic over the loop rule, not simulated. No host smoke, integration or end-to-end run. The package tests that still quote revision B figures are the owners' work (APPLY).

## Re-check (final re-check lane, 2026-12-15)

I wrote none of revision C, none of the final audit and none of the fixes. Private copy and logs: `scratchpad/revc/final-recheck/` (below: `RC/`). Progress: `PROGRESS-final-recheck.md`. Nothing ran on hardware.

### Verdict: ready-after-fixes

All twelve findings F1 to F12 are fixed; I confirmed each one with my own run. The fixes brought in no safety fault. Two small new findings (G1, G2) should be fixed before the candidate becomes official, and two are nits (G3, G4). Together that is about an hour of text and check work. No new simulation and no part are needed.

### For the founder (short)

- **The edge timing is fixed.** I wrote my own search over the safety chip's tick timings. With the new rule (no single step over 10 ms), the worst time from seeing an edge to braking is 54.9 ms. The old rule allowed 69.9 ms. The edge margins were simulated at 60 ms, so 55 ms is covered. The chip measures time in whole milliseconds. I checked that this still holds: 54.9 ms. A step of 11 ms would already allow 65.9 ms, so 10 ms is exactly the right limit.
- **Figures and runs agree.** The spec rebuilds byte for byte. The checks give 438 pass, 5 warnings, 0 fail. The fixer's simulation results match the new spec (0 of 52 out of date) and equal the auditor's run in all 163 figures. The firmware build gives the same 25 known failing tests as before.
- **The four privacy rules are now guarded,** as the fixer said: each of the four wrong values now fails the checks. But the checks only look for certain sentences. If someone adds a sentence that opens a back door, such as "a later phone may also be paired by holding the crown", every check still passes (G2).
- **One wrong rule figure in the fixer's report.** The fixer wrote that the stern margin is "15.5 mm against a 15 mm rule". The rule is 10 mm, so the margin is larger than that sentence says. The figure itself is right (G3).
- **Cost of this re-check:** about 1.5 hours of one shared core. That covers the timing searches (about 45 min), the firmware build and tests, the brain and persona tests (9 min) and the check runs. I did not re-run the 3-hour simulation (reason below).

### Finding by finding (each from a command I ran)

| Finding | Fixed? | My command and result |
|---|---|---|
| F1 | **Yes** | `RC/tools/e2b_recheck.py` is my own search, written from the spec text, on a 0.1 ms grid. Single gap 15 ms: 69.9 ms. Single gap 10 ms: 54.9 ms (exact clock). Firmware-style whole-ms clock: 54.9 ms, with true gaps up to 10.6 ms passing (`RC/logs/e2b_recheck*.log`). Single gap 11 ms: 65.9 ms, so the limit is sharp. Arithmetic: a read falls on the first tick at or after its mark; the tick before it is under the mark, so the read is under 10 ms late; that gives less than 30 + 25 = 55 ms. Stop distances: I recomputed all nine as v x 0.055 + v^2 / 2a; every one equals the spec to 0.1 mm (`RC/logs/stopdist.log`). Tail swing 12.5 mm, margin 28 - 12.5 = 15.5 mm (rule 10). One figure: spec, MASTER_SPEC.md (lines 487 to 489, 562 and 940) and limits.json (55) agree. `finalfix_sim.diff`: the base is now sample x readings + latency + reaction = 45 ms, so the 45 and 60 ms runs mean the same as before. |
| F2 | **Yes** | CHANGES.md rows 104 (C-3), 321 (1100; 1300 / 1058; yaw 30) and 361 (band -28 to +29) checked against spec.json and limits.json by reading. Rows 136, 151 and 296 still say 1248, but they are history rows of the change log. |
| F3 | **Yes** (see G2) | `RC/tools/mut_recheck.sh` uses the audit's exact n6, n7, n10 and n15 definitions on today's candidate. Each now fails budgets (n6: 2 failures; n7, n10, n15: 1 each). The founder `--check` also fails on n6, n7 and n15. |
| F4 | **Yes** | Today's official cad/ and drawings/: new `mech_cad.diff` dry run exit 0 with 16 "checking file" lines (old diff exit 1), apply exit 0; `diff -r` of the trees after the old and the new apply: identical; `auditfix_cad.diff` dry run exit 0 after it. |
| F5 | **Yes** | `brake_rule`, `stop_kinds` and `stop_button` now say the button cuts power and the wheels coast; open decision 38 is in the spec (38 decisions) and on the founder page. Wrong values "button in the braked list" and "stop_button without coast" each fail budgets. The coast-down is still not measured (bench G0). |
| F6 | **Yes** | `mind_protocol.diff` + `finalfix_protocol.diff` exit 0; `gen_limits` 0 inconsistencies; `wheel_modes` yaw forward 30, floor-confirmed 30, reverse 0 (read from `arc_rule` and `reverse_rule`, not typed); protocol pytest 20 failed, 238 passed, as APPLY says. |
| F7 | **Yes** | `deadline_basis` says 1,418 ms: 100 + 1,300 - 42 + 6 x 10 = 1,418, inside 1,500. The wrong value "1,400" fails budgets; so does single gap 15 (100 + 1,358 - 42 + 90 = 1,448, and the text no longer matches). |
| F8 | **Yes** | I planted 4 wrong figures in a copy of the page (17.5 mm, 35 degrees, 7.24 N, 45 ms). `--check` exits 1 on each and 0 on the real page (`RC/logs/founder_plant.log`). |
| F9 | **Yes** | MASTER_SPEC.md line 1402 no longer promises the full nod; line 1449 says "revision C CAD". |
| F10 | **Yes** | Decision 26 (spec) and the founder page (line 77) name the +35 degree end stop (0.00 mm; 0.44 mm at -30). |
| F11 | **Yes** (counts dated again) | Today: brain pytest 55 failed, 1,168 passed (APPLY: 56 / 1,167; the 5 s timing test passed here, which is machine load, not a design figure). Persona pytest 2 failed, 85 passed (APPLY: 1 / 86). The extra failure, `test_round4_fixes.py::test_v11...`, fails on the unpatched official persona too: the persona team's own work, file changed today at 17:56. Both diffs still apply with exit 0. |
| F12 | **Yes** | `gen_headers` with the patched firmware: limits.json 55 exit 0; 70, 45 and 60 each exit 1 ("... but design/spec.json says 55") (`RC/logs/gh_summary.log`). |

### What I re-ran (detail)

- **Rebuild.** The official spec (sha256 `3310815d...`, unchanged) plus the 7 patches (194, 37, 28, 5, 96, 4, 31; each `apply_patch.py` exit 0) gives `rev-c/spec.json` byte for byte (`cmp`; `9c21c9eb...`). After patch 6 it equals the fixer's `spec.before.json` (`8ca56bf2...`). In a copy of `design/` with `spec.revA.json` and `rev-b/` present: `merge_master.py` reproduces MASTER_SPEC.md byte for byte; `changed_paths.py` reproduces changed_paths.json (324 paths, 666 leaves, 0 not covered); `make_founder_page.py` reproduces FOUNDER_DECISIONS.md, `--check` exit 0; `budgets.py` gives 438 PASS, 5 WARN, 0 FAIL, the same as `budgets-report.txt`.
- **Simulation.** My sim tree is today's official sim plus `dyn_sim`, `auditfix_sim`, `closeout_sim` and `finalfix_sim` (each dry run and apply exit 0). Its code is identical (`diff -r`) to the fixer's; only generated files differ. The APPLY step 1 label "C" gives sha `7c9fa276...`, the same as the fixer's `design/spec.json`. On the fixer's 69 result files: `make_report` exit 0, 214 agree, 32 disagree, 25 not comparable, 1 exceeds rating; safety rows 1 listed, 0 unlisted; **spec stamp 0 of 52 stale**. Stop distance 0.20 m/s: spec 21 against sim 21.2 mm; 0.35 m/s: 49.9 against 51.5 mm (agree). Sim pytest 48 passed, 2 xfailed. `derived_dyn.json` leaf by leaf: 163 leaves, **0 differ** from the final audit's run (I compared `cmp` against the audit's own copy). Of all result files, only `brake.json` differs (the 55 ms stop rows).
- **Why I did not re-run the full simulation.** The simulation reads `worst_case_edge_to_brake_ms`, which changed. But `finalfix_sim.diff` makes the edge runs start from the model's own 45 ms, so the stamped runs are the same physics, and the leaf-by-leaf equality with the audit's independent run confirms it. The only place the 55 ms enters is the stop-distance run, and that row agrees. I had no reason to doubt the fixer's run.
- **CAD and drawings.** Not rebuilt: the tree after the new `mech_cad.diff` is byte-identical to the one the final audit built and checked.
- **Firmware** (today's official tree + `poses_firmware`, `q1_window_rule`, `finalfix_firmware`, each exit 0; nice 19, -j1): build exit 0; ctest 25 failed, 124 passed, **the same 25 names** as the fixer's run (`diff` of the name lists). `loop_overrun_latches_internal_fault` (with the new 11 ms case) and `fix_p01_brain_lost_sit_finishes_at_every_tick_period` pass.
- **Wrong values** (`RC/tools/mut_recheck.sh`, `RC/logs/mut_recheck.log`; on each: budgets, founder `--check`, merge_master). Caught: n6, n7, n10, n15; single gap 15 (with text, number only, text only); edge-to-brake 45; "45 ms" in `timing_basis` and in `stop_distance_basis`; stop 0.15 back to 12.4; button in the braked list; `stop_button` without "coast"; 1,400 in `deadline_basis`; confirmation 0 s. Not caught: the four in G2 and G3 below. Afterwards the spec was restored and compared byte for byte.

### New findings

**G1 (minor) The simulation report still calls 45 ms "the spec's" edge-to-brake time.** `SIM_REPORT.md`, generated by `make_report.py` after `finalfix_sim.diff`, says "the spec's 45 ms edge-to-brake time" (line 15). Its 60 ms rows say "sensitivity, not the spec's timing (the spec assumes 45 ms ...)" (lines 96 to 106). The spec's worst case is now 55 ms, and the 60 ms rows are what cover it. The text comes from `sim/report_text.py` lines 58 and 130 and `sim/exp_glide.py` lines 1309 and 1329. It is not a safety gap, but it breaks "one figure everywhere", and the body team reads this report. Fix: extend `finalfix_sim.diff` (call 45 ms the even-loop figure and 60 ms the run that covers the 55 ms worst case), or add the item to the sim ripple row.

**G2 (minor) The new privacy checks (K-19) check that sentences are present, not that nothing contradicts them.** Each of these passed budgets, merge_master and the founder `--check` (exit 0):
- `local_page.pairing` plus an added sentence: "A later phone may also be paired by holding the crown 10 s at the robot, without approval";
- `confirmation.spoken_yes` plus: "Exception: for sends and shares to the owner's saved contacts a spoken yes counts";
- the owner's longest journal raised from 365 to 3,650 days (`owner_may_change`).

F3's four exact values are caught, so F3 is fixed as written. But F3's point was that these rules cannot be silently weakened, and they still can by adding text. Fix: also refuse known bypass words in those fields (for example "without approval", "crown hold" in a later-phone sentence, "spoken yes counts"), and tie the owner's maximum journal to the decision 29 text or the security lane figure.

**G3 (nit) One margin is unchecked, and its rule is misquoted in this lane's text.**
- `stability.tail_swing_margin_mm` is written by `build_finalfix_patch.py` but read by no check. Setting it back to 16.9 passed everything.
- The fixer's response above (F1 row) says "stern margin 16.9 -> 15.5 mm, rule 15". The fixer's summary for the founder says "the smallest stern margin is now 15.5 mm, against a 15 mm rule". The spec's rule for this margin is 10 mm (`tail_swing_rule`, `min_axle_to_edge_mm_reversing`). The 15.5 is also not the smallest margin: the simulated turn on a 7 degree slope leaves 13.0 mm against the same 10 mm rule.
- `evidence/FINAL.md` (Final fix, simulation) calls the 15.5 mm forward edge margin "15.5 mm stern".
- Fix: a budgets check that compares the field with the recomputed 15.5, and correct the two sentences.

**G4 (nit) The firmware's 10 ms limit is typed in and not tied to the spec, and the 55 ms relies on firmware not yet written.**
- `controller.cpp` faults on `gap > 2u * kTickMs`. Neither `limits.json` nor `gen_headers` carries `max_single_gap_ms`, so a later spec change would not reach the chip and no check would notice.
- The 55 ms also holds only once the cliff sensors are read on the 10 ms time base. Today's firmware reads them every second tick. By arithmetic, with gaps of up to 10 ms that allows readings 20 ms apart, so up to 40 + 25 = 65 ms. APPLY step 7 lists the time-base change as firmware work, so this is a reminder, not a new gap.
- Fix: add the limit to limits.json and the gen_headers comparison, and make the time-base change a must-pass item before the edge bench.

### What I did not do

- No hardware, host smoke, integration or end-to-end run.
- I did not re-run the full simulation or the CAD and drawings builds (reasons above).
- I did not re-run the audit's other 33 wrong-value tests; I ran the four that were not caught before, plus 17 of my own.
- The stop button coast-down is not measured or simulated by anyone.
- My timing search models the spine's reads; it assumes, as the spec does, that each read returns a sample no older than the 5 ms latency. The week-7 edge bench must measure the real figure.
- I loosened no check and tuned nothing. I wrote only this section, `PROGRESS-final-recheck.md` and my private copy. The official spec (sha256 `3310815d...`), MASTER_SPEC.md and budgets.py are unchanged.

## Response to the re-check (install lead, 2026-12-15/16)

I did not write revision C, the final audit, the fixes or the re-check. Private copy and logs: `scratchpad/revc/install-lead/` (small logs and scripts in `evidence/recheck/`). Progress: `PROGRESS-install-lead.md`. No spec value changed (no patch 8): spec sha256 `9c21c9eb...`, `7c9fa276...` with the label "C". Checks now 457 PASS, 5 WARN, 0 FAIL.

| Finding | What was done | Command and result |
|---|---|---|
| G1 | New `proposals/recheck_sim.diff`, applied after `finalfix_sim.diff` (APPLY step 4): the report calls 45 ms the even-loop sampling figure and says the 60 ms runs cover the spec's 55 ms worst case (read from the spec); the 60 ms rows' reason and the sweep's method text say the same. Text only. | `make_report.py` on the final-fix lane's results: exit 0, 214 / 32 / 25 / 1, safety 1 listed 0 unlisted, **spec stamp 0 of 52 stale**. `exp_glide.py edge_sweep` re-run alone (2,160 s, nice 19): 8 of 5,926 leaves differ (6 reasons, method text, wall time), no result figure; report on that tree: same counts, 0 of 52 stale, 0 lines with "spec's 45", "spec assumes 45" or "not the spec's timing"; sim pytest 48 passed, 2 xfailed. Official sim + the five sim diffs: each dry run and apply exit 0. |
| G2 | `budgets.py` K-22: 15 privacy and security fields must equal their approved wording (`APPROVED_PRIVACY_TEXT`) with only figures filled in; the undo floor and the owner's longest journal, undo and audit come from decision 29 and must equal `implemented_before`; the answer window at most 20 s. 17 new checks. | `evidence/recheck/tools/mut_lead.sh`: the re-check's three (later phone by crown hold, spoken-yes exception, 3,650 days) and the audit's n6, n7, n10, n15 **all fail budgets (7 of 7)**; with G3's two and 11 more of the same kind, 20 of 20. Spec restored byte for byte. |
| G3 | `budgets.py` K-23: `tail_swing_margin_mm` against 28 mm lead less the closed-form stop (15.47 mm, stated 15.5), and `tail_swing_rule` must quote the margin and the 10 mm rule. Corrected where they stand: the F1 row above ("rule 15" -> "rule 10"), `evidence/FINAL.md` ("15.5 mm stern" -> "forward"). CHANGES.md had no wrong sentence (C-123 says rule 10); its new rows C-135 to C-138 record the closure. | `budgets.py`: PASS "stated 15.50, recomputed 15.47 mm"; the value 16.9 and a rule text of 15 mm each fail. The founder summary with "a 15 mm rule" is in no file (grep of `design/rev-c`). |
| G4 | APPLY step 7: two must-pass items, the single-gap limit generated from `max_single_gap_ms` and compared by gen_headers; the 10 ms cliff read schedule written and tested before the edge bench. CHANGES.md ripple row and C-138. | Not written (firmware team). |

**Then.** Rebuild: official spec (`3310815d...`) plus the seven patches equals `rev-c/spec.json` byte for byte (`cmp`). `budgets.py --save`: 457 PASS, 5 WARN, 0 FAIL. `merge_master.py`: exit 0, MASTER_SPEC.md and its log unchanged byte for byte. `make_founder_page.py`: rebuild equals the page; `--check` exit 0. `changed_paths.py`: same content. Logs: `evidence/recheck/logs/rebuild.log`, `rc_merge_founder.log`, `budgets_new_checks.txt`.

**Not done.** No hardware; the full simulation was not re-run (only the one experiment whose stored text changed); G4 not written; I loosened no check and tuned nothing.
