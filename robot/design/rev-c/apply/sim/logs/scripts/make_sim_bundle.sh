#!/bin/bash
# Makes sim.diff and base.sha256 for the sim apply bundle (text files only; generated outputs left out).
B=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-body
A=/home/user/Car/robot/design/rev-c/apply/sim
W=$B/bundle-work-sim; rm -rf $W; mkdir -p $W; cd $W
ln -s $B/base/robot a; ln -s $B/robot b
mkdir -p $A/logs $A/data
X="-x __pycache__ -x .pytest_cache -x MUJOCO_LOG.TXT -x results -x models -x media -x SIM_REPORT.md -x smoke_test_result.json"
diff -ruN $X a/sim b/sim > $W/sim.diff; echo "sim diff rc=$? (1 = differences found)"
cp $W/sim.diff $A/sim.diff
(cd $B/base/robot && find sim -type f -not -path "*/__pycache__/*" | LC_ALL=C sort | xargs sha256sum) > $A/base.sha256
cp $B/base/robot/sim/results/edge_sweep.json $A/data/edge_sweep_revB.json
grep -c "^+++ " $A/sim.diff; grep "^+++ " $A/sim.diff | awk '{print $2}'
wc -l $A/base.sha256; sha256sum $A/sim.diff $A/data/edge_sweep_revB.json; ls -l $A
