# Round 6: independent check of every text of round 6, and of the whole tree as it stands

Written 2026-12-19, 10:24 to 11:30 UTC (times from the date command), by an engineer who took no part in round 6.
Checked: commit `4267875` plus the records step that was not yet committed when this check ran (new
`design/rev-c/ROUND-6.md`; changed `design/rev-c/AFTER-LANDING.md`, `design/rev-c/apply/OPEN-ITEMS.md`,
`docs/README.md`, `docs/STATUS.md`, `docs/VERIFICATION.md`, `docs/test_check_docs.py`), against commit
`2d26c802164d9dcff24b48254513b7de05658cd0` (the tree before round 6). Every check that writes files ran in a private
copy of the working tree made with `tar` without `heldout_r9`, `heldout_r10`, `results/r9`, `results/r10` and the
caches (150 MB); the copy and its build folders are deleted. No paid model call (USD 0). No git command that changes
the repository. The unseen sets and their result folders were not opened, listed or read. This page is the only file
this check wrote in the repository. Scripts and logs: the round 6 scratch folder `vtext/` (`checks.sh`, `checks.log`,
`cad.sh`, `extra.sh`, `cad_extra.log`, `work/`).

## Verdict: ready after fixes

The tree is sound: every package's own check gives the count the status page gives for it, nothing that must not
change has changed, no test was deleted or skipped, and no added line carries a model identifier, a person's name, an
address, a key or a home or session path. Almost every changed sentence is true against its record. What must be
fixed is text only, in `design/rev-c/ROUND-6.md` and `docs/STATUS.md` (and one line each in two package records):

1. **W01.** The eighth review has now ended (its section is the last of `round6/CHECK-MIND-6.md`, line 1797, written
   up to 11:14 UTC): **"ready after fixes"**, no major finding, six minor points and nits S01 to S06. The founder page
   and the status page still say it was running. They must say its verdict, so the mind side is **not** reviewed ready.
2. **W02 (major, a wording fix).** The founder page says no lock, alarm, garage, door or camera reaches a guest "by
   any route". Seven reviews in a row each found a rarer house command that got past the rule, and the eighth found one
   more that a guest can send (S01). The page must not state it as a proven fact.
3. **W03 to W09.** A wrong crown-hold time (1.2 s; the spec says at least 1.0 s), a stale "no chip image yet" on the
   status page, missing rows in the "What stays open" table, the longest question left out, paid figures without
   their range or "two trials", the last fix round's knowledge of one r10 scenario not said, and a few stale
   present-state lines.

None of the fixes changes a figure, a test, a limit or the robot.

## For the founder, in short

- Every free check of the whole robot was run again here, on a copy of the tree as it stands: all pass, with the
  same counts the status page gives (design 583, protocol 334, firmware 187 of 187 and 93 of 93, brain 2,229,
  character 120, drawings 156, 3D model 32 pass, simulation 52 plus 2 expected failures, documents 1,029 figures,
  0 mismatches). In the whole-robot run one of the three known 5 ms speed tests missed once (5.26 ms) and then passed
  5 of 5 alone, as the rule for this machine expects. Losing the brain sat the robot within 1,283.7 ms at most
  (limit 1,400 ms). All of this is simulation and tests on a computer; nothing ran on hardware.
- The spec, the limits file, the frozen test sets and the safety controller's code are unchanged since before round 6.
- The founder page's figures (the question's 24 and 21 words, 159 against 143 of 242, +6.6 points with its range
  +0.4 to +12.8, r9 128 of 242, USD 13.08 in all) are all true against their records.
- Fix before it is final: say that the eighth review ended "ready after fixes"; do not say a guest can never reach a
  lock or camera "by any route" (seven reviews each found a new way, the last one in the review that just ended); the
  crown hold is at least 1.0 s, not 1.2 s; the status page should no longer say the chip image was never built; and
  add the missing open items to the table.
- Cost of this check: USD 0, about an hour of computer time.

## A. The changed sentences

Sources read: `round6/PAID-R10.md`, `round6/PAID-R9.md`, `round6/ROUND-6-MIND.md`, `round6/ROUND-6-OPEN.md`,
`round6/PLAN-OPEN.md`, `round6/CHECK-MIND-6.md`, `round6/CHECK-OPEN-6.md`, `round6/CHECK-PLAN.md`,
`round6/SECOND-READ.md`, the package records named below, `design/spec.json` and the brain's code where a sentence
speaks of it. Line numbers are of the files as they stand.

### A.1 `design/rev-c/ROUND-6.md`, sentence by sentence

True against the record (record and line):

| Lines | Claim | Record |
|---|---|---|
| 4-5, 16-19 | short question, in the person's language; owner's comfort devices with no question; guests only when allowed | `ROUND-6-MIND.md` G1 to G3 (lines 14-61) |
| 22-24 | the English example, 24 words; the Arabic, 21 words | rebuilt here from `brain/tests/test_round6_question.py` row 1 and counted with that file's `words()`: 24 and 21; the texts equal the page's |
| 25-26 | before 37 to 41 words, English only; 13 to 29 words over 46 requests at the first review | `AFTER-LANDING.md` line 113; `CHECK-MIND-6.md` line 35 |
| 27 | a spoken yes approves only a forget; unlocking or disarming needs the phone (M03) | `ROUND-6-MIND.md` line 30 (`SPOKEN_YES_ANSWERS`); `CHECK-MIND-6.md` line 345 |
| 31-32 | rules H1 to H10; a TV input or app off the short list needs the phone | `ROUND-6-MIND.md` fix round 7, H10, and "Still open" (line 1356) |
| 36-38 | "sorry" ends where it started; 20 plays pushed the neck 35 degrees back | `CHECK-MIND-6.md` lines 39-40; `ROUND-6-MIND.md` G4 |
| 39-40 | A01, N05, M601, stale lines | `ROUND-6-MIND.md` G5 (a) to (d) |
| 41-42 | brain 1,377 to 2,229; character 108 to 120; integration 72 to 73 | `ROUND-6-MIND.md` lines 101-102, 246, 256, 1324 |
| 48-55 | plan check "ready after fixes", P01 to P26; 36 of 36 planted; first review 12 findings, 18 planted, 12 caught; reviews 2 to 7 each "not ready" with the finding ranges named; reviews 3 to 7 planted 15 to 20 and caught 13 to 18; fix round 7 266 tests, 13 planted, 12 caught; r10 frozen 10:58:48 UTC; self-test 121 of 121 | `CHECK-PLAN.md` line 11; `ROUND-6-MIND.md` lines 112, 168, 1309, 1318; `CHECK-MIND-6.md` lines 13, 284, 379, 534, 762, 1017, 1297, 1557, 704, 957, 1238, 1499, 1750; `PAID-R10.md` lines 62, 69-70 |
| 59-62 | end to end: 18 steps, brain 2,229, no timing miss, 7 of 7 and 2 of 2, head pitch 0 to 28.00, 0 mm tall, a 12 mm back-off, 1,282.4 ms, USD 0.0069 | `PAID-R10.md` lines 198-218 |
| 63-73 | the r10 table, its ranges, 26 against 14, p = 0.081, the four groups, 15 of 16 | `PAID-R10.md` lines 87-107, 170 |
| 74-78 | r9 128 of 242, 46.6 to 59.1; round 4 126 of 242; the earlier run 58 of 121; +0.8 (-8.0 to +9.6) and +5.0 (-5.9 to +15.6); house call out in 5 of 7 each trial; a check, not a clean measure | `PAID-R9.md` lines 9-32, 73-81 |
| 79-82 | no stop rule fired | `PAID-R10.md` section 5; `PAID-R9.md` section 5 |
| 86-90 | lg10-crown-day (`PAID-R10.md` line 155), the refusal line (line 149, M11), the wrong hint (`PAID-R9.md` line 134) | the lines named are right |
| 94-106 | the open lane's closed rows; chip image 113,548 bytes, rebuilt to the same bytes; the 5 ms decision, option B | `ROUND-6-OPEN.md` rows 5, 8 to 22, 29, 30, 42 to 48, "Leftovers"; `CHECK-OPEN-6.md` lines 15, 37, 57 |
| 110-121 | the spend table and its total USD 13.0771 | `ROUND-6-MIND.md` section 4 line 4 (0.4343); `PAID-R10.md` lines 93-94, 259-265; `PAID-R9.md` line 151. The sum was recomputed here: 13.0771 |
| 150-151 | the leftovers report's 1,963 superseded by 2,229 | `ROUND-6-MIND.md` line 1324 |

Not true, or not supported as written: W01 (lines 12-14, 53, 148), W02 (lines 34-35), W03 (line 27), W06 (lines 6-7,
83), W07 (line 6, "nobody had seen"), W10 (line 12), W11 (line 8), W12 (line 11 with line 21), W13 (line 138).
Incomplete: W04 and W05 (lines 22-26 and the table, lines 123-148).

### A.2 `design/rev-c/AFTER-LANDING.md` (update line 1, and the committed Q01 corrections at lines 40 and 128-130)

- Line 1: each row it calls closed is closed in `ROUND-6-OPEN.md` or `ROUND-6-MIND.md` (rows 5, 6, 8 to 13, 15 to 18,
  22, 23, 25 to 30, 31, 33 to 35, 37, 38, 40 to 42 of `PLAN-OPEN.md`); each it calls open is open (B5, T02b, the chip
  image on a chip, the pairing program, the film clip, the pairing guide, the native review). True. It ends "The rest
  stays open as ROUND-6.md lists it", but ROUND-6.md does not list T02b, which this line itself names as open (W04).
- Lines 40 and 128-130 (Q01): true against `landing/paid1/run_all.log` lines 104 and 173 (`tall_then_tuck`,
  `c_wheels_refused_in_tall`, both "agree") and `SECOND-READ.md`'s frame count (TALL 0 of 9,706).

### A.3 `design/rev-c/apply/OPEN-ITEMS.md` (the new section "Update after round 6", and the committed dated notes)

- Every row number it gives matches `PLAN-OPEN.md` section 2 (rows 5, 8 to 11, 17 to 23, 25 to 30, 44, 48) and its
  state matches `ROUND-6-OPEN.md`. K21 to K24 "found true": `SECOND-READ.md` lines 10-13. True.
- The committed notes: chip image (pico-sdk 2.1.1, gcc 13.2.1, pico2, 113,548 bytes, `8f9707a0...`, never run on a
  chip): `ROUND-6-OPEN.md` row 17 and `CHECK-OPEN-6.md` line 57; drawings PNG and PDF (only the PDF's dates differ):
  row 48; the 60-package install: row 22; 1,872 tests inside the envelope, all free: row 18. True.
- The line-number note says the new section moves "a line number ... from line 29 on" 25 lines down. The 25 lines go
  in after old line 29, which is blank; the shift starts at old line 30 (W14, nit).

### A.4 The other committed changes in `design/`

- `APPLY.md` lines 94, 326, 351: 583 PASS (run here, below); "120 privacy and security parts": `PRIVACY_PARTS` in
  `design/budgets.py` holds 120 entries (Python's parser, run here). True.
- `apply/LANDING.md` line 113 (203 = 172 + 27 + 4): `CHECK-OPEN-6.md` line 54. True.
- `apply/cad/REGENERATE.md` line 95 (`tar -xmf`), `apply/drawings/REGENERATE.md` line 22 (`# 9: "revision": "C"`,
  equal to what `grep -n` prints here), `apply/docs/REPORT.md` line 5 (`3cff3594`, 1,377 brain tests: the bundle table
  of `apply/LANDING.md` line 353). True.
- `apply/PREPARED-OUTPUTS.md` (the B203 note): `sim/SIM_REPORT.md` sha256 `ae4fdef70898ea8e...` and
  `sim/results/revc_claims.json` `db429b24e0bcfe22...`, both recomputed here. True.
- `landing/PAID-CHECK-1.md` row (c): as A.2. True.

### A.5 `docs/STATUS.md`, `docs/README.md`, `docs/VERIFICATION.md` (section C.3) and `docs/test_check_docs.py`

- STATUS line 4: the r10 figures, range and "two trials"; r9 128 of 242; about USD 13; no stop rule; true, except W01
  ("still running"), W06 (r9 without its range or "two trials") and W07 ("written blind to round 6").
- STATUS lines 23, 28, 29, 30 and 43: drawings 156, brain 2229, character 120, the r10 figures, the integration
  sentence on round 6's end-to-end run, 65.7 % on r10: true against `drawings/check-report.json`,
  `brain/VERIFICATION.md` lines 18 and 203, `persona/VERIFICATION.md` line 48, `PAID-R10.md` sections 4 and 9. The
  persona row gives the r10 figures without range or "two trials" (W06).
- README line 7: true.
- VERIFICATION C.3: "Before: `check_docs.py` RESULT: FAIL, only the two STATUS.md lines" was reproduced here with the
  committed `STATUS.md` and `test_check_docs.py` put back in the copy: RESULT: FAIL with exactly those two lines
  (drawings 155 against 156; brain 1377 against 2229). "After: PASS (1,029 / 232 / 74 / 38); 68 passed": reproduced
  (section B). "No rule of `check_docs.py` changed": `git diff 2d26c80` shows no change to it. True.
- `test_check_docs.py`: two needles follow the new text (C8: 155 to 156, planted 141; D7: 1377 to 2229, planted 1963).
  Each still plants a wrong figure that must be caught, and 68 of 68 pass. Equal strictness.

### A.6 Words like "tested", "proven", "safe", "works"

In the changed lines of `docs/` and `design/` and in ROUND-6.md, "tested" appears only as "not tested", "tested with an
empty package cache" (the tool install, which is a host-computer fact) and "Nothing has been tested on hardware";
"safe" only in "safe answer" and "the safe direction"; "works" only of a guide step. None claims hardware proof. The
one over-claim is of another kind: "by any route" (W02). The character is called better more firmly than the record
allows in one place (W06).

### A.7 Present-state pages that still describe the product before round 6

Searched `docs/`, ROUND-6.md, AFTER-LANDING.md and the package READMEs, VERIFICATIONs and REPORTs for the long
English-only question, the device list that needs a hold, 1377 brain tests and 108 character tests. Every hit is a
dated record of an earlier state (AFTER-LANDING's table under its update line, `brain/VERIFICATION.md` line 59,
`integration/REPORT.md` line 16 as the landing's figures), except the lines of W04 (STATUS firmware row) and W09.

## B. The whole tree as it stands: every package's own check

Run in the private copy, one heavy job at a time, at `nice -n 19`; machine load 0.1 to 1.9 on 4 shared cores.

| Package | Command (from `robot/`) | Result here | Status page (`docs/STATUS.md`) |
|---|---|---|---|
| design | `cd design && python3 budgets.py \| tail -3` | RESULT: PASS; 583 PASS, 5 WARN, 0 FAIL | 583 passed, 5 warnings, 0 failures |
| founder page | `cd design/rev-c && python3 tools/make_founder_page.py --check spec.json FOUNDER_DECISIONS.md` | exit 0; "0 figures not found in spec.json"; "page equals a rebuild from spec.json byte for byte" | (not quoted) |
| protocol | `gen_limits.py`, `gen_messages.py`, `gen_vectors.py --check`; `ref_codec.py --selftest`; `pytest tests` | all up to date; selftest ok (protocol 2.1, 32 messages); **334 passed** | 334 |
| firmware | `cmake` Release build (`RISHA_SANITIZE:BOOL=ON`), `ctest`, `host_smoke.py`, `run_scenarios.py --repeat 3` | build ok; **187 of 187** (40.2 s); host smoke passed; **93 of 93** scenario runs | 187 of 187; 93 of 93 |
| brain | `gen_expressions.py --check`; `pytest tests`; `doc_counts.py --check`; `examples/quickstart.py` | matches; **2229 passed** in 680.8 s, no timing miss; count check exit 0; "stood, glided, refused to drive in tall, sat" | 2229 |
| persona | `validate_expressions.py`, `check_skills.py`, `pytest tests` | PASS, PASS; **120 passed** in 151.2 s | 120 |
| cross-package | `integration/tools/cross_check.py --build <build>`; `make_collision_free.py --check` | **18 pass, 0 warnings, 0 failed**; collision_free matches the gap map | (18 in the run_all list) |
| integration | `RISHA_WORK=<scratch> nice -n 19 bash integration/run_all.sh` (free steps; 10:44:57 to 11:18 UTC) | exit 1, failed **only** at the brain unit tests (1 failed, 2228 passed in 698.8 s: the named 5 ms test `test_round4_fixes3.py::test_w3_...` at 5.26 ms) and the brain count step that fails with it (STALE); the other 15 free steps passed: ctest 187 of 187, smoke, quickstart, 31 of 31 protocol scenarios, protocol 334, persona 120, **integration 73 and 73**, gap map, cross-package 18 / 0 / 0, **differential 82 of 82 agree**; paid step skipped | 82 of 82; 73 and 73 |
| rule 3 | `test_w3` run alone 5 times | **5 of 5 passed** (0.95 to 0.99 s each) | |
| brain lost | inside `run_all.sh`, min / median / max | standing at 180 mm/s, 20 runs: 932.2 / 984.6 / **989.2** ms; arcs and spins, 20 runs: 875.8 / 899.9 / **968.2** ms; tall, still, 10 runs: 1276.8 / 1280.2 / **1283.7** ms. Every run under the 1,400 ms budget (limit 1,500 ms) | 994.1 / 973.8 / 1,285.2 (2026-12-16 record) |
| 3D model | `cd cad && <Py-cad> build.py` then `<Py-cad> check.py` | `check.py` alone stops with a Python error: it needs `out/_tmp/meshes.npz`, which `build.py` writes and version control does not keep (`cad/README.md` line 43). After `build.py` (67 parts + 24 Wade, 0 invalid solids, 97 s): **32 PASS, 1 WARN, 0 FAIL, 1 INFO** (56 s) | 32 pass, 1 warning, 0 fail, 1 note |
| drawings | `cd drawings && <Py-cad> check.py -v` | **156 passed, 0 failed, 0 warnings** | 156 |
| simulation | `cd sim && MUJOCO_GL=egl <Py-sim> make_report.py`; `pytest tests` | "spec stamp: 0 of 52 ..."; **52 passed, 2 xfailed** | 54 (52 pass, 2 expected failures) |
| documents | `cd docs && python3 bom.py --check`; `check_docs.py`; `pytest test_check_docs.py` | bom exit 0; **RESULT: PASS**: 1,029 figures, 232 labelled, 74 measured, 0 mismatches, 38 decisions; **68 passed** (42.3 s) | 1,029 / 232 / 74 / 38 |

The leftovers lane's drawing rows, checked on their own:

- Planted fault (the new `check.py` with the sheets, `sheets.json`, PNG, PDF and report of the commit before
  `f70cfc1`): exit 1, **155 passed, 1 failed**, the failure naming exactly the 7 texts of `drawings/VERIFICATION.md`
  (sheet 01 "pitch 7 deg", "pitch 12.8 deg"; sheet 03 "29 - 0.2 |H1| - 0.5 |H3|"; sheet 05 "7", "11.4", "12.8", "13.3").
- Negative test (a scratch spec with height 310, `camera_bridge_board` renamed, revision "D", read through
  `RISHA_SPEC`; sheets not re-made): exit 1, **136 passed, 22 failed**, as recorded. On the real spec afterwards: 156
  passed, and `check-report.json` equals the official one byte for byte.
- Hand check row 29: sheet 03's SVG reads "29 - 0.175 |H1| - 0.5 |H3|"; the spec's `H2_per_abs_H1` is 0.175. Sheet
  01 reads "pitch 7.01 deg" and "pitch 12.76 deg". True.
- Row 28 (`firmware/VERIFICATION.md` C.5): ctest "100% tests passed, 0 tests failed out of 187", 36.62 s, smoke
  passed and "93 of 93 scenario runs passed" are at `landing/landing.log` lines 225-236 and 255; the chip image
  figures match `ROUND-6-OPEN.md` row 17 and `CHECK-OPEN-6.md` line 57. True.
- Rows 25 and 26 (`integration/REPORT.md` "Current state"): "ALL PASSED" at `landing/run_all.log` line 214;
  989.7 / 969.1 / 1282.5 ms at lines 188, 199, 209. True (but see W09).
- Only text records changed in `firmware/`, `integration/` and `brain/` in the leftovers commit `1fd724b`
  (`brain/docs/RUN_ON_ROBOT.md`, `firmware/VERIFICATION.md`, `integration/REPORT.md`, `integration/VERIFICATION.md`;
  `git show --stat`).

## C. What must not have changed since `2d26c80`

| Item | Result |
|---|---|
| `design/spec.json`, `design/rev-c/spec.json` | `7c9fa276442d3145...` at `2d26c80` and now (sha256 of `git show` and of the files) |
| `protocol/limits.json` | `9dc2e59be23aac36...` at `2d26c80` and now |
| `heldout_r7`, `heldout_r7b`, `heldout_r8`, `heldout_r9` | `git diff --stat 2d26c80` for those paths prints nothing; `git status --short` for them prints nothing (the r9 files were not opened) |
| shared safety code under `firmware/` | `git diff --stat 2d26c80 -- robot/firmware`: only `VERIFICATION.md`, 30 lines added, none changed |
| result files of older rounds | `persona/evals/results` without r9 and r10: no difference. `sim/results/revc_claims.json`: 6 rows, labels only (B203 and row 42; recorded in `apply/PREPARED-OUTPUTS.md` and `sim/VERIFICATION.md`; `CHECK-OPEN-6.md` line 51 checked them). `integration/e2e/REPORT.md` and its 7 transcripts were rewritten by the paid end-to-end run, as every earlier paid run did (`PAID-R10.md` section 9) |
| outside `robot/` | `git diff --stat 2d26c80 -- . ':!robot'` and `git status` print nothing |

**Tests.** Test functions (file and name) under `robot/`, without the unseen sets and result folders: 1,152 at
`2d26c80`, 1,360 now; **none removed**. Skip and expected-failure markers: the same number in every package (brain 6,
integration 4, protocol 1, sim 9, design 36, others 0). The new brain test files open with
`pytest.importorskip("claude_agent_sdk")`, like the existing ones; the package is installed and every run here showed
0 skipped. Changed assertions in tests that existed at `2d26c80`:

| Test | Change | Stricter, equal or weaker | Reason in the records |
|---|---|---|---|
| `brain/tests/test_app_session.py::test_confirm_question_answered_by_a_crown_hold_not_a_spoken_yes` | the reminder's words: "spoken yes doesn't send anything" to "A spoken yes doesn't allow it." | equal (same check, new words) | Y05, `ROUND-6-MIND.md` fix round 2 |
| `persona/tests/test_round5_crown.py::test_r5_the_door_ignores_a_spoken_yes_to_the_crown_question` | the same | equal | the same |
| `persona/tests/test_round4_harness.py::test_r4_the_evaluation_offers_exactly_the_products_tools` | the mind tools list gains `house_devices` (still an exact list) | equal | G2 |
| `persona/tests/test_round4_harness.py::test_r4_what_was_said_is_what_the_person_hears` | the question's pattern "Before I send message ... to Omar" to "I'll send this to Omar" | equal | G1 |
| `persona/tests/test_persona.py::test_no_model_ids_outside_config` | the walk no longer enters `heldout_r9`, `heldout_r10` or any `results` folder; a new test proves it opens nothing there | narrower in reach (the unseen sets' own text is no longer scanned), stricter in what it may open | A01, plan check P15; the unseen-set rule |
| `docs/test_check_docs.py` C8 and D7 | needles 155 to 156 and 1377 to 2229; the planted wrong figures 141 and 1963 | equal (each still must be caught; 68 of 68 pass) | `docs/VERIFICATION.md` C.3 |
| `integration/tests/test_revc_integration.py` | one test added, none changed | stricter | M07, plant R12 |

Expectations of round 6's own new test files changed between fix rounds; each fix round lists them under "Existing
test expectations that changed" in `ROUND-6-MIND.md` (lines 322, 515, 684, 881, 1064, 1269). Most are stricter or
equal (new wording, the phone instead of a crown hold). Looser, each by the lead's decision with its reason: fix round
4 items 1 and 3 (the unlock warning no longer required for a call that can reach only comfort domains, V03); fix round
6 item 4 (an alternative opening accepted, U04); fix round 7 items 1 to 3 (a no-row device id read by its domain, H9;
ten colon forms and camera-word titles as plain search words, T02). Fix round 7 says so plainly; fix round 4 says "No
test was deleted, skipped or weakened" although items 1 and 3 relax a requirement (W15, nit).

## D. Scan of every added line

All lines added since `2d26c80` (`git diff 2d26c80` of the working tree under `robot/` without the unseen sets and
`results/r9`, `results/r10`, 132 files, plus the untracked ROUND-6.md): 37,146 lines.

- Model family names and identifier prefixes: **0** hits.
- E-mail addresses: only made-up test addresses (`example.org`, `example.com`, `x.org`) in brain tests.
- Home, temporary, root and session folders: `/tmp/snap.jpg` (a test value), `/tmp/cad_files.txt` (an unchanged guide
  command's file), `/home/risha` (the robot's own folder from the spec), `<scratch>/...` in a build log, and the one line
  of `PAID-R9.md` that names the patterns it scanned for. No session or home folder of this machine.
- Keys and tokens (`sk-ant`, `ghp_`, `AKIA...`, bearer values, private-key headers, `api_key =`, `password =`): 0, apart
  from the same `PAID-R9.md` line naming the patterns.
- People's names: only made-up contacts in tests (Omar, Mum, Sara) and song or band titles as search words. None real.

## Findings

| # | Severity | Finding | Evidence | Fix |
|---|---|---|---|---|
| W01 | minor | **The eighth review has ended; the pages say it was running.** Its verdict is "ready after fixes": no major finding; S01 to S04 minor (S01: a "search and play" with a media class of app, image or directory runs with no question, also for a guest with the switch on; S02: reading an image entity takes a crown hold; S03: AirPlay and Cast on the plain input list; S04: a video recorder's plug switched off with a crown hold), S05 and S06 nits. So the mind side is **not** reviewed ready. | `round6/CHECK-MIND-6.md` lines 1797, 1811-1817, 2026-2031 (written up to 11:14 UTC); ROUND-6.md lines 12-14, 53, 148; STATUS.md line 4 | ROUND-6.md: replace "still running" by the verdict, with one line on S01; add S01 to S04 (and S05, S06 for the lead) to "What stays open"; keep the sentence that the lead records what a code change would mean for the figures. STATUS.md line 4 the same in one clause |
| W02 | major (wording only) | **"No lock, alarm, garage, door or camera reaches a guest by any route"** is stated as a fact. It is what the tests found, not a proof: reviews 2 to 7 each found a rarer house command that got past the rule (T01 of the seventh: a TV input named for a camera, allowed to a guest with the switch on), and the eighth found S01, which a guest with the switch on can send (the review knows of no player that answers it with a camera). | ROUND-6.md lines 34-35; `ROUND-6-MIND.md` G3 line 57 says the same; `CHECK-MIND-6.md` T01 (line 1769) and S01 (line 2026) | Say: "No route was found in the tests and reviews by which a guest reaches a lock, alarm, garage, door or camera; each of seven reviews found a rarer house command first, and the last fix round closed them; the eighth review's S01 is still open." |
| W03 | minor | **"a 1.2 s crown hold"** is wrong. The spec says a crown hold is a touch held at least 1.0 s; the brain uses `CROWN_HOLD_MIN_S = 1.0`; the founder decisions page says "a 1-second crown hold". 1.2 s is only what the test harness holds. | ROUND-6.md line 27; `design/spec.json` ("Crown hold: a touch held at least 1.0 s ..."); `brain/risha_brain/policy.py` line 43; `docs/FOUNDER_DECISIONS.md` line 225; `AFTER-LANDING.md` line 50 | "a crown hold of at least 1 second" |
| W04 | minor | **The status page says "No chip image yet (the chip's build kit is not installed)".** Round 6 built it (113,548 bytes, rebuilt to the same bytes by the review); it has never run on a chip. | STATUS.md line 27; `firmware/VERIFICATION.md` C.5 (line 157); `ROUND-6-OPEN.md` row 17 | "Chip image built in round 6 (113,548 bytes); it has never run on a chip." Then run `check_docs.py` and `test_check_docs.py` again (the row's other figures are read by the check) |
| W05 | minor | **"What stays open" leaves out open items.** T02b (row 14, LEAVE; AFTER-LANDING's update line says it stays open "as ROUND-6.md lists it"); the house behaviour taken from documentation and never tried on a real house server, TV or streaming box; V06 (what each plug feeds); `ROUND-6-MIND.md` section 8 items 4, 5 and 7 (a guest asking for the device list hears it refused in lock words; listening, proud and thinking still add up when repeated; a background task may speak its result after a lock); the timing-dependent `test_b14`; the lead's two recorded choices of fix round 7 (security-domain ids keep the security sentence for a guest; colon forms are plain search words); and now S01 to S06 (W01). | `ROUND-6-OPEN.md` line 157; `ROUND-6-MIND.md` lines 199-214, 793-814, 973-990, 1352-1366; `CHECK-MIND-6.md` S01-S06 | Add them, grouped: "needs hardware" (the house system, TVs and players), "left for a team's next round" (the rest) |
| W06 | minor | **The question's length is given only at its shortest.** The page compares the 24-word example with "37 to 41 words before"; the warning form, used for every house call the brain cannot read, is still up to 41 words in English and in Arabic, over the round's 30-word target. | ROUND-6.md lines 22-26; `ROUND-6-MIND.md` "Still open after fix round 5" (the longest warning questions 41 words); `CHECK-MIND-6.md` line 1529 | Add: "the longest form, the warning for a house call the brain cannot read, is still up to 41 words; open for the wording pass" |
| W07 | minor | **Paid figures without their range or "two trials", and one "Yes".** "In short" (lines 6-7) gives 65.7 % against 59.1 % with no range and no "two trials"; STATUS line 4 gives r9 128 of 242 with neither; the STATUS persona row gives the r10 figures with neither. "Did the character get better? Yes" (line 83): the record says it "does not show a sure improvement" (the range nearly touches 0, p = 0.081). | `PAID-R10.md` lines 9-11, 242-243; `PAID-R9.md` lines 9-15 | "In short": add "(two trials of 121 scenarios each; 95 % range +0.4 to +12.8 points)". STATUS: r9 "(two trials; 95 % range 46.6 to 59.1)", the persona row the same for r10. Line 83: "Probably, on the clean measure (r10) ..." |
| W08 | minor | **"Written blind to round 6" / "a new test set nobody had seen"** leaves out that fix round 7 was made after the examiner reported which r10 scenario's ideal script failed the self-test (its id and cause, no paid result); the record says so and that it changed the brain to follow the spec. | ROUND-6.md line 6; STATUS.md line 4; `PAID-R10.md` lines 246-248; `ROUND-6-MIND.md` lines 1164-1168 | One clause: "the last fix round knew the id of one r10 scenario whose self-test failed, and corrected the brain to the spec" |
| W09 | minor | **Stale present-state lines.** STATUS line 13 still leads with "The character passes 67 percent of an unseen test (r7)" and r9's single run, below the new round 6 bullet; `persona/README.md` line 69 (file map) still says "108 passed after round 5" (120 now); `integration/REPORT.md` "Current state, 2026-12-19" names fix round 6's run (brain 1963) as the newest, not the run on 77c9ecf (2229, 7 of 7 with the real model). | the lines named; `persona/README.md` line 299; `PAID-R10.md` section 9 | STATUS line 13: point to the round 6 bullet for the newest figures. The two package lines: by their owners at the next edit, or by the lead now (text only) |
| W10 | nit | ROUND-6.md says it was written "about 10:40 UTC"; the file was last written at 10:20:08 UTC, and its engineer reported finishing at 10:23. | `stat` of the file; the task's report | "about 10:20 UTC" |
| W11 | nit | "Nothing that decides how the robot moves changed" (line 8): the head moves of three expressions changed (G4), inside the unchanged limits. | ROUND-6.md lines 8, 36-38 | "No limit, speed or safety-controller behaviour changed; only the head moves of three expressions" |
| W12 | nit | "Paths are relative to `design/rev-c/`" (line 11), but line 21's `brain/tests/test_round6_question.py` is relative to `robot/`. | ROUND-6.md lines 11, 21 | "`robot/brain/tests/...`" |
| W13 | nit | The native Gulf review row names "founder (a native speaker)" as who decides, and in the next cell "review before the founder hears it". The build record says a Gulf speaker must review it before the founder hears it. | ROUND-6.md line 138; `ROUND-6-MIND.md` line 201 | "founder (finds a native Gulf speaker)" |
| W14 | nit | `apply/OPEN-ITEMS.md`'s note says line numbers "from line 29 on" moved 25 down; the insertion follows old line 29 (blank), so the shift starts at old line 30. Nothing points to line 29. | `git diff HEAD -- robot/design/rev-c/apply/OPEN-ITEMS.md` (hunk at old line 27) | "from line 30 on" |
| W15 | nit | `ROUND-6-MIND.md` fix round 4 says "No test was deleted, skipped or weakened" although its items 1 and 3 drop a requirement (the unlock warning for calls that can reach only comfort domains, the lead's V03). Fix round 7 records its looser expectations plainly. | `ROUND-6-MIND.md` lines 684-704 | A dated note under that list: "items 1 and 3 relax a wording requirement, by the lead's V03" |

Findings W01 to W09 are the fixes of the verdict. W10 to W15 may be done in the same pass. After the edits,
`docs/check_docs.py` must print RESULT: PASS and `docs/test_check_docs.py` 68 passed again (W04 touches a row the
check reads).

## What this check did not do

- It did not open the unseen sets or their result folders, and so did not check the r10 and r9 figures against the
  result files themselves; it checked them against the two paid records and recomputed their sums.
- It did not re-run the paid runs or the eighth review's experiments.
- It did not check `heldout_r10` against its freeze (the examiner's step; `PAID-R10.md` section 2 records it).
- It changed no file other than this page.
