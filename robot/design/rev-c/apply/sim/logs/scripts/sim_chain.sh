#!/bin/bash
# APPLY step 4 run (after the five sim diffs), install-body lane
PY=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/cadenv/bin
export PATH=$PY:$PATH MUJOCO_GL=egl
S=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-body
cd $S/robot
date -u; T0=$(date +%s)
cd sim && rm -rf results && mkdir results && nice -n 19 ./run_all.sh > $S/logs/run_all.txt 2>&1; rc=$?; cd ..
echo "run_all rc $rc ($(( $(date +%s)-T0 )) s)"
[ $rc = 0 ] || { date -u; echo CHAIN_FAIL; exit 1; }
cd sim && nice -n 19 python derive_dyn.py results/derived_dyn.json > $S/logs/derive_dyn.txt 2>&1; echo "derive rc $?"; cd ..
cp design/rev-c/evidence/dyn/results/revc_spin_65_slope7_rejected.json sim/results/
cd sim && nice -n 19 python plot_revc.py results/edge_margins.png results/spin.png; echo "plot rc $?"; rm results/revc_spin_65_slope7_rejected.json; cd ..
date -u; echo "total $(( $(date +%s)-T0 )) s"; echo CHAIN_DONE
