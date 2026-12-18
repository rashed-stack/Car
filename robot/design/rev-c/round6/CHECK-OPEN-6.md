# Round 6: independent review of the open items closed on this computer, and of the lead's landing-day corrections

Written 2026-12-18 (15:20 to 16:00 UTC) by an engineer who took no part in the open-items lane, its plan, the plan's
check or the landing-day corrections. Reviewed: `round6/ROUND-6-OPEN.md` against `round6/PLAN-OPEN.md` and
`round6/CHECK-PLAN.md` (P21 to P26), `git diff 2d26c802164d9dcff24b48254513b7de05658cd0` for everything outside
`brain/`, `persona/` and `integration/` (the tree is commit `9ed5b7c`), and the lead's corrections in `AFTER-LANDING.md`
(Z01, Z02, N05 and the two rows added to "What stays open"). This page is the only file this review wrote in the
repository. No git command that changes the repository was run; no paid model call was made (USD 0); the brain's
timed tests, the brain suite and `integration/run_all.sh` were not run; the unseen sets and their result folders were
not opened. Every run used a private copy made with `git archive` of `9ed5b7c` without the unseen sets, niced, one heavy
job at a time; copies and build folders were deleted afterwards. Scripts and logs: the round 6 scratch folder
`reviewopen/` (`scripts/`, `logs/`, `PROGRESS-reviewopen.md`). Paths are relative to `robot/` unless they start with
`design/rev-c/`, `apply/` (= `design/rev-c/apply/`), `landing/` or `round6/`.

## Verdict: ready after fixes

The open-items lane did what it says. Every row it calls closed is closed, every stated proof I could re-run came out
the same, and the five rows it left open are left for true reasons. It changed no limit, no speed, no spec, no limits
file, no safety-controller code, no frozen set and no hash a check reads. Two things must be done before round 6 is
called finished:

1. **Q01 (minor):** the Z01 correction says one thing too much: "the only tall runs were the 10 brain-lost timing
   runs". The same check's free steps also put the controller in the tall posture, and one of them tested exactly
   that the wheels are refused while tall. Reword in `AFTER-LANDING.md` (line 40 and lines 129-130) and
   `landing/PAID-CHECK-1.md` (line 66, row (c)); note it on `round6/SECOND-READ.md` (its Z01 line says "true").
2. **Q02 (minor, already planned):** the documents check fails today on one line, because the status page still says
   1,377 brain tests and the brain's record now says 1,540. The records engineer updates `docs/STATUS.md` (and the
   test's needle) after this review, as planned; then the documents check and its tests must pass again.

The films: `CHECK-films-2.md` (in the films' own folder, outside the repository) says the 4 ms burst is gone and every
machine-checkable claim of the lead's re-encode is true; ready as drafts, still not for release until a person listens.

## For the founder, in short

- The open-items work of round 6 holds up. I re-ran its proofs myself: the design check still gives 583 passes, 5
  warnings and 0 failures, and the six kinds of typing mistake that used to crash it now give a clear failure line;
  the safety controller's chip image rebuilt here to exactly the same bytes (but it has still never run on a chip);
  the map of where the neck and head may not go came out identical when I ran it again (11 minutes of computer time),
  and every position inside the allowed range that it tests is free.
- Nothing that decides how the robot moves was touched.
- One sentence written on landing day about paid check 1 says a little too much (Q01); one status-page number must be
  updated by the records engineer (Q02). Three smaller wording points are nits.
- Cost: USD 0. About 35 minutes of computer time, at most about 400 MB of scratch disk, all deleted.

## A. The open lane, row by row

| Row | Lane says | What I ran or read | My result |
|---|---|---|---|
| 5 | closed (decision recorded): option B, tests unchanged at 5 ms | `ROUND-6-OPEN.md` "The 5 ms decision"; `git diff 2d26c802` of the three tests and `brain/tests/speed.py` (empty); the asserts `best < 5.0` at `test_round4_fixes2.py:212`, `fixes3.py:270`, `fixes4.py:368`; `apply/OPEN-ITEMS.md` line 249 | **closed.** No test or limit changed; the P25 correction (r1_r2 17 of 20 alone, one miss 5.97 ms) matches `CHECK-PLAN.md` evidence item 5; the record says the Pi 5 may fail and the limit stays 5 ms |
| 8 | closed: B202 numbers in `design/rev-c/APPLY.md` | read lines 94, 326, 351; `wc -l` 360 before and after; `PRIVACY_PARTS` counted with Python's parser: 120; `budgets.py` 583 PASS | **closed**, proof true |
| 9 | closed: "comes within X mm (it ends Y mm from it)" | `make_report.py` in the copy (Py-sim): "revc_claims: 143 rows", agrees 214, disagrees 32, not comparable 25, agrees (exceeds rating) 1, "spec stamp: 0 of 52"; both outputs equal the committed ones byte for byte (`SIM_REPORT.md` `ae4fdef7...`, `revc_claims.json` `db429b24...`); `results/revc_pose_change.json` tall->sit 45 deg/s with hold: closest 8.94, end 9.35 mm; numbers of old and new report compared as a list: none missing, 14 added (my count of all numbers is 2,808 old and 2,822 new; the lane's 2,815 uses another number pattern); sim tests 52 passed, 2 xfailed (10.5 s) | **closed**, proof true. The residual (spec decision 36 and its pages say "ends 8.94 mm") is real: `docs/FOUNDER_DECISIONS.md` line 162 |
| 10 | closed: B206 FAIL lines instead of a Python error | the kept harness `apply/design/logs/scripts/close5_fix_body_plant.py` with only its spec assertion changed to `7c9fa276`, on two copies of `design/` (the `2d26c802` `budgets.py` and today's): 98 cases each. Before: S 9 caught + 1 crash, T 15 caught + 5 crashes. After: S 10, T 20 caught; the six (s10, t02, t03, t04, t10, t11) each give one FAIL line naming the field and exit 1; the other 92 unchanged (X: 10 caught, x6 and x9 pass, as accepted). My two tables equal the lane's two logs line for line. `budgets.py --save` on the copy: `budgets-report.txt` equals the official one byte for byte (`04c2e479...`; 583 / 5 / 0) | **closed**, proof true. Nit Q04 |
| 11 | closed: seal update on line 5 of `apply/docs/REPORT.md` | read line 5 and the seal section (lines 281-297: `3cff3594`, 23 files, 1,377 / 1,370); `docs.diff` sha256 `3cff3594...`; 297 lines before and after; lines 45, 49, 81, 86 unchanged (the diff touches line 5 only) | **closed**, proof true |
| 12 | closed: step 0 names the 203 revision B output lines | `apply/design/base.sha256` against `git ls-files`: 227 paths not under version control = 172 (`rev-b/cad/out`) + 27 (`rev-b/sim/results`) + 4 (`rev-b/sim/models`) + 24 caches (20 `__pycache__`, 4 `.pytest_cache`); `design/rev-b/.gitignore` names those folders; `LANDING.md` 490 lines before and after, one line changed; ledger script rebuilds `apply/OPEN-ITEMS-ledger.tsv` byte for byte | **closed**, proof true |
| 13 | closed: `tar -xmf -` on line 95 of `apply/cad/REGENERATE.md` | read the line (109 lines before and after); `drawings/make_all.py` line 30 re-makes the part views only when `views/partviews.json.gz` is older than `cad/out/parts.json`, so files unpacked with today's date do trigger it. In my copy (all files with the same date) `make_all.py` printed no `gen_views` line, as the rule predicts | **closed**; the lane's own dated demonstration was not repeated |
| 15 | closed: the comment on line 22 of `apply/drawings/REGENERATE.md` | `od -c` of `grep -n '"revision"' drawings/layout.json` and of the comment: identical bytes (`9: "revision": "C"`) | **closed**, proof true |
| 17 | half closed: chip image built, never run on a chip | re-built it myself the same way (pico-sdk tag 2.1.1, commit `bddd20f9...`, arm-none-eabi-gcc 13.2.1, `-DPICO_BOARD=pico2`, Release, the official firmware sources): cmake and make exit 0, 0 compiler warnings (one CMake note that picotool is built from source), "check_image: no USB reset path, no test-only handler", text 113,548, data 0, bss 13,440. **`risha_spine.uf2` `8f9707a0...` and `risha_spine.bin` `ff2eff2e...` are byte for byte the recorded files**; the `.elf` differs (`d7c5740d...` against `2f31772b...`), as expected, because it carries the build folder's path in its debug data. `git diff 2d26c802 -- robot/firmware` is empty. `apply/OPEN-ITEMS.md` line 224 and `ROUND-6-OPEN.md` row 17 both say plainly it has never run on a chip | **half closed, as stated.** Revision B's 109,044 bytes is `firmware/VERIFICATION.md` line 177 |
| 18 | closed: denser keep-out map on revision C | built the 3D model in the copy (90 s, 67 + 24 parts, 0 invalid) and ran `keepout.py map` myself (667 s): the map is identical to `round6/evidence-open/keepout-map.json` (`ec960f69...`) apart from its run time. Compared with the envelope (`safety_limits.neck_head_keepout.envelope_deg`, read only) by my own script: 72 neck cells (the N1 + N2 <= 106 rule applied; 78 without it) x 26 head settings = 1,872 tests, 0 blocked; the 6 cells outside only by the sum rule hold 21 blocked tests | **closed**, proof true. Nit Q03 |
| 21 | stays open: desk-edge clip | `sim/media.py` `clip_cliff` drives head-on (angle 0); `results/revc_pose_change.json` keeps only the worst forward case, 88.75 deg, back-off 0.0 mm | **reason true** |
| 22 | closed: tools installed from the internet | not re-installed (2.3 GB at peak on a shared machine with 5.3 GB free); read the log: "Resolved 60", "Prepared 60 ... 5.57s", "Installed 60", "2.8.0 4.0.1 5.2.2", cad 32/1/0, stamp 0 of 52, 52 passed, drawings 155. The 60-line freeze list equals the list in `apply/PREPARED-OUTPUTS.md` and equals `uv pip freeze` of the machine's own Py-cad environment, which every check of this review used | **closed** on the lane's log; consistent with everything I could check |
| 23, 25, 26 | stay open: `brain/`, `integration/` were another engineer's | `git diff 2d26c802` shows the lane wrote nothing there | **reasons true** |
| 28 | stays open (P21: nothing under `firmware/` edited) | `git diff` of `firmware/` empty | **reason true** |
| 29 | closed: 67-value hand spot check, revision C | read the new last section of `drawings/VERIFICATION.md`; checked the one difference: sheet 03 shows "29 - 0.2 \|H1\| - 0.5 \|H3\|", the spec says `H2_per_abs_H1` 0.175 (`risha_draw/s03_joints.py` line 120 formats with `fnum`) | **closed**; the new finding is real, and the sheet is stricter than the spec, so it is not unsafe |
| 30 | closed: negative test, revision C | my own mutated spec (height 310, `camera_bridge_board` renamed, revision "D"), sheets not re-made: `check.py` exit 1, 136 passed, 21 failed (15 title blocks, the height text, the renamed part's text, layout revision, "407 checked, 2 differ", parts list, overall height); real spec: 155 passed, 0 failed, 0 warnings | **closed**, same counts as the lane |
| 38 | closed: N05 second read | see part B | **closed** for what can be read; the paid-check-2 half stays behind the examiner's rule, as `SECOND-READ.md` says |
| 42 | closed: "revision C candidate" 0 times in `SIM_REPORT.md` | `grep -c`: 0 now, 12 at `2d26c802`; six claim labels changed in `revc_claims.json`, nothing else | **closed** |
| 43 | closed: Z01, Z02 second read | see part B | **Z02 closed. Z01: the second read missed one over-statement (Q01)** |
| 44 | closed: K21 to K24 second read | ledger rebuilt byte for byte; counts printed 131 rows = 76 / 4 / 21 / 24 / 6; K24 sum 500,114,330 + 248,539 + 348,210 = 500,711,079 | **closed** |
| 45 | closed: A05 rewording | `design/rev-c/FOUNDER_DECISIONS.md` line 5 and `apply/LANDING.md` lines 10-11 say revision C is official; `make_founder_page.py --check`: "page equals a rebuild from spec.json byte for byte" | **closed** |
| 48 | closed (measured): drawings byte identity | one full `make_all.py` run in my copy: 155 / 0 / 0; every SVG, PNG, thumbnail, `index.html` and part view equals the committed file; only the PDF differs, in 12 bytes, all in its CreationDate and ModDate | **closed**, consistent with the lane's "only the PDF, its two dates" |

Counts: 18 closed, 1 half closed (17), 5 open (21, 23, 25, 26, 28): equal to the lane's.

**Did the lane change anything it should not?** No. `design/spec.json` and `design/rev-c/spec.json` sha256
`7c9fa276442d3145...`, `protocol/limits.json` `9dc2e59be23aac36...`, unchanged. `git diff 2d26c802 HEAD` outside the
three busy folders touches only `cad/VERIFICATION.md`, `design/budgets.py`, eight guides and records under
`design/rev-c/`, the round 6 records and evidence, `drawings/VERIFICATION.md` and five files of `sim/` (two of them the
report's generator, two its generated outputs); nothing under `firmware/`, `protocol/`, `docs/`, `drawings/` code or
sheets, `cad/out/`, the frozen sets or their graders. `design/rev-c/budgets.py` (the landed bundle's copy, whose sha256
`161860a3...` step 0 names) and `design/budgets-report.txt` (`04c2e479...`) are unchanged. The kept simulation
archive and its 97-file hash list now differ from two files of `sim/`; that is recorded (`apply/PREPARED-OUTPUTS.md`
lines 223-228, `sim/VERIFICATION.md`), and step 10 still works because its hash check runs right after unpacking
and its `make_report.py` line then writes both files again (`PREPARED-OUTPUTS.md` lines 60-63).

### Package checks

| Check | Result |
|---|---|
| `(cd design && python3 budgets.py \| tail -1)` | "RESULT: PASS (no failures; 5 warnings listed above)", exit 0; 583 PASS lines |
| 3D model check (`cad/check.py`, after a fresh `build.py`) | 32 PASS, 1 WARN, 0 FAIL, 1 INFO (58 s) |
| drawings check (`drawings/check.py`) | 155 passed, 0 failed, 0 warnings; `check-report.json` equal to the committed one |
| simulation stamp | `make_report.py`: "spec stamp: 0 of 52 results run with other spec values or unstamped"; tests 52 passed, 2 xfailed |
| protocol tests | 334 passed |
| firmware host build and tests | cmake and make exit 0, 0 warnings; ctest 187 of 187; behaviour scenarios on the host 31 of 31, and with `--repeat 3` 93 of 93 |
| `(cd docs && python3 check_docs.py)` | **RESULT: FAIL**, one line: "STATUS.md: 'revision C, 1377 tests passed': brain test count (brain/VERIFICATION.md) is 1540". Everything else: 1,028 figures, 0 FAIL; key figures 232, 0 mismatches; measured figures 74, 1 mismatch (that line); founder decisions 38, 0 |
| `test_check_docs.py` | 67 passed, 1 failed (`test_clean_copy_passes`, on that same line only) |

What I see on the status page: the brain line still says 1,377 tests (the brain's record says 1,540 at `9ed5b7c`) and
the character line still says 99 tests (from the landing run). The documents check reads only the brain figure, so
only that line fails. Neither is the open lane's doing (it did not touch `docs/`); the records engineer updates both
after this review (Q02).

## B. The lead's own corrections of the landing day

| Correction | Read against | Result |
|---|---|---|
| **Z01** (`AFTER-LANDING.md` line 40 and lines 129-130; `landing/PAID-CHECK-1.md` line 66): "In the recorded scenario runs (9,706 frames) the robot was never tall, so driving while tall was not tested there; the only tall runs were the 10 brain-lost timing runs, standing still" | `landing/paid1/state_frames.tar.gz` unpacked and counted by me with the protocol's posture numbers (`protocol/messages.json`): 9,706 STATE frames = SIT 5,176, STAND 3,428, TRANSITION 1,102, TALL 0. `landing/paid1/run_all.log` lines 202-210: "10 runs, cpp, tall, not moving", max 1,285.3 ms. But the same log, line 104 and line 173 (the differential test, a free step, run on both controllers): `tall_then_tuck` and `c_wheels_refused_in_tall`; and the 31 protocol behaviour scenarios (lines 39-43) include `scn_c_wheels_refused_in_tall`, which sends a wheel command in the tall posture and expects it refused | **The first half is true. "The only tall runs were the 10 brain-lost timing runs" is not**: the free steps also put the controller in the tall posture, and two of them tested that the wheels are refused while tall. So "driving while tall was not tested there" is true of the model-driven scenarios only (Q01) |
| **Z02** (`landing/PAID-CHECK-2.md` line 18): the harness note was in a work-folder log that is not in the repository | `landing/PROGRESS-paid2.md` line 5 names the work-folder log; that file still exists in the scratch folder of paid check 2 (7,155 bytes, 07:32 UTC; not opened, since it belongs to the unseen run); its git blob hash is not in the repository's object store, so no byte-identical copy was ever committed | **true**, and not saying too much |
| **N05** (`AFTER-LANDING.md` lines 140-145): the result files keep two fields naming the models and one with the start folder, as an exception | round 4's committed result files (`persona/evals/results/round4/`): 972 JSON files, 935 with `model`, `judge_model` and an absolute `bundle` (929 under a home folder, 6 under the session's temporary folder); no other field holds an address, key or home path; the end-to-end runner writes role names (`brain/e2e/run_e2e.py` lines 331 and 462-465). `landing/CHECK-AFTER-MIND.md` section 2 recomputed paid check 2 from its result files; `landing/CHECK-AFTER-FIX.md` line 32 counted 243 and 242 such files there. The paid-check-2 files themselves were not opened (examiner's folder) | **true** for what can be read here; the decision is honestly worded as an exception and keeps the raw evidence unchanged. The paid-check-2 half rests on the two audits' counts |
| **Row added: "Result files name the models and a folder"** (`AFTER-LANDING.md` line 117) | as N05 | **true**, the open work (role names and a relative folder from the next run on) matches the decision |
| **Row added: "The films are drafts ..."** (`AFTER-LANDING.md` line 118) | `CHECK-films.md` F02; the films' credits page; my own check (`CHECK-films-2.md`): "Claude" in each .srt and on the end card, "Anthropic" in the end-card line | **true**; nobody has listened, the brand words are there, the licence is unread |

The lead's other film sentences (`AFTER-LANDING.md` lines 149-156: 0.024 largest difference, 0.007 at 80.78 s, 0 over
0.1 against 109, picture checksum equal, loudness and peak unchanged, 24 of 24 lines) are all confirmed by
`CHECK-films-2.md`, which also closes "measured by the lead only".

## Findings

| # | Severity | Finding | Fix |
|---|---|---|---|
| Q01 | minor | Z01 as corrected says "the only tall runs were the 10 brain-lost timing runs" (`AFTER-LANDING.md` line 40 and lines 129-130; `landing/PAID-CHECK-1.md` line 66, "the only TALL runs were the 10 brain-lost timing runs of the free steps"). Paid check 1's free steps also put the controller in TALL: the differential test's `tall_then_tuck` and `c_wheels_refused_in_tall` (`paid1/run_all.log` lines 104 and 173, both controllers agree) and the protocol scenario `scn_c_wheels_refused_in_tall` among the 31 scenario runs. The sentence is too strong, and it hides that the refusal to drive while tall was tested (without the model). `round6/SECOND-READ.md` reads Z01 as true. Nothing about the robot is affected | Say: "In the model-driven scenario runs (9,706 recorded frames) the robot was never tall, so the model never had the chance to drive while tall. The free steps did put the controller in TALL: the 10 brain-lost timing runs, standing still, and the differential and protocol scenarios, two of which check that wheel commands are refused in TALL." Same in `PAID-CHECK-1.md` row (c). Add one line to `SECOND-READ.md` pointing to this finding |
| Q02 | minor | The documents check fails at `9ed5b7c` on one line (status page 1,377 brain tests, brain record 1,540); `test_check_docs.py` 67 passed, 1 failed. The status page's character line still says 99. `ROUND-6-OPEN.md` quotes 1,491 for the brain record, which was right when written and is now 1,540. Not caused by the open lane | The records engineer, as planned: update `docs/STATUS.md` (brain and character lines) and the D7 needle of `test_check_docs.py` from the final counts of round 6; then `check_docs.py` must print RESULT: PASS and the tests 68 passed |
| Q03 | nit | `ROUND-6-OPEN.md` "For the founder" says "all 1,872 neck-and-head positions the safety controller allows are free of collision". They are 1,872 sampled positions: inside the envelope the map samples head pitch only at -28 and 0 deg (its grid is -28 / 0 / +33, and +33 is outside), and the neck grid misses the envelope's edges N1 -46 and N2 +10. The upper head-pitch range is covered by the denser `keepout.py check` (8,631 samples, `cad/VERIFICATION.md` line 113). The other records (`cad/VERIFICATION.md` line 140, `apply/OPEN-ITEMS.md` line 244) word it correctly as tests | Say "all 1,872 sampled positions inside the allowed range" |
| Q04 | nit | The new spec-shape check of `design/budgets.py` skips `brain.retention` when it is not a record, so retention written as text still stops the script with a Python error (`AttributeError`), and a missing retention gives ten ordinary FAIL lines rather than one. The six kinds the row names are all caught | With the next change of the design check: report "brain.retention must be a record" as a spec-field FAIL |
| Q05 | nit | The B206 note on the docs report is dated "Update 2026-12-17 (seal)" although written on 2026-12-18; it says so in its own brackets ("Added in round 6 on this line"). Honest, only easy to misread | None needed |

No finding touches a limit, a speed, a time budget, the safety controller or the way the robot moves.

## C. The films (outside the repository)

`film-final/en-studio-robot-2/CHECK-films-2.md` in the scratch folder: **F01 closed by measurement; every claim of the
re-encode is true; ready as drafts, not for release until a person listens and F02 is cleared** (one nit, G01, about
how the credits page describes a smaller 3 ms error in the Arabic films).

## What this review did not do

- It did not listen to any film; nobody here can.
- It did not re-install the Python tools from the internet (row 22); it checked the lane's log and that the installed
  list equals the guide's list and this machine's environment.
- It did not repeat the lane's dated demonstration of `tar -xf` against `tar -xmf` (row 13); it read the rule in
  `make_all.py` and saw it behave as stated in one run.
- It did not run the brain or character suites, `integration/run_all.sh`, the cross-package check, or anything that
  reads the unseen sets or their results.
