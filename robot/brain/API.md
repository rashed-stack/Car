# risha_brain: public interface

For the builders of the Agent SDK application, the stdio MCP server, the persona and the evaluations.
Everything below was run in this repository's container against the virtual controller; nothing was
run on hardware. Import from `robot/brain` (add it to `sys.path`, or `pip install -e robot/brain`).

Requires Python 3.11 or later. The package itself needs only the standard library;
`build_body_server` needs `claude_agent_sdk`.

## 1. Start a virtual controller

```
cd robot/brain
python3 -m risha_brain.virtual_mcu --port 27182 --body glide
```

| Option | Meaning |
|---|---|
| `--port N` | TCP port, default 27182 (`0` picks a free port; the line printed at start names it) |
| `--host H` | Bind address, default `127.0.0.1` |
| `--body glide\|wade\|none\|unknown` | What the keel identity chip reports; `unknown` is a bad checksum |
| `--dev-jumper` | Sets DEV_JUMPER, so DEV_HIP_MOVE is accepted |
| `--boot-ms N` | Time spent in BOOT, default 0 |
| `--table X0,X1,Y0,Y1` | A table with edges at these coordinates in mm; the robot starts at 0,0 facing +x |
| `--pad X,Y` | Charging pad centre in mm |
| `--wall-x X` | A wall across the path at this x |
| `--battery-time-scale F` | Drains the battery F times faster |
| `--quiet` | Do not print the start line |

It serves one client and follows `protocol/PROTOCOL.md` section 18. In Python:

```python
from risha_brain.virtual_mcu import VirtualMCU, VirtualMCUServer, World

server = VirtualMCUServer(body="glide", world=World(table=(-300, 900, -400, 400), pad=(500, 0)))
port = await server.start_tcp(host="127.0.0.1", port=0)     # real time, over TCP
transport = server.connect_inproc()                           # or in process (works in simulated time)
server.mcu                                                    # the VirtualMCU: inspect it, inject faults
await server.close()
```

`VirtualMCU(body="glide", *, dev_jumper=False, host_build=True, boot_ms=0, world=None, limits=None,
self_test_ok=True, battery_time_scale=1.0, thermal_time_scale=1.0, motor_settle_ms=20)` is the pure
model: `feed(bytes)`, `tick()` (5 ms), `run(ms)`, `take_output() -> bytes`, `set_inputs(bits=[...],
cliff_mm=[...], depth_floor_mm=..., battery_mV=..., battery_pct=..., servo_temp_C=..., pitch_err_cdeg=...,
roll_err_cdeg=...)` (what SIM_INPUT does), `connection_closed()`, `reset()`. Fault injection beyond
SIM_INPUT is on `mcu.inject`: `blocked_joints` (set of joint indices: stall), `servo_temp` (dict joint ->
C), `imu_silent`, `cliff_sensor_silent`, `wheel_slip`, `internal_fault`, `drop_responses`,
`drop_commands`, `mute`. Every event it raised is in `mcu.event_log`.

## 2. Body

```python
from risha_brain.body import Body, Devices, MotionResult, BodyState

body = Body("tcp://127.0.0.1:27182")          # or "/dev/ttyACM0", or Body(Link(transport=...), devices)
await body.start(timeout=10.0)                 # hello, read limits, wait for first telemetry
state = body.state                             # BodyState, built from the latest telemetry
await body.close()
```

`Body(link: Link | str, devices: Devices | None = None)`. With no `devices` it makes simulated ones.

`BodyState` fields: `link_up`, `controller_state` ("READY", "MOVING", "DOCKED", "HELD", "FAULT",
"ESTOP", "SAFE_SIT"), `posture` ("sit", "stand", "tall", "tuck", "transition", "unknown"),
`joints_deg` (N1, N2, H1, H2, H3, T1, HL, HR; `None` when not available), `x_mm`, `y_mm`,
`heading_deg` (odometry; `pose` is the tuple), `speed_mm_s`, `yaw_rate_dps`, `pitch_deg`, `roll_deg`,
`battery_pct`, `battery_mV`, `charging`, `on_pad`, `crest` ("up", "half", "flat"), `faults`,
`inhibits` (tuples of protocol names), `body_type` ("glide", "wade", "none", "unknown"),
`identity_status`, `thermal_step`, `servo_temp_C`, `cliff_mm`, `floor_ahead_mm`, `floor_confirmed`,
`active`, `leases`, `age_ms`; properties `seated`, `held`, `stop_latched`.

Motion methods are coroutines that return when the motion has ended (or was refused). All return
`MotionResult(ok, reason, code, clamped, distance_mm, turn_deg, posture, taps)`: `reason` is plain
words, `code` a protocol name ("DONE", "CLIFF", "ERR_POSTURE", ...) or a local one ("NO_LINK",
"BUSY", "STUCK", "TIMEOUT", "ON_PAD", "BATTERY", "ESTOP", "HELD", "SPEAKING").

| Method | Notes |
|---|---|
| `move_joints(targets_deg, *, duration_ms=0, hold_gaze=False, max_speed_dps=None, driver="agent", name="move")` | Joint names N1, N2, H1, H2, H3, T1; degrees |
| `start_move(targets_deg, *, duration_ms=0, driver="reflex", name="nudge")` | Returns when the controller has accepted the move (`code` "STARTED") |
| `look(yaw_deg, pitch_deg, roll_deg=None, *, hold_gaze=False, driver="agent")` | Head joints only |
| `posture(pose, *, owner_asked=False, dock_approach=False, driver="agent")` | LEAVE_DOCK is sent only with `owner_asked` |
| `go(distance_mm, turn_deg=0.0, *, pace="normal", dock_approach=False, driver="agent", stuck_s=3.0)` | Result has the distance and turn covered, from odometry |
| `drive_to(x_mm, y_mm, *, stop_short_mm=0.0, max_path_mm=3000.0, dock_approach=False, driver="agent", stuck_s=3.0)` | Local navigation with a WHEEL_VELOCITY stream; line of sight only |
| `knock(taps, *, driver="agent")` | |
| `stop()` | STOP; always allowed; cancels every local behaviour |
| `halt(resources=0xFF)` | Stop in place, no sit |
| `lights(pattern, colour="teal", *, brightness_pct=60, param=0, duration_ms=0, remote=False)` | Violet only in a remote session |
| `status()` | A fresh GET_STATUS with names instead of numbers |
| `clear_faults(names=None)` | Returns `(all_cleared, names_still_latched)` |
| `sim_input(**changes)` | Host build only |

Also: `body.limits` (what the controller reports), `body.on_event(fn)`, `body.wait_event(pred, timeout)`,
`body.on_stuck(fn)`, `body.set_person_speaking(bool)` (while true N1, N2 and T1 hold still and the head
moves at 60 deg/s at most), `body.busy()`, `body.lease_log`, `body.lights_log`, `body.link` (the
`Link`), `body.devices`.

Drivers and priority: "owner" 3, "agent" 2, "reflex" 2, "idle" 1. A request is refused ("BUSY") only
when a strictly higher driver is moving the same joints; otherwise it takes over.

`Devices.simulated(places_path=None, crest="up")` bundles `crest` (`set("up"|"half"|"flat")`), `eyes`
(`log`, `expression`, `shown`, `glyph`, `lids`, `remote_ring`), `speaker` (`spoken`, `sounds`,
`say(text, style, volume) -> seconds`), `camera` (`capture(mode) -> Image(data, width, height,
media_type)`, raises `ShutterClosed`), `microphones` (`set_voice(bearing_deg, distance_m)`,
`direction()`, raises `MicrophonesOff`), `vision` (`set_person(bearing_deg, distance_m)`,
`set_pad(x_mm, y_mm)`), `places` and `tasks`.

## 3. Tools

```python
from risha_brain.tools import ToolBox, ToolResult, build_body_server, TOOL_NAMES, MCP_TOOL_NAMES, SPECS

box = ToolBox(body, policy, reflex=reflex, skills_dir="~/.claude/skills")
result = await box.call_tool("go", {"distance_cm": 60, "turn_deg": 90})   # never raises
result.text, result.is_error, result.image, result.data, result.as_mcp()

server = build_body_server(body, policy, toolbox=box)       # in-process Agent SDK MCP server "body"
# ClaudeAgentOptions(mcp_servers={"body": server}, allowed_tools=list(MCP_TOOL_NAMES), ...)
```

Signatures: `ToolBox(body, policy=None, *, reflex=None, skills_dir=None)`;
`build_body_server(body, policy=None, *, reflex=None, skills_dir=None, toolbox=None)` (give `toolbox`
to share one ToolBox between the SDK server and direct calls).

- `TOOL_NAMES` is the 16 names in spec order: look, express, posture, go, go_to, knock, play, stop,
  see, hear_direction, say, light, show, task, status, places. `MCP_TOOL_NAMES` is the same with the
  `mcp__body__` prefix.
- `SPECS` is a list of `ToolSpec(name, description, input_schema, rules, defaults, required, limits)`
  generated from `design/spec.json` `body_tools`; use it to build the stdio server (name, description
  and `input_schema` are what an MCP `Tool` needs; `ToolResult.as_mcp()` is the call result).
- Numbers out of range are clamped and the result text says so; other bad arguments are refused with
  a short reason and `is_error=True`. Numeric ranges are in the property descriptions, not in JSON
  Schema keywords, so that the Agent SDK's own schema check does not refuse what the tool would clamp.
- `stop` runs whatever its arguments and whatever the policy says.
- With a `policy`, every call is checked and logged (`policy.audit`).
- `see` returns the photo in `result.image` (and as an image content block in `as_mcp()`); dropping
  it from history after the turn is the application's job.
- `play` reads `<skills_dir>/<skill>/moves/<name>.json` (default `~/.claude/skills`): `{"version": 1,
  "name": "...", "frames": [{"t_ms": 0, "joints": {"H1": 0.2}}]}` with joint values from -1 (soft
  minimum) to +1 (soft maximum).

## 4. Policy

```python
from risha_brain.policy import Policy, Decision, ConfirmRequest, AuditLog, SpendMeter

policy = Policy(body=body, confirm=ask_owner, audit=AuditLog("audit.jsonl"), mode="product")
#   confirm: async (ConfirmRequest) -> bool    (a crown hold of 1 s or the phone; a spoken yes only for
#   forget, ConfirmRequest.confirm_by "voice_ok"; supplied by the app; revision C Q26)
decision = policy.decide("mcp__body__see", {"mode": "glance"})   # Decision(behavior, reason, updated_input, rule)
decision = await policy.authorize(name, tool_input)               # resolves "ask" through confirm

options = ClaudeAgentOptions(
    hooks={"PreToolUse": [HookMatcher(hooks=[policy.pre_tool_use_hook], timeout=2)]},
    can_use_tool=policy.can_use_tool)
```

`Policy(*, devices=None, config=None, audit=None, confirm=None, clock=time.time, spend=None,
mode="product", body=None, spend_path=None)`. Revision C: no `developer_switch` (Q15); developer tools are
always refused (rule `developer_tools_off`).

Changed by the review fixes of 2026-12-04:
- `spend_path`: the month's spend is kept in that JSON file and survives restarts (`SpendMeter.attach(path)`
  adds what was spent before attaching). A corrupt file caps the meter (fails closed, `spend.load_error`).
  `SpendMeter(cap_usd, warn_fraction=0.8, clock=time.time, path=None, on_warning=None, on_cap=None)`.
- `AuditLog(path=None, clock=time.time, *, max_bytes=1_000_000, keep=3, retention_days=90.0)`: file mode
  0600, rotated at `max_bytes`, `tidy()` drops lines older than `retention_days`; memory tool inputs and
  results are written only as their length.
- Outside tools follow an exact-name table first (`policy_defaults.json` `connectors`, overlay a
  `connectors.json`): allow, confirm or never; an unknown outside tool is asked for the owner and refused
  for a guest; an unknown Claude Code built-in is refused; words (camelCase split) are only a fallback.
  Rules in decisions: `connector_allow`, `connector_never`, `confirm_unknown`, `confirm_sensitive`,
  `developer_tools_off`, `secret`, `unknown_builtin`, `never_moves_money`, `house_comfort`,
  `house_confirm`, `house_owner_only`, `house_unclassed`, `house_guests_off`.
- `policy.speech_voice()` -> `(style, volume)`: the quiet-hours voice inside quiet hours, else
  `policy_defaults.json` `speech`. Everything the robot says should use it.
- During a remote session `light` is refused (rule `remote_light`) and `look` at a person and `go_to` a
  pad need the camera.

- Roles: `policy.role` is "guest" until `policy.unlock_owner("local_page" | "remote_control")`, then
  "owner" for 30 minutes; `policy.lock()`; `mode="owner"` is always owner.
- Remote sessions: `start_remote_session(owner_label)` returns what to announce and show; only stop
  and status are allowed until `mark_disclosed()`; the camera stays off until
  `enable_remote_camera(by, hold_started=t, hold_s=s)` returns True (a crown hold of at least 1 s that
  started after the announcement, Q18); `end_remote_session()`.
- `camera_available()`, `microphones_available()` follow the crest; `quiet_hours_now()`.
- Spend: `policy.spend.add(usd, what)` returns "ok", "warn" (from 80 %) or "capped";
  `policy.spend.may_spend()` is what the application asks before a model call.
- `policy.summary()` for display; `policy.audit.entries` and the JSON-lines file.
- Defaults (unlock minutes, quiet hours, cap, tool lists, the words that mean "sends, deletes or
  shares" and "moves money") are in `risha_brain/data/policy_defaults.json`; pass `config={...}` to
  override keys.
- The hook never raises and denies on any internal error. The installed Agent SDK (0.2.172) has no
  `on_failure` option, and hooks otherwise fail open.

## 5. Reflexes

```python
from risha_brain.reflex import Reflexes, ACK_BUDGET_MS

reflex = Reflexes(body, idle=True)                # Reflexes(body, *, toolbox=None, idle=True, seed=1, wall_clock=time.time)
await reflex.start()                              # idle life, tail ticking, offline pulse
ms = await reflex.voice_turn_started(bearing_deg=None)   # acknowledge at once, then go quiet
await reflex.voice_turn_ended()
await reflex.thinking(True); await reflex.thinking(False)
notice = await reflex.set_online(False)           # says once what still works; None when already said
reply = await reflex.offline_utterance("set a timer for 5 minutes")
said = await reflex.remote_session_started(policy, "the owner")   # announce, violet eyes and lights; disclosed only
                                                  # once the lights are on (retried every 1 s otherwise)
reflex.voice = policy.speech_voice                # optional: (style, volume) for everything reflexes say
await reflex.remote_session_ended(policy)
await reflex.stop()
```

Pass the same `reflex` to `ToolBox(..., reflex=reflex)` so that the task tool wakes the tail ticker,
the stop tool cancels local behaviours and a stuck `go_to` asks for help.

## 6. Link and codec (rarely needed directly)

```python
from risha_brain.link import Link, Ack, LinkDown, VersionMismatch, CommandAbandoned, codec

link = Link("tcp://127.0.0.1:27182")      # Link(url=None, *, transport=None, heartbeat=True,
hello = await link.connect(timeout=10)    #      auto_reconnect=True, alive_line=None, read_limits=True)
ack = await link.command("LEASE", mask=0x1C, lease_ms=2000)     # Ack(command, result, detail, seq), .ok
name, fields = await link.request("GET_STATUS")
ack = await link.stream("RENEW", mask=0x1C, ttl_ms=250)         # None when unanswered
await link.stop()
unsubscribe = link.subscribe(lambda name, fields: ...)          # STATE, SENSORS, EVENT, LOG, STATUS, LINK_UP, LINK_DOWN
link.is_up, link.hello, link.limits, link.limits_ok, link.stats
```

`codec.encode(name, fields)`, `codec.decode(frame, direction=None)`, `codec.FrameReader(direction)`,
`codec.validate(name, fields)`, `codec.limits_crc32(limits, body_type)`, `codec.enum_name`,
`codec.bit_names`, `codec.mask_of`. `alive_line` is an object with `set(bool)` for the brain-alive
GPIO; none is provided (hardware).

## 7. Simulated time

```python
from risha_brain.simtime import run_sim, sim_test

run_sim(main())            # like asyncio.run, but the clock jumps from timer to timer
```

Use it with `server.connect_inproc()` only (real sockets need real time). `tests/simstack.py` builds a
whole simulated robot: `s = await Stack.make(world=..., policy=True, reflex=True)` gives `s.mcu`,
`s.body`, `s.box`, `s.policy`, `s.reflex`, `s.clock`.

## 8. Example

`examples/quickstart.py` (30 lines), run with `python3 examples/quickstart.py`:

```python
"""Start a virtual controller, connect a Body, stand, glide, sit, print the state."""
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from risha_brain.body import Body
from risha_brain.policy import Policy
from risha_brain.tools import ToolBox
from risha_brain.virtual_mcu import VirtualMCUServer


async def main():
    server = VirtualMCUServer(body="glide")              # the simulated safety controller
    port = await server.start_tcp(port=0)                # port 0 picks a free port
    body = Body(f"tcp://127.0.0.1:{port}")               # a serial path such as /dev/ttyACM0 works the same
    await body.start()
    tools = ToolBox(body, Policy(body=body))
    for name, args in (("posture", {"pose": "stand"}), ("go", {"distance_cm": 40, "turn_deg": 90}),
                         ("posture", {"pose": "sit"}), ("status", {})):
        result = await tools.call_tool(name, args)
        print(f"{name}: {result.text}")
    s = body.state
    print(f"state: posture={s.posture} pose=({s.x_mm:.0f} mm, {s.y_mm:.0f} mm, {s.heading_deg:.0f} deg) "
          f"battery={s.battery_pct}% crest={s.crest} body={s.body_type} faults={list(s.faults)}")
    await body.close()
    await server.close()


asyncio.run(main())
```

Output in this container on 2026-12-03 (revision B, protocol 2.0; 5.6 s wall time, real time):

```
posture: Now in posture stand.
go: Turned 90 deg left, moved 40 cm forward. Stopped: done.
posture: Now in posture sit.
status: Battery 76 % (11.8 V); not on the pad. Posture sit; controller ready. Crest up: camera on, microphones on. Body: glide (identity ok). Servos up to 31 C (HL); thermal step normal. Faults latched: none; last fault: none; last reflex: none. Mode: product; guest (locked).
state: posture=sit pose=(-1 mm, 401 mm, 90 deg) battery=76% crest=up body=glide faults=[]
```

The pose ends about 1 mm past the asked 400 mm, as the firmware's own trapezoid does (FIRMWARE_FINDINGS.md,
"Not a deviation").

## 9. Things to know before building on this

- Files are found relative to the repository: `protocol/messages.json`, `protocol/limits.json`,
  `design/spec.json`. Set `RISHA_PROTOCOL_DIR` and `RISHA_SPEC` to use other copies.
- A motion method returns after the controller's MOTION_END, then one more STATE frame, so
  `body.state` is current when it returns.
- Only `Body` sends LEASE and RENEW, and only while the local behaviour watching a motion is active;
  nothing in the tool layer can renew or hold a lease.
- `go` needs the robot to be standing and says so; `go_to` stands up by itself.
- No model identifier appears anywhere in this package.

## 10. The application layer (`risha_brain.app`), parameters added on 2026-12-04

- `make_stack(..., state_dir=None)`; `load_config(..., state_dir=None)` (or `RISHA_STATE_DIR`). The state
  folder holds `audit.jsonl`, `spend.json`, `skills_approved.json`, `connectors.json` and
  `owner_notices.jsonl`; default `<memory dir>/../state`.
- `RishaApp(..., net_probe=None, notify_owner=None)`: `net_probe()` -> bool says whether the network is back
  (default: a TCP connection to the proxy or the API host); `notify_owner(text)` receives the 80 % spend
  warning (default: a line in `owner_notices.jsonl`; there is no phone push).
- `app_defaults.json`: `turn_timeout_s` and `reconnect_after_s` are now used; `state_dir`,
  `memory_prompt_files`, `journal_retention_days`, `forget_undo_days`, `audit_retention_days`,
  `local_stop_phrases`, `confirm_yes_max_words`.
- `MemoryBook.remember(kind, note)` refuses codes and passwords; `forget(text, *, all_matches=False)`
  matches whole words, keeps an undo copy 7 days (never under 7, Q13), and when several notes match the tool lists them
  instead of deleting; `tidy(journal_days=90, undo_days=7, message_days=7)`; revision C adds
  `leave_message(to, text, by)`, `take_messages(name)` and `forget_me(name)` (Q31); `excerpt(max_chars=1200, files=None)`.
- Skills: `python3 -m risha_brain.app.skills list | approve NAME | revoke NAME`. Product mode lists a
  skill from `~/.claude/skills` only when the owner approved exactly its files; the `install_skill` tool
  (mind server, asked first) dry-runs clips before writing.
- `risha_brain.open_proposals.OPEN`: the open spec proposals logged by name at start (revision C: Q16
  and Q18; Q13, Q14, Q15, Q17 and Q19 are answered).
- Expressions: `risha_brain/data/expressions.json` is GENERATED from `persona/expressions.json` by
  `python3 scripts/gen_expressions.py` (`--check` exits 1 when it is out of date); the mapping is in
  `risha_brain/data/expression_map.json` (revision C, Q19/Q23).
- Owner mode: `BodyToolServer(controller=None, *, virtual=False, audit_path=None, skills_dir=None)` (revision C: no
  `local_console`, Q18); a controller that is not `tcp://` is refused.
- Demo viewer: every request needs the page's random token (`?t=` or `X-Risha-Token`), a loopback Host,
  a same-origin Origin and `application/json` for POST; `DemoServer.url` gives the address with the token.

## Revision C (2026-12-16)

- Link: `Link.limits_ext_ok` (Q22: HELLO_ACK `limits_ext_crc32` against `codec.limits_ext_crc32(limits,
  body_type)`, and the LIMITS_EXT pages read back); `Body.limits_mismatch`; every motion tool is refused
  with code `LIMITS_MISMATCH` while it is True. `codec.limits_ext_values`, `limits_ext_page`,
  `reported_limits_ext_crc32`.
- Body: `go` refuses ERR_POSTURE while seated or tall and ERR_REVERSE_NOT_RETRACE for a turning reverse;
  `distance_mm` -200..1000; `Body.rules` (limits.json `rules`); `state.cliff_mm` has six entries.
- Policy: `Policy.house_table`, `guest_house_allowed` (default False), `owner_name`, `entity_class(id)`,
  `house_class(name, input)`, `load_owner_table(path)` (refuses a file the brain's user owns or that group
  or others may write), `money_in_input(input)`. `Decision.confirm_by` and `ConfirmRequest.confirm_by`
  ("crown_or_phone" or "voice_ok").
- App: `RishaApp.crown_hold(held_s, started=None)`, `phone_answer(allow)`, `confirm_question_text(req)`.
- Memory: `MemoryBook(..., owner_names=())`, `leave_message`, `take_messages`, `forget_me`;
  `tidy(...)` returns a `messages` count.
- Devices: `SimEyes.flash(colour, duration_ms)`.
