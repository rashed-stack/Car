# Risha brain core (`risha_brain`)

The part of Risha's brain that has no language model in it: the link to the safety controller, a
Python model of that controller to test against, the Body the rest of the brain uses, the 16 body
tools, the brain-side policy layer and the local reflex behaviours. The Agent SDK application, the
stdio MCP server and the persona are built on top of this package by other builders.

Nothing here has been run on hardware. Everything is tested against the virtual controller in this
package; see `VERIFICATION.md` for what was run and what was not.

**Revision B (2026-12-03).** The package now follows design revision B (`design/spec.json`) and protocol
2.0. The figures of that day's runs are kept in `VERIFICATION.md` sections 1 onward; the current figures
are in its section 0 and in the line under "Use" below. What changed is in
`PROGRESS_REVB.md`; new spec questions under "Revision B" in `SPEC_ISSUES.md`; places where the C++
firmware does not follow PROTOCOL.md in `FIRMWARE_FINDINGS.md`. The record of the revision A runs is kept,
unchanged, in `VERIFICATION_REVA.md`.

**Review fixes (2026-12-04).** The confirmed findings of the brain and app review are fixed; each fix, its
test and the proof against the old code are in `review/mind/FIXES-brain-and-app.md`. Six questions went to
the spec owners as proposals Q13-Q18 and are logged by name at start (`SPEC_ISSUES.md`, "Review fixes").
Install from `requirements-robot.lock` (pinned, with hashes). Figures of that day: `VERIFICATION.md` section 0.

**Revision C (2026-12-16, APPLY.md step 8).** The package follows design revision C and protocol 2.1.
Driving: `go` at 0.15 m/s (0.18 m/s only with the floor confirmed), slow pace fixed at 0.075 m/s (0.025
back, 25 deg/s on the spot, 15 deg/s in an arc), `distance_cm` -20..100, a negative distance only as a
straight retrace of the path just driven (at most 20 cm), `go` refused while seated or tall and `go_to`
stands first, speed and yaw together only inside the arc rule (30 deg/s). Six cliff readings, the side
row named "beside me"; ERR_REVERSE_NOT_RETRACE and ERR_POSTURE said in plain words; no TALL in slope
mode. Q22: the link compares `limits_ext_crc32`; on a mismatch every motion tool is refused. Privacy and
security: house classes per entity with a guest switch that is off until the owner answers (Q25);
confirmation by a crown hold of at least 1 s or the phone, a spoken yes only for forget (Q26); money
fields and values never sent, the owner table read-only (Q17); retention 90/7/30 days and messages 7
days (Q13); no developer switch (Q15); no `--local-console`, the camera in a remote session only after a
crown hold that comes after the announcement, with a shutter chime and an eye flash (Q18);
`leave_message` and `forget_me` for guests (Q31). Q19/Q23: the express tool plays a generated copy of
`persona/expressions.json` (`scripts/gen_expressions.py`, mapping in `data/expression_map.json`). The virtual controller follows the revision C rules. Report:
`design/rev-c/apply/brain/REPORT.md`.

## Use

Last full run: <!-- suite-count -->2229 passed in 672 s (2026-12-19)<!-- /suite-count --> (written by `scripts/doc_counts.py` from the run's own summary line).

```
cd robot/brain
python3 -m pytest tests -q                      # see the figure below
python3 scripts/doc_counts.py                   # runs the suite and writes its figure into README and VERIFICATION
python3 examples/quickstart.py                  # virtual controller + Body: stand, glide 40 cm, sit
python3 -m risha_brain.virtual_mcu --port 27182 # the virtual controller on a TCP port
python3 examples/measure_latency.py 10          # real-time acknowledgement and heartbeat timing
python3 scripts/hb_stress.py --host PATH/risha_mcu_host --seconds 600 --load 2   # heartbeat under load, no model calls
```

`API.md` is the interface for the next builders: import paths, constructors, method tables and the
example. `SPEC_ISSUES.md` lists what was found unclear or wrong in the spec and the protocol and what
this package does instead.

Requirements: Python 3.11 or later; no third-party package for the core; `claude_agent_sdk` for
`build_body_server`; `pytest` and `pytest-asyncio` for the tests (`jsonschema` and `mcp` are used by
two tests and come with the Agent SDK). `pip install -e .` works but is not needed.

## Layout

| Path | What it is |
|---|---|
| `risha_brain/paths.py` | Finds `protocol/*.json` and `design/spec.json` (or `RISHA_PROTOCOL_DIR`, `RISHA_SPEC`). No limit is copied into this package |
| `risha_brain/link/codec.py` | Codec driven by `protocol/messages.json`: COBS, CRC-16, every message, the ERR_RANGE check, limits checksum |
| `risha_brain/link/transport.py` | Serial device path (raw termios), `tcp://host:port`; the in-process pipe is in `virtual_mcu/server.py` |
| `risha_brain/link/link.py` | `Link`: hello, two sequence counters, stop-and-wait with retries, STOP pre-emption, heartbeat, limits read-back, event-gap resync, reconnect |
| `risha_brain/link/hb_helper.py` | The heartbeat helper process (since 2026-12-04, review/mind/FIXES-leftovers-brain.md item b): sends HEARTBEAT on the link's device in the real-time class while the brain's event loop checks in every 20 ms; stops 1.0 s after the last check-in, so a stuck brain still loses the link |
| `risha_brain/app/spend_estimate.py` | Cost estimate of a model turn cut off before its result message (review I-4), counted toward the monthly cap |
| `risha_brain/virtual_mcu/core.py` | `VirtualMCU`: the PROTOCOL.md state machine, command checks C1 to C14 (C14: the neck and head envelope), reflex rows R4 to R24, faults, Glide kinematics, world, battery, temperatures, fault injection |
| `risha_brain/virtual_mcu/server.py`, `__main__.py` | Runs it in real time on a TCP port, or in process; the command line |
| `risha_brain/body/body.py` | `Body`, `BodyState`, `MotionResult`; leases and intents renewed only by local behaviours; driver priority; stuck detection; local navigation |
| `risha_brain/body/devices.py` | Simulated crest, eyes, speaker, camera, microphones, vision, places, task board |
| `risha_brain/body/gestures.py` | The 13 expression states and the clip checker and player |
| `risha_brain/tools/schema.py` | Tool definitions and validation rules generated from `spec.json` `body_tools` |
| `risha_brain/tools/toolbox.py` | `ToolBox.call_tool` and `build_body_server` |
| `risha_brain/policy.py` | `Policy`, `AuditLog`, `SpendMeter`; PreToolUse hook and `can_use_tool` |
| `risha_brain/house_rule.py` | What a house call does, read from its name and arguments, and the closed list of security calls a crown hold may approve (everything else needs the paired phone; round 6, fix round 2) |
| `risha_brain/reflex.py` | `Reflexes`: voice acknowledgement, thinking pose, idle life, tail tick, offline mode, stuck |
| `risha_brain/simtime.py` | An asyncio loop with a virtual clock, for fast deterministic tests |
| `risha_brain/data/*.json` | Decisions this package had to make: tool defaults, expression keyframes, policy defaults. Where `design/spec.json` now gives a figure (revision B `body_tools_defaults`, `brain.policy_defaults`) the spec's figure is used |
| `tests/` | `harness.py` drives the controller tick by tick; `simstack.py` builds a whole simulated robot |
| `examples/` | `quickstart.py`, `measure_latency.py` |

## How the layers fit

```
tools.ToolBox  ->  policy.Policy (allow / deny / ask, audit)
      |
body.Body  (checks again, one lease per motion, renewals only while a local behaviour watches)
      |
link.Link  (frames, retries, heartbeat)  ->  serial path or tcp://  ->  safety controller
                                                                         (here: virtual_mcu)
reflex.Reflexes uses Body directly and never waits for a model.
```

The controller is the authority: it clamps, refuses and stops by itself, and sits the robot when
heartbeats stop. The layers above it add manners and clear explanations, not safety.

## Limits of this package

- The virtual controller follows the protocol document as this builder read it. It has not been
  compared with the C++ firmware. Where the document was unclear the reading is in `SPEC_ISSUES.md`.
- The plant is ideal: joints and wheels move exactly as commanded. There is no torque, mass or slip
  model beyond the injected faults.
- Where the C++ firmware and PROTOCOL.md differ, the virtual controller follows PROTOCOL.md
  (`FIRMWARE_FINDINGS.md`). The virtual controller has been run against the protocol's 21 scenarios,
  not compared line by line with the C++.
- The serial transport was tested on a pseudo-terminal only. The brain-alive GPIO line is a hook
  (`Link(alive_line=...)`) with no implementation.
- Speech, wake word, vision and the eye boards are simulated devices that record what they were
  asked to do.

---

## Application layer (product mode, owner mode, voice, viewer)

Added by the application builder on top of the core above. This is where Claude lives on the robot:
one long-lived Agent SDK session (`ClaudeSDKClient`) that moves the body only through the 16 body tools,
through the policy, with the safety controller (virtual here) having the last word. Nothing was run on
hardware. Test and run records: `VERIFICATION.md` (part "Application layer"), `e2e/REPORT.md`,
`LATENCY.md`. Issues found: `SPEC_ISSUES.md` section D.

### Use

```
cd robot/brain
python3 -m risha_brain.demo                       # live viewer: open http://127.0.0.1:8765 and talk to it
python3 -m risha_brain.demo --script demo/hello.json --record      # scripted run, writes demo/recordings/hello.json
python3 -m risha_brain.demo.export demo/recordings/hello.json media/replay.html   # one-file replay (no server)
python3 -m risha_brain.app --time 10:30           # the same application in a terminal (typed lines in, speech printed)
python3 e2e/run_e2e.py                            # the ten end-to-end scenarios with the real model; rewrites e2e/REPORT.md
python3 e2e/run_e2e.py --list                     # scenario ids; run some with: python3 e2e/run_e2e.py look stop
python3 e2e/measure_latency.py 3                  # three typical turns, three times each
python3 -m risha_brain.mcp_stdio --virtual        # owner mode: the body tools as a stdio MCP server (own virtual controller)
python3 -m pytest tests -q                        # core tests plus tests/test_app_*.py (fake model client, no cost)
```

The model runs need a signed-in Claude Code or `ANTHROPIC_API_KEY` in the environment (on the robot: a key
file, see `docs/RUN_ON_ROBOT.md`). The full end-to-end run of 2026-12-03 reported USD 0.0265 for the ten scenarios. Open
`media/replay.html` in any browser to see a recorded conversation without a model or a server.

In Python:

```python
from risha_brain.app.stack import make_stack
s = await make_stack(time_of_day="10:30")          # virtual controller, Body, policy, reflexes, RishaApp
r = await s.app.hear("Stand up and roll forward 30 centimetres.")   # TurnResult: spoken, tools, timings, cost
s.app.submit("Stop!")                             # non-blocking; "stop" is handled locally at once
await s.close()
```

`RishaApp(body, *, policy, reflex, toolbox, config, persona, memory, tts, client_factory,
stall_s)`: `start()`, `hear(text, bearing_deg=None, source="voice") -> TurnResult`, `submit(text)`,
`person_started_speaking(bearing)`, `interrupt()`, `local_stop()`, `on_event(fn)`, `events`, `turns`,
`speech_done()`, `background_done()`, `close()`. `make_stack(...)` also takes `controller_url` (a real
controller or another process), `owner=True`, `crest`, `memory_dir`, `persona_dir`, `client_factory`.

### What the application does on each utterance

1. Local stop words ("stop", "halt", "freeze", "hold up", "قف", "توقفي", "انتظروا", "khalas", ...) stop the body at once
   and interrupt the model turn. Arabic stems are matched for every gender and number (`data/stop_stems.json`,
   `app/stop_words.py`; round 4, fix round 2), with the Gulf endings after لا or ما ("لا تتحركين"), "stay
   here" pairs ("ضل محلك"), Arabic in Latin letters for a woman or a group ("wa2fi") and English phrases and
   misspellings ("stand still", "stahp"; fix round 3).
2. A pending confirmation (the policy's "ask") is answered by a crown hold of at least 1 s or on the phone
   (`app.crown_hold(seconds)`, `app.phone_answer(allow)`); a spoken no refuses; a spoken yes counts only to
   forget a note (revision C, Q26).
3. Speaking over a turn in progress (barge-in) interrupts it; the new utterance runs next.
4. The reflex layer acknowledges physically before anything remote happens (median 0.76 ms, at most
   1.37 ms to controller acceptance in the 2026-12-04 `measure_latency.py 10`, load 1.2; budget 150 ms); the thinking pose runs alongside the model request.
5. The prompt is a one-line `[state]` block (time, posture, battery, crest, role, body, pad, faults)
   plus the words. The system prompt (persona, expression names, skills index, a memory excerpt) stays
   fixed for the session so it caches.
6. Streamed text is cut into sentences and spoken as it arrives; body tools run through `ToolBox`, the
   policy runs as a PreToolUse hook and as `can_use_tool` (permission mode "default", nothing in
   `allowed_tools`, no built-in tools for anyone; revision C removed the developer switch, Q15).
7. After the turn: the spend meter is fed from the result's `total_cost_usd`; the session is recycled
   between turns when a photo entered the history or a request's prompt passed the context guard
   (set in `model_routing.json`).
8. If the Claude Code process dies, or nothing arrives for spec `brain.connection_loss_s` (12 s) while no tool runs, the body stops and
   sits, the reflex layer says once what still works offline, and the next utterance tries to reconnect
   or falls back to the offline intents.

Model routing is in `risha_brain/data/model_routing.json`, the only file here that names models (voice role
for the session, agent role for `delegate` background tasks, deep role for one turn when the unlocked
owner says "think hard" and then answers yes to the cost question; tested with the fake client only). Memory is plain Markdown under
`RISHA_MEMORY_DIR` (people.md, places.md, preferences.md, journal/, CLAUDE.md) with `remember`, `recall` and
`forget` tools. The persona is loaded from `robot/persona/` (`system_prompt.md`, `expressions.json`,
`skills/`) when present, otherwise from short built-in defaults; `persona.sources` says which.

### Layout (application layer)

```
risha_brain/app/          config.py (routing + defaults), persona.py, memory.py, session.py (RishaApp),
                          stack.py (whole simulated robot, scene camera), __main__.py (terminal console)
risha_brain/mcp_stdio.py  owner-mode stdio MCP server (same ToolBox, policy mode "owner", audit log)
risha_brain/voice/        base.py: WakeWord, SpeechToText, TurnDetector, TextToSpeech protocols, console
                          versions, SentenceChunker; adapters/: openWakeWord, Moonshine, Smart Turn,
                          Deepgram Flux, Piper (all untested, lazy imports)
risha_brain/demo/         server.py (HTTP + server-sent events, injections, recorder), static/index.html
                          (the viewer; also the replay page), export.py, __main__.py
risha_brain/data/         model_routing.json, app_defaults.json
owner_mode/               .mcp.json (for the robot), OWNER_MODE.md (sign-in, what works, open questions)
docs/RUN_ON_ROBOT.md      install on Raspberry Pi OS, users, services, API key file, first-boot checklist (untested)
e2e/                      run_e2e.py, REPORT.md, transcripts/*.json, measure_latency.py, latency.json,
                          probe_tool_loading.py
demo/                     hello.json (scripted conversation), shoot.js (Playwright screenshots), recordings/
media/                    replay.html (one file, 255 KB) and screenshots of the viewer
tests/                    fake_client.py, test_app_session.py, test_app_mcp_stdio.py, test_app_demo.py
LATENCY.md                measured latency and the tool-loading comparison
```
