#!/bin/bash
# Makes cad.diff, drawings.diff and base.sha256 for the two apply bundles.
B=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-body
A=/home/user/Car/robot/design/rev-c/apply
W=$B/bundle-work; rm -rf $W; mkdir -p $W; cd $W
ln -s $B/base/robot a; ln -s $B/robot b
mkdir -p $A/cad/logs $A/drawings/logs
diff -ruN -x __pycache__ -x _tmp -x out -x CHECK_REPORT.md -x PRINT_GUIDE.md a/cad b/cad > $W/cad.diff; echo "cad diff rc=$?"
diff -ruN -x __pycache__ -x svg -x png -x views -x risha-drawing-set.pdf -x index.html -x sheets.json -x check-report.json a/drawings b/drawings > $W/drawings.diff; echo "drawings diff rc=$?"
cp $W/cad.diff $A/cad/cad.diff; cp $W/drawings.diff $A/drawings/drawings.diff
(cd $B/base/robot && find cad -type f -not -path "*/__pycache__/*" | LC_ALL=C sort | xargs sha256sum) > $A/cad/base.sha256
(cd $B/base/robot && find drawings -type f -not -path "*/__pycache__/*" | LC_ALL=C sort | xargs sha256sum) > $A/drawings/base.sha256
grep -c "^+++ " $A/cad/cad.diff $A/drawings/drawings.diff
wc -l $A/cad/base.sha256 $A/drawings/base.sha256; ls -l $A/cad $A/drawings
