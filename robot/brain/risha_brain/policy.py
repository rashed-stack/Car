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
import datetime as _dt
import fnmatch
import json
import logging
import os
import re
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path

from .paths import load_data, load_spec

log = logging.getLogger("risha.policy")

BODY_PREFIX = "mcp__body__"
MONEY_REFUSAL = ("Risha never moves money. I can prepare the draft or the cart and hand it to the "
                 "owner's phone.")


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


class AuditLog:
    """Every tool call and decision, as JSON lines. Kept in memory (the last 5000) and, when a path
    is given, appended to that file (mode 0600). The file is rotated at `max_bytes` and `keep` old
    files are kept (review B19); lines older than `retention_days` are dropped by tidy().
    The text of memory calls (notes, forget text) is never written: a forgotten note must not live
    on in the audit log (review S19)."""

    REDACT_PREFIXES = ("mcp__memory__", "memory.")

    def __init__(self, path: str | Path | None = None, clock=time.time, *, max_bytes: int = 1_000_000,
                 keep: int = 3, retention_days: float = 90.0):
        self.path = Path(path) if path else None
        self.entries: deque = deque(maxlen=5000)
        self._clock = clock
        self.max_bytes, self.keep, self.retention_days = int(max_bytes), int(keep), float(retention_days)
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, kind: str, **fields) -> dict:
        entry = {"ts": _dt.datetime.fromtimestamp(self._clock(), _dt.timezone.utc).isoformat(timespec="milliseconds"),
                 "kind": kind}
        tool = str(fields.get("tool") or "")
        if tool.startswith(self.REDACT_PREFIXES) or tool in ("remember", "recall", "forget"):
            for k in ("input", "result"):
                if k in fields and fields[k] is not None:
                    fields[k] = self._redact(fields[k])
        entry.update({k: self._trim(v) for k, v in fields.items() if v is not None})
        self.entries.append(entry)
        if self.path:
            try:
                self._rotate_if_needed()
                fd = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
                with os.fdopen(fd, "a", encoding="utf-8") as f:
                    f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")
            except OSError:
                log.exception("audit log write failed")
        return entry

    @staticmethod
    def _redact(v):
        if isinstance(v, dict):
            return {k: (f"<{len(str(x))} chars>" if isinstance(x, str) else x) for k, x in v.items()}
        if isinstance(v, str):
            return f"<{len(v)} chars>"
        return v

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
        if not self.path:
            return 0
        cutoff = self._clock() - self.retention_days * 86400.0
        dropped = 0
        for p in [self.path] + [self.path.with_name(f"{self.path.name}.{i}") for i in range(1, self.keep + 1)]:
            if not p.exists():
                continue
            keep = []
            for line in p.read_text(encoding="utf-8").splitlines():
                try:
                    ts = _dt.datetime.fromisoformat(json.loads(line)["ts"]).timestamp()
                except (ValueError, KeyError, TypeError):
                    ts = cutoff                     # unreadable lines go too
                if ts > cutoff:
                    keep.append(line)
                else:
                    dropped += 1
            _atomic_write(p, "".join(x + "\n" for x in keep))
        return dropped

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


def _atomic_write(path: Path, text: str, mode: int = 0o600):
    """Write a whole file so that a crash leaves either the old or the new content, never half."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp{os.getpid()}")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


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


class Policy:
    def __init__(self, *, devices=None, config: dict | None = None, audit: AuditLog | None = None,
                 confirm=None, clock=time.time, spend: SpendMeter | None = None, mode: str = "product",
                 developer_switch: bool = False, body=None, spend_path: str | Path | None = None):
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
        self.developer_switch = developer_switch
        self._unlock_until = 0.0
        self._unlock_source = None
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
        self._unlock_until = self.clock() + self.config["owner_unlock_minutes"] * 60.0
        self._unlock_source = source
        self.audit.record("unlock", source=source, minutes=self.config["owner_unlock_minutes"])
        return self._unlock_until

    def lock(self):
        self._unlock_until = 0.0
        self._grants.clear()
        self.audit.record("lock")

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
        self.audit.record("remote_disclosed", owner=self.remote_owner)

    def enable_remote_camera(self, by: str = "person at the robot"):
        """Only a physical action at the robot may call this (the crown touch or the local page)."""
        self.remote_camera_enabled = True
        self.audit.record("remote_camera_enabled", by=by)

    def end_remote_session(self):
        self.remote_active = self.remote_disclosed = self.remote_camera_enabled = False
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
            return False, "the camera stays off in a remote session until a person at the robot enables it"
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
            self.audit.record("decision", layer=layer, tool=tool_name, input=dict(tool_input or {}), role=self.role,
                              decision=d.behavior, reason=d.reason or None, rule=d.rule,
                              remote=self.remote_active or None)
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

    def connector_decision(self, tool_name: str) -> str | None:
        """'allow', 'confirm' or 'never' from the per-connector table (spec brain.policy_defaults
        sensitive_tools), or None when the tool has no entry."""
        t = self.config.get("connectors", {})
        if tool_name.startswith("mcp__"):
            parts = tool_name.split("__")
            server, tool = (parts[1], parts[-1]) if len(parts) >= 3 else ("", parts[-1])
            return (t.get("servers", {}).get(server) or {}).get(tool)
        return t.get("builtin", {}).get(tool_name)

    def _secret_touch(self, tool_input: dict) -> bool:
        text = json.dumps(tool_input, default=str)
        marks = self.config["outside_tools"].get("secret_markers", [])
        if any(m.lower() in text.lower() for m in marks):
            return True
        cmd = str(tool_input.get("command", ""))
        return bool(re.search(r"(^|[;&|(`$\s])(env|printenv|set|export)(\s|$|[;&|)])", cmd))

    # -------------------------------------------------- house controls (Q25)

    def is_house_tool(self, tool_name: str) -> bool:
        hc = self.config.get("house_controls") or {}
        return any(fnmatch.fnmatchcase(tool_name, p) for p in hc.get("patterns", ()))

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

    def house_class(self, tool_name: str, tool_input: dict | None = None) -> tuple[str, str]:
        """Review B07/S4, proposal Q25: ('comfort' | 'security' | 'unclassed', why) for a house-control tool.

        security: a security word in the tool name or in any argument (lock, alarm, garage, door, camera,
        call_service...), or a Home Assistant domain or entity outside the guest domains that is a
        security domain (lock.front_door, alarm_control_panel, cover...).
        comfort: a comfort word in the name (light, scene, media, climate...) or every named domain or
        entity in a guest domain, and nothing else named. Everything else is unclassed, which takes the
        stricter class (owner-only, asked)."""
        hc = self.config.get("house_controls") or {}
        short = tool_name.split("__")[-1]
        words, joined = self.name_words(short)
        sec_w, com_w = set(hc.get("security_words", ())), set(hc.get("comfort_words", ()))
        guest_dom, sec_dom = set(hc.get("guest_domains", ())), set(hc.get("security_domains", ()))
        if words & sec_w or any(p in joined or p in short.lower() for p in hc.get("security_phrases", ())):
            return "security", f"{short} names a security device or a generic service call"
        texts: list[str] = []
        self._input_strings(tool_input or {}, texts)
        domains: set[str] = set()
        for t in texts:
            tw, tj = self.name_words(t)
            if tw & sec_w or any(p in tj for p in hc.get("security_phrases", ())):
                return "security", f"the request names a security device ({t[:40]})"
            for m in re.finditer(r"\b([a-z_]+)\.[a-z0-9_]+", t):         # entity ids: lock.front_door
                domains.add(m.group(1))
            if t in guest_dom or t in sec_dom:                              # "domain": "lock"
                domains.add(t)
        if domains & sec_dom:
            return "security", f"security domain {sorted(domains & sec_dom)[0]}"
        if domains - guest_dom:
            return "unclassed", f"domain {sorted(domains - guest_dom)[0]} is not a guest house control"
        if words & com_w or domains:
            return "comfort", "lights, scenes, media or climate"
        return "unclassed", f"{short} names no device class; the stricter class applies"

    def _decide_outside(self, tool_name: str, tool_input: dict) -> Decision:
        cfg = self.config["outside_tools"]
        conn = self.config.get("connectors", {})
        short = tool_name.split("__")[-1]
        words, joined = self.name_words(short)
        short_low = short.lower()
        if self._word_hit(words, joined, short_low, cfg["money_words"], cfg.get("money_phrases", ())):
            return Decision("deny", MONEY_REFUSAL, rule="never_moves_money")
        table = self.connector_decision(tool_name)
        if table == "never":
            return Decision("deny", "the owner's table says this tool is never used", rule="connector_never")
        if tool_name in cfg["developer_only"]:
            if not (self.developer_switch and self.role == "owner"):
                return Decision("deny", "shell and file tools are off unless the owner turns on the developer switch",
                                rule="developer_switch")
            if self._secret_touch(tool_input):
                return Decision("deny", "the API key and the process environment are off limits, even with the "
                                        "developer switch", rule="secret")
            if tool_name in cfg.get("developer_confirm", ()):
                key = self._grant_key(tool_name, tool_input)
                if self._grants.get(key, 0.0) > self.clock():
                    return Decision("allow", "confirmed by the owner", rule="confirmed")
                return Decision("ask", "the developer switch runs this on the robot; the owner has to say yes "
                                       "to each command", rule="developer_confirm")
            return Decision("allow", rule="developer_switch")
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
        if self.is_house_tool(tool_name):                 # review B07/S4, proposal Q25
            klass, why = self.house_class(tool_name, tool_input)
            if klass != "comfort":
                if role == "guest":
                    return Decision("deny", "door locks, alarms, the garage and other house devices that are not "
                                            "lights, scenes, music or heating need the owner; the owner has to "
                                            f"unlock first ({why})", rule="house_owner_only")
                if not (klass == "unclassed" and table == "allow"):
                    key = self._grant_key(tool_name, tool_input)
                    if self._grants.get(key, 0.0) > self.clock():
                        return Decision("allow", "confirmed by the owner", rule="confirmed")
                    return Decision("ask", f"a house device that only the owner controls; the owner has to say yes "
                                           f"({why})", rule="house_confirm")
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
            if table == "confirm" or sensitive:
                return Decision("ask", "this sends, deletes or shares something; the owner has to say yes",
                                rule="confirm_sensitive")
            return Decision("ask", "this tool is not in the owner's connector table yet; the owner has to say yes",
                            rule="confirm_unknown")
        return Decision("allow", rule="owner")

    async def authorize(self, tool_name: str, tool_input: dict | None = None, *, layer: str = "hook") -> Decision:
        """decide(), and for 'ask' call the application's confirm hook. Returns allow or deny."""
        tool_input = dict(tool_input or {})
        d = self.decide(tool_name, tool_input, layer=layer)
        if d.behavior != "ask":
            return d
        answer, why = False, "nobody is set up to confirm"
        if self.confirm is not None:
            try:
                req = ConfirmRequest(tool_name, tool_input, d.reason, self.role)
                answer = bool(await asyncio.wait_for(self.confirm(req), self.config["confirm_timeout_seconds"]))
                why = "the owner said no"
            except asyncio.TimeoutError:
                why = "no answer in time"
            except Exception:
                log.exception("confirm hook failed")
                why = "the confirmation could not be asked"
        if answer and self.role != "owner":            # the unlock ran out while we were asking
            answer, why = False, "the owner unlock ran out"
        if answer:
            self._grants[self._grant_key(tool_name, tool_input)] = self.clock() + self.config["confirm_grant_seconds"]
            out = Decision("allow", "confirmed by the owner", rule="confirmed")
        else:
            out = Decision("deny", f"not confirmed: {why}", rule="not_confirmed")
        self.audit.record("confirmation", layer=layer, tool=tool_name, input=tool_input, answer=answer,
                          reason=out.reason)
        return out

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
