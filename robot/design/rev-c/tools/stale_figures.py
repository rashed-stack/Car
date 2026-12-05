#!/usr/bin/env python3
"""Look for stale revision B figures in the non-frozen part of MASTER_SPEC.md (closeout lane, re-audit R3).

    python3 tools/stale_figures.py [changed_paths.json] [MASTER_SPEC.md]      (from design/rev-c)

For every entry of changed_paths.json whose old value is a number with a unit, the figure and its unit are searched for in
MASTER_SPEC.md, outside the frozen "Revision B" summary block, and a hit is reported when a noun of the spec path appears
within 80 characters of it.  Two kinds of old value are used:
  - a number, with the unit taken from the key's suffix (_mm, _deg, _m_s, _g, _ms, _Nm, _V, _usd, ...);
  - a string: every "number unit" figure in the old string that is not in the new string, with the word before it
    as the noun (for example "40 mm driver" -> figure "40 mm", noun "driver").
Every hit is printed with its line number and section; the section tells history (decision log, audit corrections)
from current text.  A hit is a candidate, not a verdict: read the line.  Exit status 0 always (a report, not a check).
"""
import json
import re
import sys

CP = sys.argv[1] if len(sys.argv) > 1 else "changed_paths.json"
MDP = sys.argv[2] if len(sys.argv) > 2 else "MASTER_SPEC.md"

UNITS = [  # key suffix -> regex of the unit as prose writes it
    ("_m_s2", r"m/s2"), ("_m_s", r"m/s"), ("_deg_s", r"deg/s|degrees? per second"), ("_mm3", r"mm3"), ("_mm", r"mm"),
    ("_deg", r"deg(?:rees?)?|°"), ("_ms", r"ms"), ("_Nm", r"N-m|N·m|Nm"), ("_N", r"N"), ("_g", r"g"), ("_kg", r"kg"),
    ("_V", r"V"), ("_W", r"W"), ("_Wh", r"Wh"), ("_h", r"h"), ("_s", r"s"), ("_usd", r"USD"), ("_rpm", r"rpm"),
    ("_cc", r"cc"), ("_J", r"J"), ("_dps", r"deg/s"), ("_pct", r"%"),
]
STOP = {"the", "and", "for", "with", "from", "worst", "case", "rule", "min", "max", "per", "at", "of", "in", "to", "by", "mm", "deg",
        "ms", "safety", "limits", "stability", "value", "values", "note", "basis", "old", "new", "position", "positions", "range"}
UNIT_TOKEN = r"(mm|cm|m/s2|m/s|deg/s|degrees?|deg|ms|N-m|N|g|kg|V|W|Wh|h|s|USD|rpm|cc|J|%)"


def num_re(x):
    s = ("%g" % x)
    return r"(?<![\d.])" + re.escape(s) + r"(?![\d])"


def nouns_of(path):
    words = re.split(r"[._\[\]=]+", path)
    out = []
    for w in words:
        w = w.strip().lower()
        if len(w) >= 3 and not w.isdigit() and w not in STOP:
            out.append(w.rstrip("s") if len(w) > 4 else w)
    return sorted(set(out))


def unit_of(key):
    for suf, rx in UNITS:
        if key.endswith(suf):
            return rx
    return None


md = open(MDP, encoding="utf-8").read().split("\n")
# frozen block: "## Revision B (...)" up to the next "## " heading
f0 = next(i for i, l in enumerate(md) if l.startswith("## Revision B"))
f1 = next(i for i in range(f0 + 1, len(md)) if md[i].startswith("## "))
section = []
cur = ""
for l in md:
    if l.startswith("#"):
        cur = l.strip("# ").strip()
    section.append(cur)

E = json.load(open(CP, encoding="utf-8"))["entries"]
queries = []   # (path, figure regex, figure text, nouns)
for e in E:
    if "old" not in e:
        continue
    old, new, path = e["old"], e.get("new"), e["path"]
    key = re.split(r"[.\[]", path)[-1] if not path.endswith("]") else path
    if isinstance(old, (int, float)) and not isinstance(old, bool):
        u = unit_of(path.split(".")[-1])
        if u:
            queries.append((path, num_re(old) + r"\s?(?:" + u + r")\b", "%g %s" % (old, u.split("|")[0]), nouns_of(path)))
    elif isinstance(old, str):
        newfig = set(m.group(0) for m in re.finditer(r"(\d+(?:\.\d+)?)\s?" + UNIT_TOKEN + r"\b", new if isinstance(new, str) else ""))
        for m in re.finditer(r"(\b[A-Za-z][A-Za-z-]{2,}\s)?(\d+(?:\.\d+)?)\s?" + UNIT_TOKEN + r"(\s[A-Za-z][A-Za-z-]{2,})?", old):
            fig = m.group(2) + " " + m.group(3)
            if any(f.replace(" ", "") == fig.replace(" ", "") for f in newfig):
                continue
            nn = [w.strip().lower() for w in (m.group(1), m.group(4)) if w and w.strip().lower() not in STOP]
            if not nn:
                continue
            queries.append((path, r"(?<![\d.])" + re.escape(m.group(2)) + r"\s?" + re.escape(m.group(3)) + r"\b", fig, sorted(set(nn))))

hits = []
for path, rx, fig, nouns in queries:
    for i, l in enumerate(md):
        if f0 <= i < f1:
            continue
        for m in re.finditer(rx, l):
            win = l[max(0, m.start() - 80): m.end() + 80].lower()
            near = [n for n in nouns if n in win]
            if near:
                hits.append((i + 1, section[i], path, fig, near, l[max(0, m.start() - 70): m.end() + 70]))

print("stale_figures.py: %d changed entries, %d figure queries, frozen block lines %d-%d skipped" % (len(E), len(queries), f0 + 1, f1))
seen = set()
for ln, sec, path, fig, near, ctx in sorted(hits):
    k = (ln, path, fig)
    if k in seen:
        continue
    seen.add(k)
    print("line %d [%s] old %s (%s; noun %s): ...%s..." % (ln, sec, fig, path, ",".join(near), ctx))
print("hits: %d" % len(seen))
