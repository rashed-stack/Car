"""Compare the spec paths the simulation read (spec_trace.py outputs) with simlib.STAMP_PATHS / STAMP_EXCLUDE.
Usage (from robot/sim): python stamp_coverage.py <trace dir> [names...]  -> prints every read path not in the stamp."""
import json, os, re, sys
sys.path.insert(0, os.getcwd())
import simlib
tdir = sys.argv[1]
names = sys.argv[2:] or sorted(f[:-5] for f in os.listdir(tdir) if f.endswith(".json"))
def norm(p):
    return re.sub(r" \(absent\)$", "", p)
def covered(p):
    for x in simlib.STAMP_EXCLUDE:
        if p == x or p.startswith(x + ".") or p.startswith(x + "["):
            return "EXCLUDED"
    for s in simlib.STAMP_PATHS:
        if p == s or p.startswith(s + ".") or p.startswith(s + "["):
            return "stamped"
    return None
reads = {}
for n in names:
    d = json.load(open(os.path.join(tdir, n + ".json")))
    for kind in ("leaf", "container"):
        for p in d[kind]:
            reads.setdefault((norm(p), kind), set()).add(n)
# collapse list indices of the same list for display: keep full path
out = {}
for (p, kind), who in sorted(reads.items()):
    c = covered(p) if p != "<root>" else "root"
    out.setdefault(c or "NOT STAMPED", []).append((p, kind, sorted(who)))
for k in ("NOT STAMPED", "EXCLUDED"):
    rows = out.get(k, [])
    print("== %s: %d paths" % (k, len(rows)))
    for p, kind, who in rows:
        print("  %-90s %-9s %s" % (p, kind, ",".join(who)))
print("== stamped: %d paths read" % len(out.get("stamped", [])))
