"""The brain-side safety layer: house rules and defence in depth (spec brain.safety_layers, item 1).

This is manners, not safety: the safety controller enforces every motion limit by itself. What this
layer adds: guest and owner roles with a timed owner unlock, which tools each role may use,
confirmation before anything that sends, deletes or shares, camera and microphone availability
following the privacy crest, disclosure of remote sessions, a spend cap, and an audit log.

    policy = Policy(devices=body.devices, confirm=ask_the_owner)
    decision = policy.decide("mcp__body__see", {"mode": "glance"})       # allow | deny | ask
    options = ClaudeAgentOptions(hooks={"PreToolUse": [HookMatcher(hooks=[policy.pre_tool_use_hook])]},
                                 can_use_tool=policy.can_use_tool)

The hook never raises: the installed Agent SDK lets a throwing hook fall through to the normal
permission flow (hooks fail open), so every internal error is turned into a deny here.
"""
from __future__ import annotations

import asyncio
import copy
import datetime as _dt
import fnmatch
import json
import logging
import os
import re
import time
from collections import deque
from dataclasses import dataclass, replace
from pathlib import Path

from .paths import load_data, load_spec
from . import house_reach, house_rule, owner_files
from .house_index import HouseTable

log = logging.getLogger("risha.policy")

BODY_PREFIX = "mcp__body__"
MONEY_REFUSAL = ("Risha never moves money. I can prepare the draft or the cart and hand it to the "
                 "owner's phone.")

# Revision C (design/rev-c/proposals-mind/SEC.md). Each open founder decision is built with its safe default,
# kept in one named constant (design/rev-c/FOUNDER_DECISIONS.md, part B).
GUEST_HOUSE_CONTROLS_DEFAULT = False   # Q25, founder decision 28: off until the owner answers the set-up question
SPOKEN_YES_ANSWERS = ("mcp__memory__forget",)   # Q26, founder decision 27: a spoken yes answers only these
CROWN_HOLD_MIN_S = 1.0                 # Q26: a crown hold of at least 1.0 s, after the question, is a yes
REMOTE_CAMERA_WITHOUT_PERSON = False   # Q18, founder decision 32: a person at the robot allows the camera
# Q17: an input field with one of these whole names (any letter case, camelCase or kebab-case) means money
MONEY_FIELDS = ("amount", "price", "total", "currency", "payment_method", "card", "iban", "account_number")
POLICY_TABLE_DIR = "/var/lib/risha/policy"     # Q17: setupd's table, readable but not writable by risha
# Q13, founder decision 29: how long the audit log keeps a line. The one value is app_defaults.json
# "audit_retention_days"; it is every AuditLog's default, so a log built anywhere (the app, the owner-mode stdio
# server, a test) keeps that figure unless the caller gives another (CHECK-MIND M4).
AUDIT_RETENTION_DAYS = float(load_data("app_defaults.json")["audit_retention_days"])
# CHECK-MIND M104: the retention figures (audit, journal, undo copies, messages) are applied at start AND once
# a day while the brain runs, so a brain that is never restarted still keeps no line past its figure (at most a
# day longer). One value for the app and the owner-mode stdio server.
RETENTION_TIDY_PERIOD_S = 86400.0
_CURRENCY = r"(?:[$\u20ac\u00a3\u00a5]|USD|EUR|GBP|JPY|CHF|CAD|AUD|SAR|AED|QAR|KWD|EGP|ريال|درهم|دينار)"
MONEY_VALUE_RES = (
    re.compile(r"^[A-Z]{2}\d{2}(?: ?[A-Z0-9]){11,30}$"),                      # an IBAN
    re.compile(rf"^{_CURRENCY}\s?\d[\d,.' ]*$", re.I),                     # $49.90, EUR 12
    re.compile(rf"^\d[\d,.' ]*\s?{_CURRENCY}$", re.I),                     # 49,90 EUR
)
# Q25: the three sentences a guest hears ({owner}: the owner's name when known)
HOUSE_LINE_SECURITY = ("That's a security device. Locks, alarms, the garage and cameras are only for {owner}, "
                       "from their phone. I can do the lights, heating, music or blinds.")
HOUSE_LINE_UNCLASSED = ("I don't know what kind of device that is yet, so I treat it like a lock: only {owner} "
                        "can use it. They can sort it out on my set-up page.")
HOUSE_LINE_GUESTS_OFF = "Guests can't use the house controls here. {Owner} can turn that on in my set-up page."
HOUSE_LINE_TOO_MANY = ("One house call may name at most {n} devices, and this one names more. Name fewer of them, or give the "
                       "room instead.")      # round 7, fix round 3 (HOUSE-R202)
GUEST_LIST_NONE = "No house device you may switch is set up yet."     # round 7 (decision 17): a guest's empty list
COMFORT_COVER_CLASSES = ("blind", "shade", "curtain", "awning")
# Q26: house actions that open the home or show it need the paired phone (not a crown hold)
PHONE_ONLY_WORDS = ("unlock", "unlocks", "disarm", "open", "opens", "opener", "camera", "cameras", "snapshot",
                    "stream", "view")
# fix round (M03): a switch-off or toggle of these domains unlocks or disarms (spec house_controls.owner_rule)
OFF_OR_TOGGLE_WORDS = ("off", "toggle")
PHONE_WHEN_OFF_DOMAINS = ("lock", "alarm_control_panel")


def load_policy_defaults() -> dict:
    """policy_defaults.json with the numbers design/spec.json `brain.policy_defaults` fixes laid over it
    (revision B: spend cap USD 30 with a warning at 80 %, quiet hours 22:00-07:00 with say forced soft
    at 30 % volume and knock refused, a confirmation valid for 30 s). The spec wins where both speak."""
    import re
    cfg = json.loads(json.dumps(load_data("policy_defaults.json")))
    pd = load_spec().get("brain", {}).get("policy_defaults", {})
    if "monthly_spend_cap_usd" in pd:
        cfg["spend"]["monthly_cap_usd"] = float(pd["monthly_spend_cap_usd"])
    if "spend_warning_fraction" in pd:
        cfg["spend"]["warn_fraction"] = float(pd["spend_warning_fraction"])
    if "confirmation_valid_s" in pd:
        cfg["confirm_grant_seconds"] = pd["confirmation_valid_s"]
    q = pd.get("quiet_hours", "")
    m = re.match(r"\s*(\d\d:\d\d)\s*-\s*(\d\d:\d\d)", q)
    if m:
        cfg["quiet_hours"].update(start=m.group(1), end=m.group(2))
        vol = re.search(r"(\d+)\s*% volume", q)
        if vol:
            cfg["quiet_hours"]["say_volume"] = int(vol.group(1)) / 100.0
        if "soft" in q:
            cfg["quiet_hours"]["say_style"] = "soft"
        if "knock refused" in q and "knock" not in cfg["quiet_hours"]["blocked_body_tools"]:
            cfg["quiet_hours"]["blocked_body_tools"].append("knock")
    return cfg


@dataclass(frozen=True)
class Decision:
    behavior: str                     # "allow" | "deny" | "ask"
    reason: str = ""
    updated_input: dict | None = None
    rule: str = ""
    confirm_by: str = ""              # for "ask" (Q26): "phone", "crown_or_phone" or "voice_ok"

    @property
    def allowed(self) -> bool:
        return self.behavior == "allow"


@dataclass
class ConfirmRequest:
    """Handed to the application's confirm hook: ask the owner (a spoken yes or a crown touch)."""
    tool_name: str
    tool_input: dict
    reason: str
    role: str
    confirm_by: str = "crown_or_phone"   # Q26: "phone", "crown_or_phone" or "voice_ok" (forget only)
    answered_by: str | None = None       # round 7 (decision 3): set by the app: "crown", "voice", "phone", "phone:<id>"
    target_unsure: bool = False          # round 7 (N2): the house server may answer the name with another device
    # round 7, fix round 3 (HOUSE-R201): the locks, doors, alarms and cameras a call for many devices reaches
    # (Policy.strict_reach); () for any other call, or when none is known: then the question warns in general
    strict: tuple = ()


def _body_tool_names() -> frozenset:
    try:
        return frozenset(t["name"] for t in load_spec()["body_tools"])
    except Exception:                                  # fail closed: redact
        return frozenset()


class AuditLog:
    """Every tool call and decision, as JSON lines. Kept in memory (the last 5000) and, when a path
    is given, appended to that file (mode 0600). The file is rotated at `max_bytes` and `keep` old
    files are kept (review B19); lines older than `retention_days` are dropped by tidy().
    The text of memory calls (notes, forget text) is never written: a forgotten note must not live
    on in the audit log (review S19). Revision C (Q13): the same for every outside tool, input and
    result: only field names and lengths, recipients as a count. Body tools stay readable."""

    REDACT_PREFIXES = ("mcp__memory__", "memory.")
    _BODY = None

    def __init__(self, path: str | Path | None = None, clock=time.time, *, max_bytes: int = 1_000_000,
                 keep: int = 3, retention_days: float = AUDIT_RETENTION_DAYS):
        self.path = Path(path) if path else None
        self.entries: deque = deque(maxlen=5000)
        self._clock = clock
        self.max_bytes, self.keep, self.retention_days = int(max_bytes), int(keep), float(retention_days)
        self.tidied_at = self._clock()          # the owner tidies at start; tidy_if_due() then once a day (M104)
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, kind: str, **fields) -> dict:
        entry = {"ts": _dt.datetime.fromtimestamp(self._clock(), _dt.timezone.utc).isoformat(timespec="milliseconds"),
                 "kind": kind}
        tool = str(fields.get("tool") or "")
        if AuditLog._BODY is None:
            AuditLog._BODY = _body_tool_names()
        body_tool = tool.startswith(BODY_PREFIX) or tool in AuditLog._BODY
        if tool and not body_tool:                                    # Q13: every outside tool
            for k in ("input", "result"):
                if k in fields and fields[k] is not None:
                    fields[k] = self._redact(fields[k])
        entry.update({k: self._trim(v) for k, v in fields.items() if v is not None})
        self.entries.append(entry)
        if self.path:
            try:
                self._rotate_if_needed()
                fd = open_append(self.path)
                # fix round 1 (U7-04): a text with half a letter in it is written as its escape, never an error
                with os.fdopen(fd, "a", encoding="utf-8", errors="backslashreplace") as f:
                    f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")
            except OSError:
                log.exception("audit log write failed")
        return entry

    def can_hold(self, entry: dict) -> bool:
        """False when this log is a file and the line holds a text that is no clean text (half a letter): the call it
        belongs to is refused, as it was when writing such a line raised."""
        if not self.path:
            return True
        try:
            json.dumps(entry, ensure_ascii=False, default=str).encode("utf-8")
            return True
        except UnicodeEncodeError:
            return False

    @staticmethod
    def _redact(v, depth: int = 0):
        if isinstance(v, dict):
            return {k: AuditLog._redact(x, depth + 1) for k, x in v.items()}
        if isinstance(v, str):
            return f"<{len(v)} chars>"
        if isinstance(v, (list, tuple)):
            return f"<{len(v)} items>"
        return v if isinstance(v, (bool, int, float)) or v is None else f"<{type(v).__name__}>"

    def _rotate_if_needed(self):
        try:
            size = self.path.stat().st_size
        except FileNotFoundError:
            return
        if size < self.max_bytes:
            return
        for i in range(self.keep - 1, 0, -1):
            src = self.path.with_name(f"{self.path.name}.{i}")
            if src.exists():
                os.replace(src, self.path.with_name(f"{self.path.name}.{i + 1}"))
        os.replace(self.path, self.path.with_name(f"{self.path.name}.1"))
        extra = self.path.with_name(f"{self.path.name}.{self.keep + 1}")
        if extra.exists():
            extra.unlink()

    def tidy(self) -> int:
        """Drop lines older than retention_days from the file and its rotated copies. Returns how many."""
        self.tidied_at = self._clock()
        if not self.path:
            return 0
        cutoff = self._clock() - self.retention_days * 86400.0
        dropped = 0
        # CHECK-MIND M401: a tidy cut before its rename left .audit.jsonl.tmp<pid> (and a cut rewrite of spend.json or
        # skills_approved.json theirs) in the state folder, never read, never deleted: lines past their days lived on
        remove_leftover_temps(self.path.parent)
        for p in [self.path] + [self.path.with_name(f"{self.path.name}.{i}") for i in range(1, self.keep + 1)]:
            if not p.exists():
                continue
            keep = []
            # CHECK-MIND M201: read bytes and decode line by line. A power cut while a line is appended can leave
            # a torn UTF-8 sequence at the end; that line does not decode (UnicodeDecodeError is a ValueError)
            # and goes like any other unreadable line, instead of the whole tidy raising. Splitting the bytes
            # breaks lines only at ASCII line ends, so a U+2028 inside a text (json.dumps keeps it raw with
            # ensure_ascii=False) no longer cuts a good line in two. Rule T1b (round 4): a bad byte inside a text
            # whose JSON would still parse drops the line too; it is never kept with a replacement character
            # (the brain writes only whole UTF-8, so such a line is damaged and is not what was recorded).
            for raw in p.read_bytes().splitlines():
                try:
                    line = raw.decode("utf-8")
                    ts = _dt.datetime.fromisoformat(json.loads(line)["ts"]).timestamp()
                except (ValueError, KeyError, TypeError):
                    ts = cutoff                     # unreadable lines go too
                if ts > cutoff:
                    keep.append(line)
                else:
                    dropped += 1
            _atomic_write(p, "".join(x + "\n" for x in keep))
        return dropped

    def tidy_if_due(self, period_s: float = RETENTION_TIDY_PERIOD_S) -> int | None:
        """CHECK-MIND M104: tidy() when a day (period_s) has passed since the last one, on this log's own clock.
        Returns how many lines went, or None when not due."""
        if self._clock() - self.tidied_at < period_s:
            return None
        return self.tidy()

    @staticmethod
    def _trim(v):
        if isinstance(v, str) and len(v) > 300:
            return v[:300] + f"... ({len(v)} chars)"
        if isinstance(v, dict):
            return {k: AuditLog._trim(x) for k, x in v.items()}
        if isinstance(v, (bytes, bytearray)):
            return f"<{len(v)} bytes>"
        return v

    def of_kind(self, kind: str) -> list[dict]:
        return [e for e in self.entries if e["kind"] == kind]


def open_append(path, mode: int = 0o600) -> int:
    """Open a line file for appending (created `mode`) and return the descriptor. CHECK-MIND round 4 (M301, same
    fault class): a power cut while a line is appended can leave the file without its last line end; the next
    line would then join the torn one and go with it when the torn line is dropped. So when the file does not
    end with a line end, one is written first: the torn line stays a line of its own (and is dropped as
    unreadable), the new line is whole."""
    fd = os.open(path, os.O_RDWR | os.O_APPEND | os.O_CREAT, mode)
    try:
        size = os.fstat(fd).st_size
        if size and os.pread(fd, 1, size - 1) != b"\n":
            os.write(fd, b"\n")
    except OSError:
        os.close(fd)
        raise
    return fd



def append_whole(path, text: str, mode: int = 0o600):
    """Append whole lines to a file of the memory book, all or nothing (CHECK-MIND M501). The file's bytes and the new
    lines are written to a temp file and renamed over the file (_atomic_write), so a power cut leaves the old file or
    the new one, never a note cut off between two plain letters: such a piece can be read and can hold a guest's
    details without her name, so her "forget me" could not find it. A temp file the cut leaves is deleted by the tidy
    at start (remove_leftover_temps). A last line without a line end is ended first, as open_append does: the book
    never leaves one, but the owner may edit the files by hand (persona memory README), so it is kept as a line."""
    path = Path(path)
    try:
        old = path.read_bytes()
    except FileNotFoundError:
        old = b""
    if old and not old.endswith(b"\n"):
        old += b"\n"
    _atomic_write(path, old + text.encode("utf-8"), mode)

def read_lines(path) -> list[str]:
    """The lines of a text file the brain appends to or rewrites, read the way AuditLog.tidy reads the audit log
    (CHECK-MIND M201, M301): bytes, split at line ends only, each line decoded on its own. A line that does not
    decode (a torn UTF-8 letter after a power cut, or any bad byte, even inside a text whose JSON would still
    parse: rule T1b) is dropped, never kept with a replacement character; the other lines stay."""
    out = []
    for raw in Path(path).read_bytes().splitlines():
        try:
            out.append(raw.decode("utf-8"))
        except UnicodeDecodeError:
            continue
    return out


_TMP_RE = re.compile(r"^\..+\.tmp(\d+)$")
LEFTOVER_TMP_AGE_S = 60.0     # a rewrite takes milliseconds; a temp file this old is no rewrite under way


def _pid_running(pid: int) -> bool:
    if pid == os.getpid():
        return True
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:                                   # exists, owned by another user
        return True
    return True


def _boot_time() -> float:
    """When this computer started (seconds since the epoch, /proc/stat btime), or 0.0 where that is not known."""
    try:
        with open("/proc/stat", "rb") as f:
            for line in f:
                if line.startswith(b"btime "):
                    return float(line.split()[1])
    except (OSError, ValueError, IndexError):
        pass
    return 0.0


def remove_leftover_temps(folder) -> int:
    """CHECK-MIND M401: delete the temp files (.<name>.tmp<pid>) that _atomic_write leaves when a power cut or a crash
    stops a rewrite before its rename. Such a file holds the new copy of a file the brain rewrites (notes after a
    forget, the messages after a delivery, the audit log after a tidy); nothing reads it, so it kept notes after a
    guest's "forget me" and messages past their days. A temp file counts as a leftover when the process that wrote
    it is gone, it was written before this computer started (a power cut), or it is older than LEFTOVER_TMP_AGE_S.
    Another process's rewrite under way is left alone; a leftover of a crash without a restart whose process id was
    reused goes at the next daily tidy. Returns how many went."""
    gone = 0
    try:
        entries = list(Path(folder).iterdir())
    except OSError:
        return 0
    now, boot = time.time(), _boot_time()
    for p in entries:
        m = _TMP_RE.match(p.name)
        if not m:
            continue
        try:
            st = p.lstat()
            if not (now - st.st_mtime > LEFTOVER_TMP_AGE_S or st.st_mtime < boot
                    or not _pid_running(int(m.group(1)))):
                continue
            p.unlink()
            gone += 1
        except OSError:
            continue
    return gone


def scrub_unreadable_lines(path, set_aside=None) -> int:
    """CHECK-MIND M401: rewrite a line file without the lines that do not decode (a line torn by a power cut while it
    was appended). read_lines already skips them, so nothing ever says them, but a skipped line cannot be found
    either: a guest's torn note stayed on disk after her "forget me". Returns how many lines went (0: untouched).

    CHECK-MIND M602: a line can also fail to decode because the owner saved the file in another text format (an
    editor set to Latin-1 stores "cafe" with its accent as one byte). Such a line is not power-cut debris and was
    deleted for good. With `set_aside` (a function taking the list of raw lines), the lines that are not torn
    (foreign_lines) are handed to it before the file is rewritten without them, so the caller keeps them (the memory
    book: in its undo copies, with an owner notice); torn lines still simply go."""
    path = Path(path)
    data = path.read_bytes()
    try:
        data.decode("utf-8")
        return 0
    except UnicodeDecodeError:
        pass
    raws = data.splitlines()
    good = [r.decode("utf-8") for r in raws if _decodes(r)]
    if set_aside is not None:
        foreign = foreign_lines(raws, data.endswith(b"\n"))
        if foreign:
            set_aside(foreign)                 # kept first: a cut between the two leaves a copy, never a loss
    _atomic_write(path, "".join(x + "\n" for x in good))
    return len(raws) - len(good)


def is_torn_line(raw: bytes) -> bool:
    """True for a line that ends inside a letter: whole UTF-8 up to an unfinished letter at its very end (the strict
    decoder's "unexpected end of data", which it reports only at the end), as a power cut leaves the line it tore. A
    byte that is not UTF-8 before the end (Latin-1 "caf\\xe9 au lait", a UTF-16 byte order mark) is no tear."""
    try:
        raw.decode("utf-8")
        return False
    except UnicodeDecodeError as e:
        return e.reason == "unexpected end of data"


def foreign_lines(raws, ends_with_line_end: bool = True) -> list:
    """CHECK-MIND M602: the lines of a file that do not decode and were not torn by a power cut, so were saved in
    another text format (an owner's edit; the brain writes only whole UTF-8). A line that ends inside a letter
    (is_torn_line) is a tear when it shows it was written as UTF-8 (a UTF-8 letter before the cut: a Latin-1 line
    never holds one) or when it is the file's last line without a line end, where a power cut stops an append. A
    Latin-1 line can end on an accented letter and look torn ("- Sam likes caf\\xe9"): one that is not the last line
    is foreign; as the last line, it is foreign when the file holds another foreign line (a file is saved in one
    format). Every other line that does not decode is foreign. A tear still simply goes (M401)."""
    bad = [(i, r) for i, r in enumerate(raws) if not _decodes(r)]
    foreign, maybe = [], []
    for i, r in bad:
        if not is_torn_line(r):
            foreign.append(r)
            continue
        try:
            r.decode("utf-8")
        except UnicodeDecodeError as e:
            before = r[: e.start]
        if any(b >= 0x80 for b in before):
            continue                                       # UTF-8 letters before the cut: a tear
        if i == len(raws) - 1 and not ends_with_line_end:
            maybe.append(r)                                # where a power cut stops an append: a tear, unless...
            continue
        foreign.append(r)
    return foreign + maybe if foreign else []


def _decodes(raw: bytes) -> bool:
    try:
        raw.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def _atomic_write(path: Path, text, mode: int = 0o600):
    """Write a whole file (text, or bytes) so that a crash leaves either the old or the new content, never half."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp{os.getpid()}")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(text.encode("utf-8") if isinstance(text, str) else text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        # round 6 (M601): a full disk (or any other fault) at the write, flush, fsync or rename leaves no temp file
        # holding the text behind; the old file stays as it was and the original error is raised
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


SKILL_TOOL_NAME = "mcp__mind__skill"
# Round 4 fix after verification (V1), rebuilt in fix round 4 (R2, R3): in the model turn that follows a stop
# word heard while the body was active, only the tools that can move the body are refused (the stop itself and
# sitting down excepted); every other tool follows the usual rules. Which tools move the body is declared in
# data/tool_motion.json (tool_motion.py); a tool that is not declared counts as moving, so a new tool is refused
# there until someone declares it. STOP_HOLD_ALLOWED is kept as the body tools that stay allowed in that turn.
from .tool_motion import declarations as _motion_declarations, refused_after_stop  # noqa: E402

STOP_HOLD_ALLOWED = tuple(n for n, d in _motion_declarations()["servers"]["body"].items()
                          if not d.get("moves", True) or d.get("after_stop") == "always")
STOP_HOLD_POSES = ("sit",)
STOP_HOLD_REASON = ("the body was stopped because a stop word was heard while it was moving; it stays still "
                    "until the person asks again")


class SpendMeter:
    """Model spend for the current calendar month against a cap, with one warning at warn_fraction.

    With a path the month's total is kept in a file (written atomically, mode 0600) and read back at
    start, so a restart does not reset the cap (review B04/S6). An unreadable file counts as the cap
    reached (fail closed); the owner removes the file to reset it."""

    def __init__(self, cap_usd: float, warn_fraction: float = 0.8, clock=time.time,
                 path: str | Path | None = None, on_warning=None, on_cap=None):
        self.cap_usd, self.warn_fraction = float(cap_usd), float(warn_fraction)
        self._clock = clock
        self.path = None
        self.on_warning, self.on_cap = on_warning, on_cap
        self.month = self._month()
        self.total_usd = 0.0
        self.warned = self.capped_notified = False
        self.load_error: str | None = None
        if path:
            self.attach(path)

    def attach(self, path: str | Path):
        """Keep the total in this file from now on; spend already counted in memory is added to it."""
        self.path = Path(path)
        here = self.total_usd
        if self.path.exists():
            try:
                saved = json.loads(self.path.read_text(encoding="utf-8"))
                if saved.get("month") == self.month:
                    self.total_usd = float(saved["total_usd"]) + here
                    self.warned = bool(saved.get("warned", False)) or self.warned
                    self.capped_notified = bool(saved.get("capped_notified", False)) or self.capped_notified
            except (OSError, ValueError, KeyError, TypeError) as e:
                self.load_error = f"{type(e).__name__}: {e}"
                log.error("spend file %s unreadable (%s): counting the cap as reached", self.path, e)
                self.total_usd = max(self.total_usd, self.cap_usd)
                self.warned = self.capped_notified = True
                return
        self._save()

    def _save(self):
        if not self.path or self.load_error:
            return
        try:
            _atomic_write(self.path, json.dumps({"month": self.month, "total_usd": round(self.total_usd, 6),
                                                 "warned": self.warned, "capped_notified": self.capped_notified}))
        except OSError:
            log.exception("spend file write failed")

    def _month(self) -> str:
        return _dt.datetime.fromtimestamp(self._clock()).strftime("%Y-%m")

    def _roll(self):
        m = self._month()
        if m != self.month:
            self.month, self.total_usd, self.warned, self.capped_notified = m, 0.0, False, False

    def add(self, usd: float, what: str = "") -> str:
        """Record spend; returns the state afterwards: 'ok', 'warn' or 'capped'."""
        self._roll()
        self.total_usd += max(0.0, float(usd))
        state = self.state
        if state in ("warn", "capped") and not self.warned:
            self.warned = True
            if self.on_warning:
                self.on_warning(self)
        if state == "capped" and not self.capped_notified:
            self.capped_notified = True
            if self.on_cap:
                self.on_cap(self)
        self._save()
        return state

    @property
    def fraction(self) -> float:
        self._roll()
        return self.total_usd / self.cap_usd if self.cap_usd > 0 else 0.0

    @property
    def state(self) -> str:
        f = self.fraction
        return "capped" if f >= 1.0 else "warn" if f >= self.warn_fraction else "ok"

    @property
    def remaining_usd(self) -> float:
        return max(0.0, self.cap_usd - self.total_usd)

    def may_spend(self) -> bool:
        """The application asks this before every model call."""
        return self.state != "capped"


class HouseFacts:
    """Fix round 2 (HOUSE-R101): each row's class and the other answers that hang on the owner's table and the house's
    device list alone, worked out by the policy's own readings when one of the two is loaded, in the loader's thread. They
    count only while exactly that table, unchanged, and that list are in force; else each answer is worked out live."""

    __slots__ = ("table", "version", "snapshot", "fresh", "stale")

    def __init__(self, view: "Policy", pause=None):
        self.table, self.version, self.snapshot = view.house_table, view.house_table.version, view.house_snapshot
        view._facts = None
        self.fresh = self.stale = None
        if self.snapshot is not None:
            view.clock = lambda: self.snapshot.taken_at
            self.fresh = self._work_out(view, pause)
        view.clock = lambda: (self.snapshot.taken_at if self.snapshot else 0.0) + 2 * owner_files.SNAPSHOT_MAX_AGE_S
        self.stale = self._work_out(view, pause)

    @staticmethod
    def _work_out(view: "Policy", pause) -> dict:
        out = {"class": {}, "camera": {}, "unborne": {}, "words": {}, "noun": {}}
        seen: dict = {}
        listed = view._fresh_list()          # (fix round 3: and the devices that only the house's own list knows)
        for n, e in enumerate((*view.house_table, *(x for x in (listed.ids() if listed else ()) if x not in view.house_table))):
            if pause and n % 25 == 0:
                pause()
            out["class"][e] = view.entity_class(e, 0, seen)
            out["camera"][e] = view._feeds_camera(e)
            out["unborne"][e] = view._row_not_borne_out(e)
            out["words"][e] = view._row_words_ok(e)
            out["noun"][e] = view._strict_noun(e, out)
        out["inputs"] = view._camera_inputs()
        if pause:         # the rows of the [house] line too, in a thread alone: at the start HouseLine.warm does it in steps
            from .app.house_line import _usable          # (the app package imports this module)
            out["usable"] = {}
            for n, (e, row) in enumerate(view.house_table.items()):
                if n % 25 == 0:
                    pause()
                out["usable"][e] = _usable(view, e, row)
        return out

    def fits(self, policy: "Policy") -> bool:
        return (self.table is policy.house_table and self.version == self.table.version
                and self.snapshot is policy.house_snapshot and policy.from_policy_folder)


@dataclass
class PreparedFiles:
    """The policy folder read, checked and worked out (Policy.prepare_policy_folder), ready to be put in force."""
    report: dict
    audits: list                          # (kind, fields) for the audit log, in order
    table: owner_files.OwnerTable | None  # None: the one in force stays
    kept: frozenset
    servers: dict | None
    folded: tuple | None
    from_folder: bool
    keep_snapshot: bool
    snapshot: owner_files.Snapshot | None
    facts: HouseFacts | None
    was: tuple                            # the table and the list in force when this was begun


class Policy:
    def __init__(self, *, devices=None, config: dict | None = None, audit: AuditLog | None = None,
                 confirm=None, clock=time.time, spend: SpendMeter | None = None, mode: str = "product",
                 body=None, spend_path: str | Path | None = None):
        base = load_policy_defaults()
        if config:
            for k, v in config.items():
                base[k] = {**base[k], **v} if isinstance(v, dict) and isinstance(base.get(k), dict) else v
        self.config = base
        self.devices = devices if devices is not None else getattr(body, "devices", None)
        self.body = body
        self.clock = clock
        self.audit = audit or AuditLog(clock=clock)
        self.confirm = confirm                       # async (ConfirmRequest) -> bool, supplied by the app
        self.spend = spend or SpendMeter(base["spend"]["monthly_cap_usd"], base["spend"]["warn_fraction"], clock,
                                         path=spend_path)
        self.mode = mode                             # "product" | "owner"
        # Q15: no developer switch in product mode (founder decision 30); shell and file tools are always refused
        # Q25: the owner's house table, one row per Home Assistant entity, and the guest switch
        self.house_table: dict[str, dict] = {}
        self.guest_house_allowed = GUEST_HOUSE_CONTROLS_DEFAULT
        self.owner_name: str | None = None
        # round 7 (decision 5): the defaults a reload starts again from, before any row of the owner is laid over them
        self._default_servers = copy.deepcopy((base.get("connectors") or {}).get("servers") or {})
        self.money_servers: frozenset = frozenset()       # the servers the owner marked as a shop, a bank or a payment
        # fix round 1 (U7-05): after a refused reload, the stricter tool rows kept from the last good table
        self._kept_rows: frozenset = frozenset()
        # fix round 1 (U7-08): called (with why) when the unlock ended or its holder changed; the app answers its open
        # question with no
        self.on_unlock_changed = None
        # fix round 2 (HOUSE-R101): what was worked out of the table and the device list in force when they were loaded
        self._facts: HouseFacts | None = None
        self._folded_tools: tuple | None = None           # (the tool rows in force, how many, folded; see _by_fold)
        self.known_rows = None            # the app's rows of a large table, worked out before the turn (U7-02)
        self.from_policy_folder = False                   # N2: the table came from the policy folder (the product)
        self.house_snapshot: owner_files.Snapshot | None = None    # the house server's own device list (decision 14)
        self.files_epoch = 0                              # counts every change of the table or the device list
        self.unlock_phone: str | None = None              # decision 3: the phone that holds the unlock, when known
        self._disclosed_at: float | None = None
        self._unlock_until = 0.0
        self._unlock_source = None
        # round 7 (decision 19): counts the owner's unlocks that began from a locked robot, so that work started
        # in one unlock can tell that the unlock ended, even if the owner has unlocked again since
        self.unlock_epoch = 0
        self.remote_active = False
        self.remote_owner = None
        self.remote_disclosed = False
        self.remote_camera_enabled = False
        self._grants: dict[str, float] = {}
        # round 4, step 6: the skills a guest may read (shipped skills whose header says `guest: open`);
        # the application fills this from the persona. Empty: every skill is closed to guests.
        self.guest_skills: set = set()
        # round 4, step 2; fix round 4 (R2): True during the model turn that follows a stop word heard while the
        # body was active; the tools that move the body are refused (tool_motion.py)
        self.stop_hold = False
        tools = [t["name"] for t in load_spec()["body_tools"]]
        self.body_tool_names = tuple(tools)

    # ------------------------------------------------------------- roles

    @property
    def role(self) -> str:
        """'owner' while unlocked (and always in owner mode, where only the owner drives the session)."""
        if self.mode == "owner" or self.clock() < self._unlock_until:
            return "owner"
        return "guest"

    @property
    def unlock_remaining_s(self) -> float:
        return max(0.0, self._unlock_until - self.clock())

    def unlock_owner(self, source: str = "local_page") -> float:
        """The owner unlocked from the local page on their phone or from a Remote Control session.
        Returns the time the unlock ends (epoch seconds)."""
        if source not in ("local_page", "remote_control"):
            raise ValueError("unlock source must be local_page or remote_control")
        return self._unlock(source, None)

    def _unlock(self, source: str, phone: str | None) -> float:
        new = self.clock() >= self._unlock_until
        held, self.unlock_phone = self.unlock_phone, phone
        if new:
            self.unlock_epoch += 1                   # round 7 (decision 19): a new unlock, not an extension
        self._unlock_until = self.clock() + self.config["owner_unlock_minutes"] * 60.0
        self._unlock_source = source
        self.audit.record("unlock", source=source, minutes=self.config["owner_unlock_minutes"])
        if new or held != phone:
            self._tell_unlock_changed("another phone holds the unlock now" if not new else "a new unlock began")
        return self._unlock_until

    def _tell_unlock_changed(self, why: str):
        if self.on_unlock_changed is not None:
            try:
                self.on_unlock_changed(why)
            except Exception:  # noqa: BLE001 - a lock always locks
                log.exception("the open question could not be closed")

    def lock(self):
        self._unlock_until = 0.0
        self.unlock_phone = None
        self._grants.clear()
        self.audit.record("lock")
        self._tell_unlock_changed("the robot was locked")

    # ---------------------------------------------------- remote sessions

    def start_remote_session(self, owner_label: str = "the owner") -> dict:
        """A remote session begins. Nothing but stop and status is allowed until the application
        has made the disclosure this returns (announcement aloud, violet eyes and speculum) and
        called mark_disclosed(). The camera stays off until a person at the robot enables it."""
        self.remote_active, self.remote_owner = True, owner_label
        self.remote_disclosed = self.remote_camera_enabled = False
        if self.body is not None:
            self.body.remote_session = True
        self.audit.record("remote_start", owner=owner_label)
        return {"announce": f"Remote session from {owner_label}", "eyes": "violet ring around each iris",
                "light": {"pattern": "solid", "colour": "violet"}, "silent_mode": False}

    def mark_disclosed(self):
        self.remote_disclosed = True
        self._disclosed_at = self.clock()
        self.audit.record("remote_disclosed", owner=self.remote_owner)

    def enable_remote_camera(self, by: str = "crown hold", *, hold_started: float | None = None,
                             hold_s: float = 0.0) -> bool:
        """Revision C (Q18): the camera of a remote session is allowed only by a crown hold of at least
        CROWN_HOLD_MIN_S at the robot that started after the announcement, for this session only.
        Returns whether the camera is now allowed."""
        ok = (self.remote_active and self.remote_disclosed and self._disclosed_at is not None
              and float(hold_s) >= CROWN_HOLD_MIN_S
              and (hold_started if hold_started is not None else self.clock()) >= self._disclosed_at)
        if ok or REMOTE_CAMERA_WITHOUT_PERSON:
            self.remote_camera_enabled = True
        self.audit.record("remote_camera_enabled" if self.remote_camera_enabled else "remote_camera_refused",
                          by=by, hold_s=round(float(hold_s), 2))
        return self.remote_camera_enabled

    def end_remote_session(self):
        self.remote_active = self.remote_disclosed = self.remote_camera_enabled = False
        self._disclosed_at = None
        if self.body is not None:
            self.body.remote_session = False
        self.audit.record("remote_end", owner=self.remote_owner)
        self.remote_owner = None

    # ------------------------------------------------------- availability

    def _crest(self) -> str:
        return self.devices.crest.position if self.devices is not None else "up"

    def camera_available(self) -> tuple[bool, str]:
        if self._crest() != "up":
            return False, "shutter closed"
        if self.remote_active and not self.remote_camera_enabled:
            return False, ("the camera stays off in a remote session until a person at the robot holds my crown "
                           "after the announcement")
        return True, ""

    def microphones_available(self) -> tuple[bool, str]:
        if self._crest() == "flat":
            return False, "microphones off"
        return True, ""

    def quiet_hours_now(self) -> bool:
        q = self.config.get("quiet_hours")
        if not q:
            return False
        now = _dt.datetime.fromtimestamp(self.clock()).time()
        start = _dt.time.fromisoformat(q["start"])
        end = _dt.time.fromisoformat(q["end"])
        return (start <= now or now < end) if start > end else (start <= now < end)

    def speech_voice(self) -> tuple[str, float]:
        """Style and volume for everything Risha says aloud outside the say tool (the product voice,
        offline notice, stuck): soft at 30 % in quiet hours (spec brain.policy_defaults), else the
        normal product voice (review B10)."""
        v = self.config.get("speech", {"style": "plain", "volume": 0.6})
        if self.quiet_hours_now():
            q = self.config["quiet_hours"]
            return q["say_style"], min(float(v["volume"]), float(q["say_volume"]))
        return v["style"], float(v["volume"])

    # ---------------------------------------------------------- decisions

    def decide(self, tool_name: str, tool_input: dict | None = None, *, layer: str = "hook") -> Decision:
        """allow, deny (with a reason) or ask. Never raises; every decision is written to the audit log."""
        if tool_name in (BODY_PREFIX + "stop", "stop"):  # before anything that could fail
            d = Decision("allow", rule="stop_always")
        else:
            try:
                d = self._decide(tool_name, dict(tool_input or {}))
            except Exception:                           # fail closed
                log.exception("policy error on %s", tool_name)
                d = Decision("deny", "the policy check failed, so the call is refused", rule="internal_error")
        try:
            line = self.audit.record("decision", layer=layer, tool=tool_name, input=dict(tool_input or {}),
                                     role=self.role, decision=d.behavior, reason=d.reason or None, rule=d.rule,
                                     remote=self.remote_active or None)
            if d.rule != "stop_always" and not self.audit.can_hold(line):
                d = Decision("deny", "the policy check failed, so the call is refused", rule="internal_error")
        except Exception:
            log.exception("audit record failed for %s", tool_name)
            if d.rule != "stop_always":                 # a call that cannot be logged is not allowed
                d = Decision("deny", "the policy check failed, so the call is refused", rule="internal_error")
        return d

    def _grant_key(self, tool_name: str, tool_input: dict) -> str:
        return tool_name + "|" + json.dumps(tool_input, sort_keys=True, default=str)

    def _decide(self, tool_name: str, tool_input: dict) -> Decision:
        if self.stop_hold and refused_after_stop(tool_name, tool_input):       # fix round 4, R3
            return Decision("deny", STOP_HOLD_REASON, rule="stop_hold")
        if tool_name.startswith(BODY_PREFIX) or tool_name in self.body_tool_names:
            return self._decide_body(tool_name.removeprefix(BODY_PREFIX), tool_input)
        return self._decide_outside(tool_name, tool_input)

    def _decide_body(self, name: str, args: dict) -> Decision:
        cfg = self.config["body_tools"]
        if name == "stop":
            return Decision("allow", rule="stop_always")
        if name not in self.body_tool_names:
            return Decision("deny", f"there is no body tool called {name}", rule="unknown_body_tool")
        if self.remote_active and not self.remote_disclosed and name not in cfg["undisclosed_remote"]:
            return Decision("deny", "the remote session has not been announced yet", rule="remote_undisclosed")
        if name == "status":
            return Decision("allow", rule="read_only")
        if self.stop_hold and refused_after_stop(name, args):                   # fix round 4, R3
            return Decision("deny", STOP_HOLD_REASON, rule="stop_hold")
        role = self.role
        if role == "guest" and name not in cfg["guest"]:
            return Decision("deny", "that needs the owner to unlock first", rule="guest_tool")
        owner_ops = cfg["owner_only_ops"].get(name)
        if role == "guest" and owner_ops and args.get("op") in owner_ops:
            return Decision("deny", "only the owner can change the named places; unlock first", rule="owner_only_op")
        if name == "see" or (name == "look" and args.get("target") == "person") or \
                (name == "go_to" and args.get("target") == "pad"):
            # look at a person and go to the pad use the camera through vision (review S7)
            ok, why = self.camera_available()
            if not ok:
                return Decision("deny", why, rule="camera_unavailable")
        if name == "light" and self.remote_active:
            return Decision("deny", "the light stays violet for the whole remote session", rule="remote_light")
        if name == "hear_direction" or (name == "look" and args.get("target") == "sound") or \
                (name == "go_to" and args.get("target") == "voice"):
            ok, why = self.microphones_available()
            if not ok:
                return Decision("deny", why, rule="microphones_unavailable")
        if name == "light" and str(args.get("colour", "")).lower() == "violet":
            return Decision("deny", "violet is reserved for remote sessions", rule="violet_reserved")
        if self.quiet_hours_now():
            q = self.config["quiet_hours"]
            if name in q.get("blocked_body_tools", ()):
                return Decision("deny", f"quiet hours ({q['start']} to {q['end']}): no {name} now", rule="quiet_hours")
            if name == "say" and args.get("style") != q["say_style"]:
                return Decision("allow", f"quiet hours: speaking {q['say_style']}",
                                updated_input={**args, "style": q["say_style"]}, rule="quiet_hours")
        return Decision("allow", rule="body_tool")

    @staticmethod
    def name_words(name: str) -> tuple[set, str]:
        """The words of a tool name: camelCase split, '_' '-' '.' and spaces as separators, lower case
        (review B06: 'placeOrder' is 'place order'). Also returns the joined lower-case form."""
        spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
        spaced = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", spaced).lower()
        words = {w for w in re.split(r"[_\-.\s]+", spaced) if w}
        return words, "_".join(sorted(words, key=spaced.find))

    def _word_hit(self, words: set, joined: str, short: str, word_list, phrase_list=()) -> bool:
        wl = set(word_list)
        if words & wl:
            return True
        for w in wl:                             # non-Latin words have no case or camelCase: substring
            if not w.isascii() and w in short:
                return True
        return any(p in joined or p in short for p in phrase_list)

    @staticmethod
    def table_file_ok(path: str | Path) -> tuple[bool, str]:
        """Q17: the owner's table must not be writable by the user this process runs as (risha): a file
        owned by that user, or writable by group or others, is refused at load."""
        try:
            st = os.stat(path)
        except OSError as e:
            return False, f"unreadable ({e.__class__.__name__})"
        if st.st_uid == os.geteuid():
            return False, "owned by the user the brain runs as (it could widen its own permissions)"
        if st.st_mode & 0o022:
            return False, "writable by group or others"
        return True, ""

    def load_owner_table(self, path: str | Path) -> tuple[bool, str]:
        """The in-process door (the tests, the evaluation): lay a table over the defaults of a fresh policy, per-server
        tool rows, the house rows per entity and the guest switch. A refused or unreadable file is not used: the
        defaults stay, every tool not in them is asked and guests get no house control. Round 7: a refused file applies
        NONE of its rows (its `servers` rows used to stay). The product reads its files through load_policy_folder,
        which replaces and checks more."""
        ok, why = self.table_file_ok(path)
        if not ok:
            self.audit.record("owner_table_refused", path=str(path), why=why)
            return False, why
        try:
            extra = json.loads(Path(path).read_text(encoding="utf-8"))
            rows = {srv: {t: v for t, v in tools.items() if v in ("allow", "confirm", "never")}
                    for srv, tools in (extra.get("servers") or {}).items()}
            house = {str(e): dict(r) for e, r in (extra.get("house") or {}).items() if isinstance(r, dict)}
            money = owner_files.check_new_keys(extra)
        except (OSError, ValueError, AttributeError, TypeError) as e:
            why = str(e) if isinstance(e, owner_files.Refused) else f"unreadable ({e.__class__.__name__})"
            self.audit.record("owner_table_refused", path=str(path), why=why)
            return False, why if isinstance(e, owner_files.Refused) else "unreadable"
        servers = self.config.setdefault("connectors", {}).setdefault("servers", {})
        for srv, tools in owner_files.strictest_spelling(rows).items():
            servers.setdefault(srv, {}).update(tools)
        owner_files.lay_own_rows(servers, rows)
        self.house_table, self.money_servers = house, money
        if isinstance(extra.get("guests_may_use_comfort"), bool):
            self.guest_house_allowed = extra["guests_may_use_comfort"]
        if isinstance(extra.get("owner_name"), str) and extra["owner_name"].strip():
            self.owner_name = extra["owner_name"].strip()[:40]
        self.files_epoch += 1
        self.audit.record("owner_table_loaded", path=str(path), rows=len(self.house_table))
        return True, ""

    # Round 7 (decision 5): the product's door. A reload REPLACES; a refused file leaves the stricter defaults.

    def _stricter_rows(self) -> tuple[owner_files.OwnerTable, frozenset]:
        """Fix round 1 (U7-05): what a refused RELOAD keeps of the table in force: exactly its rows that are stricter
        than the default for the same tool or device. A "never"; a "confirm" (the default may allow the tool, a guest
        too); the money servers; and a device that needs the phone for everything or for being switched, kept as "feeds
        a camera" with no name, so that nothing can be called by it. Never an allow, a comfort row, the guest switch."""
        servers, kept = {}, set()
        for srv, tools in ((self.config.get("connectors") or {}).get("servers") or {}).items():
            for tool, v in tools.items():
                default = (self._default_servers.get(srv) or {}).get(tool)
                if v == "never" and default != "never" or v == "confirm" and default in (None, "allow"):
                    servers.setdefault(srv, {})[tool] = v
                    kept.add((srv, tool))
        # (fix round 2, HOUSE-R106: and a row read stricter than its words because the house's list does not bear it out)
        house = {e: {"class": "security", "feeds": "camera_or_recorder"} for e in self.house_table
                 if self._feeds_camera(e) or self._row_not_borne_out(e)
                 or e.split(".", 1)[0] in house_rule.PLAIN_SWITCH_DOMAINS and not self._row_words_ok(e)}
        return owner_files.OwnerTable(servers=servers, house=house, money_servers=self.money_servers), frozenset(kept)

    def _all_servers(self, table: owner_files.OwnerTable) -> dict:
        servers = copy.deepcopy(self._default_servers)
        for srv, tools in table.servers.items():
            servers.setdefault(srv, {}).update(tools)
        owner_files.lay_own_rows(servers, table.servers)
        return servers

    def _use_table(self, table: owner_files.OwnerTable, kept: frozenset, servers: dict, folded: tuple):
        self.config.setdefault("connectors", {})["servers"] = servers
        self._folded_tools = folded
        self.house_table = table.house
        self.guest_house_allowed = GUEST_HOUSE_CONTROLS_DEFAULT if table.guests is None else table.guests
        self.owner_name = table.owner_name
        self.money_servers = table.money_servers
        self._kept_rows = kept
        self._files_changed()

    def _files_changed(self):
        """A yes given under the old files is no yes under the new ones: the 30 s grants go, and authorize() refuses
        an answer to a question asked before the change."""
        self.files_epoch += 1
        self._grants.clear()

    def _read_owner_table(self, path: str | Path) -> tuple[owner_files.OwnerTable | None, str]:
        """(the table of this file, "") or (None, why it is refused). ANY error in reading the file is a refusal (U7-04)."""
        overridden = "table_file_ok" in vars(self)        # the evaluation passes over the owner check on purpose
        ok, why = self.table_file_ok(path)
        if ok:
            try:
                return owner_files.parse_table(owner_files.read_json(path, check_owner=not overridden),
                                               self._locked_security), ""
            except owner_files.Refused as e:
                why = str(e)
            except Exception as e:  # noqa: BLE001
                log.error("owner table: %s", type(e).__name__)
                why = f"unreadable ({type(e).__name__})"
        return None, why

    @staticmethod
    def _is_there(path) -> tuple[bool, str]:
        """(something is there, why it may not be used). Fix round 1 (U7-10): "may not look" is no "not there"."""
        try:
            os.lstat(path)                                # a dangling link is there, and refused where it is read
            return True, ""
        except FileNotFoundError:
            return False, ""
        except OSError as e:
            return True, f"the brain may not look at it ({type(e).__name__})"

    def load_policy_folder(self, folder: str | Path, *, keep_snapshot: bool = False) -> dict:
        """The product's start: the owner's table and the house's device list of the policy folder, put in the place of
        what was in force. {"table": "loaded" | "refused" | "absent", "table_why", "snapshot": the same, "snapshot_why"}.
        `keep_snapshot`: a device list already in force stays (the brain's own fetcher holds the newest); its age still
        counts. While the brain runs, the two halves are called apart, the first in a thread (fix round 2, HOUSE-R101:
        RishaApp.reload_owner_files)."""
        return self.apply_policy_folder(self.prepare_policy_folder(folder, keep_snapshot=keep_snapshot))

    def prepare_policy_folder(self, folder: str | Path, *, keep_snapshot: bool = False, pause=None) -> PreparedFiles:
        """The long half: read, check and work out. Changes nothing, so it may run beside the event loop. `pause()` is
        called every few rows: a thread gives the interpreter back there. A reload REPLACES: a row, a server or a switch
        that is no longer in the file is gone. A refused file applies none of its rows: the defaults, and at a reload the
        rows of the last good table that are stricter than the defaults (fix round 1, U7-05)."""
        folder = Path(folder)
        was = (self.house_table, self.house_snapshot)
        out = {"table": "absent", "table_why": "", "snapshot": "absent", "snapshot_why": "", "kept": 0}
        table, snap = folder / owner_files.TABLE_FILE, folder / owner_files.SNAPSHOT_FILE
        linked = "the policy folder is a link" if os.path.islink(folder) else ""       # fix round 1 (U7-12)
        there, why = (True, linked) if linked else self._is_there(table)
        new, tools, audits = None, frozenset(), []
        if there:
            if not why:
                new, why = self._read_owner_table(table)
            out.update(table="loaded" if new else "refused", table_why=why)
            if new is None:
                new = owner_files.OwnerTable()
                if self.from_policy_folder:                   # a reload: a table of the folder is in force
                    new, tools = self._stricter_rows()
                out["kept"] = len(tools) + len(new.house) + len(new.money_servers)
                audits.append(("owner_table_refused", dict(path=str(table), why=why, kept=out["kept"] or None)))
        else:
            if self.from_policy_folder:                       # it was there before: its rows are gone with it
                new = owner_files.OwnerTable()
            audits.append(("owner_table_absent", dict(path=str(table))))
        keep = keep_snapshot and self.house_snapshot is not None
        snapshot = self.house_snapshot if keep else None
        if keep:
            out["snapshot"] = "loaded"
        else:
            there, why = (True, linked) if linked else self._is_there(snap)
            if there:
                try:
                    if why:
                        raise owner_files.Refused(why)
                    snapshot = owner_files.Snapshot.from_json(owner_files.read_json(snap, writer="brain"))
                    out["snapshot"] = "loaded"
                except Exception as e:  # noqa: BLE001 - whatever is wrong with it: no list (the strict reading)
                    why = str(e) if isinstance(e, owner_files.Refused) else f"unreadable ({type(e).__name__})"
                    out.update(snapshot="refused", snapshot_why=why)
                    audits.append(("house_devices_refused", dict(path=str(snap), why=why)))
        servers = folded = None
        from_folder = self.from_policy_folder or out["table"] != "absent"
        rows = self.house_table
        if new is not None:
            rows = new.house = self._indexed(new.house, pause)
            servers = self._all_servers(new)
            folded = self._fold_tools(servers)
        facts = self._work_out(rows, snapshot, from_folder, pause)
        if out["table"] == "loaded":
            ignored = sum(len(v) for v in self._view(rows, snapshot, from_folder).ignored_plain_names().values())
            audits.insert(0, ("owner_table_loaded", dict(path=str(table), rows=len(rows), names_ignored=ignored or None)))
        return PreparedFiles(out, audits, new, tools, servers, folded, from_folder, keep, snapshot, facts, was)

    def apply_policy_folder(self, ready: PreparedFiles) -> dict | None:
        """The short half, on the event loop: put it in force. None, and nothing is changed, when the table or the device
        list in force is no longer the one it was prepared beside: prepare again."""
        if ready.was[0] is not self.house_table or ready.was[1] is not self.house_snapshot:
            return None
        if ready.table is not None:
            self._use_table(ready.table, ready.kept, ready.servers, ready.folded)
        self.from_policy_folder = ready.from_folder
        for kind, fields in ready.audits:
            self.audit.record(kind, **fields)
        if ready.keep_snapshot:
            self._facts = ready.facts
        else:
            self.set_house_snapshot(ready.snapshot, ready.facts)
        return ready.report

    @staticmethod
    def _indexed(rows: dict, pause=None) -> HouseTable:
        """The rows as the product holds them, with what the readings and the questions look up in them."""
        from .app.confirm_text import Spoken         # (the app package imports this module)
        table = HouseTable(rows)
        table.build()
        return table.build(Spoken(table).build(pause))

    def _view(self, table: dict, snapshot, from_folder: bool) -> "Policy":
        """This policy as it reads another table and another device list. Only asked, never told anything."""
        view = copy.copy(self)
        view.house_table, view.house_snapshot, view.from_policy_folder = table, snapshot, from_folder
        return view

    def _work_out(self, table: dict, snapshot, from_folder: bool, pause=None) -> HouseFacts | None:
        if not from_folder or not isinstance(table, HouseTable):
            return None
        return HouseFacts(self._view(table, snapshot, True), pause)

    def prepare_house_snapshot(self, snapshot: owner_files.Snapshot, pause=None) -> HouseFacts | None:
        """For the fetcher's thread: what the table in force makes of a new device list."""
        return self._work_out(self.house_table, snapshot, self.from_policy_folder, pause)

    def fits_house_snapshot(self, snapshot, facts: HouseFacts | None) -> bool:
        """False when the table changed since prepare_house_snapshot: prepare again."""
        if not self.from_policy_folder or not isinstance(self.house_table, HouseTable):
            return True
        return facts is not None and facts.table is self.house_table and facts.version == self.house_table.version \
            and facts.snapshot is snapshot

    def set_house_snapshot(self, snapshot: owner_files.Snapshot | None, facts: HouseFacts | None = None):
        """The house server's device list now in force (None: the strict reading of N2)."""
        old, self.house_snapshot, self._facts = self.house_snapshot, snapshot, facts
        if (old.devices if old else None) != (snapshot.devices if snapshot else None):
            self._files_changed()

    def _known(self, what: str) -> dict | None:
        """What was worked out of the table and the device list in force, for this moment; None: work it out."""
        f = self._facts
        if f is None or not f.fits(self):
            return None
        now = f.fresh if f.fresh is not None and owner_files.snapshot_fresh(self.house_snapshot, self.clock()) else f.stale
        return now.get(what) if now else None

    def house_names(self) -> owner_files.HouseNames | None:
        """N2: what a name in a call reaches on the house server; None for a table loaded in-process with no policy
        folder (the tests, the evaluation): then the table alone decides, as before round 7."""
        if not self.from_policy_folder:
            return None
        return owner_files.HouseNames(self.house_snapshot, self.clock(),
                                      lambda e: self.entity_class(e) == "comfort")

    def unlock_from_phone(self, phone: str) -> float:
        """Round 7 (decision 3): the owner unlocked on this paired phone; only it may answer while that unlock holds."""
        until = self._unlock("local_page", str(phone))
        self.audit.record("unlock_phone", phone=self.unlock_phone)
        return until

    def connector_decision(self, tool_name: str) -> str | None:
        """'allow', 'confirm' or 'never' from the per-connector table (spec brain.policy_defaults
        sensitive_tools), or None when the tool has no entry."""
        t = self.config.get("connectors", {})
        if tool_name.startswith("mcp__"):
            parts = tool_name.split("__")
            server, tool = (parts[1], parts[-1]) if len(parts) >= 3 else ("", parts[-1])
            here = (t.get("servers", {}).get(server) or {}).get(tool)
            return here if here is not None else self._by_fold(tool_name)
        return t.get("builtin", {}).get(tool_name)

    def _by_fold(self, tool_name: str) -> str | None:
        """Fix round 1 (U7-06): a "never" row counts however its server's and its tool's names are written ("Big Bank" is
        mcp__Big_Bank__ in a tool's name), when no row is written exactly like the tool. Fix round 2 (HOUSE-R102): a
        "confirm" too, and a server written "mcp__bank". An allow is read exactly, as before."""
        servers = (self.config.get("connectors") or {}).get("servers") or {}
        f = self._folded_tools
        if f is None or f[0] is not servers or f[1] != self._tool_rows(servers):
            f = self._fold_tools(servers)
        whole = owner_files.server_fold(tool_name[len("mcp__"):])
        return f[2].get(whole)

    @staticmethod
    def _tool_rows(servers: dict) -> int:
        return sum(len(tools) for tools in servers.values() if isinstance(tools, dict))

    @staticmethod
    def _fold_tools(servers: dict) -> tuple:
        out: dict[str, str] = {}
        for srv, tools in servers.items():
            for tool, v in tools.items() if isinstance(tools, dict) else ():
                if v in ("never", "confirm"):
                    front = owner_files.fronted(tool)          # fix round 3 (HOUSE-R204): mcp__<server>__<tool>
                    whole = owner_files.server_fold(f"{srv}__{tool}")
                    for w in {whole, whole.removeprefix("mcp_"), *([owner_files.server_fold("__".join(front))] if front else ())}:
                        if out.get(w) != "never":
                            out[w] = v
        return servers, Policy._tool_rows(servers), out

    def _exact_row(self, tool_name: str) -> bool:
        """The owner's table has a row written exactly like this tool."""
        parts = tool_name.split("__")
        servers = (self.config.get("connectors") or {}).get("servers") or {}
        return len(parts) >= 3 and parts[-1] in (servers.get(parts[1]) or {})

    def _money_server(self, tool_name: str) -> bool:
        """The owner marked the server of this tool as a shop, a bank or a payment service, however its name is
        written (fix round 1, U7-06)."""
        if not self.money_servers or not tool_name.startswith("mcp__"):
            return False
        marked = owner_files.money_folds(self.money_servers)
        return bool(marked & owner_files.servers_of_tool(tool_name))

    def _secret_touch(self, tool_input: dict) -> bool:
        text = json.dumps(tool_input, default=str)
        marks = self.config["outside_tools"].get("secret_markers", [])
        if any(m.lower() in text.lower() for m in marks):
            return True
        cmd = str(tool_input.get("command", ""))
        return bool(re.search(r"(^|[;&|(`$\s])(env|printenv|set|export)(\s|$|[;&|)])", cmd))

    # -------------------------------------------------- house controls (Q25)

    def is_house_tool(self, tool_name: str, tool_input: dict | None = None) -> bool:
        """Fix round 3 (W05): a house server's tool whatever the case of the server's name, or any server's tool
        whose entity field names a device of a security domain (house_rule.is_house_call, the same test the spoken
        question uses)."""
        hc = self.config.get("house_controls") or {}
        return house_rule.is_house_call(tool_name, tool_input or {}, hc.get("patterns", ()))

    @staticmethod
    def _input_strings(v, out: list, depth: int = 0):
        if depth > 6:
            return
        if isinstance(v, str):
            out.append(v)
        elif isinstance(v, dict):
            for k, x in v.items():
                out.append(str(k))
                Policy._input_strings(x, out, depth + 1)
        elif isinstance(v, (list, tuple)):
            for x in v:
                Policy._input_strings(x, out, depth + 1)

    # Q25: the owner's table. A row: {"class": "comfort"|"security", "device_class": ..., "name": ...,
    # "area": ..., "devices": [entity ids of a scene]}. setupd fills it; the owner may make a row stricter,
    # and may class a device of another domain (a plug that feeds a lamp) as comfort.

    def _locked_security(self, entity: str, row: dict | None) -> bool:
        """A device of a security domain or class is security whatever its row says (never loosened)."""
        hc = self.config.get("house_controls") or {}
        domain = entity.split(".", 1)[0]
        dc = str((row or {}).get("device_class") or "").lower()
        if domain == "cover":
            return dc not in COMFORT_COVER_CLASSES
        # fix round 8 (S02): the strict domains of house_rule (an image entity among them, a camera's picture) are
        # security whatever the row says, as the security domains of the defaults are
        return domain in set(hc.get("security_domains", ())) | set(house_rule.STRICT_DOMAINS) \
            or dc in set(hc.get("security_device_classes", ()))

    def _feeds_camera(self, entity: str) -> bool:
        """Round 7 (decision 11): the owner said that this plug feeds a camera or a recorder; or (R01) nobody has said
        that it feeds a lamp or another comfort device, and its id or a name of it holds a camera word, joined to
        other words or not."""
        known = self._known("camera")
        if known is not None and entity in known:
            return known[entity]
        row = self.house_table.get(entity) or {}
        feeds = row.get("feeds")
        if feeds == "camera_or_recorder":
            return True
        if feeds == "comfort" or entity.split(".", 1)[0] != "switch":
            return False
        names = [entity.split(".", 1)[1], str(row.get("name") or "")]
        if self.from_policy_folder and self.house_snapshot:
            names += self.house_snapshot.names_of(entity)
        return any(house_rule.plug_feeds_camera(n) for n in names)

    def _listed(self, entity: str) -> tuple[bool, dict | None]:
        """(the house's own device list is in force and fresh, this device on it), for a table of the policy folder."""
        if not self.from_policy_folder or not owner_files.snapshot_fresh(self.house_snapshot, self.clock()):
            return False, None
        return True, self.house_snapshot.device(entity)

    def _list_says_security(self, entity: str) -> bool:
        """Fix round 1 (H7-02), in the product alone: the owner's file is written by hand, so the kind the house itself
        gives a device wins on the strict side. A cover is comfort only when a fresh list says that it is a blind, a
        shade, a curtain, an awning or a shutter; another device is security when the list gives it a security class."""
        if not self.from_policy_folder:
            return False
        fresh, device = self._listed(entity)
        kind = str((device or {}).get("device_class") or "").lower()
        if entity.split(".", 1)[0] == "cover":
            return kind not in COMFORT_COVER_CLASSES + ("shutter",)
        return bool(kind) and self._locked_security(entity, {"device_class": kind})

    def _row_not_borne_out(self, entity: str) -> bool:
        known = self._known("unborne")
        if known is not None and entity in known:
            return known[entity]
        return str((self.house_table.get(entity) or {}).get("class", "")).lower() == "comfort" \
            and self._list_says_security(entity)

    def _members(self, entity: str, row: dict) -> tuple[list, list]:
        """(the devices the row says this scene or group sets, those the house's fresh list says) (fix round 1, H7-09)."""
        devs = row.get("devices")
        own = [d for d in devs if isinstance(d, str)] if isinstance(devs, (list, tuple)) else []
        return own, list((self._listed(entity)[1] or {}).get("members") or ())

    def entity_class(self, entity: str, _depth: int = 0, _seen: dict | None = None) -> str:
        """'comfort', 'security' or 'unclassed' for one Home Assistant entity, from the owner's table."""
        known = self._known("class") if _depth == 0 and _seen is None else None
        if known is not None and entity in known:
            return known[entity]
        seen = {} if _seen is None else _seen            # fix round 1 (U7-02): each device once at each depth
        if (entity, _depth) not in seen:
            seen[entity, _depth] = self._entity_class(entity, _depth, seen)
        return seen[entity, _depth]

    def _entity_class(self, entity: str, _depth: int, seen: dict) -> str:
        row = self.house_table.get(entity)
        if self._locked_security(entity, row):
            return "security"
        if row is None:
            return "unclassed"
        if str(row.get("class", "")).lower() != "comfort":
            return "security"
        if self._feeds_camera(entity):                   # round 7 (decision 11, R01): whatever its class says
            return "security"
        if self._list_says_security(entity):
            return "security"
        own, listed = self._members(entity, row)
        if entity.split(".", 1)[0] in house_rule.COLLECTIONS:     # comfort only if every device in it is
            devs = own or listed
            if not devs or _depth > 3:
                return "unclassed"
            classes = {self.entity_class(d, _depth + 1, seen) for d in devs}
            if classes != {"comfort"}:
                return "security" if "security" in classes else "unclassed"
        # fix round 1 (H7-09): and what the house itself says it sets, a group of lights or plugs included
        if listed and (_depth > 3 or any(self.entity_class(d, _depth + 1, seen) != "comfort" for d in listed)):
            return "security"
        return "comfort"

    def _resolve_entities(self, tool_input: dict) -> tuple[set, bool]:
        """The entity ids a call names, and whether a name or area named no single row (an area call never does)."""
        ents, unresolved, areas = self._resolve_selectors(tool_input)
        return ents, unresolved or bool(areas)

    def _resolve_selectors(self, tool_input: dict, short: str = "") -> tuple[set, bool, list]:
        """(entity ids named, a name named no single row, areas selected). Fix round 3 (W02): a name is matched to the
        rows' own names; an area key, or a name that is only an area's, selects an area (house_rule.area_reach)."""
        texts: list[str] = []
        self._input_strings(tool_input or {}, texts)
        ents = set()
        for t in texts:
            # fix round 5 (V08): the house system lower-cases every entity id it is given ("COVER.ENTRY" reaches
            # cover.entry), so ids are found in the lower-cased text, as house_rule.read_call reads them
            for m in re.finditer(r"\b([a-z_]+\.[a-z0-9_]+)\b", t.lower()):
                ents.add(m.group(1))
        # fix round 4 (V04, the lead's decision; the W08 rule of the reading): outside an entity field, an "x.y" text
        # names a device only when x is one of the house system's domains or the text is a row of the owner's table,
        # so a radio address or a file name played on a comfort player is no device. Entity fields keep every id.
        field_ids = set(house_rule._entity_field_ids(tool_input or {}))
        ents = {e for e in ents if e in field_ids or house_rule._device_string(e, self.house_table)}
        unresolved, areas = False, []
        pairs: list = []

        def walk(v, depth=0):              # fix round 3: a name or area at any depth (in target or data) counts too
            if depth > 6:
                return
            if isinstance(v, dict):
                for k, x in v.items():
                    k2 = str(k).strip().lower()
                    if k2 in house_rule.NAME_KEYS:
                        for y in (x if isinstance(x, (list, tuple)) else [x]):
                            pairs.append((k2, y))
                    walk(x, depth + 1)
            elif isinstance(v, (list, tuple)):
                for x in v:
                    walk(x, depth + 1)
        walk(tool_input or {})
        names_read: set = set()
        for key, v in pairs:
            if v is None:
                continue
            if not isinstance(v, str):
                unresolved = True                     # a name or area that is not text names no single row
                continue
            if (key, v) in names_read:                # written twice: read once (fix round 3, HOUSE-R202)
                continue
            names_read.add((key, v))
            want = v.strip().lower()
            # fix round 1 (H7-03, H7-08): only a text that is an id and nothing else is passed over here (found above),
            # and never in a room field
            if house_rule._WHOLE_ENTITY_RE.match(want) and house_rule._device_string(want, self.house_table):
                unresolved = unresolved or key in house_rule.AREA_KEYS
                continue
            rows, area_here, _doubt = house_rule.resolve_name(
                v, self.house_table, key, self.house_names(),
                house_rule.tool_key(short) in house_rule.ASSISTANT_TOOL_ARGS)        # round 7 (N5)
            if area_here:
                areas.append(want)
            elif len(rows) == 1:
                ents.add(rows[0])
            else:
                unresolved = True
        return ents, unresolved, areas

    @staticmethod
    def _filter_fields(v, out: dict, depth: int = 0, key: str | None = None):
        """Fix round 3 (W01): every value of a domain or device_class field, at any depth; a value that is not text
        is recorded as unreadable."""
        if depth > 6:
            return
        if isinstance(v, dict):
            for k, x in v.items():
                Policy._filter_fields(x, out, depth + 1, str(k).strip().lower())
        elif isinstance(v, (list, tuple)):
            for x in v:
                Policy._filter_fields(x, out, depth + 1, key)
        elif key in ("domain", "device_class"):
            if isinstance(v, str):
                out[key].append(v.strip().lower())
            else:
                out["bad"].append(key)

    def house_class(self, tool_name: str, tool_input: dict | None = None) -> tuple[str, str]:
        """Revision C (Q25): ('comfort' | 'security' | 'unclassed', why) for a house-control call, classed by
        the devices it names and the owner's table, one row per entity. Security words in the tool name or the
        arguments (unlock, disarm, garage, door, gate, camera, call_service ...) stay an extra refusal in front
        of the table; the cover words count only when the call names a cover of another class than blind, shade,
        curtain or awning. A call that names no single device, or a device with no row, is unclassed, which is
        treated like security."""
        hc = self.config.get("house_controls") or {}
        short = tool_name.split("__")[-1]
        words, joined = self.name_words(short)
        sec_w = set(hc.get("security_words", ()))
        cover_w = set(hc.get("cover_words", ()))
        ents, unresolved, areas = self._resolve_selectors(tool_input or {}, short)
        house = self.house_names()                # round 7 (N2)
        # fix round 5 (V08, one reader): every device the full reading finds is classed too, so that the class and the
        # reading can never disagree on which devices a call reaches
        reading = house_rule.read_call(short, tool_input or {}, self.house_table, require_rows=True, house=house)
        ents = set(ents) | set(reading.entities)
        classes = {e: self.entity_class(e) for e in ents}
        comfort_covers = bool(ents) and all(e.split(".", 1)[0] == "cover" and c == "comfort"
                                            for e, c in classes.items())
        sec_phr = [p for p in hc.get("security_phrases", ()) if not (comfort_covers and p in cover_w)]
        def word_hit(ws: set, jn: str, raw: str) -> bool:
            hit = ws & sec_w
            if comfort_covers:
                hit -= cover_w
            return bool(hit) or any(p in jn or p in raw.lower() for p in sec_phr)
        if word_hit(words, joined, short):
            return "security", f"{short} names a security device or a generic service call"
        texts: list[str] = []
        self._input_strings(tool_input or {}, texts)
        for t in texts:
            tw, tj = self.name_words(t)
            if word_hit(tw, tj, t):
                return "security", f"the request names a security device ({t[:40]})"
        if "security" in classes.values():
            e = sorted(k for k, c in classes.items() if c == "security")[0]
            return "security", f"{e} is a security device"
        # fix round 4 (H5): the call as the brain reads it, every key at every depth (read above)
        if reading.camera_media:                 # V04: a camera's picture played on a comfort player
            return "security", "the call plays a camera's picture"
        # fix round 3 (W01): a domain or device-class field decides which devices the house system reaches. A
        # security domain, or a device class that is not a comfort cover's, can reach a security device; a field
        # that disagrees with the device named makes the call unreadable.
        filt = {"domain": [], "device_class": [], "bad": []}
        self._filter_fields(tool_input or {}, filt)
        if filt["bad"]:
            return "unclassed", "a domain or device class field that is not a name"
        sec_domains = set(hc.get("security_domains", ())) | set(house_rule.STRICT_DOMAINS)
        if any(d in sec_domains for d in filt["domain"]) or any(
                dc not in COMFORT_COVER_CLASSES for dc in filt["device_class"]):
            return "security", "the call names a security domain or device class"
        # fix round 4 (H5, the full-read rule): only a call the brain can read in full can be comfort. A tool it does
        # not know, a key it does not know at any depth, a target that is not a text, "all" or a pattern, a key that
        # selects devices by area id, floor, label or device id, a setting of the wrong kind or for another domain, or a
        # device the owner's table does not hold: unclassed (the owner's phone; a guest's "unknown device" sentence).
        if reading.unreadable:
            return "unclassed", f"the brain cannot read all of the call ({reading.unreadable})"
        # round 7 (decision 14, N2): treated like security, in the words of an unknown device: a guest's refusal must not
        # tell that a lock or a camera answers to the name
        if reading.doubt:
            return "unclassed", f"the call uses {reading.doubt}"
        if reading.unmatched:                    # fix round 1 (H7-03): looked at whatever else the call names
            return "unclassed", "the call uses a name that is no single device's"
        if reading.unseen:
            return "unclassed", f"the call selects devices by {reading.unseen[0]}, which names no single device"
        for e in sorted(ents):
            row = self.house_table.get(e) or {}
            if any(d != e.split(".", 1)[0] for d in filt["domain"]) or any(
                    dc != str(row.get("device_class") or "").lower() for dc in filt["device_class"]):
                return "unclassed", f"a domain or device class field that is not {e}'s own"
        # fix round 3 (W02): an area call reaches every device the house system has in that area, and the brain sees
        # only its table. It is comfort only when a domain field limits it to the comfort domains (every light,
        # climate, fan and media player is comfort by the spec unless the owner moved its row), no row of those
        # domains that is there, or whose area the table does not record, is anything but comfort, and at least one
        # row is recorded in each area named. Otherwise it names no single device: unclassed, whatever the area
        # holds (so that a guest's refusal does not tell which areas hold a security device).
        if areas:
            # fix round 4 (V03): the domain fields, else the domains the tool itself fixes (a light intent reaches
            # lights only, a climate intent thermostats only, a media intent media players only)
            doms = filt["domain"] or [d for d in reading.domain_filter]
            exact, reach = house_rule.area_reach(areas, doms, self.house_table)
            if not doms or not set(doms) <= set(house_rule.COMFORT_FILTER_DOMAINS):
                return "unclassed", "an area call that may reach any kind of device"
            if any(not house_rule.area_reach([a], doms, self.house_table)[0] for a in areas) or any(
                    self.entity_class(e) != "comfort" for e in reach):
                return "unclassed", "the table does not show every device in that area"
            for a in areas if house is not None else ():           # round 7 (N2): and what the house itself has there
                doubt = house.area_doubt(a, doms)
                if doubt:
                    return "unclassed", f"the call uses {doubt}"
            if not ents and not unresolved:
                return "comfort", "lights, climate, fans or media players in one area"
        if not ents or unresolved:
            return "unclassed", f"{short} names no single device"
        if "unclassed" in classes.values():
            e = sorted(k for k, c in classes.items() if c == "unclassed")[0]
            return "unclassed", f"{e} has no row in the owner's table"
        return "comfort", "lights, scenes, climate, media or blinds"

    def house_confirm_by(self, tool_name: str, tool_input: dict | None = None) -> str:
        """Q26: opening, unlocking, disarming and the cameras need the paired phone; locking, arming and closing take
        a crown hold or the phone. Fix round 2: the phone unless the call is proved to be on house_rule's closed list."""
        texts = [tool_name.split("__")[-1]]
        self._input_strings(tool_input or {}, texts)
        for t in texts:
            if self.name_words(t)[0] & set(PHONE_ONLY_WORDS):
                return "phone"
            if re.search(r"\bcamera\.", t, re.I):       # fix round 5 (V08): any letter case
                return "phone"
        # fix round (M03): in the house system "turn off" (or "toggle") on a lock unlocks it and on an alarm panel
        # disarms it, and a toggle on a garage, gate, door or window cover may open it: these need the phone too.
        # A switch-off or toggle that names no single device may reach any of them, so it needs the phone as well.
        verbs = set()
        for t in texts:
            verbs |= self.name_words(t)[0]
        if verbs & set(OFF_OR_TOGGLE_WORDS):
            ents, unresolved = self._resolve_entities(tool_input or {})
            if not ents or unresolved:
                return "phone"
            for e in ents:
                domain = e.split(".", 1)[0]
                if domain in PHONE_WHEN_OFF_DOMAINS:
                    return "phone"
                if domain == "cover" and "toggle" in verbs and self.entity_class(e) != "comfort":
                    return "phone"
        # fix round 2 (house commands, findings Y01 and Y02 of the second review): the word lists above stay as an
        # extra refusal in front, but they no longer decide alone. The paired phone is the default; a crown hold is
        # offered only when the call is PROVED to be on the closed list of house_rule.CROWN_LIST (locking, arming,
        # closing, a read of a device that is not a camera, a plain switch of a row that is security only for its
        # domain, a read-only list). Every other verb, value, shape or argument answers "phone".
        short = tool_name.split("__")[-1]
        reading, reach = self._read_and_reach(short, tool_input or {})
        # (fix round 3, HOUSE-R201: `reach` is what the question names its devices from, members of scenes and groups too)
        if any(self._feeds_camera(e) for e in reach):
            return "phone"     # round 7 (decision 11; R01 too, fix round 1, H7-01): whatever is done to it, a read too
        if any(self._row_not_borne_out(e) for e in reach):
            return "phone"     # fix round 1 (H7-02): the owner's row says comfort and the house's list does not
        by, _why = house_rule.confirm_by(reading, self.entity_class, self._house_plain_words(texts),
                                         self.house_table, self._row_words_ok)
        if by != "phone" and (self._member_needs_phone(reading, reach, texts) or any(
                house_reach.needs_phone(d) for d in house_reach.strict_devices(
                    reading, short, tool_input or {}, reach, self._strict_noun))):
            return "phone"     # fix round 2 (HOUSE-R104): a scene or a group asks for no less than any device in it
        return by

    def _member_needs_phone(self, reading, reach: dict, texts: list) -> bool:
        """HOUSE-R104: what is done to these scenes and groups needs the phone when it is done to one device in them."""
        named = set(reading.devices)
        members = [e for e in reach if e not in named]
        if not members:
            return False
        alone, plain = replace(reading, domains=[]), self._house_plain_words(texts)
        return any(self.entity_class(e) != "comfort"
                   and not house_rule.entity_on_list(alone, e, plain_words_ok=plain and self._row_words_ok(e))
                   for e in members)

    def _fresh_list(self) -> "owner_files.Snapshot | None":
        """The house's own device list, when it is in force and fresh, for a table of the policy folder."""
        ok = self.from_policy_folder and owner_files.snapshot_fresh(self.house_snapshot, self.clock())
        return self.house_snapshot if ok else None

    def _read_and_reach(self, short: str, tool_input: dict) -> tuple:
        """Fix round 3 (HOUSE-R201): (the call as it is read, every known device it may reach: house_reach.reached). The
        decision and the text of the question both start here."""
        reading = house_rule.read_call(short, tool_input, self.house_table, require_rows=True, house=self.house_names())

        def members(e: str) -> list:
            own, listed = self._members(e, self.house_table.get(e) or {})
            return own + listed
        return reading, house_reach.reached(reading, tool_input, self.house_table, self._fresh_list(), members,
                                            house_rule.tool_key(short) in house_rule.ASSISTANT_TOOL_ARGS)

    def _strict_noun(self, entity: str, known: dict | None = None) -> str:
        """What the question calls this device when a call reaches it (house_reach.NOUNS); "" for one that neither the
        owner's table, R01, `feeds` nor its own kind makes a security device or a camera."""
        ready = self._known("noun") if known is None else None
        if ready is not None and entity in ready:
            return ready[entity]
        domain = entity.split(".", 1)[0]
        if domain in house_reach.NOT_SWITCHED:
            return ""
        if domain in house_rule.CAMERA_DOMAINS or (known["camera"][entity] if known else self._feeds_camera(entity)):
            return "camera"
        if (known["class"][entity] if known else self.entity_class(entity)) != "security":
            return ""
        if domain == "cover":
            kinds = {str(x.get("device_class") or "").lower() for x in
                     (self.house_table.get(entity) or {}, self._listed(entity)[1] or {})} - {""}
            return "blind" if kinds and kinds <= set(house_reach.WINDOW_CLASSES) else "door"
        return {"lock": "lock", "alarm_control_panel": "alarm", "valve": "valve"}.get(domain, "device")

    def strict_reach(self, tool_name: str, tool_input: dict | None = None) -> tuple:
        """Fix round 3 (HOUSE-R201): for a call that reaches more than one named device, the strict ones among those the
        decision looked at, the gravest first (house_reach.StrictDevice; the names of as many as the phone names)."""
        tool_input = tool_input or {}
        if not self.is_house_tool(tool_name, tool_input):
            return ()
        short = tool_name.split("__")[-1]
        reading, reach = self._read_and_reach(short, tool_input)
        reading = house_reach.with_verb(reading, short, tool_input, self.house_table)
        if not house_reach.is_wide(reading):
            return ()
        out = house_reach.strict_devices(reading, short, tool_input, reach, self._strict_noun)
        listed = self._fresh_list()
        for n, d in enumerate(out[:house_reach.NAMED]):
            name = " ".join(str((self.house_table.get(d.entity) or {}).get("name") or "").split())
            name = name or " ".join(next(iter(listed.names_of(d.entity) if listed else ()), "").split())
            twin = bool(name and listed and listed.answering(name)[1] - {d.entity})
            out[n] = d._replace(name=name, twin=twin)
        return tuple(out)

    def confirm_request(self, tool_name: str, tool_input: dict, d: "Decision") -> ConfirmRequest:
        """What the application's confirm hook is handed for this "ask"."""
        return ConfirmRequest(tool_name, tool_input, d.reason, self.role, d.confirm_by or "crown_or_phone",
                              target_unsure=self._target_unsure(tool_name, tool_input),
                              strict=self.strict_reach(tool_name, tool_input))

    def _row_words_ok(self, entity: str) -> bool:
        """Rule (e), fix round 3 (W07): False when the row's own entity id, name or area holds a word of the spec's
        security class (house_line.SECURITY_WORDS, the list the [house] line already leaves such rows out by: it
        holds cctv, cam and the Arabic words): a plug named "Porch CCTV power" feeds a camera, and switching it off
        needs the paired phone."""
        known = self._known("words")
        if known is not None and entity in known:
            return known[entity]
        from .app.house_line import _security_hint
        row = self.house_table.get(entity) or {}
        # fix round 8 (S04, the lead's decision): the camera words (house_rule.CAMERA_SOURCE_WORDS, English and Arabic,
        # matched as H10 (2) matches them: "NVR1", "IPCam", "Blue Iris") in the row's own entity id or name also keep
        # rule (e) off it: a plug that powers a video recorder feeds the cameras (the spec: "cameras and their power")
        if any(house_rule._camera_word(t) for t in (entity, str(row.get("name") or ""))):
            return False
        if self._feeds_camera(entity):           # round 7 (decision 11, R01)
            return False
        return not _security_hint(entity, row)

    # -------------------------------------------------- names the owner declared plain (round 7, decision 12)

    def _declared_why(self, text) -> str:
        from .app.house_line import SECURITY_WORDS, SECURITY_WORDS_AR
        hc = self.config.get("house_controls") or {}
        return house_rule.declared_name_why(
            text, set(hc.get("security_words", ())) | set(PHONE_ONLY_WORDS) | set(SECURITY_WORDS),
            tuple(hc.get("security_phrases", ())) + SECURITY_WORDS_AR)

    def _camera_inputs(self) -> set:
        """Every name the owner marked as a camera's on ANY player, folded (fix round 1, H7-05)."""
        known = self._known("inputs")
        if known is not None:
            return known
        return {house_rule.camera_fold(n) for row in self.house_table.values() for n in row.get("camera_sources") or ()
                if isinstance(n, str)}

    def ignored_plain_names(self) -> dict:
        """{player: the names the owner declared plain that the brain does not accept}, for the audit and the owner."""
        out, cameras = {}, self._camera_inputs()
        for e, row in self.house_table.items():
            bad = [n for k in ("plain_sources", "plain_channels") for n in row.get(k) or ()
                   if self._declared_why(n) or house_rule.camera_fold(n) in cameras]
            if bad:
                out[e] = bad
        return out

    def _owner_plain(self, tool_name: str, tool_input: dict) -> bool:
        """Decision 12, the one loosening the owner can make: the UNLOCKED OWNER, one player named by its own id in an
        entity field, one call that only selects a source (or plays an app or a channel by its name), and every such
        name exactly one the owner declared plain for that player. The declared name is then put in the place of a
        built-in plain one and the call is judged again by the whole house rule: anything else in it that asks, asks."""
        if self.clock() >= self._unlock_until:
            return False                         # never a guest, nor a mode that has no unlock
        r = house_rule.read_call(tool_name.split("__")[-1], tool_input, self.house_table, require_rows=True,
                                 house=self.house_names())
        if (len(r.entities) != 1 or r.candidates or r.unresolved or r.areas or r.unseen or r.wide or r.doubt
                or r.camera_media or r.no_row):
            return False
        player = r.entities[0]
        row = self.house_table.get(player) or {}
        cameras = self._camera_inputs()
        lists = {k: {house_rule.squeeze(n) for n in row.get(k) or () if isinstance(n, str) and not self._declared_why(n)
                     and house_rule.camera_fold(n) not in cameras} for k in ("plain_sources", "plain_channels")}
        if not any(lists.values()) or house_rule.domain_of(player) != "media_player":
            return False
        found: dict[str, list] = {"entity": [], "source": [], "media_content_id": [], "media_content_type": []}

        def walk(v, key=None, depth=0) -> bool:
            """Every value of the call, by key; False when it carries a key this rule does not know."""
            if depth > house_rule.MAX_DEPTH:
                return False
            if isinstance(v, dict):
                return all(walk(x, str(k), depth + 1) for k, x in v.items())
            if isinstance(v, (list, tuple)):
                return all(walk(x, key, depth + 1) for x in v)
            if not isinstance(v, str):
                return False
            kind = "entity" if key in house_rule.ENTITY_KEYS else key
            if kind not in found:            # a generic service call too: it is always asked
                return False
            found[kind].append(v)
            return True
        if not walk(tool_input):
            return False
        does = str(house_rule.tool_key(tool_name.split("__")[-1])).removeprefix("media_player_")
        if does == "select_source" and found["source"] and not found["media_content_id"] + found["media_content_type"]:
            names, allowed = found["source"], lists["plain_sources"]
        elif does == "play_media" and found["media_content_id"] and not found["source"]:
            types = {house_rule.squeeze(t) for t in found["media_content_type"]}
            names = found["media_content_id"]
            allowed = (lists["plain_channels"] if types == {"channel"} else
                       lists["plain_sources"] if types and types <= set(house_rule.APP_TYPES) else set())
        else:
            return False
        if not all(house_rule.squeeze(n) in allowed and not self._declared_why(n)
                   and house_rule.camera_fold(n) not in cameras for n in names):
            return False
        plain = {"source": "netflix", "media_content_id": "netflix", "media_content_type": "app"}

        def swap(v, key=None):
            if isinstance(v, dict):
                return {k: swap(x, k) for k, x in v.items()}
            if isinstance(v, (list, tuple)):
                return [swap(x, key) for x in v]
            return plain.get(key, v)
        return self.house_class(tool_name, swap(tool_input))[0] == "comfort"

    def _house_plain_words(self, texts: list) -> bool:
        """Rule (e) of house_rule: True when no security word or phrase of the existing lists (policy_defaults
        house_controls security_words and security_phrases, and PHONE_ONLY_WORDS) is in the tool's name, an
        argument's name or an argument's value."""
        hc = self.config.get("house_controls") or {}
        bad = set(hc.get("security_words", ())) | set(PHONE_ONLY_WORDS)
        phrases = tuple(hc.get("security_phrases", ()))
        for t in texts:
            ws, joined = self.name_words(t)
            if ws & bad or any(p in joined or p in t.lower() for p in phrases):
                return False
        return True

    def outside_phone_words(self, tool_name: str, tool_input: dict | None = None) -> bool:
        """Fix round 4 (V02): True when a word of PHONE_ONLY_WORDS is in the tool's full name (every part between
        "__", the server's name included) or in an argument's name or value, at any depth."""
        texts = [p for p in str(tool_name).split("__") if p and p != "mcp"]
        self._input_strings(tool_input or {}, texts)
        return any(self.name_words(t)[0] & set(PHONE_ONLY_WORDS) for t in texts)

    def is_device_list_call(self, tool_name: str, tool_input: dict | None = None) -> bool:
        """Round 7 (decision 17): a house read or list call that names no device, no area and nothing the brain
        cannot read (list_entities {}, get_states {}, GetLiveContext {}, a list of one domain): the device list."""
        r = house_rule.read_call(tool_name.split("__")[-1], tool_input or {}, self.house_table, require_rows=True)
        return (r.op in ("read", "list") and not r.unreadable and not r.devices and not r.areas and not r.unresolved
                and not r.unseen and not r.wide and not r.no_row)

    def guest_list_text(self) -> str:
        """Round 7 (decision 17): what a guest hears for the device list: the comfort devices they may switch now
        (the same ids as their [house] line and house_devices, never a state, never a security row), or the
        guests-off sentence when the owner has not allowed guests."""
        from .app.house_line import house_devices_result     # (the app package imports this module)
        if not self.guest_house_allowed:
            return self.house_refusal("guests_off")
        text, _err = house_devices_result(self, {}, self.known_rows() if self.known_rows else None)
        return text if text.startswith("Devices you may switch") else GUEST_LIST_NONE

    def house_refusal(self, klass: str) -> str:
        owner = self.owner_name or "the owner"
        cap = self.owner_name or "The owner"
        if klass == "security":
            return HOUSE_LINE_SECURITY.format(owner=owner, Owner=cap)
        if klass == "unclassed":
            return HOUSE_LINE_UNCLASSED.format(owner=owner, Owner=cap)
        return HOUSE_LINE_GUESTS_OFF.format(owner=owner, Owner=cap)

    # -------------------------------------------------- money (Q17)

    @staticmethod
    def _field_name(k: str) -> str:
        k = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", str(k))
        return re.sub(r"[\-\s.]+", "_", k).lower()

    def money_in_input(self, v, depth: int = 0) -> str | None:
        """Q17: a money field (whole name) or a money-looking value (an IBAN, an amount with a currency)
        anywhere in a call's input. Returns what was found, or None."""
        if depth > 6:
            return None
        if isinstance(v, dict):
            for k, x in v.items():
                if self._field_name(k) in MONEY_FIELDS:
                    return f"field {k}"
                hit = self.money_in_input(x, depth + 1)
                if hit:
                    return hit
        elif isinstance(v, (list, tuple)):
            for x in v:
                hit = self.money_in_input(x, depth + 1)
                if hit:
                    return hit
        elif isinstance(v, str):
            t = v.strip()
            if any(r.match(t) for r in MONEY_VALUE_RES):
                return "a money value"
        return None

    def _decide_outside(self, tool_name: str, tool_input: dict) -> Decision:
        cfg = self.config["outside_tools"]
        conn = self.config.get("connectors", {})
        short = tool_name.split("__")[-1]
        words, joined = self.name_words(short)
        short_low = short.lower()
        if self._word_hit(words, joined, short_low, cfg["money_words"], cfg.get("money_phrases", ())):
            return Decision("deny", MONEY_REFUSAL, rule="never_moves_money")
        if self.money_in_input(tool_input):                       # Q17: whatever the table says
            return Decision("deny", MONEY_REFUSAL, rule="never_moves_money")
        if self._money_server(tool_name):
            return Decision("deny", MONEY_REFUSAL, rule="money_server")       # round 7: the owner marked the server
        table = self.connector_decision(tool_name)
        if table == "never":
            return Decision("deny", "the owner's table says this tool is never used", rule="connector_never")
        if tool_name in cfg["developer_only"]:                       # Q15: no developer switch
            if self._secret_touch(tool_input):
                return Decision("deny", "the API key and the process environment are off limits", rule="secret")
            return Decision("deny", "shell and file tools are not part of everyday mode; developers use owner mode "
                                    "under their own login", rule="developer_tools_off")
        if not tool_name.startswith("mcp__") and table is None:
            unknown = conn.get("unknown_builtin", "never")
            if unknown != "allow":
                return Decision("deny", f"{tool_name} is not a tool Risha uses", rule="unknown_builtin")
        if self.remote_active and not self.remote_disclosed:
            return Decision("deny", "the remote session has not been announced yet", rule="remote_undisclosed")
        if not self.spend.may_spend():
            return Decision("deny", "the monthly spend cap is reached", rule="spend_cap")
        sensitive = self._word_hit(words, joined, short_low, cfg["confirm_words"], cfg.get("confirm_phrases", ()))
        role = self.role
        if tool_name == SKILL_TOOL_NAME and role == "guest":     # round 4, step 6
            if str(tool_input.get("name", "")) in self.guest_skills:
                return Decision("allow", rule="guest_skill_open")
            return Decision("deny", "that skill is for the owner; the owner has to unlock first",
                            rule="guest_skill_closed")
        if self.is_house_tool(tool_name, tool_input):     # revision C, Q25 (owner table per entity)
            if house_rule.names_too_many(tool_input, self.house_table):     # round 7, fix round 3 (HOUSE-R202)
                return Decision("deny", HOUSE_LINE_TOO_MANY.format(n=house_rule.MAX_NAMED), rule="house_too_many")
            klass, why = self.house_class(tool_name, tool_input)
            if role == "guest":
                if klass != "comfort":
                    # round 7 (decision 17, U3-08): a guest's call for the whole device list stays refused, with
                    # the comfort-list sentence instead of the lock words (same decision, same rule)
                    text = (self.guest_list_text() if klass == "unclassed" and self.is_device_list_call(
                        tool_name, tool_input) else self.house_refusal(klass))
                    return Decision("deny", text,
                                    rule="house_owner_only" if klass == "security" else "house_unclassed")
                if not self.guest_house_allowed:
                    return Decision("deny", self.house_refusal("guests_off"), rule="house_guests_off")
                return Decision("allow", rule="house_comfort")
            if klass == "comfort":
                return Decision("allow", rule="house_comfort")
            if klass == "unclassed" and self._owner_plain(tool_name, tool_input):
                return Decision("allow", rule="house_owner_plain")            # round 7 (decision 12)
            key = self._grant_key(tool_name, tool_input)
            if self._grants.get(key, 0.0) > self.clock():
                return Decision("allow", "confirmed by the owner", rule="confirmed")
            by = self.house_confirm_by(tool_name, tool_input)
            how = "from your phone" if by == "phone" else "hold my crown or use your phone"
            return Decision("ask", f"a house device that only the owner controls ({why}); {how}",
                            rule="house_confirm", confirm_by=by)
        guest_ok = any(fnmatch.fnmatchcase(tool_name, p) for p in cfg["guest_patterns"])
        # round 4, step 7: what a guest may do, the owner may do without being asked (before, an owner's
        # light command not yet in the connector table was asked aloud while a guest's went through)
        if guest_ok and table != "confirm" and not (sensitive and table != "allow"):
            return Decision("allow", rule="guest_ability")
        if role == "guest":
            return Decision("deny", "that touches the owner's things; the owner has to unlock first "
                                    "(local page or Remote Control)", rule="owner_unlock_needed")
        if table == "allow":
            return Decision("allow", rule="connector_allow")
        if table == "confirm" or sensitive or conn.get("unknown_tool", "confirm") == "confirm":
            key = self._grant_key(tool_name, tool_input)
            if self._grants.get(key, 0.0) > self.clock():
                return Decision("allow", "confirmed by the owner", rule="confirmed")
            by = "voice_ok" if tool_name in SPOKEN_YES_ANSWERS else "crown_or_phone"
            # fix round 4 (V02, the lead's decision): a tool of a server that is neither a house server nor a row of
            # the owner's connector table needs the paired phone when a phone-only word (unlock, disarm, open, camera
            # ...) is in its full name (server part and tool part) or its arguments. A reading of names only: the
            # brain cannot know what an unknown connector does; the owner's table is where it gets its class.
            # (a "confirm" kept after a refused reload must not ask for less than no row at all: U7-05)
            # (nor may a "confirm" row that is written another way: HOUSE-R102)
            if tool_name.startswith("mcp__") and (
                    table is None or not self._exact_row(tool_name) or (tool_name.split("__")[1], short) in self._kept_rows) \
                    and self.outside_phone_words(tool_name, tool_input):
                by = "phone"
            if table == "confirm" or sensitive:
                return Decision("ask", "this sends, deletes or shares something; the owner has to allow it",
                                rule="confirm_sensitive", confirm_by=by)
            return Decision("ask", "this tool is not in the owner's connector table yet; the owner has to allow it",
                            rule="confirm_unknown", confirm_by=by)
        return Decision("allow", rule="owner")

    async def authorize(self, tool_name: str, tool_input: dict | None = None, *, layer: str = "hook") -> Decision:
        """decide(), and for 'ask' call the application's confirm hook. Returns allow or deny."""
        tool_input = dict(tool_input or {})
        d = self.decide(tool_name, tool_input, layer=layer)
        if d.behavior != "ask":
            return d
        answer, why = False, "nobody is set up to confirm"
        req, asked_under, asked_in = None, self.files_epoch, self.unlock_epoch
        if self.confirm is not None:
            try:
                req = self.confirm_request(tool_name, tool_input, d)
                answer = bool(await asyncio.wait_for(self.confirm(req), self.config["confirm_timeout_seconds"]))
                why = "the owner said no"
            except asyncio.TimeoutError:
                why = "no answer in time"
            except Exception:
                log.exception("confirm hook failed")
                why = "the confirmation could not be asked"
        if answer and self.role != "owner":            # the unlock ran out while we were asking
            answer, why = False, "the owner unlock ran out"
        if answer and self.unlock_epoch != asked_in:       # fix round 1 (U7-08): asked in an unlock that has ended
            answer, why = False, "the owner's unlock ended while the question was open"
        if answer and self.files_epoch != asked_under:     # round 7 (decision 5): what was asked may no longer hold
            answer, why = False, "the owner's table or the house's device list changed while the question was open"
        if answer:
            self._grants[self._grant_key(tool_name, tool_input)] = self.clock() + self.config["confirm_grant_seconds"]
            out = Decision("allow", "confirmed by the owner", rule="confirmed")
        else:
            out = Decision("deny", f"not confirmed: {why}", rule="not_confirmed")
        self.audit.record("confirmation", layer=layer, tool=tool_name, input=tool_input, answer=answer,
                          reason=out.reason, by=getattr(req, "answered_by", None))
        return out

    def _target_unsure(self, tool_name: str, tool_input: dict) -> bool:
        """Round 7 (N2, N9): the house server may answer a name of this house call with another device than the table's
        row, or has more in the room than comfort devices, so the question carries the warning."""
        house = self.house_names()
        if house is None or not self.is_house_tool(tool_name, tool_input):
            return False
        r = house_rule.read_call(tool_name.split("__")[-1], tool_input, self.house_table, house=house)
        # fix round 1 (H7-02): and a row the owner calls comfort that the house's own list does not bear out
        return (bool(r.doubt) or any(house.area_doubt(a, r.domain_filter) for a in r.areas)
                or any(self._row_not_borne_out(e) for e in r.devices))

    # ------------------------------------------- shapes the Agent SDK needs

    async def pre_tool_use_hook(self, input_data: dict, tool_use_id: str | None = None, context=None) -> dict:
        """A PreToolUse hook callback. deny blocks the call; ask hands it to the permission flow
        (can_use_tool); allow lets it through, with rewritten input when a house rule changed it."""
        try:
            d = self.decide(input_data.get("tool_name", ""), input_data.get("tool_input") or {}, layer="hook")
            out = {"hookEventName": "PreToolUse", "permissionDecision": d.behavior}
            if d.reason:
                out["permissionDecisionReason"] = d.reason
            if d.updated_input is not None and d.behavior == "allow":
                out["updatedInput"] = d.updated_input
            return {"hookSpecificOutput": out}
        except Exception:                               # never fail open
            log.exception("PreToolUse hook failed")
            return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                           "permissionDecisionReason": "the policy check failed, so the call is refused"}}

    async def can_use_tool(self, tool_name: str, input_data: dict, context=None):
        """A can_use_tool callback: resolves 'ask' through the confirm hook."""
        try:
            from claude_agent_sdk import PermissionResultAllow, PermissionResultDeny
        except ImportError:                             # the SDK is optional for this package
            PermissionResultAllow = PermissionResultDeny = None
        try:
            d = await self.authorize(tool_name, input_data, layer="can_use_tool")
        except Exception:
            log.exception("can_use_tool failed")
            d = Decision("deny", "the policy check failed, so the call is refused")
        if PermissionResultAllow is None:
            return {"behavior": d.behavior, "message": d.reason, "updated_input": d.updated_input}
        if d.allowed:
            return PermissionResultAllow(updated_input=d.updated_input)
        return PermissionResultDeny(message=d.reason)

    # ------------------------------------------------------------- summary

    def summary(self) -> dict:
        """For the status tool: mode, unlock state, remote session, spend."""
        return {"mode": self.mode, "role": self.role, "unlock_minutes_left": round(self.unlock_remaining_s / 60.0, 1),
                "remote_session": self.remote_active, "remote_disclosed": self.remote_disclosed,
                "quiet_hours": self.quiet_hours_now(), "spend_state": self.spend.state,
                "spend_fraction": round(self.spend.fraction, 3)}
