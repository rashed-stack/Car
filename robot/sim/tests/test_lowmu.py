"""Tests for the low-friction experiments (adopted from the revision B audit), the held-slope threshold and the
spin-at-edge result.

Short simulation runs check the physics directly; the results/*.json checks make sure the full experiments, run by
run_all.sh before pytest, still meet the revision B rules in design/spec.json.  A rule the model is known not to meet is
marked xfail(strict=True) with its proposal id (known_conflicts.py): the test fails again if the problem goes away
without the list being updated.
Run: pytest -q tests
"""
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import exp_glide as E  # noqa: E402

SL = E.SL
SLOPE = SL["slope"]
CLIFF = SL["cliff"]


def _res(name):
    p = HERE / "results" / (name + ".json")
    assert p.exists(), "%s missing: run exp_glide.py %s first (run_all.sh does)" % (p.name, name)
    return json.loads(p.read_text())


def test_held_slope_threshold_at_friction_03_physics():
    """Held 15 s on a side slope in the tall pose at friction 0.3: the robot must hold below the stop-and-sit rule and
    the threshold must lie between the rule and the spec figure + 1 deg (a direct physics check, independent of results/)."""
    rule = SLOPE["stop_and_sit_deg"]
    assert not E.slope_hold_run("tall", "side", 0.3, rule)["failed"], "slides at the stop-and-sit slope"
    assert E.slope_hold_run("tall", "side", 0.3, SLOPE["first_failure_by_friction_deg"]["0.3"] + 1.0)["failed"]


def test_held_slope_first_failure_matches_spec():
    """first_failure covers the poses the spec lets the robot hold on a slope (slope_mode.poses_allowed; all poses when the
    spec does not name them).  Revision B and the first revision C candidate failed this (D3 / P13: tall slid first)."""
    first = _res("lowmu_tilt")["first_failure"]
    for k, spec in SLOPE["first_failure_by_friction_deg"].items():
        assert first[k]["deg"] >= spec - 0.25, (k, first[k]["deg"], spec)


def test_held_slope_rule_below_first_failure():
    first = _res("lowmu_tilt")["first_failure"]
    assert all(v["deg"] > SLOPE["stop_and_sit_deg"] for v in first.values())
    assert first["0.3"]["deg"] < first["0.5"]["deg"], "lower friction must fail at a lower slope"


@pytest.mark.xfail(strict=True, reason="known conflict F1/D9 / proposal P12: closest approach reversing is under 10 mm "
                                      "(revision C refuses this reverse: retrace only; the physics is unchanged)")
def test_reverse_edge_stop_at_low_friction_holds_the_rule():
    r = E.cliff_run(SL["wheels"]["reverse_m_s"], "stand", 0, True, mass="cap", mu=0.3, phase_ms=6.7)
    assert not r["fell"]
    assert r["min_over_run_mm"] >= CLIFF["min_axle_to_edge_mm_reversing"]


def test_lowmu_cliff_never_falls():
    res = _res("lowmu_cliff")
    assert not any(r["any_fell"] for r in res["rows"].values())
    assert all(min(r["all_margins_mm"]) > 0 for r in res["rows"].values())


def test_spin_edge_at_yaw_cap_meets_reversing_rule():
    res = _res("spin_edge")
    cap = "%g" % SL["wheels"]["yaw_rate_deg_s"]
    c = res["cases"][cap]
    assert not c["any_fell"] and c["all_triggered"]
    assert c["worst"]["min_contact_to_edge_mm"] >= CLIFF["min_axle_to_edge_mm_reversing"]


def test_refused_slope_pose_holds_to_the_stop_and_sit_slope():
    """Revision C (reconcile lane): a pose refused on slopes (TALL) is held only while the robot lowers out of it; it must
    hold every slope up to the stop-and-sit slope at every friction tried."""
    r = _res("lowmu_tilt")
    allowed = r.get("poses_allowed_on_slopes")
    if not allowed:
        pytest.skip("the spec names no poses_allowed for slopes")
    held = [h for h in r["held"] if h["pose"] not in allowed]
    assert held, "no held-slope runs for the refused pose"
    assert min(h["held_deg"] for h in held) >= SLOPE["stop_and_sit_deg"]
