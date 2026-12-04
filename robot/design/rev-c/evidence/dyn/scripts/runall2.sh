#!/bin/sh
cd <private copy>/robot/sim
PY=<python with mujoco>
nice -n 19 $PY exp_revc.py spin slope_turns placed_forward
echo "RUNALL EXIT $?"
