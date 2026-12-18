#include "harness.h"

#include <chrono>

using namespace risha;
using namespace risha::msg;

namespace t {

int g_fail = 0;

int run_main(int argc, char** argv) {
  int ran = 0, failed = 0;
  for (const Test& tc : registry()) {
    if (argc > 1 && strcmp(argv[1], tc.name) != 0) continue;
    int before = g_fail;
    fprintf(stderr, "[ RUN  ] %s\n", tc.name);
    tc.fn();
    bool ok = g_fail == before;
    fprintf(stderr, "[ %s ] %s\n", ok ? " OK " : "FAIL", tc.name);
    ++ran;
    if (!ok) ++failed;
  }
  if (argc > 1 && ran == 0) { fprintf(stderr, "no test named %s\n", argv[1]); return 2; }
  fprintf(stderr, "%d test(s), %d failed\n", ran, failed);
  return failed ? 1 : 0;
}

int64_t Rx::f(const char* name) const {
  const MsgInfo* info = find(id);
  unsigned k = 0;
  for (unsigned i = 0; i < info->nfields; ++i) {
    if (!strcmp(info->fields[i].name, name)) return k < v.size() ? v[k] : -999999;
    k += info->fields[i].type == kTypeText ? 0 : info->fields[i].count;
  }
  fprintf(stderr, "no field %s\n", name);
  abort();
}

Rig::Rig(const char* body, bool jumper, bool dev_build, bool host,
         const std::function<void(risha::BuildConfig&)>& cfg_edit) : hal(body, jumper) {
  BuildConfig cfg;
  cfg.dev_build = dev_build;
  cfg.host_build = host;
  cfg.reset_reason = host ? reset_reason::HOST_BUILD : reset_reason::POWER_ON;
  if (cfg_edit) cfg_edit(cfg);
  c.begin(&hal, cfg, &hal);
}

void Rig::send(uint8_t id, uint8_t seq, const uint8_t* payload, size_t n) {
  uint8_t f[kMaxWireFrame];
  size_t len = encode_frame(id, seq, payload, n, f);
  c.rx(f, len);
}

void Rig::tick(int n) {
  for (int k = 0; k < n; ++k) {
    hal.advance(tick_ms);
    if (auto_hb && hb_running && hal.now_ms() - last_hb >= 50) {
      send(ID_HEARTBEAT, stream_seq++, nullptr, 0);
      last_hb = hal.now_ms();
    }
    auto t0 = std::chrono::steady_clock::now();
    c.tick();
    long long ns = std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - t0).count();
    tick_ns_total += ns;
    ++tick_count;
    if (ns > tick_ns_worst) tick_ns_worst = ns;
    if (tick_hist) tick_hist->push_back((uint32_t)ns);
    uint8_t buf[kMaxWireFrame];
    size_t len;
    while (drain && (len = c.tx_pop(buf, sizeof(buf))) > 0) {
      for (size_t i = 0; i < len; ++i) {
        if (!rd_.push(buf[i])) continue;
        const Frame& fr = rd_.frame();
        if (fr.error != FrameError::None) { inv.fail("spine sent a bad frame"); continue; }
        Rx r;
        r.id = fr.id;
        r.seq = fr.seq;
        int64_t vals[128];
        int nv = decode_values(*fr.info, fr.payload, fr.payload_len, vals, 128);
        r.v.assign(vals, vals + (nv > 0 ? nv : 0));
        rx.push_back(r);
      }
    }
    if (check_inv) check_outputs();
  }
}

void Rig::check_outputs() {
  const Outputs& o = c.outputs();
  char b[200];
  // Per-tick limits scale with the time since the last check (5 ms unless the test runs late ticks).
  const uint32_t dt_ms = have_prev_ ? c.now() - prev_t_ : kTickMs;
  if (c.state() > 7) inv.fail("state out of table");
  bool glide = c.body_type() == body_type::GLIDE;
  if (o.motor_enable && !glide) inv.fail("MOTOR_ENABLE high without a GLIDE body");
  if ((c.faults() & (1u << faults::STOP_BUTTON)) && (o.motor_enable || o.neck_rail || o.small_servo_rail))
    inv.fail("power on while ESTOP latched");
  for (unsigned j = 0; j < kJoints; ++j) {
    const lim::Joint& L = lim::kJoints[j];
    if (o.target_cdeg[j] < L.min_cdeg || o.target_cdeg[j] > L.max_cdeg) {
      snprintf(b, sizeof b, "joint %u target %d outside soft range", j, o.target_cdeg[j]);
      inv.fail(b);
    }
    if (have_prev_ && o.torque_on[j] && prev_.torque_on[j]) {
      int d = o.target_cdeg[j] - prev_.target_cdeg[j];
      if (d < 0) d = -d;
      double pct = (c.thermal_step() >= thermal_step::SLOW && prev_thermal_ >= thermal_step::SLOW) ? lim::k_thermal_slow_pct / 100.0 : 1.0;
      double dps = L.speed_cap_dps * pct;
      // The reflex sit runs the hips at hip_reflex_sit_dps at every thermal step (PROTOCOL.md 13.1:
      // "not reduced by the thermal step"); it is under the table cap, never over it.
      if (j >= 6 && (c.reflex_sit_running() || prev_reflex_sit_) && dps < lim::k_hip_reflex_sit_dps)
        dps = lim::k_hip_reflex_sit_dps;
      if (dps > L.speed_cap_dps) dps = L.speed_cap_dps;
      int cap = (int)ceil(dps * 100.0 * dt_ms / 1000.0) + 1;
      if (d > cap) { snprintf(b, sizeof b, "joint %u moved %d cdeg in one tick (cap %d)", j, d, cap); inv.fail(b); }
    }
    uint16_t tc = o.torque_cap_permille[j];
    if (tc > L.torque_cap_permille) { snprintf(b, sizeof b, "joint %u torque cap %u over table", j, tc); inv.fail(b); }
    if (o.current_cap_mA[j] > L.current_cap_mA) inv.fail("current cap over table");
  }
  double track = lim::k_track_um / 1000.0;
  double v = 0.5 * (o.wheel_mm_s[0] + o.wheel_mm_s[1]);
  double yaw = (o.wheel_mm_s[1] - o.wheel_mm_s[0]) / track * 57.29578;
  if (v > lim::k_wheel_speed_fwd_confirmed_mm_s + 1 || v < -lim::k_wheel_speed_rev_mm_s - 1) {
    snprintf(b, sizeof b, "body speed %.1f outside caps", v);
    inv.fail(b);
  }
  if (fabs(yaw) > lim::k_yaw_rate_dps + 1.5) { snprintf(b, sizeof b, "yaw %.1f over cap", yaw); inv.fail(b); }
  if ((o.wheel_mm_s[0] || o.wheel_mm_s[1]) && !(o.wheel_torque_on && o.motor_enable)) inv.fail("wheel speed without torque");
  if (have_prev_) {
    for (int i = 0; i < 2; ++i) {
      int d = abs(o.wheel_mm_s[i] - prev_.wheel_mm_s[i]);
      if (o.wheel_torque_on && prev_.wheel_torque_on && d > lim::k_wheel_brake_mm_s2 * (int)dt_ms / 1000 + 1) {
        snprintf(b, sizeof b, "wheel %d changed %d mm/s in one tick", i, d);
        inv.fail(b);
      }
    }
  }
  prev_ = o;
  prev_t_ = c.now();
  prev_thermal_ = c.thermal_step();
  prev_reflex_sit_ = c.reflex_sit_running();
  have_prev_ = true;
}

void Rig::boot() {
  for (int i = 0; i < 1000 && c.state() == state::BOOT; ++i) tick();
}

int Rig::hello(uint8_t major) {
  Hello h;
  h.proto_major = major;
  h.proto_minor = kProtoMinor;  // protocol 2.1: proto_minor_min is 1
  hb_running = true;
  last_hb = hal.now_ms();
  int r = cmd(h);
  if (r != result::OK) hb_running = false;
  return r;
}

int Rig::lease(uint8_t mask, uint16_t ms_) {
  Lease l;
  l.mask = mask;
  l.lease_ms = ms_;
  return cmd(l);
}

std::vector<Rx> Rig::events(int ev) const {
  std::vector<Rx> out;
  for (const Rx& r : rx)
    if (r.id == ID_EVENT && (ev < 0 || r.v[1] == ev)) out.push_back(r);
  return out;
}

int Rig::count(uint8_t id) const {
  int n = 0;
  for (const Rx& r : rx) n += r.id == id;
  return n;
}

const Rx* Rig::last(uint8_t id) const {
  for (size_t i = rx.size(); i-- > 0;)
    if (rx[i].id == id) return &rx[i];
  return nullptr;
}

int Rig::motion_end_count(uint8_t bits) const {
  int n = 0;
  for (const Rx& r : rx)
    if (r.id == ID_EVENT && r.v[1] == event::MOTION_END && (r.v[3] & bits)) ++n;
  return n;
}

void Rig::sim(uint16_t bits, const uint8_t cliff[4]) {
  hal.sim_bits = bits;
  if (cliff)
    for (int i = 0; i < 4; ++i) hal.cliff_mm[i] = cliff[i];
}

void Rig::stand(uint8_t pose_) {
  lease(0xC0);
  Posture p;
  p.pose = pose_;
  p.ttl_ms = 250;
  cmd(p);
  for (int i = 0; i < 400; ++i) {
    if (i % 20 == 0) {
      Renew r;
      r.mask = 0xC0;
      r.ttl_ms = 250;
      post(r);
      if (i % 200 == 0) lease(0xC0);
    }
    tick();
    if (c.posture() == pose_) break;
  }
  stand_done_ms = hal.now_ms();
  // Revision C (spec slope_mode.entry_rule): the wheels start only wheel_start_settle_ms after the hip move;
  // a stood-up rig waits that out so that a test's drive starts when it is sent.
  for (int i = 0; i < 100 && c.settling() && c.posture() == pose_; ++i) tick();
}

}  // namespace t
