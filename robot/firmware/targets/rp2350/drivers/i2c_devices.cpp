// UNTESTED ON HARDWARE.
#include "drivers/i2c_devices.h"

#include "risha/codec.h"

namespace dev {
namespace {
bool wr(i2c_inst_t* i2c, uint8_t a, const uint8_t* p, size_t n, bool nostop = false) {
  return i2c_write_timeout_us(i2c, a, p, n, nostop, 1500) == (int)n;
}
bool rd_reg(i2c_inst_t* i2c, uint8_t a, uint8_t reg, uint8_t* p, size_t n) {
  return wr(i2c, a, &reg, 1, true) && i2c_read_timeout_us(i2c, a, p, n, false, 1500) == (int)n;
}
bool rd_reg16(i2c_inst_t* i2c, uint8_t a, uint16_t reg, uint8_t* p, size_t n) {
  uint8_t r[2] = {(uint8_t)(reg >> 8), (uint8_t)reg};
  return wr(i2c, a, r, 2, true) && i2c_read_timeout_us(i2c, a, p, n, false, 1500) == (int)n;
}
bool wr_reg16_u8(i2c_inst_t* i2c, uint8_t a, uint16_t reg, uint8_t v) {
  uint8_t r[3] = {(uint8_t)(reg >> 8), (uint8_t)reg, v};
  return wr(i2c, a, r, 3);
}
}  // namespace

bool Ina226::read(uint16_t* mV, int16_t* mA) {
  uint8_t b[2];
  if (!rd_reg(i2c, addr, 0x02, b, 2)) return false;  // bus voltage, 1.25 mV per bit
  *mV = (uint16_t)(((b[0] << 8) | b[1]) * 5 / 4);
  if (!rd_reg(i2c, addr, 0x01, b, 2)) return false;  // shunt voltage, 2.5 uV per bit
  float uv = (float)(int16_t)((b[0] << 8) | b[1]) * 2.5f;
  *mA = (int16_t)(uv / 1000.0f / shunt_ohm);
  return true;
}

bool Mpr121::init() {
  uint8_t soft_reset[2] = {0x80, 0x63};
  uint8_t run[2] = {0x5E, 0x0C};  // electrode configuration: 12 electrodes enabled
  return wr(i2c, addr, soft_reset, 2) && wr(i2c, addr, run, 2);
}

bool Mpr121::read(uint16_t* touched) {
  uint8_t b[2];
  if (!rd_reg(i2c, addr, 0x00, b, 2)) return false;
  *touched = (uint16_t)(b[0] | (b[1] & 0x0F) << 8);
  return true;
}

bool CliffArray::init() {
  bool all = true;
  for (uint8_t ch = 0; ch < 4; ++ch) {
    uint8_t sel = (uint8_t)(1u << ch);
    if (!wr(i2c, mux_addr, &sel, 1)) { all = false; continue; }
    all &= wr_reg16_u8(i2c, tof_addr, 0x0207, 0x01);  // VL6180X: mandatory private settings omitted here
    all &= wr_reg16_u8(i2c, tof_addr, 0x001B, 0x00);  // continuous-mode period: as fast as possible
    all &= wr_reg16_u8(i2c, tof_addr, 0x0018, 0x03);  // SYSRANGE__START: continuous ranging
  }
  return all;
}

void CliffArray::read(uint8_t mm[4], bool ok[4]) {
  for (uint8_t ch = 0; ch < 4; ++ch) {
    uint8_t sel = (uint8_t)(1u << ch);
    uint8_t status = 0, range = 0;
    ok[ch] = wr(i2c, mux_addr, &sel, 1) && rd_reg16(i2c, tof_addr, 0x004D, &status, 1) &&
             rd_reg16(i2c, tof_addr, 0x0062, &range, 1);
    if (!ok[ch]) { mm[ch] = 255; continue; }
    uint8_t err = status >> 4;  // RESULT__RANGE_STATUS error code; 0 = valid
    mm[ch] = err ? 255 : (range > 254 ? 254 : range);
    wr_reg16_u8(i2c, tof_addr, 0x0015, 0x07);  // clear interrupts
  }
}

bool Pca9555::read(uint16_t* bits) {
  uint8_t b[2];
  if (!rd_reg(i2c, addr, 0x00, b, 2)) return false;
  *bits = (uint16_t)~(b[0] | b[1] << 8);  // switches pull to ground: active low
  return true;
}

bool read_identity(i2c_inst_t* i2c, uint8_t addr, risha::Identity& id) {
  uint8_t b[15];
  using namespace risha::msg;
  if (!rd_reg(i2c, addr, 0x00, b, sizeof b)) {
    id.status = identity_status::READ_ERROR;
    id.body_type = body_type::UNKNOWN;
    return false;
  }
  uint16_t crc = (uint16_t)(b[13] | b[14] << 8);
  if (b[0] != 'R' || b[1] != 'B' || b[2] != 1 || risha::crc16(b, 13) != crc) {
    id.status = identity_status::BAD_CHECKSUM;
    id.body_type = body_type::UNKNOWN;
    return true;
  }
  if (b[3] != body_type::GLIDE && b[3] != body_type::WADE) {
    id.status = identity_status::UNKNOWN_TYPE;
    id.body_type = body_type::UNKNOWN;
    return true;
  }
  id.status = identity_status::OK;
  id.body_type = b[3];
  id.hw_rev = b[4];
  for (int i = 0; i < 8; ++i) id.serial[i] = b[5 + i];
  return true;
}

}  // namespace dev
