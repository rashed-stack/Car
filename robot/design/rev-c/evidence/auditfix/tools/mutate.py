"""Write mutated copies of the candidate spec: python mutate.py <spec.json> <outdir>"""
import json, sys, os, copy
src, out = sys.argv[1], sys.argv[2]
S0 = json.load(open(src))
def sensor(s, n): return next(x for x in s["sensors"] if x["name"] == n)
MUT = {
 "m1_keel_front_y3":   lambda s: s["keel_interface"]["mechanical"]["bolt_pattern_mm"]["positions"].__setitem__(0, [40, 3]),
 "m2_speed_020":       lambda s: s["safety_limits"]["wheels"].__setitem__("speed_m_s", 0.20),
 "m3_side_cliff_y80":  lambda s: sensor(s, "cliff_side_left").__setitem__("position_mm", [80, 80, 12]),
 "m4_width_190":       lambda s: s["envelope_mm"].__setitem__("width", 190),
 "m5_margin_fwd_18":   lambda s: s["stability"]["edge_stop_margin_mm"].__setitem__("cliff_only_worst", 18.0),
 "m6_slope_tall_ok":   lambda s: s["safety_limits"]["wheels"]["slope_mode"].__setitem__("poses_allowed", ["sit", "stand", "tall"]),
 "m7_knock_cap_060":   lambda s: s["safety_limits"]["knock"].__setitem__("n1_cap_Nm", 0.60),
 "m8_sidetip_sit_235": lambda s: s["stability"].__setitem__("side_tip_sitting_deg", 23.5),
 "m9_keel_front_x60":  lambda s: s["keel_interface"]["mechanical"]["bolt_pattern_mm"]["positions"].__setitem__(1, [60, -8]),
}
for k, f in MUT.items():
    s = copy.deepcopy(S0); f(s)
    d = os.path.join(out, k); os.makedirs(d, exist_ok=True)
    json.dump(s, open(os.path.join(d, "spec.json"), "w"), indent=2, ensure_ascii=False)
    print(k)
