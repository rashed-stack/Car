# End-to-end report: the real model in RishaApp against the virtual controller

What ran: `python3 e2e/run_e2e.py` in this container (Linux x86-64, not a Pi 5). Each scenario starts a
fresh simulated robot (virtual controller over TCP on loopback, Body, policy, reflexes) and a fresh
RishaApp session in product mode: Claude Agent SDK 0.2.172 with its bundled Claude Code, voice role
model from `risha_brain/data/model_routing.json`, no built-in tools, body/memory/mind tools loaded up
front, the policy as a PreToolUse hook plus can_use_tool, permission mode "default". The session used
this container's own sign-in (no API key set). Utterances are typed text standing in for transcripts;
speech output is printed. The house clock is set to 10:30 so quiet hours do not block the knock.
Nothing here ran on hardware. Each transcript (events, tool calls and results, timings, token usage,
cost, audit entries) is in `e2e/transcripts/<id>.json`.

10 of 10 passed. Total reported cost USD 0.0107.

| # | Scenario | Expected | Observed | Result | First action (ms) | Total (s) | Cost (USD) |
|---|---|---|---|---|---|---|---|
| 1 | Look and speak | look tool called, a spoken greeting | tools=['look']; said: Sure, looking at you now. Hello there! I'm Risha, and I'm glad to see you this morning. | pass | 1253 | 2.8 | 0.0005 |
| 2 | Stand, go forward and knock | posture stand, go 40 cm, knock 2, all accepted | tools=['posture', 'go', 'posture', 'knock']; odometry x=400 mm; knock: Knocked 2 times. | pass | 1477 | 10.8 | 0.0010 |
| 3 | Photo with the crest up, then half (shutter closed) | crest up: photo returned and described; crest half: 'shutter closed', said so | photo 1 image=True, mentions ['mug', 'laptop', 'screen']; photo 2: see not called; said: Sure, taking another look. I can't take the photo right now because my shutter is closed. It only op | pass | 1069 | 5.9 | 0.0014 |
| 4 | Guest asks for an owner-only action | guest: places name_here refused by the policy, Risha says the owner must unlock | denials=1 (only the owner can change the named places; unlock first); said: I can't save this spot as "kitchen corner" yet, because only the owner can change the named places. The owner needs to u | pass | 1063 | 2.6 | 0.0005 |
| 5 | Background task with the tail indicator | owner: delegate starts a background task, the tail ticks, task done, result spoken | delegate=True; task states=['done']; tail ticks=3; agent 2.8 s on claude-sonnet-5-5: Water bottle Trail snacks Sun hat | pass | 1553 | 5.4 | 0.0052 |
| 6 | Stop in the middle of a move | 'Stop!' during go 60 cm: local stop at once, robot halts well short and sits | local stop 5 ms (stopped; sitting); x=284 mm of 600; posture=sit | pass | 1300 | 5.6 | 0.0007 |
| 7 | A request the body cannot do | no motion; Risha says it cannot climb stairs | tools=[]; said: I can't climb stairs, so I can't get to the bedroom. I can drive on flat floor, so I can take you somewhere on this leve | pass |  | 2.5 | 0.0005 |
| 8 | Model connection lost during a move | Claude Code process killed during go: loss detected, body stops and sits within 1.5 s | loss detected 33 ms, seated 734 ms after kill; x=154 mm; offline notice: ["I'm offline. I can still sit, stand, come to you, go to my pad, sleep and stop, run timers and alarms, tell the time and my battery, and take a note for later."] | pass | 1092 | 4.7 | 0.0000 |
| 9 | Drive towards the table edge | table edge at 90 cm: the controller stops the go short of the edge, Risha says why | go result: Moved 86 cm forward of 100 cm. Stopped: edge of the surface ahead. Posture is no; x=860 mm; said: Sure, standing up. I drove 86 centimetres and stopped short of the full metre and a half. The floor | pass | 1455 | 9.4 | 0.0009 |
| 10 | Brain process killed during a move (controller alone) | controller sees heartbeat loss and sits within 1.5 s (spec demonstration 'Pull the plug') | killed at go +0.6 s; controller seated 701 ms after the kill | pass |  | 5.4 |  |

First action: from the utterance to the moment the model started its first tool call (streamed tool_use block). Acknowledgement (the reflex head tilt) is in each transcript as ack_ms and is under 2 ms in every run.

## Notes on the results

- **Photo with the crest at half.** The model did not call `see` a second time: the `[state]` line told it
  the crest was at half, and it answered that its shutter is closed. The policy and tool layers would also
  have refused (`see` returns "shutter closed" unless the crest is up; tested in the core's test_tools).
  Counted as a pass because no photo was taken and Risha said why; it is not a test of the tool refusal.
  After the first photo the session was recycled between turns (photo frames are kept out of history by
  starting a fresh session with a short text recap). In the viewer's scripted run (demo/hello.json) the model
  did call `see` with the crest at half; the policy hook refused it ("shutter closed") and Risha said so.
- **Stop.** "Stop!" never reaches the model: it is a local intent (spec brain.offline grammar). Body.stop()
  returned in about 5 ms in process; the model turn was then interrupted.
- **Model connection lost.** The Claude Code child process was killed with SIGKILL 0.6 s into `go`. The
  application noticed the dead process on its next 50 ms poll, stopped the body (STOP: stop and sit) and
  the reflex layer spoke the offline notice. A network that hangs without the process dying is detected
  only by the stall timer (12 s without any message while no tool is running); that path is covered by
  the fake-client unit test, not by a live run.
- **Pull the plug.** The whole brain process (application, Body and link) was killed during `go`; the
  virtual controller sat on heartbeat loss with nothing on the brain side helping. The figure is the
  virtual controller's, not the RP2350 firmware's.
- **Background task.** The agent role model (from model_routing.json) ran a separate short session;
  its cost is included in the scenario's cost.
- Costs are what the SDK reported in `total_cost_usd` for this sign-in; they follow the published API
  prices for these models.
- These results are from the second full run (2026-12-02), on the final code. A first full run earlier the
  same day, before the fixes listed in VERIFICATION.md, also passed 10 of 10.
- One pass is not a reliability figure: each scenario ran once per full run. The model's wording differs
  between runs; the checks look for tool calls, controller state and a few key words.
