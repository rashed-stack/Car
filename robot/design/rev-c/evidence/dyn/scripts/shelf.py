import sys; sys.path.insert(0, ".")
import exp_revc as R
for sp in (0.05, 0.03, 0.02):
    for b in (0.0, 12.5):
        for be in (30, 25, 20, 15, 12, 10):
            runs = [R.backoff_run(0.0, 25.0, mass=m, mu=mu, delay_ms=dl, back_edge_mm=be, beam_half_deg=b, speed=sp) for m in ("design", "cap") for mu in (0.3, 0.8) for dl in (45, 60)]
            w = min(runs, key=lambda r: r["min_over_run_mm"])
            print(sp, "cone" if b else "ray", be, round(w["min_over_run_mm"], 1), any(r["refused_backoff"] for r in runs), flush=True)
