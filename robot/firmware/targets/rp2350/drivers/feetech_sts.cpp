// UNTESTED ON HARDWARE.
#include "drivers/feetech_sts.h"

namespace sts {

void Bus::send(uint8_t id, uint8_t inst, const uint8_t* params, uint8_t n) {
  uint8_t f[64];
  f[0] = f[1] = 0xFF;
  f[2] = id;
  f[3] = (uint8_t)(n + 2);
  f[4] = inst;
  uint8_t sum = (uint8_t)(id + f[3] + inst);
  for (uint8_t i = 0; i < n; ++i) { f[5 + i] = params[i]; sum = (uint8_t)(sum + params[i]); }
  f[5 + n] = (uint8_t)~sum;
  u_.write(f, (size_t)n + 6);
}

void Bus::write_u8(uint8_t id, uint8_t reg, uint8_t v) {
  uint8_t p[2] = {reg, v};
  send(id, INST_WRITE, p, 2);
  uint8_t ack[6];
  u_.read(ack, 6, 500);  // status packet; ignored here, the next read_status shows the result
}

void Bus::write_u16(uint8_t id, uint8_t reg, uint16_t v) {
  uint8_t p[3] = {reg, (uint8_t)(v & 0xFF), (uint8_t)(v >> 8)};  // STS: low byte first
  send(id, INST_WRITE, p, 3);
  uint8_t ack[6];
  u_.read(ack, 6, 500);
}

void Bus::sync_goal(const uint8_t* ids, const uint16_t* steps, int n) {
  uint8_t p[2 + 4 * 3];
  uint8_t k = 0;
  p[k++] = REG_GOAL_POSITION;
  p[k++] = 2;
  for (int i = 0; i < n && i < 4; ++i) {
    p[k++] = ids[i];
    p[k++] = (uint8_t)(steps[i] & 0xFF);
    p[k++] = (uint8_t)(steps[i] >> 8);
  }
  send(0xFE, INST_SYNC_WRITE, p, k);  // broadcast: no status packet
}

Status Bus::read_status(uint8_t id) {
  Status s;
  uint8_t p[2] = {REG_PRESENT_POSITION, 8};
  send(id, INST_READ, p, 2);
  uint8_t r[6 + 8];
  if (u_.read(r, sizeof r, 600) != sizeof r) return s;
  if (r[0] != 0xFF || r[1] != 0xFF || r[2] != id || r[3] != 10) return s;
  uint8_t sum = 0;
  for (int i = 2; i < 13; ++i) sum = (uint8_t)(sum + r[i]);
  if ((uint8_t)~sum != r[13]) return s;
  const uint8_t* d = &r[5];  // registers 56..63
  uint16_t pos = (uint16_t)(d[0] | d[1] << 8);
  s.pos_steps = (int16_t)(pos & 0x7FFF) * ((pos & 0x8000) ? -1 : 1);  // bit 15 = sign
  uint16_t load = (uint16_t)(d[4] | d[5] << 8);
  s.load_permille = (int16_t)((load & 0x3FF) * ((load & 0x400) ? -1 : 1));  // bit 10 = direction
  s.temp_C = (int8_t)d[7];
  s.ok = true;
  return s;
}

}  // namespace sts
