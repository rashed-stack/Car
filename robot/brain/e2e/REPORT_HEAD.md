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
