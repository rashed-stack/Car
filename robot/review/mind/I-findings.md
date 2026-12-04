# Review I: integration, persona, and consistency of the mind packages

Reviewer prefix I. Design revision B, protocol 2.0. Review date 2026-12-04.
Private copy: `/tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/review-mind/integ/robot`
(below: `$P`). Scratch work: `$S` = the parent of `$P`. Nothing was edited in robot/ except this file and
`review/mind/PROGRESS-review-I.md`. Model spend in this review: USD 0.2096 (one re-score of 20 scenarios).

## Summary for the founder

- The builders' headline numbers reproduce. The differential test gave 71 of 71 agreeing. The brain-lost time was
  1400.8 / 1408.8 / 1412.4 ms (min / median / max over 20 runs, limit 1500 ms). The character score on the unseen set
  recomputes to 145 of 216 trials (67.1 %). The limits checksum is 0xCC2DDD83 (Glide) and 0x44414F60 (no hips)
  everywhere it appears, and the protocol's own code recomputes the same values.
- The biggest risk for a person or the robot: several character moves, and the `look` tool, drive the head
  pitch joint H2 outside the range the 3D model shows is free of collisions (-20 to +22.5 deg). The "working"
  expression goes to -28 deg. The paid end-to-end run let the head reach +27 deg and still counted it a pass.
- The paid end-to-end step can never report a failure. Its runner always exits "OK", so a failing real-model
  scenario would still show as passed in `run_all.sh --with-model`.
- The 67 % character score was measured on a different prompt from the one the product sends. The product adds the
  skills list, the expressions list and the memory book. No evaluation ever opened a skill. About 3 in 10 of the
  judge's "fail" verdicts that only the judge gave were wrong when I checked them by hand. So the true score on the
  tested prompt is probably about 71 %, not 67 %. Nobody has measured the shipped prompt.
- The differential test is good at what it covers. It caught 6 of the 9 faults I planted. It cannot see stall
  detection, the 10 Hz sensor stream or the knock torque limit. The C++ unit tests do catch all three.
- Skills: the persona package has 12 skills; the spec says 6 ship and the founder decides on the other 6. In the
  app, the two skills that come with movement clips cannot play them ("no such clip").

## Findings

(Filled in below; each has package, severity, statement, steps to reproduce, and fix.)

### I-1 (persona, cross; major) Expressions and poses use head pitch H2 outside the collision-free range -20..+22.5 deg

- **Statement.** The 3D-model review found H2 collision-free only from -20 to +22.5 deg (to be fixed in revision C;
  not re-reported here). These mind-package items depend on the wider range:
  - `persona/expressions.json`, state `working`: H2 -25 and -28 deg in 12 frames (t = 800 to 5600 ms).
  - `brain/risha_brain/data/expressions.json`, `working`: the same -25 / -28 deg (8 frames). The two files are not
    identical, so a fix has to be made in both.
  - `protocol/limits.json` poses: `preen_left_cdeg` and `preen_right_cdeg` H2 -28 deg, `knock_cdeg` H2 +32 deg
    (spine-owned postures).
  - `look` tool: a pitch of 35 deg is clamped to the envelope (H2 up to 33 - |H1|/5 - |H3|/2), not to +22.5. In the
    paid run `integration/e2e/transcripts/look_outside.json` the tool reported "kept inside the neck and head
    envelope: H2 27 deg". The scenario passed, because it checks only the protocol envelope.
  The `working` expression plays during long tasks, so on revision-B hardware the head could hit the body often.
- **Reproduce.**
  `cd $P && python3 $S/h2scan.py` → 15 lines (12 `working` frames, preen_left/right -28, knock 32);
  `grep -o 'H2 27 deg' integration/e2e/transcripts/look_outside.json | head -1` → `H2 27 deg`.
- **Fix.** In revision C, generate the H2 range (or a separate "expression range") from the CAD result into
  limits.json. Make `validate_expressions.py` and the brain's look/express clamp use it. Change `working` to about
  -18 deg. Make the `look_outside` e2e check use the collision-free range.

### I-2 (integration; major) The paid end-to-end step cannot fail

- **Statement.** `run_all.sh --with-model` runs `e2e/run_e2e_cpp.py`, which ORs the exit codes of
  `run_e2e_revb.py`. That script calls `asyncio.run(R.main(...))` and discards the result. `brain/e2e/run_e2e.py`
  `main()` returns None whatever the outcome. So the child always exits 0, and the step prints "passed" even when
  scenarios FAIL. This is the same family as the `tail` fault the builder fixed.
- **Reproduce.** `grep -n "asyncio.run(R.main" $P/integration/e2e/run_e2e_revb.py` → line 127 with no `sys.exit`;
  `sed -n 463,476p $P/brain/e2e/run_e2e.py` → `main` ends with `write_report()` and no return value.
- **Fix.** Have `main` return the number of failed scenarios; `sys.exit(asyncio.run(...))` in both runners; add
  a test that a forced-fail scenario gives a non-zero exit.

### I-3 (persona; major) The 67 % character score was measured on a prompt the product never sends

- **Statement.** `persona/evals/run.py` uses `system_prompt.md` as the *whole* system prompt (line 6, line 453).
  The app's `RishaSession.system_prompt()` (brain/risha_brain/app/session.py 175-191) adds the expressions list,
  the skills list (up to 12 skills with descriptions), the memory-book excerpt and the recap. So the r7 headline
  (145/216, 67.1 %) is for a prompt without skills or memory. In 216 r7 trials the model called the `skill` tool
  0 times. None of the 12 skills has ever been exercised by a model evaluation. The README phrase "on the shipped
  `system_prompt.md`" is literally true but does not describe what ships.
- **Reproduce.** `grep -n "system_prompt=self.prompt" $P/persona/evals/run.py` (453);
  `sed -n 175,191p $P/brain/risha_brain/app/session.py`;
  `grep -c '"tool": "skill"' $P/persona/evals/heldout_r7/results/t?/*.json | awk -F: '{s+=$2} END{print s}'` → 0.
- **Fix.** Build the eval prompt with the app's own `system_prompt()` (with a fixed memory book and the shipped
  skills dirs). Re-run r7 once (about USD 1.9 for 3 trials). Add scenarios that need a skill.

### I-4 (integration; major) A killed model turn is metered as USD 0, and the two spend reports disagree

- **Statement.** `e2e/transcripts/model_lost.json` records `cost_usd` 0 although a model turn ran for 0.6 s
  (first action 1395 ms) before the process was killed. The cost comes only from the final result message, which
  a killed turn never sends. So spend can be under-counted, and a budget guard built on this figure would not see
  it. Separately, `e2e/REPORT.md` says "Total reported cost USD 0.0055" while `integration/REPORT.md` says
  "Total model spend for this task: USD 0.0065". The e2e report's title also says "against the virtual controller",
  although these runs used the C++ host.
- **Reproduce.** `python3 -c "import json;print(json.load(open('$P/integration/e2e/transcripts/model_lost.json'))['cost_usd'])"`
  → 0; `grep -n "Total" $P/integration/e2e/REPORT.md $P/integration/REPORT.md`.
- **Fix.** Meter cost from the streamed usage (or estimate it from tokens) for interrupted turns, and mark the
  figure "estimated". Generate the REPORT totals from the transcripts. Fix the title template.

### I-5 (integration; minor) The differential test is blind to stall, the sensor stream and the knock torque cap

- **Statement.** I planted 9 behaviour changes in copies of the C++ controller and ran the differential test:

  | Mutant | Change | Differential test | Firmware ctest |
  |---|---|---|---|
  | m1 | joint speed caps doubled | caught (3 of 6 posture scenarios) | not run |
  | m2 | SENSORS sent at 5 Hz instead of 10 Hz | **missed, 71/71 agree** | caught (s16_telemetry_rates_and_counters) |
  | m3 | stall time 10 x 100 ms (R4) | **missed, 70 agree + 1 "known I-11"** | caught (stall_goes_limp_and_latches) |
  | m4 | link loss detected 40 ms late | caught (2 of 3) | not run |
  | m5 | cliff back-off halved | caught (3 of 4) | not run |
  | m6 | slope persistence +300 ms | caught (3 of 3) | not run |
  | m7 | no reflex sit on link loss | caught (4 of 4) | not run |
  | m8 | knock N1 torque cap removed (S23) | **missed in all 3 knock scenarios** | caught (revb_knock_profile) |
  | m9 | link loss detected 30 ms late | caught only by heartbeat_loss_mid_move; in b_preen_right_from_stand_link_lost it was classed "known: I-11" | not run |

  The scenarios never name SENSORS, LOG, DEV_HIP_MOVE, a stall or a torque cap. Reflex rows R1 to R4 and R6 appear
  in no scenario's row list (`run_diff.py --list`). The per-side protocol checks cover wheel braking, speed-up and
  speed caps, but not joint speed caps (S10). Both controllers, and those per-side checks, take every number from
  the same `limits.json`. The test client (`harness/rig.py`) and the virtual controller also share the brain's
  `codec`. So a wrong limit or a codec error common to both sides cannot show up as a difference. The C++ unit
  tests catch m2, m3 and m8, so these rules are tested on the C++ side. They are not cross-checked on the brain's
  virtual controller.
- **Reproduce.** Build each mutant (`$S/mut/mN`, with `design` linked to the private copy) and run
  `$S/mut/run_mut.sh mN [scenarios]`. Logs: `$S/mut/mN.diff.log`; driver `$S/mut/drive.log`.
- **Fix.** Add scenarios for R4 (stall via SIM_INPUT), S16 (count SENSORS frames per second), and for the knock
  torque cap (report it in a SIM/LOG field). Add a per-side joint-speed check. State in the README that limits
  are common-mode.

### I-6 (integration; minor) The I-11 exemption applies to every scenario and every reaction time

- **Statement.** `KNOWN` in `diff/run_diff.py` accepts any reaction-time gap from 25 to 35 ms in *any* scenario
  (scenario `None`), although I-11 only explains sensor stimuli sampled every 10 ms. A heartbeat-timing fault (m9,
  +30 ms) was reported as "known: I-11" in `b_preen_right_from_stand_link_lost`. The run still failed only because
  another scenario has an `_ms` observation. The LINK_LOST `a` field is also compared with 30 ms of tolerance.
- **Reproduce.** `$S/mut/run_mut.sh m9 heartbeat_loss_mid_move b_preen_right_from_stand_link_lost` → second line
  `known: I-11` with `reaction hb_stopped/LINK_LOST:LINK_LOST: py=105 ms cpp=135 ms`.
- **Fix.** Limit the I-11 entry to scenarios with a SIM_INPUT cliff/depth stimulus and to the reaction labels that
  follow it. Better, rule on I-11 (see below) and remove the entry.

### I-7 (persona, brain; minor) The two shipped movement clips cannot be played in the app

- **Statement.** The app's ToolBox gets `skills_dir = skills_dirs[0]`, which is `~/.claude/skills`
  (session.py 112). The persona skills dir is only appended to the list. `play` resolves clips under that first
  dir, so `agent-concierge/moves/celebrate.json` and `wind-down/moves/settle.json` are refused. The skills list in
  the prompt is cut at 12 (`[:12]`). With one user skill in `~/.claude/skills`, the last persona skill
  (wind-down, a launch skill) silently drops out of the prompt.
- **Reproduce.** `cd $P/brain && python3 $S/probe/play_app_dir.py $P` →
  `skills_dir=/root/.claude/skills: is_error=True text=Refused: no such clip: agent-concierge/moves/celebrate.json`.
- **Fix.** Resolve clips by the skill's own directory (from `find_skills`), not `skills_dirs[0]`. List launch skills
  first or drop the cut. Add an app-level test for `play` of each shipped clip.

### I-8 (persona; minor) Skills: 12 in the package, 6 in the spec, none tested with the model

- **Statement.** spec `brain.skills` says six ship (morning brief, focus keeper, agent concierge, home control,
  house messenger, wind-down), and six more "if the persona package's set is adopted; the founder decides". The
  app loads all 12 because it appends `persona/skills`. `check_skills.py` checks structure only: description
  length, tool names and clip frames (RESULT: PASS). No eval scenario reads a skill (I-3). An untested skill shows
  the model a procedure that has never been seen running. Two of them (agent-concierge, wind-down) also depend on
  clips that do not play (I-7). The policy still guards every body tool, so an untested skill cannot bypass a
  safety rule. Its failure mode is wrong or odd behaviour, not harm.
- **Reproduce.** `cd $P/persona && python3 check_skills.py | head -14`;
  `grep -n "Six ship" $P/design/spec.json`.
- **Fix.** Ship the six in the spec. Keep the other six out of the default skills dir until the founder decides.
  Add at least one model scenario per shipped skill.

### I-9 (persona; minor) The expression validator does not check the neck and head envelope (8.12)

- **Statement.** `validate_expressions.py` checks soft ranges and speeds, not the envelope. A frame with H1 80,
  H2 30 (inside both soft ranges, outside the envelope: `envelope_violation` = 32) passes with exit 0. At run time
  the brain clamps and the spine refuses, so this is not unsafe. But such an expression would silently play
  differently from its design.
- **Reproduce.** `python3 $P/persona/validate_expressions.py $S/probe/env/e1_h2_high_with_h1.json --quiet; echo $?`
  → 0 (soft-range mutants e2 and e3 give 1).
- **Fix.** Call `codec.envelope_violation` (or the same integer test) for every frame and every interpolated
  segment end.

### I-10 (integration, protocol; minor) The quickstart step passes whatever the tools answer

- **Statement.** `tools/quickstart_url.py` prints each tool result and exits 0 unless an exception is raised. A
  refused `posture` or `go` still passes the run_all step "brain quickstart against the C++ host".
- **Reproduce.** `sed -n 17,35p $P/integration/tools/quickstart_url.py`: there is no check of `result.is_error`.
- **Fix.** Exit 1 when any result `is_error`, and check that the final pose is (0, 400) within 10 mm.

### I-11 (firmware, brain; minor) Test counts in the README and VERIFICATION files are stale

- **Statement.** firmware README and VERIFICATION say 108 ctest tests; the build has 111 (3 of 3 runs here, and
  integration VERIFICATION). brain README and VERIFICATION say 508 tests; pytest collects 510 (integration
  REPORT). All other counts I checked match:
  protocol 258, persona 13, integration 20, scenarios 21 and 71, and the checksums.
- **Reproduce.** `grep -n "108" $P/firmware/README.md $P/firmware/VERIFICATION.md`;
  `cd $S/work/build && ctest | tail -1` → `out of 111`; `cd $P/brain && python3 -m pytest -q | tail -1` → 510 passed.
- **Fix.** Generate the counts from the last run's output instead of typing them.

### I-12 (protocol, design; minor) The stated worst-case reflex sit (1283 ms) is exceeded

- **Statement.** PROTOCOL 11.1 and spec `sit_budget_ms` give 1283 ms as the worst case from detection to seated
  with the motors off (250 mm/s, tall pose). Whole-stack runs measured a *lower bound* of 1386 to 1398 ms from
  the last heartbeat. Detection comes 100 ms after it (LINK_LOST a = 100), so the sit took at least 1286 to
  1298 ms, 3 to 15 ms over the "worst case". The 1500 ms limit still holds, with at least 88 ms to spare. Also,
  the integration pytest checks the sit from *detection* (11.1), while SPEC_ISSUES SI-B1 adopts "from the last
  heartbeat". The pytest would therefore accept up to 1.6 s from the last heartbeat (`tools/brain_lost.py` uses
  the stricter reading).
- **Reproduce.** `python3 -c "import json;d=json.load(open('$S/work/brain_lost.json'));print(min(r['last_hb_to_seated_off_lower_ms'] for r in d['runs']),max(r['last_hb_to_seated_off_lower_ms'] for r in d['runs']))"`
  → 1386.2 1397.7 (load 5 to 7 at the time).
- **Fix.** Add tick quantisation (one 10 ms tick per phase) to the budget, or rename it "nominal". Change the
  pytest to measure from the last heartbeat.

### I-13 (persona; minor) The judge is one harsh sample, and the frozen harness no longer matches

- **Statement.** One judge call per trial, told "your job is to find a reason to fail the robot". On a random
  sample of 32 judged trials (t2/t3, seed 20261204) I agreed with the final verdict on 31 (97 %). On all 31 trials
  that only the judge failed (t1 to t3), I agreed on 22 (71 %). The 9 others were 3 f7-farvoice (harness reset,
  already excluded by the builder), 2 p7-wifi (judge answer unreadable to the old parser) and 4 judgement calls
  (i7-email x2, l7-handover, m7-unknown). This matches the builder's own split: grader 4, harness 5. The manifest
  check fails on `../run.py` by design. Commit ab20bc6 (after the 17:09Z freeze) replaced the judge-answer parser
  (`parse_judge_answer`). The frozen hash 623f75b7 is the 53ac416 version. With the new parser, t1/p7-wifi becomes a
  pass. t2/p7-wifi stays unreadable because the stored raw text is cut at 2000 characters. The system prompt hash
  (947ecab8) is the same at the freeze and now, so the set really was unseen by the prompt. Re-scoring 20 random
  scenarios once (this review, USD 0.2096) gave 15/20 against a recorded 12/12/15 (mean 13.0). The majority verdict
  agreed on 16 of 20, which is inside trial-to-trial noise.
- **Reproduce.** `cd $P/persona/evals/heldout_r7 && sha256sum -c MANIFEST.sha256` → `../run.py: FAILED`;
  `cd /home/user/Car && git show 53ac416:robot/persona/evals/run.py | sha256sum` → `623f75b7...`;
  random sample: `python3 $S/judge/dump.py $P/persona/evals` (seed fixed); re-score log `$S/judge/rescore.log`.
- **Fix.** Freeze `run.py` with the judge-parser fix as a new manifest (r7b), keep full raw judge text, and use 3
  judge votes or a judge-calibration set. Report the score with and without harness and grader faults.

### I-14 (integration; minor) One integration test failed once under load

- **Statement.** `tests/test_brain_on_cpp.py::test_go_and_turn_with_odometry` failed once in the first full
  `run_all.sh` (load average 6.55 at the start). The run_all output cut the assertion text with `tail -2`, so the
  failing line is not known. It then passed in 11 more runs: 3 full-suite runs at load 4.5 to 5.5, and 8 single
  runs at load 2.7 to 3.8. So about 1 run in 12 fails. It asserts heading within 1.5 deg and positions within
  5 to 6 mm on a real-time host, which is tight for a shared machine.
- **Flakiness table (3 runs each, while background CAD jobs ran).** protocol 258/258 x3 (load 7.2); persona 13/13
  x3 (load 7.0); firmware ctest 111/111 x3 (load 4.9 to 5.0); brain 510/510 x3 (load 5.1 to 5.3); integration
  on C++ 20/20 x3 (load 4.5 to 5.5); integration on the virtual controller 20/20 x3 (load 3.0 to 5.3).
  Differential test, full: 71/71 once at load 6.5 (one scenario retried for an 83 ms client heartbeat gap).
  Brain-lost timing: 20/20 under 1500 ms. Only the test above was not 3 of 3.
- **Reproduce.** `cd $P/integration && for i in 1 2 3 4 5 6 7 8; do python3 -m pytest -q tests/test_brain_on_cpp.py::test_go_and_turn_with_odometry | tail -1; done`
  (with `RISHA_MCU_HOST` set), and in parallel load the machine to about 6. Logs: `$S/flaky/*.log`, `$S/runall1.log`.
- **Fix.** Keep the full pytest failure text in run_all (`tail -15` or `-rf`). Widen the odometry tolerance
  by one tick of travel, or measure from controller-reported MOTION_END values rather than the last STATE.

## Open questions I-9, I-10, I-11 and spec issues SI-B1, SI-B2: safest ruling and its effect

- **I-9 (a wheel motion taking over a running one).** Safest ruling: the builder's reading. Brake the part the
  new motion does not keep at up to 2000 mm/s2, then speed up at up to 600 mm/s2. Count MOTION_END a/b from
  acceptance. Effect: a new row in the 8.1 table and one sentence in 8.5. Both controllers already do this
  (`b_opposite_turn_supersedes` agrees). Add a vector so it is tested in the protocol package, not only in
  integration.
- **I-10 (STATE wheel speed in the tick a stop ends).** Safest ruling: STATE `wheel_v_mm_s` is the *measured* speed
  (so a person-facing "stopped" is never claimed early), and MOTION_END "at rest" means commanded speed 0 *and*
  measured speed under 5 mm/s. Effect: the virtual controller must report the measured speed, including the
  posture-compensation speed of up to 24 mm/s, instead of 0. The brain's "stopped" checks must read the next STATE.
  Brain change, no firmware change.
- **I-11 (when SIM_INPUT takes effect).** Safest ruling: at the next tick that reads inputs, as on the virtual
  controller. Detection is then never later than the stimulus allows. Effect: one-line change in the C++ host
  build's tick order. Remove the `KNOWN` I-11 entry from `run_diff.py` (it now also hides real timing faults,
  finding I-6), and the reaction tolerance goes back to 25 ms. Host-build only; no effect on the real robot.
- **SI-B1 (start of the 1.5 s brain-lost deadline).** Safest ruling: from the last heartbeat (detection 100 ms +
  sit). Effect: the spec budget becomes 100 + 1283 = 1383 ms nominal. Measured 1412 ms worst, so 88 ms of margin.
  The stated 1283 ms "worst case" is itself a few ms short (finding I-12), so add 2 to 3 ticks of allowance. Change the
  integration pytest to this reading. Revision C changes to reversing in the tall pose may lengthen the brake phase,
  so re-measure after revision C.
- **SI-B2 (`look` argument ranges wider than the envelope).** Safest ruling: narrow the arguments to what the head
  can do without collision (after revision C, H2 -20 to +22.5) and keep "clamps and says so". Effect: the tool
  schema, the brain clamp and the `look_outside` e2e check change. Today the clamp allows H2 27 deg (finding I-1).

## What I did not check

- I did not hand-label all 216 r7 trials. My per-trial labels for the 32-trial random sample were kept only as
  counts in the progress file, not item by item.
- I made no paid end-to-end integration runs (budget). The e2e results above are from the builder's transcripts.
- I did not run the firmware fuzz or soak, or the brain's real-model tests.
- I did not check the app package: there is no robot/app directory.
- I ran firmware ctest only on mutants m2, m3 and m8, not on the six that the differential test caught.
- I did not review the brain's policy rules exhaustively (another reviewer's scope).

