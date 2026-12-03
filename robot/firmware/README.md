# Risha spine firmware

This is the safety controller for Risha, the RP2350 "spine" that owns every motor. It enforces every
limit by itself and puts the robot in its safe state (seated) when the brain is wrong, slow or gone.
It implements protocol 1.0 from `../protocol/` (PROTOCOL.md, messages.json, limits.json), and the
golden vectors in `../protocol/vectors.json` check it.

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
(cd $B && ctest -j3)                               # 77 tests, about 6 s

$B/risha_mcu_host                                  # serves 127.0.0.1:27182 in real time
$B/risha_mcu_host --port 27199 --body glide        # options: --body glide|wade|none|unknown,
                                                   #   --dev-jumper, --speed K (K ticks per 5 ms),
                                                   #   --seconds S, --quiet
python3 robot/firmware/tools/host_smoke.py --port 27199   # end-to-end check over TCP
```

Without sanitizers, for timing: `cmake -S robot/firmware -B $B2 -DRISHA_SANITIZE=OFF -DCMAKE_BUILD_TYPE=Release`.
Run one test by name: `$B/tests/test_safety cliff_bow_stops_backs_off_and_sits`, or
`ctest -R test_safety.cliff`.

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
| `tools/gen_headers.py` | Runs at build time. Turns `protocol/messages.json`, `limits.json` and `vectors.json` into `risha_gen/msgs.h`, `msgs.cpp` (structs, pack/unpack, range checks, catalogue), `limits.h` (the limit table, constants) and `vectors.inc` (test data). Changing a json file rebuilds the firmware, so it cannot drift from the protocol |
| `core/include/risha/hal.h` | The hardware interface. One `Inputs` snapshot read and one `Outputs` snapshot written per tick, plus `now_ms`, `read_identity` and `self_test` |
| `core/include/risha/codec.h`, `core/src/codec.cpp` | COBS framing, CRC-16/CCITT-FALSE, CRC-32, the streaming `FrameReader` with a fixed 125-byte buffer, frame checks in the order of PROTOCOL.md 3.5 |
| `core/include/risha/controller.h` | `risha::Controller`: one instance, statically allocated, `tick()` every 5 ms |
| `core/src/controller.cpp` | Link (HELLO, heartbeat, brain-alive line, duplicates), command checks C1-C9, responses, telemetry, the transmit queue |
| `core/src/safety.cpp` | Boot, the reflex table R1-R23, the fault latch, inhibits, posture, and the state machine (section 12) |
| `core/src/motion.cpp` | Motions and resources; joint trajectories with per-tick rate limiting; posture sequencer (sit, stand, tall, tuck); reflex sit and back-off; wheel controller (bounded relative moves, velocity runs, braking, odometry); `output_guard`, the last clamp before the outputs |
| `hal_sim/` | `SimHal`: an ideal plant (joints follow targets, wheels follow set-points, pitch from the hip angle) with fault injection, and optional battery and servo-temperature models (`plant_models`) |
| `host/main.cpp` | `risha_mcu_host`: TCP server, one client, 127.0.0.1, default port 27182. It runs the core against `SimHal` with a fixed 5 ms step of simulated time per tick |
| `tests/` | ctest suites; see below |
| `targets/rp2350/` | Pico 2 target: `main.cpp` (200 Hz loop, USB CDC, 50 ms watchdog), `rp2350_hal.*`, `pin_map.h` (proposed), and `drivers/` for Feetech STS, Dynamixel 2.0, the DDSM-class hub motors (PIO UART), BNO085, INA226, MPR121, the cliff ToF array, the PCA9555 expander and the identity EEPROM. Every file is marked "untested on hardware" |
| `SAFETY_CASE.md` | Hazard, rule, code, test, and what only hardware can prove |
| `SPEC_ISSUES.md` | Gaps and errors found in the spec and protocol, and what was done instead |
| `VERIFICATION.md` | The commands run, their output, and what was and was not tested |

Rules the core follows: C++17 with no heap, no exceptions and no RTTI (`-fno-exceptions -fno-rtti`,
checked: the core objects reference no allocator or unwinder symbols); no operating-system calls; all
limits come from the generated `limits.h`.

## Tests

| Suite | What it covers |
|---|---|
| `test_vectors` (10) | Every golden vector both ways: encode, decode, error frames with the named error, range vectors with their detail, streams in any chunking, limit read-back, limits CRC-32 |
| `test_link` (12) | Boot, HELLO, response within one tick, check order, duplicates, commands not keeping the link alive, telemetry rates, development-only messages, transport close |
| `test_safety` (40) | One named test per `safety_limits` rule and per reflex/fault row. Each injects the condition and asserts the state, the motor outputs and the reaction time |
| `test_motion` (10) | Posture timing, sit/tall/tuck, wheel compensation, bounded distance and turn, intent lapse mid-stand, HALT mid-change, WORLD_HOLD |
| `test_state_machine` (2) | Checks the section 12 table on 320,000 random-walk steps; transition coverage 43 of 43 reachable (49 in total; SPEC_ISSUES 13 names the 6 that cannot happen) |
| `test_fuzz` (2) | 1,000,000 random and mutated frames into the decoder; 1,000,000 well-framed random commands into the controller with the plant ticking. Fixed seeds |
| `test_soak` (1) | One simulated hour (720,000 ticks) of random valid commands, hazards, brain stalls, battery drain and docking, with output invariants checked on every tick |

On every tick of every test, the harness (`Rig::check_outputs`) asserts:

- every joint target is inside its soft range;
- each joint moves at most its speed cap per tick, and half the cap while the thermal step is SLOW or
  higher;
- torque and current caps are at or below the table;
- body speed and yaw rate are inside their caps;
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
