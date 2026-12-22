"""Round 7, the house step, brain side, fix round 2 (design/rev-c/round7/ROUND-7-SETUP.md, "The house step, brain side:
fix round 2"): one test or more for every finding of the re-check of CHECK-HOUSE-7.md (HOUSE-R101 to HOUSE-R107). Each
fails on the code before the fix, but those of HOUSE-R105, which are for faults that no test caught (the code was right),
and those that say so."""
import asyncio
import copy
import random
import threading
import time

import pytest

import risha_brain.policy as P
from risha_brain import house_rule as HR, owner_files as OF
from risha_brain.app import confirm_text as CT, house_line as HL
from risha_brain.policy import ConfirmRequest
from test_round6_house import HA
from test_round7_house_fix1 import LIMIT_S, audit, load
from test_round7_house_snapshot import FakeHouse, wait_for
from test_round7_house_step import (NOW, PHONE, PLAIN, ROWS, decide, dev, devices, folder, policy, with_app, write)

assert folder                                                        # a fixture, used by name
C = {"class": "comfort"}
ARABIC = "\u0645\u0635\u0628\u0627\u062d \u063a\u0631\u0641\u0629 \u0627\u0644\u062c\u0644\u0648\u0633 \u0627\u0644\u0643\u0628\u064a\u0631\u0629"


def room(n, rooms=1, name="Lamp number {}"):
    return {"house": {f"light.lamp_{i}": {**C, "name": name.format(i), "area": f"Room {i % rooms}"} for i in range(n)}}


def by(d):
    return {"allow": "allow", "deny": "deny"}.get(d.behavior, d.confirm_by)


# ------------------------------------------------------------------ HOUSE-R101: a stop never waits

BIGGEST = {"1000 in one room": (room(OF.MAX_HOUSE_ROWS), "Room 0"), "1000 in 12 rooms": (room(OF.MAX_HOUSE_ROWS, 12), "Room 1"),
           "500 in 6 rooms": (room(500, 6), "Room 1"), "300 in one room": (room(300), "Room 0"),
           "1000 long arabic names": (room(OF.MAX_HOUSE_ROWS, 1, ARABIC + " {} " + "\u0636\u0648\u0621 " * 20), "Room 0"),
           "1000 of one name": (room(OF.MAX_HOUSE_ROWS, 1, "Big living room ceiling lamp of the house"), "Room 0")}


@pytest.mark.parametrize("what", BIGGEST)
def test_r101_a_stop_in_the_middle_of_a_large_house_s_question_and_reload(what, folder, tmp_path):
    table, area = BIGGEST[what]

    async def longest(work, app):
        """(the longest hold of the loop while this ran with a stop sent in its middle, what it returned): the best of
        a few runs, because a busy test machine is not the brain's fault."""
        best = 9.0
        for _ in range(8):
            gap, on = [0.0], [True]

            async def beat():
                last = time.perf_counter()
                while on[0]:
                    await asyncio.sleep(0.001)
                    now = time.perf_counter()
                    gap[0], last = max(gap[0], now - last), now
            b = asyncio.create_task(beat())
            await asyncio.sleep(0.01)
            t = asyncio.create_task(work())
            await asyncio.create_task(app.hear("stop"))
            out = await t
            on[0] = False
            await b
            best = min(best, gap[0])
            if best < LIMIT_S:
                break
        return best, out

    async def body(app, pol):
        app.policy_dir = folder
        write(folder, table)
        held, out = await longest(app.reload_owner_files, app)
        assert out["table"] == "loaded" and held < LIMIT_S, held
        for lang in ("en", "ar"):
            app._speech_lang = lang
            for args in ({"area": area}, {"area": area, "domain": "light"}, {"name": table["house"]["light.lamp_1"]["name"]}):
                held, d = await longest(lambda: pol.authorize(HA + "HassTurnOff", dict(args)), app)
                assert d.behavior == "deny" and held < LIMIT_S, (lang, args, held)
        assert [e for e in app.events if e["kind"] == "confirm_asked"]
        write(folder, "{")
        held, out = await longest(app.reload_owner_files, app)
        assert out["table"] == "refused" and held < LIMIT_S, held
    with_app(tmp_path, body)


def test_r101_the_files_are_read_beside_the_loop_at_the_start_and_at_a_reload(folder, tmp_path, monkeypatch):
    seen, real = [], P.Policy.prepare_policy_folder

    def watched(self, *a, **kw):
        seen.append(threading.get_ident())
        return real(self, *a, **kw)
    monkeypatch.setattr(P.Policy, "prepare_policy_folder", watched)
    monkeypatch.setenv("RISHA_POLICY_DIR", str(folder))
    write(folder, room(3))

    async def body(app, pol):
        assert len(pol.house_table) == 3 and len(seen) == 1                        # the start
        write(folder, room(4))
        t = asyncio.create_task(app.reload_owner_files())
        assert len(pol.house_table) == 3                                           # in force until the new one is ready
        await t
        assert len(pol.house_table) == 4 and len(seen) == 2
        assert threading.get_ident() not in seen
    with_app(tmp_path, body)


def test_r101_nothing_prepared_beside_another_table_is_put_in_force(folder):
    p, _ = load(folder, room(3))
    ready = p.prepare_policy_folder(folder)
    p.set_house_snapshot(OF.Snapshot(NOW, [dev("light.lamp_0", "Lamp number 0")]))      # the fetcher's, in between
    epoch, table = p.files_epoch, p.house_table
    assert p.apply_policy_folder(ready) is None
    assert p.house_table is table and p.files_epoch == epoch and p.house_snapshot is not None
    assert p.apply_policy_folder(p.prepare_policy_folder(folder, keep_snapshot=True))["table"] == "loaded"
    assert p.house_snapshot is not None and p._known("class") is not None


AWNING = {**C, "device_class": "awning", "name": "Pergola", "area": "Patio"}


def answers(p):
    return {e: (p.entity_class(e), p._feeds_camera(e), p._row_not_borne_out(e), p._row_words_ok(e)) for e in p.house_table}


def test_r101_what_was_worked_out_is_what_would_be_worked_out_now(folder):
    rows = {**ROWS, "cover.awning": AWNING, "switch.porch_cam": {**C, "name": "Porch"},
            "scene.a": {**C, "devices": ["light.lamp", "light.desk"]}, "light.pair": {**C, "name": "Pair"}}
    snap = devices() + [dev("cover.awning", "Pergola", device_class="awning"), dev("light.pair", "Pair", members=["lock.front_door"])]
    p, out = load(folder, {"house": rows})
    assert out["table"] == "loaded"
    for snapshot in (None, OF.Snapshot(NOW, snap), OF.Snapshot(NOW, devices())):
        p.set_house_snapshot(snapshot, p.prepare_house_snapshot(snapshot, lambda: None) if snapshot else None)
        for age in (0, OF.SNAPSHOT_MAX_AGE_S + 1):
            p.clock.t = NOW + age
            ready = answers(p)
            assert (p._known("class") is not None) == (snapshot is not None)
            line = HL.build_house_line(p, known=HL.HouseLine().known(p))
            facts, p._facts = p._facts, None
            assert ready == answers(p) and line == HL.build_house_line(p)
            p._facts = facts
            assert ready["cover.awning"][0] == ("comfort" if snapshot and snapshot.device("cover.awning") and not age
                                                else "security")
            assert ready["light.pair"][0] == ("security" if snapshot and snapshot.device("light.pair") and not age else "comfort")
    p.clock.t = NOW


def test_r101_a_table_changed_in_place_is_read_anew(folder):
    p, _ = load(folder, {"house": ROWS})
    table = p.house_table
    assert table.names is not None and p.entity_class("light.lamp") == "comfort" and p._known("class") is not None
    table["light.lamp"]["class"] = "security"
    assert table.names is None and table.spoken is None and p.entity_class("light.lamp") == "security"
    p, _ = load(folder, {"house": ROWS})
    p.house_table["light.new"] = {**C, "name": "Lantern"}
    assert HR.row_names("lantern", p.house_table) == ["light.lamp", "light.new"]
    p, _ = load(folder, {"house": ROWS})
    p.house_table = {"light.lamp": {"class": "security"}}
    assert p.entity_class("light.lamp") == "security" and p.entity_class("light.desk") == "unclassed"
    p, _ = load(folder, {"house": {**ROWS, "cover.awning": AWNING}})
    snapshot = OF.Snapshot(NOW, [dev("cover.awning", "Pergola", device_class="awning")])
    p.set_house_snapshot(snapshot, p.prepare_house_snapshot(snapshot))
    assert p.entity_class("cover.awning") == "comfort"
    p.house_snapshot = OF.Snapshot(NOW, [dev("cover.awning", "Pergola", device_class="garage")])
    assert p.entity_class("cover.awning") == "security"
    p, _ = load(folder, {"house": ROWS})
    assert type(copy.deepcopy(p.house_table)) is dict and copy.deepcopy(p.house_table) == ROWS


def test_r101_a_question_reads_the_prepared_table_as_it_reads_the_rows():
    """The same answers and the same words from the index as from a walk over the rows."""
    r = random.Random(5)
    words = ["Lamp", "lamp", "Big", "Living", "room", "2", "\u0662", "of", "the", "Superlonglampnameinoneword", "Hall", ARABIC, "siren"]
    areas = ["Kitchen", "Living room of the big hall", "Living room of the big house", ARABIC, " hall", "", None]
    asked = 0
    for _ in range(40):
        rows = {}
        for i in range(r.randint(2, 14)):
            d = r.choice(["light", "light", "switch", "lock", "siren", "scene", "camera"])
            rows[f"{d}.{r.choice(['lamp', 'hall', 'big_lamp'])}_{i % 4}"] = {
                "class": "security" if d in ("lock", "siren", "camera") else "comfort",
                **({"name": " ".join(r.choice(words) for _ in range(r.randint(1, 5)))} if r.random() < 0.8 else {}),
                **({"area": r.choice(areas)} if r.random() < 0.7 else {})}
        table = P.Policy._indexed(rows)
        for e in rows:
            name, area = rows[e].get("name") or e, rows[e].get("area")
            for x in (name, str(area), "", "none", "nobody"):
                assert HR.row_names(x, table) == HR.row_names(x, rows) and HR.is_area(x, table) == HR.is_area(x, rows)
                for doms in ([], ["light"], ["light", "lock"]):
                    assert HR.area_reach([x, "kitchen"], doms, table) == HR.area_reach([x, "kitchen"], doms, rows)
                    assert HR.area_reach([x], doms, table) == HR.area_reach([x], doms, rows)
            for tool, args in (("HassTurnOff", {"name": name}), ("turn_on", {"entity_id": e}), ("HassTurnOff", {"area": area or "x"}),
                               ("camera_snapshot", {"entity_id": e}), ("scene_turn_on", {"entity_id": e})):
                req = ConfirmRequest(HA + tool, args, "", "owner", "phone")
                for lang in ("en", "ar"):
                    q = CT.confirm_question_text(req, lang, names=rows)
                    assert CT.confirm_question_text(req, lang, names=table) == q
                    assert CT.confirm_phone_text(req, q, lang, 30, names=table) == CT.confirm_phone_text(req, q, lang, 30, names=rows)
                    asked += 1
    assert asked > 1000


@pytest.mark.parametrize("prepared", [False, True])
def test_r101_the_phone_names_a_fixed_number_of_devices(prepared):
    rows = {f"light.l{i}": {**C, "name": f"Big living room ceiling lamp {i}", "area": "Hall"} for i in range(40)}
    rows["lock.z"] = {"class": "security", "name": "Big living room front door lock", "area": "Hall"}
    table = P.Policy._indexed(rows) if prepared else rows
    for lang, more in (("en", "More devices, not named here: 29"), ("ar", CT.t("phone_devices_more", "ar", n=29))):
        text = CT.confirm_phone_text(ConfirmRequest(HA + "HassTurnOff", {"area": "Hall"}, "", "owner", "phone"), "q", lang, 30, names=table)
        named = [x for x in text.splitlines() if "light.l" in x or "lock.z" in x]
        assert len(named) == CT.PHONE_DEVICES == 12 and more in text.splitlines()
        assert "lock.z" in named[0]                                  # what is no comfort device is named first
        few = {e: r for e, r in list(rows.items())[:12]}
        text = CT.confirm_phone_text(ConfirmRequest(HA + "HassTurnOff", {"area": "Hall"}, "", "owner", "phone"), "q", lang, 30, names=few)
        assert len([x for x in text.splitlines() if "light.l" in x]) == 12
        assert CT.t("phone_devices_more", lang, n="")[:-1] not in text


def test_r101_a_new_list_is_worked_out_in_the_fetch_and_again_when_the_table_changed(folder, tmp_path, monkeypatch):
    monkeypatch.setenv("RISHA_POLICY_DIR", str(folder))
    write(folder, room(3))

    async def go():
        from risha_brain.app.stack import make_stack
        from risha_brain.voice.base import ConsoleTTS
        s = await make_stack(memory_dir=tmp_path / "mem", persona_dir=tmp_path / "none", connect_model=False,
                             tts=ConsoleTTS(out=lambda x: None, simulate_time=False), state_dir=tmp_path / "state",
                             house_port=FakeHouse())
        f, tables, threads = s.app.house_fetcher, [], []
        real = s.policy.prepare_house_snapshot

        def prepare(snapshot, pause=None):
            threads.append(threading.get_ident())
            out = real(snapshot, pause)
            tables.append(s.policy.house_table)
            if len(tables) == 1:                                     # a new table while the list was worked out
                f.path.unlink()
                s.policy.apply_policy_folder(s.policy.prepare_policy_folder(folder))
            return out
        f.prepare = prepare
        f.start()
        await wait_for(lambda: s.policy.house_snapshot is not None)
        assert len(tables) == 2 and tables[0] is not tables[1] and s.policy._known("class") is not None
        assert threading.get_ident() not in threads and f._running is False
        await s.close()
    asyncio.run(go())


def test_r101_a_shop_list_longer_than_a_house_has_is_refused(folder):
    _p, out = load(folder, {"money_servers": [f"shop{i}" for i in range(OF.MAX_MONEY_SERVERS + 1)]})
    assert out["table"] == "refused"
    p, out = load(folder, {"money_servers": [f"shop{i}" for i in range(OF.MAX_MONEY_SERVERS)]})
    assert out["table"] == "loaded" and p.decide("mcp__shop7__x", {}).rule == "money_server"


# ------------------------------------------------------------------ HOUSE-R102: the spelling of the robot's own tools

RECALL = "mcp__memory__recall"


@pytest.mark.parametrize("srv,tool", [("Memory", "recall"), ("memory", "Recall"), ("mcp__memory", "recall"), ("MEMORY ", "recall"),
                                      ("memory", "mcp__memory__recall"), ("memory", "recall")])
def test_r102_a_never_for_an_own_tool_counts_however_it_is_written(folder, tmp_path, srv, tool):
    for value, want in (("never", "deny"), ("confirm", "crown_or_phone"), ("allow", "allow")):
        p, out = load(folder, {"servers": {srv: {tool: value}}})
        assert out["table"] == "loaded" and by(p.decide(RECALL, {})) == want, value
        q = policy(rows={})                                          # the in-process door
        assert q.load_owner_table(write(tmp_path, {"servers": {srv: {tool: value}}}, name="t.json")) == (True, "")
        assert by(q.decide(RECALL, {})) == want, value


def test_r102_another_spelling_never_makes_anything_looser(folder):
    for d in ({"Memory": {"forget": "allow"}}, {"memory": {"Forget": "allow"}}):
        assert by(load(folder, {"servers": d})[0].decide("mcp__memory__forget", {"text": "x"})) == "voice_ok"


def test_r102_a_confirm_for_a_known_server_counts_however_it_is_written(folder):
    timer = "mcp__timers__set_timer"
    assert by(load(folder, {})[0].decide(timer, {})) == "allow"
    for srv, tool in (("Timers", "set_timer"), ("timers", "Set Timer"), ("mcp__timers", "set_timer")):
        p, _ = load(folder, {"servers": {srv: {tool: "confirm"}}})
        assert by(p.decide(timer, {})) == "crown_or_phone"
        p.lock()
        assert by(p.decide(timer, {})) == "deny"
    p, _ = load(folder, {"servers": {"mcp__bank": {"list": "never"}}})
    assert by(p.decide("mcp__bank__list", {})) == "deny"
    # a row written another way asks for no less than no row at all
    p, _ = load(folder, {"servers": {"Lock Maker": {"Open_Door": "confirm"}}})
    assert by(p.decide("mcp__Lock_Maker__open_door", {})) == "phone" == by(policy(rows={}).decide("mcp__Lock_Maker__open_door", {}))


TWICE = [{"Big Bank": {"list": "allow"}, "big-bank": {"List": "never"}}, {"memory": {"recall": "allow", "Recall": "never"}},
         {"Memory": {"recall": "never"}, "memory": {"recall": "allow"}}, {"Mail": {"send": "never"}, "mail": {"send": "allow"}}]


@pytest.mark.parametrize("n", range(len(TWICE)))
def test_r102_one_tool_written_in_two_ways(folder, tmp_path, n):
    p, out = load(folder, {"servers": TWICE[n]})
    assert out["table"] == "refused" and "written in two ways" in out["table_why"]
    assert "bank" not in out["table_why"].lower() and "mail" not in out["table_why"].lower()        # it quotes no name
    q = policy(rows={})
    assert q.load_owner_table(write(tmp_path, {"servers": TWICE[n]}, name="t.json")) == (True, "")
    for srv, tools in TWICE[n].items():
        for tool in tools:
            name = f"mcp__{srv.replace(' ', '_')}__{tool}"
            assert by(q.decide(name, {})) == "deny", name


def test_r102_a_tool_the_robot_does_not_have(folder, tmp_path):
    for d in ({"memory": {"recal": "never"}}, {"Mind": {"skil": "confirm"}}, {"memory": {"re-call": "never"}}, {"body": {"fly": "never"}}):
        assert "names no tool" in load(folder, {"servers": d})[1]["table_why"]
        assert policy(rows={}).load_owner_table(write(tmp_path, {"servers": d}, name="t.json")) == (True, "")    # as before
    # names of another alphabet are other names, and servers the brain does not know are nobody's misspelling
    two = {"\u0628\u0646\u0643": {"list": "never"}, "\u0645\u062a\u062c\u0631": {"list": "allow"}, "Big Bank": {"any thing": "never"}}
    assert load(folder, {"servers": two})[1]["table"] == "loaded"


# ------------------------------------------------------------------ HOUSE-R103: members where they are not read

def test_r103_a_members_list_on_a_row_that_is_no_scene_or_group(folder, tmp_path):
    for e, extra in (("switch.all", {}), ("light.all", {}), ("fan.all", {}), ("media_player.all", {}),
                     ("cover.all", {"device_class": "blind"}), ("lock.all", {"class": "security"})):
        rows = {**ROWS, e: {**C, "devices": ["light.lamp"], **extra}}
        p, out = load(folder, {"house": rows})
        assert out["table"] == "refused" and "devices in device row 11" in out["table_why"], e
        q = policy(rows={})
        assert q.load_owner_table(write(tmp_path, {"house": rows}, name="t.json")) == (True, "") and e in q.house_table
    for e in ("scene.all", "group.all"):
        assert load(folder, {"house": {**ROWS, e: {**C, "devices": ["light.lamp"]}}})[1]["table"] == "loaded"
    assert load(folder, {"house": {**ROWS, "switch.all": {**C, "devices": None}}})[1]["table"] == "loaded"      # says nothing


# ------------------------------------------------------------------ HOUSE-R104: a group asks for no less than its devices

HOLDS = {"the owner's answer": ("switch.relay", {"class": "security", "feeds": "camera_or_recorder", "name": "Relay 4"}, None),
         "its name (R01)": ("switch.relay", {**C, "name": "Porch cam"}, None),
         "its row": ("lock.back", {"class": "security", "name": "Back"}, None),
         "the house's list": ("cover.awning", AWNING, {"device_class": "garage"})}


@pytest.mark.parametrize("what", HOLDS)
def test_r104_a_group_with_a_device_that_needs_the_phone(what):
    e, row, said = HOLDS[what]
    rows = {**ROWS, e: row, "switch.corner": {**C, "name": "Corner"}, "switch.all": {**C, "name": "Everything"},
            "group.corner": {**C, "name": "Corner two", "devices": ["light.lamp", e]}}
    snap = devices() + [dev(e, row["name"], **(said or {})), dev("switch.corner", "Corner", members=["light.lamp", e]),
                        dev("switch.all", "Everything", members=["switch.corner"])]
    alone = decide("turn_off", {"entity_id": e}, rows, folder=True, snap=snap)[0]
    assert alone == "phone" or what == "the house's list"
    for g in ("switch.corner", "switch.all"):
        assert decide("turn_off", {"entity_id": g}, rows, folder=True, snap=snap) == PHONE, g
    # a read is the crown's only where the member's own is
    member = decide("get_state", {"entity_id": e}, rows, folder=True, snap=snap)[0]
    for g in ("switch.corner", "switch.all", "group.corner"):
        assert decide("get_state", {"entity_id": g}, rows, folder=True, snap=snap)[0] == member, g


def test_r104_a_group_of_ordinary_devices_is_what_it_was():
    rows = {**ROWS, "switch.corner": {**C, "name": "Corner"}, "switch.heater": {"class": "security", "name": "Heater"}}
    snap = lambda m: devices() + [dev("switch.heater", "Heater"), dev("switch.corner", "Corner", members=m)]  # noqa: E731
    assert decide("turn_off", {"entity_id": "switch.corner"}, rows, folder=True, snap=snap(["light.lamp"])) == PLAIN
    assert decide("turn_off", {"entity_id": "switch.corner"}, rows, folder=True, snap=snap(["switch.heater"]))[0] == "crown"


# ------------------------------------------------------------------ HOUSE-R105: what a refused reload keeps, the other half

def test_r105_a_confirm_row_is_kept_for_a_tool_that_is_allowed_by_default(folder):
    p, _ = load(folder, {"servers": {"memory": {"recall": "confirm"}, "timers": {"set_timer": "confirm"}}})
    for _ in range(2):
        write(folder, "{")
        assert p.load_policy_folder(folder)["kept"] == 2
        assert by(p.decide(RECALL, {"query": "x"})) == "crown_or_phone" == by(p.decide("mcp__timers__set_timer", {}))


def test_r105_a_kept_confirm_row_asks_for_no_less_than_no_row(folder):
    door = "mcp__porch__open_door"
    assert by(policy(rows={}).decide(door, {})) == "phone"           # no row at all
    p, _ = load(folder, {"servers": {"porch": {"open_door": "confirm"}}})
    assert by(p.decide(door, {})) == "crown_or_phone"                # the owner's own answer, while the file is good
    write(folder, "{")
    p.load_policy_folder(folder)
    assert by(p.decide(door, {})) == "phone"


# ------------------------------------------------------------------ HOUSE-R106: the unconfirmed cover at a refused reload

def test_r106_a_cover_the_house_does_not_bear_out_stays_strict(folder):
    p, _ = load(folder, {"house": {**ROWS, "cover.awning": AWNING}})
    calls = [("close_cover", {"entity_id": "cover.awning"}), ("get_state", {"entity_id": "cover.awning"})]
    assert [by(p.decide(HA + t, a)) for t, a in calls] == ["phone"] * 2
    write(folder, "{")
    for _ in range(2):
        out = p.load_policy_folder(folder)
        assert out["table"] == "refused" and out["kept"] == 1 and [*p.house_table] == ["cover.awning"]
        assert [by(p.decide(HA + t, a)) for t, a in calls] == ["phone"] * 2
    # never kept as a comfort row, whatever the house says later
    p.set_house_snapshot(OF.Snapshot(NOW, [dev("cover.awning", "Pergola", device_class="awning")]))
    assert p.entity_class("cover.awning") == "security"
    # borne out by a fresh list before the refusal: a comfort row like any other, not kept
    p, _ = load(folder, {"house": {**ROWS, "cover.awning": AWNING}})
    p.set_house_snapshot(OF.Snapshot(NOW, devices() + [dev("cover.awning", "Pergola", device_class="awning")]))
    write(folder, "{")
    assert p.load_policy_folder(folder, keep_snapshot=True)["kept"] == 0


# ------------------------------------------------------------------ HOUSE-R107: camera words and maker marks

@pytest.mark.parametrize("name", ["Baby's monitor", "Baby room monitor", "Baby-Monitor", "babyroom_monitor", "c\u00e1mara", "Camara 2"])
def test_r107_more_plugs_that_feed_a_camera(name):
    rows = {**ROWS, "switch.x1": {**C, "name": name}}
    assert decide("turn_off", {"entity_id": "switch.x1"}, rows) == PHONE


@pytest.mark.parametrize("name", ["Hikvision plug", "Dahua", "Baby lamp", "Monitor", "Energy monitor", "Babylon lamp"])
def test_r107_and_those_that_do_not(name):
    rows = {**ROWS, "switch.x1": {**C, "name": name}}
    assert decide("turn_off", {"entity_id": "switch.x1"}, rows) == PLAIN


@pytest.mark.parametrize("name", ["8link", "c\u00e1mara", "\u1d04amera", "\u1d04\u1d00\u1d0d", "Camara"])
def test_r107_no_plain_name_of_a_player_s_input(name):
    assert policy()._declared_why(name)
    rows = {**ROWS, "media_player.tv": {**C, "name": "TV", "plain_sources": [name, "Zephyr"]}}
    assert decide("select_source", {"entity_id": "media_player.tv", "source": name}, rows)[0] == "phone"
    assert decide("select_source", {"entity_id": "media_player.tv", "source": "Zephyr"}, rows)[0] == "allow"


def test_r107_the_maker_marks():
    assert HR.MAKER_MARKS["hikvision"] == HR.MAKER_MARKS["dahua"] == HR.ALSO_PLUGS
    for name in ("Hikvision", "Dahua"):
        assert policy()._declared_why(name)                          # as the name of an input: refused as before
