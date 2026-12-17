#!/usr/bin/env python3
"""Fix round 3 mutations (CHECK-MIND M201-M204). usage: fix3_mut.py ROOT BUILD LOG [ID ...]
Each mutation (one or more exact edits, each pattern must occur once) is applied in ROOT, the tests run, the files
restored from memory. fw: rebuild BUILD (Release) and run the whole ctest; py: pytest -q on the named files (whole)."""
import json, os, re, subprocess, sys, time
ROOT, BUILD, LOG = sys.argv[1], sys.argv[2], sys.argv[3]
ONLY = set(sys.argv[4:])
FW = "firmware/core/src/"
VM = "brain/risha_brain/virtual_mcu/core.py"
BR = "brain/risha_brain/"
FAST = ["tests/test_revc_motion.py", "tests/test_revc_body.py", "tests/test_virtual_mcu.py",
        "tests/test_protocol_scenarios.py", "tests/test_body.py", "tests/test_codec_vectors.py",
        "tests/test_link.py", "tests/test_tools.py", "tests/test_reflex.py", "tests/test_fix_leftovers.py",
        "tests/test_fix_firmware_alignment.py"]
PRIV = ["tests/test_revc_privacy.py", "tests/test_app_session.py", "tests/test_policy.py",
        "tests/test_fix_review_app.py", "tests/test_fix_leftovers.py", "tests/test_round4_software.py",
        "tests/test_app_mcp_stdio.py"]
CALL_FW = ("        const int dir = edge_backoff_dir(v_c_ != 0 || w_c_ != 0, rising, now_rows);\n"
           "        edge_dir_last_ = 0;  // a new trip: start_reflex_sit records the direction it is given (CHECK-MIND M204)\n"
           "        stopped = abort(kSitRes, first, true);\n        start_reflex_sit(dir != 0, dir);")
INLINE_FW = "(v_c_ != 0 || w_c_ != 0) ? ((v_c_ > 0 && (rising & (kRowBow | kRowSide)) && !(now_rows & kRowStern)) ? -1 : 0) : (now_rows == kRowStern ? +1 : 0)"
SIT_REC = "  if (backoff_allowed) edge_dir_last_ = (int8_t)dir;\n"
VCALL = ("                    d = self.edge_backoff_dir(self.v_c != 0.0 or self.d_c != 0.0, rising, now_rows)\n"
         "                    self.edge_dir_last = 0       # a new trip; start_reflex_sit records what it is given (M204)\n"
         "                    stopped = self.abort(HW, first)\n                    self.start_reflex_sit(d)")
VINLINE = "((-1 if self.v_c > 0 and rising & (ROW_BOW | ROW_SIDE) and not now_rows & ROW_STERN else 0) if (self.v_c != 0.0 or self.d_c != 0.0) else (1 if now_rows == ROW_STERN else 0))"
VSIT_REC = "        if backoff_dir:\n            self.edge_dir_last = backoff_dir     # observer only, as the firmware's last_edge_backoff_dir() (M204)\n"
TIDY_NEW = ('            for raw in p.read_bytes().splitlines():\n                try:\n                    line = raw.decode("utf-8")\n'
            '                    ts = _dt.datetime.fromisoformat(json.loads(line)["ts"]).timestamp()')
TIDY_OLD = ('            for line in p.read_text(encoding="utf-8").splitlines():\n                try:\n'
            '                    ts = _dt.datetime.fromisoformat(json.loads(line)["ts"]).timestamp()')
M = [
 # ---- M204: the C++ observer now sits in start_reflex_sit
 ("R01", "fw", "observer set from edge_backoff_dir at the trip, the sit given an inline decision with no posture check (recheck-2 survivor)",
  [(FW + "safety.cpp", CALL_FW, CALL_FW.replace("edge_dir_last_ = 0;", "edge_dir_last_ = (int8_t)dir;").replace(
    "start_reflex_sit(dir != 0, dir);", "{ const int d2 = " + INLINE_FW + "; start_reflex_sit(d2 != 0, d2); }"))]),
 ("R01b", "fw", "the sit given an inline decision with no posture check, observer line as it is",
  [(FW + "safety.cpp", CALL_FW, CALL_FW.replace(
    "start_reflex_sit(dir != 0, dir);", "{ (void)dir; const int d2 = " + INLINE_FW + "; start_reflex_sit(d2 != 0, d2); }"))]),
 ("O1", "fw", "start_reflex_sit no longer records the direction it is given (observer dead)",
  [(FW + "motion.cpp", SIT_REC, "")]),
 ("N01", "fw", "edge reflex bypasses edge_backoff_dir: inline decision with no posture check (round 1 survivor, repeat)",
  [(FW + "safety.cpp", "const int dir = edge_backoff_dir(v_c_ != 0 || w_c_ != 0, rising, now_rows);",
    "const int dir = (v_c_ > 0 && (rising & (kRowBow | kRowSide)) && !(now_rows & kRowStern)) ? -1 : ((v_c_ == 0 && w_c_ == 0 && now_rows == kRowStern) ? +1 : 0);")]),
 # ---- M202: forward back-off stop on the side row
 ("R04", "fw", "layer 2 forward: the forward back-off no longer stops when the side row trips (bow only) (recheck-2 survivor)",
  [(FW + "motion.cpp", "uint8_t other = sit_.backoff_dir < 0 ? kRowStern : (uint8_t)(kRowBow | kRowSide);",
    "uint8_t other = sit_.backoff_dir < 0 ? kRowStern : (uint8_t)(kRowBow);")]),
 ("R04b", "fw", "layer 2 forward: the forward back-off stops on the side row only (bow trip ignored)",
  [(FW + "motion.cpp", "uint8_t other = sit_.backoff_dir < 0 ? kRowStern : (uint8_t)(kRowBow | kRowSide);",
    "uint8_t other = sit_.backoff_dir < 0 ? kRowStern : (uint8_t)(kRowSide);")]),
 ("R08", "py", "virtual layer 2 forward: the forward back-off no longer stops when the side row trips (recheck-2 survivor)",
  [(VM, "else (ROW_STERN, ROW_BOW | ROW_SIDE)", "else (ROW_STERN, ROW_BOW)")], FAST),
 ("R08b", "py", "virtual layer 2 forward: stops on the side row only",
  [(VM, "else (ROW_STERN, ROW_BOW | ROW_SIDE)", "else (ROW_STERN, ROW_SIDE)")], FAST),
 ("R06", "py", "virtual: R01's twin (the sit given an inline decision, observer set from the decision)",
  [(VM, VCALL, VCALL.replace("self.edge_dir_last = 0 ", "self.edge_dir_last = d ").replace(
    "self.start_reflex_sit(d)", "self.start_reflex_sit(" + VINLINE + ")"))], FAST),
 ("O2", "py", "virtual: start_reflex_sit no longer records the direction it is given",
  [(VM, VSIT_REC, "")], FAST),
 # ---- M203
 ("R09", "py", "app daily tidy never records when it ran: after the first day it tidies on every loop period (recheck-2 survivor)",
  [(BR + "app/session.py", "            return False\n        self._tidied_at = self.clock()\n        try:\n            self._memory_tidy()",
    "            return False\n        try:\n            self._memory_tidy()")], PRIV),
 ("R09b", "py", "R09 with a second, no-op edit on the audit path (equivalent to R09)",
  [(BR + "app/session.py", "            return False\n        self._tidied_at = self.clock()\n        try:\n            self._memory_tidy()",
    "            return False\n        try:\n            self._memory_tidy()"),
   (BR + "app/session.py", "            try:\n                self.policy.audit.tidy()\n            except (OSError, ValueError):       # CHECK-MIND M201: a torn line never ends the lag watch",
    "            self._tidied_at = self.clock() if False else self._tidied_at\n            try:\n                self.policy.audit.tidy()\n            except (OSError, ValueError):       # CHECK-MIND M201: a torn line never ends the lag watch")], PRIV),
 # ---- M201
 ("T1", "py", "AuditLog.tidy reads the file as text again (a torn UTF-8 line raises)",
  [(BR + "policy.py", TIDY_NEW, TIDY_OLD)], PRIV),
 ("T1b", "py", "AuditLog.tidy decodes with errors='replace' and keeps a line it cannot read whole if its ts parses",
  [(BR + "policy.py", '                    line = raw.decode("utf-8")\n', '                    line = raw.decode("utf-8", "replace")\n')], PRIV),
 ("T2", "py", "app start: the audit tidy catches OSError only",
  [(BR + "app/session.py", "            except (OSError, ValueError):       # CHECK-MIND M201: a bad file never stops the app from starting",
    "            except OSError:")], PRIV),
 ("T3", "py", "daily tidy: the audit tidy catches OSError only",
  [(BR + "app/session.py", "            except (OSError, ValueError):       # CHECK-MIND M201: a torn line never ends the lag watch",
    "            except OSError:")], PRIV),
 ("T4", "py", "daily tidy: the memory tidy catches OSError only (an error skips the audit tidy)",
  [(BR + "app/session.py", "        except (OSError, ValueError):           # CHECK-MIND M201: as at start", "        except OSError:")], PRIV),
 ("T5", "py", "lag watch: no guard around the daily tidy (any error ends the stall report)",
  [(BR + "app/session.py", "            try:\n                self.retention_tidy_if_due()\n            except Exception:  # noqa: BLE001 - CHECK-MIND M201: the stall report outlives any tidy fault\n                log.exception(\"retention tidy failed\")\n",
    "            self.retention_tidy_if_due()\n")], PRIV),
 ("T6", "py", "start(): the memory tidy catches OSError only",
  [(BR + "app/session.py", "        except (OSError, ValueError):           # CHECK-MIND M201\n", "        except OSError:\n")], PRIV),
 ("T7", "py", "stdio server start: the audit tidy catches OSError only",
  [(BR + "mcp_stdio.py", "                except (OSError, ValueError):   # CHECK-MIND M201: a bad file never stops the server's start", "                except OSError:")], PRIV),
 ("T8", "py", "stdio retention loop: catches OSError only",
  [(BR + "mcp_stdio.py", "            except (OSError, ValueError):       # CHECK-MIND M201: nor ends its daily tidy", "            except OSError:")], PRIV),
]
log = open(LOG, "a")
def run(cmd, cwd=None):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=cwd)
for m in M:
    mid, kind, desc, edits = m[:4]
    if ONLY and mid not in ONLY:
        continue
    saved, bad = {}, None
    for (r_, o_, n_) in edits:
        pp = os.path.join(ROOT, r_)
        now_s = open(pp).read(); saved.setdefault(pp, now_s)
        if now_s.count(o_) != 1:
            bad = "PATTERN COUNT %d in %s" % (now_s.count(o_), r_); break
        open(pp, "w").write(now_s.replace(o_, n_))
    if bad:
        for pp, s0 in saved.items(): open(pp, "w").write(s0)
        log.write(json.dumps({"id": mid, "verdict": bad}) + "\n"); log.flush(); continue
    t0 = time.time()
    try:
        if kind == "fw":
            b = run("nice -n 19 cmake --build %s -j2" % BUILD)
            if b.returncode:
                res = {"verdict": "BUILD FAILED", "failed": [l for l in (b.stdout + b.stderr).splitlines() if "error" in l][:3]}
            else:
                c = run("nice -n 19 ctest -j2 --timeout 600", cwd=BUILD)
                failed = re.findall(r"\d+ - (\S+) \(", c.stdout)
                s = re.search(r"\d+% tests passed, \d+ tests failed out of \d+", c.stdout)
                res = {"verdict": "CAUGHT" if failed else "SURVIVED", "failed": failed, "summary": s.group(0) if s else c.stdout[-200:]}
        else:
            c = run("nice -n 19 python3 -m pytest -q -p no:cacheprovider " + " ".join(m[4]), cwd=os.path.join(ROOT, "brain"))
            failed = re.findall(r"^FAILED (\S+)", c.stdout, re.M) + re.findall(r"^ERROR (\S+)", c.stdout, re.M)
            last = c.stdout.strip().splitlines()[-1] if c.stdout.strip() else c.stderr[-200:]
            res = {"verdict": "CAUGHT" if re.search(r"\d+ failed", last) else ("SURVIVED" if c.returncode == 0 else "ERROR rc %d" % c.returncode),
                   "failed": failed, "summary": last}
    finally:
        for pp, s0 in saved.items(): open(pp, "w").write(s0)
    res.update({"id": mid, "rule": desc, "s": round(time.time() - t0)})
    log.write(json.dumps(res) + "\n"); log.flush()
if any(m[1] == "fw" and (not ONLY or m[0] in ONLY) for m in M):
    b = run("nice -n 19 cmake --build %s -j2" % BUILD)
    log.write(json.dumps({"id": "RESTORED", "build_rc": b.returncode}) + "\n")
