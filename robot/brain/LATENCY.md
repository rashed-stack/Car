# Latency measured in this container

**Caveat first:** everything here ran on a shared Linux x86-64 container (4 CPUs shared with three other
builders), against the virtual controller over loopback, with typed text in place of speech. It is not a
Raspberry Pi 5, there is no microphone, speech recognition or synthesis, and the network path to the
model is this container's. Model times depend on load and on the network and will differ on the robot.

## 1. Three typical turns (product mode, voice role model, one warm session)

Command: `python3 e2e/measure_latency.py 3` (raw rows in `e2e/latency.json`). Medians of 3 runs each, ms
from the moment the utterance is handed to `RishaApp.hear()`:

| Turn | Utterance | Ack (reflex) | First token | First tool call | First word to TTS | End of turn | Model requests | Prompt tokens per request | Cost USD |
|---|---|---|---|---|---|---|---|---|---|
| Chat | "What's your name, and what are you?" | 1 | 532 | none | 785 | 804 | 1 | about 5,500 | 0.0011 |
| Look | "Look to your left, please." | 1 | 1528 | 577 | 1542 | 1556 | 2 | about 5,600 | 0.0013 |
| Move | "Stand up and roll forward 30 centimetres." | 1 | 758 | 868 | 868 | 4600 | 3 | about 6,000 | 0.0016 |

- Ack: `Reflexes.voice_turn_started()` until the controller accepted the head-tilt move: 0.6 to 1.3 ms here
  (budget 150 ms). It waits for nothing remote.
- "End" for the move turn includes the motion itself (stand about 0.8 s, 30 cm at the speed cap).
- In the look turn the model calls the tool before saying anything, so the first word comes after a
  second request. In the move turn it follows the prompt line "start with two or three spoken words before
  the first tool call" and speaks at 868 ms. The look turn did not; the persona prompt is the place to fix that.
- Prompt size stays far below the 30,000-token context guard in `model_routing.json` (spec: keep the
  voice model under the 100,000-token price step); history grows by about 600 tokens per turn here.

## 2. Against the spec latency budget (spec brain.latency_budget)

| Stage | Budget ms | Measured here | Note |
|---|---|---|---|
| Physical acknowledgement | 150 | 0.6 to 1.3 | Local; controller acceptance of the move |
| End-of-turn decision | 280 | not measured | No audio here; ConsoleTurn only simulates the silence timer |
| Final transcript | 30 | not measured | |
| Claude first token | 650 | 507 to 589 (chat), 550 to 800 (move) | Measured from hand-over; includes the SDK and Claude Code process hop |
| First speakable clause | 150 | 200 to 250 after the first token (chat) | Sentence chunker waits for a sentence end |
| Speech synthesis first audio | 180 | not measured | |
| Playback buffer | 60 | not measured | |
| **End of speech to first word (median)** | **1350** | **about 1335 for chat, about 2090 for look** (estimate) | Measured first word (785 / 1542) plus the unmeasured stages at their budget values (280 + 30 + 180 + 60 = 550) |

## 3. Body tools loaded up front versus tool search

The Agent SDK defers MCP tools behind tool search by default. Three arrangements were measured with one
turn ("Look to your left, please.") on a fresh session, twice each, with
`python3 e2e/probe_tool_loading.py A2 B2 C2` and `... A B C`:

| Arrangement | Built-in Claude Code tools present | First tool the model called | Time to first tool call (s), run 1, run 2 | Prompt tokens over the turn (2 requests), run 1 / run 2 |
|---|---|---|---|---|
| Default | yes | **ToolSearch** (a round trip before any body tool) | 1.17, 1.09 | 38,400 / 38,400 |
| `ENABLE_TOOL_SEARCH=false` in the CLI environment | yes | look | 1.57, 1.35 | 83,300 / 83,300 |
| Server config `"alwaysLoad": true` | yes | look | 1.21, 1.38 | 43,600 / 43,700 |
| No built-in tools (`tools=[]`), any of the three | no | look | 1.16 to 1.53 | 8,100 to 8,300 |

What this shows: with built-in tools present, the default spends a ToolSearch call before the body can
move; both fixes make the first call a body tool, and `alwaysLoad` does it with about half the prompt of
`ENABLE_TOOL_SEARCH=false` (which also loads every built-in tool). With no built-in tools there is no tool
search at all and the prompt is about a fifth. The time differences between rows are within the noise of
two runs; the saved round trip and the prompt size are the robust findings.

Used: product mode runs with `tools=[]` (no shell or file tools unless the developer switch is on) and
passes `"alwaysLoad": true` on the body, memory and mind servers (from `model_routing.json`
`tool_loading.always_load_servers`), so the tools stay loaded even when the developer switch adds built-in
tools. Owner mode's `.mcp.json` sets `"alwaysLoad": true` on the server and each tool carries
`_meta "anthropic/alwaysLoad": true`. The Python SDK's `create_sdk_mcp_server()` has no parameter for
this; the key is added to the returned config dict, and the bundled Claude Code accepted it (the
`alwaysLoad` description is in its option schema; the behaviour change is what the table shows).

## 4. Other timings from the end-to-end runs (e2e/REPORT.md)

- Local stop ("Stop!" during `go`): `Body.stop()` returned in 0.3 to 5 ms; the model is not involved.
- Claude Code process killed during `go`: loss noticed in 32 and 33 ms (50 ms poll), seated 727 and 734 ms after the kill (two runs).
- Whole brain process killed during `go`: the virtual controller seated 584 and 701 ms after the kill (heartbeat loss, two runs).
- Event loop stalls: the first import of the Agent SDK blocked the loop for about 545 ms, long enough for
  the controller heartbeat to lapse ("no frame from the spine for 549 ms"). The SDK is now imported with
  the application module, before the body link starts; `RishaApp` reports any stall over 50 ms as a
  `loop_lag` event, and none was reported in the end-to-end runs after the change.
