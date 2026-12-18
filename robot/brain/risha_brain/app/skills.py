"""Skills the robot may use, and how a new one gets in (spec brain.skills; review B18/S14).

Skill folders live in ~/.claude/skills (spec: both modes read it). Owner mode can write files there, so
product mode lists a skill from that folder only when the owner approved exactly its files: the
approved list is <state_dir>/skills_approved.json, owned by the product user, holding the sha256 of
SKILL.md and of every file under moves/ and sounds/. A changed file means the skill is no longer
listed until it is approved again. persona/skills ships with the package and is trusted.

Two ways in:
  * the `install_skill` tool (mind server): Claude writes a skill, its clips are dry-run (schema,
    speed caps, neck and head envelope) and the policy asks the owner before anything is written;
    the files are written and approved together;
  * the owner approves a skill written in owner mode:
        python3 -m risha_brain.app.skills list
        python3 -m risha_brain.app.skills approve NAME
        python3 -m risha_brain.app.skills revoke NAME
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from .persona import _frontmatter, skill_hashes

NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,39}$")
APPROVED_FILE = "skills_approved.json"


def _write_json(path: Path, doc: dict):
    from ..policy import _atomic_write
    _atomic_write(path, json.dumps(doc, indent=1, ensure_ascii=False) + "\n")


def approved_path(state_dir) -> Path:
    return Path(state_dir).expanduser() / APPROVED_FILE


def load(state_dir) -> dict:
    p = approved_path(state_dir)
    if not p.is_file():
        return {"skills": {}}
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
        doc.setdefault("skills", {})
        return doc
    except (OSError, ValueError):
        return {"skills": {}}


def approve(state_dir, folder: Path, by: str = "owner") -> dict:
    folder = Path(folder)
    text = (folder / "SKILL.md").read_text(encoding="utf-8")
    name = _frontmatter(text).get("name") or folder.name
    doc = load(state_dir)
    doc["skills"][name] = {"folder": folder.name, "files": skill_hashes(folder), "by": by}
    _write_json(approved_path(state_dir), doc)
    return doc["skills"][name]


def revoke(state_dir, name: str) -> bool:
    doc = load(state_dir)
    if doc["skills"].pop(name, None) is None:
        return False
    _write_json(approved_path(state_dir), doc)
    return True


INSTALL_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string", "description": "lower-case letters, digits and '-', 2 to 40 characters"},
        "description": {"type": "string", "description": "one sentence, up to 200 characters"},
        "instructions": {"type": "string", "description": "the SKILL.md body: plain steps, up to 6000 characters"},
        "clips": {"type": "object", "description": "optional moves: {clip_name: {version: 1, frames: [...]}}"},
    },
    "required": ["name", "description", "instructions"],
}


def install(skills_dir, state_dir, gestures, args: dict) -> tuple[str, bool]:
    """Check, dry-run and write a new skill; approve it. Returns (text, is_error). The policy has
    already asked the owner (mind.install_skill is 'confirm' in the connector table)."""
    name = str(args.get("name", "")).strip()
    desc = " ".join(str(args.get("description", "")).split())
    body = str(args.get("instructions", "")).strip()
    clips = args.get("clips") or {}
    if not NAME_RE.match(name):
        return "Refused: a skill name is 2 to 40 lower-case letters, digits or '-'.", True
    if not desc or len(desc) > 200 or "\n" in desc or "---" in desc:
        return "Refused: the description is one sentence of at most 200 characters.", True
    if not body or len(body) > 6000:
        return "Refused: the instructions are 1 to 6000 characters.", True
    if not isinstance(clips, dict) or len(clips) > 8:
        return "Refused: at most 8 clips, given as {name: clip}.", True
    for cname, doc in clips.items():
        if not NAME_RE.match(str(cname)):
            return f"Refused: clip name {cname!r} is not allowed.", True
        try:
            gestures.check_clip(doc, str(cname))          # schema, speed caps, envelope (dry run)
        except Exception as e:  # noqa: BLE001 - ClipError and anything odd in the document
            return f"Refused: clip {cname} fails the dry run: {e}.", True
    root = Path(skills_dir).expanduser()
    folder = root / name
    if folder.exists() and (folder / "SKILL.md").exists():
        return f"Refused: a skill called {name} already exists.", True
    from ..policy import _atomic_write
    if folder.exists():
        # CHECK-MIND M406: a folder without SKILL.md is no skill (it is not listed): an install a power cut stopped.
        # The name is free; the clips and temp files that install left are removed so none of them comes back.
        for old in (folder / "moves").glob("*") if (folder / "moves").is_dir() else ():
            if old.is_file() and (old.suffix == ".json" or ".tmp" in old.name):
                old.unlink()
        for old in folder.glob(".SKILL.md.tmp*"):
            old.unlink()
    (folder / "moves").mkdir(parents=True, exist_ok=True)
    # CHECK-MIND round 4 (same fault class as M301): each file is written whole and renamed into place, the clips
    # first and SKILL.md last, so a power cut leaves no half-written skill (a folder without SKILL.md is no skill)
    for cname, doc in clips.items():
        _atomic_write(folder / "moves" / f"{cname}.json", json.dumps(doc), mode=0o644)
    _atomic_write(folder / "SKILL.md", f"---\nname: {name}\ndescription: {json.dumps(desc, ensure_ascii=False)}\n"
                                       f"---\n\n{body}\n", mode=0o644)
    approve(state_dir, folder, by="install_skill (owner confirmed)")
    return f"Installed skill {name} with {len(clips)} clip{'s' if len(clips) != 1 else ''}; it is listed from the next session.", False


def main(argv=None):
    from .config import load_config
    p = argparse.ArgumentParser(prog="python3 -m risha_brain.app.skills", description="Approve skills for product mode.")
    p.add_argument("cmd", choices=["list", "approve", "revoke"])
    p.add_argument("name", nargs="?")
    a = p.parse_args(argv)
    cfg = load_config()
    doc = load(cfg.state_dir)
    folders = {}
    for d in cfg.skills_dirs:
        for md in sorted(Path(d).glob("*/SKILL.md")):
            n = _frontmatter(md.read_text(encoding="utf-8")).get("name") or md.parent.name
            folders.setdefault(n, md.parent)
    if a.cmd == "list":
        trusted = [t.resolve() for t in cfg.trusted_skills_dirs]
        for n, f in folders.items():
            ok = f.parent.resolve() in trusted or (doc["skills"].get(n, {}).get("files") == skill_hashes(f))
            print(f"{n:24s} {'listed' if ok else 'NOT APPROVED'}  {f}")
        return 0
    if not a.name:
        p.error("give a skill name")
    if a.cmd == "approve":
        if a.name not in folders:
            print(f"no skill called {a.name}", file=sys.stderr)
            return 1
        approve(cfg.state_dir, folders[a.name])
        print(f"approved {a.name}")
        return 0
    print("revoked" if revoke(cfg.state_dir, a.name) else "was not approved")
    return 0


if __name__ == "__main__":
    sys.exit(main())
