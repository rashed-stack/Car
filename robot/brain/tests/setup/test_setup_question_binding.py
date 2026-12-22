"""Round 7, stage S1, the SET-UP SIDE of a phone answer (design 3.3, 3.4, decision 3, CH-24): setupd shows the
question only to the unlock holder and forwards the answer with its question id and the phone; the brain re-checks
it all (its side is built in part B and gets its own tests in this file then)."""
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


def test_question_shown_only_to_the_holder():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await unlock(a)
        rig.mind.ask(phone_text="Send the message to the plumber? Hold my crown to allow it, or say no.")
        await rig.settle()
        q = (await a.get("/api/question")).json
        assert q["phone_text"] == "Send the message to the plumber? Hold my crown to allow it, or say no."
        assert (await a.get("/api/session")).json["question"] is True
        r = await b.get("/api/question")
        assert r.status == 403 and r.json["why"] == "not_unlocked"
        assert (await b.get("/api/session")).json["question"] is False
    scenario(t)


def test_answer_from_a_phone_that_does_not_hold_the_unlock_is_refused():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        b = await pair_later(rig, a, "B", "192.168.1.21")
        await unlock(a)
        qid = rig.mind.ask()
        await rig.settle()
        r = await b.post("/api/question/answer", {"question": qid, "allow": True})
        assert r.status == 403
        assert not [x for x in rig.link.sent if x[0] == "answer"]
        assert rig.mind.question is not None
    scenario(t)


def test_answer_after_the_unlock_ended_is_refused():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        qid = rig.mind.ask(seconds=3600)
        await rig.settle()
        await rig.tick(1801, step=60)
        r = await a.post("/api/question/answer", {"question": qid, "allow": True})
        assert r.status == 403 and rig.mind.question is not None
    scenario(t)


def test_a_late_answer_for_another_question_approves_nothing():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        q1 = rig.mind.ask()
        await rig.settle()
        rig.mind.end_question()
        q2 = rig.mind.ask()
        await rig.settle()
        r = await a.post("/api/question/answer", {"question": q1, "allow": True})
        assert r.status == 409 and r.json["why"] == "stale_question"
        assert rig.mind.question["question"] == q2 and rig.mind.answers == []
        sent = [x for x in rig.link.sent if x[0] == "answer"]
        assert sent == [("answer", {"question": q1, "allow": True, "phone": rig.core.phones.entries()[0]["id"]})]
        line = [l for l in rig.core.audit.lines() if l["kind"] == "answer_sent"][-1]
        assert line["ok"] is False and line["why"] == "stale_question"
    scenario(t)


def test_answer_after_the_window_is_refused_and_shown_expired():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        qid = rig.mind.ask(seconds=30)
        await rig.settle()
        await rig.tick(31)
        q = (await a.get("/api/question")).json
        assert q is None or q["left_s"] == 0
        r = await a.post("/api/question/answer", {"question": qid, "allow": True})
        assert r.status == 409 and r.json["why"] == "no_question"
    scenario(t)


def test_audit_line_says_which_phone_answered():
    async def t(rig):
        a = await pair_first(rig, "A")
        await unlock(a)
        qid = rig.mind.ask()
        await rig.settle()
        r = await a.post("/api/question/answer", {"question": qid, "allow": False})
        assert r.status == 200
        line = [l for l in rig.core.audit.lines() if l["kind"] == "answer_sent"][-1]
        assert line["phone"] == rig.core.phones.entries()[0]["id"] and line["allow"] is False
        assert rig.mind.answers[-1][2] == line["phone"]
    scenario(t)
