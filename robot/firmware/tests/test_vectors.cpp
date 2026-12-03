// Golden vectors from protocol/vectors.json, both ways (conformance K1 to K8, S5).
#include "harness.h"
#include "risha_gen/limits.h"

namespace {
#include "risha_gen/vectors.inc"
}

using namespace risha;
using namespace risha::msg;

namespace {

// Packs flattened values with the generated descriptors (independent of the typed structs).
size_t encode_values(const MsgInfo& info, const int64_t* vals, unsigned nvals, uint8_t* out) {
  static const unsigned kSize[] = {1, 1, 2, 2, 4, 4, 1};
  size_t o = 0;
  unsigned k = 0;
  for (unsigned fi = 0; fi < info.nfields; ++fi) {
    const FieldDesc& fd = info.fields[fi];
    unsigned count = fd.type == kTypeText ? nvals - k : fd.count;
    for (unsigned c = 0; c < count; ++c) {
      uint32_t u = (uint32_t)vals[k++];
      for (unsigned i = 0; i < kSize[fd.type]; ++i) out[o++] = (uint8_t)(u >> (8 * i));
    }
  }
  return o;
}

// Typed round trip through the generated struct: unpack then pack must give the same bytes.
bool typed_roundtrip(uint8_t id, const uint8_t* p, size_t n) {
  uint8_t out[kMaxPayload];
  size_t m = 0;
  switch (id) {
#define X(S) case S::kId: { S s; unpack(p, n, s); m = pack(s, out); break; }
    RISHA_FOR_EACH_MESSAGE(X)
#undef X
    default: return false;
  }
  return m == n && memcmp(out, p, n) == 0;
}

// What ref_codec.decode() does with a buffer holding one frame.
FrameError decode_one(const uint8_t* hex, unsigned n, int dir, Frame& f) {
  bool delim = n > 0 && hex[n - 1] == 0;
  unsigned body = delim ? n - 1 : n;
  if (body > kMaxStuffedFrame) return FrameError::Oversize;
  if (!delim) return FrameError::Truncated;
  decode_stuffed(hex, body, dir >= 0, dir == 1 ? Dir::SpineToBrain : Dir::BrainToSpine, f);
  return f.error;
}

}  // namespace

TEST(crc_check_values) {
  const uint8_t s[] = "123456789";
  CHECK_EQ(crc16(s, 9), 0x29B1);
  CHECK_EQ(crc32(s, 9), 0xCBF43926u);
}

TEST(k2_frame_vectors_encode_and_decode) {
  int n = 0;
  for (const Vec& v : kVectors) {
    if (v.kind != 0) continue;
    ++n;
    const MsgInfo* info = find(v.id);
    REQUIRE(info);
    uint8_t payload[kMaxPayload];
    size_t pl = encode_values(*info, v.vals, v.nvals, payload);
    uint8_t wire[kMaxWireFrame];
    size_t wl = encode_frame(v.id, v.seq, payload, pl, wire);
    bool enc_ok = wl == v.n && memcmp(wire, v.hex, wl) == 0;
    if (!enc_ok) fprintf(stderr, "  encode mismatch: %s\n", v.name);
    CHECK(enc_ok);
    Frame f;
    FrameError e = decode_one(v.hex, v.n, -1, f);
    CHECK(e == FrameError::None);
    CHECK_EQ(f.id, v.id);
    CHECK_EQ(f.seq, v.seq);
    int64_t vals[128];
    int nv = decode_values(*info, f.payload, f.payload_len, vals, 128);
    bool dec_ok = nv == (int)v.nvals && memcmp(vals, v.vals, sizeof(int64_t) * v.nvals) == 0;
    if (!dec_ok) fprintf(stderr, "  decode mismatch: %s\n", v.name);
    CHECK(dec_ok);
    CHECK(typed_roundtrip(v.id, f.payload, f.payload_len));
  }
  fprintf(stderr, "  %d frame vectors\n", n);
  CHECK_EQ(n, 116);
}

TEST(k3_error_vectors_rejected_with_named_error) {
  int n = 0;
  for (const Vec& v : kVectors) {
    if (v.kind != 2) continue;
    ++n;
    Frame f;
    FrameError e = decode_one(v.hex, v.n, v.dir, f);
    if ((int)e != v.error) fprintf(stderr, "  %s: got %d want %d\n", v.name, (int)e, v.error);
    CHECK_EQ((int)e, v.error);
  }
  CHECK_EQ(n, 21);
}

TEST(k3_spine_answers_error_frames_as_section_3_5) {
  // Rows 6 to 8 are answered with an ACK; rows 1, 3, 4, 5 are dropped and counted.
  for (const Vec& v : kVectors) {
    if (v.kind != 2 || (v.error == 1)) continue;  // TRUNCATED cannot happen in a stream
    if (v.dir == 1) continue;                    // vectors aimed at the brain
    if (v.n == 1) continue;                      // a lone delimiter is an empty frame in a stream: ignored
    t::Rig r;
    r.boot();
    r.hello();
    r.clear();
    uint16_t before = r.c.rx_errors();
    r.send_raw(v.hex, v.n);
    if (v.hex[v.n - 1] != 0) { uint8_t z = 0; r.send_raw(&z, 1); }
    r.tick();
    Frame f;
    decode_one(v.hex, v.n, -1, f);
    const t::Rx* ack = r.last(ID_ACK);
    switch (v.error) {
      case 5: case 6:  // UNKNOWN_ID, WRONG_DIRECTION
        REQUIRE(ack);
        CHECK_EQ(ack->f("result"), result::ERR_UNKNOWN_ID);
        CHECK_EQ(ack->f("cmd_id"), f.id);
        CHECK_EQ(ack->seq, f.seq);
        CHECK_EQ(r.c.rx_errors(), before);
        break;
      case 7: {  // BAD_LENGTH: only brain-to-spine ids reach here as BAD_LENGTH
        const MsgInfo* info = find(f.id);
        REQUIRE(ack);
        if (info->dir == Dir::BrainToSpine) {
          CHECK_EQ(ack->f("result"), result::ERR_BAD_LENGTH);
          CHECK_EQ(ack->f("detail"), f.payload_len);
        } else {
          CHECK_EQ(ack->f("result"), result::ERR_UNKNOWN_ID);  // wrong direction is checked first
        }
        break;
      }
      default:
        CHECK(ack == nullptr);
        CHECK_EQ(r.c.rx_errors(), before + 1);
    }
  }
}

TEST(k4_stream_vectors_any_chunking) {
  int n = 0;
  for (const StreamVec& s : kStreams) {
    ++n;
    unsigned total = 0;
    for (unsigned i = 0; i < s.nchunks; ++i) total += s.lens[i];
    // as given, then byte by byte, then in chunks of 7
    for (int mode = 0; mode < 3; ++mode) {
      FrameReader rd(s.dir >= 0, s.dir == 1 ? Dir::SpineToBrain : Dir::BrainToSpine);
      std::vector<std::pair<int, int>> got;  // (id or -1, seq or error)
      auto feed = [&](const uint8_t* p, unsigned len) {
        for (unsigned i = 0; i < len; ++i)
          if (rd.push(p[i])) {
            const Frame& f = rd.frame();
            if (f.error == FrameError::None) got.push_back({f.id, f.seq});
            else got.push_back({-1, (int)f.error});
          }
      };
      if (mode == 0) {
        unsigned o = 0;
        for (unsigned i = 0; i < s.nchunks; ++i) { feed(s.bytes + o, s.lens[i]); o += s.lens[i]; }
      } else {
        unsigned step = mode == 1 ? 1 : 7;
        for (unsigned o = 0; o < total; o += step) feed(s.bytes + o, o + step <= total ? step : total - o);
      }
      bool ok = got.size() == s.nexpect && rd.pending() == s.pending;
      for (unsigned i = 0; ok && i < s.nexpect; ++i) {
        if (s.expect[i].error >= 0) ok = got[i].first == -1 && got[i].second == s.expect[i].error;
        else ok = got[i].first == s.expect[i].id && got[i].second == s.expect[i].seq;
      }
      if (!ok) fprintf(stderr, "  stream %s mode %d mismatch\n", s.name, mode);
      CHECK(ok);
    }
  }
  CHECK_EQ(n, 12);
}

TEST(k5_range_vectors_refused_with_detail) {
  int n = 0;
  t::Rig r;
  r.boot();
  REQUIRE(r.hello() == result::OK);
  for (const Vec& v : kVectors) {
    if (v.kind != 1) continue;
    ++n;
    Frame f;
    CHECK(decode_one(v.hex, v.n, 0, f) == FrameError::None);
    const MsgInfo* info = find(v.id);
    int64_t vals[128];
    int nv = decode_values(*info, f.payload, f.payload_len, vals, 128);
    CHECK(nv == (int)v.nvals && memcmp(vals, v.vals, sizeof(int64_t) * v.nvals) == 0);
    r.clear();
    r.send_raw(v.hex, v.n);
    r.tick();
    const t::Rx* ack = r.last(ID_ACK);
    REQUIRE(ack);
    if (ack->f("result") != v.expect_result || ack->f("detail") != v.expect_detail)
      fprintf(stderr, "  %s: result %lld detail %lld\n", v.name, (long long)ack->f("result"), (long long)ack->f("detail"));
    CHECK_EQ(ack->f("result"), v.expect_result);
    CHECK_EQ(ack->f("detail"), v.expect_detail);
    CHECK_EQ(ack->seq, v.seq);
  }
  CHECK_EQ(n, 14);
}

TEST(k6_receive_buffer_bounded_one_oversize) {
  FrameReader rd(true, Dir::BrainToSpine);
  int oversize = 0, other = 0;
  for (int i = 0; i < 200000; ++i)
    if (rd.push(0x11)) {
      if (rd.frame().error == FrameError::Oversize) ++oversize; else ++other;
    }
  CHECK_EQ(oversize, 1);
  CHECK_EQ(other, 0);
  CHECK(rd.pending() <= kMaxStuffedFrame);
  CHECK(sizeof(FrameReader) < 400);  // fixed size; no allocation exists in the codec
  // K7: the next good frame after the run decodes
  const uint8_t hb[] = {0x00, 0x05, 0x02, 0x02, 0x2F, 0x5B, 0x00};
  bool good = false;
  for (uint8_t b : hb)
    if (rd.push(b)) good = rd.frame().error == FrameError::None && rd.frame().id == ID_HEARTBEAT;
  CHECK(good);
}

TEST(k8_limits_crc32) {
  t::Rig g("glide");
  CHECK_EQ(g.c.limits_crc(), 0x9BA889B9u);
  CHECK_EQ(g.c.limits_crc(), lim::kExpectedCrcGlide);
  for (const char* b : {"none", "unknown", "wade"}) {
    t::Rig r(b);
    CHECK_EQ(r.c.limits_crc(), 0x76DA83ABu);
    CHECK_EQ(r.c.limits_crc(), lim::kExpectedCrcNoHips);
  }
}

TEST(s5_limit_readback_equals_vectors) {
  t::Rig r;
  r.boot();
  int n = 0;
  for (const Vec& v : kVectors) {
    if (v.kind != 0 || (v.id != ID_JOINT_LIMITS && v.id != ID_MOTION_LIMITS)) continue;
    if (v.id == ID_JOINT_LIMITS && !strstr(v.name, "glide")) continue;
    if (v.id == ID_MOTION_LIMITS && strcmp(v.name, "motion_limits") != 0) continue;  // layout-only vectors
    ++n;
    r.clear();
    if (v.id == ID_JOINT_LIMITS) {
      GetJointLimits g;
      g.joint = (uint8_t)v.vals[0];
      r.cmd(g);
    } else {
      r.cmd(GetMotionLimits());
    }
    const t::Rx* resp = r.last(v.id);
    REQUIRE(resp);
    bool same = resp->v.size() == v.nvals && memcmp(resp->v.data(), v.vals, sizeof(int64_t) * v.nvals) == 0;
    if (!same) fprintf(stderr, "  %s differs\n", v.name);
    CHECK(same);
  }
  fprintf(stderr, "  %d limit vectors compared\n", n);
  CHECK(n >= 2);
}

TEST(k1_catalogue_matches_generated_layout) {
  // Every message's payload size equals the sum of its field sizes (text: up to 100 characters).
  static const unsigned kSize[] = {1, 1, 2, 2, 4, 4, 1};
  for (const MsgInfo& m : kCatalogue) {
    unsigned s = 0;
    bool text = false;
    for (unsigned i = 0; i < m.nfields; ++i) {
      if (m.fields[i].type == kTypeText) { text = true; continue; }
      s += kSize[m.fields[i].type] * m.fields[i].count;
    }
    if (text) CHECK(m.payload_min == s && m.payload_max > s);
    else CHECK(m.payload_min == s && m.payload_max == s);
    CHECK(m.payload_max <= kMaxPayload);
    CHECK((m.id < 0x80) == (m.dir == Dir::BrainToSpine));
  }
  CHECK_EQ(kNumMessages, 27);
}
