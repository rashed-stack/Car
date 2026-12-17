# Landing revision C: the one order for all ten packages

This page is the order. It holds no install command of its own: every step points to the guide that holds the
commands and the expected results (a bundle's `REGENERATE.md` or a step of `LANDING-MIND.md`), so that each command
has one source. Where this page and a guide disagree on a figure, the guide named in the step is newer only if its
date is later than this page's proof (section "Proof" at the end); otherwise report the difference.

## For the founder

**What landing means.** Revision B is the robot's official design today. Revision C is finished and checked, but it
is a candidate: it is in force only after you say yes. Landing means putting revision C into all ten parts of the
robot's files (the design, the 3D model, the drawings, the simulation, the documents, the link between brain and body,
the safety controller's software, the brain, the character and the whole-robot checks) from prepared bundles, then
running every check. Nothing is bought, nothing is built, and nothing runs on a real robot.

**What must be decided first.**
1. **Yes to revision C** ("The big one" at the top of `../FOUNDER_DECISIONS.md`). Without it, nothing here starts.
2. **The other 38 decisions can wait.** Each has a safe answer that is already written into revision C, so landing
   with the safe answers is safe. Any answer that differs from the safe answer is a change of the spec: the spec's
   fingerprint changes, and the bundles and checks stamped with it must be re-made before landing (`../APPLY.md`, "To
   change revision C later"; the 3D model and the 2 h 45 min simulation too if the answer touches the body). The list,
   with the cost of each answer and its deadline, is `../FOUNDER_DECISIONS.md`. Decision 19 (the keel screws) only
   clears one of the five warnings once you and the lead approve it (`../APPLY.md` step 1).

**How long it takes.** About 50 minutes of computer time with the prepared 3D model and simulation results (measured:
section "Proof"), most of it the whole-robot check of step 6 (30 minutes) and the brain tests of step 4 (9 minutes).
About 32 minutes more if the 3D model is rebuilt, and 2 h 45 min more if the simulation is ever re-run (not needed:
its results are stamped with the spec and accepted, step 10).

**Ready.** On 2026-12-17 the whole order ran to the end and every check passed except the documents check (step 11),
because three lines of the status page quoted the test counts from before the last protocol, firmware and brain
fixes. The documents bundle was re-made the same day (`docs.diff` `9b0231d2...`, `docs/REPORT.md` last section), and
the documents steps 11 and 12 then passed on a fresh copy of the official tree (section "Proof", addendum). No figure
of the robot changed.

**What it costs.** USD 0 for landing. Two optional paid checks with the real language model come after it and wait
for your go-ahead (about USD 2 to 3 in all, step 14).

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
- Every bundle is final. In particular the documents bundle was made after the last protocol, firmware, brain,
  persona and integration bundles: `docs/REGENERATE.md` section 3 (re-made 2026-12-17, `docs.diff` `9b0231d2...`).
- `apply/design-mind/` is an older record of the design step (it still quotes 457 PASS and budgets `4ca9bd64...`).
  The design step is `apply/design/REGENERATE.md`, the same commands as `LANDING-MIND.md` step 1.

## The order

| Step | Package | Guide to follow | Time (proof run) | Must come out |
|---|---|---|---|---|
| 0 | all ten | base checks, below | under 1 min | only the files named below print |
| 1 | design | `LANDING-MIND.md` step 1 (= `design/REGENERATE.md` steps 0 and 1) | under 1 min | spec `7c9fa276...`; budgets PASS |
| 2 | protocol | `LANDING-MIND.md` step 2 | under 1 min | 334 passed |
| 3 | firmware | `LANDING-MIND.md` step 3 (both blocks) | 6 min (scenarios 4) | ctest 187 of 187; 93 of 93 scenario runs |
| 4 | brain | `LANDING-MIND.md` step 4 | 9.5 min | 1359 passed |
| 5 | persona | `LANDING-MIND.md` step 5 | 2 min | 99 passed; PASS three times |
| 6 | integration | `LANDING-MIND.md` step 6 | 30 min | `run_all.sh` ALL PASSED |
| 7 | cad | `cad/REGENERATE.md` sections 0 to 2 (or its section 4) | under 1 min with section 4; about 32 min rebuilt | 32 PASS, 1 WARN, 0 FAIL |
| 8 | drawings | `drawings/REGENERATE.md` sections 0 to 2 | under 1 min | 155 passed, 0 failed |
| 9 | sim (apply) | `sim/REGENERATE.md` sections 0 and 1 | under 1 min | 18 files patched |
| 10 | sim (results) | `sim/REGENERATE.md` section 4 (stamped results accepted) | under 1 min | stamp 0 of 52; 51 passed, 2 xfailed |
| 11 | docs (last) | `docs/REGENERATE.md` sections 1 to 3 | about 1 min | `check_docs.py` RESULT: PASS; `test_check_docs.py` 65 passed |
| 12 | final checks | below | under 1 min | every check as below |
| 13 | finish | `LANDING-MIND.md` step 7 (= `design/REGENERATE.md` step 12) | under 1 s | budgets PASS; backups gone |
| 14 | paid checks | `LANDING-MIND.md` "The paid checks after landing" | founder's go-ahead | |

Why this order: the design step comes first because every package reads `design/spec.json`. The mind packages go
next in the order `LANDING-MIND.md` gives (each patches files the one before makes). The documents check goes last,
because it compares the documents with the records of the protocol, firmware, brain, 3D model, drawings and
simulation, and the integration record; without the mind bundles it fails on 10 lines (`docs/REGENERATE.md` section 3, body check B3;
7 with the earlier `docs.diff`).

### Step 0. Check the base of every bundle, before any change

Each bundle lists the files it expects. Run all ten checks before step 1 (later steps change files another list
names):
- design: `design/REGENERATE.md`, "Before you start" 1. Six lines print, all `FAILED`, none an install input: the five
  that guide names, and `design/rev-c/APPLY.md` (its pointer section to this page, added 2026-12-17).
- cad, drawings, sim: each `REGENERATE.md` section 0 (the `base.sha256` line). Each prints nothing.
- docs: `docs/REGENERATE.md` section 1, first line. Exit 0.
- protocol, firmware, brain, persona, integration: `LANDING-MIND.md` step 0. Only the persona line prints, two files
  of round 4's own later work.

On a clean checkout (no `__pycache__` or `.pytest_cache` folders, which version control does not keep) two lists
also print lines for those caches, all ending "FAILED open or read" (with "No such file or directory" warnings): the
design list names 24 cache files (`design/rev-b/...` and `design/rev-c/tools/__pycache__/...`), the sim list 4
(`sim/.pytest_cache/...`). They are not install inputs; ignore them (the protocol line of `LANDING-MIND.md` step 0
filters them out the same way). Anything else printed means that file changed after the bundles were made: stop and
look at it.

### Steps 1 to 6. Design and the mind packages

Follow `LANDING-MIND.md` steps 1 to 6 exactly, with its `B` and `W`. Notes for the official tree:
- Step 5's `cp` line is for a copy of the base only: on the official tree skip it (the file is already there).
- Step 6 runs `integration/run_all.sh`, the whole stack without the paid model (30 minutes in the proof run). A timing test that
  fails under load: see "Known timing misses" below. Never widen a limit.

### Step 7. The 3D model

`cad/REGENERATE.md`: section 0 (the spec check), section 1 (apply `cad.diff`), then the rebuild of section 2 (13
commands, about 32 minutes at `nice -n 19`). Section 4 is the shortcut: if the patched `cad/` and `design/spec.json`
are byte for byte the tree the body lane and the body checker built from (the body checker rebuilt it from clean,
`CHECK-BODY.md` section 2), copy the finished outputs and check them with the bundle's hash list
(`cad/logs/cad_generated.sha256`, 155 files). The proof run took the shortcut (section "Proof" says how it was
compared).

### Step 8. Drawings

`drawings/REGENERATE.md` sections 0 to 2. Needs step 7's `cad/out/views/` and `cad/out/parts.json`.

### Steps 9 and 10. Simulation: apply, then accept the stamped results

`sim/REGENERATE.md` section 0 (including item 3, the revision B sweep kept aside) and section 1 (apply `sim.diff`).
The simulation sweep (2 h 45 min) is **not** re-run. Every one of its 52 results carries a stamp of the spec values it
was run with, and the report refuses a result whose stamp does not match the installed spec. Accept the results as
`sim/REGENERATE.md` section 4 says: only if `sim/` and `design/spec.json` are byte for byte the bundle's result, empty
`sim/results/` first (as section 3 does with `rm -rf results`, so that no revision B result is left beside the new
ones), unpack the outputs archive inside `sim/`, check its per-file list (97 files), then run the
two commands of `sim/VERIFICATION.md` section 0 (as patched by step 9): `make_report.py` must print "spec stamp: 0 of 52
results run with other spec values or unstamped", and the sim tests "51 passed, 2 xfailed". The spec does not change in
landing, so the stamps hold. Re-run the sweep (section 3) only if the spec changed.

The prepared 3D model and simulation outputs are kept in the scratch area named in `cad/REGENERATE.md` section 4 and
`sim/REGENERATE.md` section 4. If that area has been cleared, the shortcuts are gone: rebuild the model (32 minutes)
and re-run the sweep (2 h 45 min).

### Step 11. Documents, last

`docs/REGENERATE.md` section 1 (apply), section 2 (`bom.py`, `gen_risks.py`, `check_docs.py`, `test_check_docs.py`)
and section 3 (what must be in place first; what to do if another package's record moved after the docs bundle).

**Expected (re-made bundle, 2026-12-17):** 23 "checking file" lines, apply exit 0; `bom.py --check` exit 0; "wrote RISKS.md
with 19 risks"; `check_docs.py` "TOTAL figures: 1026 ... FAIL 0", labelled 232 mismatches 0, measured 73 mismatches 0,
decisions 38 mismatches 0, `RESULT: PASS`; `test_check_docs.py` 65 passed (about 45 s). With the earlier `docs.diff`
(`cb2d2e84...`) this step failed on three STATUS.md lines (protocol 333, firmware "180 of 180", brain 1320; 59 passed,
1 failed); that bundle is replaced. The documents check reads the integration record too, so step 6's patch must be in
place (it is, in this order). If any check here fails, do not edit the documents by hand during landing; stop and report.

### Step 12. The final checks

All on the landed tree, before step 13 removes the backups:
1. Budgets: the first line of `design/REGENERATE.md` step 12: `RESULT: PASS`.
2. Founder page: `make_founder_page.py --check`, the last command of `../APPLY.md` "To change revision C later", run in
   `design/rev-c/`: exit 0.
3. Drawings: `check.py -v` of `drawings/REGENERATE.md` section 2: its line "check.py: 155 passed, 0 failed, 0 warnings"
   (with `-v` it is not the last line).
4. Documents: `check_docs.py` of `docs/REGENERATE.md` section 2: `RESULT: PASS`.
5. The whole stack's free steps: the `run_all.sh` of step 6 (`LANDING-MIND.md` step 6), which ends `ALL PASSED`.
   Steps 7 to 11 change nothing it reads, so it need not run again unless a mind package changed after step 6.

### Step 13. Finish

`LANDING-MIND.md` step 7 (the same two lines as `design/REGENERATE.md` step 12): budgets PASS, the four revision B
backups removed. Then commit the branch with every log.

### Step 14. The paid checks (wait for the founder's go-ahead)

`LANDING-MIND.md`, "The paid checks after landing": the brain app end to end with the real model (about USD 0.01, then
a few cents), then one run of the unseen character set (about USD 2), each with its stop rules. Never run as part of
landing.

## Known timing misses under load

Timing tests can miss on a busy machine. When one fails: run it alone three times with the command named here and
report all three counts; never widen its limit, never re-run the whole suite until it passes.

| Test | Where it runs | Seen | Run alone with |
|---|---|---|---|
| `scn_b_slope_rule` (SLOPE_MODE event within 25 ms) | step 3, scenarios | 37.9 ms once in nine runs | `LANDING-MIND.md` step 3, the `--only scn_b_slope_rule` command |
| `test_round4_fixes4.py::test_r1_r2_..._are_fast` (5 ms) | steps 4 and 6, brain suite | 5.01 ms and 5.38 ms in the mind lane's two whole-stack runs of 2026-12-17 (passed in this page's proof) | `LANDING-MIND.md` step 6 run-alone block, line 1 |
| `test_round4_fixes3.py::test_w3_..._under_5_ms` (5 ms) | steps 4 and 6, brain suite | 6.10 ms once | the same block, line 2 |
| `test_round4_fixes4.py::test_r1_the_hold_comes_before_the_model_turn_...` | steps 4 and 6 | once (heartbeat helper, fixed in round 4) | the same block, line 3 |
| differential `b_slope_while_driving` (stop within 5 mm) | step 6 | 6 mm once | the same block, line 4 |
| `test_skill_clips.py::...settle.json` on the virtual controller | step 6 | once (heartbeat helper, fixed in round 4) | the same block, line 5 |
| firmware host smoke test | steps 3 and 6 | once, a tick 237.6 ms late | the same block, line 6 |

When a brain 5 ms test fails inside `run_all.sh`, the "brain test count" step fails with it (the count then reads
"1 failed"); that is the same miss, not a second one.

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
- **The paid checks** (step 14) have not run on revision C.
- **The founder decisions:** 38 open, each with its safe answer in the spec (`../FOUNDER_DECISIONS.md`); budgets keeps
  its 5 warnings until decision 19 and the bench results come.
- **The knock is bench-gated:** compiled off until the week-7 tip bench measures the bill tip (decision 35).
- **The cliff sensor part name** `cliff_sensors_x4` (it holds six sensors) stays: renaming it is a spec change, which
  would also force the 32-minute model rebuild and the 2 h 45 min simulation (`design/REPORT.md`, "Deferred", B5).
- **Two test changes of the mind check stay uncaught** (S10, S13: an edge observer branch no input reaches; it moves
  nothing; `CHECK-MIND.md`, "Response to the check, round 4").
- **The timing misses** above stay possible on a loaded machine.

## Proof: this page followed on a fresh copy of the official tree (2026-12-17, 08:09 to 08:59 UTC)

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
