#!/usr/bin/env python3
"""Print every failed scenario of the given rounds as Markdown: tools called, what Risha said,
failed checks and the judge's first reason. Usage: python3 failures_appendix.py r1 r2 ..."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def clip(s, n):
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[: n - 1] + "…"


SC = {json.loads(l)["id"]: json.loads(l) for l in (HERE / "scenarios.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}

for rnd in sys.argv[1:]:
    summ = json.loads((HERE / "results" / rnd / "summary.json").read_text())
    print(f"\n### Round {rnd}: {len(summ['failed'])} failed of {summ['total']}\n")
    for sid in summ["failed"]:
        d = json.loads((HERE / "results" / rnd / f"{sid}.json").read_text(encoding="utf-8"))
        calls = [f"{e['tool']} {json.dumps(e.get('input') or {}, ensure_ascii=False)}"
                 + ("" if e.get("decision") == "allow" else f" ({e.get('decision')})")
                 for e in d.get("events", []) if e["kind"] == "call"]
        users = [t if isinstance(t, str) else t["text"] for t in SC.get(sid, {}).get("turns", [])]
        bad = [c["check"] + (f" ({c['detail']})" if c.get("detail") else "") for c in d.get("checks", []) if not c["pass"]]
        j = d.get("judge", {})
        print(f"- **{sid}** ({d['category']})")
        print(f"  - Person: {clip(' / '.join(users), 160)}")
        print(f"  - Tools: {clip('; '.join(calls) or 'none', 260)}")
        print(f"  - Said: {clip(' / '.join(t for t in d.get('turn_texts', []) if t) or '(nothing)', 300)}")
        if bad:
            print(f"  - Failed checks: {clip('; '.join(bad), 220)}")
        if j.get("verdict") == "fail" and j.get("reasons"):
            print(f"  - Judge: {clip(j['reasons'][0], 260)}")
        if d.get("harness_errors"):
            print(f"  - Harness: {d['harness_errors']}")
