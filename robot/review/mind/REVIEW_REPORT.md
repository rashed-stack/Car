# Mind packages: independent re-check after the review fixes

Date: 2026-12-04, 06:18 to 07:05 UTC. Reviewer: an independent re-check; I wrote neither the packages
nor the fixes. Work copy: `scratchpad/review-mind/final/robot` (a fresh tar copy of `robot`, without
`robot/cad`, which none of these packages read). Builds and work folders were made only in the
scratch folder. Nothing in `robot/design`, `cad`, `drawings`, `sim` or `docs` was touched; nothing
was committed. Progress log: `PROGRESS-recheck.md`. Real-model spend in this task: **USD 0.0043**
(four paid scenario runs, limit USD 0.50).

## In short, for the founder

- **Everything that can run on this PC passes.** I rebuilt every package from clean and ran every
  test set: protocol 258 tests, safety chip 149, brain 618, persona 35, integration 44 on each of the
  two controllers, and the full integration script ended "ALL PASSED".
- **No test was removed or loosened.** Every test that existed before the fixes is still there.
  Test counts went up (chip 111 to 149, brain 510 to 618, integration 20 to 44). Three checks were
  made stricter.
- **The fixes are real.** For five fixes I put the old behaviour back in a scratch copy, and each
  time the new tests caught it. Example: with the old "stop" code, the robot drove 301 mm after
  someone said "Stop!"; the test failed, as it should.
- **The safety chip can no longer be reflashed from the robot's computer.** I built the chip image
  myself; it contains none of the USB reset code.
- **Of 80 findings: 57 are fixed (some leave a figure to the spec owners), 10 are partly fixed (the
  rest waits on a decision), 9 are passed to the spec owners as proposals, and 4 are not fixed.**
  Not fixed: guests can still use door locks and the alarm through house controls (B07 and S4; 7 of
  7 such tools allowed in my check), the two dance moves shipped with skills still cannot be played
  (I-7), and one test that failed once under load was never reproduced, so its cause is unknown (I-14).
- **Things to watch.** (1) The two controllers now disagree in one situation: when the servo bus goes
  silent, the real chip code switches the motors off 300 ms later than the simulated one (1,090 ms
  against 790 ms). It is recorded, not fixed. (2) If the brain dies while the robot spins at full
  speed, it sits within 1,454 ms; the limit is 1,500 ms, so only 46 ms to spare. (3) In one of three
  paid "Stop!" runs the brain's heartbeat gap reached 101 ms (the rule is under 80 ms) and the chip
  reported the link lost; the scenario still passed.
- **Not checked anywhere: real hardware.** Every number here comes from the PC simulation.

## What I ran (all in this session)

| Check | Command (short) | Result | Load (uptime) |
|---|---|---|---|
| Protocol generators | `gen_limits.py --check`, `gen_messages.py --check`, `gen_vectors.py --check` | all "up to date", exit 0 | 1.0 |
| Protocol tests | `pytest tests` | 258 passed | 1.0 |
| Chip code, fast build | cmake Release, `ctest -j2` | 149 of 149 | 1.5 |
| Chip code, memory-error detectors | cmake Debug (`-fsanitize=address,undefined`, `-fno-sanitize-recover=all`), `ctest -j2` | 149 of 149, 0 detector reports | 1.8 |
| Fuzz, both builds (nice) | `ctest -R fuzz` | 3 of 3; valid-CRC fuzz: 1,000,000 frames, 0 verdicts differing from PROTOCOL.md 3.5 | 2.0 |
| Soak, both builds (nice) | `ctest -R soak` | pass; tick mean 1.41 us (Release), 8.61 us (detectors) | 2.0 |
| Protocol scenarios over TCP | `run_scenarios.py --repeat 3`, 4 times | run 1: 62 of 63 (load 2.0); runs 2 to 4: 63 of 63 each | 2.0, 1.0, 1.1, 1.1 |
| Host smoke test | `host_smoke.py` against a started host | passed | 1.2 |
| Chip figures in VERIFICATION.md | `make_figures.py --check` | "figures match; ctest passed" | 1.2 |
| Chip image for the RP2350 | pico SDK build | builds; image check "no USB reset path, no test-only handler"; `nm`: 0 reset, DEV or SIM_INPUT symbols; 109,044 B | 0.4 |
| Brain tests | `pytest tests` | 618 passed in 112.6 s | 1.4 |
| Persona checks | `validate_expressions.py`, `check_skills.py`, `evals/run.py --validate`, `--selftest`, `run_r7b.py --check`, `pytest` | all PASS (12 named Q19 warnings); 35 passed | 1.2 |
| Integration, all free steps | `RISHA_WORK=... run_all.sh` | ALL PASSED, exit 0 (06:35 to 06:59) | 0.6 to 2.0 |
| ...inside it: differential test | `diff/run_diff.py` | 72 of 73 agree, 1 known (servo_bus_silent, Q2), 0 unexplained | |
| ...brain lost, straight, 20 runs | `brain_lost.py` | max 1,409.0 ms, margin 91 ms | |
| ...brain lost, turning, 20 runs | `brain_lost.py --turn` | max 1,453.9 ms, margin 46 ms, Q21 warning | |
| ...cross-package checks | `cross_check.py` | 8 pass, 7 named warnings, 0 fail | |
| Paid, C++ host | `run_e2e_cpp.py stop look_outside`, then `stop` twice | 4 of 4 passed; USD 0.0020 + 0.0009 + 0.0007 + 0.0006 | 0.8, 0.5, 0.4 |

The one scenario failure (run 1) is a timing case at load 2.0; I repeated the full set three more
times (189 of 189 runs passed). I did not capture its name: my first run printed only the summary.

## Undoing five fixes (does the new test fail?)

| Fix | What I undid in a scratch copy | Result |
|---|---|---|
| P-01 (blocker) | tick time fixed at 5 ms again, late-loop fault off | 4 of 4 `fix_p01_*` fail: sit finished at 1,620 / 1,841 / 2,490 ms at 6 / 7 / 10 ms ticks, never at 15 ms (limit 1,500) |
| B01 (blocker) | no cancel on stop, no motion block in the worker's hook, worker given all body tools | 3 of 3 `test_b01_*` fail: "moved 301 mm after 'Stop!'" |
| B09 | the old yes/no parser | 2 of 13 `test_b09_*` fail ("Allow?" and a long hedge heard as yes) |
| I-9 | envelope check in `validate_expressions.py` switched off | 3 of 5 `test_i9_*` fail (the 2 others test separate rules) |
| I-2 | `run_e2e_revb.main()` returns 0 again | 2 of 4 `test_i2_*` fail (the 2 others are "all passing gives 0" controls) |

Each copy was restored and checked identical; the tests then passed.

## Per finding (80)

Status words: **fixed** (my run shows it), **partly** (part fixed, the rest carried to a named
proposal), **proposal** (carried to a named proposal in `SPEC_CHANGES_PROPOSED.md`), **not fixed**.
"Tests pass" means the named tests passed in my full run above; where I only read code, I say so.

| ID | Status | Evidence (this session) |
|---|---|---|
| P-01 | fixed | `fix_p01_*` pass; undo makes 4 of 4 fail. Chip loop time still unmeasured (hardware) |
| P-02 | fixed (Q2 for the deadline) | `fix_p02_*` pass. Simulated controller not updated: differential `servo_bus_silent` now "known: Q2" |
| P-03 | proposal Q21 | turning 20 runs: max 1,453.9 ms, lower bound 1,433.8 ms > 1,383 ms budget |
| P-04 | fixed (Q3 figures) | `fix_p04_*` pass. 50 mm/s / 200 ms thresholds need real hub motors |
| P-05 | fixed in code, needs hardware (Q11) | `fix_p05_*` pass; chip image builds with `#error` guards; real USB stack not run |
| P-06 | fixed | 3 `fix_p06_*` pass. I did not re-run the builder's mutation set |
| P-07 | fixed (Q5) | 4 `fix_p07_*` pass |
| P-08 | fixed | 16 new tests pass. Builder's 23-of-23 mutation claim not re-run by me |
| P-09 | partly (Q22) | `cross_check limits_outside_crc` PASS on my build and warns: checksum covers reflex 0/12, link 0/16, poses 0/37, bodies 0/9 |
| P-10 | proposal Q23, Q16 | cross_check WARN: preen -28 deg, knock 32 deg, limits H2 -28..33 |
| P-11 | fixed (Q7) | `fix_p11_*` pass |
| P-12 | fixed | `make_figures.py --check`: match; 149 in README, VERIFICATION (`cross_check ctest_count` PASS) |
| P-13 | fixed (Q6) | `fix_p13_*` pass |
| P-14 | partly (Q4, Q9) | `fix_p14_*` pass; depth cross-check not added; brown-out only compiled |
| P-15 | fixed | my chip image: 0 `start_dev_hip`/SimInput symbols; image check passes |
| P-16 | fixed | chip CMake DEPENDS lists `design/spec.json` and `vectors.json` (read, not exercised) |
| P-17 | fixed | `fix_p17_*` pass; builder reports 2 single-layer survivors (not re-run) |
| P-18 | proposal Q8 | option exists, default still normally-open; needs a wiring change |
| P-19 | fixed | my fuzz: 1,000,000 valid-CRC frames, 247,740 accepted, 0 wrong verdicts |
| B01 | fixed | undo: 3 of 3 fail, robot moved 301 mm after "Stop!" |
| B02 | fixed | 7 `test_b02_*` pass |
| B03 | fixed | 2 `test_b03_*` pass |
| B04 | fixed | 2 `test_b04_*` pass (spend kept on disk) |
| B05 | fixed (no phone push) | 2 `test_b05_*` pass |
| B06 | fixed | owner probe: `sendEmail`, `postMessage`, `removeFile` ask; `create_payment_intent`, `createOrder`, `transferFunds`, `pay` refused |
| B07 | not fixed in the brain; proposal Q25 | guest probe: `unlock_front_door`, `alarm_disarm` allowed (rule guest_ability); cross_check: 7 of 7 security tools allowed |
| B08 | fixed | `test_b08_*` pass; forget is asked (probe: ask) |
| B09 | fixed | undo: 2 of 13 fail |
| B10 | fixed | `test_b10_*` pass |
| B11 | fixed | `test_b11_*` pass |
| B12 | fixed (Q18) | owner-mode tests pass; integration S1 test passes on both controllers. No `bodyd` yet |
| B13 | fixed | viewer tests pass (token, origin) |
| B14 | partly (Q19, Q16) | brain clamps H2 -20..22.5 (cross_check PASS; paid run: head stopped at 22 deg). Persona file still 12 frames at -25/-28; spine knock 32 deg |
| B15 | fixed | `test_b15_*` pass |
| B16 | fixed | 2 `test_fix_e2e_checks` pass; I did not re-run the paid photo and guest scenarios |
| B17 | fixed (Q15) | `test_b17_*` pass |
| B18 | fixed | `test_b18_*` pass |
| B19 | fixed (Q13) | `test_b19_*` pass |
| B20 | fixed | `test_b20_*` pass |
| B21 | fixed | 2 `test_b21_*` pass |
| B22 | fixed | `doc_counts.py --check` passed in run_all (618) |
| B23 | fixed | `test_b23_*` pass |
| B24 | proposal Q14 | behaviour unchanged; logged at start (seen in my paid runs) |
| B25 | partly (Q24) | joint speed and end-pose comparison in the differential test; lights cannot be read back |
| I-1 | partly (Q19, Q16, Q23) | look_outside paid run: H2 never outside the range; persona and spine poses still outside |
| I-2 | fixed | undo: 2 of 4 fail |
| I-3 | partly | `test_i3_*` pass (eval prompt equals product prompt). Held-out set not re-run on it; 67 % still measured on the old prompt |
| I-4 | partly | report estimates cut-off turns; brain spend meter still adds cost only on completed results (`session.py` lines 997, 1158) |
| I-5 | partly (Q24) | telemetry-rate scenario agrees; stall and knock torque cap still not visible over the link |
| I-6 | fixed | `test_i6_*` pass |
| I-7 | not fixed | cross_check WARN: 2 of 2 shipped clips refused; skills list still cut at 12 (`persona.py` line 162; only 6 ship now) |
| I-8 | fixed (founder decision on the other 6) | `check_skills.py`: 6 in skills/; test asserts exactly 6 |
| I-9 | fixed | undo: 3 of 5 fail |
| I-10 | fixed | quickstart step passed in run_all; test of failing case not re-run by me beyond the suite |
| I-11 | fixed | firmware 149 and brain 618 counts checked by run_all |
| I-12 | proposal Q21 | test now measures from the last heartbeat; passes (44 of 44) |
| I-13 | fixed | majority-vote tests pass; `run_r7b.py --check`: 22 files OK. r7b not run |
| I-14 | not fixed (not reproduced) | 44 of 44 on both controllers in my run; cause unknown, logs now kept |
| S1 | fixed | `test_owner_mode_server_discloses_on_the_controller_before_any_tool` passes (cpp and py) |
| S2 | fixed in software (Q10) | my chip image: no `resetd_*`, `rom_reset_usb_boot`, `tud_cdc_line_coding_cb`. BOOTSEL button still loads any image |
| S3 | fixed | see B06 probe |
| S4 | not fixed in the brain; proposal Q25 | see B07 probe |
| S5 | partly (Q26) | cross_check: question names recipient and first words; any voice can still answer |
| S6 | fixed | see B04 |
| S7 | fixed | see B11 |
| S8 | proposal Q27 | design |
| S9 | fixed | see B13 |
| S10 | fixed | see B06 probe (camelCase names asked) |
| S11 | proposal Q28 | design |
| S12 | partly (Q15) | per-call ask and key-file refusal tested; key isolation open |
| S13 | fixed | `test_s13_*` pass |
| S14 | fixed | `test_s14_*` pass |
| S15 | proposal Q29 | design |
| S16 | proposal Q30 | design (telemetry-rate part done under I-5) |
| S17 | fixed | `test_dependency_pins.py` 3 pass; lock not installed on a Pi |
| S18 | fixed (Q18) | owner-mode server refuses a serial controller (tests pass) |
| S19 | fixed | `test_s19_*` pass |
| S20 | fixed in docs (Q31) | cross_check guest_memory PASS, Q31 warning |
| S21 | fixed in text (Q20) | `test_s21_*` pass; new prompt sentence not evaluated by a model |
| S22 | fixed | `test_s22_*` pass; run_all refused nothing in my private 0700 folder |

Totals: fixed 57, partly 10, proposal 9, not fixed 4 (B07, S4, I-7, I-14; B07 and S4 also have
proposal Q25, but the brain still allows the tools today).

## Regressions and disagreements

- **No test removed.** Old test IDs checked against new: brain 510 of 510 still present (618 now),
  integration 20 of 20 (44 now), chip 111 of 111 names (149 now), differential 71 of 71 scenario
  names (73 now), protocol 258 unchanged (package identical to before the fixes), persona 13 to 35.
- **Tightened, not loosened:** SLOW turning test (cap + 1.5 deg/s became cap), persona skills test
  (at least 8 became exactly 6), brain-lost test (now from the last heartbeat). The chip test harness
  now scales per-tick limits by the real tick time; at the normal 5 ms tick this is the same limit.
- **New disagreement between packages:** differential `servo_bus_silent` was "agree" before the fixes
  and is now "known: Q2" (C++ 1,090 ms against simulated 790 ms to motors off). The simulated
  controller in the brain package did not copy firmware fix P-02.
- **A fix report overclaims:** FIXES-brain-and-app.md says "Guests get no sensitive house tools". My
  probe of the brain policy as a guest: `mcp__home__unlock_front_door` allow,
  `mcp__homeassistant__alarm_disarm` allow. The integration report and cross_check say the same as I do.
- **Stale prose:** brain VERIFICATION.md line 38 says the suite "grew ... to 616"; it is 618 (the
  generated counts above it are right). Persona VERIFICATION.md still shows older records (13 tests,
  72 scenarios) as history; the current figures (35, 78) are further down.
- **Timing, observed once each, not repeatable on retry:** protocol scenario set 62 of 63 at load 2.0
  (then 189 of 189); paid "Stop!" run with a 101 ms heartbeat gap and a link-lost report at load 0.8
  (then 2 of 2 clean). Both are worth a look on the Pi, where the margins are smaller.

## Still open

- Spec decisions Q1 to Q31 (`SPEC_CHANGES_PROPOSED.md`); the most important for a user: Q25 (guest
  door locks and alarm), Q21 (brain-lost margin when turning, 46 ms), Q26 (any voice can say yes),
  Q22 (checksum coverage), Q19/Q16/Q23 (head pitch in expressions and spine poses), Q2 (slow hip
  servo misses the 1.5 s deadline on purpose).
- Brain code still to change: guest security tools (B07/S4), shipped clip lookup (I-7), metering of
  cut-off model turns (I-4), simulated controller to follow P-02.
- Not combined in any test: brain lost while turning at full speed on a slow (6 to 15 ms) chip loop.
  Straight at 15 ms ticks gives 1,440 ms and turning at 5 ms gives 1,454 ms, so the combination may
  pass 1,500 ms.
- Character evaluation on the real product prompt: only 8 one-try scenarios so far; the 72-scenario
  held-out set (about USD 2.5 per pass) has not been run.

## Needs hardware

Chip loop time on the RP2350 (P-01; at an estimated 6.5 ms the robot would fault and sit at every
start); real USB behaviour when the computer stops reading (P-05); wheel-speed plausibility
thresholds on real hub motors (P-04); stop-button wiring (P-18, Q8); brown-out reporting (P-14);
reflash only by button (S2); the pinned install on a Pi (S17); all timing margins above on the Pi.

## What I did not check

The builders' mutation sets (43 chip edits, 18 brain edits, mutant controllers) were not re-run; I
undid five fixes myself instead. The paid photo, guest, edge, knock, model-lost and pull-plug
scenarios were not re-run. No persona model evaluation was run. `robot/cad` was not copied.
