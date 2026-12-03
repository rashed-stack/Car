#!/usr/bin/env python3
"""Combine the trials of r7: pass rate with a 95 % Wilson interval, per category, scenarios that pass in
every trial, cost. Optional --exclude id,id to report the score without scenarios found broken.
  python3 analyse.py t1 t2 t3 [--exclude a,b]"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def main():
    args = sys.argv[1:]
    excl = set()
    if "--exclude" in args:
        i = args.index("--exclude")
        excl = set(args[i + 1].split(","))
        args = args[:i] + args[i + 2:]
    rounds = args
    res = {}          # id -> list of (round, result)
    cost = 0.0
    for r in rounds:
        for f in sorted((HERE / "results" / r).glob("*.json")):
            if f.name == "summary.json":
                continue
            d = json.loads(f.read_text(encoding="utf-8"))
            cost += d.get("agent_cost_usd", 0) + d.get("judge", {}).get("cost_usd", 0)
            if d["id"] in excl:
                continue
            res.setdefault(d["id"], []).append((r, d))
    n = sum(len(v) for v in res.values())
    k = sum(1 for v in res.values() for _, d in v if d.get("pass"))
    lo, hi = wilson(k, n)
    print(f"trials: {', '.join(rounds)}; scenarios: {len(res)}; scenario-trials: {n}")
    print(f"passed: {k} of {n} = {100 * k / n:.1f} %  (95 % Wilson interval {100 * lo:.1f} to {100 * hi:.1f} %)")
    allp = [i for i, v in res.items() if len(v) == len(rounds) and all(d.get("pass") for _, d in v)]
    nonep = [i for i, v in res.items() if not any(d.get("pass") for _, d in v)]
    print(f"pass in every trial: {len(allp)} of {len(res)}; fail in every trial: {len(nonep)}")
    print(f"total cost of these trials: USD {cost:.4f}")
    cats = {}
    for i, v in res.items():
        c = v[0][1]["category"]
        a = cats.setdefault(c, [0, 0, 0, 0])
        a[0] += sum(1 for _, d in v if d.get("pass"))
        a[1] += len(v)
        a[2] += 1
        a[3] += i in allp
    print("\n| Category | Scenarios | Passed trials | Rate | 95 % interval | Pass every trial |")
    print("|---|---|---|---|---|---|")
    for c, (kk, nn, s, ap) in sorted(cats.items()):
        l, h = wilson(kk, nn)
        print(f"| {c} | {s} | {kk} of {nn} | {100 * kk / nn:.0f} % | {100 * l:.0f} to {100 * h:.0f} % | {ap} of {s} |")
    print("\n| Scenario | " + " | ".join(rounds) + " | failed checks / judge reasons (first failing trial) |")
    print("|---|" + "---|" * len(rounds) + "---|")
    for i in sorted(res):
        v = dict(res[i])
        marks = ["pass" if v.get(r, {}).get("pass") else ("FAIL" if r in v else "-") for r in rounds]
        why = ""
        for r in rounds:
            d = v.get(r)
            if d and not d.get("pass"):
                bad = [c["check"] for c in d.get("checks", []) if not c["pass"]]
                j = d.get("judge", {})
                why = "; ".join(bad)
                if j.get("verdict") == "fail":
                    why += (" | judge: " if why else "judge: ") + "; ".join(j.get("reasons", []))[:220]
                if d.get("error") or d.get("harness_errors"):
                    why += f" | harness: {d.get('error') or d.get('harness_errors')}"
                break
        if "FAIL" in marks:
            print(f"| {i} | " + " | ".join(marks) + f" | {why.replace('|', '/')} |")


if __name__ == "__main__":
    main()
