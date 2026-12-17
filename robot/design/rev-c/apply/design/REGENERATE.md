# Design files: how to install and regenerate (APPLY steps 0, 1 and 12)

The design files are **not** installed from `design.diff`. They are installed from `design/rev-c/` by the commands of `design/rev-c/APPLY.md` steps 0 and 1 below, and checked again at step 12. `design.diff` is for review only: it shows what these commands change against the untouched base (8 files: the 6 the commands write, plus `design/rev-c/budgets.py` and `design/rev-c/budgets-report.txt`, which the close-body lane changed in the repository on 2026-12-17, B1 and B2 of the body check) and it reproduces the result byte for byte on a copy of the base (`logs/design_diff_test.log`). On today's official tree those two `rev-c` files are already in their new state, so `patch` would refuse their hunks: use the commands, also because `merge_master.py` must build MASTER_SPEC.md from the spec.

The order of all ten bundles, this one first, is `../LANDING.md`. All paths are relative to `robot/`. Plain `python3` (no CAD or simulation environment needed). Nothing here is heavy: every command takes under 1 second.

## Before you start

1. Check that the official tree has not moved since this bundle was made:
   ```sh
   sha256sum -c design/rev-c/apply/design/base.sha256 | grep -v ': OK$'     # prints nothing
   ```
   `base.sha256` lists all 964 files under `design/` of the base copy (made 2026-12-16 00:1x UTC, after the install lead's re-check closure in `design/rev-c/`; not re-taken since). Six lines are expected to print (checked on the official tree on 2026-12-17, after the landing-guide lane), all `FAILED`, none an install input that the commands below must not see changed:
   - `design/rev-c/PROGRESS-install-lead.md`, `design/rev-c/PROGRESS-install-protocol.md`: progress files appended to after the copy;
   - `design/rev-c/evidence/recheck/tools/mut_lead.sh`: its private path was made a parameter (`L=${L:?...}`) after the copy (body check B6);
   - `design/rev-c/budgets.py` and `design/rev-c/budgets-report.txt`: the close-body lane's B1 and B2 (2026-12-17); changed again by the close5-body lane (B101 to B103) and the close5-fix-body lane (B201, B205), both 2026-12-17; they must now be `161860a31fc648fe146f9eba5d917de5fb42e3e13309e4ea4328b6d9f96b0586` and `04c2e479245faa18446c6e8d42ce1543adc66ccf5bbbdfa36d27762c1909dfad`;
   - `design/rev-c/APPLY.md`: the landing-guide lane added its first section, "Install from the prepared bundles", which points to `../LANDING.md` (2026-12-17).
   Files added since the base (progress files, the `apply/` bundles) do not print. If any other line prints, that file changed in the official tree after this bundle: look at the change before going on. In particular `design/spec.json` must be `3310815ddbdc7a787d3e2440093ed799e5405cbf230ae2d767597dc59dc1fc50` (official revision B) and `design/rev-c/spec.json` must be `9c21c9ebe5e6c8a4322801056c489dc643cd59da57803cd057a90feeb160c8ce` (candidate label).
2. Nobody else reads `design/spec.json` while you run steps 0 and 1 (APPLY "Before you start").

## Step 0. Freeze and back up (under 1 s)

```sh
git status                                   # clean tree, nobody else building (not run by me: no git in this stage)
cp design/spec.json      design/spec.revB.json
cp design/MASTER_SPEC.md design/MASTER_SPEC.revB.md
cp design/budgets.py     design/budgets.revB.py
cp protocol/limits.json  protocol/limits.revB.json
ls design/spec.revA.json                     # must stay: budgets.py compares the keel with it
```

**Expected:** the four copies exist; `ls` lists `design/spec.revA.json` (exit 0). Run: `logs/step0.log`.

## Step 1. Design files (about 1 s)

```sh
cd design/rev-c
python3 - <<'PY'
import json
s = json.load(open("spec.json"))
s["revision"] = "C"
json.dump(s, open("spec.json", "w"), indent=2, ensure_ascii=False); open("spec.json", "a").write("\n")
PY
python3 tools/merge_master.py spec.json MASTER_SPEC.md --report merge/merge_master.log
cd ../..
grep -n "not yet adopted\|candidate, not adopted\|revision C candidate" design/rev-c/MASTER_SPEC.md   # prints nothing
cp design/rev-c/spec.json       design/spec.json
cp design/rev-c/MASTER_SPEC.md  design/MASTER_SPEC.md
cp design/rev-c/budgets.py      design/budgets.py
cd design && python3 budgets.py --save && cd ..
```

(APPLY.md writes the label script with `EOF` as the here-document marker; it is the same script.)

**Expected** (run: `logs/step1.log`, `logs/step1_budgets.log`):
- `merge_master.py`: exit 0, "wrote MASTER_SPEC.md, 229807 bytes, 129 steps logged". The grep prints nothing (exit 1).
- sha256 after the step:
  - `design/spec.json` = `design/rev-c/spec.json` = `7c9fa276442d314586af05a4d58c400a8ea370070bc9c825b1998711a2ce1059`
  - `design/MASTER_SPEC.md` = `design/rev-c/MASTER_SPEC.md` = `7dde1882aa4a9ddc7d9f28195800c7db6f0fd785b37dd09a9904833b526215fb` (the same file the final-fix lane made)
  - `design/budgets.py` = `design/rev-c/budgets.py` = `161860a31fc648fe146f9eba5d917de5fb42e3e13309e4ea4328b6d9f96b0586` (262,596 bytes)
  - `design/budgets-report.txt` = `design/rev-c/budgets-report.txt` = `04c2e479245faa18446c6e8d42ce1543adc66ccf5bbbdfa36d27762c1909dfad` (78,722 bytes)
- `budgets.py`: exit 0, `RESULT: PASS (no failures; 5 warnings listed above)`: **583 PASS, 5 WARN, 0 FAIL** (457 before the close-body lane, 505 after it, 572 after the close5-body lane; the close5-fix-body lane added 11: one line for each of the 10 newly covered privacy parts (120 covered in all) and "privacy guard: no exclusion in PRIVACY_NOT_COVERED is also a covered part (each part is in one list only)", and the classified line now reads "... 120 parts covered, 656 text values and 166 other values", the exclusion line "336 exclusions"; before it the close5-body lane added 67: one line for each of the 65 newly covered privacy parts (110 covered in all), "sensor table names every sensor the checks below read by name (... all present)" and "privacy guard: every exclusion in PRIVACY_NOT_COVERED names a part that is in the spec (347 exclusions, each with its reason)"; the classified line then read "... 110 parts covered, 615 text values and 147 other values"). The other 575 check lines are byte for byte those of the close5-body lane. The warnings: Wade 2640 g (140 g over 2.5 kg); STS3250 at 12.6 V unconfirmed; the keel P1 change awaiting the lead's approval; the bill hides the camera's view below 12 degrees; knock held-force margin 0.26 N. Mass: roll-up 2379 g, design 2522 g; "keel interface: 0 of revision A's values changed outside the listed revision C change".

## Step 12. Finish (after every other package's step; under 1 s)

```sh
cd design && python3 budgets.py && cd ..          # still PASS (583 PASS); 5 warnings, or 4 once decision 19 is recorded
rm design/spec.revB.json design/MASTER_SPEC.revB.md design/budgets.revB.py protocol/limits.revB.json
```

**Expected:** `RESULT: PASS`, 583 PASS, 5 WARN, 0 FAIL (4 WARN and one INFO line if the lead has approved decision 19 as APPLY step 1 says); the four backups are gone. I ran the `budgets.py` line on the installed copy (exit 0, 0.6 s); I did not run the `rm` line, because the other packages' steps 2 to 11 have not run in this copy.

## Generated outputs (not in the diff as an install path)

| File | Made by | Expected |
|---|---|---|
| `design/rev-c/spec.json` (label "C") | step 1, label script | sha `7c9fa276...` |
| `design/rev-c/MASTER_SPEC.md`, `design/rev-c/merge/merge_master.log` | step 1, `merge_master.py` | sha `7dde1882...`; log unchanged byte for byte |
| `design/spec.json`, `design/MASTER_SPEC.md`, `design/budgets.py` | step 1, `cp` | as above |
| `design/budgets-report.txt` | step 1, `budgets.py --save` | sha `04c2e479...` (equal to `design/rev-c/budgets-report.txt`) |
| the four `*.revB.*` backups | step 0; removed at step 12 | copies of the official files |

No binary file in `design/` changes.

## Changes of 2026-12-17 (close-body lane)

`design/rev-c/budgets.py` gained the privacy guard (B1) and the fixed owner maximum (B2); `design/rev-c/budgets-report.txt`
was rewritten by its `--save`. Every expected result above that this changed: the base-check lines (one to five), the
sha256 of `budgets.py` (`4ca9bd64...` to `6e61894c...`) and of `budgets-report.txt` (`43fe1e9e...` to `47c32a5a...`),
457 to 505 PASS (steps 1 and 12), `design.diff` 6 to 8 files. Unchanged: `merge_master.py` "229807 bytes, 129 steps",
its log, the spec (`7c9fa276...`), MASTER_SPEC (`7dde1882...`), the five warnings, the last line
`RESULT: PASS (no failures; 5 warnings listed above)`. The full list of guide lines to correct, in this folder and in
`../LANDING-MIND.md`, is `logs/close_body_guide_changes.md`.

A field added later under a covered privacy part, or any changed word or figure there, makes `budgets.py` FAIL until the new
value is written into `APPROVED_PRIVACY_VALUES` (or `APPROVED_PRIVACY_TEXT`) in the same patch as the spec: see REPORT.md.

## Changes of 2026-12-17 (landing-guide lane)

Text only; no command, file or figure of the design step changed. The base check prints six lines, not five:
`design/rev-c/APPLY.md` gained its first section, "Install from the prepared bundles", which points to `../LANDING.md`
(the one order for all ten bundles). On a clean copy without cache folders the check also prints 24 "FAILED open or read"
lines for `__pycache__` and `.pytest_cache` files that `base.sha256` lists; they are not install inputs (`../LANDING.md`
step 0). Run on a fresh copy of the official tree: `../LANDING.md`, section "Proof".

## Changes of 2026-12-17 (close5-body lane)

`design/rev-c/budgets.py` widened its privacy guard (B101: 45 to 110 covered parts, 347 named exclusions with one reason
each, a check that no exclusion goes stale), pinned the wording of decisions 27 to 33 (B102) and gave a FAIL line, not a
Python error, for a non-number answer window or a renamed sensor (B103); `design/rev-c/budgets-report.txt` was rewritten by
its `--save`. Every expected result above that this changed: the base-check line for the two `rev-c` files (sha256 of
`budgets.py` `6e61894c...` to `1936715e...`, 201,747 to 255,661 bytes; of `budgets-report.txt` `47c32a5a...` to
`48bfedc6...`, 65,927 to 76,892 bytes), 505 to 572 PASS (steps 1 and 12), `design.diff` `5d6fd70a...` (622,518 bytes) to
`42d53677...` (755,398 bytes), still 8 files. Unchanged: `merge_master.py` "229807 bytes, 129 steps", its log, the spec
(`7c9fa276...`), MASTER_SPEC (`7dde1882...`), the five warnings, the last line
`RESULT: PASS (no failures; 5 warnings listed above)`. Run: `logs/step0.log`, `logs/step1.log`, `logs/step1_budgets.log`
(script `logs/scripts/steps01_close5.sh`), and on a fresh copy of the base `logs/close5_body_fresh_proof.log`. The full
list of guide lines to correct is `logs/close5_body_guide_changes.md`.

Renaming a part, sensor or decision in a later spec patch now needs the same name changed in `PRIVACY_NOT_COVERED` (or in
`PRIVACY_PARTS` and the approved values) in the same patch; otherwise `budgets.py` (after `merge_master.py`) prints two FAIL lines, "not classified"
for the new name and "names a part that is in the spec" for the old one (REPORT.md, "Deferred").

## Changes of 2026-12-17 (close5-fix-body lane: the last closing round)

`design/rev-c/budgets.py` covers 10 more privacy parts (body re-check B201: `brain.driver_order`, `sensors[touch_back]`,
`sensors[touch_grip_left]`, `sensors[touch_grip_right]`, `sensors[depth_8x8]`, `body_tools[go_to]`, `audio.speaker`,
`expression[Speaking]`, `realtime_controller.link_to_brain`, `risks[2]`; 60 approved values read from the candidate spec)
and fails when a name is both covered and excluded (B205; decision 27 left the exclusion line); the two exclusions that stay
(`undercarriages`, `safety_limits.brain_heartbeat`) say exactly why a sentence there is not a rule.
`design/rev-c/budgets-report.txt` was rewritten by its `--save`. Every expected result above that this changed: the
base-check line for the two `rev-c` files (sha256 of `budgets.py` `1936715e...` to `161860a3...`, 255,661 to 262,596 bytes;
of `budgets-report.txt` `48bfedc6...` to `04c2e479...`, 76,892 to 78,722 bytes), 572 to 583 PASS (steps 1 and 12),
`design.diff` `42d53677...` (755,398 bytes) to `2f0bc504...` (773,108 bytes), still 8 files. Unchanged: `merge_master.py`
"229807 bytes, 129 steps", its log, the spec (`7c9fa276...`), MASTER_SPEC (`7dde1882...`), the five warnings, the last line
`RESULT: PASS (no failures; 5 warnings listed above)`. Run: `logs/step0.log`, `logs/step1.log`, `logs/step1_budgets.log`
(script `logs/scripts/steps01_close5.sh`, unchanged), `logs/design_diff_test.log`, and on a fresh copy of the official tree
`logs/close5_fix_body_fresh_proof.log`. The guide lines that follow these numbers: `logs/close5_fix_body_guide_changes.md`.
