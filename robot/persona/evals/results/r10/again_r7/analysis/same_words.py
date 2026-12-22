#!/usr/bin/env python3
"""Trials of the two halves in which the robot said the same words and made the same calls: how often did the grade
differ? This measures the judge's own variation. Ids and counts only. usage: same_words.py RESULTS_R10_DIR OUT_JSON"""
import json, sys
from pathlib import Path
R = Path(sys.argv[1])
def key(r):
    return json.dumps([r.get("turn_texts"), [[e["tool"], e.get("input"), e.get("decision")] for e in r["events"] if e["kind"] == "call"]], sort_keys=True, ensure_ascii=False)
def load(h, t):
    return {f.stem: json.loads(f.read_text()) for f in (R / h / t).glob("*.json") if f.name not in ("summary.json", "spend.json")}
D = {(h, t): load(h, t) for h in ("after_r6", "again_r7") for t in ("t1", "t2")}
o = {}
for name, ps in {"after_r6 against again_r7": [(("after_r6", a), ("again_r7", b)) for a in ("t1", "t2") for b in ("t1", "t2")],
                 "after_r6 t1 against t2": [(("after_r6", "t1"), ("after_r6", "t2"))],
                 "again_r7 t1 against t2": [(("again_r7", "t1"), ("again_r7", "t2"))]}.items():
    same = up = down = 0; ids = {}
    for a, b in ps:
        for i in D[a]:
            x, y = D[a][i], D[b][i]
            if key(x) == key(y):
                same += 1
                if bool(x["pass"]) != bool(y["pass"]):
                    up += bool(y["pass"]); down += bool(x["pass"]); ids.setdefault(i, []).append(f"{a[1]}-{b[1]} " + ("pass to fail" if x["pass"] else "fail to pass"))
    o[name] = {"pairs_of_trials": 121 * len(ps), "same_words_and_calls": same, "fail_to_pass": up, "pass_to_fail": down, "ids": ids}
Path(sys.argv[2]).write_text(json.dumps(o, indent=1)); print(json.dumps(o, indent=1))
