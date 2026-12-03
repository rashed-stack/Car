#include "risha/codec.h"

#include "risha/hal.h"
#include "risha_gen/limits.h"

namespace risha {

uint16_t crc16(const uint8_t* p, size_t n) {
  uint16_t crc = 0xFFFF;
  while (n--) {
    crc ^= (uint16_t)((uint16_t)(*p++) << 8);
    for (int i = 0; i < 8; i++)
      crc = (crc & 0x8000) ? (uint16_t)((crc << 1) ^ 0x1021) : (uint16_t)(crc << 1);
  }
  return crc;
}

uint32_t crc32(const uint8_t* p, size_t n, uint32_t crc) {
  crc = ~crc;
  while (n--) {
    crc ^= *p++;
    for (int i = 0; i < 8; i++) crc = (crc & 1u) ? (crc >> 1) ^ 0xEDB88320u : (crc >> 1);
  }
  return ~crc;
}

size_t cobs_encode_frame(const uint8_t* raw, size_t n, uint8_t* out) {
  if (n > msg::kMaxRawFrame) return 0;
  size_t code_pos = 0, o = 1;
  uint8_t code = 1;
  for (size_t i = 0; i < n; ++i) {
    if (raw[i] == 0) {
      out[code_pos] = code;
      code_pos = o++;
      code = 1;
    } else {
      out[o++] = raw[i];
      ++code;
    }
  }
  out[code_pos] = code;
  out[o++] = 0;
  return o;
}

bool cobs_decode(const uint8_t* in, size_t n, uint8_t* out, size_t* out_n) {
  size_t i = 0, o = 0;
  while (i < n) {
    uint8_t code = in[i];
    if (code == 0) return false;
    if (i + code > n) return false;
    for (size_t k = 1; k < code; ++k) out[o++] = in[i + k];
    i += code;
    if (i < n) out[o++] = 0;
  }
  *out_n = o;
  return true;
}

void decode_stuffed(const uint8_t* stuffed, size_t n, bool check_dir, msg::Dir expect_dir, Frame& f) {
  f.error = FrameError::None;
  f.info = nullptr;
  f.payload_len = 0;
  f.raw_len = 0;
  f.id = 0;
  f.seq = 0;
  if (n > msg::kMaxStuffedFrame) { f.error = FrameError::Oversize; return; }
  uint8_t raw[msg::kMaxStuffedFrame];
  size_t rn = 0;
  if (!cobs_decode(stuffed, n, raw, &rn)) { f.error = FrameError::Stuffing; return; }
  if (rn < msg::kMinRawFrame) { f.error = FrameError::TooShort; return; }
  if (rn > msg::kMaxRawFrame) { f.error = FrameError::Oversize; return; }  // cannot happen after the size check
  uint16_t got = (uint16_t)(raw[rn - 2] | (raw[rn - 1] << 8));
  if (crc16(raw, rn - 2) != got) { f.error = FrameError::Crc; return; }
  f.id = raw[0];
  f.seq = raw[1];
  f.raw_len = (uint8_t)rn;
  size_t pl = rn - 4;
  f.payload_len = (uint8_t)pl;
  for (size_t i = 0; i < pl; ++i) f.payload[i] = raw[2 + i];
  f.info = msg::find(f.id);
  if (!f.info) { f.error = FrameError::UnknownId; return; }
  if (check_dir && f.info->dir != expect_dir) { f.error = FrameError::WrongDirection; return; }
  if (pl < f.info->payload_min || pl > f.info->payload_max) { f.error = FrameError::BadLength; return; }
}

size_t encode_frame(uint8_t id, uint8_t seq, const uint8_t* payload, size_t n, uint8_t* out) {
  if (n > msg::kMaxPayload) return 0;
  uint8_t raw[msg::kMaxRawFrame];
  raw[0] = id;
  raw[1] = seq;
  for (size_t i = 0; i < n; ++i) raw[2 + i] = payload[i];
  uint16_t c = crc16(raw, n + 2);
  raw[n + 2] = (uint8_t)(c & 0xFF);
  raw[n + 3] = (uint8_t)(c >> 8);
  return cobs_encode_frame(raw, n + 4, out);
}

bool FrameReader::push(uint8_t b) {
  if (b == 0) {
    if (discard_) { discard_ = false; return false; }
    if (len_ == 0) return false;  // empty frame: ignored
    decode_stuffed(buf_, len_, check_dir_, dir_, frame_);
    len_ = 0;
    return true;
  }
  if (discard_) return false;
  if (len_ >= sizeof(buf_)) {
    len_ = 0;
    discard_ = true;
    frame_.error = FrameError::Oversize;
    frame_.info = nullptr;
    frame_.payload_len = 0;
    return true;
  }
  buf_[len_++] = b;
  return false;
}

int decode_values(const msg::MsgInfo& info, const uint8_t* p, size_t n, int64_t* vals, int max_vals) {
  static const uint8_t kSize[] = {1, 1, 2, 2, 4, 4, 1};
  int nv = 0;
  size_t o = 0;
  for (unsigned fi = 0; fi < info.nfields; ++fi) {
    const msg::FieldDesc& fd = info.fields[fi];
    unsigned count = fd.type == msg::kTypeText ? (unsigned)(n - o) : fd.count;
    for (unsigned k = 0; k < count; ++k) {
      unsigned sz = kSize[fd.type];
      if (o + sz > n || nv >= max_vals) return -1;
      uint32_t u = 0;
      for (unsigned i = 0; i < sz; ++i) u |= (uint32_t)p[o + i] << (8 * i);
      o += sz;
      int64_t v;
      switch (fd.type) {
        case msg::kTypeI8: v = (int8_t)u; break;
        case msg::kTypeI16: v = (int16_t)u; break;
        case msg::kTypeI32: v = (int32_t)u; break;
        default: v = u; break;
      }
      vals[nv++] = v;
    }
  }
  return nv;
}

}  // namespace risha

// ------------------------------------------------------------------ identity memory (PROTOCOL.md 17.1)

namespace risha {

void parse_identity(bool present, const uint8_t* img, unsigned n, Identity& id) {
  id = Identity();
  id.present = present;
  id.hw_rev = 0;
  for (auto& b : id.serial) b = 0;
  if (!present) {
    id.status = msg::identity_status::NOT_PRESENT;
    id.body_type = msg::body_type::NONE;
    return;
  }
  id.body_type = msg::body_type::UNKNOWN;
  if (img == nullptr || n < lim::k_id_header_len) {
    id.status = msg::identity_status::READ_ERROR;
    return;
  }
  const unsigned c = lim::k_id_offset_crc32;
  uint32_t stored = (uint32_t)img[c] | ((uint32_t)img[c + 1] << 8) | ((uint32_t)img[c + 2] << 16) |
                    ((uint32_t)img[c + 3] << 24);
  bool crc_ok = stored == crc32(img, c, 0);
  if (img[0] != lim::k_id_magic[0] || img[1] != lim::k_id_magic[1] ||
      img[lim::k_id_offset_layout_version] != lim::k_id_layout_version || !crc_ok) {
    id.status = msg::identity_status::BAD_CHECKSUM;
    return;
  }
  uint8_t t = img[lim::k_id_offset_body_type];
  if (t != msg::body_type::GLIDE && t != msg::body_type::WADE) {
    id.status = msg::identity_status::UNKNOWN_TYPE;
    return;
  }
  id.status = msg::identity_status::OK;
  id.body_type = t;
  id.hw_rev = img[lim::k_id_offset_hw_rev];
  for (unsigned i = 0; i < lim::k_id_serial_len && i < 8; ++i) id.serial[i] = img[lim::k_id_offset_serial + i];
}

}  // namespace risha
