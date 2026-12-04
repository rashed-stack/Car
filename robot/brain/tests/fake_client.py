"""A scripted stand-in for ClaudeSDKClient, so the application can be tested without a model.

Each query() pops the next script, a list of steps:
    ("text", "Hello there. How are you?")      streamed as text deltas, then an AssistantMessage
    ("tool", "body.look", {"yaw_deg": 30})     PreToolUse hook, then the app's handler, then the result
    ("sleep", 0.5)                             nothing happens for a while
    ("hang",)                                  never answers again (a network that went away)
    ("die",)                                   the Claude Code process exits
    ("result", {"total_cost_usd": 0.01, "usage": {...}})
A result is appended automatically if the script has none.
"""
from __future__ import annotations

import asyncio
import uuid

from claude_agent_sdk import AssistantMessage, ResultMessage, StreamEvent, TextBlock, ToolResultBlock, ToolUseBlock, \
    UserMessage


class FakeProcess:
    def __init__(self):
        self.returncode = None
        self.pid = -1


class FakeTransport:
    def __init__(self):
        self._process = FakeProcess()


class FakeClient:
    scripts: list = []
    instances: list = []
    connect_fails = False

    def __init__(self, options, app=None):
        self.options = options
        self.app = app
        self.prompts: list[str] = []
        self.interrupts = 0
        self._interrupted = asyncio.Event()
        self._transport = FakeTransport()
        self.disconnected = False
        FakeClient.instances.append(self)

    @classmethod
    def factory(cls, app_ref):
        return lambda options: cls(options, app_ref[0])

    async def connect(self):
        if FakeClient.connect_fails:
            raise ConnectionError("no network")

    async def disconnect(self):
        self.disconnected = True

    async def __aenter__(self):                 # the background worker uses `async with client`
        await self.connect()
        return self

    async def __aexit__(self, *exc):
        await self.disconnect()

    async def set_model(self, model=None):
        self.models = getattr(self, "models", []) + [model]

    async def interrupt(self):
        self.interrupts += 1
        self._interrupted.set()

    async def query(self, prompt):
        self.prompts.append(prompt)
        self._script = list(FakeClient.scripts.pop(0)) if FakeClient.scripts else [("text", "OK.")]
        self._interrupted = asyncio.Event()

    def _ev(self, event):
        return StreamEvent(uuid=str(uuid.uuid4()), session_id="fake", event=event)

    async def receive_response(self):
        hook = self.options.hooks["PreToolUse"][0].hooks[0]
        yield self._ev({"type": "message_start"})
        aborted = None
        for step in self._script:
            if self._interrupted.is_set():
                aborted = "aborted_streaming"
                break
            kind = step[0]
            if kind == "text":
                for word in step[1].split(" "):
                    yield self._ev({"type": "content_block_delta", "delta": {"type": "text_delta", "text": word + " "}})
                    await asyncio.sleep(0.005)
                yield self._ev({"type": "content_block_stop"})
                yield AssistantMessage(content=[TextBlock(step[1])], model="fake")
            elif kind == "tool":
                server, name = step[1].split(".")
                tid = str(uuid.uuid4())
                full = f"mcp__{server}__{name}"
                yield self._ev({"type": "content_block_start", "content_block": {"type": "tool_use", "name": full}})
                yield AssistantMessage(content=[ToolUseBlock(tid, full, step[2])], model="fake")
                out = await hook({"tool_name": full, "tool_input": step[2]}, tid, None)
                hso = out["hookSpecificOutput"]
                if hso["permissionDecision"] == "deny":
                    res = ToolResultBlock(tid, hso.get("permissionDecisionReason"), True)
                else:
                    r = await self.app.handlers[step[1]](step[2])
                    res = ToolResultBlock(tid, r["content"], bool(r.get("is_error")))
                yield UserMessage(content=[res])
                yield self._ev({"type": "message_start"})
            elif kind == "sleep":
                try:
                    await asyncio.wait_for(self._interrupted.wait(), step[1])
                except asyncio.TimeoutError:
                    pass
            elif kind == "hang":
                await asyncio.sleep(3600)
            elif kind == "die":
                self._transport._process.returncode = -9
                await asyncio.sleep(3600)
            elif kind == "result":
                yield ResultMessage(subtype="success", duration_ms=1, duration_api_ms=1, is_error=False, num_turns=1,
                                    session_id="fake", terminal_reason=aborted, **step[1])
                return
        yield ResultMessage(subtype="success", duration_ms=1, duration_api_ms=1, is_error=False, num_turns=1,
                            session_id="fake", total_cost_usd=0.001,
                            usage={"input_tokens": 10, "cache_read_input_tokens": 1000, "output_tokens": 20},
                            terminal_reason=aborted)
