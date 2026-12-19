# Round 6, open items: what was closed on this computer (2026-12-18)

Built from `PLAN-OPEN.md` (the rows classed CLOSE NOW) with the changes its check asked for (`CHECK-PLAN.md`, verdict
"ready after fixes", P21 to P26). Work started at commit `2ae0e64` (the plans and their check); the mind side was
committed as `4d427b8` while this work ran and touches none of the files below. Nothing is committed by this lane; the
lead commits. Paths are relative to `robot/` unless they start with `design/rev-c/`, `apply/` (= `design/rev-c/apply/`)
or `round6/` (= `design/rev-c/round6/`).

## For the founder, in short

- Of the 24 rows that could be closed on this computer (23 in the plan, plus row 38 that its check added), **18 are
  closed**, **1 is half closed** (row 17: the safety controller's chip image is built, but it has never run on a chip)
  and **5 stay open**, each with its reason below (rows 21, 23, 25, 26, 28).
- Nothing in this round changed a limit, a speed, a time budget, the safety controller or the way the robot drives.
  `design/spec.json`, `design/rev-c/spec.json` (both sha256 `7c9fa276...`) and `protocol/limits.json` (`9dc2e59b...`)
  are unchanged. No file under `firmware/`, `brain/`, `persona/`, `integration/` or `docs/` was changed by this lane.
- The things worth knowing: the safety controller's real chip image now builds here (113,548 bytes, no warnings, its
  safety check of the image passes); the denser map of where the neck and head may not go was re-made on revision C,
  and all 1,872 sampled positions inside the allowed range are free of collision (a sample, not every position: see Q03 below); installing the tools
  from the internet works (60 packages, the 3D model, drawings and simulation checks pass with them); the design
  check now prints a clear failure line instead of a Python error for six kinds of typing mistake in the spec.
- One new small finding: drawing sheet 03 shows "0.2" where the spec says 0.175 (one number in the head-pitch rule,
  rounded by the drawing program). The drawing is stricter than the spec, so not unsafe; left for the next drawings
  round.
- Update 2026-12-19: after the review, rows 23, 25, 26 and 28 and the sheet 03 finding were closed too (section
  "Leftovers (after the review)"); of the five rows above, only row 21 (the desk-edge film clip) stays open.
- Cost: USD 0 (no paid model call). Computer time about 20 minutes in all; at most 1.7 GB of scratch disk at once,
  all deleted again.

## The rules of this lane, and what they left out

`brain/`, `persona/` and `integration/` were being changed by other engineers, so this lane did not touch them and did
not run their timed tests. `firmware/` is not edited (P21). A generated file is changed only through its generator,
and its checks must still pass. So plan packages P10 (`integration/` records) and P11 (`brain/docs/RUN_ON_ROBOT.md`)
were not built, and row 28 stays open (P21). P15 (the desk-edge film clip) was not built; the reason is in its row.

## Row by row

| Row | Item | Package | State | What was done, and the proof |
|---|---|---|---|---|
| 5 | Where the 5 ms brain speed limit is measured | P17 (+ P25) | closed (decision recorded) | The lead's decision, section "The 5 ms decision" below. No test changed. A hardware item is added. |
| 8 | B202, old numbers in `design/rev-c/APPLY.md` | P4 | closed | Line 94 "583 PASS (505 when this guide was written)", line 326 "(583 PASS)", line 351 "120 privacy and security parts". 360 lines before and after. Proof: `budgets.py` prints "checks passed 583, warnings 5, failures 0"; `PRIVACY_PARTS` holds 120 entries (Python's parser). The two readers of the file only name it. |
| 9 | B203, "ends" for the closest point (simulation report) | P6 (+ P22) | closed | `sim/report_text.py` now says "comes within X mm" (the simulated closest approach) and adds "(it ends Y mm from it)" from the stored result (`results/revc_pose_change.json`, `worst.end_mm`; for the case the finding names: within 8.94 mm, ends 9.35 mm). `make_report.py` re-wrote `SIM_REPORT.md` and `results/revc_claims.json` from the stored results, no simulation run: "revc_claims: 143 rows", agrees 214, disagrees 32, not comparable 25, agrees (exceeds rating) 1, "spec stamp: 0 of 52"; sim tests 52 passed, 2 xfailed. All 2,815 numbers of the old report are in the new one; the 14 added are end distances from the results. Recorded in `sim/VERIFICATION.md` and, as P22 asks, at the end of `apply/PREPARED-OUTPUTS.md` (the kept archive and its hash list stay as the landing's record). Residual: spec decision 36 and the pages made from it still say "ends 8.94 mm" (the spec may not change). |
| 10 | B206, typing mistakes stop the design check with a Python error | P8 | closed | `design/budgets.py`: a check of the spec's shape runs before any figure (every part has its seven fields and a number for its mass; `confirmation_valid_s` a number when present; the four retention periods present and numbers; every open decision text). It prints nothing on a right spec. Proof: `budgets-report.txt` written by the new script equals the official one byte for byte (sha256 `04c2e479...`; 583 / 5 / 0). The kept harness of the last round (`apply/design/logs/scripts/close5_fix_body_plant.py`), with only its spec assertion changed to the official `7c9fa276`, on a scratch copy: 98 planted cases; the 6 that crashed (s10, t02, t03, t04, t10, t11) now each give one FAIL line naming the field and exit 1; the other 92 give the same result as before (including the 2 accepted X cases that pass, B201's residual). Logs: `round6/evidence-open/b206_plants_before.log`, `b206_plants_after.log`. `design/rev-c/budgets.py` (the landed bundle's copy, sha256 `161860a3...`) is left as it was, so the two now differ. |
| 11 | B401, the top of the documents bundle's report | P5 | closed | A "seal" update was added at the start of line 5 of `apply/docs/REPORT.md` (`docs.diff` `3cff3594...`, 1,377 brain tests, the seal section). Not two new lines as the plan said: the ledger points to lines 45, 49, 81 and 86 of that file, which the plan's search missed; those lines are unchanged and the file keeps 297 lines. `docs.diff` still `3cff3594`. |
| 12 | T01, step 0 of `apply/LANDING.md` does not name the 203 revision B output lines | P1 | closed | Line 113 now names them: 172 under `design/rev-b/cad/out`, 27 under `design/rev-b/sim/results`, 4 under `design/rev-b/sim/models` (counted from `apply/design/base.sha256` against `git ls-files`: 227 untracked = 203 + the 24 cache files). 490 lines before and after; every line the ledger points to is unchanged and the ledger script rebuilds `apply/OPEN-ITEMS-ledger.tsv` byte for byte. |
| 13 | T02a, step 7's main route keeps old file dates | P2 | closed | `apply/cad/REGENERATE.md` line 95: `tar -xf -` is now `tar -xmf -`, with the reason in its comment; 109 lines before and after. Proof (P13's runs): with `cad/out/parts.json` dated 2026-12-16 (as `tar -xf` leaves it) `make_all.py` printed no `gen_views` line; dated today (as `-m` leaves it) it printed "gen_views: 67 parts, 16 s". |
| 15 | T03 / A04, `apply/drawings/REGENERATE.md` shows another spacing | P3 | closed | The comment on line 22 is now `# 9: "revision": "C"`, byte for byte what `grep -n '"revision"' drawings/layout.json` prints (string compare). 55 lines before and after. |
| 17 | The safety controller's production chip image not built | P9 (+ P21) | half closed: built, never run on a chip | Built in a scratch folder per `firmware/README.md`: pico-sdk tag 2.1.1 (commit `bddd20f9...`, fetched in 4 s), arm-none-eabi-gcc 13.2.1, cmake 3.28.3, `-DPICO_BOARD=pico2`, Release; picotool 2.1.1 built from its public server. cmake exit 0, make exit 0 (40 s), 0 compiler warnings, "check_image: no USB reset path, no test-only handler". Size: text 113,548 bytes, data 0, bss 13,440 (revision B: 109,044 bytes of flash). sha256: `risha_spine.uf2` `8f9707a0a6a2ee1a907f78ff80ad2ee64cc6c176208a798b2afd82251b92f122`, `.elf` `2f31772be2f2bb175e0fa9ce65e77aeccc894066847a5cbfee06135bcb6c2d26`, `.bin` `ff2eff2e369b63b5b2b7d71a850df0130dc04d8058c34f48e2e4198ec705f0ac`. **This image has never run on a chip**; nothing was measured on hardware, and its drivers are marked "untested on hardware". Nothing under `firmware/` changed (`git status` empty for it). The image is not kept; the log is `round6/evidence-open/chip_image_build.log`, and a dated note was added at the end of `apply/OPEN-ITEMS.md` line 224. Correction 2026-12-19: the log names the picotool the SDK built as "v2.3.2-develop", not 2.1.1 (section "Leftovers (after the review)"). |
| 18 | The denser head keep-out map not re-run on revision C | P14 | closed | Scratch copy: a fresh `build.py` (103 s, 67 + 24 parts, 0 invalid) then `keepout.py map` (722 s): 210 neck cells x 45 head settings = 9,450 tests. Compared with the safety controller's envelope (read from the spec, not changed): 72 neck cells and 26 head settings lie inside it, and all 1,872 of those tests are free; every blocked test is outside the envelope. Map (sha256 `ec960f69...`) and logs in `round6/evidence-open/`; `cad/out/` untouched; a dated note at the end of `cad/VERIFICATION.md` line 140 and of `apply/OPEN-ITEMS.md` line 244. |
| 21 | The desk-edge film clip ends at the stop | P15 | **stays open** | Not built. The plan's own proof cannot be met: the clip shows a head-on stop (0 degrees), and no stored result holds the back-off and sit for that case (the stored sequence `results/revc_pose_change.json` keeps only the worst case, at 88.75 degrees, whose back-off is 0 mm, so it would show no back-off). Recording the back-off also needs a recording hook added to the simulation code `sim/exp_revc.py`, and the clip is an output of the landed archive; this lane's rules stop a row that re-makes outputs. Left for the next simulation bundle, with a stored result for the clip's own case. |
| 22 | Installing the Python tools from the internet not tested | P16 | closed | 5.5 GB free at the start (gate 4 GB). With an empty package cache in scratch: "Resolved 60 packages", "Prepared 60 packages in 5.57s", "Installed 60 packages"; whole install 6.4 s on this line; 1,849,794,608 bytes in the cache; free disk 5.4 GB to 3.7 GB at the peak. Import line "2.8.0 4.0.1 5.2.2"; `uv pip freeze` equals the 60-line list exactly. With that environment first on `PATH`, on a scratch copy: 3D model check 32 PASS, 1 WARN, 0 FAIL (and 1 INFO); `views.py` exit 0; drawings `make_all.py` exit 0 with "gen_views: 67 parts" and check 155 passed, 0 failed; simulation step 10 "spec stamp: 0 of 52", report equal to the official one byte for byte, tests 52 passed, 2 xfailed. (My first drawings check in that copy failed because I had skipped `views.py`; in the guide's order it passed.) Environment and cache deleted. Log and freeze list in `round6/evidence-open/`. |
| 23 | Set-up guide lines in `brain/docs/RUN_ON_ROBOT.md` | P11 (+ P26) | **stays open** | Not built: `brain/` belongs to another engineer this round, and this lane may not touch it. P11 with P26 (statements with spec paths, no shell commands for parts not built) stays the plan for the brain team. |
| 25 | `integration/REPORT.md` still describes revision B | P10 | **stays open** | Not built: `integration/` belongs to another engineer this round. |
| 26 | `integration/VERIFICATION.md` C.0 records an early run | P10 | **stays open** | Not built, same reason. The newest whole-stack run on the official tree is now the mind side's `run_all.sh` ("ALL PASSED", `round6/ROUND-6-MIND.md` section 6). |
| 28 | The firmware record's newest round does not name its build | P9 (P21) | **stays open** | P21: nothing under `firmware/` is edited this round. For the firmware team's next round: name the landing's host Release build (ctest 187 of 187, 93 of 93 scenario runs) and this round's chip image. |
| 29 | Drawings: the 67-value hand spot check is revision B's | P12 | closed | Done again for revision C (new last section of `drawings/VERIFICATION.md`): each spec value read by its path, the expected text written by hand, a script confirmed it on the SVG. 66 of 67 agree; 8 rows have new revision C values. Row 29 differs: a new finding, see "New findings". |
| 30 | Drawings: the negative test is revision B's | P12 | closed | Scratch spec with height 310, `camera_bridge_board` renamed and revision "D", sheets not re-made: `check.py` exit 1, 136 passed, 21 failed (15 title blocks, the height text, the renamed part's text, layout revision, "407 checked, 2 differ", the parts list, the overall height). On the real spec before and after: 155 passed, 0 failed, 0 warnings. |
| 38 | The N05 decision text not read by a second checker | P7 (P23) | closed | Read: true for round 4's files and for the end-to-end runner; the paid-check-2 files were not opened by rule (`round6/SECOND-READ.md`). |
| 42 | `sim/SIM_REPORT.md` rows say "revision C candidate" | P6 | closed | "revision C candidate" now appears 0 times in `SIM_REPORT.md` (was 12): the row label is "off (earlier revision C draft)" and the text "the behaviour of the earlier revision C draft". Six rows of `revc_claims.json` changed, in their label only. Proof as row 9. |
| 43 | Z01, Z02 not read by a second checker | P7 | closed | Both true (`round6/SECOND-READ.md`). Z01 re-counted from `landing/paid1/state_frames.tar.gz`: 9,706 STATE frames, TALL 0. Z02 true as wording; the log it names sits in a folder this round may not open. |
| 44 | K21 to K24 not re-checked by someone else | P7 | closed | All four true (`round6/SECOND-READ.md`); the ledger script rebuilds the kept ledger byte for byte and every count on `apply/OPEN-ITEMS.md` equals its output. |
| 45 | A05 rewording not re-checked by someone else | P7 | closed | True: `design/rev-c/FOUNDER_DECISIONS.md` line 5 and `apply/LANDING.md` lines 10-11 say revision C is official; the page's generator check prints "page equals a rebuild from spec.json byte for byte", exit 0. |
| 48 | Drawings PNG and PDF byte-identity between runs | P13 | closed (measured) | Four `make_all.py` runs in scratch, each 155 / 0 / 0. Between two runs with the same inputs 78 of 79 files are identical (every SVG, PNG, thumbnail, `index.html`); only the PDF differs, in 10 bytes: its CreationDate and ModDate. Re-made part views differ only in the gzip header's time; the content is identical. Recorded in `drawings/VERIFICATION.md` and at the end of `apply/OPEN-ITEMS.md` line 239. |

## The 5 ms decision (row 5, P17)

**Decided by the lead, as the plan check accepted it: option B.** In the plan's words: "The robot's computer
(Raspberry Pi 5) is where the 5 ms is defined; the host tests stay as they are". The tests are unchanged, still
5 ms, still in every suite run, and still read by the same rule ("Known timing misses on this test machine" in
`apply/LANDING.md`); a new hardware item: run the three tests on a Pi 5 in weeks 1-2 and record the figures; a miss
there is a real failure of the robot's figure. It widens no limit and hides no miss.

The three tests are `brain/tests/test_round4_fixes2.py::test_n1...`, `test_round4_fixes3.py::test_w3...` and
`test_round4_fixes4.py::test_r1_r2...`.

Correction to the plan's evidence (P25): the plan said that alone and quiet the three tests "pass with room". That was
measured on the timed code outside pytest. Run alone with pytest on a quiet machine (`CHECK-PLAN.md`, evidence item 5),
n1 passed 5 of 5, w3 5 of 5, and r1_r2 17 of 20, with one recorded miss of 5.97 ms. **The Raspberry Pi 5 is likely
slower than this computer, so the hardware item may well fail; then the code must be made faster. The limit stays
5 ms.** For the records engineer: the plan also suggests a dated line at the end of `AFTER-LANDING.md` (the lead's
page); this lane did not edit that page. A dated note was added at the end of `apply/OPEN-ITEMS.md` line 249.

## New findings of this round

1. **Drawing sheet 03, head-pitch rule (new, minor).** The sheet shows "H2 up to 29 - 0.2 |H1| - 0.5 |H3|"; the spec
   says `H2_per_abs_H1` = 0.175. The drawing program rounds that cell to one decimal (`drawings/risha_draw/s03_joints.py`
   line 120), and the drawings check uses the same rounding, so it does not see it. Stricter than the spec, so not
   unsafe. Not fixed here (it re-makes the sheets). Class LEAVE: next drawings bundle.
2. **The plan's search for ledger references missed `apply/docs/REPORT.md`** (the ledger points to its lines 45, 49,
   81 and 86). P5 was built without moving them (above).
3. **`design/budgets.py` and `design/rev-c/budgets.py` now differ** (B206). Only the design check's program on the
   official tree changed; the landed bundle's copy is the record.
4. **The kept simulation archive and its 97-file hash list** no longer match two files of the official `sim/`
   (`SIM_REPORT.md`, `results/revc_claims.json`); recorded in `apply/PREPARED-OUTPUTS.md` and `sim/VERIFICATION.md`.
   The landing's step 10 still works: its `make_report.py` line writes both files again.

## Checks after the last change

| Check | Result |
|---|---|
| design check (`design/budgets.py`) | 583 PASS, 5 WARN, 0 FAIL; `budgets-report.txt` equals a fresh run byte for byte |
| founder page `--check` | "page equals a rebuild from spec.json byte for byte", exit 0 |
| documents check, on commit `2ae0e64` plus this lane's files | RESULT: PASS (1,028 figures, 0 FAIL); `test_check_docs.py` 68 passed |
| documents check, on `HEAD` (`4d427b8`, with the mind side) plus this lane's files | one FAIL, the mind side's hand-over: `docs/STATUS.md` says 1377 brain tests, the brain's record now says 1491 (`round6/ROUND-6-MIND.md` section 6); `test_check_docs.py` 67 passed, 1 failed (`test_clean_copy_passes`, that line only). Not caused by this lane; `docs/` is the records engineer's |
| drawings check | 155 passed, 0 failed, 0 warnings (official tree; `check-report.json` unchanged) |
| simulation | `make_report.py` "spec stamp: 0 of 52"; tests 52 passed, 2 xfailed |
| 3D model check | 32 PASS, 1 WARN, 0 FAIL on a fresh scratch build (P16); no 3D model file changed |
| cross-package check (`2ae0e64` plus this lane's files, with a configured host build and its generated headers) | 18 pass, 0 warnings, 0 failed |
| ledger | `apply/OPEN-ITEMS-build_ledger.py` rebuilds `apply/OPEN-ITEMS-ledger.tsv` byte for byte; every line of `apply/LANDING.md` and `apply/LANDING-MIND.md` it points to is unchanged |
| spec and limits | sha256 `design/spec.json`, `design/rev-c/spec.json` `7c9fa276442d3145...`; `protocol/limits.json` `9dc2e59be23aac36...`: unchanged |
| not run by this lane | protocol, firmware ctest, brain, persona, integration: their files are not touched by this lane, and the brain's timed tests were not to be run by it (the mind side's record gives their results) |

## Every file this lane changed (from `git status`)

| File | Row |
|---|---|
| `design/rev-c/apply/drawings/REGENERATE.md` | 15 |
| `design/rev-c/apply/LANDING.md` | 12 |
| `design/rev-c/apply/cad/REGENERATE.md` | 13 |
| `design/rev-c/APPLY.md` | 8 |
| `design/rev-c/apply/docs/REPORT.md` | 11 |
| `design/budgets.py` | 10 |
| `sim/report_text.py`, `sim/revc_claims.py` (generator), `sim/SIM_REPORT.md`, `sim/results/revc_claims.json` (generated), `sim/VERIFICATION.md` | 9, 42 |
| `design/rev-c/apply/PREPARED-OUTPUTS.md` (one dated paragraph at the end) | 9, 42 (P22) |
| `design/rev-c/apply/OPEN-ITEMS.md` (dated notes at the end of lines 224, 239, 242, 244 and 249; no line added) | 17, 48, 22, 18, 5 |
| `drawings/VERIFICATION.md` (end of line 72, new last section) | 29, 30, 48 |
| `cad/VERIFICATION.md` (end of line 140) | 18 |
| `design/rev-c/round6/SECOND-READ.md` (new) | 38, 43, 44, 45 |
| `design/rev-c/round6/evidence-open/` (new: `b206_plants_before.log`, `b206_plants_after.log`, `chip_image_build.log`, `keepout-map.json`, `keepout_map_run.log`, `keepout_map_compare.log`, `python_tools_install.log`, `python_tools_freeze.txt`) | 10, 17, 18, 22 |
| `design/rev-c/round6/ROUND-6-OPEN.md` (this page) | all |

## Every open item that stays open after this round

Update 2026-12-19: rows 23, 25, 26 and 28 and the new finding on drawing sheet 03 were closed after the review
(section "Leftovers (after the review)" at the end of this page) and are no longer listed here; row 21, the desk-edge
film clip, stays for the next simulation bundle.

Numbers are the rows of `PLAN-OPEN.md` section 2. Rows of the mind side (6, 16, 27, 31, 33, 34, 35, 37, 40, 41) were
worked on by the mind side this round; their outcome is in `round6/ROUND-6-MIND.md` and its review, not judged here.

| Row | Item | Class | Why it stays open |
|---|---|---|---|
| 1 | Nothing tested on hardware | NEEDS HARDWARE | buy the unmeasured parts and bench them (weeks 1-2) |
| 3 | The knock stays switched off | NEEDS HARDWARE | the week-7 bench measures the bill tip; then decision 35 |
| 4 | Backing off after being set down over an edge stays off (8.6 mm against 10 mm) | NEEDS HARDWARE | the week-7 edge bench; then decision 23 |
| 5 (new item) | The three 5 ms brain speed tests on a Raspberry Pi 5 | NEEDS HARDWARE | option B: run them on a Pi 5 in weeks 1-2; a miss there is a real failure and the code must be made faster; the limit stays 5 ms |
| 17 (rest) | The chip image has never run on a chip | NEEDS HARDWARE | flash it on a Pico 2 / the production board and bench the drivers |
| 20 | systemd unit and polkit rule for owner-added servers | NEEDS HARDWARE | testable only on a running Raspberry Pi OS |
| 55 | C1, head pitch end stop: servo bodies touch at +35 deg | NEEDS HARDWARE | commanded pitch stays -28 to +29 deg; check on the printed head |
| 56 | C2, the stop-button hole for a normally closed switch | NEEDS HARDWARE | no switch chosen yet |
| mind §8.3 | The robot may hear "or say no" at the end of its own question and cancel it | NEEDS HARDWARE | the safe direction; measurable only with the robot's microphones |
| 2 | 38 founder decisions, each at its safe answer | FOUNDER | any other answer is a spec change |
| 39 | The films: nobody has listened; brand words (F02); licence unread; the F01 re-encode measured by the lead only | FOUNDER | a person listens; counsel reads the brand rules and the licence |
| mind §8.1 | Native Gulf review of the new Arabic question | FOUNDER | a native speaker must review it before the founder hears it |
| 7 | B5, the part name `cliff_sensors_x4` for six sensors | LEAVE | a spec rename; with the next real spec change |
| 14 | T02b, a drawings check that compares the part views with `cad/out/parts.json` | LEAVE | changes the drawings count and the documents; the guide rule and `-m` (row 13) cover it |
| 19 | The phone pairing set-up program (setupd) | LEAVE | a security program of its own, several days with its own review |
| 21 | The desk-edge film clip does not show the back-off and sit | LEAVE | no stored result for the clip's own case; needs a recording hook in the simulation code; next simulation bundle |
| 24 | Pairing guide | LEAVE | written once setupd exists |
| 32 | Word limits of older graders (C01, C06) | LEAVE | the graders of frozen sets stay as they are; failures are counted apart (P24) |
| 36 | Smaller character points C04, C01 (C10 closed earlier) | LEAVE | character write-up and wording for the next character round (P24) |
| 46 | A 3D model rebuild does not give identical files (101 of 155 differ) | LEAVE | making it identical re-makes 155 outputs; matters only after a spec change |
| 47 | The comparison with the trees the outputs were made in cannot run | LEAVE | the trees are gone by design; recorded while they existed |
| 49 | M602 residual (two narrow cases of owner notes) | LEAVE | accepted by the brain team |
| 50 | Pieces of notes from an older brain | LEAVE | accepted |
| 51 | A spare file whose process number is reused within 60 s | LEAVE | accepted |
| 52 | Half-written line in the owner notices file | LEAVE | accepted and judged right |
| 53 | B201 residual, two design-file parts unguarded on purpose | LEAVE | accepted; the harness still shows exactly these 2 (x6, x9) |
| 54 | S10 and S13, a test aid no input reaches | LEAVE | accepted; moves nothing |
| 57 | Protocol points B-5, B-7, B-8 | LEAVE | open points in the spec; a spec change |
| 58 | Five other timing misses seen once under load | LEAVE | accepted, each with its run-alone command; no limit widened |
| 59 | Five checker rules of the documents check were loosened | LEAVE | a record; none hides a revision C failure |
| 60 | An early text search passed through the unseen set's folder (round 4) | LEAVE | a record |
| 61 | Older sweeps still run cases revision C refuses (information-only rows) | LEAVE | removing them re-runs the 2 h 45 min sweep |
| 62 | `wade_squat_sim.mp4` not re-rendered | LEAVE | Wade did not change |
| 63 | Paid check 1 tested no driving while tall | LEAVE | revision C forbids it; the firmware tests cover the refusal; no paid run for it this round |
| 64 | One run of the unseen set is not a stable pass rate; guests with the switch on not run | LEAVE | needs a paid run, not allowed this round (P24) |
| 65 | The 10 revision C protocol scenarios | LEAVE (closed in fact) | the landing ran 93 of 93 scenario runs; a stale bundle-report note |
| 66 | The "candidate" wording of A05 | LEAVE (closed in fact) | reworded; its second read is now done (row 45) |
| new | Spec decision 36 and its pages say "ends 8.94 mm" (the robot comes within 8.94 mm and ends 9.35 mm) | LEAVE | a spec wording change; with the next real spec change |
| mind §8.2, 8.4 to 8.9 | The phone page; review C03's second half; listening, proud and thinking still add up; the harness does not simulate the role wall; a background task can speak after a lock; readers inside the unseen sets; the older sets' word limits | LEAVE | as written in `round6/ROUND-6-MIND.md` section 8 |

## How this page was made

All commands ran on 2026-12-18 between 11:23 and 12:05 UTC, niced, one heavy job at a time, on scratch copies
made with `tar` or `git archive` (the unseen sets left out). Scripts, logs and the progress file are in the round 6
scratch folder `open/`; small evidence is in `round6/evidence-open/`. No git command that changes the repository was
run; no paid model call was made (USD 0); no background job is left running; scratch copies and builds were deleted.

## Fix round (2026-12-18, after the review `round6/CHECK-OPEN-6.md`, verdict "ready after fixes")

Written by the open-lane fix round. Each finding was checked again before acting. No limit, speed, time budget, spec,
limits file, safety-controller code, frozen set or hash a check reads was changed; no paid call (USD 0). Scripts and logs:
round 6 scratch folder `openfix/`.

- **Q01 (minor), fixed.** Checked: `landing/paid1/run_all.log` lines 104 and 173 (`tall_then_tuck`,
  `c_wheels_refused_in_tall`, both controllers agree) and `protocol/vectors.json` `scn_c_wheels_refused_in_tall` (wheel
  commands sent in TALL, expected refused) among the 31 scenario runs. Z01 now says the model-driven runs were never
  tall, and that the free steps did put the controller in TALL, two of them checking the wheel refusal:
  `AFTER-LANDING.md` line 40 and lines 128-129, `landing/PAID-CHECK-1.md` row (c), line 66 (156 and 88 lines, as before);
  a note added at the end of `round6/SECOND-READ.md`.
- **Q02 (minor), left for the records engineer, as planned.** Checked: `docs/check_docs.py` exits 1 with one failure only,
  "FAIL measured figure: STATUS.md: 'revision C, 1377 tests passed': brain test count (brain/VERIFICATION.md) is 1540 in
  the result files"; `test_check_docs.py` 67 passed, 1 failed (`test_clean_copy_passes`, on the same line). `docs/` was not
  touched by this lane. Row 11's "1,491" was the brain record's count when written.
- **Q03 (nit), fixed.** Checked: the map's head pitch grid is -28 / 0 / +33 (only -28 and 0 inside the allowed range) and
  its neck grid misses the edges N1 -46 and N2 +10. "For the founder" (line 19) now says "all 1,872 sampled positions
  inside the allowed range".
- **Q04 (nit), fixed.** `design/budgets.py`: retention written as anything but a record is now one spec-field FAIL
  ("brain.retention must be a record, is str"), and an empty record names its four missing fields. Planted in a private
  copy: before, text and a list each stopped the script with a Python error; after, 1 FAIL line each, exit 1; empty
  record 4 FAIL lines; missing retention 10 ordinary FAIL lines (unchanged, accepted by the review). On the real spec
  the output equals `budgets-report.txt` byte for byte (583 PASS, 5 warnings). `design/rev-c/budgets.py` is unchanged.
- **Q05 (nit), no change.** Checked: `apply/docs/REPORT.md` line 5 says in its own brackets that it was added in round 6.
- **G01 (films, nit), not done here; for the lead.** Checked: both adopted Arabic films have 0.128 at 2.00 s (about
  3 ms), a quarter of the English burst; the credits page's "no burst of the kind" says too much. No film was re-made;
  what needs doing (reword the credits page, add 2.00 s to the listening check) is written under "Response" in
  `CHECK-films-2.md`.

After these edits: design check "RESULT: PASS (no failures; 5 warnings listed above)", 583 PASS; founder page
`--check` exit 0; documents check fails only at the brain count line above; spec `7c9fa276...`, limits `9dc2e59b...`.

## Leftovers (after the review)

Leftovers of the open list that the lead decided to do in round 6 after all. One row per item; other rows may follow.

| Item | State | Proof |
|---|---|---|
| Drawing sheet 03, head-pitch rule ("New findings" 1; row 29 of the hand check in `drawings/VERIFICATION.md`) | **closed** (2026-12-18) | Sheet 03 now prints "H2 up to 29 - 0.175 \|H1\| - 0.5 \|H3\|", the spec's 0.175 (`risha_draw/s03_joints.py` line 120 rounded it to one decimal). A search of all 407 spec texts on the 15 sheets found 6 more spec figures printed with too few digits, all corrected: stand pitch 7.01 (printed 7) and tall pitch 12.76 (printed 12.8) on sheets 01 and 05, skeg clearance 11.36 and 13.28 (printed 11.4 and 13.3) on sheet 05; 22 CAD measurements shown to 0.1 mm stay as they are (measurements of the model, not spec figures). New check 4c in `drawings/check.py` ("spec figures printed with every digit of spec.json: 363 checked, 0 shorter or different"): the drawings check is now **156** passed, 0 failed, 0 warnings (was 155); on the old sheets it fails with all 7 texts; the negative test still fails as it should (136 passed, 22 failed). Regenerated with `make_all.py`: only sheets 01, 03 and 05 (SVG, PNG, thumbnail), the PDF, `sheets.json` and `check-report.json` changed. Hand check 67 of 67 (row 29 agrees; rows 7, 31, 32 written again to the full figures). Record: last section of `drawings/VERIFICATION.md`. Spec, revision C spec and `protocol/limits.json` unchanged; no landing-day record changed. `docs/STATUS.md` line 22 still says 155, so the documents check now also reports that line until the records step updates `docs/`. |
| Row 28: the firmware record's newest round does not name its build | **closed** (2026-12-19) | New section C.5 at the end of the revision C part of `firmware/VERIFICATION.md` (30 lines added, none changed). It names the landing's host build (Release with the memory-error detectors on, `RISHA_SANITIZE:BOOL=ON`; ctest "100% tests passed, 0 tests failed out of 187", 36.62 s; host smoke passed; "93 of 93 scenario runs passed": `landing/landing.log` lines 225-236 and 255, `landing/LANDING-RECORD.md` line 29) and round 6's chip image (pico-sdk 2.1.1 `bddd20f9...`, arm-none-eabi-gcc 13.2.1, cmake 3.28.3, pico2, Release; text 113,548, data 0, bss 13,440; the three sha256 of row 17; CHECK-OPEN-6.md's rebuild: same `.uf2` and `.bin` bytes) and says plainly that the image has never run on a chip. The full-suite row was left as it is on purpose: `docs/check_docs.py` (`_fw_suite`) and two tests in `docs/test_check_docs.py` read that row, and a new round put in front of it would make one of those tests unable to fail. Hash search: no check reads a hash of the file (the only hash lists naming it, `apply/firmware/base.sha256` and `apply/protocol/base.sha256`, hold the pre-landing `3fad7c72...`, the bundle's base; the file was already `f0d2fccf...` before this edit). No file under `firmware/` changed since the landing commit (`git log -- robot/firmware`). **Correction to row 17:** the build log says the SDK found no installed picotool 2.1.1 and built one from source that reports itself as "picotool v2.3.2-develop" (`evidence-open/chip_image_build.log` lines 79-80 and 293), not "picotool 2.1.1"; C.5 gives the log's words. The image bytes are unaffected (the review rebuilt the same `.uf2`). |
| Rows 25 and 26: `integration/REPORT.md` describes revision B; `integration/VERIFICATION.md` C.0 records an early run | **closed** (2026-12-19) | `integration/REPORT.md`: a new first section "Current state, 2026-12-19: revision C" (28 lines) says revision C is the current state, that everything below it is the revision B record, and gives the whole free runs on the revision C files with their sources: the landing's ALL PASSED (`landing/run_all.log` line 214: ctest 187 of 187, 31 of 31, protocol 334, persona 99, brain 1377, integration 72 and 72, cross-package 18 pass, 82 of 82 agree; slowest sit after a lost brain 989.7 / 969.1 / 1282.5 ms, lines 188, 199, 209) and round 6's runs (`CHECK-MIND-6.md` "Sixth review": ALL PASSED, brain 1857, persona 120, integration 73 and 73, 981.7 / 974.4 / 1283.8 ms; `ROUND-6-MIND.md` "Fix round 6", "Checks": every step passed but the brain count step, then brought to 1963); the heading "latest figures" became "latest figures of revision B". `integration/VERIFICATION.md`: one dated update paragraph under the heading of section C naming those runs and their records; no table changed (the documents check reads C.0's table, so its figures and STATUS.md's quotes are untouched). A script found every figure typed in its named source. The paid end-to-end run of round 6 part 2 (another engineer's step, which ended at 05:35 UTC) is not cited: its record was not written yet. |
| Row 23: set-up guide lines in `brain/docs/RUN_ON_ROBOT.md` | **closed** (2026-12-19) | New last section "Revision C target (from the spec; not built yet)" (41 lines), as P11 with P26: its first lines say the prototype's commands above stay the ones to run and that no robot has been built; it has no shell commands; eight points (users incl. `setup` and `mcp`; the encrypted data partition and `/var/lib/risha/memory/`; the prototype caveat, signed boot not locked; the key file written by `setup`, readable by `risha`; the policy files owned by the setup user; the server unit and polkit rule, still open as row 20; the lost-robot list; the factory reset), each with its spec path. Proof: `spec_lines.py` (round 6 scratch folder `leftovers/`) prints each quoted spec path's value and finds all 37 key phrases of the section in the spec: RESULT PASS. No test or check reads this guide (searched: none of the brain's scripts or tests, nor `docs/check_docs.py`). The existing lines of the guide are unchanged. |
| Checks after these edits (2026-12-19, 05:39 to 05:42 UTC) | - | cross-package check `integration/tools/cross_check.py --build` (a configured host build with its generated headers): 18 pass, 0 warnings, 0 failed; the 24 light integration tests that copy the files it reads: 20 passed, 4 skipped (they need the built host); `design/budgets.py`: RESULT: PASS (5 warnings); founder page `--check` exit 0 ("page equals a rebuild from spec.json byte for byte"); drawings `check.py`: 156 passed, 0 failed, 0 warnings, `check-report.json` unchanged; `docs/check_docs.py`: RESULT: FAIL with exactly two lines, both the status page's counts left for the records step (drawings 155 against 156; brain 1377 against 1963), and `test_check_docs.py` 67 passed, 1 failed (`test_clean_copy_passes`, on those two lines; both firmware-row tests pass); sha256 `design/spec.json` and `design/rev-c/spec.json` `7c9fa276...`, `protocol/limits.json` `9dc2e59b...`: unchanged. Not run: the brain suite, `integration/run_all.sh`, `make_figures.py --check` (it rebuilds and runs ctest; the generated block of `firmware/VERIFICATION.md` is untouched, `git diff` shows only added lines). USD 0. |
