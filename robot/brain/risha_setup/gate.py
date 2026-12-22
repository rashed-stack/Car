"""The connection gate (design 2.9 item 0; re-check finding S1A-R109, 2026-12-22): who may hold a connection, decided
when it is accepted, before TLS and before uvicorn sees it.

One device that opened 32 connections and sent nothing used to lock everyone out, the owner too: uvicorn's own
`limit_concurrency` answered 503 before the program's checks. Now:
- one address holds at most CONN_PER_PEER connections; the next one from it is closed at once;
- a connection with no request in progress for CONN_IDLE_S is closed (a TLS handshake that never ends too);
- when CONNECTIONS_MAX are held, the newcomer gets in and one connection without a paired phone's session is closed:
  one of the address that holds the most, an idle one before a busy one, the oldest first. A connection that carried
  a paired phone's session is never closed for a newcomer.
Every refusal is audited through the throttle (`request_refused`, check `connections`), so it cannot fill a file.
LogLimit keeps the server's own log short: at most LOG_LINES_MIN lines of one text a minute, the rest counted."""
from __future__ import annotations

import logging
import socket

from . import config as C


class _Conn(socket.socket):
    """An accepted connection that tells the gate when it is closed (asyncio closes it when the transport ends)."""
    gate = None

    def close(self):
        gate, self.gate = self.gate, None
        super().close()
        if gate is not None:
            gate.closed(self)


class _Listener(socket.socket):
    gate = None

    def accept(self):
        fd, addr = self._accept()
        conn = _Conn(self.family, self.type, self.proto, fileno=fd)
        if not self.gate.admit(conn, addr):
            conn.close()
            raise ConnectionAbortedError("refused by the connection gate")     # asyncio goes on to the next one
        return conn, addr


class _Entry:
    __slots__ = ("conn", "client", "peer", "since", "active", "trusted")

    def __init__(self, conn, client, peer, since):
        self.conn, self.client, self.peer, self.since = conn, client, peer, since
        self.active, self.trusted = 0, False


class ConnectionGate:
    def __init__(self, clock, *, most=C.CONNECTIONS_MAX, per_peer=C.CONN_PER_PEER, idle_s=C.CONN_IDLE_S,
                 on_refused=None):
        self.clock, self.most, self.per_peer, self.idle_s = clock, most, per_peer, idle_s
        self.on_refused = on_refused
        self.entries: dict = {}            # client (address, port) -> _Entry
        self.refused = self.dropped = 0

    # ---- at accept
    def _count(self, peer) -> int:
        return sum(1 for e in self.entries.values() if e.peer == peer)

    def admit(self, conn, addr) -> bool:
        client = (str(addr[0]), int(addr[1]))
        peer = client[0].removeprefix("::ffff:")
        if self._count(peer) >= self.per_peer or (len(self.entries) >= self.most and not self._make_room()):
            self.refused += 1
            if self.on_refused:
                self.on_refused(peer)
            return False
        conn.gate = self
        self.entries[client] = _Entry(conn, client, peer, self.clock.mono())
        return True

    def _make_room(self) -> bool:
        held: dict = {}
        for e in self.entries.values():
            held[e.peer] = held.get(e.peer, 0) + 1
        free = [e for e in self.entries.values() if not e.trusted]
        if not free:
            return False
        self._drop(min(free, key=lambda e: (-held[e.peer], e.active > 0, e.since)))
        return True

    def _drop(self, e) -> None:
        """Hang up: the transport sees the end of the connection and closes the socket itself."""
        self.entries.pop(e.client, None)
        self.dropped += 1
        try:
            e.conn.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    def closed(self, conn) -> None:
        for client, e in list(self.entries.items()):
            if e.conn is conn:
                del self.entries[client]

    # ---- from the request checks
    def begin(self, client) -> None:
        e = self.entries.get(client)
        if e:
            e.active += 1

    def end(self, client) -> None:
        e = self.entries.get(client)
        if e:
            e.active = max(0, e.active - 1)
            e.since = self.clock.mono()

    def trust(self, client) -> None:
        e = self.entries.get(client)
        if e:
            e.trusted = True

    # ---- the 1 s tick
    def tick(self) -> None:
        now = self.clock.mono()
        for e in list(self.entries.values()):
            if e.active == 0 and now - e.since >= self.idle_s:
                self._drop(e)

    # ---- the listening socket
    def listen(self, host: str, port: int) -> socket.socket:
        family, kind, proto, _, addr = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM,
                                                          flags=socket.AI_PASSIVE)[0]
        s = _Listener(family, kind, proto)
        try:
            s.gate = self
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if family == socket.AF_INET6:
                s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
            s.bind(addr)
            s.setblocking(False)
        except BaseException:
            s.close()
            raise
        return s


class LogLimit(logging.Filter):
    """At most C.LOG_LINES_MIN lines of the same text (its template) a minute; the next minute's first says how many
    were left out."""

    def __init__(self, clock):
        super().__init__()
        self.clock = clock
        self.seen: dict = {}               # template -> [start of its minute, lines, left out]

    def filter(self, record) -> bool:
        key = str(record.msg)[:200]
        now = self.clock.mono()
        s = self.seen.get(key)
        if s is None or now - s[0] >= 60:
            if len(self.seen) >= 256:
                self.seen.clear()
            left = s[2] if s else 0
            self.seen[key] = [now, 1, 0]
            if left:
                record.msg = f"{record.msg} ({left} more like this were not logged)"
            return True
        s[1] += 1
        if s[1] <= C.LOG_LINES_MIN:
            return True
        s[2] += 1
        return False


def limit_logs(clock, names=("uvicorn.error", "risha_setup.checks")) -> None:
    """Put one LogLimit on each logger an unpaired device can make write (idempotent)."""
    for n in names:
        logger = logging.getLogger(n)
        for f in list(logger.filters):
            if isinstance(f, LogLimit):
                logger.removeFilter(f)
        logger.addFilter(LogLimit(clock))
