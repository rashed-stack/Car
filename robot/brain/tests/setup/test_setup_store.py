"""Round 7, stage S1 (set-up side): atomic writes, previous copies, the revoked list, file modes (design 1.5, 2.3,
2.4)."""
import builtins
import json
import os
import stat
from pathlib import Path

import pytest

from risha_setup import store
from risha_setup.store import STEPS, PowerCut
from setup_rig import Phone, Rig, pair_first, pair_later, run, unlock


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


def cut_at(step):
    def fault(s, path):
        if s == step:
            raise PowerCut(step)
    return fault


@pytest.mark.parametrize("step", STEPS)
def test_crash_at_each_step_leaves_old_or_new(tmp_path, step):
    p = tmp_path / "phones.json"
    old = json.dumps({"format": 1, "phones": [{"id": "p_1"}]}).encode()
    new = json.dumps({"format": 1, "phones": [{"id": "p_1"}, {"id": "p_2"}]}).encode()
    store.write_atomic(p, old, 0o600, keep_prev=True)
    store.write_atomic(p, old, 0o600, keep_prev=True)              # a .prev exists too
    with pytest.raises(PowerCut):
        store.write_atomic(p, new, 0o600, keep_prev=True, fault=cut_at(step))
    store.remove_temps(tmp_path)                                    # what a restart does
    data, how = store.read_json(p, lambda d: isinstance(d, dict))
    assert how == "ok" and json.dumps(data).encode() in (old, new)
    assert data["phones"], "never empty when it held phones"
    assert not [x for x in tmp_path.iterdir() if ".tmp" in x.name]


@pytest.mark.parametrize("step", STEPS)
def test_crash_at_each_step_of_the_phone_store_leaves_old_or_new(step):
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await unlock(a)
        bid = next(p["id"] for p in rig.core.phones.entries() if p["name"] == "B")
        rig.core.phones.fault = cut_at(step)
        with pytest.raises(PowerCut):
            await a.post("/api/phones/remove", {"phone": bid})
        rig.restart()
        n = rig.core.phones.count()
        assert not rig.core.phones.damaged and n in (1, 2)
        if n == 2:      # the old store: B is refused exactly when its revocation was written before the cut
            import hashlib
            revoked = hashlib.sha256(b.cookies["__Host-risha"].encode()).hexdigest() in rig.core.phones.revoked
            assert ((await b.get("/api/session")).status == 401) == revoked
        else:
            assert (await b.get("/api/session")).status == 401
        assert (await Phone(rig).get("/api/session", cookies=a.cookies)).status == 200
    scenario(t)


def test_prev_is_used_when_the_file_is_bad():
    async def t(rig):
        a = await pair_first(rig, "A")
        await rig.tick(3700, step=600)
        await a.get("/api/session")                       # a second write, so .prev holds the first
        (rig.core.dir / "phones.json").write_text("{torn")
        rig.restart()
        assert rig.core.phones.count() == 1 and not rig.core.phones.damaged
        assert any(l["kind"] == "store_fallback" for l in rig.core.audit.lines())
        assert (await Phone(rig).get("/api/session", cookies=a.cookies)).status == 200
    scenario(t)


def test_damaged_phone_store_is_not_empty():
    async def t(rig):
        a = await pair_first(rig, "A")
        await rig.tick(3700, step=600)
        await a.get("/api/session")
        (rig.core.dir / "phones.json").write_text("{torn")
        (rig.core.dir / "phones.json.prev").write_text("[]")
        rig.restart()
        assert rig.core.state() == "DAMAGED"
        r = await Phone(rig, "192.168.1.40").post("/api/pair/start")
        assert r.status == 409
        rig.core.on_event({"ev": "crown", "held_s": 3.0, "started": rig.clock.mono(), "layer": "ring"})
        assert rig.core.code is None
        page = (await Phone(rig).get("/")).raw.decode()
        assert "factory reset is the way back" in page
        assert (await Phone(rig).get("/api/facts")).json["pair"] is False
        assert any(l["kind"] == "store_damaged" for l in rig.core.audit.lines())
    scenario(t)


def test_file_modes():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        await pair_later(rig, a, "B", "192.168.1.21")
        d = rig.core.dir
        want = {d: 0o700, d / "tls": 0o700, d / "tls" / "key.pem": 0o600, d / "tls" / "cert.pem": 0o644,
                d / "phones.json": 0o600, d / "phones.json.prev": 0o600, d / "pairing.json": 0o600,
                d / "clock.json": 0o600, d / "secret.key": 0o600, d / "audit.jsonl": 0o600,
                d / "notices.jsonl": 0o600}
        for p, mode in want.items():
            assert stat.S_IMODE(os.stat(p).st_mode) == mode, (p, oct(os.stat(p).st_mode))
        for p in d.rglob("*"):
            if p.is_file() and p.name != "cert.pem":
                assert stat.S_IMODE(os.stat(p).st_mode) & 0o077 == 0, p
    scenario(t)


def test_writes_only_under_the_data_root(monkeypatch):
    async def t(rig):
        root = str(rig.data_root.resolve())
        bad = []
        real_open, real_replace, real_mkdir = os.open, os.replace, os.mkdir

        def check(p):
            p = os.path.abspath(os.fspath(p))
            if not p.startswith(root + os.sep) and p != root:
                bad.append(p)

        def w_open(p, flags, *a, **k):
            if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND):
                check(p)
            return real_open(p, flags, *a, **k)

        def w_replace(a_, b_, *a, **k):
            check(a_), check(b_)
            return real_replace(a_, b_, *a, **k)

        def w_mkdir(p, *a, **k):
            check(p)
            return real_mkdir(p, *a, **k)
        monkeypatch.setattr(os, "open", w_open)
        monkeypatch.setattr(os, "replace", w_replace)
        monkeypatch.setattr(os, "mkdir", w_mkdir)
        rig.restart()
        a = await pair_first(rig, "A")
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await rig.tick(120, step=10)
        await unlock(a)
        bid = next(p["id"] for p in rig.core.phones.entries() if p["name"] == "B")
        await a.post("/api/phones/remove", {"phone": bid})
        rig.core.stop()
        monkeypatch.undo()
        assert not bad, bad
    scenario(t)


def test_crash_between_files_leaves_the_stricter_case():
    """Pairing and audit; revocation and store. (Table and history, table and snapshot: stage S2.)"""
    async def t(rig):
        # pairing: the audit line pair_ok, then the store. A cut after the line: no phone; never a phone with no line.
        ph = Phone(rig)
        ph.token = (await ph.post("/api/pair/start")).json["token"]
        await rig.hold(3.0)
        await ph.post("/api/pair/code", {"code": rig.code(), "name": "A", "fingerprint_checked": True})
        rig.core.phones.fault = cut_at("tmp_write")
        with pytest.raises(PowerCut):
            await ph.get("/api/session")
        rig.restart()
        assert rig.core.phones.count() == 0 and rig.core.state() == "NO_PHONE"
        assert any(l["kind"] == "pair_ok" for l in rig.core.audit.lines())          # the line, and no phone
        assert (await ph.get("/api/session")).status == 401
        # revocation and store: test_crash_between_revoked_list_and_store_refuses_the_credential
    scenario(t)


def test_crash_between_revoked_list_and_store_refuses_the_credential():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await unlock(a)
        bid = next(p["id"] for p in rig.core.phones.entries() if p["name"] == "B")
        calls = []

        def fault(step, path):
            if step == "tmp_write" and path.endswith("phones.json"):
                raise PowerCut("between")
        rig.core.phones.fault = fault
        with pytest.raises(PowerCut):
            await a.post("/api/phones/remove", {"phone": bid})
        rig.restart()
        assert rig.core.phones.count() == 2                        # the old store
        assert (await b.get("/api/session")).status == 401           # but B's credential is refused
        assert (await Phone(rig).get("/api/session", cookies=a.cookies)).status == 200
    scenario(t)


def test_prev_never_brings_back_a_revoked_credential():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await unlock(a)
        bid = next(p["id"] for p in rig.core.phones.entries() if p["name"] == "B")
        await a.post("/api/phones/remove", {"phone": bid})
        prev = json.loads((rig.core.dir / "phones.json.prev").read_text())
        assert any(p["id"] == bid for p in prev["phones"])
        (rig.core.dir / "phones.json").write_text("{torn")
        rig.restart()
        assert rig.core.phones.count() == 2
        assert (await b.get("/api/session")).status == 401
        assert rig.core.phones.by_id(bid)["revoked"] is True
        # and with the revoked list itself spoiled, a fallback to .prev is DAMAGED, never a credential back
        (rig.core.dir / "revoked.json").write_text("{torn")
        (rig.core.dir / "revoked.json.prev").write_text("{torn")
        rig.restart()
        assert rig.core.state() == "DAMAGED"
        assert (await b.get("/api/session")).status == 401
    scenario(t)
