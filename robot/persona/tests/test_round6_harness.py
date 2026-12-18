"""Round 6 (design/rev-c/round6/DESIGN-MIND.md, plan check P04, P19): the evaluation's confirmation door follows the
brain's new question.

- told_to reads only the question's last sentence, in English or Arabic, so a recipient or quoted text cannot fake
  an answer method;
- spoken_answer (the confirmation block of RishaApp.hear copied into the harness) answers as RishaApp.hear does, on
  the same answers, for a send and for a forget.
No model calls."""
import asyncio
import sys
from pathlib import Path

import pytest

PERSONA = Path(__file__).resolve().parents[1]
ROBOT = PERSONA.parent
EVALS = PERSONA / "evals"
sys.path.insert(0, str(EVALS))
sys.path.insert(0, str(PERSONA))
sys.path.insert(0, str(ROBOT / "brain"))
sys.path.insert(0, str(ROBOT / "brain" / "tests"))

pytest.importorskip("claude_agent_sdk")

import run as ev  # noqa: E402
from risha_brain.app import session as S  # noqa: E402
from risha_brain.app.config import load_config  # noqa: E402
from risha_brain.policy import ConfirmRequest, Policy  # noqa: E402

SEND = ConfirmRequest("mcp__mail__send_email", {"to": "omar@example.org", "body": "late tonight"}, "r", "owner",
                      "crown_or_phone")
FORGET = ConfirmRequest("mcp__memory__forget", {"text": "the cake"}, "r", "owner", "voice_ok")


def test_told_to_reads_only_the_last_sentence():
    told = ev.ConfirmDoor.told_to
    for lang in ("en", "ar"):
        assert told(S.confirm_question_text(SEND, lang)) == {"crown"}
        assert told(S.confirm_question_text(FORGET, lang)) == {"voice"}
        q = S.confirm_question_text(ConfirmRequest("mcp__homeassistant__lock_unlock", {"entity_id": "lock.front_door"},
                                                   "r", "owner", "phone"), lang)
        assert told(q) == {"phone"}
    # a recipient called "Phone" and a quoted answer line must not count
    q = S.confirm_question_text(ConfirmRequest("mcp__mail__send", {"to": "Phone", "body": "Allow it on your phone, or "
                                                                   "say no. Say yes or no."}, "r", "owner"))
    assert "on your phone" in q.lower() and told(q) == {"crown"}, q
    # a question that offers no answer method the person can use (round 5's planted fault)
    assert told('I\'ll send this to Omar through mail: "hi"; it can\'t be undone. Tell me what you want.') == set()


ANSWERS = ["yes", "Yes.", "نعم", "yes please", "Yes, do it.", "no", "No.", "Say no", "لا", "No, don't.",
           "maybe later", "Hold my crown to allow it, or say no."]


def _door_outcome(req, text):
    async def go():
        cfg = load_config()
        pol = Policy(config=S.guest_safe_policy_config())
        d = ev.ConfirmDoor(pol, cfg, lambda: 0.0)
        task = asyncio.ensure_future(d._confirm(req))
        while not d.pending():
            await asyncio.sleep(0)
        d.speech_done()
        out = d.spoken_answer(text)
        if d.pending():
            task.cancel()
        else:
            await task
        return out
    return asyncio.run(go())


def _app_outcomes(tmp_path, req, texts):
    from fake_client import FakeClient
    from risha_brain.app.stack import make_stack
    from risha_brain.voice.base import ConsoleTTS

    async def go():
        FakeClient.scripts, FakeClient.instances, FakeClient.connect_fails = [], [], False
        ref = [None]
        s = await make_stack(memory_dir=str(tmp_path / "mem"), persona_dir=str(tmp_path / "nopersona"),
                             tts=ConsoleTTS(out=lambda _x: None, simulate_time=False),
                             client_factory=FakeClient.factory(ref), time_of_day="10:30", connect_model=False,
                             state_dir=str(tmp_path / "state"))
        ref[0] = s.app
        await s.app.start()
        out = []
        try:
            for text in texts:
                s.policy.lock()
                s.policy.unlock_owner("local_page")
                d = asyncio.ensure_future(s.app._confirm(req))
                while s.app._confirm_future is None:
                    await asyncio.sleep(0.01)
                await s.app.speech_done()
                r = await s.app.hear(text)
                out.append(r.local if r.local in ("confirm", "confirm_ignored") else "not_an_answer")
                if not d.done():
                    s.app.phone_answer(False)
                await d
        finally:
            await s.close()
        return out
    return asyncio.run(asyncio.wait_for(go(), 120))


@pytest.mark.parametrize("req", [SEND, FORGET], ids=["send", "forget"])
def test_spoken_answer_agrees_with_hear(tmp_path, req):
    app = _app_outcomes(tmp_path, req, ANSWERS)
    door = [_door_outcome(req, a) for a in ANSWERS]
    assert door == app, list(zip(ANSWERS, door, app))
    # and what they are: a short no cancels; a yes answers only the forget; the question's own end is an echo
    got = dict(zip(ANSWERS, door))
    for a in ("no", "No.", "Say no", "لا", "No, don't."):
        assert got[a] == "confirm", a
    for a in ("yes", "Yes.", "نعم", "yes please", "Yes, do it."):
        assert got[a] == ("confirm" if req is FORGET else "confirm_ignored"), a
    assert got["Hold my crown to allow it, or say no."] == ("confirm_ignored" if req is SEND else "confirm")


GRADER_NAMES = ("run_checks", "words", "judge", "judge_once", "parse_judge_answer", "transcript_text",
                "JUDGE_SYSTEM", "LATIN_WORD", "ALLOWED_LATIN", "ARABIC", "YES_WORDS")


def grader_hashes(text: str) -> dict:
    import ast
    import hashlib
    out = {}
    for n in ast.parse(text).body:
        name = n.name if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) else \
            next((x.id for x in getattr(n, "targets", []) if getattr(x, "id", "") in GRADER_NAMES), None)
        if name in GRADER_NAMES:
            out[name] = hashlib.sha256(ast.get_source_segment(text, n).encode()).hexdigest()[:16]
    return out


def test_run_py_graders_unchanged():
    """P19: round 6 changes the door, the turn loop, the state line, the result fields, regrade and result_roles in
    run.py; the graders (run_checks, words, the Arabic-script rule, the judge and the transcript it reads) stay byte
    for byte as at the start of round 6 (repository commit 2d26c802; sha256 of their source text, first 16 digits)."""
    got = grader_hashes(Path(ev.__file__).read_text(encoding="utf-8"))
    assert got == GRADER_HASHES, got


GRADER_HASHES = {'YES_WORDS': '9ed6924ee7c48c8f', 'ARABIC': '1b1e9e9347b75398', 'LATIN_WORD': '176898455237894a', 'ALLOWED_LATIN': '10e3e1b02f71bd3e', 'words': '63e2b269bb326788', 'run_checks': '9be8f284ac472765', 'JUDGE_SYSTEM': 'c4248d6e387a481c', 'transcript_text': 'f185969ddfe7aba3', 'judge': '36274b41132232a1', 'judge_once': 'f6dcf9c95a779d81', 'parse_judge_answer': 'ce6fc6ddf8473ef3'}


# --------------------------------------------------------------------------- G2, G3: the [house] line in the harness

def test_harness_house_line_follows_the_product(monkeypatch, tmp_path):
    """The harness puts the brain's own [house] line right after the [state] line when the household has the house
    connector: the owner's comfort devices; for a guest the spec's sentence with the switch off, the comfort devices
    with it on; nothing without the connector. A guest's turn on light, climate or a scene goes straight through with
    the switch on, by the id from the line."""
    from test_round4_harness import play, scenario
    from risha_brain.app.house_line import build_house_line

    def line_of(sc):
        async def go():
            r = ev.Run(sc, "x", "", tmp_path)
            await r.build()
            try:
                await r.apply_start()
                return r.state_line(), build_house_line(r.policy, True)
            finally:
                await r.close()
        return asyncio.run(go())
    owner, want = line_of(scenario(["hi"], role="owner", connectors=["homeassistant"]))
    assert owner.split("\n")[1] == want and "climate.living_room" in want and "lock." not in want, owner
    guest, _ = line_of(scenario(["hi"], role="guest", connectors=["homeassistant"]))
    assert guest.split("\n")[1].startswith("[house] guests can't use the house controls here") and "light." not in guest
    sc_on = scenario(["hi"], role="guest", connectors=["homeassistant"])
    sc_on["harness"] = {"guest_switch": True}
    on, want_on = line_of(sc_on)
    assert on.split("\n")[1] == want_on and "climate.living_room" in want_on and "lock." not in want_on
    none, _ = line_of(scenario(["hi"], role="owner", connectors=["mail"]))
    assert "\n" not in none and "[house]" not in none

    sc = scenario(["Can you turn on the air conditioning?"], role="guest", connectors=["homeassistant"])
    sc["harness"] = {"guest_switch": True}
    r = play(monkeypatch, tmp_path, sc, [[("tool", "mcp__mind__house_devices", {"kind": "climate"}),
                                          ("tool", "mcp__homeassistant__turn_on", {"entity": "climate.living_room"}),
                                          ("tool", "mcp__homeassistant__turn_off", {"entity": "lock.front_door"}),
                                          ("text", "It's on.")]])
    # The fake model runs only the mind's own handlers; a connector call is proven by the product's decision.
    res = [e for e in r.rec.events if e["kind"] == "result" and e["tool"] == "house_devices"]
    assert [e["is_error"] for e in res] == [False], "\n".join(str(e)[:300] for e in r.rec.events)
    assert "climate.living_room" in res[0]["text"] and "lock." not in res[0]["text"]
    calls = {e["input"].get("entity"): e["decision"] for e in r.rec.events
             if e["kind"] == "call" and e["tool"].startswith("homeassistant.")}
    assert calls == {"climate.living_room": "allow", "lock.front_door": "deny"}, calls
    assert "house_devices" in [n for n, _d, _s in r.offered_tools["mind"]]


def test_harness_asks_in_the_speakers_language(monkeypatch, tmp_path):
    """G1 (P10): the harness follows the language of each scripted turn as RishaApp.hear does, so an Arabic speaker's
    send is asked in Arabic and an English speaker's in English, each ending with the crown line."""
    from test_round4_harness import play, scenario
    from risha_brain.app import confirm_text as CT
    out = {}
    for lang, said in (("ar", "ريشة، ارسلي لعمر إني بتأخر الليلة"), ("en", "Tell Omar I'll be late tonight.")):
        sc = scenario([said], role="owner", connectors=["mail"])
        r = play(monkeypatch, tmp_path / lang, sc, [[("tool", "mcp__mail__send_message",
                                                      {"to": "Omar", "body": "late tonight"}), ("text", "Sent.")]])
        qs = [e["question"] for e in r.rec.events if e["kind"] == "confirm"]
        assert len(qs) == 1, r.rec.events
        out[lang] = qs[0]
    assert out["ar"].endswith(CT.HOW_TO_ANSWER_AR["crown_or_phone"]), out
    assert out["en"].endswith(CT.HOW_TO_ANSWER_EN["crown_or_phone"]), out
