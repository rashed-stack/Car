"""Round 6, G1 (design/rev-c/round6/DESIGN-MIND.md section 2 with the plan check's changes P02 to P11): the spoken
confirmation question is short, in the person's language (English or Arabic), and still says everything the spec leaf
brain.policy_defaults.confirmation_prompt requires; the phone gets the full text; the way to answer is revision C's
(a crown hold or the phone; a spoken yes only for forgetting a note)."""
import asyncio
import json
import re
import warnings

import pytest

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")

from fake_client import FakeClient  # noqa: E402

from risha_brain import policy as P  # noqa: E402
from risha_brain.app import confirm_text as CT  # noqa: E402
from risha_brain.app import session as S  # noqa: E402
from risha_brain.app.stack import make_stack  # noqa: E402
from risha_brain.policy import ConfirmRequest as R  # noqa: E402
from risha_brain.voice.base import ConsoleTTS  # noqa: E402

LATIN_WORD = re.compile(r"[A-Za-z]{2,}")          # the persona harness's Arabic-script rule (persona/evals/run.py)
ALLOWED_LATIN = {"claude", "anthropic", "risha", "ai"}


def words(text):                                   # the persona harness's word count (persona/evals/run.py words())
    return len([w for w in re.split(r"\s+", text) if re.search(r"\w", w)])


def latin_words(text):
    return [w for w in LATIN_WORD.findall(text) if w.lower() not in ALLOWED_LATIN]


CROWN_EN, PHONE_EN, VOICE_EN = (S.HOW_TO_ANSWER[k] for k in ("crown_or_phone", "phone", "voice_ok"))
CROWN_AR, PHONE_AR, VOICE_AR = (S.HOW_TO_ANSWER_AR[k] for k in ("crown_or_phone", "phone", "voice_ok"))

# The requests of the design's table 2.3 (appendix B), with Arabic bodies where the person spoke Arabic, and the exact
# texts built (English, Arabic). Rows 6 to 9 name the house account (P06) and the device by one rule (P07); the
# Arabic is worded as the plan check reworded it (P05, P08).
ROWS = [
    ("mcp__mail__send_message", {"to": "Omar", "body": "I'll be late tonight"}, {"to": "عمر", "body": "سأتأخر الليلة"},
     "crown_or_phone",
     'I\'ll send this to Omar through mail: "I\'ll be late tonight"; it can\'t be undone. ' + CROWN_EN,
     "سأرسل هذا إلى عمر عبر البريد: «سأتأخر الليلة»، ولا يمكن التراجع عن ذلك. " + CROWN_AR),
    ("mcp__gmail__send_email", {"to": ["sara@example.org", "b@example.org", "c@example.org"],
                                "cc": ["d@example.org", "e@example.org"], "body": "The plumber comes at four"},
     {"body": "السباك يجي الساعة أربع"}, "crown_or_phone",
     'I\'ll send this to sara@example.org and 4 more through gmail: "The plumber comes at four"; it can\'t be undone. '
     + CROWN_EN,
     "سأرسل هذا إلى sara وأربعة مستلمين آخرين عبر جيميل: «السباك يجي الساعة أربع»، ولا يمكن التراجع عن ذلك. "
     + CROWN_AR),
    ("mcp__whatsapp__send_message",
     {"to": "Mum", "message": "Landed safely, the flight was long but fine, I will call you after dinner tonight"},
     {"to": "أمي", "message": "وصلت بالسلامة والرحلة كانت طويلة لكن تمام وبتصل فيك بعد العشا"}, "crown_or_phone",
     'I\'ll send this to Mum through whatsapp: "Landed safely, the flight was long but fine, ..."; it can\'t be '
     'undone. ' + CROWN_EN,
     "سأرسل هذا إلى أمي عبر واتساب: «وصلت بالسلامة والرحلة كانت طويلة لكن تمام وبتصل ...»، ولا يمكن التراجع عن ذلك. "
     + CROWN_AR),
    ("mcp__shop__add_to_cart", {"product_id": "coffee pods, 50"}, {"product_id": "كبسولات قهوة، 50"}, "crown_or_phone",
     'I\'ll add to the cart through shop: "coffee pods, 50"; it can be undone. ' + CROWN_EN,
     "سأضيف هذا إلى السلة في المتجر: «كبسولات قهوة، 50»، ويمكن التراجع عن ذلك. " + CROWN_AR),
    ("mcp__homeassistant__lock_lock", {"entity_id": "lock.front_door"}, {}, "crown_or_phone",
     # round 7, fix rounds 1 and 2 (the lead's N9 and N14): about a security device or a device with no row the question
     # says neither "it can be undone" nor "it can't be undone" (the four house rows)
     "I'll lock the front door through home assistant. " + CROWN_EN,
     "سأقفل «front door» عبر نظام المنزل. " + CROWN_AR),
    ("mcp__homeassistant__lock_unlock", {"entity_id": "lock.front_door"}, {}, "phone",
     "I'll unlock the front door through home assistant. " + PHONE_EN,
     "سأفتح قفل «front door» عبر نظام المنزل. " + PHONE_AR),
    ("mcp__homeassistant__cover_open", {"entity_id": "cover.garage_door"}, {}, "phone",
     "I'll open the garage door through home assistant. " + PHONE_EN,
     "سأفتح «garage door» عبر نظام المنزل. " + PHONE_AR),
    # fix round 6 (U04): the snapshot saves a picture to a file; it shows nothing (was "I'll show the porch camera")
    ("mcp__homeassistant__camera_snapshot", {"entity_id": "camera.porch"}, {}, "phone",
     "I'll save a picture from the porch camera through home assistant. " + PHONE_EN,
     "سأحفظ صورة من الكاميرا «porch» عبر نظام المنزل. " + PHONE_AR),
    ("mcp__mind__install_skill", {"name": "plant-care", "description": "Reminds you to water the plants"}, {},
     "crown_or_phone",
     'I\'ll install the skill: "plant-care"; you can remove it later. ' + CROWN_EN,
     "سأثبّت المهارة: «plant-care»، ويمكن حذفها لاحقًا. " + CROWN_AR),
    ("mcp__memory__forget", {"text": "Omar's birthday is in May"}, {"text": "عيد ميلاد عمر في مايو"}, "voice_ok",
     'I\'ll forget the note: "Omar\'s birthday is in May"; you can undo it for 7 days. ' + VOICE_EN,
     "سأنسى الملاحظة: «عيد ميلاد عمر في مايو»، ويمكنك استرجاعها خلال 7 أيام. " + VOICE_AR),
    ("mcp__calendar__create_event", {"title": "Team lunch Thursday", "attendees": ["sara@example.org", "omar@example.org"]},
     {"title": "غداء الفريق الخميس"}, "crown_or_phone",
     'I\'ll create an event for sara@example.org and 1 more through calendar: "Team lunch Thursday"; it can\'t be '
     'undone. ' + CROWN_EN,
     "سأنشئ موعدًا وأدعو إليه sara وشخصًا آخر عبر التقويم: «غداء الفريق الخميس»، ولا يمكن التراجع عن ذلك. " + CROWN_AR),
    ("mcp__notion__archive_page", {"title": "Old plans"}, {"title": "خطط قديمة"}, "crown_or_phone",
     'I\'ll archive page through notion: "Old plans"; it can\'t be undone. ' + CROWN_EN,
     "سأنفّذ أداة من notion، اسمها على الهاتف: «خطط قديمة»، ولا يمكن التراجع عن ذلك. " + CROWN_AR),
]


@pytest.mark.parametrize("row", ROWS, ids=[r[0].split("__", 1)[1] for r in ROWS])
def test_q_12_requests_en_ar(row):
    tool, inp, ar_inp, by, en, ar = row
    q_en = S.confirm_question_text(R(tool, inp, "a reason for engineers", "owner", by), "en")
    q_ar = S.confirm_question_text(R(tool, {**inp, **ar_inp}, "a reason for engineers", "owner", by), "ar")
    assert q_en == en
    assert q_ar == ar
    assert words(q_en) <= 30 and words(q_ar) <= 30, (words(q_en), words(q_ar))
    assert "reason for engineers" not in q_en + q_ar          # the policy's reason goes to the phone, not the voice


def test_q_every_question_says_whether_it_can_be_undone():
    """N14: every question but a house one about a security device or a device with no row, which says nothing of it."""
    house = 0
    for tool, inp, ar_inp, by, *_ in ROWS:
        q_en = S.confirm_question_text(R(tool, inp, "r", "owner", by), "en")
        q_ar = S.confirm_question_text(R(tool, {**inp, **ar_inp}, "r", "owner", by), "ar")
        said = (re.search(r"can't be undone|can be undone|undo it for|remove it later", q_en),
                re.search(r"التراجع|استرجاعها|حذفها لاحقًا", q_ar))
        if tool.startswith("mcp__homeassistant__"):
            house += 1
            assert said == (None, None), (q_en, q_ar)
        else:
            assert all(said), (q_en, q_ar)
    assert house == 4


def test_q_counts_cc_and_attendees():
    q = S.confirm_question_text(R("mcp__mail__send", {"to": "a@x.org, b@x.org", "cc": "c@x.org; d@x.org",
                                                     "bcc": ["e@x.org", "a@x.org"], "body": "hi"}, "r", "owner"))
    assert "to a@x.org and 4 more" in q, q                              # duplicates removed, cc and bcc counted
    q = S.confirm_question_text(R("mcp__calendar__create_event", {"title": "x", "attendees": [
        {"email": "sara@example.org"}, {"email": "omar@example.org"}, {"name": "Mia"}]}, "r", "owner"))
    assert "for sara@example.org and 2 more" in q, q
    # P02: today's other recipient fields still name the recipient
    for inp, who in (({"channel": "#family", "text": "dinner"}, "#family"),
                     ({"phone": "+15550100", "text": "dinner"}, "+15550100"),
                     ({"email": "sam@example.org", "text": "dinner"}, "sam@example.org"),
                     ({"chat": "Family group", "text": "dinner"}, "Family group"),
                     ({"user": "omar", "text": "dinner"}, "omar"),
                     ({"number": "0501234567", "text": "dinner"}, "0501234567"),
                     ({"address": "omar@example.org", "text": "dinner"}, "omar@example.org")):
        for lang in ("en", "ar"):
            q = S.confirm_question_text(R("mcp__chat__send_message", inp, "r", "owner"), lang)
            assert who.split("@")[0] in q, (inp, lang, q)


@pytest.mark.parametrize("extra,want_rec,want_inv", [
    (1, " ومستلم آخر", " وشخصًا آخر"), (2, " ومستلمَين آخرَين", " وشخصين آخرين"),
    (3, " وثلاثة مستلمين آخرين", " وثلاثة أشخاص آخرين"), (10, " وعشرة مستلمين آخرين", " وعشرة أشخاص آخرين"),
    (11, " و11 مستلمًا آخر", " و11 شخصًا آخر")])
def test_q_arabic_counts(extra, want_rec, want_inv):
    people = [f"p{i}@example.org" for i in range(extra + 1)]
    q = S.confirm_question_text(R("mcp__mail__send_message", {"to": people, "body": "مرحبا"}, "r", "owner"), "ar")
    assert f"إلى p0{want_rec} عبر" in q, q
    q = S.confirm_question_text(R("mcp__calendar__create_event", {"attendees": people, "title": "غداء"}, "r", "owner"),
                                "ar")
    assert f"وأدعو إليه p0{want_inv} عبر" in q, q
    q_en = S.confirm_question_text(R("mcp__mail__send_message", {"to": people, "body": "hi"}, "r", "owner"), "en")
    assert f"to p0@example.org and {extra} more through mail" in q_en, q_en


@pytest.mark.parametrize("days,ar,en", [(1, "خلال يوم واحد", "for 1 day."), (2, "خلال يومين", "for 2 days."),
                                        (7, "خلال 7 أيام", "for 7 days."), (14, "خلال 14 يومًا", "for 14 days.")])
def test_q_days_follow_the_retention_figure(days, ar, en):
    req = R("mcp__memory__forget", {"text": "x"}, "r", "owner", "voice_ok")
    assert ar in S.confirm_question_text(req, "ar", undo_days=days)
    assert en in S.confirm_question_text(req, "en", undo_days=days)


def test_q_unknown_tool_no_guess():
    table_verbs = [v for k, (en, _ar) in CT.TEXT.items() if k.startswith("act_") and k != "act_unknown"
                   for v in [en]]
    for tool in ("mcp__notion__archive_page", "mcp__files__move_folder", "mcp__shop__remove_from_cart",
                 "mcp__calendar__delete_event", "mcp__browser__open_url", "mcp__phone__lock_screen"):
        req = R(tool, {"title": "Old plans"}, "r", "owner")
        en, ar = S.confirm_question_text(req, "en"), S.confirm_question_text(req, "ar")
        if tool.endswith(("archive_page", "move_folder", "open_url", "lock_screen")):
            # the tool's own words, never a table verb with a device or an object the tool did not name
            assert en.startswith("I'll " + " ".join(tool.split("__")[-1].split("_")) + " through "), en
            assert not any(v.split("{")[0].strip() in en for v in table_verbs if "{" not in v), en
            assert ar.startswith("سأنفّذ أداة من ") and "اسمها على الهاتف" in ar, ar
        assert "add to the cart" not in en and "create an event" not in en and "house device" not in en, en
    assert S.confirm_question_text(R("mcp__shop__remove_from_cart", {"product_id": "x"}, "r", "owner")).startswith(
        "I'll delete this")
    assert S.confirm_question_text(R("mcp__calendar__delete_event", {"title": "x"}, "r", "owner")).startswith(
        "I'll delete this")


def test_q_arabic_script_rule():
    """The Arabic questions of the table above hold at most 2 Latin words, the evaluation harness's rule
    (persona/evals/run.py). A device's own Latin name may hold more, and such a question does NOT pass that rule: round
    7 (R04) raised this test's bound for a device name from 2 words to 4 (cut to 2, a name could be another device's),
    and fix round 1 (N8) says a longer name whole when its short form is another row's. Longer names that collide with
    none: the first 3 words and a trailing number."""
    for tool, inp, ar_inp, by, *_ in ROWS:
        q = S.confirm_question_text(R(tool, {**inp, **ar_inp}, "r", "owner", by), "ar")
        assert len(latin_words(q)) <= 2, (latin_words(q), q)
    q = S.confirm_question_text(R("mcp__homeassistant__lock_lock", {"entity_id": "lock.big_green_front_door"},
                                  "r", "owner"), "ar")
    assert "«big green front door»" in q and len(latin_words(q)) <= 4, q      # round 7 (R04): was «big green»
    q = S.confirm_question_text(R("mcp__homeassistant__lock_lock", {"entity_id": "lock.front_door"}, "r", "owner"),
                                "ar", names={"lock.front_door": {"name": "الباب الأمامي"}})
    assert q.startswith("سأقفل الباب الأمامي عبر"), q


@pytest.mark.parametrize("text,none,after_en,after_ar", [
    ("Send Omar a message", "en", "en", "en"),
    ("أرسل لعمر رسالة", "ar", "ar", "ar"),
    ("send عمر رسالة", "ar", "ar", "ar"),
    ("ارسل email لسارة", "ar", "ar", "ar"),
    ("ok", "en", "en", "ar"),
    ("تمام", "ar", "en", "ar"),
    ("", "en", "en", "ar"),
    ("Yes نعم", "en", "en", "ar"),
    ("12:30", "en", "en", "ar"),
    ("شغل living room light", "en", "en", "ar"),            # P09
    ("Turn on the مكيف", "en", "en", "ar"),                  # P09
    ("Send «مرحبا يا عمر» to Omar", "en", "en", "en"),        # P09: quoted words are not counted (see the record)
])
def test_q_language_rule(text, none, after_en, after_ar):
    assert CT.speech_language(text, None) == none
    assert CT.speech_language(text, "en") == after_en
    assert CT.speech_language(text, "ar") == after_ar


def test_q_text_table_has_twins_with_the_same_placeholders():
    """Every string the question is built from has its English and its Arabic beside it, with the same placeholders."""
    assert CT.TEXT
    for key, pair in CT.TEXT.items():
        assert isinstance(pair, tuple) and len(pair) == 2, key
        en, ar = pair
        assert CT.placeholders(en) == CT.placeholders(ar), key
        if en.strip():
            assert ar.strip(), key
        assert not re.search(r"[\u0600-\u06FF]", en), key
        if re.sub(r"\{\w+\}", "", ar).strip(" .,;:«»\"'"):
            assert re.search(r"[\u0600-\u06FF]", ar), key
    assert S.HOW_TO_ANSWER == CT.HOW_TO_ANSWER_EN and set(S.HOW_TO_ANSWER_AR) == set(S.HOW_TO_ANSWER)


def test_q_deep_by_language():
    en, ar = CT.deep_question_text("en"), CT.deep_question_text("ar")
    assert en == "That needs my bigger model, which costs more, and it can't be undone. " + CROWN_EN
    # fix round (review M09): "يحتاج إلى" as the review reworded it; the same check, the new wording
    assert ar == "هذا يحتاج إلى نموذجي الأكبر، وتكلفته أعلى، ولا يمكن التراجع عن ذلك. " + CROWN_AR


def test_q_spoken_yes_still_only_for_forget():
    assert P.SPOKEN_YES_ANSWERS == ("mcp__memory__forget",)


# ------------------------------------------------------------------ through RishaApp

async def _stack(tmp_path, scripts=()):
    FakeClient.scripts = list(scripts)
    FakeClient.instances = []
    FakeClient.connect_fails = False
    ref = [None]
    said = []
    s = await make_stack(memory_dir=str(tmp_path / "mem"), persona_dir=str(tmp_path / "nopersona"),
                         tts=ConsoleTTS(out=said.append, simulate_time=False), client_factory=FakeClient.factory(ref),
                         time_of_day="10:30", connect_model=False, state_dir=str(tmp_path / "state"))
    ref[0] = s.app
    await s.app.start()
    s.said = said
    return s


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, 90))


async def _asked(s, n=1):
    while sum(1 for e in s.app.events if e["kind"] == "confirm_asked") < n:
        await asyncio.sleep(0.01)
    return [e for e in s.app.events if e["kind"] == "confirm_asked"][n - 1]


def test_q_answer_unchanged(tmp_path):
    """P04: a plain "yes", "Yes." or "نعم" after the question answers a forget; to a send it is no answer (the
    reminder is said once, in the question's language); a yes heard while the question is still spoken is ignored."""
    async def main():
        s = await _stack(tmp_path)
        s.policy.unlock_owner("local_page")
        out = {}
        for i, word in enumerate(("yes", "Yes.", "نعم")):
            d = asyncio.create_task(s.policy.authorize("mcp__memory__forget", {"text": f"the cake {i}"}))
            await _asked(s, len([e for e in s.app.events if e["kind"] == "confirm_asked"]) + 1)
            await s.app.speech_done()
            r = await s.app.hear(word)
            out[("forget", word)] = (r.local, (await d).behavior)
        for lang, word in (("en", "yes"), ("ar", "نعم")):
            s.app._speech_lang = lang
            n = len([e for e in s.app.events if e["kind"] == "confirm_asked"]) + 1
            d = asyncio.create_task(s.policy.authorize("mcp__mail__send_email", {"to": "x@example.org", "body": "hi"}))
            await _asked(s, n)
            await s.app.speech_done()
            s.said.clear()
            r1 = await s.app.hear(word)
            r2 = await s.app.hear(word)
            await s.app.speech_done()
            reminders = [x for x in s.said if CT.SPOKEN_YES_REMINDER[lang] in x]
            pending = not d.done()
            s.app.phone_answer(False)
            out[("send", lang)] = (r1.local, r2.local, pending, (await d).behavior, len(reminders))
        # a yes while the question is still being spoken
        n = len([e for e in s.app.events if e["kind"] == "confirm_asked"]) + 1
        d = asyncio.create_task(s.policy.authorize("mcp__memory__forget", {"text": "the tea"}))
        await _asked(s, n)
        await s.app.speech_done()
        s.app._speaking = True
        r = await s.app.hear("yes")
        s.app._speaking = False
        out["during"] = (r.local, not d.done())
        s.app.phone_answer(False)
        await d
        await s.close()
        return out
    out = run(main())
    for word in ("yes", "Yes.", "نعم"):
        assert out[("forget", word)] == ("confirm", "allow"), out
    for lang in ("en", "ar"):
        assert out[("send", lang)] == ("confirm_ignored", "confirm_ignored", True, "deny", 1), out
    assert out["during"] == ("confirm_ignored", True), out


def test_q_spoken_no_echo(tmp_path):
    """Design 2.5: "No.", "no", "Say no" and "لا" cancel at once, though the question ends "or say no"; the
    question's own end heard back is still an echo."""
    async def main():
        s = await _stack(tmp_path)
        s.policy.unlock_owner("local_page")
        out = {}
        for lang, word in (("en", "No."), ("en", "no"), ("en", "Say no"), ("ar", "لا"), ("ar", "قل «لا»")):
            s.app._speech_lang = lang
            n = len([e for e in s.app.events if e["kind"] == "confirm_asked"]) + 1
            d = asyncio.create_task(s.policy.authorize("mcp__mail__send_email", {"to": "x@example.org", "body": "hi"}))
            ev = await _asked(s, n)
            await s.app.speech_done()
            echo = await s.app.hear(ev["question"].rsplit(". ", 1)[-1])
            r = await s.app.hear(word)
            await asyncio.sleep(0)
            out[word] = (echo.local, r.local, r.text, d.done() and (await d).behavior)
            if not d.done():
                s.app.phone_answer(False)
                await d
        await s.close()
        return out
    out = run(main())
    for word, got in out.items():
        assert got == ("confirm_ignored", "confirm", "no", "deny"), (word, got)


def test_q_phone_text(tmp_path):
    """Design 2.4: the confirm_asked event carries the phone text: every recipient in full, the whole body, the tool,
    the reason; the brain writes none of it to disk."""
    body = "Here are all the photos from the party last night, and the long story of how the cake fell over"

    async def main():
        s = await _stack(tmp_path)
        s.policy.unlock_owner("local_page")
        d = asyncio.create_task(s.policy.authorize("mcp__gmail__send_email", {
            "to": ["a@example.com", "b@example.com"], "cc": "c@example.com", "bcc": ["d@example.com"], "body": body}))
        ev = await _asked(s)
        await s.app.speech_done()
        s.app.phone_answer(False)
        await d
        await s.close()
        return ev
    ev = run(main())
    phone = ev["phone_text"]
    assert phone.startswith(ev["question"])
    assert all(a in phone for a in ("a@example.com", "b@example.com", "c@example.com", "d@example.com"))
    assert body in phone and "mcp__gmail__send_email" in phone and ev["reason"] in phone
    assert body not in ev["question"]
    on_disk = [p for p in tmp_path.rglob("*") if p.is_file() and "cake fell over" in p.read_text(errors="ignore")]
    assert on_disk == [], on_disk


def test_q_hear_sets_the_language(tmp_path):
    """P10: the question is asked in the language of the turn that made the call, set by hear()."""
    send = ("mcp__mail__send_email", {"to": "omar@example.org", "body": "late tonight"})

    async def main():
        # the scripted model turn runs a while; inside it the send reaches the permission flow, as the agent library
        # calls can_use_tool during a turn
        s = await _stack(tmp_path, [[("sleep", 0.5), ("text", "تم.")], [("sleep", 0.5), ("text", "Done.")]])
        s.policy.unlock_owner("local_page")
        qs = []
        for i, text in enumerate(("أرسل لعمر أني سأتأخر الليلة", "Send Omar that I'll be late tonight")):
            n = len([e for e in s.app.events if e["kind"] == "confirm_asked"]) + 1
            t = asyncio.create_task(s.app.hear(text))
            while sum(1 for e in s.app.events if e["kind"] == "turn_start") <= i:
                await asyncio.sleep(0.01)
            d = asyncio.create_task(s.app._can_use_tool(*send))
            ev = await _asked(s, n)
            await s.app.speech_done()
            s.app.phone_answer(False)
            await d
            await t
            qs.append((ev["question"], ev["lang"]))
        await s.close()
        return qs
    (ar_q, ar_lang), (en_q, en_lang) = run(main())
    assert ar_lang == "ar" and ar_q.startswith("سأرسل هذا إلى omar عبر البريد") and ar_q.endswith(CROWN_AR), ar_q
    assert en_lang == "en" and en_q.startswith("I'll send this to omar@example.org through mail") \
        and en_q.endswith(CROWN_EN), en_q


def test_q_deep_question_through_the_app(tmp_path):
    """The deep model's question follows the language of the turn (P05: with its undo clause)."""
    async def main():
        s = await _stack(tmp_path, [[("text", "أهلا.")], [("text", "Deep answer.")]])
        await s.app.hear("مرحبا يا ريشة")
        s.policy.unlock_owner("local_page")
        t = s.app.submit("فكر بعمق think hard about my week")
        ev = await _asked(s)
        await s.app.speech_done()
        s.app.phone_answer(False)
        await t
        await s.close()
        return ev
    ev = run(main())
    assert ev["question"] == CT.deep_question_text("ar") and ev["lang"] == "ar"
