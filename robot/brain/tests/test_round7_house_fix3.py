"""Round 7, the house step, brain side, fix round 3 (design/rev-c/round7/ROUND-7-SETUP.md, "The house step, brain side:
fix round 3"): the tests of HOUSE-R201 to HOUSE-R205 of CHECK-HOUSE-7.md. Each finding has tests that fail on the code
before the fix; HOUSE-R203 corrects the record, its test holds what the code already did."""
import asyncio
import json
import time

import pytest

from risha_brain import house_reach as REACH, house_rule as HR, owner_files as OF
from risha_brain.app import confirm_text as CT
from risha_brain.policy import ConfirmRequest
from test_round6_house import HA
from test_round7_house_fix1 import LIMIT_S, load
from test_round7_house_step import NOW, PHONE, PLAIN, ROWS, decide, dev, folder, policy, with_app, write

assert folder                                                        # a fixture, used by name
C, S = {"class": "comfort"}, {"class": "security"}
GENERAL = {"en": "this may unlock, disarm or open, and can't be undone",
           "ar": "\u0648\u0642\u062f \u064a\u0641\u062a\u062d \u0630\u0644\u0643 \u0642\u0641\u0644\u064b\u0627 \u0623\u0648 \u0628\u0627\u0628\u064b\u0627 \u0623\u0648 \u064a\u0648\u0642\u0641 \u0625\u0646\u0630\u0627\u0631\u064b\u0627 \u0628\u0644\u0627 \u0631\u062c\u0639\u0629"}
LONG = "Big old ceiling lamp over the long table of the living room by the garden "


def ask(rows, tool, args, snap=None, asked="phone"):
    """(the request, {language: (question, phone text)}) of an owner's call."""
    p = policy(rows=rows)
    p.from_policy_folder = "the policy folder"
    if snap is not None:
        p.set_house_snapshot(OF.Snapshot(NOW, snap))
    d = p.decide(HA + tool, args)
    assert (d.behavior, d.confirm_by) == ("ask", asked), d
    q = p.confirm_request(HA + tool, args, d)
    out = {}
    for lang in ("en", "ar"):
        said = CT.confirm_question_text(q, lang, names=p.house_table)
        assert len(said.split()) <= CT.WARNING_WORDS, said
        out[lang] = said, CT.confirm_phone_text(q, said, lang, 30, names=p.house_table).split("\n")
    return q, out


def lamps(n, name="Lamp {}", area="Hall"):
    return {f"light.lamp_{i:04}": {**C, "name": name.format(i), "area": area} for i in range(n)}


LOCK = {"lock.front_door": {**S, "name": "Front door", "area": "Hall"}}
AR_LOCK = "\u0648\u0647\u0630\u0627 \u064a\u0641\u062a\u062d \u0642\u0641\u0644 \u00abFront door\u00bb \u0628\u0644\u0627 \u0631\u062c\u0639\u0629"


def names_the_lock(out, verb="unlocks"):
    en, ar = out["en"], out["ar"]
    assert f"this {verb} the Front door, and can't be undone. " in en[0] and GENERAL["en"] not in en[0], en[0]
    assert en[1][1] == f"This {verb} Front door (lock.front_door)", en[1][:3]
    assert "\u0642\u0641\u0644 \u00abFront door\u00bb" in ar[0] and GENERAL["ar"] not in ar[0], ar[0]
    assert "(lock.front_door)" in ar[1][1]
    if verb == "unlocks":
        assert AR_LOCK in ar[0]


# ------------------------------------------------------------------ HOUSE-R201: the owner is told what the yes covers

def house_list(*more, n=3):
    return [dev(f"light.lamp_{i:04}", f"Lamp {i}", "Hall") for i in range(n)] + list(more)


def test_r201_the_four_cases_of_the_check():
    off = ("HassTurnOff", {"area": "Hall"})
    # 1: the house's list has the lock in the room
    names_the_lock(ask({**lamps(3), **LOCK}, *off, snap=house_list(dev("lock.front_door", "Front door", "Hall")))[1])
    # 2: the list has no lock there: not one character of the question changes
    q, out = ask(lamps(3), *off, snap=house_list())
    assert not q.strict and out["en"][0] == ("I'll turn off every device in Hall; " + GENERAL["en"]
                                             + ". Allow it on your phone, or say no.")
    assert GENERAL["ar"] in out["ar"][0] and not any(x.startswith("This ") for x in out["en"][1])
    # 3: no list: the owner's own table still tells; and with neither, the general warning
    names_the_lock(ask({**lamps(3), **LOCK}, *off)[1])
    assert GENERAL["en"] in ask(lamps(3), *off)[1]["en"][0]
    # 4: more strict devices than the phone names, among lamps
    many = {f"lock.k{i}": {**S, "name": f"Locker {i}", "area": "Hall"} for i in range(15)}
    q, out = ask({**lamps(10, LONG + "{}"), **many}, *off)
    assert "this unlocks 15 locks, and can't be undone" in out["en"][0]
    lines = out["en"][1]
    assert [x.startswith("This unlocks Locker ") for x in lines[1:13]] == [True] * CT.PHONE_DEVICES
    assert lines[13] == "And 3 more locks, not named here"
    assert "More devices, not named here: 10" in lines[14:] and not any(x.startswith("Device") for x in lines)
    assert "\u0623\u0642\u0641\u0627\u0644" in out["ar"][1][13] and out["ar"][1][13].endswith(": 3")


@pytest.mark.parametrize("names", ["Lamp {}", LONG + "{}"], ids=["short", "long"])
@pytest.mark.parametrize("n", [9, 50, 100])
@pytest.mark.parametrize("at", ["first", "middle", "last"])
def test_r201_the_lock_is_told_wherever_it_stands_in_the_list(at, n, names):
    rows = {**lamps(n - 1, names), **LOCK}
    ids = [e for e in rows if e.startswith("light.")]
    ids.insert({"first": 0, "middle": n // 2, "last": n - 1}[at], "lock.front_door")
    q, out = ask(rows, "turn_off", {"entity_id": ids})
    assert [d.entity for d in q.strict] == ["lock.front_door"]
    for lang in ("en", "ar"):
        assert "(lock.front_door)" in out[lang][1][1]
    # here the sentence itself starts with the lock and its verb
    assert "unlock" in out["en"][0] and "Front door" in out["en"][0]


@pytest.mark.parametrize("name", ["Lamp {}", LONG + "{}"], ids=["short", "long"])
@pytest.mark.parametrize("n", [9, 50, 999])
@pytest.mark.parametrize("last", [False, True], ids=["first", "last"])
def test_r201_the_lock_is_told_in_a_room_of_any_size(last, n, name):
    rows = {**lamps(n, name), **LOCK} if last else {**LOCK, **lamps(n, name)}
    names_the_lock(ask(rows, "HassTurnOff", {"area": "Hall"})[1])


WIDE = {"area": ("HassTurnOff", {"area": "Hall"}, "unlocks"),
        "area id": ("turn_off", {"area_id": "hall"}, "may unlock"),
        "floor": ("turn_off", {"floor_id": "ground"}, "may unlock"),
        "label": ("turn_off", {"label_id": "night"}, "may unlock"),
        "everything": ("turn_off", {"entity_id": "all"}, "unlocks"),
        "nothing named": ("turn_off", {}, "may unlock"),
        "toggle": ("toggle", {"area": "Hall"}, "may unlock"),
        "scene": ("scene_turn_on", {"entity_id": "scene.night"}, "may unlock"),
        "group": ("turn_off", {"entity_id": "group.down"}, "unlocks")}


@pytest.mark.parametrize("what", WIDE)
def test_r201_every_kind_of_wide_call(what):
    tool, args, verb = WIDE[what]
    more = {"scene": {"scene.night": {**S, "name": "Night", "area": "Else", "devices": ["light.lamp_0001", "lock.front_door"]}},
            "group": {"group.down": {**S, "name": "Down", "area": "Else", "devices": ["light.lamp_0001", "lock.front_door"]}}}
    names_the_lock(ask({**lamps(3), **LOCK, **more.get(what, {})}, tool, args)[1], verb)


def test_r201_a_lock_that_only_the_house_s_list_knows():
    snap = house_list(dev("lock.front_door", "Front door", "Hall"))
    names_the_lock(ask(lamps(3), "HassTurnOff", {"area": "Hall"}, snap=snap)[1])
    snap = house_list(dev("lock.front_door", "Front door", "Hall"), dev("group.down", "Down", members=["lock.front_door"]))
    rows = {**lamps(3), "group.down": {**S, "name": "Down"}}
    names_the_lock(ask(rows, "turn_off", {"entity_id": "group.down"}, snap=snap)[1])


def test_r201_a_plug_that_feeds_a_camera():
    for row in ({**C, "name": "Porch cam"}, {**S, "name": "Relay 4", "feeds": "camera_or_recorder"}):
        q, out = ask({**lamps(3), "switch.relay": {**row, "area": "Hall"}}, "HassTurnOff", {"area": "Hall"})
        assert [(d.entity, d.effect, d.noun) for d in q.strict] == [("switch.relay", "off", "camera")]
        assert f"this turns off the {row['name']}, and can't be undone" in out["en"][0], out["en"][0]
        assert out["en"][1][1] == f"This turns off {row['name']} (switch.relay)"


def test_r201_the_safe_direction_is_not_told_as_a_danger():
    for tool in ("lock_lock", "lock"):
        q, _ = ask({**LOCK, "lock.back": {**S, "name": "Back", "area": "Hall"}}, tool, {"entity_id": "all"})
        assert q.strict == ()
    assert policy(rows=LOCK).strict_reach(HA + "turn_off", {"entity_id": "lock.front_door"}) == ()       # one named device


def test_r201_counts_by_kind_with_their_verbs_in_both_languages():
    rows = {**lamps(2), **LOCK, "lock.back": {**S, "name": "Back", "area": "Hall"},
            "alarm_control_panel.home": {**S, "name": "Home alarm", "area": "Hall"}}
    q, out = ask(rows, "HassTurnOff", {"area": "Hall"})
    assert [d.noun for d in q.strict] == ["lock", "lock", "alarm"]
    assert "this unlocks 2 locks and disarms 1 alarm, and can't be undone" in out["en"][0]
    assert CT._count_of("lock", 2, "ar") in out["ar"][0] and CT._count_of("alarm", 1, "ar") in out["ar"][0]
    assert [*sorted(x.split("(")[1] for x in out["en"][1][1:3])[::-1], out["en"][1][3].split("(")[1]] == ["lock.front_door)", "lock.back)", "alarm_control_panel.home)"]


def test_r201_arabic_number_and_noun_agree():
    assert CT._count_of("lock", 3, "ar") == "\u062b\u0644\u0627\u062b\u0629 \u0623\u0642\u0641\u0627\u0644"
    assert CT._count_of("camera", 3, "ar") == "\u062b\u0644\u0627\u062b \u0643\u0627\u0645\u064a\u0631\u0627\u062a"
    assert CT._count_of("lock", 10, "ar").startswith("\u0639\u0634\u0631\u0629") and CT._count_of("blind", 10, "ar").startswith("\u0639\u0634\u0631 ")
    assert CT._count_of("lock", 11, "ar") == "11 \u0642\u0641\u0644\u064b\u0627"
    for noun in (*REACH.NOUNS, "other", "reach"):
        for n in (1, 2, 3, 10, 11, 1000):
            for lang in ("en", "ar"):
                assert "{" not in CT._count_of(noun, n, lang)


def test_r201_no_form_is_longer_than_its_limit():
    """Every mix of kinds, with a long room and long names: the sentence keeps its limit, or that of the general warning."""
    kinds = {"lock.a": {}, "lock.b": {}, "alarm_control_panel.a": {}, "cover.a": {"device_class": "door"}, "valve.a": {},
             "camera.a": {}, "siren.a": {}, "cover.b": {"device_class": "blind"}}
    for upto in range(1, len(kinds) + 1):
        for area in ("Hall", "The long living room by the garden"):
            rows = {e: {**S, "name": LONG + e, "area": area, **x} for e, x in [*kinds.items()][:upto]}
            for tool in ("HassTurnOff", "HassTurnOn", "HassToggle"):
                ask(rows, tool, {"area": area})


def test_r201_the_text_and_the_decision_read_one_set(monkeypatch):
    """What the reach function does not give, neither of them sees; what it adds, both see."""
    rows = {**lamps(2), **LOCK, "switch.boiler": {**S, "name": "Boiler", "area": "Else"}}
    call = HA + "turn_off", {"entity_id": ["light.lamp_0001", "switch.boiler"]}
    p = policy(rows=rows)
    assert p.house_confirm_by(*call) == "crown_or_phone" and [d.entity for d in p.strict_reach(*call)] == ["switch.boiler"]
    real = REACH.reached
    monkeypatch.setattr(REACH, "reached", lambda *a, **kw: {**real(*a, **kw), "lock.front_door": (True, False)})
    p = policy(rows=rows)
    assert p.house_confirm_by(*call) == "phone"
    assert [d.entity for d in p.strict_reach(*call)] == ["lock.front_door", "switch.boiler"]


def test_r201_the_app_s_own_question_names_the_lock(tmp_path, folder):
    write(folder, {"house": {**lamps(3), **LOCK}})

    async def body(app, pol):
        app.policy_dir = folder
        assert (await app.reload_owner_files())["table"] == "loaded"
        pol.unlock_owner("local_page")
        t = asyncio.create_task(pol.authorize(HA + "HassTurnOff", {"area": "Hall"}))
        for _ in range(200):
            await asyncio.sleep(0.005)
            asked = [e for e in app.events if e["kind"] == "confirm_asked"]
            if asked:
                break
        assert "This unlocks Front door (lock.front_door)" in json.dumps(asked[-1], ensure_ascii=False)
        await app.hear("no")
        assert (await t).behavior == "deny"
    with_app(tmp_path, body)


def test_r201_a_room_s_id_reaches_that_room_alone_when_it_is_known():
    rows = {**lamps(2), **LOCK, "lock.far": {**S, "name": "Far", "area": "Living room"}}
    for area, lock in (("hall", "lock.front_door"), ("living_room", "lock.far")):
        assert [d.entity for d in ask(rows, "turn_off", {"area_id": area})[0].strict] == [lock]
    assert len(ask(rows, "turn_off", {"area_id": "attic"})[0].strict) == 2               # unknown: any device


def test_r201_the_gravest_first_and_a_toggle_is_never_said_as_certain():
    rows = {"alarm_control_panel.a": S, "lock.b": S, "switch.cam": {**S, "feeds": "camera_or_recorder"}, "valve.c": S, "lock.d": S}
    rows = {e: {**r, "name": e.split(".")[1], "area": "Hall"} for e, r in rows.items()}
    q, _ = ask(rows, "HassTurnOn", {"area": "Hall"})
    ranks = [REACH.EFFECTS.index(d.effect) for d in q.strict]
    assert ranks == sorted(ranks) and len({*ranks}) > 1
    q, out = ask(rows, "HassToggle", {"area": "Hall"})
    assert [d.effect for d in q.strict] == ["unlock", "unlock", "disarm", "open", "off"] and not any(d.sure for d in q.strict)
    assert all(x.startswith("This may ") for x in out["en"][1][1:6])


def test_r201_what_the_text_calls_unlocking_is_never_a_crown_question(monkeypatch):
    """Even were the closed list to let one through: the question's own set decides too."""
    monkeypatch.setattr(HR, "confirm_by", lambda *a, **kw: ("crown_or_phone", "a fault"))
    p = policy(rows={**lamps(2), **LOCK, "switch.boiler": {**S, "name": "Boiler"},
                     "cover.garage": {**S, "device_class": "garage", "name": "Garage"}})
    assert p.house_confirm_by(HA + "turn_on", {"entity_id": ["light.lamp_0001", "cover.garage"]}) == "phone"
    assert p.house_confirm_by(HA + "turn_off", {"entity_id": ["light.lamp_0001", "switch.boiler"]}) == "crown_or_phone"


# ------------------------------------------------------------------ HOUSE-R202: a call that names too many devices

def test_r202_the_bound():
    assert HR.MAX_NAMED >= 64
    n = HR.MAX_NAMED
    p = policy(rows={**lamps(n + 1), **LOCK})
    ids = [f"light.lamp_{i:04}" for i in range(n + 1)]
    names = [f"Lamp {i}" for i in range(n + 1)]
    for args in ({"entity_id": ids}, {"entity_id": ",".join(ids)}, {"target": {"entity_id": ids}}, {"name": names},
                 {"entity_id": ids[:n], "area": "Hall"}, {"entities": {e: "off" for e in ids}}):
        d = p.decide(HA + "turn_off", args)
        assert (d.behavior, d.rule) == ("deny", "house_too_many"), args.keys()
        assert str(n) in d.reason and "fewer" in d.reason and "room" in d.reason
    for tool in ("lock", "get_state"):
        assert p.decide(HA + tool, {"entity_id": ids}).rule == "house_too_many"
    assert p.decide(HA + "turn_off", {"entity_id": ids[:n]}).rule != "house_too_many"
    assert p.decide(HA + "turn_off", {"area": "Hall"}).rule != "house_too_many"


@pytest.mark.parametrize("tool", ["turn_off", "lock"])
def test_r202_a_stop_never_waits_at_the_bound_nor_above_it(tool, folder, tmp_path):
    rows = {f"lock.l{i}": {**S, "name": f"{LONG}{i}", "area": "Hall"} for i in range(OF.MAX_HOUSE_ROWS)}
    write(folder, {"house": rows})

    async def body(app, pol):
        app.policy_dir = folder
        assert (await app.reload_owner_files())["table"] == "loaded"
        for args in ({"entity_id": [*rows]}, {"entity_id": [*rows], "area": "Hall"}, {"entity_id": [*rows][:HR.MAX_NAMED]},
                     {"entity_id": [*rows][:HR.MAX_NAMED - 1], "area": "Hall"}, {"area": ["Hall"] * HR.MAX_NAMED}):
            best = 9.0
            for _ in range(8):                               # (the best of a few: a busy machine is not the brain's fault)
                pol.unlock_owner("local_page")
                gap, on = [0.0], [True]

                async def beat():
                    last = time.perf_counter()
                    while on[0]:
                        await asyncio.sleep(0.001)
                        now = time.perf_counter()
                        gap[0], last = max(gap[0], now - last), now
                b = asyncio.create_task(beat())
                await asyncio.sleep(0.01)
                t = asyncio.create_task(pol.authorize(HA + tool, dict(args)))
                await asyncio.create_task(app.hear("stop"))
                assert (await t).behavior == "deny"
                on[0] = False
                await b
                best = min(best, gap[0])
                if best < LIMIT_S:
                    break
            assert best < LIMIT_S, (tool, best)
    with_app(tmp_path, body)


# ------------------------------------------------------------------ HOUSE-R203: members, in-process

@pytest.mark.parametrize("e", ["switch.all", "light.all", "fan.all", "media_player.all", "cover.all"])
def test_r203_in_process_a_members_list_is_read_on_any_row(e, folder, tmp_path):
    """(Holds what the code does since fix round 2; the record said the list was ignored.) Where the row alone is a crown
    question, a member that needs the phone makes it the phone's; a row the owner calls comfort is what it was."""
    tool = "close_cover" if e.startswith("cover") else "turn_off"

    def rows(*member, row=S):
        return {**ROWS, "lock.back": {**S, "name": "Back"}, e: {**row, "name": "Everything", **({"devices": [*member]} if member else {})}}
    assert decide(tool, {"entity_id": e}, rows())[0] == "crown"
    assert decide(tool, {"entity_id": e}, rows("light.lamp"))[0] == "crown"
    assert decide(tool, {"entity_id": e}, rows("lock.back")) == PHONE if tool == "turn_off" else ("crown", "deny")
    assert decide(tool, {"entity_id": e}, rows("lock.back", row={**C, "device_class": "blind"})) == PLAIN
    assert load(folder, {"house": rows("lock.back")})[1]["table"] == "refused"
    q = policy(rows={})
    assert q.load_owner_table(write(tmp_path, {"house": rows("lock.back")}, name="t.json"))[0] is True


# ------------------------------------------------------------------ HOUSE-R204: a tool's name written in full

FULL_NAME = [("timers", "mcp__timers__set_timer"), ("Timers", "MCP__timers__Set_Timer"), ("mail", "mcp__mail__send_email"),
             ("homeassistant", "mcp__homeassistant__HassTurnOn"), ("porch", "mcp__porch__ring")]


@pytest.mark.parametrize("server,tool", FULL_NAME)
def test_r204_a_never_written_in_full_counts_at_both_doors(server, tool, folder, tmp_path):
    servers = {"servers": {server: {tool: "never"}}, "house": {"light.lamp": ROWS["light.lamp"]}}
    call = {"MCP__timers__Set_Timer": "mcp__timers__set_timer"}.get(tool, tool)
    p, out = load(folder, servers)
    assert out["table"] == "loaded"
    q = policy(rows={})
    assert q.load_owner_table(write(tmp_path, servers, name="t.json")) == (True, "")
    for x in (p, q):
        assert x.decide(call, {"entity_id": "light.lamp"} if "Hass" in tool else {}).rule == "connector_never"


def test_r204_the_tool_of_another_server(folder, tmp_path):
    other = {"servers": {"mail": {"mcp__timers__set_timer": "never"}, "timers": {"set_timer": "allow"}}}
    _, out = load(folder, other)
    assert out["table"] == "refused" and "names a tool of another server" in out["table_why"]
    q = policy(rows={})
    assert q.load_owner_table(write(tmp_path, other, name="t.json")) == (True, "")
    assert q.decide("mcp__timers__set_timer", {}).rule == "connector_never"
    both = {"servers": {"mail": {"mcp__porch__ring": "confirm"}, "porch": {"ring": "allow"}}}
    q = policy(rows={})
    assert q.load_owner_table(write(tmp_path, both, name="t.json")) == (True, "")
    assert q.decide("mcp__porch__ring", {}).behavior == "ask"
    # the full name never makes anything looser
    for v in ("allow", "confirm"):
        q = policy(rows={})
        q.load_owner_table(write(tmp_path, {"servers": {"mail": {"send_email": "never", "mcp__mail__send_email": v}}}, name="t.json"))
        assert q.decide("mcp__mail__send_email", {}).behavior == "deny"
    # two spellings of one tool in the product's file: refused, as before for the other spellings
    two = {"servers": {"timers": {"mcp__timers__set_timer": "never", "set_timer": "allow"}}}
    assert load(folder, two)[1]["table"] == "refused"


# ------------------------------------------------------------------ HOUSE-R205: what the owner is told of a refused file

def test_r205_the_notice_says_the_owner_s_own_rows_are_not_in_force(tmp_path, folder):
    async def body(app, pol):
        told = []
        app.notify_owner = lambda kind, text: told.append(text)
        app.policy_dir = folder
        write(folder, {"servers": {"memory": {"recal": "never"}}, "money_servers": ["shop"]})      # refused since HOUSE-R102
        assert (await app.reload_owner_files())["table"] == "refused"                               # nothing before it: a start
        assert "marked never" in told[-1] and "NOT in force until" in told[-1] and "file is corrected" in told[-1]
        assert "\u0644\u0627 \u064a\u0633\u0631\u064a" in told[-1] and "\u0645\u0646\u0639\u062a\u0647\u0627" in told[-1]           # and in Arabic
        assert "stay as they were" not in told[-1]
        write(folder, {"servers": {"memory": {"recall": "never"}}})
        await app.reload_owner_files()
        write(folder, "{")
        await app.reload_owner_files()
        assert "stay as they were" in told[-1] and "NOT in force until" not in told[-1]             # true there: they are kept
        assert "\u0628\u0642\u064a\u062a" in told[-1]
    with_app(tmp_path, body)


def test_a_request_made_by_hand_reads_as_before():
    q = ConfirmRequest(HA + "HassTurnOff", {"area": "Hall"}, "x", "owner", "phone")
    assert q.strict == () and GENERAL["en"] in CT.confirm_question_text(q, "en", names={**lamps(2), **LOCK})
