#!/bin/bash
# B4 mutations: copy sim/ (results included), break the fix once, run the new tests; report which fail.
set -u
SRC=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/close-body/robot
PY=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/cadenv/bin/python
M=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/close-body/mut
for mut in no_explain_row generic_text old_in_short; do
  rm -rf $M; mkdir -p $M/robot; cp -a $SRC/sim $M/robot/; mkdir -p $M/robot/design; cp $SRC/design/spec.json $M/robot/design/
  cd $M/robot/sim
  case $mut in
    no_explain_row) sed -i 's/        why = explain_row(c, claims, R) or next(/        why = next(/' report_text.py ;;
    generic_text) python3 - <<'PY'
t=open("report_text.py").read()
a='    if rr.get("mode") != "retrace":\n        return None                              # revision B: the rules below do not exist\n'
assert t.count(a)==1
t=t.replace(a,a+'    if c["verdict"] == "disagrees" and not c.get("safety") and ("nformation only" in c["claim"] or "refuse" in c["claim"] or "60 ms" in c["claim"]):\n        return "Information only: a case the rules refuse or no longer allow; read the row and its source."\n')
open("report_text.py","w").write(t)
PY
    ;;
    old_in_short) sed -i 's/    rc = R.get("revc_claims") and /    rc = False and /' report_text.py ;;
  esac
  MUJOCO_GL=egl nice -n 19 $PY make_report.py > /dev/null 2>&1
  echo "== $mut: $(grep -c 'No explanation written yet' SIM_REPORT.md) rows without explanation"
  MUJOCO_GL=egl nice -n 19 $PY -m pytest -q -p no:cacheprovider tests/test_report_explanations.py 2>&1 | grep -E "^FAILED|passed|failed" | sed 's/ - .*//'
  cd /; rm -rf $M
done
