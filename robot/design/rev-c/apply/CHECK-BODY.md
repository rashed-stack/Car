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
