"""Learning scaffold for the Wade leg kit (MASTER_SPEC.md section 9, spec undercarriages.wade.policy).

NO WALKING POLICY HAS BEEN TRAINED.  This file defines the environment only: observations, actions
at 50 Hz, reward terms, termination and domain randomisation, on the plain CPU MuJoCo model that
gen_mjcf.py generates.  The spec's training stack is mjlab (MuJoCo Warp) with PPO and 4,096
parallel robots on a GPU; this class is a single-robot reference implementation that the GPU
version can be checked against, not a replacement for it.

The reference gait for the imitation term is a stand-in (a sinusoidal knee/hip phase pattern):
the spec's own parametric walk generator does not exist yet.  It is marked as such below.

No gym dependency: reset() -> obs, step(action) -> obs, reward, terminated, truncated, info.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mujoco  # noqa: E402

import gen_mjcf as G  # noqa: E402
from simlib import Sim  # noqa: E402

LEG_JOINTS = [p + "_" + s for s in ("left", "right") for p in ("hip_yaw", "hip_roll", "hip_pitch", "knee", "ankle_pitch")]
NECK = ("N1", "N2", "H1")


def _ranges(policy):
    """Parse the spec's randomisation strings into numbers (falls back to the stated defaults)."""
    import re
    txt = " | ".join(policy["randomisation"])
    num = lambda pat, default: tuple(float(x) for x in re.search(pat, txt).groups()) if re.search(pat, txt) else default
    return dict(
        friction=num(r"floor friction ([\d.]+)-([\d.]+)", (0.5, 1.0)),
        link_mass_frac=num(r"link masses \+/-(\d+)%", (10.0,))[0] / 100.0,
        torso_mass_kg=num(r"torso mass \+/-([\d.]+) kg", (0.15,))[0],
        com_m=num(r"centre of mass \+/-([\d.]+) cm", (5.0,))[0] / 100.0,
        gain_frac=num(r"servo gain \+/-(\d+)%", (10.0,))[0] / 100.0,
        delay_ms=num(r"delays (\d+)-(\d+) ms", (0.0, 40.0)),
        push_every_s=num(r"pushes every (\d+)-(\d+) s", (5.0, 10.0)),
        pack_V=num(r"pack voltage ([\d.]+)-([\d.]+) V", (9.6, 12.6)),
    )


class WadeEnv:
    policy_hz = 50
    action_scale = 0.25           # spec: "10 leg joint targets = default pose + 0.25 x action"

    def __init__(self, seed=0, randomise=True, episode_s=20.0):
        self.spec = G.load_spec()
        self.policy = self.spec["undercarriages"]["wade"]["policy"]
        self.limits = self.spec["undercarriages"]["wade"]["limits"]
        self.R = _ranges(self.policy)
        self.rng = np.random.default_rng(seed)
        self.randomise = randomise
        self.sim = Sim(undercarriage="wade", pose="ready")
        m = self.sim.m
        self.substeps = int(round(1.0 / self.policy_hz / m.opt.timestep))
        self.episode_steps = int(episode_s * self.policy_hz)
        self.act_ids = [self.sim.aid[j] for j in LEG_JOINTS]
        self.dof = [m.jnt_dofadr[m.actuator_trnid[i, 0]] for i in self.act_ids]
        self.qadr = [m.jnt_qposadr[m.actuator_trnid[i, 0]] for i in self.act_ids]
        self.default = np.array([self.sim.d.qpos[a] for a in self.qadr])
        # nominal copies for randomisation
        self._nom = dict(mass=m.body_mass.copy(), ipos=m.body_ipos.copy(), inertia=m.body_inertia.copy(),
                         friction=m.geom_friction.copy(), gain=m.actuator_gainprm.copy(), bias=m.actuator_biasprm.copy(),
                         force=m.actuator_forcerange.copy())
        self.feet = [m.geom("sole_left").id, m.geom("sole_right").id]
        self.allowed_floor = set(self.feet)
        self.floor = m.geom("floor").id
        self.obs_dim = len(self.reset())
        self.act_dim = len(LEG_JOINTS)

    # ---- randomisation ----------------------------------------------------------------
    def _randomise(self):
        m, R, rng, n = self.sim.m, self.R, self.rng, self._nom
        m.body_mass[:] = n["mass"]; m.body_ipos[:] = n["ipos"]; m.body_inertia[:] = n["inertia"]
        m.geom_friction[:] = n["friction"]; m.actuator_gainprm[:] = n["gain"]; m.actuator_biasprm[:] = n["bias"]
        m.actuator_forcerange[:] = n["force"]
        self.delay_steps = 0
        self.pack_V = 12.0
        if not self.randomise:
            return
        m.geom_friction[self.floor, 0] = rng.uniform(*R["friction"])
        m.geom_priority[self.floor] = 5
        scale = rng.uniform(1 - R["link_mass_frac"], 1 + R["link_mass_frac"], m.nbody)
        scale[0] = 1.0
        m.body_mass[:] = n["mass"] * scale
        m.body_inertia[:] = n["inertia"] * scale[:, None]
        torso = m.body("torso").id
        m.body_mass[torso] += rng.uniform(-R["torso_mass_kg"], R["torso_mass_kg"])
        # spec: centre of mass +/-5 cm (taken as the torso's own centre of mass, x and y; large, as written)
        m.body_ipos[torso, :2] += rng.uniform(-R["com_m"], R["com_m"], 2)
        g = rng.uniform(1 - R["gain_frac"], 1 + R["gain_frac"], m.nu)
        m.actuator_gainprm[:, 0] *= g
        m.actuator_biasprm[:, 1:3] *= g[:, None]
        self.pack_V = rng.uniform(*R["pack_V"])
        m.actuator_forcerange[:] = n["force"] * (self.pack_V / 12.0)       # spec: torque proportional to voltage
        self.delay_steps = int(round(rng.uniform(*R["delay_ms"]) / 1000.0 / m.opt.timestep))
        self.next_push = rng.uniform(*R["push_every_s"])
        # neck pose over its workspace
        for k in NECK:
            lo, hi = m.actuator_actrange[self.sim.aid[k]]
            self.sim.set_target(k, rng.uniform(lo, hi), 0.3)

    # ---- API ------------------------------------------------------------------------------
    def reset(self):
        self.sim.reset("ready")
        self._randomise()
        self.t = 0
        self.phase = 0.0
        self.last_action = np.zeros(len(LEG_JOINTS))
        self.pending = []                       # delayed targets
        self.cmd = np.array([self.rng.uniform(0, self.limits["speed_m_s"]["forward"]), 0.0, 0.0])   # vx, vy, yaw rate
        self.next_push = getattr(self, "next_push", 7.5)
        return self._obs()

    def _obs(self):
        d, m = self.sim.d, self.sim.m
        R = d.xmat[1].reshape(3, 3)
        gyro = d.sensor("gyro").data.copy()
        grav = R.T @ np.array([0, 0, -1.0])
        q = np.array([d.qpos[a] for a in self.qadr]) - self.default
        qd = np.array([d.qvel[a] for a in self.dof])
        contacts = np.array([float(any(f in (d.contact[k].geom1, d.contact[k].geom2) for k in range(d.ncon))) for f in self.feet])
        neck = np.array([self.sim.aq(k) for k in NECK])
        ph = np.array([math.sin(2 * math.pi * self.phase), math.cos(2 * math.pi * self.phase)])
        obs = np.concatenate([gyro, grav, self.cmd, q, qd, self.last_action, ph, contacts, neck])
        if self.randomise:          # sensor noise (levels are estimates; the spec gives none)
            obs[:3] += self.rng.normal(0, 0.02, 3)
            obs[9:19] += self.rng.normal(0, 0.005, 10)
            obs[19:29] += self.rng.normal(0, 0.05, 10)
        return obs.astype(np.float32)

    def reference_gait(self):
        """STAND-IN reference: knee and hip pitch oscillate in antiphase between the legs at 2 steps/s.
        To be replaced by the spec's parametric walk generator."""
        s = math.sin(2 * math.pi * self.phase)
        ref = np.zeros(10)
        ref[3] = 0.25 * max(s, 0)       # left knee extra flexion in swing
        ref[8] = 0.25 * max(-s, 0)
        ref[2] = 0.15 * max(s, 0)
        ref[7] = 0.15 * max(-s, 0)
        return ref

    def step(self, action):
        action = np.clip(np.asarray(action, float), -1, 1)
        target = self.default + self.action_scale * action
        sim, m, d = self.sim, self.sim.m, self.sim.d
        x0 = d.qpos[:2].copy()
        torque_sq = 0.0
        for i in range(self.substeps):
            self.pending.append(target)
            tgt = self.pending.pop(0) if len(self.pending) > self.delay_steps else self.pending[0]
            for j, name in enumerate(LEG_JOINTS):
                sim.set_target(name, tgt[j])
            sim.step()
            torque_sq += float(np.sum(d.actuator_force[self.act_ids] ** 2))
        self.t += 1
        self.phase = (self.phase + 2.0 / self.policy_hz / 2.0) % 1.0          # 2 steps a second = 1 gait cycle a second
        if self.randomise and self.t / self.policy_hz >= self.next_push:
            d.qvel[:2] += self.rng.normal(0, 0.15, 2)                          # push (magnitude an estimate)
            self.next_push += self.rng.uniform(*self.R["push_every_s"])
        R = d.xmat[1].reshape(3, 3)
        v_body = R.T @ d.qvel[:3]
        yaw_rate = d.qvel[5]
        q = np.array([d.qpos[a] for a in self.qadr]) - self.default
        terms = dict(
            track_lin=math.exp(-float(np.sum((v_body[:2] - self.cmd[:2]) ** 2)) / 0.01),
            track_yaw=0.5 * math.exp(-(yaw_rate - self.cmd[2]) ** 2 / 0.05),
            imitation=0.5 * math.exp(-float(np.sum((q - self.reference_gait()) ** 2)) / 0.1),
            torque=-1e-3 * torque_sq / self.substeps,
            action_rate=-0.05 * float(np.sum((action - self.last_action) ** 2)),
            alive=0.2,
        )
        reward = float(sum(terms.values()))
        self.last_action = action
        # termination: torso tilted more than 45 deg, centre of mass low, or anything but a sole on the floor
        tilt = math.degrees(math.acos(max(-1.0, min(1.0, R[2, 2]))))
        bad_contact = False
        for k in range(d.ncon):
            c = d.contact[k]
            if self.floor in (c.geom1, c.geom2):
                other = c.geom2 if c.geom1 == self.floor else c.geom1
                if other not in self.allowed_floor:
                    bad_contact = True
        terminated = tilt > 45 or d.subtree_com[1][2] < 0.12 or bad_contact
        truncated = self.t >= self.episode_steps
        info = dict(terms=terms, tilt_deg=tilt, pack_V=self.pack_V, delay_ms=self.delay_steps * m.opt.timestep * 1000,
                    displacement=(d.qpos[:2] - x0).tolist())
        return self._obs(), reward, terminated, truncated, info
