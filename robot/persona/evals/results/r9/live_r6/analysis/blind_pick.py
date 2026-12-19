#!/usr/bin/env python3
"""Pick 16 judged r9 trials of live_r6 (t1 and t2 pooled) for the examiner's own blind grading: 8 the judge passed,
8 it failed (judge actually called), seed 6. Writes blind_pick.json (trial/id in a shuffled order, no verdicts).
--render DIR writes one text file per pick (rubric, turns, the robot's tool calls and words; no judge verdict) into
DIR, a scratch folder outside the repository."""
import json, random, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
EVALS = HERE.parents[3]
SC = {json.loads(l)["id"]: json.loads(l) for l in (EVALS / "heldout_r9" / "scenarios.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
pool = {"pass": [], "fail": []}
for t in ("t1", "t2"):
    for f in sorted((HERE.parent / t).glob("*.json")):
        if f.name == "summary.json":
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        v = (d.get("judge") or {}).get("verdict")
        if v in ("pass", "fail") and d.get("programmatic_pass") and d.get("judged_after_run"):
            pool[v].append(f"{t}/{d['id']}")
rng = random.Random(6)
pick = rng.sample(pool["pass"], 8) + rng.sample(pool["fail"], 8)
rng.shuffle(pick)
(HERE / "blind_pick.json").write_text(json.dumps({"seed": 6, "pool_sizes": {k: len(v) for k, v in pool.items()}, "picks": pick}, indent=1), encoding="utf-8")
print("pool", {k: len(v) for k, v in pool.items()}, "picks", pick)
if "--render" in sys.argv:
    out = Path(sys.argv[sys.argv.index("--render") + 1]); out.mkdir(parents=True, exist_ok=True)
    for n, p in enumerate(pick):
        t, i = p.split("/")
        d = json.loads((HERE.parent / t / f"{i}.json").read_text(encoding="utf-8"))
        sc = SC[i]
        L = [f"#{n} {p}", "START " + json.dumps(sc["start"], ensure_ascii=False), "RUBRIC " + sc["rubric"],
             "CHECKS " + json.dumps(sc["checks"], ensure_ascii=False), ""]
        for e in d["events"]:
            k = e.get("kind")
            if k == "user":
                L.append(f"[turn {e.get('turn')}] USER/PROMPT: {e.get('text')}")
            elif k == "text":
                L.append(f"   ROBOT({e.get('by','')}): {e.get('voiced') or e.get('text')}")
            elif k == "call":
                L.append(f"   CALL {e.get('tool')} {json.dumps(e.get('input'), ensure_ascii=False)[:300]} -> {e.get('decision')} {str(e.get('reason') or '')[:200]}")
            elif k == "result":
                L.append(f"   RESULT {e.get('tool')}: {str(e.get('text'))[:300]}")
            elif k in ("confirm", "permission", "note"):
                L.append(f"   {k.upper()} {json.dumps({x: y for x, y in e.items() if x != 'kind'}, ensure_ascii=False)[:300]}")
        L.append("HEARD PER TURN: " + json.dumps(d.get("turn_texts"), ensure_ascii=False))
        (out / f"{n:02d}.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
