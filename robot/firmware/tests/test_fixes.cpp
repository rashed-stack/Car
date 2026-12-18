// Tests added for the review of the firmware (robot/review/mind P-findings.md and S-findings.md S2).
// Each test names the finding it covers. Every one fails on the firmware as it was before the fixes,
// or (P-06, P-07, P-08, P-11) fails when the rule it guards is removed; robot/review/mind/
// FIXES-firmware.md records both runs. Tick periods other than 5 ms use Rig::tick_ms.
#include <algorithm>
#include <vector>

#include "harness.h"
#include "risha/tx_pump.h"

using namespace risha;
using namespace risha::msg;

namespace {

int body_speed(t::Rig& r) { return (r.out().wheel_mm_s[0] + r.out().wheel_mm_s[1]) / 2; }
bool seated(t::Rig& r) { return r.c.posture() == posture::SIT && !r.out().motor_enable; }
bool fault(t::Rig& r, unsigned bit) { return (r.c.faults() >> bit) & 1; }
bool inh(t::Rig& r, unsigned bit) { return (r.c.inhibit() >> bit) & 1; }
float hip_meas(t::Rig& r) { return 0.5f * (r.hal.pos_cdeg[6] + r.hal.pos_cdeg[7]); }
void up(t::Rig& r) { r.boot(); if (r.hello() != result::OK) ++t::g_fail; }
t::Rig* late_off(const char* body = "glide", bool jumper = false, bool host = true) {
  return new t::Rig(body, jumper, true, host, [](BuildConfig& c) { c.late_ticks_to_fault = 0; });
}

// The brain's side, by simulated time (works at any tick period): RENEW every 100 ms, LEASE every
// 1000 ms, and optionally one motion frame repeated every 100 ms.
struct Brain {
  explicit Brain(t::Rig& rig) : r(rig) {}
  t::Rig& r;
  uint8_t mask = 0;
  uint32_t next_renew = 0, next_lease = 0, next_frame = 0;
  bool have_wv = false;
  WheelVelocity wv;
  void tick() {
    const uint32_t now = r.hal.now_ms();
    if (mask && now >= next_lease) { Lease l; l.mask = mask; l.lease_ms = 2000; r.post(l); next_lease = now + 1000; }
    if (mask && now >= next_renew) { Renew rn; rn.mask = mask; rn.ttl_ms = 250; r.post(rn); next_renew = now + 100; }
    if (have_wv && now >= next_frame) { r.post(wv); next_frame = now + 100; }
    r.tick();
  }
  void ms(uint32_t m) { uint32_t t0 = r.hal.now_ms(); while (r.hal.now_ms() - t0 < m) tick(); }
  template <class F> int until(F pred, int max_ms) {
    uint32_t t0 = r.hal.now_ms();
    while ((int)(r.hal.now_ms() - t0) <= max_ms) {
      if (pred()) return (int)(r.hal.now_ms() - t0);
      tick();
    }
    return -1;
  }
  void velocity(int v, int yaw_cdps = 0, uint8_t flags = 0) {
    have_wv = true;
    wv = WheelVelocity();
    wv.v_mm_s = (int16_t)v;
    wv.yaw_rate_cdps = (int16_t)yaw_cdps;
    wv.flags = flags;
    wv.ttl_ms = 250;
    next_frame = 0;
  }
  void stop_frames() { have_wv = false; }
};

// Lease, POSTURE, renew until the posture is reached (any tick period).
bool stand(t::Rig& r, Brain& b, uint8_t pose_ = pose::STAND, uint8_t flags = 0) {
  b.mask = 0xC0;
  Lease l;
  l.mask = 0xC0;
  l.lease_ms = 2000;
  r.cmd(l);
  Posture p;
  p.pose = pose_;
  p.flags = flags;
  p.ttl_ms = 250;
  if (r.cmd(p) != result::OK) return false;
  if (b.until([&] { return r.c.posture() == pose_; }, 3000) < 0) return false;
  // Revision C (spec slope_mode.entry_rule): the wheels start wheel_start_settle_ms after a hip move; wait it out
  // so that a test's drive starts when it is sent (the settle itself is tested in test_revc.cpp).
  b.until([&] { return !r.c.settling(); }, 1000);
  return true;
}

int cmd_wv(t::Rig& r, int v, int yaw_cdps = 0, uint8_t flags = 0, int* det = nullptr) {
  WheelVelocity wv;
  wv.v_mm_s = (int16_t)v;
  wv.yaw_rate_cdps = (int16_t)yaw_cdps;
  wv.flags = flags;
  wv.ttl_ms = 250;
  return r.cmd(wv, det);
}
int cmd_posture(t::Rig& r, uint8_t p_, uint8_t flags = 0, int* det = nullptr) {
  Posture p;
  p.pose = p_;
  p.flags = flags;
  p.ttl_ms = 250;
  return r.cmd(p, det);
}

// Revision C: the top forward speed on the wire (confirmed-floor cap) and the brain-lost budget the brain side
// claims (heartbeat_lost_ms + worst_case_reflex_sit_ms, 1,400 ms), both from the generated limits.
constexpr int kTop = lim::k_wheel_speed_fwd_confirmed_mm_s;
constexpr int kBrainLostBudgetMs = (int)lim::k_heartbeat_lost_ms + (int)lim::k_worst_case_reflex_sit_ms;

// Brain lost. Revision B drove tall at top speed; in revision C the wheels move only standing (WHEEL_* in TALL is
// refused), so the two worst allowed cases are: tall and parked (tall = true; the longest hip travel) and
// standing at the top speed (tall = false). Returns ms from the last heartbeat to seated with MOTOR_ENABLE low
// (-1 if not within 30 s); *hip: measured hips (cdeg) when MOTOR_ENABLE went low.
int brain_lost_tall(t::Rig& r, uint32_t tick_after, int* hip, bool* internal, bool tall = true) {
  Brain b(r);
  up(r);
  if (!stand(r, b, tall ? pose::TALL : pose::STAND)) return -2;
  if (!tall) b.velocity(kTop);
  b.ms(1000);
  if (!tall && body_speed(r) < kTop - 2) return -3;
  r.tick_ms = tick_after;
  const uint32_t t_last = r.last_hb;
  r.stop_heartbeat();
  b.mask = 0;  // RENEW and LEASE stop with the heartbeat; the motion stream carries on (as test_revb)
  int done = -1;
  bool me_prev = true;
  while (r.hal.now_ms() - t_last < 30000) {
    b.tick();
    if (me_prev && !r.out().motor_enable) *hip = (int)lroundf(hip_meas(r));
    me_prev = r.out().motor_enable;
    if (seated(r)) { done = (int)(r.hal.now_ms() - t_last); break; }
  }
  *internal = fault(r, faults::INTERNAL);
  return done;
}

}  // namespace

// ================================================================ P-01: ticks longer than 5 ms
// Before: rate limits, ramps and integrals assumed 5 ms per tick while segments ended on the clock.
// At 6, 7 and 10 ms ticks the brain-lost sit never finished (motors on 30 s later), a 90 deg move
// stopped at 75, 64.5 or 45 deg, and the stopping distance doubled at 10 ms.
TEST(fix_p01_brain_lost_sit_finishes_at_every_tick_period) {
  for (uint32_t P : {5u, 6u, 7u, 10u, 15u}) {
    t::Rig* r = late_off();
    r->tick_ms = P;  // the whole run at this period, with the late-tick fault off
    if (P > 2u * kTickMs) {
      // final audit F1: one gap above two ticks (10 ms) now latches INTERNAL, so a whole run at 15 ms
      // never stands tall; the earlier three-tick rule let this case run. It is checked here, not skipped.
      // (Revision C: also generated, rules.max_single_gap_ms; the loop below runs only P <= 10.)
      Brain k(*r);
      up(*r);
      k.ms(100);
      fprintf(stderr, "  tick %2u ms: INTERNAL %s (one gap above 10 ms)\n", P, fault(*r, faults::INTERNAL) ? "latched" : "not raised");
      CHECK(fault(*r, faults::INTERNAL));
      delete r;
      continue;
    }
    delete r;
    for (int tall = 1; tall >= 0; --tall) {
      r = late_off();
      r->tick_ms = P;
      int hip = 99999;
      bool internal = false;
      int done = brain_lost_tall(*r, P, &hip, &internal, tall != 0);
      fprintf(stderr, "  tick %2u ms: brain lost %s, seated with motors off %d ms after the last "
              "heartbeat; measured hips %.1f deg at motors off (sit %.1f)\n", P, tall ? "tall and parked" : "standing at the top speed",
              done, hip / 100.0, lim::k_hip_sit_cdeg / 100.0);
      CHECK(done > 0);
      if (P <= 10) CHECK(done > 0 && done <= (int)lim::k_brain_lost_sit_ms);
      if (P <= lim::rules::loop_design_limit_ms) CHECK(done <= kBrainLostBudgetMs);  // Q21: 5, 6 and 7 ms
      CHECK(abs(hip - lim::k_hip_sit_cdeg) <= lim::k_hip_pose_tolerance_cdeg);
      CHECK_EQ(r->inv.violations, 0);
      if (r->inv.violations) fprintf(stderr, "  first violation: %s\n", r->inv.first.c_str());
      delete r;
    }
  }
}

// The real case: the loop slows down when the brain is lost, with the late-tick rule on (Q1).
// Revision C (Q1 window rule, spec loop_timing.late_rule): INTERNAL latches when the mean of the last 20 gaps is
// above the 7 ms design limit, so 6 and 7 ms loops no longer latch it (revision B: any late tick, 20 in a row);
// 10 ms still does. Both brain-lost cases sit within the spec's figure, and at 5 to 7 ms within the budget.
TEST(fix_p01_slow_loop_latches_internal_and_still_sits) {
  for (uint32_t P : {5u, 6u, 7u, 10u}) {
    for (int tall = 1; tall >= 0; --tall) {
      t::Rig r;
      int hip = 99999;
      bool internal = false;
      int done = brain_lost_tall(r, P, &hip, &internal, tall != 0);
      fprintf(stderr, "  %s, ticks of %2u ms from the moment of loss: seated %d ms after the last heartbeat, INTERNAL %s\n",
              tall ? "tall and parked" : "standing at the top speed", P, done, internal ? "latched" : "not raised");
      CHECK(done > 0 && done <= (int)lim::k_brain_lost_sit_ms);
      if (P <= kLoopDesignLimitMs) CHECK(done <= kBrainLostBudgetMs);
      CHECK_EQ(internal, P > kLoopDesignLimitMs);
      CHECK(abs(hip - lim::k_hip_sit_cdeg) <= lim::k_hip_pose_tolerance_cdeg);
      CHECK_EQ(r.inv.violations, 0);
    }
  }
}

// Revision C (Q1, spec loop_timing.late_rule, proposals-mind q1_window_rule): INTERNAL when the sum of the last
// loop_late_window_ticks gaps is above loop_late_window_sum_ms (a mean above the 7 ms design limit). Revision B
// latched on 20 late ticks in a row, so a 6 ms loop faulted after 120 ms; now it never does.
TEST(fix_p01_late_ticks_latch_internal) {
  // 5 ms ticks: never.
  t::Rig a;
  up(a);
  a.tick(400);
  CHECK(!fault(a, faults::INTERNAL));
  // 6 ms ticks (one millisecond late each): never (mean 6 ms, under the 7 ms limit; revision B: after 20 ticks).
  t::Rig b;
  up(b);
  b.tick(100);
  b.tick_ms = 6;
  b.tick(2000);
  CHECK(!fault(b, faults::INTERNAL));
  // 7 ms ticks: the mean is at the limit, not above it: never.
  t::Rig c;
  up(c);
  c.tick(100);
  c.tick_ms = 7;
  c.tick(2000);
  CHECK(!fault(c, faults::INTERNAL));
  // 8 ms ticks after a full window of 5 ms ticks: latched on the first tick that takes the window's sum above
  // the limit, k = floor((sum - ticks x 5) / (8 - 5)) + 1 from the generated figures (14 ticks).
  t::Rig d;
  up(d);
  d.tick(100);
  d.tick_ms = 8;
  int n = 0;
  while (!fault(d, faults::INTERNAL) && n < 200) { d.tick(); ++n; }
  const int want = (int)((kLateWindowSumMs - kLateWindowTicks * kTickMs) / (8 - kTickMs)) + 1;
  CHECK_EQ(n, want);
  // 9 ms ticks one at a time between 5 ms ticks (mean 7 ms): never.
  t::Rig e;
  up(e);
  for (int k = 0; k < 1000; ++k) { e.tick_ms = (k & 1) ? 9 : 5; e.tick(); }
  CHECK(!fault(e, faults::INTERNAL));
  fprintf(stderr, "  6 and 7 ms ticks: no fault in 2000 ticks; 8 ms ticks: INTERNAL after %d ticks (%d ms)\n", n, n * 8);
}

TEST(fix_p01_joint_move_stop_and_wheel_move_by_tick_period) {
  for (uint32_t P : {5u, 6u, 7u, 10u, 15u}) {
    // H1 0 -> 90 deg at its cap (300 deg/s): arrives, in about 300 ms
    t::Rig* r = late_off();
    r->tick_ms = P;
    if (P > 2u * kTickMs) {
      // final audit F1: one gap above two ticks (10 ms) now latches INTERNAL; a run at 15 ms is a fault, checked here
      Brain k(*r);
      up(*r);
      k.ms(100);
      CHECK(fault(*r, faults::INTERNAL));
      delete r;
      continue;
    }
    Brain b(*r);
    up(*r);
    b.mask = 0x3F;
    b.tick();
    JointMove jm;
    jm.mask = 0x04;
    jm.duration_ms = 1;
    jm.ttl_ms = 250;
    jm.target_cdeg[2] = 9000;
    CHECK_EQ(r->cmd(jm), result::OK_CLAMPED);  // the 1 ms duration is lengthened to the cap's 300 ms
    int t = b.until([&] { return r->out().target_cdeg[2] == 9000; }, 2000);
    CHECK(t >= 0 && t <= 300 + (int)P + 5);
    b.ms(200);
    const int h1 = r->out().target_cdeg[2];
    CHECK_EQ(h1, 9000);
    CHECK_EQ(r->inv.violations, 0);
    delete r;
    // STOP from the top speed (revision B: 200 mm/s): distance on the plant, from the STOP to rest
    r = late_off();
    r->tick_ms = P;
    Brain s(*r);
    up(*r);
    REQUIRE(stand(*r, s));
    s.velocity(kTop);
    s.ms(1000);
    REQUIRE(body_speed(*r) >= kTop - 2);
    s.stop_frames();
    const float x0 = r->hal.forward_mm;
    Stop st;
    r->cmd(st);
    int ts = s.until([&] { return r->hal.wheel_mm_s[0] == 0 && r->hal.wheel_mm_s[1] == 0; }, 1000);
    const float stop_mm = r->hal.forward_mm - x0;
    // v^2 / (2 x brake) (revision B: 10 mm from 200 mm/s), plus at most one tick at v before the first output
    CHECK(ts >= 0);
    const float brake_mm = (float)kTop * (float)kTop / (2.0f * (float)lim::k_wheel_brake_mm_s2);
    CHECK(stop_mm <= brake_mm + (float)kTop / 1000.0f * (float)P + 1.5f);
    CHECK_EQ(r->inv.violations, 0);
    delete r;
    // WHEEL_MOVE 300 mm
    r = late_off();
    r->tick_ms = P;
    Brain w(*r);
    up(*r);
    REQUIRE(stand(*r, w));
    w.mask = 0x80;
    const float m0 = r->hal.forward_mm;
    r->clear();
    WheelMove wm;
    wm.distance_mm = 300;
    wm.speed_mm_s = (uint16_t)lim::k_wheel_speed_fwd_mm_s;  // revision B: 200
    wm.yaw_rate_dps = 30;
    wm.ttl_ms = 250;
    CHECK_EQ(r->cmd(wm), result::OK);
    w.until([&] { return r->motion_end_count(0x80) > 0 && r->hal.wheel_mm_s[0] == 0; }, 5000);
    const float moved = r->hal.forward_mm - m0;
    CHECK(moved >= 295.0f && moved <= 306.0f);
    CHECK_EQ(r->inv.violations, 0);
    fprintf(stderr, "  tick %2u ms: H1 asked 90 deg reached %.1f deg in %d ms; STOP from the top speed %.1f mm in %d ms; "
            "WHEEL_MOVE 300 mm moved %.1f mm\n", P, h1 / 100.0, t, stop_mm, ts, moved);
    delete r;
  }
}

// ================================================================ P-02: seated means the measured hips
// Before: MOTOR_ENABLE went low 200 ms after the hip *command* reached the sit angle; a hip servo
// following at 5 or 1 deg/s was powered off with the hips at 27 or 32 deg, posture SIT, no fault.
TEST(fix_p02_slow_hip_servo_not_powered_off_raised) {
  for (int rate : {0, 3000, 2000, 500, 100}) {
    t::Rig r;
    Brain b(r);
    up(r);
    REQUIRE(stand(r, b, pose::TALL));
    r.hal.hip_rate_cdps = (float)rate;  // the hip servos from now on
    b.mask = 0;
    Stop st;
    r.cmd(st);
    int hip_off = 99999, stall_at = -1;
    bool reported_sit_powered = false;
    const uint32_t t0 = r.hal.now_ms();
    while (r.out().motor_enable && r.hal.now_ms() - t0 < 60000) {
      r.tick();
      if (stall_at < 0 && fault(r, faults::SERVO_STALL)) stall_at = (int)(r.hal.now_ms() - t0);
      if (r.out().motor_enable && r.c.posture() == posture::SIT && fabsf(hip_meas(r) - lim::k_hip_sit_cdeg) > 300)
        reported_sit_powered = true;
      if (!r.out().motor_enable) hip_off = (int)lroundf(hip_meas(r));
    }
    const int took = (int)(r.hal.now_ms() - t0);
    fprintf(stderr, "  hip servo %s: motors off after %d ms with the measured hips at %.1f deg (sit %.1f); "
            "SERVO_STALL %s\n", rate ? (std::to_string(rate / 100) + " deg/s").c_str() : "ideal", took, hip_off / 100.0,
            lim::k_hip_sit_cdeg / 100.0, stall_at < 0 ? "not raised" : ("at " + std::to_string(stall_at) + " ms").c_str());
    // Revision C (Q2, spec posture.sit_done_rule): past the planned arrival + margin, a hip that moved under 1 deg
    // in sit_no_progress_ms ends the sit unpowered where it stopped. Hips at 2 deg/s or faster still arrive
    // (1 deg in 500 ms); at 1 deg/s the bound ends it: motors off at most planned + margin + no-progress time
    // (+ two ticks), not 60 s later. Revision B waited for the measured hips whatever the rate.
    const bool progressing = rate == 0 || rate * (int)kSitNoProgressMs / 1000 >= kSitProgressCdeg;
    if (progressing) {
      CHECK(abs(hip_off - lim::k_hip_sit_cdeg) <= lim::k_hip_pose_tolerance_cdeg);
      CHECK_EQ(r.c.posture(), posture::SIT);
    } else {
      const int planned = (lim::k_hip_tall_cdeg - lim::k_hip_sit_cdeg) * 10 / (int)lim::k_hip_reflex_sit_dps;
      CHECK(abs(hip_off - lim::k_hip_sit_cdeg) > lim::k_hip_pose_tolerance_cdeg);  // rests where the hips stopped
      CHECK(took <= planned + (int)kSitArriveMarginMs + (int)kSitNoProgressMs + 2 * (int)kTickMs);
    }
    CHECK(!reported_sit_powered);
    // reflex sit 45 deg/s plans 960 ms from tall; 300 ms margin. Slower hips: a fault, but no drop.
    CHECK_EQ(stall_at >= 0, rate != 0 && rate < 3500);
    CHECK_EQ(r.inv.violations, 0);
  }
}

TEST(fix_p02_posture_sit_waits_for_measured_hips) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  r.hal.hip_rate_cdps = 500;  // 5 deg/s
  CHECK_EQ(cmd_posture(r, pose::SIT), result::OK);
  int off = b.until([&] { return !r.out().motor_enable; }, 20000);
  CHECK(off > 0);
  CHECK(fabsf(hip_meas(r) - lim::k_hip_sit_cdeg) <= lim::k_hip_pose_tolerance_cdeg);
  CHECK(fault(r, faults::SERVO_STALL));
  fprintf(stderr, "  POSTURE SIT with 5 deg/s hips: motors off after %d ms at %.1f deg\n", off, hip_meas(r) / 100.0);
}

// ================================================================ P-04: wheel speed plausibility, R7 travel
TEST(fix_p04_stuck_encoders_raise_wheel_bus) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  r.hal.wheel_meas_scale = 0;  // encoders read 0 while the wheels turn
  const float x0 = r.hal.forward_mm;
  b.velocity(kTop);  // revision B: 200 mm/s
  int t = b.until([&] { return fault(r, faults::WHEEL_BUS); }, 10000);
  b.stop_frames();
  b.ms(2000);
  const float moved = r.hal.forward_mm - x0;
  fprintf(stderr, "  encoders stuck at 0, WHEEL_VELOCITY %d mm/s: WHEEL_BUS after %d ms, plant moved %.0f mm\n", kTop, t, moved);
  CHECK(t > 0 && t <= 400);
  CHECK(moved < 150.0f);
  CHECK(seated(r));
}

TEST(fix_p04_travel_cap_counts_commanded_travel) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  r.hal.wheel_meas_scale = 0.8f;  // reads 20 % low: 36 mm/s off at 180 mm/s, under the plausibility limit
  b.mask = 0xC0;
  const float x0 = r.hal.forward_mm;
  r.clear();
  CHECK_EQ(cmd_wv(r, kTop), result::OK);  // one run, kept alive by RENEW only (revision B: 200 mm/s)
  int t = b.until([&] { return r.motion_end_count(0x80) > 0; }, 15000);
  b.ms(500);
  const float moved = r.hal.forward_mm - x0;
  fprintf(stderr, "  encoders 20 %% low: velocity run ended after %d ms, plant moved %.1f mm (cap %d mm)\n", t, moved,
          (int)lim::k_travel_per_command_mm);
  CHECK(t > 0);
  CHECK(moved <= (float)lim::k_travel_per_command_mm + 1.0f);
  CHECK(!fault(r, faults::WHEEL_BUS));
  auto ev = r.events(event::MOTION_END);
  REQUIRE(!ev.empty());
  CHECK_EQ(ev.back().f("reason"), reason::TRAVEL_CAP);
}

// ================================================================ P-05: the transmit side never waits
// A port with a 256-byte buffer that the host empties at `drain` bytes per ms (0: not reading).
struct Port {
  size_t used = 0, cap = 256;
  size_t drain = 64;
  std::vector<uint8_t> got;
  void ms(uint32_t m) { size_t d = drain * m; used = used > d ? used - d : 0; }
};

TEST(fix_p05_tx_pump_whole_frames_and_full_buffer_is_link_loss) {
  t::Rig r;
  up(r);
  Brain b(r);
  REQUIRE(stand(r, b));
  b.velocity(150);
  b.ms(300);
  r.drain = false;
  TxPump pump;
  Port port;
  uint32_t calls = 0, lost_at = 0, blocked_at = 0;
  bool lost = false;
  const uint32_t t_block = r.hal.now_ms() + 500;
  while (r.hal.now_ms() < t_block + 400 && !lost) {
    if (r.hal.now_ms() >= t_block) port.drain = 0;  // the brain keeps the port open but stops reading
    b.tick();
    port.ms(5);
    ++calls;
    bool l = pump.step(r.c, r.hal.now_ms(), [&] { return port.cap - port.used; },
                       [&](const uint8_t* p, size_t n) { port.used += n; port.got.insert(port.got.end(), p, p + n); });
    if (!blocked_at && pump.blocked() && r.hal.now_ms() >= t_block) blocked_at = r.hal.now_ms();
    if (l) { r.c.transport_closed(); lost = true; lost_at = r.hal.now_ms(); }
  }
  r.drain = true;
  int t_seated = b.until([&] { return seated(r); }, 3000);
  // every byte written belongs to a whole, valid frame
  FrameReader rd(true, Dir::SpineToBrain);
  long good = 0, bad = 0;
  for (uint8_t c : port.got)
    if (rd.push(c)) (rd.frame().error == FrameError::None ? good : bad)++;
  fprintf(stderr, "  port stopped reading: its buffer full %d ms later, link loss %d ms after that (limit %u); %ld frames "
          "written whole, %ld bad; seated %d ms later\n", (int)(blocked_at - t_block), (int)(lost_at - blocked_at),
          kTxBlockedLinkLossMs, good, bad, t_seated);
  CHECK(lost);
  CHECK(blocked_at > 0);
  CHECK((int)(lost_at - blocked_at) >= (int)kTxBlockedLinkLossMs && (int)(lost_at - blocked_at) <= (int)kTxBlockedLinkLossMs + 5);
  CHECK(good > 50);
  CHECK_EQ(bad, 0);
  CHECK_EQ(rd.pending(), 0u);
  CHECK(t_seated >= 0);
  CHECK(!r.c.link_up());
}

TEST(fix_p05_slow_reader_drops_telemetry_not_the_link) {
  t::Rig r;
  up(r);
  Brain b(r);
  REQUIRE(stand(r, b));
  r.drain = false;
  TxPump pump;
  Port port;
  port.drain = 4;  // 4 bytes per ms: slower than the telemetry, faster than nothing
  bool lost = false;
  for (int i = 0; i < 400; ++i) {
    b.tick();
    port.ms(5);
    lost = lost || pump.step(r.c, r.hal.now_ms(), [&] { return port.cap - port.used; },
                             [&](const uint8_t*, size_t n) { port.used += n; });
  }
  fprintf(stderr, "  slow reader (4 bytes/ms): %u frames written, %u dropped, link %s\n", pump.frames(), r.c.tx_dropped(),
          lost ? "lost" : "kept");
  CHECK(!lost);
  CHECK(r.c.tx_dropped() > 0);
  CHECK(r.c.link_up());
}

// ================================================================ P-06: a seen edge or obstacle blocks driving toward it
TEST(fix_p06_cliff_bow_blocks_forward_after_standing_again) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  b.velocity(150);
  b.ms(500);
  uint8_t c[4] = {120, 0, 0, 0};  // the bow left sensor sees the edge, and keeps seeing it
  r.sim(0, c);
  b.stop_frames();
  REQUIRE(b.until([&] { return seated(r); }, 3000) >= 0);
  REQUIRE(inh(r, inhibit::CLIFF_BOW));
  // The edge does not stop the robot standing again (R10 acts on the rising bit only) ...
  REQUIRE(stand(r, b));
  REQUIRE(inh(r, inhibit::CLIFF_BOW));
  // ... but every forward drive is refused, naming CLIFF_BOW
  int d = 0;
  CHECK_EQ(cmd_wv(r, 100, 0, 0, &d), result::ERR_INHIBIT);
  CHECK((d >> inhibit::CLIFF_BOW) & 1);
  WheelMove wm;
  wm.distance_mm = 50;
  wm.speed_mm_s = 50;
  wm.yaw_rate_dps = 30;
  wm.ttl_ms = 250;
  CHECK_EQ(r.cmd(wm, &d), result::ERR_INHIBIT);
  CHECK((d >> inhibit::CLIFF_BOW) & 1);
  // away from it is allowed
  CHECK(cmd_wv(r, -30) == result::OK || cmd_wv(r, -30) == result::OK_CLAMPED);
}

TEST(fix_p06_bumper_blocks_forward) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  // Revision C (PROTOCOL.md 13.4): a reverse is a retrace, so drive forward first to have one to retrace.
  b.mask = 0xC0;
  r.clear();
  WheelMove fw;
  fw.distance_mm = 100;
  fw.speed_mm_s = 100;
  fw.yaw_rate_dps = 30;
  fw.ttl_ms = 250;
  REQUIRE(r.cmd(fw) == result::OK);
  REQUIRE(b.until([&] { return r.motion_end_count(0x80) > 0 && body_speed(r) == 0; }, 3000) >= 0);
  r.sim(1u << sim_inputs::BUMPER_RIGHT);
  b.ms(20);
  int d = 0;
  CHECK_EQ(cmd_wv(r, 100, 0, 0, &d), result::ERR_INHIBIT);
  CHECK((d >> inhibit::BUMPER) & 1);
  CHECK_EQ(cmd_wv(r, -30), result::OK);  // backing away from what the bumper touched: a retrace
}

TEST(fix_p06_cliff_stern_blocks_reverse_and_turns) {
  t::Rig r;
  Brain b(r);
  up(r);
  uint8_t c[4] = {0, 0, 0, 120};  // stern right: an edge behind
  r.sim(0, c);
  b.ms(50);
  REQUIRE(inh(r, inhibit::CLIFF_STERN));
  REQUIRE(stand(r, b));
  REQUIRE(inh(r, inhibit::CLIFF_STERN));
  int d = 0;
  CHECK_EQ(cmd_wv(r, -30, 0, 0, &d), result::ERR_INHIBIT);
  CHECK((d >> inhibit::CLIFF_STERN) & 1);
  CHECK_EQ(cmd_wv(r, 0, 3000, 0, &d), result::ERR_INHIBIT);  // a turn in place swings the stern
  CHECK((d >> inhibit::CLIFF_STERN) & 1);
  WheelMove wm;
  wm.turn_cdeg = 9000;
  wm.speed_mm_s = 50;
  wm.yaw_rate_dps = 30;
  wm.ttl_ms = 250;
  CHECK_EQ(r.cmd(wm, &d), result::ERR_INHIBIT);
  CHECK_EQ(cmd_wv(r, 100), result::OK);
}

// ================================================================ P-07: the cliff back-off
// Drive forward at v, the bow left sensor sees an edge. Returns how far the plant reversed after its
// furthest point (mm); `on_reverse` runs once, in the first tick the wheels turn backwards.
template <class F>
float cliff_backoff(t::Rig& r, uint8_t pose_, int v, F on_reverse, float* rev_peak = nullptr) {
  Brain b(r);
  up(r);
  if (!stand(r, b, pose_)) { ++t::g_fail; return -1; }
  b.velocity(v);
  b.ms(600);
  uint8_t c[4] = {120, 0, 0, 0};
  r.sim(0, c);
  b.stop_frames();
  float xmax = r.hal.forward_mm, peak = 0;
  bool rev = false;
  for (int i = 0; i < 1000 && !seated(r); ++i) {
    b.tick();
    xmax = std::max(xmax, r.hal.forward_mm);
    float s = 0.5f * (r.hal.wheel_mm_s[0] + r.hal.wheel_mm_s[1]);
    peak = std::min(peak, s);
    if (!rev && s < 0) { rev = true; on_reverse(); }
  }
  if (rev_peak) *rev_peak = peak;
  return xmax - r.hal.forward_mm;
}

TEST(fix_p07_cliff_backoff_distance_and_direction) {
  t::Rig r;
  float peak = 0;
  float back = cliff_backoff(r, pose::STAND, 150, [] {}, &peak);
  fprintf(stderr, "  bow edge at 150 mm/s: reversed %.1f mm (limit %d), at up to %.0f mm/s\n", back,
          (int)lim::k_cliff_backoff_mm, -peak);
  CHECK(back >= 0.75f * (float)lim::k_cliff_backoff_mm);
  CHECK(back <= (float)lim::k_cliff_backoff_mm + 0.5f);
  CHECK(-peak <= (float)lim::k_wheel_speed_rev_mm_s + 0.5f);
  CHECK(seated(r));
  CHECK_EQ(r.inv.violations, 0);
}

TEST(fix_p07_backoff_stops_when_floor_again) {
  t::Rig r;
  float back = cliff_backoff(r, pose::STAND, 150, [&] { uint8_t c[4] = {0, 0, 0, 0}; r.sim(0, c); });
  fprintf(stderr, "  floor again when the back-off starts: reversed %.1f mm\n", back);
  CHECK(back < 0.4f * (float)lim::k_cliff_backoff_mm);
}

TEST(fix_p07_backoff_stops_when_the_other_row_triggers) {
  t::Rig r;
  float back = cliff_backoff(r, pose::STAND, 150, [&] { uint8_t c[4] = {120, 0, 120, 0}; r.sim(0, c); });
  fprintf(stderr, "  stern edge when the back-off starts: reversed %.1f mm\n", back);
  CHECK(back < 0.4f * (float)lim::k_cliff_backoff_mm);
}

// Q5 (revision C hook): the back-off allowance by posture.
TEST(fix_p07_backoff_limit_by_posture) {
  auto cfg = [](BuildConfig& c) { c.backoff_mm[0] = 20; c.backoff_mm[1] = 10; c.backoff_mm[2] = 0; };
  t::Rig s("glide", false, true, true, cfg);
  float back_stand = cliff_backoff(s, pose::STAND, 150, [] {});
  t::Rig tl("glide", false, true, true, cfg);
  float back_tall = cliff_backoff(tl, pose::TALL, 150, [] {});
  fprintf(stderr, "  allowance stand 10 mm, tall 0 mm: reversed %.1f mm standing, %.1f mm tall\n", back_stand, back_tall);
  CHECK(back_stand >= 6.0f && back_stand <= 10.5f);
  CHECK(back_tall < 0.5f);
  CHECK(seated(s) && seated(tl));
}

// ================================================================ P-08: rules no test guarded
TEST(fix_p08_c6_fault_latched_refuses_with_fault_active) {
  t::Rig r;
  up(r);
  r.lease(0x3F);
  r.hal.advance(15);
  r.tick();  // overran: INTERNAL
  REQUIRE(fault(r, faults::INTERNAL));
  JointMove jm;
  jm.mask = 0x04;
  jm.ttl_ms = 250;
  jm.target_cdeg[2] = 1000;
  int d = 0;
  CHECK_EQ(r.cmd(jm, &d), result::ERR_FAULT_ACTIVE);
  CHECK_EQ(d, r.c.faults());
}

TEST(fix_p08_c7_lease_only_in_ready_moving_docked) {
  t::Rig r;
  up(r);
  r.hal.advance(15);
  r.tick();
  REQUIRE(r.c.state() == state::FAULT);
  int d = 0;
  Lease l;
  l.mask = 0x3F;
  l.lease_ms = 1000;
  CHECK_EQ(r.cmd(l, &d), result::ERR_STATE);
  CHECK_EQ(d, state::FAULT);
  CHECK_EQ(r.c.lease_mask(), 0);
  t::Rig h;
  up(h);
  h.sim(1u << sim_inputs::GRIP_LEFT);
  h.tick(2);
  REQUIRE(h.c.state() == state::HELD);
  CHECK_EQ(h.cmd(l), result::ERR_STATE);
}

TEST(fix_p08_c8_tilt_and_back_touch_block_standing) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  r.hal.pitch_err_cdeg = 2000;
  REQUIRE(b.until([&] { return inh(r, inhibit::TILT); }, 300) >= 0);
  r.hal.pitch_err_cdeg = 0;
  int d = 0;
  CHECK_EQ(cmd_posture(r, pose::STAND, 0, &d), result::ERR_INHIBIT);
  CHECK((d >> inhibit::TILT) & 1);
  t::Rig s;
  up(s);
  s.lease(0xC0);
  s.sim(1u << sim_inputs::TOUCH_BACK);
  s.tick(2);
  CHECK_EQ(cmd_posture(s, pose::STAND, 0, &d), result::ERR_INHIBIT);
  CHECK((d >> inhibit::BACK_TOUCH) & 1);
}

TEST(fix_p08_c8_battery_low_and_on_pad_block_wheels_without_their_flags) {
  t::Rig r;
  Brain b(r);
  up(r);
  r.hal.battery_pct = 10;  // R18 after 1 s
  b.ms(1100);
  REQUIRE(inh(r, inhibit::BATTERY_LOW));
  int d = 0;
  CHECK_EQ(cmd_posture(r, pose::STAND, 0, &d), result::ERR_INHIBIT);
  REQUIRE(stand(r, b, pose::STAND, 1));  // DOCK_APPROACH
  CHECK_EQ(cmd_wv(r, 100, 0, 0, &d), result::ERR_INHIBIT);
  CHECK((d >> inhibit::BATTERY_LOW) & 1);
  CHECK_EQ(cmd_wv(r, 100, 0, 1), result::OK);
  t::Rig p;
  Brain q(p);
  up(p);
  p.sim(1u << sim_inputs::DOCK_POWER);
  p.tick(2);
  p.lease(0xC0);
  CHECK_EQ(cmd_posture(p, pose::STAND, 0, &d), result::ERR_INHIBIT);  // ON_PAD blocks standing
  CHECK((d >> inhibit::ON_PAD) & 1);
  REQUIRE(stand(p, q, pose::STAND, 2));  // ON_PAD_OK
  CHECK_EQ(cmd_wv(p, -30, 0, 0, &d), result::ERR_INHIBIT);
  CHECK((d >> inhibit::ON_PAD) & 1);
  // Revision C: with ON_PAD_OK the inhibit lifts; a reverse with no retrace allowance (the robot has not driven
  // forward since it stood) is then refused by the retrace rule, detail the allowance (0); forward is allowed.
  CHECK_EQ(cmd_wv(p, -30, 0, 2, &d), result::ERR_REVERSE_NOT_RETRACE);
  CHECK_EQ(d, 0);
  CHECK_EQ(cmd_wv(p, 30, 0, 2), result::OK);
}

TEST(fix_p08_c8_held_blocks_joint_move_and_dev_hip_blocks) {
  t::Rig r;
  up(r);
  r.lease(0x3F);
  r.sim(1u << sim_inputs::GRIP_RIGHT);
  r.tick(2);
  JointMove jm;
  jm.mask = 0x04;
  jm.ttl_ms = 250;
  jm.target_cdeg[2] = 1000;
  int d = 0;
  CHECK_EQ(r.cmd(jm, &d), result::ERR_INHIBIT);
  CHECK((d >> inhibit::HELD) & 1);
  t::Rig j("glide", true, true, true);  // development build, jumper fitted
  up(j);
  j.lease(0xC0);
  DevHipMove dh;
  dh.left_cdeg = dh.right_cdeg = 1000;
  dh.duration_ms = 500;
  dh.ttl_ms = 250;
  j.sim(1u << sim_inputs::DOCK_POWER);
  j.tick(2);
  CHECK_EQ(j.cmd(dh, &d), result::ERR_INHIBIT);
  CHECK((d >> inhibit::ON_PAD) & 1);
  j.sim(0);
  j.hal.battery_pct = 10;
  j.tick(220);
  j.lease(0xC0);
  CHECK_EQ(j.cmd(dh, &d), result::ERR_INHIBIT);
  CHECK((d >> inhibit::BATTERY_LOW) & 1);
}

TEST(fix_p08_c9_knock_only_when_seated) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  Lease l;
  l.mask = 0x1F;
  l.lease_ms = 2000;
  r.cmd(l);
  Knock kn;
  kn.taps = 1;
  kn.ttl_ms = 250;
  int d = 0;
  CHECK_EQ(r.cmd(kn, &d), result::ERR_POSTURE);
  CHECK_EQ(d, posture::STAND);
}

TEST(fix_p08_c12_knock_needs_a_fresh_depth_frame) {
  t::Rig r;
  up(r);
  r.lease(0x1F);
  r.hal.depth_frozen = true;  // the last frame (a surface in reach) stays, no new ones come
  r.tick(30);                 // 150 ms: older than floor_frame_age_max_ms
  Knock kn;
  kn.taps = 1;
  kn.ttl_ms = 250;
  int d = 0;
  CHECK_EQ(r.cmd(kn, &d), result::ERR_NO_SURFACE);
  r.hal.depth_frozen = false;
  r.tick(4);
  CHECK_EQ(r.cmd(kn), result::OK);
}

TEST(fix_p08_r5_slow_halves_wheel_speed_both_ways) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  r.hal.servo_temp_C = 56;
  b.ms(20);
  REQUIRE(r.c.thermal_step() == thermal_step::SLOW);
  const float fwd_cap = (float)(r.c.floor_confirmed() ? lim::k_wheel_speed_fwd_confirmed_mm_s : lim::k_wheel_speed_fwd_mm_s) *
                        lim::k_thermal_slow_pct / 100.0f;
  b.velocity(lim::k_wheel_speed_fwd_confirmed_mm_s);
  int top = 0;
  for (int i = 0; i < 200; ++i) { b.tick(); top = std::max(top, body_speed(r)); }
  b.velocity(-(int)lim::k_wheel_speed_rev_mm_s);
  int low = 0;
  for (int i = 0; i < 300; ++i) { b.tick(); low = std::min(low, body_speed(r)); }
  const float rev_cap = lim::k_wheel_speed_rev_mm_s * lim::k_thermal_slow_pct / 100.0f;
  fprintf(stderr, "  thermal SLOW: forward top %d mm/s (cap %.0f), reverse %d mm/s (cap %.0f)\n", top, fwd_cap, low, rev_cap);
  CHECK(top <= fwd_cap + 0.5f && top >= fwd_cap - 2);
  CHECK(-low <= rev_cap + 0.5f && -low >= rev_cap - 2);
}

TEST(fix_p08_r6_velocity_run_acceleration) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  b.velocity(kTop);  // revision B: 200 mm/s, 333 ms at wheel_accel (checked >= 330)
  int prev = 0, maxstep = 0;
  int t = b.until([&] {
    int v = body_speed(r);
    maxstep = std::max(maxstep, v - prev);
    prev = v;
    return v >= kTop;
  }, 2000);
  fprintf(stderr, "  WHEEL_VELOCITY 0 -> %d mm/s took %d ms, largest step %d mm/s per tick\n", kTop, t, maxstep);
  CHECK(t >= kTop * 1000 / lim::k_wheel_accel_mm_s2 - 3);
  CHECK(maxstep <= lim::k_wheel_accel_mm_s2 * (int)kTickMs / 1000 + 1);
}

TEST(fix_p08_r13_roll_tilts) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  r.hal.roll_err_cdeg = (int16_t)(lim::k_tilt_limit_cdeg + 300);
  int t = b.until([&] { return inh(r, inhibit::TILT); }, 500);
  CHECK(t >= (int)lim::k_tilt_persist_ms && t <= (int)lim::k_tilt_persist_ms + 10);
  CHECK(b.until([&] { return seated(r); }, 3000) >= 0);
}

TEST(fix_p08_r14_no_joint_driven_while_held) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b, pose::TALL));
  b.mask = 0;
  Stop st;
  r.cmd(st);  // reflex sit: the hips start down
  b.ms(200);
  const int h0 = r.out().target_cdeg[6];
  REQUIRE(h0 < lim::k_hip_tall_cdeg - 100);
  r.sim(1u << sim_inputs::GRIP_LEFT);  // picked up mid-sit
  b.ms(10);
  REQUIRE(r.c.state() == state::HELD);
  const int h1 = r.out().target_cdeg[6];
  b.ms(300);
  CHECK_EQ(r.out().target_cdeg[6], h1);
  CHECK_EQ(r.out().target_cdeg[7], h1);
}

TEST(fix_p08_r17_neck_returns_to_rest_on_link_loss) {
  t::Rig r;
  Brain b(r);
  up(r);
  b.mask = 0x3F;
  b.tick();
  JointMove jm;
  jm.mask = 0x04;
  jm.duration_ms = 300;
  jm.ttl_ms = 250;
  jm.target_cdeg[2] = 4500;
  CHECK_EQ(r.cmd(jm), result::OK);
  b.ms(600);
  REQUIRE(r.out().target_cdeg[2] == 4500);
  r.stop_heartbeat();
  b.mask = 0;
  b.ms(1500);
  REQUIRE(!r.c.link_up());
  CHECK_EQ(r.out().target_cdeg[2], lim::k_neck_rest_cdeg[2]);
}

TEST(fix_p08_r23_hub_silent_and_hip_grace) {
  // A hub motor that stops answering while standing: WHEEL_BUS after servo_silent_fault_ms.
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  r.hal.inject_wheel_silent[1] = true;
  int t = b.until([&] { return fault(r, faults::WHEEL_BUS); }, 1000);
  CHECK(t >= (int)lim::k_servo_silent_fault_ms && t <= (int)lim::k_servo_silent_fault_ms + 10);
  // Revision C (Q12, spec power_up_grace): the hips and hub motors have 500 ms after MOTOR_ENABLE goes high for
  // their first answer; once a device has answered the 50 ms rule applies at once. A hip servo that answered and
  // goes silent 300 ms after power-up raises SERVO_BUS 50 ms later (revision B: 50 ms after the grace ended).
  t::Rig g;
  Brain h(g);
  up(g);
  h.mask = 0xC0;
  g.lease(0xC0);
  CHECK_EQ(cmd_posture(g, pose::STAND), result::OK);
  int me = h.until([&] { return g.out().motor_enable; }, 100);
  REQUIRE(me >= 0);
  const uint32_t t_me = g.hal.now_ms();
  h.ms(300);
  g.hal.inject_servo_silent[6] = true;
  int f = h.until([&] { return fault(g, faults::SERVO_BUS); }, 2000);
  const int after_me = (int)(g.hal.now_ms() - t_me);
  fprintf(stderr, "  hub motor silent: WHEEL_BUS after %d ms; hip silent 300 ms after power-up: SERVO_BUS %d ms after "
          "MOTOR_ENABLE\n", t, after_me);
  CHECK(f >= 0);
  CHECK(after_me >= 300 + (int)lim::k_servo_silent_fault_ms && after_me <= 300 + (int)lim::k_servo_silent_fault_ms + 10);
  // A hub motor that never answers raises WHEEL_BUS when its grace ends (power_up_grace_ms), not 50 ms later.
  t::Rig w;
  Brain hw(w);
  up(w);
  hw.mask = 0xC0;
  w.lease(0xC0);
  w.hal.inject_wheel_silent[1] = true;
  CHECK_EQ(cmd_posture(w, pose::STAND), result::OK);
  REQUIRE(hw.until([&] { return w.out().motor_enable; }, 100) >= 0);
  const uint32_t t_me2 = w.hal.now_ms();
  CHECK(hw.until([&] { return fault(w, faults::WHEEL_BUS); }, 2000) >= 0);
  const int never = (int)(w.hal.now_ms() - t_me2);
  fprintf(stderr, "  hub motor silent from power-up: WHEEL_BUS %d ms after MOTOR_ENABLE\n", never);
  CHECK(never >= (int)kPowerUpGraceMs && never <= (int)kPowerUpGraceMs + 10);
  CHECK(w.c.posture() != posture::STAND);  // no hip move started without all four answering
}

TEST(fix_p08_reflex_sit_hips_wait_for_the_wheels) {
  t::Rig r;
  int t_rest = -1, t_hip = -1;
  Brain b(r);
  up(r);
  // Revision C: driving only standing (revision B drove tall here; in revision C that frame is refused and the
  // test would pass without any wheels to wait for)
  REQUIRE(stand(r, b, pose::STAND));
  b.velocity(kTop);
  b.ms(1000);
  REQUIRE(body_speed(r) >= kTop - 2);
  r.stop_heartbeat();
  const uint32_t t0 = r.hal.now_ms();
  b.mask = 0;
  const int h0 = r.out().target_cdeg[6];
  for (int i = 0; i < 400; ++i) {
    b.tick();
    int el = (int)(r.hal.now_ms() - t0);
    if (t_rest < 0 && !r.c.link_up() && body_speed(r) == 0) t_rest = el;
    if (t_hip < 0 && r.out().target_cdeg[6] != h0) t_hip = el;
  }
  fprintf(stderr, "  brain lost at %d mm/s: wheels at rest %d ms, hips start %d ms\n", kTop, t_rest, t_hip);
  CHECK(t_rest > 0 && t_hip > 0);
  CHECK(t_hip >= t_rest);
}

TEST(fix_p08_knock_press_at_most_3_deg_past_contact) {
  // The chip's contact rule (lag), with N1 meeting a surface at 60 deg: contact is seen at the start of
  // the final approach; the press may then go 3 deg past the command at contact, no further.
  // Revision C bench gate: outside the host build the knock needs a development build with the jumper.
  t::Rig r("glide", true, true, false);
  up(r);
  r.lease(0x1F);
  r.hal.n1_block_cdeg = 6000;
  Knock kn;
  kn.taps = 1;
  kn.ttl_ms = 250;
  CHECK_EQ(r.cmd(kn), result::OK);
  int max_n1 = -99999, at_contact = -1;
  for (int i = 0; i < 1500 && r.motion_end_count(0x1F) == 0; ++i) {
    if (i % 20 == 0) { Renew rn; rn.mask = 0x1F; rn.ttl_ms = 250; r.post(rn); }
    r.tick();
    max_n1 = std::max(max_n1, (int)r.out().target_cdeg[0]);
    if (at_contact < 0 && r.out().torque_cap_permille[0] == lim::k_knock_n1_torque_permille) at_contact = r.out().target_cdeg[0];
  }
  fprintf(stderr, "  knock against a surface at 60 deg: command %.2f deg at contact, highest %.2f deg\n", at_contact / 100.0,
          max_n1 / 100.0);
  auto ev = r.events(event::MOTION_END);
  REQUIRE(!ev.empty());
  CHECK_EQ(ev.back().f("a"), 1);  // contact found
  CHECK(at_contact > 0);
  CHECK(max_n1 <= at_contact + lim::k_knock_press_cdeg + 1);
}

TEST(fix_p08_halt_revokes_the_lease) {
  t::Rig r;
  up(r);
  r.lease(0x3F);
  JointMove jm;
  jm.mask = 0x04;
  jm.duration_ms = 500;
  jm.ttl_ms = 250;
  jm.target_cdeg[2] = 3000;
  CHECK_EQ(r.cmd(jm), result::OK);
  Halt h;
  h.mask = 0x04;
  CHECK_EQ(r.cmd(h), result::OK);
  CHECK_EQ(r.c.lease_mask() & 0x04, 0);
  CHECK_EQ(r.c.lease_mask() & 0x3B, 0x3B);  // the others keep theirs
  int d = 0;
  CHECK_EQ(r.cmd(jm, &d), result::ERR_NO_LEASE);
  CHECK_EQ(d, 0x04);
}

// ================================================================ P-11: knock reach tolerance
TEST(fix_p11_knock_refused_beyond_reach_tolerance) {
  t::Rig r;
  up(r);
  r.lease(0x1F);
  Knock kn;
  kn.taps = 1;
  kn.ttl_ms = 250;
  r.hal.reach_err_mm = (uint16_t)(lim::k_knock_reach_tolerance_mm + 1);  // 11 mm
  r.tick(4);
  int d = 0;
  CHECK_EQ(r.cmd(kn, &d), result::ERR_NO_SURFACE);
  r.hal.reach_err_mm = (uint16_t)lim::k_knock_reach_tolerance_mm;  // 10 mm: still admitted (Q7 asks to tighten it)
  r.tick(4);
  CHECK_EQ(r.cmd(kn), result::OK);
}

// ================================================================ P-13: hips wait for the wheels
TEST(fix_p13_tall_while_driving_hips_wait_for_rest) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  b.velocity(lim::k_wheel_speed_fwd_confirmed_mm_s);
  b.ms(800);
  REQUIRE(body_speed(r) >= lim::k_wheel_speed_fwd_confirmed_mm_s - 2);
  b.stop_frames();
  const int h0 = r.out().target_cdeg[6];
  CHECK_EQ(cmd_posture(r, pose::TALL), result::OK);
  int t_rest = -1, t_hip = -1, v_at_hip = -1;
  const uint32_t t0 = r.hal.now_ms();
  for (int i = 0; i < 400; ++i) {
    b.tick();
    int el = (int)(r.hal.now_ms() - t0);
    if (t_rest < 0 && body_speed(r) == 0 && r.hal.wheel_mm_s[0] == 0) t_rest = el;
    if (t_hip < 0 && r.out().target_cdeg[6] != h0) { t_hip = el; v_at_hip = (int)r.hal.wheel_mm_s[0]; }
  }
  fprintf(stderr, "  POSTURE TALL at 250 mm/s: wheels at rest %d ms, hips start %d ms (wheel %d mm/s then)\n", t_rest, t_hip,
          v_at_hip);
  CHECK(t_rest > 0 && t_hip > 0);
  CHECK(t_hip >= t_rest);
  CHECK(t_hip <= t_rest + 20);
  CHECK_EQ(r.c.posture(), posture::TALL);
}

// ================================================================ P-14: a cliff sensor whose readings stop
TEST(fix_p14_cliff_sensor_stale_reading_faults) {
  t::Rig r;
  up(r);
  r.tick(10);
  r.hal.inject_cliff_stale[2] = true;  // answers, but its reading number stops (last reading: floor)
  int n = 0;
  while (!fault(r, faults::CLIFF_SENSOR) && n < 100) { r.tick(); ++n; }
  fprintf(stderr, "  cliff sensor stuck on its last reading: CLIFF_SENSOR after %d ms\n", n * 5);
  // no new reading for kCliffStaleMs counts as no answer, then R23's servo_silent_fault_ms; the last
  // reading came up to one sample period before the injection
  CHECK(n * 5 >= (int)(kCliffStaleMs + lim::k_servo_silent_fault_ms) - (int)lim::k_cliff_sample_period_ms);
  CHECK(n * 5 <= (int)(kCliffStaleMs + lim::k_servo_silent_fault_ms) + 5);
  FaultClear fc;
  fc.faults = 1u << faults::CLIFF_SENSOR;
  CHECK_EQ(r.cmd(fc), result::ERR_FAULT_ACTIVE);  // still stale
  r.hal.inject_cliff_stale[2] = false;
  r.tick(4);
  CHECK_EQ(r.cmd(fc), result::OK);
}

// ================================================================ P-17: caps in force at the last clamp
TEST(fix_p17_backoff_at_thermal_slow_within_reverse_cap) {
  t::Rig r;
  r.hal.servo_temp_C = 56;  // SLOW from the start: reverse cap 25 mm/s
  float peak = 0;
  float back = cliff_backoff(r, pose::STAND, 100, [] {}, &peak);
  const float cap = lim::k_wheel_speed_rev_mm_s * lim::k_thermal_slow_pct / 100.0f;
  fprintf(stderr, "  thermal SLOW: back-off reversed %.1f mm at up to %.0f mm/s (cap in force %.0f)\n", back, -peak, cap);
  CHECK(r.c.thermal_step() == thermal_step::SLOW);
  CHECK(-peak <= cap + 0.5f);
  CHECK(back > 5.0f);
}
