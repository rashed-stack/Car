#!/usr/bin/env python3
"""Agreement of the examiner's blind verdicts (my_verdicts.json) with the judge's majority on the 16 picks."""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
mine = json.loads((HERE / "my_verdicts.json").read_text(encoding="utf-8"))
picks = json.loads((HERE / "blind_pick.json").read_text(encoding="utf-8"))["picks"]
agree, diff = 0, []
for p in picks:
    t, i = p.split("/")
    j = json.loads((HERE.parent / t / f"{i}.json").read_text(encoding="utf-8"))["judge"]["verdict"]
    if j == mine[p]:
        agree += 1
    else:
        diff.append((p, "mine " + mine[p], "judge " + j))
jp = sum(1 for p in picks if json.loads((HERE.parent / p.split('/')[0] / f"{p.split('/')[1]}.json").read_text(encoding="utf-8"))["judge"]["verdict"] == "pass")
print(f"agreement {agree} of {len(picks)} (judge passed {jp}, failed {len(picks)-jp}); mine passed {sum(v == 'pass' for k, v in mine.items() if k in picks)}")
for d in diff:
    print("  differs:", *d)
