"""Round 4.1: the re-check's three M401 cases (its tools/forget_leftovers.py), each followed by what the robot does
next: a restart (the tidy at start) or the daily tidy. Times on disk are set as they would be after a power cut and
a restart (the leftover was written before this computer started). usage: forget_leftovers_after.py BRAIN_DIR TMP"""
import os, sys, tempfile, time, datetime as dt
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from risha_brain.app.memory import MemoryBook, memory_call
from risha_brain import policy as P
tmp = Path(tempfile.mkdtemp(dir=sys.argv[2]))
Z = "Zo\u00eb"
before_boot = P._boot_time() - 5.0
print("boot time known:", P._boot_time() > 0)
# 1. her note torn while it was appended; the robot restarts (tidy at start), then she says "forget me"
a = tmp / "a"; a.mkdir()
line = f"- {Z} lives at 12 Elm Street and likes caf\u00e9 (2026-12-17 01:00)\n".encode()
(a / "people.md").write_bytes(b"# People\n\n- Ana likes tea (2026-12-01 10:00)\n" + line[: line.index("\u00e9".encode()) + 1])
book = MemoryBook(a)
print("1 tidy at start:", book.tidy())
print("1 forget_me:", book.forget_me(Z))
book.remember("people", "Omar likes green tea")
print("1 people.md still holds her address:", b"12 Elm Street" in (a / "people.md").read_bytes())
print("1 people.md:", (a / "people.md").read_text(encoding="utf-8").splitlines())
# 2. a forget cut before its rename; restart with the cut process's id alive again (pid 1)
b = tmp / "b"; b.mkdir()
(b / "people.md").write_text(f"# People\n\n- Ana likes tea (2026-12-01 10:00)\n- {Z} likes jazz (2026-12-02 10:00)\n")
book = MemoryBook(b)
real = P.os.replace
def cut(*x, **k):
    raise OSError("power cut")
P.os.replace = cut
print("2 forget 'Ana likes tea' cut:", memory_call(book, "forget", {"text": "Ana likes tea"}))
P.os.replace = real
for f in b.glob(".people.md.tmp*"):
    f.rename(b / ".people.md.tmp1")
    os.utime(b / ".people.md.tmp1", (before_boot, before_boot))
print("2 files after the cut:", sorted(f.name for f in b.iterdir()))
book = MemoryBook(b)
print("2 tidy at start:", book.tidy())
print("2 forget_me:", book.forget_me(Z))
left = [f.name for f in b.rglob("*") if f.is_file() and f.parent.name != ".forgotten" and "jazz" in f.read_text(errors="replace")]
print("2 files outside the undo copies that still hold her note:", left)
# 3. a delivery cut before its rename; the tidy 30 days later (the leftover is then 30 days old)
c = tmp / "c"; (c / "messages").mkdir(parents=True)
day = (dt.date.today() - dt.timedelta(days=1)).isoformat()
(c / "messages" / f"{day}.md").write_text(f"- for Ana: hi (x)\n- for {Z}: the code to the shed is under the pot (x)\n")
book = MemoryBook(c)
P.os.replace = cut
try:
    book.take_messages("Ana")
except OSError as e:
    print("3 delivery cut:", e)
P.os.replace = real
for f in (c / "messages").glob(".*tmp*"):
    t30 = time.time() - 30 * 86400
    os.utime(f, (t30, t30))
later = MemoryBook(c, clock=lambda: dt.datetime.now() + dt.timedelta(days=30))
print("3 tidy 30 days later:", later.tidy())
print("3 files in messages/ after the tidy:", sorted(f.name for f in (c / "messages").iterdir()))
