"""Plain Markdown memory (spec brain.memory).

Layout under the memory directory: people.md, places.md, preferences.md, journal/YYYY-MM-DD.md and
CLAUDE.md (the persona copy the owner can read). People are known by what they say, never by
biometrics. The model reaches the book through three tools on an in-process server named "memory"
(so the policy's mcp__memory__* rules apply): remember, recall, forget.

Revision C (Q31, Q13): two more tools a guest may call. leave_message keeps a message for a named person in
messages/ (outside the notes, never in the prompt excerpt or recall), given word for word to whoever later says
that name, deleted when delivered and kept at most `message_retention_days` (7). forget_me moves the notes under
the name the guest gives to the undo copies (restorable for at least UNDO_DAYS_MIN days) and the owner gets a
notice; it never acts on the owner's name. Retention defaults: journal 90 days, undo 7, messages 7.

CHECK-MIND round 4 (M301): every file of the book is read the way the audit log is read (policy.read_lines: bytes,
line by line; a line that does not decode, such as a torn last letter after a power cut, is dropped and the other
lines stay). An append first ends a torn last line (policy.open_append; since round 5 policy.append_whole), so a
note written after a power cut is not lost with the torn one. A file the book rewrites (forget, take_messages) is written whole to a new file and
renamed over the old one, so a power cut leaves the old or the new notes, never half of them.

Round 4.1 (M401): what a power cut can leave behind is cleaned by tidy() (at start and once a day): the temp file
of a rewrite stopped before its rename is deleted, and a file holding a torn line is rewritten without it, so a
guest's "forget me" and the retention days reach everything the book keeps.

Round 5 (M501): the book's appends (a note, a message, an undo copy) are all or nothing too (policy.append_whole: the
file and the new line written whole, then renamed), so a power cut can no longer leave a readable piece of a note
that holds a guest's details without her name. A last line without a line end is not deleted: the owner may edit
these files by hand and leave one; it is ended and kept.

Last round of stage 2 (M602): a line the owner saved in another text format (an editor set to Latin-1) does not
decode either, but it is no power-cut debris. Before a file is rewritten without its bad lines (the tidy, forget, a
delivery), such lines are copied to today's undo copy (written escaped, so the copy itself decodes: "caf\\xe9") and
the owner gets a notice naming the file and the count, never the words. Lines torn by a power cut still simply go
(M401).
"""
from __future__ import annotations

import datetime as _dt
import os
import re
from pathlib import Path

from ..policy import (_atomic_write, append_whole, foreign_lines, read_lines, remove_leftover_temps,
                      scrub_unreadable_lines)

FILES = ("people", "places", "preferences", "journal")
UNDO_DAYS_MIN = 7          # Q13: a forget and a guest's "forget me" stay undoable at least this long
JOURNAL_DAYS = 90          # Q13 defaults (founder decision 29); app_defaults.json holds the values in force
UNDO_DAYS = 7
MESSAGE_DAYS = 7


_NOTE_RE = re.compile(r"^- (.*?)(?: \((\d{4}-\d{2}-\d{2} \d{2}:\d{2})\))?$")
# review S14: codes and passwords are never kept (persona memory rules); a note that looks like one is refused
_SECRET_RE = re.compile(r"\b(pin|passcode|password|passwort|code|combination|رمز|كلمة السر|كود)\b.{0,40}?\d{3,}|"
                        r"\b(password|passwort|passcode)\b|كلمة السر", re.I)


def _private_open(path: Path, mode: str):
    """Open for writing, creating the file 0600 (review B19: memory is not world-readable). The book appends with
    policy.append_whole (round 5, M501), never through this."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.fchmod(fd, 0o600)
    except OSError:
        pass
    return os.fdopen(fd, mode, encoding="utf-8")


class MemoryBook:
    def __init__(self, root: Path, files=("people.md", "places.md", "preferences.md"), clock=None,
                 owner_names=()):
        self.root = Path(root)
        self.files = list(files)
        self.clock = clock or _dt.datetime.now
        self.owner_names = {str(n).strip().lower() for n in owner_names if str(n).strip()}
        self.notify = None     # M602: the app sets it to its owner notice, notify(text); None: no notice
        for d in (self.root, self.root / "journal", self.root / ".forgotten", self.root / "messages"):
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
        head = "" if p.exists() else f"# Journal {self.clock():%Y-%m-%d}\n\n"
        append_whole(p, head + f"- {note} ({self.clock():%Y-%m-%d %H:%M})\n")    # all or nothing (M501)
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
            for line in read_lines(p):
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
            for ln in read_lines(p):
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
        append_whole(undo, "".join(f"{p.relative_to(self.root)}\t{ln}\n"
                                   for p, lines in by_file.items() for ln in lines))
        removed = 0
        for p, lines in by_file.items():
            self._set_aside(p)                 # M602: a line in another text format is kept in the undo copy first
            old = read_lines(p)                # a line that does not decode is dropped here (rule T1b)
            keep = [ln for ln in old if ln not in lines]
            removed += len(old) - len(keep)
            _atomic_write(p, "".join(x + "\n" for x in keep))
        return removed

    def tidy(self, journal_days: float = JOURNAL_DAYS, undo_days: float = UNDO_DAYS,
             message_days: float = MESSAGE_DAYS) -> dict:
        """Retention (review B19, revision C Q13): journal days older than journal_days, undo copies older
        than undo_days (never under UNDO_DAYS_MIN) and undelivered messages older than message_days are
        deleted. Run at start and nightly."""
        today = self.clock().date() if hasattr(self.clock(), "date") else _dt.date.today()
        undo_days = max(float(undo_days), float(UNDO_DAYS_MIN))
        out = {"journal": 0, "forgotten": 0, "messages": 0}
        self.clean_power_cut_leftovers()
        for folder, days, key in ((self.root / "journal", journal_days, "journal"),
                                  (self.root / ".forgotten", undo_days, "forgotten"),
                                  (self.root / "messages", message_days, "messages")):
            for f in folder.glob("*.md"):
                try:
                    d = _dt.date.fromisoformat(f.stem)
                except ValueError:
                    continue
                if (today - d).days > days:
                    f.unlink()
                    out[key] += 1
        return out

    def clean_power_cut_leftovers(self) -> dict:
        """CHECK-MIND M401, run by tidy() (at start and once a day): (1) temp files a power cut left behind a rewrite
        (.people.md.tmp<pid>, messages/.<day>.md.tmp<pid>, ...) are deleted (policy.remove_leftover_temps); (2) a
        file of the book that holds a line that does not decode (a note or message torn while it was appended) is
        rewritten without that line (policy.scrub_unreadable_lines). Nothing ever read either leftover, but "forget
        me" could not reach them and the retention days did not delete them."""
        out = {"temps": 0, "lines": 0}
        folders = (self.root, self.root / "journal", self.root / "messages", self.root / ".forgotten")
        for d in folders:
            out["temps"] += remove_leftover_temps(d)
        for p in [self.root / n for n in self.files] + [f for d in folders[1:] for f in sorted(d.glob("*.md"))]:
            if p.is_file():
                out["lines"] += self._scrub(p)
        return out

    def _scrub(self, p: Path) -> int:
        """Rewrite p without its lines that do not decode (scrub_unreadable_lines). CHECK-MIND M602: lines in another
        text format (not torn by a power cut) are first copied to today's undo copy, escaped, and the owner gets a
        notice; in the undo copies themselves they are only removed (the copies go after their days anyway)."""
        if p.parent == self.root / ".forgotten":
            return scrub_unreadable_lines(p)
        return scrub_unreadable_lines(p, set_aside=lambda raws: self._keep(p, raws))

    def _set_aside(self, p: Path):
        """CHECK-MIND M602, before forget or a delivery rewrites p without its lines that do not decode: the lines in
        another text format go to today's undo copy first (with the owner notice). The rewrite itself stays the
        caller's one whole-file write; torn lines simply go with it, as before."""
        data = p.read_bytes()
        try:
            data.decode("utf-8")
            return
        except UnicodeDecodeError:
            pass
        foreign = foreign_lines(data.splitlines(), data.endswith(b"\n"))
        if foreign:
            self._keep(p, foreign)

    def _keep(self, p: Path, raws: list):
        """Copy whole lines that do not decode to today's undo copy, escaped so the copy decodes ("caf\\xe9") and the
        exact bytes can be read back, and tell the owner the file and the count, never the words."""
        rel = p.relative_to(self.root)
        undo = self.root / ".forgotten" / f"{self.clock():%Y-%m-%d}.md"
        append_whole(undo, "".join(f"{rel}\t{r.decode('utf-8', 'backslashreplace')}\n" for r in raws))
        if self.notify is not None:
            n = len(raws)
            self.notify(f"{n} line{'s' if n != 1 else ''} of {rel} {'were' if n != 1 else 'was'} not saved as "
                        f"UTF-8, so I could not read {'them' if n != 1 else 'it'}. I moved "
                        f"{'them' if n != 1 else 'it'} to the undo copy .forgotten/{undo.name} (kept at least "
                        f"{UNDO_DAYS_MIN} days). Save the file as UTF-8 and copy the line back.")

    # ---------------------------------------------------------------- guests (Q31)

    @staticmethod
    def _name(name: str) -> str:
        return " ".join(re.findall(r"[^\W_]+", str(name)))[:40]

    def leave_message(self, to: str, text: str) -> str:
        to, text = self._name(to), " ".join(str(text).split())[:400]
        if not to or not text:
            return "Tell me who the message is for and what it says."
        if _SECRET_RE.search(text):
            return "I don't keep codes or passwords, so I did not keep that message."
        p = self.root / "messages" / f"{self.clock():%Y-%m-%d}.md"
        append_whole(p, f"- for {to}: {text} ({self.clock():%Y-%m-%d %H:%M})\n")      # all or nothing (M501)
        return (f"I'll give it to {to} when someone tells me that is their name. I don't check names, so anyone "
                "who says it will hear the message.")

    def take_messages(self, name: str) -> list[str]:
        """The messages for this name, word for word, oldest first; they are deleted (delivered)."""
        want = self._name(name).lower()
        if not want:
            return []
        out = []
        for p in sorted((self.root / "messages").glob("*.md")):
            keep, taken = [], 0
            for ln in read_lines(p):           # a line that does not decode is dropped (round 4, M301)
                m = re.match(r"^- for (.*?): (.*?)(?: \(\d{4}-\d{2}-\d{2} \d{2}:\d{2}\))?$", ln)
                if m and m.group(1).lower() == want:
                    out.append(m.group(2))
                    taken += 1
                else:
                    keep.append(ln)
            if taken:                          # delivered: the rest is written whole, then renamed (round 4)
                self._set_aside(p)             # M602: a line in another text format is kept in the undo copy first
                _atomic_write(p, "".join(x + "\n" for x in keep))
        return out

    def forget_me(self, name: str) -> tuple[int, str]:
        """A guest's "forget me": every note naming them moves to the undo copies. Never the owner's name.
        Returns (notes moved, what to say)."""
        who = self._name(name)
        if len(who) < 2:
            return 0, "Tell me the name you want me to forget."
        if who.lower() in self.owner_names:
            return 0, "I can't forget the owner that way. The owner can manage notes from their phone."
        n = self.forget(who, all_matches=True)
        if not n:
            return 0, f"I have no notes about {who}."
        return n, (f"Done: I forgot {n} note{'s' if n != 1 else ''} about {who}. The owner gets a notice and can "
                   f"restore them for {UNDO_DAYS_MIN} days.")

    def excerpt(self, max_chars: int = 1200, files=None) -> str:
        """The newest notes of each file named in `files` (default: all), for the system prompt."""
        parts = []
        for name in (files if files is not None else self.files):
            if name not in self.files:
                continue
            p = self.root / name
            notes = [ln[2:] for ln in read_lines(p) if ln.startswith("- ")] if p.exists() else []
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
    "leave_message": ("Keep a message for a named person (anyone may ask, guests too). It is given word for word to "
                      "whoever later says that name, deleted when given and after 7 days. Names are not checked.",
                      {"type": "object", "properties": {
                          "to": {"type": "string", "description": "The person's name"},
                          "text": {"type": "string", "description": "The message, up to 400 characters"}},
                       "required": ["to", "text"]}),
    "forget_me": ("A person asks to be forgotten: every note naming them is removed (restorable by the owner for "
                  "7 days; the owner gets a notice). Guests may ask. Never the owner's name.",
                  {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}),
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
        if name == "leave_message":
            return book.leave_message(args.get("to", ""), args.get("text", "")), False
        if name == "forget_me":
            return book.forget_me(args.get("name", ""))[1], False
    except (ValueError, OSError) as e:
        return f"Memory error: {e}", True
    return f"Unknown memory tool {name}", True
