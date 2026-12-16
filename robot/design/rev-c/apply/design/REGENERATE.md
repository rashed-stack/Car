# Design files: how to install and regenerate (APPLY steps 0, 1 and 12)

The design files are **not** installed from `design.diff`. They are installed from `design/rev-c/` by the commands of `design/rev-c/APPLY.md` steps 0 and 1 below, and checked again at step 12. `design.diff` is for review only: it shows what these commands change (6 files) and it reproduces the result byte for byte (`logs/design_diff_test.log`), but use the commands, because `merge_master.py` must build MASTER_SPEC.md from the spec.

All paths are relative to `robot/`. Plain `python3` (no CAD or simulation environment needed). Nothing here is heavy: every command takes under 1 second.

## Before you start

1. Check that the official tree has not moved since this bundle was made:
   ```sh
   sha256sum -c design/rev-c/apply/design/base.sha256 | grep -v ': OK$'     # prints nothing
   ```
   `base.sha256` lists all 964 files under `design/` of the base copy (made 2026-12-16 00:1x UTC, after the install lead's re-check closure in `design/rev-c/`). One line is expected to print: `design/rev-c/PROGRESS-install-lead.md: FAILED` (the install lead's progress file, appended to after the copy; not an input). If any other line prints, that file changed in the official tree after this bundle: look at the change before going on. In particular `design/spec.json` must be `3310815ddbdc7a787d3e2440093ed799e5405cbf230ae2d767597dc59dc1fc50` (official revision B) and `design/rev-c/spec.json` must be `9c21c9ebe5e6c8a4322801056c489dc643cd59da57803cd057a90feeb160c8ce` (candidate label).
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
  - `design/budgets.py` = `4ca9bd64e6625e3cdbc33503e44454cac16a89962bf773a6f611e09053b38742`
  - `design/budgets-report.txt` = `43fe1e9e0a42c6f8a352a612923350f4ec79c440fcfd431dd32d3779c65681f2`
- `budgets.py`: exit 0, `RESULT: PASS (no failures; 5 warnings listed above)`: **457 PASS, 5 WARN, 0 FAIL**. The warnings: Wade 2640 g (140 g over 2.5 kg); STS3250 at 12.6 V unconfirmed; the keel P1 change awaiting the lead's approval; the bill hides the camera's view below 12 degrees; knock held-force margin 0.26 N. Mass: roll-up 2379 g, design 2522 g; "keel interface: 0 of revision A's values changed outside the listed revision C change".

## Step 12. Finish (after every other package's step; under 1 s)

```sh
cd design && python3 budgets.py && cd ..          # still PASS (457 PASS); 5 warnings, or 4 once decision 19 is recorded
rm design/spec.revB.json design/MASTER_SPEC.revB.md design/budgets.revB.py protocol/limits.revB.json
```

**Expected:** `RESULT: PASS`, 457 PASS, 5 WARN, 0 FAIL (4 WARN and one INFO line if the lead has approved decision 19 as APPLY step 1 says); the four backups are gone. I ran the `budgets.py` line on the installed copy (exit 0, 0.6 s); I did not run the `rm` line, because the other packages' steps 2 to 11 have not run in this copy.

## Generated outputs (not in the diff as an install path)

| File | Made by | Expected |
|---|---|---|
| `design/rev-c/spec.json` (label "C") | step 1, label script | sha `7c9fa276...` |
| `design/rev-c/MASTER_SPEC.md`, `design/rev-c/merge/merge_master.log` | step 1, `merge_master.py` | sha `7dde1882...`; log unchanged byte for byte |
| `design/spec.json`, `design/MASTER_SPEC.md`, `design/budgets.py` | step 1, `cp` | as above |
| `design/budgets-report.txt` | step 1, `budgets.py --save` | sha `43fe1e9e...` |
| the four `*.revB.*` backups | step 0; removed at step 12 | copies of the official files |

No binary file in `design/` changes.
