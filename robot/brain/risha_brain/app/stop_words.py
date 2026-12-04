"""Stop words in an utterance (review B02; round 4, step 2).

has_stop_word(): does the utterance hold a stop word anywhere? Then the body stops at once, before
anything else and without the model. This is the rule of review B02, unchanged: a stop word anywhere
stops the body, so "Fair enough" or Arabic "بس" used as "but" also stop it. A wrongly stopped body is the
accepted price; a missed stop is not.

is_stop_only(): is the utterance nothing but a stop command? Only then is the stop the whole answer. A
stop word alone, or with the robot's name, a polite or filler word and punctuation ("Stop!", "Risha,
stop please", "hold on", "قف يا ريشة", "خلاص بس"). Anything else ("Enough, that's close enough",
"Hang on, what time is it?") is passed to the model after the stop, with a note in the [state] line.

Both read the word lists from app_defaults.json: local_stop_words, local_stop_phrases and
stop_only_extra_words.

Round 4 fix after verification (V2, V8): the utterance and the lists are compared after fold(), so one
spelling in the list covers the others a person or a speech recogniser may write: Arabic vowel marks and
the doubling mark are dropped (قِف, توقّف), the stretched letter is dropped (قـف), presentation-form and
full-width letters become plain ones (ﻗﻒ, ｓｔｏｐ), أ إ آ become ا, ى becomes ي and ة becomes ه (إنتظر,
كفي, كفايه), typographic apostrophes become ' (That’s enough), letters spelled out one by one are joined
(s.t.o.p, S T O P), and digits are split from letters (stop1). fold() only ever adds stops: every
utterance the earlier rule stopped on is still stopped on (tests/test_round4_software.py checks this).
"""
from __future__ import annotations

import re
import unicodedata

_AR_MARKS = re.compile("[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]")   # vowel marks, tatweel
_AR_LETTERS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه"})
_APOSTROPHES = str.maketrans({"\u2019": "'", "\u2018": "'", "\u02bc": "'", "\u2032": "'", "`": "'"})
_SPELLED = re.compile(r"(?<![a-z])(?:[a-z][.\s\-]){2,}[a-z](?![a-z])")
_TOKEN = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?")


def fold(text: str) -> str:
    """One spelling for matching (module notes). Used on the utterance and on every list entry."""
    t = unicodedata.normalize("NFKC", text)
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Cf")      # zero-width and direction marks
    t = _AR_MARKS.sub("", t).translate(_AR_LETTERS).translate(_APOSTROPHES).lower()
    return _SPELLED.sub(lambda m: re.sub(r"[.\s\-]", "", m.group(0)), t)


def norm_words(text: str) -> list[str]:
    return _TOKEN.findall(fold(text))


def _lists(defaults: dict) -> tuple[set, list, set]:
    words = {fold(w) for w in defaults["local_stop_words"]}
    phrases = sorted({fold(p) for p in defaults.get("local_stop_phrases", [])}, key=len, reverse=True)
    extra = {fold(w) for w in defaults.get("stop_only_extra_words", [])}
    return words, phrases, extra


def _is_stop_token(t: str, words: set) -> bool:
    if t in words:
        return True
    if "'" in t and t.split("'", 1)[0] in words:        # "stop's", "wait'll"
        return True
    # Arabic words often carry a joined prefix (و, ف): "فقف", "وتوقف"
    return any(not w.isascii() and t.endswith(w) and len(t) <= len(w) + 2 for w in words)


def _phrase_rx(p: str) -> re.Pattern:
    return re.compile(r"(?<!\S)" + re.escape(p) + r"(?!\S)")


def has_stop_word(text: str, defaults: dict) -> bool:
    """True when the utterance holds a stop word anywhere ("please stop", "stop please", "wait",
    Arabic "قف"), in any supported language and spelling (review B02; round 4 fix V2). A local stop
    never waits for the model; a stop said by mistake costs only a sit."""
    if _earlier_rule(text, defaults):                   # everything the earlier rule stopped on, as before
        return True
    words, phrases, _extra = _lists(defaults)
    toks = norm_words(text)
    if any(_is_stop_token(t, words) for t in toks):
        return True
    joined = " ".join(toks)
    return any(_phrase_rx(p).search(joined) for p in phrases)


def _earlier_rule(text: str, defaults: dict) -> bool:
    """The rule of review B02 on the text as written, kept so that fold() can only add stops (a vowel
    mark glued between two words, for example, would otherwise join them into one)."""
    toks = re.findall(r"[^\W_]+(?:'[^\W_]+)?", text.lower())
    words = set(defaults["local_stop_words"])
    if any(t in words for t in toks):
        return True
    joined = " " + " ".join(toks) + " "
    if any(f" {p} " in joined for p in defaults.get("local_stop_phrases", [])):
        return True
    return any(not w.isascii() and any(t.endswith(w) and len(t) <= len(w) + 2 for t in toks) for w in words)


def is_stop_only(text: str, defaults: dict) -> bool:
    """True when the utterance is nothing but a stop command: once the stop words, stop phrases, the
    robot's name and polite or filler words (stop_only_extra_words) are taken out, nothing is left.
    Every repeat of a phrase is taken out ("hold on hold on hold on"; round 4 fix V8)."""
    words, phrases, extra = _lists(defaults)
    joined = " ".join(norm_words(text))
    found = False
    for p in phrases:
        joined, n = _phrase_rx(p).subn(" ", joined)
        found = found or n > 0
    for t in joined.split():
        if _is_stop_token(t, words):
            found = True
        elif t not in extra:
            return False
    return found
