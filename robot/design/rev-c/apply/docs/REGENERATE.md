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
| `python3 check_docs.py` | "TOTAL figures: 1026 ... FAIL 0", "labelled key figures ...: 232, mismatches 0", "measured figures ...: 73, mismatches 0", "founder decisions ...: 38, mismatches 0", "RESULT: PASS"; exit 0 | 0.6 s |
| `python3 -m pytest -q -p no:cacheprovider test_check_docs.py` | "65 passed" (62 planted wrong figures, the clean copy, the count check, the firmware-row check) | about 45 s |

If another package's record changes after this bundle (for example the brain test count in
`brain/VERIFICATION.md`), `check_docs.py` fails on the STATUS.md line that quotes it; update that line to the new
record, then the counts line in STATUS.md to the counts `check_docs.py` prints.

## 3. Order: what must be in place before `check_docs.py` (body check B3; close-body lane, 2026-12-17; updated by the close-docs lane, 2026-12-17, section 5)

`check_docs.py` compares figures in the documents with the other packages' own records, so it passes only on a tree where
**all** of the following are already done, in this order (the landing order: design first, docs last):

1. Design: APPLY steps 0 and 1 (`../design/REGENERATE.md`): `design/spec.json` label "C", `MASTER_SPEC.md`, `budgets.py`.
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
these 10 lines (run 2026-12-17 09:18 UTC on a fresh copy of the official tree with this bundle: `logs/close_docs_check_bodyonly.log`;
regex texts shortened here):

```
FAIL measured figure: SAFETY_AND_COMPLIANCE.md: 'brain lost to seated 1,270 ms in simulation': cannot read firmware brain-lost time (firmware/VERIFICATION.md) (...)
FAIL measured figure: STATUS.md: 'protocol 2.1 for revision C; 334 tests passed': protocol test count (protocol/VERIFICATION.md) is 258 in the result files
FAIL measured figure: STATUS.md: '187 of 187 tests with memory-error detectors': cannot read firmware test count (firmware/VERIFICATION.md) (...)
FAIL measured figure: STATUS.md: 'Brain lost to seated 1,270 ms in simulation': cannot read firmware brain-lost time (firmware/VERIFICATION.md) (...)
FAIL measured figure: STATUS.md: 'revision C, 1359 tests passed': brain test count (brain/VERIFICATION.md) is 1223 in the result files
FAIL measured figure: STATUS.md: '82 of 82 scenarios agree': cannot read integration differential scenarios (integration/VERIFICATION.md, section C) (...)
FAIL measured figure: STATUS.md: 'brain lost to seated 994.1 / 973.8 / 1,285.2 ms': cannot read integration brain-lost times (integration/VERIFICATION.md, section C) (...)
FAIL figure: SAFETY_AND_COMPLIANCE.md: time 1270 ms in '1,270 ms'
FAIL figure: STATUS.md: time 1270 ms in '1,270 ms'
FAIL figure: STATUS.md: time 1285.2 ms in '1,285.2 ms'
```

(counts: figures 1,026 with FAIL 3; labelled 232, 0 mismatches; measured 73, 7 mismatches; decisions 38, 0 mismatches). With every
bundle except integration (step 4b's integration.diff left out) it prints the two integration lines and the `1285.2 ms` figure line
(`logs/close_docs_check_without_integration.log`). They are not document errors: the records they quote are not there yet. Run
`check_docs.py` again after step 4b.

**With every bundle as it is in the repository on 2026-12-17 09:20 UTC** (protocol.diff `8ba071ea...`, firmware.diff `4015cca9...`,
brain.diff `a41d9cb8...`, persona.diff `e4d09c67...`, integration.diff `19277d19...`) `check_docs.py` prints `RESULT: PASS` and
`test_check_docs.py` 65 passed (section 5). The three STATUS.md lines that failed with the earlier `docs.diff` (`cb2d2e84...`:
protocol 333, firmware "180 of 180", brain 1320) are closed. If one of those bundles changes again, its record moves and
`check_docs.py` fails on the STATUS.md line that quotes it: set that line to the record, then the counts line of STATUS.md to the
counts `check_docs.py` prints, re-run both checks and re-make `docs.diff` with the command in `REPORT.md` section 1.

## 4. Changes of 2026-12-17 (close-body lane)

`docs.diff` changed in one line: STATUS.md "Simulation tests: 50 (48 pass, 2 expected failures)" is now "53 (51 pass, 2
expected failures)", because the sim bundle gained three report tests (body check B4; `check_docs.py` reads the count from
`sim/VERIFICATION.md`, whose current record now says 51 passed, 2 xfailed). `docs.diff`: 23 files, 322,448 bytes, sha256
`cb2d2e848a322597423e797a8bcb3c014f9c47ba947ccd1e34ac1506d4c5c1c8` (was `ac6c325c...`). `base.sha256` unchanged (25 files;
`sha256sum -c` on the base copy: exit 0). `bom.py`, `bom.py --check`, `gen_risks.py`: as in section 2, byte-identical outputs.

## 5. Changes of 2026-12-17 (close-docs lane: the bundle re-made after the last mind bundles)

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
