# Docs bundle: how to apply and regenerate

Run from `robot/` on a tree where every other revision C bundle is already applied, in the order of `../LANDING.md`
(design, protocol, firmware, the two proposals-mind patches, brain and persona_STOP_DESIGN, persona, integration, cad,
drawings, sim), with the generated outputs those packages make (`cad/out/*.json`, `cad/CHECK_REPORT.md`, `cad/PRINT_GUIDE.md`, `drawings/check-report.json`,
`sim/results/`, `sim/SIM_REPORT.md`). `check_docs.py` reads them; without them it fails on the measured figures.

## 1. Check the base, then apply

```
sha256sum -c --quiet design/rev-c/apply/docs/base.sha256     # 25 docs files of the untouched base; exit 0
patch -p1 --dry-run < design/rev-c/apply/docs/docs.diff      # 23 "checking file" lines; exit 0
patch -p1           < design/rev-c/apply/docs/docs.diff      # exit 0; no .rej or .orig
```

`docs.diff` is text only (no binary file): 19 documents, BOM.csv and the four scripts (`bom.py`, `gen_risks.py`,
`check_docs.py`, `test_check_docs.py`). `docs_bundle_test.sh` in this folder is the script that did all of this on a
fresh copy of the base; it needs `S` set to a work area holding the base, the private docs and a full revision C tree.

## 2. Regenerate and check (from `robot/docs/`)

| Command | Expected | Time here |
|---|---|---|
| `python3 bom.py` | "prototype total USD 1376.84 == spec 1376.84: OK" ... "wrote BOM.csv and BOM.md"; exit 0; output byte-identical to the bundle | 0.05 s |
| `python3 bom.py --check` | same checks, writes nothing; exit 0 | 0.04 s |
| `python3 gen_risks.py` | "wrote RISKS.md with 19 risks"; exit 0; byte-identical | 0.05 s |
| `python3 check_docs.py` | "TOTAL figures: 1026 ... FAIL 0", "labelled key figures ...: 232, mismatches 0", "measured figures ...: 74, mismatches 0", "founder decisions ...: 38, mismatches 0", "RESULT: PASS"; exit 0 | 0.6 s |
| `python3 -m pytest -q -p no:cacheprovider test_check_docs.py` | "68 passed" (64 planted wrong figures, the clean copy, the count check, the two firmware-row checks) | about 50 s |

If another package's record changes after this bundle (for example the brain test count in
`brain/VERIFICATION.md`, or the `budgets.py` counts in `design/budgets-report.txt`), `check_docs.py` fails on the
STATUS.md line that quotes it; update that line to the new record, then the counts line in STATUS.md to the counts
`check_docs.py` prints.

## 3. Order: what must be in place before `check_docs.py` (body check B3; close-body lane, 2026-12-17; updated by the close-docs lane, section 5, the close5-guide lane, section 6, and the seal of the last round, section 8, all 2026-12-17)

`check_docs.py` compares figures in the documents with the other packages' own records, so it passes only on a tree where
**all** of the following are already done, in this order (the landing order: design first, docs last):

1. Design: APPLY steps 0 and 1 (`../design/REGENERATE.md`): `design/spec.json` label "C", `MASTER_SPEC.md`, `budgets.py`
   and its saved report `design/budgets-report.txt` (since 2026-12-17 `check_docs.py` reads the `budgets.py` counts there).
2. Protocol 2.1: `../protocol/protocol.diff`, then its three generators run from `protocol/`: `python3 gen_limits.py`,
   `python3 gen_messages.py`, `python3 gen_vectors.py` (they write `limits.json`, `messages.json`, `vectors.json` and
   `MESSAGES.md`, which the documents quote).
3. Firmware: `../firmware/firmware.diff` (its `VERIFICATION.md` is the record of the brain-lost time and the test count).
4. Brain and its two design patches: `../../proposals-mind/poses_brain.diff`, `../../proposals-mind/expressions.diff`,
   `../brain/brain.diff`, `../brain/persona_STOP_DESIGN.diff` (`brain/VERIFICATION.md` is the record of the brain test count).
4b. Persona and integration: `../persona/persona.diff`, `../integration/integration.diff` (`integration/VERIFICATION.md`
   section C is the record of the integration figures STATUS.md quotes; since 2026-12-17 `check_docs.py` reads it there).
5. CAD, drawings and simulation, with their generated outputs: `cad.diff` and `cad/out/*.json`, `cad/CHECK_REPORT.md`,
   `cad/PRINT_GUIDE.md`; `drawings.diff` and `drawings/check-report.json`; `sim.diff` and `sim/results/`, `sim/SIM_REPORT.md`
   (each package's REGENERATE.md).
6. Then this bundle (section 1), `bom.py`, `gen_risks.py`, and last `check_docs.py`.

**Without steps 2 to 4b** (design, cad, drawings, sim and docs only) `check_docs.py` prints `RESULT: FAIL` (exit 1) with exactly
these 10 lines (run 2026-12-17 22:41 UTC on a fresh copy of the official tree with this bundle, `3cff3594...`:
`logs/close5_seal_docs_check_bodyonly.log`; regex texts shortened here):

```
FAIL measured figure: SAFETY_AND_COMPLIANCE.md: 'brain lost to seated 1,270 ms in simulation': cannot read firmware brain-lost time (firmware/VERIFICATION.md) (...)
FAIL measured figure: STATUS.md: 'protocol 2.1 for revision C; 334 tests passed': protocol test count (protocol/VERIFICATION.md) is 258 in the result files
FAIL measured figure: STATUS.md: '187 of 187 tests with memory-error detectors': cannot read firmware test count (firmware/VERIFICATION.md) ('firmware/VERIFICATION.md: no full-suite (`ctest`) row')
FAIL measured figure: STATUS.md: 'Brain lost to seated 1,270 ms in simulation': cannot read firmware brain-lost time (firmware/VERIFICATION.md) (...)
FAIL measured figure: STATUS.md: 'revision C, 1377 tests passed': brain test count (brain/VERIFICATION.md) is 1223 in the result files
FAIL measured figure: STATUS.md: '82 of 82 scenarios agree': cannot read integration differential scenarios (integration/VERIFICATION.md, section C) (...)
FAIL measured figure: STATUS.md: 'brain lost to seated 994.1 / 973.8 / 1,285.2 ms': cannot read integration brain-lost times (integration/VERIFICATION.md, section C) (...)
FAIL figure: SAFETY_AND_COMPLIANCE.md: time 1270 ms in '1,270 ms'
FAIL figure: STATUS.md: time 1270 ms in '1,270 ms'
FAIL figure: STATUS.md: time 1285.2 ms in '1,285.2 ms'
```

(counts: figures 1,026 with FAIL 3; labelled 232, 0 mismatches; measured 74, 7 mismatches; decisions 38, 0 mismatches). With every
bundle except integration (step 4b's integration.diff reversed on the landed tree of the proof) it prints the two integration lines and
the `1285.2 ms` figure line (`logs/close5_seal_docs_check_without_integration.log`). They are not document errors: the records they quote are not there yet. Run
`check_docs.py` again after step 4b.

**With every bundle as it is in the repository on 2026-12-17 at the seal of the last closing round** (design.diff `2f0bc504...`,
protocol.diff `8ba071ea...`, firmware.diff `48755390...`, brain.diff `3b852c28...`, persona.diff `230713a8...`, integration.diff
`19277d19...`, cad.diff `6d6cf242...`, drawings.diff `b3e7bc70...`, sim.diff `29b6bdd0...`) `check_docs.py` prints `RESULT: PASS` and
`test_check_docs.py` 68 passed (section 8). The four lines that failed with the earlier `docs.diff` (`9b0231d2...`: simulation tests
"53 (51 pass" twice, the firmware count not readable, brain 1359) are closed, as are the three of `cb2d2e84...` before it (protocol
333, firmware "180 of 180", brain 1320). If one of those bundles changes again, its record moves and
`check_docs.py` fails on the STATUS.md line that quotes it: set that line to the record, then the counts line of STATUS.md to the
counts `check_docs.py` prints, re-run both checks and re-make `docs.diff` with the command in `REPORT.md` section 1.

## 4. Changes of 2026-12-17 (close-body lane)

(Record of that round; superseded by sections 5 and 6.)

`docs.diff` changed in one line: STATUS.md "Simulation tests: 50 (48 pass, 2 expected failures)" is now "53 (51 pass, 2
expected failures)", because the sim bundle gained three report tests (body check B4; `check_docs.py` reads the count from
`sim/VERIFICATION.md`, whose current record now says 51 passed, 2 xfailed). `docs.diff`: 23 files, 322,448 bytes, sha256
`cb2d2e848a322597423e797a8bcb3c014f9c47ba947ccd1e34ac1506d4c5c1c8` (was `ac6c325c...`). `base.sha256` unchanged (25 files;
`sha256sum -c` on the base copy: exit 0). `bom.py`, `bom.py --check`, `gen_risks.py`: as in section 2, byte-identical outputs.

## 5. Changes of 2026-12-17 (close-docs lane: the bundle re-made after the last mind bundles)

(Record of that round; its `docs.diff` `9b0231d2...` and its figures 73 and 65 are superseded by section 6.)

`docs.diff` re-made against the untouched base (`diff -ruN -x __pycache__ -x .pytest_cache a/docs b/docs`): **23 files (the
same list), 331,407 bytes, sha256 `9b0231d26141300b313a7ce52f8535946288e6474ff1f89a2eced215328da287`** (was `cb2d2e84...`,
322,448 bytes). `base.sha256` unchanged (25 files; `sha256sum -c` exit 0 on the official tree). Five files differ from the
`cb2d2e84` result (`logs/close_docs_change_vs_cb2d2e84.diff`): STATUS.md, README.md, VERIFICATION.md, check_docs.py,
test_check_docs.py. BOM.md, BOM.csv and RISKS.md regenerate byte-identical.

Section 1 now prints: `sha256sum -c` exit 0; dry run 23 "checking file" lines, exit 0; apply exit 0, no `.rej` or `.orig`.
Section 2 now prints: `bom.py` and `gen_risks.py` as before; `check_docs.py` "TOTAL figures: 1026 ... FAIL 0", labelled 232
mismatches 0, measured 73 mismatches 0, decisions 38 mismatches 0, `RESULT: PASS`; `test_check_docs.py` **65 passed** (about 45 s).
Proof on a fresh copy of the official tree with every bundle in the order of `../LANDING.md`: `logs/close_docs_landing_proof.log`,
`logs/close_docs_check_docs_fresh.log`, `logs/close_docs_test_check_docs_fresh.log`. What changed and why: `REPORT.md` section 8.

## 6. Changes of 2026-12-17 (close5-guide lane: the last closing round)

`docs.diff` re-made against the untouched base (`diff -ruN -x __pycache__ -x .pytest_cache a/docs b/docs`): **23 files (the
same list), 339,188 bytes, sha256 `64161fb8b164f8314687dc353f3757e3554001c0dd7bf956723afcd2ca74464c`** (was `9b0231d2...`,
331,407 bytes). `base.sha256` unchanged (25 files; `sha256sum -c` exit 0 on the official tree). Five files differ from the
`9b0231d2` result (`logs/close5_docs_change_vs_9b0231d2.diff`): STATUS.md, README.md, VERIFICATION.md, check_docs.py,
test_check_docs.py. BOM.md, BOM.csv and RISKS.md regenerate byte-identical.

Section 1 now prints: `sha256sum -c` exit 0; dry run 23 "checking file" lines, exit 0; apply exit 0, no `.rej` or `.orig`.
Section 2 now prints: `bom.py` and `gen_risks.py` as before; `check_docs.py` "TOTAL figures: 1026 ... FAIL 0", labelled 232
mismatches 0, measured **74** mismatches 0, decisions 38 mismatches 0, `RESULT: PASS`; `test_check_docs.py` **68 passed** (43.5 s
in the proof). Section 3: the same 10 lines without the mind bundles (two of them now read "no full-suite (`ctest`) row" and
"1370"), the same 3 without integration. Proof on a fresh copy of the official tree, every bundle in the order of `../LANDING.md`,
the heavy steps included: `logs/close5_docs_landing_proof.log` (the whole run; the documents steps 11 and 12 at its end),
`logs/close5_docs_check_docs_fresh.log`, `logs/close5_docs_test_check_docs_fresh.log`. What changed and why: `REPORT.md`, last
section.

## 7. Changes of 2026-12-17 (close5-fix-body lane: the design check's count followed)

The design check gained 11 lines (body re-check B201 and B205: `budgets.py` 583 PASS, 5 WARN, 0 FAIL, was 572), so STATUS.md's
design line, which `check_docs.py` reads against `design/budgets-report.txt`, now says 583, and the D10 test of
`test_check_docs.py` looks for 583 and plants the stale 572. Nothing else changed. `docs.diff` re-made against the untouched base
(`diff -ruN -x __pycache__ -x .pytest_cache a/docs b/docs`): **23 files (the same list), 339,188 bytes (the same size), sha256
`31e37215df38f0a4f032a1f87c502efdebf8ba47c586171f706be673bb4084e8`** (was `64161fb8...`); the two changed lines are in
`logs/close5_fix_body_docs_change_vs_64161fb8.diff`. `base.sha256` unchanged.

Sections 1 and 2 print what they printed before: 23 "checking file" lines; "wrote RISKS.md with 19 risks"; `bom.py --check` exit
0; `check_docs.py` 1,026 / 232 / 74 / 38, 0 mismatches, `RESULT: PASS`; `test_check_docs.py` 68 passed (58.0 s). With the
earlier `64161fb8...` on the same tree `check_docs.py` fails on one line, "STATUS.md: '`budgets.py`: PASS, 572 checks passed ...':
design budgets.py counts (design/budgets-report.txt) is 583 in the result files". Section 3's counts without the mind bundles
were not re-run: this change touches only the design line, which reads the file landing step 1 writes. Proof on a fresh copy of
the official tree, every bundle in the order of `../LANDING.md` (heavy mind steps not repeated):
`../design/logs/close5_fix_body_fresh_proof.log`, `logs/close5_fix_body_check_docs_fresh.log`,
`logs/close5_fix_body_test_check_docs_fresh.log`, `logs/close5_fix_body_check_docs_with_64161fb8.log`.

## 8. Changes of 2026-12-17 (seal of the last closing round: the brain count followed)

The brain bundle was re-made after section 7 (CHECK-MIND M602: `brain.diff` `3b852c28...`, 1377 tests, was 1370), so
STATUS.md's brain line, which `check_docs.py` reads against `brain/VERIFICATION.md`, now says "revision C, 1377 tests passed",
and the D7 test of `test_check_docs.py` looks for 1377 and plants the stale 1370 (was 1370 and 1359). Nothing else changed
(CHECK-MIND M701; body re-check B301 is the corrected bundle list of section 3). `docs.diff` re-made against the untouched base
(`diff -ruN -x __pycache__ -x .pytest_cache a/docs b/docs`, the other 21 files with their earlier dates so that their headers stay
the same): **23 files (the same list), 339,188 bytes (the same size), sha256
`3cff3594e4c7e23063d7918ee1898553d39b219d0a2620fd1af9dff38b3432ac`** (was `31e37215...`, which this lane first reproduced byte for
byte from the base); the changed lines are in `logs/close5_seal_docs_change_vs_31e37215.diff`. `base.sha256` unchanged.

Sections 1 and 2 print what they printed before: 23 "checking file" lines; "wrote RISKS.md with 19 risks"; `bom.py --check` exit 0;
`check_docs.py` 1,026 / 232 / 74 / 38, 0 mismatches, `RESULT: PASS`; `test_check_docs.py` 68 passed (44.0 s). With `31e37215...`
on the same landed tree `check_docs.py` fails on exactly one line, "STATUS.md: 'revision C, 1370 tests passed': brain test count
(brain/VERIFICATION.md) is 1377 in the result files"; with `64161fb8...` on two (that line and the design count 572 against 583).
The fix removed once (STATUS.md's brain line put back to 1370 on the landed tree): `check_docs.py` RESULT: FAIL on that line, and
`test_check_docs.py` 2 failed, 66 passed (`test_clean_copy_passes` and `test_planted_error_fails[D7 brain test count]`); restored:
PASS. Section 3 re-run with this bundle: the same 10 lines without the mind bundles (the brain line now quotes 1377), the same 3
without integration. Proof on a fresh copy of the official tree, every bundle in the order of `../LANDING.md`, the heavy steps
included (`../LANDING.md`, "Proof", seal addendum): `logs/close5_seal_landing_proof.sh` and `.log`,
`logs/close5_seal_check_docs_fresh.log`, `logs/close5_seal_test_check_docs_fresh.log`, `logs/close5_seal_check_docs_with_31e37215.log`,
`logs/close5_seal_check_docs_with_64161fb8.log`, `logs/close5_seal_mutation_check_docs.log`,
`logs/close5_seal_mutation_test_check_docs.log`, `logs/close5_seal_docs_bodyonly.sh` and `.log`.
