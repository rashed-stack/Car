# PROGRESS prove-sim lane (rev C candidate in simulation)
- 2026-12-04 started; no earlier entries. Private copy scratchpad/revc/prove-sim/robot (design + sim via tar). Candidate spec.json, MASTER_SPEC.md, budgets.py copied in from design/rev-c; dyn_sim.diff applied with patch -p2 (5 files, clean).
- 2026-12-04 run_all.sh started (nice 19, nohup, logs/run_all.log). Models: Glide 2515.0 g, roll-up 2372.0 g, Wade 2640.0 g (gen_mjcf.py --all --check). tools/claims.py written (50 quoted sim figures from DYN.md/CHANGES.md); self-test on DYN's own results: 50/50 match.
