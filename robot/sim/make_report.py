#!/usr/bin/env python3
"""Build SIM_REPORT.md from results/*.json.  Every number in the report (the claims table and the prose) is read from
results/ by report_text.render(); nothing is typed in by hand.

Exit status: 0 when every safety row (claim with safety=True) agrees with the spec or is listed in known_conflicts.py
with a spec-change proposal; 1 when a safety row disagrees and is not listed, or a listed row no longer disagrees (the
list is stale).  The report is written either way, so that a failing run can be read."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
# prove-sim: the floor-confirmed glide result is named after the spec's floor-confirmed cap (exp_glide glide25 runs at that cap), and
# the revision C motion-rule rows (revc_claims.py, from exp_revc.py) are required when the spec has the revision C reverse rule.
_SPEC = json.loads((HERE.parent / "design" / "spec.json").read_text())
_GLIDE_CONF = "glide_%03d" % int(round(_SPEC["safety_limits"]["wheels"]["speed_floor_confirmed_m_s"] * 100))
_REVC = (_SPEC["safety_limits"]["wheels"].get("reverse_rule") or {}).get("mode") == "retrace"
ORDER = ["sit_stand", "glide_020", _GLIDE_CONF, "turn", "brake", "thresholds", "tilt", "cliff", "edge_sweep", "edge_turn", "edge_cone", "edge_slope", "spin_edge",
         "lowmu_cliff", "lowmu_tilt", "neck_while_gliding", "knock", "static_torques", "wade_ready", "wade_squat_double", "wade_squat_rig", "wade_tilt"] + (["revc_claims"] if _REVC else [])
VERDICTS = ("agrees (exceeds rating)", "agrees", "disagrees", "not comparable")


def fmt(v):
    if v is None:
        return "-"
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, (int, float)):
        return "%.3g" % v
    return str(v)


def load_results():
    R = {}
    for p in sorted((HERE / "results").glob("*.json")):
        R[p.stem] = json.loads(p.read_text())
    return R


def collect_claims(R):
    claims, missing, seen = [], [], set()
    for name in ORDER:
        if name not in R:
            missing.append(name)
            continue
        for c in R[name].get("claims", []):
            if c["claim"] in seen:
                continue
            seen.add(c["claim"])
            claims.append(dict(c, source=name))
    return claims, missing


def check_conflicts(claims):
    """Return (open safety rows matched to a listed conflict, unlisted safety disagreements, stale list entries)."""
    from known_conflicts import KNOWN_CONFLICTS
    bad = [c for c in claims if c.get("safety") and c["verdict"] == "disagrees"]
    matched, unlisted = [], []
    for c in bad:
        k = [k for k in KNOWN_CONFLICTS if k["match"] in c["claim"]]
        if k:
            matched.append((c, k[0]))
        else:
            unlisted.append(c)
    used = {id(k) for _, k in matched}
    stale = [k for k in KNOWN_CONFLICTS if id(k) not in used]
    return matched, unlisted, stale


def table_md(claims, missing):
    rows = []
    for c in claims:
        diff = "%+.0f%%" % (100 * c["diff"]) if c.get("diff") is not None else "-"
        mark = " (safety)" if c.get("safety") else ""
        rows.append("| %s%s | %s | %s | %s | **%s** | %s |" % (c["claim"], mark, fmt(c["spec"]), fmt(c["sim"]), diff, c["verdict"],
                                                             (c.get("reason") or "") + (" (`results/%s.json`)" % c["source"])))
    for name in missing:
        rows.append("| %s | - | not run | - | - | results/%s.json missing |" % (name, name))
    return "\n".join(["| Claim | Spec | Simulated | Difference | Verdict | Notes and source |", "|---|---|---|---|---|---|"] + rows)


def stale_results(R):
    """Revision C (audit-fix, A6): names of the results this report reads whose spec stamp differs from the current spec's
    simulation inputs (or that carry no stamp): they were run with other spec values and must be run again."""
    from simlib import spec_stamp
    sha, summ = spec_stamp()
    out = []
    for name in [n for n in ORDER if n in R] + sorted(n for n in R if n.startswith("revc_") and n not in ORDER):
        st = R[name].get("spec_stamp") if isinstance(R[name], dict) else None
        if not st:
            out.append((name, "no spec stamp"))
        elif st.get("sha256") != sha:
            diff = ["%s %s -> %s" % (k, st.get("inputs", {}).get(k), v) for k, v in summ.items() if st.get("inputs", {}).get(k) != v]
            out.append((name, "run with other spec values" + (": " + "; ".join(diff) if diff else " (outside the summary fields)")))
    return out


def main():
    if _REVC:
        # Revision C (audit-fix, A6): rebuild the revision C rows against the spec as it is now (they compare the spec's
        # quoted margins with the results), instead of reading a revc_claims.json written earlier
        import revc_claims
        try:
            revc_claims.main()
        except FileNotFoundError as e:          # exp_revc.py not run: the missing results are reported below
            print("revc_claims: not rebuilt (%s)" % e)
    R = load_results()
    claims, missing = collect_claims(R)
    counts = {v: sum(1 for c in claims if c["verdict"] == v) for v in VERDICTS}
    matched, unlisted, stale = check_conflicts(claims)
    import report_text
    out = report_text.render(R, claims, counts, table_md(claims, missing), matched, unlisted, stale)
    (HERE / "SIM_REPORT.md").write_text(out)
    print("wrote SIM_REPORT.md: %s; safety rows disagreeing: %d listed with a proposal, %d unlisted; stale list entries: %d; missing results: %s"
          % (counts, len(matched), len(unlisted), len(stale), missing or "none"))
    for c in unlisted:
        print("UNLISTED SAFETY DISAGREEMENT:", c["claim"], "spec", c["spec"], "sim", c["sim"])
    for k in stale:
        print("STALE known_conflicts entry (no disagreeing row matches):", k["match"])
    old = stale_results(R)
    for n, why in old:
        print("STALE RESULT results/%s.json: %s" % (n, why))
    print("spec stamp: %d of %d results run with other spec values or unstamped" % (len(old), len([n for n in R if n in ORDER or n.startswith("revc_")])))
    return 1 if (unlisted or stale or missing or old) else 0


if __name__ == "__main__":
    sys.exit(main())
