# Progress: second re-check of D1-D10 and F1-F11 (lane recheck2)
- [2026-12-04] Started. Read D/F findings and verdicts, FIXES-simulation.md, FIXES-documents.md, REVIEW_REPORT.md. Fresh copy of robot (tar, caches excluded) at scratchpad/revc/recheck2/robot.
- [2026-12-04] budgets.py in copy: RESULT PASS, 3 warnings. bom.py --check OK (prototype 1360.84, Wade 1336.94, materials 575); regenerated BOM.md/BOM.csv byte-identical to repo. Full sim run_all.sh started from clean (results/ and models/ moved aside), log scratchpad/revc/recheck2/runall.log.
- [2026-12-04 13:03] Machine rebooted mid-run (first run_all died during edge sweep at 08:56). Restarted run_all.sh from clean, log runall.log; old partial log runall_interrupted.log.
