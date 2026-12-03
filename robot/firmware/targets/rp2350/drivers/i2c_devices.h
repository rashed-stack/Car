// UNTESTED ON HARDWARE. Small I2C devices of the spine and the keel:
//  INA226 battery monitor; MPR121 touch controller (back zone, two grips); TCA9548A multiplexer with
//  four single-zone time-of-flight cliff sensors (VL6180X proposed: spec says only "single-zone
//  time-of-flight"); PCA9555 GPIO expander in the undercarriage (bumpers, hatch switch, wheel-load
//  switches); 24C02-class identity memory with the byte layout proposed in SPEC_ISSUES.md.
//  The VL53L8CX depth sensor needs ST's ULD driver and a ~80 KB firmware upload, which are not in this
//  repository: depth_floor_mm() reports "not available", so the 0.35 m/s cap never applies on the
//  target until it is added (the safe direction).
#pragma once
#include <stdint.h>

#include "hardware/i2c.h"
#include "risha/hal.h"

namespace dev {

struct Ina226 {
  i2c_inst_t* i2c; uint8_t addr;
  float shunt_ohm = 0.005f;  // proposal: 5 mOhm shunt
  bool read(uint16_t* mV, int16_t* mA);
};

struct Mpr121 {
  i2c_inst_t* i2c; uint8_t addr;
  bool init();
  bool read(uint16_t* touched);  // bit per electrode: 0 back, 1 grip left, 2 grip right (proposal)
};

struct CliffArray {
  i2c_inst_t* i2c; uint8_t mux_addr, tof_addr;
  bool init();
  // Ranges in mm (254 = 254 or more, 255 = no valid return); ok[i] false if the sensor did not answer.
  void read(uint8_t mm[4], bool ok[4]);
};

struct Pca9555 {
  i2c_inst_t* i2c; uint8_t addr;
  bool read(uint16_t* bits);  // proposal: 0 bumper L, 1 bumper R, 2 hatch open, 3 wheel load gone
};

// Identity memory layout (proposal, PROTOCOL.md 17 leaves it open): 0-1 'R''B', 2 layout version (1),
// 3 body_type (enum body_type), 4 hardware revision, 5-12 serial, 13-14 CRC-16/CCITT-FALSE of 0-12,
// low byte first.
bool read_identity(i2c_inst_t* i2c, uint8_t addr, risha::Identity& id);

inline uint16_t depth_floor_mm() { return 65535; }

}  // namespace dev
