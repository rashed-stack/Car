#!/bin/bash
# CAD and drawings chain on the private copy (after the sim chain; one heavy job at a time)
A=${SCRATCH:?set SCRATCH to the scratchpad folder}/revc/audit-fix
export PATH=${SCRATCH:?set SCRATCH to the scratchpad folder}/cadenv/bin:$PATH
export MUJOCO_GL=egl
L=$A/logs/cad; mkdir -p $L
cd $A/robot/cad
rm -rf out.repo; mv out out.repo; mkdir out
for s in build views check expressive cliff tip margin wade_keel; do
  echo "=== $s $(date +%T)"; nice -n 19 python $s.py > $L/$s.txt 2>&1; echo "rc_$s=$?"
done
cd $A/robot/drawings
echo "=== drawings $(date +%T)"; nice -n 19 python make_all.py > $L/draw_make.txt 2>&1; echo "rc_make=$?"
nice -n 19 python check.py > $L/draw_check.txt 2>&1; echo "rc_dcheck=$?"
echo "=== done $(date +%T)"
