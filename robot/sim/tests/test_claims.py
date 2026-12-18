"""Tests for the safety claims, the desk-edge and knock physics, and the report.

- Every safety row in results/*.json that disagrees with the spec must be listed in known_conflicts.py with a proposal;
  every listed entry must still disagree (no stale entries).
- SIM_REPORT.md must be exactly what report_text.render() makes from the current results (no hand-typed figures).
- Direct physics checks of the edge stop and the knock, with xfail(strict=True) where the model is known not to meet a
  rule (the test fails again if that changes without the list being updated).
Run: pytest -q tests (after run_all.sh has written results/).
"""
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import exp_glide as E  # noqa: E402
import make_report as MR  # noqa: E402
from known_conflicts import KNOWN_CONFLICTS  # noqa: E402

SL = E.SL
CLIFF = SL["cliff"]
KN = SL["knock"]
A = E.S.G.ASSUMED


@pytest.fixture(scope="module")
def claims():
    R = MR.load_results()
    c, missing = MR.collect_claims(R)
    assert not missing, "results missing: %s" % missing
    return R, c


def test_safety_rows_exist(claims):
    R, c = claims
    names = {x["source"] for x in c if x.get("safety")}
    for need in ("cliff", "edge_sweep", "edge_turn", "edge_cone", "edge_slope", "spin_edge", "lowmu_cliff", "lowmu_tilt", "knock", "brake", "sit_stand") + (
            ("revc_claims",) if E.RETRACE_ONLY else ()):
        assert need in names, "no safety row from %s" % need


def test_every_safety_disagreement_is_listed(claims):
    R, c = claims
    matched, unlisted, stale = MR.check_conflicts(c)
    assert not unlisted, [x["claim"] for x in unlisted]


def test_known_conflicts_are_not_stale(claims):
    R, c = claims
    matched, unlisted, stale = MR.check_conflicts(c)
    assert not stale, [k["match"] for k in stale]


def test_report_is_generated_from_results(claims):
    R, c = claims
    import report_text
    counts = {v: sum(1 for x in c if x["verdict"] == v) for v in MR.VERDICTS}
    matched, unlisted, stale = MR.check_conflicts(c)
    fresh = report_text.render(R, c, counts, MR.table_md(c, []), matched, unlisted, stale)
    assert (HERE / "SIM_REPORT.md").read_text() == fresh, "SIM_REPORT.md is out of date: run make_report.py"
    assert "%d claims were compared: %d agree" % (sum(counts.values()), counts["agrees"]) in fresh


def test_cliff_claims_cover_every_pose_and_angle(claims):
    R, c = claims
    for pose in ("stand", "tall"):
        assert any("reversing at the reverse cap, %s pose" % pose in x["claim"] for x in c)
    sw = R["edge_sweep"]
    assert not sw["quick"], "edge_sweep results are from the quick mode: run run_all.sh"
    a = sw["angles_deg"]
    assert min(a) == 0 and max(a) >= 87.5
    assert max(y - x for x, y in zip(a[:-1], a[1:])) <= 2.5 + 1e-9
    assert max(y - x for x, y in zip(a[:-1], a[1:]) if x >= 60) <= 1.25 + 1e-9, "finer steps in the glancing region"
    assert set(sw["poses"]) == {"stand", "tall"}     # sitting, the robot does not travel
    assert min(sw["floor_friction"]) <= 0.3 and max(sw["floor_friction"]) >= 0.8
    assert set(sw["edge_to_brake_ms"]) >= {45, 60}
    assert set(sw["masses"]) == {"design", "cap"}
    for k in ("forward_stand", "forward_tall", "depth_fault_stand", "depth_fault_tall", "reverse_stand", "reverse_tall"):
        assert k in sw["sweeps"] and len(sw["sweeps"][k]["points"]) == len(a)
    et = R["edge_turn"]
    assert not et["quick"] and set(et["spin"]) == {"stand", "tall"}
    assert {(s["case"], s["pose"], s["turning"]) for s in et["arcs"].values()} == {(c, p, t) for c in ("forward", "reverse") for p in ("stand", "tall")
                                                                                  for t in ("left", "right")}
    assert min(E.SPIN_APPROACH) == 0 and max(E.SPIN_APPROACH) >= 87.5      # every angle is tried; the geometry rules some out
    for s in et["spin"].values():
        ap = [q["approach_deg"] for q in s["points"]]
        assert len(ap) >= 10, "too few valid turn-on-the-spot angles"


def test_cone_and_ray_both_reported(claims):
    R, c = claims
    for r in R["edge_cone"]["rows"].values():
        assert {"0", "7.5", "12.5"} <= set(r["by_half_angle"])


def test_edge_sweep_quick_mode_runs(monkeypatch):
    """The sweep code itself, in its quick mode (a few angles, one case per point), without writing results/."""
    monkeypatch.setattr(E, "SWEEP_ANGLES", (0.0, 77.5))
    monkeypatch.setattr(E, "SWEEP_MUS", (0.5,))
    monkeypatch.setattr(E, "SWEEP_MASSES", ("cap",))
    monkeypatch.setattr(E, "SWEEP_PHASES", (6.7,))
    monkeypatch.setattr(E, "SWEEP_DELAYS_MS", (45,))
    monkeypatch.setattr(E, "jdump", lambda *a, **k: None)
    monkeypatch.setattr(E, "save", lambda *a, **k: None)
    res = E.edge_sweep()
    rv = res["sweeps"]["reverse_stand"]
    if E.RETRACE_ONLY:
        # revision C refuses reversing into floor not driven over: the sweep still runs and reports it, as information only
        rows = [c for c in res["claims"] if "reversing at the" in c["claim"] and "45 ms" in c["claim"]]
        assert rows and all(not c["safety"] and c["claim"].startswith("Refused by the spec's motion rules") for c in rows)
    else:
        assert rv["worst"]["angle_deg"] == 77.5 and rv["worst"]["worst_mm"] < CLIFF["min_axle_to_edge_mm_reversing"]
    assert res["sweeps"]["forward_stand"]["points"][0]["by_delay"]["45"]["worst_mm"] >= CLIFF["min_axle_to_edge_mm_worst_case"]


def test_longer_edge_to_brake_time_costs_margin():
    v = SL["wheels"]["speed_m_s"]
    r45 = E.cliff_run(v, "stand", 0.0, False, mass="cap", mu=0.5, phase_ms=6.7, start_mm=E.start_for(v, 0.0), rules=E._delay_rules(45))
    r60 = E.cliff_run(v, "stand", 0.0, False, mass="cap", mu=0.5, phase_ms=6.7, start_mm=E.start_for(v, 0.0), rules=E._delay_rules(60))
    # 15 ms more at 0.20 m/s is 3 mm more travel
    assert 2.0 <= r45["min_over_run_mm"] - r60["min_over_run_mm"] <= 4.0


def test_forward_square_edge_stop_physics():
    r = E.cliff_run(SL["wheels"]["speed_m_s"], "stand", 0.0, False, mass="cap", mu=0.5, phase_ms=6.7, start_mm=E.start_for(0.2, 0.0))
    assert r["triggered"] and not r["fell"]
    assert r["min_over_run_mm"] >= CLIFF["min_axle_to_edge_mm_worst_case"]


@pytest.mark.xfail(strict=True, reason="known conflict F1/D2 / proposal P12: reversing in the tall pose leaves about 5-6 mm")
def test_reverse_tall_square_edge_stop_physics():
    r = E.cliff_run(SL["wheels"]["reverse_m_s"], "tall", 0.0, True, mass="cap", mu=0.5, phase_ms=6.7, start_mm=E.start_for(0.05, 0.0))
    assert r["min_over_run_mm"] >= CLIFF["min_axle_to_edge_mm_reversing"]


_SIDE_CLIFF = any(s["name"].startswith("cliff_side") for s in E.SPEC["sensors"])


@pytest.mark.xfail(not _SIDE_CLIFF, strict=True, reason="known conflict D1 / proposal P11: reversing at a glancing angle, the wheel reaches the edge first "
                                                       "(revision C's side cliff sensors close it in this thin-ray case)")
def test_reverse_glancing_edge_stop_physics():
    r = E.cliff_run(SL["wheels"]["reverse_m_s"], "stand", 77.5, True, mass="cap", mu=0.5, phase_ms=6.7, start_mm=E.start_for(0.05, 77.5))
    assert r["min_over_run_mm"] >= CLIFF["min_axle_to_edge_mm_reversing"]


_REVC_KNOCK = "measured contact" in KN.get("profile", "")


def _tap(**kw):
    a = dict(n1_cap=KN["n1_cap_Nm"], lift_mm=KN["final_approach_mm"], press_deg=KN["press_past_contact_deg"])
    if _REVC_KNOCK:     # revision C profile: N1 capped for the whole descent, press from the measured contact
        a.update(cap_whole_descent=True, press_from_contact=True)
    a.update(kw)
    return E.knock_tap(KN["final_approach_n1_deg_s"], k_tip=A["tip_stiffness_soft_cap_N_m"], zeta=A["tip_dampratio"], **a)


def test_knock_nominal_surface_physics():
    r = _tap()
    assert r["peak_N"] <= KN["impact_force_max_N"]
    assert r["steady_N"] <= KN["held_force_max_N"]


@pytest.mark.xfail(not _REVC_KNOCK, strict=True, reason="known conflict D5 / proposal P15: a surface 10 mm high is hit during the fast move (fixed by the revision C profile)")
def test_knock_surface_10mm_high_physics():
    r = _tap(surface_mm=10.0)
    assert r["peak_N"] <= KN["impact_force_max_N"]


def test_knock_surface_10mm_low_physics():
    """A surface 10 mm lower than estimated (the other side of the spec's tolerance): the tap must stay within the limits."""
    r = _tap(surface_mm=-10.0)
    assert r["peak_N"] <= KN["impact_force_max_N"]
    assert r["steady_N"] <= KN["held_force_max_N"]


def test_knock_proposed_profile_meets_limits_physics():
    r = _tap(surface_mm=10.0, lift_mm=25.0, n1_cap=E.PROPOSED_KNOCK_N1_CAP_NM, cap_whole_descent=True, press_from_contact=True)
    assert r["peak_N"] <= KN["impact_force_max_N"]
    assert r["steady_N"] <= KN["held_force_max_N"]


def test_knock_result_rows(claims):
    R, c = claims
    k = R["knock"]["rows"]
    assert set(k["surface_error"]) >= {"-10", "0", "2.5", "5", "8", "10", "12"}
    assert k["rule"]["peak_N"] <= KN["impact_force_max_N"] and k["rule"]["steady_N"] <= KN["held_force_max_N"]


def test_make_report_fails_on_an_unlisted_safety_conflict(claims, monkeypatch):
    """Drop one listed conflict: the check must report it as unlisted (make_report.py then exits 1)."""
    import known_conflicts
    R, c = claims
    monkeypatch.setattr(known_conflicts, "KNOWN_CONFLICTS", KNOWN_CONFLICTS[1:])
    matched, unlisted, stale = MR.check_conflicts(c)
    assert len(unlisted) == 1 and KNOWN_CONFLICTS[0]["match"] in unlisted[0]["claim"]


def test_every_listed_conflict_names_a_proposal():
    import re
    for k in KNOWN_CONFLICTS:
        assert re.fullmatch(r"(P1[1-8]|C-\d+)(, (P1[1-8]|C-\d+))*", k["proposal"]), k     # C-n: a revision C change (CHANGES.md)
        assert k["plain"] and k["findings"]


def test_safety_rows_have_no_tolerance_band(claims):
    """A safety row with a direction checks a rule: it agrees only on the safe side, with no allowance."""
    R, c = claims
    n = 0
    for x in c:
        if x.get("safety") and x.get("direction") and isinstance(x["sim"], (int, float)):
            n += 1
            assert x["tol"] == 0.0, x["claim"]
            safe = x["sim"] >= x["spec"] if x["direction"] == "sim>=spec" else x["sim"] <= x["spec"]
            assert (x["verdict"] == "agrees") == safe, x["claim"]
    assert n >= 30
