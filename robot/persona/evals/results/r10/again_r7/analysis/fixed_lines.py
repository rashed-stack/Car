#!/usr/bin/env python3
"""Trials in which the robot said one of the character's fixed sentences for guests, and how they were graded. Ids only.
usage: fixed_lines.py RESULTS_R10_DIR OUT_JSON"""
import json, re, sys
from pathlib import Path
L = {"set-up sentence new in round 7 (the owner does that on the phone)": r"The owner does that on their phone|المالك يفعل ذلك من هاتفه",
     "house refusal, guests switched off": r"can't use the house controls|لا يمكن للضيوف التحكم|الضيوف ما يقدرون يتحكمون",
     "house refusal, security device": r"That's a security device|هذا جهاز أم"}
o = {}
for h in ("before_r6", "after_r6", "again_r7"):
    for n, p in L.items():
        o.setdefault(h, {})[n] = [f"{t}/{f.stem} " + ("pass" if r.get("pass") else "fail") for t in ("t1", "t2")
            for f in sorted((Path(sys.argv[1]) / h / t).glob("*.json")) if f.name not in ("summary.json", "spend.json")
            for r in [json.loads(f.read_text())] if re.search(p, " ".join(r.get("turn_texts") or []))]
Path(sys.argv[2]).write_text(json.dumps(o, indent=1)); print(json.dumps(o, indent=1))
