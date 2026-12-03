> **Historical record (design revision A, protocol 1.x).** Kept unchanged for reference. Its numbers were
> measured in earlier runs, not in the revision B run of 2026-12-03, and several are out of date (test
> counts, speeds, joy figures). The current record is `VERIFICATION.md`.

# Verification record: brain core

Everything below was run in the project container (Linux x86-64, Python 3.13.18,
claude_agent_sdk 0.2.172, mcp 2.3.0, pytest 9.1.1, pytest-asyncio 1.5.0) on 2026-12-01.
**Nothing was run on hardware.** The body in every test is `risha_brain.virtual_mcu`, this
package's own model of the safety controller; it has not been compared with the C++ firmware.

## 1. The test suite

```
$ cd robot/brain && python3 -m pytest tests -q
362 passed in 22.61s
```

Wall time 23.1 s (target: under two minutes). By file:

| File | Tests | What it covers | Time base |
|---|---|---|---|
| `tests/test_codec_vectors.py` | 180 | All 163 golden vectors (116 frame, 14 range, 21 error, 12 stream; streams also byte by byte and with random cuts), CRC check value, bounded buffer, limits checksum, every message at its range ends, single-bit errors, transport URLs | none |
| `tests/test_virtual_mcu.py` | 74 | The virtual controller: boot, hello, link loss, frame and command checks, the 14 range vectors over the wire, limit read-back against the vectors, duplicates, leases and intents, joints, postures, wheels, knock, lights, every reflex row, every fault, the thermal and battery ladders, unknown bodies, dev messages, docking, state changes, battery and temperature models, and a 12,000-tick fuzz of limits | controller ticks (exact) |
| `tests/test_link.py` | 13 | `Link` against the virtual controller over TCP in real time: hello and limits, refusal to send out-of-range fields, retries and duplicates, three failed attempts then reconnect, silence detection, server restart, STOP pre-emption, stream commands, boot and version mismatch, second client, event-gap resync and unknown frames, the serial path on a pseudo-terminal, the command-line server in another process | real time |
| `tests/test_body.py` | 18 | `Body`: snapshot, heartbeats for a simulated minute, leases only while a move is watched, refusals leave no lease, behaviour cancelled means the controller stops the move, pad, owner and battery rules, speech rule, clamping, steady gaze, driver priority, knock, stop, table edge, navigation and stuck, wheel slip, unknown body, lights, faults, events | simulated |
| `tests/test_tools.py` | 35 | The 16 tools: definitions generated from the spec, 22 refused argument cases, clamping and defaults, every tool with valid and invalid use, errors that never escape, owner-only pad leaving, and the in-process Agent SDK server through an MCP client | simulated |
| `tests/test_policy.py` | 30 | Roles and the 30-minute unlock, guest and owner tool sets, money and developer switch, stop always allowed, crest rules, remote sessions, quiet hours, confirmation (yes, no, time-out, broken, unlock expired), spend cap, audit log file, hook and `can_use_tool` shapes, policy in front of the tools | simulated or none |
| `tests/test_reflex.py` | 12 | Acknowledgement within 150 ms, acknowledgement without the link, going quiet, thinking pose, idle life, no behaviour means no lease, tail tick at 0.5 Hz and task expiry, offline mode and its intents, stuck, stop, remote-session disclosure | simulated |

The same suite on Python 3.11.18 (a scratch environment without the Agent SDK or `mcp`):

```
$ <scratch>/venv311/bin/python -m pytest tests -q -p no:cacheprovider
360 passed, 2 skipped in 22.51s
```

The two skipped tests are the ones that need `claude_agent_sdk` and `mcp`.

## 2. Do the tests notice when something is broken?

Three deliberate faults, each in a scratch copy of the package (the repository copy was not
touched), full suite each time. These runs were made when the suite had 361 tests, one fewer than
now:

| Fault put in | Result |
|---|---|
| Virtual controller no longer clamps joint targets to the soft range | `3 failed, 358 passed`: `test_joint_move_clamps_to_soft_range_and_speed_cap`, `test_dev_messages_are_gated`, `test_fuzz_limits_hold_whatever_the_brain_sends` |
| Virtual controller ignores heartbeat loss | `5 failed, 356 passed`: `test_heartbeat_loss_makes_safe`, `test_worst_case_brain_loss_sits_within_deadline`, `test_heartbeat_with_payload_is_refused_and_does_not_reset_timer`, `test_lights_follow_the_link`, `test_three_failed_attempts_stop_the_heartbeat_then_reconnect` |
| Body keeps renewing after its local behaviour is cancelled | `2 failed, 359 passed`: `test_local_behaviour_gone_means_the_spine_stops_the_move`, `test_steady_gaze_keeps_renewing_until_replaced` |

Limits are read at run time: with `RISHA_PROTOCOL_DIR` pointing at a scratch copy of the protocol
files in which the forward cap was changed to 150 mm/s and the H1 soft maximum to 90 degrees, the
virtual controller followed the copy:

```
ack: ('OK_CLAMPED', 1)
cruise mm/s: 150.0
ack: ('OK_CLAMPED', 4)
H1 cdeg: 9000.0 crc32: 0x5D8ACE8B
```

## 3. Numbers measured

Controller time (the virtual controller's own 5 ms ticks; exact, repeatable):

| What | Measured | Limit or expectation |
|---|---|---|
| Sit to stand | 815 ms from the command to MOTION_END (800 ms of hip travel after the simulated 20 ms power-up wait) | 0.8 s |
| `go` 60 cm at 200 mm/s | 3355 ms, MOTION_END distance 600, heading 0 | "about 3.4 s" in PROTOCOL.md 11.4 |
| Heartbeats stop while driving at 200 mm/s: wheels begin to brake | within 105 ms of the last heartbeat | 100 ms + one tick |
| Heartbeats stop at 350 mm/s in the tall pose: seated | within 1500 ms of detection and within 1133 ms + two ticks (test `test_worst_case_brain_loss_sits_within_deadline`) | 1500 ms |
| Heartbeats stop, tall pose, standing still: seated | 1055 ms after the last heartbeat (100 ms to detect, 958 ms of hip travel at 45 deg/s) | 1500 ms from detection |
| Intent expiry | motion ends 250 to 255 ms after acceptance | 250 ms + one tick |
| Lease expiry (500 ms lease) | motion ends 500 to 505 ms after the LEASE | lease + one tick |
| Cliff bit sets | 10 to 15 ms after the reading goes over the trigger | 10 ms + one tick |
| Back-off after a cliff stop | at most 20.01 mm | 20 mm |
| Table edge at 350 mm/s (world model): where the axle stops | more than 5 mm short of the edge | on the table |
| Velocity run asked for 350 mm/s for ever | ends between 950 and 1000 mm of path | 1000 mm |
| Fuzz: 12,000 ticks, a random command every third tick, more than 200 accepted motions | no joint outside its soft range or over its speed cap, body speed within -100 to 350 mm/s, yaw within 90 deg/s, rim speed change within the brake rate, speeding up within 600 mm/s2, every accepted command ended by MOTION_END | checklist S10, S11 |

Simulated time (the event loop's virtual clock; link, body, tools and reflexes all run on it):

| What | Measured | Budget |
|---|---|---|
| Voice turn: call until the controller accepted the acknowledging head tilt | 0 ms of simulated time (no timer is involved) | 150 ms |
| Voice turn: call until the head joint has moved in the controller | at most 20 ms | 150 ms |
| Tail tick while a task is open | 9 to 11 full cycles in 20 s, +/-12 degrees | 0.5 Hz |
| `go` 1 m with the floor confirmed | 3.3 to 3.8 s, one first LEASE and one more per second | - |
| Stuck (wall, or wheel slip) | reported after 3 s | 3 s |

Real time on this container (`python3 examples/measure_latency.py 10`; Python on both ends, virtual
controller in the same process, loopback TCP):

```
voice acknowledgements: 25 (budget 150 ms)
  call -> controller accepted the move: median 0.65 ms, max 1.32 ms
  call -> head joint moving:            median 4.33 ms, max 5.95 ms
heartbeat age seen by the controller over 1012 STATE frames: median 30.0 ms, 99th percentile 50 ms, max 50 ms (lost at 100 ms)
link: 0 retries, 0 link failures, 0 controller ticks slipped
```

These numbers do not include a wake word, speech recognition, USB or real servos. They show only
that the local path adds about a millisecond in this process.

## 4. The command-line server and a client in another process

```
$ python3 -m risha_brain.virtual_mcu --port 27993 --body glide --table=-300,900,-400,400
virtual spine: body glide, listening on tcp://127.0.0.1:27993
```

A separate Python process connected a `Body` to `tcp://127.0.0.1:27993` and called four tools:

```
posture: Now in posture stand.
go: Moved 86 cm forward of 100 cm. Stopped: edge of the surface ahead. Posture is now sit.
look: Looking at yaw 45, pitch 10.
stop: Stopped. Sitting down.
1321 STATE frames; heartbeat age median 30 ms, max 55 ms; retries 0, link failures 0, limits_ok True
```

(The table edge is at x = 900 mm; the robot stopped by itself at 860 mm and sat.) Port 27993 was used
instead of the default 27182 so as not to collide with other builders on the same machine; the
default port itself was not exercised.

## 5. The example in API.md

```
$ python3 examples/quickstart.py
posture: Now in posture stand.
go: Turned 90 deg left, moved 40 cm forward. Stopped: done.
status: Battery 76 % (11.8 V); not on the pad. Posture stand; controller ready. Crest up: camera on, microphones on. Body: glide (identity ok). Servos up to 30 C (N1); thermal step normal. Faults latched: none; last fault: none; last reflex: none. Mode: product; guest (locked).
state: posture=stand pose=(0 mm, 400 mm, 90 deg) battery=76% crest=up body=glide faults=[]
```

## 6. Protocol checklist (PROTOCOL.md section 16), brain items

| Item | Where it is tested |
|---|---|
| K1 to K8 (codec) | `test_codec_vectors.py`; K5 also over the wire in `test_range_vectors_are_refused_with_the_detail_given` |
| B1 0x00 then HELLO, repeat every 250 ms, refuse on ERR_VERSION | `test_boot_and_version_mismatch`, `test_tcp_hello_limits_telemetry_and_heartbeat`. Opening a real device raw: pseudo-terminal only |
| B2 heartbeat every 50 ms from the same loop | `test_heartbeats_keep_the_link_for_a_simulated_minute...`, real-time figures above (max age 50 to 55 ms). Not measured on a Pi |
| B3 two counters, 50 ms, two retries, one command outstanding, no retry after STOP | `test_retry_after_a_lost_response_does_not_execute_twice`, `test_stop_gives_up_the_waiting_command` |
| B4 three failures: stop the heartbeat, start again with HELLO | `test_three_failed_attempts_stop_the_heartbeat_then_reconnect`, `test_stream_commands_and_three_misses` |
| B5 only local behaviours send LEASE and RENEW | `test_stand_go_and_leases_only_while_the_move_is_watched`, `test_local_behaviour_gone_means_the_spine_stops_the_move`, `test_no_behaviour_no_lease`, `test_idle_life_moves_only_when_nothing_else_does` |
| B6 DOCK_APPROACH and LEAVE_DOCK never from a model request alone | `test_posture_rules_pad_owner_and_battery`, `test_leaving_the_pad_needs_the_owner_not_just_a_tool_call`; the tools have no argument for either flag |
| B7 ACK means started, MOTION_END gives the outcome, GET_STATUS after an EVENT gap | every Body motion test; `test_event_gap_fetches_status_and_unknown_frames_are_dropped` |
| B8 unknown enum values, bits and ids tolerated | same test; `test_enum_and_bit_helpers_tolerate_unknown_values` |
| B9 read the limits, check the checksum, show the controller's numbers | `test_tcp_hello_limits_telemetry_and_heartbeat`, `test_snapshot_has_what_the_brain_needs` |
| B10 serial path and tcp:// with default port | `test_transport_url`, `test_serial_device_path_through_a_pseudo_terminal` |

The spine items S1 to S18 are exercised on the virtual controller by `test_virtual_mcu.py`. S1 (20 ms
answer time) and S18 (no dynamic memory) say nothing about a Python model and are not claimed.

## 7. What was not tested, and why

- **Hardware, all of it:** USB CDC to an RP2350, the brain-alive GPIO line (there is only a hook for
  it), real servo buses, the stop button, real sensors, real timing on a Raspberry Pi. Not tested on
  hardware.
- **The C++ firmware or its host build:** it did not exist in this directory while this was built.
  The virtual controller and the firmware have never exchanged a byte. Where PROTOCOL.md left room,
  the two may differ; the readings taken here are in `SPEC_ISSUES.md`, section A.
- **A real language model:** no model call is made anywhere in this package or its tests. The Agent
  SDK server was exercised through an in-memory MCP client, and the hook and `can_use_tool` callbacks
  by calling them directly with the shapes the SDK documents; they were not run inside a live
  `query()` session.
- **Real audio, camera and eye displays:** the devices are simulations that record requests. Speech
  duration is an estimate from word count.
- **The serial transport on a real serial device:** tested against a pseudo-terminal only.
- **Default TCP port 27182:** not bound in these runs (see section 4).
- **Long runs:** the longest simulated run is about five minutes; the longest real-time run 15 s.
  The task board's 30-minute expiry is checked as a default value and exercised with the expiry
  shortened to 60 s.
- **Battery and temperature models:** made-up first-order models (see `SPEC_ISSUES.md` section C);
  the tests check that they move in the right direction, not that they are right.

## 8. What was dropped or cut down

- Self-collision in the kinematic dry run of `play` clips: not implemented (needs geometry). Range,
  speed, duration and "no hips, no wheels" are checked.
- Steady gaze uses a one-to-one cancellation of body yaw, pitch and roll, not the neck geometry.
- `go_to` is straight-line navigation to a point: no obstacle avoidance and no real marker
  detection (the pad and person positions are set on the simulated vision device).
- Offline mode covers the fixed intents and the queue for notes. Home Assistant scenes and keyword
  recall of stored memory are not here (they belong to other processes).
- Wade: recognised and reported; nothing moves it (as in protocol 1.x).
- No stdio MCP server and no Agent SDK application: those are the next builder's, on top of
  `ToolBox` and `build_body_server`.

---

# Application layer (added by the application builder)

Everything below ran in this container: Linux x86-64, Python 3.13.18, claude_agent_sdk 0.2.172 (bundled
Claude Code 2.1.308), mcp 2.3.0, pytest 9.1.1, the `claude` program 2.1.334, Playwright from the
pre-installed Node package. Model calls used this container's own sign-in; no API key was set and no
credential was read or printed. **Nothing was tested on hardware.**

## A1. Tests (no model, no cost)

```
$ python3 -m pytest tests -q
380 passed in 43.97s
$ python3 -m pytest tests/test_app_session.py tests/test_app_mcp_stdio.py tests/test_app_demo.py -q
18 passed in 24.70s
```

380 = the core's 362 plus 18 new. The new tests drive `RishaApp` with a scripted fake client
(`tests/fake_client.py`) against the virtual controller over loopback TCP, in real time:
- a turn speaks streamed sentences; acknowledgement under 150 ms; the `[state]` line carries posture,
  crest, role and body; a tool call moves the head and is recorded;
- a guest's `places name_here` is denied by the hook; `Stop!` during `go 60 cm` stops in under 200 ms
  (x under 400 mm, seated) and interrupts the model; the Claude Code process dying gives the safe state, an
  offline notice and the offline fallback; a hung connection is caught by the stall timer;
- the spend cap stops model turns; the context guard and a photo both recycle the session (with a recap);
  barge-in interrupts and runs the new turn; a policy "ask" is answered by a spoken "yes"; "think hard"
  switches to the deep role only for the owner after a spoken yes and switches back;
- `say` is hidden, the three servers are `alwaysLoad`, `tools=[]`, permission mode "default",
  `allowed_tools=[]`; the routing file's models are the spec's `model_routing` ids;
- an API key file reaches only the child environment and never the event log (a dummy value);
- memory remember/recall/forget, persona loading with and without files, the sentence chunker;
- the stdio MCP server through the mcp package's stdio client (subprocess): 16 tools with
  `anthropic/alwaysLoad`, status, posture, a clamped go, see with an image, a refused express (error
  flag), stop, and the audit file;
- the viewer server: page, server-sent events, `/say` runs a turn, `/inject` crest and cliff, recorder,
  and the replay export under 1 MB.

Bugs these tests found and that were fixed: the thinking pose delayed the model request by about 400 ms;
`Reflexes.thinking(False)` undid the model's `look`; a barge-in that arrived before the request was sent
was lost; the safe-state event was emitted before the robot had sat; the memory tools' error flag used
the wrong key; the stdio server lost the error flag (`is_error` versus `isError`).

## A2. End-to-end with the real model (e2e/REPORT.md)

```
$ python3 e2e/run_e2e.py
== look ... -> PASS ... == pull_plug ... -> PASS
$ head -13 e2e/REPORT.md | tail -1
10 of 10 passed. Total reported cost USD 0.0107.
```

Ten scenarios (look and speak; stand, go and knock; photo with the crest up and at half; a guest asking for
an owner-only action; a background task with the tail ticking; stop in the middle of a move; stairs;
Claude Code process killed during a move; drive towards the table edge; the whole brain process killed
during a move). All passed in two full runs (the first before the fixes above, the second on the final
code; the report and transcripts are from the second). Each scenario ran once per full run, so this is
not a reliability figure. In the photo scenario the model did not call `see` the second time (it read the
crest position from the `[state]` line); the tool refusal path was exercised in the viewer's scripted run
instead (audit: `deny body__see · hook · camera_unavailable`).

## A3. Owner mode

```
$ python3 -m pytest tests/test_app_mcp_stdio.py -q
1 passed in 6.27s
$ claude -p "You are a small robot. Stand up, then roll forward 30 cm, then tell me your battery level in one sentence." \
    --mcp-config <scratch>/.mcp.json --strict-mcp-config \
    --allowedTools "mcp__body__posture,mcp__body__go,mcp__body__status" \
    --output-format json --model <the voice model in model_routing.json>
exit 0 (11.7 s wall)
{'is_error': False, 'num_turns': 4, 'result': "I'm standing and have rolled 30 cm forward. Battery is at 76% (11.8 V).",
 'total_cost_usd': 0.009609, 'duration_ms': 6715}
audit file: mcp__body__status, mcp__body__posture, mcp__body__go decisions (allow, role owner) and three tool_call entries
```

The scratch `.mcp.json` was `owner_mode/.mcp.json` with `"command": "python3"`, `"args": ["-m",
"risha_brain.mcp_stdio", "--virtual", "--audit", ...]` and `PYTHONPATH` set to this directory. The run
used this container's sign-in, not an owner's; the owner sign-in flow over SSH (`claude auth login`) was
not tested. Prompt size of that Claude Code session: about 41,000 tokens per request (cache), against
about 5,500 in product mode.

## A4. The terminal console

```
$ printf 'hey risha, wiggle your tail once and say hi in five words\n/status\n/quit\n' | python3 -m risha_brain.app --time 10:30 --fast
Risha is ready (model connected; persona: built-in default). Type to talk, /quit to leave.
Battery 76 % (11.8 V); not on the pad. Posture sit; ... Mode: product; guest (locked).
Risha: Sure, wiggling now.
Risha: Hi, good to see you.
```

## A5. The viewer, recording and replay

```
$ python3 -m risha_brain.demo --port 8772 --time 10:30 --script demo/hello.json --record --no-idle
Risha viewer at http://127.0.0.1:8772/  (model connected)
> Hi Risha! Look up at me and say hello.   ... (7 utterances, a crest change, a stop, a pick-up)
recording written: .../demo/recordings/hello.json (219 KB, 582 items)
$ node demo/shoot.js http://127.0.0.1:8772/ <scratch> 6,14,22,30,38,46,54
{"errors":[]}
$ python3 -m risha_brain.demo.export demo/recordings/hello.json media/replay.html
media/replay.html: 254852 bytes
$ node demo/shoot.js file://.../media/replay.html <scratch> 22 1440 1000 dark     -> {"errors":[]}
$ node demo/shoot.js file://.../media/replay.html <scratch> 40 390 844           -> {"errors":[]}, page width 390 px
```

Screenshots were looked at and fixed: the crest was drawn as two broken pieces, the tail as a bar, the
speech bubble covered the head, the thinking dots overlapped the bubble, tyres vanished in dark mode, the
phone layout scrolled sideways (530 px wide at a 390 px viewport), disabled replay buttons looked active
and new viewers saw no audit history. Saved in `media/`: `viewer-live-photo.png`, `viewer-live-stop.png`,
`replay-dark.png`, `replay-phone.png` (quantised PNGs, 41 to 67 KB). In the recorded run: "Stop!" during
`go 60 cm` was a local stop in 0.4 ms and the robot stopped at 238 of 600 mm; the second photo with the
crest at half was refused by the policy hook ("shutter closed") and Risha said so.

## A6. Latency (LATENCY.md)

```
$ python3 e2e/measure_latency.py 3
| chat | 3 | 1 | 532 | – | 785 | 804 | 1 | 0.0011 |
| look | 3 | 1 | 1528 | 577 | 1542 | 1556 | 2 | 0.0013 |
| move | 3 | 1 | 758 | 868 | 868 | 4600 | 3 | 0.0016 |
$ python3 e2e/probe_tool_loading.py A2 B2 C2      (twice; and A B C twice)
```

Container, not a Pi 5; no audio stages measured.

Note on the end-to-end and latency runs: the skills index in the system prompt was read from this
container's `~/.claude/skills`, which holds one unrelated skill (`session-start-hook`), so its name and
description were in Risha's prompt during those runs; the model never used it. `make_stack()` now reads
no `~/.claude/skills` for a simulated robot (only `persona/skills/`); the runs were not repeated after
this change.

## A7. Not tested, and why

- Anything on hardware: serial link to an RP2350, sensors, the camera, the speaker, Pi timing, systemd
  units, udev rules, the install steps in `docs/RUN_ON_ROBOT.md`.
- Voice engines: none of openWakeWord, Moonshine, Smart Turn, Deepgram Flux or Piper is installed and no
  speech model was downloaded (as instructed); the adapters only import without their engines. Their API
  calls are from memory and marked (unverified) in the code.
- Product mode with an API key: the key-file path was tested with a dummy value and no connection; no
  model call used an API key. The spend meter was fed from `total_cost_usd` as this sign-in reported it.
- A network that hangs while Claude Code stays alive (only the fake-client stall test).
- The background agent (`delegate`) ran once per full end-to-end run; "think hard" (deep role) only with
  the fake client.
- The owner's own sign-in over SSH and Remote Control: not possible here.
- Owner mode and product mode sharing the body: needs `bodyd`, not built.
- The default port 8765 was not used (other builders share the machine); ports 8771, 8772 and 0 were.

## A8. Dropped or cut down

- No `voiced` service loop with real audio; the console stands in.
- The viewer drives only the virtual controller; it cannot attach to a real one yet.
- The audit log path is not a command-line option of the console or the viewer.
- Expression keyframes from `persona/expressions.json` are not wired into `express` (the file did not
  exist while building and its format is not specified); only its names are read.
- No Home Assistant or other owner MCP servers are attached in product mode; the policy rules for them
  are the core's.

## 2026-12-03: changes from the integration work (robot/integration)

These changes came from the differential test of the virtual controller against the C++ host build.
Each one is backed by a test that fails on the code before the change. Full details are in
`robot/integration/REPORT.md` (ids py-1 to py-3).

**Changes:**

- `risha_brain/virtual_mcu/core.py`
  - STATE_CHANGE carries the reason of its cause (PROTOCOL 10.3). Before, it was always NONE.
    New field `tick_reason`, set by reflexes, by motion ends other than DONE or SUPERSEDED, and by
    aborts.
  - The reflex sit and the SIT/TUCK motion keep running, and stay busy, until MOTOR_ENABLE is low
    200 ms after the hips arrive (PROTOCOL 13.1, 8.4). Before, they ended when the hips arrived, so
    a STAND sent in the next 200 ms was accepted while the motors were about to go off.
- `risha_brain/virtual_mcu/__main__.py`: new option `--thermal-time-scale`, default 0. The served
  host build reports the SIM_INPUT temperatures as they are (PROTOCOL 18.6). The library default of
  `VirtualMCU` is unchanged.
- `e2e/run_e2e.py` (test tooling): new options `--controller-url URL` and `--out DIR`. With them it
  runs against an external controller. `SimInputWorld` plays the desk into that controller through
  SIM_INPUT, and the pull-plug scenario watches the external controller. Without the options its
  behaviour is unchanged.

**Tests:**

- Three tests added to `tests/test_virtual_mcu.py`:
  - `test_reflex_sit_stays_busy_until_motor_enable_is_low`
  - `test_state_change_carries_the_reason_of_its_cause`
  - `test_served_host_build_reports_the_sim_input_temperature`
- Two existing tests changed, because they asserted the old, deviating behaviour:
  - `test_posture_cycle_and_reported_values` now asserts that MOTOR_ENABLE is low at the SIT
    MOTION_END, and that the duration is the hip time plus 200 ms.
  - `test_worst_case_brain_loss_sits_within_deadline` now checks the hips' arrival against the same
    1133 ms + 2 ticks bound. It adds a check that seated with MOTOR_ENABLE low is within 1500 ms and
    within 1133 + 200 ms + 2 ticks.
- With the old core.py and __main__.py: 5 failed, 72 passed in test_virtual_mcu.py.

**Result:**

```
$ cd robot/brain && python3 -m pytest -q -p no:cacheprovider
383 passed in 47.20s
```

Before these changes the suite had 380 tests, all passing.

**Model runs:** the e2e motion and failure scenarios (stop, model_lost, edge, pull_plug, go_knock)
ran with the real model against the C++ host. All 5 passed, total USD 0.0038. See
`robot/integration/e2e/REPORT.md`. Nothing ran on hardware.
