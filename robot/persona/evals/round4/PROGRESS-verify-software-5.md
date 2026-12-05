# Progress: independent verifier 5 (software after fix round 4)
Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/verify-software-5
Spend: USD 0.035 of 1.00 (27 model trials, no judge)
- [x] fresh copy made (fresh/robot, equals repository at 05:32 UTC; heldout_r9 not copied)
- [x] run_all free steps on fresh copy: all passed except the two brain-lost steps (straight: link lost = V10; turning: max 1504.2 ms > 1500, median 1449.9) while my R1 lanes loaded the machine; reruns alone in logs/brainlost_alone.log
- [x] check 1 R1: 777 trials (data/r1/*.json, scripts/r1_harness.py); races (scripts/races.py); BLOCKER found: gesture frames run after the hold (express lane 20 of 67 held trials; scripts/probe_express2.py)
- [x] check 2 R2/R3: tool walk owner+guest (data/r3_walk.json): clean
- [x] check 3 R4: 16,218 promised forms 0 missed (data/r4_forms.txt); inside words 1 (wait-list); false stops EN 10/151, AR 1/149 (old code 15, 12)
- [x] check 4 R5/R6: live==A, C differs by guest:open + Offline line; r7/r8 scenario hashes unchanged; persona tests 75 passed
- [x] check 5 real model: 27 trials, data/model/, scripts/model_sum.py
- [x] check 6: new tests on old code brain 67 fail/9 pass, persona 8 fail; 3 mutations each caught (11, 1, 1 failing tests); W4 own checks scripts/w4_check.py
- [x] brain-lost reruns alone: straight and turning each PASS twice (logs/brainlost_alone.log)
- [x] verdict file SOFTWARE-verdicts-5.md written: NOT CLEAN, 1 blocker (W5.1), 0 major, 7 minor + MODEL. ALL STEPS DONE.
