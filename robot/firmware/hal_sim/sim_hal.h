// Simulated hardware for the host build and the tests (PROTOCOL.md section 18).
// Ideal plant: a powered joint's measured position equals its commanded position, the wheels turn
// at exactly the commanded speed, torso pitch is the pitch for the hip angle plus pitch_err.
// Fault injection goes through SIM_INPUT (over the wire) or the inject_* members (tests).
#pragma once
#include <stdint.h>

#include "risha/controller.h"
#include "risha/hal.h"

namespace risha {

class SimHal : public Hal, public SimSink {
 public:
  // body: "glide", "wade", "none" or "unknown" (bad checksum)
  explicit SimHal(const char* body = "glide", bool dev_jumper = false);

  // ---- Hal
  uint32_t now_ms() override { return t_ms_; }
  void read_identity(Identity& id) override;
  bool self_test() override { return !inject_self_test_fail; }
  void read(Inputs& in) override;
  void write(const Outputs& out) override;
  // ---- SimSink
  void sim_input(const msg::SimInput& m) override;

  // ---- time (the caller advances it: real time in the host program, simulated in tests)
  void set_time(uint32_t t) { t_ms_ = t; }
  void advance(uint32_t ms) { t_ms_ += ms; }

  // ---- the current simulated inputs (as SIM_INPUT sets them)
  uint16_t sim_bits = 0;
  uint8_t cliff_mm[4] = {0, 0, 0, 0};
  uint16_t depth_floor_mm;
  uint16_t battery_mV;
  uint8_t battery_pct;
  int8_t servo_temp_C;
  int16_t pitch_err_cdeg = 0, roll_err_cdeg = 0;

  // ---- fault injection for tests
  bool inject_self_test_fail = false;
  bool inject_servo_silent[kJoints] = {};
  bool inject_wheel_silent[2] = {};
  bool inject_imu_silent = false;
  bool inject_cliff_silent[4] = {};
  bool inject_stall[kJoints] = {};      // servo at its cap and not following its target
  int16_t inject_temp_C[kJoints] = {-999, -999, -999, -999, -999, -999, -999, -999};  // per joint override
  bool brain_alive = true;              // the line (in addition to SIM_INPUT bit 10)

  // ---- plant state, readable by tests
  float pos_cdeg[kJoints] = {};
  float wheel_mm_s[2] = {};
  Outputs last_out;
  float travelled_mm = 0;

 private:
  uint32_t t_ms_ = 1000;
  uint32_t last_t_ = 0;
  bool first_ = true;
  bool body_present_;
  uint8_t body_type_;
  uint8_t id_status_;
  bool dev_jumper_;
  float hip_mean() const;
};

}  // namespace risha
