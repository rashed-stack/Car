"""Round 7, stage S1 part A, fix round 5: the tests of the fourth re-check's findings of 2026-12-22 (CHECK-SETUP-7.md,
"Set-up core: re-check 4"): S1A-R401, the memory that connections take which end before their handshake is done."""
import contextlib
import gc
import socket
import ssl
import struct
import threading
import time
from asyncio import selector_events, sslproto

import pytest

from risha_setup import config as C
from risha_setup import gate as G
from risha_setup.clock import FakeClock
from test_setup_review2 import ask, client_ctx
from test_setup_review3 import HOSTS, Sock, dial_from, until, with_two_addresses
from test_setup_review4 import MB, Memory

ROBOT = ("192.168.1.50", 443)


def first_message():
    """What a browser sends first (the start of a TLS handshake)."""
    out = ssl.MemoryBIO()
    with pytest.raises(ssl.SSLWantReadError):
        client_ctx().wrap_bio(ssl.MemoryBIO(), out, server_hostname="risha.local").do_handshake()
    return out.read()


def hang_up(s, reset=False):
    if reset:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
    s.close()


@contextlib.contextmanager
def kept_busy(on_loop):
    """The program does something else inside this block, so that whoever comes has to wait."""
    began, go = threading.Event(), threading.Event()
    t = threading.Thread(target=lambda: on_loop(lambda: (began.set(), go.wait(8))))
    t.start()
    assert began.wait(5)
    try:
        yield
    finally:
        go.set()
        t.join()


def comes(gate, i, peer=None):
    s = Sock()
    s.ends = ((peer or f"10.0.{i // 200}.{i % 200}", 1000 + i), ROBOT)
    s.ok = gate.admit(s, *s.ends)
    return s


# ---- the real server: a burst
def test_s1ar401_a_burst_of_connections_is_not_taken_all_at_once(monkeypatch):
    """600 connections wait when the program looks (a broken-off handshake each, still open): before, all of them were
    given a TLS layer at once, also those the gate had hung up on. The owner's page still opens afterwards. The system's
    queue is as long here as it was then (it is 128 since S1A-R501), so that all 600 can wait: the gate alone must hold."""
    monkeypatch.setattr(C, "LISTEN_BACKLOG", 2048)
    alive, most = [0], [0]
    make, end = sslproto.SSLProtocol.__init__, sslproto.SSLProtocol.connection_lost

    def made(self, *a, **k):
        make(self, *a, **k)
        if self._server_side:
            alive[0] += 1
            most[0] = max(most[0], alive[0])

    def lost(self, exc):
        end(self, exc)
        alive[0] -= self._server_side
    monkeypatch.setattr(sslproto.SSLProtocol, "__init__", made)
    monkeypatch.setattr(sslproto.SSLProtocol, "connection_lost", lost)

    def t(rig, port, on_loop):
        gate, held = rig.core.gate, []
        with kept_busy(on_loop):
            for i in range(600):
                s = dial_from(port, HOSTS[0], f"127.0.{1 + i // 200}.{20 + i % 200}")
                s.sendall(b"\x16\x03\x01\x00")
                held.append(s)
        assert until(lambda: on_loop(lambda: gate.dropped) >= 600 - C.HANDSHAKES_MAX)
        assert until(lambda: alive[0] <= C.HANDSHAKES_MAX and not on_loop(lambda: len(gate.ending)))
        assert most[0] <= C.HANDSHAKES_MAX + C.ENDING_MAX + 1, f"{most[0]} TLS layers at once"
        assert on_loop(lambda: len(gate.entries)) <= C.HANDSHAKES_MAX
        assert ask(port, "127.0.0.5") == 200
        for s in held:
            s.close()
    with_two_addresses(t)


def test_s1ar401_nothing_is_built_for_a_connection_that_has_gone(monkeypatch):
    built = []
    make = sslproto.SSLProtocol.__init__

    def made(self, *a, **k):
        make(self, *a, **k)
        built.append(self._server_side)
    monkeypatch.setattr(sslproto.SSLProtocol, "__init__", made)

    def t(rig, port, on_loop):
        with kept_busy(on_loop):
            for i in range(60):
                hang_up(dial_from(port, HOSTS[0], f"127.0.0.{20 + i}"), reset=i % 2)
        assert ask(port, "127.0.0.5") == 200
        assert built == [True] and on_loop(lambda: rig.core.gate.dropped) == 0          # the last visitor's alone
    with_two_addresses(t)


@pytest.mark.parametrize("how", ["reset", "junk", "cut"])
def test_s1ar401_a_handshake_that_fails_leaves_nothing_behind(how):
    """With the garbage collector switched off: no TLS layer and no transport of asyncio stays."""
    def t(rig, port, on_loop):
        def left():
            return sum(type(o) in (sslproto.SSLProtocol, selector_events._SelectorSocketTransport) for o in gc.get_objects())

        def visit(i):
            s = dial_from(port, HOSTS[0], f"127.0.0.{20 + i % 8}")
            s.sendall(b"GET / HTTP/1.1\r\n\r\n" if how == "junk" else first_message())
            s.recv(1)
            hang_up(s, reset=how == "reset")
        visit(0)
        assert until(lambda: on_loop(lambda: not rig.core.gate.entries))
        time.sleep(0.1)
        on_loop(gc.collect)
        gc.disable()
        try:
            before = on_loop(left)
            for i in range(20):
                visit(i)
            assert until(lambda: on_loop(lambda: not rig.core.gate.entries and not rig.core.gate.ending))
            time.sleep(0.1)
            assert on_loop(left) == before
        finally:
            gc.enable()
    with_two_addresses(t)


def test_s1ar401_the_server_tells_the_gate_when_a_handshake_is_done():
    def t(rig, port, on_loop):
        shaken = lambda: on_loop(lambda: [e.shaken for e in rig.core.gate.entries.values()])
        half = dial_from(port, HOSTS[0], "127.0.0.20")
        assert until(lambda: shaken() == [False])
        whole = client_ctx().wrap_socket(dial_from(port, HOSTS[1], "127.0.0.21"), server_hostname="risha.local")
        assert until(lambda: shaken() == [False, True])
        rig.clock.advance(C.HANDSHAKE_S)
        on_loop(rig.core.gate.tick)
        assert until(lambda: shaken() == [True])                    # the unfinished one is ended, the other stays
        half.settimeout(5)
        assert half.recv(10) == b""
        half.close()
        whole.close()
    with_two_addresses(t)


# ---- the gate's rules
def test_s1ar401_a_cap_on_unfinished_handshakes():
    clock = FakeClock()
    gate = G.ConnectionGate(clock)
    done = [comes(gate, i) for i in range(20)]
    for s in done:
        gate.handshaken(*s.ends)
    came = []
    for i in range(C.HANDSHAKES_MAX + 5):
        clock.advance(0.01)
        came.append(comes(gate, 100 + i))
    assert all(s.ok for s in came) and [s.down for s in came] == [True] * 5 + [False] * C.HANDSHAKES_MAX
    assert not any(s.down for s in done)                             # who is through does not pay for it
    assert list(gate.ending) == came[:5]
    gate.closed(came[0])
    gate.handshaken(*came[1].ends)                                   # done at the last moment: it may take longer to end
    assert list(gate.ending) == came[2:5]


def test_s1ar401_an_address_that_holds_many_goes_first():
    clock = FakeClock()
    gate = G.ConnectionGate(clock)
    few = [comes(gate, i) for i in range(C.HANDSHAKES_MAX - 7)]
    clock.advance(1)
    many = [comes(gate, 200 + i, peer="192.168.1.66") for i in range(7)]
    clock.advance(1)
    comes(gate, 300)
    assert many[0].down and not any(s.down for s in few + many[1:])
    comes(gate, 301)
    assert few[0].down and not any(s.down for s in few[1:] + many[1:])      # 6 are a browser's own: the oldest goes


def test_s1ar401_no_more_are_accepted_while_many_are_ending():
    gate = G.ConnectionGate(FakeClock())
    listener = gate.listen("127.0.0.1", 0)
    listener.listen(8)
    try:
        with socket.create_connection(listener.getsockname()):
            time.sleep(0.05)
            gone = [Sock() for _ in range(C.ENDING_MAX)]
            gate.ending.update(dict.fromkeys(gone))
            with pytest.raises(BlockingIOError):
                listener.accept()
            gate.closed(gone[0])
            conn, _ = listener.accept()                              # it waited in the system's queue
            conn.close()
    finally:
        listener.close()


def test_s1ar401_raised_memory_slows_the_newcomers():
    clock = FakeClock()
    m = Memory(clock, now=C.MEMORY_RAISED)
    gates = [G.ConnectionGate(clock, memory=m.guard, per_peer=1000) for _ in range(2)]
    for _ in range(3):
        n = sum(comes(gates[i % 2], i).ok for i in range(C.RAISED_ACCEPTS_S + 40))
        assert n == C.RAISED_ACCEPTS_S
        clock.advance(1)
    m.now = C.MEMORY_RAISED - 1
    assert all(comes(gates[0], i).ok for i in range(C.RAISED_ACCEPTS_S + 40))


def test_s1ar401_memory_is_given_back_by_the_number_of_connections_too():
    """The clock stands still: 3 times GIVE_BACK_ACCEPTS connections come within one moment."""
    m = Memory(FakeClock(), now=C.MEMORY_GIVE_BACK)
    gate = G.ConnectionGate(m.guard.clock, memory=m.guard)
    listener = gate.listen("127.0.0.1", 0)
    listener.listen(8)
    try:
        def visits(n):
            for _ in range(n):
                socket.create_connection(listener.getsockname()).close()
                try:
                    listener.accept()[0].close()
                except ConnectionAbortedError:
                    pass
        visits(3 * C.GIVE_BACK_ACCEPTS)
        assert m.freed == 3
        m.now = C.MEMORY_GIVE_BACK - 1
        visits(C.GIVE_BACK_ACCEPTS)
        assert m.freed == 3                                          # collecting takes time: not while memory is low
    finally:
        listener.close()


def test_s1ar401_the_steps_of_the_guard_are_in_order():
    assert 60 * MB <= C.MEMORY_GIVE_BACK < C.MEMORY_RAISED < C.MEMORY_FULL <= 84 * MB
    assert C.HANDSHAKES_MAX + C.ENDING_MAX < C.CONNECTIONS_MAX and C.HANDSHAKE_S < C.CONN_IDLE_S
