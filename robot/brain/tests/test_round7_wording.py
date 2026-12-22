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
        assert en.startswith("I'll turn on the Front door through home assistant; it can be undone."), en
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
    ("HassSetPosition", {"entity_id": ["cover.garage", "light.a", "light.b", "switch.x"], "position": 40}),
    ("turn_on", {"entity_id": ["script.s", "light.a", "light.b", "switch.x"]}),
    ("turn_on", {"entity_id": ["scene.away", "light.a", "light.b", "switch.x"], "device_id": "d1"}),
    ("HassTurnOn", {"name": "Living room ceiling lamp", "area": "Living room ceiling lamp"}),
    ("alarm_arm_away", {"entity_id": ["alarm_control_panel.h", "light.a", "light.b", "switch.x"]}),
    ("HassMediaSearchAndPlay", {"entity_id": "media_player.t", "search_query": "Doorbell"}),
    ("turn_on", {"entity_id": ["light.living_room_ceil_lamp", "light.kitchen_pendant_bar", "lock.garage_side_door"],
                 "area_id": "x"}),
    ("toggle", {"entity_id": ["climate.upstairs_hall_unit_2", "switch.x", "fan.c", "light.b"]}),
]


def _table(name):
    rows = {"light.a": "comfort", "light.b": "comfort", "lock.front_door": "security", "switch.x": "comfort",
            "cover.garage": "security", "fan.c": "comfort", "script.s": "comfort", "scene.away": "comfort",
            "alarm_control_panel.h": "security", "media_player.t": "comfort"}
    return {e: {"class": c, "name": name, "area": name} for e, c in rows.items()}


def test_the_warning_form_is_at_most_30_words_for_names_up_to_24_characters():
    seen = {"en": 0, "ar": 0}
    for name in NAMES_24:
        assert len(name) <= 24, name
        for tool, args in CALLS:
            for lang in ("en", "ar"):
                d, q = ask(_table(name), tool, args, lang)
                if q is None:
                    continue
                if d.confirm_by == "phone":
                    if WARN[lang] in q:
                        seen[lang] += 1
                        assert words(q) <= 30, (words(q), name, tool, q)
                assert words(q) <= 30, (words(q), name, tool, q)
    assert seen["en"] >= 80 and seen["ar"] >= 80, seen      # not vacuous


def test_the_warning_form_names_no_account_and_the_named_form_keeps_it():
    table = {"lock.front_door": {"class": "security", "name": "Front door"}}
    _d, q = ask(table, "call_service", {"domain": "lock", "service": "set", "entity_id": "lock.front_door",
                                        "data": {"locked": False}}, "en")
    assert WARN["en"] in q and "through" not in q, q
    _d, q = ask(table, "unlock", {"entity_id": "lock.front_door"}, "en")
    assert q.startswith("I'll unlock the Front door through home assistant; it can be undone."), q
