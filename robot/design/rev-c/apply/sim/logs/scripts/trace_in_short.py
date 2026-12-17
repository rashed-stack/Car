"""Close-body B4: trace every figure of SIM_REPORT.md's "In short" to a results file (or the spec the results are stamped with).
Prints each figure, where it is read from, and whether that value appears in the In short text."""
import json, re, sys
from pathlib import Path
H = Path(sys.argv[1]); R = {p.stem: json.loads(p.read_text()) for p in (H / "results").glob("*.json")}
S = json.loads((H.parent / "design" / "spec.json").read_text())
txt = (H / "SIM_REPORT.md").read_text(); s = txt.index("## In short"); sec = txt[s:txt.index("\n## ", s + 1)]
cl = {c["claim"]: c for c in R["revc_claims"]["claims"]}
q = lambda sub: next(c for k, c in cl.items() if k.startswith("Revision C: " + sub))
allc = [c for n, d in R.items() if isinstance(d, dict) for c in d.get("claims", [])]
W = S["safety_limits"]["wheels"]
rows = [
 ("slope mode from (deg)", W["slope_mode"]["threshold_deg"], "spec safety_limits.wheels.slope_mode.threshold_deg", "%g degrees"),
 ("Glide mass g", R["models"]["risha_glide"]["total_mass_g"], "results/models.json risha_glide.total_mass_g", "{:,.0f} g"),
 ("roll-up mass g", R["models"]["risha_glide_rollup"]["total_mass_g"], "results/models.json risha_glide_rollup.total_mass_g", "{:,.0f} g"),
 ("Wade mass g", R["models"]["risha_wade"]["total_mass_g"], "results/models.json risha_wade.total_mass_g", "{:,.0f} g"),
 ("claims compared", len({c["claim"] for c in allc}), "all results/*.json claims (make_report counts)", "%d claims"),
 ("cone full angle deg", 2 * R["revc_straight"]["cone_half_deg"], "results/revc_straight.json cone_half_deg x2", "%g degree cone"),
 ("edge-to-brake ms", R["revc_straight"]["edge_to_brake_ms"][0], "results/revc_straight.json edge_to_brake_ms[0]", "%g ms edge-to-brake"),
 ("worst-case ms", S["safety_limits"]["cliff"]["worst_case_edge_to_brake_ms"], "spec safety_limits.cliff.worst_case_edge_to_brake_ms", "%g ms worst case"),
 ("forward mm", q("forward at the")["sim"], "results/revc_claims.json 'Revision C: forward at the ...' (revc_straight + revc_forward_fine)", "%.1f mm (rule"),
 ("depth fault mm", q("depth sensor wrongly confirming")["sim"], "results/revc_claims.json 'Revision C: depth sensor wrongly confirming ...'", "%.1f mm (rule 10"),
 ("retrace mm", q("reverse by retracing")["sim"], "results/revc_claims.json 'Revision C: reverse by retracing ...' (revc_retrace)", "%.1f mm (rule 10"),
 ("spin mm", q("turn on the spot at")["sim"], "results/revc_claims.json 'Revision C: turn on the spot at ...' (revc_spin)", "closest %.1f mm"),
 ("arc mm", q("arc at")["sim"], "results/revc_claims.json 'Revision C: arc at ...' (revc_arcs)", ": %.1f mm"),
]
for c in allc:
    if c["claim"].startswith("Revision C: turn on the spot on a") or c["claim"].startswith("Revision C: arcs on a"):
        rows.append((c["claim"][:60], c["sim"], "results/revc_claims.json (revc_slope_turns)", "%.1f mm"))
for mu in ("0.5", "0.4", "0.3"):
    c = q("held slope, standing, first failure at friction %s" % mu)
    rows.append(("held slope mu %s deg" % mu, c["sim"], "results/revc_claims.json (revc_hold)", "%.2f"))
rows += [
 ("knock held N", q("knock held force")["sim"], "results/revc_claims.json 'knock held force' (revc_knock)", "held %.2f N"),
 ("knock impact N", q("knock impact")["sim"], "results/revc_claims.json 'knock impact' (revc_knock)", "impact %.2f N"),
 ("brake level margin", min(r["margin"] for r in R["revc_brake"]["rows"].values() if r["slope_deg"] == 0), "results/revc_brake.json rows (slope 0)", "%.2f on the level"),
 ("brake worst margin", R["revc_brake"]["worst_margin"], "results/revc_brake.json worst_margin", "%.2f at"),
 ("brake level m/s2", W["brake_m_s2"], "spec safety_limits.wheels.brake_m_s2", "%g m/s2 level"),
 ("brake slope m/s2", W["slope_mode"]["brake_m_s2"], "spec safety_limits.wheels.slope_mode.brake_m_s2", "%g m/s2 from"),
]
bad = 0
for name, v, src, fmt in rows:
    t = fmt.format(v) if "{" in fmt else fmt % v
    ok = t in sec
    bad += not ok
    print("%-62s %-12s %-6s %s" % (name, ("%g" % v) if isinstance(v, (int, float)) else v, "FOUND" if ok else "MISSING", src))
print("figures traced: %d, missing from In short: %d" % (len(rows), bad))
