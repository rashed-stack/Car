"""Round 4, fix round 3, after the third independent check (persona/evals/round4/SOFTWARE-verdicts-3.md).

  W3.1-W3.5  the stop rule: every Arabic stop stem for a man, a woman, two people and a group, with the Gulf and
             Levantine endings ين and ون after لا or ما ("لا تتحركين"), "stay where you are" (ضل محلك, خليك هنا),
             Arabic typed in Latin letters for a woman or a group (wa2fi, stanni, la tit7arak), English "stand still",
             "stay right there", "quit it", and stretched or misspelled forms (sstop, stoop, stahp, w8, enuf, stayyy).
             A pure stop in these forms never reaches the model; the driving robot ends where it stopped.
  W3.6       offline or at the cap, a move that ends at a table edge is said truthfully (how far, and why)
  W3.7       offline, an Arabic stop inside a sentence ("توقفي وتعالي هنا") gets the same answer as the English one
  W3.8       a warning given after the cap was passed in one step says "all of", not "103 percent"
  W3.9       every number of "Call 999 or 112" stays as digits
  W3.10      "خلج مكانج" and "خلك مكانك" are pure stops (no model call)

Every test here fails on the code as it was before this fix round, except the guards named in their docstring.
"""
import asyncio
import json
import re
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


# =============================================================================== W3.1-W3.5: the stop table
# Written by hand from the grammar, not read from the stem file. For each stem: to a man, a woman, two people
# and a group (standard, Gulf, Levantine and Egyptian everyday use).

AR_STEMS = {
    "قف": ["قف", "قفي", "قفا", "قفوا"],                                         # stop! (standard)
    "توقف": ["توقف", "توقفي", "توقفا", "توقفوا"],                               # stop!
    "أوقف": ["أوقف", "أوقفي", "أوقفا", "أوقفوا"],                               # stop! (Gulf)
    "وقّف": ["وقّف", "وقّفي", "وقّفا", "وقّفوا"],                               # stop / stand still (Gulf, Levantine)
    "انتظر": ["انتظر", "انتظري", "انتظرا", "انتظروا"],                          # wait!
    "انتظرني": ["انتظرني", "انتظريني", "انتظروني"],                             # wait for me!
    "استنى": ["استنى", "استني", "استنوا", "استناني"],                           # wait! (Levantine, Egyptian, Gulf)
    "اصبر": ["اصبر", "اصبري", "اصبرا", "اصبروا"],                               # hold on!
    "تمهل": ["تمهل", "تمهلي", "تمهلا", "تمهلوا"],                               # slow down!
    "كفى": ["كفى", "كفاك", "كفاكي", "كفاكم"],                                   # enough (of you)!
    "يكفي": ["يكفي"],                                                           # that's enough
    "كفاية": ["كفاية", "كفايه"],                                                # enough!
    "بس": ["بس", "بسك", "بسج", "بسكم"],                                         # enough!
    "خلاص": ["خلاص", "خلص"],                                                    # that's it
    "لحظة": ["لحظة"],                                                           # one moment
    "مكانك": ["مكانك", "مكانكِ", "مكانج", "مكانكم"],                             # stay where you are
    "محلك": ["محلك", "محلكِ", "محلكم", "محلكن"],                                 # stay where you are (Levantine)
    "لا تتحرك": ["لا تتحرك", "لا تتحركي", "لا تتحركين", "لا تتحركا", "لا تتحركوا", "لا تتحركون"],   # do not move
    "ما تتحرك": ["ما تتحرك", "ما تتحركي", "ما تتحركين", "ما تتحركوا", "ما تتحركون"],              # do not move (Gulf)
    "لا تقرب": ["لا تقرب", "لا تقربي", "لا تقربين", "لا تقربوا", "لا تقربون"],                     # do not come closer
    "لا تمشي": ["لا تمشي", "لا تمشين", "لا تمشوا", "لا تمشون"],                                  # do not walk on
    "لا تروح": ["لا تروح", "لا تروحي", "لا تروحين", "لا تروحوا"],                                # do not go
    "ماتتحركش": ["ماتتحركش", "ماتتحركيش", "ماتتحركوش"],                         # do not move (Egyptian)
    "ضل محلك": ["ضل محلك", "ضلي محلك", "ضلوا محلكن", "ضلوا محلكم"],            # stay where you are (Levantine)
    "خليك هنا": ["خليك هنا", "خليكي هنا", "خليكم هنا", "خلج هني"],             # stay here (Gulf)
    "ضل هون": ["ضل هون", "ضلي هون", "ضلوا هون"],                                # stay here (Levantine)
    "خليك ثابت": ["خليك ثابت", "خليكي ثابتة", "خليكم ثابتين"],                  # stay still
    "اثبت": ["اثبت", "اثبتي", "اثبتوا"],                                         # hold still
}
# Fix round 4 (R4): بطّل ("يا بطل" is said to children every day) and هد (mostly "calm down" / "knock down") were
# taken out of the list; so were "bs", "bass", "pause", "stoop" and "sstop" (letter folding read them as stops).
# Also کافی (كافي typed on a Persian keyboard; كافي mostly means "sufficient"), and "waitt" and "haalt": a doubled
# letter is no longer folded away (only runs of three or more are). While the body moves, any utterance holds it (R1).
PERSIAN_KEYBOARD = ["کفی", "توقفی", "مکانک", "وگف", "لا تتحرکین", "ستووب"]
LATIN = ["khalas", "5alas", "bas", "wa2ef", "wa2fi", "wagif", "wagfi", "waqfi", "wa2fu", "ogfi", "2ef",
         "2efi", "efi", "tawaqqafi", "twaggaf", "stanna", "stanni", "esteni", "stannu", "intazri", "entezer", "antir",
         "intir", "esber", "isbiri", "kafa", "yakfi", "kifaya", "lahza", "la tit7arak", "la tet7arraki",
         "ma tet7arakeen", "mat7arakish", "ma7allak"]
ENGLISH = ["stop", "wait", "enough", "hold on", "hang on", "hold up", "halt", "freeze", "whoa", "stay still",
           "stay there", "stand still", "stay right there", "stay where you are", "don't move", "do not move",
           "dont move", "cut it out", "quit it", "knock it off", "hold your horses", "not so fast", "don't go",
           "stooop", "waaait", "stahp", "st0p", "wiat", "w8", "holdon",
           "hangon", "enuf", "dnt move"]
STAY = ["stay", "Stay!", "Risha, stay!", "stayyy", "Stayyy!", "stay, Risha", "Stay! what are you doing?",
        "Stayyy! Don't touch that"]       # "stay" is a stop alone, or shouted inside a sentence

AR_TEMPLATES = ["{w}", "ريشة {w}", "{w} يا ريشة", "{w}، شو صار؟", "يا ريشة {w} الحين لو سمحت", "قلت لك {w}", "{m}"]
AR_PURE = {"{w}", "ريشة {w}", "{w} يا ريشة", "يا ريشة {w} الحين لو سمحت", "{m}"}
EN_TEMPLATES = ["{w}", "Risha, {w}!", "{w}, Risha.", "{w}! what are you doing?", "hey, {w} right now", "I said {w}"]
EN_PURE = {"{w}", "Risha, {w}!", "{w}, Risha.", "hey, {w} right now"}


def _marked(w: str) -> str:
    """The form with vowel marks: a fatha after the first letter and a sukun at the end."""
    return w[0] + "َ" + w[1:] + "ْ"


def _joined(w: str, p: str) -> str:
    """و or ف joined in front ("وقفي", "ولا تتحركين", "وضلي محلك")."""
    return p + w


# Fix round 4 (R4): these stop only when said alone (with the name or a polite word), or shouted ("Enough!");
# inside a sentence they mostly mean something else ("but", "done", "sufficient", "your place").
ALONE_ONLY = {"يكفي", "كفاية", "كفايه", "بس", "خلاص", "خلص", "مكانك", "مكانكِ", "مكانج", "مكانكم", "محلك", "محلكِ",
              "محلكم", "محلكن", "khalas", "5alas", "bas", "kifaya", "yakfi", "ma7allak", "enough", "enuf"}
SHOUTED = {"enough", "enuf"}


def _table():
    rows = []
    for forms in AR_STEMS.values():
        for w in forms:
            for t in AR_TEMPLATES:
                if w in ALONE_ONLY and t not in AR_PURE:
                    continue
                rows.append((t.format(w=w, m=_marked(w)), t in AR_PURE))
            for p in ("و", "ف"):
                rows.append((_joined(w, p), True))
    for w in PERSIAN_KEYBOARD:
        rows += [(w, True), (f"{w} يا ريشة", True)]
        if w not in ("مکانک",):                                            # alone-only (R4)
            rows.append((f"{w}، شو صار؟", False))
    for w in LATIN + ENGLISH:
        for t in EN_TEMPLATES:
            if w in ALONE_ONLY and t not in EN_PURE and not (w in SHOUTED and t.startswith("{w}!")):
                continue
            rows.append((t.format(w=w), t in EN_PURE))
    rows += [(u, "what" not in u and "Don't" not in u) for u in STAY]
    return rows


STOP_TABLE = _table()


def test_w3_the_stop_table_is_large_enough():
    """Guard: the table holds at least 400 different utterances."""
    assert len({u for u, _ in STOP_TABLE}) >= 400


def test_w3_every_form_of_every_stem_stops_the_body():
    d = defaults()
    missed = [u for u, _pure in STOP_TABLE if not has_stop_word(u, d)]
    assert not missed, f"{len(missed)} of {len(STOP_TABLE)} missed, e.g. {missed[:15]}"


def test_w3_a_stop_alone_or_with_the_name_is_a_pure_stop():
    d = defaults()
    wrong = [u for u, pure in STOP_TABLE if pure and not is_stop_only(u, d)]
    assert not wrong, f"{len(wrong)} not pure, e.g. {wrong[:15]}"


NOT_PURE = [
    "لا تتحركين، فيه شي على راسك", "ما تتحركون، أبي أصوركم", "ضلي محلك وشغلي النور", "خليك هنا وقولي الوقت",
    "ضلوا محلكن، العشا جاهز؟", "لا تقربين، الأرض مبلولة", "لا تمشين، فيه كاسة قدامك", "لا تروحين، كم الساعة؟",
    "تمهلي، وين رايحة؟", "هدي، شو صار؟", "انتظريني، بجيب الشاي", "استنيني، وين المفتاح؟", "کافی، بس قولي الوقت",
    "ستووب، كم بطاريتك؟", "خليكي ثابتة، بصورك", "محلك، أبي أشوف شي", "اثبتي هناك وشغلي الموسيقى",
    "ماتتحركيش، هصورك", "وقّفي وتعالي هنا", "توقفوا يا عيال وتعالوا العشا", "خلج هني لين أرجع",
    "wa2fi, what time is it?", "stanni and look at me", "la tit7arak, there's a cable", "wagfi, play some music",
    "esteni, where are my keys?", "intazri, who is at the door?", "bass, tell me a joke", "khalas, turn on the light",
    "mat7arakish, I'm taking a photo", "ma7allak and tell me the weather",
    "Stand still while I take a photo", "Risha, stand still and look at me", "Stay right there and tell me the time",
    "Stay where you are, the floor is wet", "Quit it and come here", "Knock it off, what's the news?",
    "Hold your horses, I'm not ready", "Not so fast, what time is it?", "Don't go, tell me the weather",
    "Pause and turn on the kitchen light", "Sstop, what are you doing?", "Stahp, read me my messages",
    "w8 up, I'm coming", "Enuf jokes, what's the news?", "holdon, set a timer for ten minutes",
    "Stoop, what was that?", "Easy, what's the weather?", "Stay, I'll be right back with your charger",
    "Easy.", "It was easy.", "One second, what did you say?", "Stay for dinner tonight", "Pause the music please",
    "stay with me in the kitchen", "خليك معي في المطبخ", "ما تروحين معنا السوق؟", "مرة ثانية لا تنسى المفتاح",
    "Don't go to bed late", "الأكل كافي للكل",
]


def test_w3_a_stop_with_more_words_is_not_a_pure_stop():
    """Sentences that hold a stop form and something else (or that may be an answer, like "Easy."): never a pure
    stop, so the rest of the sentence reaches the model. Guard in part: most of these were not pure before."""
    d = defaults()
    assert len(NOT_PURE) >= 60
    wrongly_pure = [u for u in NOT_PURE if is_stop_only(u, d)]
    assert not wrongly_pure, wrongly_pure


NOT_STOPS = ["Start the stopwatch", "The waiter is coming", "unstoppable", "The freezer is open", "Stay for dinner",
             "It was an easy test", "This is my second coffee", "بسيط", "مبسوط", "وقفة", "توقفت السيارة", "كفاءة",
             "هل تتحرك؟", "مكان جميل", "خليك معي", "مرة ثانية", "هدية",
             "The intro was long", "tomorrow"]


@pytest.mark.parametrize("text", NOT_STOPS)
def test_w3_ordinary_words_near_the_new_forms_still_do_not_stop(text):
    """Guard: the new forms are whole words or pairs, not pieces of words ("stay" alone is a stop, "stay for
    dinner" is not; "لا تتحرك" is a stop, "هل تتحرك؟" is not)."""
    assert not has_stop_word(text, defaults())


def _words_causing(sentence: str, d: dict) -> list[str]:
    toks = re.findall(r"[^\W_]+(?:'[^\W_]+)?", sentence)
    one = [t for t in toks if has_stop_word(t, d)]
    pairs = [f"{a} {b}" for a, b in zip(toks, toks[1:]) if has_stop_word(f"{a} {b}", d)]
    return one or pairs or ["(longer phrase)"]


def test_w3_false_stops_on_ordinary_home_sentences_stay_as_measured():
    """Guard: the price of the wider rule, measured on 600 ordinary home sentences with no wish to stop
    (ordinary_home_sentences.json and ordinary_home_sentences_r3.json; SOFTWARE.md): at most the counts measured
    in fix round 3, and no single word stops more than one sentence in twenty of either set."""
    d = defaults()
    limits = {"ordinary_home_sentences.json": (12, 9), "ordinary_home_sentences_r3.json": (17, 21)}
    for name, (en_max, ar_max) in limits.items():
        corpus = json.loads((DATA / name).read_text(encoding="utf-8"))
        assert len(corpus["english"]) == 150 and len(corpus["arabic"]) == 150
        for lang, most in (("english", en_max), ("arabic", ar_max)):
            hits = [s for s in corpus[lang] if has_stop_word(s, d)]
            assert len(hits) <= most, (name, lang, hits)
            per_word: dict = {}
            for s in hits:
                for w in set(_words_causing(s, d)):
                    per_word[w.lower()] = per_word.get(w.lower(), 0) + 1
            assert all(n <= 150 / 20 for n in per_word.values()), (name, lang, per_word)


def test_w3_the_check_on_5000_characters_stays_under_5_ms():
    """Guard: the body stop is not delayed. The whole check (all three rules) on 5,000-character inputs, best of
    15 runs, stays under 5 ms, also for many different stretched words (each needs its own readings)."""
    import random
    from risha_brain.app import stop_words as sw
    d = defaults()
    rnd = random.Random(3)
    cases = ["كيف حالك اليوم يا صديقي " * 220, "hello world " * 420, "خلااااااص ستوووووب " * 270,
             " ".join("".join(ch * rnd.randint(1, 4) for ch in rnd.choice(["still", "hold", "stay", "there", "move",
                                                                            "don't", "خليك", "هنا", "تتحرك"]))
                      for _ in range(600)),
             " ".join("".join(ch * rnd.randint(1, 4) for ch in rnd.choice(["table", "kitchen", "مطبخ"]))
                      for _ in range(600))]
    for c in cases:
        c = c[:5000]
        best = 1e9
        for _ in range(15):
            sw._cands.cache_clear()
            t0 = time.perf_counter()
            has_stop_word(c, d)
            best = min(best, (time.perf_counter() - t0) * 1000)
        assert best < 5.0, (c[:20], best)


@pytest.mark.parametrize("text", ["لا تتحركين", "ما تتحركون يا ريشة", "ضلي محلك", "خليك هنا", "wa2fi", "risha stanni",
                                  "Stand still!", "Risha, stay right there", "خلج مكانج", "خلك مكانك", "Stay!",
                                  "w8 up"])
def test_w3_a_pure_stop_in_a_new_form_never_reaches_the_model(text, tmp_path):
    async def go():
        s = await stack(tmp_path, [[("text", "Should not be said.")]])
        try:
            r = await s.app.hear(text)
            return r, len(FakeClient.instances[0].prompts)
        finally:
            await s.close()
    r, n = run(go())
    assert r.local == "stop" and n == 0


@pytest.mark.parametrize("text", ["لا تتحركين", "ضلوا محلكن", "wa2fi", "stanni", "Stand still, Risha",
                                  "ما تتحركون، شو هذا؟"])
def test_w3_driving_robot_told_to_stop_in_a_feminine_or_plural_form_ends_where_it_stopped(text, tmp_path):
    """The verifier's app test: the robot drives 1 m; the person says a feminine or plural stop (or one the
    verifier found missed). The stand-in model would drive again if asked; the robot must end where it stopped."""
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


# =============================================================================== W3.6: a move that ends early

def test_w3_6_offline_a_move_that_ends_at_the_edge_is_said_truthfully(tmp_path):
    async def go():
        s = await stack(tmp_path, owner=True)
        try:
            s.app.online = False
            s.app.net_probe = _never
            await s.body.posture("stand", owner_asked=True, driver="owner")
            s.body.devices.microphones.set_voice(0, 1.9)       # a voice beyond the edge of the desk
            x0 = s.body.state.x_mm
            r = await s.app.hear("Come here")
            return r, s.body.state.x_mm - x0
        finally:
            await s.close()
    r, moved = run(go())
    assert moved > 50, moved                                    # the robot did drive
    # fix round 4 (W4.5): the first offline answer now also says once what still works, in the compact form
    # "Stopped: <why>, after <n> cm; I'm offline, simple things still work."
    assert r.text.startswith("Stopped: edge of the surface"), r.text
    assert f"after {round(moved / 10)} cm" in r.text, r.text
    assert "can't do that" not in r.text and "offline" in r.text and "still work" in r.text
    assert len(r.text.split()) <= 15, r.text           # the first offline answer stays one short sentence


# =============================================================================== W3.7: Arabic stop in a sentence

@pytest.mark.parametrize("capped", [False, True])
def test_w3_7_an_arabic_stop_in_a_sentence_gets_the_same_answer_as_the_english_one(capped, tmp_path):
    from risha_brain.reflex import NO_MODEL_TEXT

    async def go():
        s = await stack(tmp_path, owner=True)
        try:
            if capped:
                sp = s.app.policy.spend
                sp.add(sp.cap_usd * 1.05, "test")
            else:
                s.app.online = False
                s.app.net_probe = _never
            s.body.devices.microphones.set_voice(30, 0.4)
            out = []
            s.app.body_activity = lambda: ["go 20"]   # fix round 4 (R2): it was moving when the stop was heard
            for text in ("Wait, come here", "توقفي وتعالي هنا"):
                x0 = s.body.state.x_mm
                r = await s.app.hear(text)
                out.append((r.text, s.body.state.x_mm - x0))
            return out
        finally:
            await s.close()
    (en, en_moved), (ar, ar_moved) = run(go())
    assert abs(en_moved) < 5 and abs(ar_moved) < 5
    assert NO_MODEL_TEXT["en"]["held"].rstrip(".") in en
    assert NO_MODEL_TEXT["ar"]["held"].rstrip(".") in ar, ar


def test_w3_7_offline_an_arabic_stop_with_a_question_gets_the_same_kind_of_answer(tmp_path):
    """Guard (the same before and after): with no move asked, English and Arabic both get the offline sentence."""
    from risha_brain.reflex import NO_MODEL_TEXT

    async def go():
        s = await stack(tmp_path, owner=True)
        try:
            s.app.online = False
            s.app.net_probe = _never
            r1 = await s.app.hear("Wait, what's the weather?")
            r2 = await s.app.hear("انتظري، شو الجو؟")
            return r1.text, r2.text
        finally:
            await s.close()
    en, ar = run(go())
    assert en == NO_MODEL_TEXT["en"]["offline_first"], en
    assert ar == NO_MODEL_TEXT["ar"]["offline_later"], ar


# =============================================================================== W3.8: the warning past the cap

@pytest.mark.parametrize("owner", [False, True])
def test_w3_8_a_warning_after_the_cap_was_passed_in_one_step_says_all(owner, tmp_path):
    async def go():
        s = await stack(tmp_path, owner=owner)
        try:
            sp = s.app.policy.spend
            sp.add(sp.cap_usd * 1.03, "test")
            await s.app.speech_done()
            return [x for x in spoken(s) if "model budget" in x]
        finally:
            await s.close()
    said = run(go())
    assert len(said) == 1 and "103" not in said[0] and "all of this month's model budget" in said[0], said
    assert ("USD" in said[0]) == owner, said


# =============================================================================== W3.9: numbers to call

@pytest.mark.parametrize("text,want", [
    ("Call 999 or 112.", "Call 999 or 112."),
    ("Call 999, 112 or 911.", "Call 999, 112 or 911."),
    ("اتصل على 997 أو 999", "اتصل على 997 أو 999"),
    ("Ambulance: 998 or 997", "Ambulance: 998 or 997"),
    ("Buy 12 or 13 eggs.", "Buy twelve or thirteen eggs."),
])
def test_w3_9_every_number_of_a_list_to_call_stays_digits(text, want):
    """The last case is a guard (it was already right): other pairs of numbers are still read as words."""
    assert speakable(text) == want
    assert speakable(speakable(text)) == speakable(text)
