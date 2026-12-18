# robot/integration

Integration tests for the brain (`robot/brain`) and the controller firmware (`robot/firmware`), run
against the firmware's host build `risha_mcu_host`. Nothing here runs on hardware.

## One command

```
robot/integration/run_all.sh                # build and every free check, about 25 minutes
robot/integration/run_all.sh --with-model   # also the paid end-to-end runs with the real model
```

What it does:

- builds the host into `$RISHA_WORK/build`
- runs the firmware ctest and the host smoke test
- runs the brain quickstart against the C++ host; it fails on any refused tool or a wrong end pose
- runs the firmware's protocol behaviour scenarios (vectors.json) on the C++ host
- runs the protocol and persona package tests and the brain's unit tests, and checks the brain's
  stated test count against this run (`scripts/doc_counts.py --check`)
- runs the integration tests on the C++ host and again on the virtual controller
- runs the cross-package checks (`tools/cross_check.py`, below)
- checks that `collision_free.json` is the tool output of the stored revision C gap map
  (`tools/make_collision_free.py gapmap.json --check`)
- runs the differential test (82 scenarios)
- times "brain lost" through the whole stack against the spec's budget of 1,400 ms (detection 100 ms +
  sit 1,300 ms): 20 runs standing at the confirmed top speed (180 mm/s), 20 runs in arcs (30 deg/s) and
  spins (50 deg/s), 10 runs tall and not moving (`tools/brain_lost.py --budget`, `--turn`, `--tall`)
- with `--with-model`, the paid runs; that step now fails when any scenario fails

Exit status is 0 when every step passed. Each step runs with `pipefail`. Every pytest step keeps its
whole log in `$WORK/logs/` and prints the short failure summary when it fails. The work folder is
`$RISHA_INTEGRATION_WORK`, else `$RISHA_WORK`, else `~/.cache/risha-integration` (review S22); it is
created with mode 0700 and refused when someone else owns it or others can write to it, because the
tests run the host binary built there. You need cmake, a C++17 compiler and Python 3 with
pytest and pytest-asyncio. The paid runs also need a signed-in Claude Code (the brain's e2e
requirements).

## Layout

| Path | What it is |
|---|---|
| `harness/rig.py` | starts a controller (`cpp` = risha_mcu_host, `py` = the brain's virtual controller over TCP) on a free port; `RawClient`, a protocol client with its own heartbeat and no retries that records every frame |
| `harness/scen.py` | scenario helpers (lease keeper, stand, go) and `summarize()`: state sequence, events, final pose, reaction times |
| `tests/` | pytest, 72 tests (2026-12-16; 48 on 2026-12-04): the brain's real Body, Policy, ToolBox and owner-mode server against the C++ host (`test_brain_on_cpp.py`), the review fixes with planted faults (`test_review_fixes.py`), and every shipped skill clip played through the brain app, one test per clip (`test_skill_clips.py`, review I-7), and the revision C checks (`test_revc_integration.py`: collision_free.json and its tool, both checksums, guest controls, the confirmation question, guest memory, brain_lost). `RISHA_INTEGRATION_CONTROLLER=py` runs them on the virtual controller |
| `diff/scenarios.py`, `diff/scenarios_revb.py`, `diff/scenarios_review.py`, `diff/scenarios_revc.py`, `diff/run_diff.py` | differential test: 82 scenarios (27 for revision B and the rulings I-1 to I-8, 2 for the review: telemetry rates and joint speed caps, 9 for revision C: the Q24 scenarios stall on N1 at the cap, knock at the surface limit, every light pattern, slope mode on and off, cliff stop with back-off, and the wheels refused in TALL, reverse only as a retrace, arc and spin caps, and the wheels commanded during and right after a hip move (wheel hold, start settle; CHECK-MIND M2, M5); times keyed `_tick_ms` are compared within one STATE period, 10 ms, and `_seq` sequences exactly) on both controllers, compared with stated tolerances, plus protocol checks on each side alone (braking, speeding up, caps, joint speed caps R2, telemetry periods S16, each scenario's `checks`); the table of known differences `KNOWN` is empty since 2026-12-04: the Q2 entry (servo_bus_silent motors off, 270 to 330 ms) was removed when the virtual controller took the firmware's sit rule, and the I-11 entry (cliff and depth stimuli, 25 to 35 ms) when it took the firmware's SIM_INPUT timing (review/mind/FIXES-leftovers-brain.md item c) |
| `diff/RESULTS.md`, `diff/results.json`, `diff/last_run.txt` | output of the last full differential run |
| `e2e/run_e2e_cpp.py`, `e2e/run_e2e_revb.py` | paid: the brain app's motion and failure scenarios with the real model, a fresh C++ host per scenario; `run_e2e_revb.py` adds `turn_edge` and `look_outside` |
| `e2e/REPORT.md`, `e2e/transcripts/` | output of the paid run |
| `tools/quickstart_url.py` | the brain quickstart against any controller URL; exit 1 on a refused tool or a wrong end pose |
| `tools/brain_lost.py` | brain lost through the whole stack: last heartbeat to seated with the motors off, N runs; standing at the confirmed top speed by default, `--turn` in arcs at the arc rule's caps and spins at the yaw cap, `--tall` tall and not moving; warns by name (Q21) above the budget (100 + 1,300 = 1,400 ms) and with `--budget` fails above it |
| `tools/gapmap.py`, `tools/make_collision_free.py`, `gapmap.json` | the head gap map measured on the revision C CAD (1188 poses) and the tool that turns it into `collision_free.json`; `--check` fails when the stored file is not the tool's output |
| `tools/cross_check.py` | checks between packages: figures outside the limits checksum (build against limits.json), firmware test counts, head pitch against `collision_free.json`, guest house controls, the spoken confirmation question, guest memory, the shipped clips. FAIL for a mismatch; WARN with the proposal name (Q16, Q19, Q22, Q23, Q26, Q31) for an open design question; guest house controls FAIL when a guest may use a security tool (Q25 is implemented in the brain); shipped clips FAIL when a shipped clip does not play through the app (I-7 is fixed in the brain) |
| `collision_free.json` | the collision-free head pitch H2 of the revision C head, -28 to +29 deg (made by `tools/make_collision_free.py` from `gapmap.json`; used only while the spec's revision is C) |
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
python3 diff/run_diff.py                             # all 82 scenarios
python3 diff/run_diff.py --list                      # scenario names and reflex rows covered
python3 diff/run_diff.py tilt_while_standing --repeat 5
python3 e2e/run_e2e_cpp.py edge                      # paid, one scenario
python3 tools/brain_lost.py --repeat 20 --out /tmp/x.json   # brain-lost timing
python3 tools/brain_lost.py --turn --repeat 20               # the same while turning
python3 tools/cross_check.py --build $RISHA_WORK/build       # cross-package checks
```

The tests find the host binary through `RISHA_MCU_HOST`, which defaults to
`$WORK/build/risha_mcu_host`.

## Notes

- **Real time only.** The brain's heartbeat runs on wall time, so the host must run with
  `--speed 1`.
- **Boot.** The host build stays in BOOT for exactly 300 ms after it starts (PROTOCOL.md 19, I-8).
  Clients retry HELLO every 250 ms, as the brain's Link does.
- **Desk.** The virtual controller simulates the desk itself. Against the C++ host, the e2e runner
  plays the desk into the controller through SIM_INPUT (`SimInputWorld` in
  `brain/e2e/run_e2e.py`).
- **Protocol.** Everything here is protocol 2.1 (design revision C, spec sha256 7c9fa276...). Numbers come
  from the generated `limits.json` and `messages.json`, never typed in; a test that names a revision B figure
  says so in a comment and does not use it.

## Limits of the differential test (review I-5, B25)

Both controllers come from the same `limits.json` and the same protocol text, so a figure that is
wrong in both agrees and passes. The per-side checks (joint speed caps, telemetry periods, braking,
each scenario's `checks`) catch a side that breaks the protocol on its own. Not visible over the
link at all at revision B: R4 stall, the knock torque cap and the lights (proposal Q24 in
`review/mind/SPEC_CHANGES_PROPOSED.md`). Protocol 2.1 adds the SIM_INPUT stalled and stale bits and the host-build
SIM_STATUS message, so `diff/scenarios_revc.py` now compares stall, lights, slope mode, back-off and the knock's
surface limit on both controllers. Still not settable over the link: the reach error of the bill (the "surface
10 mm high" case, SPEC_ISSUES SI-C1); the firmware's ctest covers it.
