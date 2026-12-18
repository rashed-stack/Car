// Hardware abstraction for the Risha spine. The core reads one Inputs snapshot per tick and
// writes one Outputs snapshot per tick; nothing else touches hardware. The RP2350 target and the
// host simulator each implement Hal.
#pragma once
#include <stdint.h>

namespace risha {

constexpr unsigned kJoints = 8;      // N1 N2 H1 H2 H3 T1 HL HR
constexpr unsigned kCoreJoints = 6;  // N1..T1
constexpr int16_t kNoValue16 = 32767;
// Revision C: six cliff sensors (bow L, bow R, stern L, stern R, side L, side R; cliff_sensors bits 0 to 5).
constexpr unsigned kCliffSensors = 6;

struct Identity {
  bool present = false;      // BODY_PRESENT pin grounded
  uint8_t status = 1;        // enum identity_status
  uint8_t body_type = 0;     // enum body_type
  uint8_t hw_rev = 0;
  uint8_t serial[8] = {};
};

// Parses the keel identity memory (PROTOCOL.md 17.1: 'R' 'B', layout 1, type, hardware revision,
// 8 serial bytes, CRC-32 of bytes 0..12 low byte first). present: the BODY_PRESENT pin is grounded.
// img == nullptr: no answer at the memory's address. n: bytes read. Fills every field of id.
void parse_identity(bool present, const uint8_t* img, unsigned n, Identity& id);

// One depth-sensor frame, as the driver hands it over. The driver knows the sensor's mounting and
// gives, per zone that looks at the floor ahead, the measured range, the range a flat floor would
// give in the present pose, and how far ahead of the drive-wheel contact the zone looks. The core
// applies the floor-confirmation rule (PROTOCOL.md 8.5) to these numbers.
constexpr unsigned kDepthZones = 8;
struct DepthFrame {
  uint32_t seq = 0;                         // +1 per new frame; 0 = no frame yet (no sensor or driver)
  uint16_t age_ms = 0;                      // from capture to this read
  uint8_t nzones = 0;                       // zones in use, nearest first
  uint16_t zone_mm[kDepthZones] = {};       // measured range; 0 = no return
  uint16_t zone_expected_mm[kDepthZones] = {};
  uint16_t zone_ahead_mm[kDepthZones] = {}; // floor distance ahead of the drive-wheel contact
  uint8_t bow_floor_mm[2] = {};             // the two zones nearest the bow, as floor distance below the
                                            // bow cliff sensors (left, right), for the cross-check
  uint16_t surface_ahead_mm = 65535;        // knock: nearest surface ahead of the bow; 65535 none
  uint16_t surface_reach_err_mm = 65535;    // knock: distance between that surface and the knock pose's reach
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
  // Revision C (wheels.reverse_rule): the inertial yaw, continuous (not wrapped), positive turning left.
  // The retrace rule holds the heading on it and compares it with wheel odometry (slip).
  int32_t yaw_cdeg = 0;
  // Cliff sensors (bow L, bow R, stern L, stern R, side L, side R) and depth sensor
  bool cliff_ok[kCliffSensors] = {};
  uint8_t cliff_mm[kCliffSensors] = {};   // latest reading; 254 = 254 or more, 255 = no reading
  uint16_t cliff_seq[kCliffSensors] = {}; // +1 per new range the sensor delivered (spec cliff.stale_reading
                                          // driver contract); read on the 10 ms time base (cliff_schedule.h)
  DepthFrame depth;                    // latest depth frame
  // Switches and lines (true = active)
  bool bumper[2] = {};
  bool touch_back = false;
  bool grip[2] = {};
  bool hatch_open = false;
  bool stop_button = false;            // pressed now, or pressed at any moment since the last read
                                       // (the HAL latches the sense contact's edge between reads)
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
  // Identity memory, once, in BOOT: the BODY_PRESENT pin, then (if grounded) the raw bytes from the
  // memory. Returns the number of bytes read, or -1 if nothing answered. The core parses them.
  virtual bool body_present_pin() = 0;
  virtual int read_identity_memory(uint8_t* buf, unsigned max) = 0;
  virtual bool self_test() = 0;                  // once, in BOOT
  virtual void read(Inputs& in) = 0;             // once per tick
  virtual void write(const Outputs& out) = 0;    // once per tick
};

}  // namespace risha
