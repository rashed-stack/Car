# Design files: apply bundle report (install lead, stage 2)

## For the founder

- **What this is.** Revision C is ready to install, but nothing official has changed. I installed the design files (the spec, the master document and the checks) in a private copy of the whole project and wrote down how the landing team repeats it.
- **The four leftovers of the last re-check are closed** (G1 to G4), without changing a single figure of the design:
  - The simulation report no longer calls 45 ms "the spec's" stopping-reaction time. It now says that the 60 ms runs cover the spec's worst case of 55 ms. I re-ran the one affected simulation experiment (36 minutes): every result is the same, only the wording changed.
  - The privacy and security rules (pairing a phone, who may say yes, what a spoken yes allows, how long the robot keeps its journal) must now match their approved wording word for word. Before, someone could add a sentence that opened a back door and every check passed. I planted 20 wrong values; all 20 are now caught, including the 7 the audits named.
  - One safety margin that no check read (the tail swing near an edge, 15.5 mm against a 10 mm rule) is now checked. Two sentences that quoted its rule as 15 mm, or called another margin by its name, are corrected.
  - The firmware team has two more must-pass items before the edge bench test (week 7).
- **Result in the private copy.** Spec fingerprint `7c9fa276...` (label "C"), as the guide expects. Automatic checks: **457 pass, 5 warnings, 0 fail** (revision B today: 377 pass, 3 warnings). The 5 warnings are known and listed in the guide.
- **What it costs.** No money, no parts. About 45 minutes of one shared computer core, almost all of it the simulation re-run. Installing the design files takes under a minute.
- **What it means for you.** When you say yes to revision C, the landing team runs four short command blocks from `REGENERATE.md`. One consequence to know: a later change to a privacy wording now also needs a one-line change in the checks. That is on purpose, so that such a change is always a decision.

## What is in this folder

| File | What |
|---|---|
| `REGENERATE.md` | The commands of APPLY steps 0, 1 and 12, in order, each with its expected result and run time. This is the install path. |
| `design.diff` | For review only: the 6 files steps 0 and 1 change under `design/` (backups left out), base against the private copy, `diff -ruN`. Applying it with `patch -p2` from `robot/` gives the same tree byte for byte (`logs/design_diff_test.log`), but the commands are the install path. |
| `base.sha256` | sha256 of all 964 files under `design/` of the base copy, to see what changed in the official tree since. |
| `logs/` | `step0.log`, `step1.log`, `step1_budgets.log` (the installed copy's budgets report), `base_budgets_revB.log` (revision B, before), `design_diff_test.log`. |

## What changed (design files, after steps 0 and 1)

| File | Before (official, revision B) | After |
|---|---|---|
| `design/spec.json` | `3310815d...` | `7c9fa276...` (revision C, label "C") |
| `design/MASTER_SPEC.md` | revision B | rebuilt by `merge_master.py` from the spec, `7dde1882...`, 229,807 bytes |
| `design/budgets.py` | revision B checks | revision C checks (`4ca9bd64...`), with the install lead's K-22 and K-23 |
| `design/budgets-report.txt` | 377 PASS, 3 WARN | 457 PASS, 5 WARN, 0 FAIL (`43fe1e9e...`) |
| `design/rev-c/spec.json`, `design/rev-c/MASTER_SPEC.md` | candidate label | label "C"; MASTER rebuilt |
| new: `design/spec.revB.json`, `MASTER_SPEC.revB.md`, `budgets.revB.py`, `protocol/limits.revB.json` | - | backups of step 0, removed at step 12 |

## Part 1: closing the re-check leftovers (in `design/rev-c/`)

Full detail with every command: `design/rev-c/evidence/FINAL.md` section "Re-check closure" and `design/rev-c/AUDIT-FINAL.md` section "Response to the re-check". Scripts and small logs: `design/rev-c/evidence/recheck/`. Private work: `scratchpad/revc/install-lead/`.

| Item | Done | Shown by |
|---|---|---|
| G1 | `proposals/recheck_sim.diff` (new, applied after `finalfix_sim.diff`, APPLY step 4): text in `sim/report_text.py` and `sim/exp_glide.py`. 45 ms is named the even-loop sampling figure; the 60 ms runs cover the spec's 55 ms (read from the spec). | On the final-fix lane's results: `make_report.py` exit 0, 214 agree / 32 disagree / 25 not comparable / 1 exceeds rating, safety 1 listed 0 unlisted, spec stamp 0 of 52 stale. `nice -n 19 python exp_glide.py edge_sweep` alone (2,160 s): 8 of 5,926 leaves differ (6 reasons, the method text, the wall time), no result figure. Report on that tree: same counts, 0 of 52 stale; the old phrases 0 times. Sim pytest 48 passed, 2 xfailed. On today's official sim, the five sim diffs each dry-run and apply with exit 0. |
| G2 | `budgets.py` K-22: 15 privacy and security fields equal their approved wording (`APPROVED_PRIVACY_TEXT`), figures tied to decision 29 and `confirmation_valid_s`; owner's longest periods equal decision 29's other option and `implemented_before`; answer window at most 20 s. 17 checks. | `evidence/recheck/tools/mut_lead.sh`: 20 of 20 wrong values fail budgets: the audit's n6, n7, n10, n15, the re-check's three, G3's two, 11 more of the same kind. Spec restored byte for byte. |
| G3 | `budgets.py` K-23: the tail swing margin against its arithmetic (stated 15.5, recomputed 15.47 mm) and the rule text (15.5 mm, rule 10 mm). Corrected: AUDIT-FINAL.md F1 row ("rule 15" -> "rule 10"), evidence/FINAL.md ("15.5 mm stern" -> "forward"). | 16.9 mm and a rule text of 15 mm each fail budgets. |
| G4 | APPLY step 7: two must-pass items (single-gap limit generated from `max_single_gap_ms` and compared by gen_headers; the 10 ms cliff read schedule written and tested before the edge bench). | Text; the firmware work is not written. |
| No patch 8 | No spec value had to change. | Rebuild: official spec + 7 patches = `rev-c/spec.json` byte for byte (`cmp`). |
| Tools | `budgets.py --save` 457 / 5 / 0; `merge_master.py` exit 0, MASTER_SPEC.md and its log unchanged; `make_founder_page.py` rebuild equal, `--check` exit 0; `changed_paths.py` same content (only the "official" file name in its header differs, `../spec.revB.json` vs `../spec.json`). | `evidence/recheck/logs/rebuild.log`, `rc_merge_founder.log` |

**Changes to APPLY.md:** the "what was run" header names this closure; the patch table says there is no patch 8 and the shas stay; step 1 expects 457 PASS (was 438); step 4 adds `patch -p2 < design/rev-c/proposals/recheck_sim.diff` with its expected result; step 7 adds the two G4 must-pass items; step 12 notes 457 PASS; "To change revision C later" says that a privacy or security text change needs `APPROVED_PRIVACY_TEXT` changed too. **CHANGES.md:** K-22, K-23, C-135 to C-138, a summary line and two ripple rows (sim, firmware).

## Part 2: commands run in the private copy (`scratchpad/revc/install-body/`)

1. Copies: `tar --exclude=robot/persona/evals/heldout_r9 -cf - robot | (cd <dir> && tar xf -)` from `/home/user/Car`, once into `base/` and once into the working tree; `diff -rq` of the two: equal. The held-out set was not copied or opened.
2. `find design cad drawings sim docs -type f | sort | xargs sha256sum` in `base/robot`: 1,370 files (`install-body/base.sha256`); the 964 `design/` lines are this folder's `base.sha256`. `sha256sum -c` on the official tree afterwards: only `design/rev-c/PROGRESS-install-lead.md` differs (my progress file).
3. Step 0 as written, except `git status` (no git in this stage): four copies made, `ls design/spec.revA.json` exit 0 (`logs/step0.log`).
4. Step 1 as written: label script; `merge_master.py` exit 0 (229,807 bytes, 129 steps); grep printed nothing (exit 1); three `cp`; `budgets.py --save` exit 0, 457 PASS, 5 WARN, 0 FAIL (`logs/step1.log`, `logs/step1_budgets.log`). Spec `7c9fa276...` in both places. MASTER_SPEC.md equals the final-fix lane's label-C file (`cmp`).
5. Step 12 check: `budgets.py` on the installed copy, exit 0, same report (`cmp` with `rev-c/budgets-report.txt`: equal). The `rm` of the backups was not run.
6. `diff -ruN -x '*.revB.*' base/robot/design robot/design > design.diff`; test: `patch -p2` dry run and apply exit 0 on a fresh copy of the base `design/`, then `diff -r` equal.

## Tests before and after

| Check | Before | After |
|---|---|---|
| `budgets.py` on the official `design/` (revision B) | 377 PASS, 3 WARN, 0 FAIL (`logs/base_budgets_revB.log`) | - |
| `budgets.py` in `design/rev-c/` (candidate) | 438 PASS, 5 WARN, 0 FAIL | 457 PASS, 5 WARN, 0 FAIL |
| `budgets.py` on the installed `design/` | - | 457 PASS, 5 WARN, 0 FAIL |
| Wrong values caught by budgets (G2, G3 kind) | 4 of the 7 named (the re-check's three passed) | 20 of 20 |
| Founder page `--check` | exit 0 | exit 0 |

## Checks loosened

None. K-22 and K-23 are new, stricter checks. Adding a check cannot turn an earlier failure into a pass, so the final-fix lane's 42 wrong-value results still hold; I did not re-run those 42.

## Not done

- No hardware; no git command.
- `git status` of step 0 and the `rm` of step 12 were not run (no git in this stage; the other packages' steps have not run in this copy).
- The full simulation was not re-run: only `edge_sweep`, the one experiment whose stored text changed. The body lane runs the whole chain (APPLY step 4) in the same private copy.
- G4 firmware work is not written (firmware team).
- The founder page `--check` does not catch an added privacy sentence; budgets does.
- The audit's other wrong-value tests were not re-run.
