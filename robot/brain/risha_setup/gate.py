"""The connection gate (design 2.9 item 0; re-check finding S1A-R109, 2026-12-22): who may hold a connection, decided
when it is accepted, before TLS and before uvicorn sees it.

One device that opened 32 connections and sent nothing used to lock everyone out, the owner too: uvicorn's own
`limit_concurrency` answered 503 before the program's checks. Now:
- one address holds at most CONN_PER_PEER connections; the next one from it is closed at once;
- a connection with no request in progress for CONN_IDLE_S is closed;
- when CONNECTIONS_MAX are held, the newcomer gets in and one connection without a paired phone's session is closed:
  one that was opened or used in the last CONN_NEW_S only when there is no older one; of the rest, one of the address
  that holds the most, an idle one before a busy one, the oldest first. So a newcomer gets in, but under a flood from
  many addresses it can be dropped again before it is answered (S1A-R205, design 1.7). A connection that carried a
  paired phone's session is never closed for a newcomer.
The table holds the connections themselves, not the client's address and port: the same client port can be connected
to two addresses of the robot at once, and both count (S1A-R201). A request finds its connection by both ends.
Before the handshake (S1A-R401) a connection is cheap to open and dear to hold, and asyncio takes every waiting one at
once. So a connection the other side has already left is closed before anything is built for it; at most HANDSHAKES_MAX
are in their handshake, for HANDSHAKE_S; and while ENDING_MAX that were hung up on have not ended yet, no more are
accepted: the next ones wait in the system's queue.
MemoryGuard is the last wall under the unit's 128 MB (S1A-R301): while the program's memory is full, whatever the
cause, the gate lets in one newcomer a second and keeps few connections. Before that, from MEMORY_GIVE_BACK on, it gives
memory back after every GIVE_BACK_ACCEPTS connections, and from MEMORY_RAISED on takes at most RAISED_ACCEPTS_S a second.
Every refusal is audited through the throttle (`request_refused`, check `connections`), so it cannot fill a file.
LogLimit keeps the server's own log short: at most LOG_LINES_MIN lines of one text a minute, the rest counted."""
from __future__ import annotations

import asyncio
import ctypes
import gc
import logging
import os
import select
import socket

from . import config as C


class _Conn(socket.socket):
    """An accepted connection that tells the gate when it is closed (asyncio closes it when the transport ends)."""
    gate = None

    def close(self):
        gate, self.gate = self.gate, None
        _let_go(self.fileno())
        super().close()
        if gate is not None:
            gate.closed(self)


def _let_go(fd) -> None:
    """When a connection is reset or its handshake fails, asyncio's transport and its own method go on holding each other
    until a garbage collection (S1A-R401); an orderly end clears that itself."""
    try:
        transport = asyncio.get_running_loop()._transports.get(fd)
    except (RuntimeError, AttributeError):           # no loop runs here, or it is not asyncio's own
        return
    if getattr(transport, "_read_ready_cb", None) is not None and transport.is_closing():
        transport._read_ready_cb = None


def _left(conn) -> bool:
    """The other side has already closed or reset this connection."""
    p = select.poll()
    p.register(conn, select.POLLRDHUP)               # a reset and an error are always told
    return bool(p.poll(0))


class _Listener(socket.socket):
    gate = None

    def accept(self):
        if self.gate.must_pause():
            raise BlockingIOError("the connections that were hung up on end first")   # asyncio asks again at once
        fd, addr = self._accept()
        conn = _Conn(self.family, self.type, self.proto, fileno=fd)
        self.gate.accepted()
        if _left(conn):
            conn.close()
            raise ConnectionAbortedError("the other side has gone")
        if not self.gate.admit(conn, addr, conn.getsockname()):
            conn.close()
            raise ConnectionAbortedError("refused by the connection gate")     # asyncio goes on to the next one
        return conn, addr


class _Entry:
    __slots__ = ("conn", "client", "server", "peer", "since", "active", "trusted", "shaken")

    def __init__(self, conn, client, peer, since, server=None):
        self.conn, self.client, self.peer, self.since, self.server = conn, client, peer, since, server
        self.active, self.trusted, self.shaken = 0, False, False


def resident() -> int:
    """The resident memory of this program in bytes (0 where the system does not tell)."""
    try:
        with open("/proc/self/statm", "rb") as f:
            return int(f.read().split()[1]) * os.sysconf("SC_PAGE_SIZE")
    except (OSError, ValueError, IndexError):
        return 0


def give_back() -> None:
    """Collect the garbage and give the freed memory back to the system (glibc keeps it otherwise)."""
    gc.collect()
    try:
        ctypes.CDLL(None).malloc_trim(0)
    except (OSError, AttributeError):                # not glibc
        pass


class MemoryGuard:
    """Whether the program's memory is full, after giving back what it can (at most once a second: it takes time)."""

    def __init__(self, clock, *, full=C.MEMORY_FULL, read=resident, free=give_back):
        self.clock, self.limit, self.read, self.free = clock, full, read, free
        self.freed_at = self.let_in_at = self.full_at = self.raised_at = None
        self.accepts = self.raised = 0     # accepted since memory was last looked at; let in this second while raised

    def _once_a_second(self, name) -> bool:
        now, last = self.clock.mono(), getattr(self, name)
        if last is not None and now - last < 1.0:
            return False
        setattr(self, name, now)
        return True

    def full(self) -> bool:
        if self.read() < self.limit:
            return False
        if self._once_a_second("freed_at"):
            self.free()
            if self.read() < self.limit:
                return False
        self.full_at = self.clock.mono()
        return True

    def accepted(self) -> None:
        """S1A-R401: thousands of connections can come and go within the second between two looks at the clock."""
        self.accepts += 1
        if self.accepts >= C.GIVE_BACK_ACCEPTS:
            self.accepts = 0
            if self.read() >= C.MEMORY_GIVE_BACK:
                self.freed_at = self.clock.mono()
                self.free()                          # takes time, so not while the memory is low

    def most(self, usual: int) -> int:
        """How many connections the gate may hold: few while the memory is full and for a while after it."""
        if self.full_at is None or self.clock.mono() - self.full_at >= C.MEMORY_CALM_S:
            return usual
        return min(usual, C.MEMORY_CONNECTIONS)

    def lets_in(self) -> bool:
        """One newcomer a second while it is full, so that memory that stays high shuts nobody out for good."""
        return not self.full() or self._once_a_second("let_in_at")

    def in_pace(self) -> bool:
        """S1A-R401: while the memory is raised, so many newcomers a second and no more."""
        if self.read() < C.MEMORY_RAISED:
            return True
        if self._once_a_second("raised_at"):
            self.raised = 0
        self.raised += 1
        return self.raised <= C.RAISED_ACCEPTS_S


class ConnectionGate:
    def __init__(self, clock, *, most=C.CONNECTIONS_MAX, per_peer=C.CONN_PER_PEER, idle_s=C.CONN_IDLE_S,
                 on_refused=None, memory=None):
        self.clock, self.most, self.per_peer, self.idle_s = clock, most, per_peer, idle_s
        self.on_refused, self.memory = on_refused, memory
        self.entries: dict = {}            # the connection itself -> _Entry
        self.ending: dict = {}             # the same for those hung up on in their handshake and not closed yet
        self.refused = self.dropped = 0

    # ---- at accept
    def accepted(self) -> None:
        if self.memory is not None:
            self.memory.accepted()

    def must_pause(self) -> bool:
        return len(self.ending) >= C.ENDING_MAX

    def _count(self, peer) -> int:
        return sum(1 for e in self.entries.values() if e.peer == peer)

    def _most(self) -> int:
        return self.most if self.memory is None else self.memory.most(self.most)

    def _must_wait(self) -> bool:
        """The memory is full or raised: this newcomer is not let in, and only few connections are kept, now."""
        if self.memory is None or (self.memory.lets_in() and self.memory.in_pace()):
            return False
        self._shed()
        return True

    def _shed(self) -> None:
        while len(self.entries) > self._most() and self._make_room():
            pass

    def admit(self, conn, addr, local=None) -> bool:
        """`addr` is the client's end, `local` the robot's end of the connection."""
        client = (str(addr[0]), int(addr[1]))
        peer = client[0].removeprefix("::ffff:")
        if self._count(peer) >= self.per_peer or self._must_wait() or (
                len(self.entries) >= self._most() and not self._make_room()):
            self.refused += 1
            if self.on_refused:
                self.on_refused(peer)
            return False
        self._limit_handshakes()
        conn.gate = self
        self.entries[conn] = _Entry(conn, client, peer, self.clock.mono(), local and (str(local[0]), int(local[1])))
        return True

    def _limit_handshakes(self) -> None:
        """At most HANDSHAKES_MAX in their handshake, the newcomer too: the oldest goes, first of an address that has more
        open than a browser would."""
        shaking = [e for e in self.entries.values() if not e.shaken]
        if len(shaking) >= C.HANDSHAKES_MAX:
            held = self._held()
            self._drop(min(shaking, key=lambda e: (held[e.peer] <= C.BROWSER_CONNECTIONS, e.since)))

    def _held(self) -> dict:
        held: dict = {}
        for e in self.entries.values():
            held[e.peer] = held.get(e.peer, 0) + 1
        return held

    def _make_room(self) -> bool:
        held = self._held()
        free = [e for e in self.entries.values() if not e.trusted]
        if not free:
            return False
        new = self.clock.mono() - C.CONN_NEW_S
        self._drop(min(free, key=lambda e: (e.since > new, -held[e.peer], e.active > 0, e.since)))
        return True

    def _drop(self, e) -> None:
        """Hang up: the transport sees the end of the connection and closes the socket itself."""
        self.entries.pop(e.conn, None)
        self.dropped += 1
        if not e.shaken:
            self.ending[e.conn] = e
        try:
            e.conn.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    def closed(self, conn) -> None:
        self.entries.pop(conn, None)
        self.ending.pop(conn, None)

    def handshaken(self, client, server=None) -> None:
        """From the server: this connection is through its handshake (on port 80, which has none: it is set up)."""
        e = self._find(client, server)
        if e:
            e.shaken = True
            return
        e = self._find(client, server, self.ending)
        if e:                                        # done just as it was hung up on: nobody waits for its end
            del self.ending[e.conn]

    # ---- from the request checks (client and server: both ends, as the scope of the request gives them)
    def _find(self, client, server=None, among=None):
        """The newest connection with these two ends (an end that is not known matches any)."""
        for e in reversed((self.entries if among is None else among).values()):
            if e.client == client and (server is None or e.server is None or e.server == server):
                return e
        return None

    def begin(self, client, server=None) -> None:
        e = self._find(client, server)
        if e:
            e.active += 1
            e.shaken = True

    def end(self, client, server=None) -> None:
        e = self._find(client, server)
        if e:
            e.active = max(0, e.active - 1)
            e.since = self.clock.mono()

    def trust(self, client, server=None) -> None:
        e = self._find(client, server)
        if e:
            e.trusted = True

    def hang_up(self, client, server=None) -> None:
        """S1A-R202: the other side does not read its answer; a paired phone's connection too (it opens a new one)."""
        e = self._find(client, server)
        if e:
            self._drop(e)

    # ---- the 1 s tick
    def tick(self) -> None:
        now = self.clock.mono()
        for e in list(self.entries.values()):
            if e.active == 0 and now - e.since >= self.idle_s:
                self._drop(e)
            elif not e.shaken and now - e.since >= C.HANDSHAKE_S:
                self._drop(e)
        if self.memory is not None and self.memory.full():
            self._shed()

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
    """At most C.LOG_LINES_MIN lines of the same text (the first line of its template: asyncio puts socket numbers on
    the ones after it) a minute; the next minute's first says how many were left out."""

    def __init__(self, clock):
        super().__init__()
        self.clock = clock
        self.seen: dict = {}               # template -> [start of its minute, lines, left out]

    def filter(self, record) -> bool:
        key = str(record.msg).split("\n", 1)[0][:200]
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


def limit_logs(clock, names=("uvicorn.error", "risha_setup.checks", "asyncio")) -> None:
    """Put one LogLimit on each logger an unpaired device can make write (idempotent)."""
    for n in names:
        logger = logging.getLogger(n)
        for f in list(logger.filters):
            if isinstance(f, LogLimit):
                logger.removeFilter(f)
        logger.addFilter(LogLimit(clock))
