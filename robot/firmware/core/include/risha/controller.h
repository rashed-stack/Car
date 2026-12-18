// The Risha spine controller: link, command checks, state machine, safety monitor (reflexes and
// faults), posture sequencer, joint trajectories and wheel controller. One instance, statically
// allocated, driven by tick() every loop_period_ms. Portable C++17: no heap, no exceptions, no RTTI.
#pragma once
#include <stddef.h>
#include <stdint.h>

#include "risha/codec.h"
#include "risha/hal.h"
#include "risha_gen/limits.h"
#include "risha_gen/msgs.h"

namespace risha {

constexpr uint32_t kTickMs = (uint32_t)lim::k_loop_period_ms;
constexpr unsigned kResources = 8;  // N1 N2 H1 H2 H3 T1 HIPS WHEELS
constexpr uint8_t kResHips = 1u << 6;
constexpr uint8_t kResWheels = 1u << 7;
constexpr uint8_t kResCore = 0x3F;
constexpr uint8_t kResNeckHead = 0x1F;  // N1 N2 H1 H2 H3

// Firmware-chosen figures that the spec and protocol do not give (review/mind SPEC_CHANGES_PROPOSED.md,
// proposals Q1 to Q12). Each is named where it is used; README "Open spec proposals" lists them.
// Q1 (revision C, spec loop_timing): INTERNAL latches when one gap exceeds rules.max_single_gap_ms or the
// sum of the last rules.loop_late_window_ticks gaps exceeds rules.loop_late_window_sum_ms. All three come
// from the generated limits; the window length below is the generated figure, not a copy of it.
constexpr uint32_t kLateTickSlackMs = 0;
constexpr uint16_t kLateTicksToFault = (uint16_t)lim::rules::loop_late_window_ticks;
constexpr uint8_t kLateWindowTicks = (uint8_t)lim::rules::loop_late_window_ticks;
constexpr uint32_t kLoopDesignLimitMs = (uint32_t)lim::rules::loop_design_limit_ms;
constexpr uint32_t kLateWindowSumMs = (uint32_t)lim::rules::loop_late_window_sum_ms;
constexpr uint32_t kMaxSingleGapMs = (uint32_t)lim::rules::max_single_gap_ms;
static_assert(kLateWindowSumMs == kLateWindowTicks * kLoopDesignLimitMs, "loop window figures disagree");
// Rate limits, ramps and integrals use the measured time since the last tick, at most this (P-01).
constexpr uint32_t kMaxStepDtMs = 4 * kTickMs;
// Q2 (spec posture.sit_done_rule): MOTOR_ENABLE goes low once the hips are measured at the sit angle, and
// at the latest (never before planned + sit_arrive_margin_ms) when a hip moved under 1 deg in
// sit_no_progress_ms, a hip goes limp, or sit_give_up_ms after the planned arrival.
constexpr uint32_t kSitArriveMarginMs = (uint32_t)lim::rules::sit_arrive_margin_ms;
constexpr uint32_t kSitNoProgressMs = (uint32_t)lim::rules::sit_no_progress_ms;
constexpr uint32_t kSitGiveUpMs = (uint32_t)lim::rules::sit_give_up_ms;
constexpr int32_t kSitProgressCdeg = 100;  // "moved under 1 deg" (spec posture.sit_done_rule)
// Q3: measured wheel speed further than this from the commanded speed for this long raises WHEEL_BUS (P-04).
constexpr int32_t kWheelMismatchMmS = (int32_t)lim::rules::wheel_mismatch_mm_s;
constexpr uint32_t kWheelMismatchMs = (uint32_t)lim::rules::wheel_mismatch_ms;
// Q4 / Q8 (spec cliff.stale_reading): a cliff sensor whose reading number has not moved for this long is
// stale; its reading counts as no floor, and R23 raises CLIFF_SENSOR after cliff_stale_fault_ms more.
constexpr uint32_t kCliffStaleMs = (uint32_t)lim::rules::cliff_stale_ms;
constexpr uint32_t kCliffStaleFaultMs = (uint32_t)lim::rules::cliff_stale_fault_ms;
static_assert(kCliffStaleMs == (uint32_t)lim::rules::cliff_stale_readings * (uint32_t)lim::rules::cliff_read_period_ms,
              "stale time is two reading periods");
static_assert(lim::rules::cliff_sensor_count == (int32_t)kCliffSensors, "six cliff sensors");
// Q11 (P-05): a transmit queue that cannot drain into the USB buffer for this long is link loss (R17).
constexpr uint32_t kTxBlockedLinkLossMs = (uint32_t)lim::rules::transmit_blocked_ms;
// Q12 (spec power_up_grace): each hip servo and hub motor has this long after MOTOR_ENABLE rises for its
// first answer; once it has answered (or after this) the 50 ms silence rule applies.
constexpr uint32_t kPowerUpGraceMs = (uint32_t)lim::rules::power_up_grace_ms;
// Knock bench gate (founder decision 35): compiled in only where RISHA_WITH_KNOCK is 1. The default is the
// generated rules.knock_enabled; the host build sets 1 so the tests exercise the knock.
#ifndef RISHA_WITH_KNOCK
#define RISHA_WITH_KNOCK RISHA_KNOCK_ENABLED_BY_LIMITS
#endif

struct BuildConfig {
  bool dev_build = false;
  bool host_build = false;
  uint8_t reset_reason = 0;  // enum reset_reason
  uint8_t fw_major = 0, fw_minor = 1, fw_patch = 0;
  uint32_t boot_settle_ms = 50;  // self-test time; must be under boot_max_ms (host build: host_boot_ms)
  // Q1: late ticks in a row that latch INTERNAL (0: only the protocol's "more than two ticks" rule).
  uint16_t late_ticks_to_fault = kLateTicksToFault;
  // Q5 (P-07), revision C: the most the cliff back-off may move, by the posture when the cliff was seen:
  // [0] SIT, [1] STAND, [2] TALL. The generated rules.backoff_*_mm (0, 20, 0) are the defaults; a value here
  // can only lower them. The back-off also stays inside the retrace allowance (backoff_limit_mm).
  uint16_t backoff_mm[3] = {(uint16_t)lim::rules::backoff_sit_mm, (uint16_t)lim::rules::backoff_stand_mm,
                            (uint16_t)lim::rules::backoff_tall_mm};
};

// Receives SIM_INPUT payloads (host build only).
class SimSink {
 public:
  virtual ~SimSink() = default;
  virtual void sim_input(const msg::SimInput& m) = 0;
};

enum class MotionType : uint8_t { None, Joint, Posture, WheelMove, WheelVel, Knock, DevHip };

// How the wheels stop (PROTOCOL.md 8.1): emergency at the brake rate from the first tick; planned
// with the brake rate ramped from 0 over planned_stop_ramp_ms; planned slowing at wheel_accel_mm_s2.
// Settle: the end of a posture change's wheel compensation, at the brake rate but not an emergency stop.
enum class StopKind : uint8_t { Emergency, Settle, Planned, Slowing };

// Cliff sensor rows (bits of cliff_row_bits_): bow (sensors 0, 1), stern (2, 3), side (4, 5).
constexpr uint8_t kRowBow = 1, kRowStern = 2, kRowSide = 4;

// A straight-line path of N1..H3 through at most two points (spine-owned postures, knock, return).
struct NeckPath {
  bool active = false;
  uint8_t n = 0, i = 0;
  uint8_t jmask = 0x1F;       // joints moved (N1..H3; R17 adds T1)
  int32_t wp[2][6] = {};
};

struct Motion {
  bool used = false;
  MotionType type = MotionType::None;
  uint8_t cmd_id = 0, cmd_seq = 0;
  uint32_t order = 0;        // start order (older first when several end in one tick)
  uint8_t mask = 0;          // resources it still owns
  uint8_t lease_mask = 0;    // resources whose lease it needs (R9 applies to these)
  uint8_t flags = 0;
  bool intent_applies = true;
  uint32_t intent_end = 0;
  uint8_t phase = 0;
  uint32_t phase_t = 0;
  // Joint / DevHip
  uint32_t t_end = 0;
  bool world_hold = false;
  int16_t hold_pitch = 0, hold_roll = 0, hold_h2 = 0, hold_h3 = 0;
  // Posture
  uint8_t pose = 0;
  int32_t hip_target = 0;
  // Wheels
  float s_total = 0, s_done = 0;  // planned rim/centre distance of the current phase, mm
  float turn_total = 0, dist_total = 0;
  int8_t turn_sign = 1, dist_sign = 1;
  float v_cap_req = 0, yaw_cap_req = 0;  // asked (already clamped to the table)
  float v_set = 0, w_set = 0;            // WheelVel set-points (centre mm/s, rim mm/s difference)
  float meas_dist = 0, meas_heading = 0, path = 0;
  // Knock
  uint8_t taps = 0, taps_done = 0, contacts = 0;
  int32_t press_to = 0;       // N1 limit of the present press (cdeg)
  bool contact = false;
  bool missed = false;        // N1 reached env_n1_max with no contact: no further taps
  // Wheels: a planned stop in progress; MOTION_END with this reason when the wheels are at rest
  uint8_t ending = 0;
  bool capping = false;       // WHEEL_VELOCITY: stopping for the travel cap (I-4)
  uint8_t cap_reason = 0;     // reason of that stop: TRAVEL_CAP, or RETRACE_LIMIT for a reverse run
  bool started = false;       // the wheel start settle has passed (the drive has begun)
  // Spine-owned posture or knock: which pose (0 none)
  uint8_t owned_pose = 0;
};

class Controller {
 public:
  void begin(Hal* hal, const BuildConfig& cfg, SimSink* sim = nullptr);
  // Bytes from the brain. Buffered; processed at the start of the next tick.
  void rx(const uint8_t* p, size_t n);
  // One control period. Reads inputs, processes received frames, runs the safety monitor and the
  // motion layer, writes outputs, queues telemetry.
  void tick();
  // Host build: the TCP client went away (link loss at once).
  void transport_closed();
  // Pops one whole frame (with delimiter) from the transmit queue. Returns its length or 0.
  size_t tx_pop(uint8_t* out, size_t max);
  // Length of the frame tx_pop would return next, or 0 (lets a transport write whole frames only).
  size_t tx_peek() const;

  // ---- observers (tests, host tools)
  uint8_t state() const { return state_; }
  uint8_t posture() const { return posture_; }
  uint32_t inhibit() const { return inhibit_; }
  bool reflex_sit_running() const { return sit_.running; }
  bool emergency_stop_running() const { return estop_wheels_; }
  bool floor_confirmed() const { return floor_ok_; }
  float joint_cmd(int j) const { return cmd_[j]; }
  uint16_t envelope_violation_now() const;  // of the present commanded N1..H3 point
  uint16_t faults() const { return faults_; }
  bool link_up() const { return link_; }
  uint8_t active_mask() const;
  uint8_t lease_mask() const;
  const Outputs& outputs() const { return out_; }
  const Inputs& inputs() const { return in_; }
  uint32_t now() const { return now_; }
  uint8_t thermal_step() const { return thermal_step_; }
  uint8_t battery_step() const;
  uint8_t body_type() const { return id_.body_type; }
  uint32_t limits_crc() const { return limits_crc_; }
  uint32_t limits_ext_crc() const { return limits_ext_crc_; }
  // revision C observers (also reported in SIM_STATUS on the host build)
  bool slope_mode() const { return slope_mode_; }
  float retrace_allowance_mm() const { return retrace_mm_; }
  bool wheel_hold() const { return wmode_ == WheelMode::Comp; }
  bool settling() const;
  bool backing_off() const { return wmode_ == WheelMode::Backoff; }
  uint8_t cliff_rows() const { return cliff_row_bits_; }
  void sim_status(msg::SimStatus& s) const;
  uint32_t last_dt_ms() const { return dt_ms_; }
  float backoff_done_mm() const { return sit_.backoff_done; }
  // The edge reflex's two layers of "the wheels move by themselves only standing" (PROTOCOL.md 13.5; each is
  // tested on its own, CHECK-MIND M3): which way a cliff trip backs off (0 none; -1 reverse, +1 forward) from the
  // posture and the motion now, and how far a back-off may go in the posture now.
  int edge_backoff_dir(bool moving, uint8_t rising, uint8_t now_rows) const;
  uint16_t backoff_limit_mm(int dir) const;  // dir -1 reverse (inside the allowance), +1 forward
  // The back-off direction the edge reflex gave start_reflex_sit at its last cliff trip (0: none; layer 1 as the
  // sit received it, before the posture's figure): the whole-chain tests read it, because with layer 2 in place a
  // wrong decision moves no wheel (CHECK-MIND M102, M103; recorded inside start_reflex_sit since M204, so a reflex
  // that passes its own decision shows here). Observer only; nothing in the core reads it.
  int last_edge_backoff_dir() const { return edge_dir_last_; }
  uint16_t rx_errors() const { return rx_errors_; }
  uint32_t tx_dropped() const { return tx_dropped_; }
  float wheel_cmd(int i) const { return wheel_v_[i]; }
  // State-machine coverage: transitions_[from][to] counts.
  uint32_t transitions(int from, int to) const { return trans_[from][to]; }
  uint32_t max_tick_us_hint = 0;  // filled by the host program, not by the core

  // JOINT_LIMITS / MOTION_LIMITS / SAFETY_LIMITS payload builders (also used for the CRC).
  void joint_limits(uint8_t joint, msg::JointLimits& m) const;
  static void motion_limits(msg::MotionLimits& m);
  static void safety_limits(msg::SafetyLimits& m);
  // PROTOCOL.md 8.12, in integers exactly as written: the envelope_violation bits of a point
  // (N1, N2, H1, H2, H3 in cdeg); 0 = inside.
  static uint16_t envelope_violation(const int32_t* p);

 private:
  // ---- link and commands (controller.cpp)
  void process_rx();
  void on_frame(const Frame& f);
  void handle_command(const Frame& f, uint8_t* resp, size_t* resp_len);
  void ack(uint8_t cmd_id, uint8_t seq, uint8_t result, uint16_t detail, uint8_t* resp, size_t* n);
  uint8_t check_motion(uint8_t id, const Frame& f, uint16_t* detail);
  void link_lost(uint8_t reason);
  void queue(uint8_t id, uint8_t seq, const uint8_t* payload, size_t n, uint8_t cls);
  void event(uint8_t ev, uint8_t reason, uint8_t mask, uint8_t cmd_id, uint8_t cmd_seq, int32_t a, int32_t b,
             bool fix_posture = false);
  void flush_events();
  void after_command();
  void send_state();
  void send_sensors();
  void fill_status(msg::Status& s) const;
  uint16_t io_bits() const;

  // ---- safety monitor (safety.cpp)
  void boot_step();
  void safety_step_early();
  void safety_step();
  void emit_steps();
  void note_reason(uint8_t why);
  void depth_step();
  bool depth_frame_flat(const DepthFrame& f, uint16_t* flat_ahead) const;
  bool seated_posture() const;
  void raise_fault(unsigned bit, int joint);
  void clear_faults(uint16_t named, uint16_t* still);
  void restore_power_after_fault();
  void compute_inhibit();
  void compute_posture();
  void compute_state(bool command_caused);
  int32_t cliff_trigger_dmm(int row) const;  // row 0 bow, 1 stern, for the current hip angle
  int32_t pitch_reference() const;
  float hip_mean() const;
  bool standing() const;
  void slope_mode_step(int32_t pe, int32_t re);
  void retrace_clear();
  void retrace_step();

  // ---- motion layer (motion.cpp)
  int alloc_motion();
  void take_over(uint8_t mask);
  void end_resources(int mi, uint8_t mask, uint8_t reason);
  void finish_wheels(int mi);
  uint8_t abort(uint8_t mask, uint8_t reason, bool revoke = true);
  void brake(StopKind k);
  uint16_t check_envelope_cmd(const msg::JointMove& m) const;
  void path_start(NeckPath& p, const int32_t* to, bool via_approach, uint8_t jmask);
  bool path_step(NeckPath& p);
  void start_neck_return(uint8_t jmask);
  void envelope_guard(const float* prev);
  void expire(int mi, uint8_t mask, uint8_t reason);
  uint16_t start_joint_move(const msg::JointMove& m, uint8_t seq);
  void start_posture(const msg::Posture& m, uint8_t seq);
  uint16_t start_wheel_move(const msg::WheelMove& m, uint8_t seq);
  uint16_t start_wheel_vel(const msg::WheelVelocity& m, uint8_t seq);
  void start_knock(const msg::Knock& m, uint8_t seq);
  uint16_t start_dev_hip(const msg::DevHipMove& m, uint8_t seq);
  void ramp_wheels(float tv, float td, float accel);
  void reflex(uint8_t why, uint8_t mask, int32_t a, int32_t b);
  void stop_resource(uint8_t mask, uint8_t why);
  void start_reflex_sit(bool backoff_allowed, int backoff_dir, bool lower_only = false);
  void start_neck_rest();
  float plan_joints(uint8_t jmask, const int32_t* target, uint32_t duration_ms, bool rate_override, float rate_cdps);
  float joint_cap_cdps(int j) const;
  float wheel_v_cap_fwd() const;
  float wheel_v_cap_rev() const;
  float wheel_yaw_cap_dps() const;
  void motion_step();
  void step_motion(int mi);
  void step_reflex_sit();
  void step_joints();
  void step_wheels();
  void output_guard();
  bool hips_at(int32_t target) const;
  bool joints_at_targets(uint8_t jmask) const;
  int32_t motion_a(const Motion& m) const;
  bool hips_powered_ok() const;
  bool hips_measured_at(int32_t target) const;
  int hip_lagging() const;  // the hip furthest from its command (6 HL, 7 HR) or -1 if both
  float brake_rate() const;                   // the brake in force: 1800 mm/s2 in slope mode, else 2000

  Hal* hal_ = nullptr;
  SimSink* sim_ = nullptr;
  BuildConfig cfg_;
  Identity id_;
  Inputs in_;
  Outputs out_;
  uint32_t now_ = 0, boot_t_ = 0;
  bool boot_done_ = false;
  bool first_tick_ = true;
  bool ticked_ = false;  // tick() has run at least once (for the overrun check)
  uint32_t dt_ms_ = kTickMs;       // measured time since the last tick
  float dt_ = (float)kTickMs / 1000.0f;   // the same in s, clamped to kMaxStepDtMs (rate limits, ramps)
  float dti_ = (float)kTickMs / 1000.0f;  // the same in s, clamped to 100 ms (odometry and travel)
  uint16_t late_ticks_ = 0;
  uint32_t late_win_[20] = {};
  uint32_t late_sum_ = 0;
  uint8_t late_idx_ = 0, late_fill_ = 0;
  uint32_t limits_crc_ = 0;
  uint32_t limits_ext_crc_ = 0;
  uint32_t last_sim_status_tx_ = 0;

  // link
  FrameReader reader_{true, msg::Dir::BrainToSpine};
  uint8_t rxbuf_[1024] = {};
  size_t rx_head_ = 0, rx_tail_ = 0;
  bool link_ = false;
  bool transport_closed_ = false;
  uint32_t last_hb_ = 0;
  uint32_t alive_low_since_ = 0;
  bool alive_low_ = false;
  uint16_t rx_errors_ = 0;
  uint8_t seq_state_ = 0, seq_sensors_ = 0, seq_event_ = 0, seq_log_ = 0, seq_sim_ = 0;
  uint32_t last_state_tx_ = 0, last_sensors_tx_ = 0;
  struct Dup {
    bool valid = false;
    uint8_t id = 0, seq = 0, len = 0;
    uint8_t payload[msg::kMaxPayload] = {};
    uint8_t resp[msg::kMaxWireFrame] = {};
    uint8_t resp_len = 0;
    uint32_t t = 0;
  } dup_;

  // transmit queue: whole frames, three classes (0 telemetry, 1 log, 2 response/event)
  static constexpr unsigned kTxSlots = 32;
  struct TxSlot {
    bool used = false;
    uint8_t cls = 0;
    uint8_t len = 0;
    uint32_t order = 0;
    uint8_t bytes[msg::kMaxWireFrame] = {};
  } tx_[kTxSlots];
  uint32_t tx_order_ = 0;
  uint32_t tx_dropped_ = 0;

  // state
  uint8_t state_ = 0;
  uint8_t posture_ = 5;
  uint32_t inhibit_ = 0;
  uint16_t faults_ = 0;
  uint8_t fault_joints_ = 0;
  uint8_t last_fault_ = 255, last_reflex_ = 0;
  uint32_t trans_[8][8] = {};
  bool held_ = false;
  uint32_t held_clear_since_ = 0;
  bool held_clearing_ = false;
  uint32_t lowacc_since_ = 0;
  bool lowacc_ = false;
  uint8_t cliff_row_bits_ = 0;  // kRowBow, kRowStern, kRowSide
  int8_t edge_dir_last_ = 0;    // last_edge_backoff_dir(): observer only, set in start_reflex_sit
  uint16_t cliff_seq_seen_[kCliffSensors] = {};
  bool cliff_seq_valid_[kCliffSensors] = {};
  uint8_t cliff_cls_[kCliffSensors][2] = {};  // last two readings: 0 under, 1 beyond, 2 no reading ([0] newest)
  uint8_t cliff_n_[kCliffSensors] = {};       // readings seen (up to 2)
  uint8_t cliff_last_mm_[kCliffSensors] = {};
  uint16_t cliff_age_seq_[kCliffSensors] = {};  // staleness (P-14, Q8): last sequence number seen and when
  uint32_t cliff_age_t_[kCliffSensors] = {};
  bool cliff_age_valid_[kCliffSensors] = {};
  uint32_t wheel_mis_since_[2] = {};  // P-04: measured far from commanded since
  bool wheel_mis_[2] = {};
  // slope (R24)
  bool slope_ = false;
  bool slope_cond_ = false, slope_clear_cond_ = false;
  uint32_t slope_since_ = 0, slope_clear_since_ = 0;
  // slope mode (revision C, PROTOCOL.md 13.3): on at rules.slope_mode_on_cdeg, off after
  // slope_mode_off_persist_ms under slope_mode_off_cdeg
  bool slope_mode_ = false;
  bool slope_over_ = false, slope_under_ = false;
  uint32_t slope_over_since_ = 0, slope_under_since_ = 0;
  // wheel start settle (spec wheel_start_settle_ms): wheels wait this long for a valid slope figure after
  // power-up, set-down, body change or a hip move; settle_t0_ is when the wait began
  uint32_t settle_t0_ = 0;
  bool settle_imu_ok_ = false;
  bool held_was_ = false;
  // retrace allowance (PROTOCOL.md 13.4)
  float retrace_mm_ = 0;
  int32_t retrace_yaw_ref_ = 0;    // inertial yaw when the straight run began
  float retrace_odom_h_ref_ = 0;   // odometry heading at the same moment
  bool retrace_ref_valid_ = false;  // floor confirmation (PROTOCOL.md 8.5)
  uint32_t depth_seq_seen_ = 0;
  struct DepthRec { bool valid = false; bool ok = false; uint32_t captured = 0; uint16_t flat = 0; } depth_rec_[2];
  bool floor_ok_ = false;
  uint16_t floor_ahead_mm_ = 65535;
  bool estop_wheels_ = false;   // an emergency wheel stop is running (C13)
  StopKind stop_kind_ = StopKind::Emergency;
  uint32_t stop_t0_ = 0;
  uint32_t motion_order_ = 0;
  // events staged in this tick (sent in order by flush_events)
  struct Staged { msg::Event e; bool fix_posture; };
  static constexpr unsigned kStage = 24;
  Staged stage_[kStage];
  uint8_t nstage_ = 0;
  int hot_joint_ = -1;
  int hot_C_ = -128;
  uint8_t thermal_reported_ = 0;
  bool tilt_ = false;
  uint32_t tilt_since_ = 0, tilt_ok_since_ = 0;
  bool tilt_cond_ = false;
  uint8_t thermal_step_ = 0;
  bool battery_low_ = false;
  uint32_t batt_low_since_ = 0, batt_crit_since_ = 0;
  bool batt_low_cond_ = false, batt_crit_cond_ = false;
  bool bumper_ = false, back_ = false, hatch_ = false;
  uint8_t owned_posture_ = 0;   // TUCK, PREEN_LEFT or PREEN_RIGHT once that POSTURE has finished
  uint8_t owned_path_ = 0;      // the neck is on a spine-owned path (pose value; KNOCK uses 0xFE)
  uint32_t last_hw_motion_ = 0;
  uint32_t silent_since_[kJoints + 2 + 1 + kCliffSensors] = {};  // servos, wheels, imu, cliffs
  bool silent_[kJoints + 2 + 1 + kCliffSensors] = {};
  bool me_answered_[4] = {};  // Q12: HL, HR, hub L, hub R answered since MOTOR_ENABLE rose
  uint32_t stall_since_[kJoints] = {};
  int16_t stall_ref_[kJoints] = {};
  bool stall_track_[kJoints] = {};
  bool limp_[kJoints] = {};
  bool body_present_boot_ = false;
  uint32_t me_on_since_ = 0;
  uint32_t rail_on_since_ = 0;
  uint8_t tick_reason_ = 0;
  uint8_t batt_step_reported_ = 0;  // battery step last sent in EVENT BATTERY_STEP (0 NORMAL)
  uint8_t prev_batt_step_ = 0;
  bool me_was_on_ = false;
  bool rails_were_on_ = false;

  // motion
  Motion mot_[8];
  int8_t owner_[kResources] = {-1, -1, -1, -1, -1, -1, -1, -1};
  bool lease_valid_[kResources] = {};
  uint32_t lease_end_[kResources] = {};
  // joints
  float cmd_[kJoints] = {};
  bool has_cmd_[kJoints] = {};
  bool seg_active_[kJoints] = {};
  float seg_from_[kJoints] = {}, seg_to_[kJoints] = {};
  uint32_t seg_t0_[kJoints] = {}, seg_dur_[kJoints] = {};
  float seg_rate_[kJoints] = {};  // 0 = cap in force; otherwise this rate (reflex sit)
  float hip_vel_ = 0;             // commanded hip velocity, cdeg/s (for the wheel hold and caps)
  float pitch_rate_ = 0;          // measured torso pitch rate, cdeg/s (wheel hold)
  int16_t pitch_prev_ = 0;
  bool pitch_prev_ok_ = false;
  // reflex sequences
  struct Sit {
    bool running = false, pending = false;
    uint8_t phase = 0;
    uint32_t t = 0;
    int backoff_dir = 0;  // +1 forward, -1 reverse, 0 none
    float backoff_done = 0;
    uint16_t backoff_max = 0;  // mm, by the posture when the sit started (Q5)
    uint8_t row = 0;
    uint32_t deadline = 0;     // hips planned at the sit angle + kSitArriveMarginMs (Q2)
    uint32_t planned = 0;      // the planned arrival (Q2 give-up bound)
    bool late = false;         // the deadline passed: fault raised, waiting for the measured hips
    int16_t prog_ref[2] = {};  // Q2: measured hips when progress was last seen, and when
    uint32_t prog_t = 0;
    bool lower = false;        // slope mode: lower TALL to STAND (motors stay on), not a sit
    bool keep_retrace = false; // a cliff reflex sit keeps the retrace allowance while nothing moves (13.4)
    int32_t lower_to = 0;
  } sit_;
  bool neck_rest_ = false, neck_rest_pending_ = false;
  uint8_t neck_rest_mask_ = 0;   // joints the return to rest moves (busy for commands)
  uint8_t neck_rest_pending_mask_ = 0;
  NeckPath seq_path_;            // the path of the running spine-owned posture or knock
  bool knock_soft_ = false;      // N1 torque cap lowered (knock final approach and press)
  uint8_t takeover_mask_ = 0;    // resources the command being started takes over
  uint8_t noted_reason_ = 0;     // highest-priority cause since the last state computation (I-1)
  // wheels
  enum class WheelMode : uint8_t { Idle, Brake, Move, Vel, Comp, Backoff };
  WheelMode wmode_ = WheelMode::Idle;
  float wheel_v_[2] = {};       // commanded rim speeds, mm/s
  float prev_wheel_out_[2] = {};
  float v_c_ = 0, w_c_ = 0;     // commanded centre speed and rim difference (mm/s)
  float odom_x_ = 0, odom_y_ = 0, odom_h_ = 0;  // mm, mm, rad
  bool comp_out_ = false;        // the last wheel output was posture compensation (not odometry, I-3)
  float posture_v_mm_s_ = 0;     // the hub speed of the interval just measured that was the posture's (hold), mm/s
  bool me_cmd_ = false;          // motor enable wanted by the sequencer
  bool rails_cmd_ = false;
  // lights
  uint8_t light_[4] = {};
  bool light_timed_ = false;
  uint32_t light_end_ = 0;
  uint32_t log_window_ = 0;
  uint8_t log_count_ = 0;
};

}  // namespace risha
