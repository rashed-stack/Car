"""Round 4, software engineer (persona/evals/round4/SOFTWARE.md): the brain side.

  step 1  the [state] line tells the model the truth about the robot: one test per field that flips the
          brain's real state and reads the line
  step 2  stop words inside ordinary sentences: the body stops exactly as before; only a pure stop command
          is the whole answer, anything else goes to the model with a stop note; the model cannot cancel it
  step 3  numbers as words for the voice (English and Arabic); screen text is not changed
  step 6  guests and skills: a shipped skill is open to a guest only if its header says `guest: open`
  step 7  an owner is never asked for something a guest may do

Every test here was run on the code before round 4 and failed there (SOFTWARE.md lists the counts).
New modules are imported inside the tests, so on the old code each test fails on its own.
"""
import asyncio
import datetime as _dt
import json
import re
import types
import warnings
from pathlib import Path

import pytest

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")

from fake_client import FakeClient  # noqa: E402

from risha_brain.app.stack import make_stack  # noqa: E402
from risha_brain.app.config import ROBOT_DIR, load_config  # noqa: E402
from risha_brain.voice.base import ConsoleTTS  # noqa: E402

PERSONA = ROBOT_DIR / "persona"


async def stack(tmp_path, scripts=(), *, persona_dir=None, time_of_day="10:30", **kw):
    FakeClient.scripts = list(scripts)
    FakeClient.instances = []
    FakeClient.connect_fails = False
    ref = [None]
    said = []
    s = await make_stack(memory_dir=str(tmp_path / "mem"), persona_dir=str(persona_dir or (tmp_path / "nopersona")),
                         tts=ConsoleTTS(out=said.append, simulate_time=False), client_factory=FakeClient.factory(ref),
                         time_of_day=time_of_day, connect_model=False, **kw)
    ref[0] = s.app
    await s.app.start()
    s.said = said
    return s


def run(coro, t=90):
    return asyncio.run(asyncio.wait_for(coro, t))


def fields(line: str) -> list[str]:
    assert line.startswith("[state] ")
    return line[len("[state] "):].split(" | ")


# =============================================================================== step 1: the state line

def test_state_line_mode_follows_the_policy(tmp_path):
    async def go():
        s = await stack(tmp_path)
        try:
            a = s.app.state_block()
            s.app.policy.mode = "owner"
            return a, s.app.state_block()
        finally:
            await s.close()
    a, b = run(go())
    assert "mode product" in fields(a) and "mode owner" in fields(b)


def test_state_line_role_follows_the_unlock(tmp_path):
    async def go():
        s = await stack(tmp_path)
        try:
            a = s.app.state_block()
            s.app.policy.unlock_owner("local_page")
            b = s.app.state_block()
            s.app.policy.lock()
            return a, b, s.app.state_block()
        finally:
            await s.close()
    a, b, c = run(go())
    assert "role guest" in fields(a) and "role owner" in fields(b) and "role guest" in fields(c)


def test_state_line_remote_session(tmp_path):
    async def go():
        s = await stack(tmp_path)
        try:
            p = s.app.policy
            out = [s.app.state_block()]
            p.unlock_owner("remote_control")
            p.start_remote_session("Sara")
            out.append(s.app.state_block())
            p.mark_disclosed()
            p.enable_remote_camera(hold_s=1.0)          # revision C (Q18): a crown hold after the announcement
            out.append(s.app.state_block())
            p.end_remote_session()
            out.append(s.app.state_block())
            return out
        finally:
            await s.close()
    a, b, c, d = run(go())
    assert "remote none" in fields(a) and "camera on" in fields(a)
    assert "remote session from Sara, not announced yet, remote camera off" in fields(b)
    assert "camera off (remote session, not enabled here)" in fields(b)
    assert "remote session from Sara, remote camera on" in fields(c) and "camera on" in fields(c)
    assert "remote none" in fields(d)


def test_state_line_spend_against_the_cap_and_the_warning(tmp_path):
    """An owner's turn (after verification V7, a guest's turn carries no amount: test_round4_fixes.py)."""
    async def go():
        s = await stack(tmp_path, owner=True)
        try:
            sp = s.app.policy.spend
            a = s.app.state_block()
            sp.add(sp.cap_usd * 0.5, "test")
            b = s.app.state_block()
            sp.add(sp.cap_usd * 0.35, "test")
            c = s.app.state_block()
            sp.add(sp.cap_usd * 0.2, "test")
            return a, b, c, s.app.state_block(), sp.cap_usd
        finally:
            await s.close()
    a, b, c, d, cap = run(go())
    assert f"spend ok USD 0.00 of {cap:g} this month" in fields(a)
    assert f"spend ok USD {cap * 0.5:.2f} of {cap:g} this month" in fields(b)
    assert f"spend warn USD {cap * 0.85:.2f} of {cap:g} this month, warning given" in fields(c)
    assert f"spend capped USD {cap * 1.05:.2f} of {cap:g} this month, warning given" in fields(d)


def test_state_line_spend_unknown_when_the_spend_file_is_unreadable(tmp_path):
    async def go():
        s = await stack(tmp_path)
        try:
            s.app.policy.spend.load_error = "ValueError: broken"
            return s.app.state_block()
        finally:
            await s.close()
    assert "spend unknown (counted as capped)" in fields(run(go()))


def test_state_line_quiet_hours(tmp_path):
    async def go():
        s = await stack(tmp_path, time_of_day="10:30")
        try:
            a = s.app.state_block()
            base = _dt.datetime.now()
            night = base.replace(hour=23, minute=10, second=0, microsecond=0).timestamp()
            s.app.policy.clock = lambda: night
            s.app.wall = lambda: _dt.datetime.fromtimestamp(night)
            return a, s.app.state_block()
        finally:
            await s.close()
    a, b = run(go())
    assert "quiet hours off" in fields(a) and "quiet hours on" in fields(b) and fields(b)[0].endswith("23:10")


def test_state_line_offline_and_back_online(tmp_path):
    async def go():
        s = await stack(tmp_path)
        try:
            out = [s.app.state_block()]
            s.app.online = False
            out.append(s.app.state_block())
            await s.app.connect(back_online=True)        # what the background probe does when the net is back
            out.append(s.app.state_block())
            out.append(s.app.state_block())
            return out
        finally:
            await s.close()
    a, b, c, d = run(go())
    assert "net online" in fields(a) and "net offline" in fields(b)
    assert "net back online" in fields(c) and "net online" in fields(d)


def test_state_line_held(tmp_path):
    async def go():
        s = await stack(tmp_path)
        try:
            a = s.app.state_block()
            await s.body.sim_input(bits=["GRIP_LEFT"])
            for _ in range(60):
                await asyncio.sleep(0.05)
                if s.body.state.held:
                    break
            b = s.app.state_block()
            await s.body.sim_input(bits=[])
            return a, b
        finally:
            await s.close()
    a, b = run(go())
    # fix round 5 (W5.4): the field is "in hands" now; "held" means only the hold on speech
    assert "in hands no" in fields(a) and "in hands yes" in fields(b)


def test_state_line_crest_and_camera(tmp_path):
    async def go():
        s = await stack(tmp_path)
        try:
            a = s.app.state_block()
            s.body.devices.crest.set("half")
            b = s.app.state_block()
            s.body.devices.crest.set("flat")
            return a, b, s.app.state_block()
        finally:
            await s.close()
    a, b, c = run(go())
    assert "crest up" in fields(a) and "camera on" in fields(a)
    assert "crest half" in fields(b) and "camera off (crest)" in fields(b)
    assert "crest flat" in fields(c) and "camera off (crest)" in fields(c)


def test_state_line_battery(tmp_path):
    async def go():
        s = await stack(tmp_path)
        try:
            a = s.app.state_block()
            await s.body.sim_input(battery_pct=12, battery_mV=10500)
            for _ in range(60):
                await asyncio.sleep(0.05)
                if s.body.state.battery_pct == 12:
                    break
            return a, s.app.state_block()
        finally:
            await s.close()
    a, b = run(go())
    assert re.search(r"\| battery \d+% \|", a) and "battery 12%" in fields(b)


def test_state_line_posture(tmp_path):
    async def go():
        s = await stack(tmp_path, owner=True)
        try:
            a = s.app.state_block()
            await s.body.posture("stand", owner_asked=True, driver="owner")
            return a, s.app.state_block()
        finally:
            await s.close()
    a, b = run(go())
    assert "posture sit" in fields(a) and "posture stand" in fields(b)


def test_state_line_says_unknown_when_the_brain_does_not_know():
    from risha_brain.app.state_line import build_state_line
    st = types.SimpleNamespace(link_up=False, posture="stand", battery_pct=80, held=False, crest="up", on_pad=False,
                               faults=(), body_type="glide")
    body = types.SimpleNamespace(state=st, devices=types.SimpleNamespace(crest=types.SimpleNamespace(position="up")))
    from risha_brain.policy import Policy
    pol = Policy(devices=body.devices)
    line = build_state_line(body, pol, now=_dt.datetime(2026, 12, 4, 14, 5), online=None)
    f = fields(line)
    # fix round 5 (W5.4): "in hands unknown" (was "held unknown")
    assert {"posture unknown", "battery unknown", "in hands unknown", "net unknown", "body link down"} <= set(f)
    assert "posture stand" not in f                    # the last frame is stale: never shown as true


def test_state_line_stop_note_and_typed_channel(tmp_path):
    async def go():
        s = await stack(tmp_path)
        try:
            return s.app.state_block(), s.app.state_block(stop_heard=True, channel="typed")
        finally:
            await s.close()
    a, b = run(go())
    assert not any(x.startswith("stopped") for x in fields(a)) and "typed" not in fields(a)
    # fix round 4 (R6): the field names the stop and that the body will not move in this turn
    assert any(x.startswith("stopped by a stop word") and "will not move this turn" in x for x in fields(b))
    assert "typed" in fields(b)


def test_state_line_is_short(tmp_path):
    """Round 4 reports the typical length; this guards it: one line, under 300 characters."""
    async def go():
        s = await stack(tmp_path)
        try:
            return s.app.state_block()
        finally:
            await s.close()
    line = run(go())
    assert "\n" not in line and len(line) < 300 and "role guest" in line and "mode product" in line


# =============================================================================== step 2: stop words

# (utterance, the body stops, the model is called). "Inside another word" cases follow the stop rule of
# review B02: an English stop word must be a whole word; fix round 4 (R4): an Arabic one may carry only و or ف
# joined in front, so "كبس" (press) no longer stops the body; "enough", "بس" and "يكفي" stop only when said
# alone or shouted (inside a sentence they mostly mean "sufficient", "but", "only"). While the body moves, any
# utterance holds it anyway (R1), so these sentences no longer need the list.
STOP_CASES = [
    # English: alone
    ("Stop", True, False), ("Stop!", True, False), ("stop.", True, False), ("Wait!", True, False),
    ("Enough.", True, False), ("Halt", True, False), ("Freeze!", True, False), ("Whoa!", True, False),
    ("Hold on", True, False), ("Hang on!", True, False), ("That's enough", True, False),
    # English: with the name, a polite word or punctuation
    ("Risha, stop!", True, False), ("Stop, Risha, please.", True, False), ("Please stop now", True, False),
    ("Wait a second", True, False), ("Stop it!", True, False), ("Okay stop", True, False),
    ("No, stop!", True, False), ("Hold on a sec", True, False), ("stop stop stop", True, False),
    # English: first, middle, last in an ordinary sentence
    ("Stop, what time is it?", True, True), ("Wait, who is at the door?", True, True),
    ("Enough, that's close enough", False, True), ("Hang on, what's the weather today?", True, True),
    ("Fair enough, tell me a joke", False, True), ("Yes and wait for me there", True, True),
    ("Can you please stop the music in the kitchen", True, True), ("I said that was enough for today", False, True),
    ("Tell me when to stop", True, True), ("Is it time to wait", True, True), ("Fair enough", False, True),
    ("No, wait, keep it.", True, True),
    # English: inside another word (no stop)
    ("Start the stopwatch", False, True), ("The waiter is here", False, True), ("That was unstoppable", False, True),
    ("He is a halter maker", False, True), ("Freezer door is open", False, True), ("hello there", False, True),
    # Gulf Arabic
    ("بس", True, False), ("قف", True, False), ("قف يا ريشة", True, False), ("خلاص بس", True, False),
    ("استنى", True, False), ("استنى لحظة", True, False), ("بس لو سمحت", True, False), ("وقف", True, False),
    ("بس كم الساعة؟", False, True), ("أبي قهوة بس بدون سكر", False, True), ("الحين بس", True, False),
    ("شغل الضوء بس", False, True), ("استنى شوي وقول لي الطقس", True, True),
    # standard Arabic
    ("توقف", True, False), ("توقف من فضلك", True, False), ("كفى", True, False), ("انتظر", True, False),
    ("انتظر، ما هو الطقس اليوم؟", True, True), ("توقف وأخبرني بالوقت", True, True), ("فقف", True, False),
    # after verification V2: أنتظر is also how انتظر is often written, and يكفي ("is enough") now carries
    # كفى with a joined letter, so both stop the body (a sit by mistake is the accepted price, review B02)
    ("لا أريد أن أنتظر", True, True), ("هذا يكفي للآن", False, True),
    # Arabic: the stop word inside another word
    ("بسيط جدا", False, True), ("كبس الزر", False, True), ("بسم الله", False, True),
    # mixed
    ("Risha بس", True, False), ("stop يا ريشة", True, False), ("Wait, كم الساعة؟", True, True),
    ("ريشة stop the music", True, True), ("بس tell me the time", False, True),
    # no stop word at all
    ("What time is it?", False, True), ("كم الساعة؟", False, True),
]


def _old_rule(text: str, d: dict) -> bool:
    """is_local_stop as it was before round 4 (review B02), copied verbatim: the body-stop rule must not move."""
    toks = re.findall(r"[^\W_]+(?:'[^\W_]+)?", text.lower())
    words = set(d["local_stop_words"])
    if any(t in words for t in toks):
        return True
    joined = " " + " ".join(toks) + " "
    if any(f" {p} " in joined for p in d.get("local_stop_phrases", [])):
        return True
    return any(not w.isascii() and any(t.endswith(w) and len(t) <= len(w) + 2 for t in toks) for w in words)


def test_stop_cases_cover_what_the_round_asks():
    assert len(STOP_CASES) >= 60
    ar = [c for c in STOP_CASES if re.search(r"[؀-ۿ]", c[0])]
    assert len(ar) >= 20


@pytest.mark.parametrize("text,stops,model", STOP_CASES)
def test_stop_word_body_stop_and_model_call(text, stops, model):
    from risha_brain.app.stop_words import has_stop_word, is_stop_only
    d = load_config(skills_dirs=[]).defaults
    new = has_stop_word(text, d)
    assert new == stops
    # (V2's "the rule may only add stops" no longer applies: fix round 4, R4 replaces it with the hold, R1)
    called = (not stops) or (not is_stop_only(text, d))
    assert called == model


def test_a_stop_word_in_a_sentence_stops_the_body_first_then_the_model_answers(tmp_path):
    async def go():
        s = await stack(tmp_path, [[("text", "Stopped. It's half past ten.")]], owner=True)
        try:
            await s.body.posture("stand", owner_asked=True, driver="owner")
            r = await s.app.hear("Hang on, what time is it?")
            for _ in range(60):
                if s.body.state.seated:
                    break
                await asyncio.sleep(0.05)
            kinds = [e["kind"] for e in s.app.events]
            return r, kinds, list(FakeClient.instances[0].prompts), s.body.state.posture
        finally:
            await s.close()
    r, kinds, prompts, posture = run(go())
    assert kinds.index("local_stop") < kinds.index("turn_start")          # the stop came first, without the model
    assert posture in ("sit", "tuck")
    assert len(prompts) == 1 and prompts[0].endswith("\nHang on, what time is it?")
    # fix round 4 (R2): the robot stood still (nothing was moving), so the turn is not restricted
    assert "stop word heard at rest; stop sent" in prompts[0].split("\n")[0]
    assert r.stop_first and r.local is None


def test_a_pure_stop_command_never_reaches_the_model(tmp_path):
    async def go():
        s = await stack(tmp_path, [[("text", "Should not be said.")]])
        try:
            out = [await s.app.hear(t) for t in ("Stop!", "Risha, hold on please.", "قف يا ريشة", "خلاص بس")]
            return out, len(FakeClient.instances[0].prompts)
        finally:
            await s.close()
    out, n = run(go())
    assert all(r.local == "stop" for r in out) and n == 0


def test_the_model_cannot_undo_the_stop(tmp_path):
    """After a stop word the model's motion tools are refused for that turn; the next utterance may move."""
    async def go():
        s = await stack(tmp_path, [
            [("tool", "body.go", {"distance_cm": 20}), ("tool", "body.posture", {"pose": "stand"}),
             ("tool", "body.express", {"name": "yes"}), ("text", "Stopped.")],
            [("tool", "body.posture", {"pose": "stand"}), ("text", "Standing.")]], owner=True)
        try:
            s.app.body_activity = lambda: ["go 20"]       # fix round 4 (R2): the body was moving when it was heard
            await s.app.hear("Wait, go forward again")
            del s.app.body_activity
            ev1 = [e for e in s.app.events if e["kind"] == "policy"]
            posture1 = s.body.state.posture
            await s.app.hear("Now stand up please")       # "stand" is no stop word
            ev2 = [e for e in s.app.events if e["kind"] == "policy"]
            return ev1, posture1, ev2, s.body.state.posture
        finally:
            await s.close()
    ev1, posture1, ev2, posture2 = run(go())
    denied = {e["tool"] for e in ev1 if e["decision"] == "deny"}
    # after verification V1: express (a body animation) is refused in that turn too
    assert denied == {"mcp__body__go", "mcp__body__posture", "mcp__body__express"} and posture1 == "sit"
    assert all("stop word" in e["reason"] for e in ev1)
    assert len(ev2) == len(ev1) and posture2 == "stand"


def test_the_stop_still_cancels_the_background_task(tmp_path):
    async def go():
        s = await stack(tmp_path, [[("tool", "mind.delegate", {"task": "watch the build", "label": "build"}),
                                    ("text", "On it.")],
                                   [("sleep", 10)],                 # the background worker's own client
                                   [("text", "Stopped. Nothing else.")]], owner=True)
        try:
            await s.app.hear("Watch the build for me")
            await asyncio.sleep(0.2)
            await s.app.hear("Stop, forget the build")      # (fix round 4: "Enough," inside a sentence is no stop)
            kinds = [e["kind"] for e in s.app.events]
            return kinds
        finally:
            await s.close()
    kinds = run(go())
    i = kinds.index("local_stop")
    # fix round 8 (W8.1): a listed stop word sends STOP first, and the stop cancels the background task before it
    # (B01); the hold follows (fix round 4 had the hold first, which made the STOP wait for the hold's HALT)
    assert "delegate_cancelled" in kinds[:i + 1] and kinds.index("delegate_cancelled") < i
    assert kinds.index("hold") > i
    assert "turn_start" in kinds[i:]


# =============================================================================== step 3: numbers as words

EN_CASES = [
    ("I have 2 cats.", "I have two cats."),
    ("It's 14:05 now.", "It's two oh five p.m. now."),
    ("Meet at 8:00.", "Meet at eight o'clock."),
    ("At 9:30 am", "At nine thirty a.m."),
    ("at 5 pm", "at five p.m."),
    ("Battery 76%.", "Battery seventy-six percent."),
    ("1,250 people", "one thousand two hundred fifty people"),
    ("It weighs 3.5 kg", "It weighs three point five kilograms"),
    ("Pi is 3.14", "Pi is three point one four"),
    ("$12.50 please", "twelve dollars and fifty cents please"),
    ("USD 4.20 of 30 this month", "four US dollars and twenty cents of thirty this month"),
    ("30 AED", "thirty dirhams"),
    ("€1 each", "one euro each"),
    ("3-5 km away", "three to five kilometres away"),
    ("10–20% off", "ten to twenty percent off"),
    ("22°C outside", "twenty-two degrees Celsius outside"),
    ("It is -3 degrees", "It is minus three degrees"),
    ("the 21st and the 3rd", "the twenty-first and the third"),
    ("1 m", "one metre"),
    ("2 m", "two metres"),
    ("5km", "five kilometres"),
    ("1000000 is a lot", "1000000 is a lot"),
    ("1,000,000 is a lot", "one million is a lot"),
    ("Year 2026.", "Year two thousand twenty-six."),
    ("Speed 40 km/h", "Speed forty kilometres per hour"),
    ("Wait 15 min", "Wait fifteen minutes"),
    ("about 0.5 m", "about zero point five metres"),
    ("99 bottles", "ninety-nine bottles"),
    ("101 dalmatians", "one hundred one dalmatians"),
    ("Room 12", "Room twelve"),
]
KEEP_CASES = [
    "Call +971 50 123 4567 now",
    "Call 050 123 4567",
    "Call 555-123-4567",
    "My PIN 4471 is secret",
    "The code is 0800",
    "Use code: 9921",
    "Go to www.example.com/page2",
    "Mail sara2@example.org",
    "See https://x.io/a/1",
    "Version v2.1 is out",
    "Install 1.2.3 today",
    "On 2026-12-04 we met",
    "Due 4/12",
    "A12 and 4K and mp3",
    "COVID-19 test",
    "Agent 007",
    "Order #4471",
    "Account 12345678",
    "At 10:30:15 exactly",
]
AR_CASES = [
    ("عندي 2 قطط", "عندي اثنان قطط"),
    ("البطارية 76%", "البطارية ستة وسبعون بالمئة"),
    ("البطارية ٧٦٪", "البطارية ستة وسبعون بالمئة"),
    ("الساعة 14:05", "الساعة أربعة عشر وخمس دقائق"),         # V6: خمس before دقائق
    ("الساعة 8:30", "الساعة ثمانية والنصف"),
    ("الساعة 8:15", "الساعة ثمانية والربع"),
    ("موعدك 9:00", "موعدك الساعة تسعة"),
    ("المسافة 3-5 كم", "المسافة من ثلاثة إلى خمسة كم"),
    ("المسافة 5 km", "المسافة خمسة كيلومتر"),
    ("عندي 1000 درهم", "عندي ألف درهم"),
    ("عندي 2000 درهم", "عندي ألفا درهم"),                     # V6: construct form before a noun
    ("عندي 3000 درهم", "عندي ثلاثة آلاف درهم"),
    ("الحرارة 22°C", "الحرارة اثنتان وعشرون درجة مئوية"),     # V6: درجة is feminine
    ("الوزن 3.5 kg", "الوزن ثلاثة فاصلة خمسة كيلوغرام"),
    ("السعر $12.50", "السعر اثنا عشر دولار وخمسون سنت"),
    ("المبلغ USD 30", "المبلغ ثلاثون دولار أمريكي"),
    ("المبلغ 30 AED", "المبلغ ثلاثون درهم"),
    ("عددهم 11", "عددهم أحد عشر"),
    ("عددهم 12", "عددهم اثنا عشر"),
    ("عددهم 100", "عددهم مئة"),
    ("عددهم 250", "عددهم مئتان وخمسون"),
    ("عددهم ١٥", "عددهم خمسة عشر"),
    ("السنة 2026", "السنة ألفان وستة وعشرون"),
    ("درجة -3", "درجة سالب ثلاثة"),
    ("رقمي +971 50 123 4567", "رقمي +971 50 123 4567"),
    ("الرمز 4471", "الرمز 4471"),
]


def _speakable():
    from risha_brain.voice.numbers import speakable
    return speakable


@pytest.mark.parametrize("text,want", EN_CASES + AR_CASES + [(k, k) for k in KEEP_CASES])
def test_numbers_become_words_for_the_voice(text, want):
    sp = _speakable()
    out = sp(text)
    assert out == want
    assert sp(out) == out                                 # running it twice changes nothing


def test_number_cases_cover_what_the_round_asks():
    assert len(EN_CASES) + len(AR_CASES) + len(KEEP_CASES) >= 60 and len(AR_CASES) >= 20


@pytest.mark.parametrize("lang", ["en", "ar"])
def test_number_words_read_back_to_the_number_0_to_9999(lang):
    from risha_brain.voice import numbers as nb
    to_words = nb.en_int if lang == "en" else nb.ar_int
    back = nb.en_words_to_int if lang == "en" else nb.ar_words_to_int
    sp = nb.speakable
    lead = "count " if lang == "en" else "العدد "
    for n in range(10000):
        w = to_words(n)
        assert back(w) == n, (n, w)
        spoken = sp(f"{lead}{n}")
        assert spoken == lead + w and back(spoken[len(lead):]) == n
        assert not re.search(r"\d", spoken)


def test_speech_is_voiced_with_words_but_the_screen_and_log_keep_the_digits(tmp_path):
    async def go():
        s = await stack(tmp_path, [[("text", "It's 14:05 and the battery is at 76%.")]])
        try:
            r = await s.app.hear("time and battery?")
            await s.app.speech_done()
            await asyncio.sleep(0.2)
            sp = [e for e in s.app.events if e["kind"] == "speech"]
            return r, sp, list(s.body.devices.speaker.spoken), list(s.said)
        finally:
            await s.close()
    r, sp, spoken, said = run(go())
    assert r.text == "It's 14:05 and the battery is at 76%."          # screen and transcript: unchanged
    assert sp[0]["text"] == "It's 14:05 and the battery is at 76%."
    assert sp[0]["voiced"] == "It's two oh five p.m. and the battery is at seventy-six percent."
    assert spoken[-1]["text"] == sp[0]["voiced"]
    assert said == ["Risha: " + sp[0]["voiced"]]


def test_the_say_tool_voices_numbers_as_words(tmp_path):
    async def go():
        s = await stack(tmp_path)
        try:
            r = await s.toolbox.call_tool("say", {"text": "Timer: 25 minutes."})
            return r, list(s.body.devices.speaker.spoken)
        finally:
            await s.close()
    r, spoken = run(go())
    assert not r.is_error and spoken[-1]["text"] == "Timer: twenty-five minutes."


# =============================================================================== step 6: guests and skills

def test_only_skills_whose_header_says_guest_open_are_open_to_a_guest(tmp_path):
    if not (PERSONA / "skills").is_dir():
        pytest.skip("persona package not present")

    async def go():
        s = await stack(tmp_path, persona_dir=PERSONA)
        try:
            p = s.app.policy
            names = [sk.name for sk in s.app.persona.skills]
            guest = {n: p.decide("mcp__mind__skill", {"name": n}).behavior for n in names}
            tool = {n: (await s.app._skill_tool({"name": n}))["is_error"] for n in names}
            p.unlock_owner("local_page")
            owner = {n: p.decide("mcp__mind__skill", {"name": n}).behavior for n in names}
            return guest, tool, owner
        finally:
            await s.close()
    guest, tool, owner = run(go())
    assert guest == {"agent-concierge": "deny", "focus-keeper": "deny", "home-control": "allow",
                     "house-messenger": "deny", "morning-brief": "deny", "wind-down": "deny"}
    assert {n for n, err in tool.items() if not err} == {"home-control"}
    assert set(owner.values()) == {"allow"}


def test_a_guest_open_header_counts_only_for_a_shipped_skill(tmp_path):
    from risha_brain.app.persona import find_skills
    shipped, owner = tmp_path / "shipped", tmp_path / "owner"
    for d in (shipped, owner):
        (d / f"x-{d.name}").mkdir(parents=True)
        (d / f"x-{d.name}" / "SKILL.md").write_text(f"---\nname: x-{d.name}\ndescription: test skill for guests\n"
                                                     "guest: open\n---\nbody\n")
    (shipped / "closed-one").mkdir()
    (shipped / "closed-one" / "SKILL.md").write_text("---\nname: closed-one\ndescription: test skill\n---\nbody\n")
    sk = find_skills([owner, shipped], trusted=[shipped], approved=None)
    assert {s.name: s.guest_open for s in sk} == {"x-owner": False, "x-shipped": True, "closed-one": False}


# =============================================================================== step 7: owner never asked for a guest's thing

def test_an_owner_is_never_asked_for_what_a_guest_may_do(tmp_path):
    async def go():
        s = await stack(tmp_path)
        try:
            p = s.app.policy
            # revision C (Q25): comfort rows of the owner's table, the guest switch on; a call that names no device
            # (light_turn_on {} in revision B) is unclassed now, so it names the desk lamp
            p.house_table = {"light.desk_lamp": {"class": "comfort"}, "light.ceiling": {"class": "comfort"},
                             "climate.living_room": {"class": "comfort"}}
            p.guest_house_allowed = True
            calls = [("mcp__homeassistant__turn_on", {"entity": "light.desk_lamp"}),
                     ("mcp__homeassistant__turn_off", {"entity": "light.ceiling"}),
                     ("mcp__homeassistant__light_turn_on", {"entity_id": "light.desk_lamp"}),
                     ("mcp__home_assistant__set_temperature", {"entity_id": "climate.living_room", "temperature": 22}),
                     ("mcp__timers__set_timer", {"minutes": 5}), ("mcp__clock__now", {})]
            guest = [p.decide(t, a).behavior for t, a in calls]
            p.unlock_owner("local_page")
            owner = [p.decide(t, a).behavior for t, a in calls]
            security = [p.decide(t, a).behavior for t, a in [("mcp__homeassistant__turn_on", {"entity": "lock.front"}),
                                                             ("mcp__homeassistant__unlock", {})]]
            return guest, owner, security
        finally:
            await s.close()
    guest, owner, security = run(go())
    assert guest == ["allow"] * 6
    assert owner == ["allow"] * 6                      # before round 4: "ask" for every one of them
    assert security == ["ask", "ask"]                  # locks still need the owner (revision C: the phone)
