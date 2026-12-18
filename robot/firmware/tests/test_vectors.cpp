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
  CHECK_EQ(n, kVecCount_frame);  // vectors.json counts.frame, generated (protocol 2.0 had 143, revision A 116)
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
  CHECK_EQ(n, kVecCount_error);  // vectors.json counts.error, generated (protocol 2.0 had 21)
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
  CHECK_EQ(n, kVecCount_range);  // vectors.json counts.range, generated (protocol 2.0 had 19, revision A 14)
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
  // PROTOCOL.md 9.3, 308 bytes: the value gen_headers computes with zlib from limits.json (revision B 0xCC2DDD83,
  // revision A 0x9BA889B9); the firmware computes its own from the constants it enforces.
  CHECK_EQ(g.c.limits_crc(), lim::kExpectedCrcGlide);
  CHECK(lim::kExpectedCrcGlide != 0xCC2DDD83u);  // the table changed with revision C (a stale header would not)
  // Q22 (protocol 2.1, PROTOCOL.md 9.5): limits_ext_crc32 over the 308 bytes and the LIMITS_EXT values
  CHECK_EQ(g.c.limits_ext_crc(), lim::kExpectedExtCrcGlide);
  for (const char* b : {"none", "unknown", "wade"}) {
    t::Rig r(b);
    CHECK_EQ(r.c.limits_crc(), lim::kExpectedCrcNoHips);  // revision B 0x44414F60, revision A 0x76DA83AB
    CHECK_EQ(r.c.limits_ext_crc(), lim::kExpectedExtCrcNoHips);
  }
}

TEST(s5_limit_readback_equals_vectors) {
  t::Rig r;
  r.boot();
  int n = 0;
  for (const Vec& v : kVectors) {
    if (v.kind != 0 || (v.id != ID_JOINT_LIMITS && v.id != ID_MOTION_LIMITS && v.id != ID_SAFETY_LIMITS)) continue;
    if (v.id == ID_JOINT_LIMITS && !strstr(v.name, "glide")) continue;
    if (v.id == ID_MOTION_LIMITS && strcmp(v.name, "motion_limits") != 0) continue;  // layout-only vectors
    if (v.id == ID_SAFETY_LIMITS && strcmp(v.name, "safety_limits") != 0) continue;
    ++n;
    r.clear();
    if (v.id == ID_JOINT_LIMITS) {
      GetJointLimits g;
      g.joint = (uint8_t)v.vals[0];
      r.cmd(g);
    } else if (v.id == ID_MOTION_LIMITS) {
      r.cmd(GetMotionLimits());
    } else {
      r.cmd(GetSafetyLimits());  // revision B: the safety block read back (PROTOCOL.md 8.11)
    }
    const t::Rx* resp = r.last(v.id);
    REQUIRE(resp);
    bool same = resp->v.size() == v.nvals && memcmp(resp->v.data(), v.vals, sizeof(int64_t) * v.nvals) == 0;
    if (!same) fprintf(stderr, "  %s differs\n", v.name);
    CHECK(same);
  }
  fprintf(stderr, "  %d limit vectors compared\n", n);
  CHECK(n >= 3);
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
  // the catalogue size by direction, read from messages.json (protocol 2.0 had 29, revision A 27)
  int b2s = 0, s2b = 0;
  for (const MsgInfo& m : kCatalogue) (m.dir == Dir::BrainToSpine ? b2s : s2b)++;
  CHECK_EQ(kNumMessages, kCatMessages);
  CHECK_EQ(b2s, kCatBrainToSpine);
  CHECK_EQ(s2b, kCatSpineToBrain);
}

// ---------------------------------------------------------------- K9: neck and head envelope
// Every `envelope` vector: the integer test of PROTOCOL.md 8.12 bit for bit; and for the command
// vectors, check C14 end to end: the joints are first put at `current_cdeg` (with the jumper, as only
// a spine-owned posture gets there otherwise), motions are left running toward `ends_cdeg`, the jumper
// is set as the vector says, and the JOINT_MOVE is sent.
TEST(k9_envelope_vectors) {
  int n = 0, ncmd = 0;
  for (const EnvVec& v : kEnvVectors) {
    ++n;
    uint16_t got = Controller::envelope_violation(v.point);
    if (got != v.violation) fprintf(stderr, "  %s: violation %u want %u\n", v.name, got, v.violation);
    CHECK_EQ(got, v.violation);
    if (!v.has_cmd) continue;
    ++ncmd;
    t::Rig r("glide", true);
    r.boot();
    REQUIRE(r.hello() == result::OK);
    REQUIRE(r.lease(0x3F, 2000) == result::OK);
    auto run = [&](int ms) {
      for (int i = 0; i < ms / 5; ++i) {
        if (i % 20 == 0) { Renew rn; rn.mask = 0x3F; rn.ttl_ms = 250; r.post(rn); }
        r.tick();
      }
    };
    JointMove a;
    a.mask = 0x1F;
    a.ttl_ms = 250;
    for (int j = 0; j < 5; ++j) a.target_cdeg[j] = (int16_t)v.current[j];
    REQUIRE(r.cmd(a) == result::OK);
    run(800);
    uint8_t moving = 0;
    JointMove b;
    b.ttl_ms = 250;
    b.duration_ms = 10000;  // the longest the field allows: still running when the vector command comes
    for (int j = 0; j < 5; ++j)
      if (v.ends[j] != v.current[j]) { moving |= (uint8_t)(1u << j); b.target_cdeg[j] = (int16_t)v.ends[j]; }
    if (moving) { b.mask = moving; REQUIRE(r.cmd(b) == result::OK); run(20); }
    r.hal.set_dev_jumper(v.jumper);
    r.tick();
    JointMove c;
    c.mask = v.mask;
    c.flags = v.flags;
    c.duration_ms = v.duration_ms;
    c.ttl_ms = v.ttl_ms;
    for (int j = 0; j < 6; ++j) c.target_cdeg[j] = v.target[j];
    int det = -1;
    int res = r.cmd(c, &det);
    if (res != v.expect_result || det != v.expect_detail)
      fprintf(stderr, "  %s: result %d detail %d, want %d %d\n", v.name, res, det, v.expect_result, v.expect_detail);
    CHECK_EQ(res, v.expect_result);
    CHECK_EQ(det, v.expect_detail);
  }
  fprintf(stderr, "  %d envelope vectors, %d through check C14\n", n, ncmd);
  CHECK_EQ(n, 35);  // vectors.json counts.envelope
}

// ---------------------------------------------------------------- K10: identity memory (CRC-32)
TEST(k10_identity_vectors) {
  int n = 0;
  for (const IdVec& v : kIdVectors) {
    ++n;
    Identity id;
    parse_identity(v.present, v.answered ? v.img : nullptr, v.answered ? v.n : 0, id);
    bool ok = id.status == v.status && id.body_type == v.body_type && id.hw_rev == v.hw_rev &&
              memcmp(id.serial, v.serial, 8) == 0;
    if (!ok) fprintf(stderr, "  %s: status %u type %u rev %u\n", v.name, id.status, id.body_type, id.hw_rev);
    CHECK(ok);
    // and end to end: the image in the simulated memory and the pin as the vector says; HELLO_ACK
    // reports what the parser found, and BODY_UNKNOWN follows the status (R20).
    risha::SimHal h(v.present ? "glide" : "none");
    h.id_len = v.answered ? (int)v.n : -1;
    for (unsigned i = 0; i < v.n && i < sizeof(h.id_image); ++i) h.id_image[i] = v.img ? v.img[i] : 0;
    Controller* cc = new Controller();
    BuildConfig cfg;
    cfg.dev_build = cfg.host_build = true;
    cc->begin(&h, cfg, &h);
    for (int i = 0; i < 100 && cc->state() == state::BOOT; ++i) { h.advance(5); cc->tick(); }
    Hello hl;
    hl.proto_major = kProtoMajor;
    uint8_t pl[kMaxPayload], f[kMaxWireFrame];
    size_t fl = encode_frame(ID_HELLO, 1, pl, pack(hl, pl), f);
    cc->rx(f, fl);
    h.advance(5);
    cc->tick();
    FrameReader rd(true, Dir::SpineToBrain);
    uint8_t out[kMaxWireFrame];
    size_t on;
    bool seen = false;
    while ((on = cc->tx_pop(out, sizeof(out))) > 0)
      for (size_t i = 0; i < on; ++i)
        if (rd.push(out[i]) && rd.frame().error == FrameError::None && rd.frame().id == ID_HELLO_ACK) {
          HelloAck ha;
          unpack(rd.frame().payload, rd.frame().payload_len, ha);
          seen = true;
          CHECK_EQ(ha.identity_status, v.status);
          CHECK_EQ(ha.body_type, v.body_type);
          CHECK_EQ(ha.body_hw_rev, v.hw_rev);
          CHECK(memcmp(ha.body_serial, v.serial, 8) == 0);
        }
    CHECK(seen);
    CHECK_EQ(((cc->inhibit() >> inhibit::BODY_UNKNOWN) & 1), v.status != identity_status::OK ? 1 : 0);
    delete cc;
  }
  CHECK_EQ(n, 11);  // vectors.json counts.identity
}
