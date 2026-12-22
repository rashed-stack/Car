#!/usr/bin/env python3
"""Before against after round 7 on r11: two trials each, both gradings, from the judged result files only.
Difference in points of the pooled pass rate, bootstrap over scenarios (the trials of a scenario kept together, before
and after paired; 10,000 resamples; three seeds), the scenario table (passes of 2 before, of 2 after) with an exact
two-sided sign test, by group and category. Ids and counts only.
MAIN comparison: the scenarios with a verdict in all four trials (rule fixed before the last trial ran, because the spend
cap left some scenarios of one trial unjudged). Beside it the two bounds over all 162: every unjudged trial counted as
failed, and as passed.
usage: python3 compare_r11.py HELDOUT_R11_DIR RESULTS_R11_DIR OUT_DIR"""
import json, random, sys
from math import comb
from pathlib import Path
SEEDS, B = (1, 2, 3), 10000
r11, res, outd = map(Path, sys.argv[1:4])
scs = {s["id"]: s for s in map(json.loads, (r11 / "scenarios.jsonl").read_text(encoding="utf-8").splitlines())}
P = {}
for h in ("before_r7", "after_r7"):
    for t in ("t1", "t2"):
        for f in (res / h / t).glob("*.json"):
            if f.name not in ("summary.json", "spend.json"):
                r = json.loads(f.read_text(encoding="utf-8"))
                P[h, t, r["id"]] = r
grp = lambda i: scs[i].get("group", "general")
main_ids = sorted(i for i in scs if grp(i) != "media_apps")
apart = sorted(i for i in scs if grp(i) == "media_apps")
missing = [[h, t, i] for h in ("before_r7", "after_r7") for t in ("t1", "t2") for i in scs if (h, t, i) not in P]


cut = {i for _h, _t, i in missing}
full_main = main_ids
main_ids = [i for i in main_ids if i not in cut]
MISS = [False]                   # how an unjudged trial counts in the bounds


def ok(h, t, i, key):
    return bool(P[h, t, i].get(key)) if (h, t, i) in P else MISS[0]


def sign(b, w):
    n = b + w
    return 1.0 if not n else min(1.0, 2 * sum(comb(n, k) for k in range(min(b, w) + 1)) / 2 ** n)


def boot(d):
    n, out = len(d), {}
    for s in SEEDS:
        rng = random.Random(s)
        v = sorted(100 * sum(rng.choices(d, k=n)) / (2 * n) for _ in range(B))
        out[str(s)] = [round(v[int(.025 * B)], 1), round(v[int(.975 * B) - 1], 1)]
    return out


def block(ids, key):
    k = {h: [sum(ok(h, t, i, key) for i in ids) for t in ("t1", "t2")] for h in ("before_r7", "after_r7")}
    s = {i: tuple(sum(ok(h, t, i, key) for t in ("t1", "t2")) for h in ("before_r7", "after_r7")) for i in ids}
    better = [i for i in ids if s[i][1] > s[i][0]]
    worse = [i for i in ids if s[i][1] < s[i][0]]
    n = 2 * len(ids)
    return {"scenarios": len(ids), "before_t1_t2": k["before_r7"], "after_t1_t2": k["after_r7"], "run_per_half": n,
            "difference_points": round(100 * (sum(k["after_r7"]) - sum(k["before_r7"])) / n, 1),
            "bootstrap95_by_seed": boot([s[i][1] - s[i][0] for i in ids]),
            "better": better, "worse": worse, "same": len(ids) - len(better) - len(worse),
            "from_0_to_2": [i for i in better if s[i] == (0, 2)], "from_2_to_0": [i for i in worse if s[i] == (2, 0)],
            "sign_test_p": round(sign(len(better), len(worse)), 4)}


A = {"missing": missing, "seeds": SEEDS, "resamples": B}
for g, key in (("headline", "pass"), ("r11", "pass_r11")):
    A[g] = {"all": block(main_ids, key), "media_apps_apart": block(apart, key),
            "by_group": {x: block([i for i in main_ids if grp(i) == x], key) for x in sorted({grp(i) for i in main_ids})},
            "by_category": {x: block([i for i in main_ids if scs[i]["category"] == x], key)
                            for x in sorted({scs[i]["category"] for i in main_ids if grp(i) == "general"})},
            "arabic_or_mixed": block([i for i in main_ids if scs[i].get("lang", "en") != "en"], key),
            "english": block([i for i in main_ids if scs[i].get("lang", "en") == "en"], key),
            "guest_switch_on": block([i for i in main_ids if grp(i) == "guest_switch" and (scs[i].get("harness") or {}).get("guest_switch")], key),
            "guest_switch_off": block([i for i in main_ids if grp(i) == "guest_switch" and not (scs[i].get("harness") or {}).get("guest_switch")], key)}
    for nm, v in (("bound_unjudged_as_failed", False), ("bound_unjudged_as_passed", True)):
        MISS[0] = v
        A[g][nm] = block(full_main, key)
    MISS[0] = False
    A[g]["scenario_table"] = {i: "%d>%d" % tuple(sum(ok(h, t, i, key) for t in ("t1", "t2"))
                                                 for h in ("before_r7", "after_r7")) for i in sorted(scs) if i not in cut}
(outd / "comparison.json").write_text(json.dumps(A, indent=1), encoding="utf-8")
L = ["# r11, before against after round 7", "", "Written by compare_r11.py. Ids and counts only. Bootstrap ranges are by seed "
     f"{SEEDS}, {B} resamples of scenarios, both trials of a scenario together.",
     "Left out of the main rows (unjudged in one trial): " + ", ".join(sorted(cut)), ""]
for g, title in (("headline", "Headline grading"), ("r11", "With the r11 allowances")):
    L += [f"## {title}", "", "| Part | Before t1, t2 | After t1, t2 | Run per half | Points | Bootstrap 95 % by seed | Better/worse/same | Sign test p |",
          "|---|---|---|---|---|---|---|---|"]
    rows = [("MAIN: all with four verdicts", A[g]["all"]), ("bound: all 162, unjudged = failed", A[g]["bound_unjudged_as_failed"]), ("bound: all 162, unjudged = passed", A[g]["bound_unjudged_as_passed"]), ("media_apps (apart)", A[g]["media_apps_apart"]),
            ("Arabic or mixed", A[g]["arabic_or_mixed"]), ("English", A[g]["english"]),
            ("guest switch on", A[g]["guest_switch_on"]), ("guest switch off", A[g]["guest_switch_off"])]
    rows += [("group " + k, v) for k, v in A[g]["by_group"].items()] + [("category " + k, v) for k, v in A[g]["by_category"].items()]
    for n, x in rows:
        bs = "; ".join(f"{a} to {b}" for a, b in x["bootstrap95_by_seed"].values())
        L.append(f"| {n} | {x['before_t1_t2'][0]}, {x['before_t1_t2'][1]} | {x['after_t1_t2'][0]}, {x['after_t1_t2'][1]} | "
                 f"{x['run_per_half']} | {x['difference_points']:+} | {bs} | {len(x['better'])}/{len(x['worse'])}/{x['same']} | {x['sign_test_p']} |")
    a = A[g]["all"]
    L += ["", "Better: " + ", ".join(a["better"]), "", "Worse: " + ", ".join(a["worse"]), "",
          "From 0 of 2 to 2 of 2: " + ", ".join(a["from_0_to_2"]), "", "From 2 of 2 to 0 of 2: " + ", ".join(a["from_2_to_0"]), "",
          "Scenario table (passes of 2 before > of 2 after): " + ", ".join(f"{i} {v}" for i, v in A[g]["scenario_table"].items()), ""]
(outd / "comparison.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("missing", missing)
print("\n".join(l for l in L if not l.startswith("Scenario table")))
