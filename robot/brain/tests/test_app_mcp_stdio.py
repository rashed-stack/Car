"""Owner-mode stdio MCP server, driven by the mcp package's own stdio client (a real subprocess)."""
import asyncio
import os
import sys
from pathlib import Path

import pytest

mcp = pytest.importorskip("mcp")
from mcp import ClientSession, StdioServerParameters  # noqa: E402
from mcp.client.stdio import stdio_client  # noqa: E402

BRAIN = Path(__file__).resolve().parents[1]


async def _session_run(tmp_path):
    params = StdioServerParameters(command=sys.executable, args=["-m", "risha_brain.mcp_stdio", "--virtual",
                                                                 "--audit", str(tmp_path / "audit.jsonl")],
                                   cwd=str(BRAIN), env={**os.environ, "PYTHONPATH": str(BRAIN)})
    out = {}
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = (await s.list_tools()).tools
            out["names"] = [t.name for t in tools]
            out["meta"] = [(t.meta or {}).get("anthropic/alwaysLoad") for t in tools]
            out["status"] = await s.call_tool("status", {})
            out["posture"] = await s.call_tool("posture", {"pose": "stand"})
            out["go"] = await s.call_tool("go", {"distance_cm": 500})
            out["see"] = await s.call_tool("see", {"mode": "glance"})
            out["bad"] = await s.call_tool("express", {"name": "moonwalk"})
            out["stop"] = await s.call_tool("stop", {})
    return out


def _err(res):
    return bool(getattr(res, "is_error", None) if hasattr(res, "is_error") else getattr(res, "isError", False))


def _text(res):
    return " ".join(c.text for c in res.content if getattr(c, "type", "") == "text")


def test_stdio_server_lists_and_calls(tmp_path):
    out = asyncio.run(asyncio.wait_for(_session_run(tmp_path), 60))
    assert len(out["names"]) == 16 and out["names"][0] == "look" and "stop" in out["names"]
    assert all(m is True for m in out["meta"])
    assert "Mode: owner" in _text(out["status"]) and not _err(out["status"])
    assert "stand" in _text(out["posture"]) and not _err(out["posture"])
    go = _text(out["go"])
    assert "100 cm" in go or "clamped" in go.lower() or "edge" in go.lower(), go     # 5 m is clamped to the cap
    # every owner-mode session is announced as remote; the camera stays off until a person at the robot
    # enables it (review B12/S1)
    assert _err(out["see"]) and "until a person at the robot enables it" in _text(out["see"])
    assert "remote session" in _text(out["status"])
    assert not _err(out["stop"])
    assert _err(out["bad"])
    audit = (tmp_path / "audit.jsonl").read_text()
    assert '"tool": "mcp__body__go"' in audit or "mcp__body__go" in audit


def test_owner_mode_discloses_and_never_opens_the_serial_port(tmp_path):
    """Review B12/S18: owner mode announces itself as a remote session (spoken line, violet eyes ring and
    violet light) before any tool but stop and status runs, and refuses a serial controller path."""
    from risha_brain.mcp_stdio import BodyToolServer
    with pytest.raises(ValueError):
        BodyToolServer("/dev/ttyACM0", audit_path=str(tmp_path / "a.jsonl"))

    async def main():
        bts = BodyToolServer(virtual=True, audit_path=str(tmp_path / "a.jsonl"))
        await bts.ensure_body()
        out = (bts.policy.remote_active, bts.policy.remote_disclosed, bts.body.devices.eyes.remote_ring,
               [x["text"] for x in bts.body.devices.speaker.spoken], bts.body.lights_log[-1]["colour"],
               (await bts.box.call_tool("light", {"pattern": "off", "colour": "teal"})).is_error)
        await bts.close()
        return out
    active, disclosed, ring, spoken, colour, light_refused = asyncio.run(asyncio.wait_for(main(), 30))
    assert active and disclosed and ring and colour == "VIOLET" and light_refused
    assert any("Remote session from the owner" in t for t in spoken)


def test_owner_at_the_robot_console_is_not_a_remote_session(tmp_path):
    """--local-console: no announcement, no violet, see allowed (the owner sits at the robot)."""
    from risha_brain.mcp_stdio import BodyToolServer

    async def main():
        bts = BodyToolServer(virtual=True, audit_path=str(tmp_path / "a.jsonl"), local_console=True)
        await bts.ensure_body()
        out = (bts.policy.remote_active, [x["text"] for x in bts.body.devices.speaker.spoken],
               (await bts.box.call_tool("see", {"mode": "glance"})).is_error)
        await bts.close()
        return out
    active, spoken, see_refused = asyncio.run(asyncio.wait_for(main(), 30))
    assert not active and not any("Remote session" in t for t in spoken) and not see_refused
