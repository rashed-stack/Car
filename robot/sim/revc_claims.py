#!/usr/bin/env python3
"""Safety rows for the revision C motion rules, read from results/revc_*.json (exp_revc.py), checked against the rules in
design/spec.json.  Writes results/revc_claims.json, which make_report.py adds to the claims table when the spec has the
revision C reverse rule; a row that breaks its rule then fails make_report.py unless known_conflicts.py lists it.

Nothing here simulates: every figure is read from the exp_revc.py results, and every limit from the spec.
    python revc_claims.py            (after python exp_revc.py)
"""
import json
import os
from pathlib import Path

from exp_glide import SL, SPEC, claim
from simlib import jdump

R = Path(os.environ.get("REVC_RESULTS", Path(__file__).resolve().parent / "results"))
CL, W = SL["cliff"], SL["wheels"]
RULE_FWD, RULE_REV, RULE_FAULT = CL["min_axle_to_edge_mm_worst_case"], CL["min_axle_to_edge_mm_reversing"], CL["min_axle_to_edge_mm_single_fault"]
KN = SL["knock"]


def ld(n):
    return json.loads((R / ("revc_%s.json" % n)).read_text())


def figures():
    """Audit-fix A6/A12: every figure the spec quotes from exp_revc.py results, keyed by its spec path and computed the way
    derive_dyn.py computes it (derive_dyn.py writes these into the patch; the rows below check that the spec still says them).
    Returns {path: (value, kind)} with kind 'mm' or 'margin' (higher is better), 'N' or 'toward' (lower is better) or 'count'
    (must be equal).  Path keys after a block name may contain dots inside a key ("6.9"): _get resolves them."""
    st, ff, rt, sp, ar, sl, tu, pf, bo, br, kn = [ld(n) for n in ("straight", "forward_fine", "retrace", "spin", "arcs", "slopes", "slope_turns",
                                                                  "placed_forward", "backoff", "brake", "knock")]
    w = lambda case: min(st["cases"][case]["worst"].values(), key=lambda x: x["worst_mm"])
    f = {}
    em = "stability.edge_stop_margin_mm."
    f[em + "cliff_only_worst"] = (round(min(w("forward")["worst_mm"], ff["cases"]["forward"]["worst"]["worst_mm"]), 1), "mm")
    f[em + "depth_rule_worst"] = (w("depth_rule")["worst_mm"], "mm")
    f[em + "depth_fault_worst"] = (round(min(w("depth_fault")["worst_mm"], ff["cases"]["depth_fault"]["worst"]["worst_mm"]), 1), "mm")
    f[em + "reversing_worst"] = (min(x["worst_mm"] for x in rt["worst"].values()), "mm")
    f[em + "arc_worst"] = (ar["worst"]["worst_mm"], "mm")
    f[em + "turn_on_the_spot_worst"] = (min(x["worst_mm"] for x in sp["worst"].values()), "mm")
    f[em + "slopes_forward_worst"] = (min(r["worst"]["worst_mm"] for r in sl["rows"].values() if r["case"] == "forward"), "mm")
    f[em + "slopes_reversing_worst"] = (min(r["worst"]["worst_mm"] for r in sl["rows"].values() if r["case"] == "retrace"), "mm")
    f[em + "turn_on_the_spot_slopes_worst"] = (tu["spin_worst"]["worst_mm"], "mm")
    f[em + "arcs_slopes_worst"] = (tu["arcs_worst"]["worst_mm"], "mm")
    pf_ok = [x for r in pf["rows"] for x in r["by"].values() if x["placed_wheel_mm"] >= RULE_FWD]
    f[em + "placed_then_forward_worst"] = (min(x["worst_mm"] for x in pf_ok), "mm")
    f["stability.tail_swing_simulated_mm.worst_at_yaw_cap"] = (min(x["worst_mm"] for x in sp["worst"].values()), "mm")
    f["stability.tail_swing_simulated_mm.worst_on_slopes"] = (tu["spin_worst"]["worst_mm"], "mm")
    lvl = [r for r in br["rows"].values() if r["slope_deg"] == 0.0]
    f["stability.brake_margin"] = (round(min(r["margin"] for r in lvl), 2), "margin")
    f["contact_forces_N[0].simulated_N.held_N"] = (round(kn["worst_held_N"], 2), "N")
    f["contact_forces_N[0].simulated_N.impact_N"] = (round(kn["worst_impact_N"], 2), "N")
    # closeout R2: the other figures derive_dyn.py writes into the spec, so that every quoted figure has a row
    lvl_rows = [r for r in br["rows"].values() if r["slope_deg"] == 0.0]
    f["stability.pitch_over_step_m_s2"] = (min(r["first_tail_lift_m_s2"] for r in lvl_rows), "margin")
    for r in br["rows"].values():
        f["stability.brake_margin_by_slope.%s_%s" % ("%g_deg" % round(r["slope_deg"], 2), r["mass"])] = (r["margin"], "margin")
    for k, x in sp["worst"].items():
        f["stability.tail_swing_simulated_mm.worst_by_case.%s" % k] = (x["worst_mm"], "mm")
    f["stability.tail_swing_simulated_mm.yaw_cap_deg_s"] = (sp["yaw_deg_s"], "count")
    f["stability.tail_swing_simulated_mm.runs_each"] = (max(x["runs"] for p in sp["points"] for x in p["by"].values()), "count")
    hi = max(tu["spin"], key=lambda k: float(k.split("_dir")[0]))
    f["stability.tail_swing_simulated_mm.slope_mode_yaw_deg_s"] = (tu["spin"][hi]["yaw_deg_s"], "count")
    pf_low = [x for r in pf["rows"] for x in r["by"].values() if x["placed_wheel_mm"] < RULE_FWD]
    if pf_low:
        f[em + "placed_then_forward_set_down_under_rule_worst_change"] = (round(min(x["worst_change_mm"] for x in pf_low), 1), "count")
    f[em + "reflex_backoff_placed_worst_change"] = (min(r["worst_change_during_backoff_mm"] for r in bo["placed"]), "count")
    for k, x in kn["rows"].items():
        f["contact_forces_N[0].simulated_N.by_surface_error_mm.%s.impact_N" % k] = (round(x["peak_N"], 2), "N")
        f["contact_forces_N[0].simulated_N.by_surface_error_mm.%s.held_N" % k] = (round(x["steady_N"], 2), "N")
    f["stability.pose_change_edge_mm.rule_mm.forward_stop_then_poses_worst"] = (RULE_FWD, "count")
    f["stability.pose_change_edge_mm.rule_mm.retrace_stop_then_poses_worst"] = (RULE_REV, "count")
    f["stability.slope_entry_edge_mm.rule_mm"] = (RULE_FWD, "count")
    pce = "stability.pose_change_edge_mm."
    for n in ("pose_change", "slope_entry", "pose_change_slope"):
        if (R / ("revc_%s.json" % n)).exists():
            x = ld(n)
            if n == "pose_change":
                sq = x["sequences"]
                f[pce + "forward_stop_then_poses_worst"] = (sq["forward_stop_backoff_poses"]["worst"]["after_stop_closest_mm"], "mm")
                f[pce + "retrace_stop_then_poses_worst"] = (sq["retrace_stop_backoff_poses"]["worst"]["after_stop_closest_mm"], "mm")
                # closeout R2: the stated pose-change leftover (how far a wheel moves toward the edge), with and without the hold
                for g_ in x["grid"]:
                    blk = "toward_edge_with_hold_mm" if g_["wheel_hold"] else "toward_edge_without_hold_mm"
                    f[pce + blk + ".%s at %g deg/s" % (g_["change"], g_["rate_deg_s"])] = (g_["worst"]["toward_mm"], "toward")
                tl = [g_ for g_ in x["grid"] if g_["wheel_hold"] and g_["change"] == "tall->sit"]
                if tl:
                    f[pce + "closest_with_hold_mm.level.tall->sit at %g deg/s" % tl[0]["rate_deg_s"]] = (tl[0]["worst"]["closest_mm"], "mm")
            elif n == "slope_entry":
                f["stability.slope_entry_edge_mm.started_on_slope_worst"] = (min(v["worst"]["worst_mm"] for k, v in x.items() if k.startswith("start_on_slope_")), "mm")
                f["stability.slope_entry_edge_mm.rising_slope_worst"] = (x["rising_slope"]["worst"]["worst_mm"], "mm")
                # closeout R2: the slope-entry figures quoted by slope, the run count, falls and the brake before the first reading
                for k, v in x.items():
                    if k.startswith("start_on_slope_"):
                        f["stability.slope_entry_edge_mm.started_on_slope_by_deg.%g" % v["slope_deg"]] = (round(v["worst"]["worst_mm"], 1), "mm")
                f["stability.slope_entry_edge_mm.rising_slope_runs"] = (x["rising_slope"]["runs"], "count")
                f["stability.slope_entry_edge_mm.rising_slope_falls"] = (x["rising_slope"]["falls"], "count")
                b = x["brake_before_first_reading"]
                f["stability.slope_entry_edge_mm.brake_margin_before_first_reading"] = (round(b["worst_margin"], 2), "margin")
                f["stability.slope_entry_edge_mm.brake_margin_before_first_reading_slope_deg"] = (round(min(r["slope_deg"] for r in b["rows"].values()), 2), "count")
            else:
                # closeout R4: the same leftover on a desk sloping down towards the edge
                for k, v in x["cases"].items():
                    sd, ch = k.split("_", 1)
                    if float(sd) == 0.0:
                        continue
                    f[pce + "closest_with_hold_mm.slope_%sdeg_toward_edge.%s at %g deg/s" % (sd, ch, v["rate_deg_s"])] = (v["worst"]["closest_mm"], "mm")
    return f


def _get(path, spec=None):
    """Value at a dotted path; keys may themselves contain dots ("6.9", "at 29.5 deg/s"): the longest matching key wins."""
    import re
    cur, rest = (SPEC if spec is None else spec), path
    while rest:
        if rest.startswith("["):
            m = re.match(r"\[(\d+)\]\.?", rest)
            if not m or not isinstance(cur, list) or int(m.group(1)) >= len(cur):
                return None
            cur, rest = cur[int(m.group(1))], rest[m.end():]
            continue
        if not isinstance(cur, dict):
            return None
        ks = [k for k in cur if rest == k or rest.startswith(k + ".") or rest.startswith(k + "[")]
        if not ks:
            return None
        k = max(ks, key=len)
        cur, rest = cur[k], rest[len(k):]
        rest = rest[1:] if rest.startswith(".") else rest
    return cur


def quoted_rows():
    """Audit-fix A6: one safety row per figure the spec quotes from the results.  It agrees when the quoted figure is the
    result (to the rounding the spec uses) or up to 0.5 mm (0.05 for margins, 0.5 N for forces) on the cautious side; a
    figure more favourable than the result, or stale by more than that, disagrees."""
    rows = []
    for path, (v, kind) in figures().items():
        q = _get(path)
        if q is None:
            ok, why = False, "the spec does not quote it"
        elif kind == "N":
            ok, why = (v - 0.05 <= q <= v + 0.5), "quoted force may be up to 0.5 N above the result, never below it"
        elif kind == "toward":
            ok, why = (v - 0.05 <= q <= v + 0.5), "quoted movement toward the edge may be up to 0.5 mm above the result, at most 0.05 mm below it"
        elif kind == "count":
            ok, why = (q == v), "quoted count or setting must equal the result"
        elif kind == "margin":
            ok, why = (v - 0.05 <= q <= v + 0.01), "quoted margin may be up to 0.05 below the result, at most 0.01 above"
        else:
            ok, why = (v - 0.5 <= q <= v + 0.05), "quoted distance may be up to 0.5 mm below the result, at most 0.05 mm above"
        rows.append(dict(claim="Revision C: the spec quotes %s = %s; the results give %s" % (path, q, v), spec=q, sim=v, unit=kind, diff=None,
                         verdict="agrees" if ok else "disagrees", safety=True, reason=why + " (audit-fix A6)"))
    return rows


def main():
    st, ff, rt, sp, ar, sl, tu, pf, bo, br, ho, kn = [ld(n) for n in ("straight", "forward_fine", "retrace", "spin", "arcs", "slopes", "slope_turns",
                                                                      "placed_forward", "backoff", "brake", "hold", "knock")]
    C = []
    ge = lambda name, rule, v, why: C.append(claim("Revision C: " + name, rule, v, direction="sim>=spec", safety=True, reason=why))
    le = lambda name, rule, v, why: C.append(claim("Revision C: " + name, rule, v, direction="sim<=spec", safety=True, reason=why))
    info = lambda name, rule, v, why: C.append(claim("Revision C (information only, refused by the rules): " + name, rule, v, direction="sim>=spec", reason=why))
    wcase = lambda c: min(st["cases"][c]["worst"].values(), key=lambda x: x["worst_mm"])
    # straight lines, standing, every approach angle, 45/60 ms, ray/cone
    w = wcase("forward")
    ge("forward at the %.2f m/s cliff-only cap, every approach angle, closest approach (mm)" % st["cases"]["forward"]["speed_m_s"], RULE_FWD,
       min(w["worst_mm"], ff["cases"]["forward"]["worst"]["worst_mm"]),
       "sweep %.1f mm at %.2f deg; finer start and phase grid %.2f mm at %.2f deg (exp_revc straight, forward_fine)" % (
           w["worst_mm"], w["angle_deg"], ff["cases"]["forward"]["worst"]["worst_mm"], ff["cases"]["forward"]["worst"]["angle_deg"]))
    w = wcase("depth_fault")
    ge("depth sensor wrongly confirming floor at %.2f m/s (single fault), every approach angle (mm)" % st["cases"]["depth_fault"]["speed_m_s"], RULE_FAULT,
       min(w["worst_mm"], ff["cases"]["depth_fault"]["worst"]["worst_mm"]), "sweep %.1f at %.2f deg; fine %.2f" % (w["worst_mm"], w["angle_deg"], ff["cases"]["depth_fault"]["worst"]["worst_mm"]))
    w = wcase("depth_rule")
    ge("floor-confirmed cap with the depth rule working, braking to the cliff-only cap (mm)", RULE_FWD, w["worst_mm"], "worst at %.2f deg" % w["angle_deg"])
    for k in ("info_reverse_unrestricted", "info_forward_tall"):
        w = wcase(k)
        info("%s, worst (mm)" % k[5:].replace("_", " "), st["cases"][k]["rule_mm"], w["worst_mm"], "at %.2f deg; refused by reverse_rule / travel_poses" % w["angle_deg"])
    # reverse = retrace
    w = min(rt["worst"].values(), key=lambda x: x["worst_mm"])
    ge("reverse by retracing (allowance %g mm), headings 0-180 deg, reverse-leg closest approach (mm)" % rt["allowance_max_mm"], RULE_REV, w["worst_mm"],
       "worst at heading %.2f deg; reverse leg at most %.2f mm closer than the forward leg" % (
           w["angle_deg"], -min(p["by"][k]["worst_reverse_minus_forward_mm"] for p in rt["points"] for k in p["by"])))
    # turning on the spot, arcs (level)
    w = min(sp["worst"].values(), key=lambda x: x["worst_mm"])
    ge("turn on the spot at %g deg/s, every approach angle, ray and cone, 45 and 60 ms (mm)" % sp["yaw_deg_s"], sp["rule_mm"], w["worst_mm"], "worst at approach %.1f deg" % w["angle_deg"])
    ge("arc at %g deg/s with the faster wheel at the cap (%.3f m/s), left and right, every heading (mm)" % (ar["yaw_deg_s"], ar["speed_m_s"]), ar["rule_mm"], ar["worst"]["worst_mm"],
       "worst at heading %.1f deg" % ar["worst"]["angle_deg"])
    # slopes
    for case, rule in (("forward", RULE_FWD), ("depth_fault", RULE_FAULT), ("retrace", RULE_REV)):
        for lvl in sorted(set(round(r["slope_deg"], 2) for r in sl["rows"].values())):
            rows = [r for r in sl["rows"].values() if r["case"] == case and abs(r["slope_deg"] - lvl) < 1e-6]
            if rows:
                r = min(rows, key=lambda r: r["worst"]["worst_mm"])
                ge("%s on a %g deg slope, every direction tried, 60 ms cone (mm)" % (case.replace("_", " "), lvl), rule, r["worst"]["worst_mm"],
                   "worst downhill direction %g deg from the edge normal, at %.2f deg" % (r["slope_dir_deg"], r["worst"]["angle_deg"]))
    for lvl in sorted(set(k.split("_dir")[0] for k in tu["spin"]), key=float):
        ws = [(k, x) for k, r in tu["spin"].items() if k.split("_dir")[0] == lvl for x in r["worst"].values()]
        k, x = min(ws, key=lambda kx: kx[1]["worst_mm"])
        ge("turn on the spot on a %s deg slope at the cap in force there (%g deg/s), four directions (mm)" % (lvl, tu["spin"][k]["yaw_deg_s"]), RULE_REV, x["worst_mm"],
           "worst %s at approach %.1f deg" % (k, x["angle_deg"]))
    for lvl in sorted(set(k.split("_dir")[0] for k in tu["arcs"]), key=float):
        ws = [(k, x) for k, x in tu["arcs"].items() if k.split("_dir")[0] == lvl]
        k, x = min(ws, key=lambda kx: kx[1]["worst_mm"])
        ge("arcs on a %s deg slope, three directions (mm)" % lvl, RULE_FWD, x["worst_mm"], "worst %s at heading %.1f deg" % (k, x["angle_deg"]))
    fell = any(x.get("any_fell") for r in tu["spin"].values() for x in r["worst"].values()) or any(r.get("any_fell") for r in tu["spin"].values())
    # placed at an edge, then forward / back-off
    rows = [x for r in pf["rows"] for x in r["by"].values()]
    ok = [x for x in rows if x["placed_wheel_mm"] >= RULE_FWD]
    low = [x for x in rows if x["placed_wheel_mm"] < RULE_FWD]
    ge("set down with a floor spot up to 10 mm past the edge (at or behind the rule), then forward from rest (mm)", RULE_FWD, min(x["worst_mm"] for x in ok), "%d placements" % len(ok))
    if low:
        le("set down closer than the rule, then forward: how much closer the robot then moved (mm)", 0.0, round(-min(x["worst_change_mm"] for x in low), 1),
           "lowest placement %.1f mm" % min(x["placed_wheel_mm"] for x in low))
    le("back-off when set down with the bow row over the edge: how much closer any wheel moved (mm)", 0.0,
       round(-min(r["worst_change_during_backoff_mm"] for r in bo["placed"]), 2), "0-60 deg, bow spot 2-25 mm past")
    sh = [s for s in bo["shelf"] if s["beam"] == "cone" and not s["refused"]]
    if sh:
        s = min(sh, key=lambda s: s["worst_mm"])
        ge("back-off with no retrace allowance on a shelf, cone (mm)", RULE_REV, s["worst_mm"],
           "back edge %g mm behind the tail; %s" % (s["back_edge_behind_tail_mm"], W["reverse_rule"].get("reflex_backoff_gate", "bench-gated")))
    # brake, hold, knock
    ge("brake margin (step), standing, facing downhill, every slope to the stop-and-sit slope, at the brake in force", SPEC["stability"]["brake_margin_min_rule"],
       br["worst_margin"], ", ".join("%s %s" % (k, r["margin"]) for k, r in br["rows"].items()))
    byf = {}
    for k, r in ho["rows"].items():
        if r.get("fails_deg") is not None:
            mu = k.rsplit("_", 1)[1]
            byf[mu] = min(byf.get(mu, 99), r["fails_deg"])
    for mu, v in sorted(byf.items()):
        sp_v = SL["slope"]["first_failure_by_friction_deg"].get(mu)
        C.append(claim("Revision C: held slope, standing, first failure at friction %s (deg)" % mu, sp_v, v, direction="sim>=spec", tol=0.0, safety=True,
                       reason="spec = safety_limits.slope.first_failure_by_friction_deg (standing basis)"))
    rows = kn["rows"]
    tol = KN.get("surface_tolerance_mm", 10.0)
    inb = [x for x in rows.values() if abs(x["surface_mm"]) <= tol + 1e-9]
    le("knock impact, surface within the %g mm tolerance, nominal tip and both contact variants (N)" % tol, KN["impact_force_max_N"], max(x["peak_N"] for x in inb),
       ", ".join("%s %.2f" % (k, x["peak_N"]) for k, x in rows.items()))
    le("knock held force, same cases (N)", KN["held_force_max_N"], max(x["steady_N"] for x in inb), ", ".join("%s %.2f" % (k, x["steady_N"]) for k, x in rows.items()))
    # audit-fix A1: pose changes after a stop, with the wheel hold (posture.wheel_hold)
    if (R / "revc_pose_change.json").exists():
        pc = ld("pose_change")
        sq = pc["sequences"]
        x = sq["forward_stop_backoff_poses"]["worst"]
        ge("forward cliff stop, reflex back-off and sit, then stand, tall, stand, wheel hold on: closest after the stop (mm)", RULE_FWD, x["after_stop_closest_mm"],
           "worst at %.2f deg, %s, friction %s" % (x["angle_deg"], x["mass"], x["mu"]))
        x = sq["retrace_stop_backoff_poses"]["worst"]
        ge("retrace (reverse) stop, back-off and sit, then stand, tall, stand, wheel hold on: closest after the stop (mm)", RULE_REV, x["after_stop_closest_mm"],
           "worst at heading %.1f deg, %s, friction %s" % (x["heading_deg"], x["mass"], x["mu"]))
        for t in pc["round_trips"]:
            C.append(claim("Revision C (information only): pose sequence %s from a standing position, wheel hold on: most any wheel moves toward an edge (mm)" % t["sequence"],
                           None, t["worst"]["toward_mm"], comparable=False, reason="edge normal %g deg; the stop-then-pose rows above are the rule check" % t["worst"]["edge_normal_deg"]))
        for g_ in pc["grid"]:
            C.append(claim("Revision C (information only): %s at %g deg/s, wheel hold %s, nearest wheel 15 mm from an edge, closest (mm)" % (
                g_["change"], g_["rate_deg_s"], "on" if g_["wheel_hold"] else "off (earlier revision C draft)"), RULE_FWD, g_["worst"]["closest_mm"],
                direction="sim>=spec", reason="moved %.2f mm toward the edge (normal %g deg)" % (g_["worst"]["toward_mm"], g_["worst"]["edge_normal_deg"])))
    # audit-fix A2: entering slope mode
    if (R / "revc_slope_entry.json").exists():
        se = ld("slope_entry")
        for k, v in se.items():
            if k.startswith("start_on_slope_"):
                ge("started on a %g deg slope (slope caps from rest, %.2f m/s, brake %g), downhill to the edge, every angle (mm)" % (v["slope_deg"], v["speed_m_s"], v["brake_m_s2"]),
                   RULE_FWD, v["worst"]["worst_mm"], "worst at %.2f deg" % v["worst"]["angle_deg"])
        x = se["rising_slope"]["worst"]
        ge("slope rising under a robot at the level cap, slope mode on the first reading (mm)", RULE_FWD, x["worst_mm"],
           "worst: %g deg over %g s, %s, %d runs, %d not triggered" % (x["slope_deg"], x["ramp_s"], x["mass"], se["rising_slope"]["runs"], se["rising_slope"]["untriggered"]))
        b = se["brake_before_first_reading"]
        ge("brake margin at the level brake on the steepest slope reachable before the first slope reading", b["rule"], b["worst_margin"],
           ", ".join("%s %s at %s deg" % (m, r["margin"], r["slope_deg"]) for m, r in b["rows"].items()))
    # audit-fix A6: the figures the spec quotes must be the results
    C.extend(quoted_rows())
    # nothing fell anywhere
    def any_fell(o):
        if isinstance(o, dict):
            return any((k in ("any_fell", "fell") and v is True) or any_fell(v) for k, v in o.items())
        if isinstance(o, list):
            return any(any_fell(v) for v in o)
        return False
    srcs = dict(straight=st, retrace=rt, spin=sp, arcs=ar, slopes=sl, slope_turns=tu, placed_forward=pf, backoff=bo)
    if (R / "revc_slope_entry.json").exists():
        srcs["slope_entry"] = ld("slope_entry")
    if (R / "revc_pose_change.json").exists():
        srcs["pose_change"] = {k: v for k, v in ld("pose_change").items() if k != "grid"}     # the grid includes the hold-off information rows
    fallen = [k for k, v in srcs.items() if any_fell({kk: vv for kk, vv in v.items() if not kk.startswith("info")} if k != "straight" else
                                                        {c: x for c, x in v["cases"].items() if not c.startswith("info")})]
    C.append(dict(claim="Revision C: no fall in any exp_revc.py run at the revision C limits", spec="no fall", sim="no fall" if not fallen else "fell in " + ", ".join(fallen),
                  unit="", diff=None, verdict="agrees" if not fallen else "disagrees", safety=True, reason="refused information cases excluded"))
    (jdump if "REVC_RESULTS" not in os.environ else (lambda *a, **k: None))("revc_claims", dict(claims=C, method="revc_claims.py: rows read from results/revc_*.json, limits from design/spec.json"))
    bad = [c for c in C if c.get("safety") and c["verdict"] == "disagrees"]
    for c in C:
        print("%-12s %-120s spec %-8s sim %s" % (c["verdict"], c["claim"][:120], c["spec"], c["sim"]))
    print("revc_claims: %d rows, %d safety rows disagree" % (len(C), len(bad)))


if __name__ == "__main__":
    main()
