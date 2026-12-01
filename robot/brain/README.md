# Risha brain core (`risha_brain`)

The part of Risha's brain that has no language model in it: the link to the safety controller, a
Python model of that controller to test against, the Body the rest of the brain uses, the 16 body
tools, the brain-side policy layer and the local reflex behaviours. The Agent SDK application, the
stdio MCP server and the persona are built on top of this package by other builders.

Nothing here has been run on hardware. Everything is tested against the virtual controller in this
package; see `VERIFICATION.md` for what was run and what was not.

## Use

```
cd robot/brain
python3 -m pytest tests -q                      # 362 tests, about 25 s
python3 examples/quickstart.py                  # virtual controller + Body + three tools
python3 -m risha_brain.virtual_mcu --port 27182 # the virtual controller on a TCP port
python3 examples/measure_latency.py 10          # real-time acknowledgement and heartbeat timing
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
| `risha_brain/virtual_mcu/core.py` | `VirtualMCU`: the PROTOCOL.md state machine, command checks C1 to C12, reflex rows R4 to R23, faults, Glide kinematics, world, battery, temperatures, fault injection |
| `risha_brain/virtual_mcu/server.py`, `__main__.py` | Runs it in real time on a TCP port, or in process; the command line |
| `risha_brain/body/body.py` | `Body`, `BodyState`, `MotionResult`; leases and intents renewed only by local behaviours; driver priority; stuck detection; local navigation |
| `risha_brain/body/devices.py` | Simulated crest, eyes, speaker, camera, microphones, vision, places, task board |
| `risha_brain/body/gestures.py` | The 13 expression states and the clip checker and player |
| `risha_brain/tools/schema.py` | Tool definitions and validation rules generated from `spec.json` `body_tools` |
| `risha_brain/tools/toolbox.py` | `ToolBox.call_tool` and `build_body_server` |
| `risha_brain/policy.py` | `Policy`, `AuditLog`, `SpendMeter`; PreToolUse hook and `can_use_tool` |
| `risha_brain/reflex.py` | `Reflexes`: voice acknowledgement, thinking pose, idle life, tail tick, offline mode, stuck |
| `risha_brain/simtime.py` | An asyncio loop with a virtual clock, for fast deterministic tests |
| `risha_brain/data/*.json` | Decisions this package had to make: tool defaults, expression keyframes, policy defaults |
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
- The serial transport was tested on a pseudo-terminal only. The brain-alive GPIO line is a hook
  (`Link(alive_line=...)`) with no implementation.
- Speech, wake word, vision and the eye boards are simulated devices that record what they were
  asked to do.
