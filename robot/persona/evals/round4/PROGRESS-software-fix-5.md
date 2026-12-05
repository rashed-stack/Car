# Progress: software fix round 5 (after verifier 5: W5.1 to W5.8), round 4
Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/software-fix-5
Private copy: .../software-fix-5/robot ; untouched copy: .../software-fix-5/orig (taken 2026-12-05 06:06 UTC; hashes in orig.sha256; cad, drawings, heldout_r9, caches excluded)
Spend so far: USD 0.00 of 0.30
- [x] copies made
- [x] baseline on the untouched copy: brain 1131 passed (logs/brain_base.log); persona running
- [x] W5.1 code: body.py halt_mark/halted_since/_note_halt (stop and halt counted with their resources); gestures.py express and play_clip check before every step and during pause steps
- [x] W5.2 code: session._take_early_hold(source): only spoken words use the early hold up
- [x] W5.4 code: state line "in hands yes/no/unknown"; STATE_NOTE one more sentence
- [x] W5.5 list: don't budge, that's far enough, hang about (alone), o2f stem, بنت/يابنت extra; hyphen joins words (stop_words.fold, _rule_b02); stop_stems added/changed/not_added_in_fix_round_5
- [x] W5.6 numbers: semicolon no longer ends a call clause; W5.7 stop_stems text
- [x] new brain tests tests/test_round4_fixes5.py (38); on old code: see logs/new_brain_on_old.log (to be finalised)
- [x] old tests changed on purpose: brain test_round4_software (2 lines), persona test_round4_harness (2 lines): "in hands"
- [x] persona baseline 75 passed. Private copy after fixes: brain 1168 passed (1131 + 37 new), persona 75 (before the new persona file)
- [x] new persona tests tests/test_round4_fixes5.py (4); on old code 4 fail. New brain tests on old: 27 fail, 10 guards pass (logs/new_brain_on_old.log)
- [x] prompt: live = A 7519 chars sha 05ff8004...; C 7484 chars sha 13509c8d... (only STATE_NOTE changed; bundle files unchanged, no rebuild needed)
- [x] STOP_DESIGN.md updated in private copy (W5.1, W5.2, W5.3 section, W5.4, hazards)
- [x] list measurement measure/list_r4.json (landed fix-4 code) and list_r5.json (new)
- [ ] drive measurement (measure/chunk0-3.json, 1565 utterances) and gesture measurement (measure/gesture_items.json, 240)
- [x] drive measurement done: 1565 utterances, 1565 held before any model call, max 39 mm (measure/drive_summary.txt)
- [x] FOUNDER_NOTES fix-5 section and SOFTWARE.md Step 1/2 edits in private copy
- [ ] gesture measurement running (measure/gout*.json)
- [x] gesture measurement: 240 trials, 237 held (3: gesture over), 0 movement commands after the hold, largest joint change 0.5 deg (measure/gesture_summary.txt)
- [x] list coverage/wrong stops (list_before_r4.json, list_r4.json, list_r5.json)
- [x] brain doc counts written (1168); persona README 79, VERIFICATION section; validate/selftest PASS
- [ ] run_all on private copy running (logs/run_all_private.log)
- [x] run_all private copy: ALL PASSED (persona 79, brain 1168, protocol 258, ctest 149, scenarios 21/21, integration 48/48, cross 10 pass 5 warn 0 fail, diff passed, brain-lost straight max 1410.0, turning max 1455.0)
- [x] SOFTWARE.md "After verification, round 5" written in private copy (free checks and landing parts to add)
- [x] landed 19 files (17 changed, 2 new; list in land.txt) at 07:19 UTC, each checked unchanged since copy; backups in .../software-fix-5/backup
- [ ] fresh copy run_all (logs/run_all_fresh.log)
- [x] fresh copy run_all: all passed except brain unit tests 1166 passed / 2 failed (two 5,000-character timing guards) and so the doc count check; rerun 1167/1 failed; old code fails these guards too under load (3 of 16 vs 2 of 16); another team's exp_revc.py held one CPU. V10 did not show. Written in SOFTWARE.md "After landing"
- [x] scratch cleaned (fresh copy, old-code copy, work folders, measurement memory removed). ALL STEPS DONE. Spend USD 0.00.
