# Firmware install (APPLY.md step 7): commands in order, each with its expected result

Run from the repository's `robot/` folder, after `../design-mind/REGENERATE.md` (APPLY.md steps 0 and 1)
and `../protocol/REGENERATE.md` (the protocol 2.1 install, with `protocol/limits.json`,
`messages.json` and `vectors.json` regenerated). `firmware.diff` **replaces** APPLY.md step 7's three
diffs: it already contains `proposals-mind/poses_firmware.diff`, `proposals-mind/evidence-ctrl/q1_window_rule.diff`
and `proposals/finalfix_firmware.diff`, plus all of the revision C firmware work. Do not apply those three
as well. Checked on a fresh copy of the base on 2026-12-16 (`logs/fresh_check.log`).

**Newest figures (CHECK-MIND round 4.1, closing stage 2, 2026-12-17).** `firmware.diff` was re-made six times after this guide
was first written: by the integration lane (SPEC_ISSUES C-10 to C-12), by the fix round of the independent check
(C-13 and two new tests), by round 2 (C-14, one new test, one extended) and by round 3 (C-14 round 3 paragraph:
the observer moved into `start_reflex_sit`, one test extended to the side sensors) by round 4 (one test added, `revc_edge_observer_after_a_second_trip`, CHECK-MIND
M304; no code changed) and by round 4.1 (one check added to `revc_edge_reflex_by_pose`, M405; no code changed). Where a figure below differs, these
are the current ones: ctest **187 of 187**; `run_scenarios.py --repeat 3` **93 of 93** (with the protocol bundle's
re-made vectors); `mutate.py` **47 entries, every one caught** (M47 new in round 4.1). `../LANDING-MIND.md` step 3 has the commands as they are run today.

## 1. Check the base

```sh
sha256sum -c --quiet design/rev-c/apply/firmware/base.sha256
```

Expected: prints nothing, exit 0. `base.sha256` lists all 56 files under `firmware/` of the official
tree (unchanged since revision B; checked against the official tree on 2026-12-16). `__pycache__` folders
are left out.

## 2. Apply

```sh
patch -p1 --dry-run < design/rev-c/apply/firmware/firmware.diff
patch -p1           < design/rev-c/apply/firmware/firmware.diff
```

Expected: both exit 0; 36 files patched (text only, no binary file, no `.rej` or `.orig`):

- docs: `firmware/README.md`, `SPEC_ISSUES.md`, `VERIFICATION.md`
- build: `firmware/CMakeLists.txt`, `tests/CMakeLists.txt`, `targets/rp2350/CMakeLists.txt`, `targets/rp2350/check_image.cmake`
- core: `core/include/risha/controller.h`, `hal.h`, new `cliff_schedule.h`, new `stop_sense.h`;
  `core/src/controller.cpp`, `motion.cpp`, `safety.cpp`
- simulator: `hal_sim/sim_hal.cpp`, `sim_hal.h`
- chip target: `targets/rp2350/drivers/i2c_devices.cpp`, `i2c_devices.h`, `pin_map.h`, `rp2350_hal.cpp`, `rp2350_hal.h`
- tests: `tests/harness.cpp`, `harness.h`, `test_fixes.cpp`, `test_integration.cpp`, `test_link.cpp`,
  `test_motion.cpp`, `test_revb.cpp`, `test_safety.cpp`, `test_soak.cpp`, `test_vectors.cpp`, new `test_revc.cpp`
- tools: `tools/gen_headers.py`, new `tools/gen_headers_negative.py`, `tools/host_smoke.py`, `tools/run_scenarios.py`

After it, `firmware/` is byte for byte the tested private copy (`diff -rq` exit 0 in `logs/fresh_check.log`).

## 3. Generated files

None in the tree. `tools/gen_headers.py` writes `risha_gen/msgs.h`, `msgs.cpp`, `limits.h` and
`vectors.inc` into the build directory at every build, from `protocol/messages.json`, `limits.json`,
`vectors.json` and `design/spec.json`. It stops the build if `limits.json` and `design/spec.json`
disagree on any figure the firmware relies on (now including the loop figures and the edge-to-brake
composition). It refuses to run under `python3 -O`, because its checks are asserts.

## 4. Build and test (a few minutes; use a scratch build directory)

```sh
B=/some/scratch/build
nice -n 19 cmake -S firmware -B $B -DCMAKE_BUILD_TYPE=Release -DRISHA_SANITIZE=ON
nice -n 19 cmake --build $B -j1
(cd $B && nice -n 19 ctest -j1)
```

Expected (`logs/fresh_build.log`, `logs/fresh_ctest.log`): build exit 0 with 0 warnings (every target
has `-Werror`); `100% tests passed, 0 tests failed out of 180`, about 35 to 40 s. The 180 are
176 `TEST`s (106 unchanged, 42 rewritten, 1 rewritten under a new name, 27 new in `test_revc`) and 4
`gen_headers_negative.*` entries (`logs/test_classification.txt` lists every test by name).

End-to-end over TCP:

```sh
$B/risha_mcu_host --port 27391 --quiet &
python3 firmware/tools/host_smoke.py --port 27391     # last line: host smoke test passed
kill %1
python3 firmware/tools/run_scenarios.py --host $B/risha_mcu_host --repeat 3
```

Expected: host smoke passes (`logs/host_smoke.log`). Scenarios: `88 of 93 scenario runs passed`
(`logs/run_scenarios.log`). The failures are two protocol vectors that do not fit revision C, not
firmware faults (firmware `SPEC_ISSUES.md` C-9): `scn_b_envelope_guard_stops_two_motions` (3 of 3:
it commands H2 to 30 deg, outside the revision C head band of 29 deg) and `scn_c_stale_cliff_reading`
(2 of 3, timing: the reflex comes 17.5 ms after the SIM_INPUT, the window starts at 20 ms; the rule
counts from the last fresh reading). The protocol owner should fix those two vectors.

The three negative header tests on their own:

```sh
for c in unchanged h2_3300 edge_to_brake_70 single_gap_15; do
  python3 firmware/tools/gen_headers_negative.py --protocol protocol --work $B --case $c; done
```

Expected (`logs/gen_headers_negative.log`): four `PASS`; the three changed copies stop with
"limits.json env_h2_max_base_cdeg = 3300 but design/spec.json says 2900", "... cliff_edge_to_brake_ms = 70
... says 55" and "... rules_max_single_gap_ms = 15 ... says 10".

## 5. Optional: the rule-removal table

```sh
python3 design/rev-c/apply/firmware/mutate.py . /some/empty/scratch/folder        # all 46, about 60 min
python3 design/rev-c/apply/firmware/mutate.py . /some/empty/scratch/folder 38 39 40 41 42  # round 2's, about 10 min
python3 design/rev-c/apply/firmware/mutate.py . /some/empty/scratch/folder 24 38 43 44     # round 3's, about 5 min
python3 design/rev-c/apply/firmware/mutate.py . /some/empty/scratch/folder 44 45 46        # round 4's, about 5 min
```

It copies `firmware/`, `protocol/` and `design/spec.json` into the scratch folder and only ever edits
the copy. Expected: every line names at least one failing test (before the CHECK-MIND fix round M25 and M32
survived because another layer of the same limit held; each layer now has its own test,
`revc_no_backoff_in_tall_each_layer`). The fix round's run of M19, M20, M25, M32, M33, M35 to M37:
`logs/fix1_mutation.log` (8 of 8 caught, restored copy 185 of 185). Round 2's run of M38 to M42:
`logs/fix2_mutation.log` (5 of 5 caught, restored copy 186 of 186). Round 3's run of M38, M43, M44 and of M24 (its anchor re-made): `logs/fix3_fw_bundle_mutation.log`
(4 of 4 caught, restored copy 186 of 186). Round 4's run of M44, M45, M46: `logs/close4_fw_bundle_mutation.log` (3 of 3
caught, restored copy 187 of 187). Round 4.1's run of M47: `logs/close41_fw_bundle_mutation.log` (1 of 1 caught,
`revc_edge_reflex_by_pose`; restored copy 187 of 187). Run on the fresh copy for M28 and M33:
`logs/mutate_bundle_check.log`. The full table from the private copy: `logs/mutation_table.md`.

## 6. Not covered here

The chip image (`targets/rp2350`) needs the pico-sdk, which this container does not have. The portable
core was cross-compiled for Cortex-M33 with the knock compiled out (`logs/knock_off_build.log`).
Nothing was run on hardware.
