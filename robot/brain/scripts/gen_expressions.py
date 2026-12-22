"""Generate risha_brain/data/expressions.json from persona/expressions.json (revision C, Q19/Q23).

persona/expressions.json is the one authored copy of the expressions (spec
safety_limits.neck_head_keepout.single_source). The brain plays a generated copy in its own keyframe format;
every brain-side choice of the mapping is in risha_brain/data/expression_map.json.

Run from brain/:
    python3 scripts/gen_expressions.py            # write the file
    python3 scripts/gen_expressions.py --check    # exit 1 if the file is not what the generator makes
Options: --persona PATH (default ../persona/expressions.json), --limits PATH (default ../protocol/limits.json).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

BRAIN = Path(__file__).resolve().parent.parent
ROBOT = BRAIN.parent
OUT = BRAIN / "risha_brain" / "data" / "expressions.json"
MAP = BRAIN / "risha_brain" / "data" / "expression_map.json"
TOOL_DEFAULTS = BRAIN / "risha_brain" / "data" / "tool_defaults.json"


class GenError(Exception):
    pass


def _num(x: float):
    x = round(float(x), 3)
    return int(x) if x == int(x) else x


def convert_state(name: str, state: dict, emap: dict, rest: dict, max_ms: int) -> dict:
    fr = emap["frames"]
    modes = dict(fr["joint_mode"], **fr["state_joint_mode"].get(name, {}))
    until_hold = name in fr["play_until_first_hold"]
    current = {j: rest[j] for j in modes}          # every persona state starts from rest
    frames, t_prev = [], 0
    for i, f in enumerate(state.get("frames", [])):
        t = int(f["t_ms"])
        if t <= t_prev and i:
            raise GenError(f"{name}: frame {i} t_ms {t} is not after {t_prev}")
        joints = f.get("joints") or {}
        unknown = set(joints) - set(modes)
        if unknown:
            raise GenError(f"{name}: frame {i} names joints the gesture engine does not play: {sorted(unknown)}")
        changed = {j: v for j, v in joints.items() if v != current[j]}
        ms = t - t_prev
        t_prev = t
        if not changed:
            if until_hold:
                break
            frames.append({"ms": ms})
            continue
        out = {"ms": ms}
        for j in sorted(changed, key=list(modes).index):
            mode = modes[j]
            value = changed[j] - rest[j] if mode == "rel" else changed[j]
            if mode == "abs" and rest[j] != 0:
                raise GenError(f"{name}: joint {j} is 'abs' but its rest angle is {rest[j]} deg, not 0")
            out.setdefault(mode, {})[j] = _num(value)
            current[j] = changed[j]
        frames.append(out)
    while frames and set(frames[-1]) == {"ms"}:     # holds at the end are dropped
        frames.pop()
    out_state = {"frames": frames}
    # round 6 (G4): start_from_rest joints play their offsets from the rest pose; end_at_start moves the played
    # joints back to where the gesture began. Both only for joints played as offsets ('rel').
    sfr = fr.get("start_from_rest", {}).get(name)
    if sfr is not None:
        bad = [j for j in sfr if modes.get(j) != "rel"]
        if bad:
            raise GenError(f"{name}: start_from_rest names joints not played as offsets ('rel'): {bad}")
        out_state["start_from_rest"] = list(sfr)
    back_ms = fr.get("end_at_start", {}).get(name)
    if back_ms is not None:
        if not isinstance(back_ms, int) or isinstance(back_ms, bool) or back_ms <= 0:
            raise GenError(f"{name}: end_at_start must be a whole number of ms above 0")
        if not any("rel" in f for f in frames):
            raise GenError(f"{name}: end_at_start but no joint is played as an offset ('rel')")
        out_state["end_at_start_ms"] = back_ms
    # round 7 (decision 18): the same move back, played only on the express tool's path (not by the reflex)
    tool_ms = fr.get("end_at_start_express_tool", {}).get(name)
    if tool_ms is not None:
        if not isinstance(tool_ms, int) or isinstance(tool_ms, bool) or tool_ms <= 0:
            raise GenError(f"{name}: end_at_start_express_tool must be a whole number of ms above 0")
        if back_ms is not None:
            raise GenError(f"{name}: listed under both end_at_start and end_at_start_express_tool")
        if not any("rel" in f for f in frames):
            raise GenError(f"{name}: end_at_start_express_tool but no joint is played as an offset ('rel')")
        out_state["end_at_start_tool_ms"] = tool_ms
    total = sum(f["ms"] for f in frames) + max(int(back_ms or 0), int(tool_ms or 0))
    if total > max_ms:
        raise GenError(f"{name}: {total} ms, over the express tool's {max_ms} ms")
    return out_state


def convert_light(state: dict):
    light = state.get("light")
    if not light or light.get("pattern") in (None, "off", "unchanged"):
        return None
    dur = 0 if state.get("loop") else int(state.get("duration_ms") or 0)
    return [light["pattern"].upper(), light["colour"].upper(), int(light["brightness_pct"]), dur]


def convert_sound(state: dict, emap: dict):
    s = state.get("sound")
    if not s:
        return None
    s = s.split(",")[0].strip()
    if s.startswith("voice"):
        return None
    if s not in emap["sounds"]:
        raise GenError(f"sound cue {s!r} has no speaker id in expression_map.json 'sounds'")
    return emap["sounds"][s]


def generate(persona_path: Path, limits_path: Path) -> str:
    raw = persona_path.read_bytes()
    persona = json.loads(raw)
    emap = json.loads(MAP.read_text(encoding="utf-8"))
    limits = json.loads(limits_path.read_text(encoding="utf-8"))
    max_ms = int(json.loads(TOOL_DEFAULTS.read_text(encoding="utf-8"))["express_tool"]["max_seconds"] * 1000)
    order = limits["joint_order"]
    rest = {j: limits["poses"]["neck_rest_cdeg"][order.index(j)] / 100.0 for j in emap["frames"]["joint_mode"]}
    states = {s["id"]: s for s in persona["states"]}
    exprs = {}
    for name, ref in persona["express_tool_map"].items():
        state = persona["gestures"][ref.split(":", 1)[1]] if ref.startswith("gesture:") else states[ref]
        if name not in emap["eyes"]:
            raise GenError(f"express name {name!r} has no eye state in expression_map.json 'eyes'")
        e = {"eyes": emap["eyes"][name], "light": convert_light(state), "sound": convert_sound(state, emap)}
        e.update(convert_state(name, state, emap, rest, max_ms))
        e["persona_state"] = ref
        exprs[name] = e
    doc = dict(emap["carry"])
    doc["generated_from"] = {"persona": "persona/expressions.json", "sha256": hashlib.sha256(raw).hexdigest(),
                             "map": "brain/risha_brain/data/expression_map.json",
                             "generator": "brain/scripts/gen_expressions.py"}
    doc["language_rules"] = persona.get("language_rules", [])
    doc["expressions"] = exprs
    return json.dumps(doc, indent=2, ensure_ascii=False) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--persona", type=Path, default=ROBOT / "persona" / "expressions.json")
    ap.add_argument("--limits", type=Path, default=ROBOT / "protocol" / "limits.json")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args(argv)
    try:
        text = generate(a.persona, a.limits)
    except GenError as e:
        print(f"gen_expressions: {e}", file=sys.stderr)
        return 2
    if a.check:
        same = a.out.is_file() and a.out.read_text(encoding="utf-8") == text
        print(f"gen_expressions --check: {a.out.name} {'matches' if same else 'DIFFERS FROM'} the generated copy")
        return 0 if same else 1
    a.out.write_text(text, encoding="utf-8")
    n = len(json.loads(text)["expressions"])
    print(f"gen_expressions: wrote {a.out} ({n} expressions, {len(text.encode())} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
