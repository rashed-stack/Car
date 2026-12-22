"""Round 7, decision 15: the wording pass of the spoken question.

- The warning form is at most 30 words in English and in Arabic for every device name of up to 24 characters; a
  longer name is shortened in the spoken form (at a word boundary, keeping a trailing number) and the phone shows all
  of it.
- S06: a device with no row in the owner's table is named with its kind ("the porch light", "ضوء «porch»").
- R04: the Arabic keeps the whole Latin name up to 4 words, with its number.
- U3-02: a house call the brain cannot name is "I'll operate <device>"; names are never cut mid-word.
- U3-22: the house system's generic switch-on of a lock is spoken "I'll turn on", still with the crown.
- The answer line is untouched; the decision of every call is untouched (the policy is not read here)."""
import copy
import re

import pytest

from risha_brain.app import confirm_text as CT
from risha_brain.app import session as S
from risha_brain.policy import ConfirmRequest as R
from test_round6_house import make

HA = "mcp__homeassistant__"
WARN = {"en": CT.TEXT["undo_may_open"][0], "ar": CT.TEXT["undo_may_open"][1]}


def words(q: str) -> int:
    return len(q.split())


def ask(table, tool, args, lang):
    p = make("owner", table=copy.deepcopy(table))
    d = p.decide(HA + tool, copy.deepcopy(args))
    if d.behavior != "ask":
        return d, None
    return d, S.confirm_question_text(R(HA + tool, copy.deepcopy(args), d.reason, "owner", d.confirm_by), lang,
                                      names=p.house_table)


# ------------------------------------------------------------------ the answer line and the warning stay what they say

def test_the_answer_lines_are_word_for_word_as_before():
    assert CT.TEXT["answer_crown_or_phone"] == ("Hold my crown to allow it, or say no.",
                                                "اضغط على تاجي مطوّلًا للسماح، أو قل «لا».")
    assert CT.TEXT["answer_phone"] == ("Allow it on your phone, or say no.", "اسمح بذلك من هاتفك، أو قل «لا».")
    assert CT.TEXT["answer_voice_ok"] == ("Say yes or no.", "قل نعم أو لا.")


def test_the_warning_still_says_unlock_disarm_open_and_no_undo():
    en, ar = WARN["en"], WARN["ar"]
    for w in ("unlock", "disarm", "open", "can't be undone"):
        assert w in en, en
    for w in ("يفتح", "قفلًا", "بابًا", "يوقف إنذارًا", "بلا رجعة"):
        assert w in ar, ar
    assert words(en) == 10 and words(ar) == 11          # was 13 and 15


# ------------------------------------------------------------------ the spoken name

@pytest.mark.parametrize("name,spoken", [
    ("Lamp", "Lamp"),
    ("Living room ceiling lamp", "Living room ceiling lamp"),                   # 24 characters: whole
    ("Big living room ceiling light by the window seat", "Big living room ceiling"),   # word boundary, 4 words
    ("Big living room ceiling light by the win", "Big living room ceiling"),   # never "... by the win"
    ("Big living room ceiling light 2", "Big living room 2"),                  # the trailing number is kept
    ("one two three four five 12", "one two three 12"),
    ("Supercalifragilisticexpialidocious lamp", "Supercalifragilisticexpi"),   # one word longer than 24
    ("  Hall   lamp  ", "Hall lamp"),
])
def test_spoken_name_cuts_at_a_word_boundary_and_keeps_the_number(name, spoken):
    assert CT.spoken_name(name) == spoken
    assert len(CT.spoken_name(name)) <= CT.NAME_CHARS and len(CT.spoken_name(name).split()) <= 4


def test_a_long_name_is_shortened_in_speech_and_shown_whole_on_the_phone():
    long = "Big living room ceiling light by the window seat"
    table = {"lock.a": {"class": "security", "name": long}, "light.b": {"class": "comfort", "name": "Desk"}}
    args = {"entity_id": ["light.b", "lock.a"], "area_id": "living"}
    d, q = ask(table, "turn_on", args, "en")
    assert d.confirm_by == "phone" and "Big living room ceiling" in q and long not in q, q
    phone = CT.confirm_phone_text(R(HA + "turn_on", args, d.reason, "owner", "phone"), q, "en",
                                  names=make("owner", table=table).house_table)
    assert f"Device lock.a: {long}" in phone, phone
    short = CT.confirm_phone_text(R(HA + "turn_on", args, d.reason, "owner", "phone"), q, "en",
                                  names={"lock.a": {"name": "Lamp"}})
    assert "Device lock.a" not in short          # a name spoken whole is not repeated


# ------------------------------------------------------------------ S06: the kind of a device with no row

@pytest.mark.parametrize("entity,en,ar", [
    ("lock.side", "the side lock", "قفل «side»"),
    ("light.porch", "the porch light", "ضوء «porch»"),
    ("fan.bedroom", "the bedroom fan", "مروحة «bedroom»"),
    ("switch.pump", "the pump switch", "مفتاح «pump»"),
    ("climate.guest_room_2", "the guest room 2 thermostat", "منظّم الحرارة «guest room 2»"),
    ("media_player.lounge", "the lounge player", "مشغّل الوسائط «lounge»"),
    ("valve.main", "the main valve", "صمام «main»"),
    ("light.desk_lamp", "the desk lamp", "«desk lamp»"),            # the id words already say the kind
    ("lock.front_door", "the front door", "«front door»"),
])
def test_s06_a_device_with_no_row_is_named_with_its_kind(entity, en, ar):
    args = {"entity_id": entity}
    assert CT.device_phrase(args, "unknown_device", "en", None) == en
    assert CT.device_phrase(args, "unknown_device", "ar", None).endswith(ar)
    assert CT.device_phrase(args, "unknown_device", "ar", None).startswith(ar.split("«")[0] or "«")


def test_s06_a_row_keeps_the_owners_name_and_a_lock_verb_carries_its_noun():
    names = {"light.porch": {"class": "comfort", "name": "Porch"}}
    assert CT.device_phrase({"entity_id": "light.porch"}, "turn_on", "en", names) == "the Porch"
    # "سأفتح قفل «side»", never "سأفتح قفل قفل «side»"
    q = S.confirm_question_text(R(HA + "unlock", {"entity_id": "lock.side"}, "r", "owner", "phone"), "ar")
    assert q.startswith("سأفتح قفل «side» عبر نظام المنزل"), q
    q = S.confirm_question_text(R(HA + "unlock", {"entity_id": "lock.side"}, "r", "owner", "phone"), "en")
    assert q.startswith("I'll unlock the side lock through home assistant"), q


# ------------------------------------------------------------------ R04: the Arabic keeps the whole name

@pytest.mark.parametrize("args,names,want", [
    ({"entity_id": "image.front_snapshot_2"}, None, "«front snapshot 2»"),
    ({"entity_id": "light.living_room_lamp_3"}, None, "«living room lamp 3»"),
    ({"entity_id": "light.a"}, {"light.a": {"class": "comfort", "name": "Living room floor lamp"}},
     "«Living room floor lamp»"),          # was «Living room»; a name over 24 characters is shortened in speech
    ({"entity_id": "light.a"}, {"light.a": {"class": "comfort", "name": "Big living room ceiling light 2"}},
     "«Big living room 2»"),
])
def test_r04_the_arabic_keeps_the_whole_name_with_its_number(args, names, want):
    assert want in CT.device_phrase(args, "turn_on", "ar", names)


# ------------------------------------------------------------------ U3-02 and U3-22

def test_u3_02_a_call_the_brain_cannot_name_is_operate_on_the_device():
    table = {"light.a": {"class": "comfort", "name": "Lamp"}}
    d, q = ask(table, "light_turn_on_with_transition", {"entity_id": "light.a", "flash": "long"}, "en")
    assert d.behavior == "ask" and q.startswith("I'll operate the Lamp"), q
    assert "turn on with" not in q and "transition" not in q
    _d, q = ask(table, "light_turn_on_with_transition", {"entity_id": "light.a", "flash": "long"}, "ar")
    assert q.startswith("سأتحكّم في «Lamp»") and "اسمها على الهاتف" not in q, q


def test_u3_22_a_generic_switch_on_of_a_lock_is_turn_on_with_the_crown():
    for tool, args in (("turn_on", {"entity_id": "lock.front_door"}),
                       ("call_service", {"domain": "homeassistant", "service": "turn_on",
                                         "entity_id": "lock.front_door"}),
                       ("HassTurnOn", {"name": "Front door"})):
        table = {"lock.front_door": {"class": "security", "name": "Front door"}}
        d, en = ask(table, tool, args, "en")
        _d, ar = ask(table, tool, args, "ar")
        assert d.confirm_by == "crown_or_phone", (tool, d)
        # fix rounds 1 and 2 (N9, N14): nothing about undoing for a security device
        assert en.startswith("I'll turn on the Front door through home assistant. "), en
        assert "I'll lock" not in en and ar.startswith("سأشغّل «Front door» عبر نظام المنزل"), ar
    # the lock service itself is still "lock"
    d, en = ask({}, "lock", {"entity_id": "lock.front_door"}, "en")
    assert en.startswith("I'll lock the front door through"), en


# ------------------------------------------------------------------ the 30-word bound of the warning form

NAMES_24 = ["Living room ceiling lamp", "Kitchen pendant over bar", "Lamp", "Big lamp 2",
            "Garage side door opener", "Upstairs hall nightlight", "مصباح غرفة الجلوس الكبير", "ضوء المطبخ 2",
            "a b c d e f g h i j k l", "Supercalifragilisticexpi"]
CALLS = [
    ("turn_on", {"entity_id": ["light.a", "lock.front_door"], "area_id": "living"}),
    ("turn_off", {"entity_id": ["light.a", "light.b", "lock.front_door", "switch.x"], "floor_id": "up"}),
    ("toggle", {"entity_id": ["switch.x", "cover.garage", "light.b"], "label_id": "z"}),
    ("toggle", {"entity_id": ["cover.garage", "light.a", "light.b", "switch.x", "fan.c"]}),
    ("light_turn_on_with_transition", {"entity_id": ["light.a", "light.b", "lock.front_door"], "label_id": "x"}),
    ("call_service", {"domain": "lock", "service": "set", "entity_id": "lock.front_door", "data": {"locked": False}}),
    ("set_cover_position", {"entity_id": ["cover.garage", "light.a", "light.b", "switch.x"], "position": 40}),
    ("turn_on", {"entity_id": ["script.s", "light.a", "light.b", "switch.x"]}),
    ("turn_on", {"entity_id": ["scene.away", "light.a", "light.b", "switch.x"], "device_id": "d1"}),
    ("HassTurnOn", {"name": "Living room ceiling lamp", "area": "Living room ceiling lamp"}),
    ("alarm_arm_away", {"entity_id": ["alarm_control_panel.h", "light.a", "light.b", "switch.x"]}),
    ("HassMediaSearchAndPlay", {"name": "media_player.t", "search_query": "Doorbell"}),
    ("turn_on", {"entity_id": ["light.living_room_ceil_lamp", "light.kitchen_pendant_bar", "lock.garage_side_door"],
                 "area_id": "x"}),
    ("toggle", {"entity_id": ["climate.upstairs_hall_unit_2", "switch.x", "fan.c", "light.b"]}),
]


def _table(name, lead=None):
    """Every row of the calls; with `lead` only that row has the name (and is in the area of that name), the others
    have short names of their own, so that no name is another row's; without it, every row has the same name."""
    rows = {"light.a": "comfort", "light.b": "comfort", "lock.front_door": "security", "switch.x": "comfort",
            "cover.garage": "security", "fan.c": "comfort", "script.s": "comfort", "scene.away": "comfort",
            "alarm_control_panel.h": "security", "media_player.t": "comfort"}
    return {e: {"class": c, "name": name if lead in (None, e) else f"Other {i}", "area": name}
            for i, (e, c) in enumerate(rows.items())}


def test_the_warning_form_is_at_most_30_words_for_names_up_to_24_characters():
    seen = {"en": 0, "ar": 0}
    for name in NAMES_24:
        assert len(name) <= 24, name
        for tool, args in CALLS:
            # fix round 1 (N8): every row of the call in turn has the name; when ALL rows have it, see the next test
            named = [e for e in _table(name) if e in str(args)] or ["light.a"]
            for lead in named:
                for lang in ("en", "ar"):
                    d, q = ask(_table(name, lead), tool, args, lang)
                    if q is None:
                        continue
                    if d.confirm_by == "phone":
                        if WARN[lang] in q:
                            seen[lang] += 1
                            assert words(q) <= 30, (words(q), name, tool, q)
                    assert words(q) <= 30, (words(q), name, tool, q)
    assert seen["en"] >= 200 and seen["ar"] >= 200, seen      # not vacuous (80 of each before fix round 1)


def test_only_a_colliding_name_takes_a_question_over_30_words():
    """N8, N11 and N15: every row of the table has the same name and the same room (the worst case, not a real home), so
    each is said whole and (unless a word of its kind already tells it apart) with its id, in the warning form too,
    and only such a question may be longer than 30 words.
    The cases are counted (fix round 2: more than the 11 of each language before it, when the id was left out)."""
    over = {"en": 0, "ar": 0}
    for name in NAMES_24:
        for tool, args in CALLS:
            for lang in ("en", "ar"):
                _d, q = ask(_table(name), tool, args, lang)
                if q is not None and words(q) > 30:
                    told = ("(id " if lang == "en" else "(معرّفه ") in q
                    short = CT.spoken_name(name)      # beside the id the short form will do (M7-2R03, house step fix round 1)
                    assert (name in q or (told and short in q)) and (told or short != name), (words(q), name, tool, q)
                    over[lang] += 1
    assert over == {"en": 29, "ar": 0}, over                # 57 and 15 before M7-2R03


def test_the_warning_form_names_no_account_and_the_named_form_keeps_it():
    table = {"lock.front_door": {"class": "security", "name": "Front door"}}
    _d, q = ask(table, "call_service", {"domain": "lock", "service": "set", "entity_id": "lock.front_door",
                                        "data": {"locked": False}}, "en")
    assert WARN["en"] in q and "through" not in q, q
    _d, q = ask(table, "unlock", {"entity_id": "lock.front_door"}, "en")
    assert q.startswith("I'll unlock the Front door through home assistant. "), q          # N14: no undo clause


@pytest.mark.parametrize("name", ["Big room lamp 12", "1 2 3 4 5 6 7 8 9 10 11", "a b c d e", "Upstairs hall wide panel"])
@pytest.mark.parametrize("tool,args", [
    ("call_service", {"domain": "homeassistant", "service": "toggle", "area_id": "x",
                      "target": {"entity_id": ["alarm_control_panel.l24", "light.x", "light.y"]}}),
    ("toggle", {"entity_id": ["alarm_control_panel.l24", "light.x"], "area_id": "x"}),
    ("toggle", {"entity_id": ["alarm_control_panel.l24", "light.x"], "floor_id": "x"}),
])
def test_m7_104_the_added_word_alarm_stays_within_30_words(name, tool, args):
    table = {"alarm_control_panel.l24": {"class": "security", "name": name}, "light.x": {"class": "comfort", "name": "Hall"},
             "light.y": {"class": "comfort", "name": "Desk"}}
    for lang in ("en", "ar"):
        d, q = ask(table, tool, args, lang)
        assert d.confirm_by == "phone" and WARN[lang] in q and words(q) <= 30, (words(q), q)
    assert "alarm and other devices" in ask(table, tool, args, "en")[1]


def test_m7_104_a_lock_with_no_row_and_a_long_id_stays_within_30_words():
    for e in ("lock.a_b_c_d", "lock.big_side_hall_unit_2", "alarm_control_panel.a_b_c_d"):
        for lang in ("en", "ar"):
            _d, q = ask({}, "toggle", {"entity_id": [e, "light.x"], "area_id": "x"}, lang)
            assert WARN[lang] in q and words(q) <= 30, (words(q), q)


# ------------------------------------------------------------------ fix round 1, N8: the name said is one row's only

def _heard(text) -> str:
    """This test's own folding: letter case, spacing and punctuation are not heard."""
    return " ".join(re.sub(r"[\W_]+", " ", str(text).lower()).split())


COLLIDING = [
    # the reviewer's S-1 to S-3, then: two long names with one beginning, a number at the end, Arabic, mixed tables, a
    # word longer than 24 characters, another letter case and spacing
    ("switch.printer_b", {"switch.printer_a": "Office printer plug left", "switch.printer_b": "Office printer plug left side"}),
    ("lock.front_door_2", {"lock.main": "Front door lock", "lock.front_door_2": "Front door lock 2 garage side"}),
    ("light.kids_lamp_a", {"light.kids_lamp_a": "Kids room lamp by bed", "light.kids_lamp_b": "Kids room lamp"}),
    ("switch.a", {"switch.a": "Big living room ceiling light", "switch.b": "Big living room ceiling fan"}),
    ("switch.a", {"switch.a": "Big living room ceiling light 2", "switch.b": "Big living room floor light 2"}),
    ("switch.a", {"switch.a": "Big living room ceiling light 2", "switch.b": "Big living room 2"}),
    ("lock.a", {"lock.a": "قفل باب المدخل الرئيسي الكبير", "lock.b": "قفل باب المدخل الرئيسي"}),
    ("lock.a", {"lock.a": "قفل باب المدخل الخلفي للمبنى 2", "lock.b": "قفل باب المدخل 2"}),
    ("lock.a", {"lock.a": "Main باب المدخل من جهة الشارع", "lock.b": "main باب المدخل من جهة"}),
    ("switch.a", {"switch.a": "Supercalifragilisticexpialidocious plug", "switch.b": "Supercalifragilisticexpiration"}),
    ("switch.a", {"switch.a": "Office printer plug left side", "switch.b": "OFFICE  printer-plug LEFT"}),
]


@pytest.mark.parametrize("entity,names", COLLIDING, ids=[f"{i}" for i in range(len(COLLIDING))])
@pytest.mark.parametrize("tool", ["turn_on", "turn_off", "toggle", "lock", "unlock", "weird_tool_name"])
def test_n8_a_colliding_name_is_said_whole_and_shown_whole(entity, names, tool):
    table = {e: {"class": "security", "name": n} for e, n in names.items()}
    whole = names[entity]
    assert CT.spoken_name(whole) != whole                        # it would be shortened
    for lang in ("en", "ar"):
        d, q = ask(table, tool, {"entity_id": entity}, lang)
        assert whole in q, (d.confirm_by, q)
        phone = CT.confirm_phone_text(R(HA + tool, {"entity_id": entity}, d.reason, "owner", d.confirm_by), q, lang,
                                      names=table)
        assert phone.startswith(q) and CT.t("phone_device", lang, entity=entity, name=whole) in phone, phone
    alone = {entity: table[entity]}                              # with no other row the short form is said
    assert CT.spoken_name(whole) in ask(alone, tool, {"entity_id": entity}, "en")[1]
    assert whole not in ask(alone, tool, {"entity_id": entity}, "en")[1]


def test_n8_an_alias_and_a_row_with_no_name_count_too():
    long = "Office printer plug left side"
    for other in ({"switch.a": {"class": "comfort", "name": "Desk", "aliases": ["Office printer plug left"]}},
                  {"switch.office_printer_plug_left": {"class": "comfort"}}):
        q = ask({"switch.b": {"class": "security", "name": long}, **other}, "turn_off", {"entity_id": "switch.b"}, "en")[1]
        assert q.startswith(f"I'll turn off the {long} through"), q


def test_n8_a_device_with_no_row_is_not_named_like_a_row():
    table = {"lock.main": {"class": "security", "name": "Front door"}}
    for lang in ("en", "ar"):
        _d, q = ask(table, "lock", {"entity_id": "lock.front_door"}, lang)
        assert "lock front door)" in q, q
        _d, q = ask(table, "lock", {"entity_id": "lock.main"}, lang)
        assert "lock main" not in q, q


def test_n8_two_rows_with_one_name_are_told_apart_by_the_entity_id():
    table = {"switch.a": {"class": "security", "name": "Heater"}, "switch.b": {"class": "security", "name": "heater"},
             "camera.hall": {"class": "security", "name": "Hall"}, "switch.c": {"class": "security", "name": "Hall camera"}}
    for e, en in (("switch.a", "the Heater (id switch a)"), ("switch.b", "the heater (id switch b)")):
        d, q = ask(table, "turn_off", {"entity_id": e}, "en")
        assert d.confirm_by == "crown_or_phone" and q.startswith(f"I'll turn off {en} through"), q
        _d, q = ask(table, "turn_off", {"entity_id": e}, "ar")
        assert f"(معرّفه switch {e[-1]})" in q, q
        # by name: both are reached, the phone lists both with their ids
        d, q = ask(table, "turn_off", {"name": "Heater"}, "en")
        phone = CT.confirm_phone_text(R(HA + "turn_off", {"name": "Heater"}, d.reason, "owner", d.confirm_by), q, "en",
                                      names=table)
        assert "Device switch.a: Heater" in phone and "Device switch.b: heater" in phone, phone
    # the word the question adds can make the name another row's: "the Hall camera"
    _d, q = ask(table, "turn_off", {"entity_id": "camera.hall"}, "en")
    assert "the Hall camera (id camera hall)" in q, q


# ------------------------------------------------------------------ fix round 2, N15: two devices with one name

def _twins(name="Heater", other=None, rooms=(None, None), domain="switch"):
    out = {}
    for x, nm, room in (("a", name, rooms[0]), ("b", other or name, rooms[1])):
        out[f"{domain}.{x}"] = {"class": "security", "name": nm, **({"area": room} if room else {})}
    return out


def test_n15_the_room_tells_two_devices_of_one_name_apart():
    table = _twins(rooms=("Bedroom", "Study"), other="HEATER")
    for e, room in (("switch.a", "Bedroom"), ("switch.b", "Study")):
        for tool in ("turn_off", "weird_tool_name"):                      # a crown question and the warning
            d, en = ask(table, tool, {"entity_id": e}, "en")
            _d, ar = ask(table, tool, {"entity_id": e}, "ar")
            assert f"the {table[e]['name']} in {room}" in en and "(id " not in en, en
            assert f"«{table[e]['name']}» في «{room}»" in ar and "معرّفه" not in ar, ar
            phone = CT.confirm_phone_text(R(HA + tool, {"entity_id": e}, d.reason, "owner", d.confirm_by), en, "en",
                                          names=table)
            assert f"Device {e}: {table[e]['name']}" in phone, phone
    q = ask({"switch.a": table["switch.a"]}, "turn_off", {"entity_id": "switch.a"}, "en")[1]
    assert "Bedroom" not in q, q                                          # one device of that name: no room is said


@pytest.mark.parametrize("rooms,why", [
    ((None, None), "no room is recorded"), (("Bedroom", None), "the other one may be there too"),
    ((None, "Study"), "its own room is not recorded"), (("Bedroom", "bed-room "), "another room (two words): the room does"),
    (("Bedroom", " BEDROOM"), "the same room"), (("Room 2", "Room ٢"), "the same room, other digits"),
])
def test_n15_the_id_is_said_when_the_room_does_not_tell_them_apart(rooms, why):
    q = ask(_twins(rooms=rooms), "turn_off", {"entity_id": "switch.a"}, "en")[1]
    if "bed-room " in rooms:
        assert "the Heater in Bedroom" in q, (why, q)
    else:
        assert "the Heater (id switch a)" in q, (why, q)


def test_n15_a_third_device_and_a_name_that_holds_the_room():
    three = {**_twins(rooms=("Bedroom", "Study")), "switch.c": {"class": "security", "name": "heater", "area": "Bedroom"}}
    assert "the Heater (id switch a)" in ask(three, "turn_off", {"entity_id": "switch.a"}, "en")[1]
    assert "the Heater in Study" in ask(three, "turn_off", {"entity_id": "switch.b"}, "en")[1]
    for nm in ("Heater in Bedroom", "heater in bedroom left"):            # "<name> in <room>" would point at this row
        table = {**_twins(rooms=("Bedroom", "Study")), "switch.c": {"class": "security", "name": nm}}
        assert "the Heater (id switch a)" in ask(table, "turn_off", {"entity_id": "switch.a"}, "en")[1]


@pytest.mark.parametrize("rooms", [(None, None), ("Heavy side garage room", "Upstairs landing")])
def test_n15_the_part_that_tells_them_apart_is_never_dropped_for_length(rooms):
    """The warning form of a long name, with more devices: over 30 words, and the part is there."""
    base = {f"lock.{x}_side_gate_new": r for x, r in (("front", rooms[0]), ("back", rooms[1]))}
    table = {e: {"class": "security", "name": "Heavy garage side door lock", **({"area": r} if r else {})}
             for e, r in base.items()}
    over = 0
    for tool, args in (("weird_tool_name", {}), ("toggle", {"area_id": "x"})):
        for e, room in base.items():
            for lang in ("en", "ar"):
                d, q = ask(table, tool, {"entity_id": e, **args}, lang)
                assert d.confirm_by == "phone" and WARN[lang] in q, q
                part = room if room else e.replace(".", " ").replace("_", " ")
                assert part in q, (part, q)
                over += words(q) > 30
    assert over, "not vacuous"


def test_n15_arabic_and_latin_digits_are_one_name():
    for two in ("Lamp ٢", "lamp ۲"):
        table = _twins("Lamp 2", two)
        for e in table:
            q = ask(table, "turn_off", {"entity_id": e}, "en")[1]
            assert f"(id switch {e[-1]})" in q, q
    # a short form that differs only in its digits from another row's name is another row's
    long = "Big living room ceiling light 2"
    q = ask({"switch.a": {"class": "security", "name": long}, "switch.b": {"class": "security", "name": "Big living room ٢"}},
            "turn_off", {"entity_id": "switch.a"}, "en")[1]
    assert long in q, q


def test_n8_an_area_is_shortened_only_when_it_is_no_other_area():
    long, short = "Big upstairs guest room east wing", "Big upstairs guest room"
    assert CT.spoken_name(long) == short
    one = {"light.a": {"class": "comfort", "name": "A", "area": long}}
    two = {**one, "light.b": {"class": "comfort", "name": "B", "area": short}}
    for lang in ("en", "ar"):
        args = {"area": long}
        assert long not in ask(one, "turn_off", args, lang)[1]
        assert long in ask(two, "turn_off", args, lang)[1]


def test_n8_seeded_tables_the_name_said_is_never_another_rows():
    """600 seeded tables of close names in English, Arabic and both: the name in every question is no other row's name
    and no beginning of one, unless the row's whole name was said."""
    import random
    rnd = random.Random(7101)
    en = ["Office", "printer", "plug", "left", "side", "Kids", "room", "lamp", "by", "bed", "2", "3", "door"]
    ar = ["مصباح", "غرفة", "النوم", "الكبيرة", "اليسار", "2", "3", "باب", "المدخل"]
    whole_said = short_said = 0
    for k in range(600):
        pool = (en, ar, en + ar)[k % 3]
        base = [rnd.choice(pool) for _ in range(rnd.randint(2, 5))]
        table, seen = {}, set()
        for i in range(rnd.randint(2, 6)):
            nm = " ".join(base[:rnd.randint(1, len(base))] + [rnd.choice(pool) for _ in range(rnd.randint(0, 4))])
            if _heard(nm) in seen:
                continue                                         # two rows with one name: the test above
            seen.add(_heard(nm))
            table[f"switch.s{i}"] = {"class": "security", "name": nm}
        for e, row in table.items():
            for lang in ("en", "ar"):
                q = ask(table, "turn_on", {"entity_id": e}, lang)[1]
                if row["name"] in q:
                    whole_said += 1
                    continue
                m = re.search(r"I'll turn on the (.*?)(?: through|;)" if lang == "en" else r"سأشغّل «?(.*?)»?(?: عبر|،)", q)
                said = _heard(m.group(1))
                short_said += 1
                assert said == _heard(CT.spoken_name(row["name"])), q
                for o, other in table.items():
                    if o != e:
                        for name in (other["name"], CT.spoken_name(other["name"])):
                            assert not (_heard(name) + " ").startswith(said + " "), (q, row["name"], name)
    assert whole_said >= 1500 and short_said >= 300, (whole_said, short_said)


# ------------------------------------------------------------------ fix round 1, M7-108: the Arabic pronoun

@pytest.mark.parametrize("entity,one,two,many", [
    ("lock.a", "أو أفتح قفله", "أو أفتح قفليهما", "أو أفتح أقفالها"),
    ("cover.a", "أو أغلقه", "أو أغلقهما", "أو أغلقها"),
    ("alarm_control_panel.a", "أو أوقفه", "أو أوقفهما", "أو أوقفها"),
])
def test_m7_108_the_arabic_pronoun_agrees_with_the_number_of_devices(entity, one, two, many):
    for args, want in (({"entity_id": entity}, one), ({"entity_id": [entity, "light.b"]}, two),
                       ({"entity_id": [entity, "light.b", "light.c"]}, many),
                       ({"entity_id": entity, "area_id": "x"}, many)):
        table = {entity: {"class": "security", "name": "One"}, "light.b": {"class": "comfort", "name": "Two"},
                 "light.c": {"class": "comfort", "name": "Three"}}
        q = ask(table, "toggle", args, "ar")[1]
        assert re.search(want + r"(?!\w)", q), (want, q)
