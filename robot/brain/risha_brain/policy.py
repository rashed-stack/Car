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
    is given, appended to that file."""

    def __init__(self, path: str | Path | None = None, clock=time.time):
        self.path = Path(path) if path else None
        self.entries: deque = deque(maxlen=5000)
        self._clock = clock

    def record(self, kind: str, **fields) -> dict:
        entry = {"ts": _dt.datetime.fromtimestamp(self._clock(), _dt.timezone.utc).isoformat(timespec="milliseconds"),
                 "kind": kind}
        entry.update({k: self._trim(v) for k, v in fields.items() if v is not None})
        self.entries.append(entry)
        if self.path:
            try:
                with self.path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")
            except OSError:
                log.exception("audit log write failed")
        return entry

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


class SpendMeter:
    """Model spend for the current calendar month against a cap, with one warning at warn_fraction."""

    def __init__(self, cap_usd: float, warn_fraction: float = 0.8, clock=time.time,
                 path: str | Path | None = None, on_warning=None, on_cap=None):
        self.cap_usd, self.warn_fraction = float(cap_usd), float(warn_fraction)
        self._clock = clock
        self.path = Path(path) if path else None
        self.on_warning, self.on_cap = on_warning, on_cap
        self.month = self._month()
        self.total_usd = 0.0
        self.warned = self.capped_notified = False
        if self.path and self.path.exists():
            saved = json.loads(self.path.read_text(encoding="utf-8"))
            if saved.get("month") == self.month:
                self.total_usd, self.warned = saved["total_usd"], saved.get("warned", False)
                self.capped_notified = saved.get("capped_notified", False)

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
        if self.path:
            self.path.write_text(json.dumps({"month": self.month, "total_usd": round(self.total_usd, 6),
                                             "warned": self.warned, "capped_notified": self.capped_notified}),
                                 encoding="utf-8")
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
                 developer_switch: bool = False, body=None):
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
        self.spend = spend or SpendMeter(base["spend"]["monthly_cap_usd"], base["spend"]["warn_fraction"], clock)
        self.mode = mode                             # "product" | "owner"
        self.developer_switch = developer_switch
        self._unlock_until = 0.0
        self._unlock_source = None
        self.remote_active = False
        self.remote_owner = None
        self.remote_disclosed = False
        self.remote_camera_enabled = False
        self._grants: dict[str, float] = {}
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
        role = self.role
        if role == "guest" and name not in cfg["guest"]:
            return Decision("deny", "that needs the owner to unlock first", rule="guest_tool")
        owner_ops = cfg["owner_only_ops"].get(name)
        if role == "guest" and owner_ops and args.get("op") in owner_ops:
            return Decision("deny", "only the owner can change the named places; unlock first", rule="owner_only_op")
        if name == "see":
            ok, why = self.camera_available()
            if not ok:
                return Decision("deny", why, rule="camera_unavailable")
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

    def _decide_outside(self, tool_name: str, tool_input: dict) -> Decision:
        cfg = self.config["outside_tools"]
        short = tool_name.split("__")[-1].lower()
        words = set(short.replace("-", "_").split("_"))
        if words & set(cfg["money_words"]) or any(p in short for p in cfg.get("money_phrases", ())):
            return Decision("deny", MONEY_REFUSAL, rule="never_moves_money")
        if tool_name in cfg["developer_only"]:
            if not (self.developer_switch and self.role == "owner"):
                return Decision("deny", "shell and file tools are off unless the owner turns on the developer switch",
                                rule="developer_switch")
            return Decision("allow", rule="developer_switch")
        if self.remote_active and not self.remote_disclosed:
            return Decision("deny", "the remote session has not been announced yet", rule="remote_undisclosed")
        if not self.spend.may_spend():
            return Decision("deny", "the monthly spend cap is reached", rule="spend_cap")
        role = self.role
        guest_ok = any(fnmatch.fnmatchcase(tool_name, p) for p in cfg["guest_patterns"])
        if role == "guest":
            if guest_ok:
                return Decision("allow", rule="guest_ability")
            return Decision("deny", "that touches the owner's things; the owner has to unlock first "
                                    "(local page or Remote Control)", rule="owner_unlock_needed")
        if words & set(cfg["confirm_words"]):
            key = self._grant_key(tool_name, tool_input)
            if self._grants.get(key, 0.0) > self.clock():
                return Decision("allow", "confirmed by the owner", rule="confirmed")
            return Decision("ask", "this sends, deletes or shares something; the owner has to say yes",
                            rule="confirm_sensitive")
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
