# Second independent check of the fix round (2026-12-18)

**In plain words.** The fix round changed only the landing record, and both changes are correct. No robot file,
test, limit, speed, guide or bundle changed after the landing ended (04:37:30 UTC). All the read-only checks still
pass on an exact copy of the official files. Verdict: **landed after fixes**. What is left is for the lead: the
commit, plus guide and test improvements that need a reviewed change. Cost: USD 0, about 10 minutes of light
computer work. Nothing ran on the robot and no paid model was called.

I took no part in the landing or in the earlier checks. Progress and logs are in the scratch folder `revc/stage3/recheck/`
(`PROGRESS-recheck.md`, `budgets.log`, `draw_check.log`, `check_docs.log`, `status_uall.txt`).

## The two findings marked fixed

| Finding | My command | Result |
|---|---|---|
| A01 (the record said the unseen set was "never opened") | `grep -n -i "never opened" LANDING-RECORD.md`; read `persona/tests/test_persona.py` lines 104-109; looked for other folder walks in the persona, brain, integration and docs tests and checks | No "never opened" left. Record lines 57-61 now say that `test_no_model_ids_outside_config` reads every text file under `persona/`, the unseen set included. The test does walk all of `persona/` (`rglob("*")`). No other test or check walks `persona/` (the other walks cover `risha_brain`, temporary folders, `drawings/` or two named persona subfolders). **Closed.** |
| A06 ("70 new files") | `git status --short -uall` and `git status --short`, both without heldout_r9 | 521 entries: 435 changed, 2 deleted, 84 new (69 outside `landing/`, 15 in it). Without `-uall`: 70 new entries. The record now says 70 entries = 81 files at the landing (69 + 12). **Closed.** (This page adds a 16th file in `landing/`.) |

## The fix round broke nothing

- **Nothing outside `landing/` changed after the landing.** `git status --short` (heldout_r9 left out) equals the
  landing's `git_status_after.txt` byte for byte. No file outside `landing/` has a change time after 04:37:30 UTC.
  The fixer re-ran no guide command, so no test step had to be repeated.
- **Every changed path is explained.** 521 paths differ from commit `5c07219` (437 changed or deleted, 84 new).
  445 are written by the bundles applied in the landing (207 paths) or come from the two archives (155 and 97 files).
  The other 76: design step 1 copies, label and `budgets.py --save` (6); this record folder (15);
  `drawings/make_all.py` outputs (49); the protocol generators (4); and the 2 old simulation results the guide deletes.
- **Read-only checks, run on an exact copy** (copy without heldout_r9; `diff -rq` against the official tree: no
  difference, before and after the checks):
  - `design/spec.json` and `design/rev-c/spec.json`: `7c9fa276...`. `MASTER_SPEC.md` `7dde1882...`, `budgets.py` `161860a3...`, report `04c2e479...`.
  - `budgets.py` (without `--save`): RESULT: PASS, 583 PASS, 5 WARN, 0 FAIL. The report file is unchanged.
  - Founder page `--check`: exit 0, the page is the same as a rebuild, byte for byte.
  - Drawings `check.py -v`: 155 passed, 0 failed, 0 warnings (width: spec 204 mm, model 204.4 mm).
  - `check_docs.py`: RESULT: PASS (1026 figures, 0 FAIL).
  - Model outputs 155 of 155 OK. Simulation outputs 97 of 97 OK.
  - Frozen sets: heldout_r7 and heldout_r8 unchanged. In heldout_r7b only `MANIFEST.sha256` changed (finding A02).
  - No `*.rej`, `*.orig`, `*.revB.*` backup, `*.bak`, `MUJOCO_LOG.TXT` or build folder.

## New findings

None.

## Still left (for the lead)

- The commit. Its message should name A01 (one persona test read the unseen set and passed) and A02 (3 re-freeze
  lines in the heldout_r7b list).
- Reviewed changes to the guides and tests: T01, T02, T03/A04, the persona test change for A01, and the "candidate"
  texts (A05).
- The paid checks of step 14 and anything on hardware. Neither is part of the landing.
