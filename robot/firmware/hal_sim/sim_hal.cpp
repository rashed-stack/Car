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
  // The identity memory image of section 17.1: 'R' 'B', layout 1, type, hw rev 1, serial 10..17,
  // CRC-32 of bytes 0..12 low byte first. "unknown" gets a wrong CRC (BAD_CHECKSUM).
  if (body_present_) {
    uint8_t* m = id_image;
    m[0] = lim::k_id_magic[0];
    m[1] = lim::k_id_magic[1];
    m[lim::k_id_offset_layout_version] = (uint8_t)lim::k_id_layout_version;
    m[lim::k_id_offset_body_type] = body_type_ == body_type::UNKNOWN ? body_type::GLIDE : body_type_;
    m[lim::k_id_offset_hw_rev] = 1;
    for (unsigned i = 0; i < lim::k_id_serial_len; ++i) m[lim::k_id_offset_serial + i] = (uint8_t)(0x10 + i);
    uint32_t crc = crc32(m, lim::k_id_offset_crc32, 0);
    if (body_type_ == body_type::UNKNOWN) crc ^= 0xFFu;
    for (int i = 0; i < 4; ++i) m[lim::k_id_offset_crc32 + i] = (uint8_t)(crc >> (8 * i));
    id_len = (int)lim::k_id_header_len;
  } else {
    id_len = -1;
  }
  for (unsigned j = 0; j < kCoreJoints; ++j) pos_cdeg[j] = lim::k_neck_rest_cdeg[j];
  pos_cdeg[6] = pos_cdeg[7] = (float)lim::k_hip_sit_cdeg;
}

int SimHal::read_identity_memory(uint8_t* buf, unsigned max) {
  if (id_len < 0) return -1;
  unsigned n = (unsigned)id_len < max ? (unsigned)id_len : max;
  for (unsigned i = 0; i < n; ++i) buf[i] = id_image[i];
  return (int)n;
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
    const bool stalled = inject_stall[j] || (sim_stalled & (1u << j));
    if (powered && last_out.torque_on[j] && !stalled) {
      float tgt = last_out.target_cdeg[j];
      if (j == 0 && tgt > n1_block_cdeg) tgt = n1_block_cdeg;
      if (j >= 6 && hip_rate_cdps > 0) {  // a hip servo that cannot keep up
        float step = hip_rate_cdps * dt, d = tgt - pos_cdeg[j];
        pos_cdeg[j] += d > step ? step : (d < -step ? -step : d);
      } else {
        pos_cdeg[j] = tgt;
      }
    }
  }
  bool won = glide && last_out.motor_enable && last_out.wheel_torque_on && !(sim_bits & (1u << sim_inputs::WHEEL_LOAD_GONE));
  for (int i = 0; i < 2; ++i) wheel_mm_s[i] = won ? last_out.wheel_mm_s[i] : 0.0f;
  // Revision C (spec posture.wheel_hold, audit A1): the drive wheels sit on the swing arms, so a hip move or a
  // torso pitch change rolls the tyres along the floor unless the hub turns against it. Ground speed of the
  // tyre contact = hub rim speed + r x (hip rate + torso pitch rate). The wheel hold sets the hub to minus that
  // second term, so the contact stays put; with the hub at rest the tyres roll with the arm.
  float arm_mm_s = 0;
  {
    const float hip_now = glide ? 0.5f * (pos_cdeg[6] + pos_cdeg[7]) : 0.0f;
    const float pitch_now = glide ? (float)interp3(hip_now, lim::k_body_pitch_sit_cdeg, lim::k_body_pitch_stand_cdeg,
                                                   lim::k_body_pitch_tall_cdeg) : 0.0f;
    if (glide && arm_prev_ok_ && dt > 0)
      arm_mm_s = (float)lim::k_wheel_radius_um / 1000.0f * ((hip_now - arm_hip_prev_) + (pitch_now - arm_pitch_prev_)) / dt *
                 3.14159265f / 18000.0f;
    arm_hip_prev_ = hip_now;
    arm_pitch_prev_ = pitch_now;
    arm_prev_ok_ = glide;
  }
  for (int i = 0; i < 2; ++i) ground_mm_s[i] = wheel_mm_s[i] + arm_mm_s;
  hub_mm += 0.5f * fabsf(wheel_mm_s[0] + wheel_mm_s[1]) * dt;
  travelled_mm += 0.5f * fabsf(ground_mm_s[0] + ground_mm_s[1]) * dt;
  forward_mm += 0.5f * (ground_mm_s[0] + ground_mm_s[1]) * dt;
  // inertial yaw (left turn positive): (right - left) / track, in centidegrees, plus any slip
  yaw_cdeg += dt * ((wheel_mm_s[1] - wheel_mm_s[0]) * 1000.0f / (float)lim::k_track_um * 18000.0f / 3.14159265f + yaw_slip_cdps);

  const bool servo_bus_silent = sim_bits & (1u << sim_inputs::SERVO_BUS_SILENT);
  for (unsigned j = 0; j < kJoints; ++j) {
    bool exists = j < kCoreJoints || glide;
    bool powered = j < 2 ? last_out.neck_rail : (j < 6 ? last_out.small_servo_rail : last_out.motor_enable);
    in.servo_ok[j] = exists && powered && !servo_bus_silent && !inject_servo_silent[j];
    in.servo_pos_cdeg[j] = (int16_t)lroundf(pos_cdeg[j]);
    int t = inject_temp_C[j] > -999 ? inject_temp_C[j] : servo_temp_C;
    in.servo_temp_C[j] = (int8_t)t;
    in.servo_load_pct[j] = (inject_stall[j] || (sim_stalled & (1u << j))) ? 100 : 10;
  }
  const bool wheel_silent = sim_bits & (1u << sim_inputs::WHEEL_BUS_SILENT);
  for (int i = 0; i < 2; ++i) {
    in.wheel_ok[i] = glide && last_out.motor_enable && !wheel_silent && !inject_wheel_silent[i];
    in.wheel_mm_s[i] = (int16_t)lroundf(wheel_mm_s[i] * wheel_meas_scale);
  }
  float hip = hip_mean();
  in.imu_ok = !inject_imu_silent;
  in.pitch_cdeg = (int16_t)(interp3(hip, lim::k_body_pitch_sit_cdeg, lim::k_body_pitch_stand_cdeg, lim::k_body_pitch_tall_cdeg) +
                            pitch_err_cdeg);
  in.roll_cdeg = roll_err_cdeg;
  in.yaw_cdeg = (int32_t)lroundf(yaw_cdeg);
  in.accel_mg = (sim_bits & (1u << sim_inputs::LOW_ACCELERATION)) ? 0 : 1000;
  // Six cliff sensors and the depth frames, read on the 10 ms time base (revision C, cliff_schedule.h):
  // a reading on the first tick at or after each mark; the marks never move, so a late tick skips none.
  // In between, the last reading stays.
  const bool sample = cliff_sched_.due(t_ms_);
  for (unsigned s = 0; s < kCliffSensors; ++s) {
    in.cliff_ok[s] = glide && !inject_cliff_silent[s];
    const bool stale = inject_cliff_stale[s] || (sim_cliff_stale & (1u << s));
    if (sample && in.cliff_ok[s] && !stale) {
      if (cliff_mm[s] == 0) {
        // the flat floor for the pose: the bow and stern rows from the trigger less the drop, the side
        // row from its expected-floor row (rules.cliff_floor_side_dmm)
        int32_t flat;
        if (s >= 4) {
          const int32_t* f = lim::rules::cliff_floor_side_dmm;
          flat = (int32_t)lroundf((float)interp3(hip, f[0], f[1], f[2]) / 10.0f);
        } else {
          const int32_t* t = &lim::k_cliff_trigger_dmm[(s < 2 ? 0 : 1) * 3];
          int32_t trig = interp3(hip, t[0], t[1], t[2]);
          flat = (int32_t)lroundf((float)trig / 10.0f) - lim::k_cliff_drop_mm;
        }
        cliff_reading_[s] = (uint8_t)(flat < 1 ? 1 : flat);
      } else {
        cliff_reading_[s] = cliff_mm[s];
      }
      ++cliff_seq_[s];
    }
    in.cliff_mm[s] = cliff_reading_[s];
    in.cliff_seq[s] = cliff_seq_[s];
  }
  if (sample && glide && depth_present && !depth_frozen) {
    // A frame whose zones look 50, 100, ... 300 mm ahead and then at depth_floor_mm: every zone reads
    // the range a flat floor gives (plus depth_zone_bias_mm) out to depth_floor_mm, and no return
    // beyond it. 65535 = no floor seen. The bow zones read what the bow cliff sensors read.
    DepthFrame& f = frame_;
    f = DepthFrame();
    f.seq = ++depth_seq_;
    f.age_ms = 0;
    const uint16_t D = depth_floor_mm;
    unsigned z = 0;
    for (uint16_t ahead = 50; ahead <= 300 && z < kDepthZones; ahead = (uint16_t)(ahead + 50)) {
      if (D == 65535 || ahead > D) break;
      f.zone_ahead_mm[z] = ahead;
      f.zone_expected_mm[z] = (uint16_t)(200 + ahead);  // slant range of an imagined mounting
      f.zone_mm[z] = (uint16_t)(f.zone_expected_mm[z] + depth_zone_bias_mm);
      ++z;
    }
    if (D != 65535 && D > 300 && z < kDepthZones) {
      f.zone_ahead_mm[z] = D;
      f.zone_expected_mm[z] = (uint16_t)(D > 60000 ? 60000 : 200 + D);
      f.zone_mm[z] = (uint16_t)(f.zone_expected_mm[z] + depth_zone_bias_mm);
      ++z;
    }
    f.nzones = (uint8_t)z;
    f.bow_floor_mm[0] = (uint16_t)(cliff_reading_[0] + depth_bow_bias_mm);
    f.bow_floor_mm[1] = (uint16_t)(cliff_reading_[1] + depth_bow_bias_mm);
    f.surface_ahead_mm = D;  // the host build does not model the reach (18, 4a)
    f.surface_reach_err_mm = D == 65535 ? 65535 : reach_err_mm;  // reach error modelled (P-11)
  }
  if (!depth_present || !glide) frame_ = DepthFrame();
  in.depth = frame_;
  sampled_ = true;
  in.bumper[0] = sim_bits & (1u << sim_inputs::BUMPER_LEFT);
  in.bumper[1] = sim_bits & (1u << sim_inputs::BUMPER_RIGHT);
  in.touch_back = sim_bits & (1u << sim_inputs::TOUCH_BACK);
  in.grip[0] = sim_bits & (1u << sim_inputs::GRIP_LEFT);
  in.grip[1] = sim_bits & (1u << sim_inputs::GRIP_RIGHT);
  in.hatch_open = sim_bits & (1u << sim_inputs::HATCH_OPEN);
  in.stop_button = (sim_bits & (1u << sim_inputs::STOP_BUTTON)) || (latch_stop_edges && stop_latch_);
  stop_latch_ = false;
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
  for (unsigned i = 0; i < kCliffSensors; ++i) cliff_mm[i] = m.cliff_mm[i];
  sim_stalled = m.stalled;
  sim_cliff_stale = m.cliff_stale;
  depth_floor_mm = m.depth_floor_mm;
  battery_mV = m.battery_mV;
  battery_pct = m.battery_pct;
  servo_temp_C = m.servo_temp_C;
  pitch_err_cdeg = m.pitch_err_cdeg;
  roll_err_cdeg = m.roll_err_cdeg;
}

}  // namespace risha
