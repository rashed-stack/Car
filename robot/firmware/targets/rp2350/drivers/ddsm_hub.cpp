// UNTESTED ON HARDWARE. Frame format UNVERIFIED (see ddsm_hub.h).
#include "drivers/ddsm_hub.h"

#include <math.h>

#include "pico/time.h"
#include "uart_pio.pio.h"

namespace ddsm {

uint8_t crc8_maxim(const uint8_t* p, int n) {
  uint8_t crc = 0;
  for (int i = 0; i < n; ++i) {
    uint8_t b = p[i];
    for (int k = 0; k < 8; ++k) {
      uint8_t mix = (crc ^ b) & 1;
      crc >>= 1;
      if (mix) crc ^= 0x8C;
      b >>= 1;
    }
  }
  return crc;
}

void Hub::init(PIO pio, uint8_t tx_pin, uint8_t rx_pin, uint32_t baud) {
  pio_ = pio;
  uint off_tx = pio_add_program(pio, &uart_tx_program);
  uint off_rx = pio_add_program(pio, &uart_rx_program);
  sm_tx_ = (uint)pio_claim_unused_sm(pio, true);
  sm_rx_ = (uint)pio_claim_unused_sm(pio, true);
  uart_tx_program_init(pio, sm_tx_, off_tx, tx_pin, baud);
  uart_rx_program_init(pio, sm_rx_, off_rx, rx_pin, baud);
}

void Hub::put(uint8_t b) { pio_sm_put_blocking(pio_, sm_tx_, (uint32_t)b); }

bool Hub::get(uint8_t* b, uint32_t timeout_us) {
  absolute_time_t end = make_timeout_time_us(timeout_us);
  while (pio_sm_is_rx_fifo_empty(pio_, sm_rx_))
    if (absolute_time_diff_us(get_absolute_time(), end) <= 0) return false;
  *b = (uint8_t)(pio_sm_get(pio_, sm_rx_) >> 24);  // right-shifted 8 bits land in the top byte
  return true;
}

Status Hub::drive(uint8_t id, int16_t rpm_x10, uint8_t accel, bool brake) {
  uint8_t f[10] = {id, 0x64, (uint8_t)((uint16_t)rpm_x10 >> 8), (uint8_t)(rpm_x10 & 0xFF), 0, 0, accel,
                   (uint8_t)(brake ? 0xFF : 0), 0, 0};
  f[9] = crc8_maxim(f, 9);
  while (!pio_sm_is_rx_fifo_empty(pio_, sm_rx_)) (void)pio_sm_get(pio_, sm_rx_);
  for (uint8_t b : f) put(b);
  Status s;
  uint8_t r[10];
  for (int i = 0; i < 10; ++i)
    if (!get(&r[i], i == 0 ? 1500 : 200)) return s;
  if (r[0] != id || crc8_maxim(r, 9) != r[9]) return s;
  s.rpm_x10 = (int16_t)(r[4] << 8 | r[5]);
  s.fault = r[8];
  s.ok = true;
  return s;
}

int16_t Hub::mm_s_to_rpm_x10(float mm_s, float radius_mm) {
  float rpm = mm_s / (2.0f * 3.14159265f * radius_mm) * 60.0f;
  return (int16_t)lroundf(rpm * 10.0f);
}

float Hub::rpm_x10_to_mm_s(int16_t rpm_x10, float radius_mm) {
  return (float)rpm_x10 / 10.0f / 60.0f * 2.0f * 3.14159265f * radius_mm;
}

}  // namespace ddsm
