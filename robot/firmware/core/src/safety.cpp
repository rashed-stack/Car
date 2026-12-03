// Safety monitor: boot, reflex rows R4 to R23, faults and their clearing, inhibit bits, posture
// and the state table of PROTOCOL.md section 12.
#include "risha/controller.h"

namespace risha {

using namespace msg;

namespace {
inline bool expired(uint32_t now, uint32_t end) { return (int32_t)(now - end) >= 0; }
constexpr uint16_t B(unsigned b) { return (uint16_t)(1u << b); }
constexpr int HL = 6, HR = 7;
inline int32_t iabs(int32_t v) { return v < 0 ? -v : v; }
// Linear interpolation over the three named hip poses, held at the ends.
int32_t interp3(float hip, int32_t vs, int32_t vst, int32_t vt) {
  const float a = (float)lim::k_hip_sit_cdeg, b = (float)lim::k_hip_stand_cdeg, c = (float)lim::k_hip_tall_cdeg;
  if (hip <= a) return vs;
  if (hip >= c) return vt;
  if (hip <= b) return (int32_t)((float)vs + ((float)vst - (float)vs) * (hip - a) / (b - a));
  return (int32_t)((float)vst + ((float)vt - (float)vst) * (hip - b) / (c - b));
}
}  // namespace

void Controller::boot_step() {
  if (boot_done_) return;
  if (now_ - boot_t_ >= cfg_.boot_settle_ms || now_ - boot_t_ >= (uint32_t)lim::k_boot_max_ms) {
    boot_done_ = true;
    // T4 from BOOT: core servo rails on, joints hold where they are.
    rails_cmd_ = true;
    for (int j = 0; j < (int)kJoints; ++j) {
      cmd_[j] = in_.servo_pos_cdeg[j];
      if (j >= 6) cmd_[j] = (float)lim::k_hip_sit_cdeg;
      has_cmd_[j] = true;
      seg_to_[j] = cmd_[j];
    }
    last_hw_motion_ = now_;
  }
}

float Controller::hip_mean() const {
  if (id_.body_type != body_type::GLIDE || !out_.motor_enable) return (float)lim::k_hip_sit_cdeg;
  if (in_.servo_ok[HL] && in_.servo_ok[HR]) return 0.5f * ((float)in_.servo_pos_cdeg[HL] + (float)in_.servo_pos_cdeg[HR]);
  return 0.5f * (cmd_[HL] + cmd_[HR]);
}

bool Controller::standing() const {
  return id_.body_type == body_type::GLIDE && out_.motor_enable && posture_ != posture::SIT && posture_ != posture::TUCK;
}

int32_t Controller::cliff_trigger_dmm(int row) const {
  const int32_t* t = &lim::k_cliff_trigger_dmm[row * 3];
  switch (posture_) {
    case posture::SIT: case posture::TUCK: return t[0];
    case posture::STAND: return t[1];
    case posture::TALL: return t[2];
    default: return interp3(hip_mean(), t[0], t[1], t[2]);
  }
}

int32_t Controller::pitch_reference() const {
  switch (posture_) {
    case posture::SIT: case posture::TUCK: return lim::k_body_pitch_sit_cdeg;
    case posture::STAND: return lim::k_body_pitch_stand_cdeg;
    case posture::TALL: return lim::k_body_pitch_tall_cdeg;
    default: return interp3(hip_mean(), lim::k_body_pitch_sit_cdeg, lim::k_body_pitch_stand_cdeg, lim::k_body_pitch_tall_cdeg);
  }
}

uint8_t Controller::battery_step() const {
  if (faults_ & B(faults::BATTERY_CRITICAL)) return battery_step::CRITICAL;
  return battery_low_ ? battery_step::LOW : battery_step::NORMAL;
}

void Controller::raise_fault(unsigned bit, int joint) {
  if (faults_ & B(bit)) return;
  faults_ |= B(bit);
  last_fault_ = (uint8_t)bit;
  uint8_t why = bit == faults::STOP_BUTTON ? reason::ESTOP : reason::FAULT;
  uint8_t stopped = abort(0xFF, why, true);
  event(event::FAULT_RAISED, why, stopped, 0, 0, (int32_t)bit, joint);
  if (bit == faults::STOP_BUTTON || bit == faults::BATTERY_CRITICAL || bit == faults::BODY_CHANGED) {
    me_cmd_ = false;  // outputs off; no sit is possible
    sit_.running = sit_.pending = false;
    if (bit != faults::BODY_CHANGED) {
      rails_cmd_ = false;
      neck_rest_ = neck_rest_pending_ = false;
      for (int j = 0; j < (int)kJoints; ++j) seg_active_[j] = false;
    }
  } else {
    start_reflex_sit(false, 0);
  }
}

void Controller::restore_power_after_fault() {
  // Core rails on, servo caps rewritten (every tick), joints hold where they are, posture SIT.
  rails_cmd_ = true;
  for (int j = 0; j < 6; ++j) {
    cmd_[j] = in_.servo_pos_cdeg[j];
    seg_active_[j] = false;
    seg_to_[j] = cmd_[j];
  }
  cmd_[HL] = cmd_[HR] = (float)lim::k_hip_sit_cdeg;
  seg_active_[HL] = seg_active_[HR] = false;
  me_cmd_ = false;
}

void Controller::clear_faults(uint16_t named, uint16_t* still) {
  uint16_t cleared = 0;
  const bool glide = id_.body_type == body_type::GLIDE;
  for (unsigned bit = 0; bit < 11; ++bit) {
    if (!(named & B(bit)) || !(faults_ & B(bit))) continue;
    bool ok = false;
    switch (bit) {
      case faults::STOP_BUTTON: ok = !in_.stop_button; break;
      case faults::SERVO_OVERTEMP: {
        ok = true;
        for (unsigned j = 0; j < kJoints; ++j) {
          if (j >= 6 && !glide) continue;
          int limit = lim::kJoints[j].temp_slow_C - lim::k_thermal_hysteresis_C;
          if (in_.servo_ok[j] && in_.servo_temp_C[j] >= limit) ok = false;
        }
        break;
      }
      case faults::SERVO_STALL: ok = true; break;
      case faults::SERVO_BUS: {
        ok = true;
        for (unsigned j = 0; j < kJoints; ++j) {
          bool should = j < 6 ? out_.neck_rail : (glide && out_.motor_enable);
          if (should && !in_.servo_ok[j]) ok = false;
        }
        break;
      }
      case faults::WHEEL_BUS: ok = !out_.motor_enable || (in_.wheel_ok[0] && in_.wheel_ok[1]); break;
      case faults::IMU: ok = in_.imu_ok; break;
      case faults::CLIFF_SENSOR: ok = !glide || (in_.cliff_ok[0] && in_.cliff_ok[1] && in_.cliff_ok[2] && in_.cliff_ok[3]); break;
      case faults::BATTERY_CRITICAL:
        ok = in_.battery_mV > (uint16_t)lim::k_battery_sit_mV || in_.dock_power;
        break;
      default: ok = false; break;  // BODY_CHANGED, SELF_TEST, INTERNAL: never
    }
    if (ok) cleared |= B(bit);
  }
  if (cleared) {
    faults_ = (uint16_t)(faults_ & ~cleared);
    if (cleared & (B(faults::SERVO_STALL) | B(faults::SERVO_OVERTEMP))) {
      for (unsigned j = 0; j < kJoints; ++j)
        if (limp_[j]) {
          limp_[j] = false;
          cmd_[j] = in_.servo_pos_cdeg[j];  // the joint then holds where it is
          seg_active_[j] = false;
        }
      fault_joints_ = 0;
    }
    if ((cleared & (B(faults::STOP_BUTTON) | B(faults::BATTERY_CRITICAL))) &&
        !(faults_ & (B(faults::STOP_BUTTON) | B(faults::BATTERY_CRITICAL))))
      restore_power_after_fault();
    for (auto& s : silent_) s = false;
    event(event::FAULT_CLEARED, reason::NONE, 0, 0, 0, cleared, 0);
  }
  *still = (uint16_t)(named & faults_);
}

void Controller::safety_step() {
  tick_reason_ = reason::NONE;
  const bool glide = id_.body_type == body_type::GLIDE;
  const uint8_t prev_thermal = thermal_step_;
  // Deferred SELF_TEST fault from begin(): latched at boot, report it once.
  // R21: stop button
  if (in_.stop_button) raise_fault(faults::STOP_BUTTON, -1);
  // BODY_CHANGED
  if (in_.body_present != body_present_boot_) raise_fault(faults::BODY_CHANGED, -1);
  // R23: silent devices. Index: 0-7 servos, 8-9 wheels, 10 IMU, 11-14 cliff sensors.
  for (unsigned k = 0; k < 15; ++k) {
    bool should, ok;
    if (k < 8) {
      if (k < 6) should = out_.neck_rail && now_ - rail_on_since_ > 500;
      else should = glide && out_.motor_enable && now_ - me_on_since_ > 500;
      ok = in_.servo_ok[k];
    } else if (k < 10) {
      should = glide && out_.motor_enable && now_ - me_on_since_ > 500;
      ok = in_.wheel_ok[k - 8];
    } else if (k == 10) {
      should = true;
      ok = in_.imu_ok;
    } else {
      should = glide;
      ok = in_.cliff_ok[k - 11];
    }
    if (!should || ok) { silent_[k] = false; continue; }
    if (!silent_[k]) { silent_[k] = true; silent_since_[k] = now_; }
    if (now_ - silent_since_[k] >= (uint32_t)lim::k_servo_silent_fault_ms) {
      if (k < 8) raise_fault(faults::SERVO_BUS, (int)k);
      else if (k < 10) raise_fault(faults::WHEEL_BUS, -1);
      else if (k == 10) raise_fault(faults::IMU, -1);
      else raise_fault(faults::CLIFF_SENSOR, -1);
    }
  }
  // R4: stall
  for (unsigned j = 0; j < kJoints; ++j) {
    bool on = out_.torque_on[j] && in_.servo_ok[j];
    bool at_cap = on && (in_.servo_load_pct[j] >= 100 || in_.servo_load_pct[j] <= -100);
    if (!at_cap) { stall_track_[j] = false; continue; }
    if (!stall_track_[j] || iabs(in_.servo_pos_cdeg[j] - stall_ref_[j]) >= 50) {
      stall_track_[j] = true;
      stall_since_[j] = now_;
      stall_ref_[j] = in_.servo_pos_cdeg[j];
    } else if (now_ - stall_since_[j] >= lim::kJoints[j].stall_ms) {
      limp_[j] = true;
      fault_joints_ |= (uint8_t)(1u << j);
      stall_track_[j] = false;
      raise_fault(faults::SERVO_STALL, (int)j);
    }
  }
  // R19: battery critical
  {
    bool c = in_.battery_mV <= (uint16_t)lim::k_battery_rails_off_mV;
    if (c && !batt_crit_cond_) batt_crit_since_ = now_;
    batt_crit_cond_ = c;
    if (c && now_ - batt_crit_since_ >= (uint32_t)lim::k_battery_persist_ms) raise_fault(faults::BATTERY_CRITICAL, -1);
  }
  // R14: held (pick-up, free fall, wheel load gone while standing, grip)
  {
    bool la = in_.imu_ok && in_.accel_mg < (uint16_t)lim::k_pickup_accel_mg;
    if (la && !lowacc_) lowacc_since_ = now_;
    lowacc_ = la;
    uint8_t cause = 0;
    if (la && now_ - lowacc_since_ >= (uint32_t)lim::k_pickup_persist_ms) cause |= (uint8_t)B(held_cause::LOW_ACCELERATION);
    if (in_.wheel_load_gone && standing()) cause |= (uint8_t)B(held_cause::WHEEL_LOAD_GONE);
    if (in_.grip[0]) cause |= (uint8_t)B(held_cause::GRIP_LEFT);
    if (in_.grip[1]) cause |= (uint8_t)B(held_cause::GRIP_RIGHT);
    bool any_cond = la || cause;
    if (cause && !held_) {
      held_ = true;
      held_clearing_ = false;
      uint8_t stopped = abort(0xFF, reason::HELD, true);
      if (sit_.running) { sit_.running = false; sit_.pending = true; }
      reflex(reason::HELD, stopped, cause, 0);
    } else if (held_) {
      if (any_cond) {
        held_clearing_ = false;
      } else {
        if (!held_clearing_) { held_clearing_ = true; held_clear_since_ = now_; }
        if (now_ - held_clear_since_ >= (uint32_t)lim::k_held_clear_ms) {
          held_ = false;
          held_clearing_ = false;
          for (unsigned j = 0; j < kJoints; ++j) {  // joints hold where they are
            if (j < 6 || out_.motor_enable) cmd_[j] = in_.servo_pos_cdeg[j];
            seg_active_[j] = false;
          }
        }
      }
    }
  }
  // R10, R11: cliffs (GLIDE only)
  if (glide) {
    uint8_t rows = 0, flagged = 0;
    bool no_reading = false;
    int largest = 0;
    for (int s = 0; s < 4; ++s) {
      int row = s < 2 ? 0 : 1;
      bool nr = !in_.cliff_ok[s] ? false : in_.cliff_mm[s] == 255;
      bool over = in_.cliff_ok[s] && in_.cliff_mm[s] != 255 && (int32_t)in_.cliff_mm[s] * 10 > cliff_trigger_dmm(row);
      bool c = nr || over;
      if (c && !cliff_cond_[s]) cliff_since_[s] = now_;
      cliff_cond_[s] = c;
      if (c && now_ - cliff_since_[s] >= (uint32_t)lim::k_cliff_persist_ms) {
        flagged |= (uint8_t)(1u << s);
        if (nr) no_reading = true;
        if (in_.cliff_mm[s] != 255 && in_.cliff_mm[s] > largest) largest = in_.cliff_mm[s];
        rows |= (uint8_t)(1u << row);
      }
    }
    uint8_t keep = 0;  // a row bit stays until both sensors of the row read under the trigger
    if ((cliff_row_bits_ & 1) && (cliff_cond_[0] || cliff_cond_[1])) keep |= 1;
    if ((cliff_row_bits_ & 2) && (cliff_cond_[2] || cliff_cond_[3])) keep |= 2;
    uint8_t now_rows = (uint8_t)(rows | keep);
    uint8_t rising = (uint8_t)(now_rows & ~cliff_row_bits_);
    cliff_row_bits_ = now_rows;
    if (rising && posture_ != posture::SIT && posture_ != posture::TUCK) {
      uint8_t why = no_reading ? reason::NO_FLOOR : reason::CLIFF;
      // Back-off only if the wheels were moving toward the row that triggered, and not both rows.
      int dir = 0;
      if (now_rows != 3) {
        if ((rising & 1) && v_c_ > 0) dir = -1;
        if ((rising & 2) && v_c_ < 0) dir = +1;
      }
      uint8_t stopped = abort(kResHips | kResWheels, why, true);
      start_reflex_sit(dir != 0, dir);
      reflex(why, stopped, flagged, largest);
    }
  } else {
    cliff_row_bits_ = 0;
  }
  // R12: bumper
  {
    bool b = in_.bumper[0] || in_.bumper[1];
    if (b && !bumper_) {
      int mi = owner_[7];
      bool fwd = mi >= 0 && (mot_[mi].type == MotionType::WheelMove || mot_[mi].type == MotionType::WheelVel) && v_c_ > 0;
      if (fwd) {
        uint8_t stopped = abort(kResWheels, reason::BUMPER, true);
        reflex(reason::BUMPER, stopped, (in_.bumper[0] ? 1 : 0) | (in_.bumper[1] ? 2 : 0), 0);
      }
    }
    bumper_ = b;
  }
  // R13: tilt (not while HELD)
  if (!held_ && in_.imu_ok) {
    int32_t pe = in_.pitch_cdeg - pitch_reference();
    int32_t re = in_.roll_cdeg;
    bool c = iabs(pe) > lim::k_tilt_limit_cdeg || iabs(re) > lim::k_tilt_limit_cdeg;
    if (c && !tilt_cond_) tilt_since_ = now_;
    if (!c && (tilt_cond_ || !tilt_ok_since_)) tilt_ok_since_ = now_;
    tilt_cond_ = c;
    if (c && !tilt_ && now_ - tilt_since_ >= (uint32_t)lim::k_tilt_persist_ms) {
      tilt_ = true;
      uint8_t stopped = abort(kResHips | kResWheels, reason::TILT, true);
      start_reflex_sit(false, 0);
      reflex(reason::TILT, stopped, pe, re);
    } else if (!c && tilt_ && now_ - tilt_ok_since_ >= (uint32_t)lim::k_tilt_clear_ms) {
      tilt_ = false;
    }
  }
  // R15: back touch, R16: hatch
  {
    bool b = in_.touch_back;
    if (b && !back_) {
      uint8_t stopped = abort(kResHips | kResWheels, reason::BACK_TOUCH, true);
      start_reflex_sit(false, 0);
      reflex(reason::BACK_TOUCH, stopped, 0, 0);
    }
    back_ = b;
    bool h = in_.hatch_open;
    if (h && !hatch_) {
      uint8_t stopped = abort(kResHips | kResWheels, reason::HATCH, true);
      start_reflex_sit(false, 0);
      reflex(reason::HATCH, stopped, 0, 0);
    }
    hatch_ = h;
  }
  // R18: battery low
  {
    bool c = (in_.battery_pct != 255 && in_.battery_pct <= (uint8_t)lim::k_battery_dock_only_pct) ||
             in_.battery_mV <= (uint16_t)lim::k_battery_sit_mV;
    if (c && !batt_low_cond_) batt_low_since_ = now_;
    batt_low_cond_ = c;
    if (!battery_low_ && c && now_ - batt_low_since_ >= (uint32_t)lim::k_battery_persist_ms && !in_.dock_power) {
      battery_low_ = true;
      bool dock = false;
      for (int r = 6; r < 8; ++r) {
        int mi = owner_[r];
        if (mi >= 0 && (mot_[mi].flags & 1u) &&
            (mot_[mi].type == MotionType::Posture || mot_[mi].type == MotionType::WheelMove || mot_[mi].type == MotionType::WheelVel))
          dock = true;
      }
      uint8_t stopped = 0;
      if (!dock) {
        stopped = abort(kResHips | kResWheels, reason::BATTERY, true);
        start_reflex_sit(false, 0);
      }
      reflex(reason::BATTERY, stopped, in_.battery_pct, in_.battery_mV > 32767 ? 32767 : in_.battery_mV);
    } else if (battery_low_ && ((in_.battery_pct != 255 && in_.battery_pct >= (uint8_t)lim::k_battery_low_clear_pct &&
                                 in_.battery_mV > (uint16_t)lim::k_battery_sit_mV) || in_.dock_power)) {
      battery_low_ = false;
    }
  }
  // R5: thermal ladder
  {
    int hot = -128, hj = -1;
    for (unsigned j = 0; j < kJoints; ++j) {
      if (j >= 6 && !glide) continue;
      if (in_.servo_ok[j] && in_.servo_temp_C[j] > hot) { hot = in_.servo_temp_C[j]; hj = (int)j; }
    }
    if (hj >= 0) {
      const lim::Joint& L = lim::kJoints[hj];
      const int th[4] = {-1000, L.temp_slow_C, L.temp_sit_C, L.temp_cut_C};
      uint8_t up = hot >= th[3] ? 3 : hot >= th[2] ? 2 : hot >= th[1] ? 1 : 0;
      uint8_t st = thermal_step_;
      if (up > st) st = up;
      while (st > 0 && hot < th[st] - lim::k_thermal_hysteresis_C) --st;
      if (st >= thermal_step::SIT && prev_thermal < thermal_step::SIT) {
        thermal_step_ = st;
        uint8_t stopped = abort(kResHips | kResWheels, reason::THERMAL, true);
        start_reflex_sit(false, 0);
        reflex(reason::THERMAL, stopped, hj, hot);
      }
      thermal_step_ = st;
      if (st >= thermal_step::CUT) {
        for (unsigned j = 0; j < kJoints; ++j) {
          if (j >= 6 && !glide) continue;
          if (in_.servo_ok[j] && in_.servo_temp_C[j] >= lim::kJoints[j].temp_cut_C && !limp_[j]) {
            limp_[j] = true;  // torque off for that servo
            fault_joints_ |= (uint8_t)(1u << j);
            raise_fault(faults::SERVO_OVERTEMP, (int)j);
          }
        }
      }
      if (thermal_step_ != prev_thermal)
        event(event::THERMAL_STEP, reason::THERMAL, hj < 6 ? (uint8_t)(1u << hj) : kResHips, 0, 0, thermal_step_, hot);
    }
  }
  // Compared with the step last reported, not the step at the start of this tick: FAULT_CLEAR (handled
  // before safety_step) can change the step too (BATTERY_CRITICAL cleared), and that needs its event.
  if (battery_step() != batt_step_reported_) {
    batt_step_reported_ = battery_step();
    event(event::BATTERY_STEP, reason::BATTERY, 0, 0, 0, batt_step_reported_, in_.battery_mV > 32767 ? 32767 : in_.battery_mV);
  }
  // R22: idle sit
  if (glide && out_.motor_enable && posture_ != posture::SIT && posture_ != posture::TUCK && !sit_.running &&
      owner_[6] < 0 && owner_[7] < 0 && now_ - last_hw_motion_ >= (uint32_t)lim::k_idle_sit_s * 1000u) {
    start_reflex_sit(false, 0);
    reflex(reason::IDLE, kResHips | kResWheels, 0, 0);
  }
  // R8 intent, R9 lease
  for (int mi = 0; mi < 8; ++mi) {
    Motion& m = mot_[mi];
    if (!m.used) continue;
    if (m.intent_applies && expired(now_, m.intent_end)) {
      expire(mi, m.mask, reason::INTENT_EXPIRED);
      continue;
    }
    uint8_t gone = 0;
    for (unsigned r = 0; r < kResources; ++r)
      if ((m.mask & m.lease_mask & (1u << r)) && !(lease_valid_[r] && !expired(now_, lease_end_[r]))) gone |= (uint8_t)(1u << r);
    if (gone) expire(mi, gone, reason::LEASE_EXPIRED);
  }
}

void Controller::compute_inhibit() {
  uint16_t v = 0;
  if (!link_) v |= B(inhibit::NO_LINK);
  if (id_.status != identity_status::OK) v |= B(inhibit::BODY_UNKNOWN);
  if (battery_low_) v |= B(inhibit::BATTERY_LOW);
  if (in_.dock_power) v |= B(inhibit::ON_PAD);
  if (cliff_row_bits_ & 1) v |= B(inhibit::CLIFF_BOW);
  if (cliff_row_bits_ & 2) v |= B(inhibit::CLIFF_STERN);
  if (in_.bumper[0] || in_.bumper[1]) v |= B(inhibit::BUMPER);
  if (tilt_) v |= B(inhibit::TILT);
  if (in_.touch_back) v |= B(inhibit::BACK_TOUCH);
  if (in_.hatch_open) v |= B(inhibit::HATCH_OPEN);
  if (thermal_step_ >= thermal_step::SLOW) v |= B(inhibit::THERMAL_SLOW);
  if (thermal_step_ >= thermal_step::SIT) v |= B(inhibit::THERMAL_SIT);
  if (held_) v |= B(inhibit::HELD);
  if (faults_ & (uint16_t)~B(faults::STOP_BUTTON)) v |= B(inhibit::FAULT);
  if (faults_ & B(faults::STOP_BUTTON)) v |= B(inhibit::ESTOP);
  if (state_ == state::BOOT) v |= B(inhibit::BOOTING);
  inhibit_ = v;
}

void Controller::compute_posture() {
  const bool glide = id_.body_type == body_type::GLIDE;
  if (tuck_) { posture_ = posture::TUCK; return; }
  if (!glide) { posture_ = posture::SIT; return; }
  int mi = owner_[6];
  bool seq = sit_.running || (mi >= 0 && mot_[mi].type == MotionType::Posture);
  if (seq) { posture_ = posture::TRANSITION; return; }
  if (!out_.motor_enable) { posture_ = posture::SIT; return; }
  float h = hip_mean();
  const float tol = (float)lim::k_hip_pose_tolerance_cdeg;
  auto near = [&](int32_t p) { float d = h - (float)p; return d <= tol && d >= -tol; };
  if (near(lim::k_hip_sit_cdeg)) posture_ = posture::SIT;
  else if (near(lim::k_hip_stand_cdeg)) posture_ = posture::STAND;
  else if (near(lim::k_hip_tall_cdeg)) posture_ = posture::TALL;
  else posture_ = posture::UNKNOWN;
}

void Controller::compute_state(uint8_t why) {
  uint8_t s;
  bool on_pad = in_.dock_power && (posture_ == posture::SIT || posture_ == posture::TUCK);
  if (!boot_done_) s = state::BOOT;
  else if (faults_ & B(faults::STOP_BUTTON)) s = state::ESTOP;
  else if (faults_) s = state::FAULT;
  else if (held_) s = state::HELD;
  else if (!link_) s = state::SAFE_SIT;
  else if (on_pad) s = state::DOCKED;
  else if (active_mask()) s = state::MOVING;
  else s = state::READY;
  if (s != state_) {
    uint8_t old = state_;
    state_ = s;
    trans_[old][s]++;
    if (why == reason::NONE) why = tick_reason_;
    event(event::STATE_CHANGE, why, 0, 0, 0, old, s);
    compute_inhibit();  // BOOTING follows the state
  }
}

}  // namespace risha
