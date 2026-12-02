"""The live viewer's server (HTTP, server-sent events, injections) and the replay export, with a fake client."""
import asyncio
import json
import warnings

import pytest

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")

from fake_client import FakeClient  # noqa: E402

from risha_brain.app.stack import make_stack  # noqa: E402
from risha_brain.demo.export import export  # noqa: E402
from risha_brain.demo.server import DemoServer, Recorder  # noqa: E402
from risha_brain.voice.base import ConsoleTTS  # noqa: E402


async def http(port, method, path, body=None, read_events=0):
    r, w = await asyncio.open_connection("127.0.0.1", port)
    data = json.dumps(body).encode() if body is not None else b""
    w.write(f"{method} {path} HTTP/1.1\r\nHost: x\r\nContent-Length: {len(data)}\r\n\r\n".encode() + data)
    await w.drain()
    if read_events:
        await r.readuntil(b"\r\n\r\n")
        items = []
        while len(items) < read_events:
            line = await r.readline()
            if line.startswith(b"data: "):
                items.append(json.loads(line[6:]))
        w.close()
        return items
    raw = await r.read()
    w.close()
    head, _, payload = raw.partition(b"\r\n\r\n")
    return head.split(b"\r\n")[0].decode(), payload


def test_viewer_server_and_replay_export(tmp_path):
    async def main():
        FakeClient.scripts = [[("tool", "body.look", {"target": "angles", "yaw_deg": 20, "pitch_deg": 0}),
                               ("text", "Hello there.")]]
        FakeClient.instances, FakeClient.connect_fails = [], False
        ref = [None]
        s = await make_stack(memory_dir=str(tmp_path / "m"), persona_dir=str(tmp_path / "p"),
                             tts=ConsoleTTS(out=lambda x: None, simulate_time=False),
                             client_factory=FakeClient.factory(ref), connect_model=False, time_of_day="10:30")
        ref[0] = s.app
        await s.app.start()
        rec = Recorder()
        demo = DemoServer(s, port=0, recorder=rec)
        s._demo = demo
        port = await demo.start()
        status, page = await http(port, "GET", "/")
        events = await http(port, "GET", "/events", read_events=3)
        st, _ = await http(port, "POST", "/say", {"text": "hi"})
        for _ in range(200):
            if any(e["kind"] == "turn_end" for e in s.app.events):
                break
            await asyncio.sleep(0.02)
        st2, body = await http(port, "POST", "/inject", {"what": "crest", "value": "half"})
        _, cliff = await http(port, "POST", "/inject", {"what": "cliff"})
        await asyncio.sleep(0.3)
        out = (status, page, events, st, st2, json.loads(body), json.loads(cliff), s.body.devices.crest.position,
               list(rec.items))
        await demo.close()
        await s.close()
        return out
    status, page, events, st, st2, inj, cliff, crest, items = asyncio.run(asyncio.wait_for(main(), 60))
    assert status.endswith("200 OK") and b"<canvas id=\"side\"" in page
    kinds = {e["k"] for e in events}
    assert "w" in kinds and ("s" in kinds or "e" in kinds)
    assert st.endswith("200 OK") and st2.endswith("200 OK")
    assert inj["result"] == "crest half" and crest == "half" and "cliff" in cliff["result"]
    ev = [i.get("kind") for i in items if i["k"] == "e"]
    assert "heard" in ev and "tool_start" in ev and "speech" in ev and "turn_end" in ev
    assert any(i["k"] == "s" and "j" in i for i in items)
    path = tmp_path / "rec.json"
    path.write_text(json.dumps({"meta": {"title": "t"}, "timeline": items}))
    size = export(path, tmp_path / "replay.html")
    html = (tmp_path / "replay.html").read_text()
    assert size < 1_000_000 and "window.RISHA_TIMELINE = {" in html and "<title>Risha Replay</title>" in html
