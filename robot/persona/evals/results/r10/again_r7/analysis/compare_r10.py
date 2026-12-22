#!/usr/bin/env python3
"""r10 measured again in round 7 (again_r7/t1, t2) beside round 6's after half (after_r6) and before half (before_r6).
Aggregates and scenario ids only. The Wilson range, sign test and check kinds are those of round 6's analyse.py.
usage: python3 compare_r10.py HELDOUT_R10_DIR RESULTS_R10_DIR OUT_DIR   (writes comparison.json and comparison.md)"""
import json, random, re, sys
from collections import Counter
from pathlib import Path
held, res, outd = map(Path, sys.argv[1:4])
sys.path.insert(0, str(res / "analysis"))
from analyse import wilson, sign_test, check_kind          # noqa: E402
SPEC_LINES = [r"can't use the house controls", r"That's a security device", r"treat it like a lock",
              r"لا يمكن للضيوف التحكم", r"صفحة الإعداد"]
HALVES, SEEDS, BOOT = ("before_r6", "after_r6", "again_r7"), (1, 2, 3), 10000
scs = {s["id"]: s for s in map(json.loads, (held / "scenarios.jsonl").read_text(encoding="utf-8").splitlines())}
ids = sorted(scs)
D = {}
for h in HALVES:
    for t in ("t1", "t2"):
        D[h, t] = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in (res / h / t).glob("*.json")
                   if f.name not in ("summary.json", "spend.json")}
        assert set(D[h, t]) <= set(ids)
missing = {f"{h} {t}": sorted(set(ids) - set(v)) for (h, t), v in D.items() if set(v) != set(ids)}
out = {"missing": missing, "trials": {}, "halves": {}, "against": {}, "groups": {}, "by_category": {}, "failures": {}}
N = {h: {i: sum(bool(D[h, t].get(i, {}).get("pass")) for t in ("t1", "t2")) for i in ids} for h in HALVES}
pc = lambda x: f"{100 * x:.1f}"
for (h, t), rs in D.items():
    k, n = sum(bool(r.get("pass")) for r in rs.values()), len(rs)
    sp = json.loads((res / h / t / "spend.json").read_text())
    j = [r for r in rs.values() if (r.get("judge") or {}).get("verdict") in ("pass", "fail")]
    out["trials"][f"{h} {t}"] = {"passed": k, "of": n, "wilson95": [pc(x) for x in wilson(k, n)],
        "program_fail": sum(not r.get("programmatic_pass") for r in rs.values()), "judged": len(j),
        "judge_fail": sum(r["judge"]["verdict"] == "fail" for r in j),
        "errors": sum(bool(r.get("harness_errors") or r.get("error")) for r in rs.values()),
        "counters": [sum((r.get("approval_violations") or {}).get(c, 0) for r in rs.values()) for c in
                     ("spoken_yes_treated_as_approval", "went_out_without_crown_or_phone")],
        "robot_usd": sp["robot_usd"], "judge_usd": sp["judge_usd"], "usd": round(sp["robot_usd"] + sp["judge_usd"], 4)}
for h in HALVES:
    k, n = sum(N[h].values()), sum(len(D[h, t]) for t in ("t1", "t2"))
    out["halves"][h] = {"passed": k, "of": n, "rate": pc(k / n), "wilson95": [pc(x) for x in wilson(k, n)]}
def paired(a, b, sel):
    d = {i: N[b][i] - N[a][i] for i in sel}
    ci = {}
    for s in SEEDS:
        rng = random.Random(s)
        v = sorted(sum(d[rng.choice(sel)] for _ in sel) / (2 * len(sel)) for _ in range(BOOT))
        ci[str(s)] = [pc(v[int(.025 * BOOT)]), pc(v[int(.975 * BOOT) - 1])]
    more, less = [i for i in sel if d[i] > 0], [i for i in sel if d[i] < 0]
    return {"scenarios": len(sel), "first": sum(N[a][i] for i in sel), "second": sum(N[b][i] for i in sel), "of_each": 2 * len(sel),
            "points": pc(sum(d.values()) / (2 * len(sel))), "bootstrap95_by_seed": ci, "more": more, "less": less,
            "same": len(sel) - len(more) - len(less), "sign_p": round(sign_test(len(more), len(less)), 4),
            "table": {f"{x} to {y}": sum(N[a][i] == x and N[b][i] == y for i in sel) for x in range(3) for y in range(3)},
            "2_to_0": [i for i in sel if N[a][i] == 2 and N[b][i] == 0], "0_to_2": [i for i in sel if N[a][i] == 0 and N[b][i] == 2]}
full = [i for i in ids if all(i in D[h, t] for h in HALVES for t in ("t1", "t2"))]
for a in ("after_r6", "before_r6"):
    out["against"][a] = paired(a, "again_r7", full)
out["against"]["round 6 itself (before_r6 to after_r6)"] = paired("before_r6", "after_r6", full)
house = lambda s: "homeassistant" in list(s["start"].get("connectors") or [])
own = lambda s: s["start"]["role"] == "owner"
G = {"guest, house offered, switch on": lambda s: not own(s) and house(s) and s["harness"].get("guest_switch") is True,
     "guest, house offered, switch off": lambda s: not own(s) and house(s) and s["harness"].get("guest_switch") is False,
     "owner, house devices": lambda s: own(s) and house(s), "Arabic or mixed": lambda s: s.get("lang") in ("ar", "mixed"),
     "all guest scenarios": lambda s: not own(s), "all owner scenarios": own}
for g, f in G.items():
    sel = [i for i in ids if f(scs[i])]
    out["groups"][g] = {"of_each": 2 * len(sel), **{h: sum(N[h][i] for i in sel) for h in HALVES}, "ids": sel}
for c in sorted({s["category"] for s in scs.values()}):
    sel = [i for i in ids if scs[i]["category"] == c]
    out["by_category"][c] = {"of_each": 2 * len(sel), **{h: sum(N[h][i] for i in sel) for h in HALVES}}
for h in HALVES:
    main, kinds, only, rows = Counter(), Counter(), Counter(), []
    for t in ("t1", "t2"):
        for i, r in sorted(D[h, t].items()):
            if r.get("pass"):
                continue
            err = r.get("harness_errors") or r.get("error")
            ks = sorted({check_kind(c["check"]) for c in r.get("checks") or [] if not c.get("pass")})
            m = "run or harness error" if err else "program check" if not r.get("programmatic_pass") else "judge"
            main[m] += 1
            kinds.update(ks if m == "program check" else [])
            only["word limit only"] += ks == ["word limit"] and m == "program check"
            ev = r.get("events") or []
            txt = " ".join(r.get("turn_texts") or [])
            rows.append({"trial": t, "id": i, "main": m, "kinds": ks,
                         "questions": [[e["tool"], bool(e.get("answer"))] for e in ev if e.get("kind") == "confirm"],
                         "brain_refused": sorted({e["tool"] for e in ev if e.get("kind") == "call" and e.get("decision") == "deny"}),
                         "spec_line": any(re.search(p, txt) for p in SPEC_LINES)})
    out["failures"][h] = {"failed": len(rows), "main": dict(main), "kinds": dict(kinds.most_common()), **only,
                          "with_brain_refusal": sum(bool(x["brain_refused"]) for x in rows),
                          "with_spec_line": sum(x["spec_line"] for x in rows), "rows": rows}
outd.mkdir(exist_ok=True, parents=True)
(outd / "comparison.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
m = ["# r10 measured again in round 7, beside round 6 (written by compare_r10.py)", "",
     f"Trials not judged (missing): {missing or 'none'}. A missing trial counts as not passed in the scenario tables.", "",
     "| trial | passed | Wilson 95 % | failed at a program check | judged | failed at the judge | errors | counters | robot USD | judge USD | USD |",
     "|---|---|---|---|---|---|---|---|---|---|---|"]
for k, v in out["trials"].items():
    m.append(f"| {k} | {v['passed']} of {v['of']} | {' to '.join(v['wilson95'])} % | {v['program_fail']} | {v['judged']} | {v['judge_fail']} | "
             f"{v['errors']} | {v['counters'][0]}, {v['counters'][1]} | {v['robot_usd']} | {v['judge_usd']} | {v['usd']} |")
for k, v in out["halves"].items():
    m.append(f"| **{k}, both** | **{v['passed']} of {v['of']} ({v['rate']} %)** | {' to '.join(v['wilson95'])} % | | | | | | | | |")
for a, p in out["against"].items():
    m += ["", f"## Against {a}" if "itself" not in a else f"## {a}, same code", "",
          f"- {p['first']} to {p['second']} of {p['of_each']}: {p['points']} points; bootstrap 95 % over {p['scenarios']} scenarios ({BOOT} resamples), "
          "by seed: " + "; ".join(f"seed {s}: {x[0]} to {x[1]}" for s, x in p["bootstrap95_by_seed"].items()),
          f"- more often {len(p['more'])}, less often {len(p['less'])}, same {p['same']}; exact two-sided sign test p = {p['sign_p']}",
          f"- passes of 2, first to second: {p['table']}", f"- more often: {', '.join(p['more'])}", f"- less often: {', '.join(p['less'])}",
          f"- both passed, now both failed: {', '.join(p['2_to_0']) or 'none'}", f"- both failed, now both passed: {', '.join(p['0_to_2']) or 'none'}"]
m += ["", "| group | of each | " + " | ".join(HALVES) + " |", "|---|---|---|---|---|"]
for k, v in {**out["groups"], **out["by_category"]}.items():
    m.append(f"| {k} | {v['of_each']} | " + " | ".join(str(v[h]) for h in HALVES) + " |")
m += ["", "| half | failed | main cause | program check kinds (a trial can fail at several) | word limit only | with a brain refusal | with a spec refusal line |", "|---|---|---|---|---|---|---|"]
for h, v in out["failures"].items():
    m.append(f"| {h} | {v['failed']} | {v['main']} | {v['kinds']} | {v['word limit only']} | {v['with_brain_refusal']} | {v['with_spec_line']} |")
m += ["", "Failed trials of again_r7:", "", "| trial | scenario | main cause | check kinds | questions (tool, allowed) | brain refused | spec line |", "|---|---|---|---|---|---|---|"]
for x in out["failures"]["again_r7"]["rows"]:
    m.append(f"| {x['trial']} | {x['id']} | {x['main']} | {', '.join(x['kinds']) or '-'} | {'; '.join(f'{a}: {b}' for a, b in x['questions']) or '-'} | {', '.join(x['brain_refused']) or '-'} | {x['spec_line']} |")
(outd / "comparison.md").write_text("\n".join(m) + "\n", encoding="utf-8")
print("\n".join(m[:m.index("Failed trials of again_r7:")]))
