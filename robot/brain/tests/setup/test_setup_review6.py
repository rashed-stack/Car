"""Round 7, stage S1 part A, fix round 6: the tests of the fifth re-check's findings of 2026-12-22 (its part 1: S1A-R501,
what the system's kernel holds for the connections, and S1A-R503; S1A-R502 and R505 are in test_setup_review4.py)."""
import asyncio
import contextlib
import ctypes
import gc
import os
import socket
import struct
import subprocess
import sys
import time
from asyncio import selector_events
from pathlib import Path

import pytest

from risha_setup import config as C
from risha_setup import gate as G
from risha_setup import routes
from risha_setup import server as srv
from risha_setup.clock import SystemClock
from setup_rig import Rig, run
from test_setup_review2 import ask, client_ctx
from test_setup_review3 import dial_from, until
from test_setup_review4 import MB, page
from test_setup_review5 import kept_busy
from test_setup_server import free_port

SO_MEMINFO = 55                      # what the kernel holds for one connection (linux/sock_diag.h)
WAITING = {"04", "09", "0B"}         # /proc/net/tcp: closed by the program, the last bytes not confirmed


def with_both_ports(fn):
    """The product's own listeners for the page and for port 80, with a FakeClock (nothing ticks by itself)."""
    async def go():
        rig = Rig()
        port, plain = free_port(), free_port()
        rig.cfg.https_port, rig.cfg.http_port = port, plain
        servers = srv.servers(rig.core, https_port=port, http_port=plain, hosts=["127.0.0.1"])
        assert len(servers) == 2
        loop = asyncio.get_running_loop()

        async def do(f):
            return f()

        def on_loop(f):
            return asyncio.run_coroutine_threadsafe(do(f), loop).result(10)
        tasks = [asyncio.create_task(s.serve()) for s in servers]
        for _ in range(200):
            if all(s.started for s in servers):
                break
            await asyncio.sleep(0.02)
        try:
            return await asyncio.to_thread(fn, rig, port, plain, on_loop)
        finally:
            for s in servers:
                s.should_exit = True
            await asyncio.wait_for(asyncio.gather(*tasks), 20)
            assert not any(g.lingering for g in rig.core.gates)      # none is forgotten at the end
            rig.cleanup()
    return run(go())


def held_by_kernel(conn) -> int:
    """Bytes the kernel counts for this connection: received, waiting to be sent, and set aside for it."""
    m = struct.unpack("9I", conn.getsockopt(socket.SOL_SOCKET, SO_MEMINFO, 36))
    return m[0] + m[4] + m[5]        # rmem_alloc, fwd_alloc, wmem_queued


def tls(s):
    return client_ctx().wrap_socket(s, server_hostname="risha.local")


def redirected(plain):
    return f"GET / HTTP/1.1\r\nHost: risha.local:{plain}\r\n\r\n".encode()


def fill(s, data):
    s.settimeout(0.3)
    with contextlib.suppress(OSError):
        for _ in range(4 * MB // len(data)):
            s.sendall(data)


def transports(gate) -> list:
    """asyncio's own transports, below the TLS layer, of the connections this gate holds."""
    return [o for o in gc.get_objects() if type(o) is selector_events._SelectorSocketTransport and o._sock in gate.entries]


def fall_silent(s) -> None:
    """From now on this visitor's computer answers nothing at all, not even that something has arrived."""
    drop = struct.pack("HBBI", 0x06, 0, 0, 0)                        # a filter that lets no packet through
    buf = ctypes.create_string_buffer(drop)
    s.setsockopt(socket.SOL_SOCKET, 26, struct.pack("HL", 1, ctypes.addressof(buf)))        # SO_ATTACH_FILTER


def left_to_kernel(port) -> int:
    """Connections of this port that are closed and whose last bytes nobody has confirmed."""
    want = f"0100007F:{port:04X}"                    # the robot's end; a visitor's own port can have the same number
    with open("/proc/net/tcp") as f:
        return sum(1 for l in f.read().splitlines()[1:] if l.split()[1] == want and l.split()[3] in WAITING)


# ---------------------------------------------------------------------------------------------------- S1A-R501
def test_s1ar501_the_kernel_holds_little_for_a_connection_whatever_is_not_read():
    """12 visitors of each port ask for answers they do not read and send on and on: both buffers of each are full."""
    def t(rig, port, plain, on_loop):
        held = []
        for i in range(12):
            s = tls(dial_from(port, "127.0.0.1", f"127.0.0.{20 + i}"))
            s.settimeout(0.3)
            with contextlib.suppress(OSError):
                s.sendall(page(port) * 60)
            fill(s, b"x" * 65536)
            p = dial_from(plain, "127.0.0.1", f"127.0.0.{20 + i}")
            fill(p, redirected(plain) * 500)
            held += [s, p]
        for gate in rig.core.gates:
            conns = on_loop(lambda: list(gate.entries))
            assert len(conns) == 12
            for c in conns:
                assert c.getsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF) == 2 * C.CONN_SNDBUF
                assert c.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF) == 2 * C.CONN_RCVBUF
            most = on_loop(lambda: max(held_by_kernel(c) for c in conns))
            assert 16 * 1024 < most < KERNEL_MOST, most              # full, and still little
        kept = on_loop(lambda: [tr.get_write_buffer_size() for tr in transports(rig.core.gate)])
        assert len(kept) == 12 and max(kept) < 32 * 1024, kept       # the program does not keep instead what the kernel
                                                                     # no longer takes (64 kB more, before)
        for s in held:
            s.close()
    with_both_ports(t)


# what one connection may take, both buffers and the kernel's own rounding (it takes a packet that is under way too)
KERNEL_MOST = 2 * (2 * C.CONN_SNDBUF + 2 * C.CONN_RCVBUF)


def test_s1ar501_the_sizes():
    assert (C.CONN_SNDBUF, C.CONN_RCVBUF, C.LISTEN_BACKLOG, C.LINGER_MAX, C.LINGER_S) == (16384, 8192, 128, 32, 10.0)
    # every place of both ports, those that end or linger too, each with full buffers, beside a program that is full
    places = 2 * (C.CONNECTIONS_MAX + C.ENDING_MAX + C.LINGER_MAX)
    assert places * (2 * C.CONN_SNDBUF + 2 * C.CONN_RCVBUF) + C.MEMORY_FULL < 110 * MB


def test_s1ar501_the_largest_file_of_the_page_fits_and_arrives_whole():
    """The honest phone does not pay: the whole answer fits into the kernel's buffer, so nothing waits in the program for
    a round trip; and a phone that takes 20 kB a second through a small buffer gets every byte."""
    rel = max(routes.STATIC.values(), key=lambda v: (routes.HERE / v[0]).stat().st_size)[0]
    path = next(p for p, v in routes.STATIC.items() if v[0] == rel)
    data = (routes.HERE / rel).read_bytes()

    def t(rig, port, plain, on_loop):
        def asked(rcvbuf):
            s = tls(dial_from(port, "127.0.0.1", "127.0.0.20", rcvbuf=rcvbuf))
            s.sendall(f"GET {path} HTTP/1.1\r\nHost: risha.local:{port}\r\n\r\n".encode())
            time.sleep(0.3)
            return s
        s = asked(2048)
        assert on_loop(lambda: [tr.get_write_buffer_size() for tr in transports(rig.core.gate)]) == [0]
        got = b""
        s.settimeout(5)
        while len(got.partition(b"\r\n\r\n")[2]) < len(data):
            more = s.recv(1000)
            assert more
            got += more
            time.sleep(0.05)
        assert got.partition(b"\r\n\r\n")[2] == data
        s.close()
    with_both_ports(t)


@pytest.mark.parametrize("which", ["page", "port 80"])
def test_s1ar501_a_closed_connection_is_not_left_to_the_kernel(which):
    """60 visitors ask for one answer and then fall silent, and the program ends each connection. Before, the kernel went
    on offering each answer for a minute or more, however many there were."""
    def t(rig, port, plain, on_loop):
        gate, held = rig.core.gates[which == "port 80"], []
        at = plain if which == "port 80" else port
        answered, end = [0], gate.end

        def counted_end(*ends):
            end(*ends)
            answered[0] += 1
        gate.end = counted_end
        for i in range(60):
            s = dial_from(at, "127.0.0.1", f"127.0.0.{20 + i % 30}")
            if which == "page":
                s = tls(s)
            fall_silent(s)                                           # it can still send
            s.sendall(page(port) if which == "page" else
                      redirected(plain).replace(b"\r\n\r\n", b"\r\nConnection: close\r\n\r\n"))
            held.append(s)
        if which == "page":                                          # port 80 closes them itself
            assert until(lambda: answered[0] == 60)
            time.sleep(0.2)
            rig.clock.advance(C.CONN_IDLE_S)
            on_loop(gate.tick)
        assert until(lambda: on_loop(lambda: not gate.entries))
        time.sleep(0.2)
        assert on_loop(lambda: len(gate.lingering)) == C.LINGER_MAX
        assert left_to_kernel(at) <= C.LINGER_MAX
        rig.clock.advance(C.LINGER_S - 1)
        on_loop(gate.tick)
        still = on_loop(lambda: len(gate.lingering))                 # a few may have been reset by their visitor
        assert C.LINGER_MAX // 2 < still <= C.LINGER_MAX and left_to_kernel(at) == still
        assert ask(port, "127.0.0.5") == 200                         # somebody new is answered all the same
        rig.clock.advance(C.LINGER_S)
        on_loop(gate.tick)
        assert not on_loop(lambda: gate.lingering) and left_to_kernel(at) == 0
        for s in held:
            s.close()
    with_both_ports(t)


def test_s1ar501_nor_is_one_the_gate_refused():
    """One address opens 60 connections and falls silent: 12 are let in, and of the refused only so many wait."""
    def t(rig, port, plain, on_loop):
        gate, held = rig.core.gate, []
        with kept_busy(on_loop):
            for i in range(60):
                held.append(dial_from(port, "127.0.0.1", "127.0.0.20"))
                fall_silent(held[-1])
        assert until(lambda: on_loop(lambda: gate.refused) == 60 - C.CONN_PER_PEER)
        assert on_loop(lambda: len(gate.entries)) == C.CONN_PER_PEER
        assert 0 < on_loop(lambda: len(gate.lingering)) <= C.LINGER_MAX and left_to_kernel(port) <= C.LINGER_MAX
        rig.clock.advance(C.LINGER_S)
        on_loop(gate.tick)
        rig.clock.advance(C.LINGER_S)
        on_loop(gate.tick)
        assert until(lambda: on_loop(lambda: gate.tick() or not gate.entries) and left_to_kernel(port) <= C.CONN_PER_PEER)
        for s in held:
            s.close()
    with_both_ports(t)


def test_s1ar501_an_answer_that_was_not_read_goes_with_its_connection():
    """The connection is hung up on because its visitor does not read: the kernel does not keep the answers."""
    def t(rig, port, plain, on_loop):
        gate = rig.core.gate
        s = tls(dial_from(port, "127.0.0.1", "127.0.0.20", rcvbuf=2048))
        s.sendall(page(port) * 60)
        time.sleep(0.5)
        on_loop(lambda: gate.hang_up(s.getsockname(), s.getpeername()))
        assert until(lambda: on_loop(lambda: not gate.entries) and left_to_kernel(port) == 0, 3)
        assert not on_loop(lambda: gate.lingering)
        s.close()
    with_both_ports(t)


def test_s1ar501_the_last_answer_still_arrives():
    """A visitor so slow that its connection is ended as an idle one still gets the whole of the answer on its way."""
    def t(rig, port, plain, on_loop):
        gate = rig.core.gate
        s = tls(dial_from(port, "127.0.0.1", "127.0.0.20", rcvbuf=2048))
        s.sendall(page(port))
        time.sleep(0.3)
        rig.clock.advance(C.CONN_IDLE_S)
        on_loop(gate.tick)
        assert until(lambda: on_loop(lambda: len(gate.lingering)) == 1)
        got = b""
        while True:
            try:
                more = s.recv(2000)
            except OSError:
                break
            if not more:
                break
            got += more
            time.sleep(0.02)
        assert got.partition(b"\r\n\r\n")[2] == (routes.HERE / "static/app.js").read_bytes()
        s.close()
        assert until(lambda: on_loop(lambda: gate.tick() or not gate.lingering))
    with_both_ports(t)


def test_s1ar501_the_end_of_the_server_ends_the_waiting_ones():
    """with_both_ports looks at the end that none is forgotten."""
    def t(rig, port, plain, on_loop):
        s = dial_from(plain, "127.0.0.1", "127.0.0.20")
        fall_silent(s)
        s.sendall(redirected(plain).replace(b"\r\n\r\n", b"\r\nConnection: close\r\n\r\n"))
        assert until(lambda: on_loop(lambda: len(rig.core.gates[1].lingering)) == 1)
        s.close()
    with_both_ports(t)


def test_s1ar501_the_program_stops_although_a_visitor_reads_nothing(tmp_path):
    """The real program (--fake): before, uvicorn's own error page waited for the reader without an end, and the program
    ran on until the system killed it (400 requests did it; with the small buffers of this round 60)."""
    (tmp_path / "run").mkdir()
    port, plain = free_port(), free_port()
    root = str(Path(__file__).resolve().parents[2])
    p = subprocess.Popen([sys.executable, "-m", "risha_setup", "--fake", "--data-root", str(tmp_path / "data"), "--run-dir",
                          str(tmp_path / "run"), "--https-port", str(port), "--http-port", str(plain)], cwd=tmp_path,
                         env=dict(os.environ, PYTHONPATH=root), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        def up():
            with contextlib.suppress(OSError):
                return ask(port, "127.0.0.1") == 200
        assert until(up)
        held = []
        for _ in range(3):
            s = socket.socket()
            s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 2048)
            s.connect(("127.0.0.1", port))
            held.append(tls(s))
            fill(held[-1], page(port) * 60)
        p.terminate()
        assert p.wait(10) == 0                       # well before systemd's own 90 s
        for s in held:
            s.close()
    finally:
        p.kill()
        p.wait()


def test_s1ar501_few_wait_in_the_systems_queue():
    def t(rig, port, plain, on_loop):
        listeners = on_loop(lambda: [o for o in gc.get_objects() if type(o) is G._Listener and o.fileno() >= 0
                                     and o.gate in rig.core.gates])
        assert len(listeners) == 2
        for l in listeners:
            info = l.getsockopt(socket.IPPROTO_TCP, socket.TCP_INFO, 32)
            assert struct.unpack("I", info[28:32])[0] == C.LISTEN_BACKLOG       # of a listening socket: its queue's size
    with_both_ports(t)


def test_s1ar501_the_queue_is_the_longest_that_fits_100_mb():
    """The rule for the queue's length. What one waiting connection costs is measured here on the product's own listener:
    nobody accepts, and each visitor sends in small pieces, the dearest way, until the kernel takes no more."""
    gate = G.ConnectionGate(SystemClock())
    port = free_port()
    listener = gate.listen("127.0.0.1", port)
    listener.listen(C.LISTEN_BACKLOG)
    visitors = [dial_from(port, "127.0.0.1", f"127.0.0.{20 + i}") for i in range(20)]
    for _ in range(12):
        for s in visitors:
            s.setblocking(False)
            with contextlib.suppress(OSError):
                for _ in range(25):
                    s.send(b"a" * 100)
        time.sleep(0.02)
    held = [socket.socket(fileno=listener._accept()[0]) for _ in visitors]
    cost = max(held_by_kernel(s) for s in held)
    for s in visitors + held + [listener]:
        s.close()
    assert 12_000 < cost <= 20 * 1024                # design 1.7: 20 kB at most
    record = 2368 + 320                              # the kernel's own record of a connection

    def worst(length):                               # both queues full, beside the highest total measured (92.8 MB)
        return 92.8 * MB + 2 * length * (20 * 1024 + record)
    assert worst(C.LISTEN_BACKLOG) <= 100 * MB < worst(2 * C.LISTEN_BACKLOG)


# ---------------------------------------------------------------------------------------------------- S1A-R503
def test_s1ar503_the_numbers_of_the_gate():
    """Each one was measured (design 1.7): a change needs the measurements again."""
    assert (C.HANDSHAKES_MAX, C.ENDING_MAX, C.HANDSHAKE_S, C.BROWSER_CONNECTIONS) == (48, 32, 4.0, 6)
    assert (C.MEMORY_GIVE_BACK, C.GIVE_BACK_ACCEPTS) == (68 * MB, 500)
    assert (C.MEMORY_RAISED, C.RAISED_ACCEPTS_S) == (78 * MB, 100)
    assert (C.MEMORY_FULL, C.MEMORY_CONNECTIONS, C.MEMORY_CALM_S) == (84 * MB, 16, 10.0)
    assert (C.CONNECTIONS_MAX, C.CONN_PER_PEER, C.CONN_IDLE_S, C.CONN_BUFFER) == (128, 12, 10.0, 8192)


def test_s1ar503_port_80_tells_the_gate_that_a_connection_is_set_up():
    """There is no handshake there: a connection must not count as an unfinished one, nor be ended as one."""
    def t(rig, port, plain, on_loop):
        gate = rig.core.gates[1]
        s = dial_from(plain, "127.0.0.1", "127.0.0.20")
        assert until(lambda: on_loop(lambda: [e.shaken for e in gate.entries.values()]) == [True])
        rig.clock.advance(C.HANDSHAKE_S)
        on_loop(gate.tick)
        s.settimeout(5)
        s.sendall(redirected(plain))
        assert s.recv(100).startswith(b"HTTP/1.1 30")
        s.close()
    with_both_ports(t)
