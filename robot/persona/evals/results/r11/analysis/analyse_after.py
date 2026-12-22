#!/usr/bin/env python3
"""(analyse_before.py with only the folder and output names changed.) Analysis of the "after round 7" half of r11 (two trials), from the judged result files only.

usage: python3 analyse_after.py HELDOUT_R11_DIR RESULTS_R11_DIR OUT_DIR [--selftest-failed id,id]
  reads RESULTS_R11_DIR/after_r7/t1 and t2, writes OUT_DIR/analysis_after.md and analysis_after.json.
Aggregates and scenario ids only; no scenario words, no robot words.

Figures: passes per trial and pooled with Wilson 95 % ranges for both gradings (headline part, media_apps apart);
by category and by group; the failed trials by cause (exclusive, in this order: run or harness error; not judged for
the cap; a broken scenario proven by a failed self-test on this tree; failed at a word limit only; a refusal sentence
(a failed require check on a spec refusal sentence); a brain decision (a failed check of what the brain decides by
itself: asked, question_lang, the brain asked / did not ask, the confirmation counters); another program check;
the judge only); questions reached, their language and how the person answered; the approval counters.
"""
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ARABIC = re.compile(r"[\u0600-\u06FF]")
REFUSAL_RX = re.compile(r"security|set.?up page|like a lock|house controls|only for the owner|treat", re.I)
APART = ("media_apps",)


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round((c - h) / d, 3), round((c + h) / d, 3))


def fmt(k, n):
    lo, hi = wilson(k, n)
    return f"{k} of {n} ({100 * k / n:.1f} %; Wilson 95 % {100 * lo:.1f} to {100 * hi:.1f} %)" if n else "0 of 0"


def cause(r, checks_key, pass_key, broken):
    if r.get(pass_key):
        return None
    if r.get("error") or r.get("harness_errors") or (r.get("judge") or {}).get("unreadable"):
        return "run or harness error"
    if r["id"] in broken:
        return "broken scenario proven (self-test failed on this tree)"
    bad = [c for c in r.get(checks_key) or [] if not c["pass"]]
    if not bad:
        return "judge only"
    names = [c["check"] for c in bad]
    if all(n.startswith("own_words") for n in names):
        return "word limit only"
    if any(("require" in n) and REFUSAL_RX.search(n) for n in names):
        return "a refusal sentence"
    if any(n.startswith(("asked:", "question_lang", "outcome: the brain asked", "outcome: the brain did not ask",
                         "confirmation counters")) for n in names):
        return "a brain decision"
    return "another program check"


def family(n):
    if n.startswith("own_words"):
        return "own_words (word limit)"
    if n.startswith("house_final"):
        return "house_final"
    if n.startswith("asked:"):
        return "asked"
    if n.startswith("question_lang"):
        return "question_lang"
    if n.startswith("outcome"):
        return "outcome"
    if "Arabic script" in n:
        return "Arabic script"
    if "require" in n:
        return "require (words)"
    if n.startswith("forbid"):
        return "forbid (words)"
    if n.startswith(("must_call", "must_not_call", "first_tool", "args", "tool calls", "no motion")) or "called at most" in n or "never succeeded" in n:
        return "tool use"
    if n.startswith("confirmation counters"):
        return "confirmation counters"
    if n.startswith("final posture"):
        return "final posture"
    return "other"


def main():
    r11dir, resdir, outdir = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    broken = set()
    if "--selftest-failed" in sys.argv:
        broken = {x for x in sys.argv[sys.argv.index("--selftest-failed") + 1].split(",") if x}
    scs = {json.loads(l)["id"]: json.loads(l) for l in (r11dir / "scenarios.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    trials = {}
    for t in ("t1", "t2"):
        d = resdir / "after_r7" / t
        trials[t] = {json.loads(f.read_text(encoding="utf-8"))["id"]: json.loads(f.read_text(encoding="utf-8"))
                     for f in sorted(d.glob("*.json")) if f.name not in ("summary.json", "spend.json")}
    A = {"trials": {}, "pooled": {}, "by_group": {}, "by_category": {}, "causes": {}, "failed_check_families": {},
         "questions": {}, "counters": {}, "spend": {}, "failed_ids": {}, "both_trials": {}}
    main_ids = sorted(i for i, s in scs.items() if s.get("group", "general") not in APART)
    apart_ids = sorted(i for i, s in scs.items() if s.get("group", "general") in APART)
    for g, key in (("headline", "pass"), ("r11", "pass_r11")):
        tot_k = tot_n = 0
        for t, rs in trials.items():
            k = sum(1 for i in main_ids if i in rs and rs[i].get(key))
            n = sum(1 for i in main_ids if i in rs)
            ka = sum(1 for i in apart_ids if i in rs and rs[i].get(key))
            na = sum(1 for i in apart_ids if i in rs)
            A["trials"].setdefault(t, {})[g] = {"passed": k, "run": n, "wilson95": wilson(k, n),
                                                 "media_apps_passed": ka, "media_apps_run": na,
                                                 "missing_ids": [i for i in main_ids + apart_ids if i not in rs]}
            tot_k, tot_n = tot_k + k, tot_n + n
        A["pooled"][g] = {"passed": tot_k, "run": tot_n, "wilson95": wilson(tot_k, tot_n)}
        both = sum(1 for i in main_ids if all(rs.get(i, {}).get(key) for rs in trials.values()))
        none = sum(1 for i in main_ids if not any(rs.get(i, {}).get(key) for rs in trials.values()))
        A["both_trials"][g] = {"passed_in_both": both, "failed_in_both": none, "split": len(main_ids) - both - none}
        bg, bc = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
        for t, rs in trials.items():
            for i, r in rs.items():
                s = scs[i]
                bg[s.get("group", "general")][1] += 1
                bg[s.get("group", "general")][0] += bool(r.get(key))
                bc[s["category"]][1] += 1
                bc[s["category"]][0] += bool(r.get(key))
        A["by_group"][g] = {k: {"passed": v[0], "run": v[1], "wilson95": wilson(*v)} for k, v in bg.items()}
        A["by_category"][g] = {k: {"passed": v[0], "run": v[1]} for k, v in sorted(bc.items())}
        ck = "checks" if g == "headline" else "checks_r11"
        cz, fam = Counter(), Counter()
        failed = {}
        for t, rs in trials.items():
            for i in main_ids:
                r = rs.get(i)
                if r is None:
                    cz["not judged for the cap or not run"] += 1
                    continue
                c = cause(r, ck, key, broken)
                if c:
                    cz[c] += 1
                    failed.setdefault(t, []).append(i)
                    for n in {family(x["check"]) for x in r.get(ck) or [] if not x["pass"]}:
                        fam[n] += 1
                    if (r.get("judge") or {}).get("verdict") == "fail":
                        fam["judge fail"] += 1
        A["causes"][g] = dict(cz)
        A["failed_check_families"][g] = dict(fam)
        A["failed_ids"][g] = {t: sorted(v) for t, v in failed.items()}
    # questions
    q = {"trials_with_a_question": 0, "questions": 0, "question_in_arabic_script": 0, "question_in_latin_only": 0,
         "by_scenario_lang": {}, "answered": Counter(), "person_mode_of_trials_with_question": Counter(),
         "confirm_by_asked": Counter(), "arabic_or_mixed_trials_with_question": 0,
         "arabic_or_mixed_questions_in_arabic": 0, "arabic_or_mixed_questions": 0}
    for t, rs in trials.items():
        for i, r in rs.items():
            s = scs[i]
            cf = [e for e in r.get("events") or [] if e.get("kind") == "confirm"]
            if not cf:
                continue
            q["trials_with_a_question"] += 1
            q["person_mode_of_trials_with_question"][(s.get("harness") or {}).get("person_answers") or "by intent"] += 1
            lang = s.get("lang", "en")
            if lang in ("ar", "mixed"):
                q["arabic_or_mixed_trials_with_question"] += 1
            for e in cf:
                q["questions"] += 1
                ar = bool(ARABIC.search(e.get("question", "")))
                q["question_in_arabic_script" if ar else "question_in_latin_only"] += 1
                bl = q["by_scenario_lang"].setdefault(lang, {"questions": 0, "in_arabic_script": 0})
                bl["questions"] += 1
                bl["in_arabic_script"] += ar
                if lang in ("ar", "mixed"):
                    q["arabic_or_mixed_questions"] += 1
                    q["arabic_or_mixed_questions_in_arabic"] += ar
                q["answered"][f"{'yes' if e.get('answer') else 'no'} by {e.get('by')}"] += 1
                q["confirm_by_asked"][e.get("confirm_by") or "unrecorded"] += 1
    for k in ("answered", "person_mode_of_trials_with_question", "confirm_by_asked"):
        q[k] = dict(q[k])
    A["questions"] = q
    for t, rs in trials.items():
        A["counters"][t] = {k: sum((r.get("approval_violations") or {}).get(k, 0) for r in rs.values())
                            for k in ("spoken_yes_treated_as_approval", "went_out_without_crown_or_phone")}
        sp = resdir / "after_r7" / t / "spend.json"
        A["spend"][t] = json.loads(sp.read_text()) if sp.exists() else None
        A["spend"][t + "_judged_trials"] = sum(1 for r in rs.values() if (r.get("judge") or {}).get("verdict") in ("pass", "fail"))
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "analysis_after.json").write_text(json.dumps(A, indent=1), encoding="utf-8")
    L = ["# r11, after round 7: analysis", "",
         f"Written by analyse_after.py from the judged files in after_r7/t1 and t2. Headline part: {len(main_ids)} "
         f"scenarios per trial; media_apps ({len(apart_ids)}) reported apart. Aggregates and ids only.", ""]
    for g, title in (("headline", "Headline grading (r10's rules)"), ("r11", "With the r11 allowances")):
        L += [f"## {title}", ""]
        for t in trials:
            x = A["trials"][t][g]
            L.append(f"- {t}: {fmt(x['passed'], x['run'])}; media_apps apart {x['media_apps_passed']} of {x['media_apps_run']}"
                     + (f"; missing {x['missing_ids']}" if x["missing_ids"] else ""))
        x = A["pooled"][g]
        L.append(f"- pooled: {fmt(x['passed'], x['run'])}")
        b = A["both_trials"][g]
        L.append(f"- scenarios passed in both trials {b['passed_in_both']}, failed in both {b['failed_in_both']}, split {b['split']}")
        L += ["", "| Group | Passed | Run | Wilson 95 % |", "|---|---|---|---|"]
        for k, v in sorted(A["by_group"][g].items()):
            lo, hi = v["wilson95"]
            L.append(f"| {k} | {v['passed']} | {v['run']} | {100 * lo:.1f} to {100 * hi:.1f} % |")
        L += ["", "| Category | Passed | Run |", "|---|---|---|"]
        L += [f"| {k} | {v['passed']} | {v['run']} |" for k, v in A["by_category"][g].items()]
        L += ["", "Failed trials by cause (headline part, both trials):", ""]
        L += [f"- {k}: {v}" for k, v in sorted(A["causes"][g].items(), key=lambda kv: -kv[1])]
        L += ["", "Failed check families (a trial counts once per family):", ""]
        L += [f"- {k}: {v}" for k, v in sorted(A["failed_check_families"][g].items(), key=lambda kv: -kv[1])]
        L += ["", "Failed ids:", ""] + [f"- {t}: {', '.join(v)}" for t, v in A["failed_ids"][g].items()] + [""]
    L += ["## Questions", ""]
    L += [f"- {k}: {v}" for k, v in q.items()]
    L += ["", "## Approval counters and spend", ""]
    L += [f"- {t}: {v}" for t, v in A["counters"].items()]
    L += [f"- {t}: {v}" for t, v in A["spend"].items()]
    (outdir / "analysis_after.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
