# Putting revision B in place

Ordered steps to replace revision A with revision B and regenerate every package. Run them only when no
other builder is reading `design/spec.json`. Paths are relative to `robot/`. "Py-sim" is the Python
environment with MuJoCo; "Py-cad" the one with CadQuery (they can be the same). Nothing here has been
tested on hardware. Steps 4 and 5 were tried on scratch copies; the result is in `evidence/apply-trial.txt`.

Do not commit until every step's expected result is met or the difference is written down.

## 0. Freeze and back up

```sh
git status                                   # clean tree, nobody else building
cp design/spec.json design/spec.revA.json    # keep revision A beside it until step 10 passes
cp design/MASTER_SPEC.md design/MASTER_SPEC.revA.md
```

## 1. Design files

```sh
cp design/rev-b/spec.json       design/spec.json
cp design/rev-b/MASTER_SPEC.md  design/MASTER_SPEC.md
cp design/rev-b/budgets.py      design/budgets.py
cd design && python3 budgets.py --save && cd ..
```

Expected: `RESULT: PASS (no failures; 3 warnings)`: Wade over brief 02's 2.5 kg guidance, STS3250 at
12.6 V unconfirmed, the bill hiding the camera view below 12 degrees. Every prose check (section 7 of the
report) passes at FAIL level. Check by eye: the report's mass line reads 2505 g design, 2360 g roll-up.

## 2. CAD

```sh
for f in check.py params.json expressive.py risha_cad/core.py risha_cad/duck.py risha_cad/export.py risha_cad/kin.py; do
  cp design/rev-b/cad/$f cad/$f; done
sed -i 's|os.path.join(CAD_DIR, "..", "spec.json")|os.path.join(CAD_DIR, "..", "design", "spec.json")|' cad/risha_cad/core.py
cd cad && python build.py && python check.py && python expressive.py && cd ..   # Py-cad
```

(`diff -rq cad design/rev-b/cad -x out -x __pycache__` lists the changed sources first; copy any other
file it names.) Then `python keepout.py check` (about 30 minutes on one core; `KO_PART=i/3` runs a third of the cells, three can run side by
side). Also regenerate `print_guide.py` / `PRINT_GUIDE.md`, and update `cad/SPEC_ISSUES.md`, `README.md` and `VERIFICATION.md`
for the revision B results (see step 11).
Expected: 67 core parts plus the Wade parts, 0 invalid solids; check 22 PASS, 1 WARN (the
combined N1 x N2 workspace map over the full clamped ranges; the spine's envelope keeps normal-build targets out of the
blocked cells), 0 FAIL; 15 of 15 expressive poses free; keepout check PASS (see `design/rev-b/evidence/final/`). The Wade model is rebuilt here
for the first time since part 1 (revision B ran `--no-wade`): read its height and mass lines and correct
`undercarriages.wade.envelope_with_duck_mm` if they differ from 465 / 406 mm. Check by eye with
`python render.py side_left hero_three_quarter_front cutaway_left`: same duck; head a little longer at the
back; nothing sticks out of the head in the cutaway.

## 3. Drawings

```sh
cd drawings && python make_all.py && python check.py -v && cd ..     # Py-cad, about 20 s
```

Expected: 15 sheets, check PASS. Sheets whose numbers change: head (repacked, 130 mm long), neck
(N2 at (23.6, 173.9), N1 at z 113, ranges), hip (range -14 to +35, tall 33), bill (silicone cap), keel
connector layout (now in the spec), power block diagram (e-fuse on the Pi branch, charger power-good to
GPIO 7), dock profile (16 degree ramp). Update the notes for drawings issues 1-10 and 13-14 (now in the
spec); issues 11 and 12 stay as notes. Check by eye: the hub motor shows 260 g in the parts list.

## 4. Protocol limits, messages and vectors

```sh
cd protocol
python3 gen_limits.py && python3 gen_messages.py && python3 gen_vectors.py
python3 -m pytest -q tests
cd ..
```

Code change needed first (described here, not supplied as code): `gen_limits.py` builds `poses.knock_cdeg` from revision A's prose rule (N1 at its
limit, N2 45, H2 down); make it read `expressive_poses_deg.knock` (N1 72, N2 52, H2 32) and add the knock
profile (`safety_limits.knock`: final 10 mm at N1 10 deg/s, press 3 degrees, held 8 N, impact 12 N), the
floor-confirmation rule (`safety_limits.wheels.floor_confirmation`), the slope rule (7 degrees for 0.5 s),
the posture and reflex rates (29.5 and 45 deg/s) and the brake rule as new fields. After the audit also: the wheel yaw cap
90 -> 65 deg/s (`safety_limits.wheels.yaw_rate_deg_s`); the neck and head envelope
(`safety_limits.neck_head_keepout.envelope_deg`) as a table the spine checks on every JOINT_MOVE for N1, N2, H1, H2, H3 in a
normal build, with a new refusal code OUT_OF_ENVELOPE; preen_left and preen_right as POSTURE sequences beside tuck and knock;
and the identity-chip layout (`realtime_controller.identity_chip_layout_proposed`, CRC-32) in place of the CRC-16 layout in
PROTOCOL.md section 17.

Expected after `gen_limits.py` (trial): hips speed cap 90 -> 60 deg/s; forward floor-confirmed 350 ->
250 mm/s; reverse 100 -> 50 mm/s; N1 max 83 -> 73, N2 max 118 -> 88, H2 -28..33, H3 -18..18, hips min -12
(degrees, soft); tall 35 -> 33; tall bow cliff trigger 90.1 -> 88.2 mm; worst reflex sit 1133 -> 1083 ms.
The trial run of `pytest` gave 202 passed, 5 failed: each is a revision A number written into a test or
into PROTOCOL.md (350 mm/s, hip 35, tall floor distance 90.1, a 290 mm/s test frame now above the 250
range). Update those tests and PROTOCOL.md sections 8 and 11 until all pass. Check by eye: PROTOCOL.md's
cliff section names two readings 10 ms apart and the 45 ms worst case.

## 5. Firmware limits

```sh
B=/tmp/risha-fw; cmake -S firmware -B $B && cmake --build $B -j && (cd $B && ctest -j3)
python3 firmware/tools/host_smoke.py --port 27199     # with the host build running
```

The trial build (against the regenerated protocol) built cleanly; 69 of 78 tests passed. The 9 failures and
what to change:

- `test_vectors.k8_limits_crc32`, `test_link.s4_hello_ack_report_and_version`: the limits CRC constants change
  with the table; update them.
- `test_safety.wheel_speed_capped_without_floor_confirmation`, `wheel_speed_floor_confirmed_cap`,
  `wheel_reverse_capped`, `heartbeat_loss_sits_within_1500ms_from_tall`: written for 350 and 100 mm/s;
  use the `lim::` constants.
- `test_safety.thermal_sit_aborts_and_sits`, `test_state_machine.table_holds_every_tick...`, `test_soak...`:
  the invariant checker caps the hip speed at the thermal SLOW value (60 x 0.5 = 30 deg/s) while reflex
  sits run at 45 deg/s. The spec says reflex sits are not slowed
  (`safety_limits.brain_heartbeat.reflex_sits_and_thermal_slow`), so the checker must allow 45 deg/s for a
  reflex sit at any thermal step. Do not slow the reflex sit: at 30 deg/s the tall-to-sit time is 1.76 s,
  over the 1.5 s deadline.

New firmware behaviour to add (after the audit): the identity chip read with CRC-32 as `keel_interface.identity_chip`
says (the trial firmware uses CRC-16 and must change; `test_vectors` and the identity tests change with it); the neck and head
envelope check before a JOINT_MOVE is accepted without the jumper; the 65 deg/s yaw cap. Also: two-reading cliff confirmation and NO_FLOOR; floor-confirmation rule from
the depth sensor; slope stop; knock profile; stop-button sense latch; brake rate cap on every path with
the 0.2 s ramp for planned stops; Wade recognised and never driven. Expected at the end: 78 of 78 (plus the
new tests) and the host smoke test PASS.

## 6. Simulation

```sh
for f in exp_glide.py gen_mjcf.py make_report.py media.py report_text.py README.md tests/*.py; do cp design/rev-b/sim/$f sim/$f; done
sed -i 's|HERE.parent / "spec.json"|HERE.parent / "design" / "spec.json"|' sim/gen_mjcf.py
cd sim && ./run_all.sh && cd ..       # Py-sim; MUJOCO_GL=egl; about 3 minutes
```

Expected: models 2505.0 g (Glide), 2360.0 g (roll-up), 2640.0 g (Wade); tests 15 passed; SIM_REPORT.md
matching `design/rev-b/evidence/final/sim-claims-table.md` (row counts there; the disagreements are explained in
CHANGES.md part 2 and the "After audit" section). The new `spin_edge` experiment (turn on the spot beside a desk edge)
gives a worst margin above 10 mm at the 65 deg/s cap. Check by eye:
`results/cliff.png` (every revision B bar right of the 15 mm line except reversing, 10.1, and the
depth-fault case, 17.5; the two 0.35 m/s bars left of zero); `results/sit_stand.png` (title "60 deg/s cap").

## 7. Brain

```sh
cd brain && python3 -m pytest tests -q && cd ..
```

The brain reads `design/spec.json` and `protocol/limits.json`. Update: the go speeds (0.20 / 0.25 / reverse
0.05 m/s) and pace (slow = half the cap), go refused while seated, go_to stands first, knock limits and
surface rule, look speeds while a person speaks (60 / 48 deg/s), express state map, light pattern names,
argument defaults (`body_tools_defaults`), policy defaults (`brain.policy_defaults`: spend cap USD 30, see
the founder decision; quiet hours 22:00-07:00; confirmation 30 s), hooks failing closed, connection loss
12 s, heartbeat gaps under 80 ms. Expected: every test passes after the tests that quote revision A
numbers are updated (the README count is 362). Check by eye: `python3 examples/quickstart.py` stands,
glides and sits.

## 8. Persona

```sh
cd persona && python3 validate_expressions.py && python3 check_skills.py && python3 -m pytest tests -q && cd ..
```

Change the "working" frames in `persona/expressions.json` and `brain/risha_brain/data/expressions.json` from H2 -31 to
H2 -28 (the new clamp is -28; -31 would be clamped or refused) and play them as the preen_left posture, or keep them as
JOINT_MOVE frames at the neutral neck (H1 110, H2 -25 / -28 are inside the envelope, checked in `cad/keepout.py`).
Change the Joy wag to 3 Hz, +/-20 degrees and drop the hip bounce; add the Arabic gender rule from
`expression_rules`; the knock clip uses the new pose and profile. Expected: all PASS, no warnings about the
tail cap.

## 9. Documentation

```sh
cd docs && python3 bom.py && python3 gen_risks.py && python3 check_docs.py && cd ..
```

Expected: `RESULT: PASS` after the hand-written documents are fixed where `check_docs.py` flags them:
design mass 2505 g, Wade 2640 g, hub motor 260 g, top speed 0.25 m/s, reverse 0.05 m/s, hip cap 60 deg/s,
knock 8 N held / 12 N impact, brake margin 2.38, slope rule 7 degrees, waddle and bank deferred,
decide-by dates on every founder decision, contribution at USD 1,399, founders' batch cash. Check by eye:
no model tier name or model ID appears in any document (the spec now says "the small fast model",
"the mid-size model" and so on).

## 10. Close the SPEC_ISSUES files

In each package's `SPEC_ISSUES.md` (cad, drawings, sim, protocol, firmware, brain, persona, docs), mark every entry with the
CHANGES.md row that resolves it ("resolved in revision B, row M3") or the reason it stays open (the "not resolved" lists and
the "After audit" deferrals). Entries with no row are listed in CHANGES.md "After audit", AF13.

## 11. Finish

```sh
cd design && python3 budgets.py && cd ..          # still PASS, 3 warnings
rm design/spec.revA.json design/MASTER_SPEC.revA.md
```

Keep `design/rev-b/` as the record (CHANGES.md, evidence/, tools/). To change revision B later, edit
`design/rev-b/tools/apply_part2.py` (or `apply_spec.py`), run `python3 tools/apply_spec.py`, the
simulation, `python3 tools/collect_sim.py`, `python3 tools/apply_spec.py`, `python3 tools/make_master.py`
and `python3 budgets.py` from `design/rev-b`, then repeat from step 1.
