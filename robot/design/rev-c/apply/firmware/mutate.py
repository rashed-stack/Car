#!/usr/bin/env python3
"""Rule-removal table for the revision C firmware (VERIFICATION.md section C.3).

For each safety rule: remove it in a COPY of firmware/ (plus protocol/ and design/spec.json, which the build
reads), rebuild, run the full ctest suite, record which tests fail, restore it. The tree given is only read.

usage: python3 mutate.py ROBOT_DIR WORK_DIR [N ...]
  ROBOT_DIR  the robot/ folder with the revision C firmware installed
  WORK_DIR   an empty scratch folder; WORK_DIR/mutation.log gets one line per rule
  N          run only these entries (1-based); default: all
About 40 to 80 s per entry after a first full build of a few minutes (Release, ASan + UBSan).
Expected: every line names at least one failing test. (Before the CHECK-MIND fix round, M25 and M32 survived
because another layer of the same limit still held; each layer now has its own test,
revc_no_backoff_in_tall_each_layer. Round 2 added M38 to M42, one layer each of the two edge rules; round 3
added M43, the forward back-off's stop on the side row, and M44, the sit given another decision than
edge_backoff_dir's; round 4 added M45 and M46, the observer's two details (CHECK-MIND M304); round 4.1 added M47, the observer's
reverse decision (CHECK-MIND M405).)
"""
import os, re, shutil, subprocess, sys, time

if len(sys.argv) < 3:
    sys.exit(__doc__)
ROBOT, W = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
only = sys.argv[3:]
F = os.path.join(W, "robot", "firmware")
B = os.path.join(W, "build")
if not os.path.isdir(F):
    os.makedirs(os.path.join(W, "robot", "design"))
    for d in ("firmware", "protocol"):
        shutil.copytree(os.path.join(ROBOT, d), os.path.join(W, "robot", d),
                        ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    shutil.copy(os.path.join(ROBOT, "design", "spec.json"), os.path.join(W, "robot", "design", "spec.json"))

M = [
 ("G4 single loop gap above max_single_gap_ms latches INTERNAL", "core/src/controller.cpp",
  "gap > kMaxSingleGapMs;", "gap > kMaxSingleGapMs + 100;"),
 ("Q1 20-tick window above its sum latches INTERNAL", "core/src/controller.cpp",
  "late_sum_ > kLateWindowSumMs;", "late_sum_ > kLateWindowSumMs + 1000;"),
 ("cliff reads on the 10 ms time base", "core/include/risha/cliff_schedule.h",
  "next_mark_ += passed * kCliffReadPeriodMs;", "next_mark_ += passed * kCliffReadPeriodMs + kCliffReadPeriodMs;"),
 ("side row trips (CLIFF_SIDE)", "core/src/safety.cpp",
  "    if (meets & 0x30) rows |= kRowSide;\n", ""),
 ("stale cliff reading counts as no floor", "core/src/safety.cpp",
  "        stale |= (uint8_t)(1u << s);\n        meets |= (uint8_t)(1u << s);", "        stale |= (uint8_t)(1u << s);"),
 ("reverse refused unless a retrace (ERR_REVERSE_NOT_RETRACE)", "core/src/controller.cpp",
  "if (refuse) return reply(result::ERR_REVERSE_NOT_RETRACE, (uint16_t)allow);", "(void)refuse;"),
 ("retrace allowance at most 200 mm", "core/src/safety.cpp",
  "if (retrace_mm_ > (float)lim::rules::retrace_allowance_max_mm) retrace_mm_ = (float)lim::rules::retrace_allowance_max_mm;", ""),
 ("retrace allowance cleared off heading (3 deg) or on slip", "core/src/safety.cpp",
  "if (iabs(dh_imu - dh_odo) > lim::rules::retrace_slip_cdeg || iabs(dh_imu) > lim::rules::retrace_heading_tol_cdeg) {",
  "if (iabs(dh_imu - dh_odo) > 100 * lim::rules::retrace_slip_cdeg || iabs(dh_imu) > 100 * lim::rules::retrace_heading_tol_cdeg) {"),
 ("reverse run ends at the allowance (RETRACE_LIMIT)", "core/src/motion.cpp",
  "retrace_mm_ <= stop_mm)", "retrace_mm_ < -1.0f && stop_mm > 0)"),
 ("arc limiter 30 deg/s", "core/src/motion.cpp",
  "(float)lim::rules::arc_yaw_dps", "(float)lim::k_yaw_rate_dps", "all"),
 ("WHEEL_* only in STAND (TALL refused)", "core/src/controller.cpp",
  "if (req.posture == 1 && (posture_ > posture::TALL || !((lim::rules::travel_posture_mask >> posture_) & 1)))",
  "if (req.posture == 1 && (posture_ > posture::TALL))"),
 ("slope mode on at the first 2.0 deg reading", "core/src/safety.cpp",
  ">= (uint32_t)lim::rules::slope_mode_on_persist_ms) {", ">= (uint32_t)lim::rules::slope_mode_on_persist_ms + 100) {"),
 ("slope mode off only after 500 ms under 1.5 deg", "core/src/safety.cpp",
  "if (under && now_ - slope_under_since_ >= (uint32_t)lim::rules::slope_mode_off_persist_ms) {", "if (under) {"),
 ("slope mode speed cap 120 mm/s", "core/src/motion.cpp",
  "if (slope_mode_ && c > (float)lim::rules::slope_mode_speed_mm_s) c = (float)lim::rules::slope_mode_speed_mm_s;", ""),
 ("slope mode spin cap 30 deg/s", "core/src/motion.cpp",
  "float c = (float)(slope_mode_ ? lim::rules::slope_mode_spin_dps : lim::k_yaw_rate_dps);", "float c = (float)lim::k_yaw_rate_dps;"),
 ("slope mode brake 1.8 m/s2", "core/src/motion.cpp",
  "return (float)(slope_mode_ ? lim::rules::slope_mode_brake_mm_s2 : lim::k_wheel_brake_mm_s2);", "return (float)lim::k_wheel_brake_mm_s2;"),
 ("slope mode refuses TALL", "core/src/controller.cpp",
  "if (id == ID_POSTURE && slope_mode_ && pos.pose", "if (id == ID_POSTURE && slope_mode_ && pos.pose == 255 && pos.pose"),
 ("slope mode lowers TALL to STAND", "core/src/safety.cpp",
  "(posture_ == posture::TALL || rising_tall)) {", "(rising_tall && posture_ == 255)) {"),
 ("wheels wait 200 ms of a valid slope figure (settle)", "core/src/controller.cpp",
  "(!settle_imu_ok_ || now_ - settle_t0_ < (uint32_t)lim::rules::wheel_start_settle_ms);",
  "(settle_t0_ == 0xFFFFFFFFu && (!settle_imu_ok_ || now_ - settle_t0_ < (uint32_t)lim::rules::wheel_start_settle_ms));"),
 ("wheel hold during every hip move", "core/src/motion.cpp",
  "float tv = -kRadius * (hip_vel_ + pitch_rate_) / 100.0f * kDegToRad;", "float tv = 0.0f * kRadius * (hip_vel_ + pitch_rate_);"),
 ("hips wait for the wheels to stop", "core/src/motion.cpp",
  "          if (v_c_ != 0 || w_c_ != 0) {\n            if (wmode_ != WheelMode::Brake) brake(StopKind::Planned);",
  "          if (v_c_ == 12345.0f && (v_c_ != 0 || w_c_ != 0)) {\n            if (wmode_ != WheelMode::Brake) brake(StopKind::Planned);"),
 ("back-off in reverse only inside the retrace allowance", "core/src/motion.cpp",
  "if (allow > 0) return (uint16_t)(v < allow ? v : allow);", "if (allow > 0) return (uint16_t)v;"),
 ("back-off after a side-row stop too (bow or side row)", "core/src/motion.cpp",
  "uint8_t trig_row = sit_.backoff_dir < 0 ? (uint8_t)(kRowBow | kRowSide) : kRowStern;",
  "uint8_t trig_row = sit_.backoff_dir < 0 ? kRowBow : kRowStern;"),
 ("parked bow trip: no back-off (bench gate shut)", "core/src/safety.cpp",
  # anchor follows the code since edge_backoff_dir (it was "} else if (...) {"; CHECK-MIND round 3 found it stale)
  "  if (now_rows == kRowBow && lim::rules::backoff_no_allowance_enabled) return -1;",
  "  if (now_rows == kRowBow) return -1;"),
 ("wheels move by themselves only standing (tall: held)", "core/src/safety.cpp",
  "  if (posture_ != posture::STAND) return 0;\n", "  if (posture_ != posture::STAND && posture_ != posture::TALL) return 0;\n"),
 ("knock behind the bench gate", "core/src/controller.cpp",
  "if (id == ID_KNOCK && !(lim::rules::knock_enabled || cfg_.host_build ||", "if (id == ID_KNOCK && !(true || cfg_.host_build ||"),
 ("Q2 sit-done bound (no progress 500 ms / give up 10 s)", "core/src/motion.cpp",
  "const bool give_up = past && (now_ - sit_.prog_t >= kSitNoProgressMs || limp_[HL] || limp_[HR] ||\n                                    expired(now_, sit_.planned + kSitGiveUpMs));",
  "const bool give_up = past && (now_ - sit_.prog_t >= 100 * kSitNoProgressMs || limp_[HL] || limp_[HR] ||\n                                    expired(now_, sit_.planned + 100 * kSitGiveUpMs));"),
 ("Q8 stop sense normally closed", "core/include/risha/stop_sense.h",
  "constexpr bool stop_pressed_level(bool normally_closed) { return normally_closed; }",
  "constexpr bool stop_pressed_level(bool normally_closed) { return !normally_closed; }"),
 ("Q12 never-answering hip/hub faults at the grace end", "core/src/safety.cpp",
  "if (k >= 6 && k < 10 && !me_answered_[k - 6]) silent_since_[k] = now_ - (uint32_t)lim::k_servo_silent_fault_ms;", ""),
 ("Q22 limits_ext_crc32 over the LIMITS_EXT values", "core/src/controller.cpp",
  "e = crc32(le, 4, e);", "e = crc32(le, 3, e);"),
 ("Q24 SIM_STATUS every 10 ms", "core/src/controller.cpp",
  "now_ - last_sim_status_tx_ >= 10u", "now_ - last_sim_status_tx_ >= 20u"),
 ("tall: no back-off (STAND-only rule and the tall figure 0 both removed)", "core/src/safety.cpp",
  "  if (posture_ != posture::STAND) return 0;\n", "  if (posture_ != posture::STAND && posture_ != posture::TALL) return 0;\n",
  None, ("core/src/motion.cpp", "case posture::TALL: v = lim::rules::backoff_tall_mm;", "case posture::TALL: v = lim::rules::backoff_stand_mm;")),
 ("tall: no back-off, all three layers removed", "core/src/safety.cpp",
  "  if (posture_ != posture::STAND) return 0;\n", "  if (posture_ != posture::STAND && posture_ != posture::TALL) return 0;\n",
  None, ("core/src/motion.cpp", "case posture::TALL: v = lim::rules::backoff_tall_mm;", "case posture::TALL: v = lim::rules::backoff_stand_mm;"),
  ("core/include/risha/controller.h", "(uint16_t)lim::rules::backoff_tall_mm", "(uint16_t)lim::rules::backoff_stand_mm")),
 ("Q21 brain lost: heartbeat_lost_ms then the reflex sit", "core/src/controller.cpp",
  "now_ - last_hb_ >= (uint32_t)lim::k_heartbeat_lost_ms", "now_ - last_hb_ >= (uint32_t)lim::k_heartbeat_lost_ms + 400"),
 # CHECK-MIND fix round 1 (M1, M3, M5): one rule per entry, each with its own test
 ("tall: back-off figure from STAND alone (motion.cpp; check mutation F17)", "core/src/motion.cpp",
  "    case posture::TALL: v = lim::rules::backoff_tall_mm; if (b[2] < v) v = b[2]; break;",
  "    case posture::TALL: v = lim::rules::backoff_stand_mm; break;"),
 ("WHEEL_MOVE waits the wheel start settle (check mutation F24)", "core/src/motion.cpp",
  "        if (settling()) { ramp_wheels(0, 0, brake_r); break; }\n        m.started = true;\n      }\n      if (m.phase == 0) {",
  "        m.started = true;\n      }\n      if (m.phase == 0) {"),
 ("a wheel hold braking out under a new drive is the posture's, not travel (M5)", "core/src/motion.cpp",
  "  else if ((wmode_ == WheelMode::Move || wmode_ == WheelMode::Vel) && !(comp_out_ && settling())) comp_out_ = false;",
  "  else if (wmode_ == WheelMode::Move || wmode_ == WheelMode::Vel) comp_out_ = false;"),
 # CHECK-MIND round 2 (M102, M103): each layer of the two edge rules alone, through the whole chain
 ("edge reflex asks edge_backoff_dir (the decision inline, no posture check; check N01)", "core/src/safety.cpp",
  "const int dir = edge_backoff_dir(v_c_ != 0 || w_c_ != 0, rising, now_rows);",
  "const int dir = (v_c_ > 0 && (rising & (kRowBow | kRowSide)) && !(now_rows & kRowStern)) ? -1 : "
  "((v_c_ == 0 && w_c_ == 0 && now_rows == kRowStern) ? +1 : 0);"),
 ("no reverse back-off with the stern row off, layer 1 (check N03)", "core/src/safety.cpp",
  "  if (moving) return (v_c_ > 0 && (rising & (kRowBow | kRowSide)) && !(now_rows & kRowStern)) ? -1 : 0;",
  "  if (moving) return (v_c_ > 0 && (rising & (kRowBow | kRowSide))) ? -1 : 0;"),
 ("no forward back-off with the bow or side row off, layer 1 (check N04)", "core/src/safety.cpp",
  "  if (now_rows == kRowStern) return +1;", "  if (now_rows & kRowStern) return +1;"),
 ("reverse back-off stops when the stern row trips, layer 2", "core/src/motion.cpp",
  "uint8_t other = sit_.backoff_dir < 0 ? kRowStern : (uint8_t)(kRowBow | kRowSide);",
  "uint8_t other = sit_.backoff_dir < 0 ? (uint8_t)0 : (uint8_t)(kRowBow | kRowSide);"),
 ("forward back-off stops when the bow or side row trips, layer 2", "core/src/motion.cpp",
  "uint8_t other = sit_.backoff_dir < 0 ? kRowStern : (uint8_t)(kRowBow | kRowSide);",
  "uint8_t other = sit_.backoff_dir < 0 ? kRowStern : (uint8_t)0;"),
 # CHECK-MIND round 3 (M202, M204)
 ("forward back-off stops when a side sensor trips, layer 2 (check R04)", "core/src/motion.cpp",
  "uint8_t other = sit_.backoff_dir < 0 ? kRowStern : (uint8_t)(kRowBow | kRowSide);",
  "uint8_t other = sit_.backoff_dir < 0 ? kRowStern : (uint8_t)(kRowBow);"),
 ("the sit is given edge_backoff_dir's decision (an inline one without the posture check, observer set from the "
  "decision; check R01)", "core/src/safety.cpp",
  "        edge_dir_last_ = 0;  // a new trip: start_reflex_sit records the direction it is given (CHECK-MIND M204)\n"
  "        stopped = abort(kSitRes, first, true);\n        start_reflex_sit(dir != 0, dir);",
  "        edge_dir_last_ = (int8_t)dir;\n        stopped = abort(kSitRes, first, true);\n"
  "        { const int d2 = (v_c_ != 0 || w_c_ != 0) ? ((v_c_ > 0 && (rising & (kRowBow | kRowSide)) && "
  "!(now_rows & kRowStern)) ? -1 : 0) : (now_rows == kRowStern ? +1 : 0); start_reflex_sit(d2 != 0, d2); }"),
 # CHECK-MIND round 4 (M304): the observer last_edge_backoff_dir() (a test aid; it moves nothing)
 ("M304 the reflex clears the observer at each new trip (checker's S11)", "core/src/safety.cpp",
  "        edge_dir_last_ = 0;  // a new trip: start_reflex_sit records the direction it is given (CHECK-MIND M204)\n", ""),
 ("M304 the observer is recorded before the early return while held", "core/src/motion.cpp",
  "  if (held_) { if (!lower_only) sit_.pending = true; return; }",
  "  if (held_) { if (!lower_only) sit_.pending = true; edge_dir_last_ = 0; return; }"),
 # round 4.1 (CHECK-MIND M405, the re-check's F01): the observer records the reverse decision too
 ("M405 the observer records only forward decisions", "core/src/motion.cpp",
  "  if (backoff_allowed) edge_dir_last_ = (int8_t)dir;", "  if (backoff_allowed && dir > 0) edge_dir_last_ = (int8_t)dir;"),
]

log = open(os.path.join(W, "mutation.log"), "a")


def run(cmd, **kw):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, **kw)


if not os.path.isdir(B):
    os.makedirs(B)
    r = run("nice -n 19 cmake -S %s -B %s -DCMAKE_BUILD_TYPE=Release -DRISHA_SANITIZE=ON" % (F, B))
    assert r.returncode == 0, r.stdout + r.stderr
for i, mu in enumerate(M):
    name, rel, old, new = mu[:4]
    if only and str(i + 1) not in only:
        continue
    path = os.path.join(F, rel)
    src = open(path).read()
    n = src.count(old)
    if n == 0 or (n > 1 and (len(mu) < 5 or mu[4] != "all")):
        log.write("M%02d %s: PATTERN COUNT %d\n" % (i + 1, name, n)); log.flush(); continue
    saved = [(path, src)]
    open(path, "w").write(src.replace(old, new))
    for extra in mu[5:]:
        p2 = os.path.join(F, extra[0]); s2 = open(p2).read()
        assert s2.count(extra[1]) == 1, extra
        saved.append((p2, s2))
        open(p2, "w").write(s2.replace(extra[1], extra[2]))
    t0 = time.time()
    try:
        b = run("nice -n 19 cmake --build %s -j1" % B)
        if b.returncode != 0:
            res = "BUILD FAILED: " + " ".join(l for l in (b.stdout + b.stderr).splitlines() if "error" in l)[:300]
        else:
            c = run("nice -n 19 ctest -j1 --timeout 600", cwd=B)
            failed = re.findall(r"\d+ - (\S+) \(", c.stdout)
            m = re.search(r"(\d+) tests failed out of (\d+)", c.stdout)
            res = "%s failed: %s" % (m.group(0) if m else "?", ", ".join(failed) if failed else "NONE")
    finally:
        for p, s in saved:
            open(p, "w").write(s)
    log.write("M%02d %s | %s | %s (%.0f s)\n" % (i + 1, name, rel, res, time.time() - t0)); log.flush()
b = run("nice -n 19 cmake --build %s -j1" % B)
c = run("nice -n 19 ctest -j1 --timeout 600", cwd=B)
m = re.search(r"(\d+)% tests passed, (\d+) tests failed out of (\d+)", c.stdout)
log.write("RESTORED: build %d, %s\n" % (b.returncode, m.group(0) if m else c.stdout[-300:])); log.flush()
