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
     Fix round 3 (W3.1-W3.5) adds the grammar that was still missing: the present tense after لا or ما with
     the Gulf and Levantine endings ين and ون (لا تتحركين، ما تتحركون، لا تقربين), "stay" followed by "here",
     "still" or "where you are" (خليك هنا، ضل محلك), the Latin-letter stems with the endings for a woman or a
     group (wa2fi, stanni, la tit7arak), English misspellings (stahp, w8, enuf), every run of a repeated
     letter read as one or two letters (sstop, stoop, ستووب), and words that are a stop only alone ("Stay!",
     "one sec", ثانية). The rule marks which tokens belong to a stop command (_marks), which also tells
     is_stop_only what is left over.

Fix round 4 (R4): the body's safety no longer rests on this list. Any utterance heard while the body is active
holds it (R1, app/hold.py), so the list holds only the words and phrases whose plain everyday meaning is "stop
moving" or "wait", and the earlier rule "a change may only add stops" no longer applies. Words that mostly mean
something else inside a sentence (enough, بس, خلاص, يكفي, مكانك) stop only when said alone or shouted; words
that fail the test were removed (stop_stems.json, removed_in_fix_round_4). Whole words only: a list word
matches with و or ف joined in front, never inside another word (بس in ألبس, which the old two-letter prefix
rule found), and a doubled letter is read as written (stoop, bass are words); runs of three or more letters are
still read as one or two.

Fix round 5 (W5.5): a hyphen between two letters joins them into one word, so "wait-list" and "stop-watch" are
not stops ("s-t-o-p", letters spelled out, is still "stop"). Five everyday forms were added (don't budge, that's
far enough, hang about alone, o2fi, and يا بنت between alone words); the list of what was not added and why is in
stop_stems.json (not_added_in_fix_round_5).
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
# fix round 5 (W5.5): a hyphen between two letters or digits joins them into one word ("wait-list" is not "wait")
_HYPHEN_JOIN = re.compile(r"(?<=[^\W_])[-\u2010\u2011](?=[^\W_])")
# format characters (zero-width, direction marks): all of them lie in these two ranges (fix round 2 builds
# the table once instead of testing each character, so a 5,000-character check stays under 5 ms)
_CF = re.compile("[" + "".join(re.escape(chr(c)) for r in (range(0x20000), range(0xE0000, 0xE1000)) for c in r
                               if unicodedata.category(chr(c)) == "Cf") + "]")


_CF_CHARS = frozenset(chr(c) for r in (range(0x20000), range(0xE0000, 0xE1000)) for c in r
                      if unicodedata.category(chr(c)) == "Cf")
_FOLD_KEYS = frozenset(chr(c) for c in _FOLD_LETTERS)


def fold(text: str) -> str:
    """One spelling for matching (module notes). Used on the utterance and on every list entry.
    Round 7 (N-01): the format-character pass and the letter table run only when the text holds such a character
    (a set test on the text's own letters); the result is the same string as before."""
    t = text if unicodedata.is_normalized("NFKC", text) else unicodedata.normalize("NFKC", text)
    chars = set(t)
    if not _CF_CHARS.isdisjoint(chars):
        t = _CF.sub("", t)                                              # zero-width and direction marks
    t = _AR_MARKS.sub("", t)
    if not _FOLD_KEYS.isdisjoint(chars):
        t = t.translate(_FOLD_LETTERS)
    t = t.lower()
    t = _SPELLED.sub(lambda m: re.sub(r"[.\s\-]", "", m.group(0)), t)       # s-t-o-p, s.t.o.p first
    return _HYPHEN_JOIN.sub("", t) if "-" in t or "\u2010" in t or "\u2011" in t else t


def norm_words(text: str) -> list[str]:
    return _TOKEN.findall(fold(text))


def _key(defaults: dict) -> tuple:
    """Round 7 (N-01): the parts of the defaults the stop check reads, as a hashable key. It is built from the
    defaults on every call (a few microseconds), so a changed defaults dict is never read from a stale cache."""
    return (tuple(defaults["local_stop_words"]), tuple(defaults.get("local_stop_phrases", ())),
            tuple(defaults.get("stop_only_extra_words", ())))


def _lists(defaults: dict) -> tuple[set, list, set]:
    return _lists_for(_key(defaults))


@lru_cache(maxsize=8)
def _lists_for(key: tuple) -> tuple[set, list, set]:
    """The folded lists of one set of defaults (round 7, N-01: folded once per set of lists, not on every call;
    the result is the same as before). The returned sets are shared: callers never change them."""
    stop_words, stop_phrases, extra_words = key
    words = _Words(fold(w) for w in stop_words)
    phrases = sorted({fold(p) for p in stop_phrases}, key=len, reverse=True)
    extra = {fold(w) for w in extra_words}
    return words, phrases, extra


def _is_stop_token(t: str, words: set) -> bool:
    if t in words:
        return True
    if "'" in t and t.split("'", 1)[0] in words:        # "stop's", "wait'll"
        return True
    # an Arabic word may carry و or ف joined in front: "فقف", "وتوقف" (fix round 4: only these two, so that a
    # list word is never found inside another word, as بس was in ألبس)
    if t.isascii() or t[:1] not in _JOINED:
        return False                                    # (an ASCII token cannot end in an Arabic word)
    na = words.na if isinstance(words, _Words) else _non_ascii(words)
    return t[1:] in na                                  # (t itself was checked above)


_JOINED = ("و", "ف")                                # the letters joined in front of an Arabic word


def _non_ascii(words) -> frozenset:
    return frozenset(w for w in words if not w.isascii())


class _Words(set):
    """A word set that keeps its Arabic (non-ASCII) part at hand."""
    def __init__(self, items):
        super().__init__(items)
        self.na = _non_ascii(self)


@lru_cache(maxsize=1024)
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
    return _rule_fold(text, defaults, folded) or _rule_stems(text, folded, defaults)


def stop_and_pure(text: str, defaults: dict) -> tuple[bool, bool]:
    """Round 7 (N-01): (has_stop_word(text), has_stop_word(text) and is_stop_only(text)) with the text folded once
    for both. The same answers as the two functions called one after the other (an exact-match test holds it)."""
    b02 = _rule_b02(text, defaults)
    folded = fold(text)
    if not (b02 or _rule_fold(text, defaults, folded) or _rule_stems(text, folded, defaults)):
        return False, False
    key = _key(defaults)
    words, _phrases, _extra = _lists_for(key)
    extra, phrase_rxs = _only_tables(key)
    return True, _stop_only(_fold2(text, folded), defaults, words, extra, phrase_rxs)


def _rule_fold(text: str, defaults: dict, folded: str | None = None) -> bool:
    """Fix round 1 (V2): the lists of app_defaults.json after fold()."""
    words, phrases, _extra = _lists(defaults)
    toks = _TOKEN.findall(fold(text) if folded is None else folded)
    if any(_is_stop_token(t, words) for t in set(toks)):    # round 7 (N-01): each different word once
        return True
    joined = " ".join(toks)
    return any(p in joined and _phrase_rx(p).search(joined) for p in phrases)   # (the pattern holds p itself)


def _rule_b02(text: str, defaults: dict) -> bool:
    """The rule of review B02 on the text as written, kept so that the newer rules can only add stops (a
    vowel mark glued between two words, for example, would otherwise join them into one)."""
    toks = re.findall(r"[^\W_]+(?:'[^\W_]+)?", _HYPHEN_JOIN.sub("", text.lower()))     # (W5.5: wait-list)
    words, na = _b02_words(tuple(defaults["local_stop_words"]))        # round 7 (N-01): built once per list
    if any(t in words for t in toks):
        return True
    joined = " " + " ".join(toks) + " "
    if any(f" {p} " in joined for p in defaults.get("local_stop_phrases", [])):
        return True
    # (na: an Arabic word, alone or with و or ف in front)
    return any(t in na or (t[:1] in _JOINED and t[1:] in na) for t in set(toks) if not t.isascii())


_earlier_rule = _rule_b02          # the name the fix round 1 tests use


@lru_cache(maxsize=8)
def _b02_words(stop_words: tuple) -> tuple[frozenset, frozenset]:
    words = frozenset(stop_words)
    return words, _non_ascii(words)


# ----------------------------------------------------------------------------- fix rounds 2 and 3: grammar

_STEMS_FILE = Path(__file__).resolve().parent.parent / "data" / "stop_stems.json"
_KEYBOARD = str.maketrans({"ک": "ك", "ڪ": "ك", "ګ": "ك", "گ": "ق", "چ": "ك", "ی": "ي", "ے": "ي", "ۍ": "ي",
                           "ې": "ي", "ێ": "ي", "ى": "ي", "ە": "ه", "ہ": "ه", "ھ": "ه", "ۀ": "ه", "ۃ": "ه",
                           "ة": "ه", "ڤ": "ف", "پ": "ب", "ٱ": "ا", "أ": "ا", "إ": "ا", "آ": "ا"})
_KEYBOARD_RX = re.compile("[" + "".join(chr(c) for c in _KEYBOARD) + "]")
_RUN2 = re.compile(r"(.)\1+")
_TOKEN2 = re.compile(r"[^\W_]+(?:'[^\W_]+)?")     # digits stay in a word: 5alas, wa2ef, la7za, st0p


def _fold2(text: str, folded: str | None = None) -> str:
    """fold() plus the Persian and Urdu keyboard letters."""
    t = fold(text) if folded is None else folded
    return t.translate(_KEYBOARD) if _KEYBOARD_RX.search(t) else t


def _words(text: str) -> tuple:
    return tuple(_TOKEN2.findall(_fold2(text)))


@lru_cache(maxsize=1)
def _grammar() -> dict:
    """The stem table, expanded once into sets of whole forms (some thousands of strings)."""
    data = json.loads(_STEMS_FILE.read_text(encoding="utf-8"))
    endings = {k: [_fold2(e) for e in v] for k, v in data["endings"].items()}
    prefixes = [""] + [_fold2(p) for p in data["joined_prefixes"]]
    negs = {k: {_fold2(n) for n in v} for k, v in data["negations"].items()}
    forms, after_neg = set(), {}                        # after_neg: form -> the negation words it needs
    alone_forms: set = set()                            # fix round 4: stops only when said alone (alone rows)
    for row in data["arabic_stems"]:
        stem, neg = _fold2(row["stem"]), row.get("after_negation")
        for e in endings[row["endings"]]:
            if row.get("alone"):
                alone_forms |= {p + stem + e for p in prefixes}
            elif neg:
                f = stem + e
                after_neg.setdefault(f, set()).update(negs[neg])
                for n in negs[neg]:                     # the negation joined in front: لاتتحرك، ماتتحركين
                    forms.add(n + f)
            else:
                for p in prefixes:
                    forms.add(p + stem + e)
    lend = data["latin_endings"]
    latin_neg = set(data["latin_negations"])
    for r in data["latin_words"]:
        (alone_forms if r.get("alone") else forms).add(_fold2(r["word"]))
    for row in data["latin_stems"]:
        out = set(row["forms"]) | {s + e for s in row["stems"] for e in lend[row["endings"]]}
        if row.get("forms_take_endings"):
            out |= {f + e for f in row["forms"] for e in lend[row["endings"]]}
        out = {_fold2(f) for f in out}
        if row.get("after_negation"):
            for f in out:
                after_neg.setdefault(f, set()).update(latin_neg)
        else:
            forms |= out
    for key in ("english_words", "english_misspellings"):
        forms |= {_fold2(r["word"]) for r in data[key]}
    phrases = {tuple(_words(r["phrase"])) for r in data["english_phrases"]}
    stay = data["arabic_stay"]
    stay_verbs = {p + _fold2(v) for v in stay["verbs"] for p in prefixes}
    stay_places = {_fold2(v) for v in stay["places"]} | alone_forms      # ضل مكانك: an alone word after 'stay'
    alone = {tuple(_words(r["phrase"])): bool(r["pure"]) for key in ("english_alone", "arabic_alone")
             for r in data[key]}
    alone.update({(f,): True for f in alone_forms})
    shout = [_fold2(r["phrase"]) for key in ("english_alone", "arabic_alone") for r in data[key] if r.get("shouted")]
    shout_rx = re.compile(r"(?<![^\W_])(?:" + "|".join("".join(re.escape(ch) + "+" for ch in w) for w in shout)
                          + r")\s*!") if shout else None
    extra = {_fold2(w) for w in data.get("stop_only_extra_words", [])}
    vocab = (forms | set(after_neg) | {w for p in phrases for w in p} | stay_verbs | stay_places
             | {w for p in alone for w in p} | {n for v in negs.values() for n in v} | latin_neg)
    by_first: dict = {}
    for p in phrases | set(alone):
        by_first.setdefault(p[0], []).append(p)
    return {"forms": forms, "after_neg": after_neg, "phrases": phrases, "alone": alone, "by_first": by_first,
            "shout_rx": shout_rx, "stay_verbs": stay_verbs, "stay_places": stay_places, "extra": extra, "vocab": vocab,
            "by_one": _by_one(vocab)}


def _by_one(vocab: set) -> dict:
    """Each table word under its spelling with every run of a repeated letter read as one letter."""
    out: dict = {}
    for v in vocab:
        if not re.search("(?!ا)(.)\\1\\1|اا", v):          # (a table word never has a run of three, nor اا)
            out.setdefault(_RUN2.sub(r"\1", v), []).append((v, tuple(len(m.group(0)) for m in _RUN_ANY.finditer(v))))
    return out


_RUN_ANY = re.compile(r"(.)\1*")


def _runs(t: str) -> tuple[str, list]:
    """The token with every run of one letter read as one letter, and the length of each run: what
    _RUN2.sub(r"\1", t) and the lengths of _RUN_ANY.finditer(t) give for a token with no line break."""
    letters: list = []
    lens: list = []
    prev = None
    for ch in t:
        if ch == prev:
            lens[-1] += 1
        else:
            letters.append(ch)
            lens.append(1)
            prev = ch
    return "".join(letters), lens


@lru_cache(maxsize=8192)
def _cands(t: str) -> tuple:
    """The ways to read a token: as written, and with each run of three or more of the same letter as one or as
    two letters (stooop, waaait, خلااااص); a doubled letter is read as written (fix round 4: stoop and bass are
    words). Only the readings that are words of the table are
    kept: a table word with every run read as one letter is looked up, then each of its runs must be no longer
    than the token's run and at most two letters. So the cost does not grow with the number of runs."""
    if "\n" in t:                                       # (the patterns' "." skips a line break: the old way)
        one, tr = _RUN2.sub(r"\1", t), None
    else:
        one, tr = _runs(t)                              # round 7 (N-01): one pass instead of two patterns
    words = _grammar()["by_one"].get(one)
    if not words:
        return (t,)
    if tr is None:
        tr = [len(m.group(0)) for m in _RUN_ANY.finditer(t)]
    out = [t]
    for w, wr in words:
        if w != t and all(wl == tl or (tl >= 3 and wl <= 2) for tl, wl in zip(tr, wr)):   # a run of 2 stays 2
            out.append(w)
    return tuple(out)


def _marks(toks: list[str], defaults: dict | None = None, g: dict | None = None) -> tuple[list[bool], bool, bool]:
    """Which tokens are part of a stop command (fix round 3). Returns (marks, alone, alone_pure):
      a stop form of the table (any reading of the token);
      a 'do not' form right after its negation (both tokens are marked): لا تتحركين، la tit7arak;
      a 'stay' word followed by a place word, the name or يا allowed between (خليك هنا، ضل يا ريشة هون);
      an English phrase (stand still, stay right there, hold your horses);
    alone: the utterance is an 'alone' word or phrase ("Stay!", "One sec", "ثانية") plus only the name, polite
    and filler words; alone_pure: every such phrase is a pure one."""
    g = g or _grammar()
    forms, after_neg, by_first = g["forms"], g["after_neg"], g["by_first"]
    cands = [_cands(t) for t in toks]
    n = len(toks)
    marks = [False] * n
    alone_hits = []
    for i, cs in enumerate(cands):
        for c in cs:
            if c in forms:
                marks[i] = True
            elif c in after_neg and i > 0 and any(x in after_neg[c] for x in cands[i - 1]):
                marks[i] = marks[i - 1] = True
            elif c in g["stay_verbs"]:
                j = i + 1
                while j < n and toks[j] in ("يا", "ريشه", "ريشا", "risha"):
                    j += 1
                if j < n and any(x in g["stay_places"] or x in forms for x in cands[j]):   # ضل محلك
                    marks[i] = marks[j] = True
            for p in by_first.get(c, ()):
                k = len(p)
                if i + k <= n and all(p[m] in cands[i + m] for m in range(1, k)):
                    if p in g["phrases"]:
                        for m in range(k):
                            marks[i + m] = True
                    else:
                        alone_hits.append((i, k, g["alone"][p]))
    alone_hits = [h for h in alone_hits if not all(marks[h[0]:h[0] + h[1]])]   # "easy easy" is a phrase
    if not alone_hits:
        return marks, False, False
    taken = list(marks)
    for i, k, _pure in alone_hits:
        for m in range(k):
            taken[i + m] = True
    extra = _all_extra(defaults)
    rest_ok = all(taken[i] or toks[i] in extra for i in range(n))
    return marks, rest_ok, rest_ok and all(p for _i, _k, p in alone_hits)


def _all_extra(defaults: dict | None) -> set:
    """The words a pure stop may carry: the name, polite and filler words (both files), and the stand-in for a
    phrase of app_defaults.json that is_stop_only has taken out."""
    extra = set(_grammar()["extra"]) | {"\x00"}
    if defaults is not None:
        extra |= _extra_defaults(tuple(defaults.get("stop_only_extra_words", ())))
    return extra


@lru_cache(maxsize=4)
def _extra_defaults(words: tuple) -> frozenset:
    return frozenset(_fold2(w) for w in words) | frozenset(fold(w) for w in words)


def _rule_stems(text: str, folded: str | None = None, defaults: dict | None = None) -> bool:
    """Fix rounds 2 and 3: the grammar of data/stop_stems.json (module notes)."""
    toks = _TOKEN2.findall(_fold2(text, folded))
    forms = _grammar()["forms"]
    if any(c in forms for t in toks for c in _cands(t)):
        return True                                     # a stop form: no need to look further
    rx = _grammar()["shout_rx"]
    if rx is not None and "!" in text and rx.search(_fold2(text, folded)):
        return True                                     # "Stay! what are you doing?": shouted, it is a command
    marks, alone, _pure = _marks(toks, defaults)
    return any(marks) or alone


# ----------------------------------------------------------------------------- a pure stop command

def is_stop_only(text: str, defaults: dict) -> bool:
    """True when the utterance is nothing but a stop command: once the stop words and phrases of every
    rule (any form of a stem too: "توقفي يا ريشة", "لا تتحركين", "خلج مكانج", "Hold up!", "Stand still"), the
    robot's name and polite or filler words (stop_only_extra_words in app_defaults.json and stop_stems.json)
    are taken out, nothing is left. Every repeat of a phrase is taken out ("hold on hold on hold on"; fix
    round 1, V8). An 'alone' word that may also be an answer ("Easy.") stops the body but is not a pure stop."""
    key = _key(defaults)
    words, _phrases, _extra = _lists_for(key)
    extra, phrase_rxs = _only_tables(key)
    return _stop_only(_fold2(text), defaults, words, extra, phrase_rxs)


@lru_cache(maxsize=8)
def _only_tables(key: tuple) -> tuple[set, tuple]:
    """Round 7 (N-01): is_stop_only's word set and phrase patterns, built once per set of lists (the same
    construction as before, in the same order)."""
    _words_, phrases, extra = _lists_for(key)
    g = _grammar()
    extra = extra | g["extra"] | {_fold2(w) for w in extra}
    rxs = tuple((p, _phrase_rx(p)) for p in sorted(set(phrases) | {_fold2(p) for p in phrases}, key=len,
                                                   reverse=True))
    return extra, rxs


def _stop_only(folded2: str, defaults: dict, words, extra: set, phrase_rxs: tuple) -> bool:
    toks = _TOKEN2.findall(folded2)
    joined = " ".join(toks)
    found = False
    for p, rx in phrase_rxs:
        if p not in joined:
            continue                                            # (the pattern holds p itself: no match)
        joined, n = rx.subn(" \x00 ", joined)                 # the phrases of app_defaults.json
        found = found or n > 0
    toks = joined.split()
    marks, alone, alone_pure = _marks(toks, defaults)
    if alone and not alone_pure:
        return False
    found = found or alone
    for t, h in zip(toks, marks):
        if t == "\x00" or h or _is_stop_token(t, words) or _is_stop_token(fold(t), words):
            found = True
        elif t in extra:
            continue
        elif alone:
            continue                                        # the alone phrase itself ("one sec")
        else:
            return False
    return found
