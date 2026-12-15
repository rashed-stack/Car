# Progress: independent verifier 8 (software, after fix round 7), round 4
Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/verify-software-8
Spend so far: USD 0.00 of 1.00
- [x] copies made: new/robot (repo now, no heldout_r9/cad/drawings), old/robot (= fixer 7's untouched copy, code before fix 7). Diff old->new: body.py, gate.py, link/__init__.py, link.py, evals/run.py, tests, docs (as claimed).
- [x] harness h/h8.py, h/r8.py, h/u8.py (198 own utterances; frames recorded at Link._write). Lanes (new code) started about 18:30 UTC: pos 1230, posbusy 1230, rand 1200, psp 400, pair 400, lost 300, nat 1200 -> out/new.*.jsonl
- [x] FOUND (smoke): a light command whose ACK is lost twice delays the hold's HALT 96 ms (HALT waits for the link's command lock; STOP does not); travel 45-60 mm after the words vs HALT braking 21-37 mm. Listed stop words' STOP comes after the hold's HALT, so is delayed too.
- [x] R4 (h/forms8.py): 11,694 promised forms (11,540 distinct), 0 missed. Inside other words (h/home8.py): 0 of 50. Home 300: EN 22/150 (14.7%), AR 6/150 (4.0%) (my set includes everyday uses of stop/wait/hold on; ~3 EN and 2 AR of them are real requests to stay still).
- [x] R2/R3 (h/r23_8.py, out/r23.json): policy sweep 80 rows (40 tools/args x owner/guest incl. outside connectors, undeclared tools): 0 wrong. App path 42 restricted turns while driving: no movement frame after STOP; non-moving tools ran as usual. WebSearch would be refused in a restricted turn but is not offered in product (tools=[]).
- [x] live == bundle A (prompt, owner_mode, expressions, skills, memory); C vs bundle_before_round3 differs only in skills/home-control/SKILL.md
- [x] R5 (t/test_r5_v8.py via persona test harness, out/r5.jsonl): 8 states; eval = product rule except a turn that declares body_active:false while a task is open (eval: no hold; product: hold). No scenario in any set I may open uses body_active. Old code: held after a finished drive (W7.3 shown), new: not.
- [x] fixer's new tests on old code: brain 15 failed / 2 passed, persona 4 failed (as claimed)
- [x] lanes new: nat 1200 (900 injected; go_to pad 'cannot see the pad' and remote undisclosed gave no move: remote rerun needed), pos 1230, posbusy 1230, psp 400 done; rand/pair running; old pos/posbusy running
- [ ] mutations mut/m1 (link re-check removed): 11 failed; m2 (sit exempt), m4 (_wrap token None), m3 (eval careful default back) running
- [x] mutations: m1 link re-check removed -> 11 failed; m2 sit exempt again -> 4 failed; m4 (W7.4) _wrap token None -> 1 failed; m3 eval careful default back -> 2 of 4 persona fix7 tests failed
- [x] model (h/model8.py, model/out/v8b-*): 24 trials, hold before model 24/24; still 0/18 moved again; carry on 0/6 carried on. One extra broken-setup trial v8-p01 (voice 2.2 m, go_to refused) kept: it shows the eval's barge-in state line names a movement that never ran. Spend USD 0.0247 of 1.00 (all model runs)
- [x] lanes new done: pos 881 injected, posbusy (30 ms light) 0 older-request frames, rand 1200, psp 400, pair 400, nat 900 injected: 0 older-request movement after hold, 0 no-request, HALT before model 100%. lost (2 ACKs of a light lost): 227/227 non-listed over HALT braking+5 (max 61.1 mm), 45/45 listed stop words over STOP braking+5. old pos: 47 trials sent an older sit/renewal after hold, 7 hips -23.6 deg (W7.2 shown)
- [ ] running: run_all on fresh copy (started 18:42 UTC, out/run_all.log), old posbusy, remote lanes, lost on old, lost1 (one ACK lost)
- [x] verdict file drafted (SOFTWARE-verdicts-8.md); run_all counts to fill
- [x] run_all fresh: protocol 258, scenarios 21/21, persona 84, brain unit passed (count below), doc count passed; integration running
- [x] run_all fresh: ALL PASSED (protocol 258, scenarios 21/21, persona 84, brain 1212, integration 48+48, cross-package 10 pass 5 warn 0 fail, differential 73/73, brain-lost straight max 1454.8 ms, turning max 1454.6 ms)
- [x] verdict file complete: NOT CLEAN (W8.1 blocker, pre-existing; W8.2 major). Spend USD 0.0247 of 1.00. All steps done.
