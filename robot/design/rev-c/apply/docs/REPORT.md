# Docs bundle for revision C: report

## For the founder

**Update 2026-12-17 (seal):** the bundle is `docs.diff` `3cff3594...` (23 files); the status page now follows 1,377 brain tests (was 1,370). See the last section, "2026-12-17: closing stage 2, seal of the last round (close5-seal lane)". (Added in round 6 on this line, so the line numbers other records point to stay valid.) **Update 2026-12-17 (last fix round):** the design check now counts 583 passed checks (was 572); the status page and its test follow it (`docs.diff` `31e37215...`). See the last section, "2026-12-17: closing stage 2, last fix round (close5-fix-body lane)".

**Update 2026-12-17 (closing stage 2, last round):** the status page now also follows the last brain, design and simulation bundles (572 design checks, 1,370 brain tests, 54 simulation tests), the checker now reads the design check's counts too, and the bundle passed its checks at the end of a full landing on a fresh copy. See the section "2026-12-17: closing stage 2, last round (close5-guide lane)".

**Update 2026-12-17 (closing stage 2):** the status page now quotes the last protocol, firmware, brain, persona and integration results, and the bundle passes its checks on a fresh landed copy. See the last section, "2026-12-17: closing stage 2 (close-docs lane)". The paragraphs below are the record of 2026-12-16.

- **What was done.** Every founder document in `docs/` now describes revision C. This bundle is prepared and tested; it is **not installed**. Applying it is one command (REGENERATE.md).
- **What the pages now say, in plain words.** The robot glides at 0.15 m/s on its edge sensors alone, and 0.18 m/s only while the depth camera confirms the floor ahead. It never drives in the tall pose. It reverses only by retracing the path it just drove (at most 200 mm). It has six edge sensors, which makes it 204 mm wide. It is rated only for desks with a square edge and a top it grips. The knock stays switched off until a week-7 bench test measures the bill tip. Edge to brake in at most 55 ms; brain lost to seated in at most 1,400 ms (deadline 1,500 ms). The stop button cuts power and a moving robot coasts (decision 38). Parts USD 1,376.84, first-robot budget USD 1,580. 38 founder decisions, each with its decide-by week, and the safe answer to each is already built in.
- **How we know the pages are right.** The page checker compares 1,024 figures with the spec and sources, 232 labelled figures with named spec fields, 73 figures with the 3D model, simulation and the other packages' records, and the 38 decisions with the spec and the revision C decisions page: **PASS, 0 mismatches**. Its self-test plants 58 wrong figures and catches all of them (60 tests passed).
- **Cost.** None. No paid service was used; nothing was bought.
- **What is not done.** The other teams' pages still need the lines listed in section 6 (the robot set-up guide, a pairing guide that does not exist yet). The integration figures on the status page are still revision B's, marked as such. Nothing has been tested on hardware.

## 1. Files in this bundle

| File | What |
|---|---|
| `docs.diff` | `diff -ruN -x __pycache__ -x .pytest_cache a/docs b/docs`, base against the private copy; 23 files, text only |
| `base.sha256` | sha256 of the 25 files of the untouched base `docs/` |
| `REGENERATE.md` | apply and regenerate commands, expected results, run times |
| `docs_bundle_test.sh` | the fresh-copy test that was run (private paths) |
| `logs/` | before and after logs, and the proof logs of each closing round (660 KB in all, as `du` counts it, after the seal of the last round) |

## 2. Commands and results

| Command (in the private copy unless marked) | Before | After |
|---|---|---|
| `python3 bom.py` | AssertionError: budget within USD 1 of total x 1.15 (1,583.37) | rc 0, USD 1376.84 == spec; BOM.md and BOM.csv written; byte-identical on a second run |
| `python3 gen_risks.py` | AssertionError: "spec no longer says '18.7 J from 0.75 m': remove the correction" | rc 0, "wrote RISKS.md with 19 risks"; byte-identical on a second run |
| `python3 check_docs.py` (every package at revision C) | RESULT: FAIL, 122 FAIL lines (`logs/docs_full_before_check.log`); 121 with the revision B packages | RESULT: PASS, figures 1,024, labelled 232, measured 73, decisions 38, 0 mismatches, 0.6 s |
| `python3 check_docs.py` on the untouched revision B tree | RESULT: FAIL, 2 FAIL lines (the firmware record changed format) | not applicable |
| `python3 -m pytest -q test_check_docs.py` | 1 failed (clean copy), 46 passed | 60 passed, about 33 s |
| `design/budgets.py` (full revision C tree, for the figures) | not run before | RESULT: PASS, 457 checks passed, 5 warnings, 0 failures |
| Bundle test: fresh base copy, `sha256sum -c base.sha256` | | rc 0 |
| then design (-p2), cad, drawings, sim, protocol, firmware, poses_brain, expressions, brain, persona_STOP_DESIGN | | every dry run and apply rc 0 |
| then `patch -p1 --dry-run` / `patch -p1 < docs.diff` | | 23 "checking file" lines, rc 0 / rc 0; no .rej or .orig; result identical to the private copy |
| then `check_docs.py`, `bom.py --check`, pytest | | RESULT: PASS (same counts); OK; 60 passed |

All runs: `logs/docs_after_*.log`, `logs/docs_bundle_test.log`. The brain bundle changed during this work (07:01, 1320 tests); the bundle test used that version and STATUS.md quotes it.

## 3. Script changes, and checks replaced or loosened

- `bom.py`: budget rule now the spec's (`round(total * 1.15, -1) == 1580`); side-sensor bullet (USD 16, decision 21); keel connector decision 14 -> 13.
- `gen_risks.py`: revision B corrections (18.7 J, 2.66 kg) removed; new correction for risk 13's 2.505 kg (asserts the spec still differs); simulation notes read the revision C claims.
- `check_docs.py` new KEY rules: edge to brake, brain lost to seated, deadline, width, first-unit budget, arcs, retrace allowance, BUSINESS materials row (planted error R4 had slipped through via a stray 625 in the firmware log). New STALE rules: 0.25 m/s, 65 deg/s, USD 1,360.84 / 1,565, 2,505 g, 45 ms edge-to-brake, 1,283 ms. New section 7: the 38 founder decisions. Measured rules replaced, old -> new, as listed in `docs/VERIFICATION.md` section C; package-record rules follow the new record formats (protocol 2.1, firmware, brain `suite-count`).
- **Loosened, or readable as loosened:** (1) depth-fault KEY also accepts the spec's simulated worst case 11.9 mm besides the 10 mm rule; (2) "warnings?" (one warning now); (3) the 17.5 mm stale rule is live only while the spec's depth-fault worst case is 17.5 mm; (4) the revision B "depth-sensor fault on a 7 degree down-slope" measured rule was removed with no replacement; (5) the firmware brain-lost rule reads the "tall, parked" minimum (1,270 ms) of the new record. Tightened: firmware brain-lost rule also matches a capital B, so STATUS.md's line is now checked.
- `test_check_docs.py`: all 47 tests kept, each mutation moved to revision C text with the same intent; C9, C10 and S12 plant other figures because what they planted became true in revision C (old -> new: "0 collisions" -> superseded 0.25 m/s; head pitch -30 to +35 -> the 1,283 ms budget; reversing 10.1 mm -> shelf back-off 8.6 mm); N1-N13 added. 58 planted errors, 60 tests.

## 4. Changed figures, document by document

| Document | Revision B -> revision C |
|---|---|
| STATUS | Rewritten. Speeds 0.18 / 0.15 m/s, 204 mm, 55 ms, 1,400 ms, USD 1,376.84 / 1,580, design mass 2,522 g (Wade 2,640 g), budgets 457 / 5 / 0, CAD 32 pass / 1 warning / 0 fail / 1 note, head pitch free -30 to 35, head sweep 350 of 350, 15 of 15 poses, 0 of 8,631 blocked, 21 printed parts 536 g 19 h, drawings 155 / 0 / 0, sim tests 50 (48 / 2), claims 272 / 214, 1 of 159 safety rows, edge 15.5 / 17.5 / 15.2 mm, knock 7.74 / 8.39 N, slides 14 / 12 / 9.25, brake margin 2.48 / 2.14, protocol 2.1 333 tests, firmware 180 of 180 and 1,270 ms, brain 1320 tests, checker counts 1,024 / 232 / 73, 58 planted errors |
| SAFETY_AND_COMPLIANCE | Opening rewritten; A2 limits: 0.20 / 0.25 -> 0.15 / 0.18 m/s, 65 -> 50 deg/s, arcs 30, retrace 200 mm, slope mode 0.12 m/s / 1.8 m/s2, four -> six cliff sensors, 45 -> 55 ms, desk rating, knock 10 -> 25 mm and 0.48 -> 0.40 N-m and bench gate, safe range -48/110 -> -46/106 and 29, brain lost 1,283 -> 1,300 + 100 = 1,400 ms, stop button coasts; A3 side tip 22.7 / 26.0 / 23.3 -> 21.7 / 24.7 / 22.0, CAD 21.4-21.5 -> 21.6-21.7, 18.4 -> 18.6 J; A6 evidence table rebuilt on revision C results; A6b "what revision C fixed"; A7 assumptions; B5 radio line (Q29) |
| BUILD_GUIDE | Budget 1,565 -> 1,580, parts 1,360.84 -> 1,376.84; 0.20 -> 0.15, 0.25 -> 0.18 m/s, 65 -> 50 deg/s; brake margin 2.38 -> 2.48 and 1.88 -> 2.14, tail lift 4.75 -> 4.95 m/s2; 18.4 -> 18.6 J; knock 10 -> 25 mm, 0.48 -> 0.40 N-m, bench gate; section 3.3 simulation figures; slides 13.0 / 11.25 / 9.0 -> 14 / 12 / 9.25; 45 -> 55 ms; boost rule 66 -> 47.75 rpm; noise test speed 0.20 -> 0.15 m/s; six sensors; safe range; decisions 14 -> 13 and 19 -> home-soak question; new bill-tip bench row |
| FOUNDER_DECISIONS | Rebuilt from `design/rev-c/FOUNDER_DECISIONS.md`: 38 decisions with safe answers and decide-by weeks (checked one by one), "already built"; USD 1,565 -> 1,580; table mapping the old numbers 13-20 |
| PRD | Opening bullets, speeds, day-one row, 204 mm, 2,522 g, acceptance G0 / G1, desk rating, knock gate, stop button |
| RISKS (generated) | Revision B corrections removed; revision C simulation notes (15.53, 12.16, 17.5, 15.2, 17.9, 6.1, 8.6 mm; knock 7.74 / 8.39 N; brake 2.139) |
| BOM (generated) | USD 1,376.84, budget 1,580 rounded to USD 10, side sensors USD 16, decision 13 |
| README, WEEK_12_FILM, GLOSSARY, BUSINESS, COMPETITIVE, SPEC_ISSUES, WIRING, NAME, ANTHROPIC_QUESTIONS, PROGRESS | Openings for revision C; WEEK_12_FILM shots 1 and 5 (decisions 23, 35); BUSINESS 1,376.84 / 1,580 (derived 4,600 -> 4,650); COMPETITIVE 2,522 g; SPEC_ISSUES items 30-32 and revision C closes 25-29; WIRING six sensors, coasting, eye radios (Q29); NAME decision 4 -> 2; ANTHROPIC_QUESTIONS letter decision 2 -> 6 |
| VERIFICATION | New section C with the commands, before and after, rules changed and loosened |

AI model names: `check_docs.py` (MODEL_RE) finds none in any document; a wider search found none either. One competitor cell that named two other AI assistants was reworded; the competitor table still names one third-party assistant product (ChatGPT) as a fact about competitors.

## 5. Decisions and defaults

The safe answer of each of the 38 decisions is the one `design/rev-c/FOUNDER_DECISIONS.md` gives, and the pages say it is already built. Bench-gated features (the knock, the no-allowance shelf back-off) are described as off.

## 6. Lines the other packages' documents must change (not edited here)

Checked against the brain bundle as of 07:01 (it already edits `brain/docs/RUN_ON_ROBOT.md` lines 123-124 and adds a revision C section at lines 146-158, and `brain/owner_mode/OWNER_MODE.md`).

`brain/docs/RUN_ON_ROBOT.md`, still to do:
1. Section 1 table (lines 9-13): add the users `setup` (runs setupd; alone writes the owner's policy files and the key file) and `mcp` (owner-added local MCP servers, no access to the key, state or memory), spec `brain.unix_users`.
2. Install block (lines 28-35): add `useradd` lines for `setup` and `mcp`; replace `/home/risha/memory` and `/home/risha/state` with `/var/lib/risha/...` on the encrypted data partition (LUKS2, key wrapped with the computer's one-time-programmable key; spec `brain.secrets_at_rest`, memory under `/var/lib/risha/memory/`), with the prototype caveat (signed boot not locked).
3. Key file (lines 61-70): `/etc/risha/anthropic.key` owned by `risha` -> written by `setup`, readable by `risha`, on the encrypted partition.
4. Revision C section (lines 149-153): "owned by root (or a setup user)" -> owned by `setup`, readable not writable by `risha` (spec `policy_defaults.connector_table.stored`).
5. New: the systemd template unit (one instance per server, `User=mcp`) and the polkit rule that lets `risha` start and stop it and nothing else (spec: not yet built or tested).
6. New: the lost-robot list (revoke the API key, sign out of the owner's account, revoke service tokens, change the Wi-Fi password, unpair phones) and the factory reset (spec `brain.secrets_at_rest.lost_robot`, `factory_reset`).

`brain/owner_mode/OWNER_MODE.md` lines 64, 71, 106 (Q18): done by the brain bundle (now lines 63-67, 73, 108-109). Nothing left.

Pairing guide (Q27): no pairing guide exists in any package, and the local page (setupd) is not built. It must be written from spec `brain.local_page` (pairing at the robot, approval for later phones, 6-digit code on the eye, 120 s, 5 tries then 15 minutes, at most 4 phones, the certificate fingerprint, lost phone = unpair or factory reset).

Compliance line (Q29): docs-owned; done here (SAFETY_AND_COMPLIANCE B5 and WIRING: eye boards built with no radio code, production eye driver has no radio).

## 7. Not done

- Not installed: nothing in the official `docs/` changed. Only this folder and the progress file were written in the repository.
- Integration was not re-run for revision C; STATUS.md quotes the revision B run and says so.
- The brain-side lines and the pairing guide above (other packages).
- If the brain bundle changes again, STATUS.md's brain test count must follow it (the checker will fail until it does).
- Nothing was tested on hardware.

## 2026-12-17: closing stage 2 (close-body lane)

- **For the founder.** One status line changed: the simulation now has 53 tests (51 pass, 2 expected failures), because three
  tests were added that check the simulation report explains every disagreeing row. The page checker's rules are unchanged.
- **docs.diff** re-made (23 files, 322,448 bytes, sha256 `cb2d2e84...`, was `ac6c325c...`): only STATUS.md line "Simulation
  tests: 53 (51 pass, 2 expected failures)" differs. Base not re-taken.
- **Order (body check B3).** REGENERATE.md section 3 now lists what must be in place before `check_docs.py` and the 7 lines
  it prints without the protocol, firmware and brain bundles (same 7 as the body check). On a fresh copy of the base, with every
  bundle as it is in the repository at 2026-12-17 06:2x UTC, `check_docs.py` fails on 3 STATUS.md lines (protocol 333 vs record
  334, brain 1320 vs 1344, firmware row no longer read): those records moved after this bundle and were still moving
  (mind lane). Closing them is left to the engineer who orders the landing, after the last mind bundles (REGENERATE section 3).
- **Figures elsewhere in this report that are no longer current:** section 2's `design/budgets.py` line (457 checks) is now 505
  PASS, 5 WARN, 0 FAIL (the privacy guard, body check B1 and B2). It is a run record of 2026-12-16 and is left as it was.
- Commands: `scratchpad/revc/close-body/scripts/fresh_proof.sh`, log `scratchpad/revc/close-body/logs/fresh_proof.log`; small
  logs here: `logs/close_body_check_bodyonly.log`, `logs/close_body_check_with_mind_bundles.log`,
  `logs/close_body_pytest_with_mind_bundles.log`. Nothing was tested on hardware.

## 2026-12-17: closing stage 2 (close-docs lane)

- **For the founder.** The status page (`docs/STATUS.md`) now says what the current packages really produce: the link between
  brain and body 334 tests, the safety controller 187 of 187 tests, the brain 1,359 tests, the character 99 tests, and the
  whole-robot check run on revision C (82 of 82 scenarios agree between the two controllers; the robot sat down safely within
  1,330.1 ms at the slowest when the brain went silent, limit 1,400 ms). Before, three of these lines quoted older counts and
  the page checker failed. Now the checker passes on a fresh copy of the official files with every bundle installed. No figure
  about the robot itself changed, no limit changed. Cost: about 7 minutes of computer time, USD 0.
- **Why it failed.** `docs.diff` `cb2d2e84...` (06:22 UTC) was older than the last protocol, firmware and brain bundles
  (`check_docs.py` RESULT: FAIL on 3 STATUS.md lines; `test_check_docs.py` 59 passed, 1 failed; close-guide proof, 08:59 UTC).
- **Every count, and where it was taken** (the guide engineer's landing run of 2026-12-17, `scratchpad/revc/close-guide/logs/`,
  and my runs; none from a report text):

| STATUS.md line | Old | New | Source (log line) |
|---|---|---|---|
| design, `budgets.py` | 457 checks | 505 checks, 5 warnings, 0 failures | close-guide `landA.log` l.119 and l.125; my fresh run, `logs/close_docs_landing_proof.log` (step 1 and 12: RESULT: PASS; 505 PASS, 0 FAIL counted) |
| protocol | 333 tests | 334 tests | `landA.log` l.163 "334 passed in 3.00s"; `run_all.log` l.46; my fresh run "334 passed in 4.77s" |
| firmware | 180 of 180 | 187 of 187 (memory-error detectors), and 93 of 93 behaviour-scenario runs | `landA.log` l.175 "out of 187", l.186 "93 of 93 scenario runs passed"; record row `firmware/VERIFICATION.md` "Full suite (`ctest`) 187 of 187 pass (... Release with ASan + UBSan ...)" |
| brain | 1320 tests | 1359 tests | `landA.log` l.203 "1359 passed in 553.28s"; `run_all.log` l.54 |
| persona | 13 tests (record of 2026-12-02) | 99 tests (the record of 2026-12-02 still says 13; noted on the line) | `landA.log` l.226 "99 passed"; `run_all.log` l.50 |
| integration | revision B run (71 of 71; 1,403.8 / 1,408.7 / 1,412.1 ms) | revision C record: 82 of 82 agree, 994.1 / 973.8 / 1,285.2 ms; landing run ALL PASSED, slowest 990.4 / 972.7 / 1,330.1 ms | record: `integration/VERIFICATION.md` section C.0 table; run: `run_all.log` l.178 "82 of 82 agree", l.188, l.199, l.209 (max per kind), l.214 "ALL PASSED" |
| sim tests | 53 (51 pass, 2 expected failures) | unchanged | my fresh run "51 passed, 2 xfailed" |
| drawings | 155 passed | unchanged | my fresh run "check.py: 155 passed, 0 failed, 0 warnings" |
| docs (this checker) | 1,024 figures; 58 planted | 1,026 figures; 62 planted and the firmware-row test | my runs: `logs/close_docs_check_docs_fresh.log`, `logs/close_docs_test_check_docs_fresh.log` |

- **The firmware row: which side changed.** The firmware record changed, not the checker: the firmware bundle renamed its row from
  "Full suite, Release with ASan + UBSan ... | N of N pass" (the form `check_docs.py` was written for on 2026-12-16) to
  "| Full suite (`ctest`) | 187 of 187 pass (CHECK-MIND round 4, 2026-12-17: Release with ASan + UBSan; ...". The document
  text (STATUS.md, "180 of 180") was also stale and is corrected. The firmware record is another owner's file, so the reader
  `check_docs.py` now reads the new row. It is not looser: it reads only the full-suite row and still requires the newest round
  in that cell to say "Release with ASan + UBSan" before the next bracket. New test `test_firmware_count_needs_the_memory_error_detectors`
  takes that phrase out of a copy of the record and expects the firmware count to fail.
- **The integration readers.** STATUS.md's integration line now quotes the revision C record, which is `integration/VERIFICATION.md`
  section C (its newest table comes first). `integration/REPORT.md`, which the two rules read before, is still the revision B report
  (heading "revision B (2026-12-03)"), so the rules now read VERIFICATION.md. Same comparison, same precision. The landing run's
  figures on that line come from its log; no package record holds them, so no rule reads them (STATUS.md says so in its note).
- **Tests.** `test_check_docs.py`: D4 moved to the revision C integration times; D5 to D8 new (they plant the stale protocol 333,
  firmware 180 of 180, brain 1320 and integration 71 of 71 back); the firmware-row test new. Nothing deleted, skipped or marked
  as expected to fail. 60 tests before, 65 now (62 planted).
- **Mutations (each fix removed once; `logs/close_docs_mutations.log`, script `logs/close_docs_mutations.py`):**

| Fix removed | Test that fails |
|---|---|
| M1 firmware reader back to the old row label | `test_clean_copy_passes` |
| M2 firmware reader without the ASan + UBSan condition (loosened) | `test_firmware_count_needs_the_memory_error_detectors` |
| M3 integration readers back to `integration/REPORT.md` | `test_clean_copy_passes` |
| M4 STATUS.md protocol back to 333 | `test_clean_copy_passes`, `D5 protocol test count` |
| M5 STATUS.md firmware back to 180 of 180 | `test_clean_copy_passes`, `D6 firmware test count` |
| M6 STATUS.md brain back to 1320 | `test_clean_copy_passes`, `D7 brain test count` |
| M7 STATUS.md checker counts back to 1,024 | `test_clean_copy_passes` |

- **docs.diff** re-made: 23 files (same list), 331,407 bytes, sha256 `9b0231d2...` (was `cb2d2e84...`). Base not re-taken
  (`base.sha256` unchanged, exit 0 on the official tree). Changed against `cb2d2e84`: STATUS.md, README.md (test count row: 45 ->
  62 planted, 65 tests; the row had not followed the earlier rounds), VERIFICATION.md (new section C.1), check_docs.py,
  test_check_docs.py (`logs/close_docs_change_vs_cb2d2e84.diff`).
- **Proof on a fresh copy of the official tree** (09:15 to 09:17 UTC; tar without caches and without `persona/evals/heldout_r9`;
  every bundle applied in the order of `../LANDING.md`; script `logs/close_docs_landD.sh`, log `logs/close_docs_landing_proof.log`):
  step 0 as LANDING.md says; design merge 229807 bytes / 129 steps, spec `7c9fa276...`, budgets PASS; protocol 13 files, 334
  passed; firmware 36 files; brain 2, 3, 51 files, 13 expressions; persona 18 files, PASS three times; integration 20 files,
  collision_free matches; cad 17 files, inputs equal both body trees, hash list 155 of 155; drawings 8 files, 155 passed;
  sim 18 files, 97 of 97 outputs, stamp 0 of 52, 51 passed 2 xfailed; **docs 23 files, `check_docs.py` RESULT: PASS (1,026 /
  232 / 73 / 38, 0 mismatches), `test_check_docs.py` 65 passed**; final checks: budgets PASS, founder page `--check` exit 0,
  drawings 155 passed, check_docs PASS; backups removed.
  Not re-run there (heavy, and they read nothing this bundle changes): firmware build, ctest and scenarios, the brain and persona
  suites, `run_all.sh`. Their results are the guide engineer's run of the same bundles: `diff -rq` of my fresh landed tree
  against that tree with this bundle's documents (`logs/close_docs_compare_fresh_vs_land.log`) shows only the guide texts in
  `design/rev-c` (published after that copy), `docs.diff` itself, the drawings PDF (its creation date) and
  `drawings/views/partviews.json.gz` (gzip header; unpacked content equal).
- **Lines that fail without the other bundles** (REGENERATE.md section 3): 10 with design, cad, drawings, sim and docs only
  (`logs/close_docs_check_bodyonly.log`); 3 with everything but integration (`logs/close_docs_check_without_integration.log`).
  Integration must therefore be applied before this bundle, as `../LANDING.md` already orders it.
- **Not done / for other owners:** `integration/REPORT.md` still describes revision B, and `integration/VERIFICATION.md`
  section C.0 records the fix-round-1 run (ctest 185, brain 1332), not the round 4 run; `persona/VERIFICATION.md` still records
  13 tests (2026-12-02). `apply/design/REPORT.md` line 263 quotes "`test_check_docs.py` 60 passed" (now 65). No paid model was
  called; nothing was run on hardware; nothing official changed.

## 2026-12-17: closing stage 2, last round (close5-guide lane)

- **For the founder.** The status page (`docs/STATUS.md`) now says what the packages produce after the last brain, design and
  simulation fixes: the design check 572 checks passed (was 505), the brain 1,370 tests (was 1,359), the simulation 54 tests,
  52 passing and 2 expected failures (was 53 and 51). The page checker now also reads the design check's own counts, which it
  did not before (that is how "505" stayed on the page unnoticed). The checker passes on a fresh copy of the official files with
  every bundle installed, and its test file passes (68 tests). No figure about the robot changed, no limit changed. Cost: USD 0;
  about 5 minutes of computer time for this bundle (the whole landing proof is in `../LANDING.md`).
- **Why it failed.** With `docs.diff` `9b0231d2...` on a tree with today's bundles, `check_docs.py` printed `RESULT: FAIL` with
  four lines (`logs/close5_docs_check_docs_old.log`): STATUS.md's "Simulation tests: 53 (51 pass" against the sim record's 54 and
  52 (two lines; sim bundle `29b6bdd0...`, one new test), the firmware count could not be read (firmware bundle `48755390...`:
  the newest round of its full-suite row, CHECK-MIND round 4.1, no longer names its build), and brain 1359 against the brain
  record's 1370 (brain bundle `649aa199...`).
- **Every figure, and where it was taken** (commands run in this round; none from a report text):

| STATUS.md line | Old | New | Source |
|---|---|---|---|
| design, `budgets.py` | 505 checks passed, 5 known warnings, 0 failures | 572 checks passed, 5, 0 | landed `design/budgets-report.txt` (`budgets.py --save`, step 1): 572 "  [PASS]", 5 "  [WARN]", 0 "  [FAIL]" lines; the proof's step 1 printed the same (`logs/close5_docs_landing_proof.log`) |
| sim | Simulation tests: 53 (51 pass, 2 expected failures) | 54 (52 pass, 2 expected failures) | sim pytest "52 passed, 2 xfailed" in the quick landing and in the proof's step 10 |
| brain | revision C, 1359 tests passed | 1370 tests passed | `brain/VERIFICATION.md` suite-count marker "1370 passed in 559 s (2026-12-17)"; the proof's step 4 ran 1,370 tests |
| docs (this checker) | 73 measured figures; 62 planted; one firmware-row test | 74 measured; 64 planted; two firmware-row tests | this checker's own runs |
| firmware, protocol, persona, integration | unchanged | unchanged | read by the checker from their records: 187 of 187, 334, 99 (landing run), 82 of 82, 994.1 / 973.8 / 1,285.2 ms |

- **The firmware reader: which side changed.** The firmware record changed (its row now starts "187 of 187 pass (CHECK-MIND round
  4.1, 2026-12-17: no test added or removed; ...). Round 4: 187 of 187 (CHECK-MIND round 4, 2026-12-17: Release with ASan + UBSan;
  ..."). The reader of the previous round required the newest round's own bracket to say "Release with ASan + UBSan", so it found
  nothing. It now (`_fw_suite`) takes the newest count of the row and requires it to equal the count of the newest round in the
  row whose bracket says "Release with ASan + UBSan" (today both are 187 of 187). Not looser: a stale count fails, a row with no
  round run with the detectors fails, and a newer count run without them fails (new test
  `test_firmware_count_must_be_the_newest_round_with_the_detectors`). The landing proof's own firmware build had the detectors on
  (`RISHA_SANITIZE:BOOL=ON` in its CMake cache; `firmware/CMakeLists.txt` defaults it to ON), and its ctest gave 187 of 187. For
  the firmware owner: name the build in each new round of the row.
- **New reader: the design counts.** STATUS.md's "`budgets.py`: PASS, N checks passed, W known warnings, F failures" is now read
  against `design/budgets-report.txt` (`_budgets`: the two-space "  [PASS]", "  [WARN]", "  [FAIL]" check lines; the warnings
  listed again with four spaces at the end are not counted twice). Before, no rule read it, so 505 stayed after the design
  bundle moved to 572. Test: D10 plants 505 back.
- **Tests.** `test_check_docs.py`: D7 now plants the stale brain count 1359 (was 1320); new D9 (simulation tests "53 (51 pass")
  and D10 (`budgets.py` 505); new `test_firmware_count_must_be_the_newest_round_with_the_detectors`; the docstring of
  `test_firmware_count_needs_the_memory_error_detectors` follows the new rule (its plant is unchanged and still fails). Nothing
  deleted, skipped or marked as expected to fail. 65 tests before, 68 now (64 planted).
- **Mutations (each fix removed once; `logs/close5_docs_mutations.log`, script `logs/close5_docs_mutations.py`):**

| Fix removed | Test that fails |
|---|---|
| M1 firmware reader put back to the previous rule (newest bracket must say ASan + UBSan) | `test_clean_copy_passes` |
| M2 firmware reader without "newest count = count of the newest round with the detectors" | `test_firmware_count_must_be_the_newest_round_with_the_detectors` |
| M3 firmware reader without the ASan + UBSan condition | `test_firmware_count_needs_the_memory_error_detectors` |
| M4 the `budgets.py` counts rule removed | `test_clean_copy_passes` (the measured count falls to 73) |
| M5 the `budgets.py` counts also count the four-space warning list | `test_clean_copy_passes` |
| M6 STATUS.md brain back to 1359 | `test_clean_copy_passes`, `D7 brain test count` |
| M7 STATUS.md simulation tests back to 53 (51 pass | `test_clean_copy_passes`, `D9 sim test counts` |
| M8 STATUS.md `budgets.py` back to 505 | `test_clean_copy_passes`, `D10 design budgets.py counts` |
| M9 STATUS.md checker counts back to 73 measured | `test_clean_copy_passes` |

- **docs.diff** re-made: 23 files (same list), 339,188 bytes, sha256 `64161fb8...` (was `9b0231d2...`, 331,407 bytes). Base not
  re-taken (`base.sha256` unchanged, exit 0 on the official tree). Changed against `9b0231d2`: STATUS.md, README.md (the
  `check_docs.py` row names the design counts; the test row 64 planted, 68 tests), VERIFICATION.md (new section C.2),
  check_docs.py, test_check_docs.py (`logs/close5_docs_change_vs_9b0231d2.diff`). The staged diff applied to the base reproduces
  the private copy (`diff -rq` exit 0).
- **Proof on a fresh copy of the official tree, the whole landing order with the heavy steps** (17:11 to 18:00 UTC; tar without
  caches and without `persona/evals/heldout_r9`; script `logs/close5_docs_landing_proof.sh`, log `logs/close5_docs_landing_proof.log`;
  the integration run `logs/close5_docs_run_all.log`): **step 11: 23 files, `bom.py --check` exit 0, 19 risks, `check_docs.py`
  RESULT: PASS (1,026 / 232 / 74 / 38, 0 mismatches), `test_check_docs.py` 68 passed (43.5 s); step 12 `check_docs.py` RESULT:
  PASS.** The other steps and their results are in `../LANDING.md`, section "Proof".
- **Lines that fail without the other bundles** (REGENERATE.md section 3, re-run): the same 10 with design, cad, drawings, sim and
  docs only (`logs/close5_docs_check_bodyonly.log`, script `logs/close5_docs_bodyonly.sh`); the same 3 with everything but
  integration (`logs/close5_docs_check_without_integration.log`).
- **Not done / for other owners:** the firmware record's newest full-suite round (CHECK-MIND round 4.1) does not name its build;
  the next firmware round should (the reader accepts the count only while it equals the newest round that says ASan + UBSan).
  The integration line of STATUS.md still quotes the landing run of 2026-12-17 morning ("ALL PASSED", slowest sit 990.4 / 972.7 /
  1,330.1 ms), which is the record of that run; no package record holds landing-run figures, so no rule reads them.
  `design/rev-c/APPLY.md` step 1 and "To change revision C later" still quote 505 PASS and 45 privacy parts (now 572 and 110;
  not this bundle's page). No paid model was called; nothing was run on hardware; nothing official changed.

## 2026-12-17: closing stage 2, last fix round (close5-fix-body lane)

**For the founder.** The design check now counts 583 passed checks instead of 572 (its privacy guard covers ten more parts of
the spec; nothing about the robot changed). The documents' status page quotes that count and the documents check compares it
with the design check's own report, so the page and its test were updated and the bundle re-made. Cost: no money, about
2 minutes of computer time for the proof.

| Change | Proof |
|---|---|
| `STATUS.md` design line: "`budgets.py`: PASS, 583 checks passed, 5 known warnings, 0 failures" (was 572) | fresh landing: `check_docs.py` RESULT: PASS (1,026 / 232 / 74 / 38, 0 mismatches) |
| `test_check_docs.py` D10: needle 583, planted stale value 572 (was 572 and 505) | 68 passed (58.0 s); D10 is the test that fails if STATUS.md keeps 572: the earlier bundle on the same tree gives `check_docs.py` RESULT: FAIL on exactly that line (`logs/close5_fix_body_check_docs_with_64161fb8.log`) |
| `docs.diff` | 23 files, 339,188 bytes, `31e37215...` (was `64161fb8...`) |

No check was loosened, no test removed or skipped. Not re-run: section 3's variants without the mind bundles (unchanged by this
line). Nothing ran on hardware; no paid model was called.

## 2026-12-17: closing stage 2, seal of the last round (close5-seal lane)

**For the founder.** The brain's test count is now 1,377 instead of 1,370 (the last mind fix added 7 tests for the memory notes;
nothing about the robot's movement changed). The documents' status page quotes that count and the documents check compares it
with the brain's own record, so the page and its test were updated and the bundle re-made. Without this, the documents check at
the very end of a landing failed on that one line (CHECK-MIND M701). Cost: no money, about 50 minutes of one shared computer
core for the whole landing proof.

| Change | Proof |
|---|---|
| `STATUS.md` brain line: "revision C, 1377 tests passed" (was 1370) | fresh landing of all ten bundles: `check_docs.py` RESULT: PASS (1,026 / 232 / 74 / 38, 0 mismatches) |
| `test_check_docs.py` D7: needle 1377, planted stale value 1370 (was 1370 and 1359) | 68 passed (44.0 s); with STATUS.md's line put back to 1370 (the fix removed) `check_docs.py` fails on that line and `test_check_docs.py` gives 2 failed, 66 passed: `test_clean_copy_passes` and `test_planted_error_fails[D7 brain test count]` (`logs/close5_seal_mutation_*.log`); the earlier bundle `31e37215...` on the same tree fails on exactly that line (`logs/close5_seal_check_docs_with_31e37215.log`) |
| `docs.diff` | 23 files, 339,188 bytes, `3cff3594...` (was `31e37215...`, reproduced byte for byte before the change) |
| `REGENERATE.md` | section 3: the bundle list (design `2f0bc504`, brain `3b852c28`, persona `230713a8`; body re-check B301), the body-only lines re-run with this bundle (brain line 1377); new section 8 |

No check was loosened, no test removed or skipped. The spec is `9c21c9eb...` before and after. Nothing ran on hardware; no paid
model was called.
