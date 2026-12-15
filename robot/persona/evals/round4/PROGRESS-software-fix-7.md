# Progress: software fix round 7 (after verifier 7: the gate after the link lock, the sit exemption, eval holds at rest), round 4
Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/software-fix-7
Private copy: .../software-fix-7/robot (taken 2026-12-05 11:53 UTC; hashes in orig.sha256; cad, drawings, heldout_r9, caches, firmware build excluded)
Untouched copy for "fails before": .../software-fix-7/orig/robot
Spend so far: USD 0.00 of 0.30
- [x] copy made
- [x] W7.1 code (private copy): link.py (GateHeld, MOTION_NAMES, request/command/stream take _gate, asked after the lock, before each retry; STOP epoch gives up waiting movement commands); body.py _send hands its check to the link, catches GateHeld; gate.py uses link's MOTION_NAMES
- [x] W7.2 code: no sit exempt (body.py _motion/_lease/_keeper); fix6 brain test updated (old request's sit now refused)
- [x] W7.3 code: persona/evals/run.py activity() via RishaApp.body_activity, settle_between_turns, start_declared_motion; persona tests updated (fixes, fixes4 x2, fixes5) ; new persona tests/test_round4_fixes7.py 4 tests: 4 pass new, 4 fail old
- [x] new brain tests/test_round4_fixes7.py (17): new code 17 pass; old code 15 fail, 2 pass (guard; W7.4 test, which fails when the turn value in _wrap is removed: logs/w7_4_mutation.log, drove 50 cm)
- [x] G3 harness in scratch g3/ (recording at Link._write; G3_BUSY=1 mode: a light holds the link and the words come while the movement command waits; sits count); lanes.sh started 12:10 UTC (positions plain+busy, random 1200+1200, pair plain+busy, natural 3 modes x plain+busy x 400)
- [x] STOP_DESIGN.md updated in private copy (gate reaches into link, no sit exempt, sender table lines, R5 row, hazard rows)
- [x] prompts unchanged: live and A 7519 chars 05ff8004...; C 7484 chars 13509c8d...
- [x] W7.3 count (upper bound, static): seen multi-turn scenarios older 8, skills 0, r7b 9, r8 21 (later turns 8/0/40/63); none declares body_active
- [x] G3 lanes done: 9,362 trials, 0 bad, 0 sits after, 0 over braking+5 mm, 0 ungated; max 36.1 mm (summary: g3/summ.py). Draft SOFTWARE section in scratch software_r7.md
- [x] old-code positions lanes done: plain 118 of 2155 trials bad (all sit kinds: model sit, go_to pad, offline/capped sit and pad); busy 540 of 2155 bad (all 58 kinds); max travel 36.1 mm, 0 over braking
- [ ] next (resumed 2026-12-15): find changed files, check repo unchanged since copy, run suites in copy, land, docs, run_all on fresh copy
