#!/usr/bin/env python3
"""
budgets.py - independent audit of the Risha master specification.

Loads spec.json (beside this file) and recomputes, from the parts list, joint
table and component data, everything the specification states as a derived
number.  Nothing here trusts a roll-up, margin or runtime printed in the
specification: each is recomputed and then compared.

  1. mass roll-up against target and cap (default robot, and leg kit + duck)
  2. static and peak torque at every load-bearing joint, against rated and
     stall torque after the firmware torque cap and at low pack voltage
  3. power budget and runtime per mode, with converter losses
  4. centre of mass and tip-over angle of the support polygon
  5. bill of materials against the stated totals
  6. geometric sanity: envelope, joint origins against actuators, overlaps,
     sensor views, ground clearance in every pose
  7. agreement between spec.json and MASTER_SPEC.md on the headline figures

Sizing rules (research brief 02, section 5):
  * walking joints: usable peak torque >= 2.5 x static torque with the whole
    robot on one bent leg (working robots run at 1.7-3 x; 2.5 x is the brief's
    product rule).  "Usable" here is stall torque x (pack voltage / rated
    voltage) x firmware torque cap, which is stricter than the brief.
  * continuous need while walking = 75% of the static figure, against the
    actuator's rated (continuous) torque.
  * the ankle's demand is bounded by the foot: weight x ankle-to-toe distance.
  * non-walking joints (neck, head, hips of the wheeled base): peak taken as
    2.0 x static (auditor's allowance for acceleration and bumps).

Usage:  python3 budgets.py [--save]      (--save also writes budgets-report.txt)
Only numpy and the standard library are used.
"""
import json
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "spec.json"), encoding="utf-8") as fh:
    S = json.load(fh)
MD_PATH = os.path.join(HERE, "MASTER_SPEC.md")
PROSE_IS_REV_A = not os.path.exists(MD_PATH)
if PROSE_IS_REV_A:
    # Revision B has no rewritten MASTER_SPEC.md yet: compare with the revision A prose one level up.
    MD_PATH = os.path.join(HERE, "..", "MASTER_SPEC.md")
MD = open(MD_PATH, encoding="utf-8").read() if os.path.exists(MD_PATH) else ""

G = 9.81
RAD = math.pi / 180.0

# Auditor's constants (not taken from the specification)
BUCK_EFFICIENCY = 0.90          # 5 V converters from a 9-12.6 V pack (estimate)
PACK_HARNESS_LOSS = 0.015       # protection FETs, fuse, harness (estimate)
XL330_STALL_A = 1.47            # research brief 02, maker's data at 5 V
STS3215_STALL_A = 2.7           # research brief 02 (unverified)
STS3250_STALL_A = 4.2           # research brief 02 (unverified)
PI5_PEAK_W = 12.0               # research brief 03: 9-12 W peak
LEG_RULE = 2.5                  # brief 02 product rule, peak / static
LEG_FLOOR = 1.7                 # lowest ratio among the working robots in brief 02
NONLEG_DYNAMIC = 2.0            # auditor's allowance for non-walking joints
WALK_CONTINUOUS = 0.75          # brief 02: walking loads the knee at 75% of static
OVERLAP_FAIL = 0.40             # share of the smaller part's box volume
OVERLAP_WARN = 0.15


# --------------------------------------------------------------------------
class Report:
    def __init__(self):
        self.lines = []
        self.count = {"PASS": 0, "WARN": 0, "FAIL": 0}
        self.problems = []

    def h(self, text):
        self.lines += ["", "=" * 96, text, "=" * 96]

    def sub(self, text):
        self.lines += ["", "--- " + text]

    def p(self, text=""):
        self.lines.append(text)

    def chk(self, label, status, detail=""):
        self.count[status] += 1
        self.lines.append("  [%s] %s%s" % (status, label, (": " + detail) if detail else ""))
        if status != "PASS":
            self.problems.append((status, label, detail))

    def ok(self, label, cond, detail="", level="FAIL"):
        self.chk(label, "PASS" if cond else level, detail)
        return cond

    def near(self, label, stated, computed, tol_abs=0.0, tol_rel=0.02, unit="", level="FAIL"):
        tol = max(tol_abs, tol_rel * abs(computed))
        good = abs(stated - computed) <= tol + 1e-9
        self.chk(label, "PASS" if good else level,
                 "stated %s, recomputed %s%s" % (fmt(stated), fmt(computed), (" " + unit) if unit else ""))
        return good

    def cons(self, label, stated, computed, over=0.15, under=0.03, unit=""):
        """A stated load may be conservative (up to `over` above the recomputed one) but not optimistic."""
        good = computed * (1 - under) - 1e-9 <= stated <= computed * (1 + over) + 1e-9
        self.chk(label, "PASS" if good else "FAIL",
                 "stated %s, recomputed %s%s (a stated load may be up to %d%% conservative, never more than %d%% low)"
                 % (fmt(stated), fmt(computed), (" " + unit) if unit else "", round(100 * over), round(100 * under)))
        return good


def fmt(v):
    if isinstance(v, (int, np.integer)):
        return "%d" % v
    if abs(v) >= 100:
        return "%.1f" % v
    if abs(v) >= 10:
        return "%.2f" % v
    return "%.3f" % v


R = Report()

# --------------------------------------------------------------------------
# Round 6 (body re-check B206): a typing mistake in the spec (a number written as text, a missing field, a part without
# its group) stopped this script with a Python error. These checks run before any figure is computed. On a spec that is
# right they print nothing and count nothing, so the report is unchanged; on a wrong one each problem is a FAIL line that
# names the field, and the script stops with exit 1 (the other checks are not run on a spec that cannot be read).
def _spec_shape_problems(spec):
    isnum = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    bad = []
    need = ("name", "group", "assembly", "mass_g", "material", "bbox_mm", "position_mm")
    for i, q in enumerate(spec.get("parts", [])):
        if not isinstance(q, dict):
            bad.append("parts[%d] is not a record" % i)
            continue
        miss = [k for k in need if k not in q]
        if miss:
            bad.append("parts[%d] (%s) has no %s" % (i, q.get("name", "no name"), ", ".join(miss)))
        elif not isnum(q["mass_g"]):
            bad.append("parts[%d] (%s).mass_g %r must be a number" % (i, q["name"], q["mass_g"]))
    brain = spec.get("brain", {}) if isinstance(spec.get("brain"), dict) else {}
    pd = brain.get("policy_defaults", {}) if isinstance(brain.get("policy_defaults"), dict) else {}
    if "confirmation_valid_s" in pd and not isnum(pd["confirmation_valid_s"]):
        bad.append("brain.policy_defaults.confirmation_valid_s %r must be a number" % (pd["confirmation_valid_s"],))
    ret = brain.get("retention")
    # Round 6 fix round (review Q04): retention written as something other than a record (for example as text) stopped
    # the later retention checks with a Python error; it is now a spec-field FAIL like the others.
    if "retention" in brain and not isinstance(ret, dict):
        bad.append("brain.retention must be a record, is %s" % type(ret).__name__)
    if isinstance(ret, dict):
        for k in ("journal_days", "forgotten_note_undo_days", "audit_days", "undelivered_message_days"):
            if k not in ret:
                bad.append("brain.retention.%s is missing" % k)
            elif not isnum(ret[k]):
                bad.append("brain.retention.%s %r must be a number" % (k, ret[k]))
    for i, d in enumerate(spec.get("open_decisions", [])):
        if not isinstance(d, str):
            bad.append("open_decisions[%d] must be text, is %s" % (i, type(d).__name__))
    return bad


_shape = _spec_shape_problems(S)
if _shape:
    sys.stdout.write("Risha master specification: budgets report\n")
    for _b in _shape:
        sys.stdout.write("  [FAIL] spec field: %s\n" % _b)
    sys.stdout.write("  RESULT: FAIL (%d failures: the spec has wrong types or missing fields, so no other check was run)\n" % len(_shape))
    sys.exit(1)

# --------------------------------------------------------------------------
# Common data
PARTS = S["parts"]
WADE = S["undercarriages"]["wade"]
WPARTS = WADE["parts"]
GEOM = S["undercarriages"]["glide"]["geometry_mm"]
KEEL_Z = S["frame"]["keel_plane_z_mm"]
WADE_KEEL_Z = WADE["ready_stance_mm"]["keel_plane_z"]
JOINT = {j["name"].split("_")[0]: j for j in S["joints"]}
WJOINT = {j["name"]: j for j in WADE["joints"]}
ACT = {a["model"]: a for a in S["actuators"]}
for a in WADE["actuators"]:
    ACT.setdefault(a["model"], a)
STS15 = ACT["Feetech STS3215 12 V"]
XL330 = ACT["Dynamixel XL330-M288-T"]
STS50 = ACT["Feetech STS3250"]
HUB = [a for a in S["actuators"] if "hub motor" in a["model"]][0]
PWR = S["power"]


def pos(p):
    return np.array(p["position_mm"], float)


def box(p):
    return np.array(p["bbox_mm"], float)


def part(name, pool=None):
    for q in (pool or PARTS):
        if q["name"] == name:
            return q
    raise KeyError(name)


def com_of(items):
    """items: list of (mass_g, xyz).  Returns (xyz, mass_g)."""
    m = np.array([i[0] for i in items], float)
    r = np.array([i[1] for i in items], float)
    return (m[:, None] * r).sum(0) / m.sum(), m.sum()


def hull(points):
    """2-D convex hull, counter-clockwise."""
    pts = sorted(set((round(float(x), 6), round(float(y), 6)) for x, y in points))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for q in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], q) <= 0:
            lower.pop()
        lower.append(q)
    for q in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], q) <= 0:
            upper.pop()
        upper.append(q)
    return lower[:-1] + upper[:-1]


def tip_angles(points, com):
    """Static tip-over angle (deg) about every edge of the support polygon."""
    hp = hull(points)
    out = []
    n = len(hp)
    for i in range(n):
        a = np.array(hp[i])
        b = np.array(hp[(i + 1) % n])
        e = b - a
        d = (e[0] * (com[1] - a[1]) - e[1] * (com[0] - a[0])) / np.linalg.norm(e)
        out.append((math.degrees(math.atan2(d, com[2])), d, (tuple(a), tuple(b))))
    return out


def edge_name(e):
    (ax, ay), (bx, by) = e
    if abs(ay - by) < 1e-6 and abs(ax - bx) > 1e-6:
        return "left edge" if ay > 0 else "right edge"
    if abs(ax - bx) < 1e-6:
        return "front edge" if ax > 0 else "rear edge"
    return "side edge (%+.0f,%+.0f)-(%+.0f,%+.0f)" % (ax, ay, bx, by)


# ==========================================================================
# 1. MASS
# ==========================================================================
R.h("1. MASS ROLL-UP")
MR = S["mass_rollup_g"]
grp = {}
for q in PARTS:
    grp[q["group"]] = grp.get(q["group"], 0) + q["mass_g"]
core_g = sum(q["mass_g"] for q in PARTS if q["assembly"] == "core")
glide_g = sum(q["mass_g"] for q in PARTS if q["assembly"] == "glide")
roll_g = core_g + glide_g
R.sub("Default robot (duck core + Glide)")
R.p("  %-34s %8s %8s" % ("group", "stated", "parts"))
for key, val in (("head", grp.get("head", 0)), ("neck", grp.get("neck", 0)), ("torso", grp.get("torso", 0)),
                 ("core", core_g), ("glide", glide_g), ("rollup", roll_g)):
    R.p("  %-34s %8.0f %8.1f" % (key, MR[key], val))
    R.near("mass roll-up: " + key, MR[key], val, tol_abs=0.6, tol_rel=0)
design_g = roll_g * (1 + MR["contingency_fraction"])
R.p("  contingency %.0f%% -> %.0f g; stated design mass %d g; target %d g; hard cap %d g"
    % (100 * MR["contingency_fraction"], design_g, MR["design_mass"], S["mass_g_target"], MR["hard_cap"]))
R.ok("design mass covers roll-up plus contingency", MR["design_mass"] >= design_g - 0.5 and MR["design_mass"] <= design_g + 10,
     "roll-up x %.2f = %.0f g, stated %d g" % (1 + MR["contingency_fraction"], design_g, MR["design_mass"]))
R.ok("design mass equals mass_g_target", MR["design_mass"] == S["mass_g_target"])
R.ok("design mass under the hard cap", MR["design_mass"] <= MR["hard_cap"],
     "headroom %d g" % (MR["hard_cap"] - MR["design_mass"]))
R.near("head share of design mass", MR["head_share_of_design_mass"], grp["head"] / MR["design_mass"], tol_abs=0.002, tol_rel=0)
R.near("undercarriages.glide.mass_g", S["undercarriages"]["glide"]["mass_g"], glide_g, tol_abs=0.6, tol_rel=0)
pack = part("battery_L")
R.near("pack mass in power section against parts table", PWR["pack_mass_g"], pack["mass_g"], tol_abs=0.5, tol_rel=0)
# link table against parts
link_expect = {
    "Torso": grp["torso"], "Head": grp["head"],
    "Lower neck link": part("neck_lower_link")["mass_g"] + part("servo_N2_neck_elbow")["mass_g"],
    "Upper neck link": part("neck_upper_link")["mass_g"] + part("servo_H1_head_yaw")["mass_g"] + part("servo_H2_head_pitch")["mass_g"],
    "Sleeve and trunk cable": part("neck_sleeve")["mass_g"] + part("neck_trunk_cable")["mass_g"],
    "Swing arm (2)": part("swing_arm_left")["mass_g"], "Drive wheel (2)": part("hub_motor_left")["mass_g"],
    "Tail wheel": part("tail_wheel")["mass_g"],
}
link_expect["Glide chassis"] = glide_g - 2 * link_expect["Swing arm (2)"] - 2 * link_expect["Drive wheel (2)"] - link_expect["Tail wheel"]
for ln in S["links"]:
    if ln["link"] in link_expect:
        R.near("link table: " + ln["link"], ln["mass_g"], link_expect[ln["link"]], tol_abs=0.6, tol_rel=0)
# actuator masses against parts
for q in PARTS + WPARTS:
    if q["name"].startswith("servo_") or q["name"].startswith("hub_motor"):
        model = next((m for m in ACT if m in q["material"]), None)
        if model is None and "DDSM210" in q["material"]:
            model = HUB["model"]
        if model and abs(ACT[model]["mass_g"] - q["mass_g"]) > 0.6:
            R.chk("actuator mass: " + q["name"], "FAIL", "part %.1f g, actuator table %.1f g" % (q["mass_g"], ACT[model]["mass_g"]))
# plausibility of printed shells (PETG 1.27 g/cc, ellipsoid or box surface x wall)
def shell_estimate(q, wall, kind):
    a, b, c = box(q) / 2
    if kind == "ellipsoid":
        pp = 1.6075
        area = 4 * math.pi * (((a * b) ** pp + (a * c) ** pp + (b * c) ** pp) / 3) ** (1 / pp)
    else:
        area = 0.8 * 8 * (a * b + a * c + b * c)
    return area * wall * 1.27e-3
R.sub("Plausibility of the largest printed parts (auditor's estimate, PETG at 1.27 g/cc)")
for name, wall, kind in (("head_shell", 1.6, "ellipsoid"), ("torso_shell", 1.8, "box"), ("glide_tub", 2.0, "box")):
    q = part(name)
    est = shell_estimate(q, wall, kind)
    R.ok("printed mass plausible: " + name, q["mass_g"] >= 0.7 * est,
         "listed %d g, surface x wall estimate %.0f g" % (q["mass_g"], est), level="WARN")

R.sub("Leg kit (Wade) with the duck fitted")
WM = WADE["mass_g"]
kit_g = sum(q["mass_g"] for q in WPARTS)
R.near("Wade kit parts sum", WM["kit"], kit_g, tol_abs=0.6, tol_rel=0)
R.near("duck core carried over", WM["duck_core"], core_g, tol_abs=0.6, tol_rel=0)
wroll = kit_g + core_g
R.near("Wade roll-up with the duck", WM["rollup_with_duck"], wroll, tol_abs=0.6, tol_rel=0)
wdesign = wroll * (1 + WM["contingency_fraction"])
R.ok("Wade design mass covers roll-up plus contingency",
     WM["design_mass_with_duck"] >= wdesign - 0.5 and WM["design_mass_with_duck"] <= wdesign + 10,
     "roll-up %.0f g x %.2f = %.0f g, stated %d g" % (wroll, 1 + WM["contingency_fraction"], wdesign, WM["design_mass_with_duck"]))
R.ok("Wade design mass under its hard cap", WM["design_mass_with_duck"] <= WM["hard_cap_with_duck"],
     "headroom %d g" % (WM["hard_cap_with_duck"] - WM["design_mass_with_duck"]))
R.ok("Wade design mass against brief 02's 2.5 kg prototype guidance", WM["design_mass_with_duck"] <= 2500,
     "%d g is %d g over; the largest hobby-servo walker in the briefs is 2.1 kg (model mass)"
     % (WM["design_mass_with_duck"], WM["design_mass_with_duck"] - 2500), level="WARN")
R.near("Wade head share", WM["head_share"], grp["head"] / WM["design_mass_with_duck"], tol_abs=0.004, tol_rel=0)
R.near("Wade head plus neck share", WM["head_plus_neck_share"], (grp["head"] + grp["neck"]) / WM["design_mass_with_duck"], tol_abs=0.004, tol_rel=0)
R.ok("head no more than about 20% of mass (brief 02)", grp["head"] / WM["design_mass_with_duck"] <= 0.20)
R.near("S pack mass against parts table", WADE["power"]["pack_mass_g"], part("battery_S", WPARTS)["mass_g"], tol_abs=0.5, tol_rel=0)

# ==========================================================================
# Glide kinematics (used by sections 2, 4 and 6)
# ==========================================================================
TAIL_AXLE = np.array(GEOM["tail_wheel_centre_xz"], float)
HIP = np.array(GEOM["hip_axis_xz"], float)
ARM = float(GEOM["arm_length"])
RW = GEOM["wheel_diameter"] / 2.0
RT = GEOM["tail_wheel_diameter"] / 2.0
YW = GEOM["track"] / 2.0


def body_to_world(xz, th):
    d = np.asarray(xz, float) - TAIL_AXLE
    c, s = math.cos(th), math.sin(th)
    return TAIL_AXLE + np.array([d[0] * c - d[1] * s, d[0] * s + d[1] * c])


def wheel_in_body(phi):
    return HIP + ARM * np.array([math.cos(phi), -math.sin(phi)])


def solve_pitch(phi):
    lo, hi = -10 * RAD, 40 * RAD
    f = lambda th: body_to_world(wheel_in_body(phi), th)[1] - RW
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if f(lo) * f(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


PHI_SEAT = -math.asin((RW - HIP[1]) / ARM)


def glide_pose(phi, th):
    """World positions (xyz) of every default-robot part for hip angle phi, body pitch th."""
    wheel = body_to_world(wheel_in_body(phi), th)
    hipw = body_to_world(HIP, th)
    out = {}
    for q in PARTS:
        x, y, z = q["position_mm"]
        if q["name"].startswith("hub_motor"):
            out[q["name"]] = np.array([wheel[0], y, wheel[1]])
        elif q["name"].startswith("swing_arm"):
            mid = 0.5 * (wheel + hipw)
            out[q["name"]] = np.array([mid[0], y, mid[1]])
        else:
            w = body_to_world([x, z], th)
            out[q["name"]] = np.array([w[0], y, w[1]])
    return out, wheel, hipw


POSES = {}
hp = JOINT["HL"]["poses_deg"]
for pname, phi_deg in (("seated", math.degrees(PHI_SEAT)), ("standing", hp["stand"]), ("tall", hp["tall"])):
    phi = phi_deg * RAD
    th = 0.0 if pname == "seated" else solve_pitch(phi)
    pp, wheel, hipw = glide_pose(phi, th)
    c, m = com_of([(q["mass_g"], pp[q["name"]]) for q in PARTS])
    POSES[pname] = dict(phi=phi, th=th, parts=pp, wheel=wheel, hip=hipw, com=c, mass=m)

DESIGN_KG = MR["design_mass"] / 1000.0
CAP_KG = MR["hard_cap"] / 1000.0
W_N = DESIGN_KG * G

# ==========================================================================
# 2. TORQUE
# ==========================================================================
R.h("2. JOINT TORQUE: static, peak, safety factors after the firmware torque cap")
TROWS = []


def trow(joint, posture, static, peak_req, usable, rated, cont, note=""):
    TROWS.append((joint, posture, static, peak_req, usable, rated, cont, note))


def sts_usable(act, volts, cap):
    return act["stall_torque_Nm"] * volts / act["voltage_V"] * cap


V_NOM = PWR["nominal_V"]
V_FULL = PWR["full_V"]
V_SIT = S["safety_limits"]["battery"]["sit_under_load_V"]
V_OFF = S["safety_limits"]["battery"]["rails_off_V"]
TC = S["torque_checks"]

# ---- neck: sweep both pitch joints over their full ranges ----------------
R.sub("Neck N1 and N2 (Feetech STS3215, %.0f%% cap): gravity torque swept over the whole joint range" % (100 * JOINT["N1"]["torque_cap_fraction"]))
n1o = np.array(JOINT["N1"]["origin_mm"], float)[[0, 2]]
n2o = np.array(JOINT["N2"]["origin_mm"], float)[[0, 2]]
wrist = np.array(JOINT["H1"]["origin_mm"], float)[[0, 2]]
h2o = np.array(JOINT["H2"]["origin_mm"], float)[[0, 2]]
L1 = float(np.linalg.norm(n2o - n1o))
L2 = float(np.linalg.norm(wrist - n2o))
lk = {l["link"]: l for l in S["links"]}
R.near("lower neck link length from joint origins", float(re.match(r"[\d.]+", lk["Lower neck link"]["size_mm"]).group()), L1, tol_abs=1.0, tol_rel=0, unit="mm")
R.near("upper neck link length from joint origins", float(re.match(r"[\d.]+", lk["Upper neck link"]["size_mm"]).group()), L2, tol_abs=1.0, tol_rel=0, unit="mm")
N1_REF = -math.degrees(math.atan2(n1o[0] - n2o[0], n2o[1] - n1o[1]))
up_abs = math.degrees(math.atan2(wrist[0] - n2o[0], wrist[1] - n2o[1]))
N2_REF = up_abs - N1_REF
R.p("  reference pose from the joint origins: N1 = %.1f deg, N2 = %+.1f deg (stated neutral S-pose: %s, %s)" % (N1_REF, N2_REF, JOINT["N1"]["zero"].split("is ")[-1], JOINT["N2"]["zero"].split("is ")[-1]))
head_parts = [q for q in PARTS if q["group"] == "head"]
neck_parts = [q for q in PARTS if q["group"] == "neck"]
ds_n2 = [q for q in neck_parts if q["name"] in ("neck_upper_link", "servo_H1_head_yaw", "servo_H2_head_pitch")] + head_parts
ds_n1_only = [q for q in neck_parts if q not in ds_n2]
m_a = np.array([q["mass_g"] for q in ds_n1_only]) / 1000.0
r_a = np.array([pos(q)[[0, 2]] for q in ds_n1_only])
m_b = np.array([q["mass_g"] for q in ds_n2]) / 1000.0
r_b = np.array([pos(q)[[0, 2]] for q in ds_n2])


def rot_fwd(pts, origin, deg):
    a = deg * RAD
    d = pts - origin
    return origin + np.stack([d[:, 0] * math.cos(a) + d[:, 1] * math.sin(a), -d[:, 0] * math.sin(a) + d[:, 1] * math.cos(a)], 1)


best1 = (0, 0, 0)
best2 = (0, 0, 0)
for t1 in np.arange(JOINT["N1"]["range_deg"][0], JOINT["N1"]["range_deg"][1] + 0.01, 1.0):
    d1 = t1 - N1_REF
    n2w = rot_fwd(n2o[None, :], n1o, d1)[0]
    ra = rot_fwd(r_a, n1o, d1)
    for t2 in np.arange(JOINT["N2"]["range_deg"][0], JOINT["N2"]["range_deg"][1] + 0.01, 1.0):
        rb = rot_fwd(rot_fwd(r_b, n2o, t2 - N2_REF), n1o, d1)
        tq1 = G * ((m_a * (ra[:, 0] - n1o[0])).sum() + (m_b * (rb[:, 0] - n1o[0])).sum()) / 1000.0
        tq2 = G * (m_b * (rb[:, 0] - n2w[0])).sum() / 1000.0
        if abs(tq1) > abs(best1[0]):
            best1 = (tq1, t1, t2)
        if abs(tq2) > abs(best2[0]):
            best2 = (tq2, t1, t2)
n1_static = abs(best1[0])
n2_static = abs(best2[0])
# neutral pose and 20 degree lean
tq_neutral = G * ((m_a * (r_a[:, 0] - n1o[0])).sum() + (m_b * (r_b[:, 0] - n1o[0])).sum()) / 1000.0
rb20 = rot_fwd(r_b, n1o, 20)
ra20 = rot_fwd(r_a, n1o, 20)
tq_lean20 = G * ((m_a * (ra20[:, 0] - n1o[0])).sum() + (m_b * (rb20[:, 0] - n1o[0])).sum()) / 1000.0
R.p("  N1 worst static %.3f N-m at N1 = %+.0f, N2 = %+.0f deg; neutral pose %.3f; leaning 20 deg forward %.3f"
    % (n1_static, best1[1], best1[2], tq_neutral, tq_lean20))
R.p("  N2 worst static %.3f N-m at N1 = %+.0f, N2 = %+.0f deg" % (n2_static, best2[1], best2[2]))
R.cons("N1 worst static torque", TC["N1"]["worst_static_Nm"], n1_static, unit="N-m")
R.cons("N2 worst static torque", TC["N2"]["worst_static_Nm"], n2_static, unit="N-m")
capn = JOINT["N1"]["torque_cap_fraction"]
for jn, st in (("N1", n1_static), ("N2", n2_static)):
    for v in (V_NOM, V_OFF):
        trow(jn, "links horizontal, %.1f V" % v, st, NONLEG_DYNAMIC * st, sts_usable(STS15, v, capn), STS15["rated_torque_Nm"], st)
R.near("N1 margin after cap at nominal voltage (on the stated static torque)", TC["N1"]["margin_after_cap"]["10.8V"], sts_usable(STS15, V_NOM, capn) / TC["N1"]["worst_static_Nm"], tol_rel=0.01)
clutch = JOINT["N1"]["clutch_release_Nm"]
R.ok("neck clutch releases above the capped servo torque at full charge", clutch > sts_usable(STS15, V_FULL, capn),
     "clutch %.2f N-m, capped servo %.2f N-m at %.1f V" % (clutch, sts_usable(STS15, V_FULL, capn), V_FULL))
R.ok("neck clutch releases below servo stall (protects the gearbox)", clutch < STS15["stall_torque_Nm"])
kn = next(c for c in S["contact_forces_N"] if "knock" in c["where"])
tap_cap = float(re.search(r"limited to ([\d.]+) N-m", kn["limit"]).group(1))
knock_bound = (tap_cap + n1_static) / (kn["lever_mm"] / 1000.0)
R.ok("stated knock force covers the servo limit plus the weight of the neck", kn["force_N"] >= 0.9 * knock_bound and kn["lever_mm"] <= 125,
     "stated %.0f N at a %.0f mm lever; bound (%.2f + %.2f N-m) / lever = %.1f N" % (kn["force_N"], kn["lever_mm"], tap_cap, n1_static, knock_bound))

# ---- head joints ---------------------------------------------------------
R.sub("Head H1, H2, H3 and tail T1 (Dynamixel XL330-M288, current cap)")
hc, hm = com_of([(q["mass_g"], pos(q)) for q in head_parts])
r_h2 = float(np.linalg.norm(hc[[0, 2]] - h2o))
h2_static = hm / 1000.0 * G * r_h2 / 1000.0
xl_cap = JOINT["H2"]["current_cap_A"] / XL330_STALL_A * XL330["stall_torque_Nm"]
R.p("  head mass %.0f g, centre of mass (%.1f, %.1f, %.1f); %.1f mm from the H2 pitch axis" % (hm, hc[0], hc[1], hc[2], r_h2))
rule_mm = float(re.search(r"within (\d+) mm", JOINT["H2"]["balance_rule"]).group(1))
R.ok("head balance rule (centre of mass within %.0f mm of the pitch axis) met by the parts table" % rule_mm, r_h2 <= rule_mm,
     "%.1f mm" % r_h2)
h2_rule = hm / 1000.0 * G * rule_mm / 1000.0
R.near("H2 torque at the balance-rule limit", TC["H2"]["at_15mm_Nm"], h2_rule, tol_rel=0.03, unit="N-m")
trow("H2", "offset horizontal (rule %.0f mm)" % rule_mm, h2_rule, NONLEG_DYNAMIC * h2_rule, xl_cap, XL330["rated_torque_Nm"], h2_rule)
ax1 = np.array(JOINT["H1"]["axis"], float)[[0, 2]]
ax1 /= np.linalg.norm(ax1)
dv = h2o - wrist
d_h2_axis = abs(dv[0] * ax1[1] - dv[1] * ax1[0])
h1_static = hm / 1000.0 * G * (d_h2_axis + max(r_h2, rule_mm)) / 1000.0
trow("H1", "yaw axis horizontal (dabble)", h1_static, NONLEG_DYNAMIC * h1_static, xl_cap, XL330["rated_torque_Nm"], h1_static)
h3o = np.array(JOINT["H3"]["origin_mm"], float)
r_h3 = float(np.hypot(hc[1] - h3o[1], hc[2] - h3o[2]))
h3_static = hm / 1000.0 * G * r_h3 / 1000.0
trow("H3", "offset horizontal", h3_static, NONLEG_DYNAMIC * h3_static, xl_cap, XL330["rated_torque_Nm"], h3_static)
tail = part("tail")
t1o = np.array(JOINT["T1"]["origin_mm"], float)
r_t = float(np.linalg.norm(pos(tail)[:2] - t1o[:2])) / 1000.0
t1_peak = tail["mass_g"] / 1000.0 * (r_t ** 2 + (box(tail)[0] / 1000.0) ** 2 / 12) * (25 * RAD) * (2 * math.pi * 4) ** 2
trow("T1", "4 Hz wag, +/-25 deg (inertia)", 0.0, t1_peak, xl_cap, XL330["rated_torque_Nm"], t1_peak / 2)

# ---- Glide hips ----------------------------------------------------------
R.sub("Glide hips HL, HR (Feetech STS3215, %.0f%% cap standing)" % (100 * JOINT["HL"]["torque_cap_fraction"]))
caph = JOINT["HL"]["torque_cap_fraction"]
hip_results = {}
for pname in ("seated", "standing", "tall"):
    P = POSES[pname]
    x_tail = TAIL_AXLE[0]
    share = (P["com"][0] - x_tail) / (P["wheel"][0] - x_tail)
    load = share * W_N / 2.0
    lever = abs(P["wheel"][0] - P["hip"][0])
    # Revision B: the hub motor hangs on the swing arm, so its weight does not load the hip servo; the arm's own weight acts at
    # mid-lever and also unloads it (sim SPEC_ISSUES 6). Revision A multiplied the whole contact load by the lever.
    w_hub = part("hub_motor_left")["mass_g"] / 1000.0 * G
    w_arm = part("swing_arm_left")["mass_g"] / 1000.0 * G
    tq = ((load - w_hub) * lever - w_arm * lever / 2.0) / 1000.0
    hip_results[pname] = (share, load, lever, tq)
    R.p("  %-9s hip %+5.1f deg, body pitch %4.1f deg, wheels carry %4.1f%%, %.2f N per wheel, lever %.1f mm -> %.3f N-m"
        % (pname if pname != "seated" else "lift-off", math.degrees(P["phi"]), math.degrees(P["th"]), 100 * share, load, lever, tq))
hip_static = max(v[3] for v in hip_results.values())
R.near("hip static torque, standing", TC["hips"]["static_Nm"], hip_results["standing"][3], tol_rel=0.03, unit="N-m")
R.near("hip margin after cap, static, nominal voltage", TC["hips"]["margin_static_after_cap_10.8V"], sts_usable(STS15, V_NOM, caph) / hip_results["standing"][3], tol_rel=0.03)
R.near("wheel load share, standing", TC["wheels"]["front_share"], hip_results["standing"][0], tol_abs=0.01, tol_rel=0)
R.near("hip lever, standing", TC["hips"]["lever_mm"], hip_results["standing"][2], tol_abs=0.5, tol_rel=0, unit="mm")
hub_reaction = HUB["bench_gate_requirements"]["peak_torque_2s_Nm_min"]
hip_peak = max(NONLEG_DYNAMIC * hip_static, hip_static + hub_reaction)
HSIM = TC["hips"].get("dynamic_simulated")
if HSIM:
    # Revision B: the simulated sit-stand-tall-sit at the hip speed cap, hard-cap mass, sets the dynamic peak (output torque) and the
    # peak command (which includes the motor's speed-dependent drag); the command must fit under the cap at the lowest pack voltage.
    hip_peak = max(hip_peak, HSIM["peak_output_Nm_at_speed_cap"])
    R.ok("simulated hip peak command at the %d deg/s cap fits under the 60%% cap at %.1f V" % (S["safety_limits"]["joint_speed_deg_s"]["hips"], V_OFF),
         HSIM["peak_command_Nm_at_speed_cap"] <= sts_usable(STS15, V_OFF, caph), "%.2f N-m against %.2f N-m"
         % (HSIM["peak_command_Nm_at_speed_cap"], sts_usable(STS15, V_OFF, caph)))
    R.ok("hip speed cap in the joint table equals the limit table", JOINT["HL"]["speed_cap_deg_s"] == S["safety_limits"]["joint_speed_deg_s"]["hips"])
for v in (V_NOM, V_SIT, V_OFF):
    trow("HL/HR", "worst of lift-off/stand/tall, %.1f V" % v, hip_static, hip_peak, sts_usable(STS15, v, caph), STS15["rated_torque_Nm"], hip_static)
cap_static = hip_static * CAP_KG / DESIGN_KG
trow("HL/HR", "same at the %.2f kg hard cap, %.1f V" % (CAP_KG, V_SIT), cap_static, max(NONLEG_DYNAMIC * cap_static, cap_static + hub_reaction),
     sts_usable(STS15, V_SIT, caph), STS15["rated_torque_Nm"], cap_static)

# ---- wheels --------------------------------------------------------------
R.sub("Drive wheels DL, DR (hub motor: every figure unverified; bench gate G0 sets the minimum)")
TW = TC["wheels"]
acc = S["safety_limits"]["wheels"]["accel_m_s2"]
brk = S["safety_limits"]["wheels"]["brake_m_s2"]
t_hard = (DESIGN_KG * acc + 0.03 * W_N) / 2 * RW / 1000.0
t_rug = (0.08 * W_N + W_N * math.sin(5 * RAD)) / 2 * RW / 1000.0
t_brk = DESIGN_KG * brk / 2 * RW / 1000.0
st = hip_results["standing"]
edge = S["undercarriages"]["glide"]["day_one_rating"]["square_edge_mm"]
t_edge = st[1] * math.sqrt(edge * (2 * RW - edge)) / 1000.0
mu_edge = math.sqrt(edge * (2 * RW - edge)) / (RW - edge)
R.near("wheel torque, hard floor accelerating", TW["hard_floor_accel_Nm"], t_hard, tol_rel=0.04, unit="N-m")
R.near("wheel torque, rug plus 5 degree slope", TW["rug_plus_5deg_ramp_Nm"], t_rug, tol_rel=0.04, unit="N-m")
R.near("wheel torque, emergency brake", TW["emergency_brake_Nm"], t_brk, tol_rel=0.04, unit="N-m")
row6 = [r for r in TW["step_table"] if r["height_mm"] == edge][0]
R.near("wheel torque, %d mm square edge" % edge, row6["drive_torque_per_wheel_Nm"], t_edge, tol_rel=0.04, unit="N-m")
R.near("friction needed on the %d mm edge" % edge, row6["friction_needed_at_edge"], mu_edge, tol_rel=0.03)
R.ok("rated edge needs no more than the assumed tyre friction", mu_edge <= TW["assumed_tyre_friction"],
     "needs %.2f, assumed %.2f" % (mu_edge, TW["assumed_tyre_friction"]))
rpm = S["safety_limits"]["wheels"]["speed_floor_confirmed_m_s"] / (RW / 1000.0) * 60 / (2 * math.pi)
R.near("wheel speed for the top speed", TW.get("speed_needed_rpm_at_top_speed", TW.get("speed_needed_rpm_at_0.35")), rpm, tol_rel=0.02, unit="rpm")
gate = HUB["bench_gate_requirements"]
trow("DL/DR", "gate minimum vs rug + slope / %d mm edge" % edge, t_rug, t_edge, gate["peak_torque_2s_Nm_min"], gate["continuous_torque_Nm_min"], t_rug,
     "usable = bench-gate minimum, not a datasheet value")
R.ok("gate speed covers the top speed", gate["no_load_rpm_min"] >= rpm * 1.2, "gate %d rpm, need %.0f rpm" % (gate["no_load_rpm_min"], rpm))

# ---- Wade legs -----------------------------------------------------------
R.sub("Wade legs with the duck fitted (Feetech STS3250 and STS3215; STS3250 figures all unverified)")
WT = WADE["torque_checks"]
WL = WADE["links_mm"]
capw = WADE["limits"]["leg_torque_cap_fraction"]
V_WSIT = WADE["limits"]["sit_under_load_V"]
wd_kg = WM["design_mass_with_duck"] / 1000.0
wc_kg = WM["hard_cap_with_duck"] / 1000.0
scale = WM["design_mass_with_duck"] / wroll          # contingency spread uniformly


def wade_core_pos(q):
    v = pos(q).copy()
    v[2] += WADE_KEEL_Z - KEEL_Z
    return v


W_ALL = [(q["mass_g"], wade_core_pos(q), q["name"], "core") for q in PARTS if q["assembly"] == "core"] + \
        [(q["mass_g"], pos(q), q["name"], "wade") for q in WPARTS]
hipL = np.array(WJOINT["hip_pitch_left"]["origin_mm"], float)
kneeL = np.array(WJOINT["knee_left"]["origin_mm"], float)
ankL = np.array(WJOINT["ankle_pitch_left"]["origin_mm"], float)
thigh = float(np.linalg.norm(kneeL - hipL))
shank = float(np.linalg.norm(ankL - kneeL))
flex = math.degrees(math.acos(np.dot(hipL - kneeL, ankL - kneeL) / (thigh * shank)))
R.near("thigh length from joint origins", WL["thigh"], thigh, tol_abs=1.0, tol_rel=0, unit="mm")
R.near("shank length from joint origins", WL["shank"], shank, tol_abs=1.0, tol_rel=0, unit="mm")
R.near("hip spacing from joint origins", WL["hip_spacing"], 2 * hipL[1], tol_abs=0.5, tol_rel=0, unit="mm")
R.near("ready-stance knee flexion from joint origins", 60, 180 - flex, tol_abs=2.5, tol_rel=0, unit="deg")
link = WT["link_m"]
R.near("link used in the knee formula against the links table", link * 1000, max(WL["thigh"], WL["shank"]), tol_abs=0.1, tol_rel=0, unit="mm")

BELOW_KNEE = ("shank_left", "servo_ankle_left", "foot_left")
BELOW_PITCH = BELOW_KNEE + ("thigh_left", "servo_knee_left")
BELOW_ROLL = BELOW_PITCH + ("hip_cross_left", "servo_hip_pitch_left")
boots = part("joint_boots_x4", WPARTS)["mass_g"]


def wade_mass(exclude, boots_out):
    return sum(m for m, _, n, _ in W_ALL if n not in exclude) - boots_out


def wade_com(exclude):
    return com_of([(m, r) for m, r, n, _ in W_ALL if n not in exclude])


knee_static_brief = wd_kg * G * link * math.sin(45 * RAD)
m_above_knee = wade_mass(BELOW_KNEE, boots / 2) * scale / 1000.0
knee_static_ref = m_above_knee * G * link * math.sin(45 * RAD)
knee_ready = wd_kg * G * link * math.sin(30 * RAD)
R.p("  knee: whole robot on one leg, 90 deg flexion (brief 02 formula): %.3f N-m; with only the %.3f kg above the knee: %.3f N-m; ready stance: %.3f N-m"
    % (knee_static_brief, m_above_knee, knee_static_ref, knee_ready))
R.near("knee static torque, 90 degrees", WT["knee"]["static_90deg_Nm"], knee_static_brief, tol_rel=0.01, unit="N-m")
R.near("knee static torque, ready stance", WT["knee"]["static_60deg_ready_Nm"], knee_ready, tol_rel=0.01, unit="N-m")
# hip roll
right = tuple(n.replace("_left", "_right") for n in BELOW_ROLL)
c_car, m_car = wade_com(BELOW_ROLL)
m_car = (m_car - boots / 2) * scale / 1000.0
lever_roll = abs(hipL[1] - c_car[1])
roll_static = m_car * G * lever_roll / 1000.0
R.p("  hip roll: %.3f kg carried by the stance hip, centre of mass %.1f mm inboard of the roll axis -> %.3f N-m" % (m_car, lever_roll, roll_static))
R.near("hip roll static torque", WT["hip_roll"]["static_Nm"], roll_static, tol_rel=0.05, unit="N-m")
# hip pitch
both_legs = BELOW_PITCH + tuple(n.replace("_left", "_right") for n in BELOW_PITCH)
c_up, m_up = wade_com(both_legs)
m_up_kg = (m_up - boots) * scale / 1000.0
h_up = c_up[2] - hipL[2]
bow = 25.0
tol_mm = 15.0
lever_pitch = h_up * math.sin(bow * RAD) + tol_mm
pitch_static = m_up_kg * G * lever_pitch / 1000.0
R.p("  hip pitch: %.3f kg above the hips, centre of mass %.1f mm above the hip axis (parts table); %.0f deg bow + %.0f mm -> lever %.1f mm -> %.3f N-m on one hip"
    % (m_up_kg, h_up, bow, tol_mm, lever_pitch, pitch_static))
R.near("mass above the hips", WT["hip_pitch"]["mass_above_hips_kg"], m_up_kg, tol_rel=0.02, unit="kg")
R.near("hip pitch single-leg static torque", WT["hip_pitch"]["single_leg_Nm"], pitch_static, tol_rel=0.05, unit="N-m")
# ankle
ank_static = wd_kg * G * WL["ankle_to_toe"] / 1000.0
R.near("ankle toe-limit torque", WT["ankle"]["max_demand_Nm"], ank_static, tol_rel=0.01, unit="N-m")
yaw_req = WJOINT["hip_yaw_left"]["required_peak_torque_Nm"]

WADE_JOINTS = [
    ("knee", STS50, knee_static_brief, LEG_RULE * knee_static_brief, WALK_CONTINUOUS * knee_static_brief, "90 deg crouch, one leg"),
    ("hip_roll", STS50, roll_static, LEG_RULE * roll_static, WALK_CONTINUOUS * roll_static, "single support, body level"),
    ("hip_pitch", STS50, pitch_static, LEG_RULE * pitch_static, 0.5 * pitch_static, "one hip, %.0f deg bow" % bow),
    ("ankle_pitch", STS15, ank_static, ank_static, 0.4 * ank_static, "pressure at the toe (foot limit)"),
    ("hip_yaw", STS15, yaw_req / LEG_RULE, yaw_req, WJOINT["hip_yaw_left"]["required_continuous_torque_Nm"], "brief 02 proportions (estimate)"),
]
wade_worst = {}
for jn, act, st_, pk, ct, posture in WADE_JOINTS:
    for mass_kg, mlabel in ((wd_kg, "design %.2f kg" % wd_kg), (wc_kg, "cap %.2f kg" % wc_kg)):
        k = mass_kg / wd_kg
        for v in (act["voltage_V"], V_NOM, V_WSIT):
            us = sts_usable(act, v, capw)
            trow("W:" + jn, "%s, %s, %.1f V" % (posture, mlabel, v), st_ * k, pk * k, us, act["rated_torque_Nm"], ct * k)
            wade_worst[(jn, mlabel.split()[0], v)] = us / (pk * k)
# stated margins against recomputed
for key, v in (("12V", 12.0), ("10.8V", 10.8)):
    R.near("knee margin after cap at " + key, WT["knee"]["margin_after_cap"][key], sts_usable(STS50, v, capw) / knee_static_brief, tol_rel=0.01)
    R.near("hip roll margin after cap at " + key, WT["hip_roll"]["margin_after_cap"][key], sts_usable(STS50, v, capw) / roll_static, tol_rel=0.05)
    R.near("hip pitch margin after cap at " + key, WT["hip_pitch"]["margin_after_cap"][key], sts_usable(STS50, v, capw) / pitch_static, tol_rel=0.05)
    R.near("ankle margin after cap at " + key, WT["ankle"]["margin_after_cap"][key], sts_usable(STS15, v, capw) / ank_static, tol_rel=0.01)
for jn in ("hip_roll", "hip_pitch", "knee", "ankle_pitch"):
    for side in ("left",):
        stated = WJOINT["%s_%s" % (jn, side)]["required_peak_torque_Nm"]
        mine = [r for r in WADE_JOINTS if r[0] == jn][0][3]
        R.near("joint table required peak: " + jn, stated, mine, tol_rel=0.05, unit="N-m")
        stated_c = WJOINT["%s_%s" % (jn, side)]["required_continuous_torque_Nm"]
        mine_c = [r for r in WADE_JOINTS if r[0] == jn][0][4]
        R.near("joint table required continuous: " + jn, stated_c, mine_c, tol_rel=0.08, unit="N-m")

# ---- table and verdicts --------------------------------------------------
R.sub("Torque table (N-m). peak req = rule x static; usable = stall x V/V_rated x cap; SFp = usable / peak req; ratio = usable / static")
R.p("  %-14s %-46s %7s %8s %7s %6s %6s %6s %6s %6s" % ("joint", "worst-case posture", "static", "peak req", "usable", "SFp", "ratio", "rated", "cont", "SFc"))
worst_by_joint = {}
for jn, posture, st_, pk, us, rated, cont, note in TROWS:
    sfp = us / pk if pk > 0 else float("inf")
    ratio = us / st_ if st_ > 0 else float("inf")
    sfc = rated / cont if cont > 0 else float("inf")
    R.p("  %-14s %-46s %7.3f %8.3f %7.3f %6.2f %6s %6.2f %6.3f %6s"
        % (jn, posture[:46], st_, pk, us, sfp, ("%.2f" % ratio) if ratio < 99 else "-", rated, cont, ("%.2f" % sfc) if sfc < 99 else ">99"))
    w = worst_by_joint.setdefault(jn, [9e9, 9e9, 9e9, ""])
    is_cap = re.search(r"\bcap\b", posture) is not None
    if not is_cap and sfp < w[0]:
        w[0], w[3] = sfp, posture
    if is_cap and sfp < w[1]:
        w[1] = sfp
    w[2] = min(w[2], sfc)
R.p("")
for jn, (sf_design, sf_cap, sfc, where) in worst_by_joint.items():
    leg = jn.startswith("W:")
    unverified = " (actuator figures unverified)" if (leg or jn in ("DL/DR",)) else ""
    if sf_design >= 1.0:
        R.chk("%s peak torque" % jn, "PASS", "worst safety factor %.2f at design mass (%s)%s" % (sf_design, where, unverified))
    else:
        R.chk("%s peak torque" % jn, "FAIL", "safety factor %.2f at design mass (%s): below the %s rule%s"
              % (sf_design, where, ("%.1f x static" % LEG_RULE) if leg else "%.1f x static" % NONLEG_DYNAMIC, unverified))
    if sf_cap < 9e8:
        R.ok("%s peak torque at the hard-cap mass" % jn, sf_cap >= 1.0, "worst safety factor %.2f" % sf_cap, level="WARN")
    R.ok("%s continuous torque" % jn, sfc >= 1.25, "rated / continuous need = %.2f" % sfc, level="WARN" if sfc >= 1.0 else "FAIL")
# brief-02 floor: even at the cap mass and the sit voltage the legs must stay above the worst working robot
for jn in ("knee", "hip_roll", "hip_pitch"):
    row = [r for r in WADE_JOINTS if r[0] == jn][0]
    ratio = sts_usable(row[1], V_WSIT, capw) / (row[2] * wc_kg / wd_kg)
    R.ok("W:%s usable / static at cap mass and %.1f V stays above the %.1f floor of working robots" % (jn, V_WSIT, LEG_FLOOR), ratio >= LEG_FLOOR, "%.2f" % ratio)
# pinch force at the knee from the capped torque
knee_force = sts_usable(STS50, V_FULL, capw) / (link)
R.p("  knee capped torque at %.1f V = %.2f N-m -> %.0f N at the end of a %.0f mm link (gate GL6 measures pinch at the booted knee)"
    % (V_FULL, sts_usable(STS50, V_FULL, capw), knee_force, link * 1000))
# rig carriage
rig = WADE["single_leg_rig"]["carriage_mass_kg"]
R.near("single-leg rig carriage mass (design mass less the stance leg below the hip roll axis)", rig, m_car, tol_rel=0.02, unit="kg")
# supply range
R.ok("STS3250 supply range confirmed for a full 3S pack (12.6 V)", bool(STS50.get("supply_range_confirmed_to_12V6", False)),
     "brief 02 lists it at 6-12 V (unverified); a full 3S pack is 12.6 V. Open until the bench gate has run", level="WARN")

# ==========================================================================
# 3. POWER
# ==========================================================================
R.h("3. POWER BUDGET AND RUNTIME")
table = PWR["budget_table_W"]
modes = ("idle", "conversing", "moving")
idx_loss = next(i for i, r in enumerate(table) if r["load"].lower().startswith("converter loss"))
conv = {m: sum(r[m] for r in table[:idx_loss]) for m in modes}
direct = {m: sum(r[m] for r in table[idx_loss + 1:]) for m in modes}
stated_loss = table[idx_loss]
R.p("  %-12s %10s %10s %12s %12s %10s %10s" % ("mode", "5 V loads", "pack loads", "conv. loss", "pack loss", "total W", "stated W"))
mine = {}
for m in modes:
    closs = conv[m] * (1 / BUCK_EFFICIENCY - 1)
    sub = conv[m] + closs + direct[m]
    ploss = sub * PACK_HARNESS_LOSS
    mine[m] = sub + ploss
    R.p("  %-12s %10.2f %10.2f %12.2f %12.2f %10.2f %10.2f" % (m, conv[m], direct[m], closs, ploss, mine[m], PWR["budget_W"][m]))
    spec_sum = conv[m] + stated_loss[m] + direct[m]
    R.near("power table adds up: " + m, PWR["budget_W"][m], spec_sum, tol_abs=0.06, tol_rel=0, unit="W")
    R.near("stated converter loss row: " + m, stated_loss[m], 0.10 * conv[m], tol_abs=0.02, tol_rel=0, unit="W")
    R.ok("stated total within 5%% of the audit model (%.0f%% converters, %.1f%% pack and harness): %s" % (100 * BUCK_EFFICIENCY, 100 * PACK_HARNESS_LOSS, m),
         abs(PWR["budget_W"][m] - mine[m]) <= 0.05 * mine[m], "stated %.1f W, audit %.2f W" % (PWR["budget_W"][m], mine[m]))
mixed_stated = 0.6 * PWR["budget_W"]["idle"] + 0.3 * PWR["budget_W"]["conversing"] + 0.1 * PWR["budget_W"]["moving"]
R.near("mixed 60/30/10 average", PWR["budget_W"]["mixed_60_30_10"], mixed_stated, tol_abs=0.08, tol_rel=0, unit="W")
cap_wh = PWR["capacity_Ah"] * PWR["nominal_V"]
R.near("pack energy = Ah x nominal V", PWR["capacity_Wh"], cap_wh, tol_abs=0.1, tol_rel=0, unit="Wh")
R.ok("pack under the 100 Wh shipping threshold", PWR["capacity_Wh"] < 100)
usable = PWR["capacity_Wh"] * PWR["usable_fraction"]
R.near("usable energy", PWR["usable_Wh"], usable, tol_abs=0.05, tol_rel=0, unit="Wh")
reserve = S["safety_limits"]["battery"]["sit_and_dock_only_percent"] / 100.0
travel_wh = PWR["capacity_Wh"] * (1 - reserve)
R.sub("Runtime (h). Travel stops at the %.0f%% reserve, so moving and mixed use are limited to %.1f Wh; seated modes run to %.1f Wh"
      % (100 * reserve, travel_wh, usable))
R.p("  %-18s %10s %12s %12s" % ("mode", "stated h", "recomputed", "audit model"))
budget = dict(PWR["budget_W"])
for m, key in (("idle", "idle"), ("conversing", "conversing"), ("moving", "moving"), ("mixed", "mixed_60_30_10")):
    wh = travel_wh if m in ("moving", "mixed") else usable
    w_stated = budget[key]
    w_mine = mine[m] if m in mine else 0.6 * mine["idle"] + 0.3 * mine["conversing"] + 0.1 * mine["moving"]
    h_spec = wh / w_stated
    R.p("  %-18s %10.2f %12.2f %12.2f" % (m, PWR["runtime_h"][key], h_spec, wh / w_mine))
    R.near("runtime: " + m + " (stated watts, usable energy for that mode)", PWR["runtime_h"][key], h_spec, tol_abs=0.06, tol_rel=0, unit="h")
    R.near("runtime minutes: " + m, PWR["runtime_min"][key], 60 * h_spec, tol_abs=4, tol_rel=0, unit="min")
# charge time, CC to about 80% then taper (auditor's rule: CC time x 1.25)
chg = PWR["charger"]
t_chg = PWR["capacity_Ah"] / chg["charge_current_A"] * 1.25
R.near("full charge time (constant current plus taper)", chg["full_charge_h_estimate"], t_chg, tol_abs=0.25, tol_rel=0, unit="h")
dock_w = 15.0 * 3.0
need_w = chg["charge_current_A"] * PWR["full_V"] / 0.92 + PWR["budget_W"]["conversing"]
R.ok("pad supply covers charging plus a conversation", dock_w >= need_w, "15 V x 3 A = %.0f W available, %.0f W needed" % (dock_w, need_w))
# peak currents
R.sub("Peak currents (worst simultaneous case, auditor's estimate)")
small_servo_w = 4 * JOINT["H2"]["current_cap_A"] * 5.0
logic_w = sum(r["conversing"] for r in table[1:idx_loss - 1])
core_conv_w = (PI5_PEAK_W + logic_w + small_servo_w) / BUCK_EFFICIENCY
neck_a = 2 * STS3215_STALL_A * capn
core_peak_a = {v: core_conv_w / v + neck_a * v / 12.0 for v in (V_NOM, V_SIT)}
hips_a = 2 * STS3215_STALL_A * caph
drive_rail = [r for r in PWR["rails"] if r["name"] == "18V_DRIVE"][0]
drive_w = drive_rail["V"] * drive_rail["A"] / 0.88
pack_peak_a = core_peak_a[V_SIT] + hips_a * V_SIT / 12.0 + drive_w / V_SIT
R.p("  core through the keel: %.1f A at %.1f V, %.1f A at %.1f V (computer %.0f W peak, logic %.1f W, four small servos at their cap, both neck servos at their cap)"
    % (core_peak_a[V_NOM], V_NOM, core_peak_a[V_SIT], V_SIT, PI5_PEAK_W, logic_w))
R.p("  whole pack: %.1f A (adds both hips at their cap and the 18 V drive rail at its limit)" % pack_peak_a)
fuse_txt = next(p_["detail"] for p_ in S["keel_interface"]["pins"] if p_["name"] == "VBAT")
fuse_a = float(re.search(r"fused at ([\d.]+) A", fuse_txt).group(1))
vbat_pins = sum(1 for p_ in S["keel_interface"]["pins"] if p_["name"] == "VBAT")
R.ok("keel VBAT fuse above the core's worst simultaneous draw", fuse_a >= core_peak_a[V_SIT],
     "fuse %.1f A, worst case %.1f A" % (fuse_a, core_peak_a[V_SIT]))
R.ok("keel VBAT pins (5 A each, rating unverified) carry the fuse current", vbat_pins * 5.0 >= fuse_a, "%d pins, fuse %.1f A" % (vbat_pins, fuse_a))
m_core_claim = re.search(r"core draws at most ([\d.]+) A", S["keel_interface"]["power_rule"])
if m_core_claim:
    R.ok("stated core current limit is not below the worst simultaneous draw", float(m_core_claim.group(1)) >= core_peak_a[V_SIT],
         "stated %.1f A, worst case %.1f A" % (float(m_core_claim.group(1)), core_peak_a[V_SIT]))
R.ok("pack peak inside the cell rating (25 A, brief 03)", pack_peak_a <= 25.0, "%.1f A" % pack_peak_a)
# Wade
R.sub("Wade power")
WP = WADE["power"]
core_moving = sum(r["moving"] for r in table[:idx_loss]) / BUCK_EFFICIENCY + table[idx_loss + 1]["moving"]
# stance holding: I^2 R at the continuous torque shares, plus electronics and motion losses (auditor's estimate)
def hold_w(act, stall_a, tq):
    i = tq / act["stall_torque_Nm"] * stall_a
    return i * i * (act["voltage_V"] / stall_a)
legs_w = 2 * (hold_w(STS50, STS3250_STALL_A, WALK_CONTINUOUS * knee_static_brief) + hold_w(STS50, STS3250_STALL_A, 0.5 * roll_static)
              + hold_w(STS50, STS3250_STALL_A, 0.3 * pitch_static) + hold_w(STS15, STS3215_STALL_A, 0.4 * ank_static)) + 10 * 0.25
legs_w *= 1.6        # gearbox friction and motion, not just holding
walk_w = (core_moving + legs_w) * (1 + PACK_HARNESS_LOSS)
R.p("  core while moving %.1f W + ten leg servos %.1f W (auditor's estimate) = %.1f W; stated %.0f W" % (core_moving, legs_w, walk_w, WP["walking_W_estimate"]))
R.ok("stated walking power within 20% of the audit estimate", abs(WP["walking_W_estimate"] - walk_w) <= 0.2 * walk_w,
     "stated %.0f W, audit %.1f W" % (WP["walking_W_estimate"], walk_w), level="WARN")
wade_wh = WP["capacity_Wh"] * (1 - reserve)
R.near("Wade battery-only walking time (to the %.0f%% reserve)" % (100 * reserve), WP["walking_runtime_min_battery_only"], 60 * wade_wh / WP["walking_W_estimate"], tol_abs=3, tol_rel=0, unit="min")
leg_peak_a = 6 * STS3250_STALL_A * capw + 4 * STS3215_STALL_A * capw
R.ok("S pack cell rating (30 A) covers every leg servo at its cap at once", leg_peak_a <= 30.0, "%.1f A" % leg_peak_a, level="WARN")

# ==========================================================================
# 4. CENTRE OF MASS AND TIP-OVER
# ==========================================================================
R.h("4. CENTRE OF MASS AND TIP-OVER")
CM = S["centre_of_mass_mm"]
ST = S["stability"]
c_sit = POSES["seated"]["com"]
c_std = POSES["standing"]["com"]
c_tall = POSES["tall"]["com"]
for i, ax in enumerate("xyz"):
    R.near("centre of mass sitting, " + ax, CM["sitting"][i], c_sit[i], tol_abs=0.6, tol_rel=0, unit="mm")
for i, ax in enumerate("xyz"):
    R.near("centre of mass standing, " + ax, CM["standing"][i], c_std[i], tol_abs=0.6, tol_rel=0, unit="mm")
c_core, m_core = com_of([(q["mass_g"], pos(q)) for q in PARTS if q["assembly"] == "core"])
R.near("duck core centre of mass above the keel plane", CM["core_height_above_keel_plane"], c_core[2] - KEEL_Z, tol_abs=0.6, tol_rel=0, unit="mm")
R.near("stand pitch from the hip geometry", ST["stand_pitch_deg"], math.degrees(POSES["standing"]["th"]), tol_abs=0.15, tol_rel=0, unit="deg")
R.near("tall pitch from the hip geometry", ST["tall_pitch_deg"], math.degrees(POSES["tall"]["th"]), tol_abs=0.15, tol_rel=0, unit="deg")
R.near("seated hip angle", ST["hip_arm_deg"]["seated_float"], math.degrees(PHI_SEAT), tol_abs=0.15, tol_rel=0, unit="deg")
R.near("wheelbase standing", ST["wheelbase_mm"], POSES["standing"]["wheel"][0] - TAIL_AXLE[0], tol_abs=0.6, tol_rel=0, unit="mm")
R.near("wheel contact x seated", ST["wheel_contact_x_mm"]["seated"], POSES["seated"]["wheel"][0], tol_abs=0.3, tol_rel=0, unit="mm")
pads = GEOM["front_pads_xy"]
sup = {
    "sitting": ([(pads[0][0], pads[0][1]), (pads[1][0], pads[1][1]), (TAIL_AXLE[0], 0.0)], c_sit),
    "standing": ([(POSES["standing"]["wheel"][0], YW), (POSES["standing"]["wheel"][0], -YW), (TAIL_AXLE[0], 0.0)], c_std),
    "tall": ([(POSES["tall"]["wheel"][0], YW), (POSES["tall"]["wheel"][0], -YW), (TAIL_AXLE[0], 0.0)], c_tall),
}
# Revision C (P8): the tail wheel is a double-row omni wheel that stands on one roller row at a time, so the tail
# contact is taken on the row away from the tip side (stability.tail_wheel_roller_row_y_mm), the worst case. Without
# that field the old basis (tail wheel as a point on the centreline) is used.
_yrow = float(ST.get("tail_wheel_roller_row_y_mm", 0.0))
R.p("  support: pad centres (sitting) or tyre centres (standing, tall); tail wheel on the roller row %.1f mm off the centreline, on the side away from the tip" % _yrow)
R.p("  %-9s %-28s %10s %10s %12s" % ("pose", "centre of mass (x, y, z)", "min tip", "over", "margin mm"))
tips = {}
for name, (pts, c) in sup.items():
    ta = []
    for _s in ((1.0, -1.0) if _yrow else (0.0,)):
        _pts = [p for p in pts if p[0] != TAIL_AXLE[0]] + [(TAIL_AXLE[0], _s * _yrow)]
        ta += tip_angles(_pts, c)
    worst = min(ta, key=lambda t: t[0])
    tips[name] = worst
    R.p("  %-9s (%6.1f, %5.1f, %6.1f)      %8.1f deg  %-28s %6.1f" % (name, c[0], c[1], c[2], worst[0], edge_name(worst[2]), worst[1]))
    R.ok("tip-over angle, %s, at least 20 degrees" % name, worst[0] >= 20.0, "%.1f deg" % worst[0], level="WARN" if worst[0] >= 15 else "FAIL")
R.near("side tip angle standing", ST["side_tip_standing_deg"], tips["standing"][0], tol_abs=0.6, tol_rel=0, unit="deg")
R.near("side tip angle sitting", ST["side_tip_sitting_deg"], tips["sitting"][0], tol_abs=0.6, tol_rel=0, unit="deg")
share_pads = (c_sit[0] - TAIL_AXLE[0]) / (pads[0][0] - TAIL_AXLE[0])
R.near("pad load share sitting", ST["pad_load_share_sitting"], share_pads, tol_abs=0.01, tol_rel=0)
a_pitch = G * (POSES["standing"]["wheel"][0] - c_std[0]) / c_std[2]
R.near("deceleration that pitches it onto its bow", ST["pitch_over_limit_m_s2"], a_pitch, tol_rel=0.02, unit="m/s2")
if "brake_margin_quasi_static" in ST:
    # Revision B: the closed form is the quasi-static margin; brake_margin is the simulated step (dynamic) margin, which must meet the rule.
    R.near("brake margin, quasi-static (closed form)", ST["brake_margin_quasi_static"], a_pitch / brk, tol_rel=0.02)
    R.ok("brake margin for a step brake (simulated) meets the rule", ST["brake_margin"] >= ST["brake_margin_min_rule"],
         "%.2f (rule %.1f; tail lifts at %.2f m/s2 under a step)" % (ST["brake_margin"], ST["brake_margin_min_rule"], ST["pitch_over_step_m_s2"]))
    R.ok("step margin is below the quasi-static margin (overshoot can only reduce it)", ST["brake_margin"] <= ST["brake_margin_quasi_static"])
else:
    R.near("brake margin", ST["brake_margin"], a_pitch / brk, tol_rel=0.02)
R.near("centre of mass inboard of the wheel line, standing", ST["com_inboard_of_wheel_line_mm"], POSES["standing"]["wheel"][0] - c_std[0], tol_abs=1.0, tol_rel=0, unit="mm")
R.ok("firmware brake deceleration at least 2 x below pitch-over", a_pitch / brk >= 2.0, "%.2f x" % (a_pitch / brk))
if "sit_budget_ms" in S["safety_limits"]["brain_heartbeat"]:
    SB = S["safety_limits"]["brain_heartbeat"]["sit_budget_ms"]
    vb = S["safety_limits"]["wheels"]["speed_floor_confirmed_m_s"]
    sit_ms = (JOINT["HL"]["poses_deg"]["tall"] - ST["hip_arm_deg"]["seated_float"]) / S["safety_limits"]["brain_heartbeat"]["reflex_sit_rate_deg_s"] * 1000
    R.near("brain-lost sit budget: tall to sit at the reflex rate", SB["hips_tall_to_sit_at_45_deg_s"], sit_ms, tol_abs=1.0, tol_rel=0, unit="ms")
    if "brake_from_highest_wheel_speed" in SB:
        # Control lane Q21: highest wheel speed at the lowest brake rate of any mode, plus design-limit loop ticks.
        _brk_lo = min(brk, S["safety_limits"]["wheels"].get("slope_mode", {}).get("brake_m_s2", brk))
        R.near("brain-lost sit budget: brake from the highest wheel speed at the lowest brake rate", SB["brake_from_highest_wheel_speed"], 1000 * vb / _brk_lo, tol_abs=1.0, tol_rel=0, unit="ms")
        if "brake_from_floor_confirmed_cap" in SB:   # kept as the level figure for the body-side tools; not part of total (reconcile)
            R.near("brain-lost sit budget: level brake from the floor-confirmed cap (kept, not in the total)", SB["brake_from_floor_confirmed_cap"], 1000 * vb / brk, tol_abs=1.0, tol_rel=0, unit="ms")
            R.ok("brain-lost sit budget: total_terms name the terms of total", SB.get("total_terms") == ["brake_from_highest_wheel_speed", "hips_tall_to_sit_at_45_deg_s", "motor_enable_off_after_sit", "tick_allowance"], str(SB.get("total_terms")))
        _tick = S["realtime_controller"]["loop_timing"]["design_limit_period_ms"]
        R.near("brain-lost sit budget: six ticks of the design-limit loop", SB["tick_allowance"], 6 * _tick, tol_abs=0.5, tol_rel=0, unit="ms")
        tot = SB["brake_from_highest_wheel_speed"] + SB["hips_tall_to_sit_at_45_deg_s"] + SB["motor_enable_off_after_sit"] + SB["tick_allowance"]
        _det = S["safety_limits"]["brain_heartbeat"]["lost_ms"]
        R.ok("brain-lost: detection + sit budget leaves at least 100 ms of the deadline", SB["total"] == tot and _det + tot <= SB["deadline"] - 100,
             "%d + %d = %d ms of %d ms" % (_det, tot, _det + tot, SB["deadline"]))
        _mg = S["realtime_controller"]["loop_timing"].get("max_single_gap_ms")
        if _mg is not None:
            # Final-fix lane (final audit F7): six uneven ticks may each be as long as the loop rule's single-gap limit
            _un = _det + tot - SB["tick_allowance"] + 6 * _mg
            R.ok("brain-lost with six uneven ticks (each at most max_single_gap_ms) stays inside the deadline, and deadline_basis says so", _un <= SB["deadline"]
                 and ("which gives %d ms" % _un) in S["safety_limits"]["brain_heartbeat"]["deadline_basis"], "%d + %d - %d + 6 x %g = %d ms of %d ms" % (_det, tot, SB["tick_allowance"], _mg, _un, SB["deadline"]))
    else:
        R.near("brain-lost sit budget: brake from the floor-confirmed cap", SB["brake_from_floor_confirmed_cap"], 1000 * vb / brk, tol_abs=1.0, tol_rel=0, unit="ms")
        tot = SB["brake_from_floor_confirmed_cap"] + SB["hips_tall_to_sit_at_45_deg_s"] + SB["motor_enable_off_after_sit"]
        R.ok("brain-lost sit (brake + tall-to-sit + motor-enable off) inside the deadline", tot <= SB["deadline"] and SB["total"] == tot,
             "%d ms of %d ms" % (tot, SB["deadline"]))
if "slope" in S["safety_limits"]:
    SLP = S["safety_limits"]["slope"]
    R.ok("slope stop-and-sit angle is above the day-one rating", SLP["stop_and_sit_deg"] > S["undercarriages"]["glide"]["day_one_rating"]["slope_deg"])
    if SLP.get("first_failure_simulated_deg"):
        R.ok("slope stop-and-sit angle leaves a factor of 2 to the first simulated failure", SLP["first_failure_simulated_deg"] >= 2 * SLP["stop_and_sit_deg"],
             "first failure %.1f deg, rule %d deg" % (SLP["first_failure_simulated_deg"], SLP["stop_and_sit_deg"]))
    if SLP.get("first_failure_by_friction_deg"):
        _lo = min(SLP["first_failure_by_friction_deg"], key=float)
        R.ok("slope stop-and-sit angle is below the first simulated failure at the lowest friction tried (%s)" % _lo,
             SLP["first_failure_by_friction_deg"][_lo] > SLP["stop_and_sit_deg"],
             "first failure %.1f deg at friction %s, rule %d deg (%.1f times)" % (SLP["first_failure_by_friction_deg"][_lo], _lo, SLP["stop_and_sit_deg"],
                                                                              SLP["first_failure_by_friction_deg"][_lo] / SLP["stop_and_sit_deg"]))
for vkey in sorted(set(["0.20", "0.35"]) | set(ST["kinetic_energy_J"])):
    v = float(vkey)
    R.near("kinetic energy at %s m/s" % vkey, ST["kinetic_energy_J"][vkey], 0.5 * DESIGN_KG * v * v, tol_abs=0.002, tol_rel=0, unit="J")
R.near("fall energy from a 0.75 m desk", ST["fall_energy_from_0.75m_desk_J"], DESIGN_KG * G * 0.75, tol_rel=0.01, unit="J")
# Revision B (after audit, AF1): stopping distances use the stated worst-case edge-to-brake time when the spec gives one
_cl0 = S["safety_limits"]["cliff"]
react = _cl0["worst_case_edge_to_brake_ms"] / 1000.0 if "worst_case_edge_to_brake_ms" in _cl0 else 0.020
_stop_keys = [("forward_0.20", 0.20), ("forward_0.35", 0.35), ("reverse_0.10", 0.10)] + [
    (k, float(k.split("_")[1])) for k in ST["stop_distance_mm"] if k.split("_")[0] in ("forward", "reverse") and k not in ("forward_0.20", "forward_0.35", "reverse_0.10")]
for key, v in _stop_keys:
    R.near("stopping distance %s (%.0f ms to brake)" % (key, 1000 * react), ST["stop_distance_mm"][key], 1000 * (v * react + v * v / (2 * brk)), tol_abs=0.3, tol_rel=0, unit="mm")
if "worst_case_edge_to_brake_ms" in _cl0:
    _yaw = S["safety_limits"]["wheels"]["yaw_rate_deg_s"]
    if "tail_swing_radius_mm" in ST:
        _vt = ST["tail_swing_radius_mm"] / 1000.0 * math.radians(_yaw)
        R.near("tail swing speed at the yaw cap (%.0f deg/s)" % _yaw, ST["tail_swing_speed_m_s_at_yaw_cap"], _vt, tol_abs=0.002, tol_rel=0, unit="m/s")
    else:
        _vt = ST["tail_swing_speed_m_s_at_yaw_cap"]
    _st = 1000 * (_vt * react + _vt * _vt / (2 * brk))
    R.near("tail swing stopping distance at the yaw cap (%.0f ms to brake)" % (1000 * react), ST["stop_distance_mm"]["tail_swing_at_yaw_cap"], _st, tol_abs=0.3, tol_rel=0, unit="mm")
    _ls = ST["sensor_lead_mm"]["stern_outboard_of_tail_contact"]
    R.ok("stern cliff sensors stop the tail swing at the yaw cap with the reversing margin", _ls - _st >= _cl0["min_axle_to_edge_mm_reversing"],
         "lead %.0f mm, closed-form stop %.1f mm, margin %.1f mm, rule %d mm" % (_ls, _st, _ls - _st, _cl0["min_axle_to_edge_mm_reversing"]))
    # Re-check G3 (install lead): the stated margin is checked against its own arithmetic, and the rule text quotes it at the yaw cap
    if "tail_swing_margin_mm" in ST:
        R.near("tail swing margin at the yaw cap (stern lead less the closed-form stop, %.0f ms to brake)" % (1000 * react), ST["tail_swing_margin_mm"], _ls - _st,
               tol_abs=0.06, tol_rel=0, unit="mm")
        _tsr = re.search(r"at revision C's %g deg/s ([0-9.]+) mm" % _yaw, ST.get("tail_swing_rule", ""))
        R.ok("tail swing rule text quotes the stated margin at the yaw cap and the reversing rule (min_axle_to_edge_mm_reversing)",
             bool(_tsr) and abs(float(_tsr.group(1)) - ST["tail_swing_margin_mm"]) < 1e-9
             and ("min_axle_to_edge_mm_reversing, %d mm" % _cl0["min_axle_to_edge_mm_reversing"]) in ST.get("tail_swing_rule", ""),
             "text %s mm, field %g mm, rule %d mm" % (_tsr.group(1) if _tsr else "not stated", ST["tail_swing_margin_mm"], _cl0["min_axle_to_edge_mm_reversing"]))
    _sw = ST.get("tail_swing_simulated_mm", {})
    if _sw.get("worst_at_yaw_cap") is not None:
        R.ok("simulated turn on the spot beside a desk edge at the yaw cap meets the reversing margin", _sw["worst_at_yaw_cap"] >= _cl0["min_axle_to_edge_mm_reversing"]
             and not _sw.get("any_fell"), "worst %.1f mm over %s runs (rule %d mm)" % (_sw["worst_at_yaw_cap"], _sw.get("runs_each"), _cl0["min_axle_to_edge_mm_reversing"]))
lead = ST["sensor_lead_mm"]["bow_ahead_of_wheel_contact"]
CL = S["safety_limits"]["cliff"]
WL_ = S["safety_limits"]["wheels"]
if "worst_case_edge_to_brake_ms" in CL:
    # Revision B: the cliff timing is stated; check it adds up, and that the closed-form stop from each cap leaves the rule's margin.
    t_edge_brake = CL["sensor_sample_period_ms"] * CL["confirm_readings"] + CL["sensor_latency_ms"] + CL["reaction_ms"]
    _jit = S.get("realtime_controller", {}).get("loop_timing", {}).get("max_single_gap_ms")
    if _jit is not None:
        # Final-fix lane (final audit F1): a read falls on the first tick at or after its 10 ms mark, and the loop rule lets that tick be up to
        # max_single_gap_ms late; with no gap above the sample period no mark is skipped, so the worst case adds one gap.
        R.ok("loop rule's single-gap limit is at most the cliff sample period (no cliff reading mark is skipped)", _jit <= CL["sensor_sample_period_ms"],
             "%g ms, sample period %g ms" % (_jit, CL["sensor_sample_period_ms"]))
        t_edge_brake += _jit
        R.near("cliff edge-to-brake time (sampling x readings + single-gap jitter + latency + reaction)", CL["worst_case_edge_to_brake_ms"], t_edge_brake, tol_abs=0.01, tol_rel=0, unit="ms")
    else:
        R.near("cliff edge-to-brake time (sampling x readings + latency + reaction)", CL["worst_case_edge_to_brake_ms"], t_edge_brake, tol_abs=0.01, tol_rel=0, unit="ms")
    tw = t_edge_brake / 1000.0
    v0 = WL_["speed_m_s"]
    stop0 = 1000 * (v0 * tw + v0 * v0 / (2 * brk))
    R.ok("bow cliff lead covers the stop from the cliff-only cap (%.2f m/s) with the worst-case timing and the rule margin" % v0,
         lead - stop0 >= CL["min_axle_to_edge_mm_worst_case"], "lead %.0f mm, closed-form stop %.1f mm, margin %.1f mm, rule %d mm"
         % (lead, stop0, lead - stop0, CL["min_axle_to_edge_mm_worst_case"]))
    vc = WL_["speed_floor_confirmed_m_s"]
    stopc = 1000 * (vc * tw + vc * vc / (2 * brk))
    R.ok("bow cliff lead alone covers the stop from the floor-confirmed cap (%.2f m/s) with the single-fault margin (depth sensor wrongly confirming)" % vc,
         lead - stopc >= CL["min_axle_to_edge_mm_single_fault"], "lead %.0f mm, closed-form stop %.1f mm, margin %.1f mm, rule %d mm"
         % (lead, stopc, lead - stopc, CL["min_axle_to_edge_mm_single_fault"]))
    vr = WL_["reverse_m_s"]
    stopr = 1000 * (vr * tw + vr * vr / (2 * brk))
    leadr = ST["sensor_lead_mm"]["stern_behind_tail_contact"]
    R.ok("stern cliff lead covers the stop from the reverse cap (%.2f m/s) with the reversing margin" % vr,
         leadr - stopr >= CL["min_axle_to_edge_mm_reversing"], "lead %.0f mm, closed-form stop %.1f mm, margin %.1f mm, rule %d mm"
         % (leadr, stopr, leadr - stopr, CL["min_axle_to_edge_mm_reversing"]))
    fc = WL_["floor_confirmation"]
    t_conf = (fc["consecutive_frames"] / fc["frame_rate_hz"]) + tw
    d_slow = 1000 * (vc * t_conf + (vc * vc - v0 * v0) / (2 * brk))
    R.ok("depth confirmation distance covers slowing to the cliff-only cap before the confirmed floor ends",
         fc["distance_ahead_of_wheel_contact_mm"] - d_slow >= lead, "confirm %d mm ahead; slowing takes %.1f mm; %.1f mm left (must be at least the %d mm lead)"
         % (fc["distance_ahead_of_wheel_contact_mm"], d_slow, fc["distance_ahead_of_wheel_contact_mm"] - d_slow, lead))
    sem = ST.get("edge_stop_margin_mm", {})
    if sem.get("cliff_only_worst") is not None:
        R.ok("simulated worst-case edge margin at the cliff-only cap meets the rule", sem["cliff_only_worst"] >= CL["min_axle_to_edge_mm_worst_case"],
             "%.1f mm (rule %d)" % (sem["cliff_only_worst"], CL["min_axle_to_edge_mm_worst_case"]))
        R.ok("simulated worst-case edge margin with the depth rule meets the rule", sem["depth_rule_worst"] >= CL["min_axle_to_edge_mm_worst_case"],
             "%.1f mm (rule %d)" % (sem["depth_rule_worst"], CL["min_axle_to_edge_mm_worst_case"]))
        R.ok("simulated worst-case reversing edge margin meets the rule", sem["reversing_worst"] >= CL["min_axle_to_edge_mm_reversing"],
             "%.1f mm (rule %d)" % (sem["reversing_worst"], CL["min_axle_to_edge_mm_reversing"]))
        R.ok("simulated single-fault edge margin at the floor-confirmed cap meets the rule", sem["depth_fault_worst"] >= CL["min_axle_to_edge_mm_single_fault"],
             "%.1f mm (rule %d)" % (sem["depth_fault_worst"], CL["min_axle_to_edge_mm_single_fault"]))
else:
    R.ok("bow cliff lead covers the stop from the default speed with a 40 ms reaction", lead >= 1000 * (0.20 * 0.040 + 0.04 / (2 * brk)),
         "lead %.0f mm, stop %.1f mm" % (lead, 1000 * (0.20 * 0.040 + 0.04 / (2 * brk))))
    R.ok("bow cliff lead alone covers the stop from 0.35 m/s with a 40 ms reaction", lead >= 1000 * (0.35 * 0.040 + 0.35 ** 2 / (2 * brk)),
         "lead %.0f mm, stop %.1f mm: the top speed depends on the depth sensor's floor confirmation, as the specification says"
         % (lead, 1000 * (0.35 * 0.040 + 0.35 ** 2 / (2 * brk))), level="WARN")

R.sub("Wade with the duck, ready stance")
c_w, m_w = com_of([(m, r) for m, r, _, _ in W_ALL])
R.p("  centre of mass (%.1f, %.1f, %.1f) mm; %.0f g roll-up" % (c_w[0], c_w[1], c_w[2], m_w))
R.near("Wade centre of mass height", WADE["centre_of_mass_height_mm_estimate"], c_w[2], tol_abs=4.0, tol_rel=0, unit="mm")
if "tip_over_double_support_deg" in WADE:
    _t = {edge_name(t[2]).split()[0]: t[0] for t in tip_angles([(WL["ankle_to_toe"], s_ * (WL["hip_spacing"] + WL["foot_width"]) / 2) for s_ in (1, -1)]
                                                           + [(-WL["ankle_to_heel"], s_ * (WL["hip_spacing"] + WL["foot_width"]) / 2) for s_ in (1, -1)], c_w)}
    R.near("Wade tip angle backward, both feet", WADE["tip_over_double_support_deg"]["rear"], _t["rear"], tol_abs=0.4, tol_rel=0, unit="deg")
    R.near("Wade tip angle forward, both feet", WADE["tip_over_double_support_deg"]["front"], _t["front"], tol_abs=0.4, tol_rel=0, unit="deg")
R.near("Wade fall energy from standing", WADE["fall_energy_from_standing_J"], wd_kg * G * c_w[2] / 1000.0, tol_rel=0.03, unit="J")
toe, heel, fw = WL["ankle_to_toe"], WL["ankle_to_heel"], WL["foot_width"] / 2.0
feet = []
for sy in (1, -1):
    yc = sy * WL["hip_spacing"] / 2.0
    feet += [(toe, yc + fw), (toe, yc - fw), (-heel, yc + fw), (-heel, yc - fw)]
ta = tip_angles(feet, c_w)
wade_tip = min(ta, key=lambda t: t[0])
worst = wade_tip
R.p("  double support: min tip angle %.1f deg over the %s (margin %.1f mm)" % (worst[0], edge_name(worst[2]), worst[1]))
for t in ta:
    R.p("      %-12s %5.1f deg  (%.1f mm)" % (edge_name(t[2]), t[0], t[1]))
R.ok("Wade centre of mass inside both feet with at least 8 degrees every way", worst[0] >= 8.0, "%.1f deg" % worst[0], level="WARN")
foot_c = (toe - heel) / 2.0
R.ok("Wade centre of mass within 15 mm of the foot centre fore and aft", abs(c_w[0] - foot_c) <= 15.0,
     "centre of mass x = %.1f mm, foot centre x = %.1f mm" % (c_w[0], foot_c), level="WARN")
R.p("  single support needs the centre of mass moved %.0f mm sideways over the stance foot (hip roll and the waddle do this)" % (WL["hip_spacing"] / 2.0 - abs(c_w[1])))

# ==========================================================================
# 5. BILL OF MATERIALS
# ==========================================================================
R.h("5. BILL OF MATERIALS")
bom = S["bom_prototype"]
bad_lines = [b["item"] for b in bom if abs(b["qty"] * b["unit_usd"] - b["line_usd"]) > 0.005]
R.ok("every prototype line = quantity x unit price", not bad_lines, ", ".join(bad_lines))
gsum = {}
for b in bom:
    gsum[b["group"]] = gsum.get(b["group"], 0) + b["line_usd"]
for gname, val in S["bom_prototype_groups_usd"].items():
    R.near("prototype group: " + gname, val, gsum.get(gname, 0), tol_abs=0.005, tol_rel=0, unit="USD")
total = sum(b["line_usd"] for b in bom)
PR = S["price"]
R.near("prototype total", PR["prototype_bom_usd"], total, tol_abs=0.005, tol_rel=0, unit="USD")
R.near("first-unit budget = total x 1.15, rounded to 10", PR["prototype_first_unit_budget_usd"], total * 1.15, tol_abs=6, tol_rel=0, unit="USD")
R.ok("no prototype price is marked verified without a source", all(not b["verified"] for b in bom))
text = " | ".join(b["item"].lower() for b in bom)
for a in S["actuators"]:
    key = a["model"].split(",")[0].split(" (")[0].lower().replace(" 12 v", "")
    line = next((b for b in bom if key in b["item"].lower() or ("hub motor" in key and "hub motor" in b["item"].lower())), None)
    R.ok("BOM carries %s x%d" % (a["model"], a["qty"]), line is not None and line["qty"] >= a["qty"],
         ("qty %d" % line["qty"]) if line else "missing")
need = {"computer": "raspberry pi 5", "spine controller": "pico 2", "microphone array": "xvf3800", "speaker": "speaker", "camera": "camera",
        "depth sensor": "vl53l8cx", "cliff sensors": "cliff", "inertial sensor": "bno085", "eye displays": "amoled", "cells": "cells",
        "charger": "charge", "5 V converters": "buck", "18 V boost": "boost", "pad": "pad", "wall adapter": "adapter", "keel plates": "keel plate",
        "tail omni wheel": "omni", "exhaust fan": "fan", "bumper and hatch microswitches": "microswitch", "touch controller": "mpr121",
        "battery monitor": "battery monitor", "usb hub": "hub board", "identity memory": "identity"}
for label, kw in need.items():
    R.ok("BOM covers: " + label, kw in text, "" if kw in text else "no line mentions '%s' although the parts table needs it" % kw)
R.sub("Wade prototype kit")
wb = WADE["bom_prototype"]
R.ok("every Wade line = quantity x unit price", all(abs(b["qty"] * b["unit_usd"] - b["line_usd"]) < 0.005 for b in wb))
R.near("Wade kit total", WADE["bom_prototype_usd"], sum(b["line_usd"] for b in wb), tol_abs=0.005, tol_rel=0, unit="USD")
R.sub("Production estimate and price")
PE = S["bom_production_estimate"]
mat = sum(l["usd"] for l in PE["lines"])
R.near("production materials", PE["materials_usd"], mat, tol_abs=0.5, tol_rel=0, unit="USD")
subt = mat + PE["assembly_and_test_usd"]
R.near("subtotal", PE["subtotal_usd"], subt, tol_abs=0.5, tol_rel=0, unit="USD")
R.near("factory margin 10%", PE["factory_margin_usd"], 0.10 * subt, tol_abs=0.6, tol_rel=0, unit="USD")
exw = subt + PE["factory_margin_usd"]
R.near("ex-works", PE["ex_works_usd"], exw, tol_abs=0.5, tol_rel=0, unit="USD")
per_unit = sum(PR["per_unit_usd"].values())
for key, f in (("low_10pct", 1.10), ("mid_20pct", 1.20), ("high_35pct", 1.35)):
    landed = exw * f
    R.near("landed " + key, PE["landed_usd"][key], landed, tol_abs=0.6, tol_rel=0, unit="USD")
    contrib = PR["retail_usd"] - PE["landed_usd"][key] - per_unit
    R.near("contribution " + key, PR["contribution_usd"][key], contrib, tol_abs=0.6, tol_rel=0, unit="USD")
    R.near("contribution share " + key, PR["contribution_fraction"][key], contrib / PR["retail_usd"], tol_abs=0.006, tol_rel=0)
ptext = " | ".join(l["line"].lower() for l in PE["lines"])
for label, kw in (("computer", "compute module"), ("hub motors", "hub motor"), ("battery", "battery"), ("pad and adapter", "pad"), ("tail omni wheel", "omni"),
                  ("exhaust fan", "fan"), ("bumper and hatch switches", "switches"), ("packaging", "packaging")):
    R.ok("production estimate covers: " + label, kw in ptext)
R.near("production materials in the price block", PR["production_bom_usd_at_1k"], mat, tol_abs=0.5, tol_rel=0, unit="USD")
R.near("retail multiple of materials", PR["retail_multiple_of_materials"], PR["retail_usd"] / mat, tol_abs=0.006, tol_rel=0)
R.ok("retail at or above brief 05's 2.5 x floor for direct sales", PR["retail_usd"] >= 2.5 * mat, "floor %.0f USD" % (2.5 * mat))
R.near("payment fees 3%", PR["per_unit_usd"]["payment_fees_3pct"], 0.03 * PR["retail_usd"], tol_abs=0.6, tol_rel=0, unit="USD")
R.near("warranty reserve 6%", PR["per_unit_usd"]["warranty_and_returns_reserve_6pct"], 0.06 * PR["retail_usd"], tol_abs=0.6, tol_rel=0, unit="USD")
R.ok("retail is not a subsidised USD 399 match (constraint 9)", PR["retail_usd"] > 600)

# ==========================================================================
# 6. GEOMETRY
# ==========================================================================
R.h("6. GEOMETRIC SANITY")
ENV = S["envelope_mm"]
xs = []
for lm in S["landmarks"]:
    xs += [float(v) for v in re.findall(r"[-+]?\d+\.?\d*", lm["x"])]
X_MIN, X_MAX = min(xs), max(xs)
R.near("envelope depth = bill tip to tail tip in the landmark table", ENV["depth"], X_MAX - X_MIN, tol_abs=0.5, tol_rel=0, unit="mm")
R.near("turning circle about the axle midpoint", ENV["notes"]["turning_circle_diameter_about_axle_midpoint"],
       2 * max(abs(X_MIN - POSES["standing"]["wheel"][0]), abs(X_MAX - POSES["standing"]["wheel"][0])), tol_abs=2.0, tol_rel=0, unit="mm")
rise = lambda name: (body_to_world(n1o, POSES[name]["th"])[1] - n1o[1])
R.near("rise at the collar, standing", ST["rise_at_collar_mm"]["stand"], rise("standing"), tol_abs=0.5, tol_rel=0, unit="mm")
# Revision B: the height is the crest tip carried round the tail-wheel axle with the body (rigid rotation), not the
# sitting height plus the rise at the collar (revision A method, which overstated it by 10 to 17 mm; cad CHECK_REPORT).
_C1 = JOINT["C1"]
if "blade_mm" in _C1:
    _a = (max(_C1["range_deg"]) - _C1["crown_reference_deg_below_horizontal"]) * RAD
    _tip = np.array([_C1["origin_mm"][0] - _C1["blade_mm"]["length_pivot_to_tip"] * math.cos(_a),
                     _C1["origin_mm"][2] + _C1["blade_mm"]["length_pivot_to_tip"] * math.sin(_a)])
    R.near("height sitting, crest up (crest tip of the straight top edge)", ENV["height"], _tip[1], tol_abs=1.0, tol_rel=0, unit="mm")
    R.near("height standing, crest up (crest tip turned about the tail-wheel axle)", ENV["notes"]["height_standing_crest_up"],
           body_to_world(_tip, POSES["standing"]["th"])[1], tol_abs=1.0, tol_rel=0, unit="mm")
    R.near("height tall pose, crest up (crest tip turned about the tail-wheel axle)", ENV["notes"]["height_tall_pose_crest_up"],
           body_to_world(_tip, POSES["tall"]["th"])[1], tol_abs=1.0, tol_rel=0, unit="mm")
else:
    R.near("height standing, crest up", ENV["notes"]["height_standing_crest_up"], ENV["height"] + rise("standing"), tol_abs=1.5, tol_rel=0, unit="mm")
    R.near("height tall pose, crest up", ENV["notes"]["height_tall_pose_crest_up"], ENV["height"] + rise("tall"), tol_abs=3.5, tol_rel=0, unit="mm")
wade_h = WADE_KEEL_Z + (ENV["height"] - KEEL_Z)
R.near("Wade height with the duck, ready stance, crest up", WADE["envelope_with_duck_mm"]["height_ready_stance"], wade_h, tol_abs=1.0, tol_rel=0, unit="mm")


def extent(q, p=None):
    c = pos(q) if p is None else p
    h = box(q) / 2.0
    return c - h, c + h


R.sub("Parts inside the envelope")
TOL = 3.0
lo_env = np.array([X_MIN, -ENV["width"] / 2.0, 0.0]) - TOL
hi_env = np.array([X_MAX, ENV["width"] / 2.0, ENV["height"]]) + TOL
outside = []
for q in PARTS:
    lo, hi = extent(q)
    if (lo < lo_env).any() or (hi > hi_env).any():
        outside.append("%s (%s to %s)" % (q["name"], np.round(lo, 0).tolist(), np.round(hi, 0).tolist()))
R.ok("all %d default-robot parts inside the %d x %d x %d envelope" % (len(PARTS), ENV["depth"], ENV["width"], ENV["height"]), not outside, "; ".join(outside))
# host bodies
def lm_range(feature, key):
    lm = next(l for l in S["landmarks"] if l["feature"].startswith(feature))
    v = [float(t) for t in re.findall(r"[-+]?\d+\.?\d*", lm[key].replace("+/-", ""))]
    return (min(v), max(v)) if len(v) > 1 else (-v[0], v[0])


hx, hy, hz = lm_range("Head", "x"), lm_range("Head", "y"), lm_range("Head", "z")
tx, ty, tz = lm_range("Torso", "x"), lm_range("Torso", "y"), lm_range("Torso", "z")
HOST = {
    "head": (np.array([hx[0], hy[0], hz[0]]), np.array([lm_range("Bill", "x")[1], hy[1], float(ENV["height"])])),
    "torso": (np.array([lm_range("Tail", "x")[0], ty[0] - 4, tz[0]]), np.array([tx[1], ty[1] + 4, lm_range("Tail", "z")[1]])),
}
EYE_HALF = ENV["notes"].get("head_width_across_eye_bezels", 2 * hy[1]) / 2.0
for gname, (lo_h, hi_h) in HOST.items():
    bad = []
    for q in PARTS:
        if q.get("group") != gname:
            continue
        lo, hi = extent(q)
        lo_x, hi_x = lo_h.copy(), hi_h.copy()
        if q["name"].startswith("eye_module"):
            lo_x[1], hi_x[1] = -EYE_HALF, EYE_HALF       # the eye bezels stand proud of the egg, as the landmark table says
        over = max((lo_x - lo).max(), (hi - hi_x).max())
        if over > 4.0:
            bad.append("%s by %.0f mm" % (q["name"], over))
    R.ok("%s parts inside the %s outline of the landmark table" % (gname, gname), not bad, "; ".join(bad), level="WARN")
# hull plan: glide parts inside hull, fenders and skeg in y
bad = []
for q in PARTS:
    if q["assembly"] != "glide" or any(k in q["name"] for k in ("fender", "hub_motor", "cliff")):
        continue
    lo, hi = extent(q)
    half = 66.0
    if max(abs(lo[1]), abs(hi[1])) > half + 2.0:
        bad.append("%s reaches y = %.0f mm (hull half-width %.0f)" % (q["name"], max(abs(lo[1]), abs(hi[1])), half))
R.ok("Glide parts inside the hull plan", not bad, "; ".join(bad))
# Wade envelope
WE = WADE["envelope_with_duck_mm"]
lo_w = np.array([X_MIN, -WE["width"] / 2.0, 0.0]) - TOL
hi_w = np.array([X_MAX, WE["width"] / 2.0, WADE_KEEL_Z]) + TOL
outside = []
for q in WPARTS:
    lo, hi = extent(q)
    if (lo < lo_w).any() or (hi > hi_w).any():
        outside.append("%s (%s to %s)" % (q["name"], np.round(lo, 0).tolist(), np.round(hi, 0).tolist()))
R.ok("all %d Wade parts below the keel plane and inside %d mm width" % (len(WPARTS), WE["width"]), not outside, "; ".join(outside))

R.sub("Joint origins against actuators (origin inside the actuator's box; shaft dimension along the joint axis)")
SHAFT = {"Feetech STS3215 12 V": (35.0, (45.0, 25.0, 35.0)), "Feetech STS3250": (35.0, (45.0, 25.0, 35.0)), "Dynamixel XL330-M288-T": (26.0, (20.0, 34.0, 26.0))}
JMAP = {"N1": "servo_N1_neck_base", "N2": "servo_N2_neck_elbow", "H1": "servo_H1_head_yaw", "H2": "servo_H2_head_pitch", "H3": "servo_H3_head_roll",
        "T1": "servo_T1_tail", "HL": "servo_HL_hip_left", "HR": "servo_HR_hip_right", "DL": "hub_motor_left", "DR": "hub_motor_right"}


def joint_check(jname, j, q):
    o = np.array(j["origin_mm"], float)
    lo, hi = extent(q)
    axis = np.abs(np.array(j["axis"], float))
    k = int(np.argmax(axis))
    slack = np.full(3, 2.0)
    slack[k] = 16.0                      # horn, bracket and idler along the shaft
    inside = ((o >= lo - slack) & (o <= hi + slack)).all()
    R.ok("%s origin at its actuator %s" % (jname, q["name"]), inside,
         "origin %s, actuator box %s to %s" % (o.tolist(), np.round(lo, 1).tolist(), np.round(hi, 1).tolist()))
    if j["actuator"] in SHAFT:
        want, dims = SHAFT[j["actuator"]]
        R.ok("%s actuator box is a real %s and its shaft lies along the joint axis" % (jname, j["actuator"]),
             sorted(box(q).tolist()) == sorted(dims) and abs(box(q)[k] - want) < 0.6,
             "box %s, joint axis along %s, shaft dimension should be %.0f mm there" % (box(q).tolist(), "xyz"[k], want))


for key, pname in JMAP.items():
    joint_check(key, JOINT[key], part(pname))
for jn, j in WJOINT.items():
    kind, side = jn.rsplit("_", 1)
    pname = {"hip_yaw": "servo_hip_yaw_", "hip_roll": "servo_hip_roll_", "hip_pitch": "servo_hip_pitch_", "knee": "servo_knee_", "ankle_pitch": "servo_ankle_"}[kind] + side
    if side == "left":
        joint_check("W:" + jn, j, part(pname, WPARTS))
    else:
        l = part(pname.replace("_right", "_left"), WPARTS)
        r = part(pname, WPARTS)
        R.ok("W:%s mirrors the left side" % jn, np.allclose(pos(l) * [1, -1, 1], pos(r)) and box(l).tolist() == box(r).tolist()
             and np.allclose(np.array(WJOINT[jn.replace("_right", "_left")]["origin_mm"]) * [1, -1, 1], j["origin_mm"]))
# neck width
neck_w = float(re.search(r"Neck is (\d+) wide", next(l["note"] for l in S["landmarks"] if l["feature"].startswith("Wrist"))).group(1))
R.ok("neck width holds an STS3215 across the pitch axis (35 mm body plus horn and idler, about 44 mm)", neck_w >= 44, "stated %.0f mm" % neck_w)
# swing arm
R.near("swing arm length from the seated wheel and hip positions", ARM, float(np.hypot(*(np.array(JOINT["DL"]["origin_mm"])[[0, 2]] - HIP))), tol_abs=0.3, tol_rel=0, unit="mm")
R.near("track from the wheel joints", ST["track_mm"], 2 * JOINT["DL"]["origin_mm"][1], tol_abs=0.1, tol_rel=0, unit="mm")
# dock
dk = S["dock"]
dp = np.array(dk["dock_point_on_robot_mm"], float)
r_drive = float(np.hypot(POSES["standing"]["wheel"][0] - dp[0], YW - dp[1]))
r_tail = float(abs(TAIL_AXLE[0] - dp[0]))
groove = dk["wheel_groove"]
R.ok("all three wheels sit in the pad groove", abs(r_drive - groove["radius_mm"]) <= groove["width_mm"] / 2 - 4 and abs(r_tail - groove["radius_mm"]) <= groove["width_mm"] / 2 - 4,
     "drive wheels at %.1f mm, tail wheel at %.1f mm, groove %.0f +/- %.0f mm" % (r_drive, r_tail, groove["radius_mm"], groove["width_mm"] / 2))
R.ok("pad is wider than the wheel circle", dk["size_mm"]["diameter"] / 2 >= groove["radius_mm"] + groove["width_mm"] / 2 + 10)

R.sub("Tables that must agree with each other")
# Revision B (after audit, AF3): the keel interface is a hard limit. Every value revision A gave must be unchanged
_reva_path = os.path.join(HERE, "..", "spec.json")
# Revision C (merge lane): revision B ran this check only in a folder named rev-b, so in design/ and in design/rev-c it
# was silently skipped. Elsewhere it now compares with revision A's file (design/spec.revA.json) wherever that file is. The one hard-limit
# change revision C proposes (P1, front keel screws moved inboard) is listed below; it is reported as a WARN awaiting
# the lead's approval (FOUNDER_DECISIONS_REVC.md), and any other changed keel value still FAILs.
# Revision C (audit-fix, A7): the exemption is pinned to the exact proposed values, not only to the paths; any other value
# at these paths FAILs like any other keel change.  After the lead approves decision 19, APPLY.md step 1 renames this to
# KEEL_CHANGES_APPROVED and the WARN becomes an INFO line naming the approval.
REVC_KEEL_CHANGES_AWAITING_APPROVAL = {
    "keel_interface.mechanical.bolt_pattern_mm.positions[0][1]": 8,
    "keel_interface.mechanical.bolt_pattern_mm.positions[1][1]": -8,
    "keel_interface.mechanical.bolt_pattern_mm.y": 16,
    "keel_interface.mechanical.undercarriage_plate": "6061 aluminium, 96 x 64 x 3 mm, four 4.5 mm clearance holes on the revision C pattern (front pair 16 apart, rear pair 50 apart)",
    "keel_interface.mechanical.core_plate": "6061 aluminium, 96 x 64 x 4 mm, four tapped M4 holes on the revision C pattern (front pair 16 apart, rear pair 50 apart)"}


def _keel_value(path):
    cur = S
    for key, idx in re.findall(r"\.?([^.\[\]]+)|\[(\d+)\]", path):
        cur = cur[key] if key else cur[int(idx)]
    return cur
_REVC = str(S.get("revision", "")).startswith("C")
if os.path.basename(os.path.abspath(HERE)) != "rev-b":
    # design/rev-c keeps revision A's file one level up; design/ keeps it beside budgets.py
    _reva_path = next((q for q in (os.path.join(HERE, "..", "spec.revA.json"), os.path.join(HERE, "spec.revA.json")) if os.path.exists(q)), "")
if _reva_path and os.path.exists(_reva_path):
    with open(_reva_path, encoding="utf-8") as _fh:
        _KA = json.load(_fh)["keel_interface"]
    _diffs = []

    def _cmp(a, b, path):
        if isinstance(a, dict):
            if not isinstance(b, dict):
                _diffs.append(path); return
            for k in a:
                _cmp(a[k], b.get(k, "<absent>"), path + "." + k)
        elif isinstance(a, list):
            if not isinstance(b, list) or len(a) != len(b):
                _diffs.append(path); return
            for i, (x, y) in enumerate(zip(a, b)):
                _cmp(x, y, "%s[%d]" % (path, i))
        elif a != b:
            _diffs.append(path)
    _cmp(_KA, S["keel_interface"], "keel_interface")
    _added = sorted(set(S["keel_interface"]) - set(_KA)) + ["mechanical." + k for k in sorted(set(S["keel_interface"]["mechanical"]) - set(_KA["mechanical"]))]
    _pending = [d for d in _diffs if _REVC and d in REVC_KEEL_CHANGES_AWAITING_APPROVAL and _keel_value(d) == REVC_KEEL_CHANGES_AWAITING_APPROVAL[d]]
    _other = [d for d in _diffs if d not in _pending]
    R.ok("keel interface: every revision A value unchanged (hard limit)", not _other,
         ("changed: " + ", ".join(_other)) if _other else "0 of revision A's values changed outside the listed revision C change; additions for the lead to approve: %s" % (", ".join(_added) or "none"))
    _bp = S["keel_interface"]["mechanical"]["bolt_pattern_mm"]
    _pos = _bp["positions"]
    _fr = sorted(p[1] for p in _pos if p[0] > 0)
    _rr = sorted(p[1] for p in _pos if p[0] < 0)
    _xs = sorted(set(p[0] for p in _pos))
    R.ok("keel bolt pattern: x, y (front) and y_rear equal the spacings of the four positions",
         len(_fr) == 2 and len(_rr) == 2 and _bp["x"] == _xs[-1] - _xs[0] and _bp["y"] == _fr[1] - _fr[0] and _bp.get("y_rear", _bp["y"]) == _rr[1] - _rr[0],
         "x %s, y %s, y_rear %s against positions %s" % (_bp["x"], _bp["y"], _bp.get("y_rear"), _pos))
    if _REVC:
        R.ok("keel interface: revision C hard-limit change awaiting the lead's approval (P1)", not _pending, level="WARN", detail=
               "changed: " + ", ".join(_pending))
gl = S["undercarriages"]["glide"]
R.ok("Glide part list matches the parts table", sorted(gl["parts"]) == sorted(q["name"] for q in PARTS if q["assembly"] == "glide"))
R.ok("Glide joint list matches the joint table", sorted(gl["joints"]) == sorted(j["name"] for j in S["joints"] if j["assembly"] == "glide"))
SL = S["safety_limits"]
bad = [k for k, v in SL["joint_speed_deg_s"].items() if k != "hips" and JOINT[k].get("speed_cap_deg_s") != v]
if JOINT["HL"].get("speed_cap_deg_s") != SL["joint_speed_deg_s"]["hips"]:
    bad.append("hips")
R.ok("joint speed caps in the safety table match the joint table", not bad, ", ".join(bad))
R.ok("torque caps in the safety table match the joint table",
     SL["torque"]["neck_STS3215_fraction_of_stall"] == JOINT["N1"]["torque_cap_fraction"] == JOINT["N2"]["torque_cap_fraction"]
     and SL["torque"]["hips_standing_fraction"] == JOINT["HL"]["torque_cap_fraction"] and SL["torque"]["XL330_current_A"] == JOINT["H1"]["current_cap_A"]
     and WADE["torque_checks"]["torque_cap_fraction"] == WADE["limits"]["leg_torque_cap_fraction"])
R.ok("wheel speed caps in the safety table match the joint table",
     SL["wheels"]["speed_m_s"] == JOINT["DL"]["speed_cap_m_s"] and SL["wheels"]["speed_floor_confirmed_m_s"] == JOINT["DL"]["speed_cap_floor_confirmed_m_s"])
look = next(t for t in S["body_tools"] if t["name"] == "look")["args"]
_env = S["safety_limits"].get("neck_head_keepout", {}).get("envelope_deg", {})
if "head_clearance" in S["safety_limits"].get("neck_head_keepout", {}):
    # Poses lane (Q19, Q23): the look tool's angles are the envelope's yaw range and head-pitch band, not the joint table's hard range.
    R.ok("look tool angles equal the envelope's H1 range and H2 band", look["yaw_deg"] == "%g..%g" % tuple(_env["H1"]) and look["pitch_deg"] == "%g..%g" % tuple(_env["H2"]),
         "yaw %s, pitch %s; envelope H1 %s, H2 %s" % (look["yaw_deg"], look["pitch_deg"], _env["H1"], _env["H2"]))
    R.ok("envelope inside the head joint ranges", JOINT["H1"]["range_deg"][0] <= _env["H1"][0] and _env["H1"][1] <= JOINT["H1"]["range_deg"][1]
         and JOINT["H2"]["range_deg"][0] <= _env["H2"][0] and _env["H2"][1] <= JOINT["H2"]["range_deg"][1], "H1 %s in %s, H2 %s in %s"
         % (_env["H1"], JOINT["H1"]["range_deg"], _env["H2"], JOINT["H2"]["range_deg"]))
else:
    R.ok("look tool angles equal the head joint ranges", look["yaw_deg"] == "%d..%d" % tuple(JOINT["H1"]["range_deg"]) and look["pitch_deg"] == "%d..%d" % tuple(JOINT["H2"]["range_deg"]),
         "yaw %s, pitch %s" % (look["yaw_deg"], look["pitch_deg"]))
tool_names = [t["name"] for t in S["body_tools"]]
R.ok("no body tool exposes joint angles, torque or raw motor commands (constraint 3)",
     not any(k in " ".join(tool_names) for k in ("joint", "torque", "motor", "servo", "raw")), ", ".join(tool_names))
R.ok("brain-loss and command-expiry limits are in the spine", SL["brain_heartbeat"]["lost_ms"] <= 250 and SL["command_expiry"]["spine_frame_ms"] <= 250)
g0 = next(m_ for m_ in S["milestones"] if m_["id"] == "G0")["exit_test"]
R.ok("gate G0 text carries the motor bench requirements", all(k in g0 for k in ("%.2f N-m continuous" % gate["continuous_torque_Nm_min"], "%.2f N-m for 2 s" % gate["peak_torque_2s_Nm_min"],
                                                                              "%d rpm" % gate["no_load_rpm_min"])), g0)
cpos = [float(v) for v in re.findall(r"\((-?\d+), 0\)", dk["contacts"]["on_robot"])]
rr = sorted(abs(c - dp[0]) for c in cpos)
ring = [float(v) for v in re.search(r"ring from (\d+) to (\d+) mm radius", dk["contacts"]["on_pad"]).groups()]
disc = float(re.search(r"disc (\d+) mm across", dk["contacts"]["on_pad"]).group(1)) / 2
tolp = dk["contacts"]["position_tolerance_mm"]
R.ok("pad contacts meet the belly contacts within the stated position tolerance", rr[0] + tolp <= disc and rr[0] + tolp < ring[0] and ring[0] <= rr[1] - tolp and rr[1] + tolp <= ring[1],
     "belly contacts at %.0f and %.0f mm from the dock point; disc radius %.0f, ring %.0f-%.0f, tolerance %.0f" % (rr[0], rr[1], disc, ring[0], ring[1], tolp))

R.sub("Overlaps between solid parts (share of the smaller part's box; hollow shells, wiring and distributed parts excluded)")
HOLLOW = ("shell", "tub", "fender", "skeg", "bay", "shroud", "sleeve", "skirt", "pelvis_frame", "boots")
DISTRIB = ("wiring", "fasteners", "trunk", "lights", "touch", "harness", "cliff_sensors", "bumper_switches", "stop_button", "keel_plate")
STRUCT = ("frame", "link", "thigh", "shank", "yoke", "cross", "swing_arm")
STRADDLE = {("neck_lower_link", "servo_N1_neck_base")}


def side_of(name):
    return "L" if name.endswith("_left") else "R" if name.endswith("_right") else "C"


def overlap_scan(pool, groupf):
    found = []
    solid = [q for q in pool if not any(k in q["name"] for k in HOLLOW + DISTRIB)]
    for i in range(len(solid)):
        for j in range(i + 1, len(solid)):
            a, b = solid[i], solid[j]
            sa = any(k in a["name"] for k in STRUCT)
            sb = any(k in b["name"] for k in STRUCT)
            if (sa or sb) and groupf(a) == groupf(b):
                continue            # a link or frame holds the parts of its own body
            if (a["name"], b["name"]) in STRADDLE or (b["name"], a["name"]) in STRADDLE:
                continue            # a link's fork straddles the shaft end of the servo that drives it
            lo_a, hi_a = extent(a)
            lo_b, hi_b = extent(b)
            d = np.minimum(hi_a, hi_b) - np.maximum(lo_a, lo_b)
            if (d <= 0).any():
                continue
            share = float(np.prod(d) / min(np.prod(box(a)), np.prod(box(b))))
            if share >= OVERLAP_WARN:
                found.append((share, a["name"], b["name"]))
    return sorted(found, reverse=True)


for label, pool, gf in (("default robot", PARTS, lambda q: q.get("group")), ("Wade kit", WPARTS, lambda q: side_of(q["name"]))):
    ov = overlap_scan(pool, gf)
    for share, a, b in ov:
        R.chk("overlap in the %s: %s / %s" % (label, a, b), "FAIL" if share >= OVERLAP_FAIL else "WARN", "%.0f%% of the smaller box" % (100 * share))
    if not ov:
        R.chk("no solid parts overlap by %.0f%% or more in the %s" % (100 * OVERLAP_WARN, label), "PASS")

R.sub("Sensors: on a surface, with a clear view")
SENS = {s["name"]: s for s in S["sensors"]}
# Close5-body lane (body re-check B103, 2026-12-17): a renamed or removed sensor stopped this script with a KeyError (no FAIL
# line). The sensors read by name below must be present; a missing one is a FAIL that names it, and a stand-in with no
# position (nan) lets the run go on to report every other check (the checks that read it then fail or print nan).
_SENS_READ = ("camera", "microphones_x4", "depth_8x8", "cliff_bow_left", "imu", "battery_monitor")
_sens_missing = [n for n in _SENS_READ if n not in SENS]
R.ok("sensor table names every sensor the checks below read by name (%s)" % ", ".join(_SENS_READ), not _sens_missing,
     ("missing: %s" % ", ".join(_sens_missing)) if _sens_missing else "all present")
for _n in _sens_missing:
    SENS[_n] = {"name": _n, "position_mm": [float("nan")] * 3, "note": "missing from the sensor table, tilted 0 degrees down"}


def ray_blocked(origin, direction, length, pool, positions=None, skip=()):
    o = np.array(origin, float)
    dvec = np.array(direction, float)
    dvec /= np.linalg.norm(dvec)
    hits = []
    for q in pool:
        if any(k in q["name"] for k in skip) or any(k in q["name"] for k in DISTRIB):
            continue
        lo, hi = extent(q, None if positions is None else positions[q["name"]])
        t0, t1 = 2.0, length
        okk = True
        for k in range(3):
            if abs(dvec[k]) < 1e-9:
                if o[k] < lo[k] or o[k] > hi[k]:
                    okk = False
                    break
            else:
                ta_, tb_ = (lo[k] - o[k]) / dvec[k], (hi[k] - o[k]) / dvec[k]
                t0, t1 = max(t0, min(ta_, tb_)), min(t1, max(ta_, tb_))
                if t0 > t1:
                    okk = False
                    break
        if okk:
            hits.append(q["name"])
    return hits


cam = SENS["camera"]["position_mm"]
hits = ray_blocked(cam, (1, 0, 0), 300, PARTS, skip=("head_shell", "camera_module", "crest"))
R.ok("camera looks forward over the bill", not hits, ", ".join(hits))
bill = part("bill")
b_lo, b_hi = extent(bill)
occl = math.degrees(math.atan2(cam[2] - b_hi[2], b_hi[0] - cam[0]))
R.ok("camera's downward view is clear of the bill to at least 30 degrees below the axis", occl >= 30,
     "the bill tip sits %.0f degrees below the camera axis, so the central view below that is hidden (pad markers in the last half metre)" % occl, level="WARN")
R.ok("camera on the head surface", abs(cam[0] - HOST["head"][1][0] + box(part("bill"))[0]) <= 8)
mic = SENS["microphones_x4"]["position_mm"]
R.ok("microphones at the crown surface", 0 <= hz[1] - mic[2] <= 6, "ring at z = %.0f, crown at z = %.0f" % (mic[2], hz[1]))
dep = SENS["depth_8x8"]["position_mm"]
tilt = float(re.search(r"tilted (\d+) degrees down", SENS["depth_8x8"]["note"]).group(1))
for half in (0.0, 22.5):
    a = (tilt + half) * RAD
    hits = ray_blocked(dep, (math.cos(a), 0, -math.sin(a)), dep[2] / math.sin(a) - 1, PARTS, skip=("torso_shell", "depth_sensor", "torso_frame"))
    R.ok("depth sensor ray %.0f degrees down is clear to the floor" % (tilt + half), not hits, ", ".join(hits))
# Revision C (P6): the sensor's front face (box centre plus half its thickness and half its height, tilted) is compared
# with the chest window in controls_and_ports; revision B compared the box centre with the torso's largest x (82),
# which the sloping chest does not reach at the sensor's height
_win = next((q["position_mm"] for q in S["controls_and_ports"] if q["item"] == "Chest depth-sensor window"), None)
_db = part("depth_sensor")["bbox_mm"]
_front = dep[0] + _db[0] / 2 * math.cos(tilt * RAD) + _db[2] / 2 * math.sin(tilt * RAD)
R.ok("depth sensor at the chest surface (front face within 6 mm of the chest window)", _win is not None and abs(_front - _win[0]) <= 6,
     "front face at x %.1f, window at x %s" % (_front, _win[0] if _win else "?"))
P_st = POSES["standing"]
P_tl = POSES["tall"]
floor_seen = {}
# Revision C (merge lane, D-1): every cliff sensor in the sensor table is checked, not a fixed list of four, so the side
# pair is held to the same rules (clear view down, expected floor distance per pose from the geometry, lead figures)
_CLIFF = [q["name"] for q in S["sensors"] if q["name"].startswith("cliff_")]
for sname in _CLIFF:
    sp = SENS[sname]["position_mm"]
    hits = ray_blocked(sp, (0, 0, -1), sp[2] - 0.5, PARTS, skip=("fender", "skeg", "tub"))
    R.ok("%s looks straight down at the floor" % sname, not hits, ", ".join(hits))
    floor_seen[sname] = {"seated": sp[2], "standing": body_to_world([sp[0], sp[2]], P_st["th"])[1], "tall": body_to_world([sp[0], sp[2]], P_tl["th"])[1]}
R.p("  floor distance read by each cliff sensor on a flat floor (mm):")
for sname, v in floor_seen.items():
    R.p("      %-18s seated %5.1f   standing %5.1f   tall %5.1f" % (sname, v["seated"], v["standing"], v["tall"]))
cl = S["safety_limits"]["cliff"]
if "drop_beyond_expected_mm" in cl:
    drop = cl["drop_beyond_expected_mm"]
    exp = cl["expected_floor_distance_mm"]
    okk = True
    msg = []
    for sname, v in floor_seen.items():
        grp_ = "bow" if "bow" in sname else ("side" if "side" in sname else "stern")
        for pose_ in ("seated", "standing", "tall"):
            if abs(exp[grp_][pose_] - v[pose_]) > 2.0:
                okk = False
                msg.append("%s %s: table %.1f, geometry %.1f" % (sname, pose_, exp[grp_][pose_], v[pose_]))
    R.ok("cliff sensors: expected floor distance per pose matches the geometry", okk, "; ".join(msg))
    R.ok("cliff trigger (%d mm beyond the expected distance) is below every desk height and above pad and threshold steps" % drop, 12 <= drop <= 40)
else:
    thr = float(re.search(r"more than (\d+) mm", cl["trigger"]).group(1))
    worst_flat = max(max(v.values()) for v in floor_seen.values())
    R.ok("cliff trigger (%.0f mm, one fixed number) is above the flat-floor reading in every pose" % thr, thr > worst_flat + 5,
         "a bow sensor reads %.1f mm standing and %.1f mm in the tall pose on a flat floor: the robot would stop whenever it stood up"
         % (floor_seen["cliff_bow_left"]["standing"], floor_seen["cliff_bow_left"]["tall"]))
lead_real = body_to_world([SENS["cliff_bow_left"]["position_mm"][0], SENS["cliff_bow_left"]["position_mm"][2]], P_st["th"])[0] - P_st["wheel"][0]
R.near("bow cliff sensor lead ahead of the wheel contact, standing", lead, lead_real, tol_abs=2.5, tol_rel=0, unit="mm")
R.near("bow cliff sensor outboard of the wheel centre", ST["sensor_lead_mm"]["bow_outboard_of_wheel_centre"], SENS["cliff_bow_left"]["position_mm"][1] - YW, tol_abs=0.1, tol_rel=0, unit="mm")
if "cliff_side_left" in SENS:
    R.near("side cliff sensor outboard of the wheel centre", ST["sensor_lead_mm"]["side_outboard_of_wheel_centre"], SENS["cliff_side_left"]["position_mm"][1] - YW, tol_abs=0.1, tol_rel=0, unit="mm")
    # the side figure (dyn lane, sim/derive_dyn.py) is where the floor spot lands: the sensor looks straight down in the
    # body frame, which is pitched in the standing pose, so the spot is ahead of the sensor itself
    _sx, _sz = SENS["cliff_side_left"]["position_mm"][0], SENS["cliff_side_left"]["position_mm"][2]
    _z0 = body_to_world([_sx, _sz], P_st["th"])[1]
    _z1 = body_to_world([_sx, _sz - 1.0], P_st["th"])[1]
    _t = _z0 / (_z0 - _z1)
    _side_spot = body_to_world([_sx, _sz - _t], P_st["th"])[0] - P_st["wheel"][0]
    R.near("side cliff sensor floor spot ahead of the wheel contact, standing", ST["sensor_lead_mm"]["side_ahead_of_wheel_contact_standing"], _side_spot, tol_abs=1.0, tol_rel=0, unit="mm")
_cq = sum(b["qty"] for b in S["bom_prototype"] if "cliff" in b["item"].lower())
R.ok("prototype BOM carries one cliff sensor per sensor-table row", _cq == len(_CLIFF), "BOM %d, sensor table %d" % (_cq, len(_CLIFF)))
imu = SENS["imu"]["position_mm"]
R.ok("inertial sensor sits on the spine controller board", np.allclose(imu, pos(part("spine_controller_imu")), atol=1.0))
R.ok("battery monitor sits on the power board", np.allclose(SENS["battery_monitor"]["position_mm"], pos(part("power_board")), atol=1.0))
for dname in ("eye_left", "eye_right"):
    dpos = next(d["position_mm"] for d in S["displays"] if d["name"] == dname)
    q = part("eye_module_" + dname.split("_")[1])
    lo, hi = extent(q)
    R.ok("%s display centre lies on its module" % dname, ((np.array(dpos) >= lo - 3) & (np.array(dpos) <= hi + 3)).all())

R.sub("Ground clearance of body-fixed parts in each pose (wheels, arms and pads excluded)")
clear = {}
for pname in ("standing", "tall"):
    P = POSES[pname]
    worst = (9e9, "")
    for q in PARTS:
        if q["assembly"] != "glide" or any(k in q["name"] for k in ("hub_motor", "swing_arm", "tail_wheel", "front_pad", "wiring", "fasteners", "cliff_sensors", "bumper_switches")):
            continue
        lo, hi = extent(q)
        zc = lo[2]
        if "raked_bottom_mm" in q:        # optional: bottom edge height at the two ends in x
            pts = [(lo[0], q["raked_bottom_mm"][0]), (hi[0], q["raked_bottom_mm"][1])]
        else:
            pts = [(lo[0], zc), (hi[0], zc)]
        for xz in pts:
            z = body_to_world(xz, P["th"])[1]
            if z < worst[0]:
                worst = (z, "%s at x = %.0f" % (q["name"], xz[0]))
    clear[pname] = worst
    R.ok("lowest fixed point clears the floor by at least 4 mm, %s" % pname, worst[0] >= 4.0, "%.1f mm at %s" % worst)
gc = ST["ground_clearance_standing_mm"]
R.near("stated stern clearance standing", gc["stern"], clear["standing"][0], tol_abs=0.8, tol_rel=0, unit="mm")
mid = body_to_world([0.0, 6.0], P_st["th"])[1]
R.near("stated clearance amidships standing", gc["mid"], mid, tol_abs=0.5, tol_rel=0, unit="mm")
R.near("stated clearance under the pads standing", gc["under_front_pads"], body_to_world([pads[0][0], 0.0], P_st["th"])[1], tol_abs=0.5, tol_rel=0, unit="mm")

# ==========================================================================
# 7. AGREEMENT BETWEEN spec.json AND MASTER_SPEC.md
# ==========================================================================
R.h("7. spec.json AGAINST MASTER_SPEC.md (headline figures)")
if not MD:
    R.chk("MASTER_SPEC.md found", "FAIL")
else:
    if PROSE_IS_REV_A:
        R.p("  NOTE: revision B has no MASTER_SPEC.md of its own yet; the prose checks below compare with revision A and are")
        R.p("  reported as WARN. Each WARN marks a figure the documentation builder must carry into the revision B prose.")
    PL = "WARN" if PROSE_IS_REV_A else "FAIL"

    def has(label, *needles):
        miss = [n for n in needles if n not in MD]
        R.ok("document states " + label, not miss, "missing: " + " | ".join(miss) if miss else "", level=PL)
    has("design mass and cap", "%d g design" % MR["design_mass"], "hard cap %d g" % MR["hard_cap"], "%d g roll-up" % MR["rollup"])
    has("pack energy", "%.1f Wh" % PWR["capacity_Wh"])
    has("runtime figures", "%.1f h mixed" % PWR["runtime_h"]["mixed_60_30_10"], "%.1f h idle" % PWR["runtime_h"]["idle"], "%.1f h gliding" % PWR["runtime_h"]["moving"])
    has("power totals", "| **Total** | **%s** | **%s** | **%s** |" % tuple(("%g" % PWR["budget_W"][m]) for m in modes))
    has("prototype total", "{:,.2f}".format(PR["prototype_bom_usd"]), "USD {:,}".format(PR["prototype_first_unit_budget_usd"]))
    has("production materials and retail", "USD {:,}".format(PR["retail_usd"]), "USD %d of materials" % PR["production_bom_usd_at_1k"])
    has("Wade mass with the duck", "%d g with the duck fitted" % WM["design_mass_with_duck"], "| **Design mass with the duck** | **%d** |" % WM["design_mass_with_duck"])
    has("Wade torque cap", "%d%% firmware cap" % round(100 * capw), "capped at %d%% of stall" % round(100 * capw))
    has("Wade kit total", "{:,.2f}".format(WADE["bom_prototype_usd"]))
    has("knee static torque", "**%s N-m**" % ("%.3f" % WT["knee"]["static_90deg_Nm"]))
    has("knee margins", "%s at 10.8 V" % WT["knee"]["margin_after_cap"]["10.8V"])
    has("N1 static torque", "**%s N-m**" % ("%.3f" % TC["N1"]["worst_static_Nm"]))
    has("hip static torque", "**%s N-m** static" % ("%.3f" % TC["hips"]["static_Nm"]))
    has("tip angles", "%s degrees standing" % ST["side_tip_standing_deg"], "%s degrees sitting" % ST["side_tip_sitting_deg"])
    has("centre of mass", "sitting (%s, %s, %s)" % tuple("%g" % v for v in CM["sitting"]), "standing (%s, %s, %s)" % tuple("%g" % v for v in CM["standing"]))
    has("name and brand line", S["name"], S["brand_line"])
    miss = []
    for q in PARTS + WPARTS:
        b = q["bbox_mm"]
        c = q["position_mm"]
        cell = "| %s x %s x %s | (%s, %s, %s) | %s |" % tuple("%g" % v for v in (b[0], b[1], b[2], c[0], c[1], c[2], q["mass_g"]))
        if not re.search(r"^\| %s \|.*%s\s*$" % (re.escape(q["name"]), re.escape(cell)), MD, flags=re.M):
            miss.append(q["name"])
    R.ok("every part row (box, centre, mass) is identical in both files", not miss, ", ".join(miss), level=PL)
    miss = []
    for j in S["joints"] + WADE["joints"]:
        o = j["origin_mm"]
        if not re.search(r"^\| %s \|.*\(%s, %s, %s\)" % (re.escape(j["name"]), "%g" % o[0], "%g" % o[1], "%g" % o[2]), MD, flags=re.M):
            miss.append(j["name"])
    R.ok("every joint origin is identical in both files", not miss, ", ".join(miss), level=PL)
    # Revision C (audit-fix, A5): the prototype parts table must add up and match the spec rows; revision B's table
    # (4 cliff sensors, USD 1,360.84) survived into the candidate while the headline line above passed.
    if "## 12. Prototype bill of materials" in MD:
        sec = MD.split("## 12. Prototype bill of materials", 1)[1].split("\n## ", 1)[0]
        rows, groups, total, cur, bad = [], {}, None, None, []
        for ln in sec.split("\n"):
            c = [x.strip() for x in ln.strip().strip("|").split("|")]
            if len(c) < 4 or not ln.startswith("|") or c[0] in ("Item", "---"):
                continue
            num = lambda t: float(t.replace("*", "").replace(",", "")) if t.replace("*", "").replace(",", "").replace(".", "").isdigit() else None
            if c[0] == "**Prototype total**":
                total = num(c[3])
            elif c[0].startswith("**") and not c[1]:
                cur = c[0].strip("*")
                groups[cur] = [num(c[3]), 0.0]
            elif num(c[1]) is not None and num(c[2]) is not None:
                q, u, l_ = num(c[1]), num(c[2]), num(c[3])
                rows.append((c[0], q, u, l_))
                if l_ is None or abs(q * u - l_) > 0.005:
                    bad.append("%s: %g x %g != %s" % (c[0], q, u, c[3]))
                if cur:
                    groups[cur][1] += l_ or 0.0
        spec_rows = [(b["item"], float(b["qty"]), float(b["unit_usd"])) for b in S["bom_prototype"]]
        md_rows = [(n, q, u) for n, q, u, _ in rows]
        R.ok("parts table: every line is quantity x unit price", not bad, "; ".join(bad), level=PL)
        R.ok("parts table rows equal the spec's bom_prototype rows (item, quantity, unit price)", md_rows == spec_rows,
             "" if md_rows == spec_rows else "document only: %s; spec only: %s" % ([r for r in md_rows if r not in spec_rows][:4], [r for r in spec_rows if r not in md_rows][:4]), level=PL)
        gb = ["%s: stated %s, rows %.2f, spec %s" % (g, v[0], v[1], S["bom_prototype_groups_usd"].get(g)) for g, v in groups.items()
              if v[0] is None or abs(v[0] - v[1]) > 0.005 or abs(v[0] - S["bom_prototype_groups_usd"].get(g, -1)) > 0.005]
        R.ok("parts table: each group total is the sum of its rows and the spec's group total", groups and not gb, "; ".join(gb), level=PL)
        R.ok("parts table: the prototype total is the sum of the groups and the spec's total", total is not None and abs(total - sum(v[1] for v in groups.values())) < 0.005
             and abs(total - PR["prototype_bom_usd"]) < 0.005, "stated %s, groups %.2f, spec %.2f" % (total, sum(v[1] for v in groups.values()), PR["prototype_bom_usd"]), level=PL)
        has("first-unit budget under the parts table", "budget **about USD {:,}**".format(PR["prototype_first_unit_budget_usd"]))
    glance = [l for l in MD.split("\n") if l.startswith("| Prototype parts |")]
    R.ok("at-a-glance parts row states the spec total and budget", len(glance) == 1 and "{:,.2f}".format(PR["prototype_bom_usd"]) in glance[0]
         and "USD {:,}".format(PR["prototype_first_unit_budget_usd"]) in glance[0], glance[0] if glance else "row missing", level=PL)
    if SL["wheels"].get("reverse_rule"):          # revision C prose that quotes the speed caps
        has("floor-confirmation loss speed and noise-test speed", "Losing floor confirmation above %g m/s" % SL["wheels"]["speed_m_s"],
            "gliding at %g m/s" % SL["wheels"]["speed_m_s"])
    if S.get("audio", {}).get("fallback"):      # closeout R3: the chest-speaker fallback line quotes audio.fallback (driver size)
        fb = S["audio"]["fallback"]
        fbl = [l for l in MD.split("\n") if l.startswith("- Fallback: if the week-3 head-balance gate")]
        R.ok("chest-speaker fallback line states the spec's audio.fallback (driver size)", len(fbl) == 1 and fbl[0] == "- Fallback: " + fb[0].lower() + fb[1:],
             fbl[0][-60:] if len(fbl) == 1 else "%d lines found" % len(fbl), level=PL)
    if SL["cliff"].get("stationary_trip"):        # closeout R1: the audit-fix rules are stated in the safety table
        has("audit-fix rules in the safety table (parked edge trip, desk rating, knock bench gate)", SL["cliff"]["stationary_trip"],
            SL["cliff"]["desk_assumptions"], SL["knock"]["bench_gate"], SL["posture"]["wheel_hold"]["rule"], SL["wheels"]["slope_mode"]["entry_rule"])
    if SL["wheels"].get("reverse_rule"):          # closeout R3: the stranded-robot sentence quotes the centre of mass inboard of the wheel line
        has("centre of mass inboard of the wheel line (stranded, not dropped)", "centre of mass about %d mm inboard: the robot is stranded" % round(S["stability"]["com_inboard_of_wheel_line_mm"]))
    if "loop_timing" in S.get("realtime_controller", {}):   # final merge: the brain-side edits that merge_master.py writes from the spec
        _sb = SL["brain_heartbeat"]["sit_budget_ms"]
        _ko = SL["neck_head_keepout"]["envelope_deg"]
        _kr = [c for c in S["contact_forces_N"] if c["where"] == "Bill tip during a knock"][0]["simulated_N"]
        has("brain-side rules in the document (brain-lost budget, loop rule, sit-done rule, head pitch band, knock forces)",
            "(budget %d of %d ms)" % (_sb["total"], _sb["deadline"]),
            "total %d ms; with detection (%d ms) %d ms of the %d ms deadline" % (_sb["total"], SL["brain_heartbeat"]["lost_ms"], SL["brain_heartbeat"]["lost_ms"] + _sb["total"], _sb["deadline"]),
            S["realtime_controller"]["loop_timing"]["late_rule"], SL["posture"]["sit_done_rule"],
            "commanded head pitch stays between %g and +%g degrees" % (_ko["H2"][0], _ko["H2_max_base"]),
            "simulated at most %g N held and %g N impact" % (_kr["held_N"], _kr["impact_N"]), SL["cliff"]["stationary_trip"])
    banned = [w for w in ("Claude", "Anthropic") if w.lower() in S["name"].lower()]
    R.ok("product name carries neither 'Claude' nor 'Anthropic' (constraint 8)", not banned)
    R.ok("brand line follows '{Name}, Powered by Claude'", S["brand_line"] == "%s, Powered by Claude" % S["name"])
    R.ok("brain has at least 4 GB (8 GB preferred) and a separate realtime controller (constraint 2)",
         S["compute"]["min_ram_gb"] >= 4 and "RP2350" in S["realtime_controller"]["prototype"] + S["realtime_controller"]["product"])

# --------------------------------------------------------------------------
# Brain-side rules (revision C, proposals-mind Q1 to Q31; final-merge lane). The checks APPLY_MIND.md step 2 describes,
# plus the rules where an audit fix and a brain-side decision meet (proposals-mind/evidence-final/rebase_final.json).
# Each block runs only when the spec has the keys, so revision B still runs.
_SL = S["safety_limits"]
_RC = S.get("realtime_controller", {})
if "loop_timing" in _RC or "lost_after_heartbeat_periods" in _SL["brain_heartbeat"]:
    R.sub("Brain-side rules (revision C: control, poses, security)")
    _HB = _SL["brain_heartbeat"]
    if "lost_after_heartbeat_periods" in _HB:
        R.near("heartbeat loss: periods x heartbeat period equals lost_ms", _HB["lost_ms"], _HB["lost_after_heartbeat_periods"] * 1000.0 / _HB["heartbeat_hz"], tol_abs=0.5, tol_rel=0, unit="ms")
    if "transmit_blocked_ms" in _HB:
        R.ok("transmit blocked counts as link loss no later than the heartbeat loss", _HB["transmit_blocked_ms"] <= _HB["lost_ms"], "%d ms, heartbeat loss %d ms" % (_HB["transmit_blocked_ms"], _HB["lost_ms"]))
    _LT = _RC.get("loop_timing")
    if _LT:
        _win = _LT["late_window_ticks"] * _LT["design_limit_period_ms"]
        R.ok("loop rule: the window sum in late_rule is late_window_ticks x the design-limit period", ("last %d gaps above %d ms" % (_LT["late_window_ticks"], _win)) in _LT["late_rule"],
             "%d x %g = %g ms" % (_LT["late_window_ticks"], _LT["design_limit_period_ms"], _win))
        R.ok("loop periods: nominal <= estimated chip <= design limit", _LT["nominal_period_ms"] <= _LT["estimated_chip_period_ms"] <= _LT["design_limit_period_ms"],
             "%g <= %g <= %g ms" % (_LT["nominal_period_ms"], _LT["estimated_chip_period_ms"], _LT["design_limit_period_ms"]))
        _cr = _SL["cliff"]
        if "max_single_gap_ms" in _LT:
            # Final-fix lane (final audit F1): the worst case the loop rule allows, not an even 7 ms loop. One figure: worst_case_edge_to_brake_ms.
            _mg = _LT["max_single_gap_ms"]
            R.ok("loop rule: late_rule states the single-gap limit max_single_gap_ms", ("any single gap is above %g ms" % _mg) in _LT["late_rule"], "%g ms" % _mg)
            _e2b = _cr["confirm_readings"] * _cr["sensor_sample_period_ms"] + _mg + _cr["sensor_latency_ms"] + _cr["reaction_ms"]
            R.ok("cliff edge-to-brake time the loop rule allows stays inside the 60 ms the edge margins were simulated with (arithmetic)",
                 _e2b <= 60 and _e2b == _cr["worst_case_edge_to_brake_ms"],
                 "%d readings x %g ms + %g ms gap + %d + %d = %g ms (spec worst case %g ms)" % (_cr["confirm_readings"], _cr["sensor_sample_period_ms"], _mg, _cr["sensor_latency_ms"],
                                                                                              _cr["reaction_ms"], _e2b, _cr["worst_case_edge_to_brake_ms"]))
            _txt = " ".join([_LT["why"], _cr["timing_basis"], S["stability"]["stop_distance_basis"], S["stability"]["sensor_lead_note"]])
            _stale = sorted(set(re.findall(r"(\d+) ms (?:worst case|worst-case)|worst-case (\d+) ms|edge-to-brake (?:time )?(?:is |at most )?(?:about )?(\d+) ms", _txt)))
            _vals = sorted(set(int(x) for tup in _stale for x in tup if x))
            R.ok("one edge-to-brake figure: every worst-case edge-to-brake figure in the loop and cliff texts is the spec's", all(v in (_cr["worst_case_edge_to_brake_ms"], 60) for v in _vals),
                 "figures found %s, worst case %g ms, simulated 60 ms" % (_vals, _cr["worst_case_edge_to_brake_ms"]))
        else:
            _gap = math.ceil(_cr["sensor_sample_period_ms"] / _LT["design_limit_period_ms"]) * _LT["design_limit_period_ms"]   # a read falls on the first tick at or after its 10 ms mark
            _e2b = _cr["confirm_readings"] * _gap + _cr["sensor_latency_ms"] + _cr["reaction_ms"]
            R.ok("cliff edge-to-brake time at the design-limit loop stays inside the 60 ms the edge margins were simulated with (arithmetic)", _e2b <= 60,
                 "%d readings x %g ms + %d + %d = %g ms" % (_cr["confirm_readings"], _gap, _cr["sensor_latency_ms"], _cr["reaction_ms"], _e2b))
    _CL = _SL["cliff"]
    if "stale_reading" in _CL:
        _sr = _CL["stale_reading"]
        R.near("stale cliff reading: readings x sample period equals stale_after_ms", _sr["stale_after_ms"], _sr["stale_after_readings"] * _CL["sensor_sample_period_ms"], tol_abs=0.5, tol_rel=0, unit="ms")
    if "backoff_by_pose_mm" in _CL:
        _bp = _CL["backoff_by_pose_mm"]
        _tp = {"stand": "standing", "sit": "seated", "tall": "tall"}
        _travel = [_tp.get(p, p) for p in _SL["wheels"]["travel_poses"]["poses"]]
        R.ok("back-off only in the travel poses (wheels.travel_poses)", all(v == 0 for k, v in _bp.items() if k not in _travel), str(_bp))
        R.ok("back-off by pose never above backoff_max_mm", max(_bp.values()) <= _CL["backoff_max_mm"], "%d mm, max %d" % (max(_bp.values()), _CL["backoff_max_mm"]))
        if "stationary_trip" in _CL:
            R.ok("parked edge trip moves the wheels only in the travel poses (one back-off rule, final merge D2)", "Only a standing robot moves away by itself" in _CL["stationary_trip"]
                 and "backoff_by_pose_mm" in _CL["stationary_trip"])
    if "wheel_hold" in _SL.get("posture", {}):
        R.ok("edge reflex action sits with the wheels held (audit A1 kept through the brain-side merge)", "with the wheels held" in _CL["action"], _CL["action"])
        if "hips_wait_for_wheels" in _SL["posture"]:
            R.ok("hips wait for the wheels, then hold them (Q6 with audit A1)", "wheel_hold" in _SL["posture"]["hips_wait_for_wheels"])
    _PO = _SL.get("posture", {})
    if "sit_give_up_ms" in _PO:
        R.ok("sit-done bounds: arrive margin < arrive margin + no-progress <= give-up", _PO["sit_arrive_margin_ms"] < _PO["sit_arrive_margin_ms"] + _PO["sit_no_progress_ms"] <= _PO["sit_give_up_ms"],
             "%d < %d <= %d ms" % (_PO["sit_arrive_margin_ms"], _PO["sit_arrive_margin_ms"] + _PO["sit_no_progress_ms"], _PO["sit_give_up_ms"]))
        _trav = JOINT["HL"]["poses_deg"]["tall"] - ST["hip_arm_deg"]["seated_float"]
        _slow = 1000.0 * _trav / 5.0
        R.ok("the slowest hip the firmware tests use (5 deg/s) reaches sit from tall inside sit_give_up_ms", _slow <= _PO["sit_give_up_ms"], "%.0f ms for %.1f deg, give-up %d ms" % (_slow, _trav, _PO["sit_give_up_ms"]))
    _W = _SL["wheels"]
    if "speed_plausibility" in _W:
        _brk_lo = min(_W["brake_m_s2"], _W.get("slope_mode", {}).get("brake_m_s2", _W["brake_m_s2"]))
        _long = 1000.0 * _W["speed_floor_confirmed_m_s"] / _brk_lo
        R.ok("wheel-speed plausibility persists longer than the longest brake", _W["speed_plausibility"]["persist_ms"] > _long, "%d ms against %.0f ms (%.2f m/s at %.1f m/s2)" % (_W["speed_plausibility"]["persist_ms"], _long, _W["speed_floor_confirmed_m_s"], _brk_lo))
    _KN = _SL["knock"]
    _krow = next((c for c in S.get("contact_forces_N", []) if c.get("where") == "Bill tip during a knock"), None)
    if "approach_n1_deg" in _KN and _krow:
        _tip = math.radians(_KN["approach_n1_deg"]) * _krow["lever_mm"]
        R.ok("knock approach: approach_n1_deg x lever within 15% of final_approach_mm", abs(_tip - _KN["final_approach_mm"]) <= 0.15 * _KN["final_approach_mm"],
             "%g deg x %g mm = %.1f mm against %g mm" % (_KN["approach_n1_deg"], _krow["lever_mm"], _tip, _KN["final_approach_mm"]))
        _ff = _KN.get("firmware_figures", {})
        R.ok("knock approach has one source (firmware_figures carries no number of its own)", not isinstance(_ff.get("approach"), (int, float)) and "approach_n1_deg" in str(_ff.get("approach", "approach_n1_deg")))
    if _krow and isinstance(_krow.get("simulated_N"), dict):
        _sim = _krow["simulated_N"]
        R.ok("knock: simulated held force inside its limit", _sim["held_N"] <= _krow["force_N"], "%g N of %g N" % (_sim["held_N"], _krow["force_N"]))
        R.ok("knock: simulated impact inside its limit", _sim["impact_N"] <= _krow["impact_force_N"], "%g N of %g N" % (_sim["impact_N"], _krow["impact_force_N"]))
        R.ok("knock: held-force margin at least 0.5 N (force plate in the safety week must confirm it)", _krow["force_N"] - _sim["held_N"] >= 0.5,
             "%.2f N to spare (simulated %g N, limit %g N)" % (_krow["force_N"] - _sim["held_N"], _sim["held_N"], _krow["force_N"]), level="WARN")
        _bys = _sim.get("by_surface_error_mm", {})
        if _bys:
            R.ok("knock: the quoted worst figures are the worst of the surface rows", abs(_sim["held_N"] - max(v["held_N"] for v in _bys.values())) < 0.005
                 and abs(_sim["impact_N"] - max(v["impact_N"] for v in _bys.values())) < 0.005)
    _KS = ST.get("knock_stiffer_tip_N")
    if _KS:
        _over = [k for k, v in _KS.items() if v["impact_N"] > _KN["impact_force_max_N"]]
        R.ok("knock: a stiffer tip that exceeds the impact limit keeps the knock behind its bench gate", not _over or "bench_gate" in _KN, ", ".join(_over) or "none over")
    _NK = _SL.get("neck_head_keepout", {}).get("envelope_deg", {})
    if "H2_max_base" in _NK and "single_source" in _SL.get("neck_head_keepout", {}):
        _bad = []
        for _pn, _pv in S["expressive_poses_deg"].items():
            if not isinstance(_pv, dict):
                continue
            _lim = _NK["H2_max_base"] - _NK["H2_per_abs_H1"] * abs(_pv.get("H1", 0)) - _NK["H2_per_abs_H3"] * abs(_pv.get("H3", 0))
            if not (_NK["H2"][0] <= _pv.get("H2", 0) <= _lim + 1e-9):
                _bad.append("%s H2 %g (band %g..%.2f)" % (_pn, _pv.get("H2", 0), _NK["H2"][0], _lim))
        R.ok("every named pose's head pitch lies inside the head-pitch band (Q23; spine poses included)", not _bad, "; ".join(_bad) or "all inside")
        R.ok("head-pitch envelope: H2 range top equals H2_max_base", _NK["H2"][1] == _NK["H2_max_base"], "%s, base %g" % (_NK["H2"], _NK["H2_max_base"]))
    _BR = S.get("brain", {}).get("retention")
    if _BR:
        _m = re.search(r"undo to (\d+) days at the shortest", _BR.get("owner_may_change", ""))
        R.ok("retention: the owner can never shorten the undo below 7 days", bool(_m) and int(_m.group(1)) >= 7 and _BR["forgotten_note_undo_days"] >= 7,
             "shortest %s days, default %d" % (_m.group(1) if _m else "not stated", _BR["forgotten_note_undo_days"]))
        R.ok("retention: undelivered guest messages are kept a positive number of days", _BR["undelivered_message_days"] > 0, "%d days" % _BR["undelivered_message_days"])
    # Final-fix lane (final audit F3): the four security and privacy rules a wrong value slipped past every check. Each is tied to the open
    # decision's safe default (the page and the spec text say the same) or to the security lane's decided figure (proposals-mind/SEC.md).
    _OD = S.get("open_decisions", [])
    _PD = S.get("brain", {}).get("policy_defaults", {})
    if _BR and len(_OD) >= 29:
        _d29 = re.search(r"journal (\d+) days, forgotten notes restorable (\d+) days, audit log (\d+) days", _OD[28])
        _ml = re.search(r"lengthen the journal up to (\d+) days", _BR.get("owner_may_change", ""))
        R.ok("retention: journal, undo and audit days equal decision 29's safe default", bool(_d29) and (int(_d29.group(1)), int(_d29.group(2)), int(_d29.group(3)))
             == (_BR["journal_days"], _BR["forgotten_note_undo_days"], _BR["audit_days"]),
             "spec %d / %d / %d days, decision 29 %s" % (_BR["journal_days"], _BR["forgotten_note_undo_days"], _BR["audit_days"], "/".join(_d29.groups()) if _d29 else "not stated"))
        R.ok("retention: the default journal is shorter than the longest the owner may choose", bool(_ml) and _BR["journal_days"] < int(_ml.group(1)),
             "%d days, owner may lengthen to %s" % (_BR["journal_days"], _ml.group(1) if _ml else "not stated"))
    _LP = S.get("brain", {}).get("local_page", {})
    if "pairing" in _LP:
        _need = ("Every later phone needs approval: on an already paired phone, during an owner unlock", "a confirm on the approving phone", "every paired phone is told")
        _miss = [n for n in _need if n not in _LP["pairing"]]
        R.ok("pairing: every phone after the first needs approval on a paired phone during an owner unlock (security lane Q27, as fixed after its verdict)", not _miss,
             "missing: %s" % _miss if _miss else "stated")
    _CF = _PD.get("confirmation", {})
    if "confirmation_valid_s" in _PD and "grant" in _CF:
        _gm = re.search(r"for confirmation_valid_s \((\d+) s\)", _CF["grant"])
        R.ok("confirmation: a yes is valid for at most 30 s (security lane Q26, unchanged figure), and the grant text says the same", _PD["confirmation_valid_s"] <= 30
             and bool(_gm) and int(_gm.group(1)) == _PD["confirmation_valid_s"], "%d s; grant text %s s" % (_PD["confirmation_valid_s"], _gm.group(1) if _gm else "not stated"))
    if "spoken_yes" in _CF and len(_OD) >= 27:
        _cop = _CF.get("crown_or_phone", "")
        _acts = [a for a in ("Sends", "shares", "deletes in the owner's accounts", "the deep model", "approvals forwarded by the knock") if a not in _cop]
        _sy = "For anything that leaves the robot, costs money or touches a security device a spoken yes is not an answer" in _CF["spoken_yes"]
        _d27 = "a spoken yes no longer counts for sends, deletes, shares, the deep model or the knock" in _OD[26]
        R.ok("confirmation: a spoken yes does not approve sends, shares, deletes, the deep model or the knock (decision 27's safe default)", _sy and _d27 and not _acts,
             "spoken_yes rule %s; crown-or-phone list missing %s; decision 27 %s" % ("stated" if _sy else "NOT stated", _acts or "none", "states it" if _d27 else "does NOT state it"))
    # Re-check G2 (install lead, 2026-12-15): the K-19 checks only looked for required sentences, so a sentence added to open a back door
    # passed ("a later phone may also be paired by holding the crown", "for sends to saved contacts a spoken yes counts", a 3650-day
    # journal). Each privacy and security field below must now equal its approved wording exactly (security lane proposals-mind/SEC.md
    # Q13, Q26, Q27, as fixed after its verdict), with only the figures filled in, and each figure is tied to the open decision's safe
    # default: the undo floor and the owner's longest periods to decision 29, the validity to confirmation_valid_s (at most 30 s above).
    # Changing any of these texts or figures is a founder or security-lane decision: change the approved wording here in the same patch.
    _d29t = next((d for d in _OD if d.startswith("Retention:")), "")
    _d29alt = re.search(r"keep the brain's current (\d+) / (\d+) / (\d+)", _d29t)
    _d29floor = re.search(r"undo never under (\d+) days", _d29t)
    _impl = re.search(r"implemented journal (\d+), undo (\d+) and audit (\d+) days", (_BR or {}).get("implemented_before", ""))
    R.ok("retention: the owner's longest journal, undo and audit equal decision 29's other option (the brain's current figures) and implemented_before",
         bool(_d29alt) and bool(_impl) and _d29alt.groups() == _impl.groups(),
         "decision 29 %s; implemented_before %s" % ("/".join(_d29alt.groups()) if _d29alt else "not stated", "/".join(_impl.groups()) if _impl else "not stated"))
    # Close-body lane (body check B2, 2026-12-17): the three fields above agreed with each other, so a consistent rewrite of all three
    # (365 to 3650 days) passed. The owner's longest journal, undo and audit are now also tied to fixed approved figures.
    APPROVED_OWNER_LONGEST_DAYS = (365, 30, 90)
    R.ok("retention: the owner's longest journal, undo and audit are the approved %d / %d / %d days (decision 29's other option)" % APPROVED_OWNER_LONGEST_DAYS,
         bool(_d29alt) and tuple(int(x) for x in _d29alt.groups()) == APPROVED_OWNER_LONGEST_DAYS,
         "decision 29 %s" % ("/".join(_d29alt.groups()) if _d29alt else "not stated"))
    _fig = dict(undo_floor=_d29floor.group(1) if _d29floor else "?", j_max=_d29alt.group(1) if _d29alt else "?", u_max=_d29alt.group(2) if _d29alt else "?",
                a_max=_d29alt.group(3) if _d29alt else "?", valid_s=_PD.get("confirmation_valid_s", "?"))
    APPROVED_PRIVACY_TEXT = {
        "brain.local_page.pairing": "The first phone is paired at the robot: while no phone is paired (first boot, or after a factory reset) the eyes show the set-up ring; hold the crown 3 s and the page on the phone asks for the 6-digit code the left eye then shows (never spoken). Every later phone needs approval: on an already paired phone, during an owner unlock, tap 'pair a new phone'; only then do the eyes show the set-up ring, for 120 s, and the new phone is paired after its code and a confirm on the approving phone; every paired phone is told. The code is single-use, valid 120 s; 5 wrong codes end pairing for 15 minutes. At most 4 paired phones, each named and removable on the page",
        "brain.local_page.unlock": "Owner unlock (30 minutes, brain.mode_notes) is a button on a paired phone. Actions that change permissions or secrets need an unlock from that phone in the last 5 minutes: the API key, MCP servers and the connector table, skills, the mode switch, SSH, unpairing, the memory book (read or edit) and factory reset",
        "brain.local_page.lost_phone": "Unpair it from another paired phone. With none left, the only way at the robot is a factory reset (brain.secrets_at_rest.factory_reset), which erases keys, memory and every pairing; no gesture removes the pairings and keeps the data",
        "brain.local_page.ssh": "Off until the owner turns it on from a paired phone; key login only (the page takes the owner's public key); no password login",
        "brain.policy_defaults.confirmation.who_may_answer": "Only while the owner is unlocked. During the unlock the owner vouches for the room: any person at the robot can give the physical confirmation, and the spec says so (no voice identification, no biometrics). The paired phone (brain.local_page) is the owner's own answer. A guest is never asked: without the unlock such calls are refused",
        "brain.policy_defaults.confirmation.physical": "Crown hold: a touch held at least 1.0 s on the crown zone, started after the question has finished while the eyes show the confirm ring. A stroke or tap (petting) does not count. While the confirm ring shows, such a hold is an answer and does not wake Risha or interrupt it; outside the confirm ring a touch keeps its wake and interrupt meaning (sensors touch_crown)",
        "brain.policy_defaults.confirmation.grant": "A yes allows that one call with that exact input for confirmation_valid_s ({valid_s} s); a new recipient or new text is a new question",
        "brain.policy_defaults.confirmation.spoken_yes": "Counts only for actions that stay on the robot and can be undone: forgetting a note (kept restorable at least {undo_floor} days, brain.retention). For anything that leaves the robot, costs money or touches a security device a spoken yes is not an answer; the robot repeats how to answer once",
        "brain.policy_defaults.confirmation.spoken_no": "Any 'no', 'stop' or negation from anyone cancels at once, and wins over a yes in the same answer",
        "brain.policy_defaults.confirmation.phone_only": "Unlocking, disarming or opening a security device, and viewing or switching off a house camera, need the paired phone",
        "brain.policy_defaults.confirmation.crown_or_phone": "Sends, shares, posts, invites, deletes in the owner's accounts, unknown outside tools, locking or arming, installing a skill, the deep model, and approvals forwarded by the knock",
        "brain.policy_defaults.confirmation.timeout": "No answer in answer_window_s is a no",
        "brain.retention.audit_content": "Time, tool, decision, rule and, for body tools, their arguments. For outside tools and memory the arguments and results are kept only as field names and lengths (no message text, no recipients beyond their count)",
        "brain.retention.never_kept": "Audio, video, photos (product mode), transcripts outside the memory book and journal, voiceprints, face templates",
        "brain.retention.owner_may_change": "On the local page the owner may shorten the journal to 0 days, the undo to {undo_floor} days at the shortest (a forget and a guest's 'forget me' must stay undoable; the owner can still delete one forgotten note at once from the paired phone) and the audit to 7 days; lengthen the journal up to {j_max} days, the undo up to {u_max} and the audit up to {a_max}. 'Erase everything' empties memory, journal, undo copies, messages and the audit log at once",
    }
    def _sentences(t):
        return [x.strip() for x in re.split(r"(?<=[.;:])\s+", t) if x.strip()]
    for _path, _tpl in APPROVED_PRIVACY_TEXT.items():
        _node = S
        for _k in _path.split("."):
            _node = _node.get(_k) if isinstance(_node, dict) else None
        if _node is None:
            R.ok("approved wording: %s is present" % _path, False, "missing")
            continue
        _want = _tpl.format(**_fig)
        _extra = [x for x in _sentences(str(_node)) if x not in _sentences(_want)]
        _gone = [x for x in _sentences(_want) if x not in _sentences(str(_node))]
        R.ok("approved wording: %s says exactly the approved text (figures from decision 29 and the spec; no sentence added, changed or removed)" % _path,
             _node == _want, "as approved" if _node == _want else "not approved: %s%s" % (
                 ("added or changed: %s" % "; ".join("'%s'" % x[:90] for x in _extra)) if _extra else "",
                 (" missing: %s" % "; ".join("'%s'" % x[:90] for x in _gone)) if _gone else ""))
    # Approved values of every covered field except the 15 above (taken from the candidate spec 9c21c9eb, close-body lane,
    # 2026-12-17). Changing one is a founder or security-lane decision: change it here in the same patch as the spec.
    APPROVED_PRIVACY_VALUES = {
        "brain.policy_defaults.monthly_spend_cap_usd": 30,
        "brain.policy_defaults.spend_warning_fraction": 0.8,
        "brain.policy_defaults.quiet_hours": '22:00-07:00 local (say forced soft at 30% volume; knock refused)',
        "brain.policy_defaults.confirmation_valid_s": 30,
        "brain.policy_defaults.guests": "conversation, timers, web search, the comfort house controls (lights, scenes, climate, media players, blinds and shades) when the owner has allowed guests to use them (brain.policy_defaults.house_controls), and every body tool except changing the named places; leaving the pad needs the owner. Never security devices, never the owner's accounts, never memory except leaving a message and 'forget me' (brain.policy_defaults.guest_memory)",
        "brain.policy_defaults.confirmation_prompt": "Says, in one or two sentences, what will happen and through which account, to whom (the first recipient and how many more), the first words or the item, what it costs when it costs anything (the deep model: its cost class), and whether it can be undone; then how to answer ('Hold my crown to send it, or say no'). The paired phone shows the same question with the full text",
        "brain.policy_defaults.sensitive_tools": "Send, delete, share and payment rules come from the owner's per-connector table (brain.policy_defaults.connector_table) before any real account is attached; a tool with no row is asked for the owner and refused for a guest; word matching on tool names is only an extra refusal in front of the table, never a reason to allow",
        "brain.policy_defaults.house_controls.classes.comfort": 'Lights, climate (heating, cooling, fans), media players, covers whose device class is blind, shade, curtain or awning, and scenes whose every device is comfort. A guest may use them when the owner allows guests; the unlocked owner uses them without being asked',
        "brain.policy_defaults.house_controls.classes.security": 'Anything that opens the home or switches off protection: locks, alarm panels, garage doors, gates, doors and windows (covers of those classes), cameras and their power, sirens, safes, keypads and codes, intercoms and doorbells, water and gas valves, and generic calls that can reach any of them (Home Assistant call_service, automations, scripts, notify). Owner only, never a guest; reading their state (is the door locked, is the alarm set) is owner only too',
        "brain.policy_defaults.house_controls.classed_by": "The owner's connector table (brain.policy_defaults.connector_table), one row per device (Home Assistant entity), filled on the local page when the house server is added. setupd proposes the class from the device's domain and device class (lock, alarm_control_panel, camera, siren, valve and cover with class garage, gate, door or window are security; light, scene, climate, fan, media_player and cover with class blind, shade, curtain or awning are comfort; any other domain, such as a switch or smart plug, is proposed as security); the owner may move any row to security, and may move a row of another domain (a plug that feeds a lamp) to comfort, but never a device of the security domains and classes listed here. A tool's name alone never makes it comfort: security words in the tool name or its arguments (unlock, disarm, garage, door, gate, camera, alarm and the like) stay an extra refusal in front of the table",
        "brain.policy_defaults.house_controls.unclassed": "A device or tool with no row, or a call that names no single device (a generic service call, a 'turn on' without an entity), takes the security class",
        "brain.policy_defaults.house_controls.guest_switch": "One owner setting, 'Guests may use lights, heating, music and blinds'. The set-up page asks it; until the owner answers, it is off",
        "brain.policy_defaults.house_controls.owner_rule": 'Unlocked owner: comfort runs without a question. Security: locking, arming and closing need the physical confirmation (crown hold) or the paired phone; unlocking, disarming, opening, and viewing or switching off a camera need the paired phone (brain.policy_defaults.confirmation)',
        "brain.policy_defaults.house_controls.offline": 'The offline intent grammar follows the same classes: offline a guest gets comfort devices only and security devices are refused to guests; the owner uses the paired phone on the home network (setupd needs no internet)',
        "brain.policy_defaults.house_controls.refusal_lines.security_to_guest": "That's a security device. Locks, alarms, the garage and cameras are only for the owner, from their phone. I can do the lights, heating, music or blinds.",
        "brain.policy_defaults.house_controls.refusal_lines.unclassed_to_guest": "I don't know what kind of device that is yet, so I treat it like a lock: only the owner can use it. They can sort it out on my set-up page.",
        "brain.policy_defaults.house_controls.refusal_lines.guests_not_allowed": "Guests can't use the house controls here. The owner can turn that on in my set-up page.",
        "brain.policy_defaults.house_controls.refusal_lines.rule": "The robot names no device state and does not say whether the device exists; it uses the owner's name from the memory book in place of 'the owner' when it has one",
        "brain.policy_defaults.house_controls.scenes": 'A scene, script or automation is comfort only if every device it sets is a comfort row. setupd reads the devices a scene sets from the house server; a scene that sets a lock, alarm panel, garage or gate cover, camera or any security row, or whose devices it cannot read, is security',
        "brain.policy_defaults.house_controls.named_calls": "A call that names a device by name or area instead of by entity (Home Assistant's assistant tools, for example HassTurnOn {name: 'Porch'}) is resolved against the house server's device list to the owner's table rows: exactly one comfort row makes it comfort; no match, several matches or any security row makes it security",
        "brain.policy_defaults.house_controls.tests": "The brain test runs the lane's 16 calls against a fixture owner table (guest switch off and on), plus a scene containing lock.front (refused to a guest), a name call that matches one comfort light (allowed with the switch on) and a name call that matches two devices (refused)",
        "brain.policy_defaults.confirmation.answer_window_s": 20,
        "brain.policy_defaults.connector_table.stored": '/var/lib/risha/policy/connectors.json on the encrypted data partition (brain.secrets_at_rest), owned by the setup user and readable, not writable, by risha (mindd and the MCP servers it starts). Every change keeps the previous version and is listed on the local page with its time',
        "brain.policy_defaults.connector_table.edited_by": 'Only the owner, on the local page, from a paired phone, while unlocked (brain.local_page). Never by voice, never by the model, never by a tool call',
        "brain.policy_defaults.connector_table.rows": 'One row per tool of each MCP server, and per device for the house server (brain.policy_defaults.house_controls): allow, confirm or never',
        "brain.policy_defaults.connector_table.defaults_when_added.read": 'allow for the unlocked owner (list, get, search, read); never for a guest',
        "brain.policy_defaults.connector_table.defaults_when_added.write_own": "confirm (create or change the owner's own items: a calendar entry, a note, a draft)",
        "brain.policy_defaults.connector_table.defaults_when_added.send": 'confirm (send, reply, forward, post, share, invite, change who can see something)',
        "brain.policy_defaults.connector_table.defaults_when_added.delete": 'confirm (delete, trash, cancel, unsubscribe, revoke)',
        "brain.policy_defaults.connector_table.defaults_when_added.pay": 'never, locked',
        "brain.policy_defaults.connector_table.defaults_when_added.unknown": 'confirm; a tool that appears later on a server already added has no row and is asked until the owner classes it',
        "brain.policy_defaults.connector_table.how_proposed": "setupd reads the server's tool list (name, description, input fields, and the MCP annotations read-only and destructive, which are hints and may only make a row stricter) and proposes each row; the owner confirms the table before the server is switched on",
        "brain.policy_defaults.connector_table.money_lock": "A tool is locked to never, and the page offers no other choice for it, when its name or description has a payment word in any supported language (pay, buy, order, checkout, transfer, charge, invoice, subscribe, top up, donate, bet and the like), when its input has a money field, or when the owner marks the server as a shop, bank or payment service (then every tool of it; setupd asks this for every server). At every call mindd refuses again any call whose name has a payment word, whose input has a money field, or whose input holds a value that looks like money (an IBAN pattern, or a number with a currency code or sign such as '500 EUR' or '$20'), whatever the table says",
        "brain.policy_defaults.connector_table.guest": 'A guest uses no outside tool except web search and the comfort house controls the owner allowed',
        "brain.policy_defaults.connector_table.local_servers": 'MCP servers the owner adds that run on the robot run as their own user (mcp), with no access to the API key file, the state folder or the memory book. mindd starts each one through a systemd template unit (one instance per server, User=mcp) that a polkit rule lets the risha user start and stop, and nothing else; not yet built or tested. Servers reached over the network are preferred',
        "brain.policy_defaults.connector_table.money_fields": 'Matched on the whole field name, normalised to lower-case snake_case (paymentMethod becomes payment_method): amount, price, total, total_price, total_amount, currency, currency_code, payment_method, card_number, iban, bic, swift, account_number, and their translations. A part of a name does not count, so card_id, total_results and quantity stay ordinary. A bare number in a field named value on a server not marked as a bank is not caught at call time; it is caught at add time only (payment word in the description, or the server marked as a bank)',
        "brain.policy_defaults.connector_table.tests": "Deny for the unlocked owner, even with a table row 'allow': finalize {amount, currency}, submit {payment_method, total}, a call with an IBAN string, and bank__move {from, to, value} on a server marked as a bank. Stay as the table says: a card_id tool, a search with total_results and a shopping-list quantity. A table written by the risha user is refused at load. A mutant that drops the field rule is caught",
        "brain.policy_defaults.guest_memory.leave_message": "A guest may leave a message for a named person. It is kept in the memory book's messages section, outside the memory excerpt that goes into the prompt; on delivery the robot reads it out word for word and says it is a guest's message; it never takes part in a turn that can use the owner's tools. It is given to whoever later says that name (names are not checked, and the robot tells the sender so), deleted once delivered, and kept at most brain.retention.undelivered_message_days",
        "brain.policy_defaults.guest_memory.forget_me": "A guest may say 'forget me'. Notes under the name they give are moved to the undo copies (restorable for brain.retention.forgotten_note_undo_days), out of the prompt at once, and the owner gets a notice on the local page with a one-tap restore. 'Forget me' never applies to the owner's own name",
        "brain.policy_defaults.guest_memory.not_allowed": 'A guest cannot read (recall) any note, cannot write notes about anyone, and cannot forget anything else',
        "brain.policy_defaults.guest_memory.owner": 'The unlocked owner keeps remember, recall and forget',
        "brain.local_page.transport": 'HTTPS only, with a per-device certificate made on first boot and again after a factory reset; its fingerprint is shown on the eye during pairing (not printed on the card, which is printed before first boot). The browser warns at pairing and the guide says what to compare; how each browser behaves later has not been tried, and some may warn again. HTTP answers only with a redirect. The page listens on the home network and the set-up access point only, and refuses requests from public addresses',
        "brain.local_page.sessions": "Pairing gives the phone a random 256-bit credential in a Secure, HttpOnly, SameSite=Strict cookie. It lapses after 90 days without use, and at once when unpaired, after a factory reset or when the owner taps 'sign out every phone'",
        "brain.local_page.request_checks": "Every state-changing request needs the session cookie, a per-session anti-forgery token, an Origin and Host that are the robot's own, and a JSON body; no cross-origin access",
        "brain.local_page.unpaired_view": "An unpaired visitor sees only the robot's name, battery, mode and 'pair this phone'",
        "brain.local_page.attempts_logged": 'Pairing attempts and failures are written to the audit log and shown on the page',
        "brain.secrets_at_rest.what_is_secret": "The API key, the owner's Claude login (owner mode), MCP server tokens (for example a Home Assistant long-lived token), the Wi-Fi password, paired-phone credentials, the memory book, journal, audit log and the policy files",
        "brain.secrets_at_rest.where": 'On one encrypted data partition (LUKS2, AES-XTS); the system partitions hold no secrets',
        "brain.secrets_at_rest.key": "The partition key is wrapped with the computer's own device key held in its one-time-programmable memory (Raspberry Pi 5 and Compute Module 5 provide a 256-bit customer key in OTP, from memory, unverified: confirm in week 1), never on the card or eMMC",
        "brain.secrets_at_rest.prototype": 'Raspberry Pi 5 with a microSD card, data partition encrypted with the OTP-held key, signed boot NOT locked (a development board). A card taken alone gives nothing readable; the card with the same Pi gives everything to anyone who can boot their own system on it',
        "brain.secrets_at_rest.product": 'Compute Module 5 with eMMC (no removable card), signed boot locked at the factory so only our signed software (or software signed with an owner key enrolled under brain.no_brick) runs and can use the OTP key',
        "brain.secrets_at_rest.hardware_added": 'None. A TPM add-on board was considered and not taken: the Raspberry Pi boot chain does not measure into a TPM, so it would protect the card no better than the OTP key',
        "brain.secrets_at_rest.keep_off_the_robot": 'The owner is told at set-up to make a Console key for the robot alone, in its own workspace with a monthly spend limit set in the Console (server side, survives a stolen robot); our optional plan gives the robot tokens of at most 24 h from our gateway, revocable by the owner, instead of a key. Tokens for outside services are the narrowest the service offers',
        "brain.secrets_at_rest.lost_robot": "The guide and the local page carry a lost-robot list: revoke the robot's API key in the Console; sign the robot out of the owner's Claude account (owner mode); revoke the Home Assistant token and other service tokens; change the Wi-Fi password; unpair phones from the remaining devices",
        "brain.secrets_at_rest.factory_reset": "From a paired phone, or at the robot by holding crown and stop button for 10 s at power-on and confirming on the eye: the data partition's key slots are erased (its contents become unreadable at once), then the partition is made afresh",
        "brain.secrets_at_rest.what_a_thief_can_still_do": "With the whole robot: switch it on and talk to it as a guest, which spends the owner's key up to the monthly cap until the key is revoked; use comfort house controls if the owner allowed guests and the robot is still on that Wi-Fi. Not without lab tools: read the memory, the keys or the login. A thief with lab tools (probing memory, fault injection) may still extract them; we do not claim otherwise. With the prototype (signed boot not locked): everything, by booting their own card on the same Pi. A thief cannot pair a phone without a factory reset, which erases the data first (brain.local_page)",
        "brain.secrets_at_rest.owner_key_enrol": "Enrolling an owner signing key (brain.no_brick) first erases the data partition's key slots, as a factory reset does, so software signed with a new key never sees the old data. From memory, to confirm in week 1: on the Pi the boot key hash in OTP can be written only once, so an owner key would be checked in a later boot stage",
        "brain.secrets_at_rest.factory_steps": 'OTP provisioning, the signing-key ceremony and printing the password card are factory process steps with a cost to be quoted (not a BOM line)',
        "brain.retention.journal_days": 90,
        "brain.retention.forgotten_note_undo_days": 7,
        "brain.retention.audit_days": 30,
        "brain.retention.undelivered_message_days": 7,
        "brain.retention.tidy": 'Daily, at the nightly tidy-up, and at every start',
        "brain.retention.implemented_before": 'The brain fixes implemented journal 365, undo 30 and audit 90 days and keep the first 300 characters of outside-tool inputs; revision C sets the figures above',
        "brain.privacy_notice.box_text": 'Risha keeps no audio or video recordings, and photos you ask for are not kept in everyday mode. To understand you, what it hears is sent as text, with a few of its notes and any photo it takes when asked to look, to Claude by Anthropic, and to a speech service if you turn on cloud voice. It keeps short written notes in a memory book you can read, change and erase. Fold the crest to cut the camera and microphones off in hardware.',
        "brain.privacy_notice.setup_page": "Before the API key is entered, the local page shows every data flow and how long each is kept (source: persona/PRIVACY.md, kept in step with brain.retention) and the owner taps 'I have read this'",
        "brain.privacy_notice.photos_rule": 'In product mode a photo is taken only when a person asks Risha to look, or when a skill the owner turned on needs one and says so aloud',
        "brain.memory[0]": 'Plain Markdown on the robot under /var/lib/risha/memory/ on the encrypted data partition (brain.secrets_at_rest): people.md, places.md, preferences.md, a dated journal/, and the persona in CLAUDE.md.',
        "brain.memory[1]": "The owner can ask what it remembers, open the files in the memory book on the local page, edit them, or say 'forget that'.",
        "brain.memory[2]": "People are known by what they say ('it's Omar'), not by biometrics. No voiceprints, no face templates. The robot keeps no audio or video recordings: audio is discarded once it is turned into text, and the camera frames visiond uses on the robot (person boxes, pad and place markers) are discarded at once (a visiond requirement; visiond is not yet built or tested). What the robot hears, as text, a memory excerpt, and any photo it takes when asked to look are sent to Claude at Anthropic so it can answer, and audio goes to the speech provider when cloud speech is on; those services keep them under their own retention terms, which the robot cannot shorten. In product mode photos leave the robot's own session history after each turn; in owner mode they stay in the owner's Claude Code history. What the robot keeps, and for how long, is in brain.retention.",
        "brain.memory[3]": 'A nightly tidy-up runs on the Batch API at half price. The agent session is recycled nightly because its memory grows with session length (brief 03).',
        "brain.memory[4]": "Offline: 'remember this' queues a note for Claude; the last synced agenda stays readable.",
        "brain.photo_frames": 'After a turn with a photo the session is recycled between turns (fresh session, short text recap), so frames leave the history',
        "brain.mode_notes[0]": "Never built: our own 'Sign in with Claude' screen, any flow that collects or relays a Claude account credential, or payment for a customer's subscription usage.",
        "brain.mode_notes[1]": "Marketing does not say 'sign in with your Claude account' until Anthropic approves the onboarding flow in writing. The written question, with flow diagrams, goes out in week 1.",
        "brain.mode_notes[2]": "On the founder's own prototype the founder's own plan may drive the Agent SDK directly (brief 04, section 6), which gives voice plus connectors on day one. That is personal use by the founder alone, not the shipped design: the consumer terms bar making an account available to others, and a household talking to the robot all day stretches 'ordinary, individual usage' (brief 04), so household trials and the filmed product-mode demonstrations run on an API key.",
        "brain.mode_notes[3]": "Owner unlock: tools that touch the owner's accounts, and approvals forwarded by the knock, are open for 30 minutes after the owner unlocks from the local page on their phone or from a Remote Control session. Otherwise anyone in the room has guest abilities (brain.policy_defaults.guests): conversation, timers, web search, and lights, heating, music and blinds when the owner allows it; never locks, alarms, garage doors, gates or cameras. No biometrics.",
        "brain.mode_notes[4]": 'Remote sessions are disclosed: violet iris rings and violet speculum for the whole session, a spoken announcement naming the owner at the start, no silent mode, and the light tool cannot change or switch off the violet. Every owner-mode session is a remote session, wherever the owner types from (no exemption for a console at the robot). The camera stays off in a remote session until a person at the robot holds the crown after the announcement; that allows it for that session only, it cannot be allowed from away or in advance, and each photo is marked by a shutter chime and a white flash of both eyes. The crest always wins.',
        "brain.mode_notes[5]": "Product-mode permissions: body tools, memory, the owner's MCP servers as classed in the owner's connector table (brain.policy_defaults.connector_table), and web search. No shell and no file tools: product mode has no developer switch (brain.developer_tools). Permission mode is default; canUseTool is answered by the physical confirmation (crown hold) or the paired phone, as brain.policy_defaults.confirmation sets out, and a spoken yes counts only for undoable actions on the robot itself; dontAsk is not used because it denies instead of asking (brief 04). Risha never moves money: tools that can pay are locked to 'never' when the connector is added and refused again at every call; it prepares the draft or the cart and hands it to the owner's paired phone.",
        "brain.mode_notes[6]": "Guests and minors: guest abilities exist only in product mode; in owner mode nobody but the owner drives the owner's Claude session. Guest conversation runs under a conservative household prompt. Nothing in the product or its marketing invites children to use it; if we ever knowingly served under-18s, Anthropic's requirements for organisations serving minors would apply (age verification, content filtering, monitoring, AI disclosure; brief 04), and this specification does not meet them.",
        "brain.modes[0].item": 'What runs',
        "brain.modes[0].owner_mode": "The unmodified Claude Code binary, version-pinned, from Anthropic's repository, no sign-in method removed",
        "brain.modes[0].product_mode": "Claude Agent SDK in mindd, our prompt, our brand: 'Risha, Powered by Claude'",
        "brain.modes[1].item": 'Sign-in',
        "brain.modes[1].owner_mode": "The owner runs claude auth login in a terminal on the robot over SSH and completes Anthropic's own browser flow on their own device. We never see, store or relay the credential. A terminal page ships only if Anthropic confirms that flow in writing",
        "brain.modes[1].product_mode": "An Anthropic API key: the owner's own Console key typed into the local page and kept on the robot, or our optional plan through our gateway. Max and Ultra subscribers can fund their own key from the plan's monthly API credit (USD 100 or 200, brief 01) after linking a Console organisation",
        "brain.modes[2].item": 'claude.ai connectors',
        "brain.modes[2].owner_mode": 'Yes, fetched automatically under a subscription login',
        "brain.modes[2].product_mode": 'No. The owner adds MCP servers on the local page (Home Assistant takes two commands)',
        "brain.modes[3].item": 'Remote Control from the Claude app',
        "brain.modes[3].owner_mode": 'Yes: claude remote-control --name "Risha" as a service the owner enables',
        "brain.modes[3].product_mode": 'No (API keys are not supported)',
        "brain.modes[4].item": "Skills on the robot's disk, hooks, subagents, sessions, memory files, MCP",
        "brain.modes[4].owner_mode": 'Yes',
        "brain.modes[4].product_mode": 'Yes',
        "brain.modes[5].item": 'Account skills syncing from claude.ai',
        "brain.modes[5].owner_mode": "Unverified: brief 01 says they sync into terminal sessions, brief 04 quotes 'Custom Skills do not sync across surfaces'. Tested in week 1; the folder on disk is the route we rely on",
        "brain.modes[5].product_mode": 'No',
        "brain.modes[6].item": 'Body tools',
        "brain.modes[6].owner_mode": "Yes, the same local body server listed in the owner's .mcp.json",
        "brain.modes[6].product_mode": 'Yes, in process and always loaded',
        "brain.modes[7].item": 'Spoken output',
        "brain.modes[7].owner_mode": "Yes, when the owner's session calls the say tool",
        "brain.modes[7].product_mode": 'Yes',
        "brain.modes[8].item": 'Spoken input (hands-free conversation)',
        "brain.modes[8].owner_mode": 'Not shipped until Anthropic confirms in writing that a voice front end may drive a customer-signed-in Claude Code (unverified, brief 04). Until then owner mode is driven by typing, the Claude app or the terminal',
        "brain.modes[8].product_mode": 'Yes. This is the everyday voice',
        "brain.modes[9].item": 'Always-on ambient behaviour',
        "brain.modes[9].owner_mode": 'No. Plan limits assume ordinary, individual usage (brief 01)',
        "brain.modes[9].product_mode": 'Yes',
        "brain.modes[10].item": 'Who is billed',
        "brain.modes[10].owner_mode": 'The owner, by Anthropic, directly',
        "brain.modes[10].product_mode": "The owner's key, or our plan",
        "brain.modes[11].item": 'Environment',
        "brain.modes[11].owner_mode": 'No API key and no gateway address in its environment, or Remote Control is refused and connectors do not load',
        "brain.modes[11].product_mode": 'API key or gateway address set for the risha user only',
        "brain.modes[12].item": 'Things to manage',
        "brain.modes[12].owner_mode": "The login expires; the robot reads the 'Sign-in ends' line of claude auth status --text and reminds the owner a week ahead. Remote Control exits after about 10 minutes offline and is restarted by the service",
        "brain.modes[12].product_mode": "the small fast model's price step at 100,000 prompt tokens; spend caps",
        "brain.developer_tools.product_mode": 'None. Product mode has no developer switch: no shell, no file tools, whoever asks',
        "brain.developer_tools.where_instead": "Owner mode: the owner's own Claude Code, as the owner user, under the owner's own login, with no API key in its environment (brain.modes)",
        "brain.developer_tools.why": "The product API key sits in the environment of the process that runs the agent; with a shell, one approved command can print it (review S12; the brain's per-command question and secret-word refusal narrow this, they do not close it)",
        "brain.owner_mode_body.path": "The owner-mode body server reaches the body only through bodyd's local socket (owned by body; the owner user may connect to it, never to the serial port). bodyd runs the disclosure before it serves any tool except stop and status",
        "brain.owner_mode_body.ships_after": 'Owner mode on a robot ships only after bodyd exists; until then owner mode has no body (the brain already refuses a serial controller path)',
        "brain.owner_mode_body.test": 'An end-to-end test starts an owner-mode session and asserts the announcement, violet rings and speculum, a refused see before the crown hold, an allowed see after it, a refused light change, and the end of camera use when the session ends',
        "brain.voice_session_hidden_tools[0]": 'say',
        "brain.unix_users": "Four Linux users. `body` owns the spine's serial port and nothing else can open it. `risha` runs our services (voiced, visiond, mindd). `setup` runs setupd and alone may write the owner's policy files (connector table, approved skills, house classes) and the key file, which risha may read; owner-added local MCP servers run as `mcp` without access to either. `owner` runs the owner's Claude Code; its credential file (~/.claude/.credentials.json, mode 0600) is never read, copied or sent anywhere by anything we wrote (our services run as other users without access to it, and the root-owned updater does not open that home directory), and it reaches the body only through bodyd's socket. setupd as `setup` gets, through polkit rules and nothing more, control of the Wi-Fi connection and the set-up access point (NetworkManager) and start and stop of the product-mode and owner-mode units; docs/RUN_ON_ROBOT names the rules and directory owners (not yet written).",
        "brain.skills[0]": 'Standard skill folders (SKILL.md plus files) in ~/.claude/skills/, which both modes read. The format is open and documented.',
        "brain.skills[1]": 'A Risha skill may add moves/*.json (keyframes in normalised joint units, no wheel commands) and sounds/*.wav.',
        "brain.skills[2]": "Every clip is checked three times before a motor moves: schema, kinematic dry run in bodyd (limits, self-collision, speed), then the spine's limit table. The spine's check includes the neck and head envelope (safety_limits.neck_head_keepout), so a clip that leaves it is refused even if the dry run misses it",
        "brain.skills[3]": "Claude can write a new skill on the robot, dry-run its moves and install it. Six ship with it: morning brief, focus keeper, agent concierge (the knock), home control, house messenger, wind-down. Six more may ship as small built-in skills if the persona package's set is adopted (low-battery pad, show-and-tell, guest welcome, quiet hours, read message, teach a place); the founder decides",
        "brain.offline": "With no internet Risha keeps: wake word, on-device speech (Moonshine v2 streaming, MIT), a fixed intent grammar (sit, stand, come here, go to your pad, sleep, stop; timers, alarms, clock; battery), lights and scenes through a Home Assistant on the home network, dictated notes queued for Claude (from the unlocked owner only; a guest's 'remember' is refused, or kept as a message for a named person: brain.policy_defaults.guest_memory), recall of stored memory by keyword (for the unlocked owner only), and all body language. About 1.0 s to respond (estimate). It says once that it is offline and what still works.",
        "brain.no_brick[0]": 'No account with us is needed to set up or run. Wi-Fi set-up uses a temporary access point with a per-device password on a card: no Bluetooth, so no Bluetooth listing and no second radio; no default or skippable password (brief 05).',
        "brain.no_brick[1]": 'The body tool protocol, the spine firmware, the keel interface and the skills format are published. Keys and memory are on the robot, on its encrypted data partition (brain.secrets_at_rest).',
        "brain.no_brick[2]": 'Updates are signed with rollback. The owner can enrol their own signing key with a physical action; our key is held in escrow for release if security updates stop.',
        "brain.no_brick[3]": "The owner's own API key, or owner mode, needs none of our servers.",
        "brain.processes[0].process": 'spine firmware',
        "brain.processes[0].runs_on": 'RP2350',
        "brain.processes[0].unix_user": 'n/a',
        "brain.processes[0].job": 'Realtime motion, limits, reflexes, watchdog, body-identity check. Final say on motion',
        "brain.processes[0].needs_internet": 'No',
        "brain.processes[1].process": 'eyes firmware',
        "brain.processes[1].runs_on": 'Two eye boards',
        "brain.processes[1].unix_user": 'n/a',
        "brain.processes[1].job": 'Eye rendering, crown touch, crest report, stored chimes',
        "brain.processes[1].needs_internet": 'No',
        "brain.processes[2].process": 'bodyd',
        "brain.processes[2].runs_on": 'Pi',
        "brain.processes[2].unix_user": 'body',
        "brain.processes[2].job": "The only program with the spine's serial port. Gesture engine, neck solver, steady gaze, kinematic dry run, navigation behaviours, motion leases, driver arbitration. Serves the body tools as a local MCP server",
        "brain.processes[2].needs_internet": 'No',
        "brain.processes[3].process": 'voiced',
        "brain.processes[3].runs_on": 'Pi',
        "brain.processes[3].unix_user": 'risha',
        "brain.processes[3].job": 'Wake word, voice activity, end of turn, speech to text, text to speech, interruption, offline intents',
        "brain.processes[3].needs_internet": 'Only for cloud speech',
        "brain.processes[4].process": 'visiond',
        "brain.processes[4].runs_on": 'Pi',
        "brain.processes[4].unix_user": 'risha',
        "brain.processes[4].job": 'Camera frames, person presence (a box, no identity), pad and place markers, snapshots for see',
        "brain.processes[4].needs_internet": 'No',
        "brain.processes[5].process": 'mindd',
        "brain.processes[5].runs_on": 'Pi',
        "brain.processes[5].unix_user": 'risha',
        "brain.processes[5].job": 'Product mode: reflex voice path and the long-lived Claude Agent SDK session, hooks, permissions, memory, spend caps. API key only',
        "brain.processes[5].needs_internet": 'Yes',
        "brain.processes[6].process": 'claude',
        "brain.processes[6].runs_on": 'Pi',
        "brain.processes[6].unix_user": 'owner',
        "brain.processes[6].job": "Owner mode: the unmodified Claude Code binary from Anthropic's signed repository, version-pinned, started and signed in by the owner; optional claude remote-control service",
        "brain.processes[6].needs_internet": 'Yes',
        "brain.processes[7].process": 'setupd',
        "brain.processes[7].runs_on": 'Pi',
        "brain.processes[7].unix_user": 'setup',
        "brain.processes[7].job": 'Local page at risha.local, reachable only from a paired phone (brain.local_page): Wi-Fi set-up by temporary access point, API key entry, MCP servers, memory book, skills, owner unlock, mode switch. No web terminal until Anthropic confirms one in writing',
        "brain.processes[7].needs_internet": 'No',
        "brain.processes[8].process": 'updated',
        "brain.processes[8].runs_on": 'Pi',
        "brain.processes[8].unix_user": 'root',
        "brain.processes[8].job": 'Signed updates on two system partitions with rollback (production)',
        "brain.processes[8].needs_internet": 'For downloads',
        "brain.processes[9].process": 'gait controller firmware',
        "brain.processes[9].runs_on": 'RP2350 in the Wade pelvis',
        "brain.processes[9].unix_user": 'n/a',
        "brain.processes[9].job": 'Wade only: frozen walking policy at 50 Hz, leg servo buses, leg limits',
        "brain.processes[9].needs_internet": 'No',
        "privacy_crest[0].position": 'Up (65 degrees)',
        "privacy_crest[0].camera": 'Uncovered and powered',
        "privacy_crest[0].microphones": 'Powered',
        "privacy_crest[0].indicators": 'Camera-live white LED lit; microphones-live white LED lit',
        "privacy_crest[1].position": 'Half (35 degrees)',
        "privacy_crest[1].camera": 'Covered by the shutter slide and unpowered (USB device disappears)',
        "privacy_crest[1].microphones": 'Powered',
        "privacy_crest[1].indicators": 'Camera-live LED dark; microphones-live LED lit',
        "privacy_crest[2].position": 'Flat (5 degrees, in its groove)',
        "privacy_crest[2].camera": 'Covered and unpowered',
        "privacy_crest[2].microphones": 'Unpowered (USB device disappears)',
        "privacy_crest[2].indicators": 'Both white LEDs dark; amber microphones-off LED lit',
        "expression_rules[0]": 'Every voice turn gets a physical acknowledgement within 150 ms, issued locally and not by the model.',
        "expression_rules[1]": 'The body goes quiet to listen: hips and hub motors are off when seated, N1, N2 and the tail freeze, head speed is capped at 20%.',
        "expression_rules[2]": 'Nothing moves in time with speech except light and small nods. The bill is fixed.',
        "expression_rules[3]": 'The eyes never lie: when the camera is covered the lids drop and the gaze stops following people, because it cannot see them.',
        "expression_rules[4]": "Risha reacts to words, touch, sound direction and the presence of a person. It never infers a person's emotion from face or voice, in any mode.",
        "expression_rules[5]": 'Sounds are its own: a designed adult voice and about 24 short synthesised sounds (soft clucks, murmurs, two-note chirps). No cartoon duck voice, no sampled animal or film sounds.',
        "expression_rules[6]": "Arabic: Risha uses the masculine form for itself (agreeing with robot) and never guesses a listener's gender: it uses the person's own form, or neutral or plural forms",
        "expression_rules[7]": "Every expression, gesture, skill clip and look target stays inside the neck and head envelope (safety_limits.neck_head_keepout, head pitch -28 to 29 degrees at revision C); persona/expressions.json is the one authored copy of the keyframes and is checked on the revision's 3D model, moves between frames included.",
        "audience.primary": 'Adults who already pay for Claude and use it for real work: developers on Claude Code first, then other Pro, Max and Ultra subscribers. They want their agent to have presence, to ask before it acts, and to come and tell them when it is done.',
        "audience.secondary": 'The other people in that household, who get guest abilities (conversation, timers, and lights, heating, music and blinds when the owner allows it; never locks, alarms or cameras) and visible privacy controls.',
        "audience.positioning": "A household object for adults. Box marked 14+; the account holder is 18 or older. No toy channels, no child profiles, no children's content. Built to toy-grade pinch, small-part and battery-door rules anyway, because children will be in the room.",
        "audience.not_for": 'Children as primary users, chores, security patrols, or anyone who wants a walking robot on day one.',
        "sensors[name=camera].name": 'camera',
        "sensors[name=camera].part": 'Wide-angle USB (UVC) camera',
        "sensors[name=camera].position_mm[0]": 89,
        "sensors[name=camera].position_mm[1]": 0,
        "sensors[name=camera].position_mm[2]": 255,
        "sensors[name=camera].read_by": 'brain',
        "sensors[name=camera].use": 'Photos for Claude, face presence for gaze, pad and place markers',
        "sensors[name=camera].note": '10 mm aperture on the brow, lens 5 mm behind it; covered by the shutter slide and unpowered unless the crest is up',
        "sensors[name=camera].fov_deg.horizontal": 80,
        "sensors[name=camera].fov_deg.vertical": 60,
        "sensors[name=camera].fov_deg.basis": 'Assumed for a wide-angle module; the 10 mm aperture with the lens 5 mm behind it clears 90 degrees. Confirm with the chosen module',
        "sensors[name=microphones_x4].name": 'microphones_x4',
        "sensors[name=microphones_x4].part": 'reSpeaker Flex XVF3800 Circular-4',
        "sensors[name=microphones_x4].position_mm[0]": 38.5,
        "sensors[name=microphones_x4].position_mm[1]": 0,
        "sensors[name=microphones_x4].position_mm[2]": 288,
        "sensors[name=microphones_x4].read_by": 'brain (USB audio)',
        "sensors[name=microphones_x4].use": 'Beamforming, echo cancellation, direction of arrival',
        "sensors[name=microphones_x4].note": 'Ports on a 26 mm radius ring on the crown at 45, 135, 225 and 315 degrees, under mesh, in rubber boots',
        "sensors[name=crest_position].name": 'crest_position',
        "sensors[name=crest_position].part": 'Two switches on the crest cam',
        "sensors[name=crest_position].position_mm[0]": 6,
        "sensors[name=crest_position].position_mm[1]": 0,
        "sensors[name=crest_position].position_mm[2]": 282,
        "sensors[name=crest_position].read_by": 'eye board, reported to the brain and spine',
        "sensors[name=crest_position].use": 'Read-only report of the privacy state',
        "displays[name=camera_live_led].name": 'camera_live_led',
        "displays[name=camera_live_led].part": 'White LED wired to the camera supply rail after the crest switch',
        "displays[name=camera_live_led].position_mm[0]": 86,
        "displays[name=camera_live_led].position_mm[1]": 8,
        "displays[name=camera_live_led].position_mm[2]": 266,
        "displays[name=camera_live_led].render": 'hard-wired; software cannot change it',
        "displays[name=microphones_live_led].name": 'microphones_live_led',
        "displays[name=microphones_live_led].part": 'White LED wired to the microphone supply rail after the crest switch',
        "displays[name=microphones_live_led].position_mm[0]": 14,
        "displays[name=microphones_live_led].position_mm[1]": 0,
        "displays[name=microphones_live_led].position_mm[2]": 283,
        "displays[name=microphones_live_led].render": 'hard-wired',
        "displays[name=microphones_off_led].name": 'microphones_off_led',
        "displays[name=microphones_off_led].part": 'Amber LED on the off throw of the microphone switch',
        "displays[name=microphones_off_led].position_mm[0]": -8,
        "displays[name=microphones_off_led].position_mm[1]": 0,
        "displays[name=microphones_off_led].position_mm[2]": 262,
        "displays[name=microphones_off_led].render": 'hard-wired',
        "body_tools[name=see].name": 'see',
        "body_tools[name=see].description": 'Take a photo and return it to Claude',
        "body_tools[name=see].args.mode": 'glance (640x480) | detail (1024x768)',
        "body_tools[name=see].limits": "Returns 'shutter closed' unless the crest is up. In a remote session, and every owner-mode session is one, the camera stays off until a person at the robot holds the crown after the announcement; that allows the camera for that session only, and each photo is marked by a shutter chime and a white flash of both eyes. In product mode frames are dropped from the session history after the turn; in owner mode they stay in the owner's Claude Code history",
        "body_tools[name=hear_direction].name": 'hear_direction',
        "body_tools[name=hear_direction].description": 'Bearing of the last voice',
        "body_tools[name=hear_direction].limits": "Returns 'microphones off' when the crest is flat",
        "body_tools[name=say].name": 'say',
        "body_tools[name=say].description": 'Speak text through the robot',
        "body_tools[name=say].args.text": 'up to 600 characters',
        "body_tools[name=say].args.style": 'plain | soft | bright',
        "body_tools[name=say].limits": 'For typed, remote and owner-mode sessions. Volume cap and quiet hours apply',
        "body_tools[name=light].name": 'light',
        "body_tools[name=light].description": 'Show a pattern on the speculum strips',
        "body_tools[name=light].args.pattern": 'solid | level_bar | travel | fill | ripple | flicker | blink | pulse | rear_bar | slow_pulse (or off)',
        "body_tools[name=light].args.colour": 'teal | white | amber',
        "body_tools[name=light].limits": 'Cannot touch the hard-wired privacy LEDs. Violet is reserved for remote sessions',
        "body_tools[name=status].name": 'status',
        "body_tools[name=status].description": "Read the robot's state",
        "body_tools[name=status].limits": 'Read-only: battery, posture, on pad, crest position, body identity, temperatures, last fault, mode, unlock state',
        "controls_and_ports[item=Crest privacy lever].item": 'Crest privacy lever',
        "controls_and_ports[item=Crest privacy lever].position_mm[0]": 6,
        "controls_and_ports[item=Crest privacy lever].position_mm[1]": 0,
        "controls_and_ports[item=Crest privacy lever].position_mm[2]": 287,
        "controls_and_ports[item=Crest privacy lever].note": 'Rear of the crown, three detents, hand-operated only',
        "controls_and_ports[item=Camera window and shutter slide].item": 'Camera window and shutter slide',
        "controls_and_ports[item=Camera window and shutter slide].position_mm[0]": 89,
        "controls_and_ports[item=Camera window and shutter slide].position_mm[1]": 0,
        "controls_and_ports[item=Camera window and shutter slide].position_mm[2]": 255,
        "controls_and_ports[item=Camera window and shutter slide].note": '10 mm aperture on the brow; behind it a 1 mm shutter slide, pulled open by a steel wire in a PTFE sleeve from the crest cam and closed by a spring, so a broken wire leaves the camera covered; shows saffron when shut',
        "controls_and_ports[item=USB-C port (charge and service)].item": 'USB-C port (charge and service)',
        "controls_and_ports[item=USB-C port (charge and service)].position_mm[0]": -88,
        "controls_and_ports[item=USB-C port (charge and service)].position_mm[1]": -12,
        "controls_and_ports[item=USB-C port (charge and service)].position_mm[2]": 76,
        "controls_and_ports[item=USB-C port (charge and service)].note": 'Stern, under the tail. Charge only: no data path (electronics.service_access). The item name is kept because the CAD reads it',
        "electronics.radio": "One: the computer's own Wi-Fi, used exactly as its grant describes (modular approval status from memory, unverified). No Bluetooth is used. Prototype only: the two ESP32-S3 eye boards contain radios that our firmware never starts; the production eye driver has none",
        "electronics.eye_board_radio.prototype": "Keep the two Waveshare ESP32-S3 AMOLED boards (no BOM change). Their firmware is built without the Wi-Fi and Bluetooth libraries; the build fails if radio symbols appear in the image (as the spine's check_image does for the USB reset paths). The Pi can still reflash them over USB: accepted for founder-held prototypes only, which are not sold",
        "electronics.eye_board_radio.assembly_check": "With the eyes running, a 2.4 GHz scan (a phone's Wi-Fi and Bluetooth lists, or a scanner) shows no new device, and the board's firmware build hash is read back over USB and compared",
        "electronics.eye_board_radio.production": "The eye driver on the head board is a microcontroller without any radio (RP2350 class with QSPI memory for the frames, or another radio-less part the eye designer proves at 60 fps). Two 466 x 466 frames at 2 bytes a pixel are 868 KB, more than the RP2350's 520 KB on-chip memory, so the single-driver design is unproven. Fallback: one radio-less driver per eye (cost estimate needed). Line 'Eyes: two bare 1.43 in AMOLED panels, driver, domes' keeps its USD 28 estimate, unverified. Its firmware is signed and its USB update path is closed in production",
        "electronics.eye_board_radio.why_not_firmware_off_in_production": 'A radio disabled in firmware can be turned on by whoever controls the Pi and keeps the device a multi-radio product for compliance; a part without a radio cannot',
        "electronics.eye_board_radio.gate": 'Production eye driver shown at 60 fps on two panels on the bench before the head board is laid out (no date yet)',
        "electronics.service_access.external": 'None. The stern USB-C charges only; servicing is done over the network through the paired local page and, when the owner turns it on, key-only SSH (brain.local_page)',
        "electronics.service_access.internal": "Factory and repair only, with the shell opened: the compute module's USB boot pads and the spine's BOOTSEL button and SWD pads, none reachable from outside",
        "electronics.service_access.recovery": 'A failed update falls back to the other system partition (updated); a robot that will not start is re-imaged in service, not by the owner over USB',
        "electronics.service_access.bom": 'No change: the prototype charge module is a power-delivery sink; its data pins stay unconnected',
        "electronics.block_diagram[0]": 'PAD (15 V; dead until magnet and identity check) -> belly contacts -> DOCK_IN (keel pin 5) -> CHARGER (core) <- USB-C port (stern); charger power-good line -> spine GPIO 7 (DOCK_POWER)',
        "electronics.block_diagram[1]": 'CHARGER <-> VBAT (keel pins 1-2) <-> L PACK 3S1P 54 Wh (Glide; 7.5 A fuse toward the core; thermistor on pin 14)',
        "electronics.block_diagram[2]": 'VBAT -> Pi-branch e-fuse -> 5V1_PI converter -> Raspberry Pi 5 (the e-fuse guards the Pi branch only)',
        "electronics.block_diagram[3]": 'VBAT -> 5V_LOGIC converter -> head hub, XVF3800 board (through the crest switch), camera (through the crest switch), amplifier, eyes, sensors, LEDs',
        "electronics.block_diagram[4]": 'VBAT -> 5V_SERVO converter -> spine-controlled switch, in series with the stop button -> H1, H2, H3, T1 (Dynamixel bus B)',
        "electronics.block_diagram[5]": 'VBAT -> spine-controlled switch, in series with the stop button -> N1, N2 (Feetech bus A)',
        "electronics.block_diagram[6]": 'L PACK -> undercarriage rail switch (closed only while MOTOR_ENABLE is high) -> hip servos HL, HR (bus A through keel pin 6)',
        "electronics.block_diagram[7]": 'L PACK -> same rail switch -> 18 V boost -> hub motors DL, DR (serial through keel pins 7-8)',
        "electronics.block_diagram[8]": 'Raspberry Pi 5 --USB--> spine (RP2350), plus one hardware brain-alive line',
        "electronics.block_diagram[9]": 'Raspberry Pi 5 --USB through the neck trunk--> head hub -> XVF3800 board, camera, left eye, right eye',
        "electronics.block_diagram[10]": 'spine --I2C--> inertial sensor, depth sensor, battery monitor, touch controller; --keel I2C--> identity memory, cliff sensors (multiplexer), GPIO expander (bumpers, hatch; bit 3 reserved)',
        "electronics.block_diagram[11]": 'spine --MOTOR_ENABLE, in series with the stop button--> undercarriage rail switch',
        "electronics.block_diagram[12]": 'XVF3800 output -> amplifier -> speaker; left eye controller -> filtered PWM chimes -> amplifier',
        "electronics.trunk_cable.note": '22 AWG silicone for power, shielded twisted pair for USB. About 0.13 V drop at 2 A (estimate). The privacy switches act on rails inside the head, so no privacy wire runs through the neck',
        "electronics.connectors[connector=USB-C].connector": 'USB-C',
        "electronics.connectors[connector=USB-C].type": 'USB-C receptacle, power delivery sink only: charge only, the USB data lines are not connected',
        "electronics.connectors[connector=USB-C].where": 'Stern, under the tail',
        "safety_limits.firmware_update": 'Prototype: the spine is updated only with its BOOTSEL button held at power-up (physical presence; the button is reached only with the shell opened, factory and repair, electronics.service_access); the USB reset paths (1200-baud and vendor reset interface) are compiled out and the build fails if they come back, so no program on the Pi can put the spine into its bootloader. Production: RP2350 secure boot (signed images, key hash and anti-rollback version in one-time memory: from memory, to confirm on the chip), images signed with a key held off the robot; the Pi cannot update the spine. Whether an owner may also enrol a signing key for the spine is an open founder decision; until it is answered brain.no_brick is unchanged',
        "expression[state=Remote session].state": 'Remote session',
        "expression[state=Remote session].eyes": 'Violet ring around each iris for the whole session',
        "expression[state=Remote session].posture": 'Normal',
        "expression[state=Remote session].sound": "Says 'Remote session from (owner)' aloud at the start; no silent mode",
        "expression[state=Remote session].light": 'Speculum violet',
        "expression[state=Asking permission].state": 'Asking permission',
        "expression[state=Asking permission].eyes": 'Both eyes to the front',
        "expression[state=Asking permission].posture": 'Stands tall if it may, faces the owner squarely, holds still',
        "expression[state=Asking permission].sound": 'Asks in words',
        "expression[state=Asking permission].light": 'Solid white until answered',
        "expression[state=Camera off (crest half)].state": 'Camera off (crest half)',
        "expression[state=Camera off (crest half)].eyes": 'Lids half closed, no gaze following',
        "expression[state=Camera off (crest half)].posture": 'Orients by sound only',
        "expression[state=Camera off (crest half)].sound": 'Soft click',
        "expression[state=Camera off (crest half)].light": 'Camera-live LED dark (hard-wired)',
        "expression[state=Full privacy (crest flat)].state": 'Full privacy (crest flat)',
        "expression[state=Full privacy (crest flat)].eyes": 'Closed',
        "expression[state=Full privacy (crest flat)].posture": 'Head turned back and tucked into the felt pocket between the wings; neck servos relax',
        "expression[state=Full privacy (crest flat)].sound": 'Silent; chimes for timers still sound',
        "expression[state=Full privacy (crest flat)].light": 'Both live LEDs dark, amber microphones-off LED lit (hard-wired)',
        # close5-body lane (body re-check B101, B102, 2026-12-17): the newly covered parts, taken from the candidate spec 9c21c9eb
        "brain.voice_path": "Wake phrase ('Hey Risha' or 'Ya Risha', our own model), voice activity detection, Smart Turn v3.2 for end of turn, streaming speech to text, the small fast model streaming with effort low or thinking disabled, sentence-chunked streaming text to speech, playback through the microphone DSP.",
        "brain.model_routing[0].model": 'the small fast model',
        "brain.model_routing[0].id": 'set in the brain configuration',
        "brain.model_routing[0].job": 'Voice reflex loop, camera glances, routine tool tasks (timers, lights, lookups)',
        "brain.model_routing[0].guard": 'Rolling context under 30,000 tokens so it never nears the 100,000-token price step; never attached to the long session',
        "brain.model_routing[1].model": 'the mid-size model',
        "brain.model_routing[1].id": 'set in the brain configuration',
        "brain.model_routing[1].job": 'The long-lived agent session: multi-step tasks, connectors, writing skills',
        "brain.model_routing[1].guard": 'Session recycled nightly; per-task budget cap; tool choice auto with strict schemas',
        "brain.model_routing[2].model": 'the large model',
        "brain.model_routing[2].id": 'set in the brain configuration',
        "brain.model_routing[2].job": "On request ('think hard about this'): hard planning and code",
        "brain.model_routing[2].guard": 'Spoken confirmation of the cost class; per-task cap',
        "brain.model_routing[3].model": 'the largest model',
        "brain.model_routing[3].id": 'set in the brain configuration',
        "brain.model_routing[3].job": 'Not used by default (cost; 30-day retention requirement)',
        "brain.model_routing[3].guard": "Owner mode can select whatever the owner's plan offers",
        "brain.safety_layers[0]": 'Policy gate in mindd: a PreToolUse hook on every mcp__body__* call with on_failure="block" and a 2 s timeout (hooks otherwise fail open, brief 04). It applies house rules such as quiet hours. Manners, not safety.. Until the agent SDK offers the block-on-failure option (brief 04: version 0.2.177 or later), the policy hook and can_use_tool deny on any error themselves (fail closed)',
        "brain.safety_layers[1]": 'bodyd: validates arguments again, runs the kinematic dry run, refuses motion when held, when the stop is latched or on live charging contacts unless asked. It grants motion in 2 s leases that only its own local behaviours can renew; Claude cannot renew or hold one.',
        "brain.safety_layers[2]": 'The spine: independent of the model, of Linux and of the network. It accepts only intent frames with an expiry of at most 250 ms and enforces the limit table for the body it has identified. This is the safety system.',
        "brain.latency_budget[0].stage": "Physical acknowledgement (blink, tilt, 'mm')",
        "brain.latency_budget[0].budget_ms": 150,
        "brain.latency_budget[0].basis": 'Local, waits for nothing',
        "brain.latency_budget[1].stage": 'End-of-turn decision',
        "brain.latency_budget[1].budget_ms": 280,
        "brain.latency_budget[1].basis": 'Deepgram Flux median 260 ms (unverified), or silence timer plus Smart Turn at 50-100 ms on a Pi 5 (estimate)',
        "brain.latency_budget[2].stage": 'Final transcript',
        "brain.latency_budget[2].budget_ms": 30,
        "brain.latency_budget[2].basis": 'Streaming partials already exist',
        "brain.latency_budget[3].stage": 'Claude first token',
        "brain.latency_budget[3].budget_ms": 650,
        "brain.latency_budget[3].basis": 'Third-party figures of 0.6-1.0 s for the previous the small fast model (unverified); the small fast model 5.5 unmeasured. Persona and tools cached',
        "brain.latency_budget[4].stage": 'First speakable clause',
        "brain.latency_budget[4].budget_ms": 150,
        "brain.latency_budget[4].basis": 'Estimate',
        "brain.latency_budget[5].stage": 'Speech synthesis first audio',
        "brain.latency_budget[5].budget_ms": 180,
        "brain.latency_budget[5].basis": '130-250 ms (unverified)',
        "brain.latency_budget[6].stage": 'Playback buffer',
        "brain.latency_budget[6].budget_ms": 60,
        "brain.latency_budget[6].basis": 'Estimate',
        "brain.latency_total.end_of_speech_to_first_word_ms_median": 1350,
        "brain.latency_total.with_speculative_start_ms": 1150,
        "brain.latency_total.p95_target_ms": 2200,
        "brain.latency_total.on_device_speech_ms_range[0]": 1500,
        "brain.latency_total.on_device_speech_ms_range[1]": 2400,
        "brain.latency_total.note": 'Estimate, not measured: a sum of unverified stage figures. Starting the Claude request when turn-end confidence passes 70% and cancelling if the speaker continues should save 150-250 ms (estimate). Measured over 200 turns in week 11',
        "brain.latency_total.delegate": "The reflex model can call one tool, delegate, which hands a task to the long-lived agent session while Risha says 'on it', starts the tail ticking and preens. Interruption calls interrupt() on the session",
        "brain.monthly_cost.claude_usd[0].profile": 'Light, one adult',
        "brain.monthly_cost.claude_usd[0].usd": 'about 4',
        "brain.monthly_cost.claude_usd[0].basis": 'Brief 04',
        "brain.monthly_cost.claude_usd[1].profile": 'Typical owner: 40 voice turns, 10 conversation starts, 3 routine tasks on the small fast model and 1 on the mid-size model a day, 30 glances, 5 detailed looks, 40 searches a month',
        "brain.monthly_cost.claude_usd[1].usd": 'about 6 (about 7 with cold caches)',
        "brain.monthly_cost.claude_usd[1].basis": '0.28 + 0.23 + 0.63 + 3.48 + 0.04 + 0.31 + 0.40 + 0.30 = 5.67, same unit costs as brief 04',
        "brain.monthly_cost.claude_usd[2].profile": 'Family of four',
        "brain.monthly_cost.claude_usd[2].usd": 'about 13 with routine tasks on the small fast model; about 26 unrouted; about 31 with cold caches',
        "brain.monthly_cost.claude_usd[2].basis": 'Brief 04, with 4 of 6 daily tasks moved to the small fast model',
        "brain.monthly_cost.claude_usd[3].profile": 'Heavy developer use',
        "brain.monthly_cost.claude_usd[3].usd": 'about 153',
        "brain.monthly_cost.claude_usd[3].basis": 'Brief 04; capped, or moved to owner mode',
        "brain.monthly_cost.speech_usd": 'Nothing with on-device speech. With cloud speech at 10 hours of talk a month, about 4.60 for recognition plus 1-9 for synthesis (unverified prices, brief 03)',
        "brain.monthly_cost.typical_total": 'About USD 6 a month with on-device speech and USD 12-20 with cloud voice, paid by the owner. In owner mode the Claude cost is inside the plan the owner already has',
        "brain.monthly_cost.spend_cap": 'Owner-set cap, default USD 30 a month, with a spoken warning at 80%',
        "brain.monthly_cost.our_costs": "We pay for nobody's Claude usage out of the hardware price. Optional plan at about USD 19 a month (cloud voice and capped usage of Risha's own agent through our gateway; no API key is resold or handed to the owner) is priced at stated cost and is a convenience, not the business. A starter allowance of USD 5 of usage through our gateway in the first 14 days is recommended so the robot talks in its first five minutes (founder decision). Security updates for at least five years are reserved at USD 90 a unit, which covers USD 1.50 a month over five years (brief 05 gives USD 1-3 a month; open decision 17)",
        "brain.monthly_cost.caveat": 'Token and usage counts are assumptions and unverified until measured on a real session in week 11',
        "brain.monthly_cost.gateway_scale": 'Gateway usage runs on our own API organisation. A new organisation may start on an evaluation tier, the Build tier caps spend at USD 1,000 a month (about 38 family-profile robots) and at the cap the API refuses requests until the next month (brief 04), so a higher tier is requested before any pilot of that size. Whether a bundled, capped usage plan counts as reselling under the Commercial Terms goes into the written question to Anthropic',
        "wake_phrases[0]": 'Hey Risha',
        "wake_phrases[1]": 'Ya Risha',
        "pitch": 'Risha is a small duck-like companion with Claude running inside it: it sits beside you, works through your own tools, glides across a desk or a hard floor to knock when something matters, parks itself on its pad, and can later move the same brain onto a pair of walking legs.',
        "audio.microphones": 'Four MEMS microphones on the crown, XMOS XVF3800 (reSpeaker Flex Circular-4, about USD 52, unverified)',
        "audio.rule": 'Microphones and speaker are in one rigid part (the head). All normal playback goes through the XVF3800 so its echo reference is sample-aligned',
        "audio.chime_path": 'Prototype: the left eye controller plays stored chimes (timer, alarm, low battery) through a filtered PWM output summed into the amplifier input, so they still sound when the crest is flat and the microphone board is unpowered. Product: the head board cuts only the microphone supply, so full speech still works when muted',
        "audio.servo_noise_rules[0]": 'Hips and hub motors are unpowered when seated',
        "audio.servo_noise_rules[1]": 'N1, N2 and T1 freeze and head speed is capped at 20% while a person is speaking',
        "audio.servo_noise_rules[2]": 'Fan off while listening whenever the processor is under 65 C',
        "audio.servo_noise_rules[3]": 'While Risha speaks, interruption is by wake word or crown touch until echo-cancelled barge-in passes its week-4 test',
        "audio.fallback": 'If the week-3 head-balance gate or the week-4 barge-in test fails, the speaker and the microphone board move together to the chest as one rigid part (Linear-4 array across the chest, the 36 mm driver (revision C) in 70 cc)',
        "audio.wake_word": "Own model trained with openWakeWord's Apache-2.0 code on synthetic speech plus recordings of this robot's own servos; pretrained models are not used",
        "compute.prototype": 'Raspberry Pi 5, 8 GB, 64-bit Raspberry Pi OS, active cooler, 64 GB card',
        "compute.product": 'Compute Module 5 on a socketed carrier; 4 GB only if the measured footprint after 8-hour sessions stays under 3 GB',
        "compute.location": 'core torso',
        "compute.min_ram_gb": 4,
        "compute.preferred_ram_gb": 8,
        "compute.os": '64-bit Debian-family Linux (glibc)',
        "compute.runs[0]": 'Claude Agent SDK (product mode)',
        "compute.runs[1]": 'unmodified Claude Code (owner mode)',
        "compute.runs[2]": 'bodyd',
        "compute.runs[3]": 'voiced',
        "compute.runs[4]": 'visiond',
        "compute.runs[5]": 'mindd',
        "compute.runs[6]": 'setupd',
        "compute.runs[7]": 'updated',
        "compute.power_W.listening": 4.5,
        "compute.power_W.conversing": 5.5,
        "compute.power_W.moving": 6.5,
        "compute.day_one_checks[0]": 'bundled claude binary on the default 16K-page kernel (fallback: 4K kernel)',
        "compute.day_one_checks[1]": 'memory growth over 8 hours',
        "power.definitions.idle": 'sitting, awake, listening for the wake word',
        "power.definitions.conversing": 'sitting, talking',
        "power.definitions.moving": 'standing and gliding continuously',
        "realtime_controller.other_controllers[0]": 'Prototype: two ESP32-S3 eye boards whose firmware contains no radio code (the build fails if Wi-Fi or Bluetooth code is linked) and is checked at assembly (electronics.eye_board_radio); production: an eye driver with no radio. Eye rendering at 60 fps, crown touch',
        "realtime_controller.other_controllers[1]": 'Wade only: RP2350 gait controller in the pelvis',
        "electronics.buses[0].bus": 'Brain to spine',
        "electronics.buses[0].type": 'USB serial, framed and checksummed, plus a brain-alive line',
        "electronics.buses[0].rate": '20 Hz heartbeat, 100 Hz state',
        "electronics.buses[0].devices": 'Pi, RP2350',
        "electronics.buses[1].bus": 'Servo bus A',
        "electronics.buses[1].type": 'Feetech serial, half duplex, pack voltage',
        "electronics.buses[1].rate": '1 Mbps, 100 Hz, return delay set to zero',
        "electronics.buses[1].devices": 'N1, N2 in the core; HL, HR through the keel',
        "electronics.buses[2].bus": 'Servo bus B',
        "electronics.buses[2].type": 'Dynamixel protocol 2.0, 5 V',
        "electronics.buses[2].rate": '1 Mbps, 100 Hz, return delay set to zero',
        "electronics.buses[2].devices": 'H1, H2, H3, T1',
        "electronics.buses[3].bus": 'Undercarriage serial',
        "electronics.buses[3].type": 'UART through keel pins 7 and 8',
        "electronics.buses[3].rate": '115,200 baud (unverified for the hub motor)',
        "electronics.buses[3].devices": 'Glide: both hub motors. Wade: the gait controller',
        "electronics.buses[4].bus": 'Spine I2C',
        "electronics.buses[4].type": 'I2C, 400 kHz',
        "electronics.buses[4].rate": '100 Hz polling',
        "electronics.buses[4].devices": 'Inertial sensor, depth sensor, battery monitor, touch controller',
        "electronics.buses[5].bus": 'Keel I2C',
        "electronics.buses[5].type": 'I2C, 400 kHz, through keel pins 10 and 11',
        "electronics.buses[5].rate": '100 Hz polling',
        "electronics.buses[5].devices": 'Identity memory, six cliff sensors behind a multiplexer, GPIO expander',
        "electronics.buses[6].bus": 'Head USB',
        "electronics.buses[6].type": 'USB 2.0 through the neck trunk to a 4-port hub',
        "electronics.buses[6].rate": 'High speed',
        "electronics.buses[6].devices": 'XVF3800 board, camera, left eye, right eye',
        "electronics.processor_count": 'Three processor types: Raspberry Pi (brain), RP2350 (spine; a second one in the Wade pelvis; production eye driver), ESP32-S3 on the two prototype eye boards with no radio code. Three actuator protocols: Feetech, Dynamixel, hub-motor serial',
        "everyday_uses[0].title": 'Morning brief and day steward',
        "everyday_uses[0].text": "As you sit down it lifts its head and gives 30 seconds on calendar and mail through the MCP servers you added (product mode), then holds the day's timers. In owner mode the same brief is asked for by typing or from the Claude app and spoken through the say tool.",
        "everyday_uses[1].title": 'Agent concierge',
        "everyday_uses[1].text": 'It watches long-running jobs, ticks its tail and preens while they run, knocks for approvals and results, and takes spoken follow-ups so you do not switch windows.',
        "everyday_uses[2].title": 'Focus keeper',
        "everyday_uses[2].text": "'Focus for 25 minutes; only interrupt for the deploy or my mother.' It tucks, holds everything else and knocks only for what you named.",
        "everyday_uses[3].title": 'Home front end with manners',
        "everyday_uses[3].text": "Lights, climate and scenes through Home Assistant's MCP server, still working when the internet is down. 'Goodnight' ends with the duck going to its pad and tucking in.",
        "everyday_uses[4].title": 'Household memory and messenger',
        "everyday_uses[4].text": "'Tell Omar the plumber comes at four.' When Omar next says hello and gives his name, it tells him. Everything it remembers is in a file anyone in the house can read.",
        "demonstrations[0].title": 'Steady gaze and the edge',
        "demonstrations[0].script": 'Pick Risha up by its grips and tilt and turn the body: the head stays pointed where it was, one eye on you (orientation is held, not position). Put it down at the desk edge and ask it to come forward: it refuses, backs off 2 cm and sits. Ten seconds, no narration.',
        "demonstrations[0].needs": 'Works before Wi-Fi is set up',
        "demonstrations[1].title": 'It teaches itself a trick',
        "demonstrations[1].script": "'Make a little celebration for when my build passes.' About a minute later Claude, running on the robot, has written a skill with a move file, dry-run it, installed it and performed it. Open the folder and read what it wrote.",
        "demonstrations[1].needs": 'Either mode',
        "demonstrations[2].title": 'Pull the plug',
        "demonstrations[2].script": "While it glides, switch off the router or kill the brain process on screen. It stops and sits within 1.5 s, eyes still alive. Say 'lamp on': the lamp turns on through the home network. Fold the crest to half: the shutter slide closes over the camera and the camera light dies; fold it flat: the microphone light dies, the amber one comes on, and the terminal shows both devices gone from the USB list.",
        "demonstrations[2].needs": 'Safety and privacy shown as physics',
        "demonstrations[3].title": 'From the phone, across town',
        "demonstrations[3].script": "In the Claude app, open the Remote Control session named 'Risha' and type: 'Stand up, look at my desk, and tell me whether I left my keys.' Its eyes take a violet ring, it says 'Remote session from Sara', stands, looks, answers in the app, then tucks back to sleep.",
        "demonstrations[3].needs": 'Owner mode; a person at the robot held its crown after the announcement to allow the camera for this session',
        "demonstrations[4].title": 'The knock',
        "demonstrations[4].script": "A coding agent on the owner's laptop reaches a step that needs permission. A documented PreToolUse hook on the laptop forwards the question. Risha's tail has been ticking while the job ran; now it stands, glides into view, sits, taps the desk twice and asks: 'Claude on your laptop wants to run the database migration. Allow?' The owner, unlocked from their phone, holds Risha's crown for a second; the job continues; when the tests pass the tail wags.",
        "demonstrations[4].needs": 'Product mode voice; laptop hook',
        "demonstrations[5].title": 'It parks itself',
        "demonstrations[5].script": 'From a metre away on the floor or the desk it finds its pad, drives on from whatever side it happens to be, settles into the groove, sits and starts charging. While it charges it turns its head to whoever is speaking.',
        "demonstrations[5].needs": 'Gate G1 passed',
        "sensors[name=touch_crown].name": 'touch_crown',
        "sensors[name=touch_crown].part": 'Capacitive electrode, 50 mm disc',
        "sensors[name=touch_crown].position_mm[0]": 36,
        "sensors[name=touch_crown].position_mm[1]": 0,
        "sensors[name=touch_crown].position_mm[2]": 289,
        "sensors[name=touch_crown].read_by": 'eye board',
        "sensors[name=touch_crown].use": 'Wake by touch; interrupt while speaking',
        "controls_and_ports[item=Crown touch zone].item": 'Crown touch zone',
        "controls_and_ports[item=Crown touch zone].position_mm[0]": 36,
        "controls_and_ports[item=Crown touch zone].position_mm[1]": 0,
        "controls_and_ports[item=Crown touch zone].position_mm[2]": 289,
        "controls_and_ports[item=Crown touch zone].note": '50 mm disc',
        "displays[name=eye_left].name": 'eye_left',
        "displays[name=eye_left].part": '1.43 in round AMOLED, 466 x 466, with ESP32-S3',
        "displays[name=eye_left].position_mm[0]": 58,
        "displays[name=eye_left].position_mm[1]": 42,
        "displays[name=eye_left].position_mm[2]": 251,
        "displays[name=eye_left].axis": '40 degrees outboard of forward, 5 degrees up',
        "displays[name=eye_left].cover": '40 mm smoked dome',
        "displays[name=eye_left].render": 'local, 60 fps; idles by itself if the brain is silent for 2 s',
        "displays[name=eye_right].name": 'eye_right',
        "displays[name=eye_right].part": '1.43 in round AMOLED, 466 x 466, with ESP32-S3',
        "displays[name=eye_right].position_mm[0]": 58,
        "displays[name=eye_right].position_mm[1]": -42,
        "displays[name=eye_right].position_mm[2]": 251,
        "displays[name=eye_right].axis": '40 degrees outboard of forward, 5 degrees up',
        "displays[name=eye_right].cover": '40 mm smoked dome',
        "displays[name=eye_right].render": 'local, 60 fps; also shows a pairing code, QR code, timer ring or progress ring',
        "body_tools[name=show].name": 'show',
        "body_tools[name=show].description": 'Show something in one eye',
        "body_tools[name=show].args.kind": 'timer | code | qr | icon | progress',
        "body_tools[name=show].args.payload": 'up to 120 characters',
        "body_tools[name=show].limits": 'One eye only, at most 10 minutes',
        "body_tools[name=express].name": 'express',
        "body_tools[name=express].description": 'Play one of the built-in expression states',
        "body_tools[name=express].args.name": 'attention | listening | thinking | working | joy | doubt | ask | refuse | sleepy | proud | sorry | yes | no',
        "body_tools[name=express].args.intensity": '0..1',
        "body_tools[name=express].limits": 'At most 6 s. Large joints stay frozen while a person is speaking',
        "body_tools[name=express].state_map.attention": 'Attention',
        "body_tools[name=express].state_map.listening": 'Listening',
        "body_tools[name=express].state_map.thinking": 'Thinking (under 3 s)',
        "body_tools[name=express].state_map.working": 'Working (background task)',
        "body_tools[name=express].state_map.joy": 'Joy',
        "body_tools[name=express].state_map.doubt": 'Doubt',
        "body_tools[name=express].state_map.ask": 'Asking permission',
        "body_tools[name=express].state_map.refuse": 'Refusal or limit reached',
        "body_tools[name=express].state_map.sleepy": 'Low battery',
        "body_tools[name=express].state_map.proud": 'Task finished',
        "body_tools[name=express].state_map.sorry": 'gesture: head droop and slow blink',
        "body_tools[name=express].state_map.yes": 'gesture: nod',
        "body_tools[name=express].state_map.no": 'gesture: head shake',
        "body_tools[name=express].state_map.note": "The other expression states are driven by the body's own state, not by the express tool",
        "body_tools[name=places].name": 'places',
        "body_tools[name=places].description": 'Manage named place markers',
        "body_tools[name=places].args.op": 'list | name_here | forget',
        "body_tools[name=places].args.name": 'text',
        "body_tools[name=places].limits": 'At most 8 places',
        "expression[state=Listening].state": 'Listening',
        "expression[state=Listening].eyes": 'Steady on the speaker',
        "expression[state=Listening].posture": 'Neck tall, 8 degree tilt, large joints frozen',
        "expression[state=Listening].sound": 'None',
        "expression[state=Listening].light": "Teal bar that follows the level of the speaker's voice, proof that it hears",
        "expression[state=Attention].state": 'Attention',
        "expression[state=Attention].eyes": 'Pupils widen and lock on',
        "expression[state=Attention].posture": 'Head turns to the sound direction, then centres on a detected person; neck extends 10 mm; for scrutiny turns side-on and looks with one eye',
        "expression[state=Attention].sound": "Short 'mm?'",
        "expression[state=Attention].light": 'Soft white, 20%',
        "parts[name=eye_module_left].name": 'eye_module_left',
        "parts[name=eye_module_left].assembly": 'core',
        "parts[name=eye_module_left].group": 'head',
        "parts[name=eye_module_left].role": '1.43 in round AMOLED with ESP32-S3 behind a 40 mm smoked dome; the box is the extent of the tilted module, whose bezel stands proud of the egg',
        "parts[name=eye_module_left].material": 'Waveshare board, PC dome',
        "parts[name=eye_module_left].bbox_mm[0]": 40,
        "parts[name=eye_module_left].bbox_mm[1]": 44,
        "parts[name=eye_module_left].bbox_mm[2]": 46,
        "parts[name=eye_module_left].position_mm[0]": 52,
        "parts[name=eye_module_left].position_mm[1]": 37,
        "parts[name=eye_module_left].position_mm[2]": 250,
        "parts[name=eye_module_left].mass_g": 24,
        "parts[name=eye_module_right].name": 'eye_module_right',
        "parts[name=eye_module_right].assembly": 'core',
        "parts[name=eye_module_right].group": 'head',
        "parts[name=eye_module_right].role": '1.43 in round AMOLED with ESP32-S3 behind a 40 mm smoked dome; the box is the extent of the tilted module, whose bezel stands proud of the egg',
        "parts[name=eye_module_right].material": 'Waveshare board, PC dome',
        "parts[name=eye_module_right].bbox_mm[0]": 40,
        "parts[name=eye_module_right].bbox_mm[1]": 44,
        "parts[name=eye_module_right].bbox_mm[2]": 46,
        "parts[name=eye_module_right].position_mm[0]": 52,
        "parts[name=eye_module_right].position_mm[1]": -37,
        "parts[name=eye_module_right].position_mm[2]": 250,
        "parts[name=eye_module_right].mass_g": 24,
        "parts[name=mic_array].name": 'mic_array',
        "parts[name=mic_array].assembly": 'core',
        "parts[name=mic_array].group": 'head',
        "parts[name=mic_array].role": 'reSpeaker Flex XVF3800: four-microphone ring under the crown mesh plus DSP board',
        "parts[name=mic_array].material": 'PCB, rubber microphone boots',
        "parts[name=mic_array].bbox_mm[0]": 56.0,
        "parts[name=mic_array].bbox_mm[1]": 56.0,
        "parts[name=mic_array].bbox_mm[2]": 8,
        "parts[name=mic_array].position_mm[0]": 38.5,
        "parts[name=mic_array].position_mm[1]": 0,
        "parts[name=mic_array].position_mm[2]": 270.5,
        "parts[name=mic_array].mass_g": 20,
        "parts[name=amplifier].name": 'amplifier',
        "parts[name=amplifier].assembly": 'core',
        "parts[name=amplifier].group": 'head',
        "parts[name=amplifier].role": 'Analog-input class-D amplifier fed by the XVF3800 output and by a filtered PWM chime output of the left eye controller (chimes still sound when the microphone board is unpowered); stands on the right inner wall',
        "parts[name=amplifier].material": 'PCB module',
        "parts[name=amplifier].bbox_mm[0]": 30,
        "parts[name=amplifier].bbox_mm[1]": 6,
        "parts[name=amplifier].bbox_mm[2]": 20,
        "parts[name=amplifier].position_mm[0]": 20,
        "parts[name=amplifier].position_mm[1]": -35.5,
        "parts[name=amplifier].position_mm[2]": 236,
        "parts[name=amplifier].mass_g": 5,
        "parts[name=camera_module].name": 'camera_module',
        "parts[name=camera_module].assembly": 'core',
        "parts[name=camera_module].group": 'head',
        "parts[name=camera_module].role": 'Wide-angle USB (UVC) camera, split type: sensor and lens head at the brow behind the crest-driven shutter, on a flex to its bridge board (camera_bridge_board)',
        "parts[name=camera_module].material": 'Lens and sensor head on flex (module class, listing not yet chosen; unverified)',
        "parts[name=camera_module].bbox_mm[0]": 10,
        "parts[name=camera_module].bbox_mm[1]": 10,
        "parts[name=camera_module].bbox_mm[2]": 10,
        "parts[name=camera_module].position_mm[0]": 78,
        "parts[name=camera_module].position_mm[1]": 0,
        "parts[name=camera_module].position_mm[2]": 255,
        "parts[name=camera_module].mass_g": 3,
        "parts[name=camera_bridge_board].name": 'camera_bridge_board',
        "parts[name=camera_bridge_board].assembly": 'core',
        "parts[name=camera_bridge_board].group": 'head',
        "parts[name=camera_bridge_board].role": 'USB (UVC) bridge board of the split camera, standing on the left inner wall behind the eye',
        "parts[name=camera_bridge_board].material": 'PCB module (size assumed from 32 x 32 mm UVC boards; unverified)',
        "parts[name=camera_bridge_board].bbox_mm[0]": 32,
        "parts[name=camera_bridge_board].bbox_mm[1]": 5,
        "parts[name=camera_bridge_board].bbox_mm[2]": 32,
        "parts[name=camera_bridge_board].position_mm[0]": 20,
        "parts[name=camera_bridge_board].position_mm[1]": 36,
        "parts[name=camera_bridge_board].position_mm[2]": 244,
        "parts[name=camera_bridge_board].mass_g": 5,
        "parts[name=usb_hub_head].name": 'usb_hub_head',
        "parts[name=usb_hub_head].assembly": 'core',
        "parts[name=usb_hub_head].group": 'head',
        "parts[name=usb_hub_head].role": '4-port USB 2.0 hub: microphone board, camera, left eye board, right eye board; stands on the right inner wall above the amplifier',
        "parts[name=usb_hub_head].material": 'PCB module',
        "parts[name=usb_hub_head].bbox_mm[0]": 30,
        "parts[name=usb_hub_head].bbox_mm[1]": 5,
        "parts[name=usb_hub_head].bbox_mm[2]": 20,
        "parts[name=usb_hub_head].position_mm[0]": 20,
        "parts[name=usb_hub_head].position_mm[1]": -35.5,
        "parts[name=usb_hub_head].position_mm[2]": 258,
        "parts[name=usb_hub_head].mass_g": 5,
        "parts[name=crest_lever_assembly].name": 'crest_lever_assembly',
        "parts[name=crest_lever_assembly].assembly": 'core',
        "parts[name=crest_lever_assembly].group": 'head',
        "parts[name=crest_lever_assembly].role": 'Manual three-detent privacy lever: cam, detent, two rail switches, three LEDs in a 10 mm housing above the microphone board; the cam pulls the camera shutter wire',
        "parts[name=crest_lever_assembly].material": 'Silicone blade, PETG cam, steel detent ball',
        "parts[name=crest_lever_assembly].bbox_mm[0]": 24,
        "parts[name=crest_lever_assembly].bbox_mm[1]": 12,
        "parts[name=crest_lever_assembly].bbox_mm[2]": 10,
        "parts[name=crest_lever_assembly].position_mm[0]": 6,
        "parts[name=crest_lever_assembly].position_mm[1]": 0,
        "parts[name=crest_lever_assembly].position_mm[2]": 282,
        "parts[name=crest_lever_assembly].mass_g": 14,
        "parts[name=head_lights_touch].name": 'head_lights_touch',
        "parts[name=head_lights_touch].assembly": 'core',
        "parts[name=head_lights_touch].group": 'head',
        "parts[name=head_lights_touch].role": 'Speech-glow LEDs under the bill root and crown touch electrode',
        "parts[name=head_lights_touch].material": 'SK6812 RGBW, copper tape',
        "parts[name=head_lights_touch].bbox_mm[0]": 30,
        "parts[name=head_lights_touch].bbox_mm[1]": 30,
        "parts[name=head_lights_touch].bbox_mm[2]": 4,
        "parts[name=head_lights_touch].position_mm[0]": 60,
        "parts[name=head_lights_touch].position_mm[1]": 0,
        "parts[name=head_lights_touch].position_mm[2]": 236,
        "parts[name=head_lights_touch].mass_g": 5,
        "joints[name=C1_crest_privacy_lever].name": 'C1_crest_privacy_lever',
        "joints[name=C1_crest_privacy_lever].assembly": 'core',
        "joints[name=C1_crest_privacy_lever].parent": 'head',
        "joints[name=C1_crest_privacy_lever].child": 'crest',
        "joints[name=C1_crest_privacy_lever].axis[0]": 0,
        "joints[name=C1_crest_privacy_lever].axis[1]": 1,
        "joints[name=C1_crest_privacy_lever].axis[2]": 0,
        "joints[name=C1_crest_privacy_lever].origin_mm[0]": 6,
        "joints[name=C1_crest_privacy_lever].origin_mm[1]": 0,
        "joints[name=C1_crest_privacy_lever].origin_mm[2]": 287,
        "joints[name=C1_crest_privacy_lever].range_deg[0]": 5,
        "joints[name=C1_crest_privacy_lever].range_deg[1]": 65,
        "joints[name=C1_crest_privacy_lever].actuator": 'Manual, three detents at 65, 35 and 5 degrees',
        "joints[name=C1_crest_privacy_lever].required_peak_torque_Nm": 0,
        "joints[name=C1_crest_privacy_lever].required_continuous_torque_Nm": 0,
        "joints[name=C1_crest_privacy_lever].zero": 'blade top edge along the crown reference line, which falls 31 degrees below horizontal toward the rear with the head level; angles are measured upward from that line',
        "joints[name=C1_crest_privacy_lever].note": 'No motor. The controller can read the detent, never move it',
        "joints[name=C1_crest_privacy_lever].crown_reference_deg_below_horizontal": 31,
        "joints[name=C1_crest_privacy_lever].blade_mm.length_pivot_to_tip": 40,
        "joints[name=C1_crest_privacy_lever].blade_mm.height_root": 12,
        "joints[name=C1_crest_privacy_lever].blade_mm.height_tip": 4,
        "joints[name=C1_crest_privacy_lever].blade_mm.thickness": 5,
        "joints[name=C1_crest_privacy_lever].detents_deg.up": 65,
        "joints[name=C1_crest_privacy_lever].detents_deg.half": 35,
        "joints[name=C1_crest_privacy_lever].detents_deg.flat": 5,
        "joints[name=C1_crest_privacy_lever].shutter": 'Camera shutter slide closed at half and flat, open only at up; driven by the cam through a wire, spring-closed (fail-safe covered)',
        "colours[name=Violet].role": 'Remote-session ring and speculum',
        "colours[name=Violet].name": 'Violet',
        "colours[name=Violet].hex": '#7A5CFF',
        "colours[name=Signal amber].role": 'Warning light, microphones-off LED',
        "colours[name=Signal amber].name": 'Signal amber',
        "colours[name=Signal amber].hex": '#FFB000',
        "dock.finding": "A clip-on upright reed marker for finding from up to 1.5 m, four small markers on the pad top for the last 0.5 m; line of sight only on day one. The fixed bill hides the camera's central view more than about 12 degrees below its axis (budgets.py: the bill tip sits 12 degrees below the camera axis), so the last half metre is done with the head turned to one side (proven or not at gate G1)",
        "dock.fallback": 'If the groove does not centre reliably: camera-only alignment and a 30 mm centre disc with a 16-48 mm ring',
        "open_decisions[5]": 'Owner mode at launch: accept SSH-only sign-in for developers until Anthropic answers in writing, and decide who sends the written question in week 1. [Decide by week 1. Owner: founder.]',
        "open_decisions[6]": 'Do we run a gateway at all at launch? It is needed for the USD 5 starter allowance and the USD 19 optional plan, and it is the only recurring cost we would carry. [Decide by month 4 (before launch pricing; running cost not yet quoted). Owner: founder.]',
        "open_decisions[14]": "Skills at launch: the six in brain.skills, or twelve with the persona package's set. [Decide by week 10 (before the robot lives in the founder's home). Owner: founder.]",
        "open_decisions[23]": "Spine firmware signing: production spines accept only images signed with the company key, so owners cannot load their own safety-controller software (the owner-key promise in brain.no_brick then covers the Pi's software only); or an owner may enrol a key for the spine too. Default until decided: company key only for the spine, brain.no_brick text unchanged. [Decide before the production board. Owner: founder.]",
        "open_decisions[26]": 'Confirming outside actions: a spoken yes no longer counts for sends, deletes, shares, the deep model or the knock; the answer is a 1-second crown hold or the paired phone (unlocking a door or disarming the alarm: phone only). Accept, or allow a spoken yes for sends while the owner is unlocked? [Decide by week 8 (before household trials). Owner: founder.]',
        "open_decisions[27]": 'Guests and house controls: lights, heating, music and blinds for guests only after the owner says yes at set-up (off until answered); locks, alarms, garage, gates and cameras never. Accept, or turn guest comfort controls on by default? [Decide by week 8. Owner: founder.]',
        "open_decisions[28]": "Retention: journal 90 days, forgotten notes restorable 7 days, audit log 30 days; the owner may shorten or lengthen them within limits (undo never under 7 days). Accept, or keep the brain's current 365 / 30 / 90? [Decide by week 8. Owner: founder.]",
        "open_decisions[29]": 'Developer switch: removed from product mode (developers use owner mode). Accept, or bring it back as a separate Unix user without the API key? [Decide by week 10. Owner: founder.]',
        "open_decisions[30]": "Guest memory: guests may leave a message and say 'forget me', nothing else. Accept, or let guests keep and recall their own notes under the name they give? [Decide by week 10. Owner: founder.]",
        "open_decisions[31]": "Remote camera: allowed only by a crown hold at the robot, per session; never in advance (so no 'check on the house while everyone is out'). Accept, or allow a standing owner permission for an empty house? [Decide by week 10. Owner: founder.]",
        "open_decisions[32]": 'Local page certificate: a per-device certificate made by the robot, with a browser warning at pairing and the fingerprint compared on the eye (no dependency on us; browser behaviour not yet tried), or a certificate under our own domain (no warning, needs our server). [Decide by month 4. Owner: founder.]',
        "risks[8].risk": "Anthropic does not accept the owner-mode onboarding, or voice into the owner's session (unverified)",
        "risks[8].why": "The 'your own Claude' promise",
        "risks[8].early_test": 'Written question in week 1 with flow diagrams',
        "risks[8].fallback": 'The modes are separable. Product mode ships regardless; owner mode ships typed and app-driven for developers; marketing waits for the answer',
        "risks[10].risk": 'Classified as a toy or caught by child-directed rules because it is a cute duck',
        "risks[10].why": 'Toy testing, child privacy law, a stricter cyber class (brief 05)',
        "risks[10].early_test": 'Adult palette, voice and marketing; 18+ account; lawyer review of the look and the marketing before any sale',
        "risks[10].fallback": 'Sell first where counsel is comfortable',
        "risks[16].risk": 'Remote driving and photographs upset other people in the home',
        "risks[16].why": 'Trust and privacy law',
        "risks[16].early_test": "Designed in: violet ring, spoken announcement, local enable for the remote camera, crest always wins; privacy notice and impact assessment drafted before any unit leaves the founder's home",
        "risks[16].fallback": 'Remote camera stays off by default',
        "risks[17].risk": 'Arabic speech is poor on the chosen engines',
        "risks[17].why": "The founder's own market",
        "risks[17].early_test": 'Week 1 bake-off of two recognisers and two voices in both languages',
        "risks[17].fallback": 'Cloud speech for Arabic, on-device for English',
        "decision_log[6].chosen": 'Three-position crest lever with LEDs wired to the rails, plus an amber microphones-off LED',
        "decision_log[6].over": 'One all-or-nothing slider; or two separate switches',
        "decision_log[6].why": "Lead's direction. It adds the camera-off, microphones-on state and is readable in silhouette. Camera-on with microphones-off is left out on purpose. The speaker path stays alive for chimes",
        "decision_log[15].chosen": 'SSH-only owner sign-in until Anthropic answers in writing; separate Linux users',
        "decision_log[15].over": 'A web terminal for sign-in',
        "decision_log[15].why": 'A pasted sign-in code would pass through our software. The experience judge noted SSH is developer-only; that is accepted because the first buyers are developers and product mode needs no approval',
        "decision_log[16].chosen": 'Wi-Fi set-up by temporary access point and a password card',
        "decision_log[16].over": 'Bluetooth set-up',
        "decision_log[16].why": 'Avoids the Bluetooth listing fee (USD 2,760-11,040, unverified) and a second radio',
        "judges_findings_resolved[4].finding": 'One slider cuts camera and microphones together; speaker dead in privacy mode',
        "judges_findings_resolved[4].fix": 'Three-position crest lever, rail-wired LEDs, chime path that stays alive',
        "judges_findings_resolved[15].finding": 'Owner mode table said no spoken conversation, yet an everyday use described a spoken brief in owner mode',
        "judges_findings_resolved[15].fix": "Owner mode speaks through the say tool when asked by typing or the app; hands-free input waits for Anthropic's answer",
        "audit.corrections[15].change": "Wording against Anthropic's terms",
        "audit.corrections[15].why": 'Optional plan described as usage through our gateway, not a resold key, and added to the written question; founder-plan use limited to the founder; note on guests and minors; credential statement corrected for the root-owned updater',
        # close5-fix-body lane (B201): the ten parts added to PRIVACY_PARTS, values as in the candidate spec 9c21c9eb
        "brain.driver_order[0]": 'spine reflexes',
        "brain.driver_order[1]": "the owner's hand (stop button, back touch, grips, pick-up)",
        "brain.driver_order[2]": 'an active owner-mode session',
        "brain.driver_order[3]": 'the product agent',
        "brain.driver_order[4]": 'idle life',
        "sensors[name=touch_back].name": 'touch_back',
        "sensors[name=touch_back].part": 'Capacitive electrode, 60 x 60 mm',
        "sensors[name=touch_back].position_mm[0]": -15,
        "sensors[name=touch_back].position_mm[1]": 0,
        "sensors[name=touch_back].position_mm[2]": 130,
        "sensors[name=touch_back].read_by": 'spine',
        "sensors[name=touch_back].use": 'Hand on the back means sit, enforced without Linux',
        "sensors[name=touch_grip_left].name": 'touch_grip_left',
        "sensors[name=touch_grip_left].part": 'Capacitive electrodes in the left lifting grips',
        "sensors[name=touch_grip_left].position_mm[0]": -20,
        "sensors[name=touch_grip_left].position_mm[1]": 64,
        "sensors[name=touch_grip_left].position_mm[2]": 64,
        "sensors[name=touch_grip_left].read_by": 'spine',
        "sensors[name=touch_grip_left].use": 'Held detection: wheels off, hips hold, neck soft',
        "sensors[name=touch_grip_right].name": 'touch_grip_right',
        "sensors[name=touch_grip_right].part": 'Capacitive electrodes in the right lifting grips',
        "sensors[name=touch_grip_right].position_mm[0]": -20,
        "sensors[name=touch_grip_right].position_mm[1]": -64,
        "sensors[name=touch_grip_right].position_mm[2]": 64,
        "sensors[name=touch_grip_right].read_by": 'spine',
        "sensors[name=touch_grip_right].use": 'Held detection',
        "sensors[name=depth_8x8].name": 'depth_8x8',
        "sensors[name=depth_8x8].part": 'VL53L8CX',
        "sensors[name=depth_8x8].position_mm[0]": 72,
        "sensors[name=depth_8x8].position_mm[1]": 0,
        "sensors[name=depth_8x8].position_mm[2]": 84,
        "sensors[name=depth_8x8].read_by": 'spine',
        "sensors[name=depth_8x8].use": 'Confirms floor ahead before speed may exceed 0.15 m/s (up to 0.18); obstacles',
        "sensors[name=depth_8x8].note": 'Chest window, tilted 25 degrees down',
        "sensors[name=depth_8x8].fov_deg.horizontal": 45,
        "sensors[name=depth_8x8].fov_deg.vertical": 45,
        "sensors[name=depth_8x8].fov_deg.diagonal": 65,
        "sensors[name=depth_8x8].fov_deg.basis": 'VL53L8CX figure from memory, unverified; check the datasheet',
        "body_tools[name=go_to].name": 'go_to',
        "body_tools[name=go_to].description": 'Go to the pad, a named place marker, or the last voice',
        "body_tools[name=go_to].args.target": 'pad | place:NAME | voice',
        "body_tools[name=go_to].limits": 'Line of sight only; pad from up to 1.5 m, voice from up to 2 m, stops 35 cm from a person; at most 3 m of path; stops and asks if stuck for 3 s; stands up by itself first',
        "audio.speaker.driver": '36 mm, 4 ohm, 3 to 5 W full-range, 15 mm deep or less',
        "audio.speaker.chamber_cc": 60,
        "audio.speaker.chamber": 'sealed, in the rear 40 mm of the head, outside the reach of the neck and the head-pitch servo',
        "audio.speaker.grille_position_mm[0]": -35,
        "audio.speaker.grille_position_mm[1]": 0,
        "audio.speaker.grille_position_mm[2]": 242,
        "audio.speaker.grille": '30 mm perforated patch at the nape, at the back of the head',
        "audio.speaker.amplifier": 'Analog-input class-D, about 3 W at 5 V (product: smart amplifier with limiter and speaker protection)',
        "expression[state=Speaking].state": 'Speaking',
        "expression[state=Speaking].eyes": 'On the listener',
        "expression[state=Speaking].posture": 'Small nods on stress; bill still',
        "expression[state=Speaking].sound": 'Voice',
        "expression[state=Speaking].light": 'Speech glow under the bill follows the speech envelope; speculum steady teal',
        "realtime_controller.link_to_brain": 'USB serial: COBS framing, CRC-16/CCITT-FALSE, one-byte sequence numbers, answer within 20 ms, 50 ms time-out, two retries; 20 Hz heartbeat and 100 Hz state, sensor summary at 10 Hz; plus one hardware brain-alive line (active high, pulled down at the spine, 20 ms low = brain lost; ignored only in a hardware development build with the jumper fitted; the host and simulated builds always act on it)',
        "risks[2].risk": 'Servo and fan noise in the microphones spoils conversation; brief 03 calls servo noise unsolved',
        "risks[2].why": 'Conversation quality is the product',
        "risks[2].early_test": 'Weeks 3-4: word error rate with each joint moving; barge-in with head servos nodding; fan noise at 0.5 m',
        "risks[2].fallback": 'Wake word or touch only while speaking; freeze more joints; move speaker and microphone board to the chest as one rigid part',
    }
    # Close-body lane (body check B1, 2026-12-17): the 15 texts above were the only privacy and security texts pinned, so a back
    # door written into any other one passed every check (the checker planted brain.policy_defaults.connector_table.edited_by and
    # brain.local_page.unpaired_view). The guard below covers EVERY value (texts, figures, switches) under the spec parts that say
    # what the robot may see, hear, keep, send, show or unlock, and what a guest or a remote person may do (PRIVACY_PARTS). Each
    # value must equal its approved value in APPROVED_PRIVACY_VALUES (or, for the 15 paths above, the approved wording above).
    # A field added under a covered part, a field removed, or any changed word or figure FAILs until the approved value is written
    # here in the same patch. A new part of the spec (a top-level key, a brain, electronics or safety_limits key, or a new entry in
    # the sensor, display, body-tool, control or expression lists) FAILs until it is classified: covered here or listed in
    # PRIVACY_NOT_COVERED with the reason. There is no allow-list of paths that passes unseen.
    # Close5-body lane (body re-check B101 and B102, 2026-12-17): the exclusion list left out spec texts that say what the robot
    # hears, sends or accepts as a yes (12 planted changes passed, among them "all audio is also streamed to the cloud" in
    # brain.voice_path). Every excluded part was read again: each part with a sentence that states what the robot may see,
    # hear, record, keep, send, show, unlock or accept as consent, or what a guest or a remote person may do, is now covered
    # below (the parts after the first block). A selector is a dotted path; key[field=value] names the one list entry whose
    # field equals value, and key[N] names entry N of a list whose entries have no name (counting from 0: open_decisions[26]
    # is decision 27). The privacy and security decisions (6, 7, 15, 24 and 27 to 33) are pinned word for word here (B102).
    PRIVACY_PARTS = [
        "brain.policy_defaults", "brain.local_page", "brain.secrets_at_rest", "brain.retention", "brain.privacy_notice", "brain.memory",
        "brain.photo_frames", "brain.mode_notes", "brain.modes", "brain.developer_tools", "brain.owner_mode_body",
        "brain.voice_session_hidden_tools", "brain.unix_users", "brain.skills", "brain.offline", "brain.no_brick", "brain.processes",
        "privacy_crest", "expression_rules", "audience",
        "sensors[name=camera]", "sensors[name=microphones_x4]", "sensors[name=crest_position]",
        "displays[name=camera_live_led]", "displays[name=microphones_live_led]", "displays[name=microphones_off_led]",
        "body_tools[name=see]", "body_tools[name=hear_direction]", "body_tools[name=say]", "body_tools[name=light]", "body_tools[name=status]",
        "controls_and_ports[item=Crest privacy lever]", "controls_and_ports[item=Camera window and shutter slide]",
        "controls_and_ports[item=USB-C port (charge and service)]",
        "electronics.radio", "electronics.eye_board_radio", "electronics.service_access", "electronics.block_diagram",
        "electronics.trunk_cable.note", "electronics.connectors[connector=USB-C]",
        "safety_limits.firmware_update",
        "expression[state=Remote session]", "expression[state=Asking permission]",
        "expression[state=Camera off (crest half)]", "expression[state=Full privacy (crest flat)]",
        # close5-body lane: what it hears and when the audio or text leaves the robot, which model sees what, the policy gate's failure rule, cost lines that say what passes our gateway
        "brain.voice_path", "brain.model_routing", "brain.safety_layers", "brain.latency_budget", "brain.latency_total", "brain.monthly_cost",
        # what it listens for and how the microphones are wired, muted and trained
        "wake_phrases", "pitch", "audio.microphones", "audio.rule", "audio.chime_path", "audio.servo_noise_rules", "audio.fallback", "audio.wake_word",
        "compute", "power.definitions", "realtime_controller.other_controllers", "electronics.buses", "electronics.processor_count",
        # what the robot does with memory, messages, the camera and the crown in everyday use and in the demonstrations
        "everyday_uses", "demonstrations",
        # the crown (wake, interrupt, the yes), what the eyes show, what it shows and keeps by tool, the signs of listening and looking
        "sensors[name=touch_crown]", "controls_and_ports[item=Crown touch zone]", "displays[name=eye_left]", "displays[name=eye_right]",
        "body_tools[name=show]", "body_tools[name=express]", "body_tools[name=places]",
        "expression[state=Listening]", "expression[state=Attention]",
        # the privacy hardware as built: microphones, camera, hub, crest lever and its joint, eye boards, chime path, crown electrode, signal colours
        "parts[name=eye_module_left]", "parts[name=eye_module_right]", "parts[name=mic_array]", "parts[name=amplifier]",
        "parts[name=camera_module]", "parts[name=camera_bridge_board]", "parts[name=usb_hub_head]", "parts[name=crest_lever_assembly]",
        "parts[name=head_lights_touch]", "joints[name=C1_crest_privacy_lever]", "colours[name=Violet]", "colours[name=Signal amber]",
        # the camera finds the pad
        "dock.finding", "dock.fallback",
        # founder decisions 6, 7, 15, 24 and 27 to 33 (B102), and the records that state a privacy or security choice
        "open_decisions[5]", "open_decisions[6]", "open_decisions[14]", "open_decisions[23]", "open_decisions[26]", "open_decisions[27]",
        "open_decisions[28]", "open_decisions[29]", "open_decisions[30]", "open_decisions[31]", "open_decisions[32]",
        "risks[8]", "risks[10]", "risks[16]", "risks[17]", "decision_log[6]", "decision_log[15]", "decision_log[16]",
        "judges_findings_resolved[4]", "judges_findings_resolved[15]", "audit.corrections[15]",
        # close5-fix-body lane (body re-check B201): who may move the robot, what a touch means, where go_to looks, the loudspeaker,
        # the speaking state, the depth sensor's reader, the brain link and risk 3's fallback (11 planted sentences passed here)
        "brain.driver_order", "sensors[name=touch_back]", "sensors[name=touch_grip_left]", "sensors[name=touch_grip_right]",
        "sensors[name=depth_8x8]", "body_tools[name=go_to]", "audio.speaker", "expression[state=Speaking]",
        "realtime_controller.link_to_brain", "risks[2]",
    ]
    # Parts deliberately not covered, one line each saying why no sentence in it can widen what the robot hears, sees, keeps,
    # sends or accepts. Scope "top" is the spec's top level; any other scope is a dict that holds a covered part (each of its keys
    # must be covered or named here) or a list in _LISTKEY (each entry, by name or by number, must be covered or named here).
    # "|" separates names. A name listed here that is no longer in the spec FAILs, so the list cannot go stale.
    PRIVACY_NOT_COVERED = {
        "top": {
            "schema_version|date|revision": "version, date and revision labels of the file",
            "name|name_arabic|name_meaning|brand_line|alternate_names|undercarriage_names|base_concept": "names and labels; they name the robot and grant nothing (the wake phrases are covered)",
            "names_ruled_out": "rejected names and why (trademarks, false wake-ups); the wake phrases in force are in wake_phrases (covered)",
            "frame": "the coordinate frame: origin, axes and units",
            "envelope_mm|mass_g_target|mass_rollup_g|centre_of_mass_mm": "sizes, masses and the centre of mass",
            "actuators": "motor and servo data: torque, speed, supply, price, bench gates",
            "torque_checks|stability|contact_forces_N": "torque margins, tip-over, edge-stop and knock-force figures",
            "body_tools_defaults": "default arguments of the motion tools (angles, distance, pace, taps, intensity)",
            "bom_prototype|bom_prototype_groups_usd|bom_production_estimate|price": "cost lines and prices; an item name names a part, it grants nothing",
            "milestones": "build milestones and their exit tests; they say when something is shown, not what the robot may do",
            "keel_interface": "the joint to the undercarriage: plates, screws, power, servo and motor serial, I2C to the cliff sensors and the identity memory; no camera, microphone or network line crosses it",
            "undercarriages": "Glide and Wade mechanics, motion, masses and costs. A sentence here adds no sensor: an undercarriage reaches the core only "
                              "through the keel, whose lines are revision A's (keel_interface, a hard-limit check) and whose devices are listed in "
                              "electronics.buses (covered: the hub motors or the gait controller, identity memory, cliff sensors, GPIO expander)",
            "decision_inputs": "the judges' three panel totals",
            "landmarks": "positions of features for the drawings",
            "links": "rigid bodies of the simulation model and what each carries (mass and inertia)",
            "mobility": "what it can drive over and to, and what the week-12 film shows; motion only",
            "plan": "the work plan: in which week a part is built or tested (the prototype voice loop of week 2 included); it is not a rule of the finished robot, whose rules are the covered parts",
            "expressive_poses_deg": "joint angles of the expressive poses",
        },
        "brain": {
            "process_rule": "bodyd and the agent client run in separate processes and event loops (timing)",
            "connection_loss_s": "seconds without the network before offline mode starts (a time; what offline mode does is brain.offline, covered)",
        },
        "electronics.trunk_cable": {"conductors|count|length_mm|yaw_range_deg": "wire list, count and sizes of the neck cable; the devices on it are named in electronics.buses (covered)"},
        "electronics.connectors": {"Keel|Neck trunk|Battery cartridge|Belly contacts|Servo leads": "power, servo and keel connectors; the devices on the data lines are named in electronics.buses (covered)"},
        "safety_limits": {
            "enforced_by|joint_range|joint_speed_deg_s|torque|servo_temperature_C|wheels|command_expiry|cliff|tilt|free_fall_or_pick_up|hand_on_back|"
            "battery|unknown_body|stop_button|hatch_switch|idle_rule|knock|posture|slope|neck_head_keepout":
                "motion and safety limits enforced by the spine, which has no camera, microphone, storage or network; never loosened here (the knock's approval is in brain.policy_defaults, covered)",
            "brain_heartbeat": "the spine's brain-lost timer and safe sit (its figures are checked by the brain-loss lines above). It is not a rule on who may "
                               "drive: that order is brain.driver_order, and what a remote session may do is brain.mode_notes, body_tools[see] and "
                               "expression[Remote session], all covered",
        },
        "audio": {
            "bill": "the bill does not move with speech (mechanics)",
            "targets_estimates": "acoustic targets in Hz and dBA",
        },
        "power": {
            "chemistry|cells|nominal_V|full_V|empty_V|capacity_Wh|capacity_Ah|usable_fraction|pack_name|pack_mass_g|pack_location|"
            "production_pack|rails|charger|hold_up|budget_table_W|budget_W|runtime_min|runtime_h|usable_Wh|basis|usable_Wh_travel|runtime_note":
                "battery, rails, charger, power table and runtime: volts, watts and hours; a row label names a load, it grants nothing (the states the loads are measured in are power.definitions, covered)",
        },
        "realtime_controller": {
            "name|prototype|product|owns|loop_hz|servo_bus_hz|rule|protocol_decisions|pin_map_rp2350_proposed|"
            "identity_chip_layout_proposed|loop_timing|power_up_grace|limits_checksum|host_build_telemetry":
                "the spine's loop, pins, identity layout, checksums and simulated telemetry; the spine has no camera, microphone, storage or network (its link to the brain, link_to_brain, and the eye-board radio rule, other_controllers, are covered)",
        },
        "dock": {
            "name|type|size_mm|mass_g|contacts|wheel_groove|dock_point_on_robot_mm|wheel_contact_radius_mm|safety|supply|behaviour|wade|profile":
                "the pad: size, contacts, charging safety, supply, groove and parking motion (how the camera finds it is covered)",
        },
        "audit": {"date|script|report|still_open": "date, script and report of the earlier audit, and its open mechanical items"},
        "sensors": {
            "cliff_bow_left|cliff_bow_right|cliff_stern_left|cliff_stern_right|cliff_side_left|cliff_side_right|bumper_left|bumper_right|"
            "imu|battery_monitor|pack_temperature|hatch_switch|wheel_encoders|servo_feedback":
                "the floor, contact, tilt, power and the robot's own joints, read by the spine only",
        },
        "displays": {"speculum_left|speculum_right|speech_glow": "expression lights; they show a colour, never text, a code or a picture"},
        "body_tools": {"look|posture|go|knock|play|stop|task": "move the head, posture, wheels or bill, play a skill's motion clip, stop, or tick the tail; none sees, hears, keeps, sends or shows content (limits by bodyd and the spine; go_to, which finds the pad by camera and the last voice, is covered)"},
        "controls_and_ports": {
            "Speaker grille|Stop button|Power switch|Battery hatch|Chest depth-sensor window|Cooling intake slots (2)|Cooling exhaust|"
            "Belly charging contacts (2)|Keel connector|Back touch zone": "openings and switches for sound out, stop, power, battery, depth window, cooling, charging, the keel and the back touch",
        },
        "expression": {
            "Idle, awake|Thinking (under 3 s)|Working (background task)|Joy|Doubt|Refusal or limit reached|Knock (needs you)|"
            "Task finished|Low battery|Offline|Held or fault": "eyes, posture, sound and light of states that show no listening, looking, speaking, asking or privacy (those seven states are covered)",
        },
        "parts": {
            "head_shell|bill|head_frame_speaker_chamber|speaker_driver|servo_H3_head_roll|head_wiring_fasteners|neck_lower_link|"
            "servo_N2_neck_elbow|neck_upper_link|servo_H1_head_yaw|servo_H2_head_pitch|neck_sleeve|neck_trunk_cable|torso_shell|torso_frame|"
            "keel_plate_core|keel_connector_core|compute_pi5|power_board|spine_controller_imu|servo_N1_neck_base|servo_T1_tail|tail|"
            "fan_and_duct|depth_sensor|touch_and_speculum_lights|stop_button_power_usbc|torso_wiring|torso_fasteners|glide_tub|fender_left|"
            "fender_right|bow_skirt_bumper|keel_plate_glide|servo_HL_hip_left|servo_HR_hip_right|swing_arm_left|swing_arm_right|"
            "hub_motor_left|hub_motor_right|tail_wheel|stern_skeg|battery_L|battery_bay_and_hatch|boost_18v_and_motor_switch|glide_board|"
            "cliff_sensors_x4|bumper_switches_x2|belly_contact_board|front_pad_left|front_pad_right|glide_wiring|glide_fasteners":
                "shells, frames, motors, power, wiring and motion sensors: size, material, mass and position",
        },
        "joints": {
            "N1_neck_base_pitch|N2_neck_elbow_pitch|H1_head_yaw|H2_head_pitch|H3_head_roll|T1_tail_wag|HL_hip_left|HR_hip_right|"
            "DL_wheel_left|DR_wheel_right|TW_tail_wheel": "motor joints and wheels: ranges, speeds and torques",
        },
        "colours": {"Limestone|Saffron|Oat|Basalt|Soot|Gloss black|Amber|Teal|Ink": "body, trim, eye-dome and default light colours (the remote-session violet and the microphones-off amber are covered)"},
        "open_decisions": {
            "0|1|2|3|4|7|8|9|10|11|12|13|15|16|17|18|19|20|21|22|24|25|33|34|35|36|37":
                "founder decisions on the film, name, price, battery, mass, markets, navigation, head, keel, neck, identity memory, reserve, counsel, driving limits, sensors, speaker, desk edge, stop button and knock (decision 8's 'retention' is customer retention)",
        },
        "risks": {"0|1|3|4|5|6|7|9|11|12|13|14|15|18": "risk records on legs, motors, head mass, cable flex, falls, docking, the Pi, latency, price, mass, batteries, wheels and design rights (3, 4 and 6 move the microphones or the camera to the chest as a fallback: a place, not a permission; risk 3, whose fallback says when it listens, is covered)"},
        "decision_log": {"0|1|2|3|4|5|7|8|9|10|11|12|13|14|17|18|19|20|21": "past choices on the base, name, motors, wheels, battery, head acoustics, sensors, pad, grips, keel, legs, gaze claim, power, price, material and publicity"},
        "judges_findings_resolved": {"0|1|2|3|5|6|7|8|9|10|11|12|13|14|16|17|18|19|20": "resolved judges' findings on drive, wheels, sensors, speaker, neck, cable, battery, mass, rails, cooling, margins, geometry, power, legs, material, freight, gaze, reserve and names"},
        "audit.corrections": {"0|1|2|3|4|5|6|7|8|9|10|11|12|13|14|16|17": "corrections of mechanical, mass, power, cost and force figures"},
    }
    _LISTKEY = {"sensors": "name", "displays": "name", "body_tools": "name", "controls_and_ports": "item", "expression": "state",
                "electronics.connectors": "connector", "parts": "name", "joints": "name", "colours": "name",
                "open_decisions": None, "risks": None, "decision_log": None, "judges_findings_resolved": None, "audit.corrections": None}

    def _privacy_select(sel):
        """The nodes a selector names: dotted keys, key[field=value] for the one list entry whose field equals value, and key[N]
        for entry N of a list (counting from 0)."""
        found = [("", S)]
        for seg in re.findall(r"[^.\[]+(?:\[[^\]]*\])?", sel):
            m = re.match(r"([^\[]+)(?:\[(?:([^=\]]+)=([^\]]*)|(\d+))\])?$", seg)
            key, fld, val, idx = m.groups()
            nxt = []
            for p, n in found:
                n = n.get(key) if isinstance(n, dict) else None
                if n is None:
                    continue
                if fld is None and idx is None:
                    nxt.append(((p + "." if p else "") + key, n))
                elif idx is not None:
                    if isinstance(n, list) and int(idx) < len(n):
                        nxt.append(((p + "." if p else "") + "%s[%s]" % (key, idx), n[int(idx)]))
                elif isinstance(n, list):
                    hit = [e for e in n if isinstance(e, dict) and e.get(fld) == val]
                    if len(hit) == 1:
                        nxt.append(((p + "." if p else "") + "%s[%s=%s]" % (key, fld, val), hit[0]))
            found = nxt
        return found


    def _privacy_leaves(path, node):
        if isinstance(node, dict):
            for k, v in node.items():
                yield from _privacy_leaves(path + "." + k, v)
        elif isinstance(node, list):
            for i, v in enumerate(node):
                yield from _privacy_leaves("%s[%d]" % (path, i), v)
        else:
            yield path, node

    def _same(a, b):
        return type(a) is type(b) and a == b

    _seen = {}
    _part_rows = []
    for _sel in PRIVACY_PARTS:
        _hit = _privacy_select(_sel)
        if len(_hit) != 1:
            R.ok("privacy guard: covered part %s is present (exactly one)" % _sel, False, "found %d" % len(_hit))
            continue
        _lv = list(_privacy_leaves(*_hit[0]))
        _part_rows.append((_sel, _lv))
        for _p, _v in _lv:
            _seen[_p] = _v
    _ntext = sum(1 for v in _seen.values() if isinstance(v, str))
    def _named(p):
        """A field path as the FAIL line prints it; an open decision also by the number the founder page uses."""
        m = re.match(r"open_decisions\[(\d+)\]", p)
        return p + (" (decision %d)" % (int(m.group(1)) + 1) if m else "")
    for _sel, _lv in _part_rows:
        _bad = []
        for _p, _v in _lv:
            if _p in APPROVED_PRIVACY_TEXT:
                continue          # checked word for word above, with the figures of decision 29 and the spec
            if _p not in APPROVED_PRIVACY_VALUES:
                _bad.append("new field %s = %r is not approved" % (_named(_p), _v if not isinstance(_v, str) else _v[:120]))
            elif not _same(_v, APPROVED_PRIVACY_VALUES[_p]):
                _a = APPROVED_PRIVACY_VALUES[_p]
                if isinstance(_v, str) and isinstance(_a, str):
                    _ex = [x for x in _sentences(_v) if x not in _sentences(_a)]
                    _gn = [x for x in _sentences(_a) if x not in _sentences(_v)]
                    _bad.append("%s differs from its approved text:%s%s" % (_named(_p), (" added or changed: %s" % "; ".join("'%s'" % x[:120] for x in _ex)) if _ex else "",
                                                                          (" missing: %s" % "; ".join("'%s'" % x[:120] for x in _gn)) if _gn else ""))
                else:
                    _bad.append("%s is %r, approved %r" % (_named(_p), _v, _a))
        _gone = [p for p in APPROVED_PRIVACY_VALUES if (p == _sel or p.startswith(_sel + ".") or p.startswith(_sel + "[")) and p not in _seen]
        _bad += ["approved field %s is missing" % p for p in _gone]
        _nt = sum(1 for _p, _v in _lv if isinstance(_v, str))
        R.ok("privacy guard: every value under %s equals its approved value (%d texts, %d other values; no field added, changed or removed)"
             % (_sel, _nt, len(_lv) - _nt), not _bad, "as approved" if not _bad else "not approved: " + " | ".join(_bad))
    _orphan = [p for p in list(APPROVED_PRIVACY_VALUES) + list(APPROVED_PRIVACY_TEXT) if p not in _seen and not any(
        p == s or p.startswith(s + ".") or p.startswith(s + "[") for s in PRIVACY_PARTS)]
    R.ok("privacy guard: every approved value lies under a covered part", not _orphan, ", ".join(_orphan) or "all")
    _uncl = []
    _nc = {k: set(n for names in v for n in names.split("|")) for k, v in PRIVACY_NOT_COVERED.items()}
    _cov_roots = set()
    _scopes = {"top": S}
    for _sel in PRIVACY_PARTS:
        _segs = re.findall(r"[^.\[]+(?:\[[^\]]*\])?", _sel)
        for _i in range(len(_segs)):
            _cov_roots.add(".".join(_segs[:_i + 1]))
            _cov_roots.add(".".join(_segs[:_i] + [_segs[_i].split("[")[0]]))
        # each dict that holds a covered part (not the part itself) is a scope whose every key must be classified
        for _i in range(len(_segs) - 1):
            if "[" in _segs[_i]:
                break
            _n = S
            for _k in _segs[:_i + 1]:
                _n = _n.get(_k) if isinstance(_n, dict) else None
            if isinstance(_n, dict):
                _scopes[".".join(_segs[:_i + 1])] = _n
    for _scope, _node in _scopes.items():
        _pre = "" if _scope == "top" else _scope + "."
        for _k in _node:
            if (_pre + _k) not in _cov_roots and _k not in _nc.get(_scope, ()):
                _uncl.append(_pre + _k)
    _listed = {}
    for _lk, _fld in _LISTKEY.items():
        _node = S
        for _k in _lk.split("."):
            _node = _node.get(_k, []) if isinstance(_node, dict) else []
        _listed[_lk] = set()
        for _i, _e in enumerate(_node if isinstance(_node, list) else []):
            _nm = str(_i) if _fld is None else (_e.get(_fld) if isinstance(_e, dict) else None)
            _listed[_lk].add(_nm)
            _root = "%s[%s]" % (_lk, _nm) if _fld is None else "%s[%s=%s]" % (_lk, _fld, _nm)
            if _root not in _cov_roots and _nm not in _nc.get(_lk, ()):
                _uncl.append(_root)
    R.ok("privacy guard: every part of the spec is classified, covered or named in PRIVACY_NOT_COVERED (a new part is never let through unseen)",
         not _uncl, ("not classified: " + ", ".join(_uncl)) if _uncl else "%d parts covered, %d text values and %d other values" % (
             len(PRIVACY_PARTS), _ntext, len(_seen) - _ntext))
    # close5-body lane: a name in PRIVACY_NOT_COVERED must still be in the spec, and every scope it names must be one the guard
    # walks, so an exclusion cannot outlive its part and later let a new part of the same name through unread
    _stale = []
    for _scope, _names in _nc.items():
        if _scope in _LISTKEY:
            _stale += ["%s[%s]" % (_scope, n) for n in sorted(_names - _listed.get(_scope, set()))]
        elif _scope in _scopes:
            _stale += [("" if _scope == "top" else _scope + ".") + n for n in sorted(_names - set(_scopes[_scope]))]
        else:
            _stale.append("scope %s is not walked" % _scope)
    R.ok("privacy guard: every exclusion in PRIVACY_NOT_COVERED names a part that is in the spec (%d exclusions, each with its reason)"
         % sum(len(v) for v in _nc.values()), not _stale, ("not in the spec: " + ", ".join(_stale)) if _stale else "all present")
    # close5-fix-body lane (body re-check B205): open_decisions[26] was both covered and excluded, so the exclusion count was one
    # too high and an exclusion could hide that a covered part was meant to leave the guard. A name may now be in one list only.
    _both = []
    for _scope, _names in _nc.items():
        for _nm in sorted(_names):
            _x = _nm if _scope == "top" else ("%s[%s]" % (_scope, _nm) if _LISTKEY.get(_scope, "") is None else
                                              "%s[%s=%s]" % (_scope, _LISTKEY[_scope], _nm) if _scope in _LISTKEY else _scope + "." + _nm)
            if _x in _cov_roots or any(_x.startswith(p + ".") or _x.startswith(p + "[") for p in PRIVACY_PARTS):
                _both.append(_x)
    R.ok("privacy guard: no exclusion in PRIVACY_NOT_COVERED is also a covered part (each part is in one list only)",
         not _both, ("excluded and covered: " + ", ".join(_both)) if _both else "%d exclusions, %d covered parts, none in both" % (
             sum(len(v) for v in _nc.values()), len(PRIVACY_PARTS)))
    # Close5-body lane (body re-check B103): a window written as text ("20") stopped the script with a TypeError; both figures
    # must now be numbers, and a text or missing figure is a FAIL that names the field
    _aw = _PD.get("confirmation", {}).get("answer_window_s")
    _cv = _PD.get("confirmation_valid_s")
    _isnum = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    R.ok("confirmation: the answer window is at most the security lane's 20 s and shorter than the validity",
         _isnum(_aw) and _isnum(_cv) and _aw <= 20 and _aw <= _cv,
         "%s s window, %s s validity%s" % (_aw, _cv, "" if _isnum(_aw) and _isnum(_cv) else
                                           " (brain.policy_defaults.confirmation.answer_window_s %r and confirmation_valid_s %r must be numbers)" % (_aw, _cv)))
    _SLw = _SL["wheels"]
    if "stop_kinds" in _SLw and "MOTOR_ENABLE" in _SL.get("stop_button", ""):
        # Final-fix lane (final audit F5): the button removes wheel power, so no rule may promise a 2.0 m/s2 brake from it
        _em = _SLw["stop_kinds"].split("Planned stop")[0]
        R.ok("stop button: no rule promises a braked stop from it (it opens MOTOR_ENABLE; the wheels coast) and stop_button says what the wheels do",
             "the stop button" not in _em.split("Power cut")[0] and "stop button," not in _SLw["brake_rule"] and "coast" in _SL["stop_button"],
             "stop_kinds emergency list, brake_rule causes, stop_button text")
    _badod = [i + 13 for i, d in enumerate(_OD[12:]) if not re.search(r"\[Decide (by|before) [^\]]*Owner: [^\]]+\]\s*$", d)]
    R.ok("open decisions 13 onwards each end with [Decide by ... Owner: ...]", not _badod, "%d entries; bad: %s" % (len(_OD), _badod or "none"))

# ==========================================================================
# SUMMARY
# ==========================================================================
R.h("SUMMARY")
R.p("  checks passed %d, warnings %d, failures %d" % (R.count["PASS"], R.count["WARN"], R.count["FAIL"]))
R.p("")
R.p("  Key numbers (recomputed)")
R.p("    default robot: roll-up %.0f g, design %d g, cap %d g" % (roll_g, MR["design_mass"], MR["hard_cap"]))
R.p("    leg kit with the duck: roll-up %.0f g, design %d g, cap %d g" % (wroll, WM["design_mass_with_duck"], WM["hard_cap_with_duck"]))
allw = [(us / pk, jn, posture) for jn, posture, st_, pk, us, rated, cont, note in TROWS if pk > 0 and not re.search(r"\bcap\b", posture)]
worst_all = min(allw)
R.p("    worst peak-torque safety factor at design mass: %.2f at %s (%s)" % worst_all)
glide_w = min((v for v in allw if not v[1].startswith("W:")))
R.p("    worst on the default robot: %.2f at %s (%s)" % glide_w)
R.p("    power %.1f / %.1f / %.1f W idle / conversing / moving; runtime %.1f / %.1f / %.1f h; mixed %.1f h"
    % (PWR["budget_W"]["idle"], PWR["budget_W"]["conversing"], PWR["budget_W"]["moving"], usable / PWR["budget_W"]["idle"], usable / PWR["budget_W"]["conversing"],
       travel_wh / PWR["budget_W"]["moving"], travel_wh / PWR["budget_W"]["mixed_60_30_10"]))
R.p("    tip-over: %.1f deg sitting, %.1f deg standing, %.1f deg tall; Wade double support %.1f deg" % (tips["sitting"][0], tips["standing"][0], tips["tall"][0], wade_tip[0]))
R.p("    prototype parts USD %.2f (budget %d); Wade kit USD %.2f; production materials USD %d; retail USD %d (%.2f x)"
    % (total, PR["prototype_first_unit_budget_usd"], sum(b["line_usd"] for b in wb), mat, PR["retail_usd"], PR["retail_usd"] / mat))
if R.problems:
    R.p("")
    R.p("  Open items")
    for status, label, detail in R.problems:
        R.p("    [%s] %s%s" % (status, label, (": " + detail) if detail else ""))
R.p("")
R.p("  RESULT: %s" % ("PASS (no failures; %d warnings listed above)" % R.count["WARN"] if R.count["FAIL"] == 0 else "FAIL (%d failures)" % R.count["FAIL"]))

out = "\n".join(["Risha master specification: budgets report", "spec.json version %s, dated %s" % (S.get("schema_version"), S.get("date")),
                 "Every figure below is recomputed from the parts list, joint table and component data."] + R.lines) + "\n"
sys.stdout.write(out)
if "--save" in sys.argv:
    with open(os.path.join(HERE, "budgets-report.txt"), "w", encoding="utf-8") as fh:
        fh.write(out)
sys.exit(0 if R.count["FAIL"] == 0 else 1)
