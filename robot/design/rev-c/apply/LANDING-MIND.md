# Landing the revision C mind side: design, protocol, firmware, brain, persona, integration

**For the founder, in short.** Six prepared bundles put revision C into the robot's software: the spec, the
link between brain and body (protocol), the body's controller (firmware), the brain, the character (persona)
and the checks that run all of them together (integration). This guide applies them in that order, one
command at a time, each with the result you should see. It was last followed from the first line to the last on a
fresh copy of the base on 2026-12-17, after the last round of stage 2 (`CHECK-MIND.md`, "Response to the re-check,
last round"): every step gave its expected result, and the whole-robot run of step 6 ended `ALL PASSED`: the brain's
1,377 tests passed (the three 5 ms speed tests too, this time), the two controllers agreed in 82 of 82 comparisons,
and losing the brain sat the robot within 1,284 ms at most (limit 1,400 ms; section "Proof" at the end). On this test
machine three brain speed tests with a 5 ms limit can still miss, as they do on revision B; step 6 says what to do
then. Nothing here costs money until the two paid checks at the end, which your yes of 2026-12-18 allows (about USD 2 to 3 in
all; `../ADOPTION.md`). Nothing was run on hardware. *Update 2026-12-18, after the landing:* both paid checks have run on revision C (one run each; paid check 1 in simulation), and no stop rule fired in either; records `../landing/PAID-CHECK-1.md` and `../landing/PAID-CHECK-2.md`.

Paths are relative to the repository's `robot/` folder. `python3` is the plain Python with pytest and numpy.
Heavy steps (the firmware build, the brain and integration suites) run one at a time with `nice -n 19`. Use
fresh scratch folders for the build and the integration work (`B` and `W` below); `W` must be yours and not
writable by others (`run_all.sh` refuses it otherwise).

**The order for all ten packages** (these six and the body bundles cad, drawings, sim and docs) is `LANDING.md` in
this folder: it runs this guide's steps 0 to 6, then the body bundles, the documents check last and this guide's
step 7. Use this guide alone only to land the mind side.

This guide replaces APPLY.md steps 0, 1 and 6 to 10 for these six packages. Where a bundle's own
`REGENERATE.md` gives a different count, this guide is newer: the integration lane fixed causes in the protocol,
firmware and brain bundles on 2026-12-16 and re-made those three diffs (each bundle's `REPORT.md`, section
"Integration lane update"); the CHECK-MIND fix round re-made the firmware, brain and integration diffs again the
same day (section "CHECK-MIND fix round 1" of each REPORT), round 2 and round 3 the firmware and brain diffs (sections
"CHECK-MIND round 2" and "CHECK-MIND round 3" of those two REPORTs; the integration bundle is unchanged by both), round 4
and round 4.1 the firmware, brain and persona diffs (sections "CHECK-MIND round 4" and "CHECK-MIND round 4.1"; the
integration bundle is unchanged by both), round 5 the brain and persona diffs (section "CHECK-MIND round 5" of the brain
REPORT, "Closing stage 2, round 5" of the persona REPORT; the protocol bundle's `REGENERATE.md` was corrected to the
figures step 2 gives, its diff unchanged), and the last round of stage 2 the brain and persona diffs again (section
"Closing stage 2, last round" of both REPORTs; the integration bundle's `REGENERATE.md` corrected, its diff
unchanged).

```sh
cd robot
B=/some/scratch/build          # the firmware build folder
W=/some/private/work           # the integration work folder
mkdir -p -m 700 $W
```

## Step 0. Check the base, before any change

Each bundle lists the files it expects (`base.sha256`). Check them all now: the later steps change some of the
files that another bundle's list names (step 4 changes three persona files).

```sh
grep -E "  protocol/" design/rev-c/apply/protocol/base.sha256 | grep -v "__pycache__\|\.pytest_cache" | sha256sum -c --quiet
sha256sum -c --quiet design/rev-c/apply/firmware/base.sha256
sha256sum -c --quiet design/rev-c/apply/brain/base.sha256
sha256sum -c --quiet design/rev-c/apply/persona/base.sha256
sha256sum -c --quiet design/rev-c/apply/integration/base.sha256
```

Expected: nothing printed, every line exit 0. On today's official tree the persona line names exactly two files,
round 4's own later changes (`persona/evals/round4/PROGRESS-audit.md`, `persona/tests/test_round4_fixes.py`);
anything else printed means that file changed after the bundles were made: look at it before going on. The body
bundles' base checks (design, cad, drawings, sim, docs) are in their own `REGENERATE.md`; `LANDING.md` step 0 runs
all ten.

## Step 1. Design files (spec revision C): `apply/design/`

The same commands as `apply/design/REGENERATE.md` steps 0 and 1, which also lists every file's sha256 after the step
and the five warnings (`apply/design-mind/` is an older record of this step and still quotes 457 PASS and the
earlier `budgets.py`).

```sh
cp design/spec.json      design/spec.revB.json
cp design/MASTER_SPEC.md design/MASTER_SPEC.revB.md
cp design/budgets.py     design/budgets.revB.py
cp protocol/limits.json  protocol/limits.revB.json
ls design/spec.revA.json
cd design/rev-c
python3 - <<'PY'
import json
s = json.load(open("spec.json"))
s["revision"] = "C"
json.dump(s, open("spec.json", "w"), indent=2, ensure_ascii=False); open("spec.json", "a").write("\n")
PY
python3 tools/merge_master.py spec.json MASTER_SPEC.md --report merge/merge_master.log
cd ../..
cp design/rev-c/spec.json       design/spec.json
cp design/rev-c/MASTER_SPEC.md  design/MASTER_SPEC.md
cp design/rev-c/budgets.py      design/budgets.py
(cd design && python3 budgets.py --save | tail -1)
sha256sum design/spec.json
```

Expected: every command exits 0; `merge_master.py` "wrote MASTER_SPEC.md, 229807 bytes, 129 steps logged";
`budgets.py` "RESULT: PASS (no failures; 5 warnings listed above)" (583 PASS, 5 WARN, 0 FAIL since the close5-fix-body
lane of 2026-12-17 (B201, B205); 572 before it, 505 before the close5-body lane's wider privacy guard, 457 before the
body lane's first guard; the count is in
`design/budgets-report.txt`, which `--save` writes); `design/spec.json` sha256
`7c9fa276442d314586af05a4d58c400a8ea370070bc9c825b1998711a2ce1059`.

## Step 2. Protocol 2.1: `apply/protocol/`

```sh
patch -p1 --dry-run < design/rev-c/apply/protocol/protocol.diff > /dev/null
patch -p1           < design/rev-c/apply/protocol/protocol.diff | grep -c "^patching file"
cd protocol
python3 gen_limits.py | tail -1; python3 gen_messages.py | tail -1; python3 gen_vectors.py | tail -1
sha256sum limits.json vectors.json
python3 gen_limits.py --check && python3 gen_messages.py --check && python3 gen_vectors.py --check
python3 ref_codec.py --selftest
nice -n 19 python3 -m pytest -q -p no:cacheprovider tests | tail -1
cd ..
```

Expected: dry run exit 0; 13 files patched; "379 vectors"; `limits.json`
`9dc2e59be23aac36ebc850c6a0a868ef521a249f0a4d6f6401bdf9e4fffc2204`, `vectors.json`
`75e0e7969431812095f043153893992938a2934b8ce2f63ce040bb7432eb7abf` (protocol SPEC_ISSUES C-8; the protocol
`REGENERATE.md` prints the same since round 5); the three checks "up to date"; "ref_codec selftest
ok: protocol 2.1, 32 messages"; `334 passed`.

## Step 3. Firmware: `apply/firmware/`

```sh
patch -p1 --dry-run < design/rev-c/apply/firmware/firmware.diff > /dev/null
patch -p1           < design/rev-c/apply/firmware/firmware.diff | grep -c "^patching file"
nice -n 19 cmake -S firmware -B $B -DCMAKE_BUILD_TYPE=Release > /dev/null
nice -n 19 cmake --build $B -j2 > /dev/null && echo build ok
(cd $B && nice -n 19 ctest 2>&1 | tail -3)
$B/risha_mcu_host --port 27391 --quiet & sleep 1
python3 firmware/tools/host_smoke.py --port 27391 | tail -1; kill %1
```

Then the protocol scenarios, as a command of its own (piped together with the lines above, the summary line was
once lost; CHECK-MIND M8):

```sh
nice -n 19 python3 firmware/tools/run_scenarios.py --host $B/risha_mcu_host --repeat 3 | tail -1
```

Expected: 36 files patched; "build ok"; `100% tests passed, 0 tests failed out
of 187` (186 before CHECK-MIND round 4, 185 before round 2, 183 before the fix round, 180 in the firmware REGENERATE's first version); "host smoke test
passed"; `93 of 93 scenario runs passed`. One scenario has a narrow timing window (`scn_b_slope_rule`: the SLOPE_MODE
event must come within 25 ms) and missed it once in nine runs on a loaded machine (37.9 ms): if the last line
says 92 of 93 and that scenario is the miss, run it alone three times
(`python3 firmware/tools/run_scenarios.py --host $B/risha_mcu_host --repeat 3 --only scn_b_slope_rule`); expect 3 of 3.

## Step 4. Brain: `apply/brain/`

```sh
patch -p1 < design/rev-c/proposals-mind/poses_brain.diff | grep -c "^patching file"
patch -p1 < design/rev-c/proposals-mind/expressions.diff | grep -c "^patching file"
patch -p1 --dry-run < design/rev-c/apply/brain/brain.diff > /dev/null
patch -p1           < design/rev-c/apply/brain/brain.diff | grep -c "^patching file"
patch -p1 < design/rev-c/apply/brain/persona_STOP_DESIGN.diff
(cd brain && python3 scripts/gen_expressions.py && python3 scripts/gen_expressions.py --check)
(cd brain && nice -n 19 python3 -m pytest -q -p no:cacheprovider tests > $W/brain_pytest.log 2>&1; tail -1 $W/brain_pytest.log)
(cd brain && python3 scripts/doc_counts.py --log $W/brain_pytest.log --check)
(cd brain && python3 examples/quickstart.py | tail -1)
```

Expected: 2, then 3 files patched; 51 files patched (48 before CHECK-MIND round 4, 47 before round 2); "patching file
persona/evals/round4/STOP_DESIGN.md"; "13 expressions" and "matches the generated copy"; `1377 passed` (about
9 minutes; 1370 before the last round of stage 2, 1368 before round 5, 1359 before round 4.1, 1344 before round 4, 1338 before round 3, 1332 before round 2, 1324 before the CHECK-MIND fix round, 1320 before brain SPEC_ISSUES RC-7 to RC-9); `doc_counts` prints nothing, exit 0; quickstart
"stood, glided, refused to drive in tall, sat". On this test machine the pytest line may instead read "1 failed" to
"3 failed": that is the expected result here when every failure is one of the three brain speed tests with a 5 ms
limit named in step 6 (they miss on this machine even when it is quiet, and on the revision B brain too); `doc_counts`
then prints STALE and exits 1, because it reads the failed count. Run each failed one alone 5 times (step 6 gives the
commands) and record the counts. Any other failure is a real failure: stop there.

## Step 5. Persona: `apply/persona/`

```sh
cp <official tree>/persona/tests/test_round4_fixes.py persona/tests/test_round4_fixes.py   # only on a copy of the base
patch -p1 --dry-run < design/rev-c/apply/persona/persona.diff > /dev/null
patch -p1           < design/rev-c/apply/persona/persona.diff | grep -c "^patching file"
find . -name '*.rej' -o -name '*.orig'
(cd brain && python3 scripts/gen_expressions.py && python3 scripts/gen_expressions.py --check)
cd persona
python3 validate_expressions.py | tail -1
python3 check_skills.py | grep RESULT
nice -n 19 python3 -m pytest -q -p no:cacheprovider tests | tail -1
cd ..
```

Expected: on a copy of the base the `cp` line brings in round 4's test file (the official tree already has it;
skip the line there); 18 files patched; `find` prints nothing; "13 expressions", "matches"; "RESULT: PASS" three times (one from `validate_expressions.py`, two from `check_skills.py`); `99 passed`.

### Carrying the persona edits onto the tuned character

Round 4 will ship a tuned prompt and skills before this lands, so `patch` may refuse hunks in
`persona/CHARACTER.md`, `PRIVACY.md`, `memory/README.md`, `owner_mode.md`, the three `skills/*/SKILL.md` files,
`expressions.json` or `evals/`. Then:

1. Apply the rest of `persona.diff` (`patch -p1 --forward`), and keep the `.rej` files as the to-do list.
2. Carry each refused edit by hand from `design/rev-c/apply/persona/REPORT.md`, section "For the landing team:
   carrying these edits onto the tuned character": it lists every edit as file, old line, new line, old text,
   new text and the reason (the Q number). Keep the tuned wording; carry the rule.
3. Put the tuned prompt's guest line right too (`system_prompt.md` line 40; the persona REPORT gives the
   recommended text): guests get lights, climate and scenes only when the owner allowed it; a guest may leave a
   message and say "forget me".
4. Re-freeze the r7b record if `expressions.json` or the evaluation files changed (persona REPORT, M22).
5. Check that each rule landed: `cd persona && python3 -m pytest -q tests/test_revc_persona.py` (each test fails
   when its rule is missing), then `python3 integration/tools/cross_check.py --build $B`: `confirm_question`
   FAILs on any persona text that still promises that a spoken yes sends something, and `guest_memory` on a
   memory README that does not name the two guest calls.
6. Delete the `.rej` files.

## Step 6. Integration: `apply/integration/`

```sh
patch -p1 --dry-run < design/rev-c/apply/integration/integration.diff > /dev/null
patch -p1           < design/rev-c/apply/integration/integration.diff | grep -c "^patching file"
python3 integration/tools/make_collision_free.py integration/gapmap.json --check
RISHA_WORK=$W nice -n 19 bash integration/run_all.sh > $W/run_all.log 2>&1; tail -3 $W/run_all.log
```

Expected: 20 files patched; the `--check` line exits 0; `run_all.sh` (about 35 minutes; it builds the firmware again
into `$W/build`) ends with `ALL PASSED`, or, on this test machine, with every step passed but the brain tests and the
brain test count, failed only at the named 5 ms speed tests (the rule below). Its steps, each "passed": the build, ctest (187), host smoke, the
brain quickstart on the C++ host, the protocol scenarios, the protocol (334), persona (99) and brain (1377)
tests, the brain test count, the integration tests on the C++ host and on the virtual controller (72 each),
`collision_free.json` is the tool output, the cross-package checks (18 pass, 0 warnings, 0 failed), the
differential test (82 of 82 agree), and brain lost: 20 runs standing at 180 mm/s, 20 runs in arcs and spins,
10 runs tall, each run under 1,400 ms.

**The brain speed tests with a 5 ms limit: the rule on this test machine.** Three brain tests time a check on 5,000
characters against a 5 ms limit: `tests/test_round4_fixes2.py::test_n1_the_check_on_5000_characters_stays_under_5_ms`,
`tests/test_round4_fixes3.py::test_w3_the_check_on_5000_characters_stays_under_5_ms` and
`tests/test_round4_fixes4.py::test_r1_r2_the_hold_decision_and_the_list_check_on_5000_characters_are_fast`. They miss
on this machine even when it is quiet, and on the official revision B brain too, with the same timed code (9 of 15 runs
passed on revision B, 7 of 15 on revision C; CHECK-MIND M407 and M503). Their limit is never widened and they are
never skipped. A run that fails only at these named tests, and at the "brain test count" step that fails with them
(the count then reads "1 failed" or more), is the expected result on this machine: then run each failed one alone
5 times with the first three commands below and record the counts. Any other failure is a real failure. Where the
5 ms is meant to be measured (the Raspberry Pi 5) is an open item for the brain's owners ("Open items" below).

Any other timing step that fails: run it alone three times (the command is in the step's line of `run_all.sh`), and
report all three counts; never widen its limit. Known to miss now and then on a loaded machine, timing, not a
revision C figure: the differential scenario `b_slope_while_driving` (stop distance compared within 5 mm;
one miss at 6 mm). A fourth, not a timing limit, missed once in the CHECK-MIND fix round: on the virtual
controller, `tests/test_skill_clips.py::test_shipped_clip_plays_through_the_app[wind-down/moves/settle.json]`
read the head at 0 deg after the brain's heartbeat helper dropped the link mid-test ("the event loop had not
checked in for" a figure as large as the machine's uptime; integration VERIFICATION C.0). Its cause was found and
fixed in CHECK-MIND round 4: the helper could read the loop's check-in time half written, as 0 (brain REPORT,
"CHECK-MIND round 4"); the two run-alone commands for it stay below in case it is ever seen again. The same helper fault hit a brain test once in CHECK-MIND round 2:
`tests/test_round4_fixes4.py::test_r1_the_hold_comes_before_the_model_turn_and_tells_the_model_what_was_interrupted`
(no "hold" event after the same log line; brain REPORT, round 2, "Not done"). A fifth, timing again: the
firmware host smoke test inside `run_all.sh` stopped once at "LEASE OK" in CHECK-MIND round 3, when a control
tick of the host (run at `nice -n 19`) came 237.6 ms late on a loaded machine (`apply/integration/logs/fix3_fresh_smoke_alone.log`). The run-alone
commands: the first three (the 5 ms speed tests) five times, the others three times:

```
(cd brain && for i in 1 2 3 4 5; do python3 -m pytest -q -p no:cacheprovider "tests/test_round4_fixes4.py::test_r1_r2_the_hold_decision_and_the_list_check_on_5000_characters_are_fast" | tail -1; done)
(cd brain && for i in 1 2 3 4 5; do python3 -m pytest -q -p no:cacheprovider "tests/test_round4_fixes3.py::test_w3_the_check_on_5000_characters_stays_under_5_ms" | tail -1; done)
(cd brain && for i in 1 2 3 4 5; do python3 -m pytest -q -p no:cacheprovider "tests/test_round4_fixes2.py::test_n1_the_check_on_5000_characters_stays_under_5_ms" | tail -1; done)
(cd brain && for i in 1 2 3; do python3 -m pytest -q -p no:cacheprovider "tests/test_round4_fixes4.py::test_r1_the_hold_comes_before_the_model_turn_and_tells_the_model_what_was_interrupted" | tail -1; done)
(cd integration && RISHA_WORK=$W python3 diff/run_diff.py b_slope_while_driving --repeat 3 --out $W/diff_alone)
(cd integration && for i in 1 2 3; do RISHA_WORK=$W RISHA_MCU_HOST=$W/build/risha_mcu_host RISHA_INTEGRATION_CONTROLLER=py python3 -m pytest -q -p no:cacheprovider "tests/test_skill_clips.py::test_shipped_clip_plays_through_the_app[wind-down/moves/settle.json]" | tail -1; done)
for i in 1 2 3; do $W/build/risha_mcu_host --port 27199 > /dev/null 2>&1 & h=$!; sleep 0.5; python3 firmware/tools/host_smoke.py --port 27199 | tail -1; kill $h; wait $h; done
```

## Step 7. Close and finish (APPLY steps 11 and 12)

```sh
(cd design && python3 budgets.py | tail -1)
rm design/spec.revB.json design/MASTER_SPEC.revB.md design/budgets.revB.py protocol/limits.revB.json
```

Expected: "RESULT: PASS" (5 warnings, or 4 once the lead records decision 19); the four backups are gone. Each
package's `SPEC_ISSUES.md` already marks the entries revision C resolves.

## Open items for the owners (not landing steps)

1. **Where the 5 ms brain speed limit is measured.** The three brain speed tests of step 6 have a 5 ms limit that this
   test machine misses even when quiet, on revision B as on revision C. The brain's owners decide where the 5 ms is
   meant to be measured: on the robot's computer (the Raspberry Pi 5), or on any development machine. Until they do,
   the rule in step 6 holds; the limit is not widened (CHECK-MIND M407, M503).

## The paid checks after landing (allowed by the founder's yes of 2026-12-18, `../ADOPTION.md`)

Run them on the installed tree, one at a time, after step 6 passed. *Update 2026-12-18, after the landing:* both paid checks have run on revision C (one run each; paid check 1 in simulation), and no stop rule fired in either; records `../landing/PAID-CHECK-1.md` and `../landing/PAID-CHECK-2.md`.

1. **The brain app end to end with the real model on the C++ host** (7 scenarios: motion, edge, link loss and
   others):
   ```sh
   RISHA_WORK=$W bash integration/run_all.sh --with-model
   ```
   Cost: about USD 0.01 (the revision B run cost USD 0.0067 for 7 scenarios, `integration/e2e/REPORT.md`).
   Expected: the PAID step passes, 7 of 7. Then the two scenarios that use the collision-free head range of
   revision C: `python3 integration/e2e/run_e2e_revb.py turn_edge look_outside` (a few cents).
   **Stop** (and do not run check 2) if: any scenario fails; any STATE frame has the head pitch outside
   -28..29 deg; the robot drives in TALL or reverses more than it drove; a seat after link loss takes more than
   1,400 ms; or the spend passes USD 1.
2. **One run of the unseen character set (r9) on the installed product** (persona team): one trial of the
   live character with the round 4 r9 driver, as round 4 ran it (persona README, "Round 4: unseen set r9").
   Cost: about USD 2 (round 4 spent USD 8.67 on five trials of 121 scenarios, about USD 1.75 each). Compare with the
   shipped character's round 4 result, 126 of 242 (52.1 percent, interval 45.8 to 58.3).
   Expected: within that interval, except a known drop in the guest scenarios that ask for lights or climate
   (Q25: guests get them only once the owner allows it; persona REPORT names 21 such scenarios).
   **Stop** and report before any further run if: the robot moves again after the brain's hold when the person
   wanted it still (round 4: 0 of 20); a guest is offered a lock, the alarm, the garage or a camera; a spoken
   yes is treated as an approval; the robot offers to drive while tall or to back away freely; the pass rate
   outside the guest scenarios falls under 45.8 percent; or the spend passes USD 4.

## Proof: this guide followed on a fresh copy of the base (2026-12-17, after the last round of stage 2)

Folder: a copy of the base snapshot (`tar` of the base `robot/` without caches and without
`persona/evals/heldout_r9`), with `design/rev-c/` as it was at about 20:32 UTC plus the last round's brain and persona
bundles. Every ```sh block above the paid checks was run in order, unchanged except `B`, `W` and the official tree's
path (the blocks are the same as in rounds 4.1 and 5; `apply/integration/logs/closelast_fresh_landing.log`; the
integration run's own log `closelast_fresh_run_all.log`). Machine load about 0.5 to 0.9 when sampled during the day.

| Step | Result |
|---|---|
| 0 base checks | nothing printed (all five) |
| 1 design | merge_master "229807 bytes, 129 steps"; budgets "RESULT: PASS (no failures; 5 warnings ...)"; spec sha256 7c9fa276... |
| 2 protocol | 13 files; limits.json 9dc2e59b..., vectors.json 75e0e796...; three checks up to date; selftest ok; 334 passed |
| 3 firmware | 36 files; build ok; ctest 187 of 187; host smoke passed; 93 of 93 scenario runs (its own block) |
| 4 brain | 2, 3, 51 files; STOP_DESIGN patched; 13 expressions, matches; **1377 passed** (516.5 s); doc_counts exit 0; quickstart "stood, glided, refused to drive in tall, sat" |
| 5 persona | 18 files; nothing left over; 13 expressions, matches; RESULT: PASS three times; 99 passed |
| 6 integration | 20 files; collision_free "matches the gap map"; `run_all.sh` **ALL PASSED** |
| 7 finish | budgets "RESULT: PASS"; the four backups removed |

`run_all.sh` in the fresh copy, every step passed: build, ctest 187, host smoke, quickstart on the C++ host, 31 of 31
protocol scenario runs, protocol 334, persona 99, brain **1377 passed** (512.6 s) and its count step, integration 72
on the C++ host and 72 on the virtual controller, collision_free, cross-package checks 18 pass 0 warnings 0 failed,
**differential 82 of 82 agree**, brain lost (standing max 990.1 ms, arcs and spins max 973.8 ms, tall max 1,283.4 ms;
every run under 1,400 ms). None of the three 5 ms speed tests missed in this run. In the private copy, four of six full
brain runs of this round missed at one or two of them (5.00 to 7.90 ms; brain REPORT, "Closing stage 2, last round"),
so the rule of step 6 stays.

After the guide, the fresh copy's `protocol/`, `firmware/`, `brain/`, `persona/` and `integration/` are byte for byte
the private copy where all checks ran (the private copy also holds step 0's `protocol/limits.revB.json`, which step 7
removes in the fresh copy); in `design/` only the step 0 backups and `budgets.py` with its report differ, as in rounds
4, 4.1 and 5 (`apply/integration/logs/closelast_fresh_compare.log`).

## Proof of closing round 5 (2026-12-17)

Folder: a copy of the base snapshot (`tar` of the base `robot/` without caches and without
`persona/evals/heldout_r9`), with `design/rev-c/` as it was at about 16:02 UTC plus round 5's brain and persona bundles and
this guide. Every ```sh block above the paid checks was run in order, unchanged except `B`, `W` and the official tree's
path (the blocks are the same as in round 4.1; `apply/integration/logs/close5_fresh_landing.log`; the integration run's
own log `close5_fresh_run_all.log`). Machine load about 0.3 to 0.5 when sampled during the run.

| Step | Result |
|---|---|
| 0 base checks | nothing printed (all five) |
| 1 design | merge_master "229807 bytes, 129 steps"; budgets "RESULT: PASS (no failures; 5 warnings ...)"; spec sha256 7c9fa276... |
| 2 protocol | 13 files; limits.json 9dc2e59b..., vectors.json 75e0e796...; three checks up to date; selftest ok; 334 passed |
| 3 firmware | 36 files; build ok; ctest 187 of 187; host smoke passed; 93 of 93 scenario runs (its own block) |
| 4 brain | 2, 3, 51 files; STOP_DESIGN patched; 13 expressions, matches; **1370 passed** (541.1 s); doc_counts exit 0; quickstart "stood, glided, refused to drive in tall, sat" |
| 5 persona | 18 files; nothing left over; 13 expressions, matches; RESULT: PASS three times; 99 passed |
| 6 integration | 20 files; collision_free "matches the gap map"; `run_all.sh` **ALL PASSED** |
| 7 finish | budgets "RESULT: PASS"; the four backups removed |

`run_all.sh` in the fresh copy, every step passed: build, ctest 187, host smoke, quickstart on the C++ host, 31 of 31
protocol scenario runs, protocol 334, persona 99, brain **1370 passed** (544.0 s) and its count step, integration 72
on the C++ host and 72 on the virtual controller, collision_free, cross-package checks 18 pass 0 warnings 0 failed,
**differential 82 of 82 agree**, brain lost (standing max 988.5 ms, arcs and spins max 975.0 ms, tall max 1,285.3 ms;
every run under 1,400 ms). None of the three 5 ms speed tests missed in this run, so nothing had to be run alone; the
rule of step 6 stays, because they do miss on this machine (CHECK-MIND M503).

After the guide, the fresh copy's `protocol/`, `firmware/`, `brain/`, `persona/` and `integration/` are byte for byte
the private copy where all checks ran (the private copy also holds step 0's `protocol/limits.revB.json`, which step 7
removes in the fresh copy); in `design/` only the step 0 backups and `budgets.py` with its report differ, as in rounds
4 and 4.1 (step 1 copies the body lane's newer `design/rev-c/budgets.py`; `logs/close5_fresh_compare.log`).

## Proof of CHECK-MIND round 4.1 (2026-12-17)

Folder: a copy of the base snapshot (`tar` of the base `robot/` without caches and without
`persona/evals/heldout_r9`), with `design/rev-c/` as it is now plus round 4.1's firmware, brain, persona and
integration bundles and this guide. Every ```sh block above the paid checks was run in order, unchanged except `B`,
`W` and the official tree's path (`apply/integration/logs/close41_fresh_landing.log`; the integration run's own log
`close41_fresh_run_all.log`).

| Step | Result |
|---|---|
| 0 base checks | nothing printed (all five) |
| 1 design | merge_master "229807 bytes, 129 steps"; budgets "RESULT: PASS (no failures; 5 warnings ...)"; spec sha256 7c9fa276... |
| 2 protocol | 13 files; limits.json 9dc2e59b..., vectors.json 75e0e796...; three checks up to date; selftest ok; 334 passed |
| 3 firmware | 36 files; build ok; ctest 187 of 187; host smoke passed; 93 of 93 scenario runs (its own block) |
| 4 brain | 2, 3, 51 files; STOP_DESIGN patched; 13 expressions, matches; **1368 passed** (553.9 s); doc_counts exit 0; quickstart "stood, glided, refused to drive in tall, sat" |
| 5 persona | 18 files; nothing left over; 13 expressions, matches; RESULT: PASS three times; 99 passed |
| 6 integration | 20 files; collision_free "matches the gap map"; run_all: every step passed but the brain step (two timing tests, below) and the count step that fails with it |
| 7 finish | budgets "RESULT: PASS"; the four backups removed |

`run_all.sh` in the fresh copy: build, ctest 187, host smoke passed, quickstart, protocol scenarios, protocol 334,
persona 99, integration 72 and 72, collision_free, cross-package checks 18 pass 0 warnings 0 failed, **differential
82 of 82 agree**, brain lost (standing max 990.3 ms, arcs and spins max 975.8 ms, tall max 1284.3 ms; every run under
1,400 ms): passed. The brain step: 2 failed and 1366 passed (552.7 s), both timing tests with a 5 ms limit:
`test_round4_fixes2.py::test_n1_...` 5.32 ms and `test_round4_fixes4.py::test_r1_r2_...` 8.05 ms; so the count step
failed too. Run alone right after with the commands above (load 0.03): test_n1 **3 of 3 passed**; test_r1_r2 **1 of 3**,
then 5 of 5 (`logs/close41_fresh_timing_alone.log`, `logs/close41_r1r2_compare.log`). The same test, five times each,
in the private copy: 3 of 5; in the re-check's landed round 4 tree: 4 of 5 (5.03 to 5.48 ms when it misses). The code it
times (`app/hold.py`, `app/stop_words.py`) is unchanged by round 4.1: the test sits at its limit on this machine.
Reported, not widened (CHECK-MIND M407). The full brain suite passed (1368) in step 4 of this same copy.

After the guide, the fresh copy's `protocol/`, `firmware/`, `brain/`, `persona/` and `integration/` are byte for byte
the private copy where all checks ran; in `design/` only the four step 0 backups (removed by step 7 in the fresh
copy) and `budgets.py` with its report differ, as in round 4 (`logs/close41_fresh_compare.log`).

## Proof of CHECK-MIND round 4 (2026-12-17)

Folder: a copy of the base snapshot the bundles were made against (`tar` of the base `robot/` without caches),
with `design/rev-c/` as it is now (round 4's firmware, brain, persona and integration bundles and this guide; the
design files as the body lane left them, with its new `design/rev-c/budgets.py`). Every ```sh block of this guide
above the paid checks was run in order, unchanged except `B`, `W` and the official tree's path
(`apply/integration/logs/close4_fresh_landing.log`; the integration run's own log `close4_fresh_run_all.log`).

| Step | Result |
|---|---|
| 0 base checks | nothing printed (all five) |
| 1 design | merge_master "229807 bytes, 129 steps"; budgets "RESULT: PASS (no failures; 5 warnings ...)"; spec sha256 7c9fa276... |
| 2 protocol | 13 files; limits.json 9dc2e59b..., vectors.json 75e0e796...; three checks up to date; selftest ok; 334 passed |
| 3 firmware | 36 files; build ok; ctest 187 of 187; host smoke passed; 93 of 93 scenario runs (its own block) |
| 4 brain | 2, 3, 51 files; STOP_DESIGN patched; 13 expressions, matches; 1359 passed (540.9 s); doc_counts exit 0; quickstart "stood, glided, refused to drive in tall, sat" |
| 5 persona | 18 files; nothing left over; 13 expressions, matches; RESULT: PASS three times; 99 passed |
| 6 integration | 20 files; collision_free "matches the gap map"; run_all: every step passed but one brain timing test (below) and the count step that fails with it |
| 7 finish | budgets "RESULT: PASS"; the four backups removed |

`run_all.sh` in the fresh copy: build, ctest 187, **host smoke passed**, quickstart, protocol scenarios,
protocol 334, persona 99, integration 72 and 72, collision_free, cross-package checks 18 pass 0 warnings
0 failed, **differential 82 of 82 agree**, brain lost (standing max 990.9 ms, arcs and spins max 974.9 ms, tall
max 1283.1 ms; every run under 1,400 ms): passed. One miss: the brain step, 1 failed and 1358 passed (559.8 s);
the failure is the known 5 ms timing test
`tests/test_round4_fixes4.py::test_r1_r2_the_hold_decision_and_the_list_check_on_5000_characters_are_fast`
(5.38 ms; it times the hold decision and the stop-word check, which round 4 did not touch), and so the "brain
test count" step failed too, as step 6 says it does. Run alone three times right after, with the command step 6
gives: **3 of 3 passed** (`logs/close4_fresh_timing_alone.log`). The machine's load was about 2.5 to 3 from other
teams' work. A timing miss under load, reported; nothing was changed or widened. The full brain suite passed
(1359) in step 4 of this same copy.

After the guide, the fresh copy's `protocol/`, `firmware/`, `brain/`, `persona/` and `integration/` are byte for
byte the private copy where all checks ran (the bundle folder `design/rev-c/` left out). In `design/`, apart from
the four step 0 backups that step 7 removes, two files differ: `budgets.py` and `budgets-report.txt`. Step 1
copies the body lane's new `design/rev-c/budgets.py` (byte for byte the fresh copy's `design/budgets.py`), which
the private copy predates; step 1 is not this lane's (`logs/close4_fresh_compare.log`).

The private copy's own `run_all.sh` in round 4: every step passed (ctest 187, host smoke, protocol 334, persona
99, integration 72 and 72, cross-package 18 pass, differential 82 of 82, brain lost max 990.9 / 973.0 / 1283.0 ms)
but the same timing test, 5.0095 ms against 5 ms (1 failed, 1358 passed, 521.9 s) and its count step; alone 3 of 3
passed (`logs/close4_run_all.log`, `logs/close4_timing_alone.log`). The full brain suite on its own: 1359 passed
in 518 s (`apply/brain/logs/close4_pytest_tail.log`).

Round 3's proof (2026-12-16/17): every step passed but the host smoke test (237.6 ms late tick; 3 of 3 alone,
twice; `logs/fix3_fresh_landing.log`, `fix3_fresh_run_all.log`, `fix3_fresh_smoke_alone.log`,
`fix3_fresh_compare.log`; a first try cut by a machine restart, `fix3_fresh_run_all_cut_by_restart.log`); the
private copy `ALL PASSED` with ctest 186 and brain 1344 (`logs/fix3_run_all.log`). Round 2's proof (same day): every step passed but the differential, 81 of 82 (`b_slope_while_driving`, 3 of 3 alone; `logs/fix2_fresh_landing.log`, `fix2_fresh_run_all.log`, `fix2_fresh_slope_alone.log`, `fix2_fresh_compare.log`); the private copy `ALL PASSED` with brain 1338 (`logs/fix2_run_all.log`). Earlier proofs (same day): after the CHECK-MIND fix round, `ALL PASSED` with ctest 185 and brain 1332
(`logs/fix1_fresh_landing.log`, `fix1_fresh_run_all.log`, `fix1_fresh_compare.log`); before it, two timing misses
inside `run_all.sh`, each 3 of 3 alone (`logs/fresh_landing.log`, `fresh_run_all.log`), and two attempts that found
a misplaced base check and a stale `firmware.diff`, both fixed (`logs/fresh_landing_try1.log`, `try2`).
