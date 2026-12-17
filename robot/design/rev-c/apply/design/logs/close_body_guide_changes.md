# Guide lines changed by the close-body lane (2026-12-17), for the engineer who corrects the guides

Cause: `design/rev-c/budgets.py` gained the privacy guard (body check B1) and the fixed owner maximum (B2), and its
`--save` rewrote `design/rev-c/budgets-report.txt`. The spec did not change (`9c21c9eb...`; `7c9fa276...` labelled C).
Measured on a fresh copy of the base (`close_body_fresh_proof.log`) and on the official tree (base check).

## design/rev-c/apply/design/REGENERATE.md (already corrected in this bundle; listed old -> new)

| Where | Old (no longer true) | New |
|---|---|---|
| intro, `design.diff` | "what these commands change (6 files)" | 8 files: the 6, plus `design/rev-c/budgets.py` and `design/rev-c/budgets-report.txt` (base -> close-body state); on the official tree those two hunks are already applied, so `patch` refuses them: use the commands |
| Before you start 1, base check | "One line is expected to print: `design/rev-c/PROGRESS-install-lead.md: FAILED`" | five lines print: `design/rev-c/PROGRESS-install-lead.md`, `design/rev-c/PROGRESS-install-protocol.md`, `design/rev-c/evidence/recheck/tools/mut_lead.sh` (B6), `design/rev-c/budgets.py`, `design/rev-c/budgets-report.txt` |
| Step 1, sha256 of `design/budgets.py` | `4ca9bd64e6625e3cdbc33503e44454cac16a89962bf773a6f611e09053b38742` | `6e61894c84e10d914fce01fa839c71ca79d4a1aa49f136f9a9051ea75e405b46` (201,747 bytes) |
| Step 1, sha256 of `design/budgets-report.txt` | `43fe1e9e0a42c6f8a352a612923350f4ec79c440fcfd431dd32d3779c65681f2` | `47c32a5a91f370f576db96af89c71c4dc118be6e23e842fd8aa9e624141ed939` (65,927 bytes; equal to `design/rev-c/budgets-report.txt`) |
| Step 1, budgets counts | 457 PASS, 5 WARN, 0 FAIL | 505 PASS, 5 WARN, 0 FAIL |
| Step 12 comment and Expected | "still PASS (457 PASS)"; "457 PASS, 5 WARN, 0 FAIL" | 505 PASS, 5 WARN, 0 FAIL |
| Generated outputs table | `design/budgets-report.txt` sha `43fe1e9e...` | `47c32a5a...` |
| `design.diff` itself | 465,953 bytes, 6 files | 622,518 bytes, 8 files, sha256 `5d6fd70ac3ebc6ba9816fc6c78f6091ec418219f6fcd1954fd4bd319b6018958` |

Still true (unchanged): `merge_master.py` "wrote MASTER_SPEC.md, 229807 bytes, 129 steps logged", its log byte for byte;
the grep prints nothing; spec `7c9fa276...` in both places; MASTER_SPEC `7dde1882...`; the last budgets line
`RESULT: PASS (no failures; 5 warnings listed above)`; the five warnings; "keel interface: 0 of revision A's values changed
outside the listed revision C change"; `base.sha256` (964 lines, not re-taken).

## design/rev-c/apply/LANDING-MIND.md, steps 0 and 1

No expected output there changes:
- Step 0 checks `protocol/` lines only (`grep -E "  protocol/"`) and the firmware, brain, persona and integration lists, none of
  which names `design/rev-c/budgets.py` or `budgets-report.txt`. Nothing new prints.
- Step 1: `merge_master.py` "229807 bytes, 129 steps logged" (unchanged); `(cd design && python3 budgets.py --save | tail -1)`
  prints `  RESULT: PASS (no failures; 5 warnings listed above)` (unchanged; the count behind it is 505 PASS, was 457);
  `sha256sum design/spec.json` `7c9fa276...` (unchanged).
- Step 7: "RESULT: PASS" (unchanged). The results table (step 1 and 7 rows): unchanged.
Only if the guide engineer wants the counts there: 457 -> 505 PASS.

## Other guide lines that quote what changed (not asked, listed so nothing is missed)

| File, line | Old | New |
|---|---|---|
| `design/rev-c/APPLY.md` 78 (step 1 Expected) | "457 PASS, 5 WARN, 0 FAIL (438 before ...)" | "505 PASS, 5 WARN, 0 FAIL (457 before the close-body lane's 48: B1 privacy guard 47, B2 1; 438 before ...)" |
| `design/rev-c/APPLY.md` 310 (step 12) | "still PASS (457 PASS)" | "still PASS (505 PASS)" |
| `design/rev-c/APPLY.md` 335 ("To change revision C later") | "change `APPROVED_PRIVACY_TEXT` in `budgets.py` in the same change" (names 15 fields) | every value under the 45 covered parts (`PRIVACY_PARTS`) is pinned: change `APPROVED_PRIVACY_TEXT` (the 15) or `APPROVED_PRIVACY_VALUES` (the other 337) in the same change; a new part of the spec must be added to `PRIVACY_PARTS` or `PRIVACY_NOT_COVERED`; decision 29's other option is also tied to `APPROVED_OWNER_LONGEST_DAYS` (365 / 30 / 90) |
| `design/rev-c/apply/protocol/base.sha256` lines 642, 643 | `design/rev-c/budgets-report.txt` `43fe1e9e...`, `design/rev-c/budgets.py` `4ca9bd64...` | these two print FAILED if the protocol bundle's whole list is checked (LANDING-MIND greps only `protocol/` lines, so it does not) |
| `design/rev-c/apply/docs/REPORT.md` section 2 | "`design/budgets.py` ... 457 checks passed" | a 2026-12-16 run record; the dated section of 2026-12-17 says 505 |
| `design/rev-c/apply/CHECK-BODY.md` section 2 | "budgets.py `4ca9bd64...`, budgets-report.txt `43fe1e9e...`", "457 PASS" | the check's own record of 2026-12-16; its appended "Response to the check" gives the new values |
| sim: `design/rev-c/apply/sim/REGENERATE.md` | `sim.diff` 17 files, `249eda4b...`; pytest "48 passed, 2 xfailed"; outputs archive `858fff21...` | 18 files, `fc5b2cf8...`; 51 passed, 2 xfailed; `scratchpad/revc/close-body/sim-outputs-revC-close.tar.gz` `fe24c61b...` (already corrected in that bundle) |
| docs: `design/rev-c/apply/docs/docs.diff` | `ac6c325c...` | `cb2d2e84...` (STATUS.md sim tests 53, 51 pass; already corrected) |
| `design/rev-c/APPLY.md` 155 (step 4, sim) | "sim `pytest`: 48 passed, 2 xfailed" | "51 passed, 2 xfailed" (with the sim bundle of 2026-12-17) |
