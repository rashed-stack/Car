// Safety monitor: boot, reflex rows R4 to R23, faults and their clearing, inhibit bits, posture
// and the state table of PROTOCOL.md section 12.
#include <math.h>

#include "risha/controller.h"

namespace risha {

using namespace msg;

namespace {
inline bool expired(uint32_t now, uint32_t end) { return (int32_t)(now - end) >= 0; }
constexpr uint16_t B(unsigned b) { return (uint16_t)(1u << b); }
constexpr uint32_t B32(unsigned b) { return 1u << b; }
constexpr int HL = 6, HR = 7;
constexpr uint8_t kSitRes = 0xC0;  // HIPS and WHEELS
// Priority of a cause for STATE_CHANGE `reason` (section 13.2 row order; section 19, I-1). Lower first.
int reason_rank(uint8_t r) {
  switch (r) {
    case reason::ESTOP: return 0;
    case reason::FAULT: return 1;
    case reason::HELD: return 2;
    case reason::LINK_LOST: case reason::BRAIN_ALIVE_LINE: return 3;
    case reason::CLIFF: return 4;
    case reason::NO_FLOOR: return 5;
    case reason::BUMPER: return 6;
    case reason::TILT: return 7;
    case reason::SLOPE: return 8;
    case reason::BACK_TOUCH: return 9;
    case reason::HATCH: return 10;
    case reason::BATTERY: return 11;
    case reason::THERMAL: return 12;
    case reason::IDLE: return 13;
    case reason::TRAVEL_CAP: return 14;
    case reason::INTENT_EXPIRED: return 15;
    case reason::LEASE_EXPIRED: return 16;
    case reason::NONE: return 100;
    default: return 50;  // DONE, OUT_OF_ENVELOPE and the command reasons
  }
}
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

bool Controller::seated_posture() const {
  return posture_ == posture::SIT || posture_ == posture::TUCK || posture_ == posture::PREEN_LEFT ||
         posture_ == posture::PREEN_RIGHT;
}

bool Controller::standing() const {
  return id_.body_type == body_type::GLIDE && out_.motor_enable && !seated_posture();
}

void Controller::note_reason(uint8_t why) {
  if (reason_rank(why) < reason_rank(noted_reason_)) noted_reason_ = why;
}

int32_t Controller::cliff_trigger_dmm(int row) const {
  // row 0 bow, 1 stern (motion.cliff_trigger_dmm), 2 side (rules.cliff_trigger_side_dmm)
  const int32_t* t = row == 2 ? lim::rules::cliff_trigger_side_dmm : &lim::k_cliff_trigger_dmm[row * 3];
  switch (posture_) {
    case posture::SIT: case posture::TUCK: case posture::PREEN_LEFT: case posture::PREEN_RIGHT: return t[0];
    case posture::STAND: return t[1];
    case posture::TALL: return t[2];
    default: return interp3(hip_mean(), t[0], t[1], t[2]);
  }
}

int32_t Controller::pitch_reference() const {
  switch (posture_) {
    case posture::SIT: case posture::TUCK: case posture::PREEN_LEFT: case posture::PREEN_RIGHT:
      return lim::k_body_pitch_sit_cdeg;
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
    estop_wheels_ = false;  // the wheels lose torque this tick
    if (bit != faults::BODY_CHANGED) {
      rails_cmd_ = false;
      neck_rest_ = neck_rest_pending_ = false;
      neck_rest_mask_ = neck_rest_pending_mask_ = 0;
      seq_path_.active = false;
      knock_soft_ = false;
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
      case faults::WHEEL_BUS: ok = !out_.motor_enable || (in_.wheel_ok[0] && in_.wheel_ok[1] && !wheel_mis_[0] && !wheel_mis_[1]); break;
      case faults::IMU: ok = in_.imu_ok; break;
      case faults::CLIFF_SENSOR: {
        ok = true;
        if (glide)
          for (unsigned s6 = 0; s6 < kCliffSensors; ++s6)
            if (!in_.cliff_ok[s6] || !cliff_age_valid_[s6] || now_ - cliff_age_t_[s6] >= kCliffStaleMs) ok = false;
        break;
      }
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

void Controller::safety_step_early() {
  const bool glide = id_.body_type == body_type::GLIDE;
  // R21: stop button
  if (in_.stop_button) raise_fault(faults::STOP_BUTTON, -1);
  // BODY_CHANGED
  if (in_.body_present != body_present_boot_) raise_fault(faults::BODY_CHANGED, -1);
  // R23: silent devices. Index: 0-7 servos, 8-9 wheels, 10 IMU, 11-16 cliff sensors.
  // FAULT_RAISED `b` is the joint only when exactly one joint is concerned (I-7): collect first.
  uint8_t servo_new = 0;
  bool wheel_new = false, imu_new = false, cliff_new = false;
  // P-14 (Q4): a cliff sensor that answers but whose reading number has not moved for kCliffStaleMs
  // is treated as silent. Readings come every cliff_sample_period_ms (10 ms); without this a sensor
  // stuck on its last "floor" reading would be trusted for ever.
  // Q8 (revision C): from kCliffStaleMs a stale sensor's reading counts as no floor (R10, safety_step); it
  // is silent for R23 at the same moment, so CLIFF_SENSOR follows kCliffStaleFaultMs later.
  static_assert(kCliffStaleFaultMs == (uint32_t)lim::k_servo_silent_fault_ms, "stale fault time is the silence time");
  bool cliff_stale[kCliffSensors] = {};
  for (unsigned s6 = 0; s6 < kCliffSensors; ++s6) {
    if (!in_.cliff_ok[s6]) { cliff_age_valid_[s6] = false; continue; }
    if (!cliff_age_valid_[s6] || in_.cliff_seq[s6] != cliff_age_seq_[s6]) {
      cliff_age_valid_[s6] = true;
      cliff_age_seq_[s6] = in_.cliff_seq[s6];
      cliff_age_t_[s6] = now_;
    }
    cliff_stale[s6] = now_ - cliff_age_t_[s6] >= kCliffStaleMs;
  }
  for (unsigned k = 0; k < 11 + kCliffSensors; ++k) {
    bool should, ok;
    if (k < 8) {
      // Core servos (N1..T1): 50 ms without an answer while the rail is on (14.1), with no power-up
      // grace (revision A waited 500 ms; scn_i7_servo_bus_silent_whole_bus needs the fault 50 ms after
      // the bus goes quiet, 350 ms after boot). SPEC_ISSUES B-11: the bench must show the servos answer
      // within 50 ms of the rail switching on. The hip servos and the hub motors (below) keep a 500 ms
      // grace after MOTOR_ENABLE goes high (SPEC_ISSUES B-16, proposal Q12; test fix_p08_r23_hub_silent_and_hip_grace).
      // Q12 (revision C, spec power_up_grace): the grace is for the first answer only; a hip or hub that has
      // answered since MOTOR_ENABLE rose is under the 50 ms rule at once.
      if (k < 6) {
        should = out_.neck_rail;
        ok = in_.servo_ok[k];
      } else {
        ok = in_.servo_ok[k];
        if (glide && out_.motor_enable && ok) me_answered_[k - 6] = true;
        should = glide && out_.motor_enable && (me_answered_[k - 6] || now_ - me_on_since_ > kPowerUpGraceMs);
      }
    } else if (k < 10) {
      ok = in_.wheel_ok[k - 8];
      if (glide && out_.motor_enable && ok) me_answered_[k - 6] = true;
      should = glide && out_.motor_enable && (me_answered_[k - 6] || now_ - me_on_since_ > kPowerUpGraceMs);
    } else if (k == 10) {
      should = true;
      ok = in_.imu_ok;
    } else {
      should = glide;
      ok = in_.cliff_ok[k - 11] && !cliff_stale[k - 11];
    }
    if (!should || ok) { silent_[k] = false; continue; }
    if (!silent_[k]) {
      silent_[k] = true;
      silent_since_[k] = now_;
      // Q12 (spec power_up_grace): a hip or hub that never answered faults when its grace ends, not 50 ms later
      if (k >= 6 && k < 10 && !me_answered_[k - 6]) silent_since_[k] = now_ - (uint32_t)lim::k_servo_silent_fault_ms;
    }
    if (now_ - silent_since_[k] >= (uint32_t)lim::k_servo_silent_fault_ms) {
      if (k < 8) servo_new |= (uint8_t)(1u << k);
      else if (k < 10) wheel_new = true;
      else if (k == 10) imu_new = true;
      else cliff_new = true;
    }
  }
  if (servo_new) {
    int one = -1, cnt = 0;
    for (int j = 0; j < 8; ++j)
      if (servo_new & (1u << j)) { ++cnt; one = j; }
    raise_fault(faults::SERVO_BUS, cnt == 1 ? one : -1);
  }
  if (wheel_new) raise_fault(faults::WHEEL_BUS, -1);
  if (imu_new) raise_fault(faults::IMU, -1);
  if (cliff_new) raise_fault(faults::CLIFF_SENSOR, -1);
  // P-04 (Q3): each hub motor's measured speed against the speed it was commanded last tick (what it
  // has been driving at since). Further apart than kWheelMismatchMmS for kWheelMismatchMs: WHEEL_BUS.
  // Catches stuck or mis-scaled encoders, a wrong hub frame and a wheel that does not follow.
  {
    bool mis_new = false;
    for (int i = 0; i < 2; ++i) {
      const bool on = glide && out_.motor_enable && out_.wheel_torque_on && in_.wheel_ok[i] && !held_;
      const float e = (float)in_.wheel_mm_s[i] - prev_wheel_out_[i];
      const bool far = on && (e > (float)kWheelMismatchMmS || e < -(float)kWheelMismatchMmS);
      if (!far) { wheel_mis_[i] = false; continue; }
      if (!wheel_mis_[i]) { wheel_mis_[i] = true; wheel_mis_since_[i] = now_; }
      if (now_ - wheel_mis_since_[i] >= kWheelMismatchMs) mis_new = true;
    }
    if (mis_new) raise_fault(faults::WHEEL_BUS, -1);
  }
  // R4: stall
  uint8_t stall_new = 0;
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
      stall_new |= (uint8_t)(1u << j);
    }
  }
  if (stall_new) {
    int one = -1, cnt = 0;
    for (int j = 0; j < 8; ++j)
      if (stall_new & (1u << j)) { ++cnt; one = j; }
    raise_fault(faults::SERVO_STALL, cnt == 1 ? one : -1);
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
      estop_wheels_ = false;  // wheels off (no torque), nothing left to brake
      retrace_clear();        // 13.4: pick-up or held detection clears the retrace allowance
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
}


// Edge reflex by pose, layer 1 (PROTOCOL.md 13.5, spec cliff.backoff_rule and cliff.stationary_trip): the
// direction of a back-off, decided only standing. Layer 2 is the posture's figure (backoff_limit_mm).
int Controller::edge_backoff_dir(bool moving, uint8_t rising, uint8_t now_rows) const {
  if (posture_ != posture::STAND) return 0;
  if (moving) return (v_c_ > 0 && (rising & (kRowBow | kRowSide)) && !(now_rows & kRowStern)) ? -1 : 0;
  if (now_rows == kRowStern) return +1;
  // cliff.stationary_trip: a parked bow trip backs off only with the bench-gated back-off
  if (now_rows == kRowBow && lim::rules::backoff_no_allowance_enabled) return -1;
  return 0;
}

void Controller::safety_step() {
  const bool glide = id_.body_type == body_type::GLIDE;
  const uint8_t prev_thermal = thermal_step_;
  // R10, R11: cliffs (GLIDE only), six sensors in three rows: bow (0, 1), stern (2, 3), side (4, 5).
  // Each sensor is judged on its own readings, two in a row 10 ms apart (cliff_confirm_readings); a reading
  // is used once, in the tick it arrives. Q8: a stale sensor (no new reading for kCliffStaleMs) counts as no
  // floor at once. A side-row trip raises both CLIFF_BOW and CLIFF_STERN (compute_inhibit).
  if (glide) {
    uint8_t meets = 0, nofloor = 0, stale = 0;  // sensors whose last two readings meet R10 or R11
    for (unsigned s = 0; s < kCliffSensors; ++s) {
      if (!in_.cliff_ok[s]) { cliff_n_[s] = 0; continue; }  // not answering: R23's business
      const int row = s < 2 ? 0 : (s < 4 ? 1 : 2);
      if (cliff_seq_valid_[s] && in_.cliff_seq[s] == cliff_seq_seen_[s]) {
        // no new reading: keep the judgement of the last one
      } else {
        cliff_seq_valid_[s] = true;
        cliff_seq_seen_[s] = in_.cliff_seq[s];
        uint8_t cls;
        if (in_.cliff_mm[s] == 255) cls = 2;
        else cls = (int32_t)in_.cliff_mm[s] * 10 > cliff_trigger_dmm(row) ? 1 : 0;
        cliff_cls_[s][1] = cliff_cls_[s][0];
        cliff_cls_[s][0] = cls;
        if (cliff_n_[s] < 2) ++cliff_n_[s];
        cliff_last_mm_[s] = in_.cliff_mm[s];
      }
      if (cliff_age_valid_[s] && now_ - cliff_age_t_[s] >= kCliffStaleMs) {
        stale |= (uint8_t)(1u << s);
        meets |= (uint8_t)(1u << s);
        nofloor |= (uint8_t)(1u << s);
        continue;
      }
      const unsigned need = (unsigned)lim::k_cliff_confirm_readings;  // 2
      bool m = cliff_n_[s] >= need && cliff_cls_[s][0] != 0 && cliff_cls_[s][1] != 0;
      if (m) {
        meets |= (uint8_t)(1u << s);
        if (cliff_cls_[s][0] == 2 && cliff_cls_[s][1] == 2) nofloor |= (uint8_t)(1u << s);
      }
    }
    uint8_t rows = 0;
    if (meets & 0x03) rows |= kRowBow;
    if (meets & 0x0C) rows |= kRowStern;
    if (meets & 0x30) rows |= kRowSide;
    // A row bit clears when the latest reading of both its sensors is under the trigger (and fresh).
    uint8_t keep = 0;
    auto under = [&](unsigned s) { return cliff_n_[s] >= 1 && cliff_cls_[s][0] == 0 && !(stale & (1u << s)); };
    if ((cliff_row_bits_ & kRowBow) && !(under(0) && under(1))) keep |= kRowBow;
    if ((cliff_row_bits_ & kRowStern) && !(under(2) && under(3))) keep |= kRowStern;
    if ((cliff_row_bits_ & kRowSide) && !(under(4) && under(5))) keep |= kRowSide;
    const uint8_t now_rows = (uint8_t)(rows | keep);
    const uint8_t rising = (uint8_t)(now_rows & ~cliff_row_bits_);
    cliff_row_bits_ = now_rows;
    if (rising) {
      uint8_t in_rising = (uint8_t)(((rising & kRowBow) ? 0x03 : 0) | ((rising & kRowStern) ? 0x0C : 0) |
                                    ((rising & kRowSide) ? 0x30 : 0));
      uint8_t sens = (uint8_t)(meets & in_rising);
      uint8_t s_cliff = (uint8_t)(sens & ~nofloor), s_nofloor = (uint8_t)(sens & nofloor);
      // reason: CLIFF_SIDE when a side sensor trips on a real reading, else CLIFF, else NO_FLOOR
      uint8_t first = (s_cliff & 0x30) ? reason::CLIFF_SIDE : (s_cliff ? reason::CLIFF : reason::NO_FLOOR);
      uint8_t stopped = 0;
      if (!seated_posture()) {
        // Edge reflex by pose (PROTOCOL.md 13.5, spec cliff.backoff_rule and cliff.stationary_trip). The
        // wheels move by themselves only standing. Moving forward and stopped on the bow or side row: back
        // off inside the retrace allowance. Stopped on the stern row while moving: no back-off. Parked:
        // a stern trip with the bow and side rows on floor drives forward away from it; a bow trip backs
        // off only with the bench-gated no-allowance back-off; a side trip is held.
        const int dir = edge_backoff_dir(v_c_ != 0 || w_c_ != 0, rising, now_rows);
        edge_dir_last_ = 0;  // a new trip: start_reflex_sit records the direction it is given (CHECK-MIND M204)
        stopped = abort(kSitRes, first, true);
        start_reflex_sit(dir != 0, dir);
        if (sit_.running) {
          stopped |= kSitRes;
          sit_.keep_retrace = true;  // 13.4: kept while seated and nothing moves
        }
      }
      // One REFLEX per reason (I-5): `a` every sensor meeting that condition, `b` the largest reading.
      for (int k = 0; k < 3; ++k) {
        uint8_t set = k == 0 ? (uint8_t)(s_cliff & 0x30) : (k == 1 ? (uint8_t)(s_cliff & 0x0F) : s_nofloor);
        if (!set) continue;
        int largest = 0;
        for (unsigned s = 0; s < kCliffSensors; ++s) {
          // a stale sensor counts as giving no reading (255), as in the scenario scn_c_stale_cliff_reading
          const int mm = (stale & (1u << s)) ? 255 : (int)cliff_last_mm_[s];
          if ((set & (1u << s)) && mm > largest) largest = mm;
        }
        uint8_t why = k == 0 ? reason::CLIFF_SIDE : (k == 1 ? reason::CLIFF : reason::NO_FLOOR);
        reflex(why, why == first ? stopped : 0, set, largest);
      }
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
      uint8_t stopped = 0;
      if (fwd) stopped = abort(kResWheels, reason::BUMPER, true);
      reflex(reason::BUMPER, stopped, (in_.bumper[0] ? 1 : 0) | (in_.bumper[1] ? 2 : 0), 0);
    }
    bumper_ = b;
  }
  // R13: tilt, R24: slope (neither while HELD)
  if (!held_ && in_.imu_ok) {
    int32_t pe = in_.pitch_cdeg - pitch_reference();
    int32_t re = in_.roll_cdeg;
    bool c = iabs(pe) > lim::k_tilt_limit_cdeg || iabs(re) > lim::k_tilt_limit_cdeg;
    if (c && !tilt_cond_) tilt_since_ = now_;
    if (!c && (tilt_cond_ || !tilt_ok_since_)) tilt_ok_since_ = now_;
    tilt_cond_ = c;
    if (c && !tilt_ && now_ - tilt_since_ >= (uint32_t)lim::k_tilt_persist_ms) {
      tilt_ = true;
      uint8_t stopped = abort(kSitRes, reason::TILT, true);
      start_reflex_sit(false, 0);
      if (sit_.running) stopped |= kSitRes;
      reflex(reason::TILT, stopped, pe, re);
    } else if (!c && tilt_ && now_ - tilt_ok_since_ >= (uint32_t)lim::k_tilt_clear_ms) {
      tilt_ = false;
    }
    // R24 (spec safety_limits.slope): e_p^2 + e_r^2 against slope_stop and slope_clear squared.
    const int64_t e2 = (int64_t)pe * pe + (int64_t)re * re;
    const int64_t stop2 = (int64_t)lim::k_slope_stop_cdeg * lim::k_slope_stop_cdeg;
    const int64_t clear2 = (int64_t)lim::k_slope_clear_cdeg * lim::k_slope_clear_cdeg;
    const bool sc = e2 > stop2, cc = e2 < clear2;
    if (sc && !slope_cond_) slope_since_ = now_;
    slope_cond_ = sc;
    if (cc && !slope_clear_cond_) slope_clear_since_ = now_;
    slope_clear_cond_ = cc;
    if (sc && !slope_ && now_ - slope_since_ >= (uint32_t)lim::k_slope_persist_ms) {
      slope_ = true;
      uint8_t stopped = abort(kSitRes, reason::SLOPE, true);
      start_reflex_sit(false, 0);
      if (sit_.running) stopped |= kSitRes;
      reflex(reason::SLOPE, stopped, pe, re);
    } else if (slope_ && cc && now_ - slope_clear_since_ >= (uint32_t)lim::k_slope_persist_ms) {
      slope_ = false;
    }
    slope_mode_step(pe, re);
  } else {
    slope_cond_ = slope_clear_cond_ = false;  // persistence is continuous time with the condition true
    slope_over_ = slope_under_ = false;
  }
  // Wheel start settle (spec slope_mode.entry_rule): the wait restarts on power-up (MOTOR_ENABLE rising),
  // a set-down (HELD cleared), a body change and every hip move, and while the slope figure is not valid.
  {
    const bool hip_move = seg_active_[HL] || seg_active_[HR] || sit_.running;
    if (!in_.imu_ok || held_ || hip_move || !out_.motor_enable || (held_was_ && !held_) ||
        (faults_ & B(faults::BODY_CHANGED))) {
      settle_t0_ = now_;
      settle_imu_ok_ = in_.imu_ok && !held_;
    } else {
      settle_imu_ok_ = true;
    }
    held_was_ = held_;
  }
  retrace_step();
  // R15: back touch, R16: hatch
  {
    bool b = in_.touch_back;
    if (b && !back_) {
      uint8_t stopped = abort(kSitRes, reason::BACK_TOUCH, true);
      start_reflex_sit(false, 0);
      if (sit_.running) stopped |= kSitRes;
      reflex(reason::BACK_TOUCH, stopped, 0, 0);
    }
    back_ = b;
    bool h = in_.hatch_open;
    if (h && !hatch_) {
      uint8_t stopped = abort(kSitRes, reason::HATCH, true);
      start_reflex_sit(false, 0);
      if (sit_.running) stopped |= kSitRes;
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
        stopped = abort(kSitRes, reason::BATTERY, true);
        start_reflex_sit(false, 0);
        if (sit_.running) stopped |= kSitRes;
      }
      reflex(reason::BATTERY, stopped, in_.battery_pct, in_.battery_mV > 32767 ? 32767 : in_.battery_mV);
    } else if (battery_low_ && ((in_.battery_pct != 255 && in_.battery_pct >= (uint8_t)lim::k_battery_low_clear_pct &&
                                 in_.battery_mV > (uint16_t)lim::k_battery_sit_mV) || in_.dock_power)) {
      battery_low_ = false;
    }
  }
  // R5: thermal ladder. The hottest servo; ties go to the lowest joint index (I-7).
  {
    int hot = -128, hj = -1;
    for (unsigned j = 0; j < kJoints; ++j) {
      if (j >= 6 && !glide) continue;
      if (in_.servo_ok[j] && in_.servo_temp_C[j] > hot) { hot = in_.servo_temp_C[j]; hj = (int)j; }
    }
    if (hj >= 0) {
      hot_joint_ = hj;
      hot_C_ = hot;
      const lim::Joint& L = lim::kJoints[hj];
      const int th[4] = {-1000, L.temp_slow_C, L.temp_sit_C, L.temp_cut_C};
      uint8_t up = hot >= th[3] ? 3 : hot >= th[2] ? 2 : hot >= th[1] ? 1 : 0;
      uint8_t st = thermal_step_;
      if (up > st) st = up;
      while (st > 0 && hot < th[st] - lim::k_thermal_hysteresis_C) --st;
      if (st >= thermal_step::SIT && prev_thermal < thermal_step::SIT) {
        thermal_step_ = st;
        uint8_t stopped = abort(kSitRes, reason::THERMAL, true);
        start_reflex_sit(false, 0);
        if (sit_.running) stopped |= kSitRes;
        reflex(reason::THERMAL, stopped, hj, hot);
      }
      thermal_step_ = st;
      if (st >= thermal_step::CUT) {
        uint8_t cut = 0;
        for (unsigned j = 0; j < kJoints; ++j) {
          if (j >= 6 && !glide) continue;
          if (in_.servo_ok[j] && in_.servo_temp_C[j] >= lim::kJoints[j].temp_cut_C && !limp_[j]) {
            limp_[j] = true;  // torque off for that servo
            fault_joints_ |= (uint8_t)(1u << j);
            cut |= (uint8_t)(1u << j);
          }
        }
        if (cut) {
          int one = -1, cnt = 0;
          for (int j = 0; j < 8; ++j)
            if (cut & (1u << j)) { ++cnt; one = j; }
          if (faults_ & B(faults::SERVO_OVERTEMP)) {
            // already latched: the joint goes limp, no new event
          } else {
            raise_fault(faults::SERVO_OVERTEMP, cnt == 1 ? one : -1);
          }
        }
      }
    }
  }
  // R22: idle sit
  if (glide && out_.motor_enable && !seated_posture() && !sit_.running &&
      owner_[6] < 0 && owner_[7] < 0 && now_ - last_hw_motion_ >= (uint32_t)lim::k_idle_sit_s * 1000u) {
    start_reflex_sit(false, 0);
    reflex(reason::IDLE, sit_.running ? kSitRes : 0, 0, 0);
  }
  // R8 intent, R9 lease. A wheel motion already in its planned stop is not ended twice.
  for (int mi = 0; mi < 8; ++mi) {
    Motion& m = mot_[mi];
    if (!m.used || m.ending) continue;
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

// THERMAL_STEP and BATTERY_STEP: one each per tick, with the step finally reached, after the
// MOTION_END / REFLEX / FAULT_RAISED events and before STATE_CHANGE (PROTOCOL.md 10.3).
void Controller::emit_steps() {
  if (thermal_step_ != thermal_reported_ && hot_joint_ >= 0) {
    thermal_reported_ = thermal_step_;
    event(event::THERMAL_STEP, reason::THERMAL, hot_joint_ < 6 ? (uint8_t)(1u << hot_joint_) : kResHips, 0, 0,
          thermal_step_, hot_C_);
  }
  // Compared with the step last reported: FAULT_CLEAR can change the step too (BATTERY_CRITICAL cleared).
  if (battery_step() != batt_step_reported_) {
    batt_step_reported_ = battery_step();
    event(event::BATTERY_STEP, reason::BATTERY, 0, 0, 0, batt_step_reported_,
          in_.battery_mV > 32767 ? 32767 : in_.battery_mV);
  }
}

// ---- floor confirmation (PROTOCOL.md 8.5, spec wheels.floor_confirmation)

// A frame shows flat floor when every zone (nearest first) out to floor_confirm_mm ahead is within the
// tolerance of its expected range, and the two bow zones agree with the bow cliff sensors. The
// tolerance is the smaller of floor_tolerance_mm and floor_tolerance_permille of the range (the
// safer reading of "10 mm or 3 %", SPEC_ISSUES B-2). flat_ahead: how far ahead the flat floor reaches.
bool Controller::depth_frame_flat(const DepthFrame& f, uint16_t* flat_ahead) const {
  uint16_t reach = 0;
  const unsigned nz = f.nzones > kDepthZones ? kDepthZones : f.nzones;
  for (unsigned z = 0; z < nz; ++z) {
    int32_t exp = f.zone_expected_mm[z], got = f.zone_mm[z];
    if (got == 0 || exp == 0) break;  // no return: the flat floor ends here
    int32_t tol = (int32_t)lim::k_floor_tolerance_mm;
    int32_t tolp = exp * (int32_t)lim::k_floor_tolerance_permille / 1000;
    if (tolp < tol) tol = tolp;
    int32_t d = got - exp;
    if (d < 0) d = -d;
    if (d > tol) break;
    reach = f.zone_ahead_mm[z];
  }
  *flat_ahead = reach;
  if (reach < (uint16_t)lim::k_floor_confirm_mm) return false;
  for (int k = 0; k < 2; ++k) {
    if (!in_.cliff_ok[k] || in_.cliff_mm[k] == 255) return false;
    int32_t d = (int32_t)f.bow_floor_mm[k] - (int32_t)in_.cliff_mm[k];
    if (d < 0) d = -d;
    if (d > (int32_t)lim::k_floor_bow_agree_mm) return false;
  }
  return true;
}

void Controller::depth_step() {
  const DepthFrame& f = in_.depth;
  if (f.seq != 0 && f.seq != depth_seq_seen_) {
    depth_seq_seen_ = f.seq;
    depth_rec_[1] = depth_rec_[0];
    DepthRec& r = depth_rec_[0];
    r.valid = true;
    r.captured = now_ - f.age_ms;
    r.ok = depth_frame_flat(f, &r.flat);
    floor_ahead_mm_ = f.nzones ? r.flat : 65535;
  }
  if (f.seq == 0) floor_ahead_mm_ = 65535;
  bool ok = true;
  for (int i = 0; i < (int)lim::k_floor_frames && i < 2; ++i) {
    const DepthRec& r = depth_rec_[i];
    if (!r.valid || !r.ok || now_ - r.captured >= (uint32_t)lim::k_floor_frame_age_max_ms) ok = false;
  }
  if (id_.body_type != body_type::GLIDE) ok = false;
  floor_ok_ = ok;
}

void Controller::compute_inhibit() {
  uint32_t v = 0;
  if (!link_) v |= B32(inhibit::NO_LINK);
  if (id_.status != identity_status::OK) v |= B32(inhibit::BODY_UNKNOWN);
  if (battery_low_) v |= B32(inhibit::BATTERY_LOW);
  if (in_.dock_power) v |= B32(inhibit::ON_PAD);
  // a side-row trip blocks both directions (PROTOCOL.md 13.5)
  if (cliff_row_bits_ & (kRowBow | kRowSide)) v |= B32(inhibit::CLIFF_BOW);
  if (cliff_row_bits_ & (kRowStern | kRowSide)) v |= B32(inhibit::CLIFF_STERN);
  if (in_.bumper[0] || in_.bumper[1]) v |= B32(inhibit::BUMPER);
  if (tilt_) v |= B32(inhibit::TILT);
  if (in_.touch_back) v |= B32(inhibit::BACK_TOUCH);
  if (in_.hatch_open) v |= B32(inhibit::HATCH_OPEN);
  if (thermal_step_ >= thermal_step::SLOW) v |= B32(inhibit::THERMAL_SLOW);
  if (thermal_step_ >= thermal_step::SIT) v |= B32(inhibit::THERMAL_SIT);
  if (held_) v |= B32(inhibit::HELD);
  if (faults_ & (uint16_t)~B(faults::STOP_BUTTON)) v |= B32(inhibit::FAULT);
  if (faults_ & B(faults::STOP_BUTTON)) v |= B32(inhibit::ESTOP);
  if (slope_) v |= B32(inhibit::SLOPE);
  if (slope_mode_) v |= B32(inhibit::SLOPE_MODE);
  if (state_ == state::BOOT) v |= B32(inhibit::BOOTING);
  inhibit_ = v;
}

void Controller::compute_posture() {
  const bool glide = id_.body_type == body_type::GLIDE;
  const bool hips_seated = !glide || !out_.motor_enable;
  // TUCK, PREEN_LEFT, PREEN_RIGHT: that POSTURE has finished, until the next accepted command or reflex
  // that moves N1 to H3. Reported only while the hips are seated (SPEC_ISSUES B-9).
  if (owned_posture_ && hips_seated) { posture_ = owned_posture_; return; }
  if (!glide) { posture_ = posture::SIT; return; }
  int mi = owner_[6];
  bool seq = sit_.running || (mi >= 0 && mot_[mi].type == MotionType::Posture && mot_[mi].phase != 0xFF &&
                              !(mot_[mi].phase >= 20 && hips_seated));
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

void Controller::compute_state(bool command_caused) {
  uint8_t s;
  bool on_pad = in_.dock_power && seated_posture();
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
    // I-1: the highest-priority cause noted since the last computation; none (a command) gives NONE.
    (void)command_caused;
    uint8_t why = noted_reason_;
    event(event::STATE_CHANGE, why, 0, 0, 0, old, s);
    compute_inhibit();  // BOOTING follows the state
  }
  noted_reason_ = reason::NONE;
}

// Slope mode (revision C, PROTOCOL.md 13.3, spec safety_limits.wheels.slope_mode): on from the first R24
// reading at or over slope_mode_on_cdeg (no persistence), off once under slope_mode_off_cdeg for
// slope_mode_off_persist_ms. While on: caps 120 mm/s, 30 deg/s, brake 1800 mm/s2, no floor boost (motion.cpp),
// TALL refused (C9), and a robot in TALL (or rising to it) is lowered to STAND.
void Controller::slope_mode_step(int32_t pe, int32_t re) {
  const int64_t e2 = (int64_t)pe * pe + (int64_t)re * re;
  const int64_t on2 = (int64_t)lim::rules::slope_mode_on_cdeg * lim::rules::slope_mode_on_cdeg;
  const int64_t off2 = (int64_t)lim::rules::slope_mode_off_cdeg * lim::rules::slope_mode_off_cdeg;
  if (!slope_mode_) {
    const bool over = e2 >= on2;
    if (over && !slope_over_) slope_over_since_ = now_;
    slope_over_ = over;
    if (over && now_ - slope_over_since_ >= (uint32_t)lim::rules::slope_mode_on_persist_ms) {
      slope_mode_ = true;
      slope_under_ = false;
      uint8_t stopped = 0;
      const int mi = owner_[6];
      const bool rising_tall = mi >= 0 && mot_[mi].type == MotionType::Posture && mot_[mi].pose == pose::TALL;
      if (!sit_.running && id_.body_type == body_type::GLIDE && out_.motor_enable &&
          (posture_ == posture::TALL || rising_tall)) {
        stopped = abort(kSitRes, reason::SLOPE_MODE, true);
        start_reflex_sit(false, 0, true);
        if (sit_.running) stopped |= kSitRes;
      }
      reflex(reason::SLOPE_MODE, stopped, pe, re);
    }
  } else {
    const bool under = e2 < off2;
    if (under && !slope_under_) slope_under_since_ = now_;
    slope_under_ = under;
    if (under && now_ - slope_under_since_ >= (uint32_t)lim::rules::slope_mode_off_persist_ms) {
      slope_mode_ = false;
      slope_over_ = false;
    }
  }
}

void Controller::retrace_clear() {
  retrace_mm_ = 0;
  retrace_ref_valid_ = false;
}

// Retrace allowance (revision C, PROTOCOL.md 13.4, spec wheels.reverse_rule): straight forward driving
// builds it (wheel odometry, at most retrace_allowance_max_mm) while the inertial heading stays within
// retrace_heading_tol_cdeg of the heading when the run began; reversing uses it up. Cleared by a turn or arc,
// wheel slip (odometry and inertial heading differ by more than retrace_slip_cdeg), TALL, a sit (commanded,
// idle or reflex, except a cliff reflex sit while nothing moves), HELD, MOTOR_ENABLE low, power-up and a
// body change. Not done: the distance part of the slip rule (no inertial distance figure in the inputs).
void Controller::retrace_step() {
  const bool glide = id_.body_type == body_type::GLIDE;
  if (!glide || (faults_ & B(faults::BODY_CHANGED)) || held_) { retrace_clear(); return; }
  const float v = 0.5f * (in_.wheel_mm_s[0] + in_.wheel_mm_s[1]);
  const float w = (in_.wheel_mm_s[1] - in_.wheel_mm_s[0]);  // rim speed difference, mm/s
  if (!out_.motor_enable) {
    // seated after a cliff reflex sit: kept while the wheels and the inertial heading show no movement
    if (!sit_.keep_retrace || v != 0 || w != 0 ||
        (retrace_ref_valid_ && iabs(in_.yaw_cdeg - retrace_yaw_ref_) > lim::rules::retrace_slip_cdeg))
      retrace_clear();
    return;
  }
  if (posture_ == posture::TALL) { retrace_clear(); return; }
  if (sit_.running && !sit_.keep_retrace && !sit_.lower) { retrace_clear(); return; }
  const int mi = owner_[6];
  if (mi >= 0 && mot_[mi].type == MotionType::Posture && mot_[mi].pose != pose::STAND) { retrace_clear(); return; }
  if (w_c_ != 0 || ((w > 1.0f || w < -1.0f) && wmode_ != WheelMode::Comp)) { retrace_clear(); return; }  // a turn or an arc
  if (!in_.imu_ok) { retrace_clear(); return; }
  if (!retrace_ref_valid_) {
    retrace_ref_valid_ = true;
    retrace_yaw_ref_ = in_.yaw_cdeg;
    retrace_odom_h_ref_ = odom_h_;
  }
  const int32_t dh_imu = in_.yaw_cdeg - retrace_yaw_ref_;
  const int32_t dh_odo = (int32_t)lroundf((odom_h_ - retrace_odom_h_ref_) * 5729.578f);
  if (iabs(dh_imu - dh_odo) > lim::rules::retrace_slip_cdeg || iabs(dh_imu) > lim::rules::retrace_heading_tol_cdeg) {
    retrace_clear();
    return;
  }
  const bool driving = wmode_ == WheelMode::Move || wmode_ == WheelMode::Vel || wmode_ == WheelMode::Backoff ||
                       (wmode_ == WheelMode::Brake && !comp_out_);
  if (!driving) return;  // a wheel hold during a hip move is not travel
  if (v > 0) {
    retrace_mm_ += v * dti_;
    if (retrace_mm_ > (float)lim::rules::retrace_allowance_max_mm) retrace_mm_ = (float)lim::rules::retrace_allowance_max_mm;
  } else if (v < 0) {
    retrace_mm_ += v * dti_;
    if (retrace_mm_ < 0) retrace_mm_ = 0;
  }
}

}  // namespace risha
