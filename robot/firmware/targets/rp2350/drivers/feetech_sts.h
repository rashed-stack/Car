// UNTESTED ON HARDWARE. Feetech STS/SMS serial protocol (STS3215 on bus A: N1, N2, HL, HR).
// Packet: FF FF id len instr params checksum, checksum = ~(id + len + instr + params) & 0xFF,
// len = number of params + 2. Register addresses are from the STS3215 memory table as remembered
// (not checked against a datasheet in this container): see the constants below.
#pragma once
#include <stdint.h>

#include "drivers/half_duplex_uart.h"

namespace sts {
constexpr uint8_t INST_PING = 0x01, INST_READ = 0x02, INST_WRITE = 0x03, INST_SYNC_WRITE = 0x83;
constexpr uint8_t REG_TORQUE_ENABLE = 40, REG_GOAL_POSITION = 42, REG_TORQUE_LIMIT = 48;
constexpr uint8_t REG_PRESENT_POSITION = 56, REG_PRESENT_LOAD = 60, REG_PRESENT_TEMPERATURE = 63;
constexpr int kStepsPerRev = 4096, kCentre = 2048;

struct Status {
  bool ok = false;
  int16_t pos_steps = 0;
  int16_t load_permille = 0;  // signed, of the torque limit
  int8_t temp_C = 0;
};

class Bus {
 public:
  explicit Bus(HalfDuplexUart& u) : u_(u) {}
  void write_u8(uint8_t id, uint8_t reg, uint8_t v);
  void write_u16(uint8_t id, uint8_t reg, uint16_t v);
  // One SYNC WRITE of goal positions (2 bytes each) to n servos.
  void sync_goal(const uint8_t* ids, const uint16_t* steps, int n);
  // Reads position, load and temperature (registers 56..63) of one servo.
  Status read_status(uint8_t id);

 private:
  HalfDuplexUart& u_;
  void send(uint8_t id, uint8_t inst, const uint8_t* params, uint8_t n);
};
}  // namespace sts
