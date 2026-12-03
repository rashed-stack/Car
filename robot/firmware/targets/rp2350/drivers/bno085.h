// UNTESTED ON HARDWARE. BNO085 inertial sensor over I2C (SHTP transport, SH-2 reports), minimal:
// enables the Game Rotation Vector (0x08) and the Accelerometer (0x01) at 100 Hz and reads them.
// Report layouts are from the SH-2 reference manual as remembered (Q14 quaternion, Q8 m/s2).
// The production part (BMI088 class) would need its own driver.
#pragma once
#include <stdint.h>

#include "hardware/i2c.h"

class Bno085 {
 public:
  bool init(i2c_inst_t* i2c, uint8_t addr);
  // Drains pending packets. Returns true if at least one report arrived since the last call.
  bool poll();
  int16_t pitch_cdeg = 0;   // positive chest up (about the robot's y axis, mounting assumed level)
  int16_t roll_cdeg = 0;    // positive left side up
  uint16_t accel_mg = 1000;
  uint32_t last_ok_us = 0;

 private:
  i2c_inst_t* i2c_ = nullptr;
  uint8_t addr_ = 0;
  uint8_t seq_[6] = {};
  bool set_feature(uint8_t report, uint32_t interval_us);
  void parse(const uint8_t* p, int n);
};
