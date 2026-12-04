# Poses lane: head range, poses and expressions (Q16, Q19, Q23)

Revision C, brain side. This lane decides how far the neck and head may move on the revision C robot. It checks every
pose, expression and skill clip against that range on the revision C 3D model, and it settles the knock.
Nothing here has run on a real robot. Every figure comes from the 3D model, the simulator or the package tests.
Each was run in a private copy of the repository.

| Q | Decision | In one line |
|---|---|---|
| Q23 | Accept with changes (founder decision F-1 with a safe default) | Keep the mechanical lane's revision C envelope. Lower the head look-up limit from 33 to 29 degrees, because inside the head the pitch and roll motors are 0.09 mm apart at 33 degrees. The same head-pitch band also applies to the spine's own poses. |
| Q16 | Accept with changes | The knock holds the head at 28 degrees (was 32). The slow, torque-capped approach starts 11 degrees of N1 before the pose (25 mm at the bill tip, measured on the model). DYN's 0.40 N-m cap and 25 mm approach win. Revision B needs no switch-off, because no revision B robot exists. |
| Q19 | Accept option (a) | "working" keeps its -25 and -28 degree head-down frames. At revision C they lie inside the band, with a 0.78 mm gap inside the head. The brain's copy, flattened to -18 and -20, goes back to -25 and -28. |
| Look clamp | Keep the brain's existing clamp; it now reads the new figures | The brain clamps every look target into the envelope read from limits.json. In 3168 test requests, none ended outside. The revision B clamp (-20 to +22.5) switches off at revision C by itself. |
| Single source | Accept | The envelope and the spine poses are written once, in the spec. One generator turns them into limits.json, and every package reads that file. persona/expressions.json is the one authored copy of the expressions. Two build-time checks stop a drift. |

Files in this folder:
- `poses.patch.json`: 19 operations. `apply_patch.py --check base.spec.json poses.patch.json` gives CHECK OK (13 set, 6 add).
- `poses_master_spec_edits.md`: edits E-1 to E-10.
- `poses_founder.md`: decision F-1.
- `expressions.diff`: persona and brain expression data, plus the persona test.
- `poses_firmware.diff`: firmware build-time checks, plus one test value.
- `poses_protocol.diff`: the limits generator.
- `poses_brain.diff`: two brain tests.
- `evidence-poses/`: tools, raw results and logs.

None of the diffs is applied to the packages. Each one dry-runs cleanly (`patch -p1 --dry-run`) on the real tree.

## Reconcile lane changes (2026-12-04)

The verifier (`POSES-verdicts.md`) marked Q23, Q16, Q19 and X1, X2, C1 to C5 change-needed. All are answered; the table is
in `MIND.md` section 3. What changed in this lane's files:
- C1: `mind_budgets.diff` (with the control lane's budget change) makes budgets.py compare the look tool with the
  envelope's H1 range and H2 band. Measured: candidate plus mind patch, unchanged budgets.py FAIL 2; with the diff PASS.
- C2: the integration item below is rewritten (not written or tested).
- C3: one knock approach figure, 11 degrees at `safety_limits.knock.approach_n1_deg`; the control lane's
  `firmware_figures` no longer carries one; the shared gen_limits regex hunk is applied once (`mind_protocol.diff`).
- C4: section 2 now says which firmware sub-cases this patch breaks and why.
- C5: `head_clearance.joint_end_stops` in the patch tells the mechanical owner: 0.44 mm at -30, 0.00 mm at +35 between
  the H2 and H3 servo cases; the H2 joint range (-30..31) or a part move is theirs to decide. Merge note for the
  mechanical owner: `CHANGES.md` C-3 "about 0.5 mm real gap at the end stops" should read "0.44 mm at -30, 0.00 mm at
  +35 between the H2 and H3 servo cases (verifier min_gap); commanded pitch is held to -28..29" (the reconcile lane
  may not edit CHANGES.md).
- Q16: tip speed 21 to 24 mm/s; held-force margin stated. The knock forces were re-run on the current candidate
  (2522 g): 7.74 N held, 8.39 N impact (was 8.42 at the older mass); the "old" value of `contact_forces_N` was
  re-based (the other team's reconcile moved 8.14 to 8.12).
- Q19: `expressions.diff` persona full_privacy note now describes the one straight move.
- X1: `poses_brain.diff` comment 11.5 (C) and docstring slope fixed.
- X2: `single_source.today` says plainly which copies still exist.
- The founder question is added to `open_decisions` in the patch.

## 1. The revision C neck and head envelope

The envelope comes from the mechanical lane (proposal P2: the pitch axis moves 3 mm aft, and the speaker is 36 mm).
This lane changes only the head pitch line. The result, written to `safety_limits.neck_head_keepout.envelope_deg`:

| Joint | Range (degrees) | Changed by this lane? |
|---|---|---|
| N1 (neck base pitch) | -46 to 73 | no |
| N2 (neck top pitch) | 10 to 60 | no |
| N1 + N2 | at most 106 | no |
| H1 (head turn) | -148 to 148 | no |
| H3 (head roll) | -18 to 18 | no |
| H2 (head pitch) | from -28 up to 29 - 0.175 x \|H1\| - \|H3\| / 2 | yes. Was up to 33 - \|H1\|/5 - \|H3\|/2. Paths: `H2` [-28,29], `H2_max_base` 29, `H2_per_abs_H1` 0.175. |

Points on the new H2 line:
- Head facing forward: up to 29 degrees.
- Head turned 90 degrees: up to 13.25.
- Head turned fully round (148 degrees): up to 3.1, so a level head is still possible.
- With roll, the line drops a further 1 degree for every 2 degrees of roll.

**Why 29 and 0.175.** The mechanical lane checked the 3D model with the CAD contact rule. That rule counts a touch
only when the overlap exceeds 0.5 cubic millimetres and 0.1 mm mean depth, so it cannot see a near-touch. I measured
the real gaps with Manifold's `min_gap` (`cad/gapmap.py`). The only tight pair is the H2 (pitch) servo case against
the H3 (roll) servo case. Their gap depends on H2 alone:

| H2 (degrees) | 0 | ±20 | ±25 | ±28 | ±29 | ±30 | ±32 | 33 | 34 | ±35 |
|---|---|---|---|---|---|---|---|---|---|---|
| Gap (mm) | 4.00 | 1.99 | 1.26 | 0.78 | 0.61 | 0.44 | 0.14 | 0.09 | 0.03 | 0.00 |

- From ±36 degrees up the cases overlap: 0.35 cubic millimetres and 0.3 mm deep at 41 degrees. The contact rule still
  passes that.
- Printed parts can be 0.3 mm off. I set the band where the gap is at least 0.6 mm: -28 to +29.
- The slope drops from 0.2 to 0.175 so that the head can still be level when turned fully round (3.1 degrees at
  148 degrees of turn).
- With either slope, every allowed pose stays under the line 33 - |H1|/5 that the mechanical lane checked. That check
  is `keepout.py` with a 2 mm margin: 0 of 9828 sample points blocked. I rely on its result; I did not re-run it.
  The new envelope is a strict subset of what it checked.
- The figures are also written as `envelope_deg.head_clearance`, with the gap table and its basis, so that a later
  3D-model change can lift the band again.

**Clearance left (3D model, worst case over everything checked; section 6):**
- Inside the head: 0.61 mm at H2 29, and 0.78 mm at H2 -28.
- Head to body and neck: 2.48 mm at the worst corner of the envelope (N1 -46 or 46, N2 60, head turned 90 degrees
  and pitched 13.25: head against the lower neck). In the tuck (full privacy) it is 3.14 mm.
- Head to the ground or the desk: at least 5 mm everywhere. The bill tip may touch only where it is meant to: the knock.

## 2. Q23: the envelope and the spine's own poses

**Decision: accept with changes.** Review option (a), narrowing to -20 to +22.5, was the revision B figure. Revision C
moved the part, so its range is the measured -28 to +29. Option (b), re-checking preen in CAD, is done: preen is free
with a 0.78 mm gap inside the head and at least 12 mm head-to-body.

Spec paths and values (`poses.patch.json`, all with source Q23):

| Path | Old value | New value |
|---|---|---|
| `safety_limits.neck_head_keepout.envelope_deg.H2` | [-28, 33] | [-28, 29] |
| `safety_limits.neck_head_keepout.envelope_deg.H2_max_base` | 33 | 29 |
| `safety_limits.neck_head_keepout.envelope_deg.H2_per_abs_H1` | 0.2 | 0.175 |
| `safety_limits.neck_head_keepout.head_clearance` | (none) | added: the rule (commanded H2 stays inside -28 to 29, spine poses included), the gap table, how it was measured, and the neck-rig check |
| `safety_limits.neck_head_keepout.single_source` | (none) | added: see section 5 |
| `safety_limits.neck_head_keepout.postures_outside` | old text | adds "their head pitch stays inside the head_clearance band" |
| `safety_limits.neck_head_keepout.summary` | old text | new figures |
| `expressive_poses_deg.look_up.H2` | 33 | 29 |
| `expressive_poses_deg._basis` | revision B text | revision C text |
| `body_tools[name=look].args` | pitch -30..35 | yaw -148..148, pitch -28..29 |
| `body_tools[name=look].limits` | old text | clamp text with 0.175 |
| `expression_rules[+]` | (none) | added: every expression, gesture, clip and look target stays inside the envelope; persona/expressions.json is the one authored copy |

The spine poses against the band (H2 must lie between -28 and 29):

| Spine pose | N1 | N2 | H1 | H2 | Inside the band? | 3D-model result for the straight path from rest and back |
|---|---|---|---|---|---|---|
| tuck (full privacy) | -38 | -20 | 148 | -20 | yes | free. 3.14 mm head to body, 1.99 mm inside the head |
| preen left | -16 | -43 | 120 | -28 | yes | free. 0.78 mm inside the head |
| preen right | -16 | -43 | -120 | -28 | yes | free. 0.78 mm inside the head |
| knock (was H2 32) | 72 | 52 | 0 | 28 | yes (32 was not) | free. 6.81 mm head to body, 0.78 mm inside the head (at H2 32: 5.11 and 0.14) |
| look_up (was 33) | rest | rest | 0 | 29 | yes | free. 0.61 mm inside the head (at 33: 0.09) |
| sit, stand, tall rest, with T1 at ±28 | | | | | yes | free |

What each package must change:
- **protocol** (`poses_protocol.diff`, `gen_limits.py`):
  - Refuse to generate limits.json if a spine-owned pose has H2 outside [env_h2_min, env_h2_max_base].
  - Negative test: knock H2 30 is refused with a SpecError.
  - On the patched spec, limits.json changes are: env_h2_max_base_cdeg 3300 → 2900, env_h2_per_abs_h1_permille
    200 → 175, pose_knock H2 3200 → 2800, knock_approach_cdeg 1000 → 1100.
  - The limits checksum changes, so the two firmware tests that pin it must take the new value. This was already
    expected in Q23.
- **firmware** (`poses_firmware.diff`):
  - `tools/gen_headers.py` spec_checks now compare every envelope figure, not only N1 and N2: N1 min, H1 and H2 limits,
    both slopes, and the H3 limits. They also compare the four spine poses (tuck, preen left and right, knock), the
    H2 band and the knock approach.
  - `tests/test_revb.cpp` line 478: the envelope-guard test now commands H2 28 instead of 30, because 30 is now
    refused, as intended.
  - Negative test: a limits.json with env_h2_max 3300 against the patched spec stops the build with an AssertionError.
- **brain**: no code change for Q23. It reads limits.json (section 4). `poses_brain.diff` changes two tests that had
  revision B figures written into them. `test_body.py` now reads the envelope from limits.json, and `test_tools.py`
  expects yaw ±148.
- **integration** (described, not written, not tested; rewritten by the reconcile lane after the verifier, C2):
  - (a) `collision_free.json` -> H2 -2800 to 2900, revision "C", source: the 3D-model gap map (not limits.json).
  - (b) `cross_check.py head_pitch` compares the brain's `tool_defaults.json` `head_pitch_rev_b` (-20 to 22.5) with
    `collision_free.json` only while the spec revision starts with "B"; today it always does, and would FAIL at C.
  - (c) `e2e/run_e2e_revb.py` uses `collision_free.json` for `outside_bits` only when the file's revision matches the
    spec's.
  - None of this is written or tested.

Tests that prove it:
- gen_limits negative test: knock H2 30 is refused.
- gen_headers negative test: a limits.json with H2 33 stops the build.
- firmware ctest:
  - with the patch: 130 of 145 pass;
  - without it: also 130 of 145;
  - the same 15 test names fail in both: revision B speed and checksum figures. But inside one of them,
    `k9_envelope_vectors`, four head-pitch sub-cases (and the knock-pose vector) fail because of this patch:
    `protocol/vectors.json` still holds the old 33 / 0.2 line. vectors.json must be regenerated once `gen_vectors.py`
    accepts the candidate (it stops today on a revision B wheel speed, `speed_mm_s 200 outside 1..180`), and the two
    firmware tests that pin the limits checksum must take the new value (corrected by the reconcile lane, C4; the
    reconcile lane's own run on the current firmware: candidate 23 of 149 fail, candidate plus mind 24, the extra one
    being `revb_envelope_guard_ends_joint_moves`, which `poses_firmware.diff` fixes).
- The posecheck run (section 6).

## 3. Q16: the knock

**Decision: accept with changes.**
- The review asked for one of two things: switch the knock off on revision B robots, or move the head inside 22.5
  degrees. No revision B robot exists, and revision C moves the head pitch servo, so neither is needed as asked.
- What does need to change is the knock's head angle. At 32 degrees the two head motors are 0.14 mm apart.
- The knock now uses H2 28 (0.78 mm). The 3D-model figures below decide the approach.

What was measured (`cad/knockgeo.py`, N2 52; and the simulator's `exp_revc.py knock`):

| Knock head angle H2 | N1 at first touch on a flat surface | N1 with the tip 25 mm above | Tip ahead of origin | Gap inside the head | Simulated worst impact / held force (limits 12 N / 8 N) |
|---|---|---|---|---|---|
| 32 (candidate) | 72.21 | 61.76 | 166 mm | 0.14 mm | 8.14 N / 7.81 N (reproduces DYN) |
| 30 | | | | 0.44 mm | 8.71 N / 7.78 N |
| **28 (chosen)** | **71.95** | **61.06** | **160 mm** | **0.78 mm** | **8.42 N / 7.74 N** (8.39 / 7.74 re-run on the current candidate, reconcile) |
| 26 | | | | 1.26 mm | 8.47 N / 7.71 N |

More figures:
- The H2 servo's load from an 8 N tip force drops from 0.09 N-m at H2 32 to 0.038 N-m at H2 28, because the bill is
  more upright.
- At 10 deg/s of N1 the tip moves 29 mm/s along its arc. That arc is about 166 mm from the N1 axis.
- Towards a flat surface the tip moves at 21 to 24 mm/s (24.4 at the start of the slow phase, 21.2 at contact;
  verifier), under DYN's 25 mm/s.

**Which figure wins:**
- **Approach distance: DYN's 25 mm wins.**
  - In angle, 25 mm is 72.0 - 61.1 = 10.9 degrees, so 11 degrees of N1.
  - The current generator works out 10 degrees from a formula, and the control lane's `firmware_figures` also says 10.
    10 degrees would start the slow phase about 2.5 mm too late.
  - The value is written as `safety_limits.knock.approach_n1_deg` = 11, and `gen_limits.py` reads it.
  - The simulator's lever approximation gives 11.48 degrees for 25 mm at H2 28, which agrees.
- **Torque cap: DYN's 0.40 N-m wins.** In limits.json that is 136 per mille.
- **Held-force margin:** the held force, 7.74 N against the 8 N limit, leaves only 0.26 N (3 percent), in a simulation
  whose head mass at the tip is unverified; the force plate at the safety week must confirm it.
- **Contact forces:** the H2 28 simulator rows replace the H2 32 rows in `contact_forces_N` (7.74 N held, 8.39 N after
  the reconcile lane's re-run on the current candidate; 8.42 N
  impact).
- **Reach band:**
  - The spine clamps N1 at 73 degrees. The tip reaches only 2.5 mm below a nominal flat surface at N1 73.14.
  - So a surface more than about 2 mm lower than the estimate is a harmless miss: no touch, no force, and the KNOCK
    reports no contact.
  - A surface up to 10 mm higher is met inside the 25 mm slow approach.
  - The press past contact is also cut at N1 73: about 1 degree on a nominal surface, not 3.
  - These are written as `safety_limits.knock.reach_band_mm` (below 2, above 10).
- **Simulator margin:** the simulator does not apply the N1 73 clamp and presses past real contact. Its forces are
  therefore an upper bound.

Spec paths and values (source Q16):
- `expressive_poses_deg.knock.H2`: 32 → 28. The "what" text now says the tip is about 160 mm ahead.
- `safety_limits.knock.pose`: says H2 28.
- `safety_limits.knock.approach_n1_deg`: added, 11.
- `safety_limits.knock.tip_speed_basis`: added, as above.
- `safety_limits.knock.reach_band_mm`: added, {below 2, above 10, note}.
- `contact_forces_N[where=Bill tip during a knock].simulated_N`: the H2 28 rows.
- `body_tools[name=knock].limits`: "final 25 mm".

What each package must change:
- **protocol**: `gen_limits.py` reads `approach_n1_deg` when it is present (`poses_protocol.diff`). The diff also
  widens one pattern so it reads "bill tip 25 mm"; that hunk is identical to the control lane's.
- **firmware**: no code change. The spine already takes the pose and the approach from the header. spec_checks
  now compare `knock_approach_cdeg` against the spec.
- **brain**:
  - Its knock note in `data/expressions.json` no longer quotes figures; it points to limits.json (`expressions.diff`).
  - Its `open_proposals` entry for Q16 and the `head_pitch_rev_b` note can go once the spec is adopted.
  - The H2_SAFE clamp is already off at revision C (section 4).
- **sim**: none. The results above were made with a private copy of the spec.

Tests that prove it:
- The gen_limits negative test (the knock at H2 30 is refused).
- The simulator runs: `evidence-poses/revc_knock_h2_{26,28,30,32}.json`.
- The posecheck cases "spine knock H2 28, approach 11 deg" (free, 6.81 mm head to body, 0.78 mm inside the head) and
  "approach 10 deg".
- Firmware ctest as in section 2.

**Merge note for the control lane.** These two lanes' patches overlap:
- `ctrl.patch.json` writes `safety_limits.knock.firmware_figures.approach_n1_deg` = 10, while this lane adds
  `safety_limits.knock.approach_n1_deg` = 11.
- The merge should keep one figure, 11, measured on the 3D model.
- The merge should point `gen_limits.py` at whichever path is kept, with limits.json knock_approach_cdeg 1100.
- The control lane's `reach_rule` says ±10 mm; this lane's measured band is -2 / +10 mm. The two are compatible,
  because a deeper surface is a miss and not a force, but the text should say so.

## 4. Q19 and the brain's look clamp

**Q19 decision: option (a).**
- "working" keeps its designed head-down frames at -25 and -28 degrees. They were a problem only on the revision B
  head.
- At revision C they lie inside -28 to 29, with 0.78 mm inside the head at -28.
- The posecheck on "working" is free:
  - from rest;
  - from look_up;
  - with the head turned fully round;
  - at strengths 1 and 0.5 (persona) and 1 and 0.6 (brain);
  - sitting, standing and tall.
- The brain's copy (`brain/risha_brain/data/expressions.json`) had been flattened to -18 and -20. `expressions.diff`
  restores -25 and -28 and adds a revision C note.
- The persona `validate_expressions.py` Q19 warning applies only while the spec is revision B.
  `persona/tests/test_review_fixes.py` now tests that.
- Every persona and brain frame and every clip was checked against the new band, including the moves between frames
  (section 6). None needed to change.
- Exception: `full_privacy` now uses one frame, the spine's tuck at N1 -38 (`expressions.diff`). Its old last frame
  was N1 -40, the revision B tuck. On the revision C model that puts the bill tip on the tail: a gap of 0.00 mm
  (head to tail 0.01 mm). The contact rule still calls it free. The mechanical lane moved the tuck to N1 -38 for
  this reason, and at N1 -38 the gap is 3.14 mm. Its old middle frame was also a point the spine's straight-line
  posture path does not use.
- No expression or clip uses more than 15 degrees of upward pitch, so the lower look-up limit changes none of them.

**Look clamp.**
- The brain's look tool already clamps every target into the envelope it reads from limits.json
  (`Body._envelope_clamp`), and tells the model which joints it clamped.
- Its revision B extra clamp (H2_SAFE, -20 to +22.5) is turned off when the spec revision starts with "C".
- So the brain needs no code change; it needs the new limits.json.
- Tested in a private copy with the patched limits (`evidence-poses/lookclamp.py`):
  - 3168 look requests (yaw -160 to 160 in 10 degree steps, pitch -35 to 40 in 5 degree steps, roll none or -20 to
    20): 0 ended outside the envelope;
  - look(0, 35) gives H2 29;
  - look(90, 35) gives 13.25;
  - look(148, 35) gives 3.1;
  - look(400) says "used 148".
- The brain's focused tests (test_tools, test_body) with `poses_brain.diff`: 55 of 60 pass. The same 5 fail on the
  unmodified brain with the candidate limits. They are about the go arguments, speeds and a snapshot, not the head.

## 5. One source for the envelope

The rule is written into the spec as `safety_limits.neck_head_keepout.single_source`.
- The envelope and every spine pose are written once, in spec.json.
- `protocol/gen_limits.py` turns them into `protocol/limits.json`, and refuses a spine pose outside the head band.
- The firmware header and the limits checksum come from limits.json. `firmware/tools/gen_headers.py` checks the
  header's figures against spec.json at build time, so a stale limits.json stops the build.
- The brain, persona (`validate_expressions.py`, `check_skills.py`) and integration (`cross_check.py`) read
  limits.json. None keeps its own copy of a range, a pose or a knock figure.
- `persona/expressions.json` is the one authored copy of the expression keyframes.
- The brain should load it, or a copy generated from it byte for byte, which `cross_check.py` compares. Today the
  brain keeps a hand-written second file in another format. This lane brings its figures back in line
  (`expressions.diff`) but did not write the loader. That is a brain code change for the brain owner.

Drift tests:
- gen_limits refuses the bad pose.
- gen_headers stops a stale or edited limits.json (negative test above).
- `test_body.py` reads its envelope from limits.json instead of carrying figures.
- `cross_check.py` should compare the brain's expressions with persona's. That is described, not written.

## 6. Pose check on the revision C 3D model

Tool: `evidence-poses/posecheck.py`, run in a private copy of the 3D model with the mechanical lane's revision C
changes applied (`mech_cad.diff`).

For each case:
- It builds the robot in the right body pose (sitting, standing or tall, with the hub motors and swing arms placed).
- It walks every move as a straight line in joint space, sampled every 1.5 degrees of the largest joint step. The
  spine moves joints together in this way, and plays expressions the same way between keyframes.
- At each sample it checks:
  - the head and neck against the body, using the contact rule;
  - head height above the ground (at least 5 mm; only the knock's bill tip may touch);
  - the real gaps (`min_gap`) between neck and head parts at every keyframe.

Case lists (`evidence-poses/make_cases.py`):
- the spec rest pose (T1 at ±28) and named poses, sitting, standing and tall;
- the spine tuck, preen, and knock (H2 32 and 28, approach 10 and 11);
- every persona state at strength 1 and 0.5, and the gestures;
- every brain expression at strength 0.6 and 1, starting from rest, from look_up and from the head turned
  -148 / down, with the brain's own clamp applied;
- every skill clip in persona/skills and skills_pending, sitting, standing and tall;
- for the patched spec: look_up 29, the one-frame full_privacy, the "working" cases, and the corners of the new H2
  line at the corners of the neck range.

**Result: 235 cases, 235 free, 0 blocked.** The full list is in the appendix.
- Base spec: 157 cases.
- Patched spec: 22 cases.
- Patched envelope edges and corners: 56 cases.

What the free result hides, and why the patch matters:
- On the base spec, every case that holds H2 at 33 (look_up, and brain expressions started from look_up) has
  0.09 mm inside the head. The knock at H2 32 has 0.14 mm. On the patched spec the same cases have 0.61 mm and
  0.78 mm.
- On the base spec, `full_privacy` and the revision B tuck (N1 -40) put the bill tip on the tail: 0.00 mm. On the
  patched files it is 3.14 mm.
- Patched worst gaps:
  - inside the head: 0.61 mm (look_up 29);
  - head to body or neck: 2.48 mm (the envelope corner N1 ±46, N2 60, H1 90, H2 13.25);
  - in any real expression, gesture or clip: at least 3.14 mm.
- Every brain expression played from look_up stays inside the band because the brain clamps it.
- Every persona, brain and clip frame peaks at 15 degrees of upward pitch or less (persona 15, brain 12, clips 13.2).

The tool samples the moves between frames (1.5 degree steps), but it checks the real gaps only at keyframes. A path
that comes closer than the contact rule can see, between two keyframes, would not be reported. For the inside-head
pair this cannot happen: the gap depends on H2 alone, and H2 is monotonic between keyframes.

## 7. What was not done

- Nothing ran on hardware. The 0.6 mm gap figure must be confirmed on the week-2 neck rig. The real servo cases have
  rounded edges that the model draws as sharp boxes.
- I did not re-run the mechanical lane's `keepout.py` sweep. I rely on its 0 of 9828 blocked result; the new
  envelope is a subset of it.
- I did not try a 3D-model change that would win back 33 degrees (founder option 3). That is the mechanical lane's
  work.
- The brain code that would load persona/expressions.json directly is not written. Neither is the integration
  change (`collision_free.json` and `cross_check.py`).
- The persona manifest hash test (i13) fails in the private copy. It already failed on a system_prompt.md mismatch,
  and expressions.json changes it again. The manifest must be re-frozen when the diff is applied.
- The firmware tests that pin the limits checksum need the new value once the patched limits.json is adopted.
- No real model was called. Spend: USD 0.

## Appendix. Every posecheck case

Spec: 'base' is the revision C candidate spec (look_up 33, knock H2 32, the persona and brain files as they are); 'patched' is the spec with poses.patch.json and the files with expressions.diff. Body: sit, stand or tall. Gaps are the smallest real gap over the case's keyframes, capped at 12 mm (12.00 means 12 mm or more). 'Outside' is head, bill and neck top against the body, tail and lower neck; 'inside' is between neck-top and head parts. A case is 'free' when no sample of the moves breaks the CAD contact rule and the head stays at least 5 mm above the ground. The first 63 cases come from the first run's logs (the run was split again to finish faster); the rest from the JSON results in evidence-poses.

**Total: 235 cases, 235 free, 0 blocked.** Samples checked in the second run, patched and edge runs: 3930 + 1367 + 1056.

| # | Case | Body | Result | Smallest gap outside (mm) | Smallest gap inside (mm) | Spec |
|---|---|---|---|---|---|---|
| 1 | rest pose, tail -28..+28 [sit] | sit | free | 12.00 | 4.00 | base, first run |
| 2 | spec pose neutral: rest -> pose -> rest | sit | free | 12.00 | 4.00 | base, first run |
| 3 | spec pose attention: rest -> pose -> rest | sit | free | 12.00 | 3.64 | base, first run |
| 4 | spec pose listening: rest -> pose -> rest | sit | free | 12.00 | 4.00 | base, first run |
| 5 | spec pose thinking: rest -> pose -> rest | sit | free | 10.02 | 2.63 | base, first run |
| 6 | spec pose doubt: rest -> pose -> rest | sit | free | 11.57 | 4.00 | base, first run |
| 7 | spec pose scrutiny_side_on: rest -> pose -> rest | sit | free | 12.00 | 4.00 | base, first run |
| 8 | spec pose look_up: rest -> pose -> rest | sit | free | 4.00 | 0.09 | base, first run |
| 9 | spec pose look_down: rest -> pose -> rest | sit | free | 12.00 | 0.78 | base, first run |
| 10 | spec pose nod: rest -> pose -> rest | sit | free | 12.00 | 3.19 | base, first run |
| 11 | spec pose head_shake: rest -> pose -> rest | sit | free | 12.00 | 4.00 | base, first run |
| 12 | spec pose sleepy_droop: rest -> pose -> rest | sit | free | 12.00 | 1.26 | base, first run |
| 13 | spine tuck: rest -> pose -> rest | sit | free | 3.14 | 1.99 | base, first run |
| 14 | rest pose, tail -28..+28 [stand] | stand | free | 12.00 | 4.00 | base, first run |
| 15 | spec pose neutral [stand] | stand | free | 12.00 | 4.00 | base, first run |
| 16 | spec pose attention [stand] | stand | free | 12.00 | 3.64 | base, first run |
| 17 | spec pose listening [stand] | stand | free | 12.00 | 4.00 | base, first run |
| 18 | spec pose thinking [stand] | stand | free | 10.02 | 2.63 | base, first run |
| 19 | spec pose doubt [stand] | stand | free | 11.57 | 4.00 | base, first run |
| 20 | spec pose scrutiny_side_on [stand] | stand | free | 12.00 | 4.00 | base, first run |
| 21 | spec pose look_up [stand] | stand | free | 4.00 | 0.09 | base, first run |
| 22 | spec pose look_down [stand] | stand | free | 12.00 | 0.78 | base, first run |
| 23 | spec pose nod [stand] | stand | free | 12.00 | 3.19 | base, first run |
| 24 | spec pose head_shake [stand] | stand | free | 12.00 | 4.00 | base, first run |
| 25 | spec pose sleepy_droop [stand] | stand | free | 12.00 | 1.26 | base, first run |
| 26 | spine preen_left: rest -> pose -> rest | sit | free | 12.00 | 0.78 | base, first run |
| 27 | spine knock H2 32, approach 10 deg: rest -> approach -> N1 73 -> approach -> rest | sit | free | 5.11 | 0.14 | base, first run |
| 28 | spine knock H2 28, approach 11 deg: rest -> approach -> N1 73 -> approach -> rest | sit | free | 6.81 | 0.78 | base, first run |
| 29 | persona idle_awake x1 [stand] | stand | free | 12.00 | 4.00 | base, first run |
| 30 | persona attention x0.5 (from rest, back to rest) | sit | free | 12.00 | 4.00 | base, first run |
| 31 | persona listening x1 (from rest, two loops, back to rest) | sit | free | 12.00 | 4.00 | base, first run |
| 32 | persona listening x1 [tall] | tall | free | 12.00 | 4.00 | base, first run |
| 33 | persona thinking x1 [stand] | stand | free | 12.00 | 3.19 | base, first run |
| 34 | rest pose, tail -28..+28 [tall] | tall | free | 12.00 | 4.00 | base, first run |
| 35 | spec pose neutral [tall] | tall | free | 12.00 | 4.00 | base, first run |
| 36 | spec pose attention [tall] | tall | free | 12.00 | 3.64 | base, first run |
| 37 | spec pose listening [tall] | tall | free | 12.00 | 4.00 | base, first run |
| 38 | spec pose thinking [tall] | tall | free | 10.02 | 2.63 | base, first run |
| 39 | spec pose doubt [tall] | tall | free | 11.57 | 4.00 | base, first run |
| 40 | spec pose scrutiny_side_on [tall] | tall | free | 12.00 | 4.00 | base, first run |
| 41 | spec pose look_up [tall] | tall | free | 4.00 | 0.09 | base, first run |
| 42 | spec pose look_down [tall] | tall | free | 12.00 | 0.78 | base, first run |
| 43 | spec pose nod [tall] | tall | free | 12.00 | 3.19 | base, first run |
| 44 | spec pose head_shake [tall] | tall | free | 12.00 | 4.00 | base, first run |
| 45 | spec pose sleepy_droop [tall] | tall | free | 12.00 | 1.26 | base, first run |
| 46 | spine preen_right: rest -> pose -> rest | sit | free | 12.00 | 0.78 | base, first run |
| 47 | spine knock H2 32, approach 11 deg: rest -> approach -> N1 73 -> approach -> rest | sit | free | 5.11 | 0.14 | base, first run |
| 48 | persona idle_awake x1 (from rest, two loops, back to rest) | sit | free | 12.00 | 4.00 | base, first run |
| 49 | persona idle_awake x1 [tall] | tall | free | 12.00 | 4.00 | base, first run |
| 50 | persona attention x1 [stand] | stand | free | 12.00 | 4.00 | base, first run |
| 51 | persona listening x0.5 (from rest, two loops, back to rest) | sit | free | 12.00 | 4.00 | base, first run |
| 52 | persona thinking x1 (from rest, back to rest) | sit | free | 12.00 | 3.19 | base, first run |
| 53 | persona thinking x1 [tall] | tall | free | 12.00 | 3.19 | base, first run |
| 54 | persona working x1 [stand] | stand | free | 12.00 | 0.78 | base, first run |
| 55 | persona speaking x0.5 (from rest, back to rest) | sit | free | 12.00 | 3.83 | base, first run |
| 56 | persona joy x1 (from rest, back to rest) | sit | free | 12.00 | 4.00 | base, first run |
| 57 | persona joy x1 [tall] | tall | free | 12.00 | 4.00 | base, first run |
| 58 | persona doubt x1 [stand] | stand | free | 12.00 | 3.84 | base, first run |
| 59 | persona asking_permission x0.5 (from rest, two loops, back to rest) | sit | free | 12.00 | 4.00 | base, first run |
| 60 | persona refusal x1 (from rest, back to rest) | sit | free | 12.00 | 4.00 | base, first run |
| 61 | persona refusal x1 [tall] | tall | free | 12.00 | 4.00 | base, first run |
| 62 | persona task_finished x1 [stand] | stand | free | 12.00 | 2.63 | base, first run |
| 63 | persona low_battery x0.5 (from rest, back to rest) | sit | free | 12.00 | 3.43 | base, first run |
| 64 | spine tuck at revision B N1 -40 (comparison) | sit | free | 0.00 | 1.99 | base, second run |
| 65 | persona listening x1 [stand] | stand | free | 12.00 | 4.00 | base, second run |
| 66 | persona speaking x1 (from rest, back to rest) | sit | free | 12.00 | 3.64 | base, second run |
| 67 | persona doubt x1 (from rest, back to rest) | sit | free | 12.00 | 3.84 | base, second run |
| 68 | persona asking_permission x1 [tall] | tall | free | 12.00 | 4.00 | base, second run |
| 69 | persona task_finished x1 [tall] | tall | free | 12.00 | 2.63 | base, second run |
| 70 | persona full_privacy x0.5 (from rest, back to rest) | sit | free | 12.00 | 3.19 | base, second run |
| 71 | persona gesture sorry (from rest, back) | sit | free | 12.00 | 2.26 | base, second run |
| 72 | brain listening x0.6 from rest (and back) | sit | free | 12.00 | 4.00 | base, second run |
| 73 | brain thinking x1 from rest (and back) | sit | free | 12.00 | 3.19 | base, second run |
| 74 | brain working x1 from look_up (and back) | sit | free | 4.00 | 0.09 | base, second run |
| 75 | brain joy x1 from turned_-148_down (and back) | sit | free | 12.00 | 0.78 | base, second run |
| 76 | brain ask x0.6 from rest (and back) | sit | free | 12.00 | 3.80 | base, second run |
| 77 | brain refuse x1 from rest (and back) | sit | free | 12.00 | 4.00 | base, second run |
| 78 | brain sleepy x1 from look_up (and back) | sit | free | 4.00 | 0.09 | base, second run |
| 79 | brain proud x1 from turned_-148_down (and back) | sit | free | 12.00 | 0.78 | base, second run |
| 80 | brain yes x0.6 from rest (and back) | sit | free | 12.00 | 3.45 | base, second run |
| 81 | brain no x1 from rest (and back) | sit | free | 12.00 | 4.00 | base, second run |
| 82 | clip skills/agent-concierge/moves/celebrate.json [tall] | tall | free | 12.00 | 2.85 | base, second run |
| 83 | spine knock H2 28, approach 10 deg: rest -> approach -> N1 73 -> approach -> rest | sit | free | 6.81 | 0.78 | base, second run |
| 84 | persona thinking x0.5 (from rest, back to rest) | sit | free | 12.00 | 3.64 | base, second run |
| 85 | persona speaking x1 [stand] | stand | free | 12.00 | 3.64 | base, second run |
| 86 | persona doubt x0.5 (from rest, back to rest) | sit | free | 12.00 | 4.00 | base, second run |
| 87 | persona refusal x0.5 (from rest, back to rest) | sit | free | 12.00 | 4.00 | base, second run |
| 88 | persona low_battery x1 (from rest, back to rest) | sit | free | 12.00 | 2.63 | base, second run |
| 89 | persona full_privacy x1 [stand] | stand | free | 0.00 | 1.99 | base, second run |
| 90 | brain attention x0.6 from rest (and back) | sit | free | 12.00 | 3.66 | base, second run |
| 91 | brain listening x1 from rest (and back) | sit | free | 12.00 | 4.00 | base, second run |
| 92 | brain thinking x1 from look_up (and back) | sit | free | 4.00 | 0.09 | base, second run |
| 93 | brain working x1 from turned_-148_down (and back) | sit | free | 12.00 | 0.78 | base, second run |
| 94 | brain doubt x0.6 from rest (and back) | sit | free | 12.00 | 4.00 | base, second run |
| 95 | brain ask x1 from rest (and back) | sit | free | 12.00 | 3.64 | base, second run |
| 96 | brain refuse x1 from look_up (and back) | sit | free | 4.00 | 0.09 | base, second run |
| 97 | brain sleepy x1 from turned_-148_down (and back) | sit | free | 12.00 | 0.78 | base, second run |
| 98 | brain sorry x0.6 from rest (and back) | sit | free | 12.00 | 3.29 | base, second run |
| 99 | brain yes x1 from rest (and back) | sit | free | 12.00 | 2.98 | base, second run |
| 100 | brain no x1 from look_up (and back) | sit | free | 4.00 | 0.09 | base, second run |
| 101 | clip skills/wind-down/moves/settle.json (from rest, back) | sit | free | 12.00 | 3.50 | base, second run |
| 102 | persona idle_awake x0.5 (from rest, two loops, back to rest) | sit | free | 12.00 | 4.00 | base, second run |
| 103 | persona working x1 (from rest, two loops, back to rest) | sit | free | 12.00 | 0.78 | base, second run |
| 104 | persona speaking x1 [tall] | tall | free | 12.00 | 3.64 | base, second run |
| 105 | persona doubt x1 [tall] | tall | free | 12.00 | 3.84 | base, second run |
| 106 | persona refusal x1 [stand] | stand | free | 12.00 | 4.00 | base, second run |
| 107 | persona low_battery x1 [stand] | stand | free | 12.00 | 2.63 | base, second run |
| 108 | persona full_privacy x1 [tall] | tall | free | 0.00 | 1.99 | base, second run |
| 109 | brain attention x1 from rest (and back) | sit | free | 12.00 | 3.38 | base, second run |
| 110 | brain listening x1 from look_up (and back) | sit | free | 4.00 | 0.09 | base, second run |
| 111 | brain thinking x1 from turned_-148_down (and back) | sit | free | 12.00 | 0.78 | base, second run |
| 112 | brain joy x0.6 from rest (and back) | sit | free | 12.00 | 4.00 | base, second run |
| 113 | brain doubt x1 from rest (and back) | sit | free | 12.00 | 4.00 | base, second run |
| 114 | brain ask x1 from look_up (and back) | sit | free | 4.00 | 0.09 | base, second run |
| 115 | brain refuse x1 from turned_-148_down (and back) | sit | free | 12.00 | 0.78 | base, second run |
| 116 | brain proud x0.6 from rest (and back) | sit | free | 12.00 | 3.45 | base, second run |
| 117 | brain sorry x1 from rest (and back) | sit | free | 12.00 | 2.63 | base, second run |
| 118 | brain yes x1 from look_up (and back) | sit | free | 4.00 | 0.09 | base, second run |
| 119 | brain no x1 from turned_-148_down (and back) | sit | free | 12.00 | 0.78 | base, second run |
| 120 | clip skills/wind-down/moves/settle.json [stand] | stand | free | 12.00 | 3.50 | base, second run |
| 121 | persona attention x1 (from rest, back to rest) | sit | free | 12.00 | 4.00 | base, second run |
| 122 | persona working x0.5 (from rest, two loops, back to rest) | sit | free | 12.00 | 2.75 | base, second run |
| 123 | persona joy x0.5 (from rest, back to rest) | sit | free | 12.00 | 4.00 | base, second run |
| 124 | persona asking_permission x1 (from rest, two loops, back to rest) | sit | free | 12.00 | 4.00 | base, second run |
| 125 | persona task_finished x1 (from rest, back to rest) | sit | free | 12.00 | 2.63 | base, second run |
| 126 | persona low_battery x1 [tall] | tall | free | 12.00 | 2.63 | base, second run |
| 127 | persona gesture yes (from rest, back) | sit | free | 12.00 | 3.19 | base, second run |
| 128 | brain attention x1 from look_up (and back) | sit | free | 4.00 | 0.09 | base, second run |
| 129 | brain listening x1 from turned_-148_down (and back) | sit | free | 12.00 | 0.78 | base, second run |
| 130 | brain working x0.6 from rest (and back) | sit | free | 12.00 | 2.98 | base, second run |
| 131 | brain joy x1 from rest (and back) | sit | free | 12.00 | 4.00 | base, second run |
| 132 | brain doubt x1 from look_up (and back) | sit | free | 4.00 | 0.09 | base, second run |
| 133 | brain ask x1 from turned_-148_down (and back) | sit | free | 12.00 | 0.78 | base, second run |
| 134 | brain sleepy x0.6 from rest (and back) | sit | free | 12.00 | 2.98 | base, second run |
| 135 | brain proud x1 from rest (and back) | sit | free | 12.00 | 2.98 | base, second run |
| 136 | brain sorry x1 from look_up (and back) | sit | free | 4.00 | 0.09 | base, second run |
| 137 | brain yes x1 from turned_-148_down (and back) | sit | free | 12.00 | 0.78 | base, second run |
| 138 | clip skills/agent-concierge/moves/celebrate.json (from rest, back) | sit | free | 12.00 | 2.85 | base, second run |
| 139 | clip skills/wind-down/moves/settle.json [tall] | tall | free | 12.00 | 3.50 | base, second run |
| 140 | persona attention x1 [tall] | tall | free | 12.00 | 4.00 | base, second run |
| 141 | persona working x1 [tall] | tall | free | 12.00 | 0.78 | base, second run |
| 142 | persona joy x1 [stand] | stand | free | 12.00 | 4.00 | base, second run |
| 143 | persona asking_permission x1 [stand] | stand | free | 12.00 | 4.00 | base, second run |
| 144 | persona task_finished x0.5 (from rest, back to rest) | sit | free | 12.00 | 3.43 | base, second run |
| 145 | persona full_privacy x1 (from rest, back to rest) | sit | free | 0.00 | 1.99 | base, second run |
| 146 | persona gesture no (from rest, back) | sit | free | 12.00 | 4.00 | base, second run |
| 147 | brain attention x1 from turned_-148_down (and back) | sit | free | 12.00 | 0.78 | base, second run |
| 148 | brain thinking x0.6 from rest (and back) | sit | free | 12.00 | 3.56 | base, second run |
| 149 | brain working x1 from rest (and back) | sit | free | 12.00 | 1.99 | base, second run |
| 150 | brain joy x1 from look_up (and back) | sit | free | 4.00 | 0.09 | base, second run |
| 151 | brain doubt x1 from turned_-148_down (and back) | sit | free | 12.00 | 0.78 | base, second run |
| 152 | brain refuse x0.6 from rest (and back) | sit | free | 12.00 | 4.00 | base, second run |
| 153 | brain sleepy x1 from rest (and back) | sit | free | 12.00 | 1.99 | base, second run |
| 154 | brain proud x1 from look_up (and back) | sit | free | 4.00 | 0.09 | base, second run |
| 155 | brain sorry x1 from turned_-148_down (and back) | sit | free | 12.00 | 0.78 | base, second run |
| 156 | brain no x0.6 from rest (and back) | sit | free | 12.00 | 4.00 | base, second run |
| 157 | clip skills/agent-concierge/moves/celebrate.json [stand] | stand | free | 12.00 | 2.85 | base, second run |
| 158 | [patched] spec pose look_up: rest -> pose -> rest | sit | free | 5.92 | 0.61 | patched |
| 159 | [patched] spec pose look_up [stand] | stand | free | 5.92 | 0.61 | patched |
| 160 | [patched] spec pose look_up [tall] | tall | free | 5.92 | 0.61 | patched |
| 161 | [patched] persona full_privacy x1 (from rest, back to rest) | sit | free | 3.14 | 1.99 | patched |
| 162 | [patched] persona full_privacy x1 [stand] | stand | free | 3.14 | 1.99 | patched |
| 163 | [patched] persona full_privacy x1 [tall] | tall | free | 3.14 | 1.99 | patched |
| 164 | [patched] brain attention x1 from look_up (and back) | sit | free | 5.92 | 0.61 | patched |
| 165 | [patched] brain listening x1 from look_up (and back) | sit | free | 5.92 | 0.61 | patched |
| 166 | [patched] brain thinking x1 from look_up (and back) | sit | free | 5.92 | 0.61 | patched |
| 167 | [patched] brain working x0.6 from rest (and back) | sit | free | 12.00 | 2.41 | patched |
| 168 | [patched] brain working x1 from rest (and back) | sit | free | 12.00 | 0.78 | patched |
| 169 | [patched] brain working x1 from look_up (and back) | sit | free | 5.92 | 0.61 | patched |
| 170 | [patched] brain working x1 from turned_-148_down (and back) | sit | free | 12.00 | 0.78 | patched |
| 171 | [patched] brain joy x1 from look_up (and back) | sit | free | 5.92 | 0.61 | patched |
| 172 | [patched] brain doubt x1 from look_up (and back) | sit | free | 5.92 | 0.61 | patched |
| 173 | [patched] brain ask x1 from look_up (and back) | sit | free | 5.92 | 0.61 | patched |
| 174 | [patched] brain refuse x1 from look_up (and back) | sit | free | 5.92 | 0.61 | patched |
| 175 | [patched] brain sleepy x1 from look_up (and back) | sit | free | 5.92 | 0.61 | patched |
| 176 | [patched] brain proud x1 from look_up (and back) | sit | free | 5.92 | 0.61 | patched |
| 177 | [patched] brain sorry x1 from look_up (and back) | sit | free | 5.92 | 0.61 | patched |
| 178 | [patched] brain yes x1 from look_up (and back) | sit | free | 5.92 | 0.61 | patched |
| 179 | [patched] brain no x1 from look_up (and back) | sit | free | 5.92 | 0.61 | patched |
| 180 | [patched] envelope edge H1 148, H2 3.1: rest -> point -> rest | sit | free | 9.90 | 3.79 | patched, envelope edges |
| 181 | [patched] envelope edge H1 148, H2 3.1 [stand] | stand | free | 9.90 | 3.79 | patched, envelope edges |
| 182 | [patched] envelope edge H1 148, H2 3.1 [tall] | tall | free | 9.90 | 3.79 | patched, envelope edges |
| 183 | [patched] envelope edge H1 -148, H2 3.1: rest -> point -> rest | sit | free | 9.90 | 3.79 | patched, envelope edges |
| 184 | [patched] envelope edge H1 -148, H2 3.1 [stand] | stand | free | 9.90 | 3.79 | patched, envelope edges |
| 185 | [patched] envelope edge H1 -148, H2 3.1 [tall] | tall | free | 9.90 | 3.79 | patched, envelope edges |
| 186 | [patched] envelope edge H1 90, H2 13.25: rest -> point -> rest | sit | free | 6.36 | 2.84 | patched, envelope edges |
| 187 | [patched] envelope edge H1 90, H2 13.25 [stand] | stand | free | 6.36 | 2.84 | patched, envelope edges |
| 188 | [patched] envelope edge H1 90, H2 13.25 [tall] | tall | free | 6.36 | 2.84 | patched, envelope edges |
| 189 | [patched] envelope edge H1 148, H3 18, H2 -5.9: rest -> point -> rest | sit | free | 12.00 | 3.49 | patched, envelope edges |
| 190 | [patched] envelope edge H1 148, H3 18, H2 -5.9 [stand] | stand | free | 12.00 | 3.49 | patched, envelope edges |
| 191 | [patched] envelope edge H1 148, H3 18, H2 -5.9 [tall] | tall | free | 12.00 | 3.49 | patched, envelope edges |
| 192 | [patched] envelope edge H1 -148, H3 -18, H2 -28: rest -> point -> rest | sit | free | 12.00 | 0.78 | patched, envelope edges |
| 193 | [patched] envelope edge H1 -148, H3 -18, H2 -28 [stand] | stand | free | 12.00 | 0.78 | patched, envelope edges |
| 194 | [patched] envelope edge H1 -148, H3 -18, H2 -28 [tall] | tall | free | 12.00 | 0.78 | patched, envelope edges |
| 195 | [patched] envelope edge H1 0, H3 18, H2 20: rest -> point -> rest | sit | free | 8.10 | 1.99 | patched, envelope edges |
| 196 | [patched] envelope edge H1 0, H3 18, H2 20 [stand] | stand | free | 8.10 | 1.99 | patched, envelope edges |
| 197 | [patched] envelope edge H1 0, H3 18, H2 20 [tall] | tall | free | 8.10 | 1.99 | patched, envelope edges |
| 198 | [patched] envelope edge H1 45, H3 -18, H2 12.1: rest -> point -> rest | sit | free | 11.24 | 2.97 | patched, envelope edges |
| 199 | [patched] envelope edge H1 45, H3 -18, H2 12.1 [stand] | stand | free | 11.24 | 2.97 | patched, envelope edges |
| 200 | [patched] envelope edge H1 45, H3 -18, H2 12.1 [tall] | tall | free | 11.24 | 2.97 | patched, envelope edges |
| 201 | [patched] envelope corner N1 -46 N2 60, H1 148, H2 3.1 | sit | free | 8.47 | 3.79 | patched, envelope edges |
| 202 | [patched] envelope corner N1 -46 N2 60, H1 -148, H2 3.1 | sit | free | 8.47 | 3.79 | patched, envelope edges |
| 203 | [patched] envelope corner N1 -46 N2 60, H1 90, H2 13.25 | sit | free | 2.48 | 2.84 | patched, envelope edges |
| 204 | [patched] envelope corner N1 -46 N2 60, H1 148, H3 18, H2 -5.9 | sit | free | 10.97 | 3.49 | patched, envelope edges |
| 205 | [patched] envelope corner N1 -46 N2 60, H1 -148, H3 -18, H2 -28 | sit | free | 12.00 | 0.78 | patched, envelope edges |
| 206 | [patched] envelope corner N1 -46 N2 60, H1 0, H3 18, H2 20 | sit | free | 5.98 | 1.99 | patched, envelope edges |
| 207 | [patched] envelope corner N1 -46 N2 60, H1 45, H3 -18, H2 12.1 | sit | free | 7.86 | 2.97 | patched, envelope edges |
| 208 | [patched] envelope corner N1 73 N2 33, H1 148, H2 3.1 | sit | free | 9.22 | 3.79 | patched, envelope edges |
| 209 | [patched] envelope corner N1 73 N2 33, H1 -148, H2 3.1 | sit | free | 9.22 | 3.79 | patched, envelope edges |
| 210 | [patched] envelope corner N1 73 N2 33, H1 90, H2 13.25 | sit | free | 5.10 | 2.84 | patched, envelope edges |
| 211 | [patched] envelope corner N1 73 N2 33, H1 148, H3 18, H2 -5.9 | sit | free | 11.44 | 3.49 | patched, envelope edges |
| 212 | [patched] envelope corner N1 73 N2 33, H1 -148, H3 -18, H2 -28 | sit | free | 12.00 | 0.78 | patched, envelope edges |
| 213 | [patched] envelope corner N1 73 N2 33, H1 0, H3 18, H2 20 | sit | free | 9.52 | 1.99 | patched, envelope edges |
| 214 | [patched] envelope corner N1 73 N2 33, H1 45, H3 -18, H2 12.1 | sit | free | 12.00 | 2.97 | patched, envelope edges |
| 215 | [patched] envelope corner N1 46 N2 60, H1 148, H2 3.1 | sit | free | 8.47 | 3.79 | patched, envelope edges |
| 216 | [patched] envelope corner N1 46 N2 60, H1 -148, H2 3.1 | sit | free | 8.47 | 3.79 | patched, envelope edges |
| 217 | [patched] envelope corner N1 46 N2 60, H1 90, H2 13.25 | sit | free | 2.48 | 2.84 | patched, envelope edges |
| 218 | [patched] envelope corner N1 46 N2 60, H1 148, H3 18, H2 -5.9 | sit | free | 10.97 | 3.49 | patched, envelope edges |
| 219 | [patched] envelope corner N1 46 N2 60, H1 -148, H3 -18, H2 -28 | sit | free | 12.00 | 0.78 | patched, envelope edges |
| 220 | [patched] envelope corner N1 46 N2 60, H1 0, H3 18, H2 20 | sit | free | 5.98 | 1.99 | patched, envelope edges |
| 221 | [patched] envelope corner N1 46 N2 60, H1 45, H3 -18, H2 12.1 | sit | free | 7.86 | 2.97 | patched, envelope edges |
| 222 | [patched] envelope corner N1 -46 N2 10, H1 148, H2 3.1 | sit | free | 12.00 | 3.79 | patched, envelope edges |
| 223 | [patched] envelope corner N1 -46 N2 10, H1 -148, H2 3.1 | sit | free | 12.00 | 3.79 | patched, envelope edges |
| 224 | [patched] envelope corner N1 -46 N2 10, H1 90, H2 13.25 | sit | free | 8.22 | 2.84 | patched, envelope edges |
| 225 | [patched] envelope corner N1 -46 N2 10, H1 148, H3 18, H2 -5.9 | sit | free | 12.00 | 3.49 | patched, envelope edges |
| 226 | [patched] envelope corner N1 -46 N2 10, H1 -148, H3 -18, H2 -28 | sit | free | 12.00 | 0.78 | patched, envelope edges |
| 227 | [patched] envelope corner N1 -46 N2 10, H1 0, H3 18, H2 20 | sit | free | 5.39 | 1.99 | patched, envelope edges |
| 228 | [patched] envelope corner N1 -46 N2 10, H1 45, H3 -18, H2 12.1 | sit | free | 8.45 | 2.97 | patched, envelope edges |
| 229 | [patched] envelope corner N1 73 N2 10, H1 148, H2 3.1 | sit | free | 12.00 | 3.79 | patched, envelope edges |
| 230 | [patched] envelope corner N1 73 N2 10, H1 -148, H2 3.1 | sit | free | 12.00 | 3.79 | patched, envelope edges |
| 231 | [patched] envelope corner N1 73 N2 10, H1 90, H2 13.25 | sit | free | 8.22 | 2.84 | patched, envelope edges |
| 232 | [patched] envelope corner N1 73 N2 10, H1 148, H3 18, H2 -5.9 | sit | free | 12.00 | 3.49 | patched, envelope edges |
| 233 | [patched] envelope corner N1 73 N2 10, H1 -148, H3 -18, H2 -28 | sit | free | 12.00 | 0.78 | patched, envelope edges |
| 234 | [patched] envelope corner N1 73 N2 10, H1 0, H3 18, H2 20 | sit | free | 5.39 | 1.99 | patched, envelope edges |
| 235 | [patched] envelope corner N1 73 N2 10, H1 45, H3 -18, H2 12.1 | sit | free | 8.45 | 2.97 | patched, envelope edges |
