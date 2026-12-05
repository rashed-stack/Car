#!/bin/bash
# Audit-fix A6/A7: re-run the audit's nine spec mutations (audit tools/mutate.py) against the fixed candidate.
# Each mutated spec is swapped into the private copy, the checks run, and the fixed spec is restored (byte compare at the end).
A=${SCRATCH:?set SCRATCH to the scratchpad folder}/revc/audit-fix
PY=${SCRATCH:?set SCRATCH to the scratchpad folder}/cadenv/bin/python
export MUJOCO_GL=egl
D=$A/robot/design
cp $D/spec.json $A/work/spec.final.json
rm -rf $A/work/mut; mkdir -p $A/work/mut
python3 ${SCRATCH:?set SCRATCH to the scratchpad folder}/revc/audit/tools/mutate.py $A/work/spec.final.json $A/work/mut > /dev/null
for m in $(ls $A/work/mut); do
  cp $A/work/mut/$m/spec.json $D/spec.json
  b=$(cd $D && python3 budgets.py 2>&1 | grep "RESULT" | head -1)
  c=$(cd $A/robot/cad && nice -n 19 $PY check.py 2>&1 | grep -E "^ *(FAIL|WARN)|PASS.*WARN.*FAIL|[0-9]+ PASS" | tail -1)
  cf=$(cd $A/robot/cad && $PY -c "import json;r=json.load(open('out/check-report.json'));c=r['checks'] if isinstance(r,dict) and 'checks' in r else r;print(','.join(x['id']+':'+x['status'] for x in c if x['status']!='PASS'))" 2>&1 | tail -1)
  dr=$(cd $A/robot/drawings && nice -n 19 $PY check.py 2>&1 | tail -1)
  mr=$(cd $A/robot/sim && nice -n 19 $PY make_report.py > $A/work/mut/$m/make_report.txt 2>&1; echo "rc=$?")
  st=$(grep -m1 "spec stamp:" $A/work/mut/$m/make_report.txt)
  pt=$(cd $A/robot/sim && nice -n 19 $PY -m pytest -q tests -p no:cacheprovider 2>&1 | tail -1)
  echo "$m | budgets: $b | cad: $cf | drawings: $dr | make_report $mr ($st) | pytest: $pt"
done
cp $A/work/spec.final.json $D/spec.json
cmp $A/work/spec.final.json $D/spec.json && echo "spec restored (byte equal)"
# make_report writes SIM_REPORT.md and revc_claims json: rebuild them from the restored spec
(cd $A/robot/sim && nice -n 19 $PY make_report.py > $A/work/mut/make_report_restored.txt 2>&1; echo "restored make_report rc=$?")
