# Design step for the protocol install: APPLY.md steps 0 and 1, as run

Run from the repository's `robot/` folder, on the official tree with the final candidate in
`design/rev-c/` (candidate `design/rev-c/spec.json` sha256 `9c21c9eb...`, final once AUDIT-FINAL.md has
its "Response to the re-check", which it has). Nothing here changes a design file by hand. Run
2026-12-16 in a private copy; logs in `logs/`.

## Step 0: freeze and back up

`git status` was not run (git commands are not allowed in this lane). The rest exactly as APPLY.md:

```sh
cp design/spec.json      design/spec.revB.json
cp design/MASTER_SPEC.md design/MASTER_SPEC.revB.md
cp design/budgets.py     design/budgets.revB.py
cp protocol/limits.json  protocol/limits.revB.json
ls design/spec.revA.json
```

Expected (`logs/step0.log`): each copy exits 0; `design/spec.revA.json` is listed.

## Step 1: design files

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
grep -n "not yet adopted\|candidate, not adopted\|revision C candidate" design/rev-c/MASTER_SPEC.md
cp design/rev-c/spec.json       design/spec.json
cp design/rev-c/MASTER_SPEC.md  design/MASTER_SPEC.md
cp design/rev-c/budgets.py      design/budgets.py
cd design && python3 budgets.py --save && cd ..
```

Expected (`logs/step1.log`, `logs/step1_budgets.log`):

| Command | Result |
|---|---|
| label script | exit 0 |
| `merge_master.py` | exit 0, "wrote MASTER_SPEC.md, 229807 bytes, 129 steps logged" |
| grep | prints nothing (exit 1) |
| three copies | exit 0 |
| `budgets.py --save` | exit 0; `RESULT: PASS (no failures; 5 warnings listed above)`; 457 PASS, 5 WARN, 0 FAIL |

## Installed files (sha256)

| File | sha256 |
|---|---|
| `design/spec.json` (= `design/rev-c/spec.json`, label C) | `7c9fa276442d314586af05a4d58c400a8ea370070bc9c825b1998711a2ce1059` |
| `design/MASTER_SPEC.md` | `7dde1882aa4a9ddc7d9f28195800c7db6f0fd785b37dd09a9904833b526215fb` |
| `design/budgets.py` | `4ca9bd64e6625e3cdbc33503e44454cac16a89962bf773a6f611e09053b38742` |

Before step 1, `design/spec.json` was `3310815ddbdc7a787d3e2440093ed799e5405cbf230ae2d767597dc59dc1fc50`
(revision B) and the candidate `9c21c9ebe5e6c8a4322801056c489dc643cd59da57803cd057a90feeb160c8ce`.

The five warnings: Wade 140 g over brief 02's guidance; STS3250 at 12.6 V unconfirmed; the bill hides
the camera's view below 12 degrees; the keel P1 change awaits the lead's approval; knock held-force
margin 0.26 N.

Then go on with `../protocol/REGENERATE.md`.
