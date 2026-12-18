#!/usr/bin/env python3
"""Scripted (hand-written) experiments on the Glide model.  Each writes results/<name>.json and
results/<name>.png.  Run all:  python exp_glide.py   or some:  python exp_glide.py brake tilt

Spec numbers are read from spec.json at run time.  Assumptions are in gen_mjcf.ASSUMED and in
the comments below; every hub-motor figure is unverified (spec and research brief 06).
"""
from __future__ import annotations

import math
import os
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


def claim(name, spec, sim, unit="", tol=None, comparable=True, reason="", direction=None, safety=False):
    """One row of the claims table.  verdict: agrees (within tol), disagrees, not comparable.  safety=True marks a row
    that checks a safety rule (edge stop, slope, knock force, brake margin): make_report.py fails when one of those
    disagrees unless the disagreement is listed with a spec-change proposal in known_conflicts.py."""
    row = dict(claim=name, spec=spec, sim=sim, unit=unit, safety=bool(safety))
    if tol is None:
        # A safety row with a direction checks a rule limit: no tolerance band.  (Before this, a 9.3 mm stop against
        # the 10 mm rule read "agrees" because it was within the general 15% model tolerance.)
        tol = 0.0 if (safety and direction) else 0.15
    if not comparable or spec is None or sim is None:
        row.update(diff=None, verdict="not comparable", reason=reason)
        return row
    diff = (sim - spec) / abs(spec) if spec else None
    ok = diff is not None and abs(diff) <= tol
    if direction == "sim<=spec" and sim <= spec:
        ok = True
    if direction == "sim>=spec" and sim >= spec:
        ok = True
    row.update(diff=diff, verdict="agrees" if ok else "disagrees", reason=reason, direction=direction, tol=tol)
    return row


_WR = SL["wheels"]
TRAVEL_POSES = (_WR.get("travel_poses") or {}).get("poses")          # revision C: ["stand"]; revision B: absent (any pose)
RETRACE_ONLY = (_WR.get("reverse_rule") or {}).get("mode") == "retrace"   # revision C: reversing only back along the path driven
SLOPE_MODE = _WR.get("slope_mode")                                       # revision C: caps and brake from slope_mode.threshold_deg


def refused_by_rules(pose=None, reverse=False):
    """Why the spec's motion rules refuse this case ('' when they allow it).  This harness's reversing cases drive
    backwards into floor the robot has not driven over; revision C refuses that (reverse_rule, REVERSE_NOT_RETRACE) and
    refuses wheels outside travel_poses (ERR_POSTURE).  The revision C reverse rule is checked by exp_revc.py retrace."""
    why = []
    if reverse and RETRACE_ONLY:
        why.append("reversing into floor not driven over is refused (safety_limits.wheels.reverse_rule, retrace only); the allowed reverse is checked in revc_claims")
    if pose and TRAVEL_POSES and pose not in TRAVEL_POSES:
        why.append("wheels do not move in the %s pose (safety_limits.wheels.travel_poses: %s)" % (pose, ", ".join(TRAVEL_POSES)))
    return "; ".join(why)


def scope(row, why):
    """A safety row for a case the spec's rules refuse becomes an information row (safety=False), its text prefixed so that
    it cannot be mistaken for a rule check.  The figure and the verdict are kept unchanged."""
    if not why or not row.get("safety"):
        return row
    return dict(row, safety=False, claim="Refused by the spec's motion rules (information only): " + row["claim"],
                reason=(row.get("reason") or "") + "; refused: " + why)


def brake_for_slope(slope_deg):
    """Brake rate the spine applies at this measured slope (revision C slope mode), else the brake rule."""
    if SLOPE_MODE and slope_deg >= SLOPE_MODE["threshold_deg"]:
        return SLOPE_MODE["brake_m_s2"]
    return _WR["brake_m_s2"]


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


def hip_rate_run(rate_deg_s, mass="design"):
    """Sit > stand > tall > sit with the hips commanded at rate_deg_s (revision B: posture rate, reflex rate, speed cap)."""
    sim = Sim(pose="sit", mass=mass)
    sim.hooks.append(hip_cap_logic)
    cap = sim.m.actuator_ctrlrange[sim.aid["HL"], 1]
    if rate_deg_s * RAD > cap:       # a rate above the spec cap (comparison case only): widen the actuator range for this run
        for k in ("HL", "HR"):
            sim.m.actuator_ctrlrange[sim.aid[k]] = [-rate_deg_s * RAD, rate_deg_s * RAD]
        cap = rate_deg_s * RAD
    sc = rate_deg_s * RAD / cap
    pk = po = 0.0
    times = []
    for pose, dur in (("sit", 0.4), ("stand", 1.6), ("tall", 1.6), ("sit", 2.0)):
        ang = sim.b.ref["HL"] if pose == "sit" else J["HL"]["poses_deg"][pose]
        for k in ("HL", "HR"):
            sim.set_target(k, ang * RAD, min(1.0, sc))
        t0, reached = sim.d.time, None
        for _ in range(int(dur / sim.dt)):
            sim.step()
            pk = max(pk, abs(sim.frc("HL"))); po = max(po, abs(sim.out_torque("HL")))
            if reached is None and abs(sim.aq("HL") - ang * RAD) < 1 * RAD and sim.d.time - t0 > 0.05:
                reached = sim.d.time - t0
        times.append(reached)
    return dict(rate_deg_s=rate_deg_s, mass=mass, peak_command_Nm=pk, peak_output_Nm=po, times_s=dict(stand=times[1], tall=times[2], sit_from_tall=times[3]))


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
    # revision B: the hips at the posture rate, the reflex-sit rate and the speed cap, hard-cap mass
    PO = SL.get("posture", {})
    rates = [("posture", PO.get("posture_rate_deg_s", 29.5)), ("reflex", PO.get("reflex_sit_rate_deg_s", 45)), ("cap", SL["joint_speed_deg_s"]["hips"]), ("90", 90)]
    res["rate_sweep"] = {lab: hip_rate_run(r, "cap") for lab, r in rates}
    rs = res["rate_sweep"]
    res["revb_summary"] = {"peak_output_cap": round(rs["cap"]["peak_output_Nm"], 2), "peak_command_cap": round(rs["cap"]["peak_command_Nm"], 2),
                           "peak_command_posture": round(rs["posture"]["peak_command_Nm"], 2), "peak_command_reflex": round(rs["reflex"]["peak_command_Nm"], 2),
                           "peak_command_90": round(rs["90"]["peak_command_Nm"], 2), "reflex_sit_from_tall_s": round(rs["reflex"]["times_s"]["sit_from_tall"], 2),
                           "static_standing": round(st["hip_static"], 3)}
    sts = sim.b.act_models["Feetech STS3215 12 V"]
    cap_96 = sts["stall_torque_Nm"] * SL["torque"]["hips_standing_fraction"] * SPEC["safety_limits"]["battery"]["rails_off_V"] / 12.0
    HD = TC["hips"].get("dynamic_simulated", {})
    res["claims"] = [
        claim("Stand pitch (deg)", ST["stand_pitch_deg"], st["pitch"]),
        claim("Tall pitch (deg)", ST["tall_pitch_deg"], tl["pitch"]),
        claim("Hip static torque standing (N-m)", TC["hips"]["static_Nm"], st["hip_static"],
              reason="revision B formula: (contact load - hub motor weight) x lever - arm weight x lever / 2"),
        claim("Wheel contact load standing, per wheel (N)", TC["hips"]["wheel_load_N"], st["tyre_N"]),
        claim("Hip peak output torque, sit-stand-tall-sit at the %d deg/s hip cap, hard-cap mass (N-m)" % SL["joint_speed_deg_s"]["hips"],
              HD.get("peak_output_Nm_at_speed_cap"), rs["cap"]["peak_output_Nm"], direction="sim<=spec"),
        claim("Hip peak command at the %d deg/s cap, hard-cap mass, vs the 60%% cap at %.1f V (N-m)" % (SL["joint_speed_deg_s"]["hips"], SPEC["safety_limits"]["battery"]["rails_off_V"]),
              cap_96, rs["cap"]["peak_command_Nm"], direction="sim<=spec",
              reason="the command includes the motor's speed-dependent drag; at 90 deg/s it is %.2f N-m (revision A cap)" % rs["90"]["peak_command_Nm"]),
        claim("Reflex sit from tall at %d deg/s (s)" % PO.get("reflex_sit_rate_deg_s", 45),
              SL["brain_heartbeat"]["sit_budget_ms"]["hips_tall_to_sit_at_45_deg_s"] / 1000.0, rs["reflex"]["times_s"]["sit_from_tall"],
              reason="spec = safety_limits.brain_heartbeat.sit_budget_ms.hips_tall_to_sit_at_45_deg_s (a model figure, general 15%% model band); "
                     "the simulated time includes the last degree of settling (%+.0f ms against the term); the safety check is the next row"
                     % (1000 * rs["reflex"]["times_s"]["sit_from_tall"] - SL["brain_heartbeat"]["sit_budget_ms"]["hips_tall_to_sit_at_45_deg_s"])),
        claim("Brain lost: brake from the floor-confirmed cap + simulated reflex sit from tall + motor off, against the deadline (ms)",
              SL["brain_heartbeat"]["sit_budget_ms"]["deadline"],
              SL["brain_heartbeat"]["sit_budget_ms"]["brake_from_floor_confirmed_cap"] + 1000 * rs["reflex"]["times_s"]["sit_from_tall"]
              + SL["brain_heartbeat"]["sit_budget_ms"]["motor_enable_off_after_sit"], direction="sim<=spec", safety=True,
              reason="spec = safety_limits.brain_heartbeat.sit_budget_ms.deadline; brake and motor-off terms from the spec, sit time from this run"),
        claim("Tall pose reached (hip deg)", J["HL"]["poses_deg"]["tall"], tl["hip_angle"],
              tol=0.02, reason="revision B: tall = 33 deg, the last angle inside the spine's clamp"),
        claim("Rise at collar, stand (mm)", ST["rise_at_collar_mm"]["stand"], res["collar_rise_mm"]["stand"]),
        claim("Rise at collar, tall (mm)", ST["rise_at_collar_mm"]["tall"], res["collar_rise_mm"]["tall"]),
        claim("Sit to stand time (s)", None, stand_time, comparable=False,
              reason="at the hip speed cap; commanded posture changes take 0.8 s (safety_limits.posture); cap implies %.2f s" % expected),
    ]
    jdump("sit_stand", res)
    f, ax = fig(3, 2.4)
    ax[0].plot(t, log["ang"], color=C["blue"], label="hip angle")
    ax[0].plot(t, log["tgt"], "--", color=C["grey"], label="target")
    ax[0].set_ylabel("hip (deg)"); ax[0].legend(frameon=False, fontsize=8)
    ax[1].plot(t, log["hl"], color=C["blue"], label="HL")
    ax[1].plot(t, log["out"], color=C["orange"], label="HL output (less motor drag)")
    ax[1].axhline(TC["hips"]["static_Nm"], color=C["red"], ls=":", label="spec static standing")
    ax[1].axhline(res["hip_cap_standing_Nm"], color=C["grey"], ls="--", label="60% cap at 12 V")
    ax[1].set_ylabel("hip torque (N-m)"); ax[1].legend(frameon=False, fontsize=8, ncol=4)
    ax[2].plot(t, log["pitch"], color=C["green"])
    ax[2].set_ylabel("body pitch (deg)"); ax[2].set_xlabel("time (s)")
    save(f, "sit_stand", "Sit > stand > tall > sit (hips at the %g deg/s cap; 25%% cap while retracting)" % SL["joint_speed_deg_s"]["hips"])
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
    vtop = SL["wheels"].get("speed_floor_confirmed_m_s")
    if vtop is not None and abs(v - vtop) < 1e-6:
        res["claims"].append(claim("Wheel speed needed at the %.2f m/s top speed (rpm)" % v, TC["wheels"]["speed_needed_rpm_at_top_speed"], res["wheel_rpm_cruise"]))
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
        claim("Tail swing speed at the %.0f deg/s yaw cap (m/s)" % (rate / RAD), ST["tail_swing_speed_m_s_at_yaw_cap"], res["tail_swing_speed_peak_m_s"],
              reason="peak yaw rate reached %.0f deg/s" % res["peak_rate_deg_s"]),
        claim("Turn on the spot 360 deg: final heading error (deg)", None, res["yaw_error_deg"], comparable=False, reason="no spec figure"),
    ]
    jdump("turn", res)
    f, ax = fig(2, 2.6)
    ax[0].plot(t, log["yaw"], color=C["blue"]); ax[0].axhline(360, color=C["grey"], ls="--")
    ax[0].set_ylabel("heading (deg)")
    ax[1].plot(t, log["tl"], color=C["blue"], label="left"); ax[1].plot(t, log["tr"], color=C["orange"], label="right")
    ax[1].set_ylabel("wheel torque (N-m)"); ax[1].set_xlabel("time (s)"); ax[1].legend(frameon=False, fontsize=8)
    save(f, "turn", "Turn on the spot, 360 deg at the %.0f deg/s yaw cap" % (rate / RAD))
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


def _tilted_sim(pose="stand", mass="design", slope_deg=0.0):
    """Robot with wheels held hard on a floor of friction 1.5; slope_deg > 0 = settled facing down a slope of that angle."""
    g = SPEC["torque_checks"]["gravity"]
    th = slope_deg * RAD
    sim = Sim(pose=pose, hub_stall_Nm=5.0, hub_kv=3.0, floor_friction=1.5, mass=mass,
              gravity=[g * math.sin(th), 0, -g * math.cos(th)] if slope_deg else None)
    settle(sim, pose, 0.8 if slope_deg else 0.5)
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


def pitch_over_step(a, pose="stand", mass="design", slope_deg=0.0):
    """Step braking load `a` (m/s2) applied at once, on level ground or facing down a slope (the slope adds g sin(theta))."""
    sim = _tilted_sim(pose, mass, slope_deg)
    g = SPEC["torque_checks"]["gravity"]
    th = slope_deg * RAD
    sim.m.opt.gravity[:] = [a + g * math.sin(th), 0, -g * math.cos(th)]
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
        # revision B (after audit): the spec's stopping distances use the worst-case edge-to-brake time (the spec's figure), so the run does too
        r = brake_run(v, ST["brake_decel_m_s2"], reaction_s=SL["cliff"].get("worst_case_edge_to_brake_ms", 20.0) / 1000.0, log=lg)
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

    # revision B: the same step sweep at the hard-cap mass and in the tall pose; a planned stop with the brake rate ramped over 0.2 s;
    # the listing motor (0.85 N-m) with the spine's 2.0 m/s2 cap applied
    res["sweep"]["step_cap_mass"] = [dict(decel=float(a), **pitch_over_step(float(a), mass="cap")) for a in np.arange(3.5, 7.01, 0.25)]
    res["sweep"]["step_tall"] = [dict(decel=float(a), **pitch_over_step(float(a), pose="tall")) for a in np.arange(3.5, 7.01, 0.25)]
    first = lambda rows: next((r["decel"] for r in rows if r["tail_off_ms"] >= 30), None)
    ramp = SL["wheels"].get("planned_stop_ramp_s", 0.2)
    res["runs"]["0.25_ramped"] = brake_run(0.25, ST["brake_decel_m_s2"], reaction_s=0.020, ramp_s=ramp)
    res["runs"]["0.25_step"] = brake_run(0.25, ST["brake_decel_m_s2"], reaction_s=0.020)
    res["runs"]["0.25_listing_motor_capped"] = brake_run(0.25, ST["brake_decel_m_s2"], hub_stall=HUB_LISTING_LOCKED_Nm, reaction_s=0.020)
    # braking facing down a slope: the 5 deg day-one rating and the 7 deg stop-and-sit slope (the slope adds g sin(theta))
    res["sweep"]["step_down_slope"] = {}
    for pose, mass in (("tall", "design"), ("stand", "cap")) + ((("stand", "design"),) if TRAVEL_POSES else ()):
        for sd in (5.0, float(SL["slope"]["stop_and_sit_deg"])):
            res["sweep"]["step_down_slope"]["%s_%s_%g" % (pose, mass, sd)] = [dict(decel=float(a), **pitch_over_step(float(a), pose=pose, mass=mass, slope_deg=sd))
                                                                               for a in np.arange(2.5, 7.01, 0.25)]
    slope_first = {k: first(v) for k, v in res["sweep"]["step_down_slope"].items()}
    res["step_lift_down_slope_m_s2"] = slope_first
    res["revb_summary"] = {"step_lift_design": first(res["sweep"]["step"]), "step_lift_cap_mass": first(res["sweep"]["step_cap_mass"]),
                           "step_lift_tall": first(res["sweep"]["step_tall"]), "quasi_static_lift": res["sweep"]["quasi_static_ramp"]["lift_decel"],
                           "stop_0.25_step_mm": res["runs"]["0.25_step"]["stop_mm"], "stop_0.25_ramped_mm": res["runs"]["0.25_ramped"]["stop_mm"],
                           "tail_min_N_0.25_step": res["runs"]["0.25_step"]["tail_min_N"]}
    step_lift = next((r["decel"] for r in res["sweep"]["step"] if r["tail_off_ms"] >= 30), None)
    res["tail_lift_decel_m_s2"] = {"quasi_static": res["sweep"]["quasi_static_ramp"]["lift_decel"], "step": step_lift}
    res["tail_lift_criterion"] = "tail wheel carries < 0.05 N for at least 30 ms"
    res["note"] = ("Pitch-over found by tilting gravity (equivalent to a steady deceleration in the robot frame), wheels held, "
                   "floor friction 1.5.  'step' applies the deceleration at once (unlimited jerk), as the spine rule is written.")
    # prove-sim (revision C): only the travelling poses brake, at the brake rate in force at that slope (slope mode)
    _btravel = lambda k: (not TRAVEL_POSES) or k.split("_")[0] in TRAVEL_POSES
    _bpose = lambda: "tall" if (not TRAVEL_POSES or "tall" in TRAVEL_POSES) else "standing design"
    sd = ST["stop_distance_mm"]
    r20, r35 = res["runs"]["0.20"], res["runs"]["0.35"]
    res["claims"] = [
        claim("Stop distance from 0.20 m/s incl. %g ms edge-to-brake (mm)" % SL["cliff"].get("worst_case_edge_to_brake_ms", 20), sd["forward_0.20"], r20["stop_mm"]),
        claim("Stop distance from 0.35 m/s incl. %g ms edge-to-brake (mm)" % SL["cliff"].get("worst_case_edge_to_brake_ms", 20), sd["forward_0.35"], r35["stop_mm"]),
        claim("Pitch-over (tail lift) deceleration, standing, quasi-static (m/s2)", lim, res["tail_lift_decel_m_s2"]["quasi_static"],
              reason="deceleration raised slowly; the spec's closed-form case"),
        claim("Pitch-over (tail lift) deceleration, standing, applied as a step (m/s2)", ST.get("pitch_over_step_m_s2", lim), res["tail_lift_decel_m_s2"]["step"],
              reason="unlimited jerk: the compliant hips and neck overshoot; 0.25 m/s2 sweep steps; revision B spec = worst step figure (tall)"),
        claim("Brake margin = pitch-over / 2.0 m/s2 (step), design mass, stand", ST["brake_margin"],
              (res["tail_lift_decel_m_s2"]["step"] or float("nan")) / ST["brake_decel_m_s2"],
              reason="revision B states the step (dynamic) margin; the quasi-static closed form is stability.brake_margin_quasi_static"),
        claim("Brake margin (step), worst of hard-cap mass and tall pose" if not TRAVEL_POSES or "tall" in TRAVEL_POSES else
              "Brake margin (step), worst of design and hard-cap mass, travelling poses (%s)" % ", ".join(TRAVEL_POSES), ST.get("brake_margin_min_rule", 2.0),
              min(x for x in (res["revb_summary"]["step_lift_cap_mass"], res["revb_summary"]["step_lift_design"],
                              res["revb_summary"]["step_lift_tall"] if (not TRAVEL_POSES or "tall" in TRAVEL_POSES) else None) if x) / ST["brake_decel_m_s2"],
              direction="sim>=spec", safety=True, reason="spec = rule minimum (2.0), level floor; tall pose step lift %s m/s2" % res["revb_summary"]["step_lift_tall"]),
        claim("Brake margin (step) facing down the 5 deg rated slope, worst of %s and hard-cap mass, at the brake rate in force there" % _bpose(), ST.get("brake_margin_min_rule", 2.0),
              min(v for k, v in slope_first.items() if k.endswith("_5") and v and _btravel(k)) / brake_for_slope(5.0), direction="sim>=spec", tol=0.0, safety=True,
              reason="spec = rule minimum (2.0); the spec states %.2f with no slope condition; tail lift at %s m/s2" % (
                  ST["brake_margin"], ", ".join("%s %s" % (k, v) for k, v in slope_first.items() if k.endswith("_5")))),
        claim("Brake margin (step) facing down the %g deg stop-and-sit slope, worst of %s and hard-cap mass, at the brake rate in force there" % (SL["slope"]["stop_and_sit_deg"], _bpose()), ST.get("brake_margin_min_rule", 2.0),
              min(v for k, v in slope_first.items() if k.endswith("_%g" % SL["slope"]["stop_and_sit_deg"]) and v and _btravel(k)) / brake_for_slope(SL["slope"]["stop_and_sit_deg"]),
              direction="sim>=spec", tol=0.0, safety=True,
              reason="spec = rule minimum (2.0); below the stop-and-sit slope the robot may still drive and brake; tail lift at %s m/s2" % (
                  ", ".join("%s %s" % (k, v) for k, v in slope_first.items() if k.endswith("_%g" % SL["slope"]["stop_and_sit_deg"])))),
        claim("Planned stop from 0.25 m/s with the brake rate ramped over %.1f s (mm)" % ramp, None, res["runs"]["0.25_ramped"]["stop_mm"], comparable=False,
              reason="emergency stops (cliff, tilt, stop button, brain lost) use the step; step stop %.1f mm" % res["runs"]["0.25_step"]["stop_mm"]),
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
        res["claims"].append(dict(claim="%s edge %d mm at %.2f and %.2f m/s" % (kind.capitalize(), h, SL["wheels"]["speed_m_s"], SL["wheels"]["speed_floor_confirmed_m_s"]), spec="rated" if rated else "not rated",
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
    # revision B: the low-friction case (0.5) in every pose, side and front/rear, contact-centre model
    low = []
    for pose in ("sit", "stand", "tall"):
        for direction in ("side", "rear", "front"):
            r = tilt_run(pose, direction, "centre", mu=0.5)
            low.append({k: v for k, v in r.items() if k != "history"})
    static = {p: static_side_tip(p) for p in ("sit", "stand", "tall")}
    spec_side = {"sit": ST["side_tip_sitting_deg"], "stand": ST["side_tip_standing_deg"], "tall": ST["side_tip_tall_deg"]}
    res = dict(rows=rows, static_side_tip_from_sim_geometry_deg=static, method="Gravity rotated at 3 deg/s; wheels braked; floor friction 1.5 so that nothing slides; "
               "lift-off = uphill supports carry < 0.05 N; tipped = body rotates 10 deg relative to the table")
    res["low_friction_rows"] = low
    fails = [x["lift_off_deg"] for x in low if x["lift_off_deg"] is not None] + [x["yaw_slip_deg"] for x in low if x["yaw_slip_deg"] is not None]
    first_low = min(fails) if fails else None
    allfirst = [x["lift_off_deg"] for x in rows + low if x["lift_off_deg"] is not None] + [x["yaw_slip_deg"] for x in rows + low if x["yaw_slip_deg"] is not None]
    res["revb_summary"] = {"first_failure_any_deg": min(allfirst) if allfirst else None, "first_failure_friction_0.5_deg": first_low,
                           "first_failure_side_stand_1.5_deg": [x for x in rows if x["pose"] == "stand" and x["direction"] == "side" and x["contact"] == "centre"][0]["lift_off_deg"]}
    SLP = SL.get("slope", {})
    res["claims"] = []
    if SLP:
        res["claims"].append(claim("Slope: first failure (slip, yaw or lift) on the tilt table, any pose and direction, friction 0.5 to 1.5 (deg)",
                                   SLP.get("stop_and_sit_deg"), min(allfirst), direction="sim>=spec",
                                   reason="spec = the IMU slope at which the spine stops and sits; failure is %.1fx that" % (min(allfirst) / SLP.get("stop_and_sit_deg", 1))))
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


def _cliff_params():
    """Revision B cliff and floor-confirmation parameters from the spec (with the revision A meaning as fallback)."""
    cl = SL["cliff"]
    fc = SL["wheels"].get("floor_confirmation", {})
    return dict(sample_ms=cl.get("sensor_sample_period_ms", 1.0), latency_ms=cl.get("sensor_latency_ms", 0.0),
                confirm=cl.get("confirm_readings", 10), reaction_ms=cl.get("reaction_ms", 20.0),
                depth_hz=fc.get("frame_rate_hz", 15.0), depth_latency_ms=fc.get("latency_ms", 0.0),
                depth_ahead_mm=fc.get("distance_ahead_of_wheel_contact_mm", 300.0), depth_tol_mm=fc.get("tolerance_mm", 10.0),
                depth_tol_frac=fc.get("tolerance_fraction", 0.03), depth_frames=fc.get("consecutive_frames", 1),
                v_cliff_only=SL["wheels"]["speed_m_s"], v_confirmed=SL["wheels"]["speed_floor_confirmed_m_s"],
                brake=SL["wheels"]["brake_m_s2"])


def _expected_floor_range(sim, site):
    """Range a downward ray from `site` would read on a flat floor at z = 0 (what the spine expects for the current
    pose; the spine has the pose from the hip angles and the IMU)."""
    sid = sim.m.site(site).id
    p = sim.d.site_xpos[sid]
    zdir = sim.d.site_xmat[sid].reshape(3, 3)[:, 2]
    if zdir[2] > -1e-3:
        return None, None
    t = -p[2] / zdir[2]
    hit = p + t * zdir
    return t, hit


def big_desk_xml(e0, n, drop=0.75):
    """A large desk top (4 m x 6 m) whose edge passes through e0 with outward normal n (unit, horizontal); the floor
    `drop` m below.  Used when the edge is placed relative to the robot (glancing approaches need a long desk)."""
    L, W = 2.0, 3.0
    c = np.array(e0) - L * np.array(n)
    a = math.atan2(n[1], n[0])
    q = [math.cos(a / 2), 0, 0, math.sin(a / 2)]
    return ('<geom name="desk" class="world" type="box" pos="%g %g -0.02" size="%g %g 0.02" quat="%g %g %g %g" material="desk"/>'
            '<geom name="ground" class="world" type="plane" pos="0 0 -%g" size="0 0 0.05" rgba="0.55 0.56 0.58 1"/>'
            % (c[0], c[1], L, W, *q, drop))


_EDGE_POINTS = {}
EDGE_WHEELS = ("tyre_left", "tyre_right", "tail_roller")


def _edge_points(pose, mass):
    """Plan positions (m) of the wheel centres and the cliff-sensor floor spots of the settled robot at the origin."""
    key = (pose, mass)
    if key not in _EDGE_POINTS:
        g = Sim(pose=pose, mass=mass)
        settle(g, pose, 0.4)
        pts = {w: g.d.geom_xpos[g.m.geom(w).id][:2].copy() for w in EDGE_WHEELS}
        for s in SPEC["sensors"]:
            if s["name"].startswith("cliff_"):
                sid = g.m.site(s["name"]).id
                p = g.d.site_xpos[sid]
                z = g.d.site_xmat[sid].reshape(3, 3)[:, 2]
                pts[s["name"]] = (p + (-p[2] / z[2]) * z)[:2].copy()
        _EDGE_POINTS[key] = pts
    return _EDGE_POINTS[key]


def _cliff_row(name):
    """Expected-floor row of a cliff sensor: the sensor entry's "row" field (revision C adds "side"), else bow or stern."""
    s = next(q for q in SPEC["sensors"] if q["name"] == name)
    return s.get("row", "bow" if "bow" in name else "stern")


def _cliff_expect(name, posekey):
    return SL["cliff"]["expected_floor_distance_mm"][_cliff_row(name)][posekey]


def _cone_reading(sim, n, beam_half_deg, e0, nrm):
    """Cliff sensor reading (mm) for a thin ray (beam_half_deg 0) or a cone: while any part of the spot is on the desk top
    (edge through e0, outward normal nrm) the sensor reads the desk; otherwise what the central ray sees."""
    rd = sim.d.sensor(n).data[0]
    ray = 1e9 if rd < 0 else rd * 1000
    if beam_half_deg <= 0:
        return ray
    sid = sim.m.site(n).id
    p = sim.d.site_xpos[sid]
    z = sim.d.site_xmat[sid].reshape(3, 3)[:, 2]
    t = -p[2] / z[2]
    hit = (p + t * z)[:2]
    r = t * math.tan(beam_half_deg * RAD)
    on_desk = _spot_on_desk(sim, hit, r)
    return min(t * 1000, ray) if on_desk else ray


def _spot_on_desk(sim, hit, r):
    """True when a floor spot of radius r (m) centred at plan point `hit` overlaps the top of the box geom "desk" (every
    edge of the desk counts, not only the one under test)."""
    gid = sim.m.geom("desk").id
    c = sim.d.geom_xpos[gid][:2]
    R = sim.d.geom_xmat[gid].reshape(3, 3)[:2, :2]
    hx, hy = sim.m.geom_size[gid][:2]
    q = R.T @ (np.asarray(hit) - c)
    dx, dy = max(abs(q[0]) - hx, 0.0), max(abs(q[1]) - hy, 0.0)
    return math.hypot(dx, dy) <= r


def cliff_run(v, pose="stand", angle=0.0, reverse=False, record=None, filter_ms=None, reaction_ms=None, mass="design", mu=None,
              phase_ms=0.0, depth_rule=False, rules=None, edge=0.40, start_mm=None, beam_half_deg=0.0, slope_deg=0.0, tmax=None,
              yaw_deg_s=0.0, slope_dir_deg=0.0, brake_m_s2=None):
    """Drive at a desk edge and stop by the spine's cliff rule (revision B: sampled sensors, `confirm` consecutive
    readings, reaction time, brake).  With depth_rule, the speed is v only while the depth sensor confirms flat floor
    `depth_ahead_mm` ahead of the wheel contact; on loss the spine brakes to the cliff-only cap.

    angle: angle between the direction of travel and the edge normal (0 = square-on, towards 90 = glancing).
    edge: distance of the edge from the robot origin along the travel direction (the original placement), unless
    start_mm is given: then the edge is placed so that the first point of the robot to reach it (a wheel centre or a
    cliff-sensor floor spot) starts start_mm from it along the edge normal, on a large desk (any angle up to 90).
    beam_half_deg: 0 = each cliff sensor is a single ray; > 0 = a cone of that half angle, and the sensor keeps reading
    the desk while any part of its floor spot is on the desk (the optimistic, worst-case reading of a partial edge).
    slope_deg: the desk slopes down towards the edge by this angle (gravity tilted along the edge normal).
    yaw_deg_s: drive an arc (this yaw rate together with the speed; positive = turning left); `angle` is then the heading
    at the start.  On a stop the yaw is braked at the brake rule at the tyre, as in spin_edge_run.
    Returns final margins (after the robot has stopped) and the closest approach during the whole run."""
    cl = SL["cliff"]
    P = dict(_cliff_params(), **(rules or {}))
    if filter_ms is not None:          # revision A style: continuous filter of filter_ms
        P.update(sample_ms=1.0, latency_ms=0.0, confirm=int(filter_ms))
    if reaction_ms is not None:
        P["reaction_ms"] = reaction_ms
    a = (angle + (180.0 if reverse else 0.0)) * RAD
    nrm = np.array([math.cos(a), math.sin(a)])
    if start_mm is None:
        e0 = np.array([-edge if reverse else edge, 0.0])
        world = desk_xml(-edge if reverse else edge, angle + (180.0 if reverse else 0.0))
    else:
        pts = _edge_points(pose, mass)
        dmax = max(float(p @ nrm) for p in pts.values())
        e0 = nrm * (dmax + start_mm / 1000.0)
        world = big_desk_xml(e0, nrm)
    grav = None
    if slope_deg:
        g = SPEC["torque_checks"]["gravity"]
        th = slope_deg * RAD
        # revision C: slope_dir_deg turns the downhill direction away from the edge normal (0 = down towards the edge,
        # 90 = across, 180 = up towards the edge)
        ps = slope_dir_deg * RAD
        dh = np.array([nrm[0] * math.cos(ps) - nrm[1] * math.sin(ps), nrm[0] * math.sin(ps) + nrm[1] * math.cos(ps)])
        grav = [g * math.sin(th) * dh[0], g * math.sin(th) * dh[1], -g * math.cos(th)]
    if brake_m_s2 is not None:         # revision C: a lower brake rate on slopes (rules)
        P["brake"] = brake_m_s2
    if tmax is None:
        tmax = 8.0 if start_mm is None else 2.5 + (start_mm + 60.0) / 1000.0 / max(1e-3, v * max(0.015, math.cos(angle * RAD)))
        if yaw_deg_s:
            tmax = min(tmax, 2.5 + 180.0 / abs(yaw_deg_s))     # an arc that turns away has half a turn to reach the edge
    sim = Sim(pose=pose, extra_world=world, floor=False, mass=mass, floor_friction=mu, gravity=grav)
    settle(sim, pose, 0.4)
    posekey = {"sit": "seated", "stand": "standing", "tall": "tall"}[pose]
    names = [s["name"] for s in SPEC["sensors"] if s["name"].startswith("cliff_")]
    expect = {n: _cliff_expect(n, posekey) for n in names}
    over = {n: 0 for n in names}
    rays = getattr(sim.b, "depth_rays", [])
    trig_t = brake_t = None
    trig_name = None
    sim.drive(-v if reverse else v, yaw_deg_s * RAD)
    t0 = sim.d.time
    fell = False
    pending = []                       # (time available, name, mm) sensor readings in flight
    next_sample = t0 + phase_ms / 1000.0
    next_frame = t0 + phase_ms / 1000.0
    depth_ok_frames = 0
    depth_log = []
    slowed_t = None
    peak_v = 0.0
    gid = {w: sim.m.geom(w).id for w in EDGE_WHEELS}
    marg = lambda w: float(((e0 - sim.d.geom_xpos[gid[w]][:2]) @ nrm) * 1000)
    closest = {w: marg(w) for w in EDGE_WHEELS}

    def reading(n):
        rd = sim.d.sensor(n).data[0]
        ray = 1e9 if rd < 0 else rd * 1000
        if beam_half_deg <= 0:
            return ray
        # cone: the nearest return wins.  While any part of the spot is on the desk top the sensor reads the desk; once the
        # whole spot is past the edge it reads what the central ray sees (the floor, or the desk's side face when the
        # beam is tilted back under the edge), so a cone never reads farther than the thin ray.
        sid = sim.m.site(n).id
        p = sim.d.site_xpos[sid]
        z = sim.d.site_xmat[sid].reshape(3, 3)[:, 2]
        t = -p[2] / z[2]
        hit = (p + t * z)[:2]
        r = t * math.tan(beam_half_deg * RAD)         # spot radius on the desk plane
        on_desk = _spot_on_desk(sim, hit, r)          # revision C: every desk edge, not only the one under test
        return min(t * 1000, ray) if on_desk else ray

    while sim.d.time - t0 < tmax:
        sim.step()
        now = sim.d.time
        peak_v = max(peak_v, abs(sim.fwd_speed()))
        if now >= next_sample:          # all four cliff sensors range together, readings arrive after the latency
            next_sample += P["sample_ms"] / 1000.0
            for n in names:
                pending.append((now + P["latency_ms"] / 1000.0, n, reading(n)))
        keep = []
        for (ta, n, mm) in pending:
            if ta <= now + 1e-12:
                over[n] = over[n] + 1 if mm > expect[n] + cl["drop_beyond_expected_mm"] else 0
                if trig_t is None and over[n] >= P["confirm"]:
                    trig_t, trig_name = now, n
            else:
                keep.append((ta, n, mm))
        pending = keep
        if depth_rule and rays and now >= next_frame and brake_t is None:
            next_frame += 1.0 / P["depth_hz"]
            # confirmed distance: farthest expected hit (ahead of the wheel contact) up to which every ray reads flat floor
            xw = sim.d.geom_xpos[sim.m.geom("tyre_left").id]
            fwd = sim.d.xmat[1].reshape(3, 3)[:, 0]
            fh = np.array([fwd[0], fwd[1], 0.0]) / max(1e-9, math.hypot(fwd[0], fwd[1]))
            items = []
            for r in rays:
                exp_r, hit = _expected_floor_range(sim, r["name"])
                if exp_r is None:
                    continue
                rd = sim.d.sensor(r["name"]).data[0]
                ok = rd > 0 and abs(rd - exp_r) * 1000 <= max(P["depth_tol_mm"], P["depth_tol_frac"] * exp_r * 1000)
                items.append((float((hit - xw) @ fh) * 1000, ok))
            items.sort()
            conf = 0.0
            for dist, ok in items:
                if not ok:
                    break
                conf = dist
            depth_ok_frames = depth_ok_frames + 1 if conf >= P["depth_ahead_mm"] else 0
            depth_log.append((now - t0, conf))
            allow = P["v_confirmed"] if depth_ok_frames >= P["depth_frames"] else P["v_cliff_only"]
            goal = min(v, allow)
            if goal < abs(sim.v_goal) - 1e-9 and slowed_t is None:
                slowed_t = now - t0
            # the slow-down to the cliff-only cap uses the brake rate (revision B rule); speed-up uses the planned rate
            sim.drive(-goal if reverse else goal, yaw_deg_s * RAD)
        if trig_t is not None and brake_t is None and now >= trig_t + P["reaction_ms"] / 1000:
            brake_t = now
            sim.brake = P["brake"]
            if yaw_deg_s:
                sim.yaw_accel = P["brake"] / (sim.track / 2)      # brake rule at the tyre
            sim.drive(0.0, 0.0)
        for w in EDGE_WHEELS:
            closest[w] = min(closest[w], marg(w))
        if record:
            record(sim)
        if sim.d.qpos[2] < -0.03:
            fell = True
            break
        if brake_t and abs(sim.fwd_speed()) < 0.001 and (not yaw_deg_s or abs(sim.d.qvel[5]) < 0.005) and now > brake_t + 0.3:
            break
    margins = {w: marg(w) for w in EDGE_WHEELS}
    return dict(speed=v, peak_speed=peak_v, pose=pose, edge_angle_deg=angle, reverse=reverse, mass=mass, floor_friction=mu,
                phase_ms=phase_ms, depth_rule=depth_rule, start_mm=start_mm, beam_half_deg=beam_half_deg, slope_deg=slope_deg,
                yaw_deg_s=yaw_deg_s, fell=fell, triggered=trig_t is not None, trigger_sensor=trig_name,
                slowed_by_depth_at_s=slowed_t, depth_confirmed_mm_log=depth_log[::3],
                axle_to_edge_mm=margins, min_axle_to_edge_mm=min(margins.values()),
                closest_during_mm=closest, min_during_mm=min(closest.values()),
                min_over_run_mm=(-999.0 if fell else min(min(closest.values()), min(margins.values()))), params=P,
                note="axle_to_edge: distance from each wheel centre to the desk edge along the edge normal, positive = over the desk, after "
                     "the robot has stopped; closest_during: the smallest value of the same distance at any time in the run (the wheel "
                     "overshoots and rolls back). A wheel tips over the edge when this goes below 0 (its contact point is under the centre). "
                     "min_over_run_mm is the figure compared with the rules; -999 means the robot fell")


def start_for(v, angle):
    """Start distance (mm, along the edge normal) for a placed edge: room to reach speed at the planned acceleration, plus 10 mm."""
    acc = SL["wheels"]["accel_m_s2"]
    return 10.0 + 1000.0 * v * v / (2 * acc) * math.cos(angle * RAD) + 5.0


def cliff_worst(v, pose, angle=0.0, reverse=False, depth_rule=False, masses=("design", "cap"), mus=(0.5, 0.7, 1.0),
                phases=(0.0, 3.3, 6.7), rules=None, **kw):
    """Worst case over mass (design, hard cap), floor friction (0.5, 0.7, 1.0) and the sampling phase of the sensors
    (the edge can be crossed just after a reading).  The figure is the closest any wheel centre came to the edge at any
    time in the run (min_over_run_mm), not only where it came to rest."""
    if "start_mm" not in kw:
        kw["edge"] = 1.2 if depth_rule else 0.40
    runs = [cliff_run(v, pose, angle, reverse, mass=m, mu=mu, phase_ms=ph, depth_rule=depth_rule, rules=rules, **kw)
            for m in masses for mu in mus for ph in phases]
    w = min(runs, key=lambda r: r["min_over_run_mm"])
    w["cases_tried"] = dict(masses=list(masses), floor_friction=list(mus), phases_ms=list(phases))
    w["all_margins_mm"] = [round(r["min_over_run_mm"], 1) for r in runs]
    w["all_final_mm"] = [round(r["min_axle_to_edge_mm"], 1) for r in runs]
    w["worst_final_mm"] = min(r["min_axle_to_edge_mm"] for r in runs)
    w["worst_mm"] = w["min_over_run_mm"]
    w["any_fell"] = any(r["fell"] for r in runs)
    w["all_triggered"] = all(r["triggered"] for r in runs)
    w["trigger_sensors"] = sorted(set(str(r["trigger_sensor"]) for r in runs))
    w.pop("depth_confirmed_mm_log", None)
    return w


def _mo(r):
    """The figure compared with the edge rules: closest approach of any wheel centre over the whole run (-999 = fell)."""
    return r["min_over_run_mm"]


def cliff(record=None):
    P = _cliff_params()
    min_margin = SL["cliff"].get("min_axle_to_edge_mm_worst_case")
    vrev = SL["wheels"]["reverse_m_s"]
    rows = []
    # revision A comparison: the 0.35 m/s cliff-only stop, nominal (design mass, tyre friction 0.7)
    for pose, v, ang, rev in (("stand", 0.20, 0, False), ("stand", 0.35, 0, False), ("tall", 0.35, 0, False), ("tall", 0.20, 0, False),
                              ("stand", 0.20, 45, False), ("stand", 0.20, 70, False), ("stand", vrev, 0, True),
                              ("stand", vrev, 30, True), ("tall", vrev, 0, True)):
        r = cliff_run(v, pose, ang, rev)
        r["case"] = "nominal: design mass, tyre friction 0.7, cliff sensors only"
        r.pop("depth_confirmed_mm_log", None)
        rows.append(r)
    # revision B worst case: heaviest allowed mass (hard cap), floor friction 0.5/0.7/1.0, worst sensor sampling phase.
    # The spec's basis (worst_case_basis) names forward square/45/70 and reversing square/30 without restricting the pose,
    # so every pose the robot drives in is tried (stand and tall; sitting, the front pads are on the floor and the robot does not
    # travel: in the model it does not move).  Glancing angles are in edge_sweep.
    worst = []
    for pose, v, ang, rev in (("stand", P["v_cliff_only"], 0, False), ("tall", P["v_cliff_only"], 0, False),
                              ("stand", P["v_cliff_only"], 45, False), ("stand", P["v_cliff_only"], 70, False),
                              ("tall", P["v_cliff_only"], 45, False), ("tall", P["v_cliff_only"], 70, False),
                              ("stand", vrev, 0, True), ("stand", vrev, 30, True), ("tall", vrev, 0, True), ("tall", vrev, 30, True)):
        r = cliff_worst(v, pose, ang, rev)
        r["case"] = "worst over design and hard-cap mass, floor friction 0.5/0.7/1.0 and sampling phase; cliff sensors only"
        worst.append(r)
        print("cliff worst %-5s %.2f m/s %2d deg %s: closest %.1f mm, at rest %.1f mm" % (pose, v, ang, "rev" if rev else "fwd", _mo(r), r["worst_final_mm"]), flush=True)
    # floor-confirmed cap with the depth-sensor rule (floor confirmed ahead), worst case; and the depth sensor failed 'confirmed'
    dep = []
    for pose in ("stand", "tall"):
        r = cliff_worst(P["v_confirmed"], pose, depth_rule=True)
        r["case"] = "worst, floor-confirmed cap commanded with the depth-sensor floor-confirmation rule (edge 1.2 m ahead)"
        dep.append(r)
    fails = []
    for pose in ("stand", "tall"):
        r = cliff_worst(P["v_confirmed"], pose)
        r["case"] = "worst, at the floor-confirmed cap with the depth sensor wrongly confirming floor (single fault): cliff sensors only"
        fails.append(r)
    fail = min(fails, key=_mo)
    old35 = cliff_worst(0.35, "stand")
    old35["case"] = "worst, 0.35 m/s (revision A floor-confirmed cap) with the depth sensor wrongly confirming floor: cliff sensors only"
    res = dict(rows=rows, worst=worst, depth_rule=dep, depth_fault=fail, depth_fault_by_pose=fails, depth_fault_at_0_35=old35, params=P,
               metric="min_over_run_mm: the closest any wheel centre came to the edge at any time in the run, worst over the cases tried "
                      "(the wheel overshoots and rolls back, so this is up to a few mm below the resting figure worst_final_mm)",
               logic="Revision B safety_limits.cliff: the four cliff sensors range together every %.0f ms (latency %.0f ms); %d consecutive "
                     "readings more than 20 mm beyond the pose's expected floor distance trigger; %.0f ms reaction; brake at %.1f m/s2. "
                     "Speed above %.2f m/s needs the depth sensor to confirm flat floor %.0f mm ahead of the wheel contact; on loss the "
                     "spine brakes to %.2f m/s. Depth sensor modelled as 8 x 4 rays (%.0f Hz frames)."
                     % (P["sample_ms"], P["latency_ms"], P["confirm"], P["reaction_ms"], P["brake"], P["v_cliff_only"], P["depth_ahead_mm"],
                        P["v_cliff_only"], P["depth_hz"]))
    CLs = SL["cliff"]
    rule_of = lambda r: (CLs["min_axle_to_edge_mm_reversing"] if r["reverse"] else
                         (CLs["min_axle_to_edge_mm_single_fault"] if (r["speed"] > P["v_cliff_only"] + 1e-9 and not r["depth_rule"]) else CLs["min_axle_to_edge_mm_worst_case"]))
    allr = [r for r in rows if r["speed"] <= P["v_cliff_only"] + 1e-9 or r["reverse"]] + worst + dep + fails
    nfell = sum(1 for r in allr if r["fell"] or _mo(r) <= 0)
    nbelow = sum(1 for r in allr if _mo(r) < rule_of(r))
    res["claims"] = [dict(claim="Edge stop at the revision B speed rules, the spec's basis cases in every pose, nominal and worst case: stays on the desk",
                          spec="stops on the desk", sim="stops on the desk in all %d cases" % len(allr) if nfell == 0 else "falls in %d of %d cases" % (nfell, len(allr)),
                          unit="", diff=None, verdict="agrees" if nfell == 0 else "disagrees", safety=True,
                          reason="%d of %d cases leave less than their rule; see results/cliff.json" % (nbelow, len(allr)))]
    st = ST.get("edge_stop_margin_mm", {})
    for r in rows:
        if not r["reverse"] and r["edge_angle_deg"] == 0 and r["pose"] == "stand":
            key = "%.2f" % r["speed"]
            if key == "0.35":
                res["claims"].append(claim("Wheel axle to desk edge, square-on stop from 0.35 m/s, cliff sensors only, nominal (mm)",
                                           round(ST["sensor_lead_mm"]["bow_ahead_of_wheel_contact"] - 1000 * (0.35 * 0.020 + 0.35 ** 2 / (2 * SL["wheels"]["brake_m_s2"])), 1), _mo(r),
                                           reason="revision A's figure (40 mm lead less the 37.6 mm stop); 0.35 m/s is no longer a permitted speed in revision B"))
            else:
                res["claims"].append(claim("Wheel axle to desk edge, square-on stop from 0.20 m/s, cliff sensors only, nominal, closest approach (mm)",
                                           st.get("cliff_only_0.20_nominal"), _mo(r), reason="at rest %.1f mm" % r["min_axle_to_edge_mm"]))
    fwd = [r for r in worst if not r["reverse"]]
    rv = [r for r in worst if r["reverse"]]
    wmin = min(fwd, key=_mo)
    res["claims"].append(claim("Edge margin, worst case forward at the cliff-only cap (stand and tall; design/cap mass, friction 0.5-1.0, worst phase, square/45/70 deg), closest approach (mm)",
                               CLs.get("min_axle_to_edge_mm_worst_case"), _mo(wmin), direction="sim>=spec", safety=True,
                               reason="spec = rule minimum; worst: %s %.2f m/s %d deg; at rest %.1f mm" % (wmin["pose"], wmin["speed"], wmin["edge_angle_deg"], wmin["worst_final_mm"])))
    for pose in ("stand", "tall"):
        rp = [r for r in rv if r["pose"] == pose]
        rmin = min(rp, key=_mo)
        res["claims"].append(scope(claim("Edge margin, worst case reversing at the reverse cap, %s pose, square and 30 deg, closest approach (mm)" % pose,
                                   CLs.get("min_axle_to_edge_mm_reversing"), _mo(rmin), direction="sim>=spec", safety=True,
                                   reason="spec = rule minimum (the spec states an 18 mm stern lead for every pose); worst: %d deg, trigger %s; at rest %.1f mm"
                                          % (rmin["edge_angle_deg"], rmin["trigger_sensor"], rmin["worst_final_mm"])), refused_by_rules(pose, True)))
    rmin = min(rv, key=_mo)
    dmin = min(dep, key=_mo)
    res["claims"].append(claim("Edge margin, worst case at the floor-confirmed cap with the depth-sensor rule, closest approach (mm)", CLs.get("min_axle_to_edge_mm_worst_case"),
                               _mo(dmin), direction="sim>=spec", safety=True, reason="spec = rule minimum; pose %s; depth sensor modelled as rays, figures assumed" % dmin["pose"]))
    res["claims"].append(claim("Edge margin at the floor-confirmed cap (%.2f m/s) if the depth sensor wrongly confirms floor (single fault), worst case, closest approach (mm)" % P["v_confirmed"],
                               CLs.get("min_axle_to_edge_mm_single_fault"), _mo(fail), direction="sim>=spec", safety=True,
                               reason="spec = rule minimum; cliff sensors alone; worst pose %s, at rest %.1f mm; at 0.35 m/s (revision A) the same case gives %.1f mm"
                                      % (fail["pose"], fail["worst_final_mm"], _mo(old35))))
    rv10 = cliff_worst(0.10, "stand", 0, True)
    res["summary_mm"] = {"cliff_only_0.20_nominal": _mo(rows[0]), "cliff_only_0.20_nominal_at_rest": rows[0]["min_axle_to_edge_mm"],
                         "cliff_only_worst": _mo(wmin), "cliff_only_worst_at_rest": wmin["worst_final_mm"],
                         "reversing_worst": _mo(rmin), "reversing_worst_at_rest": rmin["worst_final_mm"], "reversing_worst_pose": rmin["pose"],
                         "reversing_worst_by_pose": {p: _mo(min([r for r in rv if r["pose"] == p], key=_mo)) for p in ("stand", "tall")},
                         "reversing_worst_by_pose_at_rest": {p: min(r["worst_final_mm"] for r in rv if r["pose"] == p) for p in ("stand", "tall")},
                         "depth_rule_worst": _mo(dmin), "depth_fault_worst": _mo(fail), "depth_fault_worst_at_rest": fail["worst_final_mm"],
                         "depth_fault_at_0.35_worst": _mo(old35), "reversing_at_0.10_worst": _mo(rv10), "nominal_0.20_stand": _mo(rows[0])}
    jdump("cliff", res)
    f, ax = fig(1, 5.6, 8.0)
    a = ax[0]
    allrows = rows + worst + dep + fails + [old35]
    labs = ["%s%s %.2f %s%d%s" % ("W " if any(r is x for x in worst + dep + fails + [old35]) else "", r["pose"], r["speed"], "rev " if r["reverse"] else "",
                                   r["edge_angle_deg"], " depth" if r["depth_rule"] else (" depth fault" if (r in fails or r is old35) else (" (rev A)" if abs(r["speed"] - 0.35) < 1e-9 else ""))) for r in allrows]
    vals = [max(-20.0, _mo(r)) for r in allrows]
    cols = []
    for r in allrows:
        if r["fell"] or _mo(r) <= 0:
            cols.append(C["red"])
        elif r is old35 or abs(r["speed"] - 0.35) < 1e-9:
            cols.append(C["grey"])
        elif _mo(r) < rule_of(r):
            cols.append(C["orange"])
        else:
            cols.append(C["green"])
    a.barh(range(len(allrows)), vals, color=cols)
    a.axvline(0, color="k", lw=0.8)
    for x in (10, 15):
        a.axvline(x, color=C["grey"], ls="--", lw=0.8)
    a.set_yticks(range(len(allrows))); a.set_yticklabels(labs, fontsize=7); a.set_xlabel("closest wheel centre to the desk edge during the stop (mm)")
    save(f, "cliff", "Desk-edge stop, revision B (W = worst case; orange = under its rule, 15 mm forward or 10 mm reversing / single fault)")
    return res


# Quick mode (environment RISHA_SIM_QUICK=1): a few angles and one case per point, to exercise the sweep code in tests.
# run_all.sh always runs the full mode.
QUICK = os.environ.get("RISHA_SIM_QUICK", "") == "1"
# Approach angles: 0 to 87.5 deg in 2.5 deg steps, and 1.25 deg steps from 60 to 88.75 deg (the glancing region where the
# worst cases are).  Exactly 90 deg in a straight line never reaches the edge; arcs and turning on the spot (edge_turn)
# cover the parallel case.
SWEEP_ANGLES = (0.0, 45.0, 77.5, 87.5) if QUICK else tuple(sorted(set([float(a) for a in np.arange(0.0, 87.51, 2.5)] +
                                                                     [float(a) for a in np.arange(61.25, 88.76, 2.5)])))
SWEEP_POSES = ("stand", "tall")      # the robot travels only standing or tall (sitting, the pads are on the floor)
SWEEP_MUS = (0.5,) if QUICK else (0.3, 0.5, 0.8)
SWEEP_MASSES = ("cap",) if QUICK else ("design", "cap")
SWEEP_PHASES = (6.7,) if QUICK else (0.0, 3.3, 6.7)
SWEEP_DELAYS_MS = (45,) if QUICK else (45, 60)


def _delay_rules(delay_ms):
    """Cliff-rule parameters for an edge-to-brake time of delay_ms.  The model samples every sample_ms and needs `confirm`
    readings, then latency and reaction: 45 ms with the spec figures (a 10 ms sample just missed, a 10 ms confirming
    sample, 5 ms latency, 20 ms reaction).  A longer time is modelled as a longer reaction.
    Final-fix lane (final audit F1): the base is what the model itself does, not the spec's worst case, which now adds the
    loop jitter the spine's loop rule allows (55 ms); reading the spec figure here would shorten every simulated delay."""
    P = _cliff_params()
    base = P["sample_ms"] * P["confirm"] + P["latency_ms"] + P["reaction_ms"]
    return dict(reaction_ms=P["reaction_ms"] + (delay_ms - base))


def _sweep_cases():
    P = _cliff_params()
    CLs = SL["cliff"]
    return [("forward", P["v_cliff_only"], False, CLs["min_axle_to_edge_mm_worst_case"]),
            ("depth_fault", P["v_confirmed"], False, CLs["min_axle_to_edge_mm_single_fault"]),
            ("reverse", SL["wheels"]["reverse_m_s"], True, CLs["min_axle_to_edge_mm_reversing"])]


def _sweep_point(v, pose, ang, rev, **kw):
    """Worst case at one approach angle for each edge-to-brake time: over mass, tyre friction and sampling phase."""
    out = {}
    for dl in SWEEP_DELAYS_MS:
        w = cliff_worst(v, pose, float(ang), rev, masses=SWEEP_MASSES, mus=SWEEP_MUS, phases=SWEEP_PHASES, rules=_delay_rules(dl), **kw)
        out["%d" % dl] = dict(worst_mm=round(_mo(w), 1), worst_at_rest_mm=round(w["worst_final_mm"], 1), any_fell=w["any_fell"],
                              all_triggered=w["all_triggered"], trigger_sensors=w["trigger_sensors"], worst_mass=w["mass"],
                              worst_friction=w["floor_friction"], worst_phase_ms=w["phase_ms"], runs=len(w["all_margins_mm"]))
    return out


def _ranges(xs):
    """'0, 72.5-87.5' style list of angles (consecutive sweep angles joined)."""
    if not xs:
        return "no angle"
    allang = list(SWEEP_ANGLES)
    out, run = [], [xs[0]]
    for x in xs[1:]:
        if x in allang and run[-1] in allang and allang.index(x) == allang.index(run[-1]) + 1:
            run.append(x)
        else:
            out.append(run); run = [x]
    out.append(run)
    return ", ".join(("%g" % r[0]) if len(r) == 1 else ("%g-%g" % (r[0], r[-1])) for r in out) + " deg"


def _summ(pts, rule, key="45"):
    wp = min(pts, key=lambda q: q["by_delay"][key]["worst_mm"])
    return dict(angle_deg=wp["angle_deg"], **wp["by_delay"][key]), [q["angle_deg"] for q in pts if q["by_delay"][key]["worst_mm"] < rule]


def edge_sweep(record=None):
    """Every approach angle from square-on (0) to glancing (88.75 deg; 2.5 deg steps, 1.25 deg from 60 deg), forward at
    the cliff-only cap, forward at the floor-confirmed cap with the depth sensor wrongly confirming floor (single fault),
    and reversing, in the standing and tall poses; worst over design and hard-cap mass, tyre friction 0.3 / 0.5 / 0.8 and
    three sampling phases, separately for an edge-to-brake time of 45 ms (the even-loop sampling figure) and 60 ms (covers the
    spec's worst case, which adds the loop jitter the spine's loop rule allows).  The edge
    is placed on a large desk so that the first point of the robot to reach it starts a fixed distance away, whatever
    the angle.  The figure is the closest any wheel centre comes to the edge at any time in the run."""
    t0 = time.time()
    _P = _cliff_params()
    _db = _P["sample_ms"] * _P["confirm"] + _P["latency_ms"] + _P["reaction_ms"]   # even-loop sampling figure (text only, re-check G1)
    _wc = SL["cliff"].get("worst_case_edge_to_brake_ms", _db)                      # the spec's worst case (text only)
    out = {}
    for name, v, rev, rule in _sweep_cases():
        for pose in SWEEP_POSES:
            pts = []
            for ang in SWEEP_ANGLES:
                pts.append(dict(angle_deg=float(ang), by_delay=_sweep_point(v, pose, ang, rev, start_mm=start_for(v, float(ang)))))
            s = dict(case=name, speed_m_s=v, reverse=rev, pose=pose, rule_mm=rule, points=pts, any_fell=any(q["by_delay"][d]["any_fell"] for q in pts for d in q["by_delay"]))
            for dl in SWEEP_DELAYS_MS:
                s["worst_%dms" % dl], s["below_rule_deg_%dms" % dl] = _summ(pts, rule, "%d" % dl)
            s["worst"], s["below_rule_deg"] = s["worst_45ms"], s["below_rule_deg_45ms"]
            out["%s_%s" % (name, pose)] = s
            print("edge sweep %-11s %-5s: worst %.1f mm at %.2f deg (rule %g; %s); 60 ms: %s; under the rule at %s  [%.0f s]" % (
                name, pose, s["worst"]["worst_mm"], s["worst"]["angle_deg"], rule, "/".join(s["worst"]["trigger_sensors"]),
                ("%.1f mm at %.2f deg" % (s["worst_60ms"]["worst_mm"], s["worst_60ms"]["angle_deg"])) if "worst_60ms" in s else "-",
                s["below_rule_deg"], time.time() - t0), flush=True)
    res = dict(sweeps=out, angles_deg=list(SWEEP_ANGLES), poses=list(SWEEP_POSES), floor_friction=list(SWEEP_MUS), masses=list(SWEEP_MASSES),
               phases_ms=list(SWEEP_PHASES), edge_to_brake_ms=list(SWEEP_DELAYS_MS), quick=QUICK,
               runs=sum(q["by_delay"][d]["runs"] for s in out.values() for q in s["points"] for d in q["by_delay"]),
               method="cliff_worst with a placed edge (start_for: 15 mm plus the distance to reach speed, along the edge normal); worst over mass, "
                      "tyre friction and sampling phase at each angle, for each edge-to-brake time (%g ms = the %g ms even-loop sampling figure plus %g ms "
                      "of reaction; it covers the spec's %g ms worst case); " % (max(SWEEP_DELAYS_MS), _db, max(SWEEP_DELAYS_MS) - _db, _wc) +
                      "figure = closest approach of any wheel centre during the run, -999 = fell")
    claims = []
    for name, v, rev, rule in _sweep_cases():
        ws = {p: out["%s_%s" % (name, p)]["worst"] for p in SWEEP_POSES}
        label = {"forward": "forward at the %.2f m/s cliff-only cap" % v, "depth_fault": "forward at %.2f m/s with the depth sensor wrongly confirming floor (single fault)" % v,
                 "reverse": "reversing at the %.2f m/s cap" % v}[name]
        for p in SWEEP_POSES:
            s = out["%s_%s" % (name, p)]
            b = s["below_rule_deg"]
            claims.append(scope(claim("Edge margin, every approach angle, %s pose, %s, 45 ms edge-to-brake, closest approach (mm)" % (p, label), rule, ws[p]["worst_mm"],
                                direction="sim>=spec", safety=True,
                                reason="spec = rule minimum; worst at %.2f deg (%s; %s mass, tyre friction %s); under the rule at %s" % (
                                    ws[p]["angle_deg"], "fell" if ws[p]["any_fell"] else "trigger " + "/".join(ws[p]["trigger_sensors"]),
                                    ws[p]["worst_mass"], ws[p]["worst_friction"], ("%s (%d of %d angles)" % (_ranges(b), len(b), len(s["points"]))) if b else "no angle")),
                                refused_by_rules(p, rev)))
            if "worst_60ms" in s:
                w6 = s["worst_60ms"]
                claims.append(claim("Edge margin, every approach angle, %s pose, %s, if the edge-to-brake time is 60 ms, closest approach (mm)" % (p, label), rule, w6["worst_mm"],
                                    direction="sim>=spec",
                                    reason="covers the spec's %g ms worst-case edge-to-brake time (the %g ms rows are the even-loop sampling figure; "
                                           "the caps are re-derived if the bench measures more); worst at %.2f deg" % (_wc, _db, w6["angle_deg"])))
    res["claims"] = claims
    res["wall_s"] = round(time.time() - t0, 1)
    jdump("edge_sweep", res)
    f, ax = fig(3, 2.6, 8.0)
    for k, (name, v, rev, rule) in enumerate(_sweep_cases()):
        a = ax[k]
        for pose, col in zip(SWEEP_POSES, (C["blue"], C["purple"])):
            s = out["%s_%s" % (name, pose)]
            xs = [q["angle_deg"] for q in s["points"]]
            a.plot(xs, [max(-10.0, q["by_delay"]["45"]["worst_mm"]) for q in s["points"]], "o-", ms=2.5, color=col, label="%s, 45 ms" % pose)
            if "60" in s["points"][0]["by_delay"]:
                a.plot(xs, [max(-10.0, q["by_delay"]["60"]["worst_mm"]) for q in s["points"]], ":", lw=1, color=col, label="%s, 60 ms" % pose)
        a.axhline(rule, color=C["red"], ls="--", lw=1, label="rule %g mm" % rule)
        a.axhline(0, color="k", lw=0.6)
        a.set_ylabel("closest (mm)")
        a.set_title({"forward": "Forward, 0.20 m/s (cliff sensors)", "depth_fault": "Forward, 0.25 m/s, depth sensor fault",
                     "reverse": "Reversing, 0.05 m/s"}[name], fontsize=9, loc="left")
        a.legend(frameon=False, fontsize=6, ncol=5)
    ax[-1].set_xlabel("approach angle to the desk edge (deg; 0 = square-on, 90 = parallel)")
    save(f, "edge_sweep", "Desk-edge stop at every approach angle: closest wheel centre to the edge (worst over mass, friction 0.3-0.8, phase)")
    return res


TURN_ANGLES = (0.0, 45.0, 90.0) if QUICK else tuple(float(a) for a in np.arange(0.0, 90.01, 7.5))
SPIN_APPROACH = (45.0,) if QUICK else tuple(float(a) for a in np.arange(0.0, 90.01, 2.5))
TURN_PHASES = (0.0,) if QUICK else (0.0, 5.0)


def edge_turn(record=None):
    """Turning near a desk edge.  (1) Turning on the spot at the yaw cap beside an edge, for every angle at which the tail
    roller's path meets the edge (approach angle a: the edge is r sin(a) from the turn centre, r = tail radius; angles
    whose edge would start under a tyre or a cliff sensor are not a turn case and are skipped).  (2) Arcs: forward at the
    cliff-only cap and reversing at the reverse cap, each with the yaw cap turning left and right, starting at headings
    0 to 90 deg to the edge normal (7.5 deg steps).  Standing and tall; design and hard-cap mass; tyre friction 0.3 / 0.5
    / 0.8; two sampling phases; edge-to-brake 45 ms and 60 ms.  Figure = closest approach during the run."""
    t0 = time.time()
    cap = SL["wheels"]["yaw_rate_deg_s"]
    P = _cliff_params()
    rule_rev = SL["cliff"]["min_axle_to_edge_mm_reversing"]
    rule_fwd = SL["cliff"]["min_axle_to_edge_mm_worst_case"]
    spin = {}
    for pose in SWEEP_POSES:
        probe = Sim(pose=pose, mass="design")
        settle(probe, pose, 0.4)
        gp = lambda n: probe.d.geom_xpos[probe.m.geom(n).id][:2].copy()
        r_tail = float(np.linalg.norm(gp("tail_roller") - 0.5 * (gp("tyre_left") + gp("tyre_right"))))
        pts = []
        for a in SPIN_APPROACH:
            d_mm = 1000 * r_tail * math.sin(a * RAD)
            by = {}
            for dl in SWEEP_DELAYS_MS:
                runs = [q for m in SWEEP_MASSES for mu in SWEEP_MUS for ph in TURN_PHASES
                        for q in [spin_edge_run(cap, d_mm, 30.0, mass=m, mu=mu, phase_ms=ph, pose=pose, rules=_delay_rules(dl))] if q is not None]
                if not runs:
                    break
                wq = min(runs, key=lambda q: q["min_over_run_mm"])
                by["%d" % dl] = dict(worst_mm=round(wq["min_over_run_mm"], 1), worst_at_rest_mm=round(min(q["min_contact_to_edge_mm"] for q in runs), 1),
                                     any_fell=any(q["fell"] for q in runs), all_triggered=all(q["triggered"] for q in runs),
                                     trigger_sensors=sorted(set(str(q["trigger_sensor"]) for q in runs)), worst_mass=wq["mass"],
                                     worst_friction=wq["floor_friction"], runs=len(runs))
            if by:
                pts.append(dict(approach_deg=a, edge_from_turn_centre_mm=round(d_mm, 1), by_delay=by))
        s = dict(pose=pose, tail_radius_mm=round(1000 * r_tail, 1), yaw_deg_s=cap, rule_mm=rule_rev, points=pts)
        for dl in SWEEP_DELAYS_MS:
            wp = min(pts, key=lambda q: q["by_delay"]["%d" % dl]["worst_mm"])
            s["worst_%dms" % dl] = dict(approach_deg=wp["approach_deg"], edge_from_turn_centre_mm=wp["edge_from_turn_centre_mm"], **wp["by_delay"]["%d" % dl])
        s["worst"] = s["worst_45ms"]
        spin[pose] = s
        print("edge turn: spin %s at %g deg/s: worst %.1f mm at approach %.1f deg (%d approach angles valid)  [%.0f s]" % (
            pose, cap, s["worst"]["worst_mm"], s["worst"]["approach_deg"], len(pts), time.time() - t0), flush=True)
    arcs = {}
    for name, v, rev, rule in (("forward", P["v_cliff_only"], False, rule_fwd), ("reverse", SL["wheels"]["reverse_m_s"], True, rule_rev)):
        for pose in SWEEP_POSES:
            for sgn, side in ((1, "left"), (-1, "right")):
                pts = []
                for ang in TURN_ANGLES:
                    by = {}
                    for dl in SWEEP_DELAYS_MS:
                        w = cliff_worst(v, pose, ang, rev, masses=SWEEP_MASSES, mus=SWEEP_MUS, phases=TURN_PHASES, rules=_delay_rules(dl),
                                        start_mm=start_for(v, ang), yaw_deg_s=sgn * cap)
                        by["%d" % dl] = dict(worst_mm=round(_mo(w), 1), any_fell=w["any_fell"], all_triggered=w["all_triggered"], trigger_sensors=w["trigger_sensors"], worst_mass=w["mass"],
                                             worst_friction=w["floor_friction"], runs=len(w["all_margins_mm"]))
                    pts.append(dict(heading_deg=ang, by_delay=by))
                s = dict(case=name, speed_m_s=v, reverse=rev, pose=pose, turning=side, yaw_deg_s=sgn * cap, rule_mm=rule, points=pts)
                for dl in SWEEP_DELAYS_MS:
                    wp = min(pts, key=lambda q: q["by_delay"]["%d" % dl]["worst_mm"])
                    s["worst_%dms" % dl] = dict(heading_deg=wp["heading_deg"], **wp["by_delay"]["%d" % dl])
                s["worst"] = s["worst_45ms"]
                arcs["%s_%s_%s" % (name, pose, side)] = s
                print("edge turn: arc %-7s %-5s turning %-5s: worst %.1f mm at heading %.1f deg (rule %g)  [%.0f s]" % (
                    name, pose, side, s["worst"]["worst_mm"], s["worst"]["heading_deg"], rule, time.time() - t0), flush=True)
    res = dict(spin=spin, arcs=arcs, yaw_cap_deg_s=cap, floor_friction=list(SWEEP_MUS), masses=list(SWEEP_MASSES), phases_ms=list(TURN_PHASES),
               edge_to_brake_ms=list(SWEEP_DELAYS_MS), quick=QUICK,
               method="spin: spin_edge_run (tail crosses the edge after 30 deg of turn, at full yaw rate); arcs: cliff_run with a placed edge and the yaw cap "
                      "added to the speed cap; the yaw is braked at the brake rule at the tyre; figure = closest approach of any wheel centre during the run")
    claims = []
    for pose in SWEEP_POSES:
        s = spin[pose]
        claims.append(scope(claim("Turn on the spot at the %g deg/s yaw cap, %s pose, every approach angle of the tail to the edge, 45 ms, closest approach (mm)" % (cap, pose),
                            rule_rev, s["worst"]["worst_mm"], direction="sim>=spec", safety=True,
                            reason="spec = reversing rule (the tail-swing rule uses it); worst at approach %.1f deg (edge %.0f mm from the turn centre), trigger %s; "
                                   "at rest %.1f mm; %d approach angles" % (s["worst"]["approach_deg"], s["worst"]["edge_from_turn_centre_mm"],
                                                                            "/".join(s["worst"]["trigger_sensors"]), s["worst"]["worst_at_rest_mm"], len(s["points"]))), refused_by_rules(pose)))
    for name, rule in (("forward", rule_fwd), ("reverse", rule_rev)):
        for pose in SWEEP_POSES:
            ws = [arcs["%s_%s_%s" % (name, pose, side)] for side in ("left", "right")]
            wa = min(ws, key=lambda s: s["worst"]["worst_mm"])
            claims.append(scope(claim("Arc at the speed cap and the %g deg/s yaw cap, %s, %s pose, every start heading, 45 ms, closest approach (mm)" % (
                cap, "forward" if name == "forward" else "reversing", pose), rule, wa["worst"]["worst_mm"], direction="sim>=spec", safety=True,
                reason="spec = rule minimum; worst turning %s from heading %.1f deg, trigger %s" % (wa["turning"], wa["worst"]["heading_deg"], "/".join(wa["worst"]["trigger_sensors"]))),
                refused_by_rules(pose, name == "reverse")))
    res["claims"] = claims
    res["wall_s"] = round(time.time() - t0, 1)
    jdump("edge_turn", res)
    return res


def edge_cone(record=None):
    """Sensitivity of the edge margins to the cliff sensor's beam: a cone of half angle 7.5 or 12.5 deg (the spec gives
    no field of view), the sensor reading the desk while any part of its spot is on the desk.  Worst cases from cliff
    and edge_sweep."""
    P = _cliff_params()
    CLs = SL["cliff"]
    vrev = SL["wheels"]["reverse_m_s"]
    cases = [("forward_stand_square", P["v_cliff_only"], "stand", 0.0, False, CLs["min_axle_to_edge_mm_worst_case"]),
             ("forward_stand_70deg", P["v_cliff_only"], "stand", 70.0, False, CLs["min_axle_to_edge_mm_worst_case"]),
             ("depth_fault_stand_square", P["v_confirmed"], "stand", 0.0, False, CLs["min_axle_to_edge_mm_single_fault"]),
             ("forward_stand_85deg", P["v_cliff_only"], "stand", 85.0, False, CLs["min_axle_to_edge_mm_worst_case"]),
             ("reverse_stand_square", vrev, "stand", 0.0, True, CLs["min_axle_to_edge_mm_reversing"]),
             ("reverse_tall_square", vrev, "tall", 0.0, True, CLs["min_axle_to_edge_mm_reversing"]),
             ("reverse_stand_77.5deg", vrev, "stand", 77.5, True, CLs["min_axle_to_edge_mm_reversing"])]
    rows = {}
    for name, v, pose, ang, rev, rule in cases:
        rows[name] = dict(speed_m_s=v, pose=pose, angle_deg=ang, reverse=rev, rule_mm=rule, by_half_angle={})
        for half in (0.0, 7.5, 12.5):
            w = cliff_worst(v, pose, ang, rev, mus=(0.5, 1.0), start_mm=start_for(v, ang), beam_half_deg=half)
            rows[name]["by_half_angle"]["%g" % half] = dict(worst_mm=round(_mo(w), 1), any_fell=w["any_fell"])
        print("edge cone %-26s %s" % (name, {k: x["worst_mm"] for k, x in rows[name]["by_half_angle"].items()}), flush=True)
    res = dict(rows=rows, method="cliff_worst with a placed edge; each cliff sensor a cone of the given half angle, reading the desk while any part "
                                 "of its floor spot is on the desk (0 = a single ray, the model used everywhere else); 12 runs per point")
    res["claims"] = []
    # prove-sim (revision C): the safety row covers the cases the spec's rules allow; refused cases get their own information row
    allowed = {k: r for k, r in rows.items() if not refused_by_rules(r["pose"], r["reverse"])}
    refused = {k: r for k, r in rows.items() if k not in allowed}
    for half in ("7.5", "12.5"):
        if refused:
            wr = min(refused.items(), key=lambda kv: kv[1]["by_half_angle"][half]["worst_mm"] - kv[1]["rule_mm"])
            res["claims"].append(claim("Edge margins with a %s deg half-angle sensor cone, cases the spec's motion rules refuse (information only): worst margin less its rule (mm)" % half,
                                       0.0, round(wr[1]["by_half_angle"][half]["worst_mm"] - wr[1]["rule_mm"], 1), direction="sim>=spec",
                                       reason="worst case %s; refused: %s" % (wr[0], refused_by_rules(wr[1]["pose"], wr[1]["reverse"]))))
        bad = [(n, r["by_half_angle"][half]["worst_mm"], r["rule_mm"]) for n, r in allowed.items() if r["by_half_angle"][half]["worst_mm"] < r["rule_mm"]]
        worst_ratio = min(allowed.items(), key=lambda kv: kv[1]["by_half_angle"][half]["worst_mm"] - kv[1]["rule_mm"])
        res["claims"].append(claim("Edge margins with a %s deg half-angle sensor cone (%g deg full angle; any part of the spot on the desk reads desk): worst margin less its rule (mm)" % (half, 2 * float(half)),
                                   0.0, round(worst_ratio[1]["by_half_angle"][half]["worst_mm"] - worst_ratio[1]["rule_mm"], 1), direction="sim>=spec", safety=True,
                                   reason="spec gives no beam width (assumption); worst case %s; under its rule: %s" % (
                                       worst_ratio[0], ", ".join("%s %.1f (rule %g)" % b for b in bad) or "none")))
    jdump("edge_cone", res)
    return res


def edge_slope(record=None):
    """Desk-edge stop on a desk that slopes down towards the edge, at floor friction 0.3 (and 0.5/1.0 as a control), up to
    and beyond the 7 degree stop-and-sit slope.  Gravity tilted along the edge normal; square-on approach."""
    P = _cliff_params()
    CLs = SL["cliff"]
    vrev = SL["wheels"]["reverse_m_s"]
    cases = [("forward_stand", P["v_cliff_only"], "stand", False, CLs["min_axle_to_edge_mm_worst_case"]),
             ("depth_fault_stand", P["v_confirmed"], "stand", False, CLs["min_axle_to_edge_mm_single_fault"]),
             ("forward_tall", P["v_cliff_only"], "tall", False, CLs["min_axle_to_edge_mm_worst_case"]),
             ("depth_fault_tall", P["v_confirmed"], "tall", False, CLs["min_axle_to_edge_mm_single_fault"]),
             ("reverse_stand", vrev, "stand", True, CLs["min_axle_to_edge_mm_reversing"]),
             ("reverse_tall", vrev, "tall", True, CLs["min_axle_to_edge_mm_reversing"])]
    rule = SL["slope"]["stop_and_sit_deg"]
    slopes = (0.0, 3.0, 5.0, 7.0, 9.0)
    rows = {}
    for name, v, pose, rev, r_mm in cases:
        rows[name] = dict(speed_m_s=v, pose=pose, reverse=rev, rule_mm=r_mm, by_slope_mu03={}, control_7deg_mu05_10=None)
        for sd in slopes:
            w = cliff_worst(v, pose, 0.0, rev, mus=(0.3,), start_mm=start_for(v, 0.0), slope_deg=sd)
            rows[name]["by_slope_mu03"]["%g" % sd] = dict(worst_mm=round(_mo(w), 1), at_rest_mm=round(w["worst_final_mm"], 1), any_fell=w["any_fell"])
        w = cliff_worst(v, pose, 0.0, rev, mus=(0.5, 1.0), start_mm=start_for(v, 0.0), slope_deg=rule)
        rows[name]["control_7deg_mu05_10"] = dict(worst_mm=round(_mo(w), 1), any_fell=w["any_fell"])
        print("edge slope %-18s mu 0.3 %s; 7 deg at mu 0.5/1.0: %.1f" % (name, {k: x["worst_mm"] for k, x in rows[name]["by_slope_mu03"].items()},
                                                                          rows[name]["control_7deg_mu05_10"]["worst_mm"]), flush=True)
    res = dict(rows=rows, slopes_deg=list(slopes), stop_and_sit_deg=rule,
               method="cliff_worst with a placed edge, square-on, design and hard-cap mass, three sampling phases, floor friction 0.3; the desk slopes down "
                      "towards the edge (gravity tilted along the edge normal); figure = closest approach during the run, -999 = fell")
    res["claims"] = []
    # prove-sim (revision C): the safety row covers the cases the spec's rules allow; refused cases get their own information row
    allowed = {k: r for k, r in rows.items() if not refused_by_rules(r["pose"], r["reverse"])}
    refused = {k: r for k, r in rows.items() if k not in allowed}
    for lim, lab in ((5.0, "the 5 deg day-one rating"), (rule, "the %g deg stop-and-sit slope" % rule)):
        if refused:
            wr = min(((n, r["by_slope_mu03"]["%g" % lim]["worst_mm"] - r["rule_mm"], r) for n, r in refused.items()), key=lambda t: t[1])
            res["claims"].append(claim("Edge margins at floor friction 0.3 sloping down towards the edge at %s, cases the spec's motion rules refuse (information only): worst margin less its rule (mm)" % lab,
                                       0.0, round(wr[1], 1), direction="sim>=spec", reason="worst case %s; refused: %s" % (wr[0], refused_by_rules(wr[2]["pose"], wr[2]["reverse"]))))
        worst = min(((n, r["by_slope_mu03"]["%g" % lim]["worst_mm"] - r["rule_mm"], r) for n, r in allowed.items()), key=lambda t: t[1])
        bad = ["%s %.1f mm (rule %g)" % (n, r["by_slope_mu03"]["%g" % lim]["worst_mm"], r["rule_mm"]) for n, r in allowed.items()
               if r["by_slope_mu03"]["%g" % lim]["worst_mm"] < r["rule_mm"]]
        res["claims"].append(claim("Edge margins at floor friction 0.3 on a desk sloping down towards the edge at %s: worst margin less its rule (mm)" % lab,
                                   0.0, round(worst[1], 1), direction="sim>=spec", safety=True,
                                   reason="worst case %s; under the rule: %s" % (worst[0], ", ".join(bad) or "none")))
    jdump("edge_slope", res)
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


def _tap_effective_mass(sim, joint_act):
    """Effective mass at the bill tip (vertical) for a tap driven by one joint with the others held: I_jj / Jz^2,
    where I_jj is the joint-space inertia (subtree plus reflected rotor inertia) and Jz the tip's vertical speed per rad/s."""
    m, d = sim.m, sim.d
    mujoco.mj_forward(m, d)
    M = np.zeros((m.nv, m.nv))
    mujoco.mj_fullM(m, d, M)
    dof = m.jnt_dofadr[m.actuator_trnid[sim.aid[joint_act], 0]]
    jacp = np.zeros((3, m.nv))
    mujoco.mj_jacSite(m, d, jacp, None, m.site("bill_tip").id)
    jz = abs(jacp[2, dof])
    return float(M[dof, dof] / max(jz, 1e-6) ** 2), float(M[dof, dof]), float(jz)


def _set_tip_stiffness(sim, k_N_m, m_eff, zeta):
    """Contact spring of the bill tip from a physical stiffness estimate: MuJoCo's soft contact behaves as a spring-damper with
    natural frequency 1/(dmax * timeconst * dampratio) relative to the effective mass; choose timeconst so that this equals
    sqrt(k / m_eff)."""
    w = math.sqrt(k_N_m / m_eff)
    dmax = 0.95
    tc = 1.0 / (dmax * zeta * w)
    tc = max(tc, 2 * sim.dt)
    sim.m.geom_solref[sim.m.geom("bill").id] = [tc, zeta]
    return tc


def knock_spec_pose(sim, surface="floor"):
    """Revision B: the spec's expressive knock pose (N2, H2 as stated); N1 is found where the bill first touches the surface
    (geom `surface`)."""
    kp = SPEC["expressive_poses_deg"]["knock"]
    m, d = sim.m, sim.d
    q0 = d.qpos.copy()
    ja = {k: m.jnt_qposadr[m.actuator_trnid[sim.aid[k], 0]] for k in ("N1", "N2", "H2")}
    bill = m.geom("bill").id
    fl = m.geom(surface).id
    contact_n1 = None
    for n1 in np.arange(kp["N1"] - 20, kp["N1"] + 6, 0.1):
        d.qpos[:] = q0
        d.qpos[ja["N1"]], d.qpos[ja["N2"]], d.qpos[ja["H2"]] = n1 * RAD, kp["N2"] * RAD, kp["H2"] * RAD
        mujoco.mj_forward(m, d)
        if any({d.contact[k].geom1, d.contact[k].geom2} == {bill, fl} and d.contact[k].dist < 0 for k in range(d.ncon)):
            contact_n1 = n1
            break
    tip = d.site_xpos[m.site("bill_tip").id].copy()
    n1o = d.xanchor[m.actuator_trnid[sim.aid["N1"], 0]].copy()
    d.qpos[:] = q0
    mujoco.mj_forward(m, d)
    return contact_n1, kp["N2"], kp["H2"], tip, float(tip[0] - n1o[0])


def knock_tap(approach_deg_s, n1_cap, k_tip, zeta, lift_mm=10.0, press_deg=3.0, record=None, hold_s=0.6, surface_mm=0.0, move_scale=1.0,
              cap_whole_descent=False, press_from_contact=False):
    """Revision B knock: the neck moves at the normal caps (move_scale 1.0; the spec profile says 'normal caps') to the knock pose
    with N1 lifting the tip `lift_mm` above the ESTIMATED surface, then comes down at `approach_deg_s` (the final approach) to
    `press_deg` past the estimated contact with N1 capped at `n1_cap`, holds, lifts.  surface_mm: the real surface is this much
    higher than estimated (an 80 x 80 mm plate under the bill; the spec allows the depth sensor 10 mm); negative = lower
    (the robot sits on a desk whose edge is 40 mm behind the bill tip, the floor beyond it -surface_mm lower).  The tip contact model is
    set before the move, and the contact force is recorded in every phase (move, approach and press, lift).
    cap_whole_descent: N1 capped at n1_cap from the start of the move until the tip is lifted clear (also through the lift).  press_from_contact: the press target is set from the real
    first contact (a spine that detects contact), not from the estimate."""
    sim0 = Sim(pose="sit")
    sim0.run(0.3)
    n1c, n2, h2, tip, lever = knock_spec_pose(sim0)
    if n1c is None:
        raise RuntimeError("spec knock pose does not reach the surface")
    plate = ""
    if surface_mm > 0:
        plate = ('<geom name="plate" class="world" type="box" pos="%g %g %g" size="0.04 0.04 %g" material="desk"/>'
                 % (tip[0], tip[1], surface_mm / 2000.0, surface_mm / 2000.0))
        sim = Sim(pose="sit", extra_world=plate)
    elif surface_mm < 0:
        sim = Sim(pose="sit", extra_world=big_desk_xml([tip[0] - 0.04, 0.0], [1.0, 0.0], drop=-surface_mm / 1000.0), floor=False)
    else:
        sim = Sim(pose="sit")
    sim.run(0.3)
    n1_real = knock_spec_pose(sim, "plate")[0] if surface_mm > 0 else (knock_spec_pose(sim, "ground")[0] if surface_mm < 0 else n1c)
    lift_deg = math.degrees(lift_mm / 1000.0 / lever)
    # effective mass at the tip for an N1 tap (others held), evaluated at the contact pose; tip contact model set before the move
    d0, v0 = sim.d.qpos.copy(), sim.d.qvel.copy()
    sim.d.qpos[sim.m.jnt_qposadr[sim.m.actuator_trnid[sim.aid["N1"], 0]]] = n1c * RAD
    m_eff, I_n1, jz = _tap_effective_mass(sim, "N1")
    sim.d.qpos[:] = d0; sim.d.qvel[:] = v0
    mujoco.mj_forward(sim.m, sim.d)
    tc = _set_tip_stiffness(sim, k_tip, m_eff, zeta) if k_tip else None
    normal_cap = sim.force_limit("N1")
    if cap_whole_descent:
        sim.set_force_limit("N1", n1_cap)
    Fm, F, Fl = [], [], []
    def rec_move(s):
        Fm.append(np.linalg.norm(s.contact_force("bill")))
        if record:
            record(s)
    sim.set_target("N2", n2 * RAD, move_scale); sim.set_target("H2", h2 * RAD, move_scale); sim.set_target("N1", (n1c - lift_deg) * RAD, move_scale)
    sim.run(2.0, cb=rec_move)
    sim.set_force_limit("N1", n1_cap)
    vmax = sim.m.actuator_ctrlrange[sim.aid["N1"], 1]
    press_to = (n1_real if (press_from_contact and n1_real is not None) else n1c) + press_deg
    sim.set_target("N1", press_to * RAD, min(1.0, approach_deg_s * RAD / vmax))
    for _ in range(int((lift_deg / approach_deg_s + hold_s) / sim.dt)):
        sim.step()
        F.append(np.linalg.norm(sim.contact_force("bill")))
        if record:
            record(sim)
    if not cap_whole_descent:      # as written: the normal cap returns with the lift command (the setpoint is still past contact)
        sim.set_force_limit("N1", sim.b.act_models["Feetech STS3215 12 V"]["stall_torque_Nm"] * SPEC["safety_limits"]["torque"]["neck_STS3215_fraction_of_stall"])
    sim.set_target("N1", (n1c - lift_deg) * RAD, move_scale)
    sim.run(0.5, cb=lambda s: (Fl.append(np.linalg.norm(s.contact_force("bill"))), record(s) if record else None))
    F, Fm, Fl = np.array(F), np.array(Fm), np.array(Fl)
    return dict(pose_deg=dict(N1_contact=n1c, N1_contact_real=n1_real, N2=n2, H2=h2), tip_mm=(tip * 1000).tolist(), lever_mm=lever * 1000, lift_deg=lift_deg,
                approach_deg_s=approach_deg_s, tip_speed_at_contact_m_s=approach_deg_s * RAD * jz, n1_cap_Nm=n1_cap, normal_n1_cap_Nm=normal_cap,
                tip_stiffness_N_m=k_tip, dampratio=zeta, effective_mass_kg=m_eff, n1_joint_inertia_kgm2=I_n1, contact_timeconst_s=tc,
                surface_mm=surface_mm, move_scale=move_scale, cap_whole_descent=cap_whole_descent, press_from_contact=press_from_contact,
                peak_move_N=float(Fm.max()), peak_press_N=float(F.max()), peak_lift_N=float(Fl.max()) if len(Fl) else 0.0,
                peak_N=float(max(Fm.max(), F.max(), Fl.max() if len(Fl) else 0.0)), steady_N=float(F[-int(0.2 / sim.dt):].mean()))


def knock_tap_n1(spd, cap, k_tip, zeta):
    """Revision A knock (comparison): N1 drives the bill onto the surface at a fraction `spd` of its speed cap from 15 deg above."""
    sim = Sim(pose="sit")
    sim.run(0.3)
    best = knock_pose(sim)
    err, n1, n2, h2, p = best
    sim.set_target("N2", n2, 0.5); sim.set_target("H2", h2, 0.5); sim.set_target("N1", n1 - 15 * RAD, 0.5)
    sim.run(2.0)
    if cap is not None:
        sim.set_force_limit("N1", cap)
    d0 = sim.d.qpos.copy()
    sim.d.qpos[sim.m.jnt_qposadr[sim.m.actuator_trnid[sim.aid["N1"], 0]]] = n1
    m_eff, _, _ = _tap_effective_mass(sim, "N1")
    sim.d.qpos[:] = d0
    mujoco.mj_forward(sim.m, sim.d)
    tc = _set_tip_stiffness(sim, k_tip, m_eff, zeta) if k_tip else None
    sim.set_target("N1", n1 + 8 * RAD, spd)
    F = []
    for _ in range(int(0.8 / sim.dt)):
        sim.step()
        F.append(np.linalg.norm(sim.contact_force("bill")))
    F = np.array(F)
    return dict(pose_deg=dict(N1=n1 / RAD, N2=n2 / RAD, H2=h2 / RAD), N1_speed_deg_s=float(sim.m.actuator_ctrlrange[sim.aid["N1"], 1] * spd / RAD),
                N1_force_limit_Nm=float(sim.force_limit("N1")), effective_mass_kg=m_eff, tip_stiffness_N_m=k_tip, contact_timeconst_s=tc,
                peak_N=float(F.max()), steady_N=float(F[-200:].mean()))


PROPOSED_KNOCK_N1_CAP_NM = 0.40     # evidence for the spec-change proposal D5 (review/body/SPEC_CHANGES_PROPOSED.md)


def knock(record=None, caps=None):
    spec_f = [c for c in SPEC["contact_forces_N"] if c["where"].startswith("Bill tip")][0]
    kn = SPEC["safety_limits"].get("knock", {})
    A = S.G.ASSUMED
    res = dict(spec=spec_f, rule=kn)
    # revision A comparison: N1 tap at the full speed cap from 15 deg above, 0.48 N-m cap
    res["revA_n1_tap_full_speed_model_contact"] = knock_tap_n1(1.0, 0.48, None, 1.0)
    res["revA_n1_tap_full_speed_TPU_stiffness"] = knock_tap_n1(1.0, 0.48, A["tip_stiffness_tpu95a_N_m"], A["tip_dampratio"])
    claims = [claim("Knock, revision A method (N1 at 150 deg/s, 0.48 N-m cap, model contact 10 ms): impact peak (N)", spec_f["force_N"],
                    res["revA_n1_tap_full_speed_model_contact"]["peak_N"], direction="sim<=spec",
                    reason="not permitted in revision B; with the TPU 95A stiffness estimate the same tap peaks at %.0f N"
                           % res["revA_n1_tap_full_speed_TPU_stiffness"]["peak_N"])]
    if kn:
        k_soft, zeta = A["tip_stiffness_soft_cap_N_m"], A["tip_dampratio"]
        rows = {}
        a = dict(n1_cap=kn["n1_cap_Nm"], lift_mm=kn["final_approach_mm"], press_deg=kn["press_past_contact_deg"])
        # prove-sim: the revision C profile caps N1 for the whole descent from the approach point and presses from the measured
        # contact (safety_limits.knock.profile); model what the spec says rather than the revision B reading of it
        revc_knock = "measured contact" in kn.get("profile", "")
        if revc_knock:
            a.update(cap_whole_descent=True, press_from_contact=True)
        KL = "rev C profile" if revc_knock else "rev B"
        rows["rule"] = knock_tap(kn["final_approach_n1_deg_s"], k_tip=k_soft, zeta=zeta, record=record, **a)
        rows["rule_tip_3x_stiffer"] = knock_tap(kn["final_approach_n1_deg_s"], k_tip=3 * k_soft, zeta=zeta, **a)
        rows["rule_light_damping"] = knock_tap(kn["final_approach_n1_deg_s"], k_tip=k_soft, zeta=0.15, **a)
        rows["rule_hard_cap_mass_not_applicable"] = None
        rows["rule_without_soft_cap_TPU"] = knock_tap(kn["final_approach_n1_deg_s"], k_tip=A["tip_stiffness_tpu95a_N_m"], zeta=zeta, **a)
        rows["fault_full_n1_speed"] = knock_tap(SL["joint_speed_deg_s"]["N1"], k_tip=k_soft, zeta=zeta, **a)
        rows.pop("rule_hard_cap_mass_not_applicable")
        # the surface higher than the estimate (the spec's surface rule allows 10 mm): profile as written, normal caps for the move
        surf = {}
        for h in (-10.0, 0.0, 2.5, 5.0, 8.0, 10.0, 12.0):
            surf["%g" % h] = knock_tap(kn["final_approach_n1_deg_s"], k_tip=k_soft, zeta=zeta, surface_mm=h, **a)
        surf["10_half_speed_move"] = knock_tap(kn["final_approach_n1_deg_s"], k_tip=k_soft, zeta=zeta, surface_mm=10.0, move_scale=0.5, **a)
        rows["surface_error"] = surf
        if revc_knock:     # sensitivity: if the firmware capped N1 only for the press (the revision B reading), surface 10 mm high
            rows["revc_if_cap_only_at_press_10"] = knock_tap(kn["final_approach_n1_deg_s"], k_tip=k_soft, zeta=zeta, surface_mm=10.0, n1_cap=kn["n1_cap_Nm"],
                                                             lift_mm=kn["final_approach_mm"], press_deg=kn["press_past_contact_deg"])
        # evidence for the proposed profile: slow approach from 25 mm above the estimate, N1 capped for the whole descent, press set
        # from the measured first contact
        prop = {}
        for h in (-10.0, 0.0, 2.5, 5.0, 10.0, 12.0):
            prop["%g" % h] = knock_tap(kn["final_approach_n1_deg_s"], k_tip=k_soft, zeta=zeta, surface_mm=h, n1_cap=PROPOSED_KNOCK_N1_CAP_NM, lift_mm=25.0,
                                       press_deg=kn["press_past_contact_deg"], cap_whole_descent=True, press_from_contact=True)
            prop["%g_cap_%.2f" % (h, kn["n1_cap_Nm"])] = knock_tap(kn["final_approach_n1_deg_s"], k_tip=k_soft, zeta=zeta, surface_mm=h, n1_cap=kn["n1_cap_Nm"],
                                       lift_mm=25.0, press_deg=kn["press_past_contact_deg"], cap_whole_descent=True, press_from_contact=True)
        rows["proposed_profile"] = prop
        for k, x in list(surf.items()) + [("proposed_" + k, x) for k, x in prop.items()]:
            print("knock %-22s surface +%4.1f mm: move %.1f N, approach/press %.1f N, held %.2f N" % (k, x["surface_mm"], x["peak_move_N"], x["peak_press_N"], x["steady_N"]), flush=True)
        res["rows"] = rows
        r = rows["rule"]
        worst = max(rows["rule_tip_3x_stiffer"]["peak_N"], rows["rule_light_damping"]["peak_N"])
        claims += [
            claim("Knock (%s): held force at the bill tip (N)" % KL, kn["held_force_max_N"], r["steady_N"], direction="sim<=spec", safety=True,
                  reason="spec = held-force limit; N1 capped at %.2f N-m, %.1f deg past contact" % (kn["n1_cap_Nm"], kn["press_past_contact_deg"])),
            claim("Knock (%s): impact peak at the final-approach speed, soft cap (N)" % KL, kn["impact_force_max_N"], r["peak_N"], direction="sim<=spec", safety=True,
                  reason="spec = impact limit; tip stiffness %.0f N/m and damping ratio %.2f are estimates; effective mass at the tip %.2f kg "
                         "(reflected rotor inertia 0.028 kg m2, unverified)" % (k_soft, zeta, r["effective_mass_kg"])),
            claim("Knock (%s): impact peak, worst of tip 3x stiffer and light damping (N)" % KL, kn["impact_force_max_N"], worst, direction="sim<=spec", safety=True,
                  reason="sensitivity to the two contact estimates"),
            claim("Knock (%s): bill tip speed at contact (m/s)" % KL, kn["tip_speed_max_m_s"], r["tip_speed_at_contact_m_s"], direction="sim<=spec", safety=True),
            claim("Knock without the soft cap (TPU 95A tip, rev B approach) (N)", None, rows["rule_without_soft_cap_TPU"]["peak_N"], comparable=False,
                  reason="why the soft cap is required"),
            claim("Knock fault case: final approach at the 150 deg/s N1 cap, soft cap (N)", None, rows["fault_full_n1_speed"]["peak_N"], comparable=False,
                  reason="if the gesture speed cap were not applied; the spine enforces it"),
        ]
        tol_mm = 10.0      # safety_limits.knock.surface_rule: "within 10 mm of the knock pose's reach"
        inband = {k: x for k, x in surf.items() if not k.endswith("half_speed_move") and abs(x["surface_mm"]) <= tol_mm + 1e-9}
        sw_held = max(inband.values(), key=lambda x: x["steady_N"])
        byerr = ", ".join("%+g mm %.1f N" % (x["surface_mm"], x["peak_N"]) for k, x in surf.items() if not k.endswith("half_speed_move"))
        propin = {k: x for k, x in prop.items() if "_cap_" not in k and abs(x["surface_mm"]) <= tol_mm + 1e-9}
        claims += [
            claim("Knock (%s as written): impact peak in any phase" % KL + " with the surface 10 mm lower to 10 mm higher than estimated (N)", kn["impact_force_max_N"],
                  max(x["peak_N"] for x in inband.values()), direction="sim<=spec", safety=True,
                  reason="spec surface rule allows 10 mm; a higher surface is met during the move at the normal caps, before the %.2f N-m cap applies; "
                         "by surface error %s" % (kn["n1_cap_Nm"], byerr)),
            claim("Knock (%s as written): held force with the surface" % KL + " 10 mm lower to 10 mm higher than estimated (N)", kn["held_force_max_N"],
                  sw_held["steady_N"], direction="sim<=spec", safety=True,
                  reason="the press target is set from the estimated contact, so a higher surface is pressed further; worst at %+g mm" % sw_held["surface_mm"]),
            claim("Knock (%s as written): impact peak with the surface 12 mm" % KL + " higher, beyond the 10 mm surface rule (N)", kn["impact_force_max_N"],
                  surf["12"]["peak_N"], direction="sim<=spec",
                  reason="outside the spec's surface tolerance (sensitivity); held %.2f N" % surf["12"]["steady_N"]),
            claim("Knock, proposed profile (slow approach from 25 mm, N1 capped at %.2f N-m for the whole descent and lift, press from measured contact), "
                  "surface 10 mm lower to 10 mm higher: worst impact (N)" % PROPOSED_KNOCK_N1_CAP_NM, None,
                  max(x["peak_N"] for x in propin.values()), comparable=False,
                  reason="evidence for the spec-change proposal (review/body/SPEC_CHANGES_PROPOSED.md, D5); worst held %.2f N; +12 mm: %.1f N impact, %.2f N held; "
                         "with the %.2f N-m cap kept, worst held %.2f N"
                         % (max(x["steady_N"] for x in propin.values()), prop["12"]["peak_N"], prop["12"]["steady_N"], kn["n1_cap_Nm"],
                            max(x["steady_N"] for k, x in prop.items() if "_cap_" in k))),
        ]
    if kn and "revc_if_cap_only_at_press_10" in res.get("rows", {}):
        x = res["rows"]["revc_if_cap_only_at_press_10"]
        claims.append(claim("Knock sensitivity: revision C profile but N1 capped only for the press, surface 10 mm high: impact (N)", None, x["peak_N"], comparable=False,
                            reason="why the firmware must apply the 0.40 N-m cap from the 25 mm approach point on; held %.2f N" % x["steady_N"]))
    res["claims"] = claims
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


# =====================================================================================
# Revision B, after audit (MF1): turning on the spot with the tail swinging over a desk edge
def spin_edge_run(yaw_deg_s, d_mm=100.0, theta_deg=45.0, mass="design", mu=None, phase_ms=0.0, pose="stand", record=None, rules=None,
                  beam_half_deg=0.0, slope_deg=0.0, brake_m_s2=None, slope_dir_deg=0.0):
    """Turn on the spot (positive yaw) beside a straight desk edge d_mm from the turn centre (the midpoint of the
    tyres), oriented so that the tail-wheel contact would cross it after theta_deg of rotation.  The spine stops by
    the cliff rule (sampled sensors, confirming readings, reaction) and then brakes every wheel at the brake rate
    (2.0 m/s2 at the tyre, so the yaw decelerates at brake / (track / 2)).  Returns the margin of each wheel contact
    to the edge (positive = over the desk) after the stop, and the closest approach during the run (min_over_run_mm).
    rules: cliff-rule parameters to override (e.g. a longer reaction)."""
    cl = SL["cliff"]
    P = dict(_cliff_params(), **(rules or {}))
    if brake_m_s2 is not None:         # revision C: the slope-mode brake rate
        P["brake"] = brake_m_s2
    probe = Sim(pose=pose, mass=mass)
    settle(probe, pose, 0.4)
    gp = lambda sm, n: sm.d.geom_xpos[sm.m.geom(n).id][:2].copy()
    c = 0.5 * (gp(probe, "tyre_left") + gp(probe, "tyre_right"))
    t0p = gp(probe, "tail_roller")
    rv = t0p - c
    r = float(np.linalg.norm(rv))
    D = d_mm / 1000.0
    if D >= r:
        return None
    psi0 = math.atan2(rv[1], rv[0])
    phi = psi0 + theta_deg * RAD + math.acos(D / r)
    n = np.array([math.cos(phi), math.sin(phi)])
    pstar = c + D * n
    # every contact must start on the desk
    for gname in ("tyre_left", "tyre_right", "tail_roller"):
        if float((gp(probe, gname) - pstar) @ n) > -5e-3:
            return None
    for q in SPEC["sensors"]:          # and every cliff sensor must start over the desk (else it is a drive-off case, not a turn)
        if q["name"].startswith("cliff_"):
            sid = int(probe.m.sensor(q["name"]).objid[0])
            if float((probe.d.site_xpos[sid][:2] - pstar) @ n) > -5e-3:
                return None
    L = 1.5
    cen = pstar - n * L
    ang = math.atan2(n[1], n[0])
    world = ('<geom name="desk" class="world" type="box" pos="%g %g -0.02" size="%g %g 0.02" quat="%g 0 0 %g" material="desk"/>'
             '<geom name="ground" class="world" type="plane" pos="0 0 -0.75" size="0 0 0.05" rgba="0.55 0.56 0.58 1"/>'
             % (cen[0], cen[1], L, L, math.cos(ang / 2), math.sin(ang / 2)))
    grav = None
    if slope_deg:                      # revision C: the desk slopes down at slope_dir_deg from the edge normal (0 = towards the edge)
        g_ = SPEC["torque_checks"]["gravity"]
        ps = slope_dir_deg * RAD
        dh = np.array([n[0] * math.cos(ps) - n[1] * math.sin(ps), n[0] * math.sin(ps) + n[1] * math.cos(ps)])
        grav = [g_ * math.sin(slope_deg * RAD) * dh[0], g_ * math.sin(slope_deg * RAD) * dh[1], -g_ * math.cos(slope_deg * RAD)]
    sim = Sim(pose=pose, extra_world=world, floor=False, mass=mass, floor_friction=mu, gravity=grav)
    settle(sim, pose, 0.4)
    posekey = {"sit": "seated", "stand": "standing", "tall": "tall"}[pose]
    names = [q["name"] for q in SPEC["sensors"] if q["name"].startswith("cliff_")]
    expect = {nm: _cliff_expect(nm, posekey) for nm in names}
    over = {nm: 0 for nm in names}
    pending, trig_t, trig_name, brake_t, fell = [], None, None, None, False
    t0 = sim.d.time
    next_sample = t0 + phase_ms / 1000.0
    sim.drive(0.0, yaw_deg_s * RAD)
    peak_w, tail_v_at_trigger = 0.0, None
    gids = {g_: sim.m.geom(g_).id for g_ in ("tyre_left", "tyre_right", "tail_roller")}
    closest = {g_: float((pstar - sim.d.geom_xpos[i][:2]) @ n) * 1000 for g_, i in gids.items()}
    while sim.d.time - t0 < 6.0:
        sim.step()
        now = sim.d.time
        peak_w = max(peak_w, abs(sim.d.qvel[5]))
        if now >= next_sample:
            next_sample += P["sample_ms"] / 1000.0
            for nm in names:
                pending.append((now + P["latency_ms"] / 1000.0, nm, _cone_reading(sim, nm, beam_half_deg, pstar, n)))
        keep = []
        for (ta, nm, mm) in pending:
            if ta <= now + 1e-12:
                over[nm] = over[nm] + 1 if mm > expect[nm] + cl["drop_beyond_expected_mm"] else 0
                if trig_t is None and over[nm] >= P["confirm"]:
                    trig_t, trig_name = now, nm
                    tail_v_at_trigger = abs(sim.d.qvel[5]) * r
            else:
                keep.append((ta, nm, mm))
        pending = keep
        if trig_t is not None and brake_t is None and now >= trig_t + P["reaction_ms"] / 1000:
            brake_t = now
            sim.brake = P["brake"]
            sim.yaw_accel = P["brake"] / (sim.track / 2)      # brake rule at the tyre
            sim.drive(0.0, 0.0)
        for g_, i in gids.items():
            closest[g_] = min(closest[g_], float((pstar - sim.d.geom_xpos[i][:2]) @ n) * 1000)
        if record:
            record(sim)
        if sim.d.qpos[2] < -0.03:
            fell = True
            break
        if brake_t and abs(sim.d.qvel[5]) < 0.005 and now > brake_t + 0.3:
            break
    margins = {g_: float((pstar - gp(sim, g_)) @ n) * 1000 for g_ in ("tyre_left", "tyre_right", "tail_roller")}
    return dict(yaw_cmd_deg_s=yaw_deg_s, theta_deg=theta_deg, edge_from_turn_centre_mm=d_mm, mass=mass, floor_friction=mu, phase_ms=phase_ms,
                tail_radius_mm=round(1000 * r, 1), peak_yaw_deg_s=peak_w / RAD, tail_speed_at_trigger_m_s=tail_v_at_trigger,
                triggered=trig_t is not None, trigger_sensor=trig_name, fell=fell, contact_to_edge_mm=margins,
                min_contact_to_edge_mm=min(margins.values()), closest_during_mm=closest, pose=pose,
                min_over_run_mm=(-999.0 if fell else min(min(closest.values()), min(margins.values()))))


def spin_edge(record=None):
    """Worst case of spin_edge_run over mass, floor friction, sampling phase and edge orientation, at the yaw cap and at
    revision A's 90 deg/s."""
    rule = SL["cliff"]["min_axle_to_edge_mm_reversing"]
    cap = SL["wheels"]["yaw_rate_deg_s"]
    out = {}
    for rate in sorted({cap, 90.0}):
        runs = []
        for th in (30.0, 60.0):
            for dd in (90.0, 115.0, 140.0):
                for m in ("design", "cap"):
                    for mu in (0.5, 1.0):
                        for ph in (0.0, 5.0):
                            rr = spin_edge_run(rate, dd, th, mass=m, mu=mu, phase_ms=ph)
                            if rr is not None:
                                runs.append(rr)
        w = min(runs, key=lambda q: q["min_over_run_mm"])
        out["%g" % rate] = dict(worst=w, runs=len(runs), any_fell=any(q["fell"] for q in runs), all_triggered=all(q["triggered"] for q in runs),
                                all_margins_mm=[round(q["min_over_run_mm"], 1) for q in runs],
                                worst_at_rest_mm=min(q["min_contact_to_edge_mm"] for q in runs))
        print("spin at edge %g deg/s: %d runs, worst %.1f mm closest (theta %g, edge %g mm from the turn centre, %s, mu %s), fell %s" % (
            rate, len(runs), w["min_over_run_mm"], w["theta_deg"], w["edge_from_turn_centre_mm"], w["mass"], w["floor_friction"],
            out["%g" % rate]["any_fell"]), flush=True)
    res = dict(cases=out, rule_mm=rule, yaw_cap_deg_s=cap,
               note=("Yaw ramp-up 4 rad/s2 (estimate); stop at the brake rule (2.0 m/s2 at the tyre). Straight edge 90, 115 or 140 mm from the turn "
                     "centre (the tyres stay on the desk), crossed by the tail after 30 or 60 degrees of turn; design and hard-cap mass; floor "
                     "friction 0.5 and 1.0; two sampling phases. Contact-to-edge margin is the minimum over both tyres and the tail roller"))
    wc = out["%g" % cap]["worst"]["min_over_run_mm"]
    res["metric"] = "min_over_run_mm: closest approach of any wheel centre during the run; worst_at_rest_mm: after the stop (the spec's basis)"
    res["claims"] = [
        claim("Turn on the spot at the %g deg/s yaw cap over a desk edge, the spec's cases (stand): worst closest approach (mm)" % cap, rule, wc,
              direction="sim>=spec", safety=True, reason="spec = the tail-swing rule (reversing minimum, %d mm); worst of %d runs; at rest %.1f mm; every approach angle and the tall pose in edge_turn"
              % (rule, out["%g" % cap]["runs"], out["%g" % cap]["worst_at_rest_mm"])),
        claim("Same, at rest, against the spec's simulated figure (mm)", ST["tail_swing_simulated_mm"]["worst_at_yaw_cap"], out["%g" % cap]["worst_at_rest_mm"],
              comparable="exp_revc" not in ST["tail_swing_simulated_mm"].get("basis", ""),
              reason="spec = stability.tail_swing_simulated_mm.worst_at_yaw_cap (model reproduction; general 15% band)" if "exp_revc" not in ST["tail_swing_simulated_mm"].get("basis", "")
              else "not comparable: the spec figure is now exp_revc.py's closest approach over every approach angle with the cone (reproduced in revc_claims), not this at-rest figure of three edge distances"),
    ]
    # prove-sim: revision C's tail_swing_simulated_mm no longer carries the revision A comparison figure; that row is
    # information only (90 deg/s is not permitted), so it is reported only when the spec still states it.
    if "worst_at_90_deg_s_revision_A" in ST["tail_swing_simulated_mm"]:
        res["claims"].append(
        claim("Same at revision A's 90 deg/s, at rest (mm)", ST["tail_swing_simulated_mm"]["worst_at_90_deg_s_revision_A"], out["90"]["worst_at_rest_mm"],
              reason="spec = stability.tail_swing_simulated_mm.worst_at_90_deg_s_revision_A (a revision A comparison; 90 deg/s is not permitted); rule %d mm; closest %.1f mm"
              % (rule, out["90"]["worst"]["min_over_run_mm"])))
    jdump("spin_edge", res)
    return res


# =====================================================================================
# Low floor friction (0.3 and 0.4).  Adopted from the revision B audit (design/rev-b/evidence/audit/lowmu.py and
# lowmu_tilt.py): the worst cases above stop at floor friction 0.5.  Polished wood, tile with dust or a glossy desk
# can be lower.  Floor friction is an assumption here; it has not been measured on any real surface.
LOW_MUS = (0.3, 0.4)


def lowmu_cliff(record=None):
    """Desk-edge stop at floor friction 0.3 and 0.4: the same worst-case search as cliff_worst (design and hard-cap
    mass, three sampling phases), at the revision B speed caps."""
    P = _cliff_params()
    CLs = SL["cliff"]
    vrev = SL["wheels"]["reverse_m_s"]
    cases = [("forward_stand_square", P["v_cliff_only"], "stand", 0, False),
             ("forward_tall_square", P["v_cliff_only"], "tall", 0, False),
             ("forward_stand_70deg", P["v_cliff_only"], "stand", 70, False),
             ("depth_fault_stand_square", P["v_confirmed"], "stand", 0, False),
             ("reverse_stand_square", vrev, "stand", 0, True),
             ("reverse_stand_30deg", vrev, "stand", 30, True),
             ("reverse_tall_square", vrev, "tall", 0, True),
             ("reverse_tall_30deg", vrev, "tall", 30, True)]
    rows = {}
    for name, v, pose, ang, rev in cases:
        w = cliff_worst(v, pose, ang, rev, mus=LOW_MUS, masses=("design", "cap"))
        rows[name] = dict(speed_m_s=v, pose=pose, edge_angle_deg=ang, reverse=rev, min_axle_to_edge_mm=round(_mo(w), 1), at_rest_mm=round(w["worst_final_mm"], 1),
                          all_margins_mm=w["all_margins_mm"], any_fell=w["any_fell"], worst_floor_friction=w["floor_friction"],
                          worst_mass=w["mass"], worst_phase_ms=w.get("phase_ms"))
        print("low friction edge %-26s worst %.1f mm (fell %s)" % (name, rows[name]["min_axle_to_edge_mm"], rows[name]["any_fell"]), flush=True)
    # turning on the spot beside the edge at the yaw cap (the spin_edge geometry) at the low frictions
    cap = SL["wheels"]["yaw_rate_deg_s"]
    sp = [q for th in (30.0, 60.0) for dd in (90.0, 115.0, 140.0) for m in ("design", "cap") for mu in LOW_MUS for ph in (0.0, 5.0)
          for q in [spin_edge_run(cap, dd, th, mass=m, mu=mu, phase_ms=ph)] if q is not None]
    spw = min(sp, key=lambda q: q["min_over_run_mm"])
    spin = dict(yaw_deg_s=cap, runs=len(sp), min_contact_to_edge_mm=round(spw["min_over_run_mm"], 1), at_rest_mm=round(min(q["min_contact_to_edge_mm"] for q in sp), 1),
                any_fell=any(q["fell"] for q in sp),
                all_triggered=all(q["triggered"] for q in sp), all_margins_mm=[round(q["min_over_run_mm"], 1) for q in sp],
                worst=dict(theta_deg=spw["theta_deg"], edge_from_turn_centre_mm=spw["edge_from_turn_centre_mm"], mass=spw["mass"],
                           floor_friction=spw["floor_friction"], phase_ms=spw["phase_ms"]))
    print("low friction spin at edge %g deg/s: %d runs, worst %.1f mm closest (fell %s)" % (cap, spin["runs"], spin["min_contact_to_edge_mm"], spin["any_fell"]), flush=True)
    fwd = min((rows[k] for k in rows if k.startswith("forward")), key=lambda r: r["min_axle_to_edge_mm"])
    rv = min((rows[k] for k in rows if k.startswith("reverse")), key=lambda r: r["min_axle_to_edge_mm"])
    df = rows["depth_fault_stand_square"]
    fell = any(r["any_fell"] for r in rows.values()) or spin["any_fell"]
    res = dict(rows=rows, spin_at_yaw_cap=spin, floor_friction=list(LOW_MUS), params=P,
               method="cliff_worst over design and hard-cap mass, floor friction 0.3 and 0.4, three sensor sampling phases; cliff sensors only")
    res["claims"] = [
        dict(claim="Edge stop at floor friction 0.3 and 0.4, revision B speed caps: does the robot stay on the desk", spec="stops on the desk",
             sim="stops on the desk in every case" if not fell else "falls in at least one case", unit="", diff=None,
             verdict="agrees" if not fell else "disagrees", safety=True, reason="%d straight-line runs and %d turning runs; see results/lowmu_cliff.json"
             % (sum(len(r["all_margins_mm"]) for r in rows.values()), spin["runs"])),
        claim("Edge margin at floor friction 0.3-0.4, worst forward at the cliff-only cap (mm)", CLs.get("min_axle_to_edge_mm_worst_case"),
              fwd["min_axle_to_edge_mm"], direction="sim>=spec", safety=True, reason="spec = rule minimum; closest approach; worst: %s %d deg" % (fwd["pose"], fwd["edge_angle_deg"])),
        scope(claim("Edge margin at floor friction 0.3-0.4, worst reversing at the reverse cap (mm)", CLs.get("min_axle_to_edge_mm_reversing"),
              rv["min_axle_to_edge_mm"], direction="sim>=spec", safety=True, reason="spec = rule minimum; closest approach; worst: %s %d deg (stand and tall)" % (rv["pose"], rv["edge_angle_deg"])),
              refused_by_rules(None, True)),
        claim("Edge margin at floor friction 0.3-0.4, depth sensor wrongly confirming floor at the floor-confirmed cap (mm)",
              CLs.get("min_axle_to_edge_mm_single_fault"), df["min_axle_to_edge_mm"], direction="sim>=spec", safety=True, reason="spec = single-fault rule minimum; closest approach"),
        claim("Turn on the spot at the %g deg/s yaw cap over a desk edge at floor friction 0.3-0.4: worst contact-to-edge margin (mm)" % cap,
              CLs.get("min_axle_to_edge_mm_reversing"), spin["min_contact_to_edge_mm"], direction="sim>=spec", safety=True,
              reason="spec = reversing rule (the tail swing uses it); closest approach; worst of %d runs; at rest %.1f mm" % (spin["runs"], spin["at_rest_mm"])),
    ]
    jdump("lowmu_cliff", res)
    return res


_SLOPE_GROUPS = {"tyre_left": "L", "tyre_right": "R", "pad_left": "L", "pad_right": "R", "tail_roller": "T"}


def slope_hold_run(pose, direction, mu, angle_deg, ramp_s=1.0, hold_s=15.0, mass="design"):
    """Tilt the table to angle_deg over ramp_s, then hold it for hold_s with the wheels braked.  The robot fails if it
    slides more than 5 mm, yaws more than 2 deg, or an uphill support carries under 0.05 N for 30 ms or more."""
    sim = Sim(pose=pose, contact="centre", hub_stall_Nm=5.0, hub_kv=50.0, floor_friction=mu, mass=mass)
    settle(sim, pose, 0.5)
    g = SPEC["torque_checks"]["gravity"]
    y0 = sim.yaw()
    p0 = sim.d.qpos[:2].copy()
    lift = longest = 0
    for i in range(int((ramp_s + hold_s) / sim.dt)):
        a = min(1.0, (i + 1) * sim.dt / ramp_s) * angle_deg * RAD
        if direction == "side":
            sim.m.opt.gravity[:] = [0, -g * math.sin(a), -g * math.cos(a)]
        elif direction == "rear":
            sim.m.opt.gravity[:] = [-g * math.sin(a), 0, -g * math.cos(a)]
        else:
            sim.m.opt.gravity[:] = [g * math.sin(a), 0, -g * math.cos(a)]
        sim.step()
        if i % 2 == 0:
            load = {"L": 0.0, "R": 0.0, "T": 0.0}
            for gname, grp in _SLOPE_GROUPS.items():
                load[grp] += sim.normal_force(gname)
            up = load["L"] if direction == "side" else (load["L"] + load["R"] if direction == "rear" else load["T"])
            lift = lift + 2 if up < 0.05 else 0
            longest = max(longest, lift)
    moved = float(np.linalg.norm(sim.d.qpos[:2] - p0)) * 1000
    yaw = abs(math.degrees(sim.yaw() - y0))
    failed = moved > 5.0 or yaw > 2.0 or longest >= 30
    return dict(angle_deg=angle_deg, moved_mm=round(moved, 2), yaw_deg=round(yaw, 2), longest_lift_ms=longest, failed=failed)


def slope_threshold(pose, direction, mu, lo=4.0, hi=20.0, res_deg=0.25, **kw):
    """Bisection on held angles: the highest angle held and the lowest angle that fails, to res_deg."""
    trials = []
    r = slope_hold_run(pose, direction, mu, hi, **kw)
    trials.append(r)
    if not r["failed"]:
        return dict(held_deg=hi, fails_deg=None, trials=trials)
    while hi - lo > res_deg + 1e-9:
        mid = round(((lo + hi) / 2) / res_deg) * res_deg
        if mid <= lo or mid >= hi:
            mid = lo + res_deg
        r = slope_hold_run(pose, direction, mu, mid, **kw)
        trials.append(r)
        if r["failed"]:
            hi = mid
        else:
            lo = mid
    fail_trial = [t for t in trials if t["angle_deg"] == hi][0]
    return dict(held_deg=lo, fails_deg=hi, mode="yaw slip" if fail_trial["yaw_deg"] > 2.0 else ("lift-off" if fail_trial["longest_lift_ms"] >= 30 else "slide"),
                trials=trials)


def lowmu_tilt(record=None):
    """Slope at floor friction 0.3, 0.4 and 0.5.  The figure compared with the spec is found by bisection on HELD
    slopes (1 s ramp, 15 s hold, wheels braked, to 0.25 deg), side slope in every pose at each friction and nose-up /
    nose-down in every pose at 0.3.  The tilt table (gravity rotated at 3 deg/s) is also run, every pose and direction,
    for the plot and the rear lift-off; it reports a later angle than a held slope, because the robot needs time to slide
    and a failure is flagged only after 2 deg of yaw."""
    SLP = SL.get("slope", {})
    rule = SLP.get("stop_and_sit_deg")
    spec_by_mu = SLP.get("first_failure_by_friction_deg", {})
    rows = []
    for mu in LOW_MUS + (0.5,):
        for pose in ("sit", "stand", "tall"):
            for d in ("side", "front", "rear"):
                r = tilt_run(pose, d, "centre", mu=mu)
                rows.append({k: v for k, v in r.items() if k != "history"})
    ramp_first = {}
    for mu in LOW_MUS + (0.5,):
        best = None
        for x in rows:
            if abs(x["floor_friction"] - mu) > 1e-9:
                continue
            for key in ("lift_off_deg", "yaw_slip_deg"):
                if x[key] is not None and (best is None or x[key] < best[0]):
                    best = (x[key], x["pose"], x["direction"], key)
        ramp_first["%.1f" % mu] = dict(deg=round(best[0], 1), pose=best[1], direction=best[2], kind=best[3])
    rear_lift = {"%.1f" % mu: round(min(x["lift_off_deg"] for x in rows if abs(x["floor_friction"] - mu) < 1e-9 and x["direction"] == "rear"
                                         and x["lift_off_deg"] is not None), 1) for mu in LOW_MUS + (0.5,)}
    held = []
    for mu in LOW_MUS + (0.5,):
        for pose in ("sit", "stand", "tall"):
            dirs = ("side", "front", "rear") if mu == min(LOW_MUS) else ("side",)
            for d in dirs:
                t = slope_threshold(pose, d, mu)
                held.append(dict(floor_friction=mu, pose=pose, direction=d, held_deg=t["held_deg"], fails_deg=t["fails_deg"], mode=t.get("mode"),
                                 trials=t["trials"]))
                print("slope held: mu %.1f %-5s %-5s holds %.2f, fails %s (%s)" % (mu, pose, d, t["held_deg"], t["fails_deg"], t.get("mode")), flush=True)
    # Revision C (reconcile lane, prove-sim F1): the spec may name the poses the robot may hold on a slope
    # (safety_limits.wheels.slope_mode.poses_allowed; TALL is refused from the slope-mode threshold).  The safety rows then
    # cover those poses; the first failure over every pose is kept (first_failure_any_pose) and reported as information,
    # and the refused pose gets its own safety row for the time it takes to lower out of it.
    allowed = (SLOPE_MODE or {}).get("poses_allowed")

    def first_of(poses):
        out = {}
        for mu in LOW_MUS + (0.5,):
            cand = [h for h in held if abs(h["floor_friction"] - mu) < 1e-9 and h["fails_deg"] is not None and (poses is None or h["pose"] in poses)]
            b = min(cand, key=lambda h: h["fails_deg"])
            out["%.1f" % mu] = dict(deg=b["fails_deg"], held_deg=b["held_deg"], pose=b["pose"], direction=b["direction"], kind=b["mode"])
        return out
    first_any = first_of(None)
    first = first_of(allowed)
    refused = [p for p in ("sit", "stand", "tall") if allowed and p not in allowed]
    res = dict(rows=rows, held=held, first_failure=first, first_failure_any_pose=first_any, poses_allowed_on_slopes=allowed,
               first_failure_tilt_table=ramp_first, rear_lift_off_min_deg=rear_lift, rule_deg=rule,
               ratio_to_rule={k: round(v["deg"] / rule, 2) for k, v in first.items()} if rule else None,
               method="first_failure: bisection on held slopes (1 s ramp, 15 s hold, wheels braked, contact-centre model, 0.25 deg resolution); a "
                      "trial fails if the robot slides over 5 mm, yaws over 2 deg or an uphill support carries under 0.05 N for 30 ms. "
                      "first_failure_tilt_table: gravity rotated at 3 deg/s, first failure = lower of lift-off and 2 deg of yaw (reports late)")
    claims = []
    scope_txt = ("any pose and direction tried" if not allowed else
                 "poses the robot may hold on a slope (%s; slope_mode.poses_allowed) and every direction tried" % ", ".join(allowed))
    for k in sorted(first):
        claims.append(claim("Slope: first failure on a held slope at floor friction %s, %s (deg)" % (k, scope_txt), spec_by_mu.get(k), first[k]["deg"],
                            direction="sim>=spec", tol=0.0, safety=True,
                            reason="%s pose, %s slope, %s; holds at %.2f; %.2fx the %g deg rule; the tilt table at 3 deg/s gives %.1f (late)" % (
                                first[k]["pose"], first[k]["direction"], first[k]["kind"], first[k]["held_deg"], first[k]["deg"] / rule, rule,
                                ramp_first[k]["deg"])))
    if refused:
        why = "the %s pose is refused from the slope-mode threshold (%g deg; safety_limits.wheels.slope_mode.poses_allowed)" % (
            "/".join(refused), SLOPE_MODE.get("threshold_deg"))
        for k in sorted(first_any):
            fa = first_any[k]
            claims.append(scope(claim("Slope: first failure on a held slope at floor friction %s, any pose and direction tried (deg)" % k, spec_by_mu.get(k), fa["deg"],
                                      direction="sim>=spec", tol=0.0, safety=True,
                                      reason="%s pose, %s slope, %s; holds at %.2f" % (fa["pose"], fa["direction"], fa["kind"], fa["held_deg"])), why))
        worst = min((h for h in held if h["pose"] in refused and h["fails_deg"] is not None), key=lambda h: h["fails_deg"])
        claims.append(claim("Slope: a refused pose (%s), held only while the robot lowers out of it, holds every slope up to the stop-and-sit slope at "
                            "every friction tried (deg)" % "/".join(refused), rule, worst["held_deg"], direction="sim>=spec", tol=0.0, safety=True,
                            reason="worst: %s pose, %s slope, friction %.1f: holds at %.2f, slides at %.2f; above the %g deg slope the robot stops and sits" % (
                                worst["pose"], worst["direction"], worst["floor_friction"], worst["held_deg"], worst["fails_deg"], rule)))
    claims.append(claim("Slope: first failure at floor friction 0.5 over the 7 deg rule ('a factor of 2 at friction 0.5')", 2.0,
                        round(first["0.5"]["deg"] / rule, 2), direction="sim>=spec", tol=0.0, safety=True,
                        reason="spec safety_limits.slope.basis; held-slope first failure %.2f deg" % first["0.5"]["deg"]))
    lo = min(first, key=float)
    claims.append(claim("Slope rule below the first failure at the lowest friction tried (%s) (deg)" % lo, rule, first[lo]["deg"], direction="sim>=spec", safety=True,
                        reason="spec = the stop-and-sit slope; %.2fx" % (first[lo]["deg"] / rule)))
    res["claims"] = claims
    jdump("lowmu_tilt", res)
    f, ax = fig(1, 3.4, 7.0)
    a = ax[0]
    mus = sorted(first, key=float)
    a.plot([float(m) for m in mus], [first[m]["deg"] for m in mus], "o-", color=C["blue"], label="first failure, held slope (sim)")
    a.plot([float(m) for m in mus], [ramp_first[m]["deg"] for m in mus], "s:", color=C["grey"], ms=4, label="tilt table at 3 deg/s (late)")
    if spec_by_mu:
        a.plot([float(m) for m in mus], [spec_by_mu.get(m) for m in mus], "_", ms=22, color=C["orange"], label="spec figure")
    a.axhline(rule, color=C["red"], ls="--", label="stop-and-sit rule (%g deg)" % rule)
    a.axhline(2 * rule, color=C["grey"], ls=":", label="twice the rule")
    a.set_xlabel("floor friction coefficient (assumed)"); a.set_ylabel("slope at first failure (deg)")
    a.set_ylim(0, 18); a.legend(frameon=False, fontsize=8, loc="lower right")
    save(f, "lowmu_tilt", "Slope at first failure against floor friction (%s; side slope is worst)" % ("poses held on slopes: " + ", ".join(allowed) if allowed else "tall pose"))
    return res


EXPERIMENTS = dict(sit_stand=sit_stand, glide20=lambda: glide_straight(0.20), glide25=lambda: glide_straight(SL["wheels"]["speed_floor_confirmed_m_s"]), turn=turn, brake=brake,
                   thresholds=thresholds, tilt=tilt, cliff=cliff, edge_sweep=edge_sweep, edge_turn=edge_turn, edge_cone=edge_cone, edge_slope=edge_slope, spin_edge=spin_edge, lowmu_cliff=lowmu_cliff, lowmu_tilt=lowmu_tilt, neck=neck_while_gliding, knock=knock, static=static_torques)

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
