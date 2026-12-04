// UNTESTED ON HARDWARE. Joint calibration (zero offsets, directions) and the servo ids are
// placeholders to be measured at bring-up.
#include "rp2350_hal.h"

#include <math.h>

#include "hardware/adc.h"
#include "hardware/gpio.h"
#include "hardware/i2c.h"
#include "hardware/pio.h"
#include "hardware/uart.h"
#include "pico/time.h"
#include "pin_map.h"
#include "risha_gen/limits.h"
#include "risha_gen/msgs.h"

using namespace risha;

namespace {
// Joint order N1 N2 H1 H2 H3 T1 HL HR. Bus A (Feetech): N1, N2, HL, HR. Bus B (Dynamixel): H1..T1.
constexpr bool kOnBusA[kJoints] = {true, true, false, false, false, false, true, true};
constexpr uint8_t kServoId[kJoints] = {1, 2, 1, 2, 3, 4, 3, 4};
constexpr int16_t kZeroSteps[kJoints] = {0, 0, 0, 0, 0, 0, 0, 0};  // calibration offsets (placeholder)
constexpr int8_t kDir[kJoints] = {1, 1, 1, 1, 1, 1, 1, -1};         // HR mirrors HL
constexpr uint8_t kHubId[2] = {1, 2};
constexpr int8_t kHubDir[2] = {1, -1};  // the right motor is mounted mirrored
const float kWheelRadiusMm = (float)lim::k_wheel_radius_um / 1000.0f;

int32_t cdeg_to_steps(int j, int16_t cdeg) {
  return 2048 + kZeroSteps[j] + kDir[j] * (int32_t)lroundf((float)cdeg * 4096.0f / 36000.0f);
}
int16_t steps_to_cdeg(int j, int32_t steps) {
  return (int16_t)lroundf((float)(kDir[j] * (steps - 2048 - kZeroSteps[j])) * 36000.0f / 4096.0f);
}
// Stop-button sense contact (PROTOCOL.md 17, spec D5e): a press shorter than one 5 ms tick must not
// be lost, so the edge into "pressed" is latched in an interrupt and read once by read(). Which edge
// that is depends on the contact (pin_map.h, P-18 / Q8): falling for normally open, rising for
// normally closed.
constexpr uint32_t kStopPressEdge = pins::STOP_SENSE_NC ? GPIO_IRQ_EDGE_RISE : GPIO_IRQ_EDGE_FALL;
volatile bool g_stop_edge = false;
void stop_edge_irq(uint gpio, uint32_t events) {
  if (gpio == pins::STOP_SENSE && (events & kStopPressEdge)) g_stop_edge = true;
}
void out_pin(uint8_t p) { gpio_init(p); gpio_set_dir(p, GPIO_OUT); gpio_put(p, 0); }
void in_pin(uint8_t p, bool pull_up) { gpio_init(p); gpio_set_dir(p, GPIO_IN); if (pull_up) gpio_pull_up(p); else gpio_pull_down(p); }
}  // namespace

void SpineHal::init() {
  // outputs first, all off (T0: all outputs off)
  out_pin(pins::MOTOR_ENABLE);
  out_pin(pins::NECK_RAIL_EN);
  out_pin(pins::SERVO5V_RAIL_EN);
  in_pin(pins::STOP_SENSE, true);
  in_pin(pins::BRAIN_ALIVE, false);
  in_pin(pins::BODY_PRESENT, true);
  in_pin(pins::DEV_JUMPER, true);
  in_pin(pins::DOCK_POWER, true);  // charger power-good, open drain, low = power present (spec D5f)
  gpio_set_irq_enabled_with_callback(pins::STOP_SENSE, kStopPressEdge, true, &stop_edge_irq);
  adc_init();
  adc_gpio_init(pins::PACK_NTC_ADC);
  adc_gpio_init(pins::VBAT_ADC);
  bus_a_.init(uart0, 1000000, pins::BUS_A_TX, pins::BUS_A_RX, pins::BUS_A_DIR);
  bus_b_.init(uart1, 1000000, pins::BUS_B_TX, pins::BUS_B_RX, pins::BUS_B_DIR);
  hub_.init(pio0, pins::UC_TX, pins::UC_RX, 115200);
  i2c_init(i2c0, 400000);
  i2c_init(i2c1, 400000);
  gpio_set_function(pins::I2C_SPINE_SDA, GPIO_FUNC_I2C);
  gpio_set_function(pins::I2C_SPINE_SCL, GPIO_FUNC_I2C);
  gpio_set_function(pins::I2C_KEEL_SDA, GPIO_FUNC_I2C);
  gpio_set_function(pins::I2C_KEEL_SCL, GPIO_FUNC_I2C);
  ina_ = {i2c0, i2c_addr::INA226};
  touch_ = {i2c0, i2c_addr::MPR121};
  cliffs_ = {i2c1, i2c_addr::TCA9548A, i2c_addr::VL6180X};
  expander_ = {i2c1, i2c_addr::PCA9555};
  imu_ok_init_ = imu_.init(i2c0, i2c_addr::BNO085);
  touch_.init();
  cliffs_.init();
}

uint32_t SpineHal::now_ms() { return to_ms_since_boot(get_absolute_time()); }

bool SpineHal::body_present_pin() { return !gpio_get(pins::BODY_PRESENT); }  // tied to ground in the undercarriage

// The raw identity bytes; the core checks the magic, layout, CRC-32 and type (risha::parse_identity).
int SpineHal::read_identity_memory(uint8_t* buf, unsigned max) {
  return dev::read_identity_memory(i2c1, i2c_addr::EEPROM, buf, max);
}

bool SpineHal::self_test() {
  uint16_t mV;
  int16_t mA;
  return imu_ok_init_ && ina_.read(&mV, &mA);
}

void SpineHal::read(Inputs& in) {
  ++tick_;
  // Servo buses at servo_bus_period_ms (every other 5 ms tick): positions, load, temperature.
  if (tick_ % 2 == 0) {
    for (unsigned j = 0; j < kJoints; ++j) {
      if (kOnBusA[j]) {
        sts::Status s = sts_.read_status(kServoId[j]);
        servo_ok_[j] = s.ok;
        if (s.ok) {
          servo_pos_[j] = steps_to_cdeg((int)j, s.pos_steps);
          servo_temp_[j] = s.temp_C;
          servo_load_[j] = (int8_t)(s.load_permille / 10);
        }
      } else {
        dxl::Status s = dxl_.read_status(kServoId[j]);
        servo_ok_[j] = s.ok;
        if (s.ok) {
          servo_pos_[j] = steps_to_cdeg((int)j, s.pos_steps);
          servo_temp_[j] = s.temp_C;
          int cap = lim::kJoints[j].current_cap_mA ? lim::kJoints[j].current_cap_mA : 1;
          int pct = s.current_mA * 100 / cap;
          servo_load_[j] = (int8_t)(pct > 127 ? 127 : pct < -127 ? -127 : pct);
        }
      }
    }
  }
  for (unsigned j = 0; j < kJoints; ++j) {
    in.servo_ok[j] = servo_ok_[j];
    in.servo_pos_cdeg[j] = servo_pos_[j];
    in.servo_temp_C[j] = servo_temp_[j];
    in.servo_load_pct[j] = servo_load_[j];
  }
  // Hub motors answer in write() (one motor per tick); report the latest.
  for (int i = 0; i < 2; ++i) {
    in.wheel_ok[i] = wheel_ok_[i];
    in.wheel_mm_s[i] = wheel_mm_s_[i];
  }
  // Inertial sensor
  bool got = imu_.poll();
  in.imu_ok = got || (time_us_32() - imu_.last_ok_us) < 20000;
  in.pitch_cdeg = imu_.pitch_cdeg;
  in.roll_cdeg = imu_.roll_cdeg;
  in.accel_mg = imu_.accel_mg;
  // Cliff sensors: one reading of each every cliff_sample_period_ms (10 ms, every other tick), numbered
  // so that the core can apply the two-reading rule to readings, not ticks.
  if (tick_ % 2 == 0) {
    cliffs_.read(cliff_mm_, cliff_ok_);
    // P-14: a reading is numbered only if it was read. A failed read keeps the old number, so the
    // core's staleness rule (Q4) and R23 see it. Still open: the driver should number a reading only
    // when the sensor flags a new sample, so that a sensor repeating a latched value is caught too.
    for (int i = 0; i < 4; ++i)
      if (cliff_ok_[i]) ++cliff_seq_[i];
  }
  for (int i = 0; i < 4; ++i) {
    in.cliff_mm[i] = cliff_mm_[i];
    in.cliff_ok[i] = cliff_ok_[i];
    in.cliff_seq[i] = cliff_seq_[i];
  }
  // Depth sensor: no driver yet. seq 0 means no frame, so the floor is never confirmed and forward
  // speed stays at wheel_speed_fwd_mm_s; KNOCK is refused (no surface).
  in.depth = DepthFrame{};
  // Touch and the undercarriage expander every other tick, battery every 20 ticks
  if (tick_ % 2 == 1) {
    touch_ok_ = touch_.read(&touch_bits_);
    expander_ok_ = expander_.read(&expander_bits_);
  }
  in.touch_back = touch_ok_ && (touch_bits_ & 1);
  in.grip[0] = touch_ok_ && (touch_bits_ & 2);
  in.grip[1] = touch_ok_ && (touch_bits_ & 4);
  in.bumper[0] = expander_ok_ && (expander_bits_ & 1);
  in.bumper[1] = expander_ok_ && (expander_bits_ & 2);
  in.hatch_open = expander_ok_ && (expander_bits_ & 4);
  in.wheel_load_gone = expander_ok_ && (expander_bits_ & 8);
  if (tick_ % 20 == 0) ina_.read(&batt_mV_, &batt_mA_);
  in.battery_mV = batt_mV_;
  in.battery_mA = batt_mA_;
  // rough charge estimate from voltage (3S Li-ion, 9.0 V empty, 12.6 V full); a gauge would be better
  int pct = ((int)batt_mV_ - 9000) * 100 / 3600;
  in.battery_pct = (uint8_t)(pct < 0 ? 0 : pct > 100 ? 100 : pct);
  adc_select_input(0);
  (void)adc_read();  // pack NTC: conversion to C not written yet
  in.pack_temp_C = -128;
  // Lines
  // pressed now, or pressed at any moment since the last read (the edge latch)
  const bool edge = g_stop_edge;
  g_stop_edge = false;
  in.stop_button = gpio_get(pins::STOP_SENSE) == pins::STOP_SENSE_PRESSED_LEVEL || edge;
  in.brain_alive = gpio_get(pins::BRAIN_ALIVE);
  in.body_present = !gpio_get(pins::BODY_PRESENT);
  in.dev_jumper = !gpio_get(pins::DEV_JUMPER);
  in.dock_power = !gpio_get(pins::DOCK_POWER);
  in.charging = false;  // charge-current sensing not written yet (the INA226 current sign could serve)
}

void SpineHal::write(const Outputs& out) {
  gpio_put(pins::NECK_RAIL_EN, out.neck_rail);
  gpio_put(pins::SERVO5V_RAIL_EN, out.small_servo_rail);
  gpio_put(pins::MOTOR_ENABLE, out.motor_enable);
  // torque enable and caps: only when they change
  for (unsigned j = 0; j < kJoints; ++j) {
    bool changed = !have_last_ || last_.torque_on[j] != out.torque_on[j] ||
                   last_.torque_cap_permille[j] != out.torque_cap_permille[j] ||
                   last_.current_cap_mA[j] != out.current_cap_mA[j];
    if (!changed) continue;
    if (kOnBusA[j]) {
      sts_.write_u16(kServoId[j], sts::REG_TORQUE_LIMIT, out.torque_cap_permille[j]);
      sts_.write_u8(kServoId[j], sts::REG_TORQUE_ENABLE, out.torque_on[j] ? 1 : 0);
    } else {
      dxl_.write_u16(kServoId[j], dxl::REG_GOAL_CURRENT, out.current_cap_mA[j]);
      dxl_.write_u8(kServoId[j], dxl::REG_TORQUE_ENABLE, out.torque_on[j] ? 1 : 0);
    }
  }
  // goal positions at the servo bus rate (the odd ticks; reads are on the even ticks)
  if (tick_ % 2 == 1) {
    uint8_t ida[4], idb[4];
    uint16_t pa[4];
    int32_t pb[4];
    int na = 0, nb = 0;
    for (unsigned j = 0; j < kJoints; ++j) {
      if (!out.torque_on[j]) continue;
      int32_t st = cdeg_to_steps((int)j, out.target_cdeg[j]);
      if (kOnBusA[j]) { ida[na] = kServoId[j]; pa[na++] = (uint16_t)st; }
      else { idb[nb] = kServoId[j]; pb[nb++] = st; }
    }
    if (na) sts_.sync_goal(ida, pa, na);
    if (nb) dxl_.sync_goal(idb, pb, nb);
  }
  // hub motors: one per tick, so each is commanded every 10 ms
  int w = (int)(tick_ % 2);
  if (out.motor_enable) {
    int16_t rpm = ddsm::Hub::mm_s_to_rpm_x10(kHubDir[w] * (float)out.wheel_mm_s[w], kWheelRadiusMm);
    ddsm::Status s = hub_.drive(kHubId[w], out.wheel_torque_on ? rpm : 0, 0, false);
    wheel_ok_[w] = s.ok;
    if (s.ok) wheel_mm_s_[w] = (int16_t)lroundf(kHubDir[w] * ddsm::Hub::rpm_x10_to_mm_s(s.rpm_x10, kWheelRadiusMm));
  } else {
    wheel_ok_[w] = false;
    wheel_mm_s_[w] = 0;
  }
  last_ = out;
  have_last_ = true;
}
