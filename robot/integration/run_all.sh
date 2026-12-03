#!/usr/bin/env bash
# One command for the whole integration check of the brain and the controller firmware.
# Nothing here runs on hardware: the controller is the C++ host build (risha_mcu_host) with its
# simulated plant, and the virtual controller of the brain package.
#
#   robot/integration/run_all.sh                 # build, all free checks (about 15 minutes)
#   robot/integration/run_all.sh --with-model    # also the paid end-to-end runs with the real model
#
# Build output and logs go to $RISHA_WORK (default: a scratch directory outside the repository).
# Exit status: 0 when every step passed.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROBOT="$(cd "$HERE/.." && pwd)"
WORK="${RISHA_WORK:-/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/apply-work/integration}"
export RISHA_WORK="$WORK"
export RISHA_MCU_HOST="$WORK/build/risha_mcu_host"
WITH_MODEL=0
for a in "$@"; do
  case "$a" in
    --with-model) WITH_MODEL=1 ;;
    -h|--help) sed -n 2,11p "$0"; exit 0 ;;
    *) echo "unknown option $a"; exit 2 ;;
  esac
done
mkdir -p "$WORK/logs"
FAILED=()
step() {   # step NAME COMMAND...
  local name="$1"; shift
  echo; echo "=== $name"
  if "$@"; then echo "=== $name: passed"; else echo "=== $name: FAILED"; FAILED+=("$name"); fi
}

step "build firmware host (cmake)" bash -o pipefail -c "cmake -S '$ROBOT/firmware' -B '$WORK/build' > '$WORK/cmake.log' && cmake --build '$WORK/build' -j4 > '$WORK/make.log' && ls -l '$RISHA_MCU_HOST'"
step "firmware unit tests (ctest)" bash -o pipefail -c "cd '$WORK/build' && ctest 2>&1 | tail -3"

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
step "brain quickstart against the C++ host" quickstart

step "protocol behaviour scenarios on the C++ host (vectors.json, 21)" bash -o pipefail -c "python3 '$ROBOT/firmware/tools/run_scenarios.py' --host '$RISHA_MCU_HOST' --port 27300 2>&1 | tail -3"
step "brain unit tests" bash -o pipefail -c "cd '$ROBOT/brain' && python3 -m pytest -q -p no:cacheprovider 2>&1 | tail -2"
step "integration tests (brain on the C++ host)" bash -o pipefail -c "cd '$HERE' && python3 -m pytest -q -p no:cacheprovider 2>&1 | tail -2"
step "integration tests (same tests on the virtual controller)" bash -o pipefail -c "cd '$HERE' && RISHA_INTEGRATION_CONTROLLER=py python3 -m pytest -q -p no:cacheprovider 2>&1 | tail -2"
step "differential test, virtual vs C++ controller (71 scenarios)" bash -o pipefail -c "cd '$HERE' && python3 diff/run_diff.py > '$WORK/diff_latest.txt' 2>&1; rc=\$?; grep -v -e '^    -' -e 'socket.send' '$WORK/diff_latest.txt' | tail -75; exit \$rc"
step "brain-lost timing through the whole stack (20 repeats)" bash -o pipefail -c "cd '$HERE' && python3 tools/brain_lost.py --repeat 20 --out '$WORK/brain_lost.json' 2>&1 | grep -v 'link failure' | tail -6"

if [ "$WITH_MODEL" = 1 ]; then
  step "PAID: brain app end-to-end with the real model on the C++ host" bash -o pipefail -c "cd '$HERE' && python3 e2e/run_e2e_cpp.py"
else
  echo; echo "=== paid end-to-end runs with the real model: skipped (pass --with-model)"
fi

echo
if [ ${#FAILED[@]} -eq 0 ]; then echo "ALL PASSED"; exit 0; fi
echo "FAILED: ${FAILED[*]}"; exit 1
