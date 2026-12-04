// Transmit pump for a byte transport with a bounded buffer (the RP2350's USB CDC endpoint), P-05.
// It never waits: it moves whole frames from the controller's transmit queue into the transport only
// while the transport has room for the whole next frame, and otherwise leaves them queued (the queue
// drops telemetry first when full). When frames have been waiting with no room for
// kTxBlockedLinkLossMs, the brain is not reading: step() returns true and the caller reports transport
// loss, which the controller treats as link loss (R17: stop, neck to rest, sit). The chip loop
// therefore never blocks on a host that is connected but not reading (pico-sdk's stdio_usb write
// waits up to 500 ms, ten times the 50 ms watchdog). Portable, header only, tested on the host.
#pragma once
#include <stddef.h>
#include <stdint.h>

#include "risha/controller.h"

namespace risha {

class TxPump {
 public:
  // room(): bytes the transport can take now without waiting. write(p, n): hands over n bytes (n is
  // never more than room() said). Returns true when the link must be treated as lost.
  template <class Room, class Write>
  bool step(Controller& c, uint32_t now_ms, Room room, Write write) {
    uint8_t f[msg::kMaxWireFrame];
    for (;;) {
      size_t need = c.tx_peek();
      if (need == 0) { blocked_ = false; return false; }
      if ((size_t)room() < need) break;
      size_t n = c.tx_pop(f, sizeof f);
      if (n) { write(f, n); ++frames_; }
      blocked_ = false;
    }
    if (!blocked_) { blocked_ = true; blocked_since_ = now_ms; }
    return now_ms - blocked_since_ >= kTxBlockedLinkLossMs;
  }
  bool blocked() const { return blocked_; }
  uint32_t frames() const { return frames_; }

 private:
  bool blocked_ = false;
  uint32_t blocked_since_ = 0;
  uint32_t frames_ = 0;
};

}  // namespace risha
