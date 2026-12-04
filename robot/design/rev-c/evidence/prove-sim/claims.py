#!/usr/bin/env python3
"""Compare the simulation figures quoted in DYN.md / CHANGES.md with results/revc_*.json from this run.
usage: claims.py <results dir> <derived json> <out json>"""
import json, sys
from pathlib import Path
R = Path(sys.argv[1]); D = json.loads(Path(sys.argv[2]).read_text())
ld = lambda n: json.loads((R / ("revc_%s.json" % n)).read_text())
st, ff, rt, sp, ar, sl, tu, pf, bo, br, ho, kn = [ld(n) for n in ("straight", "forward_fine", "retrace", "spin", "arcs", "slopes", "slope_turns", "placed_forward", "backoff", "brake", "hold", "knock")]
MM, N, DEG, RATIO = 0.5, 0.5, 0.1, 0.01
wc = lambda c: min(st["cases"][c]["worst"].values(), key=lambda x: x["worst_mm"])["worst_mm"]
slw = lambda case, sd: min((r["worst"]["worst_mm"] for r in sl["rows"].values() if r["case"] == case and abs(r["slope_deg"] - sd) < 0.02))
pf_rows = [(r, x) for r in pf["rows"] for x in r["by"].values()]
shelf = lambda beam: min(s["worst_mm"] for s in bo["shelf"] if s["beam"] == beam and s["back_edge_behind_tail_mm"] >= 12)
krow = lambda k: kn["rows"][k]
spin_sl = lambda sd: min(x["worst_mm"] for k, r in tu["spin"].items() if k.startswith("%g_" % sd) for x in r["worst"].values())
C = [  # (source, claim, quoted, unit-tolerance, value)
 ("DYN table / C-21", "forward 0.15 m/s sweep worst (mm)", 16.2, MM, wc("forward")),
 ("DYN table / C-21 / C-29", "forward_fine worst (mm)", 15.53, MM, ff["cases"]["forward"]["worst"]["worst_mm"]),
 ("DYN table", "depth fault 0.18 sweep worst (mm)", 12.8, MM, wc("depth_fault")),
 ("DYN table / C-21 / C-29", "depth fault fine worst (mm)", 12.71, MM, ff["cases"]["depth_fault"]["worst"]["worst_mm"]),
 ("DYN table / C-29", "depth rule working worst (mm)", 16.2, MM, wc("depth_rule")),
 ("DYN table", "retrace 45 ms worst (mm)", 17.9, MM, rt["worst"]["45ms_cone"]["worst_mm"]),
 ("DYN table / C-22 / C-29", "retrace 60 ms worst (mm)", 17.5, MM, rt["worst"]["60ms_cone"]["worst_mm"]),
 ("DYN table", "retrace: reverse leg closer than forward leg, at most (mm)", 1.19, MM, -min(p["by"][k]["worst_reverse_minus_forward_mm"] for p in rt["points"] for k in p["by"])),
 ("DYN table / C-24", "spin 50 deg/s 60 ms cone (mm)", 14.8, MM, sp["worst"]["60ms_cone"]["worst_mm"]),
 ("DYN table", "spin 50 deg/s 45 ms cone (mm)", 16.5, MM, sp["worst"]["45ms_cone"]["worst_mm"]),
 ("DYN table", "spin 50 deg/s 60 ms ray (mm)", 18.4, MM, sp["worst"]["60ms_ray"]["worst_mm"]),
 ("DYN table", "spin 50 deg/s 45 ms ray (mm)", 19.6, MM, sp["worst"]["45ms_ray"]["worst_mm"]),
 ("DYN table / C-23", "arcs 0.112 m/s 30 deg/s worst (mm)", 18.0, MM, ar["worst"]["worst_mm"]),
 ("DYN table", "slope 1.99 deg forward worst (mm)", 16.1, MM, slw("forward", 1.99)),
 ("DYN table", "slope 1.99 deg depth fault worst (mm)", 12.5, MM, slw("depth_fault", 1.99)),
 ("DYN table", "slope 7 deg forward (slope mode) worst (mm)", 16.6, MM, slw("forward", 7.0)),
 ("DYN table", "retrace on slopes worst (mm)", 17.5, MM, min(slw("retrace", 1.99), slw("retrace", 7.0))),
 ("DYN table", "spin 1.99 deg 50 deg/s worst (mm)", 14.2, MM, spin_sl(1.99)),
 ("DYN table / C-24", "spin 7 deg 30 deg/s worst (mm)", 12.9, MM, spin_sl(7)),
 ("DYN table", "arcs on slopes worst (mm)", 17.3, MM, tu["arcs_worst"]["worst_mm"]),
 ("DYN table", "placed_forward worst, set down at rule or back (mm)", 15.7, MM, min(x["worst_mm"] for r, x in pf_rows if x["placed_wheel_mm"] >= 15)),
 ("DYN table", "placed_forward lowest figure (set down there) (mm)", 14.5, MM, min(x["worst_mm"] for r, x in pf_rows)),
 ("DYN table", "placed_forward moved closer when set down under rule (mm)", 0.0, MM, -min((x["worst_change_mm"] for r, x in pf_rows if x["placed_wheel_mm"] < 15), default=0.0)),
 ("DYN table", "backoff placed: worst change (mm)", 0.0, MM, -min(r["worst_change_during_backoff_mm"] for r in bo["placed"])),
 ("DYN table", "shelf back-off 0.02 m/s cone worst (mm)", 8.6, MM, shelf("cone")),
 ("DYN table", "shelf back-off ray worst, back edge 12-25 mm (mm)", 11.2, MM, min(s["worst_mm"] for s in bo["shelf"] if s["beam"] == "ray" and 12 <= s["back_edge_behind_tail_mm"] <= 25)),
 ("DYN info", "unrestricted reverse 0.05 cone worst (mm)", 6.1, MM, wc("info_reverse_unrestricted")),
 ("DYN info", "forward in tall 0.15 worst (mm)", 12.7, MM, wc("info_forward_tall")),
 ("DYN brake", "brake margin level", 2.48, RATIO, br["rows"]["design_0"]["margin"]),
 ("DYN brake", "brake margin 1.99 deg (design)", 2.33, RATIO, br["rows"]["design_1.99"]["margin"]),
 ("DYN brake", "brake margin 2.0 deg", 2.58, RATIO, br["rows"]["design_2"]["margin"]),
 ("DYN brake", "brake margin 5 deg", 2.33, RATIO, br["rows"]["design_5"]["margin"]),
 ("DYN brake", "brake margin 7 deg design", 2.14, RATIO, br["rows"]["design_7"]["margin"]),
 ("DYN brake", "brake margin 7 deg cap", 2.17, RATIO, br["rows"]["cap_7"]["margin"]),
 ("DYN brake / C-26", "first tail lift level (m/s2)", 4.95, 0.05, br["rows"]["design_0"]["first_tail_lift_m_s2"]),
 ("DYN hold", "held slope first failure mu 0.5 (deg)", 14.0, DEG, D["hold"]["by_friction"].get("0.5")),
 ("DYN hold", "held slope first failure mu 0.4 (deg)", 12.0, DEG, D["hold"]["by_friction"].get("0.4")),
 ("DYN hold", "held slope first failure mu 0.3 (deg)", 9.25, DEG, D["hold"]["by_friction"].get("0.3")),
 ("DYN knock", "knock +10 mm impact (N)", 7.71, N, krow("10")["peak_N"]),
 ("DYN knock", "knock +10 mm held (N)", 7.71, N, krow("10")["steady_N"]),
 ("DYN knock", "knock worst nominal-tip impact over surfaces (N)", 7.80, N, max(x["peak_N"] for k, x in kn["rows"].items() if not k.startswith("10_"))),
 ("DYN knock", "knock worst nominal-tip held over surfaces (N)", 7.80, N, max(x["steady_N"] for k, x in kn["rows"].items() if not k.startswith("10_"))),
 ("DYN knock / C-28", "knock 3x stiffer tip impact (N)", 8.14, N, krow("10_tip_3x_stiffer")["peak_N"]),
 ("DYN knock / C-28", "knock 3x stiffer tip held (N)", 7.81, N, krow("10_tip_3x_stiffer")["steady_N"]),
 ("DYN knock", "knock light damping impact (N)", 7.89, N, krow("10_light_damping")["peak_N"]),
 ("DYN knock", "knock light damping held (N)", 7.37, N, krow("10_light_damping")["steady_N"]),
 ("derived / spec", "side expected floor seated (mm)", 12.0, MM, D["side_expected_mm"]["seated"]),
 ("derived / spec", "side expected floor standing (mm)", 33.8, MM, D["side_expected_mm"]["standing"]),
 ("derived / spec", "side expected floor tall (mm)", 53.0, MM, D["side_expected_mm"]["tall"]),
 ("derived / spec", "side spot lead (mm)", 24.1, MM, D["side_lead"]["ahead"]),
]
rows = []
for src, what, q, tol, v in C:
    ok = v is not None and abs(v - q) <= tol + 1e-9
    rows.append(dict(source=src, claim=what, quoted=q, reproduced=v, diff=None if v is None else round(v - q, 3), tol=tol, ok=ok))
    print("%-4s %-62s quoted %7.3f  got %s" % ("OK" if ok else "FAIL", what, q, v))
print("claims %d, reproduced %d, not reproduced %d" % (len(rows), sum(r["ok"] for r in rows), sum(not r["ok"] for r in rows)))
Path(sys.argv[3]).write_text(json.dumps(rows, indent=1))
