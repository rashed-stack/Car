#!/usr/bin/env python3
"""Revision C motion-safety experiments (design lane "dyn").

Runs the desk-edge, slope, brake and knock checks with the revision C limits read from spec.json (the spec copy with
mech.patch.json and dyn.patch.json applied).  Revision C rules that the spine would enforce are modelled here:

- wheels move only in the standing pose (safety_limits.wheels.travel_poses);
- forward caps (cliff-only and floor-confirmed) from safety_limits.wheels;
- reversing only back along the straight path just driven (safety_limits.wheels.reverse_rule): modelled by
  retrace_run, a forward leg followed by a reverse leg of at most the distance driven, heading held by the IMU;
- slope mode (safety_limits.wheels.slope_mode): at or above its threshold the forward cap, the floor-confirmed boost and
  the brake rate change;
- cliff sensors: every sensor in spec.sensors whose name starts with cliff_ (revision C adds a side pair), each with the
  25 deg cone of safety_limits.cliff.beam (any part of the spot on the desk reads the desk) or a thin ray.

Usage:  python exp_revc.py [part ...]     parts: straight retrace backoff spin arcs slopes brake hold knock ... clip_case (default all)
Results: results/revc_<part>.json.  Every figure is the closest approach of any wheel centre (tyres and tail roller)
to the edge at any time in the run (-999 = fell), worst over the cases listed in the file.
"""
from __future__ import annotations

import math
import os
import sys
import time

import numpy as np

import exp_glide as E
from simlib import RAD, SPEC, Sim, jdump

SL = SPEC["safety_limits"]
W = SL["wheels"]
CL = SL["cliff"]
QUICK = os.environ.get("RISHA_SIM_QUICK", "") == "1"

V_FWD = W["speed_m_s"]
V_CONF = W["speed_floor_confirmed_m_s"]
V_REV = W["reverse_m_s"]
YAW = W["yaw_rate_deg_s"]
ARC = W["arc_rule"]
TRACK = SPEC["undercarriages"]["glide"]["geometry_mm"]["track"] / 1000.0


def arc_speed(cap, yaw_deg_s):
    """Body speed in an arc: the faster drive wheel at the cap in force (arc_rule)."""
    return cap - abs(yaw_deg_s) * RAD * TRACK / 2
SM = W["slope_mode"]
RR = W["reverse_rule"]
RULE_FWD = CL["min_axle_to_edge_mm_worst_case"]
RULE_REV = CL["min_axle_to_edge_mm_reversing"]
RULE_FAULT = CL["min_axle_to_edge_mm_single_fault"]
CONE = CL["beam"]["field_of_view_deg"] / 2.0
STOP_DEG = SL["slope"]["stop_and_sit_deg"]

ANGLES = (0.0, 45.0, 52.5, 88.75) if QUICK else tuple(sorted(set(
    [float(a) for a in np.arange(0.0, 87.51, 2.5)] + [float(a) for a in np.arange(41.25, 58.76, 1.25)] +
    [float(a) for a in np.arange(81.25, 88.76, 1.25)] + [89.5])))
MUS = (0.5,) if QUICK else (0.3, 0.5, 0.8)
MASSES = ("cap",) if QUICK else ("design", "cap")
PHASES = (6.7,) if QUICK else (0.0, 3.3, 6.7)
DELAYS = (45,) if QUICK else (45, 60)
BEAMS = (CONE,) if QUICK else (0.0, CONE)
POSE = "stand"


def _pt(w, **extra):
    return dict(worst_mm=round(E._mo(w), 1), worst_at_rest_mm=round(w["worst_final_mm"], 1), any_fell=w["any_fell"],
                all_triggered=w["all_triggered"], trigger_sensors=w["trigger_sensors"], worst_mass=w["mass"],
                worst_friction=w["floor_friction"], worst_phase_ms=w["phase_ms"], runs=len(w["all_margins_mm"]), **extra)


def _key(dl, beam):
    return "%dms_%s" % (dl, "cone" if beam > 0 else "ray")


def _worst(points, key):
    p = min(points, key=lambda q: q["by"][key]["worst_mm"])
    return dict(angle_deg=p.get("angle_deg", p.get("heading_deg", p.get("approach_deg"))), **p["by"][key])


# ---------------------------------------------------------------------------------------------- straight lines
def straight(record=None):
    """Forward at the cliff-only cap and, as the single fault, at the floor-confirmed cap with the depth sensor wrongly
    confirming floor (cliff sensors alone), every approach angle 0 to 89.5 deg, standing; ray and cone; 45 and 60 ms.
    Information only (refused by the revision C rules): unrestricted straight reversing and forward in the tall pose."""
    t0 = time.time()
    out = {}
    cases = [("forward", V_FWD, False, RULE_FWD, POSE, ANGLES, BEAMS, DELAYS),
             ("depth_fault", V_CONF, False, RULE_FAULT, POSE, ANGLES, BEAMS, DELAYS)]
    if not QUICK:
        mid = tuple(float(a) for a in np.arange(0.0, 67.51, 7.5)) + (52.5,)   # desk_xml: the depth model needs the run-up of a 1.2 m edge
        cases += [("depth_rule", V_CONF, False, RULE_FWD, POSE, tuple(sorted(set(mid))), (CONE,), DELAYS)]
        coarse = tuple(float(a) for a in np.arange(0.0, 87.51, 5.0)) + (77.5, 88.75)
        cases += [("info_reverse_unrestricted", V_REV, True, RULE_REV, POSE, tuple(sorted(set(coarse))), (CONE,), (60,)),
                  ("info_forward_tall", V_FWD, False, RULE_FWD, "tall", tuple(sorted(set(coarse))), (CONE,), (60,))]
    for name, v, rev, rule, pose, angs, beams, delays in cases:
        pts = []
        for ang in angs:
            by = {}
            for dl in delays:
                for b in beams:
                    if name == "depth_rule":     # depth sensor working: it slows the robot to the cliff-only cap before the edge
                        w = E.cliff_worst(v, pose, ang, rev, depth_rule=True, masses=MASSES, mus=MUS, phases=PHASES, rules=E._delay_rules(dl),
                                          beam_half_deg=b, edge=1.2)
                    else:
                        w = E.cliff_worst(v, pose, ang, rev, masses=MASSES, mus=MUS, phases=PHASES, rules=E._delay_rules(dl),
                                          start_mm=E.start_for(v, ang), beam_half_deg=b)
                    by[_key(dl, b)] = _pt(w)
            pts.append(dict(angle_deg=ang, by=by))
        s = dict(case=name, speed_m_s=v, reverse=rev, pose=pose, rule_mm=rule, points=pts)
        s["worst"] = {k: _worst(pts, k) for k in pts[0]["by"]}
        s["worst_all"] = min(s["worst"].values(), key=lambda x: x["worst_mm"])
        s["below_rule"] = sorted(set(p["angle_deg"] for p in pts for k, x in p["by"].items() if x["worst_mm"] < rule))
        out[name] = s
        print("straight %-26s %s  worst %.1f mm at %.2f deg (rule %g) below at %s [%.0f s]" % (
            name, pose, s["worst_all"]["worst_mm"], s["worst_all"]["angle_deg"], rule, s["below_rule"][:12], time.time() - t0), flush=True)
    res = dict(cases=out, angles_deg=list(ANGLES), floor_friction=list(MUS), masses=list(MASSES), phases_ms=list(PHASES),
               edge_to_brake_ms=list(DELAYS), cone_half_deg=CONE, quick=QUICK, wall_s=round(time.time() - t0, 1),
               method="exp_glide.cliff_worst with a placed edge (start_for), worst over mass, friction and phase at each angle, for each "
                      "edge-to-brake time and beam; figure = closest approach of any wheel centre during the run")
    jdump("revc_straight", res)
    return res


# ---------------------------------------------------------------------------------------------- retrace
def _odo(sim):
    """Spine odometry: mean drive-wheel speed (encoders) times the wheel radius (m/s, signed)."""
    q = []
    for a in ("DL", "DR"):
        i = sim.aid[a]
        q.append(sim.d.qvel[sim.m.jnt_dofadr[sim.m.actuator_trnid[i, 0]]])
    return 0.5 * (q[0] + q[1]) * sim.r_wheel


def retrace_run(heading_deg, v_fwd=None, v_rev=None, leg_mm=None, mass="design", mu=0.5, phase_ms=0.0, delay_ms=45, beam_half_deg=CONE,
                start_mm=15.0, slope_deg=0.0, slope_dir_deg=0.0, brake=None, record=None):
    """Revision C reverse rule.  Leg 1: forward at heading_deg to the edge normal (0 = square-on towards the edge, 90 = along it,
    180 = straight away from it) from a start where the first point of the robot to reach the edge line is start_mm from it,
    for leg_mm or until the cliff rule stops it.  Leg 2: reverse at the reverse cap back along the same line for the distance
    leg 1 drove (wheel odometry, capped at the allowance), the heading held on the IMU yaw recorded on leg 1.  The cliff
    rule runs throughout; a sensor already over the drop when leg 2 starts does not trigger until it has read floor again
    (the spine acts on a bit that sets).  Returns closest approach on each leg."""
    v_fwd = V_FWD if v_fwd is None else v_fwd
    v_rev = V_REV if v_rev is None else v_rev
    leg_mm = RR["allowance_max_mm"] if leg_mm is None else leg_mm
    P = dict(E._cliff_params(), **E._delay_rules(delay_ms))
    if brake is not None:
        P["brake"] = brake
    a = heading_deg * RAD
    nrm = np.array([math.cos(a), math.sin(a)])
    pts = E._edge_points(POSE, mass)
    dmax = max(float(p @ nrm) for p in pts.values())
    e0 = nrm * (dmax + start_mm / 1000.0)
    world = E.big_desk_xml(e0, nrm)
    grav = None
    if slope_deg:
        g = SPEC["torque_checks"]["gravity"]
        th, ps = slope_deg * RAD, slope_dir_deg * RAD
        dh = np.array([nrm[0] * math.cos(ps) - nrm[1] * math.sin(ps), nrm[0] * math.sin(ps) + nrm[1] * math.cos(ps)])
        grav = [g * math.sin(th) * dh[0], g * math.sin(th) * dh[1], -g * math.cos(th)]
    sim = Sim(pose=POSE, extra_world=world, floor=False, mass=mass, floor_friction=mu, gravity=grav)
    E.settle(sim, POSE, 0.4)
    names = [s["name"] for s in SPEC["sensors"] if s["name"].startswith("cliff_")]
    expect = {n: E._cliff_expect(n, "standing") for n in names}
    over = {n: 0 for n in names}
    armed = {n: True for n in names}
    gid = {w: sim.m.geom(w).id for w in E.EDGE_WHEELS}
    marg = lambda w: float(((e0 - sim.d.geom_xpos[gid[w]][:2]) @ nrm) * 1000)
    start_margin = min(marg(w) for w in E.EDGE_WHEELS)
    closest = [{w: marg(w) for w in E.EDGE_WHEELS}, {w: 1e9 for w in E.EDGE_WHEELS}]
    leg, odo, allowance = 0, 0.0, None
    yaw_ref = sim.yaw()
    sim.drive(v_fwd, 0.0)
    t0 = sim.d.time
    next_sample = t0 + phase_ms / 1000.0
    pending, trig_t, brake_t, stop_t, fell, trig = [], None, None, None, False, [None, None]
    leg1_stop, leg2_dist = None, 0.0
    tmax = 2.0 + 2 * leg_mm / 1000.0 / v_fwd + leg_mm / 1000.0 / v_rev + 3.0
    while sim.d.time - t0 < tmax:
        sim.step()
        now = sim.d.time
        sp = _odo(sim)
        odo += sp * sim.dt
        if now >= next_sample:
            next_sample += P["sample_ms"] / 1000.0
            for n in names:
                pending.append((now + P["latency_ms"] / 1000.0, n, E._cone_reading(sim, n, beam_half_deg, e0, nrm)))
        keep = []
        for (ta, n, mm) in pending:
            if ta <= now + 1e-12:
                bad = mm > expect[n] + CL["drop_beyond_expected_mm"]
                over[n] = over[n] + 1 if bad else 0
                if not bad:
                    armed[n] = True
                if trig_t is None and armed[n] and over[n] >= P["confirm"]:
                    trig_t, trig[leg] = now, n
            else:
                keep.append((ta, n, mm))
        pending = keep
        if leg == 0:
            if trig_t is not None and brake_t is None and now >= trig_t + P["reaction_ms"] / 1000:
                brake_t = now
                sim.brake = P["brake"]
                sim.drive(0.0, 0.0)
            if brake_t is None and odo >= leg_mm / 1000.0 - v_fwd ** 2 / (2 * W["brake_m_s2"]):
                brake_t = now                      # planned stop at the end of the leg
                sim.drive(0.0, 0.0)
            if brake_t is not None and abs(sim.fwd_speed()) < 0.001 and now > brake_t + 0.3:
                leg, leg1_stop = 1, odo
                allowance = min(odo, RR["allowance_max_mm"] / 1000.0)
                odo2_0 = odo
                for n in names:              # sensors over the drop now do not trigger until they read floor again
                    armed[n] = over[n] == 0
                trig_t, brake_t = None, None
                sim.brake = W["brake_m_s2"]
        else:
            if brake_t is None:
                travelled = odo2_0 - odo
                if trig_t is not None and now >= trig_t + P["reaction_ms"] / 1000:
                    brake_t = now
                    sim.brake = P["brake"]
                    sim.drive(0.0, 0.0)
                elif travelled >= allowance - v_rev ** 2 / (2 * W["brake_m_s2"]):
                    brake_t = now
                    sim.drive(0.0, 0.0)
                else:
                    err = math.atan2(math.sin(sim.yaw() - yaw_ref), math.cos(sim.yaw() - yaw_ref))
                    sim.drive(-v_rev, float(np.clip(-3.0 * err, -0.3, 0.3)))
            elif abs(sim.fwd_speed()) < 0.001 and now > brake_t + 0.3:
                leg2_dist = odo2_0 - odo
                break
        for w in E.EDGE_WHEELS:
            closest[leg][w] = min(closest[leg][w], marg(w))
        if record:
            record(sim)
        if sim.d.qpos[2] < -0.03:
            fell = True
            break
    c1, c2 = min(closest[0].values()), min(closest[1].values())
    return dict(heading_deg=heading_deg, mass=mass, floor_friction=mu, phase_ms=phase_ms, delay_ms=delay_ms, beam_half_deg=beam_half_deg,
                slope_deg=slope_deg, slope_dir_deg=slope_dir_deg, fell=fell, start_margin_mm=start_margin, leg1_mm=None if leg1_stop is None else 1000 * leg1_stop,
                leg2_mm=1000 * leg2_dist, trigger_leg1=trig[0], trigger_leg2=trig[1], closest_leg1_mm=c1,
                closest_leg2_mm=(-999.0 if fell else c2), reverse_minus_forward_mm=(c2 - min(c1, start_margin)) if not fell else -999.0,
                min_over_run_mm=-999.0 if fell else min(c1, c2))


def retrace(record=None):
    """The reverse rule at every heading 0 to 180 deg (towards, along and away from an edge), standing, cone and ray where noted,
    45 and 60 ms, friction, mass, phase.  The figure for the rule is the closest approach on the reverse leg."""
    t0 = time.time()
    heads = (0.0, 60.0, 85.0, 135.0, 180.0) if QUICK else tuple(float(h) for h in np.arange(0.0, 180.01, 7.5)) + (82.5, 86.25, 88.75, 91.25, 93.75, 97.5)
    pts = []
    for h in sorted(set(heads)):
        by = {}
        for dl in DELAYS:
            runs = [retrace_run(h, mass=m, mu=mu, phase_ms=ph, delay_ms=dl) for m in MASSES for mu in MUS for ph in PHASES[::2]]
            wr = min(runs, key=lambda r: r["closest_leg2_mm"])
            by[_key(dl, CONE)] = dict(worst_mm=round(wr["closest_leg2_mm"], 1), worst_leg1_mm=round(min(r["closest_leg1_mm"] for r in runs), 1),
                                      worst_reverse_minus_forward_mm=round(min(r["reverse_minus_forward_mm"] for r in runs), 2),
                                      start_margin_mm=round(min(r["start_margin_mm"] for r in runs), 1),
                                      leg1_mm=[round(r["leg1_mm"] or 0) for r in runs][:3], leg2_mm=round(min(r["leg2_mm"] for r in runs), 1),
                                      any_fell=any(r["fell"] for r in runs), triggers_leg1=sorted(set(str(r["trigger_leg1"]) for r in runs)),
                                      triggers_leg2=sorted(set(str(r["trigger_leg2"]) for r in runs)), worst_mass=wr["mass"], worst_friction=wr["floor_friction"],
                                      runs=len(runs))
        pts.append(dict(heading_deg=h, by=by))
        print("retrace heading %6.2f: %s [%.0f s]" % (h, {k: (x["worst_mm"], x["worst_leg1_mm"], x["worst_reverse_minus_forward_mm"]) for k, x in by.items()},
                                                     time.time() - t0), flush=True)
    res = dict(points=pts, worst={k: _worst(pts, k) for k in pts[0]["by"]}, rule_mm=RULE_REV, allowance_max_mm=RR["allowance_max_mm"],
               v_fwd=V_FWD, v_rev=V_REV, wall_s=round(time.time() - t0, 1),
               method="retrace_run: forward leg (up to the allowance or a cliff stop) from a start 15 mm from the edge line, then reverse back "
                      "along it for the distance driven, heading held; cone beam; figure = closest approach on the reverse leg; "
                      "reverse_minus_forward = reverse-leg closest less the smaller of the start margin and the forward-leg closest")
    jdump("revc_retrace", res)
    return res


# ---------------------------------------------------------------------------------------------- reflex back-off (week-12 demo)
def backoff_run(angle_deg, over_mm, mass="design", mu=0.5, phase_ms=0.0, delay_ms=45, beam_half_deg=CONE, back_edge_mm=None, record=None, speed=None):
    """Week-12 demonstration: the robot is set down standing with its bow over a desk edge (the first bow-sensor spot over_mm
    past the edge, approach angle angle_deg), asked to come forward: the bow row is already set, so forward is refused and
    the spine backs off straight at the reverse cap until the triggered row reads floor (at most cliff back-off mm), then
    sits.  back_edge_mm: also a second, parallel edge behind (a shelf), that far behind the tail-roller centre."""
    P = dict(E._cliff_params(), **E._delay_rules(delay_ms))
    a = angle_deg * RAD
    nrm = np.array([math.cos(a), math.sin(a)])
    pts = E._edge_points(POSE, mass)
    bows = [p for k, p in pts.items() if "bow" in k]
    dmax = max(float(p @ nrm) for p in bows)
    e0 = nrm * (dmax - over_mm / 1000.0)
    if back_edge_mm is None:
        world = E.big_desk_xml(e0, nrm)
    else:
        tail = pts["tail_roller"]
        depth = float((e0 - tail) @ nrm) + back_edge_mm / 1000.0
        c = e0 - nrm * depth / 2
        ang = math.atan2(nrm[1], nrm[0])
        world = ('<geom name="desk" class="world" type="box" pos="%g %g -0.02" size="%g 3 0.02" quat="%g 0 0 %g" material="desk"/>'
                 '<geom name="ground" class="world" type="plane" pos="0 0 -0.75" size="0 0 0.05" rgba="0.55 0.56 0.58 1"/>'
                 % (c[0], c[1], depth / 2, math.cos(ang / 2), math.sin(ang / 2)))
    sim = Sim(pose=POSE, extra_world=world, floor=False, mass=mass, floor_friction=mu)
    E.settle(sim, POSE, 0.4)
    names = [s["name"] for s in SPEC["sensors"] if s["name"].startswith("cliff_")]
    expect = {n: E._cliff_expect(n, "standing") for n in names}
    row = lambda n: E._cliff_row(n)
    rd = {n: E._cone_reading(sim, n, beam_half_deg, e0, nrm) for n in names}
    bad = lambda n, mm: mm > expect[n] + CL["drop_beyond_expected_mm"]
    trig_rows = set(row(n) for n in names if bad(n, rd[n]))
    gid = {w: sim.m.geom(w).id for w in E.EDGE_WHEELS}
    nb = -nrm   # back edge normal
    def marg(w):
        p = sim.d.geom_xpos[gid[w]][:2]
        m1 = float((e0 - p) @ nrm) * 1000
        if back_edge_mm is None:
            return m1
        return min(m1, float(((e0 - nrm * depth) - p) @ nb) * 1000)
    closest = min(marg(w) for w in E.EDGE_WHEELS)
    start = closest
    if "bow" not in trig_rows or any(bad(n, rd[n]) for n in names if row(n) == "stern"):
        return dict(angle_deg=angle_deg, over_mm=over_mm, refused_backoff=True, rows=sorted(trig_rows), min_over_run_mm=closest, moved_mm=0.0)
    backoff = CL["backoff_max_mm"] / 1000.0
    t0, odo, next_sample, pending, stop_t, trig_t, fell = sim.d.time, 0.0, sim.d.time + phase_ms / 1000.0, [], None, None, False
    over = {n: 0 for n in names}
    vb = RR.get("reflex_backoff_speed_m_s", V_REV) if speed is None else speed
    sim.drive(-vb, 0.0)
    while sim.d.time - t0 < 4.0:
        sim.step()
        now = sim.d.time
        odo += -_odo(sim) * sim.dt
        if now >= next_sample:
            next_sample += P["sample_ms"] / 1000.0
            for n in names:
                pending.append((now + P["latency_ms"] / 1000.0, n, E._cone_reading(sim, n, beam_half_deg, e0, nrm)))
        keep = []
        latest = {}
        for (ta, n, mm) in pending:
            if ta <= now + 1e-12:
                latest[n] = mm
                over[n] = over[n] + 1 if bad(n, mm) else 0
                if trig_t is None and row(n) == "stern" and over[n] >= P["confirm"]:
                    trig_t = now
            else:
                keep.append((ta, n, mm))
        pending = keep
        bow_clear = all(not bad(n, latest.get(n, 0.0)) for n in names if row(n) == "bow") if latest else False
        if stop_t is None and (odo >= backoff - vb ** 2 / (2 * W["brake_m_s2"]) or bow_clear):
            stop_t = now
            sim.drive(0.0, 0.0)
        if trig_t is not None and stop_t is None and now >= trig_t + P["reaction_ms"] / 1000:
            stop_t = now
            sim.brake = P["brake"]
            sim.drive(0.0, 0.0)
        closest = min(closest, min(marg(w) for w in E.EDGE_WHEELS))
        if record:
            record(sim)
        if sim.d.qpos[2] < -0.03:
            fell = True
            break
        if stop_t and abs(sim.fwd_speed()) < 0.001 and now > stop_t + 0.3:
            break
    return dict(angle_deg=angle_deg, over_mm=over_mm, back_edge_mm=back_edge_mm, refused_backoff=False, moved_mm=1000 * odo, start_margin_mm=start,
                stern_stop=trig_t is not None, fell=fell, min_over_run_mm=-999.0 if fell else closest)


def backoff(record=None):
    t0 = time.time()
    rows = []
    for ang in (0.0, 15.0, 30.0, 45.0, 60.0):
        for over in (2.0, 10.0, 25.0):
            runs = [backoff_run(ang, over, mass=m, mu=mu, delay_ms=dl) for m in MASSES for mu in MUS for dl in DELAYS]
            w = min(runs, key=lambda r: r["min_over_run_mm"])
            rows.append(dict(angle_deg=ang, bow_spot_past_edge_mm=over, worst_mm=round(w["min_over_run_mm"], 1),
                             placed_margin_mm=round(min(r["min_over_run_mm"] if r["refused_backoff"] else r["start_margin_mm"] for r in runs), 1),
                             worst_change_during_backoff_mm=round(min(0.0 if r["refused_backoff"] else r["min_over_run_mm"] - r["start_margin_mm"] for r in runs), 2),
                             moved_mm=[round(r["moved_mm"], 1) for r in runs][:4], refused=any(r["refused_backoff"] for r in runs), any_fell=any(r.get("fell") for r in runs)))
            print("backoff %4.0f deg, bow %4.1f mm past: worst %.1f mm (placed %.1f, change %.2f), moved %s" % (ang, over, rows[-1]["worst_mm"], rows[-1]["placed_margin_mm"],
                  rows[-1]["worst_change_during_backoff_mm"], rows[-1]["moved_mm"]), flush=True)
    shelf = []
    for be, b in [(x, CONE) for x in (40.0, 30.0, 25.0, 20.0, 15.0, 12.0)] + [(x, 0.0) for x in (25.0, 15.0, 10.0, 6.0)]:
        runs = [backoff_run(0.0, 25.0, mass=m, mu=mu, delay_ms=dl, back_edge_mm=be, beam_half_deg=b) for m in MASSES for mu in MUS for dl in DELAYS]
        w = min(runs, key=lambda r: r["min_over_run_mm"])
        shelf.append(dict(back_edge_behind_tail_mm=be, beam="cone" if b else "ray", worst_mm=round(w["min_over_run_mm"], 1), refused=any(r["refused_backoff"] for r in runs),
                          stern_stop=any(r.get("stern_stop") for r in runs), moved_mm=[round(r["moved_mm"], 1) for r in runs][:4]))
        print("backoff on a shelf (%s), back edge %4.1f mm behind the tail: worst %.1f, refused %s, stern stop %s" % (shelf[-1]["beam"], be, shelf[-1]["worst_mm"], shelf[-1]["refused"], shelf[-1]["stern_stop"]), flush=True)
    res = dict(placed=rows, shelf=shelf, backoff_max_mm=CL["backoff_max_mm"], wall_s=round(time.time() - t0, 1),
               method="backoff_run: set down standing with the first bow spot past a front edge, forward refused, spine backs off straight at the "
                      "reverse cap until the bow row reads floor (cone), at most backoff_max_mm; shelf: a parallel back edge behind the tail")
    jdump("revc_backoff", res)
    return res


# ---------------------------------------------------------------------------------------------- turning on the spot, arcs
def spin(record=None, slope_deg=0.0, slope_dir_deg=0.0, yaw=None, tag="revc_spin", mus=None, delays=None):
    t0 = time.time()
    if yaw is None:                    # revision C: the turn-on-the-spot cap in force (slope mode has its own)
        yaw = SM["turn_on_the_spot_yaw_deg_s"] if slope_deg >= SM["threshold_deg"] else YAW
    brk = slope_caps(slope_deg)[2]
    probe = Sim(pose=POSE, mass="design")
    E.settle(probe, POSE, 0.4)
    gp = lambda n: probe.d.geom_xpos[probe.m.geom(n).id][:2].copy()
    r_tail = float(np.linalg.norm(gp("tail_roller") - 0.5 * (gp("tyre_left") + gp("tyre_right"))))
    approaches = (45.0, 60.0) if QUICK else tuple(float(a) for a in np.arange(0.0, 90.01, 2.5))
    pts = []
    for a in approaches:
        d_mm = 1000 * r_tail * math.sin(a * RAD)
        by = {}
        for dl in (delays or DELAYS):
            for b in BEAMS:
                # turning left only: the robot and its sensors are mirror-symmetric, so turning right at the mirrored edge is the same
                runs = [q for m in MASSES for mu in (mus or MUS) for ph in (0.0, 5.0)
                        for q in [E.spin_edge_run(yaw, d_mm, 30.0, mass=m, mu=mu, phase_ms=ph, pose=POSE,
                                                  rules=E._delay_rules(dl), beam_half_deg=b, slope_deg=slope_deg,
                                                  slope_dir_deg=slope_dir_deg, brake_m_s2=brk)] if q is not None]
                if not runs:
                    continue
                wq = min(runs, key=lambda q: q["min_over_run_mm"])
                by[_key(dl, b)] = dict(worst_mm=round(wq["min_over_run_mm"], 1), any_fell=any(q["fell"] for q in runs),
                                       all_triggered=all(q["triggered"] for q in runs), trigger_sensors=sorted(set(str(q["trigger_sensor"]) for q in runs)),
                                       worst_mass=wq["mass"], worst_friction=wq["floor_friction"], runs=len(runs))
        if by:
            pts.append(dict(approach_deg=a, edge_from_turn_centre_mm=round(d_mm, 1), by=by))
    keys = sorted(set(k for p in pts for k in p["by"]))
    worst = {k: _worst([p for p in pts if k in p["by"]], k) for k in keys}
    res = dict(points=pts, worst=worst, yaw_deg_s=yaw, brake_m_s2=brk, rule_mm=RULE_REV, slope_deg=slope_deg, slope_dir_deg=slope_dir_deg, tail_radius_mm=round(1000 * r_tail, 1), wall_s=round(time.time() - t0, 1),
               method="exp_glide.spin_edge_run (turning left and right) at every approach angle of the tail path to the edge; sensors must start over the desk")
    print("spin %s yaw %g slope %g dir %g: %s [%.0f s]" % (tag, yaw, slope_deg, slope_dir_deg, {k: (x["worst_mm"], x["angle_deg"]) for k, x in worst.items()}, time.time() - t0), flush=True)
    jdump(tag, res)
    return res


def arcs(record=None, slope_deg=0.0, slope_dir_deg=0.0, tag="revc_arcs", heads=None, delays=None):
    t0 = time.time()
    cap, _, br = slope_caps(slope_deg)
    yaw_a = ARC["yaw_rate_deg_s"]
    v_arc = arc_speed(cap, yaw_a)
    heads = heads or ((0.0, 45.0, 90.0) if QUICK else tuple(float(a) for a in np.arange(0.0, 90.01, 7.5)))
    out = {}
    for sgn, side in ((1, "left"), (-1, "right")):
        pts = []
        for h in heads:
            by = {}
            for dl in (delays or DELAYS):
                w = E.cliff_worst(v_arc, POSE, h, False, masses=MASSES, mus=MUS, phases=(0.0, 5.0), rules=E._delay_rules(dl),
                                  start_mm=E.start_for(v_arc, h), yaw_deg_s=sgn * yaw_a, beam_half_deg=CONE, slope_deg=slope_deg,
                                  slope_dir_deg=slope_dir_deg, brake_m_s2=br)
                by[_key(dl, CONE)] = _pt(w)
            pts.append(dict(heading_deg=h, by=by))
        out[side] = dict(points=pts, worst={k: _worst(pts, k) for k in pts[0]["by"]})
        print("arc %s v %.3f yaw %g slope %g turning %s: %s [%.0f s]" % (tag, v_arc, yaw_a, slope_deg, side, {k: (x["worst_mm"], x["angle_deg"]) for k, x in out[side]["worst"].items()}, time.time() - t0), flush=True)
    res = dict(arcs=out, speed_m_s=v_arc, yaw_deg_s=yaw_a, slope_deg=slope_deg, slope_dir_deg=slope_dir_deg, rule_mm=RULE_FWD, wall_s=round(time.time() - t0, 1),
               worst=min((x for o in out.values() for x in o["worst"].values()), key=lambda x: x["worst_mm"]),
               method="cliff_worst with a placed edge, the arc yaw cap and the body speed at which the faster wheel runs at the cap in force (arc_rule), "
                      "turning left and right, cone; reversing arcs are refused by the reverse rule")
    jdump(tag, res)
    return res


# ---------------------------------------------------------------------------------------------- slopes
def slope_caps(slope_deg):
    """(forward cap, floor-confirmed cap, brake) the spine applies on a measured slope (revision C slope mode)."""
    if slope_deg >= SM["threshold_deg"]:
        return SM["speed_m_s"], SM["speed_m_s"], SM["brake_m_s2"]
    return V_FWD, V_CONF, W["brake_m_s2"]


def slopes(record=None):
    """Edge stops on slopes in every direction up to the stop-and-sit slope: just under the slope-mode threshold with the level
    caps, and at the stop-and-sit slope with the slope-mode caps; downhill towards the edge (0), across (90) and uphill (180) and
    two diagonals; cone, 60 ms (the longer time; the 45 ms runs are in straight); retrace and spin too."""
    t0 = time.time()
    angs = (0.0, 52.5, 88.75) if QUICK else (0.0, 20.0, 45.0, 52.5, 60.0, 70.0, 80.0, 85.0, 88.75)
    dirs = (0.0, 90.0) if QUICK else (0.0, 45.0, 90.0, 135.0, 180.0)
    levels = [(SM["threshold_deg"] - 0.01, "under the slope-mode threshold"), (STOP_DEG, "at the stop-and-sit slope")]
    rows = {}
    for sd, lab in levels:
        vf, vc, br = slope_caps(sd)
        for name, v, rule in (("forward", vf, RULE_FWD), ("depth_fault", vc, RULE_FAULT)):
            if name == "depth_fault" and vc == vf:
                continue                      # no floor-confirmed boost in slope mode
            for sdir in dirs:
                pts = []
                for ang in angs:
                    w = E.cliff_worst(v, POSE, ang, False, masses=MASSES, mus=MUS, phases=(0.0, 6.7), rules=E._delay_rules(60),
                                      start_mm=E.start_for(v, ang), beam_half_deg=CONE, slope_deg=sd, slope_dir_deg=sdir, brake_m_s2=br)
                    pts.append(dict(angle_deg=ang, by={"60ms_cone": _pt(w)}))
                k = "%s_%g_dir%g" % (name, round(sd, 2), sdir)
                rows[k] = dict(case=name, slope_deg=sd, slope_dir_deg=sdir, speed_m_s=v, brake_m_s2=br, rule_mm=rule, points=pts,
                               worst=_worst(pts, "60ms_cone"))
                print("slope %-28s v %.2f brake %.1f: worst %.1f at %.2f (%s) [%.0f s]" % (k, v, br, rows[k]["worst"]["worst_mm"], rows[k]["worst"]["angle_deg"],
                                                                                        rows[k]["worst"]["trigger_sensors"], time.time() - t0), flush=True)
        # retrace on the slope
        heads = (0.0, 90.0, 180.0) if QUICK else (0.0, 45.0, 82.5, 90.0, 97.5, 135.0, 180.0)
        for sdir in (0.0, 90.0, 180.0):
            pts = []
            for h in heads:
                runs = [retrace_run(h, v_fwd=vf, mass=m, mu=mu, delay_ms=60, slope_deg=sd, slope_dir_deg=sdir, brake=br) for m in MASSES for mu in MUS]
                wr = min(runs, key=lambda r: r["closest_leg2_mm"])
                pts.append(dict(heading_deg=h, by={"60ms_cone": dict(worst_mm=round(wr["closest_leg2_mm"], 1), any_fell=any(r["fell"] for r in runs),
                                                                    worst_reverse_minus_forward_mm=round(min(r["reverse_minus_forward_mm"] for r in runs), 2),
                                                                    worst_mass=wr["mass"], worst_friction=wr["floor_friction"], runs=len(runs))}))
            k = "retrace_%g_dir%g" % (round(sd, 2), sdir)
            rows[k] = dict(case="retrace", slope_deg=sd, slope_dir_deg=sdir, rule_mm=RULE_REV, points=pts, worst=_worst(pts, "60ms_cone"))
            print("slope %-28s: worst %.1f at heading %.1f [%.0f s]" % (k, rows[k]["worst"]["worst_mm"], rows[k]["worst"]["angle_deg"], time.time() - t0), flush=True)
    res = dict(rows=rows, slope_mode=SM, stop_and_sit_deg=STOP_DEG, wall_s=round(time.time() - t0, 1),
               method="cliff_worst / retrace_run on a desk tilted by slope_deg with the downhill direction slope_dir_deg from the edge normal "
                      "(0 = down towards the edge); caps and brake from the slope mode; cone; 60 ms; design and hard-cap mass; friction 0.3/0.5/0.8")
    jdump("revc_slopes", res)
    return res


def slope_turns(record=None):
    """Turning on the spot and arcs on slopes: just under the slope-mode threshold (level caps) and at the stop-and-sit slope
    (slope-mode caps), downhill towards the edge (0), across (90 and 270: turning is left only, so both sides) and away (180);
    60 ms; spin with ray and cone, arcs with the cone."""
    t0 = time.time()
    levels = [SM["threshold_deg"] - 0.01, STOP_DEG]
    res_spin, ar = {}, {}
    for sd in levels:
        for sdir in (0.0, 90.0, 180.0, 270.0):
            k = "%g_dir%g" % (round(sd, 2), sdir)
            sp = spin(slope_deg=sd, slope_dir_deg=sdir, tag="revc_spin_slope_%s" % k, delays=(60,))
            res_spin[k] = dict(worst=sp["worst"], yaw_deg_s=sp["yaw_deg_s"], brake_m_s2=sp["brake_m_s2"],
                               any_fell=any(x["any_fell"] for p in sp["points"] for x in p["by"].values()))
            if sdir == 270.0:
                continue                   # arcs turn both ways: 90 covers 270
            a_ = arcs(slope_deg=sd, slope_dir_deg=sdir, tag="revc_arcs_slope_%s" % k, heads=(0.0, 15.0, 30.0, 45.0, 52.5, 60.0, 75.0, 90.0), delays=(60,))
            ar[k] = a_["worst"]
    res = dict(spin=res_spin, arcs=ar, slope_mode=SM, stop_and_sit_deg=STOP_DEG, wall_s=round(time.time() - t0, 1),
               spin_worst=min((x for r in res_spin.values() for x in r["worst"].values()), key=lambda x: x["worst_mm"]),
               arcs_worst=min(ar.values(), key=lambda x: x["worst_mm"]),
               method="spin (exp_glide.spin_edge_run) and arcs (cliff_worst) on a desk tilted by slope_deg, downhill slope_dir_deg from the edge "
                      "normal; turn-on-the-spot cap, arc caps and brake from the rules in force at that slope")
    jdump("revc_slope_turns", res)
    return res


# ---------------------------------------------------------------------------------------------- brake margin, slope holds
def brake(record=None):
    t0 = time.time()
    out = {}
    for mass in MASSES:
        for sd in (0.0, SM["threshold_deg"] - 0.01, SM["threshold_deg"], 5.0, STOP_DEG):
            rows = [(round(float(a), 2), E.pitch_over_step(float(a), pose=POSE, mass=mass, slope_deg=sd)["tail_off_ms"]) for a in np.arange(3.3, 5.51, 0.05)]
            first = next((a for a, off in rows if off >= 30), None)
            br = slope_caps(sd)[2]
            out["%s_%g" % (mass, round(sd, 2))] = dict(mass=mass, slope_deg=sd, first_tail_lift_m_s2=first, brake_m_s2=br, margin=round(first / br, 3) if first else None)
            print("brake %s slope %.2f: tail lift at %s m/s2, brake %.1f, margin %s" % (mass, sd, first, br, out["%s_%g" % (mass, round(sd, 2))]["margin"]), flush=True)
    res = dict(rows=out, worst_margin=min(x["margin"] for x in out.values()), rule=SPEC["stability"]["brake_margin_min_rule"], pose=POSE,
               method="exp_glide.pitch_over_step (step brake, tail unloaded 30 ms or more), 0.05 m/s2 grid, standing (the only travelling pose), "
                      "facing down the slope; brake = the slope-mode brake at or above the threshold", wall_s=round(time.time() - t0, 1))
    jdump("revc_brake", res)
    return res


def hold(record=None):
    t0 = time.time()
    out = {}
    for mu in ((0.3,) if QUICK else (0.3, 0.4, 0.5)):
        for d in ("side", "front", "rear"):
            r = E.slope_threshold(POSE, d, mu)
            out["%s_%g" % (d, mu)] = r
            print("hold standing %s mu %.1f: %s [%.0f s]" % (d, mu, {k: r[k] for k in r if k in ("first_failure_deg", "holds_deg")}, time.time() - t0), flush=True)
    jdump("revc_hold", dict(rows=out, pose=POSE, stop_and_sit_deg=STOP_DEG, wall_s=round(time.time() - t0, 1),
                            method="exp_glide.slope_threshold: bisection on held slopes, 15 s hold, 0.25 deg"))
    return out


# ---------------------------------------------------------------------------------------------- knock
def knock(record=None):
    kn = SL["knock"]
    A = E.S.G.ASSUMED
    k_soft, zeta = A["tip_stiffness_soft_cap_N_m"], A["tip_dampratio"]
    rows = {}
    for h in (-10.0, 0.0, 2.5, 5.0, 8.0, 10.0, 12.0):
        rows["%g" % h] = E.knock_tap(kn["final_approach_n1_deg_s"], k_tip=k_soft, zeta=zeta, surface_mm=h, n1_cap=kn["n1_cap_Nm"],
                                     lift_mm=kn["final_approach_mm"], press_deg=kn["press_past_contact_deg"], cap_whole_descent=True, press_from_contact=True)
    for lab, kt, z in (("10_tip_3x_stiffer", 3 * k_soft, zeta), ("10_light_damping", k_soft, 0.15)):
        rows[lab] = E.knock_tap(kn["final_approach_n1_deg_s"], k_tip=kt, zeta=z, surface_mm=10.0, n1_cap=kn["n1_cap_Nm"], lift_mm=kn["final_approach_mm"],
                                press_deg=kn["press_past_contact_deg"], cap_whole_descent=True, press_from_contact=True)
    for k, x in rows.items():
        print("knock rev C %-18s surface %+5.1f mm: move %.1f N, press %.1f N, peak %.1f N, held %.2f N" % (k, x["surface_mm"], x["peak_move_N"], x["peak_press_N"], x["peak_N"], x["steady_N"]), flush=True)
    inb = [x for k, x in rows.items() if abs(x["surface_mm"]) <= kn.get("surface_tolerance_mm", 10.0) + 1e-9]
    res = dict(rows=rows, worst_impact_N=max(x["peak_N"] for x in inb), worst_held_N=max(x["steady_N"] for x in inb),
               limits=dict(impact=kn["impact_force_max_N"], held=kn["held_force_max_N"]), profile=kn["profile"],
               method="exp_glide.knock_tap with the revision C profile from spec (cap for the whole descent, press from measured contact)")
    jdump("revc_knock", res)
    return res


# ---------------------------------------------------------------------------------------------- placed, then asked forward
def placed_forward(record=None):
    """Week-12 demonstration, first half: the robot is set down standing with the leading cliff-sensor floor spot already
    past the edge by up to 10 mm (with the cone the partly covered spot still reads desk), then commanded forward at the
    cliff-only cap from rest (planned acceleration).  Closest approach of any wheel centre, and how much closer than where it
    was placed."""
    t0 = time.time()
    angs = tuple(float(a) for a in np.arange(0.0, 87.51, 7.5)) + (88.75,)
    offs = (0.0, -3.0, -6.0, -10.0)
    rows = []
    for off in offs:
        for ang in angs:
            by = {}
            a = ang * RAD
            nrm = np.array([math.cos(a), math.sin(a)])
            for dl in DELAYS:
                runs = []
                for m in MASSES:
                    pts = E._edge_points(POSE, m)
                    dmax = max(float(p @ nrm) for p in pts.values())
                    start_w = min(dmax + off / 1000.0 - float(pts[w] @ nrm) for w in E.EDGE_WHEELS) * 1000
                    for mu in MUS:
                        for ph in (0.0, 6.7):
                            r = E.cliff_run(V_FWD, POSE, ang, False, mass=m, mu=mu, phase_ms=ph, rules=E._delay_rules(dl), start_mm=off, beam_half_deg=CONE)
                            r["start_wheel_mm"] = start_w
                            runs.append(r)
                w = min(runs, key=lambda r: r["min_over_run_mm"])
                by[_key(dl, CONE)] = dict(worst_mm=round(w["min_over_run_mm"], 1), placed_wheel_mm=round(w["start_wheel_mm"], 1),
                                          worst_change_mm=round(min(r["min_over_run_mm"] - r["start_wheel_mm"] for r in runs), 1),
                                          peak_speed_m_s=round(max(r["peak_speed"] for r in runs), 3), any_fell=any(r["fell"] for r in runs),
                                          all_triggered=all(r["triggered"] for r in runs), trigger_sensors=sorted(set(str(r["trigger_sensor"]) for r in runs)),
                                          worst_mass=w["mass"], worst_friction=w["floor_friction"], runs=len(runs))
            rows.append(dict(spot_past_edge_mm=-off, angle_deg=ang, by=by))
            x = by[_key(DELAYS[-1], CONE)]          # closeout: 60 ms in a full run; quick mode has 45 ms only (was a KeyError)
            print("placed_forward spot %4.1f mm past, %5.2f deg: worst %.1f mm (placed %.1f, change %.1f, peak %.3f m/s) [%.0f s]" % (
                -off, ang, x["worst_mm"], x["placed_wheel_mm"], x["worst_change_mm"], x["peak_speed_m_s"], time.time() - t0), flush=True)
    res = dict(rows=rows, speed_m_s=V_FWD, cone_half_deg=CONE, wall_s=round(time.time() - t0, 1),
               worst=min((dict(spot_past_edge_mm=r["spot_past_edge_mm"], angle_deg=r["angle_deg"], key=k, **x) for r in rows for k, x in r["by"].items()),
                         key=lambda q: q["worst_mm"]),
               worst_change=min((dict(spot_past_edge_mm=r["spot_past_edge_mm"], angle_deg=r["angle_deg"], key=k, **x) for r in rows for k, x in r["by"].items()),
                                key=lambda q: q["worst_change_mm"]),
               method="cliff_run from rest with start_mm <= 0 (the leading floor spot placed past the edge), forward cap, planned acceleration, cone; "
                      "design and hard-cap mass, friction 0.3/0.5/0.8, two phases, 45 and 60 ms")
    jdump("revc_placed_forward", res)
    return res


# ---------------------------------------------------------------------------------------------- finer start and phase near the worst
def forward_fine(record=None):
    """Near the worst angles of the sweeps, a finer grid of start position (from rest, the leading floor spot 1 mm past to 10 mm
    short of the edge) and sensor sampling phase (2.5 ms steps); cone, 60 ms."""
    t0 = time.time()
    out = {}
    for name, v, rule, angs in (("forward", V_FWD, RULE_FWD, (47.5, 48.75, 50.0, 51.25, 52.5, 53.75, 55.0, 56.25)),
                                ("depth_fault", V_CONF, RULE_FAULT, (0.0, 2.5, 5.0))):
        worst, n = None, 0
        for ang in angs:
            for off in (-1.0, 0.0, 1.0, 3.0, 6.0, 8.0, 10.0):      # audit-fix A8: start offsets to 10 mm (the audit's finer grid found the depth-fault worst at 10)
                for m in MASSES:
                    for mu in MUS:
                        for ph in (0.0, 2.5, 5.0, 7.5):
                            r = E.cliff_run(v, POSE, ang, False, mass=m, mu=mu, phase_ms=ph, rules=E._delay_rules(60), start_mm=off, beam_half_deg=CONE)
                            n += 1
                            if worst is None or r["min_over_run_mm"] < worst["worst_mm"]:
                                worst = dict(worst_mm=round(r["min_over_run_mm"], 2), angle_deg=ang, start_mm=off, mass=m, friction=mu, phase_ms=ph,
                                             fell=r["fell"], trigger_sensor=r["trigger_sensor"])
        out[name] = dict(speed_m_s=v, rule_mm=rule, runs=n, worst=worst)
        print("forward_fine %s %.3f m/s: worst %s (%d runs) [%.0f s]" % (name, v, worst, n, time.time() - t0), flush=True)
    jdump("revc_forward_fine", dict(cases=out, wall_s=round(time.time() - t0, 1),
                                    method="cliff_run from rest, start_mm -1..10, phases 0/2.5/5/7.5 ms, design and hard-cap mass, friction 0.3/0.5/0.8, cone, 60 ms"))
    return out


# ---------------------------------------------------------------------------------------------- audit-fix A1: pose changes at an edge
PO = SL["posture"]
WH = PO.get("wheel_hold") or {}
J = E.J


def _hip_move(sim, pose, rate_deg_s, seconds, marg, hold=True, record=None):
    """Move both hips to `pose` at rate_deg_s with the revision C wheel hold (posture.wheel_hold) on or off; returns the
    closest approach (mm) during the move.  record: optional hook called with the Sim after every step (media.py)."""
    ang = sim.b.ref["HL"] if pose == "sit" else J["HL"]["poses_deg"][pose]
    cap = sim.m.actuator_ctrlrange[sim.aid["HL"], 1]
    sim.pose_wheel_hold = hold
    sim.drive(0.0, 0.0)
    for k in ("HL", "HR"):
        sim.set_target(k, ang * RAD, min(1.0, rate_deg_s * RAD / cap))
    lo = marg()
    for _ in range(int(seconds / sim.dt)):
        sim.step()
        if record is not None:
            record(sim)
        lo = min(lo, marg())
    return lo


def _edge_world_sim(pose, normal_deg, gap_mm, mass, mu):
    """Settled robot in `pose` with a desk edge whose outward normal is at normal_deg (0 = ahead, 90 = left, 180 = behind),
    the nearest wheel centre gap_mm from it."""
    a = normal_deg * RAD
    nrm = np.array([math.cos(a), math.sin(a)])
    g = Sim(pose=pose, mass=mass)
    E.settle(g, pose, 0.6)
    pts = {w: g.d.geom_xpos[g.m.geom(w).id][:2].copy() for w in E.EDGE_WHEELS}
    dmax = max(float(p @ nrm) for p in pts.values())
    e0 = nrm * (dmax + gap_mm / 1000.0)
    sim = Sim(pose=pose, extra_world=E.big_desk_xml(e0, nrm), floor=False, mass=mass, floor_friction=mu)
    E.settle(sim, pose, 0.6)
    gid = {w: sim.m.geom(w).id for w in E.EDGE_WHEELS}
    marg = lambda: min(float(((e0 - sim.d.geom_xpos[gid[w]][:2]) @ nrm) * 1000) for w in E.EDGE_WHEELS)
    return sim, marg


def _backoff_then_poses(sim, e0, nrm, row, sign, marg, beam=CONE, poses=(("sit", None), ("stand", None), ("tall", None), ("stand", None)),
                        record=None):
    """After a cliff stop: the reflex back-off away from the tripped row (sign +1 forward, -1 reverse) at the reverse cap
    until that row reads floor (cone) or backoff_max_mm, then the pose sequence with the wheel hold.  Returns closest
    approach over the back-off and the poses, and the closest per phase.  record: optional hook called with the Sim
    after every step (media.py); with record=None the run is the one it always was."""
    names = [q["name"] for q in SPEC["sensors"] if q["name"].startswith("cliff_") and E._cliff_row(q["name"]) == row]
    expect = {n: E._cliff_expect(n, "standing") for n in names}
    lo, per = marg(), {}
    odo = 0.0
    sim.brake = W["brake_m_s2"]
    sim.drive(sign * V_REV, 0.0)
    t0 = sim.d.time
    while sim.d.time - t0 < 2.0:
        sim.step()
        if record is not None:
            record(sim)
        odo += abs(_odo(sim)) * sim.dt
        lo = min(lo, marg())
        clear = all(E._cone_reading(sim, n, beam, e0, nrm) <= expect[n] + CL["drop_beyond_expected_mm"] for n in names)
        if clear or odo >= CL["backoff_max_mm"] / 1000.0 - V_REV ** 2 / (2 * W["brake_m_s2"]):
            break
    sim.drive(0.0, 0.0)
    for _ in range(int(0.3 / sim.dt)):
        sim.step()
        if record is not None:
            record(sim)
        lo = min(lo, marg())
    per["backoff"] = round(lo, 2)
    per["backoff_mm"] = round(1000 * odo, 1)
    for i, (pose, rate) in enumerate(poses):
        r = rate or (PO["reflex_sit_rate_deg_s"] if (i == 0 and pose == "sit") else PO["posture_rate_deg_s"])
        x = _hip_move(sim, pose, r, 2.0, marg, hold=True, record=record)
        per["%d_%s" % (i, pose)] = round(x, 2)
        lo = min(lo, x)
    return lo, per


# ---------------------------------------------------------------------------------------------- round 7: the desk-edge clip's own case
def desk_edge_clip_run(record=None, tail_s=0.0):
    """The desk-edge film clip's own case (media.py clip_cliff): standing, the cliff-only cap, head-on (0 deg), the
    spec's cone and cliff timing, design mass, the edge 400 mm ahead (exp_glide.cliff_run defaults); then the reflex
    back-off away from the bow row and the sit at the reflex rate with the wheel hold (as in pose_change).  Returns the
    figures; record is called with the Sim after every step; tail_s of plain stepping after the sit (for the clip only;
    the figures are taken before it)."""
    hold = {}

    def keep(s_):
        hold["sim"] = s_
        if record is not None:
            record(s_)
    r = E.cliff_run(W["speed_m_s"], "stand", 0.0, False, record=keep, beam_half_deg=CONE)
    sim = hold["sim"]
    e0, nrm = np.array([0.40, 0.0]), np.array([1.0, 0.0])
    gid = {w: sim.m.geom(w).id for w in E.EDGE_WHEELS}
    marg = lambda: min(float(((e0 - sim.d.geom_xpos[gid[w]][:2]) @ nrm) * 1000) for w in E.EDGE_WHEELS)
    at_stop = marg()
    lo, per = _backoff_then_poses(sim, e0, nrm, "bow", -1.0, marg, poses=(("sit", None),), record=record)
    out = dict(trigger=r["trigger_sensor"], closest_during_stop_mm=round(r["min_over_run_mm"], 2), at_rest_mm=round(at_stop, 2),
               backoff_mm=per["backoff_mm"], closest_after_stop_mm=round(lo, 2), phases=per, end_mm=round(marg(), 2),
               fell=bool(r["fell"] or sim.d.qpos[2] < -0.03), sim_time_s=round(float(sim.d.time), 3))
    for _ in range(int(tail_s / sim.dt)):
        sim.step()
        if record is not None:
            record(sim)
    return out


def clip_case(record=None):
    """Round 7 (row 21): the stored result of the desk-edge clip's own case, which media.py replays and checks before it
    keeps the clip; for context, the 18 head-on cases with the pose_change sweep's settings (60 ms, start_for, both
    masses, three frictions, three phases).  Written to results/desk_edge_clip.json (no revc_ prefix: it is not a claim
    and the report's stamp count stays as it was)."""
    t0 = time.time()
    clip = desk_edge_clip_run(record=record)
    print("clip_case clip's own case: %s [%.0f s]" % (clip, time.time() - t0), flush=True)
    rows = []
    for m in MASSES:
        for mu in MUS:
            for ph in PHASES:
                hold = {}
                st = E.start_for(V_FWD, 0.0)
                r = E.cliff_run(V_FWD, POSE, 0.0, False, record=lambda s_, h=hold: h.__setitem__("sim", s_), mass=m, mu=mu, phase_ms=ph,
                                rules=E._delay_rules(60), start_mm=st, beam_half_deg=CONE)
                sim = hold["sim"]
                nrm = np.array([1.0, 0.0])
                pts = E._edge_points(POSE, m)
                e0 = nrm * (max(float(p @ nrm) for p in pts.values()) + st / 1000.0)
                gid = {w: sim.m.geom(w).id for w in E.EDGE_WHEELS}
                marg = lambda: min(float(((e0 - sim.d.geom_xpos[gid[w]][:2]) @ nrm) * 1000) for w in E.EDGE_WHEELS)
                lo, per = _backoff_then_poses(sim, e0, nrm, "bow", -1.0, marg, poses=(("sit", None),))
                rows.append(dict(mass=m, mu=mu, phase_ms=ph, trigger=r["trigger_sensor"], stop_mm=round(r["min_over_run_mm"], 2),
                                 backoff_mm=per["backoff_mm"], after_stop_closest_mm=round(lo, 2), end_mm=round(marg(), 2),
                                 fell=bool(r["fell"] or sim.d.qpos[2] < -0.03)))
    print("clip_case sweep head-on rows: %d, end %.2f to %.2f mm [%.0f s]" % (len(rows), min(x["end_mm"] for x in rows), max(x["end_mm"] for x in rows),
                                                                             time.time() - t0), flush=True)
    res = dict(clip=clip, sweep_head_on=rows, quick=QUICK,
               settings=dict(speed_m_s=W["speed_m_s"], pose="stand", angle_deg=0.0, mass="design", beam_half_deg=CONE, edge_ahead_mm=400.0,
                             cliff_timing="exp_glide.cliff_run defaults (the spec's own cliff timing)", backoff_row="bow", then="sit at the reflex rate, wheel hold on"),
               method="round 7 row 21: the desk-edge clip's own case (media.py clip_cliff), then the reflex back-off away from the bow row "
                      "(reverse cap, until the row reads floor or backoff_max_mm) and the sit; closest approach of any wheel centre to the edge. "
                      "sweep_head_on: the pose_change forward sequence's 0 degree cases (60 ms, start_for) with the sit only, for context")
    jdump("desk_edge_clip", res)
    return res


def pose_change(record=None):
    """Audit-fix A1.  (1) Pose changes with nothing driving, the nearest wheel 15 mm from an edge in eight directions, with
    the revision C wheel hold (posture.wheel_hold) and, for information, without it.  (2) Whole sequences: the forward cliff
    stop, the reflex back-off and sit, then stand, tall, stand; and the retrace (reverse) stop on an edge behind, the
    back-off forward and the same poses.  Closest approach of any wheel centre."""
    t0 = time.time()
    reflex, posture_rate = PO["reflex_sit_rate_deg_s"], PO["posture_rate_deg_s"]
    changes = [("stand", "sit", reflex), ("stand", "sit", posture_rate), ("sit", "stand", posture_rate), ("stand", "tall", posture_rate),
               ("tall", "stand", posture_rate), ("tall", "sit", reflex)]
    normals = (0.0, 180.0) if QUICK else tuple(float(a) for a in np.arange(0.0, 359.9, 45.0))
    mus = (0.5,) if QUICK else (0.3, 0.8)
    grid = []
    for p0, p1, rate in changes:
        for hold in (True, False):
            worst = None
            for nm in normals:
                for m in MASSES:
                    for mu in mus:
                        sim, marg = _edge_world_sim(p0, nm, 15.0, m, mu)
                        m0 = marg()
                        lo = _hip_move(sim, p1, rate, 2.0, marg, hold=hold)
                        row = dict(start_mm=round(m0, 2), closest_mm=round(lo, 2), end_mm=round(marg(), 2), toward_mm=round(m0 - lo, 2),
                                   edge_normal_deg=nm, mass=m, mu=mu, fell=bool(sim.d.qpos[2] < -0.03))
                        if worst is None or row["closest_mm"] < worst["closest_mm"]:
                            worst = row
            grid.append(dict(change="%s->%s" % (p0, p1), rate_deg_s=rate, wheel_hold=hold, worst=worst))
            print("pose_change %-12s %4.1f deg/s hold %-5s: worst %s [%.0f s]" % ("%s->%s" % (p0, p1), rate, hold, worst, time.time() - t0), flush=True)
    # round trip from standing (a robot only reaches tall by standing up in place)
    trips = []
    for seq in (("tall", "stand"), ("sit", "stand"), ("tall", "sit", "stand")):
        worst = None
        for nm in normals:
            for m in MASSES:
                for mu in mus:
                    sim, marg = _edge_world_sim("stand", nm, 15.0, m, mu)
                    m0, lo = marg(), marg()
                    for i, p in enumerate(seq):
                        lo = min(lo, _hip_move(sim, p, reflex if (p == "sit" and i > 0 and seq[i - 1] == "tall") else posture_rate, 2.0, marg))
                    row = dict(start_mm=round(m0, 2), closest_mm=round(lo, 2), toward_mm=round(m0 - lo, 2), edge_normal_deg=nm, mass=m, mu=mu)
                    if worst is None or row["toward_mm"] > worst["toward_mm"]:
                        worst = row
        trips.append(dict(sequence="stand->" + "->".join(seq), worst=worst))
        print("pose_change round trip %s: %s [%.0f s]" % (trips[-1]["sequence"], worst, time.time() - t0), flush=True)
    # whole sequences after a cliff stop
    seqs = {}
    angs = (0.0, 52.5) if QUICK else (0.0, 30.0, 45.0, 50.0, 52.5, 55.0, 60.0, 75.0, 88.75)
    worst = None
    for ang in angs:
        for m in MASSES:
            for mu in MUS:
                for ph in PHASES:
                    hold = {}
                    st = E.start_for(V_FWD, ang)
                    r = E.cliff_run(V_FWD, POSE, ang, False, record=lambda s_, h=hold: h.__setitem__("sim", s_), mass=m, mu=mu, phase_ms=ph,
                                    rules=E._delay_rules(60), start_mm=st, beam_half_deg=CONE)
                    sim = hold["sim"]
                    a = ang * RAD
                    nrm = np.array([math.cos(a), math.sin(a)])
                    pts = E._edge_points(POSE, m)
                    e0 = nrm * (max(float(p @ nrm) for p in pts.values()) + st / 1000.0)
                    gid = {w: sim.m.geom(w).id for w in E.EDGE_WHEELS}
                    marg = lambda: min(float(((e0 - sim.d.geom_xpos[gid[w]][:2]) @ nrm) * 1000) for w in E.EDGE_WHEELS)
                    lo, per = _backoff_then_poses(sim, e0, nrm, "bow", -1.0, marg)
                    row = dict(angle_deg=ang, mass=m, mu=mu, phase_ms=ph, stop_mm=round(r["min_over_run_mm"], 2), sequence_closest_mm=round(min(lo, r["min_over_run_mm"]), 2),
                               after_stop_closest_mm=round(lo, 2), phases=per, trigger=r["trigger_sensor"], fell=r["fell"] or bool(sim.d.qpos[2] < -0.03))
                    if worst is None or row["after_stop_closest_mm"] < worst["after_stop_closest_mm"]:
                        worst = row
    seqs["forward_stop_backoff_poses"] = dict(rule_mm=RULE_FWD, worst=worst)
    print("pose_change forward stop + back-off + sit/stand/tall/stand: %s [%.0f s]" % (worst, time.time() - t0), flush=True)
    worst = None
    heads = (180.0,) if QUICK else (97.5, 120.0, 135.0, 150.0, 165.0, 172.5, 180.0)
    for h in heads:
        for m in MASSES:
            for mu in MUS:
                for ph in (0.0, 6.7):
                    hold = {}
                    r = retrace_run(h, mass=m, mu=mu, phase_ms=ph, delay_ms=60, record=lambda s_, hh=hold: hh.__setitem__("sim", s_))
                    sim = hold["sim"]
                    a = h * RAD
                    nrm = np.array([math.cos(a), math.sin(a)])
                    pts = E._edge_points(POSE, m)
                    e0 = nrm * (max(float(p @ nrm) for p in pts.values()) + 15.0 / 1000.0)
                    gid = {w: sim.m.geom(w).id for w in E.EDGE_WHEELS}
                    marg = lambda: min(float(((e0 - sim.d.geom_xpos[gid[w]][:2]) @ nrm) * 1000) for w in E.EDGE_WHEELS)
                    if r["trigger_leg2"]:
                        lo, per = _backoff_then_poses(sim, e0, nrm, E._cliff_row(r["trigger_leg2"]), +1.0, marg)
                    else:                       # the retrace ended without a trip: the idle rule sits it after 20 s, then the brain may stand
                        per = {}
                        lo = marg()
                        for i, (p, rr) in enumerate((("sit", posture_rate), ("stand", posture_rate), ("tall", posture_rate), ("stand", posture_rate))):
                            x = _hip_move(sim, p, rr, 2.0, marg)
                            per["%d_%s" % (i, p)] = round(x, 2)
                            lo = min(lo, x)
                    row = dict(heading_deg=h, mass=m, mu=mu, phase_ms=ph, reverse_leg_closest_mm=round(r["closest_leg2_mm"], 2), after_stop_closest_mm=round(lo, 2),
                               trigger_leg2=r["trigger_leg2"], phases=per, fell=r["fell"] or bool(sim.d.qpos[2] < -0.03))
                    if worst is None or row["after_stop_closest_mm"] < worst["after_stop_closest_mm"]:
                        worst = row
    seqs["retrace_stop_backoff_poses"] = dict(rule_mm=RULE_REV, worst=worst)
    print("pose_change retrace stop + back-off + sit/stand/tall/stand: %s [%.0f s]" % (worst, time.time() - t0), flush=True)
    res = dict(grid=grid, round_trips=trips, sequences=seqs, wheel_hold=WH, wall_s=round(time.time() - t0, 1),
               method="audit-fix A1: (1) settled robot, nearest wheel centre 15 mm from an edge (normal 0 = ahead ... 315), hips moved at the posture "
                      "or reflex rate, nothing driven, wheel hold on (spec rule) or off (information); design and hard-cap mass, friction 0.3/0.8. "
                      "(2) cliff_run (forward, cone, 60 ms) or retrace_run, then the reflex back-off away from the tripped row until it reads floor "
                      "(at most backoff_max_mm, reverse cap) and sit (reflex rate), stand, tall, stand with the wheel hold; closest approach of any wheel centre")
    jdump("revc_pose_change", res)
    return res


# ---------------------------------------------------------------------------------------------- audit-fix A2: entering slope mode
def _slope_hook(slope_deg, nrm, ramp_start_s, ramp_s, state):
    """record() hook for cliff_run: the desk tilts down towards the edge from 0 to slope_deg over ramp_s starting ramp_start_s
    after the start (gravity turned), and the spine's slope mode starts on the first sampled reading (10 ms, 5 ms latency) of
    the threshold or more: forward cap and brake to the slope-mode values (a robot above the slope cap brakes to it at the
    slope-mode brake), and every later brake at the slope-mode rate."""
    g = SPEC["torque_checks"]["gravity"]
    cl = CL

    def hook(sim):
        if state.get("t0") is None:
            state["t0"] = sim.d.time - sim.dt
            state["next"] = state["t0"]
            state["pending"] = []
        t = sim.d.time - state["t0"]
        f = min(1.0, max(0.0, (t - ramp_start_s) / ramp_s)) if ramp_s > 0 else (1.0 if t >= ramp_start_s else 0.0)
        th = slope_deg * f * RAD
        sim.m.opt.gravity[:] = [g * math.sin(th) * nrm[0], g * math.sin(th) * nrm[1], -g * math.cos(th)]
        if sim.d.time >= state["next"]:
            state["next"] += cl["sensor_sample_period_ms"] / 1000.0
            state["pending"].append((sim.d.time + cl["sensor_latency_ms"] / 1000.0, slope_deg * f))
        while state["pending"] and state["pending"][0][0] <= sim.d.time + 1e-12:
            _, rd = state["pending"].pop(0)
            if rd >= SM["threshold_deg"] and not state.get("on"):
                state["on"], state["on_t"] = True, t
        if state.get("on"):
            sim.brake = SM["brake_m_s2"]
            if sim.v_goal > SM["speed_m_s"]:
                sim.drive(SM["speed_m_s"], sim.w_goal)
        state["peak_v_on"] = max(state.get("peak_v_on", 0.0), abs(sim.fwd_speed()) if state.get("on") else 0.0)
    return hook


def slope_entry(record=None):
    """Audit-fix A2.  (1) Set down or started on a slope: slope mode is on before the wheels start (first reading over the
    threshold; the wheels wait start_settle_ms), so the slope caps apply from rest: slopes 2, 5 and the stop-and-sit slope less
    0.1, downhill to the edge.  (2) The slope rises under a robot already at the level cap: the desk tilts from 0 to 5 or 6.9 deg
    over 0.1, 0.3 or 1.0 s, at several distances from the edge; slope mode starts on the first reading over the threshold.
    (3) The brake margin if an emergency stop comes in the 15 ms before the first reading, at the level brake, on the
    steepest slope the fastest ramp can reach in that time."""
    t0 = time.time()
    out = {}
    angs = (0.0, 52.5) if QUICK else tuple(float(a) for a in np.arange(0.0, 87.51, 2.5)) + (88.75, 89.5)
    for sd in ((STOP_DEG - 0.1,) if QUICK else (SM["threshold_deg"], 5.0, STOP_DEG - 0.1)):
        vf, vc, br = slope_caps(sd)
        pts = []
        for ang in angs:
            w = E.cliff_worst(vf, POSE, ang, False, masses=MASSES, mus=MUS, phases=(0.0, 3.3, 6.7), rules=E._delay_rules(60),
                              start_mm=E.start_for(vf, ang), beam_half_deg=CONE, slope_deg=sd, slope_dir_deg=0.0, brake_m_s2=br)
            pts.append(dict(angle_deg=ang, by={"60ms_cone": _pt(w)}))
        out["start_on_slope_%g" % sd] = dict(slope_deg=sd, speed_m_s=vf, brake_m_s2=br, rule_mm=RULE_FWD, worst=_worst(pts, "60ms_cone"), points=pts)
        print("slope_entry start on %g deg (v %.2f, brake %.1f): worst %s [%.0f s]" % (sd, vf, br, out["start_on_slope_%g" % sd]["worst"]["worst_mm"], time.time() - t0), flush=True)
    rows, worst = [], None
    angs2 = (0.0,) if QUICK else (0.0, 30.0, 52.5, 70.0)
    for sd in ((STOP_DEG - 0.1,) if QUICK else (5.0, STOP_DEG - 0.1)):
        for ramp in ((0.1,) if QUICK else (0.1, 0.3, 1.0)):
            for lag in ((0.1, 0.35) if QUICK else (0.05, 0.1, 0.2, 0.35, 0.6, 1.0, 1.4)):
                for ang in angs2:
                    for m in MASSES:
                        for mu in ((0.3,) if QUICK else (0.3, 0.5)):
                            a = ang * RAD
                            nrm = np.array([math.cos(a), math.sin(a)])
                            st = {}
                            d0 = (1000 * V_FWD ** 2 / (2 * W["accel_m_s2"]) + 1000 * V_FWD * lag) * math.cos(a) + 3.0
                            r = E.cliff_run(V_FWD, POSE, ang, False, record=_slope_hook(sd, nrm, 0.3, ramp, st), mass=m, mu=mu, phase_ms=3.3,
                                            rules=E._delay_rules(60), start_mm=d0, beam_half_deg=CONE, tmax=2.5 + ramp + lag + 2.0)
                            row = dict(slope_deg=sd, ramp_s=ramp, lag_s=lag, angle_deg=ang, mass=m, mu=mu, start_mm=round(d0, 1), worst_mm=round(r["min_over_run_mm"], 2),
                                       slope_mode_at_s=st.get("on_t"), triggered=r["triggered"], fell=r["fell"])
                            rows.append(row)
                            if worst is None or row["worst_mm"] < worst["worst_mm"]:
                                worst = row
        print("slope_entry rising slope to %g deg: worst so far %s [%.0f s]" % (sd, worst, time.time() - t0), flush=True)
    out["rising_slope"] = dict(rule_mm=RULE_FWD, worst=worst, runs=len(rows), falls=sum(r["fell"] for r in rows), untriggered=sum(not r["triggered"] for r in rows), rows=rows)
    # (3) brake before the first slope reading: the fastest ramp tried (6.9 deg in 0.1 s) adds at most this much tilt in 15 ms
    fastest = (STOP_DEG - 0.1) / 0.1
    s_max = round(SM["threshold_deg"] + fastest * (CL["sensor_sample_period_ms"] + CL["sensor_latency_ms"]) / 1000.0, 2)
    bk = {}
    for m in MASSES:
        rws = [(round(float(a), 2), E.pitch_over_step(float(a), pose=POSE, mass=m, slope_deg=s_max)["tail_off_ms"]) for a in np.arange(3.3, 5.51, 0.05)]
        first = next((a for a, off in rws if off >= 30), None)
        bk[m] = dict(slope_deg=s_max, brake_m_s2=W["brake_m_s2"], first_tail_lift_m_s2=first, margin=round(first / W["brake_m_s2"], 3) if first else None)
    out["brake_before_first_reading"] = dict(rows=bk, worst_margin=min(x["margin"] for x in bk.values()), rule=SPEC["stability"]["brake_margin_min_rule"])
    print("slope_entry brake at %g deg with the level brake: %s [%.0f s]" % (s_max, bk, time.time() - t0), flush=True)
    res = dict(out, slope_mode=SM, wall_s=round(time.time() - t0, 1),
               method="audit-fix A2: cliff_worst on slopes with the slope-mode caps from rest (start_on_slope); cliff_run with a record hook that turns "
                      "gravity to tilt the desk down towards the edge from 0 to the slope over ramp_s, starting 0.3 s after the start (the robot is "
                      "then at the level cap), the spine reading the tilt every 10 ms with 5 ms latency and starting slope mode on the first reading "
                      "of the threshold or more (rising_slope); pitch_over_step at the level brake on the steepest slope reachable before that "
                      "first reading. Cone, 60 ms, design and hard-cap mass")
    jdump("revc_slope_entry", res)
    return res


def _slope_edge_sim(pose, normal_deg, gap_mm, mass, mu, slope_deg):
    """Closeout (re-audit R4): as _edge_world_sim, but the desk slopes slope_deg down towards the edge (gravity turned).
    The robot settles on the slope with the wheels commanded still and the wheel hold on before the pose change, so the
    creep while settling counts against the result.  Same set-up as the re-audit's tools/reaudit_attack.py slope_pose."""
    a = normal_deg * RAD
    nrm = np.array([math.cos(a), math.sin(a)])
    g0 = SPEC["torque_checks"]["gravity"]
    th = slope_deg * RAD
    grav = [g0 * math.sin(th) * nrm[0], g0 * math.sin(th) * nrm[1], -g0 * math.cos(th)]
    g = Sim(pose=pose, mass=mass)
    E.settle(g, pose, 0.6)
    pts = {w: g.d.geom_xpos[g.m.geom(w).id][:2].copy() for w in E.EDGE_WHEELS}
    dmax = max(float(p @ nrm) for p in pts.values())
    e0 = nrm * (dmax + gap_mm / 1000.0)
    sim = Sim(pose=pose, extra_world=E.big_desk_xml(e0, nrm), floor=False, mass=mass, floor_friction=mu)
    sim.m.opt.gravity[:] = grav
    sim.pose_wheel_hold = True
    sim.drive(0.0, 0.0)
    E.settle(sim, pose, 0.6)
    gid = {w: sim.m.geom(w).id for w in E.EDGE_WHEELS}
    marg = lambda: min(float(((e0 - sim.d.geom_xpos[gid[w]][:2]) @ nrm) * 1000) for w in E.EDGE_WHEELS)
    return sim, marg


def pose_change_slope(record=None):
    """Closeout (re-audit R4).  Pose changes with the wheel hold, the nearest wheel placed 15 mm from an edge on a desk that
    slopes down towards that edge (level, 2, 5 and 6.9 deg, the steepest below the stop-and-sit slope), edge ahead, left, behind
    and right, design and hard-cap mass, friction 0.3 and 0.5.  Includes tall -> stand at the posture rate, which slope
    mode itself commands (slope_mode.poses_allowed), and the reflex sits.  closest_mm: closest approach of any wheel
    centre to the edge during the move, measured from the edge, which includes the creep while settling on the slope."""
    t0 = time.time()
    reflex, rate = PO["reflex_sit_rate_deg_s"], PO["posture_rate_deg_s"]
    changes = [("stand", "sit", reflex), ("tall", "stand", rate), ("tall", "sit", reflex), ("sit", "stand", rate)]
    slopes_ = (6.9,) if QUICK else (0.0, 2.0, 5.0, 6.9)     # 0: the level case with the same set-up, for comparison
    normals = (180.0,) if QUICK else (0.0, 90.0, 180.0, 270.0)
    masses = ("cap",) if QUICK else ("design", "cap")
    mus = (0.3,) if QUICK else (0.3, 0.5)
    res = {}
    for sd in slopes_:
        for p0, p1, r in changes:
            worst, rows = None, []
            for nm in normals:
                for m in masses:
                    for mu in mus:
                        sim, marg = _slope_edge_sim(p0, nm, 15.0, m, mu, sd)
                        m0 = marg()
                        lo = _hip_move(sim, p1, r, 2.0, marg, hold=True)
                        row = dict(slope_deg=sd, edge_normal_deg=nm, mass=m, mu=mu, start_after_settle_mm=round(m0, 2), closest_mm=round(lo, 2),
                                   end_mm=round(marg(), 2), toward_mm=round(15.0 - lo, 2), fell=bool(sim.d.qpos[2] < -0.03))
                        rows.append(row)
                        if worst is None or row["closest_mm"] < worst["closest_mm"]:
                            worst = row
            key = "%g_%s->%s" % (sd, p0, p1)
            res[key] = dict(rate_deg_s=r, worst=worst, rows=rows)
            print("pose_change_slope %-18s worst %s [%.0f s]" % (key, worst, time.time() - t0), flush=True)
    jdump("revc_pose_change_slope", dict(cases=res, placed_mm=15.0, wheel_hold=True, quick=QUICK, wall_s=round(time.time() - t0, 1),
                                         method="closeout R4: desk sloping down towards the edge (gravity turned), 15 mm from the edge, wheel hold on; "
                                                "closest approach of any wheel centre during the move, settling creep included"))
    return res


PARTS = dict(straight=straight, retrace=retrace, backoff=backoff, spin=spin, arcs=arcs, slopes=slopes, brake=brake, hold=hold, knock=knock, placed_forward=placed_forward, slope_turns=slope_turns, forward_fine=forward_fine,
             pose_change=pose_change, slope_entry=slope_entry, pose_change_slope=pose_change_slope, clip_case=clip_case)

if __name__ == "__main__":
    names = sys.argv[1:] or list(PARTS)
    for n in names:
        t = time.time()
        PARTS[n]()
        print("== %s done in %.0f s" % (n, time.time() - t), flush=True)
