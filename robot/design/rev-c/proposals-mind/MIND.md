# MIND: the brain-side patch for revision C

Reconcile lane, 2026-12-04. This joins the three brain-side lanes (control `CTRL.md`, poses `POSES.md`, security
`SEC.md`) into one spec patch, `mind.patch.json`, after their verifiers (`CTRL-verdicts.md`, `POSES-verdicts.md`,
`SEC-verdicts.md`).

Nothing here has run on a robot. Figures come from simulation, the 3D model, the packages' own tests run on a
computer, or arithmetic.

## 1. In short

- **One patch, 92 operations** (42 set, 50 add, 0 delete): control 29, then poses 20, then security 43.
  `python3 design/rev-c/tools/apply_patch.py --check design/rev-c/spec.json design/rev-c/proposals-mind/mind.patch.json`
  gives `CHECK OK: 92 operations` on the candidate as it is now (sha256 `6d1f8b71...ad3e5d`).
  Patch sha256 `1d56d708...92db9e`.
- **One value re-based.** The other team moved the candidate while the lanes worked: the knock impact force went from
  8.14 N to 8.12 N. The poses lane's knock-force operation was refused on that; it now starts from 8.12 N, and its new
  value was simulated again on the current candidate (section 4).
- **Every verifier item is answered** (section 3): 37 change-needed or wrong items (control 14, poses 10, security 13), all fixed in the lane files. None
  was found mistaken.
- **budgets.py:** candidate PASS (387 PASS, 4 WARN). Candidate plus mind patch with today's budgets.py: FAIL 2, both
  expected (old checks). With `mind_budgets.diff`: PASS, 391 PASS, 4 WARN, 0 FAIL.
- **Package tests** (candidate "C" against candidate plus mind patch "C+M", same package code): every extra failure is
  expected (a test or a generated file that still holds revision B or older revision C figures). No test shows a
  conflict between the decisions. Section 5.
- **Ten founder questions**, each with a safe default already in the patch: `FOUNDER_DECISIONS_MIND.md` (M-1 to M-10,
  `open_decisions` entries 24 to 33).
- How to put it into the packages: `APPLY_MIND.md`.

## 2. The 31 proposals

"Package work" is what the code still needs; none of it is written here except the diffs named. "Test" is the test
that proves the decision once the work is done. Paths are spec paths; "+" means added, the others are changed.

### Control (15)

| Q | Decision | Spec paths | Package work | Test that proves it |
|---|---|---|---|---|
| Q1 | Accept with changes. A loop is late when its mean over 20 ticks is above 7 ms, or one gap is above 15 ms. Cliff sensors read on a 10 ms time base | +realtime_controller.loop_timing | firmware: `evidence-ctrl/q1_window_rule.diff`; cliff read timing in rp2350_hal; protocol 14.1 | firmware `ctrl_q1_late_rule_by_period` (6.5 ms never faults; 8 ms faults after about 152 ms); readings at most 14 ms apart at a 7 ms loop |
| Q2 | Accept with a bound. A sit is done only when the hips are measured there; motors off at the latest after 500 ms with no progress or 10 s after the planned arrival | +safety_limits.posture.sit_done_rule, sit_arrive_margin_ms, sit_no_progress_ms, sit_give_up_ms | firmware sit logic; protocol 13.1 | a frozen hip gives motor enable low within 0.8 s of the planned arrival; a 5 deg/s hip still arrives (8,245 ms) |
| Q3 | Accept, bench-gated. Wheel speed off by more than 50 mm/s for 200 ms raises WHEEL_BUS | +safety_limits.wheels.speed_plausibility | firmware wheel check | firmware test with a stuck wheel; bench check for false trips |
| Q4 | Accept with changes. A sensor that does not update for 2 readings (20 ms) is "no reading"; the cliff reflex runs first | +safety_limits.cliff.stale_reading | firmware; `fix_p14_*` tests change | firmware test: frozen cliff reading stops the wheels at once; bench gate on false stops |
| Q5 | Accept with changes. Back-off by pose: seated 0, standing 20 mm, tall 0, only inside the retrace allowance | +safety_limits.cliff.backoff_by_pose_mm, +backoff_rule, cliff.action | firmware back-off | firmware test per pose; no back-off after a stern stop |
| Q6 | Accept. Hips wait for the wheels to stop before a posture change | +safety_limits.posture.hips_wait_for_wheels | firmware | firmware test: posture command while rolling waits |
| Q7 | Accept the body lane's figures: approach 25 mm (11 deg of N1), torque cap 0.40 N-m | +safety_limits.knock.firmware_figures | firmware knock profile; gen_limits carries the 11 deg | `limits.json knock_approach_cdeg` 1100; firmware knock test |
| Q8 | Accept; hardware change. The stop-button sense moves to the normally-closed contact (0 to 2 USD, to be quoted) | safety_limits.stop_button, +open_decisions (M-2) | firmware build option `RISHA_STOP_SENSE_NC`; BOM only once quoted | bench: a cut sense wire reads "pressed" |
| Q9 | Accept. A per-sensor "stale" bit in SIM_INPUT, host build only | none (protocol only) | protocol SIM_INPUT | differential scenario with a stale sensor |
| Q10 | Founder decision, safe default. Prototype: update only with BOOTSEL held, shell opened. Production: signed boot, our key only, for the spine | safety_limits.firmware_update, +open_decisions (M-1) | factory key step; none in today's code | on the chip, at the bench: an unsigned image does not boot (not tried) |
| Q11 | Accept. A transmit queue that cannot drain for 100 ms counts as link loss | +safety_limits.brain_heartbeat.transmit_blocked_ms, +transmit_rule | firmware link; protocol | firmware test: blocked transmit sits the robot like a lost heartbeat |
| Q12 | Accept with changes. Hips and hub motors get up to 500 ms for their first answer, then the 50 ms silence rule | +realtime_controller.power_up_grace | firmware grace ends at each device's first answer | `fix_p08_r23_*` expects about 350 ms |
| Q21 | Accept with changes; budget rebuilt, 1.5 s promise kept. 100 ms detection + 100 brake + 958 hips + 200 motors off + 42 ticks = 1,400 ms. Simulated worst case 1,288 ms at a 7 ms loop | safety_limits.brain_heartbeat.sit_budget_ms (+brake_from_highest_wheel_speed, +tick_allowance, total, +basis, +total_terms, +simulated_worst_ms), deadline_basis, +lost_after_heartbeat_periods | firmware must refuse WHEEL_* in TALL and enforce the arc rule first; budgets.py (in `mind_budgets.diff`); gen_limits (in `mind_protocol.diff`) | `test_ctrl_revc.ctrl_brain_lost_sweep_*` every case at or under 1,400 ms; integration `brain_lost.py` |
| Q22 | Accept. A second checksum over every figure the spine acts on; on a mismatch the brain refuses all motion | +realtime_controller.limits_checksum | protocol LIMITS_EXT, HELLO_ACK field; firmware; brain link.py | `cross_check limits_outside_crc` 100 percent in every group (today 0 of 12, 16, 37, 9 in four groups) |
| Q24 | Accept, host build only. Stall, torque cap, light state, stop kind, slope flag, retrace allowance visible to the differential test | +realtime_controller.host_build_telemetry | protocol: SIM_INPUT bits, new SIM_STATUS message | differential scenarios read each field |

### Poses (3)

| Q | Decision | Spec paths | Package work | Test that proves it |
|---|---|---|---|---|
| Q23 | Accept with changes (founder M-3). Head pitch band -28 to 29 deg minus 0.175 x turn; every spine pose inside it | safety_limits.neck_head_keepout.envelope_deg (H2, H2_max_base, H2_per_abs_H1), summary, +head_clearance, +single_source, postures_outside; expressive_poses_deg.look_up, _basis; +open_decisions (M-3) | `mind_protocol.diff`, `poses_firmware.diff`, `poses_brain.diff`; integration collision_free.json | limits.json env_h2_max_base_cdeg 2900, slope 175; firmware gen_headers refuses an older limits.json; posecheck gap at least 0.61 mm |
| Q16 | Accept with changes. Knock holds the head at 28 deg (was 32); approach 11 deg of N1; forces 7.74 N held (limit 8), 8.39 N impact (limit 12) | expressive_poses_deg.knock, safety_limits.knock.pose, +approach_n1_deg, +tip_speed_basis, +reach_band_mm, contact_forces_N knock row simulated_N (re-based), body_tools knock limits | gen_limits; firmware knock profile; force plate in the safety week | `sim/exp_revc.py knock` at H2 28 (done here); force plate on hardware (not done) |
| Q19 | Accept option (a). "working" keeps -25 and -28 deg head-down frames; full_privacy moves in one straight move | body_tools look args and limits, +expression_rules | `expressions.diff` (persona and brain copies); brain to load one copy | persona validate_expressions; brain `test_tools::test_look` with `poses_brain.diff` |

### Security and privacy (13)

| Q | Decision | Spec paths | Package work | Test that proves it |
|---|---|---|---|---|
| Q25 | Accept with changes (founder M-5). Comfort devices (lights, scenes, climate, media, blinds) for guests only if the owner allows; locks, alarms, garage, gates, cameras owner only | brain.policy_defaults.guests, +house_controls, brain.mode_notes[3], audience.secondary, +open_decisions | brain policy by device class; scenes; name calls; persona lines | `cross_check guest_house_controls`: guest switch off 0 of 16, on 5 comfort only |
| Q26 | Accept (a) (founder M-4). Confirm only during the owner unlock, by a 1 s crown hold or the paired phone; locks and alarms phone only; the question says account, count, cost, undo | brain.policy_defaults.confirmation_prompt, +confirmation, demonstrations[4].script, brain.mode_notes[5], +open_decisions | brain confirm path; persona six lines | `cross_check confirm_question`; "yeah sure" from an unknown voice no longer approves an email |
| Q17 | Accept with changes. The connector table is edited only on the paired local page, stored where the agent cannot write; money fields by whole name and money-looking values | brain.policy_defaults.sensitive_tools, +connector_table, brain.processes[setupd].unix_user, brain.unix_users | brain policy; systemd unit and polkit rule for `mcp` | the four money cases ask or deny; three ordinary tools stay unlocked |
| Q27 | Accept with changes (was "wrong", fixed). First phone pairs at the robot; later phones need approval on a paired phone; clearing all pairings at the robot is a factory reset; fingerprint on the eye only | brain.processes[setupd].job, +brain.local_page, +open_decisions (M-10) | setupd pairing, TLS, reset | pairing tests in brain; browser behaviour not tried |
| Q28 | Accept with changes, no new hardware. Encrypted data partition, key wrapped by the computer's one-time key | +brain.secrets_at_rest, brain.memory[0], brain.no_brick[1] | OS image, factory steps | on hardware: card moved to another computer is unreadable (not tried) |
| Q29 | Prototype: radio code removed and checked; production: radio-less part with a bench gate and fallback | realtime_controller.other_controllers[0], electronics.processor_count, electronics.radio, +electronics.eye_board_radio, bom_production_estimate.lines[5].line | eye firmware build; bench proof | build check that no radio code links; bench gate |
| Q30 | Charge only on the stern USB-C; service over the network; internal pads need the shell opened | electronics.connectors[3].type, controls_and_ports[5].note, +electronics.service_access | none in code; harness | bench: a computer on the stern port sees no device |
| Q13 | Accept with changes (founder M-6). Journal 90 days, forgotten notes restorable 7 days (never less), audit 30 days | +brain.retention, +open_decisions | brain app defaults, audit redaction, persona PRIVACY.md | `test_fix_review_app` with the new figures; undo below 7 refused |
| Q20 | Accept with changes. A truthful sentence and a box text on what is sent where | brain.memory[2], +brain.privacy_notice, body_tools see limits | persona product facts | banned overclaim phrases: 0 (verifier ran it) |
| Q18 | Accept with changes (founder M-9). Every owner-mode session announced and violet; camera only after a crown hold; chime per photo | brain.mode_notes[4], +brain.owner_mode_body, demonstrations[3].needs, body_tools see limits, +open_decisions | remove `--local-console`; chime; persona | `test_app_mcp_stdio` without the console flag; remote camera refused before a hold |
| Q15 | Drop the developer switch from product mode (founder M-7) | +brain.developer_tools, brain.mode_notes[5], +open_decisions | remove `developer_switch` (Policy, RishaApp, tests, API.md) | the six tests that used it are rewritten; printing the API key needs owner mode |
| Q14 | Accept with changes. "Slow" is fixed: 75 mm/s, 25 mm/s reverse, 25 deg/s on the spot, 15 deg/s in an arc | body_tools[go].args.pace | brain `Body._speed_for` | `test_body.py` slow-pace test (changes by design) |
| Q31 | Option (b) (founder M-8). Guests may leave a message and say "forget me"; offline recall and notes for the unlocked owner only | +brain.policy_defaults.guest_memory, brain.offline, +open_decisions | brain guest calls; offline grammar | `cross_check guest_memory`; guest "remember" offline refused |

## 3. Every verifier item and its answer

All "change-needed" and "wrong" items were made in the lane files (`ctrl.patch.json`, `poses.patch.json`,
`sec.patch.json` are rewritten by `evidence-reconcile/reconcile_lanes.py` from the lanes' originals in
`evidence-reconcile/lanes-before/`; the text files are edited in place). Items marked "sound" needed nothing.

### Control (`CTRL-verdicts.md`)

| Item | Verdict | What was done |
|---|---|---|
| Q21 | change-needed | `brake_from_floor_confirmed_cap` (90) kept, not deleted (the body side's sim reads it); `total_terms` names the four terms; `lost_after_missed_beats` renamed `lost_after_heartbeat_periods` (2 periods of 50 ms = 100 ms); `deadline_basis` reworded; the basis gives the TCP tall-arc figure (1,403 to 1,412 ms, before the arc rule) |
| Q1 | change-needed | `loop_timing.why` says what was simulated and what is arithmetic; `cliff_sampling_rule` added (10 ms time base) |
| Q2 | change-needed | the sit now has a bound: `sit_no_progress_ms` 500, `sit_give_up_ms` 10,000 |
| Q4 | change-needed | `stale_after_readings` 2; the "why" sentence corrected; bench gate; depth cross-check named (P-14) |
| Q7 | change-needed | one approach figure, 11 deg, at `knock.approach_n1_deg` (poses lane); `firmware_figures` no longer has its own; `reach_rule` reworded |
| Q8 | change-needed | cost 0 to 2 USD, to be quoted; BOM unchanged until then; founder question in `open_decisions` (M-2) |
| Q10 | change-needed | "shell opened"; RP2350 facts marked "from memory"; founder question named (M-1); `no_brick` promise left as is |
| Q24 | change-needed | the light state moves to SIM_STATUS, a new message |
| Q3, Q5, Q6, Q9, Q11, Q12, Q22 | sound | nothing |
| X1 founder file | change-needed | `ctrl_founder.md`: simulation-only wording, F-1 scope, cost range, Q2 note |
| X2 MASTER_SPEC edits | change-needed | edits 1, 2, 4, 5, 7, 8, 10, 12, 13 fixed; edit 14 withdrawn |
| X3 knock clash with poses | change-needed | one figure (11 deg) in the poses lane's key; gen_limits regex hunk applied once (`mind_protocol.diff`) |
| X4 sim breakage | change-needed | the delete is dropped, so `sim/exp_glide.py` keeps working; no sim change needed |
| X5 review leftovers | change-needed | P-14 (depth cross-check) named in `stale_reading.depth_cross_check`; still an open point (section 6) |
| X6 hardware cost and mass | change-needed | Q8 stated as 0 to 2 USD and up to 2 g, not in the BOM until quoted; Q10 button about 0.10 USD |

### Poses (`POSES-verdicts.md`)

| Item | Verdict | What was done |
|---|---|---|
| Q23 | change-needed | `head_clearance.joint_end_stops` gives the end-stop gaps; `single_source.today` says which copies remain |
| Q16 | change-needed (small) | `tip_speed_basis` 21 to 24 mm/s; knock forces re-simulated on the current candidate (7.74 / 8.39 N); the held margin (0.26 N) is stated |
| Q19 | change-needed (text only) | `expressions.diff` full_privacy note: one straight move |
| X1 look clamp | change-needed (test text) | `poses_brain.diff` comment "13 (B) / 11.5 (C) deg"; docstring names the slope (0.2 at B, 0.175 at C) |
| X2 single source | change-needed | `single_source.today` lists the copies that still exist |
| C1 budgets.py fails | change-needed | `mind_budgets.diff` compares the look tool with the envelope: PASS (measured) |
| C2 integration plan | change-needed | POSES.md integration item rewritten (revision-aware cross_check); not written or tested |
| C3 knock clash with control | change-needed | same as control X3 |
| C4 firmware failures mis-attributed | change-needed | POSES.md says which firmware sub-cases this patch breaks and why (section 5 here) |
| C5 end stops not clear | change-needed | gaps 0.44 mm at -30 and 0.00 mm at +35 written into `head_clearance.joint_end_stops`; merge note for `CHANGES.md` C-3 (the other team's file) |
| X3 cost and mass | sound | nothing |

### Security (`SEC-verdicts.md`)

| Item | Verdict | What was done |
|---|---|---|
| Q27 | **wrong** | the hole (a visitor could clear pairings and become owner) closed: later phones approved on a paired phone, clearing all pairings is a factory reset that erases data first; fingerprint on the eye only; browser behaviour marked untried |
| Q25 | change-needed | scenes comfort only if every device is; name/area calls resolve to exactly one comfort row; offline sentence; tests named |
| Q26 | change-needed | the confirm hold inside the confirm ring does not wake; the "never possible" clause removed from `phone_only`; the persona lines listed |
| Q17 | change-needed | whole-name money fields; money-looking values; `mcp` launcher (systemd template unit and polkit) named |
| Q28 | change-needed | `brain.memory[0]` on the encrypted partition; enrolling an owner key erases the data key slots first; factory steps |
| Q13 | change-needed | undo never under 7 days |
| Q20 | change-needed | box text and the visiond note fixed |
| Q31 | change-needed | `brain.offline` owner-only recall and notes; guest messages outside the prompt; "forget me" never on the owner's name |
| Q29 | change-needed | bench gate, memory arithmetic, fallback, USD 28 marked unverified |
| Q30 | change-needed | one text with the control lane ("shell opened") |
| Q18, Q15, Q14 | sound | nothing; Q14 merge note on `CHANGES.md` line 205 for the other team |
| X1 founder file | change-needed | `sec_founder.md` decisions 1, 2, 3, 7 corrected (no code "printed on the card") |
| X2 MASTER_SPEC edits | change-needed | Q20, Q25, Q26, Q27, Q13, Q17, Q31 edits fixed; memory path and offline edits added; every find text found once in the candidate |
| X3 evidence, X4 review findings | sound | nothing |
| X5 hardware cost | change-needed | OTP provisioning, key ceremony and eye-driver proof listed as factory or bench steps, cost to be quoted |

No verifier item was judged mistaken; every one was made.

## 4. Conflicts settled and values re-based

| Conflict | Settled |
|---|---|
| Knock approach: control said 10 deg of N1, poses measured 11 | 11 deg, one key: `safety_limits.knock.approach_n1_deg`; the control lane's `firmware_figures` points to it. limits.json `knock_approach_cdeg` 1100 |
| The same gen_limits regex fix in the control diff, the poses diff and the other team's APPLY.md step 4 | applied once, in `mind_protocol.diff` |
| "hatch" (control) against "shell" (security) for reaching BOOTSEL | "shell opened" in both |
| Control Q10 against the spec's `brain.no_brick` owner-key promise | promise left word for word; the founder question M-1 decides whether it covers the spine (control edit 14 withdrawn) |
| Control deleted `brake_from_floor_confirmed_cap`, which the body side's sim reads | kept; no sim change |
| Three lanes each appended to `open_decisions` | appended in order control, poses, security: entries 24 to 33 = M-1 to M-10 |
| Light state: SIM_INPUT (control) against "spine output" | SIM_STATUS, a new host-build message |

**Re-base (1):** poses operation 14, `contact_forces_N[where=Bill tip during a knock].simulated_N`. The lane's "old" had
impact 8.14 N (and held 7.71 at 10 mm); the candidate now has 8.12 N (and 7.70), after the other team's mass change.
The "old" is now the candidate's value. The "new" value was simulated again on the current candidate in a private copy:
the same tool at H2 32 reproduces the candidate row (7.81 N held, 8.12 N impact), so the set-up is right; at H2 28 it
gives 7.74 N held and 8.39 N impact (the lane had 8.42 at the older mass). Logs:
`evidence-reconcile/knock_h2_28.log`, `knock_h2_32.log`, `revc_knock_h2_*.json`; list: `evidence-reconcile/rebase_log.json`.
No other "old" value had moved (ctrl and sec gave CHECK OK on the new candidate unchanged).

## 5. What was run, and the results

All runs in a private copy. "C" = the candidate spec; "C+M" = the candidate plus `mind.patch.json`; the package code is
the same in both unless a diff is named. Logs in `evidence-reconcile/runs/`.

**budgets.py** (not edited; the diff was applied in the private copy only)

| Spec | budgets.py | PASS | WARN | FAIL |
|---|---|---|---|---|
| C | as is | 387 | 4 | 0 |
| C+M | as is | 385 | 4 | **2** |
| C+M | with `mind_budgets.diff` | 391 | 4 | 0 |
| C | with `mind_budgets.diff` | 387 | 4 | 0 |

The two FAIL lines (expected; old checks): "brain-lost sit (brake + tall-to-sit + motor-enable off) inside the deadline:
1248 ms of 1500 ms" and "look tool angles equal the head joint ranges: yaw -148..148, pitch -28..29". The 4 WARN lines are
the candidate's own: Wade mass 2640 g, STS3250 at 12.6 V, keel interface awaiting approval, camera view under the bill.

**Protocol**
- gen_limits: today's generator refuses both C and C+M (knock sentence regex, a candidate issue). With
  `mind_protocol.diff`: runs. C+M differs from C in exactly: env_h2_max_base_cdeg 3300 to 2900; env_h2_per_abs_h1_permille
  200 to 175; pose_knock_cdeg and poses.knock_cdeg H2 3200 to 2800; knock_approach_cdeg 1000 to 1100;
  worst_case_reflex_sit_ms 1248 to 1300; worst_case_reflex_sit_hips_ms 1048 to 1058.
- gen_messages: runs on both.
- gen_vectors: **refuses both** ("speed_mm_s value 200 outside catalogue range [1, 180]"). Candidate issue.
- pytest: C 18 failed / 240 passed; C+M 19 failed / 239 passed. Extra: `test_named_poses_come_from_the_spec` (hard-codes
  knock H2 3200): expected.

**Firmware** (host build, ctest, 149 tests)
- C: 23 fail. C+M: 24 fail; extra `revb_envelope_guard_ends_joint_moves` (commands H2 30, now refused): expected.
- C+M with `poses_firmware.diff`: builds with the stricter spec checks; 23 fail, the same names as C. Inside
  `k9_envelope_vectors` (already failing on C) five head-pitch vectors also fail: stale vectors.json, expected.

**Brain** (pytest, 688 tests)
- C: 51 failed / 637 passed.
- C+M, brain unchanged: 60 failed / 628 passed. The 9 extra: 5 `test_codec_vectors::test_envelope_vector[env_*]` and
  2 `test_protocol_scenarios::scn_b_envelope_*` (stale vectors.json; for example the vector expects "H1 90 with H2 15
  accepted", but at revision C the band there is 29 - 0.175 x 90 = 13.25 deg, so it is refused, as decided), and
  `test_tools::test_look` and `test_names_descriptions_and_schemas_come_from_the_spec` (they quote the old look limits).
- C+M with `poses_brain.diff` and `expressions.diff`: 57 failed / 631 passed. The two `test_tools` failures are gone,
  and `test_body::test_look_is_kept_inside_the_envelope_and_says_so` (failing on C) now passes. What is left beyond C's
  set is the 7 stale-vector cases.

**Persona** (pytest, 35 tests)
- C: 3 failed; C+M unchanged: the same 3.
- C+M with `expressions.diff`: 1 failed / 34 passed. The 3 failures of C pass; the one left,
  `test_i13_r7b_manifest_verifies_and_catches_a_planted_change`, fails because the expressions file changed and its
  frozen hash must be re-made: expected.

**Conclusion:** every failure that C+M adds is a test or generated file still holding the old figures. None shows two
decisions in conflict. The remaining failures are the candidate's own (revision B speeds 200 and 250 mm/s, the 125 ms
brake, checksums, the generator regex, gen_vectors).

**Not run:** integration (`cross_check.py`, `brain_lost.py`, e2e), persona evals with a model, any hardware. The
package work listed in section 2 is not written, so its tests do not exist yet.

## 6. Open points

1. **gen_vectors is broken on the candidate** (a revision B speed of 200 mm/s in a vector). Until it is fixed,
   vectors.json cannot be regenerated, and the 7 brain, 5 firmware and some protocol envelope cases stay red. The other
   team's step.
2. **The brain-lost budget depends on firmware not yet written**: the spine must refuse wheel moves in the tall pose and
   limit arcs. Before that, a tall arc reached 1,403 to 1,412 ms over TCP (over the 1,400 ms budget, under 1,500 ms).
3. **Knock held force margin is 0.26 N** (7.74 of 8 N) in simulation with an estimated head mass. Force plate in the
   safety week.
4. **Depth cross-check (P-14)** for a frozen cliff sensor is named, not designed.
5. **Stop button BOM line** stays 22 USD until the normally-closed switch is quoted (0 to 2 USD more).
6. **Merge notes for the other team** (their files): `CHANGES.md` C-3 end-stop gap text (0.44 mm at -30, 0.00 mm at
   +35), and line 205 "pace halves them" should read "slow is 0.075 m/s, fixed".
7. **H2 joint range -30..31 against the 0.00 mm gap at +35**: the mechanical owner decides the range or a part move.
8. **Integration not written or tested** (collision_free.json, revision-aware cross_check, brain_lost.py at revision C
   caps).
9. **Q17**: a bare field named "value" is not caught by whole-name money matching; only money-looking values catch it.
10. **Eye driver radio-less part** (Q29): price and memory figures unverified; bench gate before production.
11. **Chip facts from memory**: RP2350 signed boot and one-time key behaviour, and the computer's one-time key (Q28),
    are not checked against datasheets here.
12. **Browser behaviour with a self-made certificate** (Q27) not tried on any phone.
13. **New budget checks** (heartbeat periods, stale readings, sit bounds, knock approach geometry, retention minimum)
    are described in `APPLY_MIND.md` step 2, not written into budgets.py.
14. The ten founder questions (`FOUNDER_DECISIONS_MIND.md`).

## 7. Files

| File | What |
|---|---|
| `mind.patch.json` | the spec patch (92 operations) |
| `ctrl.patch.json`, `poses.patch.json`, `sec.patch.json` | the fixed lane patches (each CHECK OK alone on the candidate) |
| `mind_budgets.diff`, `mind_protocol.diff`, `poses_firmware.diff`, `poses_brain.diff`, `expressions.diff` | package diffs, each dry-run clean on the real tree |
| `*_master_spec_edits.md` | MASTER_SPEC edits |
| `FOUNDER_DECISIONS_MIND.md` | founder questions |
| `APPLY_MIND.md` | how to apply |
| `evidence-reconcile/` | the reconcile script, the lanes' originals, the re-base list, knock runs, test and budget logs |
