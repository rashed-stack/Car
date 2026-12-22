"""Round 7 (decision 21, the critic's N-01): plan_turn and the stop check were made faster (the folded stop lists are
built once per set of lists, the text is folded once for the stop check and the pure-stop check, and two passes of
fold() run only when the text holds a character they change). The answers must be exactly the old ones.

THE ORACLE. `tests/data/stop_words_round6_reference.py.txt` is the stop_words.py of commit 1f4f479 (the start of round
7), byte for byte; its sha256 is pinned below, so it cannot drift. It is loaded as a module of its own that reads the
SAME data files as the live code (stop_stems.json and the defaults), so a later change of the word lists changes both
sides alike and the comparison stays meaningful. A later change of the stop RULE itself makes this test fail on
purpose: whoever makes it must replace the oracle in the same change and say so. The old plan_turn is two lines
(has_stop_word, then is_stop_only when there is a stop) and is written out here.

THE TEXTS. 20,000+ seeded texts (random.Random(7)): the three tests' own 5,000-character texts and their stretched and
random variants, English, Arabic, mixed, long, list words and stems with every ending, Latin-letter Arabic, spelled
letters, hyphens, apostrophes, shouts, vowel marks, the stretched letter, zero-width and direction marks, presentation
forms, full-width letters, Persian keyboard letters, and the 600 ordinary home sentences of tests/data.
Every text: has_stop_word, is_stop_only, fold, norm_words and the whole TurnPlan (active and at rest) are compared.
"""
import hashlib
import importlib.util
import json
import random
import sys
import unicodedata
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

from risha_brain.app import stop_words as live  # noqa: E402
from risha_brain.app.config import load_config  # noqa: E402
from risha_brain.app.hold import TurnPlan, plan_turn  # noqa: E402

HERE = Path(__file__).resolve().parent
ORACLE = HERE / "data" / "stop_words_round6_reference.py.txt"
ORACLE_SHA256 = "2f7be77e465c29a8f412915e2fd0b3622ce4aaba8b64feacc1fa95b46fbdc8b7"
SEED = 7
N_RANDOM = 20000


def _oracle():
    src = ORACLE.read_bytes()
    assert hashlib.sha256(src).hexdigest() == ORACLE_SHA256, "the frozen oracle was changed"
    name = "stop_words_round6_reference"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_loader(name, loader=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__file__ = live.__file__                 # so that it reads the same data/stop_stems.json as the live code
    exec(compile(src.decode("utf-8"), str(ORACLE), "exec"), mod.__dict__)
    assert mod._STEMS_FILE == live._STEMS_FILE
    sys.modules[name] = mod
    return mod


def _old_plan(ref, text, active, defaults, doing=()):
    stop = ref.has_stop_word(text, defaults)
    pure = stop and ref.is_stop_only(text, defaults)
    return TurnPlan(active=bool(active), hold=bool(active), stop=stop, pure=pure, restrict=stop and bool(active),
                    doing=tuple(doing) if active else ())


def defaults():
    return load_config(skills_dirs=[]).defaults


def _vocab(d):
    stems = json.loads(live._STEMS_FILE.read_text(encoding="utf-8"))
    words = list(d["local_stop_words"]) + list(d.get("local_stop_phrases", [])) + list(d.get("stop_only_extra_words", []))
    for row in stems["arabic_stems"]:
        for e in stems["endings"][row["endings"]]:
            words.append(row["stem"] + e)
            for n in stems["negations"].get(row.get("after_negation") or "", []):
                words.append(n + " " + row["stem"] + e)
                words.append(n + row["stem"] + e)
    for key in ("latin_words", "english_words", "english_misspellings"):
        words += [r["word"] for r in stems[key]]
    for row in stems["latin_stems"]:
        words += list(row["forms"]) + [s + e for s in row["stems"] for e in stems["latin_endings"][row["endings"]]]
    for key in ("english_phrases", "english_alone", "arabic_alone"):
        words += [r["phrase"] for r in stems[key]]
    words += list(stems["arabic_stay"]["verbs"]) + list(stems["arabic_stay"]["places"])
    words += list(stems["joined_prefixes"]) + list(stems.get("stop_only_extra_words", []))
    return sorted(set(w for w in words if isinstance(w, str) and w))


ORDINARY_EN = ("the kitchen light is on", "what time is it", "play some music", "turn the heating up a bit",
               "can you look at me", "stopwatch", "unstoppable", "the waiter is coming", "bass guitar", "fair enough",
               "don't stop", "wait-list", "stop-watch", "s-t-o-p", "s.t.o.p", "s t o p", "stoop", "stooooop",
               "waaaait", "hold your horses", "stand still", "stay right there", "one sec", "easy", "Stay!",
               "hang about", "that's far enough", "don't budge", "cut it out", "w8", "enuf", "stahp")
ORDINARY_AR = ("كيف حالك اليوم يا صديقي", "افتح النور في المطبخ", "شغل الموسيقى", "بسيط", "مبسوط", "وقفة",
               "توقفت السيارة", "كفاءة", "هل تتحرك؟", "مكان جميل", "ألبس", "خلاص", "بس", "يكفي", "مكانك", "ثانية",
               "خليك هنا", "ضل محلك", "لا تتحركين", "ما تتحركون يا ريشة", "خلج مكانج", "قف يا ريشة", "توقفي",
               "خلااااااص ستوووووب", "وگف", "مكانچ", "يا بنت")
LATIN_AR = ("khalas", "5alas", "wagef", "wa2ef", "wa2fi", "istanna", "lahza", "la7za", "o2fi", "stanni", "la tit7arak",
            "risha stanni", "st0p")
NOISE = ("\u200b", "\u200c", "\u200d", "\u200e", "\u200f", "\u2060", "\ufeff", "\u061c", "\u0640", "\u064e", "\u064b",
         "\u0651", "\u0652", "\u0670", "-", "\u2010", "\u2011", "'", "\u2019", "\u2018", "\u02bc", "`", "!", "?", ".", ",",
         "،", "؟", " ", "  ", "\n", "\t", "3", "7", "2")
SWAPS = {"ي": ("ی", "ى", "ے"), "ك": ("ک", "ڪ"), "ه": ("ە", "ہ", "ة"), "ا": ("أ", "إ", "آ", "ٱ"), "ق": ("گ",),
         "ف": ("ڤ",)}


def _mutate(rnd, w):
    out = []
    for ch in w:
        r = rnd.random()
        if r < 0.08:
            out.append(ch * rnd.randint(2, 7))                     # stretched or doubled letters
        elif r < 0.12 and ch in SWAPS:
            out.append(rnd.choice(SWAPS[ch]))                      # keyboard and spelling variants
        elif r < 0.15 and ch.isalpha() and ch.isascii():
            out.append(chr(ord(ch.lower()) - ord("a") + 0xFF41) if ch.lower() in "abcdefghijklmnopqrstuvwxyz"
                       else ch)                                    # full-width letters
        elif r < 0.18 and ch.isalpha():
            out.append(ch.upper())
        else:
            out.append(ch)
        if rnd.random() < 0.05:
            out.append(rnd.choice(NOISE))
    s = "".join(out)
    if rnd.random() < 0.05:
        s = unicodedata.normalize("NFKD", s)
    if rnd.random() < 0.03:
        s = " ".join(s)                                            # letters spelled out one by one
    return s


def corpus(d):
    rnd = random.Random(SEED)
    vocab = _vocab(d)
    data = json.loads((HERE / "data" / "ordinary_home_sentences.json").read_text(encoding="utf-8"))
    data3 = json.loads((HERE / "data" / "ordinary_home_sentences_r3.json").read_text(encoding="utf-8"))
    plain = list(data["english"]) + list(data["arabic"]) + list(data3["english"]) + list(data3["arabic"])
    plain += list(ORDINARY_EN) + list(ORDINARY_AR) + list(LATIN_AR)
    texts = list(plain) + list(vocab)
    # the three speed tests' own texts, exactly, and their cut variants
    r3 = random.Random(3)
    w3 = [" ".join("".join(ch * r3.randint(1, 4) for ch in r3.choice(["still", "hold", "stay", "there", "move",
                                                                       "don't", "خليك", "هنا", "تتحرك"]))
                   for _ in range(600)),
          " ".join("".join(ch * r3.randint(1, 4) for ch in r3.choice(["table", "kitchen", "مطبخ"])) for _ in range(600))]
    speed = ["كيف حالك اليوم يا صديقي " * 220, "hello world " * 420, "خلااااااص ستوووووب " * 270, "ووو " * 1250] + w3
    for c in speed:
        texts += [c[:5000], c[:4999], c[:997], c[:5000] + "!", "  " + c[:300]]
    pool = vocab + plain
    while len(texts) < N_RANDOM + len(plain) + len(vocab):
        kind = rnd.random()
        n = rnd.choice((1, 1, 2, 3, 4, 6, 9, 14))
        parts = [_mutate(rnd, rnd.choice(pool)) if rnd.random() < 0.7 else rnd.choice(pool) for _ in range(n)]
        sep = rnd.choice((" ", " ", " ", ", ", "! ", " و", " - ", "، ", "\u200f "))
        t = sep.join(parts)
        if kind < 0.02:
            t = (t + " ") * rnd.randint(20, 200)                  # long texts, up to several thousand characters
            t = t[:rnd.choice((800, 2000, 5000))]
        elif kind < 0.06:
            t = t + rnd.choice(("!", "!!", " !", "?", "."))
        elif kind < 0.08:
            t = rnd.choice(pool) + " " + t
        texts.append(t)
    return texts


def test_n01_the_oracle_is_the_round6_code():
    ref = _oracle()                                       # (its sha256 is checked on loading)
    assert all(callable(getattr(ref, f)) for f in ("has_stop_word", "is_stop_only", "fold", "norm_words"))
    assert ref is not live and not hasattr(ref, "stop_and_pure")


def test_n01_new_stop_check_gives_the_old_answers_on_20000_seeded_texts():
    ref = _oracle()
    d = defaults()
    texts = corpus(d)
    assert len(texts) >= N_RANDOM
    diffs = []
    n_stop = n_pure = 0
    for t in texts:
        old = (ref.has_stop_word(t, d), ref.is_stop_only(t, d), ref.fold(t), ref.norm_words(t))
        new = (live.has_stop_word(t, d), live.is_stop_only(t, d), live.fold(t), live.norm_words(t))
        if old != new:
            diffs.append((t[:60], old[:2], new[:2], old[2] == new[2]))
        for active in (True, False):
            if _old_plan(ref, t, active, d, ["go 100"]) != plan_turn(t, active, d, ["go 100"]):
                diffs.append((t[:60], "plan", active))
        n_stop += old[0]
        n_pure += old[0] and old[1]
    assert not diffs, diffs[:20]
    # the corpus reaches every branch: stops, pure stops and non-stops are all well represented
    assert n_stop > 3000 and n_pure > 300 and len(texts) - n_stop > 3000, (n_stop, n_pure, len(texts))


def test_n01_changed_lists_are_never_read_from_a_stale_cache():
    """The folded lists are cached per set of lists: a defaults dict with other lists (or the same dict changed in
    place) gives the oracle's answers for those lists."""
    ref = _oracle()
    d = defaults()
    texts = ["stop", "halt now", "freeze!", "hold on", "please wait", "banana", "banana split", "قف", "زيتون",
             "hang on risha", "zap", "تمهل", "تمهل يا ريشة", "يا سـلام", "يا سلام", "HOLD ON", "ho​ld on"]
    variants = [d,
                dict(d, local_stop_words=["banana", "زيتون"], local_stop_phrases=["banana split"]),
                dict(d, local_stop_words=list(d["local_stop_words"]) + ["zap", "تمهل"]),
                dict(d, stop_only_extra_words=[]),
                # the same stop words, other phrases: only the folded phrases tell them apart (tatweel in the text)
                dict(d, local_stop_phrases=list(d.get("local_stop_phrases", [])) + ["يا سلام"]),
                dict(d, local_stop_phrases=[])]
    for dd in variants + [d]:
        for t in texts:
            assert (ref.has_stop_word(t, dd), ref.is_stop_only(t, dd)) == (live.has_stop_word(t, dd),
                                                                          live.is_stop_only(t, dd)), (t, dd is d)
            assert _old_plan(ref, t, True, dd) == plan_turn(t, True, dd)
    m = dict(d, local_stop_words=list(d["local_stop_words"]))
    assert not live.has_stop_word("zap", m)
    m["local_stop_words"].append("zap")                     # changed in place
    assert live.has_stop_word("zap", m) and ref.has_stop_word("zap", m)


TAGS = ("\U000e0001", "\U000e0020", "\U000e0041", "\U000e007f", "\U00020001", "\U000e0fff")


def test_tag_characters_give_the_old_answers():
    """Fix round 1 (M7-106): the invisible tag characters (U+E0000 to U+E0FFF), which no text of the corpus above holds:
    each in turn inside, before and after every list word, and as the only special character of the text."""
    ref, d = _oracle(), defaults()
    rnd = random.Random(SEED + 1)
    words = _vocab(d) + list(ORDINARY_EN) + list(ORDINARY_AR) + list(LATIN_AR)
    n = changed = 0
    for w in words:
        for tag in TAGS:
            i = rnd.randint(0, len(w))
            for text in (w[:i] + tag + w[i:], tag + w, w + tag + " please"):
                n += 1
                assert live.fold(text) == ref.fold(text), ascii(text)
                assert live.has_stop_word(text, d) == ref.has_stop_word(text, d), ascii(text)
                assert live.is_stop_only(text, d) == ref.is_stop_only(text, d), ascii(text)
                changed += live.fold(text) != text.lower()
    assert n >= 5000 and changed >= 1000, (n, changed)
