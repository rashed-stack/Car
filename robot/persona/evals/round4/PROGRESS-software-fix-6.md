# Progress: software fix round 6 (after verifier 6: one gate for every movement command), round 4
Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/software-fix-6
Private copy: .../software-fix-6/robot (taken 2026-12-05 08:53 UTC; hashes in orig.sha256; cad, drawings, heldout_r9, caches, firmware build excluded)
Spend so far: USD 0.00 of 0.30
- [x] copy made
- [x] untouched copy for "fails before": .../software-fix-6/orig/robot (brain, persona, protocol; hashes checked against orig.sha256)
- [x] G1 code in private copy: brain/risha_brain/body/gate.py (new: request context, MOTION_COMMANDS); body.py (_send = the one gate, hold counter note_hold/hold_count, stop raises it, one_request on public motions, safety sit exempt, tripwire); link.py (motion_tripwire hook, records only); gestures.py, toolbox.py, reflex.py (requests); session.py (hear raises the counter first, turn/bg tokens, _wrap passes the turn's value, person_started_speaking)
- [x] first brain suite on private copy: 1167 passed, 1 failed (test_w4_5 offline edge: passed alone 3 of 3; machine was loaded by my G3 trials) -> recheck in later full run
- [x] G3 harness in scratch g3/ (g3lib.py, kinds.py, run_g3.py; simulated time, whole stack; stand-in model scripted by the words)
- [x] eval mirror: persona/evals/run.py (turn words raise the counter, barge-in hold raises it, tool calls carry the turn's value)
- [x] new tests: brain tests/test_round4_fixes6.py (27: on old code 24 fail, 3 guards pass; logs/new_brain_on_old.log; the third guard is the offline replay after a lost model, added with the model-lost token change in session.py; 27 pass on new code); persona tests/test_round4_fixes6.py (1: fails on old code)
- [x] G4 speed tests: tests/speed.py (best of 15, thread time, gc paused; limit 5 ms unchanged) used in fixes2/3/4 5,000-character tests
- [x] G3 lanes (scratch g3/out): positions 2,099 trials over 54 kinds, bad 0; random 2,400 (seed 61), bad 0; pair 126, bad 0; natural go_to 400 model + 400 offline + 400 capped (700-899 ms after stand-up), bad 0; ungated 0 and no travel past braking + 5 mm in all. The model natural lane first crashed (its scratch state carried a spent cap from the pair lane); rerun in a fresh folder.
- [x] STOP_DESIGN.md (private copy): one gate, senders with lines, request starts, hazard rows
- [x] product prompt: live and A_repair 7519 characters 05ff8004...; C_before3 7484 characters 13509c8d... (unchanged)
- [x] SOFTWARE.md "After verification, round 6" written in the private copy (free checks and landing still to add)
- [x] full brain suite on private copy: 1195 passed (doc counts written to brain README and VERIFICATION); persona 80 passed (persona README and VERIFICATION updated)
- [ ] integration/run_all.sh (free) on the private copy: running
- [x] run_all.sh (free) on private copy: all passed except brain-lost straight (setup "could not stand tall: link lost", as fix rounds 1 and 3); alone 3 of 3 PASS (median 1406.6/1406.4/1404.0 ms). Turning 1449.9 ms PASS. diff 73/73, cross 10-5-0, brain 1195, persona 80, protocol 258, integration 48/48. Recorded in SOFTWARE.md.
- [x] landed 20 files at 10:04 UTC (16 changed, each checked unchanged since 08:53; backups in backup/; 4 new). Fresh copy made; run_all on fresh copy running
- [x] run_all.sh (free) on fresh copy after landing: ALL PASSED (brain 1195, persona 80, protocol 258, 21/21, 48/48 twice, cross 10-5-0, diff 73/73, brain-lost straight 1405.9 ms, turning 1450.15 ms). Recorded in SOFTWARE.md "After landing" and "Not done".
