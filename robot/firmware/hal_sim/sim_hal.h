// Simulated hardware for the host build and the tests (PROTOCOL.md section 18).
// Ideal plant: a powered joint's measured position equals its commanded position, the wheels turn
// at exactly the commanded speed, torso pitch is the pitch for the hip angle plus pitch_err.
// Fault injection goes through SIM_INPUT (over the wire) or the inject_* members (tests).
#pragma once
#include <stdint.h>

#include "risha/cliff_schedule.h"
#include "risha/controller.h"
#include "risha/hal.h"

namespace risha {

class SimHal : public Hal, public SimSink {
 public:
  // body: "glide", "wade", "none" or "unknown" (bad checksum)
  explicit SimHal(const char* body = "glide", bool dev_jumper = false);

  // ---- Hal
  uint32_t now_ms() override { return t_ms_; }
  bool body_present_pin() override { return body_present_; }
  int read_identity_memory(uint8_t* buf, unsigned max) override;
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
  uint8_t cliff_mm[kCliffSensors] = {0, 0, 0, 0, 0, 0};  // 0 = the flat floor for the pose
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
  bool inject_cliff_silent[kCliffSensors] = {};
  bool inject_stall[kJoints] = {};      // servo at its cap and not following its target
  int16_t inject_temp_C[kJoints] = {-999, -999, -999, -999, -999, -999, -999, -999};  // per joint override
  bool brain_alive = true;              // the line (in addition to SIM_INPUT bit 10)
  // A press of the stop button shorter than a tick: the sense contact's edge is latched until the
  // next read, as the RP2350 HAL does with a GPIO edge interrupt (CHANGES D5e).
  void press_stop_briefly() { stop_latch_ = true; }
  void set_dev_jumper(bool on) { dev_jumper_ = on; }  // tests: fit or remove the jumper
  bool latch_stop_edges = true;         // tests: false imitates a HAL without the latch
  // Identity memory image (PROTOCOL.md 17.1), built from --body; tests may replace it.
  uint8_t id_image[32] = {};
  int id_len = 0;                       // -1: nothing answers
  // Depth sensor: frames with the cliff readings (every cliff_sample_period_ms); false = no sensor.
  bool depth_present = true;
  int16_t depth_zone_bias_mm = 0;       // added to every zone (a floor that is not where it should be)
  int16_t depth_bow_bias_mm = 0;        // added to the bow floor ranges (camera and cliff sensors disagree)
  // Plant faults added for the review fixes (review/mind P-02, P-04, P-08, P-11, P-14):
  float hip_rate_cdps = 0;              // hip servos follow their target at most this fast (0: ideal)
  float wheel_meas_scale = 1.0f;        // hub encoders report this share of the real speed (0: stuck)
  uint16_t reach_err_mm = 0;            // knock: distance between the seen surface and the pose's reach
  bool depth_frozen = false;            // the depth driver keeps handing over its last frame (no new seq)
  bool inject_cliff_stale[kCliffSensors] = {};  // a cliff sensor answers but gives no new reading
  // SIM_INPUT 2.1 (Q24): stalled (bit per joint) and cliff_stale (bit per cliff sensor) as last received;
  // they add to the inject_* members above, so a test's own injection is never undone by a SIM_INPUT.
  uint8_t sim_stalled = 0, sim_cliff_stale = 0;
  float yaw_cdeg = 0;                   // inertial yaw: integrated from the wheel speeds plus yaw_slip_cdps
  float yaw_slip_cdps = 0;              // tests: the body turns this fast although the wheels do not (slip)
  const CliffSchedule& cliff_schedule() const { return cliff_sched_; }
  int16_t n1_block_cdeg = 32767;        // N1 meets an obstacle here: it cannot go higher (no load at cap)

  // ---- optional battery and servo temperature models (off by default; SIM_INPUT then sets both).
  // Battery: 5.0 Ah pack (spec power.capacity_Ah), drained by the spine's load estimate plus
  // base_load_mA for the rest of the robot, charged at charge_mA while DOCK_POWER is set; voltage is a
  // rough straight line from 10.0 V empty to 12.6 V full. Servo temperature: each powered joint heats
  // at heat_C_per_s while its target moves and cools toward servo_temp_C with time constant cool_tau_s.
  bool plant_models = false;
  float base_load_mA = 1200.0f, charge_mA = 2000.0f, capacity_mAh = 5000.0f;
  float heat_C_per_s = 0.5f, cool_tau_s = 60.0f;
  float charge_mAh = -1.0f;              // set from battery_pct on first use
  float temp_model_C[kJoints] = {};

  // ---- plant state, readable by tests
  float pos_cdeg[kJoints] = {};
  float wheel_mm_s[2] = {};
  Outputs last_out;
  float travelled_mm = 0;
  float forward_mm = 0;                 // signed travel of the body centre (+ forward)
  // Revision C: wheel_mm_s is the hub rim speed the hub motors turn at; the tyre contact also rolls with the
  // swing arm (r x (hip rate + torso pitch rate)) unless the hub turns against it (the wheel hold). ground_mm_s
  // is the contact's speed along the floor; travelled_mm and forward_mm integrate it, hub_mm the hub rotation.
  float ground_mm_s[2] = {};
  float hub_mm = 0;

 private:
  uint32_t t_ms_ = 1000;
  uint32_t last_t_ = 0;
  bool first_ = true;
  float arm_hip_prev_ = 0, arm_pitch_prev_ = 0;
  bool arm_prev_ok_ = false;
  bool body_present_;
  uint8_t body_type_;
  uint8_t id_status_;
  bool dev_jumper_;
  int16_t prev_target_[kJoints] = {};
  bool stop_latch_ = false;
  uint16_t cliff_seq_[kCliffSensors] = {};
  CliffSchedule cliff_sched_;
  uint32_t depth_seq_ = 0;
  bool sampled_ = false;
  uint8_t cliff_reading_[kCliffSensors] = {};
  DepthFrame frame_;
  float hip_mean() const;
};

}  // namespace risha
