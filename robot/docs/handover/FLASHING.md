# Flashing the spine chip image

**This image has never run on a chip.** It was cross-compiled and checked on a computer only. The first flash is
a bench test of its own: a bare Raspberry Pi Pico 2 (RP2350) on the bench, no motor power, no servos, no battery.

## What is in `8-firmware/`

| File | What it is |
|---|---|
| `image/risha_spine.uf2` | the image to copy onto the chip in BOOTSEL mode |
| `image/risha_spine.elf` | the same program with its symbols, for a debugger |
| `image/risha_spine.bin` | the raw image |
| `CHIP-IMAGE.md` | the sha256 and size of each file, compared with the build recorded in round 6 |
| `source/` | the firmware source the image was built from |

Before flashing, check the sha256 of `risha_spine.uf2` against `CHIP-IMAGE.md` (`sha256sum image/risha_spine.uf2`).

## Flash it (BOOTSEL only)

The image has no USB reset path and no other way to load new software (firmware README, "The chip image has no USB
reset path"). The only way to flash it is the BOOTSEL button:

1. Unplug the board. Hold its BOOTSEL button down.
2. Plug the USB cable into the computer, then let go of the button. The board shows up as a USB drive.
3. Copy `image/risha_spine.uf2` onto that drive. The board restarts by itself and runs the image.

To flash again later, repeat the same three steps. On the spine carrier board the BOOTSEL button must stay
reachable for this reason.

## Build the image yourself

These are the steps of `source/README.md`, "Build (RP2350, not tested on hardware)", with pico-sdk tag 2.1.1:

```sh
git clone --depth 1 --branch 2.1.1 https://github.com/raspberrypi/pico-sdk.git $SDK
(cd $SDK && git submodule update --init --depth 1 lib/tinyusb)
cmake -S source/targets/rp2350 -B $B3 -DPICO_SDK_PATH=$SDK -DPICO_BOARD=pico2 -DCMAKE_BUILD_TYPE=Release
make -C $B3 -j3        # gives risha_spine.uf2 / .elf / .bin
```

It needs `gcc-arm-none-eabi`, `libnewlib-arm-none-eabi` and `libstdc++-arm-none-eabi-newlib`. The compiler
version can change the bytes of the image; `CHIP-IMAGE.md` names the compiler this bundle's image was built with.
After linking, the build checks that the image holds no USB reset path and no test-only handler, and fails if it does.

## The stop button: normally closed

The image reads the stop button's sense contact as **normally closed** (founder decision 25). This is the build
default (`RISHA_STOP_SENSE_NC` is ON unless it is switched off; `source/targets/rp2350/CMakeLists.txt` and
`source/core/include/risha/stop_sense.h`), and the image in this bundle was built with it: `CHIP-IMAGE.md` lists the
build options read from its build folder. With the button released the contact is closed and holds STOP_SENSE
(GPIO 19) low; a pressed button **or a broken sense wire** reads as pressed, so the robot stops. Wire a normally
closed contact. A normally open contact would read as "pressed" all the time with this image.

Build options:

- Keep the defaults for this robot: `RISHA_STOP_SENSE_NC=ON` and `RISHA_DEV_BUILD=OFF` (the plain product image).
- `-DRISHA_STOP_SENSE_NC=OFF` builds the revision B wiring (a normally open contact; a broken wire then reads as
  "released" and the button can never stop the robot). It is not for this robot.
- `-DRISHA_DEV_BUILD=ON` makes a development image (still refused without the jumper). Not for the first bench flash.

Two older texts in `source/` still describe the stop-button option the revision B way and are wrong for this image:
`source/README.md`, "Build options" ("`-DRISHA_STOP_SENSE_NC=ON` ... only with the matching hardware"), and the
comment above `STOP_SENSE_NC` in `source/targets/rp2350/pin_map.h` ("RISHA_STOP_SENSE_NC 0, the default"). The code
itself takes ON as the default, as above; those two texts are for the firmware team to correct.

## First bench checks after flashing (not yet done by anyone)

- The board enumerates as a USB serial device and the brain's protocol link opens (`10-protocol/PROTOCOL.md`).
- With no identity chip, or a corrupted one, MOTOR_ENABLE stays low: the firmware raises it only for a Glide body
  (`source/README.md`; `6-build-and-test/BUILD_GUIDE.md` section 6.1, "Identity chip").

Only after these pass is the spine wired to the motor bus, and then first with the wheels off the ground.
