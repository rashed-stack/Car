"""Round 7, stage S1 (set-up side): the audit log of set-up (design 2.12; spec attempts_logged, AUD-01 to AUD-03)."""
import json
import logging

import pytest

from risha_setup.audit import SetupAudit
from risha_setup.clock import FakeClock
from setup_rig import Phone, Rig, pair_first, pair_later, run, unlock

DAY = 86400


def scenario(fn):
    async def go():
        rig = Rig()
        try:
            await rig.start_mind()
            return await fn(rig)
        finally:
            await rig.close()
            rig.cleanup()
    return run(go())


def test_pairing_attempts_and_failures_are_audited_and_listed():
    async def t(rig):
        g = Phone(rig, "192.168.1.66")
        g.token = (await g.post("/api/pair/start")).json["token"]
        await g.post("/api/pair/code", {"code": "123456", "name": "G", "fingerprint_checked": True})   # no live code
        await rig.hold(3.0)
        await g.post("/api/pair/code", {"code": "abcdef", "name": "G", "fingerprint_checked": True})   # wrong
        await Phone(rig, "8.8.8.8").get("/api/facts")                                                # refused peer
        a = Phone(rig)
        a.token = (await a.post("/api/pair/start")).json["token"]
        await a.post("/api/pair/code", {"code": rig.code(), "name": "A", "fingerprint_checked": True})
        await a.session()
        kinds = [l["kind"] for l in rig.core.audit.lines()]
        for k in ("pair_start", "pair_no_code", "pair_hold", "pair_code_shown", "pair_code_wrong", "request_refused",
                  "pair_ok"):
            assert k in kinds, k
        listed = (await a.get("/api/activity")).json
        lk = [l["kind"] for l in listed]
        for k in ("pair_start", "pair_no_code", "pair_code_wrong", "pair_ok"):
            assert k in lk
        assert any(l["source"] == "brain" for l in listed)                         # mindd's lines through the link
        assert [l["ts"] for l in listed] == sorted([l["ts"] for l in listed], reverse=True)
        wrong = [l for l in rig.core.audit.lines() if l["kind"] == "pair_code_wrong"][0]
        assert wrong["peer"] == "192.168.1.66" and wrong["count"] == 1
    scenario(t)


def test_no_secret_in_any_file_or_log(caplog):
    caplog.set_level(logging.DEBUG)

    async def t(rig):
        secrets_used = set()
        a = Phone(rig, "192.168.1.20")
        r = await a.post("/api/pair/start")
        a.token = r.json["token"]
        secrets_used.add(a.token)
        secrets_used.add(a.cookies["__Host-risha_pair"])
        await rig.hold(3.0)
        await a.post("/api/pair/code", {"code": "999999" if rig.code() != "999999" else "888888", "name": "A",
                                         "fingerprint_checked": True})
        await a.post("/api/pair/code", {"code": rig.code(), "name": "A", "fingerprint_checked": True})
        await a.session()
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await unlock(a)
        c = await pair_later(rig, a, "C", "192.168.1.22")
        await rig.tick(11)
        await unlock(a)
        await a.post("/api/phones/sign-out-all", {"confirm": True})
        await rig.hold(3.0)
        await a.session()
        qid = rig.mind.ask()
        await rig.settle()
        await unlock(a)
        await a.post("/api/question/answer", {"question": qid, "allow": True})
        for ph in (a, b, c):
            secrets_used.update(v for v in ph.cookies.values() if v)
            secrets_used.add(ph.token)
        codes = {json.loads(l)["code"] for l in rig.mind.lines if b'"show_code"' in l}
        assert len(codes) >= 3
        secrets_used |= codes
        secrets_used.add(rig.core.secret.hex())
        secrets_used = {s for s in secrets_used if s}
        texts = []
        for p in rig.data_root.rglob("*"):
            if p.is_file() and p.name not in ("secret.key", "key.pem"):
                texts.append((str(p), p.read_bytes().decode("utf-8", "replace")))
        texts.append(("caplog", "\n".join(r.getMessage() for r in caplog.records)))
        texts.append(("mind audit", json.dumps(rig.mind.audit)))
        texts.append(("link lines except show_code", "\n".join(
            l.decode() for l in rig.mind.lines if b'"show_code"' not in l)))
        for where, text in texts:
            for s in secrets_used:
                assert s not in text, (where, s[:4])
        # a secret-named field is refused by the audit itself
        with pytest.raises(ValueError):
            rig.core.audit.record("pair_ok", code="123456")
    scenario(t)


def test_audit_tidy_keeps_the_owner_figure(tmp_path):
    clock = FakeClock()
    a = SetupAudit(tmp_path / "audit.jsonl", clock)
    assert a.log.retention_days == 30
    a.record("setup_start")
    clock.advance(31 * DAY)
    a.record("setup_stop")
    a.tidy()
    assert [l["kind"] for l in a.lines()] == ["setup_stop"]
    b = SetupAudit(tmp_path / "b.jsonl", clock, retention_days=7)        # the owner's figure (S3 sets it)
    b.record("setup_start")
    clock.advance(8 * DAY)
    b.record("setup_stop")
    b.tidy()
    assert [l["kind"] for l in b.lines()] == ["setup_stop"]
    import os, stat
    assert stat.S_IMODE(os.stat(tmp_path / "audit.jsonl").st_mode) == 0o600
