# Integration install (APPLY.md step 10): commands in order, each with its expected result

Run from the repository's `robot/` folder, after the design, protocol, firmware, brain and persona bundles
(in that order; `../LANDING-MIND.md` has every step). `integration.diff` is `diff -ruN` of `integration/`
against the official tree (the integration folder is unchanged since revision B), text only.

## 1. Check the base

```sh
sha256sum -c --quiet design/rev-c/apply/integration/base.sha256
```

Expected: prints nothing, exit 0. `base.sha256` lists every file under `integration/` of the base (caches
left out): 38 files.

## 2. Apply

```sh
patch -p1 --dry-run < design/rev-c/apply/integration/integration.diff
patch -p1           < design/rev-c/apply/integration/integration.diff
find integration -name '*.rej' -o -name '*.orig'      # prints nothing
```

Expected: both exit 0; 20 files patched (no binary file):

- `integration/README.md`
- `integration/SPEC_ISSUES.md`
- `integration/VERIFICATION.md`
- `integration/collision_free.json`
- `integration/diff/run_diff.py`
- `integration/diff/scenarios.py`
- `integration/diff/scenarios_revb.py`
- `integration/diff/scenarios_revc.py` (new)
- `integration/e2e/run_e2e_revb.py`
- `integration/gapmap.json` (new)
- `integration/harness/rig.py`
- `integration/harness/scen.py`
- `integration/run_all.sh`
- `integration/tests/test_brain_on_cpp.py`
- `integration/tests/test_revc_integration.py` (new)
- `integration/tests/test_review_fixes.py`
- `integration/tools/brain_lost.py`
- `integration/tools/cross_check.py`
- `integration/tools/gapmap.py` (new)
- `integration/tools/make_collision_free.py` (new)

## 3. Generated files

Two files are tool output and are stored in the diff, because the tool that makes the first needs the CAD
environment and a built revision C CAD:

| File | Made by | sha256 |
|---|---|---|
| `integration/gapmap.json` | `<py-cad> integration/tools/gapmap.py --cad cad integration/gapmap.json` (after `cad/build.py`; about 20 min) | `14313b2927a302b135c57473b16234575b601b73254f86e0b044b9047f4270dd` |
| `integration/collision_free.json` | `python3 integration/tools/make_collision_free.py integration/gapmap.json` | `ab7005189ce53a56a85c56cd4e7c0efcc33120ef03ec109041470111aa36da8d` |

Check without the CAD (also a step of `run_all.sh`):

```sh
python3 integration/tools/make_collision_free.py integration/gapmap.json --check
```

Expected: exit 0, "...integration/collision_free.json: matches the gap map". If the CAD of the
head changes, run both commands above; the `--check` then fails until `collision_free.json` is re-made.

## 4. Test: every free step

```sh
RISHA_WORK=/some/private/folder nice -n 19 integration/run_all.sh
```

About 35 minutes. Expected: last line `ALL PASSED`, exit 0, each step "passed", with one exception on this test
machine: the three brain speed tests with a 5 ms limit (`../LANDING-MIND.md` step 6 names them) miss here even when
the machine is quiet, and on the revision B brain too. Their limit is never widened and they are never skipped. A run
that fails only at these named tests, and at the brain test count step that fails with them, is the expected result
on this machine: run each failed one alone 5 times (the commands are in `../LANDING-MIND.md` step 6) and record the
counts. Any other failure is a real failure (`logs/run_all_run1.log`,
`logs/run_all_run2.log`; after the CHECK-MIND fix round 1, `logs/fix1_run_all.log`, VERIFICATION C.0; after round 4,
`logs/close4_run_all.log` and `logs/close4_fresh_run_all.log`, REPORT section "CHECK-MIND round 4"; after round 4.1,
`logs/close41_fresh_run_all.log`, REPORT section "CHECK-MIND round 4.1"; after round 5,
`logs/close5_fresh_run_all.log`; after the last round, `logs/closelast_fresh_run_all.log`, REPORT section "Closing
stage 2, last round"). Figures to expect (the newest, CHECK-MIND round 4, 2026-12-17, with the brain count of the last
round of stage 2; the counts were ctest 186 and brain 1344 after round 3, ctest 185 and brain 1332 after the fix round,
ctest 183, brain 1324 and differential 81 before it):

| Step | Expected |
|---|---|
| build, ctest | `100% tests passed, 0 tests failed out of 187` |
| host smoke, brain quickstart on the C++ host | "host smoke test passed"; "quickstart: all three calls accepted, pose as expected" |
| protocol scenarios on the C++ host | `31 of 31 scenario runs passed` |
| protocol, persona, brain tests | `334 passed`, `99 passed`, `1377 passed` (1370 before the last round, 1368 before round 5, 1359 before CHECK-MIND round 4.1) |
| brain test count | passed |
| integration tests, C++ host and virtual controller | `72 passed` each |
| collision_free.json | "matches the gap map" |
| cross-package checks | `18 pass, 0 warnings (open, named), 0 failed` |
| differential test | `82 of 82 agree exactly, 0 differ only in known, recorded ways, 0 have unexplained differences` |
| brain lost, standing at 180 mm/s, 20 runs | each under 1,400 ms (seen: max 989.8, 990.5 and 994.1 ms; round 4: 990.9 ms) |
| brain lost, arcs 30 deg/s and spins 50 deg/s, 20 runs | each under 1,400 ms (seen: max 973.8, 969.8 and 973.8 ms; round 4: 973.0 ms) |
| brain lost, tall and not moving, 10 runs | each under 1,400 ms (seen: max 1284.2, 1285.0 and 1285.2 ms; round 4: 1283.0 ms) |

A timing step that fails: run it alone three times and report all three counts; never widen its limit. In the
fix round's run one virtual-controller integration test failed after the brain's heartbeat helper stopped the
link (`test_skill_clips.py` settle clip; VERIFICATION C.0): alone 3 of 3 passed, and the whole suite alone 72
passed. The cause of that link drop was found and fixed in the brain bundle in CHECK-MIND round 4 (a half-written
check-in time read as 0). The landing guide lists the timing checks known to miss.

The paid steps (`--with-model`: the brain app end to end with the real model on the C++ host) are not run here;
`../LANDING-MIND.md` says when and how.

## 5. Optional: the rule-removal table

```sh
RISHA_WORK=<work> RISHA_MCU_HOST=<work>/build/risha_mcu_host python3 design/rev-c/apply/integration/mutate_integration.py . /some/empty/folder
```

It copies the robot folder into the scratch folder and only edits the copy. Expected: 16 lines, each "CAUGHT"
(`logs/mutation.log` for 1 to 15, `logs/fix1_mutation.log` for 16). Entries 13 to 16 run one differential scenario each and need the C++ host build.

## 6. Test inventory

```sh
python3 design/rev-c/apply/integration/test_inventory.py <base integration/tests> integration/tests
```

Expected: `functions: base 46, new 70; unchanged 35, rewritten 9, new or renamed 26, base names gone (renamed) 2`
(`logs/test_inventory.txt`).
