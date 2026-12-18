"""Revision C integration work (design/rev-c APPLY.md step 10, "Integration work not written").

Each test fails when its rule is taken out (the mutation table in design/rev-c/apply/integration/REPORT.md):
  - collision_free.json comes from the CAD gap map by a tool, for the spec's revision (Q23);
  - cross_check.py: the second checksum's coverage (Q22), the head pitch at revision C, the brain's expressions
    generated from the persona's (Q19), guest house controls (Q25), the confirmation question (Q26), guest
    memory (Q31);
  - brain_lost.py: standing, arcs and spins at the revision C caps, tall not moving, the 1,400 ms budget (Q21).
No model, no controller.
"""
from __future__ import annotations

import asyncio
import importlib
import json
import os
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
INTEG = os.path.abspath(os.path.join(HERE, ".."))
ROBOT = os.path.abspath(os.path.join(INTEG, ".."))
sys.path.insert(0, INTEG)

LIMITS = json.load(open(os.path.join(ROBOT, "protocol", "limits.json")))
SPEC = json.load(open(os.path.join(ROBOT, "design", "spec.json")))
CF = json.load(open(os.path.join(INTEG, "collision_free.json")))

# ------------------------------------------------------------------ collision_free.json (Q23, APPLY 10 item 1)

mcf = importlib.import_module("tools.make_collision_free")


def _map(gap_of_h2, h2s=range(-30, 36), rev=None):
    rows = [{"H1": h1, "H2": float(h2), "H3": h3, "gap_mm": gap_of_h2(h2) + (0.05 if h1 else 0.0),
             "pair": "H2 servo / H3 servo"} for h1 in (0.0, 90.0) for h3 in (-18.0, 0.0) for h2 in h2s]
    d = {"rows": rows}
    if rev is not None:
        d["spec_revision"] = rev
    return d


def test_collision_free_json_is_for_the_spec_revision_and_its_band():
    assert str(SPEC["revision"]).startswith(CF["applies_while_spec_revision_starts_with"])
    assert CF["applies_while_spec_revision_starts_with"] == "C"
    assert (CF["H2_min_cdeg"], CF["H2_max_cdeg"]) == (-2800, 2900)        # APPLY step 10: H2 -2800..2900


def test_collision_free_band_follows_its_own_gap_table_and_the_spec_rule():
    """The band in the file is what the tool's rule gives from the worst gap per degree the file records (the CAD
    gap map), the spec's minimum gap and the joint's soft range: no number was typed into the file."""
    f = mcf.spec_figures(SPEC)
    assert f["min_gap_mm"] == CF["rule"]["min_gap_mm"]
    worst = {float(k): v for k, v in CF["worst_gap_mm_by_H2_deg"].items()}

    def ok(h):
        return h in worst and worst[h] >= f["min_gap_mm"] and f["soft_min_deg"] <= h <= f["soft_max_deg"]
    hi = 0.0
    while ok(hi + 1):
        hi += 1
    lo = 0.0
    while ok(lo - 1):
        lo -= 1
    assert (CF["H2_min_cdeg"], CF["H2_max_cdeg"]) == (int(lo * 100), int(hi * 100))
    # the spec's own record of the gap map agrees with the file (the same CAD, the same tool)
    rec = SPEC["safety_limits"]["neck_head_keepout"]["head_clearance"]["gap_mm_by_H2_deg"]
    for k, v in rec.items():
        if float(k) in worst:
            assert abs(worst[float(k)] - v) <= 0.01, (k, worst[float(k)], v)


def test_collision_free_json_is_the_tool_output_of_the_stored_revision_c_gap_map():
    """integration/gapmap.json is the gap map tools/gapmap.py wrote from the revision C CAD; the stored
    collision_free.json must be byte for byte what make_collision_free.py writes from it (no hand edit)."""
    gm = os.path.join(INTEG, "gapmap.json")
    g = json.load(open(gm))
    assert g["spec_revision"] == str(SPEC["revision"])
    assert CF["source"]["gapmap_sha256"] == __import__("hashlib").sha256(open(gm, "rb").read()).hexdigest()
    assert mcf.main([gm, "--check"]) == 0


def test_make_collision_free_stops_at_the_first_degree_under_the_minimum_gap():
    raw = json.dumps(_map(lambda h2: 4.0 - 0.165 * abs(h2), rev="C")).encode()
    d = mcf.build(json.loads(raw), SPEC, raw)
    # gap 4.0 - 0.165 x |H2| >= 0.6 up to |H2| = 20; the soft range does not bind here
    assert (d["H2_min_cdeg"], d["H2_max_cdeg"]) == (-2000, 2000)
    assert d["applies_while_spec_revision_starts_with"] == str(SPEC["revision"])
    # the soft range binds: a map free everywhere gives the joint's soft range
    raw = json.dumps(_map(lambda h2: 5.0, rev="C")).encode()
    d = mcf.build(json.loads(raw), SPEC, raw)
    f = mcf.spec_figures(SPEC)
    assert (d["H2_min_cdeg"], d["H2_max_cdeg"]) == (int(f["soft_min_deg"] * 100), int(f["soft_max_deg"] * 100))


def test_make_collision_free_refuses_a_map_of_another_revision_and_check_finds_a_changed_file(tmp_path):
    raw = json.dumps(_map(lambda h2: 4.0, rev="B")).encode()
    with pytest.raises(SystemExit):
        mcf.build(json.loads(raw), SPEC, raw)
    gm = tmp_path / "gap.json"
    gm.write_text(json.dumps(_map(lambda h2: 4.0 - 0.165 * abs(h2), rev=str(SPEC["revision"]))))
    out = tmp_path / "cf.json"
    assert mcf.main([str(gm), "--out", str(out)]) == 0
    assert mcf.main([str(gm), "--out", str(out), "--check"]) == 0
    d = json.loads(out.read_text())
    d["H2_max_cdeg"] = 3300
    out.write_text(json.dumps(d, indent=1) + "\n")
    assert mcf.main([str(gm), "--out", str(out), "--check"]) == 1


# ------------------------------------------------------------------ cross_check.py (APPLY 10 items 2, 6, 8)

CC_FILES = ["integration/collision_free.json", "brain/risha_brain/data/tool_defaults.json",
            "brain/risha_brain/data/expressions.json", "brain/risha_brain/data/app_defaults.json",
            "brain/risha_brain/data/expression_map.json", "brain/scripts/gen_expressions.py",
            "persona/expressions.json", "persona/memory/README.md", "persona/CHARACTER.md", "protocol/limits.json",
            "design/spec.json", "firmware/README.md", "firmware/VERIFICATION.md"]


@pytest.fixture
def cc(tmp_path, monkeypatch):
    """tools/cross_check.py pointed at a copy of the files it reads, so a test can plant a fault."""
    mod = importlib.import_module("tools.cross_check")
    for f in CC_FILES:
        dst = tmp_path / f
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(os.path.join(ROBOT, f), dst)
    shutil.copytree(os.path.join(ROBOT, "persona", "skills"), tmp_path / "persona" / "skills")
    shutil.copytree(os.path.join(ROBOT, "firmware", "core"), tmp_path / "firmware" / "core")
    monkeypatch.setattr(mod, "ROBOT", str(tmp_path))
    monkeypatch.setattr(mod, "INTEG", str(tmp_path / "integration"))
    monkeypatch.setattr(mod, "BRAIN", str(tmp_path / "brain"))
    mod.RESULTS.clear()
    yield mod, tmp_path
    mod.RESULTS.clear()


def _status(mod, check):
    return [s for s, c, _ in mod.RESULTS if c == check]


def _build(tmp_path) -> str | None:
    host = os.environ.get("RISHA_MCU_HOST")
    src = os.path.join(os.path.dirname(host), "gen", "risha_gen", "limits.h") if host else None
    if not src or not os.path.exists(src):
        return None
    b = tmp_path / "build"
    (b / "gen" / "risha_gen").mkdir(parents=True)
    shutil.copy(src, b / "gen" / "risha_gen" / "limits.h")
    return str(b)


def test_ext_crc_coverage_is_100_percent_and_fails_on_a_figure_left_out(cc, tmp_path):
    """Q22: limits_ext_crc32 must cover every figure of must_also_cover. A limits.json whose LIMITS_EXT list leaves
    out one wheel rule (the arc yaw cap) gives a FAIL that names it."""
    mod, root = cc
    build = _build(tmp_path)
    if build is None:
        pytest.skip("needs the C++ host build (RISHA_MCU_HOST)")
    mod.check_ext_crc_coverage(build)
    assert _status(mod, "ext_crc_coverage") == ["PASS", "PASS", "PASS"], mod.RESULTS
    p = root / "protocol/limits.json"
    L = json.loads(p.read_text())
    L["limits_ext"]["fields"] = [f for f in L["limits_ext"]["fields"] if f[0] != "rules.arc_yaw_dps"]
    p.write_text(json.dumps(L))
    mod.RESULTS.clear()
    mod.check_ext_crc_coverage(build)
    fails = [t for s, c, t in mod.RESULTS if s == "FAIL"]
    assert any("rules.arc_yaw_dps" in t for t in fails), mod.RESULTS
    assert any("not limits.json's" in t for t in fails), mod.RESULTS        # the build's table no longer matches


def test_ext_crc_coverage_fails_when_the_core_uses_a_figure_neither_checksum_covers(cc, tmp_path):
    """A core source that starts using k_hip_spec_tall_cdeg (carried in the header, outside both checksums)
    is a FAIL: a spine built from another value would pass HELLO."""
    mod, root = cc
    build = _build(tmp_path)
    if build is None:
        pytest.skip("needs the C++ host build (RISHA_MCU_HOST)")
    (root / "firmware/core/src/planted.cpp").write_text("int f() { return risha::lim::k_hip_spec_tall_cdeg; }\n")
    mod.check_ext_crc_coverage(build)
    assert any("k_hip_spec_tall_cdeg" in t for s, c, t in mod.RESULTS if s == "FAIL"), mod.RESULTS


def test_expressions_source_fails_on_a_hand_edited_brain_copy(cc):
    """Q19: the brain plays a copy generated byte for byte from persona/expressions.json."""
    mod, root = cc
    mod.check_expressions_source()
    assert _status(mod, "expressions_source") == ["PASS"], mod.RESULTS
    p = root / "brain/risha_brain/data/expressions.json"
    d = json.loads(p.read_text())
    name = next(iter(d["expressions"]))
    d["expressions"][name]["frames"][0].setdefault("abs", {})["H1"] = 10
    p.write_text(json.dumps(d, indent=1))
    mod.RESULTS.clear()
    mod.check_expressions_source()
    assert _status(mod, "expressions_source") == ["FAIL"], mod.RESULTS


def test_guest_house_controls_follow_the_guest_switch_and_the_spec_lines(cc):
    mod, _ = cc
    mod.check_guest_house_controls()
    assert _status(mod, "guest_house_controls") == ["PASS", "PASS"], mod.RESULTS


def test_guest_house_controls_fail_when_blinds_are_open_to_guests_with_the_switch_off(cc, monkeypatch):
    mod, _ = cc
    from risha_brain.policy import Decision, Policy
    real = Policy.decide

    def leaky(self, tool, inp=None, **kw):
        if "cover" in tool and "blinds" in json.dumps(inp or {}) and not self.guest_house_allowed:
            return Decision("allow", rule="planted")
        return real(self, tool, inp, **kw)
    monkeypatch.setattr(Policy, "decide", leaky)
    mod.check_guest_house_controls()
    assert "FAIL" in _status(mod, "guest_house_controls"), mod.RESULTS


def test_guest_house_controls_fail_when_the_switch_starts_on(cc, monkeypatch):
    mod, _ = cc
    import risha_brain.policy as P
    real_init = P.Policy.__init__

    def on_init(self, *a, **kw):
        real_init(self, *a, **kw)
        self.guest_house_allowed = True
    monkeypatch.setattr(P.Policy, "__init__", on_init)
    mod.check_guest_house_controls()
    assert any("guest switch starts" in t for s, c, t in mod.RESULTS if s == "FAIL"), mod.RESULTS


def test_guest_house_controls_fail_when_the_guests_off_line_names_devices(cc, monkeypatch):
    """Round 6 fix round (M07, plant R12): with the guest switch off the [house] line must name no device; a line that
    lists ids then is a FAIL of this check, so the check must look at the switch-off line too."""
    mod, _ = cc
    from risha_brain.app import house_line as H
    real = H.build_house_line

    def leaky(policy, is_connected=None):
        if getattr(policy, "role", "guest") != "owner" and not getattr(policy, "guest_house_allowed", False):
            return "[house] devices you may switch now, by entity id: light.kitchen"
        return real(policy, is_connected)
    monkeypatch.setattr(H, "build_house_line", leaky)
    mod.check_guest_house_controls()
    assert "FAIL" in _status(mod, "guest_house_controls"), mod.RESULTS
    assert any("guest switch off: the [house] line names devices" in t for s, c, t in mod.RESULTS if s == "FAIL")


def test_guest_house_controls_fail_on_a_refusal_that_is_not_the_spec_line(cc, monkeypatch):
    mod, _ = cc
    from risha_brain.policy import Decision, Policy
    real = Policy.decide

    def wordy(self, tool, inp=None, **kw):
        d = real(self, tool, inp, **kw)
        if d.rule == "house_owner_only":
            return Decision("deny", "The front door is locked and only the owner can open it.", rule=d.rule)
        return d
    monkeypatch.setattr(Policy, "decide", wordy)
    mod.check_guest_house_controls()
    assert "FAIL" in _status(mod, "guest_house_controls"), mod.RESULTS


def test_confirm_question_fails_without_the_recipient_count_or_the_crown(cc, monkeypatch):
    mod, _ = cc
    from risha_brain.app.session import RishaApp
    monkeypatch.setattr(RishaApp, "confirm_question",
                        lambda self, req: 'Before I send email through mail to someone@example.org, saying "The plumber '
                                          'comes at four": the owner has to say yes. Allow? Say yes or no.')
    mod.check_confirm_question()
    st = _status(mod, "confirm_question")
    assert st[0] == "FAIL" and "2 more" in mod.RESULTS[0][2] and "Hold my crown" in mod.RESULTS[0][2]


def test_confirm_question_fails_on_a_persona_text_that_promises_a_spoken_yes(cc):
    mod, root = cc
    mod.check_confirm_question()
    assert _status(mod, "confirm_question") == ["PASS", "PASS"], mod.RESULTS
    p = root / "persona/skills/home-control/SKILL.md"
    p.write_text(p.read_text() + "\nLocks need the unlocked owner and a spoken yes.\n")
    mod.RESULTS.clear()
    mod.check_confirm_question()
    assert _status(mod, "confirm_question")[1] == "FAIL", mod.RESULTS


def test_guest_memory_allows_exactly_two_calls(cc, monkeypatch):
    mod, root = cc
    mod.check_guest_memory()
    assert _status(mod, "guest_memory") == ["PASS"], mod.RESULTS
    from risha_brain.policy import Decision, Policy
    real = Policy.decide

    def recall_open(self, tool, inp=None, **kw):
        if tool.endswith("__recall"):
            return Decision("allow", rule="planted")
        return real(self, tool, inp, **kw)
    monkeypatch.setattr(Policy, "decide", recall_open)
    mod.RESULTS.clear()
    mod.check_guest_memory()
    assert _status(mod, "guest_memory") == ["FAIL"], mod.RESULTS


def test_guest_memory_fails_when_the_readme_does_not_name_the_guest_calls(cc):
    mod, root = cc
    p = root / "persona/memory/README.md"
    p.write_text(p.read_text().replace("leave_message", "leave a note"))
    mod.check_guest_memory()
    assert _status(mod, "guest_memory") == ["FAIL"], mod.RESULTS


# ------------------------------------------------------------------ brain_lost.py (Q21, APPLY 10 item 4)

bl = importlib.import_module("tools.brain_lost")


def test_brain_lost_budget_is_detection_plus_the_spec_sit_total():
    sb = SPEC["safety_limits"]["brain_heartbeat"]["sit_budget_ms"]
    assert bl.budget_ms(LIMITS) == LIMITS["motion"]["heartbeat_lost_ms"] + sb["total"] == 1400
    assert bl.spec_limit_ms() == sb["deadline"] == 1500


def test_brain_lost_turn_runs_arcs_and_spins_at_the_revision_c_caps():
    ru, mo = LIMITS["rules"], LIMITS["motion"]
    plans = [bl.turn_plan(LIMITS, i) for i in range(8)]
    assert [p["kind"] for p in plans] == ["arc", "spin"] * 4
    assert [p["yaw_cmd_cdps"] > 0 for p in plans] == [True, True, False, False] * 2   # both directions
    arc, spin = plans[0], plans[1]
    # the arc asks for more than the rule allows and waits for what the spine grants under the arc rule
    assert arc["v_cmd"] == mo["wheel_speed_fwd_confirmed_mm_s"] and abs(arc["yaw_cmd_cdps"]) == 100 * mo["yaw_rate_dps"]
    assert abs(arc["yaw_want_cdps"] - 0.98 * 100 * ru["arc_yaw_dps"]) < 1e-6
    import math
    track = LIMITS["bodies"]["glide"]["track_um"] / 1000.0
    outer = arc["v_want"] / 0.97 + math.radians(ru["arc_yaw_dps"]) * track / 2
    assert abs(outer - ru["arc_wheel_speed_mm_s"]) < 1e-6
    assert spin["v_cmd"] == 0 and abs(spin["yaw_want_cdps"] - 0.98 * 100 * mo["yaw_rate_dps"]) < 1e-6


def _fake_runs(monkeypatch, ms):
    async def fake_one(kind, case, plan, poll_s):
        v = ms.pop(0)
        return {"controller": kind, "case": plan["kind"], "pose": "tall" if case == "tall" else "stand",
                "speed_at_cut_mm_s": 0, "yaw_at_cut_cdps": 0, "peak_speed_mm_s": 0, "link_lost_a_ms": 100,
                "brain_last_hb_to_link_lost_rx_ms": 101.0, "last_hb_to_seated_off_ms": v,
                "last_hb_to_seated_off_lower_ms": v - 5, "status_polls": 10}
    monkeypatch.setattr(bl, "one", fake_one)


def test_brain_lost_warns_above_the_budget_and_fails_with_budget(monkeypatch, capsys, tmp_path):
    _fake_runs(monkeypatch, [1300.0, 1450.0])
    assert asyncio.run(bl.main(["--repeat", "2", "--out", str(tmp_path / "a.json")])) == 0   # under the deadline
    out = capsys.readouterr().out
    assert "WARNING" in out and "1400 ms" in out and "runs [2]" in out
    _fake_runs(monkeypatch, [1300.0, 1450.0])
    assert asyncio.run(bl.main(["--repeat", "2", "--budget"])) == 1                      # over the budget
    capsys.readouterr()
    _fake_runs(monkeypatch, [1300.0, 1390.0])
    assert asyncio.run(bl.main(["--repeat", "2", "--budget", "--turn"])) == 0
    assert "WARNING" not in capsys.readouterr().out
    _fake_runs(monkeypatch, [1510.0])
    assert asyncio.run(bl.main(["--repeat", "1", "--tall"])) == 1                         # over the deadline
    r = json.loads((tmp_path / "a.json").read_text())
    assert r["budget_ms"] == 1400 and r["deadline_ms"] == 1500 and r["runs_over_budget"] == [2]


def test_run_all_times_brain_lost_standing_turning_and_tall_against_the_budget():
    text = open(os.path.join(INTEG, "run_all.sh")).read()
    lines = [ln for ln in text.splitlines() if "tools/brain_lost.py" in ln]
    assert any("--repeat 20" in ln and "--budget" in ln and "--turn" not in ln and "--tall" not in ln for ln in lines)
    assert any("--repeat 20" in ln and "--budget" in ln and "--turn" in ln for ln in lines)
    assert any("--tall" in ln and "--budget" in ln for ln in lines)


def test_brain_lost_drives_standing_not_tall():
    src = open(bl.__file__).read()
    assert 'pose = "tall" if case == "tall" else "stand"' in src
    assert "body.go(1000)" in src
