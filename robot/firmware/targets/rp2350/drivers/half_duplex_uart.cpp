// UNTESTED ON HARDWARE.
#include "drivers/half_duplex_uart.h"

#include "hardware/gpio.h"

void HalfDuplexUart::init(uart_inst_t* u, uint32_t baud, uint8_t tx, uint8_t rx, uint8_t dir) {
  u_ = u;
  dir_ = dir;
  uart_init(u, baud);
  uart_set_format(u, 8, 1, UART_PARITY_NONE);
  uart_set_fifo_enabled(u, true);
  gpio_set_function(tx, GPIO_FUNC_UART);
  gpio_set_function(rx, GPIO_FUNC_UART);
  gpio_init(dir);
  gpio_set_dir(dir, GPIO_OUT);
  gpio_put(dir, 0);
}

void HalfDuplexUart::flush_rx() {
  while (uart_is_readable(u_)) (void)uart_getc(u_);
}

void HalfDuplexUart::write(const uint8_t* p, size_t n) {
  flush_rx();
  gpio_put(dir_, 1);
  uart_write_blocking(u_, p, n);
  uart_tx_wait_blocking(u_);  // returns once the shift register is empty
  gpio_put(dir_, 0);
}

size_t HalfDuplexUart::read(uint8_t* p, size_t n, uint32_t first_timeout_us, uint32_t byte_timeout_us) {
  size_t k = 0;
  while (k < n) {
    if (!uart_is_readable_within_us(u_, k == 0 ? first_timeout_us : byte_timeout_us)) break;
    p[k++] = (uint8_t)uart_getc(u_);
  }
  return k;
}
