// Link layer, command checks (PROTOCOL.md 6, 7, 8), telemetry (10) and the transmit queue.
#include <math.h>

#include "risha/controller.h"

// P-15: the test-only handlers exist only in builds that can use them. SIM_INPUT needs the simulated
// hardware (host build); DEV_HIP_MOVE needs a development image (RISHA_DEV_BUILD). A production chip
// image has neither in its code: both ids are refused with ERR_DEV_ONLY before their payload is read.
#ifndef RISHA_WITH_SIM_INPUT
#define RISHA_WITH_SIM_INPUT 0
#endif
#ifndef RISHA_WITH_DEV_HIP
#define RISHA_WITH_DEV_HIP 0
#endif

namespace risha {

using namespace msg;

namespace {
inline bool expired(uint32_t now, uint32_t end) { return (int32_t)(now - end) >= 0; }
inline uint16_t bits_of(uint8_t m) { return m; }
constexpr uint16_t B(unsigned b) { return (uint16_t)(1u << b); }
constexpr uint32_t B32(unsigned b) { return 1u << b; }
namespace ev = risha::msg::envelope_violation;
}  // namespace

void Controller::begin(Hal* hal, const BuildConfig& cfg, SimSink* sim) {
  hal_ = hal;
  cfg_ = cfg;
  sim_ = sim;
  now_ = hal_->now_ms();
  boot_t_ = now_;
  state_ = state::BOOT;
  posture_ = posture::SIT;
  batt_step_reported_ = battery_step::NORMAL;
  out_ = Outputs();  // T0: all outputs off
  hal_->write(out_);
  for (auto& m : mot_) m = Motion();
  for (auto& o : owner_) o = -1;
  // Identity is read once, in BOOT, and parsed here (PROTOCOL.md 17.1, CRC-32).
  {
    bool present = hal_->body_present_pin();
    uint8_t img[32] = {};
    int n = present ? hal_->read_identity_memory(img, sizeof(img)) : -1;
    parse_identity(present, n < 0 ? nullptr : img, n < 0 ? 0u : (unsigned)n, id_);
  }
  body_present_boot_ = id_.present;
  // limits_crc32 over the table as reported for this body (section 9.3)
  uint32_t c = 0;
  for (uint8_t j = 0; j < lim::kNumJoints; ++j) {
    JointLimits jl;
    joint_limits(j, jl);
    uint8_t buf[kMaxPayload];
    size_t n = pack(jl, buf);
    c = crc32(buf, n, c);
  }
  MotionLimits ml;
  motion_limits(ml);
  uint8_t buf[kMaxPayload];
  size_t n = pack(ml, buf);
  c = crc32(buf, n, c);
  SafetyLimits sl;
  safety_limits(sl);
  n = pack(sl, buf);
  limits_crc_ = crc32(buf, n, c);  // 8 x 18 + 52 + 112 = 308 bytes (PROTOCOL.md 9.3)
  // Q22: limits_ext_crc32 continues over the 146 LIMITS_EXT values (little-endian i32, wire order), built
  // from the generated constants the firmware enforces (PROTOCOL.md 9.5).
  {
    uint32_t e = limits_crc_;
    for (unsigned i = 0; i < lim::kLimitsExtCount; ++i) {
      uint32_t v = (uint32_t)lim::kLimitsExt[i];
      uint8_t le[4] = {(uint8_t)v, (uint8_t)(v >> 8), (uint8_t)(v >> 16), (uint8_t)(v >> 24)};
      e = crc32(le, 4, e);
    }
    limits_ext_crc_ = e;
  }
  if (!hal_->self_test()) {
    // Latched once boot is done (T2); recorded here.
    faults_ |= B(faults::SELF_TEST);
    last_fault_ = faults::SELF_TEST;
  }
}

void Controller::joint_limits(uint8_t joint, JointLimits& m) const {
  m = JointLimits();
  m.joint = joint;
  if (joint >= lim::kNumJoints) return;
  const lim::Joint& j = lim::kJoints[joint];
  bool present = j.core || id_.body_type == body_type::GLIDE;
  m.present = present ? 1 : 0;
  if (!present) return;
  m.min_cdeg = j.min_cdeg;
  m.max_cdeg = j.max_cdeg;
  m.speed_cap_dps = j.speed_cap_dps;
  m.torque_cap_permille = j.torque_cap_permille;
  m.torque_cap_retract_permille = j.torque_cap_retract_permille;
  m.current_cap_mA = j.current_cap_mA;
  m.temp_slow_C = j.temp_slow_C;
  m.temp_sit_C = j.temp_sit_C;
  m.temp_cut_C = j.temp_cut_C;
  m.stall_ms = j.stall_ms;
}

void Controller::motion_limits(MotionLimits& m) {
  m = MotionLimits();
  m.heartbeat_period_ms = (uint8_t)lim::k_heartbeat_period_ms;
  m.heartbeat_lost_ms = (uint8_t)lim::k_heartbeat_lost_ms;
  m.intent_ttl_max_ms = (uint8_t)lim::k_intent_ttl_max_ms;
  m.lease_max_ms = (uint16_t)lim::k_lease_max_ms;
  m.brain_lost_sit_ms = (uint16_t)lim::k_brain_lost_sit_ms;
  m.idle_sit_s = (uint8_t)lim::k_idle_sit_s;
  m.wheel_speed_fwd_mm_s = (uint16_t)lim::k_wheel_speed_fwd_mm_s;
  m.wheel_speed_fwd_confirmed_mm_s = (uint16_t)lim::k_wheel_speed_fwd_confirmed_mm_s;
  m.floor_confirm_mm = (uint16_t)lim::k_floor_confirm_mm;
  m.wheel_speed_rev_mm_s = (uint16_t)lim::k_wheel_speed_rev_mm_s;
  m.wheel_accel_mm_s2 = (uint16_t)lim::k_wheel_accel_mm_s2;
  m.wheel_brake_mm_s2 = (uint16_t)lim::k_wheel_brake_mm_s2;
  m.yaw_rate_dps = (uint16_t)lim::k_yaw_rate_dps;
  m.travel_per_command_mm = (uint16_t)lim::k_travel_per_command_mm;
  m.cliff_drop_mm = (uint8_t)lim::k_cliff_drop_mm;
  m.cliff_persist_ms = (uint8_t)lim::k_cliff_persist_ms;
  m.cliff_backoff_mm = (uint8_t)lim::k_cliff_backoff_mm;
  for (int i = 0; i < 6; ++i) m.cliff_trigger_dmm[i] = (uint16_t)lim::k_cliff_trigger_dmm[i];
  m.tilt_limit_cdeg = (uint16_t)lim::k_tilt_limit_cdeg;
  m.tilt_persist_ms = (uint8_t)lim::k_tilt_persist_ms;
  m.pickup_persist_ms = (uint8_t)lim::k_pickup_persist_ms;
  m.battery_dock_only_pct = (uint8_t)lim::k_battery_dock_only_pct;
  m.battery_sit_mV = (uint16_t)lim::k_battery_sit_mV;
  m.battery_rails_off_mV = (uint16_t)lim::k_battery_rails_off_mV;
  m.battery_protect_mV = (uint16_t)lim::k_battery_protect_mV;
  m.thermal_slow_pct = (uint8_t)lim::k_thermal_slow_pct;
  m.knock_taps_max = (uint8_t)lim::k_knock_taps_max;
}

void Controller::safety_limits(SafetyLimits& m) {
  m = SafetyLimits();
#define RISHA_S(f) m.f = (decltype(m.f))lim::k_##f;
  RISHA_S(env_n1_min_cdeg) RISHA_S(env_n1_max_cdeg) RISHA_S(env_n2_min_cdeg) RISHA_S(env_n2_max_cdeg)
  RISHA_S(env_n1_n2_sum_max_cdeg) RISHA_S(env_h1_min_cdeg) RISHA_S(env_h1_max_cdeg) RISHA_S(env_h2_min_cdeg)
  RISHA_S(env_h2_max_base_cdeg) RISHA_S(env_h2_per_abs_h1_permille) RISHA_S(env_h2_per_abs_h3_permille)
  RISHA_S(env_h3_min_cdeg) RISHA_S(env_h3_max_cdeg) RISHA_S(hip_pose_rate_cdps) RISHA_S(hip_reflex_sit_dps)
  RISHA_S(sit_stand_ms) RISHA_S(cliff_sample_period_ms) RISHA_S(cliff_confirm_readings) RISHA_S(cliff_reaction_ms)
  RISHA_S(cliff_edge_to_brake_ms) RISHA_S(floor_frames) RISHA_S(floor_frame_age_max_ms) RISHA_S(floor_tolerance_mm)
  RISHA_S(floor_tolerance_permille) RISHA_S(floor_bow_agree_mm) RISHA_S(slope_stop_cdeg) RISHA_S(slope_clear_cdeg)
  RISHA_S(slope_persist_ms) RISHA_S(planned_stop_ramp_ms) RISHA_S(knock_approach_dps) RISHA_S(knock_approach_cdeg)
  RISHA_S(knock_press_cdeg) RISHA_S(knock_contact_lag_cdeg) RISHA_S(knock_n1_torque_permille)
  RISHA_S(knock_surface_min_mm) RISHA_S(knock_reach_tolerance_mm) RISHA_S(knock_held_force_dN)
  RISHA_S(knock_impact_force_dN)
#undef RISHA_S
  for (int i = 0; i < 5; ++i) {
    m.pose_rest_cdeg[i] = lim::k_pose_rest_cdeg[i];
    m.pose_tuck_cdeg[i] = lim::k_pose_tuck_cdeg[i];
    m.pose_preen_left_cdeg[i] = lim::k_pose_preen_left_cdeg[i];
    m.pose_preen_right_cdeg[i] = lim::k_pose_preen_right_cdeg[i];
    m.pose_knock_cdeg[i] = lim::k_pose_knock_cdeg[i];
  }
}

uint16_t Controller::envelope_violation(const int32_t* p) {
  using namespace ev;
  const int64_t n1 = p[0], n2 = p[1], h1 = p[2], h2 = p[3], h3 = p[4];
  uint16_t v = 0;
  if (n1 < lim::k_env_n1_min_cdeg || n1 > lim::k_env_n1_max_cdeg) v |= B(N1_RANGE);
  if (n2 < lim::k_env_n2_min_cdeg || n2 > lim::k_env_n2_max_cdeg) v |= B(N2_RANGE);
  if (n1 + n2 > lim::k_env_n1_n2_sum_max_cdeg) v |= B(N1_N2_SUM);
  if (h1 < lim::k_env_h1_min_cdeg || h1 > lim::k_env_h1_max_cdeg) v |= B(H1_RANGE);
  if (h2 < lim::k_env_h2_min_cdeg) v |= B(H2_LOW);
  const int64_t a1 = h1 < 0 ? -h1 : h1, a3 = h3 < 0 ? -h3 : h3;
  if (1000 * h2 > 1000 * (int64_t)lim::k_env_h2_max_base_cdeg - (int64_t)lim::k_env_h2_per_abs_h1_permille * a1 -
                      (int64_t)lim::k_env_h2_per_abs_h3_permille * a3)
    v |= B(H2_HIGH);
  if (h3 < lim::k_env_h3_min_cdeg || h3 > lim::k_env_h3_max_cdeg) v |= B(H3_RANGE);
  return v;
}

uint16_t Controller::envelope_violation_now() const {
  int32_t p[5];
  for (int j = 0; j < 5; ++j) p[j] = (int32_t)lroundf(cmd_[j]);
  return envelope_violation(p);
}

// Check C14 (PROTOCOL.md 8.12): the present commanded point, then the check point built from the
// clamped named targets and, for the other joints, the end target of what runs on them.
uint16_t Controller::check_envelope_cmd(const JointMove& c) const {
  int32_t cur[5], pt[5];
  for (int j = 0; j < 5; ++j) {
    float v = has_cmd_[j] ? cmd_[j] : (float)in_.servo_pos_cdeg[j];
    cur[j] = (int32_t)lroundf(v);
  }
  if (envelope_violation(cur)) return (uint16_t)(1u << ev::CURRENT_OUTSIDE);
  for (int j = 0; j < 5; ++j) {
    if (c.mask & (1u << j)) {
      int32_t t = c.target_cdeg[j];
      if (t < lim::kJoints[j].min_cdeg) t = lim::kJoints[j].min_cdeg;
      if (t > lim::kJoints[j].max_cdeg) t = lim::kJoints[j].max_cdeg;
      pt[j] = t;
    } else if (owner_[j] >= 0 || ((neck_rest_mask_ & (1u << j)) && neck_rest_)) {
      pt[j] = (int32_t)lroundf(seg_to_[j]);
    } else {
      pt[j] = cur[j];
    }
  }
  return envelope_violation(pt);
}

void Controller::rx(const uint8_t* p, size_t n) {
  for (size_t i = 0; i < n; ++i) {
    size_t next = (rx_head_ + 1) % sizeof(rxbuf_);
    if (next == rx_tail_) {  // ring full: the byte is lost (the frame will fail its CRC)
      continue;
    }
    rxbuf_[rx_head_] = p[i];
    rx_head_ = next;
  }
}

void Controller::transport_closed() { transport_closed_ = true; }

void Controller::process_rx() {
  while (rx_tail_ != rx_head_) {
    uint8_t b = rxbuf_[rx_tail_];
    rx_tail_ = (rx_tail_ + 1) % sizeof(rxbuf_);
    if (reader_.push(b)) on_frame(reader_.frame());
  }
}

void Controller::on_frame(const Frame& f) {
  uint8_t resp[kMaxWireFrame];
  size_t rn = 0;
  switch (f.error) {
    case FrameError::Oversize:
    case FrameError::Truncated:
    case FrameError::Stuffing:
    case FrameError::TooShort:
    case FrameError::Crc:
      if (rx_errors_ < 65535) ++rx_errors_;
      return;
    case FrameError::UnknownId:
    case FrameError::WrongDirection:
      ack(f.id, f.seq, result::ERR_UNKNOWN_ID, 0, resp, &rn);
      queue(0, 0, resp, rn, 0xFF);
      return;
    case FrameError::BadLength:
      ack(f.id, f.seq, result::ERR_BAD_LENGTH, f.payload_len, resp, &rn);
      queue(0, 0, resp, rn, 0xFF);
      return;
    case FrameError::None:
      break;
  }
  if (f.id == ID_HEARTBEAT) {
    if (link_) last_hb_ = now_;
    return;
  }
  bool dup_eligible = f.info->retry && f.id != ID_HELLO && f.id != ID_GET_STATUS && f.id != ID_GET_JOINT_LIMITS &&
                      f.id != ID_GET_MOTION_LIMITS && f.id != ID_GET_SAFETY_LIMITS && f.id != ID_GET_LIMITS_EXT;
  if (dup_eligible && dup_.valid && dup_.id == f.id && dup_.seq == f.seq && dup_.len == f.payload_len &&
      (now_ - dup_.t) <= (uint32_t)lim::k_dup_window_ms) {
    bool same = true;
    for (unsigned i = 0; i < f.payload_len; ++i) same = same && dup_.payload[i] == f.payload[i];
    if (same) {
      queue(0, 0, dup_.resp, dup_.resp_len, 0xFF);
      return;
    }
  }
  // Events of earlier causes go out before this command's response; the events this command causes
  // follow its response (PROTOCOL.md 10.3), after the state is recomputed (7.3, I-1).
  flush_events();
  handle_command(f, resp, &rn);
  if (rn) queue(0, 0, resp, rn, 0xFF);
  after_command();
  flush_events();
  if (dup_eligible && rn) {
    dup_.valid = true;
    dup_.id = f.id;
    dup_.seq = f.seq;
    dup_.len = f.payload_len;
    for (unsigned i = 0; i < f.payload_len; ++i) dup_.payload[i] = f.payload[i];
    for (size_t i = 0; i < rn; ++i) dup_.resp[i] = resp[i];
    dup_.resp_len = (uint8_t)rn;
    dup_.t = now_;
  }
}

void Controller::ack(uint8_t cmd_id, uint8_t seq, uint8_t res, uint16_t detail, uint8_t* resp, size_t* n) {
  Ack a;
  a.cmd_id = cmd_id;
  a.result = res;
  a.detail = detail;
  uint8_t p[8];
  size_t pl = pack(a, p);
  *n = encode_frame(ID_ACK, seq, p, pl, resp);
}

// Checks C5, C6, C8 to C12 for a motion command (C7 is LEASE only).
struct MotionReq {
  uint8_t uses = 0, leases = 0;
  bool glide = false;
  uint16_t block = 0;
  uint8_t posture = 0;  // 0 any, 1 STAND or TALL, 2 SIT
  bool knock = false;
  bool neck_gesture = false;  // C13: JOINT_MOVE on N1..H3, KNOCK, POSTURE TUCK/PREEN
};

void Controller::handle_command(const Frame& f, uint8_t* resp, size_t* rn) {
  const uint8_t id = f.id, seq = f.seq;
  *rn = 0;
  auto reply = [&](uint8_t res, uint16_t det) { ack(id, seq, res, det, resp, rn); };
  // C1
  if (state_ == state::BOOT && id != ID_GET_STATUS) return reply(result::ERR_STATE, 0);
  // C2
  if (f.info->needs_link && !link_) return reply(result::ERR_NO_LINK, 0);

  const uint8_t* p = f.payload;
  const size_t n = f.payload_len;
  uint8_t bad = 0;
  MotionReq req;
  bool is_motion = false;
  const uint16_t kStandBlock = B(inhibit::HELD) | B(inhibit::TILT) | B(inhibit::SLOPE) | B(inhibit::BACK_TOUCH) |
                               B(inhibit::HATCH_OPEN) | B(inhibit::THERMAL_SIT);
  // Parsed commands (only one is used).
  Hello hello; GetJointLimits gjl; Lease lease; Renew renew; JointMove jm; Posture pos; WheelMove wm;
  WheelVelocity wv; Knock kn; Halt halt; Lights lights; FaultClear fc; GetLimitsExt gle;
#if RISHA_WITH_DEV_HIP
  DevHipMove dh;
#endif
#if RISHA_WITH_SIM_INPUT
  SimInput si;
#endif
#if !RISHA_WITH_DEV_HIP
  if (id == ID_DEV_HIP_MOVE) return reply(result::ERR_DEV_ONLY, 0);
#endif
#if !RISHA_WITH_SIM_INPUT
  if (id == ID_SIM_INPUT) return reply(result::ERR_DEV_ONLY, 0);
#endif
#if !RISHA_WITH_KNOCK
  // Knock bench gate (founder decision 35): an image built without the knock refuses it before reading it.
  if (id == ID_KNOCK) return reply(result::ERR_DEV_ONLY, 0);
#endif
  switch (id) {
    case ID_HELLO: unpack(p, n, hello); bad = check_range(hello); break;
    case ID_GET_STATUS: case ID_GET_MOTION_LIMITS: case ID_GET_SAFETY_LIMITS: case ID_STOP: break;
    case ID_GET_JOINT_LIMITS: unpack(p, n, gjl); bad = check_range(gjl); break;
    case ID_GET_LIMITS_EXT: unpack(p, n, gle); bad = check_range(gle); break;
    case ID_LEASE: unpack(p, n, lease); bad = check_range(lease); break;
    case ID_RENEW: unpack(p, n, renew); bad = check_range(renew); break;
    case ID_HALT: unpack(p, n, halt); bad = check_range(halt); break;
    case ID_LIGHTS: unpack(p, n, lights); bad = check_range(lights); break;
    case ID_FAULT_CLEAR: unpack(p, n, fc); bad = check_range(fc); break;
#if RISHA_WITH_SIM_INPUT
    case ID_SIM_INPUT: unpack(p, n, si); bad = check_range(si); break;
#endif
    case ID_JOINT_MOVE:
      unpack(p, n, jm);
      bad = check_range(jm);
      if (!bad) {
        for (int j = 0; j < 6; ++j)
          if (!(jm.mask & (1u << j)) && jm.target_cdeg[j] != 0) bad = 5;
        if (!bad && (jm.flags & 1u) && (jm.mask & 0x1C) != 0x1C) bad = 2;
      }
      is_motion = true;
      req.uses = req.leases = jm.mask;
      req.block = B(inhibit::HELD);
      req.neck_gesture = (jm.mask & kResNeckHead) != 0;
      break;
    case ID_POSTURE:
      unpack(p, n, pos);
      bad = check_range(pos);
      // 4 and 5 are posture readings (TRANSITION, UNKNOWN), not poses (PROTOCOL.md 8.4)
      if (!bad && (pos.pose == posture::TRANSITION || pos.pose == posture::UNKNOWN)) bad = 1;
      is_motion = true;
      req.block = B(inhibit::HELD);
      if (pos.pose == pose::SIT) {
        req.uses = kResHips | kResWheels;
        if (owned_path_) req.uses |= kResNeckHead;  // brings the neck back to rest first, no lease
      } else if (pos.pose == pose::TUCK || pos.pose == pose::PREEN_LEFT || pos.pose == pose::PREEN_RIGHT) {
        req.uses = kResHips | kResWheels | kResNeckHead;
        req.leases = kResNeckHead;
        req.neck_gesture = true;
      } else {
        req.uses = req.leases = kResHips | kResWheels;
        req.glide = true;
        req.block = kStandBlock;
        if (!(pos.flags & 1u)) req.block |= B(inhibit::BATTERY_LOW);
        if (!(pos.flags & 2u)) req.block |= B(inhibit::ON_PAD);
      }
      break;
    case ID_WHEEL_MOVE:
    case ID_WHEEL_VELOCITY: {
      int fwd, rev, turn;
      uint8_t flags;
      if (id == ID_WHEEL_MOVE) {
        unpack(p, n, wm);
        bad = check_range(wm);
        fwd = wm.distance_mm > 0; rev = wm.distance_mm < 0; turn = wm.turn_cdeg != 0; flags = wm.flags;
      } else {
        unpack(p, n, wv);
        bad = check_range(wv);
        fwd = wv.v_mm_s > 0; rev = wv.v_mm_s < 0; turn = wv.yaw_rate_cdps != 0; flags = wv.flags;
      }
      is_motion = true;
      req.uses = req.leases = kResWheels;
      req.glide = true;
      req.posture = 1;
      req.block = kStandBlock;
      if (!(flags & 1u)) req.block |= B(inhibit::BATTERY_LOW);
      if (!(flags & 2u)) req.block |= B(inhibit::ON_PAD);
      if (fwd) req.block |= B(inhibit::CLIFF_BOW) | B(inhibit::BUMPER);
      if (rev || turn) req.block |= B(inhibit::CLIFF_STERN);
      break;
    }
#if RISHA_WITH_KNOCK
    case ID_KNOCK:
      unpack(p, n, kn);
      bad = check_range(kn);
      is_motion = true;
      req.uses = req.leases = kResNeckHead;
      req.block = B(inhibit::HELD);
      req.posture = 2;
      req.knock = true;
      req.neck_gesture = true;
      break;
#endif
#if RISHA_WITH_DEV_HIP
    case ID_DEV_HIP_MOVE:
      unpack(p, n, dh);
      bad = check_range(dh);
      is_motion = true;
      req.uses = req.leases = kResHips | kResWheels;
      req.glide = true;
      // SLOPE also blocks it: the spec refuses standing until the slope is under 6 deg (SPEC_ISSUES B-5).
      req.block = kStandBlock | B(inhibit::BATTERY_LOW) | B(inhibit::ON_PAD);
      break;
#endif
    default:
      return reply(result::ERR_INTERNAL, 0);
  }
  // C3
  if (bad) return reply(result::ERR_RANGE, bad);
  // C4
  if (id == ID_DEV_HIP_MOVE && !(cfg_.dev_build && in_.dev_jumper)) return reply(result::ERR_DEV_ONLY, 0);
  if (id == ID_SIM_INPUT && !cfg_.host_build) return reply(result::ERR_DEV_ONLY, 0);
  // Knock bench gate (rules.knock_enabled 0): only the host build, or a development build with the jumper.
  if (id == ID_KNOCK && !(lim::rules::knock_enabled || cfg_.host_build || (cfg_.dev_build && in_.dev_jumper)))
    return reply(result::ERR_DEV_ONLY, 0);
  if (is_motion) {
    compute_inhibit();
    // C5
    if (req.glide && id_.body_type != body_type::GLIDE) return reply(result::ERR_UNSUPPORTED_BODY, id_.body_type);
    // C6
    if (faults_) return reply(result::ERR_FAULT_ACTIVE, faults_);
    // C8
    uint16_t blk = (uint16_t)(inhibit_ & req.block);
    if (blk) return reply(result::ERR_INHIBIT, blk);
    // C9 (revision C): the wheels move only in a travel posture (rules.travel_posture_mask: STAND), so
    // WHEEL_* in TALL is refused with ERR_POSTURE, detail the posture.
    if (req.posture == 1 && (posture_ > posture::TALL || !((lim::rules::travel_posture_mask >> posture_) & 1)))
      return reply(result::ERR_POSTURE, posture_);
    if (req.posture == 2 && posture_ != posture::SIT) return reply(result::ERR_POSTURE, posture_);
    // C9 in slope mode: a pose outside rules.slope_mode_posture_mask (TALL) is refused, detail the present
    // posture (PROTOCOL.md C9 and the error table; scenario scn_c_slope_mode_caps; SPEC_ISSUES C-8).
    if (id == ID_POSTURE && slope_mode_ && pos.pose <= pose::TALL && !((lim::rules::slope_mode_posture_mask >> pos.pose) & 1))
      return reply(result::ERR_POSTURE, posture_);
    // C9a (PROTOCOL.md 13.4): a reverse is a retrace or nothing. WHEEL_MOVE: no turn, at most the allowance;
    // WHEEL_VELOCITY: no yaw and an allowance left. Detail: the allowance in mm.
    if (id == ID_WHEEL_MOVE || id == ID_WHEEL_VELOCITY) {
      const int32_t allow = (int32_t)retrace_mm_;
      const bool refuse = id == ID_WHEEL_MOVE ? (wm.distance_mm < 0 && (wm.turn_cdeg != 0 || -(int32_t)wm.distance_mm > allow))
                                               : (wv.v_mm_s < 0 && (wv.yaw_rate_cdps != 0 || allow <= 0));
      if (refuse) return reply(result::ERR_REVERSE_NOT_RETRACE, (uint16_t)allow);
    }
    // C10
    uint8_t nolease = 0;
    for (unsigned r = 0; r < kResources; ++r)
      if ((req.leases & (1u << r)) && !(lease_valid_[r] && !expired(now_, lease_end_[r]))) nolease |= (uint8_t)(1u << r);
    if (nolease) return reply(result::ERR_NO_LEASE, nolease);
    // C11
    uint8_t busy = 0;
    if (sit_.running || sit_.pending) busy |= kResHips | kResWheels;
    if (neck_rest_ || neck_rest_pending_) busy |= neck_rest_mask_;
    busy &= req.uses;
    if (body_type() != body_type::GLIDE) busy &= (uint8_t)~(kResHips | kResWheels);
    if (busy) return reply(result::ERR_BUSY, busy);
    // C12: a fresh depth frame shows a surface at least knock_surface_min_mm ahead of the bow and
    // within knock_reach_tolerance_mm of the knock pose's reach.
    if (req.knock) {
      const DepthFrame& d = in_.depth;
      bool fresh = d.seq != 0 && depth_rec_[0].valid && now_ - depth_rec_[0].captured < (uint32_t)lim::k_floor_frame_age_max_ms;
      uint16_t ahead = fresh ? d.surface_ahead_mm : 65535;
      if (ahead == 65535 || ahead < (uint16_t)lim::k_knock_surface_min_mm ||
          d.surface_reach_err_mm > (uint16_t)lim::k_knock_reach_tolerance_mm)
        return reply(result::ERR_NO_SURFACE, ahead);
    }
    // C13: no new neck or head gesture during an emergency wheel stop
    if (req.neck_gesture && estop_wheels_) return reply(result::ERR_BUSY, kResWheels);
    // C14: the neck and head envelope (skipped only with DEV_BUILD and DEV_JUMPER)
    if (id == ID_JOINT_MOVE && (jm.mask & kResNeckHead) && !(cfg_.dev_build && in_.dev_jumper)) {
      uint16_t v = check_envelope_cmd(jm);
      if (v) return reply(result::ERR_OUT_OF_ENVELOPE, v);
    }
  }
  // C7
  if (id == ID_LEASE && state_ != state::READY && state_ != state::MOVING && state_ != state::DOCKED)
    return reply(result::ERR_STATE, state_);

  // ---- execute
  switch (id) {
    case ID_HELLO: {
      if (link_) {
        link_lost(reason::LINK_LOST);  // a HELLO while the link is up is a restart
        flush_events();                // LINK_LOST goes out under the old link's numbering
        noted_reason_ = reason::NONE;  // the restart is the command's doing (I-1)
      }
      HelloAck ha;
      ha.proto_major = kProtoMajor;
      ha.proto_minor = kProtoMinor;
      ha.fw_major = cfg_.fw_major;
      ha.fw_minor = cfg_.fw_minor;
      ha.fw_patch = cfg_.fw_patch;
      ha.build_flags = (uint8_t)((cfg_.dev_build ? B(build_flags::DEV_BUILD) : 0) |
                                 (in_.dev_jumper ? B(build_flags::DEV_JUMPER) : 0) |
                                 (cfg_.host_build ? B(build_flags::HOST_BUILD) : 0));
      ha.body_type = id_.body_type;
      ha.identity_status = id_.status;
      ha.body_hw_rev = id_.hw_rev;
      for (int i = 0; i < 8; ++i) ha.body_serial[i] = id_.serial[i];
      ha.limits_crc32 = limits_crc_;
      ha.limits_ext_crc32 = limits_ext_crc_;
      ha.uptime_ms = now_ - boot_t_;
      ha.reset_reason = cfg_.reset_reason;
      bool alive = in_.brain_alive || (cfg_.dev_build && in_.dev_jumper);
      // protocol 2.1: a brain older than proto_minor_min is refused too (PROTOCOL.md 6)
      if (hello.proto_major != kProtoMajor || hello.proto_minor < kProtoMinorMin) {
        ha.result = result::ERR_VERSION;
      } else if (!alive) {
        ha.result = result::ERR_NO_LINK;
      } else {
        ha.result = result::OK;
      }
      uint8_t pl[kMaxPayload];
      size_t ln = pack(ha, pl);
      *rn = encode_frame(ID_HELLO_ACK, seq, pl, ln, resp);
      if (ha.result == result::OK) {
        link_ = true;
        transport_closed_ = false;
        dup_.valid = false;
        seq_state_ = seq_sensors_ = seq_event_ = seq_log_ = seq_sim_ = 0;
        last_hb_ = now_;
        alive_low_ = false;
        last_state_tx_ = now_ - (uint32_t)lim::k_state_period_ms;
        last_sensors_tx_ = now_ - (uint32_t)lim::k_sensors_period_ms;
      }
      return;
    }
    case ID_GET_STATUS: {
      Status s;
      fill_status(s);
      uint8_t pl[kMaxPayload];
      size_t ln = pack(s, pl);
      *rn = encode_frame(ID_STATUS, seq, pl, ln, resp);
      return;
    }
    case ID_GET_JOINT_LIMITS: {
      JointLimits jl;
      joint_limits(gjl.joint, jl);
      uint8_t pl[kMaxPayload];
      size_t ln = pack(jl, pl);
      *rn = encode_frame(ID_JOINT_LIMITS, seq, pl, ln, resp);
      return;
    }
    case ID_GET_MOTION_LIMITS: {
      MotionLimits ml;
      motion_limits(ml);
      uint8_t pl[kMaxPayload];
      size_t ln = pack(ml, pl);
      *rn = encode_frame(ID_MOTION_LIMITS, seq, pl, ln, resp);
      return;
    }
    case ID_GET_LIMITS_EXT: {
      // Q22: page p of the 146 values limits_ext_crc32 covers, 28 a page (the last page 6)
      LimitsExt le;
      le.page = gle.page;
      le.pages = (uint8_t)lim::kLimitsExtPages;
      const unsigned first = (unsigned)gle.page * lim::kLimitsExtPageValues;
      unsigned cnt = first < lim::kLimitsExtCount ? lim::kLimitsExtCount - first : 0;
      if (cnt > lim::kLimitsExtPageValues) cnt = lim::kLimitsExtPageValues;
      le.count = (uint8_t)cnt;
      for (unsigned i = 0; i < cnt; ++i) le.values[i] = lim::kLimitsExt[first + i];
      uint8_t pl[kMaxPayload];
      size_t ln = pack(le, pl);
      *rn = encode_frame(ID_LIMITS_EXT, seq, pl, ln, resp);
      return;
    }
    case ID_GET_SAFETY_LIMITS: {
      SafetyLimits sl;
      safety_limits(sl);
      uint8_t pl[kMaxPayload];
      size_t ln = pack(sl, pl);
      *rn = encode_frame(ID_SAFETY_LIMITS, seq, pl, ln, resp);
      return;
    }
    case ID_LEASE:
      for (unsigned r = 0; r < kResources; ++r)
        if (lease.mask & (1u << r)) {
          lease_valid_[r] = true;
          lease_end_[r] = now_ + lease.lease_ms;
        }
      return reply(result::OK, 0);
    case ID_RENEW:
      for (unsigned r = 0; r < kResources; ++r)
        if ((renew.mask & (1u << r)) && owner_[r] >= 0) {
          Motion& m = mot_[owner_[r]];
          if (m.intent_applies && !m.ending) m.intent_end = now_ + renew.ttl_ms;
        }
      return reply(result::OK, 0);
    case ID_HALT:
      for (unsigned r = 0; r < kResources; ++r)
        if ((halt.mask & (1u << r)) && owner_[r] >= 0 && !mot_[owner_[r]].ending) {
          int mi = owner_[r];
          uint8_t m = (uint8_t)(mot_[mi].mask & halt.mask);
          end_resources(mi, m, reason::HALTED);  // wheels: a planned stop, MOTION_END at rest
        }
      for (unsigned r = 0; r < kResources; ++r)
        if (halt.mask & (1u << r)) lease_valid_[r] = false;
      return reply(result::OK, 0);
    case ID_STOP:
      if (state_ != state::FAULT && state_ != state::ESTOP) {
        abort(0xFF, reason::STOPPED, true);
        if (owned_path_) start_neck_return(kResNeckHead);  // 8.4: STOP takes the neck back to rest
        start_reflex_sit(false, 0);
      }
      return reply(result::OK, 0);
    case ID_LIGHTS:
      light_[0] = lights.pattern;
      light_[1] = lights.colour;
      light_[2] = lights.brightness_pct;
      light_[3] = lights.param;
      light_timed_ = lights.duration_ms != 0;
      light_end_ = now_ + lights.duration_ms;
      return reply(result::OK, 0);
    case ID_FAULT_CLEAR: {
      uint16_t still = 0;
      clear_faults(fc.faults, &still);
      return reply(still ? result::ERR_FAULT_ACTIVE : result::OK, still);
    }
#if RISHA_WITH_SIM_INPUT
    case ID_SIM_INPUT:
      if (sim_) sim_->sim_input(si);
      return reply(result::OK, 0);
#endif
    case ID_JOINT_MOVE: {
      uint16_t d = start_joint_move(jm, seq);
      return reply(d ? result::OK_CLAMPED : result::OK, d);
    }
    case ID_POSTURE:
      start_posture(pos, seq);
      return reply(result::OK, 0);
    case ID_WHEEL_MOVE: {
      uint16_t d = start_wheel_move(wm, seq);
      return reply(d ? result::OK_CLAMPED : result::OK, d);
    }
    case ID_WHEEL_VELOCITY: {
      uint16_t d = start_wheel_vel(wv, seq);
      return reply(d ? result::OK_CLAMPED : result::OK, d);
    }
#if RISHA_WITH_KNOCK
    case ID_KNOCK:
      start_knock(kn, seq);
      return reply(result::OK, 0);
#endif
#if RISHA_WITH_DEV_HIP
    case ID_DEV_HIP_MOVE: {
      uint16_t d = start_dev_hip(dh, seq);
      return reply(d ? result::OK_CLAMPED : result::OK, d);
    }
#endif
    default:
      return reply(result::ERR_INTERNAL, 0);
  }
}

void Controller::link_lost(uint8_t why) {
  if (!link_) return;
  uint32_t age = now_ - last_hb_;
  // R17: abort everything (MOTION_END first), then LINK_LOST, then nothing.
  abort(0xFF, reason::LINK_LOST, true);
  event(event::LINK_LOST, why, 0xFF, 0, 0, age > 32767 ? 32767 : (int32_t)age, 0);
  link_ = false;
  dup_.valid = false;
  light_[0] = light_[1] = light_[2] = light_[3] = 0;
  light_timed_ = false;
  // Drop queued telemetry: telemetry stops.
  for (auto& s : tx_)
    if (s.used && s.cls == 0) s.used = false;
  start_neck_rest();
  start_reflex_sit(false, 0);
}

// cls: 0 telemetry, 1 log, 2 event; 0xFF = response (same class as events for dropping).
void Controller::queue(uint8_t id, uint8_t seq, const uint8_t* payload, size_t n, uint8_t cls) {
  uint8_t frame[kMaxWireFrame];
  size_t len;
  if (cls == 0xFF) {
    len = n;
    for (size_t i = 0; i < n; ++i) frame[i] = payload[i];
    cls = 2;
  } else {
    len = encode_frame(id, seq, payload, n, frame);
  }
  if (!len) return;
  int slot = -1;
  for (unsigned i = 0; i < kTxSlots; ++i)
    if (!tx_[i].used) { slot = (int)i; break; }
  if (slot < 0) {
    // Full: drop STATE/SENSORS first, then LOG; never a response or event for a lower class.
    for (uint8_t victim = 0; victim < 2 && slot < 0; ++victim) {
      if (victim >= cls) break;
      uint32_t best = 0xFFFFFFFFu;
      for (unsigned i = 0; i < kTxSlots; ++i)
        if (tx_[i].cls == victim && tx_[i].order < best) { best = tx_[i].order; slot = (int)i; }
    }
    ++tx_dropped_;
    if (slot < 0) return;  // the new frame is dropped
  }
  TxSlot& s = tx_[slot];
  s.used = true;
  s.cls = cls;
  s.len = (uint8_t)len;
  s.order = tx_order_++;
  for (size_t i = 0; i < len; ++i) s.bytes[i] = frame[i];
}

size_t Controller::tx_peek() const {
  int slot = -1;
  uint32_t best = 0xFFFFFFFFu;
  for (unsigned i = 0; i < kTxSlots; ++i)
    if (tx_[i].used && tx_[i].order < best) { best = tx_[i].order; slot = (int)i; }
  return slot < 0 ? 0 : tx_[slot].len;
}

size_t Controller::tx_pop(uint8_t* out, size_t max) {
  int slot = -1;
  uint32_t best = 0xFFFFFFFFu;
  for (unsigned i = 0; i < kTxSlots; ++i)
    if (tx_[i].used && tx_[i].order < best) { best = tx_[i].order; slot = (int)i; }
  if (slot < 0 || tx_[slot].len > max) return 0;
  size_t n = tx_[slot].len;
  for (size_t i = 0; i < n; ++i) out[i] = tx_[slot].bytes[i];
  tx_[slot].used = false;
  return n;
}

// Events are staged and sent by flush_events(): at the end of the tick, and before and after each
// command, so that a command's response comes after the events of earlier causes and before the
// events it causes (PROTOCOL.md 10.3). fix_posture: `a` is the posture after the tick's actions (I-6).
void Controller::event(uint8_t ev, uint8_t why, uint8_t mask, uint8_t cmd_id, uint8_t cmd_seq, int32_t a, int32_t b,
                       bool fix_posture) {
  if (ev == event::REFLEX) last_reflex_ = why;
  // Causes for STATE_CHANGE `reason` (I-1). The reasons a command gives (SUPERSEDED, HALTED, STOPPED)
  // are not causes: a change a command causes has reason NONE.
  if ((ev == event::MOTION_END || ev == event::REFLEX || ev == event::FAULT_RAISED || ev == event::LINK_LOST) &&
      why != reason::SUPERSEDED && why != reason::HALTED && why != reason::STOPPED)
    note_reason(why);
  if (!link_) return;
  if (nstage_ >= kStage) flush_events();  // cannot fill in one tick; keeps the order if it ever does
  Staged& st = stage_[nstage_++];
  Event& e = st.e;
  e = Event();
  e.t_ms = now_ - boot_t_;
  e.event = ev;
  e.reason = why;
  e.mask = mask;
  e.cmd_id = cmd_id;
  e.cmd_seq = cmd_seq;
  e.a = (int16_t)(a > 32767 ? 32767 : (a < -32768 ? -32768 : a));
  e.b = (int16_t)(b > 32767 ? 32767 : (b < -32768 ? -32768 : b));
  st.fix_posture = fix_posture;
}

void Controller::flush_events() {
  for (unsigned i = 0; i < nstage_; ++i) {
    Event& e = stage_[i].e;
    if (stage_[i].fix_posture) e.a = posture_;
    uint8_t pl[kMaxPayload];
    size_t n = pack(e, pl);
    queue(ID_EVENT, seq_event_++, pl, n, 2);
  }
  nstage_ = 0;
}

void Controller::after_command() {
  // 7.3 / I-1: the state is recomputed right after each command; a change it causes has reason NONE.
  compute_inhibit();
  compute_posture();
  compute_state(true);
}

uint16_t Controller::io_bits() const {
  uint16_t v = 0;
  if (in_.bumper[0]) v |= B(io::BUMPER_LEFT);
  if (in_.bumper[1]) v |= B(io::BUMPER_RIGHT);
  if (in_.touch_back) v |= B(io::TOUCH_BACK);
  if (in_.grip[0]) v |= B(io::GRIP_LEFT);
  if (in_.grip[1]) v |= B(io::GRIP_RIGHT);
  if (in_.hatch_open) v |= B(io::HATCH_OPEN);
  if (in_.stop_button) v |= B(io::STOP_BUTTON);
  if (in_.dock_power) v |= B(io::DOCK_POWER);
  if (in_.charging) v |= B(io::CHARGING);
  if (floor_ok_) v |= B(io::FLOOR_CONFIRMED);
  if (in_.brain_alive) v |= B(io::BRAIN_ALIVE_LINE);
  if (out_.motor_enable) v |= B(io::MOTOR_ENABLE);
  if (out_.neck_rail) v |= B(io::NECK_RAIL_ON);
  if (out_.small_servo_rail) v |= B(io::SMALL_SERVO_RAIL_ON);
  if (in_.body_present) v |= B(io::BODY_PRESENT);
  if (in_.dev_jumper) v |= B(io::DEV_JUMPER);
  return v;
}

uint8_t Controller::active_mask() const {
  uint8_t m = 0;
  for (unsigned r = 0; r < kResources; ++r)
    if (owner_[r] >= 0) m |= (uint8_t)(1u << r);
  if (sit_.running) m |= kResHips | kResWheels;
  if (neck_rest_) m |= kResCore;
  return m;
}

uint8_t Controller::lease_mask() const {
  uint8_t m = 0;
  for (unsigned r = 0; r < kResources; ++r)
    if (lease_valid_[r] && !expired(now_, lease_end_[r])) m |= (uint8_t)(1u << r);
  return m;
}

void Controller::fill_status(Status& s) const {
  s.state = state_;
  s.posture = posture_;
  s.inhibit = inhibit_;
  s.faults = faults_;
  s.fault_joints = fault_joints_;
  s.body_type = state_ == state::BOOT ? body_type::NONE : id_.body_type;
  s.identity_status = state_ == state::BOOT ? identity_status::NOT_PRESENT : id_.status;
  s.battery_mV = in_.battery_mV;
  s.battery_pct = in_.battery_pct;
  s.io = io_bits();
  s.thermal_step = thermal_step_;
  int8_t hot = -128;
  for (unsigned j = 0; j < kJoints; ++j)
    if (in_.servo_ok[j] && in_.servo_temp_C[j] > hot) hot = in_.servo_temp_C[j];
  s.max_servo_temp_C = hot;
  s.last_fault = last_fault_;
  s.last_reflex = last_reflex_;
  s.uptime_s = (now_ - boot_t_) / 1000u;
  s.rx_errors = rx_errors_;
  for (unsigned r = 0; r < kResources; ++r) {
    uint32_t left = 0;
    if (lease_valid_[r] && !expired(now_, lease_end_[r])) left = lease_end_[r] - now_;
    s.lease_ms_left[r] = (uint16_t)(left > 2000 ? 2000 : left);
    uint32_t il = 0;
    if (owner_[r] >= 0) {
      const Motion& m = mot_[owner_[r]];
      if (m.intent_applies && !expired(now_, m.intent_end)) il = m.intent_end - now_;
    }
    s.intent_ms_left[r] = (uint8_t)(il > 250 ? 250 : il);
  }
}

void Controller::send_state() {
  State s;
  s.t_ms = now_ - boot_t_;
  s.state = state_;
  s.posture = posture_;
  s.inhibit = inhibit_;
  s.faults = faults_;
  s.active_mask = active_mask();
  s.lease_mask = lease_mask();
  for (unsigned j = 0; j < kJoints; ++j) {
    bool avail = in_.servo_ok[j] && (j < kCoreJoints || (out_.motor_enable && id_.body_type == body_type::GLIDE));
    s.joint_pos_cdeg[j] = avail ? in_.servo_pos_cdeg[j] : kNoValue16;
  }
  float track = (float)lim::k_track_um / 1000.0f;
  // the body's forward speed: the measured hub speed less the share a wheel hold commanded (step_wheels)
  float v = 0.5f * (in_.wheel_mm_s[0] + in_.wheel_mm_s[1]) - posture_v_mm_s_;
  float w = (in_.wheel_mm_s[1] - in_.wheel_mm_s[0]) / track;  // rad/s
  s.wheel_v_mm_s = (int16_t)v;
  s.wheel_yaw_cdps = (int16_t)(w * 5729.578f);
  s.odom_x_mm = (int32_t)odom_x_;
  s.odom_y_mm = (int32_t)odom_y_;
  float hd = odom_h_ * 5729.578f;  // cdeg, wrapped to [-18000, 18000)
  while (hd >= 18000.0f) hd -= 36000.0f;
  while (hd < -18000.0f) hd += 36000.0f;
  int32_t hdi = (int32_t)hd;
  if (hdi > 17999) hdi = 17999;
  s.odom_heading_cdeg = (int16_t)hdi;
  s.pitch_cdeg = in_.imu_ok ? in_.pitch_cdeg : 0;
  s.roll_cdeg = in_.imu_ok ? in_.roll_cdeg : 0;
  uint32_t age = now_ - last_hb_;
  s.hb_age_ms = (uint8_t)(age > 255 ? 255 : age);
  uint8_t pl[kMaxPayload];
  size_t n = pack(s, pl);
  queue(ID_STATE, seq_state_++, pl, n, 0);
}

bool Controller::settling() const {
  return out_.motor_enable && id_.body_type == body_type::GLIDE &&
         (!settle_imu_ok_ || now_ - settle_t0_ < (uint32_t)lim::rules::wheel_start_settle_ms);
}

// Q24: the SIM_STATUS payload (host build). Field meanings in messages.json; stop_kind POWER_CUT while the
// stop button's fault holds (founder decision 38: the button cuts the power).
void Controller::sim_status(SimStatus& s) const {
  s = SimStatus();
  s.t_ms = now_ - boot_t_;
  for (unsigned j = 0; j < kJoints; ++j) {
    s.torque_cap_permille[j] = out_.torque_cap_permille[j] > 1000 ? 1000 : out_.torque_cap_permille[j];
    s.current_cap_mA[j] = out_.current_cap_mA[j];
  }
  s.light_pattern = out_.light_pattern;
  s.light_colour = out_.light_colour;
  s.light_brightness_pct = out_.light_brightness_pct;
  s.light_param = out_.light_param;
  uint32_t left = light_timed_ && !expired(now_, light_end_) ? light_end_ - now_ : 0;
  s.light_ms_left = (uint16_t)(left > 60000u ? 60000u : left);
  uint8_t k = stop_kind::NONE;
  if (faults_ & B(faults::STOP_BUTTON)) {
    k = stop_kind::POWER_CUT;
  } else if (wmode_ == WheelMode::Brake || wmode_ == WheelMode::Backoff || estop_wheels_) {
    switch (stop_kind_) {
      case StopKind::Emergency: k = stop_kind::EMERGENCY; break;
      case StopKind::Planned: k = stop_kind::PLANNED; break;
      case StopKind::Slowing: k = stop_kind::SLOWING; break;
      case StopKind::Settle: k = stop_kind::NONE; break;  // the end of a wheel hold: not a stop of a drive
    }
  }
  s.stop_kind = k;
  // the deceleration in use now; 0 when not stopping (messages.json SIM_STATUS.brake_mm_s2)
  if (k == stop_kind::EMERGENCY) s.brake_mm_s2 = (uint16_t)brake_rate();
  else if (k == stop_kind::PLANNED) {  // the planned-stop ramp of step_wheels: 0 to the brake rate
    const float el = (float)(now_ - stop_t0_ + dt_ms_) / (float)lim::k_planned_stop_ramp_ms;
    s.brake_mm_s2 = (uint16_t)(brake_rate() * (el > 1.0f ? 1.0f : el));
  }
  else if (k == stop_kind::SLOWING) s.brake_mm_s2 = (uint16_t)lim::k_wheel_accel_mm_s2;
  else s.brake_mm_s2 = 0;
  uint8_t f = 0;
  if (slope_mode_) f |= (uint8_t)(1u << sim_status_flags::SLOPE_MODE);
  if (retrace_mm_ >= 1.0f) f |= (uint8_t)(1u << sim_status_flags::RETRACE_ACTIVE);
  if (wmode_ == WheelMode::Backoff) f |= (uint8_t)(1u << sim_status_flags::BACKOFF);
  if (wmode_ == WheelMode::Comp) f |= (uint8_t)(1u << sim_status_flags::WHEEL_HOLD);
  if (settling()) f |= (uint8_t)(1u << sim_status_flags::SETTLE);
  s.flags = f;
  int32_t a = (int32_t)retrace_mm_;
  s.retrace_allowance_mm = (uint16_t)(a < 0 ? 0 : (a > 200 ? 200 : a));
}

void Controller::send_sensors() {
  Sensors s;
  s.t_ms = now_ - boot_t_;
  s.battery_mV = in_.battery_mV;
  s.battery_mA = in_.battery_mA;
  s.battery_pct = in_.battery_pct;
  s.pack_temp_C = in_.pack_temp_C;
  for (unsigned j = 0; j < kJoints; ++j) {
    bool present = j < kCoreJoints || id_.body_type == body_type::GLIDE;
    bool ok = present && in_.servo_ok[j];
    s.servo_temp_C[j] = ok ? in_.servo_temp_C[j] : (int8_t)-128;
    s.servo_load_pct[j] = ok ? in_.servo_load_pct[j] : (int8_t)-128;
  }
  for (unsigned i = 0; i < kCliffSensors; ++i) s.cliff_mm[i] = in_.cliff_mm[i];
  s.depth_floor_mm = floor_ahead_mm_;
  s.io = io_bits();
  s.thermal_step = thermal_step_;
  uint8_t pl[kMaxPayload];
  size_t n = pack(s, pl);
  queue(ID_SENSORS, seq_sensors_++, pl, n, 0);
}

void Controller::tick() {
  const uint32_t t = hal_->now_ms();
  // P-01: every rate limit, ramp and integral uses the measured time since the last tick, not a fixed
  // 5 ms. Rate limits and ramps take at most kMaxStepDtMs (a longer gap raises INTERNAL below).
  const uint32_t gap = ticked_ ? t - now_ : kTickMs;
  dt_ms_ = gap;
  {
    uint32_t g = gap < 1u ? 1u : gap;
    dt_ = (float)(g > kMaxStepDtMs ? kMaxStepDtMs : g) / 1000.0f;
    dti_ = (float)(g > 100u ? 100u : g) / 1000.0f;
  }
  // G4: fault INTERNAL (section 14.1) on one gap above the generated rules.max_single_gap_ms (10 ms;
  // realtime_controller.loop_timing.max_single_gap_ms, final audit F1: with no gap above 10 ms no 10 ms cliff
  // mark is skipped and edge-to-brake stays at or under 55 ms; a 15 ms gap would reach 69.5 ms).
  const bool overrun = ticked_ && boot_done_ && gap > kMaxSingleGapMs;
  bool late_run = false;
  // Q1 (revision C): the sum of the last loop_late_window_ticks gaps above loop_late_window_sum_ms (140 ms
  // over 20 ticks, a mean above the 7 ms design limit) latches INTERNAL. A 6.5 ms loop never trips it.
  if (ticked_ && boot_done_) {
    late_sum_ += gap - late_win_[late_idx_];
    late_win_[late_idx_] = gap;
    late_idx_ = (uint8_t)((late_idx_ + 1) % kLateWindowTicks);
    if (late_fill_ < kLateWindowTicks) ++late_fill_;
    late_run = cfg_.late_ticks_to_fault != 0 && late_fill_ >= kLateWindowTicks &&
               late_sum_ > kLateWindowSumMs;
  }
  ticked_ = true;
  now_ = t;
  hal_->read(in_);
  // lights: a timed pattern ends before this tick's outputs are written (it used to end after hal_->write,
  // so the strips and SIM_STATUS showed the pattern one tick past its duration with 0 ms left, which
  // MESSAGES.md reads as "until replaced"; integration lane 2026-12-16, SPEC_ISSUES C-11)
  if (light_timed_ && expired(now_, light_end_)) {
    light_timed_ = false;
    light_[0] = 0;
  }
  if (overrun || late_run) raise_fault(faults::INTERNAL, -1);
  if (state_ == state::BOOT) boot_step();
  if (boot_done_) {
    // Rows that must act before any command of this tick is looked at: R21, BODY_CHANGED, R23, R4,
    // R19, R14 (section 13.2 order), then the link timers (R17, section 11.1), so that a frame that
    // arrives after the deadline is processed with the link already down.
    safety_step_early();
    if (link_) {
      bool alive = in_.brain_alive || (cfg_.dev_build && in_.dev_jumper);
      if (!alive) {
        if (!alive_low_) { alive_low_ = true; alive_low_since_ = now_; }
      } else {
        alive_low_ = false;
      }
      if (transport_closed_) {
        link_lost(reason::LINK_LOST);
      } else if (now_ - last_hb_ >= (uint32_t)lim::k_heartbeat_lost_ms) {
        link_lost(reason::LINK_LOST);
      } else if (alive_low_ && now_ - alive_low_since_ >= (uint32_t)lim::k_brain_alive_low_ms) {
        link_lost(reason::BRAIN_ALIVE_LINE);
      }
    }
    transport_closed_ = false;
    depth_step();
  }
  // Events of these rows stay staged: the first command of the tick flushes them ahead of its response
  // (on_frame), otherwise they go out at the end of the tick in row order (PROTOCOL.md 10.3).
  process_rx();
  if (boot_done_) {
    safety_step();
    motion_step();
  }
  output_guard();
  hal_->write(out_);
  if (boot_done_) emit_steps();
  compute_inhibit();
  compute_posture();
  compute_state(false);
  flush_events();
  if (link_) {
    if (now_ - last_state_tx_ >= (uint32_t)lim::k_state_period_ms) {
      last_state_tx_ += (uint32_t)lim::k_state_period_ms;
      if (now_ - last_state_tx_ >= (uint32_t)lim::k_state_period_ms) last_state_tx_ = now_;
      send_state();
    }
    if (now_ - last_sensors_tx_ >= (uint32_t)lim::k_sensors_period_ms) {
      last_sensors_tx_ += (uint32_t)lim::k_sensors_period_ms;
      if (now_ - last_sensors_tx_ >= (uint32_t)lim::k_sensors_period_ms) last_sensors_tx_ = now_;
      send_sensors();
    }
#if RISHA_WITH_SIM_INPUT
    // Q24: SIM_STATUS (host build only), every 10 ms while the link is up: what the simulated hardware
    // cannot read back (caps, lights, stop kind, brake, revision C flags, the retrace allowance).
    if (cfg_.host_build && now_ - last_sim_status_tx_ >= 10u) {
      last_sim_status_tx_ = now_;
      SimStatus ss;
      sim_status(ss);
      uint8_t pl[kMaxPayload];
      size_t n = pack(ss, pl);
      queue(ID_SIM_STATUS, seq_sim_++, pl, n, 0);
    }
#endif
  }
  (void)bits_of;
}

}  // namespace risha
