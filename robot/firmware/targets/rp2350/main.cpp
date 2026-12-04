// UNTESTED ON HARDWARE. RP2350 main loop for the Risha spine: the same core as the host build,
// ticked every loop_period_ms (5 ms = spec realtime_controller.loop_hz 200) against SpineHal, with
// the protocol on USB CDC and a 50 ms hardware watchdog.
#include <stdio.h>

#include "hardware/structs/powman.h"
#include "hardware/watchdog.h"
#include "pico/stdio_usb.h"
#include "pico/stdlib.h"
#include "risha/controller.h"
#include "risha/tx_pump.h"
#include "rp2350_hal.h"
#include "tusb.h"

// S2: the USB serial port must not be a way into the bootloader. CMakeLists.txt builds with both
// pico-sdk reset paths off, and a post-build check stops the build if their code is in the image.
#if PICO_STDIO_USB_ENABLE_RESET_VIA_BAUD_RATE || PICO_STDIO_USB_ENABLE_RESET_VIA_VENDOR_INTERFACE
#error "USB reset-to-BOOTSEL must be disabled in the spine image (review S2)"
#endif
// P-05: stdio_usb's write must never wait (frames are written only when they fit; see TxPump).
#if PICO_STDIO_USB_STDOUT_TIMEOUT_US != 0
#error "PICO_STDIO_USB_STDOUT_TIMEOUT_US must be 0 in the spine image (review P-05)"
#endif

#ifndef RISHA_DEV_BUILD
#define RISHA_DEV_BUILD 0
#endif

static SpineHal g_hal;
static risha::Controller g_ctrl;  // static: the core allocates nothing at run time
static risha::TxPump g_pump;

int main() {
  stdio_usb_init();
  stdio_set_translate_crlf(&stdio_usb, false);  // the link is binary
  risha::BuildConfig cfg;
  cfg.dev_build = RISHA_DEV_BUILD;
  cfg.host_build = false;
  // P-14: the RP2350 records why the chip last reset (POWMAN CHIP_RESET). A brown-out is reported as
  // BROWN_OUT, not POWER_ON, so the brain can tell a sagging supply from a cold start.
  const uint32_t why = powman_hw->chip_reset;
  if (watchdog_caused_reboot()) cfg.reset_reason = risha::msg::reset_reason::WATCHDOG;
  else if (why & POWMAN_CHIP_RESET_HAD_BOR_BITS) cfg.reset_reason = risha::msg::reset_reason::BROWN_OUT;
  else cfg.reset_reason = risha::msg::reset_reason::POWER_ON;
  g_hal.init();
  g_ctrl.begin(&g_hal, cfg);
  watchdog_enable(50, true);
  absolute_time_t next = get_absolute_time();
  for (;;) {
    uint8_t buf[256];
    size_t n = 0;
    int c;
    while (n < sizeof buf && (c = getchar_timeout_us(0)) != PICO_ERROR_TIMEOUT) buf[n++] = (uint8_t)c;
    if (n) g_ctrl.rx(buf, n);
    g_ctrl.tick();
    // P-05: whole frames only, and only while the USB buffer has room; never wait. A brain that keeps
    // the port open but stops reading becomes link loss after kTxBlockedLinkLossMs (R17).
    const bool lost = g_pump.step(
        g_ctrl, to_ms_since_boot(get_absolute_time()),
        [] { return stdio_usb_connected() ? (size_t)tud_cdc_write_available() : (size_t)0; },
        [](const uint8_t* p, size_t len) { stdio_put_string((const char*)p, (int)len, false, false); });
    if (lost) g_ctrl.transport_closed();
    watchdog_update();
    next = delayed_by_ms(next, risha::kTickMs);
    sleep_until(next);
  }
}
