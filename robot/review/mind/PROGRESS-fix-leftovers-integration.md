# Progress: leftover fixes, skill clips and flaky tests (items f, g, h)

Private copy: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc-mind/left-integ/robot
Untouched baseline copy (for comparing before landing): .../revc-mind/left-integ/base (taken 15:05 UTC 2026-12-04)

- 15:05 step 0 done: copies made (brain, persona, protocol, firmware, integration, design).
- 15:20 step f (I-7) code done in private copy: brain/risha_brain/tools/toolbox.py (clip_root), app/session.py
  (sets clip_root from listed skills), app/persona.py (shipped skills listed first); tests
  brain/tests/test_fix_leftovers_integration.py (5; 4 fail on old code), integration/tests/test_skill_clips.py
  (3; 2 fail on old code; pass on cpp and py); integration/tools/cross_check.py shipped_clips now plays via
  RishaApp and FAILs if refused (PASS 2 of 2). Brain suite in copy: 687 passed, 1 failed
  (test_b_a_busy_brain_does_not_delay_the_heartbeat, run at nice 19; passes 6/6 alone at normal priority).
  NOT yet landed. Doc counts (brain README/VERIFICATION) not yet updated.
- step g: hunt driver at .../left-integ/hunt/all.sh (integ 20, scen 20, hbtest 20; 2 nice'd busy loops);
  tables in .../left-integ/hunt/<kind>/table.tsv, logs run<i>.log. Resumes where the table stops.
- 15:45 hunt integ (C++ host) 20 runs done, load 1.9-3.7: 18 clean; run 3 test_heartbeat_loss_during_move...
  (posture still TRANSITION after the 20 renewals), run 17 test_stop_during_move (link failure "heartbeat
  helper stopped" -> ERR_POSTURE). Diagnostics added in copy: link.py _helper_stop_reason, hb_helper.py stop
  records (offsets 88-108). run_scenarios.py verbose now prints spine t_ms. scen hunt: scn_b_planned_stop_ramp
  fails often (MOTION_END at 1194.9-1195.0 vs window 1195). Experiments: .../left-integ/exp (rise.py,
  scen_dump.py + analyse.py, stallprobe.py) to run after the hunt.
- 16:55 CAUSES FOUND. (1) scn_b_planned_stop_ramp: runner sent steps exactly on the host's tick grid; fixed in
  firmware/tools/run_scenarios.py (at_ms 0 = half a tick after setup answer). Loaded: before 13/20 runs failed,
  after 0/20 (one 'not run' setup, cause not captured; runner now records why). (2) I-14 and test_heartbeat_loss:
  C++ host stall -> heartbeats read before catch-up ticks -> false LINK_LOST (proof: spine age 100 ms, brain
  largest gap 50 ms, host log 'late 95.9 ms'). Fixed in firmware/host/main.cpp (reader thread with arrival
  times) + CMakeLists Threads. Starvation test exp/starve.py: old 26/30 false LINK_LOST, new 0/30.
  ctest 149/149, scenarios 21/21, integration 48/48, host_smoke ok on new host. (3) test_stop_during_move
  'heartbeat helper stopped' not reproduced (80 focus runs); link.py/hb_helper.py diagnostics added.
  Next: after.sh (integ2 20 + scen3 20 loaded), brain suite + doc_counts, run_all, land, FIXES file.
- 17:15 integ2 (new host, 20 loaded runs, load 2.4-6.7 because of other jobs): 19 clean, 1 false LINK_LOST at load
  6.1 (test_stand_tall_sit_with_tools; host main thread 55 ms late, brain gap 51 ms) -> mitigation not complete.
  firmware/README.md lines for host/main.cpp and run_scenarios.py updated in copy. scen3 running.
- 17:40 scen3 (new runner + new host) 20/20 loaded runs 21/21 (load 3.1-6.4). Persona test r7b manifest froze
  brain/app/persona.py -> persona.py change reverted; shipped-first ordering moved to app/session.py.
  Brain 688 passed, persona 35 passed; brain README/VERIFICATION counts written (688). Next: run_all, land, FIXES.
- 18:15 run_all (copy, nice 5): 14 of 15 passed; brain-lost turning one repeat 1504.0 ms; rerun 3x20 PASS
  (max 1453.7/1455.0 new, 1454.7 old). Landed 16 files (all unchanged in repo since baseline). Post-landing
  fresh-copy checks passed. FIXES-leftovers-integration.md written. ALL STEPS DONE.
