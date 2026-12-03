"""Body tool definitions generated from design/spec.json `body_tools`.

Each spec entry has a name, a description, argument descriptions written for people
("-150..150", "sit | stand | tall | tuck", "up to 600 characters") and a limits sentence. This
module turns them into JSON Schemas and into the rules the tool layer validates with.

Numeric ranges and text lengths are written into each property's description and enforced by the
tool layer (numbers are clamped, with a note in the result; over-long text is refused). They are not
JSON Schema keywords, for two reasons: the Agent SDK checks arguments against the schema before the
tool runs and would refuse instead of clamping, and strict tool schemas do not accept them.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from ..link.codec import ENUMS
from ..paths import load_data, load_spec

_RANGE = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*\.\.\s*(-?\d+(?:\.\d+)?)\s*$")
_UPTO = re.compile(r"^\s*up to (\d+) characters\s*$")
_ONE_OF_PATTERNS = re.compile(r"one of \d+ named patterns")
_OR_EXTRA = re.compile(r"\(or (\w+)\)")


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str          # spec description plus the limits sentence, for the model
    input_schema: dict        # JSON Schema (object)
    rules: dict               # per argument: {"kind": "number|integer|enum|pattern|string", ...}
    defaults: dict
    required: tuple
    limits: str


def _parse_arg(tool: str, arg: str, text: str, extras: dict) -> tuple[dict, dict]:
    """(JSON Schema property, validation rule) for one argument description."""
    m = _RANGE.match(text)
    if m:
        lo, hi = float(m.group(1)), float(m.group(2))
        whole = lo.is_integer() and hi.is_integer()
        is_int = whole and not arg.endswith(("_deg", "_cm")) and (lo, hi) != (0.0, 1.0)
        if is_int:
            return ({"type": "integer", "description": f"{int(lo)} to {int(hi)}"},
                    {"kind": "integer", "min": int(lo), "max": int(hi)})
        return ({"type": "number", "description": f"{m.group(1)} to {m.group(2)}"},
                {"kind": "number", "min": lo, "max": hi})
    m = _UPTO.match(text)
    if m:
        n = int(m.group(1))
        return {"type": "string", "description": text}, {"kind": "string", "max_len": n}
    if _ONE_OF_PATTERNS.search(text):
        names = [n.lower() for n in ENUMS["light_pattern"] if n != "OFF"] + list(extras.get("extra_patterns", []))
        return ({"type": "string", "enum": names, "description": text}, {"kind": "enum", "choices": names})
    if "|" in text:
        options = [re.sub(r"\(.*?\)", "", o).strip() for o in text.split("|")]
        # "slow_pulse (or off)": a choice named inside brackets after "or" is a choice too (light pattern)
        options += [m for o in text.split("|") for m in _OR_EXTRA.findall(o)]
        plain = [o for o in options if ":" not in o]
        prefixed = [o.split(":")[0] for o in options if ":" in o]
        if prefixed:
            alt = "|".join([re.escape(o) for o in plain] + [re.escape(p) + r":\S.*" for p in prefixed])
            return ({"type": "string", "pattern": f"^(?:{alt})$", "description": text},
                    {"kind": "pattern", "choices": plain, "prefixes": prefixed})
        return ({"type": "string", "enum": plain, "description": text}, {"kind": "enum", "choices": plain})
    return {"type": "string", "description": text}, {"kind": "string", "max_len": 200}


def build_specs() -> list[ToolSpec]:
    """Defaults: design/spec.json `body_tools_defaults` (revision B) first, then this package's
    tool_defaults.json for the arguments the spec leaves without one."""
    cfg = load_data("tool_defaults.json")
    spec = load_spec()
    spec_defaults = {k: v for k, v in spec.get("body_tools_defaults", {}).items() if isinstance(v, dict)}
    out = []
    for t in spec["body_tools"]:
        defaults = {**cfg["defaults"].get(t["name"], {}), **spec_defaults.get(t["name"], {})}
        props, rules = {}, {}
        for arg, text in t["args"].items():
            extras = cfg.get(f"{t['name']}_tool", {})
            props[arg], rules[arg] = _parse_arg(t["name"], arg, text, extras)
        required = tuple(a for a in t["args"] if a not in defaults)
        schema = {"type": "object", "properties": props, "required": list(required), "additionalProperties": False}
        out.append(ToolSpec(t["name"], f"{t['description']}. {t['limits']}", schema, rules, dict(defaults),
                            required, t["limits"]))
    return out


SPECS: list[ToolSpec] = build_specs()
SPEC_BY_NAME: dict[str, ToolSpec] = {s.name: s for s in SPECS}
TOOL_NAMES: tuple[str, ...] = tuple(s.name for s in SPECS)
SERVER_NAME = "body"
MCP_TOOL_NAMES: tuple[str, ...] = tuple(f"mcp__{SERVER_NAME}__{n}" for n in TOOL_NAMES)


class ToolRefusal(Exception):
    """An argument problem, in words a model can act on."""


def validate_args(name: str, args: dict | None) -> tuple[dict, list[str]]:
    """Check and tidy arguments. Returns (clean arguments with defaults, notes about clamping).
    Raises ToolRefusal with a short plain reason."""
    spec = SPEC_BY_NAME.get(name)
    if spec is None:
        raise ToolRefusal(f"there is no body tool called {name!r}")
    if args is None:
        args = {}
    if not isinstance(args, dict):
        raise ToolRefusal("arguments must be an object")
    unknown = sorted(set(args) - set(spec.rules))
    if unknown:
        raise ToolRefusal(f"unknown argument {unknown[0]!r}; {name} takes: {', '.join(spec.rules) or 'no arguments'}")
    clean, notes = {}, []
    for arg, rule in spec.rules.items():
        if arg not in args or args[arg] is None:
            if arg in spec.required:
                raise ToolRefusal(f"{name} needs {arg!r}")
            clean[arg] = spec.defaults.get(arg)
            continue
        v, kind = args[arg], rule["kind"]
        if kind in ("number", "integer"):
            if isinstance(v, str):
                try:
                    v = float(v)
                except ValueError:
                    raise ToolRefusal(f"{arg} must be a number, not {args[arg]!r}") from None
            if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or v in (float("inf"), float("-inf")):
                raise ToolRefusal(f"{arg} must be a number")
            if kind == "integer":
                v = int(round(v))
            if v < rule["min"] or v > rule["max"]:
                lim = rule["min"] if v < rule["min"] else rule["max"]
                notes.append(f"{arg} {v:g} is outside {rule['min']:g}..{rule['max']:g}; used {lim:g}")
                v = lim
            clean[arg] = v
        elif kind == "enum":
            if not isinstance(v, str) or v.strip().lower() not in rule["choices"]:
                raise ToolRefusal(f"{arg} must be one of: {', '.join(rule['choices'])}")
            clean[arg] = v.strip().lower()
        elif kind == "pattern":
            ok = isinstance(v, str) and (v.strip().lower() in rule["choices"] or any(
                v.strip().lower().startswith(p + ":") and len(v.strip()) > len(p) + 1 for p in rule["prefixes"]))
            if not ok:
                opts = rule["choices"] + [p + ":NAME" for p in rule["prefixes"]]
                raise ToolRefusal(f"{arg} must be one of: {', '.join(opts)}")
            head, sep, tail = v.strip().partition(":")
            clean[arg] = head.lower() + (sep + tail.strip() if sep else "")
        else:
            if not isinstance(v, str):
                raise ToolRefusal(f"{arg} must be text")
            if len(v) > rule["max_len"]:
                raise ToolRefusal(f"{arg} is {len(v)} characters; the limit is {rule['max_len']}")
            clean[arg] = v
    return clean, notes
