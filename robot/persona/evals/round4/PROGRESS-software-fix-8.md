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
