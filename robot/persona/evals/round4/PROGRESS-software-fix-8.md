# Progress: software fix round 8 (after verifier 8: HALT priority, STOP first, eval barge-in label, one gate), round 4
Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/software-fix-8
Private copy: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/software-fix-8/robot (taken 2026-12-15 19:09 UTC; hashes in orig.sha256; cad, drawings, heldout_r9, caches, firmware build excluded)
Untouched copy for "fails before": /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/software-fix-8/orig/robot
Spend so far: USD 0.00 of 0.30
- [x] copy made
- [x] code (private copy): link.py (urgent HALT: own slot "halt", gives up the waiting command, Preempted; a light etc. re-sent after, a movement command GateHeld; STOP gives up an urgent HALT too), link/__init__.py, body.py (halt(urgent), _send passes _urgent for HALT only), session.py (hear: stop word -> activity read, STOP first, then hold; hold_on_speech urgent HALT, doing=; _wrap W8.4 refuses movement calls with no turn), hold.py docstring (W8.6), persona/evals/run.py (W8.1 order, W8.2 barge-in label via activity(turn_active), moving_calls, W8.3 declared false)
- [x] brain tests/test_round4_fixes8.py 11 tests: new 11 pass, old 11 fail; persona tests/test_round4_fixes8.py 3: new 3 pass, old 3 fail (oldrun/ copy). Changed older test: brain test_round4_software.py test_the_stop_still_cancels_the_background_task (hold now after local_stop)
- [x] first full brain run (before new tests): 1211 passed, 1 failed (that older test, then changed); persona 84 passed
- [x] G3 harness copied to scratch g3/ with G3_LOST=N mode (light answers lost before the words), STOP braking for listed words, HALT/STOP timing
- [x] STOP_DESIGN.md updated in private copy (hold never waits section, sender table lines as of fix 8, hazards, R1/R2/R5)
- [x] prompts unchanged: live and A 7519 chars 05ff8004...; C 7484 chars 13509c8d...
- [ ] G3 lanes started 19:30 UTC (g3/lanes.sh; out/); full brain+persona suites started 19:40 UTC (logs/brain2.log, persona2.log)
- [x] full suites in private copy: brain 1223 passed, persona 87 passed
- [x] G3 lanes done (new code): 16,041 trials, 0 bad, 0 sits after, 0 over braking+5 mm, 0 ungated; max 37.3 mm; HALT/STOP at once in every moving trial; listed words while moving 318, STOP first in 318 (summary g3/summary_new.txt)
- [x] old code lost lanes: lost1 122 of 600 over (max 46.1 mm), lost2 132 of 600 over (max 58.6 mm); listed over 21 of 27 and 27 of 33
- [ ] run_all in private copy started (log scratch runall_copy.log)
- [x] run_all in copy: all passed except doc count (expected; then written by doc_counts.py, check passes) and differential 72/73 once (go_forward_600, py 5.03 s vs cpp 2.55 s); brain-lost 1405.15/1410.3 and 1449.05/1459.7 ms; persona 87, brain 1223, protocol 258, scenarios 21/21, int 48/48, cross 10/5/0
- [ ] differential alone x3 (logs/diff_alone*.txt): run 1 73/73
- draft SOFTWARE section: scratch software_r8.md (to append at landing)
- [x] differential alone x3: 73, 72 (bumper_while_driving), 73 of 73
- [ ] landing next
- [x] landed 20:49 UTC: 13 changed files (all unchanged in repo since copy; backups in scratch backup/) + 2 new tests; SOFTWARE.md section appended
- [ ] run_all on fresh copy after landing (scratch fresh/, log runall_fresh.log)
- [x] run_all on fresh copy: all passed except one speed test once (plan_turn 6.59 ms) and the doc count step it caused; differential 73/73; brain-lost 1403.65/1409.9 and 1449.7/1455.7 ms. Speed tests alone: trio x3 -> 3/3, 3/3, 2/3; plan_turn test alone x3 -> 3/3; probe old 1 of 8 over, new 0 of 8. 'After landing' and 'Not done' appended to SOFTWARE.md
- [x] ALL STEPS DONE (2026-12-15 21:20 UTC). Spend USD 0.00
