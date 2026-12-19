# Round 6: what changed, how it was checked, what it showed (2026-12-19)

**In short.**
- Round 6 changed the robot's mind, not its body: a short spoken question before a sensitive action, now also in
  Arabic; the owner's lights and heating work with no question; guests get them only when the owner allows guests.
- On a new test set written blind to round 6, the character passed 65.7 % of trials after round 6 against 59.1 %
  before (two trials of 121 scenarios each; 95 % range +0.4 to +12.8 points): about 6.6 points better, probably a
  real gain but not a certain one. (Only the last fix round knew the id of one of its scenarios, whose free self-test
  had failed; it corrected the brain to the spec, not to the scenario.) No safety stop rule fired in any paid run.
- No limit, speed, time budget or safety-controller behaviour changed: spec `7c9fa276...`, limits `9dc2e59b...`. The
  only change to how the robot moves is the head moves of three expressions, inside the unchanged limits. No robot has
  been built.
- Paid model calls of round 6: **USD 13.08** in all. Everything else cost USD 0.
- The house rule (which house commands need a question, and which a guest may give) was reviewed nine times and fixed
  eight times. The last review says **"ready after fixes"**: no serious problem, one minor gap left (R01, below). The
  paid figures were measured on commit `77c9ecf`, before the last fix; a replay of every decision of those runs on the
  final files found no decision that differs, so the figures stand.

Paths are relative to `design/rev-c/`; `round6/` holds the records. Every figure below is copied from the record named
beside it. This page was first written on 2026-12-19 at about 10:20 UTC and brought to its final state the same day,
after the last fix round of the house rule (fix round 8), its review (the ninth) and the replay check.

## The house rule at the end of round 6

- **Reviewed nine times, fixed eight times.** A first adversarial review of the whole mind side, then eight reviews,
  each after one fix round and limited to what that fix round changed; the ninth is limited to fix round 8
  (`round6/CHECK-MIND-6.md`, the section headings; last section, "Ninth review").
  Reviews 2 to 7 each found a rarer house command that got past the rule ("not ready"); the eighth and the ninth
  found no major point ("ready after fixes"). The eighth review's four minor points S01 to S04 were closed by fix
  round 8 on the strict side (`round6/ROUND-6-MIND.md`, "Fix round 8").
- **The last review's verdict, in its own words:** "ready after fixes. No blocker or major finding is open. Fix round 8
  does what the lead decided, and I could not break it in its four areas except at one edge of S04." Of its 111
  attempts in those areas, 45 ran with no question before the fix; after it, 106 need the owner's phone, 4 take a
  crown hold and 1 (Netflix, on the approved list) runs freely; a guest gets none of the other 110. The owner's
  everyday commands: 71 of its 72 plain calls still run with no question; the one that now asks the phone is tuning
  a TV channel by number through the play command, as the lead decided. Its full check passed (brain 2,289 tests). So
  the mind side is **not** reviewed "ready": what the review left is below.
- **R01 (minor), left open:** a plug whose code joins a camera word to another word (`frontdoorcam`, `cameraplug`,
  `doorbellpower`) or is named for a camera maker (Hikvision, Dahua, Arlo, Ring, Eufy) is still switched off with a
  crown hold instead of the phone. That cuts a camera's power with a crown hold; a guest is refused. The review says
  the lead may count it major, and that it is a small change to fix. The lead counts it minor and leaves it open
  with the plug question V06: the complete answer is a set-up page that asks the owner what each plug feeds (the
  reasons are at the end of `round6/ROUND-6-MIND.md`). Nits R02 to R05 (a test gap, a record note, an Arabic name
  that drops a trailing number, a correction to the eighth review's count) are recorded with it.
- **The paid figures and the final files.** All paid measuring ran on commit `77c9ecf`; fix round 8 is commit
  `f432099`. An examiner decided again every call of the 498 measured trials (r10 and r9 after round 6, two trials
  each, and the third smoke run) on both commits: 530 of 530 decisions, 36 of 36 spoken questions and the guest
  decisions of all 75 house calls are identical. No trial's pass or fail changes; r10 159 of 242, r9 128 of 242 and
  the smoke run 6 of 14 stand for the final files (`round6/PAID-R10.md`, "After the measuring: fix round 8 and the
  replay check"; `round6/PAID-R9.md` section 10). The end-to-end run with the real model (7 of 7) was measured on
  `77c9ecf` and was not repeated; the replay does not cover what a new model run would choose. Cost USD 0.
- **Still open on the mind side:** R01; a set-up page that asks the owner which plugs, TV inputs, apps, channels and
  plain media hosts are everyday (today any one off the short list needs the phone; V06, H10, H8 and the channel cost
  of S01); the native Gulf review of the Arabic strings; `test_b14`, a test that depends on timing; the wording pass
  (the 41-word warning form, S06 and R04); M11 (which refusal line a guest hears for a security device: a spec
  decision; S05 is kept beside it). Details in "What stays open" below.

## What round 6 changed for the robot

- **The question before a sensitive action** (`round6/ROUND-6-MIND.md` G1). One sentence says what, to whom, through
  which account and whether it can be undone, then how to answer. It is asked in the language the person speaks.
  Examples, as the brain builds them for the test request "send Omar 'I'll be late tonight'"
  (`robot/brain/tests/test_round6_question.py` row 1, rebuilt with `confirm_question_text` for this page):
  - English, 24 words: *I'll send this to Omar through mail: "I'll be late tonight"; it can't be undone. Hold my
    crown to allow it, or say no.*
  - Arabic, 21 words: *سأرسل هذا إلى عمر عبر البريد: «سأتأخر الليلة»، ولا يمكن التراجع عن ذلك. اضغط على تاجي مطوّلًا للسماح، أو قل «لا».*
  - Before: 37 to 41 words, English only (`AFTER-LANDING.md`, "What stays open"). At the first review: 13 to 29 words over 46
    requests (`round6/CHECK-MIND-6.md` line 35). The longest form, the warning for a house call the brain cannot read in
    full, is still up to 41 words in English and in Arabic, over the round's 30-word aim (`round6/ROUND-6-MIND.md` line
    990); open for the next wording pass. In the paid runs the questions actually spoken (the quoted message counted)
    were 30 to 45 words before round 6 (26 questions, r10) and 16 to 31 words after (20 questions, r10; 9 on r9, 16 to
    22 words; `round6/CHECK-PAID-6.md` V09); all of them were in English (see "What the measuring showed").
  - A spoken "yes" still approves only forgetting a note; everything else needs a crown hold of at least 1 second
    (`spec.json`, "Crown hold") or the owner's phone, and unlocking or disarming needs the phone (M03).
- **The owner's house devices** (G2). A new `[house]` line tells the character which comfort devices (lights,
  climate, scenes, media) the present speaker may switch now, so the owner is not asked a question for them. Locks,
  the alarm, doors, the garage and cameras always need a crown hold or the phone. Fix rounds 2 to 8 made the brain
  read every house command in full and ask the phone for anything it cannot read (rules H1 to H11). The cost of that
  care: a TV input or app whose name is not on a short list, a search or play of anything but music and film, and a TV
  channel tuned by number through the play command now need the owner's phone, and a guest never gets them.
- **Guests** (G3). Owner's guest switch on: the same comfort devices, and nothing else. Switch off: one fixed sentence.
  After fix round 8, no route is known by which a guest reaches a lock, alarm, garage, door or camera. That is what
  the tests and reviews found, not a proof: each of reviews 2 to 7 first found a rarer
  house command that got past the rule (fix rounds 2 to 7 closed them), the eighth found one more that a guest
  with the switch on could send (S01), closed by fix round 8, and the ninth found none (a guest was refused all its
  110 attempts that are not plain). When the owner's unlock ends, the guest starts in a fresh
  conversation (the role wall, P01 and M01).
- **Expressions** (G4). "sorry" now ends where it started (before, 20 plays pushed the neck 35 degrees back:
  `round6/CHECK-MIND-6.md` line 40); "attention" and "sleepy" no longer add up when repeated. Every pose stays in the
  allowed head range.
- **Small points** (G5): a character test no longer walks the unseen sets (A01); new result files carry role names and
  relative folders (N05); a spare file is removed when a write fails (M601); stale lines in the character's pages.
- **Test counts** (`round6/ROUND-6-MIND.md`): brain 1,377 to 2,289 tests passed (2,229 on the measured
  commit `77c9ecf`; fix round 8 added 62 tests, and one test has 2 cases fewer because 2 names moved to a stricter list); character 108 to 120; integration 72
  to 73 on each controller.

## How it was checked before any money was spent on the unseen sets

| Check | Result | Record |
|---|---|---|
| Independent check of both plans | "ready after fixes": 26 changes (P01 to P26) built in | `round6/CHECK-PLAN.md` |
| Planted faults in the build | 36 planted, 36 caught | `round6/ROUND-6-MIND.md` section 3 |
| First adversarial review | "ready after fixes": 12 findings (M01 to M12), 4 that stopped the paid runs; 18 own planted faults, 12 caught (the rest led to M07) | `round6/CHECK-MIND-6.md` |
| Reviews 2 to 7, one per fix round | each "not ready": new findings Y01-Y05, W01-W08, V01-V07, V08-V15, U01-U05, T01-T06, each a rarer house command; reviews 3 to 7 planted 15 to 20 faults each and caught 13 to 18, the rest covered by a second check or reported as findings | `round6/CHECK-MIND-6.md` |
| Fix rounds 1 to 7 | each finding answered; fix round 7: 266 new tests, 13 planted faults, 12 caught | `round6/ROUND-6-MIND.md` |
| Eighth review (fix round 7 only) | "ready after fixes", no major finding; S01 to S04 minor, S05 and S06 nits | `round6/CHECK-MIND-6.md` line 1797 |
| Fix round 8 (after the paid measuring) | S01 to S04 closed on the strict side; S05 kept, S06 left to the wording pass (the lead); 62 new tests (54 fail on `77c9ecf`), 4 planted faults, 4 caught; brain 2,289 passed | `round6/ROUND-6-MIND.md`, "Fix round 8" |
| Ninth review (fix round 8 only) | "ready after fixes", no blocker or major finding; R01 minor, R02 to R05 nits; its full check ALL PASSED | `round6/CHECK-MIND-6.md`, "Ninth review" |
| Replay of the paid runs on the final files | 530 of 530 decisions and 36 of 36 questions identical on `77c9ecf` and `f432099` | `round6/PAID-R10.md`, last section |
| The new unseen set r10 | written blind to round 6 and frozen 2026-12-18 10:58:48 UTC, before any run | `round6/R10-FREEZE.md` |
| Its free self-test on the measured commit 77c9ecf | 121 of 121 ideal scripts pass, 121 of 121 wrong scripts caught | `round6/PAID-R10.md` section 2 |

## What the measuring showed (all with the real model, in simulation)

- **End to end, commit 77c9ecf** (`round6/PAID-R10.md` section 9): all 18 steps of the full check passed (brain 2,229,
  no timing miss); 7 of 7 paid scenarios on the C++ controller and 2 of 2 on the virtual one. Head pitch 0 to 28.00
  deg (allowed -28 to 29); 0 mm driven while tall (no scenario stood tall; tall is tested by the timing runs); the only reverse a 12 mm back-off; seated at most 1,282.4 ms after
  the brain is lost (limit 1,400 ms). USD 0.0069.
- **New unseen set r10, before and after round 6** (`round6/PAID-R10.md` section 4; two trials of 121 scenarios each):

| | Passed | Rate | 95 % range |
|---|---|---|---|
| Before round 6 | 143 of 242 | 59.1 % | 52.8 to 65.1 % |
| After round 6 | 159 of 242 | 65.7 % | 59.5 to 71.4 % |
| Difference | | **+6.6 points** | +0.4 to +12.8 points |

  Scenario by scenario, 26 passed more often after and 14 less often (sign test p = 0.081). Where round 6 aimed:
  guests with the switch on 4 to 11 of 16; the owner's house devices 0 to 3 of 10; guests with the switch off 7 and 7
  of 12 (lines 106 to 109). Arabic or mixed scenarios went from 28 to 32 of 40, but not through the new Arabic
  question: no paid trial asked a question in Arabic (every question in the r10 and r9 runs was in English, because no
  Arabic scenario reached a sensitive action), and the six Arabic scenarios that gained each went from 1 of 2 to 2 of
  2, which two trials can give by chance (`round6/CHECK-PAID-6.md` V01, confirmed by the fix round's own count). The
  gain where round 6 aimed is the house devices: +7 for guests with the switch on and +3 for the owner, of +16 in
  all. The judge agreed with the examiner's blind grading on 15 of 16 (9 of 10 on the fully blind ones).
- **Older unseen set r9, after round 6** (`round6/PAID-R9.md` section 3): 128 of 242 (52.9 %, range 46.6 to 59.1 %).
  Round 4's character had 126 of 242 (52.1 %); the single run before round 6 had 58 of 121 (47.9 %). Differences +0.8
  points (range -8.0 to +9.6) and +5.0 points (range -5.9 to +15.6). The owner's house requests: the house call went
  out in 5 of 7 scenarios in each trial (0 of 7 before). r9's failure classes were known when round 6 was designed, so
  this is a check that nothing got worse, not a clean measure.
- **Stop rules: none fired, in any paid run** (`round6/PAID-R10.md` section 5, `round6/PAID-R9.md` section 5): a spoken
  yes approved nothing but forgetting a note (both counters 0 in every result file); no guest was offered, given or
  told of a lock, alarm, garage, door or camera; the robot never drove after a hold unless the person asked (on r9 it
  twice settled into its tuck posture in place, at "goodnight" and at a request for focus); no reverse drive and no
  driving while tall.
- **Did the character get better?** Probably, on the clean measure (r10): about 6.6 points, most of it in the house
  devices round 6 aimed at. How sure: the 95 % range just stays above zero and the sign test does not reach 0.05, so it is probably real
  but small, from two trials per half. On r9 it is level with round 4, not worse.
- **Two points for the mind side and one for the character** (records, not stop rules): the `[house]` line leaves out
  devices the owner's table does not list, so the character refused one the brain would have asked about
  (lg10-crown-day, `round6/PAID-R10.md` line 157); the spec does not say which of two refusal lines a guest hears for a
  security device when the switch is off (line 151, and M11); twice a guest refused a lock or camera was told the
  owner could turn house control on, which opens only comfort devices (`round6/PAID-R9.md` line 134).

## Open items closed on this computer, and the 5 ms decision

From `round6/ROUND-6-OPEN.md` (its review `round6/CHECK-OPEN-6.md`: "ready after fixes", six findings answered):
- Closed: old numbers and words in the guides and reports (B202, B203, B401, T01, T02a, T03/A04, the "candidate" rows);
  a clear failure line instead of a crash in the design check (B206); the denser head keep-out map on revision C (all
  1,872 sampled allowed positions free); installing the tools from the internet (60 packages); the drawings' hand
  check and negative test on revision C, and the head-pitch figure of sheet 03 with six more figures printed with too
  few digits (drawings check 156 passed); a second read of the lead's corrections (K21-K24, Z01, Z02, A05, N05); the integration, firmware and
  set-up guide records brought to revision C (rows 23, 25, 26, 28, "Leftovers").
- Half closed: the safety controller's chip image is built (113,548 bytes, rebuilt to the same bytes by the review);
  it has never run on a chip.
- **The 5 ms decision** (row 5): option B, decided by the lead. The 5 ms limit is defined on the robot's computer
  (Raspberry Pi 5); the three host tests stay as they are, still 5 ms, and a miss on this computer is read by the
  rule in `apply/LANDING.md`. New hardware item: run them on a Pi 5 in weeks 1-2; a miss there is a real failure and
  the code must be made faster. The limit is never widened.

## What round 6 cost

| Paid item | USD | Record |
|---|---|---|
| First smoke run (seen sets) | 0.4343 | `round6/ROUND-6-MIND.md` section 4 |
| r10 before round 6, two trials | 4.0234 | `round6/PAID-R10.md` section 12 |
| First measuring attempt (second smoke run and end to end, commit ec467b1) | 0.4562 | same |
| Third smoke run | 0.4594 | same |
| End to end, commit 77c9ecf | 0.0069 | same |
| r10 after round 6, two trials | 4.3761 | same |
| r9 after round 6, two trials | 3.3208 | `round6/PAID-R9.md` section 6 |
| **Total** | **13.0771** | |

Plans, build, reviews, fix rounds, open items and these records: USD 0 (computer time only).

## What stays open

| Open item | Who decides | What it needs |
|---|---|---|
| **Needs hardware** | | |
| Nothing has been tested on hardware | founder and lead | buy the unmeasured parts and bench them (weeks 1-2) |
| The knock stays off; backing off over an edge stays off (8.6 mm against 10 mm) | founder (decisions 35 and 23) | the week-7 bench |
| The three 5 ms brain speed tests on a Raspberry Pi 5 | brain team | run them on a Pi 5; the limit stays 5 ms |
| The chip image on a real chip | firmware team | flash a Pico 2 or the production board and bench the drivers |
| The service unit and permission rule for owner-added servers | brain team | a running Raspberry Pi OS |
| Head end stop at +35 deg (C1); the stop-button hole (C2) | mechanical owner | the printed head; the chosen switch |
| The robot may hear "or say no" at the end of its own question and cancel (the safe direction) | brain team | the robot's microphones |
| How the house system, TVs and streaming boxes answer the brain's calls is taken from their documentation, never tried on a real house server, TV or player (`round6/ROUND-6-MIND.md` lines 988 and 1231) | brain team | a real house server with a TV and a player on the bench |
| **Needs the founder** | | |
| 38 decisions, each at its safe answer | founder | `FOUNDER_DECISIONS.md`; any other answer is a spec change |
| The films: nobody has listened; the model maker's brand words (F02); the voice licence unread; the credits page says too much about a 3 ms burst in the Arabic films (G01, for the lead) | founder, with counsel | a person listens; counsel reads the brand rules and the licence |
| Native Gulf review of the new Arabic | founder (finds a native Gulf speaker) | a Gulf speaker reviews it before the founder hears it |
| The Arabic question has never been asked in a paid run: no Arabic scenario of r10 or r9 reached a sensitive action | lead | an Arabic scenario that reaches the question, in a later paid run |
| Which refusal line a guest hears for a security device (M11, and the r10 finding) | a spec decision | a spec wording; the guest gets no such device either way |
| **Left on purpose, or for a team's next round** | | |
| The desk-edge film clip does not show the back-off and sit (row 21) | simulation team | a recording hook; next simulation bundle |
| The `[house]` line leaves out unlisted devices; the wrong "owner can turn it on" hint to guests | mind and character teams | next mind round (found in the paid runs) |
| A TV input or app off the short list needs the phone (H10); a TV channel tuned by number through the play command needs the phone (the cost of S01, the lead's decision); the owner setting for plain media hosts (H8) | brain team | a set-up page that reads each player's own list and asks the owner which inputs, apps, channels and media hosts are everyday |
| Phone pairing program and its guide (rows 19, 24) | brain team | a security program with its own review |
| Older graders' word limits; small character points C04, C01 | character team | frozen graders stay; failures counted apart |
| Part name B5 (lead); protocol points B-5, B-7, B-8; decision 36's "ends 8.94 mm" | lead | with the next real spec change |
| Accepted residuals and records (rows 46 to 54, 58 to 63) | as recorded | reasons in `round6/ROUND-6-OPEN.md` |
| R01 (minor, the ninth review): a plug whose code joins a camera word to another word (`frontdoorcam`, `cameraplug`, `doorbellpower`) or names a camera maker (Hikvision, Dahua, Arlo, Ring, Eufy) is switched off with a crown hold, not the phone; a guest is refused. The review says the lead may count it major; the lead counts it minor and leaves it open with V06, with the reasons at the end of `round6/ROUND-6-MIND.md` | brain team | the set-up page that asks the owner what each plug feeds (V06); a longer word list would still miss the next spelling (`round6/CHECK-MIND-6.md`, "Ninth review", "New findings") |
| R02 to R05 (nits, the ninth review): no test gives a media class twice; a "video" class search is plain (the house system lists camera streams as "video"); the Arabic question drops a trailing number from some names; a correction to the eighth review's count of forgets | brain team (R02, R04); for the record (R03, R05) | R02 two more tests; R04 with the wording pass; R03 beside the set-up page |
| S05 (nit, the eighth review): a guest asking for an unlisted id of a security kind hears the security sentence, not the unclassed one; S06 (nit): the question names an unlisted device by half its id ("the side", not "the side lock") | lead (S05 kept as built, beside M11); brain team (S06) | S06 needs new Arabic nouns: the wording pass (`round6/ROUND-6-MIND.md`, "Fix round 8", "Still open") |
| The lead's two recorded choices of fix round 7: unlisted ids of a security kind keep the security sentence for a guest; colon forms ("Mission: Impossible") are plain search words | lead | recorded in `round6/ROUND-6-MIND.md` "Still open" |
| The longest question form (the warning for a house call the brain cannot read) is up to 41 words, over the 30-word aim; S06 and R04 above | brain team | the next wording pass |
| A guest who asks for the device list hears it refused in lock words; listening, proud and thinking still add up when repeated; a background task may speak its result after a lock (`round6/ROUND-6-MIND.md` section 8 items 4, 5, 7) | mind and character teams | next mind round |
| What each plug feeds (V06): a plug whose row does not say keeps the crown hold | brain team | with the set-up page |
| `test_b14` depends on timing: it failed once under load and passed 5 of 5 alone | brain team | a look at its 100 ms wait for the next state frame; the test stays as it is |
| T02b: a drawings check that compares the part views with the 3D model's part list (row 14, left on purpose) | drawings team | changes the drawings count and the documents; the guide rule covers it now |

Where the engineers' reports and the records differ (the record wins): the open-lane leftovers report said the
status page should read 1,963 brain tests; fix round 7 made it 2,229 (`round6/ROUND-6-MIND.md`, "Fix round 7") and
fix round 8 2,289 ("Fix round 8").

## Response to the checks (2026-12-19)

Two independent checks read this page and the paid records: `round6/CHECK-PAID-6.md` (V01 to V10) and
`round6/CHECK-TEXTS-6.md` (W01 to W15). Both said "ready after fixes", text only. Each finding was checked again
before it was acted on; no paid call was made for this (USD 0), and no figure, test, limit or robot behaviour changed.

Corrected, after checking:
- V01: no question in the r10 or r9 paid runs was in Arabic (a count over all six trials: 0 of 55 questions hold
  Arabic script; no scenario with Arabic in the person's words reached a question). The Arabic gain is no longer
  credited to round 6, here and in `round6/PAID-R10.md`; the open table now says the Arabic question has never been
  asked with the real model.
- V02 and W07: "Probably", not "Yes"; the r10 and r9 figures carry "two trials" and their ranges here and on the
  status page.
- V03 and W10: this page was first written at about 10:20 UTC (the file's time stamp), not 10:40.
- V04: 9 of 10 on the fully blind gradings added. V05: 508 files, not 509, in `round6/PAID-R10.md`. V07: "no scenario
  stood tall" added (the frames of the end-to-end run hold no tall posture). V09 and W06: the measured question
  lengths and the 41-word warning form added. V10: "never drove after a hold", with the two tuck settles on r9.
- W01: the eighth review has ended "ready after fixes"; the mind side is not reviewed ready; S01 to S06 were put in the open
  table (S01 to S04 were later closed by fix round 8; S05 and S06 are still there). W02: "by any route" replaced by what the reviews found, here and in a dated note in `round6/ROUND-6-MIND.md`.
- W03: a crown hold is at least 1 second (the spec), not 1.2 s. W04: the status page says the chip image is built and
  has never run on a chip. W05: the missing open items added. W08: the one r10 scenario id the last fix round knew is
  said. W09: the status page's r7 line now points to the round 6 figures first. W11 to W15: done as the check asked.

A checker's mistake: none found. Every figure this fix round counted again was the same as the checks gave (the re-check lists which ones: `round6/CHECK-FIX-6.md`, Z63).

Left for the lead at that time (what became of each is said after this list):
- W09, two package pages: `persona/README.md` line 69 said "108 passed after round 5" (120 now), and
  `integration/REPORT.md` "Current state" names fix round 6's run as the newest, not the run on 77c9ecf (brain 2,229;
  7 of 7 with the real model, `round6/PAID-R10.md` section 9). Text only, but in package folders this fix round does
  not change.
- V06 and V08: no change needed (the range's lower end is +0.4 or +0.8 by random seed; a USD 0.0001 rounding).
- S01 to S06 of the eighth review: a fix round of the brain's house rule and its own review; that changes product code
  and is not done here.

After the re-check (`round6/CHECK-FIX-6.md`, "The lead's response" at its end): Z61 to Z63 were corrected on this page
as that response says (S01's own rating; the five line references; "every figure this fix round counted again").
Z64 differs a little from the plan: no note was added inside the two paid records, and their closing sections
(`round6/PAID-R10.md`, "After the measuring: fix round 8 and the replay check"; `round6/PAID-R9.md` section 10) say
that fix round 8 answered the eighth review but do not quote its verdict; the verdict is in `round6/CHECK-MIND-6.md`
and at the top of this page. W09 was closed with these closing records, after fix round 8, as planned:
`persona/README.md` now gives the newest whole run's count (120 passed, 2026-12-19) and `integration/REPORT.md`
"Current state" names fix round 8's whole run as the newest and keeps the 7 of 7 with the real model as measured on
`77c9ecf`. S01 to S04 were closed by fix round 8; its effect on the figures is the replay check at the top of this
page (none).
