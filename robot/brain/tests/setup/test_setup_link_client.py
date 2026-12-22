"""Round 7, stage S1 (set-up side): the client side of the link to mindd (design 3.2), against FakeMind."""
import asyncio

from risha_setup.core import MindDown
from risha_setup.fakes import FakeMind
from setup_rig import Phone, Rig, pair_first, run, unlock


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


def test_reconnects_and_resends_the_ring():
    async def t(rig):
        assert rig.mind.layer == "ring" and rig.link.connects == 1
        await rig.mind.stop()
        await rig.settle(10)
        assert rig.core.mind_up is False
        rig.mind = FakeMind(rig.cfg.mind_socket, rig.clock)          # mindd restarted: a new process, no ring
        await rig.mind.start()
        for _ in range(100):
            if rig.core.mind_up and rig.mind.layer == "ring":
                break
            await asyncio.sleep(0.02)
        assert rig.link.connects == 2 and rig.mind.layer == "ring"
        kinds = [l["kind"] for l in rig.core.audit.lines()]
        assert kinds.count("link_up") == 2 and "link_down" in kinds
    scenario(t)


def test_ring_raised_again_after_question_ended():
    async def t(rig):
        assert rig.mind.layer == "ring"
        rig.mind.ask()
        await rig.settle()
        assert rig.mind.layer is None and rig.core.layer is None
        rig.core.tick()
        await rig.settle()
        assert rig.mind.layer is None                                  # never raised while the question is pending
        rig.mind.end_question()
        await rig.settle()
        assert rig.mind.layer == "ring" and rig.core.state() == "NO_PHONE"
    scenario(t)


def test_mind_down_gives_503_on_mind_routes_only():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        await rig.mind.stop()
        await rig.settle(10)
        assert (await a.get("/api/question")).status == 503
        assert (await a.post("/api/question/answer", {"question": "0" * 16, "allow": False})).status == 503
        for path in ("/api/session", "/api/phones", "/api/notices", "/api/activity", "/api/facts", "/"):
            assert (await a.get(path)).status == 200, path
        assert (await a.post("/api/lock")).status == 200
    scenario(t)


def test_reply_timeout():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        rig.mind.silent = True
        t0 = asyncio.get_running_loop().time()
        try:
            await rig.link.request("status")
            assert False, "no reply must raise"
        except MindDown:
            pass
        assert asyncio.get_running_loop().time() - t0 < 3
        assert (await a.get("/api/question")).status == 503
    scenario(t)


def test_bad_lines_from_mind_are_ignored():
    async def t(rig):
        for w in rig.mind.subscribers:
            w.write(b"not json\n{\"ev\":\"nope\"}\n[1,2]\n{\"id\":\"x\",\"ok\":true}\n")
        await rig.settle()
        assert rig.core.mind_up and rig.link.up
        assert (await rig.link.request("status"))["ok"] is True
    scenario(t)


def test_mdns_conflict_never_renames():
    async def t(rig):
        a = await pair_first(rig)
        await rig.tick(11)
        mdns = rig.ports.mdns
        assert mdns.published == [("risha.local", "192.168.1.50")]
        mdns.conflict("192.168.1.77")
        await rig.settle()
        assert rig.cfg.own_names == ("risha.local",) and mdns.renames == 0
        assert mdns.published == [("risha.local", "192.168.1.50")]
        assert any(l["kind"] == "name_conflict" for l in rig.core.audit.lines())
        assert "name_conflict" in [n["kind"] for n in (await a.get("/api/notices")).json]
        assert ("layer", "frame", "name_conflict", 10) in rig.mind.eye_log
    scenario(t)
