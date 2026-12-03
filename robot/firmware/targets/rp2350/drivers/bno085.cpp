// UNTESTED ON HARDWARE.
#include "drivers/bno085.h"

#include <math.h>

#include "pico/time.h"

namespace {
constexpr uint8_t CH_CONTROL = 2, CH_REPORTS = 3;
constexpr uint8_t RPT_ACCEL = 0x01, RPT_GAME_RV = 0x08, RPT_TIMEBASE = 0xFB, CMD_SET_FEATURE = 0xFD;
}

bool Bno085::set_feature(uint8_t report, uint32_t interval_us) {
  uint8_t p[4 + 17] = {};
  p[0] = sizeof p; p[1] = 0; p[2] = CH_CONTROL; p[3] = seq_[CH_CONTROL]++;
  uint8_t* c = p + 4;
  c[0] = CMD_SET_FEATURE;
  c[1] = report;
  for (int i = 0; i < 4; ++i) c[5 + i] = (uint8_t)(interval_us >> (8 * i));
  return i2c_write_timeout_us(i2c_, addr_, p, sizeof p, false, 2000) == (int)sizeof p;
}

bool Bno085::init(i2c_inst_t* i2c, uint8_t addr) {
  i2c_ = i2c;
  addr_ = addr;
  // the sensor sends an advertisement after reset; drain it
  for (int i = 0; i < 4; ++i) poll();
  bool ok = set_feature(RPT_GAME_RV, 10000) && set_feature(RPT_ACCEL, 10000);
  return ok;
}

void Bno085::parse(const uint8_t* p, int n) {
  int i = 0;
  while (i < n) {
    uint8_t id = p[i];
    if (id == RPT_TIMEBASE) { i += 5; continue; }
    if (id == RPT_GAME_RV && i + 12 <= n) {
      auto q = [&](int k) { return (float)(int16_t)(p[i + 4 + 2 * k] | p[i + 5 + 2 * k] << 8) / 16384.0f; };
      float x = q(0), y = q(1), z = q(2), w = q(3);
      float sinp = 2.0f * (w * y - z * x);
      if (sinp > 1) sinp = 1;
      if (sinp < -1) sinp = -1;
      // robot frame: x forward, y left, z up; chest-up pitch is a negative rotation about y
      float pitch = -asinf(sinp);
      float roll = atan2f(2.0f * (w * x + y * z), 1.0f - 2.0f * (x * x + y * y));
      pitch_cdeg = (int16_t)lroundf(pitch * 5729.578f);
      roll_cdeg = (int16_t)lroundf(roll * 5729.578f);
      last_ok_us = time_us_32();
      i += 12;
      continue;
    }
    if (id == RPT_ACCEL && i + 10 <= n) {
      auto a = [&](int k) { return (float)(int16_t)(p[i + 4 + 2 * k] | p[i + 5 + 2 * k] << 8) / 256.0f; };
      float ax = a(0), ay = a(1), az = a(2);
      accel_mg = (uint16_t)lroundf(sqrtf(ax * ax + ay * ay + az * az) / 9.80665f * 1000.0f);
      last_ok_us = time_us_32();
      i += 10;
      continue;
    }
    break;  // unknown report: drop the rest of this packet
  }
}

bool Bno085::poll() {
  bool got = false;
  for (int k = 0; k < 4; ++k) {
    uint8_t hdr[4];
    if (i2c_read_timeout_us(i2c_, addr_, hdr, 4, false, 1000) != 4) return got;
    int len = (hdr[0] | (hdr[1] & 0x7F) << 8);
    if (len <= 4) return got;
    uint8_t buf[128];
    if (len > (int)sizeof buf) len = sizeof buf;
    if (i2c_read_timeout_us(i2c_, addr_, buf, (size_t)len, false, 3000) != len) return got;
    if (buf[2] == CH_REPORTS) { parse(buf + 4, len - 4); got = true; }
  }
  return got;
}
