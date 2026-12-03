# robot/integration

Integration tests for the brain (`robot/brain`) and the controller firmware (`robot/firmware`), run
against the firmware's host build `risha_mcu_host`. Nothing here runs on hardware.

## One command

```
robot/integration/run_all.sh                # build and every free check, about 15 minutes
robot/integration/run_all.sh --with-model   # also the paid end-to-end runs with the real model
```

What it does:

- builds the host into `$RISHA_WORK/build`
- runs the firmware ctest and the host smoke test
- runs the brain quickstart against the C++ host
- runs the brain's unit tests
- runs the firmware's protocol behaviour scenarios (vectors.json) on the C++ host
- runs the integration tests on the C++ host and again on the virtual controller
- runs the differential test (71 scenarios)
- times "brain lost" through the whole stack, 20 runs from TALL at top speed (`tools/brain_lost.py`)

Exit status is 0 when every step passed. Each step runs with `pipefail`, so a failing test is not
hidden by the `tail` that shortens its output. `$RISHA_WORK` defaults to the scratch directory named at
the top of the script, outside the repository. You need cmake, a C++17 compiler and Python 3 with
pytest and pytest-asyncio. The paid runs also need a signed-in Claude Code (the brain's e2e
requirements).

## Layout

| Path | What it is |
|---|---|
| `harness/rig.py` | starts a controller (`cpp` = risha_mcu_host, `py` = the brain's virtual controller over TCP) on a free port; `RawClient`, a protocol client with its own heartbeat and no retries that records every frame |
| `harness/scen.py` | scenario helpers (lease keeper, stand, go) and `summarize()`: state sequence, events, final pose, reaction times |
| `tests/` | pytest: the brain's real Body, Policy and ToolBox against the C++ host (20 tests). `RISHA_INTEGRATION_CONTROLLER=py` runs them on the virtual controller |
| `diff/scenarios.py`, `diff/scenarios_revb.py`, `diff/run_diff.py` | differential test: 71 scenarios (27 for revision B and the rulings I-1 to I-8) on both controllers, compared with stated tolerances, plus protocol checks (braking, speeding up, caps, each scenario's `checks`) on each side; the table of known differences `KNOWN` holds only I-11 |
| `diff/RESULTS.md`, `diff/results.json`, `diff/last_run.txt` | output of the last full differential run |
| `e2e/run_e2e_cpp.py`, `e2e/run_e2e_revb.py` | paid: the brain app's motion and failure scenarios with the real model, a fresh C++ host per scenario; `run_e2e_revb.py` adds `turn_edge` and `look_outside` |
| `e2e/REPORT.md`, `e2e/transcripts/` | output of the paid run |
| `tools/quickstart_url.py` | the brain quickstart against any controller URL |
| `tools/brain_lost.py` | brain lost through the whole stack: last heartbeat to seated with the motors off, N runs |
| `REPORT.md` | results, per-scenario table, every difference and fix |
| `PROTOCOL_ISSUES.md` | protocol questions: I-1 to I-8 (decided by PROTOCOL.md section 19), I-9 to I-11 (new, open) |
| `SPEC_ISSUES.md` | spec questions and the reading taken (revision B) |
| `VERIFICATION.md` | exact commands and their output |
| `PROGRESS.md`, `PROGRESS_REVB.md` | work logs for resuming an interrupted run (revision A, revision B) |

## Running parts

```
cd robot/integration
python3 -m pytest                                    # integration tests on the C++ host
RISHA_INTEGRATION_CONTROLLER=py python3 -m pytest    # the same tests on the virtual controller
python3 diff/run_diff.py                             # all 71 scenarios
python3 diff/run_diff.py --list                      # scenario names and reflex rows covered
python3 diff/run_diff.py tilt_while_standing --repeat 5
python3 e2e/run_e2e_cpp.py edge                      # paid, one scenario
python3 tools/brain_lost.py --repeat 20 --out /tmp/x.json   # brain-lost timing
```

The tests find the host binary through `RISHA_MCU_HOST`, which defaults to
`$RISHA_WORK/build/risha_mcu_host`.

## Notes

- **Real time only.** The brain's heartbeat runs on wall time, so the host must run with
  `--speed 1`.
- **Boot.** The host build stays in BOOT for exactly 300 ms after it starts (PROTOCOL.md 19, I-8).
  Clients retry HELLO every 250 ms, as the brain's Link does.
- **Desk.** The virtual controller simulates the desk itself. Against the C++ host, the e2e runner
  plays the desk into the controller through SIM_INPUT (`SimInputWorld` in
  `brain/e2e/run_e2e.py`).
- **Protocol.** Everything here is protocol 2.0 (design revision B). Numbers come from the generated
  `limits.json` and `messages.json`, never typed in.
