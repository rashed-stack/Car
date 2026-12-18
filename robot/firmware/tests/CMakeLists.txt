# Each test source is one executable; every TEST(name) in it becomes its own ctest entry.
add_library(risha_harness STATIC harness.cpp test_main.cpp)
target_link_libraries(risha_harness PUBLIC risha_sim)
target_compile_options(risha_harness PRIVATE -Wall -Wextra -Werror)

set(TEST_SOURCES test_vectors.cpp test_link.cpp test_safety.cpp test_motion.cpp test_state_machine.cpp
                 test_fuzz.cpp test_soak.cpp test_revb.cpp test_integration.cpp
                 test_fixes.cpp test_revc.cpp)
foreach(src ${TEST_SOURCES})
  get_filename_component(exe ${src} NAME_WE)
  add_executable(${exe} ${src})
  target_link_libraries(${exe} risha_harness)
  target_compile_options(${exe} PRIVATE -Wall -Wextra -Werror)
  file(STRINGS ${src} lines REGEX "^TEST\\(")
  foreach(line ${lines})
    string(REGEX REPLACE "^TEST\\(([A-Za-z0-9_]+)\\).*" "\\1" name "${line}")
    add_test(NAME ${exe}.${name} COMMAND ${exe} ${name})
    if(exe STREQUAL "test_soak" OR exe STREQUAL "test_fuzz")
      set_tests_properties(${exe}.${name} PROPERTIES TIMEOUT 3000)
    endif()
  endforeach()
endforeach()
