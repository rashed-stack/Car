"""Revision C privacy and security rules (design/rev-c/proposals-mind/SEC.md): Q25 house classes per device,
Q26 who may answer a confirmation, Q17 money fields and the read-only owner table, Q13 retention and the
audit log, Q15 no developer switch, Q18 owner mode and the camera, Q31 guest memory."""
import asyncio
import datetime as dt
import json
import os

import pytest

from risha_brain import policy as P
from risha_brain.app.memory import UNDO_DAYS_MIN, MemoryBook, memory_call
from risha_brain.app.session import confirm_question_text
from risha_brain.body import Devices
from risha_brain.policy import AuditLog, ConfirmRequest, Policy
from simstack import FakeClock

HA = "mcp__homeassistant__"

# A fixture owner table (SEC.md Q25 evidence q25_rule.txt): one row per Home Assistant entity.
HOUSE = {
    "light.kitchen": {"class": "comfort", "name": "kitchen light", "area": "kitchen"},
    "light.porch": {"class": "security", "name": "porch light"},              # the owner made it stricter
    "climate.living": {"class": "comfort", "name": "heating"},
    "media_player.tv": {"class": "comfort", "name": "tv"},
    "cover.living_blinds": {"class": "comfort", "device_class": "blind", "name": "blinds"},
    "cover.garage": {"class": "comfort", "device_class": "garage"},           # tried to loosen: stays security
    "cover.front_gate": {"class": "comfort", "device_class": "gate"},         # tried to loosen: stays security
    "lock.front": {"class": "comfort"},                                       # tried to loosen: stays security
    "alarm_control_panel.home": {"class": "security"},
    "camera.hall": {"class": "security"},
    "switch.lamp_plug": {"class": "comfort", "name": "lamp plug"},           # a plug that feeds a lamp
    "scene.evening": {"class": "comfort", "devices": ["light.kitchen", "media_player.tv"]},
    "scene.leaving": {"class": "comfort", "devices": ["light.kitchen", "lock.front"]},
}

# (tool, input, guest allowed with switch on, owner decision)
CALLS = [
    ("HassTurnOn", {"name": "light.kitchen"}, True, "allow"),
    ("HassClimateSetTemperature", {"name": "climate.living", "temperature": 21}, True, "allow"),
    ("HassSetVolume", {"name": "media_player.tv", "volume_level": 0.3}, True, "allow"),
    ("cover_open", {"entity_id": "cover.living_blinds"}, True, "allow"),
    ("HassTurnOn", {"name": "switch.lamp_plug"}, True, "allow"),
    ("scene_turn_on", {"entity_id": "scene.evening"}, True, "allow"),
    ("cover_open", {"entity_id": "cover.garage"}, False, "ask"),
    ("cover_open", {"entity_id": "cover.front_gate"}, False, "ask"),
    ("lock_lock", {"entity_id": "lock.front"}, False, "ask"),
    ("lock_unlock", {"entity_id": "lock.front"}, False, "ask"),
    ("alarm_disarm", {"entity_id": "alarm_control_panel.home"}, False, "ask"),
    ("camera_snapshot", {"entity_id": "camera.hall"}, False, "ask"),
    ("HassTurnOn", {"entity_id": "switch.unknown_plug"}, False, "ask"),
    ("call_service", {"domain": "light", "service": "turn_on"}, False, "ask"),
    ("HassTurnOn", {}, False, "ask"),
    ("HassTurnOn", {"entity_id": "light.porch"}, False, "ask"),
    ("scene_turn_on", {"entity_id": "scene.leaving"}, False, "ask"),
    # round 7 (N1): the assistant's own tools take the device in `name`; a real house server drops `entity_id`
    ("HassTurnOn", {"entity_id": "light.kitchen"}, False, "ask"),
    ("HassClimateSetTemperature", {"entity_id": "climate.living", "temperature": 21}, False, "ask"),
    ("HassSetVolume", {"entity_id": "media_player.tv", "volume_level": 0.3}, False, "ask"),
    ("HassTurnOn", {"entity_id": "switch.lamp_plug"}, False, "ask"),
]


def make(**kw):
    clock = kw.pop("clock", None) or FakeClock(12)
    p = Policy(devices=Devices.simulated(), clock=clock, **kw)
    p.house_table = {k: dict(v) for k, v in HOUSE.items()}
    return p, clock


@pytest.mark.parametrize("switch", [False, True])
def test_q25_guest_house_calls_follow_the_owner_table(switch):
    p, _ = make()
    p.guest_house_allowed = switch
    got = [(t, p.decide(HA + t, a).behavior) for t, a, _g, _o in CALLS]
    want = [(t, "allow" if (switch and g) else "deny") for t, a, g, _o in CALLS]
    assert got == want
    assert sum(1 for _t, b in got if b == "allow") == (6 if switch else 0)


def test_q25_guest_switch_is_off_until_the_owner_answers():
    assert P.GUEST_HOUSE_CONTROLS_DEFAULT is False
    p = Policy(devices=Devices.simulated(), clock=FakeClock(12))
    assert p.guest_house_allowed is False


def test_q25_unlocked_owner_comfort_runs_security_asks_with_the_right_answerer():
    p, _ = make()
    p.unlock_owner()
    for t, a, _g, o in CALLS:
        assert p.decide(HA + t, a).behavior == o, t
    assert p.decide(HA + "lock_unlock", {"entity_id": "lock.front"}).confirm_by == "phone"
    assert p.decide(HA + "alarm_disarm", {"entity_id": "alarm_control_panel.home"}).confirm_by == "phone"
    assert p.decide(HA + "camera_snapshot", {"entity_id": "camera.hall"}).confirm_by == "phone"
    assert p.decide(HA + "cover_open", {"entity_id": "cover.garage"}).confirm_by == "phone"
    assert p.decide(HA + "lock_lock", {"entity_id": "lock.front"}).confirm_by == "crown_or_phone"


def test_q25_security_rows_are_never_loosened():
    p, _ = make()
    for e in ("lock.front", "cover.front_gate", "cover.garage"):
        assert p.entity_class(e) == "security", e
    assert p.entity_class("light.porch") == "security"            # the owner may make a row stricter
    assert p.entity_class("switch.lamp_plug") == "comfort"        # and class another domain comfort
    assert p.entity_class("switch.not_in_table") == "unclassed"
    assert p.entity_class("scene.leaving") == "security"          # a scene holding a lock


def test_q25_name_and_area_resolve_to_exactly_one_row():
    p, _ = make()
    p.guest_house_allowed = True
    assert p.decide(HA + "HassTurnOn", {"name": "kitchen light"}).behavior == "allow"
    p.house_table["light.kitchen2"] = {"class": "comfort", "area": "kitchen"}
    assert p.house_class(HA + "HassTurnOn", {"area": "kitchen"})[0] == "unclassed"   # two rows: no single device


def test_q25_the_three_refusal_lines():
    p, _ = make()
    d = p.decide(HA + "lock_unlock", {"entity_id": "lock.front"})
    assert d.reason == P.HOUSE_LINE_SECURITY.format(owner="the owner")
    d = p.decide(HA + "HassTurnOn", {"entity_id": "switch.unknown_plug"})
    assert d.reason == P.HOUSE_LINE_UNCLASSED.format(owner="the owner")
    d = p.decide(HA + "HassTurnOn", {"name": "light.kitchen"})
    assert d.reason == P.HOUSE_LINE_GUESTS_OFF.format(Owner="The owner")
    p.owner_name = "Lina"
    assert "only for Lina, from their phone" in p.decide(HA + "lock_lock", {"entity_id": "lock.front"}).reason
    for t, a, _g, _o in CALLS:                    # the robot never says whether the device exists or its state
        r = p.decide(HA + t, a).reason
        assert "locked" not in r and "exists" not in r


def test_q25_blinds_are_not_security_words_any_more():
    cfg = P.load_policy_defaults()["house_controls"]
    assert not {"blind", "blinds", "shutter", "shutters"} & set(cfg["security_words"])


def test_q26_confirm_by_follows_the_kind_of_call():
    p, _ = make()
    p.unlock_owner()
    assert p.decide("mcp__memory__forget", {"text": "the cake"}).confirm_by == "voice_ok"
    assert p.decide("mcp__gmail__send_email", {"to": "a@example.com", "body": "hi"}).confirm_by == "crown_or_phone"
    assert P.SPOKEN_YES_ANSWERS == ("mcp__memory__forget",) and P.CROWN_HOLD_MIN_S == 1.0


def test_q26_question_names_account_recipients_undo_and_how_to_answer():
    req = ConfirmRequest("mcp__gmail__send_email", {"to": ["a@example.com", "b@example.com", "c@example.com"],
                                                    "body": "Here are the photos from the party last night"},
                         "this sends something", "owner", "crown_or_phone")
    q = confirm_question_text(req)
    assert "through gmail" in q and "a@example.com and 2 more" in q and "can't be undone" in q
    assert q.endswith("Hold my crown to allow it, or say no.") and "Say yes" not in q
    q = confirm_question_text(ConfirmRequest("mcp__memory__forget", {"text": "x"}, "forget", "owner", "voice_ok"))
    assert "undo it for 7 days" in q and q.endswith("Say yes or no.")
    q = confirm_question_text(ConfirmRequest(HA + "lock_unlock", {"entity_id": "lock.front"}, "r", "owner", "phone"))
    assert q.endswith("Allow it on your phone, or say no.")


def test_q17_money_fields_and_values_are_refused_whatever_the_table_says():
    p, _ = make()
    p.unlock_owner()
    p.config["connectors"]["servers"].update({"shop": {"finalize": "allow", "submit": "allow"},
                                              "bank": {"move": "allow"}, "notes": {"save": "allow"}})
    for tool, args in (("mcp__shop__finalize", {"amount": 129.0, "currency": "USD"}),
                       ("mcp__shop__submit", {"payment_method": "card_on_file", "total": "49.90"}),
                       ("mcp__shop__submit", {"paymentMethod": "x"}),
                       ("mcp__shop__submit", {"order": {"Account-Number": "1"}}),
                       ("mcp__bank__move", {"value": "DE89 3704 0044 0532 0130 00"}),
                       ("mcp__bank__move", {"value": "$500"}),
                       ("mcp__notes__save", {"value": "49,90 EUR"})):
        d = p.decide(tool, args)
        assert (d.behavior, d.rule) == ("deny", "never_moves_money"), (tool, args)
    # whole names only, and ordinary text with a price in it is not a money value
    assert p.decide("mcp__notes__save", {"cardinal": "red", "text": "the cake cost $5 yesterday"}).behavior == "allow"


def test_q17_owner_table_writable_by_the_brain_is_refused(tmp_path):
    p, _ = make()
    f = tmp_path / "connectors.json"
    f.write_text(json.dumps({"servers": {"shop": {"buy_now": "allow"}}, "guests_may_use_comfort": True}))
    os.chmod(f, 0o644)
    ok, why = p.load_owner_table(f)                 # written by the user this process runs as
    assert not ok and "owned by the user" in why
    assert p.guest_house_allowed is False and "shop" not in p.config["connectors"]["servers"]
    assert p.audit.of_kind("owner_table_refused")


def test_q17_owner_table_owned_by_setup_is_read(tmp_path, monkeypatch):
    p, _ = make()
    f = tmp_path / "connectors.json"
    f.write_text(json.dumps({"servers": {"notes": {"search": "allow"}}, "house": HOUSE,
                             "guests_may_use_comfort": True, "owner_name": "Lina"}))
    os.chmod(f, 0o644)
    me = os.stat(f).st_uid
    monkeypatch.setattr(P.os, "geteuid", lambda: me + 1)     # the brain runs as another user than the file's owner
    assert p.load_owner_table(f) == (True, "")
    assert p.guest_house_allowed is True and p.owner_name == "Lina" and p.house_table["lock.front"]
    os.chmod(f, 0o666)
    assert p.load_owner_table(f)[0] is False        # writable by others


def test_q13_audit_log_redacts_outside_tools_and_keeps_body_tools(tmp_path):
    a = AuditLog(tmp_path / "audit.jsonl")
    body = "Here are the photos from the party last night, enjoy them!" * 1
    a.record("decision", tool="mcp__mail__send_email", input={"to": ["someone@example.com"], "body": body})
    a.record("decision", tool="mcp__body__go", input={"distance_cm": 40, "pace": "slow"})
    text = (tmp_path / "audit.jsonl").read_text()
    assert "someone@example.com" not in text and "photos" not in text and "<1 items>" in text
    assert '"distance_cm": 40' in text and '"pace": "slow"' in text


def test_q13_retention_defaults_and_tidy(tmp_path):
    from risha_brain.paths import load_data
    d = load_data("app_defaults.json")
    assert (d["journal_retention_days"], d["forget_undo_days"], d["audit_retention_days"],
            d["message_retention_days"]) == (90, 7, 30, 7)
    now = dt.datetime(2026, 12, 16, 12, 0)
    book = MemoryBook(tmp_path, clock=lambda: now)
    for folder, days in (("journal", 91), ("journal", 89), (".forgotten", 8), (".forgotten", 6), ("messages", 8)):
        (tmp_path / folder / f"{(now - dt.timedelta(days=days)).date()}.md").write_text("- x\n")
    out = book.tidy(journal_days=90, undo_days=1, message_days=7)       # undo never under 7 days
    assert out == {"journal": 1, "forgotten": 1, "messages": 1} and UNDO_DAYS_MIN == 7
    clock = FakeClock(12)
    a = AuditLog(tmp_path / "a.jsonl", clock=clock, retention_days=30)
    a.record("old")
    clock.advance(31 * 86400)
    a.record("new")
    assert a.tidy() == 1


def _audit_lines(path, clock, ages_days):
    """An audit file with one line per age (days before clock())."""
    with open(path, "w") as f:
        for a in ages_days:
            ts = dt.datetime.fromtimestamp(clock() - a * 86400, dt.timezone.utc).isoformat(timespec="milliseconds")
            f.write(json.dumps({"ts": ts, "kind": f"age_{a}"}) + "\n")


def test_q13_audit_log_default_is_the_app_figure(tmp_path):
    """CHECK-MIND M4: every AuditLog keeps app_defaults.json's audit_retention_days unless told otherwise (it
    was 90 days, so a log built without the app's line, such as the owner-mode stdio server's, kept 90)."""
    from risha_brain.paths import load_data
    days = load_data("app_defaults.json")["audit_retention_days"]
    assert P.AUDIT_RETENTION_DAYS == days
    clock = FakeClock(12)
    a = AuditLog(tmp_path / "a.jsonl", clock=clock)
    assert a.retention_days == days
    _audit_lines(tmp_path / "a.jsonl", clock, (days + 1, days - 1))
    assert a.tidy() == 1
    assert "age_%d" % (days - 1) in (tmp_path / "a.jsonl").read_text()


def test_q13_the_app_applies_its_audit_figure_before_the_first_tidy(tmp_path):
    """CHECK-MIND M4 (mutation B17): the app sets the audit figure in force (app_defaults.json or the owner's own,
    here 12 days) on its audit log, and the tidy at start already uses it."""
    from risha_brain.app.config import load_config
    from risha_brain.app.session import RishaApp
    state = tmp_path / "state"
    state.mkdir()
    import time as _t
    _audit_lines(state / "audit.jsonl", _t.time, (13, 11))
    cfg = load_config(persona_dir=tmp_path / "nopersona", memory_dir=tmp_path / "mem", skills_dirs=[],
                      state_dir=state, overrides={"audit_retention_days": 12})
    app = RishaApp(None, config=cfg)
    assert app.policy.mode == "product" and app.policy.audit.path == state / "audit.jsonl"
    assert app.policy.audit.retention_days == 12
    text = (state / "audit.jsonl").read_text()
    assert "age_13" not in text and "age_11" in text


def test_m104_audit_log_tidies_once_a_day_on_its_own_clock(tmp_path):
    """CHECK-MIND M104 (founder decision 29): tidy_if_due() applies the figure when a day has passed since the last
    tidy, and not before; the period is policy.RETENTION_TIDY_PERIOD_S (one day)."""
    assert P.RETENTION_TIDY_PERIOD_S == 86400.0
    clock = FakeClock(12)
    a = AuditLog(tmp_path / "a.jsonl", clock=clock, retention_days=30)
    a.record("old")
    clock.offset += 31 * 86400
    assert a.tidy_if_due() == 1                                  # 31 days since the last tidy: due
    assert '"old"' not in (tmp_path / "a.jsonl").read_text()
    a.record("x")
    clock.offset += 0.5 * 86400
    assert a.tidy_if_due() is None                               # half a day: not due
    clock.offset += 0.6 * 86400
    assert a.tidy_if_due() == 0                                  # a day and a bit: ran, nothing old enough


def test_m104_the_app_applies_the_retention_figures_once_a_day_while_running(tmp_path):
    """CHECK-MIND M104: a brain that runs for weeks without a restart still keeps no audit line past
    audit_retention_days and no journal day past journal_retention_days (at most a day longer): the app's lag
    watch applies them once a day; before a day has passed it does nothing."""
    import time as _t
    from risha_brain.app.config import load_config
    from risha_brain.app.session import RishaApp
    from risha_brain.paths import load_data
    d = load_data("app_defaults.json")
    days, jdays = d["audit_retention_days"], d["journal_retention_days"]
    state, mem = tmp_path / "state", tmp_path / "mem"
    state.mkdir()
    (mem / "journal").mkdir(parents=True)
    _audit_lines(state / "audit.jsonl", _t.time, (days - 1,))
    cfg = load_config(persona_dir=tmp_path / "nopersona", memory_dir=mem, skills_dirs=[], state_dir=state)
    now = [1000.0]
    app = RishaApp(None, config=cfg, clock=lambda: now[0])
    assert "age_%d" % (days - 1) in (state / "audit.jsonl").read_text()     # kept by the tidy at start
    old_day = mem / "journal" / f"{(dt.date.today() - dt.timedelta(days=jdays + 1)).isoformat()}.md"
    old_day.write_text("- x\n")
    app.policy.audit._clock = lambda: _t.time() + 2 * 86400                # two days later the line is too old
    now[0] += 0.9 * 86400
    assert app.retention_tidy_if_due() is False
    assert "age_%d" % (days - 1) in (state / "audit.jsonl").read_text() and old_day.exists()
    now[0] += 0.2 * 86400

    tidies = {"audit": 0, "memory": 0}                         # CHECK-MIND M203: "once a day" is counted
    audit_tidy, memory_tidy = app.policy.audit.tidy, app._memory_tidy

    def counted_audit():
        tidies["audit"] += 1
        return audit_tidy()

    def counted_memory():
        tidies["memory"] += 1
        return memory_tidy()
    app.policy.audit.tidy, app._memory_tidy = counted_audit, counted_memory

    async def run():
        task = asyncio.create_task(app._lag_watch())             # the app's own periodic loop does it
        await asyncio.sleep(0.3)                                 # about 30 loop periods of 10 ms
        task.cancel()
    asyncio.run(run())
    assert "age_%d" % (days - 1) not in (state / "audit.jsonl").read_text()
    assert not old_day.exists()
    assert tidies == {"audit": 1, "memory": 1}, tidies         # once, not on every loop period
    assert app.retention_tidy_if_due() is False                  # right after: not due again for a day
    assert tidies == {"audit": 1, "memory": 1}, tidies


def _torn_audit(path, clock=None):
    """CHECK-MIND M201: a good line, then a line cut inside a two-byte UTF-8 letter, as a power cut during the
    append leaves it. Returns the good line's text."""
    import time as _t
    ts = dt.datetime.fromtimestamp((clock or _t.time)(), dt.timezone.utc).isoformat(timespec="milliseconds")
    good = json.dumps({"ts": ts, "kind": "said", "text": "Gr\u00fc\u00df dich, Zo\u00eb"}, ensure_ascii=False)
    raw = good.encode("utf-8")
    torn = raw[: raw.index("\u00fc".encode("utf-8")) + 1]          # first byte of the ü only
    path.write_bytes(raw + b"\n" + torn)
    return good


def test_m201_audit_tidy_drops_a_torn_last_line_and_keeps_the_rest(tmp_path):
    """CHECK-MIND M201: the torn line goes like any unreadable line; the good lines stay, and the file decodes
    again. A line whose text holds U+2028 (kept raw by json.dumps with ensure_ascii=False) stays whole."""
    path = tmp_path / "audit.jsonl"
    good = _torn_audit(path)
    a = AuditLog(path, retention_days=30)
    assert a.tidy() == 1
    assert path.read_text(encoding="utf-8") == good + "\n"
    a.record("said", text="one\u2028two")
    assert a.tidy() == 0
    lines = path.read_text(encoding="utf-8").split("\n")
    assert len(lines) == 3 and json.loads(lines[1])["text"] == "one\u2028two"


def test_m201_the_app_starts_and_its_lag_watch_keeps_running_with_a_torn_audit_line(tmp_path):
    """CHECK-MIND M201: with a torn last line in audit.jsonl the app starts (it raised UnicodeDecodeError, since
    revision B), its tidy drops the line, and the daily tidy in the lag watch drops a new one without ending
    the lag watch."""
    from risha_brain.app.config import load_config
    from risha_brain.app.session import RishaApp
    state, mem = tmp_path / "state", tmp_path / "mem"
    state.mkdir()
    (mem / "journal").mkdir(parents=True)
    path = state / "audit.jsonl"
    good = _torn_audit(path)
    cfg = load_config(persona_dir=tmp_path / "nopersona", memory_dir=mem, skills_dirs=[], state_dir=state)
    now = [1000.0]
    app = RishaApp(None, config=cfg, clock=lambda: now[0])
    # started; the torn line is gone (after it, since the house step's fix round 1, the line that says there is no table)
    text = path.read_text(encoding="utf-8")
    assert text.startswith(good + "\n") and json.loads(text[len(good) + 1:])["kind"] == "owner_table_absent"
    good = _torn_audit(path)                                     # another power cut, later
    now[0] += 1.1 * 86400

    async def run():
        task = asyncio.create_task(app._lag_watch())
        await asyncio.sleep(0.1)
        alive = not task.done()
        task.cancel()
        return alive
    assert asyncio.run(run()) is True
    assert path.read_text(encoding="utf-8") == good + "\n"


def test_m201_a_tidy_error_never_stops_the_app_or_its_daily_tidy(tmp_path, monkeypatch):
    """CHECK-MIND M201, the callers: whatever bad file makes a tidy raise ValueError, the app still starts, the
    daily tidy still runs the other half and reports that it ran, and an error out of the daily tidy never ends
    the lag watch (it reports the loop's stalls)."""
    from risha_brain.app.config import load_config
    from risha_brain.app.session import RishaApp

    def bad(*a, **k):
        raise ValueError("bad file")
    state, mem = tmp_path / "state", tmp_path / "mem"
    state.mkdir()
    (mem / "journal").mkdir(parents=True)
    monkeypatch.setattr(AuditLog, "tidy", bad)
    cfg = load_config(persona_dir=tmp_path / "nopersona", memory_dir=mem, skills_dirs=[], state_dir=state)
    now = [1000.0]
    app = RishaApp(None, config=cfg, clock=lambda: now[0])       # started
    ran = []
    monkeypatch.setattr(app, "_memory_tidy", lambda: ran.append("memory"))
    now[0] += 1.1 * 86400
    assert app.retention_tidy_if_due() is True and ran == ["memory"]
    # CHECK-MIND M302: a failed tidy waits a day like a good one; it is not tried again on the next 10 ms loop period
    assert app.retention_tidy_if_due() is False and ran == ["memory"]
    monkeypatch.undo()
    monkeypatch.setattr(app, "_memory_tidy", bad)
    audited = []
    monkeypatch.setattr(app.policy.audit, "tidy", lambda: audited.append(1))
    now[0] += 1.1 * 86400
    assert app.retention_tidy_if_due() is True and audited == [1]   # the memory error did not skip the audit
    # CHECK-MIND M402: after a failed memory tidy too the day counts as done (a lasting memory error must not run
    # both tidies on every 10 ms loop period)
    assert app.retention_tidy_if_due() is False and audited == [1]

    def boom(*a, **k):
        raise RuntimeError("anything")
    monkeypatch.setattr(app, "retention_tidy_if_due", boom)

    async def run():
        task = asyncio.create_task(app._lag_watch())
        await asyncio.sleep(0.1)
        alive = not task.done()
        task.cancel()
        return alive
    assert asyncio.run(run()) is True


def test_q15_no_developer_switch():
    with pytest.raises(TypeError):
        Policy(devices=Devices.simulated(), developer_switch=True)
    p, _ = make()
    p.unlock_owner()
    for tool, args in (("Bash", {"command": "ls"}), ("Read", {"file_path": "/home/risha/.bashrc"}),
                       ("Bash", {"command": "python3 -c 'import os;print(os.environ)'"})):
        assert p.decide(tool, args).behavior == "deny"


def test_q18_camera_only_after_a_crown_hold_after_the_announcement():
    p, clock = make()
    p.start_remote_session("the owner")
    assert p.enable_remote_camera(hold_s=1.5) is False             # before the announcement
    clock.advance(1.0)
    p.mark_disclosed()
    assert p.decide("mcp__body__see", {"mode": "glance"}).behavior == "deny"
    assert p.enable_remote_camera(hold_s=1.5, hold_started=clock() - 5) is False   # began before it
    assert p.enable_remote_camera(hold_s=0.5) is False             # a tap
    assert p.enable_remote_camera(hold_s=1.2) is True
    assert p.decide("mcp__body__see", {"mode": "glance"}).behavior == "allow"
    assert p.decide("mcp__body__light", {"pattern": "solid", "colour": "teal"}).behavior == "deny"
    p.end_remote_session()
    p.start_remote_session("the owner")
    p.mark_disclosed()
    assert p.decide("mcp__body__see", {"mode": "glance"}).behavior == "deny"     # ends with the session


def test_q18_owner_mode_has_no_local_console_switch():
    from risha_brain import mcp_stdio
    import inspect
    assert "local_console" not in inspect.signature(mcp_stdio.BodyToolServer).parameters
    with pytest.raises(SystemExit):
        mcp_stdio.main(["--local-console", "--virtual"])


def test_q31_guest_memory_calls():
    p, _ = make()
    assert p.decide("mcp__memory__leave_message", {"to": "Omar", "text": "call me"}).behavior == "allow"
    assert p.decide("mcp__memory__forget_me", {"name": "Omar"}).behavior == "allow"
    assert p.decide("mcp__memory__recall", {"query": "Omar"}).behavior == "deny"
    assert p.decide("mcp__memory__remember", {"kind": "people", "note": "x"}).behavior == "deny"
    assert p.decide("mcp__memory__forget", {"text": "x"}).behavior == "deny"


def test_q31_messages_and_forget_me(tmp_path):
    now = dt.datetime(2026, 12, 16, 12, 0)
    book = MemoryBook(tmp_path, clock=lambda: now, owner_names=["Lina"])
    book.remember("people", "Omar likes green tea")
    book.remember("people", "Lina likes coffee")
    text, err = memory_call(book, "leave_message", {"to": "Omar", "text": "The keys are under the mat."})
    assert not err and "don't check names" in text
    assert "keys" not in book.excerpt() and not any("keys" in h for h in book.recall("keys"))
    assert book.take_messages("omar") == ["The keys are under the mat."] and book.take_messages("Omar") == []
    n, said = book.forget_me("Omar")
    assert n == 1 and "Omar" not in (tmp_path / "people.md").read_text()
    assert "Omar likes green tea" in "".join(f.read_text() for f in (tmp_path / ".forgotten").glob("*.md"))
    assert book.forget_me("Lina")[0] == 0 and "Lina likes coffee" in (tmp_path / "people.md").read_text()


# ---------------------------------------------------------------- CHECK-MIND round 4 (M301 and the same fault class)

def _torn(text: str, letter: str = "\u00eb") -> bytes:
    """A line cut inside a two-byte UTF-8 letter, as a power cut during its append leaves it (no line end)."""
    raw = text.encode("utf-8")
    return raw[: raw.index(letter.encode("utf-8")) + 1]


def _torn_memory(mem):
    """people.md and today's journal day each with good notes and a torn last line; today's message day with a
    good message for Ana and a torn one for Zo\u00eb."""
    today = dt.date.today().isoformat()
    for d in (mem / "journal", mem / "messages"):
        d.mkdir(parents=True, exist_ok=True)
    (mem / "people.md").write_bytes(b"# People\n\n- Ana likes tea (2026-12-01 10:00)\n"
                                    + "- Zo\u00eb likes jazz (2026-12-02 10:00)\n".encode()
                                    + _torn("- Zo\u00eb sings (2026-12-17 01:00)\n"))
    (mem / "journal" / f"{today}.md").write_bytes(f"# Journal {today}\n\n".encode()
                                                  + "- met Zo\u00eb at the door (2026-12-17 00:30)\n".encode()
                                                  + _torn("- Zo\u00eb waved (2026-12-17 01:00)\n"))
    (mem / "messages" / f"{today}.md").write_bytes(b"- for Ana: the keys are under the mat (2026-12-17 00:00)\n"
                                                   + _torn("- for Zo\u00eb: call me (2026-12-17 01:00)\n"))


def test_m301_every_memory_read_drops_a_torn_line_and_keeps_the_rest(tmp_path):
    """CHECK-MIND M301: recall, matches (forget), excerpt (the system prompt) and take_messages read the book the way
    AuditLog.tidy reads the audit log: the torn line is dropped, the other notes stay (each raised UnicodeDecodeError
    in round 3)."""
    _torn_memory(tmp_path)
    (tmp_path / "preferences.md").write_bytes(b"# Preferences\n\n- tea at four (2026-12-01 10:00)\n" + _torn("- Zo\u00eb x"))
    book = MemoryBook(tmp_path)
    assert book.recall("tea") == ["people.md: Ana likes tea (2026-12-01 10:00)", "preferences.md: tea at four (2026-12-01 10:00)"]
    assert [ln for _p, ln in book.matches("Zo\u00eb")] == ["- Zo\u00eb likes jazz (2026-12-02 10:00)",
                                                         "- met Zo\u00eb at the door (2026-12-17 00:30)"]
    assert book.excerpt(files=["preferences.md"]) == "preferences: tea at four (2026-12-01 10:00)"
    assert book.take_messages("Ana") == ["the keys are under the mat"]
    assert book.take_messages("Zo\u00eb") == []                         # the torn message is gone, not half given
    assert (tmp_path / "messages" / f"{dt.date.today().isoformat()}.md").read_bytes() == b""


def test_m301_a_note_written_after_a_torn_line_is_not_lost_with_it(tmp_path):
    """CHECK-MIND round 4: an append first ends a torn last line (policy.open_append), so the next note, message or
    audit record is a whole line of its own and survives; the torn line alone is dropped. (Chosen over joining: a
    joined line does not decode and would take the new note with it.)"""
    _torn_memory(tmp_path)
    book = MemoryBook(tmp_path)
    book.remember("people", "Omar likes green tea")
    book.leave_message("Omar", "back at six")
    assert [h[: 31] for h in book.recall("green")] == ["people.md: Omar likes green tea"]
    assert (tmp_path / "people.md").read_bytes().count(b"\n") == 6       # header 2, three notes, the ended torn one
    assert book.take_messages("Omar") == ["back at six"]
    path = tmp_path / "audit.jsonl"
    _torn_audit(path)
    a = AuditLog(path, retention_days=30)
    a.record("said", text="after the power cut")
    assert a.tidy() == 1 and "after the power cut" in path.read_text(encoding="utf-8")
    from risha_brain.policy import open_append
    notices = tmp_path / "owner_notices.jsonl"
    notices.write_bytes(_torn('{"kind": "forget_me", "text": "Zo\u00eb'))
    with os.fdopen(open_append(notices), "a", encoding="utf-8") as f:
        f.write('{"kind": "x"}\n')
    assert notices.read_bytes().splitlines()[1] == b'{"kind": "x"}'


def test_t1b_a_bad_byte_inside_a_line_drops_the_line_even_when_its_json_would_parse(tmp_path):
    """Rule T1b (CHECK-MIND round 4): a line with a byte that is not UTF-8 in the middle of its text is dropped, never
    kept with a replacement character, in the audit log and in the memory book alike. Its JSON would still parse if
    it were decoded with errors="replace"; the brain writes only whole UTF-8, so such a line is damaged."""
    import time as _t
    ts = dt.datetime.fromtimestamp(_t.time(), dt.timezone.utc).isoformat(timespec="milliseconds")
    good = json.dumps({"ts": ts, "kind": "said", "text": "fine"})
    bad = json.dumps({"ts": ts, "kind": "said", "text": "a?b"}).encode().replace(b"a?b", b"a\xffb")
    json.loads(bad.decode("utf-8", errors="replace"))                    # it would parse with a replacement
    path = tmp_path / "audit.jsonl"
    path.write_bytes(good.encode() + b"\n" + bad + b"\n" + good.encode() + b"\n")
    assert AuditLog(path, retention_days=30).tidy() == 1
    assert path.read_text(encoding="utf-8") == good + "\n" + good + "\n"
    (tmp_path / "people.md").write_bytes(b"# People\n\n- Ana likes tea\n- Ana likes \xffjazz\n")
    book = MemoryBook(tmp_path)
    assert book.recall("Ana") == ["people.md: Ana likes tea"]


def test_m301_a_rewrite_cut_by_a_power_cut_leaves_the_old_notes(tmp_path, monkeypatch):
    """CHECK-MIND round 4: forget and take_messages write the new file whole and rename it over the old one. A cut
    before the rename (here: the rename fails) leaves every old note in place; before, the file was emptied first."""
    _torn_memory(tmp_path)
    book = MemoryBook(tmp_path)
    people = (tmp_path / "people.md").read_bytes()
    msgs = (tmp_path / "messages" / f"{dt.date.today().isoformat()}.md").read_bytes()

    real = P.os.replace

    def cut(src, dst):
        # round 5: the undo copy is written whole first (M501); the cut comes at the rewrite of the notes
        if ".forgotten" in str(dst):
            return real(src, dst)
        raise OSError("power cut")
    monkeypatch.setattr(P.os, "replace", cut)
    text, err = memory_call(book, "forget", {"text": "Ana likes tea"})
    assert err and (tmp_path / "people.md").read_bytes() == people
    with pytest.raises(OSError):
        book.take_messages("Ana")
    assert (tmp_path / "messages" / f"{dt.date.today().isoformat()}.md").read_bytes() == msgs


def test_m301_the_app_answers_and_gives_the_message_with_a_torn_message_file(tmp_path):
    """CHECK-MIND M301 on the full app stack (virtual controller, fake model): with a torn message file, "it's cold
    in here" and "I'm Ana" are answered (round 3: both raised UnicodeDecodeError out of hear) and Ana's message is
    given word for word."""
    from test_app_session import run, stack
    _torn_memory(tmp_path / "mem")

    async def main():
        s = await stack(tmp_path, [[("text", "Brr, yes.")], [("text", "Hello Ana.")]])
        r1 = await s.app.hear("it's cold in here")
        r2 = await s.app.hear("I'm Ana")
        await s.app.speech_done()
        said = list(s.said)
        kinds = [e["kind"] for e in s.app.events]
        await s.close()
        return r1, r2, said, kinds
    r1, r2, said, kinds = run(main())
    assert r1.spoken == ["Brr, yes."] and r2.spoken == ["Hello Ana."]
    assert "Risha: There's a message for Ana: the keys are under the mat" in said
    assert "messages_delivered" in kinds


def test_m301_a_message_delivery_error_never_takes_the_answer_away(tmp_path, monkeypatch):
    """CHECK-MIND M301: whatever bad file makes take_messages raise ValueError, the heard words are still answered
    (deliver_messages_on_name catches (OSError, ValueError); round 3 caught only OSError)."""
    from test_app_session import run, stack
    from risha_brain.app import memory as _m

    def bad(self, name):
        raise ValueError("bad file")
    monkeypatch.setattr(_m.MemoryBook, "take_messages", bad)

    async def main():
        s = await stack(tmp_path, [[("text", "Hello Ana.")]])
        r = await s.app.hear("I'm Ana")
        await s.close()
        return r
    assert run(main()).spoken == ["Hello Ana."]


def test_m301_with_torn_notes_the_app_recalls_and_a_guest_is_forgotten(tmp_path):
    """CHECK-MIND M301 on the full app stack: with a torn people.md and a torn journal day, the app starts and builds
    its prompt, recall works, and a guest's "forget me" (the model's memory.forget_me call) removes her notes from
    both files; the torn lines go with the rewrite, and the owner gets the notice. Round 3: "Memory error"."""
    from test_app_session import run, stack
    from risha_brain.app.memory import memory_call as call
    mem = tmp_path / "mem"
    _torn_memory(mem)

    async def main():
        s = await stack(tmp_path, [[("tool", "memory.forget_me", {"name": "Zo\u00eb"}), ("text", "Done.")]])
        recall = call(s.app.memory, "recall", {"query": "tea"})
        r = await s.app.hear("please forget me, I'm Zo\u00eb")
        p = s.app.state_dir / "owner_notices.jsonl"
        notices = p.read_text(encoding="utf-8") if p.exists() else ""
        await s.close()
        return recall, r, notices
    recall, r, notices = run(main())
    assert recall == ("people.md: Ana likes tea (2026-12-01 10:00)", False)
    assert [t.name for t in r.tools] == ["memory.forget_me"] and not r.tools[0].is_error, r.tools
    people = (mem / "people.md").read_text(encoding="utf-8")
    journal = (mem / "journal" / f"{dt.date.today().isoformat()}.md").read_text(encoding="utf-8")
    assert "Zo" not in people and "Ana likes tea" in people
    assert "Zo" not in journal and journal.startswith("# Journal")
    undo = "".join(f.read_text(encoding="utf-8") for f in (mem / ".forgotten").glob("*.md"))
    assert "Zo\u00eb likes jazz" in undo and "met Zo\u00eb at the door" in undo
    assert '"kind": "forget_me"' in notices and "forgot 2 notes" in notices


def test_m301_when_the_delivery_raises_the_speech_hold_does_not_stay_on(tmp_path, monkeypatch):
    """CHECK-MIND round 3's question: hear() raises the hold counter before the message delivery. If the delivery
    raised (round 3: a torn message file; now only an error that is neither OSError nor ValueError), hear() ends
    with that error and no turn runs. Nothing stays held: the counter is a number each new utterance raises again,
    so the next words' turn moves the body (its look is not dropped), and nothing moved in between."""
    from test_app_session import run, stack
    from risha_brain.app import memory as _m

    def boom(self, name):
        raise RuntimeError("anything else")
    monkeypatch.setattr(_m.MemoryBook, "take_messages", boom)

    async def main():
        s = await stack(tmp_path, [[("tool", "body.look", {"target": "angles", "yaw_deg": 30, "pitch_deg": 0}),
                                    ("text", "Looking.")]])
        before = s.body.hold_count
        h0 = s.body.state.joints_deg.get("H1")
        with pytest.raises(RuntimeError):
            await s.app.hear("I'm Ana")
        raised, h_mid = s.body.hold_count, s.body.state.joints_deg.get("H1")
        busy = s.app._turn_active
        r = await s.app.hear("look left a bit")
        h1 = s.body.state.joints_deg.get("H1")
        await s.close()
        return before, raised, busy, h0, h_mid, r, h1
    before, raised, busy, h0, h_mid, r, h1 = run(main())
    assert raised == before + 1 and not busy and h_mid == h0
    assert [t.name for t in r.tools] == ["body.look"] and not r.tools[0].is_error, r.tools
    assert h1 is not None and abs(h1) > 5


def test_round4_a_torn_skill_file_never_stops_the_brain(tmp_path):
    """Same fault class (CHECK-MIND round 4): a SKILL.md that install_skill or owner mode was writing when the power
    went may end in a torn letter. load_persona leaves that skill out (as an unapproved one) and the brain starts;
    the skill tool answers a plain error for a file that cannot be read. Round 3: UnicodeDecodeError at start."""
    from risha_brain.app.persona import Skill, load_persona, read_skill
    shared = tmp_path / "skills"
    (shared / "dance").mkdir(parents=True)
    (shared / "dance" / "SKILL.md").write_bytes(b"---\nname: dance\ndescription: \"a dance\"\n---\n\n"
                                                + _torn("Sway like Zo\u00eb"))
    (shared / "wave").mkdir()
    (shared / "wave" / "SKILL.md").write_text("---\nname: wave\ndescription: wave\n---\n\nWave.\n", encoding="utf-8")
    persona = load_persona(tmp_path / "nopersona", [shared], trusted=[shared], approved={})
    assert [s.name for s in persona.skills] == ["wave"]
    persona.skills.append(Skill("dance", "a dance", shared / "dance"))
    text, err = read_skill(persona, "dance")
    assert err and "can't be read" in text


def test_round4_a_cut_places_file_never_stops_the_body(tmp_path, monkeypatch):
    """Same fault class (CHECK-MIND round 4): the place markers file. A file cut by a power cut (empty, half a JSON
    object or a torn letter) leaves no places and the body starts; a save writes the file whole and renames it, so
    a cut before the rename leaves the old markers. (Running builds give Places no file today; this pins it for the
    build that does.)"""
    from risha_brain.body.devices import Places
    path = tmp_path / "places.json"
    for cut in (b"", b'{"kitchen": {"x_mm": 1', _torn('{"caf\u00e9": 1}', "\u00e9"), b"[1, 2]"):
        path.write_bytes(cut)
        assert Places(path).list() == {}
    places = Places(path)
    assert places.name_here("kitchen", 100.0, 0.0, 0.0) is None
    old = path.read_bytes()
    assert Places(path).list() == {"kitchen": {"x_mm": 100.0, "y_mm": 0.0, "heading_deg": 0.0}}

    def cut_now(*a, **k):
        raise OSError("power cut")
    monkeypatch.setattr(P.os, "replace", cut_now)
    with pytest.raises(OSError):
        places.name_here("door", 0.0, 50.0, 90.0)
    assert path.read_bytes() == old


def test_round4_install_skill_leaves_no_half_written_skill(tmp_path, monkeypatch):
    """Same fault class (CHECK-MIND round 4): install_skill writes each clip and then SKILL.md whole and renames each
    into place. A power cut before SKILL.md's rename (here: the rename fails) leaves no SKILL.md at all, so no skill
    with half its instructions can be listed; the clip written before it is whole."""
    from risha_brain.app import skills
    from risha_brain.app.persona import load_persona

    class G:
        def check_clip(self, doc, name):
            return None
    shared, state = tmp_path / "new_skills", tmp_path / "state"
    args = {"name": "slow-wave", "description": "A slow wave", "instructions": "Wave slowly. " * 200,
            "clips": {"wave": {"version": 1, "frames": [{"t_ms": 0, "joints": {"H2": 0.1}}]}}}
    real = os.replace

    def cut_skill_md(src, dst):
        if str(dst).endswith("SKILL.md"):
            raise OSError("power cut")
        return real(src, dst)
    monkeypatch.setattr(P.os, "replace", cut_skill_md)
    with pytest.raises(OSError):
        skills.install(shared, state, G(), args)
    folder = shared / "slow-wave"
    assert not (folder / "SKILL.md").exists()
    assert json.loads((folder / "moves" / "wave.json").read_text(encoding="utf-8"))["version"] == 1
    assert load_persona(tmp_path / "nop", [shared], trusted=[shared], approved={}).skills == []
    monkeypatch.undo()
    text, err = skills.install(tmp_path / "other", state, G(), dict(args, name="slow-wave-2"))
    assert not err and (tmp_path / "other" / "slow-wave-2" / "SKILL.md").read_text(encoding="utf-8").count("Wave slowly.") == 200


# ---------------------------------------------------------------- CHECK-MIND round 4.1 (M401, M404, M406)

def _dead_pid() -> int:
    """The process id of a process that has ended (a power cut ends the writer of a temp file)."""
    import subprocess
    import sys
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    return p.pid


def test_m401_a_guests_torn_note_is_gone_after_the_tidy_at_start(tmp_path):
    """CHECK-MIND M401 (1): a guest's note torn while it was appended cannot be read, so "forget me" could not find
    it and it stayed in people.md. The tidy at start (and the daily one) rewrites each file of the book without its
    torn lines: her address is off the disk, every whole note and message stays, and "forget me" then answers
    truthfully. The same in the journal day, the message day and the undo copies."""
    today = dt.date.today().isoformat()
    _torn_memory(tmp_path)
    line = "- Zo\u00eb lives at 12 Elm Street and likes caf\u00e9 (2026-12-17 01:00)\n"
    # round 5 (M502, re-check Z07): a whole note after the cut-off line (the next append ended it) must stay
    (tmp_path / "people.md").write_bytes(b"# People\n\n- Ana likes tea (2026-12-01 10:00)\n" + _torn(line, "\u00e9")
                                         + b"\n- Omar likes jazz (2026-12-17 02:00)\n")
    (tmp_path / ".forgotten").mkdir(exist_ok=True)
    (tmp_path / ".forgotten" / f"{today}.md").write_bytes(b"people.md\t- Omar likes jazz (2026-12-01 10:00)\n"
                                                          + _torn("people.md\t- Zo\u00eb hums (x)\n"))
    book = MemoryBook(tmp_path)
    assert book.clean_power_cut_leftovers() == {"temps": 0, "lines": 4}
    assert b"12 Elm Street" not in (tmp_path / "people.md").read_bytes()
    assert (tmp_path / "people.md").read_text(encoding="utf-8") == ("# People\n\n- Ana likes tea (2026-12-01 10:00)\n"
                                                                     "- Omar likes jazz (2026-12-17 02:00)\n")
    for f in ("journal", "messages", ".forgotten"):
        raw = (tmp_path / f / f"{today}.md").read_bytes()
        raw.decode("utf-8")                                              # every line whole
        assert b"waved" not in raw and b"call me" not in raw and b"hums" not in raw
    assert b"met Zo\xc3\xab at the door" in (tmp_path / "journal" / f"{today}.md").read_bytes()
    assert b"Omar likes jazz" in (tmp_path / ".forgotten" / f"{today}.md").read_bytes()
    assert book.take_messages("Ana") == ["the keys are under the mat"]
    # through tidy(), as the app calls it at start: the scrub is part of it
    (tmp_path / "people.md").write_bytes(b"# People\n\n" + _torn(line, "\u00e9"))
    book.tidy()
    assert b"Elm" not in (tmp_path / "people.md").read_bytes()
    assert book.forget_me("Zo\u00eb")[0] == 1                            # the whole journal note that names her
    assert not [f for f in tmp_path.rglob("*.md") if f.parent.name != ".forgotten" and b"Zo\xc3\xab" in f.read_bytes()]


def test_m401_temp_files_a_power_cut_left_are_deleted_by_the_tidy(tmp_path):
    """CHECK-MIND M401 (2), (3): a rewrite cut before its rename leaves .<name>.tmp<pid> (the notes after a forget,
    the messages after a delivery). Nothing reads it, so it kept a guest's note after her "forget me" and a message
    past its 7 days. tidy() deletes every such file in the book's folders when its writer is gone or it is older than
    a minute; a temp file of a rewrite under way (a live process, fresh) is left alone."""
    import time as _t
    today = dt.date.today().isoformat()
    dead = _dead_pid()
    book = MemoryBook(tmp_path)
    planted = {tmp_path / f".people.md.tmp{dead}": "- Zo\u00eb likes jazz (2026-12-02 10:00)\n",
               tmp_path / "messages" / f".{today}.md.tmp{dead}": "- for Zo\u00eb: the shed key (x)\n",
               tmp_path / "journal" / f".{today}.md.tmp{dead}": "- Zo\u00eb came by (x)\n",
               tmp_path / ".forgotten" / f".{today}.md.tmp{dead}": "people.md\t- Zo\u00eb (x)\n"}
    old_live = tmp_path / f".places.md.tmp{os.getppid()}"                 # a live process, but two minutes old
    planted[old_live] = "- Zo\u00eb's house (x)\n"
    for p, text in planted.items():
        p.write_text(text, encoding="utf-8")
    _t0 = _t.time() - 120
    os.utime(old_live, (_t0, _t0))
    busy = tmp_path / f".preferences.md.tmp{os.getppid()}"               # a rewrite under way in another process
    busy.write_text("- tea\n", encoding="utf-8")
    keep = tmp_path / "notes.tmp1.md"                                     # not a temp file of a rewrite
    keep.write_text("x", encoding="utf-8")
    later = MemoryBook(tmp_path, clock=lambda: dt.datetime.now() + dt.timedelta(days=30))
    later.tidy()
    assert [p.name for p in planted if p.exists()] == []
    assert busy.exists() and keep.exists()
    assert not [f for f in tmp_path.rglob("*") if f.is_file() and b"Zo\xc3\xab" in f.read_bytes()]
    assert book.forget_me("Zo\u00eb") == (0, "I have no notes about Zo\u00eb.")   # and that is now true on disk


def test_m401_the_audit_tidy_deletes_temp_files_left_in_the_state_folder(tmp_path):
    """CHECK-MIND M401: the audit tidy (at start and once a day) deletes a temp file an earlier tidy left when a power
    cut stopped it before its rename (it held lines past their days), and a cut rewrite's temp of spend.json."""
    dead = _dead_pid()
    path = tmp_path / "audit.jsonl"
    a = AuditLog(path, retention_days=30)
    a.record("said", text="hello")
    left = [tmp_path / f".audit.jsonl.tmp{dead}", tmp_path / f".spend.json.tmp{dead}"]
    for p in left:
        p.write_text('{"ts": "2020-01-01T00:00:00+00:00", "kind": "old"}\n', encoding="utf-8")
    a.tidy()
    assert [p.name for p in left if p.exists()] == []
    assert "hello" in path.read_text(encoding="utf-8")


def test_m401_the_app_cleans_the_leftovers_when_it_starts(tmp_path):
    """CHECK-MIND M401 through the app: leftovers planted before the app is made are gone once it has attached its
    state (audit tidy) and run the memory tidy it runs in start()."""
    from risha_brain.app.config import load_config
    from risha_brain.app.session import RishaApp
    dead = _dead_pid()
    state, mem = tmp_path / "state", tmp_path / "mem"
    state.mkdir()
    (mem / "messages").mkdir(parents=True)
    plant = [state / f".audit.jsonl.tmp{dead}", mem / f".people.md.tmp{dead}",
             mem / "messages" / f".{dt.date.today().isoformat()}.md.tmp{dead}"]
    for p in plant:
        p.write_text("- Zo\u00eb likes jazz (x)\n", encoding="utf-8")
    (mem / "people.md").write_bytes(b"# People\n\n" + _torn("- Zo\u00eb at 12 Elm Street (x)\n"))
    cfg = load_config(persona_dir=tmp_path / "nopersona", memory_dir=mem, skills_dirs=[], state_dir=state)
    app = RishaApp(None, config=cfg)
    app._memory_tidy()
    assert [p.name for p in plant if p.exists()] == []
    assert b"Zo" not in (mem / "people.md").read_bytes()


def test_m404_the_apps_owner_notice_ends_a_torn_line_first(tmp_path):
    """CHECK-MIND M404: the app's own owner notice (not a call of open_append in the test) goes after a line torn by
    a power cut as a whole line of its own, so the owner's page can read it."""
    from risha_brain.app.config import load_config
    from risha_brain.app.session import RishaApp
    state = tmp_path / "state"
    state.mkdir()
    cfg = load_config(persona_dir=tmp_path / "nopersona", memory_dir=tmp_path / "mem", skills_dirs=[], state_dir=state)
    app = RishaApp(None, config=cfg)
    notices = state / "owner_notices.jsonl"
    notices.write_bytes(_torn('{"kind": "forget_me", "text": "Zo\u00eb'))
    app._notice_file("forget_me", "I forgot 1 note about Omar.")
    lines = notices.read_bytes().splitlines()
    assert len(lines) == 2 and json.loads(lines[1].decode("utf-8"))["text"] == "I forgot 1 note about Omar."


def test_m406_a_skill_folder_a_power_cut_left_without_skill_md_does_not_block_the_name(tmp_path, monkeypatch):
    """CHECK-MIND M406: an install cut after its folder was made leaves a folder without SKILL.md (no skill, not
    listed). Installing the same name again works; the cut install's old clip is not kept. A real skill's name is
    still refused."""
    from risha_brain.app import skills
    from risha_brain.app.persona import load_persona

    class G:
        def check_clip(self, doc, name):
            return None
    shared, state = tmp_path / "new_skills", tmp_path / "state"
    args = {"name": "wave", "description": "A wave", "instructions": "Wave.",
            "clips": {"old": {"version": 1, "frames": [{"t_ms": 0, "joints": {"H2": 0.1}}]}}}
    real = os.replace

    def cut_skill_md(src, dst):
        if str(dst).endswith("SKILL.md"):
            raise OSError("power cut")
        return real(src, dst)
    monkeypatch.setattr(P.os, "replace", cut_skill_md)
    with pytest.raises(OSError):
        skills.install(shared, state, G(), args)
    monkeypatch.undo()
    assert (shared / "wave").is_dir() and not (shared / "wave" / "SKILL.md").exists()
    # round 5 (M502, re-check Z09): the cut install was another process (the robot restarted since), so its temp file
    # has another process id than this install's own and is not simply overwritten by it: it must still go
    other = shared / "wave" / f".SKILL.md.tmp{_dead_pid()}"
    other.write_text("---\nname: wave\n", encoding="utf-8")
    new = dict(args, clips={"new": {"version": 1, "frames": [{"t_ms": 0, "joints": {"H2": 0.2}}]}})
    text, err = skills.install(shared, state, G(), new)
    assert not err, text
    assert sorted(f.name for f in (shared / "wave").rglob("*") if f.is_file()) == ["SKILL.md", "new.json"]
    assert not other.exists()
    assert [s.name for s in load_persona(tmp_path / "nop", [shared], trusted=[shared], approved={}).skills] == ["wave"]
    text, err = skills.install(shared, state, G(), new)
    assert err and "already exists" in text


def test_m401_a_temp_file_from_before_the_restart_goes_even_if_its_process_id_is_reused(tmp_path, monkeypatch):
    """CHECK-MIND M401: after a power cut the robot starts again within a minute, and the process id written in a
    leftover's name may now belong to another live process. A temp file written before this computer started is a
    leftover whatever its process id; one written after the start by a live process is a rewrite under way."""
    import time as _t
    now = _t.time()
    monkeypatch.setattr(P, "_boot_time", lambda: now - 10.0)            # started 10 s ago
    before = tmp_path / f".people.md.tmp{os.getppid()}"                  # 30 s old: written before the start
    before.write_text("- Zo\u00eb likes jazz (x)\n", encoding="utf-8")
    os.utime(before, (now - 30.0, now - 30.0))
    after = tmp_path / f".places.md.tmp{os.getppid()}"                   # 5 s old: after the start
    after.write_text("- the shed (x)\n", encoding="utf-8")
    os.utime(after, (now - 5.0, now - 5.0))
    assert P.remove_leftover_temps(tmp_path) == 1
    assert not before.exists() and after.exists()
    assert P._boot_time() == now - 10.0
    monkeypatch.undo()
    import sys
    if sys.platform.startswith("linux"):                                 # the real figure, from /proc/stat
        assert 0.0 < P._boot_time() <= _t.time()


def test_m301_forget_rewrites_a_file_with_a_torn_line_without_a_tidy_first(tmp_path):
    """CHECK-MIND round 4.1: since the app's tidy at start removes torn lines (M401), the full-app M301 tests no longer
    reach forget's own re-read with a torn line in the file. That rule still holds on its own (a book used before any
    tidy, as here): forget and forget_me re-read the file line by line, remove the note and drop the torn line, and
    never raise."""
    _torn_memory(tmp_path)
    book = MemoryBook(tmp_path)                                         # no tidy
    assert memory_call(book, "forget", {"text": "Ana likes tea"}) == ("Forgot 1 note.", False)
    assert (tmp_path / "people.md").read_text(encoding="utf-8") == ("# People\n\n"
                                                                     "- Zo\u00eb likes jazz (2026-12-02 10:00)\n")
    _torn_memory(tmp_path)
    assert book.forget_me("Zo\u00eb")[0] == 2
    for f in (tmp_path / "people.md", tmp_path / "journal" / f"{dt.date.today().isoformat()}.md"):
        raw = f.read_bytes()
        raw.decode("utf-8")
        assert b"Zo\xc3\xab" not in raw


# ---------------------------------------------------------------- round 5 (CHECK-MIND M501)

def _power_cut_in_the_write_of(monkeypatch, marker: str, cut_after: str):
    """A power cut during the file write that holds `marker`: only the bytes up to and including `cut_after` reach
    the disk, then the writer stops (OSError). It acts on every file the brain opens for writing through os.fdopen,
    so it cuts an append in place (round 4.1) and the temp file of a whole-file write (round 5) alike."""
    real = os.fdopen

    class Cut:
        def __init__(self, f):
            self.f = f

        def write(self, data):
            m, c = (marker, cut_after) if isinstance(data, str) else (marker.encode(), cut_after.encode())
            if m in data:
                self.f.write(data[: data.index(c) + len(c)])
                self.f.flush()
                raise OSError("power cut")
            return self.f.write(data)

        def __getattr__(self, name):
            return getattr(self.f, name)

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return self.f.__exit__(*exc)

    def fdopen(fd, mode="r", *a, **k):
        f = real(fd, mode, *a, **k)
        return Cut(f) if ("w" in mode or "a" in mode) else f
    monkeypatch.setattr(os, "fdopen", fdopen)
    return real


def test_m501_a_note_cut_before_the_guests_name_leaves_nothing_after_a_restart_and_her_forget_me(tmp_path, monkeypatch):
    """CHECK-MIND M501 (re-check probe P2) on the full app stack: a power cut while the app writes "12 Elm Street is
    where Zo\u00eb lives" stops it just before her name. Round 4.1 appended in place, so people.md kept the readable
    piece "- 12 Elm Street is where ": it names nobody, so her "forget me" could not find it and recall said it. Round 5
    writes each append whole and renames it (policy.append_whole): after the cut and a restart (the tidy at start
    deletes the cut write's temp file) and her "forget me", no file of the book holds the piece and recall finds
    nothing; every earlier note stays."""
    import time as _t
    from test_app_session import run, stack
    mem = tmp_path / "mem"
    mem.mkdir()
    (mem / "people.md").write_bytes(b"# People\n\n- Ana likes tea (2026-12-01 10:00)\n")
    note = "12 Elm Street is where Zo\u00eb lives"
    real = _power_cut_in_the_write_of(monkeypatch, "Elm Street", "where ")

    async def before_the_cut():
        s = await stack(tmp_path, [[("tool", "memory.remember", {"kind": "people", "note": note}), ("text", "Noted.")]])
        s.app.policy.unlock_owner()                                       # the owner asked
        r = await s.app.hear("remember that " + note)
        await s.close()
        return r
    r = run(before_the_cut())
    monkeypatch.setattr(os, "fdopen", real)                               # the power is back
    assert [t.name for t in r.tools] == ["memory.remember"] and r.tools[0].is_error, r.tools
    assert "power cut" in r.tools[0].text                                 # the cut did hit the note's write
    now = _t.time()
    monkeypatch.setattr(P, "_boot_time", lambda: now + 1.0)              # the computer started after the cut

    async def after_the_restart():
        s = await stack(tmp_path, [[("tool", "memory.forget_me", {"name": "Zo\u00eb"}), ("text", "Done.")]])
        r = await s.app.hear("please forget me, I'm Zo\u00eb")
        recall = memory_call(s.app.memory, "recall", {"query": "Elm Street"})
        await s.close()
        return r, recall
    r, recall = run(after_the_restart())
    assert [t.name for t in r.tools] == ["memory.forget_me"] and not r.tools[0].is_error, r.tools
    assert recall == ("Nothing found.", False)
    assert not [str(f.relative_to(mem)) for f in mem.rglob("*") if f.is_file() and b"Elm" in f.read_bytes()]
    assert b"- Ana likes tea (2026-12-01 10:00)\n" in (mem / "people.md").read_bytes()


def test_m501_the_books_appends_are_all_or_nothing_and_keep_an_owners_line_without_a_line_end(tmp_path, monkeypatch):
    """CHECK-MIND M501, the rule chosen: a note, a message and an undo copy are each written whole or not at all (a cut
    write leaves the file as it was). The re-check's other idea, deleting a last line that has no line end, would
    delete a good note: the owner may edit these files by hand (persona memory README: any text editor over SSH),
    and an editor can save the last line without a line end. Such a line is kept, ended, and found by recall and
    forget."""
    today = dt.date.today().isoformat()
    (tmp_path / "people.md").write_bytes(b"# People\n\n- Sam likes tea")      # the owner's edit, no line end
    book = MemoryBook(tmp_path)
    book.tidy()
    assert (tmp_path / "people.md").read_bytes() == b"# People\n\n- Sam likes tea"
    assert book.remember("people", "Omar likes green tea").startswith("Noted")
    raw = (tmp_path / "people.md").read_bytes()
    assert raw.startswith(b"# People\n\n- Sam likes tea\n- Omar likes green tea (") and raw.endswith(b")\n")
    assert book.recall("tea")[0] == "people.md: Sam likes tea"
    people, before = tmp_path / "people.md", (tmp_path / "people.md").read_bytes()
    real = _power_cut_in_the_write_of(monkeypatch, "Elm", "where ")
    assert memory_call(book, "remember", {"kind": "people", "note": "12 Elm Street is where Zo\u00eb lives"})[1]
    assert memory_call(book, "remember", {"kind": "journal", "note": "Elm Street is where Zo\u00eb waits"})[1]
    assert memory_call(book, "leave_message", {"to": "Ana", "text": "Elm Street is where Zo\u00eb is"})[1]
    monkeypatch.setattr(os, "fdopen", real)
    assert people.read_bytes() == before
    assert not (tmp_path / "journal" / f"{today}.md").exists() and not (tmp_path / "messages" / f"{today}.md").exists()
    assert book.forget("Sam likes tea") == 1
    undo = tmp_path / ".forgotten" / f"{today}.md"
    assert undo.read_bytes() == b"people.md\t- Sam likes tea\n"
    real = _power_cut_in_the_write_of(monkeypatch, "Omar", "people.md")
    assert memory_call(book, "forget", {"text": "Omar likes green tea"})[1]
    monkeypatch.setattr(os, "fdopen", real)
    assert undo.read_bytes() == b"people.md\t- Sam likes tea\n"           # the cut undo copy left no piece


# ---------------------------------------------------------------- last round of stage 2 (CHECK-MIND M602)

def test_m602_a_note_saved_in_another_text_format_is_kept_in_the_undo_copy_and_the_owner_is_told(tmp_path):
    """CHECK-MIND M602: the owner may edit the memory files with any text editor (persona memory README). An editor set
    to Latin-1 stores "cafe" with its accent as one byte; that line does not decode, and the tidy at start deleted it
    for good. It is no power-cut debris (a cut only shortens whole UTF-8), so it is now copied to today's undo copy,
    escaped so the copy decodes and the exact bytes can be read back, and the owner gets one notice per file that names
    the file and the count, never the words. A Latin-1 note that ends on an accented letter looks torn: it is kept when
    it is not the last line (the re-check's case), and as the last line without a line end when the file holds another
    Latin-1 line. A UTF-16 file's first line (its byte order mark) is kept the same way. A second tidy changes nothing
    more."""
    today = dt.date.today().isoformat()
    (tmp_path / "people.md").write_bytes("# People\n\n- Sam likes caf\u00e9 au lait\n- Ben likes cake\n"
                                         "- tea with Jos\u00e9".encode("latin-1"))
    (tmp_path / "places.md").write_bytes("# Places\n- desk\n".encode("utf-16"))
    (tmp_path / "preferences.md").write_bytes("# Preferences\n\n- Sam likes caf\u00e9\n- Ben likes cake\n"
                                              .encode("latin-1"))
    told = []
    book = MemoryBook(tmp_path)
    book.notify = told.append
    assert book.clean_power_cut_leftovers() == {"temps": 0, "lines": 4}
    assert (tmp_path / "people.md").read_bytes() == b"# People\n\n- Ben likes cake\n"
    assert (tmp_path / "preferences.md").read_bytes() == b"# Preferences\n\n- Ben likes cake\n"
    undo = (tmp_path / ".forgotten" / f"{today}.md").read_text(encoding="utf-8")
    assert undo.splitlines() == ["people.md\t- Sam likes caf\\xe9 au lait", "people.md\t- tea with Jos\\xe9",
                                 "places.md\t\\xff\\xfe#\x00 \x00P\x00l\x00a\x00c\x00e\x00s\x00",
                                 "preferences.md\t- Sam likes caf\\xe9"]
    assert undo.splitlines()[0].split("\t", 1)[1].encode("latin-1").decode("unicode_escape") == \
        "- Sam likes caf\u00e9 au lait"                                    # the owner's exact words come back
    assert len(told) == 3 and told[0].startswith("2 lines of people.md were not saved as UTF-8")
    assert f".forgotten/{today}.md" in told[0] and told[1].startswith("1 line of places.md was not saved as UTF-8")
    assert told[2].startswith("1 line of preferences.md was not saved as UTF-8")
    assert not [t for t in told if "Sam" in t or "Jos" in t or "caf" in t]   # a notice never holds note words
    assert book.clean_power_cut_leftovers() == {"temps": 0, "lines": 0}
    assert (tmp_path / ".forgotten" / f"{today}.md").read_text(encoding="utf-8") == undo and len(told) == 3


def test_m602_an_owners_last_line_without_a_line_end_with_an_accent_inside_is_kept(tmp_path):
    """CHECK-MIND M602: a power cut tears a line only inside its last letter. An owner's Latin-1 last line without a line
    end whose accented letter is inside the line ("cafe" with its accent, then more words) is no tear, even as the only
    such line of the file: it is kept in the undo copy with a notice."""
    today = dt.date.today().isoformat()
    (tmp_path / "places.md").write_bytes("# Places\n\n- the caf\u00e9 on the corner".encode("latin-1"))
    told = []
    book = MemoryBook(tmp_path)
    book.notify = told.append
    assert book.clean_power_cut_leftovers() == {"temps": 0, "lines": 1}
    assert (tmp_path / "places.md").read_bytes() == b"# Places\n\n"
    assert (tmp_path / ".forgotten" / f"{today}.md").read_bytes() == b"places.md\t- the caf\\xe9 on the corner\n"
    assert len(told) == 1


def test_m602_forget_and_a_delivery_keep_a_line_in_another_text_format_too(tmp_path):
    """CHECK-MIND M602: forget (and a guest's forget_me) and a message delivery rewrite their file without the lines
    that do not decode, also when no tidy ran since the owner's edit. A line in another text format is copied to the
    undo copy first there too, with the owner notice."""
    today = dt.date.today().isoformat()
    told = []
    book = MemoryBook(tmp_path)
    book.notify = told.append
    (tmp_path / "people.md").write_bytes("# People\n\n- Ana likes tea\n- Sam likes caf\u00e9 au lait\n".encode("latin-1"))
    assert book.forget("Ana likes tea") == 1
    assert (tmp_path / "people.md").read_bytes() == b"# People\n\n"
    undo = tmp_path / ".forgotten" / f"{today}.md"
    assert "people.md\t- Sam likes caf\\xe9 au lait\n" in undo.read_text(encoding="utf-8")
    assert len(told) == 1
    (tmp_path / "messages" / f"{today}.md").write_bytes("- for Ana: back at six\n- for Ben: caf\u00e9 at two\n"
                                                         .encode("latin-1"))
    assert book.take_messages("Ana") == ["back at six"]
    assert "messages/" + f"{today}.md\t- for Ben: caf\\xe9 at two\n" in undo.read_text(encoding="utf-8")
    assert len(told) == 2


def test_m602_a_line_is_never_lost_when_its_undo_copy_cannot_be_written(tmp_path, monkeypatch):
    """CHECK-MIND M602: the undo copy is written before the file is rewritten without the line. When the copy cannot be
    written (here: the write fails), the tidy stops and the owner's line is still in its file."""
    from risha_brain.app import memory as M
    raw = "# People\n\n- Sam likes caf\u00e9 au lait\n".encode("latin-1")
    (tmp_path / "people.md").write_bytes(raw)
    book = MemoryBook(tmp_path)

    def full_disk(path, text, mode=0o600):
        raise OSError("no space left")
    monkeypatch.setattr(M, "append_whole", full_disk)
    with pytest.raises(OSError):
        book.clean_power_cut_leftovers()
    assert (tmp_path / "people.md").read_bytes() == raw


def test_m602_a_bad_line_in_an_undo_copy_goes_without_a_notice(tmp_path):
    """CHECK-MIND M602: the undo copies are the brain's own (and go after their days); a line in them that does not
    decode is removed as before (M401), not copied into the undo copy again, and the owner gets no notice for it."""
    today = dt.date.today().isoformat()
    (tmp_path / ".forgotten").mkdir()
    (tmp_path / ".forgotten" / f"{today}.md").write_bytes(b"people.md\t- Ana likes tea\npeople.md\t- caf\xe9 au lait\n")
    told = []
    book = MemoryBook(tmp_path)
    book.notify = told.append
    assert book.clean_power_cut_leftovers() == {"temps": 0, "lines": 1}
    assert (tmp_path / ".forgotten" / f"{today}.md").read_bytes() == b"people.md\t- Ana likes tea\n"
    assert told == []


def test_m602_the_app_tells_the_owner_when_it_keeps_a_line_in_another_text_format(tmp_path):
    """CHECK-MIND M602 through the app: the tidy at start keeps the owner's Latin-1 line in the undo copy and writes an
    owner notice (owner_notices.jsonl, kind memory_not_utf8) without the note's words."""
    from risha_brain.app.config import load_config
    from risha_brain.app.session import RishaApp
    state, mem = tmp_path / "state", tmp_path / "mem"
    state.mkdir()
    mem.mkdir()
    (mem / "people.md").write_bytes("# People\n\n- Sam likes caf\u00e9 au lait\n".encode("latin-1"))
    cfg = load_config(persona_dir=tmp_path / "nopersona", memory_dir=mem, skills_dirs=[], state_dir=state)
    app = RishaApp(None, config=cfg)
    app._memory_tidy()
    notes = [json.loads(ln) for ln in (state / "owner_notices.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [n["kind"] for n in notes] == ["memory_not_utf8"]
    assert "people.md" in notes[0]["text"] and "Sam" not in notes[0]["text"]
    assert b"Sam likes caf\\xe9" in (mem / ".forgotten" / f"{dt.date.today().isoformat()}.md").read_bytes()


def test_m602_a_guests_note_torn_by_a_power_cut_is_not_kept_in_the_undo_copy(tmp_path):
    """CHECK-MIND M602 keeps M401: a line torn by a power cut inside its last letter (whole UTF-8 up to an unfinished
    letter) is debris, not an owner's line in another text format. It is deleted, not copied to the undo copy, and
    the owner gets no notice for it: nothing of her address stays anywhere under the memory folder. Both kinds: a line
    with a UTF-8 letter before the cut (then ended by a later append, as in round 4.1), and the file's last line
    without a line end with only plain letters before the cut (a revision B brain's append cut inside "Zo\u00eb")."""
    line = "- Zo\u00eb lives at 12 Elm Street and likes caf\u00e9 (2026-12-17 01:00)\n"
    (tmp_path / "people.md").write_bytes(b"# People\n\n- Ana likes tea (2026-12-01 10:00)\n" + _torn(line, "\u00e9")
                                         + b"\n- Omar likes jazz (2026-12-17 02:00)\n")
    (tmp_path / "places.md").write_bytes(b"# Places\n\n- the desk (2026-12-01 10:00)\n"
                                         + _torn("- 12 Elm Street is where Zo\u00eb lives (2026-12-17 01:00)\n"))
    told = []
    book = MemoryBook(tmp_path)
    book.notify = told.append
    assert book.clean_power_cut_leftovers() == {"temps": 0, "lines": 2}
    assert (tmp_path / "places.md").read_bytes() == b"# Places\n\n- the desk (2026-12-01 10:00)\n"
    assert not [str(f) for f in tmp_path.rglob("*") if f.is_file() and b"Elm" in f.read_bytes()]
    assert told == []
    assert book.recall("jazz") == ["people.md: Omar likes jazz (2026-12-17 02:00)"]
