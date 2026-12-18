# Round 6: second read of the lead's own corrections (K21 to K24, Z01, Z02, A05, N05)

Written 2026-12-18 by the round 6 open-items engineer, who wrote none of these corrections. Plan: `PLAN-OPEN.md` P7,
with the check's change P23 (N05 added). Paths are relative to `robot/design/rev-c/` unless they start with `robot/`
or `persona/` (= `robot/persona/`). Each line: the correction, what I read, and "true" or the difference. Nothing was
changed by this read; this page is its only output.

| Item | Correction read | Read against | Result |
|---|---|---|---|
| K21 | `apply/PREPARED-OUTPUTS.md` line 103: "every line before them is the same apart from the header's date (line 4)" | the finding, `apply/CHECK-BODY.md` line 1227 (line 4, the `FILE_NAME` date, also differs) | **true**: the text now says exactly what the finding asked. The rebuilt STEP files themselves are gone, so the bytes could not be compared again; the claim rests on the checker's measurement |
| K22 | `apply/CHECK-BODY.md` line 1245: the ledger script is kept as `apply/OPEN-ITEMS-build_ledger.py`; K06 has one end state, fixed | the script file (present; its line 4 gives both run forms); ledger row K06 `fixed-confirmed` (`apply/OPEN-ITEMS-ledger.tsv` line 93) and the script's own K06 row (line 136); I ran the script: exit 0 | **true** |
| K23 | `apply/OPEN-ITEMS.md` lines 304-314 ("Its counts today") and ledger rows K01 to K07 | ledger rows 88 to 94: all `fixed-confirmed`; I rebuilt the ledger with the kept script into scratch: the output equals `apply/OPEN-ITEMS-ledger.tsv` byte for byte; its printed counts: 131 rows = 76 fixed-confirmed, 4 fixed-unconfirmed, 21 accepted, 24 deferred, 6 none; 72 findings (35 M, 23 B, 3 G, 11 K) = 61 / 4 / 1 / 6; 320 tokens, `UNCLASSIFIED: []` | **true**: every count on the page equals the script's output |
| K24 | `apply/PREPARED-OUTPUTS.md` lines 200-201: 500,114,330 + 248,539 + 348,210 = 500,711,079 bytes | arithmetic: 500,114,330 + 248,539 = 500,362,869; + 348,210 = 500,711,079 | **true** |
| Z01 | `AFTER-LANDING.md` line 40 and line 128; `landing/PAID-CHECK-1.md` row (c), line 66 | I unpacked `landing/paid1/state_frames.tar.gz` (10 frame files) and counted the STATE frames by posture with the protocol's numbering (`robot/protocol/messages.json`: SIT 0, STAND 1, TALL 2, TRANSITION 4): 9,706 frames = SIT 5,176, STAND 3,428, TRANSITION 1,102, TALL 0. `landing/paid1/run_all.log` line 209: "10 runs, cpp, tall, not moving", max 1,285.3 ms | **true**: all three places now say the robot was never tall in the recorded scenario runs and was tall only in the 10 brain-lost timing runs, standing still |
| Z02 | `landing/PAID-CHECK-2.md` line 18: the harness note was in a work-folder log, not in the repository | the finding, `landing/CHECK-AFTER-FIX.md` line 58 (first option: "say where it is") | **true as wording**. Not checked further: confirming that no copy of that log is in `persona/evals/results/r9/` would mean listing that folder, which this round's rules forbid |
| A05 | `FOUNDER_DECISIONS.md` line 5 and `apply/LANDING.md` lines 10-11 | the finding, `landing/CHECK-AUDIT.md` line 29; `ADOPTION.md` line 1 ("adopted on 2026-12-18"); `landing/LANDING-RECORD.md` exists. The founder page is generated: `(cd design/rev-c && python3 tools/make_founder_page.py --check spec.json FOUNDER_DECISIONS.md)` printed "page equals a rebuild from spec.json byte for byte", exit 0 | **true**: both say revision C is official since 2026-12-18; neither still calls it a candidate (the one remaining "candidate" in `apply/LANDING.md`, line 355, names the candidate spec file as it was during the landing, which is history and right) |
| N05 | `AFTER-LANDING.md` line 140, "Decided by the lead (N05)" | round 4's committed result files (`persona/evals/results/round4/`, e.g. `train/B/skills/skill-03.json`): the fields `model` and `judge_model` hold model identifiers and `bundle` holds an absolute folder; no person, account or secret. The end-to-end runner writes role names (`robot/brain/e2e/run_e2e.py` line 331 "voice role (see model_routing.json)", line 463-465). The finding: `landing/CHECK-AFTER-MIND.md` line 110 | **true** for round 4 and the end-to-end runner. Paid check 2's 242 files (in `results/r9/`) were not opened: this round's rules forbid it; the decision text's statement about them rests on the finding's own count |

**Result:** 8 of 8 corrections read true. No difference found. Two cannot be taken further on this computer within the
round's rules (Z02, and the paid-check-2 half of N05), because the evidence sits in a folder that only the examiner of
the unseen sets may open.

**Later correction (round 6 fix round, 2026-12-18).** The independent review `round6/CHECK-OPEN-6.md` (finding Q01) found
that this read missed one over-statement in Z01: "the only tall runs were the 10 brain-lost timing runs" was too strong,
because paid check 1's free steps also put the controller in TALL (the differential test's `tall_then_tuck` and
`c_wheels_refused_in_tall`, `landing/paid1/run_all.log` lines 104 and 173, and the protocol scenario
`scn_c_wheels_refused_in_tall` among the 31 scenario runs). So Z01 is true only in its first half. The sentence is now
corrected in `AFTER-LANDING.md` (line 40 and lines 128-129) and `landing/PAID-CHECK-1.md` (row (c), line 66).
