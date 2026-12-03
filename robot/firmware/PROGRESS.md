# PROGRESS (firmware builder)

## Done
- read protocol package; tools/gen_headers.py; core codec/controller/safety/motion; hal_sim; host main; CMake
- tests: test_vectors, test_link passing (run 2 fixed a stack overflow in test_link s3 buffer)

## In progress (run 2)
- tests: test_safety (one per safety_limits rule), test_state_machine (coverage), test_fuzz, test_soak

## Next
- SAFETY_CASE.md, targets/rp2350 (+ cross-compile try), measurements (WCET, footprint), README, VERIFICATION, SPEC_ISSUES
