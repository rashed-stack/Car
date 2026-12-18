"""Revision C, Q19/Q23: the brain plays persona/expressions.json, the one authored copy, through a generated
copy (scripts/gen_expressions.py; the brain's mapping choices are in risha_brain/data/expression_map.json).
Figures are read from the persona file and limits.json, never typed here."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

from risha_brain.paths import load_data, load_limits
from risha_brain.simtime import sim_test
from simstack import Stack

BRAIN = Path(__file__).resolve().parent.parent
PERSONA = BRAIN.parent / "persona" / "expressions.json"
LIMITS = BRAIN.parent / "protocol" / "limits.json"
OUT = BRAIN / "risha_brain" / "data" / "expressions.json"

_spec = importlib.util.spec_from_file_location("gen_expressions", BRAIN / "scripts" / "gen_expressions.py")
gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen)

L = load_limits()
REST = {j: L["poses"]["neck_rest_cdeg"][L["joint_order"].index(j)] / 100.0 for j in ("N1", "N2", "H1", "H2", "H3", "T1")}


def _persona():
    return json.loads(PERSONA.read_text(encoding="utf-8"))


def _persona_state(p, name):
    ref = p["express_tool_map"][name]
    if ref.startswith("gesture:"):
        return p["gestures"][ref.split(":", 1)[1]]
    return next(s for s in p["states"] if s["id"] == ref)


def test_brain_expressions_are_the_generated_copy_of_the_persona_file():
    """Byte for byte: the file the brain loads is what the generator makes from today's persona file."""
    assert OUT.read_text(encoding="utf-8") == gen.generate(PERSONA, LIMITS)
    stamp = load_data("expressions.json")["generated_from"]
    assert stamp["sha256"] == hashlib.sha256(PERSONA.read_bytes()).hexdigest()
    assert gen.main(["--check"]) == 0


def test_every_persona_pose_is_reached_by_the_brain_frames():
    """Independent replay: from rest at intensity 1, the brain frames reach every pose of the persona state, in
    order and at the persona's times (holds become pauses; holds at the end, and after the first hold of a
    state the reflex layer holds itself, are not played)."""
    p = _persona()
    until_hold = load_data("expression_map.json")["frames"]["play_until_first_hold"]
    for brain in (load_data("expressions.json")["expressions"], json.loads(gen.generate(PERSONA, LIMITS))["expressions"]):
        assert set(brain) == set(p["express_tool_map"])
        _replay_matches(p, brain, until_hold)


def _replay_matches(p, brain, until_hold):
    for name, b in brain.items():
        st = _persona_state(p, name)
        # persona poses after each frame (absolute), with the time
        pose, want, t_prev = dict(REST), [], 0
        for f in st.get("frames", []):
            new = dict(pose, **f.get("joints", {}))
            if new == pose and name in until_hold:
                break
            want.append((f["t_ms"] - t_prev, new))
            pose, t_prev = new, f["t_ms"]
        while want and (len(want) == 1 and want[0][1] == REST or len(want) > 1 and want[-1][1] == want[-2][1]):
            want.pop()
        # brain replay from rest
        pose, got = dict(REST), []
        for f in b["frames"]:
            pose = dict(pose)
            for j, off in f.get("rel", {}).items():
                pose[j] = REST[j] + off
            for j, deg in f.get("abs", {}).items():
                pose[j] = deg
            got.append((f["ms"], pose))
        assert len(got) == len(want), name
        for (ms_b, pb), (ms_p, pp) in zip(got, want):
            assert ms_b == ms_p, name
            assert all(abs(pb[j] - pp[j]) < 1e-6 for j in REST), (name, pb, pp)


def test_working_looks_down_to_the_persona_figures():
    """Q19 option (a): working keeps the persona's H2 frames (-25 / -28 at revision C); every brain H2 target
    lies inside the head pitch range of limits.json."""
    p, b = _persona(), load_data("expressions.json")["expressions"]["working"]
    persona_h2 = [f["joints"]["H2"] for f in _persona_state(p, "working")["frames"] if "H2" in f["joints"]]
    brain_h2 = [f["abs"]["H2"] for f in b["frames"] if "H2" in f.get("abs", {})]
    moves = [v for i, v in enumerate(persona_h2) if i == 0 or v != persona_h2[i - 1]]     # a hold is a pause
    assert brain_h2 == moves and min(brain_h2) == min(persona_h2)
    j = L["joints"][L["joint_order"].index("H2")]
    assert all(j["min_cdeg"] / 100.0 <= v <= j["max_cdeg"] / 100.0 for v in brain_h2)


def test_spoken_cues_play_no_sound_and_lights_follow_the_persona():
    p, brain = _persona(), load_data("expressions.json")["expressions"]
    for name, b in brain.items():
        st = _persona_state(p, name)
        cue = (st.get("sound") or "").split(",")[0].strip()
        if not cue or cue.startswith("voice"):
            assert b["sound"] is None, name
        else:
            assert b["sound"] == load_data("expression_map.json")["sounds"][cue], name
        light = st.get("light") or {}
        if light.get("pattern") in (None, "off"):
            assert b["light"] is None, name
        else:
            assert b["light"][:3] == [light["pattern"].upper(), light["colour"].upper(), light["brightness_pct"]], name


def test_the_generator_refuses_a_state_longer_than_the_express_tool_allows(tmp_path):
    p = _persona()
    max_ms = load_data("tool_defaults.json")["express_tool"]["max_seconds"] * 1000
    st = _persona_state(p, "working")
    st["frames"].append({"t_ms": max_ms + 500, "joints": {"H2": -28}})
    bad = tmp_path / "expressions.json"
    bad.write_text(json.dumps(p))
    with pytest.raises(gen.GenError, match="over the express tool"):
        gen.generate(bad, LIMITS)
    assert gen.main(["--persona", str(bad), "--out", str(tmp_path / "out.json")]) == 2


def test_a_changed_persona_file_fails_the_check(tmp_path):
    p = copy.deepcopy(_persona())
    _persona_state(p, "yes")["frames"][0]["joints"]["H2"] -= 1
    changed = tmp_path / "expressions.json"
    changed.write_text(json.dumps(p))
    assert gen.main(["--check", "--persona", str(changed)]) == 1


@sim_test
async def test_the_express_tool_plays_the_generated_working_frames():
    s = await Stack.make()
    await s.body.posture("stand")
    r = await s.box.call_tool("express", {"name": "working", "intensity": 1.0})
    assert not r.is_error
    last = {}
    for f in load_data("expressions.json")["expressions"]["working"]["frames"]:
        last.update(f.get("abs", {}))
    j = s.body.state.joints_deg
    assert j["H1"] == pytest.approx(last["H1"], abs=0.5) and j["H2"] == pytest.approx(last["H2"], abs=0.5)
    await s.close()
