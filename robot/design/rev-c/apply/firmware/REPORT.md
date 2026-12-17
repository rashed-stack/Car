# Firmware install of revision C (the spine): report

## For the founder (read this first)

- **Update after the re-check (2026-12-16, round 3).** The re-check found two more small gaps in the tests of
  the edge rules. Both are closed. The robot moves exactly as before; no limit changed.
  - When the robot drives forward away from an edge behind it and a **side** sensor loses the floor, it stops
    after 0.38 mm (of the 20 mm it would go). It always did, but only the front sensor had a test. Now each side
    sensor has one too.
  - The controller's note of "which way it decided to back away" is now taken where the sit-down receives the
    direction, so a mistake in how the reflex hands over its decision is caught as well.
  - Tests: 186 of 186 pass (same number; one test now checks three sensors). All 44 rule removals are caught
    (was 42); the 2 new ones are exactly the two gaps.
  - Cost: no money, no extra memory (the note already existed); about 5 minutes of computer time to re-check.

- **Update after the re-check (2026-12-16, round 2).** The re-check found two more gaps in the tests of the
  safety controller's edge rules. Both are closed. The robot moves exactly as before.
  - "No backing away while tall" and "no backing away toward a second edge" are each held in two places.
    The second place hid the first: a mistake in the first place moved no wheel, so no test noticed it.
    The controller now notes which way it decided to back away, and the tests check that decision as well
    as the wheels. Each place now has its own test, in both directions.
  - Tests: 186 of 186 pass (was 185). All 42 rule removals are caught (was 37); the 5 new ones are the
    two places of each edge rule.
  - Cost: no money; the controller uses 8 bytes more memory (8992 instead of 8984 bytes in the simulator
    build); about 10 minutes of computer time to re-check.

- **Update after the independent check (2026-12-16, fix round 1).** The check found two gaps in the tests
  of the safety controller and one small reporting error. All three are fixed:
  - After the hips move, the wheels must wait 200 ms before a drive starts. One kind of drive command
    had no test of that wait. It has one now.
  - "No backing away while tall" is held in two places in the code. Each place now has its own test.
    Before, removing either one alone went unnoticed.
  - Right after a hip move, the controller could report a speed of 4 mm/s for 10 ms while the robot stood
    still. It now reports 0. The robot's movement did not change: this was the report only.
  - Tests: 185 of 185 pass (was 183). Every one of the 37 rule removals is now caught (was 32 of 34).
  - Cost: no money; about 10 minutes of computer time to re-check.

- **What this is.** The safety controller's code ("the spine") is ready for revision C. Nothing is
  installed in the official folders yet. The change is one patch file, `firmware.diff`, plus the commands
  to apply and check it, `REGENERATE.md`.
- **Does it work?** Yes, in the simulator. All 180 automatic tests pass. Before this work, 27 of 149
  failed when the three planned patches were applied as written. No test was deleted, skipped or made weaker.
  Every limit is now read from the generated limits file, so a test can't keep an old revision B number by
  mistake.
- **Safety numbers, measured here:**
  - From the moment a wheel is over an edge until braking starts: worst case **54 ms**. The design allows
    55 ms. Measured over 400 timing patterns.
  - If the brain goes silent, the robot is sitting down within **1288 ms** in the worst case at a steady
    5, 6 or 7 ms loop (budget 1400 ms). With uneven loop timing the worst case is **1303 ms** (limit
    1500 ms). Measured over 180 runs across 10 situations.
  - Arcs are capped at 30 deg/s. On a slope, speed is capped at 120 mm/s, turning at 30 deg/s and braking
    at 1.8 m/s². TALL is refused on a slope, and a robot already TALL is lowered to STAND in 0.7 s.
- **Are the tests real?** To check, I removed each safety rule one at a time from a copy of the code: 34
  removals in total. For 32 of them, at least one test failed, which is what should happen. The other 2 are
  covered because the same limit is held in three places. Removing all three places together is caught.
- **What the build now refuses on its own.** If someone sets the head angle limit to 33 degrees, the
  edge-to-brake time to 70 ms, or the longest single loop gap to 15 ms, the build stops with a message.
  Each of these has its own test.
- **What is not done:**
  1. The chip image was not built. The chip's toolkit (pico-sdk) is not installed in this workspace. The
     core code was compiled for the chip's processor without warnings.
  2. Nothing was run on the real robot.
  3. Two of the 31 protocol scenarios use figures that are out of date for revision C. One commands a
     30-degree head angle, now outside the allowed range. The other has a timing window 2.5 ms too
     narrow. They pass 88 of 93 times over three repeats. These belong to the protocol owner to correct;
     I did not loosen them.
- **Cost.** No paid services were used. Applying and checking takes about 5 minutes of computer time. The
  optional rule-removal check takes about 45 minutes.

## Detail

### What changed in the firmware

The patch includes APPLY.md step 7's three diffs: `proposals-mind/poses_firmware.diff`,
`proposals-mind/evidence-ctrl/q1_window_rule.diff` and `proposals/finalfix_firmware.diff`. On top of
them come:

- **G4 loop rule.** The single-gap limit is `rules::max_single_gap_ms` (10 ms) from the generated
  headers, and the 20-tick window is 140 ms. `gen_headers.py` compares these loop figures, and the
  edge-to-brake composition, with `design/spec.json`. It refuses to run under `python3 -O`.
  `tools/gen_headers_negative.py` and 4 ctest entries cover this.
- **Cliff sensors.** Six sensors (bow, side, stern), read on a 10 ms schedule; no scheduled read is ever
  skipped. The side row has an expected floor that depends on the pose. A stale reading counts as no
  floor; its REFLEX `b` value is 255.
- **Reversing.** Retrace log: reversing is allowed only along the path just driven, up to 200 mm and
  within 3 degrees of heading. Any other reverse is refused with ERR_REVERSE_NOT_RETRACE, and the
  allowance is cleared by a turn, by slip or by TALL. A reverse run stops at the allowance with reason
  RETRACE_LIMIT.
- **Arcs.** Arc limiter of 30 deg/s, with the faster wheel at no more than 150 mm/s and no speed boost.
  The reply is OK_CLAMPED.
- **Wheels and posture.**
  - WHEEL_* commands are refused outside STAND with ERR_POSTURE.
  - The wheels hold the ground point during every hip move (0.46 mm of travel, against 35 mm without the
    hold).
  - The hips wait for the wheels to stop.
  - Any wheel start from rest waits 200 ms after a hip move, and waits for a valid slope reading.
- **Slope mode.** On at the first reading of 2.0 degrees or more; off after 500 ms below 1.5 degrees.
  While on: 120 mm/s, 30 deg/s, braking at 1.8 m/s², TALL refused, a TALL robot lowered to STAND.
  Inhibit bit 17 is informational and blocks nothing.
- **Edge reflex by pose.** The robot always brakes first.
  - Standing, after a bow or side trip: backs off 20 mm, measured from the stop point, but only inside
    the retrace allowance.
  - Parked: a bow trip gets no back-off (that needs the bench gate); a stern trip moves forward 20 mm.
  - Tall: no back-off.
  - Sitting: the wheels are held.
- **Knock.** Behind the bench gate; compiled out of the robot build (no `start_knock` symbol).
- **Open questions.** Q1 late rule by loop period, Q2 bound on the sit (motors off), Q8 stop sense
  normally closed, Q12 grace end, Q21 brain-lost sit, Q22 `limits_ext_crc32` over the LIMITS_EXT pages,
  Q24 SIM_INPUT bits and SIM_STATUS.
- **Fixes the new tests found:**
  - A side-row stop used to back off 0 mm.
  - An IMU dropout let the wheels start at 18 mm/s during the settle.
  - A zero-speed WHEEL_VELOCITY stream restarted the wheels during the settle.
  - The ERR_POSTURE detail is now the present posture, as the protocol text says.

### Tests (ctest names are `<exe>.<TEST>`)

| | count |
|---|---|
| before: APPLY step 7 as written | 149 tests, 27 failed (`logs/fw_baseline_ctest.log`) |
| after | 180 tests, 180 passed, about 35 to 38 s |
| unchanged | 106 |
| rewritten to read generated limits or the new rule | 42 |
| rewritten under a new name | 1: `revb_yaw_rate_65_on_the_wire_and_at_the_wheels` became `revb_yaw_rate_cap_on_the_wire_and_at_the_wheels` |
| new in `test_revc.cpp` | 27 |
| new `gen_headers_negative.*` | 4 (unchanged passes; h2_3300, edge_to_brake_70 and single_gap_15 each stop the build) |

Every test is listed by name and class in `logs/test_classification.txt`. `host_smoke.py` now reads its
speed, yaw rate and protocol version from `limits.json` and `messages.json`, and it passes.

Figures printed by `test_revc` (`logs/test_revc_output.log`):

- **Cliff schedule:** 3001 sequences searched, no mark skipped, each read at most 11 ms after its mark.
- **Edge to brake:** 400 runs, worst 54 ms (spec 55).
- **Q1:** 5, 6 and 7 ms loops never latch; an 8 ms loop latches after 19 ticks; a single 11 ms gap
  latches and a 10 ms gap does not.
- **Brain lost:** worst 1288 ms (tall and still, 7 ms ticks); uneven ticks 1303 ms.
- **Q12:** SERVO_BUS fault at 355 to 364 ms, WHEEL_BUS fault at 504 to 505 ms.
- **Q2:** a jammed hip has its motors off at 1265 ms.
- **Arc and slope:** arc 29.4 deg/s; slope mode 120 mm/s and 29.4 deg/s, off after 505 ms.
- **Settle:** wheels start 195 ms after STAND.
- **Back-off:** bow 20.3 mm, side 20.3 mm, low allowance 11.3 of 11.8 mm, parked stern +20.1 mm,
  tall 0.06 mm.

Other checks:

- Clean build: exit 0 with 0 warnings (every target uses -Werror).
- Scenarios over TCP: 88 of 93 runs passed over 3 repeats. The two stale vectors are in SPEC_ISSUES C-9.
- Knock-off core, built on the host and for arm-none-eabi Cortex-M33: 0 warnings.

### Rule-removal table

34 entries, 32 caught: `logs/mutation_table.md`, and in full in the firmware VERIFICATION.md section C.3.
`mutate.py` reproduces the table on any copy (`mutate.py ROBOT_DIR WORK_DIR [N...]`); it only edits its
own scratch copy. Entries 28 and 33 were run again with the bundle's script on the fresh copy, and both
were caught (`logs/mutate_bundle_check.log`).

### For the brain and integration engineers

- **Refusal codes:**
  - ERR_REVERSE_NOT_RETRACE (32): detail = remaining retrace allowance in mm.
  - ERR_POSTURE (26): detail = the present posture. Used for WHEEL_* outside STAND and for TALL in slope
    mode.
  - ERR_VERSION: for HELLO with minor version below 1.
  - ERR_DEV_ONLY (24): KNOCK on the robot build.
  - OK_CLAMPED: arcs, with the YAW_RATE and SPEED bits.
- **Stop reasons:**
  - CLIFF_SIDE (24), RETRACE_LIMIT (25), SLOPE_MODE (26).
  - A stale or missing reading gives NO_FLOOR (9).
  - A side trip sets both the CLIFF_BOW and CLIFF_STERN inhibits.
  - Inhibit bit 17 means SLOPE_MODE and blocks nothing.
- **SIM_STATUS (0xF0):** host build only, every 10 ms.
  - Fields: t_ms, torque_cap_permille, current_cap_mA, the light fields, stop_kind
    (NONE/EMERGENCY/PLANNED/SLOWING/POWER_CUT), brake_mm_s2 (the deceleration in use, 0 when not
    stopping), flags, and retrace_allowance_mm.
  - Flags: SLOPE_MODE bit 0, RETRACE_ACTIVE bit 1, BACKOFF bit 2, WHEEL_HOLD bit 3, SETTLE bit 4.
  - SIM_INPUT 2.1 adds the stalled and cliff_stale bits and six cliff_mm values.
- **Behaviour to plan for:**
  - RENEW keeps a WHEEL_VELOCITY intent alive, so send v=0 to stop.
  - The wheels wait 200 ms after any hip move (SETTLE flag).
  - In scenarios, "standing" means HALT plus a 250 ms wait.
- **CRCs:** limits_crc 0x229E3EF4; LIMITS_EXT CRC 0x6B891F21 (Glide) and 0x4A41C1CD (no hips).

### Files

| file | what |
|---|---|
| `firmware.diff` | `diff -ruN` of `firmware/`, text only, 36 files |
| `base.sha256` | the 56 base files the diff expects |
| `REGENERATE.md` | apply and check, with the expected results |
| `mutate.py` | the rule-removal table, runnable on any copy |
| `logs/` | the evidence named above; each log is under 1 MB; scratch paths are shown as `$S` |

The fresh-copy check order was: design REGENERATE steps 0 and 1, then the protocol bundle, then this
bundle. Base check, dry run and apply all exited 0, and the tree was identical to the tested copy. The
build had 0 warnings, ctest passed 180 of 180 and host smoke passed (`logs/fresh_check.log`). After the
last documentation change, the diff was regenerated and applied again on a fresh base folder:
`diff -rq` exit 0 (`logs/fresh_recheck.log`).

## Integration lane update (2026-12-16): `firmware.diff` re-made

Running the firmware against the brain's virtual controller side by side (APPLY step 10, the differential test)
found three faults in the firmware; the integration lane fixed each at its cause and re-made `firmware.diff`
(allowed by its task; previous sha256 `83ede29d...`). Recorded as firmware `SPEC_ISSUES.md` C-10 to C-12.

| Entry | Fault | Fix | Test (fails without the fix) |
|---|---|---|---|
| C-10 | STATE reported the wheel hold's hub speed as body speed: the hubs turn 35.2 mm during a posture change while the body stands still | `controller.h` `posture_v_mm_s_`; `motion.cpp` step_wheels records the hold speed; `send_state` subtracts it | `revc_state_speed_is_the_body_not_the_hold_hub` (`apply/integration/logs/mut_fw_state_speed.log`) |
| C-11 | a timed light stayed on one 5 ms tick past its duration (105 ms for 100) | the light expiry runs right after the inputs are read, before commands | `revc_timed_lights_end_in_the_tick_their_time_runs_out` (`mut_fw_lights.log`) |
| C-12 | from an arc straight into a spin, the turn rose at the brake rate and passed the arc cap while the body still moved forward | the arc rule applies while the target or the present forward speed is above 0 | `revc_arc_to_spin_keeps_the_arc_cap_and_the_acceleration_rule` (`mut_fw_arc.log`): worst speed-up 3 mm/s per tick, turn at most 29.0 deg/s |

- Files in the diff that changed: `core/include/risha/controller.h`, `core/src/controller.cpp`,
  `core/src/motion.cpp`, `tests/test_revc.cpp`, `README.md`, `VERIFICATION.md` (figures block re-made by
  `tools/make_figures.py`), `SPEC_ISSUES.md`. The file list (36 files) is unchanged.
- Expected results that change from `REGENERATE.md`: ctest `100% tests passed, 0 tests failed out of 183` (3 new
  tests in `test_revc`); `run_scenarios.py --repeat 3`: 93 of 93 with the protocol's re-made vectors (protocol
  C-8; before, 88 of 93). One scenario has a narrow window (`scn_b_slope_rule`, event within 25 ms) and missed it
  once in nine runs on a loaded machine; alone it passed 3 of 3 (`apply/integration/logs/scenarios_slope_rule_alone.log`).
- The mutation table of this bundle (`mutate.py`, 34 entries) was not re-run; the three new rules have their own
  removals above.
- New diff: `firmware.diff` sha256 `3c5a87a6a3efbb4f87e211eddedf246e12439eb914cb5a49d52d20dd44f77846`, 294275 bytes. Applied on a fresh copy of the base by following `apply/LANDING-MIND.md`
  (`apply/integration/logs/fresh_landing.log`).

## CHECK-MIND fix round 1 (2026-12-16): `firmware.diff` re-made

The independent check of the mind-side bundles (`apply/CHECK-MIND.md`) found M1, M3 and M5 in the firmware. Each
was fixed at its cause, with a test that fails when the rule is removed. Recorded as firmware SPEC_ISSUES C-13.

| Finding | Cause and fix | File | Test (fails without it) |
|---|---|---|---|
| M1: the wheel start settle of a WHEEL_MOVE after a hip move had no unit test (check mutation F24 passed 183 of 183) | test gap | `tests/test_revc.cpp` | new `revc_wheel_move_waits_the_start_settle_after_tall_to_stand`: WHEEL_MOVE sent 0 to 3 ticks after TALL to STAND ends, STATE on even and odd ticks; no wheel speed out and none reported for `wheel_start_settle_ms` less one tick, the drive starts within the settle plus 3 ticks |
| M5: one STATE frame of 4 mm/s, 10 ms after a hip move ended | a drive accepted in the tick a hold ended took the wheels out of the hold at once; the hold's last mm/s, braked out next tick, counted as body speed (and about 0.04 mm odometry). Now a drive accepted while a hold brakes out keeps that braking the posture's until rest (`comp_out_`); the drive still waits the settle | `core/src/motion.cpp` (step_wheels) | the same test: with the old condition, 1 STATE frame of 4 mm/s inside the settle (mutation M37) |
| M3: "no back-off in TALL" tested only as a whole (F16 and F17 each survived alone) | test gap; the decision was inline in `safety_step` | `core/src/safety.cpp` (decision moved, unchanged, into `Controller::edge_backoff_dir`), `core/include/risha/controller.h` (`edge_backoff_dir` and `backoff_limit_mm` are public read-only calls) | new `revc_no_backoff_in_tall_each_layer`: layer 1, in TALL none of 128 trip cases gives a direction; layer 2, the TALL figure is `rules.backoff_tall_mm` (0) both ways; standing the same calls give +1 and `backoff_stand_mm` |

Mutations, each applied alone, the named tests run (`logs/fix1_single_test_mutations.log`):

| Mutation | `revc_no_backoff_in_tall_each_layer` | `revc_wheel_move_waits_the_start_settle_after_tall_to_stand` | `revc_edge_reflex_by_pose` | `revc_wheel_start_settle_after_hip_move_and_imu_loss` |
|---|---|---|---|---|
| F16 back-off decided in any posture but SIT | fails | passes | passes | passes |
| F17 TALL back-off figure taken from STAND | fails | passes | passes | passes |
| F24 WHEEL_MOVE settle removed | passes | fails | passes | passes |
| F27 (M5 fix removed) | passes | fails | passes | passes |

The bundle's `mutate.py` now has 37 entries: M25, M32 and M33 point at `edge_backoff_dir`; M35 (F17), M36 (F24)
and M37 (M5) are new. Run on M19, M20, M25, M32, M33, M35, M36, M37 (Release with ASan and UBSan, full suite
each): **8 of 8 caught**; M25 and M32, which survived before, are caught by `revc_no_backoff_in_tall_each_layer`;
the restored copy passes 185 of 185 (`logs/fix1_mutation.log`). The other 29 entries change no line touched here
and were not re-run.

- Tests before and after: 183 then **185** (`logs/fix1_ctest.log`, Release, `ctest -j2`, 22.2 s; the integration
  run's own ctest is in `apply/integration/logs/`). New: the two tests above. None changed, removed or skipped.
- Files in the diff that changed: `core/include/risha/controller.h`, `core/src/motion.cpp`, `core/src/safety.cpp`,
  `tests/test_revc.cpp`, `README.md` (185 tests), `SPEC_ISSUES.md` (C-13), `VERIFICATION.md` (summary, C.1,
  C.3 rows, the figures block re-made by `tools/make_figures.py`). The file list (36 files) is unchanged.
- New diff: `firmware.diff` sha256 `5bf9f98440b3d3a0ae0b23d01e65910d173cdf5c2ed3d502890a20588ec67767`,
  304416 bytes (previous `3c5a87a6...`). Applied on a fresh copy of the base by following `apply/LANDING-MIND.md`
  (`apply/integration/logs/fix1_fresh_landing.log`: every step as expected; its `run_all.sh` ALL PASSED).
- Behaviour: no limit and no figure changed. The only change a person could see is the speed in the telemetry: 0
  instead of 4 mm/s for one 10 ms report.

## CHECK-MIND round 2 (2026-12-16): `firmware.diff` re-made

The re-check of the fix round (`apply/CHECK-MIND.md`, "Re-check, round 1") found M102 and M103 in the firmware: two
edge rules built in two layers, where the second layer hid a fault in the first. Both are test gaps (no behaviour
was wrong); each is fixed with a test per layer that fails when that layer alone is removed. Recorded as firmware
SPEC_ISSUES C-14. Progress: `design/rev-c/PROGRESS-install-mind-fix-2.md`.

| Finding | Cause and fix | File | Test (fails without it) |
|---|---|---|---|
| M102: the reflex could stop asking `edge_backoff_dir` (the decision inline without the posture check) with 185 of 185 passing (check mutation N01) | the layer-1 test called `edge_backoff_dir` directly; through the whole chain the TALL figure (0 mm) held the wheels anyway. The check proposed raising the TALL figure with a `BuildConfig` for the test: not possible, `BuildConfig::backoff_mm` can only lower the generated figures, and that rule is kept. Instead the core records the direction the reflex decided at its last cliff trip (`Controller::last_edge_backoff_dir()`, observer only, nothing in the core reads it) | `core/include/risha/controller.h`, `core/src/safety.cpp` (one line after the decision) | `revc_no_backoff_in_tall_each_layer`, new whole-chain part: in TALL a parked trip of each row (bow, stern, side) decides 0 and moves under 0.5 mm (0.06 mm, the brake settling); standing, a parked stern trip decides +1 and moves 20.1 mm (the observer is live) |
| M103: "no back-off toward a row that has no floor" (layer 1 the decision, layer 2 the back-off's own stop on the other row): each layer alone could be removed with every test passing (N03, N04) | test gap | `tests/test_revc.cpp` | new `revc_no_backoff_toward_a_row_with_no_floor_each_layer`: layer 1 by direct call (moving bow or side trip with the stern row off: 0; parked stern trip with the bow or side row off: 0; the same calls without the second row: -1 and +1); layer 1 through the whole chain: stern row off before the drive, bow trip at 150 mm/s, decided 0, reversed 0.00 mm, sat; bow row off before standing, parked stern trip, decided 0, moved 0.00 mm, sat; layer 2 forward: the bow row trips as the forward back-off starts, it stops after 0.38 mm of the 20 mm. Layer 2 in reverse: `fix_p07_backoff_stops_when_the_other_row_triggers` (unchanged) |

Mutations (each alone, Release, full ctest of 186; `logs/fix2_mutations.jsonl`, the round's own tool
`logs/fix2_mut.py`, run in a copy of the private tree):

| Mutation | Rule removed | Result |
|---|---|---|
| N01 | the reflex asks `edge_backoff_dir` (inline decision, no posture check) | CAUGHT: `revc_no_backoff_in_tall_each_layer` (survived in the re-check) |
| F16 | back-off decided in any posture but SIT | CAUGHT: `revc_no_backoff_in_tall_each_layer` |
| F17 | TALL back-off figure from STAND | CAUGHT: `revc_no_backoff_in_tall_each_layer` |
| N03 | layer 1: a moving bow trip reverses with the stern row off | CAUGHT: `revc_no_backoff_toward_a_row_with_no_floor_each_layer` (survived in the re-check) |
| N04 | layer 1: a parked stern trip drives forward with the bow row off | CAUGHT: the same (survived in the re-check) |
| L2R | layer 2, reverse: no stop when the stern row trips | CAUGHT: `fix_p07_backoff_stops_when_the_other_row_triggers` |
| L2F | layer 2, forward: no stop when the bow or side row trips | CAUGHT: `revc_no_backoff_toward_a_row_with_no_floor_each_layer` (no test before) |
| N03b, N04b | both layers | CAUGHT: `fix_p07_backoff_stops_when_the_other_row_triggers` and the new test |
| OBS | the observer never set | CAUGHT: both tests (the observer the tests read is live) |

The bundle's `mutate.py` now has 42 entries: M38 (N01), M39 (N03), M40 (N04), M41 (L2R), M42 (L2F). Run on
M38 to M42 (Release with ASan and UBSan, full ctest each): **5 of 5 caught**; the restored copy passes 186 of 186
(`logs/fix2_mutation.log`). The other 37 entries change no line touched here and were not re-run.

- Tests before and after: 185 then **186** (`logs/fix2_ctest.log`, Release, `ctest -j2`, 23.7 s). New:
  `revc_no_backoff_toward_a_row_with_no_floor_each_layer`. Extended (its old checks unchanged, a whole-chain part
  added): `revc_no_backoff_in_tall_each_layer`; the `trip()` helper of `test_revc.cpp` also returns the decision.
  None removed, skipped or weakened.
- Files in the diff that changed: `core/include/risha/controller.h`, `core/src/safety.cpp`, `tests/test_revc.cpp`,
  `README.md` (186 tests), `SPEC_ISSUES.md` (C-14), `VERIFICATION.md` (summary, C.1, C.3 rows M38 to M42, the
  figures block re-made by `tools/make_figures.py`, `logs/fix2_make_figures.log`). The file list (36 files) is
  unchanged.
- New diff: `firmware.diff` sha256 `a91cba36abf38e1e210a172b64fe10367e6f3e843cd09f71f5a917966b16fc63`, 314535 bytes (previous `5bf9f984...`). Applied on a fresh copy
  of the base by following `apply/LANDING-MIND.md` (`apply/integration/logs/fix2_fresh_landing.log`).
- Behaviour: no limit, figure or decision changed. Memory: `sizeof(Controller)` 8984 to 8992 bytes (host build).

## CHECK-MIND round 3 (2026-12-16): `firmware.diff` re-made

The re-check of round 2 (`apply/CHECK-MIND.md`, "Re-check, round 2") found M202 and M204 in the firmware (M201 and
M203 are the brain's). Both are test gaps: no behaviour was wrong, no limit changed. Firmware SPEC_ISSUES C-14
(round 3 paragraph). Progress: `design/rev-c/PROGRESS-install-mind-fix-3.md`.

| Finding | Cause and fix | File | Test (fails without it) |
|---|---|---|---|
| M202 (minor): the forward back-off's stop on the **side** row (`other = kRowBow \| kRowSide`) had no test; the check's R04 (stop on the bow row only) passed 186 of 186 | the layer 2 forward case tripped only sensor 0 (bow) | `tests/test_revc.cpp` | `revc_no_backoff_toward_a_row_with_no_floor_each_layer`, layer 2 forward now a loop over sensor 0 (bow), 4 and 5 (side): a parked stern trip decides +1, the second sensor trips as the wheels start, each stops after **0.38 mm** of the 20 mm (limit `0.4 x backoff_stand_mm` = 8 mm, read from the generated header) |
| M204 (nit): the observer `last_edge_backoff_dir()` recorded what `edge_backoff_dir` returned, not what the sit was given; the check's R01 (observer kept, sit given an inline decision without the posture check) passed 186 of 186 | observer set in the reflex, one line before the sit | `core/src/motion.cpp` (`start_reflex_sit` records `dir` when `backoff_allowed`, before any early return and before the posture's figure), `core/src/safety.cpp` (the reflex clears the observer at each trip), `core/include/risha/controller.h` (comments) | `revc_no_backoff_in_tall_each_layer` (unchanged; it now reads what the sit received): in TALL each parked trip decided 0, moved 0.06 mm; standing, a parked stern trip decided +1, moved 20.1 mm |

Mutations (each alone, Release, full ctest of 186; `logs/fix3_mutations.jsonl`, the round's own tool
`logs/fix3_mut.py`, run in a copy of the private tree, restored and compared with `cmp` afterwards, rebuild exit 0):

| Mutation | Rule removed | Result |
|---|---|---|
| R01 | the check's survivor: observer set from `edge_backoff_dir`, the sit given an inline decision without the posture check | CAUGHT: `revc_no_backoff_in_tall_each_layer` (survived in the re-check) |
| R01b | the sit given the inline decision, the reflex's observer line as it is | first try did not build (`-Werror`, unused `dir`), so the compiler refuses it; with `(void)dir;` added: CAUGHT, `revc_no_backoff_in_tall_each_layer` |
| O1 | `start_reflex_sit` no longer records the direction (observer dead) | CAUGHT: both edge tests |
| N01 | round 1's survivor, repeated (inline decision in place of `edge_backoff_dir`) | CAUGHT: `revc_no_backoff_in_tall_each_layer` |
| R04 | the check's survivor: the forward back-off stops on the bow row only | CAUGHT: `revc_no_backoff_toward_a_row_with_no_floor_each_layer` (survived in the re-check) |
| R04b | the forward back-off stops on the side row only | CAUGHT: the same |

The bundle's `mutate.py` now has 44 entries: M43 (R04), M44 (R01). Run on M38, M43 and M44 (Release with ASan
and UBSan, full ctest each): **3 of 3 caught**; the restored copy passes 186 of 186 (`logs/fix3_fw_bundle_mutation.log`).
M39 to M42 touch lines this round did not change and were not re-run; M38's anchor line is unchanged.

**Found on the way: a stale entry in `mutate.py`.** An anchor check of all 44 entries against the private copy
(each entry's text must be found in its file) showed that M24 ("parked bow trip: no back-off while the bench gate
is shut") no longer applied: its text was the `} else if (...) {` line the reflex had before the decision moved
into `edge_backoff_dir` (fix round 1), so a full run would have printed "PATTERN COUNT 0" for it. Rounds 1 and 2
ran only subsets and did not see it. The anchor now follows the code (`if (now_rows == kRowBow &&
lim::rules::backoff_no_allowance_enabled) return -1;` becomes `if (now_rows == kRowBow) return -1;`). Run:
CAUGHT, `revc_edge_reflex_by_pose` (1 of 186 failed; restored copy 186 of 186; `logs/fix3_fw_bundle_mutation.log`).
All other 43 anchors are found exactly once; brain `mutations.py`: all 68 found exactly once.

- Tests before and after: 186 and **186** (`logs/fix3_ctest.log`, Release with ASan + UBSan, `ctest -j2`, 23.5 s;
  build 0 warnings). Extended: `revc_no_backoff_toward_a_row_with_no_floor_each_layer` (the forward layer 2 case
  for sensors 4 and 5; the sensor 0 case unchanged). None removed, skipped or weakened.
- Files in the diff that changed: `core/include/risha/controller.h`, `core/src/motion.cpp`, `core/src/safety.cpp`,
  `tests/test_revc.cpp`, `SPEC_ISSUES.md` (C-14, round 3 paragraph), `VERIFICATION.md` (summary, C.1, C.3 rows M43
  and M44, figures block re-made by `tools/make_figures.py`, `logs/fix3_make_figures.log`). The file list (36
  files) is unchanged. `sizeof(Controller)` unchanged (8992 bytes, host build).
- New diff: `firmware.diff` sha256 `18d1726c4d9c2d3415ab437df863304da1b54a380623db226c469f1884257718`, 317146 bytes (previous `a91cba36...`).
  Applied to a copy of the base it gives the private tree byte for byte; applied on a fresh copy of the base by
  following `apply/LANDING-MIND.md` (`apply/integration/logs/fix3_fresh_landing.log`).
- Behaviour: no limit, figure or decision changed.
- Not done: nothing left from M202 or M204.

## CHECK-MIND round 4, closing stage 2 (2026-12-17): `firmware.diff` re-made

The re-check of round 3 (`apply/CHECK-MIND.md`, "Re-check, round 3") left one nit in the firmware, M304: two details
of the observer `last_edge_backoff_dir()` (the direction the reflex sit was given; a test aid, it moves nothing)
were untested. No code changed; one test was added. Progress: `design/rev-c/PROGRESS-close-mind.md`.

**For the founder.** One more test for the controller, for a note it keeps for testing. Nothing about how the robot
moves changed. Cost USD 0; nothing run on hardware.

| Finding | Fix | File | Test (fails without it) |
|---|---|---|---|
| M304 (nit) | the two-trip test the check recommended. (a) A parked stern trip decides +1; the bow row trips as the forward back-off starts: that trip decides no back-off, so the observer reads 0, not the first trip's +1; the robot sits. (b) Standing with a hand on the left grip (held): a parked stern trip decides +1 and the sit is only remembered (the early return while held): the observer reads +1, nothing moves (0.00 mm in 200 ms), and the robot sits 1745 ms after the hand lets go. The virtual controller's twin is `test_m304_the_edge_observer_after_a_second_trip` (brain bundle) | `tests/test_revc.cpp` | `revc_edge_observer_after_a_second_trip` |

Mutations (`mutate.py`, Release with ASan + UBSan, full ctest each; `logs/close4_fw_bundle_mutation.log`):

| Entry | Rule removed | Result |
|---|---|---|
| M44 | (round 3, re-run: its test file changed) the sit given an inline decision | caught: `revc_no_backoff_in_tall_each_layer` (1 of 187) |
| M45 (new) | the reflex no longer clears the observer at a new trip (the check's S11, which survived 186 of 186) | caught: `revc_edge_observer_after_a_second_trip` (1 of 187) |
| M46 (new) | the observer lost at `start_reflex_sit`'s early return while held | caught: the same (1 of 187) |
| (probe) | the check's S10: the observer recorded only after the early return for a body that is not a Glide or whose motors are off | **not caught** (187 of 187). That early return happens only when the motors are already off while the robot is not seated, a state no test input reaches (in the virtual controller I tried six fault inputs together with a stern trip: each either seats the robot at once, so the reflex does not run, or keeps the motors on). The observer moves nothing; reported, not added to the list |

The restored copy passes 187 of 187 after each run.

- Tests before and after: 186, then **187 of 187** (`logs/close4_ctest_tail.log`, Release with ASan + UBSan,
  `ctest -j2`, 21.1 s; build exit 0). None removed, skipped or weakened.
- Files in the diff that changed: `tests/test_revc.cpp`, `README.md` (187 tests), `VERIFICATION.md` (summary, C.1,
  C.3 rows M45 and M46, figures block re-made by `tools/make_figures.py`, `logs/close4_make_figures.log`). The file
  list (36 files) is unchanged.
- New diff: `firmware.diff` sha256 `4015cca9347a3be0132482622674cc834b5e14fa012076de9e81977fa9e417c9`, 320753 bytes
  (previous `18d1726c...`). Applied to a copy of the base it gives the private tree byte for byte; applied on a fresh
  copy of the base by following `apply/LANDING-MIND.md` (`apply/integration/logs/close4_fresh_landing.log`).
- Behaviour: no limit, figure or decision changed.

## CHECK-MIND round 4.1, closing stage 2 (2026-12-17): `firmware.diff` re-made

The re-check of round 4 (`apply/CHECK-MIND.md`, "Re-check, round 4 (closing stage 2)") left one nit in the firmware,
M405: no C++ test read a reverse (-1) decision from the observer `last_edge_backoff_dir()` (a test aid; it moves
nothing); its mutation F01 (record only forward decisions) survived 187 of 187. No code changed; one check was
added to an existing test. Progress: `design/rev-c/PROGRESS-close-fix-mind-1.md`.

**For the founder.** One more check in an existing controller test. Nothing about how the robot moves changed. Cost
USD 0; nothing run on hardware.

| Finding | Fix | File | Test (fails without it) |
|---|---|---|---|
| M405 (nit) | `revc_edge_reflex_by_pose`: standing, driving forward at 150 mm/s, a bow trip reverses; the test now also requires `CHECK_EQ(a.dir, -1)` (the decision the reflex took, read through the observer). The parked stern trips of the next tests read +1, so both directions are read in C++, as in the virtual twin `test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2` | `tests/test_revc.cpp` | `revc_edge_reflex_by_pose` |

Mutations (`mutate.py`, full ctest each; `logs/close41_fw_bundle_mutation.log`):

| Entry | Rule removed | Result |
|---|---|---|
| M47 (new) | the observer records only forward decisions (the re-check's F01) | caught: `revc_edge_reflex_by_pose` (1 of 187); restored copy 187 of 187 |

The fix round's own run of F01 on a Release copy (`../brain/logs/close41_mutations.jsonl`): caught by the same test.

- Tests: **187 of 187** before and after (`logs/close41_ctest_tail.log`, Release build of the private copy, 40.9 s;
  build exit 0). `tools/make_figures.py --check`: "figures match; ctest passed" (`logs/close41_make_figures_check.log`;
  the new check prints nothing, so the figures block is unchanged). None removed, skipped or weakened.
- Files in the diff that changed: `tests/test_revc.cpp`, `VERIFICATION.md` (summary line, C.3 row M47). The file list
  (36 files) is unchanged.
- New diff: `firmware.diff` sha256 `48755390158f6186f36d720850357d8930cd9c54f486917597c50dd80eaa8fb6`, 321,412 bytes
  (previous `4015cca9...`). Applied to a copy of the base it gives the private tree byte for byte
  (`logs/close41_firmware_diff_check.log`); applied on a fresh copy of the base by following `apply/LANDING-MIND.md`
  (`apply/integration/logs/close41_fresh_landing.log`).
- Behaviour: no limit, figure or decision changed.
