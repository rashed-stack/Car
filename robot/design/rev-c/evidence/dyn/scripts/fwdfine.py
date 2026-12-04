"""Forward from rest near the worst angle: start offset and sampling phase finer than the sweeps (cone, 60 ms)."""
import sys, json
sys.path.insert(0, ".")
import exp_glide as E
res = {}
for v in (0.16, 0.155, 0.15):
    worst = (99, None)
    for ang in (50.0, 51.25, 52.5, 53.75, 55.0):
        for off in (-1.0, 0.0, 1.0, 3.0, 6.0):
            for m in ("design", "cap"):
                for mu in (0.3, 0.5, 0.8):
                    for ph in (0.0, 2.5, 5.0, 7.5):
                        r = E.cliff_run(v, "stand", ang, False, mass=m, mu=mu, phase_ms=ph, rules=E._delay_rules(60), start_mm=off, beam_half_deg=12.5)
                        if r["min_over_run_mm"] < worst[0]:
                            worst = (round(r["min_over_run_mm"], 2), dict(angle=ang, start_mm=off, mass=m, mu=mu, phase=ph, fell=r["fell"]))
    res[str(v)] = worst
    print(v, worst, flush=True)
json.dump(res, open("../../work/fwdfine.json", "w"), indent=1)
