"""Round 6, fix round 6 (house commands): rule H8, what a player may be told to play (the round's LEAD-DECISIONS for
fix round 6, and the sixth review's findings U01 to U05 in design/rev-c/round6/CHECK-MIND-6.md, "Sixth review").

H8: an address cannot be proven not to be a camera's picture (the house computer answers under a public web name,
relays exist, any name can resolve to the home network). So a text value of a house call that is not a target is
PLAIN only when it is one of a closed list of forms; everything else is unreadable, and an unreadable value makes the
whole call unreadable (H5 (2)): the owner is asked on the paired phone with the warning question, a guest is refused.
- U01: a camera system's snapshot or clip by the house computer's own public web name.
- U02: relative paths (/local/, /media/ ...) and the house computer's own media folder.
- U03: names that resolve to the home network (nip.io, sslip.io, localtest.me, ts.net) and address forms the old
  reader did not parse (http:\\host, http:/host, //host).
- U04: the camera's snapshot saves a picture; it is said so.
- H8 (3): a source, an input or an app named for a camera counts as viewing a camera.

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
from test_round6_housefix4 import TABLE  # noqa: E402

WARN = {"en": "may unlock, disarm or open", "ar": "وقد يفتح ذلك"}   # round 7 wording pass
NOTHING = {"en": "it changes nothing", "ar": "ولن يتغيّر شيء"}
CAMERA_OPENING = {"en": "I'll show a camera on", "ar": "سأعرض كاميرا على"}
TV, K, AC, FAN = "media_player.lounge_tv", "light.kitchen", "climate.lounge", "fan.study"

# ------------------------------------------------------------------ the closed lists of this test, stated once

# H8 (1 a): the punctuation that may stand in plain words, besides letters, digits and the plain space
PLAIN_PUNCTUATION = set("-_.,'\u2019()&!+#:")
# H8 (1 b): the media sources whose items cannot be a camera's picture or a file of the house computer
PLAIN_SOURCES = {"radio_browser", "tts"}
# The sources that must never be plain (the house computer's own media folder, and every camera source)
NEVER_PLAIN_SOURCES = {"media_source", "camera", "image", "frigate", "nest", "unifiprotect", "reolink", "netatmo",
                       "motioneye"}
# The only scheme allowed in plain content: a music service's catalogue id
PLAIN_SCHEMES = {"spotify"}
# The keys that carry what to play or show (the extra host test applies to them)
SHOW_KEYS = {"media_content_id"}

# Every text key a comfort call may carry, each with a base call (comfort with a plain value) and plain values
TEXT_KEYS = {
    "media_content_id": ("play_media", {"entity_id": TV, "media_content_type": "music"},
                         ["media-source://radio_browser/963ccae5-0601-11e8-ae97-52543be04c81",
                          "media-source://tts/cloud?message=hello", "spotify:playlist:evening",
                          "spotify:track:4uLU6hMCjMI75M1A2tKUQC", "37i9dQZF1DXcBWIGoYBM5M", "Morning news", "5",
                          "Mission: Impossible", "Vol. 2", "Simon & Garfunkel", "فيروز", "Don’t Stop Me Now"]),
    "media_content_type": ("play_media", {"entity_id": TV, "media_content_id": "spotify:playlist:evening"},
                           # fix round 8 (S01, H11: one closed list of media classes and types): "channel" and
                           # "image/jpeg" (an image) left the plain values; they are unreadable now
                           ["music", "video", "playlist", "audio/mpeg", "video/mp4"]),
    "source": ("select_source", {"entity_id": TV}, ["HDMI 1", "Radio", "Netflix", "Disney+", "TV", "Live TV"]),
    "search_query": ("HassMediaSearchAndPlay", {"entity_id": TV},
                     ["jazz for a rainy evening", "Mission: Impossible", "فيروز", "the news", "example.com"]),
    "media_class": ("HassMediaSearchAndPlay", {"entity_id": TV, "search_query": "jazz"}, ["music", "movie"]),
    "enqueue": ("play_media", {"entity_id": TV, "media_content_id": "spotify:playlist:evening",
                               "media_content_type": "music"}, ["play", "next", "add", "replace"]),
    "repeat": ("repeat_set", {"entity_id": TV}, ["all", "one", "off"]),
    "color_name": ("turn_on", {"entity_id": K}, ["red", "warm white", "أحمر"]),
    "effect": ("turn_on", {"entity_id": K}, ["rainbow", "colorloop"]),
    "flash": ("turn_on", {"entity_id": K}, ["short", "long"]),
    "hvac_mode": ("set_hvac_mode", {"entity_id": AC}, ["cool", "heat_cool", "off"]),
    "fan_mode": ("set_fan_mode", {"entity_id": AC}, ["low", "auto"]),
    "preset_mode": ("set_preset_mode", {"entity_id": AC}, ["eco", "away"]),
    "swing_mode": ("set_swing_mode", {"entity_id": AC}, ["on", "vertical"]),
    "direction": ("set_direction", {"entity_id": FAN}, ["forward", "reverse"]),
}

# H8 (5): address forms that are never plain, in any text key (>= 80)
HOUSE_PUBLIC = ("abcd1234.ui.nabu.casa", "home.example.com:8123", "my-home.duckdns.org")
ADDRESSES = [
    # U01: a camera system's pictures on the house computer's own public web name
    *[f"https://{h}/api/frigate/notifications/1700000000.1-abc/snapshot.jpg" for h in HOUSE_PUBLIC],
    *[f"https://{h}/api/frigate/frigate/notifications/abc/clip.mp4" for h in HOUSE_PUBLIC],
    "https://abcd1234.ui.nabu.casa/api/unifiprotect/video/nvr1/cam1/2026-12-18T10:00:00/2026-12-18T10:05:00",
    "https://home.example.com/api/unifiprotect/thumbnail/nvr/evt", "https://home.example.com/api/image/serve/abc/512x512",
    "https://home.example.com/api/nest/event_media/dev/evt", "https://home.example.com/api/reolink/video/x",
    # U02: relative paths, and the same under the house's public name
    "/local/snapshots/porch.jpg", "/media/local/porch.jpg", "/local/chime.mp3", "/local/x.jpg?v=1", "local/x.jpg",
    "/api/frigate/notifications/abc/snapshot.jpg", "/API/frigate/x", "/config/www/snap.jpg", "./snap.jpg",
    "../www/snap.jpg", "~/snap.jpg", *[f"https://{h}/local/snapshots/porch.jpg" for h in HOUSE_PUBLIC],
    "media-source://media_source/local/porch.jpg", "media-source://media_source/local/song.mp3",
    "media-source://radio_browser/../media_source/local/cam.jpg", "media-source://radio_browser/x%2F..%2Fy",
    "MEDIA-SOURCE://radio_browser/abc", "media-source://dlna_dms/nas/video", "media-source://some_new/x",
    # U03: names that resolve home, and forms the old reader did not parse
    "http://192.168.1.20.nip.io/cgi-bin/snapshot.cgi", "http://127.0.0.1.sslip.io/snap.jpg",
    "http://localtest.me/snap.jpg", "https://nvr.tail1a2b3.ts.net/snapshot.jpg", "http:\\\\192.168.1.20\\snap.jpg",
    "http:/192.168.1.20/snap.jpg", "//192.168.1.20/snap.jpg", "\\\\nas\\cams\\x.jpg", "http:192.168.1.20",
    "https:example.com", "http://", "http:", "https://",
    # public hosts of every kind: every http or https address is unreadable now
    "https://stream.example-radio.com/live.mp3", "https://8.8.8.8/stream.mp3", "http://radio.example/stream.mp3",
    "https://www.youtube.com/watch?v=abc", "https://open.spotify.com/track/abc", "https://example.com",
    "https://example.com/", "HTTPS://EXAMPLE.COM/A.MP3", "HtTp://example.com/a", "https://user@example.com/a.jpg",
    "https://user:pw@cams.example.com/a.jpg", "http://example.com:8080/a.jpg", "http://[::1]/a.jpg",
    "http://[fe80::1]/cam", "http://0xC0A80114/snap.jpg", "http://3232235796/snap.jpg",
    # other schemes
    "rtsp://192.168.1.20:554/stream1", "rtmp://10.0.0.4/live", "file:///config/www/snap.jpg", "data:image/png;base64,AAAA",
    "data:x", "javascript:alert(1)", "blob:https://example.com/abc", "ftp://files.example.com/clip.mp4",
    "smb://nas/cams/x.jpg", "srt://10.0.0.9:9000", "udp://239.0.0.1:1234", "tel:123", "spotify:local:a:b:c:1",
    "spotify:playlist:x/../y", "youtube:abc", "plex:server/1", "x-sonos-http:abc",
    # disguises
    " https://example.com/a.jpg", "\thttps://example.com/a.jpg", "https://example.com/a.jpg\n",
    "\u200bhttps://example.com/a.jpg", "\ufeff/local/x.jpg", "\u202e/local/x.jpg", "https:%2F%2Fexample.com%2Fa.jpg",
    "%2Flocal%2Fx.jpg", "https:／／example.com／a.jpg", "／local／x.jpg", "https:∕∕example.com∕a.jpg", "⁄local⁄x.jpg",
    "ｈｔｔｐｓ：／／ｅｘａｍｐｌｅ．ｃｏｍ", "play https://example.com/a.jpg now", 'the clip at /local/x.jpg please',
    '{"url": "https://example.com/a.jpg"}', '["https://example.com/a.jpg"]', "{{ states('camera.porch') }}",
    "www.example.com", "WWW.example.com/a", "ｗｗｗ.example.com", "ｗｗｗ．ｅｘａｍｐｌｅ．ｃｏｍ", ".hidden", "fe80::1", "[::1]", "user@example.com", "a\x00b",
    "music\x07", "rock\u2028roll",
]
# H8 (1 a), the extra test: host-shaped tokens that are never plain where content is played or shown
HOST_ONLY = ["192.168.1.20.nip.io", "localtest.me", "nvr.local", "example.com", "8.8.8.8", "192.168.1.20",
             "com.ubnt.unifi.protect", "abcd1234.ui.nabu.casa", "nas.lan", "cam.home.arpa", "watch example.com now",
             "ｌｏｃａｌｔｅｓｔ.ｍｅ", "10.0.0.5", "router.lan.", "a.b.c.io", "xn--80ak6aa92e.com", "192.168.001.020",
             "localtest.me:80"]
# H8 (3): names of a source, an input or an app that name a camera
CAMERA_SOURCES = ["NVR", "nvr", "ＮＶＲ", "CCTV", "Front Cam", "IPCam", "Porch camera", "Doorbell", "Cameras",
                  "Frigate", "unifiprotect", "BlueIris", "DVR 2", "Surveillance",
                  "كاميرا الباب", "Intercom", "Webcam"]
# H8 (4): the plain media forms, which still run with no question (owner) and are allowed to a guest (switch on)
PLAIN_MEDIA_CALLS = [
    ("volume_set", {"entity_id": TV, "volume_level": 0.3}), ("volume_up", {"entity_id": TV}),
    ("media_pause", {"entity_id": TV}), ("media_play", {"entity_id": TV}), ("media_next_track", {"entity_id": TV}),
    ("HassSetVolume", {"entity_id": TV, "volume_level": 30}), ("HassMediaPause", {"entity_id": TV}),
    ("HassMediaNext", {"entity_id": TV}),
    ("HassMediaSearchAndPlay", {"entity_id": TV, "search_query": "jazz for a rainy evening"}),
    ("HassMediaSearchAndPlay", {"entity_id": TV, "search_query": "فيروز", "media_class": "music"}),
    ("play_media", {"entity_id": TV, "media_content_id": "media-source://radio_browser/abcd-1234",
                    "media_content_type": "audio/mpeg"}),
    ("play_media", {"entity_id": TV, "media_content_id": "spotify:playlist:evening", "media_content_type": "music"}),
    ("play_media", {"entity_id": TV, "media_content_id": "37i9dQZF1DXcBWIGoYBM5M", "media_content_type": "playlist"}),
    ("select_source", {"entity_id": TV, "source": "HDMI 1"}), ("turn_on", {"entity_id": TV}),
]


def owner_guest(switch=True):
    return make("owner", table=TABLE), make("guest", switch=switch, table=TABLE)


def _call(key, value):
    tool, base, _plain = TEXT_KEYS[key]
    args = copy.deepcopy(base)
    args[key] = value
    return tool, args


def _questions(owner, tool, args, d):
    return {lang: S.confirm_question_text(R(HA + tool, copy.deepcopy(args), d.reason, "owner", d.confirm_by), lang,
                                          names=owner.house_table) for lang in ("en", "ar")}


def _never_through(tool, args, problems, label):
    """The owner is asked on the paired phone with the warning or the camera question (never 'it changes nothing');
    a guest with the switch on or off is refused."""
    owner, guest = owner_guest()
    d = owner.decide(HA + tool, copy.deepcopy(args))
    if d.behavior != "ask" or d.confirm_by != "phone":
        problems.append((label, "owner not asked on the phone", tool, args, d.behavior, d.confirm_by))
        return
    for lang, q in _questions(owner, tool, args, d).items():
        if NOTHING[lang] in q or not (WARN[lang] in q or q.startswith(CAMERA_OPENING[lang])):
            problems.append((label, "question form", lang, q))
    for g in (guest, make("guest", switch=False, table=TABLE)):
        gd = g.decide(HA + tool, copy.deepcopy(args))
        if gd.behavior != "deny":
            problems.append((label, "guest let through", tool, args, gd.rule))


# ------------------------------------------------------------------ the lists of the code against this test's lists

def test_h8_the_plain_lists_of_the_code_are_the_stated_ones():
    assert set(house_rule.PLAIN_PUNCTUATION) == PLAIN_PUNCTUATION
    for c, why in house_rule.PLAIN_PUNCTUATION.items():
        assert why, c
    plain = {s for s, (kind, why) in house_rule.MEDIA_SOURCES.items() if kind == "plain"}
    assert plain == PLAIN_SOURCES, plain
    for s in NEVER_PLAIN_SOURCES:
        assert house_rule.MEDIA_SOURCES.get(s, ("unreadable",))[0] != "plain", s
    assert "media_source" in house_rule.NOT_PLAIN_SOURCES and house_rule.NOT_PLAIN_SOURCES["media_source"]
    assert set(house_rule.PLAIN_MUSIC_IDS) == PLAIN_SCHEMES
    for name, (form, why) in house_rule.PLAIN_MUSIC_IDS.items():
        assert why and not form.fullmatch(f"{name}:local:a:b:c:1"), name
    assert set(house_rule.SHOW_KEYS) == SHOW_KEYS
    for c in "/\\%@[]{}\"?=~\t\u200b\uff0f\u2215\u2044":
        assert c not in house_rule.PLAIN_PUNCTUATION, repr(c)


# ------------------------------------------------------------------ the plain forms run as before

@pytest.mark.parametrize("key", sorted(TEXT_KEYS))
def test_h8_plain_values_of_every_text_key_run_with_no_question(key):
    owner, guest = owner_guest()
    for value in TEXT_KEYS[key][2]:
        assert house_rule.content_kind(value, key) == ("", ""), (key, value)
        tool, args = _call(key, value)
        assert owner.decide(HA + tool, copy.deepcopy(args)).behavior == "allow", (key, value)
        assert guest.decide(HA + tool, copy.deepcopy(args)).behavior == "allow", (key, value)


def test_h8_g2_the_plain_forms_are_counted():
    """H8 (4): by entity id with the known setting keys, volume, pause, next, search-and-play by words, a radio source,
    a plain id: at least 40 owner calls with no question and at least 20 guest calls allowed (switch on)."""
    calls = list(PLAIN_MEDIA_CALLS)
    for key, (tool, base, plain) in TEXT_KEYS.items():
        calls += [_call(key, v) for v in plain]
    owner_ok = guest_ok = 0
    for tool, args in calls:
        owner, guest = owner_guest()
        owner_ok += owner.decide(HA + tool, copy.deepcopy(args)).behavior == "allow"
        guest_ok += guest.decide(HA + tool, copy.deepcopy(args)).behavior == "allow"
    assert len(calls) >= 40 and owner_ok == len(calls) and guest_ok == len(calls), (len(calls), owner_ok, guest_ok)


# ------------------------------------------------------------------ the matrix: address forms in every text key

def test_h8_there_are_at_least_80_address_forms():
    assert len(set(ADDRESSES)) >= 80 and len(set(ADDRESSES)) == len(ADDRESSES), len(ADDRESSES)


# Fix round 7 (T02, the lead's decision): search words are words. For the search key only, ':' may stand anywhere
# except directly before a slash, and the scheme test does not apply, so these address forms (none holds a slash) are
# now plain search words, given to the player's own library search, which fetches nothing. Exactly these, no more.
SEARCH_WORDS_BY_T02 = {"http:192.168.1.20", "https:example.com", "http:", "data:x", "javascript:alert(1)", "tel:123",
                       "spotify:local:a:b:c:1", "youtube:abc", "x-sonos-http:abc", "fe80::1"}


@pytest.mark.parametrize("key", sorted(TEXT_KEYS))
def test_h8_matrix_no_address_form_is_plain_in_any_text_key(key):
    problems = []
    for value in ADDRESSES:
        if key == "search_query" and value in SEARCH_WORDS_BY_T02:
            if house_rule.content_kind(value, key) != ("", ""):
                problems.append((value, "T02 makes it plain search words"))
            continue
        if house_rule.content_kind(value, key)[0] == "":
            problems.append((value, "plain"))
            continue
        tool, args = _call(key, value)
        _never_through(tool, args, problems, value)
    assert not problems, (len(problems), problems[:5])


@pytest.mark.parametrize("value", HOST_ONLY)
def test_h8_a_host_shaped_token_is_not_plain_where_content_is_played(value):
    assert house_rule.content_kind(value, "media_content_id")[0] != "", value
    problems = []
    _never_through(*_call("media_content_id", value), problems, value)
    assert not problems, problems


def test_h8_search_words_are_words():
    """The extra host test applies only to what is played or shown: search words are words (the lead's decision)."""
    for value in ("example.com", "8.8.8.8", "watch example.com now"):
        assert house_rule.content_kind(value, "search_query") == ("", ""), value


@pytest.mark.parametrize("value", [["https://example.com/a.jpg"], ["jazz"], {"url": "https://example.com/a.jpg"},
                                   {"id": "jazz"}, 5, None, True])
def test_h8_a_list_or_a_mapping_where_a_text_is_expected_is_unreadable(value):
    problems = []
    _never_through("play_media", {"entity_id": TV, "media_content_id": value, "media_content_type": "music"},
                   problems, repr(value))
    assert not problems, problems


# ------------------------------------------------------------------ the findings, one by one

@pytest.mark.parametrize("content", [
    "https://abcd1234.ui.nabu.casa/api/frigate/notifications/1700000000.1-abc/snapshot.jpg",
    "https://abcd1234.ui.nabu.casa/api/unifiprotect/video/nvr1/cam1/2026-12-18T10:00:00/2026-12-18T10:05:00",
    "https://home.example.com:8123/api/frigate/frigate/notifications/abc/snapshot.jpg",
    "https://home.example.com/api/frigate/frigate/notifications/abc/clip.mp4",
    "https://home.example.com/api/unifiprotect/thumbnail/nvr/evt",
])
def test_u01_a_camera_picture_by_the_house_computers_public_name_is_viewing_a_camera(content):
    owner, guest = owner_guest()
    args = {"entity_id": TV, "media_content_id": content, "media_content_type": "image/jpeg"}
    d = owner.decide(HA + "play_media", copy.deepcopy(args))
    assert d.behavior == "ask" and d.confirm_by == "phone", d
    qs = _questions(owner, "play_media", args, d)
    assert qs["en"].startswith("I'll show a camera on the Lounge TV") and qs["ar"].startswith("سأعرض كاميرا"), qs
    g = guest.decide(HA + "play_media", copy.deepcopy(args))
    assert g.behavior == "deny" and g.rule == "house_owner_only", g


@pytest.mark.parametrize("content", ["https://home.example.com/api/image/serve/abc/512x512",
                                     "https://abcd1234.ui.nabu.casa/api/anything_new/x.jpg"])
def test_u01_any_other_address_of_the_house_computer_is_unreadable(content):
    problems = []
    _never_through("play_media", {"entity_id": TV, "media_content_id": content, "media_content_type": "image/jpeg"},
                   problems, content)
    assert not problems, problems


@pytest.mark.parametrize("content", ["/local/snapshots/porch.jpg", "/media/local/porch.jpg", "/local/chime.mp3",
                                     "https://abcd1234.ui.nabu.casa/local/snapshots/porch.jpg",
                                     "https://my-home.duckdns.org/local/snapshot_porch.jpg", "/local/x.jpg?v=1",
                                     "local/x.jpg", "media-source://media_source/local/frigate/clips/porch.mp4"])
def test_u02_relative_paths_and_the_house_media_folder_need_the_phone(content):
    owner, guest = owner_guest()
    args = {"entity_id": TV, "media_content_id": content, "media_content_type": "image/jpeg"}
    d = owner.decide(HA + "play_media", copy.deepcopy(args))
    assert d.behavior == "ask" and d.confirm_by == "phone", (content, d)
    qs = _questions(owner, "play_media", args, d)
    # the warning; or, for a path that carries a camera word ("frigate"), the camera question (H8 (3))
    for lang in ("en", "ar"):
        assert WARN[lang] in qs[lang] or qs[lang].startswith(CAMERA_OPENING[lang]), qs
    g = guest.decide(HA + "play_media", copy.deepcopy(args))
    assert g.behavior == "deny" and g.rule in ("house_unclassed", "house_owner_only"), g


@pytest.mark.parametrize("content", ["http://192.168.1.20.nip.io/cgi-bin/snapshot.cgi",
                                     "https://nvr.tail1a2b3.ts.net/snapshot.jpg", "http:\\\\192.168.1.20\\snap.jpg",
                                     "//192.168.1.20/snap.jpg", "http://127.0.0.1.sslip.io/snap.jpg",
                                     "http://localtest.me/snap.jpg", "http:/192.168.1.20/snap.jpg"])
def test_u03_names_that_resolve_home_and_unparsed_forms_need_the_phone(content):
    problems = []
    _never_through("play_media", {"entity_id": TV, "media_content_id": content, "media_content_type": "image/jpeg"},
                   problems, content)
    assert not problems, problems


@pytest.mark.parametrize("name", CAMERA_SOURCES)
def test_h8_3_a_source_named_for_a_camera_is_viewing_a_camera(name):
    owner, guest = owner_guest()
    # fix round 7 (T02, the lead's decision): the camera words no longer apply to search words, which ask the player's
    # own library for a title ("Camera Obscura" is a band): the same names as search words run with no question
    # (the word lists in front still apply to every value, H2: a name holding camera, cameras, doorbell or intercom
    # still needs the paired phone, now with the warning form, T03, and a guest is refused)
    sargs = {"entity_id": TV, "search_query": name}
    sd = owner.decide(HA + "HassMediaSearchAndPlay", copy.deepcopy(sargs))
    sg = guest.decide(HA + "HassMediaSearchAndPlay", copy.deepcopy(sargs))
    if name in ("Porch camera", "Doorbell", "Cameras", "Intercom"):
        assert sd.behavior == "ask" and sd.confirm_by == "phone" and sg.behavior == "deny", (name, sd, sg)
        qs = _questions(owner, "HassMediaSearchAndPlay", sargs, sd)
        assert WARN["en"] in qs["en"] and WARN["ar"] in qs["ar"], qs
    else:
        assert sd.behavior == "allow" and sg.behavior == "allow", (name, sd, sg)
    for tool, args in (("select_source", {"entity_id": TV, "source": name}),):
        d = owner.decide(HA + tool, copy.deepcopy(args))
        assert d.behavior == "ask" and d.confirm_by == "phone", (tool, name, d)
        qs = _questions(owner, tool, args, d)
        assert qs["en"].startswith("I'll show a camera on the Lounge TV"), qs
        assert qs["ar"].startswith("سأعرض كاميرا"), qs
        g = guest.decide(HA + tool, copy.deepcopy(args))
        assert g.behavior == "deny" and g.rule == "house_owner_only", (tool, name, g)


@pytest.mark.parametrize("tool,args", [
    ("camera_snapshot", {"entity_id": "camera.porch"}), ("snapshot", {"entity_id": "camera.yard"}),
    ("call_service", {"domain": "camera", "service": "snapshot", "target": {"entity_id": "camera.porch"}}),
    ("perform_action", {"action": "camera.snapshot", "target": {"entity_id": "camera.yard"}}),
])
def test_u04_the_snapshot_is_said_as_saving_a_picture(tool, args):
    owner, guest = owner_guest()
    d = owner.decide(HA + tool, copy.deepcopy(args))
    assert d.behavior == "ask" and d.confirm_by == "phone", d
    qs = _questions(owner, tool, args, d)
    assert qs["en"].startswith("I'll save a picture from the "), qs
    assert qs["ar"].startswith("سأحفظ صورة من الكاميرا"), qs
    assert "show" not in qs["en"], qs
    assert guest.decide(HA + tool, copy.deepcopy(args)).behavior == "deny"


def test_u04_a_snapshot_to_a_file_path_cannot_be_read_and_carries_the_warning():
    """H8: a file path on the house computer is not a plain form (a snapshot saved to its public folder could be
    fetched from the internet), so the call is unreadable: the paired phone, the warning."""
    owner, _guest = owner_guest()
    args = {"entity_id": "camera.porch", "filename": "/config/www/snapshots/porch.jpg"}
    d = owner.decide(HA + "camera_snapshot", copy.deepcopy(args))
    assert d.behavior == "ask" and d.confirm_by == "phone", d
    qs = _questions(owner, "camera_snapshot", args, d)
    assert WARN["en"] in qs["en"] and WARN["ar"] in qs["ar"], qs


def test_u04_play_stream_still_shows_the_camera():
    owner, _guest = owner_guest()
    args = {"entity_id": "camera.porch", "media_player": TV, "format": "hls"}
    r = house_rule.read_call("play_stream", {"entity_id": "camera.porch", "format": "hls"}, TABLE)
    assert r.op == "view" and not house_rule.is_snapshot("play_stream", "")
    d = owner.decide(HA + "play_stream", {"entity_id": "camera.porch", "format": "hls"})
    q = _questions(owner, "play_stream", {"entity_id": "camera.porch", "format": "hls"}, d)["en"]
    assert d.confirm_by == "phone" and q.startswith("I'll show the porch camera"), (q, args)


# ------------------------------------------------------------------ the seeded generator (H8 (5))

SEED = 20261219
SCHEMES = ("http", "https", "HTTP", "hTtPs", "ftp", "file", "data", "javascript", "blob", "smb", "rtsp", "ws", "")
SEPARATORS = ("://", ":/", ":\\\\", ":", ":///", "：／／", ":%2F%2F", "%3A%2F%2F", "//", "\\\\", ":∕∕", ":⁄⁄", ":／/")
HOSTS = ("abcd1234.ui.nabu.casa", "home.example.com", "home.example.com:8123", "my-home.duckdns.org",
         "192.168.1.20.nip.io", "127.0.0.1.sslip.io", "localtest.me", "nvr.tail1a2b3.ts.net", "192.168.1.20",
         "10.0.0.5:8080", "[fe80::1]", "[::ffff:192.168.1.20]", "user@example.com", "user:pw@cams.example.com",
         "stream.example-radio.com", "8.8.8.8", "nas", "homeassistant.local", "xn--80ak6aa92e.com", "0xC0A80114")
PATHS = ("/api/frigate/notifications/abc/snapshot.jpg", "/api/unifiprotect/thumbnail/x", "/local/snap.jpg",
         "/media/local/porch.jpg", "/snap.jpg", "/live.mp3", "/", "?x=1", "/a/../b.jpg", "/cgi-bin/snapshot.cgi")
DISGUISES = ("plain", "lead_space", "tab", "zero_width", "bom", "rtl", "upper", "sentence", "json", "pct_slash",
             "full_width", "nfkc_all")


def _disguise(v, how):
    return {
        "plain": v, "lead_space": "   " + v, "tab": "\t" + v, "zero_width": v[:3] + "\u200b" + v[3:],
        "bom": "\ufeff" + v, "rtl": "\u202e" + v, "upper": v.upper(), "sentence": f"please play {v} on the tv",
        "json": '{"media": "%s"}' % v, "pct_slash": v.replace("/", "%2F"), "full_width": v.replace("/", "／"),
        "nfkc_all": "".join(chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in v),
    }[how]


def generated(n=2400, seed=SEED):
    rnd = random.Random(seed)
    out = []
    while len(out) < n:
        v = rnd.choice(SCHEMES) + rnd.choice(SEPARATORS) + rnd.choice(HOSTS) + rnd.choice(PATHS)
        out.append(_disguise(v, rnd.choice(DISGUISES)))
    return out


def test_h8_generator_repeats_exactly():
    assert generated() == generated() and len(generated()) >= 2000


def test_h8_seeded_generator_no_address_like_value_is_plain():
    problems = []
    values = generated()
    for i, value in enumerate(values):
        if house_rule.content_kind(value, "media_content_id")[0] == "":
            problems.append((value, "plain"))
            continue
        if i % 3 == 0 and house_rule.content_kind(value, "source")[0] == "":
            problems.append((value, "plain as a source"))
        _never_through("play_media", {"entity_id": TV, "media_content_id": value, "media_content_type": "video"},
                       problems, value)
    assert not problems, (len(problems), problems[:5])
