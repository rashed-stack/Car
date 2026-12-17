"""Close-body lane: write the B1 guard and the B2 check into a copy of budgets.py.
usage: make_budgets.py <budgets.py in> <spec.json approved> <budgets.py out>
The approved table is taken from the candidate spec (the values the security lane and the founder decisions approved as of
spec sha 9c21c9eb); it is written once, by this script, and from then on changes only by hand in the same patch as the spec."""
import json, re, sys
src, specp, out = sys.argv[1:4]
S = json.load(open(specp, encoding="utf-8"))
t = open(src, encoding="utf-8").read()
blk = open(__file__.replace("make_budgets.py", "guard_block.py"), encoding="utf-8").read()
# the select and walk functions of the guard, executed here on the approved spec
ns = {"S": S, "re": re}
code = blk[blk.index("    PRIVACY_PARTS = ["):blk.index("    _seen = {}")]
code = "\n".join(l[4:] if l.startswith("    ") else l for l in code.splitlines())
exec(code, ns)
m = re.search(r"\n    APPROVED_PRIVACY_TEXT = \{\n(.*?)\n    \}\n", t, re.S)
fifteen = set(re.findall(r'^        "([^"]+)":', m.group(1), re.M))
assert len(fifteen) == 15, fifteen
rows = []
for sel in ns["PRIVACY_PARTS"]:
    hit = ns["_privacy_select"](sel)
    assert len(hit) == 1, sel
    for p, v in ns["_privacy_leaves"](*hit[0]):
        if p not in fifteen:
            rows.append((p, v))
assert len(set(p for p, v in rows)) == len(rows)
table = ["    # Approved values of every covered field except the 15 above (taken from the candidate spec 9c21c9eb, close-body lane,",
         "    # 2026-12-17). Changing one is a founder or security-lane decision: change it here in the same patch as the spec.",
         "    APPROVED_PRIVACY_VALUES = {"]
for p, v in rows:
    table.append("        %s: %s," % (json.dumps(p, ensure_ascii=False), repr(v)))
table.append("    }")
anchor = '    R.ok("confirmation: the answer window is at most the security lane\'s 20 s'
assert t.count(anchor) == 1
t = t.replace(anchor, "\n".join(table) + "\n" + blk + anchor)
# B2: the owner's longest periods are tied to fixed approved figures, not only to each other
b2_anchor = "    _fig = dict(undo_floor="
assert t.count(b2_anchor) == 1
b2 = '''    # Close-body lane (body check B2, 2026-12-17): the three fields above agreed with each other, so a consistent rewrite of all three
    # (365 to 3650 days) passed. The owner's longest journal, undo and audit are now also tied to fixed approved figures.
    APPROVED_OWNER_LONGEST_DAYS = (365, 30, 90)
    R.ok("retention: the owner's longest journal, undo and audit are the approved %d / %d / %d days (decision 29's other option)" % APPROVED_OWNER_LONGEST_DAYS,
         bool(_d29alt) and tuple(int(x) for x in _d29alt.groups()) == APPROVED_OWNER_LONGEST_DAYS,
         "decision 29 %s" % ("/".join(_d29alt.groups()) if _d29alt else "not stated"))
'''
t = t.replace(b2_anchor, b2 + b2_anchor)
open(out, "w", encoding="utf-8").write(t)
print("approved values: %d (texts %d); parts %d" % (len(rows), sum(isinstance(v, str) for p, v in rows), len(ns["PRIVACY_PARTS"])))
