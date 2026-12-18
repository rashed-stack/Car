"""Round 6 (G1): the spoken confirmation question, short and in the person's language (English or Arabic).

Spec leaf brain.policy_defaults.confirmation_prompt: "Says, in one or two sentences, what will happen and through
which account, to whom (the first recipient and how many more), the first words or the item, what it costs when it
costs anything (the deep model: its cost class), and whether it can be undone; then how to answer ... The paired
phone shows the same question with the full text".

Pure text: no model call, no network, no file write. The way to answer does not change here: a crown hold or the
paired phone; a spoken yes only for a forget (policy.SPOKEN_YES_ANSWERS, decided by the policy, never by the
language). Design: design/rev-c/round6/DESIGN-MIND.md section 2, with the plan check's changes P02 to P11
(design/rev-c/round6/CHECK-PLAN.md); the Arabic is worded as the plan check reworded it (P05, P07, P08) and still
needs a native Gulf speaker's review.

Every string the question is built from lives in TEXT below, the English and the Arabic side by side;
tests/test_round6_question.py checks that every entry has both and that they carry the same placeholders. Names,
addresses, device words and the person's own text are data, never translated.
"""
from __future__ import annotations

import re

# key: (English, Arabic). The Arabic speaks to the person in the generic masculine imperative and speaks of the robot
# in the masculine first person (spec expression_rules[6]).
TEXT: dict[str, tuple[str, str]] = {
    # how to answer: the last sentence of every question (unchanged in English: session.HOW_TO_ANSWER)
    "answer_crown_or_phone": ("Hold my crown to allow it, or say no.", "المس تاجي مطوّلًا للسماح، أو قل «لا»."),
    "answer_phone": ("Allow it on your phone, or say no.", "اسمح بذلك من هاتفك، أو قل «لا»."),
    "answer_voice_ok": ("Say yes or no.", "قل نعم أو لا."),
    "spoken_yes_reminder": ("A spoken yes doesn't send anything.", "كلمة «نعم» وحدها لا ترسل شيئًا."),
    # the deep model (P05: with its undo clause)
    "deep": ("That needs my bigger model, which costs more, and it can't be undone.",
             "هذا يحتاج نموذجي الأكبر، وتكلفته أعلى، ولا يمكن التراجع عن ذلك."),
    # sentence 1: what will happen, to whom, through which account, the first words or the item; whether it can be undone
    "frame": ("{action}{who}{via}{item}; {undo}.", "{action}{who}{via}{item}، {undo}."),
    # what will happen
    "act_send": ("I'll send this", "سأرسل هذا"),
    "act_send_bare": ("I'll send a message", "سأرسل رسالة"),
    "act_share": ("I'll share this", "سأشارك هذا"),
    "act_share_bare": ("I'll share it", "سأشاركه"),
    "act_delete": ("I'll delete this", "سأحذف هذا"),
    "act_delete_bare": ("I'll delete it", "سأحذفه"),
    "act_cart": ("I'll add to the cart", "سأضيف هذا إلى السلة"),
    "act_event": ("I'll create an event", "سأنشئ موعدًا"),
    "act_skill": ("I'll install the skill", "سأثبّت المهارة"),
    "act_forget": ("I'll forget the note", "سأنسى الملاحظة"),
    "act_lock": ("I'll lock {device}", "سأقفل {device}"),
    "act_unlock": ("I'll unlock {device}", "سأفتح قفل {device}"),
    "act_open": ("I'll open {device}", "سأفتح {device}"),
    "act_close": ("I'll close {device}", "سأغلق {device}"),
    "act_camera": ("I'll show {device}", "سأعرض الكاميرا {device}"),
    "act_turn_on": ("I'll turn on {device}", "سأشغّل {device}"),
    "act_turn_off": ("I'll turn off {device}", "سأطفئ {device}"),
    "act_arm": ("I'll arm {device}", "سأفعّل {device}"),
    "act_disarm": ("I'll disarm {device}", "سأعطّل {device}"),
    # a tool with no entry: no verb is guessed. English adds the tool's own words (data); Arabic says a tool will run
    # and that its name is on the phone (the via_unknown entries)
    "act_unknown": ("I'll", "سأنفّذ أداة"),
    # the device of a house call: the owner's name for the row, else the entity's words (P07)
    "device": ("the {name}", "«{name}»"),
    "device_arabic_name": ("the {name}", "{name}"),
    "device_unnamed": ("a house device", "جهازًا في المنزل"),
    # to whom (P02: today's recipient fields plus cc, bcc, attendees, invitees, participants)
    "to": (" to {first}{more}", " إلى {first}{more}"),
    "invite": (" for {first}{more}", " وأدعو إليه {first}{more}"),
    "more_1": (" and 1 more", " ومستلم آخر"),
    "more_2": (" and 2 more", " ومستلمَين آخرَين"),
    "more_few": (" and {n} more", " و{n} مستلمين آخرين"),         # 3 to 10: the number as a word in Arabic (P08)
    "more_many": (" and {n} more", " و{n} مستلمًا آخر"),          # 11 on
    "inv_1": (" and 1 more", " وشخصًا آخر"),
    "inv_2": (" and 2 more", " وشخصين آخرين"),
    "inv_few": (" and {n} more", " و{n} أشخاص آخرين"),
    "inv_many": (" and {n} more", " و{n} شخصًا آخر"),
    # through which account
    "via": (" through {account}", " عبر {account}"),
    "via_cart": (" through {account}", " في {account}"),
    "via_unknown": (" through {account}", " من {account}، اسمها على الهاتف"),
    "via_unknown_none": ("", "، اسمها على الهاتف"),
    # the first words or the item
    "item": (': "{words}"', ": «{words}»"),
    # whether it can be undone
    "undo_cannot": ("it can't be undone", "ولا يمكن التراجع عن ذلك"),
    "undo_can": ("it can be undone", "ويمكن التراجع عن ذلك"),
    "undo_remove_later": ("you can remove it later", "ويمكن حذفها لاحقًا"),
    "undo_days": ("you can undo it for {days}", "ويمكنك استرجاعها خلال {days}"),
    "days_1": ("1 day", "يوم واحد"),
    "days_2": ("2 days", "يومين"),
    "days_few": ("{n} days", "{n} أيام"),
    "days_many": ("{n} days", "{n} يومًا"),
    # what the paired phone shows besides the question (design 2.4)
    "phone_tool": ("Tool: {tool} (account: {account})", "الأداة: {tool} (الحساب: {account})"),
    "phone_to": ("To: {who}", "إلى: {who}"),
    "phone_text": ("Full text: {text}", "النص كاملًا: {text}"),
    "phone_reason": ("Why I ask: {reason}", "سبب السؤال: {reason}"),
    "phone_window": ("Answer within {s} seconds; no answer counts as no.", "أجب خلال {s} ثانية؛ عدم الجواب يعني «لا»."),
}

# 3 to 10 as words, the form used with a masculine counted noun (مستلمين، أشخاص)
AR_NUMBER_WORDS = {3: "ثلاثة", 4: "أربعة", 5: "خمسة", 6: "ستة", 7: "سبعة", 8: "ثمانية", 9: "تسعة", 10: "عشرة"}

# the robot's own servers are not named as an account
OWN_SERVERS = ("memory", "mind", "body")
# a known account is spoken by its name in each language; an unknown one keeps its own name (rule 3, P06)
ACCOUNT_NAMES = {
    "mail": ("mail", "البريد"), "gmail": ("gmail", "جيميل"), "whatsapp": ("whatsapp", "واتساب"),
    "calendar": ("calendar", "التقويم"), "shop": ("shop", "المتجر"),
    "homeassistant": ("home assistant", "نظام المنزل"),
}

# P02: today's RECIPIENT_KEYS (session.py) first, then the fields the design adds
RECIPIENT_KEYS = ("to", "recipient", "recipients", "channel", "chat", "email", "phone", "number", "user",
                  "address", "path", "file_path")
EXTRA_RECIPIENT_KEYS = ("cc", "bcc", "attendees", "invitees", "participants")
CONTENT_KEYS = ("command", "text", "body", "message", "content", "subject", "note", "title", "query")
ITEM_KEYS = CONTENT_KEYS + ("product_id", "name")
FIRST_WORDS = 8

# The verb table, keyed on a tool name's words read from the end (P07, design 2.1 rule 1). kind: how sentence 1 is
# built; undo: can, cannot, remove_later, days.
VERBS = {
    "send": ("send", "cannot"), "reply": ("send", "cannot"), "forward": ("send", "cannot"), "post": ("send", "cannot"),
    "share": ("share", "cannot"), "delete": ("delete", "cannot"), "remove": ("delete", "cannot"),
    "trash": ("delete", "cannot"),
    "cart": ("cart", "can"), "event": ("event", "invite"), "install": ("skill", "remove_later"),
    "forget": ("forget", "days"),
    "unlock": ("unlock", "can"), "lock": ("lock", "can"), "open": ("open", "can"), "close": ("close", "can"),
    "snapshot": ("camera", "cannot"), "camera": ("camera", "cannot"), "stream": ("camera", "cannot"),
    "turn on": ("turn_on", "can"), "turn off": ("turn_off", "can"), "disarm": ("disarm", "can"),
    "arm": ("arm", "can"),
}
DEVICE_KINDS = ("lock", "unlock", "open", "close", "camera", "turn_on", "turn_off", "arm", "disarm")
# an entry that needs another word of the tool name, so that no verb is promised that the tool does not do
# ("remove_from_cart" is not "add to the cart", "delete_event" is not "create an event")
NEEDS_WORD = {"cart": {"add", "put"}, "event": {"create", "add", "new", "schedule", "invite"}}
# the house servers (policy_defaults.json house_controls.patterns); a device verb is used only for a house call
HOUSE_SERVERS = ("homeassistant", "home_assistant", "home", "hass", "ha")
_ARABIC = re.compile(r"[\u0600-\u06FF]")
_LATIN = re.compile(r"[A-Za-z]")
_ENTITY = re.compile(r"\b([a-z_]+)\.([a-z0-9_]+)\b")


def t(key: str, lang: str = "en", **kw) -> str:
    en, ar = TEXT[key]
    s = ar if lang == "ar" else en
    return s.format(**kw) if kw else s


def placeholders(s: str) -> set:
    return set(re.findall(r"\{(\w+)\}", s))


# ------------------------------------------------------------------ the language rule (design 2.2, P09)

_QUOTED = re.compile(r"«[^»]*»|\"[^\"]*\"|“[^”]*”|(?<!\w)'[^']+'(?!\w)")


def _counts(text: str) -> tuple[int, int]:
    """(Arabic words, Latin words) outside quotation marks."""
    bare = _QUOTED.sub(" ", text or "")
    toks = bare.split()
    return sum(1 for w in toks if _ARABIC.search(w)), sum(1 for w in toks if _LATIN.search(w))


def speech_language(text: str, previous: str | None = None) -> str:
    """'en' or 'ar' for the question asked after this heard text; deterministic, no model call.
    Words inside quotation marks are not counted (P09). With no earlier language the side with more words wins, a
    tie or no letters gives English (the product default). With an earlier language: an Arabic conversation stays
    Arabic while the sentence has an Arabic word outside quotes (P09: "شغل living room light"); otherwise the other
    side takes over only with at least 2 words and more words than the current side, so a one-word answer ("ok",
    "تمام") never flips a conversation."""
    ar, lat = _counts(text)
    if previous not in ("en", "ar"):
        return "ar" if ar > lat else "en"
    if previous == "ar":
        if ar >= 1:
            return "ar"
        return "en" if lat >= 2 else "ar"
    return "ar" if (ar >= 2 and ar > lat) else "en"


# ------------------------------------------------------------------ the parts of the question

def _words_of(name: str) -> list[str]:
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    spaced = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", spaced).lower()
    return [w for w in re.split(r"[_\-.\s]+", spaced) if w]


def tool_parts(tool_name: str) -> tuple[str, str]:
    """(server, short tool name); server is '' for a built-in tool."""
    parts = tool_name.split("__")
    if tool_name.startswith("mcp__") and len(parts) >= 3:
        return parts[1], parts[-1]
    return "", parts[-1]


def verb_of(short: str) -> tuple[str, str] | None:
    """(kind, undo class) from the tool name's words read from the end; None for a tool with no entry."""
    ws = _words_of(short)
    for i in range(len(ws) - 1, -1, -1):
        for key in ((f"{ws[i - 1]} {ws[i]}",) if i >= 1 else ()) + (ws[i],):
            v = VERBS.get(key)
            if v and (v[0] not in NEEDS_WORD or NEEDS_WORD[v[0]] & set(ws)):
                return v
    return None


def _flat(v) -> list[str]:
    if v is None or isinstance(v, bool):
        return []
    if isinstance(v, str):
        return [p.strip() for p in re.split(r"[,;]", v) if p.strip()]
    if isinstance(v, (int, float)):
        return [str(v)]
    if isinstance(v, dict):
        for k in ("email", "address", "name", "id", "phone", "number"):
            if v.get(k):
                return _flat(v[k])
        return []
    if isinstance(v, (list, tuple)):
        out = []
        for x in v:
            out += _flat(x)
        return out
    return [str(v)]


def recipients(args: dict) -> list[str]:
    """Every recipient a call names, in field order (P02), split on commas and semicolons, without duplicates."""
    out: list[str] = []
    for k in RECIPIENT_KEYS + EXTRA_RECIPIENT_KEYS:
        for r in _flat((args or {}).get(k)):
            if r not in out:
                out.append(r)
    return out


def item_text(args: dict) -> str:
    return next((args[k] for k in ITEM_KEYS if isinstance((args or {}).get(k), str) and args[k].strip()), "")


def full_texts(args: dict) -> list[str]:
    return [f"{k}: {args[k]}" for k in ITEM_KEYS if isinstance((args or {}).get(k), str) and args[k].strip()]


def first_words(text: str) -> str:
    words = str(text).split()
    return " ".join(words[:FIRST_WORDS]) + (" ..." if len(words) > FIRST_WORDS else "")


def account_name(server: str, lang: str) -> str:
    if server.lower() in ACCOUNT_NAMES:
        return ACCOUNT_NAMES[server.lower()][1 if lang == "ar" else 0]
    return " ".join(_words_of(server)) if lang != "ar" else server


def _count_phrase(n: int, lang: str, prefix: str) -> str:
    if n <= 0:
        return ""
    if n == 1:
        return t(f"{prefix}_1", lang)
    if n == 2:
        return t(f"{prefix}_2", lang)
    if n <= 10:
        return t(f"{prefix}_few", lang, n=AR_NUMBER_WORDS[n] if lang == "ar" else n)
    return t(f"{prefix}_many", lang, n=n)


def spoken_recipient(r: str, lang: str) -> str:
    r = str(r)[:60]
    if lang == "ar" and "@" in r:
        return r.split("@", 1)[0]          # an address is spoken by its local part in Arabic; the phone shows it whole
    return r


def days_phrase(days: int, lang: str) -> str:
    d = int(days)
    if d == 1:
        return t("days_1", lang)
    if d == 2:
        return t("days_2", lang)
    return t("days_few" if d <= 10 else "days_many", lang, n=d)


def _entities(args: dict) -> list[str]:
    texts: list[str] = []

    def walk(v, depth=0):
        if depth > 6:
            return
        if isinstance(v, str):
            texts.append(v)
        elif isinstance(v, dict):
            for x in v.values():
                walk(x, depth + 1)
        elif isinstance(v, (list, tuple)):
            for x in v:
                walk(x, depth + 1)
    walk(args or {})
    out = []
    for s in texts:
        for m in _ENTITY.finditer(s):
            if m.group(0) not in out:
                out.append(m.group(0))
    return out


def device_phrase(args: dict, kind: str, lang: str, names: dict | None) -> str:
    """P07: the owner's name for the row when it is written in Arabic letters (Arabic) or any name (English), else
    the entity's words; in Arabic, Latin words in «» quotes and at most 2 of them (the phone keeps the whole name)."""
    ents = _entities(args)
    if not ents:
        name = next((args[k] for k in ("name", "device", "area", "room") if isinstance((args or {}).get(k), str)
                     and args[k].strip()), "")
        if not name:
            return t("device_unnamed", lang)
        ents_name = str(name).strip()[:40]
    else:
        e = ents[0]
        row = (names or {}).get(e) or {}
        own = str(row.get("name") or "").strip()[:40]
        domain, obj = e.split(".", 1)
        words = " ".join(w for w in obj.split("_") if w)
        if kind == "camera" and "camera" not in words.split():
            words += " camera"
        if own and (lang != "ar" or _ARABIC.search(own)):
            ents_name = own
        else:
            ents_name = words
    if lang == "ar" and _ARABIC.search(ents_name):
        return t("device_arabic_name", lang, name=ents_name)
    if lang == "ar":
        latin = ents_name.split()
        ents_name = " ".join(latin[:2])
    return t("device", lang, name=ents_name)


def undo_clause(undo: str, lang: str, undo_days: int, has_recipients: bool) -> str:
    if undo == "invite":
        undo = "cannot" if has_recipients else "can"
    if undo == "days":
        return t("undo_days", lang, days=days_phrase(undo_days, lang))
    if undo == "remove_later":
        return t("undo_remove_later", lang)
    return t("undo_can" if undo == "can" else "undo_cannot", lang)


def _default_undo_days() -> int:
    try:
        from ..paths import load_data
        return int(load_data("app_defaults.json").get("forget_undo_days", 7))
    except Exception:  # noqa: BLE001 - the text never fails for want of a figure
        return 7


def answer_line(by: str, lang: str = "en", how: dict | None = None) -> str:
    """The last sentence: how to answer. English from `how` (session.HOW_TO_ANSWER, read live) when given."""
    by = by if by in ("phone", "crown_or_phone", "voice_ok") else "crown_or_phone"
    if lang != "ar" and how is not None:
        return how.get(by, how.get("crown_or_phone", ""))
    return t(f"answer_{by}", lang)


def first_sentence(req, lang: str = "en", names: dict | None = None, undo_days: int | None = None) -> str:
    lang = "ar" if lang == "ar" else "en"
    args = dict(getattr(req, "tool_input", None) or {})
    server, short = tool_parts(req.tool_name)
    v = verb_of(short)
    kind, undo = v if v else ("unknown", "cannot")
    if not req.tool_name.startswith("mcp__"):
        kind, undo = "unknown", "cannot"
    if kind in DEVICE_KINDS and server.lower() not in HOUSE_SERVERS:
        kind, undo = "unknown", "cannot"          # a device verb only for a house call
    rec = recipients(args)
    item = item_text(args)
    days = _default_undo_days() if undo_days is None else int(undo_days)
    # what will happen
    if kind in DEVICE_KINDS:
        action = t(f"act_{kind}", lang, device=device_phrase(args, kind, lang, names))
        item = ""                       # a house call names its device; its other fields are on the phone
    elif kind in ("send", "share", "delete"):
        action = t(f"act_{kind}" if item else f"act_{kind}_bare", lang)
    elif kind == "unknown":
        action = t("act_unknown", lang)
        if lang != "ar":
            action += " " + (" ".join(_words_of(short)) or req.tool_name)
    else:
        action = t(f"act_{kind}", lang)
    # to whom
    who = ""
    if rec:
        prefix = "inv" if kind == "event" else "more"
        more = _count_phrase(len(rec) - 1, lang, prefix)
        who = t("invite" if kind == "event" else "to", lang, first=spoken_recipient(rec[0], lang), more=more)
    # through which account
    named = bool(server) and server.lower() not in OWN_SERVERS
    if kind == "unknown":
        via = t("via_unknown", lang, account=account_name(server, lang)) if named else t("via_unknown_none", lang)
    elif named:
        via = t("via_cart" if kind == "cart" else "via", lang, account=account_name(server, lang))
    else:
        via = ""
    # the first words or the item
    words = first_words(item) if item else ""
    item_part = t("item", lang, words=words) if words else ""
    return t("frame", lang, action=action, who=who, via=via, item=item_part,
             undo=undo_clause(undo, lang, days, bool(rec)))


def confirm_question_text(req, lang: str = "en", names: dict | None = None, undo_days: int | None = None,
                          how: dict | None = None) -> str:
    """The spoken question for a policy 'ask': sentence 1 (what, to whom, through which account, the first words or
    the item, whether it can be undone), then how to answer. The policy's reason is not spoken (design 2.1 rule 8);
    it is on the phone and in the event."""
    by = getattr(req, "confirm_by", "crown_or_phone") or "crown_or_phone"
    lang = "ar" if lang == "ar" else "en"
    return f"{first_sentence(req, lang, names, undo_days)} {answer_line(by, lang, how)}"


def deep_question_text(lang: str = "en", how: dict | None = None) -> str:
    lang = "ar" if lang == "ar" else "en"
    return f"{t('deep', lang)} {answer_line('crown_or_phone', lang, how)}"


def spoken_yes_reminder(by: str, lang: str = "en", how: dict | None = None) -> str:
    """Said once when a spoken yes answers a question that needs the crown or the phone."""
    lang = "ar" if lang == "ar" else "en"
    return f"{t('spoken_yes_reminder', lang)} {answer_line(by, lang, how)}"


def confirm_phone_text(req, question: str, lang: str = "en", timeout_s: float | None = None) -> str:
    """What the paired phone shows (design 2.4): the spoken question, then the tool's full name and account, every
    recipient in full, the full text, the policy's reason and the answer window. Never written to disk here."""
    lang = "ar" if lang == "ar" else "en"
    args = dict(getattr(req, "tool_input", None) or {})
    server, _short = tool_parts(req.tool_name)
    lines = [question, t("phone_tool", lang, tool=req.tool_name, account=server or "-")]
    rec = recipients(args)
    if rec:
        lines.append(t("phone_to", lang, who=", ".join(rec)))
    for txt in full_texts(args):
        lines.append(t("phone_text", lang, text=txt))
    if getattr(req, "reason", ""):
        lines.append(t("phone_reason", lang, reason=req.reason))
    if timeout_s:
        lines.append(t("phone_window", lang, s=int(timeout_s)))
    return "\n".join(lines)


HOW_TO_ANSWER_EN = {k: TEXT[f"answer_{k}"][0] for k in ("phone", "crown_or_phone", "voice_ok")}
HOW_TO_ANSWER_AR = {k: TEXT[f"answer_{k}"][1] for k in ("phone", "crown_or_phone", "voice_ok")}
SPOKEN_YES_REMINDER = {"en": TEXT["spoken_yes_reminder"][0], "ar": TEXT["spoken_yes_reminder"][1]}
