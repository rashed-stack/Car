#!/bin/bash
export PATH=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/cadenv/bin:$PATH MUJOCO_GL=egl
S=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-body
cd $S/robot/sim; date -u; T0=$(date +%s)
nice -n 19 python media.py glide turn cliff spin_edge reverse_glancing knock threshold; echo "media rc $?"
echo "total $(( $(date +%s)-T0 )) s"; echo MEDIA_DONE
