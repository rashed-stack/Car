#!/bin/bash
# Fresh copy of the official tree, every bundle applied in the order of design/rev-c/apply/LANDING.md, with the
# RE-MADE docs.diff (staged in close-docs/stage) put in place of the old one. Commands copied from the guide
# engineer's landA.sh / landB.sh / landC.sh (which copy them from the guides). Heavy steps that do not touch docs/
# or anything check_docs reads (firmware build + ctest + scenarios, brain suite, persona suite, run_all.sh) are
# SKIPPED: their results are taken from close-guide/logs/landA.log and run_all.log (same bundles, see compare step).
S=$SCRATCH
G=$S/revc/close-guide
C=$S/revc/close-docs
PYENV=$S/cadenv/bin
set -v
date -u
uptime
rm -rf $C/fresh && mkdir -p $C/fresh
tar -C /home/user/Car --exclude='__pycache__' --exclude='.pytest_cache' --exclude='robot/persona/evals/heldout_r9' -cf - robot | tar -C $C/fresh -xf -
du -sh $C/fresh/robot
ls $C/fresh/robot/persona/evals | grep -c heldout_r9
cd $C/fresh/robot
cp $C/stage/docs.diff design/rev-c/apply/docs/docs.diff
sha256sum design/rev-c/apply/docs/docs.diff
#### LANDING step 0
sha256sum -c design/rev-c/apply/design/base.sha256 2>/dev/null | grep -v ': OK$' | grep -vc "__pycache__\|\.pytest_cache"
sha256sum -c design/rev-c/apply/cad/base.sha256 | grep -v ': OK$'
sha256sum -c design/rev-c/apply/drawings/base.sha256 | grep -v ': OK$'
sha256sum -c design/rev-c/apply/sim/base.sha256 2>/dev/null | grep -v ': OK$' | grep -vc "\.pytest_cache"
sha256sum -c --quiet design/rev-c/apply/docs/base.sha256
echo "docs base rc=$?"
grep -E "  protocol/" design/rev-c/apply/protocol/base.sha256 | grep -v "__pycache__\|\.pytest_cache" | sha256sum -c --quiet
sha256sum -c --quiet design/rev-c/apply/firmware/base.sha256
sha256sum -c --quiet design/rev-c/apply/brain/base.sha256
sha256sum -c --quiet design/rev-c/apply/persona/base.sha256
sha256sum -c --quiet design/rev-c/apply/integration/base.sha256
#### LANDING step 1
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
#### LANDING step 2
patch -p1 --dry-run < design/rev-c/apply/protocol/protocol.diff > /dev/null
patch -p1           < design/rev-c/apply/protocol/protocol.diff | grep -c "^patching file"
cd protocol
python3 gen_limits.py | tail -1; python3 gen_messages.py | tail -1; python3 gen_vectors.py | tail -1
sha256sum limits.json vectors.json
python3 gen_limits.py --check && python3 gen_messages.py --check && python3 gen_vectors.py --check
python3 ref_codec.py --selftest
nice -n 19 python3 -m pytest -q -p no:cacheprovider tests | tail -1
cd ..
#### LANDING step 3 (apply only; build, ctest, smoke, scenarios SKIPPED: landA.log l.175/180/186)
patch -p1 --dry-run < design/rev-c/apply/firmware/firmware.diff > /dev/null
patch -p1           < design/rev-c/apply/firmware/firmware.diff | grep -c "^patching file"
#### LANDING step 4 (apply + generators; brain suite, doc_counts, quickstart SKIPPED: landA.log l.203, run_all.log l.54-58)
patch -p1 < design/rev-c/proposals-mind/poses_brain.diff | grep -c "^patching file"
patch -p1 < design/rev-c/proposals-mind/expressions.diff | grep -c "^patching file"
patch -p1 --dry-run < design/rev-c/apply/brain/brain.diff > /dev/null
patch -p1           < design/rev-c/apply/brain/brain.diff | grep -c "^patching file"
patch -p1 < design/rev-c/apply/brain/persona_STOP_DESIGN.diff
(cd brain && python3 scripts/gen_expressions.py && python3 scripts/gen_expressions.py --check)
#### LANDING step 5 (persona suite SKIPPED: landA.log l.226, run_all.log l.50)
patch -p1 --dry-run < design/rev-c/apply/persona/persona.diff > /dev/null
patch -p1           < design/rev-c/apply/persona/persona.diff | grep -c "^patching file"
find . -name '*.rej' -o -name '*.orig'
(cd brain && python3 scripts/gen_expressions.py && python3 scripts/gen_expressions.py --check)
(cd persona && python3 validate_expressions.py | tail -1 && python3 check_skills.py | grep RESULT)
#### LANDING step 6 (apply + collision_free check; run_all.sh SKIPPED: close-guide/logs/run_all.log l.214 ALL PASSED)
patch -p1 --dry-run < design/rev-c/apply/integration/integration.diff > /dev/null
patch -p1           < design/rev-c/apply/integration/integration.diff | grep -c "^patching file"
python3 integration/tools/make_collision_free.py integration/gapmap.json --check
echo "collision_free --check rc=$?"
#### LANDING step 7 (section 4 shortcut, as the proof run)
sha256sum design/spec.json
patch -p1 --dry-run < design/rev-c/apply/cad/cad.diff | grep -c "^checking file cad/"
patch -p1           < design/rev-c/apply/cad/cad.diff | grep -c "^patching file"
X="-x __pycache__ -x .pytest_cache -x out -x CHECK_REPORT.md -x PRINT_GUIDE.md"
diff -rq $X cad $S/revc/install-body/robot/cad; echo "cad inputs vs install-body rc=$?"
diff -rq $X cad $S/revc/install-body-check/robot/cad; echo "cad inputs vs install-body-check rc=$?"
cmp design/spec.json $S/revc/install-body/robot/design/spec.json; echo "spec vs install-body rc=$?"
awk '{print $2}' design/rev-c/apply/cad/logs/cad_generated.sha256 | (cd $S/revc/install-body/robot && xargs cp --parents -t $C/fresh/robot)
echo "cad hash list: $(sha256sum -c design/rev-c/apply/cad/logs/cad_generated.sha256 2>/dev/null | grep -c ': OK$') of $(wc -l < design/rev-c/apply/cad/logs/cad_generated.sha256) OK"
#### LANDING step 8
export PATH=$PYENV:$PATH
export NODE_PATH=/opt/node-tools/node_modules
patch -p1 --dry-run < design/rev-c/apply/drawings/drawings.diff | grep -c "^checking file drawings/"
patch -p1           < design/rev-c/apply/drawings/drawings.diff | grep -c "^patching file"
cd drawings
nice -n 19 python make_all.py > $C/logs/fresh_draw_make.log 2>&1; echo "make_all rc=$?"; grep -E "gen_views|pdf|index.html|check.py" $C/logs/fresh_draw_make.log
nice -n 19 python check.py -v > $C/logs/fresh_draw_check.log 2>&1; echo "check rc=$?"; grep -E "overall width|passed" $C/logs/fresh_draw_check.log | tail -2
cd ..
#### LANDING steps 9 and 10
cp sim/results/edge_sweep.json $C/edge_sweep_revB.json
sha256sum $C/edge_sweep_revB.json
patch -p1 --dry-run < design/rev-c/apply/sim/sim.diff | grep -c "^checking file sim/"
patch -p1           < design/rev-c/apply/sim/sim.diff | grep -c "^patching file"
find sim -name '*.rej' -o -name '*.orig'
diff -rq -x __pycache__ -x .pytest_cache -x MUJOCO_LOG.TXT -x results -x models -x media -x SIM_REPORT.md -x smoke_test_result.json sim $S/revc/close-body/robot/sim; echo "sim text tree vs bundle result rc=$?"
cmp design/spec.json $S/revc/close-body/robot/design/spec.json; echo "spec vs bundle result rc=$?"
sha256sum $S/revc/close-body/sim-outputs-revC-close.tar.gz
rm -rf sim/results && mkdir sim/results
(cd sim && tar xzf $S/revc/close-body/sim-outputs-revC-close.tar.gz)
echo "sim outputs: $(cd sim && sha256sum -c ../design/rev-c/apply/sim/logs/sim_generated.sha256 2>/dev/null | grep -c ': OK$') of 97 OK"
export MUJOCO_GL=egl
cd sim
nice -n 19 python make_report.py | grep -E "spec stamp|agree"
nice -n 19 python -m pytest -q -p no:cacheprovider tests | tail -1
cd ..
rm -f sim/run_all.log sim/MUJOCO_LOG.TXT
date -u
#### LANDING step 11: docs/REGENERATE.md sections 1 and 2, with the re-made docs.diff
patch -p1 --dry-run < design/rev-c/apply/docs/docs.diff | grep -c "checking file"
patch -p1           < design/rev-c/apply/docs/docs.diff > /dev/null; echo "apply rc=$?"
find . -name '*.rej' -o -name '*.orig'
cd docs
python3 bom.py | head -1; python3 bom.py | tail -1
python3 bom.py --check > /dev/null; echo "bom --check rc=$?"
python3 gen_risks.py
python3 check_docs.py > $C/logs/fresh_check_docs.log 2>&1; echo "check_docs rc=$?"; grep -E "^RESULT|^TOTAL|mismatches|^FAIL" $C/logs/fresh_check_docs.log
nice -n 19 python3 -m pytest -q -p no:cacheprovider test_check_docs.py > $C/logs/fresh_test_check_docs.log 2>&1; echo "pytest rc=$?"; tail -1 $C/logs/fresh_test_check_docs.log
cd ..
date -u
#### LANDING step 12
(cd design && python3 budgets.py | tail -1)
(cd design/rev-c && python3 tools/make_founder_page.py --check spec.json FOUNDER_DECISIONS.md | tail -2; echo "founder --check rc=${PIPESTATUS[0]}")
(cd drawings && nice -n 19 python check.py -v | grep "check.py:"; echo "drawings check rc=${PIPESTATUS[0]}")
(cd docs && python3 check_docs.py | grep "^RESULT")
#### LANDING step 13
(cd design && python3 budgets.py | tail -1)
rm design/spec.revB.json design/MASTER_SPEC.revB.md design/budgets.revB.py protocol/limits.revB.json
ls design/*.revB.* protocol/*.revB.* 2>&1
date -u
echo LAND_D_DONE
