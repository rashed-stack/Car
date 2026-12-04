# Verdicts on the poses lane (Q16, Q19, Q23)

Independent verifier. I did not write the lane's decisions; I tried to prove each one wrong.
Nothing here ran on hardware. Every figure below comes from the 3D model, the simulator or the package tests,
run in my own private copy (scratchpad `revc-mind/verify-poses/`). No real model was called. Spend: USD 0.
I did not edit any lane file, any spec file or any package.

## Short answer for the founder

- The lane's main finding is real. I measured it myself: inside the head, the head-pitch motor and the head-roll
  motor are 0.09 mm apart at 33 degrees of look-up and touch at 35. Lowering the limit to 29 degrees (0.61 mm) is right.
- The knock figures are right. I re-ran the 3D model and the simulator and got the same numbers.
- "Working" can keep its designed downward look. That is right.
- But the package is not ready to merge as it is. Five things must be fixed first (table "What must change").
  The biggest: with this patch the spec's own budget check fails (1 failure), and the integration plan,
  as written, would make another check fail.

## 1. Does the patch apply?

| Check | Result |
|---|---|
| `apply_patch.py --check` on the current `rev-c/spec.json` (sha256 3369e292..., the same file the lane used; unchanged at 13:00 UTC) | CHECK OK, 19 operations (13 set, 6 add) |
| On the official revision B `design/spec.json` | Refused at operation 3 (summary text). Expected: this is a revision C patch |
| Together with `ctrl.patch.json` and `sec.patch.json`, either order | All apply. Result sha256 c042122f... is the same as the lane's |
| Operations that no longer apply | None today |
| `poses_master_spec_edits.md` E-1 to E-8 "Find" texts in the candidate MASTER_SPEC.md | Each found exactly once |
| The four diffs (`expressions.diff`, `poses_firmware.diff`, `poses_protocol.diff`, `poses_brain.diff`) | All dry-run clean on the real tree and apply in my copy |

## 2. Their figures next to mine

| What | Lane | Mine | Agree? |
|---|---|---|---|
| Gap between head-pitch and head-roll motor cases, by head pitch (mm) | 0: 4.00; -28: 0.78; 29: 0.61; 30: 0.44; 32: 0.14; 33: 0.09; 35: 0.00 | 0: 4.00; ±20: 1.99; ±25: 1.26; ±28: 0.78; ±29: 0.61; ±30: 0.44; ±32: 0.14; 33: 0.09; 34: 0.03; 35: 0.00; overlap 0.35 mm3 at 41 | yes, exactly |
| Does that gap depend on head turn or roll? | no | no (checked head turn 0 and 148, roll -18 to 18) | yes |
| Look-up limit at 0 / 90 / 148 degrees of turn | 29 / 13.25 / 3.1 | 29 / 13.25 / 3.1 | yes |
| New line stays under the line the mechanical lane checked (33 - 0.2 x turn) | yes | yes: 29 - 0.175 x turn is lower whenever the turn is under 160 degrees; the turn stops at 148 | yes |
| Knock: N1 at first touch on a flat surface, head 28 degrees | 71.95 | 71.954 | yes |
| Knock: N1 with the tip 25 mm above, head 28 | 61.06 | 61.058 | yes |
| Knock: tip ahead of the robot's origin, head 28 / 32 | 160 / 166 mm | 159.7 / 166.1 mm | yes |
| Knock: tip at N1 73 (the spine's hard stop) | about 2.5 mm below a flat surface | 2.2 mm below | yes (rounding) |
| Knock: tip speed towards the surface at 10 deg/s | 22 to 24 mm/s | 24.4 at the start of the slow phase, 21.2 at contact, 20.9 at N1 73 | nearly: the low end is 21, not 22. Both under DYN's 25 mm/s |
| Head-pitch motor load from an 8 N tip force, head 32 / 28 | 0.09 / 0.038 N-m | 0.090 / 0.0385 N-m | yes |
| Simulator knock, head 28: worst impact / held force (limits 12 / 8 N) | 8.42 / 7.74 N | 8.419 / 7.742 N; a surface 10 mm low: 0 N (miss) | yes |
| limits.json changes from the patch | 4 fields: H2 max 3300 -> 2900, slope 200 -> 175, knock H2 3200 -> 2800, knock approach 1000 -> 1100 | the same 4, byte-identical file; reflex and brain-lost figures unchanged | yes |
| gen_limits refuses a bad spine pose | knock at 30 refused | knock at 30 refused; look_up 33 refused | yes |
| gen_headers stops a stale limits.json | yes | yes, both ways (3300 against 2900 and 2900 against 3300) | yes |
| Firmware tests | 130 of 145, the same 15 fail with and without the patch, "all control lane" | 130 of 145, the same 15 names. But inside one of them (k9 envelope vectors) four head-pitch sub-cases now fail because of THIS patch | partly: see change C4 |
| Brain look clamp | 3168 requests, 0 outside | 30,000 random requests from random start points, 0 outside the envelope, 0 outside -28..29 | yes |
| Brain tests (test_body, test_tools) | 55 of 60; the 5 failures are not about the head | 55 of 60, same 5 names | yes |
| Spec budget check (`budgets.py`) | not reported | FAIL, 1 failure: "look tool angles equal the head joint ranges: yaw -148..148, pitch -28..29" (without the patch: PASS) | no: see change C1 |
| Every persona, brain and clip frame inside the new envelope | yes; highest look-up 15 / 12 / 13.2 degrees | yes; 15 / 12 / 13.18. One exception that is expected: persona full_privacy is the spine's tuck, outside the envelope by design (the brain sends POSTURE tuck, not these frames) | yes |
| Pose check on the 3D model: 235 cases, all free; worst gaps 0.61 mm inside the head, 2.48 mm head to neck, 3.14 mm in the tuck | lane | Not re-run (about 2 hours of CAD time). I re-measured the inside-head gaps and the knock geometry above, which are the figures that matter for the decisions | not repeated |

## 3. Verdicts

| Id | Status | Evidence | Exact change required |
|---|---|---|---|
| Q23 (head pitch band -28 to 29 - 0.175 x turn - roll/2; spine poses inside it; spec_checks) | change-needed | The measured gap, the new line and the generator checks are all confirmed (section 2). The decision itself is sound. But as shipped it breaks the spec's own budget check, mis-states which firmware failures are its own, and its integration plan would fail a check. | C1, C2, C4 and C5 below. Nothing in the envelope figures needs to change. |
| Q16 (knock at head 28, approach 11 degrees of N1, DYN's 0.40 N-m and 25 mm win) | change-needed (small) | Every knock figure reproduced: N1 71.954 / 61.058, tip 159.7 mm, simulator 8.42 / 7.74 N, motor load 0.0385 N-m. The firmware really drives N1 only to 73 and stops there with "missed" (motion.cpp, knock case), so the "harmless miss" claim is true. Two problems: (1) both this patch and `ctrl.patch.json` apply, so a merged spec carries two approach figures (`knock.approach_n1_deg` 11 and `knock.firmware_figures.approach_n1_deg` 10); (2) the held force is 7.74 N against an 8 N limit, a margin of 0.26 N (3 percent) in a model whose head mass at the tip is marked "unverified", and the lane never says the margin is thin. | C3 below; in POSES.md section 3 and the founder file, write "tip speed 21 to 24 mm/s" (not 22 to 24) and add: "the held force is 7.74 N against 8 N, only 0.26 N of margin, in a simulation with an unverified head mass; the force plate at the safety week must confirm it". |
| Q19 (option a: "working" keeps -25 / -28; brain copy back to -25 / -28; full_privacy one frame at N1 -38) | change-needed (text only) | -28 is inside the band with 0.78 mm inside the head (confirmed). Brain and persona frames all inside the envelope (my frame check). The one-frame full_privacy matches the spine's tuck (-38, -20, 148, -20) and the old N1 -40 frame was the bill-on-tail pose. But `expressions.diff` keeps the persona note "Head turns back first, then the neck folds into the felt pocket", which is now false: the single frame moves all joints together in one straight line. | In `expressions.diff`, persona full_privacy "note": replace "Head turns back first, then the neck folds into the felt pocket." with "The head turns back while the neck folds into the felt pocket, in one straight move (the spine's POSTURE TUCK)." |
| X1 Look clamp (no brain code change) | change-needed (test text only) | True: the brain clamps into the envelope it reads from limits.json, and its revision B clamp switches off when the spec revision starts with "C". 0 of 30,000 outside. But `poses_brain.diff` carries two wrong sentences: the comment says the limit at 100 degrees of turn is "9 (C)"; the real value is 11.5 (29 - 17.5), which is what the test computes. The docstring still says "0.2 x \|H1\|". | In `poses_brain.diff`: comment "13 (B) / 9 (C) deg" -> "13 (B) / 11.5 (C) deg"; docstring "H2_max_base - 0.2 x \|H1\|" -> "H2_max_base - H2_per_abs_H1 x \|H1\| (0.2 at revision B, 0.175 at revision C)". |
| X2 Single source (envelope and spine poses written once; persona/expressions.json the one authored copy) | change-needed | The rule text is fine and the generator and header checks work (tested both ways). But three copies still exist after the patch: the brain's own expressions file, the brain's `head_pitch_rev_b` range and `integration/collision_free.json`. The lane says so for the first; the brain loader and the cross_check comparison are "described, not written". | Keep the spec rule, but in POSES.md section 5 and the spec `single_source` text say plainly: "today the brain still keeps its own expressions file and its revision B range, and integration keeps collision_free.json; the loader and the comparison are not written yet". Add both to the brain and integration owners' to-do list. |
| C1 budgets.py fails with the patch | change-needed | `budgets.py` compares the look tool's angles with the joint table (hard range H2 -30..35, H1 -150..150). The patch sets the look tool to -28..29 and yaw -148..148, so the check fails (1 failure; PASS without the patch). The lane ships no budgets diff. | Ship `poses_budgets.diff`: the check "look tool angles equal the head joint ranges" becomes "look tool angles equal the envelope's H1 range and its H2 band" (yaw `envelope_deg.H1`, pitch `envelope_deg.H2`). Re-run budgets: RESULT must be PASS. |
| C2 integration plan would fail cross_check | change-needed | POSES.md section 2 says that with `collision_free.json` set to -2800..2900 for revision C, `cross_check.py head_pitch` "then passes". It does not: that check also compares the brain's `tool_defaults.json` `head_pitch_rev_b` (-20..22.5) with `collision_free.json` and gives FAIL when they differ. Also `e2e/run_e2e_revb.py` applies `collision_free.json` without looking at the revision. | Rewrite the integration item: (a) `collision_free.json` -> H2 -2800..2900, revision "C", source the gap map; (b) `cross_check.py head_pitch` compares the brain's `head_pitch_rev_b` only while the spec revision starts with "B"; (c) the e2e `outside_bits` uses the file only when its revision matches. State it is not written or tested. |
| C3 knock figures clash with the control lane | change-needed | Both patches apply; the merged spec would hold 11 (this lane, measured) and 10 (`ctrl.patch.json`, worked out from time). The `gen_limits.py` regex hunk is identical in both lanes' diffs and must be applied once. The control lane's verifier asks for the same fix. | At merge: keep 11 at `safety_limits.knock.approach_n1_deg`; drop `firmware_figures.approach_n1_deg` and `approach_basis` from `ctrl.patch.json` (or set them to 11 with the basis "measured on the 3D model"); reword the control lane's `reach_rule` to "refused when the surface is more than 10 mm above the reach; a surface more than about 2 mm below is a miss (reach_band_mm)"; apply the shared gen_limits hunk once. |
| C4 firmware failures mis-attributed | change-needed | POSES.md says all 15 firmware failures are "revision B speed and checksum figures owned by the control lane". Inside `k9_envelope_vectors`, four head-pitch sub-cases fail because of this patch (for example `env_h1_max_h2_at_coupled_limit`: violation 32 (H2 too high), expected 0): `protocol/vectors.json` still holds the old 33 / 0.2 line. Regenerating it is blocked today: `gen_vectors.py` stops on the candidate limits (`range_wheel_move_yaw_over_cap`, the control lane's area). | In POSES.md section 2 write: "k9 envelope vectors also fail on four head-pitch cases from this patch; protocol/vectors.json must be regenerated after the control lane fixes gen_vectors.py, and the two tests that pin the limits checksum must take the new value". Add both to the merge to-do list. |
| C5 the mechanical lane's text says the end stops are clear | change-needed | `rev-c/CHANGES.md` C-3 and MECH.md say the head pitch joint is free from -30 to +35 with "about 0.5 mm real gap at the end stops". That gap was measured between the neck top and the head. Between the two motor cases I measure 0.44 mm at -30 and 0.00 at +35. The joint table still gives the hard range -30..35 (soft range -28..33), so the servo's own stop at 35 is a touch. The lane's E-1 edit says this for MASTER_SPEC, but nothing asks the mechanical owner to fix CHANGES.md or the joint range. | Add a merge note to POSES.md addressed to the mechanical owner: "CHANGES.md C-3 residual risk: replace 'about 0.5 mm real gap at the end stops' with '0.44 mm at -30, 0.00 mm at +35 between the H2 and H3 servo cases (verifier min_gap); commanded pitch is held to -28..29'; and decide whether the H2 joint range in the joint table should become -30..31 (soft -28..29) or the parts move (founder option 3)". |
| X3 cost and mass | sound | This lane changes no part. The only hardware step is the week-2 neck rig check, which is already planned. Founder option 3 (moving a motor about 1 mm) is not chosen and is correctly left to the mechanical owner. | none |

## 4. Can it be built? (by package)

- **protocol:** yes. `gen_limits.py` with the diff makes a limits.json byte-identical to the lane's and refuses bad
  poses. The regex hunk is shared with the control lane (C3).
- **firmware:** yes. The build passes with the stricter `spec_checks`; one test value changes (H2 30 -> 28, because 30
  is now refused, as intended). Breaks: the k9 envelope vectors until `vectors.json` is regenerated, and the two
  checksum-pinning tests (C4).
- **brain:** yes, no code change. The clamp already reads limits.json and turns off its revision B clamp at revision C.
  Two tests change (X1 text fixes). The brain's knock note no longer copies figures.
- **persona:** yes. `validate_expressions` and `check_skills` pass. The manifest hash test (i13) fails until the
  manifest is re-frozen; it already failed for another reason. The lane says so.
- **integration:** not written. As described, it would fail (C2).
- **spec budgets:** fails until C1 is shipped.

## 5. Promises

| Promise | Touched? | Verdict |
|---|---|---|
| Brain lost: robot safe within 1,500 ms | Q16 and Q23 touch neck poses only. limits.json reflex and brain-lost figures are unchanged (only 4 fields change). The knock head is 4 degrees closer to rest, so its return is shorter, not longer. | not weakened |
| Stop rules | The firmware knock code is unchanged: it stops at N1 73, lifts, returns to rest on any early end. A refused pose now stops the build instead of running. | not weakened (slightly stronger) |
| Edge margins | Nothing about wheels, cliffs or edges changes. | not touched |
| Privacy crest | full_privacy changes only its neck frames and one reference line; the lights, the microphone LED and the crest fields are unchanged. The brain still uses POSTURE tuck. The tuck now leaves 3.14 mm instead of putting the bill on the tail. | not weakened |
| "Never pays" | Not touched. | not touched |
| Owner versus guest | The look and knock tools keep their rules; only their angle figures change. | not touched |

## 6. Are the sentences true?

- True and checked: the gap table, the new line, the knock geometry and forces, the clamp behaviour, "nothing ran on
  hardware", "I did not re-run keepout.py", "the diffs are not applied".
- Not true as written: "the same 15 fail ... owned by the control lane" (C4); "cross_check head_pitch then passes"
  (C2); "tip 22 to 24 mm/s" (21 to 24); the brain test comment "9 (C)" (11.5); the persona note "Head turns back
  first" (Q19).
- Missing: the thin held-force margin (Q16), and that the joint table's hard stop at +35 is itself a touch (C5).
- The founder file is fair and plain. Its statement "a 0.09 mm gap will very likely rub" is a judgement, not a
  measurement; the file also says the model draws the motors as sharp boxes. That is honest.

## 7. What is missing

- Every Q in the lane (Q16, Q19, Q23) has a decision.
- Review findings carried to these Q ids (REVIEW_REPORT.md): P-10 (proposal Q23, Q16), B14 (partly, Q19 and Q16),
  I-1 (partly, Q19, Q16 and Q23). B14 is answered (brain clamp off at C, persona and brain back to -25/-28, knock 28).
  P-10 and I-1 are answered only on paper: their checks live in integration (`cross_check.py head_pitch`,
  `collision_free.json`, the paid `look_outside` scenario), which the lane did not write, and its description would
  fail (C2). The paid `look_outside` run was not repeated at revision C by anyone.
- Q23's "the pinned checksum in two firmware tests will change": stated, not done (C4).
- Hardware cost or mass: none needed (X3).

## 8. What I did not do

- I did not re-run the lane's 235-case pose check (about 2 hours of CAD time). I re-measured the inside-head gaps and
  the knock geometry, and checked every frame against the envelope with the protocol's own envelope function.
- I did not re-run the mechanical lane's `keepout.py` sweep. I checked by arithmetic that the new line lies under the
  line it checked.
- I did not run the paid end-to-end scenarios. No real model was called (USD 0).
- Nothing ran on hardware.
