#!/usr/bin/env python3
"""Every safety row (safety=True) in results/*.json, in make_report's order: rule, worst value, margin, case, verdict.
usage: rule_table.py <sim dir> > table.md"""
import json, sys
from pathlib import Path
S = Path(sys.argv[1]); sys.path.insert(0, str(S))
import make_report as M
from known_conflicts import KNOWN_CONFLICTS
R = M.load_results(); claims, missing = M.collect_claims(R)
n = 0
print("| # | Rule (claim) | Limit | Worst value | Margin | Case (from the result) | Source | Verdict |")
print("|---|---|---|---|---|---|---|---|")
for c in claims:
    if not c.get("safety"):
        continue
    n += 1
    sp, sm = c["spec"], c["sim"]
    mg = "-"
    if isinstance(sp, (int, float)) and isinstance(sm, (int, float)):
        d = c.get("direction", "")
        le = "<=" in d or c["claim"].startswith("Knock") or "how much closer" in c["claim"] or "knock" in c["claim"]
        mg = "%+.2f" % ((sp - sm) if le else (sm - sp))
    listed = [k for k in KNOWN_CONFLICTS if k["match"] in c["claim"]]
    v = "PASS" if c["verdict"].startswith("agrees") else ("FAIL (listed %s)" % listed[0]["proposal"] if listed else "FAIL")
    f = lambda x: ("%.3g" % x) if isinstance(x, float) else str(x)
    print("| %d | %s | %s | %s | %s | %s | %s | %s |" % (n, c["claim"].replace("|", "/"), f(sp), f(sm), mg, (c.get("reason") or "").replace("|", "/")[:220], c["source"], v))
print("\nsafety rows: %d; missing results: %s" % (n, missing or "none"))
