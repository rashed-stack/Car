"""Review I-7, fixed on 2026-12-04 (review/mind/FIXES-leftovers-integration.md): the movement clips of the
shipped persona skills play through the app.

Cause: RishaApp gave its ToolBox only the first skills folder (~/.claude/skills on the robot); the shipped
persona/skills folder is appended last, so `play` looked for agent-concierge/moves/celebrate.json in the
wrong folder and refused it. Now a clip is looked up in the folder of the listed skill it belongs to. The
prompt's skills list (at most 12) also lists the shipped skills first.

The app is built as on the robot: the owner's skills folder first, persona/skills last, on the virtual
controller. Nothing here runs on hardware."""
import asyncio
import glob
import json
from pathlib import Path

import pytest

pytest.importorskip("claude_agent_sdk")

from risha_brain.app.config import load_config  # noqa: E402
from risha_brain.app.persona import compose_system_prompt, skill_hashes  # noqa: E402
from risha_brain.app.config import ROBOT_DIR  # noqa: E402

SHIPPED = Path(ROBOT_DIR) / "persona" / "skills"
CLIPS = sorted(str(Path(p).relative_to(SHIPPED)) for p in glob.glob(str(SHIPPED / "*" / "moves" / "*.json")))
WAVE = {"version": 1, "name": "wave", "frames": [{"t_ms": 0, "joints": {"T1": 0.2}}, {"t_ms": 300, "joints": {"T1": 0.0}}]}


def _owner_skill(root: Path, name: str, clip: bool = True) -> Path:
    d = root / name
    (d / "moves").mkdir(parents=True)
    (d / "SKILL.md").write_text(f"---\nname: {name}\ndescription: owner skill {name}\n---\nBody.\n")
    if clip:
        (d / "moves" / "wave.json").write_text(json.dumps(WAVE))
    return d


def _approve(state: Path, folders: list[Path]):
    state.mkdir(parents=True, exist_ok=True)
    doc = {"skills": {f.name: {"folder": f.name, "files": skill_hashes(f)} for f in folders}}
    from risha_brain.app import skills as _skills
    _skills.approved_path(state).parent.mkdir(parents=True, exist_ok=True)
    _skills.approved_path(state).write_text(json.dumps(doc))


async def _with_app(tmp_path, fn, approve=()):
    from risha_brain.app.session import RishaApp
    from risha_brain.body import Body
    from risha_brain.policy import Policy
    from risha_brain.virtual_mcu import VirtualMCUServer
    user = tmp_path / "claude-skills"                         # stands in for ~/.claude/skills
    user.mkdir(exist_ok=True)
    _owner_skill(user, "not-approved")
    folders = [_owner_skill(user, n) for n in approve]
    _approve(tmp_path / "state", folders)
    cfg = load_config(memory_dir=tmp_path / "mem", skills_dirs=[user], state_dir=tmp_path / "state")
    assert cfg.skills_dirs == [user, SHIPPED]                 # the robot's order: owner folder first
    srv = VirtualMCUServer(body="glide")
    port = await srv.start_tcp(host="127.0.0.1", port=0)
    body = Body(f"tcp://127.0.0.1:{port}")
    await body.start()
    try:
        app = RishaApp(body, policy=Policy(body=body), config=cfg)
        return await fn(app)
    finally:
        await body.close()
        await srv.close()


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, 60))


def test_i7_the_persona_ships_two_clips():
    assert CLIPS == ["agent-concierge/moves/celebrate.json", "wind-down/moves/settle.json"]


@pytest.mark.parametrize("clip", CLIPS)
def test_i7_shipped_clip_plays_through_the_app(tmp_path, clip):
    doc = json.loads((SHIPPED / clip).read_text())

    async def fn(app):
        return await app.toolbox.call_tool("play", {"clip": clip})
    r = run(_with_app(tmp_path, fn))
    assert not r.is_error, r.text
    assert r.text.startswith(f"Played {doc['name']}") and f"{len(doc['frames'])} keyframes" in r.text, r.text


def test_i7_approved_owner_clip_plays_and_unapproved_or_unknown_is_refused(tmp_path):
    async def fn(app):
        return [await app.toolbox.call_tool("play", {"clip": c}) for c in
                ("mine/moves/wave.json", "not-approved/moves/wave.json", "nobody/moves/wave.json",
                 "../claude-skills/mine/moves/wave.json", "/etc/passwd", "wind-down/moves/nope.json")]
    ok, unapproved, unknown, dotdot, absolute, missing = run(_with_app(tmp_path, fn, approve=["mine"]))
    assert not ok.is_error and ok.text.startswith("Played wave"), ok.text
    assert unapproved.is_error and "no listed skill" in unapproved.text, unapproved.text
    assert unknown.is_error and "no listed skill" in unknown.text, unknown.text
    assert dotdot.is_error and "relative and inside a skill folder" in dotdot.text, dotdot.text
    assert absolute.is_error and "relative and inside a skill folder" in absolute.text, absolute.text
    assert missing.is_error and "no such clip" in missing.text, missing.text


def test_i7_shipped_skills_stay_in_the_prompt_when_the_owner_has_many_skills(tmp_path):
    from risha_brain.app.session import RishaApp
    from risha_brain.body import Body
    from risha_brain.policy import Policy
    user = tmp_path / "claude-skills"
    folders = [_owner_skill(user, f"aaa-owner-{i:02d}", clip=False) for i in range(14)]
    _approve(tmp_path / "state", folders)
    cfg = load_config(memory_dir=tmp_path / "mem", skills_dirs=[user], state_dir=tmp_path / "state")
    body = Body("tcp://127.0.0.1:9")                          # never started: only the prompt is built
    app = RishaApp(body, policy=Policy(body=body), config=cfg)
    shipped = sorted(p.name for p in SHIPPED.iterdir() if (p / "SKILL.md").is_file())
    names = [s.name for s in app.persona.skills]
    assert names[:len(shipped)] == shipped and len(names) == 14 + len(shipped)   # shipped first, owner's kept
    prompt = compose_system_prompt(app.persona)
    for name in shipped:
        assert f"{name} (" in prompt, name
