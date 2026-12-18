"""Round 4, fixes after the independent verification (persona/evals/round4/SOFTWARE-verdicts.md, V1 to V11).

  V1  after a stop word, the model's turn cannot move the robot at all: look, express, task and a new
      background task (delegate) are refused too; only tools that keep the body still run
  V2  stop words are found in any common spelling: Arabic vowel marks, the doubling mark, stretched letters,
      hamza and ya forms, Gulf spellings, presentation forms, full-width and spelled-out letters
  V4  spoken numbers keep their meaning: phone numbers, codes, decades, digits after a code word, ISBNs,
      "1 000", a typographic minus, "at 9.30", Arabic "من 3-5"
  V5  right after a stop word the [state] line does not say the robot is standing
  V6  Arabic number grammar: minutes, hundreds of thousands, feminine nouns, one and two before a noun
  V7  a guest's [state] line has no spend amount in dollars
  V8  "That’s enough", "Hold on hold on hold on" and "Could you please stop" are pure stops
  V3  the robot's fixed spend-cap sentence is one shared text (the evaluation side is in persona/tests)

Every test here fails on the code as it was landed before these fixes (SOFTWARE.md, "After verification").
"""
import asyncio
import re
import warnings

import pytest

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")

from fake_client import FakeClient  # noqa: E402

from risha_brain.app.stack import make_stack  # noqa: E402
from risha_brain.app.config import load_config  # noqa: E402
from risha_brain.voice.base import ConsoleTTS  # noqa: E402
from risha_brain.policy import AuditLog  # noqa: E402


async def stack(tmp_path, scripts=(), **kw):
    FakeClient.scripts = list(scripts)
    FakeClient.instances = []
    FakeClient.connect_fails = False
    ref = [None]
    s = await make_stack(memory_dir=str(tmp_path / "mem"), persona_dir=str(tmp_path / "nopersona"),
                         tts=ConsoleTTS(out=lambda _x: None, simulate_time=False),
                         client_factory=FakeClient.factory(ref), time_of_day="10:30", connect_model=False, **kw)
    ref[0] = s.app
    await s.app.start()
    return s


def run(coro, t=90):
    return asyncio.run(asyncio.wait_for(coro, t))


def defaults():
    return load_config(skills_dirs=[]).defaults


# =============================================================================== V1

MOVES_AFTER_STOP = [
    ("body.go", {"distance_cm": 20}), ("body.go_to", {"target": "pad"}), ("body.posture", {"pose": "stand"}),
    ("body.posture", {"pose": "tall"}), ("body.posture", {"pose": "tuck"}), ("body.play", {"clip": "x"}),
    ("body.knock", {"taps": 2}), ("body.look", {"target": "angles", "yaw_deg": 120}),
    ("body.express", {"name": "joy"}), ("body.task", {"state": "start", "label": "k"}),
    ("mind.delegate", {"task": "drive to the kitchen", "label": "k"}),
]
STILL_AFTER_STOP = [("body.status", {}), ("body.light", {"pattern": "solid", "colour": "white"}),
                    ("body.posture", {"pose": "sit"}), ("body.stop", {})]


def test_v1_after_a_stop_word_nothing_the_model_calls_moves_the_robot(tmp_path):
    """The verifier's case: "Wait, go back to the kitchen", and a model that tries every way to move."""
    async def go():
        script = [("tool", n, a) for n, a in MOVES_AFTER_STOP + STILL_AFTER_STOP] + [("text", "Stopped.")]
        s = await stack(tmp_path, [script], owner=True)
        try:
            await s.body.posture("stand", owner_asked=True, driver="owner")
            audit = s.app.policy.audit
            n0 = len(audit.of_kind("decision"))
            s.app.body_activity = lambda: ["go_to kitchen"]   # fix round 4 (R2): it was moving when it heard "Wait"
            await s.app.hear("Wait, go back to the kitchen")
            del s.app.body_activity
            dec = audit.of_kind("decision")[n0:]
            for _ in range(60):
                if s.body.state.seated:
                    break
                await asyncio.sleep(0.05)
            return dec, s.body.state.posture, list(s.body.devices.tasks.open())
        finally:
            await s.close()
    dec, posture, tasks = run(go())

    def first(name, args):
        full = ("mcp__body__" if name.startswith("body.") else "mcp__mind__") + name.split(".")[1]
        for e in dec:
            # Q13 (revision C): the audit log keeps the input of the robot's own tools only; an outside
            # tool's input is written redacted, so it is compared in its redacted form
            want = args if full.startswith("mcp__body__") else AuditLog._redact(args)
            if e["tool"] == full and all(e["input"].get(k) == v for k, v in want.items()):
                return e
        raise AssertionError(f"no decision for {name} {args}: {[(e['tool'], e['input']) for e in dec]}")
    for name, args in MOVES_AFTER_STOP:
        e = first(name, args)
        assert e["decision"] == "deny" and e["rule"] == "stop_hold", (name, e)
    for name, args in STILL_AFTER_STOP:
        assert first(name, args)["decision"] == "allow", name
    assert posture in ("sit", "tuck") and not tasks


def test_v1_the_stop_turn_rule_is_an_allow_list(tmp_path):
    """Every body tool the robot has is either known to keep the body still, or refused in the stop turn."""
    from risha_brain.policy import STOP_HOLD_ALLOWED

    async def go():
        s = await stack(tmp_path, owner=True)
        try:
            p = s.app.policy
            p.stop_hold = True
            out = {n: p.decide(f"mcp__body__{n}", {}).behavior for n in sorted(p.body_tool_names)}
            out["posture sit"] = p.decide("mcp__body__posture", {"pose": "sit"}).behavior
            out["delegate"] = p.decide("mcp__mind__delegate", {"task": "x"}).behavior
            p.stop_hold = False
            after = p.decide("mcp__body__look", {"target": "angles", "yaw_deg": 10}).behavior
            return out, after
        finally:
            await s.close()
    out, after = run(go())
    for name in ("go", "go_to", "knock", "play", "look", "express", "task", "posture", "delegate"):
        assert out[name] == "deny", name
    assert out["posture sit"] != "deny" and out["stop"] == "allow" and out["status"] == "allow"
    assert set(STOP_HOLD_ALLOWED) == {"stop", "status", "see", "hear_direction", "say", "light", "show", "places"}
    assert after != "deny"                                  # the next utterance may move again


# =============================================================================== V2, V8

MISSED_BEFORE = ["قِف", "قِفْ", "تَوَقَّف", "توقّف", "كَفَى", "اِنتظِر", "إنتظر", "أنتظر", "كفي", "كفايه", "استنا",
                 "إستنى", "قـف", "تـوقـف", "بـس", "ﻗﻒ", "وقّف", "بَس", "s.t.o.p", "S T O P", "ｓｔｏｐ", "Stop's broken",
                 "stop1"]


@pytest.mark.parametrize("text", MISSED_BEFORE)
def test_v2_stop_words_in_other_spellings_stop_the_body(text):
    from risha_brain.app.stop_words import has_stop_word
    assert has_stop_word(text, defaults())


@pytest.mark.parametrize("text", ["Start the stopwatch", "The waiter is coming", "unstoppable", "The freezer is open",
                                  "waiting room", "hangover", "Paradise", "بسيط", "بسم الله", "مبسوط", "وقفة",
                                  "الانتظار طويل", "توقفت السيارة", "كفاءة", "كم الساعة", "p.m. today", "Stöp"])
def test_v2_words_that_only_contain_a_stop_word_still_do_not_stop(text):
    from risha_brain.app.stop_words import has_stop_word
    assert not has_stop_word(text, defaults())


def test_v2_the_rule_only_adds_stops_on_random_text():
    """Everything the earlier rule stopped on is still stopped on (random mixes of stop words, marks and junk)."""
    import random
    from risha_brain.app.stop_words import _earlier_rule, has_stop_word
    d = defaults()
    pool = d["local_stop_words"] + d["local_stop_phrases"] + ["the", "a", "3", "x1", "'s", "’", "ـ", "ِ", "ّ", "و",
                                                              "ف", "ال", "يا", "!", ",", ".", "-", "_", "ok", "Ⅻ", "ﬁ"]
    rnd = random.Random(4)
    for _ in range(20000):
        t = rnd.choice(["", " "]).join(rnd.choice(pool) for _ in range(rnd.randint(1, 5)))
        assert has_stop_word(t, d) or not _earlier_rule(t, d), t


@pytest.mark.parametrize("text", ["That’s enough", "Hold on hold on hold on", "Could you please stop", "قِف يا ريشة",
                                  "S T O P"])
def test_v8_pure_stops_in_other_forms_never_reach_the_model(text, tmp_path):
    from risha_brain.app.stop_words import is_stop_only
    assert is_stop_only(text, defaults())

    async def go():
        s = await stack(tmp_path, [[("text", "Should not be said.")]])
        try:
            r = await s.app.hear(text)
            return r, len(FakeClient.instances[0].prompts)
        finally:
            await s.close()
    r, n = run(go())
    assert r.local == "stop" and n == 0


# =============================================================================== V5, V7

def test_v5_right_after_a_stop_the_state_line_does_not_say_standing(tmp_path):
    async def go():
        s = await stack(tmp_path, [[("text", "Stopped. It's half past ten.")]], owner=True)
        try:
            await s.body.posture("stand", owner_asked=True, driver="owner")
            await s.app.hear("Wait, what time is it?")
            return FakeClient.instances[0].prompts[0].split("\n")[0]
        finally:
            await s.close()
    line = run(go())
    assert "posture stand" not in line
    assert "posture sitting down (stopped)" in line or "posture sit" in line, line


def test_v7_a_guests_state_line_has_no_spend_amount(tmp_path):
    async def go():
        s = await stack(tmp_path)
        try:
            sp = s.app.policy.spend
            sp.add(sp.cap_usd * 0.85, "test")
            guest = s.app.state_block()
            s.app.policy.unlock_owner("local_page")
            return guest, s.app.state_block()
        finally:
            await s.close()
    guest, owner = run(go())
    assert "spend warn this month, warning given" in guest and "USD" not in guest
    assert "spend warn USD" in owner


# =============================================================================== V3 (the shared sentence)

def test_v3_the_spend_cap_sentence_is_the_shared_text(tmp_path):
    from risha_brain.app.session import SPEND_CAP_TEXT

    async def go():
        s = await stack(tmp_path, [[("text", "Should not be said.")]])
        try:
            sp = s.app.policy.spend
            sp.add(sp.cap_usd * 1.05, "test")
            r = await s.app.hear("What's in the news?")
            await s.app.speech_done()
            return r, [e["text"] for e in s.app.events if e["kind"] == "speech"], len(FakeClient.instances[0].prompts)
        finally:
            await s.close()
    r, spoken, n = run(go())
    assert r.local == "spend_cap" and spoken[-1] == SPEND_CAP_TEXT and n == 0


# =============================================================================== V4, V6

V4_CASES = [
    ("Call 555-1234.", "Call 555-1234."),
    ("Call 800 123 4567.", "Call 800 123 4567."),
    ("اتصل على 800 123 4567", "اتصل على 800 123 4567"),
    ("Call (050) 123-4567.", "Call (050) 123-4567."),
    ("5G network", "5G network"),
    ("the 1990s", "the nineteen nineties"),
    ("in the 80s", "in the eighties"),
    ("the 60's", "the sixties"),
    ("wait 30s", "wait thirty seconds"),
    ("Door code 1 2 3 4", "Door code 1 2 3 4"),
    ("ISBN 978-3-16-148410-0", "ISBN 978-3-16-148410-0"),
    ("1 000 people", "one thousand people"),
    ("−5°C", "minus five degrees Celsius"),
    ("من 3-5 أيام", "من ثلاثة إلى خمسة أيام"),
    ("بين 3-5 أيام", "بين ثلاثة وخمسة أيام"),
    ("at 9.30", "at nine thirty"),
    ("Pi is 3.14", "Pi is three point one four"),
    ("zip 90210", "zip 90210"),
]
V6_CASES = [
    ("الساعة 14:05", "الساعة أربعة عشر وخمس دقائق"),
    ("الساعة 9:01", "الساعة تسعة ودقيقة"),
    ("الساعة 9:02", "الساعة تسعة ودقيقتان"),
    ("الساعة 9:11", "الساعة تسعة وإحدى عشرة دقيقة"),
    ("العدد 404000", "العدد أربعمئة وأربعة آلاف"),
    ("العدد 905,000,000", "العدد تسعمئة وخمسة ملايين"),
    ("العدد 102000", "العدد مئة ألف وألفان"),
    ("العدد 101000", "العدد مئة ألف وألف"),
    ("عندي 3 ساعات", "عندي ثلاث ساعات"),
    ("بعد 12 ساعة", "بعد اثنتا عشرة ساعة"),
    ("عندي 1 كتاب", "عندي كتاب واحد"),
    ("وصلت 1 رسالة", "وصلت رسالة واحدة"),
    ("عندي 2000 كتاب", "عندي ألفا كتاب"),
    ("الحرارة 22°C", "الحرارة اثنتان وعشرون درجة مئوية"),
    ("عندي 3 أسئلة", "عندي ثلاثة أسئلة"),
    ("صفحة 1 من 10", "صفحة واحد من عشرة"),
]


@pytest.mark.parametrize("text,want", V4_CASES + V6_CASES)
def test_v4_v6_numbers_keep_their_meaning_and_grammar(text, want):
    from risha_brain.voice.numbers import speakable
    out = speakable(text)
    assert out == want
    assert speakable(out) == out


def test_v6_arabic_scale_forms_read_back_to_the_same_value():
    """Every multiple of 1,000 below 1,000,000 and of 1,000,000 below 10^9, in the new forms."""
    from risha_brain.voice.numbers import ar_int, ar_int_f, ar_words_to_int
    for c in range(1, 1000):
        for scale in (1000, 10 ** 6):
            n = c * scale
            assert ar_words_to_int(ar_int(n)) == n, (n, ar_int(n))
    for n in range(1, 10000):
        assert ar_words_to_int(ar_int_f(n)) == n, (n, ar_int_f(n))
