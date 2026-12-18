"""Shared simulation helpers for the Risha experiments.

Builds a model with gen_mjcf.build(), drives the servos the way the spine firmware does (a
rate-limited setpoint per joint, clamped to the joint range less 2 degrees, force clamped to
stall x cap) and the hub motors with a speed command that is ramped at the spec acceleration and
braking limits.  Numbers come from spec.json through gen_mjcf.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import numpy as np

os.environ.setdefault("MUJOCO_GL", "egl")
import mujoco  # noqa: E402

import gen_mjcf as G  # noqa: E402

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
MEDIA = HERE / "media"
RAD = math.pi / 180.0
SPEC = G.load_spec()


# Revision C (audit-fix, finding A6): every result file records the spec values it was run with, and make_report.py
# refuses a result whose stamp differs from the current spec (a stale result).  The stamp covers the simulation's inputs
# only: the parts, joints, actuators, sensors and undercarriages the model is built from, and the safety limits the
# experiments read.  Figures the spec quotes FROM the results (stability.*, contact_forces_N, the slope and cliff text
# that restates simulated margins) are left out, so writing them back does not make the results stale.
STAMP_PATHS = ("parts", "joints", "actuators", "sensors", "undercarriages", "mass_rollup_g", "expressive_poses_deg",
               "torque_checks", "stability.brake_margin_min_rule",
               "safety_limits.wheels", "safety_limits.cliff", "safety_limits.knock", "safety_limits.posture",
               "safety_limits.joint_speed_deg_s", "safety_limits.torque", "safety_limits.neck_head_keepout",
               "safety_limits.slope.stop_and_sit_deg", "safety_limits.slope.persistence_ms",
               # closeout (re-audit R2): every other path the simulation scripts read in a traced quick-mode run
               # (closeout tools/spec_trace.py), unless listed in STAMP_EXCLUDE or in STAMP_NOT_READ_AS_INPUT below
               "centre_of_mass_mm", "controls_and_ports", "landmarks", "frame.keel_plane_z_mm",
               "stability.brake_decel_m_s2", "stability.pitch_over_limit_m_s2", "stability.stand_pitch_deg", "stability.tall_pitch_deg",
               "stability.side_tip_sitting_deg", "stability.side_tip_standing_deg", "stability.side_tip_tall_deg", "stability.rise_at_collar_mm",
               "stability.stop_distance_mm", "stability.tail_swing_speed_m_s_at_yaw_cap",
               "safety_limits.battery", "safety_limits.brain_heartbeat.sit_budget_ms", "contact_forces_N")
# Inside stamped blocks: figures the spec quotes FROM the simulation results ("[*]" = every list entry).
STAMP_EXCLUDE = ("safety_limits.cliff.bench_confirmation", "safety_limits.cliff.worst_case_basis", "safety_limits.knock.basis",
                 "torque_checks.hips.dynamic_simulated", "contact_forces_N[*].simulated_N")
# Paths the simulation reads that are NOT inputs, with the reason (closeout R2; the traced read list is in
# design/rev-c/evidence/closeout).  tests/test_stamp.py checks that changing any of them leaves the stamp unchanged.
STAMP_NOT_READ_AS_INPUT = {
    "revision": "the label; recorded in every stamp, but changing it alone (APPLY step 1) does not change a result",
    "colours": "render colours only (images); no physics, no figure",
    "safety_limits.slope.first_failure_by_friction_deg": "quoted from the hold results (derive_dyn); revc_claims.main rebuilds its rows against the current spec at every make_report",
    "stability.brake_margin": "quoted from the brake results (derive_dyn); checked live by revc_claims.quoted_rows",
    "stability.pitch_over_step_m_s2": "quoted from the brake results (derive_dyn); checked live by revc_claims.quoted_rows (closeout row)",
    "stability.tail_swing_simulated_mm": "quoted from the spin results (derive_dyn); worst_at_yaw_cap and worst_on_slopes checked live by revc_claims.quoted_rows",
    "stability.edge_stop_margin_mm": "quoted from the exp_revc results (derive_dyn); checked live by revc_claims.quoted_rows (cliff_only_0.20_nominal is a revision B information figure)",
    "stability.sensor_lead_mm": "measured on the model by derive_dyn (side_lead) and written back; stamping it would make each write-back stale its own run; the sensor positions it comes from are stamped (sensors)",
    "stability.pose_change_edge_mm": "quoted from exp_revc pose_change / pose_change_slope; checked live by revc_claims.quoted_rows",
    "stability.slope_entry_edge_mm": "quoted from exp_revc slope_entry; checked live by revc_claims.quoted_rows",
}
STAMP_SUMMARY = ("safety_limits.wheels.speed_m_s", "safety_limits.wheels.speed_floor_confirmed_m_s", "safety_limits.wheels.reverse_m_s",
                 "safety_limits.wheels.yaw_rate_deg_s", "safety_limits.wheels.brake_m_s2", "safety_limits.wheels.arc_rule.yaw_rate_deg_s",
                 "safety_limits.wheels.slope_mode.speed_m_s", "safety_limits.wheels.slope_mode.brake_m_s2",
                 "safety_limits.wheels.slope_mode.poses_allowed", "safety_limits.wheels.travel_poses.poses",
                 "safety_limits.knock.n1_cap_Nm", "safety_limits.knock.final_approach_mm", "safety_limits.cliff.beam.field_of_view_deg",
                 "mass_rollup_g.design_mass", "stability.brake_decel_m_s2", "torque_checks.wheels.assumed_tyre_friction",
                 "safety_limits.battery.rails_off_V")


def _spec_get(spec, path):
    cur = spec
    for k in path.split("."):
        if not isinstance(cur, dict) or k not in cur:
            return None
        cur = cur[k]
    return cur


def _drop(d, keys):
    """Remove the path keys (list of dict keys, "[*]" for every list entry, "[i]" for one) from d, in place."""
    if not keys or d is None:
        return
    k, rest = keys[0], keys[1:]
    if k == "[*]" or (k.startswith("[") and k.endswith("]")):
        if not isinstance(d, list):
            return
        items = d if k == "[*]" else ([d[int(k[1:-1])]] if int(k[1:-1]) < len(d) else [])
        for x in items:
            if rest:
                _drop(x, rest)
        return
    if isinstance(d, dict):
        if not rest:
            d.pop(k, None)
        else:
            _drop(d.get(k), rest)


def spec_stamp(spec=None):
    """(sha256 of the simulation inputs, a short readable summary) for a spec (default: the one loaded)."""
    import copy
    import hashlib
    import re
    spec = SPEC if spec is None else spec
    sel = {}
    for p in STAMP_PATHS:
        sel[p] = copy.deepcopy(_spec_get(spec, p))
    for p in STAMP_EXCLUDE:
        root = next(q for q in STAMP_PATHS if p.startswith(q + ".") or p.startswith(q + "["))
        keys = re.findall(r"\[[^\]]*\]|[^.\[\]]+", p[len(root):])
        if isinstance(sel[root], (dict, list)):
            _drop(sel[root], keys)
    sha = hashlib.sha256(json.dumps(sel, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    return sha, {p: _spec_get(spec, p) for p in STAMP_SUMMARY}


def jdump(name, obj):
    RESULTS.mkdir(exist_ok=True)
    if isinstance(obj, dict):
        sha, summ = spec_stamp()
        obj = dict(obj, spec_stamp=dict(sha256=sha, revision=SPEC.get("revision"), inputs=summ))
    def conv(o):
        if isinstance(o, (np.floating,)):
            return float(o)
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
        raise TypeError(type(o))
    (RESULTS / (name + ".json")).write_text(json.dumps(obj, indent=1, default=conv) + "\n")


class Sim:
    """One Glide (or Wade) robot in a world.  Servo targets in radians of joint angle."""

    def __init__(self, undercarriage="glide", pose="sit", extra_world="", floor=True, contact="full",
                 mass="design", hub_stall_Nm=None, hub_kv=None, gravity=None, floor_friction=None):
        xml, b = G.build(SPEC, undercarriage=undercarriage, mass=mass, contact=contact, floor=floor,
                         extra_world=extra_world, hub_stall_Nm=hub_stall_Nm, hub_kv=hub_kv)
        self.xml, self.b = xml, b
        self.m = mujoco.MjModel.from_xml_string(xml)
        self.d = mujoco.MjData(self.m)
        if floor_friction is not None:
            # world geoms take priority so their friction rules every contact (tilt tests)
            for g in range(self.m.ngeom):
                if self.m.geom_bodyid[g] == 0:
                    self.m.geom_priority[g] = 5
                    self.m.geom_friction[g, 0] = floor_friction
        if gravity is not None:
            self.m.opt.gravity[:] = gravity
        self.dt = self.m.opt.timestep
        self.uc = undercarriage
        self.aid = {self.m.actuator(i).name: i for i in range(self.m.nu)}
        self.target = {}
        self.rate_gain = 40.0          # 1/s: setpoint approach gain inside the speed cap
        self.speed_scale = {}          # per-actuator fraction of the speed cap
        geo = SPEC["undercarriages"]["glide"]["geometry_mm"]
        self.r_wheel = geo["wheel_diameter"] / 2000.0
        self.track = geo["track"] / 1000.0
        wl = SPEC["safety_limits"]["wheels"]
        self.accel, self.brake = wl["accel_m_s2"], wl["brake_m_s2"]
        self.v_cmd = 0.0               # ramped forward speed command (m/s)
        self.w_cmd = 0.0               # yaw rate command (rad/s)
        self.v_goal = 0.0
        self.w_goal = 0.0
        self.yaw_accel = 4.0           # rad/s^2 ramp for yaw commands (estimate; spec gives none)
        self.hooks = []
        # The hub motor's speed loop is inside the motor (spec).  Its gains are unknown; the model is a
        # proportional velocity actuator (kv) plus this integral correction on the command, so that the
        # steady speed error goes to zero as an integrating loop would.  Both gains are estimates.
        self.wheel_ki = 20.0
        self.wheel_int = {"DL": 0.0, "DR": 0.0}
        # Revision C pose-change wheel hold (safety_limits.posture.wheel_hold): while the hips move, the hub speed command
        # (measured against the swing arm) is offset by minus the hip rate (hip encoder) and minus the torso pitch rate (IMU
        # gyro), so the wheel keeps its angle in the world and the tyre does not roll.  Off by default: only the experiments
        # that model the revision C spine turn it on (exp_revc pose_change).
        self.pose_wheel_hold = False
        self.reset(pose)

    # ---- state ----------------------------------------------------------------------
    def reset(self, pose):
        kid = mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_KEY, pose)
        mujoco.mj_resetDataKeyframe(self.m, self.d, kid)
        mujoco.mj_forward(self.m, self.d)
        self.target = {}
        for name, i in self.aid.items():
            if self.m.actuator_dyntype[i] == mujoco.mjtDyn.mjDYN_INTEGRATOR:
                self.target[name] = float(self.d.act[self.m.actuator_actadr[i]])
        self.v_cmd = self.w_cmd = self.v_goal = self.w_goal = 0.0
        self.wheel_int = {"DL": 0.0, "DR": 0.0}

    def jq(self, joint):
        return float(self.d.qpos[self.m.jnt_qposadr[self.m.joint(joint).id]])

    def aq(self, act):
        """Joint angle of an actuator's joint."""
        jid = self.m.actuator_trnid[self.aid[act], 0]
        return float(self.d.qpos[self.m.jnt_qposadr[jid]])

    def frc(self, act):
        """Actuator command force (for a servo: the duty-equivalent torque that the firmware cap limits)."""
        return float(self.d.actuator_force[self.aid[act]])

    def out_torque(self, act):
        """Torque delivered at the output: actuator force less the motor's back-EMF drag (joint damping)."""
        dof = self.m.jnt_dofadr[self.m.actuator_trnid[self.aid[act], 0]]
        return float(self.d.qfrc_actuator[dof] + self.d.qfrc_passive[dof])

    def set_force_limit(self, act, f):
        self.m.actuator_forcerange[self.aid[act]] = [-f, f]

    def force_limit(self, act):
        return float(self.m.actuator_forcerange[self.aid[act], 1])

    def pitch_deg(self):
        """Body pitch, positive = chest up (nose up)."""
        q = self.d.qpos[3:7]
        R = np.zeros(9)
        mujoco.mju_quat2Mat(R, q)
        R = R.reshape(3, 3)
        return math.degrees(math.atan2(R[2, 0], R[0, 0]))

    def roll_deg(self):
        R = self.d.xmat[1].reshape(3, 3)
        return math.degrees(math.atan2(R[2, 1], R[2, 2]))

    def yaw(self):
        R = self.d.xmat[1].reshape(3, 3)
        return math.atan2(R[1, 0], R[0, 0])

    def fwd_speed(self):
        R = self.d.xmat[1].reshape(3, 3)
        return float(R[:, 0] @ self.d.qvel[0:3])

    def contact_force(self, geom_name, other=None):
        """Total normal+friction force magnitude (N) on a geom, optionally only against `other`."""
        gid = self.m.geom(geom_name).id
        oid = self.m.geom(other).id if other else None
        f6 = np.zeros(6)
        tot = np.zeros(3)
        for k in range(self.d.ncon):
            c = self.d.contact[k]
            if gid not in (c.geom1, c.geom2):
                continue
            if oid is not None and oid not in (c.geom1, c.geom2):
                continue
            mujoco.mj_contactForce(self.m, self.d, k, f6)
            fr = c.frame.reshape(3, 3)
            tot += fr.T @ f6[:3]
        return tot

    def normal_force(self, geom_name, other=None):
        gid = self.m.geom(geom_name).id
        oid = self.m.geom(other).id if other else None
        f6 = np.zeros(6)
        n = 0.0
        for k in range(self.d.ncon):
            c = self.d.contact[k]
            if gid not in (c.geom1, c.geom2):
                continue
            if oid is not None and oid not in (c.geom1, c.geom2):
                continue
            mujoco.mj_contactForce(self.m, self.d, k, f6)
            n += f6[0]
        return n

    def in_contact(self, geom_name):
        gid = self.m.geom(geom_name).id
        return any(gid in (self.d.contact[k].geom1, self.d.contact[k].geom2) for k in range(self.d.ncon))

    def penetration_mm(self):
        return max([0.0] + [-1000 * self.d.contact[k].dist for k in range(self.d.ncon)])

    # ---- control ----------------------------------------------------------------------
    def set_target(self, act, angle_rad, speed_scale=1.0):
        self.target[act] = float(angle_rad)
        self.speed_scale[act] = speed_scale

    def pose_target(self, pose):
        """Hip targets for sit / stand / tall from the spec pose table (both hips)."""
        J = {G.joint_short(j["name"]): j for j in SPEC["joints"]}
        ang = self.b.ref["HL"] if pose == "sit" else J["HL"]["poses_deg"][pose]
        for k in ("HL", "HR"):
            self.set_target(k, ang * RAD)

    def drive(self, v=0.0, yaw_rate=0.0):
        self.v_goal, self.w_goal = float(v), float(yaw_rate)

    def _control(self):
        m, d = self.m, self.d
        for name, tgt in self.target.items():
            i = self.aid[name]
            lo, hi = m.actuator_actrange[i]
            tgt = min(max(tgt, lo), hi)
            a = d.act[m.actuator_actadr[i]]
            vmax = m.actuator_ctrlrange[i, 1] * self.speed_scale.get(name, 1.0)
            d.ctrl[i] = float(np.clip(self.rate_gain * (tgt - a), -vmax, vmax))
        if self.uc == "glide":
            dv = self.v_goal - self.v_cmd
            lim = (self.accel if abs(self.v_goal) > abs(self.v_cmd) and self.v_goal * self.v_cmd >= 0 else self.brake) * self.dt
            self.v_cmd += float(np.clip(dv, -lim, lim))
            dw = self.w_goal - self.w_cmd
            self.w_cmd += float(np.clip(dw, -self.yaw_accel * self.dt, self.yaw_accel * self.dt))
            vl = (self.v_cmd - self.w_cmd * self.track / 2) / self.r_wheel
            vr = (self.v_cmd + self.w_cmd * self.track / 2) / self.r_wheel
            if self.pose_wheel_hold:
                wy = float(d.qvel[4])               # torso pitch rate (free joint, body frame y)
                vl -= float(d.qvel[m.jnt_dofadr[m.actuator_trnid[self.aid["HL"], 0]]]) + wy
                vr -= float(d.qvel[m.jnt_dofadr[m.actuator_trnid[self.aid["HR"], 0]]]) + wy
            for name, w in (("DL", vl), ("DR", vr)):
                i = self.aid[name]
                qd = d.qvel[m.jnt_dofadr[m.actuator_trnid[i, 0]]]
                sat = abs(d.actuator_force[i]) >= m.actuator_forcerange[i, 1] * 0.999
                if not sat:                                   # anti-windup: hold the integral while torque-limited
                    self.wheel_int[name] += (w - qd) * self.dt
                d.ctrl[i] = float(np.clip(w + self.wheel_ki * self.wheel_int[name], *m.actuator_ctrlrange[i]))

    def step(self, n=1):
        for _ in range(n):
            self._control()
            mujoco.mj_step(self.m, self.d)
            for h in self.hooks:
                h(self)

    def run(self, seconds, every=None, cb=None):
        """Step for `seconds`; call cb(sim) every `every` seconds (default each step)."""
        n = int(round(seconds / self.dt))
        k = max(1, int(round((every or self.dt) / self.dt)))
        for i in range(n):
            self.step()
            if cb is not None and i % k == 0:
                cb(self)

    def subtree_com(self):
        return self.d.subtree_com[1].copy()


# ---- rendering ------------------------------------------------------------------------
class Camera:
    def __init__(self, sim, width=1280, height=720, distance=0.75, azimuth=140, elevation=-16, lookat=None, track=True):
        self.sim = sim
        self.r = mujoco.Renderer(sim.m, height, width)
        self.cam = mujoco.MjvCamera()
        self.cam.type = mujoco.mjtCamera.mjCAMERA_FREE
        self.cam.distance, self.cam.azimuth, self.cam.elevation = distance, azimuth, elevation
        self.track = track
        self.lookat_off = np.array([0.0, 0.0, 0.13]) if lookat is None else np.asarray(lookat, float)
        self._la = None
        self.opt = mujoco.MjvOption()
        self.opt.flags[mujoco.mjtVisFlag.mjVIS_RANGEFINDER] = False

    def frame(self):
        d = self.sim.d
        if self.track:
            tgt = np.array([d.qpos[0], d.qpos[1], 0.0]) + self.lookat_off
            self._la = tgt if self._la is None else 0.9 * self._la + 0.1 * tgt
            self.cam.lookat[:] = self._la
        else:
            self.cam.lookat[:] = self.lookat_off
        self.r.update_scene(d, self.cam, self.opt)
        return self.r.render()

    def close(self):
        self.r.close()


class Video:
    """Collect frames and write H.264 MP4 (720p) with ffmpeg."""

    def __init__(self, path, fps=30):
        import subprocess
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fps = fps
        self.p = None
        self.subprocess = subprocess
        self.n = 0

    def add(self, img):
        if self.p is None:
            h, w = img.shape[:2]
            self.p = self.subprocess.Popen(
                ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h),
                 "-r", str(self.fps), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "27",
                 "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(self.path)],
                stdin=self.subprocess.PIPE)
        self.p.stdin.write(np.ascontiguousarray(img).tobytes())
        self.n += 1

    def close(self):
        if self.p is not None:
            self.p.stdin.close()
            self.p.wait()
        return self.path
