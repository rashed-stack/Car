#!/bin/bash
# build and test the firmware in two private trees: A = candidate limits, firmware as is; B = poses patch + private gen_headers
for t in robotA robot; do
  d=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc-mind/poses/$t/firmware
  rm -rf $d/build && mkdir -p $d/build && cd $d/build
  nice -n 19 cmake .. -DCMAKE_BUILD_TYPE=Release > cmake.log 2>&1 && nice -n 19 make -j2 > make.log 2>&1
  echo "$t build rc $?"
  nice -n 19 ctest -E "soak|fuzz" --timeout 600 > ctest.log 2>&1
  echo "$t ctest rc $?"; tail -n 25 ctest.log
done
