#!/bin/sh
cd <private copy>/robot/sim
PY=<python with mujoco>
nice -n 19 $PY exp_revc.py knock brake backoff spin arcs retrace straight slopes hold
echo "RUNALL EXIT $?"
