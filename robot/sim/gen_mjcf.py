#!/usr/bin/env python3
"""Generate MuJoCo models of Risha from design/spec.json.

    python gen_mjcf.py                          # models/risha_glide.xml  (design mass)
    python gen_mjcf.py --undercarriage wade     # models/risha_wade.xml
    python gen_mjcf.py --undercarriage wade --rig   # models/risha_wade_leg_rig.xml
    python gen_mjcf.py --all --check            # everything, with the model checks printed
    python gen_mjcf.py --print-mapping          # part -> link table (Markdown)

Every length, mass, joint origin, axis, range, speed cap, torque cap and colour is read
from spec.json at run time.  What is NOT in the spec (servo loop gains, reflected rotor
inertia, contact softness, friction of pads and plastics) is collected in the ASSUMED
dictionary below and is an estimate.

Frame: x forward, y left, z up, origin on the ground under the keel centre, as in the
spec.  The model is in SI units (m, kg, rad); spec millimetres and grams are converted.

The module is also imported by the experiments, which call build() with extra world
geometry (steps, a desk edge) instead of reading the XML files.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SPEC_PATH = HERE.parent / "design" / "spec.json"
MODELS = HERE / "models"
RAD = math.pi / 180.0

# ----------------------------------------------------------------------------------
# Assumptions that are not in spec.json.  All of them are estimates.
# ----------------------------------------------------------------------------------
ASSUMED = {
    # Servo loop.  Placeholders until the bench (BAM) fits exist; see README.
    "sts_kp_Nm_per_rad": 30.0,          # STS3215 position gain (estimate)
    "sts_kv_Nm_s_per_rad": 0.5,         # STS3215 derivative gain (estimate)
    "sts_armature_kgm2": 0.028,         # reflected rotor inertia (from memory of an open arm model; unverified)
    "sts_frictionloss_Nm": 0.05,        # dry friction at the output (estimate)
    "sts50_kp_Nm_per_rad": 50.0,        # STS3250 position gain (estimate)
    "sts50_kv_Nm_s_per_rad": 0.8,
    "sts50_no_load_rpm": 75.0,          # from the spec's verification note ("about 75 rpm", unverified)
    "xl_kp_Nm_per_rad": 4.0,            # XL330 position gain (estimate)
    "xl_kv_Nm_s_per_rad": 0.03,
    "xl_armature_kgm2": 0.0015,         # estimate
    "xl_frictionloss_Nm": 0.005,        # estimate
    "xl_stall_current_A": 1.47,         # maker's figure quoted in budgets.py (auditor's constant)
    # Hub motor speed loop (the spec says the loop is inside the motor; its gain is not known)
    "hub_kv_Nm_s_per_rad": 0.08,
    # Contact
    "rolling_resistance": 0.03,         # MASTER_SPEC 6.6: "3% rolling resistance" on a hard floor
    "pad_friction": 0.9,                # silicone pad on a desk (estimate)
    "plastic_friction": 0.35,           # PETG shell on a desk (estimate)
    "bill_tip_friction": 0.6,           # TPU tip (estimate)
    "sole_friction": 0.8,               # Wade TPU sole (estimate; training randomises 0.5-1.0)
    "contact_solref": (0.005, 1.0),     # contact time constant 5 ms, critically damped
    "bill_solref": (0.010, 1.0),        # softer: TPU 95A tip (estimate)
    # Revision B knock: physical tip stiffness estimates (order of magnitude; E x contact patch / depth).  The knock experiment sets
    # the bill contact's time constant from these and the effective mass at the tip.
    "tip_stiffness_tpu95a_N_m": 1.0e6,  # TPU 95A (E about 25 MPa), 6 x 20 mm patch, 3 mm deep (estimate)
    "tip_stiffness_soft_cap_N_m": 3.0e4,  # silicone cap Shore 30A (E about 1 MPa), 6 x 20 mm patch, 4 mm thick (estimate)
    "tip_dampratio": 0.5,               # lossy elastomer (estimate)
    "timestep_s": 0.001,
}

# Parts whose mass sits in a thin wall rather than through the volume
SHELL_PARTS = {"head_shell", "torso_shell", "glide_tub", "neck_sleeve", "pelvis_shroud"}
# Parts that are wheels (solid cylinder about y)
WHEEL_PARTS = {"hub_motor_left", "hub_motor_right", "tail_wheel"}


def load_spec(path: Path | str = SPEC_PATH) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# ----------------------------------------------------------------------------------
# Inertia helpers (SI units)
# ----------------------------------------------------------------------------------
def box_inertia(m, dims):
    a, b, c = dims
    return np.diag([m * (b * b + c * c) / 12.0, m * (a * a + c * c) / 12.0, m * (a * a + b * b) / 12.0])


def box_shell_inertia(m, dims):
    """Thin-walled closed box, uniform wall: six plates."""
    a, b, c = dims
    area = 2 * (a * b + b * c + a * c)
    inertia = np.zeros((3, 3))
    for axis, (u, v, w) in enumerate(((b, c, a), (a, c, b), (a, b, c))):
        # two plates normal to `axis`, size u x v, at +/- w/2
        mp = m * (u * v) / area
        dims_p = [0.0, 0.0, 0.0]
        others = [i for i in range(3) if i != axis]
        dims_p[others[0]], dims_p[others[1]] = (u, v)
        ip = box_inertia(mp, dims_p)
        d = np.zeros(3)
        d[axis] = w / 2.0
        shift = mp * (d @ d * np.eye(3) - np.outer(d, d))
        inertia += 2 * (ip + shift)
    return inertia


def cyl_y_inertia(m, radius, width):
    side = m * (3 * radius * radius + width * width) / 12.0
    return np.diag([side, 0.5 * m * radius * radius, side])


def part_inertia(part, mass_kg):
    dims = np.array(part["bbox_mm"], float) / 1000.0
    if part["name"] in WHEEL_PARTS:
        return cyl_y_inertia(mass_kg, dims[0] / 2.0, dims[1])
    if part["name"] in SHELL_PARTS:
        return box_shell_inertia(mass_kg, dims)
    return box_inertia(mass_kg, dims)


def rollup(items):
    """items: list of (mass_kg, pos_m (3,), inertia about own centre (3,3)).
    Returns mass, centre of mass, inertia about the centre of mass."""
    m = sum(i[0] for i in items)
    com = sum(i[0] * np.asarray(i[1], float) for i in items) / m
    inertia = np.zeros((3, 3))
    for mi, ri, ii in items:
        d = np.asarray(ri, float) - com
        inertia += ii + mi * (d @ d * np.eye(3) - np.outer(d, d))
    return m, com, inertia


# ----------------------------------------------------------------------------------
# Part -> link mapping
# ----------------------------------------------------------------------------------
def core_link_of(part):
    """Duck core (same for both undercarriages).  Returns [(link, fraction), ...]."""
    n, g = part["name"], part["group"]
    if n == "tail":
        return [("tail", 1.0)]
    if g == "torso":
        return [("torso", 1.0)]
    if n in ("neck_lower_link", "servo_N2_neck_elbow"):
        return [("neck_lower_link", 1.0)]
    if n in ("neck_upper_link", "servo_H1_head_yaw"):
        return [("neck_upper_link", 1.0)]
    if n in ("neck_sleeve", "neck_trunk_cable"):
        # the sleeve and trunk span both neck links: half rides on each
        return [("neck_lower_link", 0.5), ("neck_upper_link", 0.5)]
    if n == "servo_H2_head_pitch":
        return [("wrist", 1.0)]
    if n == "servo_H3_head_roll":
        return [("head_cradle", 1.0)]
    if n == "crest_lever_assembly":
        return [("crest", 1.0)]
    if g == "head":
        return [("head", 1.0)]
    raise KeyError("unmapped core part " + n)


def glide_link_of(part):
    n = part["name"]
    if n.startswith("swing_arm_"):
        return [(n, 1.0)]
    if n.startswith("hub_motor_"):
        return [("wheel_" + n.split("_")[-1], 1.0)]
    if n == "tail_wheel":
        return [("tail_wheel", 1.0)]
    return [("torso", 1.0)]


WADE_LEG_LINK = {
    "hip_yoke": "hip_yoke", "servo_hip_roll": "hip_yoke",
    "hip_cross": "hip_cross", "servo_hip_pitch": "hip_cross",
    "thigh": "thigh", "servo_knee": "thigh",
    "shank": "shank", "servo_ankle": "shank",
    "foot": "foot",
}


def wade_link_of(part):
    n = part["name"]
    for side in ("left", "right"):
        if n.endswith("_" + side):
            stem = n[: -len(side) - 1]
            if stem in WADE_LEG_LINK:
                return [(WADE_LEG_LINK[stem] + "_" + side, 1.0)]
            if stem == "servo_hip_yaw":
                return [("torso", 1.0)]      # yaw servo bodies lie in the pelvis
    if n == "joint_boots_x4":
        # four boots: knee boots ride on the thighs, ankle boots on the shanks
        return [("thigh_left", 0.25), ("thigh_right", 0.25), ("shank_left", 0.25), ("shank_right", 0.25)]
    return [("torso", 1.0)]                   # pelvis, battery, controller, harness, fasteners, shroud, rump rest


def joint_short(name):
    return name.split("_")[0]


# ----------------------------------------------------------------------------------
# Small geometry helpers
# ----------------------------------------------------------------------------------
def quat_y(deg):
    a = deg * RAD / 2.0
    return [math.cos(a), 0.0, math.sin(a), 0.0]


def quat_between(u, v):
    """Shortest rotation taking unit vector u to unit vector v."""
    u = np.asarray(u, float) / np.linalg.norm(u)
    v = np.asarray(v, float) / np.linalg.norm(v)
    c = float(u @ v)
    if c < -0.999999:
        axis = np.cross(u, [1.0, 0.0, 0.0])
        if np.linalg.norm(axis) < 1e-6:
            axis = np.cross(u, [0.0, 1.0, 0.0])
        axis /= np.linalg.norm(axis)
        return [0.0, *axis]
    axis = np.cross(u, v)
    q = np.array([1.0 + c, *axis])
    return list(q / np.linalg.norm(q))


def fmt(v, nd=6):
    if isinstance(v, (list, tuple, np.ndarray)):
        return " ".join(fmt(x, nd) for x in v)
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    s = ("%." + str(nd) + "f") % float(v)
    s = s.rstrip("0").rstrip(".") if "." in s else s
    return "0" if s in ("-0", "") else s


def hex_rgba(hexstr, alpha=1.0, scale=1.0):
    h = hexstr.lstrip("#")
    return [min(1.0, int(h[i:i + 2], 16) / 255.0 * scale) for i in (0, 2, 4)] + [alpha]


class Colours:
    def __init__(self, spec):
        self.by_name = {c["name"]: c["hex"] for c in spec["colours"]}

    def __call__(self, name, alpha=1.0, scale=1.0):
        return hex_rgba(self.by_name[name], alpha, scale)


# ----------------------------------------------------------------------------------
# Kinematics of the Glide poses (same construction as design/budgets.py)
# ----------------------------------------------------------------------------------
def glide_kinematics(spec):
    geom = spec["undercarriages"]["glide"]["geometry_mm"]
    tail = np.array(geom["tail_wheel_centre_xz"], float)
    hip = np.array(geom["hip_axis_xz"], float)
    arm = float(geom["arm_length"])
    rw = geom["wheel_diameter"] / 2.0

    def body_to_world(xz, th):
        d = np.asarray(xz, float) - tail
        c, s = math.cos(th), math.sin(th)
        return tail + np.array([d[0] * c - d[1] * s, d[0] * s + d[1] * c])

    def wheel_in_body(phi):
        return hip + arm * np.array([math.cos(phi), -math.sin(phi)])

    def solve_pitch(phi):
        lo, hi = -10 * RAD, 40 * RAD
        f = lambda th: body_to_world(wheel_in_body(phi), th)[1] - rw
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            if f(lo) * f(mid) <= 0:
                hi = mid
            else:
                lo = mid
        return 0.5 * (lo + hi)

    return dict(tail=tail, hip=hip, arm=arm, rw=rw, body_to_world=body_to_world,
                wheel_in_body=wheel_in_body, solve_pitch=solve_pitch)


# ----------------------------------------------------------------------------------
# Builder
# ----------------------------------------------------------------------------------
class Builder:
    def __init__(self, spec, undercarriage="glide", mass="design", contact="full",
                 floor=True, extra_world="", pack_voltage=None, rig=False, crest_deg=None):
        assert undercarriage in ("glide", "wade")
        assert mass in ("rollup", "design", "cap")
        assert contact in ("full", "centre")
        self.spec = spec
        self.uc = undercarriage
        self.mass_mode = mass
        self.contact = contact
        self.floor = floor
        self.extra_world = extra_world
        self.rig = rig
        self.col = Colours(spec)
        self.wade = spec["undercarriages"]["wade"]
        self.dz_core = 0.0
        if undercarriage == "wade":
            self.dz_core = self.wade["ready_stance_mm"]["keel_plane_z"] - spec["frame"]["keel_plane_z_mm"]
        # torque scales with pack voltage (spec assumption); default is the servo's rated 12 V
        self.vscale = 1.0 if pack_voltage is None else float(pack_voltage) / 12.0
        self.pack_voltage = 12.0 if pack_voltage is None else float(pack_voltage)
        self.bodies = {}      # name -> dict(parent, origin_mm, joint, geoms[], sites[], items[])
        self.order = []
        self.actuators = []   # dicts
        self.info = {}
        self._collect_parts()
        self._define_bodies()
        self._define_geoms()

    # ---- parts and masses -------------------------------------------------------
    def _collect_parts(self):
        spec = self.spec
        rows = []     # (part, pos_mm (3,), [(link, frac)], assembly)
        for p in spec["parts"]:
            if p["assembly"] == "core":
                pos = np.array(p["position_mm"], float) + np.array([0, 0, self.dz_core])
                rows.append((p, pos, core_link_of(p)))
            elif p["assembly"] == "glide" and self.uc == "glide":
                rows.append((p, np.array(p["position_mm"], float), glide_link_of(p)))
        if self.uc == "wade":
            for p in self.wade["parts"]:
                rows.append((p, np.array(p["position_mm"], float), wade_link_of(p)))
        self.part_rows = rows
        rollup_g = sum(r[0]["mass_g"] for r in rows)
        if self.uc == "glide":
            mr = spec["mass_rollup_g"]
            stated = dict(rollup=mr["rollup"], design=mr["design_mass"], cap=mr["hard_cap"])
        else:
            wm = self.wade["mass_g"]
            stated = dict(rollup=wm["rollup_with_duck"], design=wm["design_mass_with_duck"], cap=wm["hard_cap_with_duck"])
        assert abs(rollup_g - stated["rollup"]) < 0.51, "parts sum %.1f g, spec roll-up %.1f g" % (rollup_g, stated["rollup"])
        self.rollup_g = rollup_g
        self.stated_mass = stated
        self.mass_scale = stated[self.mass_mode] / rollup_g
        self.target_mass_g = stated[self.mass_mode]

    def link_items(self, link):
        """Inertial items (mass_kg, pos_m, inertia) of one link, contingency spread uniformly."""
        items = []
        for p, pos, links in self.part_rows:
            for ln, frac in links:
                if ln == link:
                    m = p["mass_g"] / 1000.0 * frac * self.mass_scale
                    items.append((m, pos / 1000.0, part_inertia(p, m)))
        if self.uc == "wade":
            # boots: put each quarter at its own joint instead of the part's mean position
            wj = {j["name"]: j for j in self.wade["joints"]}
            boots = next(p for p in self.wade["parts"] if p["name"] == "joint_boots_x4")
            for stem, jn in (("thigh", "knee"), ("shank", "ankle_pitch")):
                for side in ("left", "right"):
                    if link == "%s_%s" % (stem, side):
                        m = boots["mass_g"] / 4000.0 * self.mass_scale
                        # replace the item that was added at the mean position
                        items = [it for it in items if not (abs(it[0] - m) < 1e-12 and np.allclose(it[1], np.array(boots["position_mm"]) / 1000.0))]
                        items.append((m, np.array(wj["%s_%s" % (jn, side)]["origin_mm"], float) / 1000.0, part_inertia(boots, m) / 4.0))
        return items

    # ---- body tree --------------------------------------------------------------
    def add_body(self, name, parent, origin_mm, joint=None):
        self.bodies[name] = dict(parent=parent, origin=np.array(origin_mm, float), joint=joint, geoms=[], sites=[])
        self.order.append(name)

    def _servo_joint(self, j, cls, ref_deg, axis=None, rng=None):
        return dict(name=j["name"], type="hinge", axis=axis if axis is not None else j["axis"],
                    range_deg=rng if rng is not None else j["range_deg"], ref_deg=ref_deg, cls=cls,
                    continuous=bool(j.get("continuous")))

    def _define_bodies(self):
        spec = self.spec
        J = {joint_short(j["name"]): j for j in spec["joints"]}
        self.J = J
        act = {a["model"]: a for a in spec["actuators"]}
        for a in self.wade["actuators"]:
            act.setdefault(a["model"], a)
        self.act_models = act
        up = np.array([0, 0, self.dz_core])
        o = lambda k: np.array(J[k]["origin_mm"], float) + up

        # reference angles implied by the joint origins (the spec states them rounded)
        n1, n2, wr = o("N1"), o("N2"), o("H1")
        n1_ref = -math.degrees(math.atan2(n1[0] - n2[0], n2[2] - n1[2]))
        n2_ref = math.degrees(math.atan2(wr[0] - n2[0], wr[2] - n2[2])) - n1_ref
        # revision B: compare with the neutral S-pose stated in the joint table ('neutral S-pose is -13.3')
        stated = [float(re.search(r"neutral S-pose is ([-+\d.]+)", J[k]["zero"]).group(1)) for k in ("N1", "N2")]
        assert abs(n1_ref - stated[0]) < 0.5 and abs(n2_ref - stated[1]) < 0.5, (n1_ref, n2_ref, stated)
        self.ref = {"N1": n1_ref, "N2": n2_ref, "H1": 0.0, "H2": 0.0, "H3": 0.0, "T1": 0.0}
        crest_up = max(J["C1"]["range_deg"])
        self.crest_deg = crest_up

        root_origin = [0, 0, 0]
        self.add_body("torso", None, root_origin, joint=dict(name="root", type="free"))
        self.add_body("tail", "torso", o("T1"), self._servo_joint(J["T1"], "xl330", 0.0))
        self.add_body("neck_lower_link", "torso", n1, self._servo_joint(J["N1"], "sts3215", n1_ref))
        self.add_body("neck_upper_link", "neck_lower_link", n2, self._servo_joint(J["N2"], "sts3215", n2_ref))
        self.add_body("wrist", "neck_upper_link", wr, self._servo_joint(J["H1"], "xl330", 0.0))
        # H2: the spec gives axis (0,1,0) and "positive looks up".  With x forward and z up a
        # positive right-hand rotation about +y tips the bill down, so the axis is negated to keep
        # the stated sense and range (SPEC_ISSUES.md, item 1).
        # Revision B states the axis as (0, -1, 0) so that the right-hand rule gives 'positive looks up';
        # the model uses the spec axis as written.
        h2_axis = list(J["H2"]["axis"])
        self.add_body("head_cradle", "wrist", o("H2"), self._servo_joint(J["H2"], "xl330", 0.0, axis=h2_axis))
        self.add_body("head", "head_cradle", o("H3"), self._servo_joint(J["H3"], "xl330", 0.0))
        self.add_body("crest", "head", o("C1"), None)    # manual lever: no degree of freedom in the model

        sts = act["Feetech STS3215 12 V"]
        xl = act["Dynamixel XL330-M288-T"]
        xl_cap = J["H2"]["current_cap_A"] / ASSUMED["xl_stall_current_A"] * xl["stall_torque_Nm"]
        lim = spec["safety_limits"]["joint_speed_deg_s"]
        for k in ("N1", "N2"):
            self._add_servo(J[k]["name"], k, "sts3215", sts["stall_torque_Nm"] * J[k]["torque_cap_fraction"] * self.vscale,
                            lim[k], J[k]["range_deg"])
        for k in ("H1", "H2", "H3", "T1"):
            self._add_servo(J[k]["name"], k, "xl330", xl_cap, lim[k], J[k]["range_deg"])

        if self.uc == "glide":
            hubm = [a for a in spec["actuators"] if "hub motor" in a["model"]][0]
            for side, k, kw in (("left", "HL", "DL"), ("right", "HR", "DR")):
                hip, wheel = o(k), o(kw)
                ref = -math.degrees(math.atan2(wheel[2] - hip[2], wheel[0] - hip[0]))
                assert abs(ref - J[k]["poses_deg"]["seated_float"]) < 0.3, ref
                self.ref[k] = ref
                self.add_body("swing_arm_" + side, "torso", hip, self._servo_joint(J[k], "sts3215", ref))
                self.add_body("wheel_" + side, "swing_arm_" + side, wheel, self._servo_joint(J[kw], "hub", 0.0))
                self._add_servo(J[k]["name"], k, "sts3215", sts["stall_torque_Nm"] * J[k]["torque_cap_fraction"] * self.vscale,
                                lim["hips"], J[k]["range_deg"])
            for kw in ("DL", "DR"):
                self.actuators.append(dict(kind="velocity", name=kw, joint=J[kw]["name"], kv=ASSUMED["hub_kv_Nm_s_per_rad"],
                                           force=hubm["stall_torque_Nm"], vmax=hubm["no_load_rpm"] * 2 * math.pi / 60.0))
            # tail wheel: the spec joint is a hinge about y on an omni wheel.  A ball joint carrying a
            # sphere gives the same contact behaviour (free roll forward, free roll sideways) with no
            # gimbal problem; see README "tail wheel".
            self.add_body("tail_wheel", "torso", o("TW"), dict(name=J["TW"]["name"], type="ball", cls="tailball"))
        else:
            self._define_wade_bodies()

    def _add_servo(self, joint_name, short, cls, force, speed_deg_s, range_deg, clamp_deg=2.0):
        """Position servo whose setpoint is rate-limited: MuJoCo <intvelocity>.  ctrl is the setpoint
        speed (rad/s, clamped to the spec speed cap), the activation is the setpoint (clamped to the
        joint range less 2 degrees, the spine's clamp), the force is clamped to stall x cap."""
        kp = {"sts3215": ASSUMED["sts_kp_Nm_per_rad"], "sts3250": ASSUMED["sts50_kp_Nm_per_rad"], "xl330": ASSUMED["xl_kp_Nm_per_rad"]}[cls]
        kv = {"sts3215": ASSUMED["sts_kv_Nm_s_per_rad"], "sts3250": ASSUMED["sts50_kv_Nm_s_per_rad"], "xl330": ASSUMED["xl_kv_Nm_s_per_rad"]}[cls]
        lo, hi = sorted(range_deg)
        self.actuators.append(dict(kind="intvelocity", name=short, joint=joint_name, kp=kp, kv=kv, force=force,
                                   vmax=speed_deg_s * RAD, actrange=[(lo + clamp_deg) * RAD, (hi - clamp_deg) * RAD]))

    def _define_wade_bodies(self):
        W = self.wade
        wj = {j["name"]: j for j in W["joints"]}
        sts = self.act_models["Feetech STS3215 12 V"]
        s50 = self.act_models["Feetech STS3250"]
        cap = W["limits"]["leg_torque_cap_fraction"]
        v15 = [a for a in self.spec["actuators"] if a["model"].startswith("Feetech STS3215")][0]["no_load_rpm"] * 6.0
        v50 = ASSUMED["sts50_no_load_rpm"] * 6.0
        m = re.search(r"about (\d+) rpm", s50.get("verification_note", ""))
        if m:
            v50 = float(m.group(1)) * 6.0
        for side, sgn in (("left", 1), ("right", -1)):
            g = lambda stem: wj["%s_%s" % (stem, side)]
            oy, orr, op, ok, oa = (np.array(g(s)["origin_mm"], float) for s in ("hip_yaw", "hip_roll", "hip_pitch", "knee", "ankle_pitch"))
            thigh_fwd = math.degrees(math.atan2(ok[0] - op[0], op[2] - ok[2]))        # thigh ahead of straight down
            shank_fwd = math.degrees(math.atan2(ok[0] - oa[0], ok[2] - oa[2]))        # shank top ahead of the ankle
            knee_ref = thigh_fwd + shank_fwd
            # yaw and roll: the spec gives both legs the same range about the same axis, which is not
            # mirror-symmetric.  The right leg's range is mirrored here (SPEC_ISSUES.md, item 4).
            # Revision B states the right leg's yaw and roll ranges mirrored in the spec; check, then use as written.
            mir = lambda r: r
            if sgn < 0:
                for stem in ("hip_yaw", "hip_roll"):
                    l, r_ = wj[stem + "_left"]["range_deg"], g(stem)["range_deg"]
                    assert [-l[1], -l[0]] == list(r_), (stem, l, r_)
            # hip pitch: range -45..95 only makes sense with flexion (thigh forward) positive, which is a
            # rotation about -y (SPEC_ISSUES.md, item 3).  Knee and ankle are right-handed about +y.
            hp_axis = list(g("hip_pitch")["axis"])      # revision B: (0, -1, 0), flexion positive
            assert hp_axis == [0, -1, 0], hp_axis
            self.ref["hip_yaw_" + side] = 0.0
            self.ref["hip_roll_" + side] = 0.0
            self.ref["hip_pitch_" + side] = thigh_fwd
            self.ref["knee_" + side] = knee_ref
            self.ref["ankle_pitch_" + side] = -shank_fwd
            self.add_body("hip_yoke_" + side, "torso", oy, self._servo_joint(g("hip_yaw"), "sts3215", 0.0, rng=mir(g("hip_yaw")["range_deg"])))
            self.add_body("hip_cross_" + side, "hip_yoke_" + side, orr, self._servo_joint(g("hip_roll"), "sts3250", 0.0, rng=mir(g("hip_roll")["range_deg"])))
            self.add_body("thigh_" + side, "hip_cross_" + side, op, self._servo_joint(g("hip_pitch"), "sts3250", thigh_fwd, axis=hp_axis))
            self.add_body("shank_" + side, "thigh_" + side, ok, self._servo_joint(g("knee"), "sts3250", knee_ref))
            self.add_body("foot_" + side, "shank_" + side, oa, self._servo_joint(g("ankle_pitch"), "sts3215", -shank_fwd))
            for stem, cls, a, vmax in (("hip_yaw", "sts3215", sts, v15), ("hip_roll", "sts3250", s50, v50), ("hip_pitch", "sts3250", s50, v50),
                                       ("knee", "sts3250", s50, v50), ("ankle_pitch", "sts3215", sts, v15)):
                name = "%s_%s" % (stem, side)
                rng = self.bodies[{"hip_yaw": "hip_yoke_", "hip_roll": "hip_cross_", "hip_pitch": "thigh_", "knee": "shank_", "ankle_pitch": "foot_"}[stem] + side]["joint"]["range_deg"]
                self._add_servo(name, name, cls, a["stall_torque_Nm"] * cap * self.vscale, vmax, rng, clamp_deg=0.0)

    # ---- geoms ------------------------------------------------------------------
    def geom(self, body, gtype, name, rgba, cls="col", pos=None, size=None, fromto=None, quat=None, **extra):
        """Positions in spec millimetres (world, reference pose); converted to the body frame."""
        o = self.bodies[body]["origin"]
        g = dict(type=gtype, name=name, rgba=rgba, cls=cls, extra=extra)
        if pos is not None:
            g["pos"] = (np.array(pos, float) - o) / 1000.0
        if fromto is not None:
            ft = np.array(fromto, float).reshape(2, 3) - o
            g["fromto"] = (ft / 1000.0).reshape(-1)
        if size is not None:
            g["size"] = np.atleast_1d(np.array(size, float)) / 1000.0
        if quat is not None:
            g["quat"] = quat
        self.bodies[body]["geoms"].append(g)

    def site(self, body, name, pos, quat=None, size=3.0, rgba=(1, 0, 0, 0)):
        o = self.bodies[body]["origin"]
        self.bodies[body]["sites"].append(dict(name=name, pos=(np.array(pos, float) - o) / 1000.0, quat=quat, size=size / 1000.0, rgba=rgba))

    def _define_geoms(self):
        c = self.col
        up = np.array([0, 0, self.dz_core])
        lime, oat, saffron, basalt, soot = c("Limestone"), c("Oat"), c("Saffron"), c("Basalt"), c("Soot")
        J = self.J
        o = lambda k: np.array(J[k]["origin_mm"], float) + up
        part = {p["name"]: p for p in self.spec["parts"]}
        P = lambda n: np.array(part[n]["position_mm"], float) + (up if part[n]["assembly"] == "core" else 0)
        B = lambda n: np.array(part[n]["bbox_mm"], float)
        lm = {l["feature"]: l for l in self.spec["landmarks"]}

        # ---- duck core: torso shell ------------------------------------------------
        ts_c, ts_b = P("torso_shell"), B("torso_shell")
        # one rounded loaf; it reaches 14 mm below the keel plane so that it meets the hull band (or the Wade pelvis)
        self.geom("torso", "ellipsoid", "torso_shell", lime, pos=ts_c + [0, 0, -7], size=[ts_b[0] / 2, ts_b[1] / 2, ts_b[2] / 2 + 7])
        # chest swelling up to the neck collar
        self.geom("torso", "sphere", "chest", lime, pos=o("N1") + [-4, 0, -22], size=[30])
        # wing strakes (fixed) with the speculum light strips
        for sgn, side in ((1, "left"), (-1, "right")):
            self.geom("torso", "ellipsoid", "wing_" + side, c("Limestone", scale=0.93), cls="vis", pos=[-19, sgn * 63, 94 + up[2]], size=[41, 6.5, 24])
            self.geom("torso", "box", "speculum_" + side, c("Teal"), cls="vis", pos=[-40, sgn * 68.4, 82.5 + up[2]], size=[18, 1.2, 4.5], material="glow_teal")
        sb = next(cp for cp in self.spec["controls_and_ports"] if cp["item"].lower().startswith("stop"))
        sbp = np.array(sb.get("position_mm", [-55, 0, 129]), float) + up
        self.geom("torso", "sphere", "stop_button", saffron, cls="vis", pos=sbp - [0, 0, 6], size=[6])
        # ---- tail --------------------------------------------------------------------
        tl = P("tail")
        self.geom("tail", "box", "tail", lime, pos=tl, size=[24, 21, 4], quat=quat_y(30.0))
        # ---- neck --------------------------------------------------------------------
        self.geom("neck_lower_link", "capsule", "neck_lower", oat, fromto=[*o("N1"), *o("N2")], size=[21])
        self.geom("neck_upper_link", "capsule", "neck_upper", oat, fromto=[*o("N2"), *o("H1")], size=[20])
        # ---- head --------------------------------------------------------------------
        hs_c, hs_b = P("head_shell"), B("head_shell")
        self.geom("head", "ellipsoid", "head_shell", lime, pos=hs_c, size=hs_b / 2)
        bl_c, bl_b = P("bill"), B("bill")
        tip_x = bl_c[0] + bl_b[0] / 2
        self.bill_tip = np.array([tip_x, 0, bl_c[2]])
        self.geom("head", "ellipsoid", "bill", saffron, cls="bill", pos=[tip_x - 23, 0, bl_c[2]], size=[23, bl_b[1] / 2, bl_b[2] / 2])
        for sgn, side in ((1, "left"), (-1, "right")):
            ec = np.array([58, sgn * 42, 251]) + up              # landmark "Eyes (2)"
            axis = np.array([math.cos(40 * RAD) * math.cos(5 * RAD), sgn * math.sin(40 * RAD) * math.cos(5 * RAD), math.sin(5 * RAD)])
            self.geom("head", "ellipsoid", "eye_" + side, c("Gloss black"), cls="vis", pos=ec, size=[9, 20, 20], quat=quat_between([1, 0, 0], axis), material="gloss")
            self.geom("head", "cylinder", "iris_" + side, c("Amber"), cls="vis", pos=ec + axis * 8.3, size=[11, 0.6], quat=quat_between([0, 0, 1], axis))
            self.geom("head", "cylinder", "pupil_" + side, c("Gloss black"), cls="vis", pos=ec + axis * 8.9, size=[7, 0.6], quat=quat_between([0, 0, 1], axis))
        # crest (revision B): blade length and crown reference line from the joint table; 'up' detent
        piv = o("C1")
        c1 = J["C1"]
        length, half_t = float(c1["blade_mm"]["length_pivot_to_tip"]), c1["blade_mm"]["height_root"] / 2.0
        elev = c1["detents_deg"]["up"] - c1["crown_reference_deg_below_horizontal"]
        top = piv[2] + length * math.sin(elev * RAD)
        mid = piv + 0.5 * length * np.array([-math.cos(elev * RAD), 0, math.sin(elev * RAD)])
        self.geom("crest", "box", "crest", saffron, pos=mid, size=[length / 2, 2.5, half_t], quat=quat_y(elev))

        # ---- sites -------------------------------------------------------------------
        sens = {s["name"]: s for s in self.spec["sensors"]}
        self.site("torso", "imu", np.array(sens["imu"]["position_mm"], float) + up)
        self.site("torso", "collar", o("N1"))
        self.site("torso", "keel_centre", [0, 0, self.spec["frame"]["keel_plane_z_mm"] + up[2]])
        self.site("head", "bill_tip", self.bill_tip)
        self.site("head", "camera", np.array(sens["camera"]["position_mm"], float) + up)
        self.site("crest", "crest_tip", [piv[0] - length * math.cos(elev * RAD), 0, top])

        if self.uc == "glide":
            self._glide_geoms()
        else:
            self._wade_geoms()

    def _glide_geoms(self):
        c = self.col
        basalt, soot = c("Basalt"), c("Soot")
        part = {p["name"]: p for p in self.spec["parts"]}
        P = lambda n: np.array(part[n]["position_mm"], float)
        B = lambda n: np.array(part[n]["bbox_mm"], float)
        J = self.J
        geo = self.spec["undercarriages"]["glide"]["geometry_mm"]
        tub_c, tub_b = P("glide_tub"), B("glide_tub")
        z0, z1 = tub_c[2] - tub_b[2] / 2, tub_c[2] + tub_b[2] / 2          # 6 .. 44
        # hull band: a keel box the full length (narrow enough to pass between the wheels) plus a
        # round midsection of the full beam (boat plan: widest just aft of the keel centre)
        self.geom("torso", "box", "hull_keel", basalt, pos=[tub_c[0], 0, tub_c[2]], size=[tub_b[0] / 2, 50, tub_b[2] / 2])
        self.geom("torso", "cylinder", "hull_mid", basalt, pos=[-5, 0, tub_c[2]], size=[tub_b[1] / 2, tub_b[2] / 2])
        bs_c, bs_b = P("bow_skirt_bumper"), B("bow_skirt_bumper")
        self.geom("torso", "box", "bow_skirt", c("Basalt", scale=1.25), pos=bs_c, size=[bs_b[0] / 2, 52, bs_b[2] / 2])
        for sgn, side in ((1, "left"), (-1, "right")):
            f_c, f_b = P("fender_" + side), B("fender_" + side)
            top = f_c[2] + f_b[2] / 2                                      # 78
            # arch over the wheel: the upper slab only, so the wheel shows below it
            self.geom("torso", "box", "fender_" + side, basalt, pos=[f_c[0], f_c[1], (top + z1) / 2], size=[f_b[0] / 2, f_b[1] / 2, (top - z1) / 2])
            px, py = geo["front_pads_xy"][0 if sgn > 0 else 1]
            pad = part["front_pad_" + side]
            r_pad = pad["bbox_mm"][0] / 2.0 if self.contact == "full" else 1.5
            self.geom("torso", "cylinder", "pad_" + side, soot, cls="pad", pos=[px, py, pad["bbox_mm"][2] / 2.0], size=[r_pad, pad["bbox_mm"][2] / 2.0])
        # stern skeg: upper fairing and a raked underside (6 mm at the front, 22 mm at the rear)
        sk_c, sk_b = P("stern_skeg"), B("stern_skeg")
        rake_front, rake_rear = sorted(part["stern_skeg"]["raked_bottom_mm"])[0], sorted(part["stern_skeg"]["raked_bottom_mm"])[1]
        x_f, x_r = sk_c[0] + sk_b[0] / 2, sk_c[0] - sk_b[0] / 2
        sk_top = sk_c[2] + sk_b[2] / 2
        self.geom("torso", "box", "skeg_upper", basalt, pos=[sk_c[0], 0, (sk_top + rake_rear + 8) / 2], size=[sk_b[0] / 2, sk_b[1] / 2, (sk_top - rake_rear - 8) / 2])
        rake = math.degrees(math.atan2(rake_rear - rake_front, x_f - x_r))
        slab_t = 8.0
        mid = np.array([(x_f + x_r) / 2, 0, (rake_front + rake_rear) / 2]) + slab_t * np.array([math.sin(rake * RAD), 0, math.cos(rake * RAD)])
        self.geom("torso", "box", "skeg_rake", basalt, pos=mid, size=[0.5 * math.hypot(x_f - x_r, rake_rear - rake_front), sk_b[1] / 2, slab_t], quat=quat_y(rake))
        # ---- swing arms, wheels ------------------------------------------------------
        r_w, w_w = geo["wheel_diameter"] / 2.0, geo["wheel_width"]
        half_w = w_w / 2.0 if self.contact == "full" else 1.0
        rr = ASSUMED["rolling_resistance"]
        for sgn, side, k, kw in ((1, "left", "HL", "DL"), (-1, "right", "HR", "DR")):
            hip, wc = np.array(J[k]["origin_mm"], float), np.array(J[kw]["origin_mm"], float)
            self.geom("swing_arm_" + side, "capsule", "arm_" + side, basalt, cls="vis", fromto=[*hip, wc[0], hip[1], wc[2]], size=[6])
            self.geom("wheel_" + side, "cylinder", "tyre_" + side, soot, cls="tyre",
                      fromto=[wc[0], wc[1] - half_w, wc[2], wc[0], wc[1] + half_w, wc[2]], size=[r_w],
                      friction=[self.spec["torque_checks"]["wheels"]["assumed_tyre_friction"], 0.002, rr * r_w / 1000.0])
            if self.contact != "full":   # keep the look of the full tyre
                self.geom("wheel_" + side, "cylinder", "tyre_vis_" + side, soot, cls="vis",
                          fromto=[wc[0], wc[1] - w_w / 2, wc[2], wc[0], wc[1] + w_w / 2, wc[2]], size=[r_w - 0.2])
            face = wc[1] + sgn * (w_w / 2 + 0.4)
            self.geom("wheel_" + side, "cylinder", "hub_" + side, c("Basalt", scale=1.6), cls="vis",
                      fromto=[wc[0], face - sgn * 1.0, wc[2], wc[0], face, wc[2]], size=[22])
            self.geom("wheel_" + side, "cylinder", "hubmark_" + side, c("Oat"), cls="vis",
                      fromto=[wc[0] + 13, face - sgn * 0.6, wc[2], wc[0] + 13, face + sgn * 0.4, wc[2]], size=[4.5])
        tw = np.array(J["TW"]["origin_mm"], float)
        r_t = geo["tail_wheel_diameter"] / 2.0
        self.geom("tail_wheel", "sphere", "tail_roller", soot, cls="tailroller", pos=tw, size=[r_t],
                  friction=[self.spec["torque_checks"]["wheels"]["assumed_tyre_friction"], 0.0005, rr * r_t / 1000.0])
        # ---- cliff sensor sites (z axis pointing down, for rangefinders) ---------------
        for s in self.spec["sensors"]:
            if s["name"].startswith("cliff_"):
                self.site("torso", s["name"], s["position_mm"], quat=[0, 1, 0, 0])
        dsens = next(s for s in self.spec["sensors"] if s["name"].startswith("depth"))
        self.site("torso", "depth", dsens["position_mm"])
        # revision B: the depth sensor's zones as rays (8 rows across the vertical field, the 4 central columns),
        # pointing out of the chest window tilted down by the stated angle.  Field of view from the spec (assumed figures).
        self.depth_rays = []
        tilt = float(re.search(r"tilted (\d+) degrees down", dsens.get("note", "")).group(1)) if "tilted" in dsens.get("note", "") else 25.0
        fv = dsens.get("fov_deg", {"horizontal": 45, "vertical": 45})
        for r in range(8):
            dep = tilt + fv["vertical"] * (r - 3.5) / 8.0
            for cidx, c in enumerate(range(2, 6)):
                az = fv["horizontal"] * (c - 3.5) / 8.0
                d = np.array([math.cos(dep * RAD) * math.cos(az * RAD), math.cos(dep * RAD) * math.sin(az * RAD), -math.sin(dep * RAD)])
                nm = "depth_r%d_c%d" % (r, cidx)
                self.site("torso", nm, dsens["position_mm"], quat=quat_between([0, 0, 1], d))
                self.depth_rays.append(dict(name=nm, row=r, col=cidx, depression_deg=dep, azimuth_deg=az))

    def _wade_geoms(self):
        c = self.col
        basalt, soot, oat, saffron = c("Basalt"), c("Soot"), c("Oat"), c("Saffron")
        wp = {p["name"]: p for p in self.wade["parts"]}
        P = lambda n: np.array(wp[n]["position_mm"], float)
        B = lambda n: np.array(wp[n]["bbox_mm"], float)
        wj = {j["name"]: j for j in self.wade["joints"]}
        L = self.wade["links_mm"]
        sh_c, sh_b = P("pelvis_shroud"), B("pelvis_shroud")
        keel_z = self.wade["ready_stance_mm"]["keel_plane_z"]
        self.geom("torso", "box", "pelvis", basalt, pos=[sh_c[0], 0, (keel_z + sh_c[2] - sh_b[2] / 2) / 2],
                  size=[sh_b[0] / 2, self.wade["envelope_with_duck_mm"]["width"] / 2 - 15, (keel_z - (sh_c[2] - sh_b[2] / 2)) / 2])
        rr_c, rr_b = P("rump_rest_with_contacts"), B("rump_rest_with_contacts")
        self.geom("torso", "box", "rump_rest", basalt, pos=rr_c, size=rr_b / 2)
        for sgn, side in ((1, "left"), (-1, "right")):
            g = lambda stem: np.array(wj["%s_%s" % (stem, side)]["origin_mm"], float)
            oy, op, ok, oa = g("hip_yaw"), g("hip_pitch"), g("knee"), g("ankle_pitch")
            self.geom("hip_yoke_" + side, "cylinder", "yoke_" + side, basalt, cls="vis", fromto=[*oy, op[0], op[1], op[2] + 8], size=[13])
            self.geom("hip_cross_" + side, "sphere", "hipball_" + side, c("Basalt", scale=1.4), cls="vis", pos=op, size=[15])
            self.geom("thigh_" + side, "capsule", "thigh_" + side, basalt, fromto=[*op, *ok], size=[11])
            self.geom("thigh_" + side, "sphere", "kneeboot_" + side, oat, cls="vis", pos=ok, size=[16])
            self.geom("shank_" + side, "capsule", "shank_" + side, basalt, fromto=[*ok, *oa], size=[10])
            self.geom("shank_" + side, "sphere", "ankleboot_" + side, oat, cls="vis", pos=oa, size=[14])
            ft_b = B("foot_" + side)
            xc = oa[0] + (L["ankle_to_toe"] - L["ankle_to_heel"]) / 2.0
            self.geom("foot_" + side, "box", "sole_" + side, saffron, cls="sole", pos=[xc, oa[1], ft_b[2] / 2], size=[L["foot_length"] / 2, L["foot_width"] / 2, ft_b[2] / 2])
            self.geom("foot_" + side, "capsule", "ankle_post_" + side, basalt, cls="vis", fromto=[oa[0], oa[1], ft_b[2], *oa], size=[8])
            self.site("foot_" + side, "toe_" + side, [oa[0] + L["ankle_to_toe"], oa[1], 0])
            self.site("foot_" + side, "heel_" + side, [oa[0] - L["ankle_to_heel"], oa[1], 0])
            self.site("foot_" + side, "sole_centre_" + side, [xc, oa[1], 0])

    # ---- XML ----------------------------------------------------------------------
    def xml(self, keyframes=None):
        A = ASSUMED
        root = ET.Element("mujoco", model="risha_%s%s" % (self.uc, "_leg_rig" if self.rig else ""))
        root.append(ET.Comment(" Generated by sim/gen_mjcf.py from design/spec.json (%s, mass = %s, %.0f g). Do not edit by hand. "
                               % (self.uc, self.mass_mode, self.target_mass_g)))
        ET.SubElement(root, "compiler", angle="radian", autolimits="true")
        ET.SubElement(root, "option", timestep=fmt(A["timestep_s"]), integrator="implicitfast", cone="elliptic", impratio="10",
                      gravity="0 0 -%s" % fmt(self.spec["torque_checks"]["gravity"]))
        ET.SubElement(root, "size", memory="20M")
        vis = ET.SubElement(root, "visual")
        ET.SubElement(vis, "global", offwidth="1280", offheight="720", azimuth="130", elevation="-18")
        ET.SubElement(vis, "quality", shadowsize="4096", offsamples="8")
        ET.SubElement(vis, "headlight", ambient="0.42 0.42 0.42", diffuse="0.35 0.35 0.35", specular="0 0 0")
        ET.SubElement(vis, "map", znear="0.01", shadowclip="1.5", shadowscale="0.6")
        ET.SubElement(vis, "rgba", haze="0.93 0.93 0.92 1")
        ET.SubElement(root, "statistic", extent="0.55" if self.uc == "glide" else "0.8", center="0 0 %s" % ("0.13" if self.uc == "glide" else "0.22"))

        asset = ET.SubElement(root, "asset")
        ET.SubElement(asset, "texture", type="skybox", builtin="gradient", rgb1="0.96 0.96 0.95", rgb2="0.80 0.82 0.84", width="256", height="1536")
        ET.SubElement(asset, "texture", name="desk", type="2d", builtin="checker", rgb1="0.80 0.72 0.60", rgb2="0.785 0.705 0.585", width="256", height="256")
        ET.SubElement(asset, "material", name="desk", texture="desk", texrepeat="6 6", texuniform="true", reflectance="0.0", specular="0.1", shininess="0.2")
        ET.SubElement(asset, "material", name="matte", specular="0.15", shininess="0.2")
        ET.SubElement(asset, "material", name="gloss", specular="0.9", shininess="0.9", reflectance="0.15")
        ET.SubElement(asset, "material", name="glow_teal", emission="0.6", specular="0.2")

        default = ET.SubElement(root, "default")
        sr = fmt(A["contact_solref"])
        ET.SubElement(default, "geom", contype="1", conaffinity="0", priority="1", condim="3", group="1", material="matte",
                      friction=fmt([A["plastic_friction"], 0.002, 0.0001]), solref=sr)
        ET.SubElement(default, "site", group="4", size="0.003")
        ET.SubElement(default, "joint", limited="auto")
        for cls, attrs in (
            ("vis", dict(contype="0", conaffinity="0", group="2")),
            ("col", dict()),
            ("pad", dict(friction=fmt([A["pad_friction"], 0.002, 0.0001]))),
            ("bill", dict(friction=fmt([A["bill_tip_friction"], 0.002, 0.0001]), solref=fmt(A["bill_solref"]))),
            ("tyre", dict(condim="6")),
            # condim 3 (no rolling friction): with condim 6 the free-rolling ball chattered on and off the floor
            ("tailroller", dict(condim="3")),
            ("sole", dict(friction=fmt([A["sole_friction"], 0.005, 0.0001]))),
            ("world", dict(contype="0", conaffinity="1", priority="0", group="0", friction="1 0.005 0.0001")),
        ):
            d = ET.SubElement(default, "default", **{"class": cls})
            ET.SubElement(d, "geom", **attrs)
        sts = self.act_models["Feetech STS3215 12 V"]
        xl = self.act_models["Dynamixel XL330-M288-T"]
        s50 = self.act_models["Feetech STS3250"]
        sts_nl = [a for a in self.spec["actuators"] if a["model"].startswith("Feetech STS3215")][0]["no_load_rpm"] * 2 * math.pi / 60
        jdef = {
            # viscous term = stall torque / no-load speed: the straight-line torque-speed curve of the motor
            "sts3215": dict(armature=fmt(A["sts_armature_kgm2"]), damping=fmt(sts["stall_torque_Nm"] / sts_nl, 4), frictionloss=fmt(A["sts_frictionloss_Nm"])),
            "sts3250": dict(armature=fmt(A["sts_armature_kgm2"]), damping=fmt(s50["stall_torque_Nm"] / (A["sts50_no_load_rpm"] * 2 * math.pi / 60), 4), frictionloss=fmt(A["sts_frictionloss_Nm"])),
            "xl330": dict(armature=fmt(A["xl_armature_kgm2"]), damping=fmt(xl["stall_torque_Nm"] / (xl["no_load_rpm"] * 2 * math.pi / 60), 4), frictionloss=fmt(A["xl_frictionloss_Nm"])),
            "hub": dict(damping="0.0002"),
            "tailball": dict(damping="0.00002"),
        }
        self.joint_defaults = jdef
        for cls, attrs in jdef.items():
            d = ET.SubElement(default, "default", **{"class": cls})
            ET.SubElement(d, "joint", **attrs)

        world = ET.SubElement(root, "worldbody")
        ET.SubElement(world, "light", name="key", pos="0.6 -0.9 1.6", dir="-0.35 0.5 -1", diffuse="0.55 0.55 0.53", specular="0.15 0.15 0.15", castshadow="true", directional="true")
        ET.SubElement(world, "light", name="fill", pos="-0.8 0.8 1.2", dir="0.5 -0.5 -1", diffuse="0.22 0.22 0.24", specular="0 0 0", castshadow="false", directional="true")
        if self.floor:
            ET.SubElement(world, "geom", name="floor", type="plane", size="0 0 0.05", material="desk", **{"class": "world"})
        if self.extra_world:
            for el in ET.fromstring("<w>" + self.extra_world + "</w>"):
                world.append(el)

        elems = {}
        if self.rig:
            self._rig_tree(world, elems)
        else:
            for name in self.order:
                b = self.bodies[name]
                parent_el = world if b["parent"] is None else elems[b["parent"]]
                po = np.zeros(3) if b["parent"] is None else self.bodies[b["parent"]]["origin"]
                el = ET.SubElement(parent_el, "body", name=name, pos=fmt((b["origin"] - po) / 1000.0))
                elems[name] = el
                self._fill_body(el, name)

        act = ET.SubElement(root, "actuator")
        used_joints = {b["joint"]["name"] for n, b in self.bodies.items() if b["joint"] and (not self.rig or n in self.rig_bodies)}
        self.emitted_actuators = []
        for a in self.actuators:
            if a["joint"] not in used_joints:
                continue
            self.emitted_actuators.append(a)
            if a["kind"] == "intvelocity":
                ET.SubElement(act, "intvelocity", name=a["name"], joint=a["joint"], kp=fmt(a["kp"]), kv=fmt(a["kv"]),
                              actrange=fmt(a["actrange"]), ctrlrange=fmt([-a["vmax"], a["vmax"]]), forcerange=fmt([-a["force"], a["force"]]))
            else:
                ET.SubElement(act, "velocity", name=a["name"], joint=a["joint"], kv=fmt(a["kv"]),
                              ctrlrange=fmt([-a["vmax"], a["vmax"]]), forcerange=fmt([-a["force"], a["force"]]))

        sensor = ET.SubElement(root, "sensor")
        if not self.rig:
            ET.SubElement(sensor, "gyro", name="gyro", site="imu")
            ET.SubElement(sensor, "accelerometer", name="accel", site="imu")
            ET.SubElement(sensor, "framequat", name="imu_quat", objtype="site", objname="imu")
            if self.uc == "glide":
                for s in self.spec["sensors"]:
                    if s["name"].startswith("cliff_"):
                        ET.SubElement(sensor, "rangefinder", name=s["name"], site=s["name"])
                for r in getattr(self, "depth_rays", []):
                    ET.SubElement(sensor, "rangefinder", name=r["name"], site=r["name"])
        for a in self.emitted_actuators:
            ET.SubElement(sensor, "actuatorfrc", name="frc_" + a["name"], actuator=a["name"])

        if keyframes:
            kf = ET.SubElement(root, "keyframe")
            for k in keyframes:
                ET.SubElement(kf, "key", name=k["name"], qpos=fmt(k["qpos"], 7), act=fmt(k["act"], 7), ctrl=fmt(k["ctrl"], 7))
        ET.indent(root, space="  ")
        return ET.tostring(root, encoding="unicode") + "\n"

    def _fill_body(self, el, name, extra_items=None):
        b = self.bodies[name]
        items = self.link_items(name) + (extra_items or [])
        m, com, inertia = rollup(items)
        b["mass"], b["com"] = m, com
        ci = com - b["origin"] / 1000.0
        ET.SubElement(el, "inertial", pos=fmt(ci, 7), mass=fmt(m, 7),
                      fullinertia=fmt([inertia[0, 0], inertia[1, 1], inertia[2, 2], inertia[0, 1], inertia[0, 2], inertia[1, 2]], 10))
        j = b["joint"]
        if j is not None:
            if j["type"] == "free":
                ET.SubElement(el, "freejoint", name=j["name"])
            elif j["type"] == "ball":
                ET.SubElement(el, "joint", name=j["name"], type="ball", **{"class": j["cls"]})
            else:
                attrs = dict(name=j["name"], type="hinge", axis=fmt(j["axis"]), **{"class": j["cls"]})
                if not j["continuous"]:
                    lo, hi = sorted(j["range_deg"])
                    attrs["range"] = fmt([lo * RAD, hi * RAD])
                if abs(j["ref_deg"]) > 1e-12:
                    attrs["ref"] = fmt(j["ref_deg"] * RAD, 7)
                ET.SubElement(el, "joint", **attrs)
        for g in b["geoms"]:
            attrs = dict(name=g["name"], type=g["type"], rgba=fmt(g["rgba"], 4), **{"class": g["cls"]})
            for k in ("pos", "fromto", "size", "quat"):
                if k in g:
                    attrs[k] = fmt(g[k], 6)
            for k, v in g["extra"].items():
                attrs[k] = v if isinstance(v, str) else fmt(v)
            ET.SubElement(el, "geom", **attrs)
        for s in b["sites"]:
            attrs = dict(name=s["name"], pos=fmt(s["pos"]), size=fmt(s["size"]), rgba=fmt(s["rgba"]))
            if s["quat"] is not None:
                attrs["quat"] = fmt(s["quat"])
            ET.SubElement(el, "site", **attrs)

    # ---- single-leg rig -------------------------------------------------------------
    def _rig_tree(self, world, elems):
        """One left leg (hip pitch, knee, ankle) under a carriage on a vertical rail.  The carriage
        carries the spec's rig load; yaw and roll are locked, so the hip cross is part of the carriage."""
        side = "left"
        rig = self.wade["single_leg_rig"]
        cross = self.bodies["hip_cross_" + side]
        self.rig_bodies = ["thigh_" + side, "shank_" + side, "foot_" + side]
        car = ET.SubElement(world, "body", name="carriage", pos=fmt(cross["origin"] / 1000.0))
        ET.SubElement(car, "joint", name="rail", type="slide", axis="0 0 1", damping="2")
        ballast = (rig["carriage_mass_kg"], cross["origin"] / 1000.0 + np.array([0, 0, 0.06]), box_inertia(rig["carriage_mass_kg"], [0.08, 0.08, 0.08]))
        items = self.link_items("hip_cross_" + side) + [ballast]
        m, com, inertia = rollup(items)
        ET.SubElement(car, "inertial", pos=fmt(com - cross["origin"] / 1000.0, 7), mass=fmt(m, 7),
                      fullinertia=fmt([inertia[0, 0], inertia[1, 1], inertia[2, 2], inertia[0, 1], inertia[0, 2], inertia[1, 2]], 10))
        o = cross["origin"]
        ET.SubElement(car, "geom", name="carriage", type="box", pos=fmt([0, 0, 0.06]), size="0.04 0.04 0.04", rgba=fmt(self.col("Basalt")), **{"class": "vis"})
        ET.SubElement(car, "geom", name="rail_vis", type="capsule", fromto="-0.06 0 -0.14 -0.06 0 0.25", size="0.006", rgba="0.6 0.6 0.62 1", **{"class": "vis"})
        elems["hip_cross_" + side] = car
        self.rig_mass = m
        for name in self.rig_bodies:
            b = self.bodies[name]
            po = self.bodies[b["parent"]]["origin"]
            el = ET.SubElement(elems[b["parent"]], "body", name=name, pos=fmt((b["origin"] - po) / 1000.0))
            elems[name] = el
            self._fill_body(el, name)
            self.rig_mass += b["mass"]


# ----------------------------------------------------------------------------------
# Public API
# ----------------------------------------------------------------------------------
def glide_pose_qpos(spec, model, pose, ref, level_head=True):
    """Analytic qpos for 'sit', 'stand', 'tall' (rigid kinematics, as in budgets.py).
    level_head=False keeps the neck at its reference angle (the whole core pitches rigidly, which is
    how budgets.py computes the standing centre of mass)."""
    import mujoco
    kin = glide_kinematics(spec)
    J = {joint_short(j["name"]): j for j in spec["joints"]}
    q = model.qpos0.copy()
    if pose != "sit":
        phi = J["HL"]["poses_deg"][pose] * RAD
        th = kin["solve_pitch"](phi)
        ow = kin["body_to_world"]([0.0, 0.0], th)
        q[0], q[2] = ow[0] / 1000.0, ow[1] / 1000.0
        q[3:7] = [math.cos(-th / 2), 0.0, math.sin(-th / 2), 0.0]     # chest up = negative rotation about +y
        for k in ("HL", "HR"):
            q[model.jnt_qposadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, J[k]["name"])]] = phi
        # the neck leans forward by the body pitch so that the head stays level
        if level_head:
            q[model.jnt_qposadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, J["N1"]["name"])]] = ref["N1"] * RAD + th
    return q


def act_from_qpos(model, q):
    import mujoco
    act = np.zeros(model.na)
    for i in range(model.nu):
        if model.actuator_actadr[i] >= 0:
            jid = model.actuator_trnid[i, 0]
            act[model.actuator_actadr[i]] = q[model.jnt_qposadr[jid]]
    return act


def build(spec=None, undercarriage="glide", mass="design", contact="full", floor=True, extra_world="",
          pack_voltage=None, rig=False, with_keyframes=True, hub_stall_Nm=None, hub_kv=None):
    """Return (xml, builder).  `extra_world` is MJCF inserted into <worldbody> (use class="world").
    hub_stall_Nm / hub_kv override the hub motor torque limit and speed-loop gain (the spec value
    is a placeholder; research brief 06 lists 0.85 N-m locked-rotor)."""
    import mujoco
    spec = spec or load_spec()
    b = Builder(spec, undercarriage, mass, contact, floor, extra_world, pack_voltage, rig)
    for a in b.actuators:
        if a["kind"] == "velocity":
            if hub_stall_Nm is not None:
                a["force"] = float(hub_stall_Nm)
            if hub_kv is not None:
                a["kv"] = float(hub_kv)
    xml = b.xml()
    if not with_keyframes:
        return xml, b
    model = mujoco.MjModel.from_xml_string(xml)
    keys = []
    if rig:
        q = model.qpos0.copy()
        keys.append(dict(name="ready", qpos=q, act=act_from_qpos(model, q), ctrl=np.zeros(model.nu)))
    elif undercarriage == "glide":
        for pose in ("sit", "stand", "tall"):
            q = glide_pose_qpos(spec, model, pose, b.ref)
            keys.append(dict(name=pose, qpos=q, act=act_from_qpos(model, q), ctrl=np.zeros(model.nu)))
    else:
        q = model.qpos0.copy()
        keys.append(dict(name="ready", qpos=q, act=act_from_qpos(model, q), ctrl=np.zeros(model.nu)))
    return b.xml(keys), b


def mapping_table(b: Builder) -> str:
    """Markdown table: link, mass, parts."""
    rows = {}
    for p, _pos, links in b.part_rows:
        for ln, frac in links:
            label = p["name"] if frac == 1.0 else "%s (%g%%)" % (p["name"], 100 * frac)
            rows.setdefault(ln, []).append((label, p["mass_g"] * frac))
    out = ["| Model body | Spec parts in it | Roll-up mass (g) | Model mass with contingency (g) |", "|---|---|---|---|"]
    tot = 0.0
    for ln in b.order:
        if ln not in rows:
            continue
        m = sum(r[1] for r in rows[ln])
        tot += m
        out.append("| %s | %s | %.1f | %.1f |" % (ln, ", ".join(r[0] for r in rows[ln]), m, m * b.mass_scale))
    out.append("| **total** | %d parts | **%.1f** | **%.1f** |" % (len(b.part_rows), tot, tot * b.mass_scale))
    return "\n".join(out)


def check_model(xml, b: Builder, verbose=True):
    """Compile, compare mass and centre of mass with the spec, settle, report penetration.
    Returns a dict of numbers; raises AssertionError on a failed check."""
    import mujoco
    model = mujoco.MjModel.from_xml_string(xml)
    data = mujoco.MjData(model)
    res = {"undercarriage": b.uc, "mass_mode": b.mass_mode, "nbody": int(model.nbody - 1), "njnt": int(model.njnt), "nu": int(model.nu), "nq": int(model.nq), "nv": int(model.nv)}
    total = float(model.body_mass.sum())
    if b.rig:
        res["total_mass_g"] = 1000 * total
        res["expected_mass_g"] = 1000 * b.rig_mass
        assert abs(total - b.rig_mass) < 1e-6
    else:
        res["total_mass_g"] = 1000 * total
        res["expected_mass_g"] = b.target_mass_g
        assert abs(1000 * total - b.target_mass_g) < 0.05, (1000 * total, b.target_mass_g)
    mujoco.mj_resetData(model, data)
    if model.na:
        data.act[:] = act_from_qpos(model, data.qpos)
    mujoco.mj_forward(model, data)
    com = data.subtree_com[1 if not b.rig else 1].copy() * 1000.0
    res["com_reference_pose_mm"] = [round(float(x), 2) for x in com]
    if b.uc == "glide" and not b.rig:
        stated = np.array(b.spec["centre_of_mass_mm"]["sitting"], float)
        res["com_spec_sitting_mm"] = stated.tolist()
        res["com_error_mm"] = [round(float(x), 2) for x in (com - stated)]
        assert np.all(np.abs(com - stated) < 0.6), (com, stated)
        for key, pose in (("standing", "stand"),):
            data.qpos[:] = glide_pose_qpos(b.spec, model, pose, b.ref, level_head=False)
            mujoco.mj_forward(model, data)
            c2 = data.subtree_com[1] * 1000.0
            st2 = np.array(b.spec["centre_of_mass_mm"][key], float)
            res["com_%s_mm" % key] = [round(float(x), 2) for x in c2]
            res["com_spec_%s_mm" % key] = st2.tolist()
            assert np.all(np.abs(c2 - st2) < 0.8), (c2, st2)
    elif b.uc == "wade" and not b.rig:
        res["com_spec_height_mm"] = b.wade["centre_of_mass_height_mm_estimate"]
        assert abs(com[2] - b.wade["centre_of_mass_height_mm_estimate"]) < 4.0, com
    # settle for 2 s in the reference pose
    kid = 0
    mujoco.mj_resetDataKeyframe(model, data, kid)
    q0 = data.qpos.copy()
    worst_pen = 0.0
    for i in range(int(2.0 / model.opt.timestep)):
        mujoco.mj_step(model, data)
        for k in range(data.ncon):
            worst_pen = min(worst_pen, data.contact[k].dist)
    res["settle_max_penetration_mm"] = round(-1000 * worst_pen, 3)
    res["settle_root_shift_mm"] = [round(float(x), 3) for x in 1000 * (data.qpos[:3] - q0[:3])] if not b.rig else [round(float(1000 * (data.qpos[0] - q0[0])), 3)]
    res["settle_speed_m_s"] = round(float(np.linalg.norm(data.qvel[:3])), 6)
    res["contacts_at_rest"] = sorted({model.geom(data.contact[k].geom2).name if model.geom(data.contact[k].geom1).name in ("floor",) else model.geom(data.contact[k].geom1).name
                                      for k in range(data.ncon)})
    assert res["settle_max_penetration_mm"] < 1.0, res
    assert res["settle_speed_m_s"] < 0.005, res
    if verbose:
        for k, v in res.items():
            print("  %-28s %s" % (k, v))
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--undercarriage", choices=("glide", "wade"), default="glide")
    ap.add_argument("--mass", choices=("rollup", "design", "cap"), default="design",
                    help="rollup: parts table only; design: contingency spread over every link; cap: scaled to the hard cap")
    ap.add_argument("--contact", choices=("full", "centre"), default="full",
                    help="centre: 2 mm wide tyres and 3 mm pads, the spec's conservative support reading (tilt tests)")
    ap.add_argument("--pack-voltage", type=float, default=None, help="scale servo torque limits by V/12 (spec assumption)")
    ap.add_argument("--rig", action="store_true", help="with --undercarriage wade: the single-leg test rig")
    ap.add_argument("--hub-stall", type=float, default=None, help="override the hub motor torque limit (N-m); spec placeholder 0.25, brief 06 lists 0.85")
    ap.add_argument("--out", default=None)
    ap.add_argument("--all", action="store_true", help="write every model in models/")
    ap.add_argument("--check", action="store_true", help="compile and run the model checks")
    ap.add_argument("--print-mapping", action="store_true")
    args = ap.parse_args()
    spec = load_spec()
    MODELS.mkdir(exist_ok=True)
    jobs = []
    if args.all:
        jobs = [dict(undercarriage="glide", mass="design", out=MODELS / "risha_glide.xml"),
                dict(undercarriage="glide", mass="rollup", out=MODELS / "risha_glide_rollup.xml"),
                dict(undercarriage="wade", mass="design", out=MODELS / "risha_wade.xml"),
                dict(undercarriage="wade", mass="design", rig=True, out=MODELS / "risha_wade_leg_rig.xml")]
    else:
        default = "risha_%s%s%s.xml" % (args.undercarriage, "_leg_rig" if args.rig else "", "" if args.mass == "design" else "_" + args.mass)
        jobs = [dict(undercarriage=args.undercarriage, mass=args.mass, contact=args.contact, pack_voltage=args.pack_voltage,
                     rig=args.rig, hub_stall_Nm=args.hub_stall, out=Path(args.out) if args.out else MODELS / default)]
    checks = {}
    for job in jobs:
        out = job.pop("out")
        xml, b = build(spec, **job)
        out.write_text(xml, encoding="utf-8")
        print("wrote %s  (%d bytes; %s, mass mode %s)" % (out, len(xml), b.uc + (" leg rig" if b.rig else ""), b.mass_mode))
        if args.print_mapping:
            print(mapping_table(b))
        if args.check:
            checks[out.stem] = check_model(xml, b)
    if args.check and args.all:
        # the report quotes the model masses from here (make_report.py)
        res_dir = HERE / "results"
        res_dir.mkdir(exist_ok=True)
        (res_dir / "models.json").write_text(json.dumps(checks, indent=1, default=float) + "\n")


if __name__ == "__main__":
    main()
