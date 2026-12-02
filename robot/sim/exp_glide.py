#!/usr/bin/env python3
"""Scripted (hand-written) experiments on the Glide model.  Each writes results/<name>.json and
results/<name>.png.  Run all:  python exp_glide.py   or some:  python exp_glide.py brake tilt

Spec numbers are read from spec.json at run time.  Assumptions are in gen_mjcf.ASSUMED and in
the comments below; every hub-motor figure is unverified (spec and research brief 06).
"""
from __future__ import annotations

import math
import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import mujoco  # noqa: E402

import simlib as S  # noqa: E402
from simlib import RAD, SPEC, Sim, jdump  # noqa: E402

ST = SPEC["stability"]
TC = SPEC["torque_checks"]
SL = SPEC["safety_limits"]
J = {j["name"].split("_")[0]: j for j in SPEC["joints"]}
HUB = [a for a in SPEC["actuators"] if "hub motor" in a["model"]][0]
HUB_LISTING_LOCKED_Nm = 0.85     # research/06: DDSM210 listing, locked-rotor (unverified listing figure)
C = dict(blue="#2a6f97", orange="#d17a22", green="#4c956c", red="#b23a48", grey="#6c757d", purple="#7b4f9d")


def claim(name, spec, sim, unit="", tol=0.15, comparable=True, reason="", direction=None):
    """One row of the claims table.  verdict: agrees (within tol), disagrees, not comparable."""
    row = dict(claim=name, spec=spec, sim=sim, unit=unit)
    if not comparable or spec is None or sim is None:
        row.update(diff=None, verdict="not comparable", reason=reason)
        return row
    diff = (sim - spec) / abs(spec) if spec else None
    ok = diff is not None and abs(diff) <= tol
    if direction == "sim<=spec" and sim <= spec:
        ok = True
    if direction == "sim>=spec" and sim >= spec:
        ok = True
    row.update(diff=diff, verdict="agrees" if ok else "disagrees", reason=reason)
    return row


def fig(n=1, h=3.2, w=7.5, sharex=True):
    f, ax = plt.subplots(n, 1, figsize=(w, h * n), sharex=sharex, squeeze=False)
    for a in ax[:, 0]:
        a.grid(alpha=0.3)
        a.spines[["top", "right"]].set_visible(False)
    return f, ax[:, 0]


def save(f, name, title):
    f.suptitle(title, fontsize=11, x=0.02, ha="left")
    f.tight_layout()
    f.savefig(S.RESULTS / (name + ".png"), dpi=110)
    plt.close(f)


def settle(sim, pose, t=0.6):
    sim.pose_target(pose)
    sim.run(t)


def hip_cap_logic(sim):
    """Spine rule: hips at 60% of stall when standing or holding, 25% when retracting."""
    full = sim.b.act_models["Feetech STS3215 12 V"]["stall_torque_Nm"]
    for k in ("HL", "HR"):
        a = sim.d.act[sim.m.actuator_actadr[sim.aid[k]]]
        retract = sim.target[k] < a - 1e-3
        frac = SL["torque"]["hips_retracting_fraction"] if retract else SL["torque"]["hips_standing_fraction"]
        sim.set_force_limit(k, full * frac)


# =====================================================================================
def sit_stand(record=None):
    sim = Sim(pose="sit")
    sim.hooks.append(hip_cap_logic)
    log = dict(t=[], hl=[], hr=[], ang=[], pitch=[], z=[], tgt=[], out=[])
    phases = [("sit", 0.4), ("stand", 1.2), ("tall", 1.2), ("sit", 1.6)]
    reach = {}
    t0 = 0.0
    neck_site = sim.m.site("collar").id
    collar = {}
    for pose, dur in phases:
        sim.pose_target(pose)
        tgt = sim.target["HL"]
        start = sim.d.time
        reached = None
        for i in range(int(dur / sim.dt)):
            sim.step()
            ang = sim.aq("HL")
            if reached is None and abs(ang - tgt) < 1.0 * RAD and pose != "sit" or (reached is None and pose == "sit" and sim.d.time > 0.5 and abs(ang - tgt) < 1.0 * RAD):
                reached = sim.d.time - start
            if i % 5 == 0:
                log["t"].append(sim.d.time)
                log["hl"].append(sim.frc("HL"))
                log["hr"].append(sim.frc("HR"))
                log["out"].append(sim.out_torque("HL"))
                log["ang"].append(ang / RAD)
                log["pitch"].append(sim.pitch_deg())
                log["z"].append(sim.d.site_xpos[neck_site][2] * 1000)
                log["tgt"].append(tgt / RAD)
            if record:
                record(sim)
        reach[pose + "@%.1f" % start] = reached
        collar[pose] = float(sim.d.site_xpos[neck_site][2] * 1000)
        if pose == "stand":
            st = dict(pitch=sim.pitch_deg(), hip_static=0.5 * (abs(sim.frc("HL")) + abs(sim.frc("HR"))), hip_angle=sim.aq("HL") / RAD,
                      tyre_N=0.5 * (sim.normal_force("tyre_left") + sim.normal_force("tyre_right")),
                      tail_N=sim.normal_force("tail_roller"), pads_N=sim.normal_force("pad_left") + sim.normal_force("pad_right"))
        if pose == "tall":
            tl = dict(pitch=sim.pitch_deg(), hip_static=0.5 * (abs(sim.frc("HL")) + abs(sim.frc("HR"))), hip_angle=sim.aq("HL") / RAD)
    t = np.array(log["t"])
    hip = np.abs(np.array(log["hl"]))
    hip_out = np.abs(np.array(log["out"]))
    rise_stand = collar["stand"] - collar["sit"] if "sit" in collar else None
    # collar height at the start (sitting) is the reference pose value
    collar_sit0 = SPEC["joints"][0]["origin_mm"][2]
    stand_time = list(reach.values())[1]
    tall_time = list(reach.values())[2]
    sit_time = list(reach.values())[3]
    wheel_mass_kg = sim.m.body_mass[sim.m.body("wheel_left").id]
    lever = abs(sim.m.body("wheel_left").id)  # placeholder, replaced below
    res = dict(
        reach_times_s=reach, stand=st, tall=tl,
        hip_peak_command_Nm=float(hip.max()), hip_peak_output_Nm=float(hip_out.max()),
        hip_command_note="Command = duty-equivalent torque that the firmware cap limits; output = command less the motor's speed-dependent drag "
                         "(stall / no-load speed, spec figures 2.94 N-m and 45 rpm, unverified).  At the 90 deg/s hip speed cap the drag alone is %.2f N-m."
                         % (sim.b.act_models["Feetech STS3215 12 V"]["stall_torque_Nm"] / (45 * 2 * math.pi / 60) * 90 * RAD),
        hip_cap_standing_Nm=sim.b.act_models["Feetech STS3215 12 V"]["stall_torque_Nm"] * SL["torque"]["hips_standing_fraction"],
        collar_rise_mm=dict(stand=collar["stand"] - collar_sit0, tall=collar["tall"] - collar_sit0),
        wheel_assembly_mass_kg=float(wheel_mass_kg),
        note=("The spec's hip static torque is the wheel contact load times the lever.  In the model the wheel's own weight (hub motor %.0f g) "
              "hangs on the arm and does not load the hip, so the servo carries (contact load - wheel weight) x lever." % (1000 * wheel_mass_kg)),
    )
    expected = abs(J["HL"]["poses_deg"]["stand"] - sim.b.ref["HL"]) / SL["joint_speed_deg_s"]["hips"]
    res["sit_to_stand_time_at_speed_cap_s"] = expected
    res["claims"] = [
        claim("Stand pitch (deg)", ST["stand_pitch_deg"], st["pitch"]),
        claim("Tall pitch (deg)", ST["tall_pitch_deg"], tl["pitch"]),
        claim("Hip static torque standing (N-m)", TC["hips"]["static_Nm"], st["hip_static"],
              reason="spec counts the whole wheel contact load on the hip lever; the wheel's own weight does not load the hip"),
        claim("Wheel contact load standing, per wheel (N)", TC["hips"]["wheel_load_N"], st["tyre_N"]),
        claim("Hip peak output torque in sit-stand-tall-sit vs spec dynamic (2x static) (N-m)", TC["hips"]["dynamic_x2_Nm"], float(hip_out.max()), direction="sim<=spec",
              reason="spec dynamic is a 2x factor; agrees if the simulated peak is at or under it"),
        claim("Hip peak command (duty-equivalent) vs 60% cap at 12 V (N-m)", res["hip_cap_standing_Nm"], float(hip.max()), direction="sim<=spec",
              reason="the command includes the back-EMF drag at the 90 deg/s speed cap; close to the cap means the speed cap is near what the motor can do"),
        claim("Tall pose reached (hip deg)", J["HL"]["poses_deg"]["tall"], tl["hip_angle"],
              tol=0.02, reason="tall = 35 deg is the top of the hip range; the spine clamps to range less 2 deg"),
        claim("Rise at collar, stand (mm)", ST["rise_at_collar_mm"]["stand"], res["collar_rise_mm"]["stand"]),
        claim("Rise at collar, tall (mm)", ST["rise_at_collar_mm"]["tall"], res["collar_rise_mm"]["tall"]),
        claim("Sit to stand time (s)", None, stand_time, comparable=False,
              reason="spec gives no time; hip speed cap 90 deg/s implies %.2f s" % expected),
    ]
    jdump("sit_stand", res)
    f, ax = fig(3, 2.4)
    ax[0].plot(t, log["ang"], color=C["blue"], label="hip angle")
    ax[0].plot(t, log["tgt"], "--", color=C["grey"], label="target")
    ax[0].set_ylabel("hip (deg)"); ax[0].legend(frameon=False, fontsize=8)
    ax[1].plot(t, log["hl"], color=C["blue"], label="HL")
    ax[1].plot(t, log["out"], color=C["orange"], label="HL output (less motor drag)")
    ax[1].axhline(TC["hips"]["static_Nm"], color=C["red"], ls=":", label="spec static standing")
    ax[1].axhline(res["hip_cap_standing_Nm"], color=C["grey"], ls="--", label="60% cap")
    ax[1].set_ylabel("hip torque (N-m)"); ax[1].legend(frameon=False, fontsize=8, ncol=4)
    ax[2].plot(t, log["pitch"], color=C["green"])
    ax[2].set_ylabel("body pitch (deg)"); ax[2].set_xlabel("time (s)")
    save(f, "sit_stand", "Sit > stand > tall > sit (hips at the 90 deg/s cap; 25% cap while retracting)")
    return res


# =====================================================================================
def glide_straight(v, name=None, record=None, distance=1.0):
    sim = Sim(pose="stand")
    settle(sim, "stand", 0.5)
    x0 = sim.d.qpos[0]
    log = dict(t=[], v=[], vc=[], tl=[], tr=[], y=[], pitch=[])
    sim.drive(v)
    braking_at = None
    t_end = None
    for i in range(int(12.0 / sim.dt)):
        sim.step()
        dx = sim.d.qpos[0] - x0
        if braking_at is None and dx >= distance - (v * v / (2 * sim.brake)):
            sim.drive(0.0)
            braking_at = sim.d.time
        if braking_at and abs(sim.fwd_speed()) < 0.002 and sim.v_cmd == 0.0 and t_end is None:
            t_end = sim.d.time
        if i % 5 == 0:
            log["t"].append(sim.d.time); log["v"].append(sim.fwd_speed()); log["vc"].append(sim.v_cmd)
            log["tl"].append(sim.frc("DL")); log["tr"].append(sim.frc("DR")); log["y"].append(sim.d.qpos[1] * 1000)
            log["pitch"].append(sim.pitch_deg())
        if record:
            record(sim)
        if t_end and sim.d.time > t_end + 0.3:
            break
    t = np.array(log["t"]); vv = np.array(log["v"]); vc = np.array(log["vc"])
    cruise = (vc >= v - 1e-6)
    err = vv[cruise] - vc[cruise]
    tq = np.abs(np.array(log["tl"]))
    t_arr = np.array(log["t"])
    accel_phase = (vc < v - 1e-6) & (t < (braking_at or 1e9))
    res = dict(speed=v, distance_m=float(sim.d.qpos[0] - x0), lateral_drift_mm=float(log["y"][-1]), yaw_drift_deg=float(sim.yaw() / RAD),
               cruise_speed_mean=float(vv[cruise].mean()) if cruise.any() else None,
               tracking_error_rms_m_s=float(np.sqrt((err ** 2).mean())) if cruise.any() else None,
               tracking_error_mean_m_s=float(err.mean()) if cruise.any() else None,
               wheel_torque_cruise_Nm=float(tq[cruise].mean()) if cruise.any() else None,
               wheel_torque_accel_peak_Nm=float(tq[accel_phase].max()),
               wheel_torque_accel_median_Nm=float(np.median(tq[accel_phase & (t_arr > t_arr[0] + 0.1)])), wheel_torque_peak_Nm=float(tq.max()),
               hub_force_limit_Nm=sim.force_limit("DL"), hub_kv_assumed=float(sim.m.actuator_gainprm[sim.aid["DL"], 0]),
               wheel_rpm_cruise=v / sim.r_wheel * 60 / (2 * math.pi), hub_no_load_rpm_unverified=HUB["no_load_rpm"])
    res["claims"] = [
        claim("Wheel torque, hard-floor acceleration at 0.6 m/s2 (N-m per wheel)", TC["wheels"]["hard_floor_accel_Nm"], res["wheel_torque_accel_median_Nm"],
              reason="median over the ramp after the first 0.1 s; sim includes the 3% rolling resistance assumption"),
        claim("Glide %.2f m/s: speed tracking error (m/s)" % v, None, res["tracking_error_mean_m_s"], comparable=False,
              reason="spec states no tracking figure; speed loop gain is an estimate"),
    ]
    if abs(v - 0.35) < 1e-6:
        res["claims"].append(claim("Wheel speed needed at 0.35 m/s (rpm)", TC["wheels"]["speed_needed_rpm_at_0.35"], res["wheel_rpm_cruise"]))
    nm = name or "glide_%03d" % int(round(v * 100))
    jdump(nm, res)
    f, ax = fig(2, 2.6)
    ax[0].plot(t, vc, "--", color=C["grey"], label="command (ramped)")
    ax[0].plot(t, vv, color=C["blue"], label="body speed")
    ax[0].set_ylabel("m/s"); ax[0].legend(frameon=False, fontsize=8)
    ax[1].plot(t, log["tl"], color=C["blue"], label="left")
    ax[1].plot(t, log["tr"], color=C["orange"], alpha=0.7, label="right")
    ax[1].axhline(HUB["stall_torque_Nm"], color=C["red"], ls=":", label="spec limit (placeholder)")
    ax[1].axhline(-HUB["stall_torque_Nm"], color=C["red"], ls=":")
    ax[1].set_ylabel("wheel torque (N-m)"); ax[1].set_xlabel("time (s)"); ax[1].legend(frameon=False, fontsize=8, ncol=3)
    save(f, nm, "Glide 1 m at %.2f m/s (accel 0.6, brake 2.0 m/s2)" % v)
    return res


# =====================================================================================
def turn(record=None):
    sim = Sim(pose="stand")
    settle(sim, "stand", 0.5)
    rate = SL["wheels"]["yaw_rate_deg_s"] * RAD
    c0 = sim.d.qpos[:2].copy()
    log = dict(t=[], yaw=[], tl=[], tr=[], tail_v=[], rate=[])
    tw = sim.m.body("tail_wheel").id
    unwrapped = 0.0
    last = sim.yaw()
    sim.drive(0.0, rate)
    stop_at = None
    for i in range(int(8.0 / sim.dt)):
        sim.step()
        y = sim.yaw()
        dy = (y - last + math.pi) % (2 * math.pi) - math.pi
        unwrapped += dy
        last = y
        # stop early so that the yaw ramp-down lands on 360 degrees
        if stop_at is None and unwrapped >= 2 * math.pi - (sim.w_cmd ** 2) / (2 * sim.yaw_accel):
            sim.drive(0.0, 0.0)
            stop_at = sim.d.time
        if i % 5 == 0:
            vel = np.zeros(6)
            mujoco.mj_objectVelocity(sim.m, sim.d, mujoco.mjtObj.mjOBJ_BODY, tw, vel, 0)
            log["t"].append(sim.d.time); log["yaw"].append(unwrapped / RAD); log["tl"].append(sim.frc("DL")); log["tr"].append(sim.frc("DR"))
            log["tail_v"].append(float(np.linalg.norm(vel[3:5]))); log["rate"].append(sim.d.qvel[5] / RAD)
        if record:
            record(sim)
        if stop_at and sim.d.time > stop_at + 1.0:
            break
    t = np.array(log["t"])
    drift = float(np.linalg.norm(sim.d.qpos[:2] - c0) * 1000)
    res = dict(yaw_rate_cmd_deg_s=rate / RAD, final_yaw_deg=log["yaw"][-1], yaw_error_deg=log["yaw"][-1] - 360.0, time_s=stop_at - 0.5 + 0.0,
               peak_rate_deg_s=float(np.max(log["rate"])), tail_swing_speed_peak_m_s=float(np.max(log["tail_v"])),
               centre_drift_mm=drift, wheel_torque_peak_Nm=float(np.max(np.abs(log["tl"] + log["tr"]))),
               note="Yaw ramp 4 rad/s2 is an estimate (the spec gives no yaw acceleration).  Time is from command to the stop command.")
    res["claims"] = [
        claim("Tail swing speed at the 90 deg/s yaw cap (m/s)", ST["tail_swing_speed_m_s_at_yaw_cap"], res["tail_swing_speed_peak_m_s"],
              reason="peak yaw rate reached %.0f deg/s" % res["peak_rate_deg_s"]),
        claim("Turn on the spot 360 deg: final heading error (deg)", None, res["yaw_error_deg"], comparable=False, reason="no spec figure"),
    ]
    jdump("turn", res)
    f, ax = fig(2, 2.6)
    ax[0].plot(t, log["yaw"], color=C["blue"]); ax[0].axhline(360, color=C["grey"], ls="--")
    ax[0].set_ylabel("heading (deg)")
    ax[1].plot(t, log["tl"], color=C["blue"], label="left"); ax[1].plot(t, log["tr"], color=C["orange"], label="right")
    ax[1].set_ylabel("wheel torque (N-m)"); ax[1].set_xlabel("time (s)"); ax[1].legend(frameon=False, fontsize=8)
    save(f, "turn", "Turn on the spot, 360 deg at the 90 deg/s yaw cap")
    return res


# =====================================================================================
def brake_run(v, decel, hub_stall=None, hub_kv=None, mu=None, pose="stand", reaction_s=0.0, log=None, record=None, ramp_s=0.0):
    """Cruise at v, then brake at `decel`.  Returns stop distance, min tail load, pitch excursion."""
    sim = Sim(pose=pose, hub_stall_Nm=hub_stall, hub_kv=hub_kv, floor_friction=mu)
    settle(sim, pose, 0.4)
    sim.accel = 1.0
    sim.drive(v)
    sim.run(v / sim.accel + 0.6)
    sim.brake = decel
    x_cmd = sim.d.qpos[0]
    sim.run(reaction_s)
    sim.drive(0.0)
    p0 = sim.pitch_deg()
    tail0 = sim.normal_force("tail_roller")
    tail_min, pitch_min, off_ms, lift_ms = tail0, p0, 0, 0
    nose_hit = False
    for i in range(int((v / decel + ramp_s + 1.2) / sim.dt)):
        if ramp_s > 0:     # jerk-limited braking: deceleration limit rises linearly over ramp_s
            sim.brake = max(1e-3, decel * min(1.0, (i + 1) * sim.dt / ramp_s))
        sim.step()
        tn = sim.normal_force("tail_roller")
        tail_min = min(tail_min, tn)
        lift_ms = lift_ms + 1 if tn < 0.05 else 0
        off_ms = max(off_ms, lift_ms)
        pitch_min = min(pitch_min, sim.pitch_deg())
        for g in ("bow_skirt", "bill", "chest"):
            if sim.in_contact(g):
                nose_hit = True
        if log is not None and i % 5 == 0:
            log.append((sim.d.time, sim.fwd_speed(), tn, sim.pitch_deg(), sim.frc("DL")))
        if record:
            record(sim)
    stop = (sim.d.qpos[0] - x_cmd) * 1000
    return dict(stop_mm=float(stop), tail_static_N=float(tail0), tail_min_N=float(tail_min), tail_off_ms=int(off_ms),
                pitch_drop_deg=float(p0 - pitch_min), nose_hit=nose_hit, final_speed=sim.fwd_speed())


def _tilted_sim(pose="stand"):
    sim = Sim(pose=pose, hub_stall_Nm=5.0, hub_kv=3.0, floor_friction=1.5)
    settle(sim, pose, 0.5)
    return sim


def pitch_over_ramp(pose="stand", rate=0.5):
    """Raise the forward inertial load at `rate` m/s2 per second until the tail wheel lifts for 30 ms."""
    sim = _tilted_sim(pose)
    g = SPEC["torque_checks"]["gravity"]
    a, off, lift = 0.0, 0, None
    while a < 10.0:
        sim.m.opt.gravity[:] = [a, 0, -g]
        sim.step()
        a += rate * sim.dt
        off = off + 1 if sim.normal_force("tail_roller") < 0.05 else 0
        if off >= 30:
            lift = a - rate * 0.030
            break
    return dict(lift_decel=lift, rate_m_s2_per_s=rate)


def pitch_over_step(a, pose="stand"):
    sim = _tilted_sim(pose)
    g = SPEC["torque_checks"]["gravity"]
    sim.m.opt.gravity[:] = [a, 0, -g]
    off = mx = 0
    p0 = sim.pitch_deg(); pmin = p0
    for i in range(1000):
        sim.step()
        off = off + 1 if sim.normal_force("tail_roller") < 0.05 else 0
        mx = max(mx, off)
        pmin = min(pmin, sim.pitch_deg())
    return dict(tail_off_ms=mx, pitch_drop_deg=p0 - pmin, recovered=bool(sim.normal_force("tail_roller") > 0.05))


def brake(record=None):
    res = dict(runs={}, sweep={})
    lim = ST["pitch_over_limit_m_s2"]
    logs = {}
    for v in (0.20, 0.35):
        lg = []
        r = brake_run(v, ST["brake_decel_m_s2"], reaction_s=0.020, log=lg)
        r["tail_load_margin"] = r["tail_min_N"] / r["tail_static_N"]
        res["runs"]["%.2f" % v] = r
        logs[v] = np.array(lg)
    # pitch-over.  A steady deceleration a is, in the robot's frame, the same as gravity tilted forward by
    # atan(a/g).  The robot stands with its wheels held and the forward 'inertial' component of gravity is
    # (1) ramped slowly (the quasi-static limit the spec computes) and (2) applied as a step and held 1 s
    # (an abrupt brake, unlimited jerk).  Floor friction 1.5 so that the tyres do not slide first.
    res["sweep"]["quasi_static_ramp"] = pitch_over_ramp()
    res["sweep"]["step"] = [dict(decel=float(a), **pitch_over_step(float(a))) for a in np.arange(1.5, 7.01, 0.25)]
    # what the motors can actually do: brake as hard as possible with the spec placeholder and with the listing
    res["motor_limited"] = {}
    for lab, st in (("spec_placeholder_%.2f" % HUB["stall_torque_Nm"], None), ("listing_locked_rotor_%.2f" % HUB_LISTING_LOCKED_Nm, HUB_LISTING_LOCKED_Nm)):
        lg = []
        r = brake_run(0.35, 30.0, hub_stall=st, log=lg)
        a = np.array(lg)
        vv = a[:, 1]
        tt = a[:, 0]
        # mean deceleration from 90% to 10% of the speed
        i1 = np.argmax(vv < 0.9 * 0.35); i2 = np.argmax(vv < 0.1 * 0.35)
        r["achieved_decel_m_s2"] = float((vv[i1] - vv[i2]) / (tt[i2] - tt[i1])) if i2 > i1 else None
        res["motor_limited"][lab] = r

    step_lift = next((r["decel"] for r in res["sweep"]["step"] if r["tail_off_ms"] >= 30), None)
    res["tail_lift_decel_m_s2"] = {"quasi_static": res["sweep"]["quasi_static_ramp"]["lift_decel"], "step": step_lift}
    res["tail_lift_criterion"] = "tail wheel carries < 0.05 N for at least 30 ms"
    res["note"] = ("Pitch-over found by tilting gravity (equivalent to a steady deceleration in the robot frame), wheels held, "
                   "floor friction 1.5.  'step' applies the deceleration at once (unlimited jerk), as the spine rule is written.")
    sd = ST["stop_distance_mm"]
    r20, r35 = res["runs"]["0.20"], res["runs"]["0.35"]
    res["claims"] = [
        claim("Stop distance from 0.20 m/s incl. 20 ms reaction (mm)", sd["forward_0.20"], r20["stop_mm"]),
        claim("Stop distance from 0.35 m/s incl. 20 ms reaction (mm)", sd["forward_0.35"], r35["stop_mm"]),
        claim("Pitch-over (tail lift) deceleration, standing, quasi-static (m/s2)", lim, res["tail_lift_decel_m_s2"]["quasi_static"],
              reason="deceleration raised slowly; the spec's closed-form case"),
        claim("Pitch-over (tail lift) deceleration, standing, applied as a step (m/s2)", lim, res["tail_lift_decel_m_s2"]["step"],
              reason="unlimited jerk: the compliant hips and neck overshoot; 0.25 m/s2 sweep steps"),
        claim("Brake margin = pitch-over / 2.0 m/s2 (step)", ST["brake_margin"],
              (res["tail_lift_decel_m_s2"]["step"] or float("nan")) / ST["brake_decel_m_s2"]),
        claim("Hardest stop the motors can make from 0.35 m/s, spec 0.25 N-m placeholder (m/s2)", None,
              res["motor_limited"]["spec_placeholder_%.2f" % HUB["stall_torque_Nm"]]["achieved_decel_m_s2"], comparable=False,
              reason="no spec figure; shows whether the wheel motor can pitch the robot over"),
        claim("Braking at 2.0 m/s2 from 0.35: tail load kept (fraction of static)", None, r35["tail_load_margin"], comparable=False,
              reason="spec gives the margin as a deceleration ratio, not a load"),
    ]
    jdump("brake", res)
    f, ax = fig(2, 2.8, sharex=False)
    for v, col in ((0.20, C["blue"]), (0.35, C["orange"])):
        a = logs[v]
        ax[0].plot(a[:, 0] - a[0, 0], a[:, 1], color=col, label="%.2f m/s" % v)
        ax[0].set_ylabel("speed (m/s)")
    ax[0].set_xlabel("time from the brake command (s)")
    ax[0].legend(frameon=False, fontsize=8)
    rows = res["sweep"]["step"]
    ax[1].plot([r["decel"] for r in rows], [r["tail_off_ms"] for r in rows], "o-", color=C["blue"], ms=3, label="step deceleration")
    ax[1].axvline(res["tail_lift_decel_m_s2"]["quasi_static"], color=C["green"], ls="-", label="quasi-static lift (sim)")
    ax[1].axvline(lim, color=C["red"], ls=":", label="spec pitch-over limit %.2f" % lim)
    ax[1].axvline(ST["brake_decel_m_s2"], color=C["grey"], ls="--", label="spec brake 2.0")
    ax[1].set_xlabel("deceleration (m/s2)"); ax[1].set_ylabel("longest tail lift (ms)")
    ax[1].legend(frameon=False, fontsize=8)
    save(f, "brake", "Braking at 2.0 m/s2 from each speed; deceleration sweep for pitch-over")
    return res


# =====================================================================================
def obstacle_xml(kind, h_mm, x0=0.30):
    h = h_mm / 1000.0
    if kind == "square":
        return '<geom name="step" class="world" type="box" pos="%g 0 %g" size="0.5 0.6 %g" rgba="0.62 0.55 0.46 1"/>' % (x0 + 0.5, h / 2, h / 2)
    R = 0.020          # rounded threshold: a 20 mm radius hump (estimate of a door-strip profile)
    return ('<geom name="step" class="world" type="cylinder" pos="%g 0 %g" size="%g 0.6" quat="0.7071068 0.7071068 0 0" '
            'rgba="0.62 0.55 0.46 1"/>' % (x0 + math.sqrt(R * R - (R - h) ** 2), h - R, R))


def threshold_run(kind, h_mm, v, hub_stall=None, pose="stand", record=None, tmax=6.0):
    x0 = 0.30
    sim = Sim(pose=pose, extra_world=obstacle_xml(kind, h_mm, x0), hub_stall_Nm=hub_stall)
    settle(sim, pose, 0.4)
    sim.drive(v)
    peak_t, min_v, max_pitch = 0.0, 9.0, 0.0
    success = False
    t_start = sim.d.time
    tw = sim.m.body("tail_wheel").id
    belly = False
    for i in range(int(tmax / sim.dt)):
        sim.step()
        peak_t = max(peak_t, abs(sim.frc("DL")), abs(sim.frc("DR")))
        if sim.d.time - t_start > 1.0:
            min_v = min(min_v, sim.fwd_speed())
        max_pitch = max(max_pitch, abs(sim.pitch_deg()))
        for g in ("hull_keel", "hull_mid", "skeg_rake", "skeg_upper", "bow_skirt", "pad_left", "pad_right"):
            if sim.in_contact(g):
                for k in range(sim.d.ncon):
                    c = sim.d.contact[k]
                    if sim.m.geom("step").id in (c.geom1, c.geom2) and sim.m.geom(g).id in (c.geom1, c.geom2):
                        belly = True
        if record:
            record(sim)
        if sim.d.xpos[tw][0] > x0 + 0.06 + (0.03 if kind == "square" else 0.0):
            success = True
            break
    return dict(kind=kind, height_mm=h_mm, speed=v, hub_stall=hub_stall or HUB["stall_torque_Nm"], success=success,
                time_s=sim.d.time - t_start, peak_wheel_torque_Nm=peak_t, min_speed_after_1s=min_v, max_pitch_deg=max_pitch,
                hull_touched_obstacle=belly)


def thresholds(record=None):
    rows = []
    for st in (None, HUB_LISTING_LOCKED_Nm):
        for kind, h in (("square", 4), ("square", 6), ("square", 8), ("rounded", 8)):
            for v in (SL["wheels"]["speed_m_s"], SL["wheels"]["speed_floor_confirmed_m_s"]):
                rows.append(threshold_run(kind, h, v, hub_stall=st))
    # creep (quasi-static) approach, closest to the spec's step table
    creep = [threshold_run("square", h, 0.05, tmax=14.0) for h in (6, 8, 10, 12)]
    res = dict(rows=rows, creep_0p05_m_s=creep, day_one_rating="square edges up to 6 mm, rounded thresholds up to 8 mm (spec mobility.day_one, estimates)",
               tyre_friction=TC["wheels"]["assumed_tyre_friction"], rounded_profile="20 mm radius hump (estimate)")

    def ok(kind, h, st):
        return all(r["success"] for r in rows if r["kind"] == kind and r["height_mm"] == h and abs(r["hub_stall"] - st) < 1e-9)
    hs = HUB["stall_torque_Nm"]
    res["claims"] = []
    for kind, h, rated in (("square", 4, True), ("square", 6, True), ("square", 8, False), ("rounded", 8, True)):
        sp, ls = ok(kind, h, hs), ok(kind, h, HUB_LISTING_LOCKED_Nm)
        res["claims"].append(dict(claim="%s edge %d mm at 0.20 and 0.35 m/s" % (kind.capitalize(), h), spec="rated" if rated else "not rated",
                                  sim="climbs (spec motor)" if sp else ("climbs only with 0.85 N-m listing motor" if ls else "fails both motors"),
                                  unit="", diff=None, verdict="agrees" if sp == rated else ("disagrees" if rated else "agrees (exceeds rating)"),
                                  reason="tyre friction 0.7 assumed; spec motor 0.25 N-m placeholder; listing 0.85 N-m"))
    lim_creep = max([r["height_mm"] for r in creep if r["success"]] or [0])
    res["claims"].append(claim("Highest square edge climbed at a 0.05 m/s creep, spec motor (mm)", None, lim_creep, comparable=False,
                               reason="spec step table: friction needed reaches 0.81 at 8 mm and 0.96 at 10 mm against 0.7 assumed"))
    for t in TC["wheels"]["step_table"]:
        tq = [r["peak_wheel_torque_Nm"] for r in rows if r["kind"] == "square" and r["height_mm"] == t["height_mm"] and r["success"]]
        if tq:
            res["claims"].append(claim("Drive torque per wheel for a %d mm square edge (N-m)" % t["height_mm"], t["drive_torque_per_wheel_Nm"], float(min(tq)),
                                       reason="sim peak includes the impact at speed; spec is quasi-static"))
    jdump("thresholds", res)
    f, ax = fig(1, 3.6, 8.5)
    a = ax[0]
    labels = []
    for k, r in enumerate(rows):
        lab = "%s %d mm @%.2f\n%.2f N-m" % (r["kind"][:2], r["height_mm"], r["speed"], r["hub_stall"])
        labels.append(lab)
        a.bar(k, r["peak_wheel_torque_Nm"], color=C["green"] if r["success"] else C["red"])
    a.axhline(HUB["stall_torque_Nm"], color=C["grey"], ls="--", label="spec hub limit 0.25 (placeholder)")
    a.set_xticks(range(len(rows))); a.set_xticklabels(labels, fontsize=6, rotation=90)
    a.set_ylabel("peak wheel torque (N-m)"); a.legend(frameon=False, fontsize=8)
    save(f, "thresholds", "Thresholds: green = climbed, red = stopped (standing pose)")
    return res


# =====================================================================================
def tilt_run(pose, direction, contact="full", rate_deg_s=3.0, start=4.0, stop=50.0, mu=1.5):
    """Tilt the 'table' by rotating gravity.  direction: 'side' (left edge up, tips right), 'rear' (nose up),
    'front' (nose down).  Wheels held by a stiff speed loop at zero (brake)."""
    sim = Sim(pose=pose, contact=contact, hub_stall_Nm=5.0, hub_kv=50.0, floor_friction=mu)   # wheels locked hard
    settle(sim, pose, 0.5)
    g = SPEC["torque_checks"]["gravity"]
    groups = {"tyre_left": "L", "tyre_right": "R", "pad_left": "L", "pad_right": "R", "tail_roller": "T"}
    first_lift = None
    ang = start
    roll0, pitch0, yaw0 = sim.roll_deg(), sim.pitch_deg(), sim.yaw()
    yaw_slip = None
    tipped = None
    lift_count = 0
    hist = []
    while ang < stop:
        a = ang * RAD
        if direction == "side":      # table rotated about x, left side up: gravity gains a -y component
            sim.m.opt.gravity[:] = [0, -g * math.sin(a), -g * math.cos(a)]
        elif direction == "rear":    # nose up: gravity gains a -x component
            sim.m.opt.gravity[:] = [-g * math.sin(a), 0, -g * math.cos(a)]
        else:
            sim.m.opt.gravity[:] = [g * math.sin(a), 0, -g * math.cos(a)]
        sim.step(10)
        ang += rate_deg_s * 10 * sim.dt
        load = {"L": 0.0, "R": 0.0, "T": 0.0}
        for gname, grp in groups.items():
            load[grp] += sim.normal_force(gname)
        hist.append((ang, load["L"], load["R"], load["T"]))
        up = {"side": "L", "rear": None, "front": "T"}[direction]
        if direction == "rear":
            lifted = load["L"] + load["R"] < 0.05
        else:
            lifted = load[up] < 0.05
        lift_count = (lift_count + 1) if lifted else 0
        if lift_count >= 3 and first_lift is None:          # 30 ms without load
            first_lift = ang - 2 * rate_deg_s * 10 * sim.dt
        if yaw_slip is None and abs(sim.yaw() - yaw0) > 2 * RAD:
            yaw_slip = ang
        dev = abs(sim.roll_deg() - roll0) if direction == "side" else abs(sim.pitch_deg() - pitch0)
        if dev > 10 and tipped is None:
            tipped = ang
            break
    # static tip angle from the settled model's own centre of mass and contact points (rigid-body check)
    mode = "yaw slip (uphill tyre slides, omni tail swings)" if (yaw_slip is not None and first_lift is not None and yaw_slip <= first_lift + 1.0) else "lift-off"
    return dict(pose=pose, direction=direction, contact=contact, floor_friction=mu, lift_off_deg=first_lift, yaw_slip_deg=yaw_slip,
                failure_mode=mode if first_lift is not None else None, tipped_deg=tipped, history=hist[::5])


def static_side_tip(pose, contact="centre"):
    """Closed-form side tip angle from the settled sim (centre of mass over the downhill tyre-tail line)."""
    sim = Sim(pose=pose, contact=contact)
    settle(sim, pose, 0.6)
    c = sim.subtree_com()
    fl = sim.m.geom("floor").id
    P = {}
    for k in range(sim.d.ncon):
        ct = sim.d.contact[k]
        o = ct.geom2 if ct.geom1 == fl else ct.geom1
        P.setdefault(sim.m.geom(o).name, []).append(ct.pos[:2].copy())
    T = np.mean(P["tail_roller"], 0)
    R = min((p for g, v in P.items() if g.endswith("right") for p in v), key=lambda p: p[1])
    d = R - T
    n = np.array([d[1], -d[0]]) / np.linalg.norm(d)
    n *= np.sign(n @ (c[:2] - T))
    return math.degrees(math.atan2(float(n @ (c[:2] - T)), c[2]))


def tilt(record=None):
    rows = []
    for pose in ("sit", "stand", "tall"):
        for direction in ("side", "rear", "front"):
            for contact in ("centre", "full"):
                if contact == "full" and direction != "side":
                    continue
                r = tilt_run(pose, direction, contact)
                rows.append({k: v for k, v in r.items() if k != "history"})
    r = tilt_run("stand", "side", "full", mu=SPEC["torque_checks"]["wheels"]["assumed_tyre_friction"])
    rows.append({k: v for k, v in r.items() if k != "history"})
    static = {p: static_side_tip(p) for p in ("sit", "stand", "tall")}
    spec_side = {"sit": ST["side_tip_sitting_deg"], "stand": ST["side_tip_standing_deg"], "tall": ST["side_tip_tall_deg"]}
    res = dict(rows=rows, static_side_tip_from_sim_geometry_deg=static, method="Gravity rotated at 3 deg/s; wheels braked; floor friction 1.5 so that nothing slides; "
               "lift-off = uphill supports carry < 0.05 N; tipped = body rotates 10 deg relative to the table")
    res["claims"] = []
    for pose in ("sit", "stand", "tall"):
        r = [x for x in rows if x["pose"] == pose and x["direction"] == "side" and x["contact"] == "centre"][0]
        rf = [x for x in rows if x["pose"] == pose and x["direction"] == "side" and x["contact"] == "full"][0]
        res["claims"].append(claim("Side tip angle, %s, static, from the simulated centre of mass and contacts (deg)" % pose, spec_side[pose], static[pose],
                                   reason="rigid-body check; tyre-tail tipping line (in sit the servo-held arms keep the tyres loaded, the spec takes the pads)"))
        res["claims"].append(claim("Side tilt, %s, contact centres: first failure on the tilt table (deg)" % pose, spec_side[pose], r["lift_off_deg"],
                                   reason="failure mode: %s; floor friction 1.5, wheels locked" % r["failure_mode"]))
        res["claims"].append(claim("Side tip angle, %s, full tyre and pad width (deg)" % pose, None, rf["lift_off_deg"], comparable=False,
                                   reason="spec states only the conservative contact-centre reading"))
        rr = [x for x in rows if x["pose"] == pose and x["direction"] == "rear"][0]
        res["claims"].append(claim("Rear (nose-up) tip angle, %s (deg)" % pose, None, rr["lift_off_deg"], comparable=False, reason="no spec figure"))
    jdump("tilt", res)
    f, ax = fig(1, 3.4)
    a = ax[0]
    poses = ["sit", "stand", "tall"]
    for k, (direction, col) in enumerate((("side", C["blue"]), ("rear", C["orange"]), ("front", C["green"]))):
        vals = [[x for x in rows if x["pose"] == p and x["direction"] == direction and x["contact"] == "centre"][0]["lift_off_deg"] or 0 for p in poses]
        a.bar(np.arange(3) + 0.25 * (k - 1), vals, 0.25, color=col, label=direction + " (sim)")
    a.scatter(np.arange(3) - 0.25, [spec_side[p] for p in poses], marker="_", s=400, color=C["red"], zorder=5, label="spec side tip")
    a.set_xticks(range(3)); a.set_xticklabels(poses); a.set_ylabel("table angle at first failure (deg)")
    a.set_ylim(0, 42)
    a.legend(frameon=False, fontsize=8, ncol=4, loc="upper center")
    save(f, "tilt", "Tilt table (contact-centre model): first failure; side tilts fail by yaw slip")
    return res


# =====================================================================================
def desk_xml(edge_x, angle_deg=0.0, drop=0.75):
    """A desk top at z = 0 whose edge is a line through (edge_x, 0) at angle_deg to the y axis; the
    floor 0.75 m below."""
    a = angle_deg * RAD
    L = 1.0
    cx = edge_x - L * math.cos(a)
    cy = -L * math.sin(a)
    q = [math.cos(a / 2), 0, 0, math.sin(a / 2)]
    return ('<geom name="desk" class="world" type="box" pos="%g %g -0.02" size="%g 1.2 0.02" quat="%g %g %g %g" material="desk"/>'
            '<geom name="ground" class="world" type="plane" pos="0 0 -%g" size="0 0 0.05" rgba="0.55 0.56 0.58 1"/>'
            % (cx, cy, L, *q, drop))


def cliff_run(v, pose="stand", angle=0.0, reverse=False, record=None, filter_ms=None, reaction_ms=20.0):
    cl = SL["cliff"]
    filter_ms = 10.0 if filter_ms is None else filter_ms
    edge = 0.40
    world = desk_xml(-edge if reverse else edge, angle + (180.0 if reverse else 0.0))
    sim = Sim(pose=pose, extra_world=world, floor=False)
    settle(sim, pose, 0.4)
    posekey = {"sit": "seated", "stand": "standing", "tall": "tall"}[pose]
    names = [s["name"] for s in SPEC["sensors"] if s["name"].startswith("cliff_")]
    expect = {n: cl["expected_floor_distance_mm"]["bow" if "bow" in n else "stern"][posekey] for n in names}
    over_ms = {n: 0 for n in names}
    trig_t = brake_t = None
    sim.drive(-v if reverse else v)
    t0 = sim.d.time
    fell = False
    min_clear = 9.0
    while sim.d.time - t0 < 6.0:
        sim.step()
        for n in names:
            rd = sim.d.sensor(n).data[0]
            mm = 1e9 if rd < 0 else rd * 1000
            over_ms[n] = over_ms[n] + 1 if mm > expect[n] + cl["drop_beyond_expected_mm"] else 0
            if trig_t is None and over_ms[n] >= filter_ms:
                trig_t = sim.d.time
                trig_name = n
        if trig_t is not None and brake_t is None and sim.d.time >= trig_t + reaction_ms / 1000:
            brake_t = sim.d.time
            sim.brake = SL["wheels"]["brake_m_s2"]
            sim.drive(0.0)
        if record:
            record(sim)
        if sim.d.qpos[2] < -0.03:
            fell = True
            break
        if brake_t and abs(sim.fwd_speed()) < 0.001 and sim.d.time > brake_t + 0.3:
            break
    # margin: distance from the edge line to the nearest ground-contact point of tyres / tail (edge normal direction)
    a = (angle + (180.0 if reverse else 0.0)) * RAD
    nrm = np.array([math.cos(a), math.sin(a)])
    e0 = np.array([-edge if reverse else edge, 0.0])
    margins = {}
    for gname in ("tyre_left", "tyre_right", "tail_roller"):
        gid = sim.m.geom(gname).id
        p = sim.d.geom_xpos[gid][:2]
        r = sim.m.geom_size[gid][0]
        margins[gname] = float(((e0 - p) @ nrm) * 1000)   # distance of the axle ahead of... positive = still on the desk
    return dict(speed=v, pose=pose, edge_angle_deg=angle, reverse=reverse, fell=fell,
                triggered=trig_t is not None, trigger_sensor=trig_name if trig_t else None,
                travel_after_trigger_mm=None if trig_t is None else None,
                axle_to_edge_mm=margins, min_axle_to_edge_mm=min(margins.values()),
                note="axle_to_edge: distance from each wheel centre to the desk edge along the edge normal, positive = over the desk. "
                     "A wheel tips over the edge when this goes below 0 (its contact point is under the centre)")


def cliff(record=None):
    rows = []
    for pose, v, ang, rev in (("stand", 0.20, 0, False), ("stand", 0.35, 0, False), ("tall", 0.35, 0, False), ("tall", 0.20, 0, False),
                              ("stand", 0.20, 45, False), ("stand", 0.35, 45, False), ("stand", 0.20, 70, False), ("stand", 0.35, 70, False),
                              ("stand", 0.10, 0, True), ("stand", 0.10, 30, True)):
        rows.append(cliff_run(v, pose, ang, rev))
    res = dict(rows=rows, logic="Spec safety_limits.cliff: any sensor reads more than 20 mm beyond the pose's expected floor distance for 10 ms; "
               "then 20 ms reaction; then brake at 2 m/s2.  Rangefinder = ray from each cliff sensor position straight down.")
    ok_all = all(not r["fell"] and r["min_axle_to_edge_mm"] > 0 for r in rows)
    res["claims"] = [dict(claim="Edge stop, forward/reverse/angled approaches at the spec speeds", spec="stops on the desk", sim="stops on the desk in every case" if ok_all else
                          "fails in %d of %d cases" % (sum(1 for r in rows if r["fell"] or r["min_axle_to_edge_mm"] <= 0), len(rows)),
                          unit="", diff=None, verdict="agrees" if ok_all else "disagrees", reason="see results/cliff.json")]
    for r in rows:
        if not r["reverse"] and r["edge_angle_deg"] == 0 and r["pose"] == "stand":
            res["claims"].append(claim("Wheel axle to desk edge after a square-on stop from %.2f m/s (mm)" % r["speed"],
                                       ST["sensor_lead_mm"]["bow_ahead_of_wheel_contact"] - ST["stop_distance_mm"]["forward_%.2f" % r["speed"]],
                                       r["min_axle_to_edge_mm"], reason="spec value = sensor lead 40 mm less the stated stop distance"))
    jdump("cliff", res)
    f, ax = fig(1, 3.4, 8.0)
    a = ax[0]
    labs = ["%s %.2f %s%d deg" % (r["pose"], r["speed"], "rev " if r["reverse"] else "", r["edge_angle_deg"]) for r in rows]
    vals = [r["min_axle_to_edge_mm"] for r in rows]
    a.barh(range(len(rows)), vals, color=[C["red"] if (r["fell"] or r["min_axle_to_edge_mm"] <= 0) else C["green"] for r in rows])
    a.axvline(0, color="k", lw=0.8)
    a.set_yticks(range(len(rows))); a.set_yticklabels(labs, fontsize=8); a.set_xlabel("nearest wheel centre to the desk edge after stopping (mm)")
    save(f, "cliff", "Desk-edge stop (cliff sensors as ray casts, 10 ms filter, 20 ms reaction, 2 m/s2 brake)")
    return res


# =====================================================================================
def neck_while_gliding(record=None):
    out = {}
    for label, nod in (("baseline", False), ("fast_nod", True)):
        sim = Sim(pose="stand")
        settle(sim, "stand", 0.5)
        sim.drive(SL["wheels"]["speed_m_s"])
        sim.run(1.0)
        n1_0, h2_0 = sim.target["N1"], sim.target["H2"]
        pitch, tail, v, yaw0 = [], [], [], sim.yaw()
        t0 = sim.d.time
        for i in range(int(2.5 / sim.dt)):
            tt = sim.d.time - t0
            if nod:
                ph = int(tt / 0.3) % 2   # square-wave targets, at the speed caps (150 and 240 deg/s)
                sim.set_target("N1", n1_0 + (25 * RAD if ph else -10 * RAD))
                sim.set_target("H2", h2_0 + (-30 * RAD if ph else 25 * RAD))
            sim.step()
            if record:
                record(sim)
            pitch.append(sim.pitch_deg()); tail.append(sim.normal_force("tail_roller")); v.append(sim.fwd_speed())
        out[label] = dict(pitch_range_deg=float(np.ptp(pitch)), tail_min_N=float(np.min(tail)), tail_max_N=float(np.max(tail)),
                          speed_range_m_s=float(np.ptp(v)), yaw_drift_deg=float((sim.yaw() - yaw0) / RAD), pitch=pitch[::10], tail=tail[::10])
    res = {k: {kk: vv for kk, vv in v.items() if kk not in ("pitch", "tail")} for k, v in out.items()}
    res["gesture"] = "N1 -10/+25 deg and H2 +25/-30 deg about the cruise pose, flipped every 0.3 s, at the spec speed caps, while gliding at 0.20 m/s"
    res["claims"] = [claim("Fast nod while gliding: body pitch disturbance (deg)", None, res["fast_nod"]["pitch_range_deg"], comparable=False,
                           reason="spec states the gesture is allowed but gives no figure; tail load min %.1f N (never lifts if > 0)" % res["fast_nod"]["tail_min_N"])]
    jdump("neck_while_gliding", res)
    f, ax = fig(2, 2.4)
    t = np.arange(len(out["baseline"]["pitch"])) * 10 * 0.001
    for k, col in (("baseline", C["grey"]), ("fast_nod", C["orange"])):
        ax[0].plot(t, out[k]["pitch"], color=col, label=k)
        ax[1].plot(t, out[k]["tail"], color=col, label=k)
    ax[0].set_ylabel("body pitch (deg)"); ax[0].legend(frameon=False, fontsize=8)
    ax[1].set_ylabel("tail wheel load (N)"); ax[1].set_xlabel("time (s)")
    save(f, "neck_while_gliding", "Fast nod while gliding at 0.20 m/s")
    return res


# =====================================================================================
def knock_pose(sim):
    """Find N1, N2, H2 (within range) that put the bill tip on the floor about 117 mm ahead of N1 (spec lever)."""
    lever = [c for c in SPEC["contact_forces_N"] if c["where"].startswith("Bill tip")][0]["lever_mm"] / 1000.0
    m, d = sim.m, sim.d
    q0 = d.qpos.copy()
    tip = m.site("bill_tip").id
    n1pos = d.xpos[m.body("neck_lower_link").id].copy()
    best = None
    ja = {k: m.jnt_qposadr[m.actuator_trnid[sim.aid[k], 0]] for k in ("N1", "N2", "H2")}
    rng = {k: m.actuator_actrange[sim.aid[k]] for k in ja}
    head_geoms = [g for g in range(m.ngeom) if m.geom_bodyid[g] in (m.body("head").id, m.body("neck_upper_link").id, m.body("neck_lower_link").id)
                  and m.geom_contype[g]]
    for n1 in np.arange(rng["N1"][0], rng["N1"][1] - 12 * RAD, 2 * RAD):      # leave room to press past contact
        for n2 in np.arange(rng["N2"][0], rng["N2"][1], 3 * RAD):
            for h2 in np.arange(rng["H2"][0], rng["H2"][1], 5 * RAD):
                d.qpos[:] = q0
                d.qpos[ja["N1"]], d.qpos[ja["N2"]], d.qpos[ja["H2"]] = n1, n2, h2
                mujoco.mj_kinematics(m, d)
                p = d.site_xpos[tip]
                if not (0.002 < p[2] < 0.008):
                    continue
                # nothing else of the head or neck may be lower than the tip, and the tip must be ahead of the bow
                mujoco.mj_forward(m, d)
                neckhead = {m.body(n).id for n in ("neck_lower_link", "neck_upper_link", "wrist", "head_cradle", "head", "crest")}
                bill = m.geom("bill").id
                if any(d.contact[k].dist < 0 and (m.geom_bodyid[d.contact[k].geom1] in neckhead or m.geom_bodyid[d.contact[k].geom2] in neckhead)
                       and bill not in (d.contact[k].geom1, d.contact[k].geom2) for k in range(d.ncon)):
                    continue
                if p[0] < 0.13:
                    continue
                err = abs((p[0] - n1pos[0]) - lever)
                if best is None or err < best[0]:
                    best = (err, n1, n2, h2, p.copy())
    d.qpos[:] = q0
    mujoco.mj_forward(m, d)
    return best


def knock(record=None, caps=None):
    rows = {}
    caps = caps or {"knock_cap_0.48": 0.48, "neck_default_cap_50pct": None, "knock_cap_0.48_at_20pct_speed": (0.48, 0.2)}
    pose_found = None
    for lab, cap in caps.items():
        spd = 1.0
        if isinstance(cap, tuple):
            cap, spd = cap
        sim = Sim(pose="sit")
        sim.run(0.3)
        best = knock_pose(sim)
        if best is None:
            raise RuntimeError("no knock pose found")
        err, n1, n2, h2, p = best
        pose_found = dict(N1_deg=n1 / RAD, N2_deg=n2 / RAD, H2_deg=h2 / RAD, tip_xyz_mm=(p * 1000).tolist())
        # move to 15 deg above the contact pose, slowly
        sim.set_target("N2", n2, 0.5); sim.set_target("H2", h2, 0.5); sim.set_target("N1", n1 - 15 * RAD, 0.5)
        for _ in range(int(2.0 / sim.dt)):
            sim.step()
            if record:
                record(sim)
        if cap is not None:
            sim.set_force_limit("N1", cap)
        # the tap: N1 at full speed to 8 deg past contact, hold 0.6 s, back
        sim.set_target("N1", n1 + 8 * RAD, spd)
        F = []
        for _ in range(int(0.8 / sim.dt)):
            sim.step()
            F.append(np.linalg.norm(sim.contact_force("bill")))
            if record:
                record(sim)
        sim.set_target("N1", n1 - 15 * RAD)
        for _ in range(int(0.5 / sim.dt)):
            sim.step()
            if record:
                record(sim)
        F = np.array(F)
        rows[lab] = dict(N1_speed_deg_s=float(sim.m.actuator_ctrlrange[sim.aid["N1"], 1] * spd / RAD), N1_force_limit_Nm=float(sim.force_limit("N1")), peak_N=float(F.max()), steady_N=float(F[-200:].mean()),
                         body_lifted=bool(sim.normal_force("tail_roller") < 0.05))
    spec_f = [c for c in SPEC["contact_forces_N"] if c["where"].startswith("Bill tip")][0]
    res = dict(pose=pose_found, rows=rows, spec=spec_f,
               note="Peak depends on the bill contact stiffness (TPU tip modelled with a 10 ms contact time constant, an estimate).")
    k = rows["knock_cap_0.48"]
    res["claims"] = [
        claim("Knock: bill tip force, steady press with N1 capped at 0.48 N-m (N)", spec_f["force_N"], k["steady_N"], direction="sim<=spec"),
        claim("Knock: bill tip peak force at the tap (N)", spec_f["force_N"], k["peak_N"], direction="sim<=spec",
              reason="impact at the 150 deg/s N1 speed cap; the torque cap does not limit the momentum of the head and the reflected "
                     "rotor inertia (0.028 kg m2, unverified); contact stiffness assumed"),
    ]
    if "knock_cap_0.48_at_20pct_speed" in rows:
        res["claims"].append(claim("Knock peak force with N1 slowed to 30 deg/s for the tap (N)", spec_f["force_N"], rows["knock_cap_0.48_at_20pct_speed"]["peak_N"],
                                   direction="sim<=spec", reason="same cap, 20% of the speed cap"))
    if "neck_default_cap_50pct" in rows:
        res["claims"].append(claim("Knock without the 0.48 N-m knock cap (50% neck cap): steady force (N)", spec_f["force_N"],
                                   rows["neck_default_cap_50pct"]["steady_N"], direction="sim<=spec"))
    jdump("knock", res)
    return res


# =====================================================================================
def static_torques(record=None):
    sim = Sim(pose="sit")
    m, d = sim.m, sim.d
    mujoco.mj_forward(m, d)
    q0 = d.qpos.copy()
    dof = {k: m.jnt_dofadr[m.actuator_trnid[sim.aid[k], 0]] for k in ("N1", "N2", "H2", "H1", "H3")}
    qa = {k: m.jnt_qposadr[m.actuator_trnid[sim.aid[k], 0]] for k in dof}
    rng = {k: m.jnt_range[m.actuator_trnid[sim.aid[k], 0]] for k in dof}
    worst = {"N1": (0, None), "N2": (0, None), "H2": (0, None)}
    for n1 in np.linspace(*rng["N1"], 46):
        for n2 in np.linspace(*rng["N2"], 34):
            d.qpos[:] = q0
            d.qpos[qa["N1"]], d.qpos[qa["N2"]] = n1, n2
            d.qvel[:] = 0
            mujoco.mj_forward(m, d)
            for k in ("N1", "N2"):
                tq = abs(d.qfrc_bias[dof[k]])
                if tq > worst[k][0]:
                    worst[k] = (tq, (n1 / RAD, n2 / RAD))
            for h2 in np.linspace(*rng["H2"], 9):
                d.qpos[qa["H2"]] = h2
                mujoco.mj_forward(m, d)
                tq = abs(d.qfrc_bias[dof["H2"]])
                if tq > worst["H2"][0]:
                    worst["H2"] = (tq, (n1 / RAD, n2 / RAD, h2 / RAD))
    # neutral pose and a 20 degree forward lean of N1 from neutral
    d.qpos[:] = q0; mujoco.mj_forward(m, d)
    neutral = abs(d.qfrc_bias[dof["N1"]])
    d.qpos[qa["N1"]] = q0[qa["N1"]] + 20 * RAD; mujoco.mj_forward(m, d)
    lean = abs(d.qfrc_bias[dof["N1"]])
    # head centre of mass offset from the H2 axis
    head_ids = [m.body(n).id for n in ("head_cradle", "head", "crest")]
    d.qpos[:] = q0; mujoco.mj_forward(m, d)
    mh = sum(m.body_mass[i] for i in head_ids)
    ch = sum(m.body_mass[i] * d.xipos[i] for i in head_ids) / mh
    h2_axis_pt = d.xanchor[m.actuator_trnid[sim.aid["H2"], 0]]
    off = float(np.linalg.norm((ch - h2_axis_pt)[[0, 2]]) * 1000)
    xl = sim.b.act_models["Dynamixel XL330-M288-T"]
    res = dict(worst_N1=dict(Nm=worst["N1"][0], pose_deg=worst["N1"][1]), worst_N2=dict(Nm=worst["N2"][0], pose_deg=worst["N2"][1]),
               worst_H2=dict(Nm=worst["H2"][0], pose_deg=worst["H2"][1]), N1_neutral_Nm=neutral, N1_lean20_Nm=lean,
               head_com_offset_from_H2_axis_mm=off, head_mass_g=1000 * mh,
               usable_N1_after_cap_12V=sim.force_limit("N1"), usable_xl_at_0p6A=sim.force_limit("H2"),
               method="Gravity torque (qfrc_bias, zero velocity) over a grid of N1 x N2 (x H2) inside the joint ranges, torso sitting")
    T = TC
    res["claims"] = [
        claim("N1 worst static torque (N-m)", T["N1"]["worst_static_Nm"], res["worst_N1"]["Nm"]),
        claim("N2 worst static torque (N-m)", T["N2"]["worst_static_Nm"], res["worst_N2"]["Nm"]),
        claim("N1 torque at the neutral S-pose (N-m)", T["N1"]["neutral_pose_Nm"], neutral, tol=1.0,
              reason="small number; agrees if within 0.01 N-m", direction=None),
        claim("N1 torque, 20 deg lean (N-m)", T["N1"]["lean_20deg_Nm"], lean),
        claim("H2 worst static torque (N-m) vs spec at a 15 mm offset", T["H2"]["at_15mm_Nm"], res["worst_H2"]["Nm"], direction="sim<=spec",
              reason="model head centre of mass is %.1f mm from the H2 axis (parts table)" % off),
        claim("N1 margin after the 50% cap at 12 V", T["N1"]["margin_after_cap"]["12V"], sim.force_limit("N1") / res["worst_N1"]["Nm"]),
    ]
    # the neutral claim: replace with absolute tolerance
    c = res["claims"][2]
    c["verdict"] = "agrees" if abs(neutral - T["N1"]["neutral_pose_Nm"]) <= 0.01 else "disagrees"
    jdump("static_torques", res)
    return res


EXPERIMENTS = dict(sit_stand=sit_stand, glide20=lambda: glide_straight(0.20), glide35=lambda: glide_straight(0.35), turn=turn, brake=brake,
                   thresholds=thresholds, tilt=tilt, cliff=cliff, neck=neck_while_gliding, knock=knock, static=static_torques)

if __name__ == "__main__":
    names = sys.argv[1:] or list(EXPERIMENTS)
    for n in names:
        t = time.time()
        r = EXPERIMENTS[n]()
        print("== %s (%.1f s wall)" % (n, time.time() - t))
        for c in r.get("claims", []):
            d = c.get("diff")
            print("   %-70s spec %-10s sim %-10s %s %s" % (c["claim"][:70], ("%.3g" % c["spec"]) if isinstance(c["spec"], (int, float)) else c["spec"],
                                                    ("%.3g" % c["sim"]) if isinstance(c["sim"], (int, float)) else c["sim"],
                                                    ("%+.0f%%" % (100 * d)) if d is not None else "", c["verdict"]))
