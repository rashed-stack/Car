# Verification: Risha spine firmware

All commands were run in this container: Linux x86-64, Intel Xeon at 2.10 GHz (4 CPUs shared with
other builders), g++ 13.3, CMake, Python 3.13, arm-none-eabi-gcc 13.2.1. `$S` is the scratch build
directory `/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/firmware-build`.
Nothing was run on hardware.

## 1. Clean host build and the full test suite (ASan + UBSan on)

```
$ rm -rf $S/verify
$ cmake -S robot/firmware -B $S/verify && make -C $S/verify -j3      # real 0m12.2s
$ grep -cE "warning|error" make.log
0
$ cd $S/verify && ctest -j3
100% tests passed, 0 tests failed out of 77
Total Test time (real) =   6.12 sec
```

The core, the simulated hardware and the tests are built with `-Wall -Wextra -Werror -Wshadow
-fno-exceptions -fno-rtti` and `-fsanitize=address,undefined -fno-sanitize-recover=all`.

The same 77 tests also pass in a Release build without sanitizers
(`-DRISHA_SANITIZE=OFF -DCMAKE_BUILD_TYPE=Release`): `Total Test time (real) = 3.03 sec`, 0 failed.

### Per-suite output (trimmed; from `$S/verify/tests/<suite>`)

```
test_vectors        10 test(s), 0 failed
test_link           12 test(s), 0 failed
test_safety         40 test(s), 0 failed
  H1 0 -> 90 deg took 300 ms (cap gives 300)
  stall to limp: 105 ms (spec 100)
  0 -> 200 mm/s took 320 ms (cap gives 333)
  STOP: wheels at rest after 95 ms (spec 100), seated 740 ms later
  velocity run ended at 1001.9 mm, at rest at 1011.4 mm
  lease ran out 2000 ms after LEASE
  cliff bit after 15 ms, seated after 1205 more ms
  tilt detected after 105 ms (spec 100)
  held after 65 ms (spec 60); released after 1005 ms
  link lost 100 ms after last heartbeat (tick 100); seated 1345 ms after loss (limit 1500)
test_motion         10 test(s), 0 failed
  sit to stand: 815 ms (spec 800)
  compensation peak rim speed 24 mm/s
  asked 300 mm: reported 300, plant moved 300.3 mm
test_state_machine  2 test(s), 0 failed
  320000 checks of the table; transition coverage 43/49
  not exercised: BOOT->READY BOOT->MOVING BOOT->DOCKED FAULT->SAFE_SIT ESTOP->SAFE_SIT ESTOP->MOVING
  reachable transitions covered: 43/43
test_fuzz           2 test(s), 0 failed
  1000000 frames: 251662 accepted, 837029 rejected (oversize 64922 truncated 0 stuffing 495582
    short 3441 crc 273084 unknown 0 direction 0 length 0)
  1000008 frames in 399857 bursts over 10 rigs; states seen mask 0xfe; output violations 0
test_soak           1 test(s), 0 failed
  720000 ticks = 3600 s simulated; 1607 behaviours; 173 hazards; 7 faults cleared; 20 link losses
  time in state: BOOT 0 s SAFE_SIT 2 s READY 1984 s MOVING 1295 s HELD 60 s DOCKED 125 s FAULT 133 s ESTOP 2 s
  reflexes by reason: 8:6 10:1 11:14 12:51 13:15 14:14 17:1 18:226 20:2
  travelled 17.2 m; battery min 15 %; hottest servo 68 C; highest thermal step 3
  output-limit violations 0
```

Reaction times are quantised to the 5 ms tick. A figure 5 ms over its spec number (stall 105, tilt
105, held 65) means the condition held for the spec time and was acted on in the next tick. The
protocol allows this ("each fires within 5 ms after its limit", 11). The cliff bit at 15 ms is 10 ms
persistence plus up to one tick to see the reading plus one tick to act.

Notes on the fuzz counts: the decoder's "unknown", "direction" and "length" counters stay at 0 because
a mutated frame fails its CRC before the id is looked at. The 21 golden error vectors exercise those
checks (`test_vectors.k3_*`). "states seen mask 0xfe" means every state except BOOT was visited
after boot.

## 2. The host program over TCP, with the protocol package's Python codec

```
$ $S/host/risha_mcu_host --port 27199 &
$ python3 robot/firmware/tools/host_smoke.py --port 27199
ok   HELLO answered OK
     limits_crc32 0x9BA889B9, body_type 1
ok   LEASE OK
ok   POSTURE STAND accepted
ok   MOTION_END after stand (0.81 s)
ok   WHEEL_MOVE 200 mm accepted
ok   WHEEL_MOVE ended DONE, a = 200 mm
ok   STATE telemetry streaming (216 frames)
ok   EVENT LINK_LOST after heartbeats stopped
ok   reconnect and HELLO
ok   spine sat the robot by itself (posture 0)
host smoke test passed
(host log) client connected / client disconnected / client connected / client disconnected
```

`limits_crc32` matches the value in the protocol report (0x9BA889B9 for Glide). Two bugs were found
this way and fixed (SPEC_ISSUES, last section). The first was in the smoke client: one 2000 ms lease
ran out mid-move, and the spine correctly ended the move with LEASE_EXPIRED. The second was in the
host: a reconnect right after a close was refused as a second client.

## 3. The firmware cannot drift from the protocol (mutation check)

```
# copy of protocol/ with limits.json motion.wheel_speed_fwd_mm_s changed 200 -> 150
$ cmake -S robot/firmware -B $S/mutbuild -DRISHA_SANITIZE=OFF -DRISHA_PROTOCOL_DIR=$S/mutroot/protocol
$ make -C $S/mutbuild test_safety test_vectors
$ grep k_wheel_speed_fwd_mm_s $S/mutbuild/gen/risha_gen/limits.h
constexpr int32_t k_wheel_speed_fwd_mm_s = 150;
$ $S/mutbuild/tests/test_safety wheel_speed_capped_without_floor_confirmation
1 test(s), 0 failed                      # the cap followed the json
$ $S/mutbuild/tests/test_vectors
  FAIL ... test_vectors.cpp:233: g.c.limits_crc() == 0x9BA889B9u (2832756297 vs 2611513785)
                                         # the changed table is detected by its checksum
```

The mutated copy was deleted afterwards.

## 4. RP2350 cross-compile (pico2 board)

```
$ apt-get install -y gcc-arm-none-eabi libnewlib-arm-none-eabi libstdc++-arm-none-eabi-newlib
$ git clone --depth 1 --branch 2.1.1 https://github.com/raspberrypi/pico-sdk.git $S/pico-sdk
$ (cd $S/pico-sdk && git submodule update --init --depth 1 lib/tinyusb)
$ cmake -S robot/firmware/targets/rp2350 -B $S/rp2350 -DPICO_SDK_PATH=$S/pico-sdk -DPICO_BOARD=pico2 -DCMAKE_BUILD_TYPE=Release
$ make -C $S/rp2350 -j3          # exit 0; no warnings from firmware sources
$ arm-none-eabi-size -A rp2350/risha_spine.elf   (trimmed)
.text 77240  .rodata 8392  .data 5856  .bss 11880  .heap 2048  .stack_dummy 2048  .ram_vector_table 272
$ ls -l risha_spine.bin risha_spine.uf2
91548 risha_spine.bin   183808 risha_spine.uf2
```

The first build failed on a member name clash in `rp2350_hal.h` (`touch_` used twice). After the fix
it built cleanly.

| Resource | Used | RP2350 / Pico 2 | Share |
|---|---|---|---|
| Flash (image) | 91,548 B | 4 MB flash on Pico 2 | 2.2 % |
| RAM, static (.data + .bss + vector table) | 18,008 B | 520 KB SRAM | 3.4 % |
| RAM including the SDK's reserved heap and stack (2 KB each) | 22,104 B | 520 KB | 4.2 % |
| `g_ctrl` (the Controller instance) | 7,728 B (from `nm`) | | |
| Core code and constant data (codec, controller, safety, motion, generated msgs) | 54,905 B | | |

The core object files reference only `cosf`, `sinf`, `lroundf`, `memcpy` and `memset` outside
themselves (`arm-none-eabi-nm -u`). They reference no allocator, no exception runtime and no RTTI. The
newlib `malloc` in the image comes from the SDK's stdio and USB code.

## 5. Core loop timing and memory footprint (host, a rough indication only)

Timing is the wall time of `Controller::tick()` over the one-hour soak workload, in a Release build
with no sanitizers, on a shared CPU:

```
$ $S/rel/tests/test_soak
  Controller::tick() wall time over 723292 ticks: mean 1.20 us, p99 3.34 us, p99.99 35.67 us, worst 1431.91 us
(second run)                                      mean 1.32 us, p99 3.52 us, p99.99 54.15 us, worst 2874.36 us
  sizeof(Controller) 7776 bytes, sizeof(SimHal) 280 bytes
```

The worst figures (1.4 to 2.9 ms) are preemption by other processes on the shared CPUs. They vary
from run to run and say nothing about the code path. The p99 figure is the useful one on this
machine. The core's own worst case on the RP2350 (Cortex-M33 at 150 MHz) has **not been measured**.
That needs the chip, or a cycle-accurate simulator, which is not available here.

Static footprint of the core: `sizeof(Controller)` is 7,776 B on x86-64 and 7,728 B on ARM. The core
has no other mutable static data (0 B .data and .bss in the ARM core objects), and its stack use per
tick has not been measured. Host library size (`size -t librisha_core.a`, Release): text 72,179,
data 6,848.

**Bus timing on the target: estimated, and probably over budget.** Arithmetic from bit rates, not a
measurement. On a tick that reads the servos, the skeleton's blocking I/O takes roughly:

| Activity | Estimate |
|---|---|
| Feetech reads, 4 servos at 1 Mbps | about 1.0 ms |
| Dynamixel reads, 4 servos | about 1.9 ms |
| One hub-motor exchange at 115,200 baud | about 1.7 ms |
| Four cliff sensors through the multiplexer at 400 kHz | about 1.4 ms |
| Inertial sensor | about 0.5 ms |

That is about 6.5 ms against a 5 ms period. The loop would slip. A tick more than 15 ms late would
latch fault INTERNAL, and a 50 ms stall would trip the watchdog. Before a bench test, bus traffic must
move to DMA- or interrupt-driven transfers, or to core 1.

## What was not tested, and why

- **Everything on hardware.** No servo, motor, sensor, USB link, watchdog, PIO UART or I2C device has
  been exercised. All `targets/rp2350/` files say "untested on hardware" at the top. Register maps
  and frame formats (STS3215, XL330, DDSM-class hub motor, BNO085, VL6180X, INA226, MPR121, PCA9555)
  were written from memory, not checked against datasheets in this container. The hub-motor frame in
  particular is marked UNVERIFIED.
- **Target timing.** Unmeasured (see section 5).
- **The real brain.** Only the scripted smoke client talked to `risha_mcu_host`. The integration test
  with `robot/brain/` is the lead's next step.
- **Dropped or simplified:**
  - The Speculum light driver on the target.
  - The depth sensor (VL53L8CX) driver.
  - DOCK_POWER on the target: no pin exists in the spec.
  - Pack NTC conversion.
  - Signed firmware update.
  - Waddle and bank.
  - Full-geometry steady gaze; a simplified WORLD_HOLD is implemented and tested.
  - The simulated plant is ideal: joints and wheels follow commands exactly. Its battery and
    temperature models are rough, and noise, slip and servo lag are not modelled.

## 2026-12-03: changes from the integration work (robot/integration)

These changes came from the differential test of `risha_mcu_host` against the brain's virtual
controller. Each one is backed by a test that fails on the code before the change. Full details are
in `robot/integration/REPORT.md` (ids cpp-1, cpp-2).

**Changes:**

- `core/src/safety.cpp`, `core/include/risha/controller.h`, `core/src/controller.cpp`: BATTERY_STEP
  is sent whenever the reported battery step changes (PROTOCOL 10.3). This includes the step back
  to NORMAL when FAULT_CLEAR clears BATTERY_CRITICAL. The new member `batt_step_reported_` (set to
  NORMAL in `begin()`) replaces the local `prev_batt`. Before, no event was sent on that clear.
- `core/src/motion.cpp`, `start_reflex_sit`: does nothing when MOTOR_ENABLE is being dropped in
  this tick (`!me_cmd_`, PROTOCOL 13.1). Before, in the tick BATTERY_CRITICAL latched, a reflex sit
  started while the motors went off. For one tick the posture was TRANSITION with active_mask 0xC0,
  where the test expects SIT with no active joints.

**Test:** `tests/test_safety.cpp`, new test `battery_critical_no_sit_and_step_event_on_clear`.
Before the fix:

```
  FAIL /home/user/Car/robot/firmware/tests/test_safety.cpp:933: r.c.posture() == posture::SIT (4 vs 0)
  FAIL /home/user/Car/robot/firmware/tests/test_safety.cpp:934: r.c.active_mask() == 0 (192 vs 0)
  FAIL /home/user/Car/robot/firmware/tests/test_safety.cpp:948: steps.size() == 1 (stopping test)
```

**Result after the fix** (build in a scratch directory, sanitizers on):

```
100% tests passed, 0 tests failed out of 78
```

There were 77 tests before. `tools/host_smoke.py` still passes.

**Integration:** the brain's Body and tools passed 20 of 20 integration tests against the host. The
brain app with the real model passed 5 of 5 motion and failure scenarios against it. See
`robot/integration/REPORT.md`. Nothing ran on hardware.
