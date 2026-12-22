"""Round 7, stage S1 (set-up side): the pairing state machine (design 2.7, 1.1, 1.2; spec brain.local_page.pairing),
with a fake clock and a fake mindd on a real socket."""
import hashlib
import hmac
import json

import pytest

from risha_setup import config as C
from setup_rig import Phone, Rig, pair_first, pair_later, run, unlock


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


async def start(rig, peer="192.168.1.20"):
    ph = Phone(rig, peer)
    r = await ph.post("/api/pair/start")
    assert r.status == 200, r.json
    ph.token = r.json["token"]
    return ph


async def send_code(ph, code, name="A phone", fp=True):
    return await ph.post("/api/pair/code", {"code": code, "name": name, "fingerprint_checked": fp})


def test_first_phone_crown_then_code():
    async def t(rig):
        assert rig.core.state() == "NO_PHONE" and rig.mind.layer == "ring"     # the ring is up with no phone
        ph = await start(rig)
        r = await send_code(ph, "123456")
        assert r.json == {"ok": False, "why": "wrong_code"}                     # no code before the hold
        assert rig.core.wrong == 0
        await rig.hold(3.0)
        r = await send_code(ph, rig.code(), "Owner")
        assert r.json == {"ok": True, "state": "paired"}
        assert any(c.startswith("__Host-risha=") for c in r.set_cookies)
        assert (await ph.session()).status == 200
        assert rig.core.state() == "IDLE" and rig.core.phones.count() == 1
        assert rig.core.phones.entries()[0]["paired_by"] == "crown"
        assert rig.mind.layer != "ring"                                         # the ring is down after
    scenario(t)


def test_hold_of_2_9_s_does_nothing_3_0_opens_the_code():
    async def t(rig):
        await start(rig)
        assert await rig.hold(2.9) == "setup_too_short"
        assert rig.code() is None and rig.core.code is None
        rig.core.on_event({"ev": "crown", "held_s": 2.9, "started": rig.clock.mono() - 2.9, "layer": "ring"})
        assert rig.core.code is None                                            # setupd checks it too
        await rig.hold(3.0)
        assert rig.code() is not None and len(rig.code()) == 6
    scenario(t)


def test_code_is_6_digits_on_the_left_eye_and_never_spoken():
    async def t(rig):
        ph = await start(rig)
        await rig.hold(3.0)
        code = rig.code()
        assert code.isdigit() and len(code) == 6
        assert rig.mind.left == ("code", code)
        await send_code(ph, code, "Owner")
        lines_with_code = [l for l in rig.mind.lines if code.encode() in l]
        assert all(json.loads(l)["op"] == "show_code" for l in lines_with_code)      # only show_code carries it
        assert code not in json.dumps(rig.mind.audit)
        assert code not in (rig.core.dir / "audit.jsonl").read_text()
    scenario(t)


def test_fingerprint_on_the_right_eye_with_the_code():
    async def t(rig):
        await start(rig)
        await rig.hold(3.0)
        assert rig.mind.right == ("fingerprint", rig.core.fingerprint_eye)
        assert rig.mind.layer == "ring"
    scenario(t)


def test_code_is_single_use():
    async def t(rig):
        a = await start(rig)
        b = await start(rig, "192.168.1.30")
        await rig.hold(3.0)
        code = rig.code()
        assert (await send_code(a, code, "A")).json["ok"] is True
        r = await send_code(b, code, "B")
        assert r.json["ok"] is False
        assert rig.core.phones.count() + len(rig.core.phones.pending) <= 1
    scenario(t)


def test_code_dead_at_120_s():
    async def t(rig):
        ph = await start(rig)
        await rig.hold(3.0)
        code = rig.code()
        await rig.tick(119)
        assert rig.core.code_live()
        await rig.tick(1)
        assert not rig.core.code_live()
        r = await send_code(ph, code, "Late")
        assert r.json == {"ok": False, "why": "wrong_code"}
        assert rig.core.phones.count() == 0
    scenario(t)


def test_five_wrong_codes_end_pairing_for_15_minutes():
    async def t(rig):
        ph = await start(rig)
        await rig.hold(3.0)
        good = rig.code()
        bad = "000000" if good != "000000" else "111111"
        for i in range(4):
            assert (await send_code(ph, bad)).json == {"ok": False, "why": "wrong_code"}
        assert (await send_code(ph, bad)).json == {"ok": False, "why": "locked_out"}
        assert rig.core.state() == "LOCKED_OUT" and rig.core.code is None
        assert (await send_code(ph, good)).json["ok"] is False                 # the right code is dead too
        ph2 = await start(rig, "192.168.1.31")
        assert await rig.hold(3.0) in ("setup_hold", "setup_idle_hold")
        assert rig.core.code is None                                             # no code while locked out
        await rig.tick(900 - 3 - 2)                                              # the hold took 3 s
        assert rig.core.state() == "LOCKED_OUT"
        await rig.tick(2)
        assert rig.core.state() == "NO_PHONE" and rig.core.wrong == 0
        assert rig.mind.layer == "ring"
    scenario(t)


def test_lockout_survives_a_restart_and_off_time_does_not_count():
    async def t(rig):
        ph = await start(rig)
        await rig.hold(3.0)
        for i in range(5):
            await send_code(ph, "abcdef")
        await rig.tick(300)
        left_before = rig.core.lockout_left
        rig.core.stop()
        rig.clock.advance(3600)                       # the robot is off for an hour
        rig.restart()
        assert rig.core.state() == "LOCKED_OUT"
        assert abs(rig.core.lockout_left - left_before) <= C.LOCKOUT_SAVE_S
        assert rig.core.lockout_left >= 900 - 300 - 1
    scenario(t)


def test_lockout_written_before_the_answer():
    async def t(rig):
        ph = await start(rig)
        await rig.hold(3.0)
        seen = []
        orig = rig.core._save_pairing

        def spy():
            orig()
            seen.append(json.loads((rig.core.dir / "pairing.json").read_text()))
        rig.core._save_pairing = spy
        for i in range(5):
            await send_code(ph, "abcdef")
            assert seen[-1]["wrong"] == min(i + 1, 5) or seen[-1]["lockout_left_s"] == 900
        assert seen[-1]["lockout_left_s"] == 900                    # at once when it starts, not after 30 s
        rig.restart()                                               # a crash right after the answer
        assert rig.core.state() == "LOCKED_OUT"
    scenario(t)


def test_code_without_a_live_code_is_not_counted():
    async def t(rig):
        ph = await start(rig)
        for i in range(10):
            assert (await send_code(ph, "123456")).json == {"ok": False, "why": "wrong_code"}
        assert rig.core.wrong == 0 and rig.core.state() == "NO_PHONE"
    scenario(t)


def test_no_live_code_answer_equals_a_wrong_code_answer():
    async def t(rig):
        ph = await start(rig)
        r1 = await send_code(ph, "123456")
        await rig.hold(3.0)
        good = rig.code()
        r2 = await send_code(ph, "000000" if good != "000000" else "111111")
        assert (r1.status, r1.raw) == (r2.status, r2.raw)
    scenario(t)


def test_attempt_state_never_tells_a_live_code():
    async def t(rig):
        ph = await start(rig)
        s1 = (await ph.get("/api/pair/state")).json
        await rig.hold(3.0)
        s2 = (await ph.get("/api/pair/state")).json
        f = (await ph.get("/api/facts")).json
        assert s1 == s2 == {"state": "wait", "why": None, "tag": None}
        assert f["pair"] is True
    scenario(t)


def test_codes_compared_in_constant_time(monkeypatch):
    calls = []
    real = hmac.compare_digest

    def spy(a, b):
        calls.append((a, b))
        return real(a, b)
    monkeypatch.setattr("risha_setup.core.hmac.compare_digest", spy)

    async def t(rig):
        ph = await start(rig)
        await rig.hold(3.0)
        code = rig.code()
        calls.clear()
        await send_code(ph, "000001" if code != "000001" else "000002")
        assert any(b == code.encode() for a, b in calls)
    scenario(t)


def test_at_most_four_phones():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        await pair_later(rig, a, "B", "192.168.1.21")
        await unlock(a)
        await pair_later(rig, a, "C", "192.168.1.22")
        await unlock(a)
        await pair_later(rig, a, "D", "192.168.1.23")
        assert rig.core.phones.count() == 4
        await unlock(a)
        r = await a.post("/api/phones/pair-new")
        assert r.status == 409
        e = Phone(rig, "192.168.1.24")
        r = await e.post("/api/pair/start")
        assert r.status == 409 and r.json["why"] == "not_now"
        assert (await e.get("/api/facts")).json["pair"] is False
    scenario(t)


def test_pair_new_needs_a_fresh_unlock():
    async def t(rig):
        a = await pair_first(rig)
        r = await a.post("/api/phones/pair-new")
        assert r.status == 403 and r.json["why"] == "not_fresh"
        await unlock(a)
        await rig.tick(C.FRESH_S + 1)
        r = await a.post("/api/phones/pair-new")
        assert r.status == 403 and r.json["why"] == "not_fresh"
        await unlock(a)
        r = await a.post("/api/phones/pair-new")
        assert r.status == 200 and rig.core.state() == "WINDOW" and rig.mind.layer == "ring"
    scenario(t)


def test_later_phone_needs_the_hold_too():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        await a.post("/api/phones/pair-new")
        b = await start(rig, "192.168.1.21")
        assert rig.core.code is None and rig.mind.left is None        # the ring alone shows no code
        r = await send_code(b, "123456", "B")
        assert r.json == {"ok": False, "why": "wrong_code"} and rig.core.wrong == 0
        await rig.hold(3.0)
        assert rig.code() is not None
    scenario(t)


def test_later_phone_needs_the_approver_confirm():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        await a.post("/api/phones/pair-new")
        b = await start(rig, "192.168.1.21")
        await rig.hold(3.0)
        r = await send_code(b, rig.code(), "B")
        assert r.json["state"] == "wait_approval"
        r = await b.post("/api/pair/finish")
        assert r.status == 409                                          # no finish before the confirm
        assert rig.core.phones.count() == 1
        assert not any(c.startswith("__Host-risha=") for c in r.set_cookies)
    scenario(t)


def test_a_third_phone_cannot_confirm():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await unlock(a)
        await a.post("/api/phones/pair-new")
        c = await start(rig, "192.168.1.22")
        await rig.hold(3.0)
        tag = (await send_code(c, rig.code(), "C")).json["tag"]
        aid = next(iter(x for x in rig.core.attempts.values() if x.tag == tag)).id
        await unlock(b)                                                  # B unlocks: A's unlock ends, the window too
        r = await b.post("/api/phones/approve", {"attempt": aid, "allow": True, "tag": tag})
        assert r.status == 409
        assert rig.core.phones.count() == 2
    scenario(t)


def test_window_ends_at_120_s_and_the_ring_goes_down():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        await a.post("/api/phones/pair-new")
        assert rig.mind.layer == "ring"
        await rig.tick(119)
        assert rig.core.state() == "WINDOW"
        await rig.tick(1)
        assert rig.core.state() == "IDLE" and rig.mind.layer is None
    scenario(t)


def test_hold_with_a_phone_paired_and_no_window_opens_no_pairing():
    async def t(rig):
        a = await pair_first(rig)
        await rig.tick(11)                                               # the paired sign is gone
        b = await start(rig, "192.168.1.21")
        await rig.hold(3.0)
        assert rig.core.code is None and rig.mind.left is None
        assert rig.mind.layer == "frame" and rig.mind.layer_text == "fingerprint"
        r = await send_code(b, "123456", "B")
        assert r.json == {"ok": False, "why": "wrong_code"}
        assert rig.core.phones.count() == 1
    scenario(t)


def test_every_paired_phone_is_told():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        await pair_later(rig, a, "B", "192.168.1.21")
        await unlock(a)
        c = await pair_later(rig, a, "C", "192.168.1.22")
        notes = (await a.get("/api/notices")).json
        paired = [n for n in notes if n["kind"] == "phone_paired"]
        assert [n["args"]["name"] for n in paired] == ["B", "C"]
        assert all(n["args"]["by"] == "A" for n in paired)
        assert ("layer", "frame", "phone_paired", C.SIGN_S) in rig.mind.eye_log
        assert sum(1 for l in rig.core.audit.lines() if l["kind"] == "pair_ok") == 3
    scenario(t)


def test_code_used_by_another_device_is_told():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        await a.post("/api/phones/pair-new")
        x = await start(rig, "192.168.1.40")
        y = await start(rig, "192.168.1.21")
        await rig.hold(3.0)
        code = rig.code()
        assert (await send_code(x, code, "Stranger")).json["state"] == "wait_approval"
        r = await send_code(y, code, "Mine")
        assert r.json == {"ok": False, "why": "used_code"}
    scenario(t)


def test_second_device_with_the_used_code_blocks_the_approval():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        await a.post("/api/phones/pair-new")
        x = await start(rig, "192.168.1.40")
        y = await start(rig, "192.168.1.21")
        await rig.hold(3.0)
        code = rig.code()
        tag = (await send_code(x, code, "Stranger")).json["tag"]
        await send_code(y, code, "Mine")
        w = (await a.get("/api/phones/waiting")).json
        assert w[0]["two_devices"] is True
        r = await a.post("/api/phones/approve", {"attempt": w[0]["attempt"], "allow": True, "tag": tag})
        assert r.status == 409 and r.json["why"] == "two_devices"
        assert (await x.get("/api/pair/state")).json["why"] == "two_devices"
        assert rig.core.phones.count() == 1
    scenario(t)


def test_used_code_in_no_phone_drops_the_unconfirmed_first_phone():
    async def t(rig):
        x = await start(rig, "192.168.1.40")
        y = await start(rig, "192.168.1.21")
        await rig.hold(3.0)
        code = rig.code()
        assert (await send_code(x, code, "Stranger")).json["state"] == "paired"
        assert (await send_code(y, code, "Mine")).json["why"] == "used_code"
        assert (await x.get("/api/session")).status == 401                # its pending entry was dropped
        assert rig.core.phones.count() == 0 and rig.core.state() == "NO_PHONE"
        assert any(l["kind"] == "pair_two_devices" for l in rig.core.audit.lines())
    scenario(t)


def test_approval_card_and_new_phone_show_the_same_tag():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        await a.post("/api/phones/pair-new")
        b = await start(rig, "192.168.1.21")
        await rig.hold(3.0)
        tag = (await send_code(b, rig.code(), "B")).json["tag"]
        assert len(tag) == 4 and set(tag) <= set(C.TAG_ALPHABET) and "I" not in tag and "O" not in tag
        assert (await b.get("/api/pair/state")).json["tag"] == tag
        w = (await a.get("/api/phones/waiting")).json
        assert w[0]["name"] == "B" and w[0]["address"] == "192.168.1.21" and w[0]["entered_at"]
        wrong = "ABCD" if tag != "ABCD" else "ABCE"
        r = await a.post("/api/phones/approve", {"attempt": w[0]["attempt"], "allow": True, "tag": wrong})
        assert r.status == 409 and r.json["why"] == "tag_wrong"
        r = await a.post("/api/phones/approve", {"attempt": w[0]["attempt"], "allow": True, "tag": tag})
        assert r.status == 200
    scenario(t)


@pytest.mark.parametrize("name", ["", "   ", "x" * 33, "Owner\u202ephone", "Owner\u200bphone", "a\nb", "\ue000",
                                  "OWNER PHONE"])
def test_name_with_format_characters_or_a_paired_name_refused(name):
    async def t(rig):
        a = await pair_first(rig, "Owner phone")
        await unlock(a)
        await a.post("/api/phones/pair-new")
        b = await start(rig, "192.168.1.21")
        await rig.hold(3.0)
        r = await send_code(b, rig.code(), name)
        assert r.status == 400 and r.json["why"].startswith("name_")
        assert rig.core.code_live()                                    # a refused name spends no code
    scenario(t)


def test_attempts_are_bounded():
    async def t(rig):
        made = 0
        statuses = []
        for i in range(20):
            ph = Phone(rig, f"192.168.2.{i + 1}")
            r = await ph.post("/api/pair/start")
            statuses.append(r.status)
            made += r.status == 200
        assert made == C.STARTS_ROBOT_MIN and statuses.count(429) == 10
        await rig.tick(61)
        for i in range(10):
            ph = Phone(rig, f"192.168.3.{i + 1}")
            await ph.post("/api/pair/start")
        await rig.tick(61)
        r = await Phone(rig, "192.168.4.1").post("/api/pair/start")
        assert r.status == 429                                         # 20 held: more than 16 never
        assert sum(1 for a in rig.core.attempts.values() if not a.finished) <= C.ATTEMPTS_HELD_MAX
    scenario(t)


def test_per_peer_limits_and_newcomer_refused():
    async def t(rig):
        p = "192.168.5.5"
        assert (await Phone(rig, p).post("/api/pair/start")).status == 200
        assert (await Phone(rig, p).post("/api/pair/start")).status == 200
        assert (await Phone(rig, p).post("/api/pair/start")).status == 429      # 2 live per peer
        await rig.tick(C.ATTEMPT_S)
        for i in range(3):
            assert (await Phone(rig, p).post("/api/pair/start")).status in (200, 429)
        await rig.tick(C.ATTEMPT_S)
        ok = 0
        for i in range(4):
            r = await Phone(rig, p).post("/api/pair/start")
            ok += r.status == 200
            await rig.tick(C.ATTEMPT_S + 1)
        assert ok == 4                                                   # spread out, each is allowed
        await rig.tick(61)
        ok = [(await Phone(rig, p).post("/api/pair/start")).status for _ in range(3)]
        assert ok.count(429) >= 1
        assert any(l["kind"] == "peer_limit" for l in rig.core.audit.lines())
    scenario(t)


def test_owner_attempt_is_never_pushed_out():
    async def t(rig):
        owner = await start(rig, "192.168.1.20")
        for i in range(30):
            await Phone(rig, f"192.168.6.{i + 1}").post("/api/pair/start")
            if i % 9 == 8:
                await rig.tick(61)
        assert (await owner.get("/api/pair/state")).json["state"] == "wait"
        await rig.hold(3.0)
        assert (await send_code(owner, rig.code(), "Owner")).json["state"] == "paired"
    scenario(t)


def test_lockout_shown_with_the_guessing_address():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        await a.post("/api/phones/pair-new")
        g = await start(rig, "192.168.1.66")
        await rig.hold(3.0)
        for i in range(5):
            await send_code(g, "abcdef", "G")
        notes = (await a.get("/api/notices")).json
        closed = [n for n in notes if n["kind"] == "pairing_closed"]
        assert closed and closed[0]["args"]["address"] == "192.168.1.66"
        assert ("layer", "frame", "pairing_closed", C.SIGN_S) in rig.mind.eye_log
        assert rig.core.state() == "LOCKED_OUT" and rig.core.window is None
    scenario(t)


def test_pending_first_phone_dropped_when_never_confirmed():
    async def t(rig):
        ph = await start(rig)
        await rig.hold(3.0)
        assert (await send_code(ph, rig.code(), "Owner")).json["state"] == "paired"
        assert rig.core.phones.count() == 0 and len(rig.core.phones.pending) == 1
        await rig.tick(C.PENDING_S + 1)
        assert len(rig.core.phones.pending) == 0 and rig.core.state() == "NO_PHONE"
        assert (await ph.get("/api/session")).status == 401
        assert any(l["kind"] == "pair_pending_dropped" for l in rig.core.audit.lines())
        assert not (rig.core.dir / "phones.json").exists() or rig.core.phones.count() == 0
        assert rig.mind.layer == "ring"
    scenario(t)


def test_pending_entry_becomes_real_on_its_first_request():
    async def t(rig):
        ph = await start(rig)
        await rig.hold(3.0)
        await send_code(ph, rig.code(), "Owner")
        assert not any(l["kind"] == "pair_ok" for l in rig.core.audit.lines())
        assert (await ph.get("/api/session")).status == 200
        assert rig.core.phones.count() == 1
        assert json.loads((rig.core.dir / "phones.json").read_text())["phones"][0]["name"] == "Owner"
        assert any(l["kind"] == "pair_ok" for l in rig.core.audit.lines())
    scenario(t)


def test_pending_entry_becomes_real_when_the_page_reloads():
    """Found by the real-browser check: after the code the page reloads `/`; that request carries the new cookie and
    is the phone's first request, so it confirms the entry and gets the paired page (DS12)."""
    async def t(rig):
        ph = await start(rig)
        await rig.hold(3.0)
        await send_code(ph, rig.code(), "Owner")
        r = await ph.get("/")
        page = r.raw.decode()
        assert r.status == 200 and 'id="home"' in page and 'id="unpaired"' not in page
        assert rig.core.phones.count() == 1 and not rig.core.phones.pending
        assert any(l["kind"] == "pair_ok" for l in rig.core.audit.lines())
    scenario(t)


def test_second_finish_refused():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        await a.post("/api/phones/pair-new")
        b = await start(rig, "192.168.1.21")
        await rig.hold(3.0)
        tag = (await send_code(b, rig.code(), "B")).json["tag"]
        aid = (await a.get("/api/phones/waiting")).json[0]["attempt"]
        await a.post("/api/phones/approve", {"attempt": aid, "allow": True, "tag": tag})
        saved = dict(b.cookies)
        assert (await b.post("/api/pair/finish")).status == 200
        r = await b.post("/api/pair/finish", cookies=saved)
        assert r.status in (401, 409)
        x = next(x for x in rig.core.attempts.values() if x.name == "B")
        assert rig.core.finish(x)[0] == 409                    # refused by the core too, not only by the cookie check
        assert len(rig.core.phones.pending) + rig.core.phones.count() == 2
    scenario(t)


def test_last_phone_cannot_be_removed():
    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        me = rig.core.phones.entries()[0]["id"]
        r = await a.post("/api/phones/remove", {"phone": me})
        assert r.status == 409 and r.json["why"] == "last_phone"
        assert rig.core.phones.count() == 1 and rig.core.state() == "IDLE"
    scenario(t)


def test_only_unpair_and_reset_remove_pairings():
    """RST-03: walk every route and every event; only remove and sign-out-all (a presence action) take an entry
    away; nothing returns the robot to NO_PHONE. Factory reset is stage S3."""
    from risha_setup.routes import ROUTES
    removers = {"/api/phones/remove", "/api/phones/sign-out-all"}

    async def t(rig):
        a = await pair_first(rig)
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await unlock(a)
        ids = {p["id"] for p in rig.core.phones.entries()}
        for r in ROUTES:
            if r.method == "POST" and r.path not in removers:
                await a.post(r.path, {})
            elif r.method == "GET":
                await a.get(r.path)
        for ev in ({"ev": "unlock_ended", "why": "deadline"}, {"ev": "ring_down", "why": "timeout"},
                   {"ev": "question_ended", "question": "0" * 16, "why": "timeout"},
                   {"ev": "crown", "held_s": 3.0, "started": rig.clock.mono(), "layer": None},
                   {"ev": "notice", "kind": "x", "text": "y", "ts": "z"}):
            rig.core.on_event(ev)
        await rig.settle()
        assert {p["id"] for p in rig.core.phones.entries()} == ids
    scenario(t)


def test_code_field_only_after_the_fingerprint_step():
    async def t(rig):
        ph = await start(rig)
        await rig.hold(3.0)
        r = await send_code(ph, rig.code(), "Owner", fp=False)
        assert r.status == 400 and r.json["why"] == "fingerprint_step"
        r = await ph.post("/api/pair/code", {"code": rig.code(), "name": "Owner", "fingerprint_checked": "true"})
        assert r.status == 400
        page = (await Phone(rig).get("/")).raw.decode()
        assert '<li id="step3" hidden>' in page and '<form id="code-form" hidden>' in page
        assert page.index('id="fp-check"') < page.index('id="code"')
        assert (await send_code(ph, rig.code(), "Owner")).json["state"] == "paired"
    scenario(t)


def test_phone_list_shows_when_and_by_what_each_was_paired():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        await pair_later(rig, a, "B", "192.168.1.21")
        lst = (await a.get("/api/phones")).json
        by = {p["name"]: p for p in lst}
        assert by["A"]["paired_by"] == "crown" and by["B"]["paired_by"] == "A"
        assert all(p["paired_at"] and p["last_used"] for p in lst)
        assert by["A"]["this"] is True and by["B"]["this"] is False
    scenario(t)


def test_holder_change_unpair_and_pairing_are_shown_on_the_eyes_and_told():
    async def t(rig):
        a = await pair_first(rig, "A")
        await rig.tick(11)
        await unlock(a)
        assert ("layer", "frame", "unlocked", C.SIGN_S) in rig.mind.eye_log
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await rig.tick(11)
        await unlock(b)
        assert ("layer", "frame", "unlock_moved", C.SIGN_S) in rig.mind.eye_log
        await rig.tick(11)
        await unlock(a)
        await rig.tick(11)
        assert "phone_paired" in [n["kind"] for n in (await a.get("/api/notices")).json]
        bid = next(p["id"] for p in rig.core.phones.entries() if p["name"] == "B")
        assert (await a.post("/api/phones/remove", {"phone": bid})).status == 200
        assert ("layer", "frame", "phone_removed", C.SIGN_S) in rig.mind.eye_log
        kinds = [n["kind"] for n in (await a.get("/api/notices")).json]
        for k in ("unlocked", "unlock_moved", "phone_removed"):
            assert k in kinds, (k, kinds)
        assert any(l["kind"] == "holder_change" for l in rig.core.audit.lines())
    scenario(t)


def test_notice_derived_from_the_store_survives_a_cut():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        await pair_later(rig, a, "B", "192.168.1.21")
        (rig.core.dir / "notices.jsonl").unlink()                   # the notice file is lost: the store still tells
        rig.restart()
        a2 = Phone(rig, a.peer)
        a2.cookies = dict(a.cookies)
        kinds = [(n["kind"], n["args"].get("name")) for n in (await a2.get("/api/notices")).json]
        assert ("phone_paired", "B") in kinds
    scenario(t)
