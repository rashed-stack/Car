# Progress: fix sim and docs findings
- [started 2026-12-03] Reading context.
- Work copy: scratchpad/fixsd/robot (sim, docs, design copied; cad/drawings/research symlinked).
- DONE in work copy exp_glide.py: cliff_run placed-edge mode, cone beam, slope, closest-approach metric (D9); cliff() all poses reversing (F1/D2);
  new experiments edge_sweep (D1), edge_cone (D4), edge_slope (D6); lowmu_tilt held-slope bisection (D3); knock surface error + proposal rows (D5);
  brake down-slope (D8); D10 rows compared; claim(safety=...) flag.
- Quick checks reproduce the findings (rev 77.5 stand 0.9, tall -1.9, slope 0.3 -> 9.0, knock +10 mm 26.3 N, cone/slope as verifier).
- Evidence: reverse 0.04 m/s stand square 10.1, tall 6.1, 77.5 deg 1.0 (speed alone does not fix glancing/tall).
- NEXT: known_conflicts.py + make_report (exit code) + report_text generated (D7) + tests; full run; copy to robot/sim; docs.
- Sit pose does not travel (pads down, motors off): removed from edge cases. Restarted run_all in work copy (runall2.log).
- check_docs.py extended (C/V/ms/J/m/s patterns, safety KEY rules, BUSINESS TABLE rows, STALE figures). On old docs: 3 key mismatches + 11 stale lines -> FAIL (good).
- claim(): safety rows with a direction now have no tolerance band (9.33 mm vs 10 mm read "agrees" under the old 15% band). Restarted work-copy run (runall3.log).
- check_docs: DERIVED adds the BUSINESS 3,050 / 4,600 reconciliation; fall-energy key rule allows the generated "[revision B: ...]" correction. docs/test_check_docs.py written (15 planted errors + clean copy).
