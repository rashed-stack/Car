"""Fix round 4.1 mutations (based on the re-check round 4 tools/r4_mut.py, same runner).
usage: r41_mut.py ROBOT_COPY BUILD_DIR [ids...]. Each replaces one exact text, runs the named tests, restores."""
import json, subprocess, sys, time
from pathlib import Path
ROOT, BUILD = Path(sys.argv[1]), sys.argv[2]
only = set(sys.argv[3:])
BR = "brain/risha_brain/"
PRIV = ["tests/test_revc_privacy.py", "tests/test_app_session.py", "tests/test_fix_review_app.py",
        "tests/test_app_mcp_stdio.py", "tests/test_fix_leftovers.py"]
M = [
 ('A02', 'owner notice appends without ending a torn line', 'brain/risha_brain/app/session.py',
  '            fd = open_append(p)                  # round 4', '            fd = os.open(p, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)  # round 4', PRIV),
 ('H04', 'helper measures the age with the time taken before the lock wait', 'brain/risha_brain/link/hb_helper.py',
  '            beat = struct.unpack_from("<d", mm, OFF_BEAT)[0]\n            now = time.monotonic()\n', '            beat = struct.unpack_from("<d", mm, OFF_BEAT)[0]\n', PRIV),
 ('T01', 'daily tidy marked done only when the memory tidy succeeded (memory error: retried every loop period)', 'brain/risha_brain/app/session.py',
  '        self._tidied_at = self.clock()\n        try:\n            self._memory_tidy()\n        except (OSError, ValueError):           # CHECK-MIND M201: as at start\n            log.exception("memory tidy failed")', '        try:\n            self._memory_tidy()\n            self._tidied_at = self.clock()\n        except (OSError, ValueError):           # CHECK-MIND M201: as at start\n            log.exception("memory tidy failed")', PRIV),
 ('T03', 'stdio server tidies hourly (period one hour)', 'brain/risha_brain/mcp_stdio.py',
  '                audit.tidy_if_due()', '                audit.tidy_if_due(3600.0)', PRIV),
 ('F01', 'C++: the observer records only forward decisions', 'firmware/core/src/motion.cpp',
  '  if (backoff_allowed) edge_dir_last_ = (int8_t)dir;', '  if (backoff_allowed && dir > 0) edge_dir_last_ = (int8_t)dir;', "CTEST"),
 ("N01", "memory tidy no longer cleans power-cut leftovers (M401)", BR + "app/memory.py",
  "        out = {\"journal\": 0, \"forgotten\": 0, \"messages\": 0}\n        self.clean_power_cut_leftovers()\n",
  "        out = {\"journal\": 0, \"forgotten\": 0, \"messages\": 0}\n", PRIV),
 ("N02", "remove_leftover_temps deletes nothing (M401)", BR + "policy.py",
  "            p.unlink()\n            gone += 1", "            gone += 0", PRIV),
 ("N03", "scrub_unreadable_lines leaves the torn lines (M401)", BR + "policy.py",
  "    _atomic_write(path, \"\".join(x + \"\\n\" for x in good))\n    return len(raws) - len(good)",
  "    return 0", PRIV),
 ("N04", "audit tidy no longer deletes leftovers in the state folder (M401)", BR + "policy.py",
  "        remove_leftover_temps(self.path.parent)\n", "", PRIV),
 ("N05", "leftover rule without the guard: a live, fresh rewrite's temp is deleted too (M401)", BR + "policy.py",
  "            if not (now - st.st_mtime > LEFTOVER_TMP_AGE_S or st.st_mtime < boot\n                    or not _pid_running(int(m.group(1)))):\n                continue\n", "", PRIV),
 ("N06", "leftover rule by process only: an old temp of a reused live id is kept (M401)", BR + "policy.py",
  "now - st.st_mtime > LEFTOVER_TMP_AGE_S or st.st_mtime < boot", "False or st.st_mtime < boot", PRIV),
 ("N07", "memory scrub only in people/places/preferences, not journal/messages/undo (M401)", BR + "app/memory.py",
  "[f for d in folders[1:] for f in sorted(d.glob(\"*.md\"))]", "[]", PRIV),
 ("N08", "memory leftovers: temps only in the root folder (M401)", BR + "app/memory.py",
  "        for d in folders:\n            out[\"temps\"] += remove_leftover_temps(d)", "        out[\"temps\"] += remove_leftover_temps(self.root)", PRIV),
 ("N11", "leftover rule without the boot time: a temp written before a power cut whose process id is alive again is kept until the daily tidy (M401)", BR + "policy.py",
  " or st.st_mtime < boot\n", "\n", PRIV),
 ("N09", "install_skill refuses a folder without SKILL.md again (M406)", BR + "app/skills.py",
  "    if folder.exists() and (folder / \"SKILL.md\").exists():", "    if folder.exists():", PRIV),
 ("N10", "install_skill keeps the cut install's old clips (M406)", BR + "app/skills.py",
  "                old.unlink()\n        for old in folder.glob", "                pass\n        for old in folder.glob", PRIV),
]


def sub(path, old, new):
    t = path.read_text(encoding="utf-8")
    assert t.count(old) == 1, (path, old[:60], t.count(old))
    path.write_text(t.replace(old, new, 1), encoding="utf-8")


res = []
for m in M:
    mid, what, rel, old, new, tests = m[:6]
    extra = m[6] if len(m) > 6 else None
    if only and mid not in only:
        continue
    p = ROOT / rel
    orig = p.read_bytes()
    t0 = time.time()
    try:
        sub(p, old, new)
        if extra:
            sub(p, *extra)
        if tests == "CTEST":
            b = subprocess.run(f"nice -n 19 cmake --build {BUILD} -j2", shell=True, capture_output=True, text=True)
            if b.returncode:
                out, rc = "BUILD FAILED " + b.stdout[-400:] + b.stderr[-400:], 2
            else:
                r = subprocess.run(f"cd {BUILD} && nice -n 19 ctest 2>&1", shell=True, capture_output=True, text=True)
                out, rc = r.stdout, r.returncode
            failing = [l.strip() for l in out.splitlines() if "***Failed" in l or "(Failed)" in l][:5]
            summary = [l for l in out.splitlines() if "tests passed" in l][-1:] if out else []
        else:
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
    print(json.dumps(rec), flush=True)
if any(m[5] == "CTEST" for m in M if not only or m[0] in only):
    b = subprocess.run(f"nice -n 19 cmake --build {BUILD} -j2", shell=True, capture_output=True, text=True)
    print("restore rebuild rc", b.returncode, flush=True)
