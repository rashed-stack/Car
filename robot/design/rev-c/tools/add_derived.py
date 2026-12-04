#!/usr/bin/env python3
"""Append derived-value operations (from derive.py / derive_dyn output) to a patch, with 'old' read from the spec the
patch's earlier operations produce.  Values equal to the current one are skipped.
    python3 add_derived.py <spec_after_base.json> <derived.json> <patch_in.json> <patch_out.json>"""
import copy, json, re, sys
spec = json.load(open(sys.argv[1])); der = json.load(open(sys.argv[2])); ops = json.load(open(sys.argv[3]))
def find(path):
    cur = spec
    for key, sel in re.findall(r'\.?([^.\[\]]+)|\[([^\]]*)\]', path):
        if key: cur = cur[key]
        elif "=" in sel:
            f, v = sel.split("=", 1); cur = next(x for x in cur if str(x.get(f)) == v)
        elif sel.startswith('"'): cur = cur[sel.strip('"')]
        else: cur = cur[int(sel)]
    return copy.deepcopy(cur)
n = 0
for o in der["ops"]:
    old = find(o["path"])
    if old == o["new"]:
        continue
    ops.append({"op": "set", "path": o["path"], "old": old, "new": o["new"], "why": o["why"], "source": o.get("source", "derived")}); n += 1
json.dump(ops, open(sys.argv[4], "w"), indent=1, ensure_ascii=False)
print("added %d derived operations (%d total)" % (n, len(ops)))
