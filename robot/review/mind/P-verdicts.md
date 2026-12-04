# Verdicts on review P (protocol and firmware)

Checker's private copy: `/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/review-mind/v-pf/robot` (fresh tar copy of all of robot, made 2026-12-04 02:29Z).
Own probes: `/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/review-mind/v-pf/robot/firmware/tests/test_verify.cpp`, with three review-only switches added to the
simulator in that copy (`v_hip_rate_cdps` slow hip servo, `v_wheel_meas_zero` stuck encoders,
`v_reach_err`) and a tick-period switch in the test rig (`g_v_tick_ms`). Own mutation runner:
`/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/review-mind/v-pf/tools/vmut.py` (one exact edit, Release build, the builders' full ctest of 111). The reviewer's
copy and scripts were not used. Nothing was run on hardware. No real-model runs: spend USD 0.00.
Load during the work: uptime load average 4.2 to 7.5 on 4 cores. All timings below are simulated
time, so load does not change them; the timing results were repeated 3 times each and were identical.

## For the founder, in short

Almost everything the reviewer found is real. I rebuilt the safety controller from scratch and wrote
my own tests and got the same numbers:

- The worst finding holds. If each control step takes 6, 7 or 10 ms instead of 5 ms, a robot whose
  brain has crashed never finishes sitting down. 30 seconds later its motors are still on. A head
  turn asked for 90 degrees stops at 45 degrees. No fault is raised until a step takes 16 ms or
  more. The builder's own estimate for the real chip is 6.5 ms.
- A slow hip motor gets switched off with the body still raised (31.8 degrees instead of -10.1),
  and the robot reports "seated".
- Brain loss while turning takes 1,440 ms. That leaves 60 ms to the 1.5 s limit, not 105 ms.
- 20 of 20 rule-breaking edits I tried went unnoticed by the 111 tests, including removing the rule
  that stops driving forward after a desk edge and removing the whole back-off from an edge.
  Two edits I expected to be caught were caught, so the method works.

Where the reviewer overstated:
- Stuck wheel sensor (P-04). It is real, but the 1 m cap never limited a brain that keeps
  driving. It ends one run, and the next drive command starts another. With working sensors the
  robot went 1,890 mm in the same 10 s, against 1,975 mm with stuck sensors. The sensor fault
  removes a short stop every metre. It does not remove a 1 m limit. I lowered this to minor.
- In the report-figures finding (P-12), the "no grace" text is about the neck and head servos, and
  those really have no grace. The 500 ms grace applies to the hips and hub motors, which that text
  does not cover.

## Verdict table

| ID | Verdict | Severity | One line |
|---|---|---|---|
| P-01 | confirmed | blocker | Sit never finishes at 6/7/10 ms ticks; INTERNAL only from 16 ms |
| P-02 | confirmed | major | Power cut with measured hips at 31.8 deg, posture SIT, no fault |
| P-03 | confirmed | major | 1,440 ms turning (outer wheel 331 mm/s) vs 1,395 ms straight |
| P-04 | partly | minor | Stuck encoders defeat the per-run cap, but the cap never limited a renewing brain |
| P-05 | confirmed (static) | major | SDK write loop blocks up to 500 ms; 50 ms watchdog |
| P-06 | confirmed | major | All four edge or bumper blocks removable with 111/111 passing |
| P-07 | confirmed | major | Back-off removal, x3, both early stops: all survive |
| P-08 | confirmed (8 of about 25 rows re-run) | major | Every row I re-ran survived |
| P-09 | confirmed | major | CRC covers 0 of 12 reflex, 0 of 16 link, 0 of 37 pose, 0 of 9 body figures |
| P-10 | confirmed | major | Preen H2 -28, knock H2 +32, tuck -20, envelope -28..+33 deg |
| P-11 | confirmed | major | Sim reach error is always 0; removing the reach check survives |
| P-12 | partly | major | Figures stale as stated; the "no grace" item is a misreading |
| P-13 | confirmed | minor | Hips move 5 ms after TALL at 244 mm/s; wheels at rest 685 ms |
| P-14 | partly | minor | Stuck-at-floor and brown-out are real; the seq-on-failed-read point is harmless |
| P-15 | confirmed | minor | start_dev_hip, SimInput unpack and kF_SIM_INPUT are in the chip ELF |
| P-16 | confirmed | minor | Chip DEPENDS omits design/spec.json |
| P-17 | confirmed | minor | output_guard clamps to 250/-50 mm/s regardless of cap in force |
| P-18 | confirmed (static) | minor | STOP_SENSE pull-up, low = pressed |
| P-19 | confirmed | minor | unknown 0, direction 0, length 0 in 1,000,000 frames |

## Evidence per finding

Build: `cmake -S robot/firmware -B build/rel -DRISHA_SANITIZE=OFF -DCMAKE_BUILD_TYPE=Release; make; ctest`:
100% of 111 passed (the documents say 108). Probes are in `build/rel/tests/test_verify`.

**P-01. Confirmed, blocker.** `V_TICK=n test_verify v_brain_lost_sweep` (brain lost from tall at 250 mm/s):
- tick 5 ms: seated in 1,390 ms;
- tick 6 ms: after 30 s, state 1, posture 4 (TRANSITION), MOTOR_ENABLE 1, hip -3.0 deg;
- tick 7 ms: the same, hip 1.9 deg;
- tick 10 ms: the same, hip 11.4 deg. Faults 0x0 in every case.

`v_joint_move_h1` (H1 0 to 90 deg): 90.0, 75.0, 64.5, 45.0, 30.0 deg at 5, 6, 7, 10, 15 ms ticks. At 16 ms
the command is refused with ERR_FAULT_ACTIVE and faults 0x400 (INTERNAL).
`v_stop_distance` STOP from 200 mm/s: 10.5 mm at 5 ms, 14.7 mm at 7 ms, 21.0 mm at 10 ms, 31.5 mm at 15 ms.
From 250 mm/s at 5 ms: 16.2 mm. That matches the reviewer. At 10 ms my run only reached 200 mm/s, so I
reproduced the doubling but not the exact 32.5 mm figure.
Cause by reading: `motion.cpp` line 13 sets `kDt` = 5 ms for every per-tick step, segments end on the clock
(line 260), and after a segment ends the joint holds `cmd_` (line 257). `controller.cpp` line 837 raises INTERNAL
only when the gap is over 3 x 5 ms. VERIFICATION 7 ("will latch fault INTERNAL for late ticks") and SAFETY_CASE
row 32 are false for 5 to 15 ms ticks. The builder did flag bus timing as a high risk to fix before the bench.
Even so, the protection the documents rely on is missing, so this is a blocker. The back-off distance
(`motion.cpp` line 692) uses `kDt` as well, so it is also wrong at slow ticks.
The reviewer's fix (dt from measured time, segments that do not drop the remaining move, a lower INTERNAL
threshold, a tick-period sweep test) addresses the cause.

**P-02. Confirmed, major.** `V_HIPRATE=3000/2000/500/100 test_verify v_brain_lost_sweep`: at MOTOR_ENABLE low the
hip command is -10.1 deg and the measured hip is -1.8, 9.8, 27.2 and 31.8 deg. Seated is reported at 1,390 ms,
posture is 0 (SIT), faults are 0x0. Code: `hips_at` (motion.cpp) compares `cmd_`, and `compute_posture`
(safety.cpp line 654) reports SIT whenever MOTOR_ENABLE is low. Caveat: on hardware a servo that is blocked
rather than slow would show load at its cap, and R4 (stall) would then go limp and latch a fault. The simulator
reports 10% load, so this path was not tested. The fix would work.

**P-03. Confirmed, major.** I used the builder's own 20-run method with a yaw rate added (`v_builder_method_yaw`).
- yaw 0: 1,395 / 1,395 / 1,395 ms (min / median / max).
- yaw +6,500 and -6,500 cdeg/s: 1,440 / 1,440 / 1,440 ms, with the wheels at 169 and 331 mm/s when the brain was lost.
- 3 repeats of each: identical.

The 65 deg/s yaw at 250 mm/s in TALL is accepted. Wording nuance: PROTOCOL.md 11.1 (line 863) calls straight
250 mm/s in tall "the worst case". VERIFICATION 6 and SAFETY_CASE row 12 give 1,395 ms and a margin of about
100 to 105 ms but do not use the words "worst case".

**P-04. Partly, minor (reviewer: major).** `v_encoder_timeline`, a brain renewing 200 mm/s for 10 s:
- encoders working: MOTION_END TRAVEL_CAP at 5,305 ms and 999 mm. The next WHEEL_VELOCITY starts a new run.
  Total 1,890 mm.
- encoders stuck at 0: no cap, 1,975 mm, faults 0x0.

The mechanism is real: one run passes 1,000 mm, and commanded and measured speed are never compared. But
PROTOCOL R7 is a cap per velocity run, so it never limited the distance a brain that keeps sending can drive.
"1,975 mm against a 1,000 mm cap" compares the wrong things. The real loss is a missing wheel-sensor
plausibility check, and the robot's position estimate is wrong too. The fix (count from the larger of commanded
and measured travel, and add a fault when they disagree) is sound.

**P-05. Confirmed by reading, major (not run on hardware).** `targets/rp2350/main.cpp`: `watchdog_enable(50, true)`
(line 28), `putchar_raw` per byte (line 40), no override of the timeout. Pico SDK 2.1.1, `stdio_usb.c` lines
101-131: when `tud_cdc_write_available()` is 0 the loop spins until `time_us_64() > last_avail_time + 500000`.
`stdio_usb.h` line 33 defaults the timeout to 500000 us. The first blocked write can therefore hold the loop for
up to 500 ms, far past the 50 ms watchdog. A brain process that hangs with the port open is exactly the
brain-lost case. The robot would then get a watchdog reset instead of the reflex sit. I did not observe the
reset itself.

**P-06. Confirmed, major.** Own runner, each edit alone, full ctest:
- `C8-cliffbow`: SURVIVED 111/111;
- `C8-bumper`: SURVIVED;
- `C8-stern-rev` (`(rev && false) || turn`): SURVIVED;
- `C8-stern-turn`: SURVIVED.

Positive controls: removing the C9 wheel posture check was CAUGHT by `test_link.s2...`, and a tilt limit change
in limits.json was CAUGHT by `k8_limits_crc32` and 3 more tests. `kStandBlock` (controller.cpp line 298) does not
contain CLIFF_BOW, and R10 acts only on a rising row bit (safety.cpp, `rising`), as the reviewer says.

**P-07. Confirmed, major.** `R10-no-backoff`, `R10-backoff-x3`, `R10-ignore-other` and `R10-ignore-floor`: all SURVIVED.
The back-off direction (safety.cpp around line 366) depends only on the wheel direction, not on pose.

**P-08. Confirmed for the rows re-run, major.** All of these SURVIVED:
- C6 fault check removed;
- C9 KNOCK-needs-SIT removed;
- C12 reach check removed;
- R13 roll ignored;
- HALT no longer revokes the lease;
- R17 neck-to-rest removed;
- R5 SLOW halving of forward speed removed;
- the reflex sit no longer waits for the wheels to stop before the hips move.

Not re-run: C7, TILT/BACK_TOUCH blocks, BATTERY_LOW/ON_PAD, HELD on JOINT_MOVE, R6 velocity accel, R14,
R23 hub and grace, knock press, C12 freshness.

**P-09. Confirmed, major.** I perturbed every number in each limits.json block by +7 and recomputed
`ref_codec.limits_crc32` for Glide:
- safety 63/63 and motion 31/32 change the CRC;
- reflex 0/12, link 0/16, poses 0/37 (hip sit/stand/tall, body pitch) and bodies 0/9 (wheel radius, track) do not;
- joints 40 of 120 numbers are outside the CRC (hard limits, rest angles).

Mutations, all SURVIVED 111/111:
- tall body pitch 1276 to 0;
- wheel radius 36000 to 72000 um;
- pickup 500 to 50 mg;
- tilt clear 1000 to 0 ms.

Extra: `held_clear_ms` 1000 to 100 also SURVIVED. The reviewer's limit-chain table lists "held clear" as caught,
which I could not reproduce. `sim_hal.cpp` line 108 computes the simulated pitch from the controller's own
`k_body_pitch_*`, as stated.

**P-10. Confirmed, major.** limits.json safety: env_h2_min -2800, env_h2_max_base 3300, and these poses
(order N1 N2 H1 H2 H3):
- preen left/right H2 = -2800;
- knock H2 = 3200;
- tuck H2 = -2000.

`spec_checks` in `gen_headers.py` compares N1/N2 envelope figures only, not H2. Two tests pin 0xCC2DDD83
(`test_link.cpp` line 44, `test_vectors.cpp` line 233). Caveat: preen has H1 at +/-120 deg, and whether the
-20 deg H2 limit applies with the head turned that far is for the body team to say.

**P-11. Confirmed, major.** `sim_hal.cpp` sets `surface_reach_err_mm` to 0 whenever a surface exists. The
`C12-reach` mutation SURVIVED. `knock_reach_tolerance_mm` is 10. Mitigation today: on the chip the depth sensor is a
stub, so KNOCK is always refused there.

**P-12. Partly, major (wrong figures in a report).**
- Reproduced: ctest runs 111 (documents say 108); top turning rate 64.5 deg/s (documents 65.3); SLOW 31.8 deg/s
  (documents 32.6 against a 32.5 cap); 0 to 200 mm/s 335 ms (documents 320); the INTERNAL claim (see P-01).
- Not right: SPEC_ISSUES B-11 "no grace" is about "a silent core servo", and the neck and head servos (k < 6,
  safety.cpp lines 219-220) really have none. The 500 ms grace is on the hips and hub motors only. That grace
  is undocumented and untested, but the sentence is not wrong.

**P-13. Confirmed, minor.** `v_tall_while_moving`: TALL accepted at 250 mm/s; the hips move 5 ms later at 244 mm/s;
the wheels are at rest at 685 ms.

**P-14. Partly, minor.**
- Real: a cliff sensor stuck at a "floor" reading is undetectable; there is no age limit on the last reading;
  `main.cpp` line 25 reports only WATCHDOG or POWER_ON, though the enum has BROWN_OUT; SIM_INPUT has no stall
  field.
- Harmless: on the chip `cliff_seq_` increments after a failed read (rp2350_hal.cpp line 139), but
  `cliff_ok` is then false, and the core ignores the reading and leaves it to R23.

**P-15. Confirmed, minor.** `arm-none-eabi-nm` on the builder's `apply-work/rp2350/risha_spine.elf` lists
`Controller::start_dev_hip`, `unpack(SimInput)`, `kF_SIM_INPUT` and `kF_DEV_HIP_MOVE`. controller.cpp has no `#if`.

**P-16. Confirmed, minor.** `targets/rp2350/CMakeLists.txt` line 25 DEPENDS lists gen_headers.py, messages.json and
limits.json. The host build also lists `${RISHA_SPEC}`, and gen_headers.py reads design/spec.json.

**P-17. Confirmed, minor.** motion.cpp line 1025 clamps to `k_wheel_speed_rev_mm_s` and
`k_wheel_speed_fwd_confirmed_mm_s`.

**P-18. Confirmed by reading, minor.** pin_map.h line 29 says "low while pressed"; rp2350_hal.cpp line 50 sets the
pull-up and line 174 reads `!gpio_get`. Hardware behaviour not checked.

**P-19. Confirmed, minor.** `test_fuzz fuzz_decoder_1M_frames` (builder seed): "unknown 0 direction 0 length 0",
crc 271,636 rejected.

## Not checked

Hardware anything; the ASan build (Release only); about 17 of the P-08 mutation rows; P-05 and P-18 at run time;
the protocol pytest suite and the TCP scenarios; other fuzz seeds. No background process left running.
