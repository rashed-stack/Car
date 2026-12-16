# Progress: install stage 2, integration owner

Private copy: scratchpad/revc/install-mind/{base/robot,robot}. Bundle: design/rev-c/apply/integration/. Logs: scratchpad/revc/install-mind/intlogs/.

## Log
- 2026-12-16 I0 Started; no prior entries. Rule 11: candidate rev-c/spec.json 9c21c9eb (unchanged), labelled C in memory = 7c9fa276... = private copy design/spec.json; no re-run needed. Private integration folder equals base (only __pycache__ differ).
- 2026-12-16T08:25Z I1 baseline: run_all.sh in the private copy before integration work (RISHA_WORK=install-mind, nice 19): exit 1, 9 failed steps (intlogs/run_all_before.log). Passed: build, ctest 180/180, host smoke, quickstart, protocol 333, persona 99. Failed: protocol scenarios 29/31 (C-9 vectors), brain 1 failed/1319 (timing test w3 5.69 ms vs 5 ms under load), doc count, integration cpp 12 failed/36 and py 12 failed/36, cross_check 2 FAIL 6 WARN, diff 13 of 73 agree (60 differ: 8.5 accel on cpp during wheel hold, 4-cliff frames, rev B speeds), brain_lost straight and turn crash (tall go refused). Gap map on rev C CAD (install-body cad copy, 1188 points, 43 s): band -28..29 at 0.6 mm (soft range binds at -28).
