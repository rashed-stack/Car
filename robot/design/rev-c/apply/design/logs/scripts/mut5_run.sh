#!/bin/bash
# Close5-body lane: run the checker's 70 plants and the lane's 88 plants against each mutant of budgets.py
cd /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/close5-body
for m in M1_old M2_noB102 M3_noB103 M4_nostale M5_noindexclass M6_fixedscopes; do
  nice -n 19 python3 scripts/plant_checker70.py g/design/rev-c g/design/rev-c/mut_$m.py > logs/mut5_${m}_checker70.log 2>&1
  nice -n 19 python3 scripts/plant5.py g/design/rev-c g/design/rev-c/mut_$m.py > logs/mut5_${m}_plant5.log 2>&1
  echo "$m done $(date -u +%H:%M:%S)"
done
sha256sum g/design/rev-c/spec.json
echo MUT5_DONE
