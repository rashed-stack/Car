// Test harness: a tiny test registry, and Rig, which runs the real core against SimHal in simulated
// time, plays the brain's side of the link and checks the motor-output invariants on every tick.
#pragma once
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <functional>
#include <string>
#include <vector>

#include "risha/codec.h"
#include "risha/controller.h"
#include "sim_hal.h"

namespace t {

struct Test { const char* name; void (*fn)(); };
inline std::vector<Test>& registry() { static std::vector<Test> r; return r; }
struct Reg { Reg(const char* n, void (*f)()) { registry().push_back({n, f}); } };
extern int g_fail;
#define TEST(name) static void name(); static t::Reg reg_##name(#name, name); static void name()
#define CHECK(c) do { if (!(c)) { ++t::g_fail; fprintf(stderr, "  FAIL %s:%d: %s\n", __FILE__, __LINE__, #c); } } while (0)
#define CHECK_EQ(a, b) do { long long _a = (long long)(a), _b = (long long)(b); if (_a != _b) { ++t::g_fail; \
  fprintf(stderr, "  FAIL %s:%d: %s == %s (%lld vs %lld)\n", __FILE__, __LINE__, #a, #b, _a, _b); } } while (0)
#define REQUIRE(c) do { if (!(c)) { ++t::g_fail; fprintf(stderr, "  FAIL %s:%d: %s (stopping test)\n", __FILE__, __LINE__, #c); return; } } while (0)

// main(): run one test by name (ctest) or all of them.
int run_main(int argc, char** argv);

struct Rx {  // one frame received from the spine
  uint8_t id, seq;
  std::vector<int64_t> v;  // field values in catalogue order (arrays flattened)
  int64_t f(const char* name) const;  // first value of a named field
};

struct Invariants {
  long violations = 0;
  std::string first;
  void fail(const std::string& s) { if (!violations) first = s; ++violations; }
};

class Rig {
 public:
  explicit Rig(const char* body = "glide", bool jumper = false, bool dev_build = true, bool host = true,
               const std::function<void(risha::BuildConfig&)>& cfg_edit = nullptr);
  uint32_t tick_ms = risha::kTickMs;  // simulated time per tick (P-01: the loop can run late)
  risha::SimHal hal;
  risha::Controller c;
  std::vector<Rx> rx;          // everything received since the last clear()
  Invariants inv;
  bool auto_hb = true;         // send HEARTBEAT every 50 ms while the link is meant to be up
  bool hb_running = false;
  uint32_t last_hb = 0;
  uint32_t stand_done_ms = 0;  // when stand() saw the posture reached (before the wheel start settle)
  uint8_t cmd_seq = 0, stream_seq = 0;
  bool check_inv = true;
  bool drain = true;           // pop the spine's transmit queue every tick (false: the test drains it)
  bool transport_closed_hint = false;  // used by random walks
  // execution time of Controller::tick() (wall clock on the host; a rough indication only)
  long long tick_ns_total = 0, tick_ns_worst = 0, tick_count = 0;
  std::vector<uint32_t>* tick_hist = nullptr;

  void tick(int n = 1);
  void ms(uint32_t m) { tick((int)((m + tick_ms - 1) / tick_ms)); }
  void boot();
  void send_raw(const uint8_t* f, size_t n) { c.rx(f, n); }
  void send(uint8_t id, uint8_t seq, const uint8_t* payload, size_t n);
  template <class M> uint8_t post(const M& m) {  // send a command, return its seq (no tick)
    uint8_t p[risha::msg::kMaxPayload];
    size_t n = risha::msg::pack(m, p);
    uint8_t s = M::kId == risha::msg::ID_RENEW || M::kId == risha::msg::ID_WHEEL_VELOCITY ? stream_seq++ : ++cmd_seq;
    send(M::kId, s, p, n);
    return s;
  }
  // Sends a command, ticks once, returns the response (ACK result, or 0 for other responses).
  template <class M> int cmd(const M& m, int* detail = nullptr) {
    uint8_t s = post(m);
    size_t before = rx.size();
    tick();
    for (size_t i = before; i < rx.size(); ++i) {
      const Rx& r = rx[i];
      if (r.seq != s) continue;
      if (r.id == risha::msg::ID_ACK && r.v[0] == M::kId) {
        if (detail) *detail = (int)r.v[2];
        return (int)r.v[1];
      }
      if (r.id >= 0x81 && r.id <= 0x85) { if (detail) *detail = 0; return r.id == risha::msg::ID_HELLO_ACK ? (int)r.v[0] : 0; }
    }
    if (detail) *detail = -1;
    return -1;
  }
  int hello(uint8_t major = risha::msg::kProtoMajor);
  int lease(uint8_t mask, uint16_t ms = 2000);
  void stop_heartbeat() { hb_running = false; }
  void clear() { rx.clear(); }
  std::vector<Rx> events(int ev = -1) const;  // EVENT frames (optionally of one kind)
  int count(uint8_t id) const;
  const Rx* last(uint8_t id) const;
  int motion_end_count(uint8_t mask_bits) const;  // MOTION_END frames covering these bits
  const risha::Outputs& out() const { return c.outputs(); }
  void sim(uint16_t bits, const uint8_t cliff[4] = nullptr);  // SIM_INPUT-equivalent through the sim directly
  void stand(uint8_t pose = risha::msg::pose::STAND);  // lease + POSTURE + renew until done

 private:
  risha::FrameReader rd_{true, risha::msg::Dir::SpineToBrain};
  risha::Outputs prev_{};
  bool have_prev_ = false;
  uint32_t prev_t_ = 0;
  uint8_t prev_thermal_ = 0;
  bool prev_reflex_sit_ = false;
  void check_outputs();
};

}  // namespace t
