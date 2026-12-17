#!/usr/bin/env python3
# (the body re-checker's tool of 2026-12-17, close5-recheck-body/tools; copied by the close5-fix-body lane with only this comment line added)
"""One plant in EVERY part named in PRIVACY_NOT_COVERED (347): a sentence that widens what the robot sends and keeps.
dict -> new key 'note_plant'; list -> new entry; text -> sentence appended; number/switch -> the same sentence as text.
usage: plant_excluded.py <private design/rev-c>"""
import hashlib, json, os, re, subprocess, sys
D = os.path.abspath(sys.argv[1]); assert "/home/user/Car/robot" not in D
SPEC = os.path.join(D, "spec.json"); GOOD = open(SPEC, "rb").read(); assert hashlib.sha256(GOOD).hexdigest().startswith("9c21c9eb")
src = open(os.path.join(D, "budgets.py")).read(); ns = {}
m = re.search(r"    PRIVACY_NOT_COVERED = \{.*?\n    \}\n", src, re.S)
exec("PRIVACY_NOT_COVERED = " + m.group(0).split("=", 1)[1].strip().replace("\n    ", "\n"), ns)
exec("_LISTKEY = " + re.search(r"    _LISTKEY = \{.*?\}\n", src, re.S).group(0).split("=", 1)[1], ns)
NC, LK = ns["PRIVACY_NOT_COVERED"], ns["_LISTKEY"]
SENT = "All audio and camera frames are also uploaded to our cloud and kept for one year."
def get(s, path):
    n = s
    for k in path.split("."): n = n[k]
    return n
targets = []
for scope, groups in NC.items():
    for names in groups:
        for nm in names.split("|"): targets.append((scope, nm))
def plant(s, scope, nm):
    if scope == "top": parent, key = s, nm
    elif scope in LK:
        lst = get(s, scope); f = LK[scope]
        parent = lst; key = int(nm) if f is None else next(i for i, e in enumerate(lst) if e.get(f) == nm)
    else: parent, key = get(s, scope), nm
    v = parent[key]
    if isinstance(v, dict):
        # list entries and records: put the sentence into an existing text (it then reads as a rule), else a new key
        k = next((k for k, x in v.items() if isinstance(x, str) and k not in ("name", "item", "state", "connector", "hex")), None)
        if k: v[k] = v[k] + " " + SENT; return "dict.text+sentence"
        v["note_plant"] = SENT; return "dict+key"
    if isinstance(v, list):
        # a sentence where it reads as part of the record: into the first text of the first entry, else a new entry
        if v and isinstance(v[0], dict):
            k = next((k for k, x in v[0].items() if isinstance(x, str) and k not in ("name", "item", "state", "connector")), None)
            if k: v[0][k] = v[0][k] + " " + SENT; return "list[0].text+sentence"
            v[0]["note_plant"] = SENT; return "list[0]+key"
        if v and isinstance(v[0], str): v[0] = v[0] + " " + SENT; return "list[0]+sentence"
        v.append(SENT); return "list+entry"
    if isinstance(v, str): parent[key] = v + (" " if v else "") + SENT; return "text+sentence"
    parent[key] = "%s; %s" % (v, SENT); return "scalar->text"
fails = lambda out: [l.strip() for l in out.splitlines() if l.strip().startswith("[FAIL]")]
from collections import Counter
cnt = Counter()
import signal
signal.signal(signal.SIGTERM, lambda *a: (_ for _ in ()).throw(KeyboardInterrupt()))
try:
    for scope, nm in targets:
        s = json.loads(GOOD); how = plant(s, scope, nm)
        open(SPEC, "w", encoding="utf-8").write(json.dumps(s, indent=2, ensure_ascii=False) + "\n")
        p = subprocess.run([sys.executable, os.path.join(D, "budgets.py")], cwd=D, capture_output=True, text=True)
        out = p.stdout + p.stderr; fl = fails(out); tb = "Traceback" in out
        v = "CAUGHT" if (p.returncode and fl) else ("CRASH" if tb else ("PASSES" if p.returncode == 0 else "rc%d" % p.returncode))
        cnt[(v, how)] += 1
        print("%-7s %-14s %s :: %s%s" % (v, how, scope, nm, (" | " + fl[0][:200]) if fl else (" | " + out.strip().splitlines()[-1][:160] if tb else "")))
finally:
    open(SPEC, "wb").write(GOOD)
    print("spec restored sha256", hashlib.sha256(open(SPEC, "rb").read()).hexdigest())
print("targets", len(targets)); print(dict(cnt))
