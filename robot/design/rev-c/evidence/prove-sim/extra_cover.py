#!/usr/bin/env python3
"""prove-sim extra coverage on the rev C candidate: slopes between the slope-mode threshold and the stop-and-sit slope
(DYN swept only 1.99 and 7 deg), and 45 ms on slopes (DYN used 60 ms there).  Uses exp_revc's own functions unchanged.
Run from robot/sim:  python extra_cover.py <out.json>"""
import json, sys, time
import numpy as np
sys.path.insert(0, ".")
import exp_glide as E
import exp_revc as RC
out = {}
t0 = time.time()
SM = RC.SM
angs = (0.0, 20.0, 45.0, 52.5, 60.0, 70.0, 80.0, 85.0, 88.75)
levels = (SM["threshold_deg"], 3.5, 5.0)
# forward in slope mode at intermediate slopes, 5 directions, 60 ms cone
for sd in levels:
    vf, vc, br = RC.slope_caps(sd)
    for sdir in (0.0, 45.0, 90.0, 135.0, 180.0):
        pts = []
        for ang in angs:
            w = E.cliff_worst(vf, RC.POSE, ang, False, masses=RC.MASSES, mus=RC.MUS, phases=(0.0, 6.7), rules=E._delay_rules(60),
                              start_mm=E.start_for(vf, ang), beam_half_deg=RC.CONE, slope_deg=sd, slope_dir_deg=sdir, brake_m_s2=br)
            pts.append(dict(angle_deg=ang, by={"60ms_cone": RC._pt(w)}))
        k = "forward_%g_dir%g" % (sd, sdir)
        out[k] = dict(case="forward", slope_deg=sd, slope_dir_deg=sdir, speed_m_s=vf, brake_m_s2=br, rule_mm=RC.RULE_FWD, worst=RC._worst(pts, "60ms_cone"))
        print("extra %-24s v %.2f br %.1f worst %.1f at %.2f [%.0f s]" % (k, vf, br, out[k]["worst"]["worst_mm"], out[k]["worst"]["angle_deg"], time.time() - t0), flush=True)
# 45 ms on slopes (forward, depth fault), worst direction set
for sd in (SM["threshold_deg"] - 0.01, RC.STOP_DEG):
    vf, vc, br = RC.slope_caps(sd)
    for name, v, rule in (("forward", vf, RC.RULE_FWD), ("depth_fault", vc, RC.RULE_FAULT)):
        if name == "depth_fault" and vc == vf:
            continue
        for sdir in (0.0, 90.0, 180.0):
            pts = []
            for ang in angs:
                w = E.cliff_worst(v, RC.POSE, ang, False, masses=RC.MASSES, mus=RC.MUS, phases=(0.0, 6.7), rules=E._delay_rules(45),
                                  start_mm=E.start_for(v, ang), beam_half_deg=RC.CONE, slope_deg=sd, slope_dir_deg=sdir, brake_m_s2=br)
                pts.append(dict(angle_deg=ang, by={"45ms_cone": RC._pt(w)}))
            k = "%s45_%g_dir%g" % (name, round(sd, 2), sdir)
            out[k] = dict(case=name, slope_deg=sd, slope_dir_deg=sdir, speed_m_s=v, rule_mm=rule, worst=RC._worst(pts, "45ms_cone"))
            print("extra %-24s worst %.1f at %.2f [%.0f s]" % (k, out[k]["worst"]["worst_mm"], out[k]["worst"]["angle_deg"], time.time() - t0), flush=True)
# spin and arcs at intermediate slopes (slope-mode caps), towards the edge and across
for sd in (SM["threshold_deg"], 4.5):
    for sdir in (0.0, 90.0, 270.0):
        sp = RC.spin(slope_deg=sd, slope_dir_deg=sdir, tag="extra_spin_%g_dir%g" % (sd, sdir), delays=(60,))
        out["spin_%g_dir%g" % (sd, sdir)] = dict(case="spin", slope_deg=sd, slope_dir_deg=sdir, yaw=sp["yaw_deg_s"], rule_mm=RC.RULE_REV,
                                                  worst=min(sp["worst"].values(), key=lambda x: x["worst_mm"]),
                                                  any_fell=any(x["any_fell"] for p in sp["points"] for x in p["by"].values()))
    a_ = RC.arcs(slope_deg=sd, slope_dir_deg=0.0, tag="extra_arcs_%g_dir0" % sd, heads=(0.0, 15.0, 30.0, 45.0, 52.5, 60.0, 75.0, 90.0), delays=(60,))
    out["arcs_%g_dir0" % sd] = dict(case="arcs", slope_deg=sd, rule_mm=RC.RULE_FWD, worst=a_["worst"])
# spin at 7 deg towards the edge with 45 ms (DYN: 60 ms only on slopes)
sp = RC.spin(slope_deg=RC.STOP_DEG, slope_dir_deg=0.0, tag="extra_spin_7_dir0_45", delays=(45,))
out["spin45_7_dir0"] = dict(case="spin", slope_deg=RC.STOP_DEG, slope_dir_deg=0.0, rule_mm=RC.RULE_REV, worst=min(sp["worst"].values(), key=lambda x: x["worst_mm"]))
# retrace at an intermediate slope, downhill towards the edge
for sd in (SM["threshold_deg"], 4.5):
    vf, _, br = RC.slope_caps(sd)
    pts = []
    for h in (0.0, 45.0, 82.5, 90.0, 97.5, 135.0, 180.0):
        runs = [RC.retrace_run(h, v_fwd=vf, mass=m, mu=mu, delay_ms=60, slope_deg=sd, slope_dir_deg=0.0, brake=br) for m in RC.MASSES for mu in RC.MUS]
        wr = min(runs, key=lambda r: r["closest_leg2_mm"])
        pts.append(dict(heading_deg=h, worst_mm=round(wr["closest_leg2_mm"], 1), fell=any(r["fell"] for r in runs)))
    w = min(pts, key=lambda p: p["worst_mm"])
    out["retrace_%g_dir0" % sd] = dict(case="retrace", slope_deg=sd, rule_mm=RC.RULE_REV, worst=w)
    print("extra retrace %g: %s [%.0f s]" % (sd, w, time.time() - t0), flush=True)
# brake margin at intermediate slopes
for sd in (3.0, 4.0, 6.0, 6.5):
    for mass in RC.MASSES:
        rows = [(round(float(a), 2), E.pitch_over_step(float(a), pose=RC.POSE, mass=mass, slope_deg=sd)["tail_off_ms"]) for a in np.arange(3.3, 5.51, 0.05)]
        first = next((a for a, off in rows if off >= 30), None)
        br = RC.slope_caps(sd)[2]
        out["brake_%s_%g" % (mass, sd)] = dict(case="brake", slope_deg=sd, mass=mass, first_tail_lift_m_s2=first, brake=br, margin=round(first / br, 3) if first else None)
        print("extra brake %s %g: lift %s margin %s" % (mass, sd, first, out["brake_%s_%g" % (mass, sd)]["margin"]), flush=True)
out["wall_s"] = round(time.time() - t0, 1)
open(sys.argv[1], "w").write(json.dumps(out, indent=1))
print("EXTRA DONE", out["wall_s"])
