"""Plain Markdown memory (spec brain.memory).

Layout under the memory directory: people.md, places.md, preferences.md, journal/YYYY-MM-DD.md and
CLAUDE.md (the persona copy the owner can read). People are known by what they say, never by
biometrics. The model reaches the book through three tools on an in-process server named "memory"
(so the policy's mcp__memory__* rules apply): remember, recall, forget.
"""
from __future__ import annotations

import datetime as _dt
import os
import re
from pathlib import Path

FILES = ("people", "places", "preferences", "journal")


_NOTE_RE = re.compile(r"^- (.*?)(?: \((\d{4}-\d{2}-\d{2} \d{2}:\d{2})\))?$")
# review S14: codes and passwords are never kept (persona memory rules); a note that looks like one is refused
_SECRET_RE = re.compile(r"\b(pin|passcode|password|passwort|code|combination|رمز|كلمة السر|كود)\b.{0,40}?\d{3,}|"
                        r"\b(password|passwort|passcode)\b|كلمة السر", re.I)


def _private_open(path: Path, mode: str):
    """Open for writing, creating the file 0600 (review B19: memory is not world-readable)."""
    flags = os.O_WRONLY | os.O_CREAT | (os.O_APPEND if "a" in mode else os.O_TRUNC)
    fd = os.open(path, flags, 0o600)
    try:
        os.fchmod(fd, 0o600)
    except OSError:
        pass
    return os.fdopen(fd, mode, encoding="utf-8")


class MemoryBook:
    def __init__(self, root: Path, files=("people.md", "places.md", "preferences.md"), clock=None):
        self.root = Path(root)
        self.files = list(files)
        self.clock = clock or _dt.datetime.now
        for d in (self.root, self.root / "journal", self.root / ".forgotten"):
            d.mkdir(parents=True, exist_ok=True)
            try:
                os.chmod(d, 0o700)
            except OSError:
                pass
        for name in self.files:
            p = self.root / name
            if not p.exists():
                with _private_open(p, "w") as f:
                    f.write(f"# {name[:-3].capitalize()}\n\n")
            else:
                try:
                    os.chmod(p, 0o600)
                except OSError:
                    pass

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
        if _SECRET_RE.search(note):
            return "I don't keep codes or passwords, so I did not write that down."
        p = self._path(kind)
        new = not p.exists()
        with _private_open(p, "a") as f:
            if new:
                f.write(f"# Journal {self.clock():%Y-%m-%d}\n\n")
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

    @staticmethod
    def note_text(line: str) -> str:
        """The words of a note line, without the '- ' and the timestamp the book adds."""
        m = _NOTE_RE.match(line.rstrip("\n"))
        return m.group(1) if m else line[2:].rstrip("\n")

    def matches(self, text: str) -> list[tuple[Path, str]]:
        """Notes whose own words contain the text as whole words (case-insensitive). The timestamp is
        not searched: forget('202') no longer matches every note (review B08)."""
        needle = " ".join(str(text).lower().split())
        if len(needle) < 3:
            return []
        pat = re.compile(r"(?<!\w)" + re.escape(needle) + r"(?!\w)")
        out = []
        for p in self._all_files():
            if not p.exists():
                continue
            for ln in p.read_text(encoding="utf-8").splitlines():
                if ln.startswith("- ") and pat.search(self.note_text(ln).lower()):
                    out.append((p, ln))
        return out

    def forget(self, text: str, *, all_matches: bool = False) -> int:
        """Remove the note that contains the text (whole words, timestamps not searched). When more than
        one note matches, nothing is removed unless all_matches is set (the tool lists them first).
        Removed lines are kept in .forgotten/ for `forget_undo_days` (restore by hand), then tidy()
        deletes them. Returns how many were removed."""
        found = self.matches(text)
        if not found or (len(found) > 1 and not all_matches):
            return 0
        by_file: dict = {}
        for p, ln in found:
            by_file.setdefault(p, set()).add(ln)
        undo = self.root / ".forgotten" / f"{self.clock():%Y-%m-%d}.md"
        with _private_open(undo, "a") as u:
            for p, lines in by_file.items():
                for ln in lines:
                    u.write(f"{p.relative_to(self.root)}\t{ln}\n")
        removed = 0
        for p, lines in by_file.items():
            old = p.read_text(encoding="utf-8").splitlines(keepends=True)
            keep = [ln for ln in old if ln.rstrip("\n") not in lines]
            removed += len(old) - len(keep)
            with _private_open(p, "w") as f:
                f.write("".join(keep))
        return removed

    def tidy(self, journal_days: float = 365, undo_days: float = 30) -> dict:
        """Retention (review B19): journal days older than journal_days and undo copies older than
        undo_days are deleted. Run at start and nightly."""
        today = self.clock().date() if hasattr(self.clock(), "date") else _dt.date.today()
        out = {"journal": 0, "forgotten": 0}
        for folder, days, key in ((self.root / "journal", journal_days, "journal"),
                                  (self.root / ".forgotten", undo_days, "forgotten")):
            for f in folder.glob("*.md"):
                try:
                    d = _dt.date.fromisoformat(f.stem)
                except ValueError:
                    continue
                if (today - d).days > days:
                    f.unlink()
                    out[key] += 1
        return out

    def excerpt(self, max_chars: int = 1200, files=None) -> str:
        """The newest notes of each file named in `files` (default: all), for the system prompt."""
        parts = []
        for name in (files if files is not None else self.files):
            if name not in self.files:
                continue
            p = self.root / name
            notes = [ln[2:] for ln in p.read_text(encoding="utf-8").splitlines() if ln.startswith("- ")] if p.exists() else []
            if notes:
                parts.append(f"{name[:-3]}: " + "; ".join(notes[-6:]))
        text = "\n".join(parts)
        return text[-max_chars:] if len(text) > max_chars else text

    def write_persona_copy(self, prompt: str):
        with _private_open(self.root / "CLAUDE.md", "w") as f:
            f.write(prompt + "\n")


MEMORY_TOOLS = {
    "remember": ("Write a short note into the memory book. kind is people, places, preferences or journal.",
                 {"type": "object", "properties": {
                     "kind": {"type": "string", "enum": list(FILES)},
                     "note": {"type": "string", "description": "One plain sentence, up to 400 characters"}},
                  "required": ["kind", "note"]}),
    "recall": ("Search the memory book by keywords. Returns matching notes.",
               {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}),
    "forget": ("Delete the note that contains these words (when someone says 'forget that'). If several notes "
               "match, nothing is deleted and they are listed; ask which, or set all to true. The owner is asked first.",
               {"type": "object", "properties": {"text": {"type": "string"}, "all": {"type": "boolean"}},
                "required": ["text"]}),
}


def memory_call(book: MemoryBook, name: str, args: dict) -> tuple[str, bool]:
    try:
        if name == "remember":
            return book.remember(args.get("kind", "journal"), args.get("note", "")), False
        if name == "recall":
            hits = book.recall(args.get("query", ""))
            return ("\n".join(hits) if hits else "Nothing found."), False
        if name == "forget":
            text = str(args.get("text", ""))
            found = book.matches(text)
            if len(found) > 1 and not args.get("all"):
                listed = "; ".join(book.note_text(ln) for _p, ln in found[:6])
                return (f"{len(found)} notes match, so I deleted nothing: {listed}. Say which one, or forget all "
                        "of them."), False
            n = book.forget(text, all_matches=bool(args.get("all")))
            return f"Forgot {n} note{'s' if n != 1 else ''}.", False
    except (ValueError, OSError) as e:
        return f"Memory error: {e}", True
    return f"Unknown memory tool {name}", True
