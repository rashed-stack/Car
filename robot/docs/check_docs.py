#!/usr/bin/env python3
"""Self-check for the founder documents.

1. Extracts every figure quoted for mass (g, kg), size (mm), price (USD, EUR),
   runtime (h, min) and torque or torque margin (N-m, "times", "margin") from
   each .md file in this directory, and looks each one up:
     spec    - the number occurs in design/spec.json (as a value or inside a
               string), allowing unit conversion (g/kg, h/min) and rounding
     source  - not in spec.json, but in MASTER_SPEC.md, a research brief or
               sim/SIM_REPORT.md (quoted with that source named in the text)
     derived - computed here from spec.json (DERIVED below); our arithmetic
     FAIL    - found nowhere: a mismatch to fix
2. Checks every relative Markdown link resolves, or points into a sibling
   builder's directory (which may not exist yet).
3. Checks no AI model identifier appears, and that every line quoting an
   ISO date next to a legal word carries "confirm with counsel".

Exit code 0 only if there are no FAILs.  Usage: python3 check_docs.py [-v]
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROBOT = HERE.parent
SPEC = json.loads((ROBOT / "design" / "spec.json").read_text())
SOURCES = [ROBOT / "design" / "MASTER_SPEC.md", ROBOT / "sim" / "SIM_REPORT.md",
           *sorted((ROBOT / "research").glob("*.md"))]
SIBLINGS = {"cad", "drawings", "sim", "protocol", "brain", "firmware", "persona", "design", "research"}
VERBOSE = "-v" in sys.argv
SKIP_FIGURES = {"VERIFICATION.md"}

NUM = r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?"


def to_f(s):
    return float(s.replace(",", ""))


def numbers_in_text(text):
    return {to_f(m) for m in re.findall(NUM, text)}


def walk(o, acc):
    if isinstance(o, bool):
        return
    if isinstance(o, (int, float)):
        acc.add(float(o))
    elif isinstance(o, str):
        acc |= numbers_in_text(o)
    elif isinstance(o, dict):
        for k, v in o.items():
            acc |= numbers_in_text(k)
            walk(v, acc)
    elif isinstance(o, list):
        for v in o:
            walk(v, acc)


SPEC_NUMS = set()
walk(SPEC, SPEC_NUMS)
SRC_NUMS = set()
for p in SOURCES:
    if p.exists():
        SRC_NUMS |= numbers_in_text(p.read_text())


def derived():
    """Every figure the documents compute themselves, recomputed from spec.json."""
    p, pe = SPEC["price"], SPEC["bom_production_estimate"]
    d = {}
    wade = SPEC["undercarriages"]["wade"]["bom_prototype_usd"]
    d[round(wade)] = "Wade prototype parts, rounded"
    d[round(2.5 * pe["materials_usd"])] = "2.5 x materials floor"
    # contribution at USD 1,399 with fees 3% and warranty 6%
    alt = 1399
    fees, warr = round(0.03 * alt), round(0.06 * alt)
    d[fees] = "3% fees at 1,399"
    d[warr] = "6% warranty at 1,399"
    fixed = p["per_unit_usd"]["fulfilment"] + p["per_unit_usd"]["support"] + p["per_unit_usd"]["security_update_reserve_5_years"]
    for k, landed in pe["landed_usd"].items():
        d[alt - landed - fees - warr - fixed] = f"contribution at 1,399, {k}"
    d[sum(p["per_unit_usd"].values())] = "per-unit costs total"
    # founders' batch
    for n in (200, 300):
        d[n * p["retail_usd"]] = f"revenue {n}"
        d[n * p["contribution_usd"]["mid_20pct"]] = f"contribution {n}"
        for landed in (pe["landed_usd"]["low_10pct"], pe["landed_usd"]["high_35pct"]):
            d[n * landed] = f"cash at landed {landed}, {n} units"
    # payback of brief 05 outside spend at mid contribution (rounded to tens)
    for spend in (270000, 620000):
        d[round(spend / p["contribution_usd"]["mid_20pct"], -1)] = f"payback units for {spend}"
    # prototype contingency
    d[round(p["prototype_bom_usd"] * 0.15, 2)] = "15% contingency"
    # STS3250 lines: eight at the spec unit price
    for r in SPEC["undercarriages"]["wade"]["bom_prototype"]:
        if "STS3250" in r["item"]:
            d[r["line_usd"]] = "STS3250 line"
    # (revision A had "2 x (260 - 250) g, brief 06 vs spec" here; revision B's spec
    # uses the listed 260 g, so that difference no longer exists and the entry is gone)
    return {float(k): v for k, v in d.items()}


DERIVED = derived()


def variants(x, unit):
    """Equivalent values in spec units."""
    v = {x}
    if unit == "kg":
        v.add(x * 1000)
    if unit == "g":
        v.add(x / 1000)
    if unit == "h":
        v.add(x * 60)
    if unit == "min":
        v.add(x / 60)
    return v


def close(a, b):
    return abs(a - b) <= max(0.005, 0.006 * abs(b)) if b else abs(a) < 1e-9


def lookup(x, unit):
    for y in variants(x, unit):
        if y in SPEC_NUMS or any(close(y, s) for s in SPEC_NUMS if abs(s) > 0 and abs(y - s) < 2):
            # exact or rounding match in spec (rounding within 0.6%)
            if y in SPEC_NUMS:
                return "spec", ""
            for s in SPEC_NUMS:
                if close(y, s):
                    return "spec", f"~{s:g}"
    for y in variants(x, unit):
        if y in SRC_NUMS:
            return "source", ""
    for y in variants(x, unit):
        for k, why in DERIVED.items():
            if close(y, k):
                return "derived", why
    return "FAIL", ""


PATTERNS = [
    ("mass", rf"({NUM})\s?(kg|g)\b"),
    ("size", rf"({NUM})(?:\s?x\s?({NUM}))?(?:\s?x\s?({NUM}))?\s?(mm)\b"),
    ("price", rf"(?:USD|EUR|JPY)\s?({NUM})(?:\s?(?:-|to|/)\s?({NUM}))?(?:\s?/\s?({NUM}))?(M)?"),
    ("runtime", rf"({NUM})(?:\s?(?:-|/)\s?({NUM}))?\s?(h|min)\b"),
    ("torque", rf"({NUM})\s?(N-m)\b"),
    ("margin", rf"({NUM})\s?(times)\b"),
    ("margin", rf"margin(?: [a-z ]{{0,30}})? (?:is |of |drops to )?({NUM})\b"),
]


def figures(text):
    out = []
    for cat, pat in PATTERNS:
        for m in re.finditer(pat, text):
            g = [x for x in m.groups() if x]
            unit = g[-1] if not re.fullmatch(NUM, g[-1]) else ""
            nums = [x for x in g if re.fullmatch(NUM, x)]
            for n in nums:
                val = to_f(n)
                if cat == "price" and unit == "M":
                    unit = ""  # millions: the sources write the same short form ("0.5M")
                out.append((cat, val, unit, m.group(0)))
    return out


def check_figures(md):
    text = md.read_text()
    res = []
    for cat, val, unit, ctx in figures(text):
        if unit == "M":
            unit = ""
        status, note = lookup(val, unit)
        if status == "FAIL" and cat == "price":
            # a million-scale range written "0.8M-2.5M": first number lacks the M
            if lookup(val * 1_000_000, "")[0] != "FAIL":
                status = "spec/source"
        res.append((status, cat, val, unit, ctx, note))
    return res


def check_links(md):
    bad, sib = [], []
    for m in re.finditer(r"\]\(([^)\s]+)\)", md.read_text()):
        t = m.group(1).split("#")[0]
        if not t or re.match(r"^[a-z]+:", t):
            continue
        p = (md.parent / t).resolve()
        if p.exists():
            continue
        rel = Path(t).parts
        if len(rel) >= 2 and rel[0] == ".." and rel[1] in SIBLINGS:
            sib.append(t)
        else:
            bad.append(t)
    return bad, sib


MODEL_RE = re.compile(r"\b(Haiku|Sonnet|Opus|Fable|claude-(?:\d|opus|sonnet|haiku)[a-z0-9-]*)\b", re.I)
LEGAL_RE = re.compile(r"Regulation|Directive|Act\b|COPPA|PSTI|law|rule|applies|deadline|EN 18031|IATA", re.I)
DATE_RE = re.compile(r"\b20\d\d-\d\d-\d\d\b")


def check_text(md):
    issues = []
    for i, line in enumerate(md.read_text().splitlines(), 1):
        line = re.sub(r"\]\([^)]*\)", "]", line)  # ignore link targets (file names)
        if MODEL_RE.search(line):
            issues.append(f"{md.name}:{i}: model identifier: {MODEL_RE.search(line).group(0)}")
        if DATE_RE.search(line) and LEGAL_RE.search(line) and "confirm with counsel" not in line \
                and md.name in ("SAFETY_AND_COMPLIANCE.md", "FOUNDER_DECISIONS.md", "PRD.md", "BUSINESS.md"):
            issues.append(f"{md.name}:{i}: legal date without 'confirm with counsel'")
    return issues


def g(path):
    o = SPEC
    for k in path.split("."):
        o = o[int(k)] if isinstance(o, list) else o[k]
    return o


# Labelled key figures: (doc regex with one number group, allowed spec values, unit factor to spec)
KEY = [
    (r"[Dd]esign mass[^\n|.]{0,40}?(%s)\s?(?:g|kg)" % NUM,
     lambda: {g("mass_g_target"), g("undercarriages.wade.mass_g.design_mass_with_duck")}, {"kg": 1000}),
    (r"[Hh]ard cap[^\n.|]{0,30}?(%s)\s?(?:g|kg)" % NUM,
     lambda: {g("mass_rollup_g.hard_cap"), g("undercarriages.wade.mass_g.hard_cap_with_duck")}, {"kg": 1000}),
    (r"[Mm]ixed[- ]use runtime[^\n.]{0,40}?(%s)\s?h" % NUM,
     lambda: {g("power.runtime_h.mixed_60_30_10"), 4.0}, {}),
    (r"\b(%s) Wh\b" % NUM, lambda: {g("power.capacity_Wh"), 100.0, 12.8, 36.0, 72.0}, {}),
    (r"[Rr]etail[^\n.]{0,30}?USD (%s)" % NUM, lambda: {g("price.retail_usd"), 1399.0, 1299.0, 1250.0, 2000.0}, {}),  # 1399 decision, 1299 cost-down, 1250/2000 Wade kit (spec text)
    (r"[Mm]aterials[^\n.|]{0,30}?USD (%s)" % NUM, lambda: {g("price.production_bom_usd_at_1k"), 500.0, 850.0}, {}),  # 500 cost-down or Wade at USD 45 servos; 850 Wade at list (spec text)
    (r"(?:parts|total)[^\n.]{0,30}?USD (1,3\d\d\.\d\d)",
     lambda: {g("price.prototype_bom_usd"), g("undercarriages.wade.bom_prototype_usd")}, {}),
    # revision A allowed 2.5 here (the revision A simulation's step-brake figure); revision B's
    # spec states the step-brake margin itself (2.38) and the rule (at least 2.0)
    (r"[Bb]rake margin[^\n.]{0,40}?(%s)" % NUM,
     lambda: {g("stability.brake_margin"), g("stability.brake_margin_min_rule")}, {}),
    (r"[Cc]ontribution[^\n.|`]{0,40}?(?<!at )(?<!for )USD (%s)" % NUM,
     lambda: set(g("price.contribution_usd").values()) | set(g("price.contribution_usd_at_1399").values()), {}),
    (r"2\.61|2\.43", lambda: None, {}),
    # Revision B labelled figures (added in revision B; each must equal its named spec field)
    (r"(%s)\s?m/s (?:only )?(?:where|while) (?:the depth sensor|300 mm of floor)" % NUM,
     lambda: {g("safety_limits.wheels.speed_floor_confirmed_m_s")}, {}),
    (r"[Tt]op speed[^\n.|]{0,25}?(%s)\s?m/s" % NUM,
     lambda: {g("safety_limits.wheels.speed_floor_confirmed_m_s")}, {}),
    (r"[Rr]evers(?:e|ing)(?: speed)?(?: cap)?[^\n.|0-9]{0,20}(%s)\s?m/s" % NUM,
     lambda: {g("safety_limits.wheels.reverse_m_s")}, {}),
    (r"(?:[Tt]urn(?:ing)?(?: on the spot)?(?: rate)?|[Yy]aw rate|[Yy]aw cap)[^\n.|0-9]{0,25}(%s)\s?deg/s" % NUM,
     lambda: {g("safety_limits.wheels.yaw_rate_deg_s")}, {}),
    (r"[Hh]ips?(?: speed)?(?: cap)?[^\n.|0-9]{0,20}(%s)\s?deg/s" % NUM,
     lambda: {g("safety_limits.joint_speed_deg_s.hips"), g("safety_limits.posture.posture_rate_deg_s"),
              g("safety_limits.posture.reflex_sit_rate_deg_s")}, {}),
    (r"(%s)\s?N held" % NUM, lambda: {g("safety_limits.knock.held_force_max_N"),
                                       g("contact_forces_N.0.simulated_N.held_N")}, {}),
    (r"(%s)\s?N (?:at )?impact" % NUM, lambda: {g("safety_limits.knock.impact_force_max_N"),
                                                g("contact_forces_N.0.simulated_N.impact_N")}, {}),
    (r"[Ss]lope (?:rule|limit)[^\n.|0-9]{0,30}(%s)\s?deg" % NUM,
     lambda: {float(g("safety_limits.slope.stop_and_sit_deg"))}, {}),
    (r"(?:[Ww]ade mass|[Ww]ith the duck(?: on top)?)[^\n.|0-9]{0,30}(%s)\s?(?:g|kg)" % NUM,
     lambda: {g("undercarriages.wade.mass_g.design_mass_with_duck"), g("undercarriages.wade.mass_g.hard_cap_with_duck"),
              g("undercarriages.wade.mass_g.rollup_with_duck")}, {"kg": 1000}),
]


def check_key(md):
    bad, n = [], 0
    text = md.read_text()
    for pat, allowed, conv in KEY:
        vals = allowed()
        if vals is None:
            continue
        for m in re.finditer(pat, text):
            n += 1
            v = to_f(m.group(1))
            unit_kg = "kg" in m.group(0)[-3:]
            v2 = v * 1000 if unit_kg else v
            if not any(close(v2, float(a)) for a in vals):
                bad.append(f"{md.name}: '{m.group(0)}' not in {sorted(vals)}")
    # the two price multiples must match the spec
    for mult in re.findall(r"(\d\.\d\d) times", text):
        n += 1
        if to_f(mult) not in (g("price.retail_multiple_of_materials"), 2.43, 2.5):
            bad.append(f"{md.name}: multiple {mult}")
    return bad, n


def main():
    docs = sorted(p for p in HERE.glob("*.md"))
    total = {"spec": 0, "source": 0, "derived": 0, "spec/source": 0, "FAIL": 0}
    fails, link_bad, text_issues, key_bad, key_n = [], [], [], [], [0]
    print(f"spec numbers indexed: {len(SPEC_NUMS)}; source numbers: {len(SRC_NUMS)}; derived: {len(DERIVED)}")
    for md in docs:
        # VERIFICATION.md quotes the checker's negative test on purpose: links and text only
        res = [] if md.name in SKIP_FIGURES else check_figures(md)
        c = {k: 0 for k in total}
        for st, cat, val, unit, ctx, note in res:
            c[st] += 1
            total[st] += 1
            if st == "FAIL":
                fails.append(f"{md.name}: {cat} {val:g} {unit} in '{ctx}'")
            elif VERBOSE:
                print(f"  {md.name}: {st:8} {cat:7} {val:g} {unit} {note}")
        bad, sib = check_links(md)
        link_bad += [f"{md.name}: {b}" for b in bad]
        text_issues += check_text(md)
        kb, kn = ([], 0) if md.name in SKIP_FIGURES else check_key(md)
        key_bad.extend(kb)
        key_n[0] += kn
        print(f"{md.name:28} figures {len(res):4}  spec {c['spec']:4}  source {c['source']:3}  "
              f"derived {c['derived']:3}  FAIL {c['FAIL']:2}  links-to-sibling-not-present {len(sib)}  bad-links {len(bad)}")
    print(f"TOTAL figures: {sum(total.values())}  " + "  ".join(f"{k} {v}" for k, v in total.items()))
    print(f"labelled key figures checked against named spec fields: {key_n[0]}, mismatches {len(key_bad)}")
    for f in key_bad:
        print("FAIL key figure:", f)
    for f in fails:
        print("FAIL figure:", f)
    for b in link_bad:
        print("FAIL link:", b)
    for t in text_issues:
        print("FAIL text:", t)
    ok = not fails and not link_bad and not text_issues and not key_bad
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
