"""Round 7, the house step, brain side, fix round 1 (design/rev-c/round7/ROUND-7-SETUP.md, "The house step, brain side:
fix round 1"): one test or more for every finding of CHECK-HOUSE-7.md (U7-01 to U7-12, H7-01 to H7-10) and for the
leftovers of the mind lane (M7-2R01 to M7-2R05, CHECK-MIND-7.md). Each fails on the code before the fix, but those of
U7-11, H7-10 and M7-2R04, which are for faults that no test caught (the code was right)."""
import asyncio
import json
import os
import re
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

import risha_brain.policy as P
from risha_brain import house_rule as HR, owner_files as OF
from risha_brain.app import confirm_text as CT, house_line as HL, house_snapshot as S
from risha_brain.app.confirm_text import confirm_question_text
from test_round6_house import HA
from test_round7_house_snapshot import FakeHouse, run, wait_for
from test_round7_house_step import (FULL, KEPT, NOW, PHONE, PHONE_A, PHONE_B, PLAIN, ROWS, TV, ask, decide, dev, devices,
                                    folder, in_force, policy, with_app, write)

assert folder                               # a fixture, used by name
LIMIT_S = 0.080                             # the gap the spec allows between two heartbeats
HALF = "\ud83d"                             # half of a sign: no clean text
BRAIN = Path(P.__file__).parent


def best_of(f, n=5):
    """The shortest of n runs: a busy test machine is not the brain's fault."""
    out = []
    for _ in range(n):
        t = time.perf_counter()
        f()
        out.append(time.perf_counter() - t)
        if out[-1] < LIMIT_S / 2:
            break
    return min(out)


def load(folder, data):
    p = policy(rows={})
    write(folder, data)
    return p, p.load_policy_folder(folder)


def audit(p, kind):
    return [e for e in p.audit.entries if e["kind"] == kind]


# ------------------------------------------------------------------ U7-01: the house server's answers

BIG = [f"n{i}" for i in range(500_000)]
TOO_MUCH = {
    "33 other names": ("config/entity_registry/get", {"aliases": [f"n{i}" for i in range(33)]}),
    "half a million other names": ("config/entity_registry/get", {"aliases": BIG}),
    "33 other names of a room": ("config/area_registry/list", [{"area_id": "hall", "name": "Hall",
                                                               "aliases": [f"n{i}" for i in range(33)]}]),
    "251 devices of a scene": ("get_states", [{"entity_id": "scene.a", "attributes": {
        "entity_id": [f"light.l{i}" for i in range(251)]}}]),
    "a text of 17 MB": ("config/device_registry/list", [{"id": "d1", "x": "y" * 17_000_000}]),
    "a long set of fields": ("homeassistant/expose_entity/list", {"exposed_entities": {}, "x": {str(i): 1 for i in range(100_001)}})}


@pytest.mark.parametrize("what", TOO_MUCH)
def test_u7_01_too_much_from_the_house_is_refused_whole_and_holds_nothing(what, tmp_path):
    request, answer = TOO_MUCH[what]

    class Port(FakeHouse):
        def ask(self, r, **fields):
            return answer if r == request else super().ask(r, **fields)

    def one(path):
        gaps = []

        async def body(f, got, events):
            f.start()
            last = time.perf_counter()
            while not events:
                await asyncio.sleep(0.001)
                now = time.perf_counter()
                gaps.append(now - last)
                last = now
            assert not got and events[0][0] == "house_devices_not_fetched" and events[0][1]["why"]
            assert not f.path.exists()
        run(body, Port(), path)
        return max(gaps)
    best = 9.0
    for i in range(4):
        (tmp_path / str(i)).mkdir()
        best = min(best, one(tmp_path / str(i)))
        if best < LIMIT_S:
            return
    raise AssertionError(best)


def test_u7_01_other_names_are_counted_before_anything_is_done_with_them():
    assert S._other_names(["b", "a"]) == ["a", "b"]
    for v in ([f"n{i}" for i in range(OF.MAX_ALIASES + 1)], {f"n{i}" for i in range(OF.MAX_ALIASES + 1)}, "ab", None):
        with pytest.raises(OF.Refused):
            S._other_names(v)


def test_u7_01_the_same_limits_hold_for_a_stored_list():
    many = lambda k, n: [dev("light.a", "A", **{k: [f"light.n{i}" for i in range(n)]})]  # noqa: E731
    for k, n in (("aliases", OF.MAX_ALIASES), ("area_aliases", OF.MAX_ALIASES), ("members", OF.MAX_MEMBERS)):
        rows = many(k, n) if k != "aliases" else [{**dev("light.a", "A"), k: [f"n{i}" for i in range(n)]}]
        OF.Snapshot(NOW, rows)
        rows[0][k].append("one more")
        with pytest.raises(OF.Refused):
            OF.Snapshot(NOW, rows)
    per = OF.MAX_ALIASES
    rows = [{**dev(f"light.l{i}", "L"), "aliases": [f"n{i} {j}" for j in range(per)]}
            for i in range(OF.MAX_ALIASES_ALL // per + 1)]
    with pytest.raises(OF.Refused):
        OF.Snapshot(NOW, rows)


# ------------------------------------------------------------------ U7-02: the owner's file

def nested(levels, wide):
    """Every scene of a level sets every scene of the level below."""
    house = {f"light.l{i}": {"class": "comfort"} for i in range(wide)}
    for lv in range(levels):
        for i in range(wide):
            house[f"scene.s{lv}x{i}"] = {"class": "comfort", "devices": [
                f"scene.s{lv - 1}x{j}" if lv else f"light.l{j}" for j in range(wide)]}
    return {"house": house}


def test_u7_02_scenes_in_scenes_are_read_once_each(folder):
    p = policy(rows={})
    write(folder, nested(3, 40))                                # held the loop for 5 to 10 seconds
    took = best_of(lambda: p.load_policy_folder(folder))
    assert p.house_table and took < LIMIT_S, took
    assert best_of(lambda: p.entity_class("scene.s2x0")) < LIMIT_S / 4
    assert p.entity_class("scene.s2x0") == "comfort"


@pytest.mark.parametrize("what,data", [
    ("five levels", nested(5, 2)),
    ("a circle", {"house": {"scene.a": {"class": "comfort", "devices": ["scene.b"]},
                            "scene.b": {"class": "comfort", "devices": ["scene.a"]}}}),
    ("too many rows", {"house": {f"light.l{i}": {} for i in range(OF.MAX_HOUSE_ROWS + 1)}}),
    ("a scene too wide", {"house": {"scene.a": {"devices": [f"light.l{i}" for i in range(OF.MAX_MEMBERS + 1)]}}}),
    ("too many members", {"house": {f"scene.s{i}": {"devices": ["light.a"] * OF.MAX_MEMBERS}
                                    for i in range(OF.MAX_MEMBERS_ALL // OF.MAX_MEMBERS + 1)}}),
    ("too many names", {"house": {f"media_player.m{i}": {"plain_sources": [f"In {j}" for j in range(32)]}
                                  for i in range(OF.MAX_NAMES_ALL // 32 + 1)}}),
    ("too many tools", {"servers": {"a": {f"t{i}": "never" for i in range(OF.MAX_TOOL_ROWS + 1)}}}),
    ("too large", {"owner_name": "x" * OF.MAX_TABLE_BYTES})])
def test_u7_02_over_a_limit_the_file_is_refused_whole(folder, what, data):
    p, out = load(folder, data)
    assert out["table"] == "refused", what
    assert in_force(p)[1] == []


def test_u7_02_four_levels_are_accepted_and_counted(folder):
    p, out = load(folder, nested(4, 3))
    assert out["table"] == "loaded" and p.entity_class("scene.s3x0") == "comfort"


def largest():
    return {"house": {f"light.lamp_{i}": {"class": "comfort", "name": f"Lamp {i} " + "x" * 200, "area": f"Room {i % 40}"}
                      for i in range(OF.MAX_HOUSE_ROWS)}}


def test_u7_02_a_large_table_never_holds_the_loop_when_its_line_is_built(folder):
    p, out = load(folder, largest())
    assert out["table"] == "loaded"
    p.set_house_snapshot(OF.Snapshot(NOW, [dev(e, r["name"], r["area"]) for e, r in p.house_table.items()]))

    async def go():
        line, gaps, on = HL.HouseLine(), [], True

        async def beat():
            last = time.perf_counter()
            while on:
                await asyncio.sleep(0)
                now = time.perf_counter()
                gaps.append(now - last)
                last = now
        t = asyncio.create_task(beat())
        await asyncio.sleep(0)
        await line.warm(p)
        on = False
        await t
        assert len(gaps) > 5                                     # in steps, not in one piece
        assert line.known(p) is not None
        assert line.line(p) == HL.build_house_line(p) and str(OF.MAX_HOUSE_ROWS) in line.line(p)
        p.house_table["light.lamp_1"]["class"] = "security"      # never a row worked out for another table
        assert line.known(p) is None
        p.house_table["light.lamp_1"]["class"] = "comfort"
        return max(gaps)
    assert min(asyncio.run(go()) for _ in range(3)) < LIMIT_S


# ------------------------------------------------------------------ U7-03 and H7-07: keys

BAD_KEYS = {
    "feeds at the top": ({"feeds": {"switch.a": "camera_or_recorder"}}, "feeds"),
    "camera_sources at the top": ({"camera_sources": ["HDMI 2"]}, "camera_sources"),
    "plain_sources at the top": ({"plain_sources": ["Zephyr"]}, "plain_sources"),
    "footage at the top": ({"library_has_footage": True}, "library_has_footage"),
    "money in a row": ({"house": {"light.a": {"class": "comfort", "money_servers": ["shop"]}}}, "money_servers"),
    "money among the servers": ({"servers": {"money_servers": {"shop": "never"}}}, "money_servers"),
    "names one level down": ({"house": {TV: {"class": "comfort", "devices": None, "media": {"camera_sources": ["x"]}}}}, "media"),
    "a wrong spelling": ({"house": {"switch.a": {"class": "comfort", "feed": "camera_or_recorder"}}}, "feed"),
    "a wrong spelling at the top": ({"money_server": ["shop"]}, "money_server"),
    "a capital": ({"house": {TV: {"class": "comfort", "Camera_sources": ["HDMI 2"]}}}, "form"),
    "a device at the top": ({"light.secretname": {"class": "comfort"}}, "form"),
    "a device among the servers": ({"servers": {"lock.secretname": {"class": "security"}}}, "server 1"),
    "a note": ({"about": "secretname wrote this"}, "about")}


@pytest.mark.parametrize("what", BAD_KEYS)
def test_u7_03_h7_07_the_products_door_refuses_a_key_it_does_not_read(folder, what):
    data, named = BAD_KEYS[what]
    p, out = load(folder, data)
    assert out["table"] == "refused" and named in out["table_why"], out
    for secret in ("secretname", "HDMI", "Zephyr", "shop", "switch.a", "light.a"):
        assert secret not in out["table_why"]


def test_u7_03_h7_07_the_in_process_door_ignores_what_it_ignored_before(tmp_path):
    old = {"about": "a note", "house_about": {"x": 1}, "Owner": 1,
           "servers": {"news": {"read": "allow"}, "feeds": {"list": "allow"}},
           "house": {"light.a": {"class": "comfort", "note": "by hand", "colour": 3}}}
    p = policy(rows={})
    p.table_file_ok = lambda path: (True, "")
    assert p.load_owner_table(write(tmp_path, old)) == (True, "")
    for what in ("feeds at the top", "camera_sources at the top", "footage at the top", "money in a row",
                 "names one level down"):                        # new in round 7, so in no older table
        ok, why = p.load_owner_table(write(tmp_path, BAD_KEYS[what][0]))
        assert not ok and "not read" in why, what


# ------------------------------------------------------------------ U7-04: no text stops the brain

HALVES = {
    "a server": '{"servers": {"\\ud83d": {"x": "bad"}}}', "a device": '{"house": {"light.a": {"name": "\\ud83d"}}}',
    "the owner": '{"owner_name": "a\\udc00"}', "a key": '{"\\ud83d": 1}'}


@pytest.mark.parametrize("what", HALVES)
def test_u7_04_half_a_letter_is_refused_and_said_nowhere(folder, tmp_path, what):
    p = policy(rows={})
    p.audit.path = tmp_path / "audit.jsonl"
    write(folder, HALVES[what])
    out = p.load_policy_folder(folder)
    assert out["table"] == "refused" and "clean text" in out["table_why"]
    out["table_why"].encode("utf-8")
    assert "owner_table_refused" in p.audit.path.read_text(encoding="utf-8")


def test_u7_04_the_audit_log_never_raises_and_such_a_call_is_refused(tmp_path):
    p = policy()
    p.audit.path = tmp_path / "audit.jsonl"
    p.audit.record("x", why=HALF)
    assert "\\ud83d" in p.audit.path.read_text(encoding="utf-8")
    assert p.decide(HA + "turn_on", {"entity_id": "light.lamp"}).behavior == "allow"
    p.confirm = None
    assert p.decide("mcp__files__write", {"path": "a"}).behavior == "ask"
    assert p.decide("mcp__files__write" + HALF, {"path": "a"}).behavior == "deny"      # as when writing it raised


def test_u7_04_any_error_of_the_loader_is_a_refusal(folder, monkeypatch):
    write(folder, FULL)
    for fault in (KeyError("secretname"), RecursionError("secretname"), UnicodeError("secretname")):
        def fails(*a, fault=fault, **k):
            raise fault
        monkeypatch.setattr(OF, "parse_table", fails)
        p = policy(rows={})
        out = p.load_policy_folder(folder)
        assert out["table"] == "refused" and "secretname" not in out["table_why"]
        assert audit(p, "owner_table_refused")


def test_u7_04_a_name_of_the_house_with_half_a_letter_gives_no_list(tmp_path):
    port = FakeHouse()
    port.states[0]["attributes"]["friendly_name"] = "Lamp" + HALF

    async def body(f, got, events):
        f.start()
        await wait_for(lambda: events)
        assert not got and "clean text" in events[0][1]["why"] and not f.path.exists()
    run(body, port, tmp_path)


# ------------------------------------------------------------------ U7-05: what a refused reload keeps

STRICT = {"servers": {"memory": {"recall": "never"}, "timers": {"set_timer": "never"}, "mail": {"send_email": "allow"}},
          "money_servers": ["shop"], "guests_may_use_comfort": True, "owner_name": "Owner A",
          "house": {"light.lamp": ROWS["light.lamp"],
                    "switch.relay_4": {"class": "security", "name": "Relay", "feeds": "camera_or_recorder"}}}


def test_u7_05_a_refused_reload_keeps_exactly_the_stricter_rows(folder):
    p, _ = load(folder, STRICT)
    recall = "mcp__memory__recall"
    for _ in range(2):                                           # refused again: kept again
        write(folder, "{")
        out = p.load_policy_folder(folder)
        assert out["table"] == "refused" and out["kept"] == 4
        p.unlock_owner("local_page")
        assert p.decide(recall, {}).behavior == "deny" == p.decide("mcp__timers__set_timer", {}).behavior
        assert p.decide("mcp__shop__browse", {}).rule == "money_server"
        assert p.connector_decision("mcp__mail__send_email") is None
        assert sorted(p.house_table) == ["switch.relay_4"] and not p.guest_house_allowed and p.owner_name is None
        d = p.decide(HA + "turn_off", {"entity_id": "switch.relay_4"})
        assert (d.behavior, d.confirm_by) == ("ask", "phone")
        assert p.decide(HA + "turn_on", {"entity_id": "light.lamp"}).behavior == "ask"
    write(folder, {})                                            # a good file: nothing of before is left
    assert p.load_policy_folder(folder)["table"] == "loaded" and in_force(p) == (None, [], False, None, [])
    assert p.decide(recall, {}).behavior == "allow"


def test_u7_05_at_a_start_there_is_nothing_to_keep(folder):
    p, out = load(folder, "{")
    assert out["kept"] == 0 and in_force(p) == (None, [], False, None, [])


def test_u7_05_what_the_owner_is_told_is_true(tmp_path, folder):
    async def body(app, pol):
        told = []
        app.notify_owner = lambda kind, text: told.append(text)
        app.policy_dir = folder
        write(folder, "{")
        await app.reload_owner_files()                                 # as at a start: no table before it
        assert "I can't know until it is repaired" in told[-1] and "stay as they were" not in told[-1]
        write(folder, STRICT)
        await app.reload_owner_files()
        write(folder, "{")
        await app.reload_owner_files()
        assert "stay as they were" in told[-1] and "marked never" in told[-1]
        for text in told:                                        # untrue: the brain's own tools are not asked about
            assert "about every tool." not in text and "I have no rule of my own for" in text
    with_app(tmp_path, body)


# ------------------------------------------------------------------ U7-06: the spelling of a server

@pytest.mark.parametrize("name", ["Big Bank", "big-bank", "BIG_BANK", " big.bank ", "mcp__big_bank"])
def test_u7_06_a_money_server_is_found_however_it_is_written(folder, name):
    p, out = load(folder, {"money_servers": [name, "my__shop"]})
    assert out["table"] == "loaded"
    for tool in ("mcp__Big_Bank__list", "mcp__big-bank__list", "mcp__big_bank__a__b", "mcp__my__shop__list", "mcp__my_shop__x"):
        assert p.decide(tool, {}).rule == "money_server", tool
    assert p.decide("mcp__bigbank2__list", {}).rule != "money_server"


def test_u7_06_a_never_row_too(folder):
    p, _ = load(folder, {"servers": {"Big Bank": {"list accounts": "never", "read": "allow"}}})
    assert p.decide("mcp__Big_Bank__list_accounts", {}).behavior == "deny"
    assert p.connector_decision("mcp__Big_Bank__read") is None    # an allow only as it is written


# ------------------------------------------------------------------ U7-07, U7-08, U7-09: who may answer, and until when

def test_u7_07_with_no_known_holder_only_a_no_is_taken(tmp_path):
    async def body(app, pol):
        pol.unlock_from_phone(PHONE_A)
        pol.unlock_owner("remote_control")                       # renewed another way: no phone holds it now
        assert pol.unlock_phone is None
        task, q = await ask(app, pol)
        for kw in ({"phone": PHONE_A}, {"phone": PHONE_B}, {}):
            assert app.answer_question(q, True, **kw) == "not_holder"
        assert not task.done()
        assert app.answer_question(q, False) == "answered"
        assert (await task).behavior == "deny"
        assert audit(pol, "confirmation")[-1]["by"] == "phone (not named)"       # U7-09
    with_app(tmp_path, body)


def test_u7_08_the_lock_itself_answers_the_question(tmp_path):
    async def body(app, pol):
        pol.unlock_from_phone(PHONE_A)
        task, _ = await ask(app, pol)
        pol.lock()
        assert (await asyncio.wait_for(task, 1.0)).behavior == "deny"       # at once, not at the question's own time limit
        assert audit(pol, "confirmation")[-1]["by"] == "the lock"
    with_app(tmp_path, body)


@pytest.mark.parametrize("how", ["lock", "other phone", "no phone"])
def test_u7_08_an_open_question_ends_with_its_unlock(tmp_path, how):
    async def body(app, pol):
        pol.unlock_from_phone(PHONE_A)
        task, q = await ask(app, pol)
        pol.unlock_from_phone(PHONE_A)                           # the same phone renews: the question stays
        await asyncio.sleep(0)
        assert not task.done() and app.policy.unlock_epoch == 1
        {"lock": pol.lock, "other phone": lambda: pol.unlock_from_phone(PHONE_B),
         "no phone": lambda: pol.unlock_owner("local_page")}[how]()
        if how == "lock":
            pol.unlock_from_phone(PHONE_A)                       # at once: the old question is still over
        assert app.answer_question(q, True, phone=pol.unlock_phone or PHONE_A) == "no_question"
        assert (await task).behavior == "deny"
        assert audit(pol, "question_closed")[-1]["why"]
        line = audit(pol, "confirmation")[-1]
        assert line["answer"] is False and line["by"] == "the lock"
    with_app(tmp_path, body)


def test_u7_08_authorize_itself_compares_the_unlock():
    async def go():
        p = policy()

        async def yes_in_another_unlock(req):
            p.lock()
            p.unlock_owner("local_page")
            return True
        p.confirm = yes_in_another_unlock
        d = await p.authorize("mcp__files__write", {"path": "a"})
        assert d.behavior == "deny" and "unlock ended" in d.reason and not p._grants
    asyncio.run(go())


async def deep_question(app):
    n = len([e for e in app.events if e["kind"] == "confirm_asked"])
    task = asyncio.create_task(app._maybe_deep("think hard about this", SimpleNamespace(model=None)))
    for _ in range(400):
        await asyncio.sleep(0.005)
        asked = [e for e in app.events if e["kind"] == "confirm_asked"]
        if len(asked) > n:
            return task, asked[-1]["question_id"]
    raise AssertionError("not asked")


class Model:
    async def set_model(self, name):
        pass


def test_u7_08_the_deep_model_is_never_approved_while_locked_and_the_audit_says_who(tmp_path):
    async def body(app, pol):
        pol.unlock_from_phone(PHONE_A)
        app.client = Model()
        task, q = await deep_question(app)
        assert len(q) == 16 and app.answer_question("f" * 16, True, phone=PHONE_A) == "stale_question"      # U7-11: it has an id
        pol.lock()
        app.crown_hold(1.5)
        assert await task is False
        assert audit(pol, "confirmation")[-1]["answer"] is False

        real = pol.on_unlock_changed                              # and when nobody closed the question
        pol.unlock_from_phone(PHONE_A)
        task, q = await deep_question(app)
        pol.on_unlock_changed = None
        pol.lock()
        app._confirm_future.set_result(True)
        assert await task is False
        pol.on_unlock_changed = real

        pol.unlock_from_phone(PHONE_A)
        task, q = await deep_question(app)
        assert app.answer_question(q, True, phone=PHONE_A) == "answered"
        assert await task is not False
        line = audit(pol, "confirmation")[-1]
        assert (line["tool"], line["answer"], line["by"]) == ("deep_model", True, f"phone:{PHONE_A}")
        app.client = None
    with_app(tmp_path, body)


def test_u7_09_the_old_door_is_named_in_the_audit_and_no_product_file_uses_it(tmp_path):
    async def body(app, pol):
        task, _q = await ask(app, pol)
        app.phone_answer(False)
        await task
        assert audit(pol, "confirmation")[-1]["by"] == "phone (in-process, no id)"
    with_app(tmp_path, body)
    users = [f"{f.name}:{n}" for f in BRAIN.rglob("*.py") for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1)
             if re.search(r"\bphone_answer\([^)]", line) and "def phone_answer" not in line]
    assert not users, users


# ------------------------------------------------------------------ U7-10: silent faults of the folder

def test_u7_10_may_not_look_is_refused_and_absent_is_written(folder, monkeypatch):
    p = policy(rows={})
    assert p.load_policy_folder(folder)["table"] == "absent"
    assert len(audit(p, "owner_table_absent")) == 1               # at a start too
    write(folder, FULL)
    p.load_policy_folder(folder)
    real = os.lstat

    def closed(path, *a, **k):
        if str(path).startswith(str(folder) + "/"):
            raise PermissionError(13, "closed", str(path))
        return real(path, *a, **k)
    monkeypatch.setattr(P.os, "lstat", closed)
    out = p.load_policy_folder(folder)
    assert out["table"] == out["snapshot"] == "refused" and "may not look" in out["table_why"]
    assert in_force(p) == KEPT


def test_u7_10_the_owner_is_told_once_that_the_list_cannot_be_stored(tmp_path):
    async def body(app, pol):
        told = []
        app.notify_owner = lambda kind, text: told.append(kind)
        for _ in range(3):
            app._house_list_event("house_devices_fetched", why="not stored (PermissionError)", devices=4)
        app._house_list_event("house_devices_not_fetched", why="no answer in time")
        app._house_list_event("house_devices_fetched", why="not stored (PermissionError)", devices=4)
        assert told == ["house_devices_not_stored"]
        app._house_list_event("house_devices_fetched", why=None, devices=4)      # it was stored in between: told anew
        app._house_list_event("house_devices_fetched", why="not stored (OSError)", devices=4)
        assert told == ["house_devices_not_stored"] * 2
        assert len(audit(pol, "house_devices_fetched")) == 6
    with_app(tmp_path, body)


def test_u7_10_the_fetchers_report_reaches_that_notice(tmp_path):
    async def go():
        from risha_brain.app.stack import make_stack
        from risha_brain.voice.base import ConsoleTTS
        s = await make_stack(memory_dir=tmp_path / "mem", persona_dir=tmp_path / "none", connect_model=False,
                             tts=ConsoleTTS(out=lambda x: None, simulate_time=False), state_dir=tmp_path / "state",
                             house_port=FakeHouse())
        told = []
        s.app.notify_owner = lambda kind, text: told.append(kind)
        (tmp_path / "a file").write_text("")
        s.app.house_fetcher.path = tmp_path / "a file" / "house_devices.json"
        s.app.house_fetcher.start()
        await wait_for(lambda: told)
        assert told == ["house_devices_not_stored"] and s.policy.house_snapshot is not None
        # U7-11: a reload asks the house again
        n = s.app.house_fetcher.port.asked.count("get_states")
        await s.app.reload_owner_files()
        await wait_for(lambda: s.app.house_fetcher.port.asked.count("get_states") > n)
        await s.close()
    asyncio.run(go())


# ------------------------------------------------------------------ U7-11: the seven faults no test caught
# (the deep model's question without an id: test_u7_08_the_deep_model...; a reload that does not ask the house again: above)

def test_u7_11_an_id_cannot_be_guessed_from_the_one_before(tmp_path):
    async def body(app, pol):
        ids = []
        for n in range(12):
            task, q = await ask(app, pol, n)
            app.answer_question(q, False)
            await task
            ids.append(int(q, 16))
        steps = [abs(b - a) for a, b in zip(ids, ids[1:])]
        assert len(set(ids)) == 12 and min(steps) > 2 ** 32 and ids != sorted(ids) and ids != sorted(ids, reverse=True)
    with_app(tmp_path, body)


def test_u7_11_the_crown_is_named_in_the_audit(tmp_path):
    async def body(app, pol):
        task = asyncio.create_task(pol.authorize("mcp__files__write", {"path": "a"}))
        for _ in range(100):
            await asyncio.sleep(0.005)
            if app._confirm_future is not None:
                break
        await app.speech_done()
        assert app.crown_hold(3.0) == "allowed"
        assert (await task).behavior == "allow"
        assert audit(pol, "confirmation")[-1]["by"] == "crown"
    with_app(tmp_path, body)


def test_u7_11_lock_forgets_who_held_the_unlock():
    p = policy()
    p.unlock_from_phone(PHONE_A)
    p.lock()
    assert p.unlock_phone is None


def test_u7_11_the_late_list_of_a_given_up_fetch_is_not_stored(tmp_path):
    hold = threading.Event()

    class Slow(FakeHouse):
        def ask(self, request, **fields):
            if request == "homeassistant/expose_entity/list":      # the last question before the list is joined
                hold.wait(10)
            return super().ask(request, **fields)
    for giving_up in (False, True):
        snap = S.build_snapshot(FakeHouse(), 1.0)
        S.store_snapshot(snap, tmp_path / str(giving_up) / "x.json", lambda: not giving_up)
        assert (tmp_path / str(giving_up) / "x.json").exists() is not giving_up

    async def body(f, got, events):
        f.start()
        await wait_for(lambda: events)
        assert events[0][1]["why"] == "no answer in time"
        f._timer.cancel()
        hold.set()
        for t in f._threads:
            t.join(5)
        await asyncio.sleep(0.05)
        assert not got and not f.path.exists()
    try:
        run(body, Slow(), tmp_path, deadline_s=0.05)
    finally:
        hold.set()


def test_u7_11_the_owner_of_the_lists_file_is_checked(tmp_path, monkeypatch):
    sub = tmp_path / "policy" / "snapshot"
    sub.mkdir(parents=True, mode=0o700)
    f = sub / "house_devices.json"
    f.write_text(json.dumps(OF.Snapshot(NOW, devices()).as_json()))
    os.chmod(f, 0o600)
    OF.read_json(f, writer="brain")
    me, real = os.geteuid(), os.stat
    monkeypatch.setattr(OF.os, "geteuid", lambda: me + 1)

    def above_is_third(path, *a, **k):                           # the policy folder belongs to neither
        st = real(path, *a, **k)
        return SimpleNamespace(st_uid=me + 2, st_gid=st.st_gid, st_mode=st.st_mode) if Path(path).name == "policy" else st
    monkeypatch.setattr(OF.os, "stat", above_is_third)
    with pytest.raises(OF.Refused, match="another user"):
        OF.read_json(f, writer="brain")


# ------------------------------------------------------------------ U7-12

def test_u7_12_a_linked_policy_folder_is_refused(folder, tmp_path):
    write(folder, FULL)
    link = tmp_path / "link"
    link.symlink_to(folder)
    p = policy(rows={})
    out = p.load_policy_folder(link)
    assert out["table"] == out["snapshot"] == "refused" and "link" in out["table_why"]
    assert in_force(p) == (None, [], False, None, [])


def test_u7_12_a_reason_quotes_nothing_of_the_file(folder):
    mark = "secretname"
    for data in ({"servers": {mark: {"x": "bad"}}}, {"servers": {"a": {mark: "bad"}}}, {"house": {mark.upper(): {}}},
                 {"house": {f"light.{mark}": 1}}, {"house": {f"light.{mark}": {"class": mark}}},
                 {"house": {f"light.{mark}": {"feeds": mark}}}, {"house": {f"lock.{mark}": {"class": "comfort"}}},
                 {"house": {f"light.{mark}": {"camera_sources": [mark]}}}, {"money_servers": mark}, {"owner_name": [mark]},
                 {"house": {f"scene.{mark}": {"class": "comfort", "devices": [f"lock.{mark}"]}}}):
        _p, out = load(folder, data)
        assert out["table"] == "refused" and mark not in out["table_why"].lower(), out["table_why"]


# ------------------------------------------------------------------ H7-01: a read of a camera's plug

@pytest.mark.parametrize("entity,row", [
    ("switch.doorbell_plug", {"class": "comfort"}), ("switch.p1", {"class": "comfort", "name": "Front door cam"}),
    ("switch.nvr_power", {"class": "security"})])
def test_h7_01_where_r01_applies_every_call_needs_the_phone(entity, row):
    rows = {**ROWS, entity: row}
    for tool in ("get_state", "turn_on", "turn_off", "toggle", "homeassistant_get_entity"):
        assert decide(tool, {"entity_id": entity}, rows) == PHONE, tool
        assert decide(tool, {"entity_id": entity}, rows, folder=True, snap=devices()) == PHONE, tool
    if "name" in row:
        assert decide("GetLiveContext", {"name": row["name"]}, rows) == PHONE


# ------------------------------------------------------------------ H7-02: the house's own list wins on the strict side

AWNING = {**ROWS, "cover.awning": {"class": "comfort", "name": "Awning", "device_class": "awning", "area": "Terrace"},
          "scene.sun": {"class": "comfort", "name": "Sun", "devices": ["cover.awning"]},
          "group.sun": {"class": "comfort", "name": "Sun group", "devices": ["cover.awning"]},
          "switch.odd": {"class": "comfort", "name": "Odd"}}
AWNING_CALLS = [("HassTurnOn", {"name": "Awning"}), ("open_cover", {"entity_id": "cover.awning"}),
                ("HassSetPosition", {"name": "Awning", "position": 100}), ("turn_on", {"entity_id": "scene.sun"}),
                ("HassTurnOn", {"name": "Sun"}), ("turn_on", {"entity_id": "group.sun"}),
                ("HassTurnOn", {"area": "Terrace", "domain": ["cover"]})]


def awning_list(kind):
    return [d for d in devices()] + [dev("cover.awning", "Awning", "Terrace", device_class=kind), dev("scene.sun", "Sun"),
                                     dev("group.sun", "Sun group"), dev("switch.odd", "Odd")]


@pytest.mark.parametrize("tool,args", AWNING_CALLS)
def test_h7_02_a_cover_is_what_the_house_says_it_is(tool, args):
    for kind in ("garage", "gate", "door", "window", "damper", None, "Garage"):
        assert decide(tool, args, AWNING, folder=True, snap=awning_list(kind)) == PHONE, kind
    assert decide(tool, args, AWNING, folder=True) == PHONE                            # no list: a cover is not sure
    assert decide(tool, args, AWNING, folder=True, snap=awning_list("awning"), at=NOW - 90000) == PHONE
    assert decide(tool, args, AWNING, folder=True, snap=devices()) == PHONE            # not on it
    for kind in ("awning", "blind", "shade", "curtain", "shutter", "Awning"):
        if "area" not in args:                                                         # (a room of covers always asks)
            assert decide(tool, args, AWNING, folder=True, snap=awning_list(kind)) == PLAIN, kind
    if "area" not in args:
        assert decide(tool, args, AWNING) == PLAIN                                     # in-process: today's reading


def test_h7_02_closing_or_reading_a_cover_in_doubt_asks_the_phone_too():
    for tool, args in (("HassTurnOff", {"name": "Awning"}), ("HassSetPosition", {"name": "Awning", "position": 0}),
                       ("get_state", {"entity_id": "cover.awning"})):
        assert decide(tool, args, AWNING, folder=True, snap=awning_list("garage")) == PHONE, tool
        assert decide(tool, args, AWNING, folder=True) == PHONE, tool


def test_h7_02_any_device_the_house_calls_security():
    for kind in ("lock", "garage_door", "door", "gate"):
        snap = [d for d in awning_list("awning") if d["entity_id"] != "switch.odd"] + [dev("switch.odd", "Odd", device_class=kind)]
        p = policy(rows=AWNING)
        p.from_policy_folder = True
        p.set_house_snapshot(OF.Snapshot(NOW, snap))
        want = p._locked_security("switch.odd", {"device_class": kind})
        assert (decide("turn_on", {"entity_id": "switch.odd"}, AWNING, folder=True, snap=snap) != PLAIN) == want
    assert p._locked_security("switch.odd", {"device_class": "garage"}) is (
        decide("turn_on", {"entity_id": "switch.odd"}, AWNING, folder=True,
               snap=[dev("switch.odd", "Odd", device_class="garage")]) != PLAIN)


# ------------------------------------------------------------------ H7-03, H7-08: ids in name and room fields

@pytest.mark.parametrize("name", ["light.lamp.", "x light.lamp", "light.lamp light.desk", ".light.lamp", "light.lamp!",
                                  "Nobody", "light.nobody"])
def test_h7_03_an_id_counts_only_as_the_whole_name(name):
    lock = devices() + [dev("lock.x", name)]
    for kw in ({}, {"folder": True}, {"folder": True, "snap": devices()}, {"folder": True, "snap": lock}):
        for tool, args in (("HassTurnOn", {"name": name}), ("turn_off", {"entity_id": "light.lamp", "name": name}),
                           ("HassMediaPause", {"name": name})):
            assert decide(tool, args, **kw)[1] == "deny" and decide(tool, args, **kw)[0] in ("phone", "crown"), (tool, args, kw)
        if name != "light.nobody":
            assert decide("HassTurnOn", {"name": name}, **kw) == PHONE, kw
    assert decide("HassTurnOn", {"name": "light.lamp"}) == PLAIN


@pytest.mark.parametrize("name", ["light.lamp.", "my light.lamp", "light.lamp light.desk"])
def test_h7_03_an_id_inside_a_name_is_no_device_of_the_call(name):
    r = HR.read_call("HassTurnOn", {"name": name}, ROWS)
    assert not r.entities and not r.devices and r.unmatched
    assert HR.read_call("HassTurnOn", {"name": " Light.Lamp "}, ROWS).entities == ["light.lamp"]


@pytest.mark.parametrize("key", ["area", "room"])
def test_h7_08_an_id_in_a_room_field_is_no_device(key):
    for kw in ({}, {"folder": True, "snap": devices()}, {"folder": True, "snap": devices() + [dev("lock.x", "X", "light.lamp")]}):
        assert decide("HassTurnOff", {key: "light.lamp"}, **kw) == PHONE
        assert decide("turn_off", {key: "light.lamp", "entity_id": "light.lamp"}, **kw) == PHONE
    p = policy()
    d = p.decide(HA + "HassTurnOff", {"area": "light.lamp"})
    q = confirm_question_text(P.ConfirmRequest(HA + "HassTurnOff", {"area": "light.lamp"}, d.reason, "owner", d.confirm_by),
                              names=p.house_table)
    assert "Lantern" not in q                                     # nor is it asked about as that device


# ------------------------------------------------------------------ H7-04, H7-05: declared names

CAMERAS = ["CAM\u0662", "Cam2", "\u0643\u064e\u0627\u0645\u064a\u0631\u0627", "\u0643\u0627\u0640\u0645\u064a\u0631\u0627",
           "\u06a9\u0627\u0645\u06cc\u0631\u0627", "\u0643\u0627\u0645\u06cc\u0631\u0627", "\u0643\u0627\u0645\u064a\u0631\u0647",
           "C\u0430mera", "C\u03b1mera", "C4mera", "R1ng", "Kamera", "K\u00e1mera", "Netatmo", "RTSP Player", "Scrypted",
           "Baby monitor", "Foscam", "Frigate", "Synology Surveillance", "\u0645\u0631\u0627\u0642\u0628\u0629"]


@pytest.mark.parametrize("name", CAMERAS)
def test_h7_04_a_camera_in_another_spelling_is_ignored(name):
    rows = {**ROWS, TV: {**ROWS[TV], "plain_sources": [name, "Zephyr"]}}
    assert decide("select_source", {"entity_id": TV, "source": name}, rows)[0] != "allow"
    assert decide("select_source", {"entity_id": TV, "source": "Zephyr"}, rows)[0] == "allow"
    assert policy(rows=rows).ignored_plain_names() == {TV: [name]}


@pytest.mark.parametrize("name", ["HDMI1", "HDMI 2", "Zephyr", "MBC4", "Al Jazeera", "Nova 3", "TV5Monde", "Dubai One",
                                  "\u0627\u0644\u062c\u0632\u064a\u0631\u0629", "\u0623\u063a\u0627\u0646\u064a \u0627\u0644\u0635\u0628\u0627\u062d"])
def test_h7_04_honest_names_still_count(name):
    assert HR.declared_name_why(name) == ""


def test_h7_05_a_camera_s_input_on_one_player_is_plain_on_none():
    rows = {**ROWS, TV: {**ROWS[TV], "plain_sources": ["Zephyr", "Nova"]},
            "media_player.den": {"class": "comfort", "name": "Den", "camera_sources": ["ZEPHYR"]}}
    assert decide("select_source", {"entity_id": TV, "source": "Zephyr"}, rows)[0] == "phone"
    assert decide("select_source", {"entity_id": TV, "source": "Nova"}, rows)[0] == "allow"
    assert policy(rows=rows).ignored_plain_names() == {TV: ["Zephyr"]}


# ------------------------------------------------------------------ H7-06: R01 in both languages

@pytest.mark.parametrize("name", ["Kamera", "\u0643\u0627\u0645\u064a\u0631\u0627 \u0627\u0644\u0628\u0627\u0628",
                                  "\u0645\u0642\u0628\u0633 \u0643\u064e\u0627\u0645\u064a\u0631\u0627", "\u06a9\u0627\u0645\u06cc\u0631\u0627",
                                  "Arlo plug", "Blue Iris PC", "Reolink", "Baby monitor", "C4mera", "babymonitor_plug", "Porch cam",
                                  "UniFi Protect", "Eufy Security", "Tapo camera", "Kasa cam 2", "Recorder NVR"])
def test_h7_06_a_plug_named_like_a_camera_in_either_language(name):
    rows = {**ROWS, "switch.x1": {"class": "comfort", "name": name}}
    assert decide("turn_off", {"entity_id": "switch.x1"}, rows) == PHONE
    # the owner's own answer is the remedy
    assert decide("turn_off", {"entity_id": "switch.x1"},
                  {**rows, "switch.x1": {**rows["switch.x1"], "feeds": "comfort"}}) == PLAIN


@pytest.mark.parametrize("name", ["Ring light", "Blink lamp", "Nest of tables", "Canary lamp", "Carlo's lamp", "Heater",
                                  "Tapo P100", "Kasa plug", "Tuya plug 3", "Smart Life plug", "SmartLife heater", "UniFi switch",
                                  "Ubiquiti router", "monitor plug", "Desk monitor", "Heart monitor", "Wyze plug", "Eufy lamp",
                                  "Hikvision", "Dahua plug",          # fix round 2, HOUSE-R107: they make plugs too
                                  "\u0645\u0635\u0628\u0627\u062d \u0627\u0644\u0645\u0643\u062a\u0628"])
def test_h7_06_ordinary_words_are_no_camera(name):
    rows = {**ROWS, "switch.x1": {"class": "comfort", "name": name}}
    assert decide("turn_off", {"entity_id": "switch.x1"}, rows) == PLAIN


def test_n20_every_name_of_the_one_list_is_marked_and_a_players_names_are_judged_as_before():
    assert set(HR.MAKER_MARKS) == set(HR.CAMERA_APP_NAMES)
    assert set(HR.MAKER_MARKS.values()) == {HR.CAMERA_ONLY, HR.ALSO_PLUGS, HR.ORDINARY_WORD}
    for name, mark in HR.MAKER_MARKS.items():
        assert HR.plug_feeds_camera(name) == (mark == HR.CAMERA_ONLY or name == "foscam"), name      # it ends in "cam"
        assert policy()._declared_why(name), name                       # decision 12: every one still refused for a player
    for name in ("Monitor", "Second monitor", "Tapo", "Smart Life", "UniFi", "Kasa"):
        assert policy()._declared_why(name), name


# ------------------------------------------------------------------ H7-09: a group is read like a scene

def test_h7_09_a_group_that_holds_a_lock_is_refused(folder):
    for kind in ("group", "scene"):
        for devs in (["light.lamp", "lock.front_door"], [], ["light.nobody"]):
            _p, out = load(folder, {"house": {**ROWS, f"{kind}.all": {"class": "comfort", "devices": devs}}})
            assert out["table"] == "refused", (kind, devs)
        _p, out = load(folder, {"house": {**ROWS, f"{kind}.all": {"class": "comfort", "devices": ["light.lamp"]}}})
        assert out["table"] == "loaded"


def test_h7_09_what_the_house_says_is_in_it_counts():
    rows = {**ROWS, "group.all": {"class": "comfort", "name": "All", "devices": ["light.lamp"]},
            "scene.eve": {"class": "comfort", "name": "Evening", "devices": ["light.lamp"]},
            "light.pair": {"class": "comfort", "name": "Pair"}}
    for e in ("group.all", "scene.eve", "light.pair"):
        snap = lambda m: devices() + [dev(e, rows[e]["name"], members=m)]  # noqa: E731
        call = ("turn_on", {"entity_id": e})
        assert decide(*call, rows, folder=True, snap=snap(["light.lamp", "light.desk"])) == PLAIN
        for m in (["light.lamp", "lock.front_door"], ["light.unknown"], ["light.lamp", "cover.gate"]):
            assert decide(*call, rows, folder=True, snap=snap(m)) != PLAIN, (e, m)
        assert decide(*call, rows, folder=True, snap=snap(None)) == PLAIN              # the hand-written ones (open)


# ------------------------------------------------------------------ H7-10: two faults no test caught

def test_h7_10_n5_never_makes_a_security_player_milder():
    locked = {**ROWS, "media_player.lounge": {"class": "security", "name": "Lounge", "area": "Lounge"}}
    for tool in ("HassTurnOn", "HassTurnOff", "HassMediaPause"):
        assert decide(tool, {"name": "Lounge"}, locked, folder=True, snap=devices()) == PHONE, tool


def test_h7_10_r01_reads_the_names_on_the_houses_own_list():
    rows = {**ROWS, "switch.x1": {"class": "comfort", "name": "Plug"}}
    for d in (dev("switch.x1", "Porch camera"), dev("switch.x1", "Plug", aliases=["Porch camera"]),
              dev("switch.x1", "Plug", registry_name="Porch camera")):
        assert decide("turn_off", {"entity_id": "switch.x1"}, rows, folder=True, snap=devices() + [d]) == PHONE
    assert decide("turn_off", {"entity_id": "switch.x1"}, rows, folder=True, snap=devices() + [dev("switch.x1", "Plug")]) == PLAIN


# ------------------------------------------------------------------ leftovers of the mind lane

def _board():
    import test_round7_bg_lock as B
    return B


@pytest.mark.parametrize("lock_at,tool_at,state", [(0.3, 0.8, "start"), (0.05, 0.8, "start"), (0.3, 0.8, "progress"),
                                                   (None, 0.0, "start")])
def test_m7_2r01_a_note_of_the_owners_turn_after_a_lock_in_it(tmp_path, lock_at, tool_at, state):
    """The re-checker's own four cases, all the way to the prompt of the guest who speaks next."""
    B = _board()

    async def main():
        s = await B.stack(tmp_path, [[("sleep", tool_at), ("tool", "body.task", {"state": state, "label": B.NOTE}),
                                      ("text", "On it.")]], owner=True)
        if lock_at is None:                                      # the call was allowed, and the lock lands while it waits
            real = s.app._end_thinking

            async def slow(*a, **k):
                s.app.policy.lock()
                await asyncio.sleep(0.1)
                return await real(*a, **k)
            s.app._end_thinking = slow
        turn = asyncio.create_task(s.app.hear("keep an eye on my mail"))
        if lock_at is not None:
            await asyncio.sleep(lock_at)
            s.app.policy.lock()
        await turn
        assert not s.body.devices.tasks.open() and not s.body.devices.tasks.finished
        if lock_at is None:
            s.app._end_thinking = real
        B.FakeClient.scripts = [[("text", "Hi.")]]
        await s.app.hear("hello, what were you doing?")
        prompt = B._prompts()[-1]
        assert "role guest" in prompt and "zebra42" not in prompt and "bank" not in prompt
        if lock_at is not None:                                  # refused before anything of it is written down
            assert not [e for e in s.app.events if "zebra42" in json.dumps(e, default=str)]
            assert "zebra42" not in B._files_text(tmp_path)
        await s.close()
    B.run(main())


def test_m7_2r01_an_entry_carries_the_unlock_its_turn_began_in(tmp_path):
    B = _board()

    async def main():
        s = await B.stack(tmp_path, [[("sleep", 0.4), ("text", "Done.")]], owner=True)
        turn = asyncio.create_task(s.app.hear("keep an eye on my mail"))
        await asyncio.sleep(0.1)
        began = s.app.policy.unlock_epoch
        s.app.policy.lock()
        s.body.devices.tasks.update("start", B.NOTE)              # written past every check of the call itself
        assert [t["unlock"] for t in s.body.devices.tasks.open()] == [began]
        s.app.role_wall_check()
        assert not s.body.devices.tasks.open()
        await turn
        await s.close()
    B.run(main())


def test_m7_2r01_a_new_unlock_does_not_take_over_the_old_turns_note(tmp_path):
    B = _board()

    async def main():
        s = await B.stack(tmp_path, [[("sleep", 0.4), ("tool", "body.task", {"state": "start", "label": B.NOTE}),
                                      ("text", "On it.")]], owner=True)
        turn = asyncio.create_task(s.app.hear("keep an eye on my mail"))
        await asyncio.sleep(0.1)
        s.app.policy.lock()
        s.app.policy.unlock_owner("local_page")
        await turn
        assert not s.body.devices.tasks.open()
        B.FakeClient.scripts = [[("tool", "body.task", {"state": "start", "label": "laundry"}), ("text", "On it.")]]
        await s.app.hear("and the laundry")                       # a turn of the new unlock is as before
        assert [t["label"] for t in s.body.devices.tasks.open()] == ["laundry"]
        await s.close()
    B.run(main())


def names_table(*rows):
    return {e: {"class": "security", "name": n, **({"area": a} if a else {})} for e, n, a in rows}


def question(names, args, tool="turn_off", lang="en", by="crown_or_phone"):
    return confirm_question_text(P.ConfirmRequest(HA + tool, args, "", "owner", by), lang, names=names)


@pytest.mark.parametrize("room,third", [
    ("Big upstairs guest room east wing", "Heater in Big upstairs guest room"),
    ("Old summer kitchen behind the garden", "Heater in Old summer kitchen"),
    ("The very small attic room upstairs", "Heater in The very small attic")])
def test_m7_2r02_the_room_is_checked_as_it_is_spoken(room, third):
    names = names_table(("switch.a", "Heater", room), ("switch.b", "Heater", "Study"), ("switch.c", third, None))
    said = {e: question(names, {"entity_id": e}) for e in names}
    assert CT._area_words(room, "en", names, CT.AR_LATIN_WORDS) != room                # the case is what it says
    assert "(id switch a)" in said["switch.a"] and "in Study" in said["switch.b"]
    assert not any(third in q for e, q in said.items() if e != "switch.c") and len(set(said.values())) == 3
    del names["switch.c"]
    assert "(id " not in question(names, {"entity_id": "switch.a"})


def test_m7_2r03_beside_the_id_the_short_name_will_do():
    long = "Heater by the big window of the old study"
    short = CT.spoken_name(long)
    assert short != long
    names = names_table(("switch.a", long, None), ("switch.b", long, None))
    q = question(names, {"entity_id": "switch.a"})
    assert short in q and long not in q and "(id switch a)" in q
    q = question({**names, **names_table(("switch.c", short, None))}, {"entity_id": "switch.a"})
    assert long in q and "(id switch a)" in q                     # the short form is another device's name
    assert "(id " not in question(names_table(("switch.a", long, None)), {"entity_id": "switch.a"})


def test_m7_2r04_a_finished_entry_leaves_the_list_too(tmp_path):
    B = _board()

    async def main():
        s = await B.stack(tmp_path, [[("tool", "body.task", {"state": "start", "label": B.NOTE}),
                                      ("tool", "body.task", {"state": "done", "label": B.NOTE}), ("text", "Done.")]], owner=True)
        await s.app.hear("keep an eye on my mail")
        assert [t["label"] for t in s.body.devices.tasks.finished] == [B.NOTE]
        s.app.policy.lock()
        await asyncio.sleep(0.2)
        assert not s.body.devices.tasks.finished
        await s.close()
    B.run(main())


def test_m7_2r04_an_owners_entry_beside_a_running_background_task(tmp_path):
    B = _board()

    async def main():
        s = await B.stack(tmp_path, B._scripts(wait=3.0), owner=True)
        await s.app.hear("read my newest mail in the background")
        await B._until(lambda: s.app._bg is not None and not s.app._bg.done())
        s.body.devices.tasks.update("start", B.NOTE)
        entry = [t for t in s.body.devices.tasks.open() if t["label"] == B.NOTE][0]
        entry["unlock"] = s.app.policy.unlock_epoch
        s.app.policy.lock()
        s.app.role_wall_check()
        assert not s.app._bg.done()                               # still ending: the owner's entry does not wait for it
        assert B.NOTE not in [t["label"] for t in s.body.devices.tasks.open() + s.body.devices.tasks.finished]
        await s.close()
    B.run(main())


@pytest.mark.parametrize("area", ["", "  "])
def test_m7_2r05_an_empty_room_is_no_room(area):
    for tool in ("HassMediaPause", "HassTurnOff", "HassTurnOn"):
        for lang in ("en", "ar"):
            for by in ("phone", "crown_or_phone"):
                q = question(ROWS, {"area": area}, tool, lang, by)
                assert "  " not in q and "in through" not in q and " in ;" not in q, q
                if lang == "en":
                    assert "every house device" in q or "every device" in q, q
