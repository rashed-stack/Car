#!/bin/sh
# Quick-mode run of the simulation chain with every spec read recorded (closeout lane, R2).
cd /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/closeout/work/robot/sim
export MUJOCO_GL=egl RISHA_SIM_QUICK=1
PY=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/cadenv/bin/python
T=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/closeout/tools/spec_trace.py; O=${1:-/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/closeout/trace}
mkdir -p $O
rm -rf results; mkdir results
for s in "gen_mjcf gen_mjcf.py --all --check" "exp_glide exp_glide.py" "exp_wade exp_wade.py" "exp_revc exp_revc.py" "revc_claims revc_claims.py" "derive_dyn derive_dyn.py results/derived_dyn.json" "make_report make_report.py"; do
  set -- $s; n=$1; shift
  t0=$(date +%s); nice -n 19 $PY $T $O/$n.json "$@" > $O/$n.log 2>&1; rc=$?
  echo "$n rc=$rc $(( $(date +%s) - t0 )) s"
done
nice -n 19 $PY -m pytest -q tests > $O/pytest.log 2>&1; echo "pytest rc=$? $(tail -1 $O/pytest.log)"
echo CHAIN_DONE
