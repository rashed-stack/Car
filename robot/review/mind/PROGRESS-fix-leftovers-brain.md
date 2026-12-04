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
