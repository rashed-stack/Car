# UNTESTED ON HARDWARE. RP2350 (Raspberry Pi Pico 2) build of the Risha spine.
# Needs the pico-sdk (not vendored): cmake -S . -B <build> -DPICO_SDK_PATH=<path to pico-sdk>
#   -DPICO_BOARD=pico2 ; make -C <build>
cmake_minimum_required(VERSION 3.13)
if(NOT PICO_SDK_PATH AND DEFINED ENV{PICO_SDK_PATH})
  set(PICO_SDK_PATH $ENV{PICO_SDK_PATH})
endif()
if(NOT PICO_BOARD)
  set(PICO_BOARD pico2)
endif()
include(${PICO_SDK_PATH}/external/pico_sdk_import.cmake)
project(risha_spine_rp2350 C CXX ASM)
set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)
pico_sdk_init()

set(FW ${CMAKE_CURRENT_SOURCE_DIR}/../..)
set(PROTOCOL_DIR ${FW}/../protocol)
set(GEN_DIR ${CMAKE_CURRENT_BINARY_DIR}/gen)
find_package(Python3 REQUIRED COMPONENTS Interpreter)
set(GEN_OUT ${GEN_DIR}/risha_gen/msgs.h ${GEN_DIR}/risha_gen/msgs.cpp ${GEN_DIR}/risha_gen/limits.h)
add_custom_command(
  OUTPUT ${GEN_OUT}
  COMMAND ${Python3_EXECUTABLE} ${FW}/tools/gen_headers.py --protocol ${PROTOCOL_DIR} --out ${GEN_DIR}
  # P-16: gen_headers.py also reads design/spec.json (the kSpec_* cross-check) and vectors.json.
  DEPENDS ${FW}/tools/gen_headers.py ${PROTOCOL_DIR}/messages.json ${PROTOCOL_DIR}/limits.json
          ${PROTOCOL_DIR}/vectors.json ${FW}/../design/spec.json
  COMMENT "Generating message and limit headers from the protocol package")

add_executable(risha_spine
  main.cpp rp2350_hal.cpp
  drivers/feetech_sts.cpp drivers/dynamixel2.cpp drivers/ddsm_hub.cpp drivers/bno085.cpp
  drivers/i2c_devices.cpp drivers/half_duplex_uart.cpp
  ${FW}/core/src/codec.cpp ${FW}/core/src/controller.cpp ${FW}/core/src/safety.cpp ${FW}/core/src/motion.cpp
  ${GEN_DIR}/risha_gen/msgs.cpp)
target_include_directories(risha_spine PRIVATE ${CMAKE_CURRENT_SOURCE_DIR} ${FW}/core/include ${GEN_DIR})
target_compile_options(risha_spine PRIVATE $<$<COMPILE_LANGUAGE:CXX>:-Wall -Wextra -fno-exceptions -fno-rtti>)
target_link_libraries(risha_spine pico_stdlib pico_unique_id hardware_uart hardware_i2c hardware_gpio
  hardware_adc hardware_watchdog hardware_pio)
pico_generate_pio_header(risha_spine ${CMAKE_CURRENT_SOURCE_DIR}/drivers/uart_pio.pio)
pico_enable_stdio_usb(risha_spine 1)
pico_enable_stdio_uart(risha_spine 0)
# S2: no way into the USB bootloader from Linux. pico-sdk's stdio_usb by default reboots into BOOTSEL
# when the host sets 1200 baud and adds a vendor "reset" interface (picotool). Both are off here, so
# reflashing needs the physical BOOTSEL button (spec safety_limits.firmware_update).
# P-05: stdio_usb never waits for the host (the default waits up to 500 ms per write).
target_compile_definitions(risha_spine PRIVATE
  PICO_STDIO_USB_ENABLE_RESET_VIA_BAUD_RATE=0
  PICO_STDIO_USB_ENABLE_RESET_VIA_VENDOR_INTERFACE=0
  PICO_STDIO_USB_STDOUT_TIMEOUT_US=0)
# P-15: development images (DEV_HIP_MOVE with the jumper) are a separate, explicit build.
option(RISHA_DEV_BUILD "Development image: DEV_HIP_MOVE compiled in (refused without the jumper)" OFF)
# Revision C (founder decision 35): the knock is bench-gated; it is compiled only into development images
# (where C4 also needs the jumper). A production image refuses KNOCK with ERR_DEV_ONLY and has no knock code.
if(RISHA_DEV_BUILD)
  target_compile_definitions(risha_spine PRIVATE RISHA_DEV_BUILD=1 RISHA_WITH_DEV_HIP=1 RISHA_WITH_KNOCK=1)
else()
  target_compile_definitions(risha_spine PRIVATE RISHA_DEV_BUILD=0 RISHA_WITH_DEV_HIP=0 RISHA_WITH_KNOCK=0)
endif()
# P-18 (proposal Q8), revision C founder decision 25: stop-button sense contact. ON (default): normally
# closed, a broken wire reads as pressed. OFF: normally open (revision B wiring; a broken wire reads as released).
option(RISHA_STOP_SENSE_NC "Stop-button sense contact is normally closed (founder decision 25)" ON)
if(RISHA_STOP_SENSE_NC)
  target_compile_definitions(risha_spine PRIVATE RISHA_STOP_SENSE_NC=1)
else()
  target_compile_definitions(risha_spine PRIVATE RISHA_STOP_SENSE_NC=0)
endif()
pico_add_extra_outputs(risha_spine)
# S2 and P-15: the build fails if the image contains the USB reset paths or a test-only handler.
add_custom_command(TARGET risha_spine POST_BUILD
  COMMAND ${CMAKE_COMMAND} -DNM=${CMAKE_NM} -DELF=$<TARGET_FILE:risha_spine> -DDEV_BUILD=${RISHA_DEV_BUILD}
          -P ${CMAKE_CURRENT_SOURCE_DIR}/check_image.cmake
  COMMENT "Checking the image for USB reset paths and test-only handlers")
