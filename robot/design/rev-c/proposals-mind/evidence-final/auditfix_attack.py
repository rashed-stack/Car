"""Audit-fix lane: re-run the audit's attack cases in this lane's copy (A9 chamfer and low friction, A11 knock, A10 shove)
and the chamfer at lower forward caps, reusing the audit's attack.py functions unchanged.
Run from robot/sim:  python auditfix_attack.py <part> ...   Results: ../../results_audit/<part>.json"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.getcwd())
import attack as A  # noqa: E402
import exp_glide as E  # noqa: E402


def chamfer_sizes():
    res = {}
    spot0 = E._spot_on_desk
    for c_mm in (0.5, 1.0, 2.0, 3.0):
        E.big_desk_xml = A.chamfer_desk(c_mm)
        c = c_mm / 1000.0

        def spot(sim, hit, r, c=c):
            import math, numpy as np
            gid = sim.m.geom("desk").id
            cen = sim.d.geom_xpos[gid][:2]
            Rm = sim.d.geom_xmat[gid].reshape(3, 3)[:2, :2]
            hx, hy = sim.m.geom_size[gid][:2]
            q = Rm.T @ (np.asarray(hit) - cen)
            dx = max(q[0] - (hx + c), -q[0] - hx, 0.0)
            dy = max(abs(q[1]) - hy, 0.0)
            return math.hypot(dx, dy) <= r
        E._spot_on_desk = spot
        try:
            for v in (A.V_FWD, 0.14, 0.13):
                w = A.worst_over(v, A.COARSE, masses=("design", "cap"), mus=(0.3, 0.5))
                to_flat = round(w["worst"]["worst_mm"] - c_mm, 2)
                res["forward_%.2f_chamfer%g" % (v, c_mm)] = dict(speed=v, rule_mm=A.RULE_FWD, closest_to_flat_end_mm=to_flat, falls=w["falls"], runs=w["runs"], worst=w["worst"])
                print("chamfer %g mm at %.2f m/s: to flat end %.2f mm (falls %d) %s" % (c_mm, v, to_flat, w["falls"], w["worst"]), flush=True)
        finally:
            E.big_desk_xml = A._BIG
            E._spot_on_desk = spot0
    A.dump("auditfix_chamfer", res)


PARTS = dict(chamfer_sizes=chamfer_sizes, fine=A.fine, knock=A.knock, slope=A.slope, shove=A.shove, window=A.window)
if __name__ == "__main__":
    for p in sys.argv[1:]:
        t = time.time()
        PARTS[p]()
        print("== %s done in %.0f s" % (p, time.time() - t), flush=True)
