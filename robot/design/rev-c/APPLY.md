Update 2026-12-18: revision C was adopted and landed on the official files; see design/rev-c/ADOPTION.md and design/rev-c/landing/LANDING-RECORD.md. The text below is the record as it was written.

# Putting revision C in place (one install guide)

## Install from the prepared bundles

**To land revision C, follow `apply/LANDING.md`, not the steps below.** Stage 2 prepared one bundle per package in
`apply/<package>/` (a diff against the untouched base, `REGENERATE.md` with the commands and expected results, a
report and logs). `apply/LANDING.md` gives the one order for all ten packages, from the base checks to "everything
passes", and points to the guide that holds each command. The independent checks of the bundles are
`apply/CHECK-BODY.md` (design, cad, drawings, sim, docs) and `apply/CHECK-MIND.md` (design step, protocol, firmware,
brain, persona, integration).

What this page is still for: the record of how revision C was derived and first installed (steps 0 to 12, run in
2026-12; several of their expected results, test counts and "work not written" lists are superseded by the bundles),
the seven spec patches above all, and "To change revision C later" at the end, which is how to change the spec and
rebuild it (its last command, the founder page check, is also one of the final checks of `apply/LANDING.md`).

This is the one guide, in order, for replacing revision B with revision C, the brain-side part included. It replaces the earlier `APPLY.md` and `proposals-mind/APPLY_MIND.md` (kept as the record; its first line points here).

**Before you start**
- Take the founder decisions in `FOUNDER_DECISIONS.md` first (it replaces `FOUNDER_DECISIONS_REVC.md` and `proposals-mind/FOUNDER_DECISIONS_MIND.md`). Decision 19 (the keel) needs the lead as well.
- Run the steps only when no other builder is reading `design/spec.json`.
- Paths are relative to `robot/`. "Py-cad" / "Py-sim" is the Python environment with CadQuery and MuJoCo; the plain `python3` has pytest and numpy. Set `MUJOCO_GL=egl` for rendering.
- Heavy steps (CAD, simulation, firmware build) run one at a time at low priority (`nice -n 19`).
- Nothing here has been tested on hardware.
- Do not commit until every step's expected result is met, or the difference is written down.

**What was run, and where (final-merge lane, 2026-12-05; the final-fix lane re-ran steps 1, 3, 4, 6 and 7 on 2026-12-15 in `scratchpad/revc/final-fix/robot`, see `evidence/FINAL.md` section "Final fix"; the install lead closed the re-check's G1 to G4 on 2026-12-15 and re-ran steps 0 and 1 in `scratchpad/revc/install-body/robot`, see `evidence/FINAL.md` section "Re-check closure").** Every step below was run once in a private copy of the official tree (`scratchpad/revc/final/robot`), in this order, exactly as written. Steps 0 to 4 (design, CAD, drawings, simulation) must give the expected results. Steps 5 to 10 (docs, protocol, firmware, brain, persona, integration) were run in the same copy to record what passes and what fails today: the failures are listed with their reason and are work for the named owner (mostly tests that still quote revision B figures). The logs are under `scratchpad/revc/final/logs/`; the figures are repeated in `evidence/FINAL.md`.

**The spec this guide installs:** `design/rev-c/spec.json`, sha256 `9c21c9ebe5e6c8a4322801056c489dc643cd59da57803cd057a90feeb160c8ce` (label "C (candidate, ...)"; after step 1 sets the label to "C" the sha is `7c9fa276442d314586af05a4d58c400a8ea370070bc9c825b1998711a2ce1059`). It is the official revision B spec plus seven patches, in this order (rebuild check, `evidence/FINAL.md`). Before the final-fix lane (patch 7) the shas were `8ca56bf2...` and `919859c8...`. The re-check closure (install lead, G1 to G4) changed no spec value, so there is no patch 8 and the shas stay as above:

| # | Patch | Operations | What |
|---|---|---|---|
| 1 | `merge/revc.patch.json` | 194 | mechanical, motion safety, text sweep, merge lane |
| 2 | `proposals/reconcile.patch.json` | 37 | proof failures |
| 3 | `proposals/auditfix.patch.json` | 28 | audit A1 to A13 |
| 4 | `proposals/closeout.patch.json` | 5 | re-audit R1 to R5 |
| 5 | `proposals-mind/mind.rebased.patch.json` | 96 | brain-side Q1 to Q31, re-based by content (D1 to D6) |
| 6 | `proposals/final.patch.json` | 4 | open decisions 34 to 37 the audits raised |
| 7 | `proposals/finalfix.patch.json` | 31 | final audit F1, F5, F7, F9, F10 (`AUDIT-FINAL.md`): loop single gap 10 ms, one edge-to-brake figure (55 ms), stop button coasts, decision 38 |

## Owners

| Package | Owner |
|---|---|
| design files (spec, MASTER_SPEC, budgets) | the lead (spec owner) |
| cad, drawings | mechanical owner |
| sim | body team (dynamics) |
| docs | docs owner |
| protocol | protocol team |
| firmware | firmware team |
| brain | brain team |
| persona | persona team |
| integration | integration owner |

## 0. Freeze and back up (owner: the lead)

```sh
git status                                   # clean tree, nobody else building
cp design/spec.json      design/spec.revB.json
cp design/MASTER_SPEC.md design/MASTER_SPEC.revB.md
cp design/budgets.py     design/budgets.revB.py
cp protocol/limits.json  protocol/limits.revB.json
ls design/spec.revA.json                     # must stay: budgets.py compares the keel with it
```

**Expected:** the copies exist; `spec.revA.json` is listed.

## 1. Design files (owner: the lead)

Set the label to "C", rebuild MASTER_SPEC.md with the tool (never by hand), then copy the three files in. The order matters: `merge_master.py` compares strings with the revision B spec in `design/`, so run it **before** copying the new spec over `design/spec.json`.

```sh
cd design/rev-c
python3 - <<'EOF'
import json
s = json.load(open("spec.json"))
s["revision"] = "C"
json.dump(s, open("spec.json", "w"), indent=2, ensure_ascii=False); open("spec.json", "a").write("\n")
EOF
python3 tools/merge_master.py spec.json MASTER_SPEC.md --report merge/merge_master.log
cd ../..
grep -n "not yet adopted\|candidate, not adopted\|revision C candidate" design/rev-c/MASTER_SPEC.md   # prints nothing
cp design/rev-c/spec.json       design/spec.json
cp design/rev-c/MASTER_SPEC.md  design/MASTER_SPEC.md
cp design/rev-c/budgets.py      design/budgets.py
cd design && python3 budgets.py --save && cd ..
```

**Expected (run, `logs/step1_*.log`):**
- `merge_master.py` exits 0. With the label "C" it writes the adopted heading, introduction and header itself, then the brain-side edits (step 6 of the tool, the three `*_master_spec_edits.md` files folded in), and its own check that each brain-side text is present. The grep prints nothing.
- spec sha256 `7c9fa276...` (label C).
- `RESULT: PASS (no failures; 5 warnings)`: 583 PASS (505 when this guide was written), 5 WARN, 0 FAIL (457 before the close-body lane's privacy guard and owner maximum of 2026-12-17, body check B1 and B2; 438 before the install lead's 19 new checks, CHANGES.md K-22 and K-23: the approved privacy and security wording and the tail swing margin; 428 before the final-fix lane's ten, K-18 to K-20). The warnings:
  1. Wade over brief 02's 2.5 kg guidance (2640 g, 140 g over).
  2. STS3250 at 12.6 V unconfirmed.
  3. The bill hides the camera's view below 12 degrees.
  4. The keel P1 change is awaiting the lead's approval.
  5. Knock held-force margin 0.26 N (7.74 N against 8 N; the force plate must confirm it).
- Mass line: 2522 g design, 2379 g roll-up. "keel interface": 0 of revision A's values changed outside the listed revision C change.
- The section "Brain-side rules (revision C: control, poses, security)" (26 checks) and the section 7 prose checks pass: the brain-lost paragraph, the loop rule, the sit-done rule, the head pitch band (-28 to +29 degrees), the knock forces (7.74 N held, 8.39 N impact) and the parked-trip rule are in MASTER_SPEC.md.

Before the brain-side merge the candidate gave 398 PASS, 4 WARN, 0 FAIL. The 30 new PASS lines are the brain-side checks (`mind_budgets.diff` plus the checks `APPLY_MIND.md` described, now written); the fifth WARN is the knock margin.

**Clearing warning 4 after the lead approves decision 19:** in `design/budgets.py` rename `REVC_KEEL_CHANGES_AWAITING_APPROVAL` to `KEEL_CHANGES_APPROVED` (a table of the approved values, not only the paths); change the WARN line to an INFO note naming who approved and the date; record the approval in `spec.json` `decision_log` with a patch, and remove decision 19 from `open_decisions`. Budgets then shows 4 warnings. Do not widen the set.

## 2. CAD (owner: mechanical owner)

```sh
patch -p1 --dry-run < design/rev-c/proposals/mech_cad.diff     # 16 "checking file" lines, exit 0 (re-made one section per file, final audit F4)
patch -p1           < design/rev-c/proposals/mech_cad.diff
patch -p1           < design/rev-c/proposals/auditfix_cad.diff  # audit A6, A13: cad/check.py only
cd cad && python build.py && python views.py && python check.py && python expressive.py && python cliff.py && python tip.py && python margin.py && cd ..   # Py-cad
KO_MARGIN=2 python cad/keepout.py check     # long: about 30 min on one core; KO_PART=i/3 splits it
python cad/wade_keel.py                     # the Wade side of the new keel pattern
```

The brain-side part changes no CAD input: the head band (H2 -28 to +29) and the knock pose (H2 28) lie inside the range the CAD already proves free (`margin.py`), and `expressive.py` reads the poses from the spec.

**Expected (run, `logs/cad_*.log`):** 
- the two patches exit 0; the `mech_cad.diff` dry run exits 0 (the final-fix lane re-made it with one section per file: before, the dry run exited 1 because `params.json` and `body.py` were patched in two sections each, although the real apply was clean);
- `build.py`: 67 parts + 24 Wade, 0 invalid solids; assemblies sit 4.15 MB, stand-and-tall 4.32 MB, Wade 3.31 MB (all under 5 MB);
- `check.py`: 32 PASS, 1 WARN (the combined N1 x N2 workspace map, as in revision B), 0 FAIL; sitting envelope 262.0 x 204.4 x 308.8 mm (PASS within 1.5 mm); heights 315.6 standing, 318.1 tall; "8 mm driver can reach each keel screw: blocked by none"; sitting side tip within 0.3 degrees of the spec's 21.7;
- `expressive.py`: 15 of 15 expressive poses free (the knock at H2 28 included);
- `cliff.py`: the spec bow sensor's cone is clear sitting, standing and tall;
- `tip.py`: 21.59 / 24.48 / 21.98 degrees on the worst roller row (sitting / standing / tall), model mass 2379 g, rule 20 degrees PASS;
- `margin.py`: PASS, H2 free from -36 to +41 degrees, 0 of 2450 head-grid samples blocked;
- keepout with a 2-degree margin: PASS, 0 of 9828 samples blocked (15 min on one core here);
- `wade_keel.py`: PASS, 4 of 4 screws clear.

`views.py` must run before the drawings: the repository's `cad/out/views/` is revision B, and the drawings check then fails on width 176.

**Check by eye:** `python render.py underside cutaway_left` (four keel screws reachable from below); the boost board lies across the hull; the fan is the low-profile one; the speaker is smaller. Then regenerate `print_guide.py` / `PRINT_GUIDE.md`, and update `cad/SPEC_ISSUES.md`, `README.md` and `VERIFICATION.md`.

## 3. Drawings (owner: mechanical owner)

```sh
sed -i 's/"revision": "B"/"revision": "C"/' drawings/layout.json
cd drawings && python make_all.py && python check.py -v && cd ..      # Py-cad
```

**Expected (run, `logs/draw_*.log`):** `make_all.py` writes 15 sheets and the PDF; `check.py -v`: **155 passed, 0 failed, 0 warnings**, including "overall width: spec 204, CAD 204.4" and the title-block revision "C" on every sheet.

Sheets whose numbers change: keel plates and pattern (front screws at (40, +/-8), `y` 16 front / 50 rear); neck (N1 floor -46, N1 + N2 106, tuck -38); head (H2 axis x 34, H3 axis z 240, 36 mm speaker, mic board 56 mm, 118.6 mm across the eyes); general arrangement (width 204 over the outriggers, six cliff sensors, fender window); tail (T1 z 109.5); parts list (fenders 19 g, cliff sensors 6 + 5 g). Check by eye: the plan view shows the two outriggers.

## 4. Simulation (owner: body team)

```sh
patch -p2 --dry-run < design/rev-c/proposals/dyn_sim.diff      # 12 "checking file sim/..." lines, exit 0
patch -p2           < design/rev-c/proposals/dyn_sim.diff
patch -p2           < design/rev-c/proposals/auditfix_sim.diff  # audit A1, A2, A6, A8, A12
patch -p2           < design/rev-c/proposals/closeout_sim.diff  # re-audit R2, R4
patch -p2           < design/rev-c/proposals/finalfix_sim.diff  # final audit F1: the longer-delay model starts from its own 45 ms sampling
patch -p2           < design/rev-c/proposals/recheck_sim.diff   # re-check G1: report text only (45 ms = even-loop sampling; the 60 ms runs cover the 55 ms worst case)
cd sim && rm -rf results && mkdir results && ./run_all.sh && cd ..       # Py-sim; MUJOCO_GL=egl; about 2 h 45 min; runs exp_revc.py, revc_claims.py, make_report.py and pytest
cd sim && python derive_dyn.py results/derived_dyn.json && cd ..
# plot_revc.py also reads the dyn lane's rejected 65 deg/s case, which run_all does not make: copy it in for the plot only, then remove it
cp design/rev-c/evidence/dyn/results/revc_spin_65_slope7_rejected.json sim/results/
cd sim && python plot_revc.py results/edge_margins.png results/spin.png && rm results/revc_spin_65_slope7_rejected.json && cd ..
```

- Step 1 (spec) must be done first: the model reads `design/spec.json` at run time.
- Start from empty results: every result carries a spec stamp, and `make_report.py` fails on a result made from other spec values.
- The brain-side part needs no simulation code change: `sit_budget_ms.brake_from_floor_confirmed_cap` (90 ms) is kept and `exp_glide.py` reads it; the knock runs at the brain-side pose (H2 28) because `exp_revc.py` reads it from the spec.
- Each later diff patches files the one before creates: dry-run each only after the one before is applied.

**Expected (run, `logs/run_all.txt`, `logs/sim_chain.txt`):** 
- `run_all.sh` exit 0 (2 h 54 min here at `nice -n 19`), `derive_dyn.py` and `plot_revc.py` exit 0;
- `recheck_sim.diff`: exit 0, 2 files (`exp_glide.py`, `report_text.py`); text only, no simulation input. Afterwards `grep -c "spec's 45 ms\|spec assumes 45" sim/SIM_REPORT.md` prints 0, and line 15 reads "45 ms edge-to-brake (the even-loop sampling figure; the 60 ms runs cover the spec's 55 ms worst case)";
- `make_report.py`: 214 rows agree, 32 disagree (information-only rows: refused cases and the no-hold pose changes), safety rows disagreeing **1, listed** (the bench-gated shelf back-off with no retrace allowance, 8.6 mm against 10, C-22), **0 unlisted**; "spec stamp: 0 of 52 results run with other spec values or unstamped"; `revc_claims.py` 143 rows;
- sim `pytest`: 48 passed, 2 xfailed;
- models 2522 g (Glide), 2379 g (roll-up), 2640 g (Wade);
- `derive_dyn.py`: 156 values. Of the 83 the audit-fix lane had (`evidence/auditfix/json/derived_dyn.json`), 63 are identical and 20 differ: all are knock rows, because the brain-side knock pose moved H2 from 32 to 28, and they equal the spec's knock rows exactly (7.74 N held, 8.39 N impact; 10 mm higher surface with a 3x stiffer tip);
- the figures: forward 15.5 mm (spec 15.4 from the finer grid); depth rule 16.2; depth fault at 0.18 m/s 12.2 (spec 11.9 from the finer grid); retrace reverse 17.5; arcs 17.9 (17.5 on slopes); spin 15.2 level, 13.0 on slopes; brake margin 2.48 level, 2.14 at 7 degrees; held slope first failure 14.0 / 12.0 / 9.25 degrees at friction 0.5 / 0.4 / 0.3; pose changes on a 6.9-degree desk sloping toward the edge: tall to sit 7.84 mm, tall to stand 8.94 mm, stand to sit 12.76 mm, no falls; slope rising under a robot 16.66 mm.

Any difference over 0.5 mm (0.05 for margins) from these figures must be explained before going on. **Check by eye:** `results/edge_margins.png` has every revision C point above the dashed 15 mm rule line.

## 5. Documentation (owner: docs owner)

```sh
cd docs && python3 bom.py && python3 gen_risks.py && python3 check_docs.py && cd ..
```

**Must give** `RESULT: PASS` once the documents and two scripts are updated. **Today (run, `logs/docs_step.log`, `logs/docs_check_after_sim.log`) it fails; the docs owner's work:**
- `bom.py` stops: it asserts the first-unit budget equals the parts total x 1.15 within USD 1. Revision C rounds to USD 10 (1,376.84 x 1.15 = 1,583.37, budget USD 1,580; merge patch "Total x 1.15, rounded to 10"). Change the assertion to the rounding rule.
- `gen_risks.py` stops: its correction "18.7 J from 0.75 m" is no longer in the spec (revision C says 18.6 J). Remove the correction, as the script asks.
- `check_docs.py`: 112 FAIL after the full simulation (83 before it): revision B figures in the hand-written documents (by file named in the FAIL line: STATUS 30, SAFETY_AND_COMPLIANCE 28, BUILD_GUIDE 19, RISKS 13, FOUNDER_DECISIONS 7, PRD 6, VERIFICATION 4, README 3, WEEK_12_FILM 2, BOM 2, SPEC_ISSUES 1, BUSINESS 1), for example top speed 0.25 m/s, 65 deg/s, knock 6.4 N held, brake margin 1.88, BOM USD 1,360.84, price USD 4,600, and sim claims the revision C results no longer contain.
- Figures to write into the hand-written documents: design mass 2522 g; top speed 0.18 m/s (0.15 without floor confirmation); turning 50 deg/s; six cliff sensors; width 204 mm over the outriggers; prototype parts USD 1,376.84, first-unit budget USD 1,580; side tip 21.7 degrees; fall energy 18.6 J; brain lost to seated 1,400 ms (100 ms detection + 1,300 ms budget, deadline 1,500 ms; up to 1,418 ms with uneven loop ticks); edge to brake at most 55 ms; the stop button cuts wheel power and the wheels coast (decision 38); the open decisions 13 to 38 with their decide-by weeks (from `design/rev-c/FOUNDER_DECISIONS.md`).
- Brain-side docs (APPLY_MIND step 9): `RUN_ON_ROBOT.md` (encrypted `/var/lib/risha`, users `setup` and `mcp`, polkit rules, lost-robot list), `OWNER_MODE.md` lines 64, 71, 106 (Q18), the pairing guide (Q27), the compliance line (Q29).

Check that no AI model name or identifier appears in any document.

## 6. Protocol: limits, messages, vectors (owner: protocol team)

```sh
patch -p1 --dry-run < design/rev-c/proposals-mind/mind_protocol.diff
patch -p1           < design/rev-c/proposals-mind/mind_protocol.diff   # the knock regex fix, the new budget keys, the head-band check
patch -p1           < design/rev-c/proposals/finalfix_protocol.diff    # final audit F6: wheel_modes yaw 30 moving forward (arc rule), 0 reversing
cd protocol
python3 gen_limits.py && python3 gen_messages.py && python3 gen_vectors.py
python3 -m pytest -q tests
cd ..
```

`mind_protocol.diff` replaces the hand change to the knock regex that the earlier guide described (apply it once).

**Run (`logs/proto_*.log`):**
- dry run and apply exit 0.
- `gen_limits.py`: 8 joints, 27 motion fields, 43 safety fields, 15 decisions, 0 spec inconsistencies.
- `gen_messages.py`: 29 messages (19 brain to spine, 10 spine to brain).
- `gen_vectors.py` **stops**: `field speed_mm_s value 200 outside catalogue range [1, 180]`. It hard-codes revision B example frames (speed 200 mm/s and a reverse-with-turn frame). Protocol team: read the speeds from `limits.json`, make the reverse example straight. Until then `vectors.json` is stale and every test that reads it fails.
- pytest: 19 failed, 239 passed. All 19 quote revision B figures or read the stale vectors: speeds 200/250 mm/s, the 125 ms brake, the knock pose H2 3200 in `test_revb.py::test_named_poses_come_from_the_spec`, the envelope vectors. Protocol team: read the generated constants.

**limits.json changes (official revision B to merged C):**

| Field | Revision B | Revision C |
|---|---|---|
| wheel_speed_fwd_mm_s | 200 | 150 |
| wheel_speed_fwd_confirmed_mm_s | 250 | 180 |
| yaw_rate_dps | 65 | 50 |
| env_n1_min_cdeg | -4800 | -4600 |
| env_n1_n2_sum_max_cdeg | 11000 | 10600 |
| env_h2_max_base_cdeg | 3300 | 2900 |
| env_h2_per_abs_h1_permille | 200 | 175 |
| knock_approach_cdeg | 400 | 1100 |
| knock_n1_torque_permille | 163 | 136 |
| cliff_edge_to_brake_ms | 45 | 55 (final audit F1) |
| wheel_modes.forward / forward_floor_confirmed yaw_rate_dps | 65 | 30 (arc rule; `finalfix_protocol.diff`) |
| wheel_modes.reverse yaw_rate_dps | 65 | 0 (retrace only; `finalfix_protocol.diff`) |
| worst_case_reflex_sit_ms | 1283 | 1300 |
| worst_case_reflex_sit_hips_ms | 1083 | 1058 |

Without `finalfix_protocol.diff`, `wheel_modes` carries the turn-on-the-spot yaw (50) in every mode, against the arc rule (30) and the reverse rule (0); the diff fixes it (final audit F6). `tests/test_revb.py::test_other_rev_b_limits_come_from_the_spec` pins the edge-to-brake time at 45 ms and now fails too (20 failed, 238 passed in the final-fix lane's copy): protocol team, read it from the spec; PROTOCOL.md section 13 says 55 ms.

**Protocol work not written (protocol team):**
- Wire format, minor version step: `cliff_mm` arrays and the `cliff_sensors` bit field grow from 4 to 6 (bow L/R, stern L/R, side L/R); stop reason CLIFF_SIDE; refusal REVERSE_NOT_RETRACE; WHEEL_* refused in TALL with ERR_POSTURE; optional SLOPE_MODE status flag.
- New fields: arc rule, slope mode, retrace rule and back-off, travel poses, knock surface tolerance, side expected floor.
- SIM_INPUT: one stalled bit per joint, one stale bit per cliff sensor (Q9, Q24); new host-build message SIM_STATUS (Q24).
- LIMITS_EXT and `limits_ext_crc32` in HELLO_ACK over every figure in `realtime_controller.limits_checksum.must_also_cover` (Q22).
- A gen_limits negative test: a knock at H2 30 is refused.
- PROTOCOL.md: section 8.5 floor tolerance "the smaller of 10 mm and 3%"; six cliff readings; wheels standing only, retrace, arcs, slope mode; 11.1 brain-lost chain (100 + 1300 = 1400 ms); 13.1 sit-done rule; 14.1 loop rule; the stale-reading rule; transmit-blocked link loss; power-up grace; the parked-trip rule (only a standing robot moves, D2).

## 7. Firmware (owner: firmware team)

```sh
patch -p1 < design/rev-c/proposals-mind/poses_firmware.diff                 # gen_headers checks every envelope figure and spine pose
patch -p1 < design/rev-c/proposals-mind/evidence-ctrl/q1_window_rule.diff   # Q1 loop rule: mean of 20 ticks above 7 ms
patch -p1 < design/rev-c/proposals/finalfix_firmware.diff                    # final audit F1, F12: one gap above 10 ms (was 15) faults; gen_headers checks cliff_edge_to_brake_ms
B=/tmp/risha-fw; cmake -S firmware -B $B -DCMAKE_BUILD_TYPE=Release && cmake --build $B -j1 && (cd $B && ctest -j1)
$B/risha_mcu_host --port 27199 &  python3 firmware/tools/host_smoke.py --port 27199; kill %1
```

**Run (`logs/fw_*.log`):** 
- both patches exit 0; the host build (Release) exits 0, and the stricter build-time spec checks of `poses_firmware.diff` pass against the merged spec;
- gen_headers negative tests, run by hand: a `limits.json` with `env_h2_max_base_cdeg` 3300 stops it ("limits.json env_h2_max_base_cdeg = 3300 but design/spec.json says 2900"); with `finalfix_firmware.diff`, `cliff_edge_to_brake_ms` 70 stops it too ("... = 70 but design/spec.json says 55"; final audit F12);
- ctest: **25 failed, 124 passed** of 149. 23 are the revision B speeds, accelerations, checksums and stale envelope vectors the brain-side lane also saw; the 2 more (`fix_p01_slow_loop_latches_internal_and_still_sits`, `fix_p01_late_ticks_latch_internal`) are the old loop-rule tests that `q1_window_rule.diff` changes by design and the firmware team must rewrite; re-run by the final-fix lane (2026-12-15, `evidence/finalfix/logs/fw2_ctest.tail.txt`) with all three patches: the same **25 failed, 124 passed**, the same 25 names. `finalfix_firmware.diff` adds an 11 ms gap case to `loop_overrun_latches_internal_fault` (passes) and makes the 15 ms case of the two tick-period tests in `test_fixes.cpp` check that INTERNAL is latched (one gap above 10 ms is now a fault); without that test change the 15 ms run of `fix_p01_brain_lost_sit_finishes_at_every_tick_period` failed (26 failed). `fix_p01_joint_move_stop_and_wheel_move_by_tick_period` still fails at 5 ms on the revision B 200 mm/s speed, as before;
- `host_smoke.py` **fails**: it sends a revision B frame (`speed_mm_s` 200, yaw 65) that the revision C catalogue refuses. Firmware team: read the speeds from `limits.json`.

**Firmware work not written (firmware team), each with a test:**
- headers from the new `limits.json`; the two tests that pin the limits checksum (`test_vectors`, `test_link`) take the new value;
- two more cliff reads (multiplexer channels 5 and 6) on a 10 ms time base, each read on the first tick at or after its mark (Q1; with no loop gap above 10 ms no mark is skipped and edge-to-brake stays at or under 55 ms, final audit F1), the side expected-floor row (12.0 / 33.8 / 53.0 mm);
- the retrace log and allowance (at most 200 mm, heading within 3 degrees), refuse any other reverse; the arc limiter (30 deg/s); WHEEL_* refused in TALL;
- slope mode on the first reading of 2.0 degrees or more (no delay), off below 1.5 degrees for 500 ms; wheels wait 200 ms of valid slope figure after power-up, set-down, body change or hip move; 0.12 m/s, 30 deg/s, brake 1.8 m/s2, no boost; TALL refused in slope mode, a robot in TALL lowered to STAND;
- the wheel hold during every hip move (posture.wheel_hold); hips wait for the wheels to stop (Q6);
- the edge reflex: brake, back off only standing and only inside the retrace allowance (`backoff_by_pose_mm` 0 / 20 / 0), sit with the wheels held; a parked trip holds the wheels and only a standing robot moves away by itself (D1, D2); stale reading counted in readings (two), NO_FLOOR first (Q4);
- knock: 0.40 N-m cap from 25 mm above the estimate (11 degrees of N1), contact detection, press 3 degrees past contact; compiled off until the week-7 tip bench (bench gate);
- Q1 tests: rewrite `fix_p01_late_ticks_latch_internal` and `fix_p01_slow_loop_latches_internal_and_still_sits`; new `ctrl_q1_late_rule_by_period` (6.5 ms never faults, 8 ms faults after 152 ms);
- Q2 sit-done bound (motor enable low on no progress for 500 ms, on stall limp, or 10 s after the planned arrival); Q8 `RISHA_STOP_SENSE_NC`; Q12 grace ends at each device's first answer; Q22 `limits_ext_crc32`; Q24 SIM_INPUT bits and SIM_STATUS;
- Q21: claim the brain-lost budget only after the spine refuses WHEEL_* in TALL and enforces the arc rule; then the sweep `ctrl_brain_lost_sweep_*` (from `proposals-mind/evidence-ctrl/test_ctrl_revc.cpp`): every allowed case at 5, 6, 7 ms at or under 1,400 ms.

**Must pass:** every ctest, `host_smoke.py` PASS, and the gen_headers negative test (a `limits.json` with `env_h2_max_base_cdeg` 3300 against the patched spec stops the build). Also, before the week-7 edge bench (re-check G4):
- **the single-gap limit comes from the spec:** `gen_limits.py` writes `realtime_controller.loop_timing.max_single_gap_ms` (10) into `limits.json`, the generated header carries it, `controller.cpp` faults on a gap above that constant (today it types `gap > 2u * kTickMs`), and `gen_headers` compares it with the spec: a `limits.json` with 15 against the spec's 10 stops the build;
- **the 10 ms cliff read schedule is written and tested:** each of the six cliff sensors is read on the first tick at or after its 10 ms mark (today the firmware reads them every second tick), with a ctest that drives uneven ticks of up to 10 ms and shows no mark skipped and edge-to-brake at or under the spec's 55 ms.

## 8. Brain (owner: brain team)

```sh
patch -p1 < design/rev-c/proposals-mind/poses_brain.diff     # two brain tests read the envelope from limits.json
patch -p1 < design/rev-c/proposals-mind/expressions.diff     # brain and persona expression data, persona test
cd brain && python3 -m pytest -q tests && cd ..
```

**Run (`logs/brain_patch.log`, `logs/brain_pytest.log`):** both patches exit 0; pytest **53 failed, 1078 passed**. Reasons (from the assertion lines): 26 revision B speeds written into frames (`speed_mm_s` / `v_mm_s` 200 or 250 outside the new catalogue range); 8 limits checksums pinned to the revision B table; 11 envelope vectors from the stale `vectors.json` (step 6); the rest quote revision B figures (speed tuple (250, 200, 50, 65), reverse -30 cm against the new -20, yaw 32 against 25 in the slow pace). Brain team: update the tests to read `limits.json`; regenerate after step 6.

**Re-run on today's official brain (final-fix lane, 2026-12-15, `scratchpad/revc/final-fix/logs/q_brain_patch.log`, `q_brain_pytest.log`; final audit F11):** both patches still exit 0; pytest **56 failed, 1167 passed** (the brain team has added tests since 2026-12-05). The 53 tests that failed on 2026-12-05 all still fail, for the same reasons. 3 more fail: `test_round4_fixes8.py::test_g4_no_model_come_here_with_a_lost_answer` (two cases, new since 2026-12-05) waits for the body to pass 150 mm/s, a revision B speed that the revision C catalogue never reaches (measured speed 0.0); `test_round4_fixes4.py::test_r1_r2_the_hold_decision_and_the_list_check_on_5000_characters_are_fast` took 7.0 s against its 5 s limit on the shared machine (a timing test, not a design figure).

**Brain work not written (brain team):**
- `go` speeds 0.15 / 0.18 m/s; slow pace fixed at 0.075 m/s (Q14; reverse 25, yaw 25 on the spot, 15 in an arc); `go.distance_cm` plain range "-20..100"; reverse -20 cm at most and only as a retrace; `go` refused while seated or tall, `go_to` stands first; send combined v and yaw only inside the arc rule; six `cliff_mm` entries and a spoken name for the side row; REVERSE_NOT_RETRACE and ERR_POSTURE handling; `knock_time_s` from the new profile; no TALL in slope mode; yaw and tuck read from `limits.json` (50 deg/s, -38 degrees).
- Q22 `link.py` compares `limits_ext_crc32`; on a mismatch every motion tool is refused.
- Q25 house classes per entity, the guest switch, the three refusal lines; Q26 confirmation by crown hold or phone (spoken yes only for forget); Q17 money fields on whole names, table read-only; Q13 retention 90 / 7 / 30 days and messages 7, undo never under 7; Q15 remove `developer_switch`; Q18 remove `--local-console`, remote camera only from a crown hold, shutter chime; Q31 `leave_message` and `forget_me` for guests; Q19/Q23 load `persona/expressions.json` instead of the brain's own copy.

**Check by eye:** `python3 examples/quickstart.py` stands, glides and sits, and does not drive in tall.

## 9. Persona (owner: persona team)

```sh
cd persona && python3 validate_expressions.py && python3 check_skills.py && python3 -m pytest -q tests && cd ..
```

**Run (`logs/persona_*.log`):** `validate_expressions.py` PASS, `check_skills.py` PASS; pytest **1 failed, 74 passed**: `test_review_fixes.py::test_i13_r7b_manifest_verifies_and_catches_a_planted_change`, because `expressions.json` changed (step 8) and the frozen manifest hash did not. Persona team: re-freeze the manifest.

**Re-run on today's official persona (final-fix lane, 2026-12-15, `logs/q_persona.log`; final audit F11):** `validate_expressions.py` exit 0, `check_skills.py` exit 0; pytest **1 failed, 86 passed** (12 tests added since 2026-12-05); the one failure is the same manifest test.

**Persona work not written:** expressions or skills that drive in tall, back away freely, turn faster than 50 deg/s or rise to TALL on a slope; the knock clip timing; Q26 lines (`CHARACTER.md` 191 and 338, `skills/home-control/SKILL.md` 19 and 21, `skills/agent-concierge/SKILL.md` 21 and 30); Q13 `PRIVACY.md` rows 21 to 23 and `memory/README.md` line 56; Q31 guest calls; Q18 the chime; Q20 the box text in `evals/run.py`; the week-12 film script (set down at or short of the edge, decision 23).

## 10. Integration (owner: integration owner)

```sh
RISHA_WORK=/tmp/risha-int integration/run_all.sh      # reuses the firmware build in $RISHA_WORK/build; about 20 minutes
```

**Run (`logs/integration.log`):** exit 1.
- Passed: the build (reused), the brain quickstart against the C++ host, and the brain-lost timing through the whole stack, 20 straight and 20 turning.
- **Brain-lost timing:** `brain_lost.py` still drives in TALL at 0.18 m/s (the revision B scenario; the spine does not refuse wheels in TALL yet). Straight: max 1,423.4 ms; turning at the yaw cap: max 1,409.5 ms. Both are inside the 1,500 ms deadline but over the 1,400 ms (100 ms detection + 1,300 ms budget) the brain-side part claims. The spec says so: the budget holds only once the spine enforces the travel poses and the arc rule (firmware step 7, Q21).
- Failed, each for a reason above: ctest, host smoke, the protocol scenarios (stale `vectors.json`), the protocol, persona and brain package tests, the brain test count in README/VERIFICATION, the integration tests (8 failed, 40 passed on each controller: the pinned limits checksum, revision B 200 mm/s frames, and two head-pitch tests against the revision B `collision_free.json`), `cross_check.py` (one FAIL: brain expression frames at H2 -25 and -28 outside the revision B collision-free range -20 to 22.5), and the differential test.

**Integration work not written:** `collision_free.json` H2 -2800..2900, revision "C"; `cross_check.py head_pitch` compares the brain's revision B pitch only while the spec revision starts with "B"; `e2e/run_e2e_revb.py` uses `collision_free.json` only when the revisions match; `brain_lost.py` drives standing at 0.18 m/s, arcs and spins at the revision C caps, plus "tall, not moving", and warns above 1,400 ms; the second checksum's coverage; the Q24 differential scenarios; `cross_check guest_house_controls`, `confirm_question`, `guest_memory` (SEC.md). **Must pass:** `cross_check.py` with no FAIL; `brain_lost.py` 20 runs standing and 20 turning under 1,400 ms.

## 11. Close the SPEC_ISSUES files (each owner)

In each package's `SPEC_ISSUES.md`, mark each entry resolved by revision C with its `CHANGES.md` row (for example "resolved in revision C, C-21"; brain-side rows C-81 to C-120). The text lane's table in `proposals/TEXT.md` maps issues to patch operations.

## 12. Finish (owner: the lead)

```sh
cd design && python3 budgets.py && cd ..          # still PASS (583 PASS); 5 warnings, or 4 once decision 19 is recorded
rm design/spec.revB.json design/MASTER_SPEC.revB.md design/budgets.revB.py protocol/limits.revB.json
```

Keep `design/rev-c/` as the record: CHANGES.md, evidence/, merge/, proposals/, proposals-mind/ and tools/.

## To change revision C later

Every spec change is a patch; derived values come from tools. Edit the tool or the lane patch, then rebuild from the official revision B spec, in this order:

```sh
cd design/rev-c
python3 tools/apply_patch.py ../spec.revB.json merge/revc.patch.json spec.json
python3 tools/apply_patch.py spec.json proposals/reconcile.patch.json spec.json
python3 tools/apply_patch.py spec.json proposals/auditfix.patch.json spec.json
python3 tools/apply_patch.py spec.json proposals/closeout.patch.json spec.json
python3 tools/apply_patch.py spec.json proposals-mind/mind.rebased.patch.json spec.json
python3 tools/apply_patch.py spec.json proposals/final.patch.json spec.json
python3 tools/apply_patch.py spec.json proposals/finalfix.patch.json spec.json
python3 tools/merge_master.py spec.json MASTER_SPEC.md --report merge/merge_master.log
python3 tools/changed_paths.py ../spec.revB.json spec.json changed_paths.json proposals/mech.patch.json proposals/dyn.patch.json merge/text.rebased.patch.json merge/merge.patch.json proposals/reconcile.patch.json proposals/auditfix.patch.json proposals/closeout.patch.json proposals-mind/mind.rebased.patch.json proposals/final.patch.json proposals/finalfix.patch.json
python3 budgets.py --save
python3 tools/make_founder_page.py spec.json FOUNDER_DECISIONS.md && python3 tools/make_founder_page.py --check spec.json FOUNDER_DECISIONS.md
```

A change to a privacy or security value is a founder or security-lane decision. `budgets.py` pins every value under the 120 privacy and security parts of the spec it lists in `PRIVACY_PARTS` (since 2026-12-17, body check B1; before, 15 texts): change `APPROVED_PRIVACY_TEXT` (the 15 texts of CHANGES.md K-22) or `APPROVED_PRIVACY_VALUES` (every other value) in the same change, or budgets fails. A new part of the spec must be added to `PRIVACY_PARTS` or, with its reason, to `PRIVACY_NOT_COVERED`. Decision 29's owner maximum is also tied to `APPROVED_OWNER_LONGEST_DAYS` (365 / 30 / 90 days; B2). Details: `apply/design/REPORT.md`, section of 2026-12-17.

The tools that build the patches:
- `tools/build_merge_patch.py` (merge lane), `tools/build_reconcile_patch.py` and `tools/add_derived.py` (reconcile), `tools/build_auditfix_patch.py` (audit fix), `tools/build_closeout_patch.py` (close-out);
- `tools/build_mind_rebase.py <spec after patch 4>`: re-bases `proposals-mind/mind.patch.json` by content (decisions D1 to D6 in the tool, log in `proposals-mind/evidence-final/rebase_final.json`). If an "old" value it does not expect has moved, it does not force it: decide the content in the tool and re-run;
- `tools/build_final_patch.py <spec after patch 5>`: open decisions 34 to 37, figures read from the spec;
- `tools/build_finalfix_patch.py <spec after patch 6>`: the final audit's spec fixes (F1, F5, F7, F9, F10, decision 38), every figure computed from the spec;
- `tools/make_founder_page.py`: `FOUNDER_DECISIONS.md` from the spec; `--check` lists any figure on the page not found in spec.json, and (final audit F8) rebuilds the page and requires it to equal the file byte for byte; that rebuild is the real guard.

Each was re-run on the rebuilt chain and gave its patch byte for byte (`evidence/FINAL.md`).
