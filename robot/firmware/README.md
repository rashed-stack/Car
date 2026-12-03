# Risha spine firmware

This is the safety controller for Risha, the RP2350 "spine" that owns every motor. It enforces every
limit by itself and puts the robot in its safe state (seated) when the brain is wrong, slow or gone.
It implements protocol 2.0 (design revision B) from `../protocol/` (PROTOCOL.md, messages.json,
limits.json), and the 262 vectors in `../protocol/vectors.json` check it. Every limit comes from
`../design/spec.json` revision B through the protocol's `limits.json`; the build stops if the two
disagree.

## What changed in revision B (in short)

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
(cd $B && ctest -j3)                               # 108 tests, about 22 s with the detectors

$B/risha_mcu_host                                  # serves 127.0.0.1:27182 in real time
$B/risha_mcu_host --port 27199 --body glide        # options: --body glide|wade|none|unknown,
                                                   #   --dev-jumper, --speed K (K ticks per 5 ms),
                                                   #   --seconds S, --quiet
python3 robot/firmware/tools/host_smoke.py --port 27199   # end-to-end check over TCP
```

Without sanitizers, for timing: `cmake -S robot/firmware -B $B2 -DRISHA_SANITIZE=OFF -DCMAKE_BUILD_TYPE=Release`.
Run one test by name: `$B/tests/test_safety cliff_bow_stops_backs_off_and_sits`, or
`ctest -R test_safety.cliff`.

The protocol's 21 behaviour scenarios, over TCP against the host program:
`python3 robot/firmware/tools/run_scenarios.py --host $B/risha_mcu_host [--repeat 3]`.

## Build (RP2350, not tested on hardware)

Needs `gcc-arm-none-eabi`, `libnewlib-arm-none-eabi` and `libstdc++-arm-none-eabi-newlib`, plus a
pico-sdk checkout that is not vendored here. These commands were run with SDK tag 2.1.1:

```sh
git clone --depth 1 --branch 2.1.1 https://github.com/raspberrypi/pico-sdk.git $SDK
(cd $SDK && git submodule update --init --depth 1 lib/tinyusb)
cmake -S robot/firmware/targets/rp2350 -B $B3 -DPICO_SDK_PATH=$SDK -DPICO_BOARD=pico2 -DCMAKE_BUILD_TYPE=Release
make -C $B3 -j3                                    # gives risha_spine.uf2 / .elf / .bin
```

## Layout

| Path | What |
|---|---|
| `tools/gen_headers.py` | Runs at build time. Turns `protocol/messages.json`, `limits.json` and `vectors.json` into `risha_gen/msgs.h`, `msgs.cpp` (structs, pack/unpack, range checks, catalogue), `limits.h` (the limit table, the 43 safety values, poses, identity layout) and `vectors.inc` (test data, including the envelope and identity vectors). It also reads `design/spec.json` and stops the build if a limit differs. Changing a json file rebuilds the firmware, so it cannot drift from the protocol or the spec |
| `tools/run_scenarios.py` | Runs the protocol's behaviour scenarios (PROTOCOL.md 16.1) against `risha_mcu_host` over TCP |
| `core/include/risha/hal.h` | The hardware interface. One `Inputs` snapshot read and one `Outputs` snapshot written per tick (cliff readings carry a sequence number for the two-reading rule; the latest depth frame with its capture time; the stop button latched since the last read), plus `now_ms`, `read_identity_memory` (raw bytes; the core checks the CRC-32) and `self_test` |
| `core/include/risha/codec.h`, `core/src/codec.cpp` | COBS framing, CRC-16/CCITT-FALSE, CRC-32, the streaming `FrameReader` with a fixed 125-byte buffer, frame checks in the order of PROTOCOL.md 3.5 |
| `core/include/risha/controller.h` | `risha::Controller`: one instance, statically allocated, `tick()` every 5 ms |
| `core/src/controller.cpp` | Link (HELLO, heartbeat, brain-alive line, duplicates), command checks C1-C14 (C13 no gesture in an emergency stop, C14 the neck and head envelope), responses, telemetry, the transmit queue, event reasons (I-1) |
| `core/src/safety.cpp` | Boot, the reflex table R1-R24 (two-reading cliffs, floor confirmation, R24 slope), the fault latch, inhibits (32 bits), posture, and the state machine (section 12) |
| `core/src/motion.cpp` | Motions and resources; joint trajectories with per-tick rate limiting; posture sequencer (sit, stand, tall, and the spine-owned tuck and preen); the knock profile; the envelope guard; reflex sit and back-off; wheel controller (three kinds of stop, bounded relative moves, velocity runs with the travel cap met at rest, odometry); `output_guard`, the last clamp before the outputs |
| `hal_sim/` | `SimHal`: an ideal plant (joints follow targets, wheels follow set-points, pitch from the hip angle) with fault injection, cliff readings and depth frames every 10 ms, an identity image with CRC-32, the stop-button latch, and optional battery and servo-temperature models (`plant_models`) |
| `host/main.cpp` | `risha_mcu_host`: TCP server, one client, 127.0.0.1, default port 27182. It runs the core against `SimHal` with a fixed 5 ms step of simulated time per tick, and stays in BOOT for exactly 300 ms (I-8) |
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
| `test_fuzz` (2) | 1,000,000 random and mutated frames into the decoder; 1,000,000 well-framed random commands into the controller with the plant ticking. Fixed seeds |
| `test_revb` (28) | One test or more per revision B rule and per ruling I-1 to I-8, plus the brain-lost measurement from the tall pose at 250 mm/s (20 runs). Each fails on the revision A firmware; 16 rule-breaking edits were each caught (VERIFICATION.md section 2) |
| `test_soak` (1) | One simulated hour (720,000 ticks) of random valid commands, hazards (now including slopes, floor loss and depth dropouts), brain stalls, battery drain and docking, with output invariants checked on every tick. It fails if it does not reach thermal step CUT and the SLOPE reflex |

On every tick of every test, the harness (`Rig::check_outputs`) asserts:

- every joint target is inside its soft range;
- each joint moves at most its speed cap per tick, and half the cap while the thermal step is SLOW or
  higher. One exception: during a reflex sit the hips may move at 45 deg/s at any thermal step (the
  halved hip cap is 30 deg/s), never above the full 60 deg/s cap. A safety sit is never slowed;
- torque and current caps are at or below the table;
- body speed (250 mm/s forward, 50 mm/s reverse) and turning rate (65 deg/s) are inside their caps;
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
