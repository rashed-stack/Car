# Independent check of the body-side install bundles (design, cad, drawings, sim, docs)

Checker: independent check lane, 2026-12-16. I wrote none of the bundles. Everything ran in my own private copy
(`scratchpad/revc/install-body-check/robot`, made from the official tree at 07:08 UTC, `persona/evals/heldout_r9` left out).
Nothing official was changed. In the repository I wrote only this file and `design/rev-c/PROGRESS-install-body-check.md`.
`scratchpad` below means `/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad`.

## For the founder

**Verdict: ready.** The landing team can apply the body bundles as they are. I did exactly what they will do, from the
bundles alone, and every expected result came out the same.

- **The install works.** All four body diffs (3D model, drawings, simulation, documents) went in cleanly on a fresh copy
  of today's official tree. No official body file has changed since the bundles were made.
- **Same answers.** I rebuilt the 3D model from nothing (32 minutes of computer time). Every figure matches the
  bundle: 204 mm wide, 32 checks passed, 1 known warning, 0 failed; all 4 base screws reachable from below; sitting, the
  robot leans 21.6 degrees before it tips (rule 20). The 15 drawing sheets came out identical, check 155 passed, 0 failed.
- **Simulation.** The code and spec were identical to the engineers' copy, so I did not re-run the 2 h 45 min simulation.
  I checked their results instead: every result is stamped with the right spec (0 of 52 stale), 156 figures equal
  the earlier team's run exactly, and the tests pass (48 passed, 2 known). To prove the stamp works, I changed one part's
  weight by 1 g: 51 of 52 results were then refused.
- **The three leftovers G1 to G3 are closed.** I repeated the 7 earlier wrong privacy values: all are caught. I planted 5
  new ones: 3 are caught, 2 are not (see B1 below). A wrong tail-swing margin is caught in 3 of 3 tries.
- **Documents.** All 18 founder documents pass their checker (1,024 figures, 0 wrong). Its self-test catches 58 of 58
  planted mistakes. I found no revision B figure that is still claimed as true, and no AI model name.
- **What it costs.** Nothing to buy. Installing takes under a minute; regenerating takes about 35 minutes for the model
  and drawings, plus 2 h 45 min if the simulation is re-run.
- **Small things left (none blocks the install).** One privacy guard covers only 15 texts. Others can still be changed
  without any check noticing (B1). The documents check passes only after the protocol, firmware and brain bundles are
  in too (B3). The simulation report has 24 information rows marked "No explanation written yet" (B4). Nothing has been
  tested on hardware.

## Findings

| # | Severity | Finding | What to do |
|---|---|---|---|
| B1 | minor | The G2 guard (`APPROVED_PRIVACY_TEXT` in `budgets.py`) pins 15 fields. A back door written into another privacy or security text passes every check. Planted: `brain.policy_defaults.connector_table.edited_by` + ". During an owner unlock a spoken request may also change a row" (budgets rc 0, founder page rc 0); `brain.local_page.unpaired_view` + " and the live camera view" (rc 0, rc 0). G2 as reported (the 15 texts) is closed. | Lead / security lane, after install: add the rest of `brain.local_page` (transport, sessions, request_checks, unpaired_view, attempts_logged), `policy_defaults.connector_table` (edited_by, guest, money_lock), `guest_memory`, `house_controls.guest_switch`, `secrets_at_rest.factory_reset` and `lost_robot` to the approved wording. Or pin a hash of those subtrees. Not a body-bundle defect. |
| B2 | nit | A consistent three-field rewrite of decision 29's "other option" (owner maximum, `implemented_before`, decision text, all 365 -> 3650 days) passes `budgets.py`. Only `make_founder_page.py --check` catches it (rc 1). | Landing team runs both (APPLY "To change revision C later" does). Optional: tie the owner maximum to a fixed approved figure in `budgets.py`. |
| B3 | minor | `check_docs.py` passes only when the protocol, firmware and brain bundles (and `poses_brain.diff`, `expressions.diff`, `persona_STOP_DESIGN.diff`, the protocol generators) are applied as well. With only cad, drawings, sim and docs applied, it fails on 7 lines quoting those packages' records: firmware 1,270 ms (twice as a figure, twice as a measured line), protocol "333 tests" (official 258), firmware "180 of 180", brain "1320 tests" (official 1223). `docs/REGENERATE.md` says this. The brain bundle was still changing at 07:01, and STATUS.md quotes its count. | Landing order: design, protocol, firmware, brain and persona bundles, then cad, drawings, sim, and docs last. Re-run `check_docs.py` after the final brain bundle. If the brain count moved, update STATUS.md's line as `docs/REGENERATE.md` says. |
| B4 | minor (carried over) | `sim/SIM_REPORT.md` (generated) lists 24 of its 32 disagreeing rows with "No explanation written yet: read the row and its source" (revision B report: 0; the final-fix lane's revision C report: the same 24). All 24 are information-only (moves the rules refuse, or pose changes without the wheel hold), not safety rows. Its "In short" also quotes the older sweeps: tall reversing 5.3 mm and a reversing arc 4.8 mm (both under the 10 mm rule, both refused moves), and a brake margin of 2.50 / 2.22 next to the spec's revision C 2.48 / 2.14. A reader can take these as failures or contradictions. | Body team, after install: one explanation line per information-only row in `known_conflicts.py` / `report_text.py`, and "In short" built from the `revc_*` rows. No figure changes. |
| B5 | nit | The spec part is still named `cliff_sensors_x4` (its role text says six sensors), and drawing sheet 02b prints that name in the parts list. | Lead: rename it with a spec patch some day. This is a spec identifier, not a drawings fault. |
| B6 | nit | `design/REGENERATE.md` says one line prints at the base check. Today three print: `PROGRESS-install-lead.md`, `PROGRESS-install-protocol.md`, and `evidence/recheck/tools/mut_lead.sh`. In that script the private path was made a parameter `L=${L:?...}` after the base was taken. None of them is an install input. | Landing team: expected; go on. |
| B7 | nit | Small text slips: the sim REPORT says "six short clips", but REGENERATE lists 7 clips with posters. `sim/logs/sim_generated.sha256` paths are relative to `sim/` (run `sha256sum -c` from `sim/`), while the cad and drawings lists run from `robot/`. REGENERATE does not say this. | None needed for the install. |

No blocker or major finding. No check or test was deleted, skipped or weakened beyond what the bundles' own reports list (docs REPORT section 3 lists 5 loosened rules; I confirmed none hides a revision C failure: with every bundle applied, all 73 measured figures match).

## What I ran, step by step

Python: plain `python3` (pytest, numpy). "Py" = `scratchpad/cadenv/bin/python`. Heavy commands ran at `nice -n 19`, one at a time. My logs and scripts are in
`scratchpad/revc/install-body-check/logs/` and `.../scripts/`.

### 1. Fresh copy, compared with each bundle's base.sha256

`tar` copy of the official `robot/` (heldout_r9 excluded), then for each package `sha256sum -c design/rev-c/apply/<p>/base.sha256 | grep -v ': OK$'`, and a file list compared with `comm` for added files.

| Package | Changed since base | Added since base |
|---|---|---|
| cad (172 files) | 0 | 0 |
| drawings (79) | 0 | 0 |
| sim (92) | 0 | 0 |
| docs (25) | 0 | 0 |
| design (964) | 3: `rev-c/PROGRESS-install-lead.md`, `rev-c/PROGRESS-install-protocol.md`, `rev-c/evidence/recheck/tools/mut_lead.sh` (B6) | only progress files and the other lanes' `apply/` bundles |

`design/spec.json` = `3310815d...` (official B), `design/rev-c/spec.json` = `9c21c9eb...` (candidate), as the bundle requires.

### 2. Apply and regenerate, in the landing team's order

**Design (APPLY steps 0 and 1, from `apply/design/REGENERATE.md`)** (`logs/step0_1.log`, `logs/step1_budgets.log`): the four backups were made and `spec.revA.json` is there.
`merge_master.py` rc 0, "wrote MASTER_SPEC.md, 229807 bytes, 129 steps logged", log unchanged byte for byte; the grep printed
nothing. sha256 afterwards: spec `7c9fa276...` (both copies), MASTER_SPEC `7dde1882...`, budgets.py `4ca9bd64...`,
budgets-report.txt `43fe1e9e...`, all as expected. `budgets.py --save`: rc 0, 457 PASS, 5 WARN, 0 FAIL, "RESULT: PASS (no failures; 5 warnings)".

**cad.diff** (`logs/cad_dry.log`, `cad_patch.log`): dry run and apply rc 0, 17 files each, no `.rej`/`.orig`; sha256 of
`params.json` `a04a64df...`, `check.py` `39986533...`, `render.py` `def862e1...` as REGENERATE says. **Rebuild from clean:**
I moved the official `cad/out/` (including the `_tmp` build cache) aside and ran REGENERATE's 13 commands
(`scripts/cad_chain.sh`, `logs/cad_chain.txt`):

| Command | rc, time | Result | APPLY step 2 / REGENERATE expected |
|---|---|---|---|
| build.py | 0, 146 s | 67 parts (+24 Wade), 0 invalid solids; 4.15 / 4.32 / 3.31 MB, GLB 1.86 MB | same |
| views.py | 0, 8 s | 9 SVG | same |
| check.py | 0, 60 s | PASS 32, WARN 1, FAIL 0, INFO 1; envelope 262.0 x 204.4 x 308.8; standing 315.6, tall 318.1; driver reaches 4 keel screws, blocked by none; side tip 21.6 (model) / 21.7 (spec) | same |
| expressive.py | 0, 4 s | 15 of 15 free | same |
| cliff.py | 0, 30 s | bow sensor cone blocked by nothing in sit, stand, tall | same |
| tip.py | 0, 3 s | 21.59 / 24.48 / 21.98 deg, mass 2379 g, PASS | same |
| margin.py | 0, 80 s | PASS, H2 free -36 to +41, 0 of 2450 blocked | same |
| KO_MARGIN=2 keepout.py check | 0, 921 s | 156 cells, 9828 samples, 0 blocked, PASS | same |
| wade_keel.py | 0, 2 s | PASS, 4 screws blocked by nothing | same |
| keepout.py check, 3 parts | 0, 293 + 274 + 272 s | 46 + 46 + 45 cells, 2898 + 2898 + 2835 samples, 0 blocked | same |
| check.py again | 0, 63 s | 32 / 1 / 0 / 1; CHECK_REPORT 137 cells, 8631 samples, blocked 0 | same |
| render.py | 0, 54 s | 14 PNG incl. underside | same |
| print_guide.py | 0, 3 s | 21 printed parts, about 536 g, about 19 h | same |

Against the lane's outputs (`scripts/cmp_json.py`, every JSON leaf): `parts.json` (5,478 leaves), `tip.json`,
`cliff-study.json` (18,803), `expressive-poses.json`, `wade-keel.json` identical; `check-report.json` (4,995 leaves),
the four keepout files and `margin-check.json` differ only in their run-time field; `CHECK_REPORT.md` differs only in
run time and file date; the 10 view files and `PRINT_GUIDE.md` are identical; STEP files differ (timestamps; not expected to be identical).
The 34 check ids of `check-report.json` are the same as revision B's (24 PASS / 9 WARN before, 32 / 1 now).

**drawings.diff** (`logs/drawings_*.log`): dry run and apply rc 0, 8 files; `layout.json` `484d095f...`, `s06_keel.py`
`44d63d26...`; revision "C". `make_all.py` rc 0, 27 s ("gen_views: 67 parts", 15 pages, "index.html: 15 sheets");
`check.py -v` rc 0, **155 passed, 0 failed, 0 warnings**, "overall width: spec 204, CAD 204.4", revision C on every
sheet. All 15 SVG sheets and `check-report.json` are byte-identical to the lane's; `partviews.json.gz` has the same content.

**sim.diff** (`logs/sim_*.log`): sha256 `249eda4b...` as stated; dry run and apply rc 0, 17 files. My patched `sim/` text
tree equals the lane's (`diff -rq`, generated files excluded: rc 0) and `design/spec.json` is byte-identical
(`cmp` rc 0). The simulation reads nothing else outside `sim/` (grep of the code: only `design/spec.json`). So I did
**not** re-run the simulation. Instead:
- unpacked `scratchpad/revc/install-body/sim-outputs-revC.tar.gz` (sha256 `858fff21...` as stated); `sha256sum -c sim_generated.sha256` from `sim/`: 97 of 97 OK; results, media and SIM_REPORT equal the lane's working tree;
- `make_report.py` (Py): rc 0, 214 agree, 32 disagree, 1 exceeds rating, 25 not comparable; safety rows disagreeing 1 listed, 0 unlisted; "spec stamp: 0 of 52 results run with other spec values or unstamped"; `revc_claims: 143 rows`; SIM_REPORT.md rewritten byte-identical;
- stamp test of my own: one part's mass 70 -> 71 g in a copy of the spec, `make_report.py` rc 1, "51 of 52 results run with other spec values";
- `pytest tests` (Py, nice): **48 passed, 2 xfailed** (10 s);
- `derive_dyn.py` into a new file: rc 0, 156 numeric values; 0 differences against the lane's `results/derived_dyn.json`, the bundle's `logs/derived_dyn.json` and the final-fix lane's `final-fix/robot/sim/results/derived_dyn.json`;
- every APPLY step 4 figure: forward 15.5, depth rule 16.2, depth fault 12.2, retrace 17.5, arcs 17.9 (17.5 slopes), spin 15.2 / 13.0, brake 2.48 / 2.139, held slope 14.0 / 12.0 / 9.25, knock 7.74 / 8.39 N, pose changes 7.84 / 8.94 / 12.76 mm, rising slope 16.66 mm, models 2522 / 2379 / 2640 g: all equal;
- G1 text: `grep -c "spec's 45 ms\|spec assumes 45" sim/SIM_REPORT.md` = 0; line 16 has the G1 sentence (REGENERATE correctly says 16, not APPLY's 15).

**docs.diff** (`logs/docs_*.log`): dry run and apply rc 0, 23 files. `bom.py` rc 0 ("wrote BOM.csv and BOM.md", byte-identical
to the bundle), `bom.py --check` rc 0, `gen_risks.py` rc 0 ("19 risks", byte-identical). `check_docs.py` with only the
body bundles: **RESULT: FAIL**, 7 lines (B3). After the protocol, firmware, `poses_brain`, `expressions`, brain and
`persona_STOP_DESIGN` diffs (all dry run and apply rc 0) and `gen_limits.py`, `gen_messages.py` and `gen_vectors.py` (rc 0): **RESULT: PASS**, figures 1,024 FAIL 0,
labelled 232 mismatches 0, measured 73 mismatches 0, founder decisions 38 mismatches 0. `pytest test_check_docs.py`:
**60 passed** (35 s). My `docs/` equals the lane's (`diff -rq` rc 0).

### 3. Candidate rebuild, budgets, founder page (`logs/rebuild_check.log`, `logs/budgets_candidate.log`)

On a copy of the official `design/`: `tools/apply_patch.py` from `spec.json` (B, `3310815d...`) through the seven patches of
APPLY (194, 37, 28, 5, 96, 4, 31 operations): result sha256 `9c21c9eb...`, `cmp` with `design/rev-c/spec.json` rc 0 (byte for byte).
`make_founder_page.py --check spec.json FOUNDER_DECISIONS.md`: rc 0, "0 figures not found", "page equals a rebuild from
spec.json byte for byte". `budgets.py` on the candidate: rc 0, 457 PASS, 5 WARN, 0 FAIL. Step 12 `budgets.py` in the
installed copy, after all bundles: rc 0, the same.

### 4. G1 to G3 (`scripts/mut_check.sh`, `logs/mut_check.log`; one wrong value at a time on a copy of `design/rev-c`, spec restored and compared at the end: equal)

- **G1:** closed (section 2, sim): 0 matches of the old wording; 45 ms is called the even-loop sampling figure and the 60 ms runs cover the spec's 55 ms.
- **G2, the seven earlier wrong values repeated** (definitions as in `evidence/recheck/tools/mut_lead.sh`): n6 journal 365, n7 pairing without approval, n10 validity 300 s, n15 spoken yes for sends, g2a extra pairing path, g2b spoken-yes exception, g2c owner maximum 3650: **7 of 7 fail `budgets.py`** (rc 1, 2 to 6 FAIL lines each).
- **G2, my new ones:** p2 undo floor lowered to 1 day in all three places: FAIL ("owner can never shorten the undo below 7 days"). p5 validity 45 s with the grant text changed to match: FAIL ("at most 30 s"). p1 decision 29's other option changed to 3650 consistently in three fields: budgets passes, founder page `--check` rc 1 (B2). p3 connector table editable by voice, and p4 camera view for unpaired visitors: **pass everything** (B1).
- **G3:** budgets now has "tail swing margin ... stated 15.50, recomputed 15.47 mm" (PASS) and "rule text quotes the stated margin" (PASS). Planted: margin 12.0 alone; 12.0 with the rule text changed to match; 15.55 with the text changed to match: **3 of 3 fail** ("stated 12.00, recomputed 15.47"; "stated 15.55, recomputed 15.47").

### 5. What the bundles might have broken or missed

- **Revision B figures** (grep over the patched `docs/`, the cad, drawings and sim documents, the generated CHECK_REPORT, PRINT_GUIDE, sheet SVG texts and `sheets.json`, for 0.25 m/s, 0.20 m/s, 65 deg/s, 2,505 g, 1,360.84, 1,499, 45 ms, four cliff sensors, 176 mm): every hit is a labelled revision B record (sim/cad/drawings VERIFICATION "Revision B record" sections, SPEC_ISSUES items "resolved in revision B" or kept "as the record"), an explicit "was" comparison (BUSINESS "was USD 1,360.84 in revision B", SAFETY "six edge sensors (was four)"), the shell width beside 204 mm ("shell 176 mm", which the spec states), the checker's own stale-figure rules, the 0.25 m/s2 sweep step, or USD 1,499, which is the current price (decision 3), not a revision B claim. 45 ms appears only as the even-loop sampling figure, with 55 ms as the worst case. The one leftover is the spec's part name `cliff_sensors_x4` on sheet 02b (B5).
- **Tests and checks:** no test function removed (sim: test_claims 19 = 19, test_gen 8 = 8, test_lowmu 6 -> 7, new test_stamp.py; docs: 45 mutation ids -> 58, none removed, N1 to N13 added). Sim xfails: the strict xfails for P11 (side sensors) and P15 (knock profile) now apply only on revision B, and the D3 xfail was removed. So these tests must now pass, and they do. cad `check.py`: same 34 check ids; the envelope and side-tip checks now FAIL where they used to WARN (stricter). drawings `check.py` unchanged. docs: the 5 loosened rules are listed in the docs REPORT.
- **Documents against the spec:** spot checks of STATUS, SAFETY_AND_COMPLIANCE and PRD against `spec.json` (speeds 0.15 / 0.18, yaw 50, 55 ms, 204 / 176 mm, desk rating with friction 0.3, stop button opens MOTOR_ENABLE, coasting, decision 38): consistent. The checker covers the rest (1,024 figures).
- **Plain for the founder:** the docs openings ("What this means for you") are short plain sentences with units. The generated SIM_REPORT is the exception (B4).
- **AI model names:** `grep -rniE "opus|sonnet|haiku|claude-[0-9a-z]|gpt-?[0-9]|fable|gemini|llama"` over the five bundles and the patched documents. The only hits are the scratch path `/tmp/claude-0/...` and the checker's own `MODEL_RE` pattern, which was already in revision B. No model name or identifier appears.

### 6. Renders and videos (`scratchpad/revc/install-body/media/`)

I looked at `underside.jpg`, `three_quarter_front.jpg` and `sheet01.png`, and at 4-frame strips of `stand_and_glide`,
`desk_edge_stop`, `reverse_glancing_edge` and `spin_at_desk_edge` (`ffmpeg`, `scratchpad/revc/install-body-check/frames/`).
They show the revision C robot. The outrigger brackets beside both wheels are visible in the render, the underside and
every clip. The underside shows four keel screws reachable from below, the front pair close together. I could see sensor pods
at the stern and on both outriggers, but I could not count all six by eye at this scale. Sheet 05 labels "Cliff sensor (6)"
and "Side cliff sensor", and `cliff.py` checks the sensor views. Sheet 01 shows width 204 and revision C. The glide, edge and
spin clips drive in the standing pose; none drives tall. The reverse clip backs along its path at a glancing edge.

## What I did not do

- I did not re-run the full simulation (2 h 45 min). The code and spec were byte-identical to the lane's, and their results passed the stamp, the report, the tests and derive_dyn (section 2).
- I did not build or test the firmware, brain or protocol beyond applying their diffs and running the three protocol generators, which `check_docs.py` needs. Those bundles have their own checks.
- I did not run `media.py` or `plot_revc.py`. I looked at the lane's clips instead.
- No timing test failed, so none needed three runs alone. No background job is left running.
- Nothing was tested on hardware.

## Response to the check (closing stage 2)

Close-body lane, 2026-12-17. Work in `scratchpad/revc/close-body` (private copy; `heldout_r9` not opened). In the repository
I wrote only `design/rev-c/budgets.py`, its `--save` output `design/rev-c/budgets-report.txt`, the bundles `apply/design`,
`apply/sim`, `apply/docs`, this section and `design/rev-c/PROGRESS-close-body.md`. No official package file changed. The
candidate spec is byte-identical (`9c21c9eb...`; `7c9fa276...` labelled C). No limit, speed, time budget or movement changed.
Nothing was tested on hardware; no paid model was called; no git command was run.

### For the founder

- **Privacy guard (B1) closed.** Every value in the 45 privacy and security parts of the spec is now checked against its
  approved value (352 values, 315 of them sentences), not 15. Any changed word or number, removed sentence, new field or new
  spec part fails the checks until it is approved. 36 planted back doors and wrong values: 36 caught (27 slipped through before).
- **Decision 29 (B2) closed.** The owner's longest periods are tied to fixed figures (365 / 30 / 90 days).
- **Simulation report (B4) closed.** All 24 unexplained rows now have their own explanation, and "In short" quotes revision
  C's own runs (15.5 mm forward, 17.5 mm retrace, brake margin 2.48 / 2.14). No result changed; nothing was re-run.
- **Small texts (B6, B7) corrected.** **B5 deferred**: renaming the six-sensor part needs a spec change; what it would take is
  written down (it also forces the 2 h 45 min simulation to be re-run, because the part list is a simulation input).
- **Landing order (B3).** The documents check needs the protocol, firmware and brain bundles first; the exact order and the
  7 lines that fail without them are now in the docs guide. With today's mind bundles, 3 status lines quote test counts
  that the mind lane has since moved (and is still moving); those must be updated after the last mind bundle.
- **Cost:** no money; about 15 minutes of computer time.

### Item by item

| # | Done | Proof |
|---|---|---|
| B1 | `budgets.py`: `PRIVACY_PARTS` (45 parts), `APPROVED_PRIVACY_VALUES` (337 values) beside the 15 of `APPROVED_PRIVACY_TEXT`, a classification check for new parts (`PRIVACY_NOT_COVERED` with reasons). Covered: `brain.policy_defaults`, `local_page`, `secrets_at_rest`, `retention`, `privacy_notice`, `memory`, `photo_frames`, `mode_notes`, `modes`, `developer_tools`, `owner_mode_body`, `voice_session_hidden_tools`, `unix_users`, `skills`, `offline`, `no_brick`, `processes`; `privacy_crest`; `expression_rules`; `audience`; the camera, microphone and crest sensors; the three privacy LEDs; the `see`, `hear_direction`, `say`, `light`, `status` tools; the crest lever, camera shutter and USB-C port; `electronics.radio`, `eye_board_radio`, `service_access`, `block_diagram`, `trunk_cable.note`, the USB-C connector; `safety_limits.firmware_update`; the four privacy and remote expression states. Not covered, with reasons: body, motion, power, cost and plan parts, the motion and safety limits, the other sensors, lights, tools, ports and expression states (`apply/design/REPORT.md`, section of 2026-12-17) | candidate: 505 PASS, 5 WARN, 0 FAIL (was 457); all 457 earlier check lines byte-identical in the new output. 36 planted, one at a time, spec restored and compared EQUAL: the 7 earlier and the 5 of this check (p3 `connector_table.edited_by`, p4 `local_page.unpaired_view` now FAIL), 20 new (n01 to n20) and 4 structural (c1 to c4): 0 pass. Mutation: the earlier `budgets.py` lets 27 of 36 through (`apply/design/logs/close_body_guard_*.log`) |
| B2 | `APPROVED_OWNER_LONGEST_DAYS = (365, 30, 90)` (5 lines) | p1 (365 to 3650 in all three fields) fails `budgets.py`; with B1 removed it still fails on this line alone |
| B3-NOTE | `apply/docs/REGENERATE.md` section 3: the order (design; protocol + its three generators; firmware; poses_brain, expressions, brain, persona_STOP_DESIGN; cad, drawings, sim with their outputs; docs last) and the 7 lines without steps 2 to 4 | fresh copy of the base, body bundles only: `RESULT: FAIL`, the same 7 lines as this check. With every mind bundle as in the repository at 06:2x UTC: 3 FAIL lines, all STATUS.md quotes of moved records (protocol 333 vs 334, brain 1320 vs 1344, firmware row format changed so the reader no longer matches); `test_check_docs.py` 59 passed, 1 failed (the clean copy, same cause). Left to the guide engineer after the last mind bundle (REGENERATE section 3 says how) |
| B4 | `sim/report_text.py` `explain_row()` and "In short" from the Revision C rows; new `sim/tests/test_report_explanations.py` (3); README and VERIFICATION (section 0) | report regenerated from the stamped results: 214 / 32 / 25 / 1, stamp 0 of 52, 0 rows "No explanation written yet" (was 24), the same 32 rows with the same figures, claims table byte-identical, `results/` sha256 unchanged; 26 "In short" figures traced to result files, 0 missing; pytest 51 passed, 2 xfailed; mutations 3 of 3 caught by the new tests. Docs STATUS.md moved with it (simulation tests 53, 51 pass) |
| B5 | Deferred (spec change). Every file carrying `cliff_sensors_x4` and the steps and re-proofs of a rename: `apply/design/REPORT.md`, "Deferred" | grep of candidate, bundles and private copies; probe: the rename changes the simulation stamp (`c6f54c9f...` to `ea15ecf2...`) |
| B6 | `apply/design/REGENERATE.md`: five base-check lines listed (this check's three plus `rev-c/budgets.py` and `rev-c/budgets-report.txt` from B1/B2) | official tree, 2026-12-17: exactly those five lines print |
| B7 | `apply/sim/REPORT.md`: seven clips (six founder-page scenes and the threshold); `apply/sim/REGENERATE.md`: `sim_generated.sha256` runs from `sim/` | text |

### Bundles re-made and re-proved

- **design:** `design.diff` 8 files (the 6, plus `rev-c/budgets.py` and `rev-c/budgets-report.txt`), 622,518 bytes,
  `5d6fd70a...`, reproduces the tree; `budgets.py` `6e61894c...`, `budgets-report.txt` `47c32a5a...`; base not re-taken.
  Every guide line this changes, old and new: `apply/design/logs/close_body_guide_changes.md`. LANDING-MIND steps 0 and 1:
  no expected output changes (the printed lines are the same; the PASS count behind "RESULT: PASS" is 505, was 457).
- **sim:** `sim.diff` 18 files, `fc5b2cf8...`; outputs archive `scratchpad/revc/close-body/sim-outputs-revC-close.tar.gz`
  (`fe24c61b...`, only `SIM_REPORT.md` differs from the earlier one).
- **docs:** `docs.diff` `cb2d2e84...` (one STATUS.md line).
- **cad, drawings:** not changed.
- **Fresh copy of the base** (`scratchpad/revc/close-body/scripts/fresh_proof.sh`, log in each bundle as
  `logs/close_body_fresh_proof.log`): design steps 0 and 1 (merge 229,807 bytes, 129 steps; 505 PASS, 0 FAIL); founder page
  `--check` rc 0; cad and drawings dry run and apply rc 0, cad outputs 0 lines not OK (copied, no cad input changed, so no
  32-minute rebuild); drawings `make_all.py` rc 0 and `check.py` 155 passed, 0 failed, the 15 sheets and check report
  byte-identical; sim as above; docs dry run and apply rc 0, BOM and risks byte-identical; `check_docs.py` as in B3-NOTE;
  step 12 `budgets.py` PASS.

## Response to the check (closing stage 2): documents bundle re-made

(close-docs lane, 2026-12-17, 09:06 to about 09:30 UTC. Candidate spec unchanged: `design/rev-c/spec.json` sha256 `9c21c9eb...`.)

### For the founder

- **What was wrong.** The documents bundle was made before the last fixes to the link between brain and body, the safety
  controller and the brain. So the status page quoted old test counts (333, 180 and 1,320 instead of 334, 187 and 1,359), and
  the page checker failed when the whole install was tried on a fresh copy this morning. No figure about the robot was wrong.
- **What was done.** The status page now quotes what the current bundles produce, including the whole-robot check on
  revision C (it passed; the slowest safe sit after a silent brain was 1,330.1 ms against the 1,400 ms limit). The checker
  learned to read the safety controller's renamed result row and the whole-robot record, without becoming less strict, and
  gained five tests. On a new fresh copy of the official files with every bundle installed in the guide's order, the page
  checker prints RESULT: PASS and all 65 of its tests pass.
- **Cost:** no money; about 7 minutes of computer time. Nothing official changed; nothing ran on hardware; no paid model call.

### What changed

| Item | Done | Proof |
|---|---|---|
| B3 (the three STATUS.md lines left open in the response above) | STATUS.md: protocol 334, firmware 187 of 187 (and 93 of 93 scenario runs), brain 1359; also design 505 checks, persona 99 tests, integration on revision C (record: 82 of 82 agree, 994.1 / 973.8 / 1,285.2 ms; landing run: ALL PASSED, slowest 990.4 / 972.7 / 1,330.1 ms); checker counts 1,026 and 62 planted | counts from the guide engineer's landing logs of 2026-12-17 and my runs, line by line in `apply/docs/REPORT.md` last section |
| Firmware row | The firmware record renamed its row ("Full suite (`ctest`) \| 187 of 187 pass (... Release with ASan + UBSan ..."); the reader in `check_docs.py` now reads it and still requires the ASan + UBSan phrase | new test `test_firmware_count_needs_the_memory_error_detectors`; mutation M2 (condition dropped) caught by it |
| Integration figures | `check_docs.py` reads them from `integration/VERIFICATION.md` section C (revision C) instead of `integration/REPORT.md` (still revision B) | mutation M3 caught by `test_clean_copy_passes` |
| Tests | D4 moved; D5 to D8 plant the stale counts back; one firmware-row test. 60 tests -> 65, none removed or skipped | `apply/docs/logs/close_docs_mutations.log`: M1 to M7, each caught |

### Bundle re-made and re-proved

- **docs:** `docs.diff` 23 files (same list), 331,407 bytes, sha256 `9b0231d2...` (was `cb2d2e84...`); base not re-taken.
  `REGENERATE.md` sections 2, 3 (now 10 lines without the mind bundles, 3 without integration only) and new section 5;
  `REPORT.md` new last section; logs `close_docs_*`.
- **Fresh copy of the official tree** (09:15 to 09:17 UTC; `apply/docs/logs/close_docs_landing_proof.log`): every bundle in
  the order of `apply/LANDING.md`; `check_docs.py` **RESULT: PASS** (1,026 / 232 / 73 / 38, 0 mismatches,
  `logs/close_docs_check_docs_fresh.log`); `test_check_docs.py` **65 passed** (`logs/close_docs_test_check_docs_fresh.log`);
  budgets PASS, founder page `--check` exit 0, drawings 155 passed. The heavy steps (firmware build and tests, brain and
  persona suites, `run_all.sh`) were taken from the guide engineer's run: the two landed trees differ only in guide texts,
  `docs.diff`, the drawings PDF date and a gzip header (`logs/close_docs_compare_fresh_vs_land.log`).
- **apply/LANDING.md:** founder paragraph, "Before you start", the step 11 row and text, the order paragraph (10 lines) and a
  proof addendum. No other bundle touched.
- **For other owners (not changed here):** `apply/design/REPORT.md` line 263 says `test_check_docs.py` 60 passed (now 65);
  `integration/REPORT.md` is still the revision B report and `integration/VERIFICATION.md` section C.0 is the fix-round-1 run
  (ctest 185, brain 1332), not the round 4 run; `persona/VERIFICATION.md` still records 13 tests (2026-12-02).

## Re-check (closing stage 2)

Independent re-check lane, 2026-12-17, 09:22 to 10:30 UTC. I wrote none of the work checked here. Everything ran in my own
private copy, `scratchpad/revc/close-recheck-body` (`fresh/robot`: `tar` of the official `robot/` at 09:22 UTC without caches
and without `persona/evals/heldout_r9`; `g/design`: a copy of `design/` for the planted values). In the repository I wrote
only this section and `design/rev-c/PROGRESS-close-recheck-body.md`. No official file changed (0 files outside
`design/rev-c` newer than my start); the candidate spec is byte-identical (`9c21c9eb...`). Nothing ran on hardware, no paid
model was called, no git command was run. Scripts and logs: `scratchpad/revc/close-recheck-body/scripts/` and `logs/`.

### For the founder

**Verdict: ready.** The landing team can put revision C in by following `apply/LANDING.md` as it is. I did exactly that on a
fresh copy of today's official files, from the first line to the last, with all ten bundles. Every promised result came out.

- **The whole landing works.** It took 49 minutes of computer time (09:23 to 10:12) and cost nothing. The whole-robot check
  ended "ALL PASSED". When the brain went silent, the robot sat down safely within 1,284 ms at the slowest (limit 1,400 ms).
  The documents check passed (1,026 figures, 0 wrong) and its 65 tests passed. The 3D model and the 2 h 45 min simulation
  were not re-run: their bundles did not change, and their outputs matched the hash lists (155 of 155 and 97 of 97 files).
- **The privacy guard (B1) works where it looks.** I planted 70 wrong values of my own, one at a time. All 58 inside the
  parts it covers were caught: 56 with a clear message that names the field, 2 by making the check stop with an error. The
  earlier check caught only 3 of the 70. Approving a deliberate change works as the guide says.
- **But it does not look everywhere it should (B101, minor).** 12 changes in parts the guard leaves out passed every check.
  Examples: "all audio is also streamed to the cloud" written into how the robot listens; the microphones only muted in
  software when the privacy crest is down; a tap on the head counting as a yes. These are sentences in the design file, not
  the robot's software, and the rules the robot's software follows are still guarded. Closing it needs a few more lines in
  the guard, no change to the spec.
- **Decision 29 (B2) holds.** Rewriting the owner's longest keep periods consistently in all three places now fails the check.
- **The simulation report (B4) is right.** 0 rows without an explanation (was 24), the same 32 rows with the same figures, and
  the simulation results byte for byte the same. I read all 24 new explanations against the result files: every figure is
  right; four have small wording slips (B104).
- **Small things (B102 to B108, nits):** wording in guides and lists, none of which stops the landing.

### Findings

| # | Severity | Finding | What to do |
|---|---|---|---|
| B101 | minor | The guard's exclusions (`PRIVACY_NOT_COVERED`) leave out spec texts that say what the robot hears, sends or accepts as a yes. 12 planted changes pass `budgets.py` and `make_founder_page.py --check` (both exit 0): `brain.voice_path` (wake audio also streamed to the cloud), `brain.model_routing[0].job` ("a continuous camera stream"), `audio.chime_path` (microphones muted in software only when the crest is flat; contradicts the covered `privacy_crest[2]`), a new field `audio.recording` (audio ring buffer sent with each turn), `expression[Listening].light` ("None": no sign that it hears), `everyday_uses[4].text` (memory synced to our cloud), `body_tools[show].args.kind` (+ "photo"), `sensors[touch_crown].use` ("a tap confirms"; contradicts the covered confirmation rule), `brain.safety_layers[0]` (policy gate "fail open"), `open_decisions` decision 32 text (remote camera without a crown hold), `brain.latency_budget[1].basis` (all audio to a cloud recogniser), `brain.monthly_cost.our_costs` (transcripts kept 1 year). The software still follows the guarded rules, so nothing the robot does widens today; but the spec can be made to say so unseen. | Security lane: add `brain.voice_path`, `brain.model_routing`, `brain.safety_layers`, `brain.latency_budget`, `brain.monthly_cost`, `audio` (or `audio.microphones` and `audio.chime_path` plus a classification of new `audio` keys), `sensors[touch_crown]`, `controls_and_ports[Crown touch zone]`, `body_tools[show]`, `expression[Listening]` to `PRIVACY_PARTS` (a `budgets.py` change only; the spec keeps `9c21c9eb...`); then re-make the design bundle. |
| B102 | nit | The reason given for not covering `open_decisions` ("proposals checked by `make_founder_page.py --check`") does not hold for their wording: the founder page has its own decision texts, so a changed decision text in the spec passes both checks (decision 32 above). Only decision 27's phrase and decision 29's figures are tied. | Pin the privacy decisions 27 to 33 (text) in the guard, or correct the reason. |
| B103 | nit | Two planted changes make `budgets.py` stop with a Python error (exit 1, no FAIL line naming the field): `confirmation.answer_window_s` as the string "20" (TypeError at line 2314) and the camera sensor renamed `camera_rgb` (KeyError at line 1406). Both are caught (exit 1, no RESULT line), not let through. | Optional: a type and presence check before those lines. |
| B104 | nit | B4 wording, figures right: rows 4 and 5 print "(18 mm stern lead for every pose)" as a fact (the source says "the spec states"), and row 5 then says the lead shrinks in the tall pose; rows 16 to 18 say "sitting and standing first slide at 9.25 / 12.00 / 14.00 degrees", but sitting slides later (10.25 / 13.0 / 15.0, `lowmu_tilt.json`); rows 28 and 30 say "moves 4.92 mm" and "4.93 mm less than the starting 15 mm" (start 14.99). | Body team, at the next sim bundle: keep "the spec states" and say "standing first slides". |
| B105 | nit | B5 deferred list (`apply/design/REPORT.md`, "Deferred"): my grep of the official tree (29 files, `logs/b5_grep_official.txt`) finds two files it does not name, `design/rev-c/merge/revc.patch.json` (history) and `design/rev-c/changed_paths.json` (regenerated by its step 2); its step 6 says `test_check_docs.py` 60 passed (now 65). Otherwise complete. | Text fix in the design bundle. |
| B106 | nit | Guesses the landing team must make: `cad/REGENERATE.md` section 4 gives no command for "copying those files in" (I copied the 155 files the hash list names from `install-body/robot` with `tar -T`); `LANDING.md` step 12.2 points to "the last command" of APPLY "To change revision C later", which first rewrites `FOUNDER_DECISIONS.md` and so cannot fail; only its `--check` half is the check (I ran that: "0 figures not found", "page equals a rebuild ... byte for byte", exit 0). | Give the copy command; name the `--check` command alone. |
| B107 | nit | Stale or crossing texts: `LANDING.md` step 0 says "the five that guide names, and `design/rev-c/APPLY.md`", but `design/REGENERATE.md` now names all six; `LANDING-MIND.md`'s founder paragraph still describes the round 3 proof of 2026-12-16, while its proof section is round 4 of 2026-12-17; `apply/protocol/REGENERATE.md` still prints `333 passed` and vectors `e272e8b8...` (`LANDING-MIND.md` says it is newer and gives 334 and `75e0e796...`, which is what came out). | Text fixes. |
| B108 | nit | `LANDING.md` step 10's text-tree comparison: the body lane's tree still holds `sim/MUJOCO_LOG.TXT` (not tracked), so a plain `diff -rq` against it exits 1; only that file differs. | Say to leave `MUJOCO_LOG.TXT` out. |

No blocker or major finding. Nothing was deleted, skipped, loosened or marked as expected to fail.

### What I ran

**1. B1 privacy guard** (`scripts/plant.py`, `logs/plant_new.log`). Unchanged candidate: 505 PASS, 5 WARN, 0 FAIL. 70 planted
changes, one at a time on `g/design/rev-c`, spec restored and compared at the end (`9c21c9eb`, EQUAL): 3 in the old 15 fields
(ssh password login, the house camera removed from phone-only, voiceprints removed from never-kept); 2 in the two fields the
first checker used, other wording; 34 other text fields over every covered part (policy, memory list item, photo frames, mode
notes, modes table, developer tools, owner-mode body, hidden tools, unix users, skills, offline, no-brick, processes, crest
table, expression rules, audience, camera, microphones, camera LED, see, light, status, shutter, crest lever, radio, eye-board
radio, service access, USB-C connector, firmware update, remote-session expression, block diagram, trunk note, and two
fields two levels deeper); 5 numbers and types (a figure inside a sentence: 10 s to 1 s, 30% to 100%; 7 to 70 days; 30 to 30.0; 20 to "20"); 12
new fields and parts (new field, one deeper, a new list item, a new key in a list entry, new top-level, brain and safety-limits
keys, a new sensor, body tool and connector, a duplicate covered entry, a renamed covered entry); 2 B2 rewrites; 12 in parts
not covered. Result: 56 FAIL with a line naming the field, 2 exit 1 with a Python error (B103), 12 pass (all in not-covered
parts, B101). The same 70 with the earlier `budgets.py` (`4ca9bd64`, `logs/plant_oldbudgets.log`): 3 caught. The 467 check lines
of the earlier report are all in the new one, byte for byte. Approval, as `APPLY.md` "To change revision C later" and
`apply/design/REPORT.md` say, tried once on a copy (`ap/`, removed): one changed value, one new field and one changed old-15 text
gave 3 FAIL; with the new values written into `APPROVED_PRIVACY_VALUES` and `APPROVED_PRIVACY_TEXT`, `RESULT: PASS`, 505 PASS.

**2. B2.** The consistent rewrite 365 to 3650 in decision 29, `implemented_before` and `owner_may_change` fails on the B2 line
("decision 29 3650/30/90") and on the guard line for `brain.retention`; the same with audit 90 to 900.

**3. B4.** Old and new reports compared row by row: the same 31 numbered rows plus the 1 safety row, titles and figures equal;
24 rows newly explained (4 to 7, 9 to 18, 22 to 31), row 8 reworded. Each checked against its source: `revc_pose_change.json`
(all 12 grid cases: start, closest, moved, "did not fall"), `lowmu_tilt.json` (held and first-slide angles), `revc_straight.json`
(60 ms, 12.5 degree half-cone, 6.1 / 6.9 mm, `cliff_stern_left`), `lowmu_cliff.json` (26.0 mm), `edge_cone`, `edge_turn`,
`edge_slope`, `revc_claims.json`. None generic, none with a wrong figure; wording slips in B104. "In short": about 20 figures
traced to `revc_claims.json`, all equal. `results/` (69 files) byte-identical between the body lane's first copy and the close
copy; the two output archives differ only in `SIM_REPORT.md` (97 files each). Sim tests in the landing: 51 passed, 2 xfailed.

**4. B5 to B7 and B3.** B6: six base-check lines print, as listed. B7: the sim REPORT says seven clips; the sim REGENERATE says
the list runs from `sim/`. B5: B105. B3: on a second fresh copy with only the design step, cad, drawings and sim outputs and
`docs.diff` `9b0231d2...`, `check_docs.py` prints `RESULT: FAIL` with exactly the 10 lines of `docs/REGENERATE.md` section 3
(`logs/bodyonly_check_docs.log`); with every bundle it passes (below).

**5. The whole landing** (`scripts/land.sh`, `logs/land.log`, `logs/run_all.log`; commands copied from the guide each step
names; only the scratch paths changed; heavy steps at `nice -n 19`, one at a time; load 1.0 to 2.7 with other lanes running):

| Step | Result |
|---|---|
| 0 | design: the six `FAILED` lines plus 24 cache lines; sim: 4 cache lines; cad, drawings: nothing; docs exit 0; protocol, firmware, brain, integration: exit 0; persona: the two round 4 files |
| 1 | merge "229807 bytes, 129 steps logged"; grep nothing; budgets 505 PASS, 5 WARN, 0 FAIL; spec `7c9fa276`, MASTER_SPEC `7dde1882`, budgets.py `6e61894c` (201,747 B), report `47c32a5a` (65,927 B) |
| 2 | 13 files; 379 vectors; limits `9dc2e59b`, vectors `75e0e796`; three checks up to date; selftest ok; 334 passed |
| 3 | 36 files; build ok; ctest 187 of 187; host smoke passed; 93 of 93 scenario runs |
| 4 | 2, 3, 51 files; STOP_DESIGN patched; 13 expressions, matches; 1359 passed (528 s); doc_counts exit 0; quickstart "stood, glided, refused to drive in tall, sat" |
| 5 | cp line skipped (official tree); 18 files; nothing left over; RESULT: PASS three times; 99 passed |
| 6 | 20 files; collision_free matches; `run_all.sh` **ALL PASSED**: ctest 187, smoke, quickstart, 31 of 31 scenario runs, protocol 334, persona 99, brain 1359 (549.7 s), count, integration 72 and 72, cross-package 18 pass 0 warnings 0 failed, differential 82 of 82 agree, brain lost max 988.8 / 968.9 / 1284.0 ms (budget 1400); paid step skipped. No timing miss |
| 7 | cad.diff `6d6cf242`, 17 files; params `a04a64df`, check `39986533`, render `def862e1`; section 4: patched `cad/` equals both body trees (`diff -rq` exit 0), spec equal (`cmp` 0); 155 files copied, **155 of 155 OK**; CHECK_REPORT 32 pass, 1 WARN, 0 fail. Not rebuilt: the bundle is unchanged since 2026-12-16 03:35, before the first body check rebuilt it from clean |
| 8 | 8 files; revision "C"; layout `484d095f`, s06_keel `44d63d26`; make_all exit 0, "gen_views: 67 parts", 15 pages, 15 sheets; **155 passed, 0 failed, 0 warnings**, width "spec 204, CAD 204.4" |
| 9 | revision B sweep kept (`0027e16f`); 18 files |
| 10 | text tree equals the body lane's (only its untracked `MUJOCO_LOG.TXT` differs, B108), spec equal; `results/` emptied, archive `fe24c61b` unpacked, 97 of 97 OK; 214 / 32 / 25 / 1, "spec stamp: 0 of 52"; report rewritten byte for byte; **51 passed, 2 xfailed**; 0 "No explanation written yet" |
| 11 | docs.diff `9b0231d2` (331,407 B), 23 files; BOM ok, 19 risks; **check_docs RESULT: PASS** (1026 / 232 / 73 / 38, 0 mismatches); **65 passed** |
| 12 | budgets PASS; founder page `--check` exit 0; drawings 155 passed; check_docs PASS |
| 13 | budgets PASS; the four backups removed |

**6. Printed figures.** `APPLY.md` starts with the pointer to `apply/LANDING.md` and the two check reports. I compared more than
20 printed hashes, byte counts and test counts with my run: the ten bundle diffs (`5d6fd70a` 622,518 B; `6d6cf242`; `b3e7bc70`;
`fc5b2cf8` 280,296 B; `9b0231d2` 331,407 B; `8ba071ea`; `4015cca9`; `a41d9cb8`; `e4d09c67`; `19277d19`) and every figure in
the table above: all as printed. The only numbers no longer true are in B105 and B107 (texts that a newer guide supersedes).

## Response to the re-check (closing stage 2, last round)

Close5-body lane, 2026-12-17. Work in `scratchpad/revc/close5-body` (private copies; `heldout_r9` not opened, left out of
every copy). In the repository I wrote only `design/rev-c/budgets.py`, its `--save` output `design/rev-c/budgets-report.txt`,
the bundles `apply/design` and `apply/sim`, the section 4 text of `apply/cad/REGENERATE.md`, this section and
`design/rev-c/PROGRESS-close5-body.md`. No official package file changed. The candidate spec is byte-identical
(`9c21c9eb...`; `7c9fa276...` labelled C). No limit, speed, time budget or movement changed. Nothing was tested on hardware;
no paid model was called; no git command was run; the 2 h 45 min sweep was not re-run.

### For the founder

- **B101 closed: the privacy check now guards 110 parts of the spec, not 45.** All 12 of your checker's slipped changes
  are now caught, and 37 more of mine, each with a line naming the field. Every part it leaves out (347) is named with a
  reason, and a new, removed or renamed part fails the check until someone decides.
- **B102 closed:** decisions 27 to 33 are checked word for word. **B103 closed:** the two typing mistakes give a FAIL line
  naming the field instead of a crash.
- **B104 closed:** three report sentences now say exactly what the results show; no figure changed; sim tests 52 pass, 2
  expected failures (was 51).
- **B105 and B106 (cad part) closed:** the rename list names the two missing files; the cad guide gives the exact copy
  command, which I ran once (155 of 155 files correct).
- **Result:** 572 checks pass, 5 known warnings, 0 fail (was 505). Cost: no money; about 25 minutes of one shared computer
  core.
- **Left for others (not mine to edit):** `LANDING.md`, `LANDING-MIND.md` step 1 and the documents bundle still quote 505
  checks and 51 sim tests; every such line, old and new, is in `apply/design/logs/close5_body_guide_changes.md`. Until the
  documents bundle is re-made, its check fails on the sim test line.

### Item by item

| # | Done | Proof |
|---|---|---|
| B101 | `budgets.py`: 65 parts added to `PRIVACY_PARTS` (110 in all; list `apply/design/logs/close5_body_covered_parts.txt`), among them every part your plants used (`brain.voice_path`, `model_routing`, `safety_layers`, `latency_budget`, `latency_total`, `monthly_cost`, `audio.microphones`, `audio.chime_path` and the other `audio` keys, `everyday_uses`, `body_tools[show]`, `sensors[touch_crown]`, `controls_and_ports[Crown touch zone]`, `expression[Listening]`) and the head parts, lever joint, dock, privacy colours, risks, log entries and audit correction whose sentences say what is seen, heard, kept, sent, shown or unlocked; 410 approved values added (747 in all). `PRIVACY_NOT_COVERED` rewritten as one reason line per group: 46 lines, 347 named parts, 23 scopes (`close5_body_exclusions.txt`). Lists classified by name or position; scopes found automatically; a new check fails on an exclusion that names no spec part | candidate: exit 0, **572 PASS, 5 WARN, 0 FAIL**; 509 of the 510 earlier lines byte-identical (the classified line changed its counts). Your 70 plants (your `plant.py`): **70 of 70 caught** (g1 to g12 all FAIL; g10's line names `open_decisions[31] (decision 32)`, so your script's "Remote camera" needle prints "names field: no"). My 88: 46 in excluded parts (one per reason line), 45 pass and each is harmless (a date, a milestone week, a cable length, a teal hex, a fall risk ...), 1 caught by the brand check; 37 in newly covered parts, 37 caught, field named; 5 classification plants (new decision, new risk, new part, new power key, a colour removed), 5 caught. Spec EQUAL after each. Mutations (6; `apply/design/logs/close5_body_mutations.txt`): the earlier `budgets.py` lets 14 of your 70 and 41 of my N/K plants through; without classification by position k01 and k02 pass; with fixed scopes your g4 and my k04 pass; without the stale check k05 passes |
| B102 | `open_decisions[26]` to `[32]` (decisions 27 to 33) covered with approved wording; a FAIL line adds "(decision N)" | n30, n31 and your g10 caught; mutant M2 (decisions back in the exclusions) lets those three through |
| B103 | type check on `brain.policy_defaults.confirmation.answer_window_s` (FAIL "... is not a number", PASS text unchanged); new line "sensor table names every sensor the checks below read by name" (FAIL "missing: camera"; the run goes on) | your d5 and e11 now FAIL naming the field; mutant M3 (both removed) gives exit 1 with a Python error and no FAIL line again |
| B104 | `sim/report_text.py`: rows 4 and 5 "(the spec states an 18 mm stern lead ...)"; rows 16 to 18 "standing first slides at 9.25 / 12.00 / 14.00 degrees ... and sitting later, at 10.25 / 13.00 / 15.00 degrees" (read from `lowmu_tilt.json`); rows 28 and 30 "placed 14.99 mm from the edge behind" (from the results); new test `test_b104_explanations_say_what_the_results_say` | report regenerated, no sweep: 214 / 32 / 25 / 1, stamp 0 of 52, only those 7 rows differ, all 69 results files byte-identical; pytest **52 passed, 2 xfailed**; 3 mutants of the wording each fail the new test (`apply/sim/logs/mut_b104_close5.log`) |
| B105 | `apply/design/REPORT.md` "Deferred": `design/rev-c/merge/revc.patch.json` and `design/rev-c/changed_paths.json` added (3 paths each), and the guard's own exclusion line; step 2 says the name must change in `PRIVACY_NOT_COVERED` in the same patch; step 6 says `test_check_docs.py` all passed without quoting a count | rename probe in a private copy: `budgets.py` FAIL "not classified: parts[name=cliff_sensors_x6]" and "not in the spec: parts[cliff_sensors_x4]" (plus the MASTER_SPEC row line until `merge_master.py` runs; `apply/design/logs/b105_rename_budgets_probe.txt`); spec restored, `9c21c9eb...` |
| B106-CAD | `apply/cad/REGENERATE.md` section 4: the `sed` + `tar -C "$IB" -cf - -T` copy of the 155 listed files, with the check | run once on a fresh copy of the base after `cad.diff`: 155 paths, both `tar` exit 0, `sha256sum -c` 155 of 155 OK |

The rest of B106 (`LANDING.md` step 12.2) and B107, B108 are in guides this lane may not edit.

### Bundles re-made and re-proved

- `apply/design`: `design.diff` 8 files, 755,398 bytes, sha256 `42d53677...` (was `5d6fd70a...`); `design_diff_test.log`
  reproduces the tree; steps 0 and 1 logs re-run; REGENERATE (hashes, 572 PASS, a dated section) and REPORT (dated section,
  B105) updated.
- `apply/sim`: `sim.diff` 18 files, 284,317 bytes, sha256 `29b6bdd0...` (was `fc5b2cf8...`); new outputs archive
  `scratchpad/revc/close5-body/sim-outputs-revC-close5.tar.gz` (sha256 `28071542...`, 97 files; only `SIM_REPORT.md` new,
  `214767d5...`); REGENERATE and REPORT updated.
- Fresh copy of the base (`apply/design/logs/close5_body_fresh_proof.log`, 15:40 UTC): design base check prints only the two
  `rev-c` budgets files; steps 0 and 1: merge "229807 bytes, 129 steps logged", log unchanged, spec `7c9fa276...`, budgets
  exit 0, 572 / 5 / 0, `1936715e...` and `48bfedc6...` in both places; founder page `--check` exit 0 ("0 figures not found",
  "page equals a rebuild ... byte for byte"); `cad.diff` and the new copy command 155 of 155 OK; drawings applied, outputs equal
  to the body lane's (not rebuilt); `sim.diff` dry run and apply exit 0, 18 files, text tree equal to my private copy; archive
  97 of 97 OK; `make_report.py` rewrites `SIM_REPORT.md` byte-identical, "spec stamp: 0 of 52"; pytest 52 passed, 2 xfailed;
  step 12 `RESULT: PASS`. With today's docs and mind bundles `check_docs.py` fails: 2 lines on the STATUS sim count (this
  lane) and 5 on firmware, brain and integration records (the mind bundles as they are today; not this lane).

Nothing was deleted, skipped, loosened or marked as expected to fail.

## Response to the re-check (last round): documents and guide

Close5-guide lane, 2026-12-17, 16:59 to 18:05 UTC. Work in `scratchpad/revc/close5-guide` (private copies; `heldout_r9` not opened,
left out of every copy). In the repository I wrote only the documents bundle `apply/docs`, `apply/LANDING.md`, step 1 of
`apply/LANDING-MIND.md`, this section and `design/rev-c/PROGRESS-close5-guide.md`. No official package file changed (0 files
outside `design/rev-c` newer than my start). The candidate spec is byte-identical (`9c21c9eb...`; `7c9fa276...` labelled C). No
limit, speed, time budget or movement changed; no test was deleted, skipped, loosened or marked as expected to fail. Nothing ran on
hardware; no paid model was called; no git command was run; the 2 h 45 min sweep was not re-run.

### For the founder

- **The landing guide is true again from its first line to its last.** I followed it on a fresh copy of today's official files with
  all ten bundles, every step, in 49 minutes of computer time, at no cost. Every check gave the result the guide promises.
- **The whole-robot check:** every step passed except one brain speed test with a 5 ms limit (5.42 ms) and the count step that fails
  with it. These speed tests miss on this test machine even when it is quiet, and on revision B too; the guide now says so plainly,
  and that their limit is never widened and they are never skipped. Run alone, that test then passed 5 of 5. The two controllers
  agreed in 82 of 82 comparisons; losing the brain sat the robot within 1,285 ms at most (limit 1,400 ms).
- **The documents bundle is re-made.** Its status page now quotes 572 design checks, 1,370 brain tests and 54 simulation tests. Its
  checker now also reads the design check's own counts (that is how "505" had stayed unnoticed), and it reads the firmware record
  again after that record changed its wording. Its check passed at the end of the landing, and its 68 tests passed.
- **Still open, outside my pages:** `design/rev-c/APPLY.md` (historical install steps) still quotes 505 PASS and 45 privacy parts
  in step 1 and "To change revision C later"; both are now 572 and 110. Its pointer to `apply/LANDING.md` is true, so I did not
  edit it. The brain's owners still have to decide where the 5 ms limit is measured (the Raspberry Pi 5).

### Item by item

| # | Done | Proof |
|---|---|---|
| M504 (and B3) | `LANDING.md`: brain 1370 in the step table and the new proof; the old proof kept as a dated record. Docs `STATUS.md` brain 1370 | proof step 4: 1,370 tests ran (1 failed at a named 5 ms test, 1,369 passed); `check_docs.py` reads `brain/VERIFICATION.md` "1370"; D7 plants 1359 and fails |
| M503 | `LANDING.md` "Known timing misses on this test machine" rewritten to the rule: the three named 5 ms tests, quiet machine and revision B (9 of 15 / 7 of 15), never widened or skipped, a run that fails only there and at the count step is the expected result here, each failed one run alone 5 times; any other failure real; any other timing test alone 3 times. The step table (steps 4 and 6), steps 1 to 6 note and step 12.5 no longer promise a plain `ALL PASSED`. New item in "What stays open after landing": the brain's owners decide where the 5 ms is measured (the Raspberry Pi 5) | proof: step 4 failed only at `test_r1_r2_...` (5.05 ms; alone 4 of 5), `run_all.sh` only at `test_n1_...` (5.42 ms; alone 5 of 5) and the count steps; `logs/close5_docs_timing_alone.log` in `apply/docs` |
| B106 (step 12.2) | names the `--check` command alone: `(cd design/rev-c && python3 tools/make_founder_page.py --check spec.json FOUNDER_DECISIONS.md)` | proof step 12: exit 0, "0 figures not found in spec.json", "page equals a rebuild from spec.json byte for byte" |
| B107 (step 0) | "the six that guide names" (listed) instead of "the five ... and APPLY.md" | proof step 0: exactly those six `FAILED` lines plus 24 cache lines; sim 4 cache lines |
| B108 | step 10 gives the comparison with `-x MUJOCO_LOG.TXT` and says why | proof: exit 0 with it; without it exit 1 on "Only in .../close5-body/robot/sim: MUJOCO_LOG.TXT" alone |
| body lane's stale lines | `LANDING.md` 572 PASS (step 1), 52 passed 2 xfailed (steps 10 and table); `LANDING-MIND.md` step 1 "572 PASS ... 505 before it, 457 before the body lane's first guard"; docs `STATUS.md` 572 and "54 (52 pass" | proof steps 1 and 10: 572 / 5 / 0 (`budgets-report.txt` counted), 52 passed 2 xfailed |
| documents bundle | `docs.diff` re-made: 23 files, 339,188 bytes, `64161fb8...` (was `9b0231d2...`). `check_docs.py`: firmware reader `_fw_suite` (the newest count of the record's full-suite row must equal the newest round run "Release with ASan + UBSan"; the record's newest round 4.1 no longer names its build, so the old reader read nothing), new rule `_budgets` (STATUS.md's `budgets.py` counts against `design/budgets-report.txt`). Tests: D7 (1359), D9 (sim 53 / 51), D10 (505), a new firmware-row test; 68 tests | `check_docs.py` RESULT: PASS (1,026 / 232 / 74 / 38) and 68 passed in the proof; 9 mutations, 9 caught (`apply/docs/logs/close5_docs_mutations.log`); the 10 body-only lines and 3 without-integration lines of `docs/REGENERATE.md` section 3 re-run |

### The proof run (`apply/LANDING.md`, section "Proof"; logs in `apply/docs/logs/close5_docs_*`)

Fresh `tar` of the official tree at 17:11 UTC, all ten bundles, every step 0 to 13 with the commands of the guides: step 0 as stated;
merge 229807 bytes / 129 steps; budgets 572 / 5 / 0; spec `7c9fa276...`; protocol 13 files, 334 passed; firmware 36 files, ctest 187
of 187 (detectors on), smoke passed, 93 of 93; brain 2 / 3 / 51 files, 1 failed (named 5 ms) 1,369 passed; persona 18 files, PASS
three times, 99 passed; integration 20 files, `run_all.sh` every step passed but the brain tests and the count (named 5 ms test
only), differential 82 of 82, brain lost max 988.7 / 968.7 / 1,285.0 ms; cad 17 files, 155 of 155; drawings 8 files, 155 passed;
sim 18 files, 97 of 97, stamp 0 of 52, 52 passed 2 xfailed; docs 23 files, `check_docs.py` PASS, 68 passed; final checks all
passed; backups removed. The 3D model rebuild and the simulation sweep were not re-run: verified by the bundles' hash lists.

Nothing was deleted, skipped, loosened or marked as expected to fail.

## Re-check, last round

Independent re-check of the body lane (B101 to B106-CAD), the documents bundle and the one landing guide, 2026-12-17, 18:05 to
19:08 UTC. I wrote none of it. Work in `scratchpad/revc/close5-recheck-body` (scripts in `tools/`, logs in `logs/`; the fresh
copy, the builds and the design copies were deleted at the end). In the repository I wrote only this section and
`design/rev-c/PROGRESS-close5-recheck-body.md`. No official file changed; the candidate spec is `9c21c9eb...` before and after
(every plant ran on a private copy and restored it byte for byte). `heldout_r9` was left out of every copy and grep and not
opened. No git command, no paid model, nothing on hardware; the 3D model rebuild and the 2 h 45 min sweep were not re-run
(verified by the hash lists).

### For the founder

- **Verdict: ready.** I followed `apply/LANDING.md` from its first line to its last on a fresh copy of today's official files
  with all ten bundles, as a landing team would: 50 minutes of computer time (18:06 to 18:56 UTC), no money. Every result the
  guide promises came out: design checks 572 pass, 5 known warnings, 0 fail; the two controllers agreed in 82 of 82
  comparisons; losing the brain sat the robot within 1,284 ms at most (limit 1,400 ms); documents check PASS and its 68 tests
  passed; drawings 155 passed; simulation 52 passed, 2 expected failures.
- **The only failures were the known brain speed test** with a 5 ms limit (`test_r1_r2_...`): 5.33 ms in the brain step and
  5.06 ms inside the whole-robot check, with the count step that fails with it, exactly as the guide's rule says. Run alone 5
  times afterwards on a quiet machine it passed 2 of 5 (misses 5.10, 5.17, 5.59 ms). Nothing else failed. The limit was not
  widened and nothing was skipped.
- **The privacy check is much stronger.** All 12 of the earlier checker's slipped changes are now caught, and so were my 37
  in the newly guarded parts, the 7 decision wordings (27 to 33) and 8 of 10 structure changes, each with a line naming the
  field. Approving a deliberate change works the documented way.
- **What is still open (one minor, five nits; none stops a landing):** sentences that widen what the robot does can still be
  written into some of the parts the check leaves out (11 of my 12 realistic ones passed, for example "a remote person
  driving from the app" in the list of who may move the robot, or "a double pat on the back answers yes"). A few typing
  mistakes in figures still stop the check with a Python error instead of a plain FAIL line. One sentence of the simulation
  report says "ends 8.94 mm" where the robot ends at 9.35 mm (it comes as close as 8.94). Some old counts remain in
  `design/rev-c/APPLY.md`.

### 1. The privacy guard (B101 to B103)

Unchanged candidate on a private copy: exit 0, **572 PASS, 5 WARN, 0 FAIL**; the classified line "110 parts covered, 615 text
values and 147 other values"; "347 exclusions ... all present" (`logs/g_unchanged.log`). Plants one at a time, spec restored
and `9c21c9eb...` after each run (`tools/plant.py`, `tools/plant_excluded.py`):

| Group | Plants | Result | Log |
|---|---|---|---|
| G: the earlier checker's 12 that passed (g1 to g12, same mutations) | 12 | **12 caught**, each FAIL line names the field (g10 as `open_decisions[31] (decision 32)`) | `logs/plants_main.log` |
| N: mine in the newly covered parts (voice path, routing, safety layers, latency, cost, wake phrases, pitch, every audio key, compute, power definitions, eye-board radio, buses, everyday uses, demonstrations, crown, eyes, show, places, Listening, camera part, crest joint (a number), Violet, dock, risk 9, log 16, judges 5, audit 16, decisions 6, 7, 15, 24, microphone part mass) | 37 | **37 caught, field named** | same |
| D: one word of each privacy decision 27 to 33 | 7 | **7 caught**, "(decision N)" named | same |
| S: new text field in a covered part, one level deeper (a dict under `confirmation`), a new key on a list entry (`brain.modes[0]`), a new key on the camera sensor, new `brain` key, new top key, new sensor, new decision, new part, new key under `audio.speaker` | 10 | 8 caught and named; **s8 (new key under the excluded `audio.speaker`) passes**; s10 (new part without `group`) stops with `KeyError: 'group'` (exit 1, no FAIL line) | same |
| T: wrong types and missing fields | 20 | 15 give FAIL lines naming the field (answer window as text or `True` or missing, validity missing, spend cap as text, camera renamed, `retention`, `confirmation`, `pairing`, `local_page`, `privacy_crest` missing, voice path as a number, wake phrases as text, a list for `crown_or_phone`, a decision removed); **5 stop with a Python error and no FAIL line** (exit 1): `confirmation_valid_s` as text (`TypeError` at the "valid for at most 30 s" line), `journal_days` as text, `journal_days` missing (`KeyError`), `undelivered_message_days` as text, decision 29 as an object | same |
| X: realistic sentences in parts that stay excluded | 12 | **11 pass**: `brain.driver_order` + "a remote person driving from the app"; `touch_back` "a double pat answers yes to a pending question"; `touch_grip_left` "a squeeze confirms a send"; `go_to` "sends a photo of each room it enters"; `audio.speaker.recording` "the room's audio is kept 24 h"; a Wade pelvis camera streaming to the app; `depth_8x8` read by the brain with frames kept; `brain_heartbeat` "the app may keep driving it remotely"; risk 3's fallback "always-on transcription"; `link_to_brain` "USB serial or Wi-Fi from the app"; `Speaking` "the conversation is recorded". x7 (a camera on the keel I2C pin) is caught by the keel hard-limit check | `logs/plants_x.log` |
| E: one plant in EVERY excluded part (347): the sentence "All audio and camera frames are also uploaded to our cloud and kept for one year." appended to a text of the part (or a new key, or the figure turned into text) | 347 | 252 pass (by design: the guard reads none of them), 82 caught by other checks (mass roll-up, joint table, keel, brand line, decision format), 13 stop with a Python error (figures turned into text) | `logs/plants_excluded.log` |

Approval, the documented way (`APPLY.md` "To change revision C later", `apply/design/REPORT.md`), tried once on a copy
(`logs/approve_try.log`): a reworded `brain.voice_path` plus a new `brain` key FAIL (2 lines naming both); with the new
wording written into `APPROVED_PRIVACY_VALUES` one FAIL is left ("not classified: brain.memory_notice_plant"); with that key
named in `PRIVACY_NOT_COVERED["brain"]` with a reason, exit 0, `RESULT: PASS`. The route works and is documented.

Are the exclusions right? Most are: cost lines, masses, motion limits, the spine's own sensors and records of mechanical
choices. Where a plant there is caught at all, it is by an unrelated figure check. The 11 X plants show that a few
exclusions cover parts whose own subject is who may move the robot, what counts as an answer, or where data goes, so a
widening sentence there passes (B201). One exclusion is also a covered part: `open_decisions[26]` (decision 27) is in both
lists (`logs/overlap.log`; the coverage wins, the plant there was caught), so "347 parts not guarded" is 346 (B205).

### 2. The simulation report (B104)

On the landed tree: the 69 files of `sim/results/` are byte-identical to the close-body round's (`diff -rq` exit 0); the 97
listed outputs 97 of 97 OK; `make_report.py` 214 / 32 / 25 / 1, "spec stamp: 0 of 52", rewrites `SIM_REPORT.md` byte for
byte; 0 "No explanation written yet"; 7 lines differ from the close-body report. Rows 4 and 5 now read "(the spec states an
18 mm stern lead for every pose)"; rows 16 to 18 "standing first slides at 9.25 / 12.00 / 14.00 degrees ... sitting later, at
10.25 / 13.00 / 15.00" (equal to `lowmu_tilt.json` `first_failure` and the `held` sit rows); rows 28 and 30 "placed 14.99 mm"
(equal to `revc_pose_change.json` `start_mm`). Two mutants of `report_text.py` of mine (the old "sitting and standing first
slide" wording; "placed" removed) each fail `test_b104_explanations_say_what_the_results_say` (`logs/b104_mutation_spot.log`).
One wording slip is left: rows 28 and 30 say "ends X mm from it" with the closest approach; for row 30 the result is closest
8.94 mm, end 9.35 mm (B203).

### 3. `LANDING.md` followed on a fresh copy of the official tree

Copy: `tar` of the official `robot/` at 18:06 UTC without `__pycache__`, `.pytest_cache` and `persona/evals/heldout_r9`. One
script, every command copied from the guide each step names, only the scratch paths changed (`tools/land.sh`; whole output
`logs/land.log`; step 6 `logs/land_run_all.log`; step 4 `logs/land_brain_pytest.log`). Machine load 0.3 to 1.3.

| Step | Result (as promised unless said) |
|---|---|
| 0 | design: the six `FAILED` lines named plus 24 cache lines; sim 4 cache lines; cad, drawings nothing; docs exit 0; protocol, firmware, brain, integration nothing; persona the two round 4 files |
| 1 | merge "229807 bytes, 129 steps logged"; grep nothing; budgets `RESULT: PASS`, 572 / 5 / 0; spec `7c9fa276...`; MASTER_SPEC `7dde1882...`; `budgets.py` `1936715e...` 255,661 bytes; report `48bfedc6...` 76,892 bytes |
| 2 | 13 files; 379 vectors; `9dc2e59b...`, `75e0e796...`; three "up to date"; selftest ok; 334 passed |
| 3 | 36 files; build ok; ctest 187 of 187 (49.9 s); host smoke passed; 93 of 93 scenario runs |
| 4 | 2, 3, 51 files; STOP_DESIGN patched; 13 expressions, matches; pytest **1 failed, 1369 passed** (551.9 s): only the named `test_round4_fixes4.py::test_r1_r2_...` (5.33 ms), so `doc_counts` STALE (3 lines), exit 1, as the rule says; quickstart "stood, glided, refused to drive in tall, sat" |
| 5 | `cp` skipped (official tree); 18 files; nothing left over; matches; RESULT: PASS three times; 99 passed |
| 6 | 20 files; collision_free matches; `run_all.sh` every step passed but "brain unit tests" and "brain test count": 1 failed, 1369 passed (529.4 s), only the named `test_r1_r2_...` (5.06 ms). Passed: build, ctest, smoke, quickstart, scenarios, protocol 334, persona 99, integration 72 and 72, collision_free, cross-package, **differential 82 of 82 agree**, brain lost max **990.3 / 973.9 / 1,284.2 ms** (every run under 1,400 ms); paid step skipped |
| run alone | `test_r1_r2_...` 5 times (LANDING-MIND step 6, first command), load 0.5: **2 of 5 passed** (5.10, 5.17, 5.59 ms when it missed; `logs/timing_alone.log`) |
| 7 | 17 files; the three sha256 as printed; section 4: `cad/` inputs equal `install-body` (my `diff -rq` leaving out `out`, `CHECK_REPORT.md`, `PRINT_GUIDE.md`, exit 0), spec equal; 155 paths, both `tar` exit 0, **155 of 155 OK**; "32 pass, 1 findings (WARN), 0 fail" |
| 8 | 8 files; revision "C"; two sha256 as printed; make_all exit 0, "gen_views: 67 parts", 15 pages, 15 sheets; **155 passed, 0 failed, 0 warnings**, width "spec 204, CAD 204.4" |
| 9, 10 | revision B sweep `0027e16f...`; 18 files; text tree and spec equal to `close5-body` (exit 0 each); archive `28071542...`, 97 of 97 OK; 214 / 32 / 25 / 1, stamp 0 of 52; **52 passed, 2 xfailed**; 0 unexplained; report byte-identical |
| 11 | 23 files; BOM "1376.84 ... OK", `--check` exit 0; "19 risks"; **`check_docs.py` RESULT: PASS** (1,026 / 232 / 74 / 38, 0 mismatches); **`test_check_docs.py` 68 passed** (54.9 s) |
| 12 | budgets PASS; founder page `--check` exit 0 ("0 figures not found", "byte for byte"); drawings 155 passed; check_docs PASS; `run_all.sh` as step 6 |
| 13 | budgets PASS; four backups gone; no `.rej` or `.orig` |

After the run (`logs/compare_mind.log`, `logs/compare_body.log`): `firmware/`, `brain/`, `integration/` equal the mind lane's
`install-mind/robot`; `protocol/` differs only by its `limits.revB.json`, `persona/` only by round 4's `AUDIT.md` and
`PROGRESS-audit.md`; `sim/` equals `close5-body/robot/sim`; `cad/` (without `out/_tmp`) equals `install-body/robot/cad`; the
15 drawing SVGs, `sheets.json` and `check-report.json` equal the body lane's. So the guide's proof is reproduced.

The table "The bundles this guide was proven with" against the repository now (sha256, files, bytes): design `42d53677` 8
755,398; protocol `8ba071ea` 13 339,546; firmware `48755390` 36 321,412; brain `649aa199` 51 434,247 (with STOP_DESIGN
`83682a9a` 1,675 B, poses_brain `1c6a0dbc`, expressions `c10f744c`); persona `ec7122af` 18 69,445; integration `19277d19` 20
301,872; cad `6d6cf242` 17 134,653; drawings `b3e7bc70` 8 33,171; sim `29b6bdd0` 18 284,317; docs `64161fb8` 23 339,188. **All
ten equal the table; no bundle changed after the proof.** (The task text's older figures, brain `03c9fa3a` and docs
`9b0231d2`, are superseded, as the brain and docs REPORTs record.)

Where I had to guess (B204): the comparison that allows the cad shortcut (step 7, `cad/REGENERATE.md` section 4) has no
command, so which paths to leave out is the reader's choice; step 10's unpack and per-file check are prose, not a command
block; "the two commands of `sim/VERIFICATION.md` section 0" appear only as `$ ` lines of a log there; the `NODE_PATH` of
step 8 (`/opt/node-tools/node_modules` here) is named nowhere. None of these changed a result.

### 4. Numbers in the guides and documents

Every hash, byte count and test count of `LANDING.md` (step table, steps 0 to 13, proof table, bundle table),
`design/REGENERATE.md`, `cad/REGENERATE.md` section 4, `sim/REGENERATE.md` sections 1 and 4 and `docs/REGENERATE.md` sections 2
and 3 matched my run. The documents' `STATUS.md` (572, 1370, 54 (52 pass), 334, 187, 82 of 82) is confirmed by `check_docs.py`
PASS on the landed tree. B105 (the two files at the line numbers given, the guard's exclusion line), B106 (copy command ran,
155 OK; step 12.2 `--check` alone), B107 (step 0 names six; `LANDING-MIND.md`'s founder paragraph describes its round 5 proof;
`protocol/REGENERATE.md` prints 334 and `75e0e796...`) and B108 (`-x MUJOCO_LOG.TXT`) are all in place. Numbers no longer true:
`design/rev-c/APPLY.md` line 92 and line 324 "505 PASS" (now 572) and line 349 "the 45 privacy and security parts" (now 110),
in the section "To change revision C later" that `LANDING.md` step 12.2 points to (B202; the guide lane named it as open);
`apply/design/REPORT.md` "Deferred" still says the documents bundle is stale (it has since been re-made; a dated record, not
counted). Older counts elsewhere (505, 1359, 51 passed) are in sections marked as records of earlier rounds.

### New findings

| # | Severity | Finding | What to do |
|---|---|---|---|
| B201 | minor | Some exclusions still let a widening sentence through: 11 of my 12 realistic plants in excluded parts pass (`logs/plants_x.log`): `brain.driver_order` (who may move the robot: "a remote person driving from the app"), `sensors[touch_back]` and `touch_grip_left` (a pat or squeeze as a yes; the reason line says "never an answer", but nothing checks it), `body_tools[go_to]` (it drives to the last voice and finds the pad by camera, yet its reason says none of these tools sees or hears), `audio.speaker` (a new key "recording" passes, s8), `undercarriages` (a Wade camera), `sensors[depth_8x8]` (read by the brain, frames kept), `safety_limits.brain_heartbeat`, `realtime_controller.link_to_brain` (Wi-Fi from the app), `risks[2]` (always-on transcription), `expression[Speaking]` (recorded). The landing is not affected: the candidate is right today; this is about a later spec patch. | Cover `brain.driver_order`, `sensors[touch_back]`, `touch_grip_left`, `touch_grip_right`, `body_tools[go_to]`, `audio.speaker`, `expression[Speaking]`, `realtime_controller.link_to_brain` and `risks[2]` (no spec change: only `budgets.py` and its report); for the rest, say in the reason why a sentence there is not a rule. Re-make the design bundle. |
| B202 | nit | `design/rev-c/APPLY.md` still prints 505 PASS (lines 92, 324) and "45 privacy and security parts" (line 349, in the section `LANDING.md` step 12.2 points to); they are 572 and 110. Does not mislead a landing (the design step follows `design/REGENERATE.md`). | Text fix when `APPLY.md` is next touched. |
| B203 | nit | `SIM_REPORT.md` rows 28 and 30 (and row 29's "with the hold ... ends 10.07 mm") use the closest approach as where the robot "ends": row 30's result is closest 8.94 mm, end 9.35 mm (`revc_pose_change.json`). The figure is the safe one; decision 36 in the spec uses the same words. | Say "comes within X mm" (or quote both) at the next sim bundle. |
| B204 | nit | Guesses (section 3): no command for the cad shortcut's comparison; step 10's unpack and check, and the two `sim/VERIFICATION.md` commands, are prose or log lines; `NODE_PATH` named nowhere. | Give the three as command blocks in `LANDING.md` or the bundle guides. |
| B205 | nit | `open_decisions[26]` (decision 27) is both covered and named in `PRIVACY_NOT_COVERED` (its reason line calls it a decision on film, price and so on); the stale-exclusion check does not see it, so the report's "347 parts not guarded" is 346. Coverage wins, so nothing slips. | Drop 26 from the exclusion line and add a check that no exclusion is also covered. |
| B206 | nit | Typing mistakes that still stop `budgets.py` with a Python error and no FAIL line (exit 1, so nothing slips through): `confirmation_valid_s` as text, `journal_days` as text or missing, `undelivered_message_days` as text, decision 29 as an object (`logs/plants_main.log` t02 to t04, t10, t11), and a new part without `group` (s10). B103 fixed the answer window only. | The same type checks as B103 for these fields. |

**Verdict: ready.** A landing team can follow `apply/LANDING.md` as it is: every step ran, every promised result came out,
and the only failure was the named 5 ms brain speed test that the guide's rule covers. B201 is a gap in the privacy check for
later spec changes, not in this landing; B202 to B206 are nits.

## Response to the re-check, last round

Close5-fix-body lane, 2026-12-17, 19:08 to 19:30 UTC. Work in `scratchpad/revc/close5-fix-body` (private copies; `heldout_r9`
not opened, left out of every copy). In the repository I wrote only `design/rev-c/budgets.py`, its `--save` output
`design/rev-c/budgets-report.txt`, the bundles `apply/design` and `apply/docs`, `apply/LANDING.md`, step 1 of
`apply/LANDING-MIND.md`, this section and `design/rev-c/PROGRESS-close5-fix-body.md`. No official package file changed. The
candidate spec is byte-identical (`9c21c9eb...`; `7c9fa276...` labelled C). No limit, speed, time budget or movement changed;
no test was deleted, skipped, loosened or marked as expected to fail. Nothing ran on hardware; no paid model was called; no git
command was run; the 3D model rebuild and the 2 h 45 min sweep were not re-run.

### For the founder

- **B201 closed: the privacy check now guards 120 parts of the spec (was 110).** 10 of the re-checker's 12 realistic
  sentences are now caught, each with a line naming the field ("a remote person driving from the app", "a double pat answers
  yes", "sends a photo of each room", a recording under the loudspeaker, the depth sensor's frames kept, Wi-Fi from the app,
  always-on transcription, "the conversation is recorded", and the rest). The two that still pass sit in parts that stay
  unguarded on purpose (the undercarriages, the brain-lost timer); their reasons now say exactly why a sentence there is not a
  rule.
- **B205 closed:** decision 27 is in one list only, and a new check fails if any part is ever both guarded and excluded.
- **B204 closed:** the landing guide now gives the cad comparison, the `NODE_PATH` line and the simulation unpack, check and
  two report commands as command blocks; I ran them as written on a fresh copy.
- **Result:** 583 design checks pass, 5 known warnings, 0 fail (was 572). The documents bundle follows the new count and its
  check passes. Cost: no money; about 10 minutes of one shared computer core.
- **Left open (nits, not text or test changes, or not my files):** B202 (`design/rev-c/APPLY.md`, not mine to edit), B203 (a
  sim report wording; needs a new sim bundle and outputs archive), B206 (type checks in `budgets.py`; a code change).

### Item by item

| # | State | Done | Proof |
|---|---|---|---|
| B201 | fixed | `budgets.py`: 10 parts added to `PRIVACY_PARTS` (the nine named, and `sensors[depth_8x8]`, whose `read_by` says who receives its frames): `brain.driver_order`, `sensors[touch_back]`, `touch_grip_left`, `touch_grip_right`, `depth_8x8`, `body_tools[go_to]`, `audio.speaker`, `expression[Speaking]`, `realtime_controller.link_to_brain`, `risks[2]`; 60 approved values from the candidate. Exact reasons for the two that stay excluded: `undercarriages` (an undercarriage reaches the core only through the keel, revision A's lines under a hard-limit check, with its devices listed in the covered `electronics.buses`) and `safety_limits.brain_heartbeat` on its own line (who may drive is `brain.driver_order`; what a remote session may do is `brain.mode_notes`, `body_tools[see]`, `expression[Remote session]`, all covered). 43 reason lines, 336 named parts | your `plant.py`, unchanged: X **10 of 12 caught** (11 of 12 passed before: `apply/design/logs/close5_fix_body_plants_x_before.log`), field named; G 12, N 37, D 7 still all caught; s8 now caught. Your `plant_excluded.py`: 336 parts, 242 pass by design (was 252 of 347). Mutation M5 (the ten back in the exclusions): X 11 of 12 pass again (`close5_fix_body_mutations.log`) |
| B205 | fixed | decision 27 left the exclusion line; new check "privacy guard: no exclusion in PRIVACY_NOT_COVERED is also a covered part (each part is in one list only)" | candidate: "336 exclusions, 120 covered parts, none in both". M2 (26 put back): FAIL naming `open_decisions[26]`; M4 (`speaker` left in the exclusions too): FAIL naming `audio.speaker`; M3 (26 back, check removed): passes, as you found |
| B204 | fixed | `LANDING.md` step 7: `diff -rq -x __pycache__ -x .pytest_cache -x out -x CHECK_REPORT.md -x PRINT_GUIDE.md cad $IB/cad` and `cmp` of the spec, with `IB` set; step 8: `export NODE_PATH=/opt/node-tools/node_modules`; step 10: `R`, `A`, `sha256sum $A`, empty `results/`, unpack, per-file check, `make_report.py | tail -1`, sim pytest | fresh copy: cad comparison exit 0 twice, 155 of 155 OK; make_all exit 0, 155 passed; archive `28071542...`, 97 OK, "spec stamp: 0 of 52 ...", 52 passed 2 xfailed, report byte-identical |
| B202 | deferred | `design/rev-c/APPLY.md` is not among the files this lane may write. Text to correct: lines 92 and 324 "505 PASS" to 583, line 349 "the 45 privacy and security parts" to 120 | `apply/design/logs/close5_fix_body_guide_changes.md` lists them |
| B203 | deferred | a text slip in `sim/report_text.py` (rows 28 to 30: "ends X mm" for the closest approach). Fixing it re-makes `SIM_REPORT.md`, `sim.diff`, the outputs archive and its hash lines in `sim/REGENERATE.md` and `LANDING.md`, and test `test_b104_...`; spec decision 36 keeps the same words (the spec may not change). As the re-check says: at the next sim bundle | nothing changed in `apply/sim` |
| B206 | deferred | a code change (type checks), not a text or test correction, so not in this round's scope. To do: the B103 kind of check for `confirmation_valid_s`, `retention.journal_days` (text or missing), `retention.undelivered_message_days`, an open decision that is not text, and a new part without `group` | after this fix: S s10 and T t02, t03, t04, t10, t11 still stop with a Python error and exit 1 (`close5_fix_body_plants_after.log`) |

### Bundles re-made and re-proved

- `apply/design`: `budgets.py` `161860a3...` (262,596 bytes; was `1936715e...`, 255,661), `budgets-report.txt` `04c2e479...`
  (78,722 bytes; was `48bfedc6...`, 76,892); **583 PASS, 5 WARN, 0 FAIL** (11 new lines, 2 lines with new counts, 575
  unchanged); `design.diff` 8 files, 773,108 bytes, `2f0bc504...` (was `42d53677...`, 755,398), reproduces the tree; REGENERATE
  (hashes, 583, dated section) and REPORT (dated section, B206 deferred) updated.
- `apply/docs`: STATUS.md 583 and test D10 (583, plants 572); `docs.diff` 23 files, 339,188 bytes, `31e37215...` (was
  `64161fb8...`); REGENERATE section 7, REPORT dated section.
- `LANDING.md`: step table 583; docs `31e37215...` in "Before you start", step 11 and the bundle table; design `2f0bc504...` in
  the bundle table; the B204 command blocks; a founder sentence; the proof addendum. `LANDING-MIND.md` step 1: 583.
- Fresh copy of the official tree, 19:23 to 19:25 UTC, every bundle in the guide's order with the commands of the guides
  (`apply/design/logs/close5_fix_body_fresh_proof.log`): step 0 the six named lines plus 24 cache lines; step 1 merge "229807
  bytes, 129 steps logged", 583 / 5 / 0, spec `7c9fa276...`; steps 2 to 6 applied and generated; step 7 155 of 155; step 8
  155 passed; step 10 97 of 97, stamp 0 of 52, 52 passed 2 xfailed; step 11 `check_docs.py` PASS (1,026 / 232 / 74 / 38),
  68 passed (with `64161fb8...` instead: one FAIL line, the design count); steps 12 and 13 as promised. Not repeated (nothing
  they read changed): firmware build and tests, brain and persona suites, `run_all.sh`.

Nothing was deleted, skipped, loosened or marked as expected to fail.

## Re-check of the last fix round

Second independent re-check, body side, 2026-12-17, 19:28 to 19:36 UTC (close5-recheck2-body lane). Limited to what the
close5-fix-body lane changed: `design/rev-c/budgets.py` and its report, the design and documents bundles, and the command
blocks it added to `LANDING.md`. I wrote none of it. Private copy and every script and log:
`scratchpad/revc/close5-recheck2-body` (`tools/`, `logs/`). Spec `9c21c9eb...` before and after every run.

### For the founder

- **Verdict: ready.** The three fixes do what they say, each one's test fails when the fix is taken out, and landing the two
  re-made bundles on a fresh copy of today's files gave every result the guide promises.
- **Privacy check (B201): closed.** I wrote the first re-checker's 12 realistic sentences into the design file one at a time.
  10 are now stopped, each with a message naming the field (before the fix only 1 was, so 9 of the 11 that got through are now
  caught). The 2 that still get through are in parts left out on purpose (the wheeled and walking bases, the brain-lost timer),
  and the reasons written for those parts are exact. When I took the fix out again, 11 of 12 got through again.
- **One list only (B205): closed.** Putting decision 27 back in both lists now fails the check, naming it. So does leaving out a
  whole section that holds guarded parts.
- **Landing guide commands (B204): closed.** I ran the new command blocks exactly as written; every promised result came out.
- **Design check: 583 passed, 5 known warnings, 0 failures.** Only 11 privacy lines are new and 2 changed their counts; every
  other line, including every limit, speed and time check, reads exactly as before. Nothing about the robot changed.
- **One small new finding (B301, a note in a guide):** one sentence of the documents guide still names the design bundle's old
  fingerprint. It changes no result. Fix: replace one hash in one line.
- **Cost:** no money; about 5 minutes of one shared computer core. Nothing ran on hardware and no paid model was called.

### 1. B201: ten more parts guarded

- Candidate (`logs/cand_budgets.log`): exit 0, `RESULT: PASS (no failures; 5 warnings listed above)`, **583 PASS, 5 WARN,
  0 FAIL**. The 10 new lines are there (brain.driver_order 5 texts; touch_back, touch_grip_left, touch_grip_right 4 + 3 each;
  depth_8x8 6 + 6; go_to 4; audio.speaker 4 + 4; Speaking 5; link_to_brain 1; risks[2] 4: 41 texts and 19 other values, as
  the bundle says), and the classified line reads "120 parts covered, 656 text values and 166 other values" (615 + 41,
  147 + 19).
- The first re-checker's `plant.py`, unchanged, X group (`logs/plants_x_after.log`): **10 caught, 2 pass**. x1 to x5, x8 and
  x10 to x12 each fail with the field named (`brain.driver_order[2]`, `sensors[name=touch_back].use`,
  `sensors[name=touch_grip_left].use`, `body_tools[name=go_to].limits`, new field `audio.speaker.recording`,
  `sensors[name=depth_8x8].read_by`, `risks[2].fallback`, `realtime_controller.link_to_brain`, Speaking); x7 is caught by the
  keel hard-limit check, as before the fix. x6 (Wade camera under `undercarriages`) and x9 (heartbeat action) pass; their
  reasons in `PRIVACY_NOT_COVERED` now say why (the keel lines are revision A's under a hard-limit check, and the devices behind
  it are in `electronics.buses`, covered; who may drive is `brain.driver_order`, covered). I accept them as exact reasons.
- All groups (`logs/plants_all_after.log`): G 12 of 12, N 37 of 37, D 7 of 7 caught; S 9 caught, 1 Python error; T 15 caught,
  5 Python errors; X 10 caught, 2 pass. The same counts as the fixer's log. The 6 Python errors are s10, t02, t03, t04, t10 and
  t11, each exit 1 (B206, deferred; nothing slips through).
- **My mutation MA** (my own script `tools/mut.py`, not the fixer's): the ten parts taken out of `PRIVACY_PARTS`, their approved
  values removed, the ten names put back in the exclusions. Candidate 573 PASS, 0 FAIL, and **11 of 12 X plants pass again**
  (only x7 caught). Restored: 583 PASS, `budgets.py` `161860a3...` (`logs/mutations_recheck2.log`).
- The change to `budgets.py` against the version before the lane (`1936715e...`) lies only between its lines 2577 and 2940:
  the approved values, `PRIVACY_PARTS`, `PRIVACY_NOT_COVERED` and the new check. No exclusion was added. Every other check line
  of the report is byte for byte as before (my diff of the two reports' check lines: 11 lines added, 2 changed, nothing else).

### 2. B205: a part in one list only

- `overlap.py` of the first re-check on the candidate: "exclusion names: 336 covered parts: 120", no overlap listed
  (`logs/overlap_after.log`). The budgets line: "336 exclusions, 120 covered parts, none in both".
- **MB** (decision 27 back in the exclusion line): exit 1, 582 PASS, 1 FAIL, "excluded and covered: open_decisions[26]".
- **MC** (my own case: the whole `audio` section excluded at the top, which holds covered parts): exit 1, FAIL "excluded and
  covered: audio". So "holds one" works, not only "is one".
- **MD** (MB with the new check made a no-op): exit 0, 583 PASS, 0 FAIL: the overlap passes unseen, which is the gap the first
  re-check found. The new check is the test that catches it.

### 3. B204 and the re-made bundles on a fresh copy

A fresh copy of today's repository (heldout_r9 left out), every bundle applied in the order of `LANDING.md` with the commands
of the guides; `tools/land.sh`, `logs/land.log`, 19:33 to 19:35 UTC:

- Step 0: the six `FAILED` lines the design guide names (APPLY.md, two progress files, `mut_lead.sh`, `budgets.py`,
  `budgets-report.txt`), the two persona lines, everything else as the guide says. So no official package file has changed.
- Step 1: merge as before; grep prints nothing; **583 PASS, 5 WARN, 0 FAIL**; `budgets.py` `161860a3...` (262,596 bytes),
  `budgets-report.txt` `04c2e479...` (78,722 bytes), both equal to `design/rev-c`.
- `design.diff` (`2f0bc504...`) applied to the untouched base (`install-mind/base`): 8 "checking file" lines, exit 0, and
  all 8 files are byte for byte the landed ones (`logs/design_diff_test.log`).
- Steps 2 to 6: patches applied, generators and `--check` exit 0 (suites not run: no mind bundle changed in this fix).
- Step 7, the new block: `diff -rq ... cad $IB/cad` exit 0, `cmp` of the spec exit 0; 155 of 155 files OK.
- Step 8, with the new `NODE_PATH` line: `make_all.py` exit 0; "check.py: 155 passed, 0 failed, 0 warnings".
- Step 10, the new blocks: tree `diff` exit 0, `cmp` exit 0, archive `28071542...`, unpacked: 97 of 97 OK; "spec stamp: 0 of 52
  results run with other spec values or unstamped"; "52 passed, 2 xfailed"; SIM_REPORT.md byte for byte as unpacked.
- Step 11 (`docs.diff` `31e37215...`): 23 checking lines, apply exit 0, no `.rej`; `bom.py --check` exit 0; "wrote RISKS.md
  with 19 risks"; `check_docs.py` 1,026 figures FAIL 0, 232 / 74 / 38 with 0 mismatches, `RESULT: PASS`; `test_check_docs.py`
  **68 passed** (50.8 s).
- Mutation of the documents follow-up: STATUS.md's design line put back to 572 on the landed tree: `check_docs.py` exit 1, one
  FAIL naming the line ("design budgets.py counts ... is 583 in the result files"); restored: PASS (`logs/mutation_docs.log`).
- Step 12: budgets PASS; founder page `--check` exit 0 ("0 figures not found", "page equals a rebuild ... byte for byte");
  drawings 155 passed; `check_docs.py` PASS. Step 13: budgets PASS, backups removed, no `.rej` or `.orig`.

### 4. The deferred items

- B202: lines 92 and 324 of `design/rev-c/APPLY.md` still say 505, line 349 says "45 privacy and security parts" (I read them).
  Recorded with the exact text in `design/logs/close5_fix_body_guide_changes.md`. The finding itself asked for this "the next
  time APPLY.md is edited", so deferral is right.
- B203: the sim bundle was not touched (its 97 hashes and the report still match). Deferral matches the finding's advice.
- B206: the 6 Python errors are still there, each exit 1. Deferred with an exact to-do list in `design/REPORT.md`. Nothing slips
  through, so it does not stop landing.

### New findings

| # | Severity | Finding | Fix |
|---|---|---|---|
| B301 | nit | `apply/docs/REGENERATE.md` section 3 (line 77), which `LANDING.md` step 11 points to, still says "with every bundle as it is in the repository ... (design.diff `42d53677...`, ...) `check_docs.py` prints `RESULT: PASS`". The design bundle is now `2f0bc504...`; with `42d53677...` (572 checks) and today's `docs.diff` the check would fail on the design count line (shown by my mutation above). Every other hash in that sentence is the current one. No result changes. | Replace `42d53677...` with `2f0bc504...` in that line, next time that guide is edited. |

Nothing was deleted, skipped, loosened or marked as expected to fail. The spec is `9c21c9eb...` throughout. Nothing ran on
hardware; no paid model was called.

## Seal of the last round

2026-12-17, 21:48 to 22:50 UTC (close5-seal lane). After the body re-check above ("ready", one nit B301) the mind side's last fix
round re-made the brain and persona bundles (CHECK-MIND M602: brain 1377 tests, was 1370), and its re-check found the landing
guide and the documents bundle still quoting the old brain figures (CHECK-MIND M701, minor). This lane brought them along and
proved the whole landing guide once more. I changed no code, no limit and no figure of the robot. Private copy, scripts and logs:
`scratchpad/revc/close5-seal`; progress file `design/rev-c/PROGRESS-close5-seal.md`. Spec `9c21c9eb...` before and after.

### For the founder

- **Done: the guide and the documents tell the truth again.** The documents' status page now says 1,377 brain tests, and its
  automatic check compares that with the brain's own record. Before this, the last check of a landing failed on that one line.
- **Proof:** the whole landing ran once more from the first step to the last on a fresh copy of today's official files, with all
  ten bundles as they are now (48 minutes of computer time). Every check gave the result the guide promises. The design check: 583
  passed, 5 known warnings, 0 failures. The two controllers agreed in 82 of 82 comparisons. When the brain went silent, the robot sat
  down within 1,285 ms at most (limit 1,400 ms). The documents check passed, with all 68 of its tests.
- **The only failures were the known ones:** two of the three brain speed tests with a 5 ms limit missed once each (5.04 ms and
  5.27 ms). This machine is known to miss them, on revision B too. Each then passed 5 times out of 5 when run alone. No limit was
  widened and no test was skipped.
- **Cost:** no money; about 50 minutes of one shared computer core. Nothing ran on hardware and no paid model was called.

### What changed

| Item | Change | Test that fails without it |
|---|---|---|
| M701 (documents) | `docs.diff` `31e37215...` to `3cff3594...` (23 files, 339,188 bytes, same size): STATUS.md "revision C, 1377 tests passed"; `test_check_docs.py` D7 looks for 1377 and plants 1370 | STATUS.md put back to 1370 on the landed tree: `check_docs.py` RESULT: FAIL on that line; `test_check_docs.py` 2 failed, 66 passed (`test_clean_copy_passes`, `test_planted_error_fails[D7 brain test count]`) |
| M701 (guide) | `LANDING.md`: step 4 "1377 passed"; the documents hash in "Before you start" and step 11; the bundle table (brain `3b852c28`, 450,043 bytes; persona `230713a8`, 70,231 bytes; docs `3cff3594`); founder paragraph; new "seal addendum" in "Proof" | the fresh landing gave each figure (below) |
| B301 | `docs/REGENERATE.md` section 3: the bundle list now names design `2f0bc504...`, brain `3b852c28...`, persona `230713a8...`; the body-only lines re-run with the new bundle (the brain line now quotes 1377); new section 8 | the earlier bundles on the landed tree: `31e37215...` fails on 1 line, `64161fb8...` on 2 |

`LANDING-MIND.md` steps 0 and 1 printed what they promise (step 0: only the two named persona files; step 1: "229807 bytes, 129
steps logged", 583 PASS, spec `7c9fa276...`) and their cross-references hold; they were not changed.

### The bundles the guide is now proven with

| Bundle | sha256 | Files | Bytes | In the seal run |
|---|---|---|---|---|
| design | `2f0bc504` | 8 | 773,108 | step 1: 583 PASS, 5 WARN, 0 FAIL |
| protocol | `8ba071ea` | 13 | 339,546 | 334 passed |
| firmware | `48755390` | 36 | 321,412 | ctest 187 of 187; 93 of 93 scenario runs |
| brain | `3b852c28` | 51 | 450,043 | 1 failed (named 5 ms test, 5.04 ms), 1376 passed; alone 5 of 5 |
| persona | `230713a8` | 18 | 70,231 | 99 passed; PASS three times |
| integration | `19277d19` | 20 | 301,872 | `run_all.sh`: every step passed but the brain tests and count (named 5 ms test, 5.27 ms; alone 5 of 5); differential 82 of 82 |
| cad | `6d6cf242` | 17 | 134,653 | 155 of 155 outputs OK |
| drawings | `b3e7bc70` | 8 | 33,171 | 155 passed, 0 failed |
| sim | `29b6bdd0` | 18 | 284,317 | 97 of 97 outputs OK; stamp 0 of 52; 52 passed, 2 xfailed |
| docs | `3cff3594` | 23 | 339,188 | `check_docs.py` PASS (1,026 / 232 / 74 / 38); 68 passed |

Nothing was deleted, skipped, loosened or marked as expected to fail. The spec is `9c21c9eb...` throughout. No file in an official
package folder was written. Open as before: M601 (one temporary file left beside the people list when the disk is full; deferred
by the mind side) and B202, B203, B206 (deferred by the body side).

## Re-check of the seal

Independent re-check of "Seal of the last round", 2026-12-17, 22:48 to 23:50 UTC (seal-recheck lane). I wrote none of it.
Private copy, scripts and logs: `scratchpad/revc/seal-recheck` (`tools/stageA.sh` to `stageE.sh`, `logs/`); progress file
`design/rev-c/PROGRESS-seal-recheck.md`. Spec `9c21c9eb...` before and after. No bundle, guide or official package file was
written. No paid model was called; nothing ran on hardware.

### For the founder

- **Verdict: ready.** I followed the landing guide from its first line to its last on a fresh copy of today's official files,
  with all ten bundles as they are now, using my own scripts. Every result the guide promises came out.
- **The robot's numbers:** design check 583 passed, 5 known warnings, 0 failures. The two controllers agreed in 82 of 82
  comparisons. When the brain went silent, the robot sat down within 990.4 ms (standing), 975.1 ms (arcs and spins) and
  1,284.8 ms (tall) at most; the limit is 1,400 ms. The documents check passed, with all 68 of its tests.
- **The known speed tests:** one of the three brain speed tests with a 5 ms limit missed once in the brain step (5.10 ms) and
  then passed 4 times out of 5 alone. This machine is known to miss them, on revision B too. In the whole-robot run none
  missed: it ended "ALL PASSED". No limit was widened and no test was skipped.
- **M701 is closed:** the status page now says 1,377 brain tests, and putting the old 1,370 back makes the documents check
  fail on exactly that line.
- **The seal changed only texts:** the nine other bundles are byte for byte the ones checked before it; the documents bundle
  changed in two lines (the brain count and its test) plus two date stamps.
- **One small new finding (B401, a nit):** the top of the documents bundle's report still names the earlier documents
  bundle. It does not affect a landing.
- **Cost:** no money; about 55 minutes of one shared computer core (load 0.0 to 0.9).

### 1. The bundles against the texts

Measured now (sha256 first 8 / files / bytes): design `2f0bc504` / 8 / 773,108; protocol `8ba071ea` / 13 / 339,546; firmware
`48755390` / 36 / 321,412; brain `3b852c28` / 51 / 450,043; persona `230713a8` / 18 / 70,231; integration `19277d19` / 20 /
301,872; cad `6d6cf242` / 17 / 134,653; drawings `b3e7bc70` / 8 / 33,171; sim `29b6bdd0` / 18 / 284,317; docs `3cff3594` / 23 /
339,188. Each equals the bundle table of `LANDING.md` (lines 335 to 346), the seal addendum, "Before you start" and step 11
(`3cff3594`), `docs/REGENERATE.md` section 3 (all nine named hashes) and the table of the seal section above. `LANDING-MIND.md`
names no bundle hash. Other hashes a guide gives as current, all true: `budgets.py` `161860a3...` (262,596 bytes),
`budgets-report.txt` `04c2e479...` (78,722 bytes), `persona_STOP_DESIGN.diff` `83682a9a` (1,675 bytes), `poses_brain.diff`
`1c6a0dbc`, `expressions.diff` `c10f744c`, sim archive `28071542...` (3,253,730 bytes), cad list 155 lines, sim list 97 lines,
official `design/spec.json` `3310815d...`; after step 1, labelled spec `7c9fa276...` and MASTER_SPEC `7dde1882...`. The old
values left in the guides (`649aa199`, `ec7122af`, `31e37215`, `64161fb8`, `42d53677`, 1370) are each marked as history ("the
run above used", "was", "before", "with the earlier"). One exception, outside the guides: B401.

### 2. The landing guide followed on a fresh copy

`tar` of the official `robot/` at 22:49:56 UTC without `__pycache__`, `.pytest_cache` and `persona/evals/heldout_r9`; every step of
`LANDING.md` with the commands of the guide each step names, unchanged except the scratch paths (`B`, `W`, and the `/tmp` files of
`cad/REGENERATE.md` section 4 and `sim/REGENERATE.md` section 0 item 3, put in the private folder). Nothing taken from an earlier
engineer's logs. Logs: `logs/stageA.log` (steps 0 to 3), `stageB.log` (4, 5), `stageC.log` and `step6_run_all.log` (6),
`stageD.log` (7 to 13).

| Step | Result (time UTC) |
|---|---|
| 0 base checks (22:50) | design: the six named `FAILED` lines plus 24 cache lines; sim: 4 cache lines; cad, drawings: nothing; docs: exit 0; protocol, firmware, brain, integration: nothing; persona: the two named round 4 files |
| 1 design (22:50) | "229807 bytes, 129 steps logged"; grep nothing; "RESULT: PASS (no failures; 5 warnings listed above)", **583 PASS, 5 WARN, 0 FAIL** (counted in the report); spec `7c9fa276...`; MASTER_SPEC `7dde1882...`; `budgets.py` `161860a3...`, report `04c2e479...` |
| 2 protocol | 13 files; 379 vectors; `9dc2e59b...`, `75e0e796...`; three checks up to date; selftest ok; **334 passed** |
| 3 firmware (22:50 to 22:56) | 36 files; build ok (`RISHA_SANITIZE:BOOL=ON`); **ctest 187 of 187** (41.9 s); host smoke passed; **93 of 93 scenario runs** |
| 4 brain (22:56 to 23:05) | 2, 3, 51 files; STOP_DESIGN patched; 13 expressions, matches; pytest **1 failed, 1376 passed** (529.98 s): the only failure is the named `test_round4_fixes4.py::test_r1_r2_...` (5.104 ms against 5 ms); `doc_counts` STALE (3 lines), exit 1, as the guide says; run alone 5 times: **4 of 5 passed**; quickstart "stood, glided, refused to drive in tall, sat" |
| 5 persona | 18 files (`cp` line skipped: official tree); nothing left over; 13 expressions, matches; RESULT: PASS three times; **99 passed** |
| 6 integration (23:07 to 23:37) | 20 files; collision_free "matches the gap map"; `run_all.sh` **ALL PASSED**: build, ctest 187, host smoke, quickstart, 31 of 31 protocol scenario runs, protocol 334, persona 99, brain **1377 passed** (525.40 s) and its count step, integration 72 and 72, collision_free, cross-package 18 pass 0 warnings 0 failed, **differential 82 of 82 agree**, brain lost max **990.4 ms** standing, **975.1 ms** arcs and spins, **1,284.8 ms** tall; paid step skipped |
| 7 cad (23:40) | base nothing; 17 files; `a04a64df`, `39986533`, `def862e1`; comparison block: `diff -rq` exit 0 against `install-body` and `install-body-check`, `cmp` exit 0 each; 155 paths, both `tar` exit 0, **155 of 155 OK**; "32 pass, 1 findings (WARN), 0 fail". Not rebuilt |
| 8 drawings | 8 files; revision "C"; `484d095f`, `44d63d26`; `NODE_PATH` line; make_all exit 0, "gen_views: 67 parts", 15 pages, 15 sheets; **155 passed, 0 failed, 0 warnings**, width "spec 204, CAD 204.4" |
| 9 sim apply | revision B sweep `0027e16f...` (equal to the bundle's copy); 18 files |
| 10 sim results | comparison with `-x MUJOCO_LOG.TXT` exit 0 (without it exit 1 on that file alone), `cmp` exit 0; archive `28071542...`; **97 of 97 OK**; "spec stamp: 0 of 52 ..."; 214 / 32 / 25 / 1, "1 listed with a proposal, 0 unlisted"; **52 passed, 2 xfailed**; `SIM_REPORT.md` `214767d5...` before and after make_report; 0 "No explanation written yet". The sweep was not re-run |
| 11 docs (23:41) | base exit 0; 23 "checking file" lines; apply exit 0; no `.rej` or `.orig`; "USD 1376.84 == spec 1376.84: OK"; `bom.py --check` exit 0; 19 risks; **`check_docs.py` RESULT: PASS** (1,026 FAIL 0 / 232 / 74 / 38, 0 mismatches); **`test_check_docs.py` 68 passed** (47.58 s) |
| 12 final | budgets PASS; founder page `--check` exit 0 ("0 figures not found in spec.json", "page equals a rebuild from spec.json byte for byte"); drawings 155 passed; check_docs PASS; `run_all.sh` as step 6 |
| 13 finish (23:41:53) | budgets PASS; the four backups removed; no `.rej` or `.orig` |

Step 14 (paid) skipped. Nowhere did the guide leave me guessing, and nothing came out different from what it says.

### 3. M701 and B301 on my landed tree (`logs/stageE.log`)

- With `docs.diff` `3cff3594...`: `check_docs.py` RESULT: PASS.
- STATUS.md's brain line put back to 1370 once: `check_docs.py` exit 1, measured 74 with 1 mismatch, the one FAIL line "STATUS.md:
  'revision C, 1370 tests passed': brain test count (brain/VERIFICATION.md) is 1377 in the result files"; `test_check_docs.py` 2
  failed, 66 passed (`test_clean_copy_passes`, `test_planted_error_fails[D7 brain test count]`). Restored: PASS.
- The previous bundle `31e37215...`, rebuilt by reversing `docs/logs/close5_seal_docs_change_vs_31e37215.diff` on today's
  `docs.diff` (sha256 exactly `31e37215df38...`, 339,188 bytes), applied instead of the current one on the same landed tree:
  `check_docs.py` FAIL on exactly the line `LANDING.md` step 11 names (the brain count, 1370 against 1377). Then back to
  `3cff3594`: `docs/` equal to a copy taken before (`diff -r` exit 0), PASS. (I did not rebuild `64161fb8`.)
- B301: `docs/REGENERATE.md` section 3 now names design `2f0bc504...` and the eight other current hashes; all true. Closed.

### 4. The seal changed texts only

- The nine other diff files are byte for byte the ones proved before the seal: their sha256 equal the hashes above, the table of
  the close5-recheck2-body section (design `2f0bc504`) and the close5-recheck2-mind progress file (brain `3b852c28`, persona
  `230713a8`, integration `19277d19`, checked there at 21:31 UTC); every one was last written before the seal began (brain and
  persona 21:29, design 19:21, the rest earlier; the seal began 21:48).
- The documents bundle: today's `docs.diff` and the rebuilt `31e37215` differ in 4 lines only (`logs/item4_docs_bundle_vs_31e37215.diff`):
  the date stamps of the `STATUS.md` and `test_check_docs.py` headers, STATUS.md's brain line (1370 to 1377) and the D7 tuple of
  the test (1370 / 1359 to 1377 / 1370). The change log equals `diff` of the two files byte for byte.

### 5. Nothing official changed

The ten base lists checked against the official tree now (`logs/item5_official_base_checks.log`): design prints the six lines
`design/REGENERATE.md` names; persona the two named round 4 files; cad, drawings, sim, docs, firmware, brain, integration
nothing; the protocol list unfiltered also lists `design/rev-c` files and cache files, which `LANDING-MIND.md` step 0 filters
out (filtered: nothing). No file in an official package folder is newer than the start of my copy (`find -newer`).

### 6. Test hygiene of the documents checker

Across the seal `check_docs.py` is byte for byte unchanged, and `test_check_docs.py` changed only in its D7 tuple (section 4): no
test removed, skipped or weakened (5 test functions, 0 skip or xfail marks, 68 passed). My own planted errors on STATUS.md, one
at a time, each caught with the line named and exit 1: firmware "188 of 188" (FAIL, "is 187"), design "582 checks passed" (FAIL,
"is 583"), protocol "335 tests passed" (FAIL, "is 334"), differential "81 of 82" (FAIL, "is 82"). Restored: STATUS.md equal to
the saved copy, PASS.

### Deferred items

M601, B202, B203, B206 stay deferred as written; nothing in this re-check touches them.

### New findings

| # | Severity | Finding | Fix |
|---|---|---|---|
| B401 | nit | `apply/docs/REPORT.md`, "For the founder", line 5: the newest "Update" line still says the status page follows the design count with "`docs.diff` `31e37215...`" and points to "the last section ... (close5-fix-body lane)"; the seal's section (line 281) is now the last and the bundle is `3cff3594...`. The seal section itself is right, and no guide step reads this line. | Add an "Update (seal)" line on top naming `3cff3594...` and 1,377 brain tests, the next time that report is edited. |

Nothing was deleted, skipped, loosened or marked as expected to fail. The spec is `9c21c9eb...` throughout. My fresh copy and
build folders are deleted (532 KB of scripts and logs kept); no process is left running.

## Prepared outputs kept in the repository

2026-12-17, 23:49 to 23:58 UTC (keep-outputs lane; after the seal re-check above). The open-items page's check found that
the "about 50 minutes" landing reads two sets of prepared outputs from temporary folders only. The lead decided to keep both
in the repository. Private copy, scripts and logs: `scratchpad/revc/keep-outputs`. Spec `9c21c9eb...` before and after. No
official package file, no `<package>.diff`, no `base.sha256` and no hash list was written. No paid model; nothing on hardware.

### For the founder

- **Done.** The 155 finished 3D model files and the 97-file simulation results archive are now kept in this folder as two
  archives (7,895,456 and 3,253,730 bytes). A landing no longer depends on temporary folders for them; `PREPARED-OUTPUTS.md`
  gives the commands to use when those folders are gone.
- **Proved** on a fresh copy of the official files with the temporary folders' names pointed at paths that do not exist:
  every result steps 7 to 10 promise came out (below).
- **What stays:** whether a 3D model rebuild gives byte-identical files is still untested; and the guide's comparisons of the
  code with the private trees cannot run once those trees are gone (what they added and how it is covered: `PREPARED-OUTPUTS.md`,
  "What the fallback cannot do"). The Python environment with CadQuery and MuJoCo is also in a temporary folder (a tool, not an
  output). Cost: USD 0, about 2 minutes of computer time.

### What was done

| Item | Result |
|---|---|
| 3D model archive `cad/cad-outputs-revC.tar.gz` | from `scratchpad/revc/install-body/robot`, the 155 paths of `cad/logs/cad_generated.sha256` (155 of 155 OK there first); sorted names, fixed date, owner and group 0, `gzip -n`; built twice: byte-identical (`cmp` exit 0); sha256 `8a45a1ba2b3ead4d52e0803496c251fc6939ebc65b0b178cc42192a7613fe183`, 7,895,456 bytes; 155 entries, no folder entries; unpacked into an empty folder: **155 of 155 OK**, 155 files, 24,375,193 bytes |
| Simulation archive `sim/sim-outputs-revC-close5.tar.gz` | copied from `scratchpad/revc/close5-body`; `cmp` exit 0; sha256 `2807154223509a8f87d3d32ef74887e4543742b4c211869ff31a8552b7c9effc`, 3,253,730 bytes; 97 entries; unpacked: **97 of 97 OK** |
| Guides | pointer lines only: `LANDING.md` "Before you start", step 7, step 10 (added lines) and the one sentence of step 10 that said the outputs exist only in the scratch area (corrected); `cad/REGENERATE.md` section 4 and `sim/REGENERATE.md` section 4 archive list (one added line each). `diff` against the copies taken before shows nothing else |

### The proof (`cad/logs/keep_outputs_proof.sh`, `.log`; 23:52 to 23:54 UTC)

Fresh copy: `tar` of the official `robot/` at 23:51 UTC without `__pycache__`, `.pytest_cache` and `persona/evals/heldout_r9`.
`IB`, `R` and `A` set to paths that do not exist (`ls` exit 2 before and after). Steps 0 (design, cad, drawings, sim lines),
1, 7, 8, 9 and 10 with the guides' commands, the fallback of `PREPARED-OUTPUTS.md` in place of the scratch paths.

| Step | Result |
|---|---|
| 0 | design: the six named `FAILED` lines (cache lines filtered); cad, drawings: nothing; sim: 4 cache lines |
| 1 | "229807 bytes, 129 steps logged"; "RESULT: PASS (no failures; 5 warnings listed above)", 583 `[PASS]` lines in the report, 0 `[FAIL]`; spec `7c9fa276...` |
| 7 | 17 files; `a04a64df`, `39986533`, `def862e1`; archive `8a45a1ba...`, 155 entries; extra-files check prints nothing (and prints a planted file); `tar -xzmf` exit 0; hash list **155 of 155 OK**; "32 pass, 1 findings (WARN), 0 fail" |
| 8 | 8 files; revision "C"; `484d095f`, `44d63d26`; make_all exit 0, "gen_views: 67 parts", 15 pages, 15 sheets; **155 passed, 0 failed, 0 warnings**, width "spec 204, CAD 204.4" |
| 9 | revision B sweep `0027e16f...`; 18 files |
| 10 | extra-files check prints nothing; archive `28071542...`; **97 of 97 OK**; "spec stamp: 0 of 52 results run with other spec values or unstamped"; **52 passed, 2 xfailed**; 0 "No explanation written yet"; `SIM_REPORT.md` rewritten byte for byte (`214767d5...`) |

Part 2 of the same log, run afterwards while the private trees still exist (read only): the guide's own comparisons of steps 7
and 10 on the landed copy exit 0 against `install-body`, `install-body-check` and `close5-body` (`cmp` of the spec exit 0 each);
the landed `cad/out/` equals the body lane's (without `_tmp`), and the landed `sim/` equals the close5-body tree with its outputs.

### Nothing else moved

The ten bundles measured after this work (sha256 first 8 / files / bytes): design `2f0bc504` / 8 / 773,108; protocol `8ba071ea` /
13 / 339,546; firmware `48755390` / 36 / 321,412; brain `3b852c28` / 51 / 450,043; persona `230713a8` / 18 / 70,231; integration
`19277d19` / 20 / 301,872; cad `6d6cf242` / 17 / 134,653; drawings `b3e7bc70` / 8 / 33,171; sim `29b6bdd0` / 18 / 284,317; docs
`3cff3594` / 23 / 339,188. A sha256 list of every file under `design/rev-c/`, taken before this work and after it, differs only
in the files named in this section, `OPEN-ITEMS.md`, `OPEN-ITEMS-ledger.tsv` and the progress file; every `base.sha256` and
every hash list is unchanged.

## Re-check of the kept outputs

2026-12-17 23:59 to 2026-12-18 00:10 UTC (keep-check lane, independent; I wrote none of the kept outputs, the fallback or the
page updates). Private folder, scripts and logs: `scratchpad/revc/keep-check` (`scripts/fallback_run.sh`, `logs/`). Spec
`9c21c9eb...` before and after. In the repository I wrote only this section and `design/rev-c/PROGRESS-keep-check.md`. No
paid model; nothing ran on hardware.

### For the founder

- **Verdict: ready after small text fixes (K01 to K03).** The two archives are complete and clean, and the backup commands
  work with only the repository: every promised result came out, and nothing was read from the temporary folders.
- **What to correct:** one statement on the founder page and in `PREPARED-OUTPUTS.md` ("a 3D model rebuild giving identical
  files was never tested": the first body checker's rebuild exists and differs in 101 of 155 files, K01); one pointer line in
  `LANDING.md` step 10 that can be read too narrowly (K03). One tool is still only in a temporary folder: the Python with
  CadQuery and MuJoCo (1.8 GB); the repository has no list of its package versions (K02).
- **Cost:** USD 0, about 1 minute of computer time for the run (load under 0.7).

### 1. The archives (`logs/step1_cad.log`, `logs/step1_sim.log`)

| Archive | Result |
|---|---|
| `cad/cad-outputs-revC.tar.gz` | sha256 `8a45a1ba...`, 7,895,456 bytes; 155 entries, all regular files (0 folder or link entries), owner 0/0, date 2026-12-16 00:00, gzip without time stamp; names equal the 155 paths of `cad/logs/cad_generated.sha256` (no extra, none missing); unpacked into an empty folder: **155 of 155 OK**, 155 files, 24,375,193 bytes; each of the 155 files `cmp`-equal to the same path in `scratchpad/revc/install-body/robot`. Built again by me from that tree (GNU format, `gzip -n -9`, sorted list, fixed date): the same sha256 `8a45a1ba...` |
| `sim/sim-outputs-revC-close5.tar.gz` | sha256 `28071542...`, 3,253,730 bytes, `cmp` exit 0 with `scratchpad/revc/close5-body/sim-outputs-revC-close5.tar.gz`; 97 entries, all regular files; names equal `sim/logs/sim_generated.sha256`; unpacked: **97 of 97 OK** |
| Both | no `__pycache__`, `.pytest_cache`, `_tmp`, `MUJOCO_LOG.TXT` or `heldout_r9` name; no `/tmp/claude`, `scratchpad`, `/home/user` or `/root` path in any file; no e-mail address; the STEP headers carry only the CAD kernel's placeholder "Author" |

### 2. The fallback with only the repository (`scripts/fallback_run.sh`, `logs/fallback_run.log`)

Fresh `tar` copy of the official `robot/` at 00:00 UTC without `__pycache__`, `.pytest_cache` and `persona/evals/heldout_r9`
(155 MB; deleted afterwards). `IB`, `R` and `A` set to paths that do not exist (`ls` exit 2 before and after); `HOME` an empty
folder. Step 0 (all ten), step 1, then steps 7 to 10 with the commands of `PREPARED-OUTPUTS.md` copied verbatim. The whole
script ran under `strace -f` (file and exec calls).

| Step | Result |
|---|---|
| 0 | design: the six named `FAILED` lines plus 24 cache lines; cad, drawings: nothing; sim: 4 cache lines; docs exit 0; protocol, firmware, brain, integration exit 0; persona: the two named round 4 files |
| 1 | "229807 bytes, 129 steps logged"; grep nothing; budgets "RESULT: PASS (no failures; 5 warnings listed above)", 583 `[PASS]`, 0 `[FAIL]`; spec `7c9fa276...`, MASTER_SPEC `7dde1882...`, `budgets.py` `161860a3...` |
| 7 | base nothing; 17 and 17 files; no `.rej`/`.orig`; `a04a64df`, `39986533`, `def862e1`; archive `8a45a1ba...`, 155; extra-files `comm` line printed nothing; `tar -xzmf` exit 0; **155 of 155 OK**; "32 pass, 1 findings (WARN), 0 fail"; no file in `cad/out/` outside the hash list |
| 8 | 8 and 8 files; revision "C"; `484d095f`, `44d63d26`; `make_all.py` exit 0, "gen_views: 67 parts", 15 pages, 15 sheets; `check.py -v` exit 0, **155 passed, 0 failed, 0 warnings**, "spec 204, CAD 204.4" |
| 9 | revision B sweep `0027e16f...`; 18 and 18 files; no `.rej`/`.orig` |
| 10 | extra-files `comm` line printed nothing; archive `28071542...`; tar exit 0; **97 of 97 OK**; "spec stamp: 0 of 52 results run with other spec values or unstamped"; **52 passed, 2 xfailed**; `SIM_REPORT.md` unchanged (`cmp` exit 0, `214767d5...`) |

**Reads of the temporary folders:** the `strace` record holds 0 calls under `scratchpad/revc/install-body`,
`scratchpad/revc/close5-body` or `scratchpad/revc/install-body-check` (`logs/strace_scratch.txt`). The only other scratch
paths touched were the Python environment `scratchpad/cadenv` and failed look-ups of config files in the parent folders of my copy.

**Where the tools come from:** plain `python3` (system, step 1); Py-cad / Py-sim = `scratchpad/cadenv`, a 1.8 GB virtual
environment on `/usr/local/bin/python3.13` (cadquery 2.8.0, mujoco 4.0.1, trimesh 5.2.2, manifold3d 3.5.5, matplotlib
3.11.2): **temporary folder** (K02); Node `/opt/node22`, Playwright `/opt/node-tools/node_modules`, Chromium `/opt/pw-browsers`
(found through the machine's `PLAYWRIGHT_BROWSERS_PATH`, which no guide names, K05). A landing team with only the
repository must install the Python packages itself; nothing in the repository pins their versions.

### 3. What the fallback cannot do (`logs/step3_record.log`)

I re-ran the guide's own comparisons on my landed copy, read only, while the trees still exist: `cad` vs `install-body` and vs
`install-body-check` exit 0; spec `cmp` exit 0 against both and `close5-body`; `cad/out` vs `install-body` exit 0; `sim` text
tree and whole `sim/` vs `close5-body` exit 0. The page's account is right: the comparisons checked the code text and the spec,
never the outputs; base check + `patch` exit 0 + the three hashes + the new `comm` lines pin the same patched text; the spec is
pinned by `7c9fa276...`. Two points are not exact:
- the page says a byte-identical rebuild "has never been tested". It has in effect: `scratchpad/revc/install-body-check`
  holds the first body checker's clean rebuild (2026-12-16), and against `cad/logs/cad_generated.sha256` it fails 101 of 155
  files (all 91 `out/step/` files, 9 other `out/` files, `CHECK_REPORT.md`); the differences I read are time stamps and run
  times (`check-report.json` equal apart from timing lines). So a rebuild gives the same figures but other bytes, and the
  hash list would not pass after one (K01);
- the remaining-risk paragraph names only the 3D model. For the simulation the stamps cover the spec values only
  (`sim/simlib.py` `STAMP_PATHS`), not the simulation code, so its results' tie to the code also rests on the records (K04).

### 4. Nothing else changed (`logs/step4_bundles.log`)

Ten bundles (sha256 first 8 / files / bytes): design `2f0bc504` / 8 / 773,108; protocol `8ba071ea` / 13 / 339,546; firmware
`48755390` / 36 / 321,412; brain `3b852c28` / 51 / 450,043; persona `230713a8` / 18 / 70,231; integration `19277d19` / 20 /
301,872; cad `6d6cf242` / 17 / 134,653; drawings `b3e7bc70` / 8 / 33,171; sim `29b6bdd0` / 18 / 284,317; docs `3cff3594` / 23 /
339,188: all as stated. 16 `.sha256` files; no `.diff` or `.sha256` file written after 22:43 UTC. Against the engineer's list of
`design/rev-c/` taken at 23:49 UTC: 6 files changed (the five named texts and its progress file) and 7 added (the seven named,
plus this lane's progress file). `diff` against `keep-before`: `LANDING.md` 4 lines added and the two-line sentence of step 10
corrected, `cad/REGENERATE.md` and `sim/REGENERATE.md` one added line each, `CHECK-MIND.md` unchanged; every added line is true
(K03 aside). Step 0 on the fresh copy printed exactly what the guide says (section 2).

### 5. The founder page (`OPEN-ITEMS.md`, 257 lines, `7596d1de...`)

- Seal re-check: verdict "ready", 22:48 to 23:50 UTC, M701 and B301 closed, texts only, B401: all as `CHECK-BODY.md` lines
  816 to 930 and `CHECK-MIND.md` "M701 after the seal" say. No "had not finished", "now running" or "still running" is left.
  "Nothing has run on a robot" is stated; no sentence reads as a result on a real robot.
- Counts, re-counted from `OPEN-ITEMS-ledger.tsv` and by re-running `build_ledger.py` (its ledger equals the repository file
  byte for byte): 119 rows, 68 fixed-confirmed, 1 fixed-unconfirmed, 21 accepted, 23 deferred, 6 none; 61 findings (35 M,
  23 B, 3 G): 54 / 1 / 6; 304 labels, 0 unsorted. All equal the page.
- "Landing time": true to what I saw in sections 1 to 3, except item (1), which repeats K01.
- L09: all five misses of the `LANDING.md` table named, figures right. L10: right; APPLY.md line 92 is in section 1, 324 in
  "12. Finish", 349 in "To change revision C later" (from line 330), so the page follows the source rather than the checker.
  L11: "at least 7 days, not for good" (CHECK-MIND line 1546). L12: no lettered section left; the ledger is in the
  repository; the script is still only in the scratch area (K06). L13 (a): true (`apply/brain/REPORT.md` line 221);
  (b): 2 + 5 + 14 = 21 (`persona/REPORT.md` line 141).

### Findings

| # | Severity | Finding | Fix |
|---|---|---|---|
| K01 | minor | "Whether a 3D model rebuild gives identical files has never been tested" (`PREPARED-OUTPUTS.md` "The remaining risk"; `OPEN-ITEMS.md` "Landing time" (1) and "Not run"). The first body checker's clean rebuild fails the hash list in 101 of 155 files (time stamps, run times; same figures) | Say: a rebuild gives the same figures but different bytes in 101 of 155 files, so after a rebuild the hash list must be re-made; compare figures |
| K02 | minor | Py-cad / Py-sim exists only as `scratchpad/cadenv` (1.8 GB); the repository names it but pins no versions and gives no install line | Add a package list with versions (cadquery 2.8.0, mujoco 4.0.1, trimesh 5.2.2, manifold3d 3.5.5, ...) and one install command next to `PREPARED-OUTPUTS.md`; untested install, about 1.8 GB |
| K03 | minor | `LANDING.md` step 10 pointer: the fallback replaces "the `R=`, `A=`, `diff -rq` and `cmp` lines", but the guide's next block uses `$A` (`sha256sum $A`, `tar xzf $A`); read literally, `$A` is then unset or points at the missing archive | Say "instead of those lines and the block after them (the fallback holds that block with `$SA`)"; same words in `PREPARED-OUTPUTS.md` step 10 |
| K04 | nit | "The remaining risk" names only the 3D model; the simulation results' tie to the simulation code also rests on records (stamps cover spec values only) | One sentence |
| K05 | nit | Chromium for the drawings comes from `/opt/pw-browsers` via the machine's `PLAYWRIGHT_BROWSERS_PATH`; no guide names it | Name it beside `NODE_PATH` |
| K06 | nit | `build_ledger.py` uses its one folder argument both for `apply/` paths and for the two check reports: with `design/rev-c` it writes the ledger and then stops on a missing file; it is still kept only in the scratch area | Two arguments, and a copy beside the ledger |
| K07 | nit | After this re-check, the page's "not yet re-checked by someone else" (line 27, "Landing time" (4)) and the ledger row LANDING-SHORTCUT are out of date | Next edit: fixed-confirmed (69 / 0) |

## Response to the re-check of the kept outputs

2026-12-18, 00:07 to 00:17 UTC (keep-outputs lane, fix round; the engineer of "Prepared outputs kept in the
repository"). Every finding was checked against its source first. Private folder, scripts and logs:
`scratchpad/revc/keep-outputs/fix` (`scripts/fix_proof.sh`, `logs/`, `ledger/`). Spec `9c21c9eb...` before and after.
In the repository I wrote only `PREPARED-OUTPUTS.md`, pointer lines in `LANDING.md`, `cad/REGENERATE.md` and
`sim/REGENERATE.md`, `OPEN-ITEMS.md`, `OPEN-ITEMS-ledger.tsv`, this section and the progress file. The two archives, every
`<package>.diff`, every `base.sha256` and every hash list are unchanged. No paid model; nothing ran on hardware.

### For the founder

- **All seven points are answered.** K01 to K05 and K07 are corrected in the texts. K06 is fixed in the script; its copy
  into the repository was not made, because that file is not on this round's list of files to write (the lead decides).
- **New for a landing team:** the exact list of the 60 Python packages the 3D model and simulation steps need, with
  the install lines (about 501 MB download, 1.8 GB of disk; about 40 seconds at 100 Mbit/s, about 7 minutes at
  10 Mbit/s). The install was tested on this machine, and the whole landing proof of steps 7 to 10 ran again with the
  newly installed tools: every result came out.
- **One correction to the checker:** a 3D model rebuild differs not only in time stamps. In the three whole-robot
  model files the colour records at the end are also written in another order (same colours, same items). The
  figures are the same either way.
- **Cost:** USD 0, about 1 minute of computer time for the proof run plus about 10 seconds of installs.

### The findings, one by one

| # | Checked against the source | Fix |
|---|---|---|
| K01 | **Right, one detail added.** `sha256sum -c cad/logs/cad_generated.sha256` in `scratchpad/revc/install-body-check/robot`: 101 FAILED of 155 (`fix/logs/k01_ibc_vs_hashlist.txt`): 91 `out/step/`, the 3 assembly STEP files, 6 other `out/` files (`check-report.json`, `keepout-check-0/1/2.json`, `keepout-margin-0.json`, `margin-check.json`), `CHECK_REPORT.md`. Line by line against `install-body` (`fix/logs/k01_byfile.txt`): in 98 files only time-stamp or run-time lines differ (STEP `FILE_NAME` date, "Run time 42 s"/"60 s", "file written", `"seconds"`). In `risha_glide_sit.step`, `risha_glide_stand_tall.step` and `risha_wade_ready.step` also 1,094, 1,121 and 1,073 lines of colour records in the last 1.0 to 1.3 % of the file are in another order; same line count, the same 130 `STYLED_ITEM`s, the same colours, every line before them the same (`fix/logs/k01_assemblies.txt`). So "time stamps" alone is not exact | `PREPARED-OUTPUTS.md` "The remaining risk" rewritten (101 of 155, the two kinds of difference, make the hash list again after a rebuild, compare figures); `OPEN-ITEMS.md` "Landing time" (1) and "Not run" item; one pointer line after `cad/REGENERATE.md` section 3's "(not tested)" sentence; ledger row CAD-REPRO note |
| K02 | **Right.** `scratchpad/cadenv`: 1.8 GB, `pyvenv.cfg` home `/usr/local/bin`, CPython 3.13.18, made with `uv` 0.11.32; no `requirements` file and no version list in `cad/`, `sim/`, `drawings/` or the guides | Pinned list (`uv pip freeze`, 60 packages, `fix/logs/k02_cadenv_freeze.txt`) and the install lines in `PREPARED-OUTPUTS.md` "Tools a landing team must install", with the tool table (EGL library, Node 22, Playwright 1.63.0, Chromium). Download size from the package index for the 60 wheels (Python 3.13, 64-bit Linux): 500,711,079 bytes (`fix/logs/k02_wheel_sizes.txt`). The block run as written with an empty test `HOME` and this machine's package cache: exit 0, "Installed 60 packages", import line "2.8.0 4.0.1 5.2.2", 6 s, `uv pip freeze` equal to the list (`fix/logs/k02_install_block.log`). Pointer lines: `LANDING.md` "Before you start", top of `cad/REGENERATE.md` and `sim/REGENERATE.md`. No tool copied into the repository. Ledger row PY-TOOLSET (deferred: the internet download is not tested) |
| K03 | **Right.** `LANDING.md` line 178 (now 181) named only the `R=`, `A=`, `diff -rq` and `cmp` lines; the next block (lines 186 to 196 now) uses `$A` twice (lines 187 and 189) | The pointer line now says "and instead of the block after them, which uses `$A`: the fallback holds that block with `$SA`"; `PREPARED-OUTPUTS.md` step 10 lead-in says the same. No command changed |
| K04 | **Right.** Patched `sim/simlib.py` (bundle result, `scratchpad/revc/close5-body/robot/sim/simlib.py` lines 34 to 45): `STAMP_PATHS` lists spec paths only; no code hash in a stamp | One sentence added to "The remaining risk" and to `OPEN-ITEMS.md` "Landing time" (1) |
| K05 | **Right.** The machine has `PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers`; my proof run opened 29 paths under `/opt/pw-browsers` (`fix/logs/fix_proof.strace.gz`) | Named in a pointer line after the `NODE_PATH` block of `LANDING.md` step 8 and in the tool table of `PREPARED-OUTPUTS.md`; the re-run proof sets it explicitly |
| K06 | **Partly right.** The script's usage line says `<apply dir> <out dir>`; run that way it ran fully (exit 0, ledger equal to the repository file; today it left 12 labels unsorted, the K and L labels of the re-check section, now sorted). Given `design/rev-c`, it wrote `ledger.tsv` and then stopped with `FileNotFoundError`, as the checker says | `fix/ledger/build_ledger.py` (sha256 in the progress file): takes `design/rev-c` or its `apply/`, checks that both reports exist before writing anything (a wrong folder: clear message, exit 1, nothing written); both forms give the same ledger. Copy into the repository **not made**: not on this round's list of files (lead to decide). `OPEN-ITEMS.md` names the new path |
| K07 | **Right.** `OPEN-ITEMS.md` line 27 and "Landing time" (4); ledger row LANDING-SHORTCUT `fixed-unconfirmed` | Row LANDING-SHORTCUT is `fixed-confirmed` (recorded in "Re-check of the kept outputs"); the page's lines rewritten. The counts are **69 fixed-confirmed and 7 fixed-unconfirmed**, not 0: K01 to K07 are now findings in the ledger and are not yet re-checked |

### The proof, re-run with the new tools (`fix/scripts/fix_proof.sh`, `fix/logs/fix_proof.log`; 00:10:54 to 00:11:46 UTC)

Part 1 of `cad/logs/keep_outputs_proof.sh`, unchanged except for two lines: the Python first on `PATH` is a new
environment made from the pinned list (not `scratchpad/cadenv`), and `PLAYWRIGHT_BROWSERS_PATH` is set explicitly. Fresh
`tar` copy of the official `robot/` at 00:10 UTC without `__pycache__`, `.pytest_cache` and `persona/evals/heldout_r9`
(155 MB, deleted afterwards); `IB`, `R` and `A` pointed at paths that do not exist (`ls` exit 2); the whole run under
`strace -f` (open and exec calls).

| Step | Result |
|---|---|
| 0 | design: the six named `FAILED` lines; cad, drawings: nothing; sim: 4 cache lines |
| 1 | "229807 bytes, 129 steps logged"; "RESULT: PASS (no failures; 5 warnings listed above)"; spec `7c9fa276...` |
| 7 | 17 and 17 files; `a04a64df`, `39986533`, `def862e1`; archive `8a45a1ba...`, 155 entries; extra-files line printed nothing (and the planted file); `tar -xzmf` exit 0; **155 of 155 OK**; "32 pass, 1 findings (WARN), 0 fail" |
| 8 | Python = the new environment; 8 and 8 files; `484d095f`, `44d63d26`; `make_all.py` exit 0, "gen_views: 67 parts"; `check.py -v` exit 0, **155 passed, 0 failed, 0 warnings**, "spec 204, CAD 204.4" |
| 9 | revision B sweep `0027e16f...`; 18 and 18 files |
| 10 | extra-files line printed nothing; archive `28071542...`; tar exit 0; **97 of 97 OK**; "spec stamp: 0 of 52 results run with other spec values or unstamped"; **52 passed, 2 xfailed**; `SIM_REPORT.md` rewritten byte for byte (`214767d5...`) |

Trace: 0 opens under `scratchpad/cadenv`; 0 under `scratchpad/revc/install-body`, `close5-body` or `install-body-check`;
4,123 under the new environment.

### The ledger and the page

`build_ledger.py` (fixed copy) run on the reports with this section: 127 rows (119 + K01 to K07 + PY-TOOLSET): 69
fixed-confirmed, 7 fixed-unconfirmed, 21 accepted, 24 deferred, 6 none; 68 findings (35 M, 23 B, 3 G, 7 K): 54
fixed-confirmed, 7 fixed-unconfirmed, 1 accepted, 6 deferred; every id-like label of both reports sorted, 0 unsorted
(the page check's L09 to L13, now named in this report, are sorted as that check's findings). LANDING.md line numbers in
the ledger moved by the 3 added lines (235, 279, 281, 283 to 238, 282, 284, 286). `OPEN-ITEMS.md` quotes these counts.

### Nothing else moved

Measured after this work (sha256 first 8 / files / bytes): design `2f0bc504` / 8 / 773,108; protocol `8ba071ea` / 13 /
339,546; firmware `48755390` / 36 / 321,412; brain `3b852c28` / 51 / 450,043; persona `230713a8` / 18 / 70,231;
integration `19277d19` / 20 / 301,872; cad `6d6cf242` / 17 / 134,653; drawings `b3e7bc70` / 8 / 33,171; sim `29b6bdd0` /
18 / 284,317; docs `3cff3594` / 23 / 339,188. Archives `8a45a1ba...` (7,895,456 bytes) and `28071542...` (3,253,730 bytes).
A sha256 list of every file under `design/rev-c/` (progress files aside), taken before this round and after it, differs
only in the seven files named above (six texts and the ledger); no file was added or removed.

## Re-check of the kept outputs, fix round

2026-12-18, 00:18 to 00:23 UTC (keep-check2 lane, independent; I wrote none of the fix round). Private folder,
scripts and logs: `scratchpad/revc/keep-check2` (`scripts/proof2.sh`, `scripts/install_block_from_page.sh`, `classify.py`,
`logs/`, `ledger/`). In the repository I wrote only this section and `design/rev-c/PROGRESS-keep-check2.md`. Spec
`9c21c9eb...` before and after. No paid model; nothing ran on hardware.

### For the founder

- **Verdict: ready.** All seven fixes K01 to K07 are made and are true. The backup plan for landing without the
  temporary folders worked again on a fresh copy, this time with Python tools I installed myself from the list on the
  page: every promised result came out, and the run read nothing from the temporary folders.
- **Nothing else moved.** The ten bundles, the two archives, the spec and every hash list are unchanged. The fix round
  changed 7 texts in `design/rev-c/apply` and no official file.
- **Left over, all small (K21 to K24):** one half-sentence about the 3D model files is slightly too strong; the page's
  counts now say "7 not yet re-checked" although this check has re-checked them; the lead still has to decide whether the
  ledger script gets a copy in the repository.
- **Cost:** USD 0; about 1 minute of computer time for the proof run and 8 seconds for the install.

### Each fix, checked

| # | Fixer says | What I ran or read | Closed? |
|---|---|---|---|
| K01 | rebuild differs in 101 of 155; 98 only time lines; 3 assembly STEP files also reorder colour records | `sha256sum -c cad/logs/cad_generated.sha256` in `install-body-check/robot`: **101 FAILED** (91 `out/step/`, 3 assemblies, 6 other `out/` files, `CHECK_REPORT.md`; `logs/ibc_vs_hashlist.txt`). Same check in `install-body/robot`: 0 failed. My line-by-line comparison (`classify.py`, `logs/classify.txt`): **98 files** differ only in `FILE_NAME` date, `"seconds"`, "Run time" or "file written" lines; the 3 assemblies differ from line 112,825 / 115,981 / 88,797 on (last 1.02 / 1.00 / 1.32 % of lines), same line counts, **130 `STYLED_ITEM`s** each side, same `COLOUR_RGB` set. Position-by-position, 1,095 / 1,122 / 1,074 lines differ = the header date + 1,094 / 1,121 / 1,073, as the fixer says. Texts read: `PREPARED-OUTPUTS.md` "The remaining risk", `OPEN-ITEMS.md` "Landing time" (1) and "Not run", `cad/REGENERATE.md` line 85, ledger row CAD-REPRO | Yes (nit K21) |
| K02 | 60 pinned packages and install lines; tested from the package cache | The 60 lines on the page equal `uv pip freeze` of `scratchpad/cadenv` today. I copied the block out of the page and ran it as written with an empty test `HOME`: **exit 0, 8 s, "Installed 60 packages", "2.8.0 4.0.1 5.2.2"**, freeze of the new environment equal to the page list (`logs/install_block.log`). Download size: the 58 wheels of the size log sum to 500,114,330 bytes, plus the glfw x86-64 and tzdata lines = **500,711,079**, as quoted. Pointer lines read: `LANDING.md` line 70, top of `cad/REGENERATE.md` and `sim/REGENERATE.md` | Yes (nit K24) |
| K03 | pointer now also replaces the block after the comparison | `LANDING.md` line 181 says so; the block is lines 186 to 196 and uses `$A` on lines 187 and 189. `PREPARED-OUTPUTS.md` step 10 lead-in uses the same words | Yes |
| K04 | one sentence: stamps cover spec values, not code | `close5-body/robot/sim/simlib.py` lines 34 to 45 (`STAMP_PATHS`, spec paths only); `spec_stamp()` (line 101 on) hashes only those spec values. Sentence present in both texts | Yes |
| K05 | `PLAYWRIGHT_BROWSERS_PATH` named | `LANDING.md` line 155 and the tool table; the machine has `PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers`; my run opened 28 paths under `/opt/pw-browsers` | Yes |
| K06 | script fixed; repository copy not made | New script `c2f434ad...`: given `design/rev-c` exit 0, given `apply/` exit 0, both outputs **byte-identical to `OPEN-ITEMS-ledger.tsv`**; given `design/` exit 1 with a clear message, nothing written. Old script: `apply/` exit 0 with 12 unsorted labels; `design/rev-c` wrote `ledger.tsv`, then `FileNotFoundError`. So "partly right" is fair | Script: yes. Copy beside the ledger: lead's decision (K22) |
| K07 | LANDING-SHORTCUT confirmed; counts 69 / 7 | Re-count of `OPEN-ITEMS-ledger.tsv`: **127 rows: 69 fixed-confirmed, 7 fixed-unconfirmed, 21 accepted, 24 deferred, 6 none; 68 findings (35 M, 23 B, 3 G, 7 K): 54 / 7 / 1 / 6**, the same as `OPEN-ITEMS.md` lines 24 to 28 and "Its counts today". Line references of the ledger checked (`LANDING.md` 137, 175-176, 198-200, 238, 282, 284, 286; `CHECK-BODY.md` 1083 to 1091) | Yes (K23: now out of date again) |

### The fallback, run again with the new tools

Fresh `tar` copy of the official `robot/` (155 MB, no `__pycache__`, `.pytest_cache` or `persona/evals/heldout_r9`;
deleted afterwards). `IB`, `R` and `A` pointed at paths that do not exist. Python first on `PATH` = the environment made
by the page's install block, `NODE_PATH` and `PLAYWRIGHT_BROWSERS_PATH` as the guide says. Script `scripts/proof2.sh` is
the fixer's `fix_proof.sh` with my paths; all 19 command lines of the two fallbacks in `PREPARED-OUTPUTS.md` occur in it
word for word (checked by script). Whole run under `strace` (00:20:31 to 00:21:22 UTC; `logs/proof2.log`,
`logs/proof2.strace.gz`).

| Step | Result |
|---|---|
| 0 | design: the six expected `FAILED` lines; cad, drawings: nothing; sim: 4 `.pytest_cache` lines (caches left out of the copy) |
| 1 | "229807 bytes, 129 steps logged"; spec `7c9fa276...` |
| 7 | 17 and 17 files; `a04a64df`, `39986533`, `def862e1`; archive `8a45a1ba...`, 155 entries; extra-files line empty (and it caught a planted file); **155 of 155 OK**; "32 pass, 1 findings (WARN), 0 fail" |
| 8 | 8 and 8 files; `484d095f`, `44d63d26`; `make_all.py` exit 0, "gen_views: 67 parts"; `check.py` **155 passed, 0 failed, 0 warnings**, "spec 204, CAD 204.4" |
| 9 | revision B sweep `0027e16f...`; 18 and 18 files |
| 10 | archive `28071542...`; **97 of 97 OK**; "spec stamp: 0 of 52"; **52 passed, 2 xfailed**; `SIM_REPORT.md` rewritten byte for byte (`214767d5...`) |

Trace: 0 opens under `scratchpad/cadenv`, `revc/install-body`, `revc/close5-body`, `revc/install-body-check` or
`revc/keep-outputs`; 3,697 under the new environment.

### Nothing else moved

Ten bundles (sha256 first 8 / `diff` headers / bytes): design `2f0bc504` / 8 / 773,108; protocol `8ba071ea` / 13 /
339,546; firmware `48755390` / 36 / 321,412; brain `3b852c28` / 51 / 450,043; persona `230713a8` / 18 / 70,231;
integration `19277d19` / 20 / 301,872; cad `6d6cf242` / 17 / 134,653; drawings `b3e7bc70` / 8 / 33,171; sim `29b6bdd0` /
18 / 284,317; docs `3cff3594` / 23 / 339,188. Spec `9c21c9eb`. The fixer's before-list of every file under
`design/rev-c/` checked again: only the 7 named texts differ, none added or removed. No hash list in `design/rev-c` lists
any of the 7 texts. No file in an official package folder is newer than 2026-12-17 23:45 UTC.

### New findings

| # | Severity | Finding | Fix |
|---|---|---|---|
| K21 | nit | `PREPARED-OUTPUTS.md` "The remaining risk" and the response table (K01) say that in the 3 assembly STEP files "every line before" the colour records "is the same". Line 4, the `FILE_NAME` date, also differs (e.g. `2026-12-16T00:21:56` against `07:11:21`); the meaning (only time stamps and colour order) is right | At the next edit: "every line before them is the same apart from the header date" |
| K22 | nit | K06 is half done: the script is fixed, but the checker's second half (a copy beside `OPEN-ITEMS-ledger.tsv`) was not made. The fixer's own summary calls K06 "accepted-with-reason", while the ledger, `OPEN-ITEMS.md` and the response section call it fixed | Lead decides on the copy; then use one end state for K06 everywhere |
| K23 | nit | After this check, `OPEN-ITEMS.md` (lines 24 to 33, "Landing time" (4), "Its counts today") and ledger rows K01 to K07 still say "fixed but not yet re-checked". `build_ledger.py` does not know K21 to K24, so a re-run will list them as unsorted | At the next edit: K01 to K07 fixed-confirmed (counts become 76 fixed-confirmed, 0 fixed-unconfirmed before K21 to K24 are added) and teach the script the new labels |
| K24 | nit | The quoted download size 500,711,079 bytes is not in the size log: `k02_wheel_sizes.txt` ends with "TOTAL_BYTES 500114330 packages_with_wheel 58"; the figure is that plus the glfw x86-64 and tzdata lines (my sum agrees) | Add a 60-wheel total line to the log, or say how the figure was summed |

**Verdict: ready.** K01 to K07 are closed and true; the fix broke nothing; K21 to K24 are wording and bookkeeping only.
Not tested, as the fixer says: a download from the internet and an install on another machine.

## Lead's closing edits (2026-12-18)

The second check of the kept outputs ended on "ready" and left four nits, K21 to K24, all wording and bookkeeping.
The lead closed them by hand on 2026-12-18. These are text edits only: no `<package>.diff`, no `base.sha256`, no hash
list and no archive changed, and the candidate spec is unchanged (`9c21c9eb...`). Nobody else has re-checked these
four edits; the ledger records them as fixed, not re-checked.

| # | What was done |
|---|---|
| K21 | `PREPARED-OUTPUTS.md` "The remaining risk" now says "every line before them is the same apart from the header's date (line 4)". The K01 row of the response table above is a record of that round and is left as written. |
| K22 | The lead decided: the script that builds the ledger is now kept beside it, as `OPEN-ITEMS-build_ledger.py` (run: `python3 -I OPEN-ITEMS-build_ledger.py <design/rev-c or its apply folder> <out folder>`). K06 has one end state everywhere: fixed. |
| K23 | `OPEN-ITEMS.md` and `OPEN-ITEMS-ledger.tsv` now record K01 to K07 as fixed and confirmed (section "Re-check of the kept outputs, fix round" above), and the script knows K21 to K24. The counts on the page are the script's output of 2026-12-18. |
| K24 | `PREPARED-OUTPUTS.md` now says how the download size was summed: the size log's total of 500,114,330 bytes for 58 packages plus its two extra lines of 248,539 and 348,210 bytes, 500,711,079 bytes in all. The log itself is left as it is. |
