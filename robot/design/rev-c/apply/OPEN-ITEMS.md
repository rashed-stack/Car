Update 2026-12-18: revision C was adopted and landed on the official files; see design/rev-c/ADOPTION.md and design/rev-c/landing/LANDING-RECORD.md. The text below is the record as it was written.

# Revision C: what stays open if it is landed as it is

## Update after landing (2026-12-18)

Added on 2026-12-18, after the landing. Today closed these entries of this page:

- **The landing itself.** Revision C was landed on the official files on 2026-12-18 (steps 0 to 13, every result as
  promised): `../landing/LANDING-RECORD.md`. Two independent checks say "landed" (`../landing/CHECK-TWIN.md`,
  `../landing/CHECK-AUDIT.md`), and the re-check of the fix round says "landed after fixes" (`../landing/CHECK-FIX.md`).
- **The paid model checks** ("Not run, and why"). Paid check 1, the brain end to end with the real model (one run, in simulation): 7 of 7
  scenarios and the 2 extra ones passed (`turn_edge` included), no stop rule fired, USD 0.0083:
  `../landing/PAID-CHECK-1.md`. Paid check 2, one run of the unseen set r9: 58 of 121 passed (47.9 percent), no stop
  rule fired, USD 2.31: `../landing/PAID-CHECK-2.md`.
- **The evaluation harness's spoken-yes shortcut** ("Findings with no recorded end state"). The harness now approves
  only by a crown hold, the phone, or a spoken yes for forgetting a note, with two counters that must be 0:
  `../landing/ROUND-5.md` item 1; reviewed "READY" in `../landing/CHECK-ROUND-5.md`.
- **The character's guest line** (same section): lights, climate and scenes only when the owner has allowed guests,
  in `persona/system_prompt.md` and the tuned bundle: `../landing/ROUND-5.md` item 2; `../landing/CHECK-ROUND-5.md`
  section 4.
- **The expression-map reading** (same section): the character team read it and decided (`sorry` should end at rest;
  `attention` and `sleepy` must not add up when repeated); the change itself is a proposal for a brain round:
  `../landing/ROUND-5.md` item 3.

The rest of this page stands as it was written on 2026-12-17 (with the corrections of the early hours of 2026-12-18
it names). What is open after today, with the new findings of round 5 and of the unseen run: `../AFTER-LANDING.md`.
The ledger files beside this page were not changed.

## Update after round 6 (2026-12-18)

Added on 2026-12-19, after round 6 (2026-12-18 and 2026-12-19). Round 6 closed these entries of this page; the
evidence is in `../round6/ROUND-6-OPEN.md` (rows of `../round6/PLAN-OPEN.md`) and `../round6/ROUND-6-MIND.md`:

- **Privacy:** M601, a leftover file when the disk is full (mind side, G5 (c)).
- **Safety and movement:** none closed; the knock, the back-off over an edge, C1 and C2 stay open.
- **Checks and tests:** B206, a clear FAIL line instead of a Python error (row 10); the three 5 ms brain speed tests,
  decided: the limit is defined on the Raspberry Pi 5, the host tests stay as they are, and running them on a Pi 5 is
  a new hardware item (row 5, option B; the limit stays 5 ms).
- **Documents and guides:** B401 (row 11), B202 (row 8), B203 (row 9).
- **Not run, and why:** the production chip image is built (row 17; it has never run on a chip); the drawings' PNG and
  PDF were measured between runs (row 48); installing the Python tools from the internet (row 22); the denser keepout
  map on revision C (row 18). Still not done: the phone-pairing program and the systemd unit and polkit rule (rows 19
  and 20), the desk-edge film clip (row 21).
- **Findings with no recorded end state:** the robot set-up guide lines (row 23; the pairing guide waits for the
  pairing program); the stale package records of integration, persona and firmware (rows 25 to 28); the expression
  mapping, built by the brain (mind side, G4); the drawings' hand spot check and negative test (rows 29 and 30).
- **The lead's own corrections K21 to K24** were read by a second checker and found true (row 44,
  `../round6/SECOND-READ.md`).

What is open after round 6, with who decides and what it needs: `../ROUND-6.md`, "What stays open". The rest of this
page, and the ledger files beside it, are unchanged; this section moves the lines below it 25 lines down, so a line
number of this page that an earlier record gives (from line 30 on) is now 25 higher.

One page for the founder, written 2026-12-17 (about 23:00 UTC) from the two check reports, the ten bundle reports
and the two landing guides, corrected the same evening (about 23:05 UTC) after an independent check of this page, and
brought up to date on 2026-12-17 (about 23:58 UTC), after the independent re-check of the seal had finished and the prepared outputs
had been put in the repository, and again on 2026-12-18 (about 00:17 UTC), after the independent re-check of the kept
outputs (findings K01 to K07), and a last time on 2026-12-18 by the lead, after the second check of the kept outputs
(verdict "ready"; wording notes K21 to K24). It lists every item that is still open. It changes nothing. For hashes, counts and the
order of steps, see `LANDING.md` in this folder.

## In one minute

- **What landing changes.** Revision C goes into all ten parts of the robot's files: design, 3D model, drawings,
  simulation, documents, the brain-to-body link, the safety controller ("spine"), the brain, the character and the
  whole-robot checks. The robot then drives slower (0.15 m/s, 0.18 m/s only when the depth camera sees the floor),
  never drives tall, only backs up along the path it came (at most 200 mm), watches desk edges with six sensors
  instead of four, and keeps fewer days of your data (audit log 30 days instead of 90).
- **What it does not change.** Nothing is built or bought. No robot exists yet: every result is from simulation,
  the 3D model and tests on a computer. Landing costs USD 0 and about 50 minutes of computer time. The prepared 3D
  model and simulation outputs that make it that short are now kept in the repository, so this no longer depends on
  temporary folders on the test machine (see "Landing time" below).
- **Is it ready?** Yes, as far as tests on a computer can show. The independent re-check of the seal (2026-12-17,
  22:48 to 23:50 UTC) followed the whole landing guide on a fresh copy of the official files with all ten bundles and
  gave the verdict "ready": every promised result came out, the last two text fixes (M701, B301) are closed, and the
  seal changed texts only. The independent re-check of the kept outputs (2026-12-17 23:59 to 2026-12-18 00:10 UTC)
  then found that a landing works with only the repository, and asked for seven small text fixes (K01 to K07), made
  on 2026-12-18. A second check then confirmed all seven (verdict "ready") and left four wording notes (K21 to K24),
  which the lead corrected by hand; nobody else has re-checked those four. Of the 72 numbered findings in the two
  check reports, 61 are fixed and confirmed by an independent re-check, 4 (K21 to K24) are fixed but not re-checked by
  someone else, 1 is accepted and 6 are deferred. What is left is listed below. Nothing has run on a robot.
- **Open items, by kind** (each one is in a section below):
  - 6 deferred findings: M601, B5, B202, B203, B206, B401. None touches a limit, a speed or how the robot moves.
  - 4 small wording fixes made by the lead on 2026-12-18 and not re-checked by someone else (K21 to K24, about the
    kept outputs; see "Landing time"). The kept outputs, the landing guide's fallback and the seven earlier text
    fixes (K01 to K07) are confirmed by independent checks.
  - 21 accepted items: things the teams chose to leave as they are, each with a written reason (the ones that
    matter are below; the rest are small notes in the ledger).
  - 6 notes in the bundle reports that have no recorded end state (section "Findings with no recorded end state").
  - Not run: the paid model checks, anything on hardware, the production chip image, and a few smaller checks
    listed in "Not run, and why".
  - Your decisions: 38, each with a safe default already built in.

## Open items a landing does not wait for

### Landing time

- **The prepared outputs are now kept in the repository.** The "about 50 minutes, USD 0" landing takes two
  shortcuts: it copies in 155 finished 3D model files (24 MB) and unpacks a 3.2 MB simulation results archive (97
  files), instead of the 32-minute 3D model rebuild and the 2 h 45 min simulation sweep. Until 2026-12-17 both sets
  were kept only in temporary folders on the test machine. On the lead's decision they are now also kept in this
  folder: `cad/cad-outputs-revC.tar.gz` (7,895,456 bytes) and `sim/sim-outputs-revC-close5.tar.gz` (3,253,730 bytes),
  each checked file by file against its bundle's hash list (155 of 155 and 97 of 97). `PREPARED-OUTPUTS.md` gives the
  commands to use in steps 7 and 10 when the temporary folders are gone, and `LANDING.md` points to them. Those
  commands were run on a fresh copy of the official files with the temporary folders' names pointed at paths that do
  not exist: every result steps 7 to 10 promise came out (3D model check 32 pass, 1 warning, 0 fail; drawings 155
  passed; simulation stamps 0 of 52 stale; simulation tests 52 passed, 2 expected failures). So a landing no longer
  depends on temporary folders. The independent re-check of the kept outputs repeated all of this with only the
  repository and found 0 reads from the temporary output folders (verdict "ready after fixes"). *What remains:*
  (1) a 3D model rebuild does not give identical files: the one clean rebuild that exists differs from the hash list
  in 101 of 155 files (time stamps and run times, and in three files the order of the colour records), with the same
  figures. So after a rebuild the hash list must be made again and the figures compared; it matters only if the spec
  changes and the model must be rebuilt. The simulation's stamps likewise cover the spec values, not the simulation
  code, so its tie to the code also rests on the records. (2) Without the temporary folders,
  the guide's comparison of the code with the trees the outputs were made in cannot run; the bundles' own checks
  cover the same ground, and that comparison was run once more and recorded while the trees still existed. For the
  3D model no landing step remakes the files from the code, so the tie between the two rests on those records
  (`PREPARED-OUTPUTS.md`, "What the fallback cannot do"). (3) The Python tools that steps 8 and 10 use (CadQuery,
  MuJoCo and 58 other packages) are on the test machine only in a temporary folder, not in the repository. If that
  folder is cleared, or the landing runs on another machine, the landing team must install them first:
  `PREPARED-OUTPUTS.md`, "Tools a landing team must install", gives the exact list of 60 package versions and the
  install lines. It is about a 501 MB download and 1.8 GB of disk; the download takes about 40 seconds at 100 Mbit/s
  or about 7 minutes at 10 Mbit/s (arithmetic, not measured). The install was tested on this machine from its package
  cache, and the whole proof of steps 7 to 10 ran again with the newly installed tools: every result came out. A
  download from the internet and an install on another machine were not tested. The drawings also need Node 22,
  Playwright 1.63.0 and its Chromium (`PLAYWRIGHT_BROWSERS_PATH`), which are installed on this machine outside
  the temporary folders. (4) The seven text fixes of 2026-12-18 (K01 to K07) were confirmed by a second check; its four
  wording notes (K21 to K24) were corrected by the lead and have not been re-checked by someone else. *Decides:* lead.
  *Source:* `PREPARED-OUTPUTS.md`; `CHECK-BODY.md` "Prepared outputs kept in the repository", "Re-check of the kept
  outputs", "Response to the re-check of the kept outputs", "Re-check of the kept outputs, fix round" and "Lead's
  closing edits (2026-12-18)"; `cad/logs/keep_outputs_proof.log`;
  `cad/REPORT.md` "Not done".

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
  text format, the robot now keeps those lines in its undo folder for the undo period (at least 7 days, not for
  good) and tells you. Two cases remain: a note whose only
  accented letter is the very last letter of the file, with no line end, is still deleted; a file saved as UTF-16 is
  kept but the robot cannot search it. *Risk:* an owner's hand-edited note lost or not found. *To close:* nothing
  planned; the memory guide now says "save as UTF-8". *Decides:* brain team (accepted). *Source:* `CHECK-MIND.md`
  "Response to the re-check, last round", "Not done" (7 days: line 1546); confirmed as stated in "Re-check of the last
  fix round".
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
  tests are never skipped. *What it costs:* a full landing run often does not print "ALL PASSED" (the seal
  re-check's did; the two proof runs before it did not); the rule in `LANDING.md`
  "Known timing misses" says how to read it. *Decides:* the brain's owners must say where the 5 ms is meant to be
  measured (on the robot's Raspberry Pi 5 or on any computer). *Source:* `CHECK-MIND.md` M407, M503;
  `LANDING-MIND.md` "Open items for the owners".
- **Other timing misses** can happen on a busy computer. `LANDING.md` lists five, each seen once, each with a
  run-alone command: a slope scenario of the safety controller (37.9 ms against 25 ms, once in nine runs), the
  whole-robot comparison case `b_slope_while_driving` (stop within 5 mm; 6 mm once), the host smoke test (one tick
  237.6 ms late), and two brain tests that missed once each before the round 4 heartbeat fix. No limit is widened
  and no test skipped. *Source:* `LANDING.md` "Known timing misses"; `CHECK-MIND.md` "Response to the check, round 3".
- **Five checker rules of the documents check were loosened** (listed in `docs/REPORT.md` section 3). The first body
  checker confirmed none hides a revision C failure. *Source:* `CHECK-BODY.md` "Findings", last paragraph.
- **An early text search passed through the unseen test set's folder once** (round 4). Its output was filtered and
  nothing was opened or used; every later search left it out. Worth knowing before the paid unseen-set run.
  *Source:* `CHECK-MIND.md` "Response to the check, round 4", "What is left and why".

### Documents and guides

- **B401: the top of the documents bundle's report names the previous bundle.** The first lines of
  `docs/REPORT.md` still name the documents bundle before the seal (`31e37215...`); the current one is `3cff3594...`.
  No landing step reads that line. *To close:* one added line the next time that report is edited (a few minutes).
  *Decides:* the documents owner (the re-check names none). *Source:* `CHECK-BODY.md` "Re-check of the seal", "New findings" (line 927). (M701 and
  B301, the last two text fixes, are closed: same section, and `CHECK-MIND.md` "M701 after the seal".)
- **B202: old numbers in `design/rev-c/APPLY.md`.** It still says 505 design checks (now 583) and 45 privacy parts
  (now 120) on lines 92, 324 and 349. The landing itself does not read them (lines 92 and 324 are in that file's
  steps 1 and 12, which the landing replaces with `design/REGENERATE.md`). But line 349 is in its section "To change
  revision C later", where `LANDING.md` sends you if you choose any answer other than a safe default: that is exactly
  when the old 45 would mislead whoever makes the change. *To close:* a text edit, about 10 minutes (my estimate).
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
  When you read the character-set result, expect a known drop in guest scenarios that ask for lights or climate:
  guests now get them only once you allow it (Q25). The persona report counts 21 such scenarios in the earlier sets
  (2 + 5 + 14); how many the unseen set holds is not known, because nobody has opened it (`persona/REPORT.md`
  "Evaluation impact of Q25").
- **The production chip image** for the safety controller was not built (its toolkit is not installed here); the
  controller code was compiled and tested on the computer (`firmware/REPORT.md` "What is not done"). Update 2026-12-18 (round 6): the image was built on this computer in a scratch folder (pico-sdk tag 2.1.1, arm-none-eabi-gcc 13.2.1, `-DPICO_BOARD=pico2`, Release): exit 0, 0 compiler warnings, "check_image: no USB reset path, no test-only handler", 113,548 bytes of flash, `risha_spine.uf2` sha256 `8f9707a0...`. It has never run on a chip (`../round6/ROUND-6-OPEN.md`, P9).
- **The 2 h 45 min simulation sweep** was last really run on 2026-12-16, 03:41 to 06:22 UTC (9,665 s), on the
  revision C spec labelled "C" (`7c9fa276...`, candidate `9c21c9eb...`), in the body lane's private copy
  (`sim/logs/sim_chain.txt`, `sim/REPORT.md`). Every later round checked its 97 output files against the bundle's
  hash list and its 52 stamped results ("spec stamp: 0 of 52" stale), last in the seal re-check and in the proof of
  the fallback (`PREPARED-OUTPUTS.md`).
- **The 32-minute 3D model rebuild** was last run from an empty output folder on 2026-12-16 (about 07:15 to 07:47
  UTC) by the first body checker, on the same spec (`CHECK-BODY.md` section 2; `PROGRESS-install-body-check.md`).
  The 3D model bundle has not changed since; later rounds checked its 155 output files against the hash list.
  Those outputs and the simulation archive are now kept in the repository (see "Landing time").
- **A 3D model rebuild that gives identical files.** `cad/REPORT.md` "Not done" says this was not tested. It has
  since been measured on the one clean rebuild that exists: 101 of 155 files differ in bytes (time stamps and run
  times; in the three assembly files also the order of the colour records), with the same figures
  (`PREPARED-OUTPUTS.md`, "The remaining risk"). A landing no longer needs a rebuild; after a spec change the hash
  list must be made again from the rebuilt files. Whether the drawings' PNG and PDF are byte-identical between runs
  was not tested (`drawings/REPORT.md` "Not done"). Update 2026-12-18 (round 6): measured; between two runs only the PDF differs (its two dates); see `drawings/VERIFICATION.md`, last section.
- **Installing the Python tools from the internet** (60 packages, about 501 MB download, 1.8 GB on disk) was not
  tested; only an install from this machine's package cache was (`PREPARED-OUTPUTS.md`, "Tools a landing team must
  install"). Update 2026-12-18 (round 6): tested with an empty package cache: 60 packages installed, `uv pip freeze` equals the list, and the cad, drawings and simulation checks passed with it (`../round6/ROUND-6-OPEN.md`, P16).
- **The denser keepout map** (`keepout.py map`), which set the safety controller's safe head range, was not re-run
  on revision C (`cad/REPORT.md` "Not done"). Update 2026-12-18 (round 6): re-run; 1,872 tests inside the envelope, all free (`cad/VERIFICATION.md`; `../round6/ROUND-6-OPEN.md`, P14).
- **The phone-pairing set-up program** (setupd) is not built, and the systemd unit and polkit rule for servers the
  owner adds are not built or tested (`docs/REPORT.md` section 6, items 5 and "Pairing guide").
- **The desk-edge film clip** of the simulation does not show the back-off and sit after the stop
  (`sim/REPORT.md` "Not done").
- **The three 5 ms speed tests:** see "Checks and tests". The decision owed is the brain owners'. Update 2026-12-18 (round 6): decided by the lead, option B (`../round6/ROUND-6-OPEN.md`, P17).

## Decisions that are yours

`design/rev-c/FOUNDER_DECISIONS.md` lists **38 open decisions**, plus "the big one": adopt revision C at all. The
rule: every question already has its safe answer written into revision C, so the design stays on its safe answers while you decide. Any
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
  once and decides whether `sorry`, `attention` and `sleepy` should end at rest. Also worth knowing: the gestures
  are played as offsets from where the head starts, so a repeated gesture adds its offset again (the safety
  controller's ranges still hold; `brain/REPORT.md` line 221). *Decides:* persona team.
- **Drawings hand spot check and negative test** (`drawings/REPORT.md` "Not done"): the 67-value hand check and the
  negative test are still revision B's, marked as such. *To close:* redo both with revision C figures. *Decides:*
  body team (the report names no owner).

## How this page was made

Built on 2026-12-17 from `CHECK-MIND.md` (1,707 lines then; 1,717 now) and `CHECK-BODY.md` (814 lines then; 1,247
now), read from the first line to the last, and from every bundle's `REPORT.md` and `REGENERATE.md`, `LANDING.md`,
`LANDING-MIND.md` and `FOUNDER_DECISIONS.md`; brought up to date from the last sections of both check reports ("Re-check
of the seal", "M701 after the seal", "Re-check of the kept outputs", "Response to the re-check of the kept outputs",
"Re-check of the kept outputs, fix round", "Lead's closing edits (2026-12-18)") and from `PREPARED-OUTPUTS.md`. The ledger is a small table a checker can test:
`OPEN-ITEMS-ledger.tsv` in this folder (one row per item, with its source line and where its end state is recorded).
The script that builds it is kept beside it since 2026-12-18 (`OPEN-ITEMS-build_ledger.py`; it takes `design/rev-c` or
its `apply/` folder). Its counts today:

- 72 numbered findings (35 mind M..., 23 body B..., 3 earlier G..., 11 K... from the two checks of the kept outputs):
  61 fixed and confirmed by an independent re-check, 4 fixed by the lead but not re-checked by someone else (K21 to
  K24), 1 accepted (M407), 6 deferred (M601, B5, B202, B203, B206, B401), 0 without an end state. Of the 60 findings
  counted before the seal re-check, 54 are fixed and confirmed, 1 accepted and 5 deferred; B401, K01 to K07 and K21 to
  K24 are new.
- 131 ledger rows in all, with the open notes, report notes and owner items: 76 fixed and confirmed (including the
  prepared outputs kept in the repository and their fallback), 4 fixed but not re-checked (K21 to K24), 21
  accepted, 24 deferred or not run (including the untested internet install of the Python tools), 6 without an end
  state (the 6 report notes above).
- 320 id-like labels in the two reports were sorted by scheme; most are labels of deliberate test breaks (F, V, B01
  to B17, N, R, S, T, K, A, H, P, Z, X, O, D, and bundle entries M24 to M125), not findings. None is left unsorted.
- The deferred items were checked against the files on 2026-12-17 by search: each is still open as stated. The ten
  bundles match the hashes in `LANDING.md`, and the candidate spec is unchanged.
