"""Tests for the low-friction experiments (adopted from the revision B audit) and the spin-at-edge result.

Short simulation runs check the physics directly; the results/*.json checks make sure the full experiments,
run by run_all.sh before pytest, still meet the revision B rules in design/spec.json.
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


def first_failure(r):
    vals = [v for v in (r["lift_off_deg"], r["yaw_slip_deg"]) if v is not None]
    assert vals, "no failure found on the tilt table"
    return min(vals)


@pytest.fixture(scope="module")
def tall_side():
    return {mu: E.tilt_run("tall", "side", "centre", mu=mu) for mu in (0.3, 0.5)}


def test_slope_first_failure_at_low_friction_matches_spec(tall_side):
    f03 = first_failure(tall_side[0.3])
    f05 = first_failure(tall_side[0.5])
    assert abs(f03 - SLOPE["first_failure_by_friction_deg"]["0.3"]) <= 1.0
    assert abs(f05 - SLOPE["first_failure_by_friction_deg"]["0.5"]) <= 1.0
    assert f03 < f05, "lower friction must fail at a lower slope"
    assert f03 > SLOPE["stop_and_sit_deg"], "the stop-and-sit rule must stay below the first failure at friction 0.3"


def test_reverse_edge_stop_at_low_friction_holds_the_rule():
    r = E.cliff_run(SL["wheels"]["reverse_m_s"], "stand", 0, True, mass="cap", mu=0.3)
    assert not r["fell"]
    assert r["min_axle_to_edge_mm"] >= CLIFF["min_axle_to_edge_mm_reversing"]


def _claims(name):
    p = HERE / "results" / (name + ".json")
    assert p.exists(), "%s missing: run exp_glide.py %s first (run_all.sh does)" % (p.name, name)
    return json.loads(p.read_text())


@pytest.mark.parametrize("name", ["lowmu_cliff", "lowmu_tilt", "spin_edge"])
def test_result_claims_agree(name):
    res = _claims(name)
    rows = [c for c in res["claims"] if c["verdict"] != "not comparable"]
    assert rows
    bad = [c["claim"] for c in rows if c["verdict"] != "agrees"]
    assert not bad, bad


def test_lowmu_cliff_never_falls():
    res = _claims("lowmu_cliff")
    assert not any(r["any_fell"] for r in res["rows"].values())
    assert all(min(r["all_margins_mm"]) > 0 for r in res["rows"].values())


def test_spin_edge_at_yaw_cap_meets_reversing_rule():
    res = _claims("spin_edge")
    cap = "%g" % SL["wheels"]["yaw_rate_deg_s"]
    c = res["cases"][cap]
    assert not c["any_fell"] and c["all_triggered"]
    assert c["worst"]["min_contact_to_edge_mm"] >= CLIFF["min_axle_to_edge_mm_reversing"]
