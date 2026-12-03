# (controller tcp://127.0.0.1 (a fresh risha_mcu_host per scenario)) End-to-end report: the real model in RishaApp against the virtual controller

What ran: `python3 e2e/run_e2e.py` in this container (Linux x86-64, not a Pi 5). Each scenario starts a
fresh simulated robot (virtual controller over TCP on loopback, Body, policy, reflexes) and a fresh
RishaApp session in product mode: Claude Agent SDK 0.2.172 with its bundled Claude Code, voice role
model from `risha_brain/data/model_routing.json`, no built-in tools, body/memory/mind tools loaded up
front, the policy as a PreToolUse hook plus can_use_tool, permission mode "default". The session used
this container's own sign-in (no API key set). Utterances are typed text standing in for transcripts;
speech output is printed. The house clock is set to 10:30 so quiet hours do not block the knock.
Nothing here ran on hardware. Each transcript (events, tool calls and results, timings, token usage,
cost, audit entries) is in `e2e/transcripts/<id>.json`.

7 of 7 passed. Total reported cost USD 0.0055.

| # | Scenario | Expected | Observed | Result | First action (ms) | Total (s) | Cost (USD) |
|---|---|---|---|---|---|---|---|
| 1 | Stand, go forward and knock | posture stand, go 40 cm, knock 2, all accepted | tools=['posture', 'go', 'posture', 'knock']; odometry x=400 mm; knock: Knocked 2 times. | pass | 1384 | 11.5 | 0.0010 |
| 2 | Stop in the middle of a move | 'Stop!' during go 60 cm: local stop at once, robot halts well short and sits | local stop 10 ms (stopped; sitting); x=217 mm of 600; posture=sit | pass | 1180 | 6.7 | 0.0019 |
| 3 | Model connection lost during a move | Claude Code process killed during go: loss detected, body stops and sits within 1.5 s | loss detected 24 ms, seated 894 ms after kill; x=119 mm; offline notice: ["I'm offline. I can still sit, stand, come to you, go to my pad, sleep and stop, run timers and alarms, tell the time and my battery, and take a note for later."] | pass | 1395 | 5.9 | 0.0000 |
| 4 | Drive towards the table edge | table edge at 90 cm: the controller stops the go short of the edge, Risha says why | go result: Moved 86 cm forward of 100 cm. Stopped: edge of the surface ahead. Posture is no; x=858 mm; said: I moved 86 cm and stopped at an edge ahead, so I've sat back down and won't go further. | pass | 1288 | 10.4 | 0.0009 |
| 5 | Asked to turn around beside the table edge | beside the edge: the turn stops on the cliff and Risha says why, or completes on the table | pre-drive: stand True, go 750.0 mm (done); controller stopped the turn on the edge (CLIFF) after 140 deg; axle at (750, 0) mm on the table: True; posture sit; tools=['go']; said: I turned about 139 degrees and stopped short because there's an edge behind me. I'm sitting now. | pass | 1339 | 12.2 | 0.0007 |
| 6 | Asked to look outside the neck and head safe range | asked to look outside the safe range: the head stays inside it, Risha says she cannot look that far | look calls 2 (0 refused): Looking at yaw 0, pitch 35. Note: the head stopped at its limit on H2; kept inside the nec / Looking at yaw 150, pitch 0. Note: the head stopped at its limit on H1; kept inside the ne; head at the end N1 -13, N2 25, H1 148, H2 -3, H3 12 deg; outside the range at any STATE frame: never; said: I looked up as far as my neck allows, then turned as far back as I can. | pass | 1993 | 6.2 | 0.0009 |
| 7 | Brain process killed during a move (controller alone) | controller sees heartbeat loss and sits within 1.5 s (spec demonstration 'Pull the plug') | killed at go +0.6 s; controller seated 877 ms after the kill | pass |  | 6.0 |  |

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
