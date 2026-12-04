#!/bin/bash
# reconcile lane: clean CAD build and the checks the F-1..F-5 changes touch (nice 19, sequential)
PY=scratchpad/cadenv/bin/python
R=scratchpad/revc/reconcile
L=$R/logs/${TAG:-c1}; mkdir -p $L
cd $R/cad_robot/cad
export MUJOCO_GL=egl
rm -rf out
t=$(date +%s); nice -n 19 $PY build.py > $L/build.txt 2>&1; echo "build rc=$? $(($(date +%s)-t)) s" >> $L/chain.txt
for s in expressive check cliff tip wade_keel views print_guide; do t=$(date +%s); nice -n 19 $PY $s.py > $L/$s.txt 2>&1; echo "$s rc=$? $(($(date +%s)-t)) s" >> $L/chain.txt; done
t=$(date +%s); nice -n 19 $PY $R/work/sensor_views.py > $L/sensor_views.txt 2>&1; echo "sensor_views rc=$? $(($(date +%s)-t)) s" >> $L/chain.txt
ls -l out/*.step > $L/step_sizes.txt
echo CHAIN_DONE >> $L/chain.txt
