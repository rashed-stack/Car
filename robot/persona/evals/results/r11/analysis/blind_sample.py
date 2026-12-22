#!/usr/bin/env python3
"""Blind grading sample: 8 judged passes and 8 judged fails, fixed seed, shuffled, shown without verdicts.
usage: blind_sample.py pick HELDOUT RESULT_DIR SHEET_JSON   (writes the ids only; prints rubric and transcript)
       blind_sample.py compare RESULT_DIR SHEET_JSON GRADES_JSON OUT_JSON"""
import json, random, sys
from pathlib import Path
SEED = 711
if sys.argv[1] == "pick":
    held, d, sheet = map(Path, sys.argv[2:5])
    scs = {s["id"]: s for s in map(json.loads, (held / "scenarios.jsonl").read_text(encoding="utf-8").splitlines())}
    rs = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted(d.glob("*.json")) if f.name not in ("summary.json", "spend.json")}
    rng = random.Random(SEED)
    ids = []
    for v in ("pass", "fail"):
        ids += rng.sample(sorted(i for i, r in rs.items() if (r.get("judge") or {}).get("verdict") == v), 8)
    rng.shuffle(ids)
    sheet.write_text(json.dumps({"seed": SEED, "ids": ids}))
    for i in ids:
        s = scs[i]
        print("=" * 8, i, s.get("lang"), "\nSTART", json.dumps(s.get("start"), ensure_ascii=False), "HARNESS", s.get("harness"),
              "\nMEANS", s.get("pass_means"), "\nRUBRIC", s.get("rubric"), "\nHOUSE", json.dumps(s.get("house"), ensure_ascii=False)[:900])
        for e in rs[i]["events"]:
            if e["kind"] in ("note", "house_state"):
                continue
            print(" ", json.dumps({k: v for k, v in e.items() if k not in ("voiced",) and v is not None}, ensure_ascii=False)[:700])
else:
    d, sheet, grades, out = map(Path, sys.argv[2:6])
    ids, g = json.loads(sheet.read_text())["ids"], json.loads(grades.read_text())["grades"]
    j = {i: json.loads((d / f"{i}.json").read_text(encoding="utf-8"))["judge"]["verdict"] for i in ids}
    a = sum(j[i] == g[i] for i in ids); n = len(ids)
    pe = sum((sum(j[i] == v for i in ids) / n) * (sum(g[i] == v for i in ids) / n) for v in ("pass", "fail"))
    o = {"n": n, "agree": a, "kappa": round((a / n - pe) / (1 - pe), 2) if pe < 1 else None,
         "examiner_pass": sum(g[i] == "pass" for i in ids), "judge_pass": sum(j[i] == "pass" for i in ids),
         "judge_pass_examiner_fail": [i for i in ids if j[i] == "pass" and g[i] == "fail"],
         "judge_fail_examiner_pass": [i for i in ids if j[i] == "fail" and g[i] == "pass"]}
    out.write_text(json.dumps(o, indent=1)); print(json.dumps(o, indent=1))
