// Revision B behaviour (design/rev-b CHANGES.md, protocol 2.0). One test per new rule; each one
// asserts the revision B number or behaviour, so it fails on the revision A firmware. The behaviour
// scenarios of vectors.json are also run end to end over TCP by tools/run_scenarios.py.
#include <algorithm>

#include "harness.h"

using namespace risha;
using namespace risha::msg;

namespace {

// Ticks with the brain renewing intent every 100 ms and the lease every 1000 ms (by simulated time,
// so that calls of one tick at a time keep both alive).
void renew_ticks(t::Rig& r, int n, uint8_t mask) {
  for (int i = 0; i < n; ++i) {
    if (r.hal.now_ms() % 100 == 0) { Renew rn; rn.mask = mask; rn.ttl_ms = 250; r.post(rn); }
    if (r.hal.now_ms() % 1000 == 500) r.lease(mask); else r.tick();
  }
}
int body_speed(t::Rig& r) { return (r.out().wheel_mm_s[0] + r.out().wheel_mm_s[1]) / 2; }
bool seated(t::Rig& r) { return r.c.posture() == posture::SIT && !r.out().motor_enable; }
int posture_cmd(t::Rig& r, uint8_t p_, int* det = nullptr) {
  Posture p;
  p.pose = p_;
  p.ttl_ms = 250;
  return r.cmd(p, det);
}
void up(t::Rig& r) { r.boot(); if (r.hello() != result::OK) ++t::g_fail; }
// Revision C: the top forward speed on the wire (the confirmed-floor cap), read from the generated limits
// (revision B tests drove at 200 mm/s, the revision B cap without floor confirmation).
constexpr int kTop = lim::k_wheel_speed_fwd_confirmed_mm_s;
// Stand, then start a forward WHEEL_VELOCITY at v and run for ms with frames every 100 ms.
void drive(t::Rig& r, int v, int ms) {
  r.stand();
  r.lease(0xC0);
  for (int i = 0; i < ms / 5; ++i) {
    if (i % 20 == 0) { WheelVelocity wv; wv.v_mm_s = (int16_t)v; wv.ttl_ms = 250; r.post(wv); }
    r.tick();
  }
}
// Ticks until the next cliff reading has been taken (readings come every 10 ms in the sim).
void to_reading(t::Rig& r) {
  while ((r.hal.now_ms() - 1000) % (uint32_t)lim::k_cliff_sample_period_ms != 0) r.tick();
}
int count_reflex(t::Rig& r, uint8_t why) {
  int n = 0;
  for (auto& e : r.events(event::REFLEX)) n += e.f("reason") == why;
  return n;
}

}  // namespace

// ---------------------------------------------------------------- cliff: two readings (R10)
TEST(revb_cliff_needs_two_consecutive_readings) {
  t::Rig r;
  up(r);
  drive(r, 100, 600);
  r.clear();
  to_reading(r);
  // one reading beyond the trigger, then floor again: no reflex
  uint8_t drop[4] = {131, 0, 0, 0}, floor_[4] = {0, 0, 0, 0};
  r.sim(0, drop);
  r.tick(2);  // exactly one reading (10 ms) sees the drop
  r.sim(0, floor_);
  r.tick(10);
  CHECK_EQ(count_reflex(r, reason::CLIFF), 0);
  CHECK(!((r.c.inhibit() >> inhibit::CLIFF_BOW) & 1));
  CHECK(r.out().motor_enable && body_speed(r) > 90);
  // two readings in a row: the reflex fires on the second, 10 ms after the first
  to_reading(r);
  uint32_t t0 = r.hal.now_ms();
  r.sim(0, drop);
  int fired = -1;
  for (int i = 0; i < 10 && fired < 0; ++i) {
    r.tick();
    if (count_reflex(r, reason::CLIFF)) fired = (int)(r.hal.now_ms() - t0);
  }
  CHECK(fired >= (int)lim::k_cliff_sample_period_ms && fired <= (int)lim::k_cliff_reaction_ms);
  auto ev = r.events(event::REFLEX);
  REQUIRE(!ev.empty());
  CHECK_EQ(ev.back().f("a"), 1);    // bow left
  CHECK_EQ(ev.back().f("b"), 131);  // the reading
  CHECK_EQ(ev.back().f("mask"), 0xC0);
  fprintf(stderr, "  second reading %d ms after the first; reflex then\n", fired);
}

// ---------------------------------------------------------------- NO_FLOOR (R11) and the mix rule
TEST(revb_no_floor_needs_two_no_readings_and_mix_is_cliff) {
  {
    t::Rig r;
    up(r);
    r.clear();
    to_reading(r);
    uint8_t nr[4] = {0, 0, 255, 0};  // stern left: no reading (glass)
    r.sim(0, nr);
    r.tick(6);
    auto ev = r.events(event::REFLEX);
    REQUIRE(ev.size() == 1);
    CHECK_EQ(ev[0].f("reason"), reason::NO_FLOOR);
    CHECK_EQ(ev[0].f("a"), 4);
    CHECK_EQ(ev[0].f("b"), 255);
    CHECK_EQ(ev[0].f("mask"), 0);  // seated: REFLEX all the same (I-5)
    CHECK((r.c.inhibit() >> inhibit::CLIFF_STERN) & 1);
  }
  {
    t::Rig r;
    up(r);
    r.clear();
    to_reading(r);
    uint8_t a[4] = {0, 0, 0, 255};
    r.sim(0, a);
    r.tick(2);  // one "no reading"
    uint8_t b[4] = {0, 0, 0, 131};
    r.sim(0, b);  // then beyond the trigger: a mix counts as CLIFF
    r.tick(3);
    auto ev = r.events(event::REFLEX);
    REQUIRE(ev.size() == 1);
    CHECK_EQ(ev[0].f("reason"), reason::CLIFF);
    CHECK_EQ(ev[0].f("a"), 8);
  }
}

// ---------------------------------------------------------------- floor confirmation (8.5)
TEST(revb_floor_confirmation_rule) {
  t::Rig r;
  up(r);
  r.tick(10);
  CHECK(r.c.floor_confirmed());  // flat floor out to 1000 mm, bow zones agree with the cliff sensors
  // 1. a zone 12 mm off its expected range (tolerance min(10 mm, 3 %)): not confirmed
  r.hal.depth_zone_bias_mm = 12;
  r.tick(4);
  CHECK(!r.c.floor_confirmed());
  // 2. 9 mm off at a 250 mm range is under 10 mm but over 3 % (7.5 mm): still not confirmed
  r.hal.depth_zone_bias_mm = 9;
  r.tick(4);
  CHECK(!r.c.floor_confirmed());
  r.hal.depth_zone_bias_mm = 5;  // 5 mm is inside both
  r.tick(4);
  CHECK(r.c.floor_confirmed());
  // 3. flat floor only 250 mm ahead: under floor_confirm_mm
  r.hal.depth_floor_mm = 250;
  r.tick(4);
  CHECK(!r.c.floor_confirmed());
  r.hal.depth_floor_mm = 1000;
  r.tick(4);
  CHECK(r.c.floor_confirmed());
  // 4. the camera's bow floor and the bow cliff sensors disagree by more than floor_bow_agree_mm
  r.hal.depth_bow_bias_mm = (int16_t)lim::k_floor_bow_agree_mm;  // exactly at the limit: agrees
  r.tick(4);
  CHECK(r.c.floor_confirmed());
  r.hal.depth_bow_bias_mm = (int16_t)(lim::k_floor_bow_agree_mm + 1);
  r.tick(4);
  CHECK(!r.c.floor_confirmed());
  r.hal.depth_bow_bias_mm = 0;
  r.tick(4);
  CHECK(r.c.floor_confirmed());
  // 5. frames stop arriving: after floor_frame_age_max_ms the confirmation lapses
  // no frame at all for floor_frame_age_max_ms: confirmation lapses
  r.hal.depth_present = false;
  r.tick((int)lim::k_floor_frame_age_max_ms / 5 + 2);
  CHECK(!r.c.floor_confirmed());
  r.hal.depth_present = true;
  r.tick(1);
  CHECK(!r.c.floor_confirmed());  // one new frame is not two
  r.tick(3);
  CHECK(r.c.floor_confirmed());
}

// ---------------------------------------------------------------- floor lost at speed: step brake
TEST(revb_floor_lost_brings_speed_to_200_at_brake_rate) {
  t::Rig r;
  up(r);
  drive(r, lim::k_wheel_speed_fwd_confirmed_mm_s, 800);
  REQUIRE(body_speed(r) >= lim::k_wheel_speed_fwd_confirmed_mm_s - 1);
  r.hal.depth_floor_mm = 65535;
  uint32_t t0 = r.hal.now_ms();
  int t200 = -1;
  for (int i = 0; i < 40; ++i) {
    if (i % 20 == 0) { WheelVelocity wv; wv.v_mm_s = (int16_t)lim::k_wheel_speed_fwd_confirmed_mm_s; wv.ttl_ms = 250; r.post(wv); }
    r.tick();
    if (t200 < 0 && body_speed(r) <= lim::k_wheel_speed_fwd_mm_s) t200 = (int)(r.hal.now_ms() - t0);
  }
  // next frame (<= 10 ms), then 50 mm/s at 2000 mm/s2 = 25 ms
  CHECK(t200 > 0 && t200 <= 10 + 25 + 10);
  CHECK(body_speed(r) >= lim::k_wheel_speed_fwd_mm_s - 2);  // the motion carries on at 200
  CHECK_EQ(r.c.active_mask() & 0x80, 0x80);
  CHECK_EQ(r.inv.violations, 0);
  fprintf(stderr, "  floor lost: at %d mm/s after %d ms\n", (int)lim::k_wheel_speed_fwd_mm_s, t200);
}

// ---------------------------------------------------------------- slope (R24)
TEST(revb_slope_stops_and_sits_above_7_deg) {
  t::Rig r;
  up(r);
  r.stand();
  r.clear();
  r.hal.pitch_err_cdeg = 600;
  r.hal.roll_err_cdeg = 400;  // 7.21 deg combined: e_p^2 + e_r^2 > 700^2
  uint32_t t0 = r.hal.now_ms();
  int fired = -1;
  for (int i = 0; i < 200 && fired < 0; ++i) {
    r.tick();
    if (count_reflex(r, reason::SLOPE)) fired = (int)(r.hal.now_ms() - t0);
  }
  CHECK(fired >= (int)lim::k_slope_persist_ms && fired <= (int)lim::k_slope_persist_ms + 10);
  auto ev = r.events(event::REFLEX);
  REQUIRE(!ev.empty());
  CHECK_EQ(ev.back().f("a"), 600);
  CHECK_EQ(ev.back().f("b"), 400);
  CHECK_EQ(ev.back().f("mask"), 0xC0);
  CHECK((r.c.inhibit() >> inhibit::SLOPE) & 1);
  CHECK(r.c.reflex_sit_running());
  for (int i = 0; i < 400 && !seated(r); ++i) r.tick();
  CHECK(seated(r));
  // 6.5 deg: between clear (6) and stop (7): the bit stays; standing is refused
  r.hal.pitch_err_cdeg = 650;
  r.hal.roll_err_cdeg = 0;
  r.tick(150);
  CHECK((r.c.inhibit() >> inhibit::SLOPE) & 1);
  r.lease(0xC0);
  int d = 0;
  CHECK_EQ(posture_cmd(r, pose::STAND, &d), result::ERR_INHIBIT);
  CHECK_EQ(d, 1 << inhibit::SLOPE);
  // under 6 deg for 500 ms: clears
  r.hal.pitch_err_cdeg = 590;
  uint32_t t1 = r.hal.now_ms();
  int cleared = -1;
  for (int i = 0; i < 200 && cleared < 0; ++i) {
    r.tick();
    if (!((r.c.inhibit() >> inhibit::SLOPE) & 1)) cleared = (int)(r.hal.now_ms() - t1);
  }
  CHECK(cleared >= (int)lim::k_slope_persist_ms && cleared <= (int)lim::k_slope_persist_ms + 10);
  CHECK_EQ(count_reflex(r, reason::SLOPE), 1);
  CHECK_EQ(count_reflex(r, reason::TILT), 0);
}

TEST(revb_slope_not_evaluated_while_held) {
  t::Rig r;
  up(r);
  r.hal.sim_bits = 1u << sim_inputs::GRIP_LEFT;
  r.tick(4);
  REQUIRE(r.c.state() == state::HELD);
  r.hal.pitch_err_cdeg = 900;
  r.tick(200);
  CHECK(!((r.c.inhibit() >> inhibit::SLOPE) & 1));
  CHECK_EQ(count_reflex(r, reason::SLOPE), 0);
}

// ---------------------------------------------------------------- knock profile (8.7)
TEST(revb_knock_profile) {
  t::Rig r;
  up(r);
  r.lease(0x1F);
  r.clear();
  Knock kn;
  kn.taps = 2;
  kn.ttl_ms = 250;
  CHECK_EQ(r.cmd(kn), result::OK);
  int max_n1 = -99999, max_step_final = 0, soft_ticks = 0, prev = r.out().target_cdeg[0];
  bool soft_above = false;
  for (int i = 0; i < 1000 && r.motion_end_count(0x1F) == 0; ++i) {
    renew_ticks(r, 1, 0x1F);
    int n1 = r.out().target_cdeg[0];
    max_n1 = std::max(max_n1, n1);
    if (r.out().torque_cap_permille[0] == lim::k_knock_n1_torque_permille) {
      ++soft_ticks;
      max_step_final = std::max(max_step_final, abs(n1 - prev));
    }
    if (n1 > lim::k_pose_knock_cdeg[0] - lim::k_knock_approach_cdeg && r.out().torque_cap_permille[0] > lim::k_knock_n1_torque_permille && n1 > prev)
      soft_above = true;  // moving up past the approach point without the low torque cap
    prev = n1;
  }
  auto ev = r.events(event::MOTION_END);
  REQUIRE(!ev.empty());
  CHECK_EQ(ev.back().f("reason"), reason::DONE);
  CHECK_EQ(ev.back().f("a"), 2);                       // two taps with contact
  CHECK(max_n1 <= lim::k_env_n1_max_cdeg);             // never past 73.00 deg
  CHECK_EQ(max_n1, lim::k_env_n1_max_cdeg);            // press 3 deg past contact at 72, capped at 73
  CHECK(soft_ticks > 0);
  CHECK(max_step_final <= lim::k_knock_approach_dps * 100 * (int)kTickMs / 1000 + 1);  // <= 10 deg/s
  CHECK(!soft_above);
  for (int j = 0; j < 5; ++j) CHECK(abs(r.out().target_cdeg[j] - lim::k_pose_rest_cdeg[j]) <= 1);  // back at rest
  CHECK_EQ(r.inv.violations, 0);
}

TEST(revb_knock_missed_tap_stops_tapping) {
  // Not the host build: contact only by the lag of N1's measured position, and the ideal plant never
  // lags. N1 reaches 73.00 deg with no contact: the tap is missed and no further taps are made.
  // Revision C bench gate (rules.knock_enabled 0, PROTOCOL.md C4): outside the host build the knock needs a
  // development build with the jumper fitted; without the jumper it is refused with ERR_DEV_ONLY.
  {
    t::Rig nj("glide", false, true, false);
    up(nj);
    nj.lease(0x1F);
    Knock k0;
    k0.taps = 3;
    k0.ttl_ms = 250;
    CHECK_EQ(nj.cmd(k0), result::ERR_DEV_ONLY);
  }
  t::Rig r("glide", true, true, false);
  up(r);
  r.lease(0x1F);
  r.clear();
  Knock kn;
  kn.taps = 3;
  kn.ttl_ms = 250;
  CHECK_EQ(r.cmd(kn), result::OK);
  int peaks = 0, prev = r.out().target_cdeg[0];
  bool rising = false;
  for (int i = 0; i < 1500 && r.motion_end_count(0x1F) == 0; ++i) {
    renew_ticks(r, 1, 0x1F);
    int n1 = r.out().target_cdeg[0];
    if (n1 > prev) rising = true;
    if (n1 < prev && rising && prev >= lim::k_env_n1_max_cdeg) { ++peaks; rising = false; }
    prev = n1;
  }
  auto ev = r.events(event::MOTION_END);
  REQUIRE(!ev.empty());
  CHECK_EQ(ev.back().f("a"), 0);
  CHECK_EQ(peaks, 1);
}

TEST(revb_knock_refused_without_surface) {
  t::Rig r;
  up(r);
  r.lease(0x1F);
  r.hal.depth_floor_mm = 100;  // a surface 100 mm ahead: under knock_surface_min_mm
  r.tick(4);
  Knock kn;
  kn.taps = 1;
  kn.ttl_ms = 250;
  int d = 0;
  CHECK_EQ(r.cmd(kn, &d), result::ERR_NO_SURFACE);
  CHECK_EQ(d, 100);
  r.hal.depth_floor_mm = 65535;
  r.tick(4);
  CHECK_EQ(r.cmd(kn, &d), result::ERR_NO_SURFACE);
  CHECK_EQ(d, 65535);
}

// ---------------------------------------------------------------- stop-button sense latch (D5e)
TEST(revb_stop_button_short_press_latched) {
  for (int latch = 0; latch < 2; ++latch) {
    t::Rig r;
    up(r);
    r.hal.latch_stop_edges = latch != 0;
    r.hal.press_stop_briefly();  // pressed and released between two reads
    r.tick(2);
    if (latch) {
      CHECK((r.c.faults() >> faults::STOP_BUTTON) & 1);
      CHECK_EQ(r.c.state(), state::ESTOP);
    } else {
      CHECK_EQ(r.c.faults(), 0);  // without the latch the press is lost: why the HAL latches it
    }
  }
}

// ---------------------------------------------------------------- brake rate on every path (8.1)
TEST(revb_planned_stop_ramps_emergency_does_not) {
  for (int kind = 0; kind < 2; ++kind) {
    t::Rig r;
    up(r);
    drive(r, kTop, 800);
    REQUIRE(body_speed(r) >= kTop - 1);
    r.clear();
    if (kind == 0) { Halt h; h.mask = 0x80; r.cmd(h); }
    else { Stop s; r.cmd(s); }
    std::vector<int> v;
    v.push_back(body_speed(r));
    for (int i = 0; i < 60 && body_speed(r) != 0; ++i) { r.tick(); v.push_back(body_speed(r)); }
    int first_step = v.size() > 1 ? v[0] - v[1] : 0;
    int stop_ms = (int)(v.size() - 1) * (int)kTickMs;
    int max_step = 0;
    for (size_t i = 1; i < v.size(); ++i) max_step = std::max(max_step, v[i - 1] - v[i]);
    CHECK(max_step <= lim::k_wheel_brake_mm_s2 * (int)kTickMs / 1000 + 1);
    if (kind == 0) {
      // ramped: the first ticks decelerate far less than 2000 mm/s2; at rest after about 200 ms
      CHECK(first_step <= 2);
      CHECK(stop_ms >= (int)lim::k_planned_stop_ramp_ms - 20 && stop_ms <= (int)lim::k_planned_stop_ramp_ms + 20);
      auto ev = r.events(event::MOTION_END);
      REQUIRE(!ev.empty());
      CHECK_EQ(ev.back().f("reason"), reason::HALTED);  // sent at rest
      CHECK(body_speed(r) == 0);
      CHECK(!r.c.emergency_stop_running());
    } else {
      CHECK(first_step >= lim::k_wheel_brake_mm_s2 * (int)kTickMs / 1000 - 1);  // the brake rate from the first tick
      CHECK(stop_ms <= kTop * 1000 / lim::k_wheel_brake_mm_s2 + 10);  // revision B: 200 mm/s, <= 110 ms
    }
    CHECK_EQ(r.inv.violations, 0);
    fprintf(stderr, "  %s: at rest after %d ms, first tick -%d mm/s\n", kind ? "STOP" : "HALT", stop_ms, first_step);
  }
}

// ---------------------------------------------------------------- C13: no neck gesture in an emergency stop
TEST(revb_no_neck_gesture_during_emergency_stop) {
  t::Rig r;
  up(r);
  r.lease(0x9F);
  drive(r, kTop, 800);
  r.lease(0x9F);
  Stop s;
  r.cmd(s);
  REQUIRE(r.c.emergency_stop_running());
  r.lease(0x3F);
  JointMove jm;
  jm.mask = 0x04;
  jm.ttl_ms = 250;
  jm.target_cdeg[2] = 1000;
  int d = 0;
  CHECK_EQ(r.cmd(jm, &d), result::ERR_BUSY);
  CHECK_EQ(d, 0x80);
  jm.mask = 0x20;  // T1 is not a neck or head joint: allowed
  jm.target_cdeg[2] = 0;
  jm.target_cdeg[5] = 500;
  CHECK_EQ(r.cmd(jm, &d), result::OK);
  for (int i = 0; i < 40 && r.c.emergency_stop_running(); ++i) r.tick();
  CHECK(!r.c.emergency_stop_running());
  jm.mask = 0x04;
  jm.target_cdeg[2] = 1000;
  jm.target_cdeg[5] = 0;
  CHECK_EQ(r.cmd(jm, &d), result::OK);
}

// ---------------------------------------------------------------- turning-rate cap (revision B 65 deg/s)
// Renamed in revision C from revb_yaw_rate_65_on_the_wire_and_at_the_wheels: the cap is read from limits.json.
TEST(revb_yaw_rate_cap_on_the_wire_and_at_the_wheels) {
  t::Rig r;
  up(r);
  r.stand();
  r.lease(0xC0);
  WheelMove wm;
  wm.turn_cdeg = 9000;
  wm.yaw_rate_dps = (uint8_t)(lim::k_yaw_rate_dps + 1);
  wm.ttl_ms = 250;
  int d = 0;
  CHECK_EQ(r.cmd(wm, &d), result::ERR_RANGE);  // 66 deg/s: above the table, refused
  WheelVelocity wv;
  wv.yaw_rate_cdps = (int16_t)(lim::k_yaw_rate_dps * 100 + 1);
  wv.ttl_ms = 250;
  CHECK_EQ(r.cmd(wv, &d), result::ERR_RANGE);
  wv.yaw_rate_cdps = (int16_t)(lim::k_yaw_rate_dps * 100);
  CHECK_EQ(r.cmd(wv, &d), result::OK);
  double top = 0;
  for (int i = 0; i < 200; ++i) {
    if (i % 20 == 0) r.post(wv);
    r.tick();
    double yaw = (r.out().wheel_mm_s[1] - r.out().wheel_mm_s[0]) / (lim::k_track_um / 1000.0) * 57.29578;
    top = std::max(top, fabs(yaw));
  }
  CHECK(top <= lim::k_yaw_rate_dps + 1.5);
  CHECK(top >= lim::k_yaw_rate_dps - 3);
  CHECK(lim::k_yaw_rate_dps < 65);  // revision C lowered the turn-on-the-spot cap (the figure is the generated one)
  fprintf(stderr, "  top turning rate %.1f deg/s\n", top);
}

// The wire range above hides the controller's own turning cap. At thermal step SLOW the cap is
// 65 x slow_pct, so a legal 65 deg/s request must be clamped (with a CLAMPED detail) to the lower rate.
TEST(revb_yaw_rate_cap_applied_by_controller_at_slow_step) {
  t::Rig r;
  up(r);
  r.stand();
  r.lease(0xC0);
  r.hal.servo_temp_C = 56;  // thermal step SLOW
  r.tick(3);
  REQUIRE(r.c.thermal_step() == thermal_step::SLOW);
  WheelVelocity wv;
  wv.yaw_rate_cdps = (int16_t)(lim::k_yaw_rate_dps * 100);
  wv.ttl_ms = 250;
  int d = 0;
  CHECK_EQ(r.cmd(wv, &d), result::OK_CLAMPED);  // clamped to the SLOW cap, detail YAW_RATE
  double top = 0;
  for (int i = 0; i < 200; ++i) {
    if (i % 20 == 0) r.post(wv);
    r.tick();
    double yaw = (r.out().wheel_mm_s[1] - r.out().wheel_mm_s[0]) / (lim::k_track_um / 1000.0) * 57.29578;
    top = std::max(top, fabs(yaw));
  }
  const double cap = lim::k_yaw_rate_dps * lim::k_thermal_slow_pct / 100.0;
  CHECK(top <= cap);  // review P-12: was cap + 1.5, which let 32.6 deg/s pass against a 32.5 cap
  CHECK(top >= cap - 3);
  fprintf(stderr, "  SLOW step: top turning rate %.1f deg/s (cap %.1f)\n", top, cap);
}

// ---------------------------------------------------------------- envelope: guard and CURRENT_OUTSIDE
TEST(revb_envelope_guard_ends_joint_moves) {
  t::Rig r;
  up(r);
  r.lease(0x1C);
  JointMove a;
  a.mask = 0x08;
  a.ttl_ms = 250;
  a.target_cdeg[3] = 2800;  // revision C: inside the head clearance band (H2 at most 29 deg, Q23)
  CHECK_EQ(r.cmd(a), result::OK);
  renew_ticks(r, 40, 0x1C);
  a.duration_ms = 2000;
  a.target_cdeg[3] = 0;
  CHECK_EQ(r.cmd(a), result::OK);  // H2 slowly down
  JointMove b;
  b.mask = 0x04;
  b.ttl_ms = 250;
  b.duration_ms = 300;
  b.target_cdeg[2] = 9000;
  CHECK_EQ(r.cmd(b), result::OK);  // H1 fast to 90: end points inside, the combined path is not
  r.clear();
  bool outside = false;
  for (int i = 0; i < 100; ++i) {
    renew_ticks(r, 1, 0x1C);
    int32_t p[5];
    for (int j = 0; j < 5; ++j) p[j] = r.out().target_cdeg[j];
    if (Controller::envelope_violation(p)) outside = true;
  }
  CHECK(!outside);
  auto ev = r.events(event::MOTION_END);
  REQUIRE(ev.size() >= 2);
  CHECK_EQ(ev[0].f("reason"), reason::OUT_OF_ENVELOPE);
  CHECK_EQ(ev[0].f("mask"), 0x08);  // the older motion first
  CHECK_EQ(ev[1].f("reason"), reason::OUT_OF_ENVELOPE);
  CHECK_EQ(ev[1].f("mask"), 0x04);
}

// ---------------------------------------------------------------- spine-owned postures (8.4)
TEST(revb_preen_owned_posture_and_return) {
  t::Rig r;
  up(r);
  r.lease(0x1F);
  r.clear();
  uint32_t t0 = r.hal.now_ms();
  CHECK_EQ(posture_cmd(r, pose::PREEN_LEFT), result::OK);
  int took = -1;
  for (int i = 0; i < 300 && took < 0; ++i) {
    renew_ticks(r, 1, 0x1F);
    if (r.motion_end_count(0x1F)) took = (int)(r.hal.now_ms() - t0);
  }
  CHECK(took >= 455 && took <= 480);  // rest to preen_left: 460 ms (N2 68.3 deg at 150 deg/s)
  auto ev = r.events(event::MOTION_END);
  REQUIRE(!ev.empty());
  CHECK_EQ(ev.back().f("mask"), 0xDF);
  CHECK_EQ(ev.back().f("a"), posture::PREEN_LEFT);
  r.tick(4);
  CHECK_EQ(r.c.posture(), posture::PREEN_LEFT);
  for (int j = 0; j < 5; ++j) CHECK(abs(r.out().target_cdeg[j] - lim::k_pose_preen_left_cdeg[j]) <= 1);
  // N1..H3 refused with CURRENT_OUTSIDE; T1 alone accepted
  r.lease(0x3F);
  JointMove jm;
  jm.mask = 0x04;
  jm.ttl_ms = 250;
  int d = 0;
  CHECK_EQ(r.cmd(jm, &d), result::ERR_OUT_OF_ENVELOPE);
  CHECK_EQ(d, 1 << envelope_violation::CURRENT_OUTSIDE);
  jm.mask = 0x20;
  jm.target_cdeg[5] = 300;
  CHECK_EQ(r.cmd(jm, &d), result::OK);
  r.tick(40);
  CHECK_EQ(r.c.posture(), posture::PREEN_LEFT);  // T1 does not end the posture
  // a reflex does not move the neck out of it (here: bumper)
  // POSTURE SIT returns along the same straight line
  r.clear();
  CHECK_EQ(posture_cmd(r, pose::SIT), result::OK);
  double worst = 0;
  for (int i = 0; i < 200 && r.motion_end_count(0x1F) == 0; ++i) {
    r.tick();
    // distance of the commanded point from the line rest - preen_left, as a fraction of each axis
    double s = (double)(r.out().target_cdeg[1] - lim::k_pose_rest_cdeg[1]) /
               (double)(lim::k_pose_preen_left_cdeg[1] - lim::k_pose_rest_cdeg[1]);
    for (int j = 0; j < 5; ++j) {
      double want = lim::k_pose_rest_cdeg[j] + s * (lim::k_pose_preen_left_cdeg[j] - lim::k_pose_rest_cdeg[j]);
      worst = std::max(worst, fabs(r.out().target_cdeg[j] - want));
    }
  }
  CHECK(worst <= 30);  // within 0.3 deg of the CAD-checked line at every tick
  ev = r.events(event::MOTION_END);
  REQUIRE(!ev.empty());
  CHECK_EQ(ev.back().f("a"), posture::SIT);
  CHECK_EQ(ev.back().f("mask"), 0xDF);
  for (int j = 0; j < 5; ++j) CHECK(abs(r.out().target_cdeg[j] - lim::k_pose_rest_cdeg[j]) <= 1);
  r.lease(0x1F);
  jm.mask = 0x04;
  jm.target_cdeg[5] = 0;
  jm.target_cdeg[2] = 1000;
  CHECK_EQ(r.cmd(jm, &d), result::OK);
  fprintf(stderr, "  rest to preen_left %d ms; return within %.0f cdeg of the line\n", took, worst);
}

TEST(revb_tuck_from_stand_sits_first_and_stop_returns) {
  t::Rig r;
  up(r);
  r.stand();
  r.lease(0x1F);
  r.clear();
  CHECK_EQ(posture_cmd(r, pose::TUCK), result::OK);
  bool neck_moved_while_standing = false;
  for (int i = 0; i < 600 && r.motion_end_count(0x1F) == 0; ++i) {
    renew_ticks(r, 1, 0x1F);
    if (r.out().motor_enable && abs(r.out().target_cdeg[2] - lim::k_pose_rest_cdeg[2]) > 1) neck_moved_while_standing = true;
  }
  CHECK(!neck_moved_while_standing);
  CHECK_EQ(r.c.posture(), posture::TUCK);
  CHECK(!r.out().motor_enable);
  Stop s;
  r.cmd(s);
  for (int i = 0; i < 200; ++i) r.tick();
  for (int j = 0; j < 5; ++j) CHECK(abs(r.out().target_cdeg[j] - lim::k_pose_rest_cdeg[j]) <= 1);
  CHECK_EQ(r.c.posture(), posture::SIT);
}

TEST(revb_posture_values_4_and_5_refused) {
  t::Rig r;
  up(r);
  int d = 0;
  CHECK_EQ(posture_cmd(r, posture::TRANSITION, &d), result::ERR_RANGE);
  CHECK_EQ(d, 1);
  CHECK_EQ(posture_cmd(r, posture::UNKNOWN, &d), result::ERR_RANGE);
  CHECK_EQ(d, 1);
}

// ---------------------------------------------------------------- Wade leg kit: recognised, never driven
TEST(revb_wade_recognised_never_driven) {
  t::Rig r("wade");
  r.boot();
  r.clear();
  CHECK_EQ(r.hello(), result::OK);
  const t::Rx* a = r.last(ID_HELLO_ACK);
  REQUIRE(a);
  CHECK_EQ(a->f("body_type"), body_type::WADE);
  CHECK_EQ(a->f("identity_status"), identity_status::OK);
  CHECK_EQ(r.c.limits_crc(), lim::kExpectedCrcNoHips);
  r.lease(0xFF);
  int d = 0;
  CHECK_EQ(posture_cmd(r, pose::STAND, &d), result::ERR_UNSUPPORTED_BODY);
  CHECK_EQ(d, body_type::WADE);
  WheelMove wm;
  wm.distance_mm = 100;
  wm.speed_mm_s = 100;
  wm.yaw_rate_dps = 30;
  wm.ttl_ms = 250;
  CHECK_EQ(r.cmd(wm, &d), result::ERR_UNSUPPORTED_BODY);
  CHECK_EQ(posture_cmd(r, pose::SIT), result::OK);  // succeeds at once
  CHECK_EQ(posture_cmd(r, pose::TUCK), result::OK);  // moves the neck only
  bool me = false;
  for (int i = 0; i < 300; ++i) {
    renew_ticks(r, 1, 0x1F);
    me = me || r.out().motor_enable || r.out().wheel_torque_on || r.out().torque_on[6] || r.out().torque_on[7];
  }
  CHECK(!me);
  CHECK_EQ(r.c.posture(), posture::TUCK);
  for (int j = 0; j < 5; ++j) CHECK(abs(r.out().target_cdeg[j] - lim::k_pose_tuck_cdeg[j]) <= 1);
}

// ---------------------------------------------------------------- reflex sit at 45 deg/s at any thermal step
TEST(revb_reflex_sit_not_slowed_by_thermal_step) {
  t::Rig r;
  up(r);
  r.stand(pose::TALL);
  r.hal.servo_temp_C = 56;  // SLOW: caps halved, hips 30 deg/s
  r.tick(3);
  REQUIRE(r.c.thermal_step() == thermal_step::SLOW);
  Stop s;
  r.cmd(s);
  int maxstep = 0, prev = r.out().target_cdeg[6];
  for (int i = 0; i < 400 && r.out().motor_enable; ++i) {
    r.tick();
    maxstep = std::max(maxstep, abs(r.out().target_cdeg[6] - prev));
    prev = r.out().target_cdeg[6];
  }
  // 45 deg/s = 22.5 cdeg per tick, over the halved hip cap of 30 deg/s (15 cdeg per tick)
  CHECK(maxstep >= 22 && maxstep <= 23);
  CHECK_EQ(r.inv.violations, 0);  // the invariant checker allows it
  CHECK_EQ(lim::k_hip_reflex_sit_dps, 45);
}

// ---------------------------------------------------------------- rulings I-1 .. I-8 (Rig versions)
TEST(revb_i1_state_change_reasons) {
  t::Rig r;
  up(r);
  r.lease(0x04);
  r.clear();
  JointMove jm;
  jm.mask = 0x04;
  jm.ttl_ms = 250;
  jm.duration_ms = 2000;
  jm.target_cdeg[2] = 9000;
  r.cmd(jm);
  auto sc = r.events(event::STATE_CHANGE);
  REQUIRE(sc.size() == 1);
  CHECK_EQ(sc[0].f("reason"), reason::NONE);  // a command caused it
  // the response comes before the event it causes
  size_t ia = 0, ie = 0;
  for (size_t i = 0; i < r.rx.size(); ++i) {
    if (r.rx[i].id == ID_ACK && !ia) ia = i + 1;
    if (r.rx[i].id == ID_EVENT && !ie) ie = i + 1;
  }
  CHECK(ia && ie && ia < ie);
  // battery LOW and CRITICAL in one tick: FAULT_RAISED, REFLEX, one BATTERY_STEP, STATE_CHANGE (FAULT)
  t::Rig q;
  up(q);
  q.clear();
  q.hal.battery_mV = 9500;
  q.tick(210);
  std::vector<int> kinds;
  for (auto& e : q.events()) kinds.push_back((int)e.f("event"));
  REQUIRE(kinds.size() == 4);
  CHECK_EQ(kinds[0], event::FAULT_RAISED);
  CHECK_EQ(kinds[1], event::REFLEX);
  CHECK_EQ(kinds[2], event::BATTERY_STEP);
  CHECK_EQ(kinds[3], event::STATE_CHANGE);
  CHECK_EQ(q.events(event::STATE_CHANGE)[0].f("reason"), reason::FAULT);
  CHECK_EQ(q.events(event::BATTERY_STEP)[0].f("a"), battery_step::CRITICAL);
}

TEST(revb_i2_sit_ends_when_motor_enable_goes_low) {
  t::Rig r;
  up(r);
  r.stand();
  r.clear();
  posture_cmd(r, pose::SIT);
  int end_tick = -1, me_low_tick = -1;
  for (int i = 0; i < 400; ++i) {
    r.tick();
    if (end_tick < 0 && r.motion_end_count(0xC0)) end_tick = i;
    if (me_low_tick < 0 && !r.out().motor_enable) me_low_tick = i;
    if (end_tick >= 0 && me_low_tick >= 0) break;
  }
  CHECK(end_tick >= 0 && end_tick == me_low_tick);
  CHECK(me_low_tick * 5 >= 990 && me_low_tick * 5 <= 1020);  // 800 + 200 ms
}

TEST(revb_i3_posture_change_not_odometry) {
  t::Rig r;
  up(r);
  r.stand(pose::TALL);
  r.tick(20);
  const t::Rx* s = r.last(ID_STATE);
  REQUIRE(s);
  CHECK_EQ(s->f("odom_x_mm"), 0);
  CHECK_EQ(s->f("odom_y_mm"), 0);
  CHECK(r.hal.travelled_mm > 1.0f);  // the wheels did turn to keep the contact in place
}

TEST(revb_i4_travel_cap_at_rest) {
  t::Rig r;
  up(r);
  r.stand();
  r.lease(0xC0);
  r.clear();
  float start = r.hal.travelled_mm;
  int ended = -1;
  for (int i = 0; i < 2400 && ended < 0; ++i) {
    if (i % 20 == 0) { WheelVelocity wv; wv.v_mm_s = (int16_t)kTop; wv.ttl_ms = 250; r.post(wv); }
    if (i % 200 == 199) r.lease(0xC0); else r.tick();
    for (auto& e : r.events(event::MOTION_END))
      if (e.f("reason") == reason::TRAVEL_CAP) ended = (int)e.f("a");
  }
  CHECK(ended >= 990 && ended <= 1000);
  CHECK_EQ(body_speed(r), 0);  // at rest when it is sent
  r.tick(40);
  CHECK(r.hal.travelled_mm - start <= lim::k_travel_per_command_mm);
}

TEST(revb_i6_abandoned_stand_reports_transition) {
  t::Rig r;
  up(r);
  r.lease(0xC0);
  r.clear();
  Posture p;
  p.pose = pose::STAND;
  p.ttl_ms = 100;
  r.cmd(p);
  r.tick(30);
  auto ev = r.events(event::MOTION_END);
  REQUIRE(!ev.empty());
  CHECK_EQ(ev[0].f("reason"), reason::INTENT_EXPIRED);
  CHECK_EQ(ev[0].f("a"), posture::TRANSITION);
}

TEST(revb_i7_whole_bus_silent_joint_minus_one) {
  t::Rig r;
  up(r);
  r.clear();
  r.hal.sim_bits = 1u << sim_inputs::SERVO_BUS_SILENT;
  r.tick(15);
  auto ev = r.events(event::FAULT_RAISED);
  REQUIRE(ev.size() == 1);
  CHECK_EQ(ev[0].f("a"), faults::SERVO_BUS);
  CHECK_EQ(ev[0].f("b"), -1);
  t::Rig q;
  up(q);
  q.clear();
  q.hal.inject_servo_silent[3] = true;  // one servo: its index
  q.tick(15);
  auto e2 = q.events(event::FAULT_RAISED);
  REQUIRE(e2.size() == 1);
  CHECK_EQ(e2[0].f("b"), 3);
  // thermal tie: every servo at 56 C, the lowest index is named
  t::Rig w;
  up(w);
  w.clear();
  w.hal.servo_temp_C = 56;
  w.tick(2);
  auto e3 = w.events(event::THERMAL_STEP);
  REQUIRE(e3.size() == 1);
  CHECK_EQ(e3[0].f("mask"), 1);
}

TEST(revb_i8_host_boot_300_ms) {
  t::Rig r;  // the harness boots in 50 ms; the host program sets host_boot_ms
  CHECK_EQ(lim::k_host_boot_ms, 300);
  SimHal h;
  Controller* c = new Controller();
  BuildConfig cfg;
  cfg.dev_build = cfg.host_build = true;
  cfg.boot_settle_ms = (uint32_t)lim::k_host_boot_ms;
  c->begin(&h, cfg, &h);
  int ticks = 0;
  while (c->state() == state::BOOT && ticks < 1000) { h.advance(5); c->tick(); ++ticks; }
  CHECK_EQ(ticks * 5, 300);
  delete c;
}

// ---------------------------------------------------------------- brain lost, 20 runs per case
// From the last heartbeat the spine received to seated with MOTOR_ENABLE low, against brain_lost_sit_ms.
// The runs differ in where the last heartbeat falls against the 10 ms sensor readings, the 50 ms
// heartbeat period and the 100 ms intent renewals (0 to 95 ms in 5 ms steps).
// Revision C (Q21): the wheels move only standing, so the revision B case (driving tall at 250 mm/s) cannot
// happen: WHEEL_VELOCITY in TALL is refused (ERR_POSTURE). The two worst allowed cases are run instead:
// tall and parked (the longest hip travel) and standing at the top speed; each within the brain-side
// budget heartbeat_lost_ms + worst_case_reflex_sit_ms (1,400 ms) and the spec's brain_lost_sit_ms.
TEST(revb_brain_lost_from_tall_250_20_runs) {
  const int budget = (int)lim::k_heartbeat_lost_ms + (int)lim::k_worst_case_reflex_sit_ms;
  for (int tall = 1; tall >= 0; --tall) {
  std::vector<int> total;
  for (int run = 0; run < 20; ++run) {
    t::Rig r;
    up(r);
    r.stand(tall ? pose::TALL : pose::STAND);
    REQUIRE(r.c.posture() == (tall ? posture::TALL : posture::STAND));
    r.lease(0xC0);
    const int top = tall ? 0 : kTop;
    if (tall) {
      WheelVelocity no;
      no.v_mm_s = (int16_t)kTop;
      no.ttl_ms = 250;
      int det = -1;
      CHECK_EQ(r.cmd(no, &det), result::ERR_POSTURE);  // revision C: no driving in TALL
      CHECK_EQ(det, posture::TALL);
    }
    int i = 0;
    for (; i < 200 + run; ++i) {
      if (top && i % 20 == 0) { WheelVelocity wv; wv.v_mm_s = (int16_t)top; wv.ttl_ms = 250; r.post(wv); }
      r.tick();
    }
    REQUIRE(body_speed(r) >= top - 2);
    uint32_t t_last = r.last_hb;
    r.stop_heartbeat();
    int done = -1, t_lost = -1, t_wheels0 = -1, t_hip0 = -1, t_hip1 = -1;
    const int hip_start = r.out().target_cdeg[6];
    for (int k = 0; k < 800 && done < 0; ++k, ++i) {
      if (top && i % 20 == 0) { WheelVelocity wv; wv.v_mm_s = (int16_t)top; wv.ttl_ms = 250; r.post(wv); }  // the brain's
      r.tick();                                                                // motion stream carries on
      const int el = (int)(r.hal.now_ms() - t_last);
      if (t_lost < 0 && !r.c.link_up()) t_lost = el;
      if (t_lost >= 0 && t_wheels0 < 0 && body_speed(r) == 0) t_wheels0 = el;
      if (t_hip0 < 0 && r.out().target_cdeg[6] != hip_start) t_hip0 = el;
      if (t_hip1 < 0 && r.out().target_cdeg[6] == lim::k_hip_sit_cdeg) t_hip1 = el;
      if (seated(r)) done = (int)(r.hal.now_ms() - t_last);
    }
    if (run == 0)
      fprintf(stderr, "  where the time goes (ms from the last heartbeat): link lost %d, wheels at 0 mm/s %d, hips start %d, "
              "hips at the sit angle %d (%.1f deg at %d deg/s), MOTOR_ENABLE low %d\n", t_lost, t_wheels0, t_hip0, t_hip1,
              (hip_start - lim::k_hip_sit_cdeg) / 100.0, (int)lim::k_hip_reflex_sit_dps, done);
    CHECK(done > 0 && done <= (int)lim::k_brain_lost_sit_ms);
    CHECK(done <= budget);
    CHECK_EQ(r.inv.violations, 0);
    total.push_back(done);
  }
  std::sort(total.begin(), total.end());
  fprintf(stderr, "  %s: last heartbeat to seated, motors off: min %d ms, median %d ms, max %d ms (budget %d ms, limit %d ms)\n",
          tall ? "tall, parked" : "standing at the top speed", total.front(), (total[9] + total[10]) / 2, total.back(),
          budget, (int)lim::k_brain_lost_sit_ms);
  }
}
