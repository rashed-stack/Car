"""Round 7 (decision 22, R02 of the ninth review of round 6): a media class or a media type given TWICE in one call,
once at the top and once nested in a `data` field, is judged by EVERY value it has, not by the first one only.

H11 (fix round 8 of round 6) reads every value of `media_class` and `media_content_type` at any depth; no test gave a
key twice. These tests do: a plain value beside an unreadable one, in either order, needs the owner's paired phone and
is refused to a guest; two plain values stay plain (so the test cannot pass by refusing every doubled key). A planted
"first value only" reading of H11 fails here (see the round 7 mind record).
"""
import copy
import warnings

import pytest

warnings.filterwarnings("ignore")

from risha_brain import house_rule  # noqa: E402

from test_round6_housefix8 import ATV, HA, _phone_and_refused, _result, owner_guest  # noqa: E402

SEARCH = "HassMediaSearchAndPlay"
WORDS = "Back in Black"
CONTENT = "spotify:playlist:evening"


def _search(top, nested, key="media_class"):
    return {"name": "Apple TV", "search_query": WORDS, "media_class": top, "data": {key: nested}}


def _play(top, nested, key="media_content_type"):
    return {"entity_id": ATV, "media_content_id": CONTENT, "media_content_type": top, "data": {key: nested}}


DOUBLED_UNREADABLE = [
    (SEARCH, _search("music", "image")),
    (SEARCH, _search("image", "music")),
    (SEARCH, _search("video", "directory")),
    (SEARCH, _search("channel", "video")),
    (SEARCH, _search("music", "image", key="media_content_type")),      # the other key of the one list, nested
    ("play_media", _play("music", "image")),
    ("play_media", _play("image", "music")),
    ("play_media", _play("audio/mpeg", "image/jpeg")),
    ("play_media", _play("image/jpeg", "audio/mpeg")),
    ("play_media", _play("music", "url", key="media_class")),
]

DOUBLED_PLAIN = [
    (SEARCH, _search("music", "music")),
    (SEARCH, _search("video", "movie")),
    ("play_media", _play("music", "music")),
    ("play_media", _play("audio/mpeg", "playlist")),
]


@pytest.mark.parametrize("tool,args", DOUBLED_UNREADABLE, ids=[str(i) for i in range(len(DOUBLED_UNREADABLE))])
def test_r02_a_doubled_class_with_one_unreadable_value_needs_the_phone_and_is_refused_to_a_guest(tool, args):
    problems = []
    _phone_and_refused(tool, args, problems, (tool, args))
    assert not problems, problems
    r = house_rule.read_call(tool, copy.deepcopy(args), owner_guest()[0].house_table, require_rows=True)
    if tool == SEARCH:       # round 7 (N1): the real search tool takes no `data` field: that alone needs the phone
        assert "does not take (data)" in r.unreadable, r.unreadable
        return
    assert "media class or type" in r.unreadable, r.unreadable


@pytest.mark.parametrize("tool,args", DOUBLED_PLAIN, ids=[str(i) for i in range(len(DOUBLED_PLAIN))])
def test_r02_a_doubled_class_with_two_plain_values_stays_plain(tool, args):
    if tool == SEARCH:       # round 7 (N1): stricter than before: no shape of the real search tool doubles its class
        problems = []
        _phone_and_refused(tool, args, problems, (tool, args))
        assert not problems, problems
        return
    owner, guest = owner_guest()
    assert _result(owner, tool, args) == ("allow", "")
    assert _result(guest, tool, args) == ("allow", "")


def test_r02_a_doubled_class_that_names_an_app_second_reads_the_search_words_as_an_app():
    """Top class "music", nested class "app": the search words are read as an app's name (H10's closed list), so a
    camera app's name needs the phone, as it does with the class "app" alone."""
    problems = []
    for words in ("Ring", "UniFi Protect", "Frigate"):
        args = {"name": "Apple TV", "search_query": words, "media_class": "music", "data": {"media_class": "app"}}
        _phone_and_refused(SEARCH, args, problems, words)
        alone = {"name": "Apple TV", "search_query": words, "media_class": "app"}
        owner, _ = owner_guest()
        if _result(owner, SEARCH, alone) != ("ask", "phone"):
            problems.append(("alone", words))
    assert not problems, problems
    assert HA.endswith("__")
