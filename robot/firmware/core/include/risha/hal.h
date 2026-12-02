// Hardware abstraction for the Risha spine. The core reads one Inputs snapshot per tick and
// writes one Outputs snapshot per tick; nothing else touches hardware. The RP2350 target and the
// host simulator each implement Hal.
#pragma once
#include <stdint.h>

namespace risha {

constexpr unsigned kJoints = 8;      // N1 N2 H1 H2 H3 T1 HL HR
constexpr unsigned kCoreJoints = 6;  // N1..T1
constexpr int16_t kNoValue16 = 32767;

struct Identity {
  bool present = false;      // BODY_PRESENT pin grounded
  uint8_t status = 1;        // enum identity_status
  uint8_t body_type = 0;     // enum body_type
  uint8_t hw_rev = 0;
  uint8_t serial[8] = {};
};

struct Inputs {
  // Servo buses (A: N1 N2 HL HR Feetech; B: H1 H2 H3 T1 Dynamixel)
  bool servo_ok[kJoints] = {};        // answered in the last bus cycle
  int16_t servo_pos_cdeg[kJoints] = {};
  int8_t servo_temp_C[kJoints] = {};
  int8_t servo_load_pct[kJoints] = {};  // signed % of the programmed cap; |100| = at the cap
  // Hub motors
  bool wheel_ok[2] = {};               // 0 left, 1 right
  int16_t wheel_mm_s[2] = {};          // measured rim speed
  // Inertial sensor
  bool imu_ok = false;
  int16_t pitch_cdeg = 0;              // positive chest up
  int16_t roll_cdeg = 0;               // positive left side up
  uint16_t accel_mg = 1000;            // magnitude of measured acceleration
  // Cliff sensors (bow L, bow R, stern L, stern R) and depth sensor
  bool cliff_ok[4] = {};
  uint8_t cliff_mm[4] = {};            // 254 = 254 or more, 255 = no reading
  uint16_t depth_floor_mm = 65535;     // floor confirmed ahead; 65535 = not available
  // Switches and lines (true = active)
  bool bumper[2] = {};
  bool touch_back = false;
  bool grip[2] = {};
  bool hatch_open = false;
  bool stop_button = false;            // pressed
  bool dock_power = false;
  bool charging = false;
  bool brain_alive = false;            // line high
  bool body_present = false;
  bool dev_jumper = false;
  bool wheel_load_gone = false;        // how this is sensed is open (PROTOCOL.md 17)
  // Battery monitor
  uint16_t battery_mV = 0;
  int16_t battery_mA = 0;
  uint8_t battery_pct = 255;
  int8_t pack_temp_C = -128;
};

struct Outputs {
  bool motor_enable = false;           // undercarriage rail (hips + hub motors)
  bool neck_rail = false;              // N1 N2 (pack voltage)
  bool small_servo_rail = false;       // H1 H2 H3 T1 (5 V)
  bool torque_on[kJoints] = {};
  int16_t target_cdeg[kJoints] = {};   // position target sent to each servo
  uint16_t torque_cap_permille[kJoints] = {};  // Feetech joints
  uint16_t current_cap_mA[kJoints] = {};       // Dynamixel joints
  bool wheel_torque_on = false;
  int16_t wheel_mm_s[2] = {};          // rim speed set-point, 0 left 1 right
  // Speculum strips
  uint8_t light_pattern = 0, light_colour = 0, light_brightness_pct = 0, light_param = 0;
};

class Hal {
 public:
  virtual ~Hal() = default;
  virtual uint32_t now_ms() = 0;                 // monotonic
  virtual void read_identity(Identity& id) = 0;  // once, in BOOT
  virtual bool self_test() = 0;                  // once, in BOOT
  virtual void read(Inputs& in) = 0;             // once per tick
  virtual void write(const Outputs& out) = 0;    // once per tick
};

}  // namespace risha
