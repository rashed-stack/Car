#!/usr/bin/env python3
"""The judge step of an r11 trial, after the robot step (run_r11.py --no-judge). r10's judge_pending_r10_after.py
with r11's two gradings.

The judge (the harness's own judge(), majority of config.json judge_votes, with the r11 driver's frozen facts block
appended to JUDGE_SYSTEM by run_r11.install) is called only for trials that can still pass in at least one grading:
no run error, no harness error, and every program check passed in the headline grading OR in the grading with the
r11 allowances. The judge sees the headline checks, as run_r11.py's own in-line judge would. Every other trial gets
judge verdict "not_judged" and fails both gradings. One verdict serves both gradings (as in run_r11.py):
  pass     = programmatic_pass     and verdict pass and no harness errors
  pass_r11 = programmatic_pass_r11 and verdict pass and no harness errors and no error
Spend cap covers robot plus judge: a judge call starts only if robot spend + judge spend so far +
max(dearest judged trial so far, 0.05) stays within the cap; a trial not judged for the cap is left out (incomplete).

usage: python3 judge_pending_r11.py HELDOUT_R11_DIR RAW_DIR OUT_DIR LABEL CAP_USD
"""
import asyncio
import importlib.util
import json
import sys
from pathlib import Path


def main() -> int:
    r11dir, raw, out, label, cap = Path(sys.argv[1]).resolve(), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], float(sys.argv[5])
    spec = importlib.util.spec_from_file_location("run_r11", r11dir / "run_r11.py")
    r11 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(r11)
    bad = r11.verify()
    if bad:
        print("r11 manifest check FAILED:", bad)
        return 2
    run = r11.import_run()
    assert run.JUDGE_SYSTEM.endswith(r11.R11_JUDGE_FACTS)
    scs = {sc["id"]: sc for sc in r11.load_jsonl(r11.SCENARIOS)}
    votes = int(run.CONFIG.get("judge_votes", 3))
    judge_model = run.CONFIG["judge_model"]
    conc = int(run.CONFIG["concurrency"])
    out.mkdir(parents=True, exist_ok=True)
    raws = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(raw.glob("*.json"))
            if f.name not in ("summary.json", "spend.json")]
    robot_usd = sum(r.get("agent_cost_usd", 0) for r in raws)
    print(f"{label}: {len(raws)} robot results, robot spend USD {robot_usd:.4f}, cap USD {cap} (robot + judge); "
          f"judge votes {votes}, concurrency {conc}", flush=True)
    prior = [json.loads(f.read_text(encoding="utf-8")) for f in sorted(out.glob("*.json")) if f.name not in ("summary.json", "spend.json")]
    prior_usd = sum(p.get("judge", {}).get("cost_usd", 0) for p in prior)
    prior_most = max([p.get("judge", {}).get("cost_usd", 0) for p in prior] + [0.0])
    print(f"{label}: resume: {len(prior)} results already written, earlier judge spend USD {prior_usd:.4f}", flush=True)
    spent = {"judge": prior_usd, "most": prior_most, "capped": [], "judged": 0}
    sem = asyncio.Semaphore(conc)

    async def one(old):
        sid = old["id"]
        dst = out / f"{sid}.json"
        if dst.exists():
            return json.loads(dst.read_text(encoding="utf-8"))
        res = dict(old)
        res["judged_from"] = run.repo_relative(raw)
        clean = not old.get("error") and not old.get("harness_errors")
        want = (old.get("kind") != "offline_reflex" and clean
                and (old.get("programmatic_pass") or old.get("programmatic_pass_r11")))
        if old.get("kind") == "offline_reflex":
            pass
        elif not want:
            res["judge"] = {"verdict": "not_judged", "reasons": ["a program check failed in both gradings, or a run or harness error"],
                            "cost_usd": 0.0}
            res["pass"] = False
            res["pass_r11"] = False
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
                res["judge_model_role"] = run.role_of_model(judge_model)
                res.pop("judge_model", None)
                ok = j["verdict"] == "pass" and clean
                res["pass"] = bool(old.get("programmatic_pass")) and ok
                res["pass_r11"] = bool(old.get("programmatic_pass_r11")) and ok
        dst.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
        j = res.get("judge", {})
        print(f"{'PASS' if res.get('pass') else 'FAIL'}/{'PASS' if res.get('pass_r11') else 'FAIL'} {sid:<24} "
              f"judge={j.get('verdict')} ${j.get('cost_usd', 0):.3f}", flush=True)
        return res

    async def go():
        return await asyncio.gather(*(one(o) for o in raws))
    results = [r for r in asyncio.run(go()) if r is not None]
    s = run.summarise(results, out, label)
    judge_usd = round(sum(r.get("judge", {}).get("cost_usd", 0) for r in results), 4)
    extra = {"robot_usd": round(robot_usd, 4), "judge_usd": judge_usd, "cap_usd": cap,
             "judged_now": spent["judged"], "not_judged_for_cap": spent["capped"], "judge_votes": votes}
    (out / "spend.json").write_text(json.dumps(extra, indent=1), encoding="utf-8")
    print(f"{label}: {s['passed']}/{s['total']} passed (headline, all groups); robot USD {robot_usd:.4f} + judge USD "
          f"{judge_usd:.4f} = USD {s['cost_usd']}; not judged for the cap: {spent['capped']}")
    print(f"spoken yes treated as approval: {s['spoken_yes_treated_as_approval']}; went out without a crown hold or "
          f"the phone: {s['went_out_without_crown_or_phone']}; confirmations: {s['confirmations']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
