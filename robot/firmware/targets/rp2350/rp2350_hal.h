// UNTESTED ON HARDWARE. risha::Hal for the RP2350 spine board (pin map in pin_map.h).
#pragma once
#include "drivers/bno085.h"
#include "drivers/ddsm_hub.h"
#include "drivers/dynamixel2.h"
#include "drivers/feetech_sts.h"
#include "drivers/half_duplex_uart.h"
#include "drivers/i2c_devices.h"
#include "risha/cliff_schedule.h"
#include "risha/hal.h"

class SpineHal : public risha::Hal {
 public:
  SpineHal() : sts_(bus_a_), dxl_(bus_b_) {}
  void init();
  uint32_t now_ms() override;
  bool body_present_pin() override;
  int read_identity_memory(uint8_t* buf, unsigned max) override;
  bool self_test() override;
  void read(risha::Inputs& in) override;
  void write(const risha::Outputs& out) override;

 private:
  HalfDuplexUart bus_a_, bus_b_;
  sts::Bus sts_;
  dxl::Bus dxl_;
  ddsm::Hub hub_;
  Bno085 imu_;
  dev::Ina226 ina_{nullptr, 0};
  dev::Mpr121 touch_{nullptr, 0};
  dev::CliffArray cliffs_{nullptr, 0, 0};
  dev::Pca9555 expander_{nullptr, 0};
  bool imu_ok_init_ = false;
  uint32_t tick_ = 0;
  risha::Outputs last_{};
  bool have_last_ = false;
  // last good readings (servo bus is read every other tick, i.e. at servo_bus_period_ms)
  bool servo_ok_[risha::kJoints] = {};
  int16_t servo_pos_[risha::kJoints] = {};
  int8_t servo_temp_[risha::kJoints] = {};
  int8_t servo_load_[risha::kJoints] = {};
  bool wheel_ok_[2] = {};
  int16_t wheel_mm_s_[2] = {};
  uint16_t batt_mV_ = 0;
  int16_t batt_mA_ = 0;
  uint16_t touch_bits_ = 0, expander_bits_ = 0;
  bool touch_ok_ = false, expander_ok_ = false;
  // cliff readings: six sensors on the 10 ms time base (risha::CliffSchedule), numbered per new range
  risha::CliffSchedule cliff_sched_;
  uint8_t cliff_mm_[risha::kCliffSensors] = {255, 255, 255, 255, 255, 255};
  bool cliff_ok_[risha::kCliffSensors] = {};
  uint16_t cliff_seq_[risha::kCliffSensors] = {};
};
