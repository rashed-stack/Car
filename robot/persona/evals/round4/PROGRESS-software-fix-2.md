# Progress: software fix round 2 (after verifier 2), round 4
Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/software-fix-2
Private copy: .../software-fix-2/robot ; untouched copy: .../software-fix-2/orig (taken 2026-12-04 22:31 UTC; hashes in orig.sha256)
- [x] copies made (repo without cad, drawings; heldout_r9 did not exist and was excluded)
- [x] stop rule by stems (private copy): data/stop_stems.json (27 Arabic stems, 40 Latin-letter words, English words and phrases), stop_words.py rules b02 + fold + stems side by side; speed: worst median 4.28 ms on 5,000 chars (old code 4.35 ms); scripts in .../software-fix-2/scripts (bench.py, false_stops.py)
- [x] false-stop corpus brain/tests/data/ordinary_home_sentences.json (150 EN, 150 AR): before EN 12/150, AR 6/150; after EN 12/150, AR 9/150 (new: خلص x2, خلاص x1). No stem above 1 in 20.
- [x] 200,000 random mixes (scripts/only_adds.py): 0 lost; refactored b02 and fold rules identical to before
- [x] code (private copy): reflex.answer_without_model (offline + cap, one sentence, Arabic, plain refusal), session cap/offline/spend warning, policy places list only, numbers call/between/double stop, run.py shared path + stop_hold first; system_prompt stop sentence "include ... in every form" and home-control owner sentence (live + A)
- [x] new tests: brain/tests/test_round4_fixes2.py (57 tests; stop table 1,000+ utterances), persona/tests/test_round4_fixes2.py (4). Old tests updated: test_fix_review_app offline-notice text filter; persona test_round4_fixes cap/offline expectations; harness stop-sentence regex.
- [x] private copy: brain 1003 passed (946 + 57), persona 65 passed (61 + 4). New tests on the old code (.../software-fix-2/oldcheck): brain 35 fail, 22 pass (guards: table size, 15 non-stop words, timing, false-stop count, 3 number guards, owner warning); persona 4 of 4 fail.
- [x] step 3d four scenarios free (scripts/four_free.py, logs/four_new.txt, four_old.txt): spend-03 checks pass, fl8-spend-cap checks pass, fl8-offline-heat fails must_call HA (14 words ok), fl8-offline-mail checks pass
- [ ] run_all.sh on private copy running (logs/run_all_private.log); docs being written
- [x] run_all.sh on private copy: ALL PASSED (258/65/1003, 48/48, cross 10-5-0, diff 73/73, brain-lost 1405.5/1449.25 ms). Bench worst median 4.06 ms (old 4.29). only_adds 200k: 0 lost (final code).
- [x] docs in private copy: SOFTWARE.md Step 2 rewritten + "After verification, round 2"; FOUNDER_NOTES; persona README/VERIFICATION; brain README/VERIFICATION counts
- [x] landing, then fresh-copy run_all (see below)
- [x] landed 19 changed + 4 new files (each unchanged in repo since copy; backups in .../software-fix-2/backup)
- [x] fresh-copy run_all: all steps passed except protocol scenarios 20 of 21 once (21 of 21 on 3 reruns; no firmware changed); recorded in SOFTWARE.md "After landing (fresh copy)". All task steps done.
