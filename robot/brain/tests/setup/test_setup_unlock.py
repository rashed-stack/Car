"""Round 7, stage S1 (set-up side): the owner unlock, the 5-minute rule and PRESENCE (design 2.8; spec
brain.local_page.unlock)."""
import re
from pathlib import Path

from risha_setup import config as C
from risha_setup.routes import POST_NOT_FRESH, ROUTES
from setup_rig import Phone, Rig, pair_first, pair_later, run, unlock

# DC05: written by hand from the spec's list (brain.local_page.unlock) and CH-02, CH-03, DS19; the S2 and S3
# routes are added here when their stages land. Each action -> (method, path, body).
SPEC_FRESH_ACTIONS = {
    "unpairing (spec)": ("POST", "/api/phones/remove", {"phone": "p_00000000"}),
    "pair a new phone (CH-02)": ("POST", "/api/phones/pair-new", {}),
    "sign out every phone (CH-03, PRESENCE)": ("POST", "/api/phones/sign-out-all", {"confirm": True}),
}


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


def test_unlock_tells_mind_which_phone():
    async def t(rig):
        a = await pair_first(rig)
        r = await unlock(a)
        assert r.json["brain"] == "up"
        pid = rig.core.phones.entries()[0]["id"]
        assert rig.mind.holder == pid
        assert ("unlock", {"phone": pid}) in rig.link.sent
    scenario(t)


def test_every_fresh_route_refused_without_unlock_with_another_phones_unlock_and_after_300_s():
    by_path = {(r.method, r.path): r for r in ROUTES}
    for action, (m, p, body) in SPEC_FRESH_ACTIONS.items():
        assert (m, p) in by_path, action
        assert by_path[(m, p)].access in ("FRESH", "PRESENCE"), action

    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await rig.tick(11)
        for action, (m, p, body) in SPEC_FRESH_ACTIONS.items():
            await a.post("/api/lock")
            r = await a.post(p, body)
            assert r.status == 403 and r.json["why"] == "not_fresh", (action, "no unlock")
            await unlock(b)
            r = await a.post(p, body)
            assert r.status == 403 and r.json["why"] == "not_fresh", (action, "another phone's unlock")
            await unlock(a)
            await rig.tick(301, step=10)                                # the spec's 5 minutes, not the constant
            r = await a.post(p, body)
            assert r.status == 403 and r.json["why"] == "not_fresh", (action, "301 s after")
        assert rig.core.phones.count() == 2
    scenario(t)


def test_every_post_route_is_fresh_except_the_named_list():
    for r in ROUTES:
        if r.method == "POST":
            assert r.access in ("FRESH", "PRESENCE") or r.path in POST_NOT_FRESH, r.path
    assert POST_NOT_FRESH <= {r.path for r in ROUTES if r.method == "POST"}


def test_sign_out_every_phone_needs_a_crown_hold():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        await pair_later(rig, a, "B", "192.168.1.21")
        await rig.tick(11)
        await unlock(a)
        r = await a.post("/api/phones/sign-out-all", {"confirm": True})
        assert r.status == 202
        assert rig.mind.layer == "frame" and rig.mind.layer_text == "presence"
        s = (await a.get("/api/session")).json
        assert s["presence"]["action"] == "sign_out_all"
        await rig.tick(C.PRESENCE_S + 1, step=5)                     # no hold in 60 s: dropped
        assert rig.core.presence is None and rig.core.phones.count() == 2
        assert any(l["kind"] == "presence_dropped" for l in rig.core.audit.lines())
        await unlock(a)
        await a.post("/api/phones/sign-out-all", {"confirm": True})
        await rig.hold(2.9)
        assert rig.core.phones.count() == 2
        await rig.hold(3.0)
        assert rig.core.phones.count() == 1
        assert any(l["kind"] == "presence_ok" for l in rig.core.audit.lines())
    scenario(t)


def test_presence_hold_must_start_after_the_frame():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        await pair_later(rig, a, "B", "192.168.1.21")
        await rig.tick(11)
        await unlock(a)
        await a.post("/api/phones/sign-out-all", {"confirm": True})
        asked = rig.core.presence["asked"]
        rig.core.on_event({"ev": "crown", "held_s": 4.0, "started": asked - 1.0, "layer": "frame"})
        await rig.settle()
        assert rig.core.phones.count() == 2 and rig.core.presence is not None
        rig.core.on_event({"ev": "crown", "held_s": 3.0, "started": asked + 0.5, "layer": "frame"})
        await rig.settle()
        assert rig.core.phones.count() == 1
    scenario(t)


def test_presence_refused_while_the_ring_is_up_or_a_question_is_pending():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        await a.post("/api/phones/pair-new")
        r = await a.post("/api/phones/sign-out-all", {"confirm": True})
        assert r.status == 409
        await rig.tick(C.WINDOW_S + 1, step=5)
        await unlock(a)
        rig.mind.ask()
        await rig.settle()
        r = await a.post("/api/phones/sign-out-all", {"confirm": True})
        assert r.status == 409
    scenario(t)


def test_holder_change_ends_the_pending_question_as_no():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await unlock(a)
        qid = rig.mind.ask()
        await rig.settle()
        await unlock(b)
        assert rig.mind.question is None
        assert rig.mind.answers[-1] == (qid, False, rig.mind.holder, "holder_change")
        assert rig.core.question is None
        kinds = [n["kind"] for n in (await a.get("/api/notices")).json]
        assert "question_ended_holder_change" in kinds
    scenario(t)


def test_unlock_ends_after_30_minutes():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        await rig.tick(C.UNLOCK_S - 2, step=60)
        assert (await a.get("/api/session")).json["unlock"]["mine"] is True
        await rig.tick(3)
        s = (await a.get("/api/session")).json
        assert s["unlock"]["mine"] is False
        assert rig.mind.holder is None
    scenario(t)


def test_a_new_unlock_moves_the_holder():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await unlock(b)
        assert (await a.get("/api/session")).json["unlock"]["mine"] is False
        assert (await b.get("/api/session")).json["unlock"]["mine"] is True
        bid = next(p["id"] for p in rig.core.phones.entries() if p["name"] == "B")
        assert rig.mind.holder == bid
    scenario(t)


def test_page_actions_work_with_mind_down():
    async def t(rig):
        a = await pair_first(rig, "A")
        await rig.mind.stop()
        await rig.settle(10)
        assert rig.core.mind_up is False
        r = await unlock(a)
        assert r.json["brain"] == "down"
        assert (await a.get("/api/session")).json["mind"] == "down"
        r = await a.post("/api/phones/pair-new")
        assert r.status == 200                                          # setupd's own routes keep working
        assert (await a.get("/api/question")).status == 503
        assert (await a.post("/api/question/answer", {"question": "0" * 16, "allow": True})).status == 503
    scenario(t)


def test_no_biometric_input():
    pkg = Path(__file__).resolve().parents[2] / "risha_setup"
    text = "\n".join(p.read_text() for p in pkg.rglob("*.py"))
    for word in ("camera", "microphone", "getUserMedia", "biometric", "webauthn", "face", "voice_sample",
                 "fingerprint_reader"):
        assert not re.search(rf"\b{word}\b", text, re.I), word
    js = (pkg / "static" / "app.js").read_text()
    for word in ("getUserMedia", "credentials.create", "credentials.get", "mediaDevices"):
        assert word not in js
    for r in ROUTES:
        assert not re.search(r"photo|picture|voice|biometric|face", r.path)
