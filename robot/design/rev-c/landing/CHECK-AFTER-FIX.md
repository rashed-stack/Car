# Second independent check of the fix round (2026-12-18, 08:27 to 08:40 UTC)

Checker: an engineer who took no part in the fix round, the paid checks, round 5 or the first checks. No paid model
call (USD 0). Nothing in the repository was changed except this page. The unseen set `heldout_r9` was not opened,
listed or copied. Paths are relative to `robot/`.

**Verdict: ready after fixes.** Every finding the fix round says is fixed is closed, and the new text is true, with
one exception of wording (Z01 below). Nothing that the robot does changed: the spec and the limits are byte for byte
those of the landed commit, and every check passes with the same counts. What is left: Z01 (one sentence, two
pages), Z02 (a nit), and the three items the fix round handed on (N05, F01, F02).

## 1. Each fixed finding, checked with my own command

| Id | What I ran or read | Result |
|---|---|---|
| N01 | `grep '^=== .*: passed' design/rev-c/landing/paid1/run_all.log` | 18 lines; line 264 is the PAID step, so 17 free steps and the paid step. Closed. |
| N02 | counted `run NN (` lines in `paid1/run_all.log`; read `paid1/stop_rules_output.txt` | 19 run lines (6 + 7 + 6); summary lines at 188, 199, 209 (max 990.2, 968.9, 1,285.3 ms); `stop_rules_output.txt` lists 20 + 10 + 20 = 50 single values. The new text is true. Closed. |
| N03 | unpacked `paid1/state_frames.tar.gz` and counted postures | 9,706 STATE frames: SIT 5,176, STAND 3,428, TRANSITION 1,102, TALL 0. True for the recorded frames, but see Z01. |
| N04 | `protocol/MESSAGES.md` line 410; H2 (index 3) of every frame | "32767 = not available"; 0 frames hold 32767 or -32768 in H2; H2 from 0 to 2,800 cdeg. The script now says 32767. Closed. |
| N06 | `PROGRESS-paid2.md` line 4; `CHECK-AFTER-MIND.md` section 2 | Both say what the new bullet says (07:26 UTC, "2 files OK"; git diff of the set empty). Closed; see Z02. |
| N07 | `persona/evals/round5/expression_probe.log` line 1 | sorry: 25.3, then 28.1, 30.9, 33.8 deg (2.8 to 2.9 deg per play). "About 3 degrees" is true. Closed. |
| N08 | compared the three logs in `persona/evals/round5/logs/` with the round's scratch logs | Only path and address replacements differ; no home or temp path, email address or model name left. They show the 5.96 ms miss, 5 of 5 lone passes, 5 of 5 planted faults caught. Closed. |
| N09 | `sed -n 1p paid1/run_all.log` | "load 0.41, 0.20, 0.19". The first checker was wrong; the page now cites it. Closed. |
| X01 | `docs/STATUS.md` line 4 against `PAID-CHECK-1.md` lines 6-7, `PAID-CHECK-2.md` lines 3-4 | USD 0.0083, 58 of 121, 47.9 percent, 39.2 to 56.8, USD 2.31, "one run each", all match. Closed. |
| X02 | `docs/STATUS.md` line 11 | r9 figure with "one run" and its range, next to the 67 percent. Closed. |
| X03 | grep for "paid check 1" and "paid checks have run" in every `.md` (unseen set excluded) | Every place the finding named now says "one run, in simulation"; no other present-state sentence lacks it. Closed. |
| X04 | `git show --stat 821fdfd` and `00c86aa` | 821fdfd: 9 pages and `make_founder_page.py`; 00c86aa: the three pages named. Closed. |
| X05 | `design/spec.json` parts `camera_module`, `camera_bridge_board`, `bill` | Revision C has the split camera and the Shore 30A cap, so "revision C, like revision B" is true. `bom.py` run on a copy rebuilds `BOM.md` byte for byte. Closed. |
| X06 | `firmware/README.md` lines 37-38 | Knock compiled out of the robot build, kept in the host build. Closed. |
| X07 | `make_founder_page.py --check`, and a rebuild compared with `cmp` | "0 figures not found", "page equals a rebuild ... byte for byte"; my rebuild is identical. The old phrase is left only in the checker's own record. Closed. |

N05 (deferred): I count 243 result files with a model field and 242 with an absolute `bundle` path in
`persona/evals/results/r9/live_r5`, as the fix round says. Still open for the lead.

## 2. The fix broke nothing

- Spec and limits: `design/spec.json` and `design/rev-c/spec.json` sha256 `7c9fa276442d3145...`,
  `protocol/limits.json` `9dc2e59be23aac36...`, the same as at f7d05f9; `git diff f7d05f9` of the three prints nothing.
- Budgets (`design/budgets.py`, no `--save`): RESULT: PASS, 583 passed, 5 warnings, 0 failures.
- Documents: `docs/check_docs.py` in place: RESULT: PASS, TOTAL figures 1,028, FAIL 0. `bom.py --check` exit 0.
  `test_check_docs.py` on a copy: 68 passed.
- Founder page: `--check` 0 figures not found, byte-for-byte rebuild.
- Persona (the fix touched `persona/`): on a copy of the tree without the unseen set, 108 passed (138 s). Cross-package
  check on the copy, with a configured firmware build (generated headers only): 18 pass, 0 warnings, 0 failed.
- `git status --short`: 15 changed files and the new folder `persona/evals/round5/logs/`. Each is explained by a
  finding: N01-N03, N09 and X03 (`PAID-CHECK-1.md`, `AFTER-LANDING.md`, `ADOPTION.md`, `apply/OPEN-ITEMS.md`,
  `apply/LANDING.md`, `apply/LANDING-MIND.md`); N04 (`paid1/stop_rules.py`); N06 (`PAID-CHECK-2.md`); N07
  (`persona/README.md`); N08 (`round5/NOTES.md`, `round5/logs/`); X01-X02 (`docs/STATUS.md`); X05 (`docs/bom.py`,
  `docs/BOM.md`); X07 (`tools/make_founder_page.py`, `design/rev-c/FOUNDER_DECISIONS.md`; `apply/OPEN-ITEMS.md` line 254).
  My checks changed no file. The lead then committed the fix round as `f48a9f4` (08:34 UTC); `git diff b838e39
  f48a9f4` equals the working-tree diff I checked, byte for byte, and the three round 5 logs are the same files.

## New findings

| Id | Severity | Finding | Fix |
|---|---|---|---|
| Z01 | minor | `AFTER-LANDING.md` line 40 says "The robot was never tall in these runs", and the next sentence gives the slowest sit-down, 1,285.3 ms, which was measured from the tall pose (`paid1/run_all.log` line 209: "10 runs, cpp, tall, not moving"). `PAID-CHECK-1.md` row (c), line 66, says the same, while its own line 40 lists "brain lost, tall and not moving (10 runs)". The 9,706 frames cover only the scenario runs; the 10 tall timing runs were not recorded. The robot was tall in paid check 1, standing still; it never drove while tall in the recorded runs. Line 128 of `AFTER-LANDING.md` repeats it. | Say: "In the recorded scenario runs (9,706 frames) the robot was never tall, so driving while tall was not tested there; the only tall runs were the 10 brain-lost timing runs, standing still." |
| Z02 | nit | The new N06 bullet of `PAID-CHECK-2.md` (line 18) cites "the harness note at the top of the run's log"; that log is in a work folder, not in the repository. | Say where it is, or copy its first lines into `results/r9/live_r5/analysis/`. |

## What this check did not do

No paid call; no firmware compile beyond the generated headers; no brain, protocol or integration run (the fix
touched no file there); no film re-made or listened to (F01, F02 stay open). Copy and build folder deleted after use.
