#!/bin/sh
cd <private copy>/robot/sim
PY=<python with mujoco>
nice -n 19 $PY exp_revc.py forward_fine placed_forward arcs retrace slopes slope_turns straight
echo "RUNALL EXIT $?"
