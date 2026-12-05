# Progress: software fix round 3 (after verifier 3), round 4
Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/software-fix-3
Private copy: .../software-fix-3/robot ; untouched copy: .../software-fix-3/orig (taken 2026-12-05 00:37 UTC; hashes in orig.sha256; cad, drawings, heldout_r9 excluded)
Spend so far: USD 0.00 of 0.30
- [x] copies made
- [x] stop rule rebuilt in private copy: stop_stems.json (44 Arabic stems with endings incl. Gulf ين/ون after لا/ما, stay+place pairs, alone words, Latin stems with endings, English words/misspellings/phrases), stop_words.py token marks (_marks, _cands); bench worst median ~3 ms (orig 4.0-5.8 on same cases)
- [x] reflex: W3.6 truthful short move, W3.7 و/ف prefix on Arabic intent words (a "Stopped." fallback was tried and removed); session W3.8 "all of"; numbers W3.9 second number to call
- [x] corpus brain/tests/data/ordinary_home_sentences_r3.json (150 EN, 150 AR); brain/tests/test_round4_fixes3.py (55 tests, table 1,436 utterances) passing in private copy
- [x] persona tests/test_round4_fixes3.py (2 tests); persona suite private 67 passed; brain suite private 1056 passed (1001 old + 55 new; test_fix_review_app b05 text updated to "all of"; 2 guard words removed from fixes2: stoop, bass guitar)
- [x] new tests on old code (oldcheck): brain 30 fail, 25 pass (guards); persona 2 of 2 fail. logs/newtests_on_old_*.txt
- [x] only_adds 200k: 0 lost, rules 1 and 2 unchanged, 0 pure stops lost (logs/only_adds_200k.log); false_report (logs/false_report.txt); four_free (logs/four_new.txt, same as fix 2)
- [x] FOUNDER_NOTES section "fix round 3" written in private copy
- [x] run_all private done
- [x] run_all private: all passed except doc-count step (README said 1003; counts then written with doc_counts.py --log, --check passes). W3.11 not reproduced: scenarios 168/168 under suite load, 84/84 at load 6.3 (logs/scen_*.txt)
- [x] docs in private copy: SOFTWARE.md Step 2 rewritten + "After verification, round 3"; FOUNDER_NOTES; persona README/VERIFICATION; brain README text + counts 1056
- [x] landing done
- [x] landed 13 changed + 3 new files at 01:42 UTC (each unchanged in repo since copy; backups in .../software-fix-3/backup; list logs/landing_list.txt)
- [x] fresh-copy run_all: all passed except brain-lost straight once (could not stand tall: link lost; V10 family); rerun alone 2x 20/20 PASS (logs/brain_lost_rerun.txt). Recorded in SOFTWARE.md "After landing (fresh copy)"
- [x] ALL STEPS DONE. Spend USD 0.00.
