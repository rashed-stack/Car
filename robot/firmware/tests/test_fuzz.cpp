// Deterministic fuzzing (fixed seeds, std::mt19937, so every run is the same):
//  - the frame decoder with 1,000,000 random and mutated frames;
//  - the command handler with 1,000,000 well-framed frames carrying random ids, lengths and field
//    values, fed to the real controller with the simulated plant ticking, checking on every tick that
//    no output leaves its limits (harness invariants) and the state stays in the table.
#include <random>

#include "harness.h"

using namespace risha;
using namespace risha::msg;

namespace {

constexpr long kFrames = 1000000;

size_t put_field(uint8_t* p, unsigned type, int64_t v) {
  unsigned w = type <= kTypeI8 ? 1 : type <= kTypeI16 ? 2 : type <= kTypeI32 ? 4 : 1;
  for (unsigned i = 0; i < w; ++i) p[i] = (uint8_t)((uint64_t)v >> (8 * i));
  return w;
}

// Random payload for a catalogue message: usually in-range field values, sometimes anything,
// sometimes a wrong length.
size_t random_payload(std::mt19937& g, const MsgInfo& m, uint8_t* p) {
  size_t n = 0;
  for (unsigned i = 0; i < m.nfields; ++i) {
    const FieldDesc& f = m.fields[i];
    unsigned cnt = f.type == kTypeText ? (unsigned)(g() % 8) : f.count;
    for (unsigned k = 0; k < cnt && n + 4 <= kMaxPayload; ++k) {
      int64_t v;
      uint32_t r = g() % 10;
      if (r < 7 && f.max >= f.min) v = f.min + (int64_t)(g() % (uint64_t)(f.max - f.min + 1));
      else if (r < 8) v = f.min;
      else if (r < 9) v = f.max;
      else v = (int64_t)(int32_t)g();
      n += put_field(p + n, f.type, v);
    }
  }
  if (g() % 20 == 0) n = g() % (kMaxPayload + 1);  // wrong length (bytes beyond n are whatever was there)
  if (n > m.payload_max && g() % 2) n = m.payload_max;
  return n;
}

// PROTOCOL.md section 12 table, from the controller's reported inputs (as test_state_machine).
uint8_t table_state(const Controller& c) {
  if (c.state() == state::BOOT) return state::BOOT;
  if (c.faults() & 1u) return state::ESTOP;
  if (c.faults()) return state::FAULT;
  if ((c.inhibit() >> inhibit::HELD) & 1) return state::HELD;
  if (!c.link_up()) return state::SAFE_SIT;
  if (((c.inhibit() >> inhibit::ON_PAD) & 1) && (c.posture() == posture::SIT || c.posture() == posture::TUCK))
    return state::DOCKED;
  return c.active_mask() ? state::MOVING : state::READY;
}

}  // namespace

TEST(fuzz_decoder_1M_frames) {
  std::mt19937 g(0x5EED0001u);
  FrameReader rd(true, Dir::BrainToSpine);
  // a pool of valid brain-to-spine frames to mutate
  std::vector<std::vector<uint8_t>> pool;
  for (unsigned i = 0; i < kNumMessages; ++i) {
    const MsgInfo& m = kCatalogue[i];
    if (m.dir != Dir::BrainToSpine) continue;
    for (int k = 0; k < 8; ++k) {
      uint8_t p[kMaxPayload] = {}, f[kMaxWireFrame];
      size_t n = random_payload(g, m, p);
      if (n < m.payload_min || n > m.payload_max) n = m.payload_min;
      size_t len = encode_frame(m.id, (uint8_t)g(), p, n, f);
      pool.emplace_back(f, f + len);
    }
  }
  long good = 0, bad = 0, inconsistent = 0;
  long by_err[9] = {};
  for (long i = 0; i < kFrames; ++i) {
    uint8_t buf[300];
    size_t n;
    uint32_t kind = g() % 4;
    if (kind == 0) {  // random bytes ending in a delimiter
      n = 1 + g() % 200;
      for (size_t k = 0; k < n; ++k) buf[k] = (uint8_t)g();
      buf[n - 1] = 0;
    } else {  // a valid frame, mutated
      const auto& src = pool[g() % pool.size()];
      n = src.size();
      memcpy(buf, src.data(), n);
      uint32_t flips = kind == 1 ? 0 : 1 + g() % 3;
      for (uint32_t k = 0; k < flips; ++k) buf[g() % (n - 1)] ^= (uint8_t)(1u << (g() % 8));
      if (kind == 3 && g() % 2) n = 1 + g() % n, buf[n - 1] = 0;  // truncated
    }
    // feed in random chunks
    for (size_t k = 0; k < n; ++k) {
      if (!rd.push(buf[k])) continue;
      const Frame& fr = rd.frame();
      if (fr.error == FrameError::None) {
        ++good;
        if (!fr.info || fr.payload_len < fr.info->payload_min || fr.payload_len > fr.info->payload_max ||
            fr.info->dir != Dir::BrainToSpine)
          ++inconsistent;
      } else {
        ++bad;
        if ((unsigned)fr.error < 9) ++by_err[(unsigned)fr.error];
      }
      if (fr.payload_len > kMaxPayload) ++inconsistent;
    }
    if (rd.pending() > kMaxStuffedFrame) ++inconsistent;
  }
  CHECK_EQ(inconsistent, 0);
  CHECK(good > 200000);
  CHECK(bad > 200000);
  fprintf(stderr, "  %ld frames: %ld accepted, %ld rejected (oversize %ld truncated %ld stuffing %ld short %ld crc %ld "
          "unknown %ld direction %ld length %ld)\n", kFrames, good, bad, by_err[0], by_err[1], by_err[2], by_err[3],
          by_err[4], by_err[5], by_err[6], by_err[7]);
}

// Review P-19: random frames almost never pass CRC-16, so the checks after it (unknown id, direction,
// length) were reached 0 to 1 times in 1,000,000 frames above. Here every frame carries a valid CRC
// over a random id (any byte, catalogue ids of both directions favoured) and a random payload length
// (lengths at and next to each message's limits favoured), and every verdict is compared with an
// independent statement of PROTOCOL.md 3.5 checks 6 to 8.
TEST(fuzz_decoder_valid_crc_1M_frames) {
  std::mt19937 g(0x5EED0003u);
  FrameReader rd(true, Dir::BrainToSpine);
  long n_ok = 0, n_unknown = 0, n_dir = 0, n_len = 0, wrong = 0;
  for (long i = 0; i < kFrames; ++i) {
    uint8_t id;
    if (g() % 3) id = kCatalogue[g() % kNumMessages].id;
    else id = (uint8_t)g();
    const MsgInfo* m = find(id);
    size_t n;
    uint32_t k = g() % 4;
    if (m && k == 0) n = m->payload_min;
    else if (m && k == 1) n = m->payload_max;
    else if (m && k == 2) n = (g() % 2) ? (m->payload_min ? m->payload_min - 1 : 0) : m->payload_max + 1;
    else n = g() % (kMaxPayload + 1);
    if (n > kMaxPayload) n = kMaxPayload;
    uint8_t p[kMaxPayload], f[kMaxWireFrame];
    for (size_t b = 0; b < n; ++b) p[b] = (uint8_t)g();
    size_t len = encode_frame(id, (uint8_t)g(), p, n, f);
    FrameError expect = FrameError::None;
    if (!m) expect = FrameError::UnknownId;
    else if (m->dir != Dir::BrainToSpine) expect = FrameError::WrongDirection;
    else if (n < m->payload_min || n > m->payload_max) expect = FrameError::BadLength;
    bool seen = false;
    for (size_t b = 0; b < len; ++b) {
      if (!rd.push(f[b])) continue;
      seen = true;
      const Frame& fr = rd.frame();
      if (fr.error != expect || fr.id != id || fr.payload_len != n) ++wrong;
      switch (fr.error) {
        case FrameError::None: ++n_ok; break;
        case FrameError::UnknownId: ++n_unknown; break;
        case FrameError::WrongDirection: ++n_dir; break;
        case FrameError::BadLength: ++n_len; break;
        default: break;
      }
    }
    if (!seen) ++wrong;
  }
  fprintf(stderr, "  %ld frames with a valid CRC: accepted %ld, unknown id %ld, wrong direction %ld, bad length %ld; "
          "verdicts differing from PROTOCOL.md 3.5: %ld\n", kFrames, n_ok, n_unknown, n_dir, n_len, wrong);
  CHECK_EQ(wrong, 0);
  CHECK(n_ok > 10000);
  CHECK(n_unknown > 10000);
  CHECK(n_dir > 10000);
  CHECK(n_len > 10000);
}

TEST(fuzz_command_handler_1M_frames) {
  std::mt19937 g(0x5EED0002u);
  std::vector<const MsgInfo*> b2s;
  for (unsigned i = 0; i < kNumMessages; ++i)
    if (kCatalogue[i].dir == Dir::BrainToSpine) b2s.push_back(&kCatalogue[i]);
  long frames = 0, ticks = 0, bad_state = 0;
  long violations = 0;
  std::string first;
  int rigs = 0;
  uint32_t state_seen = 0;
  while (frames < kFrames) {
    // a fresh rig every 100k frames, alternating bodies and build flavours
    const char* bodies[] = {"glide", "glide", "unknown", "wade", "none"};
    t::Rig r(bodies[rigs % 5], rigs % 3 == 0, rigs % 2 == 0, true);
    ++rigs;
    r.boot();
    r.hello();
    long end = frames + 100000;
    while (frames < end) {
      int burst = 1 + (int)(g() % 4);
      for (int b = 0; b < burst; ++b, ++frames) {
        const MsgInfo* m;
        uint32_t pick = g() % 100;
        if (pick < 3) m = find(ID_HELLO);
        else if (pick < 10) m = find(ID_LEASE);
        else if (pick < 18) m = find(ID_RENEW);
        else if (pick < 19 && g() % 4 == 0) m = find(ID_SIM_INPUT);
        else m = b2s[g() % b2s.size()];
        if (m->id == ID_SIM_INPUT && g() % 8) m = find(ID_HEARTBEAT);
        uint8_t p[kMaxPayload];
        memset(p, (int)(g() & 0xFF), sizeof p);
        size_t n = random_payload(g, *m, p);
        if (m->id == ID_HELLO && n >= 1 && g() % 4) p[0] = kProtoMajor;  // mostly the right major version (revision A hard-coded 1)
        uint8_t id = m->id;
        if (g() % 200 == 0) id = (uint8_t)g();  // unknown or wrong-direction id
        r.send(id, (uint8_t)g(), p, n);
      }
      r.tick(1 + (int)(g() % 3));
      ticks += 1;
      if (r.c.state() > 7 || r.c.state() != table_state(r.c)) ++bad_state;
      state_seen |= 1u << (r.c.state() & 7);
      r.clear();
    }
    if (r.inv.violations && first.empty()) first = r.inv.first;
    violations += r.inv.violations;
  }
  CHECK_EQ(bad_state, 0);
  CHECK_EQ(violations, 0);
  if (violations) fprintf(stderr, "  first violation: %s\n", first.c_str());
  fprintf(stderr, "  %ld frames in %ld bursts over %d rigs; states seen mask 0x%02x; output violations %ld\n", frames,
          ticks, rigs, state_seen, violations);
}
