#!/bin/bash
# close5-fix-body lane: the landing order on a fresh copy of the official tree, with this lane's staged design and docs
# bundles, budgets.py, report and guides; every step's commands from the guides. Heavy mind steps (firmware build, ctest,
# scenarios, brain and persona suites, run_all.sh) are not repeated: nothing they read changed (only design/budgets*.py/txt
# and docs/ changed).
S=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad
C=$S/revc/close5-fix-body
PYENV=$S/cadenv/bin
F=$C/fresh
set -v
date -u
rm -rf $F && mkdir -p $F
tar -C /home/user/Car --exclude='__pycache__' --exclude='.pytest_cache' --exclude='robot/persona/evals/heldout_r9' -cf - robot | tar -C $F -xf -
ls $F/robot/persona/evals | grep -c heldout_r9
cd $F/robot
sha256sum design/rev-c/spec.json
# this lane's files as they will be in the repository
cp $C/work/budgets.new.py design/rev-c/budgets.py
cp $C/work/design/rev-c/budgets-report.txt design/rev-c/budgets-report.txt
rm -rf design/rev-c/apply/design design/rev-c/apply/docs
cp -a $C/stage/apply/design $C/stage/apply/docs design/rev-c/apply/
cp $C/stage/apply/LANDING.md $C/stage/apply/LANDING-MIND.md design/rev-c/apply/
cp $C/work/docs.diff design/rev-c/apply/docs/docs.diff
sha256sum design/rev-c/budgets.py design/rev-c/budgets-report.txt design/rev-c/apply/design/design.diff design/rev-c/apply/docs/docs.diff
#### step 0
sha256sum -c design/rev-c/apply/design/base.sha256 2>/dev/null | grep -v ': OK$' | grep -v "__pycache__\|\.pytest_cache"
sha256sum -c design/rev-c/apply/design/base.sha256 2>/dev/null | grep -c "FAILED open or read"
sha256sum -c design/rev-c/apply/cad/base.sha256 | grep -v ': OK$'
sha256sum -c design/rev-c/apply/drawings/base.sha256 | grep -v ': OK$'
sha256sum -c design/rev-c/apply/sim/base.sha256 2>/dev/null | grep -v ': OK$' | grep -v "\.pytest_cache"
sha256sum -c --quiet design/rev-c/apply/docs/base.sha256; echo "docs base rc=$?"
grep -E "  protocol/" design/rev-c/apply/protocol/base.sha256 | grep -v "__pycache__\|\.pytest_cache" | sha256sum -c --quiet
sha256sum -c --quiet design/rev-c/apply/firmware/base.sha256
sha256sum -c --quiet design/rev-c/apply/brain/base.sha256
sha256sum -c --quiet design/rev-c/apply/persona/base.sha256
sha256sum -c --quiet design/rev-c/apply/integration/base.sha256
#### step 1 (LANDING-MIND step 1 = design/REGENERATE.md steps 0 and 1)
bash $C/scripts/steps01_close5.sh $F/robot $C/logs/fresh_budgets.log
#### step 2
patch -p1           < design/rev-c/apply/protocol/protocol.diff | grep -c "^patching file"
(cd protocol && python3 gen_limits.py | tail -1; python3 gen_messages.py | tail -1; python3 gen_vectors.py | tail -1)
#### step 3 apply only (build, ctest and scenarios not repeated)
patch -p1           < design/rev-c/apply/firmware/firmware.diff | grep -c "^patching file"
#### step 4 apply + generators (suite not repeated)
patch -p1 < design/rev-c/proposals-mind/poses_brain.diff | grep -c "^patching file"
patch -p1 < design/rev-c/proposals-mind/expressions.diff | grep -c "^patching file"
patch -p1           < design/rev-c/apply/brain/brain.diff | grep -c "^patching file"
patch -p1 < design/rev-c/apply/brain/persona_STOP_DESIGN.diff
(cd brain && python3 scripts/gen_expressions.py && python3 scripts/gen_expressions.py --check)
#### step 5 (suite not repeated)
patch -p1           < design/rev-c/apply/persona/persona.diff | grep -c "^patching file"
find . -name '*.rej' -o -name '*.orig'
(cd brain && python3 scripts/gen_expressions.py && python3 scripts/gen_expressions.py --check)
#### step 6 apply (run_all.sh not repeated)
patch -p1           < design/rev-c/apply/integration/integration.diff | grep -c "^patching file"
python3 integration/tools/make_collision_free.py integration/gapmap.json --check; echo "collision rc=$?"
#### step 7 cad: section 1, then the LANDING.md step 7 comparison block, then section 4
patch -p1 --dry-run < design/rev-c/apply/cad/cad.diff | grep -c "^checking file cad/"
patch -p1           < design/rev-c/apply/cad/cad.diff | grep -c "^patching file"
IB=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-body/robot
diff -rq -x __pycache__ -x .pytest_cache -x out -x CHECK_REPORT.md -x PRINT_GUIDE.md cad $IB/cad; echo "cad comparison rc=$?"
cmp design/spec.json $IB/design/spec.json; echo "spec cmp rc=$?"
sed 's/^[0-9a-f]\{64\}  //' design/rev-c/apply/cad/logs/cad_generated.sha256 > $C/cad_files.txt
wc -l < $C/cad_files.txt
tar -C "$IB" -cf - -T $C/cad_files.txt | tar -xf -; echo "tar rc=${PIPESTATUS[0]} ${PIPESTATUS[1]}"
sha256sum -c design/rev-c/apply/cad/logs/cad_generated.sha256 | grep -v ': OK$'
echo "cad hash list: $(sha256sum -c design/rev-c/apply/cad/logs/cad_generated.sha256 2>/dev/null | grep -c ': OK$') OK"
rm $C/cad_files.txt
#### step 8 drawings, with the LANDING.md step 8 NODE_PATH line
export PATH=$PYENV:$PATH
export NODE_PATH=/opt/node-tools/node_modules
patch -p1           < design/rev-c/apply/drawings/drawings.diff | grep -c "^patching file"
cd drawings
nice -n 19 python make_all.py > $C/logs/fresh_draw_make.log 2>&1; echo "make_all rc=$?"; grep -E "gen_views|pages|sheets" $C/logs/fresh_draw_make.log | head -5
nice -n 19 python check.py -v 2>&1 | grep "check.py:"
cd ..
#### steps 9 and 10, with the LANDING.md step 10 blocks
cp sim/results/edge_sweep.json $C/edge_sweep_revB.json; sha256sum $C/edge_sweep_revB.json; rm $C/edge_sweep_revB.json
patch -p1           < design/rev-c/apply/sim/sim.diff | grep -c "^patching file"
R=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/close5-body/robot
A=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/close5-body/sim-outputs-revC-close5.tar.gz
diff -rq -x __pycache__ -x .pytest_cache -x MUJOCO_LOG.TXT -x results -x models -x media -x SIM_REPORT.md -x smoke_test_result.json sim $R/sim; echo "sim tree rc=$?"
cmp design/spec.json $R/design/spec.json; echo "spec cmp rc=$?"
sha256sum $A
rm -rf sim/results && mkdir sim/results
(cd sim && tar xzf $A); echo "untar rc=$?"
(cd sim && sha256sum -c ../design/rev-c/apply/sim/logs/sim_generated.sha256 | grep -v ': OK$'); echo "(grep rc=$?: 1 means every line OK)"
echo "sim outputs: $(cd sim && sha256sum -c ../design/rev-c/apply/sim/logs/sim_generated.sha256 2>/dev/null | grep -c ': OK$') OK"
export MUJOCO_GL=egl
cp sim/SIM_REPORT.md $C/SIM_REPORT.unpacked.md
cd sim
nice -n 19 python make_report.py | tail -1
nice -n 19 python -m pytest -q -p no:cacheprovider tests | tail -1
cd ..
cmp sim/SIM_REPORT.md $C/SIM_REPORT.unpacked.md; echo "SIM_REPORT byte-identical rc=$?"; rm $C/SIM_REPORT.unpacked.md
rm -f sim/run_all.log sim/MUJOCO_LOG.TXT
#### step 11 docs (staged docs.diff)
sha256sum -c --quiet design/rev-c/apply/docs/base.sha256; echo "docs base rc=$?"
patch -p1 --dry-run < design/rev-c/apply/docs/docs.diff | grep -c "^checking file"
# the earlier bundle 64161fb8 on a copy of docs/, to show what it prints with the new design count
rm -rf $C/docsold && mkdir -p $C/docsold && cp -a docs $C/docsold/docs
patch -p1           < design/rev-c/apply/docs/docs.diff > /dev/null; echo "apply rc=$?"
find docs -name '*.rej' -o -name '*.orig'
cd docs
python3 bom.py --check > /dev/null; echo "bom --check rc=$?"
python3 gen_risks.py
python3 check_docs.py > $C/logs/fresh_check_docs.log 2>&1; echo "check_docs rc=$?"; grep -E "^RESULT|^TOTAL|mismatches|^FAIL" $C/logs/fresh_check_docs.log
nice -n 19 python3 -m pytest -q -p no:cacheprovider test_check_docs.py > $C/logs/fresh_test_check_docs.log 2>&1; echo "pytest rc=$?"; tail -1 $C/logs/fresh_test_check_docs.log
cd ..
mv docs docs.new && cp -a $C/docsold/docs docs && patch -p1 -s < /home/user/Car/robot/design/rev-c/apply/docs/docs.diff; echo "old 64161fb8 apply rc=$?"
(cd docs && python3 gen_risks.py > /dev/null && python3 check_docs.py > $C/logs/fresh_check_docs_old64161fb8.log 2>&1; echo "check_docs with 64161fb8 rc=$?"; grep -E "^RESULT|^FAIL" $C/logs/fresh_check_docs_old64161fb8.log)
rm -rf docs && mv docs.new docs && rm -rf $C/docsold
#### step 12
(cd design && python3 budgets.py | tail -1; echo "rc=${PIPESTATUS[0]}")
(cd design/rev-c && python3 tools/make_founder_page.py --check spec.json FOUNDER_DECISIONS.md | tail -2; echo "founder --check rc=${PIPESTATUS[0]}")
(cd drawings && nice -n 19 python check.py -v 2>&1 | grep "check.py:")
(cd docs && python3 check_docs.py | tail -1)
#### step 13
(cd design && python3 budgets.py | tail -1)
rm design/spec.revB.json design/MASTER_SPEC.revB.md design/budgets.revB.py protocol/limits.revB.json; echo "rm rc=$?"
find . -name '*.rej' -o -name '*.orig' | wc -l
date -u
echo FRESH_PROOF_DONE
