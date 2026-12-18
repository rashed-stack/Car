// Deviations from PROTOCOL.md found by the integration differential test (robot/integration,
// revision B). Each test fails on the firmware as it was before the fix and names the scenario in
// integration/diff/scenarios_revb.py that showed it over TCP.
#include <algorithm>
#include <cmath>

#include "harness.h"

using namespace risha;
using namespace risha::msg;

namespace {

void up(t::Rig& r) { r.boot(); if (r.hello() != result::OK) ++t::g_fail; }

// Rim speeds of the two wheels as the spine outputs them, and the worst change per tick.
struct RimWatch {
  int prev[2] = {0, 0};
  bool have = false;
  double worst_slow = 0, worst_speedup = 0;  // mm/s2
  void see(const t::Rig& r) {
    const int now[2] = {r.out().wheel_mm_s[0], r.out().wheel_mm_s[1]};
    if (have) {
      for (int w = 0; w < 2; ++w) {
        const int a = prev[w], b = now[w];
        // 1 mm/s of each output is rounding: allowed for, as in the integration check
        const double step = std::max(0.0, std::abs(b - a) - 1.0) / 0.005;
        if ((long)a * b < 0 || std::abs(b) < std::abs(a)) worst_slow = std::max(worst_slow, step);
        else worst_speedup = std::max(worst_speedup, step);
      }
    }
    prev[0] = now[0];
    prev[1] = now[1];
    have = true;
  }
};

double out_yaw_dps(const t::Rig& r) {
  return (r.out().wheel_mm_s[1] - r.out().wheel_mm_s[0]) / (lim::k_track_um / 1000.0) * 57.29577951;
}

int64_t last_wheel_end_b(const t::Rig& r) {
  int64_t b = 0;
  for (auto& e : r.events(event::MOTION_END))
    if (e.f("cmd_id") == ID_WHEEL_MOVE) b = e.f("b");
  return b;
}

}  // namespace

// Scenario b_turn_rate_cap: the yaw cap was turned into a rim speed (81.68 mm/s) and the outputs were
// rounded to the nearest mm/s (82), so the robot turned at 65.25 deg/s, over the 65 deg/s cap (8.5,
// 9.4: a cap is never exceeded), and a 180 deg turn ended 0.9 deg long.
TEST(integ_yaw_cap_not_exceeded_by_output_rounding) {
  t::Rig r;
  up(r);
  r.stand();
  r.lease(0xC0);
  r.clear();
  WheelMove wm;
  wm.turn_cdeg = 18000;
  wm.yaw_rate_dps = (uint8_t)lim::k_yaw_rate_dps;
  wm.speed_mm_s = 100;
  wm.ttl_ms = 250;
  int d = 0;
  CHECK_EQ(r.cmd(wm, &d), result::OK);
  double top = 0;
  for (int i = 0; i < 1400 && r.events(event::MOTION_END).empty(); ++i) {
    if (i % 20 == 0) { Renew rn; rn.mask = 0x80; rn.ttl_ms = 250; r.post(rn); }
    if (i % 200 == 100) r.lease(0xC0); else r.tick();
    top = std::max(top, std::fabs(out_yaw_dps(r)));
  }
  CHECK(top <= (double)lim::k_yaw_rate_dps);
  CHECK(top >= lim::k_yaw_rate_dps - 1.0);
  const int64_t b = last_wheel_end_b(r);
  CHECK(std::llabs(b - 18000) <= 30);  // within 0.3 deg of the asked turn
  // and at thermal step SLOW with a velocity stream
  r.hal.servo_temp_C = 56;
  r.tick(3);
  REQUIRE(r.c.thermal_step() == thermal_step::SLOW);
  WheelVelocity wv;
  wv.yaw_rate_cdps = (int16_t)(lim::k_yaw_rate_dps * 100);
  wv.ttl_ms = 250;
  double top_slow = 0;
  for (int i = 0; i < 300; ++i) {
    if (i % 20 == 0) r.post(wv);
    if (i % 200 == 100) r.lease(0xC0); else r.tick();
    top_slow = std::max(top_slow, std::fabs(out_yaw_dps(r)));
  }
  CHECK(top_slow <= lim::k_yaw_rate_dps * lim::k_thermal_slow_pct / 100.0);
  fprintf(stderr, "  top turning rate %.2f deg/s (cap %d), at SLOW %.2f; 180 deg turn reported b = %lld cdeg\n", top,
          (int)lim::k_yaw_rate_dps, top_slow, (long long)b);
}

// Scenario b_opposite_turn_supersedes (brain FIRMWARE_FINDINGS F-1): a WHEEL_MOVE turning one way
// superseded by one turning the other way set the turn command to the new direction at once. The
// output stage held each tick's change to the brake rate, so the wheels then sped up the other way at
// 2000 mm/s2 (8.5: at most wheel_accel_mm_s2 = 600 when speeding up), and the planner counted rim
// travel the wheels never made: the new 90 deg turn ended about 4 deg short.
TEST(integ_opposite_turn_brakes_first_then_turns) {
  t::Rig r;
  up(r);
  r.stand();
  r.lease(0xC0);
  WheelMove wm;
  wm.turn_cdeg = 9000;
  wm.yaw_rate_dps = (uint8_t)lim::k_yaw_rate_dps;
  wm.speed_mm_s = 100;
  wm.ttl_ms = 250;
  CHECK_EQ(r.cmd(wm), result::OK);
  RimWatch w;
  for (int i = 0; i < 120; ++i) {  // 600 ms: turning at the full rate
    if (i % 20 == 0) { Renew rn; rn.mask = 0x80; rn.ttl_ms = 250; r.post(rn); }
    r.tick();
    w.see(r);
  }
  REQUIRE(std::fabs(out_yaw_dps(r)) >= lim::k_yaw_rate_dps - 1.0);
  r.clear();
  wm.turn_cdeg = -9000;
  CHECK_EQ(r.cmd(wm), result::OK);
  w.see(r);
  bool ended = false;
  for (int i = 0; i < 800 && !ended; ++i) {
    if (i % 20 == 0) { Renew rn; rn.mask = 0x80; rn.ttl_ms = 250; r.post(rn); }
    if (i % 200 == 100) r.lease(0xC0); else r.tick();
    w.see(r);
    for (auto& e : r.events(event::MOTION_END)) ended |= e.f("reason") == reason::DONE;
  }
  CHECK(ended);
  CHECK(w.worst_slow <= lim::k_wheel_brake_mm_s2);
  CHECK(w.worst_speedup <= lim::k_wheel_accel_mm_s2);
  const int64_t b = last_wheel_end_b(r);
  // the old turn carries on for about 1.3 deg while it brakes; then the new one turns 90 deg
  CHECK(b <= -8700 && b >= -9000);
  CHECK_EQ(r.inv.violations, 0);
  fprintf(stderr, "  slowing %.0f, speeding up %.0f mm/s2; second turn b = %lld cdeg\n", w.worst_slow,
          w.worst_speedup, (long long)b);
}

// The same finding for a straight move superseded by one that starts with a turn, a reverse move
// superseded by a forward one, and a turn superseded by a straight move (8.5 acceleration rule; the
// distance must still be driven).
TEST(integ_straight_superseded_by_turn_or_reversal) {
  for (int variant = 0; variant < 3; ++variant) {
    t::Rig r;
    up(r);
    r.stand();
    r.lease(0xC0);
    WheelMove wm;
    if (variant == 1) {
      // Revision C (PROTOCOL.md 13.4): a reverse is a retrace; drive forward first to build the allowance.
      wm.distance_mm = 250;
      wm.speed_mm_s = (uint16_t)lim::k_wheel_speed_fwd_mm_s;
      wm.yaw_rate_dps = (uint8_t)lim::k_yaw_rate_dps;
      wm.ttl_ms = 250;
      r.clear();
      CHECK_EQ(r.cmd(wm), result::OK);
      for (int i = 0; i < 800 && r.motion_end_count(0x80) == 0; ++i) {
        if (i % 20 == 0) { Renew rn; rn.mask = 0x80; rn.ttl_ms = 250; r.post(rn); }
        r.tick();
      }
      REQUIRE(r.c.retrace_allowance_mm() >= 150.0f);
      r.lease(0xC0);
    }
    // revision B: 600 mm forward at 200 mm/s, or -300 mm reverse; revision C: the forward cap without floor
    // confirmation, and a reverse inside the retrace allowance (150 of 200 mm)
    wm.distance_mm = variant == 0 ? 600 : variant == 1 ? -150 : 0;
    wm.turn_cdeg = variant == 2 ? 18000 : 0;
    wm.speed_mm_s = variant == 0 ? (uint16_t)lim::k_wheel_speed_fwd_mm_s : 50;
    wm.yaw_rate_dps = (uint8_t)lim::k_yaw_rate_dps;
    wm.ttl_ms = 250;
    CHECK_EQ(r.cmd(wm), result::OK);
    RimWatch w;
    for (int i = 0; i < 160; ++i) {  // 800 ms: at cruise speed
      if (i % 20 == 0) { Renew rn; rn.mask = 0x80; rn.ttl_ms = 250; r.post(rn); }
      r.tick();
      w.see(r);
    }
    r.clear();
    wm.distance_mm = 100;
    wm.turn_cdeg = variant == 0 ? 4500 : 0;
    wm.speed_mm_s = 100;
    CHECK_EQ(r.cmd(wm), result::OK);
    w.see(r);
    bool ended = false;
    int64_t a = 0, b = 0;
    for (int i = 0; i < 800 && !ended; ++i) {
      if (i % 20 == 0) { Renew rn; rn.mask = 0x80; rn.ttl_ms = 250; r.post(rn); }
      if (i % 200 == 100) r.lease(0xC0); else r.tick();
      w.see(r);
      for (auto& e : r.events(event::MOTION_END))
        if (e.f("reason") == reason::DONE) { ended = true; a = e.f("a"); b = e.f("b"); }
    }
    CHECK(ended);
    CHECK(w.worst_slow <= lim::k_wheel_brake_mm_s2);
    CHECK(w.worst_speedup <= lim::k_wheel_accel_mm_s2);
    if (variant == 0) CHECK(b >= 4400 && b <= 4550);
    if (variant == 2) CHECK(b >= 50 && b <= 250);  // the old turn runs on for about 1.3 deg while it brakes
    // a counts the braking of the old move too (measured from acceptance): forward 100 mm after it
    CHECK(a >= (variant == 0 ? 100 : 95) && a <= 115);
    CHECK_EQ(r.inv.violations, 0);
    fprintf(stderr, "  variant %d: slowing %.0f, speeding up %.0f mm/s2; a = %lld mm, b = %lld cdeg\n", variant,
            w.worst_slow, w.worst_speedup, (long long)a, (long long)b);
  }
}
