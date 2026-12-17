"""Last round of stage 2 (mind fix, M602) mutations, same runner as close5/tools/r5_mut.py.
usage: r6fix_mut.py ROBOT_COPY [ids...]. Each replaces one exact text (must occur once), runs the privacy file
tests/test_revc_privacy.py (53 tests), restores the file."""
import json, subprocess, sys, time
from pathlib import Path
ROOT = Path(sys.argv[1])
only = set(sys.argv[2:])
BR = "brain/risha_brain/"
T = ["tests/test_revc_privacy.py"]
M = [
 ("S01", "scrub ignores set_aside: a line in another text format is deleted for good again (the round 5 brain)",
  BR + "policy.py", "        if foreign:\n            set_aside(foreign)", "        if False:\n            set_aside(foreign)"),
 ("S02", "no file-level rule: a Latin-1 last line without a line end, ending on an accented letter, is deleted in a Latin-1 file",
  BR + "policy.py", "    return foreign + maybe if foreign else []", "    return foreign if foreign else []"),
 ("S12", "every line that ends inside a letter is a tear (the re-check's Latin-1 case deleted again)",
  BR + "policy.py", "        if any(b >= 0x80 for b in before):\n            continue", "        if True:\n            continue"),
 ("S13", "the last line without a line end is no tear (a revision B piece of a guest's note kept in the undo copy)",
  BR + "policy.py", "        if i == len(raws) - 1 and not ends_with_line_end:", "        if False:"),
 ("S14", "a UTF-8 letter before the cut no longer marks a tear (round 4.1's ended tear kept in the undo copy)",
  BR + "policy.py", "        if any(b >= 0x80 for b in before):\n            continue", "        if False:\n            continue"),
 ("S03", "is_torn_line says every bad line is torn (a Latin-1 last line with its accent inside the line is deleted)",
  BR + "policy.py", "        return e.reason == \"unexpected end of data\"", "        return True"),
 ("S04", "is_torn_line says no line is torn (a guest's torn note is kept in the undo copy, M401 broken)",
  BR + "policy.py", "        return e.reason == \"unexpected end of data\"", "        return False"),
 ("S05", "forget rewrites without setting the line aside first",
  BR + "app/memory.py", "            self._set_aside(p)                 # M602: a line in another text format is kept in the undo copy first\n            old = read_lines(p)",
  "            old = read_lines(p)"),
 ("S06", "a delivery rewrites without setting the line aside first",
  BR + "app/memory.py", "                self._set_aside(p)             # M602: a line in another text format is kept in the undo copy first\n                _atomic_write(p,",
  "                _atomic_write(p,"),
 ("S07", "the app does not connect the book's notice to the owner notices",
  BR + "app/session.py", "        self.memory.notify = lambda text: self.notify_owner(\"memory_not_utf8\", text)\n", ""),
 ("S08", "the undo copy is written with replacement characters (the owner's bytes lost)",
  BR + "app/memory.py", "r.decode('utf-8', 'backslashreplace')", "r.decode('utf-8', 'replace')"),
 ("S09", "the undo copies themselves are set aside into the undo copy (a notice for the brain's own file)",
  BR + "app/memory.py", "        if p.parent == self.root / \".forgotten\":\n            return scrub_unreadable_lines(p)\n", ""),
 ("S10", "the file is rewritten before the line is set aside (a failed undo write loses the line)",
  BR + "policy.py", '            set_aside(foreign)                 # kept first: a cut between the two leaves a copy, never a loss\n    _atomic_write(path, "".join(x + "\\n" for x in good))\n',
  '            pass\n    _atomic_write(path, "".join(x + "\\n" for x in good))\n    if set_aside is not None and foreign:\n        set_aside(foreign)\n'),
 ("S11", "the notice says the note's words",
  BR + "app/memory.py", "Save the file as UTF-8 and copy the line back.\")", "Save the file as UTF-8 and copy the line back.\" + repr(raws))"),
]


def sub(p, old, new):
    s = p.read_text(encoding="utf-8")
    assert s.count(old) == 1, f"anchor found {s.count(old)} times"
    p.write_text(s.replace(old, new), encoding="utf-8")


res = []
for mid, what, rel, old, new in M:
    if only and mid not in only:
        continue
    p = ROOT / rel
    orig = p.read_bytes()
    t0 = time.time()
    try:
        sub(p, old, new)
        r = subprocess.run(["nice", "-n", "19", sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"] + T,
                           cwd=ROOT / "brain", capture_output=True, text=True)
        out, rc = r.stdout, r.returncode
        failing = [l.split(" ")[1] for l in out.splitlines() if l.startswith("FAILED ")][:6]
        summary = out.strip().splitlines()[-1:]
        verdict = "CAUGHT" if failing else ("ERROR, NOT A CATCH" if rc != 0 else "SURVIVED")
    except AssertionError as e:
        verdict, failing, summary = "NOT APPLIED", [str(e)], []
    finally:
        p.write_bytes(orig)
    rec = dict(id=mid, what=what, verdict=verdict, failing=failing, summary=summary, s=round(time.time() - t0))
    res.append(rec)
    print(json.dumps(rec, ensure_ascii=False), flush=True)
print(f"{len(res)} run, {sum(r['verdict'] == 'CAUGHT' for r in res)} caught", flush=True)
