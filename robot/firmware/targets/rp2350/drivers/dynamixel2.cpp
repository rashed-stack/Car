// UNTESTED ON HARDWARE.
#include "drivers/dynamixel2.h"

namespace dxl {

uint16_t crc16(const uint8_t* p, size_t n, uint16_t crc) {
  for (size_t i = 0; i < n; ++i) {
    crc ^= (uint16_t)p[i] << 8;
    for (int b = 0; b < 8; ++b) crc = (crc & 0x8000) ? (uint16_t)((crc << 1) ^ 0x8005) : (uint16_t)(crc << 1);
  }
  return crc;
}

void Bus::send(uint8_t id, uint8_t inst, const uint8_t* params, uint16_t n) {
  uint8_t f[96];
  size_t k = 0;
  f[k++] = 0xFF; f[k++] = 0xFF; f[k++] = 0xFD; f[k++] = 0x00;
  f[k++] = id;
  size_t len_at = k;
  k += 2;
  f[k++] = inst;
  for (uint16_t i = 0; i < n && k < sizeof f - 4; ++i) {
    f[k++] = params[i];
    // byte stuffing: FF FF FD in the parameters gets an extra FD
    if (k >= 3 && f[k - 3] == 0xFF && f[k - 2] == 0xFF && f[k - 1] == 0xFD && k - 3 >= len_at + 3) f[k++] = 0xFD;
  }
  uint16_t len = (uint16_t)(k - len_at - 2 + 2);  // instruction + params (stuffed) + CRC
  f[len_at] = (uint8_t)(len & 0xFF);
  f[len_at + 1] = (uint8_t)(len >> 8);
  uint16_t c = crc16(f, k);
  f[k++] = (uint8_t)(c & 0xFF);
  f[k++] = (uint8_t)(c >> 8);
  u_.write(f, k);
}

void Bus::write(uint8_t id, uint16_t reg, const uint8_t* data, uint8_t n) {
  uint8_t p[2 + 8];
  p[0] = (uint8_t)(reg & 0xFF);
  p[1] = (uint8_t)(reg >> 8);
  for (uint8_t i = 0; i < n && i < 8; ++i) p[2 + i] = data[i];
  send(id, INST_WRITE, p, (uint16_t)(2 + n));
  uint8_t ack[11];
  u_.read(ack, sizeof ack, 500);
}

void Bus::write_u16(uint8_t id, uint16_t reg, uint16_t v) {
  uint8_t d[2] = {(uint8_t)(v & 0xFF), (uint8_t)(v >> 8)};
  write(id, reg, d, 2);
}

void Bus::sync_goal(const uint8_t* ids, const int32_t* steps, int n) {
  uint8_t p[4 + 4 * 5];
  uint16_t k = 0;
  p[k++] = (uint8_t)(REG_GOAL_POSITION & 0xFF);
  p[k++] = (uint8_t)(REG_GOAL_POSITION >> 8);
  p[k++] = 4;
  p[k++] = 0;
  for (int i = 0; i < n && i < 4; ++i) {
    p[k++] = ids[i];
    for (int b = 0; b < 4; ++b) p[k++] = (uint8_t)((uint32_t)steps[i] >> (8 * b));
  }
  send(0xFE, INST_SYNC_WRITE, p, k);
}

Status Bus::read_status(uint8_t id) {
  Status s;
  const uint16_t first = REG_PRESENT_CURRENT, count = (uint16_t)(REG_PRESENT_TEMPERATURE - REG_PRESENT_CURRENT + 1);
  uint8_t p[4] = {(uint8_t)(first & 0xFF), (uint8_t)(first >> 8), (uint8_t)(count & 0xFF), (uint8_t)(count >> 8)};
  send(id, INST_READ, p, 4);
  uint8_t r[11 + 21];
  size_t want = 11 + count;  // header 4, id, len 2, 0x55, error, data, crc 2
  if (u_.read(r, want, 600) != want) return s;
  if (r[0] != 0xFF || r[1] != 0xFF || r[2] != 0xFD || r[4] != id || r[7] != 0x55 || r[8] != 0) return s;
  uint16_t c = crc16(r, want - 2);
  if ((uint8_t)(c & 0xFF) != r[want - 2] || (uint8_t)(c >> 8) != r[want - 1]) return s;
  const uint8_t* d = &r[9];  // starts at register 126
  s.current_mA = (int16_t)(d[0] | d[1] << 8);
  s.pos_steps = (int32_t)((uint32_t)d[6] | (uint32_t)d[7] << 8 | (uint32_t)d[8] << 16 | (uint32_t)d[9] << 24);
  s.temp_C = (int8_t)d[20];
  s.ok = true;
  return s;
}

}  // namespace dxl
