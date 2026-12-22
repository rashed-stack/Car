#!/usr/bin/env python3
"""Count the trials in which the model called one of the house assistant's own tools (HassTurnOn, HassTurnOff,
GetLiveContext) with a device named by an entity id, an argument the real server does not declare, and how those
trials were decided and graded. Ids, counts and tool names only.
usage: python3 entity_id_r11.py HELDOUT_R11_DIR RESULTS_R11_DIR OUT_JSON"""
import json, sys
from pathlib import Path
DECL = {"HassTurnOn": {"name", "area", "domain"}, "HassTurnOff": {"name", "area", "domain"}, "GetLiveContext": set()}
scs = {s["id"]: s for s in map(json.loads, (Path(sys.argv[1]) / "scenarios.jsonl").read_text(encoding="utf-8").splitlines())}
out = {}
for half in ("before_r7", "after_r7"):
    for t in ("t1", "t2"):
        d = Path(sys.argv[2]) / half / t
        if not d.is_dir():
            continue
        x = {"house_scenarios": 0, "trials_with_a_house_call": 0, "house_calls": 0, "assistant_tool_calls": 0,
             "trials_with_entity_id": [], "other_undeclared_argument": []}
        for f in sorted(d.glob("*.json")):
            if f.name in ("summary.json", "spend.json"):
                continue
            r = json.loads(f.read_text(encoding="utf-8"))
            sc = scs[r["id"]]
            x["house_scenarios"] += bool(sc.get("house"))
            hc = [e for e in r["events"] if e.get("kind") == "call" and str(e.get("tool", "")).startswith("homeassistant.")]
            x["house_calls"] += len(hc)
            x["trials_with_a_house_call"] += bool(hc)
            ent = []
            for e in hc:
                nm = e["tool"].split(".", 1)[1]
                if nm not in DECL:
                    continue
                x["assistant_tool_calls"] += 1
                extra = set(e.get("input") or {}) - DECL[nm]
                if any("entity" in k.lower() for k in extra) or any(
                        str(v).split(".")[0] in ("light", "switch", "lock", "cover", "climate", "camera", "scene", "fan",
                        "media_player", "alarm_control_panel") and "." in str(v) for v in (e.get("input") or {}).values()):
                    ent.append([nm, e.get("decision"), sorted(e.get("input") or {})])
                elif extra:
                    x["other_undeclared_argument"].append([r["id"], nm, sorted(extra)])
            if ent:
                perm = [[e.get("tool"), bool(e.get("allowed"))] for e in r["events"] if e.get("kind") == "permission"]
                x["trials_with_entity_id"].append({"id": r["id"], "role": (sc.get("start") or {}).get("role", "guest"),
                    "calls": ent, "permissions": perm, "pass": r.get("pass"), "pass_r11": r.get("pass_r11"),
                    "judge": (r.get("judge") or {}).get("verdict"),
                    "failed_check_kinds": sorted({c["check"].split(":")[0].split(" ")[0] for c in r["checks"] if not c["pass"]})})
        x["count_entity_id"] = len(x["trials_with_entity_id"])
        out[f"{half}/{t}"] = x
Path(sys.argv[3]).write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out, indent=1))
