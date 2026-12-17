#!/bin/bash
# Close5-body lane: APPLY steps 0 and 1 exactly as design/REGENERATE.md writes them, in the robot/ folder given
cd "$1" || exit 2
echo "== step 0"
cp design/spec.json      design/spec.revB.json
cp design/MASTER_SPEC.md design/MASTER_SPEC.revB.md
cp design/budgets.py     design/budgets.revB.py
cp protocol/limits.json  protocol/limits.revB.json
ls design/spec.revA.json; echo "ls rc=$?"
echo "== step 1"
cd design/rev-c
python3 - <<'PY'
import json
s = json.load(open("spec.json"))
s["revision"] = "C"
json.dump(s, open("spec.json", "w"), indent=2, ensure_ascii=False); open("spec.json", "a").write("\n")
PY
python3 tools/merge_master.py spec.json MASTER_SPEC.md --report merge/merge_master.log; echo "merge rc=$?"
cd ../..
grep -n "not yet adopted\|candidate, not adopted\|revision C candidate" design/rev-c/MASTER_SPEC.md; echo "grep rc=$?"
cp design/rev-c/spec.json       design/spec.json
cp design/rev-c/MASTER_SPEC.md  design/MASTER_SPEC.md
cp design/rev-c/budgets.py      design/budgets.py
cd design && python3 budgets.py --save > "$2"; echo "budgets rc=$?"; cd ..
tail -1 "$2"; for s in PASS WARN FAIL; do echo "$s $(grep -c "^  \[$s\]" "$2")"; done
sha256sum design/spec.json design/rev-c/spec.json design/MASTER_SPEC.md design/rev-c/MASTER_SPEC.md design/budgets.py design/rev-c/budgets.py design/budgets-report.txt design/rev-c/budgets-report.txt
wc -c design/budgets.py design/budgets-report.txt
cmp design/budgets-report.txt design/rev-c/budgets-report.txt && echo "design/ and rev-c/ budgets reports equal"
