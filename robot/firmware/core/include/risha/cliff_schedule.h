// Cliff read schedule on a fixed time base (revision C, spec realtime_controller.loop_timing.cliff_sampling_rule,
// final audit F1, re-check G4). Marks fall every rules.cliff_read_period_ms (10 ms) from the first read; each
// read happens on the first loop tick at or after its mark. A tick that finds more than one mark passed since
// the last read has skipped a mark: that can only happen after a gap above the period, which the loop rule
// (max_single_gap_ms, 10 ms) turns into fault INTERNAL. Used by the RP2350 HAL and by SimHal, so the host tests
// drive the same code the chip runs. Portable C++17, no heap.
#pragma once
#include <stdint.h>

#include "risha_gen/limits.h"

namespace risha {

constexpr uint32_t kCliffReadPeriodMs = (uint32_t)lim::rules::cliff_read_period_ms;
static_assert(kCliffReadPeriodMs > 0, "cliff read period");
// With no loop gap above the period, no mark is ever skipped (the single-gap limit is not above it).
static_assert((uint32_t)lim::rules::max_single_gap_ms <= kCliffReadPeriodMs,
              "a loop gap allowed by the loop rule could skip a cliff read mark");

class CliffSchedule {
 public:
  // Call once per tick with the tick's time. Returns true when the cliff sensors are to be read in this tick.
  bool due(uint32_t now_ms) {
    if (!started_) {
      started_ = true;
      next_mark_ = now_ms + kCliffReadPeriodMs;
      ++reads_;
      return true;
    }
    if ((int32_t)(now_ms - next_mark_) < 0) return false;
    // marks passed since the last read: one is read now; any more were skipped
    const uint32_t passed = (now_ms - next_mark_) / kCliffReadPeriodMs + 1;
    if (passed > 1) skipped_ += passed - 1;
    next_mark_ += passed * kCliffReadPeriodMs;
    ++reads_;
    return true;
  }
  uint32_t skipped() const { return skipped_; }
  uint32_t reads() const { return reads_; }
  uint32_t next_mark() const { return next_mark_; }

 private:
  bool started_ = false;
  uint32_t next_mark_ = 0;
  uint32_t skipped_ = 0;
  uint32_t reads_ = 0;
};

}  // namespace risha
