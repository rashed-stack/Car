"""Round 7, the house step, brain side (decision 14, note N2): the fetcher of the house server's device list, against a
fake house server with the shapes a real one gave (design/rev-c/round7/HOUSE-SERVER-TRIAL.md, section 6). It must never
hold the event loop, which carries the stop and the heartbeat, whatever the house server does."""
import asyncio
import copy
import json
import os
import threading
import time

import pytest

from risha_brain import owner_files as OF
from risha_brain.app import house_snapshot as S
from test_round6_house import HA, ROBOT

LIMITS = ROBOT / "protocol" / "limits.json"


class FakeHouse(S.HousePort):
    """The raw answers of the real server, for a small house. `fault(request, n)` may stall, lie or raise."""

    def __init__(self, fault=None):
        self.asked, self.fault, self.threads = [], fault, set()
        self.states = [
            {"entity_id": "light.lamp", "state": "on", "attributes": {"friendly_name": "Lantern"}},
            {"entity_id": "lock.front_door", "state": "locked", "attributes": {"friendly_name": "Front door"}},
            {"entity_id": "media_player.tv", "state": "off", "attributes": {"friendly_name": "TV", "device_class": "tv"}},
            {"entity_id": "sensor.battery", "state": "80", "attributes": {}},
            {"entity_id": "scene.movie", "state": "unknown", "attributes": {"friendly_name": "Movie", "entity_id": ["light.lamp"]}}]
        self.registry = [
            {"entity_id": "light.lamp", "name": None, "original_name": "Entrance light", "area_id": None, "device_id": "d1",
             "hidden_by": None, "disabled_by": None, "platform": "demo"},
            {"entity_id": "media_player.tv", "name": "TV", "original_name": None, "area_id": "lounge", "device_id": None,
             "hidden_by": None, "disabled_by": None, "platform": "cast"},
            {"entity_id": "sensor.battery", "name": None, "original_name": None, "area_id": None, "device_id": "d1",
             "hidden_by": None, "disabled_by": None, "platform": "demo"}]
        self.aliases = {"light.lamp": ["Night light", None, "Hall light"]}
        self.exposed = {"light.lamp": {"conversation": True}, "lock.front_door": {"conversation": True},
                        "media_player.tv": {"conversation": True}, "sensor.battery": {"conversation": False}}

    def ask(self, request, **fields):
        assert request in self.REQUESTS
        self.asked.append(request)
        self.threads.add(threading.get_ident())
        if self.fault:
            out = self.fault(request, len(self.asked))
            if out is not None:
                return out
        return copy.deepcopy({
            "get_states": self.states, "config/entity_registry/list": self.registry,
            "config/entity_registry/get": {"aliases": self.aliases.get(fields.get("entity_id"), [])},
            "config/device_registry/list": [{"id": "d1", "area_id": "hall", "name": "Lamp", "name_by_user": None}],
            "config/area_registry/list": [{"area_id": "hall", "name": "Hallway", "aliases": ["Entrance"], "floor_id": None},
                                          {"area_id": "lounge", "name": "Lounge", "aliases": [], "floor_id": None}],
            "homeassistant/expose_entity/list": {"exposed_entities": self.exposed}}[request])


def test_the_real_shapes_become_one_list():
    snap = S.build_snapshot(FakeHouse(), 1000.0)
    by = {d["entity_id"]: d for d in snap.devices}
    assert by["light.lamp"] == {
        "entity_id": "light.lamp", "name": "Lantern", "registry_name": "Entrance light",
        "aliases": ["Hall light", "Night light"], "area": "Hallway", "area_id": "hall", "area_aliases": ["Entrance"],
        "domain": "light", "device_class": None, "platform": "demo", "exposed": True, "members": None}
    assert by["scene.movie"]["members"] == ["light.lamp"]             # fix round 1 (H7-09)
    assert by["media_player.tv"]["platform"] == "cast" and by["media_player.tv"]["area"] == "Lounge"
    assert by["media_player.tv"]["device_class"] == "tv"
    assert "sensor.battery" not in by                     # hidden from the assistant, and nothing the brain could switch
    assert by["scene.movie"]["exposed"] is False
    for name in ("lantern", "LANTERN", "Entrance light", "night light", "light.lamp"):
        assert snap.answering(name)[0] == {"light.lamp"}, name
    assert snap.in_area("entrance", ["light"]) == {"light.lamp"}
    assert OF.Snapshot.from_json(json.loads(json.dumps(snap.as_json()))).devices == snap.devices


def test_with_no_administrator_every_device_counts_as_shown():
    def fault(request, n):
        if request == "homeassistant/expose_entity/list":
            raise PermissionError("unauthorized")
    assert all(d["exposed"] for d in S.build_snapshot(FakeHouse(fault), 1.0).devices)


LIES = {
    "states a text": ("get_states", "x"), "no states": ("get_states", []), "states of texts": ("get_states", ["light.lamp"]),
    "a state with no id": ("get_states", [{"attributes": {}}]), "a state with no fields": ("get_states", [{"entity_id": "light.a"}]),
    "the same device twice": ("get_states", [{"entity_id": "light.a", "attributes": {}}] * 2),
    "far too many": ("get_states", [{"entity_id": f"light.a{i}", "attributes": {}} for i in range(OF.MAX_DEVICES + 1)]),
    "far too many rows": ("config/device_registry/list", [{"id": i} for i in range(S.MAX_ROWS + 1)]),
    "a huge name": ("get_states", [{"entity_id": "light.a", "attributes": {"friendly_name": "x" * 1000}}]),
    "registry a dict": ("config/entity_registry/list", {"a": 1}), "aliases missing": ("config/entity_registry/get", {"x": 1}),
    "areas a text": ("config/area_registry/list", "x")}


async def wait_for(what, seconds=3.0):
    end = time.monotonic() + seconds
    while not what():
        assert time.monotonic() < end, "did not happen in time"
        await asyncio.sleep(0.005)


def run(body, port, tmp_path, **kw):
    async def go():
        got, events = [], []
        f = S.HouseFetcher(port, tmp_path / "snapshot" / "house_devices.json", clock=lambda: 5000.0,
                           on_snapshot=got.append, on_event=lambda kind, **k: events.append((kind, k)), **kw)
        try:
            await body(f, got, events)
        finally:
            f.close()
    asyncio.run(go())


@pytest.mark.parametrize("lie", LIES)
def test_a_lying_server_leaves_the_last_good_list(lie, tmp_path):
    request, answer = LIES[lie]
    port = FakeHouse()

    async def body(f, got, events):
        f.start()
        await wait_for(lambda: events)
        good = f.path.read_text()
        port.fault = lambda r, n: answer if r == request else None
        f.request("reload")
        await wait_for(lambda: len(events) == 2)
        assert len(got) == 1 and events[1][0] == "house_devices_not_fetched" and events[1][1]["why"]
        assert f.path.read_text() == good and os.listdir(f.path.parent) == ["house_devices.json"]
    run(body, port, tmp_path)


def test_it_is_stored_whole_with_its_time_and_read_back(tmp_path):
    async def body(f, got, events):
        f.start()
        await wait_for(lambda: got)
        assert events == [("house_devices_fetched", {"why": None, "devices": 4})]
        assert f.path.stat().st_mode & 0o777 == 0o600 and f.path.parent.stat().st_mode & 0o077 == 0
        snap = OF.Snapshot.from_json(OF.read_json(f.path, writer="brain"))
        assert snap.taken_at == 5000.0 and snap.devices == got[0].devices
        assert threading.get_ident() not in f.port.threads            # the port is never asked on the event loop
    run(body, FakeHouse(), tmp_path)


def test_it_asks_again_on_the_timer_and_at_a_reload_and_never_two_at_once(tmp_path):
    port = FakeHouse(lambda r, n: time.sleep(0.02) if r == "get_states" else None)

    async def body(f, got, events):
        f.start()
        for _ in range(5):
            f.request("reload")
        assert sum(t.is_alive() for t in f._threads) == 1
        await wait_for(lambda: len(got) >= 2)                         # the first, and one more for the five reloads
        await asyncio.sleep(0.1)
        assert port.asked.count("get_states") == 2
    run(body, port, tmp_path)

    async def timer(f, got, events):
        f.start()
        await wait_for(lambda: len(got) >= 3)                         # nobody asks but the timer
    run(timer, port, tmp_path, period_s=0.05)
    f = S.HouseFetcher(port, tmp_path / "x", clock=time.time, on_snapshot=print, on_event=print, period_s=9e9)
    assert f.period_s == 900.0


def test_a_server_that_dies_half_way_says_nothing_of_its_error(tmp_path):
    def dies(request, n):
        if n == 6:
            raise ConnectionError("https://house/?access_token=SECRET-TOKEN")

    async def body(f, got, events):
        f.start()
        await wait_for(lambda: events)
        assert not got and not f.path.exists()
        assert events[0][0] == "house_devices_not_fetched" and "ConnectionError" in events[0][1]["why"]
        assert "SECRET" not in json.dumps(events)
    run(body, FakeHouse(dies), tmp_path)


def test_a_late_answer_is_thrown_away_and_stuck_fetches_are_not_piled_up(tmp_path):
    hold = threading.Event()
    port = FakeHouse(lambda r, n: hold.wait(20) and None)

    async def body(f, got, events):
        f.start()
        await wait_for(lambda: len(events) >= 4)
        assert {k for k, _ in events} == {"house_devices_not_fetched"}
        assert [e["why"] for _, e in events[:2]] == ["no answer in time"] * 2
        assert "hangs" in events[2][1]["why"] and "hangs" in events[3][1]["why"]
        assert len(f._threads) == S.MAX_STUCK
        if f._timer:
            f._timer.cancel()
        said = len(events)
        hold.set()
        for t in f._threads:
            t.join(5)
        await asyncio.sleep(0.05)
        assert not got and not f.path.exists() and len(events) == said
    try:
        run(body, port, tmp_path, period_s=0.08, deadline_s=0.05)
    finally:
        hold.set()


def test_the_real_port_needs_the_robot(tmp_path):
    async def body(f, got, events):
        f.start()
        await wait_for(lambda: events)
        assert events == [("house_devices_not_fetched", {"why": "needs the robot", "devices": None})]
    run(body, S.RobotHousePort(), tmp_path)


# ------------------------------------------------------------------ in the brain

@pytest.mark.parametrize("server", ["whole", "stalls", "lies", "dies"])
def test_a_stop_and_the_heartbeat_are_never_delayed_by_the_house_server(server, tmp_path):
    """The brain with a body: while the house server stalls, lies or dies, a stop is answered and the event loop, which
    renews the drive lease and sends the heartbeat, is never held for longer than the gap the spec allows between two
    heartbeats. A held loop is held every time; a busy test machine is not: the best of three tries counts."""
    allowed = json.loads(LIMITS.read_text())["link"]["heartbeat_gap_max_ms"] / 1000.0
    worst = []
    for i in range(3):
        (tmp_path / str(i)).mkdir()
        worst.append(_one_try(server, tmp_path / str(i)))
        if worst[-1] < allowed:
            return
    raise AssertionError(f"the event loop was held for {worst} s")


def _one_try(server, tmp_path):
    hold = threading.Event()

    def fault(request, n):
        if server == "stalls":
            hold.wait(20)
        elif server == "lies":
            return LIES["states a text"][1]
        elif server == "dies" and n >= 4:
            raise ConnectionResetError("gone")

    async def go():
        from risha_brain.app.stack import make_stack
        from risha_brain.voice.base import ConsoleTTS
        port = FakeHouse(fault)
        state = tmp_path / "state"
        state.mkdir()
        s = await make_stack(memory_dir=tmp_path / "mem", persona_dir=tmp_path / "none", connect_model=False,
                             tts=ConsoleTTS(out=lambda x: None, simulate_time=False), state_dir=state, house_port=port)
        app, pol = s.app, s.policy
        app.house_fetcher.path = state / "snapshot" / "house_devices.json"
        app.house_fetcher.start()
        try:
            pol.unlock_owner("local_page")
            task = asyncio.create_task(pol.authorize("mcp__mail__send_email", {"to": "a@b", "body": "x"}))
            gaps, last, end = [], time.monotonic(), time.monotonic() + 0.5
            while time.monotonic() < end:
                app.house_fetcher.request("reload")
                await asyncio.sleep(0.002)
                now = time.monotonic()
                gaps.append(now - last)
                last = now
            assert port.asked and not task.done()
            t = time.monotonic()
            await app.local_stop()
            assert (await task).behavior == "deny"
            took = time.monotonic() - t
            assert took < 1.0, took
            assert (pol.house_snapshot is not None) == (server == "whole")
        finally:
            hold.set()
            await s.close()
        assert app.house_fetcher._loop is None
        return max(gaps)
    return asyncio.run(go())


def test_a_fetched_list_is_in_force_at_once(tmp_path):
    async def go():
        from test_round7_house_step import policy
        p = policy(rows={"light.lamp": {"class": "comfort", "name": "Lantern"}})
        p.from_policy_folder = True
        call = (HA + "HassTurnOn", {"name": "Lantern"})
        assert p.decide(*call).confirm_by == "phone"
        port = FakeHouse()
        f = S.HouseFetcher(port, tmp_path / "s" / "d.json", clock=p.clock, on_snapshot=p.set_house_snapshot,
                           on_event=p.audit.record)
        f.start()
        await wait_for(lambda: p.house_snapshot is not None)
        assert p.decide(*call).behavior == "allow"
        epoch = p.files_epoch
        f.request("reload")
        await wait_for(lambda: len([e for e in p.audit.entries if e["kind"] == "house_devices_fetched"]) == 2)
        assert p.files_epoch == epoch                                 # the same house: an open question still holds
        port.aliases["lock.front_door"], port.registry = ["Lantern"], port.registry + [
            {"entity_id": "lock.front_door", "name": None, "original_name": None, "area_id": None, "device_id": None}]
        f.request("reload")
        await wait_for(lambda: p.files_epoch == epoch + 1)
        assert p.decide(*call).confirm_by == "phone"
        f.close()
    asyncio.run(go())
