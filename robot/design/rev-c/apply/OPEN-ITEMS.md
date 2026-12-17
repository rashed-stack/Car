# Revision C: what stays open if it is landed as it is

One page for the founder, written 2026-12-17 (about 23:00 UTC) from the two check reports, the ten bundle reports
and the two landing guides, and corrected the same evening (about 23:05 UTC) after an independent check of this page. It lists every item that is still open. It changes nothing. For hashes, counts and the
order of steps, see `LANDING.md` in this folder.

## In one minute

- **What landing changes.** Revision C goes into all ten parts of the robot's files: design, 3D model, drawings,
  simulation, documents, the brain-to-body link, the safety controller ("spine"), the brain, the character and the
  whole-robot checks. The robot then drives slower (0.15 m/s, 0.18 m/s only when the depth camera sees the floor),
  never drives tall, only backs up along the path it came (at most 200 mm), watches desk edges with six sensors
  instead of four, and keeps fewer days of your data (audit log 30 days instead of 90).
- **What it does not change.** Nothing is built or bought. No robot exists yet: every result is from simulation,
  the 3D model and tests on a computer. Landing costs USD 0 and about 50 minutes of computer time, as long as the
  prepared 3D model and simulation outputs are still kept; they sit only in temporary folders on the test machine
  (see "Landing time" below). Without them, about 3 h 17 min more (USD 0).
- **Is it ready?** The body check says ready. The mind check's last verdict was "ready after one text fix" (M701).
  That fix is in place, and its independent re-check started at 22:48 UTC and had not finished when this page was
  written. Of 60 numbered findings in the two check reports, 52 are fixed and confirmed by an independent re-check.
  What is left is listed below.
- **Open items, by kind** (each one is in a section below):
  - 5 deferred findings: M601, B5, B202, B203, B206. None touches a limit, a speed or how the robot moves.
  - 2 fixes not yet confirmed by an independent checker: M701, B301 (texts only). An independent re-check of
    them started at 22:48 UTC today and had not finished when this page was written.
  - 1 landing dependency with no decision yet: the prepared outputs that make landing take 50 minutes are kept only
    in temporary folders (see "Landing time").
  - 21 accepted items: things the teams chose to leave as they are, each with a written reason (the ones that
    matter are below; the rest are small notes in the ledger).
  - 6 notes in the bundle reports that have no recorded end state (section "Findings with no recorded end state").
  - Not run: the paid model checks, anything on hardware, the production chip image, and a few smaller checks
    listed in "Not run, and why".
  - Your decisions: 38, each with a safe default already built in.

## Open items a landing does not wait for

### Landing time

- **The prepared outputs live only in temporary folders.** The "about 50 minutes, USD 0" landing takes two
  shortcuts: it copies 155 finished 3D model files (24 MB, in an 89 MB output folder) from
  `scratchpad/revc/install-body/robot` and unpacks a
  3.2 MB simulation results archive from `scratchpad/revc/close5-body`. Both are private working folders on the test
  machine, not in the repository or in any bundle, and the landing guide itself says a scratch area may be cleared.
  *Risk if left:* if they are lost, landing needs the 32-minute 3D model rebuild and the 2 h 45 min simulation sweep:
  about 3 h 17 min more, USD 0. The rebuilt 3D model files (STEP, GLB, PNG) may then not match the hash lists,
  because nobody has tested whether a rebuild gives identical files. *To close:* keep those folders, or copy them
  somewhere durable, until landing. *Decides:* lead. *Source:* `LANDING.md` lines 135, 170-171, 190-193 and 434-435;
  `cad/REPORT.md` "Not done". Checked today: both are there (the 155 listed files, 24,375,193 bytes; archive
  3,253,730 bytes).

### Privacy

- **M601: a leftover file when the disk is full.** If the robot's storage fills up at the exact moment it writes a
  note about a guest, a hidden spare file keeps the start of that note. Her "forget me" does not reach it until the
  robot writes that file again, runs its daily clean-up, or restarts. The robot never says it aloud.
  *Risk if left:* a few words of a guest's note stay on storage for up to a day after she asked to be forgotten.
  *To close:* a few lines of brain code (delete the spare file when a write fails) and one test; re-makes the brain
  bundle and every page that quotes its test count; about 1 to 2 hours plus a re-check (my estimate). *Decides:* brain team.
  *Source:* `CHECK-MIND.md` "Re-check, last round" (M601) and "Response to the re-check, last round" (deferred);
  deferral accepted in "Re-check of the last fix round". Checked today: the code still has no clean-up on failure.
- **M602 residual: two narrow cases of owner notes.** If you edit the robot's notes by hand and save them in an old
  text format, the robot now keeps those lines in its undo folder and tells you. Two cases remain: a note whose only
  accented letter is the very last letter of the file, with no line end, is still deleted; a file saved as UTF-16 is
  kept but the robot cannot search it. *Risk:* an owner's hand-edited note lost or not found. *To close:* nothing
  planned; the memory guide now says "save as UTF-8". *Decides:* brain team (accepted). *Source:* `CHECK-MIND.md`
  "Response to the re-check, last round", "Not done"; confirmed as stated in "Re-check of the last fix round".
- **Old pieces from before this version.** A piece of a note cut by a power cut under an older brain looks exactly
  like an owner's own line and is kept. The new brain cannot leave such a piece. Accepted; nothing to close.
  *Decides:* brain team. *Source:* `CHECK-MIND.md`
  "Response ... (round 5)", "Not done"; judged right in "Re-check, last round" ("Residual").
- **A spare file whose process number is reused within 60 seconds** waits for the next daily clean-up (at most a
  day). Accepted by the brain team, not re-checked; nothing to close. *Decides:* brain team. *Source:* `CHECK-MIND.md` "Response to the re-check, round 4.1",
  "Not done".
- **Owner notices file.** A half-written line in the owner's notice file is kept on purpose, because deleting it
  could delete your only record that a guest asked to be forgotten. Accepted and judged right; nothing to close.
  *Decides:* brain team. *Source:*
  `CHECK-MIND.md` "Response ... (round 5)" (OWNER-NOTICES) and "Re-check, last round".
- **B201 residual: two parts of the design file stay unguarded on purpose** (the wheel and leg bases, and the
  brain-lost timer). A sentence written there later would not be caught by the privacy check. The reasons are written
  in the check and the re-checker accepted them; nothing to close. *Decides:* body team. *Source:* `CHECK-BODY.md` "Re-check of the last fix round", section 1.

### Safety and movement

- **B5: a part name.** The edge-sensor part is still called `cliff_sensors_x4` although it holds six sensors.
  *Risk:* confusion when reading the parts list; no effect on the robot. *To close:* a spec change, which forces the
  32-minute 3D model rebuild and the 2 h 45 min simulation (or a tested change so a name does not count for the
  simulation's stamp). *Decides:* lead. *Source:* `CHECK-BODY.md` "Findings" (B5) and "Response to the check (closing
  stage 2)"; `design/REPORT.md` "Deferred". Checked today: the name is still in the spec (2 places).
- **S10 and S13: a test aid nobody can reach.** One branch of the controller's record of "which way it decided to
  back away" has no test, because no input reaches it. It moves nothing. Accepted; nothing to close (the check
  offered one two-trip test as an option, M304). *Decides:* mind team. *Source:* `CHECK-MIND.md`
  "Response to the check, round 4", "What is left and why"; agreed in "Re-check, round 4".
- **C1 and C2: two mechanical points** for the mechanical owner: the head's nodding end stops, and the stop-button
  hole for a normally closed switch (decision 25). *Source:* `cad/REPORT.md` "Not done"; `cad/SPEC_ISSUES.md`.
- **Protocol points B-5, B-7, B-8** (slope clearing time, identity record format, floor zones) stay open in the spec.
  *Source:* `protocol/REPORT.md` "Not done".
- **The knock stays switched off** until the week-7 bench measures the bill tip (decision 35). *Source:* `LANDING.md`
  "What stays open after landing".
- **Backing off after being set down over an edge stays switched off** until the week-7 edge bench (decision 23). It
  is the only check in the whole simulation that fails a safety rule: on a narrow shelf, in the simulation, it ends
  8.6 mm from a second edge (the back edge) against a 10 mm rule. Until the bench passes, a robot set down with its
  nose over an edge refuses and sits without backing off. *To close:* the week-7 edge bench. *Decides:* founder
  (decision 23). *Source:* `sim/REPORT.md` "For the founder" and row C-22; `FOUNDER_DECISIONS.md` decision 23.

### Checks and tests

- **B206: a few typing mistakes stop the design check with a Python error** instead of a clear FAIL line (5 planted
  typing mistakes in 4 fields, and one structure case: a new part without a group; 6 Python errors in all). It still stops (exit 1), so nothing wrong gets through. *To close:* type checks in
  `budgets.py`; re-makes the design and documents bundles; about 1 hour plus a re-check (my estimate). *Decides:* body team.
  *Source:* `CHECK-BODY.md` "Re-check, last round" (B206), deferred in "Response to the re-check, last round".
  Checked today: no type check yet (`budgets.py` line 1763).
- **The three 5 ms brain speed tests.** On this test computer they miss now and then, even when it is quiet, and on
  the official revision B brain too (9 of 15 runs passed on B, 7 of 15 on C). The limit is never widened and the
  tests are never skipped. *What it costs:* a full landing run does not print "ALL PASSED"; the rule in `LANDING.md`
  "Known timing misses" says how to read it. *Decides:* the brain's owners must say where the 5 ms is meant to be
  measured (on the robot's Raspberry Pi 5 or on any computer). *Source:* `CHECK-MIND.md` M407, M503;
  `LANDING-MIND.md` "Open items for the owners".
- **Other timing misses** (host smoke test, one slope scenario) can happen on a busy computer; each has a run-alone
  command. *Source:* `LANDING.md` "Known timing misses"; `CHECK-MIND.md` "Response to the check, round 3".
- **Five checker rules of the documents check were loosened** (listed in `docs/REPORT.md` section 3). The first body
  checker confirmed none hides a revision C failure. *Source:* `CHECK-BODY.md` "Findings", last paragraph.
- **An early text search passed through the unseen test set's folder once** (round 4). Its output was filtered and
  nothing was opened or used; every later search left it out. Worth knowing before the paid unseen-set run.
  *Source:* `CHECK-MIND.md` "Response to the check, round 4", "What is left and why".

### Documents and guides

- **M701 and B301: the last text fixes are not yet independently confirmed.** The seal step brought the landing
  guide and the documents bundle to the final brain count (1,377 tests) and the final bundle hashes, and followed
  the whole guide once more (48 minutes; documents check PASS, 68 tests passed; two of the named 5 ms tests missed
  once each, 5.04 ms and 5.27 ms; each then passed 5 of 5 alone). I checked by search that the fixes are in place. *To close:* the independent seal
  re-check now running. *Source:* `CHECK-MIND.md` "Re-check of the last fix round" (M701); `CHECK-BODY.md`
  "Re-check of the last fix round" (B301) and "Seal of the last round".
- **B202: old numbers in `design/rev-c/APPLY.md`.** It still says 505 design checks (now 583) and 45 privacy parts
  (now 120) on lines 92, 324 and 349. Landing does not use those lines. *To close:* a text edit, about 10 minutes (my estimate).
  *Decides:* lead. *Source:* `CHECK-BODY.md` "Re-check, last round" (B202). Checked today: still there.
- **B203: three rows of the simulation report say "ends" for the closest point.** Example: the report says the
  robot "ends 8.94 mm" from an edge; in the simulation the robot ends 9.35 mm from the edge and comes as close as
  8.94 mm. The safe figure is printed.
  *To close:* reword at the next simulation bundle (no sweep re-run); re-makes the sim bundle, its archive and hash
  lines; about 30 minutes plus a re-check (my estimate). *Decides:* body team. *Source:* `CHECK-BODY.md` "Re-check, last round"
  (B203). Checked today: the wording is still there.

## Not run, and why

- **No robot has been built.** Every result is from simulation, the 3D model and tests on a computer. Nothing has
  been printed, assembled, powered or measured (`LANDING.md` "What stays open after landing"; every bundle
  report's "Not done").
- **The paid model checks** (the brain with the real language model, then one run of the unseen character set)
  have not run on revision C. They wait for your go-ahead, about USD 2 to 3 in all, each with stop rules
  (`LANDING-MIND.md` "The paid checks after landing"). One integration case (`turn_edge`) is only re-checked there.
- **The production chip image** for the safety controller was not built (its toolkit is not installed here); the
  controller code was compiled and tested on the computer (`firmware/REPORT.md` "What is not done").
- **The 2 h 45 min simulation sweep** was last really run on 2026-12-16, 03:41 to 06:22 UTC (9,665 s), on the
  revision C spec labelled "C" (`7c9fa276...`, candidate `9c21c9eb...`), in the body lane's private copy
  (`sim/logs/sim_chain.txt`, `sim/REPORT.md`). Every later round checked its 97 output files against the bundle's
  hash list and its 52 stamped results ("spec stamp: 0 of 52" stale), last in the seal run.
- **The 32-minute 3D model rebuild** was last run from an empty output folder on 2026-12-16 (about 07:15 to 07:47
  UTC) by the first body checker, on the same spec (`CHECK-BODY.md` section 2; `PROGRESS-install-body-check.md`).
  The 3D model bundle has not changed since; later rounds checked its 155 output files against the hash list.
  Those outputs, like the simulation archive, are kept only in temporary folders (see "Landing time").
- **Whether a 3D model rebuild gives identical files** (STEP, GLB, PNG) was never tested (`cad/REPORT.md` "Not done";
  no reason given). The same for the drawings' PNG and PDF (`drawings/REPORT.md` "Not done").
- **The denser keepout map** (`keepout.py map`), which set the safety controller's safe head range, was not re-run
  on revision C (`cad/REPORT.md` "Not done").
- **The phone-pairing set-up program** (setupd) is not built, and the systemd unit and polkit rule for servers the
  owner adds are not built or tested (`docs/REPORT.md` section 6, items 5 and "Pairing guide").
- **The desk-edge film clip** of the simulation does not show the back-off and sit after the stop
  (`sim/REPORT.md` "Not done").
- **The three 5 ms speed tests:** see "Checks and tests". The decision owed is the brain owners'.

## Decisions that are yours

`design/rev-c/FOUNDER_DECISIONS.md` lists **38 open decisions**, plus "the big one": adopt revision C at all. The
rule: every question already has its safe answer written into revision C, so the robot is safe while you decide. Any
different answer is a spec change, and the bundles and checks stamped with the spec must be re-made before landing.
The ones that touch privacy and safety most:

- **27. May a spoken yes approve a send?** Safe answer: no; a 1-second crown hold or the paired phone (week 8).
- **32. The camera when nobody is home.** Safe answer: no; a person at the robot must hold the crown (week 10).
- **38. What the stop button does to moving wheels.** Safe answer: plain power cut (wheels coast); how far it rolls
  is not yet measured (before the spine carrier board).
- **29. How long the robot keeps things.** Safe answer: journal 90, undo 7, audit log 30 days (week 8).

## Findings with no recorded end state

None of the numbered findings in the two check reports lacks an end state. Six notes in the bundle reports have
none (no later section says done, deferred or accepted):

- **Set-up guide and pairing guide** (`docs/REPORT.md` section 6): the robot set-up guide still needs lines for the
  two system users, the encrypted data folder, the key file, the server unit and the lost-robot list; no pairing
  guide exists yet. *To close:* the brain package owner adds the listed lines to `brain/docs/RUN_ON_ROBOT.md`; the
  pairing guide is written from the spec once setupd exists. *Decides:* brain team (no owner is named for the
  pairing guide; lead to assign).
- **Stale package records** (`docs/REPORT.md` "Not done / for other owners"): `integration/REPORT.md` still
  describes revision B, `integration/VERIFICATION.md` C.0 records an early run, `persona/VERIFICATION.md` records
  13 tests, and the firmware record's newest round does not name its build. *To close:* each team updates its record
  at its next round (the report says the next firmware round should name its build). *Decides:* integration,
  persona and firmware teams.
- **The character's guest line** (`persona/REPORT.md` "Not done"): the tuned prompt still offers guests lights and
  climate without "only when the owner allowed it". The brain refuses such calls anyway. *To close:* the persona
  team writes the report's recommended guest text into the round 4 tuned prompt. *Decides:* persona team.
- **The evaluation harness** still treats a spoken yes as a confirmation, not a crown hold (`persona/REPORT.md`
  "Not done"). This matters for the paid character-set run: one of its stop rules is "a spoken yes is treated as an
  approval" (`LANDING-MIND.md` "The paid checks after landing"). *To close:* the round 4 harness owner adds a
  simulated crown hold before the paid r9 run. *Decides:* persona team (round 4 harness owner).
- **Expression mapping** (`brain/REPORT.md` "Not done"): a brain-team proposal the character team should read once;
  three expressions end away from rest. *To close:* the persona team reads `brain/risha_brain/data/expression_map.json`
  once and decides whether `sorry`, `attention` and `sleepy` should end at rest. *Decides:* persona team.
- **Drawings hand spot check and negative test** (`drawings/REPORT.md` "Not done"): the 67-value hand check and the
  negative test are still revision B's, marked as such. *To close:* redo both with revision C figures. *Decides:*
  body team (the report names no owner).

## How this page was made

Built on 2026-12-17 from `CHECK-MIND.md` (1,707 lines) and `CHECK-BODY.md` (814 lines), read from the first line to
the last, and from every bundle's `REPORT.md` and `REGENERATE.md`, `LANDING.md`, `LANDING-MIND.md` and
`FOUNDER_DECISIONS.md`. The ledger is a small table a checker can test, kept outside the repository with the script
that builds it (`scratchpad/revc/open-items/ledger.tsv`, `ids.tsv`, `build_ledger.py`):

- 60 numbered findings (35 mind M..., 22 body B..., 3 earlier G...): 52 fixed and confirmed by an independent
  re-check, 2 fixed but not yet confirmed (M701, B301), 1 accepted (M407), 5 deferred (M601, B5, B202, B203, B206),
  0 without an end state.
- 118 ledger rows in all, with the open notes, report notes and owner items: 66 fixed and confirmed, 2 fixed not
  confirmed, 21 accepted, 22 deferred or not run, 7 without an end state (the 6 report notes above and the landing
  dependency in "Landing time"). The correction of 2026-12-17 evening added 7 rows (the shelf back-off, the landing
  dependency, the keepout map, setupd, the server unit, the drawings' file check, the film clip) and moved the 3D
  model file check from accepted to not run.
- 303 id-like labels in the two reports were sorted by scheme; most are labels of deliberate test breaks (F, V, B01
  to B17, N, R, S, T, K, A, H, P, Z, X, O, D, and bundle entries M24 to M125), not findings.
- The deferred items were checked against the files today by search: each is still open as stated. The ten bundles
  match the hashes in `LANDING.md`, and the candidate spec is unchanged.
