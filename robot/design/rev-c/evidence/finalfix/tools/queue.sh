#!/bin/bash
# Final-fix lane: heavy jobs after the simulation chain, one at a time, nice 19.
FF=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/final-fix
PY=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/cadenv/bin/python
export MUJOCO_GL=egl
L=$FF/logs
while ! grep -q CHAIN_DONE $L/sim_chain.txt; do sleep 30; done
echo "queue start $(date -u)"
cd $FF/robot
# protocol: finalfix_protocol.diff on the private tree, regenerate limits.json (firmware reads it)
patch -p1 < $FF/diffs/proto/finalfix_protocol.diff > $L/q_proto_patch.log 2>&1; echo "protocol patch rc $?"
(cd protocol && python3 gen_limits.py > $L/q_gen_limits.log 2>&1; echo "gen_limits rc $?"; tail -1 $L/q_gen_limits.log)
# drawings (sheet 8 quotes safety_limits.stop_button) and the CAD check
(cd cad && nice -n 19 $PY check.py > $L/q_cad_check.log 2>&1; echo "cad check rc $?"; grep -E "PASS|WARN|FAIL" $L/q_cad_check.log | tail -2)
(cd drawings && nice -n 19 $PY make_all.py > $L/q_draw_make.log 2>&1; echo "drawings make rc $?"; nice -n 19 $PY check.py -v > $L/q_draw_check.log 2>&1; echo "drawings check rc $?"; tail -1 $L/q_draw_check.log)
echo "drawings done $(date -u)"
# firmware: finalfix_firmware.diff, host build, ctest
patch -p1 < $FF/diffs/fw/finalfix_firmware.diff > $L/q_fw_patch.log 2>&1; echo "firmware patch rc $?"
B=$FF/fwbuild; rm -rf $B
nice -n 19 cmake -S firmware -B $B -DCMAKE_BUILD_TYPE=Release > $L/q_fw_cmake.log 2>&1; echo "cmake rc $?"
nice -n 19 cmake --build $B -j1 > $L/q_fw_build.log 2>&1; echo "build rc $?"
(cd $B && nice -n 19 ctest -j1 > $L/q_fw_ctest.log 2>&1; echo "ctest rc $?"; grep -E "tests passed|tests failed" $L/q_fw_ctest.log)
echo "firmware done $(date -u)"
# brain and persona on today's official packages (F11)
C=$FF/cur; rm -rf $C; mkdir -p $C
(cd $FF/robot && tar cf - --exclude=sim --exclude=cad --exclude=drawings --exclude=brain --exclude=persona --exclude=__pycache__ --exclude=.pytest_cache . ) | (cd $C && tar xf -)
(cd /home/user/Car/robot && tar cf - --exclude=__pycache__ --exclude=.pytest_cache brain persona) | (cd $C && tar xf -)
(cd $C && patch -p1 < /home/user/Car/robot/design/rev-c/proposals-mind/poses_brain.diff > $L/q_brain_patch.log 2>&1; echo "poses_brain rc $?"; patch -p1 < /home/user/Car/robot/design/rev-c/proposals-mind/expressions.diff >> $L/q_brain_patch.log 2>&1; echo "expressions rc $?")
(cd $C/brain && nice -n 19 python3 -m pytest -q tests -p no:cacheprovider > $L/q_brain_pytest.log 2>&1; echo "brain pytest rc $?"; tail -1 $L/q_brain_pytest.log)
(cd $C/persona && python3 validate_expressions.py > $L/q_persona.log 2>&1; echo "validate rc $?"; python3 check_skills.py >> $L/q_persona.log 2>&1; echo "check_skills rc $?"; nice -n 19 python3 -m pytest -q tests -p no:cacheprovider >> $L/q_persona.log 2>&1; echo "persona pytest rc $?"; tail -1 $L/q_persona.log)
echo "brain/persona done $(date -u)"
bash $FF/mut_fix.sh > $L/mut_fix.txt 2>&1; echo "mutations rc $?"
echo QUEUE_DONE $(date -u)
