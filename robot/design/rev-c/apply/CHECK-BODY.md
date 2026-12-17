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
