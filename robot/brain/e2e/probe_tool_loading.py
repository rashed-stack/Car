"""Probe: are the body tools loaded up front or found through tool search?  python3 e2e/probe_tool_loading.py A2 B2 C2"""
import asyncio, json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from claude_agent_sdk import (ClaudeAgentOptions, ClaudeSDKClient, HookMatcher, AssistantMessage, ResultMessage,
                              StreamEvent, ToolUseBlock, TextBlock, SystemMessage, UserMessage)
from risha_brain.body import Body
from risha_brain.policy import Policy
from risha_brain.tools import ToolBox, build_body_server, MCP_TOOL_NAMES
from risha_brain.virtual_mcu import VirtualMCUServer

ROUTING = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "risha_brain", "data", "model_routing.json")))
MODEL = ROUTING["roles"]["voice"]["model"]

async def one(label, env=None, always=False, prompt="Look to your left, please.", tools=[], allowed=None):
    server = VirtualMCUServer(body="glide")
    port = await server.start_tcp(port=0)
    body = Body(f"tcp://127.0.0.1:{port}")
    await body.start()
    policy = Policy(body=body)
    box = ToolBox(body, policy)
    sdk = build_body_server(body, policy, toolbox=box)
    if always:
        sdk = dict(sdk); sdk["alwaysLoad"] = True
    errs = []
    opts = ClaudeAgentOptions(
        system_prompt="You are Risha, a small duck-like home robot. Keep replies to one short sentence. Use the body tools to move.",
        mcp_servers={"body": sdk}, allowed_tools=list(MCP_TOOL_NAMES) if allowed is None else allowed, tools=tools, permission_mode="default",
        hooks={"PreToolUse": [HookMatcher(hooks=[policy.pre_tool_use_hook], timeout=2)]},
        can_use_tool=policy.can_use_tool, include_partial_messages=True, setting_sources=[],
        model=MODEL, thinking={"type": "disabled"}, env=env or {}, stderr=lambda s: errs.append(s),
        extra_args={"no-session-persistence": None})
    out = {"label": label}
    t_c = time.monotonic()
    async with ClaudeSDKClient(opts) as c:
        out["connect_s"] = round(time.monotonic() - t_c, 2)
        for turn in range(1):
            t0 = time.monotonic(); first_tok = first_tool = None; tools = []; init_tools = None
            await c.query(prompt if turn == 0 else "Now look to the right.")
            async for m in c.receive_response():
                now = round(time.monotonic() - t0, 2)
                if isinstance(m, StreamEvent):
                    ev = m.event
                    if first_tok is None and ev.get("type") == "content_block_delta":
                        first_tok = now
                    if ev.get("type") == "content_block_start" and ev["content_block"].get("type") == "tool_use":
                        if first_tool is None: first_tool = now
                elif isinstance(m, SystemMessage) and m.subtype == "init":
                    init_tools = m.data.get("tools")
                elif isinstance(m, AssistantMessage):
                    for b in m.content:
                        if isinstance(b, ToolUseBlock): tools.append(b.name)
                elif isinstance(m, ResultMessage):
                    out[f"turn{turn}"] = dict(first_token_s=first_tok, first_tool_s=first_tool, end_s=now, tools=tools,
                                              num_turns=m.num_turns, cost=m.total_cost_usd, api_ms=m.duration_api_ms,
                                              usage={k: v for k, v in (m.usage or {}).items() if isinstance(v, int)},
                                              is_error=m.is_error, result=(m.result or "")[:80])
            if turn == 0 and init_tools is not None:
                out["init_tools"] = [t for t in init_tools if not t.startswith("mcp__body__")] + [f"(+{sum(t.startswith('mcp__body__') for t in init_tools)} body)"]
    await body.close(); await server.close()
    if errs: out["stderr"] = errs[-3:]
    print(json.dumps(out)); sys.stdout.flush()

async def main():
    which = sys.argv[1:] or ["A", "B", "C"]
    if "A2" in which: await one("A2 preset tools, default", tools=None)
    if "B2" in which: await one("B2 preset tools, ENABLE_TOOL_SEARCH=false", tools=None, env={"ENABLE_TOOL_SEARCH": "false"})
    if "C2" in which: await one("C2 preset tools, alwaysLoad", tools=None, always=True)
    if "D" in which: await one("D no allowed_tools, hook decides", allowed=[])
    if "E" in which: await one("E tools=[WebSearch]", tools=["WebSearch"])
    if "A" in which: await one("A default")
    if "B" in which: await one("B ENABLE_TOOL_SEARCH=false", env={"ENABLE_TOOL_SEARCH": "false"})
    if "C" in which: await one("C alwaysLoad on server", always=True)
asyncio.run(main())
