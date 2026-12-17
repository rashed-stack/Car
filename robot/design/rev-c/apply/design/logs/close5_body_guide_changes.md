# Guide lines made stale by the close5-body lane (2026-12-17)

What changed: `design/rev-c/budgets.py` (privacy guard widened, decisions 27 to 33 pinned, two FAIL messages instead of
Python errors) and its `budgets-report.txt`; the simulation report text (B104) with one new sim test. The spec did not
change (`design/rev-c/spec.json` `9c21c9eb...`, `7c9fa276...` when labelled). Every figure below comes from a command run
on 2026-12-17 (logs named in `../REPORT.md`, section "closing stage 2, last round").

Old and new values:

| Item | Old | New |
|---|---|---|
| `design/rev-c/budgets.py` (= `design/budgets.py` after step 1) | `6e61894c84e1...` (201,747 bytes) | `1936715ebca86ed23597ecf400e3efa8209d90240cc3d388327e3775a1c188d5` (255,661 bytes) |
| `design/rev-c/budgets-report.txt` (= `design/budgets-report.txt`) | `47c32a5a91f3...` (65,927 bytes) | `48bfedc65a3d1cb75a1e2780851484c3635e8e9115e6e378d9df13ae9d3d582a` (76,892 bytes) |
| `budgets.py` count (steps 1 and 12) | 505 PASS, 5 WARN, 0 FAIL | **572 PASS**, 5 WARN, 0 FAIL (last line unchanged: `RESULT: PASS (no failures; 5 warnings listed above)`) |
| `design.diff` | `5d6fd70a...`, 622,518 bytes, 8 files | `42d53677be869e6438a40a9c619f3fdce70551d5dc145c8f748c6d445e3ef826`, 755,398 bytes, 8 files |
| `sim.diff` | `fc5b2cf8...`, 280,296 bytes, 18 files | `29b6bdd0abe0fcab2905f12aec8de3c6b1ab51f753989d29987b78306935f92e`, 284,317 bytes, 18 files |
| sim outputs archive | `scratchpad/revc/close-body/sim-outputs-revC-close.tar.gz`, `fe24c61b...`, 3,256,336 bytes | `scratchpad/revc/close5-body/sim-outputs-revC-close5.tar.gz`, `2807154223509a8f87d3d32ef74887e4543742b4c211869ff31a8552b7c9effc`, 3,253,730 bytes, 97 files (per-file list still 97 OK) |
| `sim/SIM_REPORT.md` | `1f189933...` | `214767d5378381050d6fa57d382f2eed9a7e5c15f3c9e8463c064ef41866cf37` (7 rows reworded; counts 214 / 32 / 25 / 1 and stamp 0 of 52 unchanged) |
| sim tests | 51 passed, 2 xfailed (53 tests) | **52 passed, 2 xfailed** (54 tests) |

Unchanged: merge_master "229807 bytes, 129 steps logged" and its log, spec `7c9fa276...`, MASTER_SPEC `7dde1882...`, the
five warnings, the cad and drawings bundles' files and outputs (155 of 155; 155 passed), every mind bundle.

## design/REGENERATE.md (this folder; already corrected in this bundle)

- "Before you start", base-check line for `design/rev-c/budgets.py` and `budgets-report.txt`: must now be `6e61894c...` and
  `47c32a5a...` -> `1936715e...` and `48bfedc6...` (still six lines print, the same files).
- Step 1 expected sha256: `design/budgets.py` = `design/rev-c/budgets.py` `6e61894c...` (201,747 bytes) -> `1936715e...`
  (255,661 bytes); `design/budgets-report.txt` `47c32a5a...` (65,927 bytes) -> `48bfedc6...` (76,892 bytes).
- Step 1 count: "505 PASS, 5 WARN, 0 FAIL" -> "572 PASS, 5 WARN, 0 FAIL", with the reason for the 67 new lines.
- Step 12 comment "still PASS (505 PASS)" and its Expected "505 PASS" -> 572.
- "Generated outputs" table: `budgets-report.txt` sha `47c32a5a...` -> `48bfedc6...`.
- New section "Changes of 2026-12-17 (close5-body lane)". The close-body lane's section keeps its own (then true) figures.

## sim/REGENERATE.md (already corrected in this bundle)

- `sim.diff` sha256 and size: `fc5b2cf8...` (280,296 bytes) -> `29b6bdd0...` (284,317 bytes), 18 files.
- Section 3 table row 1: "with this bundle's three report tests it prints 51 passed, 2 xfailed" -> "four report tests ...
  52 passed, 2 xfailed" (`logs/sim_close5_body.log`).
- Section 4: archive `close-body/sim-outputs-revC-close.tar.gz` `fe24c61b...` (3,256,336 bytes) ->
  `close5-body/sim-outputs-revC-close5.tar.gz` `28071542...` (3,253,730 bytes); `SIM_REPORT.md` `1f189933...` -> `214767d5...`;
  the working tree `close-body/robot/sim/` -> `close5-body/robot/sim/`.
- New bullet in section 2 (close5-body lane) and a fresh-proof sentence (`logs/close5_body_fresh_proof.log`).

## LANDING.md (not edited by this lane; to correct)

- Step table, row 10 (line 72): "stamp 0 of 52; 51 passed, 2 xfailed" -> "stamp 0 of 52; 52 passed, 2 xfailed".
- Step 10 text (line 131): the sim tests "51 passed, 2 xfailed" -> "52 passed, 2 xfailed".
- Step 10 needs the new archive path and sha (it points to `sim/REGENERATE.md` section 4, which now names
  `close5-body/sim-outputs-revC-close5.tar.gz` `28071542...`). Its per-file list is still 97 files.
- Proof table row "1 design" (line 230): "505 PASS, 0 FAIL ... budgets.py `6e61894c...` (201,747 bytes); budgets-report.txt
  `47c32a5a...` (65,927 bytes)" -> "572 PASS, 0 FAIL ... `1936715e...` (255,661 bytes); `48bfedc6...` (76,892 bytes)". This
  row records a proof run, so it may instead keep its figures with a note that the re-made bundle now gives the new ones.
- Proof table row "10 sim results" (line 239): "archive `fe24c61b...` ... 51 passed, 2 xfailed" -> "archive `28071542...`
  ... 52 passed, 2 xfailed" (same note as above).
- "What this proof changed in the guides" (line 259): "the 505 PASS count" (of LANDING-MIND) -> 572.
- Addendum (line 265): "9 and 10 (97 of 97, stamp 0 of 52, 51 passed 2 xfailed)" -> "52 passed 2 xfailed" (proof record; same
  note).
- Step 11 and the addendum's `check_docs.py` RESULT: PASS and `test_check_docs.py` 65 passed hold only once the docs bundle
  is re-made (below); with today's `docs.diff` `check_docs.py` prints two FAIL lines for the STATUS.md sim line ("sim pytest
  counts is 54 ... is 52 in the result files"; `logs/close5_body_fresh_proof.log`, `logs/close5_body_check_docs.log`).

## LANDING-MIND.md steps 0 and 1 (not edited by this lane; to correct)

- Step 0: nothing changes (it checks the mind bundles only; the design base check is in `design/REGENERATE.md`).
- Step 1, Expected (lines 86 and 87): "(505 PASS, 5 WARN, 0 FAIL since the body lane's privacy guard of 2026-12-17; 457 PASS
  before it)" -> "(572 PASS, 5 WARN, 0 FAIL since the close5-body lane's wider privacy guard of 2026-12-17; 505 before it,
  457 before the body lane's guard)". The printed last line, "RESULT: PASS (no failures; 5 warnings listed above)", the
  merge line and the spec sha256 `7c9fa276...` are unchanged, so the commands' visible output is still what step 1 promises.
- The proof sections (lines 287 to 344) quote no PASS count or budgets hash except the description that step 1 copies "the body
  lane's new `design/rev-c/budgets.py`": it now copies the close5-body lane's (`1936715e...`).

## The docs bundle (not edited by this lane; to re-make)

`docs/STATUS.md` as `docs.diff` writes it quotes both changed counts:
- design line: "`budgets.py`: PASS, 505 checks passed, 5 known warnings, 0 failures" -> "572 checks passed". `check_docs.py`
  does not check this figure (no FAIL for it in the fresh proof), so only reading finds it stale.
- sim line: "Simulation tests: 53 (51 pass, 2 expected failures)" -> "Simulation tests: 54 (52 pass, 2 expected failures)".
  `check_docs.py` reads the first "N passed, M xfailed" of `sim/VERIFICATION.md`, now "52 passed, 2 xfailed", and fails:
  "FAIL measured figure: STATUS.md: 'Simulation tests: 53 (51 pass, 2 expected failures': sim pytest counts is 54 in the
  result files" and the same with "is 52".
- In the same fresh run `check_docs.py` also printed five FAIL lines about the firmware, brain and integration records
  (firmware test count and integration section C not found, brain 1368 tests against STATUS 1359, the brain-lost time
  1,285.2 ms). They come from the mind bundles as they are in the official `apply/` today (my run applied protocol, firmware,
  poses_brain, expressions, brain and persona_STOP_DESIGN, not the integration and persona bundles); this lane changed none
  of those files. Whoever re-makes the docs bundle must re-run it on the full landing order (`LANDING.md` step 11).
- `docs/REGENERATE.md` and `docs/REPORT.md` quote 505 and 51 / 53 in their own dated sections; those that state the expected
  result must move with them, and `docs.diff`, its sha256 and the docs logs must be re-made.
