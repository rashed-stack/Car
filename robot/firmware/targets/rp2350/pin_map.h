// UNTESTED ON HARDWARE. Proposed RP2350 (Pico 2) pin map for the Risha spine.
// spec.json names the buses and signals (electronics.buses, keel_interface.pins) but gives no GPIO
// numbers, so these are a proposal, recorded in firmware/SPEC_ISSUES.md. Pico 2 GPIO 23-25 and 29 are
// used on the board itself and are avoided.
#pragma once
#include <stdint.h>

#include "risha/stop_sense.h"

namespace pins {
// Servo bus A: Feetech, half duplex, 1 Mbps (N1, N2; HL, HR through keel pin 6). UART0 through a
// 74LVC2G241-class buffer; DIR high = transmit.
constexpr uint8_t BUS_A_TX = 0, BUS_A_RX = 1, BUS_A_DIR = 2;
// Speculum light strips (WS2812-class, PIO). Not driven by this skeleton yet.
constexpr uint8_t LIGHTS_DATA = 3;
// Servo bus B: Dynamixel 2.0, 5 V, half duplex, 1 Mbps (H1, H2, H3, T1). UART1 plus buffer.
constexpr uint8_t BUS_B_TX = 4, BUS_B_RX = 5, BUS_B_DIR = 6;
// Undercarriage serial (keel pins 7 UC_TX and 8 UC_RX), 115200 baud: hub motors on Glide. Both hardware
// UARTs carry the servo buses, so this one is a PIO UART (drivers/uart_pio.pio).
constexpr uint8_t UC_TX = 8, UC_RX = 9;
// Spine I2C (I2C0, 400 kHz): inertial sensor, depth sensor, battery monitor, touch controller.
constexpr uint8_t I2C_SPINE_SDA = 12, I2C_SPINE_SCL = 13;
// Keel I2C (I2C1, 400 kHz, keel pins 10 SCL and 11 SDA): identity memory, cliff mux, GPIO expander.
constexpr uint8_t I2C_KEEL_SDA = 14, I2C_KEEL_SCL = 15;
// Power switching. MOTOR_ENABLE goes to keel pin 9 (pulled low in the undercarriage); both rail gates
// are in series with the stop button, which opens them without firmware (spec safety_limits.stop_button).
constexpr uint8_t MOTOR_ENABLE = 16;
constexpr uint8_t NECK_RAIL_EN = 17;    // pack-voltage rail to N1, N2
constexpr uint8_t SERVO5V_RAIL_EN = 18; // 5 V small-servo rail to H1, H2, H3, T1
// Inputs
constexpr uint8_t STOP_SENSE = 19;      // stop-button sense contact (PROTOCOL.md 17), polarity below
// P-18 (proposal Q8): with the normally-open contact of revision B (RISHA_STOP_SENSE_NC 0, the default)
// the line has a pull-up and reads low while the button is pressed, so a broken sense wire reads as
// "released" and STOP_BUTTON never latches. With RISHA_STOP_SENSE_NC 1 the contact is normally closed
// to ground: the line reads low while released and high (pull-up) while pressed or when the wire is
// broken, so a broken wire latches STOP_BUTTON. Choosing 1 needs the hardware contact changed (Q8).
// Revision C: founder decision 25 takes the normally-closed contact (safe default); the polarity lives in
// core/include/risha/stop_sense.h (RISHA_STOP_SENSE_NC, default 1) so the host tests check the same rule.
constexpr bool STOP_SENSE_NC = risha::kStopSenseNormallyClosed;
// The line level that means "pressed" (or, with the normally-closed contact, "wire broken").
constexpr bool STOP_SENSE_PRESSED_LEVEL = risha::stop_pressed_level(STOP_SENSE_NC);
constexpr uint8_t BRAIN_ALIVE = 20;     // from a Pi GPIO; high = alive
constexpr uint8_t BODY_PRESENT = 21;    // keel pin 12, tied to ground in the undercarriage; pull-up here
constexpr uint8_t DEV_JUMPER = 22;      // fitted = low
constexpr uint8_t DOCK_POWER = 7;       // charger power-good (spec D5f: GPIO 7); low = pad power present
                                        // (assumed open drain, active low: to confirm with the charger part)
constexpr uint8_t IMU_INT = 28;
// ADC
constexpr uint8_t PACK_NTC_ADC = 26;    // keel pin 14 through a divider
constexpr uint8_t VBAT_ADC = 27;        // backup pack voltage divider (INA226 is the primary)
}  // namespace pins

// I2C addresses (datasheet defaults; unverified against the real boards)
namespace i2c_addr {
constexpr uint8_t BNO085 = 0x4A;
constexpr uint8_t INA226 = 0x40;
constexpr uint8_t MPR121 = 0x5A;     // touch controller: back zone and both grips
constexpr uint8_t VL53L8CX = 0x29;   // depth sensor (driver not included; see drivers/i2c_devices.h)
constexpr uint8_t EEPROM = 0x50;     // keel identity memory (24C02 class)
constexpr uint8_t TCA9548A = 0x70;   // cliff sensor multiplexer
constexpr uint8_t VL6180X = 0x29;    // each cliff sensor, behind the multiplexer (part is a proposal)
constexpr uint8_t PCA9555 = 0x20;    // undercarriage GPIO expander: bumpers, hatch, wheel load
}  // namespace i2c_addr
