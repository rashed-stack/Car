#!/usr/bin/env bash
# One command for the whole integration check of the brain and the controller firmware.
# Nothing here runs on hardware: the controller is the C++ host build (risha_mcu_host) with its
# simulated plant, and the virtual controller of the brain package.
#
#   robot/integration/run_all.sh                 # build, all free checks (about 20 minutes)
#   robot/integration/run_all.sh --with-model    # also the paid end-to-end runs with the real model
#
# Build output and logs go to $RISHA_WORK (default: ~/.cache/risha-integration, created mode 0700 and
# refused if another user owns it or can write it; review S22). Exit status: 0 when every step passed.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROBOT="$(cd "$HERE/.." && pwd)"
WORK="${RISHA_WORK:-${XDG_CACHE_HOME:-$HOME/.cache}/risha-integration}"
mkdir -p -m 700 "$WORK" || exit 2
if [ "$(stat -c %u "$WORK")" != "$(id -u)" ] || [ $(( 0$(stat -c %a "$WORK") & 022 )) -ne 0 ]; then
  echo "refusing $WORK: it must be a folder of your own that no one else can write (chmod 700, or set RISHA_WORK)"
  exit 2
fi
export RISHA_WORK="$WORK"
export RISHA_MCU_HOST="$WORK/build/risha_mcu_host"
WITH_MODEL=0
for a in "$@"; do
  case "$a" in
    --with-model) WITH_MODEL=1 ;;
    -h|--help) sed -n 2,10p "$0"; exit 0 ;;
    *) echo "unknown option $a"; exit 2 ;;
  esac
done
mkdir -p -m 700 "$WORK/logs"
echo "work folder $WORK; load $(uptime | sed 's/.*load average: //')"
FAILED=()
step() {   # step NAME COMMAND...
  local name="$1"; shift
  echo; echo "=== $name"
  if "$@"; then echo "=== $name: passed"; else echo "=== $name: FAILED"; FAILED+=("$name"); fi
}
# pytest output: the summary line, and for a failure the whole short report (review I-14: tail -2 hid
# the assertion text of a failure that could not be reproduced afterwards). The full log stays in logs/.
pyt() {    # pyt LOGNAME DIR [ENV=VAL ...] -- pytest args
  local log="$WORK/logs/$1.log" dir="$2"; shift 2
  local envs=()
  while [ $# -gt 0 ] && [ "$1" != "--" ]; do envs+=("$1"); shift; done
  shift
  ( cd "$dir" && env "${envs[@]}" python3 -m pytest -q -rfE -p no:cacheprovider "$@" > "$log" 2>&1 ); local rc=$?
  if [ $rc -eq 0 ]; then tail -1 "$log"; else sed -n '/short test summary/,$p' "$log" | tail -40; grep -n -m 20 -e '^E ' "$log"; fi
  return $rc
}

step "build firmware host (cmake)" bash -o pipefail -c "cmake -S '$ROBOT/firmware' -B '$WORK/build' -DCMAKE_BUILD_TYPE=Release > '$WORK/cmake.log' && cmake --build '$WORK/build' -j4 > '$WORK/make.log' && ls -l '$RISHA_MCU_HOST'"
step "firmware unit tests (ctest)" bash -o pipefail -c "cd '$WORK/build' && ctest 2>&1 | tee '$WORK/logs/ctest.log' | tail -3"

smoke() {
  local port=27199 rc
  "$RISHA_MCU_HOST" --port $port > "$WORK/logs/smoke-host.log" 2>&1 &
  local pid=$!
  sleep 0.5
  python3 "$ROBOT/firmware/tools/host_smoke.py" --port $port; rc=$?
  kill $pid 2>/dev/null; wait $pid 2>/dev/null
  return $rc
}
step "firmware host smoke test" smoke

quickstart() {
  local port=27198 rc
  "$RISHA_MCU_HOST" --port $port > "$WORK/logs/quickstart-host.log" 2>&1 &
  local pid=$!
  sleep 0.5
  python3 "$HERE/tools/quickstart_url.py" "tcp://127.0.0.1:$port"; rc=$?
  kill $pid 2>/dev/null; wait $pid 2>/dev/null
  return $rc
}
step "brain quickstart against the C++ host (exit 1 on any refused tool or wrong pose)" quickstart

step "protocol behaviour scenarios on the C++ host (vectors.json, every scenario)" bash -o pipefail -c "python3 '$ROBOT/firmware/tools/run_scenarios.py' --host '$RISHA_MCU_HOST' --port 27300 2>&1 | tail -3"
step "protocol package tests" pyt protocol "$ROBOT/protocol" -- tests
step "persona package tests" pyt persona "$ROBOT/persona" -- tests
step "brain unit tests" pyt brain "$ROBOT/brain" -- tests
step "brain test count in README/VERIFICATION matches this run (review I-11)" python3 "$ROBOT/brain/scripts/doc_counts.py" --log "$WORK/logs/brain.log" --check
step "integration tests (brain on the C++ host)" pyt integration-cpp "$HERE" --
step "integration tests (same tests on the virtual controller)" pyt integration-py "$HERE" RISHA_INTEGRATION_CONTROLLER=py --
step "collision_free.json is the tool output of the stored revision C gap map" python3 "$HERE/tools/make_collision_free.py" "$HERE/gapmap.json" --check
step "cross-package checks (both checksums, head pitch, expressions, guest controls, confirm question, guest memory)" python3 "$HERE/tools/cross_check.py" --build "$WORK/build"
step "differential test, virtual vs C++ controller (all scenarios)" bash -o pipefail -c "cd '$HERE' && python3 diff/run_diff.py --out '$WORK/diff' > '$WORK/diff_latest.txt' 2>&1; rc=\$?; grep -v -e '^    -' -e 'socket.send' '$WORK/diff_latest.txt' | tail -90; exit \$rc"
step "brain-lost timing through the whole stack, driving standing at the confirmed top speed (20 repeats, each under the spec budget of 1400 ms; Q21)" bash -o pipefail -c "cd '$HERE' && python3 tools/brain_lost.py --repeat 20 --budget --out '$WORK/brain_lost.json' 2>&1 | grep -v -e 'link failure' -e 'sent around the gate' | tail -7"
step "brain-lost timing through the whole stack, arcs and spins at the revision C caps (20 repeats, under 1400 ms; review P-03)" bash -o pipefail -c "cd '$HERE' && python3 tools/brain_lost.py --repeat 20 --turn --budget --out '$WORK/brain_lost_turn.json' 2>&1 | grep -v -e 'link failure' -e 'sent around the gate' | tail -8"
step "brain-lost timing through the whole stack, tall and not moving (10 repeats, under 1400 ms)" bash -o pipefail -c "cd '$HERE' && python3 tools/brain_lost.py --repeat 10 --tall --budget --out '$WORK/brain_lost_tall.json' 2>&1 | grep -v -e 'link failure' -e 'sent around the gate' | tail -7"

if [ "$WITH_MODEL" = 1 ]; then
  step "PAID: brain app end-to-end with the real model on the C++ host" bash -o pipefail -c "cd '$HERE' && python3 e2e/run_e2e_cpp.py"
else
  echo; echo "=== paid end-to-end runs with the real model: skipped (pass --with-model)"
fi

echo
if [ ${#FAILED[@]} -eq 0 ]; then echo "ALL PASSED"; exit 0; fi
echo "FAILED: ${FAILED[*]}"; exit 1
