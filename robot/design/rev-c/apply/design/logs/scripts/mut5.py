"""Close5-body lane: write the mutants of the new budgets.py (each removes one fix once).
usage: mut5.py <new budgets.py> <old budgets.py (6e61894c)> <out dir>"""
import os, re, shutil, sys
new, old, out = sys.argv[1:4]
t = open(new, encoding="utf-8").read()
def sub(t, a, b, n=1):
    assert t.count(a) == n, (a[:60], t.count(a))
    return t.replace(a, b)
M = {}
# M1: no close5 fix at all (the budgets.py the re-check tested)
shutil.copy(old, os.path.join(out, "mut_M1_old.py"))
# M2: B102 removed: the privacy decisions are not pinned (back in the exclusion list)
m = t
m = sub(m, '''        "open_decisions[5]", "open_decisions[6]", "open_decisions[14]", "open_decisions[23]", "open_decisions[26]", "open_decisions[27]",
        "open_decisions[28]", "open_decisions[29]", "open_decisions[30]", "open_decisions[31]", "open_decisions[32]",
''', "")
m = sub(m, '"0|1|2|3|4|7|8|9|10|11|12|13|15|16|17|18|19|20|21|22|24|25|26|33|34|35|36|37":', '"0|1|2|3|4|5|6|7|8|9|10|11|12|13|14|15|16|17|18|19|20|21|22|23|24|25|26|27|28|29|30|31|32|33|34|35|36|37":')
m = re.sub(r'\n        "open_decisions\[\d+\]": .*', "", m)
m = sub(m, '            "decision_inputs": ', '            "open_decisions": "proposals (as before this lane)",\n            "decision_inputs": ')
M["M2_noB102"] = m
# M3: B103 removed: no sensor presence check, no number check of the answer window
m = t
i0 = m.index("# Close5-body lane (body re-check B103, 2026-12-17)")
i1 = m.index("\n\n\ndef ray_blocked(")
m = m[:i0].rstrip("\n") + m[i1:]
m = sub(m, "_isnum(_aw) and _isnum(_cv) and _aw <= 20 and _aw <= _cv,", "_aw <= 20 and _aw <= _cv,")
M["M3_noB103"] = m
# M4: the stale-exclusion check removed
M["M4_nostale"] = sub(t, "% sum(len(v) for v in _nc.values()), not _stale,", "% sum(len(v) for v in _nc.values()), True,")
# M5: entries of the numbered lists not classified
M["M5_noindexclass"] = sub(t, "            _listed[_lk].add(_nm)\n", "            _listed[_lk].add(_nm)\n            if _fld is None:\n                continue\n")
# M6: only the four fixed scopes of the close-body lane are walked (audio, power, compute's parents ... not)
m = sub(t, "            if isinstance(_n, dict):\n                _scopes[", "            if isinstance(_n, dict) and \".\".join(_segs[:_i + 1]) in (\"brain\", \"electronics\", \"electronics.trunk_cable\", \"safety_limits\"):\n                _scopes[")
m = sub(m, '            _stale.append("scope %s is not walked" % _scope)', "            pass")
M["M6_fixedscopes"] = m
for k, v in M.items():
    open(os.path.join(out, "mut_%s.py" % k), "w", encoding="utf-8").write(v)
print("mutants:", ["mut_M1_old.py"] + ["mut_%s.py" % k for k in M])
