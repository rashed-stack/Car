# Firmware install of revision C (the spine): report

## For the founder (read this first)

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
