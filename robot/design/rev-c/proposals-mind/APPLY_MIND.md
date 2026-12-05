> Replaced by `design/rev-c/APPLY.md` (final-merge lane, 2026-12-05): one install guide for everything, the brain-side steps included. Kept as the record; do not follow it.

# Applying the brain-side part of revision C (mind patch)

Reconcile lane, 2026-12-04. This file says, step by step, how to put the brain-side decisions (proposals Q1 to Q31) into
the packages, after the other team's revision C candidate (`design/rev-c/APPLY.md`) is in place. Commands are run from
`robot/`. Nothing here has run on hardware. Where a step was run in this session (in a private copy), the measured
result is given; where it was not, it says so.

Base: the candidate `design/rev-c/spec.json`, sha256 `6d1f8b719b3d32d87adf8e674713cf352a68b67d4284a097ab5c021404ad3e5d`.
If the candidate has moved, first run `--check` (step 1). A refused operation means an "old" value moved: re-run
`proposals-mind/evidence-reconcile/reconcile_lanes.py` (it re-reads every "old" value from the spec it is given) and
compare its re-base list with `evidence-reconcile/rebase_log.json`.

Files used (all in `design/rev-c/proposals-mind/`):

| File | What |
|---|---|
| `mind.patch.json` | 92 spec operations: control (29), then poses (20), then security (43) |
| `mind_budgets.diff` | budgets.py: the new brain-lost budget, the kept level brake, the look-tool check against the envelope |
| `mind_protocol.diff` | protocol/gen_limits.py: the new budget keys, the measured knock approach, the head-band check on spine poses, the knock regex. **Use this instead of** the lanes' `evidence-ctrl/gen_limits_ctrl.diff` and `poses_protocol.diff`, and instead of the regex change in `APPLY.md` step 4 item 1 (the same hunk; apply it once) |
| `poses_firmware.diff` | firmware/tools/gen_headers.py spec checks for every envelope figure and spine pose; one test value |
| `expressions.diff` | persona and brain expression data, persona test |
| `poses_brain.diff` | two brain tests read the envelope from limits.json |
| `ctrl_master_spec_edits.md`, `poses_master_spec_edits.md`, `sec_master_spec_edits.md` | MASTER_SPEC.md edits, each with the text to find |
| `evidence-ctrl/q1_window_rule.diff` | firmware: the 20-tick mean loop rule (Q1) |

## Step 0. Order and back-up

1. The other team's `APPLY.md` steps 0 and 1 (design files) are done first: `design/spec.json` is the candidate.
2. Copy `design/spec.json`, `design/MASTER_SPEC.md`, `design/budgets.py` and `protocol/limits.json` aside.
3. Do the mind steps before the other team's APPLY.md step 4 (protocol), because `mind_protocol.diff` carries the
   knock regex fix that step 4 also describes.

## Step 1. Spec

```sh
python3 design/rev-c/tools/apply_patch.py --check design/spec.json design/rev-c/proposals-mind/mind.patch.json
python3 design/rev-c/tools/apply_patch.py design/spec.json design/rev-c/proposals-mind/mind.patch.json /tmp/spec_mind.json
cp /tmp/spec_mind.json design/spec.json
```

Measured here: `CHECK OK: 92 operations (42 set, 50 add, 0 delete)` on the candidate (sha above). The patch adds 10 entries
to `open_decisions` (24 to 33; FOUNDER_DECISIONS_MIND.md M-1 to M-10).

## Step 2. budgets.py

```sh
patch -p1 < design/rev-c/proposals-mind/mind_budgets.diff        # dry-run checked on the real tree: applies
cd design && python3 budgets.py --save && cd ..
```

Measured here (private copy laid out like `design/rev-c`):

| Spec | budgets.py | PASS | WARN | FAIL | RESULT |
|---|---|---|---|---|---|
| candidate | unchanged | 387 | 4 | 0 | PASS |
| candidate + mind patch | unchanged | 385 | 4 | 2 | FAIL |
| candidate + mind patch | with `mind_budgets.diff` | 391 | 4 | 0 | PASS |
| candidate | with `mind_budgets.diff` | 387 | 4 | 0 | PASS |

The two failures without the diff are expected and are not conflicts:
1. "brain-lost sit (brake + tall-to-sit + motor-enable off) inside the deadline: 1248 ms of 1500 ms": the old check adds
   the level brake (90) + 958 + 200 = 1248 and compares it with the new total, 1300 (Q21: brake at the slope-mode rate,
   100 ms, plus six 7 ms ticks, 42 ms).
2. "look tool angles equal the head joint ranges: yaw -148..148, pitch -28..29": the old check compares the look tool
   with the joint table's hard range (Q19, Q23: the look tool now carries the envelope's range).

The 4 warnings are the candidate's own (Wade mass, STS3250 at 12.6 V, keel interface awaiting approval, camera view
under the bill).

**New budget checks this patch needs, not written (describe only; budgets.py is the spec owners'):**
- `brain_heartbeat.lost_after_heartbeat_periods x 1000 / heartbeat_hz == lost_ms` (2 x 50 = 100).
- `realtime_controller.loop_timing`: `late_window_ticks x design_limit_period_ms` is the window sum in `late_rule`
  (20 x 7 = 140); `nominal_period_ms <= estimated_chip_period_ms <= design_limit_period_ms`; `tick_allowance` equals
  6 x the design limit (this one is in the diff).
- `cliff.stale_reading.stale_after_ms == stale_after_readings x cliff.sensor_sample_period_ms` (2 x 10 = 20).
- `posture`: `sit_arrive_margin_ms < sit_no_progress_ms + sit_arrive_margin_ms <= sit_give_up_ms`, and the slowest hip
  case the firmware tests use (5 deg/s, about 8.2 s) arrives inside `sit_give_up_ms`.
- `wheels.speed_plausibility.persist_ms` is longer than the longest brake (0.18 m/s at the lowest brake rate, 100 ms).
- `knock.approach_n1_deg`: the tip travel `approach_n1_deg x pi / 180 x lever` lies within 15 percent of
  `final_approach_mm` (lever from `contact_forces_N` knock row or the CAD figure; 11 deg at about 125 to 166 mm is
  24 to 32 mm against 25), and `knock.firmware_figures` has no approach figure of its own (one source).
- `contact_forces_N` knock row: `held_N <= force_N` and `impact_N <= impact_force_N` (7.74 <= 8, 8.39 <= 12), with a WARN
  when the held margin is under 0.5 N (today 0.26 N).
- `brain.retention`: undo minimum in `owner_may_change` at least 7 days; `undelivered_message_days > 0`.
- `open_decisions`: every entry ends with "[Decide by ... Owner: ...]".

## Step 3. MASTER_SPEC.md

Run the candidate's `tools/merge_master.py` (it rebuilds the generated rows from spec.json), then apply the three edit
files by hand, in the order control, poses, security. Every "Find" text was checked once in this session against the
candidate MASTER_SPEC.md: each is found exactly once (poses E-4 was re-based on the candidate's 8.12 N). The
open-decision entries in section 17 are numbered 24 to 33 in the order of the patch. Control edit 14 is withdrawn (the
owner-key promise stays until the founder answers M-1).

## Step 4. Protocol: limits, messages, vectors

```sh
patch -p1 < design/rev-c/proposals-mind/mind_protocol.diff
cd protocol
python3 gen_limits.py && python3 gen_messages.py && python3 gen_vectors.py
python3 -m pytest -q tests
cd ..
```

Measured here (private trees: "C" = candidate, "C+M" = candidate + mind patch, same package code otherwise):
- The official `gen_limits.py` refuses both C and C+M on the knock sentence (pattern `last (\d+) mm`). With
  `mind_protocol.diff` it generates C+M: 8 joints, 27 motion fields, 43 safety fields, 15 decisions, 0 spec
  inconsistencies.
- limits.json C+M against C: exactly these fields change: `safety.env_h2_max_base_cdeg` 3300 -> 2900,
  `safety.env_h2_per_abs_h1_permille` 200 -> 175, `safety.pose_knock_cdeg` H2 3200 -> 2800 (and `poses.knock_cdeg`),
  `safety.knock_approach_cdeg` 1000 -> 1100, `reflex.worst_case_reflex_sit_ms` 1248 -> 1300,
  `reflex.worst_case_reflex_sit_hips_ms` 1048 -> 1058. Files: `evidence-reconcile/runs/limits_candidate*.json`.
- `gen_messages.py`: runs (29 messages).
- `gen_vectors.py` **refuses both C and C+M**: `field speed_mm_s value 200 outside catalogue range [1, 180]` (a
  revision B wheel speed written into a vector). This is a candidate issue, not a mind one. It must be fixed in
  `gen_vectors.py` before vectors.json can be regenerated; nothing below that needs vectors.json can pass until then.
- protocol pytest: C 18 failed / 240 passed; C+M 19 failed / 239 passed. The one extra failure,
  `test_revb.py::test_named_poses_come_from_the_spec`, hard-codes the knock pose `[7200, 5200, 0, 3200, 0]`: expected
  (H2 32 -> 28). In `test_envelope_vectors` the first failing vector changes from `env_sum_at...` to `env_pose_knock...`
  (stale vectors.json). The other 18 fail on C too (revision B speeds 200/250, the 125 ms brake, stale vectors).

Protocol work this patch adds (not written):
- SIM_INPUT: one "stalled" bit per joint, one "stale" bit per cliff sensor (Q9, Q24).
- SIM_STATUS, a new host-build message: torque cap in force per joint, light state, stop kind and brake rate, slope
  flag, retrace allowance left (Q24). Protocol minor version step.
- LIMITS_EXT and `limits_ext_crc32` in HELLO_ACK over every figure in `realtime_controller.limits_checksum.must_also_cover`
  (Q22).
- PROTOCOL.md: 11.1 brain-lost chain (100 + 1300 = 1400 ms), 13.1 sit-done rule with its bound (Q2), 14.1 loop rule
  (Q1), the stale-reading rule (Q4), transmit-blocked link loss (Q11), power-up grace (Q12).

**Must pass after this step:** every protocol test, once the tests that quote revision B figures read the generated
constants; a new gen_limits negative test (a knock at H2 30 is refused); `gen_vectors.py` runs.

## Step 5. Firmware

```sh
patch -p1 < design/rev-c/proposals-mind/poses_firmware.diff
B=/tmp/risha-fw; cmake -S firmware -B $B -DCMAKE_BUILD_TYPE=Release && cmake --build $B -j && (cd $B && ctest -j3)
```

Measured here (host build, Release):
- C: builds; ctest 23 of 149 fail.
- C+M without `poses_firmware.diff`: builds; 24 of 149 fail: the same 23 plus `revb_envelope_guard_ends_joint_moves`
  (it commands H2 30, now refused: expected).
- C+M with `poses_firmware.diff`: builds (the stricter build-time spec checks pass against the patched spec); 23 of 149
  fail, the same names as C. Inside `k9_envelope_vectors` (failing on C already) five head-pitch vectors also fail on
  C+M (`env_pose_knock_outside`, `env_h1_max_h2_at_coupled_limit`, `env_h3_max_h2_at_coupled_limit`,
  `env_negative_h1_h3`, `env_integer_rounding_h1_1_inside`): stale vectors.json, expected until step 4 regenerates it.
- The 23 shared failures are revision B speeds, accelerations and checksums (candidate, `APPLY.md` step 5).

Firmware work this patch adds, each with a test (not written here unless noted):
- Q1: `evidence-ctrl/q1_window_rule.diff` (mean of 20 ticks above 7 ms, or one gap above 15 ms); rewrite
  `fix_p01_late_ticks_latch_internal` and `fix_p01_slow_loop_latches_internal_and_still_sits`; new
  `ctrl_q1_late_rule_by_period` (6.5 ms never faults, 8 ms faults after 152 ms).
- Q1: cliff sensors on a 10 ms time base (`rp2350_hal.cpp`, today every other tick); test: at a 7 ms loop readings at
  most 14 ms apart.
- Q2: motor enable low at the latest on no progress for 500 ms, on stall limp, or 10 s after the planned arrival; tests:
  a frozen hip gives motor enable low within 0.8 s of the planned arrival; the 5 deg/s hip still arrives (8,245 ms).
- Q4: stale counted in readings (two), cliff reflex NO_FLOOR first, then CLIFF_SENSOR; `fix_p14_*` changed.
- Q5: back-off by pose {0, 20, 0} inside the retrace allowance, the side row, no back-off after a stern stop.
- Q8: build option `RISHA_STOP_SENSE_NC` (bench test only).
- Q12: grace ends at each device's first answer (`fix_p08_r23_*` expects about 350 ms).
- Q21: **the brain-lost budget is claimed only after** the spine refuses WHEEL_* in TALL and enforces the arc rule
  (also the other team's APPLY.md step 5); then `test_ctrl_revc.ctrl_brain_lost_sweep_*` (moved in from
  `evidence-ctrl/test_ctrl_revc.cpp`): every allowed case at 5, 6, 7 ms at or under 1,400 ms.
- Q22: `limits_ext_crc32` computed at boot from the built constants; test: a build from a limits.json with tall body
  pitch 0 gives a different value.
- Q24: SIM_INPUT bits and SIM_STATUS in the host build.
- The two tests that pin the limits checksum (`test_vectors`, `test_link`) take the new value.

**Must pass:** every ctest, `firmware/tools/host_smoke.py` PASS, and the gen_headers negative test (a limits.json with
`env_h2_max_base_cdeg` 3300 against the patched spec stops the build).

## Step 6. Brain

```sh
patch -p1 < design/rev-c/proposals-mind/poses_brain.diff
patch -p1 < design/rev-c/proposals-mind/expressions.diff      # brain and persona parts
cd brain && python3 -m pytest -q tests && cd ..
```

Measured here: see `MIND.md` section 5 (brain pytest on C and on C+M, unchanged brain code, and the focused runs with
the two diffs).

Brain work this patch adds (not written):
- Q14: `Body._speed_for` slow = forward cap // 2 = 75 mm/s fixed, reverse 25, yaw 25 on the spot and 15 in an arc;
  `test_body.py`: the test that expects 125 mm/s and the slow-pace test change by design.
- Q21/Q11: none (heartbeat stays 20 Hz, gaps under 80 ms).
- Q22: `link.py` compares `limits_ext_crc32` with its own value from limits.json; on a mismatch `Body` refuses every
  motion tool, eyes, lights and voice stay, one sentence to the owner.
- Q25: house classes from the owner table per entity; scenes only comfort if every device is; name/area calls resolved
  to exactly one comfort row; the guest switch (off until answered); the three refusal lines; drop "blind", "blinds",
  "shutter" from the security words of the leftover-fix brain, or keep them only when the device class is not a blind
  class; offline grammar follows the classes.
- Q26: confirm answer from a crown-hold event (1.0 s inside the confirm ring) or the phone; spoken yes only for forget;
  the question names account, recipient count, cost class, undo; security opening phone only.
- Q17: money fields matched on whole names (listed set), money-looking values (IBAN, currency) refused at every call;
  table read from `/var/lib/risha/policy/` read-only; a table owned by `risha` refused at load.
- Q13: `app_defaults.json` 90 / 7 / 30 and `message_retention_days` 7; undo never under 7; the audit log redacts every
  outside tool's input and result; `RishaApp.events` bounded; `test_fix_review_app.py` line 616 (`tidy(journal_days=365)`)
  updated.
- Q15: remove `developer_switch` from `Policy` and `RishaApp` (6 references in `test_policy.py` and
  `test_fix_review_app.py`, plus `API.md`, `README.md`).
- Q18: remove `--local-console` (`mcp_stdio.py` lines 53, 58, 88, 151; test `test_app_mcp_stdio.py` line 83);
  `enable_remote_camera` only from a crown hold after the announcement; shutter chime and eye flash per remote photo.
- Q31: `leave_message` and `forget_me` for guests; messages outside the memory excerpt, read word for word; forget-me
  never on the owner's name; offline `remember` from a guest refused (`reflex.py` offline grammar) and keyword recall
  owner only.
- Q19/Q23: no code change (the look clamp reads limits.json; the revision B clamp switches off at "C"). To do: load
  `persona/expressions.json` instead of the brain's own copy, or a byte-for-byte generated copy.

**Must pass:** every brain test after the revision B figures are updated, plus the new tests named in `MIND.md`.

## Step 7. Persona

```sh
cd persona && python3 validate_expressions.py && python3 check_skills.py && python3 -m pytest -q tests && cd ..
```

Persona work (not written): Q26 lines `CHARACTER.md` 191 and 338, `skills/home-control/SKILL.md` 19 and 21,
`skills/agent-concierge/SKILL.md` 21 and 30 -> "hold my crown or use your phone; a spoken yes does not send anything";
Q13 `PRIVACY.md` rows 21 to 23 -> 90 / 7 / 30 days and `memory/README.md` line 56 -> 7 days; Q31 `memory/README.md`
lists the two guest calls, house-messenger uses `leave_message`; Q18 `owner_mode.md` and `CHARACTER.md` add the chime;
Q20 the box text in the judge's product facts (`evals/run.py`); the manifest hash test (i13) re-frozen.
**Must pass:** validate_expressions, check_skills, every persona test.

## Step 8. Integration

Work (not written, not tested): `collision_free.json` -> H2 -2800..2900, revision "C"; `cross_check.py head_pitch`
compares the brain's `head_pitch_rev_b` only while the spec revision starts with "B"; `e2e/run_e2e_revb.py` uses
`collision_free.json` for `outside_bits` only when the revisions match; `brain_lost.py` drives standing at 0.18 m/s,
arcs and spins at the revision C caps, plus "tall, not moving", and warns above 1,400 ms; `cross_check` coverage of the
second checksum reads 100 percent in every group; the differential scenarios of Q24; `cross_check guest_house_controls`,
`confirm_question`, `guest_memory` as in SEC.md.
**Must pass:** `cross_check.py` with no FAIL; `brain_lost.py` 20 runs standing and 20 turning under 1,400 ms.

## Step 9. Not the brain side (hand-offs)

- Body team (sim): nothing is required, because `sit_budget_ms.brake_from_floor_confirmed_cap` (90) is kept and
  `sim/exp_glide.py` reads it. Optional: re-run `exp_revc.py knock` at H2 28 (this lane did: 7.74 N / 8.39 N).
- Mechanical owner: `CHANGES.md` C-3 end-stop gap text (0.44 mm at -30, 0.00 mm at +35) and the H2 joint range
  (-30..31) or a part move (POSES.md, reconcile section).
- Merge lane: `CHANGES.md` line 205 "pace halves them" -> "slow is 0.075 m/s, fixed"; BOM line "Battery monitor, e-fuse,
  ... stop button, power switch" 22 -> up to 24 USD only once the switch is quoted.
- Docs: `RUN_ON_ROBOT.md` (encrypted `/var/lib/risha`, users `setup` and `mcp`, polkit rules, lost-robot list),
  `OWNER_MODE.md` lines 64, 71, 106 (Q18), the pairing guide (Q27), the compliance line (Q29).
