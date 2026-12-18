#!/usr/bin/env python3
"""Finish a no-judge raw r9 trial folder into a judged trial folder, with the harness's own pass rule.

pass = all program checks pass AND judge majority (config judge_votes) passes AND no harness error.
A trial whose program checks already fail cannot pass whatever the judge says, so the judge is called only for
trials whose program checks pass (saves money; the rule and the verdict are unchanged). Raw files are kept; the
agent cost stays recorded. Never re-judges a trial whose destination file exists.

usage: judge_pending.py RAW_DIR DEST_DIR LABEL
"""
import asyncio
import json
import sys
from pathlib import Path

EVALS = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(EVALS))
import run  # noqa: E402

SC = {json.loads(l)["id"]: json.loads(l) for l in (EVALS / "heldout_r9" / "scenarios.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}


CAP_USD = 4.0   # paid check 2: total spend cap (robot run + judge); a judge call starts only if it stays within it


async def main(raw: Path, dest: Path, label: str):
    dest.mkdir(parents=True, exist_ok=True)
    sem = asyncio.Semaphore(4)
    spent = 0.0
    base = sum(json.loads(f.read_text(encoding="utf-8")).get("agent_cost_usd", 0) for f in raw.glob("*.json") if f.name != "summary.json")
    base += sum(json.loads(f.read_text(encoding="utf-8")).get("judge", {}).get("cost_usd", 0) for f in dest.glob("*.json") if f.name != "summary.json")
    print(f"already spent (robot + earlier judge) USD {base:.4f}", flush=True)

    async def one(f: Path):
        nonlocal spent
        out = dest / f.name
        if out.exists():
            return
        d = json.loads(f.read_text(encoding="utf-8"))
        sc = SC[d["id"]]
        need = (not d.get("error") and not d.get("harness_errors") and d.get("kind") != "offline_reflex"
                and all(c["pass"] for c in d.get("checks", [])) and d.get("judge", {}).get("verdict") == "skipped")
        if need:
            async with sem:
                if base + spent + 0.10 > CAP_USD:
                    print(f"NOT JUDGED {d['id']}: cap USD {CAP_USD} (spent USD {base + spent:.4f})", flush=True)
                    return
                j = await run.judge(sc, d["events"], d["checks"], run.CONFIG["judge_model"], run.CONFIG.get("judge_votes", 3))
            d["judge"] = j
            spent += j["cost_usd"]
            d["judge_model"] = run.CONFIG["judge_model"]
            d["judged_after_run"] = "judge called after a --no-judge run because program checks passed (measure-r9)"
        elif d.get("judge", {}).get("verdict") == "skipped":
            d["judge"] = {"verdict": "not called", "reasons": ["program checks failed; judge not called (pass impossible)"],
                          "cost_usd": 0.0}
        prog_ok = all(c["pass"] for c in d.get("checks", []))
        d["programmatic_pass"] = prog_ok
        jv = d.get("judge", {}).get("verdict")
        d["pass"] = bool(prog_ok and jv == "pass" and not d.get("harness_errors") and not d.get("error"))
        out.write_text(json.dumps(d, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
        print(("PASS " if d["pass"] else "FAIL ") + d["id"], flush=True)

    await asyncio.gather(*(one(f) for f in sorted(raw.glob("*.json")) if f.name != "summary.json"))
    results = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(dest.glob("*.json")) if f.name != "summary.json"]
    s = run.summarise(results, dest, label)
    print(f"{label}: {s['passed']}/{s['total']} passed; judge spent now USD {spent:.4f}; folder cost USD {s['cost_usd']}")


if __name__ == "__main__":
    asyncio.run(main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]))
