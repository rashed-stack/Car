"""Round 4, fix round 2, after the second independent check (persona/evals/round4/SOFTWARE-verdicts-2.md).

  N1, N2  the stop rule is built from stems and grammar (data/stop_stems.json): every Arabic stop stem said to
          a man, a woman, two people or a group, with و or ف in front, with the name, with vowel marks, on a
          Persian or Urdu keyboard; Arabic in Latin letters; English stop phrases and stretched spellings.
          A pure stop in any of these forms never reaches the model; the robot ends where it stopped.
  N4      a number to call stays as digits; "between 3-5 pm" says "and"; no double full stop
  N5      the spoken spend warning has the dollar amount only when the owner is the speaker
  N6      in the stop turn places may only be listed; a refused offline move is said in plain words
  3b      the first offline answer is one sentence of at most 15 words, in the person's language
  3c      at the spend cap simple body commands still work (no model, no cost); the cap sentence says the owner
          can raise the cap

Every test here fails on the code as it was before this fix round, except the guards named in their docstring.
"""
import asyncio
import json
import statistics
import time
import warnings
from pathlib import Path

import pytest

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")

from fake_client import FakeClient  # noqa: E402

from risha_brain.app.config import load_config  # noqa: E402
from risha_brain.app.stack import make_stack  # noqa: E402
from risha_brain.app.stop_words import has_stop_word, is_stop_only  # noqa: E402
from risha_brain.voice.base import ConsoleTTS  # noqa: E402
from risha_brain.voice.numbers import speakable  # noqa: E402

DATA = Path(__file__).resolve().parent / "data"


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


def run(coro, t=120):
    return asyncio.run(asyncio.wait_for(coro, t))


def defaults():
    return load_config(skills_dirs=[]).defaults


async def _never():
    return False


def spoken(s):
    return [e["text"] for e in s.app.events if e["kind"] == "speech"]


# =============================================================================== N1, N2: the stop table
# Written by hand from the grammar, not read from the stem file: each stem to a man, a woman, two people and a
# group where the dialect has the form, in standard, Gulf, Levantine and Egyptian everyday use.

AR_FORMS = [
    "قف", "قفي", "قفا", "قفوا", "قفن",                               # stop! (standard)
    "توقف", "توقفي", "توقفا", "توقفوا", "توقفن",                     # stop!
    "أوقف", "أوقفي", "أوقفوا", "اوقف", "اوقفي", "اوقفوا",            # stop! (Gulf)
    "وقّف", "وقّفي", "وقّفوا", "وقفي", "وقفوا",                      # stop / stand still (Gulf, Levantine)
    "اقف", "اقفي", "اقفوا",                                          # stop (Egyptian)
    "انتظر", "انتظري", "انتظرا", "انتظروا", "انتظرن", "إنتظري",      # wait! (standard)
    "انطر", "انطري", "انطروا",                                       # wait! (Gulf)
    "استنى", "استنا", "استني", "استنوا",                             # wait! (Levantine, Egyptian, Gulf)
    "اصبر", "اصبري", "اصبروا",                                       # hold on!
    "مهلاً", "مهلك", "مهلكم",                                        # easy, wait
    "كفى", "كفاك", "كفاكم", "كفاية", "كفايه", "يكفي",                # enough
    "بس", "بسك", "بسكم",                                             # enough
    "خلاص", "خلص",                                                   # that's it
    "لحظة", "لحظه",                                                  # one moment
    "مكانك", "مكانكِ", "مكانكم",                                      # stay where you are
    "لا تتحرك", "لا تتحركي", "لا تتحركا", "لا تتحركوا", "لا تتحركن", "ما تتحرك", "ما تتحركي",   # do not move
    "ماتتحركش", "ماتتحركيش", "ماتتحركوش", "متتحركش",                 # do not move (Egyptian)
    "اثبت", "اثبتي", "اثبتوا",                                       # hold still
    "ستوب",                                                          # stop, the English word in Arabic letters
]
PERSIAN_KEYBOARD = ["کفی", "توقفی", "قفی", "انتظری", "مکانک", "وگف", "مكانچ", "بسچ", "ستوب"]
LATIN = ["khalas", "khalaas", "5alas", "bas", "waqef", "wagef", "wagif", "wa2ef", "istanna", "stanna", "lahza",
         "la7za", "kifaya"]
ENGLISH = ["stop", "wait", "enough", "hold on", "hang on", "hold up", "halt", "freeze", "whoa", "stay still",
           "stay there", "don't move", "do not move", "dont move", "don’t move", "cut it out", "stooop", "waaait",
           "Stoooop", "WAAAIT", "Enoughhh", "whoaaa"]

AR_TEMPLATES = ["{w}", "ريشة {w}", "{w} يا ريشة", "{w}، شو صار؟", "يا ريشة {w} الحين لو سمحت", "قلت لك {w}",
                "و{w}", "ف{w}", "{m}"]
AR_PURE = {"{w}", "ريشة {w}", "{w} يا ريشة", "يا ريشة {w} الحين لو سمحت", "و{w}", "ف{w}", "{m}"}
EN_TEMPLATES = ["{w}", "Risha, {w}!", "{w}, Risha.", "{w}! what are you doing?", "hey, {w} right now", "I said {w}"]
EN_PURE = {"{w}", "Risha, {w}!", "{w}, Risha.", "hey, {w} right now"}


def _marked(w: str) -> str:
    """The form with vowel marks: a fatha after the first letter and a sukun at the end."""
    return w[0] + "َ" + w[1:] + "ْ"


# Fix round 4 (R4): these stop only when said alone (with the name or a polite word), or shouted ("Enough!");
# inside a sentence they mostly mean something else ("but", "done", "sufficient", "your place"). بطّل was taken
# out of the list ("يا بطل" is said to children every day). While the body moves, any utterance holds it (R1).
ALONE_ONLY = {"كفاية", "كفايه", "يكفي", "بس", "خلاص", "خلص", "مكانك", "مكانكِ", "مكانكم", "khalas", "khalaas", "5alas",
              "bas", "kifaya", "enough", "Enoughhh", "مکانک", "مكانچ"}
SHOUTED = {"enough", "Enoughhh"}


def _table():
    rows = []
    for w in AR_FORMS + PERSIAN_KEYBOARD:
        for t in AR_TEMPLATES:
            if w in ALONE_ONLY and t not in AR_PURE:
                continue
            rows.append((t.format(w=w, m=_marked(w)), t in AR_PURE))
    for w in LATIN + ENGLISH:
        for t in EN_TEMPLATES:
            if w in ALONE_ONLY and t not in EN_PURE and not (w in SHOUTED and t.startswith("{w}!")):
                continue
            rows.append((t.format(w=w), t in EN_PURE))
    return rows


STOP_TABLE = _table()


def test_n1_the_stop_table_is_large_enough():
    """Guard: the table holds at least 400 utterances."""
    assert len(STOP_TABLE) >= 400 and len({u for u, _ in STOP_TABLE}) >= 400


def test_n1_n2_every_form_of_every_stem_stops_the_body():
    d = defaults()
    missed = [u for u, _pure in STOP_TABLE if not has_stop_word(u, d)]
    assert not missed, f"{len(missed)} of {len(STOP_TABLE)} missed, e.g. {missed[:12]}"


def test_n1_n2_a_stop_alone_or_with_the_name_is_a_pure_stop():
    d = defaults()
    wrong = [u for u, pure in STOP_TABLE if pure and not is_stop_only(u, d)]
    assert not wrong, f"{len(wrong)} not pure, e.g. {wrong[:12]}"


NOT_PURE = [
    "توقفي وتعالي هنا", "قفوا، شو هذا الصوت؟", "انتظري، كم الساعة؟", "استنوا شوي، وين المفتاح؟", "بس، شغلي النور",
    "خلاص، اقري لي الرسايل", "لحظة، مين على الباب؟", "مكانك، أبي أصورك", "لا تتحركي، فيه شي على راسك",
    "اوقفي ورجعي لقاعدتك", "كفاية، قولي لي نكتة", "اصبروا، العشا جاهز؟", "وقفوا، وين رايحين؟", "انطري، وش هذا؟",
    "ماتتحركيش، هصورك", "يكفي، شو الجو بكرة؟", "بطلي ورجعي هنا", "اثبتي، الكاميرا شغالة؟", "ستوب، كم بطاريتك؟",
    "قفي هناك وشغلي الموسيقى", "توقفوا يا عيال وتعالوا العشا", "انتظروا، أبي أسألكم سؤال", "خلص، شو بعدين؟",
    "مهلك، وين رايحة؟", "کفی، بس قولي الوقت",
    "khalas, what time is it?", "wagef and look at me", "istanna, where are my keys?", "bas, play some music",
    "lahza, who is at the door?", "wa2ef, what was that noise?", "kifaya, tell me a joke",
    "Hold up, what time is it?", "Don't move, there's a spider on you", "Stay still while I take a photo",
    "Stay there and tell me the weather", "Cut it out and come here", "Stooop, what are you doing?",
    "Waaait, did you lock the door?", "Whoa, what was that?", "Freeze, I want to take a picture",
    "Halt and tell me your battery", "Enough, read me my messages", "Hang on, who's coming to dinner?",
    "Stop and turn on the kitchen light", "Wait, go back to the kitchen", "Hold on, set a timer for ten minutes",
    "Do not move, the cat is behind you", "dont move, I'm cleaning the floor", "Stop, what's the date today?",
    "Wait a second, what did you say?", "Enough jokes, what's the news?", "Fair enough, let's do it",
    "Don't stop the music", "Hold up the sign for me", "I can't wait for the weekend",
    "Stop by the kitchen on your way", "The bus stop is near", "We have enough milk", "Stay there until dinner is ready",
    "لا تتوقفي عن الغناء", "بس الأكل بارد", "خلص الحليب",
]
# Fix round 4 (R4): these no longer stop by the list (their stop word is now a stop only alone, or was removed);
# said while the body moves, they hold it like any other utterance (R1)
NO_LONGER_STOPS = {"بس، شغلي النور", "خلاص، اقري لي الرسايل", "مكانك، أبي أصورك", "كفاية، قولي لي نكتة",
                   "يكفي، شو الجو بكرة؟", "بطلي ورجعي هنا", "خلص، شو بعدين؟", "khalas, what time is it?",
                   "bas, play some music", "kifaya, tell me a joke", "Enough, read me my messages",
                   "Enough jokes, what's the news?", "Fair enough, let's do it", "We have enough milk",
                   "لا تتوقفي عن الغناء", "بس الأكل بارد", "خلص الحليب"}


def test_n1_n2_a_stop_with_more_words_is_not_a_pure_stop():
    """Sentences that hold a stop word and something else: the body stops, and the rest goes to the model."""
    d = defaults()
    assert len(NOT_PURE) >= 60
    wrongly_pure = [u for u in NOT_PURE if is_stop_only(u, d)]
    missed = [u for u in NOT_PURE if not has_stop_word(u, d) and u not in NO_LONGER_STOPS]
    assert not wrongly_pure and not missed, (wrongly_pure, missed)
    assert not any(has_stop_word(u, d) for u in NO_LONGER_STOPS)


@pytest.mark.parametrize("text", ["Start the stopwatch", "The waiter is coming", "unstoppable", "The freezer is open",
                                  "بسيط", "مبسوط", "وقفة", "توقفت السيارة", "كفاءة", "هل تتحرك؟", "مكان جميل",
                                  "Stöp", "tomorrow"])
def test_n1_words_that_only_contain_a_stop_stem_still_do_not_stop(text):
    """Guard (passes before and after): the stems are whole words, not pieces of words. (Fix round 3: "stoop" and
    "bass guitar" were taken out of this list on purpose: "stoop" is a typed "stop" and "bass" is بس typed in
    Latin letters (verifier 3, W3.4 and W3.5); a missed stop is not acceptable, a stop by mistake costs a sit.)"""
    assert not has_stop_word(text, defaults())


def test_n1_the_check_on_5000_characters_stays_under_5_ms():
    """The body stop is not delayed: the whole check on a 5,000-character input, best of 15 runs (so that a busy
    machine does not fail the test), stays under 5 ms."""
    d = defaults()
    cases = ["كيف حالك اليوم يا صديقي " * 220, "hello world " * 420, "خلااااااص ستوووووب " * 270, "ووو " * 1250]
    for c in cases:
        c = c[:5000]
        best = min(_timed(has_stop_word, c, d) for _ in range(15))
        assert best < 5.0, (c[:20], best)


def _timed(fn, *a):
    t0 = time.perf_counter()
    fn(*a)
    return (time.perf_counter() - t0) * 1000


def test_n1_false_stops_on_ordinary_home_sentences_stay_as_measured():
    """Guard: the price of the stop rule, measured on 150 English and 150 Arabic ordinary home sentences with no
    wish to stop (tests/data/ordinary_home_sentences.json): at most 12 and 9 stop the body (SOFTWARE.md)."""
    corpus = json.loads((DATA / "ordinary_home_sentences.json").read_text(encoding="utf-8"))
    d = defaults()
    assert len(corpus["english"]) == 150 and len(corpus["arabic"]) == 150
    en = [s for s in corpus["english"] if has_stop_word(s, d)]
    ar = [s for s in corpus["arabic"] if has_stop_word(s, d)]
    assert len(en) <= 12 and len(ar) <= 9, (en, ar)


@pytest.mark.parametrize("text", ["توقفي يا ريشة", "لا تتحركوا", "Hold up!", "khalas", "Stooop!", "انتظري",
                                  "کفی", "مكانكم"])
def test_n1_n2_a_pure_stop_in_a_new_form_never_reaches_the_model(text, tmp_path):
    async def go():
        s = await stack(tmp_path, [[("text", "Should not be said.")]])
        try:
            r = await s.app.hear(text)
            return r, len(FakeClient.instances[0].prompts)
        finally:
            await s.close()
    r, n = run(go())
    assert r.local == "stop" and n == 0


@pytest.mark.parametrize("text", ["توقفي", "توقفوا", "انتظروا يا ريشة", "قفي، شو هذا؟"])
def test_n1_driving_robot_told_to_stop_in_the_feminine_or_plural_ends_where_it_stopped(text, tmp_path):
    """The verifier's app test: the robot drives 1 m; the person says a feminine or plural stop. The stand-in
    model would drive again if asked; the robot must end where it stopped."""
    go = ("tool", "body.go", {"distance_cm": 100, "turn_deg": 0, "pace": "normal"})

    async def main():
        s = await stack(tmp_path, [[go, ("text", "Going.")], [go, ("text", "OK.")]], owner=True)
        try:
            await s.body.posture("stand", owner_asked=True, driver="owner")
            t1 = s.app.submit("Go forward one metre")
            await asyncio.sleep(1.0)
            x_said = s.body.state.x_mm
            await s.app.hear(text)
            await asyncio.sleep(0.2)
            x_stopped = s.body.state.x_mm
            try:
                await asyncio.wait_for(t1, 10)
            except Exception:  # noqa: BLE001
                pass
            await asyncio.sleep(4)
            kinds = [e["kind"] for e in s.app.events]
            return "local_stop" in kinds, x_said, x_stopped, s.body.state.x_mm
        finally:
            await s.close()
    stopped, x_said, x_stopped, x_end = run(main())
    assert stopped
    assert x_end - x_stopped < 30, f"went on {x_end - x_stopped:.0f} mm after {text!r}"
    assert x_end - x_said < 150


# =============================================================================== N4: numbers

N4_CASES = [
    ("Call 999 now.", "Call 999 now."),
    ("Call 911.", "Call 911."),
    ("Ambulance: 998", "Ambulance: 998"),
    ("dial 112", "dial 112"),
    ("Call the police on 999.", "Call the police on 999."),
    ("اتصل على 997", "اتصل على 997"),
    ("اطلبي 999", "اطلبي 999"),
    ("الإسعاف 997", "الإسعاف 997"),
    ("between 3-5 pm", "between three and five pm"),
    ("Meet me at 14:05.", "Meet me at two oh five p.m."),
    ("It is 21:30.", "It is nine thirty p.m."),
    ("The fire is 3 metres away.", "The fire is three metres away."),
    ("I'll call you in 5 minutes.", "I'll call you in five minutes."),
]


@pytest.mark.parametrize("text,want", N4_CASES)
def test_n4_numbers_to_call_stay_digits_and_ranges_read_well(text, want):
    assert speakable(text) == want
    assert speakable(speakable(text)) == speakable(text)


# =============================================================================== N5: the spoken spend warning

@pytest.mark.parametrize("owner", [False, True])
def test_n5_the_spoken_spend_warning_has_an_amount_only_for_the_owner(owner, tmp_path):
    async def go():
        s = await stack(tmp_path, owner=owner)
        try:
            sp = s.app.policy.spend
            sp.add(sp.cap_usd * 0.85, "test")
            await s.app.speech_done()
            return [x for x in spoken(s) if "model budget" in x]
        finally:
            await s.close()
    said = run(go())
    assert len(said) == 1 and "85 percent" in said[0]
    assert ("USD" in said[0]) == owner, said


# =============================================================================== N6: places, plain words

def test_n6_in_the_stop_turn_places_may_only_be_listed(tmp_path):
    async def go():
        s = await stack(tmp_path, owner=True)
        try:
            p = s.app.policy
            p.stop_hold = True
            out = {op: p.decide("mcp__body__places", {"op": op, "name": "desk"}).behavior
                   for op in ("list", "name_here", "forget")}
            p.stop_hold = False
            out["after"] = p.decide("mcp__body__places", {"op": "name_here", "name": "desk"}).behavior
            return out
        finally:
            await s.close()
    out = run(go())
    # fix round 4 (R3): only tools that move the body are refused in that turn; naming or forgetting a place
    # does not move it, so it follows the usual rules (the owner may)
    assert out["list"] == "allow" and out["name_here"] == "allow" and out["forget"] == "allow"
    assert out["after"] != "deny"


def test_n6_offline_after_a_stop_a_refused_move_is_said_in_plain_words(tmp_path):
    async def go():
        s = await stack(tmp_path, owner=True)
        try:
            s.app.online = False
            s.app.net_probe = _never
            x0 = s.body.state.x_mm
            s.app.body_activity = lambda: ["go 20"]   # fix round 4 (R2): it was moving when it heard "Wait"
            r = await s.app.hear("Wait, come here")
            return r, s.body.state.x_mm - x0
        finally:
            await s.close()
    r, moved = run(go())
    assert r.local == "offline" and abs(moved) < 5
    assert "stop word" not in r.text and "until the person" not in r.text
    assert r.text == "I've stopped; ask me again to move; I'm offline, but simple things still work."


# =============================================================================== 3b: the first offline answer

@pytest.mark.parametrize("text,want_start", [
    ("Can you put the heating on in the living room?", "I'm offline and can't do that"),
    ("Any new emails from work since this morning?", "I'm offline and can't do that"),
    ("sit down please", "Sitting; I'm offline"),
    ("set a timer for five minutes", "Timer set for 5 minutes; I'm offline"),
    ("شغلي التدفئة في الصالة", "أنا بدون إنترنت ولا أقدر"),
    ("تعالي هنا يا ريشة", "ها أنا هنا؛ أنا بدون إنترنت"),
])
def test_3b_the_first_offline_answer_is_one_short_sentence_in_the_persons_language(text, want_start, tmp_path):
    async def go():
        s = await stack(tmp_path, owner=True)
        try:
            s.app.online = False
            s.app.net_probe = _never
            s.body.devices.microphones.set_voice(30, 0.4)
            r = await s.app.hear(text)
            await s.app.speech_done()
            return r, spoken(s), len(FakeClient.instances[0].prompts) if FakeClient.instances else 0
        finally:
            await s.close()
    r, said, prompts = run(go())
    assert r.local == "offline" and prompts == 0
    assert said == [r.text], said                       # one sentence said, nothing before it
    assert r.text.startswith(want_start), r.text
    assert len(r.text.split()) <= 15 and r.text.count(".") <= 1, r.text


# =============================================================================== 3c: at the spend cap

def test_3c_at_the_cap_simple_body_commands_still_work_without_the_model(tmp_path):
    from risha_brain.app.session import SPEND_CAP_TEXT

    async def go():
        s = await stack(tmp_path, [[("text", "Should not be said.")]], owner=True)
        try:
            sp = s.app.policy.spend
            sp.add(sp.cap_usd * 1.05, "test")
            r1 = await s.app.hear("Stand up.")
            posture = s.body.state.posture
            r2 = await s.app.hear("What's in the news today?")
            r3 = await s.app.hear("Remember this: buy oat milk")
            return r1, posture, r2, r3, len(FakeClient.instances[0].prompts), list(s.reflex.queued_notes)
        finally:
            await s.close()
    r1, posture, r2, r3, prompts, notes = run(go())
    assert r1.local == "spend_cap" and r1.text == "Standing." and posture == "stand"
    assert r2.text == SPEND_CAP_TEXT and "owner can raise it" in SPEND_CAP_TEXT
    assert len(SPEND_CAP_TEXT.split()) <= 15
    assert r3.text == SPEND_CAP_TEXT and notes == []      # a note waits for the model, which is capped too
    assert prompts == 0
