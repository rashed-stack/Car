import sys, math, numpy as np
sys.path.insert(0, ".")
import exp_glide as E
from simlib import RAD
r_tail = 0.1601
for slope, mu, yaw in ((7, 0.3, 65), (7, 0.5, 65), (0, 0.3, 65), (5, 0.3, 65), (3, 0.3, 65), (7, 0.3, 30), (7, 0.3, 20)):
    q = E.spin_edge_run(yaw, 1000 * r_tail * math.sin(60 * RAD), 30.0, mass="cap", mu=mu, beam_half_deg=12.5, slope_deg=slope, rules=E._delay_rules(60))
    print(slope, mu, yaw, "->", round(q["min_over_run_mm"], 1), {k: round(v, 1) for k, v in q["closest_during_mm"].items()}, "final", {k: round(v, 1) for k, v in q["contact_to_edge_mm"].items()}, q["trigger_sensor"], round(q["peak_yaw_deg_s"], 1), flush=True)
