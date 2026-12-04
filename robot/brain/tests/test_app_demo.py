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


async def http(port, method, path, body=None, read_events=0, *, token=None, host=None, ctype="application/json",
               origin=None):
    r, w = await asyncio.open_connection("127.0.0.1", port)
    data = json.dumps(body).encode() if body is not None else b""
    extra = f"X-Risha-Token: {token}\r\n" if token else ""
    extra += f"Content-Type: {ctype}\r\n" if ctype and method == "POST" else ""
    extra += f"Origin: {origin}\r\n" if origin else ""
    w.write(f"{method} {path} HTTP/1.1\r\nHost: {host or f'127.0.0.1:{port}'}\r\n{extra}"
            f"Content-Length: {len(data)}\r\n\r\n".encode() + data)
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
        tok = demo.token
        status, page = await http(port, "GET", f"/?t={tok}")
        events = await http(port, "GET", f"/events?t={tok}", read_events=3)
        st, _ = await http(port, "POST", "/say", {"text": "hi"}, token=tok)
        for _ in range(200):
            if any(e["kind"] == "turn_end" for e in s.app.events):
                break
            await asyncio.sleep(0.02)
        st2, body = await http(port, "POST", "/inject", {"what": "crest", "value": "half"}, token=tok)
        _, cliff = await http(port, "POST", "/inject", {"what": "cliff"}, token=tok)
        await asyncio.sleep(0.3)
        out = (status, page, events, st, st2, json.loads(body), json.loads(cliff), s.body.devices.crest.position,
               list(rec.items))
        await demo.close()
        await s.close()
        return out
    status, page, events, st, st2, inj, cliff, crest, items = asyncio.run(asyncio.wait_for(main(), 60))
    assert status.endswith("200 OK") and b"<canvas id=\"side\"" in page and b'name="risha-token"' in page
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


def test_viewer_refuses_cross_site_and_tokenless_requests(tmp_path):
    """Review B13/S9: a page on another site, a request without the token, a rebinding Host or a
    text/plain POST cannot unlock the owner, change the crest or speak; loopback only."""
    async def main():
        FakeClient.scripts, FakeClient.instances, FakeClient.connect_fails = [], [], False
        ref = [None]
        s = await make_stack(memory_dir=str(tmp_path / "m"), persona_dir=str(tmp_path / "p"),
                             tts=ConsoleTTS(out=lambda x: None, simulate_time=False),
                             client_factory=FakeClient.factory(ref), connect_model=False, time_of_day="10:30")
        ref[0] = s.app
        await s.app.start()
        demo = DemoServer(s, port=0)
        port = await demo.start()
        tok = demo.token
        unlock = {"what": "unlock"}
        out = {
            "no_token": await http(port, "POST", "/inject", unlock),
            "text_plain_foreign_origin": await http(port, "POST", "/inject", unlock, token=tok, ctype="text/plain",
                                                    origin="http://evil.example"),
            "foreign_origin": await http(port, "POST", "/inject", unlock, token=tok, origin="http://evil.example"),
            "rebinding_host": await http(port, "POST", "/inject", unlock, token=tok, host=f"evil.example:{port}"),
            "wrong_token": await http(port, "POST", "/inject", {"what": "crest", "value": "flat"}, token="x" * 24),
            "say_no_token": await http(port, "POST", "/say", {"text": "hello"}),
            "page_no_token": await http(port, "GET", "/"),
            "events_no_token": await http(port, "GET", "/events"),
        }
        role, crest, heard = s.policy.role, s.body.devices.crest.position, [e for e in s.app.events if e["kind"] == "heard"]
        ok = await http(port, "POST", "/inject", unlock, token=tok, origin=f"http://127.0.0.1:{port}")
        role_after = s.policy.role
        await demo.close()
        await s.close()
        try:
            DemoServer(s, host="0.0.0.0", port=0)
            exposed = True
        except ValueError:
            exposed = False
        return out, role, crest, heard, ok, role_after, exposed
    out, role, crest, heard, ok, role_after, exposed = asyncio.run(asyncio.wait_for(main(), 60))
    for k, (status, _body) in out.items():
        assert status.endswith("403 Forbidden"), (k, status)
    assert role == "guest" and crest == "up" and heard == []
    assert ok[0].endswith("200 OK") and role_after == "owner" and not exposed
