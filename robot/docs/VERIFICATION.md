# Verification

Everything below was run in this container (Linux x86-64, Python 3.13.18, standard library only), from `robot/docs/`. No image was produced, so no visual check was needed. Nothing here involves hardware; every robot figure quoted in the documents is a spec estimate, a research-brief figure, or a simulation result, labelled as such. Not tested on hardware.

## 1. Commands and their real output (trimmed)

### `python3 bom.py`

```
prototype total USD 1360.84 == spec 1360.84: OK
  group Brain and electronics: 494.45 OK
  group Power and dock: 217.94 OK
  group Actuators: 404.45 OK
  group Structure and finish: 244.00 OK
wade total USD 1336.94 == spec 1336.94: OK
production materials USD 575 == spec 575: OK
contribution at three landed costs matches spec: OK; unverified lines 37/37
wrote BOM.csv and BOM.md
```

These assertions passed. Each of the 37 prototype lines and 10 Wade lines equals quantity times unit price. The lines add to the four spec group totals and to `price.prototype_bom_usd`. The first-unit budget of USD 1,565 equals the total plus 15% (within USD 1). The 17 production lines add to USD 575, and subtotal and ex-works follow. Contribution equals retail less landed less the per-unit costs at all three freight cases.

### `python3 gen_risks.py`

```
wrote RISKS.md with 19 risks
```

### `python3 check_docs.py`

```
spec numbers indexed: 554; source numbers: 991; derived: 21
...
TOTAL figures: 412  spec 356  source 55  derived 1  spec/source 0  FAIL 0
labelled key figures checked against named spec fields: 28, mismatches 0
RESULT: PASS
```

What the per-document lines mean is in the README's description of `check_docs.py`. On the first run it reported 1 figure failure, 6 text failures and 8 key-figure mismatches. The fixes:

- The million-unit range "USD 0.5M-3M" was read as 500,000. The parser was fixed, because the sources use the same short form.
- The model-identifier test matched the research brief's file name `04-claude-integration.md` inside links. Link targets are now ignored.
- Eight key-figure mismatches were all false positives of loose patterns. Examples: "section 3.3 What" read as 3.3 Wh; "hard cap | 2,540 g" across a table cell; "contribution only at USD 1,499". The patterns were tightened.
- Allowed values were added only where the spec itself states them: the Wade kit's USD 1,250, USD 2,000 and USD 850, the USD 1,299 cost-down price, and the open decision's USD 1,399.

No document figure was changed to make the check pass. After this file was written, the checker flagged the deliberate errors quoted in the negative test below. VERIFICATION.md is therefore excluded from the figure and key-figure scans; its links and text are still checked. The final run printed `RESULT: PASS` with exit code 0.

### Negative test of the checker

A scratch file (outside this directory) with deliberate errors: design mass 2,610 g, hard cap 2,900 g, mixed-use runtime 5.1 h, retail USD 1,599, 61 Wh, contribution USD 480, brake margin 3.4, USD 12,345, a link to `../nowhere/`, and a model name. Output:

```
labelled key figures checked against named spec fields: 7, mismatches 7
FAIL figure: BAD.md: price 12345  in 'USD 12,345'
FAIL link: BAD.md: ../nowhere/file.md
FAIL text: BAD.md:2: model identifier: ...
RESULT: FAIL
```

All 7 labelled errors, the unknown price, the bad link and the model name were caught. **The broad figure scan is weak.** Three errors were not flagged by it, because the same number occurs somewhere among the 554 spec and 991 source numbers or after a g/kg conversion: 2,610 g (matches the 2.61 price multiple read as kg), 3,333 g and 0.777 N-m. The labelled key-figure check is the strong one. The broad scan only catches numbers that occur nowhere in the sources.

### Table and header checks (one-off script, not kept)

- Every Markdown table row has the same number of cells as its header: 0 mismatches in 15 files.
- Each of the 13 documents contains "What this means for you" once.

### Size

```
du -sh robot/docs  ->  220K   (largest file BUILD_GUIDE.md, 20 kB)
```

## 2. What passed

- All `bom.py` assertions: totals equal the spec totals.
- `check_docs.py`: 412 figures found (356 in spec.json, 55 only in the briefs, MASTER_SPEC or the sim report, 1 derived, 0 unmatched). 28 labelled key figures match their named spec fields. All relative links resolve or point to sibling builders' directories. No model identifiers. Every legal date line in the four checked documents carries "confirm with counsel".

## 3. What was not checked, and why

- **Figures in table cells without a unit or "USD" prefix** are not extracted. Examples: the unit-economics table in BUSINESS.md, and the founders'-batch revenue and cash figures. Those were computed by hand from spec values. `check_docs.py` holds the same arithmetic in its `DERIVED` table, but cannot tie a bare table number to it.
- **Prose claims** (who does what, what a rule says) are checked only by reading against the sources while writing. No script checks them.
- **Legal dates and costs** are copied from research brief 05, which itself could not open most legal texts. They carry "confirm with counsel" and the brief's markers. Nothing legal was verified here; this is not legal advice.
- **Competitor prices and dates** are copied from briefs 01 and 06, with their markers. Nothing was re-checked online.
- **Sibling directories.** `firmware/` did not exist when the checks ran; links to it are accepted as sibling links. Their contents are not described, by design.
- **The ordering plan, the first-power-on order and the "decide by" dates** are this document set's recommendations, derived from the spec's plan. They are labelled as such and are not spec facts.

## 4. What was dropped

Nothing from the brief's list of 13 documents was dropped. Every hand-written document copies some spec figures, so after any change to `spec.json` the documents need a manual pass guided by `check_docs.py`.
