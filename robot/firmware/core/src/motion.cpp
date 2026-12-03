// Motion layer: joint trajectories, posture sequencer, reflex sit, wheel controller, knock and the
// final output guard (PROTOCOL.md 8, 13.1). Every number comes from the generated limit table.
#include <math.h>

#include "risha/controller.h"

namespace risha {

using namespace msg;

namespace {
inline bool expired(uint32_t now, uint32_t end) { return (int32_t)(now - end) >= 0; }
constexpr float kDt = (float)kTickMs / 1000.0f;
constexpr float kTrack = (float)lim::k_track_um / 1000.0f;   // mm
constexpr float kRadius = (float)lim::k_wheel_radius_um / 1000.0f;
constexpr float kArm = (float)lim::k_swing_arm_um / 1000.0f;
constexpr float kDegToRad = 0.017453292f;
constexpr int HL = 6, HR = 7;
constexpr uint8_t kJHips = 0xC0;  // joint mask of HL and HR (not the HIPS resource bit)
inline float fabsf_(float x) { return x < 0 ? -x : x; }
inline float clampf(float x, float lo, float hi) { return x < lo ? lo : (x > hi ? hi : x); }
inline float minf(float a, float b) { return a < b ? a : b; }
inline float maxf(float a, float b) { return a > b ? a : b; }
inline float soft_clamp(int j, float v) { return clampf(v, lim::kJoints[j].min_cdeg, lim::kJoints[j].max_cdeg); }
enum : uint8_t {
  kPhPower = 0, kPhMove = 1, kPhSitBrake = 10, kPhSitHips = 11, kPhSitMe = 12, kPhTuckNeck = 20,
  kKnApproach = 0, kKnDown = 1, kKnUp = 2, kKnReturn = 3,
};
}  // namespace

// ------------------------------------------------------------------ caps in force

float Controller::joint_cap_cdps(int j) const {
  float c = (float)lim::kJoints[j].speed_cap_dps * 100.0f;
  if (thermal_step_ >= thermal_step::SLOW) c *= (float)lim::k_thermal_slow_pct / 100.0f;
  return c;
}
float Controller::wheel_v_cap_fwd() const {
  bool confirmed = in_.depth_floor_mm != 65535 && in_.depth_floor_mm >= (uint16_t)lim::k_floor_confirm_mm;
  float c = (float)(confirmed ? lim::k_wheel_speed_fwd_confirmed_mm_s : lim::k_wheel_speed_fwd_mm_s);
  if (thermal_step_ >= thermal_step::SLOW) c *= (float)lim::k_thermal_slow_pct / 100.0f;
  return c;
}
float Controller::wheel_v_cap_rev() const {
  float c = (float)lim::k_wheel_speed_rev_mm_s;
  if (thermal_step_ >= thermal_step::SLOW) c *= (float)lim::k_thermal_slow_pct / 100.0f;
  return c;
}
float Controller::wheel_yaw_cap_dps() const {
  float c = (float)lim::k_yaw_rate_dps;
  if (thermal_step_ >= thermal_step::SLOW) c *= (float)lim::k_thermal_slow_pct / 100.0f;
  return c;
}

// ------------------------------------------------------------------ resources

int Controller::alloc_motion() {
  for (int i = 0; i < 8; ++i)
    if (!mot_[i].used) return i;
  return -1;  // cannot happen: at most one motion per resource and eight resources
}

void Controller::take_over(uint8_t mask) {
  for (unsigned r = 0; r < kResources; ++r)
    if ((mask & (1u << r)) && owner_[r] >= 0) {
      int mi = owner_[r];
      end_resources(mi, (uint8_t)(mot_[mi].mask & mask), reason::SUPERSEDED);
    }
  if (mask & 0x07) tuck_ = false;  // N1, N2 or H1
}

int32_t Controller::motion_a(const Motion& m) const {
  switch (m.type) {
    case MotionType::WheelMove:
    case MotionType::WheelVel: return (int32_t)lroundf(m.meas_dist);
    case MotionType::Posture: {
      if (m.phase == 0xFF) return m.pose;  // finished
      return posture_;
    }
    case MotionType::Knock: return m.taps_done;
    default: return 0;
  }
}

void Controller::stop_resource(uint8_t mask, bool hips_hold) {
  for (int j = 0; j < 6; ++j)
    if (mask & (1u << j)) seg_active_[j] = false;  // stop within one tick, hold the commanded position
  if ((mask & kResHips) && hips_hold) {
    seg_active_[HL] = seg_active_[HR] = false;
  }
  if (mask & kResWheels) {
    if (wmode_ == WheelMode::Move || wmode_ == WheelMode::Vel || wmode_ == WheelMode::Comp) wmode_ = WheelMode::Brake;
  }
}

void Controller::end_resources(int mi, uint8_t mask, uint8_t why) {
  Motion& m = mot_[mi];
  uint8_t em = (uint8_t)(m.mask & mask);
  if (!em) return;
  int32_t b = 0;
  if (m.type == MotionType::WheelMove || m.type == MotionType::WheelVel) b = (int32_t)lroundf(m.meas_heading * 5729.578f);
  event(event::MOTION_END, why, em, m.cmd_id, m.cmd_seq, motion_a(m), b);
  for (unsigned r = 0; r < kResources; ++r)
    if (em & (1u << r)) owner_[r] = -1;
  m.mask = (uint8_t)(m.mask & ~em);
  if (why != reason::DONE) stop_resource(em, true);
  if (!m.mask) m.used = false;
}

uint8_t Controller::abort(uint8_t mask, uint8_t why, bool revoke) {
  uint8_t stopped = 0;
  for (int mi = 0; mi < 8; ++mi) {
    if (!mot_[mi].used) continue;
    uint8_t em = (uint8_t)(mot_[mi].mask & mask);
    if (!em) continue;
    stopped |= em;
    end_resources(mi, em, why);
  }
  if (revoke)
    for (unsigned r = 0; r < kResources; ++r)
      if (mask & (1u << r)) lease_valid_[r] = false;
  tick_reason_ = why;
  return stopped;
}

void Controller::expire(int mi, uint8_t mask, uint8_t why) {
  Motion& m = mot_[mi];
  bool posture_change = m.type == MotionType::Posture && (mask & kResHips);
  end_resources(mi, mask, why);
  tick_reason_ = why;
  if (posture_change) start_reflex_sit(false, 0);  // 8.4: abandon the change and sit
}

void Controller::reflex(uint8_t why, uint8_t mask, int32_t a, int32_t b) {
  event(event::REFLEX, why, mask, 0, 0, a, b);
  tick_reason_ = why;
}

// ------------------------------------------------------------------ joints

float Controller::plan_joints(uint8_t jmask, const int32_t* target, uint32_t duration_ms, bool rate_override,
                              float rate_cdps) {
  float tmax = 0;
  for (int j = 0; j < (int)kJoints; ++j) {
    if (!(jmask & (1u << j))) continue;
    if (!has_cmd_[j]) { cmd_[j] = in_.servo_pos_cdeg[j]; has_cmd_[j] = true; }
    float cap = rate_override ? rate_cdps : joint_cap_cdps(j);
    float t = fabsf_(soft_clamp(j, (float)target[j]) - cmd_[j]) / cap * 1000.0f;
    if (t > tmax) tmax = t;
  }
  uint32_t T = (uint32_t)ceilf(tmax - 1e-3f);
  T = ((T + kTickMs - 1) / kTickMs) * kTickMs;  // whole ticks
  if (duration_ms > T) T = duration_ms;
  for (int j = 0; j < (int)kJoints; ++j) {
    if (!(jmask & (1u << j))) continue;
    seg_active_[j] = true;
    seg_from_[j] = cmd_[j];
    seg_to_[j] = soft_clamp(j, (float)target[j]);
    seg_t0_[j] = now_;
    seg_dur_[j] = T;
    seg_rate_[j] = rate_override ? rate_cdps : 0;
  }
  return (float)T;
}

bool Controller::joints_at_targets(uint8_t jmask) const {
  for (int j = 0; j < (int)kJoints; ++j)
    if ((jmask & (1u << j)) && (seg_active_[j] || fabsf_(cmd_[j] - seg_to_[j]) > 0.5f)) return false;
  return true;
}

bool Controller::hips_at(int32_t target) const {
  return !seg_active_[HL] && !seg_active_[HR] && fabsf_(cmd_[HL] - (float)target) < 0.5f &&
         fabsf_(cmd_[HR] - (float)target) < 0.5f;
}

bool Controller::hips_powered_ok() const {
  return in_.servo_ok[HL] && in_.servo_ok[HR] && in_.wheel_ok[0] && in_.wheel_ok[1];
}

void Controller::step_joints() {
  float new_hip = cmd_[HL];
  for (int j = 0; j < (int)kJoints; ++j) {
    if (!has_cmd_[j]) { cmd_[j] = in_.servo_pos_cdeg[j]; has_cmd_[j] = true; }
    if (held_) { seg_active_[j] = false; continue; }  // R14: no joint is driven anywhere
    float desired = cmd_[j];
    if (seg_active_[j]) {
      uint32_t el = now_ - seg_t0_[j];
      if (el >= seg_dur_[j]) {
        desired = seg_to_[j];
        seg_active_[j] = false;
      } else {
        desired = seg_from_[j] + (seg_to_[j] - seg_from_[j]) * ((float)el / (float)seg_dur_[j]);
      }
    }
    float cap = seg_rate_[j] > 0 ? maxf(seg_rate_[j], joint_cap_cdps(j)) : joint_cap_cdps(j);
    if (cap > (float)lim::kJoints[j].speed_cap_dps * 100.0f) cap = (float)lim::kJoints[j].speed_cap_dps * 100.0f;
    float step = cap * kDt;
    float d = clampf(desired - cmd_[j], -step, step);
    cmd_[j] = soft_clamp(j, cmd_[j] + d);
    if (!seg_active_[j] && fabsf_(cmd_[j] - seg_to_[j]) > 0.5f && fabsf_(desired - seg_to_[j]) < 0.01f)
      seg_active_[j] = false;  // still converging under the rate limit; joints_at_targets() waits
  }
  hip_vel_ = (cmd_[HL] - new_hip) / kDt;
}

// ------------------------------------------------------------------ wheels

void Controller::ramp_wheels(float tv, float td, float accel) {
  float dv = tv - v_c_, dd = td - w_c_;
  float tot = fabsf_(dv) + fabsf_(dd);
  float lim_ = accel * kDt;
  if (tot > lim_) {
    float k = lim_ / tot;
    dv *= k;
    dd *= k;
  }
  v_c_ += dv;
  w_c_ += dd;
  if (fabsf_(v_c_) < 1e-3f) v_c_ = 0;
  if (fabsf_(w_c_) < 1e-3f) w_c_ = 0;
}

void Controller::step_wheels() {
  const float brake = (float)lim::k_wheel_brake_mm_s2;
  if (held_ || !out_.motor_enable || id_.body_type != body_type::GLIDE) {
    v_c_ = w_c_ = 0;
    if (wmode_ != WheelMode::Move && wmode_ != WheelMode::Vel) wmode_ = WheelMode::Idle;
  } else if (wmode_ == WheelMode::Idle || wmode_ == WheelMode::Brake) {
    ramp_wheels(0, 0, brake);
    if (v_c_ == 0 && w_c_ == 0) wmode_ = WheelMode::Idle;
  } else if (wmode_ == WheelMode::Comp) {
    // Hip-swing compensation: keep the body still while the arms swing (MASTER_SPEC 8.1).
    // Wheel rim speed relative to the arm = -(L sin(theta) + r) * dtheta/dt (derivation in README).
    float th = cmd_[HL] / 100.0f * kDegToRad;
    float thd = hip_vel_ / 100.0f * kDegToRad;
    float tv = -(kArm * sinf(th) + kRadius) * thd;
    ramp_wheels(tv, 0, (float)lim::k_wheel_accel_mm_s2);
  }
  // Move, Vel and Backoff set v_c_/w_c_ in their own step.
  wheel_v_[0] = v_c_ - w_c_;
  wheel_v_[1] = v_c_ + w_c_;
  // odometry from measured wheel speeds
  float v = 0.5f * (in_.wheel_mm_s[0] + in_.wheel_mm_s[1]);
  float w = (in_.wheel_mm_s[1] - in_.wheel_mm_s[0]) / kTrack;
  odom_h_ += w * kDt;
  odom_x_ += v * cosf(odom_h_) * kDt;
  odom_y_ += v * sinf(odom_h_) * kDt;
  for (auto& m : mot_)
    if (m.used && (m.type == MotionType::WheelMove || m.type == MotionType::WheelVel)) {
      m.meas_dist += v * kDt;
      m.meas_heading += w * kDt;
      m.path += fabsf_(v) * kDt;
    }
}

// One trapezoid step on a scalar speed: returns the next speed magnitude.
static float trap_next(float cur, float cap, float accel, float brake, float s_rem, float dt) {
  if (s_rem <= 0) return maxf(0.0f, cur - accel * dt);
  if (cur > cap) return maxf(cap, cur - brake * dt);
  float n = minf(cap, minf(cur + accel * dt, sqrtf(2.0f * accel * s_rem)));
  return maxf(n, cur - accel * dt);
}

// ------------------------------------------------------------------ command starts

uint16_t Controller::start_joint_move(const JointMove& c, uint8_t seq) {
  uint16_t det = 0;
  int32_t tgt[kJoints] = {};
  for (int j = 0; j < 6; ++j) {
    if (!(c.mask & (1u << j))) continue;
    int32_t t = c.target_cdeg[j];
    if (t < lim::kJoints[j].min_cdeg) { t = lim::kJoints[j].min_cdeg; det |= (uint16_t)(1u << j); }
    if (t > lim::kJoints[j].max_cdeg) { t = lim::kJoints[j].max_cdeg; det |= (uint16_t)(1u << j); }
    tgt[j] = t;
  }
  take_over(c.mask);
  int mi = alloc_motion();
  Motion& m = mot_[mi];
  m = Motion();
  m.used = true;
  m.type = MotionType::Joint;
  m.cmd_id = ID_JOINT_MOVE;
  m.cmd_seq = seq;
  m.mask = m.lease_mask = c.mask;
  m.intent_end = now_ + c.ttl_ms;
  m.world_hold = (c.flags & 1u) != 0;
  for (unsigned r = 0; r < 6; ++r)
    if (c.mask & (1u << r)) owner_[r] = (int8_t)mi;
  float T = plan_joints(c.mask, tgt, c.duration_ms, false, 0);
  if (c.duration_ms != 0 && T > (float)c.duration_ms) det |= (uint16_t)(1u << clamp_detail_joints::DURATION);
  m.t_end = now_ + (uint32_t)T;
  return det;
}

void Controller::start_posture(const Posture& c, uint8_t seq) {
  uint8_t uses = kResHips | kResWheels;
  if (c.pose == pose::TUCK) uses |= kResNeckHead;
  take_over(uses);
  int mi = alloc_motion();
  Motion& m = mot_[mi];
  m = Motion();
  m.used = true;
  m.type = MotionType::Posture;
  m.cmd_id = ID_POSTURE;
  m.cmd_seq = seq;
  m.mask = uses;
  m.pose = c.pose;
  m.flags = c.flags;
  m.intent_end = now_ + c.ttl_ms;
  m.phase_t = now_;
  for (unsigned r = 0; r < kResources; ++r)
    if (uses & (1u << r)) owner_[r] = (int8_t)mi;
  bool glide = id_.body_type == body_type::GLIDE;
  bool seated = !glide || !out_.motor_enable;
  switch (c.pose) {
    case pose::SIT:
      m.intent_applies = false;  // a change to SIT needs no renewal
      m.phase = kPhSitBrake;
      if (seated) { m.phase = 0xFF; end_resources(mi, m.mask, reason::DONE); }
      break;
    case pose::TUCK:
      m.lease_mask = kResNeckHead;
      m.phase = seated ? kPhTuckNeck : kPhSitBrake;
      if (seated) {
        int32_t t[kJoints] = {};
        for (int j = 0; j < 6; ++j) t[j] = lim::k_tuck_cdeg[j];
        plan_joints(kResNeckHead, t, 0, false, 0);
      }
      break;
    default:
      m.lease_mask = kResHips | kResWheels;
      m.hip_target = c.pose == pose::TALL ? lim::k_hip_tall_cdeg : lim::k_hip_stand_cdeg;
      m.phase = kPhPower;
      break;
  }
}

uint16_t Controller::start_wheel_move(const WheelMove& c, uint8_t seq) {
  uint16_t det = 0;
  float vcap = c.distance_mm < 0 ? wheel_v_cap_rev() : wheel_v_cap_fwd();
  float ycap = wheel_yaw_cap_dps();
  if (c.distance_mm != 0 && (float)c.speed_mm_s > vcap) det |= (uint16_t)(1u << clamp_detail_wheels::SPEED);
  if (c.turn_cdeg != 0 && (float)c.yaw_rate_dps > ycap) det |= (uint16_t)(1u << clamp_detail_wheels::YAW_RATE);
  take_over(kResWheels);
  int mi = alloc_motion();
  Motion& m = mot_[mi];
  m = Motion();
  m.used = true;
  m.type = MotionType::WheelMove;
  m.cmd_id = ID_WHEEL_MOVE;
  m.cmd_seq = seq;
  m.mask = m.lease_mask = kResWheels;
  m.flags = c.flags;
  m.intent_end = now_ + c.ttl_ms;
  m.turn_total = fabsf_((float)c.turn_cdeg) / 100.0f * kDegToRad * kTrack * 0.5f;  // rim mm
  m.turn_sign = c.turn_cdeg < 0 ? -1 : 1;
  m.dist_total = fabsf_((float)c.distance_mm);
  m.dist_sign = c.distance_mm < 0 ? -1 : 1;
  m.v_cap_req = (float)c.speed_mm_s;
  m.yaw_cap_req = (float)c.yaw_rate_dps;
  m.phase = m.turn_total > 0 ? 0 : 1;
  owner_[7] = (int8_t)mi;
  wmode_ = WheelMode::Move;
  return det;
}

uint16_t Controller::start_wheel_vel(const WheelVelocity& c, uint8_t seq) {
  uint16_t det = 0;
  if (c.v_mm_s > 0 && (float)c.v_mm_s > wheel_v_cap_fwd()) det |= (uint16_t)(1u << clamp_detail_wheels::SPEED);
  if (c.v_mm_s < 0 && (float)(-c.v_mm_s) > wheel_v_cap_rev()) det |= (uint16_t)(1u << clamp_detail_wheels::SPEED);
  int yaw = c.yaw_rate_cdps < 0 ? -c.yaw_rate_cdps : c.yaw_rate_cdps;
  if ((float)yaw > wheel_yaw_cap_dps() * 100.0f) det |= (uint16_t)(1u << clamp_detail_wheels::YAW_RATE);
  int mi = owner_[7];
  if (mi >= 0 && mot_[mi].type == MotionType::WheelVel) {
    // A later frame of the same run: new set-point, new intent.
    Motion& m = mot_[mi];
    m.v_set = (float)c.v_mm_s;
    m.w_set = (float)c.yaw_rate_cdps / 100.0f * kDegToRad * kTrack * 0.5f;
    m.flags = c.flags;
    m.intent_end = now_ + c.ttl_ms;
    return det;
  }
  take_over(kResWheels);
  mi = alloc_motion();
  Motion& m = mot_[mi];
  m = Motion();
  m.used = true;
  m.type = MotionType::WheelVel;
  m.cmd_id = ID_WHEEL_VELOCITY;
  m.cmd_seq = seq;
  m.mask = m.lease_mask = kResWheels;
  m.flags = c.flags;
  m.intent_end = now_ + c.ttl_ms;
  m.v_set = (float)c.v_mm_s;
  m.w_set = (float)c.yaw_rate_cdps / 100.0f * kDegToRad * kTrack * 0.5f;
  owner_[7] = (int8_t)mi;
  wmode_ = WheelMode::Vel;
  return det;
}

void Controller::start_knock(const Knock& c, uint8_t seq) {
  take_over(kResNeckHead);
  int mi = alloc_motion();
  Motion& m = mot_[mi];
  m = Motion();
  m.used = true;
  m.type = MotionType::Knock;
  m.cmd_id = ID_KNOCK;
  m.cmd_seq = seq;
  m.mask = m.lease_mask = kResNeckHead;
  m.intent_end = now_ + c.ttl_ms;
  m.taps = c.taps;
  m.phase = kKnApproach;
  for (unsigned r = 0; r < 5; ++r) owner_[r] = (int8_t)mi;
  int32_t t[kJoints] = {};
  for (int j = 0; j < 6; ++j) t[j] = lim::k_knock_cdeg[j];
  t[1] -= lim::k_knock_lift_cdeg;  // N2 15 deg short of the knock angle
  plan_joints(kResNeckHead, t, 0, false, 0);
}

uint16_t Controller::start_dev_hip(const DevHipMove& c, uint8_t seq) {
  uint16_t det = 0;
  int32_t tl = c.left_cdeg, tr = c.right_cdeg;
  const lim::Joint& h = lim::kJoints[HL];
  if (tl < h.min_cdeg) { tl = h.min_cdeg; det |= 1u << clamp_detail_hips::LEFT; }
  if (tl > h.max_cdeg) { tl = h.max_cdeg; det |= 1u << clamp_detail_hips::LEFT; }
  if (tr < h.min_cdeg) { tr = h.min_cdeg; det |= 1u << clamp_detail_hips::RIGHT; }
  if (tr > h.max_cdeg) { tr = h.max_cdeg; det |= 1u << clamp_detail_hips::RIGHT; }
  float tmax = maxf(fabsf_((float)tl - cmd_[HL]), fabsf_((float)tr - cmd_[HR])) / joint_cap_cdps(HL) * 1000.0f;
  uint32_t T = (uint32_t)ceilf(tmax - 1e-3f);
  T = ((T + kTickMs - 1) / kTickMs) * kTickMs;
  if (c.duration_ms != 0 && T > c.duration_ms) det |= 1u << clamp_detail_hips::DURATION;
  take_over(kResHips | kResWheels);
  int mi = alloc_motion();
  Motion& m = mot_[mi];
  m = Motion();
  m.used = true;
  m.type = MotionType::DevHip;
  m.cmd_id = ID_DEV_HIP_MOVE;
  m.cmd_seq = seq;
  m.mask = m.lease_mask = kResHips | kResWheels;
  m.intent_end = now_ + c.ttl_ms;
  m.phase = kPhPower;
  m.phase_t = now_;
  m.hold_h2 = (int16_t)tl;  // reuse: left and right targets
  m.hold_h3 = (int16_t)tr;
  m.t_end = c.duration_ms;
  owner_[6] = owner_[7] = (int8_t)mi;
  return det;
}

// ------------------------------------------------------------------ reflex sequences

void Controller::start_reflex_sit(bool backoff_allowed, int dir) {
  // already seated; !me_cmd_: MOTOR_ENABLE goes low this tick (a fault turned the outputs off)
  if (id_.body_type != body_type::GLIDE || !out_.motor_enable || !me_cmd_) return;
  if (held_) { sit_.pending = true; return; }
  if (sit_.running) return;  // a sit asked for twice runs once
  sit_ = Sit();
  sit_.running = true;
  sit_.phase = 0;
  sit_.t = now_;
  sit_.backoff_dir = backoff_allowed ? dir : 0;
  sit_.row = dir > 0 ? 1 : 0;  // a forward back-off means the stern row triggered
  wmode_ = WheelMode::Brake;
  seg_active_[HL] = seg_active_[HR] = false;
}

void Controller::start_neck_rest() {
  if (held_) { neck_rest_pending_ = true; return; }
  neck_rest_ = true;
  neck_rest_pending_ = false;
  int32_t t[kJoints] = {};
  for (int j = 0; j < 6; ++j) t[j] = lim::k_neck_rest_cdeg[j];
  plan_joints(kResCore, t, 0, false, 0);
  tuck_ = false;
}

void Controller::step_reflex_sit() {
  if (!sit_.running) {
    if (sit_.pending && !held_) { sit_.pending = false; start_reflex_sit(false, 0); }
    return;
  }
  if (!out_.motor_enable && sit_.phase < 3) { sit_.running = false; return; }
  if (held_) return;  // hips hold; the sit waits
  const float accel = (float)lim::k_wheel_accel_mm_s2;
  switch (sit_.phase) {
    case 0:  // brake
      wmode_ = WheelMode::Brake;
      if (v_c_ == 0 && w_c_ == 0) {
        sit_.phase = sit_.backoff_dir ? 1 : 2;
        sit_.backoff_done = 0;
      }
      break;
    case 1: {  // back off, at most cliff_backoff_mm, stop early on floor again or the other row
      wmode_ = WheelMode::Backoff;
      float rem = (float)lim::k_cliff_backoff_mm - sit_.backoff_done;
      uint8_t trig_row = sit_.backoff_dir < 0 ? 1 : 2;  // reversing: the bow row triggered
      uint8_t other = trig_row == 1 ? 2 : 1;
      if (!(cliff_row_bits_ & trig_row) || (cliff_row_bits_ & other)) rem = 0;
      float cur = fabsf_(v_c_);
      float nx = trap_next(cur, (float)lim::k_wheel_speed_rev_mm_s, accel, (float)lim::k_wheel_brake_mm_s2, rem, kDt);
      ramp_wheels((float)sit_.backoff_dir * nx, 0, accel);
      sit_.backoff_done += fabsf_(v_c_) * kDt;
      if (rem <= 0 && v_c_ == 0) { sit_.phase = 2; wmode_ = WheelMode::Idle; }
      break;
    }
    case 2: {  // hips to the sit angle at the reflex rate
      wmode_ = WheelMode::Idle;
      int32_t t[kJoints] = {};
      t[HL] = t[HR] = lim::k_hip_sit_cdeg;
      plan_joints(kJHips, t, 0, true, (float)lim::k_hip_reflex_sit_dps * 100.0f);
      sit_.phase = 3;
      break;
    }
    case 3:
      if (hips_at(lim::k_hip_sit_cdeg)) { sit_.phase = 4; sit_.t = now_; }
      break;
    case 4:
      if (now_ - sit_.t >= (uint32_t)lim::k_motor_enable_off_after_sit_ms) {
        me_cmd_ = false;
        sit_.running = false;
      }
      break;
  }
}

// ------------------------------------------------------------------ per-motion steps

void Controller::step_motion(int mi) {
  Motion& m = mot_[mi];
  const float accel = (float)lim::k_wheel_accel_mm_s2;
  const float brake = (float)lim::k_wheel_brake_mm_s2;
  switch (m.type) {
    case MotionType::Joint: {
      if (m.phase == 0 && expired(now_, m.t_end) && joints_at_targets(m.mask)) {
        if (m.world_hold) {
          uint8_t others = (uint8_t)(m.mask & ~0x1C);
          if (others) end_resources(mi, others, reason::DONE);
          m.phase = 1;
          m.hold_pitch = in_.pitch_cdeg;
          m.hold_roll = in_.roll_cdeg;
          m.hold_h2 = (int16_t)cmd_[3];
          m.hold_h3 = (int16_t)cmd_[4];
        } else {
          end_resources(mi, m.mask, reason::DONE);
        }
      } else if (m.phase == 1 && in_.imu_ok) {
        // Steady gaze: cancel torso pitch and roll changes with H2 and H3 (simplified; README).
        float t2 = (float)m.hold_h2 - (float)(in_.pitch_cdeg - m.hold_pitch);
        float t3 = (float)m.hold_h3 - (float)(in_.roll_cdeg - m.hold_roll);
        int idx[2] = {3, 4};
        float tv[2] = {t2, t3};
        for (int k = 0; k < 2; ++k) {
          int j = idx[k];
          seg_active_[j] = true;
          seg_from_[j] = cmd_[j];
          seg_to_[j] = soft_clamp(j, tv[k]);
          seg_t0_[j] = now_;
          seg_dur_[j] = 0;
          seg_rate_[j] = 0;
        }
      }
      break;
    }
    case MotionType::Posture:
    case MotionType::DevHip: {
      if (m.phase == kPhPower) {
        me_cmd_ = true;
        if (out_.motor_enable && hips_powered_ok()) {
          m.phase = kPhMove;
          int32_t t[kJoints] = {};
          if (m.type == MotionType::Posture) {
            t[HL] = t[HR] = m.hip_target;
            float rate = (float)lim::k_hip_pose_rate_cdps;
            if (thermal_step_ >= thermal_step::SLOW) rate *= (float)lim::k_thermal_slow_pct / 100.0f;
            plan_joints(kJHips, t, 0, true, rate);
            wmode_ = WheelMode::Comp;
          } else {
            t[HL] = m.hold_h2;
            t[HR] = m.hold_h3;
            plan_joints(kJHips, t, m.t_end, false, 0);
          }
        } else if (now_ - m.phase_t > 500) {
          raise_fault((in_.servo_ok[HL] && in_.servo_ok[HR]) ? faults::WHEEL_BUS : faults::SERVO_BUS,
                      in_.servo_ok[HL] ? (in_.servo_ok[HR] ? -1 : HR) : HL);
        }
      } else if (m.phase == kPhMove) {
        bool arrived = m.type == MotionType::Posture ? hips_at(m.hip_target)
                                                     : joints_at_targets(kJHips);
        if (arrived) {
          if (wmode_ == WheelMode::Comp) wmode_ = WheelMode::Brake;
          m.phase = 0xFF;
          end_resources(mi, m.mask, reason::DONE);
        }
      } else if (m.phase == kPhSitBrake) {
        if (wmode_ != WheelMode::Idle) wmode_ = WheelMode::Brake;
        if (v_c_ == 0 && w_c_ == 0) {
          m.phase = kPhSitHips;
          int32_t t[kJoints] = {};
          t[HL] = t[HR] = lim::k_hip_sit_cdeg;
          float rate = (float)lim::k_hip_pose_rate_cdps;
          if (thermal_step_ >= thermal_step::SLOW) rate *= (float)lim::k_thermal_slow_pct / 100.0f;
          plan_joints(kJHips, t, 0, true, rate);
        }
      } else if (m.phase == kPhSitHips) {
        if (hips_at(lim::k_hip_sit_cdeg)) { m.phase = kPhSitMe; m.phase_t = now_; }
      } else if (m.phase == kPhSitMe) {
        if (now_ - m.phase_t >= (uint32_t)lim::k_motor_enable_off_after_sit_ms) {
          me_cmd_ = false;
          if (m.pose == pose::TUCK) {
            m.phase = kPhTuckNeck;
            int32_t t[kJoints] = {};
            for (int j = 0; j < 6; ++j) t[j] = lim::k_tuck_cdeg[j];
            plan_joints(kResNeckHead, t, 0, false, 0);
          } else {
            m.phase = 0xFF;
            end_resources(mi, m.mask, reason::DONE);
          }
        }
      } else if (m.phase == kPhTuckNeck) {
        if (joints_at_targets(kResNeckHead)) {
          m.phase = 0xFF;
          tuck_ = true;
          end_resources(mi, m.mask, reason::DONE);
        }
      }
      break;
    }
    case MotionType::WheelMove: {
      if (m.phase == 0) {  // turn in place
        float ycap = minf(m.yaw_cap_req, wheel_yaw_cap_dps()) * kDegToRad * kTrack * 0.5f;
        float cur = fabsf_(w_c_);
        float nx = trap_next(cur, ycap, accel, brake, m.turn_total - m.s_done, kDt);
        w_c_ = (float)m.turn_sign * nx;
        v_c_ = 0;
        m.s_done += nx * kDt;
        if (m.s_done >= m.turn_total && nx == 0) { m.phase = 1; m.s_done = 0; }
      } else if (m.phase == 1) {  // straight
        float vcap = minf(m.v_cap_req, m.dist_sign < 0 ? wheel_v_cap_rev() : wheel_v_cap_fwd());
        float cur = fabsf_(v_c_);
        float nx = trap_next(cur, vcap, accel, brake, m.dist_total - m.s_done, kDt);
        v_c_ = (float)m.dist_sign * nx;
        w_c_ = 0;
        m.s_done += nx * kDt;
        if (m.s_done >= m.dist_total && nx == 0) {
          m.phase = 2;
          wmode_ = WheelMode::Idle;
          end_resources(mi, m.mask, reason::DONE);
        }
      }
      break;
    }
    case MotionType::WheelVel: {
      float vmax = wheel_v_cap_fwd(), vmin = -wheel_v_cap_rev();
      float dmax = wheel_yaw_cap_dps() * kDegToRad * kTrack * 0.5f;
      float tv = clampf(m.v_set, vmin, vmax), td = clampf(m.w_set, -dmax, dmax);
      bool over = v_c_ > vmax + 0.01f || v_c_ < vmin - 0.01f || fabsf_(w_c_) > dmax + 0.01f;
      ramp_wheels(tv, td, over ? brake : accel);
      if (m.path >= (float)lim::k_travel_per_command_mm) {
        abort(kResWheels, reason::TRAVEL_CAP, false);  // R7: brake and wait
      }
      break;
    }
    case MotionType::Knock: {
      if (!joints_at_targets(kResNeckHead)) break;
      int32_t t[kJoints] = {};
      for (int j = 0; j < 6; ++j) t[j] = (int32_t)cmd_[j];
      uint32_t half = (uint32_t)lim::k_knock_tap_period_ms / 2;
      if (m.phase == kKnApproach || m.phase == kKnUp) {
        if (m.phase == kKnUp) ++m.taps_done;
        if (m.taps_done < m.taps) {
          t[1] = lim::k_knock_cdeg[1];
          plan_joints(1u << 1, t, half, false, 0);
          m.phase = kKnDown;
        } else {
          for (int j = 0; j < 6; ++j) t[j] = lim::k_neck_rest_cdeg[j];
          plan_joints(kResNeckHead, t, 0, false, 0);
          m.phase = kKnReturn;
        }
      } else if (m.phase == kKnDown) {
        t[1] = lim::k_knock_cdeg[1] - lim::k_knock_lift_cdeg;
        plan_joints(1u << 1, t, half, false, 0);
        m.phase = kKnUp;
      } else if (m.phase == kKnReturn) {
        end_resources(mi, m.mask, reason::DONE);
      }
      break;
    }
    default:
      break;
  }
}

void Controller::motion_step() {
  for (int mi = 0; mi < 8; ++mi)
    if (mot_[mi].used) step_motion(mi);
  step_reflex_sit();
  if (neck_rest_pending_ && !held_) start_neck_rest();
  if (neck_rest_ && !held_ && joints_at_targets(kResCore)) neck_rest_ = false;
  if (held_ && neck_rest_) { neck_rest_ = false; neck_rest_pending_ = true; }
  step_joints();
  if (wmode_ == WheelMode::Backoff && !sit_.running) wmode_ = WheelMode::Brake;
  step_wheels();
  if (owner_[6] >= 0 || owner_[7] >= 0 || sit_.running) last_hw_motion_ = now_;
}

// ------------------------------------------------------------------ output guard

void Controller::output_guard() {
  const bool glide = id_.body_type == body_type::GLIDE;
  const bool rails_blocked = (faults_ & ((1u << faults::STOP_BUTTON) | (1u << faults::BATTERY_CRITICAL))) != 0;
  const bool me_blocked = !glide || id_.status != identity_status::OK || rails_blocked ||
                          (faults_ & (1u << faults::BODY_CHANGED)) || !boot_done_;
  out_.neck_rail = out_.small_servo_rail = boot_done_ && rails_cmd_ && !rails_blocked;
  if (me_blocked) me_cmd_ = false;
  out_.motor_enable = me_cmd_ && !me_blocked;
  if (out_.motor_enable && !me_was_on_) me_on_since_ = now_;
  me_was_on_ = out_.motor_enable;
  if (out_.neck_rail && !rails_were_on_) rail_on_since_ = now_;
  rails_were_on_ = out_.neck_rail;
  for (int j = 0; j < (int)kJoints; ++j) {
    const lim::Joint& L = lim::kJoints[j];
    bool powered = j < 6 ? out_.neck_rail : out_.motor_enable;
    out_.torque_on[j] = powered && !limp_[j];
    float t = soft_clamp(j, cmd_[j]);  // R1: never outside the soft range
    out_.target_cdeg[j] = (int16_t)lroundf(t);
    out_.current_cap_mA[j] = L.current_cap_mA;
    uint16_t tc = L.torque_cap_permille;
    if (j >= 6 && hip_vel_ < -0.5f) tc = L.torque_cap_retract_permille;  // hips retracting
    if (held_ && j < 2) tc = (uint16_t)lim::k_neck_soft_torque_permille;  // R14: neck soft
    out_.torque_cap_permille[j] = tc;
  }
  // Wheels: centre speed and yaw rate inside the table caps, rim acceleration inside the brake rate.
  bool won = out_.motor_enable && !held_ && glide;
  out_.wheel_torque_on = won;
  float l = wheel_v_[0], r = wheel_v_[1];
  if (!won) { l = r = 0; v_c_ = w_c_ = 0; }
  float v = 0.5f * (l + r), d = 0.5f * (r - l);
  v = clampf(v, -(float)lim::k_wheel_speed_rev_mm_s, (float)lim::k_wheel_speed_fwd_confirmed_mm_s);
  float dmax = (float)lim::k_yaw_rate_dps * kDegToRad * kTrack * 0.5f;
  d = clampf(d, -dmax, dmax);
  l = v - d;
  r = v + d;
  if (won) {
    float step = (float)lim::k_wheel_brake_mm_s2 * kDt;
    l = clampf(l, prev_wheel_out_[0] - step, prev_wheel_out_[0] + step);
    r = clampf(r, prev_wheel_out_[1] - step, prev_wheel_out_[1] + step);
  }
  out_.wheel_mm_s[0] = (int16_t)lroundf(l);
  out_.wheel_mm_s[1] = (int16_t)lroundf(r);
  prev_wheel_out_[0] = l;
  prev_wheel_out_[1] = r;
  out_.light_pattern = light_[0];
  out_.light_colour = light_[1];
  out_.light_brightness_pct = light_[2];
  out_.light_param = light_[3];
}

}  // namespace risha
