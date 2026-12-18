# Risha spine firmware

This is the safety controller for Risha, the RP2350 "spine" that owns every motor. It enforces every
limit by itself and puts the robot in its safe state (seated) when the brain is wrong, slow or gone.
It implements protocol 2.1 (design revision C) from `../protocol/` (PROTOCOL.md, messages.json,
limits.json), and the vectors in `../protocol/vectors.json` check it. Every limit comes from
`../design/spec.json` revision C through the protocol's `limits.json`; the build stops if the two
disagree (`tools/gen_headers.py`, and four negative tests that prove it stops).

## What changed in revision C (in short)

- **Protocol 2.1.** HELLO_ACK carries `limits_ext_crc32`; GET_LIMITS_EXT / LIMITS_EXT read the 146
  revision C figures back in 6 pages of 28. A brain below minor 1 is refused (ERR_VERSION).
- **Loop rule (Q1, re-check G4).** One loop gap over `max_single_gap_ms` (10 ms), or 20 gaps adding up to
  more than 140 ms, latches fault INTERNAL. Both figures are generated from the spec.
- **Cliffs.** Six sensors (bow, stern, side), read on a fixed 10 ms time base. The side row has its own
  expected floor per pose and trips with reason CLIFF_SIDE, which blocks both directions. A sensor with
  no new reading for 20 ms counts as no floor at once (CLIFF_SENSOR 50 ms later). Measured worst case
  from edge to brake over every allowed tick timing searched: 54 ms (spec 55 ms).
- **Reverse is a retrace or nothing.** Driving straight builds a retrace allowance of at most 200 mm
  while the heading stays within 3 deg; a turn, slip, TALL or a pose change clears it. Any other
  reverse is refused with ERR_REVERSE_NOT_RETRACE (detail: the allowance in mm). A reverse run ends
  where the allowance runs out (MOTION_END RETRACE_LIMIT).
- **Arc rule.** Driving and turning at once: at most 30 deg/s, the faster wheel at most 150 mm/s.
- **Wheels only standing.** WHEEL_MOVE and WHEEL_VELOCITY are refused in TALL and SIT (ERR_POSTURE,
  detail the posture).
- **Slope mode.** On at the first tilt reading of 2.0 deg or more; off after 500 ms under 1.5 deg.
  While on: 120 mm/s, 30 deg/s, brake 1.8 m/s2, no floor boost; TALL refused; a robot in TALL is
  lowered to STAND with the wheels held. Wheels wait 200 ms of a valid slope figure after power-up,
  a set-down or any hip move before they start.
- **Wheel hold.** During every hip move the hubs turn against the swing arm, so the tyres do not roll
  (ground travel under 1 mm measured in the simulator). The hips wait for the wheels to stop.
- **Edge reflex by pose.** Standing and moving: brake, back off at most 20 mm and only inside the
  retrace allowance, sit with the wheels held. Tall or sitting: no back-off. Parked standing: a stern
  trip drives forward away from it; a bow or side trip is held (the no-allowance back-off is behind a
  bench gate that is shut).
- **Knock behind its bench gate.** Compiled out of the robot build (`RISHA_WITH_KNOCK=0` in
  `targets/rp2350`); the host build keeps it so its tests run. The N1 torque cap holds over the whole
  descent.
- **Q2, Q8, Q12, Q24.** A sit that stops making progress turns the motors off within planned + 300 +
  500 ms; the stop button's sense contact is normally closed by default; a hip or hub that never
  answers faults when its 500 ms grace ends; the host build sends SIM_STATUS every 10 ms and takes the
  SIM_INPUT 2.1 `stalled` and `cliff_stale` bits.

## What changed in revision B (in short, history)

- **Cliffs:** a cliff needs two readings in a row, 10 ms apart. A sensor that sees no floor twice
  (glass, gloss black) counts as a cliff.
- **Floor confirmation:** 250 mm/s is allowed only while the depth sensor's last two frames, each under
  100 ms old, show flat floor 300 mm ahead and agree with the bow cliff sensors. Otherwise 200 mm/s.
  Losing confirmation brakes to 200 mm/s at the full brake rate.
- **Slope:** more than 7 deg for 0.5 s: stop and sit. No travel or standing until under 6 deg.
- **Speeds:** forward 250 mm/s (was 350), reverse 50 mm/s (was 100), turning 65 deg/s (was 90), hips
  60 deg/s (was 90). The reflex sit stays at 45 deg/s at every thermal step.
- **Brakes:** 2.0 m/s2 on every path. Emergency stops (reflexes, faults, STOP, brain lost) brake fully
  at once; planned stops (HALT, expiry) ramp the brake up over 0.2 s. No new neck gesture during an
  emergency stop.
- **Neck and head safe range:** targets outside the collision-free range from the CAD are refused
  (ERR_OUT_OF_ENVELOPE), and a guard checks every tick. Tuck, preen (left, right) and knock lie
  outside it and run only as fixed sequences the spine owns.
- **Knock:** last 4 deg at 10 deg/s or less, torque capped, at most 3 deg past contact, never past
  73 deg; refused unless the depth sensor sees a surface in reach.
- **Stop button:** a short press is latched, so it is never missed between two reads.
- **Identity memory:** CRC-32 layout of PROTOCOL.md 17.1. The legs (Wade) are recognised and never
  driven.
- **New messages:** GET_SAFETY_LIMITS / SAFETY_LIMITS; the inhibit field is 32 bits; `limits_crc32`
  covers 308 bytes. A revision A brain is refused (ERR_VERSION).
- **Rulings I-1 to I-8** (PROTOCOL.md 19) on event reasons, the end of a sit, odometry, the travel cap,
  cliff events, abandoned postures, joint numbers in faults, and boot (300 ms on the host).

## Review fixes (2026-12-04)

The review of this package (`robot/review/mind/P-findings.md`, `S-findings.md`) found 19 problems.
The fixes, with their proofs, are in `robot/review/mind/FIXES-firmware.md`. In short:

- **The loop uses the real time between ticks** (P-01). A slow loop no longer slows every move, and
  20 late ticks in a row latch fault INTERNAL (proposal Q1).
- **The sit is done only when the hips are measured there** (P-02). A slow hip raises SERVO_STALL and
  keeps its power (Q2).
- **Wheel speed is checked against the command** (P-04, Q3); stuck encoders raise WHEEL_BUS.
- **USB writes never block the loop** (P-05). Whole frames only; a port that stays full for 100 ms is
  link loss (Q11).
- **A cliff sensor that repeats its last reading is a fault** (P-14, Q4).
- **The hips wait for the wheels** before a posture change (P-13, Q6).
- **The output guard uses the caps in force now** (thermal step, floor confirmation), and so does the
  cliff back-off (P-17).
- **The chip image has no USB reset path and no test-only handler** (S2, P-15). The build fails if
  they come back. Updating the spine now needs the BOOTSEL button.
- **37 new tests** (`tests/test_fixes.cpp`) guard rules that no test guarded before (P-06, P-07,
  P-08, P-11); each was shown to fail when its rule is removed.

## Spec proposals: where they stand in revision C

The review's proposals (`robot/review/mind/SPEC_CHANGES_PROPOSED.md`) were settled by revision C
(`design/rev-c/`). The firmware now takes each figure from the generated limits:

| Proposal | Revision C, as the firmware does it now |
|---|---|
| Q1 | One gap over `max_single_gap_ms` (10 ms), or 20 gaps over 140 ms in total, latches INTERNAL (6.5 ms loops never do; 8 ms loops after 19 ticks) |
| Q2 | A sit with no progress for 500 ms after the planned arrival + 300 ms, or not done 10 s after it, turns the motors off and raises SERVO_STALL |
| Q3 | Wheel speed more than 50 mm/s from the command for 200 ms raises WHEEL_BUS (unchanged) |
| Q4 | A cliff sensor with no new reading for 20 ms counts as no floor at once; CLIFF_SENSOR 50 ms later |
| Q5 | Back-off by pose 0 / 20 / 0 mm (sit, stand, tall), in reverse only inside the retrace allowance |
| Q6 | A posture change brakes the wheels to rest before the hips move; the wheel hold runs during every hip move |
| Q7 | Knock reach tolerance as in limits.json; the knock itself is compiled out of the robot build |
| Q8 | The stop sense contact is normally closed by default (`RISHA_STOP_SENSE_NC=0` builds the old wiring) |
| Q9 | SIM_INPUT 2.1 has `stalled` and `cliff_stale` bits; Q4 is tested over the wire too |
| Q10 | No firmware-update path except BOOTSEL; no signed boot (unchanged) |
| Q11 | A transmit queue with no room for 100 ms is link loss (unchanged) |
| Q12 | A hip or hub that answered and then goes silent faults after 50 ms; one that never answered faults when its 500 ms grace ends |
| Q21 | Brain lost: every allowed case seated with the motors off within 1,400 ms at 5, 6 and 7 ms ticks (measured worst 1,288 ms) |
| Q22 | `limits_ext_crc32` continues `limits_crc32` over the 146 LIMITS_EXT values |
| Q24 | Host build only: SIM_STATUS every 10 ms (stop kind, brake in use, caps, flags, retrace allowance) |

The same portable core runs in three places:

- the unit, fuzz and soak tests, against a simulated plant in simulated time;
- `risha_mcu_host`, a Linux program that serves the protocol over TCP, so the Python brain can talk to
  the same code that will run on the chip;
- the RP2350 target skeleton (`targets/rp2350/`). It cross-compiles for the Pico 2 and has **not been
  tested on hardware**.

## Build and run (host)

Needs g++ (C++17), CMake 3.16 or newer, and python3. The build directory can be anywhere.

```sh
B=/path/to/build                                   # e.g. a scratch directory
cmake -S robot/firmware -B $B                      # ASan+UBSan on by default (RISHA_SANITIZE=ON)
make -C $B -j3
(cd $B && ctest -j1)                               # 187 tests, about 40 s with the detectors

$B/risha_mcu_host                                  # serves 127.0.0.1:27182 in real time
$B/risha_mcu_host --port 27199 --body glide        # options: --body glide|wade|none|unknown,
                                                   #   --dev-jumper, --speed K (K ticks per 5 ms),
                                                   #   --seconds S, --quiet
python3 robot/firmware/tools/host_smoke.py --port 27199   # end-to-end check over TCP (speeds from limits.json)
```

Without sanitizers, for timing: `cmake -S robot/firmware -B $B2 -DRISHA_SANITIZE=OFF -DCMAKE_BUILD_TYPE=Release`.
Run one test by name: `$B/tests/test_safety cliff_bow_stops_backs_off_and_sits`, or
`ctest -R test_safety.cliff`.

The protocol's 31 behaviour scenarios, over TCP against the host program (the two vectors of SPEC_ISSUES C-9 were regenerated by the integration lane; 92 of 93 runs then passed, the one miss a timing window under load that passed 3 of 3 alone):
`python3 robot/firmware/tools/run_scenarios.py --host $B/risha_mcu_host [--repeat 3]`.

The figures in VERIFICATION.md are written by a tool from the test programs' own output, never by
hand: `python3 robot/firmware/tools/make_figures.py --build $B2` rewrites the generated block, and
`--check` fails if the file no longer matches a fresh run.

## Build (RP2350, not tested on hardware)

Needs `gcc-arm-none-eabi`, `libnewlib-arm-none-eabi` and `libstdc++-arm-none-eabi-newlib`, plus a
pico-sdk checkout that is not vendored here. These commands were run with SDK tag 2.1.1:

```sh
git clone --depth 1 --branch 2.1.1 https://github.com/raspberrypi/pico-sdk.git $SDK
(cd $SDK && git submodule update --init --depth 1 lib/tinyusb)
cmake -S robot/firmware/targets/rp2350 -B $B3 -DPICO_SDK_PATH=$SDK -DPICO_BOARD=pico2 -DCMAKE_BUILD_TYPE=Release
make -C $B3 -j3                                    # gives risha_spine.uf2 / .elf / .bin
```

Build options: `-DRISHA_DEV_BUILD=ON` makes a development image with DEV_HIP_MOVE (still refused
without the jumper); `-DRISHA_STOP_SENSE_NC=ON` reads the stop sense as a normally-closed contact
(proposal Q8; only with the matching hardware). After linking, `check_image.cmake` fails the build if
the image contains a USB reset path or a test-only handler. The USB reset paths are compiled out, so
the spine can be reflashed only with its BOOTSEL button.

## Layout

| Path | What |
|---|---|
| `tools/gen_headers.py` | Runs at build time. Turns `protocol/messages.json`, `limits.json` and `vectors.json` into `risha_gen/msgs.h`, `msgs.cpp` (structs, pack/unpack, range checks, catalogue), `limits.h` (the limit table, the 43 safety values, poses, identity layout) and `vectors.inc` (test data, including the envelope and identity vectors). It also reads `design/spec.json` and stops the build if a limit differs. Changing a json file rebuilds the firmware, so it cannot drift from the protocol or the spec |
| `tools/run_scenarios.py` | Runs the protocol's behaviour scenarios (PROTOCOL.md 16.1) against `risha_mcu_host` over TCP. at_ms 0 is half a tick after the setup's last answer, so no step is sent exactly when a tick is due (review I-14 hunt, 2026-12-04); `--verbose` also prints the spine's own clock for a failure, and a scenario not run says which setup step failed |
| `tools/make_figures.py` | Writes the measured figures into VERIFICATION.md from the test programs' output (`--check` to compare) |
| `core/include/risha/hal.h` | The hardware interface. One `Inputs` snapshot read and one `Outputs` snapshot written per tick (cliff readings carry a sequence number for the two-reading rule; the latest depth frame with its capture time; the stop button latched since the last read), plus `now_ms`, `read_identity_memory` (raw bytes; the core checks the CRC-32) and `self_test` |
| `core/include/risha/codec.h`, `core/src/codec.cpp` | COBS framing, CRC-16/CCITT-FALSE, CRC-32, the streaming `FrameReader` with a fixed 125-byte buffer, frame checks in the order of PROTOCOL.md 3.5 |
| `core/include/risha/controller.h` | `risha::Controller`: one instance, statically allocated, `tick()` every 5 ms. The firmware's own figures (proposals Q1 to Q12) are at the top |
| `core/include/risha/tx_pump.h` | Moves whole frames from the transmit queue into the USB buffer without blocking; a full buffer for 100 ms is link loss (Q11) |
| `core/src/controller.cpp` | Link (HELLO, heartbeat, brain-alive line, duplicates), command checks C1-C14 (C13 no gesture in an emergency stop, C14 the neck and head envelope), responses, telemetry, the transmit queue, event reasons (I-1) |
| `core/src/safety.cpp` | Boot, the reflex table R1-R24 (two-reading cliffs, floor confirmation, R24 slope), the fault latch, inhibits (32 bits), posture, and the state machine (section 12) |
| `core/src/motion.cpp` | Motions and resources; joint trajectories with per-tick rate limiting; posture sequencer (sit, stand, tall, and the spine-owned tuck and preen); the knock profile; the envelope guard; reflex sit and back-off; wheel controller (three kinds of stop, bounded relative moves, velocity runs with the travel cap met at rest, odometry); `output_guard`, the last clamp before the outputs |
| `hal_sim/` | `SimHal`: an ideal plant (joints follow targets, wheels follow set-points, pitch from the hip angle) with fault injection (including slow hip servos, wrong wheel encoders, a stale cliff sensor, a knock reach error), cliff readings and depth frames every 10 ms, an identity image with CRC-32, the stop-button latch, and optional battery and servo-temperature models (`plant_models`) |
| `host/main.cpp` | `risha_mcu_host`: TCP server, one client, 127.0.0.1, default port 27182. It runs the core against `SimHal` with a fixed 5 ms step of simulated time per tick, and stays in BOOT for exactly 300 ms (I-8). A reader thread notes when each byte arrives, and each tick gets only the bytes that arrived up to its own time, so a pause of this process on a busy computer no longer looks like a late heartbeat (review I-14, 2026-12-04; a pause of 20 ms or more is logged as `late:`) |
| `tests/` | ctest suites; see below |
| `targets/rp2350/` | Pico 2 target: `main.cpp` (200 Hz loop, USB CDC, 50 ms watchdog), `rp2350_hal.*`, `pin_map.h` (proposed; stop sense GPIO 19 with an edge interrupt, charger power-good GPIO 7), and `drivers/` for Feetech STS, Dynamixel 2.0, the DDSM-class hub motors (PIO UART), BNO085, INA226, MPR121, the cliff ToF array, the PCA9555 expander and the identity EEPROM. Every file is marked "untested on hardware" |
| `SAFETY_CASE.md` | Hazard, rule, code, test, and what only hardware can prove |
| `SPEC_ISSUES.md` | Gaps and errors found in the spec and protocol, and what was done instead |
| `VERIFICATION.md` | The commands run, their output, and what was and was not tested |

Rules the core follows: C++17 with no heap, no exceptions and no RTTI (`-fno-exceptions -fno-rtti`,
checked: the core objects reference no allocator or unwinder symbols); no operating-system calls; all
limits come from the generated `limits.h`.

## Tests

| Suite | What it covers |
|---|---|
| `test_vectors` (12) | Every golden vector both ways: encode, decode, error frames with the named error, range vectors with their detail, streams in any chunking, limit read-back, limits CRC-32 (0xCC2DDD83 for Glide), the 35 envelope vectors (K9) and the 11 identity-memory images (K10) |
| `test_link` (12) | Boot, HELLO, response within one tick, check order, duplicates, commands not keeping the link alive, telemetry rates, development-only messages, transport close |
| `test_safety` (41) | One named test per `safety_limits` rule and per reflex/fault row. Each injects the condition and asserts the state, the motor outputs and the reaction time |
| `test_motion` (10) | Posture timing, sit/tall/tuck, wheel compensation, bounded distance and turn, intent lapse mid-stand, HALT mid-change, WORLD_HOLD |
| `test_state_machine` (2) | Checks the section 12 table on 320,000 random-walk steps; transition coverage 43 of 43 reachable (49 in total; SPEC_ISSUES 13 names the 6 that cannot happen) |
| `test_fuzz` (3) | 1,000,000 random and mutated frames into the decoder; 1,000,000 frames with a valid CRC, checked against an oracle for unknown id, direction and length (P-19); 1,000,000 well-framed random commands into the controller with the plant ticking. Fixed seeds |
| `test_revb` (28) | One test or more per revision B rule and per ruling I-1 to I-8, plus the brain-lost measurement from the tall pose at 250 mm/s (20 runs). Each fails on the revision A firmware; 16 rule-breaking edits were each caught (VERIFICATION.md section 2) |
| `test_integration` (3) | Yaw cap at the outputs and wheel take-over (integration fixes cpp-3 and cpp-4) |
| `test_fixes` (37) | The review fixes: one test or more per finding P-01 to P-17, at tick periods of 5 to 15 ms where timing matters. Each fails on the old code or when its rule is removed (`robot/review/mind/FIXES-firmware.md`) |
| `test_revc` (30) | One test or more per revision C rule: LIMITS_EXT and its CRC, the single-gap limit, the loop rule by period, the cliff time base (every allowed tick pattern), edge-to-brake by tick search, the side row, retrace (allowance, refusal, run end, clearing), arc rule, wheels only standing, slope mode (thresholds, caps, TALL), the wheel start settle, the wheel hold (and STATE reporting the body's speed, not the hold's hub speed), timed lights ending on time, the arc cap from an arc into a spin, hips waiting for the wheels, the edge reflex by pose, the stale sensor, the knock gate, Q2, Q8, Q12, Q24, and the brain-lost sweep (180 runs at 5, 6, 7 ms, plus uneven ticks) |
| `gen_headers_negative` (4 ctest entries) | `tools/gen_headers_negative.py`: a copy of limits.json with H2 3300, edge-to-brake 70 or single gap 15 stops the header generation with the figure named; the unchanged copy generates |
| `test_soak` (1) | One simulated hour (720,000 ticks) of random valid commands, hazards (now including slopes, floor loss and depth dropouts), brain stalls, battery drain and docking, with output invariants checked on every tick. It fails if it does not reach thermal step CUT and the SLOPE reflex |

On every tick of every test, the harness (`Rig::check_outputs`) asserts:

- every joint target is inside its soft range;
- each joint moves at most its speed cap per tick, and half the cap while the thermal step is SLOW or
  higher. One exception: during a reflex sit the hips may move at 45 deg/s at any thermal step (the
  halved hip cap is 30 deg/s), never above the full 60 deg/s cap. A safety sit is never slowed;
- torque and current caps are at or below the table;
- body speed (the generated forward and reverse caps: 180 and 50 mm/s) and turning rate (50 deg/s) are inside their caps;
- joint and wheel steps are judged against the real time since the last tick, so tests can run the
  loop at 5 to 15 ms;
- each wheel changes speed by at most the brake rate per tick;
- there is no wheel speed without torque and MOTOR_ENABLE;
- MOTOR_ENABLE is high only for GLIDE;
- no rail is powered while ESTOP is latched;
- the state is in the table.

## Wheel compensation

While the hip arms swing, the core drives both wheels at the same rim speed
`v = -(L sin(theta) + r) * dtheta/dt`. Here L is the swing-arm length (48 mm, `swing_arm_um`), r the
wheel radius (36 mm), theta the hip angle and dtheta/dt the commanded hip rate. The first term is the
horizontal speed of the axle as the arm swings. The second is the turn the arm itself gives the motor
stator. The speed is limited by the acceleration cap. The spec gives no rule for this (SPEC_ISSUES
10), and the sign convention and angle origin have not been checked against the CAD. In simulation the
peak is 24 mm/s during sit-to-stand.

## Steady gaze (simplified)

After a JOINT_MOVE with WORLD_HOLD reaches its targets, H2 cancels changes in torso pitch and H3 changes
in roll, measured by the IMU, inside the soft ranges and speed caps. Yaw is not held, and the full neck
geometry is not used.
