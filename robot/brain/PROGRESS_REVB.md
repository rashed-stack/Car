# Brain revision B: progress

Task: bring robot/brain (and persona files named in APPLY.md steps 7 and 8) to revision B / protocol 2.0.
Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/apply-work

## Steps
1. [x] virtual_mcu to protocol 2.0 (CHANGES_REVB.md), py-4 fix (state recomputed after each accepted command, reason NONE; LEASE straight after HELLO)
2. [x] body tools and policy (APPLY.md step 7)
3. [x] four defects (voice distance, back-edge words, off-01, doubled judge answer)
4. [x] character files (APPLY.md step 8)
5. [x] persona/evals/heldout_r7/REPORT.md
6. [x] runs: brain tests, quickstart, real-model e2e (budget USD 0.60)
7. [x] README, VERIFICATION, SPEC_ISSUES, FIRMWARE_FINDINGS

## Notes
- Baseline at start: brain tests fail at once (protocol 2.0 messages.json; HELLO 1.0 refused).
- Step 1 done: test_virtual_mcu 85 passed, test_codec_vectors 261 passed, test_protocol_scenarios 22 passed (in process).
  TCP: firmware/tools/run_scenarios.py against the virtual MCU, 63 of 63 runs (21 x 3) passed, 2 min 38 s.
  FIRMWARE_FINDINGS.md F-1 (opposite turn flips wheel speed in one tick). WHEEL_MOVE overshoot under 1 mm matches C++.
- Step 2 done: go speeds 250/200/50 and pace slow = half the cap in force, yaw 32 (32.5 rounded down);
  look speech caps per joint (H1 60, H2/H3 48); envelope clamp in move_joints (result.envelope, look note);
  knock profile time and 150 mm surface pre-check; express state_map in tool data; light names incl. off;
  defaults from spec body_tools_defaults; policy from spec brain.policy_defaults (load_policy_defaults);
  app hook and can_use_tool fail closed; connection loss from spec (12 s); link heartbeat gap stats (80 ms).
  Body: a WHEEL_MOVE that ends DONE well short (slip) is reported STUCK. Full brain run: 501 passed.
- Step 3 done: (a) devices.set_voice keeps the known distance (test_reflex::test_a_voice_turn_keeps_the_known_voice_distance);
  (b) body._reason_text reads the REFLEX sensor bits (test_body::test_reversing_at_a_back_edge_says_the_edge_is_behind);
  (c) reflex.numbers_in_words_to_digits for timers (test_reflex::test_offline_timers_understand_number_words);
  (d) persona/evals/run.py parse_judge_answer (tests/test_persona_eval_judge.py). Each test fails without its fix (checked).
- Step 4 done: persona/expressions.json and brain data/expressions.json: Joy 3 Hz +/-20 deg (3 cycles in 1 s, 240 deg/s
  keyframed), no hip bounce; working H2 -31 -> -28 (5 frames persona, 2 brain); language_rules with the Arabic rule;
  knock note/pose_ref to safety.pose_knock_cdeg and the revision B profile. validate_expressions PASS with no warnings
  (was 9 joy warnings), check_skills PASS, persona tests 13 passed. system_prompt.md and owner_mode.md: no number that
  revision B changed appears in them (checked: 600 characters, 15 words, 75, 100 cm, 15 % battery, 30 minutes,
  20 s, taps 2, -1..1); left unchanged.
- Step 5 done: REPORT.md written from PROGRESS.md + persona README/VERIFICATION round 2. Noted: MANIFEST ../run.py now FAILED (run.py fixed after the freeze); manifest untouched.
- Step 6 done: brain tests 508 passed in 49.2 s (2 tests added in step 6: spec defaults win, for policy and
  tools, because the mutation check showed the old tests could not tell). Quickstart now stands, glides 40 cm and
  sits (5.6 s). TCP scenarios 63 of 63 again (2 min 38 s). measure_latency: ack median 0.71 ms, heartbeat age max
  50 ms. E2E all ten: 9 of 10, USD 0.0265; guest fails (the model refuses by itself, no policy denial), rerun once:
  same, USD 0.0004. Total model spend about USD 0.027. Runner now writes role names, not model identifiers.
  Persona checks PASS, 15 tests passed. 14 mutation checks, each caught by its test.
- Step 7 done: README (revision B paragraph, counts), VERIFICATION.md rewritten with this run's numbers only
  (old record moved, unchanged, to VERIFICATION_REVA.md), API.md example output, SPEC_ISSUES (25 entries marked
  with their CHANGES.md row; new "Revision B" section R-B1..R-B8), FIRMWARE_FINDINGS (commanded-distance note).
