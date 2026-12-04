"""Byte transports for the link: a serial device path, tcp://host:port, or an in-process pipe.

All have the same small interface: `await open()`, `write(data)`, `await read()` (b"" when the other
side has gone), `await close()`. The serial transport is tested here against a pseudo-terminal only;
it has not been run against a real USB CDC device (not tested on hardware).
"""
from __future__ import annotations

import asyncio
import os
import socket
import termios

from .codec import parse_transport_url


class TcpTransport:
    def __init__(self, host: str, port: int):
        self.host, self.port = host, port
        self._reader = self._writer = None

    async def open(self):
        self._reader, self._writer = await asyncio.open_connection(self.host, self.port)
        sock = self._writer.get_extra_info("socket")
        if sock is not None:
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

    def fileno(self) -> int | None:
        """The socket's descriptor, for the link's heartbeat helper process (the link then writes every frame straight to it)."""
        sock = self._writer.get_extra_info("socket") if self._writer is not None else None
        return sock.fileno() if sock is not None else None

    def write(self, data: bytes):
        if self._writer is None or self._writer.is_closing():
            raise ConnectionError("transport is closed")
        self._writer.write(data)

    async def read(self) -> bytes:
        try:
            return await self._reader.read(4096)
        except (ConnectionError, OSError):
            return b""

    async def close(self):
        w, self._writer = self._writer, None
        if w is not None:
            w.close()
            try:
                await w.wait_closed()
            except (ConnectionError, OSError):
                pass


class SerialTransport:
    """A serial device opened raw: 8 data bits, no parity, no flow control, no echo, no translation
    (PROTOCOL.md section 2). The baud rate is ignored by USB CDC and is not set."""

    def __init__(self, path: str):
        self.path = path
        self._fd: int | None = None
        self._rx: asyncio.Queue = asyncio.Queue()
        self._tx = bytearray()
        self._loop = None

    async def open(self):
        self._loop = asyncio.get_running_loop()
        fd = os.open(self.path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        try:
            if os.isatty(fd):
                attrs = termios.tcgetattr(fd)
                attrs[0] &= ~(termios.IGNBRK | termios.BRKINT | termios.PARMRK | termios.ISTRIP | termios.INLCR
                              | termios.IGNCR | termios.ICRNL | termios.IXON | termios.IXOFF | termios.IXANY)
                attrs[1] &= ~termios.OPOST
                attrs[2] &= ~(termios.CSIZE | termios.PARENB | termios.CSTOPB | getattr(termios, "CRTSCTS", 0))
                attrs[2] |= termios.CS8 | termios.CREAD | termios.CLOCAL
                attrs[3] &= ~(termios.ECHO | termios.ECHONL | termios.ICANON | termios.ISIG | termios.IEXTEN)
                attrs[6][termios.VMIN], attrs[6][termios.VTIME] = 0, 0
                termios.tcsetattr(fd, termios.TCSANOW, attrs)
                termios.tcflush(fd, termios.TCIOFLUSH)
        except Exception:
            os.close(fd)
            raise
        self._fd = fd
        self._loop.add_reader(fd, self._readable)

    def fileno(self) -> int | None:
        """The device's descriptor, for the link's heartbeat helper process (the link then writes every frame straight to it)."""
        return self._fd

    def _readable(self):
        try:
            data = os.read(self._fd, 4096)
        except BlockingIOError:
            return
        except OSError:
            data = b""
        if not data:
            self._loop.remove_reader(self._fd)
        self._rx.put_nowait(data)

    def write(self, data: bytes):
        if self._fd is None:
            raise ConnectionError("transport is closed")
        self._tx += data
        self._flush()

    def _flush(self):
        try:
            while self._tx:
                n = os.write(self._fd, self._tx)
                del self._tx[:n]
            self._loop.remove_writer(self._fd)
        except BlockingIOError:
            self._loop.add_writer(self._fd, self._flush)
        except OSError as e:
            self._tx.clear()
            raise ConnectionError(str(e)) from e

    async def read(self) -> bytes:
        return await self._rx.get()

    async def close(self):
        fd, self._fd = self._fd, None
        if fd is not None:
            self._loop.remove_reader(fd)
            self._loop.remove_writer(fd)
            os.close(fd)
            self._rx.put_nowait(b"")


def open_transport(url: str):
    """A transport for '/dev/...' or 'tcp://host[:port]' (not yet opened)."""
    t = parse_transport_url(url)
    if t["kind"] == "serial":
        return SerialTransport(t["path"])
    return TcpTransport(t["host"], t["port"])
