"""The brain-side safety layer: roles, confirmation, crest, remote sessions, spend cap, audit."""
import asyncio
import json

import pytest

from risha_brain.body import Devices
from risha_brain.policy import AuditLog, ConfirmRequest, Decision, Policy, SpendMeter
from risha_brain.simtime import sim_test
from simstack import FakeClock, Stack


def make(**kw):
    clock = kw.pop("clock", None) or FakeClock(kw.pop("hour", 12))
    return Policy(devices=kw.pop("devices", Devices.simulated()), clock=clock, **kw), clock


# An owner's connector table (review B06): read-only tools the owner has marked "allow". Without an
# entry an outside tool asks the owner first (unknown_tool: confirm).
OWNER_TABLE = {"connectors": {"servers": {"gmail": {"search_threads": "allow", "search": "allow"},
                                          "mail": {"search": "allow"}, "shop": {"add_to_cart": "allow"}}}}


def test_defaults_follow_the_spec_policy_defaults():
    """Revision B, design/spec.json brain.policy_defaults: spend cap USD 30 with a warning at 80 %,
    quiet hours 22:00-07:00 (say soft at 30 % volume, knock refused), a confirmation valid for 30 s."""
    from risha_brain.paths import load_spec
    from risha_brain.policy import load_policy_defaults
    pd = load_spec()["brain"]["policy_defaults"]
    assert (pd["monthly_spend_cap_usd"], pd["spend_warning_fraction"], pd["confirmation_valid_s"]) == (30, 0.8, 30)
    cfg = load_policy_defaults()
    assert cfg["spend"] == {"monthly_cap_usd": 30.0, "warn_fraction": 0.8} and cfg["confirm_grant_seconds"] == 30
    q = cfg["quiet_hours"]
    assert (q["start"], q["end"], q["say_style"], q["say_volume"]) == ("22:00", "07:00", "soft", 0.3)
    assert "knock" in q["blocked_body_tools"]
    p, clock = make()
    assert p.spend.cap_usd == 30.0 and p.spend.warn_fraction == 0.8
    assert p.spend.add(23.9) == "ok" and p.spend.add(0.1) == "warn" and p.spend.add(6.0) == "capped"


def test_spec_policy_defaults_win_over_the_package_file(monkeypatch):
    """The spec's numbers are read, not copied: a different spec gives a different policy."""
    import risha_brain.policy as pol
    spec = {"brain": {"policy_defaults": {"monthly_spend_cap_usd": 12, "spend_warning_fraction": 0.5,
                                          "confirmation_valid_s": 45,
                                          "quiet_hours": "21:30-06:15, say soft at 20 % volume, knock refused"}}}
    monkeypatch.setattr(pol, "load_spec", lambda: spec)
    cfg = pol.load_policy_defaults()
    assert cfg["spend"] == {"monthly_cap_usd": 12.0, "warn_fraction": 0.5} and cfg["confirm_grant_seconds"] == 45
    q = cfg["quiet_hours"]
    assert (q["start"], q["end"], q["say_style"], q["say_volume"]) == ("21:30", "06:15", "soft", 0.2)


def test_guest_by_default_owner_for_thirty_minutes_after_unlock():
    p, clock = make()
    assert p.role == "guest" and p.unlock_remaining_s == 0
    until = p.unlock_owner("local_page")
    assert p.role == "owner" and until - clock() == 30 * 60
    clock.advance(29 * 60 + 59)
    assert p.role == "owner"
    clock.advance(2)
    assert p.role == "guest"
    p.unlock_owner("remote_control")
    p.lock()
    assert p.role == "guest"
    with pytest.raises(ValueError):
        p.unlock_owner("voice")                                # no biometrics, no spoken unlock
    assert [e["kind"] for e in p.audit.entries] == ["unlock", "unlock", "lock"]
    owner_mode, _ = make(mode="owner")
    assert owner_mode.role == "owner"


@pytest.mark.parametrize("tool", ["mcp__body__look", "mcp__body__go", "mcp__body__say", "mcp__body__see",
                                  "mcp__body__stop", "mcp__body__status", "mcp__timers__set", "WebSearch",
                                  "mcp__homeassistant__turn_on"])
def test_guest_abilities(tool):
    p, _ = make()
    # proposal Q25 (review B07/S4, 2026-12-04): a guest's house control names a light, scene, media or
    # climate entity; the same turn_on with no entity is refused (tests/test_fix_leftovers.py).
    # Revision C (Q25): the device must be a comfort row of the owner's table and the guest switch on
    args = {"entity_id": "light.kitchen"} if tool == "mcp__homeassistant__turn_on" else {}
    if tool == "mcp__homeassistant__turn_on":
        assert p.decide(tool, args).rule == "house_unclassed"          # no row: treated like a lock
        p.house_table = {"light.kitchen": {"class": "comfort"}}
        assert p.decide(tool, args).rule == "house_guests_off"         # the switch is off until answered
        p.guest_house_allowed = True
    assert p.decide(tool, args).behavior == "allow"


@pytest.mark.parametrize("tool,rule", [
    ("mcp__gmail__search_threads", "owner_unlock_needed"), ("mcp__calendar__list_events", "owner_unlock_needed"),
    ("mcp__memory__write", "owner_unlock_needed"), ("Bash", "developer_tools_off"), ("Write", "developer_tools_off"),
    ("mcp__shop__checkout", "never_moves_money"), ("mcp__bank__transfer_funds", "never_moves_money"),
    ("mcp__body__warp", "unknown_body_tool")])
def test_guest_is_refused(tool, rule):
    p, _ = make()
    d = p.decide(tool, {})
    assert d.behavior == "deny" and d.rule == rule and d.reason


def test_owner_tools_money_and_developer_switch():
    p, _ = make(config=OWNER_TABLE)
    p.unlock_owner()
    assert p.decide("mcp__gmail__search_threads", {}).behavior == "allow"
    assert p.decide("mcp__shop__add_to_cart", {"item": "tea"}).behavior == "allow"       # preparing the cart is fine
    for tool in ("mcp__shop__checkout", "mcp__shop__place_order", "mcp__pay__send_money", "mcp__x__buy_now"):
        d = p.decide(tool, {})
        assert d.behavior == "deny" and "never moves money" in d.reason
    assert p.decide("Bash", {"command": "ls"}).behavior == "deny"
    # revision C (Q15): there is no developer switch; setting the old attribute changes nothing
    p.developer_switch = True
    assert p.decide("Bash", {"command": "ls"}).rule == "developer_tools_off"
    assert p.decide("Read", {"file_path": "/home/risha/memory/people.md"}).behavior == "deny"


def test_owner_only_place_changes_and_stop_is_always_allowed():
    p, _ = make()
    assert p.decide("mcp__body__places", {"op": "list"}).allowed
    assert p.decide("mcp__body__places", {"op": "forget", "name": "desk"}).rule == "owner_only_op"
    p.unlock_owner()
    assert p.decide("mcp__body__places", {"op": "forget", "name": "desk"}).allowed
    p.lock()
    p.start_remote_session("the owner")
    p.spend.add(1e9)
    p.config = None                                            # even a broken policy lets stop through
    assert p.decide("mcp__body__stop", {}).allowed and p.decide("stop").allowed
    d = p.decide("mcp__body__look", {})
    assert d.behavior == "deny" and d.rule == "internal_error"                           # everything else fails closed


def test_crest_position_rules_camera_and_microphones():
    dev = Devices.simulated()
    p, _ = make(devices=dev)
    assert p.camera_available() == (True, "") and p.microphones_available() == (True, "")
    dev.crest.set("half")
    d = p.decide("mcp__body__see", {"mode": "glance"})
    assert (d.behavior, d.reason) == ("deny", "shutter closed") and p.decide("mcp__body__hear_direction").allowed
    dev.crest.set("flat")
    assert p.decide("mcp__body__hear_direction").reason == "microphones off"
    assert p.decide("mcp__body__look", {"target": "sound"}).reason == "microphones off"
    assert p.decide("mcp__body__go_to", {"target": "voice"}).reason == "microphones off"
    assert p.decide("mcp__body__look", {"target": "angles"}).allowed and p.decide("mcp__body__say", {"text": "hi"}).allowed


def test_remote_session_disclosure_and_camera():
    p, _ = make()
    info = p.start_remote_session("the owner")
    assert info["announce"] == "Remote session from the owner" and info["light"]["colour"] == "violet"
    assert info["silent_mode"] is False
    for tool in ("mcp__body__look", "mcp__body__say", "mcp__body__see", "WebSearch"):
        d = p.decide(tool, {})
        assert d.behavior == "deny" and d.rule == "remote_undisclosed"
    assert p.decide("mcp__body__stop").allowed and p.decide("mcp__body__status").allowed
    p.mark_disclosed()
    assert p.decide("mcp__body__say", {"text": "hello"}).allowed
    d = p.decide("mcp__body__see", {})
    # revision C (Q18): a crown hold at the robot after the announcement allows the camera for the session
    assert d.behavior == "deny" and "until a person at the robot holds my crown" in d.reason
    assert p.enable_remote_camera(hold_s=1.0)
    assert p.decide("mcp__body__see", {}).allowed
    p.devices.crest.set("half")                                # the crest always wins
    assert p.decide("mcp__body__see", {}).reason == "shutter closed"
    p.end_remote_session()
    assert not p.remote_active and not p.remote_camera_enabled
    assert p.decide("mcp__body__light", {"pattern": "solid", "colour": "violet"}).rule == "violet_reserved"
    kinds = [e["kind"] for e in p.audit.entries]
    assert [k for k in kinds if k.startswith("remote")] == ["remote_start", "remote_disclosed", "remote_camera_enabled", "remote_end"]


def test_quiet_hours_soften_speech_and_block_the_knock():
    p, clock = make(hour=23)
    assert p.quiet_hours_now()
    d = p.decide("mcp__body__say", {"text": "hello", "style": "bright"})
    assert d.allowed and d.updated_input == {"text": "hello", "style": "soft"} and "quiet hours" in d.reason
    assert p.decide("mcp__body__knock", {"taps": 2}).rule == "quiet_hours"
    assert p.decide("mcp__body__look", {}).allowed
    clock.advance(9 * 3600)                                    # 08:00
    assert not p.quiet_hours_now() and p.decide("mcp__body__knock", {"taps": 2}).allowed
    assert p.decide("mcp__body__say", {"text": "hello", "style": "bright"}).updated_input is None


@sim_test
async def test_confirmation_for_anything_that_sends_deletes_or_shares():
    asked = []

    async def yes(req: ConfirmRequest):
        asked.append(req)
        return True

    p, clock = make(confirm=yes, config=OWNER_TABLE)
    p.unlock_owner()
    args = {"to": "someone", "body": "On my way"}
    assert p.decide("mcp__mail__send_email", args).behavior == "ask"
    d = await p.authorize("mcp__mail__send_email", args)
    assert d.allowed and d.rule == "confirmed" and asked[0].tool_name == "mcp__mail__send_email" and asked[0].role == "owner"
    assert p.decide("mcp__mail__send_email", args).allowed                   # the grant covers the same call for 30 s
    assert p.decide("mcp__mail__send_email", {**args, "to": "another"}).behavior == "ask"
    clock.advance(31)
    assert p.decide("mcp__mail__send_email", args).behavior == "ask"
    for tool in ("mcp__drive__delete_file", "mcp__photos__share_album", "mcp__chat__post_message"):
        assert p.decide(tool, {}).behavior == "ask"
    assert p.decide("mcp__mail__search", {}).allowed


@sim_test
async def test_confirmation_refused_timed_out_or_impossible():
    async def no(req):
        return False

    async def never(req):
        await asyncio.sleep(3600)

    async def broken(req):
        raise RuntimeError("microphone unplugged")

    for hook, why in ((no, "the owner said no"), (never, "no answer in time"), (broken, "could not be asked"),
                      (None, "nobody is set up to confirm")):
        p, _ = make(confirm=hook)
        p.unlock_owner()
        d = await p.authorize("mcp__mail__send_email", {"to": "x"})
        assert d.behavior == "deny" and why in d.reason
        assert p.audit.of_kind("confirmation")[-1]["answer"] is False

    async def slow_yes(req):                                   # the unlock runs out while the owner thinks
        clock.advance(31 * 60)
        return True
    p, clock = make(confirm=slow_yes)
    p.unlock_owner()
    d = await p.authorize("mcp__mail__send_email", {"to": "x"})
    assert d.behavior == "deny" and "unlock ran out" in d.reason


def test_spend_cap_warns_once_at_80_percent_and_stops_at_the_cap():
    warned, capped = [], []
    clock = FakeClock()
    meter = SpendMeter(10.0, 0.8, clock, on_warning=lambda m: warned.append(m.total_usd), on_cap=lambda m: capped.append(1))
    p, _ = make(clock=clock, spend=meter, config=OWNER_TABLE)
    p.unlock_owner()
    assert meter.add(7.99) == "ok" and not warned and meter.may_spend()
    assert meter.add(0.02) == "warn" and warned == [pytest.approx(8.01)]
    assert meter.add(1.0) == "warn" and len(warned) == 1 and meter.remaining_usd == pytest.approx(0.99)
    assert p.decide("mcp__gmail__search_threads", {}).allowed
    assert meter.add(1.0) == "capped" and capped == [1] and not meter.may_spend()
    d = p.decide("mcp__gmail__search_threads", {})
    assert d.behavior == "deny" and d.rule == "spend_cap"
    assert p.decide("mcp__body__look", {}).allowed and p.summary()["spend_state"] == "capped"
    clock.advance(31 * 24 * 3600)                              # next month
    assert meter.state == "ok" and meter.total_usd == 0 and meter.add(9.0) == "warn" and len(warned) == 2


def test_spend_meter_survives_a_restart(tmp_path):
    clock = FakeClock()
    path = tmp_path / "spend.json"
    m = SpendMeter(20.0, 0.8, clock, path=path)
    m.add(17.0, "voice turns")
    again = SpendMeter(20.0, 0.8, clock, path=path)
    assert again.total_usd == 17.0 and again.warned and again.state == "warn"


def test_audit_log_is_json_lines_with_every_decision(tmp_path):
    path = tmp_path / "audit.jsonl"
    clock = FakeClock()
    p, _ = make(clock=clock, audit=AuditLog(path, clock))
    p.decide("mcp__body__say", {"text": "x" * 1000})
    p.decide("mcp__gmail__send_email", {"to": "x"}, layer="can_use_tool")
    p.unlock_owner()
    p.decide("mcp__gmail__send_email", {"to": "x"})
    lines = [json.loads(line) for line in path.read_text().splitlines()]
    assert [(e["kind"], e.get("decision")) for e in lines] == [("decision", "allow"), ("decision", "deny"),
                                                              ("unlock", None), ("decision", "ask")]
    assert lines[0]["ts"].startswith("2026-12-01T") and lines[0]["role"] == "guest" and lines[0]["layer"] == "hook"
    assert len(lines[0]["input"]["text"]) < 400 and lines[0]["input"]["text"].endswith("(1000 chars)")
    assert lines[1]["layer"] == "can_use_tool" and lines[1]["rule"] == "owner_unlock_needed" and lines[3]["role"] == "owner"


def test_hook_and_can_use_tool_shapes_for_the_agent_sdk():
    pytest.importorskip("claude_agent_sdk")
    _hook_shapes()


@sim_test
async def _hook_shapes():
    from claude_agent_sdk import PermissionResultAllow, PermissionResultDeny

    async def yes(req):
        return True
    p, clock = make(confirm=yes, hour=23)
    out = await p.pre_tool_use_hook({"hook_event_name": "PreToolUse", "tool_name": "mcp__body__look", "tool_input": {}}, "tu1", None)
    assert out == {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow"}}
    out = await p.pre_tool_use_hook({"tool_name": "mcp__body__say", "tool_input": {"text": "hi", "style": "plain"}}, "tu2", None)
    assert out["hookSpecificOutput"]["updatedInput"] == {"text": "hi", "style": "soft"}
    out = await p.pre_tool_use_hook({"tool_name": "mcp__gmail__search", "tool_input": {}}, "tu3", None)
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny" and "unlock" in out["hookSpecificOutput"]["permissionDecisionReason"]
    p.unlock_owner()
    out = await p.pre_tool_use_hook({"tool_name": "mcp__gmail__send_email", "tool_input": {"to": "x"}}, "tu4", None)
    assert out["hookSpecificOutput"]["permissionDecision"] == "ask"
    res = await p.can_use_tool("mcp__gmail__send_email", {"to": "x"}, None)
    assert isinstance(res, PermissionResultAllow) and res.behavior == "allow"
    res = await p.can_use_tool("mcp__shop__checkout", {}, None)
    assert isinstance(res, PermissionResultDeny) and "never moves money" in res.message
    res = await p.can_use_tool("mcp__body__say", {"text": "hi", "style": "bright"}, None)
    assert isinstance(res, PermissionResultAllow) and res.updated_input == {"text": "hi", "style": "soft"}
    # a hook that breaks inside must deny, not fall through (hooks fail open in the SDK)
    out = await p.pre_tool_use_hook(None, "tu5", None)
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"
    p.audit = None
    res = await p.can_use_tool("mcp__body__look", {}, None)
    assert isinstance(res, PermissionResultDeny)


@sim_test
async def test_policy_in_front_of_the_tools():
    s = await Stack.make(policy=True, hour=23)
    call = s.box.call_tool
    r = await call("say", {"text": "Good evening.", "style": "bright"})
    assert "Speaking now" in r.text and "(soft)" in r.text and "quiet hours: speaking soft" in r.text
    assert s.body.devices.speaker.spoken[-1]["style"] == "soft" and s.body.devices.speaker.spoken[-1]["volume"] == 0.3
    r = await call("knock", {"taps": 2})
    assert r.is_error and r.text.startswith("Quiet hours (22:00 to 07:00): no knock now")
    s.body.devices.crest.set("half")
    assert (await call("see", {})).text == "Shutter closed."
    s.body.devices.crest.set("up")
    info = s.policy.start_remote_session("the owner")
    assert s.body.remote_session
    assert (await call("look", {})).text == "The remote session has not been announced yet."
    assert not (await call("stop", {})).is_error
    s.policy.mark_disclosed()
    r = await call("see", {})
    assert r.is_error and "until a person at the robot holds my crown" in r.text and s.body.devices.camera.frames == 0
    r = await call("light", {"pattern": "solid", "colour": "white"})       # no light change in a session (B11)
    assert r.is_error and "violet for the whole remote session" in r.text and s.mcu.lights["colour"] != 1
    assert s.policy.enable_remote_camera(hold_s=1.0)                     # revision C (Q18): a crown hold
    assert not (await call("see", {})).is_error
    # each remote photo is marked in the room: a shutter chime and a white flash of both eyes
    assert s.body.devices.speaker.sounds[-1]["name"] == "shutter"
    assert s.body.devices.eyes.log[-1]["what"] == "flash" and s.body.devices.eyes.log[-1]["colour"] == "white"
    s.policy.end_remote_session()
    assert not s.body.remote_session
    decisions = s.policy.audit.of_kind("decision")
    assert all(e["layer"] == "bodyd" for e in decisions) and len(s.policy.audit.of_kind("tool_call")) == s.box.calls
    await s.close()
