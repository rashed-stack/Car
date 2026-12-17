#!/bin/bash
# docs/REGENERATE.md section 3 lists: check_docs.py with only design, cad, drawings, sim and the re-made docs bundle
# (no protocol, firmware, brain, persona, integration), and with everything except integration.
S=$SCRATCH
C=$S/revc/close-docs
PYENV=$S/cadenv/bin
set -v
date -u
rm -rf $C/bo && mkdir -p $C/bo
tar -C /home/user/Car --exclude='__pycache__' --exclude='.pytest_cache' --exclude='robot/persona/evals/heldout_r9' -cf - robot | tar -C $C/bo -xf -
cd $C/bo/robot
cp $C/stage/docs.diff design/rev-c/apply/docs/docs.diff
cd design/rev-c
python3 - <<'PY'
import json
s = json.load(open("spec.json"))
s["revision"] = "C"
json.dump(s, open("spec.json", "w"), indent=2, ensure_ascii=False); open("spec.json", "a").write("\n")
PY
python3 tools/merge_master.py spec.json MASTER_SPEC.md --report merge/merge_master.log
cd ../..
cp design/rev-c/spec.json design/spec.json; cp design/rev-c/MASTER_SPEC.md design/MASTER_SPEC.md; cp design/rev-c/budgets.py design/budgets.py
(cd design && python3 budgets.py --save | tail -1)
patch -p1 -s < design/rev-c/apply/cad/cad.diff; echo "cad rc=$?"
awk '{print $2}' design/rev-c/apply/cad/logs/cad_generated.sha256 | (cd $S/revc/install-body/robot && xargs cp --parents -t $C/bo/robot)
echo "cad hash list: $(sha256sum -c design/rev-c/apply/cad/logs/cad_generated.sha256 2>/dev/null | grep -c ': OK$') OK"
patch -p1 -s < design/rev-c/apply/drawings/drawings.diff; echo "drawings rc=$?"
(export PATH=$PYENV:$PATH NODE_PATH=/opt/node-tools/node_modules; cd drawings && nice -n 19 python make_all.py 2>&1 | grep "check.py:")
patch -p1 -s < design/rev-c/apply/sim/sim.diff; echo "sim rc=$?"
rm -rf sim/results && mkdir sim/results && (cd sim && tar xzf $S/revc/close-body/sim-outputs-revC-close.tar.gz)
(export PATH=$PYENV:$PATH MUJOCO_GL=egl; cd sim && nice -n 19 python make_report.py | grep "spec stamp")
patch -p1 -s < design/rev-c/apply/docs/docs.diff; echo "docs rc=$?"
(cd docs && python3 bom.py > /dev/null && python3 gen_risks.py && python3 check_docs.py > $C/logs/bodyonly_check_docs.log 2>&1; echo "check_docs rc=$?")
grep -E "^RESULT|^TOTAL|mismatches|^FAIL" $C/logs/bodyonly_check_docs.log
#### everything except integration: the fresh landed tree with integration.diff reversed
rm -rf $C/noint && mkdir -p $C/noint && cp -a $C/fresh/robot $C/noint/robot
cd $C/noint/robot
patch -p1 -R -s < design/rev-c/apply/integration/integration.diff; echo "integration reversed rc=$?"
(cd docs && python3 check_docs.py > $C/logs/nointegration_check_docs.log 2>&1; echo "check_docs rc=$?")
grep -E "^RESULT|^TOTAL|mismatches|^FAIL" $C/logs/nointegration_check_docs.log
cd $C && rm -rf bo noint
date -u
