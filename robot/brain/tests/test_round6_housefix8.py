"""Round 6, fix round 8 (house commands, the last fix round): the four minor points of the eighth review (S01 to S04,
design/rev-c/round6/CHECK-MIND-6.md, "Eighth review"; the lead's decisions of fix round 8).

S01 (H11): the media class of a search and the media type of play_media are on ONE closed list: the player's own music
and film library is plain; an app class names an app, plain only when it is on H10's list of plain names; every other
class or type (image, directory, url, channel, game, anything unknown, anything that is not a text) is unreadable.
S02: an image entity is a camera's picture: reading it needs the paired phone; a guest hears the security sentence.
S03: AirPlay and Cast (and every mirroring or casting receiver) are not plain inputs.
S04: the camera words keep rule (e) off a plug: a plug whose id or row name carries one takes the phone.

The closed lists of this test are stated ONCE, as data, here, independently of the code.
"""
import copy
import random
import warnings

import pytest

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")

from risha_brain import house_rule  # noqa: E402
from risha_brain.app import house_line as H  # noqa: E402
from risha_brain.app import session as S  # noqa: E402
from risha_brain.policy import ConfirmRequest as R  # noqa: E402

from test_round6_house import HA, make  # noqa: E402

WARN = {"en": "may unlock, disarm or open", "ar": "وقد يفتح ذلك"}   # round 7 wording pass
NOTHING = {"en": "it changes nothing", "ar": "ولن يتغيّر شيء"}
CAMERA_OPENING = {"en": "I'll show", "ar": "سأعرض"}
UNCLASSED_RULE, SECURITY_RULE = "house_unclassed", "house_owner_only"
TV, ATV = "media_player.living_tv", "media_player.apple_tv"

TABLE = {
    "lock.front": {"class": "security", "name": "Front door"},
    "camera.porch": {"class": "security", "name": "Porch"},
    "image.front": {"class": "security", "name": "Front snapshot"},
    "image.garden": {"class": "comfort", "name": "Garden picture"},          # the owner tried to class it comfort
    "sensor.hall_temp": {"class": "security", "name": "Hall temperature"},
    "switch.dvr": {"class": "security", "name": "Recorder"},
    "switch.ipcam_plug": {"class": "security"},
    "switch.rack": {"class": "security", "name": "NVR1 power"},
    "switch.shed": {"class": "security", "name": "مراقبة الحديقة"},          # Arabic: garden surveillance
    "switch.pool_pump": {"class": "security", "name": "Pool pump"},
    "switch.relay_4": {"class": "security"},
    "light.desk": {"class": "comfort", "name": "Desk lamp", "area": "Study"},
    "light.hall": {"class": "comfort", "name": "Hall light", "area": "Hall"},
    "climate.bedroom": {"class": "comfort", "name": "Bedroom AC", "area": "Bedroom"},
    "fan.ceiling": {"class": "comfort", "name": "Ceiling fan", "area": "Bedroom"},
    "cover.kitchen_blind": {"class": "comfort", "device_class": "blind", "name": "Kitchen blind"},
    "media_player.living_tv": {"class": "comfort", "name": "Living TV", "area": "Living room"},
    "media_player.apple_tv": {"class": "comfort", "name": "Apple TV", "area": "Living room"},
    "media_player.kitchen_speaker": {"class": "comfort", "name": "Kitchen speaker", "area": "Kitchen"},
}

# ------------------------------------------------------------------ S01: the closed lists of this test, stated once

# H11 (a): the player's own music and film library (squeezed: no spaces, hyphens or underscores, case folded)
PLAIN_CLASSES = {"album", "artist", "composer", "contributingartist", "track", "playlist", "genre", "podcast", "music",
                 "movie", "episode", "season", "tvshow", "video"}
# H11 (b): the classes that name an app, an input or a source (judged by H10's plain names)
APP_CLASSES = {"app", "apps", "application", "activity", "input", "source"}
# The media type form of T06: its top type is read as a class (audio: music, video: video, image: image)
MIME_PLAIN = {"audio/mpeg": True, "audio/x-scpls": True, "video/mp4": True, "video/mp2t": True, "image/jpeg": False,
              "image/png": False, "image/svg+xml": False}
# The house system's own media classes and media types, as written
HOUSE_MEDIA_CLASSES = ["album", "app", "artist", "channel", "composer", "contributing_artist", "directory", "episode",
                       "game", "genre", "image", "movie", "music", "playlist", "podcast", "season", "track", "tv_show",
                       "url", "video", "apps", "channels", "tvshow"]
MADE_UP_CLASSES = ["camera", "cameras", "snapshot", "feed", "live", "stream", "recording", "clip", "picture", "photo",
                   "nvr", "cctv", "folder", "file", "web", "link", "html", "browser", "screen", "mirror"]
CASE_VARIANTS = ["APP", " Album ", "TV Show", "tv-show", "Music", "IMAGE", "Url", "Channel", "Contributing Artist"]
ALL_CLASSES = HOUSE_MEDIA_CLASSES + MADE_UP_CLASSES + CASE_VARIANTS
NOT_TEXT_CLASSES = [1, None, True, ["app"], {"x": 1}]

LISTED_APPS = ["Netflix", "Spotify", "Apple TV+", "YouTube Music", "Shahid", "Disney+"]
UNLISTED_APPS = ["Plex", "Kodi", "Ring", "Hik-Connect", "Photos", "Blink", "AirPlay", "Cast", "Chrome"]
CAMERA_NAMES = ["Camera", "NVR", "Frigate", "UniFi Protect", "Porch camera", "IPCam2"]
PLAIN_TITLES = ["Back in Black", "Re:Zero", "Simon & Garfunkel", "فيروز", "Mission: Impossible", "24/7 Lo-fi"]
ADDRESSES = ["https://example.com/a.jpg", "/local/snapshots/porch.jpg", "rtsp://cam/1",
             "media-source://camera/camera.porch", "192.168.1.20"]
SEARCH_WORDS = LISTED_APPS + UNLISTED_APPS + CAMERA_NAMES + PLAIN_TITLES + ADDRESSES

# S02: the domains whose read is viewing a camera
CAMERA_DOMAINS = {"camera", "image"}
# S03: receivers that show another device's screen or stream
MIRRORING = ["AirPlay", "Cast", "Chromecast", "Google Cast", "Miracast", "Screen Mirroring", "Smart View", "AirPlay 2",
             "Cast 1", "airplay", "CAST", "Mirror"]
# S04: the camera words (house_rule.CAMERA_SOURCE_WORDS, matched as H10 (2) matches them) in a plug's id or row name
CAMERA_WORD_PLUGS_NO_ROW = ["switch.nvr_power", "switch.dvr_plug", "switch.ipcam", "switch.nvr1", "switch.webcam_power",
                            "switch.frigate_box", "switch.blue_iris_pc", "light.nvr_led", "fan.cctv_rack",
                            "input_boolean.surveillance"]
CAMERA_WORD_PLUGS_ROWS = ["switch.dvr", "switch.ipcam_plug", "switch.rack", "switch.shed"]
PLAIN_PLUGS = ["switch.relay_4", "switch.pool_pump", "switch.spare_plug", "light.porch"]


def owner_guest(switch=True):
    return make("owner", table=TABLE), make("guest", switch=switch, table=TABLE)


def _q(owner, tool, args, d):
    return {lang: S.confirm_question_text(R(HA + tool, copy.deepcopy(args), d.reason, "owner", d.confirm_by), lang,
                                          names=owner.house_table) for lang in ("en", "ar")}


def _phone_and_refused(tool, args, problems, label, owner=None, guest=None):
    """The owner's paired phone (a named camera question or the warning, never "it changes nothing"); a guest with
    the switch on is refused."""
    if owner is None:
        owner, guest = owner_guest()
    d = owner.decide(HA + tool, copy.deepcopy(args))
    if not (d.behavior == "ask" and d.confirm_by == "phone"):
        problems.append((label, "owner", d.behavior, d.confirm_by))
        return
    q = _q(owner, tool, args, d)
    for lang in ("en", "ar"):
        if NOTHING[lang] in q[lang] or not (WARN[lang] in q[lang] or q[lang].startswith(CAMERA_OPENING[lang])):
            problems.append((label, "question", q[lang]))
    g = guest.decide(HA + tool, copy.deepcopy(args))
    if g.behavior != "deny":
        problems.append((label, "guest", g.behavior))


def _result(p, tool, args):
    d = p.decide(HA + tool, copy.deepcopy(args))
    return (d.behavior, d.confirm_by if d.behavior == "ask" else "")


# ------------------------------------------------------------------ S01 (H11)

def test_s01_the_one_list_of_the_code_is_the_stated_one():
    assert set(house_rule.PLAIN_MEDIA_CLASSES) == {"plain", "app"}
    plain, why_p = house_rule.PLAIN_MEDIA_CLASSES["plain"]
    app, why_a = house_rule.PLAIN_MEDIA_CLASSES["app"]
    assert set(plain) == PLAIN_CLASSES and set(app) == APP_CLASSES and why_p and why_a
    assert set(house_rule.APP_TYPES) == APP_CLASSES                  # one list, not two
    assert set(house_rule.MEDIA_CLASS_KEYS) == {"media_class", "media_content_type"}
    assert house_rule.MEDIA_TYPE_TOP_CLASS == {"audio": "music", "video": "video", "image": "image"}


@pytest.mark.parametrize("call", [
    {"name": "Apple TV", "search_query": "Ring", "media_class": "app"},
    {"name": "Apple TV", "search_query": "Porch", "media_class": "image"},
    {"name": "Apple TV", "search_query": "snapshots", "media_class": "directory"},
    {"name": "Apple TV", "search_query": "UniFi Protect", "media_class": "app"},
    {"name": "Apple TV", "search_query": "Porch", "media_class": "url"},
    {"name": "Apple TV", "search_query": "Porch", "media_class": "channel"},
    {"name": "Apple TV", "search_query": "Porch", "media_class": "game"},
])
def test_s01_the_reviews_searches_need_the_phone_and_are_refused_to_a_guest(call):
    problems = []
    _phone_and_refused("HassMediaSearchAndPlay", call, problems, call)
    assert not problems, problems


def test_s01_the_review_f8_calls():
    """F8 of the eighth review: 10 search words x the classes app, image, directory, url, channel, game: every one
    needs the phone and is refused to a guest; with the class video or no class, as before (search words are words)."""
    problems = []
    words = ["Camera", "Cameras", "NVR", "Frigate", "UniFi Protect", "Ring", "Porch", "Doorbell", "snapshots",
             "Front door camera"]
    for cls in ("app", "image", "directory", "url", "channel", "game"):
        for w in words:
            _phone_and_refused("HassMediaSearchAndPlay", {"name": "Apple TV", "search_query": w, "media_class": cls},
                               problems, (cls, w))
    owner, guest = owner_guest()
    for w in words:
        with_video = _result(owner, "HassMediaSearchAndPlay", {"name": "Apple TV", "search_query": w,
                                                               "media_class": "video"})
        bare = _result(owner, "HassMediaSearchAndPlay", {"name": "Apple TV", "search_query": w})
        if with_video != bare:
            problems.append((w, "video", with_video, bare))
    assert not problems, problems


def _expect_search(cls, words):
    """This test's own reading of H11 for a search: "same" (as with no class), "allow" or "phone"."""
    if not isinstance(cls, str):
        return "phone"
    sq = "".join(c for c in cls.casefold() if c not in " -_")
    if sq in PLAIN_CLASSES:
        return "same"
    if sq in APP_CLASSES:
        return "allow" if words in LISTED_APPS else "phone"
    return "phone"


def test_s01_matrix_every_class_and_search_word():
    """The house system's media classes and types, 20 made-up classes, spellings and values that are not a text, x
    plain titles, listed apps, unlisted apps, camera names and addresses: for the owner and a guest with the switch
    on."""
    owner, guest = owner_guest()
    problems = []
    n = 0
    for cls in ALL_CLASSES + NOT_TEXT_CLASSES:
        for words in SEARCH_WORDS:
            n += 1
            args = {"name": "Apple TV", "search_query": words, "media_class": cls}
            want = _expect_search(cls, words)
            if want == "same":
                bare = {"name": "Apple TV", "search_query": words}
                for p in (owner, guest):
                    if _result(p, "HassMediaSearchAndPlay", args) != _result(p, "HassMediaSearchAndPlay", bare):
                        problems.append((cls, words, "not as with no class"))
            elif want == "allow":
                if _result(owner, "HassMediaSearchAndPlay", args) != ("allow", "") or \
                        _result(guest, "HassMediaSearchAndPlay", args) != ("allow", ""):
                    problems.append((cls, words, "a listed app asked"))
            else:
                _phone_and_refused("HassMediaSearchAndPlay", args, problems, (cls, words), owner, guest)
    assert n >= 1500, n
    assert not problems, (len(problems), problems[:5])


def test_s01_matrix_the_media_type_of_play_media_is_the_same_list():
    """The media type of play_media (media_content_type) is judged by the same list (one list, not two)."""
    owner, guest = owner_guest()
    problems = []
    contents = ["spotify:playlist:evening", "Morning Jazz", "Netflix", "Ring", "37i9dQZF1DXcBWIGoYBM5M"]
    for typ in ALL_CLASSES + NOT_TEXT_CLASSES + list(MIME_PLAIN):
        for content in contents:
            args = {"entity_id": ATV, "media_content_id": content, "media_content_type": typ}
            if isinstance(typ, str) and typ in MIME_PLAIN:
                want = "allow" if MIME_PLAIN[typ] else "phone"
            elif not isinstance(typ, str):
                want = "phone"
            else:
                sq = "".join(c for c in typ.casefold() if c not in " -_")
                if sq in PLAIN_CLASSES:
                    want = "allow"
                elif sq in APP_CLASSES:
                    want = "allow" if content == "Netflix" else "phone"
                else:
                    want = "phone"
            if want == "allow":
                if _result(owner, "play_media", args) != ("allow", "") or _result(guest, "play_media", args) != (
                        "allow", ""):
                    problems.append((typ, content, "plain asked"))
            else:
                _phone_and_refused("play_media", args, problems, (typ, content), owner, guest)
    assert not problems, (len(problems), problems[:5])


def test_s01_an_app_search_with_no_words_names_no_app():
    problems = []
    _phone_and_refused("HassMediaSearchAndPlay", {"name": "Apple TV", "media_class": "app"}, problems, "no words")
    assert not problems, problems


def _generated(n=2400, seed=20261219 + 8):
    """Seeded, repeatable: no clock, no unseeded random."""
    rnd = random.Random(seed)
    out = []
    while len(out) < n:
        cls = rnd.choice(ALL_CLASSES + NOT_TEXT_CLASSES + ["", "  "])
        words = rnd.choice(SEARCH_WORDS)
        form = rnd.choice(("Apple TV", ATV))            # round 7 (N1): both in `name`, the only key the real tool has
        args = {"name": form, "search_query": words, "media_class": cls}
        out.append(args)
    return out


def test_s01_generator_repeats_exactly():
    assert _generated() == _generated() and len(_generated()) >= 2000


def test_s01_seeded_generator():
    owner, guest = owner_guest()
    problems = []
    for args in _generated():
        want = _expect_search(args["media_class"], args["search_query"])
        if want == "same":
            bare = {k: v for k, v in args.items() if k != "media_class"}
            for p in (owner, guest):
                if _result(p, "HassMediaSearchAndPlay", args) != _result(p, "HassMediaSearchAndPlay", bare):
                    problems.append((args, "not as with no class"))
        elif want == "allow":
            if _result(owner, "HassMediaSearchAndPlay", args) != ("allow", "") or \
                    _result(guest, "HassMediaSearchAndPlay", args) != ("allow", ""):
                problems.append((args, "a listed app asked"))
        else:
            _phone_and_refused("HassMediaSearchAndPlay", args, problems, args, owner, guest)
    assert not problems, (len(problems), problems[:5])


# ------------------------------------------------------------------ S02: an image entity is a camera's picture

@pytest.mark.parametrize("entity", ["image.front", "image.garden", "image.doorbell", "image.spare_unit"])
@pytest.mark.parametrize("tool", ["get_state", "get_entity_state", "read_state"])
def test_s02_reading_an_image_needs_the_phone_and_a_guest_hears_the_security_sentence(entity, tool):
    owner, guest = owner_guest()
    args = {"entity_id": entity}
    d = owner.decide(HA + tool, copy.deepcopy(args))
    assert d.behavior == "ask" and d.confirm_by == "phone", d
    q = _q(owner, tool, args, d)
    assert q["en"].startswith("I'll show") and q["ar"].startswith("سأعرض الكاميرا"), q
    assert NOTHING["en"] not in q["en"] and NOTHING["ar"] not in q["ar"], q
    g = guest.decide(HA + tool, copy.deepcopy(args))
    assert g.behavior == "deny" and g.rule == SECURITY_RULE, g


def test_s02_the_code_treats_image_like_camera():
    assert set(house_rule.CAMERA_DOMAINS) == CAMERA_DOMAINS
    assert CAMERA_DOMAINS <= set(house_rule.STRICT_DOMAINS)
    r = house_rule.read_call("get_state", {"entity_id": "image.front"}, TABLE, require_rows=True)
    assert r.op == "read" and not house_rule.entity_on_list(r, "image.front")
    owner, _guest = owner_guest()
    assert owner.entity_class("image.garden") == "security"            # an owner's comfort row stays security
    assert owner.entity_class("image.spare_unit") == "security"
    assert "image." not in H.build_house_line(owner)


def test_s02_a_list_of_the_images_is_a_list_of_the_cameras():
    owner, guest = owner_guest()
    for tool, args in (("list_entities", {"domain": "image"}), ("list_entities", {"domain": "camera"})):
        d = owner.decide(HA + tool, copy.deepcopy(args))
        assert d.behavior == "ask" and d.confirm_by == "phone", (args, d)
        assert guest.decide(HA + tool, copy.deepcopy(args)).behavior == "deny"


def test_s02_other_reads_keep_the_crown():
    """Nothing else got stricter: a read of a security sensor keeps the crown hold; a camera's read keeps the phone."""
    owner, _guest = owner_guest()
    assert _result(owner, "get_state", {"entity_id": "sensor.hall_temp"}) == ("ask", "crown_or_phone")
    assert _result(owner, "get_state", {"entity_id": "lock.front"}) == ("ask", "crown_or_phone")
    assert _result(owner, "get_state", {"entity_id": "camera.porch"}) == ("ask", "phone")


# ------------------------------------------------------------------ S03: mirroring and casting receivers

def test_s03_the_code_lists_them_as_never_plain():
    inputs = set(house_rule.PLAIN_SOURCE_NAMES["inputs"][0]) | set(house_rule.PLAIN_SOURCE_NAMES["services"][0])
    for name in MIRRORING:
        assert not house_rule.plain_source_name(name), name
    assert not inputs & set(house_rule.NOT_PLAIN_SOURCE_NAMES)
    assert {"airplay", "cast"} <= set(house_rule.NOT_PLAIN_SOURCE_NAMES)


@pytest.mark.parametrize("name", MIRRORING)
def test_s03_a_mirroring_receiver_needs_the_phone_by_every_route(name):
    problems = []
    _phone_and_refused("select_source", {"entity_id": TV, "source": name}, problems, ("source", name))
    _phone_and_refused("play_media", {"entity_id": TV, "media_content_id": name, "media_content_type": "app"},
                       problems, ("app", name))
    _phone_and_refused("HassMediaSearchAndPlay", {"name": "Living TV", "search_query": name, "media_class": "app"},
                       problems, ("search app", name))
    assert not problems, problems


# ------------------------------------------------------------------ S04: the camera words keep rule (e) off a plug

@pytest.mark.parametrize("entity", CAMERA_WORD_PLUGS_NO_ROW + CAMERA_WORD_PLUGS_ROWS)
def test_s04_a_plug_that_powers_a_camera_or_its_recorder_needs_the_phone(entity):
    owner, guest = owner_guest()
    problems = []
    for tool, args in (("turn_off", {"entity_id": entity}), ("turn_on", {"entity_id": entity}),
                       ("toggle", {"entity_id": entity}), ("HassTurnOff", {"name": entity})):
        d = owner.decide(HA + tool, copy.deepcopy(args))
        if not (d.behavior == "ask" and d.confirm_by == "phone"):
            problems.append((tool, d.behavior, d.confirm_by))
        if guest.decide(HA + tool, copy.deepcopy(args)).behavior != "deny":
            problems.append((tool, "guest"))
    assert not problems, (entity, problems)


@pytest.mark.parametrize("entity", PLAIN_PLUGS)
def test_s04_a_plug_whose_id_and_name_say_nothing_keeps_the_crown(entity):
    """V06 stays as recorded: a plug that says nothing of what it feeds is switched with a crown hold."""
    owner, guest = owner_guest()
    for tool in ("turn_off", "turn_on", "toggle"):
        assert _result(owner, tool, {"entity_id": entity}) == ("ask", "crown_or_phone"), (entity, tool)
        assert guest.decide(HA + tool, {"entity_id": entity}).behavior == "deny"


def test_s04_every_camera_word_of_the_code_keeps_rule_e_off():
    owner, _guest = owner_guest()
    words = list(house_rule.CAMERA_SOURCE_WORDS) + list(house_rule.CAMERA_SOURCE_WORDS_AR)
    assert {"nvr", "dvr", "ipcam", "cctv", "cam", "camera", "doorbell"} <= set(words)
    for w in words:
        table = dict(TABLE, **{"switch.box": {"class": "security", "name": f"{w} power"}})
        p = make("owner", table=table)
        assert _result(p, "turn_off", {"entity_id": "switch.box"}) == ("ask", "phone"), w


# ------------------------------------------------------------------ G2: the plain forms, counted

def g2_calls():
    calls = []
    for cls in sorted(PLAIN_CLASSES) + ["tv_show", "contributing_artist", None]:
        a = {"name": "Apple TV", "search_query": "Back in Black"}
        if cls:
            a["media_class"] = cls
        calls.append(("HassMediaSearchAndPlay", a))
    calls += [("HassMediaSearchAndPlay", {"name": "Kitchen speaker", "search_query": w}) for w in PLAIN_TITLES]
    calls += [("HassMediaSearchAndPlay", {"name": "Apple TV", "search_query": a, "media_class": "app"})
              for a in LISTED_APPS]
    calls += [("select_source", {"entity_id": e, "source": s}) for e in (TV, ATV)
              for s in ("Netflix", "Spotify", "HDMI 1", "TV", "Bluetooth", "Optical", "Radio")]
    calls += [("play_media", {"entity_id": TV, "media_content_id": "spotify:playlist:evening", "media_content_type": t})
              for t in ("music", "playlist", "video", "audio/mpeg")]
    calls += [("play_media", {"entity_id": ATV, "media_content_id": "Netflix", "media_content_type": "app"})]
    calls += [("turn_on", {"entity_id": "light.desk"}), ("turn_off", {"entity_id": "light.hall"}),
              ("turn_on", {"entity_id": "light.desk", "brightness_pct": 40}),
              ("turn_on", {"entity_id": "light.hall", "color_name": "warm white"}),
              ("set_temperature", {"entity_id": "climate.bedroom", "temperature": 23}),
              ("set_hvac_mode", {"entity_id": "climate.bedroom", "hvac_mode": "cool"}),
              ("turn_off", {"entity_id": "climate.bedroom"}),
              ("set_percentage", {"entity_id": "fan.ceiling", "percentage": 40}),
              ("open_cover", {"entity_id": "cover.kitchen_blind"}), ("close_cover", {"entity_id": "cover.kitchen_blind"}),
              ("volume_set", {"entity_id": TV, "volume_level": 0.3}), ("media_pause", {"entity_id": TV})]
    return calls


def test_g2_the_plain_forms_run_with_no_question():
    calls = g2_calls()
    owner, guest = owner_guest()
    asked = [(t, a) for t, a in calls if owner.decide(HA + t, copy.deepcopy(a)).behavior != "allow"]
    refused = [(t, a) for t, a in calls if guest.decide(HA + t, copy.deepcopy(a)).behavior != "allow"]
    assert len(calls) >= 60 and not asked and not refused, (len(calls), asked, refused)
