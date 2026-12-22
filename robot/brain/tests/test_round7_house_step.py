"""Round 7, the house step, brain side (design/rev-c/round7/ROUND-7-SETUP.md, "The house step, brain side"; decisions
3, 5, 11, 12 and 14 and the lead's notes N1 to N5): the owner's table and the house's device list of the policy folder,
the id of every question, and the house rule's new keys. The real shapes come from the trial on a real house server
(design/rev-c/round7/HOUSE-SERVER-TRIAL.md). The fetcher's own tests are in test_round7_house_snapshot.py."""
import asyncio
import copy
import json
import os
import secrets

import pytest

import risha_brain.policy as P
from risha_brain import house_rule as HR, owner_files as OF
from risha_brain.app.session import guest_safe_policy_config
from test_round6_house import HA, Clock

NOW = 1_000_000.0
ROWS = {
    "light.lamp": {"class": "comfort", "name": "Lantern", "area": "Study"},
    "light.desk": {"class": "comfort", "name": "Desk lamp", "area": "Study"},
    "light.porch": {"class": "comfort", "name": "Porch light", "area": "Garden"},
    "switch.fan_plug": {"class": "comfort", "name": "Fan plug"},
    "media_player.tv": {"class": "comfort", "name": "TV"},
    "media_player.lounge": {"class": "comfort", "name": "Lounge", "area": "Lounge"},
    "light.shelf": {"class": "comfort", "name": "Shelf", "area": "Lounge"},
    "media_player.radio": {"class": "comfort", "name": "Radio", "area": "Kitchen"},
    "lock.front_door": {"class": "security", "name": "Front door"},
    "cover.gate": {"class": "security", "name": "Gate", "device_class": "gate"},
}
TV = "media_player.tv"


def dev(entity, name, area=None, aliases=(), registry_name=None, exposed=True, **kw):
    return {"entity_id": entity, "name": name, "registry_name": registry_name, "aliases": list(aliases), "area": area,
            "area_id": area.lower() if area else None, "area_aliases": [], "domain": entity.split(".")[0],
            "device_class": None, "platform": "demo", "exposed": exposed, **kw}


def devices():
    return [dev(e, r["name"], r.get("area")) for e, r in ROWS.items()]


class WallClock(Clock):
    def __init__(self):
        self.t = NOW


def policy(role="owner", switch=False, rows=None):
    p = P.Policy(clock=WallClock(), config=guest_safe_policy_config())
    p.house_table = copy.deepcopy(ROWS if rows is None else rows)
    p.guest_house_allowed = switch
    if role == "owner":
        p.unlock_owner("local_page")
    return p


def decide(tool, args, rows=None, folder=False, snap=None, at=NOW):
    """(the owner's decision, the guest's with the switch on): "allow", "crown", "phone" or "deny"."""
    out = []
    for role, switch in (("owner", False), ("guest", True)):
        p = policy(role, switch, rows)
        p.from_policy_folder = folder
        if snap is not None:
            p.set_house_snapshot(OF.Snapshot(at, copy.deepcopy(snap)))
        d = p.decide(HA + tool, copy.deepcopy(args))
        out.append({"crown_or_phone": "crown"}.get(d.confirm_by, d.confirm_by) if d.behavior == "ask" else d.behavior)
    return tuple(out)


PLAIN, PHONE = ("allow", "allow"), ("phone", "deny")


@pytest.fixture
def folder(tmp_path, monkeypatch):
    """A policy folder that belongs to another user than the brain, as on the robot."""
    me = os.geteuid()
    monkeypatch.setattr(P.os, "geteuid", lambda: me + 1)
    monkeypatch.setattr(P.os, "getegid", lambda: me + 1)
    monkeypatch.setattr(P.os, "getgroups", lambda: [])
    d = tmp_path / "policy"
    d.mkdir(mode=0o755)
    return d


def write(folder, data, mode=0o644, name="connectors.json"):
    f = folder / name
    f.parent.mkdir(exist_ok=True)
    f.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    os.chmod(f, mode)
    return f


FULL = {"servers": {"mail": {"send_email": "allow"}}, "house": ROWS, "guests_may_use_comfort": True,
        "owner_name": "Owner A", "money_servers": ["shop"]}


# ------------------------------------------------------------------ 0. the reload replaces (decision 5)

def in_force(p):
    return (p.connector_decision("mcp__mail__send_email"), sorted(p.house_table), p.guest_house_allowed, p.owner_name,
            sorted(p.money_servers))


EMPTY = (None, [], False, None, [])
KEPT = (None, [], False, None, ["shop"])      # after a refused reload: the row stricter than the default (fix round 1, U7-05)


def test_reload_replaces_and_a_removed_row_is_gone(folder):
    p = policy(rows={})
    write(folder, FULL)
    assert p.load_policy_folder(folder)["table"] == "loaded"
    assert in_force(p) == ("allow", sorted(ROWS), True, "Owner A", ["shop"])
    defaults = copy.deepcopy(P.Policy(config=guest_safe_policy_config()).config["connectors"]["servers"])
    write(folder, {"house": {"light.lamp": ROWS["light.lamp"]}})
    assert p.load_policy_folder(folder)["table"] == "loaded"
    assert in_force(p) == (None, ["light.lamp"], False, None, [])
    assert p.config["connectors"]["servers"] == defaults
    (folder / "connectors.json").unlink()
    assert p.load_policy_folder(folder)["table"] == "absent"
    assert in_force(p) == EMPTY


BAD_FILES = {
    "half written": json.dumps(FULL)[:-9],
    "not utf-8 json": "\x00\x01",
    "a list": "[]",
    "a key twice": '{"house": {}, "house": {}}',
    "servers not a table": {**FULL, "servers": {"mail": ["send_email"]}},
    "a tool row of another word": {**FULL, "servers": {"mail": {"send_email": "allow", "x": "yes"}}},
    "house a list": {**FULL, "house": [1]},
    "a row that is text": {**FULL, "house": {"light.a": "comfort"}},
    "an id in capitals": {**FULL, "house": {"Light.A": {"class": "comfort"}}},
    "a class of another word": {**FULL, "house": {"light.a": {"class": "plain"}}},
    "guests as text": {**FULL, "guests_may_use_comfort": "yes"},
    "money as text": {**FULL, "money_servers": "shop"},
    "feeds of another word": {**FULL, "house": {"switch.a": {"class": "comfort", "feeds": "lamp"}}},
    "feeds on a lock": {**FULL, "house": {"lock.a": {"class": "security", "feeds": "other"}}},
    "sources as text": {**FULL, "house": {TV: {"class": "comfort", "plain_sources": "Zephyr"}}},
    "sources on a light": {**FULL, "house": {"light.a": {"class": "comfort", "plain_sources": ["Zephyr"]}}},
    "33 sources": {**FULL, "house": {TV: {"class": "comfort", "camera_sources": [f"In {i}" for i in range(33)]}}},
    "a name of 65": {**FULL, "house": {TV: {"class": "comfort", "camera_sources": ["x" * 65]}}},
    "a control character": {**FULL, "house": {TV: {"class": "comfort", "camera_sources": ["a\nb"]}}},
    "footage as text": {**FULL, "house": {TV: {"class": "comfort", "library_has_footage": "yes"}}},
    # what the owner may not move to comfort
    "a lock": {**FULL, "house": {"lock.a": {"class": "comfort"}}},
    "an alarm": {**FULL, "house": {"alarm_control_panel.a": {"class": "comfort"}}},
    "a camera": {**FULL, "house": {"camera.a": {"class": "comfort"}}},
    "a garage door": {**FULL, "house": {"cover.a": {"class": "comfort", "device_class": "garage"}}},
    "a cover of no class": {**FULL, "house": {"cover.a": {"class": "comfort"}}},
    "a camera's plug": {**FULL, "house": {"switch.a": {"class": "comfort", "feeds": "camera_or_recorder"}}},
    "a scene that lists nothing": {**FULL, "house": {"scene.a": {"class": "comfort"}}},
    "a scene with a lock": {**FULL, "house": {"scene.a": {"class": "comfort", "devices": ["light.lamp", "lock.b"]},
                                              "light.lamp": {"class": "comfort"}, "lock.b": {"class": "security"}}},
}


@pytest.mark.parametrize("what", BAD_FILES)
def test_a_refused_file_applies_none_of_its_rows(folder, what):
    p = policy(rows={})
    write(folder, FULL)
    p.load_policy_folder(folder)
    f = write(folder, BAD_FILES[what])
    out = p.load_policy_folder(folder)
    assert out["table"] == "refused" and out["table_why"], what
    assert in_force(p) == KEPT, what
    line = [e for e in p.audit.entries if e["kind"] == "owner_table_refused"][-1]
    assert line["path"] == str(f) and line["why"] == out["table_why"]


@pytest.mark.parametrize("how", ["group", "world", "symlink", "dangling", "folder", "pipe", "mine", "brain_folder"])
def test_a_file_the_brain_or_others_could_write_is_refused(folder, how, monkeypatch):
    p = policy(rows={})
    f = write(folder, FULL)
    if how in ("group", "world"):
        os.chmod(f, 0o664 if how == "group" else 0o646)
    elif how in ("symlink", "dangling"):
        f.rename(folder / "real.json")
        f.symlink_to(folder / ("real.json" if how == "symlink" else "none.json"))
    elif how == "folder":
        f.unlink(), f.mkdir()
    elif how == "pipe":
        f.unlink(), os.mkfifo(f, 0o644)
    elif how == "mine":
        monkeypatch.undo()
    else:
        os.chmod(folder, 0o777)
    out = p.load_policy_folder(folder)
    assert out["table"] == "refused" and (how != "pipe" or out["table_why"] == "not an ordinary file")
    assert in_force(p) == EMPTY


def test_in_process_door_merges_as_before_but_never_half(tmp_path):
    p = policy(rows={})
    p.table_file_ok = lambda path: (True, "")          # as the evaluation does
    assert p.load_owner_table(write(tmp_path, FULL)) == (True, "")
    assert p.load_owner_table(write(tmp_path, {"servers": {"news": {"read": "allow"}}})) == (True, "")
    assert p.connector_decision("mcp__mail__send_email") == p.connector_decision("mcp__news__read") == "allow"
    q = policy(rows={})
    q.table_file_ok = p.table_file_ok
    assert q.load_owner_table(write(tmp_path, {**FULL, "house": [1]}))[0] is False
    assert in_force(q) == EMPTY


def test_a_server_marked_as_money_is_denied_whatever_its_rows_say(folder):
    p = policy(rows={})
    write(folder, {**FULL, "servers": {"shop": {"browse": "allow"}}})
    p.load_policy_folder(folder)
    for tool in ("mcp__shop__browse", "mcp__shop__anything", "mcp__Shop__browse"):
        d = p.decide(tool, {})
        assert (d.behavior, d.rule) == ("deny", "money_server")


def test_a_yes_does_not_outlive_the_table_it_was_given_under(folder):
    async def go():
        p = policy(rows={})
        write(folder, FULL)
        p.load_policy_folder(folder)
        p.unlock_owner("local_page")

        async def yes_after_reload(req):
            p.load_policy_folder(folder)
            return True
        p.confirm = yes_after_reload
        d = await p.authorize("mcp__files__write", {"path": "a"})
        assert d.behavior == "deny" and "changed while" in d.reason
        assert not p._grants

        async def yes(req):
            return True
        p.confirm = yes
        assert (await p.authorize("mcp__files__write", {"path": "a"})).behavior == "allow"
        assert p._grants
        p.load_policy_folder(folder)                   # the same call given a yes a moment ago is asked again
        assert not p._grants
    asyncio.run(go())


# ------------------------------------------------------------------ 0. the id of a question (decision 3)

PHONE_A, PHONE_B = "p_0000000a", "p_0000000b"


def with_app(tmp_path, body):
    async def go():
        from risha_brain.app.stack import make_stack
        from risha_brain.voice.base import ConsoleTTS
        s = await make_stack(memory_dir=tmp_path / "mem", persona_dir=tmp_path / "none", connect_model=False,
                             tts=ConsoleTTS(out=lambda x: None, simulate_time=False), state_dir=tmp_path / "state")
        try:
            s.policy.config["confirm_timeout_seconds"] = 5
            s.policy.unlock_owner("local_page")
            await body(s.app, s.policy)
        finally:
            await s.close()
    asyncio.run(go())


async def ask(app, policy_, n=0):
    task = asyncio.create_task(policy_.authorize("mcp__mail__send_email", {"to": f"a{n}", "body": "x"}))
    for _ in range(100):
        await asyncio.sleep(0.005)
        if app._confirm_future is not None:
            break
    return task, [e for e in app.events if e["kind"] == "confirm_asked"][-1]["question_id"]


def refusals(policy_):
    return [e["why"] for e in policy_.audit.entries if e["kind"] == "phone_answer_refused"]


def test_the_products_door_takes_only_the_pending_questions_id(tmp_path):
    async def body(app, pol):
        pol.unlock_from_phone(PHONE_A)                   # fix round 1 (U7-07): an allow is the holder's alone
        assert app.answer_question("0" * 16, True) == "no_question"
        first, qa = await ask(app, pol, 1)
        assert app.answer_question(qa, False, phone=PHONE_A) == "answered"
        assert app.answer_question(qa, True, phone=PHONE_A) == "no_question"           # used
        assert (await first).behavior == "deny"
        second, qb = await ask(app, pol, 2)
        assert qa != qb and len(qb) == 16
        for wrong in (qa, "", None, qb[:-1], qb.upper() + "0", 7, [qb]):               # late, missing, wrong
            assert app.answer_question(wrong, True, phone=PHONE_A) == "stale_question"
        for args in ((qb, 1), (qb, "yes"), (qb, None)):
            assert app.answer_question(*args) == "bad_args"
        assert app.answer_question(qb, True, phone="my phone") == "bad_args"
        assert not second.done()
        assert app.answer_question(qb, True, phone=PHONE_A) == "answered"
        assert (await second).behavior == "allow"
        line = [e for e in pol.audit.entries if e["kind"] == "confirmation"][-1]
        assert line["answer"] is True and line["by"] == f"phone:{PHONE_A}"
        log = refusals(pol)
        assert log.count("stale_question") == 7 and set(log) <= {"stale_question", "no_question", "bad_args"}
        text = json.dumps(list(pol.audit.entries))
        assert qa not in text and qb not in text and "my phone" not in text
    with_app(tmp_path, body)


def test_only_the_phone_that_holds_the_unlock_may_allow(tmp_path):
    async def body(app, pol):
        pol.unlock_from_phone(PHONE_A)
        task, q = await ask(app, pol)
        assert app.answer_question(q, True, phone=PHONE_B) == app.answer_question(q, True) == "not_holder"
        assert app.answer_question(q, True, phone=PHONE_A) == "answered"
        assert (await task).behavior == "allow"
        task, q = await ask(app, pol, 1)
        assert app.answer_question(q, False, phone=PHONE_B) == "answered"              # a no is always taken
        assert (await task).behavior == "deny"
        task, q = await ask(app, pol, 2)
        pol.lock()                                       # fix round 1 (U7-08): the lock answers it, no
        assert app.answer_question(q, True, phone=PHONE_A) == "no_question"
        assert (await task).behavior == "deny"
    with_app(tmp_path, body)


def test_the_in_process_door_is_unchanged_and_the_crown_is_named(tmp_path):
    async def body(app, pol):
        assert app.phone_answer(True) is False
        task, _q = await ask(app, pol)
        assert app.phone_answer(True) is True
        assert (await task).behavior == "allow"
        assert [e for e in pol.audit.entries if e["kind"] == "confirmation"][-1]["by"] == "phone (in-process, no id)"
        assert app.events[-1]["kind"] != "confirm_answer" or app.events[-1]["by"] == "phone"
    with_app(tmp_path, body)


def test_a_flood_of_late_answers_never_delays_a_stop(tmp_path):
    async def body(app, pol):
        task, _q = await ask(app, pol)
        for _ in range(20000):
            app.answer_question(secrets.token_hex(8), True, phone=PHONE_A)
        assert len(refusals(pol)) <= 10                                                # counted, not written
        assert not task.done()
        await app.local_stop()
        assert (await asyncio.wait_for(task, 1.0)).behavior == "deny"
    with_app(tmp_path, body)


def test_reload_tells_the_owner_and_keeps_the_name_that_guards_the_notes(tmp_path, folder):
    async def body(app, pol):
        told = []
        app.notify_owner = lambda kind, text: told.append((kind, text))
        app.policy_dir = folder
        write(folder, FULL)
        assert (await app.reload_owner_files())["table"] == "loaded" and not told
        assert "owner a" in app.memory.owner_names
        write(folder, "{")
        assert (await app.reload_owner_files())["table"] == "refused"
        assert told[0][0] == "owner_table_refused" and "none of it applies" in told[0][1]
        assert pol.owner_name is None and "owner a" in app.memory.owner_names
        write(folder, {**FULL, "owner_name": "Owner B"})
        await app.reload_owner_files()
        assert "owner b" in app.memory.owner_names and "owner a" not in app.memory.owner_names
    with_app(tmp_path, body)


# ------------------------------------------------------------------ N1: arguments the real tool does not have

UNDECLARED = [{"entity_id": "switch.fan_plug"}, {"entity_ids": ["switch.fan_plug"]}, {"entity": "switch.fan_plug"},
              {"entities": ["switch.fan_plug"]}, {"device": "Fan plug"}, {"entity_name": "Fan plug"},
              {"room": "Study"}, {"target": {"entity_id": "switch.fan_plug"}}, {"data": {"entity_id": "switch.fan_plug"}},
              {"service_data": {}}, {"Name": "Fan plug"}, {"zz": 1}, {"name": {"name": "Fan plug"}},
              {"name": ["Fan plug", {"zz": 1}]}, {"entity_id": None}, {"device": ""}]


@pytest.mark.parametrize("extra", UNDECLARED, ids=lambda a: json.dumps(a)[:40])
def test_f1_an_argument_the_real_tool_does_not_have(extra):
    for tool in ("HassTurnOff", "HassTurnOn", "hass_turn_off"):
        assert decide(tool, {"domain": ["switch"], **extra}) == PHONE
        assert decide(tool, {"name": "Fan plug", **extra}) == PHONE
        assert HR._undeclared(HR.tool_key(tool), {"name": "Fan plug", **extra}) is not None
    assert decide("HassTurnOff", {"name": "Fan plug", "domain": ["switch"]}) == PLAIN


def test_the_declared_arguments_cover_every_assistant_tool():
    tools = set(HR.SETTING_TOOLS) | set(HR.ASSISTANT_READ_TOOLS)
    assert {t for t in tools if t.startswith("hass_") or t in ("get_live_context", "get_date_time")} <= set(
        HR.ASSISTANT_TOOL_ARGS)
    assert decide("light_turn_on", {"entity_id": "light.lamp"}) == decide("turn_on", {"entity_id": "light.lamp"}) == PLAIN


# ------------------------------------------------------------------ N4: the volume step and the mute texts

@pytest.mark.parametrize("tool,args,want", [
    *[("HassSetVolumeRelative", {"name": "TV", "volume_step": v}, PLAIN) for v in ("up", "down", 0, 10, -100, 100)],
    *[("HassSetVolumeRelative", {"name": "TV", "volume_step": v}, PHONE)
      for v in ("UP", "louder", 101, -101, 10.0, True, "10", None, ["up", "x"])],
    *[(t, {"name": "TV", "is_volume_muted": v}, PLAIN) for t in ("HassMediaPlayerMute", "HassMediaPlayerUnmute")
      for v in (True, False, "true", "False", "TRUE")],
    *[("HassMediaPlayerMute", {"name": "TV", "is_volume_muted": v}, PHONE) for v in ("yes", "1", 1, "")],
    ("HassSetVolume", {"name": "TV", "volume_step": "up"}, PHONE),
    ("volume_set", {"entity_id": TV, "volume_step": "up"}, PHONE),
    ("volume_mute", {"entity_id": TV, "is_volume_muted": "true"}, PHONE),
    ("HassSetVolumeRelative", {"name": "Lantern", "volume_step": "up"}, PHONE),
    ("HassSetVolumeRelative", {"volume_step": "up"}, PHONE),
    ("HassSetVolumeRelative", {"name": "Nobody", "volume_step": "up"}, PHONE),
])
def test_n4(tool, args, want):
    assert decide(tool, args) == want


# ------------------------------------------------------------------ decision 11, R01, N3

@pytest.mark.parametrize("entity,row", [
    ("switch.frontdoorcam", {"class": "security", "name": "Plug A"}), ("switch.cameraplug", None),
    ("switch.doorbellpower", None), ("switch.porchcamera_power", None), ("switch.frontnvr", None),
    ("switch.porchcam", None), ("switch.camerapower", None), ("switch.cctvpower", None), ("switch.webcams", None),
    ("switch.plug_7", {"class": "security", "name": "GarageDVR2"}), ("switch.plug_7", {"class": "security", "name": "Ip-Cam x"})])
def test_r01_joined_camera_words(entity, row):
    for rows in ({**ROWS, entity: row or {"class": "security"}}, ROWS if row is None else None):
        if rows is not None:
            assert decide("turn_off", {"entity_id": entity}, rows)[0] == "phone"
    for feeds, want in (("other", PHONE), ("comfort", PLAIN)):
        rows = {**ROWS, "switch.webcamlamp": {"class": "comfort", "feeds": feeds}}
        assert decide("turn_off", {"entity_id": "switch.webcamlamp"}, rows) == want


def test_a_plug_that_feeds_a_camera_is_phone_only_whatever_it_is_called():
    for e in ("switch.fan_plug", "light.lamp", "input_boolean.x"):
        rows = {**ROWS, e: {"class": "comfort", "name": "Thing", "feeds": "camera_or_recorder"}}
        for tool, args in (("turn_off", {"entity_id": e}), ("turn_on", {"entity_id": e}), ("toggle", {"entity_id": e}),
                           ("HassTurnOff", {"name": "Thing"}), ("get_state", {"entity_id": e}),
                           ("turn_off", {"entity_id": ["light.desk", e]})):
            assert decide(tool, args, rows) == PHONE, (tool, args)
    for feeds in ("comfort", "other"):                        # never looser than with no answer
        for row in ({"class": "security"}, {"class": "security", "name": "Doorbell chime"}):
            args = {"entity_id": "switch.fan_plug"}
            assert decide("turn_off", args, {"switch.fan_plug": {**row, "feeds": feeds}}) == \
                decide("turn_off", args, {"switch.fan_plug": row})


def marked(**kw):
    return {**ROWS, TV: {**ROWS[TV], **kw}}


@pytest.mark.parametrize("tool,args", [
    ("select_source", {"entity_id": TV, "source": "HDMI 2"}),
    ("select_source", {"entity_id": TV, "source": "hdmi-02"}),
    ("select_source", {"entity_id": TV, "source": ["Netflix", "HDMI2"]}),
    ("play_media", {"entity_id": TV, "media_content_id": "HDMI 2", "media_content_type": "app"}),
    ("play_media", {"entity_id": TV, "media_content_id": "Netflix", "media_content_type": "app"}),
    ("HassMediaSearchAndPlay", {"name": "TV", "search_query": "hdmi 2", "media_class": "music"})])
def test_a_camera_source_is_phone_only(tool, args):
    rows = marked(camera_sources=["HDMI 2", "Netflix"])
    assert decide(tool, args, rows) == PHONE
    assert decide(tool, args, {**rows, TV: {**rows[TV], "plain_sources": ["HDMI 2", "Netflix"]}}) == PHONE
    assert decide("select_source", {"entity_id": TV, "source": "YouTube"}, rows) == PLAIN


def test_n3_a_library_with_camera_footage():
    args = {"name": "TV", "search_query": "jazz", "media_class": "music"}
    before = decide("HassMediaSearchAndPlay", args)
    assert before == PLAIN
    assert decide("HassMediaSearchAndPlay", args, marked(library_has_footage=False)) == before
    for q in ({}, {"media_class": "movie"}, {"media_class": None}):
        assert decide("HassMediaSearchAndPlay", {**args, **q}, marked(library_has_footage=True)) == PHONE
    assert decide("HassMediaPause", {"name": "TV"}, marked(library_has_footage=True)) == PLAIN


# ------------------------------------------------------------------ decision 12: names the owner declared plain

DECLARED = marked(plain_sources=["Zephyr", "Vortex 2"], plain_channels=["MBC 1", "7"])
SEL, PLAY = "select_source", "play_media"
OWNER_PLAIN = [
    (SEL, {"entity_id": TV, "source": "Zephyr"}), (SEL, {"entity_id": TV, "source": " zephyr "}),
    (SEL, {"entity_id": [TV], "source": "vortex-2"}), (SEL, {"target": {"entity_id": TV}, "data": {"source": "Zephyr"}}),
    ("media_player_select_source", {"entity_id": TV, "source": "Zephyr"}),
    (SEL, {"entity_id": TV, "source": "Zephyr", "data": {"source": "Vortex 2"}}),
    (PLAY, {"entity_id": TV, "media_content_id": "Zephyr", "media_content_type": "app"}),
    (PLAY, {"entity_id": TV, "media_content_id": "MBC 1", "media_content_type": "channel"}),
    (PLAY, {"entity_id": TV, "media_content_id": "7", "media_content_type": "channel"}),
]
STILL_PHONE = [
    (SEL, {"entity_id": TV, "source": "Zephyr", "data": {"source": "Mystery"}}),
    (SEL, {"entity_id": TV, "source": "Mystery", "data": {"source": "Zephyr"}}),
    (SEL, {"entity_id": TV, "source": ["Zephyr"]}),
    (PLAY, {"entity_id": TV, "media_content_id": "Zephyr", "media_content_type": ["app"]}),
    ("call_service", {"service": "media_player.select_source", "entity_id": TV, "data": {"source": "Zephyr"}}),
    (SEL, {"entity_id": TV, "source": "Zephyr 2"}), (SEL, {"entity_id": TV, "source": "Zephy"}),
    (SEL, {"entity_id": TV, "source": ["Zephyr", "Mystery"]}), (SEL, {"entity_id": TV, "source": "MBC 1"}),
    (SEL, {"entity_id": "media_player.radio", "source": "Zephyr"}),
    (SEL, {"entity_id": [TV, "media_player.radio"], "source": "Zephyr"}),
    (SEL, {"entity_id": TV, "area": "Kitchen", "source": "Zephyr"}), (SEL, {"area_id": "Kitchen", "source": "Zephyr"}),
    (SEL, {"name": "TV", "source": "Zephyr"}), (SEL, {"entity_id": TV, "device": "TV", "source": "Zephyr"}),
    (SEL, {"entity_id": TV, "source": "Zephyr", "zz": 1}), (SEL, {"entity_id": TV, "source": "Zephyr", "volume_level": 1}),
    (SEL, {"entity_id": TV, "source": {"name": "Zephyr"}}), (SEL, {"source": "Zephyr"}), (SEL, {"entity_id": "all", "source": "Zephyr"}),
    (PLAY, {"entity_id": TV, "media_content_id": "Zephyr", "media_content_type": "channel"}),
    (PLAY, {"entity_id": TV, "media_content_id": "MBC 1", "media_content_type": ["channel", "app"]}),
    (PLAY, {"entity_id": TV, "media_content_id": "https://x/Zephyr", "media_content_type": "app"}),
    ("turn_on", {"entity_id": TV, "source": "Zephyr"}),
]


def test_owner_declared_names_are_plain_for_the_owner_alone():
    for tool, args in OWNER_PLAIN:
        assert decide(tool, args) == PHONE, (tool, args)                               # as before round 7
        assert decide(tool, args, DECLARED) == ("allow", "deny"), (tool, args)
    for tool, args in STILL_PHONE:
        assert decide(tool, args, DECLARED) == PHONE, (tool, args)


def test_owner_declared_names_need_a_real_unlock():
    p = policy("owner", rows=DECLARED)
    call = (HA + SEL, {"entity_id": TV, "source": "Zephyr"})
    d = p.decide(*call)
    assert (d.behavior, d.rule) == ("allow", "house_owner_plain")
    p.clock.t += 24 * 3600
    assert p.decide(*call).behavior != "allow"
    p.mode = "owner"                                   # the owner's own desk mode has no unlock: today's question
    assert p.role == "owner" and p.decide(*call).behavior == "ask"
    for role, switch in (("guest", True), ("guest", False)):
        assert policy(role, switch, DECLARED).decide(*call).behavior == "deny"


IGNORED = ["Front camera", "Frontdoorcam", "Ring", "Ring Doorbell", "Hik-Connect", "Tapo", "Arlo Secure", "Eufy", "Nest",
           "Blue Iris", "Frigate", "UniFi Protect", "Porch NVR", "CCTV", "IPCam Viewer", "AirPlay", "Air Play",
           "Google Cast", "Chromecast", "Front door", "Garage", "Alarm", "الكاميرا", "http://10.0.0.5/live", "rtsp://x",
           "/media/x.mp4", "media-source://camera/x", "a.b.c/d", "Baby monitor cam"]


@pytest.mark.parametrize("name", IGNORED)
def test_a_declared_name_that_may_show_a_camera_is_ignored(name):
    rows = marked(plain_sources=[name, "Zephyr"], plain_channels=[name])
    for tool, args in ((SEL, {"source": name}), (PLAY, {"media_content_id": name, "media_content_type": "app"}),
                       (PLAY, {"media_content_id": name, "media_content_type": "channel"})):
        assert decide(tool, {"entity_id": TV, **args}, rows)[0] != "allow"
    p = policy(rows=rows)
    assert p.ignored_plain_names() == {TV: [name, name]}
    assert decide(SEL, {"entity_id": TV, "source": "Zephyr"}, rows)[0] == "allow"      # the other name still holds


# ------------------------------------------------------------------ decision 14, N2 and N5: what the house itself has

def test_f2_a_name_another_device_answers():
    call = ("HassTurnOn", {"name": "Lantern"})
    assert decide(*call) == PLAIN                                                      # in-process: as before
    assert decide(*call, folder=True) == PHONE                                         # the product, no list
    assert decide(*call, folder=True, snap=devices()) == PLAIN
    door = lambda **kw: [d for d in devices() if d["entity_id"] != "lock.front_door"] + [  # noqa: E731
        dev("lock.front_door", kw.pop("name", "Front door"), **kw)]
    for snap in (door(name="Lantern"), door(name="LANTERN "), door(aliases=["x", "lantern"]),
                 door(registry_name="Lantern"), door(name="Lan-tern"), door(aliases=["Lantern"], exposed=False),
                 devices() + [dev("light.unknown", "Lantern")],
                 [d for d in devices() if d["entity_id"] != "light.lamp"] + [dev("light.lamp", "Renamed")],
                 [d for d in devices() if d["entity_id"] != "light.lamp"]):
        assert decide(*call, folder=True, snap=snap) == PHONE
    renamed = [dev("light.lamp", "Front door") if d["entity_id"] == "light.lamp" else d for d in devices()]
    assert decide("HassTurnOn", {"name": "Lantern"}, folder=True, snap=renamed) == PHONE


def test_a_row_s_exact_id_as_a_name_needs_no_list_and_entity_calls_are_as_before():
    for snap in (None, devices()):
        assert decide("HassTurnOn", {"name": "light.lamp"}, folder=True, snap=snap) == PLAIN
        assert decide("light_turn_on", {"entity_id": "light.lamp"}, folder=True, snap=snap) == PLAIN
        assert decide("HassTurnOn", {"name": "Light.Lamp"}, folder=True, snap=snap) == PHONE    # the server knows no such id
    assert decide("HassTurnOn", {"name": "light.lamp"}, folder=True,
                  snap=devices() + [dev("lock.x", "light.lamp")]) == PHONE


@pytest.mark.parametrize("age,want", [(0, PLAIN), (86000, PLAIN), (86401, PHONE), (-200, PLAIN), (-400, PHONE)])
def test_a_device_list_holds_for_24_hours(age, want):
    assert decide("HassTurnOn", {"name": "Lantern"}, folder=True, snap=devices(), at=NOW - age) == want


def test_an_area_call_needs_every_device_of_the_room():
    call = ("HassTurnOff", {"area": "Study", "domain": ["light"]})
    assert decide(*call) == PLAIN
    assert decide(*call, folder=True) == PHONE
    assert decide(*call, folder=True, snap=devices()) == PLAIN
    for more in (dev("lock.x", "X", "Study"), dev("light.new", "New", "Study"), dev("camera.x", "X", "STUDY"),
                 dev("light.new", "New", "Room 3", area_aliases=["study"]), dev("light.new", "New", "Study", exposed=False)):
        assert decide(*call, folder=True, snap=devices() + [more]) == PHONE, more
    battery = dev("sensor.lamp_battery", "Battery", "Study", exposed=False)
    assert decide(*call, folder=True, snap=devices() + [battery]) == PLAIN
    assert decide(*call, folder=True, snap=[d for d in devices() if d["area"] != "Study"]) == PHONE
    assert decide("HassTurnOff", {"floor": "Ground", "domain": ["light"]}, folder=True, snap=devices()) == PHONE


def test_n5_a_player_named_like_its_room():
    call = ("HassMediaPause", {"name": "Lounge"})
    assert decide(*call) == decide(*call, folder=True) == PHONE
    assert decide(*call, folder=True, snap=devices()) == PLAIN
    assert decide(*call, folder=True, snap=devices(), at=NOW - 90000) == PHONE
    assert decide("media_pause", {"name": "Lounge"}, folder=True, snap=devices()) == PHONE
    assert decide(*call, folder=True, snap=devices() + [dev("lock.l", "Lounge")]) == PHONE
    assert decide("HassTurnOff", {"name": "Study"}, folder=True, snap=devices()) == PHONE       # only a room's
    locked = {**ROWS, "media_player.lounge": {"class": "security", "name": "Lounge", "area": "Lounge"}}
    assert decide(*call, locked, folder=True, snap=devices()) == PHONE


def test_a_guest_is_not_told_what_answers_to_the_name():
    p = policy("guest", True)
    p.from_policy_folder = True
    p.set_house_snapshot(OF.Snapshot(NOW, [d for d in devices() if d["entity_id"] != "lock.front_door"]
                                     + [dev("lock.front_door", "Lantern")]))
    d, u = (p.decide(HA + "HassTurnOn", {"name": n}) for n in ("Lantern", "Nobody"))
    assert d.reason == u.reason


def test_the_question_warns_when_the_house_may_have_more_in_the_room():
    from risha_brain.app.confirm_text import confirm_question_text
    seen = []

    async def go():
        p = policy()
        p.from_policy_folder = True

        async def no(req):
            seen.append(req)
            return False
        p.confirm = no
        await p.authorize(HA + "HassLightSet", {"area": "Study", "brightness": 40})
    asyncio.run(go())
    assert seen[0].target_unsure and seen[0].confirm_by == "phone"
    sure = copy.copy(seen[0])
    sure.target_unsure = False
    warning = "may unlock, disarm or open"
    assert warning in confirm_question_text(seen[0], names=ROWS)
    assert warning not in confirm_question_text(sure, names=ROWS)


def test_the_brain_s_own_list_is_read_back_only_when_it_is_whole(folder, monkeypatch):
    p = policy(rows={})
    write(folder, {**FULL, "guests_may_use_comfort": False})
    good = OF.Snapshot(NOW, devices()).as_json()
    (folder / "snapshot").mkdir(mode=0o700)
    write(folder, good, 0o600, "snapshot/house_devices.json")
    assert p.load_policy_folder(folder)["snapshot"] == "loaded"
    p.unlock_owner("local_page")
    assert p.decide(HA + "HassTurnOn", {"name": "Lantern"}).behavior == "allow"
    d = devices()
    for bad in (json.dumps(good)[:-5], {**good, "taken_at": "yesterday"}, {**good, "taken_at": "2026-01-01T00:00:00"},
                {"devices": d}, {**good, "devices": {}}, {**good, "devices": d + [d[0]]}, {**good, "devices": [{"name": "x"}]},
                {**good, "devices": [{**d[0], "aliases": "x"}]}, {**good, "devices": [{**d[0], "exposed": "no"}]}):
        write(folder, bad, 0o600, "snapshot/house_devices.json")
        out = p.load_policy_folder(folder)
        assert (out["table"], out["snapshot"]) == ("loaded", "refused"), bad
        assert p.house_snapshot is None
        assert p.decide(HA + "HassTurnOn", {"name": "Lantern"}).confirm_by == "phone"
    write(folder, good, 0o666, "snapshot/house_devices.json")
    assert p.load_policy_folder(folder)["snapshot"] == "refused"
