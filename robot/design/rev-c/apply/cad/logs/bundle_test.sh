#!/bin/bash
# Apply test: fresh copy of the base, design step applied (design.diff, which reproduces steps 0-1 byte for byte), then cad.diff and drawings.diff.
B=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-body; A=/home/user/Car/robot/design/rev-c/apply
T=$B/bundle-test; rm -rf $T; mkdir -p $T; cd $T
tar -C $B/base -cf - robot | tar -xf -
cd $T/robot
patch -p2 < $A/design/design.diff > /dev/null; echo "design.diff apply rc=$?"
for p in cad drawings; do
  patch -p1 --dry-run < $A/$p/$p.diff | sed 's/^/  /'; echo "$p.diff dry-run rc=${PIPESTATUS[0]}"
  patch -p1 < $A/$p/$p.diff > /dev/null; echo "$p.diff apply rc=$?"
done
find . -name '*.orig' -o -name '*.rej' | sed 's/^/LEFTOVER /'
# compare every text file of cad/ and drawings/ (generated outputs and caches left out, as in the diff)
X="-x __pycache__ -x _tmp -x out -x CHECK_REPORT.md -x PRINT_GUIDE.md -x svg -x png -x views -x risha-drawing-set.pdf -x index.html -x sheets.json -x check-report.json"
for p in cad drawings; do
  diff -r $X $T/robot/$p $B/robot/$p > $T/$p.cmp; echo "$p tree vs working tree: diff rc=$? ($(wc -l < $T/$p.cmp) lines differ)"
  n=$(cd $B/robot && find $p -type f -not -path '*/__pycache__/*' -not -path '*/out/*' -not -path '*/svg/*' -not -path '*/png/*' -not -path '*/views/*' | grep -v -e CHECK_REPORT.md -e PRINT_GUIDE.md -e risha-drawing-set.pdf -e index.html -e sheets.json -e check-report.json | wc -l)
  echo "  $p: $n text files compared"
done
