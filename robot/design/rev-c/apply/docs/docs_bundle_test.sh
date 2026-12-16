#!/bin/sh
# Fresh copy of the base, earlier revision C bundles applied, then docs.diff (dry run, apply), then the docs checks
S=${S:?set S to the private work area (base/robot, robot/docs, docs-full/robot)}
A=/home/user/Car/robot/design/rev-c/apply
P=/home/user/Car/robot/design/rev-c/proposals-mind
T=$S/docs-bundle-test
rm -rf $T && mkdir -p $T && (cd $S/base && tar cf - robot) | (cd $T && tar xf -)
cd $T/robot || exit 9
echo "== base.sha256"; sha256sum -c --quiet $A/docs/base.sha256; echo "rc=$?"
run() { lvl=$1; f=$2; echo "== $f"; patch $lvl --dry-run -s < $f; echo "dry rc=$?"; patch $lvl -s < $f; echo "apply rc=$?"; }
run -p2 $A/design/design.diff
run -p1 $A/cad/cad.diff
run -p1 $A/drawings/drawings.diff
run -p1 $A/sim/sim.diff
run -p1 $A/protocol/protocol.diff
run -p1 $A/firmware/firmware.diff
echo "== poses_brain"; patch -p1 -s < $P/poses_brain.diff; echo "rc=$?"
echo "== expressions"; patch -p1 -s < $P/expressions.diff; echo "rc=$?"
run -p1 $A/brain/brain.diff
run -p1 $A/brain/persona_STOP_DESIGN.diff
echo "== docs.diff"; patch -p1 --dry-run < $A/docs/docs.diff > $T/dry.out; echo "dry rc=$?"; echo "checking file lines: $(grep -c "checking file" $T/dry.out)"
patch -p1 < $A/docs/docs.diff > /dev/null; echo "apply rc=$?"
echo "rej/orig: $(find . -name '*.rej' -o -name '*.orig' | wc -l)"
echo "== docs identical to the private copy:"; diff -rq -x __pycache__ -x .pytest_cache docs $S/robot/docs; echo "rc=$?"
# generated outputs the checker reads (not carried by the text diffs): copied from the full revision C tree
F=$S/docs-full/robot
mkdir -p cad/out && cp $F/cad/out/*.json cad/out/ && cp $F/cad/CHECK_REPORT.md $F/cad/PRINT_GUIDE.md cad/
cp $F/drawings/check-report.json drawings/ 2>/dev/null
rm -rf sim/results && cp -a $F/sim/results sim/results && cp $F/sim/SIM_REPORT.md sim/
for f in limits.json messages.json MESSAGES.md; do [ -e $F/protocol/$f ] && cp $F/protocol/$f protocol/; done
echo "== check_docs"; (cd docs && python3 check_docs.py | tail -6); echo "rc=$?"
echo "== bom.py --check"; (cd docs && python3 bom.py --check | tail -1)
echo "== pytest"; (cd docs && python3 -m pytest -q -p no:cacheprovider test_check_docs.py | tail -1)
