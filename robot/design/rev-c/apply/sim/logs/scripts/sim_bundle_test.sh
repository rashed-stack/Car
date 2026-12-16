#!/bin/bash
# Apply test: fresh copy of the base, design step (design.diff), then sim.diff; compare the sim text tree with the working tree.
B=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-body; A=/home/user/Car/robot/design/rev-c/apply
T=$B/bundle-test-sim; rm -rf $T; mkdir -p $T; cd $T
tar -C $B/base -cf - robot | tar -xf -
cd $T/robot
patch -p2 < $A/design/design.diff > /dev/null; echo "design.diff apply rc=$?"; echo "spec sha $(sha256sum design/spec.json | cut -c1-16)"
patch -p1 --dry-run < $A/sim/sim.diff | sed 's/^/  /'; echo "sim.diff dry-run rc=${PIPESTATUS[0]}"
patch -p1 < $A/sim/sim.diff > /dev/null; echo "sim.diff apply rc=$?"
find . -name '*.orig' -o -name '*.rej' | sed 's/^/LEFTOVER /'
X="-x __pycache__ -x .pytest_cache -x MUJOCO_LOG.TXT -x results -x models -x media -x SIM_REPORT.md -x smoke_test_result.json"
diff -r $X $T/robot/sim $B/robot/sim > $T/sim.cmp; echo "sim text tree vs working tree: diff rc=$? ($(wc -l < $T/sim.cmp) lines differ)"
n=$(cd $T/robot && find sim -type f -not -path '*/__pycache__/*' -not -path '*/.pytest_cache/*' -not -path '*/results/*' -not -path '*/models/*' -not -path '*/media/*' | grep -v -e SIM_REPORT.md -e smoke_test_result.json | wc -l); echo "  $n text files compared"
# APPLY-route check: base + design + the five proposal diffs, against the bundle result
R=$B/bundle-route-sim; rm -rf $R; mkdir -p $R; tar -C $B/base -cf - robot | tar -C $R -xf -; cd $R/robot
patch -p2 < $A/design/design.diff > /dev/null
for d in dyn_sim auditfix_sim closeout_sim finalfix_sim recheck_sim; do patch -p2 < design/rev-c/proposals/$d.diff > /dev/null; echo "route $d rc=$?"; done
echo "files where APPLY route and bundle differ:"; diff -rq $X $R/robot/sim $T/robot/sim
