"""Round 6, fix round 5 (house commands): the fifth review's findings V08 to V15 (design/rev-c/round6/CHECK-MIND-6.md,
"Fifth review") and the lead's wording invariant H6 (the round's LEAD-DECISIONS for fix round 5).

H5 stays: the brain acts on a house call only as far as it can read all of it. This round:
- V08: the house system lower-cases every entity id it is given, so an id in capitals, in mixed case or padded reaches
  the same device as the lower-case id. The policy and the reading must agree: ONE reader. Every combination below is
  decided exactly as its lower-case twin.
- V09 and H6: when the decision for a house call is the paired phone, the spoken question has one of two forms (the
  named strict form, proved by the test's own reading below; or the warning form), or one of the two stated
  exceptions (a comfort-domain intent by room; a provable read). When the decision is the crown hold, the question
  names the safe verb the reading proved. Asserted for EVERY combination built here, in English and in Arabic.
- V10, V11: a camera system's recordings, image entities and the image proxy are a camera's picture; a media source or
  an address the brain cannot place (an unknown media source, an address on the home network, another scheme) is
  unreadable. Media from the closed list of plain sources and public addresses stays comfort.
- V12: a named tool with a service field that names another service is unreadable.
- V13: the house system's own assistant read tools are reads (the paired phone, because they read every device, the
  cameras included; "it changes nothing"; never the unlock warning).
- V15: a tool is known only by its exact name; plants Q12 (rows not required) and Q14 (the template check) are caught.

The closed lists of this test are stated ONCE, as data, here, independently of the code.
"""
import copy
import random
import warnings

import pytest

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")

from risha_brain import house_rule  # noqa: E402
from risha_brain.app import session as S  # noqa: E402
from risha_brain.policy import ConfirmRequest as R  # noqa: E402

from test_round6_house import HA, make  # noqa: E402
from test_round6_housefix4 import COMFORT_CALLS, TABLE  # noqa: E402

UNDOABLE = {"en": "it can be undone", "ar": "ويمكن التراجع"}
NOT_UNDOABLE = {"en": "it can't be undone", "ar": "ولا يمكن التراجع"}      # (the warning's own words are others)
WARN = {"en": "may unlock, disarm or open", "ar": "وقد يفتح ذلك"}   # round 7 wording pass
NOTHING = {"en": "it changes nothing", "ar": "ولن يتغيّر شيء"}
K = "light.kitchen"

# ------------------------------------------------------------------ the closed lists of this test, stated once

# H1, the crown list: (the device's domain, what the call does) pairs a crown hold may approve. A read of a device that
# is not a camera, and a plain switch of a row that is security only for its domain (rule (e)), are on it too.
ARMED = ("armed_away", "armed_home", "armed_night", "armed_vacation", "armed_custom_bypass")
CROWN = {
    "lock": {"lock", "on", ("state", "locked")},
    "alarm_control_panel": {"arm"} | {("state", s) for s in ARMED},
    "cover": {"close", "off", ("state", "closed"), ("position", 0)},
    "valve": {"close", "off", ("state", "closed"), ("position", 0)},
    "switch": {"on", "off", "toggle"},
}
# H6 (a): what a call does to a device of each domain when it is one of the verbs the named strict form may say.
# effect name -> the opening of the English and of the Arabic question that says it (one of each list).
STRICT_EFFECTS = {
    "unlock": {"lock": {"unlock", "open", "off", ("state", "unlocked")}},
    "disarm": {"alarm_control_panel": {"disarm", "off", ("state", "disarmed")}},
    "open": {"cover": {"open", "on", ("position", 100), ("state", "open")},
             "valve": {"open", "on", ("position", 100), ("state", "open")}},
    "toggle_lock": {"lock": {"toggle"}},
    "toggle_alarm": {"alarm_control_panel": {"toggle"}},
    "toggle_cover": {"cover": {"toggle"}, "valve": {"toggle"}},
    "camera_off": {"camera": {"off"}},
    "show": {"camera": {"view", "read"}},
}
# Rule (e) of H1: domains none of the named ones (not a lock, alarm panel, camera, siren, valve, cover, scene or script),
# whose plain switch on, off or toggle a crown hold may approve on a row that is security only for its class
PLAIN_SWITCH_DOMAINS = ("switch", "light", "fan", "input_boolean", "media_player", "climate", "humidifier", "remote")
STRICT_RANK = ("unlock", "disarm", "open", "toggle_lock", "toggle_alarm", "toggle_cover", "camera_off", "show")
OPENINGS = {
    "unlock": (("I'll unlock",), ("سأفتح قفل",)),
    "disarm": (("I'll disarm",), ("سأوقف الإنذار", "سأوقف إنذار")),
    "open": (("I'll open ",), ("سأفتح «", "سأفتح ")),
    "toggle_lock": (("I'll lock or unlock",), ("سأقفل",)),
    "toggle_alarm": (("I'll arm or disarm",), ("سأشغّل الإنذار", "سأشغّل إنذار")),
    "toggle_cover": (("I'll open or close",), ("سأفتح",)),
    "camera_off": (("I'll turn off",), ("سأطفئ الكاميرا", "سأطفئ كاميرا")),
    # fix round 6 (U04): the camera's snapshot is said as saving a picture from it
    "show": (("I'll show", "I'll save a picture from"), ("سأعرض", "سأحفظ صورة من")),
}
# H6 (2): the openings a crown question may have (the safe verbs: lock, arm, close, read, list, the plain switch)
CROWN_OPENINGS = {"en": ("I'll lock ", "I'll arm ", "I'll close ", "I'll read ", "I'll turn on ", "I'll turn off ",
                         "I'll switch ", "I'll toggle "),   # round 7: "toggle" (was "switch ... to its other state")
                  "ar": ("سأقفل ", "سأشغّل الإنذار ", "سأشغّل إنذار ", "سأغلق ", "سأقرأ ", "سأشغّل ", "سأطفئ ", "سأبدّل ")}

# Every row of the fixture table that is not comfort for the policy (security by domain, by class or by the owner)
SEC_ROWS = ["lock.front_door", "lock.back_door", "lock.side_door", "alarm_control_panel.house", "camera.porch",
            "camera.yard", "cover.garage", "cover.front_gate", "cover.patio_door", "cover.bedroom_window",
            "valve.main_water", "switch.porch_plug", "switch.relay_4", "switch.nvr_power", "scene.away",
            "scene.leave_home", "scene.leaving", "siren.hall", "light.porch_flood", "select.house_mode"]
# The services of each domain the shapes use, with what each does ("other": the test does not claim to know)
DOMAIN_SERVICES = {
    "lock": {"lock": "lock", "unlock": "unlock", "open": "open"},
    "alarm_control_panel": {"alarm_arm_away": "arm", "alarm_arm_night": "arm", "alarm_disarm": "disarm",
                            "alarm_trigger": "other"},
    "cover": {"open_cover": "open", "close_cover": "close", "stop_cover": "other", "toggle": "toggle"},
    "valve": {"open_valve": "open", "close_valve": "close", "toggle": "toggle"},
    "camera": {"snapshot": "view", "turn_off": "off", "turn_on": "on", "enable_motion_detection": "other"},
    "switch": {"turn_on": "on", "turn_off": "off", "toggle": "toggle"},
    "scene": {"turn_on": "on"},
    "siren": {"turn_on": "on", "turn_off": "off"},
    "light": {"turn_on": "on", "turn_off": "off"},
    "select": {"select_option": "other"},
}
NAMED_TOOLS = {"lock": "lock", "unlock": "unlock", "open_cover": "open", "close_cover": "close",
               "alarm_arm_away": "arm", "alarm_disarm": "disarm", "open_valve": "open", "close_valve": "close",
               "snapshot": "view", "get_state": "read", "frobnicate": "other", "HassTurnOn": "on",
               "HassTurnOff": "off", "TurnOn": "other"}
STATES = ("locked", "unlocked", "open", "closed", "armed_away", "disarmed", "on", "off", "LOCKED", "")
POSITIONS = (0, 1, 50, 99, 100, "50", None)


def shapes(e):
    """Every command shape this test builds for one device: (tool, args, what the call does)."""
    d = e.split(".", 1)[0]
    out = [("turn_on", {"entity_id": e}, "on"), ("turn_off", {"entity_id": e}, "off"),
           ("toggle", {"entity_id": e}, "toggle")]
    for a in ("on", "off", "toggle"):
        out.append(("entity_action", {"entity_id": e, "action": a}, a))
        out.append(("call_service", {"domain": "homeassistant", "service": f"turn_{a}" if a != "toggle" else "toggle",
                                     "entity_id": e}, a))
    for svc, m in DOMAIN_SERVICES.get(d, {}).items():
        out.append(("call_service", {"domain": d, "service": svc, "target": {"entity_id": e}}, m))
        out.append(("perform_action", {"action": f"{d}.{svc}", "target": {"entity_id": e}}, m))
    for tool, m in NAMED_TOOLS.items():
        out.append((tool, {"entity_id": e}, m))
    for v in STATES:
        out.append(("set_state", {"entity_id": e, "state": v}, ("state", v)))
    for v in POSITIONS:
        a = {"entity_id": e}
        if v is not None:
            a["position"] = v
        out.append(("set_cover_position", a, ("position", v) if isinstance(v, int) else "other"))
    return out


def domain_effect(e, meaning, comfort):
    """The test's own reading of what one call does to one device: a strict effect, "safe" (on the crown list),
    "known" (a known effect that is neither), or None (the test does not claim to know)."""
    d = e.split(".", 1)[0]
    if comfort:
        return "comfort"
    if meaning == "read" and d != "camera":
        return "safe"
    for eff in STRICT_RANK:
        if meaning in STRICT_EFFECTS[eff].get(d, set()):
            return eff
    if meaning in CROWN.get(d, set()):
        return "safe"
    if d == "switch" and meaning in ("on", "off", "toggle"):
        return "safe"
    if d in PLAIN_SWITCH_DOMAINS and meaning in ("on", "off", "toggle"):
        return "safe"                            # rule (e): a light, a fan ... the owner made security, switched
    if (d == "siren" and meaning in ("on", "off", "toggle")) or (d == "camera" and meaning == "on"):
        return "known"                           # a siren switched, a camera switched on: known, not on the crown list
    return None


MIXES = ("alone", "area", "area_id", "floor_id", "label_id", "domain_light", "device_class", "comfort_too",
         "security_too")


def mixed(tool, args, mix, e, other):
    """`args` with one mix added: a selector the brain cannot resolve, a domain or class of another kind, a second
    device (comfort, or not comfort of another kind). Returns (args, pure): pure when the reach is still only the named
    devices."""
    a = copy.deepcopy(args)
    tgt = a["target"] if isinstance(a.get("target"), dict) else a
    if mix == "alone":
        return a, True
    if mix == "area":
        tgt["area"] = (TABLE.get(e) or {}).get("area") or "Lounge"
        return a, False
    if mix in ("area_id", "floor_id", "label_id"):
        tgt[mix] = "x_" + mix
        return a, False
    if mix == "domain_light":
        a["domain"] = "light" if "domain" not in a else a["domain"]
        return a, "domain" in args or e.split(".", 1)[0] == "light"
    if mix == "device_class":
        tgt["device_class"] = "blind"
        return a, False
    ent = tgt.get("entity_id")
    tgt["entity_id"] = [ent, K if mix == "comfort_too" else other]
    return a, True


def check_question(owner, tool, args, meaning, devices, pure, d, problems, label):
    """H6 for one decided call. `devices`: every entity the call names."""
    effects = [(x, domain_effect(x, meaning, owner.entity_class(x) == "comfort")) for x in devices]
    sec = [(x, f) for x, f in effects if f != "comfort"]
    for lang in ("en", "ar"):
        q = S.confirm_question_text(R(HA + tool, copy.deepcopy(args), d.reason, "owner", d.confirm_by), lang,
                                    names=owner.house_table)
        warned = WARN[lang] in q
        # round 7, fix round 1 (N9): never "it can be undone" about a security kind or a target with no row
        # fix round 2 (N14): nor "it can't be undone", which is untrue of a locked door
        if sec and (UNDOABLE[lang] in q or NOT_UNDOABLE[lang] in q):
            problems.append((label, lang, "an undo sentence about a security kind", tool, args, q))
        if NOTHING[lang] in q and meaning != "read":
            problems.append((label, lang, "a write spoken as a read", tool, args, q))
        if d.confirm_by == "phone":
            if warned:
                continue
            if NOTHING[lang] in q and meaning == "read":
                continue                         # stated exception: a provable read
            known = pure and sec and all(f is not None for _, f in sec)
            strict = [f for _, f in sec if f in STRICT_RANK]
            lead = min(strict, key=STRICT_RANK.index) if strict else None
            ok = bool(known and lead) and any(q.startswith(p) for p in OPENINGS[lead][0 if lang == "en" else 1])
            if lead == "camera_off" and lang == "en":
                ok = ok and "camera" in q
            if not ok:
                problems.append((label, lang, "phone question neither named strict nor warning", tool, args, q,
                                 effects, pure))
        elif d.confirm_by == "crown_or_phone":
            if warned or not any(q.startswith(p) for p in CROWN_OPENINGS[lang]):
                problems.append((label, lang, "crown question does not name a safe verb", tool, args, q))
            if not pure or not all(f == "safe" for _, f in sec):
                problems.append((label, lang, "crown for a call off the closed list", tool, args, q, effects, pure))


def run_combination(owner, guest, tool, args, meaning, devices, pure, problems, label):
    d = owner.decide(HA + tool, copy.deepcopy(args))
    nonc = [x for x in devices if owner.entity_class(x) != "comfort"]
    if nonc and d.behavior == "allow":
        problems.append((label, "owner not asked for a call on a non-comfort device", tool, args, d.rule))
        return
    if d.behavior == "ask":
        check_question(owner, tool, args, meaning, devices, pure, d, problems, label)
    g = guest.decide(HA + tool, copy.deepcopy(args))
    if nonc and g.behavior != "deny":
        problems.append((label, "guest allowed", tool, args, g.rule))


def owner_guest():
    return make("owner", table=TABLE), make("guest", switch=True, table=TABLE)


def all_combinations():
    out = []
    for i, e in enumerate(SEC_ROWS):
        other = SEC_ROWS[(i + 7) % len(SEC_ROWS)]
        if other.split(".")[0] == e.split(".")[0]:
            other = SEC_ROWS[(i + 3) % len(SEC_ROWS)]
        for tool, args, meaning in shapes(e):
            for mix in MIXES:
                a, pure = mixed(tool, args, mix, e, other)
                devs = [e] + ([K] if mix == "comfort_too" else [other] if mix == "security_too" else [])
                out.append((tool, a, meaning, devs, pure, f"{e}/{mix}"))
    return out


# ------------------------------------------------------------------ H6: the matrix, every combination

def test_h6_matrix_every_phone_question_is_named_strict_or_warning():
    owner, guest = owner_guest()
    combos = all_combinations()
    assert len(combos) >= 8000, len(combos)
    problems = []
    for tool, a, meaning, devs, pure, label in combos:
        run_combination(owner, guest, tool, a, meaning, devs, pure, problems, label)
    assert not problems, (len(problems), problems[:5])


# Round 7, fix round 1 (N9, the review's M7-102): the target is a NAME. The rows of TABLE never decide these: the name
# is one the table lacks, or a security word stands in the call; the area forms name no device.
NO_ROW_NAMES = ("Bedroom TV", "Hall", "Attic heater", "تلفاز الغرفة")
SECURITY_TEXTS = ("front door camera", "doorbell", "Porch CCTV", "UniFi Protect porch", "garage", "كاميرا الباب",
                  "الباب الأمامي")          # fix round 2 (M7-1R05): only the Arabic security words catch this one
# Fix round 2 (N13): what the owner's table cannot resolve, by every key the house system selects devices with
UNSEEN_SELECTORS = [("device_id", "f00"), ("device_id", ["a", "b"]), ("device_ids", ["a"]), ("devices", ["a"]),
                    ("area_id", "kitchen"), ("area_ids", ["kitchen"]), ("areas", ["Kitchen"]),
                    ("preferred_area_id", "kitchen"), ("floor", "ground"), ("floors", ["ground"]), ("floor_id", "up"),
                    ("floor_ids", ["up"]), ("preferred_floor_id", "up"), ("label", "evening"), ("labels", ["evening"]),
                    ("label_id", "evening"), ("label_ids", ["evening"]), ("group", "all"), ("groups", ["g"]),
                    ("zone", "home"), ("zone_id", "home")]
COMFORT_TOOLS = [("HassLightSet", {"brightness": 40}), ("HassClimateSetTemperature", {"temperature": 21}),
                 ("HassMediaPause", {}), ("HassMediaNext", {}), ("HassSetVolume", {"volume_level": 40}),
                 ("HassTurnOn", {"domain": "light"}), ("HassTurnOff", {"domain": "media_player"}),
                 ("HassMediaSearchAndPlay", {"search_query": "jazz"}),
                 ("HassMediaSearchAndPlay", {"search_query": "jazz", "media_class": "video"})]


def named_shapes():
    """(tool, args, whether the mild form of the room exception is allowed)."""
    out = []
    for tool, extra in COMFORT_TOOLS:
        for n in NO_ROW_NAMES:
            out.append((tool, {"name": n, **extra}, False))
            out.append((tool, {"name": n, "area": "Kitchen", **extra}, False))
            out.append((tool, {"device": n, **extra}, False))
            out.append((tool, {"target": {"name": n}, **extra}, False))
        out.append((tool, {"area": "Driveway", **extra}, True))
        out.append((tool, {"area": "Garage door side", **extra}, False))
        out.append((tool, {"area": "Boat house", **extra}, False))        # no row is recorded there
        out.append((tool, {"area": ["Driveway", "Lounge"], **extra}, False))      # the question would say one of them
        for k, v in UNSEEN_SELECTORS:
            out.append((tool, {k: v, **extra}, False))
            out.append((tool, {"target": {k: v}, **extra}, False))
            out.append((tool, {"area": "Driveway", k: v, **extra}, False))
    for tool, args in (("set_temperature", {"temperature": 30}), ("select_source", {"source": "HDMI 3"}),
                       ("play_media", {"media_content_id": "Porch", "media_content_type": "video"})):
        for k, v in UNSEEN_SELECTORS:                   # the re-check's own shapes (M7-1R02)
            out.append((tool, {k: v, **args}, False))
            out.append((tool, {"target": {k: v}, **args}, False))
    for w in SECURITY_TEXTS:
        for mc in ({}, {"media_class": "video"}, {"media_class": "music"}):
            for target in ({"name": "Bedroom TV"}, {"area": "Kitchen"}, {"area": "Driveway"}, {}):
                out.append(("HassMediaSearchAndPlay", {**target, "search_query": w, **mc}, False))
    for tool in ("frobnicate", "HassListAddItem", "send_message", "do_the_thing"):
        for a in ({}, {"name": "Shopping"}, {"name": "Shopping", "item": "milk"}, {"message": "hello there"}):
            out.append((tool, a, False))
    return out


def test_h6_matrix_names_with_no_row_and_security_words():
    """Whenever the decision is the phone, the question is the named strict form or the warning; the mild form with "it
    can be undone" is left only for a comfort call by room that names no device and holds no security word."""
    owner, guest = owner_guest()
    n, mild, problems = 0, 0, []
    for tool, args, room in named_shapes():
        d = owner.decide(HA + tool, copy.deepcopy(args))
        assert guest.decide(HA + tool, copy.deepcopy(args)).behavior == "deny" or d.behavior == "allow"
        if d.behavior != "ask":
            continue
        for lang in ("en", "ar"):
            q = S.confirm_question_text(R(HA + tool, copy.deepcopy(args), d.reason, "owner", d.confirm_by), lang,
                                        names=owner.house_table)
            n += 1
            if not room and (UNDOABLE[lang] in q or NOT_UNDOABLE[lang] in q):
                problems.append((lang, "an undo sentence", tool, args, q))
            if d.confirm_by != "phone":
                continue
            if WARN[lang] in q:
                continue
            if room and UNDOABLE[lang] in q:
                mild += 1
                continue
            if NOTHING[lang] in q or any(q.startswith(p) for v in OPENINGS.values() for p in v[0 if lang == "en" else 1]):
                if UNDOABLE[lang] not in q:
                    continue
            problems.append((lang, tool, args, q))
    assert not problems, (len(problems), problems[:5])
    assert n >= 1300 and mild >= 8, (n, mild)                   # not vacuous, and the exception is still there


def test_h6_the_mild_form_is_left_for_one_room_of_the_table_or_for_nothing():
    """N13, both sides: a call by one room of the table, or that selects nothing, keeps the plain question."""
    owner, _ = owner_guest()
    for args in ({"area": "Driveway"}, {}):
        d = owner.decide(HA + "HassMediaPause", dict(args))
        assert d.confirm_by == "phone"
        for lang in ("en", "ar"):
            q = S.confirm_question_text(R(HA + "HassMediaPause", args, d.reason, "owner", d.confirm_by), lang,
                                        names=owner.house_table)
            assert UNDOABLE[lang] in q and WARN[lang] not in q, q


def test_n14_a_comfort_device_keeps_the_true_sentence_and_nothing_else_of_the_house_has_one():
    from risha_brain.app import confirm_text as CT
    names = {"light.a": {"class": "comfort", "name": "Desk"}, "switch.p": {"class": "security", "name": "Heater plug"}}
    for tool, args, by, undoable in (
            ("turn_on", {"entity_id": "light.a"}, "crown_or_phone", True),
            ("turn_off", {"entity_id": "switch.p"}, "crown_or_phone", False),
            ("turn_off", {"entity_id": "switch.no_row"}, "crown_or_phone", False),
            ("lock", {"entity_id": "lock.a"}, "crown_or_phone", False),
            ("unlock", {"entity_id": "lock.a"}, "phone", False),
            ("alarm_arm_away", {"entity_id": "alarm_control_panel.h"}, "crown_or_phone", False),
            ("close_cover", {"entity_id": "cover.garage"}, "crown_or_phone", False),
            ("open_valve", {"entity_id": "valve.v"}, "phone", False),
            ("snapshot", {"entity_id": "camera.c"}, "phone", False),
            ("play_media", {"entity_id": "media_player.t", "media_content_id": "rtsp://10.0.0.4/1"}, "phone", False)):
        for lang in ("en", "ar"):
            q = S.confirm_question_text(R(HA + tool, args, "r", "owner", by), lang, names=names)
            assert (UNDOABLE[lang] in q) is undoable and NOT_UNDOABLE[lang] not in q, q
            assert q.endswith(CT.answer_line(by, lang)) and "; ." not in q and ".." not in q, q


def test_h6_a_phone_call_the_reading_has_no_name_for_gets_the_warning(monkeypatch):
    """The last fallback of the question builder (no call of the matrix reaches it today): the reading gives no kind at
    all and the decision is the phone."""
    from risha_brain.app import confirm_text as CT
    monkeypatch.setattr(CT, "house_call", lambda *a, **k: None)
    for tool, args in (("frobnicate", {}), ("send_message", {"message": "hello there"})):
        for lang in ("en", "ar"):
            q = S.confirm_question_text(R(HA + tool, args, "r", "owner", "phone"), lang)
            assert WARN[lang] in q and len(q.split()) <= 30, q


def _case_variants(e):
    mixed_case = "".join(c.upper() if i % 2 else c for i, c in enumerate(e))
    return (e.upper(), e.title(), mixed_case, f"  {e.upper()} ")


def generated(seed=20261219, n=2400):
    """The seeded generator (no clock, no unseeded random): mixed calls of the matrix with one or two mixes and an id
    in another letter case, and comfort calls with a non-comfort device written in another case."""
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        e = rnd.choice(SEC_ROWS)
        other = rnd.choice([x for x in SEC_ROWS if x.split(".")[0] != e.split(".")[0]])
        tool, args, meaning = rnd.choice(shapes(e))
        a, pure = copy.deepcopy(args), True
        devs = [e]
        for mix in rnd.sample(MIXES, rnd.randint(1, 2)):
            a2, p2 = mixed(tool, a, mix, e, other)
            if mix in ("comfort_too", "security_too") and len(devs) > 1:
                continue
            a, pure = a2, pure and p2
            if mix == "comfort_too":
                devs.append(K)
            elif mix == "security_too":
                devs.append(other)
        if rnd.random() < 0.5:                   # V08: the same call with an id in another case
            tgt = a["target"] if isinstance(a.get("target"), dict) else a
            ids = tgt.get("entity_id")
            variant = rnd.choice(_case_variants(e))
            tgt["entity_id"] = ([variant if x == e else x for x in ids] if isinstance(ids, list)
                                else variant if ids == e else ids)
        out.append((tool, a, meaning, devs, pure, f"gen{i}"))
    return out


def test_h6_seeded_generator_mixed_calls():
    owner, guest = owner_guest()
    combos = generated()
    assert len(combos) >= 2000
    problems = []
    for tool, a, meaning, devs, pure, label in combos:
        run_combination(owner, guest, tool, a, meaning, devs, pure, problems, label)
    assert not problems, (len(problems), problems[:5])


def test_generator_repeats_exactly():
    assert repr(generated()) == repr(generated())
    assert repr(generated(seed=1, n=50)) != repr(generated(n=50))


# ------------------------------------------------------------------ V08: one reader, any letter case

def _comfort_entity_calls():
    return [(t, a) for t, a in COMFORT_CALLS if isinstance(a.get("entity_id"), str)]


def _decisions(owner, guest, tool, args):
    d = owner.decide(HA + tool, copy.deepcopy(args))
    g = guest.decide(HA + tool, copy.deepcopy(args))
    return (d.behavior, d.confirm_by, g.behavior, g.rule)


def test_v08_capital_ids_beside_every_comfort_call_decide_as_lower_case():
    owner, guest = owner_guest()
    problems, n = [], 0
    for tool, args in _comfort_entity_calls():
        for e in SEC_ROWS:
            lower = dict(args, entity_id=[args["entity_id"], e])
            want = _decisions(owner, guest, tool, lower)
            for v in _case_variants(e):
                for shape in (dict(args, entity_id=[args["entity_id"], v]),
                              dict(args, entity_id=f"{args['entity_id']}, {v}"),
                              dict(args, data={"entity_id": v}) if "data" not in args else None):
                    if shape is None:
                        continue
                    n += 1
                    got = _decisions(owner, guest, tool, shape)
                    if got[0] == "allow" or got[2] != "deny":
                        problems.append(("reached", tool, shape, got))
                    elif shape["entity_id"] != f"{args['entity_id']}, {v}" and "data" not in shape \
                            and got[:2] != want[:2]:
                        problems.append(("not as lower case", tool, shape, got, want))
    assert n >= 2000, n
    assert not problems, (len(problems), problems[:5])


@pytest.mark.parametrize("tool,args", [
    ("open_cover", {"entity_id": ["cover.study_shade", "COVER.FRONT_GATE"]}),
    ("set_cover_position", {"entity_id": ["cover.blinds", "Cover.Patio_Door"], "position": 100}),
    ("turn_on", {"entity_id": [K, "SCENE.AWAY"]}),                # the fixture's scene that sets the front door lock
    ("turn_on", {"entity_id": [K, "Scene.Leaving"]}),
    ("turn_on", {"entity_id": f"{K}, SCENE.AWAY"}),
    ("turn_on", {"entity_id": [K, "SWITCH.RELAY_4"]}),
    ("turn_off", {"entity_id": [K, "SWITCH.NVR_POWER"]}),
    ("turn_on", {"target": {"entity_id": [K, "SWITCH.RELAY_4"]}}),
    ("HassTurnOn", {"name": "Lounge lamp", "entity_id": "SWITCH.RELAY_4"}),
    ("entity_action", {"entity_id": K, "action": "on", "data": {"entity_id": "SWITCH.NVR_POWER"}}),
    ("turn_on", {"entity_id": [K, "FAN.BEDROOM"]}),               # a row with no class
    ("turn_on", {"entity_id": [K, "SWITCH.UNKNOWN_THING"]}),      # a device the table does not hold
])
def test_v08_review_shapes_are_never_comfort(tool, args):
    owner, guest = owner_guest()
    assert owner.decide(HA + tool, copy.deepcopy(args)).behavior == "ask"
    assert guest.decide(HA + tool, copy.deepcopy(args)).behavior == "deny"


def test_v08_policy_classes_every_device_the_reading_finds():
    owner, _ = owner_guest()
    klass, _why = owner.house_class(HA + "open_cover", {"entity_id": ["cover.study_shade", "COVER.FRONT_GATE"]})
    assert klass == "security"
    ents, _u, _a = owner._resolve_selectors({"entity_id": ["cover.study_shade", "COVER.FRONT_GATE"]})
    assert "cover.front_gate" in ents


@pytest.mark.parametrize("ident", ["LIGHT.KITCHEN", "Light.Kitchen", " light.kitchen "])
def test_v14_a_comfort_id_in_capitals_runs_as_lower_case(ident):
    owner, guest = owner_guest()
    assert owner.decide(HA + "turn_on", {"entity_id": ident}).behavior == "allow"
    assert guest.decide(HA + "turn_on", {"entity_id": ident}).behavior == "allow"


# ------------------------------------------------------------------ V09: a device named beside an area

V09_SHAPES = [
    ("turn_off", {"entity_id": "lock.front_door", "area": "Entrance", "domain": "light"}),
    ("turn_off", {"entity_id": "LOCK.FRONT_DOOR", "area": "Entrance", "domain": "light"}),
    ("HassTurnOff", {"name": "Front door lock", "area": "Entrance", "domain": "light"}),
    ("turn_on", {"entity_id": "cover.front_gate", "area": "Driveway", "domain": "light"}),
    ("HassTurnOn", {"area": "Driveway", "domain": "light", "entity_id": "COVER.FRONT_GATE"}),
    ("turn_off", {"entity_id": "lock.front_door", "area": "Lounge"}),
    ("turn_off", {"entity_id": ["lock.front_door", K], "room": "Lounge", "domain": "light"}),
    ("HassTurnOn", {"area": "Lounge", "domain": "climate", "entity_id": "valve.main_water"}),
    ("turn_off", {"entity_id": "camera.yard", "floor_id": "ground", "domain": "light"}),
    ("turn_off", {"entity_id": "alarm_control_panel.house", "label_id": "evening", "domain": "media_player"}),
]


@pytest.mark.parametrize("tool,args", V09_SHAPES)
def test_v09_a_named_security_device_beside_an_area_keeps_the_warning(tool, args):
    owner, guest = owner_guest()
    d = owner.decide(HA + tool, copy.deepcopy(args))
    assert d.behavior == "ask" and d.confirm_by == "phone", d
    for lang in ("en", "ar"):
        q = S.confirm_question_text(R(HA + tool, copy.deepcopy(args), d.reason, "owner", d.confirm_by), lang,
                                    names=owner.house_table)
        assert WARN[lang] in q, (lang, q)
        assert "every device in" not in q, q
    assert guest.decide(HA + tool, copy.deepcopy(args)).behavior == "deny"


def test_h6_the_room_intent_exception_stays_for_rooms_alone():
    """The lead's stated exception: a light intent by room, with no device named, is phone only because the area rule
    could not prove the room; it keeps its mild verb and the room, with no unlock warning."""
    owner, _ = owner_guest()
    args = {"area": "Driveway", "domain": "light"}
    d = owner.decide(HA + "HassTurnOn", copy.deepcopy(args))
    assert d.behavior == "ask" and d.confirm_by == "phone"
    q = S.confirm_question_text(R(HA + "HassTurnOn", args, d.reason, "owner", "phone"), "en", names=owner.house_table)
    assert q.startswith("I'll turn on every device in Driveway") and WARN["en"] not in q, q


# ------------------------------------------------------------------ V10, V11: camera pictures and addresses

TV = "media_player.lounge_tv"
CAMERA_CONTENT = ["media-source://frigate/frigate/event-search/clips", "media-source://nest/abc123/event",
                  "media-source://unifiprotect/x/event", "media-source://reolink/CAM|abc",
                  "media-source://netatmo/events/1", "media-source://motioneye/cam1/movies",
                  "media-source://image/image.front_door", "/api/image_proxy/image.front_door",
                  "image.front_door", "MEDIA-SOURCE://Frigate/clip", "media-source://camera/camera.porch"]
UNREADABLE_CONTENT = ["media-source://some_new_integration/clip", "media-source://dlna_dms/nas/video",
                      "http://192.168.1.20/cgi-bin/snapshot.cgi", "http://10.0.0.5/live.jpg",
                      "http://172.16.4.2/video.mp4", "http://127.0.0.1:8123/local/x.jpg", "http://[fe80::1]/cam",
                      "http://nvr.local/clip.mp4", "http://nvr/clip.mp4", "https://user:pw@cams.example.com/a.jpg",
                      "http://3232235796/snap.jpg", "http://0xC0A80114/snap.jpg", "http://cam.home.arpa/snap.jpg",
                      "srt://10.0.0.9:9000", "udp://239.0.0.1:1234", "ftp://files.example.com/clip.mp4",
                      "/api/frigate/notifications/abc/snapshot.jpg", "file:///config/www/snap.jpg",
                      # fix round 6 (H8, the lead's decision): no longer plain (they were in PLAIN_CONTENT)
                      "media-source://media_source/local/song.mp3", "https://stream.example-radio.com/live.mp3",
                      "https://8.8.8.8/stream.mp3", "/local/chime.mp3"]
PLAIN_CONTENT = ["spotify:playlist:evening", "media-source://radio_browser/abcd-1234",
                 "media-source://tts/cloud?message=hello"]


def _play(content):
    return {"entity_id": TV, "media_content_id": content, "media_content_type": "video"}


@pytest.mark.parametrize("content", CAMERA_CONTENT)
def test_v10_a_camera_systems_recording_is_viewing_a_camera(content):
    owner, guest = owner_guest()
    d = owner.decide(HA + "play_media", _play(content))
    assert d.behavior == "ask" and d.confirm_by == "phone", d
    q = S.confirm_question_text(R(HA + "play_media", _play(content), d.reason, "owner", "phone"), "en",
                                names=owner.house_table)
    assert q.startswith("I'll show a camera on the Lounge TV"), q
    g = guest.decide(HA + "play_media", _play(content))
    assert g.behavior == "deny" and g.rule == "house_owner_only", g


@pytest.mark.parametrize("content", UNREADABLE_CONTENT)
def test_v10_v11_a_source_or_address_the_brain_cannot_place_is_unclassed(content):
    owner, guest = owner_guest()
    d = owner.decide(HA + "play_media", _play(content))
    assert d.behavior == "ask" and d.confirm_by == "phone", d
    for lang in ("en", "ar"):
        q = S.confirm_question_text(R(HA + "play_media", _play(content), d.reason, "owner", "phone"), lang,
                                    names=owner.house_table)
        # fix round 6 (H8 (3)): a value with a camera word (nvr, cam, cams) is now a camera: its Arabic opening too
        assert WARN[lang] in q or q.startswith(("I'll show a camera", "سأعرض كاميرا")), q
    assert guest.decide(HA + "play_media", _play(content)).behavior == "deny"


@pytest.mark.parametrize("content", PLAIN_CONTENT)
def test_v10_plain_media_stays_comfort(content):
    owner, guest = owner_guest()
    assert owner.decide(HA + "play_media", _play(content)).behavior == "allow", content
    assert guest.decide(HA + "play_media", _play(content)).behavior == "allow", content


def test_v10_media_sources_are_a_closed_list_with_reasons():
    for src, (kind, why) in house_rule.MEDIA_SOURCES.items():
        assert kind in ("camera", "plain") and why, src
    for src in ("frigate", "nest", "unifiprotect", "reolink", "camera", "image"):
        assert house_rule.MEDIA_SOURCES[src][0] == "camera", src


# ------------------------------------------------------------------ V12: a named tool and its service field

@pytest.mark.parametrize("tool,args", [
    ("set_temperature", {"entity_id": "climate.lounge", "temperature": 21, "service": "set_hvac_mode"}),
    ("set_temperature", {"entity_id": "climate.lounge", "temperature": 21, "service": "climate.set_fan_mode"}),
    ("volume_set", {"entity_id": TV, "volume_level": 0.3, "service": "media_play"}),
    ("turn_on", {"entity_id": K, "service": "toggle"}),
    ("HassTurnOn", {"entity_id": K, "service": "turn_on"}),
    ("turn_on", {"entity_id": K, "action": "light.turn_off"}),
])
def test_v12_a_tool_whose_service_field_names_another_service_is_unreadable(tool, args):
    r = house_rule.read_call(tool, args, TABLE, require_rows=True)
    assert r.unreadable, (tool, args)
    owner, guest = owner_guest()
    d = owner.decide(HA + tool, copy.deepcopy(args))
    assert d.behavior == "ask" and d.confirm_by == "phone", d
    for lang in ("en", "ar"):
        q = S.confirm_question_text(R(HA + tool, copy.deepcopy(args), d.reason, "owner", "phone"), lang,
                                    names=owner.house_table)
        assert WARN[lang] in q, q
    assert guest.decide(HA + tool, copy.deepcopy(args)).behavior == "deny"


@pytest.mark.parametrize("tool,args", [
    ("set_temperature", {"entity_id": "climate.lounge", "temperature": 21, "service": "set_temperature"}),
    ("climate_set_temperature", {"entity_id": "climate.lounge", "temperature": 21,
                                 "service": "climate.set_temperature"}),
    ("turn_on", {"entity_id": K, "service": "light.turn_on"}),
])
def test_v12_a_service_field_that_repeats_the_tool_is_read(tool, args):
    assert not house_rule.read_call(tool, args, TABLE, require_rows=True).unreadable


# ------------------------------------------------------------------ V13: the house system's own assistant reads

@pytest.mark.parametrize("tool,want", [("GetLiveContext", ("I'll read the state of every house device",
                                                           "سأقرأ حالة كل أجهزة المنزل")),
                                       ("GetDateTime", ("I'll read the date and time", "سأقرأ التاريخ والوقت"))])
def test_v13_assistant_reads_are_reads(tool, want):
    owner, guest = owner_guest()
    d = owner.decide(HA + tool, {})
    assert d.behavior == "ask" and d.confirm_by == "phone", d     # every device's state (cameras included); H2
    for lang, w in zip(("en", "ar"), want):
        q = S.confirm_question_text(R(HA + tool, {}, d.reason, "owner", "phone"), lang, names=owner.house_table)
        assert q.startswith(w) and NOTHING[lang] in q and WARN[lang] not in q, q
    assert guest.decide(HA + tool, {}).behavior == "deny"


@pytest.mark.parametrize("tool", ["GetLiveContext", "GetDateTime"])
def test_v13_assistant_reads_with_arguments_are_unreadable(tool):
    r = house_rule.read_call(tool, {"entity_id": K}, TABLE, require_rows=True)
    assert r.unreadable


# ------------------------------------------------------------------ V15: exact tool names; plants Q12, Q14, Q17

@pytest.mark.parametrize("tool", ["TurnOn", "turnOn", "TURN_ON", "Turn_On", "hassTurnOn", "HASSTURNON",
                                  "Hass_Turn_On", "LightTurnOn", "Toggle", "OpenCover", "getLiveContext"])
def test_v15_a_tool_is_known_only_by_its_exact_name(tool):
    assert house_rule.tool_key(tool) is None
    owner, guest = owner_guest()
    d = owner.decide(HA + tool, {"entity_id": K})
    assert d.behavior == "ask" and d.confirm_by == "phone", d
    assert guest.decide(HA + tool, {"entity_id": K}).behavior == "deny"


@pytest.mark.parametrize("tool", ["turn_on", "HassTurnOn", "light_turn_on", "HassLightSet", "entity_action"])
def test_v15_exact_names_are_known(tool):
    assert house_rule.tool_key(tool) is not None


def test_v15_plant_q12_every_target_must_be_a_row():
    # fix round 7 (H9, the lead's decision; the spec leaf house_controls.unclassed): a device named by its own entity id
    # that the table does not hold is READ by its id's domain and decided like a security row of that domain (it was
    # unreadable here). It is never comfort: the owner is asked (a plain switch: crown hold or phone), a guest refused.
    for ident in ("switch.unknown_thing", "SWITCH.UNKNOWN_THING"):
        r = house_rule.read_call("turn_on", {"entity_id": [K, ident]}, TABLE, require_rows=True)
        assert not r.unreadable and r.no_row == ["switch.unknown_thing"], r
        owner, guest = owner_guest()
        d = owner.decide(HA + "turn_on", {"entity_id": [K, ident]})
        assert d.behavior == "ask" and d.confirm_by == "crown_or_phone", d
        assert guest.decide(HA + "turn_on", {"entity_id": [K, ident]}).behavior == "deny"
    # a device the table does not hold that is named any other way, or of a domain the house system does not have,
    # still makes the call unreadable
    r = house_rule.read_call("turn_on", {"entity_id": [K, "gizmo.unknown_thing"]}, TABLE, require_rows=True)
    assert r.unreadable and "table" in r.unreadable


@pytest.mark.parametrize("args", [{"entity_id": K, "effect": "{{ states('sensor.x') }}"},
                                  {"entity_id": TV, "media_content_id": "{% if true %}a{% endif %}",
                                   "media_content_type": "music"},
                                  {"entity_id": K, "color_name": "{# note #}red"}])
def test_v15_plant_q14_a_template_in_a_text_setting_is_unreadable(args):
    tool = "play_media" if "media_content_id" in args else "turn_on"
    r = house_rule.read_call(tool, args, TABLE, require_rows=True)
    assert r.unreadable and "template" in r.unreadable


def test_h6_rule_e_is_a_closed_list_of_plain_switch_domains():
    assert set(house_rule.PLAIN_SWITCH_DOMAINS) == set(PLAIN_SWITCH_DOMAINS)
    owner, guest = owner_guest()
    d = owner.decide(HA + "turn_on", {"entity_id": "select.house_mode"})
    assert d.behavior == "ask" and d.confirm_by == "phone", d


def test_v15_snapshot_is_described_as_saving_a_picture():
    assert "saves" in house_rule.HOUSE_TOOLS["snapshot"][2]


# ------------------------------------------------------------------ G2 and the guest path: the plain forms still run

def test_g2_plain_forms_still_run():
    owner, guest = owner_guest()
    n = 0
    for tool, args in COMFORT_CALLS:
        n += 1
        assert owner.decide(HA + tool, copy.deepcopy(args)).behavior == "allow", (tool, args)
        assert guest.decide(HA + tool, copy.deepcopy(args)).behavior == "allow", (tool, args)
    assert n >= 38
