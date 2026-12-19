# Round 6: second check of the fix round after the two text checks (2026-12-19)

Written 2026-12-19, 11:33 to 11:45 UTC (times from the date command), by an engineer who took no part in round 6,
its records, the two checks or the fix round. Checked: the fix round that answered `round6/CHECK-PAID-6.md` (V01 to
V10) and `round6/CHECK-TEXTS-6.md` (W01 to W15), as it stands uncommitted on top of commit `4c23c29`. No paid model
call (USD 0). No git command that changes the repository. I read the result files of r10 and r9 for aggregates only
(counts and scenario ids; no scenario's words are given here) and never opened a scenario file of `heldout_r9` or
`heldout_r10`. The checks that run code ran in a private copy of the working tree made with `tar` without
`heldout_r9`, `heldout_r10`, `results/r9`, `results/r10` and the caches (150 MB); the copy and its firmware build are
deleted. This page is the only file this check wrote in the repository. Scripts and logs: the round 6 scratch folder
`recheck/` (`scripts/z_arabic.py`, `light.log`, `heavy.log`, `prefix/`).

## Verdict: ready after fixes

The fix round did what the two checks asked, with true text, and changed nothing it should not: no product code, no
test, no limit, no spec, no frozen set and no result file. Every required check passes. Two small text points remain,
both in `design/rev-c/ROUND-6.md` (Z61, Z62), plus the items the fixer itself left for the lead (W09's two package
lines, and a code fix round with its own review for the eighth review's S01 to S06). The mind side is **not**
reviewed ready: the last section of `round6/CHECK-MIND-6.md` is the eighth review (line 1797), and its verdict
(line 1811) is "ready after fixes".

## For the founder, in short

- The corrections are right. In particular, I counted again from the raw result files: none of the 55 questions the
  robot asked in the paid runs was in Arabic, so the Arabic gain (28 to 32 of 40) is rightly no longer credited to
  round 6. The real targeted gain is the house devices (+7 for guests with the switch on, +3 for the owner, of +16).
- Nothing that decides how the robot behaves changed in the fix round: only record pages. Spec and limits are byte for
  byte the same (`7c9fa276...`, `9dc2e59b...`).
- What is left to fix in text is small: a few line references on the founder page now point 2 or 3 lines off,
  because the fix round itself added lines to the records they point into; and one sentence about the eighth review's
  first point (S01) should say the reviewer thought the lead might count it as major.
- Cost of this check: USD 0, about 12 minutes of computer time.

## 1. How the fix round's own changes were separated

The records step (before the two checks) and the fix round are both uncommitted, so `git diff HEAD` shows both. I
rebuilt each tracked file as the text check saw it, by applying that check's saved diff (`vtext/added.diff`, taken at
10:29 UTC against `2d26c80`) to the `2d26c80` version with `patch` (clean for all eight files), then compared with the
files now. For `PAID-R10.md` and `ROUND-6-MIND.md` the rebuilt copy equals `HEAD`, which confirms the method.
`ROUND-6.md` is a new untracked file with no saved earlier copy, so it was read in full against every finding.

| File | Lines changed by the fix round | Explained by |
|---|---|---|
| `design/rev-c/ROUND-6.md` | whole file read (no earlier copy) | V01-V04, V07, V09, V10, W01-W03, W05-W08, W10-W13, the response section |
| `docs/STATUS.md` | 4 lines (4, 12, 27, 29) | line 4: W01, W07 (r9 two trials and range), W08; line 12: W09; line 27: W04; line 29: W07 |
| `round6/PAID-R10.md` | 3 places, 13 diff lines | "In short": V01; section 8: V05 (508 files); section 11: V01 |
| `round6/ROUND-6-MIND.md` | 2 dated notes added (3 + 2 lines) | after G3 line 58: W02; fix round 4's "No test was deleted": W15 |
| `design/rev-c/apply/OPEN-ITEMS.md` | 1 line | W14 ("from line 30 on") |
| `AFTER-LANDING.md`, `docs/README.md`, `docs/VERIFICATION.md`, `docs/test_check_docs.py` | none | (records step only) |

Every changed line is explained by a finding. `git status` shows no change under `brain/`, `persona/`,
`integration/`, `firmware/`, `protocol/`, `sim/`, `cad/`, `drawings/`, the two spec files, and none outside `robot/`.
`round6/CHECK-MIND-6.md`, `CHECK-PAID-6.md` and `CHECK-TEXTS-6.md` were not edited by the fix round (time stamps 11:14,
10:33 and 11:27; the fix round started 11:27:50).

## 2. Finding by finding

Figures recomputed from the result files with my own script (`recheck/scripts/z_arabic.py`): questions per trial
r10 before 13 and 13, after 11 and 9, r9 4 and 5 (55 in all); **0 of 55** hold Arabic script in the question or in
the robot's turns before it; 19 r10 scenarios have Arabic in the person's turns and none of them reached a question
(the record's group has 20 by its own wider rule; the 20th passed in no trial, so the 28 to 32 agrees); the six that
gained are exactly V01's six, each 1 of 2 to 2 of 2, and two others lost; question words 30 to 45 before (26
questions), 16 to 31 after (20), r9 16 to 22 (9); r10 totals 143 and 159 of 242.

| Finding | State | Where, and is the new text true |
|---|---|---|
| V01 Arabic credited | closed | `ROUND-6.md` lines 89-94, 162; `PAID-R10.md` lines 13-16, 244-246. True by the recount above; +7, +3 of +16 from the group table (`PAID-R10.md` lines 106-108) |
| V02 "Yes" | closed | `ROUND-6.md` line 105 "Probably" |
| V03 / W10 10:40 | closed | line 16 "about 10:20 UTC" (records log 10:20:11) |
| V04 9 of 10 | closed | line 94; `PAID-R10.md` line 176 |
| V05 509 files | closed | `PAID-R10.md` line 187 "508" |
| V06 seed | closed (no change needed) | response section line 213 |
| V07 no scenario tall | closed | line 77; the fix round's frame count and `CHECK-PAID-6.md` section 6 agree |
| V08 USD 0.0001 | closed (no change needed) | line 213 |
| V09 measured lengths | closed | lines 36-38; equal to my recount |
| V10 tuck settles | closed | lines 102-104 |
| W01 eighth review | closed | `ROUND-6.md` lines 16-22, 69, 172; `STATUS.md` line 4. True: `CHECK-MIND-6.md` lines 1797, 1811, 2026-2031; still the last section. See Z61 |
| W02 "by any route" | closed | `ROUND-6.md` lines 46-51; dated note in `ROUND-6-MIND.md` lines 59-61. Older fix-round sections of that file (lines 302, 416, 615) keep "by any route" as dated records of their own round; acceptable |
| W03 crown hold | closed | line 39 "at least 1 second"; `design/spec.json` line 6503 "at least 1.0 s" |
| W04 chip image | closed | `STATUS.md` line 27; `CHECK-OPEN-6.md` lines 37, 57; `check_docs.py` PASS after it |
| W05 open table | closed | lines 157, 162, 172-178: T02b, house documentation, V06, section 8 items 4/5/7 (`ROUND-6-MIND.md` lines 210-216), `test_b14`, the lead's two choices, S01-S06, the 41-word form. See Z62 for one wrong line reference |
| W06 41 words | closed | lines 34-36 and 174; true (`ROUND-6-MIND.md` line 990). See Z62 (cited as 986) |
| W07 ranges, two trials | closed | lines 6-7; `STATUS.md` lines 4 and 29 (r9 46.6 to 59.1: `CHECK-PAID-6.md` line 64) |
| W08 one r10 id known | closed | lines 8-9; `STATUS.md` line 4; basis `PAID-R10.md` lines 251-253 |
| W09 stale lines | partly | `STATUS.md` line 12 done. `persona/README.md` line 69 still "108 passed ... after round 5"; `integration/REPORT.md` "Current state" still unchanged. Left for the lead, as the fixer says (package folders) |
| W11 head moves | closed | lines 10-12 |
| W12 path | closed | line 29 `robot/brain/tests/...` |
| W13 Gulf review | closed | line 161 |
| W14 line 30 | closed | `OPEN-ITEMS.md` line 53 |
| W15 fix round 4 | closed | `ROUND-6-MIND.md` lines 706-707 |

## 3. The checks, run here

| Check | Result |
|---|---|
| `design/budgets.py` | RESULT: PASS; **583 PASS, 5 WARN, 0 FAIL** |
| founder page `tools/make_founder_page.py --check spec.json FOUNDER_DECISIONS.md` | exit 0; "0 figures not found"; "page equals a rebuild from spec.json byte for byte" |
| spec and limits | `design/spec.json` and `design/rev-c/spec.json` `7c9fa276442d3145...`; `protocol/limits.json` `9dc2e59be23aac36...`, in the official tree and in the copy |
| documents `bom.py --check`, `check_docs.py`, `test_check_docs.py` | bom exit 0; **RESULT: PASS**, 1,029 figures, 232 labelled, 74 measured, 38 decisions, 0 mismatches; **68 passed** |
| character `validate_expressions.py`, `check_skills.py`, `pytest tests` | PASS, PASS; **120 passed** in 156.5 s |
| cross-package `cross_check.py --build <fresh build>`; `make_collision_free.py --check` | **18 pass, 0 warnings, 0 failed**; collision_free matches the gap map |

No timing test was run, none failed. Machine load 0.4 to 0.6 at the start.

## 4. New findings

| # | Severity | Finding | Evidence | Fix |
|---|---|---|---|---|
| Z61 | minor (wording) | The founder page describes S01 as minor and lists only "an app, a picture or a folder". The review itself rates S01 "minor (the lead may count it major by H10's own reasoning)" and also names the media classes `url`, `channel` and `game`. "No major finding" is the review's own verdict, so it is not wrong, but the founder should see that S01 may be major. | `CHECK-MIND-6.md` line 2026; `ROUND-6.md` lines 18-21, 69, 172 | Add to line 19-21: "the reviewer notes the lead may count it major by rule H10's own reasoning"; add "and a few other kinds (address, channel, game)" |
| Z62 | minor (references) | Line references on the founder page point to the wrong lines, four of them because the fix round itself added lines to the records they point into (2 lines at `PAID-R10.md` line 13, 3 lines at `ROUND-6-MIND.md` line 59). `PAID-R10.md` "lines 104 to 107" are now 106-109; "line 155" (lg10-crown-day) is now 157; "line 149" (the refusal line) is now 151; `ROUND-6-MIND.md` "line 986" (41 words) is line 990; and "line 804" (house behaviour from documentation) is the V06 note: the right lines are 988 and 1231. Dated records written before the fix round that cite these two files by line (for example the two checks) are now 2 to 5 lines off after line 13 / line 59. | `grep -n` of both files against the rebuilt earlier copies (`recheck/prefix/`) | Correct the five references on `ROUND-6.md` (lines 35, 89, 110, 111, 157); optionally add a one-line shift note to `PAID-R10.md` and `ROUND-6-MIND.md`, as `OPEN-ITEMS.md` has |
| Z63 | nit | The response section says "Every figure the two checks gave was the same when counted again here." The fix round's own log recounted V01, V05, V07, V09, V10 and the sources of W01-W15, not every figure (for example not the r10 table or the bootstrap). | `revc/round6/fix/PROGRESS-fix.md` | "Every figure the fix round counted again was the same" |
| Z64 | nit | `PAID-R10.md` was corrected on 2026-12-19 after the eighth review ended, but its lines 30 and 257 (and `PAID-R9.md` line 34) still say the eighth review "was still running". True as of first writing; a reader of the corrected file may miss that it has ended. | the lines named | Optional dated note: "it has since ended 'ready after fixes' (`CHECK-MIND-6.md` line 1811)" |

## 5. Still open, for the lead and the founder

- **For the lead, text:** Z61 and Z62 (this page); W09's two package lines (`persona/README.md` line 69,
  `integration/REPORT.md` "Current state"); optionally Z63 and Z64.
- **For the lead, code:** the eighth review's S01 to S06 (`CHECK-MIND-6.md` lines 2026-2031) need a brain fix round
  with its own review. If code changes, the lead records what it means for the measured figures (they were measured on
  `77c9ecf`).
- **For a later paid run (not authorised here):** an Arabic scenario that reaches a sensitive action, so the Arabic
  question is heard once with the real model.
- **For the founder:** unchanged from `ROUND-6.md` "What stays open" (hardware bench, 38 decisions, films and
  licence, the native Gulf review, the guest refusal line M11).

## What this check did not do

- It did not open a scenario file of the unseen sets, and did not re-run any paid run, the brain's full suite,
  the firmware tests or the whole-robot run (the fix round changed no code; `CHECK-TEXTS-6.md` section B ran them).
- It did not recount the r10 group table, the bootstrap or the judge readings (`CHECK-PAID-6.md` did); it recounted
  only the figures the fix round added or changed.
- `ROUND-6.md` has no copy from before the fix round, so its changes were checked by reading the whole page against
  each finding, not by a line diff.

## The lead's response (2026-12-19, after this re-check)

- Z61: done. The founder page now gives the reviewer's own rating of S01 ("minor; the lead may count it major") and the
  other kinds of content the review names (an address, a channel, a game).
- Z62: done. The five line references on the founder page are corrected (990; 106 to 109; 157; 151; 988 and 1231).
- Z63: done. The sentence now says that every figure the fix round counted again was the same.
- Z64: no dated note is added inside the two paid records, because a new line there would move every later line
  reference again. The closing section of `PAID-R10.md` (written after the last fix round) says how the eighth review
  ended.
- W09, the two package lines (the character's page and the whole-robot report): corrected with the closing records,
  after the last fix round, so that they name the newest run once and not twice.
- S01 to S04: the lead decided each on the strict side and ordered a last fix round of the house rule (fix round 8)
  with its own limited review; S05 stays as built and S06 only if no new Arabic sentence is needed. Because the paid
  figures were measured before that round, an examiner then decides again every house call of the paid runs on the
  final files and records whether any decision differs.
