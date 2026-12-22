"""Round 7, stage S1 part A, fix round 4: the tests of the third re-check's findings of 2026-12-22 (CHECK-SETUP-7.md,
"Re-check 3 of stage S1, part A"): S1A-R301 (the memory a visitor can take) and S1A-R302 (three parts without a test)."""
import argparse
import asyncio
import gc
import pathlib
import socket
import ssl
import struct
import time
import tracemalloc
from asyncio import sslproto
from pathlib import Path

import pytest

from risha_setup import __main__ as program
from risha_setup import config as C
from risha_setup import gate as G
from risha_setup import server as srv
from risha_setup.clock import FakeClock
from risha_setup.phones import name_problem
from setup_rig import Rig
from test_setup_review2 import ask, client_ctx, scenario
from test_setup_review3 import HOSTS, Sock, dial_from, until, with_two_addresses

MB = 1 << 20


def page(port):
    return f"GET /static/app.js HTTP/1.1\r\nHost: risha.local:{port}\r\n\r\n".encode()


def tls_layers():
    return [o for o in gc.get_objects() if type(o) is sslproto.SSLProtocol]


# ---------------------------------------------------------------------------------------------------- S1A-R301
@pytest.mark.parametrize("end", ["cut", "reset", "goodbye"])
def test_s1ar301_a_finished_connection_leaves_nothing_behind(end):
    """v_rate.py partget: ask for the page's script, read the first bytes, go. With the garbage collector switched off,
    so that nothing hides what a connection leaves: no TLS layer, no timer, and under 4 kB for each connection."""
    def visit(port, i):
        s = client_ctx().wrap_socket(dial_from(port, HOSTS[0], f"127.0.0.{20 + i % 8}"), server_hostname="risha.local")
        s.sendall(page(port))
        s.recv(100)
        if end == "goodbye":
            try:
                s.unwrap()
            except OSError:
                pass
        if end == "reset":
            s.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        s.close()

    def t(rig, port, on_loop):
        def visits(n):
            for i in range(n):
                visit(port, i)
            assert until(lambda: on_loop(lambda: len(rig.core.gate.entries)) == 0)
            time.sleep(0.1)
        visits(20)                                                  # what is made once is made now
        on_loop(gc.collect)
        gc.disable()
        layers = len(on_loop(tls_layers))                           # not while the memory is counted: it makes a list
        tracemalloc.start()
        try:
            grown = []
            for _ in range(3):                                      # what a connection leaves, it leaves every time;
                before = tracemalloc.get_traced_memory()[0]         # what another part of the suite takes, it does not
                visits(20)
                grown.append((tracemalloc.get_traced_memory()[0] - before) / 20)
            left = len(on_loop(tls_layers)) - layers
            timers = on_loop(lambda: [h for h in asyncio.get_running_loop()._scheduled
                                      if not h.cancelled() and "keep_alive" in repr(h)])
        finally:
            tracemalloc.stop()
            gc.enable()
        assert left == 0 and not timers
        assert min(grown) < 4096, f"bytes left by each finished connection, three times 20 of them: {grown}"
    with_two_addresses(t)


def interning():
    """The lines of pathlib that intern a name (pathlib.py in Python 3.11, a folder of files in 3.13)."""
    where = Path(pathlib.__file__)
    files = where.parent.glob("*.py") if where.name == "__init__.py" else [where]
    return [(str(f), n) for f in files for n, line in enumerate(f.read_text().splitlines(), 1) if "sys.intern(" in line]


def counted():
    """The bytes held now, without what the lines above took: Python's table of interned names grows by 1.9 MB in one
    step at some moment or other, which is nobody's connection. Whatever else pathlib took counts: the page's own files
    are read through it (S1A-R502)."""
    lines = interning()
    assert lines
    seen = tracemalloc.take_snapshot().filter_traces([tracemalloc.Filter(False, f, n) for f, n in lines])
    return sum(s.size for s in seen.statistics("filename"))


def test_s1ar301_a_held_connection_takes_little():
    """Requests without an end and no answer read (v_hold.py pipe): asyncio's own limits let one connection keep 768 kB."""
    def t(rig, port, on_loop):
        assert ask(port, "127.0.0.5") == 200
        held = []
        tracemalloc.start()
        try:
            before = counted()
            for i in range(8):
                s = client_ctx().wrap_socket(dial_from(port, HOSTS[0], f"127.0.0.{20 + i}", rcvbuf=2048),
                                             server_hostname="risha.local")
                s.settimeout(5)
                held.append(s)
                left = 500_000                                       # first it reads 40 answers like an honest visitor:
                s.sendall(page(port) * 40)                           # nothing of them may stay (S1A-R502)
                while left > 0:
                    left -= len(s.recv(65536))
                s.settimeout(0.3)
                try:
                    for _ in range(100):
                        s.sendall(page(port) * 200)
                except OSError:
                    pass
            on_loop(gc.collect)                                      # what the requests left is not what is held
            each = (counted() - before) / len(held)
            assert on_loop(lambda: len(rig.core.gate.entries)) == len(held)
        finally:
            tracemalloc.stop()
        assert each < 128 * 1024, f"{each:.0f} bytes for each held connection"
        now = on_loop(lambda: [(p._ssl_buffer, p._app_transport.get_read_buffer_limits()[1],
                                p._app_transport.get_write_buffer_limits()[1]) for p in tls_layers()
                               if p._server_side and p._app_transport is not None])
        assert len(now) == len(held)
        assert {(len(b), r, w) for b, r, w in now} == {(C.CONN_BUFFER,) * 3}
        for s in held:
            s.close()
    with_two_addresses(t)


def test_s1ar301_port_80_reads_and_keeps_little_too():
    class Transport:
        limits = None

        def get_extra_info(self, name, default=None):
            return default

        def set_write_buffer_limits(self, high=None, low=None):
            self.limits = high
    rig = Rig()
    try:
        cfg = srv.http_config(rig.core, "127.0.0.1", 8080)
        cfg.load()
        assert cfg.http_protocol_class is srv.PageProtocol

        async def t():
            state = srv.uvicorn.server.ServerState()
            transport = Transport()
            srv.PageProtocol(config=cfg, server_state=state, app_state={}).connection_made(transport)
            assert (transport.max_size, transport.limits) == (C.CONN_BUFFER, C.CONN_BUFFER)
        asyncio.run(t())
    finally:
        rig.cleanup()


def test_s1ar301_the_store_of_tls_sessions_stays_small():
    """TLS 1.2 without tickets: OpenSSL would keep 20,480 sessions for 2 hours. One OpenSSL (3.0.13, with Python 3.11 on
    this computer; S1A-R505) keeps none at all for these visitors. That is harmless: the store is then always empty, which
    is what the limit is for, and a visitor only makes a whole handshake again; so 0 is accepted, and nothing between."""
    rig = Rig()

    def visit(server):
        c = client_ctx()
        c.maximum_version = ssl.TLSVersion.TLSv1_2
        c.options |= ssl.OP_NO_TICKET
        a, b = ssl.MemoryBIO(), ssl.MemoryBIO()
        ends = [c.wrap_bio(a, b), server.wrap_bio(b, a, server_side=True)]
        for _ in range(10):
            for e in list(ends):
                try:
                    e.do_handshake()
                    ends.remove(e)
                except ssl.SSLWantReadError:
                    pass
        assert not ends
    try:
        cfg = srv.https_config(rig.core, "127.0.0.1", 8443)
        cfg.load()
        tls, seen = cfg.ssl, []
        for _ in range(C.TLS_SESSIONS_MAX + 40):
            visit(tls)
            seen.append(tls.real.session_stats()["number"])
        if max(seen) > 0:                                            # else this OpenSSL keeps none
            assert max(seen) == C.TLS_SESSIONS_MAX and seen[-1] == 40     # they were kept, and then let go
        assert tls.real.minimum_version == ssl.TLSVersion.TLSv1_2

        def unreadable():
            raise OSError("no key now")
        tls.make = unreadable
        for _ in range(C.TLS_SESSIONS_MAX):
            visit(tls)                                              # a file that cannot be read stops no visitor
    finally:
        rig.cleanup()


class Memory:
    """A program whose memory the test sets."""
    def __init__(self, clock, now=50 * MB, after=None):
        self.now, self.after, self.freed = now, after, 0
        self.guard = G.MemoryGuard(clock, read=lambda: self.now, free=self.free)

    def free(self):
        self.freed += 1
        if self.after is not None:
            self.now = self.after


def newcomer(gate, i, peer=None):
    s = Sock()
    s.ok = gate.admit(s, (peer or f"10.0.{i // 200}.{i % 200}", 1000 + i), ("192.168.1.50", 443))
    if s.ok:
        gate.handshaken((peer or f"10.0.{i // 200}.{i % 200}", 1000 + i), ("192.168.1.50", 443))     # S1A-R401
    return s


def test_s1ar301_the_guard_keeps_few_connections_while_the_memory_is_full():
    clock = FakeClock()
    m = Memory(clock)
    gate, plain = (G.ConnectionGate(clock, memory=m.guard) for _ in range(2))
    held = [newcomer(gate, i) for i in range(100)]
    others = [newcomer(plain, i) for i in range(60)]
    for s in held[:3]:
        gate.trust(next(e.client for e in gate.entries.values() if e.conn is s))
    gate.tick()
    assert all(s.ok and not s.down for s in held + others) and m.freed == 0      # not full: nothing is done
    m.now = C.MEMORY_FULL
    gate.tick()
    plain.tick()
    assert sum(not s.down for s in held) == sum(not s.down for s in others) == C.MEMORY_CONNECTIONS
    assert not any(s.down for s in held[:3])                         # a paired phone keeps its connections
    assert m.freed == 1                                              # freeing takes time: once a second at most
    clock.advance(1)
    gate.tick()
    assert m.freed == 2
    m.now = 50 * MB                                                  # no longer full, but it was a moment ago
    more = [newcomer(gate, 200 + i) for i in range(40)]
    assert all(s.ok for s in more) and len(gate.entries) == C.MEMORY_CONNECTIONS
    clock.advance(C.MEMORY_CALM_S)
    more = [newcomer(gate, 300 + i) for i in range(40)]
    assert len(gate.entries) == C.MEMORY_CONNECTIONS + 40


def test_s1ar301_the_guard_lets_one_newcomer_in_a_second_while_the_memory_is_full():
    """Full for good (a cause nobody foresaw, or a robot where the program is larger): slow, never shut."""
    clock, refused = FakeClock(), []
    m = Memory(clock, now=C.MEMORY_FULL)
    gate = G.ConnectionGate(clock, memory=m.guard, on_refused=refused.append)
    for second in range(5):
        came = [newcomer(gate, 10 * second + i) for i in range(10)]
        assert [s.ok for s in came] == [True] + [False] * 9
        clock.advance(1)
    assert len(refused) == gate.refused == 45


def test_s1ar301_memory_that_can_be_given_back_shuts_nobody_out():
    clock = FakeClock()
    m = Memory(clock, now=C.MEMORY_FULL + 5 * MB, after=60 * MB)
    gate = G.ConnectionGate(clock, memory=m.guard)
    assert all(newcomer(gate, i).ok for i in range(20)) and m.freed == 1 and len(gate.entries) == 20


def test_s1ar301_the_guard_reads_and_frees_the_real_memory():
    class Knot:
        pass
    start = G.resident()
    assert start > 10 * MB
    gc.disable()
    try:
        for _ in range(2000):
            k = Knot()
            k.me, k.data = k, bytearray(b"x" * 20000)
        del k
        full = G.resident()
        assert full - start > 30 * MB
        G.give_back()
        assert G.resident() - start < 10 * MB
    finally:
        gc.enable()


def test_s1ar301_the_program_runs_with_the_guard(monkeypatch, tmp_path):
    seen = {}

    class Enough(Exception):
        pass

    def servers(core, **kw):
        seen.update(kw, core=core)
        raise Enough
    monkeypatch.setattr(program, "servers", servers)
    args = argparse.Namespace(fake=True, data_root=str(tmp_path / "data"), run_dir=str(tmp_path), host="127.0.0.1",
                              https_port=8443, http_port=8080, name=None, control=None)
    with pytest.raises(Enough):
        asyncio.run(program.run(args))
    guard = seen["memory"]
    assert isinstance(guard, G.MemoryGuard) and guard.limit == C.MEMORY_FULL and guard.read is G.resident
    gates = srv.make_gates(seen["core"], guard)
    assert [g.memory for g in gates] == [guard, guard]
    # under the unit's 128 MB (design 4.3 item 10), with room for what comes in within a second
    assert C.MEMORY_FULL <= 84 * MB
    seen["core"].stop()


# ---------------------------------------------------------------------------------------------------- S1A-R302
def test_s1ar302_the_time_of_an_answer_is_for_the_whole_answer(monkeypatch):
    """An answer is two messages. The first takes 0.6 s of the 1 s; the second has only the rest."""
    monkeypatch.setattr(C, "ANSWER_S", 1.0)

    async def t(rig):
        gate = rig.core.gate = G.ConnectionGate(rig.clock)
        conn, client, server, sent = Sock(), ("192.168.1.66", 50000), ("192.168.1.50", 443), []
        gate.admit(conn, client, server)

        async def send(m):
            await asyncio.sleep(0.6)
            sent.append(m["type"])
        scope = {"type": "http", "method": "GET", "path": "/static/app.js", "query_string": b"", "client": client,
                 "server": server, "headers": [(b"host", b"risha.local")]}
        await asyncio.wait_for(rig.app(scope, None, send), 3)
        assert sent == ["http.response.start"] and conn.down
        lines = [l for l in rig.core.audit.lines("general") if l.get("check") == "answer_unread"]
        assert [l["peer"] for l in lines] == ["192.168.1.66"]
    scenario(t)


def test_s1ar302_a_sign_over_the_persian_yeh_does_not_end_the_word():
    """With a shadda between them the yeh still joins the next letter, so it is drawn with its dots."""
    arabic, persian, dotless = ("\u0639\u0644" + y + "\u0651\u0629" for y in "\u064a\u06cc\u0649")
    assert name_problem(persian, [arabic]) == "name_taken"
    assert name_problem(persian, [dotless]) is None


def test_s1ar302_an_alef_beside_a_latin_letter_is_an_l():
    for paired, lookalike in (("Ali", "A\u0627i"), ("lina", "\u0627ina")):
        assert name_problem(lookalike, [paired]) == "name_taken", paired
    assert name_problem("Ali \u0627\u062d\u0645\u062f", ["Ali \u0644\u062d\u0645\u062f"]) is None   # elsewhere an alef
