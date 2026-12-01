"""Runs a VirtualMCU in an asyncio loop: one tick per 5 ms of loop time, served on a TCP port (the
host-build rules of PROTOCOL.md section 18) and/or an in-process pipe for simulated-time tests."""
from __future__ import annotations

import asyncio
import socket

from .core import VirtualMCU

MAX_CATCH_UP_TICKS = 4


class InProcTransport:
    """The brain's end of an in-process pipe to a VirtualMCUServer. Same interface as the link's
    transports: open(), write(data), read() -> bytes (b'' when closed), close()."""

    def __init__(self, server: "VirtualMCUServer"):
        self._server = server
        self._rx: asyncio.Queue = asyncio.Queue()
        self.is_open = False

    async def open(self):
        if self._server._client is not None and self._server._client is not self:
            raise ConnectionRefusedError("the virtual controller serves one client at a time")
        self._server._client = self
        self.is_open = True

    def write(self, data: bytes):
        if not self.is_open:
            raise ConnectionError("transport is closed")
        self._server._from_brain(data)

    async def read(self) -> bytes:
        return await self._rx.get()

    async def close(self):
        if self.is_open:
            self.is_open = False
            if self._server._client is self:
                self._server._client = None
                self._server.mcu.connection_closed()
            self._rx.put_nowait(b"")

    def _deliver(self, data: bytes):
        self._rx.put_nowait(data)


class VirtualMCUServer:
    def __init__(self, mcu: VirtualMCU | None = None, **mcu_kwargs):
        self.mcu = mcu or VirtualMCU(**mcu_kwargs)
        self._task: asyncio.Task | None = None
        self._tcp: asyncio.AbstractServer | None = None
        self._client = None                  # InProcTransport or asyncio.StreamWriter
        self.port: int | None = None
        self.ticks_slipped = 0               # ticks not run because the host stalled (real time only)

    # ---- life cycle

    async def start(self):
        """Start ticking. Idempotent."""
        if self._task is None:
            self._task = asyncio.get_running_loop().create_task(self._run())
        return self

    async def start_tcp(self, host: str = "127.0.0.1", port: int = 0) -> int:
        """Listen for one client. port 0 picks a free port; the port in use is returned."""
        await self.start()
        self._tcp = await asyncio.start_server(self._on_client, host, port)
        self.port = self._tcp.sockets[0].getsockname()[1]
        return self.port

    def connect_inproc(self) -> InProcTransport:
        return InProcTransport(self)

    async def close(self):
        if self._tcp is not None:
            self._tcp.close()
            self._tcp = None
        c = self._client
        if isinstance(c, asyncio.StreamWriter):
            c.close()
        elif c is not None:
            await c.close()
        if self._task is not None:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            self._task = None

    async def __aenter__(self):
        return await self.start()

    async def __aexit__(self, *exc):
        await self.close()

    # ---- ticking

    async def _run(self):
        loop = asyncio.get_running_loop()
        period = self.mcu.tick_ms / 1000.0
        next_t = loop.time() + period
        while True:
            delay = next_t - loop.time()
            if delay > 0:
                await asyncio.sleep(delay)
            else:
                await asyncio.sleep(0)       # let pending input in before the tick
            due = int((loop.time() - next_t) / period) + 1
            if due > MAX_CATCH_UP_TICKS:     # the host stalled: let the simulated clock slip
                self.ticks_slipped += due - MAX_CATCH_UP_TICKS
                next_t += (due - MAX_CATCH_UP_TICKS) * period
                due = MAX_CATCH_UP_TICKS
            for _ in range(max(1, due)):
                self.mcu.tick()
                next_t += period
            self._flush()

    def _from_brain(self, data: bytes):
        self.mcu.feed(data)
        self._flush()

    def _flush(self):
        data = self.mcu.take_output()
        if not data or self._client is None:
            return
        if isinstance(self._client, asyncio.StreamWriter):
            if not self._client.is_closing():
                self._client.write(data)
        else:
            self._client._deliver(data)

    # ---- TCP

    async def _on_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
        if self._client is not None:         # one client at a time: a second one is closed at once
            writer.close()
            return
        sock = writer.get_extra_info("socket")
        if sock is not None:
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self._client = writer
        self.mcu.take_output()
        try:
            while True:
                data = await reader.read(4096)
                if not data:
                    break
                self._from_brain(data)
        except (ConnectionError, asyncio.CancelledError):
            pass
        finally:
            if self._client is writer:
                self._client = None
                self.mcu.connection_closed()
                self.mcu.take_output()
            writer.close()
