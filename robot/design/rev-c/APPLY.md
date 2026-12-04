# Putting revision C in place

These are the steps, in order, to replace revision B with revision C and regenerate every package.

- Run them only after the founder decisions in `FOUNDER_DECISIONS_REVC.md` are taken. Decision 19 (the keel) needs the lead as well.
- Run them only when no other builder is reading `design/spec.json`.
- Paths are relative to `robot/`.
- "Py-cad" is the Python environment with CadQuery. "Py-sim" is the one with MuJoCo.
- Nothing here has been tested on hardware.
- I ran only these steps, on scratch copies or as dry runs: step 1's budget check (in `design/rev-c`), the two `patch --dry-run` commands (both apply cleanly), and step 4's generator (read-only, output to scratch).
- Do not commit until every step's expected result is met, or the difference is written down.

## 0. Freeze and back up

```sh
git status                                   # clean tree, nobody else building
cp design/spec.json      design/spec.revB.json
cp design/MASTER_SPEC.md design/MASTER_SPEC.revB.md
cp design/budgets.py     design/budgets.revB.py
ls design/spec.revA.json                     # must stay: budgets.py compares the keel with it
```

## 1. Design files

First, set the revision label to the adopted one. The candidate's label reads "C (candidate, not adopted: ...)". Change it to plain "C" in both files:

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
```

Before running `merge_master.py`, edit its two hard-coded "candidate" texts (the "## Revision C (candidate, ...)" heading near line 83 and the "Version 1.3, revision C candidate" header near line 138) to say adopted, then check that `MASTER_SPEC.md` no longer says "candidate" in its header.

```sh
cp design/rev-c/spec.json       design/spec.json
cp design/rev-c/MASTER_SPEC.md  design/MASTER_SPEC.md
cp design/rev-c/budgets.py      design/budgets.py
cd design && python3 budgets.py --save && cd ..
```

**Expected:** `RESULT: PASS (no failures; 4 warnings)`. The warnings:
1. Wade over brief 02's 2.5 kg guidance.
2. STS3250 at 12.6 V unconfirmed.
3. The bill hides the camera's view below 12 degrees.
4. The keel P1 change is awaiting approval.

The report's mass line reads 2515 g design and 2372 g roll-up. The "keel interface" line must say "0 of revision A's values changed outside the listed revision C change". This check now runs in `design/`; in revision B it was silently skipped there.

**Clearing warning 4 after the lead approves decision 19:**
- In `design/budgets.py`, rename `REVC_KEEL_CHANGES_AWAITING_APPROVAL` to `KEEL_CHANGES_APPROVED`.
- Change the WARN line to an INFO note that names the approval: who approved it, and the date.
- Record the approval in `spec.json` `decision_log`, and remove decision 19 from `open_decisions`.
- Budgets then shows 3 warnings.
- Do not widen the set. Any other keel change must still FAIL.

## 2. CAD (mech lane's `proposals/mech_cad.diff`)

```sh
patch -p1 --dry-run < design/rev-c/proposals/mech_cad.diff     # checked: all 11 files apply cleanly
patch -p1           < design/rev-c/proposals/mech_cad.diff
```

The diff changes `cad/params.json`, `risha_cad/{body,core,duck,glide,model}.py`, `keepout.py`, `margin.py` and `tip.py`. It also adds `cliff.py` and `wade_keel.py`.

Make three merge-lane changes on top of it. They are not in the diff.

1. **Remove the mech lane's trial cliff pod.**
   - In `cad/params.json`, set `glide.cliff_trial_pair` to `null`.
   - The pod sits in front of the bow sensors' 25 degree cone (25.5 mm3 inside it). The bow sensors stay at (100, +/-84, 24) mm. See CHANGES.md R-7.
2. **Cut a sight window in each fender** for the bow sensor's cone.
   - The fender now puts 112.7 mm3 inside the cone (`evidence/mech/json/cliff-study.json`).
   - After the cut, `python cliff.py` must report the bow cones clear sitting, standing and tall.
3. **Draw the side outriggers.**
   - Add a bracket carrying `cliff_side_left` and `cliff_side_right` at (80, +/-96, 12) mm, from the hull beside each drive wheel. Take the clear envelope in `cliff.py` as the guide.
   - Then read the new width and mass. Correct `envelope_mm.width` (204 is an estimate) and the cliff part's 5 g allowance if they differ by more than 2 mm or 2 g. Rerun step 1's budgets after any change.

```sh
cd cad && python build.py && python check.py && python expressive.py && python cliff.py && python tip.py && python margin.py && cd ..   # Py-cad
KO_MARGIN=2 python cad/keepout.py check     # long: about 30 min on one core; KO_PART=i/3 splits it
python cad/wade_keel.py                     # the Wade side of the new keel pattern
```

**Expected (from the mech lane's runs on the mech patch alone, `evidence/mech/CHECK_REPORT.md` and `logs/`):**
- check 32 PASS, 1 WARN (the combined N1 x N2 workspace map, as in revision B), 0 FAIL;
- "8 mm driver can reach each keel screw: blocked by none";
- 68 parts, 0 invalid;
- heights 308.8 / 315.6 / 318.1 mm;
- `tip.py` 21.50 / 24.39 / 21.89 degrees (sitting / standing / tall);
- `margin.py` H2 free from -36 to +41 degrees;
- keepout with a 2-degree margin: 0 of 9828 cells blocked;
- all expressive poses free.

**The envelope line will change.** It compares the model's width with the spec. Until the outriggers are drawn, the model is 176 mm against 204 in the spec, and the line WARNs (-28 mm). With the brackets drawn, it should PASS.

**Check by eye:**
- `python render.py underside cutaway_left`: four keel screws reachable from below;
- the boost board lies across the hull;
- the fan is the low-profile one;
- the speaker is smaller.

Then regenerate `print_guide.py` / `PRINT_GUIDE.md`, and update `cad/SPEC_ISSUES.md`, `README.md` and `VERIFICATION.md`.

## 3. Drawings

```sh
sed -i 's/"revision": "B"/"revision": "C"/' drawings/layout.json
cd drawings && python make_all.py && python check.py -v && cd ..      # Py-cad
```

**Expected:** 15 sheets, check PASS (the title-block revision is "C").

Sheets whose numbers change:
- keel plates and keel pattern: front screws at (40, +/-8), `y` 16 front / 50 rear;
- neck: N1 floor -46, N1 + N2 106, tuck -38;
- head: H2 axis x 34, H3 axis z 240, 36 mm speaker, mic board 56 mm, head 118.6 mm across the eyes;
- general arrangement: width 204 over the outriggers, six cliff sensors, side cliff positions, fender window;
- tail: T1 z 109.5;
- the parts list: fenders 19 g, cliff sensors 6 + 5 g.

Check by eye: the plan view shows the two outriggers.

## 4. Protocol limits, messages and vectors

**Code change needed first (described here, not supplied as code).**

1. `protocol/gen_limits.py` stops on the knock sentence. It reads the approach with `last (\d+) mm`, and the profile now says "bill tip 25 mm above". The merge lane tested replacing that pattern with `bill tip (\d+) mm above` (private copy). Everything else then generates. A decision note in the generator still writes "0.48 N-m" by hand: read it from `knock.n1_cap_Nm`.
2. `wheel_modes.reverse.yaw_rate_dps` comes out as 50. It must be 0 (`wheels.reverse_rule`: heading held, no yaw while reversing).
3. Add the new fields from the spec:
   - arc rule (`wheels.arc_rule`);
   - slope mode (`wheels.slope_mode`);
   - retrace rule and back-off (`wheels.reverse_rule`, `cliff.backoff_max_mm`);
   - travel poses (`wheels.travel_poses`);
   - knock surface tolerance (`knock.surface_tolerance_mm`);
   - side expected floor (`cliff.expected_floor_distance_mm.side`).
4. **Wire format.**
   - The `cliff_mm` arrays and the `cliff_sensors` bit field grow from 4 to 6 (bow L, bow R, stern L, stern R, side L, side R).
   - Add the stop reason CLIFF_SIDE and the refusal REVERSE_NOT_RETRACE.
   - WHEEL_* is refused in TALL with ERR_POSTURE.
   - An optional SLOPE_MODE status flag.
   - This is a protocol minor version step. The text lane's "no wire change" holds only for its own patch.
5. Update PROTOCOL.md:
   - section 8.5: floor tolerance "the smaller of 10 mm and 3%";
   - the cliff section: six readings;
   - the wheel section: standing only, retrace, arcs, slope mode.

```sh
cd protocol
python3 gen_limits.py && python3 gen_messages.py && python3 gen_vectors.py
python3 -m pytest -q tests
cd ..
```

**Expected changes in `limits.json`** (this session's run of the private copy, `scratchpad/.../work/limits_revc.json`):

| Limit | Revision B | Revision C |
|---|---|---|
| wheel_speed_fwd_mm_s | 200 | 150 |
| wheel_speed_fwd_confirmed_mm_s | 250 | 180 |
| yaw_rate_dps | 65 | 50 |
| env_n1_min_cdeg | -4800 | -4600 |
| env_n1_n2_sum_max_cdeg | 11000 | 10600 |
| tuck N1 | -4000 | -3800 |
| knock_approach_cdeg | 400 | 1000 |
| knock_n1_torque_permille | 163 | 136 |
| worst reflex sit | 1283 ms | 1248 ms |

Tests that quote revision B numbers fail until updated: 200 / 250 mm/s, 65 deg/s, the 4-entry `cliff_mm`, and the limits CRC. Update them to read the generated constants.

## 5. Firmware limits

```sh
B=/tmp/risha-fw; cmake -S firmware -B $B && cmake --build $B -j && (cd $B && ctest -j3)
python3 firmware/tools/host_smoke.py --port 27199     # with the host build running
```

Regenerate the headers from the new `limits.json`. Update the limits CRC constants in `test_vectors` and `test_link`.

New behaviour to add, each with a test:
- two more cliff reads (multiplexer channels 5 and 6) in the 100 Hz loop, and the side expected-floor row (12.0 / 33.8 / 53.0 mm);
- the retrace log and allowance: at most 200 mm, heading within 3 degrees, the clearing events; refuse any other reverse;
- the arc limiter: 30 deg/s, faster wheel at the cap;
- slope mode on R24, with hysteresis 2.0 deg / 200 ms on and 1.5 deg / 500 ms off; 0.12 m/s, 30 deg/s, brake 1.8 m/s2 on every path, no boost;
- WHEEL_* refused in TALL;
- knock: 0.40 N-m cap from 25 mm above the estimate; N1 contact detection; press 3 degrees past the measured contact;
- the no-allowance back-off compiled off until the week-7 bench is recorded;
- envelope N1 -46, N1 + N2 106; tuck -38.

**Expected:** every existing test passes after the constants change, the new tests pass, and the host smoke test PASSes.

## 6. Simulation (dyn lane's `proposals/dyn_sim.diff`)

```sh
patch -p2 --dry-run < design/rev-c/proposals/dyn_sim.diff      # checked: 5 files apply cleanly
patch -p2           < design/rev-c/proposals/dyn_sim.diff
cd sim && ./run_all.sh && cd ..                                                    # Py-sim; MUJOCO_GL=egl
cd sim && python exp_revc.py && python derive_dyn.py results/derived_dyn.json && python plot_revc.py results/edge_margins.png results/spin.png && cd ..
```

- The diff changes `exp_glide.py` and `media.py`. It adds `exp_revc.py`, `derive_dyn.py` and `plot_revc.py`.
- The model reads `design/spec.json` at run time, so it picks up the mech lane's joint and sensor positions (H2, H3, T1, depth sensor, side cliff sensors).
- **Order:** step 1 (spec) must be done before this step.
- `exp_revc.py` with no argument runs every job. It is long: run it alone, at low priority.

**Expected:**
- models 2515 g (Glide), 2372 g (roll-up), 2640 g (Wade);
- `derive_dyn.py` output equal to `design/rev-c/evidence/dyn/derived_dyn.json`:
  - forward 15.5 mm;
  - depth fault at 0.18 m/s 12.7 mm;
  - retrace reverse 17.5 mm;
  - arcs 18.0 mm;
  - spin 14.8 mm level, 12.9 mm on slopes;
  - brake margin 2.48;
  - held-slope first failure 14.0 / 12.0 / 9.25 degrees at friction 0.5 / 0.4 / 0.3;
  - knock forces 7.81 N held, 8.14 N impact.
- Any difference over 0.5 mm or 0.05 must be explained before going on.

**Check by eye:** `edge_margins_revB_vs_revC.png` has every revision C bar right of the 10 mm line.

## 7. Brain

```sh
cd brain && python3 -m pytest tests -q && cd ..
```

Update:
- the `go` speeds: 0.15 / 0.18 m/s; pace halves them;
- reverse: -20 cm at most, and only as a retrace;
- `go` refused while seated or tall; `go_to` stands first (lowers from tall, 0.66 s);
- `body.py`: send combined v and yaw only inside the arc rule, or split turns from straight moves;
- body state: six `cliff_mm` entries, and a spoken name for the side row;
- new refusal handling: REVERSE_NOT_RETRACE, and ERR_POSTURE for wheels in TALL;
- `knock_time_s` from the new profile (about 0.6 s longer per knock);
- the yaw and tuck limits are read from `limits.json` (50 deg/s, -38 degrees).

**Expected:** every test passes after the tests quoting revision B numbers are updated.

**Check by eye:** `python3 examples/quickstart.py` stands, glides and sits, and does not drive in tall.

## 8. Persona

```sh
cd persona && python3 validate_expressions.py && python3 check_skills.py && python3 -m pytest tests -q && cd ..
```

Change:
- any expression or skill that drives in the tall pose, backs away freely, or turns faster than 50 deg/s;
- the tuck N1 to -38 in `persona/expressions.json` and `brain/risha_brain/data/expressions.json`, where it is stored;
- the knock clip timing;
- the week-12 film script: set down at or short of the edge (decision 23).

**Expected:** all PASS.

## 9. Documentation

```sh
cd docs && python3 bom.py && python3 gen_risks.py && python3 check_docs.py && cd ..
```

**Expected:** `RESULT: PASS`, after fixing the hand-written documents where `check_docs.py` flags them:
- design mass 2515 g;
- top speed 0.18 m/s (0.15 without floor confirmation);
- turning 50 deg/s;
- six cliff sensors;
- width 204 mm over the outriggers;
- prototype BOM USD 1,376.84 and first-unit budget USD 1,580;
- side tip 21.7 degrees;
- fall energy 18.5 J;
- the new decisions 19 to 23 with their decide-by dates.

Check that no AI model name or identifier appears in any document.

## 10. Close the SPEC_ISSUES files

- In each package's `SPEC_ISSUES.md`, mark each entry resolved by revision C with its CHANGES.md row (for example "resolved in revision C, C-21").
- Where a lane listed the entry in its proposal, give the issue id.
- The text lane's table in `proposals/TEXT.md` maps each issue to its patch operation.

## 11. Finish

```sh
cd design && python3 budgets.py && cd ..          # still PASS; 4 warnings, or 3 once decision 19 is recorded (step 1)
rm design/spec.revB.json design/MASTER_SPEC.revB.md design/budgets.revB.py
```

Keep `design/rev-c/` as the record: CHANGES.md, evidence/, merge/ and tools/.

**To change revision C later:**
1. Edit `tools/build_merge_patch.py` (or a lane patch).
2. Rebuild from the official revision B spec:
   ```sh
   python3 tools/apply_patch.py ../spec.revB.json merge/revc.patch.json spec.json
   ```
   `merge/revc.patch.json` holds all 194 operations. To rebuild the merge lane's own part, apply the mech, dyn and re-based text patches in turn to a scratch spec, then run `tools/build_merge_patch.py <that spec> merge/merge.patch.json`.
3. Then run `python3 tools/merge_master.py spec.json MASTER_SPEC.md --report merge/merge_master.log`, `python3 tools/changed_paths.py ../spec.revB.json spec.json changed_paths.json proposals/mech.patch.json proposals/dyn.patch.json merge/text.rebased.patch.json merge/merge.patch.json` and `python3 budgets.py --save` from `design/rev-c`.
4. Repeat from step 1.
