#!/usr/bin/env python3
"""Scripted experiments on the Wade leg kit (static and quasi-static only; nothing here walks).

    python exp_wade.py                 # all
    python exp_wade.py ready squat rig tilt
"""
from __future__ import annotations

import math
import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy.optimize import brentq  # noqa: E402

import simlib as S  # noqa: E402
from exp_glide import C, claim, fig, save  # noqa: E402
from simlib import RAD, SPEC, Sim, jdump  # noqa: E402

W = SPEC["undercarriages"]["wade"]
WT = W["torque_checks"]
WJ = {j["name"]: j for j in W["joints"]}
LEG = ("hip_yaw", "hip_roll", "hip_pitch", "knee", "ankle_pitch")


def leg_geometry():
    op, ok, oa = (np.array(WJ[n + "_left"]["origin_mm"], float) for n in ("hip_pitch", "knee", "ankle_pitch"))
    L1 = math.hypot(*(ok - op)[[0, 2]]) / 1000.0
    L2 = math.hypot(*(ok - oa)[[0, 2]]) / 1000.0
    return L1, L2, (op[2] - oa[2]) / 1000.0


def leg_ik(flex_deg):
    """Hip pitch, knee, ankle (model joint angles, rad) for knee flexion `flex_deg` with the ankle
    directly under the hip and the torso and foot level."""
    L1, L2, _ = leg_geometry()
    k = flex_deg * RAD
    # thigh forward angle a, shank angle b (knee ahead of both), a + b = k, L1 sin a = L2 sin b
    a = brentq(lambda a: L1 * math.sin(a) - L2 * math.sin(k - a), 0.0, k)
    b = k - a
    height = L1 * math.cos(a) + L2 * math.cos(b)
    return dict(hip_pitch=a, knee=k, ankle_pitch=-b), height


def set_legs(sim, flex_deg, sides=("left", "right"), speed=1.0):
    q, _ = leg_ik(flex_deg)
    for side in sides:
        for j, v in q.items():
            if j + "_" + side in sim.aid:
                sim.set_target(j + "_" + side, v, speed)


def caps(sim):
    return {n: sim.force_limit(n) for n in sim.aid if any(n.startswith(p) for p in LEG)}


# =====================================================================================
def ready(record=None):
    sim = Sim(undercarriage="wade", pose="ready")
    sim.hooks.extend([record] if record else [])
    sim.run(1.0)
    tq = {n: [] for n in caps(sim)}
    z0 = sim.d.qpos[2]
    for i in range(2000):
        sim.step()
        if i % 10 == 0:
            for n in tq:
                tq[n].append(sim.frc(n))
    mean = {n: float(np.mean(np.abs(v))) for n, v in tq.items()}
    cp = caps(sim)
    frac = {n: mean[n] / cp[n] for n in mean}
    flex = sim.aq("knee_left") / RAD
    res = dict(knee_flexion_deg=flex, holding_torque_Nm=mean, fraction_of_cap=frac, cap_Nm=cp,
               torso_height_change_mm=float(1000 * (sim.d.qpos[2] - z0)), torso_pitch_deg=sim.pitch_deg(),
               feet_in_contact=[sim.in_contact("sole_left"), sim.in_contact("sole_right")])
    knee = 0.5 * (mean["knee_left"] + mean["knee_right"])
    spec_ready = WT["knee"]["static_60deg_ready_Nm"]
    res["claims"] = [
        claim("Wade ready stance holds, every joint inside its 80% cap (largest fraction of cap)", None, max(frac.values()), comparable=False,
              reason="spec states the stance; largest share: %s" % max(frac, key=frac.get)),
        claim("Wade knee torque in the ready stance, per knee, double support (N-m)", spec_ready / 2, knee,
              reason="spec gives %.3f N-m for the whole robot on one knee (brief 02 formula); half of it is the even double-support share" % spec_ready),
    ]
    jdump("wade_ready", res)
    return res


# =====================================================================================
def squat_double(record=None, lo=None, hi=90.0, period=4.0, cycles=1):
    sim = Sim(undercarriage="wade", pose="ready")
    if record:
        sim.hooks.append(record)
    lo = lo or sim.aq("knee_left") / RAD
    sim.run(0.6)
    log = []
    t0 = sim.d.time
    while sim.d.time - t0 < period * cycles:
        ph = (sim.d.time - t0) / period
        flex = lo + (hi - lo) * 0.5 * (1 - math.cos(2 * math.pi * ph))
        set_legs(sim, flex, speed=1.0)
        sim.step()
        if int(round(sim.d.time * 1000)) % 10 == 0:
            log.append((sim.d.time - t0, sim.aq("knee_left") / RAD, sim.frc("knee_left"), sim.frc("ankle_pitch_left"),
                        sim.frc("hip_pitch_left"), sim.d.qpos[2] * 1000, sim.pitch_deg()))
    sim.run(0.5)
    a = np.array(log)
    i90 = np.argmax(a[:, 1])
    res = dict(flexion_range_deg=[float(a[:, 1].min()), float(a[:, 1].max())], knee_Nm_at_max_flex=float(abs(a[i90, 2])),
               ankle_Nm_at_max_flex=float(abs(a[i90, 3])), hip_pitch_Nm_at_max_flex=float(abs(a[i90, 4])),
               peak_knee_Nm=float(np.abs(a[:, 2]).max()), peak_ankle_Nm=float(np.abs(a[:, 3]).max()),
               torso_pitch_range_deg=float(np.ptp(a[:, 6])), stayed_up=bool(sim.d.subtree_com[1][2] > 0.15))
    spec90 = WT["knee"]["static_90deg_Nm"]
    res["claims"] = [claim("Wade double-leg squat to %.0f deg: knee torque per knee (N-m)" % a[i90, 1], spec90 / 2, res["knee_Nm_at_max_flex"],
                           reason="spec %.3f N-m is the whole robot on one knee at 90 deg; half is the double-support share" % spec90)]
    jdump("wade_squat_double", res)
    f, ax = fig(2, 2.6)
    ax[0].plot(a[:, 0], a[:, 1], color=C["blue"]); ax[0].set_ylabel("knee flexion (deg)")
    ax[1].plot(a[:, 0], np.abs(a[:, 2]), color=C["blue"], label="knee")
    ax[1].plot(a[:, 0], np.abs(a[:, 3]), color=C["orange"], label="ankle")
    ax[1].plot(a[:, 0], np.abs(a[:, 4]), color=C["green"], label="hip pitch")
    ax[1].set_ylabel("|torque| (N-m)"); ax[1].set_xlabel("time (s)"); ax[1].legend(frameon=False, fontsize=8)
    save(f, "wade_squat_double", "Wade: slow squat on both legs, ready stance to 90 deg knee flexion")
    return res


# =====================================================================================
def squat_rig(record=None):
    """The spec's single-leg rig: 30 to 90 deg knee flexion at 0.5 Hz under the ballasted carriage."""
    from gen_mjcf import build
    import mujoco
    xml, b = build(SPEC, undercarriage="wade", rig=True)
    sim = Sim.__new__(Sim)
    # minimal Sim on the rig model (no free joint)
    sim.xml, sim.b = xml, b
    sim.m = mujoco.MjModel.from_xml_string(xml); sim.d = mujoco.MjData(sim.m)
    sim.dt = sim.m.opt.timestep; sim.uc = "rig"; sim.aid = {sim.m.actuator(i).name: i for i in range(sim.m.nu)}
    sim.speed_scale = {}; sim.rate_gain = 40.0; sim.hooks = []
    sim.reset("ready")
    rig = W["single_leg_rig"]
    sim.run(0.3)
    set_legs(sim, 30.0, sides=("left",), speed=0.3)     # move slowly to the start of the squat
    sim.run(1.5)
    log = []
    t0 = sim.d.time
    period = 2.0                       # 0.5 Hz
    while sim.d.time - t0 < 3 * period:
        ph = (sim.d.time - t0) / period
        flex = 30 + 60 * 0.5 * (1 - math.cos(2 * math.pi * ph))
        set_legs(sim, flex, sides=("left",))
        sim.step()
        if int(round(sim.d.time * 1000)) % 5 == 0:
            log.append((sim.d.time - t0, sim.aq("knee_left") / RAD, sim.frc("knee_left"), sim.frc("ankle_pitch_left"), sim.frc("hip_pitch_left"),
                        sim.out_torque("knee_left")))
    a = np.array(log)
    # static hold at 90 deg
    set_legs(sim, 90.0, sides=("left",)); sim.run(1.5)
    hold = dict(flex=sim.aq("knee_left") / RAD, knee=abs(sim.frc("knee_left")), ankle=abs(sim.frc("ankle_pitch_left")), hip=abs(sim.frc("hip_pitch_left")))
    cap_knee = sim.force_limit("knee_left")
    supported = float(b.rig_mass)
    L1, L2, _ = leg_geometry()
    res = dict(rig_supported_mass_kg=supported, carriage_mass_kg=rig["carriage_mass_kg"], hold_90=hold, peak_knee_Nm=float(np.abs(a[:, 2]).max()),
               peak_ankle_Nm=float(np.abs(a[:, 3]).max()), peak_hip_Nm=float(np.abs(a[:, 4]).max()), knee_cap_12V_Nm=cap_knee,
               peak_knee_output_Nm=float(np.abs(a[:, 5]).max()),
               note=("Torques are servo commands (duty-equivalent, what the 80% cap limits); they include the motor's speed-dependent drag "
                     "(stall / no-load speed; STS3250 no-load 75 rpm unverified).  'output' = command less drag.  At 90 deg the hip, knee and ankle "
                     "share the load (closed chain: foot held by friction, hip on the rail), so the knee alone carries less than the spec formula, "
                     "which puts the whole load on the knee."),
               hold_sum_Nm=hold["knee"] + hold["ankle"] + hold["hip"],
               knee_flexion_reached_deg=[float(a[:, 1].min()), float(a[:, 1].max())],
               cap_over_static_90=cap_knee / hold["knee"])
    res["claims"] = [
        claim("Single-leg rig: knee static torque at 90 deg (N-m)", WT["knee"]["static_90deg_Nm"], hold["knee"],
              reason="rig load %.2f kg; spec formula puts it all on the knee; in the sim hip %.2f and ankle %.2f N-m share it" % (supported, hold["hip"], hold["ankle"])),
        claim("Single-leg rig: knee capped peak / static at 90 deg (pass if >= 2.5)", 2.5, res["cap_over_static_90"], direction="sim>=spec",
              reason="rig pass rule; sim cap at 12 V (80% of the STS3250 stall in the spec)"),
        claim("Single-leg rig: ankle peak torque in the 0.5 Hz squat (N-m)", WT["ankle"]["max_demand_Nm"], res["peak_ankle_Nm"], direction="sim<=spec",
              reason="spec max demand includes toe loading; agrees if at or under"),
        claim("Single-leg rig: knee peak command in the 0.5 Hz squat (N-m)", WT["knee"]["static_90deg_Nm"], res["peak_knee_Nm"],
              reason="command includes the motor drag at speed; output peak %.2f N-m" % res["peak_knee_output_Nm"]),
    ]
    jdump("wade_squat_rig", res)
    f, ax = fig(2, 2.6)
    ax[0].plot(a[:, 0], a[:, 1], color=C["blue"]); ax[0].set_ylabel("knee flexion (deg)")
    ax[1].plot(a[:, 0], np.abs(a[:, 2]), color=C["blue"], label="knee")
    ax[1].plot(a[:, 0], np.abs(a[:, 3]), color=C["orange"], label="ankle")
    ax[1].plot(a[:, 0], np.abs(a[:, 4]), color=C["green"], label="hip pitch")
    ax[1].axhline(WT["knee"]["static_90deg_Nm"], color=C["red"], ls=":", label="spec knee static 90 deg")
    ax[1].axhline(cap_knee, color=C["grey"], ls="--", label="knee 80% cap, 12 V")
    ax[1].set_ylabel("|torque| (N-m)"); ax[1].set_xlabel("time (s)"); ax[1].legend(frameon=False, fontsize=8, ncol=3)
    save(f, "wade_squat_rig", "Single-leg rig: squats 30-90 deg at 0.5 Hz, carriage %.2f kg" % rig["carriage_mass_kg"])
    return res


# =====================================================================================
def tilt_run(direction, rate=2.0):
    sim = Sim(undercarriage="wade", pose="ready", floor_friction=1.5)
    sim.run(0.8)
    g = SPEC["torque_checks"]["gravity"]
    ang = 1.0
    R0 = sim.d.xmat[1].reshape(3, 3).copy()
    while ang < 40:
        a = ang * RAD
        if direction == "rear":
            sim.m.opt.gravity[:] = [-g * math.sin(a), 0, -g * math.cos(a)]
        elif direction == "front":
            sim.m.opt.gravity[:] = [g * math.sin(a), 0, -g * math.cos(a)]
        else:
            sim.m.opt.gravity[:] = [0, -g * math.sin(a), -g * math.cos(a)]
        sim.step(10)
        ang += rate * 10 * sim.dt
        R = sim.d.xmat[1].reshape(3, 3)
        rot = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(R0.T @ R) - 1) / 2))))
        if rot > 8.0 or sim.d.subtree_com[1][2] < 0.15:
            return dict(direction=direction, tip_deg=ang)
    return dict(direction=direction, tip_deg=None)


def tilt(record=None):
    rows = [tilt_run(d) for d in ("rear", "front", "side")]
    sp = W["tip_over_double_support_deg"]
    res = dict(rows=rows, method="Gravity rotated at 2 deg/s, floor friction 1.5, servos holding the ready stance; tip = the torso has rotated 8 deg from its starting attitude (the feet roll onto an edge)")
    res["claims"] = [claim("Wade %s tip angle, double support (deg)" % r["direction"], sp[r["direction"]], r["tip_deg"]) for r in rows]
    jdump("wade_tilt", res)
    return res


EXPERIMENTS = dict(ready=ready, squat=squat_double, rig=squat_rig, tilt=tilt)

if __name__ == "__main__":
    for n in sys.argv[1:] or list(EXPERIMENTS):
        t = time.time()
        r = EXPERIMENTS[n]()
        print("== %s (%.1f s wall)" % (n, time.time() - t))
        for c in r.get("claims", []):
            d = c.get("diff")
            fmtv = lambda v: ("%.3g" % v) if isinstance(v, (int, float)) else str(v)
            print("   %-70s spec %-8s sim %-8s %s %s" % (c["claim"][:70], fmtv(c["spec"]), fmtv(c["sim"]), ("%+.0f%%" % (100 * d)) if d is not None else "", c["verdict"]))
