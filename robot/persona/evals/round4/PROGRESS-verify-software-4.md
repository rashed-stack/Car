# Progress: independent software verifier 4, round 4
Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/verify-software-4
Spend: USD 0.00 of 0.20
- [ ] step 1 stop lists (own, written before reading stem table)
- [x] own lists written before reading stem table: data/stops.json (933 AR, 130 EN), data/ordinary.json (151 EN, 152 AR)
- [x] rule run old (software-fix-3/orig) and new: logs/rule_old.json, rule_new.json. New misses AR 70 (mostly rare + تريض/تريضي Gulf-Najdi wait), EN 5. False stops EN 21/151, AR 30/152
- [ ] app tests running: logs/app_new.jsonl (123 utterances)
- [x] W3.1-W3.5,W3.10 old/new (logs/w3forms.txt): old 0 caught, new all caught; W3.10 pure now True
- [x] W3.6 edge (logs/edge.txt), W3.7 (logs/nomodel_*.txt), W3.9 numbers (logs/numbers*.txt): fixed; leftover "Phone 999 then 112"; Arabic "سم" unit not expanded
- [x] stop turn tools owner/guest (logs/stopturn_*.txt): only sit, see, hear_direction, light, show, status, places list, stop
- [x] pure vs sentence (logs/pure.txt); eval vs product offline/cap (logs/eval_paths_new.txt): same, no model call
- [x] freeze: r7/r8 sha same as all origs, --check pass; prompts live=A 77e54076, C cf7e2a27; C differs by guest: open only
- [x] fixer new tests on old code: brain 30 fail 25 pass; persona 2/2 fail
- [ ] mutations (logs/mut.txt), app tests, suites/run_all
- [x] mutations (logs/mut.txt): M1 6 fail, M2 6 fail, M3 3 fail, M4 3 fail; restored 55 pass
- [x] app tests: 123 (logs/app_new.jsonl) + 17 (logs/app_extra.jsonl): stopped ones max 9 mm, model never asked before stop; misses drive ~835 mm (incl. "stay right where you are", "Don't you move", تريض)
- [x] offline once (scripts/once.py): edge sentence first -> "what still works" never said
- [x] fresh-copy run_all: ALL PASSED (brain 1056, persona 67, cross 10 pass 0 failed, diff 73/73, protocol 21/21)
- [x] verdict file written: SOFTWARE-verdicts-4.md NOT CLEAN (1 blocker, 1 major, 7 minor). Spend USD 0.00. ALL STEPS DONE.
