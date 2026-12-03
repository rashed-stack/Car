"""Tests for gen_mjcf.py: the generated models match spec.json.  Run: pytest -q tests"""
import math
import sys
from pathlib import Path

import mujoco
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_mjcf as G  # noqa: E402

SPEC = G.load_spec()
RAD = math.pi / 180


@pytest.fixture(scope="module")
def glide():
    xml, b = G.build(SPEC, "glide")
    return mujoco.MjModel.from_xml_string(xml), b


@pytest.fixture(scope="module")
def wade():
    xml, b = G.build(SPEC, "wade")
    return mujoco.MjModel.from_xml_string(xml), b


def J(name):
    return next(j for j in SPEC["joints"] if j["name"] == name)


def test_glide_mass_equals_spec(glide):
    m, b = glide
    assert abs(m.body_mass.sum() * 1000 - SPEC["mass_rollup_g"]["design_mass"]) < 0.05
    xml, b2 = G.build(SPEC, "glide", mass="rollup", with_keyframes=False)
    m2 = mujoco.MjModel.from_xml_string(xml)
    assert abs(m2.body_mass.sum() * 1000 - SPEC["mass_rollup_g"]["rollup"]) < 0.05
    # parts table sum equals the spec roll-up
    parts = [p for p in SPEC["parts"] if p["assembly"] in ("core", "glide")]
    assert abs(sum(p["mass_g"] for p in parts) - SPEC["mass_rollup_g"]["rollup"]) < 0.51


def test_glide_com_matches_spec(glide):
    m, b = glide
    d = mujoco.MjData(m)
    mujoco.mj_resetDataKeyframe(m, d, 0)
    mujoco.mj_forward(m, d)
    com = d.subtree_com[1] * 1000
    assert np.allclose(com, SPEC["centre_of_mass_mm"]["sitting"], atol=0.6)


def test_wade_mass_equals_spec(wade):
    m, b = wade
    assert abs(m.body_mass.sum() * 1000 - SPEC["undercarriages"]["wade"]["mass_g"]["design_mass_with_duck"]) < 0.05


def test_joint_counts(glide, wade):
    mg, _ = glide
    mw, _ = wade
    hinge = lambda m: sum(1 for i in range(m.njnt) if m.jnt_type[i] == mujoco.mjtJoint.mjJNT_HINGE)
    # glide: 6 core servos + 2 hips + 2 wheels; tail wheel is a ball; crest has no degree of freedom
    assert hinge(mg) == 10 and mg.nu == 10
    # wade: 6 core servos + 10 leg joints
    assert hinge(mw) == 16 and mw.nu == 16
    assert len(SPEC["undercarriages"]["wade"]["joints"]) == 10


@pytest.mark.parametrize("short", ["N1", "N2", "H1", "H2", "H3", "T1", "HL", "HR"])
def test_glide_ranges_and_limits(glide, short):
    m, b = glide
    j = next(x for x in SPEC["joints"] if x["name"].startswith(short + "_"))
    jid = m.joint(j["name"]).id
    lo, hi = sorted(j["range_deg"])
    assert np.allclose(m.jnt_range[jid], [lo * RAD, hi * RAD], atol=1e-5)
    a = m.actuator(short)
    # setpoint clamp = range less 2 degrees (safety_limits.joint_range)
    assert np.allclose(a.actrange, [(lo + 2) * RAD, (hi - 2) * RAD], atol=1e-5)
    # speed cap
    caps = SPEC["safety_limits"]["joint_speed_deg_s"]
    cap = caps["hips"] if short in ("HL", "HR") else caps[short]
    assert math.isclose(a.ctrlrange[1], cap * RAD, rel_tol=1e-5)
    # force limit = stall x torque cap
    act = {x["model"]: x for x in SPEC["actuators"]}
    if short in ("N1", "N2", "HL", "HR"):
        expect = act["Feetech STS3215 12 V"]["stall_torque_Nm"] * j["torque_cap_fraction"]
    else:   # XL330 at the 0.6 A current cap
        expect = act["Dynamixel XL330-M288-T"]["stall_torque_Nm"] * j["current_cap_A"] / G.ASSUMED["xl_stall_current_A"]
    assert math.isclose(a.forcerange[1], expect, rel_tol=1e-5)


def test_hub_motors(glide):
    m, b = glide
    hub = next(a for a in SPEC["actuators"] if "hub motor" in a["model"])
    for k in ("DL", "DR"):
        a = m.actuator(k)
        assert math.isclose(a.forcerange[1], hub["stall_torque_Nm"], rel_tol=1e-6)
        assert math.isclose(a.ctrlrange[1], hub["no_load_rpm"] * 2 * math.pi / 60, rel_tol=1e-6)


def test_wade_leg_limits(wade):
    m, b = wade
    W = SPEC["undercarriages"]["wade"]
    cap = W["limits"]["leg_torque_cap_fraction"]
    act = {x["model"]: x for x in SPEC["actuators"] + W["actuators"]}
    for j in W["joints"]:
        a = m.actuator(j["name"])
        assert math.isclose(a.forcerange[1], act[j["actuator"]]["stall_torque_Nm"] * cap, rel_tol=1e-5), j["name"]
        lo, hi = sorted(j["range_deg"])
        rng = m.jnt_range[m.joint(j["name"]).id] / RAD
        # the right leg's yaw and roll ranges are mirrored (SPEC_ISSUES.md); widths must match
        assert math.isclose(rng[1] - rng[0], hi - lo, abs_tol=1e-4), j["name"]


def test_glide_settles_sitting(glide):
    m, b = glide
    xml, _ = G.build(SPEC, "glide")
    res = G.check_model(xml, b, verbose=False)
    assert res["settle_max_penetration_mm"] < 1.0
    assert set(res["contacts_at_rest"]) >= {"pad_left", "pad_right", "tail_roller"}
