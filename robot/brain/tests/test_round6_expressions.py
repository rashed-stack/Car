"""Round 6, G4 (design/rev-c/round6/DESIGN-MIND.md section 6, plan check P14): "sorry" ends where it began, and
"attention" and "sleepy" keep their end pose but do not add up when they are played again. Played on the brain's
virtual controller, three times each, from rest, from a look of +20 and -20 deg pitch, from the tall posture and
from a head turned H1 +40 and -40 deg. Every pose the gestures ask for stays inside the neck and head envelope
(protocol/limits.json, read, not edited)."""
import copy
import importlib.util
import json
from pathlib import Path

import pytest

from risha_brain.body import gestures as G
from risha_brain.link.codec import ENVELOPE_JOINTS, envelope_violation
from risha_brain.paths import load_data, load_limits
from risha_brain.simtime import sim_test
from simstack import Stack

BRAIN = Path(__file__).resolve().parent.parent
PERSONA = BRAIN.parent / "persona" / "expressions.json"
LIMITS = BRAIN.parent / "protocol" / "limits.json"
_spec = importlib.util.spec_from_file_location("gen_expressions", BRAIN / "scripts" / "gen_expressions.py")
gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen)

L = load_limits()
SAFETY = L["safety"]
REST = {j: L["poses"]["neck_rest_cdeg"][L["joint_order"].index(j)] / 100.0 for j in ("N1", "N2", "H1", "H2", "H3")}
H2_RANGE = (-28.0, 29.0)          # revision C head pitch range (spec leaf expression_rules[7]); also checked below
TOL = 0.6                         # degrees: the virtual controller's settling and rounding

STARTS = {"rest": None, "look_up_20": ("look", 0.0, 20.0), "look_down_20": ("look", 0.0, -20.0),
          "tall": ("posture", "tall"), "turned_left_40": ("look", 40.0, 0.0), "turned_right_40": ("look", -40.0, 0.0)}


async def _stack_at(start):
    s = await Stack.make()
    await s.body.posture("stand")
    if start is not None:
        if start[0] == "look":
            r = await s.body.look(start[1], start[2])
        else:
            r = await s.body.posture(start[1])
        assert r.ok, r
    await s.body._fresh_state() if hasattr(s.body, "_fresh_state") else None
    return s


def _spy_targets(s):
    """Every full pose (the joints now, with the gesture's targets laid over) that move_joints is asked for."""
    asked = []
    real = s.body.move_joints

    async def move_joints(targets, **kw):
        asked.append((kw.get("name"), {**{j: (s.body.state.joints_deg.get(j) or 0.0) for j in ENVELOPE_JOINTS},
                                       **targets}))
        return await real(targets, **kw)
    s.body.move_joints = move_joints
    return asked


async def _plays(s, name, intensity, n=3):
    ends = []
    for _ in range(n):
        r = await s.box.call_tool("express", {"name": name, "intensity": intensity})
        assert not r.is_error, r.text
        import asyncio
        await asyncio.sleep(0.8)
        ends.append({j: s.body.state.joints_deg.get(j) or 0.0 for j in ENVELOPE_JOINTS})
    return ends


def _inside(pose):
    return envelope_violation(SAFETY, [int(round(pose[j] * 100)) for j in ENVELOPE_JOINTS]) == 0


def _close(a, b, joints=ENVELOPE_JOINTS):
    return all(abs(a[j] - b[j]) <= TOL for j in joints)


@pytest.mark.parametrize("start", list(STARTS))
@pytest.mark.parametrize("intensity", [0.6, 1.0])
@sim_test
async def test_sorry_ends_where_it_began(start, intensity):
    s = await _stack_at(STARTS[start])
    try:
        before = {j: s.body.state.joints_deg.get(j) or 0.0 for j in ENVELOPE_JOINTS}
        ends = await _plays(s, "sorry", intensity)
        for e in ends:
            assert _close(e, before), (start, intensity, before, ends)
    finally:
        await s.close()


@pytest.mark.parametrize("name", ["attention", "sleepy"])
@pytest.mark.parametrize("start", list(STARTS))
@pytest.mark.parametrize("intensity", [0.6, 1.0])
@sim_test
async def test_attention_sleepy_same_end(name, start, intensity):
    s = await _stack_at(STARTS[start])
    try:
        ends = await _plays(s, name, intensity)
        joints = load_data("expressions.json")["expressions"][name]["start_from_rest"]
        assert _close(ends[0], ends[1], joints) and _close(ends[1], ends[2], joints), (name, start, ends)
    finally:
        await s.close()


@sim_test
async def test_attention_sleepy_end_pose_from_rest_is_the_meaning():
    """From rest at 0.6: attention ends at N1 -11.3 / N2 24.5, sleepy at N2 20.9 / H2 -9 every play (design 6.3)."""
    for name, want in (("attention", {"N1": REST["N1"] + 3.3 * 0.6, "N2": REST["N2"] - 1.3 * 0.6}),
                       ("sleepy", {"N2": REST["N2"] - 7.3 * 0.6, "H2": -15 * 0.6})):
        s = await _stack_at(None)
        try:
            for e in await _plays(s, name, 0.6):
                assert all(abs(e[j] - v) <= TOL for j, v in want.items()), (name, e, want)
        finally:
            await s.close()


@pytest.mark.parametrize("start", ["rest", "tall", "turned_left_40", "turned_right_40"])
@pytest.mark.parametrize("intensity", [0.6, 1.0])
@sim_test
async def test_all_targets_inside_envelope(start, intensity):
    """Every pose attention, sleepy and sorry ask for over three plays stays inside the envelope and the head
    pitch range of revision C (P14)."""
    for name in ("attention", "sleepy", "sorry"):
        s = await _stack_at(STARTS[start])
        try:
            asked = _spy_targets(s)
            await _plays(s, name, intensity)
            assert asked, name
            for _n, pose in asked:
                assert _inside(pose), (name, start, intensity, pose)
                assert H2_RANGE[0] <= pose["H2"] <= H2_RANGE[1], (name, pose)
        finally:
            await s.close()


def test_h2_range_matches_the_envelope():
    assert SAFETY["env_h2_min_cdeg"] / 100.0 == H2_RANGE[0]
    assert SAFETY["env_h2_max_base_cdeg"] / 100.0 == H2_RANGE[1]


@sim_test
async def test_end_move_skipped_after_halt():
    """A hold or stop during sorry: the rest of it is cancelled and there is no move back."""
    import asyncio
    s = await _stack_at(None)
    try:
        asked = _spy_targets(s)
        task = asyncio.ensure_future(s.box.call_tool("express", {"name": "sorry", "intensity": 0.6}))
        await asyncio.sleep(0.9)                    # inside the 1 s pause after the first frame
        await s.body.halt(0xFF)
        r = await task
        n_frames = sum(1 for f in load_data("expressions.json")["expressions"]["sorry"]["frames"]
                       if set(f) - {"ms"})
        sent = [n for n, _p in asked if n == "express sorry"]
        assert len(sent) < n_frames + 1, (sent, r.text)
        assert len(sent) == 1, sent
    finally:
        await s.close()


@sim_test
async def test_no_move_back_when_halted_in_the_last_frame():
    """A halt that lands while sorry's last frame is running: the move back is never sent."""
    s = await _stack_at(None)
    try:
        sent = []
        real = s.body.move_joints
        n_frames = sum(1 for f in load_data("expressions.json")["expressions"]["sorry"]["frames"] if set(f) - {"ms"})

        async def move_joints(targets, **kw):
            sent.append(dict(targets))
            r = await real(targets, **kw)
            if len(sent) == n_frames:              # the last frame has run: a hold arrives now
                await s.body.halt(0xFF)
            return r
        s.body.move_joints = move_joints
        r = await s.box.call_tool("express", {"name": "sorry", "intensity": 0.6})
        assert len(sent) == n_frames, sent
        assert "halted" in r.text.lower() or "held" in r.text.lower(), r.text
    finally:
        await s.close()


def test_generator_keeps_fields():
    doc = json.loads(gen.generate(PERSONA, LIMITS))["expressions"]
    emap = load_data("expression_map.json")["frames"]
    # round 7 (decision 18) adds listening and proud to end_at_start and thinking to end_at_start_express_tool
    # (tests/test_round7_expressions.py); sorry, attention and sleepy are as round 6 made them
    assert emap["end_at_start"] == {"sorry": 600, "listening": 300, "proud": 500}
    assert emap["end_at_start_express_tool"] == {"thinking": 500}
    assert emap["start_from_rest"] == {"attention": ["N1", "N2"], "sleepy": ["N2", "H2"]}
    assert doc["sorry"]["end_at_start_ms"] == 600
    assert doc["attention"]["start_from_rest"] == ["N1", "N2"]
    assert doc["sleepy"]["start_from_rest"] == ["N2", "H2"]
    others = set(doc) - {"sorry", "attention", "sleepy", "listening", "proud", "thinking"}
    assert not any("start_from_rest" in doc[n] or "end_at_start_ms" in doc[n] or "end_at_start_tool_ms" in doc[n]
                   for n in others)
    # the move back counts toward the express tool's maximum, which is not widened
    assert G.expression_duration_s("sorry") == pytest.approx(
        (sum(f["ms"] for f in doc["sorry"]["frames"]) + 600) / 1000.0)
    assert G.expression_duration_s("sorry") <= load_data("tool_defaults.json")["express_tool"]["max_seconds"]


def test_generator_refuses_abs_joint(monkeypatch, tmp_path):
    emap = copy.deepcopy(load_data("expression_map.json"))
    emap["frames"]["start_from_rest"]["sorry"] = ["T1"]          # the tail is played as an absolute angle
    m = tmp_path / "map.json"
    m.write_text(json.dumps(emap))
    monkeypatch.setattr(gen, "MAP", m)
    with pytest.raises(gen.GenError, match="not played as offsets"):
        gen.generate(PERSONA, LIMITS)


def test_generator_counts_the_move_back_in_the_maximum(monkeypatch, tmp_path):
    emap = copy.deepcopy(load_data("expression_map.json"))
    emap["frames"]["end_at_start"]["sorry"] = 6000
    m = tmp_path / "map.json"
    m.write_text(json.dumps(emap))
    monkeypatch.setattr(gen, "MAP", m)
    with pytest.raises(gen.GenError, match="over the express tool"):
        gen.generate(PERSONA, LIMITS)


def test_persona_file_unchanged_by_round6():
    """The authored keyframes stay as they are (spec leaf expression_rules[7]; the frozen r7b record holds its hash)."""
    import hashlib
    stamp = load_data("expressions.json")["generated_from"]
    assert stamp["sha256"] == hashlib.sha256(PERSONA.read_bytes()).hexdigest()
