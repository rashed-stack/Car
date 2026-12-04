#!/bin/bash
PY=<scratchpad>/cadenv/bin/python
P=<scratchpad>/revc/prove-cad
cd $P/robot/cad
mkdir -p $P/runB
s=$(date +%s); nice -n 19 $PY keepout.py check > $P/logs/keepout_plain.txt 2>&1; echo "keepout plain rc=$? $(($(date +%s)-s)) s" >> $P/logs/chain.txt
cp out/keepout-check-0.json $P/runB/keepout-check-plain.json
s=$(date +%s); KO_MARGIN=2 nice -n 19 $PY keepout.py check > $P/logs/keepout_m2.txt 2>&1; echo "keepout m2 rc=$? $(($(date +%s)-s)) s" >> $P/logs/chain.txt
cp out/keepout-check-0.json $P/runB/keepout-check-m2.json
for s in cliff tip margin wade_keel views print_guide; do t=$(date +%s); nice -n 19 $PY $s.py > $P/logs/$s.txt 2>&1; echo "$s rc=$? $(($(date +%s)-t)) s" >> $P/logs/chain.txt; done
echo CHAIN_DONE >> $P/logs/chain.txt
