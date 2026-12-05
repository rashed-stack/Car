#!/bin/bash
export PATH=${SCRATCH:?set SCRATCH to the scratchpad folder}/cadenv/bin:$PATH
export MUJOCO_GL=egl
cd ${SCRATCH:?set SCRATCH to the scratchpad folder}/revc/audit-fix/robot/sim
rm -rf results; mkdir results
echo "=== run_all start $(date +%T)"
nice -n 19 sh run_all.sh > ${SCRATCH:?set SCRATCH to the scratchpad folder}/revc/audit-fix/logs/run_all.txt 2>&1
echo "run_all rc=$? $(date +%T)"
nice -n 19 python derive_dyn.py ${SCRATCH:?set SCRATCH to the scratchpad folder}/revc/audit-fix/work/derived_dyn.json > ${SCRATCH:?set SCRATCH to the scratchpad folder}/revc/audit-fix/logs/derive_dyn.txt 2>&1
echo "derive_dyn rc=$? $(date +%T)"
nice -n 19 python ${SCRATCH:?set SCRATCH to the scratchpad folder}/revc/audit-fix/tools/auditfix_attack.py chamfer_sizes slope shove > ${SCRATCH:?set SCRATCH to the scratchpad folder}/revc/audit-fix/logs/attack2.txt 2>&1
echo "attack rc=$? $(date +%T)"
echo "=== done $(date +%T)"
