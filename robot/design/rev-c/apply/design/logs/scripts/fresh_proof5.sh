#!/bin/bash
# Close5-body lane: prove the re-made design and sim bundles (and the cad copy command of cad/REGENERATE.md section 4)
# on a fresh copy of the base. No model rebuild, no sweep.
set -u
C=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/close5-body
PY=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/cadenv/bin/python
IB=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-body/robot
OA=/home/user/Car/robot/design/rev-c/apply
SA=$C/stage/apply
P=/home/user/Car/robot/design/rev-c/proposals-mind
F=$C/fresh
date -u
rm -rf $F; mkdir -p $F; tar -C $C/base -cf - robot | tar -C $F -xf -
cd $F/robot
# the two rev-c files as they will be in the repository after this lane
cp $C/inst/robot/design/rev-c/budgets.py $C/inst/robot/design/rev-c/budgets-report.txt design/rev-c/
sha256sum design/rev-c/budgets.py design/rev-c/budgets-report.txt
echo "== design base check (lines not OK; staged base.sha256)"; sha256sum -c $SA/design/base.sha256 2>/dev/null | grep -v ': OK$'
# the apply/ folder as it will be in the repository: official bundles, with this lane's staged design, sim and cad text
rm -rf design/rev-c/apply; mkdir -p design/rev-c/apply; tar -C $OA -cf - . | tar -C design/rev-c/apply -xf -
rm -rf design/rev-c/apply/design design/rev-c/apply/sim; cp -a $SA/design $SA/sim design/rev-c/apply/
cp $C/stage/cad_REGENERATE.md design/rev-c/apply/cad/REGENERATE.md
echo "== steps 0 and 1 (design/REGENERATE.md)"
bash $C/scripts/steps01.sh $F/robot $C/logs/fresh5_budgets.log
cmp design/rev-c/merge/merge_master.log $C/base/robot/design/rev-c/merge/merge_master.log && echo "merge log unchanged"
echo "== founder page check on a copy of the candidate (unlabelled)"
rm -rf $C/fp; mkdir -p $C/fp; cp -a $C/base/robot/design/rev-c $C/fp/rev-c
cp $C/inst/robot/design/rev-c/budgets.py $C/fp/rev-c/
(cd $C/fp/rev-c && sha256sum spec.json && python3 tools/make_founder_page.py --check spec.json FOUNDER_DECISIONS.md | tail -2; echo "founder --check rc=${PIPESTATUS[0]}")
rm -rf $C/fp
echo "== cad.diff (official) and the copy command of cad/REGENERATE.md section 4"
patch -p1 --dry-run -s < $OA/cad/cad.diff; echo "dry rc=$?"; patch -p1 -s < $OA/cad/cad.diff; echo "apply rc=$?"
X="-x __pycache__ -x .pytest_cache -x out -x CHECK_REPORT.md -x PRINT_GUIDE.md"
diff -rq $X cad $IB/cad > /dev/null; echo "cad inputs equal to install-body's installed tree: diff rc=$?"
# --- the commands as written in cad/REGENERATE.md section 4 (from robot/) ---
sed 's/^[0-9a-f]\{64\}  //' design/rev-c/apply/cad/logs/cad_generated.sha256 > /tmp/cad_files.txt
wc -l < /tmp/cad_files.txt
tar -C "$IB" -cf - -T /tmp/cad_files.txt | tar -xf -; echo "tar rc=${PIPESTATUS[0]} ${PIPESTATUS[1]}"
sha256sum -c design/rev-c/apply/cad/logs/cad_generated.sha256 | grep -v ': OK$'; echo "(lines above are the not-OK ones; grep rc=$? means none when 1)"
echo "OK lines: $(sha256sum -c design/rev-c/apply/cad/logs/cad_generated.sha256 2>/dev/null | grep -c ': OK$')"
rm /tmp/cad_files.txt
echo "== drawings.diff (official); outputs copied from install-body (no rebuild)"
patch -p1 --dry-run -s < $OA/drawings/drawings.diff; echo "dry rc=$?"; patch -p1 -s < $OA/drawings/drawings.diff; echo "apply rc=$?"
tar -C $IB -cf - drawings | tar -xf -
diff -rq -x __pycache__ -x .pytest_cache drawings $IB/drawings; echo "drawings equal to install-body's: rc=$?"
echo "== sim.diff (staged)"; patch -p1 --dry-run -s < design/rev-c/apply/sim/sim.diff; echo "dry rc=$?"
patch -p1 < design/rev-c/apply/sim/sim.diff | grep -c "^patching file"; echo "apply rc=${PIPESTATUS[0]}"
diff -rq -x __pycache__ -x .pytest_cache -x MUJOCO_LOG.TXT -x results -x models -x media -x SIM_REPORT.md -x smoke_test_result.json sim $C/robot/sim; echo "sim text tree vs private copy rc=$?"
cmp design/spec.json $C/robot/design/spec.json && echo "spec equal to the private copy's (results stamped with it)"
rm -rf sim/results; (cd sim && tar xzf $C/sim-outputs-revC-close5.tar.gz && echo "outputs: $(sha256sum -c ../design/rev-c/apply/sim/logs/sim_generated.sha256 2>/dev/null | grep -c ': OK$') of 97 OK")
(cd sim && export MUJOCO_GL=egl && cp SIM_REPORT.md $C/fresh5_sim_report_unpacked.md && nice -n 19 $PY make_report.py 2>&1 | tail -4; cmp SIM_REPORT.md $C/fresh5_sim_report_unpacked.md && echo "SIM_REPORT rewritten byte-identical"; sha256sum SIM_REPORT.md; grep -c "No explanation written yet" SIM_REPORT.md; nice -n 19 $PY -m pytest -q -p no:cacheprovider tests 2>&1 | tail -1; rm -f MUJOCO_LOG.TXT)
rm -f $C/fresh5_sim_report_unpacked.md
echo "== docs.diff (official) and mind bundles, then check_docs (to show which STATUS lines this lane makes stale)"
patch -p1 -s < $OA/docs/docs.diff; echo "docs apply rc=$?"
for f in $OA/protocol/protocol.diff $OA/firmware/firmware.diff $P/poses_brain.diff $P/expressions.diff $OA/brain/brain.diff $OA/brain/persona_STOP_DESIGN.diff; do patch -p1 -s < $f; echo "$(basename $f) apply rc=$?"; done
echo "rej/orig: $(find . -name '*.rej' -o -name '*.orig' | wc -l)"
(cd docs && python3 bom.py > /dev/null; python3 gen_risks.py > /dev/null)
(cd protocol && for g in gen_limits.py gen_messages.py gen_vectors.py; do python3 $g > /dev/null; echo "$g rc=$?"; done)
(cd docs && python3 check_docs.py > $C/logs/fresh5_check_docs.log 2>&1; echo "check_docs rc=$?"; grep -E "^RESULT|^TOTAL|mismatches" $C/logs/fresh5_check_docs.log; grep "^FAIL" $C/logs/fresh5_check_docs.log)
echo "== step 12"; (cd design && python3 budgets.py | tail -1; echo "rc=${PIPESTATUS[0]}")
cd $C; rm -rf $F
date -u; echo FRESH5_PROOF_DONE
