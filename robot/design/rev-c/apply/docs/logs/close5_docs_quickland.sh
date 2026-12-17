#!/bin/bash
# Phase 1: quick landing (no heavy tests) of the official tree with every bundle AS IT IS NOW, to re-make the docs bundle.
# Commands from the guides (LANDING.md order). Heavy steps (fw build/ctest/scenarios, brain/persona suites, run_all) skipped here;
# the full proof (prove.sh) runs them.
S=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad
C=$S/revc/close5-guide
PYENV=$S/cadenv/bin
set -v
date -u
rm -rf $C/land && mkdir -p $C/land
tar -C /home/user/Car --exclude='__pycache__' --exclude='.pytest_cache' --exclude='robot/persona/evals/heldout_r9' -cf - robot | tar -C $C/land -xf -
du -sh $C/land/robot
ls $C/land/robot/persona/evals | grep -c heldout_r9
cd $C/land/robot
#### step 0
sha256sum -c design/rev-c/apply/design/base.sha256 2>/dev/null | grep -v ': OK$' | grep -v "__pycache__\|\.pytest_cache"
sha256sum -c design/rev-c/apply/cad/base.sha256 | grep -v ': OK$'
sha256sum -c design/rev-c/apply/drawings/base.sha256 | grep -v ': OK$'
sha256sum -c design/rev-c/apply/sim/base.sha256 2>/dev/null | grep -v ': OK$' | grep -v "\.pytest_cache"
sha256sum -c --quiet design/rev-c/apply/docs/base.sha256; echo "docs base rc=$?"
grep -E "  protocol/" design/rev-c/apply/protocol/base.sha256 | grep -v "__pycache__\|\.pytest_cache" | sha256sum -c --quiet
sha256sum -c --quiet design/rev-c/apply/firmware/base.sha256
sha256sum -c --quiet design/rev-c/apply/brain/base.sha256
sha256sum -c --quiet design/rev-c/apply/persona/base.sha256
sha256sum -c --quiet design/rev-c/apply/integration/base.sha256
#### step 1
cp design/spec.json      design/spec.revB.json
cp design/MASTER_SPEC.md design/MASTER_SPEC.revB.md
cp design/budgets.py     design/budgets.revB.py
cp protocol/limits.json  protocol/limits.revB.json
cd design/rev-c
python3 - <<'PY'
import json
s = json.load(open("spec.json"))
s["revision"] = "C"
json.dump(s, open("spec.json", "w"), indent=2, ensure_ascii=False); open("spec.json", "a").write("\n")
PY
python3 tools/merge_master.py spec.json MASTER_SPEC.md --report merge/merge_master.log
cd ../..
cp design/rev-c/spec.json       design/spec.json
cp design/rev-c/MASTER_SPEC.md  design/MASTER_SPEC.md
cp design/rev-c/budgets.py      design/budgets.py
(cd design && python3 budgets.py --save | tail -1)
sha256sum design/spec.json
#### step 2
patch -p1           < design/rev-c/apply/protocol/protocol.diff | grep -c "^patching file"
cd protocol
python3 gen_limits.py | tail -1; python3 gen_messages.py | tail -1; python3 gen_vectors.py | tail -1
cd ..
#### step 3 apply only
patch -p1           < design/rev-c/apply/firmware/firmware.diff | grep -c "^patching file"
#### step 4 apply + generators
patch -p1 < design/rev-c/proposals-mind/poses_brain.diff | grep -c "^patching file"
patch -p1 < design/rev-c/proposals-mind/expressions.diff | grep -c "^patching file"
patch -p1           < design/rev-c/apply/brain/brain.diff | grep -c "^patching file"
patch -p1 < design/rev-c/apply/brain/persona_STOP_DESIGN.diff
(cd brain && python3 scripts/gen_expressions.py && python3 scripts/gen_expressions.py --check)
#### step 5
patch -p1           < design/rev-c/apply/persona/persona.diff | grep -c "^patching file"
find . -name '*.rej' -o -name '*.orig'
(cd brain && python3 scripts/gen_expressions.py && python3 scripts/gen_expressions.py --check)
#### step 6 apply
patch -p1           < design/rev-c/apply/integration/integration.diff | grep -c "^patching file"
python3 integration/tools/make_collision_free.py integration/gapmap.json --check; echo "collision rc=$?"
#### step 7 (cad section 4 command)
patch -p1           < design/rev-c/apply/cad/cad.diff | grep -c "^patching file"
IB=$S/revc/install-body/robot
sed 's/^[0-9a-f]\{64\}  //' design/rev-c/apply/cad/logs/cad_generated.sha256 > $C/cad_files.txt
wc -l < $C/cad_files.txt
tar -C "$IB" -cf - -T $C/cad_files.txt | tar -xf -
sha256sum -c design/rev-c/apply/cad/logs/cad_generated.sha256 | grep -v ': OK$'
rm $C/cad_files.txt
#### step 8
export PATH=$PYENV:$PATH
export NODE_PATH=/opt/node-tools/node_modules
patch -p1           < design/rev-c/apply/drawings/drawings.diff | grep -c "^patching file"
cd drawings
nice -n 19 python make_all.py > $C/logs/quick_draw_make.log 2>&1; echo "make_all rc=$?"
nice -n 19 python check.py -v 2>&1 | grep "check.py:"
cd ..
#### steps 9 and 10
patch -p1           < design/rev-c/apply/sim/sim.diff | grep -c "^patching file"
rm -rf sim/results && mkdir sim/results
(cd sim && tar xzf $S/revc/close5-body/sim-outputs-revC-close5.tar.gz)
echo "sim outputs: $(cd sim && sha256sum -c ../design/rev-c/apply/sim/logs/sim_generated.sha256 2>/dev/null | grep -c ': OK$') of 97 OK"
export MUJOCO_GL=egl
cd sim
nice -n 19 python make_report.py | grep "spec stamp"
nice -n 19 python -m pytest -q -p no:cacheprovider tests | tail -1
cd ..
rm -f sim/run_all.log sim/MUJOCO_LOG.TXT
#### step 11 with the docs.diff as it is now (9b0231d2)
sha256sum design/rev-c/apply/docs/docs.diff
patch -p1           < design/rev-c/apply/docs/docs.diff > /dev/null; echo "apply rc=$?"
cd docs
python3 bom.py --check > /dev/null; echo "bom --check rc=$?"
python3 gen_risks.py
python3 check_docs.py > $C/logs/quick_check_docs_old.log 2>&1; echo "check_docs rc=$?"; grep -E "^RESULT|^TOTAL|mismatches|^FAIL" $C/logs/quick_check_docs_old.log
cd ..
date -u
echo QUICK_DONE
