# Progress: independent verifier 7 (software, after fix round 6), round 4
Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/verify-software-7
Spend so far: USD 0.00 of 1.00
- [x] copies made 10:31 UTC: new/robot (repo now, no heldout_r9/cad/drawings), old/robot (= verifier 6 fresh copy = fixer's backups; code before fix 6). Diff old->new: exactly the 20 fix-6 files (+ rev-c work of another team).
- [x] gate senders listed by grep: all link sends are in Body._send (body.py 513-516); matches STOP_DESIGN table. Gap found: the gate checks BEFORE the link's command lock; a movement command waiting for the lock is written after the hold (h/lock_race.py: POSTURE stand / JOINT_MOVE / LEASE of the older request written after the hold, HALT right behind; sim movement 0). Also: any POSTURE SIT of any request is exempt (docking sit in go_to pad, model sit).
- [ ] systematic injection harness h/run7.py (writes recorded at transport, after the lock)
- [x] check 4 partial: live character == bundle A (all files); C vs bundle_before_round3 differs only in home-control SKILL.md (guest: open + offline line, documented repairs); r7 (FROZEN.sha256) and r8 (MANIFEST) hashes OK and equal to the earliest copies.
- [x] R2/R3 sweep (h/r23.py, out/r23.jsonl): 24 calls x owner/guest x restricted/at rest. Moving tools refused in restricted turn (no movement frame; only the allowed sit); non-moving tools same result as at rest.
- [ ] lanes running (h/lanes.sh -> out/pos, rand1, rand2, pair, nat)
- [x] W7.2 shown (h/sit_after.py): a model's sit whose POSTURE SIT is sent just after an unlisted utterance ("ow, my hand!") still runs after the hold's HALT (hips -23.6 deg); any POSTURE SIT is exempt from the gate.
- [x] R4 (h/forms7.py): 12,152 promised forms (11,994 distinct) incl. و/ف, negations, hamza/ta marbuta/ya folds, tatweel, a vowel mark, stretched letters, Latin: 0 missed. Inside other words (h/inside7.py): 0 of 71. Everyday 300 (h/home300.py): EN 13/150 (8.7%), AR 5/150 (3.3%).
- [x] fixer's new tests on code before fix 6: brain 24 failed, 3 passed; persona 1 failed (as claimed)
- [x] model sample 2 trials: USD 0.004 each (prompt 7519 chars, sha 05ff800427c9)
- [x] lanes done (new code): 4,698 trials with an injection (pos 1,298 / rand 2,500 / pair 300 / nat 600 = 200 model + 200 offline + 200 capped), 0 harness errors. Excluding sits: 0 older-request movement frames after the hold; hold before model 100%; no travel over HALT braking+5 mm except 14 trials where the new words were themselves "come here" (new request). Sits after hold: 12 (W7.2).
- [x] model trials done: 24, USD 0.0369; hold before model 24/24; still: moved again 3/18 (Park it -> go_to pad; laa laa -> look; Too close -> back 30 cm); carry on: 0/6 carried on. Eval caveat: go_to had already arrived before turn 2 (W7.3).
- [x] mutations (mut/): m1 gate never refuses -> fixes6 tests fail; m2 hear() does not raise the counter -> fail; m4 tool call without its own request -> fail (1); m3 the model's tool calls carry no turn value -> all 27 fixes6 tests pass (older round-4 tests running: mut/m3_more.log)
- [x] W6.1/W6.6 on old code (out/old_nat2.jsonl): model go_to from sitting drove 447 mm at 825-829 ms (5 of 500 moments); offline at 825-828 ms with non-move words (4). New code: 0 (out/nat.jsonl, 600). W6.5: my own two-utterance test (h/w65.py) shows nothing on old or new (18+18).
- [ ] run_all.sh on fresh copy (out/run_all.log) running; verdict file next
- [x] verdict file written (draft; free-check counts and m3 extra tests to fill)
- [x] run_all: brain 1195 passed; persona passed; protocol passed (rest running)
- [x] run_all on fresh copy: all passed except differential 72/73 (b_turn_rate_cap) -> running alone 3x
- [x] differential alone 3x: 73/73, 73/73, 72/73 (heartbeat_loss_mid_move, 5 ms) -> W7.8 minor
- [x] verdict file complete: NOT CLEAN (W7.1, W7.2 blockers; W7.3 major). Spend USD 0.0369 of 1.00. All steps done.
