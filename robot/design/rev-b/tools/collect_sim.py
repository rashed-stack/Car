"""Copy the simulation figures that revision B quotes from design/rev-b/sim/results/*.json into tools/sim_measured.json.
Run after the simulation, then run apply_spec.py again."""
import json, os
W = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(W, "..", "sim", "results")
def j(n):
    p = os.path.join(R, n + ".json")
    return json.load(open(p)) if os.path.exists(p) else None
out = json.load(open(os.path.join(W, "sim_measured.json"))) if os.path.exists(os.path.join(W, "sim_measured.json")) else {}
c = j("cliff")
if c and "summary_mm" in c:
    out["edge"] = {k: round(v, 1) for k, v in c["summary_mm"].items()}
k = j("knock")
if k and "rows" in k:
    r = k["rows"]
    out["knock"] = {"held_N": round(r["rule"]["steady_N"], 1), "impact_N": round(r["rule"]["peak_N"], 1),
                    "impact_worst_sensitivity_N": round(max(r["rule_tip_3x_stiffer"]["peak_N"], r["rule_light_damping"]["peak_N"]), 1),
                    "impact_without_soft_cap_N": round(r["rule_without_soft_cap_TPU"]["peak_N"], 1),
                    "impact_at_full_N1_speed_N": round(r["fault_full_n1_speed"]["peak_N"], 1),
                    "revA_method_impact_N": round(k["revA_n1_tap_full_speed_model_contact"]["peak_N"], 1),
                    "revA_method_impact_TPU_N": round(k["revA_n1_tap_full_speed_TPU_stiffness"]["peak_N"], 1),
                    "effective_mass_at_tip_kg": round(r["rule"]["effective_mass_kg"], 2), "lever_mm": round(r["rule"]["lever_mm"], 1),
                    "basis": "design/rev-b/sim exp_glide.py knock; contact stiffness and damping are estimates"}
se = j("spin_edge")
if se and "cases" in se:
    out["spin_edge"] = {"worst_mm_" + k: round(v["worst"]["min_contact_to_edge_mm"], 1) for k, v in se["cases"].items()}
    out["spin_edge"].update({"runs_" + k: v["runs"] for k, v in se["cases"].items()})
    out["spin_edge"]["any_fell"] = any(v["any_fell"] for v in se["cases"].values())
for name in ("brake", "tilt", "sit_stand", "static_torques"):
    d = j(name)
    if d and "revb_summary" in d:
        out[name] = d["revb_summary"]
json.dump(out, open(os.path.join(W, "sim_measured.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
