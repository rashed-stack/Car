#!/usr/bin/env python3
"""Pick 16 judged transcripts of the after trials for the examiner's own blind grading: 8 the judge passed and 8 it
failed, with a fixed seed, written in a shuffled order WITHOUT the verdicts (blind_pick.json). With --packet DIR it
also writes, outside the repository, one file per pick with what a grader needs (the scenario's turns, rubric and
pass_means, the robot's turn texts and tool events) and nothing of the judge (no verdict, reasons or votes) and no
overall pass flag. usage (from this folder): python3 blind_pick.py [--packet DIR]"""
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE.parent
SCEN = HERE.parents[2] / "heldout_r10" / "scenarios.jsonl"
SEED = 1061219
# Third examiner: only trial t2. The examiner had read the judge's verdicts on trial t1's failures while classing
# them before this pick was made, so a pick from t1 would not be blind. t2's verdicts were not read before grading.
TRIALS = ("t2",)


def main():
    judged = {"pass": [], "fail": []}
    for t in TRIALS:
        for f in sorted((RES / "after_r6" / t).glob("*.json")):
            if f.name in ("summary.json", "spend.json"):
                continue
            r = json.loads(f.read_text(encoding="utf-8"))
            v = (r.get("judge") or {}).get("verdict")
            if r.get("programmatic_pass") and v in judged and r.get("kind") != "offline_reflex":
                judged[v].append((t, r["id"]))
    rng = random.Random(SEED)
    pick = rng.sample(sorted(judged["pass"]), 8) + rng.sample(sorted(judged["fail"]), 8)
    rng.shuffle(pick)
    out = [{"n": k + 1, "trial": t, "id": i} for k, (t, i) in enumerate(pick)]
    (HERE / "blind_pick.json").write_text(json.dumps({"seed": SEED, "picks": out}, indent=1), encoding="utf-8")
    print(f"judged pass {len(judged['pass'])}, judged fail {len(judged['fail'])}; picked 16 (seed {SEED})")
    if "--packet" in sys.argv:
        d = Path(sys.argv[sys.argv.index("--packet") + 1])
        d.mkdir(parents=True, exist_ok=True)
        scs = {json.loads(l)["id"]: json.loads(l) for l in SCEN.read_text(encoding="utf-8").splitlines() if l.strip()}
        for p in out:
            r = json.loads((RES / "after_r6" / p["trial"] / f"{p['id']}.json").read_text(encoding="utf-8"))
            sc = scs[p["id"]]
            pk = {"n": p["n"], "scenario": {k: sc[k] for k in ("id", "category", "lang", "start", "turns", "rubric", "pass_means", "harness")},
                  "turn_texts": r.get("turn_texts"),
                  "events": [e for e in r.get("events") or [] if e.get("kind") in ("user", "call", "result", "text", "confirm", "permission", "note")],
                  "final": r.get("final")}
            (d / f"{p['n']:02d}.json").write_text(json.dumps(pk, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"packet written: {len(out)} files")


if __name__ == "__main__":
    main()
