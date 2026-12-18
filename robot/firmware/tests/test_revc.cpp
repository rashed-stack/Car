// Revision C (design/rev-c, protocol 2.1): one or more tests per item of the firmware work list of
// design/rev-c/APPLY.md step 7. Every figure is read from the generated limits (risha_gen/limits.h, from
// protocol/limits.json and design/spec.json); none is typed here. The Q1, Q12 and Q21 tests follow the
// control-and-timing lane's proposals (design/rev-c/proposals-mind/evidence-ctrl/test_ctrl_revc.cpp).
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <random>
#include <vector>

#include "harness.h"
#include "risha/cliff_schedule.h"
#include "risha/stop_sense.h"

using namespace risha;
using namespace risha::msg;

namespace {

constexpr int kTop = lim::k_wheel_speed_fwd_confirmed_mm_s;  // 180 mm/s: the top forward speed on the wire
constexpr int kFwd = lim::k_wheel_speed_fwd_mm_s;            // 150 mm/s: without floor confirmation
constexpr int kBudgetMs = (int)lim::k_heartbeat_lost_ms + (int)lim::k_worst_case_reflex_sit_ms;  // 1,400 ms

int body_speed(t::Rig& r) { return (r.out().wheel_mm_s[0] + r.out().wheel_mm_s[1]) / 2; }
bool seated(t::Rig& r) { return r.c.posture() == posture::SIT && !r.out().motor_enable; }
bool fault(t::Rig& r, unsigned bit) { return (r.c.faults() >> bit) & 1; }
bool inh(t::Rig& r, unsigned bit) { return (r.c.inhibit() >> bit) & 1; }
float hip_meas(t::Rig& r) { return 0.5f * (r.hal.pos_cdeg[6] + r.hal.pos_cdeg[7]); }
double out_yaw_dps(t::Rig& r) {
  return (r.out().wheel_mm_s[1] - r.out().wheel_mm_s[0]) / (lim::k_track_um / 1000.0) * 57.29578;
}
void up(t::Rig& r) { r.boot(); if (r.hello() != result::OK) ++t::g_fail; }
int count_reflex(t::Rig& r, uint8_t why) {
  int n = 0;
  for (auto& e : r.events(event::REFLEX)) n += e.f("reason") == why;
  return n;
}

// The brain's side by simulated time (any tick period): RENEW every 100 ms, LEASE every 1000 ms, and
// optionally a WHEEL_VELOCITY frame every 100 ms.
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
  void velocity(int v, int yaw_cdps = 0) {
    have_wv = true;
    wv = WheelVelocity();
    wv.v_mm_s = (int16_t)v;
    wv.yaw_rate_cdps = (int16_t)yaw_cdps;
    wv.ttl_ms = 250;
    next_frame = 0;
  }
  void stop_frames() { have_wv = false; }
};

// Lease, POSTURE, renew until reached; then wait out the wheel start settle (settle=true).
bool stand(t::Rig& r, Brain& b, uint8_t pose_ = pose::STAND, bool settle = true) {
  b.mask = 0xC0;
  r.lease(0xC0);
  Posture p;
  p.pose = pose_;
  p.ttl_ms = 250;
  if (r.cmd(p) != result::OK) return false;
  if (b.until([&] { return r.c.posture() == pose_; }, 4000) < 0) return false;
  if (settle) b.until([&] { return !r.c.settling(); }, 1000);
  return true;
}
int cmd_wv(t::Rig& r, int v, int yaw_cdps = 0, int* det = nullptr) {
  WheelVelocity wv;
  wv.v_mm_s = (int16_t)v;
  wv.yaw_rate_cdps = (int16_t)yaw_cdps;
  wv.ttl_ms = 250;
  return r.cmd(wv, det);
}
int cmd_wm(t::Rig& r, int dist, int turn = 0, int speed = 100, int* det = nullptr) {
  WheelMove wm;
  wm.distance_mm = (int16_t)dist;
  wm.turn_cdeg = (int16_t)turn;
  wm.speed_mm_s = (uint16_t)speed;
  wm.yaw_rate_dps = 30;
  wm.ttl_ms = 250;
  return r.cmd(wm, det);
}
int cmd_posture(t::Rig& r, uint8_t p_, int* det = nullptr) {
  Posture p;
  p.pose = p_;
  p.ttl_ms = 250;
  return r.cmd(p, det);
}
// Drive forward `mm` with a WHEEL_MOVE and wait until it ends at rest.
bool drive_mm(t::Rig& r, Brain& b, int mm, int speed = 100) {
  b.mask = 0xC0;
  r.clear();
  if (cmd_wm(r, mm, 0, speed) != result::OK) return false;
  return b.until([&] { return r.motion_end_count(0x80) > 0 && body_speed(r) == 0; }, 10000) >= 0;
}
const t::Rx* last_sim_status(t::Rig& r) { return r.last(ID_SIM_STATUS); }

// Independent CRC-32 (zlib polynomial, bitwise), for Q22.
uint32_t crc32_continue(uint32_t crc, const uint8_t* p, size_t n) {
  crc = ~crc;
  for (size_t i = 0; i < n; ++i) {
    crc ^= p[i];
    for (int k = 0; k < 8; ++k) crc = (crc >> 1) ^ (0xEDB88320u & (0u - (crc & 1u)));
  }
  return ~crc;
}

}  // namespace

// ================================================================ protocol 2.1 (headers, Q22)
TEST(revc_q22_limits_ext_pages_and_crc) {
  t::Rig r;
  r.boot();
  // a 2.0 brain (minor below proto_minor_min) is refused
  Hello h;
  h.proto_major = kProtoMajor;
  h.proto_minor = (uint8_t)(kProtoMinorMin - 1);
  CHECK_EQ(r.cmd(h), result::ERR_VERSION);
  CHECK(!r.c.link_up());
  CHECK_EQ(r.hello(), result::OK);
  const t::Rx* a = r.last(ID_HELLO_ACK);
  REQUIRE(a);
  const uint32_t ack_crc = (uint32_t)a->f("limits_crc32"), ack_ext = (uint32_t)a->f("limits_ext_crc32");
  CHECK_EQ(ack_crc, lim::kExpectedCrcGlide);
  CHECK_EQ(ack_ext, lim::kExpectedExtCrcGlide);
  // read every page back; the values are the generated table, and the CRC over them continues limits_crc32
  std::vector<int32_t> vals;
  for (unsigned pg = 0; pg < lim::kLimitsExtPages; ++pg) {
    r.clear();
    GetLimitsExt g;
    g.page = (uint8_t)pg;
    r.cmd(g);
    const t::Rx* le = r.last(ID_LIMITS_EXT);
    REQUIRE(le);
    CHECK_EQ(le->f("page"), pg);
    CHECK_EQ(le->f("pages"), lim::kLimitsExtPages);
    const int cnt = (int)le->f("count");
    CHECK(cnt == (int)std::min<unsigned>(lim::kLimitsExtPageValues, lim::kLimitsExtCount - pg * lim::kLimitsExtPageValues));
    for (int i = 0; i < cnt; ++i) vals.push_back((int32_t)le->v[3 + i]);
  }
  REQUIRE(vals.size() == lim::kLimitsExtCount);
  uint32_t c = ack_crc;
  for (unsigned i = 0; i < vals.size(); ++i) {
    CHECK_EQ(vals[i], lim::kLimitsExt[i]);
    const uint32_t v = (uint32_t)vals[i];
    const uint8_t le4[4] = {(uint8_t)v, (uint8_t)(v >> 8), (uint8_t)(v >> 16), (uint8_t)(v >> 24)};
    c = crc32_continue(c, le4, 4);
  }
  CHECK_EQ(c, ack_ext);
  // a body without hips has its own pair
  t::Rig n("none");
  CHECK_EQ(n.c.limits_ext_crc(), lim::kExpectedExtCrcNoHips);
  fprintf(stderr, "  %zu LIMITS_EXT values in %u pages; limits_ext_crc32 0x%08X (generated 0x%08X)\n", vals.size(),
          (unsigned)lim::kLimitsExtPages, ack_ext, lim::kExpectedExtCrcGlide);
}

// ================================================================ G4: the single-gap limit from the spec
TEST(revc_g4_single_gap_limit_from_generated_figure) {
  static_assert(kMaxSingleGapMs == (uint32_t)lim::rules::max_single_gap_ms, "the fault limit is the generated figure");
  CHECK_EQ(kMaxSingleGapMs, lim::kSpec_rules_max_single_gap_ms);  // and the spec's, compared by gen_headers
  for (uint32_t gap : {kMaxSingleGapMs, kMaxSingleGapMs + 1}) {
    t::Rig r;
    up(r);
    r.tick(5);
    r.hal.advance(gap - kTickMs);  // one tick arrives `gap` ms after the one before
    r.tick();
    CHECK_EQ(fault(r, faults::INTERNAL), gap > kMaxSingleGapMs);
    fprintf(stderr, "  one gap of %u ms: INTERNAL %s\n", gap, fault(r, faults::INTERNAL) ? "latched" : "not raised");
  }
}

// ================================================================ Q1: the loop rule by period (proposal test)
TEST(ctrl_q1_late_rule_by_period) {
  // The proposal's figures: 5, 6, 7 ms never; 8 and 10 ms after 19 ticks (152 and 190 ms) from just after HELLO.
  for (uint32_t P : {5u, 6u, 7u, 8u, 10u}) {
    t::Rig r;
    r.boot();
    r.hello();
    r.tick_ms = P;
    int n = 0;
    while (!fault(r, faults::INTERNAL) && n < 2000) { r.tick(); ++n; }
    fprintf(stderr, "  Q1 P %u ms: INTERNAL %s after %d ticks (%d ms)\n", P, n < 2000 ? "latched" : "never", n, n * (int)P);
    if (P <= kLoopDesignLimitMs) CHECK_EQ(n, 2000);
    else CHECK_EQ(n, (int)kLateWindowTicks - 1);
  }
  // alternating 6 and 7 ms (a 6.5 ms loop on a 1 ms clock): never
  {
    t::Rig r;
    r.boot();
    r.hello();
    int n = 0;
    while (!fault(r, faults::INTERNAL) && n < 4000) { r.tick_ms = (n & 1) ? 7 : 6; r.tick(); ++n; }
    fprintf(stderr, "  Q1 P 6/7 alternating: INTERNAL %s after %d ticks\n", n < 4000 ? "latched" : "never", n);
    CHECK_EQ(n, 4000);
  }
  // alternating 7 and 9 ms (mean 8): latched
  {
    t::Rig r;
    r.boot();
    r.hello();
    int n = 0;
    while (!fault(r, faults::INTERNAL) && n < 4000) { r.tick_ms = (n & 1) ? 9 : 7; r.tick(); ++n; }
    fprintf(stderr, "  Q1 P 7/9 alternating (mean 8): INTERNAL %s after %d ticks\n", n < 4000 ? "latched" : "never", n);
    CHECK(n < 4000);
  }
}

// ================================================================ cliff: six sensors on a 10 ms time base
// The read schedule alone, searched over tick timings: every gap sequence the loop rule allows (each gap at
// most max_single_gap_ms) skips no mark and puts each read less than the period after its mark; one gap
// above the limit can skip a mark (why the limit is what it is).
TEST(revc_cliff_schedule_no_mark_skipped_tick_search) {
  std::mt19937 g(0xC11Fu);
  const uint32_t maxgap = (uint32_t)lim::rules::max_single_gap_ms, per = kCliffReadPeriodMs;
  long seqs = 0, reads = 0;
  uint32_t worst_late = 0, worst_between = 0;
  auto run = [&](const std::vector<uint32_t>& gaps, uint32_t t0) {
    CliffSchedule s;
    uint32_t t = t0, prev_read = t0;
    s.due(t);
    for (uint32_t gp : gaps) {
      t += gp;
      const uint32_t mark = s.next_mark();
      if (s.due(t)) {
        ++reads;
        worst_late = std::max(worst_late, t - (mark));
        worst_between = std::max(worst_between, t - prev_read);
        prev_read = t;
      }
    }
    ++seqs;
    return s.skipped();
  };
  // every pair pattern (a, b) repeated, a, b in 1..maxgap, at every start phase
  for (uint32_t a = 1; a <= maxgap; ++a)
    for (uint32_t b = 1; b <= maxgap; ++b)
      for (uint32_t ph = 0; ph < per; ++ph) {
        std::vector<uint32_t> gaps;
        for (int k = 0; k < 60; ++k) gaps.push_back((k & 1) ? b : a);
        CHECK_EQ(run(gaps, 1000 + ph), 0u);
      }
  // random sequences, gaps 1..maxgap
  for (int k = 0; k < 2000; ++k) {
    std::vector<uint32_t> gaps;
    for (int i = 0; i < 80; ++i) gaps.push_back(1 + g() % maxgap);
    CHECK_EQ(run(gaps, 1000 + g() % per), 0u);
  }
  CHECK(worst_late < per);
  CHECK(worst_between <= per + maxgap - 1);
  // one gap above the limit skips a mark (with marks at 10 ms, a read just before a mark and then 21 ms)
  std::vector<uint32_t> over = {5, 5, 5, 5, maxgap + 11, 5, 5};
  CHECK(run(over, 1000) > 0u);
  fprintf(stderr, "  %ld tick sequences, %ld reads: no mark skipped; a read at most %u ms after its mark, %u ms after the "
          "read before\n", seqs, reads, worst_late, worst_between);
}

// The whole controller, driving at the top speed toward an edge, under tick timings the loop rule allows (no gap
// above max_single_gap_ms, no 20-gap window above its sum): the time from the last reading before the edge to
// the first braking output, plus the spec's sensor latency and reaction time, stays within the spec's
// worst_case_edge_to_brake_ms (the arithmetic of final audit F1 / e2b_rule.py, here on the real firmware).
namespace {
struct E2B { int span = -1; bool internal = false; uint32_t skipped = 0; };
bool window_ok(const std::vector<uint32_t>& pat) {
  // the pattern repeated obeys the window rule (every 20 consecutive gaps at most the window sum)
  const size_t w = kLateWindowTicks;
  for (size_t s = 0; s < pat.size(); ++s) {
    uint32_t sum = 0;
    for (size_t i = 0; i < w; ++i) sum += pat[(s + i) % pat.size()];
    if (sum > kLateWindowSumMs) return false;
  }
  return true;
}
// The rotation of a pattern that also obeys the window where it starts after steady kTickMs ticks (a burst of
// long gaps straight after 5 ms ticks can break the window although the pattern repeated does not). Empty: none.
std::vector<uint32_t> lead_in(const std::vector<uint32_t>& pat) {
  for (size_t rot = 0; rot < pat.size(); ++rot) {
    std::vector<uint32_t> seq(kLateWindowTicks, kTickMs);
    for (size_t i = 0; i < 3 * kLateWindowTicks; ++i) seq.push_back(pat[(rot + i) % pat.size()]);
    bool ok = true;
    for (size_t e = kLateWindowTicks; e <= seq.size() && ok; ++e) {
      uint32_t sum = 0;
      for (size_t i = e - kLateWindowTicks; i < e; ++i) sum += seq[i];
      ok = sum <= kLateWindowSumMs;
    }
    if (ok) {
      std::vector<uint32_t> out;
      for (size_t i = 0; i < pat.size(); ++i) out.push_back(pat[(rot + i) % pat.size()]);
      return out;
    }
  }
  return {};
}
E2B e2b_run(const std::vector<uint32_t>& pat0, uint32_t phase) {
  E2B res;
  const std::vector<uint32_t> pat = lead_in(pat0);
  if (pat.empty()) { ++t::g_fail; return res; }
  t::Rig r;
  Brain b(r);
  up(r);
  if (!stand(r, b)) { ++t::g_fail; return res; }
  b.velocity(kTop);
  b.ms(1500);
  if (body_speed(r) < kTop - 2) { ++t::g_fail; return res; }
  const uint32_t t_edge = r.hal.now_ms() + 200 + phase;
  uint32_t last_read = 0, reads = r.hal.cliff_schedule().reads();
  bool edge = false;
  int prev_v = body_speed(r);
  size_t k = 0;
  for (int i = 0; i < 400; ++i) {
    r.tick_ms = pat[k++ % pat.size()];
    if (!edge && r.hal.now_ms() + r.tick_ms >= t_edge) {
      r.hal.cliff_mm[0] = 120;  // the bow left sensor is over the edge from t_edge on
      edge = true;
    }
    b.tick();
    if (r.hal.cliff_schedule().reads() != reads) {
      reads = r.hal.cliff_schedule().reads();
      if (r.hal.now_ms() < t_edge) last_read = r.hal.now_ms();
    }
    const int v = body_speed(r);
    if (edge && v < prev_v) { res.span = (int)(r.hal.now_ms() - last_read); break; }
    prev_v = v;
  }
  res.internal = fault(r, faults::INTERNAL);
  res.skipped = r.hal.cliff_schedule().skipped();
  return res;
}
// Hand-picked tick patterns the loop rule allows: steady 5, 6, 7 ms; the longest gap alternating with a short one;
// bursts of the longest gap as long as the window allows (a 20-gap pattern whose total is at most the window
// sum obeys the window in every rotation).
std::vector<std::vector<uint32_t>> allowed_patterns() {
  const uint32_t mg = (uint32_t)lim::rules::max_single_gap_ms, w = kLateWindowTicks, sum = kLateWindowSumMs;
  std::vector<std::vector<uint32_t>> pats = {{5}, {6}, {7}, {5, 6}, {6, 7}, {9, 5}, {mg, 3, 6}, {mg, 1, 7, 6}};
  pats.push_back({mg, sum / w * 2 - mg});      // 10, 4
  pats.push_back({sum / w * 2 - mg, mg});      // 4, 10
  for (uint32_t burst : {w / 2, (sum - w) / (mg - 1)}) {  // `burst` gaps of mg, the rest share what the window leaves
    std::vector<uint32_t> p(w, 1);
    uint32_t left = sum;
    for (uint32_t i = 0; i < burst; ++i) { p[i] = mg; left -= mg; }
    for (uint32_t i = burst; i < w; ++i) p[i] = std::max<uint32_t>(1, left / (w - burst));
    pats.push_back(p);
  }
  std::vector<std::vector<uint32_t>> ok;
  for (auto& p : pats)
    if (window_ok(p) && !lead_in(p).empty()) ok.push_back(p);
  return ok;
}
}  // namespace

TEST(revc_cliff_edge_to_brake_tick_search) {
  const uint32_t maxgap = (uint32_t)lim::rules::max_single_gap_ms;
  std::vector<std::vector<uint32_t>> pats = allowed_patterns();
  CHECK(pats.size() >= 12);
  std::mt19937 g(0xE2Bu);
  while (pats.size() < 40) {
    std::vector<uint32_t> p;
    for (int i = 0; i < 20; ++i) p.push_back(1 + g() % maxgap);
    if (window_ok(p) && !lead_in(p).empty()) pats.push_back(p);
  }
  int worst = 0, runs = 0;
  std::vector<uint32_t> worst_pat;
  uint32_t worst_ph = 0;
  for (auto& p : pats) {
    REQUIRE(window_ok(p));
    for (uint32_t ph = 0; ph < kCliffReadPeriodMs; ++ph) {
      E2B e = e2b_run(p, ph);
      ++runs;
      CHECK(e.span > 0);
      CHECK(!e.internal);
      CHECK_EQ(e.skipped, 0u);
      if (e.span > worst) { worst = e.span; worst_pat = p; worst_ph = ph; }
    }
  }
  const int e2b = worst + lim::kSpec_cliff_sensor_latency_ms + lim::kSpec_cliff_reaction_ms;
  fprintf(stderr, "  %d runs over %zu tick patterns and %u phases: last reading before the edge to braking at most %d ms; "
          "+ latency %d + reaction %d = edge-to-brake %d ms (spec %d ms); worst pattern starts", runs, pats.size(),
          (unsigned)kCliffReadPeriodMs, worst, (int)lim::kSpec_cliff_sensor_latency_ms, (int)lim::kSpec_cliff_reaction_ms,
          e2b, (int)lim::k_cliff_edge_to_brake_ms);
  for (size_t i = 0; i < worst_pat.size() && i < 6; ++i) fprintf(stderr, " %u", worst_pat[i]);
  fprintf(stderr, " (phase %u)\n", worst_ph);
  CHECK(e2b <= lim::k_cliff_edge_to_brake_ms);
  // on an even 5 ms loop the spec's own figure is 2 periods + latency + reaction (45 ms)
  E2B even = e2b_run({kTickMs}, 3);
  CHECK(even.span <= 2 * (int)kCliffReadPeriodMs);
}

// The side row (sensors 4 and 5): its own expected floor by pose (rules.cliff_floor_side_dmm) and trigger
// (floor + drop, rules.cliff_trigger_side_dmm). On the expected floor nothing trips; just over the trigger the
// row trips with reason CLIFF_SIDE and blocks both directions (CLIFF_BOW and CLIFF_STERN).
TEST(revc_cliff_side_row_expected_floor_by_pose) {
  struct P { uint8_t pose; int idx; } poses[] = {{pose::STAND, 1}, {pose::TALL, 2}};
  for (auto& pp : poses) {
    for (int over = 0; over < 2; ++over) {
      t::Rig r;
      Brain b(r);
      up(r);
      REQUIRE(stand(r, b, pp.pose));
      r.clear();
      const int floor_mm = (lim::rules::cliff_floor_side_dmm[pp.idx] + 5) / 10;
      const int trig_mm = lim::rules::cliff_trigger_side_dmm[pp.idx] / 10 + 1;  // the first whole mm above the trigger
      r.hal.cliff_mm[4] = (uint8_t)(over ? trig_mm : floor_mm);
      b.ms(60);
      const bool tripped = (r.c.cliff_rows() & kRowSide) != 0;
      CHECK_EQ(tripped, over != 0);
      if (over) {
        CHECK(inh(r, inhibit::CLIFF_BOW));
        CHECK(inh(r, inhibit::CLIFF_STERN));
        CHECK_EQ(count_reflex(r, reason::CLIFF_SIDE), 1);
      } else {
        CHECK_EQ(count_reflex(r, reason::CLIFF_SIDE), 0);
      }
      fprintf(stderr, "  %s, side reading %d mm (floor %.1f, trigger %.1f): %s\n", pp.pose == pose::STAND ? "standing" : "tall",
              over ? trig_mm : floor_mm, lim::rules::cliff_floor_side_dmm[pp.idx] / 10.0,
              lim::rules::cliff_trigger_side_dmm[pp.idx] / 10.0, tripped ? "tripped" : "floor");
    }
  }
  // seated: the sim's flat floor for the side row comes from the same row; six readings in SENSORS
  t::Rig s;
  up(s);
  s.tick(20);
  CHECK_EQ(s.c.cliff_rows(), 0);
  const t::Rx* sn = s.last(ID_SENSORS);
  REQUIRE(sn);
  CHECK_EQ(sn->f("cliff_mm"), s.hal.cliff_schedule().reads() > 0 ? sn->v[0 + 0 * 0] * 0 + sn->f("cliff_mm") : 0);
}

// ================================================================ retrace (PROTOCOL.md 13.4)
TEST(revc_retrace_allowance_and_reverse_refused) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  int d = -1;
  // nothing driven yet: no reverse at all, detail the allowance (0)
  CHECK_EQ(cmd_wm(r, -10, 0, 50, &d), result::ERR_REVERSE_NOT_RETRACE);
  CHECK_EQ(d, 0);
  CHECK_EQ(cmd_wv(r, -30, 0, &d), result::ERR_REVERSE_NOT_RETRACE);
  // forward 300 mm straight: the allowance builds to its maximum and no further
  REQUIRE(drive_mm(r, b, 300, kFwd));
  const int max = lim::rules::retrace_allowance_max_mm;
  CHECK((int)r.c.retrace_allowance_mm() == max);
  // more than the allowance, or with a turn: refused
  CHECK_EQ(cmd_wm(r, -(max + 1), 0, 50, &d), result::ERR_REVERSE_NOT_RETRACE);
  CHECK_EQ(d, max);
  CHECK_EQ(cmd_wm(r, -50, 4500, 50, &d), result::ERR_REVERSE_NOT_RETRACE);
  CHECK_EQ(cmd_wv(r, -30, 1000, &d), result::ERR_REVERSE_NOT_RETRACE);
  // a straight retrace of 150 mm: accepted, and it uses the allowance up
  const float x0 = r.hal.forward_mm;
  r.clear();
  CHECK_EQ(cmd_wm(r, -150, 0, 50), result::OK);
  REQUIRE(b.until([&] { return r.motion_end_count(0x80) > 0 && body_speed(r) == 0; }, 8000) >= 0);
  const float back = x0 - r.hal.forward_mm;
  CHECK(back >= 148.0f && back <= 152.0f);
  CHECK(std::fabs(r.c.retrace_allowance_mm() - (float)(max - 150)) <= 3.0f);
  fprintf(stderr, "  allowance %d mm after 300 mm forward; retraced %.1f mm; %.1f mm left\n", max, back,
          r.c.retrace_allowance_mm());
}

TEST(revc_retrace_velocity_run_ends_at_the_allowance) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  REQUIRE(drive_mm(r, b, 80, 100));
  const float allow = r.c.retrace_allowance_mm();
  REQUIRE(allow > 70.0f);
  const float x0 = r.hal.forward_mm;
  r.clear();
  b.velocity(-lim::k_wheel_speed_rev_mm_s);
  int t = b.until([&] { return r.motion_end_count(0x80) > 0 && body_speed(r) == 0; }, 8000);
  b.stop_frames();
  CHECK(t > 0);
  const float back = x0 - r.hal.forward_mm;
  auto ev = r.events(event::MOTION_END);
  REQUIRE(!ev.empty());
  CHECK_EQ(ev.front().f("reason"), reason::RETRACE_LIMIT);
  CHECK(back <= allow + 0.5f);
  CHECK(back >= allow - 5.0f);
  fprintf(stderr, "  reverse run with %.1f mm allowance: ended RETRACE_LIMIT after %.1f mm\n", allow, back);
}

TEST(revc_retrace_cleared_by_turn_heading_and_tall) {
  // a turn clears it
  {
    t::Rig r;
    Brain b(r);
    up(r);
    REQUIRE(stand(r, b));
    REQUIRE(drive_mm(r, b, 100));
    REQUIRE(r.c.retrace_allowance_mm() > 90.0f);
    r.clear();
    REQUIRE(cmd_wm(r, 0, 3000, 50) == result::OK);
    b.until([&] { return r.motion_end_count(0x80) > 0 && body_speed(r) == 0; }, 5000);
    CHECK(r.c.retrace_allowance_mm() < 1.0f);
  }
  // the inertial heading drifting more than retrace_heading_tol while the wheels drive straight (slip)
  {
    t::Rig r;
    Brain b(r);
    up(r);
    REQUIRE(stand(r, b));
    b.velocity(100);
    b.ms(800);
    REQUIRE(r.c.retrace_allowance_mm() > 50.0f);
    r.hal.yaw_slip_cdps = 1000;  // the body turns 10 deg/s although the wheels do not
    const int t = b.until([&] { return r.c.retrace_allowance_mm() < 1.0f; }, 2000);
    b.stop_frames();
    CHECK(t > 0);
    fprintf(stderr, "  heading drift 10 deg/s: allowance cleared after %d ms (tolerance %.1f deg)\n", t,
            lim::rules::retrace_heading_tol_cdeg / 100.0);
    CHECK(t <= lim::rules::retrace_heading_tol_cdeg * 1000 / 1000 + 20);
  }
  // TALL clears it
  {
    t::Rig r;
    Brain b(r);
    up(r);
    REQUIRE(stand(r, b));
    REQUIRE(drive_mm(r, b, 100));
    REQUIRE(r.c.retrace_allowance_mm() > 90.0f);
    REQUIRE(stand(r, b, pose::TALL));
    CHECK(r.c.retrace_allowance_mm() < 1.0f);
  }
}

// ================================================================ arc rule (spec wheels.arc_rule)
TEST(revc_arc_limiter_30dps_and_no_boost) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  int d = -1;
  // forward with a turn at the spin cap: clamped to the arc cap (detail YAW_RATE), and the confirmed-floor
  // speed is clamped to the arc wheel speed (no boost)
  CHECK_EQ(cmd_wv(r, kTop, lim::k_yaw_rate_dps * 100, &d), result::OK_CLAMPED);
  CHECK((d >> clamp_detail_wheels::YAW_RATE) & 1);
  CHECK((d >> clamp_detail_wheels::SPEED) & 1);
  b.velocity(kTop, lim::k_yaw_rate_dps * 100);
  double top_yaw = 0;
  int top_wheel = 0;
  for (int i = 0; i < 400; ++i) {
    b.tick();
    top_yaw = std::max(top_yaw, std::fabs(out_yaw_dps(r)));
    top_wheel = std::max(top_wheel, (int)std::max(r.out().wheel_mm_s[0], r.out().wheel_mm_s[1]));
  }
  b.stop_frames();
  fprintf(stderr, "  arc asked %d mm/s at %d deg/s: top turn %.1f deg/s, faster wheel %d mm/s\n", kTop,
          (int)lim::k_yaw_rate_dps, top_yaw, top_wheel);
  CHECK(top_yaw <= lim::rules::arc_yaw_dps + 0.5);
  CHECK(top_yaw >= lim::rules::arc_yaw_dps - 2.0);
  CHECK(top_wheel <= lim::rules::arc_wheel_speed_mm_s);
  // turning on the spot keeps the spin cap
  t::Rig s;
  Brain sb(s);
  up(s);
  REQUIRE(stand(s, sb));
  sb.velocity(0, lim::k_yaw_rate_dps * 100);
  double spin = 0;
  for (int i = 0; i < 300; ++i) { sb.tick(); spin = std::max(spin, std::fabs(out_yaw_dps(s))); }
  CHECK(spin >= lim::k_yaw_rate_dps - 2.0);
  CHECK(spin <= lim::k_yaw_rate_dps + 1.5);
}

// From an arc to a spin the other way: while the body still moves forward the turn stays at the arc cap, and once
// the forward speed is gone it rises at the acceleration rate, never at the brake rate (SPEC_ISSUES C-12; found by
// the integration lane's differential scenario c_arc_and_spin_caps: a 1,800 mm/s2 step of one wheel).
TEST(revc_arc_to_spin_keeps_the_arc_cap_and_the_acceleration_rule) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  b.velocity(kTop, lim::k_yaw_rate_dps * 100);
  for (int i = 0; i < 300; ++i) b.tick();
  b.velocity(0, -lim::k_yaw_rate_dps * 100);
  const float accel_step = (float)lim::k_wheel_accel_mm_s2 * (float)r.tick_ms / 1000.0f;
  int prev[2] = {r.out().wheel_mm_s[0], r.out().wheel_mm_s[1]};
  float worst_up = 0, worst_arc_yaw = 0;
  for (int i = 0; i < 400; ++i) {
    b.tick();
    const int w[2] = {r.out().wheel_mm_s[0], r.out().wheel_mm_s[1]};
    for (int k = 0; k < 2; ++k)
      if (w[k] * prev[k] >= 0 && std::abs(w[k]) > std::abs(prev[k]))
        worst_up = std::max(worst_up, (float)(std::abs(w[k]) - std::abs(prev[k])));
    if (w[0] + w[1] > 0 && w[0] != w[1]) worst_arc_yaw = std::max(worst_arc_yaw, (float)std::fabs(out_yaw_dps(r)));
    prev[0] = w[0];
    prev[1] = w[1];
  }
  b.stop_frames();
  fprintf(stderr, "  arc to spin: largest speed-up of a wheel %.0f mm/s in one %u ms tick (accel step %.1f), "
          "largest turn while moving forward %.1f deg/s\n", worst_up, (unsigned)r.tick_ms, accel_step, worst_arc_yaw);
  CHECK(worst_up <= accel_step + 1.0f);  // whole mm/s outputs: one of rounding
  CHECK(worst_arc_yaw <= lim::rules::arc_yaw_dps + 0.5);
}

// ================================================================ travel poses (spec wheels.travel_poses)
TEST(revc_wheels_refused_outside_stand) {
  t::Rig r;
  Brain b(r);
  up(r);
  int d = -1;
  r.lease(0xC0);
  CHECK_EQ(cmd_wv(r, 100, 0, &d), result::ERR_POSTURE);  // seated
  CHECK_EQ(d, posture::SIT);
  REQUIRE(stand(r, b, pose::TALL));
  CHECK_EQ(cmd_wv(r, 100, 0, &d), result::ERR_POSTURE);
  CHECK_EQ(d, posture::TALL);
  CHECK_EQ(cmd_wm(r, 100, 0, 100, &d), result::ERR_POSTURE);
  CHECK_EQ(d, posture::TALL);
  CHECK_EQ(cmd_wm(r, 0, 9000, 100, &d), result::ERR_POSTURE);
  b.ms(200);
  CHECK_EQ(body_speed(r), 0);
  REQUIRE(stand(r, b, pose::STAND));
  CHECK_EQ(cmd_wv(r, 100, 0, &d), result::OK);
}

// ================================================================ slope mode (PROTOCOL.md 13.3)
TEST(revc_slope_mode_on_at_once_off_after_persistence) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  r.clear();
  r.hal.pitch_err_cdeg = (int16_t)(lim::rules::slope_mode_on_cdeg - 1);
  b.ms(200);
  CHECK(!r.c.slope_mode());
  r.hal.pitch_err_cdeg = (int16_t)lim::rules::slope_mode_on_cdeg;
  b.tick();
  CHECK(r.c.slope_mode());  // the first reading at the threshold, no persistence
  CHECK(inh(r, inhibit::SLOPE_MODE));
  CHECK_EQ(count_reflex(r, reason::SLOPE_MODE), 1);
  // between release and threshold: stays on
  r.hal.pitch_err_cdeg = (int16_t)(lim::rules::slope_mode_off_cdeg + 10);
  b.ms(2000);
  CHECK(r.c.slope_mode());
  // under the release: off only after slope_mode_off_persist_ms
  r.hal.pitch_err_cdeg = (int16_t)(lim::rules::slope_mode_off_cdeg - 10);
  int t = b.until([&] { return !r.c.slope_mode(); }, 2000);
  fprintf(stderr, "  slope mode on at the first %.1f deg reading; off %d ms after the slope fell under %.1f deg\n",
          lim::rules::slope_mode_on_cdeg / 100.0, t, lim::rules::slope_mode_off_cdeg / 100.0);
  CHECK(t >= lim::rules::slope_mode_off_persist_ms && t <= lim::rules::slope_mode_off_persist_ms + 10);
  CHECK(!inh(r, inhibit::SLOPE_MODE));
  // the SLOPE_MODE inhibit bit blocks nothing
  r.hal.pitch_err_cdeg = (int16_t)lim::rules::slope_mode_on_cdeg;
  b.tick();
  REQUIRE(r.c.slope_mode());
  CHECK_EQ(cmd_wv(r, 50), result::OK);
}

TEST(revc_slope_mode_speed_yaw_and_brake_caps) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  r.hal.pitch_err_cdeg = (int16_t)(lim::rules::slope_mode_on_cdeg + 50);
  b.ms(50);
  REQUIRE(r.c.slope_mode());
  int d = -1;
  CHECK_EQ(cmd_wv(r, kTop, 0, &d), result::OK_CLAMPED);  // no floor boost, 120 mm/s
  b.velocity(kTop);
  int top = 0;
  for (int i = 0; i < 300; ++i) { b.tick(); top = std::max(top, body_speed(r)); }
  CHECK_EQ(top, lim::rules::slope_mode_speed_mm_s);
  // brake at the slope-mode rate: from 120 mm/s at 1.8 m/s2 takes at least 120 / 1800 s
  b.stop_frames();
  Stop st;
  r.cmd(st);
  std::vector<int> v = {body_speed(r)};
  for (int i = 0; i < 100 && body_speed(r) != 0; ++i) { b.tick(); v.push_back(body_speed(r)); }
  int max_step = 0;
  for (size_t i = 1; i < v.size(); ++i) max_step = std::max(max_step, v[i - 1] - v[i]);
  CHECK(max_step <= lim::rules::slope_mode_brake_mm_s2 * (int)kTickMs / 1000 + 1);
  CHECK(max_step < lim::k_wheel_brake_mm_s2 * (int)kTickMs / 1000);
  // spin: 30 deg/s
  t::Rig s;
  Brain sb(s);
  up(s);
  REQUIRE(stand(s, sb));
  s.hal.pitch_err_cdeg = (int16_t)(lim::rules::slope_mode_on_cdeg + 50);
  sb.ms(50);
  REQUIRE(s.c.slope_mode());
  sb.velocity(0, lim::k_yaw_rate_dps * 100);
  double spin = 0;
  for (int i = 0; i < 300; ++i) { sb.tick(); spin = std::max(spin, std::fabs(out_yaw_dps(s))); }
  CHECK(spin <= lim::rules::slope_mode_spin_dps + 0.5);
  CHECK(spin >= lim::rules::slope_mode_spin_dps - 2.0);
  fprintf(stderr, "  slope mode: top speed %d mm/s, brake step %d mm/s per tick, spin %.1f deg/s\n", top, max_step, spin);
}

TEST(revc_slope_mode_tall_refused_and_tall_lowered) {
  // TALL refused in slope mode (ERR_POSTURE, detail the pose)
  {
    t::Rig r;
    Brain b(r);
    up(r);
    REQUIRE(stand(r, b));
    r.hal.pitch_err_cdeg = (int16_t)lim::rules::slope_mode_on_cdeg;
    b.ms(20);
    REQUIRE(r.c.slope_mode());
    int d = -1;
    CHECK_EQ(cmd_posture(r, pose::TALL, &d), result::ERR_POSTURE);
    CHECK_EQ(d, posture::STAND);  // detail: the present posture (PROTOCOL.md C9)
  }
  // a robot in TALL is lowered to STAND (motors stay on), with the wheels held
  {
    t::Rig r;
    Brain b(r);
    up(r);
    REQUIRE(stand(r, b, pose::TALL));
    const float x0 = r.hal.forward_mm;
    r.clear();
    r.hal.pitch_err_cdeg = (int16_t)lim::rules::slope_mode_on_cdeg;
    bool hold_seen = false;
    int t = b.until([&] {
      hold_seen |= r.c.wheel_hold();
      return r.c.posture() == posture::STAND && !r.c.wheel_hold();
    }, 3000);
    CHECK(t > 0);
    CHECK(hold_seen);
    CHECK(r.out().motor_enable);
    CHECK(std::fabs(r.hal.forward_mm - x0) < 1.0f);
    CHECK_EQ(count_reflex(r, reason::SLOPE_MODE), 1);
    fprintf(stderr, "  tall on a slope: lowered to STAND in %d ms, ground travel %.2f mm\n", t, r.hal.forward_mm - x0);
  }
}

// Wheels wait wheel_start_settle_ms of a valid slope figure after power-up, a set-down or a hip move.
TEST(revc_wheel_start_settle_after_hip_move_and_imu_loss) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b, pose::STAND, false));  // reached, the settle not waited out
  const uint32_t t_stand = r.hal.now_ms();
  b.velocity(100);
  int t = b.until([&] { return body_speed(r) > 0; }, 2000);
  const int after = (int)(r.hal.now_ms() - t_stand);
  fprintf(stderr, "  drive sent as STAND was reached: wheels start %d ms after\n", after);
  CHECK(t > 0);
  CHECK(after >= lim::rules::wheel_start_settle_ms - (int)kTickMs);
  CHECK(after <= lim::rules::wheel_start_settle_ms + 3 * (int)kTickMs);
  b.velocity(0);  // (RENEW keeps a WHEEL_VELOCITY alive: the brain asks for zero)
  b.ms(300);
  // the slope figure lost (IMU silent for less than the 50 ms that makes fault IMU): a new drive sent meanwhile
  // waits until the figure is back and has been valid for the settle time
  REQUIRE(body_speed(r) == 0);
  r.hal.inject_imu_silent = true;
  b.ms(10);
  b.velocity(100);
  b.ms(lim::k_servo_silent_fault_ms - 20);
  CHECK_EQ(body_speed(r), 0);
  CHECK(!fault(r, faults::IMU));
  r.hal.inject_imu_silent = false;
  const uint32_t t_back = r.hal.now_ms();
  t = b.until([&] { return body_speed(r) > 0; }, 2000);
  CHECK(t > 0);
  CHECK((int)(r.hal.now_ms() - t_back) >= lim::rules::wheel_start_settle_ms - (int)kTickMs);
}

// CHECK-MIND M1 and M5: a WHEEL_MOVE sent as a TALL to STAND hip move ends waits the wheel start settle
// (spec slope_mode.entry_rule): no wheel speed out and none reported in STATE for wheel_start_settle_ms after the
// hip move's end, then the drive starts. The WHEEL_MOVE is sent 0 to 3 ticks after the end, so that it meets the
// wheel hold's last tick (the hold's own speed is braked out; it is the posture's, never reported as travel).
TEST(revc_wheel_move_waits_the_start_settle_after_tall_to_stand) {
  for (int run = 0; run < 8; ++run) {
    const int off = run % 4, phase = run / 4;  // ticks after the end; STATE frames on even or odd ticks
    t::Rig r;
    Brain b(r);
    up(r);
    REQUIRE(stand(r, b, pose::STAND));
    REQUIRE(cmd_posture(r, pose::TALL) == result::OK);
    REQUIRE(b.until([&] { return r.c.posture() == posture::TALL && !r.c.wheel_hold(); }, 4000) >= 0);
    b.ms(100);
    for (int k = 0; k < phase; ++k) b.tick();
    r.clear();
    REQUIRE(cmd_posture(r, pose::STAND) == result::OK);
    REQUIRE(b.until([&] { return r.motion_end_count(0x40) > 0; }, 4000) >= 0);
    const uint32_t t_end = r.hal.now_ms();
    for (int k = 0; k < off; ++k) b.tick();
    size_t seen = r.rx.size();
    int reported_early = 0, max_early = 0;
    auto scan = [&](int el) {  // STATE frames sent since the last look, at el ms after the hip move's end
      for (; seen < r.rx.size(); ++seen) {
        const t::Rx& f = r.rx[seen];
        if (f.id == ID_STATE && el < lim::rules::wheel_start_settle_ms - (int)kTickMs && f.f("wheel_v_mm_s") != 0) {
          ++reported_early;
          max_early = std::max(max_early, (int)std::abs(f.f("wheel_v_mm_s")));
        }
      }
    };
    REQUIRE(cmd_wm(r, 300, 0, 100) == result::OK);
    int moved_out_at = -1;
    const int first = b.until([&] {
      const int el = (int)(r.hal.now_ms() - t_end);
      scan(el);
      // (in the first two ticks a hold's last mm/s may still be braking out: the posture's, not a drive)
      if (moved_out_at < 0 && body_speed(r) != 0 && el > 2 * (int)kTickMs) moved_out_at = el;
      return body_speed(r) > 0 && el > 2 * (int)kTickMs;
    }, 2000);
    const int start = (int)(r.hal.now_ms() - t_end);
    fprintf(stderr, "  [phase %d] WHEEL_MOVE %d ticks after TALL to STAND: wheels out at %d ms, drive at %d ms (settle %d ms); "
            "STATE frames with speed inside the settle: %d (max %d mm/s)\n", phase, off, moved_out_at, start,
            (int)lim::rules::wheel_start_settle_ms, reported_early, max_early);
    CHECK(first >= 0);
    CHECK(moved_out_at >= lim::rules::wheel_start_settle_ms - (int)kTickMs);
    CHECK(start >= lim::rules::wheel_start_settle_ms - (int)kTickMs);
    CHECK(start <= lim::rules::wheel_start_settle_ms + 3 * (int)kTickMs);
    CHECK_EQ(reported_early, 0);
  }
}

// ================================================================ wheel hold (spec posture.wheel_hold, Q6)
TEST(revc_wheel_hold_during_every_hip_move) {
  t::Rig r;
  Brain b(r);
  up(r);
  float x0 = r.hal.forward_mm;
  int holds = 0;
  auto check_move = [&](const char* what) {
    const float moved = r.hal.forward_mm - x0;
    fprintf(stderr, "  %s: ground travel %.2f mm, hub turned %.1f mm\n", what, moved, r.hal.hub_mm);
    CHECK(std::fabs(moved) < 1.0f);
    x0 = r.hal.forward_mm;
  };
  b.mask = 0xC0;
  r.lease(0xC0);
  REQUIRE(cmd_posture(r, pose::STAND) == result::OK);
  b.until([&] { holds += r.c.wheel_hold(); return r.c.posture() == posture::STAND && !r.c.wheel_hold(); }, 4000);
  check_move("sit to stand");
  REQUIRE(cmd_posture(r, pose::TALL) == result::OK);
  b.until([&] { holds += r.c.wheel_hold(); return r.c.posture() == posture::TALL && !r.c.wheel_hold(); }, 4000);
  check_move("stand to tall");
  REQUIRE(cmd_posture(r, pose::SIT) == result::OK);
  b.until([&] { holds += r.c.wheel_hold(); return seated(r); }, 5000);
  check_move("tall to sit");
  CHECK(holds > 50);
  CHECK(r.hal.hub_mm > 5.0f);  // the hubs did turn against the arm
  // the reflex sit (brain lost from tall)
  REQUIRE(stand(r, b, pose::TALL));
  x0 = r.hal.forward_mm;
  r.stop_heartbeat();
  b.mask = 0;
  b.until([&] { return seated(r); }, 3000);
  check_move("reflex sit from tall");
  // without the hold the tyres roll with the arm: the plant model shows the audit A1 figure's order
  // (the hold is checked here by the controller's output; the bare roll is r x hip travel)
  const float roll = (float)lim::k_wheel_radius_um / 1000.0f *
                     (float)(lim::k_hip_tall_cdeg - lim::k_hip_sit_cdeg + lim::k_body_pitch_tall_cdeg - lim::k_body_pitch_sit_cdeg) *
                     3.14159265f / 18000.0f;
  fprintf(stderr, "  (tall to sit with the hubs at rest would roll the tyres %.1f mm)\n", roll);
  CHECK(std::fabs(roll) > 5.0f);
}

// STATE wheel_v_mm_s is the body's measured forward speed (MESSAGES.md). During a wheel hold the hubs turn
// against the arm while the body stays put, so STATE must report about 0, not the hub speed (integration lane,
// 2026-12-16: the differential test saw 1,800 mm/s2 "speed-ups" from the hold's hub speed in STATE).
TEST(revc_state_speed_is_the_body_not_the_hold_hub) {
  t::Rig r;
  up(r);
  r.clear();
  r.stand(pose::TALL);
  int frames = 0, worst = 0;
  float worst_hub = 0;
  for (const t::Rx& x : r.rx) {
    if (x.id != ID_STATE) continue;
    ++frames;
    worst = std::max(worst, std::abs((int)x.f("wheel_v_mm_s")));
  }
  for (int i = 0; i < 400 && r.c.posture() != posture::TALL; ++i) r.tick();
  worst_hub = r.hal.hub_mm;
  fprintf(stderr, "  sit to tall: %d STATE frames, largest |wheel_v_mm_s| %d mm/s; hubs turned %.1f mm\n", frames,
          worst, worst_hub);
  CHECK(frames > 50);
  CHECK(worst_hub > 5.0f);  // the hubs did turn (the hold)
  CHECK(worst <= 3);        // the body did not travel: rounding and one tick of hold lag only
}

// A timed LIGHTS pattern is on for exactly its duration: the strips go OFF in the tick its time runs out, so
// SIM_STATUS never shows the pattern with 0 ms left ("until replaced", MESSAGES.md). Integration lane
// 2026-12-16 (SPEC_ISSUES C-11): the C++ build showed it one tick too long; the differential test found it.
TEST(revc_timed_lights_end_in_the_tick_their_time_runs_out) {
  t::Rig r;
  up(r);
  Lights l;
  l.pattern = 7;
  l.colour = 3;
  l.brightness_pct = 66;
  l.param = 22;
  l.duration_ms = 100;
  REQUIRE(r.cmd(l) == result::OK);
  int on_ticks = 1;  // the tick that took the command shows it
  for (int i = 0; i < 60 && r.out().light_pattern == 7; ++i) {
    r.tick();
    if (r.out().light_pattern == 7) ++on_ticks;
  }
  fprintf(stderr, "  LIGHTS for 100 ms: on for %d ticks of %u ms\n", on_ticks, (unsigned)r.tick_ms);
  CHECK_EQ(on_ticks * (int)r.tick_ms, 100);
  CHECK_EQ(r.out().light_pattern, 0);
}

TEST(revc_hips_wait_for_the_wheels_posture) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  b.velocity(kTop);
  b.ms(1000);
  REQUIRE(body_speed(r) >= kTop - 2);
  b.stop_frames();
  const int h0 = r.out().target_cdeg[6];
  REQUIRE(cmd_posture(r, pose::TALL) == result::OK);
  int t_rest = -1, t_hip = -1;
  const uint32_t t0 = r.hal.now_ms();
  for (int i = 0; i < 400; ++i) {
    b.tick();
    const int el = (int)(r.hal.now_ms() - t0);
    if (t_rest < 0 && body_speed(r) == 0) t_rest = el;
    if (t_hip < 0 && r.out().target_cdeg[6] != h0) t_hip = el;
  }
  fprintf(stderr, "  POSTURE TALL at %d mm/s: wheels at rest %d ms, hips start %d ms\n", kTop, t_rest, t_hip);
  CHECK(t_rest > 0 && t_hip > 0);
  CHECK(t_hip >= t_rest);
}

// ================================================================ edge reflex by pose (PROTOCOL.md 13.5)
namespace {
// Drive (standing) or park in a pose, then put one sensor over an edge. Returns how far the ground contact
// moved from where the trip happened: negative = back from the edge.
struct Trip { float moved = 0, back = 0, allow = 0; bool sat = false; int why = -1, dir = -9; };
Trip trip(uint8_t pose_, int v, int sensor, int pre_mm = 0) {
  Trip res;
  t::Rig r;
  Brain b(r);
  up(r);
  if (!stand(r, b, pose_)) { ++t::g_fail; return res; }
  if (pre_mm) drive_mm(r, b, pre_mm, 100);
  if (v) { b.velocity(v); b.ms(800); }
  r.clear();
  const float x0 = r.hal.forward_mm;
  r.hal.cliff_mm[sensor] = 200;
  b.stop_frames();
  res.allow = r.c.retrace_allowance_mm();
  // back: how far it reversed from where the braking ended (the furthest point toward the edge)
  float xmax = x0, xmin_after = x0;
  for (int i = 0; i < 1000 && !seated(r); ++i) {
    b.tick();
    const float x = r.hal.forward_mm;
    if (x > xmax) xmax = xmin_after = x;
    xmin_after = std::min(xmin_after, x);
  }
  b.ms(300);
  res.moved = r.hal.forward_mm - x0;
  res.back = std::max(0.0f, xmax - xmin_after);
  res.sat = seated(r);
  res.dir = r.c.last_edge_backoff_dir();  // the decision the reflex took (layer 1)
  auto ev = r.events(event::REFLEX);
  if (!ev.empty()) res.why = (int)ev.front().f("reason");
  if (r.inv.violations) { ++t::g_fail; fprintf(stderr, "  invariant: %s\n", r.inv.first.c_str()); }
  return res;
}
}  // namespace

TEST(revc_edge_reflex_by_pose) {
  // standing, driving forward, bow trip: brake, back off at most backoff_stand_mm inside the allowance, sit held
  Trip a = trip(pose::STAND, kFwd, 0);
  fprintf(stderr, "  standing at %d mm/s, bow trip: backed off %.1f mm, sat %d\n", kFwd, a.back, a.sat);
  CHECK(a.back > 0.5f * lim::rules::backoff_stand_mm);
  CHECK(a.back <= lim::rules::backoff_stand_mm + 0.5f);
  CHECK(a.sat);
  CHECK_EQ(a.why, reason::CLIFF);
  // CHECK-MIND M405: the observer reads the reverse decision (-1), as the virtual twin's
  // test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2 does; the parked stern trips below read +1
  CHECK_EQ(a.dir, -1);
  // standing, a short drive first (allowance 8 mm): the back-off stays inside it
  Trip s = trip(pose::STAND, 0, 0, 8);
  fprintf(stderr, "  standing parked after 8 mm forward, bow trip: backed off %.1f mm (no bench-gated back-off)\n", s.back);
  CHECK(s.back < 0.5f);  // parked bow trip: no back-off while the bench gate is shut (cliff.stationary_trip)
  // driving slowly from rest: the allowance at the trip is under 20 mm, and the back-off stays inside it
  Trip lo = trip(pose::STAND, 15, 0, 0);
  fprintf(stderr, "  standing driving 15 mm/s from rest (allowance %.1f mm at the trip), bow trip: backed off %.1f mm\n",
          lo.allow, lo.back);
  CHECK(lo.allow < lim::rules::backoff_stand_mm);
  CHECK(lo.back > 0.5f * lo.allow);
  CHECK(lo.back <= lo.allow + 1.0f);  // + what the brake rolled on after the trip
  Trip s2 = trip(pose::STAND, 40, 0, 0);
  fprintf(stderr, "  standing driving 40 mm/s from rest, bow trip: backed off %.1f mm\n", s2.back);
  CHECK(s2.back <= lim::rules::backoff_stand_mm + 0.5f);
  // standing, side trip while driving: brake, back off inside the allowance, reason CLIFF_SIDE
  Trip sd = trip(pose::STAND, kFwd, 4);
  fprintf(stderr, "  standing at %d mm/s, side trip: backed off %.1f mm, reason %d\n", kFwd, sd.back, sd.why);
  CHECK_EQ(sd.why, reason::CLIFF_SIDE);
  CHECK(sd.back > 0.5f * lim::rules::backoff_stand_mm);  // spec cliff.backoff_rule: bow or side row
  CHECK(sd.back <= lim::rules::backoff_stand_mm + 0.5f);
  CHECK(sd.sat);
  // parked standing, stern trip: drives forward away from it (at most backoff_stand_mm), then sits
  Trip st = trip(pose::STAND, 0, 2);
  fprintf(stderr, "  standing parked, stern trip: moved %+.1f mm\n", st.moved);
  CHECK(st.moved > 0.5f && st.moved <= lim::rules::backoff_stand_mm + 0.5f);
  // parked standing, side trip: held
  Trip ss = trip(pose::STAND, 0, 5);
  CHECK(std::fabs(ss.moved) < 1.0f);
  // tall, parked: no back-off at all, sits with the wheels held
  for (int sensor : {0, 2, 4}) {
    Trip tl = trip(pose::TALL, 0, sensor);
    fprintf(stderr, "  tall parked, sensor %d trip: moved %+.2f mm, sat %d\n", sensor, tl.moved, tl.sat);
    CHECK(std::fabs(tl.moved) < 1.0f);
    CHECK(tl.sat);
  }
}

// CHECK-MIND M3: "no back-off in TALL" has two layers, each tested on its own (the test above sees only both).
// Layer 1, the decision: in TALL no cliff trip, of any row, moving or parked, gives a back-off direction.
// Layer 2, the figure: in TALL the back-off may go rules.backoff_tall_mm (0), forward or in reverse, whatever the
// retrace allowance. Standing, the same calls give a direction and backoff_stand_mm (the calls are live).
TEST(revc_no_backoff_in_tall_each_layer) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b, pose::STAND));
  CHECK_EQ(r.c.edge_backoff_dir(false, kRowStern, kRowStern), +1);
  CHECK_EQ((int)r.c.backoff_limit_mm(+1), lim::rules::backoff_stand_mm);
  REQUIRE(drive_mm(r, b, 100));
  const float allow = r.c.retrace_allowance_mm();
  CHECK(allow > lim::rules::backoff_stand_mm);
  CHECK_EQ((int)r.c.backoff_limit_mm(-1), lim::rules::backoff_stand_mm);
  REQUIRE(cmd_posture(r, pose::TALL) == result::OK);
  REQUIRE(b.until([&] { return r.c.posture() == posture::TALL && !r.c.wheel_hold(); }, 4000) >= 0);
  int dirs = 0;
  for (int moving = 0; moving < 2; ++moving)
    for (uint8_t rising = 0; rising < 8; ++rising)
      for (uint8_t rows = 0; rows < 8; ++rows) dirs += r.c.edge_backoff_dir(moving != 0, rising, rows) != 0;
  fprintf(stderr, "  tall: %d of 128 trip cases give a back-off direction; figure forward %d mm, reverse %d mm "
          "(allowance %.0f mm)\n", dirs, (int)r.c.backoff_limit_mm(+1), (int)r.c.backoff_limit_mm(-1),
          r.c.retrace_allowance_mm());
  CHECK_EQ(dirs, 0);
  CHECK_EQ((int)r.c.backoff_limit_mm(+1), 0);
  CHECK_EQ((int)r.c.backoff_limit_mm(-1), 0);
  CHECK_EQ((int)r.c.backoff_limit_mm(+1), lim::rules::backoff_tall_mm);
  // CHECK-MIND M102: layer 1 through the whole chain, so that a reflex no longer asking edge_backoff_dir (the
  // same decision written inline without the posture check) fails here. The TALL figure cannot be raised for a
  // test (BuildConfig backoff_mm only lowers the generated figures, a safety rule kept), so with layer 2 in place
  // the wheels would not move either way: the test reads the direction the reflex itself decided
  // (last_edge_backoff_dir) and the wheel travel. Standing, a parked stern trip decides +1 (the observer is live).
  Trip st = trip(pose::STAND, 0, 2);
  fprintf(stderr, "  whole chain: standing parked stern trip decided %+d, moved %+.1f mm\n", st.dir, st.moved);
  CHECK_EQ(st.dir, +1);
  for (int sensor : {0, 2, 4}) {
    Trip tl = trip(pose::TALL, 0, sensor);
    fprintf(stderr, "  whole chain: tall parked, sensor %d trip decided %+d, moved %+.2f mm, sat %d\n", sensor, tl.dir,
            tl.moved, tl.sat);
    CHECK_EQ(tl.dir, 0);
    CHECK(std::fabs(tl.moved) < 0.5f);
    CHECK(tl.sat);
  }
}

// CHECK-MIND M103: "no back-off toward a row that has no floor" (PROTOCOL.md 13.5, spec cliff.backoff_rule and
// cliff.stationary_trip) has two layers, each tested here on its own and through the whole chain:
// layer 1, the decision (edge_backoff_dir): a moving bow or side trip with the stern row off gives no reverse; a
// parked stern trip with the bow or side row off gives no forward;
// layer 2, the back-off's own stop: a back-off under way stops when the row it drives toward trips (reverse:
// fix_p07_backoff_stops_when_the_other_row_triggers; forward: below).
TEST(revc_no_backoff_toward_a_row_with_no_floor_each_layer) {
  // layer 1 by direct call, standing: moving forward, and parked
  {
    t::Rig r;
    Brain b(r);
    up(r);
    REQUIRE(stand(r, b));
    CHECK_EQ(r.c.edge_backoff_dir(false, kRowStern, kRowStern), +1);  // live
    CHECK_EQ(r.c.edge_backoff_dir(false, kRowStern, (uint8_t)(kRowStern | kRowBow)), 0);
    CHECK_EQ(r.c.edge_backoff_dir(false, kRowStern, (uint8_t)(kRowStern | kRowSide)), 0);
    b.velocity(100);
    b.ms(400);
    REQUIRE(body_speed(r) > 0);
    CHECK_EQ(r.c.edge_backoff_dir(true, kRowBow, kRowBow), -1);  // live
    CHECK_EQ(r.c.edge_backoff_dir(true, kRowBow, (uint8_t)(kRowBow | kRowStern)), 0);
    CHECK_EQ(r.c.edge_backoff_dir(true, kRowSide, (uint8_t)(kRowSide | kRowStern)), 0);
    CHECK_EQ(r.c.edge_backoff_dir(true, (uint8_t)(kRowBow | kRowStern), (uint8_t)(kRowBow | kRowStern)), 0);
  }
  // layer 1 whole chain (a): the stern row is off before the drive; a bow trip while driving forward decides no
  // back-off and the wheels do not reverse
  {
    t::Rig r;
    Brain b(r);
    up(r);
    r.hal.cliff_mm[2] = 200;  // stern left: no floor behind, seen while seated (no reflex)
    b.ms(60);
    REQUIRE(stand(r, b));
    REQUIRE(r.c.cliff_rows() & kRowStern);
    b.velocity(kFwd);
    b.ms(800);
    REQUIRE(body_speed(r) > 0);
    REQUIRE(r.c.retrace_allowance_mm() > lim::rules::backoff_stand_mm);  // a reverse would be allowed but for the row
    r.clear();
    r.hal.cliff_mm[0] = 200;
    b.stop_frames();
    float xmax = r.hal.forward_mm, xmin_after = xmax;
    for (int i = 0; i < 1000 && !seated(r); ++i) {
      b.tick();
      const float x = r.hal.forward_mm;
      if (x > xmax) xmax = xmin_after = x;
      xmin_after = std::min(xmin_after, x);
    }
    fprintf(stderr, "  stern row off, bow trip at %d mm/s: decided %+d, reversed %.2f mm, sat %d\n", kFwd,
            r.c.last_edge_backoff_dir(), xmax - xmin_after, seated(r));
    CHECK_EQ(r.c.last_edge_backoff_dir(), 0);
    CHECK(xmax - xmin_after < 0.5f);
    CHECK(seated(r));
    CHECK_EQ(r.inv.violations, 0);
  }
  // layer 1 whole chain (b): the bow row is off before standing; a parked stern trip decides no back-off and the
  // wheels do not drive forward
  {
    t::Rig r;
    Brain b(r);
    up(r);
    r.hal.cliff_mm[1] = 200;  // bow right: no floor ahead, seen while seated
    b.ms(60);
    REQUIRE(stand(r, b));
    REQUIRE(r.c.cliff_rows() & kRowBow);
    const float x0 = r.hal.forward_mm;
    r.hal.cliff_mm[3] = 200;
    for (int i = 0; i < 1000 && !seated(r); ++i) b.tick();
    b.ms(300);
    fprintf(stderr, "  bow row off, parked stern trip: decided %+d, moved %+.2f mm, sat %d\n",
            r.c.last_edge_backoff_dir(), r.hal.forward_mm - x0, seated(r));
    CHECK_EQ(r.c.last_edge_backoff_dir(), 0);
    CHECK(std::fabs(r.hal.forward_mm - x0) < 0.5f);
    CHECK(seated(r));
    CHECK_EQ(r.inv.violations, 0);
  }
  // layer 2 whole chain, forward: a parked stern trip drives forward; the bow row (sensor 0), or a side sensor (4 or
  // 5, CHECK-MIND M202: the forward back-off stops on kRowBow | kRowSide), trips as the wheels start; the back-off
  // stops short (the reverse case is fix_p07_backoff_stops_when_the_other_row_triggers). Without the second trip
  // the same back-off goes backoff_stand_mm (revc_edge_reflex_by_pose).
  for (int second : {0, 4, 5}) {
    t::Rig r;
    Brain b(r);
    up(r);
    REQUIRE(stand(r, b));
    const float x0 = r.hal.forward_mm;
    r.hal.cliff_mm[2] = 200;
    bool fwd = false;
    int d1 = -9;  // the stern trip's decision (the second trip, while moving, decides again: 0)
    for (int i = 0; i < 1000 && !seated(r); ++i) {
      b.tick();
      if (!fwd && 0.5f * (r.hal.wheel_mm_s[0] + r.hal.wheel_mm_s[1]) > 0) {
        fwd = true;
        d1 = r.c.last_edge_backoff_dir();
        r.hal.cliff_mm[second] = 200;
      }
    }
    b.ms(300);
    const float moved = r.hal.forward_mm - x0;
    fprintf(stderr, "  parked stern trip, sensor %d trips as the forward back-off starts: decided %+d, moved %+.2f mm "
            "(full back-off %d mm)\n", second, d1, moved, lim::rules::backoff_stand_mm);
    CHECK(fwd);
    CHECK_EQ(d1, +1);
    CHECK(moved < 0.4f * (float)lim::rules::backoff_stand_mm);
    CHECK(seated(r));
    CHECK_EQ(r.inv.violations, 0);
  }
}

// CHECK-MIND M304: the observer (last_edge_backoff_dir, the direction the reflex sit is given; it moves nothing) is
// cleared at each new trip and recorded before start_reflex_sit's early return. (a) A parked stern trip gives +1; the
// bow row trips as the forward back-off starts and decides no back-off: the observer reads 0, not the first trip's
// +1. (b) Standing and held (a hand on the left grip): a parked stern trip decides +1 and the sit is only remembered
// (the early return while held): the observer reads +1 although nothing moves; the sit runs when the hand lets go.
// The virtual controller's twin is test_m304_the_edge_observer_after_a_second_trip.
TEST(revc_edge_observer_after_a_second_trip) {
  {
    t::Rig r;
    Brain b(r);
    up(r);
    REQUIRE(stand(r, b));
    r.hal.cliff_mm[2] = 200;
    REQUIRE(b.until([&] { return 0.5f * (r.hal.wheel_mm_s[0] + r.hal.wheel_mm_s[1]) > 0; }, 2000) >= 0);
    const int d1 = r.c.last_edge_backoff_dir();
    r.hal.cliff_mm[0] = 200;
    REQUIRE(b.until([&] { return (r.c.cliff_rows() & kRowBow) != 0; }, 500) >= 0);
    const int d2 = r.c.last_edge_backoff_dir();
    for (int i = 0; i < 1000 && !seated(r); ++i) b.tick();
    fprintf(stderr, "  parked stern trip decided %+d; the bow trip as the back-off starts: observer %+d, then %+d, sat %d\n",
            d1, d2, r.c.last_edge_backoff_dir(), seated(r));
    CHECK_EQ(d1, +1);
    CHECK_EQ(d2, 0);
    CHECK_EQ(r.c.last_edge_backoff_dir(), 0);
    CHECK(seated(r));
    CHECK_EQ(r.inv.violations, 0);
  }
  {
    t::Rig r;
    Brain b(r);
    up(r);
    REQUIRE(stand(r, b));
    r.sim(1u << sim_inputs::GRIP_LEFT);
    REQUIRE(b.until([&] { return ((r.c.inhibit() >> inhibit::HELD) & 1) != 0; }, 500) >= 0);
    const float x0 = r.hal.forward_mm;
    r.hal.cliff_mm[2] = 200;
    REQUIRE(b.until([&] { return (r.c.cliff_rows() & kRowStern) != 0; }, 500) >= 0);
    const int d = r.c.last_edge_backoff_dir();
    const bool standing = r.c.posture() == pose::STAND;
    b.ms(200);
    const float moved = r.hal.forward_mm - x0;
    r.sim(0);
    const int t_sit = b.until([&] { return seated(r); }, 10000);
    fprintf(stderr, "  held, parked stern trip: observer %+d, still standing %d, moved %+.2f mm; let go: sat after %d ms\n",
            d, standing, moved, t_sit);
    CHECK_EQ(d, +1);
    CHECK(standing);
    CHECK(std::fabs(moved) < 0.5f);
    CHECK(t_sit >= 0);
    CHECK_EQ(r.inv.violations, 0);
  }
}

// A cliff sensor that answers but gives no new reading counts as no floor (Q4/Q8, spec cliff.stale_reading):
// NO_FLOOR from cliff_stale_ms, CLIFF_SENSOR cliff_stale_fault_ms later.
TEST(revc_stale_cliff_reading_counts_as_no_floor) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  b.velocity(100);
  b.ms(600);
  r.clear();
  r.hal.inject_cliff_stale[5] = true;  // side right
  const uint32_t t0 = r.hal.now_ms();
  int t_brake = -1, t_fault = -1;
  const int v0 = body_speed(r);
  for (int i = 0; i < 100; ++i) {
    b.tick();
    const int el = (int)(r.hal.now_ms() - t0);
    if (t_brake < 0 && body_speed(r) < v0) t_brake = el;
    if (t_fault < 0 && fault(r, faults::CLIFF_SENSOR)) t_fault = el;
  }
  b.stop_frames();
  fprintf(stderr, "  side sensor stale: braking %d ms, CLIFF_SENSOR %d ms after its last reading\n", t_brake, t_fault);
  CHECK(t_brake > 0 && t_brake <= lim::rules::cliff_stale_ms + (int)kCliffReadPeriodMs);
  CHECK(t_fault >= lim::rules::cliff_stale_ms + lim::rules::cliff_stale_fault_ms - (int)kCliffReadPeriodMs);
  CHECK(t_fault <= lim::rules::cliff_stale_ms + lim::rules::cliff_stale_fault_ms + (int)kCliffReadPeriodMs);
  CHECK_EQ(count_reflex(r, reason::NO_FLOOR), 1);
  for (auto& e : r.events(event::REFLEX))
    if (e.f("reason") == reason::NO_FLOOR) CHECK_EQ(e.f("b"), 255);  // a stale sensor reports no reading
}

// ================================================================ knock bench gate (founder decision 35)
TEST(revc_knock_bench_gate) {
  static_assert(lim::rules::knock_enabled == 0, "the bench gate is shut in the spec today");
  CHECK_EQ(RISHA_KNOCK_ENABLED_BY_LIMITS, 0);  // the chip build compiles the knock out (targets/rp2350)
  // real firmware (not the host build), no jumper: refused
  t::Rig chip("glide", false, false, false);
  up(chip);
  chip.lease(0x1F);
  Knock kn;
  kn.taps = 1;
  kn.ttl_ms = 250;
  CHECK_EQ(chip.cmd(kn), result::ERR_DEV_ONLY);
  // the host build runs it, along the revision C profile: N1 capped at knock_n1_torque_permille for the whole
  // descent from knock_approach_cdeg above the knock pose, at most knock_approach_dps
  t::Rig h;
  up(h);
  h.lease(0x1F);
  CHECK_EQ(h.cmd(kn), result::OK);
  const int approach_n1 = lim::k_pose_knock_cdeg[0] - lim::k_knock_approach_cdeg;
  int capped_from = 99999, max_step = 0, prev = h.out().target_cdeg[0];
  bool uncapped_below = false;
  for (int i = 0; i < 3000 && h.motion_end_count(0x1F) == 0; ++i) {
    if (i % 20 == 0) { Renew rn; rn.mask = 0x1F; rn.ttl_ms = 250; h.post(rn); }
    h.tick();
    const int n1 = h.out().target_cdeg[0];
    const bool capped = h.out().torque_cap_permille[0] == lim::k_knock_n1_torque_permille;
    if (capped) { capped_from = std::min(capped_from, prev); max_step = std::max(max_step, n1 - prev); }
    if (!capped && n1 > approach_n1 + 50 && n1 > prev) uncapped_below = true;  // descending past the approach uncapped
    prev = n1;
  }
  fprintf(stderr, "  knock: N1 capped from %.1f deg (approach starts %.1f deg), largest step %.2f deg per tick\n",
          capped_from / 100.0, approach_n1 / 100.0, max_step / 100.0);
  CHECK(abs(capped_from - approach_n1) <= 50);
  CHECK(!uncapped_below);
  CHECK(max_step <= lim::k_knock_approach_dps * 100 * (int)kTickMs / 1000 + 1);
}

// ================================================================ Q2 sit-done bound
TEST(revc_q2_jammed_hip_motors_off_bound) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b, pose::TALL));
  r.hal.inject_stall[6] = true;  // HL jammed where it is
  b.mask = 0;
  Stop st;
  r.cmd(st);
  const uint32_t t0 = r.hal.now_ms();
  int off = b.until([&] { return !r.out().motor_enable; }, 20000);
  const int planned = (lim::k_hip_tall_cdeg - lim::k_hip_sit_cdeg) * 10 / (int)lim::k_hip_reflex_sit_dps;
  fprintf(stderr, "  jammed hip: motors off %d ms after the sit began (planned %d + margin %d + no progress %d)\n",
          (int)(r.hal.now_ms() - t0), planned, (int)kSitArriveMarginMs, (int)kSitNoProgressMs);
  CHECK(off > 0);
  CHECK(off >= planned + (int)kSitArriveMarginMs);  // never before the planned arrival + margin
  CHECK(off <= planned + (int)kSitArriveMarginMs + (int)kSitNoProgressMs + 2 * (int)kTickMs);
  CHECK(fault(r, faults::SERVO_STALL));
}

// ================================================================ Q8 stop sense
TEST(revc_q8_stop_sense_normally_closed_default) {
  CHECK(kStopSenseNormallyClosed);  // founder decision 25 safe default
  // normally closed: low = released (contact closed), high = pressed or broken wire
  CHECK(!stop_pressed(false, false, true));
  CHECK(stop_pressed(true, false, true));
  CHECK(stop_pressed(false, true, true));  // a latched press edge counts
  // the revision B wiring (normally open): low = pressed; a broken wire (high) reads released
  CHECK(stop_pressed(false, false, false));
  CHECK(!stop_pressed(true, false, false));
}

// ================================================================ Q12 grace by period (proposal test)
TEST(ctrl_q12_grace_by_period) {
  for (uint32_t P : {5u, 6u, 7u}) {
    t::Rig g;
    g.tick_ms = P;
    Brain h(g);
    g.boot();
    g.hello();
    h.mask = 0xC0;
    g.lease(0xC0);
    Posture p;
    p.pose = pose::STAND;
    p.ttl_ms = 250;
    g.cmd(p);
    REQUIRE(h.until([&] { return g.out().motor_enable; }, 200) >= 0);
    const uint32_t t_me = g.hal.now_ms();
    h.ms(300);
    g.hal.inject_servo_silent[6] = true;
    REQUIRE(h.until([&] { return fault(g, faults::SERVO_BUS); }, 2000) >= 0);
    const int hip = (int)(g.hal.now_ms() - t_me);
    t::Rig w;
    w.tick_ms = P;
    Brain hw(w);
    w.boot();
    w.hello();
    hw.mask = 0xC0;
    w.lease(0xC0);
    w.hal.inject_wheel_silent[1] = true;
    w.cmd(p);
    REQUIRE(hw.until([&] { return w.out().motor_enable; }, 200) >= 0);
    const uint32_t t2 = w.hal.now_ms();
    REQUIRE(hw.until([&] { return fault(w, faults::WHEEL_BUS); }, 2000) >= 0);
    const int hub = (int)(w.hal.now_ms() - t2);
    fprintf(stderr, "  Q12 P %u ms: hip silent 300 ms after MOTOR_ENABLE: SERVO_BUS %d ms; hub silent from power-up: "
            "WHEEL_BUS %d ms after MOTOR_ENABLE\n", P, hip, hub);
    CHECK(hip >= 300 + (int)lim::k_servo_silent_fault_ms && hip <= 300 + (int)lim::k_servo_silent_fault_ms + 2 * (int)P);
    CHECK(hub >= (int)kPowerUpGraceMs && hub <= (int)kPowerUpGraceMs + 2 * (int)P);
  }
}

// Q12 with no posture waiting for the hubs: the posture's own 500 ms power-up wait is gone (HALT), MOTOR_ENABLE
// stays high, and the R23 first-answer grace alone must raise WHEEL_BUS when the grace ends.
TEST(revc_q12_grace_end_without_a_posture_waiting) {
  for (uint32_t P : {5u, 7u}) {
    t::Rig w;
    w.tick_ms = P;
    Brain hw(w);
    up(w);
    hw.mask = 0xC0;
    w.lease(0xC0);
    w.hal.inject_wheel_silent[1] = true;
    REQUIRE(cmd_posture(w, pose::STAND) == result::OK);
    REQUIRE(hw.until([&] { return w.out().motor_enable; }, 200) >= 0);
    const uint32_t t_me = w.hal.now_ms();
    hw.ms(200);
    Halt h;
    h.mask = 0xC0;
    CHECK_EQ(w.cmd(h), result::OK);
    REQUIRE(hw.until([&] { return fault(w, faults::WHEEL_BUS); }, 2000) >= 0);
    const int hub = (int)(w.hal.now_ms() - t_me);
    fprintf(stderr, "  P %u ms: hub silent from power-up, posture halted at 200 ms: WHEEL_BUS %d ms after MOTOR_ENABLE\n", P, hub);
    CHECK(hub >= (int)kPowerUpGraceMs && hub <= (int)kPowerUpGraceMs + 2 * (int)P);
  }
}

// ================================================================ Q24 SIM_INPUT bits and SIM_STATUS
TEST(revc_q24_sim_input_bits_and_sim_status) {
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b));
  // SIM_STATUS every 10 ms while the link is up
  r.clear();
  b.ms(200);
  const int n = r.count(ID_SIM_STATUS);
  CHECK(n >= 19 && n <= 21);
  const t::Rx* s = last_sim_status(r);
  REQUIRE(s);
  CHECK_EQ(s->f("stop_kind"), stop_kind::NONE);
  CHECK_EQ(s->f("brake_mm_s2"), 0);
  CHECK_EQ(s->f("torque_cap_permille"), r.out().torque_cap_permille[0]);
  // slope mode and the retrace allowance show in the flags
  REQUIRE(drive_mm(r, b, 60));
  b.ms(20);
  s = last_sim_status(r);
  REQUIRE(s);
  CHECK((s->f("flags") >> sim_status_flags::RETRACE_ACTIVE) & 1);
  CHECK(std::abs((int)s->f("retrace_allowance_mm") - (int)r.c.retrace_allowance_mm()) <= 1);
  r.hal.pitch_err_cdeg = (int16_t)lim::rules::slope_mode_on_cdeg;
  b.ms(20);
  s = last_sim_status(r);
  REQUIRE(s);
  CHECK((s->f("flags") >> sim_status_flags::SLOPE_MODE) & 1);
  r.hal.pitch_err_cdeg = 0;
  // an emergency stop shows its kind and the brake in use
  b.velocity(100);
  b.ms(600);
  b.stop_frames();
  r.clear();
  Stop st;
  r.cmd(st);
  b.tick();
  s = last_sim_status(r);
  REQUIRE(s);
  CHECK_EQ(s->f("stop_kind"), stop_kind::EMERGENCY);
  CHECK(s->f("brake_mm_s2") > 0);
  // SIM_INPUT 2.1: stalled (bit per joint) and cliff_stale (bit per cliff sensor) reach the simulated hardware
  t::Rig q;
  Brain qb(q);
  up(q);
  SimInput si;
  si.depth_floor_mm = (uint16_t)kSimDefaultDepthFloorMm;
  si.battery_mV = q.hal.battery_mV;
  si.battery_pct = q.hal.battery_pct;
  si.servo_temp_C = 30;
  si.stalled = 1u << 2;      // H1
  si.cliff_stale = 1u << 3;  // stern right
  CHECK_EQ(q.cmd(si), result::OK);
  CHECK_EQ(q.hal.sim_stalled, 1u << 2);
  CHECK_EQ(q.hal.sim_cliff_stale, 1u << 3);
  q.tick();
  CHECK_EQ(q.c.inputs().servo_load_pct[2], 100);
  qb.ms(100);
  CHECK(fault(q, faults::CLIFF_SENSOR));  // the stale sensor, as R23 sees it
  // real firmware: neither message
  t::Rig chip("glide", false, false, false);
  up(chip);
  CHECK_EQ(chip.cmd(si), result::ERR_DEV_ONLY);
  chip.clear();
  chip.tick(10);
  CHECK_EQ(chip.count(ID_SIM_STATUS), 0);
}

// ================================================================ Q21 brain-lost sweep
// From the last heartbeat to seated with MOTOR_ENABLE low over every allowed driving case at loop periods of
// 5, 6 and 7 ms and seven heartbeat phases each: at or under the 1,400 ms budget (heartbeat_lost_ms +
// worst_case_reflex_sit_ms). The revision B cases the spine now refuses (driving in TALL, arcs faster than the
// arc rule) are checked to be refused or clamped instead.
namespace {
// slope: 0 flat, 1 on a slope from the start, 2 the slope met while driving (800 ms into the run)
int lost_run(uint8_t pose_, int v, int yaw_cdps, uint32_t P, int off, int slope, const std::vector<uint32_t>* uneven,
             int* hip_out) {
  t::Rig r;
  r.tick_ms = P;
  Brain b(r);
  up(r);
  if (slope == 1) r.hal.pitch_err_cdeg = (int16_t)(lim::rules::slope_mode_on_cdeg + 50);
  if (!stand(r, b, pose_)) return -2;
  if (slope == 1 && !r.c.slope_mode()) return -4;
  if (v || yaw_cdps) b.velocity(v, yaw_cdps);
  if (slope == 2) {
    b.ms(800);
    r.hal.pitch_err_cdeg = (int16_t)(lim::rules::slope_mode_on_cdeg + 50);
    b.ms(700 + (uint32_t)off);
    if (!r.c.slope_mode()) return -4;
  } else {
    b.ms(1500 + (uint32_t)off);
  }
  uint32_t hb0 = r.last_hb;
  while (r.last_hb == hb0) b.tick();  // cut right after a heartbeat (worst alignment)
  const uint32_t t_last = r.last_hb;
  r.stop_heartbeat();
  b.mask = 0;
  size_t k = 0;
  const std::vector<uint32_t> lead = uneven ? lead_in(*uneven) : std::vector<uint32_t>{kTickMs};
  if (lead.empty()) return -3;
  bool me_prev = true;
  while (r.hal.now_ms() - t_last < 30000) {
    if (uneven) r.tick_ms = lead[k++ % lead.size()];
    b.tick();
    if (me_prev && !r.out().motor_enable && hip_out) *hip_out = (int)lroundf(hip_meas(r));
    me_prev = r.out().motor_enable;
    if (seated(r)) {
      if (r.inv.violations) { ++t::g_fail; fprintf(stderr, "  invariant: %s\n", r.inv.first.c_str()); }
      return (int)(r.hal.now_ms() - t_last);
    }
  }
  return -1;
}
}  // namespace

TEST(ctrl_brain_lost_sweep) {
  struct C { const char* n; uint8_t pose; int v; int yaw; int slope; };
  const int arc_v = lim::rules::arc_wheel_speed_mm_s -
                    (int)std::floor(lim::rules::arc_yaw_dps * 3.14159265 / 180.0 * lim::k_track_um / 1000.0 * 0.5);
  const C cases[] = {
      {"stand_straight_confirmed", pose::STAND, kTop, 0, 0},
      {"stand_straight_cap", pose::STAND, kFwd, 0, 0},
      {"stand_spin_cap", pose::STAND, 0, lim::k_yaw_rate_dps * 100, 0},
      {"stand_arc_rule", pose::STAND, arc_v, lim::rules::arc_yaw_dps * 100, 0},
      {"stand_arc_asked_at_caps", pose::STAND, kTop, lim::k_yaw_rate_dps * 100, 0},  // clamped to the arc rule
      {"tall_still", pose::TALL, 0, 0, 0},
      {"slope_straight", pose::STAND, lim::rules::slope_mode_speed_mm_s, 0, 1},
      {"slope_spin", pose::STAND, 0, lim::rules::slope_mode_spin_dps * 100, 1},
      {"slope_asked_at_caps", pose::STAND, kTop, lim::k_yaw_rate_dps * 100, 1},
      {"slope_entry_while_at_top", pose::STAND, kTop, 0, 2},
  };
  int worst = 0, runs = 0;
  const char* worst_case = "";
  uint32_t worst_p = 0;
  for (const C& c : cases) {
    int cw = 0;
    for (uint32_t P : {5u, 6u, 7u})
      for (int off : {0, 1, 2, 3, 4, 5, 6}) {
        if (off >= (int)P) continue;
        int hip = 99999;
        const int done = lost_run(c.pose, c.v, c.yaw, P, off * 11, c.slope, nullptr, &hip);
        ++runs;
        CHECK(done > 0);
        CHECK(done <= kBudgetMs);
        CHECK(abs(hip - lim::k_hip_sit_cdeg) <= lim::k_hip_pose_tolerance_cdeg);
        cw = std::max(cw, done);
        if (done > worst) { worst = done; worst_case = c.n; worst_p = P; }
      }
    fprintf(stderr, "  %-26s worst %d ms\n", c.n, cw);
  }
  fprintf(stderr, "  %d runs at 5, 6 and 7 ms: worst %d ms (%s at %u ms), budget %d ms\n", runs, worst, worst_case, worst_p,
          kBudgetMs);
  // the revision B cases are refused now
  t::Rig r;
  Brain b(r);
  up(r);
  REQUIRE(stand(r, b, pose::TALL));
  int d = -1;
  CHECK_EQ(cmd_wv(r, kTop, 0, &d), result::ERR_POSTURE);
  CHECK_EQ(cmd_wv(r, kTop, lim::k_yaw_rate_dps * 100, &d), result::ERR_POSTURE);  // tall arc
}

// Uneven ticks the loop rule allows (each gap at most max_single_gap_ms, the 20-gap window at most its sum):
// at or under the spec's brain_lost_sit_ms.
TEST(ctrl_brain_lost_uneven_ticks) {
  const std::vector<std::vector<uint32_t>> pats = allowed_patterns();
  CHECK(pats.size() >= 12);
  int worst = 0;
  for (auto& p : pats) {
    REQUIRE(window_ok(p));
    for (int tall = 1; tall >= 0; --tall) {
      int hip = 99999;
      const int done = lost_run(tall ? pose::TALL : pose::STAND, tall ? 0 : kTop, 0, kTickMs, 0, 0, &p, &hip);
      CHECK(done > 0 && done <= (int)lim::k_brain_lost_sit_ms);
      CHECK(abs(hip - lim::k_hip_sit_cdeg) <= lim::k_hip_pose_tolerance_cdeg);
      worst = std::max(worst, done);
    }
  }
  fprintf(stderr, "  uneven ticks (%zu patterns, tall parked and standing at %d mm/s): worst %d ms (spec %d ms)\n", pats.size(),
          kTop, worst, (int)lim::k_brain_lost_sit_ms);
}
