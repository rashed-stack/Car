"""Round 7, stage S1, the SET-UP SIDE of the eyes and the crown (design 3.6, 2.8, decision 4): what setupd asks
the eyes for and what it does with a forwarded hold. The brain's side (the bridge, the `show` tool refusal, the
touch path) is built in part B and gets its tests there, in this same file."""
from risha_setup import config as C
from risha_setup.core import SetupCore
from risha_setup.fakes import FakeEyes, fake_ports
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


def test_ring_refused_while_a_question_is_pending():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        rig.mind.ask()
        await rig.settle()
        n = len(rig.link.sent)
        r = await a.post("/api/phones/pair-new")
        assert r.status == 200 and rig.core.state() == "WINDOW"
        assert not [x for x in rig.link.sent[n:] if x[0] == "setup_ring" and x[1]["on"]]   # setupd does not ask
        assert rig.mind.layer is None and rig.core.layer is None
        rig.core.eyes.ring(True, 30, "ring")                               # and mindd refuses one sent anyway
        await rig.core.flush()
        await rig.settle()
        assert rig.mind.layer is None and rig.core.layer is None
    scenario(t)


def test_ring_hold_started_before_the_ring_went_up_does_nothing():
    """DS03, setupd's half: a hold answers the ring only when it started after the ring went up."""
    async def t(rig):
        await rig.tick(5)
        up = rig.core.layer_up_mono
        assert rig.core.layer == "ring" and up is not None
        assert rig.core.on_crown({"ev": "crown", "held_s": 3.5, "started": up - 0.5, "layer": "ring"}) == "ignored"
        assert rig.core.code is None
        assert rig.core.on_crown({"ev": "crown", "held_s": 3.0, "started": up, "layer": "ring"}) == "code"
    scenario(t)


def test_ring_comes_back_after_a_question_in_a_window():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        await a.post("/api/phones/pair-new")
        ph = Phone(rig, "192.168.1.21")
        ph.token = (await ph.post("/api/pair/start")).json["token"]
        await rig.hold(3.0)
        code = rig.code()
        await rig.tick(20)
        rig.mind.ask()
        await rig.settle()
        assert rig.mind.layer is None and rig.core.code is None            # the code died with the ring
        await rig.tick(30)
        rig.mind.end_question()
        await rig.settle()
        assert rig.mind.layer == "ring"
        left = rig.core.window["end"] - rig.clock.mono()
        assert abs(left - (C.WINDOW_S - 3 - 20 - 30)) <= 1                  # the 120 s were not lengthened
        r = await ph.post("/api/pair/code", {"code": code, "name": "B", "fingerprint_checked": True})
        assert r.json["ok"] is False
        await rig.hold(3.0)
        assert rig.code() is not None and rig.code() != code or rig.core.code_live()
    scenario(t)


def test_idle_hold_shows_only_the_fingerprint_frame():
    async def t(rig):
        await pair_first(rig)
        await rig.tick(11)
        assert await rig.hold(3.0) == "setup_idle_hold"
        assert rig.mind.layer == "frame" and rig.mind.layer_text == "fingerprint"
        assert rig.mind.right == ("fingerprint", rig.core.fingerprint_eye) and rig.mind.left is None
        assert rig.core.code is None and rig.core.state() == "IDLE"
        await rig.tick(C.IDLE_FINGERPRINT_S + 1)
        assert rig.mind.layer is None
    scenario(t)


def test_crown_hold_forwarded_only_with_the_ring_and_no_question():
    async def t(rig):
        rig.mind.ask()
        await rig.settle()
        assert await rig.hold(3.0) == "question_path"
        assert rig.core.code is None
        rig.core.on_event({"ev": "crown", "held_s": 3.0, "started": rig.clock.mono(), "layer": "ring"})
        assert rig.core.code is None                                       # setupd ignores one anyway
    scenario(t)


def test_fingerprint_only_inside_the_setup_frame():
    """setupd asks for the fingerprint only after the ring or the frame: every show_fingerprint it sends follows a
    setup_ring with on=true (and mindd refuses one without the layer)."""
    async def t(rig):
        a = await pair_first(rig)
        await rig.tick(11)
        await rig.hold(3.0)
        await unlock(a)
        await a.post("/api/phones/pair-new")
        await rig.hold(3.0)
        layer_on = False
        for op, args in rig.link.sent:
            if op == "setup_ring":
                layer_on = bool(args["on"])
            elif op == "clear_setup":
                layer_on = False
            elif op == "show_fingerprint":
                assert layer_on
        assert ("show_fingerprint" in [op for op, _ in rig.link.sent])
    scenario(t)


def test_unit_core_without_a_link_queues_eye_calls(tmp_path):
    from risha_setup import config as C2
    from risha_setup.clock import FakeClock
    eyes = FakeEyes()
    cfg = C2.SetupConfig(data_root=tmp_path / "d", run_dir=tmp_path / "r", allow_loopback=True)
    core = SetupCore(cfg, FakeClock(), fake_ports(), eyes=eyes)
    assert eyes.calls == [("ring", True, 0, "ring", None)]
