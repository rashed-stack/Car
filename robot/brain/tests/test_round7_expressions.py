"""Round 7, decision 18 (U3-09 of the round 7 map; ROUND-6-MIND.md section 8 item 5): "listening", "proud" and
"thinking" end where they started when the express tool plays them, so repeated plays no longer add up (before:
the head roll walked to its 18 deg limit, the pitch to 29 deg, and thinking walked the head yaw up to 146 deg and
was then refused by the body). The reflex path of thinking (the pose held while the model works, put back by the
reflex itself) is unchanged. No limit, speed or controller behaviour changes: the move back is an ordinary
move_joints of the joints the gesture played, in 300 to 500 ms, inside the express tool's maximum.

Played on the brain's virtual controller in simulated time, 20 plays each from rest and from turned heads (the 60-play
measurement of the round 7 record is a scratch script; these tests are the short form)."""
import asyncio
import copy
import json

import pytest

from risha_brain.body import gestures as G
from risha_brain.link.codec import ENVELOPE_JOINTS
from risha_brain.paths import load_data
from risha_brain.simtime import sim_test
from simstack import Stack

from test_round6_expressions import H2_RANGE, LIMITS, PERSONA, TOL, _inside, _spy_targets, gen

NAMES = ("listening", "proud", "thinking")
STARTS = {"rest": None, "turned_left_40": (40.0, 0.0), "turned_right_40": (-40.0, 0.0), "look_up_20": (0.0, 20.0),
          "turned_25_down_15": (25.0, -15.0)}
PLAYS = 20


def _pose(s):
    return {j: s.body.state.joints_deg.get(j) or 0.0 for j in ENVELOPE_JOINTS}


async def _at(start, **kw):
    s = await Stack.make(**kw)
    assert (await s.body.posture("stand")).ok
    if STARTS.get(start) if isinstance(start, str) else start:
        look = STARTS[start] if isinstance(start, str) else start
        assert (await s.body.look(*look)).ok
    await asyncio.sleep(0.5)
    return s


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("start", list(STARTS))
@pytest.mark.parametrize("intensity", [0.6, 1.0])
@sim_test
async def test_express_tool_plays_end_where_they_began(name, start, intensity):
    s = await _at(start)
    samples, stop = [], []

    async def sampler():                            # the measured pose every 20 ms of simulated time
        while not stop:
            samples.append(_pose(s))
            await asyncio.sleep(0.02)
    try:
        asked = _spy_targets(s)
        begin = _pose(s)
        task = asyncio.ensure_future(sampler())
        for i in range(PLAYS):
            r = await s.box.call_tool("express", {"name": name, "intensity": intensity})
            assert not r.is_error, (name, start, i, r.text)
            await asyncio.sleep(0.8)
            end = _pose(s)
            assert all(abs(end[j] - begin[j]) <= TOL for j in ENVELOPE_JOINTS), (name, start, i, begin, end)
        stop.append(1)
        await task
        assert asked and len(samples) > PLAYS * 40
        # every measured pose: inside the envelope and the head pitch range. (A forward move asked from a raised
        # head, e.g. proud from a look up of 20 deg, asks for more than 29 deg; the body clamps it into the
        # envelope before it is sent, as it did before round 7. The move back asks for the pose the play began in.)
        for pose in samples:
            assert _inside(pose), (name, start, pose)
            assert H2_RANGE[0] - 0.01 <= pose["H2"] <= H2_RANGE[1] + 0.01, (name, start, pose)
    finally:
        await s.close()


@pytest.mark.parametrize("name", NAMES)
@sim_test
async def test_the_gesture_itself_is_still_played(name):
    """The move back comes after the gesture: the head still tilts (listening), lifts (proud) or turns and tilts
    (thinking) as the persona file says, then returns."""
    want = {"listening": {"H3": 8.0}, "proud": {"H2": 15.0}, "thinking": {"H1": 15.0, "H2": 10.0, "H3": 12.0}}[name]
    s = await _at("rest")
    try:
        asked = _spy_targets(s)
        begin = _pose(s)
        r = await s.box.call_tool("express", {"name": name, "intensity": 1.0})
        assert not r.is_error, r.text
        mine = [p for n, p in asked if n == f"express {name}"]
        assert any(all(abs(p[j] - (begin[j] + v)) <= TOL for j, v in want.items()) for p in mine), (name, mine)
        assert all(abs(mine[-1][j] - begin[j]) <= TOL for j in want), (name, mine[-1])     # the last move: back
    finally:
        await s.close()


@sim_test
async def test_reflex_thinking_holds_the_pose_and_the_reflex_puts_it_back():
    """The reflex path is unchanged: while the model works the thinking pose is held (no move back by the
    gesture), and the reflex puts the head back when the model answers; ten times from a turned head."""
    s = await _at((25.0, -10.0), reflex=True)
    try:
        begin = _pose(s)
        for i in range(10):
            await s.reflex.thinking(True)
            await asyncio.sleep(0.6)
            during = _pose(s)
            assert abs(during["H1"] - (begin["H1"] + 15.0)) <= TOL and abs(during["H3"] - 12.0) <= TOL, (i, during)
            assert abs(during["H2"] - (begin["H2"] + 10.0)) <= TOL, (i, during)
            await asyncio.sleep(2.0)
            assert all(abs(_pose(s)[j] - during[j]) <= TOL for j in ENVELOPE_JOINTS), "the reflex pose was not held"
            await s.reflex.thinking(False)
            await asyncio.sleep(0.6)
            after = _pose(s)
            assert all(abs(after[j] - begin[j]) <= TOL for j in ENVELOPE_JOINTS), (i, begin, after)
    finally:
        await s.close()


def test_the_move_back_counts_toward_the_express_tool_maximum():
    doc = load_data("expressions.json")["expressions"]
    top = load_data("tool_defaults.json")["express_tool"]["max_seconds"]
    assert doc["listening"]["end_at_start_ms"] == 300 and doc["proud"]["end_at_start_ms"] == 500
    assert doc["thinking"]["end_at_start_tool_ms"] == 500 and "end_at_start_ms" not in doc["thinking"]
    for name in NAMES:
        assert G.expression_duration_s(name) <= top
    assert G.expression_duration_s("thinking") == pytest.approx(
        (sum(f["ms"] for f in doc["thinking"]["frames"]) + 500) / 1000.0)
    assert G.expression_duration_s("thinking", "reflex") == pytest.approx(
        sum(f["ms"] for f in doc["thinking"]["frames"]) / 1000.0)


def test_generator_refuses_a_name_on_both_lists(monkeypatch, tmp_path):
    emap = copy.deepcopy(load_data("expression_map.json"))
    emap["frames"]["end_at_start"]["thinking"] = 500
    m = tmp_path / "map.json"
    m.write_text(json.dumps(emap))
    monkeypatch.setattr(gen, "MAP", m)
    with pytest.raises(gen.GenError, match="both"):
        gen.generate(PERSONA, LIMITS)


def test_generated_file_is_the_generators():
    assert gen.generate(PERSONA, LIMITS) == (G.EXPRESSIONS_PATH.read_text(encoding="utf-8")
                                             if hasattr(G, "EXPRESSIONS_PATH") else gen.OUT.read_text(encoding="utf-8"))
