#!/bin/sh
export PATH=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/cadenv/bin:$PATH
export MUJOCO_GL=egl
cd /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/final-fix/robot
date -u
cd sim && rm -rf results && mkdir results && ./run_all.sh; echo "run_all rc $?"; cd ..
date -u
cd sim && python derive_dyn.py results/derived_dyn.json; echo "derive rc $?"; cd ..
cp design/rev-c/evidence/dyn/results/revc_spin_65_slope7_rejected.json sim/results/
cd sim && python plot_revc.py results/edge_margins.png results/spin.png; echo "plot rc $?"; rm results/revc_spin_65_slope7_rejected.json; cd ..
date -u
echo CHAIN_DONE
