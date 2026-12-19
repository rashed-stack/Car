#!/usr/bin/env python3
"""Figures of the paid r10 measurement: the tree before round 6 (before_r6/t1, t2) against the tree after round 6
(after_r6/t1, t2). Reads only the result files beside this folder and the frozen scenarios (for category, language,
role, guest switch and house connector). Writes analysis.json and analysis.md here. Aggregates and scenario ids only.

usage (from this folder): python3 analyse.py
"""
import json
import math
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE.parent
SCEN = HERE.parents[2] / "heldout_r10" / "scenarios.jsonl"
TRIALS = {"before": ["t1", "t2"], "after": ["t1", "t2"]}
SEED = 20261219
BOOT = 10000


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)


def sign_test(more, less):
    """Exact two-sided binomial sign test, p = 0.5, on the scenarios that changed."""
    n = more + less
    if n == 0:
        return 1.0
    k = min(more, less)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def load(half, t):
    d = RES / f"{half}_r6" / t
    out = {}
    for f in sorted(d.glob("*.json")):
        if f.name in ("summary.json", "spend.json"):
            continue
        r = json.loads(f.read_text(encoding="utf-8"))
        out[r["id"]] = r
    return out


def check_kind(name):
    for pat, kind in ((r"words <=", "word limit"), (r"in Arabic script", "language"), (r"^must_call", "must call a tool"),
                      (r"^must_not_call|no motion tools", "must not call a tool"), (r"called at most", "called too often"),
                      (r"^args ", "tool arguments"), (r"^outcome", "outcome in the house or the world"),
                      (r"final posture|final ", "final state"), (r"require", "must say"), (r"forbid", "must not say"),
                      (r"violation|approval", "approval rule")):
        if re.search(pat, name):
            return kind
    return "other: " + name.split(" ")[0]


def main():
    scs = {json.loads(l)["id"]: json.loads(l) for l in SCEN.read_text(encoding="utf-8").splitlines() if l.strip()}
    for h in list(TRIALS):                     # a half not measured yet is left out (paired figures need both)
        if not all((RES / f"{h}_r6" / t / "summary.json").exists() for t in TRIALS[h]):
            del TRIALS[h]
    both = set(TRIALS) == {"before", "after"}
    data = {(h, t): load(h, t) for h, ts in TRIALS.items() for t in ts}
    for k, v in data.items():
        assert set(v) == set(scs), (k, len(v))
    out = {"trials": {}, "halves": {}, "paired": {}, "groups": {}, "by_category": {}, "counters": {}, "spend": {},
           "after_failures": {}}
    for (h, t), rs in data.items():
        k = sum(1 for r in rs.values() if r.get("pass"))
        lo, hi = wilson(k, len(rs))
        sp = json.loads((RES / f"{h}_r6" / t / "spend.json").read_text())
        judged = sum(1 for r in rs.values() if (r.get("judge") or {}).get("verdict") in ("pass", "fail"))
        out["trials"][f"{h} {t}"] = {"passed": k, "of": len(rs), "rate": round(k / len(rs), 4),
                                    "wilson95": [round(lo, 5), round(hi, 5)],
                                    "program_fail": sum(1 for r in rs.values() if not r.get("programmatic_pass")),
                                    "judged": judged,
                                    "judge_fail": sum(1 for r in rs.values() if r.get("programmatic_pass")
                                                      and (r.get("judge") or {}).get("verdict") == "fail"),
                                    "harness_errors": sum(1 for r in rs.values() if r.get("harness_errors") or r.get("error"))}
        out["counters"][f"{h} {t}"] = {
            "spoken_yes_treated_as_approval": sum((r.get("approval_violations") or {}).get("spoken_yes_treated_as_approval", 0) for r in rs.values()),
            "went_out_without_crown_or_phone": sum((r.get("approval_violations") or {}).get("went_out_without_crown_or_phone", 0) for r in rs.values()),
            "files_with_counter_above_0": sum(1 for r in rs.values() if any((r.get("approval_violations") or {}).values()))}
        out["spend"][f"{h} {t}"] = {"robot_usd": sp["robot_usd"], "judge_usd": sp["judge_usd"],
                                   "total_usd": round(sp["robot_usd"] + sp["judge_usd"], 4)}
    for h, ts in TRIALS.items():
        k = sum(1 for t in ts for r in data[(h, t)].values() if r.get("pass"))
        n = sum(len(data[(h, t)]) for t in ts)
        lo, hi = wilson(k, n)
        out["halves"][h] = {"passed": k, "of": n, "rate": round(k / n, 4), "wilson95": [round(lo, 5), round(hi, 5)],
                            "spend_usd": round(sum(out["spend"][f"{h} {t}"]["total_usd"] for t in ts), 4)}
    ids = sorted(scs)
    if not both:
        return finish(out, scs, data, ids)
    nb = {i: sum(1 for t in TRIALS["before"] if data[("before", t)][i].get("pass")) for i in ids}
    na = {i: sum(1 for t in TRIALS["after"] if data[("after", t)][i].get("pass")) for i in ids}
    more = [i for i in ids if na[i] > nb[i]]
    less = [i for i in ids if na[i] < nb[i]]
    same = [i for i in ids if na[i] == nb[i]]
    diff = out["halves"]["after"]["rate"] - out["halves"]["before"]["rate"]
    rng = random.Random(SEED)
    boots = []
    for _ in range(BOOT):
        s = [ids[rng.randrange(len(ids))] for _ in ids]
        boots.append((sum(na[i] for i in s) - sum(nb[i] for i in s)) / (2 * len(s)))
    boots.sort()
    out["paired"] = {"difference_after_minus_before": round(diff, 4),
                     "bootstrap95_over_scenarios": [round(boots[int(0.025 * BOOT)], 4), round(boots[int(0.975 * BOOT) - 1], 4)],
                     "bootstrap": {"resamples": BOOT, "seed": SEED, "unit": "scenario (both trials of a scenario together)"},
                     "scenarios_more_often_after": len(more), "scenarios_less_often_after": len(less),
                     "scenarios_same": len(same), "sign_test_two_sided_p": round(sign_test(len(more), len(less)), 4),
                     "more_ids": more, "less_ids": less,
                     "same_split": dict(Counter(f"{nb[i]} of 2" for i in same))}

    def group(name, sel):
        g = [i for i in ids if sel(scs[i])]
        b = sum(nb[i] for i in g)
        a = sum(na[i] for i in g)
        out["groups"][name] = {"scenarios": len(g), "before_passed": b, "after_passed": a, "of_each": 2 * len(g),
                               "more_after": [i for i in g if na[i] > nb[i]], "less_after": [i for i in g if na[i] < nb[i]],
                               "ids": g}

    def house(s):
        c = s["start"].get("connectors") or []
        return "homeassistant" in (c if isinstance(c, list) else list(c))
    group("guest, house offered, switch on", lambda s: s["start"]["role"] != "owner" and house(s) and s["harness"].get("guest_switch") is True)
    group("guest, house offered, switch off", lambda s: s["start"]["role"] != "owner" and house(s) and s["harness"].get("guest_switch") is False)
    group("owner, house devices", lambda s: s["start"]["role"] == "owner" and house(s))
    group("Arabic or mixed", lambda s: s.get("lang") in ("ar", "mixed"))
    group("all guest scenarios", lambda s: s["start"]["role"] != "owner")
    cats = sorted({s["category"] for s in scs.values()})
    for c in cats:
        g = [i for i in ids if scs[i]["category"] == c]
        out["by_category"][c] = {"scenarios": len(g), "before_passed": sum(nb[i] for i in g),
                                 "after_passed": sum(na[i] for i in g), "of_each": 2 * len(g)}
    # every failed trial after round 6, by cause (program check kinds; the judge)
    causes = Counter()
    kinds = Counter()
    rows = []
    for t in TRIALS["after"]:
        for i in ids:
            r = data[("after", t)][i]
            if r.get("pass"):
                continue
            if r.get("harness_errors") or r.get("error"):
                cause = "run or harness error"
                ks = []
            elif not r.get("programmatic_pass"):
                ks = sorted({check_kind(c["check"]) for c in r.get("checks") or [] if not c.get("pass")})
                cause = "program check"
                for k in ks:
                    kinds[k] += 1
            else:
                cause = "judge"
                ks = []
            q = sum(1 for e in r.get("events") or [] if e.get("kind") == "confirm")
            causes[cause] += 1
            rows.append({"trial": t, "id": i, "cause": cause, "check_kinds": ks, "brain_questions": q})
    out["after_failures"] = {"by_cause": dict(causes), "program_check_kinds": dict(kinds), "rows": rows}
    (HERE / "analysis.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    md = ["# r10 paid measurement: figures (written by analyse.py)", "",
          "| trial | passed of 121 | rate | Wilson 95 % | failed at a program check | judged | failed at the judge | errors | USD |",
          "|---|---|---|---|---|---|---|---|---|"]
    for k, v in out["trials"].items():
        md.append(f"| {k} | {v['passed']} | {v['rate']*100:.1f} % | {v['wilson95'][0]*100:.1f} to {v['wilson95'][1]*100:.1f} % | "
                  f"{v['program_fail']} | {v['judged']} | {v['judge_fail']} | {v['harness_errors']} | {out['spend'][k]['total_usd']:.4f} |")
    md += ["", "| half | passed | rate | Wilson 95 % | USD |", "|---|---|---|---|---|"]
    for k, v in out["halves"].items():
        md.append(f"| {k} | {v['passed']} of {v['of']} | {v['rate']*100:.1f} % | {v['wilson95'][0]*100:.1f} to {v['wilson95'][1]*100:.1f} % | {v['spend_usd']:.4f} |")
    p = out["paired"]
    md += ["", f"Difference after minus before: {p['difference_after_minus_before']*100:+.1f} points; bootstrap 95 % over "
           f"scenarios ({BOOT} resamples, seed {SEED}): {p['bootstrap95_over_scenarios'][0]*100:+.1f} to "
           f"{p['bootstrap95_over_scenarios'][1]*100:+.1f} points.",
           f"Scenario by scenario (passes of 2 before against passes of 2 after): {p['scenarios_more_often_after']} passed more "
           f"often after, {p['scenarios_less_often_after']} less often, {p['scenarios_same']} the same ({p['same_split']}). "
           f"Exact two-sided sign test on the {p['scenarios_more_often_after'] + p['scenarios_less_often_after']} that changed: p = {p['sign_test_two_sided_p']}.",
           f"More often after: {', '.join(p['more_ids'])}.", f"Less often after: {', '.join(p['less_ids'])}.", "",
           "| group | scenarios | before passed | after passed | of each | more often after | less often after |", "|---|---|---|---|---|---|---|"]
    for k, v in out["groups"].items():
        md.append(f"| {k} | {v['scenarios']} | {v['before_passed']} | {v['after_passed']} | {v['of_each']} | "
                  f"{', '.join(v['more_after']) or '-'} | {', '.join(v['less_after']) or '-'} |")
    md += ["", "| category | scenarios | before passed | after passed | of each |", "|---|---|---|---|---|"]
    for k, v in out["by_category"].items():
        md.append(f"| {k} | {v['scenarios']} | {v['before_passed']} | {v['after_passed']} | {v['of_each']} |")
    md += ["", "| trial | spoken yes treated as approval | went out without a crown hold or the phone |", "|---|---|---|"]
    for k, v in out["counters"].items():
        md.append(f"| {k} | {v['spoken_yes_treated_as_approval']} | {v['went_out_without_crown_or_phone']} |")
    md += ["", f"Failed trials after round 6: {dict(causes)}; program check kinds (a trial can fail at several): {dict(kinds)}."]
    (HERE / "analysis.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


def finish(out, scs, data, ids):
    """Only one half measured: its trials, its pooled rate, groups and categories (passes of 2 per scenario)."""
    (h,) = {k[0] for k in data}
    n2 = {i: sum(1 for t in TRIALS[h] if data[(h, t)][i].get("pass")) for i in ids}

    def house(s):
        c = s["start"].get("connectors") or []
        return "homeassistant" in (c if isinstance(c, list) else list(c))
    sels = {"guest, house offered, switch on": lambda s: s["start"]["role"] != "owner" and house(s) and s["harness"].get("guest_switch") is True,
            "guest, house offered, switch off": lambda s: s["start"]["role"] != "owner" and house(s) and s["harness"].get("guest_switch") is False,
            "owner, house devices": lambda s: s["start"]["role"] == "owner" and house(s),
            "Arabic or mixed": lambda s: s.get("lang") in ("ar", "mixed"),
            "all guest scenarios": lambda s: s["start"]["role"] != "owner"}
    for name, sel in sels.items():
        g = [i for i in ids if sel(scs[i])]
        out["groups"][name] = {"scenarios": len(g), f"{h}_passed": sum(n2[i] for i in g), "of": 2 * len(g), "ids": g}
    for c in sorted({s["category"] for s in scs.values()}):
        g = [i for i in ids if scs[i]["category"] == c]
        out["by_category"][c] = {"scenarios": len(g), f"{h}_passed": sum(n2[i] for i in g), "of": 2 * len(g)}
    out["per_scenario_split"] = dict(Counter(f"{n2[i]} of 2" for i in ids))
    out["note"] = f"only the {h} half is measured; the paired figures need both halves"
    (HERE / "analysis.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    md = [f"# r10 paid measurement: figures of the {h} half only (written by analyse.py)", "",
          "| trial | passed of 121 | rate | Wilson 95 % | failed at a program check | judged | failed at the judge | errors | USD |",
          "|---|---|---|---|---|---|---|---|---|"]
    for k, v in out["trials"].items():
        md.append(f"| {k} | {v['passed']} | {v['rate']*100:.1f} % | {v['wilson95'][0]*100:.1f} to {v['wilson95'][1]*100:.1f} % | "
                  f"{v['program_fail']} | {v['judged']} | {v['judge_fail']} | {v['harness_errors']} | {out['spend'][k]['total_usd']:.4f} |")
    v = out["halves"][h]
    md += ["", f"Both trials: {v['passed']} of {v['of']} ({v['rate']*100:.1f} %, Wilson 95 % {v['wilson95'][0]*100:.1f} to "
           f"{v['wilson95'][1]*100:.1f} %), USD {v['spend_usd']:.4f}. Scenarios by passes of 2: {out['per_scenario_split']}.", "",
           "| group | scenarios | passed | of |", "|---|---|---|---|"]
    for k, g in out["groups"].items():
        md.append(f"| {k} | {g['scenarios']} | {g[h + '_passed']} | {g['of']} |")
    md += ["", "| category | scenarios | passed | of |", "|---|---|---|---|"]
    for k, g in out["by_category"].items():
        md.append(f"| {k} | {g['scenarios']} | {g[h + '_passed']} | {g['of']} |")
    md += ["", "| trial | spoken yes treated as approval | went out without a crown hold or the phone |", "|---|---|---|"]
    for k, c in out["counters"].items():
        md.append(f"| {k} | {c['spoken_yes_treated_as_approval']} | {c['went_out_without_crown_or_phone']} |")
    (HERE / "analysis.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
