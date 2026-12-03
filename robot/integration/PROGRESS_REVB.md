# Integration revision B progress

Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/apply-work/integration
(RISHA_WORK; host build in ./build)

## Done
- 0. Read APPLY, CHANGES, PROTOCOL_ISSUES, PROTOCOL.md section 19 (I-1..I-8 rulings), brain FIRMWARE_FINDINGS
  (F-1: firmware WheelMove phase 0 flips turn direction / drops v in one tick; NOT fixed by firmware builder).

## Next
- 1. run_all.sh green at rev B
- 1a. rig.py (protocol 2.0 HELLO, u32 inhibit, RISHA_WORK), tests/test_brain_on_cpp.py rev B constants
  (CRC 0xCC2DDD83/0x44414F60, TOP/YAW from limits.json, lease-expiry planned-stop ramp, tilt also latches SLOPE):
  20/20 on C++ and 20/20 on py.
- 1b. diff: 44 scenarios moved to rev B numbers (TOP/YAW/REV, HELLO major 1 refused, GET_SAFETY_LIMITS);
  I-3 now checked as a rule (|drift|<=5 each side), BRAIN_ALIVE_LINE a = client phase (each side <= 60),
  travel-cap scenario race removed. First run 35 agree / 6 I-3 / 3 differ; after fixes those 4 agree.
- 2a. diff/scenarios_revb.py: 27 new scenarios (b_* rev B behaviours, i1..i8 rulings) with per-side
  protocol `checks`; run_diff.py checks brake 2000 / accel 600 / speed and yaw caps on every scenario
  (harness/scen.py wheel_rates), retries once if the TEST CLIENT's heartbeat gap >= 80 ms.
- 2b. FIXES (each with a test that failed on the old code):
  - firmware cpp-3: yaw cap rounded up at the wheel outputs (65.25 deg/s, 180 turn +0.86 deg).
    core/src/motion.cpp yaw_rim_cap() floors the rim cap to whole mm/s (now 64.46 deg/s).
  - firmware cpp-4 (= brain F-1): WheelMove phase 0/1 now brake the old motion first (2000) and
    speed up at 600; before: speed-up 1800 mm/s2, 2nd turn -85.2 deg instead of about -88.7.
    tests/test_integration.cpp (3 tests, added to tests/CMakeLists.txt). ctest 111/111.
  - brain py-5: virtual_mcu phase 1 braked a turn and sped up the straight in the same tick
    (2600 slow / 1600 speed-up). tests/test_virtual_mcu.py::test_turn_replaced_by_straight_move_keeps_both_wheel_rules.
- Scenario-script fixes: knock loop var, slope wait 1.5 s, envelope guard held point as a check,
  timing-only obs removed (v_30ms, v_100ms), floor_lost on an absolute schedule, I-4 at-rest = next tick.
- Seen once: cpp LINK_LOST 165 ms after a cliff in b_cliff_two_readings (4 reruns clean). Suspect
  machine load (other builders); harness now records the client's heartbeat gap and retries.
- 3. tools/brain_lost.py (new): real Body+Link over TCP, fresh controller per run, TALL, Body.go at
  250 mm/s; brain "hangs" (heartbeat task cancelled, every write dropped except GET_STATUS, which
  needs no link; telemetry stops at R17 so STATUS polls at 5 ms are the only view).
  C++ 20 runs: last heartbeat -> STATUS shows SIT + MOTOR_ENABLE low: min 1403.8 / median 1408.8 /
  max 1409.1 ms (lower bounds 1388.9 / 1393.95 / 1394.2). py 5 runs: 1385.5 / 1389.6 / 1392.6. Limit 1500.
  Output: $WORK/brain_lost.json, brain_lost_py.json.
- 1 (full). run_all.sh (pipefail added: before, `| tail` hid failures) at 22:07-22:43: build, ctest 111/111,
  smoke, quickstart, run_scenarios 21/21, brain 509, integ 20/20 cpp + 20/20 py, diff 71/71 agree, 0 known,
  0 retries. The script was killed after the diff (another builder's process cleanup, not ours); the
  brain_lost step was rerun alone: 1400.8 / 1408.5 / 1413.5 ms (lower 1386.0 / 1391.6 / 1395.8).
- Mutation check: firmware copy with cpp-3/cpp-4 undone -> all 3 integ tests fail (each variant).
  $WORK/firmware_mutation_check.txt
- 4. e2e: 7/7 pass on C++ (stop, model_lost, edge, pull_plug, go_knock, turn_edge, look_outside),
  e2e/run_e2e_revb.py adds the 2 new ones. look_outside first pass: 2nd look REFUSED by the spine
  (brain clamp used the present H3, the spine the end target of a running head roll; 8.12 C14 step 2).
  FIX py-6 in brain body.py (_joint_goals) + tests/test_body.py::test_look_clamp_counts_a_head_roll_still_running
  (fails on old code: ERR_OUT_OF_ENVELOPE h2_high). Brain pytest 510. Rerun look_outside: pass, H1 148.
  Spend USD 0.0065 total.
- 5 (partial). PROTOCOL_ISSUES (I-1..I-8 decided, I-9, I-10 new), SPEC_ISSUES.md (new), diff/RESULTS.md,
  results.json, last_run.txt, brain FIRMWARE_FINDINGS F-1 status, brain + firmware VERIFICATION notes.
- Next: full run_all again (brain change), then REPORT.md, VERIFICATION.md, README.md.
- run_all #2 (after py-6): all steps passed except diff 70/71: b_preen_right_from_stand_link_lost
  LINK_LOST 50 vs 95 ms = client heartbeat phase in the measurement. Fixed in harness (mark at the last
  heartbeat sent; events timed from the latest mark before them). brain_lost in run #2: 1403.9/1408.85/1409.1.
  Brain/firmware mutation checks done ($WORK/brain_mutation_check.txt, firmware_mutation_check.txt).
- run_all #3 started (final). REPORT.md written with {placeholders} to fill from it; VERIFICATION
  generator at $WORK/make_verif.py.
- run_all #3: all passed except diff 70/71: b_no_floor_bow_while_driving seated 1330 vs 1360 ms (30 > 25).
  Root cause: C++ reads sim inputs before handling commands in a tick, virtual applies SIM_INPUT on receipt;
  with 10 ms sampling one side can see a stimulus one sample later. 10 repeats all agree. Recorded as I-11
  (new, open); run_diff KNOWN now accepts a reaction gap of 26..35 ms as "known: I-11" (never as agree).
  brain_lost run #3: 1404.0/1408.8/1409.0.
- run_all #4 started (final).
- run_all #4 (final): ALL PASSED. ctest 111, scenarios 21/21, brain 510, integ 20+20, diff 71/71 agree
  (0 known, 0 retries, client hb gap max 55 ms), brain_lost 1403.8 / 1408.7 / 1412.1 ms (lower 1388.8 /
  1393.4 / 1395.5), limit 1500.
- 5. DONE: REPORT.md, VERIFICATION.md (generated by $WORK/make_verif.py from the logs), README.md,
  diff/RESULTS.md + results.json + last_run.txt, PROTOCOL_ISSUES (I-1..I-8 decided; I-9, I-10, I-11 new),
  SPEC_ISSUES.md (SI-B1, SI-B2), brain VERIFICATION/FIRMWARE_FINDINGS, firmware VERIFICATION.
- ALL STEPS DONE.
