"""Owner mode: the 16 body tools as a stdio MCP server for an unmodified Claude Code on the robot.

    python3 -m risha_brain.mcp_stdio                       # body at $RISHA_CONTROLLER (default tcp://127.0.0.1:27182)
    python3 -m risha_brain.mcp_stdio --controller /dev/ttyACM0
    python3 -m risha_brain.mcp_stdio --virtual             # starts its own virtual controller (for trying it out)

The same ToolBox, policy (mode "owner") and controller link as product mode. Standard output carries
the MCP protocol only; logs go to standard error. Every call is written to the audit log
($RISHA_AUDIT, default ~/.local/share/risha/audit-owner.jsonl).

Each tool is listed with _meta "anthropic/alwaysLoad": true, and owner_mode/.mcp.json sets the server's
"alwaysLoad": true, so Claude Code keeps the body tools loaded instead of behind tool search.

On the robot this process runs as the owner user and reaches the body through bodyd's socket (spec
brain.unix_users). It never opens the spine's serial port itself (review S18): --controller takes a
tcp:// address only, and the owner user must never join the risha-spine group. bodyd does not exist yet,
so on a real robot owner mode has nothing to connect to until it does; --virtual works anywhere.

Every owner-mode session counts as a remote session (review B12/S1): the owner drives it from a terminal
or the Claude app, not from the robot. At the first tool call the robot says "Remote session from the
owner (owner mode)", shows the violet ring in the eyes and violet light, and the camera stays off until
a person at the robot holds the crown after the announcement. Nothing but stop and status runs before that
disclosure is confirmed. Revision C (Q18): there is no exemption, not even for a console on the robot.
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import os
import sys
from pathlib import Path

log = logging.getLogger("risha.mcp_stdio")

SERVER_NAME = "body"
RETENTION_CHECK_S = 3600.0   # CHECK-MIND M104: how often the server asks its audit log whether a day has passed


def _mcp_major() -> int:
    try:
        from importlib.metadata import version
        return int(version("mcp").split(".")[0])
    except Exception:  # noqa: BLE001
        return 1


class BodyToolServer:
    """Holds the Body, policy and ToolBox; builds the MCP server object for the installed mcp."""

    REMOTE_LABEL = "the owner (owner mode)"

    def __init__(self, controller: str | None = None, *, virtual: bool = False, audit_path: str | None = None,
                 skills_dir: str | None = None):
        self.controller = controller or os.environ.get("RISHA_CONTROLLER", "tcp://127.0.0.1:27182")
        if not virtual and not str(self.controller).startswith("tcp://"):
            raise ValueError("owner mode reaches the body through bodyd's socket (tcp://...), never the serial "
                             "port itself (review S18)")
        # revision C (Q18): every owner-mode session is a remote session, wherever the owner types from; the
        # --local-console exemption is gone
        self.reflex = None
        self.virtual = virtual
        self.audit_path = audit_path or os.environ.get("RISHA_AUDIT",
                                                       str(Path("~/.local/share/risha/audit-owner.jsonl").expanduser()))
        self.skills_dir = skills_dir
        self.body = self.policy = self.box = self.vserver = None
        self._lock = asyncio.Lock()
        self._tidy_task = None

    async def ensure_body(self):
        async with self._lock:
            if self.box is not None and self.body.link.is_up:
                return
            from .body import Body, Devices
            from .policy import AuditLog, Policy
            from .tools import ToolBox
            target = self.controller
            if self.virtual and self.vserver is None:
                from .virtual_mcu import VirtualMCUServer, World
                self.vserver = VirtualMCUServer(body="glide", world=World(table=(-300, 900, -400, 400)))
                port = await self.vserver.start_tcp(host="127.0.0.1", port=0)
                target = self.controller = f"tcp://127.0.0.1:{port}"
            if self.body is None:
                Path(self.audit_path).parent.mkdir(parents=True, exist_ok=True)
                self.body = Body(target, Devices.simulated())
                await self.body.start(timeout=10.0)
                # the audit log keeps AuditLog's default, the app's figure (Q13, founder decision 29), and is
                # tidied to it at start as the app's is (CHECK-MIND M4)
                audit = AuditLog(self.audit_path)
                try:
                    audit.tidy()
                except (OSError, ValueError):   # CHECK-MIND M201: a bad file never stops the server's start
                    log.exception("audit tidy failed")
                self.policy = Policy(body=self.body, devices=self.body.devices, mode="owner", audit=audit)
                self._tidy_task = asyncio.create_task(self._retention_loop(audit))
                self.box = ToolBox(self.body, self.policy, skills_dir=self.skills_dir)
                log.info("body connected at %s", target)
                from .reflex import Reflexes
                self.reflex = Reflexes(self.body, idle=False)
                await self.reflex.remote_session_started(self.policy, self.REMOTE_LABEL)

    def tools(self):
        from mcp.types import Tool
        from .tools import SPECS
        return [Tool.model_validate({"name": s.name, "description": s.description, "inputSchema": s.input_schema,
                                     "_meta": {"anthropic/alwaysLoad": True}}) for s in SPECS]

    async def call(self, name: str, arguments: dict):
        from mcp.types import CallToolResult
        try:
            await self.ensure_body()
        except Exception as e:  # noqa: BLE001
            text = f"The body is not connected ({type(e).__name__}: {e}). It is sitting safely; try again."
            return CallToolResult.model_validate({"content": [{"type": "text", "text": text}], "isError": True})
        # ToolBox runs the policy (mode "owner") on every call and writes the audit log; Claude Code's own
        # permission prompts are the owner's business on top of that.
        r = await self.box.call_tool(name, arguments or {})
        m = r.as_mcp()
        return CallToolResult.model_validate({"content": m["content"], "isError": bool(r.is_error)})

    def build(self):
        from mcp.server.lowlevel import Server
        from mcp.types import ListToolsResult
        tools = self.tools()
        if _mcp_major() >= 2:
            async def on_list_tools(ctx, params):
                return ListToolsResult(tools=tools)

            async def on_call_tool(ctx, params):
                return await self.call(params.name, params.arguments or {})
            return Server(SERVER_NAME, version="0.1.0", on_list_tools=on_list_tools, on_call_tool=on_call_tool)
        server = Server(SERVER_NAME, version="0.1.0")

        @server.list_tools()
        async def list_tools():
            return tools

        @server.call_tool(validate_input=False)
        async def call_tool(name, arguments):
            return await self.call(name, arguments or {})
        return server

    @staticmethod
    async def _retention_loop(audit):
        """CHECK-MIND M104 (founder decision 29): the audit figure is applied at start and once a day while the
        server runs (the server may run for weeks with the owner's client attached)."""
        while True:
            await asyncio.sleep(RETENTION_CHECK_S)
            try:
                audit.tidy_if_due()
            except (OSError, ValueError):       # CHECK-MIND M201: nor ends its daily tidy
                log.exception("audit tidy failed")

    async def close(self):
        if self._tidy_task is not None:
            self._tidy_task.cancel()
        if self.reflex is not None and self.policy is not None and self.policy.remote_active:
            try:
                await self.reflex.remote_session_ended(self.policy)
            except Exception:  # noqa: BLE001
                pass
        for c in (self.body.close if self.body else None, self.vserver.close if self.vserver else None):
            if c:
                try:
                    await c()
                except Exception:  # noqa: BLE001
                    pass


async def serve(args) -> None:
    from mcp.server.stdio import stdio_server
    bts = BodyToolServer(args.controller, virtual=args.virtual, audit_path=args.audit, skills_dir=args.skills)
    server = bts.build()
    try:
        try:
            await bts.ensure_body()           # connect early so heartbeats run; tools retry if this fails
        except Exception as e:  # noqa: BLE001
            log.warning("body not connected yet: %s", e)
        async with stdio_server() as (read, write):
            await server.run(read, write, server.create_initialization_options())
    finally:
        await bts.close()


def main(argv=None):
    p = argparse.ArgumentParser(prog="python3 -m risha_brain.mcp_stdio", description=__doc__.splitlines()[0])
    p.add_argument("--controller", help="tcp://host:port of bodyd; default $RISHA_CONTROLLER (never a serial path)")
    p.add_argument("--virtual", action="store_true", help="start an in-process virtual controller")
    p.add_argument("--audit", help="audit log path")
    p.add_argument("--skills", help="skills directory for the play tool (default ~/.claude/skills)")
    args = p.parse_args(argv)
    logging.basicConfig(stream=sys.stderr, level=logging.WARNING, format="%(name)s: %(message)s")
    from .open_proposals import warn_open
    warn_open(log)                                  # to stderr; stdout is the MCP channel
    asyncio.run(serve(args))


if __name__ == "__main__":
    main()
