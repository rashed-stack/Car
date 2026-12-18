"""The 16 body tools: generated definitions, every tool valid and invalid, both front ends."""
import asyncio
import json

import jsonschema
import pytest

from risha_brain.paths import load_spec
from risha_brain.simtime import sim_test
from risha_brain.tools import MCP_TOOL_NAMES, SPEC_BY_NAME, SPECS, TOOL_NAMES, build_body_server, validate_args, ToolRefusal
from risha_brain.virtual_mcu import World
from simstack import Stack

SPEC_TOOLS = load_spec()["body_tools"]


# ------------------------------------------------------------- definitions

def test_names_descriptions_and_schemas_come_from_the_spec():
    assert TOOL_NAMES == tuple(t["name"] for t in SPEC_TOOLS) and len(TOOL_NAMES) == 16
    assert MCP_TOOL_NAMES[0] == "mcp__body__look" and len(set(MCP_TOOL_NAMES)) == 16
    for t, s in zip(SPEC_TOOLS, SPECS):
        assert s.description == f"{t['description']}. {t['limits']}"
        assert list(s.input_schema["properties"]) == list(t["args"])
        jsonschema.Draft202012Validator.check_schema(s.input_schema)
        assert s.input_schema["additionalProperties"] is False
        for arg, text in t["args"].items():
            assert s.input_schema["properties"][arg]["description"]
    look = SPEC_BY_NAME["look"]
    assert look.rules["yaw_deg"] == {"kind": "number", "min": -148.0, "max": 148.0}    # revision C: the envelope's yaw (Q23)
    assert SPEC_BY_NAME["knock"].rules["taps"] == {"kind": "integer", "min": 1, "max": 5}
    assert SPEC_BY_NAME["say"].rules["text"]["max_len"] == 600
    assert SPEC_BY_NAME["see"].rules["mode"]["choices"] == ["glance", "detail"]
    assert len(SPEC_BY_NAME["light"].rules["pattern"]["choices"]) == 11          # ten named patterns and off
    assert "violet" not in SPEC_BY_NAME["light"].rules["colour"]["choices"]
    assert SPEC_BY_NAME["posture"].required == ("pose",) and SPEC_BY_NAME["go"].required == ()


@pytest.mark.parametrize("name,args,why", [
    ("look", {"yaw": 3}, "unknown argument"), ("look", {"target": "moon"}, "must be one of"),
    ("look", {"yaw_deg": "left"}, "must be a number"), ("look", {"yaw_deg": float("nan")}, "must be a number"),
    ("look", {"target": "place:"}, "must be one of"), ("express", {}, "needs 'name'"),
    ("express", {"name": "rage"}, "must be one of"), ("posture", {"pose": "fly"}, "must be one of"),
    ("go", {"pace": "sprint"}, "must be one of"), ("go_to", {"target": "kitchen"}, "must be one of"),
    ("knock", {"taps": True}, "must be a number"), ("play", {}, "needs 'clip'"), ("see", {"mode": "zoom"}, "must be one of"),
    ("say", {"text": "x" * 601}, "601 characters; the limit is 600"), ("say", {"text": 5}, "must be text"),
    ("light", {"pattern": "solid", "colour": "violet"}, "must be one of"), ("show", {"kind": "qr", "payload": "x" * 121}, "limit is 120"),
    ("task", {"state": "start", "label": "y" * 41}, "limit is 40"), ("places", {"op": "burn"}, "must be one of"),
    ("status", {"verbose": True}, "unknown argument"), ("fly", {}, "no body tool"), ("go", [1, 2], "must be an object"),
])
def test_bad_arguments_are_refused_with_a_plain_reason(name, args, why):
    with pytest.raises(ToolRefusal) as e:
        validate_args(name, args)
    assert why in str(e.value)


def test_defaults_come_from_the_spec_body_tools_defaults():
    """Revision B: design/spec.json body_tools_defaults gives the argument defaults (express intensity
    0.6, knock 2 taps, go pace normal, look angles 0 0); light patterns are the spec's ten names and off."""
    want = load_spec()["body_tools_defaults"]
    for tool, args in want.items():
        if isinstance(args, dict):
            assert {k: SPEC_BY_NAME[tool].defaults[k] for k in args} == args, tool
            assert validate_args(tool, {} if tool != "express" else {"name": "joy"})[0] == \
                dict(validate_args(tool, {} if tool != "express" else {"name": "joy"})[0], **args)
    assert SPEC_BY_NAME["light"].rules["pattern"]["choices"] == [
        "solid", "level_bar", "travel", "fill", "ripple", "flicker", "blink", "pulse", "rear_bar", "slow_pulse", "off"]


def test_spec_tool_defaults_win_over_the_package_file(monkeypatch):
    """The spec's defaults are read, not copied: a different spec default gives a different tool default."""
    import copy
    from risha_brain.tools import schema
    spec = copy.deepcopy(load_spec())
    spec["body_tools_defaults"] = dict(spec["body_tools_defaults"], express={"intensity": 0.3}, knock={"taps": 3})
    monkeypatch.setattr(schema, "load_spec", lambda: spec)
    by = {s.name: s for s in schema.build_specs()}
    assert by["express"].defaults["intensity"] == 0.3 and by["knock"].defaults["taps"] == 3


def test_numbers_are_clamped_and_defaults_filled():
    clean, notes = validate_args("go", {"distance_cm": 500, "turn_deg": "-270"})
    assert clean == {"distance_cm": 100.0, "turn_deg": -180.0, "pace": "normal"} and len(notes) == 2
    assert validate_args("knock", {"taps": 2.6}) == ({"taps": 3}, [])
    assert validate_args("express", {"name": "Joy", "intensity": 3})[0] == {"name": "joy", "intensity": 1.0}
    assert validate_args("go_to", {"target": "Place: Desk Lamp"})[0] == {"target": "place:Desk Lamp"}


# ------------------------------------------------------------------- tools

@sim_test
async def test_look():
    s = await Stack.make()
    call = s.box.call_tool
    r = await call("look", {"yaw_deg": 30, "pitch_deg": -10})
    assert not r.is_error and r.text == "Looking at yaw 30, pitch -10." and s.body.state.joints_deg["H1"] == 30
    r = await call("look", {"yaw_deg": 400})
    assert not r.is_error and "used 148" in r.text and s.body.state.joints_deg["H1"] == 148     # revision C: yaw_deg -148..148
    assert (await call("look", {"target": "sound"})).text == "I have not heard a voice to look toward."
    s.body.devices.microphones.set_voice(-40, 1.5)
    r = await call("look", {"target": "sound"})
    assert "40 deg to my right" in r.text and s.body.state.joints_deg["H1"] == -40
    assert (await call("look", {"target": "person"})).text == "No person in view."
    s.body.devices.vision.set_person(25, 1.0)
    assert "the person, 25 deg to my left" in (await call("look", {"target": "person"})).text
    s.body.devices.crest.set("half")
    assert (await call("look", {"target": "person"})).text == "Shutter closed, so I cannot see people."
    s.body.devices.crest.set("flat")
    assert (await call("look", {"target": "sound"})).text == "Microphones off."
    assert "do not know a place" in (await call("look", {"target": "place:sofa"})).text
    s.body.devices.places.name_here("window", 0, 1000, 0)
    assert "window, 90 deg to my left" in (await call("look", {"target": "place:window"})).text
    await s.close()


@sim_test
async def test_express_all_thirteen_states_within_six_seconds():
    s = await Stack.make()
    names = SPEC_BY_NAME["express"].rules["name"]["choices"]
    assert len(names) == 13
    state_map = next(t for t in SPEC_TOOLS if t["name"] == "express")["state_map"]
    assert set(names) <= set(state_map)                        # every name has an expression state
    for name in names:
        t0 = s.now()
        r = await s.box.call_tool("express", {"name": name})
        assert not r.is_error and r.text.startswith(f"Showed {name} (eyes "), r.text
        assert r.data["state"] == state_map[name]                 # spec express.state_map (revision B)
        assert s.now() - t0 <= 6.0
        await s.box.call_tool("look", {})                      # back to centre for the next one
    assert [e["state"] for e in s.body.devices.eyes.log if e["what"] == "express"][:2] == ["attention", "listening"]
    assert {x["name"] for x in s.body.devices.speaker.sounds} >= {"mm", "cluck", "chirp_up"}
    # joy (revision B): tail wag at 3 Hz, +/-20 deg, under the 400 deg/s tail cap, no hip motion
    t1, hips = [], set()
    task = asyncio.ensure_future(s.box.call_tool("express", {"name": "joy", "intensity": 1}))
    t0 = s.mcu.now
    prev, fastest = (s.mcu.now, s.mcu.cmd[5]), 0.0
    while not task.done():
        await asyncio.sleep(0.005)
        now = (s.mcu.now, s.mcu.cmd[5])
        if now[0] > prev[0]:
            fastest = max(fastest, abs(now[1] - prev[1]) * 10 / (now[0] - prev[0]))   # deg/s
        prev = now
        t1.append(now)
        hips.add((s.mcu.cmd[6], s.mcu.cmd[7]))
    await task
    vals = [v for _, v in t1]
    assert max(vals) == 2000 and min(vals) == -2000 and fastest <= 400 and len(hips) == 1
    peaks = [t for (t, v), (_, w) in zip(t1, t1[1:]) if v == 2000 and w != 2000]
    assert len(peaks) == 3 and 300 <= (peaks[-1] - peaks[0]) / 2 <= 370      # three cycles, about 333 ms apart
    s.body.set_person_speaking(True)                           # large joints stay still while a person speaks
    r = await s.box.call_tool("express", {"name": "joy"})
    assert "stayed still because a person is speaking" in r.text and s.mcu.cmd[5] == 0
    await s.close()


@sim_test
async def test_posture_go_and_stop():
    s = await Stack.make(world=World(table=(-300, 600, -500, 500)))
    call = s.box.call_tool
    r = await call("go", {"distance_cm": 20})
    assert r.is_error and r.text == "Did not move: I have to be standing to move (now: sit). Use posture stand first."
    assert (await call("posture", {"pose": "stand"})).text == "Now in posture stand."
    assert (await call("posture", {"pose": "stand"})).text == "Already in posture stand."
    r = await call("go", {"distance_cm": 30, "turn_deg": 90})
    assert r.text == "Turned 90 deg left, moved 30 cm forward. Stopped: done." and not r.is_error
    r = await call("go", {"distance_cm": -50, "pace": "slow"})
    # revision C: reverse only as a retrace, at most retrace_allowance_max_mm (distance_cm -20..100; B: -30)
    from risha_brain.paths import load_limits
    back = load_limits()["rules"]["retrace_allowance_max_mm"] // 10
    assert f"used -{back}" in r.text and r.text.startswith(f"Moved {back} cm back. Stopped: done.")
    assert (await call("go", {})).is_error
    r = await call("go", {"turn_deg": -90, "distance_cm": 100})
    assert r.is_error and "of 100 cm. Stopped: edge of the surface ahead." in r.text and r.data["code"] == "CLIFF"
    assert 40 < r.data["distance_mm"] / 10 < 60
    await asyncio.sleep(1.5)
    assert (await call("posture", {"pose": "tall"})).text == "Now in posture tall."
    r = await call("stop", {"anything": "at all"})             # stop ignores its arguments
    assert r.text == "Stopped. Sitting down." and not r.is_error
    await asyncio.sleep(1.5)
    assert s.body.state.posture == "sit"
    assert "Could not change to stand" not in (await call("posture", {"pose": "tuck"})).text
    await s.close()


@sim_test
async def test_go_to_pad_voice_and_place():
    s = await Stack.make(world=World(pad=(600.0, 300.0)), reflex=True)
    call, dev = s.box.call_tool, s.body.devices
    assert (await call("go_to", {"target": "pad"})).text == "I cannot see the pad from here."
    dev.vision.set_pad(600.0, 300.0)
    r = await call("go_to", {"target": "pad"})
    assert not r.is_error and r.text.startswith("On the pad and charging; moved "), r.text
    assert s.body.state.on_pad and s.body.state.controller_state == "DOCKED" and s.mcu.dock_power
    assert (await call("go_to", {"target": "pad"})).text == "Already on the pad."
    # a guest cannot make it leave the pad (no policy here means no owner)
    r = await call("go_to", {"target": "voice"})
    assert r.text == "I have not heard a voice to go to."
    dev.microphones.set_voice(90, 2.5)
    assert "about 2.5 m away" in (await call("go_to", {"target": "voice"})).text
    dev.microphones.set_voice(90, 1.0)
    r = await call("go_to", {"target": "voice"})
    assert r.is_error and "Could not stand up to go: on the charging pad" in r.text
    assert "do not know a place" in (await call("go_to", {"target": "place:sofa"})).text
    dev.places.name_here("far", 9000, 0, 0)
    assert "too far for one trip" in (await call("go_to", {"target": "place:far"})).text
    dev.crest.set("half")
    dev.vision.set_pad(0, 0)
    s.mcu.world.pad = None
    await asyncio.sleep(0.2)                                   # two SENSORS periods (io DOCK_POWER is in SENSORS)
    assert (await call("go_to", {"target": "pad"})).text == "Shutter closed, so I cannot see the pad."
    await s.close()


@sim_test
async def test_go_to_voice_stops_short_and_stuck_asks_for_help():
    s = await Stack.make(world=World(wall_x=800), reflex=True)
    call, dev = s.box.call_tool, s.body.devices
    dev.microphones.set_voice(-90, 1.2)                        # a person 1.2 m to the right
    r = await call("go_to", {"target": "voice"})
    assert not r.is_error and r.text.startswith("Stopped 35 cm from the voice; moved 8")
    st = s.body.state
    assert abs(st.y_mm + 850) <= 10 and abs(st.x_mm) <= 10
    dev.places.name_here("door", 2000, -850, 0)                # behind the wall
    r = await call("go_to", {"target": "place:door"})
    assert r.is_error and "Did not reach door: stuck for 3 s" in r.text and r.data["code"] == "STUCK"
    assert s.reflex.stuck_log and dev.speaker.spoken[-1]["text"] == "I'm stuck. Can you help me?"
    await asyncio.sleep(1.5)
    assert s.body.state.posture == "sit"
    await s.close()


@sim_test
async def test_knock_and_play(tmp_path_factory=None):
    import tempfile
    from pathlib import Path
    root = Path(tempfile.mkdtemp())
    moves = root / "greeter" / "moves"
    moves.mkdir(parents=True)
    ok = {"version": 1, "name": "nod twice", "frames": [
        {"t_ms": 0, "joints": {"H2": 0.0}}, {"t_ms": 400, "joints": {"H2": -0.3}},
        {"t_ms": 800, "joints": {"H2": 0.1, "T1": 0.5}}, {"t_ms": 1300, "joints": {"H2": 0.0, "T1": 0.0}}]}
    (moves / "nod.json").write_text(json.dumps(ok))
    (moves / "wheels.json").write_text(json.dumps({"version": 1, "frames": [{"t_ms": 0, "joints": {"WHEELS": 1}}]}))
    (moves / "hips.json").write_text(json.dumps({"version": 1, "frames": [{"t_ms": 0, "joints": {"HL": 0.5}}]}))
    (moves / "fast.json").write_text(json.dumps({"version": 1, "frames": [
        {"t_ms": 0, "joints": {"H1": -1}}, {"t_ms": 100, "joints": {"H1": 1}}]}))
    (moves / "long.json").write_text(json.dumps({"version": 1, "frames": [
        {"t_ms": 0, "joints": {"H1": 0}}, {"t_ms": 20001, "joints": {"H1": 0.1}}]}))
    (moves / "range.json").write_text(json.dumps({"version": 1, "frames": [{"t_ms": 0, "joints": {"H1": 1.5}}]}))
    (moves / "extra.json").write_text(json.dumps({"version": 1, "frames": [], "wheels": [1]}))
    (moves / "broken.json").write_text("{not json")
    (root / "secret.json").write_text(json.dumps(ok))
    s = await Stack.make(skills_dir=root)
    call = s.box.call_tool
    t0 = s.now()
    r = await call("play", {"clip": "greeter/moves/nod.json"})
    assert r.text == "Played nod twice (1.3 s, 4 keyframes)." and 1.2 < s.now() - t0 < 2.0
    for clip, why in (("greeter/moves/wheels.json", "never the hips or the wheels"), ("greeter/moves/hips.json", "never the hips"),
                      ("greeter/moves/fast.json", "would need 2960 deg/s; its cap is 300"),
                      ("greeter/moves/long.json", "at most 20 s"), ("greeter/moves/range.json", "between -1 and 1"),
                      ("greeter/moves/extra.json", "unknown clip key 'wheels'"), ("greeter/moves/broken.json", "not valid JSON"),
                      ("greeter/moves/none.json", "no such clip"), ("../secret.json", "inside a skill folder"),
                      ("secret.json", "<skill>/moves/<name>.json"), ("/etc/passwd", "must be relative")):
        r = await call("play", {"clip": clip})
        assert r.is_error and why in r.text, (clip, r.text)
    moved = s.link.stats["tx_frames"]
    assert (await call("knock", {"taps": 9})).text.startswith("Knocked 5 times.")
    assert (await call("knock", {})).text == "Knocked 2 times."
    await call("posture", {"pose": "stand"})
    r = await call("knock", {"taps": 1})
    assert r.is_error and r.text == "Could not knock: I knock only when sitting (now: stand)."
    await s.close()


@sim_test
async def test_see_hear_say_light_show():
    s = await Stack.make()
    call, dev = s.box.call_tool, s.body.devices
    r = await call("see", {})
    assert not r.is_error and r.image.data[:8] == b"\x89PNG\r\n\x1a\n" and (r.image.width, r.image.height) == (640, 480)
    assert r.data["ephemeral"] and r.as_mcp()["content"][1]["mimeType"] == "image/png"
    r = await call("see", {"mode": "detail"})
    assert (r.image.width, r.image.height) == (1024, 768) and len(r.image.data) < 200_000
    dev.crest.set("half")
    r = await call("see", {})
    assert r.text == "Shutter closed." and r.is_error and r.image is None and dev.camera.frames == 2
    assert (await call("hear_direction", {})).text == "No voice heard yet."
    dev.microphones.set_voice(30, 1.2)
    await asyncio.sleep(4)
    assert (await call("hear_direction", {})).text == "Last voice: 30 deg to my left, about 1.2 m away, 4 s ago."
    dev.crest.set("flat")
    assert (await call("hear_direction", {})).text == "Microphones off."
    r = await call("say", {"text": "Hello there. The timer is done.", "style": "bright"})
    assert not r.is_error and r.text == "Speaking now, about 2.8 s (bright)."
    assert dev.speaker.spoken[-1]["text"] == "Hello there. The timer is done." and dev.speaker.spoken[-1]["duration_s"] == 2.82
    assert (await call("say", {"text": "   "})).is_error and (await call("say", {"text": "x" * 601})).is_error
    r = await call("light", {"pattern": "travel"})
    assert r.text == "Showing travel in teal." and s.mcu.lights["pattern"] == 3 and s.body.lights_log[-1]["colour"] == "TEAL"
    assert (await call("light", {"pattern": "off", "colour": "amber"})).text == "Lights off." and s.mcu.lights["pattern"] == 0
    assert (await call("light", {"pattern": "solid", "colour": "violet"})).is_error
    r = await call("show", {"kind": "timer", "payload": "05:00"})
    assert r.text == "Showing timer in the right eye for up to 10 minutes." and dev.eyes.shown["payload"] == "05:00"
    assert (await call("show", {"kind": "movie", "payload": "x"})).is_error
    await s.close()


@sim_test
async def test_task_status_places():
    s = await Stack.make(policy=True)
    call = s.box.call_tool
    assert "started; the tail ticks" in (await call("task", {"state": "start", "label": "search flights"})).text
    assert (await call("task", {"state": "progress", "label": "search flights", "progress": 0.4})).text == \
        "Task 'search flights' at 40 %."
    assert (await call("task", {"state": "done", "label": "search flights"})).text == "Task 'search flights' done; 0 still open."
    r = await call("status", {})
    for part in ("Battery 76 % (11.8 V); not on the pad.", "Posture sit; controller ready.", "Crest up: camera on, microphones on.",
                 "Body: glide (identity ok).", "thermal step normal", "Faults latched: none; last fault: none",
                 "Mode: product; guest (locked)."):
        assert part in r.text, (part, r.text)
    assert (await call("places", {"op": "list"})).text == "No places named yet (room for 8)."
    r = await call("places", {"op": "name_here", "name": "desk"})
    assert r.is_error and r.text == "Only the owner can change the named places; unlock first."
    s.policy.unlock_owner()
    assert "owner unlocked for 30 more min" in (await call("status", {})).text
    assert (await call("places", {"op": "name_here", "name": "Desk"})).text == "This spot is now 'desk'."
    for i in range(7):
        assert not (await call("places", {"op": "name_here", "name": f"p{i}"})).is_error
    r = await call("places", {"op": "name_here", "name": "ninth"})
    assert r.is_error and "at most 8 places" in r.text
    assert (await call("places", {"op": "list"})).text.startswith("8 of 8 places: desk (0.0 m, straight ahead); ")
    assert (await call("places", {"op": "forget", "name": "desk"})).text == "Forgot 'desk'."
    assert (await call("places", {"op": "forget", "name": "desk"})).is_error
    assert (await call("places", {"op": "forget"})).text == "Refused: forget needs a name."
    kinds = [e["kind"] for e in s.policy.audit.entries]
    assert kinds.count("tool_call") == s.box.calls and "decision" in kinds
    await s.close()


@sim_test
async def test_errors_never_escape_and_refusals_are_marked():
    s = await Stack.make()
    r = await s.box.call_tool("fly", {})
    assert r.is_error and r.text == "Refused: there is no body tool called 'fly'."
    r = await s.box.call_tool("go", {"speed": 9})
    assert r.is_error and "unknown argument 'speed'; go takes: distance_cm, turn_deg, pace" in r.text
    s.body.devices.speaker.say = None                          # a broken device
    r = await s.box.call_tool("say", {"text": "hi"})
    assert r.is_error and "failed inside the robot" in r.text
    s.mcu.inject.mute = True
    await asyncio.sleep(0.6)
    r = await s.box.call_tool("look", {"yaw_deg": 5})
    assert r.is_error and "no link to the body" in r.text
    assert "No link to the body controller" in (await s.box.call_tool("status", {})).text
    await s.close()


# -------------------------------------------- the in-process Agent SDK server

def test_agent_sdk_server_exposes_the_same_tools():
    """Through an MCP client connected in memory to the server build_body_server returns."""
    pytest.importorskip("claude_agent_sdk")
    pytest.importorskip("mcp.client", reason="needs the mcp package")
    _sdk_server()


@sim_test
async def _sdk_server():
    from mcp.client import Client
    s = await Stack.make()
    cfg = build_body_server(s.body, toolbox=s.box)
    assert cfg["type"] == "sdk" and cfg["name"] == "body"
    async with Client(cfg["instance"]) as client:
        listed = (await client.list_tools()).tools
        assert [t.name for t in listed] == list(TOOL_NAMES)
        assert listed[0].description == SPECS[0].description
        assert (listed[3].input_schema if hasattr(listed[3], "input_schema") else listed[3].inputSchema) == SPECS[3].input_schema
        r = await client.call_tool("look", {"yaw_deg": 400})   # out of range reaches the tool and is clamped
        # revision C: the look yaw range comes from limits.json (148 deg; revision B: 150)
        from risha_brain.paths import load_limits
        top = int(load_limits()["joints"][2]["max_cdeg"] // 100)
        assert not r.is_error and f"used {top}" in r.content[0].text
        r = await client.call_tool("posture", {"pose": "fly"})  # the SDK refuses what the schema rules out
        assert r.is_error and "'fly' is not one of" in r.content[0].text
        r = await client.call_tool("go", {"distance_cm": 10})
        assert r.is_error and "Use posture stand first" in r.content[0].text
        r = await client.call_tool("see", {"mode": "glance"})
        assert [c.type for c in r.content] == ["text", "image"] and r.content[1].mime_type == "image/png"
        r = await client.call_tool("stop", {})
        assert not r.is_error and r.content[0].text == "Stopped. Sitting down."
    await s.close()


@sim_test
async def test_leaving_the_pad_needs_the_owner_not_just_a_tool_call():
    """Checklist B6: LEAVE_DOCK is set only when the owner asked."""
    s = await Stack.make(world=World(pad=(-64.9, 0.0)), policy=True)
    assert s.body.state.on_pad
    r = await s.box.call_tool("posture", {"pose": "stand"})
    assert r.is_error and "on the charging pad; I leave it only when the owner asks" in r.text
    assert s.mcu.lease_mask == 0 and not s.mcu.motor_enable
    s.policy.unlock_owner()
    r = await s.box.call_tool("posture", {"pose": "stand"})
    assert not r.is_error and s.body.state.posture == "stand" and not s.body.state.on_pad
    await s.close()
