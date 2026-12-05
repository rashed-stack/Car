# Progress: software fix round 4 (stop reflex redesign, R1-R6), round 4
Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/software-fix-4
Private copy: .../software-fix-4/robot ; untouched copy: .../software-fix-4/orig (taken 2026-12-05 02:54 UTC; hashes in orig.sha256; cad, drawings, heldout_r9 excluded)
Spend so far: USD 0.00 of 0.30
- [x] copies made
- [x] baseline in private copy: brain 1056 passed, persona 67 passed (logs/brain_base.log, persona_base.log)
- design: R1 hold uses protocol HALT (mask 0xFF, no sit); R2 keeps STOP. New modules planned: risha_brain/app/hold.py (plan_turn shared by app+eval), risha_brain/tool_motion.py + data/tool_motion.json (R3 declarations)
- [x] code in private copy (not yet tested): tool_motion.py + data/tool_motion.json; app/hold.py; state_line plan field; persona.STATE_NOTE; policy uses declarations; session hold_on_speech/body_activity/person_started_speaking/_wrap drop; body.py halt-race guards; reflex.hush; callers of person_started_speaking; stop list R4 (stop_stems.json, app_defaults.json, stop_words.py); evals/run.py turn_plan/brain_hold/body_active
- [x] character texts: stop sentence (live + A, two sentences), home-control Offline line (live, A, C); W4.5/W4.6 reflex texts; W4.7 numbers (2+ digit numbers in a call clause, not before a time/count word)
- [x] brain old tests updated on purpose: test_round4_software, test_round4_fixes (v1), fixes2 (ALONE_ONLY, NO_LONGER_STOPS, n6 places/offline), fixes3 (removed forms, W3.6 text, W3.7 active). Round-4 brain files: 367 passed
- [x] persona old tests updated on purpose (fixes v3/v11, fixes2 n3, fixes3 w3 new forms/w3_7, harness stop filter/after-stop/prompt test renamed/bundle C): persona 67 passed. Full brain suite mid-way: 1055 passed (one parameter "sstop" removed)
- [x] new brain tests: brain/tests/test_round4_fixes4.py, 65 tests; on old code 56 fail, 9 pass = the named guards (logs/new_brain_on_old.log)
- [x] new persona tests: persona/tests/test_round4_fixes4.py, 8 tests; all 8 fail on old code (logs in oldcheck run)
- [x] STOP_DESIGN.md written (private copy)
- [x] SOFTWARE.md Step 2 rewritten (R1-R6), old text kept as history; Step 5 R5 note; Step 8 R6 note
- [x] fix found by the drive measurement: a go already on its way (thinking pose ending) when someone spoke ran after the hold; _wrap now re-checks after the thinking pose and counts the call as active meanwhile (+1 brain test)
- [x] drive measurement (measure/drive_measure.py, 4 workers): 1300 utterances, 1300 held before any model call, largest movement after 39 mm (logs/drive_summary.txt)
- [x] list measurement (measure/list_measure.py; list_new.json / list_old.json)
- [x] FOUNDER_NOTES fix round 4 section; persona README/VERIFICATION counts; brain doc counts (1131); validate/selftest/check_skills PASS; run_all private copy started
- [x] run_all private copy: all passed except protocol scenarios 20/21 once (21/21 x4 alone, W3.11 flake); SOFTWARE.md 'After verification, round 4' written
- [x] landed 39 files (33 changed, 6 new) at 04:43 UTC, each checked unchanged since copy; backups in .../software-fix-4/backup
- [x] fresh copy run_all: all passed except differential 71/73 once (73/73 alone); V10 did not show; SOFTWARE.md after-landing section added
- [x] scratch cleaned (old-code copy, fresh copy, build folders removed). New files under design/rev-c are not from this step. ALL STEPS DONE. Spend USD 0.00.
