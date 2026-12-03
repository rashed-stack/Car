#include "sim_hal.h"

#include <math.h>
#include <string.h>

namespace risha {

using namespace msg;

namespace {
int32_t interp3(float hip, int32_t vs, int32_t vst, int32_t vt) {
  const float a = (float)lim::k_hip_sit_cdeg, b = (float)lim::k_hip_stand_cdeg, c = (float)lim::k_hip_tall_cdeg;
  if (hip <= a) return vs;
  if (hip >= c) return vt;
  if (hip <= b) return (int32_t)lroundf((float)vs + ((float)vst - (float)vs) * (hip - a) / (b - a));
  return (int32_t)lroundf((float)vst + ((float)vt - (float)vst) * (hip - b) / (c - b));
}
}  // namespace

SimHal::SimHal(const char* body, bool dev_jumper) : dev_jumper_(dev_jumper) {
  depth_floor_mm = (uint16_t)kSimDefaultDepthFloorMm;
  battery_mV = (uint16_t)kSimDefaultBatteryMv;
  battery_pct = (uint8_t)kSimDefaultBatteryPct;
  servo_temp_C = (int8_t)kSimDefaultServoTempC;
  body_present_ = true;
  id_status_ = identity_status::OK;
  if (!strcmp(body, "wade")) {
    body_type_ = body_type::WADE;
  } else if (!strcmp(body, "none")) {
    body_type_ = body_type::NONE;
    body_present_ = false;
    id_status_ = identity_status::NOT_PRESENT;
  } else if (!strcmp(body, "unknown")) {
    body_type_ = body_type::UNKNOWN;
    id_status_ = identity_status::BAD_CHECKSUM;
  } else {
    body_type_ = body_type::GLIDE;
  }
  for (unsigned j = 0; j < kCoreJoints; ++j) pos_cdeg[j] = lim::k_neck_rest_cdeg[j];
  pos_cdeg[6] = pos_cdeg[7] = (float)lim::k_hip_sit_cdeg;
}

void SimHal::read_identity(Identity& id) {
  id.present = body_present_;
  id.status = id_status_;
  id.body_type = body_type_;
  id.hw_rev = id_status_ == identity_status::OK ? 1 : 0;
  for (int i = 0; i < 8; ++i) id.serial[i] = id_status_ == identity_status::OK ? (uint8_t)(0x10 + i) : 0;
}

float SimHal::hip_mean() const {
  if (body_type_ != body_type::GLIDE || !last_out.motor_enable) return (float)lim::k_hip_sit_cdeg;
  return 0.5f * (pos_cdeg[6] + pos_cdeg[7]);
}

void SimHal::write(const Outputs& out) { last_out = out; }

void SimHal::read(Inputs& in) {
  float dt = 0;
  if (!first_) dt = (float)(t_ms_ - last_t_) / 1000.0f;
  first_ = false;
  last_t_ = t_ms_;
  const bool glide = body_type_ == body_type::GLIDE;
  // plant: joints follow their targets while powered (ideal)
  for (unsigned j = 0; j < kJoints; ++j) {
    bool powered = j < 2 ? last_out.neck_rail : (j < 6 ? last_out.small_servo_rail : last_out.motor_enable);
    if (powered && last_out.torque_on[j] && !inject_stall[j]) pos_cdeg[j] = last_out.target_cdeg[j];
  }
  bool won = glide && last_out.motor_enable && last_out.wheel_torque_on && !(sim_bits & (1u << sim_inputs::WHEEL_LOAD_GONE));
  for (int i = 0; i < 2; ++i) wheel_mm_s[i] = won ? last_out.wheel_mm_s[i] : 0.0f;
  travelled_mm += 0.5f * fabsf(wheel_mm_s[0] + wheel_mm_s[1]) * dt;

  const bool servo_bus_silent = sim_bits & (1u << sim_inputs::SERVO_BUS_SILENT);
  for (unsigned j = 0; j < kJoints; ++j) {
    bool exists = j < kCoreJoints || glide;
    bool powered = j < 2 ? last_out.neck_rail : (j < 6 ? last_out.small_servo_rail : last_out.motor_enable);
    in.servo_ok[j] = exists && powered && !servo_bus_silent && !inject_servo_silent[j];
    in.servo_pos_cdeg[j] = (int16_t)lroundf(pos_cdeg[j]);
    int t = inject_temp_C[j] > -999 ? inject_temp_C[j] : servo_temp_C;
    in.servo_temp_C[j] = (int8_t)t;
    in.servo_load_pct[j] = inject_stall[j] ? 100 : 10;
  }
  const bool wheel_silent = sim_bits & (1u << sim_inputs::WHEEL_BUS_SILENT);
  for (int i = 0; i < 2; ++i) {
    in.wheel_ok[i] = glide && last_out.motor_enable && !wheel_silent && !inject_wheel_silent[i];
    in.wheel_mm_s[i] = (int16_t)lroundf(wheel_mm_s[i]);
  }
  float hip = hip_mean();
  in.imu_ok = !inject_imu_silent;
  in.pitch_cdeg = (int16_t)(interp3(hip, lim::k_body_pitch_sit_cdeg, lim::k_body_pitch_stand_cdeg, lim::k_body_pitch_tall_cdeg) +
                            pitch_err_cdeg);
  in.roll_cdeg = roll_err_cdeg;
  in.accel_mg = (sim_bits & (1u << sim_inputs::LOW_ACCELERATION)) ? 0 : 1000;
  for (int s = 0; s < 4; ++s) {
    int row = s < 2 ? 0 : 1;
    in.cliff_ok[s] = glide && !inject_cliff_silent[s];
    if (cliff_mm[s] == 0) {
      const int32_t* t = &lim::k_cliff_trigger_dmm[row * 3];
      int32_t trig = interp3(hip, t[0], t[1], t[2]);
      int32_t flat = (int32_t)lroundf((float)trig / 10.0f) - lim::k_cliff_drop_mm;
      in.cliff_mm[s] = (uint8_t)(flat < 1 ? 1 : flat);
    } else {
      in.cliff_mm[s] = cliff_mm[s];
    }
  }
  in.depth_floor_mm = depth_floor_mm;
  in.bumper[0] = sim_bits & (1u << sim_inputs::BUMPER_LEFT);
  in.bumper[1] = sim_bits & (1u << sim_inputs::BUMPER_RIGHT);
  in.touch_back = sim_bits & (1u << sim_inputs::TOUCH_BACK);
  in.grip[0] = sim_bits & (1u << sim_inputs::GRIP_LEFT);
  in.grip[1] = sim_bits & (1u << sim_inputs::GRIP_RIGHT);
  in.hatch_open = sim_bits & (1u << sim_inputs::HATCH_OPEN);
  in.stop_button = sim_bits & (1u << sim_inputs::STOP_BUTTON);
  in.dock_power = sim_bits & (1u << sim_inputs::DOCK_POWER);
  in.charging = in.dock_power;
  in.wheel_load_gone = sim_bits & (1u << sim_inputs::WHEEL_LOAD_GONE);
  in.brain_alive = brain_alive && !(sim_bits & (1u << sim_inputs::BRAIN_ALIVE_LOW));
  in.body_present = body_present_ && !(sim_bits & (1u << sim_inputs::BODY_REMOVED));
  in.dev_jumper = dev_jumper_;
  // simple load model: 150 mA idle plus 4 mA per mm/s of wheel speed and 300 mA with the hips powered
  in.battery_mA = (int16_t)(150 + (last_out.motor_enable ? 300 : 0) + 4.0f * (fabsf(wheel_mm_s[0]) + fabsf(wheel_mm_s[1])));
  if (plant_models) {
    if (charge_mAh < 0) {
      charge_mAh = capacity_mAh * battery_pct / 100.0f;
      for (unsigned j = 0; j < kJoints; ++j) temp_model_C[j] = servo_temp_C;
    }
    float draw = base_load_mA + in.battery_mA - (in.dock_power ? charge_mA : 0.0f);
    charge_mAh -= draw * dt / 3600.0f;
    if (charge_mAh < 0) charge_mAh = 0;
    if (charge_mAh > capacity_mAh) charge_mAh = capacity_mAh;
    float frac = charge_mAh / capacity_mAh;
    battery_pct = (uint8_t)lroundf(100.0f * frac);
    battery_mV = (uint16_t)lroundf(10000.0f + 2600.0f * frac);
    for (unsigned j = 0; j < kJoints; ++j) {
      bool moving = last_out.torque_on[j] && last_out.target_cdeg[j] != prev_target_[j];
      temp_model_C[j] += dt * ((moving ? heat_C_per_s : 0.0f) - (temp_model_C[j] - servo_temp_C) / cool_tau_s);
      prev_target_[j] = last_out.target_cdeg[j];
      if (inject_temp_C[j] <= -999) in.servo_temp_C[j] = (int8_t)lroundf(temp_model_C[j]);
    }
  }
  in.battery_mV = battery_mV;
  in.battery_pct = battery_pct;
  in.pack_temp_C = 25;
}

void SimHal::sim_input(const SimInput& m) {
  sim_bits = m.inputs;
  for (int i = 0; i < 4; ++i) cliff_mm[i] = m.cliff_mm[i];
  depth_floor_mm = m.depth_floor_mm;
  battery_mV = m.battery_mV;
  battery_pct = m.battery_pct;
  servo_temp_C = m.servo_temp_C;
  pitch_err_cdeg = m.pitch_err_cdeg;
  roll_err_cdeg = m.roll_err_cdeg;
}

}  // namespace risha
