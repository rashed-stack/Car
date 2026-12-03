# PROGRESS (firmware builder)

## Done
- read protocol package (PROTOCOL.md, messages.json, limits.json, vectors.json)

## In progress
- tools/gen_headers.py (messages.json + limits.json + vectors.json -> generated headers)

## Next
- core codec, controller (link, checks, state machine, reflexes, posture, wheels), hal_sim, host, tests,
  SAFETY_CASE.md, targets/rp2350, measurements, README, VERIFICATION
- [x] gen_headers.py, core codec/controller/safety/motion, hal_sim, host main, CMake; test_vectors passing
