# Brain install (APPLY.md step 8): commands in order, each with its expected result

Run from the repository's `robot/` folder, after `../design-mind/REGENERATE.md` (APPLY.md steps 0 and 1),
`../protocol/REGENERATE.md` (protocol 2.1, with `limits.json`, `messages.json` and `vectors.json`
regenerated) and `../firmware/REGENERATE.md` (the C++ host build is used in step 5). `brain.diff` is made
against the tree **after** APPLY.md step 8's two patch commands, so run those first (step 2 below).
Checked on a fresh copy of the base on 2026-12-16 with the design, protocol and firmware bundles applied
first (`logs/fresh_*.log`): the result is byte for byte the tested private copy. Checked again on a second
fresh copy after the Q19/Q23 work (continuation 2; `logs/fresh2_*.log`): byte for byte the private copy.

**Newest figures (CHECK-MIND last round of stage 2, 2026-12-17).** `brain.diff` re-made for the last re-check (M602:
an owner's memory line saved in another text format is kept in the undo copy, with an owner notice, instead of being
deleted): still **51 files**; sha256 `3b852c28...`, 450,043 bytes; pytest **1377 passed**, 0 failed, 0 skipped (528 s,
`logs/closelast_pytest_tail.log`; four of the five earlier full runs of this round failed only at one or two of the three
named 5 ms speed tests, as the rule below expects, `logs/closelast_timing_alone.log`); mutations **125 of 125**
(`logs/closelast_bundle_mutations.log`; M112 to M125 new). The persona's r7b record line of `app/memory.py` follows the
file again (persona REPORT, "Closing stage 2, last round"). The speed-test rule of round 5 below still holds. The
paragraph below is the round 5 record.

**Figures of CHECK-MIND round 5 (closing stage 2, 2026-12-17).** `brain.diff` re-made for the re-check of the
closing fixes (M501, M502): still **51 files**; pytest **1370 passed**, 0 failed, 0 skipped (559 s,
`logs/close5_pytest_tail.log`); mutations **111 of 111** (`logs/close5_bundle_mutations.log`; M105 to M111 new). The
persona's r7b record line of `app/memory.py` follows the file again (persona REPORT, "Closing stage 2, round 5"). On this
test machine three brain speed tests with a 5 ms limit (`../LANDING-MIND.md` step 6 names them) miss even when it is
quiet, and on the revision B brain too: a run that fails only at those named tests is the expected result here (their
limit is never widened and they are never skipped); run each failed one alone 5 times and record the counts. Any other
failure is a real failure. The paragraph below is the round 4.1 record.

**Figures of CHECK-MIND round 4.1 (closing stage 2, 2026-12-17).** `brain.diff` re-made once more for the
re-check of round 4 (M401 to M406): still **51 files**; pytest **1368 passed**, 0 failed, 0 skipped (535 s,
`logs/close41_pytest_tail.log`); mutations **104 of 104** (`logs/close41_bundle_mutations.log`; M90 to M104 new, M71,
M72 and M74 now name the unit tests that catch them, see REPORT "CHECK-MIND round 4.1"). The persona's r7b record line
of `app/memory.py` follows the file again (persona REPORT). The paragraph below is the round 4 record.

**Figures of CHECK-MIND round 4 (closing stage 2, 2026-12-17).** `brain.diff` was re-made by the integration lane,
by the fix round of the independent check, by rounds 2 and 3, and by round 4. Where a figure below differs, these are
the current ones: `brain.diff` patches **51 files** (round 2 added `tests/test_round4_fixes6.py`; round 4 added
`risha_brain/app/persona.py`, `app/skills.py` and `link/hb_helper.py`); pytest **1359 passed**, 0 failed, 0 skipped;
mutations 89 of 89 (`logs/close4_bundle_mutations.log`). Round 4 also changes the brain's `app/memory.py`, which the
persona's r7b measurement record lists: the persona bundle carries that record line (persona REPORT, "Re-frozen r7b
records"). `../LANDING-MIND.md` step 4 has the commands as they
are run today.

## 1. Check the base

```sh
sha256sum -c --quiet design/rev-c/apply/brain/base.sha256
```

Expected: prints nothing, exit 0. `base.sha256` lists 145 files: every file under `brain/` of the
revision B tree (caches left out), `persona/evals/round4/STOP_DESIGN.md`, the two persona files that
APPLY.md step 8's `expressions.diff` changes, and the two step 8 diffs. Checked against the official tree
on 2026-12-16: all 145 match.

## 2. APPLY.md step 8's two patches, then the brain diff

```sh
patch -p1 < design/rev-c/proposals-mind/poses_brain.diff
patch -p1 < design/rev-c/proposals-mind/expressions.diff
patch -p1 --dry-run < design/rev-c/apply/brain/brain.diff
patch -p1           < design/rev-c/apply/brain/brain.diff
```

Expected: every command exits 0, no `.rej` or `.orig`. The two step 8 patches print 2 and 3 "patching
file" lines (`logs/step8_patch.log`). `brain.diff` patches 51 files (48 before CHECK-MIND round 4, 47 before round 2), text only (no binary file changed;
the generated `risha_brain/data/expressions.json` is left out and rebuilt in step 4):

- code: `risha_brain/link/codec.py`, `link/link.py`, `virtual_mcu/core.py`, `body/body.py`,
  `body/devices.py`, `tools/toolbox.py`, `policy.py`, `reflex.py`, `mcp_stdio.py`, `open_proposals.py`,
  `app/session.py`, `app/memory.py`; since round 4 also `app/persona.py`, `app/skills.py`, `link/hb_helper.py`
- data: `risha_brain/data/app_defaults.json`, `policy_defaults.json`, `tool_motion.json`, new
  `expression_map.json` (Q19/Q23)
- examples and scripts: `examples/quickstart.py`, new `scripts/stop_design_figures.py`, new
  `scripts/gen_expressions.py` (Q19/Q23)
- docs: `README.md`, `VERIFICATION.md`, `SPEC_ISSUES.md`, `API.md`, `docs/RUN_ON_ROBOT.md`,
  `owner_mode/OWNER_MODE.md`
- tests: `tests/harness.py` and 18 test files rewritten (round 2 added `test_round4_fixes6.py`), 4 new (`test_revc_motion.py`,
  `test_revc_body.py`, `test_revc_privacy.py`, `test_revc_expressions.py`)

## 3. The persona file (belongs to the persona bundle)

```sh
patch -p1 < design/rev-c/apply/brain/persona_STOP_DESIGN.diff
```

Expected: exit 0, "patching file persona/evals/round4/STOP_DESIGN.md". Two figures of the round 4 stop
design are rewritten from `brain/scripts/stop_design_figures.py` (the HALT ramp distance at the revision C
top speed). This is a persona file: the persona team should list it in its own bundle; it is here
because the brain lane made the figures.

## 4. Generated files

One: `brain/risha_brain/data/expressions.json` (Q19/Q23). It is the brain's copy of
`persona/expressions.json`, made by a script; it is left out of `brain.diff`. Run it after step 3, and
again whenever `persona/expressions.json` or `brain/risha_brain/data/expression_map.json` changes:

```sh
cd brain
python3 scripts/gen_expressions.py
python3 scripts/gen_expressions.py --check
cd ..
```

Expected: "gen_expressions: wrote .../expressions.json (13 expressions, 9169 bytes)", then
"gen_expressions --check: expressions.json matches the generated copy", exit 0. The 9169 bytes hold while
`persona/expressions.json` is the base file plus APPLY step 8's `expressions.diff` (sha256 in the generated
file's `generated_from`); if the persona team has changed it since, the size differs and that is
expected; `tests/test_revc_expressions.py` then checks the new copy. If the script stops with
"gen_expressions: ..." (exit 2), the persona file has a joint, sound cue or length the brain cannot play:
tell the persona team, do not edit the generated file by hand.

The brain reads `protocol/limits.json`, `messages.json`, `vectors.json` and `design/spec.json` (the tool
descriptions) at run time; nothing else in `brain/` is generated.

## 5. Test

```sh
cd brain
python3 -m pytest -q -p no:cacheprovider tests                 # about 8 minutes; use nice -n 19
python3 scripts/doc_counts.py --log <that log> --check         # README and VERIFICATION agree with the run
python3 examples/quickstart.py                                 # the virtual controller
B=<firmware build dir>; $B/risha_mcu_host --port 27311 &       # the C++ host build (firmware step 4)
python3 examples/quickstart.py tcp://127.0.0.1:27311; kill %1
PYTHONPATH=.:tests python3 scripts/stop_design_figures.py
cd ..
```

Expected:
- pytest: `1320 passed`, 0 failed, 0 skipped (`logs/run9_pytest.log`; the same on the second fresh
  copy, `logs/fresh2_brain_pytest.log`; before the Q19/Q23 work: 1313, `logs/run8_pytest.log`). Revision B base: 1223 passed (`logs/base_pytest.log`); after step 8's
  patches and before this diff: 408 failed, 858 passed (`logs/before_pytest_summary.txt`,
  `logs/before_failed.txt`).
- `doc_counts.py --check`: exit 0.
- quickstart, both controllers: exit 0 and the last line "quickstart: stood, glided, refused to drive in
  tall, sat"; HELLO protocol 2.1, `limits_ok=True limits_ext_ok=True` (`logs/quickstart_virtual.log`,
  `logs/quickstart_cpp_host.log`).
- figures: "level cap: 150 mm/s, HALT ramp 200 ms, formula 17.3 mm, virtual controller 16.6 mm from 150
  mm/s" and "floor confirmed: 180 mm/s, ... formula 22.8 mm, virtual controller 21.9 mm from 180 mm/s".

## 6. Optional: mutations and the test inventory

```sh
cp -a brain design protocol persona review /some/scratch/      # a copy; the script edits files in it
python3 design/rev-c/apply/brain/mutations.py /some/scratch/brain > /some/scratch/mutations.log
python3 design/rev-c/apply/brain/test_inventory.py <revision B brain/tests> brain/tests
```

Expected: "104 mutations, 104 caught" (round 4.1, `logs/close41_bundle_mutations.log`; before it "68 mutations, 68 caught" (round 3 ran M48 to M68 alone, `ONLY=M48,...,M68`: `logs/fix3_bundle_mutations.log`, "21 mutations, 21 caught"; round 2 ran M48 to M58 alone: `logs/fix2_bundle_mutations.log`; 47 of 47 in `logs/fix1_mutations.log`; 37 before the CHECK-MIND fix round,
`logs/mutations.log`; each mutation is undone after its test; `ONLY=M33,M34` runs a subset; only a failing test
counts as a catch, a collection error is reported). The inventory: 413 test functions before, 477 after; 351
unchanged, 53 rewritten, 9 renamed, 64 new (`logs/fix2_test_inventory.txt`; 471 and 58 new before round 2,
`logs/fix1_test_inventory.txt`).
