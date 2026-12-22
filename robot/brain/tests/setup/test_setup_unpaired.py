"""Round 7, stage S1 (set-up side): the unpaired view (design 2.11; spec brain.local_page.unpaired_view)."""
import json
from pathlib import Path

from risha_setup.routes import ROUTES, STATIC
from setup_rig import Phone, Rig, pair_first, pair_later, run, unlock

PKG = Path(__file__).resolve().parents[2] / "risha_setup"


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


def test_unpaired_answer_has_exactly_four_facts():
    async def t(rig):
        f = (await Phone(rig).get("/api/facts")).json
        assert set(f) == {"name", "battery", "mode", "pair"}
        assert f == {"name": "Risha", "battery": 80, "mode": "product", "pair": True}
        await rig.mind.stop()
        await rig.settle(10)
        f = (await Phone(rig).get("/api/facts")).json
        assert f == {"name": None, "battery": None, "mode": "product", "pair": True}
    scenario(t)


def test_no_get_route_tells_an_unpaired_visitor_more():
    async def t(rig):
        a = await pair_first(rig, "Secret name")
        await unlock(a)
        await pair_later(rig, a, "Other name", "192.168.1.21")
        v = Phone(rig, "192.168.1.30")
        for r in ROUTES:
            if r.method != "GET":
                continue
            resp = await v.get(r.path)
            if r.path in STATIC:
                assert resp.status == 200
            elif r.path == "/":
                body = resp.raw.decode()
                assert "Secret name" not in body and "Other name" not in body and 'data-paired="0"' in body
            elif r.path == "/api/facts":
                assert set(resp.json) == {"name", "battery", "mode", "pair"}
            else:
                assert resp.status == 401, (r.path, resp.status)
    scenario(t)


def test_static_files_hold_no_data():
    async def t(rig):
        a = await pair_first(rig, "Secret name")
        secrets_used = [a.cookies["__Host-risha"], a.token, rig.core.fingerprint_hex[:16], "Secret name",
                        rig.core.secret.hex()]
        for path in STATIC:
            body = (await Phone(rig).get(path)).raw.decode()
            for s in secrets_used:
                assert s not in body, (path, s[:6])
            assert body == (PKG / STATIC[path][0]).read_text()                # the files as shipped, nothing filled in
    scenario(t)
