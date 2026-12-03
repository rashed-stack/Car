# Firmware revision B progress (APPLY.md step 5)

Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/apply-work

## Done
- 0. Read APPLY, CHANGES, AUDIT, PROTOCOL_ISSUES, protocol CHANGES_REVB and PROTOCOL.md 2.0.
  First build fails: gen_headers.py reads removed key poses.knock_lift_cdeg.

## Next
- 1. gen_headers.py: emit safety block, identity block, SAFETY_LIMITS, CRC over 308 bytes.
- 1. gen_headers.py updated (DONE): safety block, identity layout, poses incl. preen, CRC over 308 bytes
  (matches 0xCC2DDD83 / 0x44414F60), kSpec_* cross-checks against design/spec.json (build stops on
  mismatch), envelope + identity vectors into vectors.inc.
## Design decisions taken (to carry into SPEC_ISSUES "Revision B")
- Hal: identity raw bytes read by HAL, parsed by core (CRC-32). Depth frames with zones; core does
  the floor rule. Cliff readings carry a sequence number (two-reading rule).
- Wheel MOTION_END for planned stops (HALT/intent/lease) sent at rest (scn_b_planned_stop_ramp).
- 2. Core rework (DONE, compiles): controller.cpp (C12 depth, C13, C14, GET_SAFETY_LIMITS, pose 4/5
  refusal, PREEN, staged events with I-1 reasons, I-6 posture fix-up), safety.cpp (two-reading cliffs,
  R24 slope, floor confirmation, I-7 joint rule, steps at end of tick, u32 inhibit), motion.cpp (three
  wheel stop kinds, planned stop MOTION_END at rest, I-4 travel cap at rest, 65 deg/s yaw, knock
  profile, spine-owned TUCK/PREEN paths, envelope guard, seg rate as the per-tick limit, I-3 odometry).
- 3. SimHal (identity image with CRC-32, cliff readings + depth frames every 10 ms, stop latch),
  host boot 300 ms, harness (45 deg/s reflex sit at any thermal step, HELLO 2.0, 0x85), old tests moved
  to lim:: constants (DONE). tools/run_scenarios.py written: 21/21 scenarios pass on the host build
  (after removing the rev A 500 ms servo power-up grace, SPEC_ISSUES B-11).
- Next: tests/test_revb.cpp (one test per new behaviour), then verification runs.
- 4. tests/test_revb.cpp (DONE): 26 tests, all pass. Mutation check (scratch copy, apply-work/mutate.py,
  results apply-work/mutation.txt): 14 rule-breaking edits, each makes its test fail. Sim gained
  depth_bow_bias_mm (camera/cliff disagreement).
- Next: host_smoke.py to 2.0, then sanitized full ctest, fuzz x2, soak, RP2350, brain-lost x20, docs.
- 5. host_smoke.py to 2.0 (HELLO retry over the 300 ms boot, GET_SAFETY_LIMITS) passes. Sanitized ctest
  106/106 (before the soak additions). Soak gained slope/floor/frames hazards and poses 0..7.
  Brain lost x20: Rig 1395 ms all runs; TCP host 1400.4/1400.8/1404.8 ms (apply-work/brain_lost_tcp.txt).
  RP2350 target moved to the new HAL (identity bytes, stop-edge IRQ, cliff seq, depth stub, DOCK_POWER
  GPIO 7); cross-compile exit 0, 0 warnings, bin 107,316 B.
- Next: Release soak timing, final sanitized ctest, scenarios x3, then docs (SPEC_ISSUES, README,
  VERIFICATION, SAFETY_CASE).
- 6. (DONE, found on resume) Release soak x2 (rel/soak1,2: 0 violations, tick worst 2.8 ms / 0.65 ms
  host wall), sanitized ctest 106/106 (asan/ctest2.log), fuzz x2 (asan/fuzz*.txt), sanitized soak2,
  test_revb under ASan (asan/revb.txt). SPEC_ISSUES: old entries marked, Revision B B-1..B-15 written.
- Next: stop-latch mutation check (was BAD in mutation.txt), scenarios x3, README, VERIFICATION,
  SAFETY_CASE.
- 7. (DONE) Mutation re-run on a fresh copy: 16 edits, all 16 caught (apply-work/mutation_final.txt).
  Added test revb_yaw_rate_cap_applied_by_controller_at_slow_step (the wire range hid the inner cap).
- 8. (DONE) Final runs at 20:3x: Release and sanitized ctest 108/108; scenarios x3 63/63
  (apply-work/scenarios_final.txt); fuzz x2 and soaks (apply-work/fuzz_final_*.txt, soak_final_*.txt);
  brain lost Rig 1395/1395/1395 ms, TCP 1400.0/1400.7/1404.5 ms (brain_lost_tcp_final.txt);
  RP2350 relink 0 warnings, text 107,316 B, bss 13,100 B.
- Next: README, VERIFICATION, SAFETY_CASE.
- 9. (DONE) Found two stale revision A numbers in tests: fuzz HELLO major 1 (fuzz then never reached
  MOVING/DOCKED, mask 0xd6) -> kProtoMajor (mask 0xfe); soak speeds 350/-100 -> lim constants, heat
  3.0 -> 4.0 C/s so the soak still reaches thermal CUT, plus coverage CHECKs (CUT, SLOPE reflex).
  VERIFICATION.md rewritten (needs soak/fuzz figures refreshed - done in step 10).
- Next: refresh VERIFICATION figures, final ctest x2, README, SAFETY_CASE.
- 10. (DONE) VERIFICATION figures refreshed; final ctest asan 108/108 (22.23 s), rel 108/108 (3.80 s). Next: README, SAFETY_CASE.
- 11. (DONE) README and SAFETY_CASE rewritten for revision B (known risks: bus timing, drivers without datasheets, brain-lost margin; bench assumptions). All referenced test names checked against ctest -N. Task complete; only the final report remains.
