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

struct BuildConfig {
  bool dev_build = false;
  bool host_build = false;
  uint8_t reset_reason = 0;  // enum reset_reason
  uint8_t fw_major = 0, fw_minor = 1, fw_patch = 0;
  uint32_t boot_settle_ms = 50;  // self-test time; must be under boot_max_ms
};

// Receives SIM_INPUT payloads (host build only).
class SimSink {
 public:
  virtual ~SimSink() = default;
  virtual void sim_input(const msg::SimInput& m) = 0;
};

enum class MotionType : uint8_t { None, Joint, Posture, WheelMove, WheelVel, Knock, DevHip };

struct Motion {
  bool used = false;
  MotionType type = MotionType::None;
  uint8_t cmd_id = 0, cmd_seq = 0;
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
  uint8_t taps = 0, taps_done = 0;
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

  // ---- observers (tests, host tools)
  uint8_t state() const { return state_; }
  uint8_t posture() const { return posture_; }
  uint16_t inhibit() const { return inhibit_; }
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
  uint16_t rx_errors() const { return rx_errors_; }
  uint32_t tx_dropped() const { return tx_dropped_; }
  float wheel_cmd(int i) const { return wheel_v_[i]; }
  // State-machine coverage: transitions_[from][to] counts.
  uint32_t transitions(int from, int to) const { return trans_[from][to]; }
  uint32_t max_tick_us_hint = 0;  // filled by the host program, not by the core

  // JOINT_LIMITS / MOTION_LIMITS payload builders (also used for the CRC).
  void joint_limits(uint8_t joint, msg::JointLimits& m) const;
  static void motion_limits(msg::MotionLimits& m);

 private:
  // ---- link and commands (controller.cpp)
  void process_rx();
  void on_frame(const Frame& f);
  void handle_command(const Frame& f, uint8_t* resp, size_t* resp_len);
  void ack(uint8_t cmd_id, uint8_t seq, uint8_t result, uint16_t detail, uint8_t* resp, size_t* n);
  uint8_t check_motion(uint8_t id, const Frame& f, uint16_t* detail);
  void link_lost(uint8_t reason);
  void queue(uint8_t id, uint8_t seq, const uint8_t* payload, size_t n, uint8_t cls);
  void event(uint8_t ev, uint8_t reason, uint8_t mask, uint8_t cmd_id, uint8_t cmd_seq, int32_t a, int32_t b);
  void send_state();
  void send_sensors();
  void fill_status(msg::Status& s) const;
  uint16_t io_bits() const;

  // ---- safety monitor (safety.cpp)
  void boot_step();
  void safety_step();
  void raise_fault(unsigned bit, int joint);
  void clear_faults(uint16_t named, uint16_t* still);
  void restore_power_after_fault();
  void compute_inhibit();
  void compute_posture();
  void compute_state(uint8_t reason);
  int32_t cliff_trigger_dmm(int row) const;  // row 0 bow, 1 stern, for the current hip angle
  int32_t pitch_reference() const;
  float hip_mean() const;
  bool standing() const;

  // ---- motion layer (motion.cpp)
  int alloc_motion();
  void take_over(uint8_t mask);
  void end_resources(int mi, uint8_t mask, uint8_t reason);
  uint8_t abort(uint8_t mask, uint8_t reason, bool revoke = true);
  void expire(int mi, uint8_t mask, uint8_t reason);
  uint16_t start_joint_move(const msg::JointMove& m, uint8_t seq);
  void start_posture(const msg::Posture& m, uint8_t seq);
  uint16_t start_wheel_move(const msg::WheelMove& m, uint8_t seq);
  uint16_t start_wheel_vel(const msg::WheelVelocity& m, uint8_t seq);
  void start_knock(const msg::Knock& m, uint8_t seq);
  uint16_t start_dev_hip(const msg::DevHipMove& m, uint8_t seq);
  void ramp_wheels(float tv, float td, float accel);
  void reflex(uint8_t why, uint8_t mask, int32_t a, int32_t b);
  void stop_resource(uint8_t mask, bool hips_hold);
  void start_reflex_sit(bool backoff_allowed, int backoff_dir);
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
  uint32_t limits_crc_ = 0;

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
  uint8_t seq_state_ = 0, seq_sensors_ = 0, seq_event_ = 0, seq_log_ = 0;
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
  uint16_t inhibit_ = 0;
  uint16_t faults_ = 0;
  uint8_t fault_joints_ = 0;
  uint8_t last_fault_ = 255, last_reflex_ = 0;
  uint32_t trans_[8][8] = {};
  bool held_ = false;
  uint32_t held_clear_since_ = 0;
  bool held_clearing_ = false;
  uint32_t lowacc_since_ = 0;
  bool lowacc_ = false;
  uint8_t cliff_row_bits_ = 0;  // bit0 bow, bit1 stern
  uint32_t cliff_since_[4] = {};
  bool cliff_cond_[4] = {};
  bool tilt_ = false;
  uint32_t tilt_since_ = 0, tilt_ok_since_ = 0;
  bool tilt_cond_ = false;
  uint8_t thermal_step_ = 0;
  bool battery_low_ = false;
  uint32_t batt_low_since_ = 0, batt_crit_since_ = 0;
  bool batt_low_cond_ = false, batt_crit_cond_ = false;
  bool bumper_ = false, back_ = false, hatch_ = false;
  bool tuck_ = false;
  uint32_t last_hw_motion_ = 0;
  uint32_t silent_since_[kJoints + 2 + 1 + 4] = {};  // servos, wheels, imu, cliffs
  bool silent_[kJoints + 2 + 1 + 4] = {};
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
  float hip_vel_ = 0;             // commanded hip velocity, cdeg/s (for compensation and caps)
  // reflex sequences
  struct Sit {
    bool running = false, pending = false;
    uint8_t phase = 0;
    uint32_t t = 0;
    int backoff_dir = 0;  // +1 forward, -1 reverse, 0 none
    float backoff_done = 0;
    uint8_t row = 0;
  } sit_;
  bool neck_rest_ = false, neck_rest_pending_ = false;
  // wheels
  enum class WheelMode : uint8_t { Idle, Brake, Move, Vel, Comp, Backoff };
  WheelMode wmode_ = WheelMode::Idle;
  float wheel_v_[2] = {};       // commanded rim speeds, mm/s
  float prev_wheel_out_[2] = {};
  float v_c_ = 0, w_c_ = 0;     // commanded centre speed and rim difference (mm/s)
  float odom_x_ = 0, odom_y_ = 0, odom_h_ = 0;  // mm, mm, rad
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
