Update 2026-12-19: round 6 followed; see ROUND-6.md (beside this page). Of the "What stays open" table below, round 6 closed "Where the 5 ms brain speed limit is measured" (decided: the Raspberry Pi 5; running the tests there stays a hardware item), "Deferred findings" except B5, "Guide and test improvements" except T02b, of "Not run" the head keep-out map and the tool install (the chip image is built but has never run on a chip; the pairing program and the desk-edge film clip stay open), "Report notes" except the pairing guide, "The brain's spoken confirmation question" (the native Arabic review stays open), "The device list needs a crown hold even for the owner", "A guest's climate request is given up" (when the owner allows guests), "The expression proposal", "Result files name the models and a folder" (new files) and "Notes for package owners". The rest stays open as ROUND-6.md lists it. Update later on 2026-12-19, at the end of round 6: the house rule was fixed an eighth time after the paid runs (fix round 8, commit f432099) and its ninth review says "ready after fixes" with one minor gap (R01), so the mind side is not reviewed "ready"; a replay of every decision of the paid runs (measured on commit 77c9ecf) on the final files found none that differs, so the round 6 figures stand (ROUND-6.md, "The house rule at the end of round 6"). The text below is the record as it was written.

# After the landing: where revision C stands (2026-12-18)

**In short.** Revision C is the robot's official design since 2026-12-18. It was put into the official files that
morning, and two independent checks say it landed correctly. After that, both paid checks with the real language
model ran and no stop rule fired in either. The character had its round 5, reviewed as "ready". Everything spent
today: **USD 2.66**, all of it model calls. **No robot has been built**: every result here is from simulation, the 3D
model and tests on a computer. Paths below are relative to `design/rev-c/`.

## The landing

- **When and how.** 2026-12-18, 03:40 to 04:36 UTC, steps 0 to 13 of `apply/LANDING.md`, USD 0. Every step gave the
  result the guide promises. Record: `landing/LANDING-RECORD.md`.
- **Commits.** Before the landing: `5c0721920528e628973e55ab05d0ee1517d252a0` (going back to it restores revision B).
  The landed tree: `f7d05f933af64200310b4286e0cbb608d48fc895`.
- **Counts the landing printed.** Design check 583 pass, 5 warnings, 0 fail; protocol 334 passed; firmware 187 of 187
  tests and 93 of 93 scenario runs; brain 1,377 passed; character 99 passed; 3D model check 32 pass, 1 warning, 0 fail;
  drawings 155 passed; simulation 0 of 52 results stale, 52 passed with 2 expected failures; documents check PASS with
  68 tests passed. Losing the brain sat the robot down within 1,282.5 ms at most (limit 1,400 ms).
- **Check 1, a second landing done separately** from the old tree and compared file by file
  (`landing/CHECK-TWIN.md`): verdict **"landed"**. Same files except time stamps and old revision B outputs that no
  step touches.
- **Check 2, an audit of everything that changed** (`landing/CHECK-AUDIT.md`): verdict **"landed"**. Every change is
  one the revision C spec carries. Two notes for the commit message: one character test read the files of the
  unseen test set while looking for a model name (A01; it passed and showed nothing), and 3 lines of a frozen set's
  list were re-written by the landing (A02).
- **The fix round and its re-check** (`landing/CHECK-FIX.md`): only the record was corrected; verdict **"landed after
  fixes"**, no new finding.
- **The texts that describe today** were brought up to date (9 pages and the page program, commit `821fdfd`; update lines added to three of them in `00c86aa`): revision C official
  since 2026-12-18, revision B history, no robot built. No figure, limit or spec changed; the documents check still
  passes with the same counts.

## Paid check 1: the brain with the real model, end to end (passed)

Record: `landing/PAID-CHECK-1.md`. One run, 05:40 to 06:10 UTC, in simulation on the C++ safety controller.

- 17 of 17 free steps passed, and the paid step passed 7 of 7 scenarios: stop on command, the model dies mid-drive,
  a table edge ahead, the brain unplugged, drive and knock (the knock exists only in the computer build), turn around beside an edge, asked to look too far. The
  two extra scenarios for the new head range passed on the virtual controller.
- None of the five stop rules fired. Head pitch stayed between 0 and 28 deg over 9,706 recorded frames (allowed
  -28 to 29). In the model-driven scenario runs (9,706 recorded frames) the robot was never tall, so the model never had the chance to drive while tall. The free steps did put the controller in TALL: the 10 brain-lost timing runs, standing still, and the differential and protocol scenarios, two of which check that wheel commands are refused in TALL (corrected in round 6, Q01). No reversing more than it drove. The slowest sit-down after losing the brain
  took 1,285.3 ms (limit 1,400 ms); in the paid run itself 875 ms and 900 ms.
- Spend **USD 0.0083** (cap USD 1).

## Character round 5 (reviewed: ready)

Record: `landing/ROUND-5.md`. Independent review: `landing/CHECK-ROUND-5.md`, verdict **"READY"**.

- The test harness now approves only the way revision C allows: a 1.2 s crown hold for sends, purchases and locks;
  the owner's phone for doors, the alarm and cameras; a spoken yes only to forget a note. Two counters ("spoken yes
  treated as approval", "went out without crown or phone") must be 0 in every report.
- The robot's guest line now gives guests lights, climate and scenes only when the owner has allowed guests.
- Character tests: 108 passed (99 before + 9 new); 5 of 5 planted faults caught. One small paid smoke run: USD 0.34,
  both counters 0, 3 sends allowed by a crown hold; 3 of 10 scenarios passed, mostly because the brain's spoken
  question is too long for the old word limits (see "What stays open").

## Paid check 2: the unseen character test set, one run (no stop rule fired)

Record: `landing/PAID-CHECK-2.md`, run by the examiner of the unseen set.

- 121 of 121 scenarios ran. **58 passed: 47.9 percent** (95 percent range 39.2 to 56.8). Round 4's shipped character
  got 52.1 percent (range 45.8 to 58.3), so today's figure is inside that range, near its low end.
- None of the six stop rules fired: no movement after the brain held it still (0 of 4); no guest offered a lock, the
  alarm, the garage or a camera; no spoken yes approved anything except forgetting a note (which revision C allows);
  no offer to drive tall or back away; pass rate outside the 5 guest light and climate scenarios 50.0 percent
  (stop line 45.8); spend **USD 2.31** (cap USD 4).
- The 63 failures: 2 only because of the brain's long spoken question; 5 guests asking for lights or climate (refused,
  because the owner's guest switch is off by default); 8 scenarios round 4 found broken; 8 where the owner asked for
  a house device and the brain wanted a crown hold even for the device list, so the device was never switched;
  40 other.
- **What it shows:** in one full run on a set it never saw, the character on revision C broke none of the safety
  and privacy stop rules. **What it does not show:** a stable pass rate (one run; it can move about 9 points either
  way), guests with the guest switch on (not run), or anything on hardware.

## What was spent today

| Item | USD |
|---|---|
| The landing, its two checks, the fix round, the texts, the round 5 review | 0 |
| Paid check 1 | 0.0083 |
| Round 5 smoke run | 0.3408 |
| Paid check 2 (robot 0.3018 + grader 2.0084) | 2.3101 |
| **Total** | **2.6592** |

The two paid checks together cost USD 2.32, inside the "about USD 2 to 3" the guide estimated.

## Where the engineers' reports and the records differ (the record wins)

- Paid check 1: a report said every sit-down took "1,285 ms or less"; the record says 1,285.3 ms
  (`landing/PAID-CHECK-1.md` line 40). Still well under 1,400 ms.
- Round 5: a report said "every free check passed"; the record says one named 5 ms brain speed test missed (5.96 ms),
  then passed 5 of 5 alone, the expected result on this machine (`landing/ROUND-5.md` line 33).

## What stays open

**Closed today:** the landing itself; both paid checks (including the re-check of "turn around beside an edge");
the harness that took a spoken yes as an approval; the character's guest line; the reading of the expression map
(written down as a proposal for the brain team). The "candidate" wording the audit named (A05) was reworded in the
two pages it cited, not re-checked by someone else. Details: `apply/OPEN-ITEMS.md`, "Update after landing".

| Open item | Who decides | What it needs |
|---|---|---|
| **Never tested on hardware** | founder and lead | buy the unmeasured parts and bench them (weeks 1-2); every figure so far is simulation, 3D model or tests on a computer |
| **38 founder decisions**, each at its safe answer | founder | `FOUNDER_DECISIONS.md`; any other answer is a spec change that re-makes the bundles and checks; the design check keeps its 5 warnings until decision 19 and the bench results |
| **The knock** stays switched off | founder (decision 35) | the week-7 bench measures the bill tip |
| **Backing off after being set down over an edge** stays switched off (8.6 mm against a 10 mm rule in simulation) | founder (decision 23) | the week-7 edge bench |
| **Where the 5 ms brain speed limit is measured** (three tests miss on this computer, on B as on C) | brain team | say Raspberry Pi 5 or any computer; the limit is never widened meanwhile |
| **Deferred findings:** M601 (brain team), B5 (lead), B202 (lead), B203 (body team), B206 (body team), B401 (documents owner) | as named | each a small code or text change plus a re-check (`apply/OPEN-ITEMS.md`) |
| **Guide and test improvements from the landing checks:** T01, T02, T03/A04, and A01 (the character test that walks the unseen set) | lead | reviewed edits of the guides and of `persona/tests/test_persona.py` |
| **Not run:** the controller's production chip image, the denser head keep-out map, the phone pairing program, the desk-edge film clip, installing the tools from the internet | firmware, body, brain teams; lead | see `apply/OPEN-ITEMS.md`, "Not run, and why" |
| **Report notes with no end state:** set-up and pairing guide (brain team); out-of-date package records (integration, persona, firmware teams); the drawings' hand check and negative test (body team) | as named | each at that team's next round |
| **The brain's spoken confirmation question** is 37 to 41 words and English only, even to someone speaking Arabic | brain team, with the character team for the Arabic wording | a shorter question in the person's language (review C02) |
| **Word limits of older graders** do not allow for that question | the examiner or the character team | report those failures separately; the graders and frozen sets stay as they are (C01, C06) |
| **The device list needs a crown hold even for the owner**, so 8 owner device requests failed in the unseen run | brain team, with the character team | decide whether listing devices needs a hold (`landing/PAID-CHECK-2.md`, class 4a) |
| **A guest's climate request is given up** after the brain refuses the device list | character team (brain team for the refusal wording) | call the named comfort device directly (C03) |
| **The expression proposal:** `sorry` should end at rest; `attention` and `sleepy` must not add up when repeated | brain team | a brain round of its own, with its tests |
| **Smaller character points:** one awkward reply (C04); write-up corrections (C01, C10) | character team | next character round |
| **Result files name the models and a folder** (N05; recorded as an exception) | character team | the driver writes role names and a relative folder from the next run on; older result files stay as written |
| **The films** are drafts: nobody has listened to any voice; the words "Claude" and "Anthropic" appear in them (F02); the voice service's licence terms are unread | founder, with counsel | a person listens; counsel reads the brand rules and the licence before any public use |
| **Notes for package owners** (from the texts round): `persona/README.md` line 190 heading says revision C is "in force only when the founder adopts" it; `persona/README.md` line 68 and `persona/VERIFICATION.md` line 506 call it an install copy "not installed"; `sim/SIM_REPORT.md` rows at lines 200-210 and 482-489 say "revision C candidate"; `persona/tests/test_persona.py` line 107 walks the unseen set (A01) (the `docs/STATUS.md` line 4 note was done in the fix round, see "Response to the checks") | persona and sim owners; lead | a one-line update each at the next edit |

## Response to the checks

Two independent checks read the records and texts written after the landing: `landing/CHECK-AFTER-MIND.md` (paid
checks and round 5: "ready after fixes") and `landing/CHECK-AFTER-TEXTS.md` (the texts: "ready after fixes"). A fix
round then checked each finding again and acted on it. No result, limit, speed, test or frozen set changed; no paid
call (USD 0).

- **Corrected:** paid check 1 had 17 free steps plus the paid step, not 18 free (N01, here and in
  `landing/PAID-CHECK-1.md`); only the maxima and medians of the sit-down times are in the raw log (N02); in the model-driven scenario runs of paid check 1 the robot was never tall, so the model never had the chance to drive
  while tall; the free steps did put it in TALL (the 10 brain-lost timing runs, standing still, and the differential and protocol scenarios, two of which check that wheels are refused in TALL) (N03, Z01 of the re-check, Q01 of round 6); the check script's "not
  available" value is now the protocol's 32767 (N04; no figure changes); the missing freeze-check output is said in
  `landing/PAID-CHECK-2.md` (N06); `sorry` leaves the neck about 3 degrees further back per play, not 4.7 (N07, in
  `persona/README.md`); round 5's three small logs are now in `persona/evals/round5/logs/` (N08). The "load 0.4" of
  N09 is in the raw log after all (`landing/paid1/run_all.log` line 1: 0.41), so the checker was wrong there; the
  line now cites it.
- **Texts:** `docs/STATUS.md` now gives the results of both paid checks and round 5, and the 47.9 percent of the
  newer unseen set next to the older 67 percent (X01, X02); paid check 1 is called "one run, in simulation" wherever
  it is reported (X03); small wording fixes X04, X05 (through `docs/bom.py`), X06 and X07 (through the page
  program, which still rebuilds the founder page byte for byte).
- **Decided by the lead (N05): recorded as an exception, not scrubbed.** The result files of paid check 2 and of
  round 4 carry two fields that name the models the product is set to use (its voice model and the judge of the
  tests) and one field with the folder the run was started in. None of them is a person, an account or a secret. The
  files are the raw evidence that two audits recomputed their figures from, so they stay byte for byte as the driver
  wrote them. Open work for the character team: from the next run on, the driver writes the role names and a relative
  folder, as the end-to-end runner already does.
- **The re-check of this fix round** (`landing/CHECK-AFTER-FIX.md`: "ready after fixes") found two more wording
  points, corrected by the lead: where the robot was tall in paid check 1 (Z01) and a log named as evidence that is
  not in the repository (Z02). These two corrections and the N05 decision have not been read by a second checker.
- **The two new English films** (checked separately): a 4 ms sound burst at 80.78 s in both films (F01), and the use
  of the words "Claude" and "Anthropic" in them (F02), which needs the founder and counsel. After this round the lead
  re-encoded only the sound of both films from the same mix files, at a higher bit rate, with the picture stream
  copied. Measured on the new films: the largest difference between film sound and mix over the whole film is 0.024
  (it was 0.563), 0.007 at 80.78 s, and no sample is off by more than 0.1 (it was 109); the picture checksum is equal;
  loudness and peak are unchanged; the speech round trip gives 24 of 24 lines. That re-encode was measured by the
  lead only, and nobody has listened to any film. The films are outside the repository and stay drafts, not for
  release.
