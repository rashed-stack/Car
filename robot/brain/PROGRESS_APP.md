# Progress (application builder)

Files of mine: risha_brain/app/, risha_brain/mcp_stdio.py, risha_brain/voice/, risha_brain/demo/,
risha_brain/data/model_routing.json, risha_brain/data/app_defaults.json, e2e/, demo/, media/,
owner_mode/, docs/, tests/test_app_*.py. The brain-core builder's PROGRESS.md is left alone.

Done:
- read API.md, spec brain, brief 04; data/model_routing.json, data/app_defaults.json
- tool-loading probe (scratch/probe/probe_tools.py): with built-in tools present the default defers
  body tools (model calls ToolSearch first); server config "alwaysLoad": true fixes it at ~22K prompt
  tokens; ENABLE_TOOL_SEARCH=false also fixes it but loads every built-in (~42K). With tools=[] there
  is no tool search at all (~8K). Decision: tools=[] for product mode + alwaysLoad on the body server.

- risha_brain.app (config, persona, memory, session, stack with SceneCamera) works with the real model
- e2e/run_e2e.py: 10 of 10 passed (first full run); transcripts + REPORT.md written
- voice/base.py (protocols + console)

- mcp_stdio + owner_mode/.mcp.json + OWNER_MODE.md; tests/test_app_mcp_stdio.py passes; claude CLI -p run
  with the .mcp.json worked (scratch/owner/out.json: exit 0, 4 turns, stood, rolled 30 cm, battery)
- tests/fake_client.py + tests/test_app_session.py (14 tests); full suite 377 passed
- fixes found by tests: thinking pose ran before the query (~400 ms) -> now concurrent; thinking(False)
  undid the model's look -> _end_thinking; barge-in before query; safe_state waits for seated

- voice adapters (untested, lazy imports); console app python3 -m risha_brain.app (ran with piped input)
- demo viewer: risha_brain/demo (server.py, static/index.html, export.py, __main__), demo/hello.json,
  demo/shoot.js; recording demo/recordings/hello.json; media/replay.html (249 KB) + 4 screenshots;
  tests/test_app_demo.py passes

- LATENCY.md, e2e/measure_latency.py, e2e/probe_tool_loading.py
- docs/RUN_ON_ROBOT.md (untested on hardware), API key file support (dummy-value test)
- deep role ("think hard", owner + spoken yes), fake-client test
- second full e2e run on final code: 10 of 10, USD 0.0107; REPORT.md regenerated
- README.md / VERIFICATION.md / SPEC_ISSUES.md sections appended; CHANGES_BY_APP_BUILDER.md
- final suite: 380 passed

In progress:
- nothing

Next (for whoever continues): wire persona/ once the persona builder delivers it (the app already loads
system_prompt.md, expressions.json names and skills/); a real voiced loop on the Pi; bodyd so owner and
product mode can share the body; viewer attached to a real controller; re-run e2e after persona lands.
