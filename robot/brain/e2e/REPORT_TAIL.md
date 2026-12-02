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
