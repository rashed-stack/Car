# Docs bundle: how to apply and regenerate

Run from `robot/` on a tree where the earlier revision C bundles are already applied (design, cad, drawings, sim,
protocol, firmware, the two proposals-mind patches, brain and persona_STOP_DESIGN), with the generated outputs those
packages make (`cad/out/*.json`, `cad/CHECK_REPORT.md`, `cad/PRINT_GUIDE.md`, `drawings/check-report.json`,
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
| `python3 check_docs.py` | "TOTAL figures: 1024 ... FAIL 0", "labelled key figures ...: 232, mismatches 0", "measured figures ...: 73, mismatches 0", "founder decisions ...: 38, mismatches 0", "RESULT: PASS"; exit 0 | 0.6 s |
| `python3 -m pytest -q -p no:cacheprovider test_check_docs.py` | "60 passed" (58 planted wrong figures, the clean copy, the count check) | about 33 s |

If another package's record changes after this bundle (for example the brain test count in
`brain/VERIFICATION.md`), `check_docs.py` fails on the STATUS.md line that quotes it; update that line to the new
record, then the counts line in STATUS.md to the counts `check_docs.py` prints.

## 3. Order: what must be in place before `check_docs.py` (body check B3; close-body lane, 2026-12-17)

`check_docs.py` compares figures in the documents with the other packages' own records, so it passes only on a tree where
**all** of the following are already done, in this order (the landing order: design first, docs last):

1. Design: APPLY steps 0 and 1 (`../design/REGENERATE.md`): `design/spec.json` label "C", `MASTER_SPEC.md`, `budgets.py`.
2. Protocol 2.1: `../protocol/protocol.diff`, then its three generators run from `protocol/`: `python3 gen_limits.py`,
   `python3 gen_messages.py`, `python3 gen_vectors.py` (they write `limits.json`, `messages.json`, `vectors.json` and
   `MESSAGES.md`, which the documents quote).
3. Firmware: `../firmware/firmware.diff` (its `VERIFICATION.md` is the record of the brain-lost time and the test count).
4. Brain and its two design patches: `../../proposals-mind/poses_brain.diff`, `../../proposals-mind/expressions.diff`,
   `../brain/brain.diff`, `../brain/persona_STOP_DESIGN.diff` (`brain/VERIFICATION.md` is the record of the brain test count).
5. CAD, drawings and simulation, with their generated outputs: `cad.diff` and `cad/out/*.json`, `cad/CHECK_REPORT.md`,
   `cad/PRINT_GUIDE.md`; `drawings.diff` and `drawings/check-report.json`; `sim.diff` and `sim/results/`, `sim/SIM_REPORT.md`
   (each package's REGENERATE.md).
6. Then this bundle (section 1), `bom.py`, `gen_risks.py`, and last `check_docs.py`.

**Without steps 2 to 4** (design, cad, drawings, sim and docs only) `check_docs.py` prints `RESULT: FAIL` (exit 1) with exactly
these 7 lines (run 2026-12-17 on a fresh copy of the base: `logs/close_body_check_bodyonly.log`; the body check found the same):

```
FAIL measured figure: SAFETY_AND_COMPLIANCE.md: 'brain lost to seated 1,270 ms in simulation': cannot read firmware brain-lost time (firmware/VERIFICATION.md) (...)
FAIL measured figure: STATUS.md: 'protocol 2.1 for revision C; 333 tests passed': protocol test count (protocol/VERIFICATION.md) is 258 in the result files
FAIL measured figure: STATUS.md: '180 of 180 tests with memory-error detectors': cannot read firmware test count (firmware/VERIFICATION.md) (...)
FAIL measured figure: STATUS.md: 'Brain lost to seated 1,270 ms in simulation': cannot read firmware brain-lost time (firmware/VERIFICATION.md) (...)
FAIL measured figure: STATUS.md: 'revision C, 1320 tests passed': brain test count (brain/VERIFICATION.md) is 1223 in the result files
FAIL figure: SAFETY_AND_COMPLIANCE.md: time 1270 ms in '1,270 ms'
FAIL figure: STATUS.md: time 1270 ms in '1,270 ms'
```

(counts: figures 1,024 with FAIL 2; labelled 232, 0 mismatches; measured 73, 5 mismatches; decisions 38, 0 mismatches). They
are not document errors: the records they quote are not there yet. Run `check_docs.py` again after step 4.

**With the mind bundles as they are in the repository on 2026-12-17 06:2x UTC** (protocol.diff of 2026-12-16 10:54, firmware.diff
and brain.diff of 2026-12-16 23:31) `check_docs.py` still fails, on 3 STATUS.md lines, because those bundles' own records moved
after this bundle was made (`logs/close_body_check_with_mind_bundles.log`; `test_check_docs.py`: 59 passed, 1 failed, the
clean-copy test, for the same reason):

```
FAIL measured figure: STATUS.md: 'protocol 2.1 for revision C; 333 tests passed': protocol test count (protocol/VERIFICATION.md) is 334 in the result files
FAIL measured figure: STATUS.md: '180 of 180 tests with memory-error detectors': cannot read firmware test count (firmware/VERIFICATION.md) ("... no match for 'Full suite, Release with ASan \+ UBSan[^|\n]*\| (\d+) of (\d+) pass'")
FAIL measured figure: STATUS.md: 'revision C, 1320 tests passed': brain test count (brain/VERIFICATION.md) is 1344 in the result files
```

The mind-lane engineer was still changing those bundles at the time (brain 1359 tests and firmware 187 in its private copy).
So, **after the last firmware, brain and protocol bundles**: set the three STATUS.md lines to the counts their records then
state; for the firmware line, the record's row is now `| Full suite (`ctest`) | N of N pass (... Release with ASan + UBSan ...`,
which the reader in `check_docs.py` (`firmware_tests`) no longer matches, so either the firmware record keeps a row in the
old form or the reader is adapted to the new row (the same figure, read from the new label; not a looser check). Then update
the counts line of STATUS.md if `check_docs.py` prints other totals, re-run `check_docs.py` (expect `RESULT: PASS`) and
`test_check_docs.py` (expect 60 passed), and re-make `docs.diff`. The 1,270 ms brain-lost figure was read correctly from the
firmware record in this run (no FAIL line).

## 4. Changes of 2026-12-17 (close-body lane)

`docs.diff` changed in one line: STATUS.md "Simulation tests: 50 (48 pass, 2 expected failures)" is now "53 (51 pass, 2
expected failures)", because the sim bundle gained three report tests (body check B4; `check_docs.py` reads the count from
`sim/VERIFICATION.md`, whose current record now says 51 passed, 2 xfailed). `docs.diff`: 23 files, 322,448 bytes, sha256
`cb2d2e848a322597423e797a8bcb3c014f9c47ba947ccd1e34ac1506d4c5c1c8` (was `ac6c325c...`). `base.sha256` unchanged (25 files;
`sha256sum -c` on the base copy: exit 0). `bom.py`, `bom.py --check`, `gen_risks.py`: as in section 2, byte-identical outputs.
