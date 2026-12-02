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


def jdump(name, obj):
    RESULTS.mkdir(exist_ok=True)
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
