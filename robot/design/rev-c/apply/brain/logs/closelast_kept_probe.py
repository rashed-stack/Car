"""M602 probe (last round, mind fix): each way an owner's file can differ from what the brain writes, plus the tears a
power cut leaves. After the tidy at start: is every owner word still somewhere under the memory folder (the file, or
the undo copy written escaped), and is every torn guest piece gone from everywhere? usage: kept_probe.py <brain dir>"""
import sys, tempfile, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import risha_brain.policy as P
from risha_brain.app.memory import MemoryBook
L1 = lambda t: t.encode("latin-1")
CASES = {  # name: (bytes, owner words that must stay, torn words that must go)
 "Latin-1, accent mid-line": (L1("# People\n\n- Sam likes caf\u00e9 au lait\n- Ben likes cake\n"), ["Sam likes caf", "Ben likes"], []),
 "Latin-1, accent at line end (re-check)": (L1("# People\n\n- Sam likes caf\u00e9\n- Ben likes cake\n"), ["Sam likes caf", "Ben likes"], []),
 "Latin-1, accent at end of last line, line end": (L1("# People\n\n- Ben likes cake\n- Sam likes caf\u00e9\n"), ["Sam likes caf", "Ben likes"], []),
 "Latin-1, two lines, last without line end": (L1("# People\n\n- Sam likes caf\u00e9 au lait\n- tea with Jos\u00e9"), ["Sam likes caf", "tea with Jos"], []),
 "Latin-1, single last line without line end": (L1("# People\n\n- Ben likes cake\n- Sam likes caf\u00e9"), ["Ben likes"], []),
 "cp1252 curly quotes": (b"# People\n\n- Sam says \x93hi\x94\n", ["Sam says"], []),
 "UTF-16": ("# People\n\n- Sam likes tea\n".encode("utf-16"), ["# People"], []),
 "rev B tear, last line, no line end": (b"# People\n\n- Ben likes cake\n" + "- 12 Elm Street is where Zo\u00eb".encode()[:-1], ["Ben likes"], ["Elm"]),
 "round 4.1 tear with a UTF-8 letter, then ended": (b"# People\n\n" + "- Zo\u00eb at 12 Elm and caf\u00e9".encode()[:-1] + b"\n- Ben likes cake\n", ["Ben likes"], ["Elm"]),
 "rev B tear glued to the next note": (b"# People\n\n" + "- 12 Elm Street is where Zo\u00eb".encode()[:-1] + b"- Ben likes cake\n", ["Ben likes"], []),
}
for name, (raw, keep, gone) in CASES.items():
    d = Path(tempfile.mkdtemp())
    (d / "people.md").write_bytes(raw)
    P._boot_time = lambda: time.time() + 1
    told = []
    b = MemoryBook(d); b.notify = told.append
    b.tidy()
    blob = b"".join(f.read_bytes() for f in d.rglob("*") if f.is_file())
    text = blob.decode("utf-8", "replace")
    def present(w):
        return any(x in blob for x in (w.encode(), w.encode("latin-1"), w.encode("utf-16")[2:])) or w in text
    lost = [w for w in keep if not present(w)]
    left = [w for w in gone if w.encode() in blob]
    where = sorted(str(f.relative_to(d)) for f in d.rglob("*") if f.is_file() and f.stat().st_size and f.name != "people.md" and not f.name.startswith("place") and not f.name.startswith("pref"))
    print(f"{name:48s} owner words lost: {lost or '-'}  torn words left: {left or '-'}  notices: {len(told)}  other files: {where}")
