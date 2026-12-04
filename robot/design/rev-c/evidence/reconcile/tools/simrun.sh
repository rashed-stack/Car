#!/bin/bash
# reconcile lane: the sim jobs the reconcile changes touch (slope-pose rule, +7 g design mass), nice 19, sequential
PYD=scratchpad/cadenv/bin
R=scratchpad/revc/reconcile
L=$R/logs/sim; mkdir -p $L
export MUJOCO_GL=egl PATH=$PYD:$PATH
cd $R/sim_robot/sim
step(){ t=$(date +%s); nice -n 19 "$@" > $L/$(echo "$*" | tr ' /' '__' | cut -c1-60).txt 2>&1; echo "$* rc=$? $(($(date +%s)-t)) s" >> $L/chain.txt; }
step python gen_mjcf.py --all --check
step python exp_glide.py sit_stand brake knock lowmu_tilt
step python exp_revc.py forward_fine brake hold knock
step python revc_claims.py
step python make_report.py
step python -m pytest -q tests
step python derive_dyn.py $R/work/derived_dyn_reconcile.json
echo CHAIN_DONE >> $L/chain.txt
