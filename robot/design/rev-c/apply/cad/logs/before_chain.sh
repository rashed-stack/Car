#!/bin/bash
# "before" figures: the package checks on a copy of the untouched base (revision B tree); cad: build first (check.py needs the build cache, which the repository does not hold)
B=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-body
export PATH=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/cadenv/bin:$PATH
export NODE_PATH=/opt/node-tools/node_modules
L=$B/logs
cd $B/before/robot/cad; t0=$(date +%s); nice -n 19 python build.py > $L/before_cad_build.log 2>&1; echo "before cad build rc=$? $(( $(date +%s)-t0 )) s" >> $L/before_chain.txt; t0=$(date +%s); nice -n 19 python check.py > $L/before_cad_check.log 2>&1; echo "before cad check rc=$? $(( $(date +%s)-t0 )) s" >> $L/before_chain.txt

echo BEFORE_DONE >> $L/before_chain.txt
