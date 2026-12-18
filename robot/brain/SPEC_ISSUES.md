# Issues found while building the brain core

Each entry: what was found, the evidence, and what this package does. Nothing here changed
`spec.json`, `MASTER_SPEC.md` or another builder's directory.

## A. Protocol (`robot/protocol`)

The golden vectors and the codec agree completely (261 codec tests in the revision B run, protocol 2.0,
including every negative vector).
The points below are about behaviour, where `PROTOCOL.md` is specification only.

1. **LEASE right after HELLO is refused if the state is only recomputed once per tick.**
   Section 12 says the state is computed every tick and LEASE is gated by the state (check C7).
   A brain that sends LEASE less than 5 ms after HELLO_ACK then gets ERR_STATE (detail SAFE_SIT),
   because the state has not yet followed the link coming up. Seen with the first version of the
   virtual controller (`('LEASE', ('ERR_STATE', 1))`). **Here:** the virtual controller recomputes
   posture and state after every accepted command and after a closed connection, so the state
   always follows its inputs. The firmware should do the same, or section 12 should say that a
   brain must wait one tick.
    **Revision B: resolved** by protocol 2.0, PROTOCOL.md section 12 ("The state is recomputed right after each accepted command, in the same tick"); no CHANGES.md row. The virtual controller did not yet do this (it had regressed, py-4); fixed in this run, test `test_lease_straight_after_hello_is_accepted`.

2. **MOTION_END `a`/`b` for a wheel motion that ends early leave out the braking distance.**
   Section 8.5 says both are "measured" and reported "whatever the reason, so the caller always
   learns how far the robot got", but an early end is reported in the tick of its cause (section
   10.3 event order), while the wheels are still braking (up to 31 mm from 350 mm/s) and before any
   cliff back-off. **Here:** the virtual controller reports the distance at the tick of the cause;
   `Body.go` waits until the wheels are at rest and no reflex sequence holds them, then reports the
   distance from odometry (in one simulated table-edge stop MOTION_END said 464 mm and the robot
   ended at 460 mm after braking and backing off; `Body.go` reported 460 mm).

3. **Travel cap of a velocity run.** Section 8.6 ends the run when the path "reaches"
   `travel_per_command_mm`, then brakes, which overshoots; checklist S10 says the wheels never
   exceed the travel cap. **Here:** the virtual controller ends the run (TRAVEL_CAP) early enough
   that braking finishes at or under 1000 mm (test: path between 950 and 1000 mm).

4. **OK_CLAMPED bits for the unused axis of WHEEL_MOVE.** A turn-only move with `speed_mm_s` above
   the cap, or a straight move with `yaw_rate_dps` above the cap at thermal step SLOW: section 7.2
   does not say whether the bit is set. **Here:** not set for an axis the move does not use.

5. **Order of the response and the events a command causes** (for example MOTION_END SUPERSEDED) is
   not specified. **Here:** the virtual controller sends the response first, then the events; for a
   HELLO restart the old link's events (MOTION_END, LINK_LOST) come first. `Body` accepts either
   order (it looks back in an event buffer).

6. **Counters restart at HELLO_ACK, and frames can follow it in the same read.** A brain that
   resets its expected sequence numbers only after its hello coroutine resumes miscounts the first
   EVENT (seen here as one false EVENT gap and a needless GET_STATUS). **Here:** `Link` resets them
   at the HELLO_ACK frame itself. Worth a sentence in section 5.2.

7. **HALT that names WHEELS but not HIPS during a posture change, and JOINT_MOVE that takes a neck
   joint from a POSTURE TUCK that is still sitting down:** not covered (section 8.4 covers HALT with
   HIPS). **Here:** a posture sequence ends as a whole when any of its resources is taken; after
   HALT the hips hold (posture UNKNOWN, the idle rule sits it later); after a superseding neck
   command the sit is finished as a reflex sit.

8. **How fast the wheels slow when a cap falls during a motion** (floor no longer confirmed, thermal
   SLOW) is not given. **Here:** `wheel_accel_mm_s2` (planned slowing), not the brake rate.

9. **Brain-alive line in a host build with `--dev-jumper`.** Section 2 item 3 says the line is
   ignored when DEV_BUILD and DEV_JUMPER are set; section 18 item 6 says the host build acts on
   BRAIN_ALIVE_LOW; the host build always reports DEV_BUILD. **Here:** section 18 wins.

10. **Joint positions with the core rails off** (ESTOP, BATTERY_CRITICAL): section 8.4 defines
    32767 only for the hips with MOTOR_ENABLE low. **Here:** all joints read 32767 while the rails
    are off.

11. **"Wait until both hip servos and both hub motors answer (at most 500 ms)"** (section 8.4): the
    virtual controller waits a fixed 20 ms (`motor_settle_ms`), or 500 ms and then a fault when
    SIM_INPUT says a bus is silent. It does not coast unpowered wheels: when MOTOR_ENABLE drops the
    simulated speed is zero at once.

12. **Thermal step SLOW with the floor confirmed** gives a forward cap of 350 x 0.5 = 175 mm/s,
    close to the normal unconfirmed cap of 200 mm/s. This follows from sections 8.1 and 8.5 as
    written; flagged in case 100 mm/s was meant for every warm motor.
    **Revision B: no longer applies** (CHANGES.md D1c): the floor-confirmed cap is now 250 mm/s, so thermal SLOW gives 125 mm/s, under the unconfirmed 200 mm/s.

13. **Heartbeat margin** (already in the protocol builder's list): measured here in real time,
    Python on both ends: heartbeat age at the controller at most 50 ms in process and 55 ms across
    two processes over loopback TCP, no retries, no link loss, in 10 to 15 s runs. That is this
    container with a simulated controller, not a Pi with USB.
    **Revision B: resolved** by CHANGES.md D5b: heartbeat gaps are kept under 80 ms and the 100 ms limit is not raised. `Link` now records the largest gap and counts gaps of 80 ms or more (`test_heartbeat_gaps_are_measured_against_the_80_ms_rule`).

## B. Design spec (`design/spec.json`, `MASTER_SPEC.md`)

14. **Body tool arguments: no defaults, no required list.** **Here:** `data/tool_defaults.json`
    (for example look defaults to `angles` 0, 0; go to 0 cm, 0 deg, normal; knock to 2 taps); an
    argument without a default is required.
    **Revision B: resolved** by CHANGES.md D5e (`body_tools_defaults` in the spec). The spec's defaults now win over `data/tool_defaults.json`.

15. **`go` pace.** The spec gives no speed for "slow" (also noted by the protocol builder).
    **Here:** normal asks for the top speed and the controller grants what is in force (200 mm/s,
    350 mm/s only with the floor confirmed, 100 mm/s in reverse); slow is half of the unconfirmed
    cap (100 mm/s forward, 50 mm/s back) and half the yaw rate.
    **Revision B: resolved** by CHANGES.md D5e (slow = half the cap in force and half the yaw rate), with the speeds of D1c (250 mm/s confirmed), D1d (200 mm/s) and D1e (50 mm/s reverse) and the yaw cap of AF1 (65 deg/s). See Revision B entry R-B1 for the yaw rounding.

16. **`go` while seated.** The spec does not say whether `go` stands up first. **Here:** `go`
    refuses with "Use posture stand first"; `go_to` stands up by itself (it is the behaviour that
    "glides into view").
    **Revision B: resolved** by CHANGES.md D5e (go refused while seated, go_to stands first). Unchanged here.

17. **`light`: "one of 10 named patterns"** are not listed in the spec. **Here:** the ten names the
    protocol builder derived, in lower case, plus `off`. Violet is not offered to the model.
    **Revision B: resolved** by CHANGES.md D5e (pattern names in the spec). The tool offers the spec's ten names and `off`.

18. **`play`: "keyframes in normalised joint units"** has no definition. **Here:** -1 is a joint's
    soft minimum and +1 its soft maximum; the file layout is `<skill>/moves/<name>.json` with
    `{"version": 1, "frames": [{"t_ms", "joints"}]}`. The dry run checks joint names, range, time
    order, the 20 s limit and the speed needed between keyframes. **Self-collision is not checked**
    (it needs the CAD geometry).
    **Revision B: resolved** by CHANGES.md D5e (play clip format). Self-collision is still not checked.

19. **`express`: 13 names in the tool, 18 rows in the expression table,** with different names and
    no numbers for most motions. **Here:** `data/expressions.json` holds keyframes for the 13 tool
    names; figures the table gives are used (thinking 12 degree tilt, doubt 18 degrees, joy tail
    wag 4 Hz at +/-25 degrees, listening 8 degrees), the rest are decisions.
    **Revision B: resolved** by CHANGES.md D5e (express state map) and D7a (joy 3 Hz, +/-20 deg, no hip bounce). The figures above are revision A's.

20. **What guests may do with the body.** The spec gives guests "conversation, timers, house
    controls" and does not mention the body tools. **Here:** guests may use every body tool except
    changing the named places; leaving the pad needs the owner. In `data/policy_defaults.json`.
    **Revision B: resolved** by CHANGES.md D7d (guests).

21. **Not in the spec: the monthly spend cap, quiet-hours times, how long a confirmation stays
    valid.** **Here:** 20 USD, 22:00 to 07:00, 30 s for the same call; all in
    `data/policy_defaults.json`. In quiet hours `say` is forced to the soft style at 30 % volume and
    `knock` is refused.
    **Revision B: resolved** by CHANGES.md D7d: spend cap USD 30 with a warning at 80 %, quiet hours 22:00-07:00, confirmation 30 s. The package file now says 30 and the spec's figures are laid over it at load time.

22. **"Anything that sends, deletes or shares" and "never moves money" are rules about meaning; a
    policy sees tool names.** **Here:** word lists matched against the last part of the tool name
    (`send`, `delete`, `share`, `post`, ... ask the owner; `pay`, `purchase`, `checkout`,
    `transfer`, ... are refused). A connector that names a payment tool something else is not
    caught. This needs a per-connector table before any real account is attached.
    **Revision B: the rule is in the spec** (CHANGES.md D7d, per-connector sensitive-tool table). The table itself is not built here; the word lists remain until a real account is attached.

23. **Hook failure mode.** Safety layer 1 asks for a PreToolUse hook with `on_failure="block"`;
    research brief 04 says that option needs Agent SDK 0.2.177 or later; this container has
    0.2.172, whose `HookMatcher` has no such field. **Here:** `Policy.pre_tool_use_hook` and
    `can_use_tool` catch every error themselves and deny. The application should still set the
    2 s hook timeout.
    **Revision B: resolved** by CHANGES.md D7d (hooks fail closed until the SDK supports block-on-failure). The application's hook and `can_use_tool` wrappers now also deny on any error (`test_hooks_fail_closed_and_connection_loss_follows_the_spec`).

24. **The Agent SDK checks tool arguments against the JSON Schema before the tool runs.** With
    `minimum`/`maximum` in the schema an out-of-range number is refused by the SDK and never reaches
    the tool. **Here:** ranges and text lengths are in the property descriptions and enforced by
    the tool layer (clamp, with a note). Enumerations stay in the schema.

25. **Tall pose** (protocol issue 1): this package uses `limits.json` (33.00 degrees).
    **Revision B: resolved** by CHANGES.md M13 (tall pose defined at hip 33 deg).

26. **Research note 06 motor figures** (wheel motor 0.25 N-m rated, 0.85 N-m locked-rotor, about
    260 g, against 0.2 N-m and 250 g in `spec.json`): neither set is used here. The virtual
    controller has no torque or mass model; its wheels follow the commanded speed exactly.
    **Revision B: resolved** by CHANGES.md D6 (listing figures recorded beside the assumed ones). Still not used here.

## C. Simulation assumptions (not issues, but not from the spec either)

- Battery: charge falls with a made-up load (600 mA base, 300 mA with the motors enabled, more when
  moving), voltage falls 25 mV per percent from the last SIM_INPUT values, charging at the spec's
  2 A on the pad. No measured pack curve.
- Servo temperature: first-order rise toward 10 C above the SIM_INPUT temperature while a joint
  moves (6 C for hips holding a stand), time constant 60 s.
- World: a flat plane with an optional rectangular table, one wall and one pad. The cliff sensors
  read the pose's flat-floor distance on the table and 700 mm more beyond its edge (reported as 254).
- Steady gaze (WORLD_HOLD): the head yaw, pitch and roll joints cancel the change in body heading,
  pitch and roll one to one; the neck geometry is ignored.

## D. Application layer (added by the application builder)

Each item: what was found, the evidence, what was done instead.

1. **Shared event loop in the prototype.** Body (heartbeat), reflexes and the application run in one
   asyncio loop. The first import of `claude_agent_sdk` blocked it for about 545 ms; the link logged
   "no frame from the spine for 549 ms", long enough for the controller to treat the brain as gone.
   Done: the SDK is imported with `risha_brain.app.session`, before the link starts; `RishaApp` watches
   the loop and emits `loop_lag` for any stall over 50 ms (none in the final end-to-end runs). The spec's
   separate `bodyd` process removes the risk; it is not built.
    **Revision B: resolved** by CHANGES.md D7d (bodyd in its own process). bodyd is still not built.
2. **Thinking pose and model motion.** `Reflexes.thinking(False)` restores the head pose saved at
   `thinking(True)`, so a `look` made during the turn was undone at the end of the turn (seen in
   `tests/test_app_session.py::test_tool_call_moves_the_body_and_is_recorded`: H1 back to 0). Also
   `thinking(True)` awaited a ~400 ms gesture before the model request. Done: see CHANGES_BY_APP_BUILDER.md.
3. **`say` in product mode.** spec body_tools: `say` is "for typed, remote and owner-mode sessions". With
   it offered in the voice session the model both called `say` and answered in text, so everything was
   spoken twice (seen in the first smoke run). Done: `say` is hidden from the product voice session
   (`app_defaults.json` `product_hidden_tools`); owner mode keeps all 16 tools.
    **Revision B: resolved** by CHANGES.md D7d (say hidden in voice sessions).
4. **Monthly spend cap.** spec `monthly_cost.spend_cap`: "Owner-set cap, default USD 30 a month, with a
   spoken warning at 80%". `policy_defaults.json` ships 20 USD and the core's SPEC_ISSUES B says the cap
   is "not in the spec". Not changed here (the policy file is the core builder's); the robot guide
   points at the key.
    **Revision B: resolved** by CHANGES.md D7d: the cap is now USD 30 in `data/policy_defaults.json` and is read from the spec.
5. **Tool search and `alwaysLoad` from Python.** Brief 04 marks the Python equivalent of `alwaysLoad` as
   unverified. Measured here (LATENCY.md section 3): `create_sdk_mcp_server()` has no parameter for it,
   but adding `"alwaysLoad": true` to the returned config dict is passed through to Claude Code and the
   body tools were then called directly instead of after a ToolSearch call. The per-tool `_meta`
   `"anthropic/alwaysLoad"` key is set in the stdio server; its effect was not measured separately.
6. **Photo frames in history.** spec brain.memory: "camera frames are dropped from history after each turn".
   The Agent SDK has no call to remove a content block from a live session. Done: after a turn with a photo
   the session is recycled between turns (fresh session, short text recap of the last exchanges in the
   system prompt). Cost: one reconnect (about 0.6 s, off the critical path) and a cold prompt cache.
    **Revision B: resolved** by CHANGES.md D7d (photo frames leave history by recycling the session).
7. **Hook failure mode.** Spec safety layer 1 asks for `on_failure="block"`; the installed SDK 0.2.172 has
   none (core SPEC_ISSUES B). The application wraps the policy hook (which already denies on any error)
   and sets the 2 s timeout; body tools are not in `allowed_tools`, so a hook that returned nothing would
   fall through to `can_use_tool`, which also runs the policy.
    **Revision B: resolved** by CHANGES.md D7d (hooks fail closed).
8. **Delegate and guests.** spec voice_path names one reflex tool, `delegate`. Under the policy defaults
   `mcp__mind__*` is not a guest ability, so a guest cannot start a background task, and guests cannot use
   the memory tools (`mcp__memory__*`). Kept as is (manners, spec: guests get conversation, timers, house
   controls); the read-only `skill` tool is opened to guests by a config override in the application.
    **Revision B: resolved** by CHANGES.md D7d (guests).
9. **Quiet hours and the clock.** The policy uses the robot's local time. The build container runs on UTC
   and the runs happened after midnight UTC, so the knock was refused as quiet hours in the first smoke
   run. The end-to-end runs and the demo set the house clock to 10:30 (`make_stack(time_of_day=...)`).
    **Revision B: resolved** by CHANGES.md D7d (quiet hours 22:00-07:00).
10. **Owner mode needs bodyd.** spec: the owner's Claude Code "reaches the body only through bodyd's
    socket". `bodyd` is not built, so `risha_brain.mcp_stdio` opens the controller link itself and cannot
    run while the product application holds the same port. `owner_mode/.mcp.json` points at the serial
    port; the guide says to stop `risha-mind` first.
11. **Model connection loss without a dead process.** If the network hangs while Claude Code stays alive,
    the CLI retries for a long time. The application treats 12 s without any message (while no tool is
    running) as a lost connection; the spec's "within 1.5 s" applies to the controller after a dead brain,
    which is tested, not to a silent network, which is only detected by that timer (tested with the fake
    client only).
    **Revision B: resolved** by CHANGES.md D7d (connection loss 12 s). The session now takes 12 s from spec `brain.connection_loss_s` instead of its own number.
12. **Background agent output style.** The agent role model returned a numbered or line-separated list even
    when told "no lists" (end-to-end background run). Spoken as is; the persona builder may want a rule.
    **Revision B: deferred to this package** (CHANGES.md AF13c). Not changed.
13. **Motor figures.** Research note 06 (0.25 N-m rated, 0.85 N-m locked-rotor, about 260 g) and spec.json
    (0.2 N-m, 250 g): neither is used by the application layer.
    **Revision B: resolved** by CHANGES.md D6.

## Revision B

Found while bringing this package to design revision B and protocol 2.0. Where the spec was unclear the
safer reading was taken.

R-B1. **Slow yaw is 32 deg/s, not 32.5.** spec body_tools go: slow is half the yaw rate; the yaw cap is
   65 deg/s (CHANGES.md AF1), so half is 32.5. WHEEL_MOVE carries whole deg/s. **Here:** 32 (rounded
   down, the slower reading). Test `test_pace_slow_is_half_the_cap_in_force_and_half_the_yaw_rate`.

R-B2. **Slow pace is set when the move starts.** "Half the cap in force" is worked out from the state
   the brain last saw (125 mm/s forward with the floor confirmed, 100 mm/s without, 25 mm/s in reverse).
   If the floor stops being confirmed during a slow move the spine lowers the cap to 200 mm/s, which is
   above 125, so the robot keeps 125 mm/s rather than dropping to 100. The spec does not say whether
   slow must follow the cap during the move. **Here:** not changed during the move; the spine's caps
   still hold. A bench or product decision.

R-B3. **WHEEL_MOVE ends DONE when the wheels slip.** Protocol 2.0 and the C++ count the move's progress
   from the commanded distance, so a move whose wheels spin on the spot still ends with MOTION_END DONE
   while the measured distance `a` is near 0. The spec's `go` says the result reports what happened.
   **Here:** `Body.go` treats a move that ends more than max(50 mm, 20 %) or 10 deg short of the ask as
   STUCK, and says "the wheels turned but I did not move as far as asked". The thresholds are this
   package's choice. Test `test_wheel_slip_is_reported_as_stuck`.

R-B4. **TUCK on a body without the glide.** POSTURE TUCK takes the neck and head as well as the hips.
   On a seated talker (no glide) the spine's mask for TUCK is HW and NECK_HEAD. **Here:** the brain asks
   for HW and NECK_HEAD on every body, which is never looser than the spine's own mask.

R-B5. **Head speed while a person speaks is per joint.** CHANGES.md D7b gives H1 60 and H2, H3 48 deg/s
   (20 % of each joint's cap). **Here:** `Body.move_joints` caps each joint separately; earlier one cap
   was used for the whole head. Test in `test_body.py` (speech rule).

R-B6. **Look inside the envelope.** The spine refuses a neck or head point outside the envelope
   (ERR_OUT_OF_ENVELOPE, PROTOCOL.md 8.12). The spec's `look` text does not say whether the brain should
   clip or refuse. **Here:** `look` moves the end point inside the envelope before sending it and tells
   the model ("kept inside the neck and head envelope: ..."). Nothing is sent that the spine would refuse.
   Test `test_look_is_kept_inside_the_envelope_and_says_so`.

R-B7. **Knock needs a surface the brain can see.** CHANGES.md D2c: a surface at least 150 mm ahead.
   **Here:** `knock` refuses with ERR_NO_SURFACE before sending anything when the depth reading is under
   150 mm or missing. The spine still makes its own check.
   Test `test_knock_needs_a_surface_150_mm_ahead_before_anything_is_sent`.

R-B8. **Firmware deviations.** Points where the C++ does not follow PROTOCOL.md are in
   `FIRMWARE_FINDINGS.md` (F-1: a turn that replaces a turn the other way brakes faster than
   2000 mm/s2). The virtual controller follows PROTOCOL.md.

## Review fixes (2026-12-04)

Open spec proposals (review 2026-12-04). The package decides these for now and says so: each is logged
by name at start (`risha_brain/open_proposals.py`; the application's `app_start` event lists them, and the
owner-mode server prints them to stderr). The full text is in `review/mind/SPEC_CHANGES_PROPOSED.md`.

- **Q13** How long the journal (365 days), forgotten notes (30 days) and the audit log (90 days) are kept.
  **Revision C: answered** (90 / 7 / 30 days, messages 7, undo never under 7) and implemented.
- **Q14** Whether slow pace follows a lower cap during a move (R-B2 below; unchanged, 125 mm/s stays).
- **Q15** (**revision C: answered**, the switch is removed) The developer switch runs Bash, Write and Edit as the user holding the API key. Each call is now
  asked aloud and calls that name the key are refused; a separate user or a gateway token is still needed.
- **Q16** The knock pose and the revision B head (R-C1 below).
- **Q17** The per-connector table: unknown outside tools are asked; where the owner edits the table.
- **Q18** Owner mode needs `bodyd` on the robot, and a way for the owner to enable the camera remotely.
- **Q19, Q20** (persona fixes): expressions beyond the revision B head pitch range, and the spec's privacy
  sentence. Owned and warned by the persona package; the `see` tool's text now follows the mode (owner mode
  keeps photos in the Claude Code history; S21).

R-C1. **The knock pose leaves the revision B head pitch range.** The body review found H2 safe only from
   -20 to +22.5 deg on the revision B head (revision C fixes the part; not re-reported). Every head move the
   brain makes is now kept inside that range (`tool_defaults.json` `head_pitch_rev_b`, `Body.move_joints`,
   clip checks, look, express). The spec knock pose holds H2 at 32 deg and the spine runs it, so the brain
   cannot keep it inside; it logs a warning naming Q16 on every knock. `persona/expressions.json` (not this
   package) still has working-face frames at H2 -25 and -28. The brain does not play them: it reads that
   file only for the expression names in the prompt and plays its own `data/expressions.json` (now -18 and -20).
   If the persona frames are ever played, `Body.move_joints` clamps H2 to -20.

R-B2 (update). Review B24 asked for this again; it is now proposal Q14. Nothing changed in the code.

## Revision C (2026-12-16, APPLY.md step 8)

RC-1. **A stale scenario vector.** `scn_b_envelope_guard_stops_two_motions` starts with H2 at 30 deg,
   outside the revision C envelope (`env_h2_max_base_cdeg` 2900). The virtual controller and the C++ host
   both refuse its first JOINT_MOVE with ERR_OUT_OF_ENVELOPE (detail H2_HIGH); firmware hand-over issue
   C-9. **Here:** the scenario test checks that refusal with the detail computed from limits.json, and
   `test_revc_envelope_guard_stops_two_motions` runs the same guard from H2 = 25 deg. The protocol team
   should regenerate the vector. **Done (RC-6).**
RC-2. **Q19/Q23: the brain plays a generated copy of `persona/expressions.json`.** The two files have
   different formats (persona: absolute-time frames from rest, eye objects, persona sound names; brain:
   segments, eye state names, speaker sound ids). `scripts/gen_expressions.py` makes
   `data/expressions.json` from the persona file; every brain-side choice is in `data/expression_map.json`
   (time as differences; offsets from the rest pose of limits.json, `rel` for neck and head and `abs` for the
   tail and for `working`; holds become pauses and holds at the end are dropped; `thinking` is played up to
   its hold because the reflex layer holds it while the model works; a sound cue that is a spoken line plays
   no sound; light duration 0 for a looping state, else the state's duration). `tests/test_revc_expressions.py`
   fails while the two files disagree. Not played: working's tail metronome (`tail_track`), the persona's
   looping, light details (segments, alternate colour, count). **For the persona team:** the `sorry` gesture
   ends with N2 at 30 deg, not at the rest pose (25.3 deg), and `attention` and `sleepy` end away from rest;
   played as offsets from where the head starts, a repeated gesture adds these offsets again (the spine's
   soft ranges and envelope still hold). `asking_permission` holds rest, so `ask` moves no joint. Removed
   from `open_proposals.OPEN`.
RC-3. **Q22 refusal first.** `go` refuses LIMITS_MISMATCH before it checks the posture, so the model hears
   the real reason; every other motion tool already did so through `Body._precheck`.
RC-4. **The knock (bench-gated).** `rules.knock_enabled` is 0: the robot build refuses KNOCK with
   ERR_DEV_ONLY; the host build runs it, so the knock tests still run.
RC-5. **Open founder defaults, each in one constant:** `GUEST_HOUSE_CONTROLS_DEFAULT = False`,
   `SPOKEN_YES_ANSWERS = ("mcp__memory__forget",)`, `CROWN_HOLD_MIN_S = 1.0`,
   `REMOTE_CAMERA_WITHOUT_PERSON = False`, `POLICY_TABLE_DIR = "/var/lib/risha/policy"` (`policy.py`);
   `UNDO_DAYS_MIN = 7` (`app/memory.py`).
RC-6. **The stale vector regenerated (integration lane, 2026-12-16).** The protocol generator now starts
   `scn_b_envelope_guard_stops_two_motions` inside the revision C envelope (protocol SPEC_ISSUES C-8), so
   `test_protocol_scenarios.py` runs every scenario in full again; the STALE_REV_B special case is gone and
   `test_envelope_guard_vector_starts_inside_the_revision_c_envelope` checks the vector's start instead.
RC-7. **Arc to spin on the virtual controller (integration lane, 2026-12-16).** A spin frame after an arc let the
   turn pass the arc cap (30 deg/s) while the body still moved forward (32 deg/s at 25 mm/s), against the spec's
   arc rule ("while the robot moves forward and turns at once"); the C++ build held the cap but then jumped
   (firmware C-12). Both now hold the arc cap on the target while the forward speed lasts. Test:
   `test_revc_motion.py::test_arc_to_spin_keeps_the_arc_cap_while_moving_forward`.
RC-8. **Turn caps rounded as the firmware (integration lane, 2026-12-16).** The spin cap and a WHEEL_MOVE turn cap
   were exact here (30.00 deg/s) and whole mm/s rim speeds rounded down in the firmware (29.44 deg/s), so a
   90 deg spin in slope mode ended 50 ms earlier here and the differential test failed its 25 ms tolerance.
   Both now use the whole-mm/s rim speed rounded down (never above the cap). Test:
   `test_revc_motion.py::test_turn_caps_are_whole_mm_s_rim_speeds_rounded_down_as_the_firmware`.
   Rewritten by design: `test_virtual_mcu.py::test_wheel_speed_caps_by_direction_and_floor` checked the spin at
   exactly 50 deg/s; it now checks the rounded cap (49.34 deg/s on the Glide track, never above 50).
RC-9. **Slope mode from a level floor on the virtual controller (integration lane, 2026-12-16).** The pitch reading
   is the posture reference plus the simulated error, read once per tick; the safety step compared it with the
   reference of a later moment in the same tick. When the motors were cut while standing (battery critical, the
   stop button while driving) the reference moved between the two, the error looked like 2 deg or more and slope
   mode started on a level floor; the C++ build did not. The safety step now compares with the reference that
   made the reading. Test:
   `test_revc_motion.py::test_motors_cut_standing_on_a_level_floor_do_not_start_slope_mode`.

RC-10. **The audit log's 30 days (Q13, founder decision 29) rested on one line (CHECK-MIND M4, fixed 2026-12-16).**
   `AuditLog` kept 90 days unless told otherwise; the app set 30 days only after its first tidy (so the tidy at
   start used 90), and the owner-mode stdio server built its log with the 90-day default and never tidied it. Now
   `policy.AUDIT_RETENTION_DAYS` is read from `app_defaults.json` ("audit_retention_days", the one value) and is
   every AuditLog's default; the app sets the figure in force before its first tidy; the stdio server tidies at
   start. Tests: `test_revc_privacy.py::test_q13_audit_log_default_is_the_app_figure`,
   `test_revc_privacy.py::test_q13_the_app_applies_its_audit_figure_before_the_first_tidy`,
   `test_app_mcp_stdio.py::test_stdio_server_tidies_its_audit_log_to_the_app_figure` (each fails with its part
   removed: bundle mutations M44 to M47).

RC-11. **The retention figures were applied only at start (CHECK-MIND round 2, M104, fixed 2026-12-16; older than
   revision C).** The audit log (30 days, founder decision 29), the journal (90 days), the undo copies (7) and the
   undelivered messages (7) were tidied only when the app or the owner-mode stdio server started, although
   `MemoryBook.tidy` said "at start and nightly"; a brain running 40 days without a restart kept 40-day-old lines.
   Now each is applied at start and then once a day while running (`policy.RETENTION_TIDY_PERIOD_S`, one day): the
   app's lag watch asks `RishaApp.retention_tidy_if_due()` every loop period (one subtraction), and the stdio server
   runs a retention loop that asks `AuditLog.tidy_if_due()` every `mcp_stdio.RETENTION_CHECK_S` (one hour). A line
   can therefore outlive its figure by at most a day. Tests: `test_revc_privacy.py::
   test_m104_audit_log_tidies_once_a_day_on_its_own_clock`, `test_revc_privacy.py::
   test_m104_the_app_applies_the_retention_figures_once_a_day_while_running`, `test_app_mcp_stdio.py::
   test_stdio_server_tidies_its_audit_log_once_a_day_while_running` (bundle mutations M53 to M58).

RC-12. **Two edge rules of the virtual controller had a second layer that hid the first (CHECK-MIND round 2, M103,
   test gap, 2026-12-16).** "No back-off toward a row that has no floor" is the decision (`edge_backoff_dir`) and
   the back-off's own stop when the row it drives toward trips. Either layer alone, and both together, could be
   removed with the whole brain suite passing (only the differential scenario `both_rows_cliff` saw it). No
   behaviour changed. The controller records the decision of its last cliff trip (`VirtualMCU.edge_dir_last`, an
   observer, as the firmware's `last_edge_backoff_dir()`). Tests in `test_revc_motion.py`:
   `test_no_backoff_toward_a_row_with_no_floor_layer_1_the_decision`,
   `test_no_backoff_toward_a_row_with_no_floor_layer_1_whole_chain`,
   `test_backoff_stops_when_the_row_it_drives_toward_trips_layer_2` (both directions) (bundle mutations M48 to M52).
   CHECK-MIND round 3 (M202, M204): the layer 2 test now also trips each side sensor (4, 5) as the forward back-off
   starts, not only the bow row (bundle mutation M59); `edge_dir_last` is set in `start_reflex_sit` (the direction
   the sit is given), as the firmware's observer now is.

RC-13. **A torn last line in the audit log stopped the brain (CHECK-MIND round 3, M201, fixed 2026-12-16; dates
   from revision B).** A power cut while `audit.jsonl` appends a line with a non-ASCII letter can leave a cut
   UTF-8 sequence at its end. `AuditLog.tidy` read the file as text and raised `UnicodeDecodeError`; its callers
   caught only `OSError`. So the app did not start (at every boot, until the file was repaired), the owner-mode
   stdio server's start failed, and since RC-11 the daily tidy ended the app's lag watch. The robot stayed safe
   (with no brain the spine sits it). Now `tidy` reads bytes and decodes line by line: a line that does not decode
   goes like any other unreadable line, the rest stay. As a side effect a text holding U+2028 (written raw by
   `json.dumps(..., ensure_ascii=False)`) no longer splits its line in two. Every caller of a retention tidy
   catches `(OSError, ValueError)` (app start, app daily tidy for the memory and the audit, `start()`, stdio start
   and retention loop), and the lag watch logs any error of the daily tidy and keeps running. The memory tidy reads
   no file content (names only), so it had no such fault. Tests: `test_revc_privacy.py::
   test_m201_audit_tidy_drops_a_torn_last_line_and_keeps_the_rest`, `::test_m201_the_app_starts_and_its_lag_watch_
   keeps_running_with_a_torn_audit_line`, `::test_m201_a_tidy_error_never_stops_the_app_or_its_daily_tidy`,
   `test_app_session.py::test_m201_app_start_survives_a_tidy_that_raises_value_error`, `test_app_mcp_stdio.py::
   test_stdio_server_starts_and_keeps_its_daily_tidy_with_a_torn_audit_line`, `::test_stdio_server_survives_a_tidy_
   that_raises_value_error` (bundle mutations M61 to M68). Round 3 also counts the daily tidies in
   `test_m104_the_app_applies_the_retention_figures_once_a_day_while_running` (exactly one in 0.3 s of the lag watch,
   and not due again right after; M203, bundle mutation M60).

RC-14. **Torn memory, message and skill files; the heartbeat helper's unexplained link drop (CHECK-MIND round 4,
   M301 and the same fault class, fixed 2026-12-17).** (a) `MemoryBook` read `people.md`, the journal days and the
   message days as text: a torn last letter after a power cut made `recall`, `forget`, `forget_me`, the prompt
   excerpt and the message delivery raise, and since revision C (Q31) every heard sentence like "I'm Ana" or "it's
   cold in here" raised out of `hear`. Every read path now uses `policy.read_lines` (bytes, line by line; a line
   that does not decode is dropped, rule T1b: never kept with a replacement character), the delivery catches
   `(OSError, ValueError)`, an append first ends a torn last line (`policy.open_append`, also for the audit log and
   the owner notices), and the two rewrites (`forget`, `take_messages`) write a new file and rename it. (b) The same
   class elsewhere: a torn `SKILL.md` leaves that skill out instead of stopping the start, `install_skill` writes
   each file whole and `SKILL.md` last, and the place markers file is written whole and read safely. (c) The
   helper's "the event loop had not checked in for N ms" with N = the computer's uptime: `struct.pack_into` fills
   the 8 bytes with zeros before it writes the number, and the helper read the check-in time without the lock, so
   it could read 0.0 (a 5 s probe: 8,014 such reads in 20.7 million). The loop now writes it under the device lock
   and the helper reads it under the same lock; a loop that stops checking in still stops the heartbeat within
   1.0 s plus one 50 ms period. Tests: `test_revc_privacy.py` (11 new, `test_m301_*`, `test_t1b_*`, `test_round4_*`),
   `test_fix_leftovers.py::test_round4_*` (3 new); bundle mutations M69 to M89.
