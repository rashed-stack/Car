# Firmware findings (revision B, from the brain builder)

For the integration builder. Each entry is a place where the C++ controller in
`robot/firmware/core` does not do what `robot/protocol/PROTOCOL.md` says. The brain's virtual
controller (`risha_brain/virtual_mcu`) follows PROTOCOL.md at these points, never the looser
behaviour. Nothing here was run on hardware; these come from reading the C++ source and from
running the same commands in the virtual controller.

## F-1. A turn that replaces a turn the other way flips the wheel speed in one tick

- Rule: PROTOCOL.md section 8.1, "No wheel deceleration the spine commands is ever above
  `wheel_brake_mm_s2` = 2000 mm/s2, on any path."
- Code: `firmware/core/src/motion.cpp`, `case MotionType::WheelMove`, phase 0 (turn in place):
  `cur = fabsf_(w_c_)` and then `w_c_ = (float)m.turn_sign * nx`. If the robot is still turning one
  way when a WHEEL_MOVE turning the other way supersedes it, the rim speed changes sign in one
  5 ms tick. Found by the brain's fuzz test: -9 mm/s to +12 mm/s in one tick, which is
  4200 mm/s2, more than twice the limit. At the top turn rate (65 deg/s) the jump would be larger.
- The same phase also sets `v_c_ = 0` at once. If a WHEEL_MOVE that starts with a turn supersedes
  one that is still driving straight, the forward speed drops to zero in one tick (up to 250 mm/s
  in 5 ms). The virtual controller brakes first at 2000 mm/s2 in both cases.
- Fix suggested: in phase 0, while `v_c_ != 0` or `w_c_ * turn_sign < 0`, call
  `ramp_wheels(0, 0, brake)` and return, as the straight phase already does for a reversal.
- Test in the brain: `tests/test_virtual_mcu.py::test_opposite_turn_never_brakes_harder_than_the_rule`
  and the fuzz test `test_fuzz_limits_hold_whatever_the_brain_sends`.

## Not a deviation: WHEEL_MOVE passes its target by under 1 mm

The C++ trapezoid (`trap_next`) never clips the last step to the distance left, so a move ends up
to about 0.5 mm (and a turn about 0.2 deg) past the asked value. PROTOCOL.md gives no tighter
tolerance, the scenario `scn_i3_posture_change_leaves_odometry` accepts 399 to 401 mm for 400 mm,
and the firmware tests accept 2 mm and 0.5 deg. The virtual controller does the same as the C++
here, so the brain tests use those tolerances.

## Not a deviation, but worth knowing: WHEEL_MOVE counts commanded distance

`firmware/core/src/motion.cpp` advances a WHEEL_MOVE's progress (`s_done`) by the distance it commanded,
not the distance the wheels measured. PROTOCOL.md allows this. So a move whose wheels slip ends with
MOTION_END DONE while the measured distance `a` is near 0. The virtual controller does the same. The
brain's `Body.go` therefore checks the measured distance itself and reports STUCK when a move ends more
than max(50 mm, 20 %) or 10 deg short (SPEC_ISSUES.md R-B3; test `test_wheel_slip_is_reported_as_stuck`).

### F-1 status (2026-12-03, integration revision B run)

Fixed in `firmware/core/src/motion.cpp` by the integration work (`integration/REPORT.md`, cpp-4).
WHEEL_MOVE phase 0 now brakes a straight speed, or a turn the other way, at the brake rate first and
counts none of it as turn; phase 1 does the same for a reverse run and a turn still running. Then the
new motion speeds up at 600 mm/s2. Regression tests: `firmware/tests/test_integration.cpp`
(`integ_opposite_turn_brakes_first_then_turns`, `integ_straight_superseded_by_turn_or_reversal`);
all fail on the old code. The differential scenario `b_opposite_turn_supersedes` agrees on both
controllers. The virtual controller had the mirror fault for a turn replaced by a straight move
(py-5), fixed in `risha_brain/virtual_mcu/core.py` with
`tests/test_virtual_mcu.py::test_turn_replaced_by_straight_move_keeps_both_wheel_rules`.
