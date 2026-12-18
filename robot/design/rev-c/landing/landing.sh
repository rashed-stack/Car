#!/bin/bash
# Landing of revision C on the official tree (stage 3, 2026-12-18). Commands copied from the guide each step names
# (apply/LANDING.md, LANDING-MIND.md, the bundles' REGENERATE.md, PREPARED-OUTPUTS.md). Only the scratch paths differ.
# Lines marked "# extra:" only observe; they change no official file.
S=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad
B=$S/revc/stage3/land-B
W=$S/revc/stage3/land-W
L=/home/user/Car/robot/design/rev-c/landing
PYENV=$S/cadenv/bin
mkdir -p -m 700 $W            # setup (run once at 03:40 UTC, before block s00a)
cd /home/user/Car/robot

######## block s00a_prechecks
#### Before any change (task item 1)
date -u; uptime; df -h $S | tail -1
(cd /home/user/Car && git status --short -- . ':!robot/persona/evals/heldout_r9'; git rev-parse HEAD)
for p in design protocol firmware brain persona integration cad drawings sim docs; do f=design/rev-c/apply/$p/$p.diff; echo "$p $(sha256sum $f | cut -c1-8) files=$(grep -c '^+++ ' $f) bytes=$(stat -c %s $f)"; done
sha256sum design/rev-c/spec.json design/spec.json design/rev-c/apply/LANDING.md design/rev-c/apply/LANDING-MIND.md design/rev-c/apply/PREPARED-OUTPUTS.md design/rev-c/proposals-mind/poses_brain.diff design/rev-c/proposals-mind/expressions.diff design/rev-c/apply/brain/persona_STOP_DESIGN.diff design/rev-c/apply/cad/cad-outputs-revC.tar.gz design/rev-c/apply/sim/sim-outputs-revC-close5.tar.gz

######## block s00b_step0
#### LANDING step 0: the ten base checks (no base list names persona/evals/heldout_r9: grep -c heldout_r9 of each list is 0)
grep -c heldout_r9 design/rev-c/apply/*/base.sha256
## design/REGENERATE.md "Before you start" 1
sha256sum -c design/rev-c/apply/design/base.sha256 | grep -v ': OK$'     # six lines (+ cache lines if caches are absent)
sha256sum design/rev-c/budgets.py design/rev-c/budgets-report.txt   # extra: must be 161860a3... and 04c2e479...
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

######## block s01_design
#### LANDING step 1 = LANDING-MIND step 1 (= design/REGENERATE.md steps 0 and 1)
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
grep -n "not yet adopted\|candidate, not adopted\|revision C candidate" design/rev-c/MASTER_SPEC.md   # prints nothing (design/REGENERATE.md step 1)
echo "grep rc=$?"   # extra:
cp design/rev-c/spec.json       design/spec.json
cp design/rev-c/MASTER_SPEC.md  design/MASTER_SPEC.md
cp design/rev-c/budgets.py      design/budgets.py
(cd design && python3 budgets.py --save | tail -1)
sha256sum design/spec.json
# extra: counts and the other sha256 of design/REGENERATE.md step 1
for k in PASS WARN FAIL; do echo "$k $(grep -c "^  \[$k\] " design/budgets-report.txt)"; done
sha256sum design/rev-c/spec.json design/MASTER_SPEC.md design/rev-c/MASTER_SPEC.md design/budgets.py design/rev-c/budgets.py design/budgets-report.txt design/rev-c/budgets-report.txt
wc -c design/budgets.py design/budgets-report.txt
ls -l design/*.revB.* protocol/*.revB.*
(cd /home/user/Car && git status --short robot/design/rev-c/merge)   # extra: merge log unchanged byte for byte
date -u

######## block s02_protocol
#### LANDING step 2 = LANDING-MIND step 2
patch -p1 --dry-run < design/rev-c/apply/protocol/protocol.diff > /dev/null
echo "dry run rc=$?"   # extra:
patch -p1           < design/rev-c/apply/protocol/protocol.diff | grep -c "^patching file"
cd protocol
python3 gen_limits.py | tail -1; python3 gen_messages.py | tail -1; python3 gen_vectors.py | tail -1
sha256sum limits.json vectors.json
python3 gen_limits.py --check && python3 gen_messages.py --check && python3 gen_vectors.py --check
python3 ref_codec.py --selftest
nice -n 19 python3 -m pytest -q -p no:cacheprovider tests | tail -1
cd ..
find protocol -name '*.rej' -o -name '*.orig'   # extra:
date -u

######## block s03a_firmware
#### LANDING step 3 = LANDING-MIND step 3, first block
patch -p1 --dry-run < design/rev-c/apply/firmware/firmware.diff > /dev/null
echo "dry run rc=$?"   # extra:
patch -p1           < design/rev-c/apply/firmware/firmware.diff | grep -c "^patching file"
find firmware -name '*.rej' -o -name '*.orig'   # extra:
nice -n 19 cmake -S firmware -B $B -DCMAKE_BUILD_TYPE=Release > /dev/null
nice -n 19 cmake --build $B -j2 > /dev/null && echo build ok
grep "RISHA_SANITIZE" $B/CMakeCache.txt   # extra: the memory-error detectors are on in this build
(cd $B && nice -n 19 ctest 2>&1 | tail -3)
$B/risha_mcu_host --port 27391 --quiet & sleep 1
python3 firmware/tools/host_smoke.py --port 27391 | tail -1; kill %1
wait
date -u

######## block s03b_scenarios
#### LANDING step 3 = LANDING-MIND step 3, second block (the protocol scenarios, a command of its own)
nice -n 19 python3 firmware/tools/run_scenarios.py --host $B/risha_mcu_host --repeat 3 | tail -1
date -u

######## block s04_brain
#### LANDING step 4 = LANDING-MIND step 4
uptime   # extra:
patch -p1 < design/rev-c/proposals-mind/poses_brain.diff | grep -c "^patching file"
patch -p1 < design/rev-c/proposals-mind/expressions.diff | grep -c "^patching file"
patch -p1 --dry-run < design/rev-c/apply/brain/brain.diff > /dev/null
echo "dry run rc=$?"   # extra:
patch -p1           < design/rev-c/apply/brain/brain.diff | grep -c "^patching file"
patch -p1 < design/rev-c/apply/brain/persona_STOP_DESIGN.diff
find brain design/rev-c/proposals-mind -name '*.rej' -o -name '*.orig'   # extra:
(cd brain && python3 scripts/gen_expressions.py && python3 scripts/gen_expressions.py --check)
(cd brain && nice -n 19 python3 -m pytest -q -p no:cacheprovider tests > $W/brain_pytest.log 2>&1; tail -1 $W/brain_pytest.log)
(cd brain && python3 scripts/doc_counts.py --log $W/brain_pytest.log --check)
echo "doc_counts rc=$?"   # extra:
cp $W/brain_pytest.log $L/brain_pytest.log   # extra: keep the log
grep -E "^FAILED" $W/brain_pytest.log   # extra: which tests failed, if any
# Known timing misses (LANDING.md): each failed named 5 ms test run alone 5 times with LANDING-MIND step 6's run-alone commands
for t in "tests/test_round4_fixes4.py::test_r1_r2_the_hold_decision_and_the_list_check_on_5000_characters_are_fast" "tests/test_round4_fixes3.py::test_w3_the_check_on_5000_characters_stays_under_5_ms" "tests/test_round4_fixes2.py::test_n1_the_check_on_5000_characters_stays_under_5_ms"; do if grep -q "^FAILED $t" $W/brain_pytest.log; then echo "run alone 5 times: $t"; (cd brain && for i in 1 2 3 4 5; do python3 -m pytest -q -p no:cacheprovider "$t" | tail -1; done); fi; done
(cd brain && python3 examples/quickstart.py | tail -1)
uptime   # extra:
date -u

######## block s05_persona
#### LANDING step 5 = LANDING-MIND step 5 (the cp line skipped: official tree, LANDING.md "Steps 1 to 6")
patch -p1 --dry-run < design/rev-c/apply/persona/persona.diff > /dev/null
echo "dry run rc=$?"   # extra:
patch -p1           < design/rev-c/apply/persona/persona.diff | grep -c "^patching file"
# the guide's find walks the whole tree: persona/evals/heldout_r9 excluded (task rule 5)
find . -path ./persona/evals/heldout_r9 -prune -o \( -name '*.rej' -o -name '*.orig' \) -print
(cd brain && python3 scripts/gen_expressions.py && python3 scripts/gen_expressions.py --check)
cd persona
python3 validate_expressions.py | tail -1
python3 check_skills.py | grep RESULT
nice -n 19 python3 -m pytest -q -p no:cacheprovider tests | tail -1
cd ..
date -u

######## block s06_integration
#### LANDING step 6 = LANDING-MIND step 6
uptime   # extra:
patch -p1 --dry-run < design/rev-c/apply/integration/integration.diff > /dev/null
echo "dry run rc=$?"   # extra:
patch -p1           < design/rev-c/apply/integration/integration.diff | grep -c "^patching file"
find integration -name '*.rej' -o -name '*.orig'   # extra:
python3 integration/tools/make_collision_free.py integration/gapmap.json --check
echo "collision_free --check rc=$?"   # extra:
RISHA_WORK=$W nice -n 19 bash integration/run_all.sh > $W/run_all.log 2>&1; tail -3 $W/run_all.log
cp $W/run_all.log $L/run_all.log   # extra: keep the log
grep -E "^FAILED|failed" $W/run_all.log | head -20   # extra:
# Known timing misses (LANDING.md): each failed named 5 ms test run alone 5 times with LANDING-MIND step 6's run-alone commands
for t in "tests/test_round4_fixes4.py::test_r1_r2_the_hold_decision_and_the_list_check_on_5000_characters_are_fast" "tests/test_round4_fixes3.py::test_w3_the_check_on_5000_characters_stays_under_5_ms" "tests/test_round4_fixes2.py::test_n1_the_check_on_5000_characters_stays_under_5_ms"; do if grep -q "^FAILED $t" $W/run_all.log; then echo "run alone 5 times: $t"; (cd brain && for i in 1 2 3 4 5; do python3 -m pytest -q -p no:cacheprovider "$t" | tail -1; done); fi; done
uptime   # extra:
date -u

######## block s07_cad
#### LANDING step 7: cad/REGENERATE.md sections 0 and 1, then the repository archive (PREPARED-OUTPUTS.md, step 7 fallback)
## section 0.1 (0.2, the base check, ran in step 0)
sha256sum design/spec.json
## section 1
patch -p1 --dry-run < design/rev-c/apply/cad/cad.diff | grep -c "^checking file cad/"
patch -p1           < design/rev-c/apply/cad/cad.diff | grep -c "^patching file"
find cad -name '*.rej' -o -name '*.orig'
sha256sum cad/params.json cad/check.py cad/render.py
## LANDING.md step 7 comparison block, run because the private trees still exist (recorded; not needed to pass)
IB=$S/revc/install-body/robot
diff -rq -x __pycache__ -x .pytest_cache -x out -x CHECK_REPORT.md -x PRINT_GUIDE.md cad $IB/cad; echo "cad inputs vs install-body rc=$?"
cmp design/spec.json $IB/design/spec.json; echo "spec vs install-body rc=$?"
diff -rq -x __pycache__ -x .pytest_cache -x out -x CHECK_REPORT.md -x PRINT_GUIDE.md cad $S/revc/install-body-check/robot/cad; echo "extra: cad inputs vs install-body-check rc=$?"
cmp design/spec.json $S/revc/install-body-check/robot/design/spec.json; echo "extra: spec vs install-body-check rc=$?"
## PREPARED-OUTPUTS.md step 7 (the repository copy; in place of cad/REGENERATE.md section 4)
CA=design/rev-c/apply/cad/cad-outputs-revC.tar.gz
sha256sum $CA                                   # 8a45a1ba2b3ead4d52e0803496c251fc6939ebc65b0b178cc42192a7613fe183
tar -tzf $CA | wc -l                            # 155
comm -23 <(find cad -type f ! -path 'cad/out/*' ! -path '*/__pycache__/*' ! -path '*/.pytest_cache/*' | LC_ALL=C sort) <( (sed 's/^[0-9a-f]\{64\}  //' design/rev-c/apply/cad/base.sha256; sed -n 's/^+++ b\/\([^\t]*\).*/\1/p' design/rev-c/apply/cad/cad.diff) | LC_ALL=C sort -u)   # prints nothing
tar -xzmf $CA                                   # exit 0
echo "tar rc=$?"   # extra:
sha256sum -c design/rev-c/apply/cad/logs/cad_generated.sha256 | grep -v ': OK$'         # prints nothing
sha256sum -c design/rev-c/apply/cad/logs/cad_generated.sha256 | grep -c ': OK$'         # 155
grep -m1 -o '32 pass, 1 findings (WARN), 0 fail' cad/CHECK_REPORT.md                     # 32 pass, 1 findings (WARN), 0 fail
date -u

######## block s08_drawings
#### LANDING step 8: drawings/REGENERATE.md sections 0 to 2
## section 0.1 (0.3, the base check, ran in step 0; 0.2 done by step 7)
sha256sum design/spec.json
export PATH=$PYENV:$PATH                      # "Py-cad" first on PATH
export NODE_PATH=/opt/node-tools/node_modules # LANDING.md step 8
export PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers
## section 1
patch -p1 --dry-run < design/rev-c/apply/drawings/drawings.diff | grep -c "^checking file drawings/"
patch -p1           < design/rev-c/apply/drawings/drawings.diff | grep -c "^patching file"
find drawings -name '*.rej' -o -name '*.orig'
grep -n '"revision"' drawings/layout.json
sha256sum drawings/layout.json drawings/risha_draw/s06_keel.py
## section 2
cd drawings
nice -n 19 python make_all.py > $L/draw_make.log 2>&1; echo "make_all rc=$?"; grep -E "gen_views|pdf|index.html|check.py" $L/draw_make.log
nice -n 19 python check.py -v > $L/draw_check.log 2>&1; echo "check rc=$?"; grep -E "overall width|check.py:" $L/draw_check.log | tail -2
cd ..
date -u

######## block s09_sim_apply
#### LANDING step 9: sim/REGENERATE.md sections 0 and 1 (the /tmp file of 0.3 put in the private folder)
## section 0.1 (0.2, the base check, ran in step 0)
sha256sum design/spec.json
## section 0.3
cp sim/results/edge_sweep.json $S/revc/stage3/edge_sweep_revB.json
sha256sum $S/revc/stage3/edge_sweep_revB.json      # 0027e16f4e483040affa8765dece3392322a97693d386ee19b28bd3ceaf4a998
## section 1
patch -p1 --dry-run < design/rev-c/apply/sim/sim.diff | grep -c "^checking file sim/"
patch -p1           < design/rev-c/apply/sim/sim.diff | grep -c "^patching file"
find sim -name '*.rej' -o -name '*.orig'
date -u

######## block s10_sim_results
#### LANDING step 10: the comparison (run because the private trees still exist; recorded, not needed to pass), then PREPARED-OUTPUTS.md step 10 (the repository copy, $SA)
R=$S/revc/close5-body/robot
A=$S/revc/close5-body/sim-outputs-revC-close5.tar.gz
diff -rq -x __pycache__ -x .pytest_cache -x MUJOCO_LOG.TXT -x results -x models -x media -x SIM_REPORT.md -x smoke_test_result.json sim $R/sim; echo "sim text tree rc=$?"
cmp design/spec.json $R/design/spec.json; echo "spec rc=$?"
sha256sum $A; cmp $A design/rev-c/apply/sim/sim-outputs-revC-close5.tar.gz; echo "extra: scratch archive equals the repository archive rc=$?"
## PREPARED-OUTPUTS.md step 10 block
SA=$PWD/design/rev-c/apply/sim/sim-outputs-revC-close5.tar.gz
comm -23 <(find sim -type f ! -path 'sim/results/*' ! -path 'sim/models/*' ! -path 'sim/media/*' ! -name SIM_REPORT.md ! -name smoke_test_result.json ! -name MUJOCO_LOG.TXT ! -path '*/__pycache__/*' ! -path '*/.pytest_cache/*' | LC_ALL=C sort) <( (sed 's/^[0-9a-f]\{64\}  //' design/rev-c/apply/sim/base.sha256; sed -n 's/^+++ b\/\([^\t]*\).*/\1/p' design/rev-c/apply/sim/sim.diff) | LC_ALL=C sort -u)   # prints nothing
sha256sum $SA                                   # 2807154223509a8f87d3d32ef74887e4543742b4c211869ff31a8552b7c9effc
rm -rf sim/results && mkdir sim/results
(cd sim && tar xzf $SA)                                                                           # exit 0
echo "tar rc=$?"   # extra:
(cd sim && sha256sum -c ../design/rev-c/apply/sim/logs/sim_generated.sha256 | grep -v ': OK$')    # prints nothing (97 files OK)
echo "sim outputs: $(cd sim && sha256sum -c ../design/rev-c/apply/sim/logs/sim_generated.sha256 2>/dev/null | grep -c ': OK$') of 97 OK"   # extra:
cp sim/SIM_REPORT.md $S/revc/stage3/SIM_REPORT.unpacked.md   # extra:
export PATH=$PYENV:$PATH                        # "Py-sim" first on PATH
export MUJOCO_GL=egl
cd sim
nice -n 19 python make_report.py | tail -1       # spec stamp: 0 of 52 results run with other spec values or unstamped
nice -n 19 python -m pytest -q -p no:cacheprovider tests | tail -1                                # 52 passed, 2 xfailed
grep -c "No explanation written yet" SIM_REPORT.md   # extra:
cd ..
cmp sim/SIM_REPORT.md $S/revc/stage3/SIM_REPORT.unpacked.md; echo "extra: SIM_REPORT rewritten byte-identical rc=$?"
rm -f $S/revc/stage3/SIM_REPORT.unpacked.md   # extra: scratch file
date -u

######## block s11_docs
#### LANDING step 11: docs/REGENERATE.md sections 1 to 3 (section 1's base check ran in step 0)
patch -p1 --dry-run < design/rev-c/apply/docs/docs.diff | grep -c "checking file"
patch -p1           < design/rev-c/apply/docs/docs.diff > /dev/null; echo "apply rc=$?"
# the guide's find walks the whole tree: persona/evals/heldout_r9 excluded (task rule 5)
find . -path ./persona/evals/heldout_r9 -prune -o \( -name '*.rej' -o -name '*.orig' \) -print
cd docs
python3 bom.py > $L/docs_bom.log 2>&1; echo "bom rc=$?"; head -1 $L/docs_bom.log; tail -1 $L/docs_bom.log
python3 bom.py --check > /dev/null; echo "bom --check rc=$?"
python3 gen_risks.py
python3 check_docs.py > $L/check_docs.log 2>&1; echo "check_docs rc=$?"; grep -E "^RESULT|^TOTAL|mismatches|^FAIL" $L/check_docs.log
nice -n 19 python3 -m pytest -q -p no:cacheprovider test_check_docs.py > $L/test_check_docs.log 2>&1; echo "pytest rc=$?"; tail -1 $L/test_check_docs.log
cd ..
date -u

######## block s12_final
#### LANDING step 12: the final checks
(cd design && python3 budgets.py | tail -1)
(cd design/rev-c && python3 tools/make_founder_page.py --check spec.json FOUNDER_DECISIONS.md | tail -3; echo "founder --check rc=${PIPESTATUS[0]}")
export PATH=$PYENV:$PATH
(cd drawings && nice -n 19 python check.py -v | grep "check.py:"; echo "drawings check rc=${PIPESTATUS[0]}")
(cd docs && python3 check_docs.py | grep "^RESULT")
tail -1 $W/run_all.log    # 12.5: the run_all.sh of step 6 (no mind package changed after it)
date -u

######## block s13_finish
#### LANDING step 13 = LANDING-MIND step 7
(cd design && python3 budgets.py | tail -1)
rm design/spec.revB.json design/MASTER_SPEC.revB.md design/budgets.revB.py protocol/limits.revB.json
ls design/*.revB.* protocol/*.revB.* 2>&1   # extra: gone
date -u

######## block s14_after
#### After step 13 (task item 5): leftovers, backups, spec hashes, what version control sees (heldout_r9 excluded everywhere)
find . -path ./persona/evals/heldout_r9 -prune -o \( -name '*.rej' -o -name '*.orig' \) -print | wc -l
ls design/spec.revB.json design/MASTER_SPEC.revB.md design/budgets.revB.py protocol/limits.revB.json 2>&1
sha256sum design/spec.json design/rev-c/spec.json
# every bundle fully applied: the reverse dry run succeeds (read-only)
for p in protocol firmware brain persona integration cad drawings sim docs; do patch -p1 -R --dry-run -s < design/rev-c/apply/$p/$p.diff > /dev/null 2>&1; echo "$p reverse dry run rc=$?"; done
patch -p1 -R --dry-run -s < design/rev-c/proposals-mind/poses_brain.diff > /dev/null 2>&1; echo "poses_brain reverse dry run rc=$?"
patch -p1 -R --dry-run -s < design/rev-c/proposals-mind/expressions.diff > /dev/null 2>&1; echo "expressions reverse dry run rc=$?"
patch -p1 -R --dry-run -s < design/rev-c/apply/brain/persona_STOP_DESIGN.diff > /dev/null 2>&1; echo "persona_STOP_DESIGN reverse dry run rc=$?"
(cd /home/user/Car && git status --short -- . ':!robot/persona/evals/heldout_r9' > $L/git_status_after.txt; wc -l < $L/git_status_after.txt; cut -c1-2 $L/git_status_after.txt | sort | uniq -c)
(cd /home/user/Car && git status --short --ignored -- . ':!robot/persona/evals/heldout_r9' | grep '^!!')
find . -path ./persona/evals/heldout_r9 -prune -o \( -name MUJOCO_LOG.TXT -o -name '*.log' -newer design/rev-c/landing/PROGRESS-landing.md -o -name CMakeCache.txt -o -name build -type d \) -print 2>/dev/null | grep -v '^./design/rev-c/landing' | head -30
date -u
