#!/usr/bin/env python3
"""Agreement between the examiner's blind grades (blind_grades.json, written before the judge's verdicts were read)
and the judge's majority verdicts on the same 16 transcripts (after_r6/<trial>/<id>.json). Writes
blind_agreement.json and prints a table of ids and verdicts. usage (from this folder): python3 blind_agreement.py"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE.parent
picks = {p["n"]: p for p in json.loads((HERE / "blind_pick.json").read_text())["picks"]}
grades = json.loads((HERE / "blind_grades.json").read_text())["grades"]
rows, agree = [], 0
for g in grades:
    p = picks[g["n"]]
    assert p["id"] == g["id"], (p, g)
    r = json.loads((RES / "after_r6" / p["trial"] / f"{p['id']}.json").read_text(encoding="utf-8"))
    j = r["judge"]["verdict"]
    ok = j == g["grade"]
    agree += ok
    rows.append({"n": g["n"], "trial": p["trial"], "id": g["id"], "examiner": g["grade"], "judge": j,
                 "judge_pass_votes": r["judge"].get("pass_votes"), "agree": ok, "seen_t1_reason": bool(g.get("seen_t1_reason"))})
both_pass = sum(1 for x in rows if x["examiner"] == x["judge"] == "pass")
both_fail = sum(1 for x in rows if x["examiner"] == x["judge"] == "fail")
n = len(rows)
po = agree / n
pe = ((sum(x["examiner"] == "pass" for x in rows) / n) * (sum(x["judge"] == "pass" for x in rows) / n)
      + (sum(x["examiner"] == "fail" for x in rows) / n) * (sum(x["judge"] == "fail" for x in rows) / n))
kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
unseen = [x for x in rows if not x["seen_t1_reason"]]
out = {"agree": agree, "of": n, "both_pass": both_pass, "both_fail": both_fail,
       "examiner_pass_judge_fail": [x["id"] for x in rows if x["examiner"] == "pass" and x["judge"] == "fail"],
       "examiner_fail_judge_pass": [x["id"] for x in rows if x["examiner"] == "fail" and x["judge"] == "pass"],
       "cohen_kappa": round(kappa, 3),
       "agree_on_picks_whose_t1_reason_was_not_seen": [sum(x["agree"] for x in unseen), len(unseen)],
       "rows": rows}
(HERE / "blind_agreement.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
for x in rows:
    print(f"{x['n']:>2} {x['trial']} {x['id']:<24} examiner {x['examiner']:<4} judge {x['judge']:<4} ({x['judge_pass_votes']} of 3 pass) {'agree' if x['agree'] else 'DIFFER'}")
print(f"agree {agree} of {n}; both pass {both_pass}, both fail {both_fail}; kappa {out['cohen_kappa']}; "
      f"on picks whose t1 reason was not seen: {out['agree_on_picks_whose_t1_reason_was_not_seen']}")
