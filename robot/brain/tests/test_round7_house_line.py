"""Round 7, decision 17 (U3-06, U3-07, U3-08 of the round 7 map): the [house] line and the guest's sentences, in the
brain's line and in the character text together.

(1) The owner's line says that a device not on the list can still be asked for (the robot asks the owner first, with
    a crown hold or the phone); a guest's line says nothing of the kind.
(2) The guests-off line gives the sentence that fits what is asked: the guests-off sentence for lights, heating, music
    or blinds, the security sentence (without its offer of the lights) for locks, alarms, doors, the garage or
    cameras. Neither the line nor the character hints that the owner can open a lock, an alarm, a door or a camera
    to a guest.
(3) A guest who asks for the device list hears the comfort-list sentence (the devices they may switch, or the
    guests-off sentence), not the lock words. The decision (deny) and the rule are unchanged.
The line's cap (1500 characters, the whole line) and its cache rules (keyed by table, role, switch, owner name)
stay."""
import copy
import re
from pathlib import Path

import pytest

from risha_brain.app import house_line as H
from risha_brain import policy as P

from test_round6_house import HA, OWNER_ROWS, listed, make

ROBOT = Path(__file__).resolve().parent.parent.parent
PROMPT = ROBOT / "persona" / "system_prompt.md"
BUNDLE = ROBOT / "persona" / "evals" / "round4" / "bundles" / "B_tuned" / "system_prompt.md"
LIST_CALLS = [("list_entities", {}), ("GetLiveContext", {}), ("get_states", {}), ("list_entities", {"domain": "light"})]
HINTS = re.compile(r"(turn (that|it) on|set-up page|unlock (it|that) for you|ask (the owner|omar) to (open|unlock))",
                   re.I)


def test_owner_line_says_a_device_not_listed_can_still_be_asked_for():
    for table in (None, {}, {"lock.x": {"class": "security"}},
                  {f"light.lamp_{i:03d}": {"class": "comfort"} for i in range(145)}):
        line = H.build_house_line(make("owner", table=table), True)
        assert line.endswith(H.LINE_OWNER_MORE), line
        assert len(line) <= H.MAX_CHARS
    assert "asks the owner first" in H.LINE_OWNER_MORE and "crown" in H.LINE_OWNER_MORE
    assert listed(H.build_house_line(make("owner"))) == OWNER_ROWS


def test_guest_lines_say_nothing_of_other_devices():
    for p in (make("guest", True), make("guest", False), make("guest", True, table={"lock.x": {"class": "security"}})):
        assert H.LINE_OWNER_MORE not in H.build_house_line(p, True)


def test_the_cap_counts_the_whole_line_with_the_owner_sentence():
    """30 rows whose list alone fits in 1500 characters but not with the owner's sentence: the count form."""
    table = {f"light.room_{i:02d}": {"class": "comfort", "name": f"Lamp {i:02d} " + "x" * 19} for i in range(30)}
    owner, guest = make("owner", table=table), make("guest", True, table=table)
    g = H.build_house_line(guest)
    rows_only = H.LINE_LIST.format(rows="; ".join(H._row_text(e, n) for e, n in H.usable_rows(owner)))
    assert len(rows_only) <= H.MAX_CHARS < len(rows_only) + len(H.LINE_OWNER_MORE), len(rows_only)
    assert g == rows_only                                       # the guest's line is the list
    o = H.build_house_line(owner)
    assert o == H.LINE_COUNT.format(n=30) + H.LINE_OWNER_MORE and len(o) <= H.MAX_CHARS


def test_guests_off_line_gives_the_sentence_that_fits_and_no_hint_for_locks():
    p = make("guest", False)
    line = H.build_house_line(p)
    comfort_part, security_part = line.split("; for locks, alarms, doors, the garage or cameras, if asked, say: ")
    assert P.HOUSE_LINE_GUESTS_OFF.format(Owner="Omar") in comfort_part and "lights, heating, music or blinds" in \
        comfort_part
    assert security_part == '"' + H.security_sentence_guests_off(p) + '"'
    assert H.security_sentence_guests_off(p) == ("That's a security device. Locks, alarms, the garage and cameras are "
                                                 "only for Omar, from their phone.")
    assert not HINTS.search(security_part) and "I can do" not in security_part
    assert not re.search(r"\b[a-z_]+\.[a-z0-9_]+\b", line)            # no entity id at all
    # the security sentence is the spec's, cut before its offer of the lights
    assert P.HOUSE_LINE_SECURITY.format(owner="Omar").startswith(H.security_sentence_guests_off(p))


def test_cache_key_is_unchanged():
    p = make("guest", False)
    hl = H.HouseLine()
    first = hl.line(p)
    assert hl.line(p) is first
    p.guest_house_allowed = True
    assert hl.line(p) != first


@pytest.mark.parametrize("tool,args", LIST_CALLS)
def test_a_guests_device_list_call_hears_the_comfort_list(tool, args):
    on, off, owner = make("guest", True), make("guest", False), make("owner")
    d = on.decide(HA + tool, copy.deepcopy(args))
    assert d.behavior == "deny" and d.rule == "house_unclassed"
    assert d.reason == H.house_devices_result(on, {})[0] and d.reason.startswith("Devices you may switch: ")
    assert "lock" not in d.reason.lower() and "I treat it" not in d.reason
    d = off.decide(HA + tool, copy.deepcopy(args))
    assert d.behavior == "deny" and d.rule == "house_unclassed" and d.reason == P.HOUSE_LINE_GUESTS_OFF.format(
        Owner="Omar")
    d = owner.decide(HA + tool, copy.deepcopy(args))                # the owner's list call is unchanged: it asks
    assert d.behavior == "ask"


def test_an_empty_list_for_a_guest():
    g = make("guest", True, table={"lock.x": {"class": "security"}})
    d = g.decide(HA + "list_entities", {})
    assert d.behavior == "deny" and d.reason == P.GUEST_LIST_NONE


@pytest.mark.parametrize("tool,args,rule", [
    ("get_states", {"entity_id": "light.attic_zz"}, "house_unclassed"),      # one device with no row: as before
    ("list_entities", {"domain": "lock"}, "house_owner_only"),               # the locks: the security sentence
    ("list_entities", {"area": "Kitchen"}, "house_unclassed"),               # an area: as before
    ("turn_on", {"entity_id": "light.attic_zz"}, "house_unclassed"),
    ("lock_unlock", {"entity_id": "lock.front_door"}, "house_owner_only"),
])
def test_other_refused_calls_keep_their_sentences(tool, args, rule):
    for sw in (True, False):
        g = make("guest", sw)
        d = g.decide(HA + tool, copy.deepcopy(args))
        want = P.HOUSE_LINE_SECURITY if rule == "house_owner_only" else P.HOUSE_LINE_UNCLASSED
        assert d.behavior == "deny" and d.rule == rule and d.reason == want.format(owner="Omar", Owner="Omar"), (
            tool, args, sw, d)


def test_an_area_read_is_not_the_device_list(monkeypatch):
    """Fix round 1 (M7-106): a read by area is no device list, for every tool and for an area the table does not know.
    The reading marks an area call as unresolved too, so either mark alone must be enough: each is checked alone."""
    on = make("guest", True)
    comfort_list = H.house_devices_result(on, {})[0]
    for tool in ("list_entities", "get_states", "get_state"):
        for args in ({"area": "Kitchen"}, {"area": "Nowhere"}, {"room": "Kitchen"}, {"target": {"area": "Kitchen"}}):
            assert not on.is_device_list_call(HA + tool, copy.deepcopy(args)), (tool, args)
            d = on.decide(HA + tool, copy.deepcopy(args))
            assert d.behavior == "deny" and d.reason != comfort_list, (tool, args, d)
    for marks in ({"areas": ["kitchen"]}, {"unresolved": True}):
        monkeypatch.setattr(P.house_rule, "read_call", lambda *a, **k: P.house_rule.Reading(op="read", **marks))
        assert not on.is_device_list_call(HA + "get_states", {}), marks
    monkeypatch.setattr(P.house_rule, "read_call", lambda *a, **k: P.house_rule.Reading(op="read"))
    assert on.is_device_list_call(HA + "get_states", {})


def test_the_character_text_never_hints_that_the_owner_opens_locks_to_guests():
    text = PROMPT.read_text(encoding="utf-8")
    assert BUNDLE.read_text(encoding="utf-8") == text                # the two copies stay identical
    assert "these open only while the owner unlocks them" not in text
    assert "Locks, alarms, doors and house cameras are never opened for a guest" in text
    assert "say the one of its sentences that fits what they asked" in text
    assert "a device it does not list can still be called by its entity id; the robot asks the owner first" in text
    assert 'if not confirmed, say "Not sent." (or "Not done.") and nothing more' in text
    skill = (ROBOT / "persona" / "skills" / "home-control" / "SKILL.md").read_text(encoding="utf-8")
    assert "Risha never disarms an alarm or unlocks a door for a guest" in skill
