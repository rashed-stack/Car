"""Round 7, stage S1 part A, fix round 1: one test (or more) per finding of the security review of 2026-12-22
(CHECK-SETUP-7.md, "Review of stage S1, part A", S1A-01 to S1A-12), each using the reviewer's attack where it can,
and the tests for the 9 planted faults the earlier tests did not catch (test_plant_*)."""
import asyncio
import hashlib
import hmac
import json
import math
import os
import stat
import statistics
import time
from argparse import Namespace
from pathlib import Path
from urllib.parse import quote

import pytest

from risha_setup import audit as A
from risha_setup import checks
from risha_setup import config as C
from risha_setup import store
from risha_setup.app import redirect_app
from risha_setup.audit import SetupAudit
from risha_setup.clock import FakeClock
from risha_setup.core import AlreadyRunning, SetupCore
from risha_setup.link import MindLink
from setup_rig import Phone, Rig, asgi_call, pair_first, pair_later, run, unlock

BRAIN = Path(__file__).resolve().parents[2]
HEADERS = ("content-security-policy", "x-frame-options", "x-content-type-options", "referrer-policy",
           "cache-control", "cross-origin-opener-policy", "cross-origin-resource-policy")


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


def wire(text: str) -> bytes:
    """A header value as its bytes on the wire (UTF-8; the server reads them as Latin-1)."""
    return text.encode("utf-8")


async def raw_get(rig, path, peer, host="risha.local", headers=()):
    return await asgi_call(rig.app, "GET", path, headers=[("host", wire(host))] + list(headers), peer=peer)


def key(line):
    return (line.get("ts"), line.get("kind"), line.get("attempt"), line.get("count"), line.get("phone"))


# ---------------------------------------------------------------------------------------------------- S1A-01
def test_s1a01_a_flood_of_refusals_never_erases_or_hides_a_pairing_line():
    """The reviewer's attack (att_auditflush2.py) made heavier: after pairing attempts with wrong codes, an unpaired
    device sends 50,000 refused requests from 2,000 addresses, 3,000 codes with no live code and 3,000 refused
    starts. Every pairing line written before is still in the files and on the owner's activity page, and every
    refusal is accounted for (a full line or a count in a summary line)."""
    async def t(rig):
        owner = await pair_first(rig, "Owner")
        g = Phone(rig, "192.168.1.66")
        g.token = (await g.post("/api/pair/start")).json["token"]
        await g.post("/api/pair/code", {"code": "123456", "name": "Evidence", "fingerprint_checked": True})
        await rig.tick(1)                                  # no live code: this one is pair_no_code
        await unlock(owner)
        await owner.post("/api/phones/pair-new")
        await rig.hold(3.0)
        for c in ("000001", "000002"):
            await g.post("/api/pair/code", {"code": c if c != rig.code() else "000003", "name": "Evidence",
                                             "fingerprint_checked": True})
        before = [l for l in rig.core.audit.lines() if l["kind"].startswith(("pair_", "unlock", "peer_"))]
        kinds_before = {l["kind"] for l in before}
        for k in ("pair_start", "pair_no_code", "pair_code_wrong", "pair_ok", "pair_hold", "pair_window", "unlock"):
            assert k in kinds_before, k
        refused_before = sum(1 for l in rig.core.audit.lines() if l["kind"] == "request_refused")
        # the flood: 3,000 codes sent with no live code on the open attempt, 3,000 starts past the limits ...
        a = rig.core.attempt_by_cookie(g.cookies["__Host-risha_pair"])
        rig.core.code = None
        for i in range(3000):
            assert rig.core.submit_code(a, "%06d" % i, "Evidence", True)[1] == {"ok": False, "why": "wrong_code"}
        for i in range(3000):
            rig.core.pair_start("192.168.7.%d" % (1 + i % 3))
        # ... and 50,000 refused requests from 2,000 addresses
        sent = 0
        for i in range(50_000):
            peer = f"192.168.{100 + (i % 2000) // 250}.{1 + i % 250}"
            r = await raw_get(rig, "/x" + "A" * 60, peer)
            assert r.status == 404
            sent += 1
            if i % 10_000 == 9_999:
                rig.clock.advance(61)                       # minutes pass during the flood
                rig.core.tick()
        rig.clock.advance(61)
        rig.core.tick()
        lines = rig.core.audit.lines()
        have = {key(l) for l in lines}
        lost = [l for l in before if key(l) not in have]
        assert not lost, lost[:3]
        page = (await owner.get("/api/activity")).json
        on_page = {key(l) for l in page}
        hidden = [l for l in before if key(l) not in on_page]
        assert not hidden, hidden[:3]
        # every refused request is accounted for
        full = sum(1 for l in lines if l["kind"] == "request_refused")
        counted = sum(l["count"] for l in lines if l["kind"] == "audit_summary" and l["of_kind"] == "request_refused")
        assert full + counted - refused_before == sent
        no_code = sum(1 for l in lines if l["kind"] == "pair_no_code")
        no_code += sum(l["count"] for l in lines if l["kind"] == "audit_summary" and l["of_kind"] == "pair_no_code")
        assert no_code == 3001
        # and the files stay small: no flood fills the disk
        size = sum(p.stat().st_size for p in rig.core.dir.glob("audit*"))
        assert size < 2_000_000, size
    scenario(t)


def test_s1a01_the_pairing_record_is_its_own_file_and_attempt_lines_are_capped(tmp_path, monkeypatch):
    clock = FakeClock()
    a = SetupAudit(tmp_path / "audit.jsonl", clock)
    a.record("pair_code_wrong", attempt="a_00000001", peer="192.168.1.66", count=1)
    a.record("pair_ok", phone="p_00000001", name_len=5, by="crown")
    for i in range(30_000):                                  # 30,000 refused requests from 30,000 addresses
        a.record("request_refused", route="/x", method="GET", check="path", peer=f"fd00::{i:x}", status=404)
        if i % 5000 == 0:
            clock.advance(61)
    a.roll(force=True)
    assert [l["kind"] for l in a.lines("pairing")] == ["pair_code_wrong", "pair_ok"]
    assert a.pairing_path.name == "audit_pairing.jsonl"
    general = a.lines("general")
    assert sum(1 for l in general if l["kind"] == "request_refused") <= 7 * A.THROTTLE_PEERS * A.THROTTLE_FULL
    assert sum(1 for l in general if l["kind"] == "request_refused") + sum(
        l["count"] for l in general if l["kind"] == "audit_summary") == 30_000
    # past the attempt cap, attempt lines are counted, record lines are still written in full. Since S1A-R103 the first
    # of each address in an hour is written too, so that a device's address is never lost: 3 written + 47 counted
    monkeypatch.setattr(A, "ATTEMPT_CAP_BYTES", 1)
    for i in range(50):
        a.record("pair_start", attempt="a_%08x" % i, peer="192.168.1.%d" % (i % 3 + 1), state="IDLE")
    a.record("pair_lockout", peer="192.168.1.66", seconds=900)
    a.roll(force=True)
    kinds = [l["kind"] for l in a.lines("pairing")]
    assert kinds.count("pair_start") == 3 and "pair_lockout" in kinds
    assert len({l["peer"] for l in a.lines("pairing") if l["kind"] == "pair_start"}) == 3
    summ = [l for l in a.lines("pairing") if l["kind"] == "audit_summary"]
    assert summ and summ[-1]["of_kind"] == "pair_start" and summ[-1]["count"] == 47 and summ[-1]["peer"] == "capped"
    assert a.pairing.max_bytes == A.PAIRING_MAX_BYTES and a.log.max_bytes == 1_000_000


def test_s1a01_activity_filters_by_group_and_kind_and_pages_back():
    async def t(rig):
        owner = await pair_first(rig, "Owner")
        for i in range(250):                                   # 250 pairing lines, each a second apart
            rig.clock.advance(1)
            rig.core.audit.record("pair_tag_wrong", attempt="a_%08x" % i, by="p_00000000")
        page = (await owner.get("/api/activity", query="group=pairing")).json
        assert len(page) == 200 and all(l["group"] == "pairing" for l in page)
        older = (await owner.get("/api/activity", query="group=pairing&before=" + quote(page[-1]["ts"]))).json
        assert older and all(l["ts"] < page[-1]["ts"] for l in older)
        seen = {l.get("attempt") for l in page + older}
        assert all("a_%08x" % i in seen for i in range(250))
        ok = (await owner.get("/api/activity", query="kind=pair_ok")).json
        assert ok and all(l["kind"] == "pair_ok" for l in ok)
    scenario(t)


# ---------------------------------------------------------------------------------------------------- S1A-02
@pytest.mark.parametrize("port", ["\u00b2", "\u0661", "\u0663", "+1", "-1", " 443", "4\u00b943"])
def test_s1a02_a_host_port_that_is_not_ascii_digits_is_refused_and_audited(port):
    async def t(rig):
        n0 = len([l for l in rig.core.audit.lines() if l["kind"] == "request_refused"])
        r = await raw_get(rig, "/api/facts", "192.168.1.77", host="risha.local:" + port)
        assert r.status == 421 and r.json == {"ok": False, "why": "host"}
        for h in HEADERS:
            assert r.header(h), h
        n1 = len([l for l in rig.core.audit.lines() if l["kind"] == "request_refused"])
        assert n1 == n0 + 1
        assert checks.norm_host("risha.local:" + port) == (None, None)
        assert checks.norm_host(wire("risha.local:" + port).decode("latin-1")) == (None, None)
        # the port-80 listener: a fixed redirect, never an error
        out = await asgi_call(redirect_app(rig.core), "GET", "/", headers=[("host", wire("risha.local:" + port))])
        assert out.status == 308 and out.header("location") == "https://risha.local/"
    scenario(t)


@pytest.mark.parametrize("cl", ["\u00b2", "+2", "-1", "\u0662"])
def test_s1a02_a_content_length_that_is_not_ascii_digits_is_refused_and_audited(cl):
    async def t(rig):
        a = await pair_first(rig, "A")
        n0 = len([l for l in rig.core.audit.lines() if l["kind"] == "request_refused"])
        r = await a.post("/api/lock", {}, extra=[("content-length", wire(cl))])
        assert r.status == 400 and r.json["why"] == "body_size"
        assert len([l for l in rig.core.audit.lines() if l["kind"] == "request_refused"]) == n0 + 1
    scenario(t)


def test_s1a02_an_unexpected_error_in_a_check_is_a_400_with_its_line_and_headers(monkeypatch):
    async def t(rig):
        def boom(h):
            raise RuntimeError("a bug in a check")
        monkeypatch.setattr(checks, "norm_host", boom)
        r = await raw_get(rig, "/api/facts", "192.168.1.78")
        assert r.status == 400 and r.json["why"] == "check_error"
        for h in HEADERS:
            assert r.header(h), h
        assert any(l["kind"] == "request_refused" and l["check"] == "check_error" for l in rig.core.audit.lines())
        assert rig.core.inflight_total == 0
    scenario(t)


def test_s1a02_a_body_nested_30000_deep_is_refused_by_the_body_check_itself():
    """The catch-all of S1A-02 is a last wall only: json.loads' RecursionError is still the body check's own 400."""
    async def t(rig):
        a = await pair_first(rig)
        r = await a.post("/api/lock", raw=b"[" * 30000 + b"]" * 30000)
        assert r.status == 400 and r.json["why"] == "body_json"
    scenario(t)


# ---------------------------------------------------------------------------------------------------- S1A-03
def test_s1a03_a_presence_action_is_dropped_when_the_holder_changes():
    """A43b: phone A asks 'sign out every phone'; phone B takes the unlock; a hold then must sign out nobody."""
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await rig.tick(11)
        await unlock(a)
        assert (await a.post("/api/phones/sign-out-all", {"confirm": True})).status == 202
        await unlock(b)                                         # the holder moves to B
        assert rig.core.presence is None
        assert any(l["kind"] == "presence_dropped" and l.get("why") == "holder_change"
                   for l in rig.core.audit.lines())
        rig.core.on_event({"ev": "crown", "held_s": 3.0, "started": rig.clock.mono(), "layer": "frame"})
        await rig.hold(3.0)
        await rig.settle()
        assert rig.core.phones.count() == 2
        assert (await b.get("/api/session")).status == 200 and (await a.get("/api/session")).status == 200
    scenario(t)


def test_s1a03_a_presence_action_runs_only_while_the_asker_is_fresh():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await rig.tick(11)
        await unlock(a)
        await rig.tick(280, step=20)
        assert (await a.post("/api/phones/sign-out-all", {"confirm": True})).status == 202    # fresh at 280 s
        asked = rig.core.presence["asked"]
        rig.clock.advance(25)                                    # 305 s after the unlock: no longer fresh
        rig.core.on_event({"ev": "crown", "held_s": 3.0, "started": asked + 1.0, "layer": "frame"})
        await rig.settle()
        assert rig.core.phones.count() == 2
        assert (await b.get("/api/session")).status == 200
        assert any(l["kind"] == "presence_dropped" and l.get("why") == "not_fresh" for l in rig.core.audit.lines())
        assert not any(l["kind"] == "presence_ok" for l in rig.core.audit.lines())
    scenario(t)


# ---------------------------------------------------------------------------------------------------- S1A-04
def test_s1a04_only_the_holder_ends_its_unlock_and_the_line_says_who():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await unlock(a)
        aid = (await a.session()).json["phone"]
        bid = (await b.session()).json["phone"]
        r = await b.post("/api/lock")
        assert r.status == 409 and r.json["why"] == "not_holder"
        assert (await a.get("/api/session")).json["unlock"]["mine"] is True
        assert any(l["kind"] == "lock_refused" and l["by"] == bid and l["phone"] == aid
                   for l in rig.core.audit.lines())
        assert (await a.post("/api/lock")).status == 200
        assert (await a.get("/api/session")).json["unlock"]["mine"] is False
        assert any(l["kind"] == "lock" and l["by"] == aid and l["phone"] == aid for l in rig.core.audit.lines())
        assert (await b.post("/api/lock")).status == 200                # no unlock: nothing to end
    scenario(t)


# ---------------------------------------------------------------------------------------------------- S1A-05
@pytest.mark.parametrize("name", ["Owner ", " Owner", "Owner\u00a0", "Owner\u3164", "\u3164", "\u3164\u3164",
                                  "\u0301", "\u0301abc", "\uff2f\uff57\uff4e\uff45\uff52", "\u2800", "Owner\u115f",
                                  "Owner\uffa0", "Own\u00ader", "Owner\u3000", "OWNER\u2002", "\u3000"])
def test_s1a05_a_name_that_looks_like_a_paired_one_or_shows_nothing_is_refused(name):
    """A23b, A23c: with 'Owner' paired, look-alikes and invisible names are refused, and a refusal spends no code."""
    async def t(rig):
        a = await pair_first(rig, "Owner")
        await unlock(a)
        await a.post("/api/phones/pair-new")
        b = Phone(rig, "192.168.1.21")
        b.token = (await b.post("/api/pair/start")).json["token"]
        await rig.hold(3.0)
        r = await b.post("/api/pair/code", {"code": rig.code(), "name": name, "fingerprint_checked": True})
        assert r.status == 400 and r.json["why"].startswith("name_"), (name, r.json)
        assert rig.core.code_live()
    scenario(t)


def test_s1a05_names_are_stored_trimmed_with_one_space():
    async def t(rig):
        a = await pair_first(rig, "  My\u00a0\u00a0 phone ")
        assert rig.core.phones.entries()[0]["name"] == "My phone"
        await unlock(a)
        await pair_later(rig, a, "Second\u2003one", "192.168.1.21")
        assert sorted(p["name"] for p in rig.core.phones.entries()) == ["My phone", "Second one"]
    scenario(t)


# ---------------------------------------------------------------------------------------------------- S1A-06
def test_s1a06_the_answer_time_does_not_tell_a_live_code(monkeypatch):
    """att_timing.py in-process: the wrong-code path writes and syncs pairing.json (here made 60 ms slow, as an
    SD card can be); the no-code path does not. Both answers must leave after the same floor."""
    async def t(rig):
        real_save = rig.core._save_pairing

        def slow_save():
            time.sleep(0.06)
            real_save()
        monkeypatch.setattr(rig.core, "_save_pairing", slow_save)
        g = Phone(rig, "192.168.1.66")
        g.token = (await g.post("/api/pair/start")).json["token"]

        async def timed(code):
            t0 = time.perf_counter()
            r = await asgi_call(rig.app, "POST", "/api/pair/code", peer=g.peer, headers=[
                ("host", "risha.local"), ("origin", "https://risha.local"), ("content-type", "application/json"),
                ("x-risha-token", g.token), ("cookie", "; ".join(f"{k}={v}" for k, v in g.cookies.items()))],
                body=json.dumps({"code": code, "name": "G", "fingerprint_checked": True}).encode())
            assert r.json == {"ok": False, "why": "wrong_code"}
            return time.perf_counter() - t0
        no_code = [await timed("%06d" % i) for i in range(4)]
        await rig.hold(3.0)
        live = rig.code()
        wrong = [await timed("%06d" % (int(live) + i + 1 if int(live) < 999990 else i)) for i in range(4)]
        assert rig.core.wrong == 4
        assert min(no_code + wrong) >= C.PAIR_CODE_FLOOR_S - 0.005
        assert abs(statistics.median(no_code) - statistics.median(wrong)) < 0.03, (no_code, wrong)
    scenario(t)


# ---------------------------------------------------------------------------------------------------- S1A-07
def test_s1a07_a_store_gone_after_a_pairing_is_damaged_not_no_phone():
    """A75b: with a phone paired, phones.json and .prev both missing at start must not reopen first pairing."""
    async def t(rig):
        await pair_first(rig, "A")
        assert (rig.core.dir / "paired_once").exists() and (rig.core.dir / "revoked.json").exists()
        for n in ("phones.json", "phones.json.prev"):
            if (rig.core.dir / n).exists():
                (rig.core.dir / n).unlink()
        rig.restart()
        assert rig.core.state() == "DAMAGED"
        assert (await Phone(rig, "192.168.1.40").post("/api/pair/start")).status == 409
    scenario(t)


def test_s1a07_a_valid_empty_store_after_a_pairing_is_damaged():
    async def t(rig):
        await pair_first(rig, "A")
        (rig.core.dir / "phones.json").write_text(json.dumps({"format": 1, "phones": []}))
        rig.restart()
        assert rig.core.state() == "DAMAGED"
    scenario(t)


def test_s1a07_a_lost_revoked_list_never_lets_prev_bring_back_a_removed_phone():
    """A34b: phones.json bad and revoked.json missing: .prev must not bring back a removed phone's credential."""
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await unlock(a)
        bid = next(p["id"] for p in rig.core.phones.entries() if p["name"] == "B")
        await a.post("/api/phones/remove", {"phone": bid})
        (rig.core.dir / "phones.json").write_text("{torn")
        for n in ("revoked.json", "revoked.json.prev"):
            if (rig.core.dir / n).exists():
                (rig.core.dir / n).unlink()
        rig.restart()
        assert rig.core.state() == "DAMAGED"
        assert (await b.get("/api/session")).status == 401
    scenario(t)


def test_s1a07_a_cut_after_the_first_store_write_heals_at_start():
    async def t(rig):
        await pair_first(rig, "A")
        (rig.core.dir / "paired_once").unlink()
        (rig.core.dir / "revoked.json").unlink()
        rig.restart()
        assert rig.core.state() == "IDLE" and (rig.core.dir / "paired_once").exists()
    scenario(t)


# ---------------------------------------------------------------------------------------------------- S1A-08
@pytest.mark.parametrize("bad", [dict(held_s=float("nan")), dict(held_s=float("inf")), dict(started=float("nan")),
                                 dict(started=float("-inf")), dict(held_s=601.0), dict(held_s=-1.0),
                                 dict(started="SOON"), dict(held_s=True), dict(started_past=601.0),
                                 dict(started_ahead=6.0), dict(layer="eyes"), dict(extra=1)])
def test_s1a08_a_crown_event_with_bad_values_shows_no_code(bad):
    """A12: a hostile or faulty brain's crown event with NaN, infinity or out-of-range values does nothing."""
    async def t(rig):
        assert rig.core.layer == "ring" and rig.core.state() == "NO_PHONE"
        now = rig.clock.mono()
        ev = {"ev": "crown", "held_s": 3.0, "started": now, "layer": "ring"}
        for k, v in bad.items():
            if k == "started_past":
                ev["started"] = now - v
            elif k == "started_ahead":
                ev["started"] = now + v
            else:
                ev[k] = v
        rig.core.on_event(ev)
        await rig.settle()
        assert rig.core.code is None and rig.code() is None
        rig.core.on_event({"ev": "crown", "held_s": 3.0, "started": rig.clock.mono(), "layer": "ring"})
        await rig.settle()
        assert rig.core.code is not None                        # the same hold with good values does
    scenario(t)


@pytest.mark.parametrize("ev", [{"ev": "asked"}, {"ev": "asked", "question": 5}, {"ev": "asked", "question": "x"},
                                {"ev": "asked", "question": "0" * 16, "expires": float("nan"),
                                 "confirm_by": "phone"},
                                {"ev": "asked", "question": "0" * 16, "expires": 1.0, "confirm_by": "phone",
                                 "unknown": 1},
                                {"ev": "ring_down", "why": "because"}, {"ev": "unlock_ended", "why": 5},
                                {"ev": "answered"}, {"ev": "notice"}])
def test_s1a08_an_event_of_the_wrong_shape_is_not_acted_on(ev):
    """A81b: a bare {'ev': 'asked'} must not set a pending question (the ring would stay down)."""
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        rig.core.on_event(dict(ev))
        await rig.settle()
        assert rig.core.question is None and rig.core.holder is not None
        assert any(l["kind"] == "link_event_refused" for l in rig.core.audit.lines())
        rig.core.on_event({"ev": "asked", "question": "0" * 16, "expires": rig.clock.mono() + 30,
                           "confirm_by": "phone"})
        assert rig.core.question is not None                      # a well-formed one is
    scenario(t)


# ---------------------------------------------------------------------------------------------------- S1A-09
def test_s1a09_two_approved_later_phones_with_three_paired_never_raise():
    """A13: three phones paired; X finishes (pending), then Y is approved and finishes: Y is refused 'full' with an
    audit line, never an unhandled error, and never a fifth phone."""
    async def t(rig):
        o = await pair_first(rig, "O")
        await unlock(o)
        await pair_later(rig, o, "P2", "192.168.1.22")
        await unlock(o)
        await pair_later(rig, o, "P3", "192.168.1.23")
        await unlock(o)
        assert (await o.post("/api/phones/pair-new")).status == 200
        x, y = Phone(rig, "192.168.1.60"), Phone(rig, "192.168.1.61")
        x.token = (await x.post("/api/pair/start")).json["token"]
        y.token = (await y.post("/api/pair/start")).json["token"]
        await rig.hold(3.0)
        rx = await x.post("/api/pair/code", {"code": rig.code(), "name": "X", "fingerprint_checked": True})
        ax = next(q for q in rig.core.attempts.values() if q.name == "X")
        assert (await o.post("/api/phones/approve", {"attempt": ax.id, "allow": True, "tag": rx.json["tag"]})
                ).status == 200
        await rig.hold(3.0)                                    # a second code while X is approved, not finished
        ry = await y.post("/api/pair/code", {"code": rig.code(), "name": "Y", "fingerprint_checked": True})
        ay = next(q for q in rig.core.attempts.values() if q.name == "Y")
        assert (await o.post("/api/phones/approve", {"attempt": ay.id, "allow": True, "tag": ry.json["tag"]})
                ).status == 200
        assert (await x.post("/api/pair/finish")).status == 200          # pending: 3 + 1
        fy = await y.post("/api/pair/finish")
        assert fy.status == 409 and fy.json["why"] == "full", fy.json
        await rig.hold(3.0)
        assert rig.code() is None or rig.core.code is None               # no code while 3 + 1 pending
        assert (await x.session()).status == 200
        assert rig.core.phones.count() == 4
        assert (await y.session()).status == 401
        assert any(l["kind"] == "pair_finish_refused" and l["why"] == "full" for l in rig.core.audit.lines())
    scenario(t)


def test_s1a09_a_pending_phone_past_four_is_dropped_with_a_line():
    async def t(rig):
        o = await pair_first(rig, "O")
        for i, peer in ((2, "192.168.1.22"), (3, "192.168.1.23"), (4, "192.168.1.24")):
            await unlock(o)
            await pair_later(rig, o, f"P{i}", peer)
        pend = rig.core.phones.add_pending("P5", "crown", "a_00000005")
        assert rig.core.confirm_pending(pend) is None
        assert rig.core.phones.count() == 4 and not rig.core.phones.pending
        assert any(l["kind"] == "pair_pending_dropped" and l["why"] == "full" for l in rig.core.audit.lines())
    scenario(t)


# ---------------------------------------------------------------------------------------------------- S1A-10
def test_s1a10_a_second_setupd_on_the_same_data_root_does_not_start():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        await pair_later(rig, a, "B", "192.168.1.21")
        planted = rig.core.dir / f".phones.json.tmp{os.getpid() + 1}"
        planted.write_bytes(b"the first one's temp file")
        with pytest.raises(AlreadyRunning):
            SetupCore(rig.cfg, rig.clock, rig.ports)
        assert planted.exists()                                  # nothing of the first one's was touched
        assert json.loads((rig.core.dir / "phones.json").read_text())["phones"].__len__() == 2
        rig.restart()                                            # once the first one is gone, one starts
        assert rig.core.phones.count() == 2
    scenario(t)


# ---------------------------------------------------------------------------------------------------- S1A-11
@pytest.mark.parametrize("name", ["notices.jsonl", "audit.jsonl", "audit_pairing.jsonl"])
def test_s1a11_appends_never_follow_a_link_and_a_link_is_damage(name):
    """A70b, A70c: a symbolic link planted at an append-only file is not written through."""
    async def t(rig):
        a = await pair_first(rig, "A")
        target = rig.tmp / "elsewhere.txt"
        target.write_text("untouched\n")
        p = rig.core.dir / name
        if p.exists():
            p.unlink()
        p.symlink_to(target)
        await unlock(a)                                         # writes a notice and audit lines
        rig.core.notice("all", "brain_notice", what="x")
        rig.core.audit.record("pair_window", by="p_00000000", seconds=120)
        rig.core.audit.record("setup_stop")
        assert target.read_text() == "untouched\n"
        rig.restart()
        assert rig.core.state() == "DAMAGED"
        assert target.read_text() == "untouched\n"
    scenario(t)


def test_s1a11_a_world_writable_store_is_put_back_to_0600_and_said():
    """A72: phones.json left 0666 is not used as it is."""
    async def t(rig):
        await pair_first(rig, "A")
        os.chmod(rig.core.dir / "phones.json", 0o666)
        os.chmod(rig.core.dir / "tls", 0o755)
        rig.restart()
        assert stat.S_IMODE(os.stat(rig.core.dir / "phones.json").st_mode) == 0o600
        assert stat.S_IMODE(os.stat(rig.core.dir / "tls").st_mode) == 0o700
        fixed = {l["file"] for l in rig.core.audit.lines() if l["kind"] == "file_mode_fixed"}
        assert {"phones.json", "tls"} <= fixed
        assert rig.core.state() == "IDLE"
    scenario(t)


# ---------------------------------------------------------------------------------------------------- S1A-12
def test_s1a12_head_on_static_files_and_nothing_else():
    async def t(rig):
        for path in ("/static/app.js", "/static/app.css", "/i18n/en.json", "/i18n/ar.json"):
            r = await asgi_call(rig.app, "HEAD", path, headers=[("host", "risha.local")])
            assert r.status == 200, path
        for path in ("/", "/api/facts", "/api/session"):
            r = await asgi_call(rig.app, "HEAD", path, headers=[("host", "risha.local")])
            assert r.status == 405, path
    scenario(t)


@pytest.mark.parametrize("origin,ok", [("https://x@risha.local", False), ("https://risha.local..", False),
                                       ("https://:@risha.local", False), ("https://risha.local/?a", False),
                                       ("https://risha.local.", True), ("https://risha.local", True)])
def test_s1a12_origin_with_userinfo_or_two_dots_refused(origin, ok):
    async def t(rig):
        a = await pair_first(rig, "A")
        r = await a.post("/api/lock", {}, origin=origin)
        assert (r.status == 200) is ok, (origin, r.status, r.json)
    scenario(t)


@pytest.mark.parametrize("host", ["[192.168.1.50]", "[192.168.1.50]:443", "[::1]x", "[fe80::1"])
def test_s1a12_bracketed_host_must_be_ipv6(host):
    async def t(rig):
        r = await raw_get(rig, "/api/facts", "192.168.1.20", host=host)
        assert r.status == 421
    scenario(t)


def test_s1a12_a_brain_that_stops_answering_is_down():
    """A79: a brain that answered hello and subscribe and then nothing must not stay 'up'."""
    async def t(rig):
        a = await pair_first(rig, "A")
        assert (await a.get("/api/session")).json["mind"] == "up"
        rig.mind.silent = True
        rig.core._last_ping = -1e18
        await rig.core.ping()
        for _ in range(100):
            if not rig.core.mind_up:
                break
            await asyncio.sleep(0.02)
        assert (await a.get("/api/session")).json["mind"] == "down"
        rig.mind.silent = False
        for _ in range(300):
            if rig.core.mind_up:
                break
            await asyncio.sleep(0.02)
        assert rig.core.mind_up
    scenario(t)


def test_s1a12_setupd_speaks_only_to_the_brains_user():
    """A83: SO_PEERCRED on setupd's side: a socket served by another user is never spoken to."""
    async def t(rig):
        await rig.link.close()
        rig.core.on_link_down()
        link = MindLink(rig.cfg.mind_socket, on_event=rig.core.on_event, on_up=rig.core.on_link_up,
                        on_down=rig.core.on_link_down, timeout=1.0, reconnect_s=0.02, peer_uid=os.geteuid() + 1)
        rig.core.link = link
        await link.start()
        await asyncio.sleep(0.3)
        assert not link.up and not rig.core.mind_up and link.refused_peers >= 1 and link.connects == 0
        await link.close()
        ok = MindLink(rig.cfg.mind_socket, timeout=1.0, reconnect_s=0.02)
        await ok.start()
        for _ in range(100):
            if ok.up:
                break
            await asyncio.sleep(0.02)
        assert ok.up and ok.refused_peers == 0
        await ok.close()
    scenario(t)


@pytest.mark.parametrize("counted", ["Infinity", "NaN", "1e400"])
def test_s1a12_a_clock_file_with_infinity_lapses_no_phone(counted):
    """A85: clock.json with counted Infinity must not be taken (it would lapse every phone at start)."""
    async def t(rig):
        a = await pair_first(rig, "A")
        for n in ("clock.json", "clock.json.prev"):
            (rig.core.dir / n).write_text('{"counted": %s, "wall_at_save": %r}' % (counted, rig.clock.wall()))
        rig.restart()
        assert math.isfinite(rig.core.lapse.counted())
        assert (await Phone(rig).get("/api/session", cookies=a.cookies)).status == 200
        assert not any(l["kind"] == "lapse_at_start" for l in rig.core.audit.lines())
    scenario(t)


def test_s1a12_a_store_whose_last_use_is_infinite_is_refused():
    async def t(rig):
        await pair_first(rig, "A")
        d = json.loads((rig.core.dir / "phones.json").read_text())
        d["phones"][0]["last_used_counted"] = float("inf")
        (rig.core.dir / "phones.json").write_text(json.dumps(d))
        rig.restart()
        assert rig.core.state() == "DAMAGED"                      # no .prev yet: never a phone that never lapses
    scenario(t)


def test_s1a12_fake_mode_refuses_the_product_data_root_and_a_network_address(tmp_path, monkeypatch):
    import risha_setup.__main__ as M
    from risha_setup.__main__ import run as main_run

    def would_start(*a, **k):                   # if the guard ever goes, nothing starts and nothing is written
        raise RuntimeError("setupd would have started")
    monkeypatch.setattr(M, "SetupCore", would_start)
    base = dict(run_dir=str(tmp_path / "run"), https_port=18443, http_port=0, name=None, fake=True, control=None)
    with pytest.raises(SystemExit):
        asyncio.run(main_run(Namespace(data_root="/var/lib/risha", host="127.0.0.1", **base)))
    with pytest.raises(SystemExit):
        asyncio.run(main_run(Namespace(data_root=str(tmp_path / "d"), host="192.168.1.5", **base)))
    assert not (tmp_path / "d").exists()


def test_s1a12_no_unit_file_passes_fake():
    deploy = BRAIN / "deploy"
    for p in (deploy.rglob("*") if deploy.exists() else []):
        if p.is_file():
            assert "--fake" not in p.read_text(errors="replace"), p


# ---------------------------------------------------------------------------------------------------- the 9 plants
def test_plant_session_token_compared_in_full():
    """P02: the right token with its last character changed is refused (a prefix compare would let it in)."""
    async def t(rig):
        a = await pair_first(rig, "A")
        bad = a.token[:-1] + ("0" if a.token[-1] != "0" else "1")
        r = await a.post("/api/lock", {}, token=bad)
        assert r.status == 403 and r.json["why"] == "token"
        bad = ("0" if a.token[0] != "0" else "1") + a.token[1:]
        assert (await a.post("/api/lock", {}, token=bad)).status == 403
        assert (await a.post("/api/lock", {})).status == 200
    scenario(t)


def test_plant_credential_lookup_in_constant_time(monkeypatch):
    """P05: PhoneStore.lookup compares every stored hash with hmac.compare_digest."""
    calls = []
    real = hmac.compare_digest

    def spy(x, y):
        calls.append((x, y))
        return real(x, y)

    async def t(rig):
        a = await pair_first(rig, "A")
        stored = rig.core.phones.entries()[0]["cred_sha256"].encode()
        monkeypatch.setattr("risha_setup.phones.hmac.compare_digest", spy)
        calls.clear()
        assert (await a.get("/api/session")).status == 200
        assert any(x == stored or y == stored for x, y in calls)
    scenario(t)


def test_plant_revoked_list_consulted_at_lookup():
    """P11: a live entry whose hash is on the revoked list never signs in."""
    async def t(rig):
        a = await pair_first(rig, "A")
        h = rig.core.phones.entries()[0]["cred_sha256"]
        rig.core.phones.revoked.add(h)
        assert (await a.get("/api/session")).status == 401
    scenario(t)


def test_plant_pending_entry_60_s_checked_at_confirm():
    """P14: a new phone's first request at 60.5 s, with no tick in between, does not confirm it."""
    async def t(rig):
        ph = Phone(rig)
        ph.token = (await ph.post("/api/pair/start")).json["token"]
        await rig.hold(3.0)
        r = await ph.post("/api/pair/code", {"code": rig.code(), "name": "A", "fingerprint_checked": True})
        assert r.json["state"] == "paired"
        rig.clock.advance(60.5)                                 # no tick
        assert (await ph.get("/api/session")).status == 401
        assert rig.core.phones.count() == 0
    scenario(t)


def test_plant_unknown_path_refusal_is_audited():
    """P16: a GET of an unknown path writes its request_refused line."""
    async def t(rig):
        r = await raw_get(rig, "/no-such-page", "192.168.1.90")
        assert r.status == 404
        assert [l for l in rig.core.audit.lines() if l["kind"] == "request_refused" and l["check"] == "path"
                and l["peer"] == "192.168.1.90"]
    scenario(t)


def test_plant_folder_synced_after_the_rename(tmp_path, monkeypatch):
    """P17: write_atomic syncs the folder after the rename."""
    order = []
    real_replace, real_fsync_dir = os.replace, store._fsync_dir
    monkeypatch.setattr(store.os, "replace", lambda a, b: (order.append(("replace", Path(b).name)),
                                                           real_replace(a, b))[1])
    monkeypatch.setattr(store, "_fsync_dir", lambda f: (order.append(("dir_fsync", Path(f).name)),
                                                        real_fsync_dir(f))[1])
    store.write_atomic(tmp_path / "x.json", b"{}", 0o600)
    assert order == [("replace", "x.json"), ("dir_fsync", tmp_path.name)]


def test_plant_body_nested_9_deep_is_refused_by_the_nesting_check():
    """P18: design 2.9: deeper than 8 is refused (body_shape), 8 deep is not refused for its depth."""
    async def t(rig):
        a = await pair_first(rig, "A")
        nest = lambda n: {"confirm": True} if n <= 1 else {"x": nest(n - 1)}      # noqa: E731
        r = await a.post("/api/lock", nest(8))                  # 9 levels counted as json_depth_ok counts them
        assert r.status == 400 and r.json["why"] == "body_shape"
        r = await a.post("/api/lock", nest(7))                  # 8 levels
        assert r.status == 400 and r.json["why"] == "body_fields"       # past the depth check, refused for its field
    scenario(t)


def test_plant_attempt_600_s_checked_at_lookup():
    """P19: an attempt cookie used at 600.5 s, with no tick in between, is refused."""
    async def t(rig):
        ph = Phone(rig)
        ph.token = (await ph.post("/api/pair/start")).json["token"]
        rig.clock.advance(600.5)                               # no tick
        assert (await ph.get("/api/pair/state")).status == 401
    scenario(t)


def test_plant_temp_file_opened_exclusively(tmp_path, monkeypatch):
    """P20: a link planted at the temp name, between the tidy and the open, is never written through."""
    target = tmp_path / "target.txt"
    target.write_text("untouched")
    p = tmp_path / "phones.json"
    tmp = tmp_path / f".phones.json.tmp{os.getpid()}"
    real_open = os.open

    def planting_open(path, flags, *a):
        if Path(path) == tmp and not tmp.is_symlink():
            tmp.symlink_to(target)
        return real_open(path, flags, *a)
    monkeypatch.setattr(store.os, "open", planting_open)
    with pytest.raises(OSError):
        store.write_atomic(p, b'{"format": 1}', 0o600)
    monkeypatch.setattr(store.os, "open", real_open)
    assert target.read_text() == "untouched"
    assert not p.exists()
