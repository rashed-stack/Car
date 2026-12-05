#!/bin/sh
cd /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/closeout/work/robot/sim
export MUJOCO_GL=egl
unset RISHA_SIM_QUICK
PY=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/cadenv/bin/python
t0=$(date +%s); nice -n 19 $PY exp_revc.py pose_change_slope > /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/closeout/logs/r4_pose_change_slope.log 2>&1; echo "pose_change_slope rc=$? $(( $(date +%s) - t0 )) s"
t0=$(date +%s); nice -n 19 $PY /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/closeout/tools/reaudit_attack.py slope_pose > /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/closeout/logs/r4_reaudit_attack.log 2>&1; echo "reaudit_attack slope_pose rc=$? $(( $(date +%s) - t0 )) s"
echo R4_DONE
