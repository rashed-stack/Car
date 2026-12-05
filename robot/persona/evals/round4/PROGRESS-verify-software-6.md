# Progress: independent verifier 6 (software after fix round 5)
Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/verify-software-6
Spend: USD 0.00 of 1.00
- [x] fresh copy made (fresh/robot, repository at 07:52 UTC; cad, drawings, heldout_r9 not copied)
- [ ] run_all free steps on fresh copy (logs/run_all.log) running
- [x] BLOCKER candidate W6.1 found: go_to from sitting; an utterance in the ~8 ms between the stand-up's end and the drive's start is held, then the robot drives 1.5 m (data/probe_goto2.json injected; data/probe_goto3_fine.json natural timing 4 of 32 delays 822-828 ms)
- [x] W5 checks on new code (logs/w5_new.log); old code still to run
- [ ] R1 lanes running (scripts/lanes.sh -> data/r1/*.json, logs/lanes.txt)
- [x] check 2 R2/R3 walk (data/walk.json, logs/walk.log; scripts/policy_direct.py): clean
- [x] check 3 R4 forms 11,213 promised forms, 0 missed (data/forms.json); false stops logs/false_stops.log EN 7/151, AR 2/150; inside words: only "كفاية؟"
- [x] check 4: live == A; C vs before_round3 only home-control guest:open + Offline line; r7/r8 scenario hashes OK (FROZEN/MANIFEST); state lines scripts/stateline.py
- [x] check 6 partial: new brain tests on old code: 27 failed, 10 passed (logs/new_brain_on_old.log)
- [x] run_all on fresh copy done (logs/run_all.log): all passed except brain unit 1167 passed / 1 failed (5,000-char timing guard 5.9 ms > 5 ms under load) and so the doc-count step; the guard passed alone 3 of 3 (logs/timing_guard_alone.log). diff 73/73, cross 10 pass 5 warn 0 fail, brain-lost straight max 1409.3, turning max 1454.9: both passed
- [x] check 6: W5 own checks old vs new (logs/w5_old.log, w5_new.log, w51b.log); new persona tests on old: 4 failed; 3 mutations each caught (M1 1, M2 1, M3 3 failing tests; M1b clip-only 1)
- [ ] check 5 model trials running (data/model, logs/model.log); 2 sample trials cost USD 0.004 each
- [x] check 5 model: 24 trials done, USD 0.035 (logs/model_sum.txt). Do not rerun.
- [x] races (logs/races.log); W6.1 also on old code (data/probe_goto2_old.json): pre-existing since fix round 4
- [x] R1 lanes done: drive 231, turn 231, posture 120, express 120, inflight 120 (scripts/r1_sum.py); goto_sit, remote_drive, guest_typed_drive running
- [ ] verdict file
- [x] goto_sit lane: 79 valid of 231 (152 did not start in time, harness), 6 of 79 drove 1,196 mm after the hold (W6.1 confirmed in the lane); remote_drive rerun with disclosure: 80 of 80 held
- [x] verdict draft at scratch draft/verdict.md; waiting for guest_typed_drive lane, then write SOFTWARE-verdicts-6.md
- [x] all R1 lanes done: 1,101 measured trials, 1,088 active, 1,088 held before any model call, 6 movement after the hold (all go_to from sitting, W6.1)
- [x] verdict file SOFTWARE-verdicts-6.md written: NOT CLEAN, 1 blocker (W6.1), 0 major, 5 minor + MODEL. Spend USD 0.035. ALL STEPS DONE.
