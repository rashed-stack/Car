# Landing revision C: the one order for all ten packages

This page is the order. It holds no install command of its own: every step points to the guide that holds the
commands and the expected results (a bundle's `REGENERATE.md` or a step of `LANDING-MIND.md`), so that each command
has one source. Where this page and a guide disagree on a figure, the guide named in the step is newer only if its
date is later than this page's proof (section "Proof" at the end); otherwise report the difference.

## For the founder

**What landing means.** Revision C is the robot's official design since 2026-12-18: you said yes (`../ADOPTION.md`) and it
was landed that day (`../landing/LANDING-RECORD.md`); revision B is history. Landing means putting revision C into all ten parts of the
robot's files (the design, the 3D model, the drawings, the simulation, the documents, the link between brain and body,
the safety controller's software, the brain, the character and the whole-robot checks) from prepared bundles, then
running every check. Nothing is bought, nothing is built, and nothing runs on a real robot.

**What must be decided first.**
1. **Yes to revision C** ("The big one" at the top of `../FOUNDER_DECISIONS.md`). Without it, nothing here starts. Given on 2026-12-18 (`../ADOPTION.md`).
2. **The other 38 decisions can wait.** Each has a safe answer that is already written into revision C, so landing
   with the safe answers is safe. Any answer that differs from the safe answer is a change of the spec: the spec's
   fingerprint changes, and the bundles and checks stamped with it must be re-made before landing (`../APPLY.md`, "To
   change revision C later"; the 3D model and the 2 h 45 min simulation too if the answer touches the body). The list,
   with the cost of each answer and its deadline, is `../FOUNDER_DECISIONS.md`. Decision 19 (the keel screws) only
   clears one of the five warnings once you and the lead approve it (`../APPLY.md` step 1).

**How long it takes.** About 50 minutes of computer time with the prepared 3D model and simulation results (measured:
49 minutes, section "Proof"), most of it the whole-robot check of step 6 (30 minutes) and the brain tests of step 4 (9 minutes).
About 32 minutes more if the 3D model is rebuilt, and 2 h 45 min more if the simulation is ever re-run (not needed:
its results are stamped with the spec and accepted, step 10).

**Ready.** On 2026-12-17, after the last closing round, the whole order ran from the first line to the last on a fresh
copy of the official files with all ten bundles (section "Proof"), and every check gave the result this page promises. The
whole-robot check of step 6 passed every step except one brain speed test with a 5 ms limit (it took 5.42 ms), and the
count step that fails with it; those speed tests miss on this test machine even when it is quiet, and on revision B too
(section "Known timing misses"); run alone afterwards it passed 5 times out of 5. In the brain step before it, another of
these three tests missed once (5.05 ms) and then passed 4 times out of 5 alone. The two controllers agreed in 82 of 82
comparisons, and losing the brain sat the robot within 1,285 ms at most (limit 1,400 ms). The documents check passed. No
figure of the robot changed, and no limit was widened. After that run the design check's privacy guard was widened once
more (583 checks pass instead of 572; nothing about the robot changed) and the documents bundle followed it; both were
proved again on a fresh copy (section "Proof", addendum of the close5-fix-body lane). Then the brain gained a fix that keeps
an owner's memory note saved in an older text format instead of deleting it (1,377 brain tests instead of 1,370), and the
documents bundle followed that count. To seal the round, the whole order ran once more from step 0 to step 13 on a fresh
copy of the official files with all ten bundles as they are now (section "Proof", seal addendum, 48 minutes): every result
came out as promised; the only failures were again one named 5 ms speed test in step 4 (5.04 ms) and one inside the
whole-robot check (5.27 ms), each of which then passed 5 times out of 5 alone.

**What it costs.** USD 0 for landing. Two paid checks with the real language model come after it; your yes of 2026-12-18
allows them (`../ADOPTION.md`), and they are run after the landing (about USD 2 to 3 in all, step 14). *Update 2026-12-18, after the landing:* both paid checks have run on revision C (one run each; paid check 1 in simulation), and no stop rule fired in either; records `../landing/PAID-CHECK-1.md` and `../landing/PAID-CHECK-2.md`.

**What it does not settle.** Revision C has never run on hardware. Section "What stays open after landing" lists what
is left.

## Before you start (landing team)

- A frozen official tree: nobody else builds or reads `design/spec.json` while you land, and the landing goes on a
  branch of its own, so that going back is dropping the branch (section "How to go back").
- Paths are relative to `robot/`. Tools: plain `python3` with pytest and numpy; "Py-cad" / "Py-sim", the Python with
  CadQuery, trimesh and MuJoCo (`../APPLY.md` "Before you start"); cmake and a C++ compiler for the firmware; Node with
  Playwright for the drawings' PNG and PDF (`drawings/REGENERATE.md`, top); `MUJOCO_GL=egl` for the simulation.
- Heavy steps (firmware build, brain suite, `run_all.sh`, a 3D model rebuild) run one at a time with `nice -n 19`.
- Two scratch folders, as `LANDING-MIND.md` sets them at its top: `B` (firmware build) and `W` (integration work,
  private: `mkdir -p -m 700`).
- Write every command to a script and every output to a log; each step below names what must come out.
- Every bundle is final. In particular the documents bundle was made after the last design, protocol, firmware,
  brain, persona, integration and sim bundles: `docs/REGENERATE.md` section 3 (re-made at the seal of the last closing
  round of 2026-12-17, `docs.diff` `3cff3594...`, after the design check's count became 583 and the brain's 1377). The
  bundles this guide was proven with are listed at the end (section "Proof").
- `apply/design-mind/` is an older record of the design step (it still quotes 457 PASS and budgets `4ca9bd64...`).
  The design step is `apply/design/REGENERATE.md`, the same commands as `LANDING-MIND.md` step 1.
- Since 2026-12-17 the prepared 3D model and simulation outputs are also kept in the repository (`design/rev-c/apply/cad/cad-outputs-revC.tar.gz`, `design/rev-c/apply/sim/sim-outputs-revC-close5.tar.gz`): see `PREPARED-OUTPUTS.md`.
- "Py-cad" / "Py-sim" is on the test machine a temporary folder (`scratchpad/cadenv`); its pinned package list (60 packages), the install lines (about 501 MB download, 1.8 GB on disk) and the other tools of steps 8 and 10 are in `PREPARED-OUTPUTS.md`, "Tools a landing team must install".

## The order

| Step | Package | Guide to follow | Time (proof run) | Must come out |
|---|---|---|---|---|
| 0 | all ten | base checks, below | under 1 min | only the files named below print |
| 1 | design | `LANDING-MIND.md` step 1 (= `design/REGENERATE.md` steps 0 and 1) | under 1 min | spec `7c9fa276...`; budgets PASS (583 PASS, 5 WARN, 0 FAIL) |
| 2 | protocol | `LANDING-MIND.md` step 2 | under 1 min | 334 passed |
| 3 | firmware | `LANDING-MIND.md` step 3 (both blocks) | 6 min (scenarios 4) | ctest 187 of 187; 93 of 93 scenario runs |
| 4 | brain | `LANDING-MIND.md` step 4 | 9.5 min | 1377 passed, or failed only at the named 5 ms speed tests ("Known timing misses") |
| 5 | persona | `LANDING-MIND.md` step 5 | 2 min | 99 passed; PASS three times |
| 6 | integration | `LANDING-MIND.md` step 6 | 30 min | `run_all.sh` ALL PASSED, or every step passed but the brain tests and the brain test count, failed only at the named 5 ms speed tests ("Known timing misses") |
| 7 | cad | `cad/REGENERATE.md` sections 0 to 2 (or its section 4) | under 1 min with section 4; about 32 min rebuilt | 32 PASS, 1 WARN, 0 FAIL |
| 8 | drawings | `drawings/REGENERATE.md` sections 0 to 2 | under 1 min | 155 passed, 0 failed |
| 9 | sim (apply) | `sim/REGENERATE.md` sections 0 and 1 | under 1 min | 18 files patched |
| 10 | sim (results) | `sim/REGENERATE.md` section 4 (stamped results accepted) | under 1 min | stamp 0 of 52; 52 passed, 2 xfailed |
| 11 | docs (last) | `docs/REGENERATE.md` sections 1 to 3 | about 1 min | `check_docs.py` RESULT: PASS; `test_check_docs.py` 68 passed |
| 12 | final checks | below | under 1 min | every check as below |
| 13 | finish | `LANDING-MIND.md` step 7 (= `design/REGENERATE.md` step 12) | under 1 s | budgets PASS; backups gone |
| 14 | paid checks | `LANDING-MIND.md` "The paid checks after landing" | after landing; allowed (`../ADOPTION.md`) | |

Why this order: the design step comes first because every package reads `design/spec.json`. The mind packages go
next in the order `LANDING-MIND.md` gives (each patches files the one before makes). The documents check goes last,
because it compares the documents with the records of the protocol, firmware, brain, 3D model, drawings and
simulation, and the integration record; without the mind bundles it fails on 10 lines (`docs/REGENERATE.md` section 3, body check B3;
7 with the earlier `docs.diff`).

### Step 0. Check the base of every bundle, before any change

Each bundle lists the files it expects. Run all ten checks before step 1 (later steps change files another list
names):
- design: `design/REGENERATE.md`, "Before you start" 1. Six lines print, all `FAILED`, none an install input: the six
  that guide names (`design/rev-c/APPLY.md`, the two progress files, `mut_lead.sh`, and `design/rev-c/budgets.py` and
  `budgets-report.txt`, which must have the sha256 that guide gives).
- cad, drawings, sim: each `REGENERATE.md` section 0 (the `base.sha256` line). Each prints nothing.
- docs: `docs/REGENERATE.md` section 1, first line. Exit 0.
- protocol, firmware, brain, persona, integration: `LANDING-MIND.md` step 0. Only the persona line prints, two files
  of round 4's own later work.

On a clean checkout (no `__pycache__` or `.pytest_cache` folders, which version control does not keep) two lists
also print lines for those caches, all ending "FAILED open or read" (with "No such file or directory" warnings): the
design list names 24 cache files (`design/rev-b/...` and `design/rev-c/tools/__pycache__/...`), the sim list 4
(`sim/.pytest_cache/...`). On a copy made from version control the design list also prints 203 lines for the revision B outputs under `design/rev-b/cad/out` (172), `design/rev-b/sim/results` (27) and `design/rev-b/sim/models` (4), which `design/rev-b/.gitignore` keeps out of version control (round 6, T01). They are not install inputs; ignore them (the protocol line of `LANDING-MIND.md` step 0
filters them out the same way). Anything else printed means that file changed after the bundles were made: stop and
look at it.

### Steps 1 to 6. Design and the mind packages

Follow `LANDING-MIND.md` steps 1 to 6 exactly, with its `B` and `W`. Notes for the official tree:
- Step 5's `cp` line is for a copy of the base only: on the official tree skip it (the file is already there).
- Step 6 runs `integration/run_all.sh`, the whole stack without the paid model (30 minutes in the proof run). The three
  brain speed tests with a 5 ms limit miss on this test machine even when it is quiet; a run that fails only there is
  the expected result here, other failures are real: see "Known timing misses" below. Never widen a limit, never skip
  a test.

### Step 7. The 3D model

`cad/REGENERATE.md`: section 0 (the spec check), section 1 (apply `cad.diff`), then the rebuild of section 2 (13
commands, about 32 minutes at `nice -n 19`). Section 4 is the shortcut: if the patched `cad/` and `design/spec.json`
are byte for byte the tree the body lane and the body checker built from (the body checker rebuilt it from clean,
`CHECK-BODY.md` section 2), copy the finished outputs and check them with the bundle's hash list
(`cad/logs/cad_generated.sha256`, 155 files). The proof run took the shortcut (section "Proof" says how it was
compared). The comparison, after section 1 and before the commands of section 4 (`IB` is the tree section 4 names; the
generated outputs, `cad/out/` and the two reports section 4 copies, are left out because they are what is copied in):

```sh
IB=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/install-body/robot
diff -rq -x __pycache__ -x .pytest_cache -x out -x CHECK_REPORT.md -x PRINT_GUIDE.md cad $IB/cad   # exit 0, prints nothing
cmp design/spec.json $IB/design/spec.json                                                           # exit 0
```

If either command exits 1, do not take the shortcut: rebuild (section 2).
If the temporary folder `IB` is gone, use the step 7 fallback in `PREPARED-OUTPUTS.md` (the repository copy) instead of the comparison block and section 4.

### Step 8. Drawings

`drawings/REGENERATE.md` sections 0 to 2. Needs step 7's `cad/out/views/` and `cad/out/parts.json`. `make_all.py` runs
Node with Playwright for the PNG and PDF; before it, point `NODE_PATH` at the `node_modules` that holds `playwright` (on
the test machine of the proof):

```sh
export NODE_PATH=/opt/node-tools/node_modules
```

Playwright's Chromium comes on the test machine from `/opt/pw-browsers` through the machine setting `PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers`; set it the same way if it is not set (`PREPARED-OUTPUTS.md`, "Tools a landing team must install").

### Steps 9 and 10. Simulation: apply, then accept the stamped results

`sim/REGENERATE.md` section 0 (including item 3, the revision B sweep kept aside) and section 1 (apply `sim.diff`).
The simulation sweep (2 h 45 min) is **not** re-run. Every one of its 52 results carries a stamp of the spec values it
was run with, and the report refuses a result whose stamp does not match the installed spec. Accept the results as
`sim/REGENERATE.md` section 4 says: only if `sim/` and `design/spec.json` are byte for byte the bundle's result, empty
`sim/results/` first (as section 3 does with `rm -rf results`, so that no revision B result is left beside the new
ones), unpack the outputs archive inside `sim/`, check its per-file list (97 files), then run the
two commands of `sim/VERIFICATION.md` section 0 (as patched by step 9): `make_report.py` must print "spec stamp: 0 of 52
results run with other spec values or unstamped", and the sim tests "52 passed, 2 xfailed". The spec does not change in
landing, so the stamps hold. Re-run the sweep (section 3) only if the spec changed.

The byte-for-byte comparison of the text tree, with the bundle's result named in `sim/REGENERATE.md` section 4 as `R`
(today `scratchpad/revc/close5-body/robot`), leaves out the generated outputs and `sim/MUJOCO_LOG.TXT`, a log MuJoCo
writes that version control does not keep (the bundle's tree holds one, so without `-x MUJOCO_LOG.TXT` the comparison
exits 1 on that file alone; body check B108):

```sh
R=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/close5-body/robot
A=/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/revc/close5-body/sim-outputs-revC-close5.tar.gz
diff -rq -x __pycache__ -x .pytest_cache -x MUJOCO_LOG.TXT -x results -x models -x media -x SIM_REPORT.md -x smoke_test_result.json sim $R/sim   # exit 0
cmp design/spec.json $R/design/spec.json                                                                                                      # exit 0
```

If the temporary folders `R` and `A` are gone, use the step 10 fallback in `PREPARED-OUTPUTS.md` (the repository copy) instead of the `R=`, `A=`, `diff -rq` and `cmp` lines and instead of the block after them, which uses `$A`: the fallback holds that block with `$SA`.

Then empty `results/`, unpack the archive, check its per-file list, and run the two commands of `sim/VERIFICATION.md`
section 0 (`python` is "Py-sim"):

```sh
sha256sum $A                                     # 2807154223509a8f87d3d32ef74887e4543742b4c211869ff31a8552b7c9effc
rm -rf sim/results && mkdir sim/results
(cd sim && tar xzf $A)                                                                            # exit 0
(cd sim && sha256sum -c ../design/rev-c/apply/sim/logs/sim_generated.sha256 | grep -v ': OK$')    # prints nothing (97 files OK)
export MUJOCO_GL=egl
cd sim
nice -n 19 python make_report.py | tail -1       # spec stamp: 0 of 52 results run with other spec values or unstamped
nice -n 19 python -m pytest -q -p no:cacheprovider tests | tail -1                                # 52 passed, 2 xfailed
cd ..
```

The prepared 3D model and simulation outputs are kept in the scratch area named in `cad/REGENERATE.md` section 4 and
`sim/REGENERATE.md` section 4, and since 2026-12-17 also in the repository (`PREPARED-OUTPUTS.md`). If that area has been
cleared, the shortcuts still work with the fallback of `PREPARED-OUTPUTS.md`; no rebuild and no new sweep is needed.

### Step 11. Documents, last

`docs/REGENERATE.md` section 1 (apply), section 2 (`bom.py`, `gen_risks.py`, `check_docs.py`, `test_check_docs.py`)
and section 3 (what must be in place first; what to do if another package's record moved after the docs bundle).

**Expected (bundle re-made at the seal of the last closing round, 2026-12-17, `docs.diff` `3cff3594...`):** 23 "checking
file" lines, apply exit 0; `bom.py --check` exit 0; "wrote RISKS.md with 19 risks"; `check_docs.py` "TOTAL figures: 1026 ...
FAIL 0", labelled 232 mismatches 0, measured 74 mismatches 0, decisions 38 mismatches 0, `RESULT: PASS`; `test_check_docs.py`
68 passed (about 50 s). With `31e37215...` (the bundle before the seal, which quotes 1370 brain tests) this step now fails on
one line, the brain test count; with `64161fb8...` (the bundle of the proof run below, which also quotes 572 design checks) on
two. With the earlier `docs.diff` (`9b0231d2...`) this step failed on four lines (STATUS.md simulation
tests "53 (51 pass" twice, the firmware count not readable, brain 1359), and before it with `cb2d2e84...` on three; all four
earlier bundles are replaced. The documents check reads the integration record too, so step 6's patch must be in
place (it is, in this order). If any check here fails, do not edit the documents by hand during landing; stop and report.

### Step 12. The final checks

All on the landed tree, before step 13 removes the backups:
1. Budgets: the first line of `design/REGENERATE.md` step 12: `RESULT: PASS`.
2. Founder page: only the `--check` half of the last line of `../APPLY.md` "To change revision C later" (its first half
   rewrites `FOUNDER_DECISIONS.md` and so cannot fail; body check B106):
   `(cd design/rev-c && python3 tools/make_founder_page.py --check spec.json FOUNDER_DECISIONS.md)`: exit 0, with
   "0 figures not found" and "page equals a rebuild ... byte for byte" among its last lines.
3. Drawings: `check.py -v` of `drawings/REGENERATE.md` section 2: its line "check.py: 155 passed, 0 failed, 0 warnings"
   (with `-v` it is not the last line).
4. Documents: `check_docs.py` of `docs/REGENERATE.md` section 2: `RESULT: PASS`.
5. The whole stack's free steps: the `run_all.sh` of step 6 (`LANDING-MIND.md` step 6), which ends `ALL PASSED`, or on
   this test machine with every step passed but the brain tests and the brain test count, failed only at the three
   named 5 ms speed tests, each then run alone 5 times ("Known timing misses"). Steps 7 to 11 change nothing it reads,
   so it need not run again unless a mind package changed after step 6.

### Step 13. Finish

`LANDING-MIND.md` step 7 (the same two lines as `design/REGENERATE.md` step 12): budgets PASS, the four revision B
backups removed. Then commit the branch with every log.

### Step 14. The paid checks (allowed by the founder's yes of 2026-12-18, `../ADOPTION.md`)

`LANDING-MIND.md`, "The paid checks after landing": the brain app end to end with the real model (about USD 0.01, then
a few cents), then one run of the unseen character set (about USD 2), each with its stop rules. Never run as part of
landing. *Update 2026-12-18, after the landing:* both paid checks have run on revision C (one run each; paid check 1 in simulation), and no stop rule fired in either; records `../landing/PAID-CHECK-1.md` and `../landing/PAID-CHECK-2.md`.

## Known timing misses on this test machine

**The three brain speed tests with a 5 ms limit** (`LANDING-MIND.md` step 6, "The brain speed tests with a 5 ms
limit"): `tests/test_round4_fixes2.py::test_n1_the_check_on_5000_characters_stays_under_5_ms`,
`tests/test_round4_fixes3.py::test_w3_the_check_on_5000_characters_stays_under_5_ms` and
`tests/test_round4_fixes4.py::test_r1_r2_the_hold_decision_and_the_list_check_on_5000_characters_are_fast`. They miss
on this test machine even when it is quiet, and on the official revision B brain too, with the same timed code (9 of
15 runs passed on revision B, 7 of 15 on revision C; CHECK-MIND M407 and M503). Their limit is never widened and they
are never skipped. A run of step 4 or of `run_all.sh` (step 6) that fails ONLY at these named tests, and at the
"brain test count" step that fails with them (the count then reads "1 failed" or more; in step 4 `doc_counts` prints
STALE and exits 1 for the same reason), is the expected result on this machine, provided each failed one is then run
alone 5 times (the first three run-alone commands of `LANDING-MIND.md` step 6) and the counts are reported. Any other
failure is a real failure: stop and report it.

**Any other timing test that fails:** run it alone three times with the command named here and report all three
counts; never widen its limit, never re-run the whole suite until it passes. Seen before, each time under load:

| Test | Where it runs | Seen | Run alone with |
|---|---|---|---|
| `scn_b_slope_rule` (SLOPE_MODE event within 25 ms) | step 3, scenarios | 37.9 ms once in nine runs | `LANDING-MIND.md` step 3, the `--only scn_b_slope_rule` command (3 times) |
| `test_round4_fixes4.py::test_r1_the_hold_comes_before_the_model_turn_...` | steps 4 and 6 | once (heartbeat helper, fixed in round 4) | `LANDING-MIND.md` step 6 run-alone block, line 4 |
| differential `b_slope_while_driving` (stop within 5 mm) | step 6 | 6 mm once | the same block, line 5 |
| `test_skill_clips.py::...settle.json` on the virtual controller | step 6 | once (heartbeat helper, fixed in round 4) | the same block, line 6 |
| firmware host smoke test | steps 3 and 6 | once, a tick 237.6 ms late | the same block, line 7 |

## How to go back

- **Before step 13:** step 1 kept the four revision B files as `design/spec.revB.json`, `design/MASTER_SPEC.revB.md`,
  `design/budgets.revB.py` and `protocol/limits.revB.json` (`design/REGENERATE.md` step 0). Step 9 kept the revision
  B desk-edge sweep aside (`sim/REGENERATE.md` section 0, item 3; also in the bundle as `sim/data/edge_sweep_revB.json`).
- **The whole landing:** land on a branch of its own and drop the branch. The patches and the generators rewrite
  many files (3D model outputs, drawings, simulation results, generated protocol and brain files), which only version
  control brings back as they were; the bundles make no other backup.
- **One package:** every bundle's base files are listed in its `base.sha256`: after going back, step 0's check of that
  bundle must again print only what it printed before.

## What stays open after landing

- **Never tested on hardware.** Every figure comes from simulation, the 3D model or tests on the host computer.
- **The paid checks** (step 14) had not run on revision C when it was landed; the founder's yes allows them and they run after the landing, each with its own record. *Update 2026-12-18, after the landing:* both paid checks have run on revision C (one run each; paid check 1 in simulation), and no stop rule fired in either; records `../landing/PAID-CHECK-1.md` and `../landing/PAID-CHECK-2.md`.
- **The founder decisions:** 38 open, each with its safe answer in the spec (`../FOUNDER_DECISIONS.md`); budgets keeps
  its 5 warnings until decision 19 and the bench results come.
- **The knock is bench-gated:** compiled off until the week-7 tip bench measures the bill tip (decision 35).
- **The cliff sensor part name** `cliff_sensors_x4` (it holds six sensors) stays: renaming it is a spec change, which
  would also force the 32-minute model rebuild and the 2 h 45 min simulation (`design/REPORT.md`, "Deferred", B5).
- **Two test changes of the mind check stay uncaught** (S10, S13: an edge observer branch no input reaches; it moves
  nothing; `CHECK-MIND.md`, "Response to the check, round 4").
- **Where the 5 ms brain speed limit is measured.** The three brain speed tests with a 5 ms limit miss on this test
  machine even when it is quiet, on revision B as on revision C. The brain's owners decide where the 5 ms is meant to
  be measured: on the robot's computer (the Raspberry Pi 5) or on any development machine (`LANDING-MIND.md`, "Open
  items for the owners"; CHECK-MIND M503). Until then the rule of "Known timing misses" holds; the limit is not widened.
- **The other timing misses** above stay possible on a loaded machine.

## Proof: this page followed on a fresh copy of the official tree (2026-12-17, 17:11 to 18:00 UTC, last closing round)

Copy: `tar` of the official `robot/` at 17:11 UTC without `__pycache__`, `.pytest_cache` and `persona/evals/heldout_r9`, with
this round's `LANDING-MIND.md` and re-made `docs.diff` (`64161fb8...`) put in as they are published, and this page as
published except its founder paragraphs and this proof section, which were written after the run (no step, command or
expected result differs). The other bundles as they are in the repository (table below). Every step was followed from step 0 to step 13 with every bundle, the commands
copied from the guide each step names, unchanged except the scratch paths (`B`, `W`, `R`, and the `/tmp` files of
`sim/REGENERATE.md` section 0 item 3 and `cad/REGENERATE.md` section 4, put in the private folder). Script and logs, kept in
the documents bundle: `docs/logs/close5_docs_landing_proof.sh`, `close5_docs_landing_proof.log` (the whole run),
`close5_docs_run_all.log` (step 6), `close5_docs_brain_pytest.log` (step 4), `close5_docs_timing_alone.sh` and
`close5_docs_timing_alone.log` (the run-alone counts), `close5_docs_compare.log`. Machine load 0.1 to 0.9 (4 shared cores,
quiet). No paid model was called; nothing ran on hardware.

| Step | Result |
|---|---|
| 0 base checks | design: the six `FAILED` lines named in step 0, plus 24 cache lines "FAILED open or read"; sim: 4 cache lines; cad, drawings: nothing; docs: exit 0; protocol, firmware, brain, integration: nothing; persona: the two round 4 files |
| 1 design | merge_master "229807 bytes, 129 steps logged"; grep nothing; budgets "RESULT: PASS (no failures; 5 warnings listed above)", **572 PASS, 5 WARN, 0 FAIL**; spec `7c9fa276...`; MASTER_SPEC `7dde1882...`; budgets.py `1936715e...` (255,661 bytes); budgets-report.txt `48bfedc6...` (76,892 bytes) |
| 2 protocol | 13 files; 379 vectors; limits.json `9dc2e59b...`, vectors.json `75e0e796...`; three checks up to date; selftest ok; **334 passed** |
| 3 firmware | 36 files; build ok (`RISHA_SANITIZE:BOOL=ON`); **ctest 187 of 187** (43.3 s); host smoke passed; **93 of 93 scenario runs** |
| 4 brain | 2, 3, 51 files; STOP_DESIGN patched; 13 expressions, matches; pytest **1 failed, 1369 passed** (529.2 s): the one failure is the named 5 ms speed test `test_round4_fixes4.py::test_r1_r2_...` (5.05 ms against 5 ms), so `doc_counts` printed STALE (3 lines) and exited 1, as step 4 of `LANDING-MIND.md` says; run alone 5 times: **4 of 5 passed**; quickstart "stood, glided, refused to drive in tall, sat" |
| 5 persona | 18 files (the `cp` line skipped: official tree); nothing left over; 13 expressions, matches; RESULT: PASS three times; **99 passed** |
| 6 integration | 20 files; collision_free "matches the gap map"; `run_all.sh` (30 min): every step passed but the brain unit tests and the brain test count, which failed only at the named 5 ms speed test `test_round4_fixes2.py::test_n1_...` (5.42 ms; 1 failed, 1369 passed, 543.0 s); run alone 5 times: **5 of 5 passed**. Passed: build, ctest 187, host smoke, quickstart, 31 of 31 protocol scenario runs, protocol 334, persona 99, integration 72 and 72, collision_free, cross-package 18 pass 0 warnings 0 failed, **differential 82 of 82 agree**, brain lost max **988.7 ms** standing, **968.7 ms** arcs and spins, **1,285.0 ms** tall (every run under 1,400 ms); paid step skipped |
| 7 cad | 17 files; params.json `a04a64df...`, check.py `39986533...`, render.py `def862e1...`. Section 4 taken: the patched `cad/` equals both the body lane's tree (`install-body`) and the body checker's tree rebuilt from clean (`install-body-check`; `diff -rq` exit 0 each), `design/spec.json` equals both (`cmp` exit 0); the section 4 commands: 155 paths, both `tar` exit 0, hash list **155 of 155 OK**; `CHECK_REPORT.md` "32 pass, 1 findings (WARN), 0 fail". Not rebuilt (32 min saved) |
| 8 drawings | 8 files; revision "C"; layout.json `484d095f...`, s06_keel.py `44d63d26...`; make_all exit 0, "gen_views: 67 parts", 15 pages, 15 sheets; check **155 passed, 0 failed, 0 warnings**, width "spec 204, CAD 204.4" |
| 9 sim apply | revision B sweep kept (`0027e16f...`); 18 files |
| 10 sim results | text tree (with `-x MUJOCO_LOG.TXT`) and spec equal to the bundle's result (exit 0 each; without `-x MUJOCO_LOG.TXT` exit 1, "Only in .../close5-body/robot/sim: MUJOCO_LOG.TXT" alone); `results/` emptied, archive `28071542...` unpacked: 97 of 97 OK; make_report 214 / 32 / 25 / 1, "1 listed with a proposal, 0 unlisted", "spec stamp: 0 of 52 ..."; **52 passed, 2 xfailed**; 0 "No explanation written yet"; SIM_REPORT.md rewritten byte for byte. The sweep was not re-run |
| 11 docs | 23 files; "wrote RISKS.md with 19 risks", `bom.py --check` exit 0; **`check_docs.py` RESULT: PASS** (1,026 / 232 / 74 / 38, 0 mismatches); **`test_check_docs.py` 68 passed** (43.5 s) |
| 12 final | budgets PASS; founder page `--check` exit 0 ("0 figures not found in spec.json", "page equals a rebuild from spec.json byte for byte"); drawings 155 passed; check_docs PASS; `run_all.sh` as step 6 |
| 13 finish | budgets PASS; the four backups removed; no `.rej` or `.orig` |

So the order runs from the first line to the last, and every promised result comes out: the only failures were two of the
three named 5 ms brain speed tests (one in step 4, one inside `run_all.sh`, with the count steps that fail with them), which
is the expected result on this machine under the rule of "Known timing misses"; each then passed alone (4 of 5 and 5 of 5).
Not repeated, and verified instead by the bundles' hash lists: the 3D model rebuild (155 of 155 files) and the 2 h 45 min
simulation sweep (97 of 97 files, stamp 0 of 52). After the run, `firmware/`, `brain/` and `integration/` are byte for byte
the mind lane's private copy (`scratchpad/revc/install-mind/robot`); `protocol/` differs only by `limits.revB.json`, which that
copy still holds; `persona/` only by round 4's own later files `persona/evals/round4/AUDIT.md` and `PROGRESS-audit.md`; `docs/`
equals the private copy the documents bundle was made from. (A pipe of the script's own, `python3 bom.py | head -1`, printed a
"Broken pipe" message; `bom.py` and `bom.py --check` themselves exit 0.)

**The bundles this guide was proven with** (sha256 first 8; files changed; bytes; as they are at the seal of the last round
and proved in the seal addendum below; the run above used design `42d53677` (8 files, 755,398 bytes), brain `649aa199`
(51 files, 434,247 bytes), persona `ec7122af` (18 files, 69,445 bytes) and docs `64161fb8` (23 files, 339,188 bytes); the
close5-fix-body addendum used design `2f0bc504` and docs `31e37215` with that brain and persona):

| Bundle | Diff | sha256 | Files | Bytes |
|---|---|---|---|---|
| design | `design/design.diff` (for review; the design step installs from `design/rev-c/`, `budgets.py` `161860a3...`) | `2f0bc504` | 8 | 773,108 |
| protocol | `protocol/protocol.diff` | `8ba071ea` | 13 | 339,546 |
| firmware | `firmware/firmware.diff` | `48755390` | 36 | 321,412 |
| brain | `brain/brain.diff` (with `brain/persona_STOP_DESIGN.diff` `83682a9a`, 1 file, 1,675 bytes, and `../proposals-mind/poses_brain.diff` `1c6a0dbc`, 2 files, and `expressions.diff` `c10f744c`, 3 files) | `3b852c28` | 51 | 450,043 |
| persona | `persona/persona.diff` | `230713a8` | 18 | 70,231 |
| integration | `integration/integration.diff` | `19277d19` | 20 | 301,872 |
| cad | `cad/cad.diff` (outputs: `cad/logs/cad_generated.sha256`, 155 files) | `6d6cf242` | 17 | 134,653 |
| drawings | `drawings/drawings.diff` | `b3e7bc70` | 8 | 33,171 |
| sim | `sim/sim.diff` (outputs: archive `28071542...`, `sim/logs/sim_generated.sha256`, 97 files) | `29b6bdd0` | 18 | 284,317 |
| docs | `docs/docs.diff` | `3cff3594` | 23 | 339,188 |

The candidate spec `design/rev-c/spec.json` was `9c21c9eb...` before and after (`7c9fa276...` once labelled in step 1).

**What this proof changed in the guides** (all text; no command of a bundle guide changed): the brain count (1370 then; 1377
since the seal addendum below) and the
rule for the three 5 ms speed tests in the step table, steps 1 to 6, step 12 and "Known timing misses" (CHECK-MIND M503, M504);
the 572 PASS count; step 0 names the six files of `design/REGENERATE.md` (B107); step 10 gives the comparison with
`-x MUJOCO_LOG.TXT` (B108); step 12.2 names the `--check` command alone (B106); step 11 the new documents figures; a new item
in "What stays open after landing"; `LANDING-MIND.md` step 1 the 572 PASS count. Step 0 and step 1 of `LANDING-MIND.md`
printed what they promise.

**Addendum: the design and documents bundles re-made (close5-fix-body lane, 2026-12-17, 19:23 to 19:25 UTC).** The body
re-check's B201 and B205 widened the design check's privacy guard once more (`budgets.py` `161860a3...`, 583 PASS, 5 WARN,
0 FAIL; was 572), and the documents bundle followed the count (`docs.diff` `31e37215...`: STATUS.md 583 and its test).
Nothing else in any bundle changed. A new fresh copy of the official tree (`tar`, no caches, no `persona/evals/heldout_r9`)
with this lane's `budgets.py`, report, design and docs bundles and this page put in, every bundle applied in this page's
order with the commands of the guides: step 0 as above (design: the six named `FAILED` lines, its two `budgets` files with the
new sha256 of `design/REGENERATE.md`, plus 24 cache lines); step 1 merge "229807 bytes, 129 steps logged", **583 PASS, 5 WARN,
0 FAIL**, spec `7c9fa276...`, MASTER_SPEC `7dde1882...`, `budgets.py` `161860a3...` (262,596 bytes), `budgets-report.txt`
`04c2e479...` (78,722 bytes); steps 2 to 6 applied and generated (13, 36, 2 / 3 / 51, 18, 20 files; 379 vectors; 13
expressions, matches; collision_free matches); step 7 with the comparison block of step 7 (exit 0 twice), 155 paths, **155
of 155 OK**; step 8 with the `NODE_PATH` line, make_all exit 0, 15 pages, **155 passed, 0 failed, 0 warnings**; steps 9 and
10 with the blocks of step 10: revision B sweep `0027e16f...`, 18 files, comparison exit 0 twice, archive `28071542...`,
**97 of 97 OK**, "spec stamp: 0 of 52 ...", **52 passed, 2 xfailed**, `SIM_REPORT.md` byte-identical; step 11: 23 files,
`bom.py --check` exit 0, 19 risks, **`check_docs.py` RESULT: PASS** (1,026 / 232 / 74 / 38, 0 mismatches), **`test_check_docs.py`
68 passed** (58.0 s); with `64161fb8...` instead, `check_docs.py` fails on exactly one line, the design count (572 against
583); step 12: budgets PASS, founder page `--check` exit 0, drawings 155 passed, check_docs PASS; step 13: backups removed,
no `.rej` or `.orig`. Not repeated, because nothing they read changed (only the design check's script and report and
`docs/` changed): the firmware build, ctest and scenarios, the brain and persona suites and `run_all.sh`; their results above
stand. Log: `design/logs/close5_fix_body_fresh_proof.log` (script `design/logs/scripts/close5_fix_body_fresh_proof.sh`).
This addendum also gave steps 7, 8 and 10 their command blocks (body re-check B204); this addendum ran them as written. No paid model was called; nothing ran on hardware.

**Addendum: the seal of the last round (close5-seal lane, 2026-12-17, 21:50 to 22:39 UTC).** After the addendum above the
mind side's last fix round re-made the brain bundle (`brain.diff` `3b852c28...`, 450,043 bytes, 51 files; CHECK-MIND M602: 1377
tests, was 1370) and the persona bundle (`persona.diff` `230713a8...`, 70,231 bytes, 18 files: the r7b record line of
`app/memory.py` and one README paragraph), and the integration bundle's guide texts (its diff unchanged). The documents bundle
followed the brain count (`docs.diff` `3cff3594...`: STATUS.md 1377 and its test D7; `docs/REGENERATE.md` section 8; CHECK-MIND
M701, body re-check B301). A new fresh copy of the official tree (`tar` at 21:50 UTC, no caches, no `persona/evals/heldout_r9`),
with this page as published except its founder paragraph "Ready", the bundle table with its heading, the brain count note in
"What this proof changed" and this addendum (written after the run; no step, command or expected result differs) and the new `docs.diff` put in; `LANDING-MIND.md` and every other bundle as they are in the repository (table above).
Every step from 0 to 13 was followed with every bundle, the commands copied from the guide each step names, unchanged except the
scratch paths, the heavy steps included. Machine load 0.0 to 0.9 (4 shared cores).

| Step | Result |
|---|---|
| 0 base checks | design: the six named `FAILED` lines plus 24 cache lines; sim: 4 cache lines; cad, drawings: nothing; docs: exit 0; protocol, firmware, brain, integration: nothing; persona: the two round 4 files |
| 1 design | merge_master "229807 bytes, 129 steps logged"; grep nothing; budgets "RESULT: PASS (no failures; 5 warnings listed above)", **583 PASS, 5 WARN, 0 FAIL**; spec `7c9fa276...`; MASTER_SPEC `7dde1882...`; budgets.py `161860a3...` |
| 2 protocol | 13 files; 379 vectors; limits.json `9dc2e59b...`, vectors.json `75e0e796...`; three checks up to date; selftest ok; **334 passed** |
| 3 firmware | 36 files; build ok (`RISHA_SANITIZE:BOOL=ON`); **ctest 187 of 187**; host smoke passed; **93 of 93 scenario runs** |
| 4 brain | 2, 3, 51 files; STOP_DESIGN patched; 13 expressions, matches; pytest **1 failed, 1376 passed** (529.4 s): the one failure is the named 5 ms speed test `test_round4_fixes4.py::test_r1_r2_...` (5.04 ms against 5 ms), so `doc_counts` printed STALE (3 lines) and exited 1, as step 4 of `LANDING-MIND.md` says; run alone 5 times: **5 of 5 passed**; quickstart "stood, glided, refused to drive in tall, sat" |
| 5 persona | 18 files (the `cp` line skipped: official tree); nothing left over; 13 expressions, matches; RESULT: PASS three times; **99 passed** |
| 6 integration | 20 files; collision_free "matches the gap map"; `run_all.sh` (30 min): every step passed but the brain unit tests and the brain test count, which failed only at the named 5 ms speed test `test_round4_fixes2.py::test_n1_...` (5.27 ms; 1 failed, 1376 passed, 531.4 s); run alone 5 times: **5 of 5 passed**. Passed: build, ctest 187, host smoke, quickstart, 31 of 31 protocol scenario runs, protocol 334, persona 99, integration 72 and 72, collision_free, cross-package 18 pass 0 warnings 0 failed, **differential 82 of 82 agree**, brain lost max **990.3 ms** standing, **972.6 ms** arcs and spins, **1,285.3 ms** tall (every run under 1,400 ms); paid step skipped |
| 7 cad | 17 files; params.json `a04a64df...`, check.py `39986533...`, render.py `def862e1...`; the comparison block of step 7: `diff -rq` exit 0 against `install-body` and `install-body-check`, `cmp` exit 0 each; 155 paths, both `tar` exit 0, hash list **155 of 155 OK**; "32 pass, 1 findings (WARN), 0 fail". Not rebuilt |
| 8 drawings | 8 files; revision "C"; layout.json `484d095f...`, s06_keel.py `44d63d26...`; make_all exit 0, "gen_views: 67 parts", 15 pages, 15 sheets; **155 passed, 0 failed, 0 warnings**, width "spec 204, CAD 204.4" |
| 9 sim apply | revision B sweep kept (`0027e16f...`); 18 files |
| 10 sim results | the blocks of step 10: comparison with `-x MUJOCO_LOG.TXT` exit 0, `cmp` exit 0 (without it exit 1 on `MUJOCO_LOG.TXT` alone); archive `28071542...`, **97 of 97 OK**; make_report 214 / 32 / 25 / 1, "1 listed with a proposal, 0 unlisted", "spec stamp: 0 of 52 ..."; **52 passed, 2 xfailed**; 0 "No explanation written yet"; SIM_REPORT.md rewritten byte for byte. The sweep was not re-run |
| 11 docs | 23 "checking file" lines, apply exit 0; "wrote RISKS.md with 19 risks", `bom.py --check` exit 0; **`check_docs.py` RESULT: PASS** (1,026 / 232 / 74 / 38, 0 mismatches); **`test_check_docs.py` 68 passed** (44.0 s) |
| 12 final | budgets PASS; founder page `--check` exit 0 ("0 figures not found in spec.json", "page equals a rebuild from spec.json byte for byte"); drawings 155 passed; check_docs PASS; `run_all.sh` as step 6 |
| 13 finish | budgets PASS; the four backups removed; no `.rej` or `.orig` |

After the run, on the same landed tree: with the documents bundle before the seal (`31e37215...`) `check_docs.py` fails on exactly
one line, the brain count ("'revision C, 1370 tests passed': brain test count (brain/VERIFICATION.md) is 1377"); with `64161fb8...`
on two (that line and the design count 572 against 583). The fix removed once (STATUS.md's brain line back to 1370):
`check_docs.py` fails on that line and `test_check_docs.py` gives 2 failed, 66 passed (`test_clean_copy_passes`, D7); restored,
PASS. So the order runs from the first line to the last with the bundles of the table above, and every promised result comes out:
the only failures were two of the three named 5 ms brain speed tests (with the count steps that fail with them), the expected
result on this machine under the rule of "Known timing misses"; each then passed 5 of 5 alone. Not repeated, and verified instead
by the bundles' hash lists: the 3D model rebuild (155 of 155 files) and the 2 h 45 min simulation sweep (97 of 97 files, stamp 0
of 52). Script and logs, kept in the documents bundle: `docs/logs/close5_seal_landing_proof.sh` and `.log` (the whole run),
`close5_seal_brain_pytest.log` (step 4), `close5_seal_run_all.log` (step 6), `close5_seal_check_docs_fresh.log`,
`close5_seal_test_check_docs_fresh.log`, `close5_seal_check_docs_with_31e37215.log`, `close5_seal_check_docs_with_64161fb8.log`,
`close5_seal_mutation_check_docs.log`, `close5_seal_mutation_test_check_docs.log`. What this addendum changed in this page (all
text): the brain count of step 4 (1377), the documents bundle's hash in "Before you start" and step 11, step 11's sentences on the
earlier documents bundles, the founder paragraph "Ready", the bundle table and its heading. `LANDING-MIND.md` steps 0 and 1
printed what they promise and were not changed. No paid model was called; nothing ran on hardware.

## Earlier proof (record): this page followed on a fresh copy of the official tree (2026-12-17, 08:09 to 08:59 UTC)

The record of that run, with the figures and bundles of that morning (505 PASS, brain 1359, sim 51 passed, `docs.diff`
`cb2d2e84...` and then `9b0231d2...`); the proof above replaces it.

Copy: `tar` of the official `robot/` at 08:09 UTC without `__pycache__`, `.pytest_cache` and `persona/evals/heldout_r9`,
with the first drafts of this page, `LANDING-MIND.md`, `../APPLY.md` and `design/REGENERATE.md` put in (the corrections
this proof found, listed at the end, were written after it; none changes a command of a bundle guide). Every step was followed
from step 0 to step 13 with every bundle, the commands copied from the guide each step names, unchanged except the
scratch paths (`B`, `W`, and the `/tmp` file of `sim/REGENERATE.md` section 0 item 3, put in the private folder). The
three scripts and their logs are in `scratchpad/revc/close-guide/scripts/landA.sh`, `landB.sh`, `landC.sh` and
`scratchpad/revc/close-guide/logs/landA.log`, `landB.log`, `landC.log`, `run_all.log` (`scratchpad` =
`/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad`; a scratch area may be cleared). Machine
load 1.0 to 3.3 (4 shared cores). No paid model was called; nothing ran on hardware.

| Step | Result |
|---|---|
| 0 base checks | design: the six `FAILED` lines named in step 0, plus 24 cache lines "FAILED open or read"; sim: 4 cache lines; cad, drawings: nothing; docs: exit 0; protocol, firmware, brain, integration: nothing; persona: the two round 4 files |
| 1 design | merge_master "229807 bytes, 129 steps logged"; grep nothing; budgets "RESULT: PASS (no failures; 5 warnings listed above)", 505 PASS, 0 FAIL; spec `7c9fa276...`; MASTER_SPEC `7dde1882...`; budgets.py `6e61894c...` (201,747 bytes); budgets-report.txt `47c32a5a...` (65,927 bytes) |
| 2 protocol | 13 files; 379 vectors; limits.json `9dc2e59b...`, vectors.json `75e0e796...`; three checks up to date; selftest ok; 334 passed |
| 3 firmware | 36 files; build ok; ctest 187 of 187 (48.5 s); host smoke passed; 93 of 93 scenario runs |
| 4 brain | 2, 3, 51 files; STOP_DESIGN patched; 13 expressions, matches; **1359 passed** (553.3 s); doc_counts exit 0; quickstart "stood, glided, refused to drive in tall, sat" |
| 5 persona | 18 files (the `cp` line skipped: official tree); nothing left over; 13 expressions, matches; RESULT: PASS three times; 99 passed |
| 6 integration | 20 files; collision_free "matches the gap map"; `run_all.sh` **ALL PASSED** (30 min): ctest 187, host smoke, quickstart, 31 of 31 protocol scenario runs, protocol 334, persona 99, brain 1359 (517.8 s), brain count, integration 72 and 72, collision_free, cross-package 18 pass 0 warnings 0 failed, differential 82 of 82 agree, brain lost max 990.4 ms standing, 972.7 ms arcs and spins, 1330.1 ms tall (every run under 1,400 ms); paid step skipped. No timing miss this time |
| 7 cad | 17 files; params.json `a04a64df...`, check.py `39986533...`, render.py `def862e1...`. Section 4 taken: the patched `cad/` equals both the body lane's tree (`install-body`, whose outputs the hash list records) and the body checker's tree that was rebuilt from clean (`install-body-check`; `diff -rq` exit 0 each), `design/spec.json` equals both (`cmp` exit 0), and `cad.diff` is the same file (`6d6cf242...`) the checker rebuilt from; outputs copied, hash list **155 of 155 OK**; `CHECK_REPORT.md` "32 pass, 1 findings (WARN), 0 fail". Not rebuilt (32 min saved) |
| 8 drawings | 8 files; revision "C"; layout.json `484d095f...`, s06_keel.py `44d63d26...`; make_all exit 0, "gen_views: 67 parts", 15 pages, 15 sheets; check **155 passed, 0 failed, 0 warnings**, width "spec 204, CAD 204.4"; the 15 SVG sheets and `check-report.json` equal the body lane's |
| 9 sim apply | revision B sweep kept (`0027e16f...`); 18 files |
| 10 sim results | text tree equals the bundle's result, spec equal (exit 0 each); `results/` emptied, archive `fe24c61b...` unpacked: 97 of 97 OK; make_report 214 / 32 / 25 / 1, "1 listed with a proposal, 0 unlisted", "spec stamp: 0 of 52 ..."; **51 passed, 2 xfailed**; 0 "No explanation written yet"; SIM_REPORT.md rewritten byte for byte |
| 11 docs | 23 files; BOM and risks as stated ("wrote RISKS.md with 19 risks", `bom.py --check` exit 0); **`check_docs.py` RESULT: FAIL**, the three STATUS.md lines of step 11; `test_check_docs.py` 1 failed, 59 passed. `docs/` equals the body lane's private copy, which shows the same three lines |
| 12 final | budgets PASS; founder page `--check` exit 0 ("0 figures not found", "page equals a rebuild ... byte for byte"; on the labelled spec); drawings 155 passed; check_docs FAIL (as step 11) |
| 13 finish | budgets PASS; the four backups removed |

So the order runs from the first line to the last, and every promised result comes out except the documents check,
whose bundle is older than the last mind bundles (step 11). That is a fault of the documents bundle, reported here; it
was not changed.

**Against the mind lane's private copy** (`scratchpad/revc/install-mind/robot`, where all its checks ran), `diff -rq`
of the five mind packages (`logs/compare_mind.log`): `firmware/`, `brain/`, `integration/` identical; `protocol/`
differs only by `limits.revB.json`, which that copy still holds (it never ran step 13); `persona/` differs only by
round 4's own later work in the official tree, `persona/evals/round4/AUDIT.md` (new) and `PROGRESS-audit.md` (one
of the two files step 0 names). `docs/`, `sim/` and the drawing sheets equal the body lane's private copy
(`logs/compare_body.log`).

**What this proof changed in the guides:** step 0 now names the cache lines a clean copy prints (design 24, sim 4);
step 10 says to unpack into an empty `results/` and points to the two commands of `sim/VERIFICATION.md` section 0;
step 12 names the drawings line to read; the times are measured; step 11 and "Before you start" say the documents
bundle must be re-made first. `LANDING-MIND.md` steps 0 and 1 printed what they promise; they gained cross-references
to this page and `design/REGENERATE.md` and the 505 PASS count. `design/REGENERATE.md`'s base check now prints six
lines (`design/rev-c/APPLY.md` gained its pointer section to this page).

**Addendum: the documents steps with the re-made bundle (2026-12-17, 09:15 to 09:17 UTC).** A new fresh copy of the
official tree (`tar`, no caches, no `persona/evals/heldout_r9`), every bundle applied in this page's order with
`docs.diff` `9b0231d2...`: step 0 as above; steps 1, 2 (334 passed), 5 (PASS three times), 7 (155 of 155), 8 (155
passed), 9 and 10 (97 of 97, stamp 0 of 52, 51 passed 2 xfailed) as in the table; **step 11: 23 files, `check_docs.py`
RESULT: PASS (1,026 / 232 / 73 / 38, 0 mismatches), `test_check_docs.py` 65 passed**; step 12: budgets PASS, founder page
`--check` exit 0, drawings 155 passed, check_docs PASS; step 13 backups removed. The firmware build, ctest and
scenarios, the brain and persona suites and `run_all.sh` were not repeated: `diff -rq` of that landed tree against the
tree of the proof above with the new documents shows only guide texts in `design/rev-c`, `docs.diff`, the drawings PDF
(its creation date) and `drawings/views/partviews.json.gz` (gzip header, content equal), so the results above stand.
Logs: `docs/logs/close_docs_landing_proof.log`, `close_docs_check_docs_fresh.log`, `close_docs_test_check_docs_fresh.log`,
`close_docs_compare_fresh_vs_land.log`. No paid model was called; nothing ran on hardware.
