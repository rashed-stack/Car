#!/bin/bash
# after APPLY step 2: plain keepout check (the tracked out/keepout-check-0..2.json), then check.py again so that
# CHECK_REPORT.md copies in revision C keepout results, then renders and the print guide.
B=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-body
export PATH=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/cadenv/bin:$PATH
export MUJOCO_GL=egl
export NODE_PATH=/opt/node-tools/node_modules
export RISHA_THREE_ROOT=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/cad-work/three
L=$B/logs
cd $B/robot/cad
for i in 0 1 2; do
  t0=$(date +%s); KO_PART=$i/3 nice -n 19 python keepout.py check > $L/cad_keepout_plain_$i.log 2>&1; rc=$?; echo "keepout plain $i/3 rc=$rc $(( $(date +%s)-t0 )) s" >> $L/cad_chain2.txt
done
t0=$(date +%s); nice -n 19 python check.py > $L/cad_check2.log 2>&1; echo "check (again) rc=$? $(( $(date +%s)-t0 )) s" >> $L/cad_chain2.txt
t0=$(date +%s); nice -n 19 python render.py underside cutaway_left > $L/cad_render_byeye.log 2>&1; echo "render underside cutaway_left rc=$? $(( $(date +%s)-t0 )) s" >> $L/cad_chain2.txt
t0=$(date +%s); nice -n 19 python render.py > $L/cad_render.log 2>&1; echo "render all rc=$? $(( $(date +%s)-t0 )) s" >> $L/cad_chain2.txt
t0=$(date +%s); nice -n 19 python print_guide.py > $L/cad_print_guide.log 2>&1; echo "print_guide rc=$? $(( $(date +%s)-t0 )) s" >> $L/cad_chain2.txt
echo CHAIN2_DONE >> $L/cad_chain2.txt
