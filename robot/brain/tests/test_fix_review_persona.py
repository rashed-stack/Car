"""Review fixes owned by the persona package that touch the brain (review/mind findings I-3 and S21).

I-3: the application's system prompt and its `skill` tool are built by persona.compose_system_prompt and
persona.read_skill, which the persona evaluation also calls, so the evaluation measures the prompt the
product sends. S21: the `see` tool must not promise that photos leave history in owner mode, where Claude
Code keeps them.
"""
import asyncio
import json

import pytest

from risha_brain.simtime import sim_test
from simstack import Stack

pytest.importorskip("claude_agent_sdk")

from fake_client import FakeClient  # noqa: E402

from risha_brain.app.persona import SKILL_TOOL, compose_system_prompt, read_skill  # noqa: E402
from risha_brain.app.stack import make_stack  # noqa: E402
from risha_brain.app.config import ROBOT_DIR  # noqa: E402


def test_i3_session_prompt_and_skill_tool_come_from_the_shared_functions(tmp_path):
    persona_dir = ROBOT_DIR / "persona"
    if not (persona_dir / "system_prompt.md").is_file():
        pytest.skip("persona package not present")

    async def go():
        s = await make_stack(memory_dir=str(tmp_path / "mem"), persona_dir=str(persona_dir), skills_dirs=[],
                             state_dir=str(tmp_path / "state"), connect_model=False,
                             client_factory=FakeClient.factory([None]))
        try:
            s.app.memory.remember("places", "the pad is at the left back corner of the desk")
            s.app._recap = ["owner: hello", "risha: hi"]
            mem = s.app.memory.excerpt(s.app.config.defaults["memory_prompt_chars"],
                                       files=s.app.config.defaults.get("memory_prompt_files"))
            assert s.app.system_prompt() == compose_system_prompt(s.app.persona, mem, s.app._recap)
            assert "left back corner" in s.app.system_prompt() and "Recent conversation" in s.app.system_prompt()
            name = s.app.persona.skills[0].name
            s.app.policy.unlock_owner("local_page")      # round 4: a closed skill is the owner's
            out = await s.app._skill_tool({"name": name})
            assert out["content"][0]["text"] == read_skill(s.app.persona, name)[0] and not out["is_error"]
            assert (await s.app._skill_tool({"name": "nope"}))["is_error"]
        finally:
            await s.close()
    asyncio.run(asyncio.wait_for(go(), 60))
    assert SKILL_TOOL[0] == "skill" and SKILL_TOOL[2]["required"] == ["name"]


@sim_test
async def test_s21_see_text_follows_the_mode():
    s = await Stack.make(policy=True)
    try:
        r = await s.box.call_tool("see", {"mode": "glance"})
        assert not r.is_error and "dropped from history after this turn" in r.text
        s.policy.mode = "owner"
        r = await s.box.call_tool("see", {"mode": "glance"})
        assert not r.is_error and "stays in this session's history" in r.text and "dropped" not in r.text
    finally:
        await s.close()
    assert json.dumps({"ok": True})
