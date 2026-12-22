"""MindLink: setupd's side of the link to mindd (design 3.2), on the shared protocol module linkproto.

connect -> hello -> subscribe -> on_up(); reconnect every 2 s while down; request(op, **args) returns the reply
object or raises MindDown (link down, or no reply within the timeout); events go to on_event. The arguments are
checked against linkproto before anything is sent, so setupd cannot send a shape mindd would refuse."""
from __future__ import annotations

import asyncio
import os
import socket
import struct

from . import linkproto as L
from .core import MindDown


class MindLink:
    def __init__(self, path, *, on_event=None, on_up=None, on_down=None, timeout: float = L.REQUEST_TIMEOUT_S,
                 reconnect_s: float = L.RECONNECT_S, peer_uid: int | None = None):
        self.path = str(path)
        # review S1A-12: the user that must serve the socket (mindd's); None means this process's own user, which
        # is right only for the tests and --fake. A server of any other user is never spoken to.
        self.peer_uid = os.geteuid() if peer_uid is None else int(peer_uid)
        self.refused_peers = 0
        self.on_event, self.on_up, self.on_down = on_event, on_up, on_down
        self.timeout, self.reconnect_s = timeout, reconnect_s
        self._reader = self._writer = None
        self._next = 1
        self._waiting: dict = {}
        self._task = None
        self._reader_task = None
        self.up = False
        self.closed = False
        self.connects = 0
        self.sent: list = []          # (op, args) of every request, for the tests' look at what crossed

    async def start(self):
        self._task = asyncio.create_task(self._run())

    async def close(self):
        self.closed = True
        for t in (self._task, self._reader_task):
            if t:
                t.cancel()
        for t in (self._task, self._reader_task):
            if t:
                try:
                    await t
                except (asyncio.CancelledError, Exception):
                    pass
        self._drop()

    def _drop(self):
        if self._writer is not None:
            try:
                self._writer.close()
            except Exception:
                pass
        self._reader = self._writer = None
        for fut in self._waiting.values():
            if not fut.done():
                fut.set_exception(MindDown())
        self._waiting.clear()
        was = self.up
        self.up = False
        if was and self.on_down:
            self.on_down()

    async def _run(self):
        while not self.closed:
            try:
                self._reader, self._writer = await asyncio.open_unix_connection(self.path, limit=L.LINE_MAX + 1)
            except OSError:
                await asyncio.sleep(self.reconnect_s)
                continue
            if not self._peer_ok():
                self.refused_peers += 1
                try:
                    self._writer.close()
                except Exception:
                    pass
                self._reader = self._writer = None
                await asyncio.sleep(self.reconnect_s)
                continue
            self.connects += 1
            self._reader_task = asyncio.create_task(self._read_loop())
            try:
                hello = await self._send("hello", {"proto": L.PROTO})
                if not hello.get("ok"):
                    raise MindDown()
                sub = await self._send("subscribe", {})
                if not sub.get("ok"):
                    raise MindDown()
                self.up = True
                if self.on_up:
                    await self.on_up()
                await self._reader_task
            except (MindDown, OSError, asyncio.IncompleteReadError):
                pass
            except asyncio.CancelledError:
                raise
            self._drop()
            if not self.closed:
                await asyncio.sleep(self.reconnect_s)

    def _peer_ok(self) -> bool:
        """SO_PEERCRED of the socket's server: its uid must be peer_uid."""
        try:
            sock = self._writer.get_extra_info("socket")
            raw = sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
            _pid, uid, _gid = struct.unpack("3i", raw)
        except (OSError, AttributeError, struct.error):
            return False
        return uid == self.peer_uid

    async def _read_loop(self):
        while True:
            try:
                line = await self._reader.readline()
            except (ValueError, asyncio.LimitOverrunError, OSError):
                return
            if not line:
                return
            try:
                obj = L.decode_incoming(line.rstrip(b"\n"))
            except L.LinkError:
                continue                       # never acted on, never logged with its content
            if "ev" in obj:
                if self.on_event:
                    try:
                        self.on_event(obj)
                    except Exception:
                        pass
                continue
            fut = self._waiting.pop(obj["id"], None)
            if fut and not fut.done():
                fut.set_result(obj)

    async def _send(self, op, args):
        if self._writer is None:
            raise MindDown()
        rid = self._next
        self._next += 1
        data = L.request(rid, op, **args)
        fut = asyncio.get_running_loop().create_future()
        self._waiting[rid] = fut
        self.sent.append((op, dict(args)))
        try:
            self._writer.write(data)
            await self._writer.drain()
            return await asyncio.wait_for(fut, self.timeout)
        except asyncio.TimeoutError:
            # review S1A-12: a brain that does not answer is down: the connection is closed (the read loop ends,
            # the page says "the brain is not running") and a new one is tried
            self._waiting.pop(rid, None)
            if self._writer is not None:
                try:
                    self._writer.close()
                except Exception:
                    pass
            raise MindDown()
        except (OSError, ConnectionError):
            self._waiting.pop(rid, None)
            raise MindDown()

    async def request(self, op: str, **args) -> dict:
        if not self.up:
            raise MindDown()
        return await self._send(op, args)
