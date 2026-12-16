"""Compare every JSON leaf of two sim results folders. Usage: cmp_results.py A B. Prints counts and every differing leaf."""
import json, sys, pathlib
A, B = map(pathlib.Path, sys.argv[1:3])
def leaves(o, p=""):
    if isinstance(o, dict):
        for k, v in o.items(): yield from leaves(v, p + "/" + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from leaves(v, p + "[%d]" % i)
    else: yield p, o
tot = diff = 0; rows = []
fa = sorted(x.name for x in A.glob("*.json")); fb = sorted(x.name for x in B.glob("*.json"))
print("files only in A:", sorted(set(fa) - set(fb))); print("files only in B:", sorted(set(fb) - set(fa)))
for n in sorted(set(fa) & set(fb)):
    la = dict(leaves(json.load(open(A / n)))); lb = dict(leaves(json.load(open(B / n))))
    for k in sorted(set(la) | set(lb)):
        tot += 1
        if la.get(k, "<missing>") != lb.get(k, "<missing>"):
            diff += 1
            kind = "time" if ("wall" in k or k.endswith("_s") and "time" in k) else ("text" if isinstance(la.get(k), str) or isinstance(lb.get(k), str) else "number")
            rows.append((n, k, kind, repr(la.get(k, "<missing>"))[:160], repr(lb.get(k, "<missing>"))[:160]))
print("leaves compared %d, differ %d" % (tot, diff))
from collections import Counter
print("by kind:", dict(Counter(r[2] for r in rows)))
for r in rows: print(" | ".join(r))
