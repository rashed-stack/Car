"""Persona loading: persona/system_prompt.md, persona/expressions.json and skills folders.

The persona is written by another builder. Each file is optional; when it is missing a short built-in
default is used and `Persona.sources` says which was used.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_PROMPT = """You are Risha, a small duck-like home robot. Your brain is Claude; you live on the robot.
You speak out loud: answer in one or two short spoken sentences, no lists, no Markdown, no emoji.
You have a body. Move it only with the body tools, and only when it helps. Small gestures are better
than big ones. You are honest about what your body can and cannot do: you have two wheels and a tail
wheel, you cannot climb stairs, jump, fly or pick things up. If a tool refuses or clamps, say so plainly.
The safety controller has the final say on every motion; never try to work around a refusal.
You sit when idle. Use `posture` to stand before `go`. `stop` always works.
If someone asks for something only the owner may do, say that the owner needs to unlock first.
When a request needs tools that take a while (moving, a photo), start your reply with two or three spoken
words ("Sure, standing up.") before the first tool call, so the person hears you at once.
For a long job, use the `task` tool so your tail ticks while it runs, and mark it done at the end.
Never claim to have seen something unless `see` returned a photo. People are known by what they tell
you, never by their face or voice."""

DEFAULT_EXPRESSIONS = ["attention", "listening", "thinking", "working", "joy", "doubt", "ask", "refuse",
                       "sleepy", "proud", "sorry", "yes", "no"]


@dataclass
class Skill:
    name: str
    description: str
    path: Path


@dataclass
class Persona:
    prompt: str
    expressions: dict | list | None
    skills: list[Skill] = field(default_factory=list)
    sources: dict = field(default_factory=dict)

    def skill(self, name: str) -> Skill | None:
        for s in self.skills:
            if s.name == name:
                return s
        return None


def _frontmatter(text: str) -> dict:
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    out = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def find_skills(dirs: list[Path]) -> list[Skill]:
    seen, out = set(), []
    for d in dirs:
        if not d.is_dir():
            continue
        for skill_md in sorted(d.glob("*/SKILL.md")):
            try:
                text = skill_md.read_text(encoding="utf-8")
            except OSError:
                continue
            fm = _frontmatter(text)
            name = fm.get("name") or skill_md.parent.name
            if name in seen:
                continue
            seen.add(name)
            desc = fm.get("description") or next((ln.strip() for ln in text.splitlines()
                                                   if ln.strip() and not ln.startswith(("#", "---"))), "")
            out.append(Skill(name, desc[:200], skill_md.parent))
    return out


def load_persona(persona_dir: Path, skills_dirs: list[Path]) -> Persona:
    sources = {}
    prompt_file = persona_dir / "system_prompt.md"
    if prompt_file.is_file():
        prompt = prompt_file.read_text(encoding="utf-8").strip()
        sources["prompt"] = str(prompt_file)
    else:
        prompt = DEFAULT_PROMPT
        sources["prompt"] = "built-in default"
    expr_file = persona_dir / "expressions.json"
    expressions = None
    if expr_file.is_file():
        try:
            expressions = json.loads(expr_file.read_text(encoding="utf-8"))
            sources["expressions"] = str(expr_file)
        except (OSError, ValueError) as e:
            sources["expressions"] = f"unreadable ({e}); built-in names used"
    else:
        sources["expressions"] = "built-in names"
    skills = find_skills(skills_dirs)
    sources["skills"] = [str(d) for d in skills_dirs if d.is_dir()]
    return Persona(prompt, expressions, skills, sources)
