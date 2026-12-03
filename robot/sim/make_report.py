#!/usr/bin/env python3
"""Build SIM_REPORT.md from results/*.json (the claims table) and the findings text in
report_text.py (written by hand after reading the results).  Run after the experiments."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORDER = ["sit_stand", "glide_020", "glide_025", "turn", "brake", "thresholds", "tilt", "cliff", "spin_edge", "lowmu_cliff", "lowmu_tilt", "neck_while_gliding", "knock",
         "static_torques", "wade_ready", "wade_squat_double", "wade_squat_rig", "wade_tilt"]


def fmt(v):
    if v is None:
        return "-"
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, (int, float)):
        return "%.3g" % v
    return str(v)


def main():
    rows = []
    seen = set()
    for name in ORDER:
        p = HERE / "results" / (name + ".json")
        if not p.exists():
            rows.append("| %s | - | not run | - | - | results/%s.json missing |" % (name, name))
            continue
        for c in json.loads(p.read_text()).get("claims", []):
            key = c["claim"]
            if key in seen:
                continue
            seen.add(key)
            diff = "%+.0f%%" % (100 * c["diff"]) if c.get("diff") is not None else "-"
            rows.append("| %s | %s | %s | %s | **%s** | %s |" % (c["claim"], fmt(c["spec"]), fmt(c["sim"]), diff, c["verdict"],
                                                                (c.get("reason") or "") + (" (`results/%s.json`)" % name)))
    table = "\n".join(["| Claim | Spec | Simulated | Difference | Verdict | Notes and source |", "|---|---|---|---|---|---|"] + rows)
    counts = {}
    for r in rows:
        for v in ("agrees (exceeds rating)", "agrees", "disagrees", "not comparable"):
            if "**%s**" % v in r:
                counts[v] = counts.get(v, 0) + 1
                break
    from report_text import TEXT as text
    out = text.replace("{{TABLE}}", table).replace("{{COUNTS}}", ", ".join("%d %s" % (n, k) for k, n in counts.items()))
    (HERE / "SIM_REPORT.md").write_text(out)
    print("wrote SIM_REPORT.md:", counts)


if __name__ == "__main__":
    main()
