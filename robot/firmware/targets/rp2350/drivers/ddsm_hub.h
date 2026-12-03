// UNTESTED ON HARDWARE. Hub motors (spec: "Direct-drive hub motor, 72 mm (DDSM210 class)") on the
// undercarriage serial at 115200 baud (spec marks the baud rate unverified), PIO UART.
// The frame format here is the 10-byte DDSM-series format as remembered from the vendor wiki and is
// UNVERIFIED: id, cmd, data[7], CRC-8/MAXIM over the first 9 bytes. Command 0x64 sets a velocity in
// 0.1 rpm (signed 16 bit, high byte first); the reply carries mode, speed (0.1 rpm), current, fault.
// Check against the real motor before any bench test.
#pragma once
#include <stdint.h>

#include "hardware/pio.h"

namespace ddsm {
uint8_t crc8_maxim(const uint8_t* p, int n);

struct Status {
  bool ok = false;
  int16_t rpm_x10 = 0;
  uint8_t fault = 0;
};

class Hub {
 public:
  void init(PIO pio, uint8_t tx_pin, uint8_t rx_pin, uint32_t baud);
  // Sends a velocity command to one motor and collects its reply (blocking, at most ~1.2 ms).
  Status drive(uint8_t id, int16_t rpm_x10, uint8_t accel_ms_per_rpm, bool brake);
  static int16_t mm_s_to_rpm_x10(float mm_s, float radius_mm);
  static float rpm_x10_to_mm_s(int16_t rpm_x10, float radius_mm);

 private:
  PIO pio_ = nullptr;
  uint sm_tx_ = 0, sm_rx_ = 1;
  void put(uint8_t b);
  bool get(uint8_t* b, uint32_t timeout_us);
};
}  // namespace ddsm
