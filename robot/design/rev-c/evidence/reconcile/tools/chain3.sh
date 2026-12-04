#!/bin/bash
PY=scratchpad/cadenv/bin/python
R=scratchpad/revc/reconcile
L=$R/logs/${TAG:-c3}; mkdir -p $L
export MUJOCO_GL=egl
cd $R/cad_robot/cad
rm -rf out
t=$(date +%s); nice -n 19 $PY build.py > $L/build.txt 2>&1; echo "build rc=$? $(($(date +%s)-t)) s" >> $L/chain.txt
for s in check expressive cliff tip wade_keel views print_guide; do t=$(date +%s); nice -n 19 $PY $s.py > $L/$s.txt 2>&1; echo "$s rc=$? $(($(date +%s)-t)) s" >> $L/chain.txt; done
t=$(date +%s); nice -n 19 $PY $R/work/sensor_views.py > $L/sensor_views.txt 2>&1; echo "sensor_views rc=$? $(($(date +%s)-t)) s" >> $L/chain.txt
ls -l out/*.step > $L/step_sizes.txt
cd ../drawings
t=$(date +%s); nice -n 19 $PY make_all.py > $L/drawings_make_all.txt 2>&1; echo "make_all rc=$? $(($(date +%s)-t)) s" >> $L/chain.txt
t=$(date +%s); nice -n 19 $PY check.py -v > $L/drawings_check.txt 2>&1; echo "drawings check rc=$? $(($(date +%s)-t)) s" >> $L/chain.txt
echo CHAIN_DONE >> $L/chain.txt
