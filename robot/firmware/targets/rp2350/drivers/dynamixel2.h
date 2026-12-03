// UNTESTED ON HARDWARE. Dynamixel Protocol 2.0 (XL330-M288-T on bus B: H1, H2, H3, T1).
// Packet: FF FF FD 00 id lenL lenH instr params crcL crcH; len = params + 3; CRC-16 polynomial 0x8005
// (the "CRC-16/UMTS"-style table in the ROBOTIS documentation), over header through params, after byte
// stuffing (FF FF FD -> FF FF FD FD). Control-table addresses are the XL330 ones as remembered.
#pragma once
#include <stdint.h>

#include "drivers/half_duplex_uart.h"

namespace dxl {
constexpr uint8_t INST_READ = 0x02, INST_WRITE = 0x03, INST_SYNC_READ = 0x82, INST_SYNC_WRITE = 0x83;
constexpr uint16_t REG_OPERATING_MODE = 11;   // 5 = current-based position control
constexpr uint16_t REG_CURRENT_LIMIT = 38;    // EEPROM, torque must be off to write
constexpr uint16_t REG_TORQUE_ENABLE = 64;
constexpr uint16_t REG_GOAL_CURRENT = 102;    // mA (XL330: 1 mA per unit)
constexpr uint16_t REG_GOAL_POSITION = 116;   // 4 bytes
constexpr uint16_t REG_PRESENT_CURRENT = 126; // 2 bytes
constexpr uint16_t REG_PRESENT_POSITION = 132;
constexpr uint16_t REG_PRESENT_TEMPERATURE = 146;
constexpr int kStepsPerRev = 4096, kCentre = 2048;

uint16_t crc16(const uint8_t* p, size_t n, uint16_t crc = 0);

struct Status {
  bool ok = false;
  int32_t pos_steps = 0;
  int16_t current_mA = 0;
  int8_t temp_C = 0;
};

class Bus {
 public:
  explicit Bus(HalfDuplexUart& u) : u_(u) {}
  void write(uint8_t id, uint16_t reg, const uint8_t* data, uint8_t n);
  void write_u8(uint8_t id, uint16_t reg, uint8_t v) { write(id, reg, &v, 1); }
  void write_u16(uint8_t id, uint16_t reg, uint16_t v);
  void sync_goal(const uint8_t* ids, const int32_t* steps, int n);
  Status read_status(uint8_t id);  // present current .. present temperature (126..146)

 private:
  HalfDuplexUart& u_;
  void send(uint8_t id, uint8_t inst, const uint8_t* params, uint16_t n);
};
}  // namespace dxl
