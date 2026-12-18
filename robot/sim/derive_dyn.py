#!/usr/bin/env python3
"""Read results/revc_*.json (exp_revc.py) and the posed model, and write the derived figures that the dyn spec patch carries
(gen_patch.py reads them).  Nothing in the patch's derived ops is typed by hand.

    python derive_dyn.py <out.json>
"""
import json
import sys
from pathlib import Path

import exp_glide as E
from simlib import SPEC, Sim

R = Path(__file__).resolve().parent / "results"
ld = lambda n: json.loads((R / ("revc_%s.json" % n)).read_text())
out = {}

# side-row expected floor distance and the side spot's position relative to the wheel contact
exp = {}
for pose, key in (("sit", "seated"), ("stand", "standing"), ("tall", "tall")):
    g = Sim(pose=pose)
    E.settle(g, pose, 0.4)
    exp[key] = round(float(E._expected_floor_range(g, "cliff_side_left")[0]) * 1000, 1)
out["side_expected_mm"] = exp
pts = E._edge_points("stand", "design")
out["side_lead"] = dict(ahead=round(float(pts["cliff_side_left"][0] - pts["tyre_left"][0]) * 1000, 1),
                        outboard=round(float(pts["cliff_side_left"][1] - pts["tyre_left"][1]) * 1000, 1))

st, rt, sp, ar, bo, br, kn = ld("straight"), ld("retrace"), ld("spin"), ld("arcs"), ld("backoff"), ld("brake"), ld("knock")
CL_RULE = SPEC["safety_limits"]["cliff"]["min_axle_to_edge_mm_worst_case"]
sl = ld("slopes")
tu = ld("slope_turns")
pf = ld("placed_forward")
w = lambda case: min(st["cases"][case]["worst"].values(), key=lambda x: x["worst_mm"])
ff = ld("forward_fine")["cases"]          # the finer start and phase grid near the worst angles (counts with the sweep)
fwd_worst = round(min(w("forward")["worst_mm"], ff["forward"]["worst"]["worst_mm"]), 1)
fault_worst = round(min(w("depth_fault")["worst_mm"], ff["depth_fault"]["worst"]["worst_mm"]), 1)
pf_rows = [(r, x) for r in pf["rows"] for x in r["by"].values()]
pf_ok = [x for r, x in pf_rows if x["placed_wheel_mm"] >= CL_RULE]
pf_low = [x for r, x in pf_rows if x["placed_wheel_mm"] < CL_RULE]
slope_fwd = min((r["worst"] for k, r in sl["rows"].items() if r["case"] == "forward"), key=lambda x: x["worst_mm"])
slope_rt = min((r["worst"] for k, r in sl["rows"].items() if r["case"] == "retrace"), key=lambda x: x["worst_mm"])
out["edge_stop_margin_mm"] = {
    "cliff_only_worst": fwd_worst,
    "depth_rule_worst": w("depth_rule")["worst_mm"],
    "depth_fault_worst": fault_worst,
    "reversing_worst": min(x["worst_mm"] for x in rt["worst"].values()),
    "arc_worst": ar["worst"]["worst_mm"],
    "turn_on_the_spot_worst": min(x["worst_mm"] for x in sp["worst"].values()),
    "slopes_forward_worst": slope_fwd["worst_mm"],
    "slopes_reversing_worst": slope_rt["worst_mm"],
    "turn_on_the_spot_slopes_worst": tu["spin_worst"]["worst_mm"],
    "arcs_slopes_worst": tu["arcs_worst"]["worst_mm"],
    "placed_then_forward_worst": min(x["worst_mm"] for x in pf_ok),
    "placed_then_forward_set_down_under_rule_worst_change": round(min(x["worst_change_mm"] for x in pf_low), 1) if pf_low else None,
    "reflex_backoff_placed_worst_change": min(r["worst_change_during_backoff_mm"] for r in bo["placed"]),
    "basis": "Revision C, sim/exp_revc.py: closest approach of any wheel centre during the stop; worst over design and hard-cap mass, tyre friction "
             "0.3/0.5/0.8, sampling phase, edge-to-brake 45 and 60 ms, thin ray and 25 deg cone; standing; every approach angle 0 to 89.5 deg; "
             "reversing = the retrace rule; slopes up to the stop-and-sit slope in five directions (turning: four); turning on the spot at 50 deg/s "
             "(30 in slope mode); forward includes a finer start and phase grid near the worst angles (forward_fine); placed_then_forward = set down "
             "with a floor spot up to 10 mm past the edge and told to go forward (worst where it was set down at the rule or further back; where it was set "
             "down closer than the rule, how much closer it then got). Sensor beam, timing and friction are assumptions; "
             "not tested on hardware"}
hold = ld("hold")
# Revision C (reconcile lane, prove-sim F2): the tall pose's held-slope figures are read from lowmu_tilt.json (they were typed
# as '13.0 / 11.25 / 9.0', which mixed 'holds at' and 'slides at' figures), and the slope-mode pose rule is stated.
tall_txt = ""
try:
    _lt = json.loads((R / "lowmu_tilt.json").read_text())
    _tall = {"%.1f" % h["floor_friction"]: h for h in _lt["held"] if h["pose"] == "tall" and h["direction"] == "side"}
    _pa = (SPEC["safety_limits"]["wheels"].get("slope_mode") or {}).get("poses_allowed")
    if all(m in _tall for m in ("0.5", "0.4", "0.3")):
        tall_txt = "; tall, side slope, slides at %s (holds at %s) deg (sim/results/lowmu_tilt.json)%s" % (
            " / ".join("%g" % _tall[m]["fails_deg"] for m in ("0.5", "0.4", "0.3")),
            " / ".join("%g" % _tall[m]["held_deg"] for m in ("0.5", "0.4", "0.3")),
            (", so TALL is refused from the slope-mode threshold (wheels.slope_mode.poses_allowed: %s) and these standing figures cover every pose held on a slope"
             % ", ".join(_pa)) if _pa else "")
except (FileNotFoundError, KeyError):
    tall_txt = ""
rows = hold["rows"]
byf = {}
for mu in ("0.5", "0.4", "0.3"):
    vals = [r["fails_deg"] for k, r in rows.items() if k.endswith("_" + mu) and r.get("fails_deg") is not None]
    if vals:
        byf[mu] = min(vals)
out["hold"] = dict(by_friction=byf, stand_first_failure_mu05=byf.get("0.5"),
                   basis="Revision C: held slopes (1 s ramp, 15 s hold, wheels braked; bisection to 0.25 deg; sim/exp_revc.py hold, exp_glide.slope_threshold), "
                         "standing (the only travelling pose), side, front and rear; first failure at friction 0.5 / 0.4 / 0.3 = %s deg, so %s times the "
                         "7 deg stop-and-sit slope. The ramped tilt table of revision B reported the angle after the slide had begun (finding D3). Tall is "
                         "stationary in revision C%s" % (
                             " / ".join("%g" % byf[m] for m in ("0.5", "0.4", "0.3") if m in byf),
                             " / ".join("%.2f" % (byf[m] / SPEC["safety_limits"]["slope"]["stop_and_sit_deg"]) for m in ("0.5", "0.4", "0.3") if m in byf),
                             tall_txt))
rws = br["rows"]
lvl = [r for r in rws.values() if r["slope_deg"] == 0.0]
out["brake"] = dict(level_margin=round(min(r["margin"] for r in lvl), 2), level_lift=min(r["first_tail_lift_m_s2"] for r in lvl),
                    by_slope={("%g_deg" % round(r["slope_deg"], 2)) + "_" + r["mass"]: r["margin"] for r in rws.values()},
                    basis="Revision C: step brake (unlimited jerk), standing (tall does not travel), facing down the slope; tail unloaded 30 ms or more; "
                          "0.05 m/s2 grid (sim/exp_revc.py brake). Brake 2.0 m/s2 below the slope-mode threshold, 1.8 m/s2 from it. Worst margin %.2f "
                          "(rule at least 2.0 at every slope up to the stop-and-sit slope)" % br["worst_margin"])
sw = min(sp["worst"].values(), key=lambda x: x["worst_mm"])
out["spin"] = dict(worst_at_yaw_cap=sw["worst_mm"], yaw_cap_deg_s=sp["yaw_deg_s"], worst_on_slopes=tu["spin_worst"]["worst_mm"],
                   slope_mode_yaw_deg_s=SPEC["safety_limits"]["wheels"]["slope_mode"]["turn_on_the_spot_yaw_deg_s"],
                   any_fell_on_slopes=any(r["any_fell"] for r in tu["spin"].values()), any_fell=any(x["any_fell"] for p in sp["points"] for x in p["by"].values()),
                   runs_each=max(x["runs"] for p in sp["points"] for x in p["by"].values()),
                   worst_by_case={k: x["worst_mm"] for k, x in sp["worst"].items()},
                   basis="Revision C sim/exp_revc.py spin and slope_turns: turning on the spot at the yaw cap (%g deg/s level, %g in slope mode), standing, every approach angle of the tail path to the "
                         "edge (2.5 deg steps), design and hard-cap mass, friction 0.3/0.5/0.8, two phases, 45 and 60 ms, ray and 25 deg cone; closest "
                         "approach of any wheel contact; slopes just under the slope-mode threshold and at the stop-and-sit slope, downhill towards, across "
                         "(both sides) and away from the edge, 60 ms" % (sp["yaw_deg_s"], SPEC["safety_limits"]["wheels"]["slope_mode"]["turn_on_the_spot_yaw_deg_s"]))
kr = kn["rows"]
out["knock"] = dict(held_N=round(kn["worst_held_N"], 2), impact_N=round(kn["worst_impact_N"], 2),
                    by_surface_error_mm={k: dict(impact_N=round(x["peak_N"], 2), held_N=round(x["steady_N"], 2)) for k, x in kr.items()},
                    basis="Revision C profile (sim/exp_revc.py knock, exp_glide.knock_tap): 25 mm slow approach, N1 capped at 0.40 N-m for the whole "
                          "descent, press 3 deg past measured contact; surface 10 mm low to 12 mm high; contact stiffness and damping are estimates")
# audit-fix A6/A12: every figure the spec quotes from the results, keyed by spec path (the same function revc_claims.py
# uses to check that the spec still says them), and the A1 / A2 results
import revc_claims  # noqa: E402
out["quoted"] = {k: v for k, (v, kind) in revc_claims.figures().items()}
Path(sys.argv[1]).write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1)[:3000])
