# Revision C candidate with the brain-side part: final merge and proof from clean

Final-merge lane, 2026-12-05. The revision label stays "candidate". Nothing here has run on hardware.

## In short (for the founder)

- The brain-side decisions (questions Q1 to Q31) are now inside the revision C candidate. Where they and the audit fixes spoke about the same rule, I wrote one rule (six decisions, D1 to D6, below).
- From a clean copy of the official tree, the whole design chain runs and passes: spec checks, CAD, drawings and the 2 h 54 min simulation.
- The four software packages (protocol, firmware, brain, persona) and the integration run still fail tests. Almost all of them still quote revision B numbers (0.20 / 0.25 m/s, 65 deg/s, old checksums). That is the owners' work, listed in `APPLY.md`.
- 21 deliberately wrong values were planted, one at a time. Every one was caught by at least one check.
- The biggest open safety points: the knock's held force is 7.74 N against an 8 N limit (0.26 N spare, in a model), and the 1.4 s brain-lost figure holds only once the firmware refuses driving in the tall pose. Today's host build measured up to 1.42 s, still inside the 1.5 s deadline.
- Cost of this lane: about 4 hours of one shared machine (2 h 54 min simulation, 20 min CAD, 20 min integration, 25 min wrong-value tests). No parts.

## The spec

| | |
|---|---|
| `design/rev-c/spec.json` (label "C (candidate, ...)") | sha256 `8ca56bf2ea926da87eda0e0a00957e6fd5ebfd39ddf271eb87c73344a6e9c962` |
| the same with the label set to "C" (APPLY step 1; what the private copy ran on) | sha256 `919859c8fc81d91cd5750238639f179d05c10363636f49c1142429ae42a8f66d` |

**Rebuild check (run, `scratchpad/revc/final/rebuild/`).** The official `design/spec.json` plus every patch, in this order, equals `design/rev-c/spec.json` byte for byte (`cmp`, same sha256):

1. `merge/revc.patch.json` (194 operations)
2. `proposals/reconcile.patch.json` (37)
3. `proposals/auditfix.patch.json` (28)
4. `proposals/closeout.patch.json` (5)
5. `proposals-mind/mind.rebased.patch.json` (96)
6. `proposals/final.patch.json` (4)

Each applied with `python3 tools/apply_patch.py <in> <patch> <out>`, exit 0. The build tools regenerate their patches byte for byte on the rebuilt chain: `tools/build_mind_rebase.py` (patch 5 and its log `proposals-mind/evidence-final/rebase_final.json`) and `tools/build_final_patch.py` (patch 6). `tools/make_founder_page.py` regenerates `FOUNDER_DECISIONS.md` byte for byte, and its `--check` finds 0 figures on the page that are not in spec.json. (Corrected by the final-fix lane, final audit F8: the figure check alone is weak, because most figures appear somewhere in spec.json; it caught 1 of 3 planted wrong figures. The real guard is the byte-for-byte rebuild of the page from spec.json, which `--check` now also does.)

## The re-base (deliverable 1)

`proposals-mind/mind.patch.json` (92 operations) was made against an older candidate. On the current one, exactly one "old" value had moved: `safety_limits.cliff.action` (the audit fix had added the wheel hold). I did not force it. The content decisions, each in `tools/build_mind_rebase.py`:

| # | Topic | One rule now |
|---|---|---|
| D1 | the edge reflex (Q5 x audit A1) | Brake at 2 m/s2 (1.8 in slope mode), back off up to 20 mm only standing and inside the retrace allowance, sit **with the wheels held** |
| D2 | the parked robot (Q5 x audit A10) | A trip while parked holds the wheels in every pose; **only a standing robot moves away by itself**. The audit-fix text let any pose drive the wheels forward, which contradicted "wheels move only standing" and the brain-side back-off by pose (seated 0, standing 20, tall 0 mm) |
| D3 | no reading (Q4 x A1) | A stale reading counts as no floor; brake, back off only as the back-off rule allows, sit with the wheels held |
| D4 | posture changes (Q6 x A1) | The hips wait for the wheels to stop, then the wheels are held during the hip move |
| D5 | brain-lost budget (Q21 x A1, A2) | The 100 ms brake term already uses the slope-mode brake (slope mode now starts on the first reading); the wheel hold does not lengthen the hip move. Budget unchanged: 1,300 ms |
| D6 | knock forces (Q16 x A11) | Re-run on the merged simulation at the brain-side pose (H2 28): rows identical (7.74 N held, 8.39 N impact). The audit-fix stiffer-tip figures were at H2 32; re-run at H2 28 the impact is 9.16 N with a 3x stiffer tip on a surface 12 mm high, and 14.81 N with a 10x stiffer tip on a surface 10 mm high (over the 12 N limit, so the bench gate stays) |

Head range: the brain-side head-pitch band (-28 to +29 degrees) lies inside the range the CAD proves free (-36 to +41); braking: the level 2.0 m/s2 and slope-mode 1.8 m/s2 brakes are one figure each in the spec and both budgets use them. Result: 96 operations (46 set, 50 add). Four open decisions the audits raised are added as entries 34 to 37 (`proposals/final.patch.json`).

## Figures that matter

Every figure was produced in this session by the command named (run in `scratchpad/revc/final/robot` unless it says `design/rev-c`). "budgets" = `cd design && python3 budgets.py --save` (428 PASS, 5 WARN, 0 FAIL; also in `design/rev-c`).

| Figure | Value | Command |
|---|---|---|
| Design mass / roll-up / hard cap | 2,522 g / 2,379 g / 2,750 g | budgets ("design mass covers roll-up plus contingency") |
| Model mass (CAD) | 2,379 g | `cd cad && python tip.py` |
| Wade design mass | 2,640 g (140 g over brief 02's 2.5 kg guidance: WARN) | budgets |
| Prototype parts | USD 1,376.84 | budgets ("parts table: the prototype total is the sum of the groups and the spec's total") |
| First-robot budget | USD 1,580 (parts x 1.15 = 1,583.4, rounded to 10) | budgets |
| Top speed | 0.15 m/s; 0.18 m/s with floor confirmation; 0.12 m/s in slope mode; reverse 0.05 m/s, only retracing, at most 200 mm | `protocol/gen_limits.py` (`wheel_speed_fwd_mm_s` 150, `..._confirmed_mm_s` 180); budgets ("wheel speed caps in the safety table match the joint table") |
| Turn rate | 50 deg/s on the spot (30 in slope mode); arcs 30 deg/s | `gen_limits.py` (`yaw_rate_dps` 50); budgets (tail swing at the yaw cap) |
| Edge margin, forward, cliff sensors only | 15.5 mm in the run (spec 15.4 from the finer grid); rule 15 | `sim/run_all.sh` then `derive_dyn.py` (`edge_stop_margin_mm.cliff_only_worst`) |
| Edge margin, with the depth rule / depth-sensor fault | 16.2 mm / 12.2 mm (spec 11.9 from the finer grid); rules 15 / 10 | same |
| Edge margin, reversing (retrace) / arcs / turning on the spot | 17.5 / 17.9 / 15.2 mm (on slopes 17.5 / 17.5 / 13.0); rules 10 / 15 / 10 | same |
| Pose change near an edge (wheels held), desk sloping 6.9 deg toward the edge | tall to sit 7.84 mm, tall to stand 8.94, stand to sit 12.76; no falls | same (`pose_change_slope`) |
| Bench-gated shelf back-off (no retrace allowance) | 8.6 mm against 10: the one safety row that disagrees, listed, switched off until the week-7 bench | `sim/make_report.py` |
| Slope behaviour | slope mode on the first reading of 2.0 deg (off below 1.5 for 500 ms), 0.12 m/s, 30 deg/s, brake 1.8 m/s2, no TALL; stop and sit at 7 deg | spec `safety_limits.wheels.slope_mode`; budgets (slope checks) |
| Held slope, first slide | 14.0 / 12.0 / 9.25 deg at tyre friction 0.5 / 0.4 / 0.3 (2.0 / 1.7 / 1.3 times the 7 deg stop-and-sit slope) | `derive_dyn.py` (`hold.by_friction`) |
| Brake margin (tail lift) | 2.48 level, 2.14 at 7 deg; rule 2.0 | `derive_dyn.py` (`brake`) |
| Tip angles, worst roller row | 21.59 / 24.48 / 21.98 deg (sitting / standing / tall); rule 20 | `cd cad && python tip.py`; budgets 21.7 / 24.7 / 22.0 |
| Head range | commanded head pitch -28 to +29 deg (band 29 at H1 0, narrowing 0.175 deg per deg of H1); free in the CAD from -36 to +41 | budgets ("look tool angles equal the envelope's H1 range and H2 band"); `gen_limits.py` (`env_h2_max_base_cdeg` 2900); `cd cad && python margin.py` |
| Knock forces | 7.74 N held (limit 8), 8.39 N impact (limit 12), at H2 28, surface 10 mm low to 12 mm high | `sim/exp_revc.py` via `run_all.sh`, `derive_dyn.py` (`knock`); budgets |
| Knock with a stiffer tip | 3x stiffer, surface 12 mm high: 9.16 N impact; 10x stiffer, surface 10 mm high: 14.81 N (over 12 N: the knock stays off until the tip is measured) | `evidence/auditfix/tools/auditfix_attack.py knock` at H2 28 (`proposals-mind/evidence-final/knock_stiffer_tip_h2_28.json`) |
| Brain-lost time budget | 100 ms to notice + 1,300 ms to sit (brake 100 + hips 958 + motors off 200 + six 7 ms ticks 42) = 1,400 ms of the 1,500 ms deadline | budgets ("brain-lost: detection + sit budget leaves at least 100 ms") |
| Brain-lost, measured on the host build | straight max 1,423.4 ms, turning max 1,409.5 ms (driving TALL, which revision C forbids but today's firmware still allows) | `integration/run_all.sh` (`tools/brain_lost.py --repeat 20`, `--turn`) |
| Control-loop rule | nominal 5 ms, chip estimate 6.5, design limit 7; fault when the mean of the last 20 gaps is above 7 ms (sum above 140 ms) or one gap is above 15 ms; cliff readings on a 10 ms time base, so edge-to-brake at a 7 ms loop is 2 x 14 + 5 + 20 = 53 ms of the 60 ms simulated | budgets ("loop rule", "loop periods", "cliff edge-to-brake time at the design-limit loop") |
| Envelope | 262.0 x 204.4 x 308.8 mm sitting (spec 262 x 204 x 309) | `cd cad && python check.py` |

## Proof from clean (deliverable 7)

A fresh tar of the official tree, then `APPLY.md` steps 0 to 4 exactly as written (`scratchpad/revc/final/robot`, logs in `scratchpad/revc/final/logs/`):

| Step | Result |
|---|---|
| 1 design files | merge_master exit 0, grep clean, budgets 428 PASS / 5 WARN / 0 FAIL |
| 2 CAD: build, views, check, expressive, cliff, tip, margin, keepout, wade_keel | all exit 0; check 32 PASS / 1 WARN / 0 FAIL; 15 of 15 poses free; keepout 0 of 9,828 blocked; Wade keel 4 of 4 clear |
| 3 drawings | 15 sheets; check 155 passed, 0 failed, 0 warnings |
| 4 simulation (`run_all.sh` once, from empty results, in the background, 05:20 to 08:14) | exit 0; make_report: 1 safety row disagreeing (listed), 0 unlisted, 0 of 52 results stale; 143 quoted-figure rows; pytest 48 passed, 2 xfailed; derive_dyn and the plots exit 0 |

Steps 5 to 10 (docs, protocol, firmware, brain, persona, integration) were run in the same copy. What passes and fails, and why, is in `APPLY.md`; in short, the generators run except `gen_vectors.py` (a revision B example frame), and the failing tests quote revision B figures.

## Wrong-value tests (`scratchpad/revc/final/mut_final.sh`)

Each wrong value was written into `design/spec.json` of the private copy, one at a time. Then budgets, the CAD check, the drawings check, `make_report.py`, the sim tests and `protocol/gen_limits.py` (to a scratch file) were run. The spec was restored byte for byte afterwards (make_report exit 0, CAD check exit 0, budgets PASS).

| Test | Wrong value | Caught by |
|---|---|---|
| m1 | keel front screw y 3 | budgets, CAD (screw access, plate features), drawings |
| m2 | speed 0.20 m/s | budgets, sim stamp, sim pytest |
| m3 | side cliff sensor moved | budgets, sim stamp, sim pytest |
| m4 | width 190 mm | CAD envelope, drawings |
| m5 | forward margin quoted 18 mm | make_report (unlisted row), sim pytest |
| m6 | TALL allowed in slope mode | sim stamp, sim pytest |
| m7 | knock N1 cap 0.60 N-m | sim stamp, gen_limits |
| m8 | sitting side tip 23.5 deg | budgets, CAD side tip, sim stamp |
| m9 | keel front screw x 60 | budgets, CAD, drawings |
| r10 | brake rate 1.5 m/s2 | sim stamp (not caught at the re-audit; the close-out stamp now covers it) |
| r11 | model tyre friction 1.2 | sim stamp (same) |
| r12 | slope persistence 200 ms | sim stamp, sim pytest |
| r13 | pose sequence quoted 20 mm | make_report (unlisted rows), sim pytest |
| r14 | toward-edge leftovers quoted 1.0 / 0.5 mm | make_report (unlisted rows), sim pytest |
| b1 | brain-lost total 1,200 ms | budgets, sim stamp, gen_limits |
| b2 | back-off 20 mm while seated | budgets, sim stamp |
| b3 | knock pose H2 30 | budgets (head band), sim stamp, gen_limits |
| b4 | parked trip moves in any pose | budgets (3 checks), sim stamp |
| b5 | knock held force quoted 7.95 N | budgets only (worst of the rows; MASTER prose) |
| b6 | undo shortened to 3 days | budgets only |
| b7 | heartbeat loss 150 ms | budgets (3 checks), gen_limits |

None was missed. b5 and b6 are caught by one check each (budgets.py); a change that also edits MASTER_SPEC.md and the surface rows would get past b5's prose check but not the worst-of-rows check.

## Not proven, because it needs hardware

- Every edge margin, brake margin, slope figure and knock force is from a simulation whose sensor beam, timing, friction and tip stiffness are estimates.
- The brain-lost budget of 1,400 ms: only by arithmetic and in the host build, and only after the firmware refuses driving in TALL (not written yet).
- The 7 ms control loop on the RP2350 with every bus running (estimated 6.5 ms).
- The parked robot at an edge: not simulated; a sideways push of about 5 N can slide it off a slippery desk.
- Pose changes near an edge rely on the hub motors holding the wheels; not measured.
- Masses (parts not weighed), the STS3250 servo at 12.6 V, the head balance, the speaker and the barge-in test.
- Security and retention rules (brain side): written as rules; the code is not written.

## Bench tests that gate features, by project week

| Week | Bench test | Gates |
|---|---|---|
| 1 | owner-key enrolment on the Pi (one-time memory), the written question to the platform, voice bake-off, real basket | owner key promise (decision M-1), owner mode |
| not dated in the spec | STS3250 at a full 3S pack (12.6 V) | the WARN in budgets; leg actuators |
| 2 | power-up grace: time to each hip and hub motor's first answer, 20 power-ups | power-up grace rule (Q12) |
| 2 | neck rig: drive the real neck and head along every envelope edge; head clearance at H2 -28 and +29 | head band, neck keep-out |
| 2 | brain latency with thinking off and cached prompts | latency budget |
| before the first powered bench | worst and mean loop tick on the RP2350 with every bus running | the 7 ms loop rule; above 6.5 ms mean, bus work moves to DMA or the second core |
| 3 | head balance gate (centre of mass within 20 mm of the pitch axis); trunk cable flex rig from week 3 | speaker in the head, or the chest fallback |
| 4 | echo-cancelled barge-in; speaker sweep | interruption by voice |
| 5 | weigh every part; seated charging | the 2,522 g design mass |
| 7 | edge bench: each cliff sensor type over a square edge and a 3 mm bevelled or rounded edge; edge-to-brake time; hub-motor lag and slip | desk rating (decision 34), the no-allowance back-off, speed plausibility, decisions 36 and 37 |
| 7 | bill-tip stiffness on a force plate, then the knock re-run: impact at most 12 N, held at most 8 N | the knock (decision 35) |
| 8 | 50 charge cycles at 95 percent; obstacle course | battery, navigation |
| 9 | ten people see the clips | product story |
| 10 | leg-rig gate; counsel review of the look | Wade legs; design rights |
| 11 | latency over 200 turns, monthly cost, memory measurement, cable flex | monthly running cost, memory |
| 12 | edge demonstration for the film (set down at or short of the edge) | week-12 film (decision 23) |

## What I did not do

- I did not touch the official files or any package outside `design/rev-c` and the private copy.
- I did not fix the package tests that quote revision B figures, `gen_vectors.py`, `host_smoke.py`, `bom.py`, `gen_risks.py` or the hand-written documents: they are the owners' work, listed in `APPLY.md` and `CHANGES.md`.
- I did not write the firmware, brain, protocol or integration code the brain-side part needs (listed per package with its owner in `CHANGES.md`).
- I did not loosen any check. The checks I added (26 brain-side checks and one prose check in budgets.py, the brain-side presence check in merge_master.py) only add failures.
- I did not run the paid end-to-end test with the real model, or anything on hardware.

## Final fix (final-fix lane, 2026-12-15)

The final audit (`AUDIT-FINAL.md`, F1 to F12) was answered in a private copy (`scratchpad/revc/final-fix/robot`, below FF). Every figure here comes from a command run in that lane; the logs named are in `evidence/finalfix/logs/` unless a scratchpad path is given.

**In short.** The spine's loop rule is tighter (one gap of at most 10 ms, was 15), so the worst time from an edge to braking is 55 ms, inside the 60 ms the edge margins were simulated with (the old rule allowed 69.5 ms). The stop button is now written down as a power cut that lets the wheels coast, with open decision 38. Four security and privacy rules and the founder page are now guarded by checks. Nothing here ran on hardware.

**Spec.** Seventh patch `proposals/finalfix.patch.json`, 31 operations (29 set, 2 add), built by `tools/build_finalfix_patch.py` from the spec after patch 6.

| | |
|---|---|
| `design/rev-c/spec.json` | sha256 `9c21c9ebe5e6c8a4322801056c489dc643cd59da57803cd057a90feeb160c8ce` |
| the same with the label set to "C" (APPLY step 1; what FF ran on) | sha256 `7c9fa276442d314586af05a4d58c400a8ea370070bc9c825b1998711a2ce1059` |

**Rebuild check (run again at the end, `FF/rebuild2/`).** The official `design/spec.json` (sha256 `3310815d...`, unchanged) plus the six patches listed above and then `proposals/finalfix.patch.json` (31), each `apply_patch.py` exit 0, equals `design/rev-c/spec.json` byte for byte (`cmp`).

**Checks on the candidate.**
- `budgets.py`: 438 PASS, 5 WARN, 0 FAIL (`budgets-report.txt`). New checks K-18 (one edge-to-brake figure; single gap at most the cliff sample period; 55 ms equals the recomputed worst case; the uneven-tick brain-lost figure, 1,418 ms, is in `deadline_basis`), K-19 (retention, pairing approval, confirmation window, spoken yes), K-20 (stop button coasts, is not in the braked emergency list). K-16's 53 ms text check is replaced by the stricter K-18; no check was loosened.
- `tools/merge_master.py` exit 0; `tools/make_founder_page.py --check spec.json FOUNDER_DECISIONS.md`: 0 figures not in spec.json and "page equals a rebuild from spec.json byte for byte" (this rebuild, not the figure scan, is the real guard: F8).
- `tools/changed_paths.py`: 324 paths, 666 leaves, 0 not covered.
- Edge-to-brake by rule (`evidence/finalfix/tools/e2b_rule.py`, `logs/e2b_rule.log`): single gap 15 ms gives 69.5 ms; 10 ms gives 54.5 ms at worst (bound 55). Arithmetic over tick sequences, not simulated.

**Simulation (full chain from empty results, nice 19, `logs/sim_chain.txt`).** `run_all` exit 0, 18:46:08 to 21:42:48 UTC (2 h 56 min 40 s), derive and plot exit 0. `make_report`: 214 agree, 32 disagree, 25 not comparable, 1 agrees (exceeds rating); safety rows disagreeing: 1 listed, 0 unlisted; spec stamp: 0 of 52 stale. `revc_claims`: 143 rows. Sim pytest: 48 passed, 2 xfailed. Stop distance from 0.20 m/s with 55 ms: spec 21 mm, sim 21.2 mm, agrees; from 0.35 m/s: 49.9 against 51.5 mm, agrees. `derived_dyn.json`: 163 leaves (156 numeric), 0 differ from the final audit's run, so the edge margins (for example 15.5 mm forward, 16.2, 12.2, 17.5, 17.9, 15.2) are unchanged ("forward" corrected from "stern" by the install lead, re-check G3; the stern tail-swing margin is the closed-form 15.5 mm against a 10 mm rule). `finalfix_sim.diff` makes the longer-delay runs start from the simulation's own 45 ms sampling, so 60 ms still means 60 ms.

**CAD and drawings (FF).** CAD check exit 0: 32 PASS, 1 WARN, 0 FAIL. Drawings make exit 0; check 155 passed, 0 failed, 0 warnings. `proposals/mech_cad.diff` re-made with one section per file: dry run exit 0 (16 files), apply exit 0, tree identical (`diff -r`) to the old diff's result.

**Packages (FF, today's official trees).**
- Protocol: `finalfix_protocol.diff` exit 0; `gen_limits` exit 0, 0 spec inconsistencies; limits.json `cliff_edge_to_brake_ms` 55; `wheel_modes` yaw forward 30, floor-confirmed 30, reverse 0; on the spot 50. Protocol pytest: 20 failed, 238 passed (the 19 APPLY lists, plus `test_revb::test_other_rev_b_limits_come_from_the_spec`, which pins (20, 45)).
- Firmware: `finalfix_firmware.diff` (gap above 10 ms latches INTERNAL; 11 ms test; the 15 ms tick-period cases check INTERNAL is latched; gen_headers compares `cliff_edge_to_brake_ms`). Build exit 0; ctest 25 failed, 124 passed, the same 25 names as on 2026-12-05 (`logs/fw2_ctest.tail.txt`). Before the test change the first run gave 26 (`logs/q_fw_ctest.tail.txt`): the 15 ms run of `fix_p01_brain_lost_sit_finishes_at_every_tick_period` now faults by design. gen_headers with `cliff_edge_to_brake_ms` 70: exit 1 ("... = 70 but design/spec.json says 55").
- Brain (today's tree): patches exit 0; pytest 56 failed, 1167 passed (the 53 of 2026-12-05 plus 3; see APPLY step 8).
- Persona (today's tree): validate and check_skills exit 0; pytest 1 failed, 86 passed (the same manifest test).

**Wrong values (`evidence/finalfix/tools/mut_fix.sh`, `logs/mut_fix.txt`, summary `logs/mut_fix_summary.txt`).** The audit's 37 plus 5 new (f1_single_gap_15, f1_edge_to_brake_45, f1_why_text_53, f5_button_brakes, f7_uneven_ticks_text): **42 of 42 caught**, 0 not caught. The four the audit found uncaught (n6 journal 365 days, n7 pairing without approval, n10 confirmation 300 s, n15 spoken yes for sends) now fail budgets. Afterwards spec and limits restored byte-equal, make_report exit 0, CAD exit 0, budgets PASS. Planted founder-page figures (17.5 mm, 35 degrees, 7.24 N): 3 of 3 caught by the rebuild comparison (`logs/founder_plant.log`).

**Not done in this lane.** No hardware; the stop button's coast-down was neither measured nor simulated (bench G0); 55 ms and 1,418 ms are arithmetic, not simulated; no host smoke, integration or end-to-end run; the package tests that quote revision B figures are still the owners' work.

## Re-check closure (install lead, 2026-12-15/16)

Findings G1 to G4 of `AUDIT-FINAL.md` (section "Re-check"). Private copy and logs: `scratchpad/revc/install-lead/`; the small logs and scripts are copied to `evidence/recheck/`. No spec value changed: no patch 8; the spec stays `9c21c9eb...` (label "C (candidate, ...)") and `7c9fa276...` with the label "C".

**In short.** The simulation report now says what the 45 and 60 ms runs mean. The privacy and security texts must match their approved wording word for word, so an added sentence fails the checks. The tail-swing margin is checked. Two firmware items are now must-pass before the edge bench. Checks: 457 PASS, 5 WARN, 0 FAIL (was 438). Cost: about 45 minutes of one shared core (one simulation experiment re-run to prove the text change), the rest seconds.

**G1, simulation report text (`proposals/recheck_sim.diff`, after `finalfix_sim.diff`).** Text only, two files: `report_text.py` (3 sentences and the 60 ms note) and `exp_glide.py` (the 60 ms rows' reason, the sweep's method text, a docstring and a comment). The spec's worst case (55 ms) is read from the spec, the even-loop figure (45 ms) from the model's own sample x readings + latency + reaction.
- On the final-fix lane's 69 result files: `make_report.py` exit 0; 214 agree, 32 disagree, 25 not comparable, 1 exceeds rating; safety rows disagreeing 1 listed, 0 unlisted; **spec stamp 0 of 52 stale** (`logs/g1_make_report.log`). Four report lines change (`logs/g1_simreport_diff.txt`), for example line 15: "45 ms edge-to-brake (the even-loop sampling figure; the 60 ms runs cover the spec's 55 ms worst case)".
- `edge_sweep` re-run alone with the new text (nice 19, 2,160 s): of 5,926 leaves of `edge_sweep.json`, 8 differ: the 6 reasons of the 60 ms rows, the method text and the wall time; **no result figure differs** (`tools/leafcmp.py`, `logs/g1_edge_sweep_leafcmp.log`). `make_report` on that tree: the same counts, spec stamp 0 of 52 stale; `grep -c "spec's 45\|spec assumes 45\|not the spec's timing" SIM_REPORT.md` 0. Sim pytest 48 passed, 2 xfailed (`logs/g1run_pytest.log`).
- On today's official sim: `dyn_sim`, `auditfix_sim`, `closeout_sim`, `finalfix_sim`, `recheck_sim` dry run and apply each exit 0; the two changed files equal the tested ones byte for byte.

**G2, privacy and security texts (budgets.py, CHANGES.md K-22).** 15 fields must equal their approved wording (`APPROVED_PRIVACY_TEXT` in `budgets.py`), with only figures filled in: the undo floor (7) and the owner's longest journal, undo and audit (365 / 30 / 90) from decision 29, the validity (30 s) from `confirmation_valid_s`. The owner's longest periods must also equal `implemented_before`, and the answer window is at most 20 s. Wrong values (`tools/mut_lead.sh`, `logs/mut_lead.log`), each on budgets: **20 of 20 caught**:
- the audit's n6, n7, n10, n15 (the exact definitions of the re-check's script);
- the re-check's three: a later phone paired by a crown hold without approval; "Exception: for sends and shares to the owner's saved contacts a spoken yes counts"; the owner's longest journal 3,650 days;
- G3's 16.9 mm margin and a rule text of 15 mm;
- 11 of the same kind of mine: owner's longest journal and decision 29 both 3,650; undo floor 1 day; a crown hold that opens the front door; the knock dropped from the crown-or-phone list; short audio clips kept; a guest may answer; an SSH service password; a crown gesture that removes the pairings; a 60 s answer window; a yes that covers a recipient for the day.
The spec was restored and compared byte for byte. The founder page `--check` catches three of the audit's four (n6, n7, n15; not n10) and none of the added sentences; budgets is the guard for those.

**G3, tail swing margin (budgets.py, K-23).** `tail_swing_margin_mm` 15.5 against 28 - 12.53 = 15.47 mm (55 ms; within 0.06 mm), and `tail_swing_rule` quotes 15.5 mm and the 10 mm reversing rule. The sentences that called its rule 15 mm (the F1 row in `AUDIT-FINAL.md`) and called the 15.5 mm forward edge margin "stern" (this file, "Final fix") are corrected where they stand. The re-check also quotes a founder summary with "against a 15 mm rule"; it is in no file of `design/rev-c` (grep), so there was nothing to correct.

**G4 (firmware team).** APPLY step 7 now lists two must-pass items: the single-gap limit generated from `max_single_gap_ms` and compared by gen_headers; the 10 ms cliff read schedule written and tested before the edge bench. Not written.

**Rebuild and tools (`logs/rebuild.log`, `logs/rc_merge_founder.log`).** In a copy of `design/` with the official spec as `spec.revB.json` (`3310815d...`): the seven patches (194, 37, 28, 5, 96, 4, 31; each exit 0) give `rev-c/spec.json` byte for byte; `merge_master.py` gives MASTER_SPEC.md and its log byte for byte; `changed_paths.py` gives the same content (324 paths, 666 leaves, 0 not covered; only the "official" file name in the header differs, `../spec.revB.json` against `../spec.json`); `make_founder_page.py` gives FOUNDER_DECISIONS.md byte for byte, `--check` exit 0; `budgets.py --save` 457 PASS, 5 WARN, 0 FAIL.

**Not done.** No hardware. The full simulation was not re-run (only `edge_sweep`, the one experiment whose stored text changed; the other experiments' code did not change). The firmware items of G4 are not written. I loosened no check and tuned nothing.
