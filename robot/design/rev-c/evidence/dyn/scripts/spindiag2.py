import sys, math
sys.path.insert(0, ".")
import exp_glide as E
from simlib import RAD
r_tail = 0.1601
for slope, yaw in ((1.99, 65), (7, 30), (7, 40)):
    for a in (40.0, 60.0, 77.5):
        res = []
        for m in ("design", "cap"):
            for ph in (0.0, 5.0):
                q = E.spin_edge_run(yaw, 1000 * r_tail * math.sin(a * RAD), 30.0, mass=m, mu=0.3, phase_ms=ph, beam_half_deg=12.5, slope_deg=slope, rules=E._delay_rules(60))
                if q: res.append(q["min_over_run_mm"])
        print(slope, yaw, a, "->", round(min(res), 1) if res else None, flush=True)
