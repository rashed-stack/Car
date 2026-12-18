cmake_minimum_required(VERSION 3.16)
project(risha_spine CXX)

# Host build of the Risha spine firmware: core library, simulated hardware, risha_mcu_host and tests.
# The RP2350 target has its own CMakeLists.txt in targets/rp2350/.

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE RelWithDebInfo)
endif()

option(RISHA_SANITIZE "Build everything with AddressSanitizer and UndefinedBehaviorSanitizer" ON)

set(RISHA_PROTOCOL_DIR ${CMAKE_CURRENT_SOURCE_DIR}/../protocol CACHE PATH "protocol package")
set(RISHA_SPEC ${CMAKE_CURRENT_SOURCE_DIR}/../design/spec.json)
set(GEN_DIR ${CMAKE_CURRENT_BINARY_DIR}/gen)
find_package(Python3 REQUIRED COMPONENTS Interpreter)

# Generated headers: the firmware cannot drift from messages.json / limits.json.
set(GEN_OUT ${GEN_DIR}/risha_gen/msgs.h ${GEN_DIR}/risha_gen/msgs.cpp ${GEN_DIR}/risha_gen/limits.h
            ${GEN_DIR}/risha_gen/vectors.inc)
add_custom_command(
  OUTPUT ${GEN_OUT}
  COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tools/gen_headers.py
          --protocol ${RISHA_PROTOCOL_DIR} --out ${GEN_DIR}
  DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/tools/gen_headers.py ${RISHA_PROTOCOL_DIR}/messages.json
          ${RISHA_PROTOCOL_DIR}/limits.json ${RISHA_PROTOCOL_DIR}/vectors.json ${RISHA_SPEC}
  COMMENT "Generating message and limit headers from the protocol package")
add_custom_target(risha_gen DEPENDS ${GEN_OUT})

set(CORE_FLAGS -Wall -Wextra -Werror -Wshadow -fno-exceptions -fno-rtti)
if(RISHA_SANITIZE)
  add_compile_options(-fsanitize=address,undefined -fno-sanitize-recover=all -fno-sanitize=vptr -fno-omit-frame-pointer)
  # vptr checks need RTTI, which the core is built without.
  add_link_options(-fsanitize=address,undefined)
endif()

add_library(risha_core STATIC
  core/src/codec.cpp core/src/controller.cpp core/src/safety.cpp core/src/motion.cpp
  ${GEN_DIR}/risha_gen/msgs.cpp)
add_dependencies(risha_core risha_gen)
target_include_directories(risha_core PUBLIC core/include ${GEN_DIR})
target_compile_options(risha_core PRIVATE ${CORE_FLAGS})
# P-15: the host build carries the test-only handlers (SIM_INPUT, DEV_HIP_MOVE); the chip build does not.
# Revision C: the host build also carries the bench-gated knock (founder decision 35), so its tests run here;
# the chip build compiles it only into development images (targets/rp2350).
target_compile_definitions(risha_core PUBLIC RISHA_WITH_KNOCK=1)
target_compile_definitions(risha_core PRIVATE RISHA_WITH_SIM_INPUT=1 RISHA_WITH_DEV_HIP=1)

add_library(risha_sim STATIC hal_sim/sim_hal.cpp)
target_include_directories(risha_sim PUBLIC hal_sim)
target_link_libraries(risha_sim PUBLIC risha_core)
target_compile_options(risha_sim PRIVATE ${CORE_FLAGS})

add_executable(risha_mcu_host host/main.cpp)
find_package(Threads REQUIRED)
target_link_libraries(risha_mcu_host risha_sim Threads::Threads)   # the reader thread (review I-14)
target_compile_options(risha_mcu_host PRIVATE -Wall -Wextra -Werror)

enable_testing()
add_subdirectory(tests)

# Revision C (re-check G4): gen_headers.py must stop the build when limits.json disagrees with design/spec.json.
# Each case changes one figure in a scratch copy of the protocol package (never the real one).
foreach(case unchanged h2_3300 edge_to_brake_70 single_gap_15)
  add_test(NAME gen_headers_negative.${case}
           COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/tools/gen_headers_negative.py
                   --protocol ${RISHA_PROTOCOL_DIR} --work ${CMAKE_CURRENT_BINARY_DIR} --case ${case})
endforeach()
