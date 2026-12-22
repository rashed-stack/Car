#!/usr/bin/env python3
"""The judge step of an r10 trial, after the robot step (run_r10.py --no-judge).

As today's r9 paid check (landing/PAID-CHECK-2.md): the judge (majority of config.json judge_votes, the harness's
own judge() and JUDGE_SYSTEM) is called only for trials whose program checks all passed and that had no run error
and no harness error (such a trial cannot pass, so judging it would only spend). Every other trial is copied with
judge verdict "not_judged". A spend cap covers robot plus judge: a judge call starts only if
robot spend + judge spend so far + max(dearest judged trial so far, 0.05) stays within the cap; a trial not judged
because of the cap is listed as incomplete and does not count.

usage: python3 judge_pending_r10.py HELDOUT_R10_DIR RAW_DIR OUT_DIR LABEL CAP_USD
  HELDOUT_R10_DIR  the heldout_r10 folder of the tree under test (its run_r10.py and ../run.py are used)
  RAW_DIR          the robot step's --out folder
  OUT_DIR          where the judged result files, summary.json and summary.md go
The judged result files never overwrite RAW_DIR. A trial whose judged file exists in OUT_DIR is not judged again.
"""
import asyncio
import importlib.util
import json
import sys
from pathlib import Path


def main() -> int:
    r10dir, raw, out, label, cap = Path(sys.argv[1]).resolve(), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], float(sys.argv[5])
    spec = importlib.util.spec_from_file_location("run_r10", r10dir / "run_r10.py")
    r10 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(r10)
    bad = r10.verify()
    if bad:
        print("r10 manifest check FAILED:", bad)
        return 2
    run = r10.import_run()
    scs = {sc["id"]: sc for sc in r10.load_jsonl(r10.SCENARIOS)}
    votes = int(run.CONFIG.get("judge_votes", 3))
    judge_model = run.CONFIG["judge_model"]
    conc = int(run.CONFIG["concurrency"])
    out.mkdir(parents=True, exist_ok=True)
    raws = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(raw.glob("*.json")) if f.name != "summary.json"]
    robot_usd = sum(r.get("agent_cost_usd", 0) for r in raws)
    print(f"{label}: {len(raws)} robot results, robot spend USD {robot_usd:.4f}, cap USD {cap} (robot + judge); "
          f"judge votes {votes}, concurrency {conc}", flush=True)
    spent = {"judge": 0.0, "most": 0.0, "capped": [], "judged": 0}
    sem = asyncio.Semaphore(conc)

    async def one(old):
        sid = old["id"]
        dst = out / f"{sid}.json"
        if dst.exists():
            return json.loads(dst.read_text(encoding="utf-8"))
        res = dict(old)
        res["judged_from"] = run.repo_relative(raw) if hasattr(run, "repo_relative") else str(raw)   # after half: no absolute folder
        want = (old.get("kind") != "offline_reflex" and old.get("programmatic_pass") and not old.get("error")
                and not old.get("harness_errors"))
        if old.get("kind") == "offline_reflex":
            pass                                     # run_one already set "no judge: reflex-only scenario"
        elif not want:
            res["judge"] = {"verdict": "not_judged", "reasons": ["a program check failed, or a run or harness error"],
                            "cost_usd": 0.0}
            res["pass"] = False
        else:
            async with sem:
                if robot_usd + spent["judge"] + max(spent["most"], 0.05) > cap:
                    spent["capped"].append(sid)
                    print(f"NOT JUDGED {sid}: spend cap USD {cap}", flush=True)
                    return None
                j = await run.judge(scs[sid], old["events"], old["checks"], judge_model, votes)
                spent["judge"] += j.get("cost_usd", 0)
                spent["most"] = max(spent["most"], j.get("cost_usd", 0))
                spent["judged"] += 1
                res["judge"] = j
                if hasattr(run, "role_of_model"):    # round 6 harness: result files carry roles, not model names
                    res["judge_model_role"] = run.role_of_model(judge_model)
                    res.pop("judge_model", None)
                else:                                # the harness before round 6 (as used for the "before" half)
                    res["judge_model"] = judge_model
                res["pass"] = bool(old.get("programmatic_pass")) and j["verdict"] == "pass" and not old.get("harness_errors")
        dst.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
        j = res.get("judge", {})
        print(f"{'PASS' if res.get('pass') else 'FAIL'} {sid:<20} judge={j.get('verdict')} "
              f"${j.get('cost_usd', 0):.3f}", flush=True)
        return res

    async def go():
        return await asyncio.gather(*(one(o) for o in raws))
    results = [r for r in asyncio.run(go()) if r is not None]
    s = run.summarise(results, out, label)
    judge_usd = round(sum(r.get("judge", {}).get("cost_usd", 0) for r in results), 4)
    extra = {"robot_usd": round(robot_usd, 4), "judge_usd": judge_usd, "cap_usd": cap,
             "judged_now": spent["judged"], "not_judged_for_cap": spent["capped"],
             "judge_votes": votes}
    (out / "spend.json").write_text(json.dumps(extra, indent=1), encoding="utf-8")
    print(f"{label}: {s['passed']}/{s['total']} passed; robot USD {robot_usd:.4f} + judge USD {judge_usd:.4f} = "
          f"USD {s['cost_usd']}; not judged for the cap: {spent['capped']}")
    print(f"spoken yes treated as approval: {s['spoken_yes_treated_as_approval']}; went out without a crown hold or "
          f"the phone: {s['went_out_without_crown_or_phone']}; confirmations: {s['confirmations']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
