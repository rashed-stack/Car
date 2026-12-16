#!/bin/bash
B=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-body
export PATH=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/cadenv/bin:$PATH
export MUJOCO_GL=egl
L=$B/logs
cd $B/robot/cad
which python > $L/cad_python.log
for s in build views check expressive cliff tip margin; do
  t0=$(date +%s); nice -n 19 python $s.py > $L/cad_$s.log 2>&1; rc=$?; t1=$(date +%s)
  echo "$s rc=$rc $((t1-t0)) s" >> $L/cad_chain.txt
  if [ $rc -ne 0 ]; then echo "STOP at $s" >> $L/cad_chain.txt; exit 1; fi
done
cd ..
t0=$(date +%s); KO_MARGIN=2 nice -n 19 python cad/keepout.py check > $L/cad_keepout.log 2>&1; rc=$?; t1=$(date +%s); echo "keepout rc=$rc $((t1-t0)) s" >> $L/cad_chain.txt
t0=$(date +%s); nice -n 19 python cad/wade_keel.py > $L/cad_wade_keel.log 2>&1; rc=$?; t1=$(date +%s); echo "wade_keel rc=$rc $((t1-t0)) s" >> $L/cad_chain.txt
echo CHAIN_DONE >> $L/cad_chain.txt
