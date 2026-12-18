# Post-build check of the spine image (review findings S2 and P-15). Fails the build when the ELF
# contains code that must not be in it:
#  - the pico-sdk USB reset paths (1200-baud reset to BOOTSEL, vendor reset interface): any process
#    on the Pi that can open the port could otherwise reboot the spine into its bootloader and load
#    an image with no limits;
#  - the SIM_INPUT handler (host build only) and, unless DEV_BUILD, the DEV_HIP_MOVE handler and the
#    bench-gated knock (revision C, founder decision 35).
execute_process(COMMAND ${NM} -C ${ELF} OUTPUT_VARIABLE syms RESULT_VARIABLE rc)
if(NOT rc EQUAL 0)
  message(FATAL_ERROR "check_image: ${NM} failed on ${ELF}")
endif()
set(bad "")
foreach(pat resetd_ rom_reset_usb_boot tud_cdc_line_coding_cb "unpack\\([^\n]*SimInput" "Controller::start_dev_hip"
           "Controller::start_knock")
  if((pat STREQUAL "Controller::start_dev_hip" OR pat STREQUAL "Controller::start_knock") AND DEV_BUILD)
    continue()
  endif()
  string(REGEX MATCHALL "[^\n]*${pat}[^\n]*" hits "${syms}")
  if(hits)
    list(APPEND bad ${hits})
  endif()
endforeach()
if(bad)
  string(REPLACE ";" "\n  " shown "${bad}")
  message(FATAL_ERROR "check_image: forbidden code in the spine image:\n  ${shown}")
endif()
message(STATUS "check_image: no USB reset path, no test-only handler")
