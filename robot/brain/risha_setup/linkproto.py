"""The link between setupd and mindd: ONE module both sides import (lead's decision 2; design 3.1 to 3.3).

A Unix stream socket served by mindd, newline JSON, one object per line, at most 65,536 bytes with the newline.
Requests `{"id": n, "op": "<verb>", ...args}`; replies `{"id": n, "ok": true, ...}` or `{"id": n, "ok": false,
"error": "<code>"}`; events `{"ev": "<name>", ...}` with no id, after `subscribe`. The first request must be `hello`.
Every argument is checked for its exact JSON type and pattern before anything runs (DS07): a boolean is JSON true or
false (the string "false" is bad_args, never bool() of it), ids match their patterns, numbers are in range, an
unknown argument is bad_args. Standard library only; nothing here imports the rest of either package."""
from __future__ import annotations

import json
import re

PROTO = 1
LINE_MAX = 65536
BAD_LINES_MAX = 3          # three bad lines in 10 s close the connection (3.1)
BAD_LINES_WINDOW_S = 10.0
RECONNECT_S = 2.0          # 3.2
REQUEST_TIMEOUT_S = 5.0    # 3.2

ERRORS = ("bad_line", "unknown_op", "bad_args", "hello_first", "no_question", "stale_question", "not_holder",
          "not_unlocked", "not_fresh", "question_pending", "ring_not_up", "refused", "failed")

PHONE_RE = r"^p_[0-9a-f]{8}$"
QUESTION_RE = r"^[0-9a-f]{16}$"
CODE_RE = r"^[0-9]{6}$"
FINGERPRINT_EYE_RE = r"^[0-9A-F]{4}( [0-9A-F]{4}){3}\n[0-9A-F]{4}( [0-9A-F]{4}){3}$"
ISO_RE = r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:.]+(Z|[+-][0-9]{2}:[0-9]{2})$"
SETUP_TEXTS = ("fingerprint", "presence", "pairing_closed", "phone_paired", "unlocked", "unlock_moved",
               "phone_removed", "phones_signed_out", "name_conflict", "everything_erased", "hold_to_confirm")
RELOAD_PARTS = ("table", "house_devices", "settings", "skills", "servers")
LAYERS = ("ring", "frame", None)


# Type specs: ("bool",), ("int", lo, hi), ("num", lo, hi), ("str", regex, maxlen), ("enum", values),
# ("list", spec, maxlen), ("const", value). Each arg: (spec, required).
def _s(rx, n=256):
    return ("str", rx, n)


PHONE = (_s(PHONE_RE, 10), True)
QUESTION = (_s(QUESTION_RE, 16), True)

# The S1 verbs (design 3.3), then the S3 verbs, so the shapes are fixed now for both sides.
VERBS = {
    "hello": {"args": {"proto": (("int", PROTO, PROTO), True)}, "reply": ("proto", "mode"), "stage": "S1"},
    "status": {"args": {}, "reply": ("name", "battery", "mode", "unlock", "question", "ring"), "stage": "S1"},
    "subscribe": {"args": {}, "reply": (), "stage": "S1"},
    "unlock": {"args": {"phone": PHONE}, "reply": ("left_s",), "stage": "S1"},
    "lock": {"args": {"phone": PHONE}, "reply": (), "stage": "S1"},
    "question": {"args": {"phone": PHONE}, "reply": ("question",), "stage": "S1"},
    "answer": {"args": {"question": QUESTION, "allow": (("bool",), True), "phone": PHONE}, "reply": (),
               "stage": "S1"},
    "reload": {"args": {"phone": PHONE, "what": (("list", ("enum", RELOAD_PARTS), 5), True)},
               "reply": ("loaded", "why"), "stage": "S1"},
    "setup_ring": {"args": {"on": (("bool",), True), "seconds": (("int", 0, 3600), False),
                            "kind": (("enum", ("ring", "frame")), False),
                            "text": (("enum", SETUP_TEXTS), False)}, "reply": (), "stage": "S1"},
    "show_code": {"args": {"code": (_s(CODE_RE, 6), True), "seconds": (("int", 1, 120), True)}, "reply": (),
                  "stage": "S1"},
    "show_fingerprint": {"args": {"text": (_s(FINGERPRINT_EYE_RE, 39), True), "seconds": (("int", 1, 120), True)},
                         "reply": (), "stage": "S1"},
    "clear_setup": {"args": {}, "reply": (), "stage": "S1"},
    "audit": {"args": {"since": (_s(ISO_RE, 40), False), "limit": (("int", 1, 200), False)}, "reply": ("lines",),
              "stage": "S1"},
    "notices_read": {"args": {"since": (_s(ISO_RE, 40), False)}, "reply": ("notices",), "stage": "S1"},
    # S3 (design 3.3): each needs FRESH(phone), re-checked by mindd
    "memory_read": {"args": {"phone": PHONE}, "reply": ("files",), "stage": "S3"},
    "memory_write": {"args": {"phone": PHONE, "file": (_s(r"^[a-z_]{1,32}\.md$", 35), True),
                              "text": (("str", r"(?s)^.*$", 262144), True),
                              "version": (_s(r"^[0-9a-f]{16,64}$", 64), True)}, "reply": (), "stage": "S3"},
    "forgotten_list": {"args": {"phone": PHONE}, "reply": ("notes",), "stage": "S3"},
    "note_restore": {"args": {"phone": PHONE, "id": (_s(r"^[0-9a-f]{16}$", 16), True)}, "reply": (), "stage": "S3"},
    "note_delete": {"args": {"phone": PHONE, "id": (_s(r"^[0-9a-f]{16}$", 16), True)}, "reply": (), "stage": "S3"},
    "erase_everything": {"args": {"phone": PHONE, "confirm": (("const", "ERASE"), True)}, "reply": (),
                         "stage": "S3"},
    "skills_list": {"args": {}, "reply": ("skills",), "stage": "S3"},
    "skill_dry_run": {"args": {"phone": PHONE, "folder": (_s(r"^[A-Za-z0-9_.-]{1,64}$", 64), True)},
                      "reply": ("why",), "stage": "S3"},
    "key_changed": {"args": {"phone": PHONE}, "reply": (), "stage": "S3"},
    "probe_server": {"args": {"phone": PHONE, "server": (_s(r"^[A-Za-z0-9_-]{1,64}$", 64), True)},
                     "reply": ("tools",), "stage": "S3"},
}

# Verbs mindd answers only for FRESH(phone): the holder, unlocked within 300 s, deadline not passed (3.3, R-06).
FRESH_VERBS = frozenset(("reload", "memory_read", "memory_write", "forgotten_list", "note_restore", "note_delete",
                         "erase_everything", "skill_dry_run", "key_changed", "probe_server"))
# Verbs that need the holder and the unlock, not freshness.
HOLDER_VERBS = frozenset(("question", "answer"))

# Events, mindd to setupd (design 3.3; U2's names, DC15)
EVENTS = {
    "asked": ("question", "expires", "left_s", "tool", "confirm_by", "lang", "phone_text", "text"),
    "answered": ("question", "allow", "by"),
    "question_ended": ("question", "why"),
    "unlock_ended": ("why",),
    "crown": ("held_s", "started", "layer"),
    "ring_down": ("why",),
    "notice": ("kind", "text", "ts"),
    "skill_approved": ("question", "name", "folder", "files", "by"),   # S3
}
RING_DOWN_WHY = ("question", "timeout", "cleared")


class LinkError(Exception):
    def __init__(self, code: str, rid=None):
        assert code in ERRORS, code
        super().__init__(code)
        self.code, self.rid = code, rid


def _type_ok(spec, v) -> bool:
    kind = spec[0]
    if kind == "bool":
        return v is True or v is False
    if kind == "int":
        return type(v) is int and spec[1] <= v <= spec[2]
    if kind == "num":
        return type(v) in (int, float) and spec[1] <= v <= spec[2]
    if kind == "str":
        return type(v) is str and len(v) <= spec[2] and re.fullmatch(spec[1], v) is not None
    if kind == "enum":
        return (v is None and None in spec[1]) or (type(v) is str and v in spec[1])
    if kind == "list":
        return type(v) is list and len(v) <= spec[2] and all(_type_ok(spec[1], x) for x in v)
    if kind == "const":
        return type(v) is type(spec[1]) and v == spec[1]
    return False


def check_args(op: str, args: dict) -> None:
    """Raise LinkError('bad_args') unless every argument of `op` has its exact type and no unknown one is sent."""
    if op not in VERBS:
        raise LinkError("unknown_op")
    want = VERBS[op]["args"]
    for k in args:
        if k not in want:
            raise LinkError("bad_args")
    for k, (spec, required) in want.items():
        if k not in args:
            if required:
                raise LinkError("bad_args")
            continue
        if not _type_ok(spec, args[k]):
            raise LinkError("bad_args")


def decode_request(line: bytes):
    """One line from the socket -> (rid, op, args). Raises LinkError with the reply's code and the id when known."""
    if len(line) > LINE_MAX:
        raise LinkError("bad_line")
    try:
        obj = json.loads(line.decode("utf-8"))
    except (ValueError, UnicodeDecodeError, RecursionError):
        raise LinkError("bad_line")
    if not isinstance(obj, dict):
        raise LinkError("bad_line")
    rid = obj.get("id")
    if type(rid) is not int:
        raise LinkError("bad_line")
    op = obj.get("op")
    if type(op) is not str or op not in VERBS:
        raise LinkError("unknown_op", rid)
    args = {k: v for k, v in obj.items() if k not in ("id", "op")}
    try:
        check_args(op, args)
    except LinkError as e:
        raise LinkError(e.code, rid)
    return rid, op, args


def encode(obj: dict) -> bytes:
    data = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"
    if len(data) > LINE_MAX:
        raise LinkError("bad_line")
    return data


def request(rid: int, op: str, **args) -> bytes:
    check_args(op, args)
    return encode({"id": rid, "op": op, **args})


def reply_ok(rid, **fields) -> bytes:
    return encode({"id": rid, "ok": True, **fields})


def reply_error(rid, code: str) -> bytes:
    assert code in ERRORS, code
    return encode({"id": rid, "ok": False, "error": code})


def event(name: str, **fields) -> bytes:
    if name not in EVENTS:
        raise ValueError(f"unknown event {name}")
    extra = set(fields) - set(EVENTS[name])
    if extra:
        raise ValueError(f"event {name}: unknown keys {sorted(extra)}")
    return encode({"ev": name, **fields})


def decode_incoming(line: bytes) -> dict:
    """setupd's side: a reply or an event, as an object. Raises LinkError('bad_line') for anything else."""
    if len(line) > LINE_MAX:
        raise LinkError("bad_line")
    try:
        obj = json.loads(line.decode("utf-8"))
    except (ValueError, UnicodeDecodeError, RecursionError):
        raise LinkError("bad_line")
    if not isinstance(obj, dict):
        raise LinkError("bad_line")
    if "ev" in obj:
        if obj["ev"] not in EVENTS or "id" in obj:
            raise LinkError("bad_line")
    elif type(obj.get("id")) is not int or obj.get("ok") not in (True, False):
        raise LinkError("bad_line")
    elif obj["ok"] is False and obj.get("error") not in ERRORS:
        raise LinkError("bad_line")
    return obj


HELD_MAX_S = 600.0          # a crown hold longer than 10 minutes is not a hold (review S1A-08)
STARTED_PAST_S = 600.0      # a hold reported more than 10 minutes after it started is not acted on
STARTED_AHEAD_S = 5.0       # nor one said to start more than 5 s from now (both read CLOCK_MONOTONIC)

_TEXT = ("str", r"(?s)^.*$", 4096)
_NUM = ("num", -1e12, 1e12)
# The value of every key of every event setupd acts on (review S1A-08). A key listed is required unless it is in
# EVENT_OPTIONAL; a key not listed refuses the event; numbers are finite (num and int specs refuse NaN and Infinity
# by their range test).
EVENT_SPECS = {
    "asked": {"question": _s(QUESTION_RE, 16), "expires": _NUM, "left_s": ("int", 0, 3600),
              "tool": ("str", r"(?s)^.*$", 256), "confirm_by": ("enum", ("phone", "crown_or_phone", "voice_ok")),
              "lang": _s(r"^[a-z]{2}(-[A-Za-z]{2,4})?$", 8), "phone_text": _TEXT, "text": _TEXT},
    "answered": {"question": _s(QUESTION_RE, 16), "allow": ("bool",), "by": _s(r"^[a-z_]{1,32}$", 32)},
    "question_ended": {"question": _s(QUESTION_RE, 16), "why": _s(r"^[a-z_]{1,32}$", 32)},
    "unlock_ended": {"why": _s(r"^[a-z_]{1,32}$", 32)},
    "crown": {"held_s": ("num", 0.0, HELD_MAX_S), "started": _NUM, "layer": ("enum", LAYERS)},
    "ring_down": {"why": ("enum", RING_DOWN_WHY)},
    "notice": {"kind": _s(r"^[a-z_]{1,32}$", 32), "text": _TEXT, "ts": _s(ISO_RE, 40)},
    "skill_approved": {"question": _s(QUESTION_RE, 16), "name": ("str", r"(?s)^.*$", 128),
                       "folder": _s(r"^[A-Za-z0-9_.-]{1,64}$", 64),
                       "files": ("list", ("str", r"(?s)^.*$", 256), 256), "by": _s(r"^[a-z_]{1,32}$", 32)},
}
EVENT_OPTIONAL = {"asked": ("tool", "lang", "phone_text", "text", "left_s"), "notice": ("text", "ts"),
                  "answered": ("by",), "question_ended": ("why",)}


def _finite(v) -> bool:
    return not (type(v) is float and (v != v or v in (float("inf"), float("-inf"))))


def event_ok(ev: dict, now=None) -> bool:
    """Review S1A-08: an event setupd may act on has exactly the keys of its name, each of its type and range."""
    if not isinstance(ev, dict):
        return False
    name = ev.get("ev")
    spec = EVENT_SPECS.get(name) if type(name) is str else None
    if spec is None:
        return False
    for k, v in ev.items():
        if k == "ev":
            continue
        if k not in spec or not _finite(v) or not _type_ok(spec[k], v):
            return False
    for k in spec:
        if k not in ev and k not in EVENT_OPTIONAL.get(name, ()):
            return False
    if name == "crown":
        return crown_event_ok(ev, now)
    return True


def status_checked(st: dict) -> tuple:
    """-> (status, bad): the values of a `status` reply that setupd uses, each kept only in its shape (re-check
    S1A-R106: `question` = "x" was taken as a pending question). `question` is null or an object whose `question` is
    a question id; `name` null or up to 64 characters; `battery` null or a whole percent. `bad` names what was not."""
    out, bad = dict(st), []
    q = st.get("question")
    if q is not None and not (isinstance(q, dict) and set(q) == {"question"}
                              and _type_ok(_s(QUESTION_RE, 16), q["question"])):
        bad.append("question")
    if st.get("name") is not None and not _type_ok(("str", r"(?s)^.*$", 64), st["name"]):
        bad.append("name")
    if st.get("battery") is not None and not _type_ok(("int", 0, 100), st["battery"]):
        bad.append("battery")
    for k in bad:
        out[k] = None
    return out, bad


def crown_event_ok(ev: dict, now=None) -> bool:
    """A crown event setupd may act on: held_s a finite number from 0 to 600, started a finite number no more
    than 5 s after now and no more than 10 minutes before it (when `now`, setupd's mono(), is given), layer one of ring,
    frame or null (review S1A-08: NaN fails every comparison, so finiteness is tested first)."""
    held, started = ev.get("held_s"), ev.get("started")
    if type(held) not in (int, float) or type(started) not in (int, float):
        return False
    if not (_finite(held) and _finite(started)) or not 0 <= held <= HELD_MAX_S:
        return False
    if now is not None and not (now - STARTED_PAST_S <= started <= now + STARTED_AHEAD_S):
        return False
    return ev.get("layer") in LAYERS
