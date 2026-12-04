# Progress: independent software verifier, round 4
Private copy: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/verify-software/fresh/robot
- [x] fresh copy taken (brain, persona, protocol, integration, firmware, review, design/spec.json, sim)
- [x] check 1 stop rules: 224 own utterances (scripts/stop_cases.py); new rule == old rule on all; 23 missed (diacritics, alef/ya/ta-marbuta forms, tatweel, spaced letters); app run in progress (logs/stop_app.log); offline stop sentences refused motion (ok); model may still call look/express/delegate after a stop word
- [x] check 2 state line flipped (scripts/state_flip.py): fields true; owner spend amount and remote label shown in guest turns
- [x] check 3 numbers: 23,690 random checks, values kept (Arabic >=10^12 needs nested reader: ok); own 140 cases: phone 555-1234 read as a range, 800 123 4567 split, 5G -> grams, 1990s/80s -> seconds, Arabic grammar errors
- [x] check 1 app run: 224/224 pass (stop before model, bg cancelled, sit); look/express/delegate still allowed after stop
- [x] checks 4-6: eval tools equal; eval queries model when spend capped / offline (product does not); guest skills closed by any name form; r7b/r8 scenario files byte-identical, checks pass
- [x] check 7 run_all on fresh copy: all passed except differential 72/73 (flaky: old code 72/73 too, rerun new 71/73 then 73/73)
- [x] mutations: 6 undone changes, each caught by a test; new tests on old code 166/6 and 19/1 as claimed
- [x] SOFTWARE-verdicts.md written. Verdict NOT CLEAN (V1, V2 blockers). Spend USD 0.00. All steps done.
