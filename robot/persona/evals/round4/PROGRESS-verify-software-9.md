# Progress: independent verifier 9 (software, after fix round 8), round 4
Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/verify-software-9
Spend so far: USD 0.00 of 1.00
- [x] copies made (2026-12-15): new/robot (repo now, no heldout_r9/cad/drawings), old/robot (= fixer 8's untouched copy, code before fix 8). Diff old->new: hold.py, session.py, body.py, link/__init__.py, link.py, evals/run.py, 2 new tests, 1 changed test, docs (as claimed).
- [x] gate (a): every sender to the link found by search is in body.py and matches the STOP_DESIGN.md table (467, 504/533/535/537/538, 557, 596, 806, 1024, 1115, 1127, 1150, 1161, 1176); no other module calls link.command/request/stream/stop.
- [x] harness h/u9.py (665 own utterances), h/h9.py, h/r9.py (from verifier 8's, extended: listed STOP-first, STOP braking, end posture, light re-sent), h/lanes9.sh
- [ ] run_all on fresh copy started 21:20 UTC (logs/run_all.log, RISHA_WORK=rawork)
- [ ] lanes new started 21:35 UTC: pos 1230, psp 400, lost d1 600, lostL d1 120 | rand 2000, natgo 400 | posbusy 1230, pair 400, nat 400, lost d2 600, lostL d2 120 -> out/new.*.jsonl
- [x] R2/R3 (h/r23_9.py, out/r23.txt): policy 80 rows owner+guest, 0 wrong; app path 42 restricted turns while driving: 0 movement frames after STOP; non-moving tools as usual
- [x] R4: forms 11,694 (11,540 distinct) 0 missed (h/forms9.py); home 300 of my own (h/home9.py): EN 15/150 stops (6 real, 9 wrong = 6.0%), AR 10/150 (4 real, 6 wrong = 4.0%); 2 AR real requests not caught; inside other words 1 of 45 ('holdon', a promised spelling)
- [x] R5 (t/test_r5_v9.py eval, h/p5_v9.py product): 13 states; rule-level equal; W8.2 and W8.3 shown on old code, gone on new
- [x] model (h/model9.py, model/out/v9-*): 24 trials (18 still incl. 12 earlier-missed forms + 6 own, 6 carry on); hold before model 24/24 (go_to voice running each time); moved again 0/18; carried on 0/6. Spend USD 0.023 of 1.00
- [x] fixer's new tests on old code (oldt/): brain 11 of 11 fail, persona 3 of 3 fail (2 of the brain ones by API: _urgent field, source text)
- [x] mutations (mut/m1..m3, fixes8 tests): m1 hold's HALT not urgent -> 7 failed; m2 STOP-first undone -> 2 failed; m3 W8.4 refusal removed -> 1 failed
- [x] C++ host (h/cpp_stop9.py): at 250 mm/s, STOP alone 16 mm and sits (3/3); STOP then urgent HALT 16-17 mm and sits (3/3: HALT does not break the safety sit); urgent HALT alone 37-38 mm, stays standing (3/3)
- [x] lanes new DONE: 7,500 trials (6,748 injected, 5,417 with body active, 2,520 moving at the words), all 665 utterances used: 0 older movement after hold, 0 no-request, 0 ungated, 0 model before HALT, 0 bg left, HALT/STOP at once in 2,520 of 2,520 moving, 0 over braking+5 (max 37.3 mm HALT, 16.2 mm STOP), listed active 706: STOP first 706, sat 706; lost lanes light ok 1440/1440; natgo 320 go_to from sitting injected
- [x] lanes old (W8.1 before): lost d1/d2 unlisted 317 of 317 over HALT+5 (max 61.1 mm, 96 ms late); listed 145 of 145 over STOP+5 (max 40.0 mm)
- [x] (c) h/newmove9.py: new words' movement runs after the hold (model, guest, typed, remote; offline/capped come here), also with 2 lost answers: 12 of 12
- [x] W8.4 (h/w84_9.py): old code: a late movement call with no turn open moved the body (go, posture tall, look, express: 4 of 5 movement tools sent LEASE and movement); new: 5 of 5 refused, status and light still run
- [x] W8.2/W8.3 shown on old and gone on new (t/test_r5_v9.py on oldt and new); W8.6 'careful default' gone from hold.py
- [x] run_all fresh: EXIT 0, all passed (ctest 149, protocol 258, scenarios 21/21, persona 87, brain 1223, doc count ok, integration 48+48, cross 10/5/0, differential 73/73, brain-lost straight max 1452.5 ms, turning max 1454.8 ms)
- [x] verdict file written: CLEAN (W9.1-W9.5 minor, MODEL information). Spend USD 0.023 of 1.00. ALL STEPS DONE.
