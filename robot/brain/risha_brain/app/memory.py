"""Plain Markdown memory (spec brain.memory).

Layout under the memory directory: people.md, places.md, preferences.md, journal/YYYY-MM-DD.md and
CLAUDE.md (the persona copy the owner can read). People are known by what they say, never by
biometrics. The model reaches the book through three tools on an in-process server named "memory"
(so the policy's mcp__memory__* rules apply): remember, recall, forget.
"""
from __future__ import annotations

import datetime as _dt
import re
from pathlib import Path

FILES = ("people", "places", "preferences", "journal")


class MemoryBook:
    def __init__(self, root: Path, files=("people.md", "places.md", "preferences.md"), clock=None):
        self.root = Path(root)
        self.files = list(files)
        self.clock = clock or _dt.datetime.now
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "journal").mkdir(exist_ok=True)
        for name in self.files:
            p = self.root / name
            if not p.exists():
                p.write_text(f"# {name[:-3].capitalize()}\n\n", encoding="utf-8")

    def _path(self, kind: str) -> Path:
        if kind == "journal":
            return self.root / "journal" / f"{self.clock():%Y-%m-%d}.md"
        name = f"{kind}.md"
        if name not in self.files:
            raise ValueError(f"kind must be one of {', '.join(FILES)}")
        return self.root / name

    def remember(self, kind: str, note: str) -> str:
        note = " ".join(str(note).split())[:400]
        if not note:
            return "Nothing to remember."
        p = self._path(kind)
        if not p.exists():
            p.write_text(f"# Journal {self.clock():%Y-%m-%d}\n\n", encoding="utf-8")
        with open(p, "a", encoding="utf-8") as f:
            f.write(f"- {note} ({self.clock():%Y-%m-%d %H:%M})\n")
        return f"Noted in {p.relative_to(self.root)}."

    def _all_files(self):
        yield from (self.root / n for n in self.files)
        yield from sorted((self.root / "journal").glob("*.md"))

    def recall(self, query: str, limit: int = 8) -> list[str]:
        words = [w for w in re.findall(r"\w+", query.lower()) if len(w) > 2]
        hits = []
        for p in self._all_files():
            if not p.exists():
                continue
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.startswith("- ") and (not words or any(w in line.lower() for w in words)):
                    hits.append(f"{p.relative_to(self.root)}: {line[2:]}")
        return hits[-limit:]

    def forget(self, text: str) -> int:
        """Remove every note line containing the text (case-insensitive). Returns how many."""
        needle = text.lower().strip()
        if len(needle) < 3:
            return 0
        removed = 0
        for p in self._all_files():
            if not p.exists():
                continue
            lines = p.read_text(encoding="utf-8").splitlines(keepends=True)
            keep = [ln for ln in lines if not (ln.startswith("- ") and needle in ln.lower())]
            if len(keep) != len(lines):
                removed += len(lines) - len(keep)
                p.write_text("".join(keep), encoding="utf-8")
        return removed

    def excerpt(self, max_chars: int = 1200) -> str:
        """The newest notes of each file, for the system prompt."""
        parts = []
        for name in self.files:
            p = self.root / name
            notes = [ln[2:] for ln in p.read_text(encoding="utf-8").splitlines() if ln.startswith("- ")] if p.exists() else []
            if notes:
                parts.append(f"{name[:-3]}: " + "; ".join(notes[-6:]))
        text = "\n".join(parts)
        return text[-max_chars:] if len(text) > max_chars else text

    def write_persona_copy(self, prompt: str):
        (self.root / "CLAUDE.md").write_text(prompt + "\n", encoding="utf-8")


MEMORY_TOOLS = {
    "remember": ("Write a short note into the memory book. kind is people, places, preferences or journal.",
                 {"type": "object", "properties": {
                     "kind": {"type": "string", "enum": list(FILES)},
                     "note": {"type": "string", "description": "One plain sentence, up to 400 characters"}},
                  "required": ["kind", "note"]}),
    "recall": ("Search the memory book by keywords. Returns matching notes.",
               {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}),
    "forget": ("Delete every note that contains this text (when someone says 'forget that').",
               {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}),
}


def memory_call(book: MemoryBook, name: str, args: dict) -> tuple[str, bool]:
    try:
        if name == "remember":
            return book.remember(args.get("kind", "journal"), args.get("note", "")), False
        if name == "recall":
            hits = book.recall(args.get("query", ""))
            return ("\n".join(hits) if hits else "Nothing found."), False
        if name == "forget":
            n = book.forget(args.get("text", ""))
            return f"Forgot {n} note{'s' if n != 1 else ''}.", False
    except (ValueError, OSError) as e:
        return f"Memory error: {e}", True
    return f"Unknown memory tool {name}", True
