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
    # holds the crown after the announcement (review B12/S1, revision C Q18)
    assert _err(out["see"]) and "until a person at the robot holds my crown" in _text(out["see"])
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


def test_owner_at_the_robot_console_is_a_remote_session_too(tmp_path):
    """Revision C (Q18): --local-console is gone. A session started at the robot is announced like any other,
    and the camera stays off until a person at the robot holds the crown after the announcement. Rewritten
    from the revision B test, which expected no announcement and see allowed with --local-console."""
    from risha_brain.mcp_stdio import BodyToolServer

    async def main():
        bts = BodyToolServer(virtual=True, audit_path=str(tmp_path / "a.jsonl"))
        await bts.ensure_body()
        for _ in range(100):
            if bts.policy.remote_disclosed:
                break
            await asyncio.sleep(0.05)
        before = (await bts.box.call_tool("see", {"mode": "glance"})).is_error
        allowed = bts.policy.enable_remote_camera(hold_s=1.2)
        after = (await bts.box.call_tool("see", {"mode": "glance"})).is_error
        out = (bts.policy.remote_active, [x["text"] for x in bts.body.devices.speaker.spoken], before, allowed,
               after, [x["name"] for x in bts.body.devices.speaker.sounds])
        await bts.close()
        return out
    active, spoken, before, allowed, after, sounds = asyncio.run(asyncio.wait_for(main(), 30))
    assert active and any("Remote session" in t for t in spoken)
    assert before and allowed and not after and "shutter" in sounds
    with pytest.raises(TypeError):
        BodyToolServer(virtual=True, local_console=True)


def test_stdio_server_tidies_its_audit_log_to_the_app_figure(tmp_path):
    """CHECK-MIND M4: the owner-mode server's audit log keeps app_defaults.json's audit_retention_days and is
    tidied to it at start (it kept the old 90-day default and was never tidied)."""
    import datetime as dt
    import json
    import time
    from risha_brain.paths import load_data
    days = load_data("app_defaults.json")["audit_retention_days"]
    with open(tmp_path / "audit.jsonl", "w") as f:
        for a in (days + 1, days - 1):
            ts = dt.datetime.fromtimestamp(time.time() - a * 86400, dt.timezone.utc).isoformat(timespec="milliseconds")
            f.write(json.dumps({"ts": ts, "kind": f"age_{a}"}) + "\n")
    asyncio.run(asyncio.wait_for(_session_run(tmp_path), 60))
    audit = (tmp_path / "audit.jsonl").read_text()
    assert "age_%d" % (days + 1) not in audit and "age_%d" % (days - 1) in audit and "mcp__body__go" in audit


def test_stdio_server_tidies_its_audit_log_once_a_day_while_running(tmp_path, monkeypatch):
    """CHECK-MIND M104: the owner-mode server, which may run for weeks, applies the audit figure once a day while it
    runs (its retention loop asks the log every RETENTION_CHECK_S; here 0.02 s and the log's clock two days on)."""
    import datetime as dt
    import json
    import time
    from risha_brain import mcp_stdio
    from risha_brain.paths import load_data
    days = load_data("app_defaults.json")["audit_retention_days"]
    monkeypatch.setattr(mcp_stdio, "RETENTION_CHECK_S", 0.02)
    path = tmp_path / "audit.jsonl"

    async def run():
        bts = mcp_stdio.BodyToolServer(virtual=True, audit_path=str(path))
        try:
            await bts.ensure_body()
            audit, tidies = bts.policy.audit, []                 # CHECK-MIND M303: "once a day" is counted
            tidy = audit.tidy

            def counted():
                tidies.append(1)
                return tidy()
            audit.tidy = counted
            ts = dt.datetime.fromtimestamp(time.time() - (days - 1) * 86400, dt.timezone.utc)
            with open(path, "a") as f:
                f.write(json.dumps({"ts": ts.isoformat(timespec="milliseconds"), "kind": "age_x"}) + "\n")
            await asyncio.sleep(0.2)                             # about 10 checks, all within the day
            kept, n_before = "age_x" in path.read_text(), len(tidies)   # not due yet: kept, no tidy
            audit._clock = lambda: time.time() + 2 * 86400
            await asyncio.sleep(0.2)                             # about 10 more checks: due once
            n_day = len(tidies)
            audit._clock = lambda: time.time() + 2 * 86400 + 2 * 3600   # CHECK-MIND M402: two hours on, same day
            await asyncio.sleep(0.2)
            return kept, "age_x" in path.read_text(), n_before, n_day, len(tidies)
        finally:
            await bts.close()
    kept, still, n_before, n_after, n_later = asyncio.run(asyncio.wait_for(run(), 60))
    assert kept and not still
    assert (n_before, n_after) == (0, 1), (n_before, n_after)
    assert n_later == 1, n_later                                 # once a day, not once an hour


def test_stdio_server_starts_and_keeps_its_daily_tidy_with_a_torn_audit_line(tmp_path, monkeypatch):
    """CHECK-MIND M201: a torn last line in the owner-mode server's audit log (a power cut during the append)
    neither stops the server's start nor ends its retention loop; both tidies drop the line."""
    import datetime as dt
    import json
    import time
    from risha_brain import mcp_stdio
    monkeypatch.setattr(mcp_stdio, "RETENTION_CHECK_S", 0.02)
    path = tmp_path / "audit.jsonl"

    def torn():
        ts = dt.datetime.fromtimestamp(time.time(), dt.timezone.utc).isoformat(timespec="milliseconds")
        raw = json.dumps({"ts": ts, "kind": "torn", "text": "Gr\u00fc\u00df"}, ensure_ascii=False).encode()
        with open(path, "ab") as f:
            f.write(raw[: raw.index("\u00fc".encode()) + 1])

    async def run():
        torn()
        bts = mcp_stdio.BodyToolServer(virtual=True, audit_path=str(path))
        try:
            await bts.ensure_body()                              # started
            first = b'"torn"' not in path.read_bytes()
            with open(path, "ab") as f:
                f.write(b"\n")
            torn()
            bts.policy.audit._clock = lambda: time.time() + 2 * 86400
            await asyncio.sleep(0.2)
            return first, b'"torn"' not in path.read_bytes(), not bts._tidy_task.done()
        finally:
            await bts.close()
    assert asyncio.run(asyncio.wait_for(run(), 60)) == (True, True, True)


def test_stdio_server_survives_a_tidy_that_raises_value_error(tmp_path, monkeypatch):
    """CHECK-MIND M201, the callers: whatever bad file makes the audit tidy raise ValueError, the owner-mode server
    still starts and its retention loop keeps running after a due tidy fails."""
    import time
    from risha_brain import mcp_stdio
    from risha_brain.policy import AuditLog
    calls = []

    def bad(self):
        calls.append(1)
        raise ValueError("bad file")
    monkeypatch.setattr(AuditLog, "tidy", bad)
    monkeypatch.setattr(mcp_stdio, "RETENTION_CHECK_S", 0.02)

    async def run():
        bts = mcp_stdio.BodyToolServer(virtual=True, audit_path=str(tmp_path / "audit.jsonl"))
        try:
            await bts.ensure_body()                              # started although the start tidy raised
            bts.policy.audit._clock = lambda: time.time() + 2 * 86400
            await asyncio.sleep(0.2)
            return len(calls), not bts._tidy_task.done()
        finally:
            await bts.close()
    n, alive = asyncio.run(asyncio.wait_for(run(), 60))
    assert n >= 2 and alive, (n, alive)
