// Control-and-timing lane (revision C, proposal Q21): brain lost, from the last heartbeat to seated with
// MOTOR_ENABLE low, over the revision C driving cases and loop periods of 5, 6 and 7 ms.
// Private test; not part of the firmware package. Prints one parseable line per run:
//   CASE <name> P <ms> off <k> v <mm/s> yaw <cdps> rim <mm/s> detect <ms> brake_end <ms> hips_start <ms>
//        seated_off <ms> hip <cdeg> internal <0|1>
#include <cmath>
#include <cstdlib>
#include <cstring>

#include "harness.h"

using namespace risha;
using namespace risha::msg;

#ifndef ARC_V
#define ARC_V 112  // outer wheel 150 mm/s at 30 deg/s: 150 - 0.5236 x 72
#endif
namespace {

bool seated(t::Rig& r) { return r.c.posture() == posture::SIT && !r.out().motor_enable; }
bool fault(t::Rig& r, unsigned bit) { return (r.c.faults() >> bit) & 1; }
float hip_meas(t::Rig& r) { return 0.5f * (r.hal.pos_cdeg[6] + r.hal.pos_cdeg[7]); }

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
  void velocity(int v, int yaw_cdps) {
    have_wv = true;
    wv = WheelVelocity();
    wv.v_mm_s = (int16_t)v;
    wv.yaw_rate_cdps = (int16_t)yaw_cdps;
    wv.flags = 0;
    wv.ttl_ms = 250;
    next_frame = 0;
  }
};

bool stand(t::Rig& r, Brain& b, uint8_t pose_) {
  b.mask = 0xC0;
  Lease l;
  l.mask = 0xC0;
  l.lease_ms = 2000;
  r.cmd(l);
  Posture p;
  p.pose = pose_;
  p.flags = 0;
  p.ttl_ms = 250;
  if (r.cmd(p) != result::OK) return false;
  return b.until([&] { return r.c.posture() == pose_; }, 4000) >= 0;
}

void run(const char* name, uint8_t pose_, int v, int yaw_cdps, uint32_t P, int off, bool q1_on) {
  t::Rig* rp = q1_on ? new t::Rig() : new t::Rig("glide", false, true, true, [](BuildConfig& c) { c.late_ticks_to_fault = 0; });
  t::Rig& r = *rp;
  r.tick_ms = P;
  Brain b(r);
  r.boot();
  if (r.hello() != result::OK) { printf("CASE %s P %u ERROR hello\n", name, P); delete rp; ++t::g_fail; return; }
  if (!stand(r, b, pose_)) { printf("CASE %s P %u ERROR stand\n", name, P); delete rp; ++t::g_fail; return; }
  if (v || yaw_cdps) b.velocity(v, yaw_cdps);
  b.ms(1500 + (uint32_t)off);
  int rim = std::max(std::abs((int)r.out().wheel_mm_s[0]), std::abs((int)r.out().wheel_mm_s[1]));
  int vb = (r.out().wheel_mm_s[0] + r.out().wheel_mm_s[1]) / 2;
  // cut right after a heartbeat (worst alignment): wait for the next heartbeat to go out
  uint32_t hb0 = r.last_hb;
  while (r.last_hb == hb0) b.tick();
  const uint32_t t_last = r.last_hb;
  r.stop_heartbeat();
  b.mask = 0;
  int detect = -1, brake_end = -1, hips_start = -1, done = -1, hip = 99999;
  bool me_prev = true;
  const int h0 = (int)hip_meas(r);
  while (r.hal.now_ms() - t_last < 30000) {
    b.tick();
    const int el = (int)(r.hal.now_ms() - t_last);
    if (detect < 0 && !r.c.link_up()) detect = el;
    if (detect >= 0 && brake_end < 0 && r.out().wheel_mm_s[0] == 0 && r.out().wheel_mm_s[1] == 0) brake_end = el;
    if (hips_start < 0 && std::abs((int)hip_meas(r) - h0) > 20) hips_start = el;
    if (me_prev && !r.out().motor_enable) hip = (int)lroundf(hip_meas(r));
    me_prev = r.out().motor_enable;
    if (seated(r)) { done = el; break; }
  }
  printf("CASE %s P %u off %d v %d yaw %d rim %d detect %d brake_end %d hips_start %d seated_off %d hip %d internal %d\n",
         name, P, off, vb, yaw_cdps, rim, detect, brake_end, hips_start, done, hip, fault(r, faults::INTERNAL) ? 1 : 0);
  if (done < 0) ++t::g_fail;
  if (r.inv.violations) printf("  invariant violation: %s\n", r.inv.first.c_str());
  delete rp;
}

void sweep(bool q1_on) {
  const char* only = getenv("CASES");
  struct C { const char* n; uint8_t pose; int v; int yaw; };
  const int yawcap = lim::k_yaw_rate_dps * 100;  // 50 deg/s at revision C
  const C cases[] = {
      {"stand_straight_confirmed", pose::STAND, (int)lim::k_wheel_speed_fwd_confirmed_mm_s, 0},
      {"stand_straight_cap", pose::STAND, (int)lim::k_wheel_speed_fwd_mm_s, 0},
      {"stand_spin_cap", pose::STAND, 0, yawcap},
      {"stand_arc_rule", pose::STAND, ARC_V, 3000},
      {"stand_arc_unenforced", pose::STAND, (int)lim::k_wheel_speed_fwd_confirmed_mm_s, yawcap},
      {"tall_still", pose::TALL, 0, 0},
      {"tall_straight_confirmed_unenforced", pose::TALL, (int)lim::k_wheel_speed_fwd_confirmed_mm_s, 0},
      {"tall_arc_unenforced", pose::TALL, (int)lim::k_wheel_speed_fwd_confirmed_mm_s, yawcap},
      // slope mode (run in the private build whose brake is 1.8 m/s2 on every path)
      {"slope_straight_120", pose::STAND, 120, 0},
      {"slope_spin_30", pose::STAND, 0, 3000},
      {"slope_arc_82_at_30", pose::STAND, 82, 3000},
      {"slope_entry_while_at_180", pose::STAND, 180, 0},
  };
  for (const C& c : cases) {
    if (only && !strstr(only, c.n)) continue;
    for (uint32_t P : {5u, 6u, 7u})
      for (int off : {0, 1, 2, 3, 4, 5, 6})
        if (off < (int)P) run(c.n, c.pose, c.v, c.yaw, P, off * 11, q1_on);
  }
}

}  // namespace

TEST(ctrl_brain_lost_sweep_q1_off) { sweep(false); }
TEST(ctrl_brain_lost_sweep_q1_on) { sweep(true); }

// Q1 with the proposed figures: which loop periods latch INTERNAL, and after how long.
TEST(ctrl_q1_late_rule_by_period) {
  for (uint32_t P : {5u, 6u, 7u, 8u, 10u}) {
    t::Rig r;
    r.boot();
    r.hello();
    r.tick_ms = P;
    int n = 0;
    while (!fault(r, faults::INTERNAL) && n < 2000) { r.tick(); ++n; }
    printf("Q1 P %u ms: INTERNAL %s after %d ticks (%d ms)\n", P, n < 2000 ? "latched" : "never", n, n * (int)P);
  }
  // alternating 6 and 7 ms (a 6.5 ms loop on a 1 ms clock)
  t::Rig r;
  r.boot();
  r.hello();
  int n = 0;
  while (!fault(r, faults::INTERNAL) && n < 4000) { r.tick_ms = (n & 1) ? 7 : 6; r.tick(); ++n; }
  printf("Q1 P 6/7 alternating: INTERNAL %s after %d ticks\n", n < 4000 ? "latched" : "never", n);
}

TEST(ctrl_q1_alt_7_9_and_brain_lost_at_8) {
  t::Rig r;
  r.boot();
  r.hello();
  int n = 0;
  while (!fault(r, faults::INTERNAL) && n < 4000) { r.tick_ms = (n & 1) ? 9 : 7; r.tick(); ++n; }
  printf("Q1 P 7/9 alternating (mean 8): INTERNAL %s after %d ticks\n", n < 4000 ? "latched" : "never", n);
  for (uint32_t P : {8u, 10u}) {
    run("tall_still_q1_on", pose::TALL, 0, 0, P, 0, true);
    run("tall_still_q1_off", pose::TALL, 0, 0, P, 0, false);
  }
}

TEST(ctrl_q12_grace_by_period) {
  for (uint32_t P : {5u, 6u, 7u}) {
    t::Rig g;
    g.tick_ms = P;
    Brain h(g);
    g.boot();
    g.hello();
    h.mask = 0xC0;
    g.lease(0xC0);
    Posture p; p.pose = pose::STAND; p.flags = 0; p.ttl_ms = 250;
    g.cmd(p);
    int me = h.until([&] { return g.out().motor_enable; }, 200);
    const uint32_t t_me = g.hal.now_ms();
    h.ms(300);
    g.hal.inject_servo_silent[6] = true;
    int f = h.until([&] { return fault(g, faults::SERVO_BUS); }, 2000);
    printf("Q12 P %u ms: hip silent 300 ms after MOTOR_ENABLE: SERVO_BUS %d ms after MOTOR_ENABLE (me %d, f %d)\n", P,
           (int)(g.hal.now_ms() - t_me), me, f);
    t::Rig w;
    w.tick_ms = P;
    Brain hw(w);
    w.boot();
    w.hello();
    hw.mask = 0xC0;
    w.lease(0xC0);
    w.hal.inject_wheel_silent[1] = true;
    w.cmd(p);
    me = hw.until([&] { return w.out().motor_enable; }, 200);
    const uint32_t t2 = w.hal.now_ms();
    f = hw.until([&] { return fault(w, faults::WHEEL_BUS); }, 2000);
    printf("Q12 P %u ms: hub motor silent from power-up: WHEEL_BUS %d ms after MOTOR_ENABLE (me %d)\n", P,
           (int)(w.hal.now_ms() - t2), me);
  }
}
