# Round 6: every open item, sorted, with a plan for the ones that can close now

Written 2026-12-18 (08:47 to 08:58 UTC) at repository commit `2d26c802164d9dcff24b48254513b7de05658cd0`. This
page is a plan. It changes nothing: no file other than this one was written in the repository, no git command that
changes the repository was run, and no paid model call was made (USD 0). Paths are relative to `robot/` unless they
start with `design/rev-c/`, `apply/` (= `design/rev-c/apply/`) or `landing/` (= `design/rev-c/landing/`).

## In short

- **66 rows** from the lists below, each in exactly one class: **23 close now** (in 17 work packages), **14 mind
  lane**, **6 need hardware**, **2 founder**, **21 leave** (two of them closed in fact, see section 5).
- The close-now rows are text corrections, record updates, two report re-writes from stored results, one small
  change to the design check's program, and five runs on this computer (the chip image, the head keep-out map, the
  drawings' hand check and negative test, a drawings repeat test, an install from the internet). **None changes a
  limit, a speed, a time budget, the spec, `protocol/limits.json`, a frozen set or how the robot moves.**
- Doing all 17 packages takes about **16 hours of engineer time** (about 4 hours of it computer time), split over several people
  if the lead wishes, plus one final run of every package check (about 45 minutes). Disk: at most about 2.3 GB at once
  (the internet install), everything else under 0.5 GB; all of it in scratch folders, deleted after.
- **The 5 ms decision** (section 4): recommended is "the 5 ms is the robot's figure, measured on its Raspberry Pi 5;
  the host tests stay as they are, at 5 ms, as an early warning". It never widens the limit and never hides a miss.
- **Written as open but already closed, or stale** (section 5): A05, A06, the "toolkit not installed" wording of the
  chip image, the line numbers of B202, and three of the six report notes with no end state.

## 1. Where the rows come from

- `design/rev-c/AFTER-LANDING.md`, "What stays open" (lines 100-119) and "Response to the checks" (lines 121-156).
- `apply/OPEN-ITEMS.md`, "Open items a landing does not wait for" (lines 70-209), "Not run, and why" (lines 211-249),
  "Findings with no recorded end state" (lines 264-293); its "Update after landing" (lines 5-28) closes the landing,
  the paid checks, the harness's spoken-yes shortcut, the guest line and the reading of the expression map.
- `landing/CHECK-TWIN.md` T01 to T03 (lines 97-110); `landing/CHECK-AUDIT.md` A03 to A06 (lines 27-30), with
  `landing/CHECK-FIX.md` (A01 and A06 closed, lines 16-17; "Still left", lines 43-49).
- The notes for package owners (`AFTER-LANDING.md` line 119) and the bundle reports' "Not done" sections
  (`apply/cad/REPORT.md`, `apply/sim/REPORT.md` lines 108-114, `apply/drawings/REPORT.md`, `apply/docs/REPORT.md`
  sections 6 and 7, `apply/protocol/REPORT.md`).

Classes. **CLOSE NOW**: can be closed honestly on this computer in round 6, with no change to the spec, a limit, a
frozen set or how the robot moves. **MIND LANE**: another engineer's design this round; not planned here. **NEEDS
HARDWARE**: a bench, a part or a robot. **FOUNDER**: needs the founder's own knowledge or signature (the 38 decisions
stay at their safe answers). **LEAVE**: stays open, with the reason.

## 2. Every row

| # | Item | Source | Class | Why this class |
|---|---|---|---|---|
| 1 | Nothing tested on hardware | AFTER-LANDING l.102; OPEN-ITEMS l.213 | NEEDS HARDWARE | buy the unmeasured parts and bench them (weeks 1-2) |
| 2 | 38 founder decisions, each at its safe answer | AFTER-LANDING l.103; OPEN-ITEMS l.253 | FOUNDER | any other answer is a spec change; the design check keeps 5 warnings until decision 19 |
| 3 | The knock stays switched off | AFTER-LANDING l.104; OPEN-ITEMS l.158 | NEEDS HARDWARE | the week-7 bench measures the bill tip; then decision 35 |
| 4 | Backing off after being set down over an edge stays off (8.6 mm against 10 mm in simulation) | AFTER-LANDING l.105; OPEN-ITEMS l.160 | NEEDS HARDWARE | the week-7 edge bench; then decision 23 |
| 5 | Where the 5 ms brain speed limit is measured | AFTER-LANDING l.106; OPEN-ITEMS l.173; LANDING-MIND l.271 | CLOSE NOW (the decision record) | the lead decides this round (section 4); the measurement on a Pi 5 itself needs hardware |
| 6 | M601, a leftover spare file when the disk is full | AFTER-LANDING l.107; OPEN-ITEMS l.112 | MIND LANE | |
| 7 | B5, the part name `cliff_sensors_x4` for six sensors | AFTER-LANDING l.107; OPEN-ITEMS l.145 | LEAVE | a spec rename; the spec may not change this round. It changes the simulation stamp (`c6f54c9f...` to `ea15ecf2...`, `apply/CHECK-BODY.md` l.196), so the 2 h 45 min sweep, the 32 min 3D model rebuild, drawing sheet 02b and the documents bundle would all be re-made. No effect on the robot. Best done with the next real spec change |
| 8 | B202, old numbers in `design/rev-c/APPLY.md` | AFTER-LANDING l.107; OPEN-ITEMS l.198 | CLOSE NOW | plan P4 |
| 9 | B203, "ends" for the closest point in three simulation report rows | AFTER-LANDING l.107; OPEN-ITEMS l.204 | CLOSE NOW | plan P6 |
| 10 | B206, typing mistakes stop the design check with a Python error | AFTER-LANDING l.107; OPEN-ITEMS l.168 | CLOSE NOW | plan P8 |
| 11 | B401, the top of the documents bundle's report names the bundle before the seal | AFTER-LANDING l.107; OPEN-ITEMS l.193 | CLOSE NOW | plan P5 |
| 12 | T01, step 0 of `LANDING.md` does not name the 203 revision B output lines | CHECK-TWIN l.97 | CLOSE NOW | plan P1 |
| 13 | T02a, the main route of step 7 keeps old file dates, so the drawings' part views are not re-made | CHECK-TWIN l.102 | CLOSE NOW | plan P2 (the guide line) |
| 14 | T02b, a drawings check that compares the part views with `cad/out/parts.json` | CHECK-TWIN l.107 | LEAVE | a new check changes the drawings count (155, quoted in `docs/STATUS.md` line 22, the guides and the records) and so the documents check; the guide rule "the gen_views line must print" and the fallback route already catch it. Worth doing with the next drawings bundle |
| 15 | T03 / A04, `drawings/REGENERATE.md` shows a different spacing than the file prints | CHECK-TWIN l.109; CHECK-AUDIT l.28 | CLOSE NOW | plan P3 |
| 16 | A01, a character test walks the unseen set | AFTER-LANDING l.108; CHECK-AUDIT l.25 | MIND LANE | |
| 17 | The safety controller's production chip image not built | AFTER-LANDING l.109; OPEN-ITEMS l.223 | CLOSE NOW | plan P9 (built here, never run on a chip) |
| 18 | The denser head keep-out map (`keepout.py map`) not re-run on revision C | AFTER-LANDING l.109; OPEN-ITEMS l.243 | CLOSE NOW | plan P14 |
| 19 | The phone pairing set-up program (setupd) not built | AFTER-LANDING l.109; OPEN-ITEMS l.245 | LEAVE | a new security program of its own (pairing code, approvals, certificate), several days with its own review; its end-to-end test needs a phone and the robot's computer. Not a closing task |
| 20 | The systemd unit and polkit rule for servers the owner adds | OPEN-ITEMS l.245; `apply/docs/REPORT.md` §6 item 5 | NEEDS HARDWARE | they can only be tested on a running Raspberry Pi OS; this computer runs no systemd (process 1 is not systemd, probe below) |
| 21 | The desk-edge film clip ends at the stop, before the back-off and sit | AFTER-LANDING l.109; OPEN-ITEMS l.247 | CLOSE NOW | plan P15 |
| 22 | Installing the Python tools from the internet not tested | AFTER-LANDING l.109; OPEN-ITEMS l.240 | CLOSE NOW | plan P16 (with a disk gate) |
| 23 | Set-up guide lines (users, data folder, key file, lost-robot list) | AFTER-LANDING l.110; OPEN-ITEMS l.269 | CLOSE NOW | plan P11 |
| 24 | Pairing guide | AFTER-LANDING l.110; OPEN-ITEMS l.269 | LEAVE | to be written from the spec once setupd exists (row 19); a guide for a program that does not exist would mislead |
| 25 | `integration/REPORT.md` still describes revision B | AFTER-LANDING l.110; OPEN-ITEMS l.274 | CLOSE NOW | plan P10 |
| 26 | `integration/VERIFICATION.md` C.0 records an early run | OPEN-ITEMS l.275 | CLOSE NOW | plan P10 |
| 27 | `persona/VERIFICATION.md` records 13 tests | OPEN-ITEMS l.276 | MIND LANE | character package's stale pages |
| 28 | The firmware record's newest round does not name its build | OPEN-ITEMS l.276 | CLOSE NOW | plan P9 |
| 29 | Drawings: the 67-value hand spot check is revision B's | AFTER-LANDING l.110; OPEN-ITEMS l.291 | CLOSE NOW | plan P12 |
| 30 | Drawings: the negative test is revision B's | same | CLOSE NOW | plan P12 |
| 31 | The brain's spoken confirmation question (37 to 41 words, English only) | AFTER-LANDING l.111 | MIND LANE | |
| 32 | Word limits of older graders (C01, C06) | AFTER-LANDING l.112 | MIND LANE | |
| 33 | The device list needs a crown hold even for the owner | AFTER-LANDING l.113 | MIND LANE | |
| 34 | A guest's climate request is given up (C03) | AFTER-LANDING l.114 | MIND LANE | |
| 35 | The expression proposal (`sorry` to rest; `attention`, `sleepy` must not add up) | AFTER-LANDING l.115; OPEN-ITEMS l.286 | MIND LANE | |
| 36 | Smaller character points C04, C01, C10 | AFTER-LANDING l.116 | MIND LANE | |
| 37 | N05, result files name the models and a folder | AFTER-LANDING l.117, l.140 | MIND LANE | |
| 38 | N05 decision text not read by a second checker | AFTER-LANDING l.148 | MIND LANE | part of N05 |
| 39 | The films: nobody has listened; the model maker's brand words in them (F02); licence unread; the F01 re-encode measured by the lead only | AFTER-LANDING l.118, l.149-156 | FOUNDER | a person listens; counsel reads the brand rules and the licence; outside the repository |
| 40 | `persona/README.md` line 190 heading ("in force only when the founder adopts") | AFTER-LANDING l.119 | MIND LANE | character package's stale pages |
| 41 | `persona/README.md` line 68 and `persona/VERIFICATION.md` line 506 ("not installed") | AFTER-LANDING l.119 | MIND LANE | character package's stale pages |
| 42 | `sim/SIM_REPORT.md` rows at lines 200-210 and 482-489 say "revision C candidate" | AFTER-LANDING l.119 | CLOSE NOW | plan P6 (same re-write as B203) |
| 43 | Z01, Z02 (corrected by the lead) not read by a second checker | AFTER-LANDING l.146-148 | CLOSE NOW | plan P7 (a second read) |
| 44 | K21 to K24 (corrected by the lead) not re-checked by someone else | OPEN-ITEMS l.55, l.103 | CLOSE NOW | plan P7 |
| 45 | A05 rewording (two pages) not re-checked by someone else | AFTER-LANDING l.97; CHECK-AUDIT l.29 | CLOSE NOW | plan P7 |
| 46 | A 3D model rebuild does not give identical files (101 of 155 differ) | OPEN-ITEMS l.86, l.234 | LEAVE | making it identical means changing the 3D model build (time stamps, colour-record order); that re-makes 155 outputs whose hash list, kept archive (`apply/cad/cad-outputs-revC.tar.gz`) and records other checks and guides read. It matters only after a spec change. Measured already, so nothing is unknown |
| 47 | The guide's comparison of code with the trees the outputs were made in cannot run without the temporary folders | OPEN-ITEMS l.90 | LEAVE | the trees are gone by design; the bundles' own checks cover the same ground and the comparison was recorded while they existed (`apply/PREPARED-OUTPUTS.md`) |
| 48 | Drawings PNG and PDF byte-identity between runs not tested | OPEN-ITEMS l.238; `apply/drawings/REPORT.md` | CLOSE NOW | plan P13 (a measurement only) |
| 49 | M602 residual (two narrow cases of owner notes) | OPEN-ITEMS l.120 | LEAVE | accepted by the brain team with a reason; the memory guide says "save as UTF-8" |
| 50 | Pieces of notes from an older brain | OPEN-ITEMS l.128 | LEAVE | accepted; the new brain cannot leave such a piece |
| 51 | A spare file whose process number is reused within 60 s | OPEN-ITEMS l.132 | LEAVE | accepted by the brain team (waits at most a day) |
| 52 | Half-written line in the owner notices file kept on purpose | OPEN-ITEMS l.135 | LEAVE | accepted and judged right |
| 53 | B201 residual, two design-file parts unguarded on purpose | OPEN-ITEMS l.139 | LEAVE | accepted by the re-checker, reasons written |
| 54 | S10 and S13, a test aid no input reaches | OPEN-ITEMS l.150 | LEAVE | accepted; moves nothing |
| 55 | C1, the head pitch (H2) end stop: servo bodies touch at the +35 deg end stop | OPEN-ITEMS l.154; `cad/SPEC_ISSUES.md` l.198 | NEEDS HARDWARE | commanded pitch stays at -28 to +29 deg, so it is never reached; changing the joint range or moving parts is a spec or 3D model change for the mechanical owner, best checked on the printed head |
| 56 | C2, the stop-button hole for a normally closed switch (decision 25) | OPEN-ITEMS l.154; `cad/SPEC_ISSUES.md` l.200 | NEEDS HARDWARE | no switch chosen; check the 14 mm hole when the part is quoted |
| 57 | Protocol points B-5, B-7, B-8 (slope clearing time, identity record format, floor zones) | OPEN-ITEMS l.156; `apply/protocol/REPORT.md` "Not done" | LEAVE | open points in the spec; closing them is a spec change, not allowed this round |
| 58 | Other timing misses seen once under load (five) | OPEN-ITEMS l.180 | LEAVE | accepted, each with a run-alone command in `LANDING.md` "Known timing misses"; no limit widened |
| 59 | Five checker rules of the documents check were loosened | OPEN-ITEMS l.185 | LEAVE | the first body checker confirmed none hides a revision C failure; a record, nothing to close |
| 60 | An early text search passed through the unseen set's folder (round 4) | OPEN-ITEMS l.187 | LEAVE | a record; every later search left it out |
| 61 | The older sweeps still run cases revision C refuses (information-only rows) | `apply/sim/REPORT.md` l.111 | LEAVE | removing them re-runs the 2 h 45 min sweep and changes 52 stamped results; the rows are marked information only |
| 62 | `wade_squat_sim.mp4` not re-rendered | `apply/sim/REPORT.md` l.113 | LEAVE | Wade did not change; nothing to show |
| 63 | Paid check 1 tested no driving while tall (the robot was never tall in the recorded scenario runs) | AFTER-LANDING l.40, N03, Z01 | LEAVE | revision C forbids driving tall; the firmware tests cover the refusal. A paid run is not allowed this round |
| 64 | One run of the unseen set is not a stable pass rate (about 9 points either way); guests with the guest switch on not run | AFTER-LANDING l.70-72 | MIND LANE | a paid run; the examiner's and character team's |
| 65 | The 10 revision C protocol scenarios must be run by the firmware team | `apply/protocol/REPORT.md` "Not done" | LEAVE (closed in fact) | the landing ran 93 of 93 scenario runs (`landing/LANDING-RECORD.md`); a stale bundle-report note, see section 5 |
| 66 | The "candidate" wording of A05 in `FOUNDER_DECISIONS.md` and `LANDING.md` | CHECK-AUDIT l.29; CHECK-FIX l.47 | LEAVE (closed in fact) | both pages now say revision C is official (FOUNDER_DECISIONS.md line 5, LANDING.md lines 10-11); only the second read is open (row 45) |

Counts by class (rows 1 to 66): CLOSE NOW 23, MIND LANE 14, NEEDS HARDWARE 6, FOUNDER 2, LEAVE 21. The 23 close-now
rows form 17 work packages, P1 to P17 in section 3 (rows 9 and 42 are one package, P6; rows 17 and 28 one, P9; rows
25 and 26 one, P10; rows 29 and 30 one, P12; rows 43, 44 and 45 one, P7; row 5 is P17).

## 3. Plans for the CLOSE NOW rows

Rules for every plan: heavy commands with `nice -n 19`, one at a time; scratch copies outside the repository, deleted
after; no spec, limit, frozen set or movement change; after every edit of a page that a check reads, that check runs
and its count must equal the count at `2d26c802` (design 583/5/0; protocol 334; firmware 187 of 187 and 93 of 93;
brain 1377, or failed only at the three named 5 ms tests; persona 108; cad 32/1/0; drawings 155; sim 52 passed and 2
expected failures; documents PASS and 68; cross-package 18 pass).

### P1. T01: name the revision B output lines in step 0 of `apply/LANDING.md` (15 min, no disk)

- **Steps.** In the step 0 paragraph that begins "On a clean checkout" (lines 108-113), add one sentence at the end
  of line 113, without adding a line: on a copy made from version control the design list also prints 203 lines for
  the revision B outputs under `design/rev-b/cad/out`, `design/rev-b/sim/results` and `design/rev-b/sim/models` (kept
  out of version control by `design/rev-b/.gitignore`); they are not install inputs; ignore them.
- **Files.** `apply/LANDING.md` only. `LANDING-MIND.md` needs no change for T01 (its step 0 already filters caches).
- **Keeping the ledger's line references valid.** `apply/OPEN-ITEMS-ledger.tsv` and `apply/OPEN-ITEMS-build_ledger.py`
  point into `LANDING.md` at lines 137, 175-176, 198-200, 238, 282, 284, 286 and 441-442, and into `LANDING-MIND.md`
  at 269-276, 283 and 293. Probe today: every one of those lines still holds what the ledger names (for example line
  238 "### Step 14", line 282 "Never tested on hardware", line 286 "The knock is bench-gated"). The edit adds text to
  an existing line, so the line count stays 490. **Proof:** `wc -l` before and after (490 both), and a small script
  that prints each referenced line before and after and compares them (all equal). Also `git diff --stat` shows one
  line changed.
- **What could go wrong.** A line break added by an editor; the script catches it.

### P2. T02a: keep the 3D model files' dates fresh on the main route of step 7 (15 min)

- **Steps.** In `apply/cad/REGENERATE.md` section 4, line 95, change `tar -xf -` to `tar -xmf -` (the `m` gives
  extracted files today's date, as the fallback route already does with `tar -xzmf`), and add to the end of the same
  line's comment that this makes step 8 re-make the part views. Same line count.
- **Check.** Not runnable as it was: the private trees the main route copies from are gone. The proof is the twin
  check's own finding (`landing/CHECK-TWIN.md` line 102) plus a dry demonstration in scratch: unpack the kept archive
  with and without `-m` and show the file dates (`stat`), then run `drawings/make_all.py` in that scratch copy and
  show that the "gen_views: 67 parts" line prints only with `-m`. About 10 min of computer time, 200 MB scratch.
- **What could go wrong.** `LANDING.md` lines 142-143 and 181 point to section 4 by name, not by line; nothing moves.

### P3. T03 / A04: the expected output in `apply/drawings/REGENERATE.md` (5 min)

- **Steps.** Line 21: the comment `# 9:   "revision": "C",` becomes `# 9: "revision": "C"`, which is what `grep -n`
  prints (`landing/landing.log` line 460). Same line count.
- **Check.** Run the line's own command on the official tree: `grep -n '"revision"' drawings/layout.json`; the
  printed text must equal the new comment byte for byte.

### P4. B202: old numbers in `design/rev-c/APPLY.md` (15 min)

- **Probe today.** The lines moved by 2 since the finding (an update line was added on top): "505 PASS" is now on
  lines 94 and 326, "the 45 privacy and security parts" on line 351. `budgets.py`'s `PRIVACY_PARTS` holds 120 entries
  (counted with Python's parser today) and the design check prints 583 PASS.
- **Steps.** Line 94: "505 PASS" to "583 PASS (505 when this guide was written)"; line 326: "(505 PASS)" to "(583
  PASS)"; line 351: "45" to "120". Same line count. `persona/tests/test_revc_persona.py` and
  `design/rev-c/tools/merge_master.py` only name the file; neither reads these lines.
- **Check.** `grep -n "505\|45 privacy" design/rev-c/APPLY.md` prints only the history wording; persona tests 108
  passed; documents check PASS.

### P5. B401: the top of `apply/docs/REPORT.md` (10 min)

- **Steps.** Add one "Update 2026-12-17 (seal)" line above the line 5 update: the bundle is `docs.diff` `3cff3594...`,
  the status page follows 1,377 brain tests, the last section is "seal of the last round". It adds two lines at the
  top; no ledger line points into this file (searched today: no `docs/REPORT.md:<line>` reference in the ledger).
- **Check.** `sha256sum apply/docs/docs.diff` still starts `3cff3594` (the bundle is not touched); documents check
  PASS, 68 passed.

### P6. B203 and the "candidate" rows of the simulation report (1 h 15 min, 10 MB scratch)

- **Where the words come from.** Both are written by code, from stored results: "ends %s mm" in `sim/report_text.py`
  lines 240 and 247 (the figure printed is the closest approach), and the label "off (revision C candidate)" in
  `sim/revc_claims.py` line 256 (it becomes the row name in `sim/results/revc_claims.json` and in 12 places of
  `sim/SIM_REPORT.md`); also "This was the revision C candidate's behaviour" in `report_text.py` line 241.
- **Probe today (feasibility).** In a scratch copy of `sim/` with `design/spec.json`, `make_report.py` (Py-sim,
  `MUJOCO_GL=egl`) ran in seconds, exit 0, printed "revc_claims: 143 rows", "wrote SIM_REPORT.md: agrees 214,
  disagrees 32, not comparable 25, agrees (exceeds rating) 1", "spec stamp: 0 of 52 results run with other spec values
  or unstamped", and the re-written `SIM_REPORT.md` and `revc_claims.json` were **byte-identical** to the official ones
  (`cmp` exit 0). So the report can be written again from the stored results, with no simulation sweep, and the stamp
  stays fresh (the stamp covers spec values, which do not change).
- **Steps.** (1) `report_text.py`: "ends %s mm" to "comes within %s mm" where the figure is the closest approach (and
  quote the end distance where the result holds it, as the finding suggests); "the revision C candidate's behaviour"
  to "the behaviour of the earlier revision C draft". (2) `revc_claims.py` line 256: "off (revision C candidate)" to
  "off (earlier revision C draft)". (3) Run `make_report.py` in the official `sim/` folder (Py-sim), which re-writes
  `sim/results/revc_claims.json` and `sim/SIM_REPORT.md`. (4) Update `sim/VERIFICATION.md` with a dated line.
- **Files.** `sim/report_text.py`, `sim/revc_claims.py`, `sim/results/revc_claims.json`, `sim/SIM_REPORT.md`,
  `sim/VERIFICATION.md`.
- **Check.** `make_report.py` prints the same four counts and "spec stamp: 0 of 52"; `pytest sim/tests` 52 passed,
  2 expected failures (`test_claims.py` line 62 demands the report equals what the code makes;
  `test_report_explanations.py::test_b104...` checks the explanations against the results); `grep -c "revision C
  candidate" sim/SIM_REPORT.md` 0 (12 today); documents check PASS and 68 (it reads `SIM_REPORT.md` as a source);
  every figure in the report unchanged (a script that compares all numbers of the old and new report: same list).
- **What it does not close, and what could go wrong.** Spec decision 36 and the pages written from it
  (`docs/FOUNDER_DECISIONS.md` line 162, `docs/SAFETY_AND_COMPLIANCE.md` line 103, `design/MASTER_SPEC.md` line 1416)
  keep "ends 8.94 mm", because the spec may not change; that stays a recorded residual for the next spec change. The
  97-file hash list and the kept archive in `apply/sim/` describe the bundle as landed and will no longer match these
  two files: say so in the record; no current check reads that list (searched today: only the landing records and the
  guides' step 10 name it). If a test keys on the old row name, it fails loudly; then fix the wording, never the test.

### P7. A second read of the lead's own corrections: K21 to K24, Z01, Z02 and the A05 rewording (45 min)

- **Steps.** An engineer who did not write them reads each correction against its finding and its source
  (`apply/CHECK-BODY.md` "Lead's closing edits (2026-12-18)" for K21-K24; `AFTER-LANDING.md` lines 128-131 and
  `landing/PAID-CHECK-1.md` for Z01 and Z02; `FOUNDER_DECISIONS.md` line 5 and `apply/LANDING.md` lines 10-11 for
  A05) and writes `design/rev-c/round6/SECOND-READ.md`: one line per item, "true" or the difference.
- **Check.** Each line names the file and line it read. `FOUNDER_DECISIONS.md` is generated: its check
  (`tools/make_founder_page.py`) must still rebuild it byte for byte. No file but the new record changes.

### P8. B206: a clear FAIL line instead of a Python error in the design check (2 h)

- **Steps.** In `design/budgets.py`, before the lines that use them, add type checks of the same kind B103 added
  for the answer window: `brain.policy_defaults.confirmation_valid_s` (a number), `retention.journal_days` (present and
  a number), `retention.undelivered_message_days` (a number), each `open_decisions` entry (text), and every part has a
  `group`. Each check prints a FAIL line naming the field and the check stops with exit 1, as now. **The checks print
  nothing on a spec that is right**, so the report on the official spec stays 583 PASS, 5 WARN, 0 FAIL.
- **Files.** `design/budgets.py` only. `design/rev-c/budgets.py` is the record of the landed bundle (its sha256
  `161860a3...` is named in `LANDING.md` step 0) and stays as it is; the record says the two now differ and why.
- **How 583/5/0 is shown unchanged.** Before and after: `cd design && python3 budgets.py --save` in a scratch copy and
  on the official tree; `design/budgets-report.txt` must be byte-identical (`cmp` exit 0; sha256 starts `04c2e479`
  today). Documents check PASS (it reads the counts, `docs/check_docs.py` line 576).
- **How the fix is shown.** The six cases of `apply/design/logs/close5_fix_body_plants_after.log` (s10, t02, t03, t04,
  t10, t11, today "CRASH ... PYTHON ERROR") are planted again with the kept harness
  `apply/design/logs/scripts/close5_fix_body_plant.py`, run on a scratch copy of `design/` (the harness asserts the
  candidate spec `9c21c9eb`; the copy used for round 6 changes only that assertion to the official `7c9fa276`, and the
  record says so). Each must now print a FAIL line that names the field, exit 1; all other planted cases give the same
  result as before (the whole harness table compared).
- **What could go wrong.** A check placed after the first use still crashes (the harness shows it); a check that
  prints a PASS line would change 583 (the byte compare catches it). 50 MB scratch.

### P9. The safety controller's production chip image, and the firmware record names its build (1 h)

- **Probe today.** The cross compiler is installed: `arm-none-eabi-gcc (15:13.2.rel1-2) 13.2.1 20231009`, with
  `libnewlib-arm-none-eabi 4.4.0` and `libstdc++-arm-none-eabi-newlib 13.2.rel1-2+26` (`dpkg -l`); cmake and ninja
  are installed. The SDK tag the README names answers on its public git server: `git ls-remote` gives
  `refs/tags/2.1.1` = `bddd20f9...`; a shallow clone of that tag took 1 s and 30 MB (deleted again). The SDK builds the
  `picotool` helper from its public server if it is missing (`tools/CMakeLists.txt` line 102); its 2.1.1 tag also
  answers (`de8ae5ac...`). Free disk today: 5.7 GB.
- **Steps.** In a scratch folder: the clone and submodule lines of `firmware/README.md` "Build (RP2350, not tested on
  hardware)" (lines 151-161), then `cmake -S robot/firmware/targets/rp2350 -B $B3 -DPICO_SDK_PATH=$SDK
  -DPICO_BOARD=pico2 -DCMAKE_BUILD_TYPE=Release` and `nice -n 19 make -C $B3 -j3`. Record: exit codes, warnings from
  the firmware sources, the `check_image` line ("no USB reset path, no test-only handler"), `arm-none-eabi-size`, and
  sha256 of `risha_spine.uf2`, `.elf`, `.bin`. Compare flash and RAM with revision B's 109,044 bytes of flash
  (`firmware/VERIFICATION.md` §5).
- **Files.** `firmware/VERIFICATION.md` section C.4: "The chip image: no pico-sdk" becomes the measured result with
  date, SDK tag and compiler version; and the newest round's line names its build (the landing build: host Release
  build of `LANDING-MIND.md` step 3, ctest 187 of 187, 93 of 93 scenario runs). Evidence and log in
  `design/rev-c/round6/`. The image itself is not put in the repository.
- **Check.** `python3 firmware/tools/make_figures.py --check` still passes (the generated block is untouched);
  cross-package check 18 pass (`integration/tools/cross_check.py` reads `firmware/VERIFICATION.md`); documents check
  PASS (it reads its figures, `check_docs.py` lines 559-595).
- **It must say plainly:** an image built here has never run on a chip. Nothing on hardware; no timing on the chip.
  The drivers are written without hardware ("untested on hardware", README line 186).
- **Time and disk.** About 30 to 45 min (clone 1 min, picotool build a few minutes, the image a few minutes at
  `-j3`); about 150 to 300 MB, deleted after.
- **What could go wrong.** A new compiler warning or a failed image check: that is a finding to record, not to
  silence. If `picotool` cannot be fetched, build without the `.uf2` step and say so.

### P10. The integration records (30 min)

- **Steps.** `integration/REPORT.md`: a dated update at the top saying revision C is the current state, pointing to
  `integration/VERIFICATION.md` section C and to the landing's `run_all.sh` result ("ALL PASSED",
  `landing/run_all.log` line 214). `integration/VERIFICATION.md` C.0: one dated line naming the landing run as the
  newest whole-stack run on the official tree, with its log. No figure is typed by hand that a check does not already
  hold.
- **Check.** Documents check PASS and 68 (it reads both files); `pytest integration/tests` passes as before; the
  cross-package check 18 pass.

### P11. The set-up guide lines in `brain/docs/RUN_ON_ROBOT.md` (45 min)

- **Steps.** Add a section "Revision C target (from the spec; not built yet)" with items 1, 2, 3, 4 and 6 of
  `apply/docs/REPORT.md` section 6: the `setup` and `mcp` users (spec `brain.unix_users`), the encrypted data
  folder `/var/lib/risha/...` with the prototype caveat (signed boot not locked), the key file written by `setup`
  and readable by `risha`, the policy files owned by `setup`, and the lost-robot list and factory reset (spec
  `brain.secrets_at_rest`). The prototype's working commands stay as they are, because the code does not yet use the
  new users; the new section says that. Item 5 (systemd unit and polkit rule) stays open (row 20).
- **Check.** Each added line quotes a spec path; a script prints those spec values next to the text. Brain tests
  are not affected (no test reads this guide; searched today); design check unchanged.
- **Who.** The brain team owns the file. This is not mind-lane work in the round's list, but the lead may hand it to
  the brain-side engineer.

### P12. Drawings: the 67-value hand spot check and the negative test, again for revision C (2 h)

- **Steps.** (1) Hand check: the same 67 rows as `drawings/VERIFICATION.md` "Hand spot checks against spec.json",
  each spec value read by its path from `design/spec.json` (not from the sheet's own `data-expr`), the expected text
  written by hand, then a script confirms that text is on the sheet's SVG. Rows whose value changed in revision C are
  marked. (2) Negative test: in a scratch copy, a mutated spec (height changed, one part renamed, revision letter
  changed), sheets not regenerated, `RISHA_SPEC=<scratch spec> python drawings/check.py` must exit 1 with FAIL lines on
  the title blocks, the height, the renamed part and the layout; then `check.py` on the real spec 155 passed, 0
  failed.
- **Files.** `drawings/VERIFICATION.md` (a new dated revision C section; the revision B section stays as history).
- **Check.** Drawings check 155 passed; documents check PASS (it reads `drawings/VERIFICATION.md` as a source).
- **Time and disk.** 2 h; 50 MB scratch.

### P13. Drawings: are the PNG and PDF the same bytes on a second run? (30 min, a measurement)

- **Steps.** In a scratch copy (cad outputs from the kept archive), run `drawings/make_all.py` twice and compare all
  outputs with `sha256sum`. Record which files differ and why (for example time stamps in the PDF). No change.
- **Files.** A record in `design/rev-c/round6/`; one line in `drawings/VERIFICATION.md` (or with P12).
- **What could go wrong.** Node and Playwright need `PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers`; about 200 MB scratch.

### P14. The denser head keep-out map on revision C (1 h 30 min)

- **What it needs.** `cad/keepout.py map` loads the mesh cache `cad/out/_tmp/meshes.npz`, which only a 3D model build
  writes; it is not in the official tree nor in the kept archive (checked today). So: a scratch copy of `cad/`, `design/`
  and the kept outputs, `RISHA_TMP` pointed into scratch, the 3D model build (about 32 min with Py-cad, `nice -n 19`),
  then `keepout.py map` (14 x 15 neck cells x 45 head settings = 9,450 tests; the check mode does about 2,900 tests in
  200 to 250 s, so about 15 min).
- **Steps.** Run as above; then compare the map with the spine's envelope (`safety_limits.neck_head_keepout`,
  read-only): every cell inside the envelope, with the head settings inside the envelope, must be free. Keep
  `keepout-map.json` and the log in `design/rev-c/round6/`, not in `cad/out/`, so the 155-file hash list of the 3D
  model is not touched.
- **Files.** `design/rev-c/round6/` records; one dated line in `cad/VERIFICATION.md` (line 140 says it was not re-run).
- **What could go wrong.** A blocked cell inside the envelope would be a safety finding: stop, record it, tell the
  lead; do not change any limit. About 300 MB scratch, deleted after.

### P15. The desk-edge film clip shows the back-off and sit (3 h)

- **Probe today.** Rendering works here (`mujoco` 4.0.1, `MUJOCO_GL=egl`, a test render returned an image); `ffmpeg`
  is installed. `sim/exp_revc.py` already simulates the back-off and the pose changes after a stop
  (`_backoff_then_poses`, line 702; `backoff_run` takes a `record` hook, line 279).
- **Steps.** In `sim/media.py` `clip_cliff()` (line 135), after the forward stop, run the same back-off and sit the
  results come from, recorded through the same `Recorder`; re-write `sim/media/desk_edge_stop.mp4` and `.jpg`; change
  the clip's line in `sim/report_text.py` (line 633) and re-run `make_report.py`; update `sim/VERIFICATION.md` line
  132 (frames and bytes).
- **Check.** sim tests 52 passed and 2 expected failures; documents check PASS; a frame-by-frame look at the new clip
  by a person; the end distance in the clip equals the stored result (printed by the script).
- **What could go wrong.** The clip must replay the simulation, never a hand-made motion. If it cannot reproduce the
  stored figure, the clip is not changed and the row stays open.

### P16. Install the Python tools from the internet (45 min, gated on disk)

- **Probe today.** The package index answers (HTTP 200); `uv` 0.11.32 is installed; free disk 5.7 GB.
- **Steps.** Only if `df` shows at least 4 GB free at the start: a fresh `UV_CACHE_DIR` in scratch (so nothing comes
  from this machine's package cache), then the block of `apply/PREPARED-OUTPUTS.md` "Tools a landing team must
  install" as written; record download time and size, "Installed 60 packages", the import line ("2.8.0 4.0.1 5.2.2"),
  and `uv pip freeze` equal to the list. Then, with that environment first on `PATH`, run the cad check, the drawings
  check and `sim` step 10 in a scratch copy (32/1/0, 155, 0 of 52 and 52 passed with 2 expected failures). Delete the
  environment and the cache.
- **Disk.** About 0.5 GB download and 1.8 GB installed, about 2.3 GB at peak. **What could go wrong.** A package
  yanked or changed upstream since 2026-12-18 (that is the point of the test: record it).

### P17. The 5 ms decision record (30 min)

The options and the recommendation are in section 4. The lead's choice is written in `design/rev-c/round6/` and as a
dated line at the end of `AFTER-LANDING.md` (the lead's page). `apply/LANDING-MIND.md` "Open items for the owners"
item 1 (lines 271-274) is pointed at by the ledger (lines 269-274), so if it is changed at all, the decision is added
to the end of line 274 without adding a line, and the ledger lines are compared before and after as in P1. If the
lead chooses B, a hardware item is added: run the three tests on a Raspberry Pi 5 in weeks 1-2.

## 4. The three 5 ms brain speed tests: where is the limit measured?

**What the tests do.** `brain/tests/test_round4_fixes2.py::test_n1...`, `test_round4_fixes3.py::test_w3...` and
`test_round4_fixes4.py::test_r1_r2...` time the stop-word check and the hold decision on 5,000-character inputs. Each
already takes the best of 15 runs, timed with the thread's processor time and the garbage collector paused
(`brain/tests/speed.py` lines 1-6). The limit is 5 ms.

**Probe today** (each test's timed code alone, best of 15 runs, 5 times each, load average 0.03): stop-word check
1.47 to 2.39 ms (n1), 1.47 to 3.12 ms (w3), hold decision 1.49 to 3.56 ms (r1_r2). So alone and quiet they pass with
room; the recorded misses (for example 5.96 ms, `landing/ROUND-5.md` line 33) happen inside the full brain suite or
with other work on the machine. A Raspberry Pi 5 was not measured; how fast this code runs there is not known.

| Option | What it means for the tests | Widens the limit? | Hides a miss? |
|---|---|---|---|
| A. Any computer (as now) | tests unchanged; on this machine a miss in the suite is read by the "Known timing misses" rule (run alone 5 times, report) | no | no, but the misses stay a standing exception |
| **B. The robot's computer (Raspberry Pi 5) is where the 5 ms is defined; the host tests stay as they are** | tests unchanged, still 5 ms, still in every suite run, still read by the same rule; a new hardware item: run the three tests on a Pi 5 in weeks 1-2 and record the figures; a miss there is a real failure of the robot's figure | no | no |
| C. Like B, and also run the three tests once more in their own fresh process at the end of `run_all.sh` | adds a step; the suite run still counts them; the fresh-process result tells a machine-state miss from a slow code path | no | no (it adds evidence, removes nothing) |
| D. Change the method (median, more runs, wall time, a host factor) | the tests measure something else | in effect yes | yes |
| E. Skip or mark as expected to fail on hosts | | | yes: forbidden by the ground rules |

**Recommended: B** (C is a cheap addition if the lead wants the evidence; it changes `run_all.sh`'s step list and
the step counts the records quote, so it costs a documents update). B states where the figure belongs (the body stop
must not wait on the robot, not on a development machine), keeps every test and the 5 ms exactly, and turns the
real question into a measurable hardware item. Because the Pi 5 has not been measured and may well be slower than
this host, B can show a real problem later; that is a reason for B, not against it.

## 5. Already closed, or stale, but still written as open

- **A06** ("70 new files"): closed in `landing/CHECK-FIX.md` line 17; nothing left.
- **A05** (the "candidate" wording): both pages are reworded (`FOUNDER_DECISIONS.md` line 5, `apply/LANDING.md` lines
  10-11), yet `landing/CHECK-FIX.md` line 47-48 "Still left" still lists it. Only the second read is open (P7).
- **A03**: "None" in `landing/CHECK-AUDIT.md`; nothing to do.
- **The chip image** "was not built (its toolkit is not installed here)" (`apply/OPEN-ITEMS.md` line 223): the cross
  compiler and its libraries are installed today (P9 probe); only the SDK is missing, and it can be fetched. The
  firmware record's own wording "no pico-sdk" (`firmware/VERIFICATION.md` line 153) is the accurate one.
- **B202 line numbers**: `OPEN-ITEMS.md` line 198 and `CHECK-BODY.md` name lines 92, 324 and 349; the text is now on
  lines 94, 326 and 351.
- **Three of the six "notes with no end state"** (`OPEN-ITEMS.md` lines 279-290: the guest line, the harness, the
  expression-map reading) are closed by its own "Update after landing"; the section heading still says six.
- **"Integration was not re-run for revision C; STATUS.md quotes the revision B run"** (`apply/docs/REPORT.md` §7):
  `docs/STATUS.md` line 29 now quotes the revision C record, and the landing ran `run_all.sh` to "ALL PASSED".
- **The 10 revision C protocol scenarios "the firmware team must run"** (`apply/protocol/REPORT.md` "Not done"): the
  landing ran 93 of 93 scenario runs.
- **"Not run: the paid model checks"** (`OPEN-ITEMS.md` line 216): closed (its update says so); the section body was
  left as written on purpose.

## 6. Totals and the order of work

**Rows per class (66 rows; counted from the class column of section 2 by a script):**

| Class | Rows | Row numbers |
|---|---|---|
| CLOSE NOW | 23 | 5, 8, 9, 10, 11, 12, 13, 15, 17, 18, 21, 22, 23, 25, 26, 28, 29, 30, 42, 43, 44, 45, 48 |
| MIND LANE | 14 | 6, 16, 27, 31, 32, 33, 34, 35, 36, 37, 38, 40, 41, 64 |
| NEEDS HARDWARE | 6 | 1, 3, 4, 20, 55, 56 |
| FOUNDER | 2 | 2, 39 |
| LEAVE | 21 | 7, 14, 19, 24, 46, 47, 49, 50, 51, 52, 53, 54, 57, 58, 59, 60, 61, 62, 63, 65, 66 (65 and 66 are closed in fact) |

**The CLOSE NOW work in the order I would do it** (cheap text first, then the code changes, then the runs; one heavy
job at a time):

| Order | Package | Rows | Engineer time | Computer time | Scratch disk |
|---|---|---|---|---|---|
| 1 | P3 T03/A04 | 15 | 5 min | - | - |
| 2 | P1 T01 | 12 | 15 min | - | - |
| 3 | P2 T02a | 13 | 15 min | 10 min | 200 MB |
| 4 | P4 B202 | 8 | 15 min | 2 min | - |
| 5 | P5 B401 | 11 | 10 min | 1 min | - |
| 6 | P17 the 5 ms decision record | 5 | 30 min | - | - |
| 7 | P7 second read | 43, 44, 45 | 45 min | - | - |
| 8 | P10 integration records | 25, 26 | 30 min | 5 min | - |
| 9 | P11 set-up guide lines | 23 | 45 min | - | - |
| 10 | P6 B203 and "candidate" rows | 9, 42 | 1 h 15 min | 5 min | 10 MB |
| 11 | P8 B206 | 10 | 2 h | 10 min | 50 MB |
| 12 | P9 chip image and firmware record | 17, 28 | 1 h | 45 min | 300 MB |
| 13 | P12 drawings hand check and negative test | 29, 30 | 2 h | 5 min | 50 MB |
| 14 | P13 drawings repeat test | 48 | 30 min | 10 min | 200 MB |
| 15 | P14 head keep-out map | 18 | 1 h 30 min | 50 min | 300 MB |
| 16 | P15 desk-edge clip | 21 | 3 h | 20 min | 100 MB |
| 17 | P16 internet install (only with 4 GB free) | 22 | 45 min | 30 min | 2.3 GB peak |
| 18 | the final run of every package check | all | 45 min | 45 min | 400 MB |
| | **Total** | | **about 16 h 15 min** | **about 4 h** | **2.3 GB at most at once** |

Cost: USD 0 (no paid model call in any of these).

## 7. How this page was made

Commands run for this page (2026-12-18, 08:47 to 08:58 UTC; scripts and logs in the round 6 scratch folder,
`sweep/`): reading the files named in section 1; `dpkg -l`, `arm-none-eabi-gcc --version`; `git ls-remote` of the
SDK and picotool tags; a shallow clone of the SDK tag into scratch (30 MB, deleted); `make_report.py` in a scratch
copy of `sim/` with `cmp` of its outputs; a MuJoCo test render; the three 5 ms tests' timed code run alone; a PyPI
reachability check; `df -h` (5.7 GB free); searches for every reader of the files the plans would change (each
search excluded the unseen sets' folders). No test, check, limit, spec or frozen set was changed.
