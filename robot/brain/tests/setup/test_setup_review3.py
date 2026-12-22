"""Round 7, stage S1 part A, fix round 3: the tests of the second re-check's findings of 2026-12-22 (CHECK-SETUP-7.md,
"Re-check 2 of stage S1, part A", S1A-R201 to S1A-R206), each with the re-checker's attack where it can."""
import asyncio
import json
import logging
import socket
import time

import pytest

from risha_setup import audit as A
from risha_setup import config as C
from risha_setup import gate as G
from risha_setup import server as srv
from risha_setup.audit import SetupAudit
from risha_setup.clock import FakeClock
from risha_setup.phones import name_problem
from setup_rig import Phone, Rig, pair_first, run, unlock
from test_setup_review2 import DAY, ask, client_ctx, hung_up, scenario, wrong_codes
from test_setup_server import free_port

HOSTS = ("127.0.0.1", "127.0.0.2")


class Sock:
    """A connection as the gate sees it."""
    gate = None
    down = False

    def shutdown(self, how):
        self.down = True


def with_two_addresses(fn):
    """The product's own listeners (server.servers) on two addresses of the robot, TLS, with a FakeClock."""
    async def go():
        rig = Rig()
        port = rig.cfg.https_port = free_port()
        servers = srv.servers(rig.core, https_port=port, http_port=0, hosts=list(HOSTS))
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
            return await asyncio.to_thread(fn, rig, port, on_loop)
        finally:
            for s in servers:
                s.should_exit = True
            await asyncio.wait_for(asyncio.gather(*tasks), 20)
            rig.cleanup()
    return run(go())


def dial_from(port, dst, src, sport=0, rcvbuf=None):
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    if rcvbuf:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, rcvbuf)
    s.settimeout(5)
    s.bind((src, sport))
    s.connect((dst, port))
    return s


def until(check, seconds=8.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if check():
            return True
        time.sleep(0.05)
    return False


# ---------------------------------------------------------------------------------------------------- S1A-R201
def test_s1ar201_one_device_on_two_addresses_of_the_robot_is_counted_once_for_each_connection():
    """v_twohosts.py: a silent connection to one address, then one from the SAME source port to the other. Every one of
    them counts: 12 in all, the owner and new visitors are answered on both addresses, and the silent ones go."""
    def t(rig, port, on_loop):
        held, pairs = [], 0
        for _ in range(30):
            a = dial_from(port, HOSTS[0], "127.0.0.66")
            held.append(a)
            try:
                held.append(dial_from(port, HOSTS[1], "127.0.0.66", a.getsockname()[1]))
                pairs += 1
            except OSError:
                pass
        assert pairs >= 20                                         # the attack was really made
        assert until(lambda: sum(not hung_up(s, 0.01) for s in held) <= C.CONN_PER_PEER)
        assert sum(not hung_up(s, 0.01) for s in held) == C.CONN_PER_PEER
        assert on_loop(lambda: len(rig.core.gate.entries)) == C.CONN_PER_PEER
        assert [ask(port, "127.0.0.5") for _ in range(10)] == [200] * 10
        on_loop(lambda: rig.clock.advance(C.CONN_IDLE_S) or rig.core.tick())
        assert until(lambda: all(hung_up(s, 0.01) for s in held)), "a silent connection was never closed"
        assert on_loop(lambda: len(rig.core.gate.entries)) == 0
        for s in held:
            s.close()
    with_two_addresses(t)


def test_s1ar201_a_request_finds_its_own_connection_by_both_ends():
    clock = FakeClock()
    g = G.ConnectionGate(clock)
    a, b, client = Sock(), Sock(), ("fd00::5", 5000)
    assert g.admit(a, client, ("fd00::1", 443, 0, 0)) and g.admit(b, client, ("fd00::2", 443, 0, 0))
    assert len(g.entries) == 2
    g.begin(client, ("fd00::1", 443))
    g.trust(client, ("fd00::1", 443))
    assert [(e.active, e.trusted) for e in g.entries.values()] == [(1, True), (0, False)]
    clock.advance(C.CONN_IDLE_S)
    g.tick()
    assert b.down and not a.down                                   # a is answering, b only silent
    g.closed(b)
    assert [e.conn for e in g.entries.values()] == [a]             # the end of b forgets nothing of a
    g.end(client, ("fd00::1", 443))
    clock.advance(C.CONN_IDLE_S)
    g.tick()
    assert a.down and not g.entries


def test_s1ar201_a_real_request_marks_the_connection_it_came_on():
    """The ends uvicorn puts in the request are the ends the gate knows (over TLS, on both addresses)."""
    def t(rig, port, on_loop):
        for host in HOSTS:
            s = client_ctx().wrap_socket(dial_from(port, host, "127.0.0.7"), server_hostname="risha.local")
            on_loop(lambda: rig.clock.advance(5))
            s.sendall(f"GET /api/facts HTTP/1.1\r\nHost: risha.local:{port}\r\n\r\n".encode())
            assert s.recv(100).startswith(b"HTTP/1.1 200")
            assert until(lambda: on_loop(lambda: [e.since for e in rig.core.gate.entries.values()
                                                  if e.server == (host, port)]) == [rig.clock.mono()])
            s.close()
            assert until(lambda: on_loop(lambda: len(rig.core.gate.entries)) == 0)
    with_two_addresses(t)


def test_s1ar201_the_log_of_asyncio_is_limited_too(caplog):
    """fd_log_sample.txt: with every file number in use asyncio wrote 102 MB in a minute, each line with a socket."""
    clock = FakeClock()
    G.limit_logs(clock)
    try:
        log = logging.getLogger("asyncio")
        for i in range(500):
            log.error("socket.accept() out of system resource\nsocket: <asyncio.TransportSocket fd=%d>" % i)
        assert len(caplog.records) == C.LOG_LINES_MIN
        clock.advance(61)
        log.error("socket.accept() out of system resource\nsocket: x")
        assert "495 more like this" in caplog.records[-1].getMessage()
    finally:
        for n in ("uvicorn.error", "risha_setup.checks", "asyncio"):
            for f in [f for f in logging.getLogger(n).filters if isinstance(f, G.LogLimit)]:
                logging.getLogger(n).removeFilter(f)


# ---------------------------------------------------------------------------------------------------- S1A-R202
def post_scope(peer, path="/api/pair/start"):
    return {"type": "http", "method": "POST", "path": path, "query_string": b"",
            "headers": [(b"host", b"risha.local"), (b"origin", b"https://risha.local"),
                        (b"content-type", b"application/json"), (b"content-length", b"10")], "client": (peer, 1)}


def test_s1ar202_bodies_that_never_come_keep_no_new_visitor_out(monkeypatch):
    """v_slowbody.py: 24 POSTs from 6 addresses whose body never comes. A new phone gets its page and its pairing."""
    monkeypatch.setattr(C, "BODY_S", 0.6)

    async def t(rig):
        async def receive():
            await asyncio.sleep(3600)

        async def one(i):
            out = []

            async def send(m):
                out.append(m.get("status"))
            await rig.app(post_scope("192.168.9.%d" % (i % 6 + 1)), receive, send)
            return out[0]
        tasks = [asyncio.create_task(one(i)) for i in range(24)]
        await asyncio.sleep(0.1)
        assert rig.core.inflight_total == 0 and not any(x.done() for x in tasks)
        new = Phone(rig, "192.168.1.40")
        assert (await new.get("/")).status == 200
        assert (await new.post("/api/pair/start")).status == 200
        assert await asyncio.wait_for(asyncio.gather(*tasks), 5) == [408] * 24
        assert rig.core.inflight_total == 0 and not rig.core.inflight
    scenario(t)


def test_s1ar202_a_post_whose_body_is_there_still_takes_its_slot():
    async def t(rig):
        rig.core.inflight["192.168.1.9"] = C.INFLIGHT_PER_PEER
        rig.core.inflight_total = C.INFLIGHT_PER_PEER
        r = await Phone(rig, "192.168.1.9").post("/api/pair/start")
        assert (r.status, r.json["why"], r.header("retry-after")) == (503, "slots_peer", "5")
        rig.core.inflight.clear()
        rig.core.inflight_total = C.SLOTS - C.SLOTS_KEPT_FOR_SESSIONS
        r = await Phone(rig, "192.168.1.9").post("/api/pair/start")
        assert (r.status, r.json["why"]) == (503, "slots")
        assert rig.core.inflight_total == C.SLOTS - C.SLOTS_KEPT_FOR_SESSIONS       # a refusal gives back nothing
    scenario(t)


def test_s1ar202_an_answer_that_is_never_read_ends(monkeypatch):
    """In process: the server waits for the reader without an end; the program does not."""
    monkeypatch.setattr(C, "ANSWER_S", 0.2)

    async def t(rig):
        gate = rig.core.gate = G.ConnectionGate(rig.clock)
        conn, client, server = Sock(), ("192.168.1.66", 50000), ("192.168.1.50", 443)
        gate.admit(conn, client, server)

        async def send(m):
            await asyncio.sleep(3600)
        for path in ("/static/app.js", "/nothing"):                 # an answer, and a refusal
            scope = {"type": "http", "method": "GET", "path": path, "query_string": b"", "client": client,
                     "server": server, "headers": [(b"host", b"risha.local")]}
            t0 = time.monotonic()
            await asyncio.wait_for(rig.app(scope, None, send), 3)
            assert time.monotonic() - t0 < 1.0
        assert conn.down and not gate.entries and rig.core.inflight_total == 0
        lines = [l for l in rig.core.audit.lines("general") if l.get("check") == "answer_unread"]
        assert [l["peer"] for l in lines] == ["192.168.1.66"] * 2
    scenario(t)


def test_s1ar202_unread_answers_give_their_slots_back_over_the_wire(monkeypatch):
    """v_noread.py on one address: the page's script asked for again and again and never read."""
    monkeypatch.setattr(C, "ANSWER_S", 1.0)

    def t(rig, port, on_loop):
        held = []
        rq = f"GET /static/app.js HTTP/1.1\r\nHost: risha.local:{port}\r\n\r\n".encode() * 200
        for _ in range(4):
            s = client_ctx().wrap_socket(dial_from(port, HOSTS[0], "127.0.0.66", rcvbuf=2048),
                                         server_hostname="risha.local")
            s.settimeout(0.3)
            held.append(s)
            try:
                for _ in range(100):
                    s.sendall(rq)
            except OSError:
                pass
        # the fake clock stands still, so the gate's own 10 s cannot be what ends them
        assert until(lambda: on_loop(lambda: len(rig.core.gate.entries)) == 0)
        assert until(lambda: on_loop(lambda: rig.core.inflight_total) == 0)
        assert on_loop(lambda: rig.core.audit.roll(force=True)) is not None
        assert "answer_unread" in json.dumps(rig.core.audit.lines("general"))
        assert ask(port, "127.0.0.200", "/") == 200
        for s in held:
            s.close()
    with_two_addresses(t)


# ---------------------------------------------------------------------------------------------------- S1A-R203
YUSUF, LAYLA, PHONE = "\u064a\u0648\u0633\u0641", "\u0644\u064a\u0644\u0649", "\u0647\u0627\u062a\u0641"


@pytest.mark.parametrize("paired,name", [
    (YUSUF, "\u06cc\u0648\u0633\u0641"), (LAYLA, "\u0644\u06cc\u0644\u0649"), (LAYLA, "\u0644\u06cc\u0644\u06cc"),
    ("\u0639\u0644\u064a", "\u0639\u0644\u06cc\u0640"), ("\u0639\u0644\u0649", "\u0639\u0644\u06cc"),
    ("\u0639\u0644\u0649 2", "\u0639\u0644\u06cc 2"),
    (PHONE + " \u0661", PHONE + " \u06f1"), (PHONE + " \u0662", PHONE + " \u06f2"), (PHONE + " 5", PHONE + " \u06f5"),
    ("Phone 2", "Phone \u0968"), ("\u0647\u062f\u0649", "\u06be\u062f\u0649"),
    ("Owner", "\u05e1wner"), ("Owner", "\u0d20wner"), ("Owner", "\u101dwner"), ("Owner", "\u0665wner"),
    ("Owner", "\u06f5wner"), ("Owner", "\u0966wner"), ("Owner", "\u0c66wner"), ("Owner", "\u0647wner"),
    ("OWNER", "\ua4f3\ua4ea\ua4e0\ua4f0\ua4e3"), ("Sami", "Sami\u0307"),
    ("Sara's iPhone", "Sara\u2019s iPhone"), ("Sara's iPhone", "Sara\u02bcs iPhone"),
    ("Sara\u2019s iPhone", "Sara\u2018s iPhone"), ("Sara-2", "Sara\u20102")])
def test_s1ar203_a_name_drawn_like_a_paired_one_is_refused(paired, name):
    assert name_problem(name, [paired]) == "name_taken", ascii(name)
    assert name_problem(paired, [name]) == "name_taken", ascii(name)          # and the other way round


@pytest.mark.parametrize("name", [
    PHONE + " \u0633\u0627\u0631\u0629", "\u0622\u064a\u0641\u0648\u0646 Omar", "Omar's iPhone 15", "Omar\u2019s " + PHONE,
    PHONE + " \u0623\u062d\u0645\u062f 2", "\u0645\u064e\u0631\u0652\u064a\u064e\u0645", YUSUF, LAYLA,
    "\u06cc\u0648\u0633\u0641", "iPhone \u0661\u0665", "iPhone \u06f1\u06f5", PHONE + " \u0665",
    "Samsung Galaxy (\u0645\u062d\u0645\u062f)", "\u0641\u0627\u0637\u0645\u0629 \u2013 Samsung S24+",
    "\u05d3\u05d5\u05d3 phone", "\u05e1\u05de\u05d9\u05e8", "\u5c0f\u660e iPhone", "Zo\u00eb", "M\u00fcller"])
def test_s1ar203_honest_names_are_still_taken(name):
    assert name_problem(name, ["Owner", "Ali", "Sara's iPhone", PHONE + " 1"]) is None, ascii(name)


@pytest.mark.parametrize("one,two", [
    ("\u0639\u0644\u064a", "\u0639\u0644\u0649"), ("\u0633\u0627\u0631\u0629", "\u0633\u0627\u0631\u0647"),
    (PHONE + " \u0661", PHONE + " \u0662"), (PHONE + " \u0660", PHONE + " \u0665"), ("Phone 10", "Phone 11"),
    ("Phone 1", PHONE + " 1"), ("iPhone \u0661\u0665", "iPhone \u0661\u0666"), (YUSUF, "\u064a\u0648\u0646\u0633")])
def test_s1ar203_two_honest_names_stay_two(one, two):
    assert name_problem(two, [one]) is None and name_problem(one, [two]) is None


# ---------------------------------------------------------------------------------------------------- S1A-R204
def pairing(rig):
    return [l["kind"] for l in rig.core.audit.lines("pairing")]


@pytest.mark.parametrize("for_good", [False, True])
def test_s1ar204_a_wrong_wall_clock_erases_no_pairing_line(for_good):
    """core2.py C1: 5 wrong codes and a lockout, then the wall clock 31 days ahead when the day is up, for 40 s or
    for good: nothing goes, on that day or the next ones, and the audit says that the tidy was skipped."""
    async def t(rig):
        owner = await pair_first(rig, "Owner")
        await wrong_codes(rig, owner)
        before = pairing(rig)
        assert before.count("pair_code_wrong") == 5 and "pair_lockout" in before
        rig.clock.advance(DAY - 30)
        rig.core.tick()
        rig.clock.set_wall(rig.clock.wall() + 31 * DAY)
        for _ in range(40):
            rig.clock.advance(1)
            rig.core.tick()
        assert pairing(rig)[:len(before)] == before
        skipped = [l for l in rig.core.audit.lines("general") if l["kind"] == "tidy_skipped"]
        assert len(skipped) == 1 and skipped[0]["size_s"] == 31 * DAY and skipped[0]["direction"] == "forward"
        if not for_good:
            rig.clock.set_wall(rig.clock.wall() - 31 * DAY)
        for _ in range(5):
            rig.clock.advance(DAY)
            rig.core.tick()
        assert pairing(rig)[:len(before)] == before
        assert (await owner.get("/api/activity")).status == 200
    scenario(t)


def test_s1ar204_the_days_are_still_kept_to_after_a_jump(tmp_path):
    """A clock put right (forward or back) skips one tidy; the lines then still go after their days."""
    for jump in (10 * 3600, -10 * 3600, 31 * DAY):
        clock = FakeClock()
        a = SetupAudit(tmp_path / ("%d.jsonl" % jump), clock)
        a.record("pair_lockout", peer="192.168.1.66", seconds=900)
        clock.advance(60)
        clock.set_wall(clock.wall() + jump)
        days, tidies = 0, []
        while any(l["kind"] == "pair_lockout" for l in a.lines("pairing")):
            clock.advance(DAY)
            tidies.append(a.tidy_if_due())
            days += 1
            assert days < 40
        assert days in (30, 31, 32), (jump, days)
        assert sum(l["kind"] == "tidy_skipped" for l in a.lines("general")) <= 1 and tidies[0] == 0


def test_s1ar204_a_small_change_of_the_clock_skips_nothing(tmp_path):
    clock = FakeClock()
    a = SetupAudit(tmp_path / "audit.jsonl", clock)
    a.record("pair_lockout", peer="192.168.1.66", seconds=900)
    for _ in range(32):
        clock.advance(DAY)
        clock.set_wall(clock.wall() - 5)                           # network time corrects a few seconds a day
        a.tidy_if_due()
    assert not a.lines()


# ---------------------------------------------------------------------------------------------------- S1A-R205
def test_s1ar205_a_new_connection_goes_after_the_older_silent_ones():
    """A browser opens 4 connections at once and holds the most; the older silent ones make room before them. When
    every one is new, the old rule holds: the address with the most gives way (the written limit in design 1.7)."""
    clock = FakeClock()
    g = G.ConnectionGate(clock, most=20)
    for i in range(16):
        assert g.admit(Sock(), ("10.0.1.%d" % i, 1))
    clock.advance(C.CONN_NEW_S)
    own = [Sock() for _ in range(4)]
    for i, s in enumerate(own):
        assert g.admit(s, ("10.0.0.2", 100 + i))
    for i in range(16):
        assert g.admit(Sock(), ("10.0.2.%d" % i, 1))
    assert not any(s.down for s in own) and len(g.entries) == 20
    assert g.admit(Sock(), ("10.0.3.1", 1))
    assert [s.down for s in own] == [True, False, False, False]


# ---------------------------------------------------------------------------------------------------- S1A-R206
def test_s1ar206_a_request_in_progress_is_never_closed_as_idle():
    """The page's long poll takes 25 s; the gate's 10 s are for connections with no request in progress."""
    async def t(rig):
        owner = await pair_first(rig, "Owner")
        rig.cfg.wait_s = 0.4
        gate = rig.core.gate = G.ConnectionGate(rig.clock)
        conn = Sock()
        gate.admit(conn, ("192.168.1.20", 50000), ("192.168.1.50", 443))
        poll = asyncio.create_task(owner.get("/api/wait", query="since=%d" % rig.core.change_seq))
        await asyncio.sleep(0.1)
        for _ in range(int(C.WAIT_S)):
            rig.clock.advance(1)
            gate.tick()
        assert not poll.done() and not conn.down
        assert (await poll).status == 200
        for _ in range(int(C.CONN_IDLE_S)):
            assert not conn.down
            rig.clock.advance(1)
            gate.tick()
        assert conn.down                                            # and 10 s after its end it is
    scenario(t)


def test_s1ar206_a_slot_is_given_back_once():
    """A code's answer gives its slot back early; the end of the request must not give back someone else's."""
    async def t(rig):
        owner = await pair_first(rig, "Owner")
        rig.cfg.wait_s = 1.5
        g = Phone(rig, "192.168.1.66")
        g.token = (await g.post("/api/pair/start")).json["token"]
        polls = [asyncio.create_task(owner.get("/api/wait", query="since=%d" % rig.core.change_seq, peer=p))
                 for p in ("192.168.1.20", "192.168.1.20", "192.168.1.66")]
        await asyncio.sleep(0.1)
        assert rig.core.inflight_total == 3
        assert (await g.post("/api/pair/code", {"code": "000000", "name": "G", "fingerprint_checked": True})).status == 200
        assert not any(p.done() for p in polls)
        assert rig.core.inflight_total == 3 and rig.core.inflight == {"192.168.1.20": 2, "192.168.1.66": 1}
        await asyncio.gather(*polls)
        assert rig.core.inflight_total == 0 and not rig.core.inflight
    scenario(t)


def test_s1ar206_three_old_copies_of_the_pairing_record_are_kept(tmp_path, monkeypatch):
    assert A.PAIRING_KEEP == 3
    monkeypatch.setattr(A, "PAIRING_MAX_BYTES", 2000)
    a = SetupAudit(tmp_path / "audit.jsonl", FakeClock())
    n = 0
    while not a.pairing_path.with_name("audit_pairing.jsonl.3").exists():
        a.record("unlock", phone="p_%08x" % n)
        n += 1
        assert n < 1000
    assert [l["phone"] for l in a.lines("pairing")] == ["p_%08x" % i for i in range(n)]       # not one is lost


def test_s1ar206_the_name_of_a_phone_that_is_still_waiting_is_taken():
    async def t(rig):
        owner = await pair_first(rig, "Owner")
        rig.core.phones.add_pending("Sara", "crown", "a_00000001")
        await unlock(owner)
        assert (await owner.post("/api/phones/pair-new")).status == 200
        g = Phone(rig, "192.168.1.66")
        g.token = (await g.post("/api/pair/start")).json["token"]
        await rig.hold(3.0)
        code = rig.code()
        r = await g.post("/api/pair/code", {"code": code, "name": "sara", "fingerprint_checked": True})
        assert (r.status, r.json["why"]) == (400, "name_taken")
        r = await g.post("/api/pair/code", {"code": code, "name": "Mona", "fingerprint_checked": True})
        assert r.json["state"] == "wait_approval"
    scenario(t)
