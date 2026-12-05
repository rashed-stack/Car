"""Numbers as words for the voice (round 4, step 3).

The model writes "at 14:05", "76%", "USD 4.20" or "3-5 km". A voice reads digits badly, and Arabic text
with digits in it is read in the wrong language. speakable() turns digits into spoken words, in English or
Arabic, before the text reaches the speaker:

  whole numbers  1,250 -> one thousand two hundred fifty      ١٢ -> اثنا عشر
  decimals       3.5 -> three point five                       3.5 -> ثلاثة فاصلة خمسة
  percentages    76% -> seventy-six percent                     76% -> ستة وسبعون بالمئة
  clock times    14:05 -> two oh five p.m.; 8:00 -> eight o'clock   14:05 -> الساعة أربعة عشر وخمس دقائق
  money          $12.50 -> twelve dollars and fifty cents; USD 30 -> thirty US dollars
  units          5 km -> five kilometres; 22°C -> twenty-two degrees Celsius
  ranges         3-5 -> three to five                           3-5 -> من ثلاثة إلى خمسة
  ordinals       21st -> twenty-first

The language follows the script of the nearest word before the number (after it, when there is none
before): Arabic letters give Arabic words, anything else English.

Left exactly as written (read digit by digit by the voice, or not at all): phone numbers, numbers with a
leading zero, runs of seven or more digits, numbers right after a code word (PIN, code, password, رمز ...),
codes that mix letters and digits (A12, 4K, mp3), web and mail addresses, version numbers (v2.1, 1.2.3),
dates (2026-12-04, 4/12) and times with seconds.

Round 4 fixes after verification (V4, V6): phone numbers written 555-1234, 800 123 4567 or (050) 123-4567
and groups joined by several dashes (an ISBN) are left as written; "5G", "4K" and other number-letter codes are
left as written; "the 1990s", "the 80s" are decades, not seconds; digits spelled one by one after a code word
are all left as written ("code 1 2 3 4"); "1 000" is one thousand; a typographic minus (−5) is a minus;
"at 9.30" is a time; Arabic "من 3-5" says "من" once. Fix round 2 (N4): a number to call stays as digits
("Call 999", "dial 112", "Ambulance: 998", "اتصل على 997"); "between 3-5 pm" is "between three and five
pm"; a time at the end of a sentence ("at 14:05.") ends with one full stop. Arabic grammar: minutes (وخمس دقائق, ودقيقة,
ودقيقتان), hundreds of thousands and millions (أربعمئة وأربعة آلاف, مئة ألف وألفان), feminine nouns (ثلاث
ساعات, اثنتا عشرة ساعة, اثنتان وعشرون درجة), "1 كتاب" said "كتاب واحد" and "2000 كتاب" said "ألفا كتاب".

It never changes a value (the words read back to the same number; tests/test_round4_numbers.py checks every
whole number from 0 to 9999 in both languages) and running it twice gives the same text as running it once.
Only speech is changed: the text shown on a screen, written to the event log or to a file is the original.
"""
from __future__ import annotations

import re

D = "0-9٠-٩"                    # ASCII and Arabic-Indic digits
_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫٬", "0123456789.,")
_ARABIC_LETTER = re.compile(r"[ء-يٱ-ۓۺ-ۿ]")
_LATIN_LETTER = re.compile(r"[A-Za-z]")

# ----------------------------------------------------------------------------- English

_EN_ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
            "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
_EN_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
_EN_SCALES = [(10 ** 12, "trillion"), (10 ** 9, "billion"), (10 ** 6, "million"), (1000, "thousand")]


def _en_below_1000(n: int) -> str:
    out = []
    if n >= 100:
        out.append(_EN_ONES[n // 100] + " hundred")
        n %= 100
    if n >= 20:
        out.append(_EN_TENS[n // 10] + ("-" + _EN_ONES[n % 10] if n % 10 else ""))
    elif n or not out:
        out.append(_EN_ONES[n])
    return " ".join(out)


def en_int(n: int) -> str:
    if n < 0:
        return "minus " + en_int(-n)
    if n < 1000:
        return _en_below_1000(n)
    out = []
    for value, name in _EN_SCALES:
        if n >= value:
            out.append(en_int(n // value) + " " + name)
            n %= value
    if n:
        out.append(_en_below_1000(n))
    return " ".join(out)


_EN_ORD = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth",
           "nine": "ninth", "twelve": "twelfth"}


def en_ordinal(n: int) -> str:
    words = en_int(n)
    head, sep, last = words.rpartition(" ")
    pre, dash, tail = last.rpartition("-")
    if tail in _EN_ORD:
        tail = _EN_ORD[tail]
    elif tail.endswith("y"):
        tail = tail[:-1] + "ieth"
    else:
        tail += "th"
    return head + sep + pre + dash + tail


_EN_VALUES = {w: i for i, w in enumerate(_EN_ONES)}
_EN_VALUES.update({w: i * 10 for i, w in enumerate(_EN_TENS) if w})


def en_words_to_int(text: str) -> int:
    """The number in English words (as en_int writes them), for tests and checks."""
    toks = text.replace("-", " ").split()
    neg = bool(toks) and toks[0] == "minus"
    if neg:
        toks = toks[1:]
    total = cur = 0
    scales = dict((name, value) for value, name in _EN_SCALES)
    for t in toks:
        if t in _EN_VALUES:
            cur += _EN_VALUES[t]
        elif t == "hundred":
            cur *= 100
        elif t in scales:
            total += cur * scales[t]
            cur = 0
        elif t == "and":
            continue
        else:
            raise ValueError(f"not an English number word: {t!r}")
    return -(total + cur) if neg else total + cur


# ----------------------------------------------------------------------------- Arabic (standard, masculine)

_AR_ONES = ["صفر", "واحد", "اثنان", "ثلاثة", "أربعة", "خمسة", "ستة", "سبعة", "ثمانية", "تسعة", "عشرة"]
_AR_TENS = ["", "", "عشرون", "ثلاثون", "أربعون", "خمسون", "ستون", "سبعون", "ثمانون", "تسعون"]
_AR_HUNDREDS = ["", "مئة", "مئتان", "ثلاثمئة", "أربعمئة", "خمسمئة", "ستمئة", "سبعمئة", "ثمانمئة", "تسعمئة"]
# (one, two, 3..10, 11..99 and above) forms of each scale word
_AR_SCALES = [(10 ** 9, ("مليار", "ملياران", "مليارات", "مليارًا")),
              (10 ** 6, ("مليون", "مليونان", "ملايين", "مليونًا")),
              (1000, ("ألف", "ألفان", "آلاف", "ألفًا"))]


def _ar_below_100(n: int) -> str:
    if n <= 10:
        return _AR_ONES[n]
    if n == 11:
        return "أحد عشر"
    if n == 12:
        return "اثنا عشر"
    if n < 20:
        return _AR_ONES[n - 10] + " عشر"
    if n % 10 == 0:
        return _AR_TENS[n // 10]
    return _AR_ONES[n % 10] + " و" + _AR_TENS[n // 10]


def _ar_below_1000(n: int) -> str:
    h, r = divmod(n, 100)
    if not h:
        return _ar_below_100(r)
    if not r:
        return _AR_HUNDREDS[h]
    return _AR_HUNDREDS[h] + " و" + _ar_below_100(r)


def ar_int(n: int) -> str:
    if n < 0:
        return "سالب " + ar_int(-n)
    if n < 1000:
        return _ar_below_1000(n)
    parts = []
    for value, (one, two, few, many) in _AR_SCALES:
        if n >= value:
            c = n // value
            n %= value
            r = c % 100
            if c == 1:
                parts.append(one)
            elif c == 2:
                parts.append(two)
            elif c >= 100 and r in (1, 2):
                # 101,000 and 102,000: "مئة ألف وألف", "مئة ألف وألفان" (round 4 fix V6)
                parts.append(ar_int(c - r) + " " + one + " و" + (one if r == 1 else two))
            elif 3 <= r <= 10:
                parts.append(ar_int(c) + " " + few)              # أربعمئة وأربعة آلاف (V6)
            elif 11 <= r <= 99:
                parts.append(ar_int(c) + " " + many)
            else:
                parts.append(ar_int(c) + " " + one)
    if n:
        parts.append(_ar_below_1000(n))
    return " و".join(parts)


_AR_ONES_F = ["صفر", "واحدة", "اثنتان", "ثلاث", "أربع", "خمس", "ست", "سبع", "ثماني", "تسع", "عشر"]


def _ar_below_100_f(n: int) -> str:
    """1 to 99 counting a feminine noun (ثلاث ساعات, اثنتا عشرة ساعة, إحدى وعشرون دقيقة)."""
    if n <= 10:
        return _AR_ONES_F[n]
    if n == 11:
        return "إحدى عشرة"
    if n == 12:
        return "اثنتا عشرة"
    if n < 20:
        return _AR_ONES_F[n - 10] + " عشرة"
    if n % 10 == 0:
        return _AR_TENS[n // 10]
    unit = {1: "إحدى", 2: "اثنتان"}.get(n % 10) or _AR_ONES_F[n % 10]
    return unit + " و" + _AR_TENS[n // 10]


def ar_int_f(n: int) -> str:
    """ar_int for a feminine counted noun: only the last part below one hundred changes."""
    if n < 0:
        return "سالب " + ar_int_f(-n)
    high, low = divmod(n, 100)
    if low == 0:
        return ar_int(n)
    tail = _ar_below_100_f(low)
    return ar_int(high * 100) + " و" + tail if high else tail


_AR_VALUES = {w: i for i, w in enumerate(_AR_ONES)}
_AR_VALUES.update({w: i * 10 for i, w in enumerate(_AR_TENS) if w})
_AR_VALUES.update({w: i * 100 for i, w in enumerate(_AR_HUNDREDS) if w})
_AR_VALUES.update({"أحد": 1, "اثنا": 2, "عشر": 10})
_AR_VALUES.update({w: i for i, w in enumerate(_AR_ONES_F) if i})
_AR_VALUES.update({"إحدى": 1, "اثنتا": 2, "مئتا": 200})
_AR_SCALE_WORDS = {w: v for v, forms in _AR_SCALES for w in forms}
_AR_DUAL = {forms[1]: v for v, forms in _AR_SCALES}
_AR_DUAL.update({forms[1][:-1]: v for v, forms in _AR_SCALES})      # construct form before a noun: ألفا كتاب


def ar_words_to_int(text: str) -> int:
    """The number in Arabic words (as ar_int writes them), for tests and checks."""
    toks = text.split()
    neg = bool(toks) and toks[0] == "سالب"
    if neg:
        toks = toks[1:]
    total = cur = 0
    for t in toks:
        if t not in _AR_VALUES and t not in _AR_SCALE_WORDS and t.startswith("و") and \
                (t[1:] in _AR_VALUES or t[1:] in _AR_SCALE_WORDS):
            t = t[1:]
        if t in _AR_DUAL:
            total += 2 * _AR_DUAL[t]
        elif t in _AR_SCALE_WORDS:
            total += (cur or 1) * _AR_SCALE_WORDS[t]
            cur = 0
        elif t in _AR_VALUES:
            cur += _AR_VALUES[t]
        else:
            raise ValueError(f"not an Arabic number word: {t!r}")
    return -(total + cur) if neg else total + cur


# ----------------------------------------------------------------------------- pieces

def _num(s: str) -> str:
    return re.sub(r"[,\s\u00a0\u202f\u2009]", "", s.translate(_AR_DIGITS))


def _int_words(n: int, lang: str) -> str:
    return ar_int(n) if lang == "ar" else en_int(n)


def _digits_words(s: str, lang: str) -> str:
    return " ".join(_int_words(int(c), lang) for c in s)


def number_words(s: str, lang: str) -> str:
    """A plain number (digits, thousands commas, decimal point) as words."""
    s = _num(s)
    whole, _, frac = s.partition(".")
    out = _int_words(int(whole or "0"), lang)
    if frac:
        out += (" فاصلة " if lang == "ar" else " point ") + _digits_words(frac, lang)
    return out


_UNITS_EN = {
    "km/h": ("kilometre per hour", "kilometres per hour"), "kph": ("kilometre per hour", "kilometres per hour"),
    "mph": ("mile per hour", "miles per hour"), "km": ("kilometre", "kilometres"), "cm": ("centimetre", "centimetres"),
    "mm": ("millimetre", "millimetres"), "m": ("metre", "metres"), "kg": ("kilogram", "kilograms"),
    "mg": ("milligram", "milligrams"), "g": ("gram", "grams"), "ml": ("millilitre", "millilitres"),
    "l": ("litre", "litres"), "°c": ("degree Celsius", "degrees Celsius"), "°f": ("degree Fahrenheit", "degrees Fahrenheit"),
    "°": ("degree", "degrees"), "%": ("percent", "percent"), "٪": ("percent", "percent"),
    "min": ("minute", "minutes"), "mins": ("minute", "minutes"), "h": ("hour", "hours"), "hr": ("hour", "hours"),
    "hrs": ("hour", "hours"), "s": ("second", "seconds"), "sec": ("second", "seconds"), "secs": ("second", "seconds"),
    "ms": ("millisecond", "milliseconds"), "kwh": ("kilowatt hour", "kilowatt hours"), "mah": ("milliamp hour", "milliamp hours"),
    "v": ("volt", "volts"), "w": ("watt", "watts"), "hz": ("hertz", "hertz"), "kb": ("kilobyte", "kilobytes"),
    "mb": ("megabyte", "megabytes"), "gb": ("gigabyte", "gigabytes"),
}
_UNITS_AR = {
    "km/h": "كيلومتر في الساعة", "kph": "كيلومتر في الساعة", "km": "كيلومتر", "cm": "سنتيمتر", "mm": "مليمتر",
    "m": "متر", "kg": "كيلوغرام", "g": "غرام", "mg": "مليغرام", "ml": "مليلتر", "l": "لتر",
    "°c": "درجة مئوية", "°م": "درجة مئوية", "°f": "درجة فهرنهايت", "°": "درجة", "%": "بالمئة", "٪": "بالمئة",
    "min": "دقيقة", "mins": "دقيقة", "h": "ساعة", "hr": "ساعة", "s": "ثانية", "sec": "ثانية", "ms": "جزء من الثانية",
    "v": "فولت", "w": "واط", "kwh": "كيلوواط ساعة", "mah": "مللي أمبير ساعة", "hz": "هرتز", "mph": "ميل في الساعة",
    "kb": "كيلوبايت", "mb": "ميغابايت", "gb": "غيغابايت",
}
_UNIT_RX = "|".join(re.escape(u) for u in sorted(set(_UNITS_EN) | set(_UNITS_AR), key=len, reverse=True))


def _unit_words(unit: str, value: str, lang: str) -> str:
    u = unit.lower()
    if lang == "ar":
        return _UNITS_AR.get(u) or _UNITS_EN[u][1]
    one, many = _UNITS_EN.get(u) or (_UNITS_AR[u], _UNITS_AR[u])
    return one if _num(value) in ("1", "1.0") else many


_CUR_EN = {"$": ("dollar", "dollars", "cent", "cents"), "usd": ("US dollar", "US dollars", "cent", "cents"),
           "us$": ("US dollar", "US dollars", "cent", "cents"), "aed": ("dirham", "dirhams", "fils", "fils"),
           "dh": ("dirham", "dirhams", "fils", "fils"), "dhs": ("dirham", "dirhams", "fils", "fils"),
           "€": ("euro", "euros", "cent", "cents"), "eur": ("euro", "euros", "cent", "cents"),
           "£": ("pound", "pounds", "penny", "pence"), "gbp": ("pound", "pounds", "penny", "pence"),
           "sar": ("riyal", "riyals", "halala", "halalas")}
_CUR_AR = {"$": ("دولار", "سنت"), "usd": ("دولار أمريكي", "سنت"), "us$": ("دولار أمريكي", "سنت"),
           "aed": ("درهم", "فلس"), "dh": ("درهم", "فلس"), "dhs": ("درهم", "فلس"), "€": ("يورو", "سنت"),
           "eur": ("يورو", "سنت"), "£": ("جنيه", "بنس"), "gbp": ("جنيه", "بنس"), "sar": ("ريال", "هللة")}


def money_words(cur: str, amount: str, lang: str) -> str:
    c = cur.lower()
    a = _num(amount)
    whole, _, frac = a.partition(".")
    w = int(whole or "0")
    if len(frac) > 2:                          # USD 0.034: no cents, read the decimal as it is
        unit = (_CUR_AR[c][0] if lang == "ar" else _CUR_EN[c][1])
        return number_words(a, lang) + " " + unit
    cents = int((frac + "0")[:2]) if frac else 0
    if lang == "ar":
        main, sub = _CUR_AR[c]
        out = ar_int(w) + " " + main
        if cents:
            out = (out + " و" + ar_int(cents) + " " + sub) if w else (ar_int(cents) + " " + sub)
        return out
    one, many, sub1, subn = _CUR_EN[c]
    out = en_int(w) + " " + (one if w == 1 else many)
    if cents:
        cw = en_int(cents) + " " + (sub1 if cents == 1 else subn)
        out = (out + " and " + cw) if w else cw
    return out


def _ar_minutes(m: int) -> str:
    """Minutes after the hour: ودقيقة, ودقيقتان, وخمس دقائق, وعشرون دقيقة (round 4 fix V6)."""
    if m == 1:
        return "ودقيقة"
    if m == 2:
        return "ودقيقتان"
    return "و" + _ar_below_100_f(m) + (" دقائق" if m <= 10 else " دقيقة")


def clock_words(h: int, m: int, ampm: str | None, lang: str, after_hour_word: bool) -> str:
    if lang == "ar":
        out = ("" if after_hour_word else "الساعة ") + ar_int(h)
        if m == 15:
            out += " والربع"
        elif m == 30:
            out += " والنصف"
        elif m:
            out += " " + _ar_minutes(m)
        if ampm:
            out += " صباحًا" if ampm.lower().startswith("a") else " مساءً"
        return out
    suffix = None
    if ampm:
        suffix = "a.m." if ampm.lower().startswith("a") else "p.m."
    elif h == 0 or h >= 13:
        suffix = "a.m." if h < 12 else "p.m."
        h = h - 12 if h > 12 else 12 if h == 0 else h
    out = en_int(h)
    if m == 0:
        out += "" if suffix else " o'clock"
    elif m < 10:
        out += " oh " + en_int(m)
    else:
        out += " " + en_int(m)
    return out + (" " + suffix if suffix else "")


# ----------------------------------------------------------------------------- the scanner

_CODE_WORDS = {"pin", "code", "passcode", "password", "otp", "pincode", "رمز", "الرمز", "كود", "الكود", "السري",
               "المرور", "zip", "postcode", "ending", "dial", "extension", "ext"}

# Round 4, fix round 2 (N4): a number to call stays as digits, so "Call 999" is never "nine hundred
# ninety-nine". A call word right before the number (or before "on", "at", "number", على, رقم), or an
# emergency word among the three words before it.
_CALL_WORDS = {"call", "dial", "ring", "phone", "text", "اتصل", "اتصلي", "اتصلوا", "اطلب", "اطلبي", "اطلبوا",
               "كلم", "كلمي", "دق", "دقي"}
_CALL_LINKS = {"on", "at", "number", "the", "على", "علي", "رقم", "برقم", "ب"}
_EMERGENCY_WORDS = {"ambulance", "emergency", "emergencies", "police", "fire", "firefighters", "coastguard",
                    "إسعاف", "الإسعاف", "اسعاف", "الاسعاف", "طوارئ", "الطوارئ", "الشرطة", "شرطة", "الشرطه",
                    "النجدة", "النجده", "الإطفاء", "الاطفاء", "المدني"}


def _call_number(prev: list[str], written: str) -> bool:
    """A number to call: right after a call word, or a short number (2 to 4 digits, nothing joined to it)
    after an emergency word ("Ambulance: 998", "the police on 999")."""
    if not prev:
        return False
    if prev[-1] in _CALL_WORDS or (len(prev) > 1 and prev[-2] in _CALL_WORDS and prev[-1] in _CALL_LINKS):
        return True
    return re.fullmatch(rf"[{D}]{{2,4}}", written) is not None and any(w in _EMERGENCY_WORDS for w in prev)


_OR_BEFORE = re.compile(rf"(?:^|\s)([{D}]{{2,}})\s*(?:,|/|\bor\b|\band\b|أو|او|و)\s*$", re.I)


_CLAUSE_END = re.compile(r"[.!?؟\n](?=\s|$)")     # fix round 5 (W5.6): a semicolon joins, it does not end


def _in_call_clause(text: str, start: int) -> bool:
    """Fix round 4 (W4.7): after a call word, every number of that clause is a number to call, whatever joins
    them ("Phone 999 then 112", "اتصل على 997 ثم 999", "call 999 / 112", "Ring 999; then try 112"). A clause ends
    at . ! ? ؟ or a new line followed by a space (so a decimal point does not end it); since fix round 5 (W5.6) a
    semicolon (; ؛) does not end it."""
    seg = text[:start]
    b = max((m.end() for m in _CLAUSE_END.finditer(seg)), default=0)
    for w in seg[b:].split():
        w = w.strip(":#,.;،()\"'").lower()
        if w in _CALL_WORDS or (len(w) > 2 and w[0] in "وف" and w[1:] in _CALL_WORDS):
            return True
    return False


_COUNT_AFTER = {"second", "seconds", "minute", "minutes", "min", "mins", "hour", "hours", "day", "days", "week",
                "weeks", "time", "times", "o'clock", "ثانية", "ثواني", "ثوان", "دقيقة", "دقائق", "دقايق", "ساعة",
                "ساعات", "يوم", "أيام", "ايام", "أسبوع", "اسبوع", "مرة", "مرات"}


def _call_clause_number(text: str, start: int, end: int, digits: str) -> bool:
    """W4.7: a number of two or more digits in a clause that began with a call word, unless a time or count word
    follows it ("I'll call you in 5 minutes" still reads "five minutes")."""
    if len(re.sub(r"\D", "", digits)) < 2:
        return False
    nxt = text[end:].split(None, 1)
    if nxt and nxt[0].strip(".,!?؟،;:").lower() in _COUNT_AFTER:
        return False
    return _in_call_clause(text, start)


def _second_call_number(text: str, start: int, depth: int = 0) -> bool:
    """The second (or later) number of a list of numbers to call: "Call 999 or 112", "اتصل على 997 أو 999"
    (fix round 3, W3.9). The number just before, joined by "or", "and", a comma or a slash, is a number to call."""
    m = _OR_BEFORE.search(text[:start])
    if not m or depth > 5:
        return False
    s0 = m.start(1)
    return _call_number(_prev_words(text, s0), m.group(1)) or _second_call_number(text, s0, depth + 1)


_N = (rf"[{D}]{{1,3}}(?:[,٬][{D}]{{3}})+(?:[.٫][{D}]+)?"
      rf"|(?<![{D}][ \u00a0\u202f\u2009])[{D}]{{1,3}}(?:[ \u00a0\u202f\u2009][{D}]{{3}})+(?![{D}]|[ \u00a0\u202f\u2009,.][{D}])"   # 1 000 (V4)
      rf"|[{D}]+(?:[.٫][{D}]+)?")
_PATTERN = re.compile(rf"""
  (?P<url>(?:https?://|www\.)\S+|\S+@\S+\.\w+|\b[\w-]+\.(?:com|org|net|io|ae|sa|ai|co|uk|edu|gov|dev|app)\b\S*)
| (?P<version>\bv[{D}]+(?:\.[{D}]+)*\b|(?<![\w.])[{D}]+\.[{D}]+\.[{D}]+(?:\.[{D}]+)*(?![\w]))
| (?P<date>(?<![\w/.:-])[{D}]{{4}}-[{D}]{{1,2}}-[{D}]{{1,2}}(?![\w])|(?<![\w/.:])[{D}]{{1,2}}/[{D}]{{1,2}}(?:/[{D}]{{2,4}})?(?![\w/]))
| (?P<phone>\+[{D}][{D}\s\-()]{{6,}}[{D}]|(?<![\w.,])0[{D}]{{1,3}}[\s\-][{D}]{{3}}[\s\-]?[{D}]{{3,4}}(?![\w])|(?<![\w.,])[{D}]{{3}}-[{D}]{{3}}-[{D}]{{4}}(?![\w])
    |(?<![\w.,])\(\s?[{D}]{{2,5}}\s?\)\s?[{D}]{{3,4}}[\s\-]?[{D}]{{4}}(?![\w])
    |(?<![\w.,\-])[{D}]{{3}}[ .][{D}]{{3}}[ .][{D}]{{4}}(?![\w]|[.,\-][{D}])
    |(?<![\w.,\-])[{D}]{{3}}-[{D}]{{4}}(?![\w]|[.,\-][{D}]))
| (?P<dashed>(?<![\w.,\-])[{D}]+(?:-[{D}]+){{2,}}(?![\w]))
| (?P<decade>(?<![\w.,])(?P<dval>[{D}]{{2,4}})(?P<dap>'|’)?s(?![\w]))
| (?P<long>(?<![\w.,])(?:0[{D}]+|[{D}]{{7,}})(?![\w:]|[.,][{D}]))
| (?P<time>(?<![\w:.,])(?P<h>[01]?[{D}]|2[0-3]):(?P<m>[0-5][{D}])(?P<sec>:[0-5][{D}])?(?![\w:])(?:\s?(?P<ampm>[ap]\.?m\.?)(?![\w]))?)
| (?P<hour>(?<![\w.,:])(?P<hh>1[0-2]|[1-9])\s?(?P<hampm>[ap]\.?m\.?)(?![\w]))
| (?P<money1>(?P<cur1>US\$|\$|€|£|\b(?:USD|AED|EUR|GBP|SAR|Dhs|Dh)\s?)(?P<amt1>{_N})(?![\w]|[.,][{D}]))
| (?P<money2>(?<![\w.,])(?P<amt2>{_N})\s?(?P<cur2>USD|AED|EUR|GBP|SAR|Dhs|Dh)\b)
| (?P<range>(?<![\w.,:/\-−])(?P<r1>{_N})\s?[-–—]\s?(?P<r2>{_N})(?:\s?(?P<runit>{_UNIT_RX})(?![\w])|(?![\w:/-]|[.,][{D}])))
| (?P<ordinal>(?<![\w.,])(?P<onum>[{D}]+)(?:st|nd|rd|th)\b)
| (?P<number>(?<![\w.,:/])(?P<neg>[-−](?=[{D}]))?(?P<val>{_N})(?:\s?(?P<unit>{_UNIT_RX})(?![\w])|(?![\w:/]|[.,][{D}])))
| (?P<code>\b[A-Za-z]+-?[{D}][\w-]*|(?<![\w.,])[{D}]+[A-Za-z]\w*)
""", re.X | re.I)
_KINDS = ("url", "version", "date", "phone", "dashed", "decade", "long", "time", "hour", "money1", "money2", "range", "ordinal",
          "number", "code")
_KEEP = {"url", "version", "date", "phone", "dashed", "long", "code"}
_LETTER_CODES = {"G", "M", "S", "H", "T", "B", "K", "V", "W", "L"}    # 5G, 4M, 2S: a code, not a unit (V4)
_TIME_WORDS = {"at", "by", "until", "till", "from", "around", "before", "after", "الساعة", "ساعة"}
_AR_NOT_NOUNS = {"من", "في", "على", "إلى", "الى", "عن", "مع", "أو", "او", "و", "ثم", "حتى", "لكن", "بل", "كم", "م",
                 "سم", "مم", "كغ", "كجم", "غ", "ل", "مل", "د", "س", "ث", "ق", "يناير", "فبراير", "مارس",
                 "أبريل", "ابريل", "مايو", "يونيو", "يوليو", "أغسطس", "اغسطس", "سبتمبر", "أكتوبر", "اكتوبر",
                 "نوفمبر", "ديسمبر"}
_AR_LABELS = {"الساعة", "ساعة", "رقم", "الرقم", "العدد", "صفحة", "الصفحة", "الفصل", "غرفة", "الغرفة"}
_AR_FEM_PLURALS = {"ساعات", "دقائق", "ثوان", "ثواني", "درجات", "مرات", "سنوات", "سنين", "ليال", "ليالي", "غرف",
                   "رسائل", "سيارات", "صفحات", "كلمات", "نقاط", "قطع", "بنات", "نساء", "طالبات", "أغنيات"}
_AR_FEM_UNITS = {"درجة", "دقيقة", "ساعة", "ثانية"}


def _next_word(text: str, end: int) -> str:
    m = re.match(r"\s+([^\s.,;:!?؟،]+)", text[end:])
    return m.group(1) if m else ""


def _ar_noun(word: str) -> bool:
    """A word that is plausibly the noun a number counts ("كتاب", "ساعات"), not a particle, unit or month."""
    return (len(word) >= 2 and re.fullmatch(r"[ء-ي]+", word) is not None and not word.startswith("ال")
            and word not in _AR_NOT_NOUNS)


def _ar_feminine(noun: str, n: int) -> bool:
    """Is the counted noun feminine? A singular ending in ة (after 1, 2 and 11 to 99), or a known feminine
    plural (after 3 to 10)."""
    if noun in _AR_FEM_PLURALS or noun in _AR_FEM_UNITS:
        return True
    return noun.endswith("ة") and not 3 <= n % 100 <= 10


def _decade_words(n: int) -> str:
    def plural(w: str) -> str:
        return w[:-1] + "ies" if w.endswith("y") else w + "s"
    if n < 100:
        return plural(en_int(n))
    if n % 100 == 0:
        return "two thousands" if n == 2000 else en_int(n // 100) + " hundreds"
    return en_int(n // 100) + " " + plural(en_int(n % 100))


def _lang_at(text: str, start: int, end: int) -> str:
    for i in range(start - 1, -1, -1):
        ch = text[i]
        if _ARABIC_LETTER.match(ch):
            return "ar"
        if _LATIN_LETTER.match(ch):
            return "en"
    for ch in text[end:]:
        if _ARABIC_LETTER.match(ch):
            return "ar"
        if _LATIN_LETTER.match(ch):
            return "en"
    return "en"


def _prev_words(text: str, start: int, n: int = 3) -> list[str]:
    """The last n words before a number, skipping other numbers, so that every digit of "code 1 2 3 4"
    still sees the code word (round 4 fix V4)."""
    words = [w.strip(":#,.;").lower() for w in text[:start].split()]
    return [w for w in words if not re.fullmatch(rf"[{D}]+", w)][-n:]


def _replace(m: re.Match, text: str) -> str:
    g = m.group
    kind = next(k for k in _KINDS if g(k) is not None)
    if kind in _KEEP:
        return m.group(0)
    start, end = m.span()
    prev = _prev_words(text, start)
    if any(w in _CODE_WORDS for w in prev) or text[max(0, start - 1):start] == "#" or _call_number(prev, m.group(0)) \
            or _second_call_number(text, start) or (kind == "number" and not g("unit") and _call_clause_number(text, start, end, m.group(0))):
        return m.group(0)
    lang = _lang_at(text, start, end)
    last = prev[-1] if prev else ""
    if kind == "time":
        if g("sec"):
            return m.group(0)
        return clock_words(int(_num(g("h"))), int(_num(g("m"))), g("ampm"), lang,
                           after_hour_word=last in ("الساعة", "ساعة"))
    if kind == "hour":
        return clock_words(int(_num(g("hh"))), 0, g("hampm"), lang, after_hour_word=last in ("الساعة", "ساعة"))
    if kind == "money1":
        return money_words(g("cur1").strip(), g("amt1"), lang)
    if kind == "money2":
        return money_words(g("cur2"), g("amt2"), lang)
    if kind == "decade":
        n = int(_num(g("dval")))
        year = 1000 <= n <= 2099
        if lang == "en" and n % 10 == 0 and (year or (n >= 10 and (g("dap") or last in ("the", "early", "mid", "late",
                                                                                         "in", "of", "from")))):
            return _decade_words(n)                          # the 1990s, the 80s (V4)
        if g("dap"):
            return number_words(g("dval"), lang) + g("dap") + "s"
        return number_words(g("dval"), lang) + " " + _unit_words("s", g("dval"), lang)
    if kind == "range":
        a, b = number_words(g("r1"), lang), number_words(g("r2"), lang)
        if lang == "ar":
            out = f"{a} و{b}" if last == "بين" else f"{a} إلى {b}" if last == "من" else f"من {a} إلى {b}"
        else:
            out = f"{a} and {b}" if last == "between" else f"{a} to {b}"     # "between 3-5 pm" (N4)
        return out + (" " + _unit_words(g("runit"), g("r2"), lang) if g("runit") else "")
    if kind == "ordinal":
        n = int(_num(g("onum")))
        return en_ordinal(n) if lang == "en" else ar_int(n)
    unit = g("unit")
    if unit and unit.strip() in _LETTER_CODES and unit == unit.upper() and not unit[:1].isspace() \
            and text[m.start("unit") - 1:m.start("unit")] != " ":
        return m.group(0)                                    # 5G, 4K: a code (V4)
    val = _num(g("val"))
    if not unit and last in _TIME_WORDS and re.fullmatch(r"(?:[01]?\d|2[0-3])\.[0-5]\d", val):
        h, mm = val.split(".")                               # "at 9.30" is a time (V4)
        return clock_words(int(h), int(mm), None, lang, after_hour_word=last in ("الساعة", "ساعة"))
    if lang == "ar" and "." not in val:
        return _ar_counted(m, text, int(val), bool(g("neg")), unit, last)
    out = number_words(g("val"), lang)
    if g("neg"):
        out = ("سالب " if lang == "ar" else "minus ") + out
    if unit:
        out += " " + _unit_words(unit, g("val"), lang)
    return out


def _ar_counted(m: re.Match, text: str, n: int, neg: bool, unit: str | None, last: str) -> str:
    """An Arabic whole number with the grammar of what it counts (round 4 fix V6): a feminine unit or
    noun takes the feminine forms; "1 كتاب" is said "كتاب واحد"; "2000 كتاب" is said "ألفا كتاب"."""
    if unit:
        uw = _unit_words(unit, str(n), "ar")
        fem = uw.split()[0] in _AR_FEM_UNITS
        words = ar_int_f(n) if fem else ar_int(n)
        return ("سالب " if neg else "") + words + " " + uw
    noun = _next_word(text, m.end())
    counted = not neg and last not in _AR_LABELS and _ar_noun(noun)
    fem = counted and _ar_feminine(noun, n)
    words = ar_int_f(n) if fem else ar_int(n)
    if counted and n == 1:
        return ""                                            # the noun follows; "واحد" goes after it (see speakable)
    if counted:
        for dual in ("ألفان", "مليونان", "ملياران", "مئتان"):
            if words.endswith(dual):
                words = words[:-1]                           # construct form: ألفا كتاب
                break
    return ("سالب " if neg else "") + words


def speakable(text: str) -> str:
    """The text as the voice should say it: digits turned into words (see the module notes)."""
    if not text or not re.search(f"[{D}]", text):
        return text
    out = []
    pos = 0
    for m in _PATTERN.finditer(text):
        out.append(text[pos:m.start()])
        rep = _replace(m, text)
        pos = m.end()
        if rep == "" and m.group(0):
            # Arabic "1 كتاب": the noun, then "واحد" (or "واحدة" for a feminine noun)
            noun = _next_word(text, m.end())
            gap = re.match(r"\s+", text[pos:]).group(0)
            out.append(noun + " " + ("واحدة" if _ar_feminine(noun, 1) else "واحد"))
            pos += len(gap) + len(noun)
            continue
        if rep.endswith(".") and text[pos:pos + 1] == "." and rep != m.group(0):
            rep = rep[:-1]                                   # "at 14:05." -> "two oh five p.m." (N4)
        out.append(rep)
    out.append(text[pos:])
    return "".join(out)
