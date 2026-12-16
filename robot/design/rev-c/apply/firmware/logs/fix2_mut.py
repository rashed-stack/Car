#!/usr/bin/env python3
"""CHECK-MIND fix round 2 mutations (built on the re-check's tools/recheck_mut.py). usage: recheck_mut.py ROOT BUILD LOG [ID ...]
ROOT: a private copy of robot/ with the bundles applied. Each mutation is applied, the matching tests run, the
file restored (from an in-memory copy). fw: rebuild BUILD and run the whole ctest; py: pytest -q on the listed files
from brain/ (whole files, no -x, so every failing test is named)."""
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
MOT = ["tests/test_revc_motion.py", "tests/test_virtual_mcu.py", "tests/test_fix_firmware_alignment.py"]
M = [
 # ---- M102: the C++ reflex bypasses edge_backoff_dir (the re-check's N01), and the earlier TALL ones
 ("N01", "fw", FW + "safety.cpp", "edge reflex bypasses edge_backoff_dir: inline decision with no posture check",
  "const int dir = edge_backoff_dir(v_c_ != 0 || w_c_ != 0, rising, now_rows);",
  "const int dir = (v_c_ > 0 && (rising & (kRowBow | kRowSide)) && !(now_rows & kRowStern)) ? -1 : ((v_c_ == 0 && w_c_ == 0 && now_rows == kRowStern) ? +1 : 0);"),
 ("F16", "fw", FW + "safety.cpp", "back-off decided in any posture but SIT (edge_backoff_dir)",
  "  if (posture_ != posture::STAND) return 0;\n", "  if (posture_ == posture::SIT) return 0;\n"),
 ("F17", "fw", FW + "motion.cpp", "TALL back-off figure from STAND",
  "    case posture::TALL: v = lim::rules::backoff_tall_mm; if (b[2] < v) v = b[2]; break;",
  "    case posture::TALL: v = lim::rules::backoff_stand_mm; break;"),
 # ---- M103: no back-off toward a row with no floor, each layer alone, both directions
 ("N03", "fw", FW + "safety.cpp", "layer 1: moving bow trip backs off even with the stern row off the floor",
  "  if (moving) return (v_c_ > 0 && (rising & (kRowBow | kRowSide)) && !(now_rows & kRowStern)) ? -1 : 0;",
  "  if (moving) return (v_c_ > 0 && (rising & (kRowBow | kRowSide))) ? -1 : 0;"),
 ("N04", "fw", FW + "safety.cpp", "layer 1: parked stern trip drives forward even with the bow row off too",
  "  if (now_rows == kRowStern) return +1;", "  if (now_rows & kRowStern) return +1;"),
 ("L2R", "fw", FW + "motion.cpp", "layer 2, reverse: the back-off no longer stops when the stern row trips",
  "uint8_t other = sit_.backoff_dir < 0 ? kRowStern : (uint8_t)(kRowBow | kRowSide);",
  "uint8_t other = sit_.backoff_dir < 0 ? (uint8_t)0 : (uint8_t)(kRowBow | kRowSide);"),
 ("L2F", "fw", FW + "motion.cpp", "layer 2, forward: the back-off no longer stops when the bow or side row trips",
  "uint8_t other = sit_.backoff_dir < 0 ? kRowStern : (uint8_t)(kRowBow | kRowSide);",
  "uint8_t other = sit_.backoff_dir < 0 ? kRowStern : (uint8_t)0;"),
 ("N03b", "fw", FW + "safety.cpp", "N03 plus layer 2 reverse removed",
  "  if (moving) return (v_c_ > 0 && (rising & (kRowBow | kRowSide)) && !(now_rows & kRowStern)) ? -1 : 0;",
  "  if (moving) return (v_c_ > 0 && (rising & (kRowBow | kRowSide))) ? -1 : 0;",
  [(FW + "motion.cpp", "if (!(cliff_row_bits_ & trig_row) || (cliff_row_bits_ & other)) rem = 0;", "if (!(cliff_row_bits_ & trig_row) || (other & 0)) rem = 0;")]),
 ("N04b", "fw", FW + "safety.cpp", "N04 plus layer 2 removed",
  "  if (now_rows == kRowStern) return +1;", "  if (now_rows & kRowStern) return +1;",
  [(FW + "motion.cpp", "if (!(cliff_row_bits_ & trig_row) || (cliff_row_bits_ & other)) rem = 0;", "if (!(cliff_row_bits_ & trig_row) || (other & 0)) rem = 0;")]),
 ("OBS", "fw", FW + "safety.cpp", "the observer never set (shows the new tests read a live value)",
  "        edge_dir_last_ = (int8_t)dir;\n", ""),
 # ---- the virtual controller twins
 ("N06", "py", VM, "virtual edge reflex bypasses edge_backoff_dir: inline decision with no posture check",
  "d = self.edge_backoff_dir(self.v_c != 0.0 or self.d_c != 0.0, rising, now_rows)",
  "d = (-1 if self.v_c > 0 and rising & (ROW_BOW | ROW_SIDE) and not now_rows & ROW_STERN else 0) if (self.v_c != 0.0 or self.d_c != 0.0) else (1 if now_rows == ROW_STERN else 0)", MOT),
 ("V10", "py", VM, "back-off decided in any posture but SIT (edge_backoff_dir)",
  "        if self.posture != PO[\"STAND\"]:\n            return 0\n        if moving:",
  "        if self.posture == PO[\"SIT\"]:\n            return 0\n        if moving:", MOT),
 ("N07", "py", VM, "layer 1: moving bow trip backs off even with the stern row off the floor",
  "            return -1 if self.v_c > 0 and rising & (ROW_BOW | ROW_SIDE) and not now_rows & ROW_STERN else 0",
  "            return -1 if self.v_c > 0 and rising & (ROW_BOW | ROW_SIDE) else 0", MOT),
 ("N04py", "py", VM, "layer 1: parked stern trip drives forward even with the bow row off too",
  "        if now_rows == ROW_STERN:\n            return 1", "        if now_rows & ROW_STERN:\n            return 1", MOT),
 ("P2R", "py", VM, "layer 2, reverse: the virtual back-off no longer stops when the stern row trips",
  "trig, other = (ROW_BOW | ROW_SIDE, ROW_STERN) if rs.backoff_dir < 0 else (ROW_STERN, ROW_BOW | ROW_SIDE)",
  "trig, other = (ROW_BOW | ROW_SIDE, 0) if rs.backoff_dir < 0 else (ROW_STERN, ROW_BOW | ROW_SIDE)", MOT),
 ("P2F", "py", VM, "layer 2, forward: the virtual back-off no longer stops when the bow or side row trips",
  "trig, other = (ROW_BOW | ROW_SIDE, ROW_STERN) if rs.backoff_dir < 0 else (ROW_STERN, ROW_BOW | ROW_SIDE)",
  "trig, other = (ROW_BOW | ROW_SIDE, ROW_STERN) if rs.backoff_dir < 0 else (ROW_STERN, 0)", MOT),
 ("N07b", "py", VM, "N07 plus the virtual back-off's stop on the other row removed", None, None, MOT),
 # ---- M104: the retention figures once a day while running
 ("D1", "py", BR + "app/session.py", "the app's lag watch no longer applies the retention figures",
  "            self.retention_tidy_if_due()\n", "", PRIV),
 ("D2", "py", BR + "mcp_stdio.py", "the stdio server no longer starts its retention loop",
  "                self._tidy_task = asyncio.create_task(self._retention_loop(audit))\n", "", PRIV),
 ("D3", "py", BR + "policy.py", "AuditLog.tidy_if_due never due",
  "        if self._clock() - self.tidied_at < period_s:\n            return None", "        if True:\n            return None", PRIV),
 ("D4", "py", BR + "app/session.py", "the app's daily tidy skips the audit log",
  "        if self.policy.audit.path is not None:\n            try:\n                self.policy.audit.tidy()",
  "        if False:\n            try:\n                self.policy.audit.tidy()", PRIV),
 ("D5", "py", BR + "app/session.py", "the app's daily tidy skips the journal and messages",
  "        try:\n            self._memory_tidy()\n        except OSError:\n            log.exception(\"memory tidy failed\")\n        if self.policy.audit.path",
  "        if self.policy.audit.path", PRIV),
 ("D6", "py", BR + "app/session.py", "the app's daily check runs every 100 days instead of every day",
  "        if self.clock() - self._tidied_at < period_s:\n            return False", "        if self.clock() - self._tidied_at < 100 * period_s:\n            return False", PRIV),
]

EXTRA = {"N07b": [(VM, "            return -1 if self.v_c > 0 and rising & (ROW_BOW | ROW_SIDE) and not now_rows & ROW_STERN else 0",
                     "            return -1 if self.v_c > 0 and rising & (ROW_BOW | ROW_SIDE) else 0"),
                    (VM, "            if not self.cliff_rows & trig or self.cliff_rows & other:", "            if not self.cliff_rows & trig:")]}
log = open(LOG, "a")
def run(cmd, cwd=None):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=cwd)
for m in M:
    mid, kind, rel, desc, old, new = m[:6]
    if ONLY and mid not in ONLY:
        continue
    edits = ([(rel, old, new)] if old is not None else []) + (list(m[6]) if kind == "fw" and len(m) > 6 else []) \
        + (EXTRA.get(mid, []) if kind == "py" else [])
    saved, bad = {}, None
    for (r_, o_, n_) in edits:
        pp = os.path.join(ROOT, r_); cur = saved.get(pp) or open(pp).read()
        saved.setdefault(pp, cur); now_s = open(pp).read()
        if now_s.count(o_) != 1:
            bad = "PATTERN COUNT %d in %s" % (now_s.count(o_), r_); break
        open(pp, "w").write(now_s.replace(o_, n_))
    if bad:
        for pp, s0 in saved.items(): open(pp, "w").write(s0)
        log.write(json.dumps({"id": mid, "verdict": bad}) + "\n"); log.flush(); continue
    p, src = None, None; t0 = time.time()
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
            c = run("nice -n 19 python3 -m pytest -q -p no:cacheprovider " + " ".join(m[6]), cwd=os.path.join(ROOT, "brain"))
            failed = re.findall(r"^FAILED (\S+)", c.stdout, re.M) + re.findall(r"^ERROR (\S+)", c.stdout, re.M)
            last = c.stdout.strip().splitlines()[-1] if c.stdout.strip() else c.stderr[-200:]
            res = {"verdict": "CAUGHT" if re.search(r"\d+ failed", last) else ("SURVIVED" if c.returncode == 0 else "ERROR rc %d" % c.returncode),
                   "failed": failed, "summary": last}
    finally:
        for pp, s0 in saved.items(): open(pp, "w").write(s0)
    res.update({"id": mid, "rule": desc, "file": rel, "s": round(time.time() - t0)})
    log.write(json.dumps(res) + "\n"); log.flush()
if any(m[1] == "fw" and (not ONLY or m[0] in ONLY) for m in M):
    b = run("nice -n 19 cmake --build %s -j2" % BUILD)
    log.write(json.dumps({"id": "RESTORED", "build_rc": b.returncode}) + "\n")
