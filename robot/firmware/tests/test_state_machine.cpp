// PROTOCOL.md section 12: the state is the first row of the priority table whose guard holds.
// A seeded random walk over the six inputs checks, on every tick, that the state equals the table's
// answer for the inputs the controller reports, and counts which transitions were exercised.
#include <random>

#include "harness.h"

using namespace risha;
using namespace risha::msg;

namespace {

const char* kNames[8] = {"BOOT", "SAFE_SIT", "READY", "MOVING", "HELD", "DOCKED", "FAULT", "ESTOP"};

// The transition table, evaluated from the controller's own reported inputs.
uint8_t table_state(const Controller& c) {
  if (c.state() == state::BOOT) return state::BOOT;  // boot_done is internal; checked by boot tests
  uint16_t f = c.faults();
  if (f & (1u << faults::STOP_BUTTON)) return state::ESTOP;
  if (f) return state::FAULT;
  if ((c.inhibit() >> inhibit::HELD) & 1) return state::HELD;
  if (!c.link_up()) return state::SAFE_SIT;
  bool on_pad = ((c.inhibit() >> inhibit::ON_PAD) & 1) &&
                (c.posture() == posture::SIT || c.posture() == posture::TUCK);
  if (on_pad) return state::DOCKED;
  if (c.active_mask()) return state::MOVING;
  return state::READY;
}

struct Walk {
  std::mt19937 rng;
  explicit Walk(uint32_t seed) : rng(seed) {}
  int pick(int n) { return (int)(rng() % (uint32_t)n); }
};

void start_joint(t::Rig& r, Walk& w) {
  JointMove j;
  j.mask = 0x3F;
  j.ttl_ms = 250;
  j.duration_ms = (uint16_t)(500 + w.pick(1500));
  for (int i = 0; i < 6; ++i) j.target_cdeg[i] = (int16_t)(w.pick(4000) - 2000);
  r.post(j);
}

void recover(t::Rig& r) {
  r.hal.sim_bits = 0;
  r.hal.inject_imu_silent = false;
  r.hal.servo_temp_C = 30;
}

void random_action(t::Rig& r, Walk& w) {
  switch (w.pick(30)) {
    case 0: case 1: r.hello(); break;
    case 2: r.stop_heartbeat(); break;
    case 3: case 4: { Lease l; l.mask = 0xFF; l.lease_ms = 2000; r.post(l); start_joint(r, w); } break;
    case 5: { r.lease(0xFF); Posture p; p.pose = (uint8_t)w.pick(4); p.ttl_ms = 250; p.flags = (uint8_t)w.pick(4); r.post(p); } break;
    case 6: { r.lease(0xFF); WheelVelocity v; v.v_mm_s = (int16_t)(w.pick(300) - 100); v.yaw_rate_cdps = (int16_t)(w.pick(9000) - 4500);
              v.ttl_ms = 250; r.post(v); } break;
    case 7: { FaultClear fc; fc.faults = 0x00FF; r.post(fc); } break;
    case 8: { recover(r); FaultClear fc; fc.faults = 0x00FF; r.post(fc); Lease l; l.mask = 0xFF; l.lease_ms = 2000; r.post(l); start_joint(r, w); } break;
    case 9: { recover(r); r.tick(); Hello h; h.proto_major = 1; r.hb_running = true; r.last_hb = r.hal.now_ms(); r.post(h);
              Lease l; l.mask = 0xFF; l.lease_ms = 2000; r.post(l); start_joint(r, w); } break;
    case 10: r.hal.sim_bits ^= 1u << sim_inputs::STOP_BUTTON; break;
    case 11: r.hal.sim_bits ^= 1u << sim_inputs::GRIP_LEFT; break;
    case 12: case 13: r.hal.sim_bits ^= 1u << sim_inputs::DOCK_POWER; break;
    case 14: r.hal.sim_bits ^= 1u << sim_inputs::LOW_ACCELERATION; break;
    case 15: r.hal.inject_imu_silent = !r.hal.inject_imu_silent; break;
    case 16: r.hal.sim_bits ^= 1u << sim_inputs::BRAIN_ALIVE_LOW; break;
    case 17: { Stop s; r.post(s); } break;
    case 18: { Halt h; h.mask = 0xFF; r.post(h); } break;
    case 19: { Knock k; k.taps = (uint8_t)(1 + w.pick(5)); k.ttl_ms = 250; r.post(k); } break;
    case 20: r.hal.sim_bits ^= 1u << sim_inputs::TOUCH_BACK; break;
    case 21: r.hal.servo_temp_C = (int8_t)(w.pick(2) ? 30 : 64); break;
    case 22: { r.lease(0xFF); WheelMove m; m.distance_mm = (int16_t)(w.pick(600) - 200); m.speed_mm_s = 200; m.yaw_rate_dps = 60;
               m.ttl_ms = 250; r.post(m); } break;
    case 23: r.transport_closed_hint = true; break;
    case 24: { r.hal.sim_bits &= ~(1u << sim_inputs::GRIP_LEFT | 1u << sim_inputs::LOW_ACCELERATION); r.tick(205);
               Lease l; l.mask = 0xFF; l.lease_ms = 2000; r.post(l); start_joint(r, w); } break;
    case 25: recover(r); break;
    default: break;  // idle
  }
}

}  // namespace

TEST(table_holds_every_tick_and_transition_coverage) {
  uint32_t covered[8][8] = {};
  long ticks = 0, mismatches = 0;
  for (uint32_t seed = 1; seed <= 64; ++seed) {
    t::Rig r(seed % 8 == 0 ? "unknown" : "glide");
    Walk w(seed);
    // a few runs start with an input already active, so that BOOT is left for HELD, FAULT or ESTOP
    if (seed % 16 == 1) r.hal.sim_bits = 1u << sim_inputs::GRIP_LEFT;
    if (seed % 16 == 2) r.hal.sim_bits = 1u << sim_inputs::STOP_BUTTON;
    if (seed % 16 == 3) r.hal.inject_imu_silent = true;
    for (int step = 0; step < 5000; ++step) {
      if (w.pick(4) == 0) random_action(r, w);
      if (r.transport_closed_hint) { r.c.transport_closed(); r.stop_heartbeat(); r.transport_closed_hint = false; }
      // keep a moving robot renewing most of the time so motions run long enough to be seen
      if (step % 20 == 0 && w.pick(3)) { Renew n; n.mask = 0xFF; n.ttl_ms = 250; r.post(n); }
      r.tick(1 + w.pick(10));
      ++ticks;
      uint8_t want = table_state(r.c);
      if (r.c.state() != want) {
        if (mismatches < 5)
          fprintf(stderr, "  seed %u step %d: state %s, table gives %s (faults %x inhibit %x link %d active %x)\n", seed, step,
                  kNames[r.c.state()], kNames[want], r.c.faults(), r.c.inhibit(), r.c.link_up(), r.c.active_mask());
        ++mismatches;
      }
      if (r.c.state() > 7) ++mismatches;
    }
    for (int a = 0; a < 8; ++a)
      for (int b = 0; b < 8; ++b) covered[a][b] += r.c.transitions(a, b);
    CHECK_EQ(r.inv.violations, 0);
    if (r.inv.violations) fprintf(stderr, "  seed %u: %s\n", seed, r.inv.first.c_str());
  }
  // Targeted runs for transitions a random walk rarely reaches.
  {  // BOOT -> FAULT: the self-test fails
    t::Rig r;
    r.hal.inject_self_test_fail = true;
    r.c = Controller();
    BuildConfig cfg;
    cfg.dev_build = cfg.host_build = true;
    r.c.begin(&r.hal, cfg, &r.hal);
    r.boot();
    r.tick(5);
    for (int a = 0; a < 8; ++a) for (int b = 0; b < 8; ++b) covered[a][b] += r.c.transitions(a, b);
  }
  for (int lead = 1; lead <= 6; ++lead) {  // FAULT/ESTOP -> SAFE_SIT: cleared in the tick the link drops
    for (int which = 0; which < 2; ++which) {
      t::Rig r;
      r.boot();
      r.hello();
      if (which) r.hal.inject_imu_silent = true; else r.sim(1u << sim_inputs::STOP_BUTTON);
      r.ms(60);
      r.hal.inject_imu_silent = false;
      r.sim(1u << sim_inputs::BRAIN_ALIVE_LOW);
      r.tick(lead);
      FaultClear fc;
      fc.faults = 0x00FF;
      r.post(fc);
      r.tick(3);
      for (int a = 0; a < 8; ++a) for (int b = 0; b < 8; ++b) covered[a][b] += r.c.transitions(a, b);
    }
  }
  {  // ESTOP -> MOVING: FAULT_CLEAR, LEASE and a motion in one tick
    t::Rig r;
    r.boot();
    r.hello();
    r.sim(1u << sim_inputs::STOP_BUTTON);
    r.tick(2);
    r.sim(0);
    r.tick(2);
    FaultClear fc;
    fc.faults = 1;
    r.post(fc);
    Lease l;
    l.mask = 0x3F;
    l.lease_ms = 2000;
    r.post(l);
    Walk w(7);
    start_joint(r, w);
    r.tick(3);
    for (int a = 0; a < 8; ++a) for (int b = 0; b < 8; ++b) covered[a][b] += r.c.transitions(a, b);
  }
  CHECK_EQ(mismatches, 0);
  // Coverage: BOOT can be left for any of 7 states; any other state for any of 6 others (not BOOT).
  int total = 0, hit = 0;
  std::string missing;
  for (int a = 0; a < 8; ++a)
    for (int b = 1; b < 8; ++b) {
      if (a == b) continue;
      ++total;
      if (covered[a][b]) ++hit;
      else missing += std::string(" ") + kNames[a] + "->" + kNames[b];
    }
  fprintf(stderr, "  %ld checks of the table; transition coverage %d/%d\n  not exercised:%s\n", ticks, hit, total,
          missing.c_str());
  fprintf(stderr, "  matrix (rows from, columns to):\n");
  for (int a = 0; a < 8; ++a) {
    fprintf(stderr, "  %-9s", kNames[a]);
    for (int b = 0; b < 8; ++b) fprintf(stderr, " %6u", covered[a][b]);
    fprintf(stderr, "\n");
  }
  // Six transitions cannot happen with this protocol, so they are excluded by name:
  //  BOOT->READY, BOOT->MOVING, BOOT->DOCKED: the link is down at the end of BOOT (HELLO is not
  //    answered in BOOT) and all three guards need it.
  //  FAULT->SAFE_SIT, ESTOP->SAFE_SIT: a fault leaves only through FAULT_CLEAR, which needs the link,
  //    and link loss is evaluated before commands in a tick (section 11.1), so the link is up after it.
  //  ESTOP->MOVING: LEASE is refused outside READY/MOVING/DOCKED (check C7) and ESTOP revoked every
  //    lease; the commands that need none (POSTURE SIT, STOP) start nothing on a seated robot.
  const std::string unreachable =
      " BOOT->READY BOOT->MOVING BOOT->DOCKED FAULT->SAFE_SIT ESTOP->SAFE_SIT ESTOP->MOVING";
  fprintf(stderr, "  reachable transitions covered: %d/%d\n", hit, total - 6);
  CHECK(missing == unreachable);
}

TEST(common_paths_from_section_12) {
  t::Rig r;
  CHECK_EQ(r.c.state(), state::BOOT);
  r.boot();
  CHECK_EQ(r.c.state(), state::SAFE_SIT);
  r.hello();
  CHECK_EQ(r.c.state(), state::READY);
  r.lease(0x3F);
  JointMove j;
  j.mask = 0x04;
  j.ttl_ms = 250;
  j.duration_ms = 200;
  j.target_cdeg[2] = 2000;
  r.cmd(j);
  CHECK_EQ(r.c.state(), state::MOVING);
  r.tick(60);
  CHECK_EQ(r.c.state(), state::READY);
  r.sim(1u << sim_inputs::GRIP_LEFT);
  r.tick(2);
  CHECK_EQ(r.c.state(), state::HELD);
  r.sim(0);
  r.ms(1010);
  CHECK_EQ(r.c.state(), state::READY);
  r.sim(1u << sim_inputs::DOCK_POWER);
  r.tick(2);
  CHECK_EQ(r.c.state(), state::DOCKED);
  r.sim(1u << sim_inputs::STOP_BUTTON | 1u << sim_inputs::DOCK_POWER);
  r.tick();
  CHECK_EQ(r.c.state(), state::ESTOP);
  r.sim(0);
  FaultClear fc;
  fc.faults = 1;
  CHECK_EQ(r.cmd(fc), result::OK);
  r.tick();
  CHECK_EQ(r.c.state(), state::READY);
  r.stop_heartbeat();
  r.ms(110);
  CHECK_EQ(r.c.state(), state::SAFE_SIT);
  // a STATE_CHANGE event was sent for each transition while the link was up
  CHECK(r.events(event::STATE_CHANGE).size() >= 7);
}
