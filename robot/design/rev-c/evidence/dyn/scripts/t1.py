import sys, time
sys.path.insert(0, ".")
import exp_glide as E
for v, ang, rev, b in [(0.2, 0, False, 0), (0.2, 85, False, 0), (0.2, 85, False, 12.5), (0.05, 77.5, True, 0), (0.05, 77.5, True, 12.5)]:
    t = time.time()
    r = E.cliff_run(v, "stand", ang, rev, mass="cap", mu=0.5, start_mm=E.start_for(v, ang), beam_half_deg=b)
    print(v, ang, rev, b, round(r["min_over_run_mm"], 1), r["trigger_sensor"], "%.1fs wall, sim %.1f" % (time.time() - t, 0))
