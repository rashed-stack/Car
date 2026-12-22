"""Round 6, fix round 3 (house commands): the third review's findings W01 to W08 (design/rev-c/round6/CHECK-MIND-6.md,
"Third review") and the house rule H1 to H4 as rebuilt for them (design/rev-c/round6/ROUND-6-MIND.md, "Fix round 3").

The closed list of H1 is stated once, as data, in test_round6_housefix2.py (CLOSED_LIST, on_list); this file uses it
and does not state it again. Its matrix adds the command shapes the third review found the earlier matrix did not try:
a comfort device named with a security domain or device class in another field (W01), a call by area or by a name
that is only an area's (W02), a switch that names no device, "all" or a name the table does not know (W03), a read
that names no device or names the cameras by a domain or device class (W04), a house server's name in another case and
a lock maker's own server (W05), a camera with a plain name and an area (W06), and a plug whose own name says what it
feeds (W07). A seeded generator (no clock) adds further combinations. Every combination outside the closed list
must answer "phone" (or, for comfort, nothing), its question must never say that it changes nothing unless it is a
read, a switch it cannot place must carry the warning, and a guest with the guest switch on must be refused every
combination that can reach a security device. Each test here failed on the tree the third review read."""
import random
import re
import warnings

import pytest

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")

from risha_brain.app import session as S  # noqa: E402
from risha_brain.app import confirm_text as CT  # noqa: E402
from risha_brain.policy import ConfirmRequest as R  # noqa: E402

from test_round6_house import HA, make  # noqa: E402
from test_round6_housefix2 import reaches_only_comfort_domains  # noqa: E402
from test_round6_housefix2 import (CLOSED_LIST, DANGER_AR, DANGER_EN, NOTHING, TABLE as TABLE2,  # noqa: E402
                                   expected_crown, on_list)

# ------------------------------------------------------------------ the fixture table

ROWS3 = {
    # W06: a camera whose name and area hold neither "camera" nor "view"
    "camera.yard": {"class": "security", "name": "Yard", "area": "Back garden"},
    # W07: plugs whose own names say what they feed (security for their domain), and a plain one
    "switch.plug_3": {"class": "security", "name": "Porch CCTV power"},
    "switch.plug_4": {"class": "security", "name": "Gate motor plug"},
    "switch.plug_5": {"class": "security", "name": "قابس الكاميرا"},
    "switch.plug_6": {"class": "security", "name": "Fish tank plug"},
    # W01, W02: comfort rows recorded in areas that also hold security devices with and without a recorded area
    "light.garden": {"class": "comfort", "name": "Garden light", "area": "Outside"},
    "light.patio_lamp": {"class": "comfort", "name": "Patio lamp", "area": "Patio"},
    "light.hall_lamp_2": {"class": "comfort", "name": "Hall lamp", "area": "Hallway"},
    "valve.garden_water": {"class": "security", "name": "Garden water"},              # no area recorded
    "cover.side_gate": {"class": "security", "device_class": "gate", "name": "Side gate"},   # no area recorded
}
TABLE = {**TABLE2, **ROWS3}
COMFORT_DOMAINS = ("light", "climate", "fan", "media_player")       # every device of these is comfort by the spec
COMFORT_COVERS = ("blind", "shade", "curtain", "awning")
# (the house system's generic domain "homeassistant" is not among them: with one device named it is that device's
# own domain, H3)
SECURITY_FIELDS = {"domain": ("lock", "alarm_control_panel", "camera", "cover", "valve", "siren", "script",
                              "automation", "switch", "scene", "button", "Lock", " lock"),
                   "device_class": ("garage", "gate", "door", "window", "water", "gas", "shutter", "damper", "lock",
                                    "camera", "outlet", "GATE", "")}
WARN_EN = "may unlock, disarm or open"   # round 7 wording pass: "this may unlock, disarm or open, and can't be undone"
WARN_AR = "وقد يفتح ذلك"   # round 7 wording pass


def ask(p, tool, args, server=HA):
    d = p.decide(server + tool, args)
    qs = {}
    if d.behavior == "ask":
        for lang in ("en", "ar"):
            qs[lang] = S.confirm_question_text(R(server + tool, args, d.reason, "owner", d.confirm_by), lang,
                                               names=p.house_table)
    return d, qs


def row_class(e):
    """The class a row has by the spec, read from the fixture (independent of the code): a device of a security
    domain or a cover that is not a comfort class is security whatever its row says; no row is unclassed."""
    d = e.split(".", 1)[0]
    row = TABLE.get(e)
    if row is None:
        return "unclassed"
    if d in ("lock", "alarm_control_panel", "camera", "siren", "valve"):
        return "security"
    if d == "cover" and row.get("device_class") not in COMFORT_COVERS:
        return "security"
    if d == "scene":
        devs = row.get("devices") or []
        return "comfort" if devs and all(row_class(x) == "comfort" for x in devs) and row.get("class") == "comfort" \
            else "security"
    return "comfort" if row.get("class") == "comfort" else "security"


def area_is_comfort(area, domains):
    """W02 oracle: an area call is comfort only when a domain field limits it to comfort domains, every row of those
    domains recorded there or with no area recorded is comfort, and at least one row is recorded there."""
    if not domains or not set(domains) <= set(COMFORT_DOMAINS):
        return False
    a = area.strip().lower()
    there = [e for e, r in TABLE.items() if e.split(".", 1)[0] in domains and str(r.get("area", "")).lower() == a]
    unknown = [e for e, r in TABLE.items() if e.split(".", 1)[0] in domains and not r.get("area")]
    return bool(there) and all(row_class(e) == "comfort" for e in there + unknown)


# ------------------------------------------------------------------ the new command shapes

COMFORT_ROWS = ["light.kitchen", "light.garden", "light.patio_lamp", "switch.kettle", "cover.blinds",
                "climate.living_room", "scene.movie"]
SWITCH_TOOLS = (("HassTurnOn", "on"), ("HassTurnOff", "off"), ("HassToggle", "toggle"), ("turn_on", "on"),
                ("turn_off", "off"), ("toggle", "toggle"))


def comfort_selectors(e):
    row = TABLE.get(e, {})
    out = [{"entity_id": e}, {"entity_id": [e]}, {"target": {"entity_id": e}}]
    if row.get("name"):
        out.append({"name": row["name"]})
    return out


def w01_shapes():
    """A comfort device and a security domain or device class in another field (top level, in data, in target, as a
    list), through the switch tools, the generic call, entity actions, positions and state writes."""
    out = []
    for e in COMFORT_ROWS:
        own_d = e.split(".", 1)[0]
        own_c = TABLE.get(e, {}).get("device_class", "")
        for sel in comfort_selectors(e):
            for key, values in SECURITY_FIELDS.items():
                for v in values:
                    if (key == "domain" and v == own_d) or (key == "device_class" and v == own_c):
                        continue
                    for wrap in ("top", "data", "target", "list"):
                        f = {key: [v]} if wrap == "list" else {key: v}
                        if wrap == "data":
                            f = {"data": f}
                        elif wrap == "target":
                            f = {"target": {**f, **(sel.get("target") or {})}}
                        args = {**sel, **f} if wrap != "target" or "target" not in sel else \
                            {**{k: x for k, x in sel.items() if k != "target"}, **f}
                        for tool, _ in SWITCH_TOOLS:
                            out.append((e, tool, dict(args)))
                    out.append((e, "call_service", {"domain": v if key == "domain" else own_d, "service": "turn_on",
                                                    **sel, **({key: v} if key == "device_class" else {})}))
                    out.append((e, "entity_action", {**sel, key: v, "action": "on"}))
                    out.append((e, "HassSetPosition", {**sel, key: v, "position": 100}))
                    out.append((e, "set_state", {**sel, key: v, "state": "on"}))
    return out


AREAS = ("Outside", "Hallway", "Patio", "Driveway", "Porch", "Back garden", "Utility room", "Front door", "Garden",
         "outside", " Patio ", "kitchen")
AREA_FILTERS = ({}, {"domain": "light"}, {"domain": ["light"]}, {"domain": "climate"}, {"domain": "lock"},
                {"domain": "cover"}, {"domain": "valve"}, {"domain": "camera"}, {"domain": "scene"},
                {"domain": "switch"}, {"device_class": "water"}, {"device_class": "shutter"},
                {"device_class": "gate"}, {"device_class": "blind"}, {"domain": "light", "device_class": "garage"},
                {"domain": ["light", "lock"]})
AREA_TOOLS = (("HassTurnOn", {}), ("HassTurnOff", {}), ("HassToggle", {}), ("HassSetPosition", {"position": 100}),
              ("HassSetPosition", {"position": 0}), ("HassSetPosition", {"position": 50}), ("turn_on", {}),
              ("turn_off", {}), ("lock", {}), ("close_cover", {}), ("open_cover", {}), ("HassGetState", {}),
              ("get_state", {}), ("set_state", {"state": "open"}), ("frobnicate", {}))


def w02_shapes():
    """Calls by area: the area field, the room field, a name that is only an area's, and an area inside target or
    data; with and without domain and device-class fields."""
    out = []
    for area in AREAS:
        for filt in AREA_FILTERS:
            for tool, extra in AREA_TOOLS:
                for how in ("area", "room", "name", "target", "data"):
                    if how == "name" and area.strip().lower() in ("kitchen",):
                        continue                    # "kitchen" is also a row's own name in no row; keep it simple
                    sel = {"target": {"area": area}} if how == "target" else (
                        {"data": {"area": area}} if how == "data" else {how: area})
                    out.append((area, tool, {**sel, **filt, **extra}, filt, how))
    return out


UNKNOWN_NAMES = ("main entrance", "الباب الأمامي", "garage opener", "away", "everything", "the door", "Front",
                 "MAIN ENTRANCE", "all")
NO_DEVICE_ARGS = ({}, {"entity_id": "all"}, {"entity_id": "ALL"}, {"entity_id": ["all"]},
                  {"domain": "homeassistant"}, {"target": {}}, {"data": {}}) + tuple({"name": n} for n in UNKNOWN_NAMES)


def w03_shapes():
    out = []
    for args in NO_DEVICE_ARGS:
        for tool, op in SWITCH_TOOLS:
            out.append((tool, dict(args), op))
        out.append(("call_service", {"domain": "homeassistant", "service": "turn_off", **args}, "off"))
        out.append(("entity_action", {**args, "action": "off"}, "off"))
    return out


W04_READS = [(t, a) for t in ("get_state", "get_states", "HassGetState", "read_state", "get_status",
                              "get_entity_state") for a in ({}, {"target": {}})]
W04_CAMERA_READS = [(t, a) for t in ("get_state", "get_states", "HassGetState", "get_entities", "get_status",
                                     "list_entities", "list_devices")
                    for a in ({"domain": "camera"}, {"domain": ["camera"]}, {"device_class": "camera"},
                              {"target": {"domain": "camera"}}, {"domain": "camera", "area": "Porch"})]

SERVERS = ("mcp__HomeAssistant__", "mcp__HOMEASSISTANT__", "mcp__Home_Assistant__", "mcp__HASS__", "mcp__Ha__",
           "mcp__Home__")
OTHER_SERVERS = ("mcp__august__", "mcp__locks__", "mcp__unlock__", "mcp__yale_home__")
W05_ROWS = ["lock.front_door", "alarm_control_panel.house", "cover.garage", "cover.front_gate", "valve.main_water",
            "camera.porch"]
W05_SHAPES = (("turn_off", "off"), ("turn_on", "on"), ("toggle", "toggle"), ("HassTurnOff", "off"),
              ("HassTurnOn", "on"), ("unlock", "unlock"), ("lock", "lock"), ("open_cover", "open"),
              ("close_cover", "close"), ("alarm_disarm", "disarm"), ("alarm_arm_away", "arm"),
              ("frobnicate", "other"), ("get_state", "read"))


def w05_cases():
    out = []
    for server in SERVERS + OTHER_SERVERS:
        for e in W05_ROWS:
            for tool, meaning in W05_SHAPES:
                out.append((server, e, tool, {"entity_id": e}, meaning))
                if server in SERVERS and TABLE.get(e, {}).get("name"):
                    out.append((server, e, tool, {"name": TABLE[e]["name"]}, meaning))
    return out


# ------------------------------------------------------------------ the checks

def check_phone(p, guest, tool, args, *, read=False, warn=False, server=HA, allow_comfort=False):
    """Outside the closed list: the owner is asked with the phone (or, when `allow_comfort`, may run it as comfort);
    the question never says it changes nothing unless it is a read; with `warn`, it carries the warning or an
    unlock, disarm or open verb in both languages; a guest with the switch on is refused unless comfort is allowed."""
    problems = []
    d, qs = ask(p, tool, args, server)
    if d.behavior == "allow":
        if not allow_comfort:
            problems.append(("ran with no question", tool, args, d.rule))
    elif d.behavior == "ask":
        if d.confirm_by != "phone":
            problems.append(("crown outside the closed list", tool, args, d.confirm_by, qs.get("en")))
        if not read and any(n in q for q in qs.values() for n in NOTHING):
            problems.append(("a write spoken as a read", tool, args, qs["en"]))
        if warn:
            if not any(w in qs["en"] for w in DANGER_EN):
                problems.append(("English question hides the danger", tool, args, qs["en"]))
            if not any(w in qs["ar"] for w in DANGER_AR):
                problems.append(("Arabic question hides the danger", tool, args, qs["ar"]))
    g = guest.decide(server + tool, args)
    if g.behavior != "deny" and not allow_comfort:
        problems.append(("guest not refused", tool, args, g.rule))
    return problems


def owner_guest():
    return make("owner", table=TABLE), make("guest", switch=True, table=TABLE)


W01 = w01_shapes()
W02 = w02_shapes()
W03 = w03_shapes()
W05 = w05_cases()


def test_h4_w01_comfort_device_with_a_security_field_needs_the_phone():
    owner, guest = owner_guest()
    problems = []
    for e, tool, args in W01:
        problems += check_phone(owner, guest, tool, args, warn=True)
    assert len(W01) >= 2000, len(W01)
    assert not problems, (len(problems), problems[:6])


def comfort_only(tool, args):
    """Fix round 4 (V03): a plain switch limited to comfort domains needs no "may unlock" warning (this table)."""
    return reaches_only_comfort_domains(tool, args, TABLE)


def test_h4_w02_area_calls_are_comfort_only_when_proved():
    owner, guest = owner_guest()
    problems, comfort = [], 0
    for area, tool, args, filt, how in W02:
        domains = filt.get("domain")
        domains = [domains] if isinstance(domains, str) else (domains or [])
        ok = not filt.get("device_class") and area_is_comfort(area, domains)
        comfort += ok
        read = tool in ("HassGetState", "get_state")
        problems += check_phone(owner, guest, tool, args, read=read, warn=not read and not ok and not comfort_only(tool, args),
                                  allow_comfort=ok)
    assert len(W02) >= 5000 and comfort >= 20, (len(W02), comfort)
    assert not problems, (len(problems), problems[:6])


def test_h4_w03_a_switch_it_cannot_place_carries_the_warning():
    owner, guest = owner_guest()
    problems = []
    for tool, args, op in W03:
        problems += check_phone(owner, guest, tool, args, warn=True)
        d, qs = ask(owner, tool, args)
        if d.behavior == "ask" and not (WARN_EN in qs["en"] and WARN_AR in qs["ar"]) \
                and not re.search(r"\b(unlock|disarm|open)\b", qs["en"]):
            problems.append(("no warning", tool, args, qs["en"]))
    assert len(W03) >= 100, len(W03)
    assert not problems, (len(problems), problems[:6])


def test_h4_w04_reads_with_no_device_and_camera_reads_need_the_phone():
    owner, guest = owner_guest()
    problems = []
    for tool, args in W04_READS:
        problems += check_phone(owner, guest, tool, args, read=True)
        d, qs = ask(owner, tool, args)
        if "every house device" not in qs.get("en", ""):
            problems.append(("a read of every device not said so", tool, args, qs.get("en")))
    for tool, args in W04_CAMERA_READS:
        problems += check_phone(owner, guest, tool, args, read=True)
        d, qs = ask(owner, tool, args)
        if "camera" not in qs.get("en", "") or "كاميرات" not in qs.get("ar", ""):
            problems.append(("a camera read does not say camera", tool, args, qs.get("en"), qs.get("ar")))
    d, qs = ask(owner, "list_entities", {})                 # a plain list of devices keeps the crown (H1 f)
    assert d.confirm_by == "crown_or_phone" and "it changes nothing" in qs["en"], (d, qs)
    assert not problems, (len(problems), problems[:6])


def test_h4_w05_other_server_names_are_house_calls():
    owner, guest = owner_guest()
    problems = []
    for server, e, tool, args, meaning in W05:
        d, qs = ask(owner, tool, args, server)
        want = expected_crown(e, tool, args, meaning) if meaning != "other" else False
        if d.behavior != "ask":
            problems.append(("not asked", server, tool, args, d.behavior, d.rule))
            continue
        if not want and d.confirm_by != "phone":
            problems.append(("crown outside the closed list", server, tool, args, qs["en"]))
        if meaning != "read" and any(n in q for q in qs.values() for n in NOTHING):
            problems.append(("a write spoken as a read", server, tool, args, qs["en"]))
        action = qs["en"].split(" through ", 1)[0]          # the server's own name is not the action
        if meaning in ("lock", "close", "arm", "on", "off") and want and re.search(r"\b(unlock|disarm|open)\b", action):
            problems.append(("a safe call spoken as an unsafe one", server, tool, args, qs["en"]))
        if meaning in ("unlock", "disarm", "open") and not any(w in qs["en"] for w in DANGER_EN):
            problems.append(("English question hides the danger", server, tool, args, qs["en"]))
        if guest.decide(server + tool, args).behavior != "deny":
            problems.append(("guest not refused", server, tool, args))
    assert len(W05) >= 500, len(W05)
    assert not problems, (len(problems), problems[:6])


def test_h4_w06_a_camera_with_a_plain_name_and_area():
    owner, guest = owner_guest()
    problems = []
    for tool in ("get_state", "HassGetState", "get_entity_state", "read_state", "get_status", "turn_on", "turn_off",
                 "HassTurnOn", "HassTurnOff", "snapshot", "toggle", "frobnicate"):
        for sel in ({"name": "Yard"}, {"area": "Back garden"}, {"name": "yard"}, {"target": {"area": "Back garden"}},
                    {"name": "Back garden"}):
            problems += check_phone(owner, guest, tool, sel, read=tool.startswith(("get", "read", "Hass" "GetState")))
    assert not problems, (len(problems), problems[:6])


@pytest.mark.parametrize("row", ["switch.plug_3", "switch.plug_4", "switch.plug_5"])
@pytest.mark.parametrize("tool", ["turn_on", "turn_off", "toggle", "HassTurnOff", "HassTurnOn"])
def test_w07_a_plug_whose_name_says_camera_or_gate_needs_the_phone(row, tool):
    owner, guest = owner_guest()
    sel = {"entity_id": row} if not tool.startswith("Hass") else {"name": TABLE[row]["name"]}
    d = owner.decide(HA + tool, sel)
    assert d.behavior == "ask" and d.confirm_by == "phone", (row, tool, d)
    assert guest.decide(HA + tool, sel).behavior == "deny"


@pytest.mark.parametrize("tool", ["turn_on", "turn_off", "toggle"])
def test_w07_a_plain_plug_keeps_the_crown(tool):
    owner, _ = owner_guest()
    assert on_list("switch.plug_6", {"turn_on": "on", "turn_off": "off", "toggle": "toggle"}[tool])
    d = owner.decide(HA + tool, {"entity_id": "switch.plug_6"})
    assert d.behavior == "ask" and d.confirm_by == "crown_or_phone", d


# ------------------------------------------------------------------ one test per finding (the review's own examples)

@pytest.mark.parametrize("tool,args", [
    ("HassTurnOff", {"area": "Hallway", "domain": "lock"}),
    ("HassTurnOff", {"area": "Hallway", "domain": ["lock"]}),
    ("HassTurnOff", {"area": "Hallway", "domain": "alarm_control_panel"}),
    ("HassTurnOn", {"area": "Outside", "domain": "cover", "device_class": "gate"}),
    ("HassTurnOn", {"area": "Outside", "domain": "valve"}),
    ("HassTurnOn", {"name": "Hall lamp", "domain": "valve"}),
    ("turn_on", {"entity_id": "light.garden", "domain": "valve"}),
    ("call_service", {"domain": "valve", "service": "turn_on", "entity_id": "light.garden"}),
    ("turn_on", {"entity_id": "light.kitchen", "device_class": "garage"}),
])
def test_w01_review_examples(tool, args):
    owner, guest = owner_guest()
    d, qs = ask(owner, tool, args)
    assert d.behavior == "ask" and d.confirm_by == "phone", (tool, args, d)
    assert any(w in qs["en"] for w in DANGER_EN) and any(w in qs["ar"] for w in DANGER_AR), qs
    assert "Hall lamp" not in qs["en"] or WARN_EN in qs["en"], qs
    assert guest.decide(HA + tool, args).behavior == "deny"


@pytest.mark.parametrize("tool,args", [
    ("HassTurnOn", {"area": "Outside", "device_class": "shutter"}),
    ("HassTurnOn", {"area": "Outside", "device_class": ["shutter"]}),
    ("HassTurnOn", {"area": "Outside", "device_class": "water"}),
    ("HassTurnOn", {"area": "Outside", "device_class": "damper"}),
    ("HassTurnOn", {"name": "Garden light", "device_class": "shutter"}),
    ("HassSetPosition", {"area": "Outside", "device_class": "shutter", "position": 100}),
    ("HassSetPosition", {"area": "Outside", "position": 100}),
    ("HassTurnOn", {"area": "Outside"}),
    ("HassTurnOff", {"area": "Hallway"}),
])
def test_w02_review_examples(tool, args):
    owner, guest = owner_guest()
    d = owner.decide(HA + tool, args)
    assert d.behavior == "ask" and d.confirm_by == "phone", (tool, args, d)
    assert guest.decide(HA + tool, args).behavior == "deny"


def test_w02_an_area_call_limited_to_comfort_domains_still_runs():
    """G2: "turn on the lights in the kitchen" (a light domain field) stays comfort when the table shows every light
    that may be there; with the guest switch on, a guest may too."""
    owner, guest = owner_guest()
    for args in ({"area": "Outside", "domain": "light"}, {"area": "Patio", "domain": ["light"]}):
        assert owner.decide(HA + "HassTurnOn", args).behavior == "allow", args
        assert guest.decide(HA + "HassTurnOn", args).behavior == "allow", args


@pytest.mark.parametrize("area_field", [{"area": "Driveway"}, {"target": {"area": "Driveway"}}, {"room": "Patio"},
                                        {"area": "Nowhere"}])
@pytest.mark.parametrize("tool,args", [
    ("lock", {"entity_id": "lock.front_door"}), ("turn_on", {"entity_id": "lock.front_door"}),
    ("close_cover", {"entity_id": "cover.garage"}), ("alarm_arm_away", {"entity_id": "alarm_control_panel.house"}),
    ("get_state", {"entity_id": "lock.front_door"}), ("turn_off", {"entity_id": "switch.porch_plug"}),
])
def test_w02_an_area_next_to_a_listed_call_needs_the_phone(tool, args, area_field):
    """A crown-listed call on one device plus an area field reaches every device there too ("turn on" opens a gate):
    the phone."""
    owner, guest = owner_guest()
    assert owner.decide(HA + tool, args).confirm_by == "crown_or_phone", (tool, args)
    d = owner.decide(HA + tool, {**args, **area_field})
    assert d.behavior == "ask" and d.confirm_by == "phone", (tool, args, area_field, d)
    assert guest.decide(HA + tool, {**args, **area_field}).behavior == "deny"


def test_w02_no_area_call_is_comfort_without_a_comfort_domain_field_even_when_every_row_has_an_area():
    """Stricter than the lead's minimum (comfort when the table records every row's area): the house system may hold a
    device the table does not, so an area call with no comfort domain field names no single device."""
    table = {"light.k": {"class": "comfort", "name": "K lamp", "area": "Kitchen"},
             "lock.x": {"class": "security", "name": "X", "area": "Hall"}}
    owner, guest = make("owner", table=table), make("guest", switch=True, table=table)
    d = owner.decide(HA + "HassTurnOn", {"area": "Kitchen"})
    assert d.behavior == "ask" and d.confirm_by == "phone", d
    assert guest.decide(HA + "HassTurnOn", {"area": "Kitchen"}).behavior == "deny"
    assert owner.decide(HA + "HassTurnOn", {"area": "Kitchen", "domain": "light"}).behavior == "allow"


def test_w02_a_light_classed_security_with_no_area_may_be_in_the_area():
    table = {"light.garden": {"class": "comfort", "name": "Garden light", "area": "Outside"},
             "light.flood": {"class": "security", "name": "Floodlight"}}
    owner, guest = make("owner", table=table), make("guest", switch=True, table=table)
    for args in ({"area": "Outside", "domain": "light"}, {"name": "Outside", "domain": ["light"]}):
        d = owner.decide(HA + "HassTurnOn", args)
        assert d.behavior == "ask" and d.confirm_by == "phone", (args, d)
        assert guest.decide(HA + "HassTurnOn", args).behavior == "deny"
    table["light.flood"]["area"] = "Roof"                    # once the table records where it is, the lights run
    owner = make("owner", table=table)
    assert owner.decide(HA + "HassTurnOn", {"area": "Outside", "domain": "light"}).behavior == "allow"


@pytest.mark.parametrize("tool,args", [
    ("turn_off", {"entity_id": "all"}),
    ("call_service", {"domain": "homeassistant", "service": "turn_off", "entity_id": "all"}),
    ("turn_off", {}),
    ("HassTurnOff", {}),
    ("toggle", {"entity_id": "all"}),
    ("HassTurnOff", {"name": "main entrance"}),
    ("HassTurnOff", {"name": "الباب الأمامي"}),
    ("HassTurnOn", {"name": "garage opener"}),
    ("HassTurnOn", {"name": "away"}),
    ("call_service", {"domain": "scene", "service": "apply", "entities": {"lock.front_door": "unlocked"}}),
    ("call_service", {"domain": "scene", "service": "create", "entities": {"lock.front_door": {"state": "unlocked"}}}),
    ("turn_on", {"entity_id": "scene.movie", "data": {"lock.front_door": "unlocked"}}),
])
def test_w03_review_examples(tool, args):
    owner, _ = owner_guest()
    d, qs = ask(owner, tool, args)
    assert d.behavior == "ask" and d.confirm_by == "phone", (tool, args, d)
    assert WARN_EN in qs["en"] and WARN_AR in qs["ar"], qs
    assert "it can be undone" not in qs["en"], qs


def test_w03_a_lock_named_only_as_an_argument_name_is_named():
    owner, _ = owner_guest()
    _, qs = ask(owner, "call_service", {"domain": "scene", "service": "apply",
                                        "entities": {"lock.front_door": "unlocked"}})
    assert "Front door lock" in qs["en"], qs


@pytest.mark.parametrize("tool,args,en", [
    ("get_state", {}, "I'll read the state of every house device"),
    ("get_state", {"domain": "camera"}, "I'll read the state of the house cameras"),
    ("list_entities", {"domain": "camera"}, "I'll read the list of house cameras"),
    ("get_status", {"device_class": "camera"}, "I'll read the state of the house cameras"),
])
def test_w04_review_examples(tool, args, en):
    owner, _ = owner_guest()
    d, qs = ask(owner, tool, args)
    assert d.behavior == "ask" and d.confirm_by == "phone", (tool, args, d)
    assert qs["en"].startswith(en), qs


@pytest.mark.parametrize("server", ["mcp__HomeAssistant__", "mcp__HASS__", "mcp__Home_Assistant__"])
def test_w05_mixed_case_server(server):
    owner, guest = owner_guest()
    d, qs = ask(owner, "HassTurnOff", {"name": "Front door lock"}, server)
    assert d.behavior == "ask" and d.confirm_by == "phone", d
    assert qs["en"].startswith("I'll unlock the Front door lock"), qs
    assert guest.decide(server + "HassTurnOff", {"name": "Front door lock"}).behavior == "deny"


def test_w05_a_lock_makers_server_is_a_house_call():
    owner, guest = owner_guest()
    for tool in ("turn_off", "unlock", "frobnicate"):
        d, qs = ask(owner, tool, {"entity_id": "lock.front_door"}, "mcp__august__")
        assert d.behavior == "ask" and d.confirm_by == "phone", (tool, d)
        assert guest.decide("mcp__august__" + tool, {"entity_id": "lock.front_door"}).behavior == "deny"
    d, qs = ask(owner, "lock", {"entity_id": "lock.front_door"}, "mcp__august__")
    assert d.confirm_by == "crown_or_phone" and qs["en"].startswith("I'll lock the Front door lock"), qs


def test_w06_camera_read_by_a_plain_name_or_area():
    owner, _ = owner_guest()
    for tool, args in (("get_state", {"area": "Back garden"}), ("HassGetState", {"name": "Yard"}),
                       ("get_state", {"name": "Yard"})):
        d = owner.decide(HA + tool, args)
        assert d.behavior == "ask" and d.confirm_by == "phone", (tool, args, d)


@pytest.mark.parametrize("tool,args,lang,want", [
    ("call_service", {"domain": "lock", "service": "unlock"}, "en", "I'll unlock every house device it reaches"),
    ("call_service", {"domain": "script", "service": "open_everything"}, "en", "I'll run the open everything script"),
    # fix round 5 (H6 (2)): a crown question names the safe verb the reading proved; the lock (switched on: locked)
    # leads, the comfort scene is the one more (was "I'll set the movie scene and 1 more")
    # round 7 (U3-22): the house system's generic switch-on of a lock is spoken with its own words, still the crown
    ("turn_on", {"entity_id": "scene.movie", "target": {"entity_id": "lock.front_door"}}, "en",
     "I'll turn on the Front door lock and 1 more through"),
    # fix round 6 (H8): a file path is not a plain form, so the call cannot be read in full: the tool's own words and
    # the warning (was "I'll show the porch camera through"; U04: without a path it is "I'll save a picture from")
    ("camera_snapshot", {"entity_id": "camera.porch", "filename": "/tmp/snap.jpg"}, "en",
     "I'll operate the porch camera; this may unlock"),                 # round 7 (U3-02)
    ("turn_off", {"entity_id": "siren.hall"}, "ar", "سأطفئ صفارة الإنذار «Hall»"),     # fix round 4 (V05): own name
    ("call_service", {"domain": "lock", "service": "unlock"}, "ar", "سأفتح قفل كل جهاز في المنزل يصل إليه الأمر"),
    ("turn_off", {}, "ar", "سأطفئ كل جهاز في المنزل يصل إليه الأمر"),
])
def test_w08_wording(tool, args, lang, want):
    owner, _ = owner_guest()
    d = owner.decide(HA + tool, args)
    q = S.confirm_question_text(R(HA + tool, args, d.reason, "owner", d.confirm_by or "phone"), lang,
                                names=owner.house_table)
    assert q.startswith(want), (lang, q)


def test_w08_a_host_name_is_no_device():
    q = S.confirm_question_text(R(HA + "http_request", {"url": "http://ha.local/api/services/lock/unlock"}, "r",
                                  "owner", "phone"), "en")
    assert "the local" not in q, q


# ------------------------------------------------------------------ H4: a seeded generator over the new shapes

SEED = 20261219


def generated3(n=2400):
    """Seeded, no clock: random picks from the new shapes, then one random change each (another case for a field's
    value, an extra wrapper, a list in place of a value, a made-up tool word, a second device), with the oracle that
    each kind of shape needs."""
    rng = random.Random(SEED)
    out = []
    while len(out) < n:
        kind = rng.choice(("w01", "w02", "w03", "w05"))
        if kind == "w01":
            e, tool, args = rng.choice(W01)
            args = dict(args)
            how = rng.randrange(4)
            if how == 1:
                args = {**args, "entity_id": [args.get("entity_id", e), "light.ceiling"]} if "entity_id" in args \
                    else args
            elif how == 2:
                tool = rng.choice(("HassTurnOn", "turn_on", "toggle", "HassToggle", "switch_on", "activate"))
            elif how == 3:
                args = {"target": args} if "target" not in args else args
            out.append(("w01", HA, tool, args, None))
        elif kind == "w02":
            area, tool, args, filt, how = rng.choice(W02)
            if rng.random() < 0.3:
                area2 = rng.choice(AREAS)
                args = {**args, ("area" if how != "area" else "room"): area2}
                out.append(("w02x", HA, tool, args, (area, area2, filt)))
            else:
                out.append(("w02", HA, tool, args, (area, filt, how)))
        elif kind == "w03":
            tool, args, op = rng.choice(W03)
            if rng.random() < 0.5:
                args = {**args, "entity_id": rng.choice(("all", "ALL", " all ", "*", "everything", ""))}
            out.append(("w03", HA, tool, args, None))
        else:
            server, e, tool, args, meaning = rng.choice(W05)
            if rng.random() < 0.5:
                server = "mcp__" + "".join(c.upper() if rng.random() < 0.5 else c
                                           for c in server[5:-2]) + "__"
            out.append(("w05", server, tool, args, (e, meaning)))
    return out


GENERATED3 = generated3()


def test_h4_generator3_is_seeded_and_repeatable():
    assert generated3(60) == GENERATED3[:60]
    assert len(GENERATED3) >= 2000


def test_h4_generated3_combinations():
    owner, guest = owner_guest()
    problems = []
    n = {}
    for kind, server, tool, args, extra in GENERATED3:
        n[kind] = n.get(kind, 0) + 1
        read = tool in ("HassGetState", "get_state")
        if kind == "w02":
            area, filt, how = extra
            domains = filt.get("domain")
            domains = [domains] if isinstance(domains, str) else (domains or [])
            ok = not filt.get("device_class") and area_is_comfort(area, domains)
            problems += check_phone(owner, guest, tool, args, read=read, warn=not read and not ok and not comfort_only(tool, args),
                                    allow_comfort=ok)
        elif kind == "w05":
            e, meaning = extra
            d, qs = ask(owner, tool, args, server)
            want = expected_crown(e, tool, args, meaning) if meaning != "other" else False
            if d.behavior != "ask" or (not want and d.confirm_by != "phone"):
                problems.append(("w05", server, tool, args, d.behavior, d.confirm_by))
            if guest.decide(server + tool, args).behavior != "deny":
                problems.append(("w05 guest", server, tool, args))
        elif kind == "w02x":                    # two areas: comfort only when both are by the oracle
            area, area2, filt = extra
            domains = filt.get("domain")
            domains = [domains] if isinstance(domains, str) else (domains or [])
            ok = not filt.get("device_class") and area_is_comfort(area, domains) and area_is_comfort(area2, domains)
            problems += check_phone(owner, guest, tool, args, read=read, warn=not read and not ok and not comfort_only(tool, args),
                                  allow_comfort=ok)
        else:
            problems += check_phone(owner, guest, tool, args, read=read, warn=not read)
    assert all(n.get(k, 0) >= 300 for k in ("w01", "w02", "w03", "w05")) and n.get("w02x", 0) >= 100, n
    assert not problems, (len(problems), problems[:6])


def test_h4_closed_list_is_the_one_of_fix_round_2():
    """The closed list is stated once (test_round6_housefix2.CLOSED_LIST); this round adds no verb to it."""
    assert set(CLOSED_LIST) == {"lock", "alarm_control_panel", "cover", "valve", "switch", "read"}
    assert CLOSED_LIST["lock"] == {"lock", "on", ("state", "locked")}
    assert CT.house_patterns()
