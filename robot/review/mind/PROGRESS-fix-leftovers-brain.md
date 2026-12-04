# Progress: leftover fixes, brain and controllers

Private copy: scratchpad/revc-mind/left-brain/robot (work) and scratchpad/revc-mind/left-brain/orig (untouched
copy of /home/user/Car/robot taken 2026-12-04 07:10 UTC, for old-code proofs).

- 07:10 step 0: copies made; baseline run_all.sh on the untouched copy started (log run_all_before.log).
- step a (07:15-07:20 UTC) done in the private copy: policy.py house_class + house_controls in policy_defaults.json; tests
  brain/tests/test_fix_leftovers.py (51 Q25 tests: 43 fail on old code, 8 comfort/grant guards pass on both);
  two old assertions tightened (turn_on with no entity now refused for guests); cross_check.py FAILs (old brain:
  7 of 7 allowed, rc 1; new: PASS). FIXES-brain-and-app.md note still to add at landing.
  Baseline run_all on old copy: protocol scenarios 18 of 21 at load 2.0 (flaky, as in the re-check).
- step c (by 07:20 UTC) done in the private copy: virtual_mcu/core.py SIT_ARRIVE_MARGIN_MS=300, measured-hips rule in
  reflex sit and posture sit, raise_fault(limp=False) for the late hip; run_diff.py Q2 entry removed;
  integration/tests/test_review_fixes.py: Q2 test flipped to DIFFER + new FAIL test for cross_check.
  3 new brain tests (old code: 3 fail; motors off at 785 ms old vs about 1074 expected). servo_bus_silent
  diff alone: agree. Full diff run still to do (final run_all).
- step d (by 07:23 UTC) done in the private copy: app/spend_estimate.py (StreamTally), session.py counts a cut-off turn
  (estimate added to the SpendMeter, event spend_estimated, TurnResult.cost_estimated_usd); list prices per role
  in model_routing.json. 4 tests, all fail on old code (old: USD 0.0 added for a cut-off turn).
- step b (07:30-07:50 UTC) code done in the private copy: heartbeat sent by a helper process (link/hb_helper.py,
  real-time class when allowed) that stops when the event loop has not checked in for 1.0 s; stream loops in
  session.py yield every 5 ms; gc.freeze() after start; reconnect race fixed (_reconnect goes round again when the
  link fell during bring-up). Note: a thread version was tried first and still showed 146-228 ms gaps; dropped.
  4 new tests, all 4 fail on old code. 10-minute stress run (new) and 5-minute run (old) started 07:43 UTC.
  The shared computer's load average is 8 to 36 (other teams), far above the asked 2 to 4; reported as measured.
- (found at 13:00 UTC after a restart of the shared computer; not written by the earlier session) finished before the
  restart: stress runs hb/new_600.log, new_600_pi.log, old_300.log, new/old_freeze.log (load average 31-46, far over
  the asked 2-4); brain tests 680 passed (brain_after.log); run_all after (run_all_after.log, 08:35) FAILED several
  steps under the high load; diff rerun (work-after/diff2.txt) 71 of 73 agree, 1 known I-11, 1 DIFFER b_turn_rate_cap.
- 13:05 UTC: computer now idle (load 0.0, 4 cores). Re-running diff and stress runs at the asked load.
  Still open: I-11 known entry (needed for 0 known), step e, final runs, landing, FIXES-leftovers-brain.md.
- 13:25 UTC step c extended (I-11, needed for "0 known"): virtual_mcu/core.py reads a wire SIM_INPUT's cliff/depth
  values one tick later, as the C++ host does; run_diff.py I-11 entry removed (KNOWN is empty);
  test_review_fixes.py I-6 test now expects DIFFER for a 30 ms gap; test_virtual_mcu.py two cliff tests measure
  from the first sample that can read the input (helper _first_sample_after_sim, same window width); new test
  test_c_i11_... in test_fix_leftovers.py. 11 sensor scenarios x3 + servo_bus_silent x3: 33 of 33 agree, largest gap 20 ms.
- step e decided: needs spec figures (depth view never covers the bow cliff spots: nearest seen floor ~93 mm ahead of
  the wheel contact on the centre line, cliff sensors 40 mm ahead and 84 mm to the side). No code. To write up.
- 13:45 UTC step b re-measured (hb2/): new 660 s at load avg mean 4.83 (max 5.5; others' jobs + 2 burners):
  helper max gap 89.8 ms, 1 gap >= 80 ms, 2 controller LINK_LOST, 0 watchdog stops, loop held max 929 ms (gen-2 GC).
  Freeze 3 s (x2): last heartbeat 958 / 980 ms after the freeze, controller reported LINK_LOST. Steal time ~1.5 %
  seen in /proc/stat (VM). Added: helper mlockall + late-gap ring (diagnosis), hb_stress records LINK_LOST detail;
  tools/stall_probe.py (independent RT probe). Old 600 s run in progress; then a second new run with the probe.
- old-code proof of test_fix_leftovers.py (63 tests): old 55 fail, 8 pass (comfort guards + grant); new 63 pass.
- 14:00 UTC: old 600 s (load 5.0): 15 gaps >= 80 ms, max 298 ms, 20 controller LINK_LOST, link up 3.8 % of the time.
  new run 2 (660 s, load 4.9): helper max 97.2 ms, 1 gap >= 80, 1 controller LINK_LOST from a heartbeat gap
  (a=100), 3 watchdog stops (loop held up to 1008 ms by a gen-2 GC of 989 ms wall at nice 19) -> 3 more link drops.
  Probe (RT, unpinned): 77 ms machine stall during the old run, 38 ms during new run 2, none at the 97 ms gap time.
  Ring threshold fixed (65 ms). Run 3 with 4 CPU-pinned probes started 14:01 (hb2/new3_660.json, probe3_cpu*.json).
- 14:01 UTC step d extended: background worker (session._run_background) also counts an estimate when cut off
  (StreamTally.assistant: AssistantMessage usage per message_id, else 4 chars/token); 2 new tests (old: fail).
  prices_about in model_routing.json corrected against the API reference (all figures quoted except deep cache write).
  brain README: rows for hb_helper.py and spend_estimate.py, hb_stress command.
- 14:11 UTC run 3 (660 s, load 4.18 mean, 4 CPU-pinned RT probes): helper max gap 78.7 ms, 0 gaps >= 80, 0 watchdog
  stops, 1 controller LINK_LOST (a=100) at the same moment as a 204 ms stall of CPU 3 seen by the probe (the C++
  stand-in runs simulated time, so after a stall it ticks through the backlog and sees the heartbeat silence).
  Step b measurement finished. Next: final brain suite + doc_counts, persona, run_all new and old, landing, report.
- 14:15 UTC: brain suite 683 passed (doc_counts written). Draft report in scratch left-brain/FIXES-leftovers-brain.md
  ({{...}} placeholders for run_all figures). final_runs.sh running: run_all on new copy (work-final), then on the
  untouched copy (work-old2). All files to land are unchanged in the repo since 07:10 (checked 14:14).
- 14:33 UTC run_all on new copy (load 1-3.7): every step passed except the differential test, 72 of 73 agree,
  0 known, 1 DIFFER b_cliff_two_readings (a 3 ms glitch read twice on the virtual side); 8 repeats of that
  scenario then agreed 8 of 8. ctest 149, protocol 21/21 + 258, persona 35, brain 683, integration 45 + 45,
  cross_check 9 pass 0 failed. run_all on the untouched copy running (work-old2); then one more full diff.
- 14:53 UTC: run_all on the untouched copy (load ~1): all steps passed; diff 71 agree + 2 known (I-11, Q2);
  brain 618, integration 44 + 44, cross_check 8 pass 7 warn (Q25 WARN 7 tools). LANDED 24 files (all unchanged in
  the repo since 07:10; backups of the replaced files in scratch left-brain/landing-backup). Correction note added
  to FIXES-brain-and-app.md. A second full diff on the new code is running (work-final/diff_full2.txt).
  Still to do: FIXES-leftovers-brain.md into review/mind with final figures.
- 15:10 UTC: second full diff on the new code (load 1.1): 73 of 73 agree, 0 known, 0 unexplained.
  Fresh copy of the repo after landing (with the other team's persona changes): brain 683, persona 35,
  cross_check 9 pass 0 failed. FIXES-leftovers-brain.md written to review/mind. ALL STEPS DONE.
  No background processes left. Spend USD 0.00 (no model calls).
