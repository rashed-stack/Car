# Progress: independent verifier 3 (software, after fix round 2), round 4
Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/verify-software-3 (scripts/, data/, logs/)
Old code used: .../software-fix-2/orig (the fixer's untouched copy, before fix round 2).
Spend so far: USD 0.00 (no paid calls planned).
- [x] own lists written before reading the stem table: data/stops.json (662 Arabic, 124 English), data/ordinary.json (150 EN, 150 AR)
- [x] stop rule run, old and new code: logs/rule_old.json, logs/rule_new.json (new: AR 93 of 662 missed, EN 34 of 124 missed; false stops EN 12/150, AR 11/150)
- [ ] app tests with robot driving (100+)
- [ ] pure stop vs sentence, tools after a stop
- [ ] N1..N6 old vs new
- [ ] cap/offline, bundles/freeze, mutation, suites
- [ ] verdict file
- [x] app tests, robot driving, 123 utterances on new code (logs/app_new_all.jsonl): 94 stopped (max 12 mm after the word, model asked only after the stop, "stopped" in state line); 29 not stopped, each driven 835 mm further by the stand-in model. Old code N1/N2 forms: logs/app_old_N1N2.jsonl
- [x] stop turn, every tool, owner and guest (logs/stopturn_new_*.txt): only sit, see, hear_direction, light, show, status, places list, stop allowed
- [x] N1..N6 old vs new shown (n12.py, numbers_n4.py, eval_paths old/new, nomodel.py, stop_turn on old)
- [x] cap/offline product vs eval: logs/eval_paths_*.txt, nomodel.py output; found: "Come here" stopped at an edge now says "I can't do that right now" (old: honest edge sentence)
- [x] bundles/freeze: r7 and r8 scenario hashes equal orig; r7b --check and r8 --check pass; live==A; prompt sha 77e5..., C cf7e...; C differs from before_round3 by "guest: open" only
- [ ] fresh-copy run_all running in background (logs/run_all_fresh.log, work dir .../verify-software-3/work)
- [ ] new tests on old code; three mutations
- [x] new tests on old code (copy .../verify-software-3/old): brain 35 fail / 22 pass (guards), persona 4/4 fail
- [x] mutations in .../verify-software-3/mut: M1 stem rule off -> 14 fail; M2 places ops back -> 1 fail; M3 warning amount to all -> 1 fail; M4 run.py stop_hold order undone -> 1 fail (persona); all restored, base 57 pass
- [x] fresh-copy run_all: all passed except protocol scenarios 20/21 once (under my load); 5 idle reruns 21/21; firmware/protocol identical to orig
- [x] verdict file written: SOFTWARE-verdicts-3.md (NOT CLEAN: 2 blocker, 2 major, 7 minor). Spend USD 0.00. All steps done.
