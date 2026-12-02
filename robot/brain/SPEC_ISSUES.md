# Issues found while building the brain core

Each entry: what was found, the evidence, and what this package does. Nothing here changed
`spec.json`, `MASTER_SPEC.md` or another builder's directory.

## A. Protocol (`robot/protocol`)

The golden vectors and the codec agree completely (180 codec tests, including every negative vector).
The points below are about behaviour, where `PROTOCOL.md` is specification only.

1. **LEASE right after HELLO is refused if the state is only recomputed once per tick.**
   Section 12 says the state is computed every tick and LEASE is gated by the state (check C7).
   A brain that sends LEASE less than 5 ms after HELLO_ACK then gets ERR_STATE (detail SAFE_SIT),
   because the state has not yet followed the link coming up. Seen with the first version of the
   virtual controller (`('LEASE', ('ERR_STATE', 1))`). **Here:** the virtual controller recomputes
   posture and state after every accepted command and after a closed connection, so the state
   always follows its inputs. The firmware should do the same, or section 12 should say that a
   brain must wait one tick.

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

13. **Heartbeat margin** (already in the protocol builder's list): measured here in real time,
    Python on both ends: heartbeat age at the controller at most 50 ms in process and 55 ms across
    two processes over loopback TCP, no retries, no link loss, in 10 to 15 s runs. That is this
    container with a simulated controller, not a Pi with USB.

## B. Design spec (`design/spec.json`, `MASTER_SPEC.md`)

14. **Body tool arguments: no defaults, no required list.** **Here:** `data/tool_defaults.json`
    (for example look defaults to `angles` 0, 0; go to 0 cm, 0 deg, normal; knock to 2 taps); an
    argument without a default is required.

15. **`go` pace.** The spec gives no speed for "slow" (also noted by the protocol builder).
    **Here:** normal asks for the top speed and the controller grants what is in force (200 mm/s,
    350 mm/s only with the floor confirmed, 100 mm/s in reverse); slow is half of the unconfirmed
    cap (100 mm/s forward, 50 mm/s back) and half the yaw rate.

16. **`go` while seated.** The spec does not say whether `go` stands up first. **Here:** `go`
    refuses with "Use posture stand first"; `go_to` stands up by itself (it is the behaviour that
    "glides into view").

17. **`light`: "one of 10 named patterns"** are not listed in the spec. **Here:** the ten names the
    protocol builder derived, in lower case, plus `off`. Violet is not offered to the model.

18. **`play`: "keyframes in normalised joint units"** has no definition. **Here:** -1 is a joint's
    soft minimum and +1 its soft maximum; the file layout is `<skill>/moves/<name>.json` with
    `{"version": 1, "frames": [{"t_ms", "joints"}]}`. The dry run checks joint names, range, time
    order, the 20 s limit and the speed needed between keyframes. **Self-collision is not checked**
    (it needs the CAD geometry).

19. **`express`: 13 names in the tool, 18 rows in the expression table,** with different names and
    no numbers for most motions. **Here:** `data/expressions.json` holds keyframes for the 13 tool
    names; figures the table gives are used (thinking 12 degree tilt, doubt 18 degrees, joy tail
    wag 4 Hz at +/-25 degrees, listening 8 degrees), the rest are decisions.

20. **What guests may do with the body.** The spec gives guests "conversation, timers, house
    controls" and does not mention the body tools. **Here:** guests may use every body tool except
    changing the named places; leaving the pad needs the owner. In `data/policy_defaults.json`.

21. **Not in the spec: the monthly spend cap, quiet-hours times, how long a confirmation stays
    valid.** **Here:** 20 USD, 22:00 to 07:00, 30 s for the same call; all in
    `data/policy_defaults.json`. In quiet hours `say` is forced to the soft style at 30 % volume and
    `knock` is refused.

22. **"Anything that sends, deletes or shares" and "never moves money" are rules about meaning; a
    policy sees tool names.** **Here:** word lists matched against the last part of the tool name
    (`send`, `delete`, `share`, `post`, ... ask the owner; `pay`, `purchase`, `checkout`,
    `transfer`, ... are refused). A connector that names a payment tool something else is not
    caught. This needs a per-connector table before any real account is attached.

23. **Hook failure mode.** Safety layer 1 asks for a PreToolUse hook with `on_failure="block"`;
    research brief 04 says that option needs Agent SDK 0.2.177 or later; this container has
    0.2.172, whose `HookMatcher` has no such field. **Here:** `Policy.pre_tool_use_hook` and
    `can_use_tool` catch every error themselves and deny. The application should still set the
    2 s hook timeout.

24. **The Agent SDK checks tool arguments against the JSON Schema before the tool runs.** With
    `minimum`/`maximum` in the schema an out-of-range number is refused by the SDK and never reaches
    the tool. **Here:** ranges and text lengths are in the property descriptions and enforced by
    the tool layer (clamp, with a note). Enumerations stay in the schema.

25. **Tall pose** (protocol issue 1): this package uses `limits.json` (33.00 degrees).

26. **Research note 06 motor figures** (wheel motor 0.25 N-m rated, 0.85 N-m locked-rotor, about
    260 g, against 0.2 N-m and 250 g in `spec.json`): neither set is used here. The virtual
    controller has no torque or mass model; its wheels follow the commanded speed exactly.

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
2. **Thinking pose and model motion.** `Reflexes.thinking(False)` restores the head pose saved at
   `thinking(True)`, so a `look` made during the turn was undone at the end of the turn (seen in
   `tests/test_app_session.py::test_tool_call_moves_the_body_and_is_recorded`: H1 back to 0). Also
   `thinking(True)` awaited a ~400 ms gesture before the model request. Done: see CHANGES_BY_APP_BUILDER.md.
3. **`say` in product mode.** spec body_tools: `say` is "for typed, remote and owner-mode sessions". With
   it offered in the voice session the model both called `say` and answered in text, so everything was
   spoken twice (seen in the first smoke run). Done: `say` is hidden from the product voice session
   (`app_defaults.json` `product_hidden_tools`); owner mode keeps all 16 tools.
4. **Monthly spend cap.** spec `monthly_cost.spend_cap`: "Owner-set cap, default USD 30 a month, with a
   spoken warning at 80%". `policy_defaults.json` ships 20 USD and the core's SPEC_ISSUES B says the cap
   is "not in the spec". Not changed here (the policy file is the core builder's); the robot guide
   points at the key.
5. **Tool search and `alwaysLoad` from Python.** Brief 04 marks the Python equivalent of `alwaysLoad` as
   unverified. Measured here (LATENCY.md section 3): `create_sdk_mcp_server()` has no parameter for it,
   but adding `"alwaysLoad": true` to the returned config dict is passed through to Claude Code and the
   body tools were then called directly instead of after a ToolSearch call. The per-tool `_meta`
   `"anthropic/alwaysLoad"` key is set in the stdio server; its effect was not measured separately.
6. **Photo frames in history.** spec brain.memory: "camera frames are dropped from history after each turn".
   The Agent SDK has no call to remove a content block from a live session. Done: after a turn with a photo
   the session is recycled between turns (fresh session, short text recap of the last exchanges in the
   system prompt). Cost: one reconnect (about 0.6 s, off the critical path) and a cold prompt cache.
7. **Hook failure mode.** Spec safety layer 1 asks for `on_failure="block"`; the installed SDK 0.2.172 has
   none (core SPEC_ISSUES B). The application wraps the policy hook (which already denies on any error)
   and sets the 2 s timeout; body tools are not in `allowed_tools`, so a hook that returned nothing would
   fall through to `can_use_tool`, which also runs the policy.
8. **Delegate and guests.** spec voice_path names one reflex tool, `delegate`. Under the policy defaults
   `mcp__mind__*` is not a guest ability, so a guest cannot start a background task, and guests cannot use
   the memory tools (`mcp__memory__*`). Kept as is (manners, spec: guests get conversation, timers, house
   controls); the read-only `skill` tool is opened to guests by a config override in the application.
9. **Quiet hours and the clock.** The policy uses the robot's local time. The build container runs on UTC
   and the runs happened after midnight UTC, so the knock was refused as quiet hours in the first smoke
   run. The end-to-end runs and the demo set the house clock to 10:30 (`make_stack(time_of_day=...)`).
10. **Owner mode needs bodyd.** spec: the owner's Claude Code "reaches the body only through bodyd's
    socket". `bodyd` is not built, so `risha_brain.mcp_stdio` opens the controller link itself and cannot
    run while the product application holds the same port. `owner_mode/.mcp.json` points at the serial
    port; the guide says to stop `risha-mind` first.
11. **Model connection loss without a dead process.** If the network hangs while Claude Code stays alive,
    the CLI retries for a long time. The application treats 12 s without any message (while no tool is
    running) as a lost connection; the spec's "within 1.5 s" applies to the controller after a dead brain,
    which is tested, not to a silent network, which is only detected by that timer (tested with the fake
    client only).
12. **Background agent output style.** The agent role model returned a numbered or line-separated list even
    when told "no lists" (end-to-end background run). Spoken as is; the persona builder may want a rule.
13. **Motor figures.** Research note 06 (0.25 N-m rated, 0.85 N-m locked-rotor, about 260 g) and spec.json
    (0.2 N-m, 250 g): neither is used by the application layer.
