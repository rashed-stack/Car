"""Round 7, stage S1 (set-up side): sessions (design 2.6; spec brain.local_page.sessions)."""
import base64
import json
import re

from risha_setup import config as C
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


def test_credential_is_32_random_bytes_and_the_cookie_flags_are_exact():
    async def t(rig):
        ph = Phone(rig)
        r = await ph.post("/api/pair/start")
        ph.token = r.json["token"]
        pair_cookie = [c for c in r.set_cookies if c.startswith("__Host-risha_pair=")][0]
        assert re.fullmatch(r"__Host-risha_pair=[A-Za-z0-9_-]{43}; Secure; HttpOnly; SameSite=Strict; Path=/; "
                            r"Max-Age=600", pair_cookie)
        await rig.hold(3.0)
        r = await ph.post("/api/pair/code", {"code": rig.code(), "name": "Owner", "fingerprint_checked": True})
        c = [x for x in r.set_cookies if x.startswith("__Host-risha=")][0]
        m = re.fullmatch(r"__Host-risha=([A-Za-z0-9_-]{43}); Secure; HttpOnly; SameSite=Strict; Path=/; "
                         r"Max-Age=7776000", c)
        assert m, c
        raw = base64.urlsafe_b64decode(m.group(1) + "=")
        assert len(raw) == 32
        assert "Domain=" not in c                                   # __Host- needs no Domain
    scenario(t)


def test_store_holds_only_the_hash():
    async def t(rig):
        ph = await pair_first(rig)
        cred = ph.cookies["__Host-risha"]
        text = (rig.core.dir / "phones.json").read_text()
        assert cred not in text
        import hashlib
        assert hashlib.sha256(cred.encode()).hexdigest() in text
    scenario(t)


def test_unused_90_days_lapses():
    async def t(rig):
        ph = await pair_first(rig)
        await rig.tick(90 * DAY + 2 * 3600, step=3600)
        assert (await ph.get("/api/session")).status == 401
        p = rig.core.phones.entries()[0]
        assert p["lapsed"] is True and p["cred_sha256"] == ""
        assert any(l["kind"] == "session_lapsed" for l in rig.core.audit.lines())
    scenario(t)


def test_use_renews():
    async def t(rig):
        ph = await pair_first(rig)
        for i in range(4):
            await rig.tick(60 * DAY, step=6 * 3600)
            assert (await ph.get("/api/session")).status == 200
    scenario(t)


def test_cookie_renewed_on_use():
    async def t(rig):
        ph = await pair_first(rig)
        cred = ph.cookies["__Host-risha"]
        r = await ph.get("/api/session")
        assert not r.set_cookies                                       # within the hour: no write, no renewal
        await rig.tick(2 * 3600, step=600)
        r = await ph.get("/api/session")
        assert r.set_cookies == [f"__Host-risha={cred}; Secure; HttpOnly; SameSite=Strict; Path=/; Max-Age=7776000"]
    scenario(t)


def test_renaming_another_phone_needs_fresh():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await rig.tick(C.FRESH_S + 1, step=10)
        aid = next(p["id"] for p in rig.core.phones.entries() if p["name"] == "A")
        bid = next(p["id"] for p in rig.core.phones.entries() if p["name"] == "B")
        assert (await b.post("/api/phones/rename", {"phone": bid, "name": "B2"})).status == 200     # its own name
        r = await b.post("/api/phones/rename", {"phone": aid, "name": "Mine"})
        assert r.status == 403 and r.json["why"] == "not_fresh"
        await unlock(b)
        assert (await b.post("/api/phones/rename", {"phone": aid, "name": "A2"})).status == 200
        assert rig.core.phones.by_id(aid)["name"] == "A2"
    scenario(t)


def test_lapsed_credential_is_revoked_for_good():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        old = dict(b.cookies)
        await rig.tick(80 * DAY, step=6 * 3600)
        await a.get("/api/session")
        await rig.tick(11 * DAY, step=6 * 3600)
        assert (await b.get("/api/session")).status == 401
        import hashlib
        h = hashlib.sha256(old["__Host-risha"].encode()).hexdigest()
        assert h in json.loads((rig.core.dir / "revoked.json").read_text())["revoked"]
        rig.restart()
        assert (await Phone(rig).get("/api/session", cookies=old)).status == 401
        assert rig.core.phones.count() == 2                            # the lapsed entry stays (CH-33)
    scenario(t)


def test_unpair_ends_the_credential_at_once():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await unlock(a)
        bid = next(p["id"] for p in rig.core.phones.entries() if p["name"] == "B")
        assert (await b.get("/api/session")).status == 200
        assert (await a.post("/api/phones/remove", {"phone": bid})).status == 200
        assert (await b.get("/api/session")).status == 401
        assert (await b.get("/api/phones")).status == 401
    scenario(t)


def test_sign_out_every_phone_ends_the_others_and_renews_mine():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await rig.tick(11)
        await unlock(a)
        old_a = a.cookies["__Host-risha"]
        r = await a.post("/api/phones/sign-out-all", {"confirm": True})
        assert r.status == 202 and r.json == {"hold_crown": True}
        assert rig.core.phones.count() == 2                            # nothing yet: the crown hold is needed
        await rig.hold(3.0)
        assert (await b.get("/api/session")).status == 401
        r = await a.get("/api/session")
        assert r.status == 200
        assert a.cookies["__Host-risha"] != old_a                      # renewed on its next request
        assert (await Phone(rig).get("/api/session", cookies={"__Host-risha": old_a})).status == 401
        assert rig.core.phones.count() == 1
    scenario(t)


def test_token_changes_with_the_credential():
    async def t(rig):
        a = await pair_first(rig, "A")
        t1 = a.token
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        assert b.token != t1
        await rig.tick(11)
        await unlock(a)
        await a.post("/api/phones/sign-out-all", {"confirm": True})
        await rig.hold(3.0)
        await a.session()
        assert a.token != t1
        r = await a.post("/api/lock", token=t1)
        assert r.status == 403
    scenario(t)


def test_lapsed_last_phone_does_not_open_pairing():
    async def t(rig):
        a = await pair_first(rig)
        await rig.tick(91 * DAY, step=6 * 3600)
        assert (await a.get("/api/session")).status == 401
        assert rig.core.state() == "IDLE" and rig.core.phones.count() == 1
        ph = Phone(rig, "192.168.1.30")
        r = await ph.post("/api/pair/start")
        ph.token = r.json["token"]
        await rig.hold(3.0)
        assert rig.core.code is None and rig.mind.left is None
    scenario(t)
