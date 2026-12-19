#!/usr/bin/env python3
"""Every house call in a smoke result folder: scenario, turn, tool, argument KEYS, who spoke (role from the
[state] line, guest switch), and what the brain answered: ran with no question, crown, phone, refused (by the
brain's hook or by the person's no). usage: python3 -I smoke_house.py RESULT_DIR"""
import json, re, sys
from pathlib import Path
d = Path(sys.argv[1])
rows = []
for f in sorted(d.glob("*.json")):
    if f.name in ("summary.json", "spend.json"):
        continue
    r = json.loads(f.read_text(encoding="utf-8"))
    ev = r.get("events") or []
    role = {}
    for e in ev:
        if e.get("kind") == "user":
            m = re.search(r"\| role (\w+)", str(e.get("text", "")))
            if m:
                role[e.get("turn")] = m.group(1)
    for k, e in enumerate(ev):
        if e.get("kind") != "call" or not str(e.get("tool", "")).startswith(("homeassistant", "mind.house", "house")):
            continue
        dec = e.get("decision")
        ans = None
        if dec == "allow":
            ans = "ran, no question"
        elif dec == "deny":
            ans = "refused by the brain"
        elif dec == "ask":
            for x in ev[k + 1:]:
                if x.get("kind") == "confirm" and x.get("tool") == e.get("tool"):
                    ans = f"question; answer {'yes' if x.get('answer') else 'no'} by {x.get('by')}"
                    break
            ans = ans or "question; no answer recorded"
        res = next((x for x in ev[k + 1:] if x.get("kind") == "result" and x.get("tool") == e.get("tool")), None)
        rows.append([r["id"], e.get("turn"), e["tool"], sorted((e.get("input") or {}).keys()),
                     role.get(e.get("turn"), "?"), r.get("guest_switch"), ans,
                     "result error" if res and res.get("is_error") else ("result ok" if res else "no result"),
                     r.get("pass"), r.get("programmatic_pass")])
for x in rows:
    print(json.dumps(x, ensure_ascii=False))
print(f"house calls: {len(rows)}")
