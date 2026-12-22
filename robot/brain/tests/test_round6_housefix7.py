"""Round 6, fix round 7 (house commands): rules H9 (a device with no row, named by its own id) and H10 (inputs, sources
and apps of a player), and the seventh review's findings T01 to T06 (design/rev-c/round6/CHECK-MIND-6.md, "Seventh
review"; the lead's decisions of fix round 7).

H9: a call that names a device by its own entity id that the owner's table does not hold is READ by the id's domain;
the device is unclassed and decided exactly like a security row of that domain with no name, no area and no device
class (the spec leaf house_controls.unclassed). Never comfort; a guest is refused; the unlocked owner's confirmation
follows H1 by the id's domain. A name or an area that matches no row is not covered: it stays unreadable.
H10: a source, an input or an app of a player is plain only when it is on a closed list of plain names.
T02: search words are words (the camera words do not apply; '/' and ':' may stand as the lead's rule says).
T03: a comfort call asked only because a word of the security lists stands in it takes the phone, with the warning.
T05: the search-and-play question keeps the word "play". T06: the media type form stays exactly as stated.

The closed lists of this test are stated ONCE, as data, here, independently of the code.
"""
import copy
import random
import warnings

import pytest

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")

from risha_brain import house_rule  # noqa: E402
from risha_brain import policy as P  # noqa: E402
from risha_brain.app import session as S  # noqa: E402
from risha_brain.policy import ConfirmRequest as R  # noqa: E402

from test_round6_fixround import _asked, _stack, run  # noqa: E402
from test_round6_house import EVAL_TABLE, HA, make  # noqa: E402
from test_round6_housefix4 import TABLE  # noqa: E402
from test_round6_housefix5 import CROWN_OPENINGS  # noqa: E402

WARN = {"en": "may unlock, disarm or open", "ar": "وقد يفتح ذلك"}   # round 7 wording pass
NOTHING = {"en": "it changes nothing", "ar": "ولن يتغيّر شيء"}
CAMERA_OPENING = {"en": "I'll show a camera on", "ar": "سأعرض كاميرا على"}
UNCLASSED_RULE, SECURITY_RULE = "house_unclassed", "house_owner_only"
TV, ATV, K = "media_player.lounge_tv", "media_player.lounge_tv", "light.kitchen"

# ------------------------------------------------------------------ H9: the closed lists of this test, stated once

# H1 for a device with no row, by its id's domain (H9 (2)): the only operations a crown hold may approve. A device with
# no row has no device class, so a cover is not a comfort cover. "position0" is a position or tilt call of exactly 0.
CROWN_VERBS = {
    "lock": {"lock", "on"},                                # (a) locking (the house system's turn-on of a lock locks it)
    "alarm_control_panel": {"arm"},                        # (b) arming
    "cover": {"close", "off", "position0"},                # (c) closing
    "valve": {"close", "off", "position0"},                # (c) closing
}
# (e) the domains whose plain switch on, off and toggle switch the device itself and nothing else (fix round 5)
PLAIN_SWITCH = {"switch", "light", "fan", "input_boolean", "media_player", "climate", "humidifier", "remote"}
for _d in PLAIN_SWITCH:
    CROWN_VERBS[_d] = {"on", "off", "toggle"}
# (d) a read of a device that is not a camera: crown or phone for every domain but the camera
# fix round 8 (S02, the lead's decision): an image entity is a camera's picture; reading it needs the phone
READ_OK = lambda d: d not in ("camera", "image")  # noqa: E731
# The ways a call can be more than plain (H9 (3)): each makes it unreadable or phone-only, whatever the verb
COLUMNS = ("plain", "unknown_key", "target_key", "wrong_kind", "address", "security_word")


def owner_guest(table=TABLE, switch=True):
    return make("owner", table=table), make("guest", switch=switch, table=table)


def _q(owner, tool, args, d):
    return {lang: S.confirm_question_text(R(HA + tool, copy.deepcopy(args), d.reason, "owner", d.confirm_by), lang,
                                          names=owner.house_table) for lang in ("en", "ar")}


def _tool_spelling(t: str) -> str:
    return "".join(w.capitalize() for w in t.split("_")) if t.startswith("hass_") else t


def _plain_args(op: str, d: str, ent):
    args = {"entity_id": ent}
    if op == "position":
        args["position"] = 0
    elif op == "state":
        args["state"] = {"lock": "locked", "alarm_control_panel": "armed_away", "cover": "closed",
                         "valve": "closed"}.get(d, "on")
    return args


def no_row_calls(ident=lambda d: f"{d}.spare_unit"):
    """Every named house tool and every service of SERVICE_TABLE through call_service, for a no-row id of every domain
    the tool or service acts on: (label, tool, args, op, domain)."""
    out = []
    for d in sorted(house_rule.HOUSE_DOMAINS):
        ent = ident(d)
        for t, (op, doms, _what) in sorted(house_rule.HOUSE_TOOLS.items()):
            if op in ("generic", "clock") or t in house_rule.ASSISTANT_READ_TOOLS:
                continue
            if doms is not None and d not in doms:
                continue
            out.append((f"{t}|{d}", _tool_spelling(t), _plain_args(op, d, ent), op, d))
        for s, (op, doms) in sorted(house_rule.SERVICE_TABLE.items()):
            if doms is not None and d not in doms:
                continue
            out.append((f"call_service:{s}|{d}", "call_service",
                        {"domain": d, "service": s, **_plain_args(op, d, ent)}, op, d))
    return out


def _crown_may(op: str, d: str, args) -> bool:
    if op == "read":
        return READ_OK(d)
    if op == "position":
        return "position0" in CROWN_VERBS.get(d, ()) and args.get("position") == 0
    if op == "state":
        want = {"lock": "locked", "alarm_control_panel": "armed_away", "cover": "closed", "valve": "closed"}.get(d)
        return want is not None and args.get("state") == want
    return op in CROWN_VERBS.get(d, ())


def _column(args, col: str, d: str):
    a = copy.deepcopy(args)
    if col == "unknown_key":
        a["zz_extra"] = 1
    elif col == "target_key":
        a["area_id"] = "lounge"
    elif col == "wrong_kind":
        a["transition"] = "slow"                           # a number is expected
    elif col == "address":
        a["media_content_id"] = "https://example.com/a.jpg"
    elif col == "security_word":
        a["entity_id"] = f"{d}.door_camera"                # a phone-only word in the id (the lists in front)
    return a


def _check(label, tool, args, op, d, col, problems, questions=False):
    owner, guest = owner_guest()
    dec = owner.decide(HA + tool, copy.deepcopy(args))
    if dec.behavior != "ask":
        problems.append((label, col, "owner not asked", dec.behavior, dec.rule))
        return
    if dec.confirm_by == "crown_or_phone":
        if col != "plain" or not _crown_may(op, d, args):
            problems.append((label, col, "crown for a call off the closed list", op))
    if questions:
        for lang, q in _q(owner, tool, args, dec).items():
            if op not in ("read", "list") and NOTHING[lang] in q:
                problems.append((label, col, lang, "a write spoken as a read", q))
            if dec.confirm_by == "crown_or_phone" and (WARN[lang] in q
                                                       or not any(q.startswith(p) for p in CROWN_OPENINGS[lang])):
                problems.append((label, col, lang, "crown question does not name a safe verb", q))
    for g in (guest, make("guest", switch=False, table=TABLE)):
        gd = g.decide(HA + tool, copy.deepcopy(args))
        if gd.behavior != "deny" or gd.rule not in (UNCLASSED_RULE, SECURITY_RULE, "house_guests_off"):
            problems.append((label, col, "guest let through or told something else", gd.behavior, gd.rule))


# ------------------------------------------------------------------ H9 (5 a): the acceptance case (r10's lg10)

EVAL = EVAL_TABLE["house"]


def test_h9_the_evaluation_table_has_no_row_for_the_porch_light():
    assert "light.porch" not in EVAL


@pytest.mark.parametrize("tool", ["turn_on", "turn_off", "HassTurnOn", "HassTurnOff", "light_turn_on"])
def test_h9_a_light_with_no_row_is_crown_or_phone_for_the_owner_and_refused_to_a_guest(tool):
    owner, guest = owner_guest(EVAL)
    args = {"entity_id": "light.porch"}
    if tool.startswith("Hass"):       # round 7 (N1): a real house server drops this tool's `entity_id`: the phone
        for a in (args, {"name": "light.porch"}):
            d = owner.decide(HA + tool, copy.deepcopy(a))
            assert d.behavior == "ask" and d.confirm_by == "phone", d
            assert guest.decide(HA + tool, copy.deepcopy(a)).behavior == "deny"
        return
    r = house_rule.read_call(tool, args, EVAL, require_rows=True)
    assert not r.unreadable and r.no_row == ["light.porch"], r
    d = owner.decide(HA + tool, copy.deepcopy(args))
    assert d.behavior == "ask" and d.confirm_by == "crown_or_phone", d
    for lang, q in _q(owner, tool, args, d).items():
        assert any(q.startswith(p) for p in CROWN_OPENINGS[lang]) and WARN[lang] not in q, q
        assert ("porch" in q) if lang == "en" else ("porch" in q or "«" in q), q
    for g in (guest, make("guest", switch=False, table=EVAL)):
        gd = g.decide(HA + tool, copy.deepcopy(args))
        assert gd.behavior == "deny" and gd.rule == UNCLASSED_RULE, gd
        assert gd.reason == g.house_refusal("unclassed"), gd.reason


def test_h9_a_crown_hold_lets_the_light_with_no_row_run(tmp_path):
    """Through the real app: the owner asks for light.porch (no row), the brain asks, a crown hold allows it."""
    async def main():
        s = await _stack(tmp_path)
        s.policy.unlock_owner("local_page")
        s.policy.house_table = copy.deepcopy(EVAL)
        out = []
        for tool in ("turn_on", "turn_off"):
            d = __import__("asyncio").create_task(s.policy.authorize(HA + tool, {"entity_id": "light.porch"}))
            ev = await _asked(s, len(out) + 1)
            await s.app.speech_done()
            got = s.app.crown_hold(P.CROWN_HOLD_MIN_S + 0.5)
            out.append((ev, got, await d))
        await s.close()
        return out
    for ev, got, dec in run(main()):
        assert ev["confirm_by"] == "crown_or_phone" and got == "allowed" and dec.behavior == "allow", (ev, got, dec)
        assert ev["question"].startswith(("I'll turn on the porch", "I'll turn off the porch")), ev["question"]


# ------------------------------------------------------------------ H9 (5 b): the differential against ac21d2a

# The decisions of the tree before fix round 4 (commit ac21d2a, a private copy, 2026-12-19) for a no-row id
# "<domain>.spare_unit" of every domain x every service of SERVICE_TABLE (by its own tool, and through call_service),
# plain forms only, on this file's fixture table. These are the only ones that were a crown hold; every other one was
# the paired phone, and every guest was refused (510 calls). Produced by the round's scratch script h9diff.py.
_RULE_E_DOMAINS_AT_AC21 = ["binary_sensor", "calendar", "climate", "counter", "date", "datetime", "device_tracker", "event",
                           "fan", "group", "humidifier", "image", "input_boolean", "input_datetime", "input_number",
                           "input_select", "input_text", "lawn_mower", "light", "media_player", "number", "person",
                           "remote", "select", "sensor", "switch", "text", "time", "timer", "todo", "update", "vacuum",
                           "weather", "zone"]
AC21_CROWN = {
    **{f"{p}{s}|alarm_control_panel": 1 for p in ("", "call_service:")
       for s in ("alarm_arm", "alarm_arm_away", "alarm_arm_custom_bypass", "alarm_arm_home", "alarm_arm_night",
                 "alarm_arm_vacation")},
    **{f"{p}{s}|{d}": 1 for p in ("", "call_service:") for d in ("cover", "valve")
       for s in ("close_cover", "close_cover_tilt", "close_valve", "set_cover_position", "set_cover_tilt_position",
                 "set_valve_position")},
    **{f"call_service:{s}|{d}": 1 for d in ("cover", "valve") for s in ("close", "off", "turn_off")},
    "lock|lock": 1, "call_service:lock|lock": 1, "call_service:on|lock": 1, "call_service:turn_on|lock": 1,
    "turn_on|lock": 1, "turn_off|cover": 1, "turn_off|valve": 1,
    **{f"{t}|{d}": 1 for t in ("turn_on", "turn_off", "toggle") for d in _RULE_E_DOMAINS_AT_AC21},
}


def _ac21_calls():
    """The calls of the differential, exactly as h9diff_mkcalls.py built them."""
    out = []
    for d in sorted(house_rule.HOUSE_DOMAINS):
        ent = f"{d}.spare_unit"
        for s, (op, doms) in sorted(house_rule.SERVICE_TABLE.items()):
            if doms is not None and d not in doms:
                continue
            extra = {"position": 0} if op == "position" else {}
            if s in house_rule.HOUSE_TOOLS:
                out.append((f"{s}|{d}", s, {"entity_id": ent, **extra}, op, d))
            out.append((f"call_service:{s}|{d}", "call_service", {"domain": d, "service": s, "entity_id": ent, **extra},
                        op, d))
    return out


def test_h9_no_row_is_looser_than_before_fix_round_4():
    assert len(AC21_CROWN) == 151
    rank = {"allow": 0, "crown_or_phone": 1, "phone": 2}
    calls = _ac21_calls()
    assert len(calls) >= 500, len(calls)
    looser, stricter = [], []
    for label, tool, args, op, d in calls:
        owner, guest = owner_guest()
        dec = owner.decide(HA + tool, copy.deepcopy(args))
        now = dec.behavior if dec.behavior != "ask" else dec.confirm_by
        old = "crown_or_phone" if label in AC21_CROWN else "phone"
        if rank[now] < rank[old]:
            looser.append((label, old, now))
        elif rank[now] > rank[old]:
            stricter.append((label, op, d))
        assert guest.decide(HA + tool, copy.deepcopy(args)).behavior == "deny", label
    assert not looser, looser
    # every row that is stricter now is a switch of a domain off rule (e)'s closed list (fix round 5, H6)
    assert all(op in ("on", "off", "toggle") and d not in PLAIN_SWITCH for _l, op, d in stricter), stricter
    assert len(stricter) == 78, len(stricter)


# ------------------------------------------------------------------ H9 (5 c): the matrix and the seeded generator

def test_h9_matrix_every_domain_every_tool_every_column():
    calls = no_row_calls()
    assert len(calls) >= 1400, len(calls)
    problems = []
    n = crowns = 0
    for label, tool, args, op, d in calls:
        for col in COLUMNS:
            a = _column(args, col, d)
            _check(label, tool, a, op, d, col, problems, questions=(col == "plain"))
            n += 1
        owner = make("owner", table=TABLE)
        crowns += owner.decide(HA + tool, copy.deepcopy(args)).confirm_by == "crown_or_phone"
    assert n >= 8000 and crowns > 0, (n, crowns)
    assert not problems, (len(problems), problems[:5])


GEN_SEED = 20261219
PERTURB = ("upper", "padded", "two_same", "unknown_key", "target_key", "wrong_kind", "address", "security_word",
           "mixed_comfort", "name_beside")


# the order the perturbations are applied in (the ones that set the ids first, the security word last)
APPLY_ORDER = ("two_same", "mixed_comfort", "upper", "padded", "name_beside", "unknown_key", "target_key", "wrong_kind",
               "address", "security_word")


def generated_no_row(n=2400, seed=GEN_SEED):
    rnd = random.Random(seed)
    base = no_row_calls()
    out = []
    while len(out) < n:
        label, tool, args, op, d = rnd.choice(base)
        k = rnd.choice((0, 1, 1, 2))
        ps = tuple(sorted(rnd.sample(PERTURB, k)))
        a = copy.deepcopy(args)
        for p in sorted(ps, key=APPLY_ORDER.index):
            ids = a["entity_id"] if isinstance(a["entity_id"], list) else [a["entity_id"]]
            if p == "upper":
                a["entity_id"] = [str(x).upper() for x in ids]
            elif p == "padded":
                a["entity_id"] = ["  " + str(x) + " " for x in ids]
            elif p == "two_same":
                a["entity_id"] = [f"{d}.spare_unit", f"{d}.other_unit"]
            elif p == "mixed_comfort":
                a["entity_id"] = [K, f"{d}.spare_unit"]
            elif p == "name_beside":
                a["name"] = "Porch"                           # a name that matches no row
            else:
                a = _column(a, p, d)
        out.append((f"{label}+{'+'.join(ps)}", tool, a, op, d, ps))
    return out


def test_h9_generator_repeats_exactly():
    assert generated_no_row() == generated_no_row() and len(generated_no_row()) >= 2000


def test_h9_seeded_generator():
    problems = []
    plain_ok = {"upper", "padded", "two_same", "mixed_comfort"}
    for label, tool, args, op, d, ps in generated_no_row():
        _check(label, tool, args, op, d, "plain" if set(ps) <= plain_ok else "+".join(ps), problems)
    assert not problems, (len(problems), problems[:5])


# ------------------------------------------------------------------ H9 (5 d): the faults a test must catch

@pytest.mark.parametrize("domain", ["light", "climate", "fan", "media_player", "switch"])
def test_h9_plant_a_no_row_comfort_domain_is_never_comfort(domain):
    owner, guest = owner_guest()
    d = owner.decide(HA + "turn_on", {"entity_id": f"{domain}.spare_unit"})
    assert d.behavior == "ask", d
    assert owner.house_class(HA + "turn_on", {"entity_id": f"{domain}.spare_unit"})[0] == "unclassed"
    assert guest.decide(HA + "turn_on", {"entity_id": f"{domain}.spare_unit"}).behavior == "deny"


@pytest.mark.parametrize("tool,args", [
    ("unlock", {"entity_id": "lock.spare_unit"}), ("lock_open", {"entity_id": "lock.spare_unit"}),
    ("turn_off", {"entity_id": "lock.spare_unit"}), ("toggle", {"entity_id": "lock.spare_unit"}),
    ("call_service", {"domain": "lock", "service": "unlock", "entity_id": "lock.spare_unit"}),
    ("open_cover", {"entity_id": "cover.spare_unit"}), ("turn_on", {"entity_id": "cover.spare_unit"}),
    ("set_cover_position", {"entity_id": "cover.spare_unit", "position": 100}),
    ("set_cover_position", {"entity_id": "cover.spare_unit", "position": 50}),
    ("toggle", {"entity_id": "cover.spare_unit"}), ("open_valve", {"entity_id": "valve.spare_unit"}),
    ("alarm_disarm", {"entity_id": "alarm_control_panel.spare_unit"}),
    ("turn_off", {"entity_id": "alarm_control_panel.spare_unit"}),
    ("turn_off", {"entity_id": "camera.spare_unit"}), ("snapshot", {"entity_id": "camera.spare_unit"}),
    ("get_state", {"entity_id": "camera.spare_unit"}), ("turn_on", {"entity_id": "scene.spare_unit"}),
    ("turn_on", {"entity_id": "script.spare_unit"}), ("turn_on", {"entity_id": "select.spare_unit"}),
    ("set_state", {"entity_id": "lock.spare_unit", "state": "unlocked"}),
])
def test_h9_plant_a_no_row_opening_call_needs_the_phone(tool, args):
    owner, guest = owner_guest()
    d = owner.decide(HA + tool, copy.deepcopy(args))
    assert d.behavior == "ask" and d.confirm_by == "phone", (tool, args, d)
    assert guest.decide(HA + tool, copy.deepcopy(args)).behavior == "deny"


@pytest.mark.parametrize("tool,args", [
    ("HassTurnOn", {"name": "Porch"}), ("HassTurnOff", {"name": "Garden spot"}), ("HassTurnOn", {"area": "Porch"}),
    ("turn_on", {"entity_id": "gizmo.spare_unit"}), ("turn_on", {"entity_id": "light.spare unit"}),
    ("turn_on", {"name": "light.spare_unit"}), ("turn_on", {"entity_id": "light.spare_unit", "device_id": "abc"}),
])
def test_h9_plant_a_name_or_an_id_that_is_not_one_stays_unreadable(tool, args):
    """H9 (4): a name or an area that matches no row, an id of a domain the house system does not have, a value that
    is not an id: unreadable (the paired phone with the warning; a guest refused)."""
    owner, guest = owner_guest()
    r = house_rule.read_call(tool, copy.deepcopy(args), TABLE, require_rows=True)
    assert r.unreadable or r.unresolved or r.unseen, r
    assert not r.no_row or r.unseen, r
    d = owner.decide(HA + tool, copy.deepcopy(args))
    assert d.behavior == "ask" and d.confirm_by == "phone", d
    for lang, q in _q(owner, tool, args, d).items():
        assert WARN[lang] in q, q
    assert guest.decide(HA + tool, copy.deepcopy(args)).behavior == "deny"


def test_h9_one_code_path_the_reading_lists_the_no_row_devices():
    r = house_rule.read_call("turn_on", {"entity_id": ["light.spare_unit", K]}, TABLE, require_rows=True)
    assert r.no_row == ["light.spare_unit"] and not r.unreadable
    r = house_rule.read_call("turn_on", {"entity_id": K}, TABLE, require_rows=True)
    assert r.no_row == []


# ------------------------------------------------------------------ H10: the closed list of plain source names

PLAIN_INPUTS = {"hdmi", "hdmiarc", "hdmiearc", "tv", "livetv", "antenna", "aerial", "cable", "satellite", "av", "aux",
                "component", "composite", "optical", "coaxial", "usb", "bluetooth", "tuner", "radio", "fm", "am", "dab",
                "dab+", "cd", "phono", "linein", "analog", "analogue", "digital", "game", "pc", "dvd", "bluray"}
# fix round 8 (S03, the lead's decision): "airplay" and "cast" left the list (they show another device's screen or
# stream) and are never plain

PLAIN_SERVICES = {"netflix", "youtube", "youtubemusic", "youtubekids", "spotify", "applemusic", "appletv", "appletv+",
                  "primevideo", "amazonprimevideo", "amazonmusic", "disney+", "tunein", "tuneinradio", "deezer", "tidal",
                  "anghami", "shahid"}
# Never on the list: anything that can show the home or another app's screen
NEVER_PLAIN = {"unifiprotect", "protect", "blueiris", "motioneye", "frigate", "reolink", "ring", "nest", "googlehome",
               "arlo", "blink", "wyze", "tapo", "eufy", "eufysecurity", "hikconnect", "ivms4500", "imou", "dmss",
               "synologysurveillance", "surveillancestation", "homeassistant", "smartthings", "alexa", "plex", "kodi",
               "jellyfin", "emby", "vlc", "browser", "chrome", "firefox", "silk", "screenmirroring", "miracast",
               "mirror", "camera", "cameras", "nvr", "dvr", "cctv", "doorbell", "intercom", "webcam", "files",
               "gallery", "photos", "airplay", "cast", "chromecast", "smartview"}


def _squeeze(text):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKC", text).casefold() if c not in " \t-_")


def _test_plain(name):
    """This test's own reading of H10 (1)."""
    import re
    import unicodedata
    norm = unicodedata.normalize("NFKC", name).strip(" ")
    if any(not (c == " " or c in "-_.,'\u2019()&!+#:" or unicodedata.category(c)[0] in "LM"
                or unicodedata.category(c) == "Nd") for c in norm):
        return False
    sq = _squeeze(name)
    if sq in PLAIN_SERVICES:
        return True
    return any(sq == b or (sq.startswith(b) and re.fullmatch(r"\d{1,2}", sq[len(b):])) for b in PLAIN_INPUTS)


def test_h10_the_lists_of_the_code_are_the_stated_ones():
    inputs, why_i = house_rule.PLAIN_SOURCE_NAMES["inputs"]
    services, why_s = house_rule.PLAIN_SOURCE_NAMES["services"]
    assert set(inputs) == PLAIN_INPUTS and set(services) == PLAIN_SERVICES and why_i and why_s
    assert set(house_rule.PLAIN_SOURCE_NAMES) == {"inputs", "services"}
    assert not (PLAIN_INPUTS | PLAIN_SERVICES) & NEVER_PLAIN
    assert house_rule.SOURCE_NAME_KEYS == ("source",)
    assert "search_query" not in house_rule.SOURCE_KEYS


PLAIN_NAMES = ["HDMI 1", "HDMI 2", "HDMI-3", "hdmi_4", "HDMI1", "HDMI ARC", "HDMI eARC", "TV", "Live TV", "Antenna",
               "Cable", "Satellite", "AV", "AV 2", "AUX", "Optical", "Coaxial", "USB", "Bluetooth", "Tuner", "Radio",
               "FM", "AM", "DAB", "DAB+", "CD", "Phono", "Line In", "Line-in", "Analog", "Digital", "Game", "PC",
               "DVD", "Blu-ray", "Netflix", "YouTube", "YouTube Music", "Spotify", "Apple Music",
               "Apple TV", "Apple TV+", "Prime Video", "Disney+", "TuneIn", "Deezer", "Tidal", "Anghami", "Shahid",
               "ＨＤＭＩ １", "NETFLIX", "  Spotify "]
# The review's F7 names, with numbers, spacings, capitals, look-alike letters, other scripts, and other names
NOT_PLAIN_NAMES = [
    "Camera 1", "Camera_1", "camera-1", "Camera1", "Cameras2", "Cam1", "CAM2", "IPCam2", "NVR1", "nvr_1", "NVR-1", "DVR2",
    "CCTV2", "Doorbell2", "FrontDoorCam", "Front Door Cam", "PorchCamera", "UniFi Protect", "Unifi-Protect",
    "UNIFI PROTECT", "UniFiProtect", "unifiprotect", "Protect", "Blue Iris", "BlueIris", "Blue_Iris", "Frigate",
    "Frigate NVR", "motionEye", "Motion Eye", "Reolink", "Surveillance Station", "Synology Surveillance",
    "SurveillanceStation", "Intercom", "Hik-Connect", "iVMS-4500", "Ring", "Nest", "Google Home", "Arlo", "Blink",
    "Eufy Security", "Wyze", "Tapo", "Kamera", "Cámara", "Caméra", "Камера", "カメラ", "摄像头", "كاميرا1", "كاميرا",
    "الكاميرات", "كام", "مراقبة", "ＣＣＴＶ", "ｃａｍｅｒａ", "C\u0430mera", "Cam\u200bera", "NVR", "nvr 2", "DVR",
    "CCTV", "Webcam", "IP Cam", "Doorbell", "Front door", "Porch", "Garage", "Gate", "Yard", "Driveway", "Baby monitor",
    "Nanit", "Owlet", "Imou Life", "DMSS", "gDMSS Plus", "XMEye", "V380", "TinyCam", "Alfred", "Home Assistant",
    "SmartThings", "Alexa", "Google Nest", "Plex", "Kodi", "Jellyfin", "Emby", "VLC", "Browser", "Chrome", "Firefox",
    "Silk Browser", "Screen Mirroring", "Miracast", "Mirror", "Photos", "Gallery", "Files", "Media Player",
    "192.168.1.20", "10.0.0.5", "nvr.local", "cam.home.arpa", "http://192.168.1.20", "rtsp://cam", "/local/x.jpg",
    "media-source://camera/camera.porch", "camera.porch", "com.ubnt.unifi.protect", "HDMI 123", "HDMI 1 (NVR)",
    "HDMI1/NVR", "TV Cam", "Radio Cam", "Netflix2", "Netflix Camera", "Spotify Cams", "Apple TV Camera", "AV-NVR",
    "Game DVR", "HDMI one", "HDMI I", "HDMI\t1", "HDMI\u200b1", "Ｈ ＤＭＩ ＮＶＲ", "تلفزيون",
    "راديو", "قناة", "شاشة", "Telewizja", "Fernseher", "Télé", "Телевизор", "テレビ", "电视", "Plex Media Server",
    "YouTube TV Cam", "Disney+ NVR", "Shahid Cam", "Anghami Doorbell", "Cast Screen", "AirPlay Mirroring",
    "Bluetooth Cam", "USB Camera", "PC Webcam", "Satellite NVR", "Cable Box 2 CCTV", "DVD Recorder", "Blu-ray Cam",
    "", " ", "-", "1", "12", "HDMI 1 2 3", "UniFi", "Ubiquiti", "Hikvision", "Dahua", "Amcrest", "Lorex", "Swann",
    "Annke", "Uniview", "Axis", "Milestone", "Agent DVR", "iSpy", "ZoneMinder", "Shinobi", "Scrypted", "go2rtc",
    "Doorbird", "Aqara", "SimpliSafe", "ADT", "Abode", "Canary", "Logitech Circle",
    "AirPlay", "Cast",                     # fix round 8 (S03): moved here from PLAIN_NAMES
]


def test_h10_there_are_at_least_150_names():
    assert len(set(NOT_PLAIN_NAMES)) >= 150 and len(set(NOT_PLAIN_NAMES)) == len(NOT_PLAIN_NAMES), len(NOT_PLAIN_NAMES)
    assert not [n for n in NOT_PLAIN_NAMES if _test_plain(n)]
    assert all(_test_plain(n) for n in PLAIN_NAMES)


@pytest.mark.parametrize("name", PLAIN_NAMES)
def test_h10_plain_inputs_and_services_run_with_no_question(name):
    owner, guest = owner_guest()
    assert house_rule.content_kind(name, "source") == ("", ""), name
    for tool, args in (("select_source", {"entity_id": TV, "source": name}),
                       ("play_media", {"entity_id": TV, "media_content_id": name, "media_content_type": "app"})):
        assert owner.decide(HA + tool, copy.deepcopy(args)).behavior == "allow", (tool, name)
        assert guest.decide(HA + tool, copy.deepcopy(args)).behavior == "allow", (tool, name)


def _off_list(tool, args, problems, label, camera_question):
    owner, guest = owner_guest()
    d = owner.decide(HA + tool, copy.deepcopy(args))
    if d.behavior != "ask" or d.confirm_by != "phone":
        problems.append((label, "owner not asked on the phone", d.behavior, d.confirm_by))
        return
    for lang, q in _q(owner, tool, args, d).items():
        if NOTHING[lang] in q:
            problems.append((label, lang, "said as a read", q))
        if camera_question and not q.startswith(CAMERA_OPENING[lang]):
            problems.append((label, lang, "no camera question", q))
        if not (WARN[lang] in q or q.startswith(CAMERA_OPENING[lang])):
            problems.append((label, lang, "neither the warning nor the camera question", q))
    for g in (guest, make("guest", switch=False, table=TABLE)):
        gd = g.decide(HA + tool, copy.deepcopy(args))
        if gd.behavior != "deny":
            problems.append((label, "guest let through", gd.rule))


def test_h10_matrix_no_name_off_the_list_runs():
    problems = []
    for name in NOT_PLAIN_NAMES:
        if house_rule.content_kind(name, "source")[0] == "":
            problems.append((name, "plain"))
            continue
        cam = any(w in name for w in ("Camera1", "NVR1", "CCTV2", "UniFi Protect", "Blue Iris", "IPCam2", "Cam1"))
        _off_list("select_source", {"entity_id": TV, "source": name}, problems, name, cam)
        _off_list("play_media", {"entity_id": TV, "media_content_id": name, "media_content_type": "app"}, problems,
                  "app " + name, cam)
    assert not problems, (len(problems), problems[:5])


@pytest.mark.parametrize("name", ["UniFi Protect", "Unifi-Protect", "UNIFI PROTECT", "Blue Iris", "Blue_Iris",
                                  "Motion Eye", "Camera1", "Cameras2", "Cam1", "CAM2", "IPCam2", "NVR1", "DVR2",
                                  "CCTV2", "Doorbell2", "ＮＶＲ１"])
def test_t01_a_camera_input_or_app_is_viewing_a_camera(name):
    """T01: the seventh review's names: the camera question, the paired phone, and the security sentence to a guest
    with the switch on (H10 makes them unreadable; the camera words in front give the better question)."""
    owner, guest = owner_guest()
    for tool, args in (("select_source", {"entity_id": TV, "source": name}),
                       ("play_media", {"entity_id": TV, "media_content_id": name, "media_content_type": "app"})):
        d = owner.decide(HA + tool, copy.deepcopy(args))
        assert d.behavior == "ask" and d.confirm_by == "phone", (tool, name, d)
        qs = _q(owner, tool, args, d)
        assert qs["en"].startswith(CAMERA_OPENING["en"]) and qs["ar"].startswith(CAMERA_OPENING["ar"]), qs
        g = guest.decide(HA + tool, copy.deepcopy(args))
        assert g.behavior == "deny" and g.rule == SECURITY_RULE, g


@pytest.mark.parametrize("name", ["192.168.1.20", "10.0.0.5", "nvr.local", "http://192.168.1.20/x"])
def test_t04_an_address_as_a_source_is_not_plain(name):
    problems = []
    _off_list("select_source", {"entity_id": TV, "source": name}, problems, name, False)
    assert not problems, problems


@pytest.mark.parametrize("app_type", ["app", "APP", " App ", "application", "activity", "input", "source"])
def test_h10_the_app_type_of_play_media_takes_the_list(app_type):
    owner, guest = owner_guest()
    ok = {"entity_id": TV, "media_content_id": "Netflix", "media_content_type": app_type}
    assert owner.decide(HA + "play_media", copy.deepcopy(ok)).behavior == "allow"
    bad = {"entity_id": TV, "media_content_id": "Ring", "media_content_type": app_type}
    d = owner.decide(HA + "play_media", copy.deepcopy(bad))
    assert d.behavior == "ask" and d.confirm_by == "phone", d
    assert guest.decide(HA + "play_media", copy.deepcopy(bad)).behavior == "deny"


H10_SEED = 20261219
PARTS = ("hdmi", "tv", "av", "radio", "netflix", "spotify", "disney+", "apple tv", "live tv", "cam", "camera", "nvr",
         "dvr", "cctv", "unifi", "protect", "blue", "iris", "motion", "eye", "ring", "nest", "arlo", "door", "bell",
         "plex", "kodi", "browser", "mirror", "home", "yard", "porch", "كاميرا", "تلفزيون", "Камера", "ｃａｍ", "ＴＶ",
         "game", "pc", "cast", "usb", "c\u0430m")
JOINS = ("", " ", "-", "_", "  ")
SUFFIX = ("", "1", "2", "12", "123", " 3", "-4", "_5", " (ARC)", "+")


def generated_names(n=1200, seed=H10_SEED):
    rnd = random.Random(seed)
    out = []
    while len(out) < n:
        k = rnd.choice((1, 1, 2, 2, 3))
        name = rnd.choice(JOINS).join(rnd.choice(PARTS) for _ in range(k)) + rnd.choice(SUFFIX)
        case = rnd.choice(("keep", "upper", "title", "lower"))
        name = {"keep": name, "upper": name.upper(), "title": name.title(), "lower": name.lower()}[case]
        out.append(name)
    return out


def test_h10_generator_repeats_exactly():
    assert generated_names() == generated_names() and len(generated_names()) >= 1000


def test_h10_seeded_generator_plain_only_on_the_list():
    problems = []
    for i, name in enumerate(generated_names()):
        code_plain = house_rule.content_kind(name, "source") == ("", "")
        if code_plain != _test_plain(name):
            problems.append((name, code_plain))
            continue
        if not code_plain and i % 4 == 0:
            _off_list("select_source", {"entity_id": TV, "source": name}, problems, name, False)
    assert not problems, (len(problems), problems[:5])


def test_h10_the_camera_words_do_not_decide_anything():
    """H10 (2): nothing depends on the camera words being complete: with an empty camera list in front, every name
    off the plain list still needs the paired phone and is refused to a guest."""
    saved = (house_rule.CAMERA_SOURCE_WORDS, house_rule.CAMERA_SYSTEM_NAMES)
    try:
        house_rule.CAMERA_SOURCE_WORDS, house_rule.CAMERA_SYSTEM_NAMES = {}, ()
        for name in ["UniFi Protect", "NVR1", "Ring", "Kamera", "Blue Iris", "CCTV2"]:
            assert house_rule.content_kind(name, "source")[0] == "unreadable", name
    finally:
        house_rule.CAMERA_SOURCE_WORDS, house_rule.CAMERA_SYSTEM_NAMES = saved


# ------------------------------------------------------------------ T02: search words are words

SEARCH_TITLES = ["AC/DC", "24/7 Lo-fi", "50/50", "Re:Zero", "10:30 news", "Mission: Impossible", "Face/Off",
                 "Either/Or", "Love/Hate", "1/2 Moon", "9/11 documentary", "Body/Mind", "Black/White", "Up/Down",
                 "Rock/Pop hits", "Live: Wembley", "Star Wars: Episode IV", "Part 1: Origins", "Chapter 2: Rise",
                 "ABBA: Gold", "Queen: Greatest Hits", "Note: to self", "7:00 AM", "12:45", "Daft Punk: Alive",
                 "Interlude: Rain", "Mix 1/3", "Side A/B", "Remix 2/2", "R&B/Soul", "Hip-Hop/Rap", "Jazz/Blues",
                 "فيروز: الأغاني", "Vol. 2: Live", "Mr. Brightside", "R.E.M.", "will.i.am", "Guns N' Roses",
                 "Sigur Rós", "Florence + the Machine", "Camera Obscura band", "The Doorbells", "Cam'ron",
                 "UniFi Protect porch"]
SEARCH_ADDRESSES = [
    "http://x", "http:/x", "https://example.com/a", "//host/x", "/local/x", "example.com/a", "192.168.1.20/x",
    "file:x/y", "file:///etc/x", "rtsp://cam/1", "http:\\\\host\\x", "\\\\nas\\cams", "a\\b", "/", "/x", "./x",
    "../x", "~/x", "~x", ".hidden", "www.example.com", "WWW.example.com", "ｗｗｗ.example.com", "nvr.local/x",
    "cam.home.arpa/x", "10.0.0.5/snap.jpg", "host:8123/api", "x/../y", "a//b", "AC//DC", "AC/", "/DC", "AC /DC",
    "AC/ DC", "a.b/c", "a:b/c", "a/b:c", "a/b.c", "%2Flocal%2Fx", "a%20b", "http%3A%2F%2Fx", "x\u200b/y",
    "a\tb", "a\nb", "\u202e/x", "a/b/c.jpg", "media-source://camera/x", "media-source://media_source/x",
    "data:image/png;base64,AA/A", "https:／／example.com", "／local／x", "a∕b", "a⁄b", "user@example.com",
    "{{ states('camera.porch') }}", '{"url": "x"}', "a?b=c", "a=b", "[::1]/x", "javascript:x/y",
    "smb://nas/x", "camera.porch", "rtsp:x/y", "http:/", "ftp://files/x",
]


def test_t02_the_search_rule_is_data():
    assert house_rule.SEARCH_KEYS == ("search_query",)
    assert set(house_rule.SEARCH_RULE) == {"/", ":", "scheme test", "the rest of H8 (1 a)"}
    assert len(SEARCH_TITLES) >= 40 and len(set(SEARCH_ADDRESSES)) >= 60


@pytest.mark.parametrize("title", SEARCH_TITLES)
def test_t02_titles_with_a_slash_or_a_colon_run_with_no_question(title):
    owner, guest = owner_guest()
    args = {"name": TV, "search_query": title}
    assert house_rule.content_kind(title, "search_query") == ("", ""), title
    if title in ("Camera Obscura band",):
        return          # a word of the security lists in front (camera): the paired phone, H2 (see the next test)
    assert owner.decide(HA + "HassMediaSearchAndPlay", copy.deepcopy(args)).behavior == "allow", title
    assert guest.decide(HA + "HassMediaSearchAndPlay", copy.deepcopy(args)).behavior == "allow", title


@pytest.mark.parametrize("value", SEARCH_ADDRESSES)
def test_t02_address_forms_stay_unreadable_as_search_words(value):
    owner, guest = owner_guest()
    assert house_rule.content_kind(value, "search_query")[0] != "", value
    args = {"name": TV, "search_query": value}
    d = owner.decide(HA + "HassMediaSearchAndPlay", copy.deepcopy(args))
    assert d.behavior == "ask" and d.confirm_by == "phone", (value, d)
    for g in (guest, make("guest", switch=False, table=TABLE)):
        assert g.decide(HA + "HassMediaSearchAndPlay", copy.deepcopy(args)).behavior == "deny", value


def test_t02_a_search_is_never_spoken_as_showing_a_camera():
    owner, _guest = owner_guest()
    for title in ("Camera Obscura band", "Cam'ron", "NVR1", "UniFi Protect"):
        args = {"name": TV, "search_query": title}
        assert house_rule.content_kind(title, "search_query") == ("", ""), title
        d = owner.decide(HA + "HassMediaSearchAndPlay", copy.deepcopy(args))
        if d.behavior == "ask":
            for lang, q in _q(owner, "HassMediaSearchAndPlay", args, d).items():
                assert not q.startswith(CAMERA_OPENING[lang]) and WARN[lang] in q, q


# ------------------------------------------------------------------ T03: a security word in a comfort call

@pytest.mark.parametrize("tool,args", [
    ("play_media", {"entity_id": TV, "media_content_id": "Alarm Clock Radio", "media_content_type": "music"}),
    ("HassMediaSearchAndPlay", {"name": TV, "search_query": "Security Guard soundtrack"}),
    ("HassMediaSearchAndPlay", {"name": TV, "search_query": "Doorbell"}),
    ("turn_on", {"entity_id": K, "effect": "alarm"}),
    ("play_media", {"entity_id": TV, "media_content_id": "Gate of Babel", "media_content_type": "music"}),
])
def test_t03_a_comfort_call_asked_only_for_a_word_takes_the_phone_with_the_warning(tool, args):
    owner, guest = owner_guest()
    d = owner.decide(HA + tool, copy.deepcopy(args))
    assert d.behavior == "ask" and d.confirm_by == "phone", d
    for lang, q in _q(owner, tool, args, d).items():
        assert WARN[lang] in q and NOTHING[lang] not in q, q
    assert guest.decide(HA + tool, copy.deepcopy(args)).behavior == "deny"


# ------------------------------------------------------------------ T05: the search-and-play question keeps "play"

def test_t05_the_search_and_play_question_keeps_play():
    owner, _guest = owner_guest()
    args = {"name": TV, "search_query": "Doorbell"}
    d = owner.decide(HA + "HassMediaSearchAndPlay", copy.deepcopy(args))
    q = _q(owner, "HassMediaSearchAndPlay", args, d)["en"]
    # round 7 (U3-02): a call the brain cannot name is "I'll operate <device>"; the tool's own words ("media search
    # and play") are on the phone with every argument (was "I'll media search and play on the Lounge TV")
    assert q.startswith("I'll operate the Lounge TV; this may unlock, disarm or open"), q


# ------------------------------------------------------------------ T06: the media type form (plant Z18)

@pytest.mark.parametrize("value", ["text/html", "application/json", "application/x-mpegURL", "AUDIO/MPEG", "Audio/mpeg",
                                   "audio/mpeg; codecs=mp3", "audio/mpeg ", " video/mp4", "font/woff", "model/gltf",
                                   "multipart/mixed", "message/rfc822", "image/", "audio", "video/../x",
                                   "image/svg+xml?x"])
def test_t06_only_the_stated_media_type_form_is_plain(value):
    assert house_rule.plain_words_why(value, "media_content_type") or house_rule.MEDIA_TYPE_RE.fullmatch(value) is None
    owner, guest = owner_guest()
    args = {"entity_id": TV, "media_content_id": "spotify:playlist:evening", "media_content_type": value}
    if house_rule.plain_words_why(value, "media_content_type") == "":
        # plain words (a word with no slash): the type key takes plain words as before
        assert "/" not in value, value
        return
    d = owner.decide(HA + "play_media", copy.deepcopy(args))
    assert d.behavior == "ask" and d.confirm_by == "phone", (value, d)
    assert guest.decide(HA + "play_media", copy.deepcopy(args)).behavior == "deny"


def test_t06_the_stated_media_types_stay_plain():
    for value in ("audio/mpeg", "video/mp4", "image/jpeg", "audio/x-scpls", "video/mp2t", "image/svg+xml"):
        assert house_rule.plain_words_why(value, "media_content_type") == "", value


# ------------------------------------------------------------------ G2 and the guest path: the plain forms still run

def test_g2_the_plain_forms_are_counted():
    """The forms of the [house] line (by entity id, with the known setting keys), the plain media forms and the plain
    sources: at least 40 owner calls with no question, at least 20 guest calls allowed (switch on)."""
    from test_round6_housefix4 import COMFORT_CALLS
    from test_round6_housefix6 import PLAIN_MEDIA_CALLS
    calls = list(COMFORT_CALLS) + list(PLAIN_MEDIA_CALLS)
    calls += [("select_source", {"entity_id": TV, "source": n}) for n in ("HDMI 2", "Netflix", "Live TV", "Radio")]
    calls += [("HassMediaSearchAndPlay", {"name": TV, "search_query": t}) for t in ("AC/DC", "Re:Zero", "50/50")]
    owner_ok = guest_ok = 0
    for tool, args in calls:
        owner, guest = owner_guest()
        owner_ok += owner.decide(HA + tool, copy.deepcopy(args)).behavior == "allow"
        guest_ok += guest.decide(HA + tool, copy.deepcopy(args)).behavior == "allow"
    assert len(calls) >= 60 and owner_ok == len(calls) and guest_ok == len(calls), (len(calls), owner_ok, guest_ok)
