// Frame codec for the Risha spine link (PROTOCOL.md section 3).
// Portable C++17: no heap, no exceptions, no RTTI, no operating system.
#pragma once
#include <stddef.h>
#include <stdint.h>

#include "risha_gen/msgs.h"

namespace risha {

uint16_t crc16(const uint8_t* p, size_t n);
uint32_t crc32(const uint8_t* p, size_t n, uint32_t crc = 0);  // ISO-HDLC (zlib); chainable

// COBS-encodes raw[0..n) into out (needs n + 1 bytes) and appends the 0x00 delimiter.
// Returns the number of bytes written (n + 2), or 0 if n is larger than a raw frame may be.
size_t cobs_encode_frame(const uint8_t* raw, size_t n, uint8_t* out);
// Decodes stuffed bytes (no delimiter). Returns false on a stuffing error.
bool cobs_decode(const uint8_t* in, size_t n, uint8_t* out, size_t* out_n);

// Frame-level error codes, in the order of PROTOCOL.md 3.5 (same order as vectors.json error_codes).
enum class FrameError : uint8_t {
  None = 255,
  Oversize = 0,
  Truncated = 1,
  Stuffing = 2,
  TooShort = 3,
  Crc = 4,
  UnknownId = 5,
  WrongDirection = 6,
  BadLength = 7,
};

struct Frame {
  FrameError error = FrameError::None;
  uint8_t id = 0;
  uint8_t seq = 0;
  const msg::MsgInfo* info = nullptr;  // set when the id is in the catalogue
  uint8_t payload[msg::kMaxPayload] = {};
  uint8_t payload_len = 0;
  uint8_t raw_len = 0;  // raw frame length (UnknownId/WrongDirection/BadLength: id and seq are valid)
};

// Checks 3 to 8 of section 3.5 on one stuffed frame (bytes between delimiters, no 0x00).
// expect_dir: the direction this receiver accepts; pass nullptr-equivalent `any` = false to skip.
void decode_stuffed(const uint8_t* stuffed, size_t n, bool check_dir, msg::Dir expect_dir, Frame& out);

// Builds a whole wire frame (stuffed + delimiter) for id/seq/payload. Returns its length or 0.
size_t encode_frame(uint8_t id, uint8_t seq, const uint8_t* payload, size_t n, uint8_t* out);

// Streaming receiver with a fixed 125-byte buffer (K6). push() returns true when a frame (good or
// bad) is complete; the result is in frame(). Empty frames are ignored. An endless run of non-zero
// bytes gives one Oversize and then discards up to the next delimiter.
class FrameReader {
 public:
  FrameReader(bool check_dir, msg::Dir dir) : check_dir_(check_dir), dir_(dir) {}
  bool push(uint8_t b);
  const Frame& frame() const { return frame_; }
  size_t pending() const { return len_; }
  void reset() { len_ = 0; discard_ = false; }

 private:
  bool check_dir_;
  msg::Dir dir_;
  uint8_t buf_[msg::kMaxStuffedFrame] = {};
  size_t len_ = 0;
  bool discard_ = false;
  Frame frame_;
};

// Generic field access over the generated descriptors (used by tests and the fuzzer).
// Decodes a payload of an allowed length into a flat list of values in catalogue order (arrays
// flattened, text as one value per character). Returns the number of values, or -1 if it does not fit.
int decode_values(const msg::MsgInfo& info, const uint8_t* p, size_t n, int64_t* vals, int max_vals);

}  // namespace risha
