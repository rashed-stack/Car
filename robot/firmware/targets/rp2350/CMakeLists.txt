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
  DEPENDS ${FW}/tools/gen_headers.py ${PROTOCOL_DIR}/messages.json ${PROTOCOL_DIR}/limits.json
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
pico_add_extra_outputs(risha_spine)
