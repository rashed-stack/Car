# robot/integration

Integration tests for the brain (`robot/brain`) and the controller firmware (`robot/firmware`), run
against the firmware's host build `risha_mcu_host`. Nothing here runs on hardware.

## One command

```
robot/integration/run_all.sh                # build and every free check, about 8 minutes
robot/integration/run_all.sh --with-model   # also the paid end-to-end runs with the real model
```

What it does:

- builds the host into `$RISHA_WORK/build`
- runs the firmware ctest and the host smoke test
- runs the brain quickstart against the C++ host
- runs the brain's unit tests
- runs the integration tests on the C++ host and again on the virtual controller
- runs the differential test

Exit status is 0 when every step passed. `$RISHA_WORK` defaults to the scratch directory named at
the top of the script, outside the repository. You need cmake, a C++17 compiler and Python 3 with
pytest and pytest-asyncio. The paid runs also need a signed-in Claude Code (the brain's e2e
requirements).

## Layout

| Path | What it is |
|---|---|
| `harness/rig.py` | starts a controller (`cpp` = risha_mcu_host, `py` = the brain's virtual controller over TCP) on a free port; `RawClient`, a protocol client with its own heartbeat and no retries that records every frame |
| `harness/scen.py` | scenario helpers (lease keeper, stand, go) and `summarize()`: state sequence, events, final pose, reaction times |
| `tests/` | pytest: the brain's real Body, Policy and ToolBox against the C++ host (20 tests). `RISHA_INTEGRATION_CONTROLLER=py` runs them on the virtual controller |
| `diff/scenarios.py`, `diff/run_diff.py` | differential test: 44 scenarios on both controllers, compared with stated tolerances; known differences tagged (table `KNOWN`) |
| `diff/RESULTS.md`, `diff/results.json`, `diff/last_run.txt` | output of the last full differential run |
| `e2e/run_e2e_cpp.py` | paid: the brain app's motion and failure scenarios with the real model, a fresh C++ host per scenario |
| `e2e/REPORT.md`, `e2e/transcripts/` | output of the paid run |
| `tools/quickstart_url.py` | the brain quickstart against any controller URL |
| `REPORT.md` | results, per-scenario table, every difference and fix |
| `PROTOCOL_ISSUES.md` | protocol ambiguities found (I-1 to I-8) |
| `VERIFICATION.md` | exact commands and their output |
| `PROGRESS.md` | work log for resuming an interrupted run |

## Running parts

```
cd robot/integration
python3 -m pytest                                    # integration tests on the C++ host
RISHA_INTEGRATION_CONTROLLER=py python3 -m pytest    # the same tests on the virtual controller
python3 diff/run_diff.py                             # all 44 scenarios
python3 diff/run_diff.py --list                      # scenario names and reflex rows covered
python3 diff/run_diff.py tilt_while_standing --repeat 5
python3 e2e/run_e2e_cpp.py edge                      # paid, one scenario
```

The tests find the host binary through `RISHA_MCU_HOST`, which defaults to
`$RISHA_WORK/build/risha_mcu_host`.

## Notes

- **Real time only.** The brain's heartbeat runs on wall time, so the host must run with
  `--speed 1`.
- **Boot.** The C++ host is in BOOT for about 275 ms after it starts. Clients must retry HELLO,
  as the brain's Link does.
- **Desk.** The virtual controller simulates the desk itself. Against the C++ host, the e2e runner
  plays the desk into the controller through SIM_INPUT (`SimInputWorld` in
  `brain/e2e/run_e2e.py`).
