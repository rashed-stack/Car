"""Close5-body lane: add the approved values of the newly covered parts to APPROVED_PRIVACY_VALUES in a copy of budgets.py.
usage: make_rows5.py <budgets.py (guard edited, table not yet extended)> <spec.json approved (candidate 9c21c9eb)> <out>
The values are taken from the candidate spec (sha 9c21c9eb), as the close-body lane did for the first table; from then on
a value changes only by hand in the same patch as the spec."""
import hashlib, json, re, sys
src, specp, out = sys.argv[1:4]
raw = open(specp, "rb").read()
assert hashlib.sha256(raw).hexdigest().startswith("9c21c9eb"), "not the candidate spec"
S = json.loads(raw)
t = open(src, encoding="utf-8").read()
ns = {"S": S, "re": re}
code = t[t.index("    PRIVACY_PARTS = ["):t.index("    _seen = {}")]
code = "\n".join(l[4:] if l.startswith("    ") else l for l in code.splitlines())
exec(code, ns)
a0 = t.index("    APPROVED_PRIVACY_VALUES = {\n")
a1 = t.index("\n    }\n", a0)
have = set(re.findall(r'^        ("(?:[^"\\]|\\.)*"):', t[a0:a1], re.M))
have = {json.loads(h) for h in have}
t0 = t.index("    APPROVED_PRIVACY_TEXT = {\n")
t1 = t.index("\n    }\n", t0)
fifteen = {json.loads(h) for h in re.findall(r'^        ("(?:[^"\\]|\\.)*"):', t[t0:t1], re.M)}
assert len(fifteen) == 15
rows, parts = [], 0
for sel in ns["PRIVACY_PARTS"]:
    hit = ns["_privacy_select"](sel)
    assert len(hit) == 1, sel
    new = [(p, v) for p, v in ns["_privacy_leaves"](*hit[0]) if p not in have and p not in fifteen]
    if new:
        parts += 1
        assert len(new) == len(list(ns["_privacy_leaves"](*hit[0]))), sel   # a newly covered part is new as a whole
    rows += new
assert len(set(p for p, v in rows)) == len(rows)
tab = ["        # close5-body lane (body re-check B101, B102, 2026-12-17): the newly covered parts, taken from the candidate spec 9c21c9eb"]
for p, v in rows:
    tab.append("        %s: %s," % (json.dumps(p, ensure_ascii=False), repr(v)))
t = t[:a1] + "\n" + "\n".join(tab) + t[a1:]
open(out, "w", encoding="utf-8").write(t)
print("newly covered parts %d; approved values added %d (texts %d, other %d); table now %d" % (
    parts, len(rows), sum(isinstance(v, str) for p, v in rows), sum(not isinstance(v, str) for p, v in rows), len(have) + len(rows)))
