"""Which tools can move the body (round 4, fix round 4, rule R3).

Every tool the model can call is declared in data/tool_motion.json: the brain's own servers (body, memory,
mind) tool by tool, and the connectors (house controls, mail, timers ...) as a class, because they run
outside the robot. A tool that is not declared counts as moving. Used by the policy (a turn in which a stop
word was heard while the body was active refuses only the tools that move it) and by the application (a
movement call still pending from a turn that was held is dropped).
"""
from __future__ import annotations

from functools import lru_cache

from .paths import load_data

OWN_SERVERS = ("body", "memory", "mind")


@lru_cache(maxsize=1)
def declarations() -> dict:
    return load_data("tool_motion.json")


def split_name(tool_name: str) -> tuple[str | None, str]:
    """('body', 'go') for 'mcp__body__go'; (None, 'Bash') for a tool that belongs to no server. A bare body
    tool name ('go') is the body server's (the toolbox and the policy use both spellings)."""
    if tool_name.startswith("mcp__"):
        parts = tool_name.split("__", 2)
        if len(parts) == 3:
            return parts[1], parts[2]
        return None, tool_name
    if "." in tool_name:                                 # "body.go", the application's handler names
        server, _, name = tool_name.partition(".")
        return server, name
    if tool_name in declarations()["servers"]["body"]:
        return "body", tool_name
    return None, tool_name


def declaration(tool_name: str) -> dict | None:
    """The tool's own declaration, or None when it has none (then it counts as moving)."""
    d = declarations()
    server, name = split_name(tool_name)
    if server is None:
        return None
    if server in OWN_SERVERS:
        return d["servers"].get(server, {}).get(name)
    return d["outside_servers"]


def _matches(rule, args: dict | None) -> bool:
    if isinstance(rule, bool):
        return rule
    if rule == "always":
        return True
    if isinstance(rule, dict):
        args = args or {}
        return any(str(args.get(k, "")) in [str(v) for v in vals] for k, vals in rule.items())
    return True                                          # anything else: be careful


def moves_body(tool_name: str, args: dict | None = None) -> bool:
    """True when this call can move the body. Undeclared tools count as moving."""
    dec = declaration(tool_name)
    if dec is None:
        return True
    return _matches(dec.get("moves", True), args)


def allowed_after_stop(tool_name: str, args: dict | None = None) -> bool:
    """True for the moves still allowed in a turn where a stop word was heard while the body was active: the
    stop tool, and sitting down (the stop sits the robot anyway)."""
    dec = declaration(tool_name)
    if dec is None or "after_stop" not in dec:
        return False
    return _matches(dec["after_stop"], args)


def refused_after_stop(tool_name: str, args: dict | None = None) -> bool:
    """Rule R3: in a restricted turn a tool is refused only when it moves the body (and is not the stop or a
    sit)."""
    return moves_body(tool_name, args) and not allowed_after_stop(tool_name, args)


def motion_label(tool_name: str, args: dict | None = None) -> str:
    """A few words for the [state] line saying what was interrupted: 'go_to kitchen', 'go 100', 'delegate'.
    The tool's short name and its first argument's value (as the model wrote it)."""
    _server, name = split_name(tool_name)
    first = next((v for v in (args or {}).values() if v not in (None, "", [], {})), None)
    text = name if first is None else f"{name} {first}"
    return " ".join(str(text).split())[:40]
