#!/bin/bash
# SEAL PROOF: apply/LANDING.md followed from the first line to the last on a fresh copy of the official tree, every bundle,
# with this round's staged LANDING.md (proof section written after the run) and re-made docs.diff put in; LANDING-MIND.md
# and every other bundle as they are in the repository. Commands copied from the guide each step
# names; only the scratch paths changed (B, W, R, the /tmp files). "# extra:" lines only observe.
S=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad
C=$S/revc/close5-seal
PYENV=$S/cadenv/bin
set -v
date -u; uptime; df -h $S | tail -1
rm -rf $C/fresh $C/B $C/W && mkdir -p $C/fresh
tar -C /home/user/Car --exclude='__pycache__' --exclude='.pytest_cache' --exclude='robot/persona/evals/heldout_r9' -cf - robot | tar -C $C/fresh -xf -
du -sh $C/fresh/robot
ls $C/fresh/robot/persona/evals | grep -c heldout_r9
cd $C/fresh/robot
cp $C/stage/LANDING.md design/rev-c/apply/
cp $C/stage/docs.diff design/rev-c/apply/docs/docs.diff
sha256sum design/rev-c/apply/LANDING.md design/rev-c/apply/LANDING-MIND.md design/rev-c/apply/*/*.diff design/rev-c/proposals-mind/poses_brain.diff design/rev-c/proposals-mind/expressions.diff design/rev-c/spec.json
B=$C/B
W=$C/W
mkdir -p -m 700 $W
#### LANDING step 0
## design/REGENERATE.md "Before you start" 1
sha256sum -c design/rev-c/apply/design/base.sha256 | grep -v ': OK$'     # six lines + cache lines (LANDING step 0)
## cad/REGENERATE.md section 0
sha256sum -c design/rev-c/apply/cad/base.sha256 | grep -v ': OK$'
## drawings/REGENERATE.md section 0
sha256sum -c design/rev-c/apply/drawings/base.sha256 | grep -v ': OK$'
## sim/REGENERATE.md section 0.2
sha256sum -c design/rev-c/apply/sim/base.sha256 | grep -v ': OK$'
## docs/REGENERATE.md section 1, first line
sha256sum -c --quiet design/rev-c/apply/docs/base.sha256
echo "docs base rc=$?"   # extra:
## LANDING-MIND step 0
grep -E "  protocol/" design/rev-c/apply/protocol/base.sha256 | grep -v "__pycache__\|\.pytest_cache" | sha256sum -c --quiet
sha256sum -c --quiet design/rev-c/apply/firmware/base.sha256
sha256sum -c --quiet design/rev-c/apply/brain/base.sha256
sha256sum -c --quiet design/rev-c/apply/persona/base.sha256
sha256sum -c --quiet design/rev-c/apply/integration/base.sha256
date -u
#### LANDING step 1 = LANDING-MIND step 1
cp design/spec.json      design/spec.revB.json
cp design/MASTER_SPEC.md design/MASTER_SPEC.revB.md
cp design/budgets.py     design/budgets.revB.py
cp protocol/limits.json  protocol/limits.revB.json
ls design/spec.revA.json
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
# extra: counts and the other sha256 of design/REGENERATE.md step 1
for k in PASS WARN FAIL; do echo "$k $(grep -c "^  \[$k\] " design/budgets-report.txt)"; done
grep -n "not yet adopted\|candidate, not adopted\|revision C candidate" design/rev-c/MASTER_SPEC.md; echo "grep rc=$?"
sha256sum design/MASTER_SPEC.md design/budgets.py design/rev-c/budgets.py design/budgets-report.txt design/rev-c/budgets-report.txt
wc -c design/budgets.py design/budgets-report.txt
date -u
#### LANDING step 2 = LANDING-MIND step 2
patch -p1 --dry-run < design/rev-c/apply/protocol/protocol.diff > /dev/null
patch -p1           < design/rev-c/apply/protocol/protocol.diff | grep -c "^patching file"
cd protocol
python3 gen_limits.py | tail -1; python3 gen_messages.py | tail -1; python3 gen_vectors.py | tail -1
sha256sum limits.json vectors.json
python3 gen_limits.py --check && python3 gen_messages.py --check && python3 gen_vectors.py --check
python3 ref_codec.py --selftest
nice -n 19 python3 -m pytest -q -p no:cacheprovider tests | tail -1
cd ..
date -u
#### LANDING step 3 = LANDING-MIND step 3
patch -p1 --dry-run < design/rev-c/apply/firmware/firmware.diff > /dev/null
patch -p1           < design/rev-c/apply/firmware/firmware.diff | grep -c "^patching file"
nice -n 19 cmake -S firmware -B $B -DCMAKE_BUILD_TYPE=Release > /dev/null
nice -n 19 cmake --build $B -j2 > /dev/null && echo build ok
grep "RISHA_SANITIZE" $B/CMakeCache.txt   # extra: the memory-error detectors are on in this build
(cd $B && nice -n 19 ctest 2>&1 | tail -3)
$B/risha_mcu_host --port 27391 --quiet & sleep 1
python3 firmware/tools/host_smoke.py --port 27391 | tail -1; kill %1
wait
date -u
## LANDING-MIND step 3, second block
nice -n 19 python3 firmware/tools/run_scenarios.py --host $B/risha_mcu_host --repeat 3 | tail -1
date -u
#### LANDING step 4 = LANDING-MIND step 4
patch -p1 < design/rev-c/proposals-mind/poses_brain.diff | grep -c "^patching file"
patch -p1 < design/rev-c/proposals-mind/expressions.diff | grep -c "^patching file"
patch -p1 --dry-run < design/rev-c/apply/brain/brain.diff > /dev/null
patch -p1           < design/rev-c/apply/brain/brain.diff | grep -c "^patching file"
patch -p1 < design/rev-c/apply/brain/persona_STOP_DESIGN.diff
(cd brain && python3 scripts/gen_expressions.py && python3 scripts/gen_expressions.py --check)
(cd brain && nice -n 19 python3 -m pytest -q -p no:cacheprovider tests > $W/brain_pytest.log 2>&1; tail -1 $W/brain_pytest.log)
(cd brain && python3 scripts/doc_counts.py --log $W/brain_pytest.log --check)
echo "doc_counts rc=$?"   # extra:
cp $W/brain_pytest.log $C/logs/seal_brain_pytest.log   # extra: keep the log
grep -E "^FAILED" $W/brain_pytest.log   # extra: which tests failed, if any
for t in "tests/test_round4_fixes4.py::test_r1_r2_the_hold_decision_and_the_list_check_on_5000_characters_are_fast" "tests/test_round4_fixes3.py::test_w3_the_check_on_5000_characters_stays_under_5_ms" "tests/test_round4_fixes2.py::test_n1_the_check_on_5000_characters_stays_under_5_ms"; do if grep -q "^FAILED $t" $W/brain_pytest.log; then echo "extra: run alone 5 times: $t"; (cd brain && for i in 1 2 3 4 5; do python3 -m pytest -q -p no:cacheprovider "$t" | tail -1; done); fi; done   # extra: Known timing misses
(cd brain && python3 examples/quickstart.py | tail -1)
date -u
#### LANDING step 5 = LANDING-MIND step 5 (the cp line skipped: official tree)
patch -p1 --dry-run < design/rev-c/apply/persona/persona.diff > /dev/null
patch -p1           < design/rev-c/apply/persona/persona.diff | grep -c "^patching file"
find . -name '*.rej' -o -name '*.orig'
(cd brain && python3 scripts/gen_expressions.py && python3 scripts/gen_expressions.py --check)
cd persona
python3 validate_expressions.py | tail -1
python3 check_skills.py | grep RESULT
nice -n 19 python3 -m pytest -q -p no:cacheprovider tests | tail -1
cd ..
date -u
echo PART_A_DONE
#### LANDING step 6 = LANDING-MIND step 6
uptime
patch -p1 --dry-run < design/rev-c/apply/integration/integration.diff > /dev/null
patch -p1           < design/rev-c/apply/integration/integration.diff | grep -c "^patching file"
python3 integration/tools/make_collision_free.py integration/gapmap.json --check
echo "collision_free --check rc=$?"   # extra:
RISHA_WORK=$W nice -n 19 bash integration/run_all.sh > $W/run_all.log 2>&1; tail -3 $W/run_all.log
cp $W/run_all.log $C/logs/seal_run_all.log   # extra: keep the log
grep -E "^FAILED|failed" $W/run_all.log | head -20   # extra:
for t in "tests/test_round4_fixes4.py::test_r1_r2_the_hold_decision_and_the_list_check_on_5000_characters_are_fast" "tests/test_round4_fixes3.py::test_w3_the_check_on_5000_characters_stays_under_5_ms" "tests/test_round4_fixes2.py::test_n1_the_check_on_5000_characters_stays_under_5_ms"; do if grep -q "^FAILED $t" $W/run_all.log; then echo "extra: run alone 5 times: $t"; (cd brain && for i in 1 2 3 4 5; do python3 -m pytest -q -p no:cacheprovider "$t" | tail -1; done); fi; done   # extra: Known timing misses
date -u
uptime
echo PART_B_DONE
#### LANDING step 7: cad/REGENERATE.md sections 0, 1 and 4
sha256sum design/spec.json
patch -p1 --dry-run < design/rev-c/apply/cad/cad.diff | grep -c "^checking file cad/"
patch -p1           < design/rev-c/apply/cad/cad.diff | grep -c "^patching file"
find cad -name '*.rej' -o -name '*.orig'
sha256sum cad/params.json cad/check.py cad/render.py
## section 4 condition: the patched cad/ and design/spec.json are the trees the outputs were built from
X="-x __pycache__ -x .pytest_cache -x out -x CHECK_REPORT.md -x PRINT_GUIDE.md"
diff -rq $X cad $S/revc/install-body/robot/cad; echo "cad inputs vs install-body rc=$?"
diff -rq $X cad $S/revc/install-body-check/robot/cad; echo "cad inputs vs install-body-check rc=$?"
cmp design/spec.json $S/revc/install-body/robot/design/spec.json; echo "spec vs install-body rc=$?"
cmp design/spec.json $S/revc/install-body-check/robot/design/spec.json; echo "spec vs install-body-check rc=$?"
## section 4 commands (the /tmp list put in the private folder)
IB=$S/revc/install-body/robot
sed 's/^[0-9a-f]\{64\}  //' design/rev-c/apply/cad/logs/cad_generated.sha256 > $C/cad_files.txt     # the 155 paths
wc -l < $C/cad_files.txt
tar -C "$IB" -cf - -T $C/cad_files.txt | tar -xf -
echo "tar rc=${PIPESTATUS[0]} ${PIPESTATUS[1]}"   # extra:
sha256sum -c design/rev-c/apply/cad/logs/cad_generated.sha256 | grep -v ': OK$'
rm $C/cad_files.txt
echo "cad hash list: $(sha256sum -c design/rev-c/apply/cad/logs/cad_generated.sha256 2>/dev/null | grep -c ': OK$') of $(wc -l < design/rev-c/apply/cad/logs/cad_generated.sha256) OK"   # extra:
grep -m3 -E "PASS|WARN|FAIL" cad/CHECK_REPORT.md   # extra:
date -u
#### LANDING step 8: drawings/REGENERATE.md sections 0 to 2
export PATH=$PYENV:$PATH
export NODE_PATH=/opt/node-tools/node_modules
patch -p1 --dry-run < design/rev-c/apply/drawings/drawings.diff | grep -c "^checking file drawings/"
patch -p1           < design/rev-c/apply/drawings/drawings.diff | grep -c "^patching file"
grep -n '"revision"' drawings/layout.json
sha256sum drawings/layout.json drawings/risha_draw/s06_keel.py
cd drawings
nice -n 19 python make_all.py > $C/logs/seal_draw_make.log 2>&1; echo "make_all rc=$?"; grep -E "gen_views|pdf|index.html|check.py" $C/logs/seal_draw_make.log
nice -n 19 python check.py -v > $C/logs/seal_draw_check.log 2>&1; echo "check rc=$?"; grep -E "overall width|check.py:" $C/logs/seal_draw_check.log | tail -2
cd ..
date -u
#### LANDING steps 9 and 10: sim/REGENERATE.md sections 0, 1 and 4 (the /tmp file of 0.3 put in the private folder)
sha256sum design/spec.json
cp sim/results/edge_sweep.json $C/edge_sweep_revB.json
sha256sum $C/edge_sweep_revB.json
patch -p1 --dry-run < design/rev-c/apply/sim/sim.diff | grep -c "^checking file sim/"
patch -p1           < design/rev-c/apply/sim/sim.diff | grep -c "^patching file"
find sim -name '*.rej' -o -name '*.orig'
## LANDING step 10: the comparison (R = the bundle's result named in sim/REGENERATE.md section 4)
R=$S/revc/close5-body/robot
diff -rq -x __pycache__ -x .pytest_cache -x MUJOCO_LOG.TXT -x results -x models -x media -x SIM_REPORT.md -x smoke_test_result.json sim $R/sim; echo "sim text tree rc=$?"
cmp design/spec.json $R/design/spec.json; echo "spec rc=$?"
diff -rq -x __pycache__ -x .pytest_cache -x results -x models -x media -x SIM_REPORT.md -x smoke_test_result.json sim $R/sim; echo "extra: the same without -x MUJOCO_LOG.TXT rc=$?"
sha256sum $S/revc/close5-body/sim-outputs-revC-close5.tar.gz
rm -rf sim/results && mkdir sim/results
(cd sim && tar xzf $S/revc/close5-body/sim-outputs-revC-close5.tar.gz)
cd sim && sha256sum -c ../design/rev-c/apply/sim/logs/sim_generated.sha256 | grep -v ': OK$'; cd ..
echo "sim outputs: $(cd sim && sha256sum -c ../design/rev-c/apply/sim/logs/sim_generated.sha256 2>/dev/null | grep -c ': OK$') of 97 OK"   # extra:
export MUJOCO_GL=egl
cp sim/SIM_REPORT.md $C/SIM_REPORT.unpacked.md   # extra:
## the two commands of sim/VERIFICATION.md section 0
cd sim
nice -n 19 python make_report.py
nice -n 19 python -m pytest -q -p no:cacheprovider tests | tail -1
grep -c "No explanation written yet" SIM_REPORT.md
cd ..
cmp sim/SIM_REPORT.md $C/SIM_REPORT.unpacked.md; echo "SIM_REPORT rewritten byte-identical rc=$?"   # extra:
rm -f sim/run_all.log sim/MUJOCO_LOG.TXT $C/SIM_REPORT.unpacked.md
date -u
#### LANDING step 11: docs/REGENERATE.md sections 1 and 2
patch -p1 --dry-run < design/rev-c/apply/docs/docs.diff | grep -c "checking file"
patch -p1           < design/rev-c/apply/docs/docs.diff > /dev/null; echo "apply rc=$?"
find . -name '*.rej' -o -name '*.orig'
cd docs
python3 bom.py | head -1; python3 bom.py | tail -1
python3 bom.py --check > /dev/null; echo "bom --check rc=$?"
python3 gen_risks.py
python3 check_docs.py > $C/logs/seal_check_docs.log 2>&1; echo "check_docs rc=$?"; grep -E "^RESULT|^TOTAL|mismatches|^FAIL" $C/logs/seal_check_docs.log
nice -n 19 python3 -m pytest -q -p no:cacheprovider test_check_docs.py > $C/logs/seal_test_check_docs.log 2>&1; echo "pytest rc=$?"; tail -1 $C/logs/seal_test_check_docs.log
cd ..
date -u
#### LANDING step 12
(cd design && python3 budgets.py | tail -1)
(cd design/rev-c && python3 tools/make_founder_page.py --check spec.json FOUNDER_DECISIONS.md | tail -3; echo "founder --check rc=${PIPESTATUS[0]}")
(cd drawings && nice -n 19 python check.py -v | grep "check.py:"; echo "drawings check rc=${PIPESTATUS[0]}")
(cd docs && python3 check_docs.py | grep "^RESULT")
tail -1 $W/run_all.log
#### LANDING step 13 = LANDING-MIND step 7
(cd design && python3 budgets.py | tail -1)
rm design/spec.revB.json design/MASTER_SPEC.revB.md design/budgets.revB.py protocol/limits.revB.json
ls design/*.revB.* protocol/*.revB.* 2>&1
find . -name '*.rej' -o -name '*.orig' | wc -l
date -u; uptime
echo PROVE_DONE
#### extra (after the guide): the documents check with the two earlier docs bundles, and the mutation of this round's fix
S5=$S/revc
cp -a docs $C/docs.landed
patch -p1 -R -s < design/rev-c/apply/docs/docs.diff; echo "new docs.diff reversed rc=$?"
sha256sum $S5/close5-fix-body/work/docs.diff
patch -p1 -s < $S5/close5-fix-body/work/docs.diff; echo "31e37215 applied rc=$?"
(cd docs && python3 bom.py > /dev/null && python3 gen_risks.py > /dev/null && python3 check_docs.py > $C/logs/seal_check_docs_with_31e37215.log 2>&1; echo "check_docs with 31e37215 rc=$?")
grep -E "^RESULT|^TOTAL|mismatches|^FAIL" $C/logs/seal_check_docs_with_31e37215.log
patch -p1 -R -s < $S5/close5-fix-body/work/docs.diff; echo "31e37215 reversed rc=$?"
sha256sum $S5/close5-guide/stage/docs.diff
patch -p1 -s < $S5/close5-guide/stage/docs.diff; echo "64161fb8 applied rc=$?"
(cd docs && python3 bom.py > /dev/null && python3 gen_risks.py > /dev/null && python3 check_docs.py > $C/logs/seal_check_docs_with_64161fb8.log 2>&1; echo "check_docs with 64161fb8 rc=$?")
grep -E "^RESULT|^TOTAL|mismatches|^FAIL" $C/logs/seal_check_docs_with_64161fb8.log
patch -p1 -R -s < $S5/close5-guide/stage/docs.diff; echo "64161fb8 reversed rc=$?"
patch -p1 -s < design/rev-c/apply/docs/docs.diff; echo "new docs.diff applied again rc=$?"
(cd docs && python3 bom.py > /dev/null && python3 gen_risks.py > /dev/null)
diff -r docs $C/docs.landed; echo "docs equal to the landed docs rc=$?"
## mutation: the fix removed (STATUS.md brain line back to 1370), test_check_docs run in full
sed -i 's/revision C, 1377 tests passed/revision C, 1370 tests passed/' docs/STATUS.md; grep -c "revision C, 1370 tests passed" docs/STATUS.md
(cd docs && python3 check_docs.py > $C/logs/seal_mutation_check_docs.log 2>&1; echo "mutation check_docs rc=$?"; grep -E "^RESULT|^FAIL" $C/logs/seal_mutation_check_docs.log)
(cd docs && nice -n 19 python3 -m pytest -q -p no:cacheprovider test_check_docs.py > $C/logs/seal_mutation_test_check_docs.log 2>&1; echo "mutation pytest rc=$?"; grep -E "^FAILED|passed|failed" $C/logs/seal_mutation_test_check_docs.log | tail -5)
cp $C/docs.landed/STATUS.md docs/STATUS.md
(cd docs && python3 check_docs.py | grep "^RESULT")
diff -r docs $C/docs.landed; echo "restored rc=$?"
rm -rf $C/docs.landed
date -u
echo EXTRA_DONE
