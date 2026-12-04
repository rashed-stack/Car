#!/usr/bin/env python3
"""List every path revision C changes, with the official (revision B) value and the candidate value.

    python3 changed_paths.py <official spec.json> <candidate spec.json> <out.json> <patch.json> [patch.json ...]

The patches are applied in order to the official spec; the result must equal the candidate byte for byte in content
(the script refuses otherwise). For each distinct path the patches touch, it records the lanes that touched it, the
value in the official spec ("old", absent for an addition) and in the candidate ("new"). A leaf-level diff of the two
files is also computed, and every changed leaf must lie under one of the listed paths.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import apply_patch as A

off = json.load(open(sys.argv[1])); cand = json.load(open(sys.argv[2])); out = sys.argv[3]
# paths in the patch use selectors; resolve each listed path to its index form for the coverage test
def index_form(doc, path):
    toks = A.parse_path(path); node = doc; parts = []
    for kind, arg in toks:
        if kind == "key":
            parts.append(("." if parts else "") + arg); node = node[arg]
        elif kind == "idx":
            parts.append("[%d]" % arg); node = node[arg]
        else:
            k, v = arg
            i = next(n for n, x in enumerate(node) if isinstance(x, dict) and str(x.get(k)) == v)
            parts.append("[%d]" % i); node = node[i]
    return "".join(parts)
doc = off
entries = {}
order = []
for pf in sys.argv[4:]:
    ops = json.load(open(pf))
    lane = os.path.basename(pf).split(".")[0]
    for i, o in enumerate(ops):
        path = o["path"]
        if path.endswith("[+]"):
            parent = A.get(doc, path[:-3])
            path = "%s[%d]" % (path[:-3], len(parent))
        key = path
        if key not in entries:
            entries[key] = {"path": key, "lanes": [], "sources": [], "why": []}
            entries[key]["_idx"] = index_form(doc, key) if A.exists(doc, key) else None
            order.append(key)
            if A.exists(doc, key) and o["op"] != "add":
                entries[key]["old"] = A.get(off, key) if A.exists(off, key) else A.get(doc, key)
        entries[key]["lanes"].append("%s#%d" % (lane, i))
        entries[key]["sources"].append(o["source"])
        entries[key]["why"].append(o["why"])
        doc = A.apply_ops(doc, [dict(o, path=path) if o["path"].endswith("[+]") else o])
if json.dumps(doc, sort_keys=True) != json.dumps(cand, sort_keys=True):
    raise SystemExit("REFUSED: the patches do not rebuild the candidate")
for k in order:
    e = entries[k]
    if A.exists(cand, k):
        e["new"] = A.get(cand, k)
    else:
        e["deleted"] = True
    e["kind"] = "added" if "old" not in e else ("unchanged in the end" if A._eq(e.get("old"), e.get("new")) else "changed")

def flat(x, p=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from flat(v, "%s.%s" % (p, k) if p else k)
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from flat(v, "%s[%d]" % (p, i))
    else:
        yield p, x
fo, fc = dict(flat(off)), dict(flat(cand))
leaf = sorted(set(k for k in set(fo) | set(fc) if fo.get(k, "<absent>") != fc.get(k, "<absent>")))
covers = [entries[k]["_idx"] or index_form(cand, k) for k in order]
for k in order:
    entries[k]["index_path"] = covers[order.index(k)]
    del entries[k]["_idx"]
uncovered = [l for l in leaf if not any(l == c or l.startswith(c + ".") or l.startswith(c + "[") for c in covers)]
res = {"generated_by": "design/rev-c/tools/changed_paths.py", "official": sys.argv[1], "candidate": sys.argv[2], "patches": sys.argv[4:],
       "paths": len(order), "changed": sum(1 for k in order if entries[k]["kind"] == "changed"),
       "added": sum(1 for k in order if entries[k]["kind"] == "added"),
       "unchanged_in_the_end": [k for k in order if entries[k]["kind"] == "unchanged in the end"],
       "changed_leaves": len(leaf), "leaves_not_under_a_listed_path": uncovered,
       "entries": [entries[k] for k in order]}
json.dump(res, open(out, "w"), indent=1, ensure_ascii=False)
print("paths %d (changed %d, added %d, unchanged in the end %d); changed leaves %d, not covered %d" % (
    res["paths"], res["changed"], res["added"], len(res["unchanged_in_the_end"]), len(leaf), len(uncovered)))
