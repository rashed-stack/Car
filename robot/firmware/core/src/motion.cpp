// Motion layer: joint trajectories, posture sequencer, reflex sit, wheel controller, knock and the
// final output guard (PROTOCOL.md 8, 13.1). Every number comes from the generated limit table.
#include <math.h>

#include "risha/controller.h"

namespace risha {

using namespace msg;

namespace {
inline bool expired(uint32_t now, uint32_t end) { return (int32_t)(now - end) >= 0; }
constexpr float kTrack = (float)lim::k_track_um / 1000.0f;   // mm
constexpr float kRadius = (float)lim::k_wheel_radius_um / 1000.0f;
constexpr float kArm = (float)lim::k_swing_arm_um / 1000.0f;
constexpr float kDegToRad = 0.017453292f;
constexpr int HL = 6, HR = 7;
constexpr uint8_t kJHips = 0xC0;  // joint mask of HL and HR (not the HIPS resource bit)
inline float fabsf_(float x) { return x < 0 ? -x : x; }
inline int32_t iabs32(int32_t x) { return x < 0 ? -x : x; }
inline float clampf(float x, float lo, float hi) { return x < lo ? lo : (x > hi ? hi : x); }
inline float minf(float a, float b) { return a < b ? a : b; }
inline float maxf(float a, float b) { return a > b ? a : b; }
inline float soft_clamp(int j, float v) { return clampf(v, lim::kJoints[j].min_cdeg, lim::kJoints[j].max_cdeg); }
enum : uint8_t {
  kPhPower = 0, kPhMove = 1, kPhSitBrake = 10, kPhSitHips = 11, kPhSitMe = 12, kPhNeckRet = 20, kPhOwnedPath = 21,
  kKnApproach = 0, kKnFinal = 1, kKnPress = 2, kKnLift = 3, kKnReturn = 4,
};
inline bool planned_reason(uint8_t why) {
  return why == reason::HALTED || why == reason::INTENT_EXPIRED || why == reason::LEASE_EXPIRED;
}
inline bool owned_pose(uint8_t p) { return p == pose::TUCK || p == pose::PREEN_LEFT || p == pose::PREEN_RIGHT; }
const int16_t* owned_pose_cdeg(uint8_t p) {
  return p == pose::TUCK ? lim::k_pose_tuck_cdeg : p == pose::PREEN_LEFT ? lim::k_pose_preen_left_cdeg : lim::k_pose_preen_right_cdeg;
}
}  // namespace

// ------------------------------------------------------------------ caps in force

float Controller::joint_cap_cdps(int j) const {
  float c = (float)lim::kJoints[j].speed_cap_dps * 100.0f;
  if (thermal_step_ >= thermal_step::SLOW) c *= (float)lim::k_thermal_slow_pct / 100.0f;
  return c;
}
float Controller::brake_rate() const {
  // slope mode: every brake, planned and emergency, at most rules.slope_mode_brake_mm_s2 (1800 mm/s2)
  return (float)(slope_mode_ ? lim::rules::slope_mode_brake_mm_s2 : lim::k_wheel_brake_mm_s2);
}
float Controller::wheel_v_cap_fwd() const {
  // The confirmed-floor cap (180 mm/s) only while the floor is confirmed (PROTOCOL.md 8.5), else 150 mm/s;
  // in slope mode 120 mm/s and no floor-confirmed boost (rules.slope_mode_boost 0).
  float c = (float)(floor_ok_ && !(slope_mode_ && !lim::rules::slope_mode_boost) ? lim::k_wheel_speed_fwd_confirmed_mm_s
                                                                                 : lim::k_wheel_speed_fwd_mm_s);
  if (slope_mode_ && c > (float)lim::rules::slope_mode_speed_mm_s) c = (float)lim::rules::slope_mode_speed_mm_s;
  if (thermal_step_ >= thermal_step::SLOW) c *= (float)lim::k_thermal_slow_pct / 100.0f;
  return c;
}
float Controller::wheel_v_cap_rev() const {
  float c = (float)lim::k_wheel_speed_rev_mm_s;
  if (thermal_step_ >= thermal_step::SLOW) c *= (float)lim::k_thermal_slow_pct / 100.0f;
  return c;
}
float Controller::wheel_yaw_cap_dps() const {
  // turning on the spot: 50 deg/s, 30 in slope mode
  float c = (float)(slope_mode_ ? lim::rules::slope_mode_spin_dps : lim::k_yaw_rate_dps);
  if (thermal_step_ >= thermal_step::SLOW) c *= (float)lim::k_thermal_slow_pct / 100.0f;
  return c;
}
// The yaw cap as a rim speed (half the speed difference of the wheels), in whole mm/s rounded down.
// The outputs are whole mm/s: a cap of 81.68 mm/s rounded to 82 turned the robot at 65.25 deg/s,
// over the 65 deg/s cap (found by the integration test, scenario b_turn_rate_cap).
static float yaw_rim_cap(float dps) { return floorf(dps * kDegToRad * kTrack * 0.5f); }
// Arc rule (revision C, spec wheels.arc_rule): moving forward and turning at once, the yaw rate at most
// rules.arc_yaw_dps (30 deg/s) and the faster wheel at most the forward cap in force without the floor boost
// (rules.arc_wheel_speed_mm_s 150, 120 in slope mode). Applied to centre speed v and rim difference d (v > 0).
static void arc_limit(float& v, float& d, float fwd_cap_no_boost) {
  const float dmax = yaw_rim_cap((float)lim::rules::arc_yaw_dps);
  d = clampf(d, -dmax, dmax);
  const float vmax = fwd_cap_no_boost - fabsf_(d);
  if (v > vmax) v = vmax < 0 ? 0 : vmax;
}

// ------------------------------------------------------------------ resources

int Controller::alloc_motion() {
  for (int i = 0; i < 8; ++i)
    if (!mot_[i].used) return i;
  return -1;  // cannot happen: at most one motion per resource and eight resources
}

void Controller::take_over(uint8_t mask) {
  takeover_mask_ = mask;
  for (unsigned r = 0; r < kResources; ++r)
    if ((mask & (1u << r)) && owner_[r] >= 0) {
      int mi = owner_[r];
      end_resources(mi, (uint8_t)(mot_[mi].mask & mask), reason::SUPERSEDED);
    }
  takeover_mask_ = 0;
  if (mask & kResNeckHead) {
    // An accepted command that moves N1 to H3 ends a spine-owned posture (PROTOCOL.md 8.4). The
    // command that starts a new spine-owned sequence sets these again.
    owned_posture_ = 0;
    owned_path_ = 0;
    seq_path_.active = false;
  }
}

int32_t Controller::motion_a(const Motion& m) const {
  switch (m.type) {
    case MotionType::WheelMove:
    case MotionType::WheelVel: return (int32_t)lroundf(m.meas_dist);
    case MotionType::Posture: {
      if (m.phase == 0xFF) return m.pose;  // finished
      return posture_;
    }
    case MotionType::Knock: return m.contacts;  // taps in which contact was found
    default: return 0;
  }
}

void Controller::stop_resource(uint8_t mask, uint8_t why) {
  for (int j = 0; j < 6; ++j)
    if (mask & (1u << j)) seg_active_[j] = false;  // stop within one tick, hold the commanded position
  if (mask & kResHips) seg_active_[HL] = seg_active_[HR] = false;  // the hips stop where they are and hold
  if (mask & kResWheels) {
    // Section 8.1: planned stop (HALT, expiry; and a POSTURE taking the wheels over), planned slowing
    // (end of a move, TRAVEL_CAP), emergency stop for everything else.
    StopKind k = StopKind::Emergency;
    if (planned_reason(why) || why == reason::SUPERSEDED) k = StopKind::Planned;
    else if (why == reason::DONE || why == reason::TRAVEL_CAP) k = StopKind::Slowing;
    if (wmode_ != WheelMode::Idle && wmode_ != WheelMode::Backoff) brake(k);
  }
}

void Controller::brake(StopKind k) {
  if (wmode_ == WheelMode::Backoff) return;  // the reflex sit's own sequence
  const bool moving = v_c_ != 0 || w_c_ != 0;
  if (wmode_ != WheelMode::Brake) {
    wmode_ = WheelMode::Brake;
    stop_kind_ = k;
    stop_t0_ = now_;
  } else if ((int)k < (int)stop_kind_) {  // Emergency < Planned < Slowing: only ever harder
    stop_kind_ = k;
    stop_t0_ = now_;
  }
  if (k == StopKind::Emergency && moving) estop_wheels_ = true;
}

void Controller::finish_wheels(int mi) {
  Motion& m = mot_[mi];
  int32_t b = (int32_t)lroundf(m.meas_heading * 5729.578f);
  event(event::MOTION_END, m.ending, m.mask, m.cmd_id, m.cmd_seq, motion_a(m), b);
  for (unsigned r = 0; r < kResources; ++r)
    if (m.mask & (1u << r)) owner_[r] = -1;
  m.mask = 0;
  m.used = false;
}

void Controller::end_resources(int mi, uint8_t mask, uint8_t why) {
  Motion& m = mot_[mi];
  uint8_t em = (uint8_t)(m.mask & mask);
  if (!em) return;
  const bool wheel = m.type == MotionType::WheelMove || m.type == MotionType::WheelVel;
  uint8_t ev_why = why;
  if (wheel && m.ending) {
    ev_why = m.ending;  // ended already (planned stop); anything else now just reports it
  } else if (wheel && planned_reason(why) && (v_c_ != 0 || w_c_ != 0)) {
    // A planned stop: the brake rate ramps up over planned_stop_ramp_ms and MOTION_END comes when the
    // wheels are at rest (scn_b_planned_stop_ramp). The motion keeps the wheels until then.
    m.ending = why;
    m.intent_applies = false;
    brake(StopKind::Planned);
    return;
  }
  int32_t b = 0;
  if (wheel) b = (int32_t)lroundf(m.meas_heading * 5729.578f);
  // I-6: an abandoned posture change reports the posture after the tick's actions.
  const bool fix = m.type == MotionType::Posture && m.phase != 0xFF;
  event(event::MOTION_END, ev_why, em, m.cmd_id, m.cmd_seq, motion_a(m), b, fix);
  for (unsigned r = 0; r < kResources; ++r)
    if (em & (1u << r)) owner_[r] = -1;
  m.mask = (uint8_t)(m.mask & ~em);
  if (why != reason::DONE) stop_resource(em, why);
  if (why != reason::DONE && (m.type == MotionType::Knock || (m.type == MotionType::Posture && owned_pose(m.pose)))) {
    seq_path_.active = false;
    if (m.type == MotionType::Knock) {
      // 8.7: a knock that ends early returns the neck to rest along the line it came by (the joints a
      // new command takes over excepted).
      knock_soft_ = false;
      uint8_t ret = (uint8_t)(em & kResNeckHead & ~takeover_mask_);
      if (ret) start_neck_return(ret);
    }
    // An interrupted TUCK or PREEN holds the neck where it is on its CAD-checked line (SPEC_ISSUES B-8);
    // POSTURE SIT, STOP or R17 bring it back.
  }
  if (!m.mask) m.used = false;
}

uint8_t Controller::abort(uint8_t mask, uint8_t why, bool revoke) {
  uint8_t stopped = 0;
  // oldest motion first
  for (;;) {
    int best = -1;
    for (int mi = 0; mi < 8; ++mi)
      if (mot_[mi].used && (mot_[mi].mask & mask) && (best < 0 || mot_[mi].order < mot_[best].order)) best = mi;
    if (best < 0) break;
    uint8_t em = (uint8_t)(mot_[best].mask & mask);
    stopped |= em;
    // A planned stop in progress is reported now with its own reason; the wheels brake as `why` says.
    end_resources(best, em, why);
  }
  if (revoke)
    for (unsigned r = 0; r < kResources; ++r)
      if (mask & (1u << r)) lease_valid_[r] = false;
  return stopped;
}

void Controller::expire(int mi, uint8_t mask, uint8_t why) {
  Motion& m = mot_[mi];
  bool posture_change = m.type == MotionType::Posture && (mask & kResHips);
  end_resources(mi, mask, why);
  // 8.4: abandon the change and sit (a no-op when already seated)
  if (posture_change) start_reflex_sit(false, 0);
}

void Controller::reflex(uint8_t why, uint8_t mask, int32_t a, int32_t b) { event(event::REFLEX, why, mask, 0, 0, a, b); }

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

// P-02: the hips as measured, both answering and both within hip_pose_tolerance of the target.
bool Controller::hips_measured_at(int32_t target) const {
  const float tol = (float)lim::k_hip_pose_tolerance_cdeg;
  for (int j = HL; j <= HR; ++j)
    if (!in_.servo_ok[j] || fabsf_((float)in_.servo_pos_cdeg[j] - (float)target) > tol) return false;
  return true;
}

int Controller::hip_lagging() const {
  float e[2];
  for (int k = 0; k < 2; ++k) e[k] = in_.servo_ok[HL + k] ? fabsf_((float)in_.servo_pos_cdeg[HL + k] - cmd_[HL + k]) : 1e9f;
  const float tol = (float)lim::k_hip_pose_tolerance_cdeg;
  bool l = e[0] > tol, r = e[1] > tol;
  return l && !r ? HL : (r && !l ? HR : -1);
}

// Q5 (P-07), revision C (PROTOCOL.md 13.5, ref_codec.backoff_mm): the back-off by the posture the robot is in
// when the cliff is seen (rules.backoff_*_mm, lowered by cfg backoff_mm), and in reverse only inside the
// retrace allowance; with no allowance only when rules.backoff_no_allowance_enabled (bench gate, 0).
uint16_t Controller::backoff_limit_mm(int dir) const {
  const uint16_t* b = cfg_.backoff_mm;
  int32_t v;
  switch (posture_) {
    case posture::SIT: v = lim::rules::backoff_sit_mm; if (b[0] < v) v = b[0]; break;
    case posture::STAND: v = lim::rules::backoff_stand_mm; if (b[1] < v) v = b[1]; break;
    case posture::TALL: v = lim::rules::backoff_tall_mm; if (b[2] < v) v = b[2]; break;
    default: v = 0; break;  // the owned poses and a posture change: the wheels do not move by themselves
  }
  if (dir > 0) return (uint16_t)v;
  const int32_t allow = (int32_t)retrace_mm_;
  if (allow > 0) return (uint16_t)(v < allow ? v : allow);
  return (uint16_t)(lim::rules::backoff_no_allowance_enabled ? v : 0);
}

void Controller::step_joints() {
  float new_hip = cmd_[HL];
  for (int j = 0; j < (int)kJoints; ++j) {
    if (!has_cmd_[j]) { cmd_[j] = in_.servo_pos_cdeg[j]; has_cmd_[j] = true; }
    if (held_) { seg_active_[j] = false; continue; }  // R14: no joint is driven anywhere
    float desired = cmd_[j];
    bool seg_over = false;
    if (seg_active_[j]) {
      uint32_t el = now_ - seg_t0_[j];
      if (el >= seg_dur_[j]) {
        desired = seg_to_[j];
        seg_over = true;
      } else {
        desired = seg_from_[j] + (seg_to_[j] - seg_from_[j]) * ((float)el / (float)seg_dur_[j]);
      }
    }
    // The rate limit of this tick: the segment's own rate when it has one (reflex sit 45 deg/s, not
    // slowed by the thermal step; posture hip rate, halved at SLOW; knock final approach 10 deg/s),
    // else the cap in force. Never above the table cap (R2).
    const float table = (float)lim::kJoints[j].speed_cap_dps * 100.0f;
    float cap = seg_rate_[j] > 0 ? minf(seg_rate_[j], table) : joint_cap_cdps(j);
    float step = cap * dt_;
    float d = clampf(desired - cmd_[j], -step, step);
    cmd_[j] = soft_clamp(j, cmd_[j] + d);
    // P-01: a segment ends when the rate-limited command has arrived at its end, not when the clock
    // says it should have (a late tick must not leave the joint short of its target for ever).
    if (seg_over && fabsf_(cmd_[j] - seg_to_[j]) < 0.5f) seg_active_[j] = false;
  }
  hip_vel_ = (cmd_[HL] - new_hip) / dt_;
}

// Per-tick envelope guard (PROTOCOL.md 8.12): if the commanded N1..H3 point has left the envelope,
// every JOINT_MOVE running on N1..H3 ends (reason OUT_OF_ENVELOPE, oldest first) and those joints hold
// the last point, which was inside. Not for spine-owned sequences, R17's return or with the jumper.
void Controller::envelope_guard(const float* prev) {
  if (cfg_.dev_build && in_.dev_jumper) return;
  if (owned_path_ || neck_rest_ || seq_path_.active) return;
  bool any = false;
  for (const Motion& m : mot_)
    if (m.used && m.type == MotionType::Joint && (m.mask & kResNeckHead)) any = true;
  if (!any) return;
  int32_t p[5];
  for (int j = 0; j < 5; ++j) p[j] = (int32_t)lroundf(cmd_[j]);
  if (!envelope_violation(p)) return;
  for (int j = 0; j < 5; ++j) {
    cmd_[j] = prev[j];
    seg_active_[j] = false;
  }
  for (;;) {
    int best = -1;
    for (int mi = 0; mi < 8; ++mi) {
      const Motion& m = mot_[mi];
      if (m.used && m.type == MotionType::Joint && (m.mask & kResNeckHead) && (best < 0 || m.order < mot_[best].order))
        best = mi;
    }
    if (best < 0) break;
    end_resources(best, mot_[best].mask, reason::OUT_OF_ENVELOPE);
  }
}

// ------------------------------------------------------------------ neck paths

void Controller::path_start(NeckPath& p, const int32_t* to, bool via_approach, uint8_t jmask) {
  p = NeckPath();
  p.active = true;
  p.jmask = jmask;
  bool at_rest = true;
  for (int j = 0; j < 5; ++j)
    if ((jmask & (1u << j)) && fabsf_(cmd_[j] - (float)lim::k_pose_rest_cdeg[j]) > 0.5f) at_rest = false;
  if (via_approach && !at_rest) {
    for (int j = 0; j < 5; ++j) p.wp[p.n][j] = lim::k_pose_rest_cdeg[j];
    p.wp[p.n][5] = (int32_t)cmd_[5];
    ++p.n;
  }
  for (int j = 0; j < 5; ++j) p.wp[p.n][j] = to[j];
  p.wp[p.n][5] = (int32_t)cmd_[5];
  ++p.n;
  p.i = 0;
  int32_t t[kJoints] = {};
  for (int j = 0; j < 6; ++j) t[j] = p.wp[0][j];
  plan_joints(jmask, t, 0, false, 0);
}

bool Controller::path_step(NeckPath& p) {
  if (!p.active) return true;
  if (!joints_at_targets(p.jmask)) return false;
  if (++p.i < p.n) {
    int32_t t[kJoints] = {};
    for (int j = 0; j < 6; ++j) t[j] = p.wp[p.i][j];
    plan_joints(p.jmask, t, 0, false, 0);
    return false;
  }
  p.active = false;
  return true;
}

// ------------------------------------------------------------------ wheels

void Controller::ramp_wheels(float tv, float td, float accel) {
  float dv = tv - v_c_, dd = td - w_c_;
  float tot = fabsf_(dv) + fabsf_(dd);
  float lim_ = accel * dt_;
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
  const float brake_r = brake_rate();
  // torso pitch rate (IMU), for the wheel hold
  if (in_.imu_ok && pitch_prev_ok_ && dt_ > 0) {
    float r = (float)(in_.pitch_cdeg - pitch_prev_) / dt_;
    pitch_rate_ += 0.5f * (r - pitch_rate_);
  } else {
    pitch_rate_ = 0;
  }
  pitch_prev_ = in_.pitch_cdeg;
  pitch_prev_ok_ = in_.imu_ok;
  // Odometry from the measured wheel speeds, which are the result of last tick's output. Posture
  // compensation is not odometry (section 19, I-3).
  {
    float v = 0.5f * (in_.wheel_mm_s[0] + in_.wheel_mm_s[1]);
    float w = (in_.wheel_mm_s[1] - in_.wheel_mm_s[0]) / kTrack;
    // P-04: R7 counts the larger of the measured and the commanded travel, so encoders that read low
    // (stuck, wrong scale) cannot stretch a velocity run past the cap. The commanded speed of the
    // interval just ended is the last output.
    const float v_cmd = 0.5f * (prev_wheel_out_[0] + prev_wheel_out_[1]);
    // STATE reports the body's speed (MESSAGES.md wheel_v_mm_s): the hub speed of a wheel hold is the
    // posture's, not travel (I-3), so it is taken out of the reported speed as it is out of odometry.
    posture_v_mm_s_ = comp_out_ ? v_cmd : 0.0f;
    if (!comp_out_) {
      odom_h_ += w * dti_;
      odom_x_ += v * cosf(odom_h_) * dti_;
      odom_y_ += v * sinf(odom_h_) * dti_;
      for (auto& m : mot_)
        if (m.used && (m.type == MotionType::WheelMove || m.type == MotionType::WheelVel)) {
          m.meas_dist += v * dti_;
          m.meas_heading += w * dti_;
          m.path += maxf(fabsf_(v), fabsf_(v_cmd)) * dti_;
        }
    }
  }
  if (held_ || !out_.motor_enable || id_.body_type != body_type::GLIDE) {
    v_c_ = w_c_ = 0;
    if (wmode_ != WheelMode::Move && wmode_ != WheelMode::Vel) wmode_ = WheelMode::Idle;
  } else if (wmode_ == WheelMode::Idle || wmode_ == WheelMode::Brake) {
    float a = brake_r;
    if (wmode_ == WheelMode::Brake && stop_kind_ == StopKind::Planned) {
      // the deceleration rises in a straight line from 0 to the brake rate over planned_stop_ramp_ms
      float el = (float)(now_ - stop_t0_ + dt_ms_);
      float k = el / (float)lim::k_planned_stop_ramp_ms;
      a = brake_r * (k > 1.0f ? 1.0f : k);
    } else if (wmode_ == WheelMode::Brake && stop_kind_ == StopKind::Slowing) {
      a = (float)lim::k_wheel_accel_mm_s2;
    }
    ramp_wheels(0, 0, a);
    if (v_c_ == 0 && w_c_ == 0) wmode_ = WheelMode::Idle;
  } else if (wmode_ == WheelMode::Comp) {
    // Wheel hold (revision C, spec posture.wheel_hold): during every hip move each drive wheel keeps its
    // angle in the world: the hub speed is offset by minus the hip rate and minus the torso pitch rate,
    // so the tyres do not roll. As a rim speed: -r * (hip rate + pitch rate). Replaces the revision B
    // compensation -(L sin(theta) + r) * dtheta/dt, which let the tyres roll with the arm (audit A1).
    float tv = -kRadius * (hip_vel_ + pitch_rate_) / 100.0f * kDegToRad;
    v_c_ = tv;  // a hold follows the arm at once (no ramp: a ramp is the roll the hold prevents)
    w_c_ = 0;
  }
  // Move, Vel and Backoff set v_c_/w_c_ in their own step.
  wheel_v_[0] = v_c_ - w_c_;
  wheel_v_[1] = v_c_ + w_c_;
  if (wmode_ == WheelMode::Comp) comp_out_ = true;
  else if (wmode_ == WheelMode::Backoff) comp_out_ = false;
  // A drive accepted while a wheel hold's last mm/s are still braking out does not start before the wheel
  // start settle is over (that wait restarts with every hip move): the braking out is still the posture's, so
  // it stays out of odometry and of STATE's reported speed until rest (CHECK-MIND M5).
  else if ((wmode_ == WheelMode::Move || wmode_ == WheelMode::Vel) && !(comp_out_ && settling())) comp_out_ = false;
  else if (v_c_ == 0 && w_c_ == 0) comp_out_ = false;
  // (Brake after a compensation keeps comp_out_ until rest: that motion is still the posture's.)
}

// One trapezoid step on a scalar speed: returns the next speed magnitude. Above the cap (a cap that
// dropped: floor lost, thermal step) it comes down at the brake rate; it slows for the end at accel.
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
  m.order = ++motion_order_;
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
  const bool was_owned = owned_path_ != 0;
  const bool own = owned_pose(c.pose);
  uint8_t uses = kResHips | kResWheels;
  if (own || (c.pose == pose::SIT && was_owned)) uses |= kResNeckHead;
  take_over(uses);
  int mi = alloc_motion();
  Motion& m = mot_[mi];
  m = Motion();
  m.used = true;
  m.order = ++motion_order_;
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
  const bool glide = id_.body_type == body_type::GLIDE;
  const bool seated = !glide || !out_.motor_enable;
  if (c.pose != pose::STAND) retrace_clear();  // 13.4: a commanded sit, tuck or preen, and TALL
  if (c.pose == pose::SIT) {
    m.intent_applies = false;  // a change to SIT needs no renewal
    if (was_owned) {
      // 8.4: N1..H3 back to rest along the line the posture came by, then sit
      start_neck_return(kResNeckHead);
      m.phase = kPhNeckRet;
    } else if (seated) {
      m.phase = 0xFF;
      end_resources(mi, m.mask, reason::DONE);
    } else {
      m.phase = kPhSitBrake;
    }
  } else if (own) {
    m.lease_mask = kResNeckHead;
    if (seated) {
      m.phase = kPhOwnedPath;
      int32_t to[5];
      for (int j = 0; j < 5; ++j) to[j] = owned_pose_cdeg(c.pose)[j];
      path_start(seq_path_, to, true, kResNeckHead);
      owned_path_ = c.pose;
    } else {
      m.phase = kPhSitBrake;
    }
  } else {
    m.lease_mask = kResHips | kResWheels;
    m.hip_target = c.pose == pose::TALL ? lim::k_hip_tall_cdeg : lim::k_hip_stand_cdeg;
    m.phase = kPhPower;
  }
}

uint16_t Controller::start_wheel_move(const WheelMove& c, uint8_t seq) {
  uint16_t det = 0;
  // caps as ref_codec.wheel_command_check: reverse 50, slope 120, else 180 confirmed or 150; spin 50 (30 slope)
  float vcap = c.distance_mm < 0 ? wheel_v_cap_rev() : wheel_v_cap_fwd();
  float ycap = wheel_yaw_cap_dps();
  if (c.distance_mm != 0 && (float)c.speed_mm_s > vcap) det |= (uint16_t)(1u << clamp_detail_wheels::SPEED);
  if (c.turn_cdeg != 0 && (float)c.yaw_rate_dps > ycap) det |= (uint16_t)(1u << clamp_detail_wheels::YAW_RATE);
  take_over(kResWheels);
  int mi = alloc_motion();
  Motion& m = mot_[mi];
  m = Motion();
  m.used = true;
  m.order = ++motion_order_;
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
  // caps as ref_codec.wheel_command_check: an arc (v > 0 and yaw) 150 mm/s (120 slope), 30 deg/s, no boost
  const bool arc = c.v_mm_s > 0 && c.yaw_rate_cdps != 0;
  float fcap = wheel_v_cap_fwd();
  float ycap = wheel_yaw_cap_dps();
  if (arc) {
    float a = (float)(slope_mode_ ? lim::rules::slope_mode_speed_mm_s : lim::rules::arc_wheel_speed_mm_s);
    if (thermal_step_ >= thermal_step::SLOW) a *= (float)lim::k_thermal_slow_pct / 100.0f;
    fcap = minf(fcap, a);
    ycap = minf(ycap, (float)lim::rules::arc_yaw_dps);
  }
  if (c.v_mm_s > 0 && (float)c.v_mm_s > fcap) det |= (uint16_t)(1u << clamp_detail_wheels::SPEED);
  if (c.v_mm_s < 0 && (float)(-c.v_mm_s) > wheel_v_cap_rev()) det |= (uint16_t)(1u << clamp_detail_wheels::SPEED);
  int yaw = c.yaw_rate_cdps < 0 ? -c.yaw_rate_cdps : c.yaw_rate_cdps;
  if ((float)yaw > ycap * 100.0f) det |= (uint16_t)(1u << clamp_detail_wheels::YAW_RATE);
  int mi = owner_[7];
  if (mi >= 0 && mot_[mi].type == MotionType::WheelVel && !mot_[mi].ending) {
    // A later frame of the same run: new set-point, new intent (while slowing for the travel cap it
    // cannot raise the speed: step_motion keeps slowing).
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
  m.order = ++motion_order_;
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

#if RISHA_WITH_KNOCK
void Controller::start_knock(const Knock& c, uint8_t seq) {
  take_over(kResNeckHead);
  int mi = alloc_motion();
  Motion& m = mot_[mi];
  m = Motion();
  m.used = true;
  m.order = ++motion_order_;
  m.type = MotionType::Knock;
  m.cmd_id = ID_KNOCK;
  m.cmd_seq = seq;
  m.mask = m.lease_mask = kResNeckHead;
  m.intent_end = now_ + c.ttl_ms;
  m.taps = c.taps;
  m.phase = kKnApproach;
  for (unsigned r = 0; r < 5; ++r) owner_[r] = (int8_t)mi;
  // 8.7 step 2: one straight line (via rest) to the approach point, the knock pose with N1 short.
  int32_t to[5];
  for (int j = 0; j < 5; ++j) to[j] = lim::k_pose_knock_cdeg[j];
  to[0] -= lim::k_knock_approach_cdeg;
  path_start(seq_path_, to, true, kResNeckHead);
  owned_path_ = 0xFE;
}

#endif  // RISHA_WITH_KNOCK
#if defined(RISHA_WITH_DEV_HIP) && RISHA_WITH_DEV_HIP  // P-15: development images only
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
  m.order = ++motion_order_;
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
#endif

// ------------------------------------------------------------------ reflex sequences

void Controller::start_reflex_sit(bool backoff_allowed, int dir, bool lower_only) {
  // observer (last_edge_backoff_dir): the direction this sit is given, before the posture's figure and before any
  // early return, so a reflex that decided some other way than edge_backoff_dir shows here (CHECK-MIND M204)
  if (backoff_allowed) edge_dir_last_ = (int8_t)dir;
  // already seated; !me_cmd_: MOTOR_ENABLE goes low this tick (a fault turned the outputs off)
  if (id_.body_type != body_type::GLIDE || !out_.motor_enable || !me_cmd_) return;
  if (held_) { if (!lower_only) sit_.pending = true; return; }
  if (sit_.running) {
    // a sit asked for twice runs once; a real sit takes over a slope-mode lowering at once
    if (sit_.lower && !lower_only) {
      sit_.lower = false;
      if (sit_.phase >= 2) sit_.phase = 2;
    }
    return;
  }
  sit_ = Sit();
  sit_.running = true;
  sit_.lower = lower_only;
  sit_.lower_to = lim::k_hip_stand_cdeg;
  sit_.phase = 0;
  sit_.t = now_;
  sit_.backoff_max = backoff_allowed ? backoff_limit_mm(dir) : 0;
  sit_.backoff_dir = backoff_allowed && sit_.backoff_max > 0 ? dir : 0;
  sit_.row = dir > 0 ? 1 : 0;  // a forward back-off means the stern row triggered
  if (wmode_ == WheelMode::Backoff) wmode_ = WheelMode::Brake;
  brake(StopKind::Emergency);  // 13.1 step 1: an emergency stop
  if (sit_.backoff_dir) estop_wheels_ = true;  // the back-off is part of the emergency stop (8.1)
  seg_active_[HL] = seg_active_[HR] = false;
}

void Controller::start_neck_return(uint8_t jmask) {
  owned_posture_ = 0;  // a command or reflex that moves N1..H3 ends the reported spine-owned posture
  if (held_) {
    neck_rest_pending_ = true;
    neck_rest_pending_mask_ |= jmask;
    return;
  }
  neck_rest_ = true;
  neck_rest_mask_ |= jmask;
  int32_t t[kJoints] = {};
  for (int j = 0; j < 6; ++j) t[j] = lim::k_neck_rest_cdeg[j];
  plan_joints(jmask, t, 0, false, 0);  // one straight line, all joints arriving together
}

void Controller::start_neck_rest() {
  seq_path_.active = false;
  knock_soft_ = false;
  start_neck_return(kResCore);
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
    case 0:  // brake (emergency)
      if (wmode_ != WheelMode::Brake && wmode_ != WheelMode::Idle) brake(StopKind::Emergency);
      if (v_c_ == 0 && w_c_ == 0) {
        sit_.phase = sit_.backoff_dir ? 1 : 2;
        sit_.backoff_done = 0;
      }
      break;
    case 1: {  // back off, at most backoff_max (Q5), stop early on floor again or the other row
      wmode_ = WheelMode::Backoff;
      float rem = (float)sit_.backoff_max - sit_.backoff_done;
      // reversing: the bow or side row triggered (spec cliff.backoff_rule: a forward stop on the bow or side
      // row); forward: the stern row. Stop as soon as the triggered rows read floor or another row triggers.
      uint8_t trig_row = sit_.backoff_dir < 0 ? (uint8_t)(kRowBow | kRowSide) : kRowStern;
      uint8_t other = sit_.backoff_dir < 0 ? kRowStern : (uint8_t)(kRowBow | kRowSide);
      if (!(cliff_row_bits_ & trig_row) || (cliff_row_bits_ & other)) rem = 0;
      float cur = fabsf_(v_c_);
      // P-17: the reverse cap in force (halved at thermal SLOW), the same cap output_guard applies.
      const float vcap = sit_.backoff_dir < 0 ? wheel_v_cap_rev() : minf(wheel_v_cap_rev(), wheel_v_cap_fwd());
      float nx = trap_next(cur, vcap, accel, brake_rate(), rem, dt_);
      ramp_wheels((float)sit_.backoff_dir * nx, 0, rem <= 0 ? brake_rate() : accel);
      sit_.backoff_done += fabsf_(v_c_) * dt_;
      if (rem <= 0 && v_c_ == 0) { sit_.phase = 2; wmode_ = WheelMode::Idle; }
      break;
    }
    case 2: {  // hips to the sit angle at the reflex rate (slope-mode lowering: to STAND at the posture rate)
      wmode_ = WheelMode::Comp;  // wheel hold during the hip move (spec posture.wheel_hold)
      int32_t t[kJoints] = {};
      float T;
      if (sit_.lower) {
        t[HL] = t[HR] = sit_.lower_to;
        float rate = (float)lim::k_hip_pose_rate_cdps;
        if (thermal_step_ >= thermal_step::SLOW) rate *= (float)lim::k_thermal_slow_pct / 100.0f;
        T = plan_joints(kJHips, t, 0, true, rate);
      } else {
        t[HL] = t[HR] = lim::k_hip_sit_cdeg;
        T = plan_joints(kJHips, t, 0, true, (float)lim::k_hip_reflex_sit_dps * 100.0f);
      }
      sit_.planned = now_ + (uint32_t)T;
      sit_.deadline = sit_.planned + kSitArriveMarginMs;
      sit_.late = false;
      sit_.prog_ref[0] = in_.servo_pos_cdeg[HL];
      sit_.prog_ref[1] = in_.servo_pos_cdeg[HR];
      sit_.prog_t = now_;
      sit_.phase = 3;
      break;
    }
    case 3: {
      if (sit_.lower) {
        if (hips_at(sit_.lower_to) && (hips_measured_at(sit_.lower_to) || expired(now_, sit_.deadline))) {
          brake(StopKind::Settle);  // the hold ends
          sit_.running = false;
          sit_.lower = false;
        }
        break;
      }
      // P-02: seated only when the hips are measured at the sit angle, not when the command is there.
      // Past the deadline: SERVO_STALL for the lagging hip (once), and the hips stay powered and
      // commanded to sit while they still move. If a hip servo does not answer the hips cannot be
      // measured: then, past the deadline, the command is all there is to go by.
      // Q2 (spec posture.sit_done_rule): MOTOR_ENABLE goes low at the latest, never before the deadline,
      // when a hip moved under 1 deg in sit_no_progress_ms, a hip went limp, or sit_give_up_ms after the
      // planned arrival.
      for (int k = 0; k < 2; ++k)
        if (iabs32(in_.servo_pos_cdeg[HL + k] - sit_.prog_ref[k]) >= kSitProgressCdeg) {
          sit_.prog_ref[0] = in_.servo_pos_cdeg[HL];
          sit_.prog_ref[1] = in_.servo_pos_cdeg[HR];
          sit_.prog_t = now_;
          break;
        }
      const bool past = expired(now_, sit_.deadline);
      const bool give_up = past && (now_ - sit_.prog_t >= kSitNoProgressMs || limp_[HL] || limp_[HR] ||
                                    expired(now_, sit_.planned + kSitGiveUpMs));
      if (hips_at(lim::k_hip_sit_cdeg)) {
        const bool measurable = in_.servo_ok[HL] && in_.servo_ok[HR];
        if (hips_measured_at(lim::k_hip_sit_cdeg) || (past && !measurable)) {
          sit_.phase = 4;
          sit_.t = now_;
          brake(StopKind::Settle);
          break;
        } else if (past && !sit_.late) {
          sit_.late = true;
          raise_fault(faults::SERVO_STALL, hip_lagging());
        }
      }
      if (give_up && sit_.running) {
        me_cmd_ = false;  // rests unpowered where the hips stopped
        sit_.running = false;
        brake(StopKind::Settle);
      }
      break;
    }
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
  const float brake_r = brake_rate();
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
          // P-13 (Q6): the hips wait until the wheels are at rest. A posture that takes the wheels
          // over from a drive has started a planned stop (take_over, SUPERSEDED); raising the hips
          // while still rolling at up to 250 mm/s moves the body's centre of mass at speed.
          if (v_c_ != 0 || w_c_ != 0) {
            if (wmode_ != WheelMode::Brake) brake(StopKind::Planned);
            m.phase_t = now_;
            break;
          }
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
          if (wmode_ == WheelMode::Comp) brake(StopKind::Settle);
          m.phase = 0xFF;
          end_resources(mi, m.mask, reason::DONE);
        }
      } else if (m.phase == kPhNeckRet) {
        if (!neck_rest_ && !neck_rest_pending_) {
          bool seated = id_.body_type != body_type::GLIDE || !out_.motor_enable;
          if (seated) {
            m.phase = 0xFF;
            end_resources(mi, m.mask, reason::DONE);
          } else {
            m.phase = kPhSitBrake;
          }
        }
      } else if (m.phase == kPhSitBrake) {
        if (wmode_ != WheelMode::Idle) brake(StopKind::Planned);
        if (v_c_ == 0 && w_c_ == 0) {
          m.phase = kPhSitHips;
          int32_t t[kJoints] = {};
          t[HL] = t[HR] = lim::k_hip_sit_cdeg;
          float rate = (float)lim::k_hip_pose_rate_cdps;
          if (thermal_step_ >= thermal_step::SLOW) rate *= (float)lim::k_thermal_slow_pct / 100.0f;
          float T = plan_joints(kJHips, t, 0, true, rate);
          m.t_end = now_ + (uint32_t)T + kSitArriveMarginMs;
          wmode_ = WheelMode::Comp;  // wheel hold during the hip move (spec posture.wheel_hold)
        }
      } else if (m.phase == kPhSitHips) {
        // P-02, as in the reflex sit: the measured hips decide. Past the deadline SERVO_STALL ends this
        // motion and the reflex sit takes over (it waits for the measured hips the same way).
        if (hips_at(lim::k_hip_sit_cdeg)) {
          const bool measurable = in_.servo_ok[HL] && in_.servo_ok[HR];
          const bool past = expired(now_, m.t_end);
          if (hips_measured_at(lim::k_hip_sit_cdeg) || (past && !measurable)) {
            m.phase = kPhSitMe;
            m.phase_t = now_;
            if (wmode_ == WheelMode::Comp) brake(StopKind::Settle);
          } else if (past) {
            raise_fault(faults::SERVO_STALL, hip_lagging());
            break;  // the fault ended this motion
          }
        }
      } else if (m.phase == kPhSitMe) {
        if (now_ - m.phase_t >= (uint32_t)lim::k_motor_enable_off_after_sit_ms) {
          me_cmd_ = false;
          if (owned_pose(m.pose)) {
            m.phase = kPhOwnedPath;
            int32_t to[5];
            for (int j = 0; j < 5; ++j) to[j] = owned_pose_cdeg(m.pose)[j];
            path_start(seq_path_, to, true, kResNeckHead);
            owned_path_ = m.pose;
          } else {
            m.phase = 0xFF;  // I-2: the sit ends in the tick MOTOR_ENABLE goes low
            end_resources(mi, m.mask, reason::DONE);
          }
        }
      } else if (m.phase == kPhOwnedPath) {
        if (path_step(seq_path_)) {
          m.phase = 0xFF;
          owned_posture_ = m.pose;
          end_resources(mi, m.mask, reason::DONE);
        }
      }
      break;
    }
    case MotionType::WheelMove: {
      if (m.ending) break;  // planned stop: step_wheels brakes, motion_step reports it at rest
      // wheel start settle (spec slope_mode.entry_rule): a drive does not start until the slope figure has
      // been valid for wheel_start_settle_ms after power-up, a set-down, a body change or a hip move
      // (also when the drive is running but the wheels are at rest: a stream at zero that asks to move again)
      if (!m.started || (v_c_ == 0 && w_c_ == 0)) {
        // the wheels stay at rest (a wheel hold's last few mm/s are braked out) until the wait is over
        if (settling()) { ramp_wheels(0, 0, brake_r); break; }
        m.started = true;
      }
      if (m.phase == 0) {  // turn in place
        // Taking over from a wheel motion still running (8.1, 8.5; brain FIRMWARE_FINDINGS F-1):
        // brake what does not belong to the turn first, never faster than the brake rate, and
        // count none of it as turn. Then speed up at wheel_accel only.
        if (v_c_ != 0) { ramp_wheels(0, w_c_, brake_r); break; }
        if (w_c_ * (float)m.turn_sign < 0) { ramp_wheels(0, 0, brake_r); break; }
        float ycap = yaw_rim_cap(minf(m.yaw_cap_req, wheel_yaw_cap_dps()));
        float cur = fabsf_(w_c_);
        float nx = trap_next(cur, ycap, accel, brake_r, m.turn_total - m.s_done, dt_);
        w_c_ = (float)m.turn_sign * nx;
        v_c_ = 0;
        m.s_done += nx * dt_;
        if (m.s_done >= m.turn_total && nx == 0) { m.phase = 1; m.s_done = 0; }
      } else if (m.phase == 1) {  // straight
        // As above: a turn still running is braked out, a run the other way is stopped first.
        if (v_c_ * (float)m.dist_sign < 0) { ramp_wheels(0, w_c_, brake_r); break; }
        if (w_c_ != 0) {  // hold the straight speed (and count it) until the turn has stopped
          ramp_wheels(v_c_, 0, brake_r);
          m.s_done += fabsf_(v_c_) * dt_;
          break;
        }
        float vcap = minf(m.v_cap_req, m.dist_sign < 0 ? wheel_v_cap_rev() : wheel_v_cap_fwd());
        float cur = fabsf_(v_c_);
        float nx = trap_next(cur, vcap, accel, brake_r, m.dist_total - m.s_done, dt_);
        v_c_ = (float)m.dist_sign * nx;
        m.s_done += nx * dt_;
        if (m.s_done >= m.dist_total && nx == 0) {
          m.phase = 2;
          wmode_ = WheelMode::Idle;
          end_resources(mi, m.mask, reason::DONE);
        }
      }
      break;
    }
    case MotionType::WheelVel: {
      if (m.ending) break;
      // (also when the drive is running but the wheels are at rest: a stream at zero that asks to move again)
      if (!m.started || (v_c_ == 0 && w_c_ == 0)) {
        // the wheels stay at rest (a wheel hold's last few mm/s are braked out) until the wait is over
        if (settling()) { ramp_wheels(0, 0, brake_r); break; }
        m.started = true;
      }
      const float cap_mm = (float)lim::k_travel_per_command_mm;
      if (!m.capping) {
        // I-4: start slowing when the path plus the distance needed to stop at wheel_accel reaches the
        // cap (with two ticks of margin for the discrete steps), so the robot rests at or under it.
        float v = fabsf_(v_c_);
        float stop_mm = v * v / (2.0f * accel) + 2.0f * v * dt_;
        if (m.path + stop_mm >= cap_mm) { m.capping = true; m.cap_reason = reason::TRAVEL_CAP; }
        // 13.4: a reverse run ends, slowing, where the retrace allowance runs out (MOTION_END RETRACE_LIMIT)
        if (!m.capping && m.v_set < 0 && v_c_ < 0 && retrace_mm_ <= stop_mm) { m.capping = true; m.cap_reason = reason::RETRACE_LIMIT; }
      }
      if (m.capping) {
        ramp_wheels(0, 0, accel);
        if (v_c_ == 0 && w_c_ == 0) {
          end_resources(mi, m.mask, m.cap_reason);  // R7 at rest; leases stay
          wmode_ = WheelMode::Idle;
        }
        break;
      }
      float vmax = wheel_v_cap_fwd(), vmin = -wheel_v_cap_rev();
      float dmax = yaw_rim_cap(wheel_yaw_cap_dps());
      float tv = clampf(m.v_set, vmin, vmax), td = clampf(m.w_set, -dmax, dmax);
      if (tv < 0) td = 0;  // no reversing arcs (C9a refuses them; a later frame cannot add one)
      // The arc rule holds while the body still moves forward, also when the new frame asks for a spin (v 0):
      // the turn target stays at the arc cap until the forward speed is gone, then rises at the acceleration
      // rate. (It used to rise toward the spin cap at once while the output stage held the arc cap, so the turn
      // jumped at the brake rate when the speed reached 0; integration lane 2026-12-16, SPEC_ISSUES C-12.)
      if ((tv > 0 || v_c_ > 0) && td != 0) {
        float fwd = (float)(slope_mode_ ? lim::rules::slope_mode_speed_mm_s : lim::rules::arc_wheel_speed_mm_s);
        if (thermal_step_ >= thermal_step::SLOW) fwd *= (float)lim::k_thermal_slow_pct / 100.0f;
        arc_limit(tv, td, fwd);
        vmax = fwd;
        dmax = yaw_rim_cap((float)lim::rules::arc_yaw_dps);
      }
      bool over = v_c_ > vmax + 0.01f || v_c_ < vmin - 0.01f || fabsf_(w_c_) > dmax + 0.01f;
      ramp_wheels(tv, td, over ? brake_r : accel);
      break;
    }
#if RISHA_WITH_KNOCK  // bench gate (founder decision 35): compiled only where the knock is allowed
    case MotionType::Knock: {
      const int32_t n1_max = lim::k_env_n1_max_cdeg;
      const int32_t approach_n1 = lim::k_pose_knock_cdeg[0] - lim::k_knock_approach_cdeg;
      auto lift = [&]() {
        knock_soft_ = false;
        int32_t t[kJoints] = {};
        t[0] = approach_n1;
        plan_joints(1u << 0, t, 0, false, 0);  // at the normal cap, with the normal torque cap
        ++m.taps_done;
        m.phase = kKnLift;
      };
      auto final_approach = [&]() {
        knock_soft_ = true;  // N1 torque cap knock_n1_torque_permille
        m.contact = false;
        int32_t t[kJoints] = {};
        t[0] = n1_max;
        plan_joints(1u << 0, t, 0, true, (float)lim::k_knock_approach_dps * 100.0f);
        m.phase = kKnFinal;
      };
      if (m.phase == kKnApproach) {
        if (path_step(seq_path_)) final_approach();
      } else if (m.phase == kKnFinal) {
        // Contact: N1's measured position lags its command by knock_contact_lag_cdeg. The host build's
        // ideal plant never lags: contact is taken when the command reaches the knock pose (18.4).
        bool contact = (float)cmd_[0] - (float)in_.servo_pos_cdeg[0] >= (float)lim::k_knock_contact_lag_cdeg;
        if (cfg_.host_build && cmd_[0] >= (float)lim::k_pose_knock_cdeg[0] - 0.5f) contact = true;
        if (contact) {
          ++m.contacts;
          int32_t to = (int32_t)lroundf(cmd_[0]) + lim::k_knock_press_cdeg;
          if (to > n1_max) to = n1_max;
          int32_t t[kJoints] = {};
          t[0] = to;
          plan_joints(1u << 0, t, 0, true, (float)lim::k_knock_approach_dps * 100.0f);
          m.phase = kKnPress;
        } else if (cmd_[0] >= (float)n1_max - 0.5f) {
          m.missed = true;  // reached 73.00 deg with no contact: no further taps
          lift();
        }
      } else if (m.phase == kKnPress) {
        if (joints_at_targets(1u << 0)) lift();
      } else if (m.phase == kKnLift) {
        if (joints_at_targets(1u << 0)) {
          if (m.taps_done < m.taps && !m.missed) {
            final_approach();
          } else {
            int32_t to[5];
            for (int j = 0; j < 5; ++j) to[j] = lim::k_pose_rest_cdeg[j];
            path_start(seq_path_, to, false, kResNeckHead);
            m.phase = kKnReturn;
          }
        }
      } else if (m.phase == kKnReturn) {
        if (path_step(seq_path_)) {
          owned_path_ = 0;
          end_resources(mi, m.mask, reason::DONE);
        }
      }
      break;
    }
#endif  // RISHA_WITH_KNOCK
    default:
      break;
  }
}

void Controller::motion_step() {
  for (int mi = 0; mi < 8; ++mi)
    if (mot_[mi].used) step_motion(mi);
  step_reflex_sit();
  if (neck_rest_pending_ && !held_) {
    neck_rest_pending_ = false;
    uint8_t m = neck_rest_pending_mask_;
    neck_rest_pending_mask_ = 0;
    if (m) start_neck_return(m);
  }
  if (neck_rest_ && !held_ && joints_at_targets(neck_rest_mask_)) {
    neck_rest_ = false;
    if ((neck_rest_mask_ & kResNeckHead) == kResNeckHead) owned_path_ = 0;
    neck_rest_mask_ = 0;
  }
  if (held_ && neck_rest_) {
    neck_rest_ = false;
    neck_rest_pending_ = true;
    neck_rest_pending_mask_ |= neck_rest_mask_;
    neck_rest_mask_ = 0;
  }
  float prev[5];
  for (int j = 0; j < 5; ++j) prev[j] = cmd_[j];
  step_joints();
  envelope_guard(prev);
  if (wmode_ == WheelMode::Backoff && !sit_.running) brake(StopKind::Emergency);
  step_wheels();
  // Planned stops: MOTION_END when the wheels are at rest.
  if (v_c_ == 0 && w_c_ == 0)
    for (int mi = 0; mi < 8; ++mi)
      if (mot_[mi].used && mot_[mi].ending) finish_wheels(mi);
  // An emergency stop lasts until the wheels are at rest, including the cliff back-off (8.1).
  if (estop_wheels_ && v_c_ == 0 && w_c_ == 0 && wmode_ != WheelMode::Backoff && !(sit_.running && sit_.phase <= 1))
    estop_wheels_ = false;
  if (!out_.motor_enable || held_) estop_wheels_ = estop_wheels_ && (v_c_ != 0 || w_c_ != 0);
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
  if (out_.motor_enable && !me_was_on_) {
    me_on_since_ = now_;
    for (auto& a : me_answered_) a = false;  // Q12: the first-answer grace starts again
  }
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
    if (knock_soft_ && j == 0 && tc > (uint16_t)lim::k_knock_n1_torque_permille)
      tc = (uint16_t)lim::k_knock_n1_torque_permille;  // 8.7: final approach and press
    out_.torque_cap_permille[j] = tc;
  }
  // Wheels: centre speed and yaw rate inside the table caps, rim acceleration inside the brake rate.
  bool won = out_.motor_enable && !held_ && glide;
  out_.wheel_torque_on = won;
  float l = wheel_v_[0], r = wheel_v_[1];
  if (!won) { l = r = 0; v_c_ = w_c_ = 0; }
  float v = 0.5f * (l + r), d = 0.5f * (r - l);
  // P-17: the caps in force now (floor confirmation, slope mode, thermal step), not the loosest table values.
  // A wheel hold follows the arm and is not a drive: only the rim acceleration step below applies to it.
  if (wmode_ != WheelMode::Comp) {
    v = clampf(v, -wheel_v_cap_rev(), wheel_v_cap_fwd());
    // reverse: no yaw (rules.reverse_yaw_dps 0); a reflex back-off holds its heading
    float dmax = v < 0 ? yaw_rim_cap((float)lim::rules::reverse_yaw_dps) : yaw_rim_cap(wheel_yaw_cap_dps());
    d = clampf(d, -dmax, dmax);
    if (v > 0 && d != 0) {
      float fwd = (float)(slope_mode_ ? lim::rules::slope_mode_speed_mm_s : lim::rules::arc_wheel_speed_mm_s);
      if (thermal_step_ >= thermal_step::SLOW) fwd *= (float)lim::k_thermal_slow_pct / 100.0f;
      arc_limit(v, d, fwd);
    }
  }
  l = v - d;
  r = v + d;
  if (won) {
    float step = brake_rate() * dt_;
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
