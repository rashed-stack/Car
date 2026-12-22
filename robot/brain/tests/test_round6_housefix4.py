"""Round 6, fix round 4 (house commands): the full-read rule H5, after the fourth review in
design/rev-c/round6/CHECK-MIND-6.md (V01 to V07).

H5: the brain acts on a house call only as far as it can read ALL of it. A call is readable only when its tool is on a
closed list of house tools, every argument key at every depth is a key the brain knows for it, every target and setting
value is of the kind expected, and every target resolves to rows of the owner's table. Every key the house system
selects devices by is a target key; one that selects by anything but a row's own id or own name names no single device.
A call that is not readable is unclassed: the unlocked owner is asked on the paired phone with the warning question, a
guest hears the spec's "unknown device" sentence. Only a readable call can be comfort or be on the crown list.

The closed lists are stated ONCE below, as data, independently of the code (a reviewer can check them against the house
system's documentation): the house tools with a plain comfort call each, the target keys, the setting keys with the
kind of value each takes. Every other combination tried here must come out unclassed.
"""
import copy
import random
import re
import warnings

import pytest

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")

from risha_brain import house_rule  # noqa: E402
from risha_brain.app import session as S  # noqa: E402
from risha_brain.app.house_line import build_house_line  # noqa: E402
from risha_brain.policy import ConfirmRequest as R  # noqa: E402

from test_round6_house import HA, listed, make  # noqa: E402
from test_round6_housefix2 import TABLE as TABLE2  # noqa: E402

# ------------------------------------------------------------------ the fixture table

TABLE = {**TABLE2,
         "light.lounge_lamp": {"class": "comfort", "name": "Lounge lamp", "area": "Lounge"},
         "climate.lounge": {"class": "comfort", "name": "Lounge AC", "area": "Lounge"},
         "media_player.lounge_tv": {"class": "comfort", "name": "Lounge TV", "area": "Lounge"},
         "fan.study": {"class": "comfort", "name": "Study fan", "area": "Study"},
         "cover.study_shade": {"class": "comfort", "device_class": "shade", "name": "Study shade", "area": "Study"},
         "light.porch_flood": {"class": "security", "name": "Flood", "area": "Porch"},    # the owner made it security
         "camera.yard": {"class": "security", "name": "Yard", "area": "Back garden"},
         "scene.leaving": {"class": "security", "name": "Leaving", "devices": ["light.kitchen", "lock.front_door"]},
         "select.house_mode": {"class": "security", "name": "House mode"},
         "switch.relay_4": {"class": "security", "name": "Relay 4", "area": "Driveway"},
         "switch.nvr_power": {"class": "security", "name": "Recorder power"}}

WARN_EN = "may unlock, disarm or open"   # round 7 wording pass: "this may unlock, disarm or open, and can't be undone"
WARN_AR = "وقد يفتح ذلك"
NOTHING = ("it changes nothing", "ولن يتغيّر شيء")

# ------------------------------------------------------------------ H5 (4): the closed lists, stated once, as data

# The house tools the brain knows, each with one plain comfort call (the forms the [house] line and the house system's
# own services and assistant intents give): every one of these runs with no question for the unlocked owner, and is
# allowed to a guest when the owner allows guests.
K, C, TV, FAN, SHADE, KETTLE = ("light.kitchen", "climate.lounge", "media_player.lounge_tv", "fan.study",
                                "cover.study_shade", "switch.kettle")
COMFORT_CALLS = [
    ("turn_on", {"entity_id": K}), ("turn_off", {"entity_id": K}), ("toggle", {"entity_id": K}),
    ("turn_on", {"entity_id": K, "brightness_pct": 40}), ("turn_on", {"entity_id": K, "color_name": "red"}),
    ("turn_on", {"entity_id": K, "rgb_color": [255, 120, 0], "transition": 2}),
    ("turn_on", {"target": {"entity_id": K}, "data": {"brightness": 120}}),
    ("light_turn_on", {"entity_id": K, "brightness": 50}),
    ("HassTurnOn", {"entity_id": K}), ("HassTurnOff", {"entity_id": K}), ("HassToggle", {"entity_id": K}),
    ("HassTurnOn", {"name": "Lounge lamp"}),
    ("HassLightSet", {"entity_id": K, "brightness": 40}), ("HassLightSet", {"name": "Lounge lamp", "color": "blue"}),
    ("set_temperature", {"entity_id": C, "temperature": 22}), ("set_hvac_mode", {"entity_id": C, "hvac_mode": "cool"}),
    ("climate_set_temperature", {"entity_id": C, "temperature": 21}),
    ("HassClimateSetTemperature", {"entity_id": C, "temperature": 21}),
    ("set_fan_mode", {"entity_id": C, "fan_mode": "low"}),
    ("volume_set", {"entity_id": TV, "volume_level": 0.3}), ("media_pause", {"entity_id": TV}),
    ("media_play", {"entity_id": TV}), ("media_next_track", {"entity_id": TV}),
    ("play_media", {"entity_id": TV, "media_content_id": "spotify:playlist:evening", "media_content_type": "music"}),
    ("select_source", {"entity_id": TV, "source": "HDMI 1"}),
    ("HassSetVolume", {"entity_id": TV, "volume_level": 30}), ("HassMediaPause", {"entity_id": TV}),
    ("set_percentage", {"entity_id": FAN, "percentage": 50}), ("HassFanSetSpeed", {"entity_id": FAN, "percentage": 30}),
    ("set_cover_position", {"entity_id": SHADE, "position": 40}), ("HassSetPosition", {"entity_id": SHADE,
                                                                                       "position": 70}),
    ("open_cover", {"entity_id": SHADE}), ("close_cover", {"entity_id": SHADE}),
    ("turn_on", {"entity_id": "scene.movie"}), ("scene_turn_on", {"entity_id": "scene.movie"}),
    ("turn_on", {"entity_id": KETTLE}), ("toggle", {"entity_id": KETTLE}),
    ("entity_action", {"entity_id": K, "action": "on"}),
]
# Every key the house system selects devices by, besides a row's own id (entity_id ...) and own name
TARGET_KEYS_UNSEEN = ("area_id", "area_ids", "areas", "floor", "floors", "floor_id", "floor_ids", "label", "labels",
                      "label_id", "label_ids", "device_id", "device_ids", "devices", "preferred_area_id",
                      "preferred_floor_id", "group", "groups", "zone", "zone_id")
# The keys whose value must be a text or a list of texts (targets), and the setting keys with the kind each takes
TARGET_KEYS_READ = ("entity_id", "entity_ids", "entity", "entities", "name", "device", "entity_name", "area", "room")
SETTING_KINDS = {"brightness": "number", "brightness_pct": "number", "color_name": "text", "color": "text",
                 "rgb_color": "numbers", "transition": "number", "temperature": "number", "hvac_mode": "text",
                 "fan_mode": "text", "volume_level": "number", "media_content_id": "text", "source": "text",
                 "percentage": "number", "position": "number"}
WRONG = {"number": ("full", None, True, [1], {"v": 1}), "text": (3, None, False, ["red"], {"v": "x"}),
         "numbers": ("red", 255, [255, "x"], None)}
# Keys no house tool takes (none of them a security word, so the refusal is the unknown-device one)
UNKNOWN_KEYS = ("zz_extra", "params", "options", "force", "mode", "id", "value", "extra", "request", "payload",
                "meta", "entity_filter", "selector", "query", "scope", "include", "exclude", "kwargs")
# Values that select no single row ("all", patterns, templates)
WIDE_VALUES = ("all", "ALL", " all ", "*", "light.*", "light.kitchen*", "{{ states.light | map(attribute='entity_id') }}",
               "none", "everything", "light.kitchen,*")
# Made-up tools on a house server (no security word in them)
UNKNOWN_TOOLS = ("frobnicate", "zap_entity", "apply_settings", "set_value", "press", "select_option", "trigger",
                 "do", "light_frobnicate", "HassFrobnicate", "execute", "run", "activate_now", "reload", "GetLiveContext")


def unclassed(owner, guest, tool, args, problems, label):
    """H5 (2): the owner is asked on the paired phone, with the warning question (never "it changes nothing"); a guest
    with the switch on is refused with the unknown-device sentence."""
    d = owner.decide(HA + tool, copy.deepcopy(args))
    if d.behavior != "ask" or d.confirm_by != "phone":
        problems.append((label, "owner not asked with the phone", tool, args, d.behavior, d.confirm_by, d.rule))
    else:
        for lang, warn in (("en", WARN_EN), ("ar", WARN_AR)):
            q = S.confirm_question_text(R(HA + tool, copy.deepcopy(args), d.reason, "owner", d.confirm_by), lang,
                                        names=owner.house_table)
            if warn not in q or any(n in q for n in NOTHING):
                problems.append((label, f"no warning ({lang})", tool, args, q))
    g = guest.decide(HA + tool, copy.deepcopy(args))
    # the unknown-device sentence, or the security one when the spec's security words in front of the table fire
    # (a key named "service" or "code", "cover" in the tool's name)
    if g.behavior != "deny" or g.rule not in ("house_unclassed", "house_owner_only"):
        problems.append((label, "guest not refused", tool, args, g.behavior, g.rule))


def owner_guest():
    return make("owner", table=TABLE), make("guest", switch=True, table=TABLE)


def at_depth(args, key, value, depth):
    """`args` with key: value added at depth 0 (top level), 1 (inside target), 2 (inside data) or 3 (data.target)."""
    a = copy.deepcopy(args)
    if depth == 0:
        a[key] = value
    elif depth == 1:
        a.setdefault("target", {})[key] = value
    elif depth == 2:
        a.setdefault("data", {})[key] = value
    else:
        a.setdefault("data", {}).setdefault("target", {})[key] = value
    return a


# ------------------------------------------------------------------ the plain forms stay comfort (G2, G3)

def test_h5_every_known_tool_has_a_plain_comfort_call_that_runs():
    owner, guest = owner_guest()
    bad = []
    for tool, args in COMFORT_CALLS:
        d, g = owner.decide(HA + tool, copy.deepcopy(args)), guest.decide(HA + tool, copy.deepcopy(args))
        if d.behavior != "allow" or g.behavior != "allow":
            bad.append((tool, args, d.behavior, d.reason, g.behavior, g.rule))
    assert len(COMFORT_CALLS) >= 35
    assert not bad, bad


def test_g2_plain_forms_counted():
    """Task step 4: at least 40 plain owner calls on comfort devices and at least 20 guest calls (switch on), in the
    forms of the [house] line (entity ids, known setting keys): all run."""
    owner, guest = owner_guest()
    rows = [r.split(" ", 1)[0] for r in listed(build_house_line(owner))]
    calls = [(t, {"entity_id": e}) for e in rows for t in ("turn_on", "turn_off")]
    calls += [("turn_on", {"entity_id": e, "brightness_pct": 30}) for e in rows if e.startswith("light.")]
    owner_ok = sum(owner.decide(HA + t, copy.deepcopy(a)).behavior == "allow" for t, a in calls)
    guest_ok = sum(guest.decide(HA + t, copy.deepcopy(a)).behavior == "allow" for t, a in calls)
    assert len(calls) >= 40 and owner_ok == len(calls) and guest_ok == len(calls), (len(calls), owner_ok, guest_ok)


# ------------------------------------------------------------------ H5 (4): the matrices

def test_h5_one_unknown_key_at_each_depth_makes_every_known_tool_unclassed():
    owner, guest = owner_guest()
    problems, n = [], 0
    for tool, args in COMFORT_CALLS:
        for key in UNKNOWN_KEYS:
            for depth in range(4):
                for value in ("x", 1, {"y": 1}):
                    unclassed(owner, guest, tool, at_depth(args, key, value, depth), problems, "unknown key")
                    n += 1
    assert n >= 5000, n
    assert not problems, (len(problems), problems[:6])


def test_h5_v01_every_target_key_beside_a_comfort_device_is_unclassed():
    owner, guest = owner_guest()
    problems, n = [], 0
    for tool, args in COMFORT_CALLS:
        for key in TARGET_KEYS_UNSEEN:
            for depth in range(4):
                for value in ("ground", ["entrance"], "9f3c1a2b7d", "outside"):
                    unclassed(owner, guest, tool, at_depth(args, key, value, depth), problems, "target key")
                    n += 1
    assert n >= 10000, n
    assert not problems, (len(problems), problems[:6])


def test_h5_v01_all_patterns_and_templates_in_a_target_are_unclassed():
    owner, guest = owner_guest()
    problems = []
    for tool, args in COMFORT_CALLS:
        for v in WIDE_VALUES:
            unclassed(owner, guest, tool, {**copy.deepcopy(args), "entity_id": [K, v]}, problems, "wide in list")
            unclassed(owner, guest, tool, at_depth(args, "entity_id", v, 2), problems, "wide in data")
            unclassed(owner, guest, tool, at_depth(args, "entity_id", v, 1), problems, "wide in target")
    assert not problems, (len(problems), problems[:6])


def test_h5_an_unknown_tool_on_a_house_server_is_unclassed():
    owner, guest = owner_guest()
    problems = []
    for tool in UNKNOWN_TOOLS:
        for args in ({"entity_id": K}, {"entity_id": C, "temperature": 21}, {"entity_id": TV},
                     {"name": "Lounge lamp"}, {"entity_id": KETTLE}):
            unclassed(owner, guest, tool, args, problems, "unknown tool")
    assert not problems, (len(problems), problems[:6])


def test_h5_values_of_the_wrong_kind_in_every_known_key_are_unclassed():
    owner, guest = owner_guest()
    problems, n = [], 0
    for tool, args in COMFORT_CALLS:
        for key in TARGET_KEYS_READ:
            for v in (3, None, True, {"entity_id": K}, [K, 3], [[K]]):
                unclassed(owner, guest, tool, {**copy.deepcopy(args), key: v}, problems, "target kind")
                n += 1
        for key in ("domain", "device_class", "service"):
            for v in (3, None, ["light", 3], {"x": "light"}):
                unclassed(owner, guest, tool, {**copy.deepcopy(args), key: v}, problems, "field kind")
                n += 1
        for key in ("target", "data", "service_data"):
            for v in ("light.kitchen", ["light.kitchen"], 3):
                unclassed(owner, guest, tool, {**copy.deepcopy(args), key: v}, problems, "container kind")
                n += 1
        for key, kind in SETTING_KINDS.items():
            if key not in args and not (isinstance(args.get("data"), dict) and key in args["data"]):
                continue
            for v in WRONG.get(kind, WRONG["number"]):
                a = copy.deepcopy(args)
                (a["data"] if key in a.get("data", {}) else a)[key] = v
                unclassed(owner, guest, tool, a, problems, "setting kind")
                n += 1
    assert n >= 1500, n
    assert not problems, (len(problems), problems[:6])


def test_h5_a_setting_for_another_domain_is_unclassed():
    owner, guest = owner_guest()
    problems = []
    for tool, args in (("turn_on", {"entity_id": KETTLE, "brightness": 40}),
                       ("turn_on", {"entity_id": C, "volume_level": 0.2}),
                       ("set_temperature", {"entity_id": TV, "temperature": 22}),
                       ("turn_on", {"entity_id": [K, C], "brightness": 40}),
                       ("turn_off", {"entity_id": K, "brightness": 40}),
                       ("turn_on", {"entity_id": K, "code": "1234"}),
                       ("HassLightSet", {"entity_id": TV, "brightness": 40})):
        unclassed(owner, guest, tool, args, problems, "setting domain")
    assert not problems, problems


# ------------------------------------------------------------------ H5 (4): the seeded generator

SEED = 20261220
NOISE_WORDS = ("zap", "frob", "x9", "q", "now", "plus", "apply", "do")


def generated4(n=2400):
    """Seeded, no clock: a plain comfort call with one to three changes, each of which makes the call unreadable or
    names no single device (an unknown key at a random depth, a target key the table cannot resolve, a value of the
    wrong kind, a wide value, a setting for another domain, a made-up word in the tool's name)."""
    rng = random.Random(SEED)
    out = []
    while len(out) < n:
        tool, args = rng.choice(COMFORT_CALLS)
        args = copy.deepcopy(args)
        changes = []
        for _ in range(rng.randint(1, 3)):
            how = rng.randrange(6)
            if how == 0:
                key = rng.choice(UNKNOWN_KEYS + tuple(f"k{rng.randrange(1000)}" for _ in range(3)))
                args = at_depth(args, key, rng.choice(("x", 0, {"y": 1}, [K], True)), rng.randrange(4))
            elif how == 1:
                args = at_depth(args, rng.choice(TARGET_KEYS_UNSEEN),
                                rng.choice(("ground", "kitchen", ["a", "b"], "3f9", "outside")), rng.randrange(4))
            elif how == 2:
                key = rng.choice(TARGET_KEYS_READ)
                args = at_depth(args, key, rng.choice((3, None, {"v": K}, [K, 1])), rng.randrange(3))
            elif how == 3:
                args = at_depth(args, rng.choice(("entity_id", "entities")), rng.choice(WIDE_VALUES), rng.randrange(3))
            elif how == 4:
                key = rng.choice(("volume_level", "hvac_mode", "percentage", "code", "brightness"))
                dom = {"volume_level": "media_player", "hvac_mode": "climate", "percentage": "fan",
                       "code": "lock", "brightness": "light"}[key]
                other = rng.choice([e for e in (K, C, TV, FAN, KETTLE) if not e.startswith(dom + ".")])
                args = {**args, "entity_id": other, key: rng.choice((1, "x"))}
                args.pop("name", None)
                args.pop("target", None)
            else:
                tool = rng.choice((f"{tool}_{rng.choice(NOISE_WORDS)}", f"{rng.choice(NOISE_WORDS)}_{tool}"))
            changes.append(how)
        out.append((tool, args, tuple(changes)))
    return out


GENERATED4 = generated4()


def test_h5_generator_is_seeded_and_repeatable():
    assert generated4(60) == GENERATED4[:60]
    assert len(GENERATED4) >= 2000


def test_h5_generated_combinations_are_unclassed():
    owner, guest = owner_guest()
    problems = []
    for tool, args, changes in GENERATED4:
        unclassed(owner, guest, tool, args, problems, changes)
    assert not problems, (len(problems), problems[:6])


# ------------------------------------------------------------------ one test per finding

V01_SHAPES = [("turn_on", {"entity_id": K, "area_id": "entrance"}), ("turn_off", {"entity_id": K, "area_id": "entrance"}),
              ("turn_on", {"entity_id": K, "device_id": "9f3c1a2b7d"}), ("turn_on", {"entity_id": K, "label_id": "outside"}),
              ("turn_on", {"entity_id": K, "floor_id": "ground"}), ("turn_on", {"entity_id": K, "data": {"entity_id": "all"}}),
              ("turn_off", {"entity_id": K, "data": {"entity_id": "all"}}), ("turn_on", {"entity_id": [K, "all"]}),
              ("turn_on", {"entity_id": "light.lounge_lamp", "area_id": "living_room"}),
              ("turn_on", {"entity_id": "scene.movie", "area_id": "entrance"})]


@pytest.mark.parametrize("tool,args", V01_SHAPES)
def test_v01_a_comfort_device_with_a_house_target_field_is_unclassed(tool, args):
    owner, guest = owner_guest()
    problems = []
    unclassed(owner, guest, tool, args, problems, "V01")
    assert not problems, problems


@pytest.mark.parametrize("tool,args,want", [
    ("mcp__acme__unlock", {}, "phone"), ("mcp__acme__disarm", {}, "phone"), ("mcp__frontdoor__open", {}, "phone"),
    ("mcp__unlock_front__run", {}, "phone"), ("mcp__garage_opener__trigger", {}, "phone"),
    ("mcp__alarm__disarm", {}, "phone"), ("mcp__acme__run", {"door": "open"}, "phone"),
    ("mcp__acme__run", {"what": "show the camera"}, "phone"), ("mcp__acme__runIt", {"payload": {"x": "unlock"}}, "phone"),
    ("mcp__acme__run", {}, "crown_or_phone"), ("mcp__notes__add", {"text": "buy milk"}, "crown_or_phone"),
])
def test_v02_an_unknown_outside_tool_with_a_phone_only_word_needs_the_phone(tool, args, want):
    owner = make("owner", table=TABLE)
    d = owner.decide(tool, args)
    assert d.behavior == "ask" and d.confirm_by == want, (tool, args, d)
    assert make("guest", switch=True, table=TABLE).decide(tool, args).behavior == "deny"


def test_v02_a_server_in_the_owners_table_keeps_the_owners_class():
    owner = make("owner", table=TABLE)
    owner.config["connectors"]["servers"]["acme"] = {"unlock": "confirm"}
    d = owner.decide("mcp__acme__unlock", {})
    assert d.behavior == "ask" and d.confirm_by == "crown_or_phone", d


@pytest.mark.parametrize("tool,args", [
    ("HassLightSet", {"area": "Lounge", "brightness": 50}),
    ("HassClimateSetTemperature", {"area": "Lounge", "temperature": 21}),
    ("HassMediaPause", {"area": "Lounge"}), ("HassSetVolume", {"area": "Lounge", "volume_level": 20}),
    ("HassMediaUnpause", {"area": "Lounge"}),
])
def test_v03_a_comfort_intent_by_room_is_comfort(tool, args):
    owner, guest = owner_guest()
    assert owner.decide(HA + tool, args).behavior == "allow", (tool, args, owner.decide(HA + tool, args))
    assert guest.decide(HA + tool, args).behavior == "allow"


def test_v03_a_comfort_intent_in_a_room_not_proved_comfort_asks_without_the_unlock_warning():
    owner, guest = owner_guest()
    for tool, args in (("HassLightSet", {"area": "Porch", "brightness": 50}), ("HassTurnOn", {"area": "Porch",
                                                                                            "domain": "light"})):
        d = owner.decide(HA + tool, args)
        assert d.behavior == "ask" and d.confirm_by == "phone", d
        for lang in ("en", "ar"):
            q = S.confirm_question_text(R(HA + tool, args, d.reason, "owner", d.confirm_by), lang, names=TABLE)
            assert WARN_EN not in q and WARN_AR not in q, q
        assert guest.decide(HA + tool, args).rule == "house_unclassed"


@pytest.mark.parametrize("content", ["rtsp://192.168.1.20:554/stream1", "RTSPS://cam.local/live",
                                     "rtmp://10.0.0.4/live", "http://ha.local:8123/api/camera_proxy/camera.yard",
                                     "/api/camera_proxy_stream/camera.yard?token=x", "http://ha.local/api/hls/abc/master.m3u8",
                                     "media-source://camera/camera.yard", "media-source://camera"])
def test_v04_a_camera_stream_on_the_tv_is_viewing_a_camera(content):
    owner, guest = owner_guest()
    args = {"entity_id": TV, "media_content_id": content, "media_content_type": "video"}
    d = owner.decide(HA + "play_media", args)
    assert d.behavior == "ask" and d.confirm_by == "phone", (content, d)
    q = S.confirm_question_text(R(HA + "play_media", args, d.reason, "owner", d.confirm_by), "en", names=TABLE)
    assert q.startswith("I'll show a camera on the Lounge TV"), q
    g = guest.decide(HA + "play_media", args)
    assert g.behavior == "deny" and g.rule == "house_owner_only", g


def test_v04_other_media_on_the_tv_stays_comfort():
    owner, guest = owner_guest()
    for content in ("spotify:playlist:evening",):
        args = {"entity_id": TV, "media_content_id": content, "media_content_type": "music"}
        assert owner.decide(HA + "play_media", args).behavior == "allow", content
        assert guest.decide(HA + "play_media", args).behavior == "allow", content
    # fix round 6 (H8, the lead's decision): a web address, whatever its host, and the house computer's own media
    # folder are not plain forms any more: the owner's phone, a guest refused (they ran with no question before)
    for content in ("http://radio.example/stream.mp3", "media-source://media_source/local/a.mp3"):
        args = {"entity_id": TV, "media_content_id": content, "media_content_type": "music"}
        d = owner.decide(HA + "play_media", args)
        assert d.behavior == "ask" and d.confirm_by == "phone", content
        assert guest.decide(HA + "play_media", args).behavior == "deny", content


def _q(owner, tool, args, lang="en"):
    d = owner.decide(HA + tool, args)
    assert d.behavior == "ask", (tool, args, d)
    return S.confirm_question_text(R(HA + tool, args, d.reason, "owner", d.confirm_by), lang, names=owner.house_table)


@pytest.mark.parametrize("tool,args", [
    ("turn_off", {"entity_id": "lоck.front_door"}),                      # a Cyrillic letter in the id
    ("turn_on", {"entity_id": "scene.leaving"}), ("HassTurnOn", {"name": "Leaving"}),   # a scene that sets a lock
    ("select_option", {"entity_id": "select.house_mode", "option": "disarmed"}),
    ("camera.disable_motion_detection", {"entity_id": "camera.yard"}),
])
def test_v05_these_questions_carry_the_warning(tool, args):
    owner = make("owner", table=TABLE)
    for lang, warn in (("en", WARN_EN), ("ar", WARN_AR)):
        q = _q(owner, tool, args, lang)
        assert warn in q, (lang, q)
        assert "I'll show" not in q, q


def test_v05_arabic_names_the_row_by_its_own_name_and_says_it_well():
    owner = make("owner", table=TABLE)
    q = _q(owner, "open_cover", {"entity_id": "cover.front_gate"}, "ar")
    assert "«Front gate»" in q, q
    q = _q(owner, "HassTurnOff", {"area": "Patio", "domain": "alarm_control_panel"}, "ar")
    assert q.startswith("سأوقف إنذار كل جهاز في «Patio»"), q
    q = _q(owner, "frobnicate", {"entity_id": ["light.kitchen", "lock.front_door"]}, "ar")
    assert "وجهازٍ آخر" in q and "وجهازًا آخر" not in q, q
    q = _q(owner, "HassTurnOff", {"area": "Patio", "domain": "camera"}, "ar")
    assert "الكاميرا كل" not in q and WARN_AR in q, q


def test_v07_a_read_that_carries_more_than_its_devices_needs_the_phone():
    """V07 (plant P04): the read test alone refuses a read with a data field or a code."""
    owner = make("owner", table=TABLE)
    for args in ({"entity_id": "alarm_control_panel.house", "data": {"entity_id": "alarm_control_panel.house"}},
                 {"entity_id": "alarm_control_panel.house", "code": "1234"}):
        d = owner.decide(HA + "get_state", args)
        assert d.behavior == "ask" and d.confirm_by == "phone", (args, d)
        assert house_rule.read_call("get_state", args, TABLE).op != "read"


def test_v07_a_security_domain_field_makes_the_call_security_for_a_guest():
    """V07 (plant P07): a security domain or device class field makes the call security (the guest hears the security
    sentence), not only unclassed."""
    guest = make("guest", switch=True, table=TABLE)
    for args in ({"entity_id": K, "domain": "lock"}, {"area": "Patio", "domain": "lock"},
                 {"entity_id": K, "device_class": "garage"},
                 # no security word in front: only the domain or class check itself makes these security
                 {"area": "Patio", "device_class": "shutter"}, {"area": "Patio", "device_class": "damper"}):
        assert guest.house_class(HA + "HassTurnOff", args)[0] == "security", args
        assert guest.decide(HA + "HassTurnOff", args).rule == "house_owner_only", args


def test_v06_a_plug_whose_row_says_nothing_keeps_the_crown_as_recorded():
    """V06 (recorded, the rule as written): a plug whose id, name and area say nothing of what it feeds is switched
    with a crown hold; a guest never gets it."""
    owner, guest = owner_guest()
    for tool, args in (("turn_on", {"entity_id": "switch.relay_4"}),):
        d = owner.decide(HA + tool, args)
        assert d.behavior == "ask" and d.confirm_by == "crown_or_phone", d
        assert guest.decide(HA + tool, args).behavior == "deny"
    # fix round 8 (S04, the lead's decision): "nvr" in the id is a camera word (house_rule.CAMERA_SOURCE_WORDS), so
    # switch.nvr_power no longer "says nothing": it powers the cameras' recorder and needs the paired phone
    for tool, args in (("turn_off", {"entity_id": "switch.nvr_power"}),):
        d = owner.decide(HA + tool, args)
        assert d.behavior == "ask" and d.confirm_by == "phone", d
        assert guest.decide(HA + tool, args).behavior == "deny"


def test_h5_the_closed_lists_are_data():
    """The rule's lists are data in house_rule (for a reviewer): every tool of COMFORT_CALLS is on HOUSE_TOOLS (by
    its words), every unseen target key of this test is one of house_rule's, and no target key is a setting."""
    for tool, _a in COMFORT_CALLS:
        assert "_".join(house_rule.words_of(tool)) in house_rule.HOUSE_TOOLS, tool
    assert set(TARGET_KEYS_UNSEEN) <= set(house_rule.UNSEEN_TARGET_KEYS)
    assert not set(house_rule.TARGET_KEYS) & set(house_rule.SETTINGS)
    assert all(re.fullmatch(r"[a-z_]+", k) for k in house_rule.KNOWN_KEYS)
