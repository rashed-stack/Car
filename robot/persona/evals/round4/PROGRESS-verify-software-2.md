# Progress: second independent software verifier, round 4
Work folder: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/verify-software-2
- [x] fresh copy taken at start -> /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/verify-software-2/fresh; pre-fix code = fixer's untouched copy .../software-fix/orig (copied to /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r4/verify-software-2/oldcopy)
- [~] run_all.sh: all steps up to cross-package passed (258, 61, 946, 48/48, 48/48, 10-5-0); differential and brain-lost unfinished when the verdict was written
- [x] V1/V5 own app check (scripts/stop_turn.py): old allows look, express, tuck, task, delegate, body moved; new refuses all but sit/see/hear/light/show/status/places, only move = sit; state line "sitting down (stopped)"
- [x] offline + stop in sentence (scripts/offline_after_stop.py): product refuses motion, old and new
- [x] V2/V8 own 68 cases (scripts/stop_rules.py): old 32 missed, new 11 missed; NEW FINDING feminine/plural Arabic imperatives (قفي توقفي وقفي انتظري توقفوا) missed on old and new; app check (scripts/fem_app.py): robot drove ~0.8 m more after "توقفي"
- [x] V3 own stand-in model run (scripts/eval_paths.py): new code never asks the model when capped/offline; NEW minor: eval offline + stop word lets go_to run (product refuses)
- [x] V4/V6 own cases (scripts/numbers_own.py): all listed faults fixed; minor left: "Call 999/911" read as hundreds, "between three to five"
- [x] V7 guest line has no amount; V9 file times consistent with paid once (0.1338); V11 sentence fixed, skill text left
- [x] frozen: r7, r7b (check OK), r8 scenario files unchanged; heldout_r9 does not exist yet
- [x] new tests on old code: 65 fail / 21 pass (matches claim)
- [x] SOFTWARE-verdicts-2.md written, verdict NOT CLEAN (N1 blocker). Spend USD 0.00. Only open item: differential and brain-lost results.
