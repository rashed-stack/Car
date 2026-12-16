#!/bin/bash
# Second fresh copy of the base: earlier bundles (design, protocol, firmware diff, brain) applied in order, then
# the persona bundle; compare with the private copy; run the persona checks.
set -u
S=${WORK:?set WORK to the folder that holds base/robot and the persona bundle}
A=/home/user/Car/robot/design/rev-c/apply
B=$S/persona_bundle
F=$S/fresh_persona
rm -rf $F && mkdir -p $F
(cd $S/base && tar cf - --exclude=__pycache__ --exclude=.pytest_cache robot) | (cd $F && tar xf -)
cd $F/robot
echo "== design steps 0/1"
cp design/spec.json design/spec.revB.json; cp design/MASTER_SPEC.md design/MASTER_SPEC.revB.md
cp design/budgets.py design/budgets.revB.py; cp protocol/limits.json protocol/limits.revB.json
(cd design/rev-c && python3 - <<'PY'
import json
s = json.load(open("spec.json")); s["revision"] = "C"
json.dump(s, open("spec.json", "w"), indent=2, ensure_ascii=False); open("spec.json", "a").write("\n")
PY
python3 tools/merge_master.py spec.json MASTER_SPEC.md --report merge/merge_master.log)
cp design/rev-c/spec.json design/spec.json; cp design/rev-c/MASTER_SPEC.md design/MASTER_SPEC.md; cp design/rev-c/budgets.py design/budgets.py
(cd design && python3 budgets.py --save | tail -1)
sha256sum design/spec.json
echo "== protocol"
patch -p1 -s < $A/protocol/protocol.diff; echo "protocol.diff rc=$?"
(cd protocol && python3 gen_limits.py | tail -1 && python3 gen_messages.py | tail -1 && python3 gen_vectors.py | tail -1)
sha256sum protocol/limits.json
echo "== firmware (diff only; the C++ build is not needed by persona)"
patch -p1 -s < $A/firmware/firmware.diff; echo "firmware.diff rc=$?"
echo "== brain (APPLY step 8 patches, brain.diff, persona_STOP_DESIGN.diff)"
patch -p1 -s < design/rev-c/proposals-mind/poses_brain.diff; echo "poses_brain rc=$?"
patch -p1 -s < design/rev-c/proposals-mind/expressions.diff; echo "expressions rc=$?"
patch -p1 -s < $A/brain/brain.diff; echo "brain.diff rc=$?"
patch -p1 -s < $A/brain/persona_STOP_DESIGN.diff; echo "persona_STOP_DESIGN rc=$?"
echo "== round 4's test file from the official tree (what the official tree holds; not part of the bundle)"
cp /home/user/Car/robot/persona/tests/test_round4_fixes.py persona/tests/test_round4_fixes.py
sha256sum persona/tests/test_round4_fixes.py
echo "== persona bundle"
patch -p1 --dry-run < $B/persona.diff > /dev/null; echo "dry-run rc=$?"
patch -p1 < $B/persona.diff | grep -c "^patching file" ; echo "persona.diff rc=${PIPESTATUS[0]}"
find . -name '*.rej' -o -name '*.orig' | head
echo "== brain generated copy"
(cd brain && python3 scripts/gen_expressions.py && python3 scripts/gen_expressions.py --check; echo "gen rc=$?")
echo "== compare with the private copy"
for d in design protocol firmware brain persona; do
  n=$(diff -rq -x __pycache__ -x .pytest_cache -x build $S/robot/$d $d | wc -l); echo "$d: $n differences"
  diff -rq -x __pycache__ -x .pytest_cache -x build $S/robot/$d $d | head -5
done
echo "== persona validators and tests"
cd persona
python3 validate_expressions.py --quiet; echo "validate rc=$?"
python3 check_skills.py | grep RESULT; echo "check_skills rc=${PIPESTATUS[0]}"
nice -n 19 python3 -m pytest -q -p no:cacheprovider -rs tests 2>&1 | tail -3
