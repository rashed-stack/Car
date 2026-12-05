"""Audit lane: adversarial cases on the revision C candidate that the design lanes did not run.

Run from robot/sim of the audit private copy:  python attack.py <part> [<part> ...]
Every case reuses exp_glide / exp_revc functions unchanged; the only additions are wrappers that perturb the robot
(mass, centre of mass, one weak wheel motor, a shove) or the command (a tightening arc), or the desk (a chamfered edge).
Results: ../../results_audit/<part>.json
"""
import json, math, os, sys, time
import numpy as np

HERE = os.getcwd()
sys.path.insert(0, HERE)
import exp_glide as E          # noqa: E402
import exp_revc as R           # noqa: E402
import simlib as S             # noqa: E402

OUT = os.path.abspath(os.path.join(HERE, "..", "..", "results_audit"))
os.makedirs(OUT, exist_ok=True)
RAD = math.pi / 180
CONE = R.CONE
V_FWD, V_CONF = R.V_FWD, R.V_CONF
RULE_FWD, RULE_FAULT, RULE_REV = R.RULE_FWD, R.RULE_FAULT, R.RULE_REV
COARSE = tuple(float(a) for a in np.arange(0.0, 87.51, 2.5)) + (88.75, 89.5)
BaseSim = S.Sim


def dump(name, obj):
    with open(os.path.join(OUT, name + ".json"), "w") as f:
        json.dump(obj, f, indent=1, default=float)


def worst_over(v, angles, masses=("design", "cap"), mus=(0.3, 0.5, 0.8), phases=(0.0, 3.3, 6.7), delay=60, beam=CONE, **kw):
    """Like exp_revc.straight's inner loop: worst closest approach (mm) over angle, mass, friction, phase."""
    worst, n, fell = None, 0, 0
    per_angle = {}
    for ang in angles:
        best = None
        for m in masses:
            for mu in mus:
                for ph in phases:
                    r = E.cliff_run(v, "stand", ang, False, mass=m, mu=mu, phase_ms=ph, rules=E._delay_rules(delay),
                                    start_mm=kw.get("start_mm", E.start_for(v, ang)), beam_half_deg=beam,
                                    **{k: x for k, x in kw.items() if k != "start_mm"})
                    n += 1
                    fell += r["fell"]
                    x = r["min_over_run_mm"]
                    if best is None or x < best[0]:
                        best = (x, dict(angle_deg=ang, mass=m, mu=mu, phase_ms=ph, worst_mm=round(x, 2), trigger=r["trigger_sensor"],
                                        triggered=r["triggered"], fell=r["fell"]))
        per_angle[ang] = round(best[0], 2)
        if worst is None or best[0] < worst[0]:
            worst = best
    return dict(worst=worst[1], runs=n, falls=fell, per_angle=per_angle)


# ------------------------------------------------------------------ A. finer grid near the forward worst case
def fine():
    t0 = time.time()
    res = {}
    for name, v, rule, angs, offs in (
            ("forward", V_FWD, RULE_FWD, tuple(np.round(np.arange(48.0, 55.01, 0.25), 2)), (-1.0, 0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0)),
            ("depth_fault", V_CONF, RULE_FAULT, tuple(np.round(np.arange(0.0, 6.01, 0.5), 2)), (3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 10.0))):
        worst, n = None, 0
        for ang in angs:
            for off in offs:
                for ph in np.arange(0.0, 9.6, 1.0):
                    r = E.cliff_run(v, "stand", float(ang), False, mass="cap", mu=0.3, phase_ms=float(ph), rules=E._delay_rules(60),
                                    start_mm=off, beam_half_deg=CONE)
                    n += 1
                    if worst is None or r["min_over_run_mm"] < worst["worst_mm"]:
                        worst = dict(worst_mm=round(r["min_over_run_mm"], 2), angle_deg=float(ang), start_mm=off, phase_ms=float(ph),
                                     trigger=r["trigger_sensor"], fell=r["fell"])
        res[name] = dict(rule_mm=rule, runs=n, worst=worst, margin_mm=round(worst["worst_mm"] - rule, 2))
        print("fine", name, res[name], "[%.0f s]" % (time.time() - t0), flush=True)
    dump("fine", res)


# ------------------------------------------------------------------ B. longer edge-to-brake time, C. lower friction, D. wider cone
def delay():
    res = {}
    for dl in (70, 80):
        for name, v, rule in (("forward", V_FWD, RULE_FWD), ("depth_fault", V_CONF, RULE_FAULT)):
            w = worst_over(v, COARSE, delay=dl)
            res["%s_%dms" % (name, dl)] = dict(rule_mm=rule, margin_mm=round(w["worst"]["worst_mm"] - rule, 2), **w)
            print("delay", dl, name, w["worst"], w["falls"], flush=True)
    dump("delay", res)


def friction():
    res = {}
    for dl in (45, 60):
        for name, v, rule in (("forward", V_FWD, RULE_FWD), ("depth_fault", V_CONF, RULE_FAULT)):
            w = worst_over(v, COARSE, mus=(0.25,), delay=dl)
            res["%s_%dms_mu0.25" % (name, dl)] = dict(rule_mm=rule, margin_mm=round(w["worst"]["worst_mm"] - rule, 2), **w)
            print("friction", dl, name, w["worst"], w["falls"], flush=True)
    dump("friction", res)


def cone():
    res = {}
    for full in (30.0, 35.0, 40.0):
        for name, v, rule in (("forward", V_FWD, RULE_FWD), ("depth_fault", V_CONF, RULE_FAULT)):
            w = worst_over(v, COARSE, mus=(0.3, 0.5), beam=full / 2)
            res["%s_cone%g" % (name, full)] = dict(rule_mm=rule, margin_mm=round(w["worst"]["worst_mm"] - rule, 2), **w)
            print("cone", full, name, w["worst"], w["falls"], flush=True)
    dump("cone", res)


# ------------------------------------------------------------------ E. mass +10 % and CoM shifted 10 mm; F. one weak wheel motor
def patched(mass_scale=1.0, com_shift_mm=(0.0, 0.0), weak=None):
    class P(BaseSim):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            if self.uc != "glide":
                return
            m = self.m
            tot = float(sum(m.body_mass[1:]))
            if mass_scale != 1.0:
                m.body_mass[1:] *= mass_scale
                m.body_inertia[1:] *= mass_scale
            if any(com_shift_mm):
                root = 1               # the free-floating chassis body
                k_ = tot * mass_scale / float(m.body_mass[root])
                import mujoco as _mj
                _mj.mj_forward(m, self.d)
                Rm = self.d.xmat[root].reshape(3, 3)
                wshift = np.array([com_shift_mm[0], com_shift_mm[1], 0.0]) / 1000.0 * k_
                m.body_ipos[root] += Rm.T @ wshift
            if weak:
                self.set_force_limit(weak, 0.5 * self.force_limit(weak))
            import mujoco
            mujoco.mj_setConst(m, self.d)
            self.reset_key = None
    return P


def perturbed(cls, fn):
    E.Sim = cls
    E._EDGE_POINTS.clear()
    try:
        return fn()
    finally:
        E.Sim = BaseSim
        E._EDGE_POINTS.clear()


def massplus():
    res = {}
    variants = {"mass+10%": patched(1.10), "mass+10%_com+x10": patched(1.10, (10.0, 0.0)), "mass+10%_com-x10": patched(1.10, (-10.0, 0.0)),
                "mass+10%_com+y10": patched(1.10, (0.0, 10.0))}
    for lab, cls in variants.items():
        for name, v, rule in (("forward", V_FWD, RULE_FWD), ("depth_fault", V_CONF, RULE_FAULT)):
            w = perturbed(cls, lambda: worst_over(v, COARSE, masses=("cap",), mus=(0.3, 0.5)))
            res["%s_%s" % (name, lab)] = dict(rule_mm=rule, margin_mm=round(w["worst"]["worst_mm"] - rule, 2), **w)
            print("massplus", lab, name, w["worst"], w["falls"], flush=True)
    # check what the patch did to the model
    g = patched(1.10, (10.0, 0.0))(pose="stand", mass="cap")
    g0 = BaseSim(pose="stand", mass="cap")
    for s in (g, g0):
        E.settle(s, "stand", 0.4)
    res["model_check"] = dict(mass_cap_kg=float(sum(g0.m.body_mass[1:])), mass_patched_kg=float(sum(g.m.body_mass[1:])),
                              com_cap_mm=(g0.subtree_com() * 1000).round(1).tolist(), com_patched_mm=(g.subtree_com() * 1000).round(1).tolist())
    print(res["model_check"], flush=True)
    dump("massplus", res)


def weakwheel():
    res = {}
    for wk in ("DL", "DR"):
        cls = patched(weak=wk)
        for name, v, rule in (("forward", V_FWD, RULE_FWD), ("depth_fault", V_CONF, RULE_FAULT)):
            w = perturbed(cls, lambda: worst_over(v, COARSE, masses=("cap",), mus=(0.3, 0.5)))
            res["%s_%s_half" % (name, wk)] = dict(rule_mm=rule, margin_mm=round(w["worst"]["worst_mm"] - rule, 2), **w)
            print("weakwheel", wk, name, w["worst"], w["falls"], flush=True)
        # the edge on the other side: approach angles mirrored (negative)
        w = perturbed(cls, lambda: worst_over(V_FWD, tuple(-a for a in COARSE[1:]), masses=("cap",), mus=(0.3, 0.5)))
        res["forward_%s_half_mirrored" % wk] = dict(rule_mm=RULE_FWD, margin_mm=round(w["worst"]["worst_mm"] - RULE_FWD, 2), **w)
        print("weakwheel mirrored", wk, w["worst"], flush=True)
    dump("weakwheel", res)


# ------------------------------------------------------------------ G. an arc that tightens on the way to the edge
def tighten():
    """Body speed and yaw follow the arc rule (faster wheel at the forward cap, yaw <= 30 deg/s), but the yaw rises from
    1 deg/s to 30 deg/s over ramp_s while driving: the robot meets the edge during the tightening."""
    arc_yaw = R.ARC["yaw_rate_deg_s"]
    res, worst = [], None
    for ramp in (0.5, 1.0, 2.0):
        for sgn in (1.0, -1.0):
            for head in np.arange(0.0, 90.1, 7.5):
                for start in (15.0, 40.0, 80.0):
                    for mu in (0.3, 0.5):
                        for ph in (0.0, 5.0):
                            st = {"t0": None, "done": False}

                            def rec(sim, st=st):
                                if st["done"]:
                                    return
                                if sim.v_goal == 0.0 and sim.w_goal == 0.0:
                                    st["done"] = True
                                    return
                                if st["t0"] is None:
                                    st["t0"] = sim.d.time
                                f = min(1.0, (sim.d.time - st["t0"]) / ramp)
                                yaw = sgn * (1.0 + f * (arc_yaw - 1.0))
                                v = R.arc_speed(V_FWD, abs(yaw))
                                sim.drive(v, yaw * RAD)
                            r = E.cliff_run(V_FWD, "stand", float(head), False, record=rec, mass="cap", mu=mu, phase_ms=ph,
                                            rules=E._delay_rules(60), start_mm=start, beam_half_deg=CONE, yaw_deg_s=sgn * 1.0,
                                            tmax=2.5 + ramp + 3.0)
                            row = dict(ramp_s=ramp, sign=sgn, heading_deg=float(head), start_mm=start, mu=mu, phase_ms=ph,
                                       worst_mm=round(r["min_over_run_mm"], 2), triggered=r["triggered"], trigger=r["trigger_sensor"], fell=r["fell"])
                            res.append(row)
                            if worst is None or row["worst_mm"] < worst["worst_mm"]:
                                worst = row
        print("tighten ramp", ramp, "worst so far", worst, flush=True)
    trig = [r for r in res if r["triggered"]]
    out = dict(rule_mm=RULE_FWD, runs=len(res), triggered_runs=len(trig), falls=sum(r["fell"] for r in res),
               worst=worst, worst_triggered=min(trig, key=lambda r: r["worst_mm"]) if trig else None, rows=res)
    out["margin_mm"] = round(worst["worst_mm"] - RULE_FWD, 2)
    print("tighten", out["worst"], out["falls"], flush=True)
    dump("tighten", out)


# ------------------------------------------------------------------ H. slope just under the stop slope, worst direction, mu 0.25
def slope():
    res = {}
    for sl in (1.99, 6.9):
        fwd, conf, brk = R.slope_caps(sl)
        for d in (0.0, 90.0, 180.0):
            for name, v, rule in (("forward", fwd, RULE_FWD), ("depth_fault", conf, RULE_FAULT)):
                if sl >= 2.0 and name == "depth_fault":
                    continue        # slope mode: one cap
                w = worst_over(v, COARSE, masses=("design", "cap"), mus=(0.25, 0.3), slope_deg=sl, slope_dir_deg=d, brake_m_s2=brk)
                res["%s_%g_dir%g" % (name, sl, d)] = dict(rule_mm=rule, speed=v, brake=brk, margin_mm=round(w["worst"]["worst_mm"] - rule, 2), **w)
                print("slope", sl, d, name, w["worst"], w["falls"], flush=True)
    dump("slope", res)


# ------------------------------------------------------------------ I. a 5 N shove near an edge; J. posture changes at an edge
def _edge_sim(pose, normal_deg, gap_mm, mu=0.5, mass="cap", cls=None):
    """Settled robot in `pose` with a desk edge whose outward normal is at normal_deg (0 = ahead, 90 = left, 180 = behind),
    placed so that the nearest wheel centre is gap_mm from it."""
    cls = cls or BaseSim
    a = normal_deg * RAD
    nrm = np.array([math.cos(a), math.sin(a)])
    g = cls(pose=pose, mass=mass)
    E.settle(g, pose, 0.6)
    pts = {w: g.d.geom_xpos[g.m.geom(w).id][:2].copy() for w in E.EDGE_WHEELS}
    dmax = max(float(p @ nrm) for p in pts.values())
    e0 = nrm * (dmax + gap_mm / 1000.0)
    sim = cls(pose=pose, extra_world=E.big_desk_xml(e0, nrm), floor=False, mass=mass, floor_friction=mu)
    E.settle(sim, pose, 0.6)
    gid = {w: sim.m.geom(w).id for w in E.EDGE_WHEELS}
    marg = lambda: min(float(((e0 - sim.d.geom_xpos[gid[w]][:2]) @ nrm) * 1000) for w in E.EDGE_WHEELS)
    return sim, marg, nrm


def shove():
    res = []
    for normal in (0.0, 45.0, 90.0, 180.0):
        for mu in (0.3, 0.5):
            for dur in (0.2, 1.0, 3.0):
                sim, marg, nrm = _edge_sim("stand", normal, 15.0, mu=mu)
                m0 = marg()
                lo = m0
                n = int(dur / sim.dt)
                for i in range(n):
                    sim.d.xfrc_applied[1, 0:2] = 5.0 * nrm
                    sim.step()
                    lo = min(lo, marg())
                sim.d.xfrc_applied[1, :] = 0
                for i in range(int(1.0 / sim.dt)):
                    sim.step()
                    lo = min(lo, marg())
                row = dict(edge_normal_deg=normal, mu=mu, shove_s=dur, start_mm=round(m0, 2), closest_mm=round(lo, 2),
                           end_mm=round(marg(), 2), moved_toward_edge_mm=round(m0 - lo, 2), fell=bool(sim.d.qpos[2] < -0.03))
                res.append(row)
                print("shove", row, flush=True)
    dump("shove", dict(rows=res, method="standing robot (hard-cap mass), wheels commanded to zero speed, nearest wheel centre 15 mm "
                                         "from the edge; 5 N horizontal force on the chassis towards the edge for the given time, then 1 s"))


def posture():
    res = []
    seq = {"stand->sit": ("stand", "sit"), "sit->stand": ("sit", "stand"), "stand->tall": ("stand", "tall"), "tall->stand": ("tall", "stand")}
    for lab, (p0, p1) in seq.items():
        for normal in (0.0, 45.0, 90.0, 180.0):
            for mu in (0.3, 0.8):
                sim, marg, nrm = _edge_sim(p0, normal, 15.0, mu=mu)
                m0 = marg()
                lo = m0
                sim.pose_target(p1)
                for i in range(int(2.0 / sim.dt)):
                    sim.step()
                    lo = min(lo, marg())
                row = dict(change=lab, edge_normal_deg=normal, mu=mu, start_mm=round(m0, 2), closest_mm=round(lo, 2), end_mm=round(marg(), 2),
                           moved_toward_edge_mm=round(m0 - lo, 2))
                res.append(row)
                print("posture", row, flush=True)
    dump("posture", dict(rows=res))


# ------------------------------------------------------------------ K. knock off-nominal
def knock():
    kn = R.SL["knock"]
    A = E.S.G.ASSUMED
    k, z = A["tip_stiffness_soft_cap_N_m"], A["tip_dampratio"]
    rows = {}
    for lab, h, kt, zz in (("12_3x_stiffer", 12.0, 3 * k, z), ("12_light_damping", 12.0, k, 0.15), ("15", 15.0, k, z),
                           ("10_soft_0.3k", 10.0, 0.3 * k, z), ("10_10x_stiffer", 10.0, 10 * k, z), ("0_3x_stiffer", 0.0, 3 * k, z),
                           ("5_3x_stiffer", 5.0, 3 * k, z)):
        x = E.knock_tap(kn["final_approach_n1_deg_s"], k_tip=kt, zeta=zz, surface_mm=h, n1_cap=kn["n1_cap_Nm"], lift_mm=kn["final_approach_mm"],
                        press_deg=kn["press_past_contact_deg"], cap_whole_descent=True, press_from_contact=True)
        rows[lab] = dict(surface_mm=h, k_tip=kt, zeta=zz, peak_N=round(x["peak_N"], 2), held_N=round(x["steady_N"], 2))
        print("knock", lab, rows[lab], flush=True)
    dump("knock", dict(rows=rows, limits=dict(impact=kn["impact_force_max_N"], held=kn["held_force_max_N"])))


# ------------------------------------------------------------------ L. the 200 ms slope-mode entry window (level caps on a steep slope)
def window():
    """Slope mode starts only after the slope has been 2 deg or more for 200 ms.  In that window the level caps and the
    2.0 m/s2 brake still apply.  Edge stop at the level caps on 5 and 6.9 deg slopes, and the step-brake margin at 2.0."""
    res = {}
    lvl_brake = R.W["brake_m_s2"]
    for sl in (5.0, 6.9):
        for name, v, rule in (("forward", V_FWD, RULE_FWD), ("depth_fault", V_CONF, RULE_FAULT)):
            w = worst_over(v, COARSE, masses=("design", "cap"), mus=(0.3, 0.5), slope_deg=sl, slope_dir_deg=0.0, brake_m_s2=lvl_brake)
            res["%s_%g_levelcaps" % (name, sl)] = dict(rule_mm=rule, speed=v, brake=lvl_brake, margin_mm=round(w["worst"]["worst_mm"] - rule, 2), **w)
            print("window", sl, name, w["worst"], w["falls"], flush=True)
    for mass in ("design", "cap"):
        for sd in (5.0, 6.9):
            rows = [(round(float(a), 2), E.pitch_over_step(float(a), pose="stand", mass=mass, slope_deg=sd)["tail_off_ms"]) for a in np.arange(3.3, 5.51, 0.05)]
            first = next((a for a, off in rows if off >= 30), None)
            res["brake_%s_%g" % (mass, sd)] = dict(first_tail_lift_m_s2=first, brake=lvl_brake, margin=round(first / lvl_brake, 3) if first else None)
            print("window brake", mass, sd, res["brake_%s_%g" % (mass, sd)], flush=True)
    dump("window", res)


# ------------------------------------------------------------------ M. a chamfered (rounded) desk edge
_BIG = E.big_desk_xml


def chamfer_desk(c_mm):
    """big_desk_xml with a 45 deg chamfer of c_mm at the edge: the flat top ends c_mm before e0 and slopes down to the
    vertical face at e0 (e0 is where the edge figure is measured; the flat top ends c_mm earlier)."""
    c = c_mm / 1000.0

    def xml(e0, n, drop=0.75):
        L, W = 2.0, 3.0
        n = np.asarray(n, float)
        e0 = np.asarray(e0, float)
        ctr = e0 - (L + c) * n
        a = math.atan2(n[1], n[0])
        q = [math.cos(a / 2), 0, 0, math.sin(a / 2)]
        qy = [math.cos(math.pi / 8), 0, math.sin(math.pi / 8), 0]
        w1, x1, y1, z1 = q
        w2, x2, y2, z2 = qy
        qc = [w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
              w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2]
        cc = e0 - c * n
        hs = c / math.sqrt(2)
        return ('<geom name="desk" class="world" type="box" pos="%g %g -0.02" size="%g %g 0.02" quat="%g %g %g %g" material="desk"/>'
                '<geom name="chamfer" class="world" type="box" pos="%g %g %g" size="%g %g %g" quat="%g %g %g %g" material="desk"/>'
                '<geom name="ground" class="world" type="plane" pos="0 0 -%g" size="0 0 0.05" rgba="0.55 0.56 0.58 1"/>'
                % (ctr[0], ctr[1], L, W, *q, cc[0], cc[1], -c, hs, W, hs, *qc, drop))
    return xml


def chamfer():
    res = {}
    spot0 = E._spot_on_desk
    for c_mm in (3.0, 6.0, 10.0):
        E.big_desk_xml = chamfer_desk(c_mm)
        c = c_mm / 1000.0

        def spot(sim, hit, r, c=c):
            # the cone reads the desk while any part of its spot is on the flat top or on the chamfer (the chamfer is
            # never deeper than the 20 mm trigger, so a spot partly on it still reads 'desk')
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
            for name, v, rule in (("forward", V_FWD, RULE_FWD), ("depth_fault", V_CONF, RULE_FAULT)):
                w = worst_over(v, COARSE, masses=("design", "cap"), mus=(0.3, 0.5))
                to_flat = round(w["worst"]["worst_mm"] - c_mm, 2)
                res["%s_chamfer%g" % (name, c_mm)] = dict(rule_mm=rule, closest_to_outer_edge_mm=w["worst"]["worst_mm"],
                                                         closest_to_flat_end_mm=to_flat, margin_vs_flat_end_mm=round(to_flat - rule, 2), **w)
                print("chamfer", c_mm, name, w["worst"], "to flat end", to_flat, w["falls"], flush=True)
        finally:
            E.big_desk_xml = _BIG
            E._spot_on_desk = spot0
    dump("chamfer", res)


PARTS = dict(chamfer=chamfer, window=window, fine=fine, delay=delay, friction=friction, cone=cone, massplus=massplus, weakwheel=weakwheel, tighten=tighten,
             slope=slope, shove=shove, posture=posture, knock=knock)

if __name__ == "__main__":
    for p in sys.argv[1:]:
        t = time.time()
        PARTS[p]()
        print("== %s done in %.0f s" % (p, time.time() - t), flush=True)
