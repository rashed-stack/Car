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
