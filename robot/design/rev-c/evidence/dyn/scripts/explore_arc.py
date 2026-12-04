import sys, json, time
sys.path.insert(0, ".")
import numpy as np, exp_glide as E
v, yaw = float(sys.argv[1]), float(sys.argv[2])
t = time.time(); row = []
for h in np.arange(0, 90.1, 7.5):
    w = min((E.cliff_worst(v, "stand", float(h), False, masses=("design", "cap"), mus=(0.3, 0.8), phases=(0.0, 5.0), rules=E._delay_rules(60),
                          start_mm=E.start_for(v, float(h)), yaw_deg_s=sg * yaw, beam_half_deg=12.5) for sg in (1, -1)), key=lambda w: w["worst_mm"])
    row.append("%g:%.1f" % (h, w["worst_mm"]))
print(v, yaw, " ".join(row), "%.0fs" % (time.time() - t))
