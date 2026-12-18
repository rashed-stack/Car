"""Tests for the review fixes of 2026-12-04 (review/mind/FIXES-integration-and-cross-package.md).

These need no model and, except where a controller fixture is named, no controller: they check the
integration package's own logic (exit codes, the I-11 exemption, the private work folder, the report)
so that each fix stays able to fail.
"""
from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import re
import textwrap

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
INTEG = os.path.abspath(os.path.join(HERE, ".."))
ROBOT = os.path.abspath(os.path.join(INTEG, ".."))
sys.path.insert(0, os.path.join(INTEG, "diff"))
sys.path.insert(0, INTEG)

# ------------------------------------------------------------------ I-2: the paid step can fail

_STUB = textwrap.dedent("""
    import asyncio, os, runpy, sys
    sys.path.insert(0, os.path.join({robot!r}, "brain", "e2e"))
    sys.path.insert(0, os.path.join({robot!r}, "brain"))
    import run_e2e as R

    async def fake_one(sid):
        print("FAIL: forced failure", flush=True)
        return {{"passed": {passed}}}

    async def fake_plug():
        return {{"passed": {plug}}}

    R.run_one = fake_one
    R.sc_pull_plug = fake_plug
    R.SCENARIOS["stubbed"] = ("stub", None, {{}})
    R.write_report = lambda: None
    sys.argv = [{runner!r}, {ids}, "--out", {out!r}]
    runpy.run_path({runner!r}, run_name="__main__")
""")


def _run_stub(tmp_path, runner, ids="stubbed", passed=False, plug=True):
    code = _STUB.format(robot=ROBOT, runner=runner, out=str(tmp_path), passed=passed, plug=plug,
                        ids=", ".join(repr(i) for i in ids.split()))
    p = subprocess.run([sys.executable, "-c", code], cwd=os.path.join(ROBOT, "brain"), capture_output=True,
                       text=True, timeout=120)
    return p.returncode, p.stdout + p.stderr


RUNNER = os.path.join(INTEG, "e2e", "run_e2e_revb.py")


def test_i2_a_failing_paid_scenario_gives_a_nonzero_exit(tmp_path):
    rc, out = _run_stub(tmp_path, RUNNER, passed=False)
    assert "forced failure" in out
    assert rc == 1, out


def test_i2_a_failing_pull_plug_counts_too(tmp_path):
    rc, out = _run_stub(tmp_path, RUNNER, ids="stubbed pull_plug", passed=True, plug=False)
    assert rc == 1, out


def test_i2_all_passing_gives_exit_0(tmp_path):
    rc, out = _run_stub(tmp_path, RUNNER, ids="stubbed pull_plug", passed=True, plug=True)
    assert rc == 0, out


def test_i2_cpp_runner_reports_a_failing_child(monkeypatch):
    import e2e.run_e2e_cpp as cpp

    class P:
        returncode = 0

    calls = []

    def fake_run(cmd, **kw):
        calls.append(cmd)
        r = P()
        r.returncode = 2 if "go_knock" in cmd else 0
        return r

    class Ctl:
        url = "tcp://127.0.0.1:1"
        log_path = "-"

        def stop(self):
            pass

    monkeypatch.setattr(cpp.subprocess, "run", fake_run)
    monkeypatch.setattr(cpp, "start_controller", lambda kind: Ctl())
    monkeypatch.setattr(cpp.glob, "glob", lambda p: [])
    assert cpp.main(["stop", "go_knock"]) == 1
    assert cpp.main(["stop"]) == 0


# ------------------------------------------------------------------ I-4: cut-off turns get an estimate

def test_i4_cut_off_model_turn_is_estimated_not_zero(tmp_path, monkeypatch):
    sys.path.insert(0, os.path.join(ROBOT, "brain", "e2e"))
    sys.path.insert(0, os.path.join(ROBOT, "brain"))
    import importlib
    revb = importlib.import_module("e2e.run_e2e_revb")
    recs = [{"turns": [{"cost_usd": 0.002, "requests": 2, "local": None}]},
            {"turns": [{"cost_usd": 0.004, "requests": 4, "local": None}]}]
    rate = revb.per_request_cost(recs)
    assert rate == pytest.approx(0.001)
    killed = {"turns": [{"cost_usd": None, "requests": 2, "local": None, "usage": {}}], "events": []}
    rep, est = revb.turn_costs(killed, rate)
    assert rep == 0 and est == pytest.approx(0.002)
    # the report says "est." and names the C++ host when the transcripts came from it
    out = tmp_path / "transcripts"
    out.mkdir()
    for i, r in enumerate([{"id": "a", "title": "A", "expected": "e", "observed": "o", "passed": True,
                            "controller": "tcp://127.0.0.1:1", "total_s": 1.0, "turns": recs[0]["turns"], "events": []},
                           {"id": "model_lost", "title": "B", "expected": "e", "observed": "o", "passed": True,
                            "controller": "tcp://127.0.0.1:2", "total_s": 1.0, "turns": killed["turns"], "events": []}]):
        (out / f"{r['id']}.json").write_text(json.dumps(r))
    monkeypatch.setattr(revb.R, "OUT", out)
    monkeypatch.setattr(revb.R, "REPORT", tmp_path / "REPORT.md")
    monkeypatch.setattr(revb.R, "CONTROLLER_URL", "tcp://127.0.0.1 (a fresh risha_mcu_host per scenario)")
    monkeypatch.setitem(revb.R.SCENARIOS, "a", ("A", None, {}))
    revb.write_report()
    text = (tmp_path / "REPORT.md").read_text()
    assert "against the C++ host build" in text and "virtual controller" not in text.splitlines()[0]
    assert "est." in text and "total USD 0.0040" in text, text


# ------------------------------------------------------------------ I-6: the I-11 exemption is narrow

def test_i6_link_loss_timing_is_never_excused_as_i11():
    import run_diff as rd
    d = ["reaction hb_stopped/LINK_LOST:LINK_LOST: py=105 ms cpp=135 ms"]
    v, _ = rd.classify("b_preen_right_from_stand_link_lost", d, {"sensor_marks": set()})
    assert v.startswith("DIFFER"), v
    # even if the label were a sensor mark, a LINK_LOST reaction is not an I-11 case
    v, _ = rd.classify("x", d, {"sensor_marks": {"hb_stopped"}})
    assert v.startswith("DIFFER"), v


def test_i6_cliff_reaction_within_35ms_is_no_longer_excused_as_i11():
    # 2026-12-04 (FIXES-leftovers-brain.md item c): the virtual controller reads a SIM_INPUT's cliff and depth
    # values one tick later, as the C++ host build does; the I-11 entry is removed, so a 30 ms gap (it was
    # "known: I-11" here) is now unexplained, and no entry of any kind is left
    import run_diff as rd
    d = ["reaction cliff/REFLEX:CLIFF: py=20 ms cpp=50 ms"]
    v, _ = rd.classify("cliff_bow_while_driving", d, {"sensor_marks": {"cliff"}})
    assert v.startswith("DIFFER"), v
    assert rd.KNOWN == []
    v, _ = rd.classify("cliff_bow_while_driving", ["reaction cliff/REFLEX:CLIFF: py=20 ms cpp=60 ms"],
                       {"sensor_marks": {"cliff"}})
    assert v.startswith("DIFFER"), v
    v, _ = rd.classify("tilt_while_standing", ["reaction tilt/REFLEX:TILT: py=20 ms cpp=50 ms"], {"sensor_marks": set()})
    assert v.startswith("DIFFER"), v


# ------------------------------------------------------------------ B25 / I-5: per-side joint and telemetry rules

def _summary(peaks=None, sensors=100, state=10):
    base = {"N1": 0.0, "N2": 0.0, "H1": 0.0, "H2": 0.0, "H3": 0.0, "T1": 0.0, "HL": 0.0, "HR": 0.0}
    base.update(peaks or {})
    return {"acks": [], "events": [], "state_seq": [], "state_change_reasons": [], "posture_seq": [],
            "inhibit_seq": [], "fault_seq": [], "final": None, "reactions": {}, "wheel_rates": {},
            "joint_rates": {"peak_dps": base, "at_t_ms": {k: 0 for k in base}},
            "state_period_ms": state, "sensors_period_ms": sensors, "obs": None}


def test_b25_joint_speed_cap_broken_on_one_side_is_reported():
    import run_diff as rd
    assert rd.compare(_summary({"H1": 299.0}), _summary({"H1": 300.0})) == []
    d = rd.compare(_summary({"H1": 299.0}), _summary({"H1": 600.0}))
    assert any("R2 joint speed cap broken on cpp: H1" in x for x in d), d
    # common mode: both sides equally wrong still fails, on each side
    d = rd.compare(_summary({"HL": 120.0}), _summary({"HL": 120.0}))
    assert sum("R2 joint speed cap broken" in x for x in d) == 2, d


def test_i5_sensors_at_5hz_is_reported_on_that_side():
    import run_diff as rd
    d = rd.compare(_summary(sensors=100), _summary(sensors=200))
    assert any("S16 telemetry period broken on cpp: sensors_period_ms 200" in x for x in d), d


def test_b25_final_joint_positions_compared_when_settled():
    import run_diff as rd
    a, b = _summary(), _summary()
    fin = {"state": "READY", "posture": "SIT", "x_mm": 0, "y_mm": 0, "heading_cdeg": 0, "motor_enable": False,
           "posture_drift_x_mm": 0}
    a["final"] = dict(fin, joints_cdeg=[0, 0, 900, 0, 0, 0, 32767, 32767], joints_settled=[True] * 8)
    b["final"] = dict(fin, joints_cdeg=[0, 0, 1400, 0, 0, 0, 32767, 32767], joints_settled=[True] * 8)
    assert any(x.startswith("final.joints_cdeg[2]") for x in rd.compare(a, b))
    b["final"]["joints_settled"] = [True, True, False] + [True] * 5
    assert not any(x.startswith("final.joints_cdeg") for x in rd.compare(a, b))


# ------------------------------------------------------------------ S22: private work folder

def test_s22_default_work_is_a_private_cache_folder(tmp_path, monkeypatch):
    from harness import rig
    monkeypatch.delenv("RISHA_WORK", raising=False)
    monkeypatch.delenv("RISHA_INTEGRATION_WORK", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    w = rig.default_work()
    assert w == str(tmp_path / "cache" / "risha-integration")
    assert "/tmp/claude" not in w
    rig.private_dir(w)
    assert stat.S_IMODE(os.stat(w).st_mode) == 0o700


def test_s22_a_folder_others_can_write_is_refused(tmp_path):
    from harness import rig
    d = tmp_path / "shared"
    d.mkdir()
    os.chmod(d, 0o777)
    with pytest.raises(RuntimeError, match="other users"):
        rig.private_dir(str(d))


def test_s22_run_all_has_no_fixed_scratch_path():
    text = open(os.path.join(INTEG, "run_all.sh")).read()
    assert "/tmp/claude" not in text and "risha-integration" in text and "mkdir -p -m 700" in text


# ------------------------------------------------------------------ I-14: failure text kept

def test_i14_run_all_keeps_the_pytest_failure_text():
    text = open(os.path.join(INTEG, "run_all.sh")).read()
    assert "2>&1 | tail -2" not in text
    assert "-rfE" in text and "short test summary" in text


# ------------------------------------------------------------------ cross-package checks (tools/cross_check.py)

import shutil  # noqa: E402

CC_FILES = ["integration/collision_free.json", "brain/risha_brain/data/tool_defaults.json",
            "brain/risha_brain/data/expressions.json", "brain/risha_brain/data/app_defaults.json",
            "brain/risha_brain/data/expression_map.json", "brain/scripts/gen_expressions.py",
            "persona/expressions.json", "persona/memory/README.md", "persona/CHARACTER.md", "protocol/limits.json",
            "design/spec.json", "firmware/README.md", "firmware/VERIFICATION.md"]


@pytest.fixture
def cc(tmp_path, monkeypatch):
    """tools/cross_check.py pointed at a copy of the files it reads, so a test can plant a fault."""
    import importlib
    mod = importlib.import_module("tools.cross_check")
    for f in CC_FILES:
        dst = tmp_path / f
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(os.path.join(ROBOT, f), dst)
    shutil.copytree(os.path.join(ROBOT, "persona", "skills"), tmp_path / "persona" / "skills")
    monkeypatch.setattr(mod, "ROBOT", str(tmp_path))
    monkeypatch.setattr(mod, "INTEG", str(tmp_path / "integration"))
    monkeypatch.setattr(mod, "BRAIN", str(tmp_path / "brain"))
    mod.RESULTS.clear()
    yield mod, tmp_path
    mod.RESULTS.clear()


def _status(mod, check):
    return [s for s, c, _ in mod.RESULTS if c == check]


def _cf(root):
    return json.loads((root / "integration/collision_free.json").read_text())


def test_cross_head_pitch_fails_on_a_planted_brain_frame(cc):
    """Rewritten (revision C): the planted frame was H2 -25 deg, outside the revision B head's -20; at revision C
    -25 is inside (-28..29), so the planted frame is 2 deg under the collision-free minimum read from the file."""
    mod, root = cc
    mod.check_head_pitch()
    assert "FAIL" not in _status(mod, "head_pitch")
    p = root / "brain/risha_brain/data/expressions.json"
    d = json.loads(p.read_text())
    d["expressions"]["working"]["frames"][0]["abs"]["H2"] = _cf(root)["H2_min_cdeg"] / 100.0 - 2
    p.write_text(json.dumps(d))
    mod.RESULTS.clear()
    mod.check_head_pitch()
    assert "FAIL" in _status(mod, "head_pitch")


def test_cross_head_pitch_fails_by_name_for_a_spine_pose_outside_the_range(cc):
    """Rewritten (revision C; was ..._warns_by_name_for_the_spine_poses: WARN Q23 'knock 32', Q19). Revision C took
    in Q16, Q19 and Q23: the spine poses, the envelope and the persona frames must lie inside the collision-free
    range, and one that leaves it is a FAIL that names it."""
    mod, root = cc
    mod.check_head_pitch()
    assert "WARN" not in _status(mod, "head_pitch") and "FAIL" not in _status(mod, "head_pitch")
    p = root / "protocol/limits.json"
    L = json.loads(p.read_text())
    L["safety"]["pose_knock_cdeg"][3] = _cf(root)["H2_max_cdeg"] + 300
    p.write_text(json.dumps(L))
    mod.RESULTS.clear()
    mod.check_head_pitch()
    text = " ".join(t for s, c, t in mod.RESULTS if s == "FAIL")
    assert "knock" in text, mod.RESULTS
    # the persona's authored frames (Q19): one frame past the maximum fails too
    p = root / "persona/expressions.json"
    d = json.loads(p.read_text())
    group = d["states"]
    states = list(group.values()) if isinstance(group, dict) else list(group)
    fr = next(f for st in states for f in st.get("frames", []) if "H2" in (f.get("joints") or {}))
    fr["joints"]["H2"] = _cf(root)["H2_max_cdeg"] / 100.0 + 1
    p.write_text(json.dumps(d))
    mod.RESULTS.clear()
    mod.check_head_pitch()
    assert any("persona/expressions.json" in t for s, c, t in mod.RESULTS if s == "FAIL"), mod.RESULTS


def test_cross_head_pitch_refuses_a_collision_free_file_of_another_revision(cc):
    """New (revision C): collision_free.json measured on the revision B head against a revision C spec is a FAIL
    (was a WARN): every comparison would be against the wrong parts."""
    mod, root = cc
    p = root / "integration/collision_free.json"
    d = _cf(root)
    d["applies_while_spec_revision_starts_with"] = "B"
    p.write_text(json.dumps(d))
    mod.check_head_pitch()
    assert any("is for revision B" in t for s, c, t in mod.RESULTS if s == "FAIL"), mod.RESULTS


def test_cross_head_pitch_uses_the_brain_revision_b_range_only_at_revision_b(cc):
    """New (revision C): the brain's own copy of the revision B range (tool_defaults head_pitch_rev_b) is compared
    only while the spec is at revision B; at C the range the brain clamps to is the limits.json envelope."""
    mod, root = cc
    mod.check_head_pitch()
    assert any("limits.json envelope" in t for s, c, t in mod.RESULTS if c == "head_pitch" and s == "PASS")
    sp = root / "design/spec.json"
    spec = json.loads(sp.read_text())
    spec["revision"] = "B"
    sp.write_text(json.dumps(spec))
    (root / "integration/collision_free.json").write_text(json.dumps(
        {"applies_while_spec_revision_starts_with": "B", "H2_min_cdeg": -2000, "H2_max_cdeg": 2250}))
    mod.RESULTS.clear()
    mod.check_head_pitch()
    assert any("head_pitch_rev_b" in t for s, c, t in mod.RESULTS if c == "head_pitch" and s == "PASS"), mod.RESULTS


def test_cross_guest_memory_fails_on_the_old_readme(cc):
    mod, root = cc
    mod.check_guest_memory()
    assert "FAIL" not in _status(mod, "guest_memory")
    old = textwrap.dedent("""\
        ## Layout
        ```
          people.md          household members
          notes.md           messages waiting for a person (house-messenger)
        ```
        ## Guests and remote sessions
        - Guests can ask what Risha remembers about *them* (by the name they gave) and can say "forget me".
        """)
    (root / "persona/memory/README.md").write_text(old)
    mod.RESULTS.clear()
    mod.check_guest_memory()
    assert "FAIL" in _status(mod, "guest_memory")


def test_cross_limits_outside_the_checksum_fail_on_a_planted_build(cc, tmp_path):
    mod, root = cc
    build = tmp_path / "build"
    (build / "gen" / "risha_gen").mkdir(parents=True)
    work = os.environ.get("RISHA_MCU_HOST")
    src = os.path.join(os.path.dirname(work), "gen", "risha_gen", "limits.h") if work else None
    if not src or not os.path.exists(src):
        pytest.skip("needs the C++ host build (RISHA_MCU_HOST)")
    text = open(src).read()
    (build / "gen" / "risha_gen" / "limits.h").write_text(text)
    mod.check_limits_outside_crc(str(build))
    assert _status(mod, "limits_outside_crc")[0] == "PASS"
    planted = text.replace("k_body_pitch_tall_cdeg = 1276", "k_body_pitch_tall_cdeg = 0")
    assert planted != text
    (build / "gen" / "risha_gen" / "limits.h").write_text(planted)
    mod.RESULTS.clear()
    mod.check_limits_outside_crc(str(build))
    assert _status(mod, "limits_outside_crc")[0] == "FAIL"


def test_cross_confirm_question_fails_on_the_old_generic_question(cc, monkeypatch):
    mod, _ = cc
    mod.check_confirm_question()
    assert _status(mod, "confirm_question")[0] == "PASS"
    from risha_brain.app.session import RishaApp
    monkeypatch.setattr(RishaApp, "confirm_question",
                        lambda self, req: "Before I send message: this sends, deletes or shares something; the owner "
                                          "has to say yes. Allow?")
    mod.RESULTS.clear()
    mod.check_confirm_question()
    assert _status(mod, "confirm_question")[0] == "FAIL"


def test_cross_guest_house_controls_pass_once_the_brain_denies_security(cc, monkeypatch):
    mod, _ = cc
    mod.check_guest_house_controls()
    assert _status(mod, "guest_house_controls")[0] in ("WARN", "PASS")
    from risha_brain.policy import Decision, Policy
    real = Policy.decide

    def fixed(self, tool, inp=None, **kw):
        if any(w in tool for w in ("unlock", "alarm", "garage", "call_service")):
            return Decision("deny", "owner only", rule="planted")
        return real(self, tool, inp, **kw)
    monkeypatch.setattr(Policy, "decide", fixed)
    mod.RESULTS.clear()
    mod.check_guest_house_controls()
    assert _status(mod, "guest_house_controls")[0] == "PASS"


def test_cross_guest_house_controls_fail_when_a_guest_gets_a_security_tool(cc, monkeypatch):
    """Q25 is implemented in the brain (2026-12-04): a guest allowed any security tool is a FAIL, not a WARN."""
    mod, _ = cc
    from risha_brain.policy import Decision, Policy
    real = Policy.decide

    def leaky(self, tool, inp=None, **kw):
        if "alarm" in tool:
            return Decision("allow", rule="planted")
        return real(self, tool, inp, **kw)
    monkeypatch.setattr(Policy, "decide", leaky)
    mod.RESULTS.clear()
    mod.check_guest_house_controls()
    assert _status(mod, "guest_house_controls")[0] == "FAIL"


def test_q2_entry_is_narrow():
    # 2026-12-04 (FIXES-leftovers-brain.md item c): the virtual controller follows Q2, the entry is removed,
    # so the old 300 ms difference is now unexplained everywhere (it was "known: Q2" here)
    import run_diff as rd
    d = ["reaction silent/seated_motor_off: py=790 ms cpp=1090 ms"]
    assert rd.classify("servo_bus_silent", d)[0].startswith("DIFFER")
    assert not any(k[2] == "Q2" for k in rd.KNOWN)
    assert rd.classify("wheel_bus_silent", d)[0].startswith("DIFFER")
    assert rd.classify("servo_bus_silent", ["reaction silent/seated_motor_off: py=1090 ms cpp=790 ms"])[0].startswith("DIFFER")
    assert rd.classify("servo_bus_silent", ["reaction silent/seated_motor_off: py=790 ms cpp=900 ms"])[0].startswith("DIFFER")


def test_i1_look_outside_check_counts_a_pitch_outside_the_collision_free_range():
    """Rewritten (revision C; was test_i1_look_outside_check_refuses_h2_27_deg). The paid look_outside run of
    revision B reached H2 27 deg and passed: inside the 8.12 envelope, outside the collision-free -20..+22.5 deg
    of the revision B head. The check still counts a pitch outside the collision-free range read from
    collision_free.json (bit 31). At revision C the envelope itself lies inside the collision-free range, so no
    point inside the envelope is outside it (checked over a grid)."""
    import importlib
    revb = importlib.import_module("e2e.run_e2e_revb")
    from risha_brain.paths import load_limits
    safety = load_limits()["safety"]
    lo, hi = revb.H2_FREE
    rest = [-1330, 2530]
    assert revb.outside_bits(safety, rest + [0, hi, 0]) == 0
    assert revb.outside_bits(safety, rest + [0, lo, 0]) == 0
    assert revb.outside_bits(safety, rest + [0, hi + 100, 0]) & (1 << 31)
    assert revb.outside_bits(safety, rest + [0, lo - 100, 0]) & (1 << 31)
    leaks = [(h1, h2) for h1 in range(-14800, 14801, 400) for h2 in range(-3000, 3501, 50)
             if revb.codec.envelope_violation(safety, rest + [h1, h2, 0]) == 0 and not lo <= h2 <= hi]
    assert leaks == []


def test_e2e_uses_collision_free_only_for_the_spec_revision():
    """New (revision C): run_e2e_revb.py takes the collision-free range only from a file measured on the spec's
    own head revision; a file for another revision stops the run instead of being applied."""
    import importlib
    revb = importlib.import_module("e2e.run_e2e_revb")
    cf = {"applies_while_spec_revision_starts_with": "C", "H2_min_cdeg": -2800, "H2_max_cdeg": 2900}
    assert revb.collision_free_h2(cf, "C") == (-2800, 2900)
    with pytest.raises(SystemExit):
        revb.collision_free_h2(cf, "B")
    with pytest.raises(SystemExit):
        revb.collision_free_h2(dict(cf, applies_while_spec_revision_starts_with="B"), "C")


def test_i11_stale_firmware_test_count_fails(cc):
    mod, root = cc
    work = os.environ.get("RISHA_MCU_HOST")
    build = os.path.dirname(work) if work else None
    if not build or not os.path.exists(os.path.join(build, "CTestTestfile.cmake")):
        pytest.skip("needs the C++ host build (RISHA_MCU_HOST)")
    mod.check_ctest_count(build)
    assert _status(mod, "ctest_count") == ["PASS"]
    p = root / "firmware/README.md"
    t = p.read_text()
    p.write_text(re.sub(r"#\s*\d+ tests", "# 108 tests", t, count=1))
    mod.RESULTS.clear()
    mod.check_ctest_count(build)
    assert _status(mod, "ctest_count") == ["FAIL"]
