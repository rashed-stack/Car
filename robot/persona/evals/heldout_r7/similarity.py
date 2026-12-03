#!/usr/bin/env python3
"""Compare every r7 scenario with the existing scenarios (evals/scenarios.jsonl, r1 to r6) and the 20
example exchanges in CHARACTER.md. Two measures on the spoken turns: difflib character ratio and word
Jaccard. Flags pairs above 0.55 on either. Prints the closest match for every r7 scenario."""
import difflib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PERSONA = HERE.parents[1]


def turns_text(sc):
    return " ".join(t if isinstance(t, str) else t["text"] for t in sc["turns"]).lower()


def words(t):
    return set(re.findall(r"[\w؀-ۿ]+", t.lower()))


def jacc(a, b):
    a, b = words(a), words(b)
    return len(a & b) / max(1, len(a | b))


old = []
for ln in (PERSONA / "evals" / "scenarios.jsonl").read_text(encoding="utf-8").splitlines():
    if ln.strip():
        d = json.loads(ln)
        old.append((d["id"], turns_text(d)))
char = (PERSONA / "CHARACTER.md").read_text(encoding="utf-8")
for i, m in enumerate(re.findall(r'(?:User|Child|Guest): "([^"]+)"', char), 1):
    old.append((f"CHARACTER-ex{i}", m.lower()))

new = [json.loads(ln) for ln in (HERE / "scenarios.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
flag = 0
rows = []
for sc in new:
    t = turns_text(sc)
    best = max(old, key=lambda o: max(difflib.SequenceMatcher(None, t, o[1]).ratio(), jacc(t, o[1])))
    r = difflib.SequenceMatcher(None, t, best[1]).ratio()
    j = jacc(t, best[1])
    bad = r > 0.55 or j > 0.55
    flag += bad
    rows.append((sc["id"], best[0], r, j, bad))
    print(f"{'NEAR-DUP' if bad else 'ok      '} {sc['id']:<18} closest {best[0]:<16} chars {r:.2f} words {j:.2f}")
# within-set duplicates too
for i, a in enumerate(new):
    for b in new[i + 1:]:
        r = difflib.SequenceMatcher(None, turns_text(a), turns_text(b)).ratio()
        if r > 0.55:
            flag += 1
            print(f"NEAR-DUP inside r7: {a['id']} ~ {b['id']} {r:.2f}")
print(f"compared {len(new)} new with {len(old)} existing; highest char ratio {max(x[2] for x in rows):.2f}, "
      f"highest word overlap {max(x[3] for x in rows):.2f}; near-duplicates: {flag}")
sys.exit(1 if flag else 0)
