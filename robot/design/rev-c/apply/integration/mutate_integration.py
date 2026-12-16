#!/usr/bin/env python3
"""Rule-removal table for the revision C integration work (integration VERIFICATION.md section C.4).

For each rule: remove it in a COPY of the robot folder, run the named test, record whether it fails, restore it.
The tree given is only read. Entries marked "diff" run one differential scenario on both controllers (they need
RISHA_MCU_HOST, the C++ host build) and count as caught when the scenario does not agree.

usage: python3 mutate_integration.py ROBOT_DIR WORK_DIR [N ...]
  ROBOT_DIR  the robot/ folder with the revision C install done
  WORK_DIR   an empty scratch folder; WORK_DIR/mutation.log gets one line per rule
  N          run only these entries (1-based); default: all
Expected: every line says CAUGHT and the unmutated runs (line 0) say PASS.
"""
import os, shutil, subprocess, sys

if len(sys.argv) < 3:
    sys.exit(__doc__)
ROBOT, W = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
only = [int(x) for x in sys.argv[3:]]
R = os.path.join(W, "robot")
if not os.path.isdir(R):
    os.makedirs(W, exist_ok=True)
    shutil.copytree(ROBOT, R, symlinks=True, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))

T = "integration/tests/test_revc_integration.py::"
RF = "integration/tests/test_review_fixes.py::"
CF_TOOL = 'make_collision_free.py'
M = [
 # (work item, rule, file, old, new, how: ("pytest", nodeid) or ("diff", scenario))
 ("1", "collision_free.json is the tool output of the revision C gap map", "integration/collision_free.json",
  '"H2_max_cdeg": 2900', '"H2_max_cdeg": 3300',
  ("pytest", T + "test_collision_free_json_is_the_tool_output_of_the_stored_revision_c_gap_map")),
 ("1", "the band stops at the first degree under the minimum gap", "integration/tools/make_collision_free.py",
  'worst[h2][0] >= f["min_gap_mm"]', 'worst[h2][0] >= 0',
  ("pytest", T + "test_make_collision_free_stops_at_the_first_degree_under_the_minimum_gap")),
 ("2", "head_pitch: a collision_free.json of another revision is a FAIL", "integration/tools/cross_check.py",
  "    if not spec_rev.startswith(cf_rev):\n        # the range was measured",
  "    if False:\n        # the range was measured",
  ("pytest", RF + "test_cross_head_pitch_refuses_a_collision_free_file_of_another_revision")),
 ("2, 5", "ext checksum covers 100 % of must_also_cover", "integration/tools/cross_check.py",
  "    if gaps:\n", "    if False:\n",
  ("pytest", T + "test_ext_crc_coverage_is_100_percent_and_fails_on_a_figure_left_out")),
 ("3", "the e2e run uses collision_free.json only at the spec's revision", "integration/e2e/run_e2e_revb.py",
  "    if not spec_rev.startswith(rev):\n", "    if False:\n",
  ("pytest", RF + "test_e2e_uses_collision_free_only_for_the_spec_revision")),
 ("4", "budget = detection 100 + sit total 1300 = 1400 ms", "integration/tools/brain_lost.py",
  'int(lim["motion"]["heartbeat_lost_ms"]) + int(spec_budget()["total"])', 'int(spec_budget()["deadline"])',
  ("pytest", T + "test_brain_lost_budget_is_detection_plus_the_spec_sit_total")),
 ("4", "warning above 1,400 ms", "integration/tools/brain_lost.py",
  "    if over_budget:\n", "    if False:\n",
  ("pytest", T + "test_brain_lost_warns_above_the_budget_and_fails_with_budget")),
 ("4", "arcs at the arc cap (30 deg/s)", "integration/tools/brain_lost.py",
  'yaw = ru["arc_yaw_dps"]', 'yaw = mo["yaw_rate_dps"]',
  ("pytest", T + "test_brain_lost_turn_runs_arcs_and_spins_at_the_revision_c_caps")),
 ("4", "drives standing, not tall", "integration/tools/brain_lost.py",
  'pose = "tall" if case == "tall" else "stand"', 'pose = "tall"',
  ("pytest", T + "test_brain_lost_drives_standing_not_tall")),
 ("7", "guest house controls: the guest switch starts off", "integration/tools/cross_check.py",
  "    if default is not False:\n", "    if False:\n",
  ("pytest", T + "test_guest_house_controls_fail_when_the_switch_starts_on")),
 ("7", "confirm question: no persona text promises a spoken yes", "integration/tools/cross_check.py",
  "promised = [i for i in spoken", "promised = [i for i in []",
  ("pytest", T + "test_confirm_question_fails_on_a_persona_text_that_promises_a_spoken_yes")),
 ("7", "guest memory: exactly leave_message and forget_me", "integration/tools/cross_check.py",
  "    if got_allowed != want_allowed or", "    if False and",
  ("pytest", T + "test_guest_memory_allows_exactly_two_calls")),
 ("6", "Q24 cliff stop: back-off 20 mm standing (virtual controller)", "brain/risha_brain/virtual_mcu/core.py",
  'PO["STAND"]: self.R["backoff_stand_mm"]', 'PO["STAND"]: self.R["backoff_sit_mm"]',
  ("diff", "c_q24_cliff_stop_with_backoff")),
 ("6", "Q24 slope mode off after 500 ms under 1.5 deg (virtual controller)", "brain/risha_brain/virtual_mcu/core.py",
  'self.now - self.slope_under_since >= self.R["slope_mode_off_persist_ms"]',
  'self.now - self.slope_under_since >= self.R["slope_mode_off_persist_ms"] + 100',
  ("diff", "c_q24_slope_mode_on_and_off")),
 ("6", "Q24 stall on N1 after stall_ms at the cap (virtual controller)", "brain/risha_brain/virtual_mcu/core.py",
  'if self._p_stall[j].update(stuck, now, self.J[j]["stall_ms"]):',
  'if self._p_stall[j].update(stuck, now, 3 * self.J[j]["stall_ms"]):',
  ("diff", "c_q24_stall_n1_at_the_cap")),
 ("6", "wheel hold while the hips move (virtual controller; CHECK-MIND M2)", "brain/risha_brain/virtual_mcu/core.py",
  "        if self.rsit is not None and self.rsit.phase == \"hips\":\n            return True\n        pm = self._owner(6)",
  "        return False\n        pm = self._owner(6)",
  ("diff", "c_hip_move_with_the_wheels_commanded")),
]


def run(how):
    env = dict(os.environ)
    if how[0] == "pytest":
        cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", how[1]]
        p = subprocess.run(cmd, cwd=R, env=env, capture_output=True, text=True, timeout=900)
        tail = (p.stdout.strip().splitlines() or [""])[-1]
        return p.returncode == 0, tail
    cmd = [sys.executable, "diff/run_diff.py", how[1], "--out", os.path.join(W, "diffout")]
    p = subprocess.run(cmd, cwd=os.path.join(R, "integration"), env=env, capture_output=True, text=True, timeout=900)
    line = [l for l in p.stdout.splitlines() if l.startswith(how[1])]
    tail = line[0].strip() if line else (p.stdout.strip().splitlines() or [""])[-1]
    return p.returncode == 0 and bool(line) and " agree" in line[0], tail


log = open(os.path.join(W, "mutation.log"), "a")
def out(s):
    print(s, flush=True)
    log.write(s + "\n")
    log.flush()


for n, (item, rule, f, old, new, how) in enumerate(M, 1):
    if only and n not in only:
        continue
    path = os.path.join(R, f)
    src = open(path).read()
    if src.count(old) != 1:
        out(f"M{n} [{item}] {rule}: ANCHOR NOT FOUND ONCE ({src.count(old)}) in {f}")
        continue
    ok0, t0 = run(how)
    open(path, "w").write(src.replace(old, new))
    try:
        ok1, t1 = run(how)
    finally:
        open(path, "w").write(src)
    verdict = "CAUGHT" if ok0 and not ok1 else ("NOT CAUGHT" if ok1 else "BASE FAILS")
    out(f"M{n} [{item}] {rule} | {f} | {how[1]} | unmutated: {'PASS' if ok0 else 'FAIL'} ({t0}) | "
        f"mutated: {'PASS' if ok1 else 'FAIL'} ({t1}) | {verdict}")
