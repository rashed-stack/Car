"""Round 7, stage S1: the shared link module (design 3.1 to 3.3), which both setupd and mindd import."""
import json

import pytest

from risha_setup import linkproto as L

S1_VERBS = {"hello", "status", "subscribe", "unlock", "lock", "question", "answer", "reload", "setup_ring",
            "show_code", "show_fingerprint", "clear_setup", "audit", "notices_read"}
S3_VERBS = {"memory_read", "memory_write", "forgotten_list", "note_restore", "note_delete", "erase_everything",
            "skills_list", "skill_dry_run", "key_changed", "probe_server"}
ERRORS = {"bad_line", "unknown_op", "bad_args", "hello_first", "no_question", "stale_question", "not_holder",
          "not_unlocked", "not_fresh", "question_pending", "ring_not_up", "refused", "failed"}


def test_the_verbs_and_errors_are_the_designs():
    assert {v for v, d in L.VERBS.items() if d["stage"] == "S1"} == S1_VERBS
    assert {v for v, d in L.VERBS.items() if d["stage"] == "S3"} == S3_VERBS
    assert set(L.ERRORS) == ERRORS
    assert L.FRESH_VERBS == {"reload"} | (S3_VERBS - {"skills_list"})


def test_message_names_are_u2s():
    """DC15: U2's names. The question id is `question` on the link (the brain's own event keeps `question_id`)."""
    assert L.EVENTS["asked"] == ("question", "expires", "left_s", "tool", "confirm_by", "lang", "phone_text", "text")
    assert L.EVENTS["answered"] == ("question", "allow", "by")
    assert L.EVENTS["crown"] == ("held_s", "started", "layer")
    assert set(L.VERBS["answer"]["args"]) == {"question", "allow", "phone"}
    assert "audit" in L.VERBS and "audit_read" not in L.VERBS
    assert not any("question_id" in keys for keys in L.EVENTS.values())


@pytest.mark.parametrize("allow", ["false", "true", 0, 1, None, [], {}])
def test_answer_allow_must_be_a_json_boolean(allow):
    with pytest.raises(L.LinkError) as e:
        L.check_args("answer", {"question": "0123456789abcdef", "allow": allow, "phone": "p_0123abcd"})
    assert e.value.code == "bad_args"
    L.check_args("answer", {"question": "0123456789abcdef", "allow": False, "phone": "p_0123abcd"})


@pytest.mark.parametrize("op,args", [
    ("unlock", {"phone": "p_0123ABCD"}), ("unlock", {"phone": "p_0123abc"}), ("unlock", {}),
    ("unlock", {"phone": "p_0123abcd", "extra": 1}), ("answer", {"question": "0123", "allow": True,
                                                                 "phone": "p_0123abcd"}),
    ("show_code", {"code": "12345", "seconds": 10}), ("show_code", {"code": "1234567", "seconds": 10}),
    ("show_code", {"code": "123456", "seconds": 0}), ("show_code", {"code": "123456", "seconds": 121}),
    ("setup_ring", {"on": "true"}), ("setup_ring", {"on": True, "kind": "ring2"}),
    ("setup_ring", {"on": True, "kind": "frame", "text": "anything"}), ("hello", {"proto": 2}),
    ("hello", {"proto": True}), ("audit", {"limit": 201}), ("reload", {"phone": "p_0123abcd", "what": ["x"]}),
    ("show_fingerprint", {"text": "ABCD", "seconds": 5}), ("erase_everything", {"phone": "p_0123abcd",
                                                                               "confirm": "erase"})])
def test_bad_args_refused(op, args):
    with pytest.raises(L.LinkError) as e:
        L.check_args(op, args)
    assert e.value.code == "bad_args"


def test_good_requests_round_trip():
    line = L.request(7, "answer", question="0123456789abcdef", allow=True, phone="p_0123abcd")
    assert L.decode_request(line.rstrip(b"\n")) == (7, "answer", {"question": "0123456789abcdef", "allow": True,
                                                                  "phone": "p_0123abcd"})
    fp = "ABCD 0123 4567 89AB\nCDEF 0123 4567 89AB"
    L.check_args("show_fingerprint", {"text": fp, "seconds": 120})
    L.check_args("setup_ring", {"on": True, "seconds": 0, "kind": "frame", "text": "presence"})


def test_bad_lines():
    for raw, code in ((b"not json", "bad_line"), (b"[1]", "bad_line"), (b'{"op":"status"}', "bad_line"),
                      (b'{"id":"1","op":"status"}', "bad_line"), (b'{"id":1,"op":"rm -rf"}', "unknown_op"),
                      (b'{"id":1}', "unknown_op"), (b"[" * 100000, "bad_line"),
                      (b'{"id":1,"op":"status","x":1}', "bad_args")):
        with pytest.raises(L.LinkError) as e:
            L.decode_request(raw)
        assert e.value.code == code, raw[:20]
    with pytest.raises(L.LinkError):
        L.decode_request(b"{" + b" " * L.LINE_MAX + b"}")
    with pytest.raises(L.LinkError):
        L.encode({"x": "y" * L.LINE_MAX})


def test_events_and_replies_decode():
    assert L.decode_incoming(L.event("crown", held_s=3.0, started=12.5, layer=None)) == {
        "ev": "crown", "held_s": 3.0, "started": 12.5, "layer": None}
    with pytest.raises(ValueError):
        L.event("crown", held_s=3, started=1, layer="ring", extra=1)
    with pytest.raises(L.LinkError):
        L.decode_incoming(b'{"ev":"unknown"}')
    with pytest.raises(L.LinkError):
        L.decode_incoming(b'{"id":1,"ok":false,"error":"made_up"}')
    assert L.decode_incoming(L.reply_error(3, "stale_question"))["error"] == "stale_question"
    assert not L.crown_event_ok({"ev": "crown", "held_s": "3", "started": 1, "layer": "ring"})


def test_linkproto_imports_nothing_of_either_package():
    import ast
    from pathlib import Path
    src = (Path(L.__file__)).read_text()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            assert all(n.split(".")[0] in ("json", "re", "__future__") for n in names), names
