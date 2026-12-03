# PROGRESS (firmware builder)

## Done
- Priorities 1-6 complete: core, hal_sim + risha_mcu_host, tests (77, ASan+UBSan), SAFETY_CASE.md,
  targets/rp2350 (cross-compiles for pico2), measurements; README, VERIFICATION, SPEC_ISSUES written.

## Next (for a later run or the lead)
- Integration test against robot/brain/ over tcp://127.0.0.1:27182.
- Target: move bus I/O to DMA/core 1 (estimated over the 5 ms budget), light and depth drivers,
  DOCK_POWER pin, bench bring-up.
