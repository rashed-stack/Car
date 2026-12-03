"""Kinematics of the default robot (duck core on Glide).

Joint origins and axes come from spec.json and are given in the sitting
reference pose, so the transform of a link in another pose is the product,
root to tip, of rotations about those reference-pose axes by (angle - reference
angle).  Angles in degrees.
"""
from __future__ import annotations

import math

import numpy as np

from .core import SPEC, joint, rot_about, RAD

GEOM = SPEC["undercarriages"]["glide"]["geometry_mm"]
HIP_XZ = np.array(GEOM["hip_axis_xz"], float)
ARM = float(GEOM["arm_length"])
RW = GEOM["wheel_diameter"] / 2.0
RT = GEOM["tail_wheel_diameter"] / 2.0
TAIL_AXLE_XZ = np.array(GEOM["tail_wheel_centre_xz"], float)

# hip angle at which the wheel rests on the ground with the body sitting
HIP_SEATED = -math.degrees(math.asin((RW - HIP_XZ[1]) / ARM))

# reference (sitting) joint angles.  N1/N2 neutral S-pose and the crest-up
# detent are stated in the joint table; the rest are zero.
def _neutral(short, default):
    import re as _re
    m = _re.search(r"neutral S-pose is ([-+]?\d+\.?\d*)", joint(short)["zero"])
    return float(m.group(1)) if m else default


REFERENCE = {"N1": _neutral("N1", -15.0), "N2": _neutral("N2", 30.0), "H1": 0.0, "H2": 0.0, "H3": 0.0, "T1": 0.0,
             "C1": float(max(joint("C1")["range_deg"])),
             "HL": HIP_SEATED, "HR": HIP_SEATED, "DL": 0.0, "DR": 0.0, "TW": 0.0}

# sense of each joint about its spec axis.  All follow the right-hand rule
# about the stated axis except H2: the spec gives axis (0, 1, 0) and "positive
# looks up", which is the left-hand sense (see SPEC_ISSUES.md).
SIGN = {k: 1.0 for k in REFERENCE}
# revision B states the H2 axis as (0, -1, 0), so the right-hand rule and "positive looks up" agree
SIGN["H2"] = 1.0 if joint("H2")["axis"][1] < 0 else -1.0

# link tree: link -> (parent link, joint short name or None for a fixed mount)
TREE = {
    "chassis": (None, None),
    "torso": ("chassis", None),
    "neck_lower": ("torso", "N1"),
    "neck_upper": ("neck_lower", "N2"),
    "wrist": ("neck_upper", "H1"),
    "head_cradle": ("wrist", "H2"),
    "head": ("head_cradle", "H3"),
    "crest": ("head", "C1"),
    "tail": ("torso", "T1"),
    "swing_arm_left": ("chassis", "HL"),
    "swing_arm_right": ("chassis", "HR"),
    "hub_motor_left": ("swing_arm_left", "DL"),
    "hub_motor_right": ("swing_arm_right", "DR"),
    "tail_wheel": ("chassis", "TW"),
}


def body_pitch_for_hip(hip_deg: float) -> float:
    """Chest-up body pitch (deg) about the tail-wheel axle at which the drive
    wheels touch the ground for a given hip angle (same construction as
    design/budgets.py)."""
    phi = hip_deg * RAD
    wheel_b = HIP_XZ + ARM * np.array([math.cos(phi), -math.sin(phi)])

    def wheel_z(th):
        d = wheel_b - TAIL_AXLE_XZ
        return TAIL_AXLE_XZ[1] + d[0] * math.sin(th) + d[1] * math.cos(th) - RW

    lo, hi = -10 * RAD, 40 * RAD
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if wheel_z(lo) * wheel_z(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return math.degrees(0.5 * (lo + hi))


def named_pose(name: str) -> dict:
    """Joint angles and body pitch for sit, stand and tall."""
    p = dict(REFERENCE)
    hp = joint("HL")["poses_deg"]
    if name == "sit":
        p["body_pitch"] = 0.0
    elif name in ("stand", "tall"):
        p["HL"] = p["HR"] = float(hp[name])
        p["body_pitch"] = body_pitch_for_hip(p["HL"])
    else:
        raise KeyError(name)
    return p


def link_transforms(pose: dict | None = None) -> dict:
    """4x4 world transform of every link for a pose (dict of joint angles, any
    missing joint at its reference angle; optional 'body_pitch' in degrees)."""
    q = dict(REFERENCE)
    if pose:
        q.update(pose)
    th = float(q.get("body_pitch", 0.0))
    root = rot_about((0, 1, 0), (TAIL_AXLE_XZ[0], 0.0, TAIL_AXLE_XZ[1]), -th)
    T = {}

    def resolve(link):
        if link in T:
            return T[link]
        parent, jn = TREE[link]
        if parent is None:
            T[link] = root
        else:
            Tp = resolve(parent)
            if jn is None:
                T[link] = Tp
            else:
                j = joint(jn)
                T[link] = Tp @ rot_about(j["axis"], j["origin_mm"], SIGN[jn] * (q[jn] - REFERENCE[jn]))
        return T[link]

    for link in TREE:
        resolve(link)
    return T
