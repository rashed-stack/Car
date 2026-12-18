#!/usr/bin/env python3
"""Check the shipped skills in persona/skills/.

For each <skill>/SKILL.md:
  - YAML front matter between '---' lines that parses, with 'name' and 'description' only as
    single-line strings (the application's loader reads front matter line by line)
  - name equals the folder name, lower case letters, digits and hyphens, at most 64 characters
  - description is 20 to 1024 characters and has no angle brackets
  - the body has the sections '## Tools used', '## Needs from the owner', '## When something is missing'
  - every body tool named in back-quotes exists in design/spec.json body_tools
For each <skill>/moves/*.json clip (the play tool's format, see robot/brain/API.md section 3):
  - keys version (1), name, description, frames only; 1 to 400 frames; t_ms increasing; at most 20 s
  - joints only N1, N2, H1, H2, H3, T1; values -1..1 (soft minimum..soft maximum)
  - joint speed between frames within the caps in protocol/limits.json, starting from the rest pose
  - the five-joint pose after every frame inside the neck and head envelope (PROTOCOL.md 8.12, the same
    test as validate_expressions.py; review I-9), and a warning naming open spec proposal Q19 for any H2
    outside the revision B collision-free head pitch range
  - every clip a SKILL.md mentions exists
  - an optional header line `guest: open` or `guest: closed` (round 4, step 6; default closed). A skill may
    say `guest: open` only if its '## Tools used' section names no owner data read through a connector
    (calendar, mail, messages, contacts, jobs, accounts), no memory write about people, and no house control
    outside the comfort class (locks, alarms, doors, garage, cameras, covers, notifications, scripts...).
Motion in the text (revision C, motion_text_errors; spec safety_limits.wheels): in the body outside '## Tools used',
the back-quoted commands are read in order: a `go` needs `posture stand` before it (wheels move only in a travel
pose; `go_to` stands by itself), never `posture tall`; a `go` with a negative distance_cm is an error (the wheels
reverse only along the path just driven, by the spine's retrace); any turn rate written as "N deg/s" above
limits.json motion.yaw_rate_dps is an error.
Shipped set (review I-8): with no argument, both persona/skills (loaded by the application) and
persona/skills_pending (written, not loaded, waiting for the founder) are checked, and the names in
persona/skills must be exactly the six that design/spec.json brain.skills says ship ("Six ship with it: ...").
A skill moves from skills_pending to skills only when the spec lists it.
Exit status 0 when there are no errors.

Usage: python3 check_skills.py [skills_dir]      (one folder only; the shipped-set check is skipped)
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROBOT = HERE.parent
SPEC = Path(os.environ.get("RISHA_SPEC", ROBOT / "design" / "spec.json"))
PROTO = Path(os.environ.get("RISHA_PROTOCOL_DIR", ROBOT / "protocol"))
CORE = ["N1", "N2", "H1", "H2", "H3", "T1"]
SECTIONS = ["## Tools used", "## Needs from the owner", "## When something is missing"]
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
CLIP_MAX_MS = 20000
# round 4, step 6: words in a skill's '## Tools used' section that keep it closed to guests
GUEST_CLOSED_WORDS = re.compile(
    r"\b(calendar|mail|e-?mail|inbox|message|messages|chat|contacts?|jobs?|ci|accounts?|people\.md|remember|"
    r"memory|recall|forget|locks?|unlock|alarms?|doors?|garage|cameras?|covers?|siren|notify|notifications?|"
    r"automations?|scripts?|call_service|security)\b", re.I)


def guest_open_errors(name: str, fm: dict, body: str) -> list[str]:
    """Errors for the `guest` header line of one skill (round 4, step 6)."""
    if "guest" not in fm:
        return []
    val = fm.get("guest")
    if val not in ("open", "closed"):
        return [f"{name}: guest must be 'open' or 'closed', not {val!r}"]
    if val == "closed":
        return []
    tools_sec = body.split("## Tools used", 1)[-1].split("\n## ", 1)[0]
    hits = sorted({m.group(0).lower() for m in GUEST_CLOSED_WORDS.finditer(tools_sec)})
    if hits:
        return [f"{name}: says guest: open but its tools reach owner data, memory about people or a house control "
                f"a guest may not use ({', '.join(hits)})"]
    return []


def motion_text_errors(name: str, body: str, spec: dict, limits: dict) -> list[str]:
    """Revision C wheel rules for the commands a skill (or CHARACTER.md, owner_mode.md) writes out."""
    wheels = (spec.get("safety_limits") or {}).get("wheels") or {}
    travel = set((wheels.get("travel_poses") or {}).get("poses") or ["stand", "tall"])
    retrace_only = (wheels.get("reverse_rule") or {}).get("mode") == "retrace"
    yaw_cap = limits["motion"]["yaw_rate_dps"]
    errs = []
    for sec in re.split(r"\n(?=## )", body):
        if sec.startswith("## Tools used"):
            continue                                  # a list of tools, not an order of moves
        pose = None
        for m in re.finditer(r"`(posture|go|go_to)\b([^`]*)`", sec):
            tool, rest = m.group(1), m.group(2)
            if tool == "posture":
                pm = re.search(r"(?:pose:)?\s*(sit|stand|tall|tuck)\b", rest)
                pose = pm.group(1) if pm else pose
            elif tool == "go_to":
                pose = "stand"
            else:
                if pose not in travel:
                    errs.append(f"{name}: `go{rest}` while the pose is {pose or 'not set'}; wheels move only in "
                                f"{sorted(travel)} (spec wheels.travel_poses): write `posture stand` first")
                dm = re.search(r"distance_cm:\s*(-?\d+)", rest)
                if retrace_only and dm and int(dm.group(1)) < 0:
                    errs.append(f"{name}: `go{rest}` backs away; the wheels reverse only along the path just "
                                f"driven (spec wheels.reverse_rule), so a skill never asks for it")
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*deg/s", body):
        if float(m.group(1)) > yaw_cap:
            errs.append(f"{name}: turns at {m.group(1)} deg/s, above the cap {yaw_cap} deg/s (limits.json)")
    return errs


def check_clip(path: Path, joints: dict, rest: dict, errors: list, warnings: list | None = None, env: dict | None = None):
    label = f"{path.parent.parent.name}/moves/{path.name}"
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        errors.append(f"{label}: not valid JSON ({e})")
        return 0
    if doc.get("version") != 1 or not isinstance(doc.get("frames"), list):
        errors.append(f"{label}: needs version 1 and a frames list")
        return 0
    extra = set(doc) - {"version", "name", "frames", "description"}
    if extra:
        errors.append(f"{label}: unknown keys {sorted(extra)} (the play tool refuses them)")
    frames = doc["frames"]
    if not 1 <= len(frames) <= 400:
        errors.append(f"{label}: needs 1 to 400 frames")
    pos = dict(rest)
    last_t = -1
    for i, f in enumerate(frames):
        t = f.get("t_ms")
        if not isinstance(t, (int, float)) or isinstance(t, bool) or t < 0 or t <= last_t:
            errors.append(f"{label}: frame {i} t_ms must increase")
            continue
        if t > CLIP_MAX_MS:
            errors.append(f"{label}: frame {i} at {t} ms is past {CLIP_MAX_MS} ms")
        dt = (t - max(last_t, 0)) / 1000.0
        for j, v in (f.get("joints") or {}).items():
            if j not in CORE:
                errors.append(f"{label}: frame {i} joint {j} is not allowed (clips never move hips or wheels)")
                continue
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not -1 <= v <= 1:
                errors.append(f"{label}: frame {i} {j}={v} outside -1..1")
                continue
            lo, hi = joints[j]["min_cdeg"] / 100.0, joints[j]["max_cdeg"] / 100.0
            deg = lo + (v + 1) / 2 * (hi - lo)
            if i > 0 and dt > 0:
                speed = abs(deg - pos[j]) / dt
                if speed > joints[j]["speed_cap_dps"]:
                    errors.append(f"{label}: frame {i} {j} needs {speed:.0f} deg/s, cap {joints[j]['speed_cap_dps']}")
            pos[j] = deg
            if j == "H2" and env and env.get("h2_safe") and not env["h2_safe"][0] <= deg <= env["h2_safe"][1] \
                    and warnings is not None:
                warnings.append(f"{label}: frame {i} H2={deg:.1f} deg is outside the revision B collision-free head pitch "
                                f"range; the brain clamps it until revision C (open spec proposal Q19)")
        if env:
            env["check"](label, f"frame {i}", pos, env["safety"], env["codec"], errors)
        last_t = t
    return len(frames)


def spec_shipped_skills(spec: dict) -> list[str]:
    """Folder names of the skills design/spec.json brain.skills says ship ("Six ship with it: a, b (note), c.")."""
    text = " ".join(x for x in spec.get("brain", {}).get("skills", []) if isinstance(x, str))
    m = re.search(r"ship with it:\s*([^.;]*)", text, re.I)
    if not m:
        return []
    names = [re.sub(r"\(.*?\)", "", n).strip().lower() for n in re.split(r",|\band\b", m.group(1))]
    return sorted(re.sub(r"\s+", "-", n) for n in names if n)


def shipped_set_errors(skills_dir: Path, spec: dict) -> list[str]:
    want = spec_shipped_skills(spec)
    have = sorted(d.name for d in skills_dir.iterdir() if d.is_dir() and not d.name.startswith((".", "_")))
    if not want:
        return ["design/spec.json brain.skills names no shipped skills ('ship with it: ...' not found)"]
    errs = []
    for n in sorted(set(have) - set(want)):
        errs.append(f"{n}: in {skills_dir.name}/ (loaded by the application) but not one of the spec's shipped skills "
                    f"{want}; keep it in skills_pending/ until the spec lists it")
    for n in sorted(set(want) - set(have)):
        errs.append(f"{n}: the spec ships it but {skills_dir.name}/ has no folder for it")
    return errs


def main(skills_dir: Path, *, shipped_check: bool = False) -> int:
    spec = json.loads(SPEC.read_text())
    tools = {t["name"] for t in spec["body_tools"]}
    lim = json.loads((PROTO / "limits.json").read_text())
    joints = {j["id"]: j for j in lim["joints"]}
    rest = dict(zip(lim["joint_order"], [c / 100.0 for c in lim["poses"]["neck_rest_cdeg"]]))
    import validate_expressions as ve
    env = {"safety": lim["safety"], "codec": ve._codec(), "h2_safe": ve.head_pitch_rev_b(), "check": ve.envelope_errors}
    errors, warnings, rows = [], [], []
    dirs = sorted(d for d in skills_dir.iterdir() if d.is_dir() and not d.name.startswith((".", "_")))
    for d in dirs:
        md = d / "SKILL.md"
        if not md.is_file():
            errors.append(f"{d.name}: no SKILL.md")
            continue
        text = md.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        if not m:
            errors.append(f"{d.name}: no front matter")
            continue
        try:
            fm = yaml.safe_load(m.group(1))
        except yaml.YAMLError as e:
            errors.append(f"{d.name}: front matter is not valid YAML ({e})")
            continue
        if not isinstance(fm, dict):
            errors.append(f"{d.name}: front matter is not a mapping")
            continue
        for line in m.group(1).splitlines():
            if line.startswith((" ", "\t")) or line.rstrip().endswith((">", "|")):
                errors.append(f"{d.name}: front matter must be single-line 'key: value' pairs")
                break
        name, desc = fm.get("name"), fm.get("description")
        if not isinstance(name, str) or not NAME_RE.match(name) or len(name) > 64:
            errors.append(f"{d.name}: bad name {name!r}")
        elif name != d.name:
            errors.append(f"{d.name}: name {name!r} differs from the folder name")
        if not isinstance(desc, str) or not 20 <= len(desc) <= 1024:
            errors.append(f"{d.name}: description must be a string of 20 to 1024 characters")
        elif "<" in desc or ">" in desc:
            errors.append(f"{d.name}: description contains angle brackets")
        body = text[m.end():]
        errors += guest_open_errors(d.name, fm, body)
        errors += motion_text_errors(d.name, body, spec, lim)
        for sec in SECTIONS:
            if sec not in body:
                errors.append(f"{d.name}: missing section {sec!r}")
        used = set()
        tools_sec = body.split("## Tools used", 1)[-1].split("\n## ", 1)[0]
        for tok in re.findall(r"`([a-z_]+)(?:[ `])", tools_sec):
            used.add(tok)
            if tok not in tools:
                errors.append(f"{d.name}: Tools used names `{tok}`, which is not a body tool")
        nframes = 0
        for clip in sorted((d / "moves").glob("*.json")) if (d / "moves").is_dir() else []:
            nframes += check_clip(clip, joints, rest, errors, warnings, env)
        for ref in re.findall(r"([a-z0-9-]+/moves/[a-z0-9_-]+\.json)", body):
            if not (skills_dir / ref).is_file():
                errors.append(f"{d.name}: mentions clip {ref}, which does not exist")
        rows.append((d.name, len(desc or ""), sorted(used), nframes))
    if shipped_check:
        errors += shipped_set_errors(skills_dir, spec)
    print(f"skills: {len(rows)} in {skills_dir.name}/" + (f" (spec ships: {', '.join(spec_shipped_skills(spec))})"
                                                        if shipped_check else ""))
    for r in rows:
        print(f"  {r[0]:<18} description {r[1]:>3} chars; tools: {', '.join(r[2])}; clip frames: {r[3]}")
    for w in warnings:
        print("WARNING:", w)
    for e in errors:
        print("ERROR:", e)
    print("RESULT:", "PASS" if not errors else f"FAIL ({len(errors)} errors)")
    return 0 if not errors else 1


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit(main(Path(sys.argv[1])))
    rc = main(HERE / "skills", shipped_check=True)
    if (HERE / "skills_pending").is_dir():
        rc |= main(HERE / "skills_pending")
    sys.exit(rc)
