"""Round 7, stage S1 part A, fix round 2: one test (or more) per finding of the re-check of 2026-12-22
(CHECK-SETUP-7.md, "Re-check 1 of stage S1, part A", S1A-R101 to S1A-R111), each using the re-checker's attack where
it can. S1A-R107 has no test: it is answered by a written limit (design 1.7)."""
import asyncio
import http.client
import json
import logging
import os
import shutil
import signal
import socket
import subprocess
import time
from pathlib import Path
from urllib.parse import quote

import pytest

from risha_setup import audit as A
from risha_setup import config as C
from risha_setup import gate as G
from risha_setup import linkproto as L
from risha_setup import server as srv
from risha_setup.audit import SetupAudit
from risha_setup.clock import FakeClock
from risha_setup.phones import name_problem
from setup_rig import Phone, Rig, asgi_call, pair_first, pair_later, run, unlock
from test_setup_server import client_ctx, free_port

HERE = Path(__file__).resolve().parent
PKG = HERE.parents[1] / "risha_setup"
DAY = 86400
# what an unpaired device can repeat at will; every other pairing kind must keep its place (S1A-R101). Written out here
# on purpose, not read from the program, so that a change there must be made here too.
REPEATABLE = {"pair_start", "pair_attempt_ended", "peer_limit", "pair_no_code", "pair_used_code"}
KEPT = A.PAIRING_KINDS - REPEATABLE


def scenario(fn, **kw):
    async def go():
        rig = Rig(**kw)
        try:
            await rig.start_mind()
            return await fn(rig)
        finally:
            await rig.close()
            rig.cleanup()
    return run(go())


def key(l):
    return (l.get("ts"), l.get("kind"), l.get("attempt"), l.get("count"), l.get("phone"), l.get("peer"))


def flood_minute(rig, peers, codes=6, starts=5):
    """The re-checker's flood (sim_audit.py): one minute of what unpaired devices can send, with no live code."""
    n = 0
    for p in peers:
        for _ in range(starts):
            rig.core.pair_start(p)
            n += 1
        for a in [a for a in rig.core.attempts.values() if a.peer == p and not a.finished]:
            for i in range(codes):
                rig.core.submit_code(a, "%06d" % i, "Guess", True)
                n += 1
    for _ in range(60):
        rig.clock.advance(1)
        rig.core.tick()
    return n


async def wrong_codes(rig, owner, peer="192.168.1.66", n=5):
    """The attack the owner must see: a window, a hold, n wrong codes (5 end in the lockout)."""
    await unlock(owner)
    assert (await owner.post("/api/phones/pair-new")).status == 200
    g = Phone(rig, peer)
    g.token = (await g.post("/api/pair/start")).json["token"]
    await rig.hold(3.0)
    code = int(rig.code())
    for i in range(n):
        await g.post("/api/pair/code", {"code": "%06d" % ((code + 1 + i) % 10**6), "name": "Guess",
                                         "fingerprint_checked": True})
    return g


async def used_code_twice(rig, owner, x_peer="192.168.1.60", thief_peer="192.168.1.77", junk=lambda: None):
    """X types the code, then a second device sends the same one."""
    await unlock(owner)
    assert (await owner.post("/api/phones/pair-new")).status == 200
    x, thief = Phone(rig, x_peer), Phone(rig, thief_peer)
    x.token = (await x.post("/api/pair/start")).json["token"]
    thief.token = (await thief.post("/api/pair/start")).json["token"]
    await rig.hold(3.0)
    code = rig.code()
    r = await x.post("/api/pair/code", {"code": code, "name": "Third", "fingerprint_checked": True})
    assert r.json["state"] == "wait_approval"
    junk()
    r = await thief.post("/api/pair/code", {"code": code, "name": "Thief", "fingerprint_checked": True})
    assert r.json["why"] == "used_code"
    return thief, code


def run_page(answers, clicks=()):
    node = shutil.which("node")
    if node is None:
        pytest.skip("needs node to run the page's script")
    p = subprocess.run([node, str(HERE / "page_rig.js"), str(PKG / "static" / "app.js")], timeout=60,
                       input=json.dumps({"answers": answers, "clicks": list(clicks)}), capture_output=True, text=True)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)


async def page_answers(ph):
    out = {"/i18n/en.json": json.loads((PKG / "i18n" / "en.json").read_text())}
    for path in ("/api/session", "/api/notices", "/api/phones", "/api/activity", "/api/phones/waiting"):
        r = await ph.get(path)
        if r.status == 200:
            out[path] = r.json
    return out


# ---------------------------------------------------------------------------------------------------- S1A-R101
def test_s1ar101_no_flood_moves_a_line_that_matters_off_the_page():
    """Wrong codes, the lockout, two devices on one code, a phone paired and approved, unlocks; then 30 minutes of
    starts and codes from 16 addresses, and refused requests: each of those lines is still in the page's first answer
    AND in the list the page's own script draws."""
    async def t(rig):
        owner = await pair_first(rig, "Owner")
        await unlock(owner)
        await pair_later(rig, owner, "Second", "192.168.1.21")
        await used_code_twice(rig, owner)
        await rig.tick(121)
        await wrong_codes(rig, owner)
        assert rig.core.state() == "LOCKED_OUT"
        before = [l for l in rig.core.audit.lines("pairing") if l["kind"] in KEPT]
        kinds = {l["kind"] for l in before}
        assert {"pair_code_wrong", "pair_lockout", "pair_two_devices", "pair_ok", "pair_approved", "unlock"} <= kinds
        assert sum(l["kind"] == "pair_code_wrong" for l in before) == 5
        peers = ["192.168.1.%d" % (100 + i) for i in range(16)]
        sent = 0
        for m in range(30):
            sent += flood_minute(rig, peers)
            for p in peers:
                await asgi_call(rig.app, "GET", "/x", headers=[("host", "risha.local")], peer=p)
        assert sent > 3000
        attempts = [l for l in rig.core.audit.lines("pairing") if l["kind"] in REPEATABLE]
        assert len(attempts) > 1000                               # the flood is there, and far past every 200 places
        answers = await page_answers(owner)
        page = answers["/api/activity"]
        have = {key(l) for l in page}
        assert not [l for l in before if key(l) not in have]
        assert sum(l["place"] == "attempts" for l in page) >= 200
        drawn = run_page(answers)["states"][0]
        for l in before:
            assert any(s.startswith(l["ts"] + "  " + l["kind"]) for s in drawn["kept"]["lines"]), l
        assert not any("pair_start" in s or "pair_no_code" in s for s in drawn["kept"]["lines"])
        assert len(drawn["attempts"]["lines"]) >= 50 and drawn["attempts"]["older"]
    scenario(t)


def test_s1ar101_an_unpaired_device_writes_no_kept_line_without_a_live_code():
    """The root of it: with no live code, nothing an unpaired device sends writes a line of a kept kind, in any state
    (no window, an open window whose code is not shown yet, lockout), through every route."""
    assert getattr(A, "KEPT_KINDS", KEPT) == KEPT

    async def t(rig):
        owner = await pair_first(rig, "Owner")

        def kept():
            return [l for l in rig.core.audit.lines("pairing") if l["kind"] in KEPT]

        async def everything(base):
            for i in range(4):
                g = Phone(rig, f"192.168.{base}.{i + 1}")
                r = await g.post("/api/pair/start")
                g.token = (r.json or {}).get("token", "")
                for path, body in (("/api/pair/code", {"code": "123456", "name": "G", "fingerprint_checked": True}),
                                   ("/api/pair/code", {"code": "x", "name": "", "fingerprint_checked": False}),
                                   ("/api/pair/finish", {}), ("/api/unlock", {}), ("/api/lock", {}),
                                   ("/api/phones/pair-new", {}), ("/api/phones/sign-out-all", {"confirm": True}),
                                   ("/api/phones/remove", {"phone": "p_00000000"}),
                                   ("/api/phones/rename", {"phone": "p_00000000", "name": "x"}),
                                   ("/api/phones/approve", {"attempt": "a_00000000", "allow": True, "tag": "ABCD"}),
                                   ("/api/question/answer", {"question": "0" * 16, "allow": True}),
                                   ("/api/notices/seen", {"upto": "2030-01-01T00:00:00Z"})):
                    await g.post(path, body)
                for path in ("/", "/api/pair/state", "/api/session", "/api/activity", "/api/phones", "/nothing"):
                    await g.get(path)
                await g.get("/api/session", cookies={"__Host-risha": "A" * 43})
        n = len(kept())
        await everything(10)
        await rig.tick(601, step=20)                              # every attempt ends too
        assert len(kept()) == n
        await unlock(owner)
        await owner.post("/api/phones/pair-new")
        n = len(kept())
        await everything(11)
        assert len(kept()) == n
        await rig.tick(121)
        await wrong_codes(rig, owner)
        n = len(kept())
        await everything(12)
        assert len(kept()) == n
    scenario(t)


def test_s1ar101_every_kind_has_its_own_places_and_older_lines_are_reached():
    """300 later unlock lines (a paired phone's own) do not move the one lockout off either, and the page's "older"
    button reaches every line, once."""
    async def t(rig):
        owner = await pair_first(rig, "Owner")
        rig.core.audit.record("pair_lockout", peer="192.168.1.66", seconds=900)
        for i in range(500):
            rig.clock.advance(1)
            rig.core.audit.record("unlock", phone="p_%08x" % i)
        for i in range(330):
            rig.clock.advance(1)
            rig.core.audit.record("pair_start", attempt="a_%08x" % i, peer="192.168.1.90", state="IDLE")
        answers = await page_answers(owner)
        first = answers["/api/activity"]
        lock = [l for l in first if l["kind"] == "pair_lockout"]
        assert len(lock) == 1 and lock[0]["pinned"] is True
        assert sum(l["place"] == "kept" and not l.get("pinned") for l in first) == A.PAGE_LINES
        for place in ("kept", "attempts"):                        # the answers behind the button, followed as it does
            run_ = [l for l in first if l["place"] == place and not l.get("pinned")]
            while len(run_) >= A.PAGE_LINES:
                q = "place=%s&before=%s" % (place, quote(run_[-1]["id"], safe=""))
                r = await owner.get("/api/activity", query=q)
                assert r.status == 200
                answers["/api/activity?" + q] = run_ = r.json
        out = run_page(answers, ["older-kept"] * 2 + ["older-attempts"] * 7)
        s0, s = out["states"][0], out["states"][-1]
        assert any("pair_lockout" in x for x in s0["kept"]["lines"]) and s0["kept"]["older"]
        assert sum("  pair_start" in x for x in s0["attempts"]["lines"]) == 50
        for place, kind, n in (("kept", "unlock", 500), ("kept", "pair_lockout", 1), ("attempts", "pair_start", 331)):
            got = [x for x in s[place]["lines"] if "  " + kind in x]
            assert len(got) == n, (place, kind, len(got))
            assert not s[place]["older"]
        assert s["kept"]["lines"] == sorted(s["kept"]["lines"], key=lambda x: x[:29], reverse=True)
    scenario(t)


def test_s1ar101_the_brains_lines_have_their_own_places_too():
    async def t(rig):
        owner = await pair_first(rig, "Owner")
        rig.clock.set_wall(rig.clock.wall())                       # setupd's lines are all newer than the brain's one
        for i in range(400):
            rig.core.audit.log.record("request_refused", route="/x", check="path", peer="192.168.1.90")
        page = (await owner.get("/api/activity")).json
        assert any(l["source"] == "brain" and l["place"] == "brain" for l in page)
        assert any(l["kind"] == "setup_start" for l in page)
    scenario(t)


# ---------------------------------------------------------------------------------------------------- S1A-R102
def test_s1ar102_the_second_device_is_named_whatever_else_is_sent():
    """sim_audit.py TWO: 16 other addresses first use up every full line of the minute, junk and codes both; the 17th
    device that sends the used code is still written with its address and attempt."""
    async def t(rig):
        owner = await pair_first(rig, "Owner")

        def junk():
            for i in range(16):
                for _ in range(4):
                    for kind in ("request_refused", "pair_no_code", "peer_limit", "pair_used_code"):
                        rig.core.audit.record(kind, peer="192.168.1.%d" % (100 + i), check="path", route="/x")
        thief, code = await used_code_twice(rig, owner, junk=junk)
        two = [l for l in rig.core.audit.lines("pairing") if l["kind"] == "pair_two_devices"]
        assert len(two) == 1 and two[0]["peer"] == "192.168.1.77" and two[0]["attempt"] and two[0]["first"]
        # the same device again and again: counted as attempts, never another kept line
        a = rig.core.attempt_by_cookie(thief.cookies["__Host-risha_pair"])
        for _ in range(200):
            rig.core.submit_code(a, code, "Thief", True)
        rig.core.audit.roll(force=True)
        lines = rig.core.audit.lines("pairing")
        assert sum(l["kind"] == "pair_two_devices" for l in lines) == 1
        again = [l for l in lines if l["kind"] == "audit_summary" and l["of_kind"] == "pair_used_code"
                 and l["peer"] in ("others", "192.168.1.77")]
        assert sum(l["count"] for l in again) >= 200
    scenario(t)


def test_s1ar102_one_code_gives_at_most_five_kept_lines():
    async def t(rig):
        owner = await pair_first(rig, "Owner")
        _, code = await used_code_twice(rig, owner)
        for i in range(8):
            rig.core.starts.clear()
            st, out = rig.core.pair_start("192.168.2.%d" % (i + 1))
            assert st == 200
            rig.core.submit_code(out[0], code, "Thief %d" % (i + 2), True)
        lines = rig.core.audit.lines("pairing")
        assert sum(l["kind"] == "pair_two_devices" for l in lines) == C.TWO_DEVICES_FULL == 5
        assert sum(l["kind"] == "pair_used_code" for l in lines) == 4            # each still with its address
    scenario(t)


def test_s1ar102_junk_requests_use_up_no_place_of_the_pairing_record(tmp_path):
    a = SetupAudit(tmp_path / "audit.jsonl", FakeClock())
    for i in range(40):
        a.record("request_refused", route="/x", method="GET", check="path", peer="192.168.1.%d" % i, status=404)
    a.record("pair_no_code", attempt="a_00000001", peer="192.168.3.3")
    assert [l["peer"] for l in a.lines("pairing")] == ["192.168.3.3"]
    # and a refusal that is only counted still says which path it was for
    for _ in range(3):
        a.record("request_refused", route="/x", method="GET", check="path", peer="192.168.1.1", status=404)
    a.record("request_refused", route="/api/phones/remove", method="POST", check="token", peer="192.168.1.1", status=403)
    a.roll(force=True)
    s = [l for l in a.lines("general") if l["kind"] == "audit_summary" and l["peer"] == "192.168.1.1"][0]
    assert s["checks"]["token"] == 1 and s["routes"]["token"] == "/api/phones/remove"


# ---------------------------------------------------------------------------------------------------- S1A-R103, R104
def test_s1ar103_past_the_cap_a_new_device_still_has_a_line_with_its_address(tmp_path, monkeypatch):
    monkeypatch.setattr(A, "ATTEMPT_CAP_BYTES", 1)
    clock = FakeClock()
    a = SetupAudit(tmp_path / "audit.jsonl", clock)
    a.record("pair_lockout", peer="192.168.1.66", seconds=900)
    for m in range(60):                                          # one hour of a flood from 3 addresses
        for i in range(30):
            a.record("pair_start", attempt="a_%08x" % i, peer="192.168.1.%d" % (i % 3 + 1), state="IDLE")
        clock.advance(59.9)
        a.roll()
    a.record("pair_start", attempt="a_0000beef", peer="192.168.1.88", state="IDLE")
    starts = [l for l in a.lines("pairing") if l["kind"] == "pair_start"]
    assert sorted(l["peer"] for l in starts) == ["192.168.1.1", "192.168.1.2", "192.168.1.3", "192.168.1.88"]
    clock.advance(61)
    a.roll()
    s = [l for l in a.lines("pairing") if l["kind"] == "audit_summary"]
    assert len(s) == 1 and s[0]["count"] == 1800 - 3 and s[0]["peer"] == "capped"
    for i in range(40):                                          # the next hour: at most 16 addresses in full
        a.record("pair_start", attempt="a_%08x" % i, peer="192.168.4.%d" % i, state="IDLE")
    assert sum(l["kind"] == "pair_start" for l in a.lines("pairing")) == 4 + A.CAPPED_PEERS


def test_s1ar103_lines_past_their_days_go_while_setupd_runs():
    async def t(rig):
        await pair_first(rig, "Owner")
        old = json.dumps({"ts": "2027-01-15T08:00:00.500+00:00", "kind": "pair_no_code", "attempt": "a_12345678",
                          "peer": "192.168.1.90"}) + "\n"
        with open(rig.core.audit.pairing_path, "a") as f:
            f.write(old * (A.ATTEMPT_CAP_BYTES // len(old) + 1))
        assert rig.core.audit.pairing.size() >= A.ATTEMPT_CAP_BYTES
        for _ in range(29):                                        # 29 days: kept
            rig.clock.advance(DAY)
            rig.core.tick()
        assert sum(l["kind"] == "pair_no_code" for l in rig.core.audit.lines("pairing")) > 20_000
        for _ in range(2):
            rig.clock.advance(DAY)
            rig.core.tick()
        assert not any(l["kind"] == "pair_no_code" for l in rig.core.audit.lines("pairing"))
        assert rig.core.audit.pairing.size() < 100_000            # and the cap has ended with them
        # a day by the robot's own count: moving the wall clock brings no tidy forward
        calls = []
        rig.core.audit.log.tidy = lambda: calls.append(1) or 0
        rig.clock.set_wall(rig.clock.wall() + 5 * DAY)
        rig.core.tick()
        assert not calls
    scenario(t)


def test_s1ar104_the_record_filled_past_its_cap_keeps_its_first_line_and_never_rotates(tmp_path):
    """The real numbers: attempt lines from 16 addresses until the file holds 4 MB, then a day more of the same."""
    clock = FakeClock()
    a = SetupAudit(tmp_path / "audit.jsonl", clock)
    a.record("pair_code_wrong", attempt="a_00000001", peer="192.168.1.66", count=1)
    peers = ["fe80::1234:56ff:fe78:%x%%wlan0" % (0x1000 + i) for i in range(16)]

    def minute(n):
        for i in range(n):
            a.record("pair_start", attempt="a_%08x" % i, peer=peers[i % 16], state="IDLE")
            a.record("pair_attempt_ended", attempt="a_%08x" % i, peer=peers[i % 16], why="timeout")
        clock.advance(60)
        a.roll()
    minutes = 0
    while a.pairing.size() < 4_000_000:
        minute(200)
        minutes += 1
        assert minutes < 200 and not a.pairing_path.with_name("audit_pairing.jsonl.1").exists(), "rotated too early"
    full = a.pairing.size()
    for _ in range(24 * 60):
        minute(20)
    grown = a.pairing.size() - full
    assert 0 < grown < 400_000, grown
    # 30 days of that are kept whole: the file rotates at 16 MB and 3 old ones are kept
    assert 4_000_000 + 30 * grown < A.PAIRING_MAX_BYTES * (A.PAIRING_KEEP + 1) / 2
    assert not a.pairing_path.with_name("audit_pairing.jsonl.1").exists()
    assert a.lines("pairing")[0]["kind"] == "pair_code_wrong"


# ---------------------------------------------------------------------------------------------------- S1A-R105
@pytest.mark.parametrize("name", ["\u041ewner", "\u039fwner", "\u041ewn\u0435r", "Owner\U0001d159", "Owner\u0378",
                                  "Owner\uffff", "Owner\U00013440", "Owner\U00016fe4", "Owner\ufffc", "0wner",
                                  "\u0421\u041e\u0420\u0410", "A1i", "O\u0461ner", "\u13abwner",
                                  "\u0643\u0640\u0631\u064a\u0645"])
def test_s1ar105_a_name_drawn_like_a_paired_one_is_refused(name):
    assert name_problem(name, ["Owner", "COPA", "Ali", "\u0643\u0631\u064a\u0645"]), ascii(name)


@pytest.mark.parametrize("name", ["\u0410\u043d\u043d\u0430", "\u0397\u03bb\u03af\u03b1\u03c2", "M\u00fcller", "Phone 2",
                                  "\u0647\u0627\u062a\u0641 Sara", "Sara's phone", "\u6797\u3055\u3093 iPhone",
                                  "\U0001f4f1 Ali 2"])
def test_s1ar105_honest_names_are_still_taken(name):
    assert name_problem(name, ["Owner", "Ali"]) is None, ascii(name)


# ---------------------------------------------------------------------------------------------------- S1A-R106
@pytest.mark.parametrize("q", ["x", 5, True, {"a": 1}, {"question": "x"}, {"question": "0" * 16, "more": 1}, []])
def test_s1ar106_a_status_question_of_the_wrong_shape_is_no_question(q):
    async def t(rig):
        a = await pair_first(rig, "Owner")
        await unlock(a)
        orig = rig.link.request

        async def request(op, **args):
            x = await orig(op, **args)
            return dict(x, question=q, battery="full", name=["x"]) if op == "status" else x
        rig.link.request = request
        await rig.core.on_link_up()
        await rig.tick(11)
        assert rig.core.question is None
        s = (await a.get("/api/session")).json
        assert s["question"] is False
        assert (await a.post("/api/phones/sign-out-all", {"confirm": True})).status == 202
        f = (await a.get("/api/facts")).json
        assert f["battery"] is None and f["name"] is None
        assert any(l["kind"] == "link_event_refused" and "question" in l["ev"] for l in rig.core.audit.lines())
    scenario(t)


def test_s1ar106_a_good_status_question_is_still_a_question():
    async def t(rig):
        await pair_first(rig, "Owner")
        qid = rig.mind.ask()
        await rig.settle()
        rig.core.question = None
        await rig.core.on_link_up()
        assert rig.core.question == {"question": qid}
        assert L.status_checked({"ok": True, "question": None, "name": "Risha", "battery": 80})[1] == []
    scenario(t)


# ---------------------------------------------------------------------------------------------------- S1A-R108
def test_s1ar108_codes_in_flight_keep_no_new_visitor_out():
    """24 code requests at once from 6 addresses with one attempt cookie: one is answered, the rest are told that one
    is on its way, no slot is held during the 250 ms, and a new phone gets its page and its pairing start."""
    async def t(rig):
        await pair_first(rig, "Owner")
        g = Phone(rig, "192.168.1.66")
        g.token = (await g.post("/api/pair/start")).json["token"]

        async def one(i):
            r = await asgi_call(rig.app, "POST", "/api/pair/code", peer="192.168.9.%d" % (i % 6 + 1), headers=[
                ("host", "risha.local"), ("origin", "https://risha.local"), ("content-type", "application/json"),
                ("x-risha-token", g.token), ("cookie", "; ".join(f"{k}={v}" for k, v in g.cookies.items()))],
                body=json.dumps({"code": "000000", "name": "G", "fingerprint_checked": True}).encode())
            return r.status, r.json.get("why")
        tasks = [asyncio.create_task(one(i)) for i in range(24)]
        await asyncio.sleep(0.1)
        assert rig.core.inflight_total == 0 and any(not x.done() for x in tasks)
        new = Phone(rig, "192.168.1.40")
        assert (await new.get("/")).status == 200
        assert (await new.post("/api/pair/start")).status == 200
        got = await asyncio.gather(*tasks)
        assert got.count((200, "wrong_code")) == 1 and got.count((429, "code_busy")) == 23, got
        assert (await one(0)) == (200, "wrong_code")               # and the attempt is free again
        assert rig.core.inflight_total == 0 and not rig.core.inflight
    scenario(t)


# ---------------------------------------------------------------------------------------------------- S1A-R109
def with_gated_server(fn, **gate):
    """The product's own listener (server.servers), TLS on loopback, with a FakeClock the test moves."""
    async def go():
        rig = Rig()
        port = rig.cfg.https_port = free_port()
        server, = srv.servers(rig.core, https_port=port, http_port=0, hosts=["127.0.0.1"])
        for k, v in gate.items():
            setattr(rig.core.gate, k, v)
        loop = asyncio.get_running_loop()

        async def do(f):
            return f()

        def on_loop(f):
            return asyncio.run_coroutine_threadsafe(do(f), loop).result(10)
        task = asyncio.create_task(server.serve())
        for _ in range(200):
            if server.started:
                break
            await asyncio.sleep(0.02)
        try:
            return await asyncio.to_thread(fn, rig, port, on_loop)
        finally:
            server.should_exit = True
            await asyncio.wait_for(task, 10)
            rig.cleanup()
    return run(go())


def dial(port, src, tls=True):
    s = socket.create_connection(("127.0.0.1", port), timeout=5, source_address=(src, 0))
    return client_ctx().wrap_socket(s, server_hostname="risha.local") if tls else s


def ask(port, src, path="/api/facts", c=None):
    own = c is None
    c = c or http.client.HTTPSConnection("127.0.0.1", port, context=client_ctx(), timeout=5, source_address=(src, 0))
    c.request("GET", path, headers={"Host": f"risha.local:{port}"})
    r = c.getresponse()
    r.read()
    if own:
        c.close()
    return r.status


def hung_up(s, wait=2.0):
    s.settimeout(wait)
    try:
        return s.recv(1) == b""
    except socket.timeout:
        return False
    except OSError:
        return True


def test_s1ar109_one_device_with_idle_connections_locks_nobody_out():
    """stall.py idle 1 32: one address opens 40 connections and sends nothing; everyone else is answered."""
    def t(rig, port, on_loop):
        held = []
        for i in range(40):
            try:
                held.append(dial(port, "127.0.0.66", tls=i % 2 == 0))
            except OSError:
                pass
        time.sleep(0.2)
        assert on_loop(lambda: len(rig.core.gate.entries)) == C.CONN_PER_PEER
        assert [ask(port, "127.0.0.1") for _ in range(20)] == [200] * 20
        assert [ask(port, "127.0.0.200", "/") for _ in range(20)] == [200] * 20
        rig.core.audit.roll(force=True)
        lines = [l for l in rig.core.audit.lines("general") if "connections" in json.dumps(l)]
        assert lines and all(l["peer"] == "127.0.0.66" for l in lines) and len(lines) <= 4
        n = sum(1 for l in lines if l["kind"] == "request_refused") + sum(l.get("count", 0) for l in lines)
        assert n == 40 - C.CONN_PER_PEER
        # and the idle ones go by themselves (a TLS handshake that never came too)
        on_loop(lambda: rig.clock.advance(C.CONN_IDLE_S) or rig.core.tick())
        time.sleep(0.2)
        assert on_loop(lambda: len(rig.core.gate.entries)) == 0
        for s in held:
            s.close()
    with_gated_server(t)


def test_s1ar109_many_devices_that_fill_every_place_keep_the_owner_neither_out_nor_off():
    def t(rig, port, on_loop):
        held = [dial(port, f"127.0.0.{60 + i % 6}", tls=False) for i in range(24)]
        time.sleep(0.2)
        assert on_loop(lambda: len(rig.core.gate.entries)) == 24
        owner = http.client.HTTPSConnection("127.0.0.1", port, context=client_ctx(), timeout=5)
        assert ask(port, None, c=owner) == 200
        on_loop(lambda: [setattr(e, "trusted", True) for e in rig.core.gate.entries.values() if e.peer == "127.0.0.1"])
        for i in range(60):                                        # they keep coming; the owner's connection stays
            held.append(dial(port, f"127.0.0.{60 + i % 6}", tls=False))
        time.sleep(0.2)
        assert ask(port, None, c=owner) == 200
        assert ask(port, "127.0.0.2") == 200
        assert on_loop(lambda: len(rig.core.gate.entries)) <= 24
        owner.close()
        for s in held:
            s.close()
    with_gated_server(t, most=24)


def test_s1ar109_a_paired_phones_request_marks_its_connection():
    async def t(rig):
        a = await pair_first(rig, "Owner")
        gate = rig.core.gate = G.ConnectionGate(rig.clock)
        left, right = socket.socketpair()
        try:
            gate.entries[("192.168.1.20", 50000)] = e = G._Entry(left, ("192.168.1.20", 50000), "192.168.1.20", 0.0)
            await a.get("/api/facts", cookies={})
            assert not e.trusted
            await a.get("/api/session")
            assert e.trusted and e.active == 0 and e.since == rig.clock.mono()
        finally:
            left.close()
            right.close()
    scenario(t)


def test_s1ar109_the_gates_choice_of_whom_to_drop():
    class Sock:
        gate = None
        down = False

        def shutdown(self, how):
            self.down = True
    clock = FakeClock()
    g = G.ConnectionGate(clock, most=6, per_peer=4)
    s = {}
    for name, addr in (("a1", ("10.0.0.1", 1)), ("a2", ("10.0.0.1", 2)), ("a3", ("10.0.0.1", 3)),
                       ("b1", ("10.0.0.2", 1)), ("t1", ("10.0.0.3", 1)), ("c1", ("10.0.0.4", 1))):
        s[name] = Sock()
        assert g.admit(s[name], addr)
        clock.advance(1)
    g.trust(("10.0.0.3", 1))
    g.begin(("10.0.0.1", 1))                                     # a1 is answering a request
    assert g.admit(Sock(), ("10.0.0.5", 1))
    assert [n for n in s if s[n].down] == ["a2"]                 # the address with the most, idle, oldest
    for i in range(20):
        g.admit(Sock(), ("10.0.1.%d" % i, 1))
    assert not s["t1"].down and len(g.entries) == 6
    for e in g.entries.values():
        e.trusted = True
    assert not g.admit(Sock(), ("10.0.0.9", 1)) and g.refused == 1
    g2 = G.ConnectionGate(clock)
    assert [g2.admit(Sock(), ("::ffff:10.0.0.1" if i % 2 else "10.0.0.1", i)) for i in range(20)].count(True) == 12


def test_s1ar109_uvicorns_own_limit_is_never_the_first_wall():
    rig = Rig()
    try:
        for s in srv.servers(rig.core, https_port=8443, http_port=8080, hosts=["127.0.0.1"]):
            assert isinstance(s, srv.GatedServer) and s.config.limit_concurrency >= 2 * s.gate.most
        assert rig.core.gates[0] is not rig.core.gates[1]
    finally:
        rig.cleanup()


def test_s1ar109_a_body_that_never_ends_is_refused(monkeypatch):
    monkeypatch.setattr(C, "BODY_S", 0.1)

    async def t(rig):
        out = []

        async def receive():
            await asyncio.sleep(0.03)
            return {"type": "http.request", "body": b" ", "more_body": True}

        async def send(m):
            out.append(m.get("status"))
        scope = {"type": "http", "method": "POST", "path": "/api/pair/start", "query_string": b"",
                 "headers": [(b"host", b"risha.local"), (b"origin", b"https://risha.local"),
                             (b"content-type", b"application/json")], "client": ("192.168.1.9", 1)}
        await asyncio.wait_for(rig.app(scope, receive, send), 3)
        assert out[0] == 408 and rig.core.inflight_total == 0
        assert any(l.get("check") == "body_slow" for l in rig.core.audit.lines("general"))
    scenario(t)


def test_s1ar109_the_servers_own_log_is_limited(caplog):
    caplog.set_level(logging.WARNING)

    def t(rig, port, on_loop):
        def bad():
            s = dial(port, "127.0.0.66")
            s.sendall(b"NOT HTTP AT ALL\r\n\r\n")
            assert s.recv(100).startswith(b"HTTP/1.1 400")
            s.close()
        for _ in range(30):
            bad()

        def lines():
            return [r.getMessage() for r in caplog.records if r.name == "uvicorn.error" and "Invalid" in r.getMessage()]
        assert len(lines()) == C.LOG_LINES_MIN
        on_loop(lambda: rig.clock.advance(61))
        bad()
        assert "25 more like this" in lines()[-1]
    with_gated_server(t)


# ---------------------------------------------------------------------------------------------------- S1A-R110
class Hangs(Exception):
    pass


def in_time(fn, seconds=10):
    def alarm(*a):
        raise Hangs()
    old = signal.signal(signal.SIGALRM, alarm)
    signal.alarm(seconds)
    try:
        return fn()
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)


FILES = ("phones.json", "phones.json.prev", "revoked.json", "paired_once", "audit.jsonl", "audit_pairing.jsonl",
         "notices.jsonl", "clock.json", "pairing.json", "secret.key", "tls/key.pem", "tls")


@pytest.mark.parametrize("name", FILES)
@pytest.mark.parametrize("what", ["fifo", "folder", "link"])
def test_s1ar110_anything_but_a_file_in_the_store_is_damage_never_a_hang(what, name):
    async def t(rig):
        await pair_first(rig, "Owner")
        p = rig.core.dir / name
        if what == "folder" and name == "tls":
            return
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()
        if what == "fifo":
            os.mkfifo(p)
        elif what == "folder":
            p.mkdir()
        else:
            p.symlink_to("/nonexistent/x")
        in_time(rig.restart)
        assert rig.core.state() == "DAMAGED"
        assert (await Phone(rig, "192.168.1.40").post("/api/pair/start")).status == 409
        in_time(rig.restart)                                       # what was set aside is still damage at the next start
        assert rig.core.state() == "DAMAGED"
        assert [x.name for x in p.parent.iterdir() if x.name.startswith(p.name + ".bad")]
    scenario(t)


def test_s1ar110_a_fifo_planted_while_it_runs_hangs_nothing():
    async def t(rig):
        a = await pair_first(rig, "Owner")
        for n in ("audit.jsonl", "audit_pairing.jsonl", "notices.jsonl"):
            p = rig.core.dir / n
            if p.exists():
                p.unlink()
            os.mkfifo(p)
        assert in_time(lambda: rig.core.audit.lines()) == []
        assert in_time(lambda: rig.core.notices_for(rig.core.phones.entries()[0]["id"])) == []
        assert in_time(lambda: rig.core.audit.tidy()) == 0
        assert (await a.get("/api/activity")).status == 200
    scenario(t)


# ---------------------------------------------------------------------------------------------------- S1A-R111
def test_s1ar111_paging_back_skips_no_line_of_the_same_time():
    async def t(rig):
        owner = await pair_first(rig, "Owner")
        for i in range(450):                                       # 450 lines of one and the same millisecond
            rig.core.audit.record("pair_tag_wrong", attempt="a_%08x" % i, by="p_00000000")
        seen, before, pages = [], None, 0
        while True:
            q = "group=pairing" + ("&before=" + quote(before, safe="") if before else "")
            rows = (await owner.get("/api/activity", query=q)).json
            if not rows:
                break
            seen += [l["id"] for l in rows]
            before = rows[-1]["id"]
            pages += 1
        assert pages >= 3 and len(seen) == len(set(seen)) == len(rig.core.audit.lines("pairing"))
    scenario(t)


@pytest.mark.parametrize("q", ["before=2027-01-15T08:00:03.500+00:00", "before=2027-01-15T08:00:03.500+00:00/3",
                               "before=yesterday", "before=", "since=2027-01-15T08:00:03.500+00:00", "since=x",
                               "kind=nothing", "group=other", "place=other",
                               "before=2027-01-15T08%3A00%3A03.500%2B00%3A00/x"])
def test_s1ar111_a_query_that_is_not_understood_is_a_400(q):
    async def t(rig):
        owner = await pair_first(rig, "Owner")
        r = await owner.get("/api/activity", query=q)
        assert r.status == 400 and r.json == {"ok": False, "why": "bad_query"}
    scenario(t)
