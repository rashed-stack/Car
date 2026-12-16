#!/bin/bash
# APPLY step 3, exactly as written (run from robot/)
B=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-body
export PATH=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/cadenv/bin:$PATH
export MUJOCO_GL=egl
export NODE_PATH=/opt/node-tools/node_modules
L=$B/logs
cd $B/robot
grep -n '"revision"' drawings/layout.json > $L/draw_sed.log
sed -i 's/"revision": "B"/"revision": "C"/' drawings/layout.json; echo "sed rc=$?" >> $L/draw_sed.log
grep -n '"revision"' drawings/layout.json >> $L/draw_sed.log
cd drawings
t0=$(date +%s); nice -n 19 python make_all.py > $L/draw_make.log 2>&1; echo "make_all rc=$? $(( $(date +%s)-t0 )) s" >> $L/draw_chain.txt
t0=$(date +%s); nice -n 19 python check.py -v > $L/draw_check.log 2>&1; echo "check -v rc=$? $(( $(date +%s)-t0 )) s" >> $L/draw_chain.txt
echo DRAW_DONE >> $L/draw_chain.txt
