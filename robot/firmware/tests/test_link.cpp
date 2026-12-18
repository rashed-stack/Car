// Link behaviour: hello, checks order, duplicates, heartbeat, telemetry (S1 to S4, S8, S16, S17).
#include "harness.h"

using namespace risha;
using namespace risha::msg;

TEST(boot_answers_only_get_status) {
  t::Rig r;
  // Before the first tick the state is BOOT.
  CHECK_EQ(r.c.state(), state::BOOT);
  Hello h;
  h.proto_major = 1;
  int d = 0;
  CHECK_EQ(r.cmd(h, &d), result::ERR_STATE);  // first tick is still inside boot_settle_ms
  CHECK_EQ(d, 0);
  r.clear();
  r.cmd(GetStatus());
  const t::Rx* s = r.last(ID_STATUS);
  REQUIRE(s);
  CHECK_EQ(s->f("state"), state::BOOT);
  CHECK(s->f("inhibit") & (1 << inhibit::BOOTING));
  CHECK_EQ(s->f("body_type"), 0);
  CHECK_EQ(s->f("identity_status"), identity_status::NOT_PRESENT);
  CHECK(!r.out().motor_enable && !r.out().neck_rail && !r.out().small_servo_rail);
  r.boot();
  CHECK_EQ(r.c.state(), state::SAFE_SIT);
  CHECK(r.out().neck_rail && r.out().small_servo_rail);
  CHECK(r.c.now() - 1000 <= lim::k_boot_max_ms);
}

TEST(s4_hello_ack_report_and_version) {
  t::Rig r;
  r.boot();
  // Protocol 2.0: a brain speaking major version 1 (revision A) is refused; 3 likewise.
  CHECK_EQ(r.hello(1), result::ERR_VERSION);
  CHECK(!r.c.link_up());
  CHECK_EQ(r.hello(3), result::ERR_VERSION);
  CHECK(!r.c.link_up());
  const t::Rx* a = r.last(ID_HELLO_ACK);
  REQUIRE(a);
  CHECK_EQ(a->f("proto_major"), kProtoMajor);
  CHECK_EQ(kProtoMajor, 2);
  CHECK_EQ(a->f("limits_crc32"), lim::kExpectedCrcGlide);  // revision A quoted 0x9BA889B9
  CHECK(a->f("limits_crc32") != 0xCC2DDD83u);              // revision B's table (protocol 2.0) is gone
  // protocol 2.1 (Q22): HELLO_ACK ends with limits_ext_crc32, the generated value
  CHECK_EQ(a->f("limits_ext_crc32"), lim::kExpectedExtCrcGlide);
  CHECK_EQ(a->f("proto_minor"), kProtoMinor);
  CHECK_EQ(a->f("body_type"), body_type::GLIDE);
  CHECK_EQ(a->f("identity_status"), identity_status::OK);
  CHECK_EQ(a->f("build_flags"), (1 << build_flags::DEV_BUILD) | (1 << build_flags::HOST_BUILD));
  CHECK_EQ(a->f("reset_reason"), reset_reason::HOST_BUILD);
  CHECK_EQ(r.hello(kProtoMajor), result::OK);
  CHECK(r.c.link_up());
  CHECK_EQ(r.c.state(), state::READY);
}

TEST(hello_refused_when_brain_alive_line_low) {
  t::Rig r;
  r.boot();
  r.hal.brain_alive = false;
  CHECK_EQ(r.hello(), result::ERR_NO_LINK);
  CHECK(!r.c.link_up());
  r.hal.brain_alive = true;
  CHECK_EQ(r.hello(), result::OK);
}

TEST(s1_every_command_answered_in_one_tick) {
  t::Rig r;
  r.boot();
  r.hello();
  // One tick = 5 ms < ack_deadline_ms (20 ms). Each command below gets exactly one response.
  r.clear();
  CHECK(r.cmd(GetStatus()) == 0);
  CHECK(r.cmd(GetMotionLimits()) == 0);
  GetJointLimits g;
  g.joint = 7;
  CHECK(r.cmd(g) == 0);
  CHECK(r.lease(0x01) == result::OK);
  Renew rn;
  rn.mask = 1;
  rn.ttl_ms = 100;
  CHECK(r.cmd(rn) == result::OK);
  Halt h;
  h.mask = 1;
  CHECK(r.cmd(h) == result::OK);
  Lights l;
  l.pattern = 1;
  l.brightness_pct = 50;
  CHECK(r.cmd(l) == result::OK);
  FaultClear fc;
  fc.faults = 1;
  CHECK(r.cmd(fc) == result::OK);
  CHECK(r.cmd(Stop()) == result::OK);
  // HEARTBEAT gets no answer
  size_t before = r.rx.size();
  r.send(ID_HEARTBEAT, 0, nullptr, 0);
  r.tick();
  for (size_t i = before; i < r.rx.size(); ++i) CHECK(r.rx[i].id != ID_ACK);
}

TEST(s2_check_order_and_refusal_changes_nothing) {
  t::Rig r;
  r.boot();
  // C2 before C3: a LEASE out of range with the link down is ERR_NO_LINK.
  Lease l;
  l.mask = 0;
  l.lease_ms = 5000;
  CHECK_EQ(r.cmd(l), result::ERR_NO_LINK);
  r.hello();
  int d;
  CHECK_EQ(r.cmd(l, &d), result::ERR_RANGE);
  CHECK_EQ(d, 1);
  // C5 before C6..C10: WHEEL_MOVE on a non-GLIDE body
  t::Rig w("wade");
  w.boot();
  w.hello();
  WheelMove wm;
  wm.distance_mm = 100;
  wm.speed_mm_s = 100;
  wm.yaw_rate_dps = 10;
  wm.ttl_ms = 100;
  CHECK_EQ(w.cmd(wm, &d), result::ERR_UNSUPPORTED_BODY);
  CHECK_EQ(d, body_type::WADE);
  // C9 posture before C10 lease: seated WHEEL_MOVE without lease is ERR_POSTURE
  CHECK_EQ(r.cmd(wm, &d), result::ERR_POSTURE);
  CHECK_EQ(d, posture::SIT);
  // C10: JOINT_MOVE without lease
  JointMove jm;
  jm.mask = 0x04;
  jm.target_cdeg[2] = 1000;
  jm.ttl_ms = 200;
  CHECK_EQ(r.cmd(jm, &d), result::ERR_NO_LEASE);
  CHECK_EQ(d, 0x04);
  // a refused command starts nothing
  CHECK_EQ(r.c.active_mask(), 0);
  CHECK_EQ(r.c.lease_mask(), 0);
}

TEST(s3_duplicates_lease_and_wheel_move) {
  t::Rig r;
  r.boot();
  r.hello();
  r.stand();
  REQUIRE(r.c.posture() == posture::STAND);
  // LEASE duplicate: same seq and payload within 500 ms: stored answer, lease not renewed
  Lease l;
  l.mask = 0x80;
  l.lease_ms = 300;
  uint8_t pl[120];
  size_t n = pack(l, pl);
  r.send(ID_LEASE, 200, pl, n);
  r.tick();
  r.ms(200);
  r.clear();
  r.send(ID_LEASE, 200, pl, n);  // retry 200 ms later
  r.tick();
  CHECK_EQ(r.count(ID_ACK), 1);
  r.ms(110);  // 315 ms after the first copy: the lease from the first copy has ended
  CHECK(!(r.c.lease_mask() & 0x80));
  // after 500 ms the same bytes are executed again
  r.ms(300);
  r.send(ID_LEASE, 200, pl, n);
  r.tick();
  CHECK(r.c.lease_mask() & 0x80);
  // WHEEL_MOVE duplicate: one motion, one MOTION_END
  r.lease(0xC0, 2000);
  WheelMove wm;
  wm.distance_mm = 50;
  wm.speed_mm_s = 100;
  wm.yaw_rate_dps = 30;
  wm.ttl_ms = 250;
  n = pack(wm, pl);
  r.clear();
  r.send(ID_WHEEL_MOVE, 77, pl, n);
  r.tick();
  r.send(ID_WHEEL_MOVE, 77, pl, n);
  r.tick();
  CHECK_EQ(r.count(ID_ACK), 2);
  r.ms(240);
  for (int i = 0; i < 6; ++i) {
    Renew rn;
    rn.mask = 0x80;
    rn.ttl_ms = 250;
    r.post(rn);
    r.ms(100);
  }
  CHECK_EQ(r.motion_end_count(0x80), 1);
  auto ev = r.events(event::MOTION_END);
  REQUIRE(!ev.empty());
  CHECK_EQ(ev.back().f("reason"), reason::DONE);
  CHECK(ev.back().f("a") >= 49 && ev.back().f("a") <= 51);
}

TEST(s8_commands_do_not_keep_the_link_alive) {
  t::Rig r;
  r.boot();
  r.hello();
  r.stop_heartbeat();
  for (int i = 0; i < 40; ++i) {
    r.cmd(GetStatus());
    if (!r.c.link_up()) break;
  }
  CHECK(!r.c.link_up());
  CHECK_EQ(r.c.state(), state::SAFE_SIT);
  auto ll = r.events(event::LINK_LOST);
  REQUIRE(ll.size() == 1);
  CHECK(ll[0].f("a") >= 100 && ll[0].f("a") <= 105);
}

TEST(s16_telemetry_rates_and_counters) {
  t::Rig r;
  r.boot();
  r.ms(200);
  CHECK_EQ(r.count(ID_STATE), 0);  // nothing while the link is down
  r.hello();
  r.clear();
  r.ms(1000);
  int st = r.count(ID_STATE), se = r.count(ID_SENSORS);
  CHECK(st >= 99 && st <= 101);
  CHECK(se >= 9 && se <= 11);
  int expect = -1;
  bool consecutive = true;
  for (const t::Rx& x : r.rx)
    if (x.id == ID_STATE) {
      if (expect >= 0 && x.seq != (uint8_t)expect) consecutive = false;
      expect = (uint8_t)(x.seq + 1);
    }
  CHECK(consecutive);
  r.stop_heartbeat();
  r.ms(200);
  r.clear();
  r.ms(500);
  CHECK_EQ(r.count(ID_STATE), 0);
  CHECK_EQ(r.count(ID_SENSORS), 0);
}

TEST(s17_dev_only_messages) {
  t::Rig real("glide", false, false, false);  // production build
  real.boot();
  real.hello();
  SimInput si;
  si.battery_mV = 11000;
  int d;
  CHECK_EQ(real.cmd(si, &d), result::ERR_DEV_ONLY);
  DevHipMove dh;
  dh.ttl_ms = 100;
  CHECK_EQ(real.cmd(dh), result::ERR_DEV_ONLY);
  t::Rig nojump("glide", false, true, true);  // development build without the jumper
  nojump.boot();
  nojump.hello();
  CHECK_EQ(nojump.cmd(dh), result::ERR_DEV_ONLY);
  t::Rig jump("glide", true, true, true);
  jump.boot();
  jump.hello();
  jump.lease(0xC0);
  dh.left_cdeg = 4000;  // clamped to the soft maximum 3300
  dh.right_cdeg = 1000;
  dh.duration_ms = 100;
  CHECK_EQ(jump.cmd(dh, &d), result::OK_CLAMPED);
  CHECK_EQ(d, (1 << clamp_detail_hips::LEFT) | (1 << clamp_detail_hips::DURATION));
}

TEST(hello_while_up_is_a_restart) {
  t::Rig r;
  r.boot();
  r.hello();
  r.stand();
  REQUIRE(r.c.posture() == posture::STAND);
  r.clear();
  CHECK_EQ(r.hello(), result::OK);
  CHECK_EQ(r.events(event::LINK_LOST).size(), 1u);
  CHECK(r.c.link_up());
  // the reflex sit keeps running; hips and wheels are busy until it ends
  CHECK_EQ(r.c.posture(), posture::TRANSITION);
  r.lease(0xC0);
  Posture p;
  p.pose = pose::STAND;
  p.ttl_ms = 100;
  int d;
  CHECK_EQ(r.cmd(p, &d), result::ERR_BUSY);
  CHECK_EQ(d, 0xC0);
  r.ms(1500);
  CHECK_EQ(r.c.posture(), posture::SIT);
}

TEST(transport_close_is_link_loss) {
  t::Rig r;
  r.boot();
  r.hello();
  r.c.transport_closed();
  r.tick();
  CHECK(!r.c.link_up());
  CHECK_EQ(r.c.state(), state::SAFE_SIT);
}

TEST(lights_follow_link) {
  t::Rig r;
  r.boot();
  r.hello();
  Lights l;
  l.pattern = 3;
  l.colour = 2;
  l.brightness_pct = 80;
  l.duration_ms = 0;
  CHECK_EQ(r.cmd(l), result::OK);
  CHECK_EQ(r.out().light_pattern, 3);
  l.duration_ms = 100;
  r.cmd(l);
  r.ms(110);
  CHECK_EQ(r.out().light_pattern, 0);
  l.duration_ms = 0;
  r.cmd(l);
  r.stop_heartbeat();
  r.ms(150);
  CHECK_EQ(r.out().light_pattern, 0);  // link lost: strips off
}
