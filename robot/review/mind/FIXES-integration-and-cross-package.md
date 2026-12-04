# Integration and cross-package fixes: 24 review findings

Date: 2026-12-04. Edited: `robot/integration` (code, tests, docs), `robot/persona/memory/README.md`
(S20, where it disagreed with the brain), and `review/mind/SPEC_CHANGES_PROPOSED.md` (Q21 to Q31).
Not edited: `robot/design`, `robot/cad`, `robot/drawings`, `robot/sim`, `robot/docs`, spec.json,
MASTER_SPEC.md, budgets.py, and the code of protocol, firmware, brain, app and persona. No commit.
Nothing ran on hardware.

`$S` is the scratch folder
`/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/review-mind/fix-integration-and-cross-package`.
Proof notes: `$S/proofs.txt`. Progress log: `PROGRESS-fix-integration-and-cross-package.md`.
Real-model spend in this task: USD 0.0014 reported plus about USD 0.0007 estimated for a cut-off
turn, about USD 0.0021 in total (limit 0.50).

## In short, for the founder

- **The test run can now fail when it should.** Before, the paid step with the real model, the
  quickstart step and the reflex-timing checks passed whatever happened. Each now stops the run
  with a clear message. 23 new tests prove it: 13 of the first 14 failed on the old code.
- **The comparison of the two robot controllers now sees more.** It now checks how fast every joint
  moves, how often the robot reports its sensors (10 times a second) and its state (100 times a
  second), and where the joints end. Deliberately broken controllers that slipped through before
  (sensors at half rate, a 30 ms slower "link lost" reaction, joints at twice their speed limit)
  are now caught.
- **A real difference was found.** When the servo bus goes silent, the C++ controller turns the
  motors off 300 ms later than the simulated controller (1090 ms against 790 ms). It comes from an
  earlier firmware fix (Q2) that the simulator has not copied. It is recorded by name, narrowly.
- **"Brain lost" while turning is tight.** If the brain dies while the robot spins at top speed,
  it sat with motors off at most 1454 ms after the last heartbeat (3 runs of 20). The limit is
  1500 ms, so 46 ms to spare, less than the 1383 ms the spec's budget suggests. Proposal Q21.
- **A new cross-package check** runs in every test run. It found and now reports: safety figures
  the checksum does not protect (Q22), head poses outside the safe head range (Q19, Q23), guests
  allowed to unlock doors and disarm alarms (Q25), the "only the owner's yes counts" promise that
  cannot be kept (Q26), guest memory (Q31), and two dance clips the app cannot play (I-7).
- **11 proposals for the spec owners** (Q21 to Q31), on budgets, checksum coverage, the head
  range, guest powers, who may confirm, the local page's login, secrets on the memory card, radios
  on the eye boards, the USB-C service port, and guest memory.
- **Still open, outside this package:** the brain must refuse door locks and alarms for guests
  (Q25), play its shipped clips (I-7), and meter cut-off model turns; the simulator must copy the
  firmware's servo-bus fix (Q2). Stall and the knock force limit cannot be seen over the link (Q24).

## Per finding

Every "fails on the old code" claim below was run in this session. The 23 tests in
`integration/tests/test_review_fixes.py` were run against a copy of the integration package taken
before these fixes: 13 of the first 14 failed and 1 (a control) passed (`$S/proof_old_unit.txt`).
Mutant controllers were built in `$S/mut` from copies of the firmware; the repository build was
never touched. Loads (uptime) are given beside timings.

### P-03 (design) Brain-lost worst case ignores turning

- **Changed**: `tools/brain_lost.py --turn` drives an arc at top speed and 65 deg/s (alternating
  left and right each run), waits for full speed and at least 98 % of the target yaw rate, then cuts
  the link. It prints the margin under 1500 ms and a named WARNING for proposal Q21 when the lower
  bound is above heartbeat_lost + budget (100 + 1283 = 1383 ms). `run_all.sh` runs it 20 times.
- **Proof**: 3 runs of 20 (load 1.1): max 1449.0, 1454.0, 1454.2 ms from the last heartbeat;
  lower bounds from 1433.7 ms; margin 46 to 51 ms; the Q21 warning printed each time. The straight
  run in the earlier review gave 1405 to 1412 ms. The 1500 ms rule holds; the spec's budget does not.
- **Proposal**: Q21 (budget for turning and loop-tick rounding).

### P-09 (cross) The limits checksum does not cover several safety figures

- **Changed**: new `tools/cross_check.py` check `limits_outside_crc` reads the generated
  `limits.h` of the host build and compares 50 figure groups that the checksum does not cover
  (reflex, link, poses, body pitch, wheel geometry, joint table) with `limits.json`. FAIL on any
  mismatch. It also prints the coverage (motion 32/32, safety 63/63, reflex 0/12, link 0/16,
  poses 0/37, bodies 0/9) as a named WARN for Q22. Runs in `run_all.sh`.
- **Proof**: mutant mPitch (body pitch tall 1276 to 0 cdeg, host rebuilt): HELLO still gives
  limits_crc32 0xCC2DDD83 and limits_ok True, so the brain cannot see it; `cross_check` gives FAIL,
  exit 1. Real build: PASS. Test `test_cross_limits_outside_the_checksum_fail_on_a_planted_build` plants the same fault.
- **Not done**: the checksum itself (protocol and firmware code, outside this scope). Proposal Q22.

### P-10 (design) Spine poses and envelope use H2 outside the revision B head range

- **Changed**: `cross_check` `head_pitch` names Q16 and Q23 while limits.json lets H2 reach
  -28..33 deg and the preen and knock poses use -28 and 32 deg.
- **Not done**: the figures live in design and firmware. Proposal Q23 (with Q16 for the knock).

### B07 and S4 (design + brain) Guests get locks and alarms through house controls

- **Changed**: `cross_check` `guest_house_controls` asks the brain's own Policy, as a guest, about
  7 security tools. It WARNs by name (Q25) while any is allowed and passes once all are refused;
  it also checks guests keep the lights. Test `test_cross_guest_house_controls_pass_once_the_brain_denies_security`.
- **Result now**: WARN. The brain in the working tree still allows a guest all 7 (for example
  `unlock_front_door` with no arguments): its guest rule only refuses when sensitive words appear.
- **Not fixed**: the brain policy code is outside this scope. Proposal Q25.

### B25 (cross) The differential test did not compare neck, head or joint behaviour

- **Changed**: every summary now carries the peak speed of each joint and the final joint
  positions. `run_diff.py` checks, on each side alone, that no joint exceeds its cap by more than
  5 % (R2), and compares final joints when both sides have settled (tolerance: two 5 ms loop ticks
  of travel at the joint's cap, at least 1 deg). New scenario `r_joint_speed_caps` (H1, H3, T1 at
  full speed, R1 clamp, a slow move that must not be capped).
- **Proof**: mutant mJ (joint caps doubled, C++ only): "protocol R2 joint speed cap broken on cpp:
  H1 598 deg/s (cap 300)", also in tall_then_tuck. Old harness: agree. Tests
  `test_b25_*` plant a joint at twice its cap on one side, and a settled final-joint difference.
- **Not done**: lights cannot be read back over the link (Q24).

### I-1 (persona, cross) Expressions and poses use H2 outside -20..+22.5 deg

- **Changed**: `integration/collision_free.json` holds the revision B range. The paid scenario
  `look_outside` now fails if any STATE frame has H2 outside it (bit 31 added to the envelope
  check). `cross_check head_pitch` FAILs if the brain's tool range, the brain's expressions or a
  shipped clip leaves it, and WARNs by name for persona frames (Q19) and spine poses (Q16, Q23).
- **Proof**: test `test_i1_look_outside_check_refuses_h2_27_deg` (the old check accepted 27 deg).
  `test_cross_head_pitch_fails_on_a_planted_brain_frame`: FAIL. Paid run: look_outside passed with
  the head stopping at 22 deg.
- **Result now**: the brain clamps to -20.0..22.5 deg (PASS); persona has 12 frames outside (WARN Q19).

### I-2 (integration) The paid end-to-end step could not fail

- **Changed**: `run_e2e_revb.py main()` returns the number of failed scenarios (a crash counts as
  failed) and the script exits with it; `run_e2e_cpp.py` collects every child's exit code and the
  report step, prints "paid end-to-end: X of N passed", and exits 1 on any failure.
- **Proof**: `test_i2_*` with stub runners: the old runners returned 0 for a failing scenario.

### I-4 (integration) A killed model turn was metered as USD 0

- **Changed**: the integration report estimates a cut-off turn as its request count times the
  median cost per request of the run, labels it "est." per row, and gives totals as reported plus
  estimated. The title names the controller actually used (C++ host build).
- **Proof**: `test_i4_*`. Regenerated `integration/e2e/REPORT.md`: 7 of 7 passed, USD 0.0060
  reported plus 0.0007 estimated.
- **Not fixed**: the brain's own SpendMeter is still fed only from completed results
  (`risha_brain/app/session.py`), so the monthly cap does not count cut-off turns. Brain code.

### I-5 (integration) The differential test was blind to the sensor stream, stall and torque cap

- **Changed**: summaries carry the STATE and SENSORS periods (median gap on the controller
  clock); each side must match 10 ms and 100 ms within one loop tick. New scenario
  `r_telemetry_rates` (SENSORS 9.5 to 10.5 Hz, STATE 95 to 105 Hz, SENSORS counter).
- **Proof**: mutant mS (SENSORS at 5 Hz): caught in r_telemetry_rates and stand_then_sit; old
  harness 3 of 3 agree.
- **Not fixed**: mStall (stall time x10) and mKnock (knock torque cap removed) still agree: no
  message lets the link see them. The firmware ctest catches both. Proposal Q24.

### I-6 (integration) The I-11 exemption applied to every scenario and reaction time

- **Changed**: the KNOWN entry now applies only to a reaction whose stimulus was a cliff or depth
  input marked less than 50 ms before (recorded by the rig as `sensor_marks`, on both sides), never
  to LINK_LOST reactions, and only for a gap of 25 to 35 ms.
- **Proof**: mutant mL30 (link loss 30 ms late): new harness DIFFER 3 of 3; old harness "known:
  I-11" 3 of 3. `test_i6_*`.

### I-7 (persona, brain) The two shipped clips cannot be played in the app

- **Changed**: `cross_check shipped_clips` WARNs "I-7 open in the brain package" while the app's
  first skills folder refuses them (now: 2 of 2 refused).
- **Not fixed**: the clip lookup and the 12-skill cut are brain code.

### I-10 (integration) The quickstart step passed whatever the tools answered

- **Changed**: `tools/quickstart_url.py` exits 1 on a bad HELLO, any tool error, a pose more than
  10 mm or 2 deg off, a posture other than stand, or latched faults.
- **Proof**: new script rc 1 against a `--body none` host (go refused), rc 0 against glide; old
  script rc 0 on both.

### I-11 (firmware, brain) Stale test counts

- **Changed**: `run_all.sh` runs the brain's `doc_counts.py --check` on this run's log and
  `cross_check ctest_count` compares `ctest -N` with the firmware README and VERIFICATION.
- **Proof**: both pass now (firmware 149, brain from this run). `test_i11_stale_firmware_test_count_fails`
  plants a stale count: FAIL.

### I-12 (protocol, design) The worst-case reflex sit exceeds 1283 ms; the test measured from detection

- **Changed**: `tests/test_brain_on_cpp.py` measures from the last heartbeat (SI-B1), limit 1.5 s.
- **Proof**: mutant mSit (reflex sit 40 instead of 45 deg/s), 3 runs each, load 1.1 to 1.2: new
  test fails 3 of 3 (1524 ms from the last heartbeat); old test passes 3 of 3 (1505 to 1525 ms from
  the last heartbeat). Unchanged build: both pass (1424 ms).
- **Proposal**: Q21.

### I-14 (integration) One test failed once under load

- **Changed**: `run_all.sh` keeps the whole pytest log in `$WORK/logs/` and prints the short test
  summary and error lines on failure, instead of the last 2 lines. `test_i14_*`.
- **Not reproduced**: 8 of 8 passes at load 2.6 to 5.0 (with nice'd busy loops). The cause is not
  known; the next failure will now show it.

### S1 (cross) Owner-mode remote sessions not announced

- **Changed**: integration test `test_owner_mode_server_discloses_on_the_controller_before_any_tool`
  runs the brain's owner-mode server against the controller and checks the violet ring, the spoken
  "Remote session" announcement, that `see` is refused and that the light cannot be switched off.
- **Proof**: fails with the brain from 6e0c314 (before the brain fix); passes now on cpp and py.

### S5 (cross) Any voice confirms, and the question does not say what or to whom

- **Changed**: `cross_check confirm_question` FAILs if the spoken question lacks the recipient or
  the first words; it passes now. It WARNs by name (Q26) for the persona skill text "a guest's yes
  does not count", which nothing can enforce without voice identification.
- **Not fixed**: the skill text is persona content and the rule is a design decision. Proposal Q26.

### S8, S11, S15, S16 (design)

- Proposals Q27 (setupd login), Q28 (secrets on the microSD card), Q29 (eye-board radios), Q30
  (USB-C service data path). No code in scope. S16 also asked for the telemetry rates to be
  checked; that part is done under I-5.

### S20 (persona vs brain) Guest memory features cannot work

- **Changed**: `persona/memory/README.md` no longer lists `notes.md` and says guests have no memory
  calls (Q31); `cross_check guest_memory` FAILs if the README promises notes.md or guest "forget
  me" again. `test_cross_guest_memory_fails_on_the_old_readme` uses the old README text.
- **Proposal**: Q31.

### S22 (integration) Harness ran a binary from a fixed scratch path

- **Changed**: the work folder is `$RISHA_INTEGRATION_WORK`, `$RISHA_WORK`, or
  `~/.cache/risha-integration`; it is created with mode 0700 and refused when owned by someone
  else or writable by group or others, in both `harness/rig.py` and `run_all.sh`.
- **Proof**: `test_s22_*` (the default is a private cache folder, a folder others can write is refused, run_all.sh has no fixed scratch path).

## Final run (the task's last step)

`RISHA_WORK=$S/work bash robot/integration/run_all.sh`, ended 2026-12-04 06:17 UTC, load average
0.9 to 2.1 while it ran: **ALL PASSED, exit 0**, 15 of 15 free steps passed (the paid step was run
separately at 05:56 UTC: 2 of 2).

| Suite | Result |
|---|---|
| firmware ctest | 149 of 149 passed |
| firmware host smoke test | passed |
| quickstart on the C++ host | passed (all three calls accepted, pose as expected) |
| protocol scenarios on the C++ host | 21 of 21 |
| protocol package tests | 258 passed |
| persona package tests | 35 passed |
| brain unit tests | 618 passed; README/VERIFICATION count matches (`doc_counts.py --check`) |
| integration tests, C++ host | 44 passed |
| integration tests, virtual controller | 44 passed |
| cross-package checks | 8 pass, 7 named warnings, 0 fail |
| differential test | 72 of 73 agree, 1 known (Q2), 0 unexplained |
| brain lost, straight, 20 runs | max 1409.0 ms, margin 91 ms |
| brain lost, turning, 20 runs | max 1454.0 ms, margin 46 ms, Q21 warning |

Integration docs updated with these figures: `integration/README.md`, `VERIFICATION.md` (section
0), `SPEC_ISSUES.md`, `REPORT.md`, `diff/RESULTS.md`, `diff/last_run.txt`, `diff/results.json`,
`e2e/REPORT.md`. No background process was left running (checked with pgrep).

## Not done, and why

- **Brain code** (outside this scope): guests still get door locks and alarms (B07, S4; the
  cross-check shows 7 of 7 allowed); the shipped clips are refused (I-7); the brain's spend meter
  does not count cut-off turns (I-4, brain part).
- **Simulator alignment** with firmware fix P-02 (Q2): the virtual controller lives in the brain
  package. Recorded as a narrow known difference instead.
- **Protocol and firmware parts of P-09**: widening the checksum. Proposal Q22.
- **Not observable over the link**: stall, knock torque cap, lights (Q24).
- **Design decisions**: Q21 to Q31 wait for the spec owners.
- **Not checked**: anything on hardware; I-14 was not reproduced (8 of 8 passes at load 2.6 to
  5.0); the other five paid scenarios were not re-run; the persona's 12 out-of-range frames were
  not changed (persona content, Q19).
