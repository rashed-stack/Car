// Posture sequencer (PROTOCOL.md 8.4) and wheel controller (8.5, 8.6) against the simulated plant.
#include "harness.h"

using namespace risha;
using namespace risha::msg;

namespace {
void renew_ticks(t::Rig& r, int n, uint8_t mask = 0xC0) {
  for (int i = 0; i < n; ++i) {
    if (i % 20 == 0) { Renew rn; rn.mask = mask; rn.ttl_ms = 250; r.post(rn); }
    r.tick();
  }
}
int posture_cmd(t::Rig& r, uint8_t p_, uint8_t flags = 0) {
  Posture p;
  p.pose = p_;
  p.ttl_ms = 250;
  p.flags = flags;
  return r.cmd(p);
}
}  // namespace

TEST(sit_to_stand_takes_0_8s_hips_together) {
  t::Rig r;
  r.boot();
  r.hello();
  r.lease(0xC0);
  r.clear();
  uint32_t t0 = r.hal.now_ms();
  CHECK_EQ(posture_cmd(r, pose::STAND), result::OK);
  int maxdiff = 0;
  for (int i = 0; i < 400 && r.c.posture() != posture::STAND; ++i) {
    renew_ticks(r, 1);
    maxdiff = std::max(maxdiff, abs(r.out().target_cdeg[6] - r.out().target_cdeg[7]));
  }
  int took = (int)(r.hal.now_ms() - t0);
  CHECK_EQ(r.c.posture(), posture::STAND);
  CHECK_EQ(maxdiff, 0);
  CHECK(took >= 790 && took <= 900);  // 23.6 deg at 29.5 deg/s, plus servo answer wait
  auto ev = r.events(event::MOTION_END);
  REQUIRE(!ev.empty());
  CHECK_EQ(ev.back().f("a"), posture::STAND);
  CHECK_EQ(ev.back().f("reason"), reason::DONE);
  CHECK_EQ(r.out().target_cdeg[6], lim::k_hip_stand_cdeg);
  fprintf(stderr, "  sit to stand: %d ms (spec 800)\n", took);
}

TEST(sit_to_tall_without_pause_and_back_to_sit) {
  t::Rig r;
  r.boot();
  r.hello();
  r.lease(0xC0);
  posture_cmd(r, pose::TALL);
  int stalls = 0;
  int16_t prev = r.out().target_cdeg[6];
  for (int i = 0; i < 600 && r.c.posture() != posture::TALL; ++i) {
    renew_ticks(r, 1);
    if (r.c.posture() == posture::TRANSITION && r.out().target_cdeg[6] == prev) ++stalls;
    prev = r.out().target_cdeg[6];
  }
  CHECK_EQ(r.c.posture(), posture::TALL);
  CHECK(stalls <= 2);  // no pause at the stand angle
  CHECK_EQ(r.out().target_cdeg[6], lim::k_hip_tall_cdeg);
  // SIT needs no lease and no renewal once started; MOTOR_ENABLE drops 200 ms after arrival
  CHECK_EQ(posture_cmd(r, pose::SIT), result::OK);
  int arrived = -1, me_off = -1;
  for (int i = 0; i < 800; ++i) {
    r.tick();
    if (arrived < 0 && r.out().target_cdeg[6] == lim::k_hip_sit_cdeg) arrived = i;
    if (me_off < 0 && !r.out().motor_enable) me_off = i;
  }
  CHECK(arrived > 0);
  CHECK((me_off - arrived) * (int)kTickMs >= (int)lim::k_motor_enable_off_after_sit_ms - 5);
  CHECK((me_off - arrived) * (int)kTickMs <= (int)lim::k_motor_enable_off_after_sit_ms + 10);
  CHECK_EQ(r.c.posture(), posture::SIT);
  CHECK_EQ(r.inv.violations, 0);
}

TEST(stand_never_moves_core_joints) {
  t::Rig r;
  r.boot();
  r.hello();
  int16_t before[6];
  for (int j = 0; j < 6; ++j) before[j] = r.out().target_cdeg[j];
  r.stand();
  for (int j = 0; j < 6; ++j) CHECK_EQ(r.out().target_cdeg[j], before[j]);
}

TEST(tuck_moves_neck_and_head_to_tuck_pose) {
  t::Rig r;
  r.boot();
  r.hello();
  r.lease(0xFF);
  CHECK_EQ(posture_cmd(r, pose::TUCK), result::OK);
  for (int i = 0; i < 600 && r.c.posture() != posture::TUCK; ++i) renew_ticks(r, 1, 0xFF);
  CHECK_EQ(r.c.posture(), posture::TUCK);
  for (int j = 0; j < 5; ++j) CHECK(abs(r.out().target_cdeg[j] - lim::k_tuck_cdeg[j]) <= 1);
  CHECK_EQ(r.inv.violations, 0);
}

TEST(wheel_compensation_during_hip_swing) {
  // While the arms swing the hub motors turn to keep the body centre still; the rim speed is bounded
  // by the acceleration cap and returns to zero when the change ends.
  t::Rig r;
  r.boot();
  r.hello();
  r.lease(0xC0);
  posture_cmd(r, pose::STAND);
  int peak = 0;
  for (int i = 0; i < 400 && r.c.posture() != posture::STAND; ++i) {
    renew_ticks(r, 1);
    peak = std::max(peak, abs((int)r.out().wheel_mm_s[0]));
    CHECK_EQ(r.out().wheel_mm_s[0], r.out().wheel_mm_s[1]);
  }
  CHECK(peak > 0);
  renew_ticks(r, 60);
  CHECK_EQ(r.out().wheel_mm_s[0], 0);
  fprintf(stderr, "  compensation peak rim speed %d mm/s\n", peak);
}

TEST(wheel_move_bounded_relative_distance) {
  t::Rig r;
  r.boot();
  r.hello();
  r.stand();
  r.lease(0xC0);
  r.clear();
  float s0 = r.hal.travelled_mm;
  WheelMove wm;
  wm.distance_mm = 300;
  wm.speed_mm_s = (uint16_t)lim::k_wheel_speed_fwd_mm_s;  // the cap without floor confirmation (revision B: 200)
  wm.yaw_rate_dps = (uint8_t)lim::k_yaw_rate_dps;  // revision A asked 90; the wire now stops at the table value
  wm.ttl_ms = 250;
  CHECK_EQ(r.cmd(wm), result::OK);
  // revision C: at 150 mm/s the move outlasts the 2 s lease, so the lease is renewed as a brain would
  for (int i = 0; i < 800 && r.motion_end_count(0x80) == 0; ++i) {
    if (i % 200 == 100) r.lease(0xC0);
    else renew_ticks(r, 1);
  }
  auto ev = r.events(event::MOTION_END);
  REQUIRE(!ev.empty());
  CHECK_EQ(ev.back().f("reason"), reason::DONE);
  CHECK(abs((int)ev.back().f("a") - 300) <= 2);
  CHECK(fabsf(r.hal.travelled_mm - s0 - 300.0f) <= 3.0f);
  CHECK(r.out().wheel_mm_s[0] == 0 && r.out().wheel_mm_s[1] == 0);
  fprintf(stderr, "  asked 300 mm: reported %lld, plant moved %.1f mm\n", (long long)ev.back().f("a"), r.hal.travelled_mm - s0);
}

TEST(wheel_move_turn_in_place) {
  t::Rig r;
  r.boot();
  r.hello();
  r.stand();
  r.lease(0xC0);
  r.clear();
  WheelMove wm;
  wm.turn_cdeg = -9000;
  wm.speed_mm_s = 100;
  wm.yaw_rate_dps = (uint8_t)lim::k_yaw_rate_dps;  // the turn-on-the-spot cap (revision B asked 60 of 65)
  wm.ttl_ms = 250;
  r.cmd(wm);
  for (int i = 0; i < 800 && r.motion_end_count(0x80) == 0; ++i) renew_ticks(r, 1);
  auto ev = r.events(event::MOTION_END);
  REQUIRE(!ev.empty());
  CHECK(abs((int)ev.back().f("b") + 9000) <= 50);
  CHECK(abs((int)ev.back().f("a")) <= 2);
}

TEST(intent_lapse_during_stand_runs_reflex_sit) {
  t::Rig r;
  r.boot();
  r.hello();
  r.lease(0xC0);
  r.clear();
  posture_cmd(r, pose::STAND);
  r.ms(400);  // no RENEW: intent 250 ms runs out mid-change
  auto ev = r.events(event::MOTION_END);
  REQUIRE(!ev.empty());
  CHECK_EQ(ev.front().f("reason"), reason::INTENT_EXPIRED);
  for (int i = 0; i < 600 && r.out().motor_enable; ++i) r.tick();
  CHECK_EQ(r.c.posture(), posture::SIT);
  CHECK(!r.out().motor_enable);
}

TEST(halt_hips_mid_change_holds_unknown) {
  t::Rig r;
  r.boot();
  r.hello();
  r.lease(0xC0);
  posture_cmd(r, pose::STAND);
  renew_ticks(r, 60);
  Halt h;
  h.mask = kResHips;
  r.cmd(h);
  int16_t at = r.out().target_cdeg[6];
  r.tick(100);
  CHECK_EQ(r.out().target_cdeg[6], at);
  CHECK_EQ(r.c.posture(), posture::UNKNOWN);
  CHECK(r.out().motor_enable);
}

TEST(world_hold_cancels_torso_pitch_with_h2) {
  // Simplified steady gaze (README): after T, H2 and H3 cancel torso pitch and roll changes.
  t::Rig r;
  r.boot();
  r.hello();
  r.lease(0x1C);
  JointMove jm;
  jm.mask = 0x1C;
  jm.flags = 1;
  jm.duration_ms = 100;
  jm.ttl_ms = 250;
  CHECK_EQ(r.cmd(jm), result::OK);
  renew_ticks(r, 60, 0x1C);
  int16_t h2 = r.out().target_cdeg[3];
  r.hal.pitch_err_cdeg = 500;  // torso pitches 5 deg chest-up
  renew_ticks(r, 60, 0x1C);
  CHECK(abs(r.out().target_cdeg[3] - (h2 - 500)) <= 2);
  CHECK(r.c.active_mask() & 0x08);  // the hold keeps running until its intent ends
  r.hal.pitch_err_cdeg = 0;
  r.ms(400);  // no RENEW
  CHECK_EQ(r.c.active_mask() & 0x1C, 0);
}
