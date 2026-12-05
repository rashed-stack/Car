"""Stop words in an utterance (review B02; round 4, step 2; fix rounds 1 and 2).

has_stop_word(): does the utterance hold a stop word anywhere? Then the body stops at once, before
anything else and without the model. This is the rule of review B02: a stop word anywhere stops the body,
so "Fair enough", "don't stop" or Arabic "بس" used as "but" also stop it. A wrongly stopped body is the
accepted price; a missed stop is not.

is_stop_only(): is the utterance nothing but a stop command? Only then is the stop the whole answer. A
stop word alone, or with the robot's name, a polite or filler word and punctuation ("Stop!", "Risha,
stop please", "hold on", "قف يا ريشة", "خلاص بس", "توقفي يا ريشة"). Anything else ("Enough, that's close
enough", "Hang on, what time is it?") is passed to the model after the stop, with a note in the [state] line.

Three rules run side by side, and a stop by any of them stops the body, so each newer rule can only add
stops:
  1. review B02: the word lists in app_defaults.json (local_stop_words, local_stop_phrases), on the text
     as written (_rule_b02).
  2. fix round 1 (V2, V8): the same lists after fold(): Arabic vowel marks and the doubling mark dropped,
     the stretched letter dropped, presentation-form and full-width letters made plain, أ إ آ to ا, ى to ي,
     ة to ه, typographic apostrophes to ', letters spelled out one by one joined, digits split from letters
     (_rule_fold).
  3. fix round 2 (N1, N2): stems and grammar from data/stop_stems.json (_rule_stems). Arabic verbs change
     with who is spoken to, so a list of spellings always misses forms. Each Arabic stem is matched with
     the endings for a man, a woman, two people and a group (قف، قفي، قفا، قفوا، قفن), with و or ف joined
     in front, before or after the robot's name; "do not move" needs لا or ما before it (لا تتحركي). On
     top of fold(), Persian and Urdu keyboard letters are folded to the Arabic ones (ک to ك, ی and ے to
     ي, ە and ہ to ه; گ, the Gulf way to write the g sound of ق as in وگف, to ق; چ, the Gulf ch of the
     feminine 'you' as in مكانچ, to ك), and a letter written three or more times is tried as one and as two
     (stooop, waaait, خلااااص). Arabic in Latin letters (khalas, 5alas, wagef, wa2ef, istanna, lahza) and
     the English words and phrases (hold up, don't move, stay still, cut it out) are in the same file.
"""
from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

_AR_MARKS = re.compile("[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]")   # vowel marks, tatweel
_AR_LETTERS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه"})
_APOSTROPHES = str.maketrans({"\u2019": "'", "\u2018": "'", "\u02bc": "'", "\u2032": "'", "`": "'"})
_FOLD_LETTERS = {**_AR_LETTERS, **_APOSTROPHES}     # one pass (the two tables share no letter)
_SPELLED = re.compile(r"(?<![a-z])(?:[a-z][.\s\-]){2,}[a-z](?![a-z])")
_TOKEN = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?")
# format characters (zero-width, direction marks): all of them lie in these two ranges (fix round 2 builds
# the table once instead of testing each character, so a 5,000-character check stays under 5 ms)
_CF = re.compile("[" + "".join(re.escape(chr(c)) for r in (range(0x20000), range(0xE0000, 0xE1000)) for c in r
                               if unicodedata.category(chr(c)) == "Cf") + "]")


def fold(text: str) -> str:
    """One spelling for matching (module notes). Used on the utterance and on every list entry."""
    t = text if unicodedata.is_normalized("NFKC", text) else unicodedata.normalize("NFKC", text)
    t = _CF.sub("", t)                                                  # zero-width and direction marks
    t = _AR_MARKS.sub("", t).translate(_FOLD_LETTERS).lower()
    return _SPELLED.sub(lambda m: re.sub(r"[.\s\-]", "", m.group(0)), t)


def norm_words(text: str) -> list[str]:
    return _TOKEN.findall(fold(text))


def _lists(defaults: dict) -> tuple[set, list, set]:
    words = _Words(fold(w) for w in defaults["local_stop_words"])
    phrases = sorted({fold(p) for p in defaults.get("local_stop_phrases", [])}, key=len, reverse=True)
    extra = {fold(w) for w in defaults.get("stop_only_extra_words", [])}
    return words, phrases, extra


def _is_stop_token(t: str, words: set) -> bool:
    if t in words:
        return True
    if "'" in t and t.split("'", 1)[0] in words:        # "stop's", "wait'll"
        return True
    # Arabic words often carry a joined prefix (و, ف) of at most two letters: "فقف", "وتوقف"
    if t.isascii():
        return False                                    # (an ASCII token cannot end in an Arabic word)
    na = words.na if isinstance(words, _Words) else _non_ascii(words)
    return t[1:] in na or t[2:] in na                   # (t itself was checked above)


def _non_ascii(words) -> frozenset:
    return frozenset(w for w in words if not w.isascii())


class _Words(set):
    """A word set that keeps its Arabic (non-ASCII) part at hand."""
    def __init__(self, items):
        super().__init__(items)
        self.na = _non_ascii(self)


def _phrase_rx(p: str) -> re.Pattern:
    return re.compile(r"(?<!\S)" + re.escape(p) + r"(?!\S)")


def has_stop_word(text: str, defaults: dict) -> bool:
    """True when the utterance holds a stop word anywhere ("please stop", "stop please", "wait",
    Arabic "قف", "توقفي", "انتظروا"), in any supported language, spelling or grammatical form (review B02;
    fix rounds 1 and 2). The three rules of the module notes run side by side, so a newer rule only adds
    stops. A local stop never waits for the model; a stop said by mistake costs only a sit."""
    if _rule_b02(text, defaults):
        return True
    folded = fold(text)
    return _rule_fold(text, defaults, folded) or _rule_stems(text, folded)


def _rule_fold(text: str, defaults: dict, folded: str | None = None) -> bool:
    """Fix round 1 (V2): the lists of app_defaults.json after fold()."""
    words, phrases, _extra = _lists(defaults)
    toks = _TOKEN.findall(fold(text) if folded is None else folded)
    if any(_is_stop_token(t, words) for t in toks):
        return True
    joined = " ".join(toks)
    return any(_phrase_rx(p).search(joined) for p in phrases)


def _rule_b02(text: str, defaults: dict) -> bool:
    """The rule of review B02 on the text as written, kept so that the newer rules can only add stops (a
    vowel mark glued between two words, for example, would otherwise join them into one)."""
    toks = re.findall(r"[^\W_]+(?:'[^\W_]+)?", text.lower())
    words = set(defaults["local_stop_words"])
    if any(t in words for t in toks):
        return True
    joined = " " + " ".join(toks) + " "
    if any(f" {p} " in joined for p in defaults.get("local_stop_phrases", [])):
        return True
    na = _non_ascii(words)                              # a token that ends in an Arabic word after a
    return any(t[k:] in na for t in set(toks) if not t.isascii() for k in (0, 1, 2))   # prefix of 0-2 letters


_earlier_rule = _rule_b02          # the name the fix round 1 tests use


# ----------------------------------------------------------------------------- fix round 2: stems

_STEMS_FILE = Path(__file__).resolve().parent.parent / "data" / "stop_stems.json"
_KEYBOARD = str.maketrans({"ک": "ك", "ڪ": "ك", "ګ": "ك", "گ": "ق", "چ": "ك", "ی": "ي", "ے": "ي", "ۍ": "ي",
                           "ې": "ي", "ێ": "ي", "ى": "ي", "ە": "ه", "ہ": "ه", "ھ": "ه", "ۀ": "ه", "ۃ": "ه",
                           "ة": "ه", "ڤ": "ف", "پ": "ب", "ٱ": "ا", "أ": "ا", "إ": "ا", "آ": "ا"})
_KEYBOARD_RX = re.compile("[" + "".join(chr(c) for c in _KEYBOARD) + "]")
_RUN3 = re.compile(r"(.)\1{2,}")
_ALEFS = re.compile("ا{2,}")
_RUN2 = re.compile(r"(.)\1+")
_TOKEN2 = re.compile(r"[^\W_]+(?:'[^\W_]+)?")     # digits stay in a word: 5alas, wa2ef, la7za


def _fold2(text: str, folded: str | None = None) -> str:
    """fold() plus the Persian and Urdu keyboard letters."""
    t = fold(text) if folded is None else folded
    return t.translate(_KEYBOARD) if _KEYBOARD_RX.search(t) else t


@lru_cache(maxsize=1)
def _grammar() -> dict:
    """The stem table, expanded once into sets of whole forms (a few thousand strings)."""
    data = json.loads(_STEMS_FILE.read_text(encoding="utf-8"))
    endings = data["endings"]
    prefixes = [""] + [_fold2(p) for p in data["joined_prefixes"]]
    forms, after_neg = set(), set()
    for row in data["arabic_stems"]:
        stem = _fold2(row["stem"])
        target = after_neg if row.get("after_negation") else forms
        for e in endings[row["endings"]]:
            for p in prefixes:
                target.add(p + stem + _fold2(e))
    latin = {_fold2(r["word"]) for r in data["latin_words"]} | {_fold2(r["word"]) for r in data["english_words"]}
    phrases = sorted({" ".join(_TOKEN2.findall(_fold2(r["phrase"]))) for r in data["english_phrases"]},
                     key=len, reverse=True)
    vocab = forms | after_neg | latin | {w for p in phrases for w in p.split()}
    return {"forms": forms | latin, "after_neg": after_neg, "phrases": phrases, "vocab": vocab,
            "vocab1": {_RUN2.sub(r"\1", v) for v in vocab},
            "negations": {_fold2(n) for n in data["negations"]},
            "extra": {_fold2(w) for w in data.get("stop_only_extra_words", [])}}


def _variants(tok: str) -> list[str]:
    """The token, and with every letter run of three or more as one and as two letters (at most 64)."""
    t = _ALEFS.sub("ا", tok)
    runs = list(_RUN3.finditer(t))
    if not runs:
        return [tok, t] if t != tok else [tok]
    out = [tok]
    for mask in range(min(1 << len(runs), 64)):
        parts, pos = [], 0
        for k, m in enumerate(runs):
            parts.append(t[pos:m.start()])
            parts.append(m.group(1) * (2 if mask >> k & 1 else 1))
            pos = m.end()
        parts.append(t[pos:])
        v = _ALEFS.sub("ا", "".join(parts))
        out.append(v)
    return out


def _canon(tokens: list[str], vocab: set) -> list[str]:
    """Each token as its first variant that is a stop form or phrase word, else as written."""
    if not (_RUN3.search(" ".join(tokens)) or any("اا" in t for t in tokens)):
        return tokens
    return [_canon_token(t) if (_RUN3.search(t) or "اا" in t) else t for t in tokens]


@lru_cache(maxsize=4096)
def _canon_token(t: str) -> str:
    g = _grammar()
    if _RUN2.sub(r"\1", t) not in g["vocab1"]:
        return t                    # no way to read it as a stop word: every run as one letter is no stop word
    vocab = g["vocab"]
    vs = _variants(t)
    return next((v for v in vs if v in vocab), vs[-1] if len(vs) > 1 else t)


def _stem_tokens(toks: list[str], g: dict) -> list[bool]:
    """For each token: is it a stop form? A 'do not move' form counts only after لا or ما."""
    hits = []
    for i, t in enumerate(toks):
        hit = t in g["forms"]
        if not hit and t in g["after_neg"] and i > 0 and toks[i - 1] in g["negations"]:
            hit = True
        hits.append(hit)
    return hits


def _rule_stems(text: str, folded: str | None = None) -> bool:
    """Fix round 2 (N1, N2): the stem table of data/stop_stems.json."""
    g = _grammar()
    toks = _canon(_TOKEN2.findall(_fold2(text, folded)), g["vocab"])
    if any(_stem_tokens(toks, g)):
        return True
    joined = " ".join(toks)
    return any(_phrase_rx(p).search(joined) for p in g["phrases"])


# ----------------------------------------------------------------------------- a pure stop command

def is_stop_only(text: str, defaults: dict) -> bool:
    """True when the utterance is nothing but a stop command: once the stop words and phrases of every
    rule (any form of a stem too: "توقفي يا ريشة", "لا تتحركوا", "Hold up!"), the robot's name and polite
    or filler words (stop_only_extra_words in app_defaults.json and stop_stems.json) are taken out, nothing
    is left. Every repeat of a phrase is taken out ("hold on hold on hold on"; fix round 1, V8)."""
    words, phrases, extra = _lists(defaults)
    g = _grammar()
    extra = extra | g["extra"] | {_fold2(w) for w in extra}
    joined = " ".join(_canon(_TOKEN2.findall(_fold2(text)), g["vocab"]))
    found = False
    for p in sorted(set(phrases) | {_fold2(p) for p in phrases} | set(g["phrases"]), key=len, reverse=True):
        joined, n = _phrase_rx(p).subn(" \x00 ", joined)
        found = found or n > 0
    toks = joined.split()
    hits = _stem_tokens(toks, g)
    for i, (t, h) in enumerate(zip(toks, hits)):
        if t == "\x00" or h or _is_stop_token(t, words) or _is_stop_token(fold(t), words):
            found = True
        elif t in extra:
            continue
        elif t in g["negations"] and i + 1 < len(toks) and toks[i + 1] in g["after_neg"]:
            continue                                        # the لا / ما of "لا تتحرك"
        else:
            return False
    return found
