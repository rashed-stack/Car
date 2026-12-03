// UNTESTED ON HARDWARE. RP2350 main loop for the Risha spine: the same core as the host build,
// ticked every loop_period_ms (5 ms = spec realtime_controller.loop_hz 200) against SpineHal, with
// the protocol on USB CDC and a 50 ms hardware watchdog.
#include <stdio.h>

#include "hardware/watchdog.h"
#include "pico/stdio_usb.h"
#include "pico/stdlib.h"
#include "risha/controller.h"
#include "rp2350_hal.h"

#ifndef RISHA_DEV_BUILD
#define RISHA_DEV_BUILD 0
#endif

static SpineHal g_hal;
static risha::Controller g_ctrl;  // static: the core allocates nothing at run time

int main() {
  stdio_usb_init();
  stdio_set_translate_crlf(&stdio_usb, false);  // the link is binary
  risha::BuildConfig cfg;
  cfg.dev_build = RISHA_DEV_BUILD;
  cfg.host_build = false;
  cfg.reset_reason = watchdog_caused_reboot() ? risha::msg::reset_reason::WATCHDOG : risha::msg::reset_reason::POWER_ON;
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
    uint8_t f[risha::msg::kMaxWireFrame];
    size_t len;
    while ((len = g_ctrl.tx_pop(f, sizeof f)) > 0) {
      for (size_t i = 0; i < len; ++i) putchar_raw(f[i]);
    }
    stdio_flush();
    watchdog_update();
    next = delayed_by_ms(next, risha::kTickMs);
    sleep_until(next);
  }
}
