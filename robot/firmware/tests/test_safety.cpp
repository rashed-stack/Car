// One named test per rule in spec.json safety_limits (and the reflex rows of PROTOCOL.md 13.2 that
// implement them). Each test injects the condition through the simulated hardware, then asserts the
// resulting state, the motor outputs and the time the spine took to react. Every tick also runs the
// harness's output invariants (soft range, per-tick joint and wheel steps, caps, ESTOP power).
#include "harness.h"

using namespace risha;
using namespace risha::msg;

namespace {

// Ticks with the brain's local behaviour renewing intent every 100 ms and the lease every 1000 ms.
struct Keeper {
  t::Rig& r;
  uint8_t mask;
  int n = 0;
  void tick() {
    if (mask && n % 20 == 0) {
      Renew rn;
      rn.mask = mask;
      rn.ttl_ms = 250;
      r.post(rn);
    }
    if (mask && n % 200 == 199) r.lease(mask);  // lease() ticks once itself
    else r.tick();
    ++n;
  }
  void ms(int m) { for (int i = 0; i < m / 5; ++i) tick(); }
  // Ticks until pred() holds; returns elapsed ms, or -1 after max_ms.
  template <class F> int until(F pred, int max_ms) {
    uint32_t t0 = r.hal.now_ms();
    while ((int)(r.hal.now_ms() - t0) <= max_ms) {
      if (pred()) return (int)(r.hal.now_ms() - t0);
      tick();
    }
    return -1;
  }
};

// Revision C: the top forward speed the wire allows (the confirmed-floor cap), read from the generated limits.
constexpr int kTop = lim::k_wheel_speed_fwd_confirmed_mm_s;

bool seated(t::Rig& r) { return r.c.posture() == posture::SIT && !r.out().motor_enable; }
bool wheels_stopped(t::Rig& r) { return r.out().wheel_mm_s[0] == 0 && r.out().wheel_mm_s[1] == 0; }
int body_speed(t::Rig& r) { return (r.out().wheel_mm_s[0] + r.out().wheel_mm_s[1]) / 2; }

// Boot, HELLO, stand, then start a long forward WHEEL_MOVE and run until it reaches speed.
void drive_forward(t::Rig& r, Keeper& k, uint16_t speed = (uint16_t)kTop, uint8_t pose_ = pose::STAND) {
  r.boot();
  r.hello();
  r.stand(pose_);
  r.lease(0xC0);
  WheelMove wm;
  wm.distance_mm = 1000;
  wm.speed_mm_s = speed;
  wm.yaw_rate_dps = (uint8_t)lim::k_yaw_rate_dps;  // revision A asked 90; the wire now stops at the table value
  wm.ttl_ms = 250;
  r.cmd(wm);
  k.mask = 0xC0;
  k.ms(600);
}

int last_reflex_reason(t::Rig& r) {
  auto ev = r.events(event::REFLEX);
  return ev.empty() ? -1 : (int)ev.back().f("reason");
}

}  // namespace

// ---------------------------------------------------------------- joint_range (R1)
TEST(joint_range_soft_clamp) {
  // Every joint at once to 2 deg past its soft maximum. That point is outside the neck and head
  // envelope (revision B, check C14), so the clamp is tested with the development jumper, where C14
  // and the envelope guard are off by rule (PROTOCOL.md 8.12) and only R1 stands between the command
  // and the servos.
  t::Rig r("glide", true);
  r.boot();
  r.hello();
  REQUIRE(r.lease(0x3F) == result::OK);
  JointMove jm;
  jm.mask = 0x3F;
  jm.duration_ms = 0;
  jm.ttl_ms = 250;
  for (int j = 0; j < 6; ++j) jm.target_cdeg[j] = lim::kJoints[j].hard_max_cdeg;  // 2 deg past soft max
  int d = 0;
  CHECK_EQ(r.cmd(jm, &d), result::OK_CLAMPED);
  Keeper k{r, 0x3F};
  k.ms(3000);
  for (int j = 0; j < 6; ++j) {
    CHECK(r.out().target_cdeg[j] <= lim::kJoints[j].max_cdeg);
    CHECK(r.out().target_cdeg[j] >= lim::kJoints[j].max_cdeg - 1);  // reaches the soft limit, no further
  }
  CHECK_EQ(r.inv.violations, 0);
}

// ---------------------------------------------------------------- joint_speed_deg_s (R2)
TEST(joint_speed_capped) {
  t::Rig r;
  r.boot();
  r.hello();
  r.lease(0x3F);
  JointMove jm;
  jm.mask = 0x04;  // H1 300 deg/s
  jm.duration_ms = 1;  // asks for far more than the cap
  jm.ttl_ms = 250;
  jm.target_cdeg[2] = 9000;
  r.cmd(jm);
  Keeper k{r, 0x3F};
  int t = k.until([&] { return r.out().target_cdeg[2] >= 9000; }, 2000);
  // 90 deg at 300 deg/s takes 300 ms at the least
  CHECK(t >= 290);
  CHECK(t <= 400);
  CHECK_EQ(r.inv.violations, 0);
  fprintf(stderr, "  H1 0 -> 90 deg took %d ms (cap gives 300)\n", t);
}

// ---------------------------------------------------------------- torque (R3)
TEST(torque_caps_programmed) {
  t::Rig r;
  r.boot();
  // neck: 50 % of stall; small servos: 600 mA
  CHECK_EQ(r.out().torque_cap_permille[0], 500);
  CHECK_EQ(r.out().torque_cap_permille[1], 500);
  for (int j = 2; j < 6; ++j) CHECK_EQ(r.out().current_cap_mA[j], 600);
  r.hello();
  r.lease(0xC0);
  Posture p;
  p.pose = pose::STAND;
  p.ttl_ms = 250;
  r.cmd(p);
  Keeper k{r, 0xC0};
  k.ms(100);
  CHECK(r.out().motor_enable);
  CHECK_EQ(r.out().torque_cap_permille[6], 600);  // extending: standing fraction 0.6
  CHECK_EQ(r.out().torque_cap_permille[7], 600);
  k.until([&] { return r.c.posture() == posture::STAND; }, 3000);
  p.pose = pose::SIT;
  r.cmd(p);
  k.ms(50);
  CHECK_EQ(r.c.posture(), posture::TRANSITION);
  CHECK_EQ(r.out().torque_cap_permille[6], 250);  // retracting: 0.25
  CHECK_EQ(r.out().torque_cap_permille[7], 250);
  CHECK_EQ(r.inv.violations, 0);
}

// ---------------------------------------------------------------- torque.stall_ms_to_limp (R4)
TEST(stall_goes_limp_and_latches) {
  t::Rig r;
  r.boot();
  r.hello();
  r.lease(0x3F);
  JointMove jm;
  jm.mask = 0x01;
  jm.duration_ms = 2000;
  jm.ttl_ms = 250;
  jm.target_cdeg[0] = 5000;
  r.cmd(jm);
  Keeper k{r, 0x3F};
  k.ms(100);
  r.hal.inject_stall[0] = true;
  int t = k.until([&] { return (r.c.faults() >> faults::SERVO_STALL) & 1; }, 1000);
  CHECK(t >= 95 && t <= 115);
  CHECK(!r.out().torque_on[0]);  // limp
  CHECK_EQ(r.c.state(), state::FAULT);
  CHECK_EQ(r.c.active_mask() & 0x01, 0);
  // latch: still set after the cause goes, until FAULT_CLEAR
  r.hal.inject_stall[0] = false;
  k.ms(500);
  CHECK((r.c.faults() >> faults::SERVO_STALL) & 1);
  FaultClear fc;
  fc.faults = 1u << faults::SERVO_STALL;
  CHECK_EQ(r.cmd(fc), result::OK);
  CHECK_EQ(r.c.faults(), 0);
  CHECK(r.out().torque_on[0]);  // holds where it is
  fprintf(stderr, "  stall to limp: %d ms (spec 100)\n", t);
}

// ---------------------------------------------------------------- servo_temperature_C.slow (R5)
TEST(thermal_slow_halves_caps) {
  t::Rig r;
  r.boot();
  r.hello();
  r.hal.servo_temp_C = 55;
  r.tick(2);
  CHECK_EQ(r.c.thermal_step(), thermal_step::SLOW);
  CHECK((r.c.inhibit() >> inhibit::THERMAL_SLOW) & 1);
  CHECK(!r.events(event::THERMAL_STEP).empty());
  // H1 90 deg now takes at least 600 ms (150 deg/s)
  r.lease(0x3F);
  JointMove jm;
  jm.mask = 0x04;
  jm.duration_ms = 1;
  jm.ttl_ms = 250;
  jm.target_cdeg[2] = 9000;
  r.cmd(jm);
  Keeper k{r, 0x3F};
  int t = k.until([&] { return r.out().target_cdeg[2] >= 9000; }, 3000);
  CHECK(t >= 580);
  // hysteresis: 53 C keeps SLOW, 52 C leaves it
  r.hal.servo_temp_C = 53;
  r.tick(2);
  CHECK_EQ(r.c.thermal_step(), thermal_step::SLOW);
  r.hal.servo_temp_C = 51;
  r.tick(2);
  CHECK_EQ(r.c.thermal_step(), thermal_step::NORMAL);
}

// ---------------------------------------------------------------- servo_temperature_C.sit (R5)
TEST(thermal_sit_aborts_and_sits) {
  t::Rig r;
  Keeper k{r, 0};
  drive_forward(r, k);
  REQUIRE(body_speed(r) > 150);
  const int v0 = body_speed(r);  // the top speed (revision B: 200 mm/s, checked < 190)
  r.clear();
  r.hal.servo_temp_C = 62;
  int tb = k.until([&] { return body_speed(r) < v0 - 10; }, 200);
  CHECK(tb >= 0 && tb <= 10);
  CHECK_EQ(r.c.thermal_step(), thermal_step::SIT);
  int ts = k.until([&] { return seated(r); }, 3000);
  CHECK(ts > 0 && ts <= (int)lim::k_brain_lost_sit_ms);
  CHECK_EQ(last_reflex_reason(r), reason::THERMAL);
  // standing is refused while the step is SIT
  r.lease(0xC0);
  Posture p;
  p.pose = pose::STAND;
  p.ttl_ms = 250;
  CHECK_EQ(r.cmd(p), result::ERR_INHIBIT);
  CHECK_EQ(r.inv.violations, 0);
}

// ---------------------------------------------------------------- servo_temperature_C.cut (R5)
TEST(thermal_cut_torque_off_fault) {
  t::Rig r;
  r.boot();
  r.hello();
  r.hal.inject_temp_C[3] = 68;  // H2
  r.tick(2);
  CHECK((r.c.faults() >> faults::SERVO_OVERTEMP) & 1);
  CHECK(!r.out().torque_on[3]);
  CHECK(r.out().torque_on[2]);
  CHECK_EQ(r.c.state(), state::FAULT);
  // clear refused at 55 C, accepted under 52 C
  r.hal.inject_temp_C[3] = 55;
  r.tick(2);
  FaultClear fc;
  fc.faults = 1u << faults::SERVO_OVERTEMP;
  CHECK(r.cmd(fc) != result::OK);
  CHECK((r.c.faults() >> faults::SERVO_OVERTEMP) & 1);
  r.hal.inject_temp_C[3] = 50;
  r.tick(2);
  CHECK_EQ(r.cmd(fc), result::OK);
  CHECK_EQ(r.c.faults(), 0);
}

// ---------------------------------------------------------------- wheels.speed_m_s (R6)
TEST(wheel_speed_capped_without_floor_confirmation) {
  t::Rig r;
  r.hal.depth_floor_mm = 100;  // floor not confirmed 300 mm ahead
  Keeper k{r, 0};
  r.boot();
  r.hello();
  r.stand();
  r.lease(0xC0);
  WheelMove wm;
  wm.distance_mm = 1000;
  wm.speed_mm_s = (uint16_t)lim::k_wheel_speed_fwd_confirmed_mm_s;  // the most the wire allows (revision A: 350)
  wm.yaw_rate_dps = (uint8_t)lim::k_yaw_rate_dps;  // revision A asked 90; the wire now stops at the table value
  wm.ttl_ms = 250;
  int d = 0;
  CHECK_EQ(r.cmd(wm, &d), result::OK_CLAMPED);
  k.mask = 0xC0;
  int top = 0;
  for (int i = 0; i < 400; ++i) { k.tick(); top = std::max(top, body_speed(r)); }
  CHECK(top <= lim::k_wheel_speed_fwd_mm_s);
  CHECK(top >= lim::k_wheel_speed_fwd_mm_s - 2);
  CHECK_EQ(r.inv.violations, 0);
}

// ---------------------------------------------------------------- wheels.speed_floor_confirmed_m_s
TEST(wheel_speed_floor_confirmed_cap) {
  t::Rig r;  // sim default: floor confirmed 1000 mm ahead
  Keeper k{r, 0};
  drive_forward(r, k, (uint16_t)lim::k_wheel_speed_fwd_confirmed_mm_s);  // revision A asked 350
  int top = 0;
  for (int i = 0; i < 300; ++i) { k.tick(); top = std::max(top, body_speed(r)); }
  CHECK(top <= lim::k_wheel_speed_fwd_confirmed_mm_s);
  CHECK(top >= lim::k_wheel_speed_fwd_confirmed_mm_s - 2);
  // the floor stops being confirmed: speed comes down to the normal cap at the brake rate
  r.hal.depth_floor_mm = 100;
  k.ms(300);
  CHECK(body_speed(r) <= lim::k_wheel_speed_fwd_mm_s);
  CHECK_EQ(r.inv.violations, 0);
}

// ---------------------------------------------------------------- wheels.reverse_m_s
TEST(wheel_reverse_capped) {
  t::Rig r;
  Keeper k{r, 0};
  r.boot();
  r.hello();
  r.stand();
  r.lease(0xC0);
  // Revision C (PROTOCOL.md 13.4): a reverse is a retrace. Drive forward first to build the allowance, then
  // reverse all of it at the most the wire allows.
  WheelMove fw;
  fw.distance_mm = 400;
  fw.speed_mm_s = (uint16_t)kTop;
  fw.yaw_rate_dps = 30;
  fw.ttl_ms = 250;
  r.clear();
  REQUIRE(r.cmd(fw) == result::OK);
  k.mask = 0xC0;
  k.until([&] { return r.motion_end_count(0x80) > 0; }, 5000);
  REQUIRE((int)r.c.retrace_allowance_mm() >= lim::rules::retrace_allowance_max_mm - 1);
  WheelMove wm;
  wm.distance_mm = (int16_t)-(int)r.c.retrace_allowance_mm();
  wm.speed_mm_s = (uint16_t)lim::k_wheel_speed_fwd_confirmed_mm_s;  // the most the wire allows (revision A: 350)
  wm.yaw_rate_dps = (uint8_t)lim::k_yaw_rate_dps;  // revision A asked 90; the wire now stops at the table value
  wm.ttl_ms = 250;
  CHECK_EQ(r.cmd(wm), result::OK_CLAMPED);
  int low = 0;
  for (int i = 0; i < 300; ++i) { k.tick(); low = std::min(low, body_speed(r)); }
  CHECK(low >= -lim::k_wheel_speed_rev_mm_s);
  CHECK(low <= -lim::k_wheel_speed_rev_mm_s + 2);
  CHECK_EQ(r.inv.violations, 0);
}

// ---------------------------------------------------------------- wheels.accel_m_s2
TEST(wheel_acceleration_capped) {
  t::Rig r;
  Keeper k{r, 0};
  r.boot();
  r.hello();
  r.stand();
  r.lease(0xC0);
  WheelMove wm;
  wm.distance_mm = 1000;
  wm.speed_mm_s = (uint16_t)kTop;
  wm.yaw_rate_dps = (uint8_t)lim::k_yaw_rate_dps;  // revision A asked 90; the wire now stops at the table value
  wm.ttl_ms = 250;
  r.cmd(wm);
  k.mask = 0xC0;
  int t = k.until([&] { return body_speed(r) >= kTop - 1; }, 2000);
  // the top speed at wheel_accel takes kTop / accel at the least (revision B: 200 mm/s, 333 ms, checked >= 320)
  const int least = kTop * 1000 / lim::k_wheel_accel_mm_s2;
  CHECK(t >= least - 13);
  int maxstep = 0, prev = body_speed(r);
  for (int i = 0; i < 100; ++i) { k.tick(); maxstep = std::max(maxstep, abs(body_speed(r) - prev)); prev = body_speed(r); }
  CHECK(maxstep <= lim::k_wheel_accel_mm_s2 * (int)kTickMs / 1000 + 1);
  fprintf(stderr, "  0 -> %d mm/s took %d ms (cap gives %d)\n", kTop, t, least);
}

// ---------------------------------------------------------------- wheels.brake_m_s2
TEST(wheel_brake_on_stop) {
  t::Rig r;
  Keeper k{r, 0};
  drive_forward(r, k);
  REQUIRE(body_speed(r) >= kTop - 1);
  Stop s;
  r.cmd(s);
  int t = k.until([&] { return wheels_stopped(r); }, 1000);
  // the top speed at the brake rate (revision B: 200 mm/s at 2000 mm/s2, 100 ms, checked <= 110)
  CHECK(t >= 0 && t <= kTop * 1000 / lim::k_wheel_brake_mm_s2 + 10);
  int ts = k.until([&] { return seated(r); }, 3000);
  CHECK(ts >= 0);
  CHECK_EQ(r.inv.violations, 0);
  fprintf(stderr, "  STOP: wheels at rest after %d ms (spec 100), seated %d ms later\n", t, ts);
}

// ---------------------------------------------------------------- wheels.yaw_rate_deg_s
TEST(wheel_yaw_rate_capped) {
  t::Rig r;
  Keeper k{r, 0};
  r.boot();
  r.hello();
  r.stand();
  r.lease(0xC0);
  WheelMove wm;
  wm.turn_cdeg = 18000;
  wm.yaw_rate_dps = (uint8_t)lim::k_yaw_rate_dps;  // revision A asked 90; the wire now stops at the table value
  wm.speed_mm_s = 100;
  wm.ttl_ms = 250;
  r.cmd(wm);
  k.mask = 0xC0;
  double top = 0;
  for (int i = 0; i < 300; ++i) {
    k.tick();
    double yaw = (r.out().wheel_mm_s[1] - r.out().wheel_mm_s[0]) / (lim::k_track_um / 1000.0) * 57.29578;
    top = std::max(top, fabs(yaw));
  }
  CHECK(top <= lim::k_yaw_rate_dps + 1.5);
  CHECK(top >= lim::k_yaw_rate_dps - 3);
  CHECK_EQ(r.inv.violations, 0);
}

// ---------------------------------------------------------------- wheels.travel_per_command_m (R7)
TEST(wheel_travel_cap_ends_velocity_run) {
  t::Rig r;
  r.boot();
  r.hello();
  r.stand();
  r.lease(0xC0);
  r.clear();
  float start = r.hal.travelled_mm;
  int seen = -1;
  for (int i = 0; i < 2400 && seen < 0; ++i) {  // 12 s
    if (i % 20 == 0) {
      WheelVelocity wv;
      wv.v_mm_s = (int16_t)kTop;
      wv.ttl_ms = 250;
      r.post(wv);
    }
    if (i % 200 == 199) r.lease(0xC0); else r.tick();
    for (auto& e : r.events(event::MOTION_END))
      if (e.f("reason") == reason::TRAVEL_CAP) seen = i;
  }
  REQUIRE(seen >= 0);
  float done = r.hal.travelled_mm - start;
  r.tick(40);
  float after = r.hal.travelled_mm - start;
  CHECK(done <= lim::k_travel_per_command_mm + 5);
  CHECK(done >= lim::k_travel_per_command_mm - 5);
  CHECK(wheels_stopped(r));
  CHECK(after <= lim::k_travel_per_command_mm + 15);  // braking distance only
  fprintf(stderr, "  velocity run ended at %.1f mm, at rest at %.1f mm\n", done, after);
}

// ---------------------------------------------------------------- command_expiry.spine_frame_ms (R8)
TEST(intent_expiry_brakes) {
  t::Rig r;
  Keeper k{r, 0};
  drive_forward(r, k);
  r.clear();
  k.mask = 0;  // stop renewing
  // Revision B: intent expiry is a planned stop. Braking starts within the 250 ms intent, the
  // deceleration ramps from 0 to the brake rate over planned_stop_ramp_ms, and MOTION_END comes when
  // the wheels are at rest (PROTOCOL.md 8.1, 11.3).
  int tb = k.until([&] { return body_speed(r) < kTop - 1; }, 1000);
  CHECK(tb >= 0 && tb <= 250 + 10);
  int t = k.until([&] { return r.motion_end_count(0x80) > 0; }, 1000);
  CHECK(t >= 0 && t <= (int)lim::k_planned_stop_ramp_ms + 10);
  auto me = r.events(event::MOTION_END);
  REQUIRE(!me.empty());
  CHECK_EQ(me.back().f("reason"), reason::INTENT_EXPIRED);
  CHECK(wheels_stopped(r));
  CHECK(r.out().motor_enable);  // intent expiry brakes; it does not sit
  CHECK_EQ(r.inv.violations, 0);
}

// ---------------------------------------------------------------- command_expiry.bodyd_lease_s (R9)
TEST(lease_expiry_ends_motion) {
  t::Rig r;
  r.boot();
  r.hello();
  r.stand();
  r.lease(0xC0, 2000);
  uint32_t t_lease = r.hal.now_ms();
  WheelMove wm;
  wm.distance_mm = 1000;
  wm.speed_mm_s = (uint16_t)kTop;
  wm.yaw_rate_dps = (uint8_t)lim::k_yaw_rate_dps;  // revision A asked 90; the wire now stops at the table value
  wm.ttl_ms = 250;
  r.cmd(wm);
  r.clear();
  int ended = -1;
  for (int i = 0; i < 800 && ended < 0; ++i) {  // renew intent only, never the lease
    if (i % 20 == 0) { Renew rn; rn.mask = 0xC0; rn.ttl_ms = 250; r.post(rn); }
    r.tick();
    for (auto& e : r.events(event::MOTION_END))
      if (e.f("reason") == reason::LEASE_EXPIRED) ended = (int)(r.hal.now_ms() - t_lease);
  }
  // Revision B: a planned stop from the top speed; MOTION_END at rest, planned_stop_ramp_ms after expiry.
  CHECK(ended >= 2000 && ended <= 2000 + (int)lim::k_planned_stop_ramp_ms + 10);
  CHECK_EQ(r.c.lease_mask(), 0);
  CHECK(wheels_stopped(r));
  fprintf(stderr, "  lease ran out %d ms after LEASE\n", ended);
}

// ---------------------------------------------------------------- cliff.trigger (R10)
TEST(cliff_bow_stops_backs_off_and_sits) {
  t::Rig r;
  Keeper k{r, 0};
  drive_forward(r, k);
  r.clear();
  uint8_t c[4] = {120, 0, 0, 0};  // bow left sees a drop
  r.sim(0, c);
  int t = k.until([&] { return (r.c.inhibit() >> inhibit::CLIFF_BOW) & 1; }, 200);
  CHECK(t >= 0 && t <= (int)lim::k_cliff_persist_ms + 5);
  int tb = k.until([&] { return body_speed(r) < 195; }, 50);
  CHECK(tb >= 0 && tb <= 5);  // brakes in the tick the bit sets
  int ts = k.until([&] { return seated(r); }, 3000);
  CHECK(ts >= 0);
  CHECK_EQ(last_reflex_reason(r), reason::CLIFF);
  CHECK(r.motion_end_count(0x80) >= 1);
  fprintf(stderr, "  cliff bit after %d ms, seated after %d more ms\n", t, tb + ts);
  // posture commands are blocked while the bit stays set
  r.lease(0xC0);
  WheelMove wm;
  wm.distance_mm = 100;
  wm.speed_mm_s = 100;
  wm.yaw_rate_dps = (uint8_t)lim::k_yaw_rate_dps;  // revision A asked 90; the wire now stops at the table value
  wm.ttl_ms = 250;
  CHECK(r.cmd(wm) != result::OK);
  CHECK_EQ(r.inv.violations, 0);
}

TEST(cliff_trigger_depends_on_pose) {
  // A reading that is floor when seated is not floor when tall: 50 mm triggers bow at sit (44.0)
  // but not at tall (88.2).
  t::Rig r;
  r.boot();
  r.hello();
  r.stand(pose::TALL);
  REQUIRE(r.c.posture() == posture::TALL);
  uint8_t c[4] = {50, 50, 0, 0};
  r.sim(0, c);
  r.tick(10);
  CHECK(!((r.c.inhibit() >> inhibit::CLIFF_BOW) & 1));
  t::Rig s;
  s.boot();
  s.hello();
  s.sim(0, c);
  s.tick(10);
  CHECK((s.c.inhibit() >> inhibit::CLIFF_BOW) & 1);
}

// ---------------------------------------------------------------- cliff.no_reading (R11)
TEST(cliff_no_reading_acts_as_cliff) {
  t::Rig r;
  Keeper k{r, 0};
  drive_forward(r, k);
  r.clear();
  uint8_t c[4] = {0, 0, 255, 0};  // stern left: no reading
  r.sim(0, c);
  int t = k.until([&] { return (r.c.inhibit() >> inhibit::CLIFF_STERN) & 1; }, 200);
  CHECK(t >= 0 && t <= 15);
  int ts = k.until([&] { return seated(r); }, 3000);
  CHECK(ts >= 0);
  CHECK_EQ(last_reflex_reason(r), reason::NO_FLOOR);
}

// ---------------------------------------------------------------- tilt (R13)
TEST(tilt_stops_and_sits) {
  t::Rig r;
  Keeper k{r, 0};
  drive_forward(r, k);
  r.clear();
  r.hal.pitch_err_cdeg = 1600;  // 16 deg off the pose's pitch
  int t = k.until([&] { return (r.c.inhibit() >> inhibit::TILT) & 1; }, 500);
  CHECK(t >= (int)lim::k_tilt_persist_ms - 5 && t <= (int)lim::k_tilt_persist_ms + 10);
  CHECK(body_speed(r) < kTop);
  r.hal.pitch_err_cdeg = 0;
  int ts = k.until([&] { return seated(r); }, 3000);
  CHECK(ts >= 0);
  CHECK_EQ(last_reflex_reason(r), reason::TILT);
  fprintf(stderr, "  tilt detected after %d ms (spec 100)\n", t);
  // 14 deg does not trigger
  t::Rig q;
  q.boot();
  q.hello();
  q.hal.roll_err_cdeg = 1400;
  q.tick(60);
  CHECK(!((q.c.inhibit() >> inhibit::TILT) & 1));
}

// ---------------------------------------------------------------- free_fall_or_pick_up (R14)
TEST(pickup_low_acceleration_holds) {
  t::Rig r;
  Keeper k{r, 0};
  drive_forward(r, k);
  int16_t hip = r.out().target_cdeg[6];
  r.clear();
  r.sim(1u << sim_inputs::LOW_ACCELERATION);
  int t = k.until([&] { return r.c.state() == state::HELD; }, 500);
  CHECK(t >= (int)lim::k_pickup_persist_ms - 5 && t <= (int)lim::k_pickup_persist_ms + 10);
  CHECK(!r.out().wheel_torque_on);  // wheels off, no torque
  CHECK(wheels_stopped(r));
  CHECK_EQ(r.out().torque_cap_permille[0], lim::k_neck_soft_torque_permille);  // neck soft
  CHECK_EQ(r.out().torque_cap_permille[1], lim::k_neck_soft_torque_permille);
  k.ms(500);
  CHECK_EQ(r.out().target_cdeg[6], hip);  // hips hold
  CHECK(r.out().motor_enable);
  // put down: 1 s later HELD clears, then the deferred sit runs
  r.sim(0);
  int tc = k.until([&] { return r.c.state() != state::HELD; }, 3000);
  CHECK(tc >= (int)lim::k_held_clear_ms - 5 && tc <= (int)lim::k_held_clear_ms + 10);
  CHECK_EQ(r.out().torque_cap_permille[0], 500);  // neck caps restored
  CHECK_EQ(r.out().target_cdeg[6], hip);            // joints hold where they are (no sit was deferred)
  CHECK(!r.out().wheel_torque_on || wheels_stopped(r));
  fprintf(stderr, "  held after %d ms (spec 60); released after %d ms\n", t, tc);
}

TEST(pickup_wheel_load_gone_while_standing) {
  t::Rig r;
  r.boot();
  r.hello();
  r.stand();
  r.sim(1u << sim_inputs::WHEEL_LOAD_GONE);
  r.tick(2);
  CHECK_EQ(r.c.state(), state::HELD);
  CHECK(!r.out().wheel_torque_on);
}

TEST(pickup_grip_touched) {
  t::Rig r;
  r.boot();
  r.hello();
  r.sim(1u << sim_inputs::GRIP_RIGHT);
  r.tick(2);
  CHECK_EQ(r.c.state(), state::HELD);
  CHECK((r.c.inhibit() >> inhibit::HELD) & 1);
  // no joint is driven anywhere while held
  r.lease(0x3F);
  JointMove jm;
  jm.mask = 0x04;
  jm.ttl_ms = 250;
  jm.target_cdeg[2] = 3000;
  CHECK(r.cmd(jm) != result::OK);
}

// ---------------------------------------------------------------- hand_on_back (R15)
TEST(hand_on_back_sits) {
  t::Rig r;
  Keeper k{r, 0};
  drive_forward(r, k);
  r.clear();
  r.sim(1u << sim_inputs::TOUCH_BACK);
  int tb = k.until([&] { return body_speed(r) < 195; }, 100);
  CHECK(tb >= 0 && tb <= 10);
  int ts = k.until([&] { return seated(r); }, 3000);
  CHECK(ts >= 0 && ts <= (int)lim::k_brain_lost_sit_ms);
  CHECK_EQ(last_reflex_reason(r), reason::BACK_TOUCH);
}

// ---------------------------------------------------------------- bumper (R12; spec sensors)
TEST(bumper_stops_forward_drive_without_sit) {
  t::Rig r;
  Keeper k{r, 0};
  drive_forward(r, k);
  r.clear();
  r.sim(1u << sim_inputs::BUMPER_LEFT);
  int t = k.until([&] { return wheels_stopped(r); }, 500);
  CHECK(t >= 0 && t <= 110);
  CHECK(r.out().motor_enable);
  CHECK_EQ(r.c.posture(), posture::STAND);
  CHECK_EQ(last_reflex_reason(r), reason::BUMPER);
}

// ---------------------------------------------------------------- brain_heartbeat (R17)
TEST(heartbeat_loss_sits_within_1500ms_from_tall) {
  t::Rig r;
  Keeper k{r, 0};
  // Revision C: the wheels move only standing (rules.travel_posture_mask), so in TALL the robot is parked:
  // a WHEEL_MOVE is refused with ERR_POSTURE (detail TALL), and the brain-lost sit starts from rest.
  // (Revision B drove in TALL at 250 mm/s here; the standing top-speed case is in revb_brain_lost_from_tall_250_20_runs
  // and the sweep ctrl_q21_brain_lost_sweep.)
  r.boot();
  r.hello();
  r.stand(pose::TALL);
  REQUIRE(r.c.posture() == posture::TALL);
  r.lease(0xC0);
  WheelMove wm;
  wm.distance_mm = 500;
  wm.speed_mm_s = (uint16_t)kTop;
  wm.yaw_rate_dps = 30;
  wm.ttl_ms = 250;
  int det = -1;
  CHECK_EQ(r.cmd(wm, &det), result::ERR_POSTURE);
  CHECK_EQ(det, posture::TALL);
  k.mask = 0xC0;
  k.ms(100);
  r.clear();
  uint32_t t_last = r.last_hb;
  r.stop_heartbeat();
  k.mask = 0;
  int tl = k.until([&] { return !r.c.link_up(); }, 500);
  int lost_after = (int)(r.hal.now_ms() - t_last);
  CHECK(lost_after >= (int)lim::k_heartbeat_lost_ms && lost_after <= (int)lim::k_heartbeat_lost_ms + 5);
  CHECK_EQ(body_speed(r), 0);  // parked: nothing to brake
  int ts = k.until([&] { return seated(r); }, 3000);
  CHECK(ts >= 0 && ts <= (int)lim::k_brain_lost_sit_ms);
  // and from the last heartbeat itself (the stricter clock): seated with MOTOR_ENABLE low
  CHECK(ts >= 0 && lost_after + ts <= (int)lim::k_brain_lost_sit_ms);
  CHECK_EQ(r.c.state(), state::SAFE_SIT);
  k.ms(1500);
  for (int j = 0; j < 6; ++j) CHECK_EQ(r.out().target_cdeg[j], lim::k_neck_rest_cdeg[j]);
  CHECK(!r.events(event::LINK_LOST).empty());
  CHECK_EQ(r.inv.violations, 0);
  fprintf(stderr, "  link lost %d ms after last heartbeat (tick %d); seated %d ms after loss (limit %d)\n",
          lost_after, tl, ts, (int)lim::k_brain_lost_sit_ms);
}

TEST(brain_alive_line_low_is_link_loss) {
  t::Rig r;
  Keeper k{r, 0};
  r.boot();
  r.hello();
  r.hal.brain_alive = false;
  int t = k.until([&] { return !r.c.link_up(); }, 200);
  CHECK(t >= (int)lim::k_brain_alive_low_ms - 5 && t <= (int)lim::k_brain_alive_low_ms + 5);
  auto ev = r.events(event::LINK_LOST);
  REQUIRE(!ev.empty());
  CHECK_EQ(ev.back().f("reason"), reason::BRAIN_ALIVE_LINE);
}

// ---------------------------------------------------------------- battery.sit_and_dock_only_percent (R18)
TEST(battery_low_sits_and_dock_only) {
  t::Rig r;
  Keeper k{r, 0};
  drive_forward(r, k);
  r.clear();
  r.hal.battery_pct = 15;
  int t = k.until([&] { return r.c.battery_step() == battery_step::LOW; }, 2000);
  CHECK(t >= (int)lim::k_battery_persist_ms - 5 && t <= (int)lim::k_battery_persist_ms + 10);
  CHECK(k.until([&] { return seated(r); }, 3000) >= 0);
  CHECK_EQ(last_reflex_reason(r), reason::BATTERY);
  // only DOCK_APPROACH may stand
  r.lease(0xC0);
  Posture p;
  p.pose = pose::STAND;
  p.ttl_ms = 250;
  CHECK_EQ(r.cmd(p), result::ERR_INHIBIT);
  p.flags = 1u << motion_flags::DOCK_APPROACH;
  CHECK_EQ(r.cmd(p), result::OK);
}

TEST(battery_low_voltage_sits) {
  t::Rig r;
  r.boot();
  r.hello();
  r.stand();
  r.hal.battery_mV = 10200;
  r.ms(1020);
  CHECK_EQ(r.c.battery_step(), battery_step::LOW);
}

// ---------------------------------------------------------------- battery.rails_off_V (R19)
TEST(battery_critical_rails_off) {
  t::Rig r;
  r.boot();
  r.hello();
  r.stand();
  r.hal.battery_mV = 9600;
  Keeper k{r, 0};
  int t = k.until([&] { return (r.c.faults() >> faults::BATTERY_CRITICAL) & 1; }, 2000);
  CHECK(t >= 995 && t <= 1010);
  CHECK(!r.out().motor_enable);
  CHECK(!r.out().neck_rail);
  CHECK(!r.out().small_servo_rail);
  CHECK_EQ(r.c.state(), state::FAULT);
  FaultClear fc;
  fc.faults = 1u << faults::BATTERY_CRITICAL;
  CHECK(r.cmd(fc) != result::OK);  // still 9600 mV
  r.hal.battery_mV = 11000;
  r.tick();
  CHECK_EQ(r.cmd(fc), result::OK);
  r.tick(2);
  CHECK(r.out().neck_rail && r.out().small_servo_rail);
  CHECK(!r.out().motor_enable);
  CHECK_EQ(r.c.posture(), posture::SIT);
}

// ---------------------------------------------------------------- unknown_body (R20)
TEST(unknown_body_refuses_all_motion) {
  const char* bodies[] = {"unknown", "none", "wade"};
  for (const char* b : bodies) {
    t::Rig r(b);
    r.boot();
    CHECK_EQ(r.hello(), result::OK);  // works as a seated talker
    r.lease(0xC0);
    Posture p;
    p.pose = pose::STAND;
    p.ttl_ms = 250;
    CHECK(r.cmd(p) != result::OK);
    WheelVelocity wv;
    wv.v_mm_s = 100;
    wv.ttl_ms = 250;
    CHECK(r.cmd(wv) != result::OK);
    DevHipMove dh;
    dh.left_cdeg = dh.right_cdeg = 2000;
    dh.ttl_ms = 250;
    CHECK(r.cmd(dh) != result::OK);
    r.tick(200);
    CHECK(!r.out().motor_enable);
    if (strcmp(b, "wade") != 0) CHECK((r.c.inhibit() >> inhibit::BODY_UNKNOWN) & 1);
    CHECK_EQ(r.inv.violations, 0);
  }
}

TEST(body_removed_after_boot_latches_for_ever) {
  t::Rig r;
  Keeper k{r, 0};
  drive_forward(r, k);
  r.sim(1u << sim_inputs::BODY_REMOVED);
  r.tick();
  CHECK((r.c.faults() >> faults::BODY_CHANGED) & 1);
  CHECK(!r.out().motor_enable);
  r.sim(0);
  r.tick(5);
  FaultClear fc;
  fc.faults = 1u << faults::BODY_CHANGED;
  CHECK(r.cmd(fc) != result::OK);
  CHECK((r.c.faults() >> faults::BODY_CHANGED) & 1);
}

// ---------------------------------------------------------------- stop_button (R21)
TEST(stop_button_cuts_power_until_cleared) {
  t::Rig r;
  Keeper k{r, 0};
  drive_forward(r, k);
  r.clear();
  r.sim(1u << sim_inputs::STOP_BUTTON);
  r.tick();
  CHECK_EQ(r.c.state(), state::ESTOP);
  CHECK(!r.out().motor_enable && !r.out().neck_rail && !r.out().small_servo_rail);
  CHECK(wheels_stopped(r));
  CHECK_EQ(r.c.active_mask(), 0);
  CHECK_EQ(r.c.lease_mask(), 0);
  // clear refused while pressed
  FaultClear fc;
  fc.faults = 1u << faults::STOP_BUTTON;
  CHECK(r.cmd(fc) != result::OK);
  // released: power stays off until FAULT_CLEAR
  r.sim(0);
  r.tick(100);
  CHECK_EQ(r.c.state(), state::ESTOP);
  CHECK(!r.out().motor_enable && !r.out().neck_rail && !r.out().small_servo_rail);
  CHECK_EQ(r.cmd(fc), result::OK);
  r.tick(2);
  CHECK(r.out().neck_rail && r.out().small_servo_rail && !r.out().motor_enable);
  CHECK_EQ(r.c.posture(), posture::SIT);
  CHECK_EQ(r.c.state(), state::READY);
  CHECK_EQ(r.inv.violations, 0);
}

// ---------------------------------------------------------------- hatch_switch (R16)
TEST(hatch_open_sits) {
  t::Rig r;
  Keeper k{r, 0};
  drive_forward(r, k);
  r.clear();
  r.sim(1u << sim_inputs::HATCH_OPEN);
  int ts = k.until([&] { return seated(r); }, 3000);
  CHECK(ts >= 0 && ts <= (int)lim::k_brain_lost_sit_ms);
  CHECK_EQ(last_reflex_reason(r), reason::HATCH);
  r.lease(0xC0);
  Posture p;
  p.pose = pose::STAND;
  p.ttl_ms = 250;
  CHECK_EQ(r.cmd(p), result::ERR_INHIBIT);
}

// ---------------------------------------------------------------- idle_rule (R22)
TEST(idle_sits_after_20s) {
  t::Rig r;
  Keeper k{r, 0};
  r.boot();
  r.hello();
  r.stand();
  REQUIRE(r.c.posture() == posture::STAND);
  r.clear();
  k.until([&] { return r.c.posture() != posture::STAND; }, 25000);
  // Revision C: stand() also waits out the wheel start settle; the idle time runs from the end of the hip move.
  int t = (int)(r.hal.now_ms() - r.stand_done_ms);
  CHECK(t >= (int)lim::k_idle_sit_s * 1000 - 20 && t <= (int)lim::k_idle_sit_s * 1000 + 10);
  CHECK(k.until([&] { return seated(r); }, 3000) >= 0);
  CHECK_EQ(last_reflex_reason(r), reason::IDLE);
}

// ---------------------------------------------------------------- R23 (servo / sensor silence)
TEST(servo_silent_faults_and_sits) {
  t::Rig r;
  Keeper k{r, 0};
  drive_forward(r, k);
  r.hal.inject_servo_silent[3] = true;
  int t = k.until([&] { return (r.c.faults() >> faults::SERVO_BUS) & 1; }, 500);
  CHECK(t >= (int)lim::k_servo_silent_fault_ms - 5 && t <= (int)lim::k_servo_silent_fault_ms + 10);
  CHECK_EQ(r.c.state(), state::FAULT);
  CHECK(k.until([&] { return seated(r); }, 3000) >= 0);
  r.hal.inject_servo_silent[3] = false;
  r.tick(2);
  FaultClear fc;
  fc.faults = 1u << faults::SERVO_BUS;
  CHECK_EQ(r.cmd(fc), result::OK);
}

TEST(imu_and_cliff_sensor_silent_fault) {
  t::Rig r;
  r.boot();
  r.hello();
  r.hal.inject_imu_silent = true;
  r.ms(60);
  CHECK((r.c.faults() >> faults::IMU) & 1);
  t::Rig s;
  s.boot();
  s.hello();
  s.hal.inject_cliff_silent[2] = true;
  s.ms(60);
  CHECK((s.c.faults() >> faults::CLIFF_SENSOR) & 1);
}

// ---------------------------------------------------------------- fault latch
TEST(fault_latch_needs_explicit_clear_after_cause_gone) {
  t::Rig r;
  r.boot();
  r.hello();
  r.hal.inject_imu_silent = true;
  r.ms(60);
  REQUIRE((r.c.faults() >> faults::IMU) & 1);
  FaultClear fc;
  fc.faults = 1u << faults::IMU;
  CHECK(r.cmd(fc) != result::OK);  // cause still there
  r.hal.inject_imu_silent = false;
  r.tick(100);
  CHECK((r.c.faults() >> faults::IMU) & 1);  // cause gone, still latched
  CHECK_EQ(r.c.state(), state::FAULT);
  fc.faults = 0;
  r.cmd(fc);
  CHECK((r.c.faults() >> faults::IMU) & 1);  // a clear that does not name it changes nothing
  fc.faults = 1u << faults::IMU;
  CHECK_EQ(r.cmd(fc), result::OK);
  CHECK_EQ(r.c.faults(), 0);
}

TEST(self_test_failure_latches) {
  t::Rig r;
  r.hal.inject_self_test_fail = true;
  r.c = Controller();
  BuildConfig cfg;
  cfg.dev_build = cfg.host_build = true;
  r.c.begin(&r.hal, cfg, &r.hal);
  r.boot();
  r.tick(10);
  CHECK_EQ(r.c.state(), state::FAULT);
  CHECK((r.c.faults() >> faults::SELF_TEST) & 1);
  CHECK(!r.out().motor_enable);
}

// ---------------------------------------------------------------- 14.1 bit 10 INTERNAL (watchdog-class)
TEST(loop_overrun_latches_internal_fault) {
  t::Rig r;
  Keeper k{r, 0};
  drive_forward(r, k);
  r.hal.advance(15);  // this tick comes 20 ms after the last: overran by three ticks
  r.tick();
  CHECK((r.c.faults() >> faults::INTERNAL) & 1);
  CHECK_EQ(r.c.state(), state::FAULT);
  CHECK_EQ(r.c.lease_mask(), 0);  // every lease revoked; the reflex sit now owns HIPS and WHEELS
  CHECK(k.until([&] { return seated(r); }, 3000) >= 0);
  // a 10 ms gap (two ticks) is tolerated
  t::Rig q;
  q.boot();
  q.hal.advance(5);
  q.tick();
  CHECK(!((q.c.faults() >> faults::INTERNAL) & 1));
  // final audit F1: an 11 ms gap (above two ticks) latches INTERNAL; the earlier rule tolerated up to 15 ms
  t::Rig u;
  u.boot();
  u.hal.advance(6);
  u.tick();
  CHECK((u.c.faults() >> faults::INTERNAL) & 1);
  FaultClear fc;
  fc.faults = 1u << faults::INTERNAL;
  CHECK(r.cmd(fc) != result::OK);  // never clears; reset the spine
}

// ---------------------------------------------------------------- integration regressions (2026-12-03)
// Found by the differential run against the Python virtual controller (robot/integration/REPORT.md).
// R19 with a low charge also fires R18 in the same tick. MOTOR_ENABLE goes low for the fault, so the
// robot is seated: the R18 sit must do nothing (13.1), not show TRANSITION with HIPS and WHEELS active
// for a tick. And when FAULT_CLEAR clears BATTERY_CRITICAL the battery step changes, so EVENT
// BATTERY_STEP must follow (10.3).
TEST(battery_critical_no_sit_and_step_event_on_clear) {
  t::Rig r;
  r.boot();
  r.hello();
  r.stand();
  r.hal.battery_mV = 9500;
  r.hal.battery_pct = 5;
  Keeper k{r, 0};
  int t = k.until([&] { return (r.c.faults() >> faults::BATTERY_CRITICAL) & 1; }, 2000);
  CHECK(t > 0);
  CHECK(!r.out().motor_enable);
  CHECK_EQ(r.c.posture(), posture::SIT);
  CHECK_EQ(r.c.active_mask(), 0);
  r.tick(4);
  CHECK_EQ(r.c.posture(), posture::SIT);
  CHECK_EQ(r.c.battery_step(), battery_step::CRITICAL);
  r.hal.battery_mV = 11800;
  r.hal.battery_pct = 76;
  r.tick(2);
  r.clear();
  FaultClear fc;
  fc.faults = 1u << faults::BATTERY_CRITICAL;
  CHECK_EQ(r.cmd(fc), result::OK);
  r.tick(2);
  CHECK_EQ(r.c.battery_step(), battery_step::NORMAL);
  auto steps = r.events(event::BATTERY_STEP);
  REQUIRE(steps.size() == 1);
  CHECK_EQ(steps[0].f("a"), battery_step::NORMAL);
}
