"""Review I-7: every movement clip shipped with a persona skill plays through the brain app (RishaApp and its
ToolBox, as the product builds them) on the controller under test: the C++ host build by default, the
virtual controller with RISHA_INTEGRATION_CONTROLLER=py. One test per shipped clip.

The app is set up as on the robot: the owner's skills folder (~/.claude/skills, here a temporary folder that
holds one skill the owner has not approved) comes first, the shipped persona/skills folder last. Before the
fix the app looked for clips only in the first folder and refused both shipped clips. Nothing here runs on
hardware."""
from __future__ import annotations

import asyncio
import glob
import json
import os

import pytest

from harness.rig import ROBOT
from risha_brain.body import Body
from risha_brain.policy import Policy

SKILLS = os.path.join(ROBOT, "persona", "skills")
CLIPS = sorted(os.path.relpath(p, SKILLS) for p in glob.glob(os.path.join(SKILLS, "*", "moves", "*.json")))


def test_the_persona_ships_clips():
    assert len(CLIPS) >= 2, CLIPS       # agent-concierge/moves/celebrate.json, wind-down/moves/settle.json


def _app(body, tmp_path):
    from risha_brain.app.config import load_config
    from risha_brain.app.session import RishaApp
    user = tmp_path / "claude-skills"                     # stands in for ~/.claude/skills
    (user / "my-own" / "moves").mkdir(parents=True)
    (user / "my-own" / "SKILL.md").write_text("---\nname: my-own\ndescription: not approved\n---\nhi\n")
    (user / "my-own" / "moves" / "wave.json").write_text(json.dumps(
        {"version": 1, "frames": [{"t_ms": 0, "joints": {"T1": 0.2}}]}))
    cfg = load_config(memory_dir=tmp_path / "mem", skills_dirs=[user], state_dir=tmp_path / "state")
    assert cfg.skills_dirs[0] == user and cfg.skills_dirs[-1].name == "skills"    # the product's order
    return RishaApp(body, policy=Policy(body=body), config=cfg)


async def _wait_still(body, timeout=4.0):
    t_end = asyncio.get_running_loop().time() + timeout
    while asyncio.get_running_loop().time() < t_end:
        if body.state.posture in ("sit", "stand") and body.state.joints_deg.get("H2") is not None:
            return True
        await asyncio.sleep(0.02)
    return False


@pytest.mark.asyncio
@pytest.mark.parametrize("clip", CLIPS)
async def test_shipped_clip_plays_through_the_app(host, tmp_path, clip):
    ctl = host("glide")
    body = Body(ctl.url)
    await body.start(timeout=10)
    try:
        app = _app(body, tmp_path)
        assert await _wait_still(body)
        doc = json.load(open(os.path.join(SKILLS, clip)))
        r = await app.toolbox.call_tool("play", {"clip": clip})
        assert not r.is_error, r.text
        assert r.text.startswith(f"Played {doc['name']}"), r.text
        assert f"{len(doc['frames'])} keyframes" in r.text, r.text
        # the last keyframe's joints were reached on the controller (its reported joint angles, 1.5 deg)
        clip_obj = app.toolbox.gestures.check_clip(doc, doc["name"])
        last = {}
        for _, targets in clip_obj.frames:
            last.update(targets)
        await asyncio.sleep(0.3)
        for j, deg in last.items():
            got = body.state.joints_deg[j]
            assert got is not None and abs(got - deg) <= 1.5, (j, got, deg)
        # an owner skill that is not approved is still refused, and so is a folder no listed skill has
        r2 = await app.toolbox.call_tool("play", {"clip": "my-own/moves/wave.json"})
        assert r2.is_error and "no listed skill" in r2.text, r2.text
    finally:
        await body.close()
