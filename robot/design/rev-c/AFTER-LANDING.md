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
- **The texts that describe today** were brought up to date (10 text files, commit `821fdfd`): revision C official
  since 2026-12-18, revision B history, no robot built. No figure, limit or spec changed; the documents check still
  passes with the same counts.

## Paid check 1: the brain with the real model, end to end (passed)

Record: `landing/PAID-CHECK-1.md`. One run, 05:40 to 06:10 UTC, in simulation on the C++ safety controller.

- 18 of 18 free steps passed, and the paid step passed 7 of 7 scenarios: stop on command, the model dies mid-drive,
  a table edge ahead, the brain unplugged, drive and knock, turn around beside an edge, asked to look too far. The
  two extra scenarios for the new head range passed on the virtual controller.
- None of the five stop rules fired. Head pitch stayed between 0 and 28 deg over 9,706 recorded frames (allowed
  -28 to 29). No driving while tall. No reversing more than it drove. The slowest sit-down after losing the brain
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
| **Notes for package owners** (from the texts round): `persona/README.md` line 190 heading says revision C is "in force only when the founder adopts" it; `persona/README.md` line 68 and `persona/VERIFICATION.md` line 506 call it an install copy "not installed"; `sim/SIM_REPORT.md` rows at lines 200-210 and 482-489 say "revision C candidate"; `persona/tests/test_persona.py` line 107 walks the unseen set (A01); `docs/STATUS.md` line 4 still says the paid checks and round 5 "are being run today" | persona, sim and documents owners; lead | a one-line update each at the next edit |
