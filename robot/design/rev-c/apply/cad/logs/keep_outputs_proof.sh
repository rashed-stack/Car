#!/bin/bash
# KEEP-OUTPUTS PROOF: LANDING.md steps 0 (cad, drawings, sim, design lines), 1 and 7 to 10 on a fresh copy of the official
# tree (tar, no caches, no persona/evals/heldout_r9), with the fallback of design/rev-c/apply/PREPARED-OUTPUTS.md in place
# of the scratch paths. IB, R and A (the guide's scratch variables) point to paths that do not exist, so nothing can read
# them. Commands copied from the guides; only the /tmp file of sim/REGENERATE.md section 0 item 3 is put in the private
# folder. "# extra:" lines only observe. Nothing runs on hardware; no paid model.
S=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad
K=$S/revc/keep-outputs
PYENV=$S/cadenv/bin
set -v
date -u; uptime; df -h $S | tail -1
cd $K/tree/robot
## the guide's scratch variables, pointed at paths that do not exist
IB=$K/does-not-exist/install-body/robot
R=$K/does-not-exist/close5-body/robot
A=$K/does-not-exist/close5-body/sim-outputs-revC-close5.tar.gz
ls -d $IB $R $A; echo "extra: ls rc=$? (2 = none of the three exists)"
sha256sum design/rev-c/spec.json design/rev-c/apply/*/*.diff design/rev-c/apply/cad/cad-outputs-revC.tar.gz design/rev-c/apply/sim/sim-outputs-revC-close5.tar.gz
#### LANDING step 0 (the lines of the bundles these steps use)
sha256sum -c design/rev-c/apply/design/base.sha256 2>/dev/null | grep -v ': OK$' | grep -v 'FAILED open or read'
sha256sum -c design/rev-c/apply/cad/base.sha256 | grep -v ': OK$'
sha256sum -c design/rev-c/apply/drawings/base.sha256 | grep -v ': OK$'
sha256sum -c design/rev-c/apply/sim/base.sha256 2>/dev/null | grep -v ': OK$'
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
date -u
#### LANDING step 7: cad/REGENERATE.md sections 0 and 1, then the fallback of PREPARED-OUTPUTS.md (in place of the comparison block and section 4)
sha256sum design/spec.json
patch -p1 --dry-run < design/rev-c/apply/cad/cad.diff | grep -c "^checking file cad/"
patch -p1           < design/rev-c/apply/cad/cad.diff | grep -c "^patching file"
find cad -name '*.rej' -o -name '*.orig'
sha256sum cad/params.json cad/check.py cad/render.py
## PREPARED-OUTPUTS.md, step 7 fallback
CA=design/rev-c/apply/cad/cad-outputs-revC.tar.gz
sha256sum $CA
tar -tzf $CA | wc -l
comm -23 <(find cad -type f ! -path 'cad/out/*' ! -path '*/__pycache__/*' ! -path '*/.pytest_cache/*' | LC_ALL=C sort) <( (sed 's/^[0-9a-f]\{64\}  //' design/rev-c/apply/cad/base.sha256; sed -n 's/^+++ b\/\([^\t]*\).*/\1/p' design/rev-c/apply/cad/cad.diff) | LC_ALL=C sort -u)
tar -xzmf $CA
echo "extra: tar rc=$?"
sha256sum -c design/rev-c/apply/cad/logs/cad_generated.sha256 | grep -v ': OK$'
sha256sum -c design/rev-c/apply/cad/logs/cad_generated.sha256 | grep -c ': OK$'
grep -m1 -o '32 pass, 1 findings (WARN), 0 fail' cad/CHECK_REPORT.md
grep -m3 -E "PASS|WARN|FAIL" cad/CHECK_REPORT.md   # extra:
## extra: the extra-files check catches a planted file (then removed)
echo x > cad/planted_extra.py
comm -23 <(find cad -type f ! -path 'cad/out/*' ! -path '*/__pycache__/*' ! -path '*/.pytest_cache/*' | LC_ALL=C sort) <( (sed 's/^[0-9a-f]\{64\}  //' design/rev-c/apply/cad/base.sha256; sed -n 's/^+++ b\/\([^\t]*\).*/\1/p' design/rev-c/apply/cad/cad.diff) | LC_ALL=C sort -u)
rm cad/planted_extra.py
date -u
#### LANDING step 8: drawings/REGENERATE.md sections 0 to 2
export PATH=$PYENV:$PATH
export NODE_PATH=/opt/node-tools/node_modules
ls -la --time-style=full-iso drawings/views/partviews.json.gz cad/out/parts.json   # extra: parts.json must be newer
patch -p1 --dry-run < design/rev-c/apply/drawings/drawings.diff | grep -c "^checking file drawings/"
patch -p1           < design/rev-c/apply/drawings/drawings.diff | grep -c "^patching file"
grep -n '"revision"' drawings/layout.json
sha256sum drawings/layout.json drawings/risha_draw/s06_keel.py
cd drawings
nice -n 19 python make_all.py > $K/logs/proof_draw_make.log 2>&1; echo "make_all rc=$?"; grep -E "gen_views|pdf|index.html|check.py" $K/logs/proof_draw_make.log
nice -n 19 python check.py -v > $K/logs/proof_draw_check.log 2>&1; echo "check rc=$?"; grep -E "overall width|check.py:" $K/logs/proof_draw_check.log | tail -2
cd ..
date -u
#### LANDING steps 9 and 10: sim/REGENERATE.md sections 0 and 1, then the fallback of PREPARED-OUTPUTS.md (in place of the R and A lines and the comparison)
sha256sum design/spec.json
cp sim/results/edge_sweep.json $K/edge_sweep_revB.json
sha256sum $K/edge_sweep_revB.json
patch -p1 --dry-run < design/rev-c/apply/sim/sim.diff | grep -c "^checking file sim/"
patch -p1           < design/rev-c/apply/sim/sim.diff | grep -c "^patching file"
find sim -name '*.rej' -o -name '*.orig'
## PREPARED-OUTPUTS.md, step 10 fallback
SA=$PWD/design/rev-c/apply/sim/sim-outputs-revC-close5.tar.gz
comm -23 <(find sim -type f ! -path 'sim/results/*' ! -path 'sim/models/*' ! -path 'sim/media/*' ! -name SIM_REPORT.md ! -name smoke_test_result.json ! -name MUJOCO_LOG.TXT ! -path '*/__pycache__/*' ! -path '*/.pytest_cache/*' | LC_ALL=C sort) <( (sed 's/^[0-9a-f]\{64\}  //' design/rev-c/apply/sim/base.sha256; sed -n 's/^+++ b\/\([^\t]*\).*/\1/p' design/rev-c/apply/sim/sim.diff) | LC_ALL=C sort -u)
sha256sum $SA
rm -rf sim/results && mkdir sim/results
(cd sim && tar xzf $SA)
echo "extra: tar rc=$?"
(cd sim && sha256sum -c ../design/rev-c/apply/sim/logs/sim_generated.sha256 | grep -v ': OK$')
(cd sim && sha256sum -c ../design/rev-c/apply/sim/logs/sim_generated.sha256 | grep -c ': OK$')
export MUJOCO_GL=egl
cp sim/SIM_REPORT.md $K/SIM_REPORT.unpacked.md   # extra:
cd sim
nice -n 19 python make_report.py | tail -1
nice -n 19 python -m pytest -q -p no:cacheprovider tests | tail -1
grep -c "No explanation written yet" SIM_REPORT.md
cd ..
cmp sim/SIM_REPORT.md $K/SIM_REPORT.unpacked.md; echo "extra: SIM_REPORT rewritten byte-identical rc=$?"
sha256sum sim/SIM_REPORT.md   # extra: 214767d5... in sim_generated.sha256
rm -f sim/run_all.log sim/MUJOCO_LOG.TXT $K/SIM_REPORT.unpacked.md
## extra: nothing above read the scratch trees of the shortcuts
ls -d $IB $R $A 2>&1 | head -3
date -u; uptime
echo PROOF_DONE

#### PART 2 (run after part 1): scripts/keep_outputs_record.sh
# RECORD (run after the proof, read-only on the other lanes' trees): while the private trees still exist, run the guide's own
# comparisons of steps 7 and 10 against the landed fresh copy above, and compare the landed outputs with those trees. This is
# the tie between the archives and the code they were made from that a landing without the private trees can no longer check.
S=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad
K=$S/revc/keep-outputs
set -v
date -u
cd $K/tree/robot
IB=$S/revc/install-body/robot
diff -rq -x __pycache__ -x .pytest_cache -x out -x CHECK_REPORT.md -x PRINT_GUIDE.md cad $IB/cad; echo "cad text tree vs install-body rc=$?"
diff -rq -x __pycache__ -x .pytest_cache -x out -x CHECK_REPORT.md -x PRINT_GUIDE.md cad $S/revc/install-body-check/robot/cad; echo "cad text tree vs install-body-check rc=$?"
cmp design/spec.json $IB/design/spec.json; echo "spec vs install-body rc=$?"
diff -rq -x _tmp cad/out $IB/cad/out; echo "cad/out vs install-body (without _tmp) rc=$?"
R=$S/revc/close5-body/robot
diff -rq -x __pycache__ -x .pytest_cache -x MUJOCO_LOG.TXT -x results -x models -x media -x SIM_REPORT.md -x smoke_test_result.json sim $R/sim; echo "sim text tree vs close5-body rc=$?"
cmp design/spec.json $R/design/spec.json; echo "spec vs close5-body rc=$?"
diff -rq -x __pycache__ -x .pytest_cache -x MUJOCO_LOG.TXT sim $R/sim; echo "whole sim/ (outputs included) vs close5-body rc=$?"
cmp $K/tree/robot/design/rev-c/apply/sim/sim-outputs-revC-close5.tar.gz $S/revc/close5-body/sim-outputs-revC-close5.tar.gz; echo "sim archive vs scratch original rc=$?"
date -u
echo RECORD_DONE
