// Stop-button sense contact polarity (proposal Q8, founder decision 25, spec safety_limits.stop_button).
// The spec's sense contact is normally closed: the GPIO has a pull-up, the closed contact holds it low while
// the button is released, and it reads high while pressed or when the sense wire is broken. The founder's safe
// default (decision 25: normally closed) is the build default; RISHA_STOP_SENSE_NC=0 builds the revision B
// normally-open wiring (low while pressed; a broken wire then reads "released"). Portable, so the host tests
// check the same decision the chip makes.
#pragma once

#ifndef RISHA_STOP_SENSE_NC
#define RISHA_STOP_SENSE_NC 1  // founder decision 25, safe default: normally closed
#endif

namespace risha {

constexpr bool kStopSenseNormallyClosed = RISHA_STOP_SENSE_NC != 0;

// The line level that means "pressed" (with the normally-closed contact also "wire broken").
constexpr bool stop_pressed_level(bool normally_closed) { return normally_closed; }

// line_high: the GPIO reads high now. edge: the press edge was latched since the last read (interrupt).
constexpr bool stop_pressed(bool line_high, bool edge, bool normally_closed = kStopSenseNormallyClosed) {
  return line_high == stop_pressed_level(normally_closed) || edge;
}

}  // namespace risha
