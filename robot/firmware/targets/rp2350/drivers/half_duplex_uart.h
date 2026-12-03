// UNTESTED ON HARDWARE. Half-duplex servo bus on a hardware UART with a direction pin.
#pragma once
#include <stddef.h>
#include <stdint.h>

#include "hardware/uart.h"

class HalfDuplexUart {
 public:
  void init(uart_inst_t* u, uint32_t baud, uint8_t tx, uint8_t rx, uint8_t dir);
  void write(const uint8_t* p, size_t n);  // DIR high, send, wait for the last stop bit, DIR low
  // Reads exactly n bytes, giving up when no byte arrives within byte_timeout_us. Returns bytes read.
  size_t read(uint8_t* p, size_t n, uint32_t first_timeout_us, uint32_t byte_timeout_us = 100);
  void flush_rx();

 private:
  uart_inst_t* u_ = nullptr;
  uint8_t dir_ = 0;
};
