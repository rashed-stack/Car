# Design files: apply bundle report (install lead, stage 2)

## For the founder

- **What this is.** Revision C is ready to install, but nothing official has changed. I installed the design files (the spec, the master document and the checks) in a private copy of the whole project and wrote down how the landing team repeats it.
- **The four leftovers of the last re-check are closed** (G1 to G4), without changing a single figure of the design:
  - The simulation report no longer calls 45 ms "the spec's" stopping-reaction time. It now says that the 60 ms runs cover the spec's worst case of 55 ms. I re-ran the one affected simulation experiment (36 minutes): every result is the same, only the wording changed.
  - The privacy and security rules (pairing a phone, who may say yes, what a spoken yes allows, how long the robot keeps its journal) must now match their approved wording word for word. Before, someone could add a sentence that opened a back door and every check passed. I planted 20 wrong values; all 20 are now caught, including the 7 the audits named.
  - One safety margin that no check read (the tail swing near an edge, 15.5 mm against a 10 mm rule) is now checked. Two sentences that quoted its rule as 15 mm, or called another margin by its name, are corrected.
  - The firmware team has two more must-pass items before the edge bench test (week 7).
- **Result in the private copy.** Spec fingerprint `7c9fa276...` (label "C"), as the guide expects. Automatic checks: **457 pass, 5 warnings, 0 fail** (revision B today: 377 pass, 3 warnings). The 5 warnings are known and listed in the guide.
- **What it costs.** No money, no parts. About 45 minutes of one shared computer core, almost all of it the simulation re-run. Installing the design files takes under a minute.
- **What it means for you.** When you say yes to revision C, the landing team runs four short command blocks from `REGENERATE.md`. One consequence to know: a later change to a privacy wording now also needs a one-line change in the checks. That is on purpose, so that such a change is always a decision.

## What is in this folder

| File | What |
|---|---|
| `REGENERATE.md` | The commands of APPLY steps 0, 1 and 12, in order, each with its expected result and run time. This is the install path. |
| `design.diff` | For review only: the 6 files steps 0 and 1 change under `design/` (backups left out), base against the private copy, `diff -ruN`. Applying it with `patch -p2` from `robot/` gives the same tree byte for byte (`logs/design_diff_test.log`), but the commands are the install path. |
| `base.sha256` | sha256 of all 964 files under `design/` of the base copy, to see what changed in the official tree since. |
| `logs/` | `step0.log`, `step1.log`, `step1_budgets.log` (the installed copy's budgets report), `base_budgets_revB.log` (revision B, before), `design_diff_test.log`. |

## What changed (design files, after steps 0 and 1)

| File | Before (official, revision B) | After |
|---|---|---|
| `design/spec.json` | `3310815d...` | `7c9fa276...` (revision C, label "C") |
| `design/MASTER_SPEC.md` | revision B | rebuilt by `merge_master.py` from the spec, `7dde1882...`, 229,807 bytes |
| `design/budgets.py` | revision B checks | revision C checks (`4ca9bd64...`), with the install lead's K-22 and K-23 |
| `design/budgets-report.txt` | 377 PASS, 3 WARN | 457 PASS, 5 WARN, 0 FAIL (`43fe1e9e...`) |
| `design/rev-c/spec.json`, `design/rev-c/MASTER_SPEC.md` | candidate label | label "C"; MASTER rebuilt |
| new: `design/spec.revB.json`, `MASTER_SPEC.revB.md`, `budgets.revB.py`, `protocol/limits.revB.json` | - | backups of step 0, removed at step 12 |

## Part 1: closing the re-check leftovers (in `design/rev-c/`)

Full detail with every command: `design/rev-c/evidence/FINAL.md` section "Re-check closure" and `design/rev-c/AUDIT-FINAL.md` section "Response to the re-check". Scripts and small logs: `design/rev-c/evidence/recheck/`. Private work: `scratchpad/revc/install-lead/`.

| Item | Done | Shown by |
|---|---|---|
| G1 | `proposals/recheck_sim.diff` (new, applied after `finalfix_sim.diff`, APPLY step 4): text in `sim/report_text.py` and `sim/exp_glide.py`. 45 ms is named the even-loop sampling figure; the 60 ms runs cover the spec's 55 ms (read from the spec). | On the final-fix lane's results: `make_report.py` exit 0, 214 agree / 32 disagree / 25 not comparable / 1 exceeds rating, safety 1 listed 0 unlisted, spec stamp 0 of 52 stale. `nice -n 19 python exp_glide.py edge_sweep` alone (2,160 s): 8 of 5,926 leaves differ (6 reasons, the method text, the wall time), no result figure. Report on that tree: same counts, 0 of 52 stale; the old phrases 0 times. Sim pytest 48 passed, 2 xfailed. On today's official sim, the five sim diffs each dry-run and apply with exit 0. |
| G2 | `budgets.py` K-22: 15 privacy and security fields equal their approved wording (`APPROVED_PRIVACY_TEXT`), figures tied to decision 29 and `confirmation_valid_s`; owner's longest periods equal decision 29's other option and `implemented_before`; answer window at most 20 s. 17 checks. | `evidence/recheck/tools/mut_lead.sh`: 20 of 20 wrong values fail budgets: the audit's n6, n7, n10, n15, the re-check's three, G3's two, 11 more of the same kind. Spec restored byte for byte. |
| G3 | `budgets.py` K-23: the tail swing margin against its arithmetic (stated 15.5, recomputed 15.47 mm) and the rule text (15.5 mm, rule 10 mm). Corrected: AUDIT-FINAL.md F1 row ("rule 15" -> "rule 10"), evidence/FINAL.md ("15.5 mm stern" -> "forward"). | 16.9 mm and a rule text of 15 mm each fail budgets. |
| G4 | APPLY step 7: two must-pass items (single-gap limit generated from `max_single_gap_ms` and compared by gen_headers; the 10 ms cliff read schedule written and tested before the edge bench). | Text; the firmware work is not written. |
| No patch 8 | No spec value had to change. | Rebuild: official spec + 7 patches = `rev-c/spec.json` byte for byte (`cmp`). |
| Tools | `budgets.py --save` 457 / 5 / 0; `merge_master.py` exit 0, MASTER_SPEC.md and its log unchanged; `make_founder_page.py` rebuild equal, `--check` exit 0; `changed_paths.py` same content (only the "official" file name in its header differs, `../spec.revB.json` vs `../spec.json`). | `evidence/recheck/logs/rebuild.log`, `rc_merge_founder.log` |

**Changes to APPLY.md:** the "what was run" header names this closure; the patch table says there is no patch 8 and the shas stay; step 1 expects 457 PASS (was 438); step 4 adds `patch -p2 < design/rev-c/proposals/recheck_sim.diff` with its expected result; step 7 adds the two G4 must-pass items; step 12 notes 457 PASS; "To change revision C later" says that a privacy or security text change needs `APPROVED_PRIVACY_TEXT` changed too. **CHANGES.md:** K-22, K-23, C-135 to C-138, a summary line and two ripple rows (sim, firmware).

## Part 2: commands run in the private copy (`scratchpad/revc/install-body/`)

1. Copies: `tar --exclude=robot/persona/evals/heldout_r9 -cf - robot | (cd <dir> && tar xf -)` from `/home/user/Car`, once into `base/` and once into the working tree; `diff -rq` of the two: equal. The held-out set was not copied or opened.
2. `find design cad drawings sim docs -type f | sort | xargs sha256sum` in `base/robot`: 1,370 files (`install-body/base.sha256`); the 964 `design/` lines are this folder's `base.sha256`. `sha256sum -c` on the official tree afterwards: only `design/rev-c/PROGRESS-install-lead.md` differs (my progress file).
3. Step 0 as written, except `git status` (no git in this stage): four copies made, `ls design/spec.revA.json` exit 0 (`logs/step0.log`).
4. Step 1 as written: label script; `merge_master.py` exit 0 (229,807 bytes, 129 steps); grep printed nothing (exit 1); three `cp`; `budgets.py --save` exit 0, 457 PASS, 5 WARN, 0 FAIL (`logs/step1.log`, `logs/step1_budgets.log`). Spec `7c9fa276...` in both places. MASTER_SPEC.md equals the final-fix lane's label-C file (`cmp`).
5. Step 12 check: `budgets.py` on the installed copy, exit 0, same report (`cmp` with `rev-c/budgets-report.txt`: equal). The `rm` of the backups was not run.
6. `diff -ruN -x '*.revB.*' base/robot/design robot/design > design.diff`; test: `patch -p2` dry run and apply exit 0 on a fresh copy of the base `design/`, then `diff -r` equal.

## Tests before and after

| Check | Before | After |
|---|---|---|
| `budgets.py` on the official `design/` (revision B) | 377 PASS, 3 WARN, 0 FAIL (`logs/base_budgets_revB.log`) | - |
| `budgets.py` in `design/rev-c/` (candidate) | 438 PASS, 5 WARN, 0 FAIL | 457 PASS, 5 WARN, 0 FAIL |
| `budgets.py` on the installed `design/` | - | 457 PASS, 5 WARN, 0 FAIL |
| Wrong values caught by budgets (G2, G3 kind) | 4 of the 7 named (the re-check's three passed) | 20 of 20 |
| Founder page `--check` | exit 0 | exit 0 |

## Checks loosened

None. K-22 and K-23 are new, stricter checks. Adding a check cannot turn an earlier failure into a pass, so the final-fix lane's 42 wrong-value results still hold; I did not re-run those 42.

## Not done

- No hardware; no git command.
- `git status` of step 0 and the `rm` of step 12 were not run (no git in this stage; the other packages' steps have not run in this copy).
- The full simulation was not re-run: only `edge_sweep`, the one experiment whose stored text changed. The body lane runs the whole chain (APPLY step 4) in the same private copy.
- G4 firmware work is not written (firmware team).
- The founder page `--check` does not catch an added privacy sentence; budgets does.
- The audit's other wrong-value tests were not re-run.

## 2026-12-17: closing stage 2 (close-body lane): B1, B2, B5, B6

### For the founder

- **The privacy guard now covers every privacy and security sentence of the spec, not 15.** Before, someone could add a back
  door to any of the other privacy texts (for example "a spoken request may also change a connector row", or "unpaired
  visitors see the live camera view") and every check passed. Now every value in the 45 parts of the spec that say what the
  robot may see, hear, keep, send, show or unlock, and what a guest or a remote person may do, must equal its approved value:
  352 values, of which 315 are sentences. Any changed word or number, a removed sentence, a new field, or a whole new part of
  the spec makes the automatic checks fail until the change is approved in the same patch.
- **Proof.** 36 wrong values planted one at a time (the 7 earlier ones, the checker's 5, 20 new ones spread over the
  covered parts, and 4 structural ones): **36 of 36 caught**. With the old checks, 27 of the 36 passed unnoticed.
- **Decision 29's "other option"** (the owner's longest journal, undo and audit: 365 / 30 / 90 days) is now tied to fixed
  figures, so rewriting it consistently to 3650 days in all three places fails too.
- **Nothing about the robot changed.** No limit, speed, time budget or movement. The spec is byte-identical (`9c21c9eb...`).
- **Cost.** No money. A few minutes of computer time. One consequence: changing a privacy text later needs a one-line
  change in `budgets.py` in the same patch. That is on purpose.
- **One small thing deferred (B5).** The part named `cliff_sensors_x4` holds six sensors. Renaming it changes the spec, which
  this stage must not do. What a rename needs is written below under "Deferred".

### B1: the privacy guard (`design/rev-c/budgets.py`)

How it works. `PRIVACY_PARTS` names 45 parts of the spec. Every leaf value under them (text, number or switch) must equal its
approved value: the 15 texts of `APPROVED_PRIVACY_TEXT` keep their own word-for-word checks and messages (unchanged); the
other 337 are in the new table `APPROVED_PRIVACY_VALUES`, written once from the candidate spec (`9c21c9eb...`) by
`logs/scripts/make_budgets.py` and from then on changed only by hand in the same patch as the spec. One check line per
covered part names each value that was added, changed (with the sentences added or missing) or removed. There is no list
of paths that may change unseen: a field added under a covered part fails ("new field ... is not approved"); a new key at
the spec's top level, in `brain`, `electronics`, `electronics.trunk_cable` or `safety_limits`, or a new entry in the sensor,
display, body-tool, control, expression or connector lists fails until it is classified, either covered or named in
`PRIVACY_NOT_COVERED` with its reason ("every part of the spec is classified ... a new part is never let through unseen").

Covered parts (45; 315 text values and 37 other values, 352 in all):

| Part | Texts | Other values |
|---|---|---|
| `brain.policy_defaults` | 45 | 4 |
| `brain.local_page` | 9 | 0 |
| `brain.secrets_at_rest` | 12 | 0 |
| `brain.retention` | 5 | 4 |
| `brain.privacy_notice` | 3 | 0 |
| `brain.memory` | 5 | 0 |
| `brain.photo_frames` | 1 | 0 |
| `brain.mode_notes` | 7 | 0 |
| `brain.modes` | 39 | 0 |
| `brain.developer_tools` | 3 | 0 |
| `brain.owner_mode_body` | 3 | 0 |
| `brain.voice_session_hidden_tools` | 1 | 0 |
| `brain.unix_users` | 1 | 0 |
| `brain.skills` | 4 | 0 |
| `brain.offline` | 1 | 0 |
| `brain.no_brick` | 4 | 0 |
| `brain.processes` | 50 | 0 |
| `privacy_crest` | 12 | 0 |
| `expression_rules` | 8 | 0 |
| `audience` | 4 | 0 |
| `sensors[name=camera]` | 6 | 5 |
| `sensors[name=microphones_x4]` | 5 | 3 |
| `sensors[name=crest_position]` | 4 | 3 |
| `displays[name=camera_live_led]` | 3 | 3 |
| `displays[name=microphones_live_led]` | 3 | 3 |
| `displays[name=microphones_off_led]` | 3 | 3 |
| `body_tools[name=see]` | 4 | 0 |
| `body_tools[name=hear_direction]` | 3 | 0 |
| `body_tools[name=say]` | 5 | 0 |
| `body_tools[name=light]` | 5 | 0 |
| `body_tools[name=status]` | 3 | 0 |
| `controls_and_ports[item=Crest privacy lever]` | 2 | 3 |
| `controls_and_ports[item=Camera window and shutter slide]` | 2 | 3 |
| `controls_and_ports[item=USB-C port (charge and service)]` | 2 | 3 |
| `electronics.radio` | 1 | 0 |
| `electronics.eye_board_radio` | 5 | 0 |
| `electronics.service_access` | 4 | 0 |
| `electronics.block_diagram` | 13 | 0 |
| `electronics.trunk_cable.note` | 1 | 0 |
| `electronics.connectors[connector=USB-C]` | 3 | 0 |
| `safety_limits.firmware_update` | 1 | 0 |
| `expression[state=Remote session]` | 5 | 0 |
| `expression[state=Asking permission]` | 5 | 0 |
| `expression[state=Camera off (crest half)]` | 5 | 0 |
| `expression[state=Full privacy (crest flat)]` | 5 | 0 |

Deliberately not covered (named in `PRIVACY_NOT_COVERED`, with the reason; a new key there still fails until classified):

| Scope | Keys | Why |
|---|---|---|
| `top` | 51 | body, mechanics, motion, power, cost, plan and history: checked by the sections above, the CAD, the simulation and the founder page; open_decisions are proposals checked by make_founder_page.py --check (decision 29's figures are tied below) |
| `brain` | 9 | software layering, timing, model choice and cost: they state no permission of their own and point to the covered parts |
| `electronics` | 2 | bus and processor wiring with no privacy role (the camera and microphone power path is in block_diagram and trunk_cable.note, covered) |
| `electronics.trunk_cable` | 4 | cable sizes and conductors (covered by the CAD and the BOM) |
| `electronics.connectors` | 5 | power and servo connectors |
| `safety_limits` | 21 | motion and safety limits: checked by the sections above, the firmware and the simulation, never loosened here |
| `sensors` | 19 | motion, touch and power sensors (no picture or sound) |
| `displays` | 5 | expression lights (the hard-wired privacy LEDs are covered) |
| `body_tools` | 11 | motion and expression tools (limits checked by the brain and spine tests) |
| `controls_and_ports` | 11 | mechanical controls and ports |
| `expression` | 14 | character states (the permission, remote-session and privacy states are covered) |

Proof (`logs/scripts/privacy_guard_test.py`, one planted change at a time on a private copy of `design/rev-c`, spec
restored and compared byte for byte at the end):

| Budgets under test | Planted changes that pass budgets | Unchanged candidate | Spec afterwards | Log |
|---|---|---|---|---|
| this lane's `budgets.py` | **0 of 36** | PASS (505 PASS, 5 WARN, 0 FAIL) | EQUAL (`9c21c9eb...`) | `logs/close_body_guard_budgets.new.log` |
| the fix removed (the bundle's earlier `budgets.py`, `4ca9bd64...`) | 27 of 36: p1, p3, p4, n01 to n20, c1 to c4 | PASS | EQUAL | `logs/close_body_guard_budgets.base.log` |
| B1 removed (earlier `budgets.py` plus B2 only) | 26 of 36 (p1 now caught by B2 alone) | PASS | EQUAL | `logs/close_body_guard_mut_noB1.log` |
| B2 removed (this `budgets.py` less the B2 block) | 0 of 36 (p1 is also caught by B1, through `brain.retention`) | PASS | EQUAL | `logs/close_body_guard_mut_noB2.log` |

The 36: the 7 earlier wrong values (n6, n7, n10, n15, g2a, g2b, g2c) and the checker's 5 (p1 to p5), all caught; 20 new
ones (n01 to n20: a word added or changed, a number changed inside a sentence, a sentence or phrase removed, a new field),
spread over `brain.policy_defaults`, `brain.local_page`, `brain.secrets_at_rest`, `brain.privacy_notice`, `brain.memory`,
`brain.mode_notes`, `brain.modes`, `privacy_crest`, the camera sensor, the camera LED, the `see` tool,
`electronics.block_diagram`, `safety_limits.firmware_update` and the "Remote session" expression; and 4 structural ones (c1 a
new `brain` part, c2 a new sensor, c3 an approved field deleted, c4 a phrase removed from `audience`). The 15 earlier checks:
all 457 check lines of the earlier `budgets.py` appear byte for byte in the new output; 48 lines are new (45 parts, "every
approved value lies under a covered part", "every part of the spec is classified", B2).

### B2: decision 29's other option tied to fixed figures

`APPROVED_OWNER_LONGEST_DAYS = (365, 30, 90)`: "retention: the owner's longest journal, undo and audit are the approved
365 / 30 / 90 days (decision 29's other option)". A small change (5 lines). The checker's p1 (all three fields rewritten
365 to 3650 consistently) now fails `budgets.py` (rc 1: "decision 29 3650/30/90"); with B1 removed it is still caught by
this line alone (`logs/close_body_guard_mut_noB1.log`).

### B6: the base check prints five lines

REGENERATE.md "Before you start" now lists the five lines that print on today's official tree (three from the body check,
two from this lane's own change), and why none is an install input to worry about.

### Files and expected results changed in this bundle

`design.diff` re-made against the same base (8 files, 622,518 bytes, sha256 `5d6fd70a...`; test: `logs/design_diff_test.log`,
reproduces the tree); steps 0 and 1 re-run in a private copy (`logs/step0.log`, `logs/step1.log`,
`logs/step1_budgets.log`): merge "229807 bytes, 129 steps logged" and its log unchanged; spec `7c9fa276...`; MASTER_SPEC
`7dde1882...`; `budgets.py` `6e61894c...` (201,747 bytes); `budgets-report.txt` `47c32a5a...` (65,927 bytes, equal in
`design/` and `design/rev-c/`); **505 PASS, 5 WARN, 0 FAIL**. `base.sha256` not re-taken. Every guide line this changes,
old and new: `logs/close_body_guide_changes.md`. Fresh-copy proof of all body bundles: `logs/close_body_fresh_proof.log`.

### Checks loosened

None. No check, limit, message or test was removed or weakened; the guard only adds checks.

### Deferred

**B5: the spec part `cliff_sensors_x4` holds six sensors.** Renaming it is a spec change, so it is not done here (the
candidate spec must keep `9c21c9eb...`). Where the name is (grep of the candidate, the bundles and the private copies,
2026-12-17; `heldout_r9` not opened):

- Spec: `design/rev-c/spec.json` `parts[55].name` and `undercarriages.glide.parts[17]` (2); after landing also
  `design/spec.json`. Backups and history keep it (`spec.revA.json`, `spec.revB.json`, `design/rev-b/`).
- Generated from the spec: `design/rev-c/MASTER_SPEC.md` line 413 (after landing `design/MASTER_SPEC.md`).
- Spec history and change lists (added 2026-12-17, close5-body lane, B105): `design/rev-c/merge/revc.patch.json` (3: the
  paths `parts[name=cliff_sensors_x4].role`, `.mass_g`, `.mass_not_modelled_g`, lines 1108, 1116, 1124) and
  `design/rev-c/changed_paths.json` (3: the same paths, lines 1623, 1639, 1658), written by `tools/changed_paths.py`
  (APPLY.md line 344). The patch file is history; `changed_paths.json` is re-made by step 2 below.
- The privacy guard (close5-body lane): `design/rev-c/budgets.py` names the part in `PRIVACY_NOT_COVERED["parts"]` (1).
- CAD code: `cad/risha_cad/body.py` (3: `spec_part("cliff_sensors_x4")` at lines 388, 397, 488), `cad/risha_cad/glide.py` (2:
  line 101 and the `Part("cliff_sensors_x4", ...)` at 103), `cad/cliff.py` (2: docstring line 20, obstacle filter line 48).
- CAD outputs: `cad/out/parts.json` (9), `cad/out/risha_glide.glb` (1), `cad/out/risha_glide_sit.step` (19),
  `cad/out/risha_glide_stand_tall.step` (22), the per-part files `cad/out/step/cliff_sensors_x4.step` and
  `cad/out/_tmp/brep/cliff_sensors_x4.brep` (file names), `cad/out/_tmp/meshes.npz` (24), `cad/out/_tmp/scenes/{cutaway,
  exploded,underside}.glb` (1 each).
- Drawings: `drawings/risha_draw/s02_exploded.py` (comment line 8; `qty()` counts the sensor table for any name starting
  `cliff_sensors`), outputs `drawings/sheets.json` (2) and the SVG sheets 02 (1), 02b (2), 04 (2), 05 (2), and the PDF and PNG
  renders made from them.
- Documents: `docs/BUILD_GUIDE.md` line 103 (1).
- Not in: sim (code and outputs), protocol, firmware, brain, persona, integration (grep of the mind-side private copy: 0).
- History, not to be edited: `design/rev-c/CHANGES.md` R-18, `design/rev-c/tools/build_reconcile_patch.py` (selectors
  `parts[name=cliff_sensors_x4]`), three patch files in `design/rev-c/proposals/`, `design/rev-c/evidence/`, the bundles'
  diffs and logs (`apply/cad`, `apply/drawings`, `apply/design`, `apply/docs`, `apply/sim/logs`, `apply/protocol/base.sha256`
  names revision B files), and the private copies `scratchpad/revc/install-body/robot`, `close-body/robot`,
  `install-body-check/robot` (the same set as the installed tree above).

Steps and re-proofs after landing, if the lead decides to rename (for example to `cliff_sensors_x6`):
1. A new spec patch (patch 8, `tools/apply_patch.py` on the adopted spec): `parts[name=cliff_sensors_x4].name` and the Glide
   parts-list entry. The spec gets a new sha256: every result stamped with `7c9fa276...` must be re-made or re-confirmed.
2. `merge_master.py` (MASTER_SPEC.md), `budgets.py --save`: change the name in `PRIVACY_NOT_COVERED["parts"]` of
   `budgets.py` in the same patch, then expect the same 572 PASS (without it: 2 FAIL, "not classified:
   parts[name=cliff_sensors_x6]" and the stale exclusion "parts[cliff_sensors_x4]"; probe of 2026-12-17 in a private
   copy, `logs/b105_rename_budgets_probe.txt`: with MASTER_SPEC.md not yet rebuilt a third FAIL, "every part row ...
   identical in both files: cliff_sensors_x6", which `merge_master.py` clears; 569 PASS, 3 FAIL), `make_founder_page.py`
   and `--check`, `changed_paths.py` (re-makes `changed_paths.json`).
3. CAD: rename in `body.py`, `glide.py`, `cliff.py`; full rebuild (about 32 minutes; `cad/REGENERATE.md`): every figure the
   same, parts.json and the per-part STEP/BREP files carry the new name; `check.py` 32 PASS, 1 WARN, 0 FAIL.
4. Drawings: comment in `s02_exploded.py`; `make_all.py` and `check.py -v` (155 passed); sheets 02, 02b, 04, 05 show the new
   name, quantity 6.
5. Simulation: `parts` is a stamp input (`sim/simlib.STAMP_PATHS`), so the rename changes the stamp (probe in memory:
   `c6f54c9f...` -> `ea15ecf2...`, `logs/b5_rename_stamp_probe.txt`) and `make_report.py` would refuse all 52 results: re-run
   the 2 h 45 min sweep (figures expected unchanged) or first exempt part names from the stamp with a tested change to
   `simlib.py` (a name is not a physical input).
6. Documents: `BUILD_GUIDE.md` line 103; `check_docs.py` PASS; `test_check_docs.py` all passed (the count is the one
   `docs/REGENERATE.md` gives at the time; the docs bundle is re-made after this round).
7. Re-make the design, cad, drawings, sim and docs bundles (diffs, hashes, guides) and every guide line that quotes
   `7c9fa276...`; protocol, firmware and brain do not read the part name (their `limits.json` and headers do not change unless
   they embed the spec hash: check `gen_limits.py` output and the firmware header check before landing).

## 2026-12-17: closing stage 2, last round (close5-body lane): B101 to B105

### For the founder

- **The privacy check now reads much more of the design.** Before, it guarded 45 parts of the spec (pairing, consent,
  journal and so on). The re-check found 12 ways to slip a privacy change through the parts it did not read: sending the
  wake word to the cloud, streaming the camera to a remote person, making the mute chime optional, a remote-camera
  decision, and more. It now guards **110 parts**: everything that says what the robot may see, hear, record, keep, send,
  show or unlock, or what a guest or a remote person may do. All 12 of the checker's tricks are now caught, and 37 more of
  my own, each with a message naming the exact field.
- **Every part it does not guard is named, with a reason** (347 parts, 46 reasons: for example cable lengths, frame axes,
  bills of parts). If someone adds a new part, removes one, or renames one, the check fails until a person decides
  whether it touches privacy. That is deliberate.
- **Seven privacy decisions (27 to 33) are pinned word for word**, so a quiet change to, say, "remote camera off by
  default" fails the check.
- **Two typing mistakes no longer crash the check**: an answer window written as text ("20" instead of 20) or a renamed
  camera now gives a plain FAIL line naming the field.
- **Simulation report:** three sentences now say exactly what the results show (see `../sim/REPORT.md`). No simulation was
  re-run and no figure changed.
- **Result:** automatic checks **572 pass, 5 warnings, 0 fail** (was 505; the 67 new are all privacy lines). The design
  itself did not change by a single byte (spec fingerprint `9c21c9eb...`). Cost: about 25 minutes of one shared computer
  core. No money, no parts, nothing tested on hardware, no paid model called.

### B101: the privacy guard widened (`design/rev-c/budgets.py`)

I read every part the guard left out (dump of all their texts under the close-body guard: 4,821 lines, `logs/scripts/dump_excluded.py`) and covered each
one whose sentences state what the robot may see, hear, record, keep, send, show, unlock or accept as consent, or what a
guest or a remote person may do. 65 parts were added to `PRIVACY_PARTS` (full list: `logs/close5_body_covered_parts.txt`):

| Area | Newly covered |
|---|---|
| Brain | `voice_path`, `model_routing`, `safety_layers`, `latency_budget`, `latency_total`, `monthly_cost` |
| Voice and sound | `wake_phrases`, `pitch`, `audio.microphones`, `audio.rule`, `audio.chime_path`, `audio.servo_noise_rules`, `audio.fallback`, `audio.wake_word` |
| Compute, power, buses | `compute`, `power.definitions`, `realtime_controller.other_controllers`, `electronics.buses`, `electronics.processor_count` |
| What the robot is for | `everyday_uses`, `demonstrations`, body tools `show`, `express`, `places` |
| Touch, eyes, lights | `sensors[name=touch_crown]`, `controls_and_ports[item=Crown touch zone]`, displays `eye_left`, `eye_right`, expression `Listening` and `Attention`, colours `Violet` and `Signal amber` |
| Parts and the privacy lever | parts `eye_module_left`, `eye_module_right`, `mic_array`, `amplifier`, `camera_module`, `camera_bridge_board`, `usb_hub_head`, `crest_lever_assembly`, `head_lights_touch`; joint `C1_crest_privacy_lever` |
| Dock | `dock.finding`, `dock.fallback` |
| Records | open decisions 6, 7, 15, 24 and 27 to 33; risks 9, 11, 17, 18; decision log 7, 16, 17; judges' findings 5, 16; audit correction 16 |

Every value under a covered part must equal its approved value: 410 approved values added (300 texts, 110 others; the
classified line now reads "110 parts covered, 615 text values and 147 other values"). The guard now also:
- classifies list entries by name (`parts`, `joints`, `colours`) and by position (`open_decisions`, `risks`, `decision_log`,
  `judges_findings_resolved`, `audit.corrections`; selector `key[N]`), so a new decision, risk or part is never let through
  unseen;
- finds its scopes itself: every dict that holds a covered part must have each key classified (before: a fixed list of
  scopes, so a new key beside `audio.wake_word` was not seen);
- fails when an exclusion names a part that is no longer in the spec ("every exclusion in PRIVACY_NOT_COVERED names a part
  that is in the spec (347 exclusions, each with its reason)");
- adds "(decision N)" to a FAIL line under `open_decisions[k]`.

Every part that stays out is in `PRIVACY_NOT_COVERED` with one reason line per group (46 lines, 347 parts, 23 scopes;
`logs/close5_body_exclusions.txt`).

### B102: decisions 27 to 33 pinned

`open_decisions[26]` to `[32]` are covered parts with approved wording; a changed word fails and names the decision.

### B103: a FAIL line, not a Python error

- `brain.policy_defaults.confirmation.answer_window_s` given as `"20"`: FAIL naming that field ("... is not a number"); the
  PASS line text is unchanged.
- A sensor the checks read by name (camera, microphones_x4, depth_8x8, cliff_bow_left, imu, battery_monitor) renamed or
  removed: new line "sensor table names every sensor the checks below read by name", FAIL "missing: camera"; the run goes on.

### Plants and mutations (all on a private copy of the candidate; the spec equal, `9c21c9eb...`, after each)

| Run | Result | Log |
|---|---|---|
| the checker's 70 plants (`logs/scripts/plant_checker70.py`) on the new `budgets.py` | **70 of 70 caught** (was 56: g1 to g12, d5, e11). g10's FAIL names `open_decisions[31] (decision 32)`; the checker's script looks for "Remote camera" in the line, so it prints "names field: no" for that one | `logs/close5_body_plants_checker70.log` |
| my 88 plants (`logs/scripts/plant5.py`) | 46 in excluded parts, one per reason line: 45 pass, each a harmless change (a date, a milestone week, a trunk cable length, a teal colour hex, a risk about falls ...), 1 caught by the existing brand check. 37 in newly covered parts: **37 caught, field named**. 5 classification plants (new decision, new risk, new part, new power key, a colour removed): **5 caught, named** | `logs/close5_body_plants_own88.log` |
| mutant M1 (the close-body lane's `budgets.py`) | 14 of the checker's plants pass (g1 to g12; d5 and e11 exit 1 with a Python error and no FAIL line); 41 of my N and K plants pass | `logs/close5_body_mutations.txt` |
| M2 (decisions not pinned) | g10, n30, n31 pass | same |
| M3 (B103 removed) | d5 and e11: Python error, no FAIL line | same |
| M4 (no stale-exclusion check) | k05 (colour removed) passes | same |
| M5 (no classification by position) | k01 (new decision), k02 (new risk) pass | same |
| M6 (fixed scopes) | the checker's g4 (new audio field) and k04 (new power key) pass | same |

Every mutant gives `RESULT: PASS` on the unchanged candidate, so each change is needed and none can be removed without a plant
getting through. Scripts: `logs/scripts/mut5.py`, `mut5_run.sh`, `make_rows5.py` (writes the approved values from the
spec).

### Budgets on the candidate

`budgets.py` `1936715e...` (255,661 bytes): exit 0, **572 PASS, 5 WARN, 0 FAIL**, `RESULT: PASS (no failures; 5 warnings
listed above)`. Of the 510 earlier check lines, 509 are byte for byte the same; the classified line changed its counts. The
67 new lines: 65 covered parts, the sensor line, the stale-exclusion line. `budgets-report.txt` `48bfedc6...` (76,892
bytes), equal in `design/` and `design/rev-c/` after step 1.

### B105: the rename list

"Deferred" above gains the two missing files (`design/rev-c/merge/revc.patch.json`, `design/rev-c/changed_paths.json`) and
the privacy guard's own exclusion line; step 2 now says the guard needs the new name in the same patch (probe:
`logs/b105_rename_budgets_probe.txt`); step 6 no longer quotes a test count.

### Files and expected results changed in this bundle

`design.diff` re-made against the same base: 8 files, 755,398 bytes, sha256 `42d53677...` (was `5d6fd70a...`, 622,518
bytes); `logs/design_diff_test.log`: dry run and apply exit 0, reproduces the tree. Steps 0 and 1 re-run in a private copy
(`logs/step0.log`, `logs/step1.log`, `logs/step1_budgets.log`, script `logs/scripts/steps01_close5.sh`): merge "229807 bytes,
129 steps logged", log unchanged; spec `7c9fa276...`; MASTER_SPEC `7dde1882...`. Fresh copy of the base:
`logs/close5_body_fresh_proof.log`. `base.sha256` not re-taken. Every guide line this changes, old and new:
`logs/close5_body_guide_changes.md` (LANDING.md, LANDING-MIND.md step 1 and the docs STATUS lines are not mine to edit).

### Checks loosened

None. No check, limit, message or test was removed or weakened; 67 check lines were added.

### Deferred

- The `cliff_sensors_x4` rename (B5 above): a spec change; the list above is complete as of today.
- The docs bundle: its STATUS.md quotes 505 checks and 53 sim tests (51 pass); both are now stale (572; 54, 52 pass). Its
  `check_docs.py` fails on the sim line (2 FAIL lines in the fresh proof; it does not check the 505) until the docs bundle is
  re-made (`logs/close5_body_guide_changes.md`).

## 2026-12-17: closing stage 2, last fix round (close5-fix-body lane): B201 and B205

### For the founder

- **B201 closed: the privacy check now guards 120 parts of the spec, not 110.** The ten new ones are the parts where the
  re-checker could still write a sentence that widens what the robot does: who may move it, what a pat or a squeeze means,
  where `go_to` looks, the loudspeaker, the speaking state, who reads the depth sensor, the brain link and risk 3's
  fallback. 10 of the re-checker's 12 realistic sentences are now caught, each with a line naming the field. The other
  two sit in parts that stay unguarded (the undercarriages and the brain-lost timer), whose reasons now say exactly why a
  sentence there is not a rule.
- **B205 closed:** decision 27 is no longer both guarded and excluded, and a new check fails if any part is ever in both lists.
- **Result:** 583 checks pass, 5 known warnings, 0 fail (was 572). Nothing about the robot changed; the spec is the same file.
  Cost: no money; about 10 minutes of one shared computer core.

### B201: ten more parts covered (`design/rev-c/budgets.py`)

Added to `PRIVACY_PARTS`: `brain.driver_order`, `sensors[name=touch_back]`, `sensors[name=touch_grip_left]`,
`sensors[name=touch_grip_right]`, `sensors[name=depth_8x8]`, `body_tools[name=go_to]`, `audio.speaker`,
`expression[state=Speaking]`, `realtime_controller.link_to_brain`, `risks[2]` (the nine the re-check named, and the depth
sensor, whose `read_by` says who receives its frames). 60 approved values (41 texts, 19 other values) read from the candidate
spec (`9c21c9eb...`) by `logs/scripts/make_budgets_fix.py`. The ten names left `PRIVACY_NOT_COVERED`, and the reasons that
named them were rewritten (body tools, expression, realtime controller, risks). The two exclusions the re-check's plants still
pass now give the exact reason: `undercarriages` ("a sentence here adds no sensor: an undercarriage reaches the core only
through the keel, whose lines are revision A's (keel_interface, a hard-limit check) and whose devices are listed in
electronics.buses (covered)"), and `safety_limits.brain_heartbeat`, on a line of its own ("not a rule on who may drive: that
order is brain.driver_order, and what a remote session may do is brain.mode_notes, body_tools[see] and expression[Remote
session], all covered"). Now 43 reason lines, 336 named parts, 23 scopes (`logs/close5_fix_body_exclusions.txt`); covered
list `logs/close5_fix_body_covered_parts.txt`.

### B205: a part in one list only

Decision 27 (`open_decisions[26]`) left the exclusion line. New check line "privacy guard: no exclusion in PRIVACY_NOT_COVERED
is also a covered part (each part is in one list only)": an exclusion fails if it is a covered part, lies under one or holds
one. On the candidate: "336 exclusions, 120 covered parts, none in both".

### Plants and mutations (private copy of the candidate; spec `9c21c9eb...` after each run)

| Run | Result | Log |
|---|---|---|
| The re-checker's own plant script, unchanged, before the fix (X group) | 11 of 12 pass (as the re-check found) | `logs/close5_fix_body_plants_x_before.log` |
| The same script, all groups, after the fix | G 12 of 12, N 37 of 37, D 7 of 7 caught (as before); S 9 caught (s8, a new key under `audio.speaker`, now caught), s10 stops with a Python error (B206, not changed); T 15 caught, 5 Python errors (B206, not changed); **X 10 of 12 caught**, each FAIL line names the field; x6 (Wade camera) and x9 (heartbeat) pass, as their exact reasons say | `logs/close5_fix_body_plants_after.log` |
| One plant in every part still excluded (the re-checker's second script) | 336 parts: 242 pass by design (was 252 of 347), 81 caught by other checks, 13 Python errors on a figure turned into text (B206) | `logs/close5_fix_body_plants_excluded.log` |
| M1: the budgets.py before this lane | candidate 572 PASS, 0 FAIL; X 11 of 12 pass | `logs/close5_fix_body_mutations.log` |
| M2: decision 27 put back in the exclusion line | FAIL "excluded and covered: open_decisions[26]" | same |
| M3: M2 without the new check (the state the re-check found) | 0 FAIL: the overlap passes unseen | same |
| M4: `speaker` left in the `audio` exclusions as well | FAIL "excluded and covered: audio.speaker" | same |
| M5: the ten parts back in the exclusions, no approved values (B205 kept) | candidate 573 PASS; X 11 of 12 pass again | same |

Scripts: `logs/scripts/make_budgets_fix.py`, `mut_fix.sh`, `close5_fix_body_plant.py` and `close5_fix_body_plant_excluded.py`
(the re-checker's two tools, one comment line added).

### Budgets on the candidate

`budgets.py` exit 0, **583 PASS, 5 WARN, 0 FAIL** (was 572): 11 new lines (one per new part, and the B205 line); two lines
changed their counts ("120 parts covered, 656 text values and 166 other values"; "336 exclusions"); the other 575 check lines
byte for byte as before. `budgets.py` `161860a3...` (262,596 bytes; was `1936715e...`, 255,661), `budgets-report.txt`
`04c2e479...` (78,722 bytes; was `48bfedc6...`, 76,892).

### Files and expected results changed in this bundle

`design.diff` re-made against the untouched base (`diff -ruN -x '*.revB.*' base/robot/design robot/design`): 8 files (the same
list), 773,108 bytes, sha256 `2f0bc504...` (was `42d53677...`, 755,398); `logs/design_diff_test.log` reproduces the tree.
`REGENERATE.md`: the two hashes and byte counts, 583 PASS, a dated section. Fresh copy of the official tree, every bundle in
the order of `../LANDING.md` with the commands of the guides (heavy mind steps not repeated, nothing they read changed):
`logs/close5_fix_body_fresh_proof.log`, 19:23 to 19:25 UTC. Guide lines that follow: `logs/close5_fix_body_guide_changes.md`.

### Checks loosened

None. No exclusion was added; 11 names left the exclusions (the ten newly covered parts and decision 27, which was already
covered) and `brain_heartbeat` was split out onto a line of its own with a narrower reason. No limit, speed, time budget or
movement changed; the spec is byte-identical.

### Deferred

- B206 (a few typing mistakes still stop `budgets.py` with a Python error instead of a FAIL line; it still exits 1): not a text
  or test change, so left for the next round that touches `budgets.py`: give `confirmation_valid_s`, `retention.journal_days`,
  `retention.undelivered_message_days`, an open decision that is not text, and a new part without `group` the same kind of
  type check as B103.
- The "Deferred" entry of the close5-body section on the documents bundle is closed: that bundle was re-made twice since
  (`../docs/REPORT.md`).
