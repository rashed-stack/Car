"""Reversing square-on at lower reverse caps, placed edge (start_for), worst over mass / friction / phase.
Does speed alone restore 10 mm in the tall pose?  Usage: python slowrev.py <sim dir>"""
import sys; sys.path.insert(0, sys.argv[1])
import exp_glide as E
for v in (0.05, 0.04, 0.03, 0.02):
    for pose in ("stand", "tall"):
        r = E.cliff_worst(v, pose, 0.0, True, start_mm=E.start_for(v, 0.0))
        print("reverse %.2f m/s %-5s square (placed edge): closest %.1f mm, at rest %.1f mm, all triggered %s, fell %s"
              % (v, pose, r["min_over_run_mm"], r["worst_final_mm"], r["all_triggered"], r["any_fell"]), flush=True)
