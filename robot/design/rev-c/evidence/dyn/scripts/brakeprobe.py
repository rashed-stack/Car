import sys, json
sys.path.insert(0, ".")
import numpy as np, exp_glide as E
out = {}
for pose, mass in (("stand", "design"), ("stand", "cap"), ("tall", "design")):
    for sd in (0.0, 5.0, 6.0, 7.0):
        rows = [(round(float(a), 2), E.pitch_over_step(float(a), pose=pose, mass=mass, slope_deg=sd)["tail_off_ms"]) for a in np.arange(3.5, 5.51, 0.05)]
        first = next((a for a, off in rows if off >= 30), None)
        out["%s_%s_%g" % (pose, mass, sd)] = first
        print(pose, mass, sd, "first tail lift (step, 0.05 grid):", first, flush=True)
json.dump(out, open(sys.argv[1], "w"), indent=1)
