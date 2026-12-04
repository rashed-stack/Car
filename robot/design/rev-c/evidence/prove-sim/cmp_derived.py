#!/usr/bin/env python3
"""Compare two derive_dyn.py outputs number by number.  usage: cmp_derived.py <dyn.json> <mine.json>
Tolerance by key: margin/ratio keys 0.01, deg keys 0.1, everything else (mm, N) 0.5."""
import json, sys
a, b = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
rows = []
def tol(path):
    p = path.lower()
    if "margin" in p and "mm" not in p: return 0.01
    if "deg" in p or "by_friction" in p: return 0.1
    return 0.5
def walk(x, y, path):
    if isinstance(x, dict):
        for k in x:
            walk(x[k], (y or {}).get(k) if isinstance(y, dict) else None, path + "." + str(k))
    elif isinstance(x, list):
        for i, v in enumerate(x):
            walk(v, y[i] if isinstance(y, list) and i < len(y) else None, path + "[%d]" % i)
    elif isinstance(x, (int, float)) and not isinstance(x, bool):
        ok = isinstance(y, (int, float)) and abs(y - x) <= tol(path) + 1e-9
        rows.append((path, x, y, ok))
    else:
        rows.append((path, x, y, x == y))
walk(a, b, "")
for p, x, y, ok in rows:
    print("%-4s %-70s dyn %-12s mine %s" % ("OK" if ok else "DIFF", p[:70], x, y))
print("derived values %d, match %d, differ %d" % (len(rows), sum(r[3] for r in rows), sum(not r[3] for r in rows)))
