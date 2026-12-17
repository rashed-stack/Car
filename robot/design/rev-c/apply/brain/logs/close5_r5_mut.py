"""Round 5 (closing stage 2, mind lane) mutations, same runner as close41/tools/r41_mut.py and the re-check's rc1_mut.py.
usage: r5_mut.py ROBOT_COPY [ids...]. Each replaces one exact text (must occur once), runs the privacy set, restores."""
import json, subprocess, sys, time
from pathlib import Path
ROOT = Path(sys.argv[1])
only = set(sys.argv[2:])
BR = "brain/risha_brain/"
PRIV = ["tests/test_revc_privacy.py", "tests/test_app_session.py", "tests/test_fix_review_app.py",
        "tests/test_app_mcp_stdio.py", "tests/test_fix_leftovers.py"]
INPLACE = "        from ..policy import open_append\n        with os.fdopen(open_append(%s), \"a\", encoding=\"utf-8\") as f:\n            f.write(%s)\n"
M = [
 # the re-check's two survivors (M502), its exact text
 ("Z07", "M401 scrub drops every line after the first torn one", BR + "policy.py",
  "    good = [r.decode(\"utf-8\") for r in raws if _decodes(r)]",
  "    good = []\n    for r in raws:\n        if not _decodes(r):\n            break\n        good.append(r.decode(\"utf-8\"))", PRIV),
 ("Z09", "M406 the cut install's .SKILL.md.tmp is kept", BR + "app/skills.py",
  "        for old in folder.glob(\".SKILL.md.tmp*\"):\n            old.unlink()", "        for old in folder.glob(\".SKILL.md.tmp*\"):\n            pass", PRIV),
 # each part of the M501 fix removed once
 ("R01", "M501 a note (people, places, preferences, journal) is appended in place again (round 4.1 writer)", BR + "app/memory.py",
  "        append_whole(p, head + f\"- {note} ({self.clock():%Y-%m-%d %H:%M})\\n\")    # all or nothing (M501)\n",
  INPLACE % ("p", "head + f\"- {note} ({self.clock():%Y-%m-%d %H:%M})\\n\""), PRIV),
 ("R02", "M501 a message is appended in place again", BR + "app/memory.py",
  "        append_whole(p, f\"- for {to}: {text} ({self.clock():%Y-%m-%d %H:%M})\\n\")      # all or nothing (M501)\n",
  INPLACE % ("p", "f\"- for {to}: {text} ({self.clock():%Y-%m-%d %H:%M})\\n\""), PRIV),
 ("R03", "M501 an undo copy is appended in place again", BR + "app/memory.py",
  "        append_whole(undo, \"\".join(f\"{p.relative_to(self.root)}\\t{ln}\\n\"\n                                   for p, lines in by_file.items() for ln in lines))\n",
  INPLACE % ("undo", "\"\".join(f\"{p.relative_to(self.root)}\\t{ln}\\n\" for p, lines in by_file.items() for ln in lines)"), PRIV),
 ("R04", "M501 append_whole no longer ends a last line without a line end (the new note joins the owner's line)", BR + "policy.py",
  "    if old and not old.endswith(b\"\\n\"):\n        old += b\"\\n\"\n", "", PRIV),
 ("R05", "M501 the rejected rule: a last line without a line end is deleted (an owner's hand-written note lost)", BR + "policy.py",
  "        old += b\"\\n\"\n", "        old = old[: old.rfind(b\"\\n\") + 1]\n", PRIV),
]


def sub(p, old, new):
    s = p.read_text(encoding="utf-8")
    assert s.count(old) == 1, f"anchor found {s.count(old)} times"
    p.write_text(s.replace(old, new), encoding="utf-8")


res = []
for mid, what, rel, old, new, tests in M:
    if only and mid not in only:
        continue
    p = ROOT / rel
    orig = p.read_bytes()
    t0 = time.time()
    try:
        sub(p, old, new)
        r = subprocess.run(["nice", "-n", "19", sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"] + tests,
                           cwd=ROOT / "brain", capture_output=True, text=True)
        out, rc = r.stdout, r.returncode
        failing = [l.split(" ")[1] for l in out.splitlines() if l.startswith("FAILED ")][:6]
        summary = out.strip().splitlines()[-1:]
        verdict = "CAUGHT" if rc != 0 else "SURVIVED"
    except AssertionError as e:
        verdict, failing, summary = "NOT APPLIED", [str(e)], []
    finally:
        p.write_bytes(orig)
    rec = dict(id=mid, what=what, verdict=verdict, failing=failing, summary=summary, s=round(time.time() - t0))
    res.append(rec)
    print(json.dumps(rec, ensure_ascii=False), flush=True)
print(f"{len(res)} run, {sum(r['verdict'] == 'CAUGHT' for r in res)} caught", flush=True)
