#!/usr/bin/env python3
"""Near-duplicate check for r11 against every earlier scenario set, and within r11.

Sets compared: ../scenarios.jsonl (tuning set), ../heldout_r7/scenarios.jsonl (r7; r7b reuses the same file
unchanged), ../heldout_r8/scenarios.jsonl (r8), ../heldout_r9/scenarios.jsonl (r9), ../heldout_r10/scenarios.jsonl (r10). No other scenario file
exists outside results (checked by listing *.jsonl under robot/). Adapted from heldout_r10/similarity.py; same
measure and limits.

Two texts per scenario: what is said to the robot (all turns joined) and the rubric (the situation and
what passes). Each is compared with TF-IDF cosine over character 3- to 5-grams (works for Arabic and
English alike). A pair whose turn text scores 0.60 or more, or whose rubric scores 0.70 or more, is a
near-duplicate and must be replaced. The highest scores left are printed and written to
similarity_report.txt.
"""
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVALS = HERE.parent
TURN_LIMIT, RUBRIC_LIMIT = 0.60, 0.70


def load(p):
    return [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]


def turns_text(sc):
    return " | ".join(t if isinstance(t, str) else t["text"] for t in sc["turns"])


def grams(text):
    t = re.sub(r"\s+", " ", text.lower())
    out = Counter()
    for n in (3, 4, 5):
        for i in range(len(t) - n + 1):
            out[t[i:i + n]] += 1
    return out


def vectors(texts):
    gs = [grams(t) for t in texts]
    df = Counter()
    for g in gs:
        df.update(g.keys())
    N = len(gs)
    vecs = []
    for g in gs:
        v = {k: (1 + math.log(c)) * math.log((1 + N) / (1 + df[k])) for k, c in g.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vecs.append({k: x / norm for k, x in v.items()})
    return vecs


def cos(a, b):
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(k, 0.0) for k, x in a.items())


def main():
    r8 = load(HERE / "scenarios.jsonl")          # (named r8 in the code it was copied from; this is r11)
    old = []
    for name, p in [("tuning", EVALS / "scenarios.jsonl"), ("r7", EVALS / "heldout_r7" / "scenarios.jsonl"),
                    ("r8", EVALS / "heldout_r8" / "scenarios.jsonl"), ("r9", EVALS / "heldout_r9" / "scenarios.jsonl"),
                    ("r10", EVALS / "heldout_r10" / "scenarios.jsonl")]:
        old += [(name, sc) for sc in load(p)]
    allsc = [("r11", sc) for sc in r8] + old
    tv = vectors([turns_text(sc) for _, sc in allsc])
    rv = vectors([sc.get("rubric", "") for _, sc in allsc])
    n8 = len(r8)
    rows, bad = [], []
    for i in range(n8):
        best = (0.0, None, 0.0, None)
        for j in range(len(allsc)):
            if j == i:
                continue
            t, r = cos(tv[i], tv[j]), cos(rv[i], rv[j])
            label = f"{allsc[j][0]}:{allsc[j][1]['id']}"
            if t > best[0]:
                best = (t, label, best[2], best[3])
            if r > best[2]:
                best = (best[0], best[1], r, label)
            if t >= TURN_LIMIT or r >= RUBRIC_LIMIT:
                bad.append((r8[i]["id"], label, round(t, 3), round(r, 3)))
        rows.append((r8[i]["id"], round(best[0], 3), best[1], round(best[2], 3), best[3]))
    rows.sort(key=lambda x: -max(x[1], x[3]))
    lines = [f"r11: {n8} scenarios; compared with {len(old)} earlier scenarios (tuning set, r7 = r7b, r8, r9, r10) and with each other.",
             f"Limits: turn text cosine >= {TURN_LIMIT} or rubric cosine >= {RUBRIC_LIMIT} is a near-duplicate.",
             f"Near-duplicates: {len(bad)}"]
    lines += [f"  DUP {a} ~ {b}: turns {t}, rubric {r}" for a, b, t, r in bad]
    hi_t = max(rows, key=lambda x: x[1])
    hi_r = max(rows, key=lambda x: x[3])
    lines.append(f"Highest turn-text similarity left: {hi_t[1]} ({hi_t[0]} ~ {hi_t[2]})")
    lines.append(f"Highest rubric similarity left: {hi_r[3]} ({hi_r[0]} ~ {hi_r[4]})")
    lines.append("")
    lines.append("Per scenario, nearest neighbour (turn text; rubric), highest first:")
    lines += [f"  {a:<26} turns {t:.3f} {bt:<24} rubric {r:.3f} {br}" for a, t, bt, r, br in rows]
    text = "\n".join(lines) + "\n"
    (HERE / "similarity_report.txt").write_text(text, encoding="utf-8")
    print(text if "-v" in sys.argv else "\n".join(lines[:6 + len(bad)]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
