// UNTESTED ON HARDWARE. Small I2C devices of the spine and the keel:
//  INA226 battery monitor; MPR121 touch controller (back zone, two grips); TCA9548A multiplexer with
//  six single-zone time-of-flight cliff sensors (revision C: two side sensors on brackets) (VL6180X proposed: spec says only "single-zone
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
  // Six sensors (revision C): multiplexer channels 0 to 3 bow L, bow R, stern L, stern R; 4 and 5 side L,
  // side R. Ranges in mm (254 = 254 or more, 255 = no valid return); ok[i] false if the sensor did not answer;
  // seq[i] advances only when the sensor flagged a new range since the last read (stale-reading contract).
  void read(uint8_t mm[6], bool ok[6], uint16_t seq[6]);
};

struct Pca9555 {
  i2c_inst_t* i2c; uint8_t addr;
  bool read(uint16_t* bits);  // proposal: 0 bumper L, 1 bumper R, 2 hatch open, 3 wheel load gone
};

// Identity memory (PROTOCOL.md 17.1): reads up to max raw bytes from address 0. Returns the number
// read, or -1 if nothing answered. The core parses and checks them (CRC-32).
int read_identity_memory(i2c_inst_t* i2c, uint8_t addr, uint8_t* buf, unsigned max);

}  // namespace dev
