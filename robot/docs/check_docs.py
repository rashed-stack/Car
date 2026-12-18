#!/usr/bin/env python3
"""Self-check for the founder documents.

1. Extracts every figure quoted for mass (g, kg), size (mm), price (USD, EUR),
   runtime (h, min), torque or torque margin (N-m, "times", "margin"),
   temperature (C), voltage (V), time (ms), energy (J) and speed (m/s) from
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

4. Labelled key figures (KEY): a figure next to its label must equal the named
   spec field, whatever else the spec contains.  This covers the headline
   figures and, since the review of revision B, every safety_limits figure in
   SAFETY_AND_COMPLIANCE.md section A2 and BUILD_GUIDE.md section 6 (servo
   temperatures, clutch, limp and heartbeat times, battery voltages, edge
   gaps, fall energy) and the per-unit rows of the BUSINESS.md table (TABLE).
5. Superseded figures (STALE): numbers the spec still states but the
   simulation has since shown to be wrong (review/body/SPEC_CHANGES_PROPOSED.md)
   may appear only on a line that says so ("spec states", "was", "revision A",
   or a proposal id).

6. Revision C: the figures read from the 3D model, simulation and package records (MEASURED) name the revision C
   result rows; superseded revision B figures are caught by STALE; and FOUNDER_DECISIONS.md must list the spec's
   open decisions one for one, with the spec's decide-by date and the safe answer of
   design/rev-c/FOUNDER_DECISIONS.md (DECISIONS below).

The broad scan in 1 accepts a number that occurs ANYWHERE in the spec or the
sources, so on its own it does not prove a figure is the right one; 4 and 5
do that for the figures they name.  test_check_docs.py plants single wrong
figures in a copy and checks that each is caught.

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
           # figures the documents quote from the model and the drawings (heights, print mass, check counts)
           ROBOT / "cad" / "CHECK_REPORT.md", ROBOT / "cad" / "PRINT_GUIDE.md", ROBOT / "drawings" / "VERIFICATION.md",
           # STATUS.md quotes the other packages' own records (their figures, not ours)
           *[ROBOT / p / f for p in ("protocol", "firmware", "brain", "persona", "integration")
             for f in ("README.md", "VERIFICATION.md", "REPORT.md")],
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
    # running costs at the top of brief 05's USD 1-3 a month (finding F6): the USD 90 five-year reserve is USD 1.50 a month;
    # at USD 3 a month (USD 180 over five years) every contribution falls by the difference
    res = p["per_unit_usd"]["security_update_reserve_5_years"]
    d[res / 60.0] = "reserve per month over five years"
    d[3 * 60] = "USD 3 a month over five years"
    for v in list(p["contribution_usd"].values()) + list(p["contribution_usd_at_1399"].values()):
        d[v - (3 * 60 - res)] = "contribution at USD 3 a month running cost"
    # prototype contingency
    d[round(p["prototype_bom_usd"] * 0.15, 2)] = "15% contingency"
    # BUSINESS section 6 reconciliation with brief 05 (finding F7): robot with 15% contingency + Wade parts + the
    # spec's "about USD 150" of GPU time (undercarriages.wade training_cost), then plus a second robot; the page rounds
    # to the nearest USD 50
    robot = p["prototype_bom_usd"] * 1.15
    gpu = 150 if "USD 150" in json.dumps(SPEC) else None
    if gpu:
        one = robot + wade + gpu
        d[round(one / 50) * 50] = "robot (15% contingency) + Wade parts + GPU time, nearest 50"
        d[round((one + robot) / 50) * 50] = "the same plus a second robot, nearest 50"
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
    ("temperature", rf"({NUM})\s?(C)\b(?![+#-])"),
    ("voltage", rf"({NUM})(?:\s?(?:-|to)\s?({NUM}))?\s?(V)\b"),
    ("time", rf"({NUM})\s?(ms)\b"),
    ("energy", rf"({NUM})\s?(J)\b"),
    ("speed", rf"({NUM})\s?(m/s)\b(?!2)"),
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


_ROOT = object()


def find_key(name, o=_ROOT):
    """Every value stored under key `name` anywhere in the spec (for keys whose names contain dots)."""
    o = SPEC if o is _ROOT else o
    out = []
    if isinstance(o, dict):
        for k, v in o.items():
            if k == name and isinstance(v, (int, float)):
                out.append(float(v))
            out += find_key(name, v)
    elif isinstance(o, list):
        for v in o:
            out += find_key(name, v)
    return out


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
    # Safety limits (added after the body review, finding F3): each must equal its safety_limits field
    (r"(%s)\s?m/s at most" % NUM, lambda: {g("safety_limits.wheels.speed_floor_confirmed_m_s")}, {}),
    (r"[Ss]peed (%s)\s?m/s;" % NUM, lambda: {g("safety_limits.wheels.speed_m_s")}, {}),
    (r"[Ss]low at (%s)\s?C" % NUM, lambda: {float(g("safety_limits.servo_temperature_C.slow"))}, {}),
    (r"\bsit at (%s)\s?C" % NUM, lambda: {float(g("safety_limits.servo_temperature_C.sit"))}, {}),
    (r"[Cc]ut at (%s)\s?C" % NUM, lambda: {float(g("safety_limits.servo_temperature_C.cut"))}, {}),
    (r"(%s)\s?C before a step clears" % NUM, lambda: {float(g("safety_limits.servo_temperature_C.hysteresis_C"))}, {}),
    (r"[Cc]lutch(?: release)?s?(?: releases)?(?: at)?[^\n.0-9]{0,12}(%s)\s?N-m" % NUM, lambda: {g("safety_limits.torque.neck_clutch_release_Nm")}, {}),
    (r"[Ll]imp(?: within)?[^\n.|0-9]{0,6}(%s)\s?ms" % NUM, lambda: {float(g("safety_limits.torque.stall_ms_to_limp"))}, {}),
    (r"[Hh]eartbeat(?: lost)?(?: for)?[^\n.|0-9]{0,12}(%s)\s?ms" % NUM, lambda: {float(g("safety_limits.brain_heartbeat.lost_ms")), 80.0, 50.0}, {}),
    (r"[Ss]pine frame (%s)\s?ms|frame is more than (%s)\s?ms" % (NUM, NUM), lambda: {float(g("safety_limits.command_expiry.spine_frame_ms"))}, {}),
    (r"[Pp]ack protection(?: at)?[^\n.|0-9]{0,6}(%s)\s?V" % NUM, lambda: {g("safety_limits.battery.pack_protection_V")}, {}),
    (r"[Rr]ails off(?: at)?[^\n.|0-9]{0,6}(%s)\s?V" % NUM, lambda: {g("safety_limits.battery.rails_off_V")}, {}),
    (r"[Ss]it under load(?: at)?[^\n.|0-9]{0,6}(%s)\s?V" % NUM, lambda: {g("safety_limits.battery.sit_under_load_V")}, {}),
    (r"[Ff]all[^\n|]{0,40}?(%s)\s?J\b(?![^\n|\[]{0,20}\[revision B: )" % NUM, lambda: set(find_key("fall_energy_from_0.75m_desk_J")) | set(find_key("fall_energy_from_standing_J")), {}),
    (r"at least (%s)\s?mm forward" % NUM, lambda: {float(g("safety_limits.cliff.min_axle_to_edge_mm_worst_case"))}, {}),
    (r"(%s)\s?mm reversing(?: and turning)?," % NUM, lambda: {float(g("safety_limits.cliff.min_axle_to_edge_mm_reversing"))}, {}),
    (r"parallel to the edge leaves %s mm \(rule: at least (%s) mm\)" % (NUM, NUM), lambda: {float(g("safety_limits.cliff.min_axle_to_edge_mm_worst_case"))}, {}),
    (r"past the edge \(rule: at least (%s) mm\)" % NUM, lambda: {float(g("safety_limits.cliff.min_axle_to_edge_mm_reversing"))}, {}),
    # revision C: the figure next to "if the depth sensor fails" may be the rule (10) or the spec's simulated worst case
    (r"(%s)\s?mm (?:if|with) the depth sensor fail" % NUM, lambda: {float(g("safety_limits.cliff.min_axle_to_edge_mm_single_fault")),
                                                                 float(g("stability.edge_stop_margin_mm.depth_fault_worst"))}, {}),
    (r"(?:[Tt]ilt more than|\| Tilt \| More than) (%s)\s?degrees" % NUM, lambda: {15.0}, {}),   # safety_limits.tilt is text: "More than 15 degrees ..."
    (r"[Ss]lope above (%s)\s?degrees" % NUM, lambda: {float(g("safety_limits.slope.stop_and_sit_deg"))}, {}),
    # Revision C labelled figures (added by the docs owner at the revision C install)
    (r"[Ee]dge to brak(?:e|ing)[^\n.|0-9]{0,30}(%s)\s?ms" % NUM, lambda: {float(g("safety_limits.cliff.worst_case_edge_to_brake_ms"))}, {}),
    (r"[Bb]rain (?:is )?lost to seated(?: within| in)? at most (%s)\s?ms" % NUM,
     lambda: {float(g("safety_limits.brain_heartbeat.lost_ms") + g("safety_limits.brain_heartbeat.sit_budget_ms.total"))}, {}),
    (r"[Dd]eadline(?: of| is)? (%s)\s?ms" % NUM, lambda: {float(g("safety_limits.brain_heartbeat.sit_budget_ms.deadline"))}, {}),
    (r"(%s)\s?mm wide over" % NUM, lambda: {float(g("envelope_mm.width"))}, {}),
    (r"(?:[Ff]irst[- ](?:unit|robot)[^\n.|]{0,30}?budget[^\n.|0-9]{0,15}?USD (%s)|[Bb]udget[^\n.|0-9]{0,12}USD (%s) for the first robot)" % (NUM, NUM),
     lambda: {float(g("price.prototype_first_unit_budget_usd"))}, {}),
    (r"\b[Aa]rcs?(?: at| capped at)?[^\n.|0-9]{0,15}(%s)\s?deg/s" % NUM, lambda: {float(g("safety_limits.wheels.arc_rule.yaw_rate_deg_s"))}, {}),
    (r"[Rr]etrac(?:e|ing)[^\n.|0-9]{0,40}at most (%s)\s?mm" % NUM, lambda: {float(g("safety_limits.wheels.reverse_rule.allowance_max_mm"))}, {}),
    (r"[Nn]eck servos(?: at)? (%s)%% of stall" % NUM, lambda: {100 * g("safety_limits.torque.neck_STS3215_fraction_of_stall")}, {}),
    (r"[Hh]ips(?: at)? (%s)%% (?:of stall )?standing" % NUM, lambda: {100 * g("safety_limits.torque.hips_standing_fraction")}, {}),
    # revision C install: the materials row was only caught by the broad scan, which a stray 625 in another package's
    # log let through (planted error R4); tie it to its spec field
    (r"[Mm]aterials at 1,000 units \| USD (%s)" % NUM, lambda: {float(g("bom_production_estimate.materials_usd"))}, {}),
]

# Rows of the BUSINESS.md unit-economics table: every number cell must equal the spec field (finding F3)
TABLE = [
    ("BUSINESS.md", r"\| Payment fees \(3%\) \|", lambda: [g("price.per_unit_usd.payment_fees_3pct")] * 3),
    ("BUSINESS.md", r"\| Warranty and returns reserve \(6%\) \|", lambda: [g("price.per_unit_usd.warranty_and_returns_reserve_6pct")] * 3),
    ("BUSINESS.md", r"\| Fulfilment \|", lambda: [g("price.per_unit_usd.fulfilment")] * 3),
    ("BUSINESS.md", r"\| Support \|", lambda: [g("price.per_unit_usd.support")] * 3),
    ("BUSINESS.md", r"\| Security updates, 5 years \|", lambda: [g("price.per_unit_usd.security_update_reserve_5_years")] * 3),
    ("BUSINESS.md", r"\| Materials \|", lambda: [g("price.production_bom_usd_at_1k")] * 3),
    ("BUSINESS.md", r"\| \*\*Landed\*\* \(freight, duty, tariff\) \|", lambda: list(g("bom_production_estimate.landed_usd").values())),
    ("BUSINESS.md", r"\| \*\*Contribution\*\* \|", lambda: list(g("price.contribution_usd").values())),
]

# ---------------------------------------------------------------------------------------------------------------
# 6. Results of the 3D model (cad/out, drawings) and the simulation (sim/results): read here, so a document that
#    quotes a model or simulation figure is checked against the result file itself, not against a copy of it.
# ---------------------------------------------------------------------------------------------------------------
def _load(rel):
    p = ROBOT / rel
    return json.loads(p.read_text()) if p.exists() else None


class Results:
    """Figures read from the CAD and simulation result files. A missing file makes every rule that needs it FAIL."""

    def __init__(self):
        self.missing = []
        cad = _load("cad/out/check-report.json")
        self.cad = {c["id"]: c for c in cad["checks"]} if cad else {}
        self.cad_counts = cad["counts"] if cad else None
        self.expressive = _load("cad/out/expressive-poses.json")
        self.keepout = [d for d in (_load(f"cad/out/keepout-check-{i}.json") for i in range(3)) if d]
        self.drawings = _load("drawings/check-report.json")
        self.sim = {p.stem: json.loads(p.read_text()) for p in sorted((ROBOT / "sim" / "results").glob("*.json"))}
        for name, ok in (("cad/out/check-report.json", cad), ("cad/out/expressive-poses.json", self.expressive),
                         ("cad/out/keepout-check-*.json", len(self.keepout) == 3), ("drawings/check-report.json", self.drawings),
                         ("sim/results/*.json", self.sim)):
            if not ok:
                self.missing.append(name)

    # ---- CAD
    def h2_free(self):
        """Free span of the head pitch joint H2 through zero (other joints at zero), from the head sweep."""
        s = self.cad["sweep_head"]["data"]["one_joint_at_a_time"]["H2"]["samples"]
        free = sorted(x["deg"] for x in s if not x["hits"])
        lo = hi = 0.0
        while lo - 2.5 in free:
            lo -= 2.5
        while hi + 2.5 in free:
            hi += 2.5
        return lo, hi

    def h2_spec(self):
        return tuple(float(x) for x in SPEC_JOINT("H2"))

    def keepout_counts(self):
        return sum(len(d["blocked"]) for d in self.keepout), sum(d["samples"] for d in self.keepout)

    def poses(self):
        p = self.expressive["poses"]
        return sum(1 for v in p.values() if v["free"]), len(p)

    def head_sweep(self):
        g_ = self.cad["sweep_head"]["data"]["grid"]
        return sum(1 for x in g_ if not x["hits"]), len(g_)

    def side_tip(self):
        d = self.cad["side_tip_sitting"]["data"]
        return d["worst_row"]["model_com"], d["worst_row"]["spec_com"], d["spec_deg"]

    def printed_parts(self):
        return float(re.match(r"(\d+) printed parts", self.cad["print_sizes"]["detail"]).group(1))

    # ---- simulation
    def claims(self):
        seen, out = set(), []
        for name, d in self.sim.items():
            for c in (d.get("claims") or []) if isinstance(d, dict) else []:
                if c["claim"] not in seen:
                    seen.add(c["claim"])
                    out.append(c)
        return out

    def claim(self, prefix):
        hits = [c for c in self.claims() if c["claim"].startswith(prefix)]
        if len(hits) != 1:
            raise KeyError(f"simulation claim starting {prefix!r}: {len(hits)} found")
        return float(hits[0]["sim"])

    def claim_counts(self):
        c = self.claims()
        safety = [x for x in c if x.get("safety")]
        return {"total": len(c), "agree": sum(1 for x in c if x["verdict"] == "agrees"),
                "safety": len(safety), "safety_disagree": sum(1 for x in safety if x["verdict"] == "disagrees")}

    def sim_tests(self):
        # the current record heads sim/VERIFICATION.md since revision C (the revision B record is kept below it), so the
        # first count is the current one (revision B appended each run at the end and read the last count)
        m = re.findall(r"(\d+) passed, (\d+) xfailed", (ROBOT / "sim" / "VERIFICATION.md").read_text())
        p, x = (float(v) for v in m[0])
        return p + x, p, x


def SPEC_JOINT(name):
    """range_deg of the joint whose name starts with `name` (spec `joints`)."""
    return next(j["range_deg"] for j in SPEC["joints"] if j["name"].startswith(name + "_"))


R = Results()
SNUM = r"[-+]?(?:\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"

# Measured figures: (doc regex, function giving the measured values in group order, what it is). The document's figure
# must equal the result to the precision it is written with (9.3 matches 9.33; 9.4 does not).
def _sp(path):
    """A spec figure written the way the simulation writes it in a claim name (0.15, 50)."""
    v = g(path)
    return f"{v:g}"


MEASURED = [
    (r"Checks \(tightened after the review\): (\d+) pass, (\d+) warnings?, (\d+) fail",
     lambda: (R.cad_counts["PASS"], R.cad_counts["WARN"], R.cad_counts["FAIL"]), "cad check.py counts"),
    (r"drawings check: (\d+) passed, (\d+) failed, (\d+) warning",
     lambda: tuple(len(R.drawings[k]) for k in ("passed", "failed", "warnings")), "drawings check.py counts"),
    # revision C: the head pitch joint is free over its whole range (revision B: "free only from -20 to +22.5")
    (r"[Hh]ead pitch (?:is )?free (?:over|across) (?:its|the) whole (?:joint )?range,? (%s) to (%s) degrees" % (SNUM, SNUM),
     lambda: R.h2_free(), "CAD head sweep: H2 free span"),
    (r"(%s) of (%s) (?:sampled )?positions blocked" % (SNUM, SNUM), lambda: R.keepout_counts(), "CAD safe-range check (keepout)"),
    (r"(\d+) of (\d+) named poses (?:are )?free", lambda: R.poses(), "CAD named poses (expressive.py)"),
    (r"[Hh]ead sweep (\d+) of (\d+)", lambda: R.head_sweep(), "CAD head sweep grid"),
    (r"the CAD gives (%s)-(%s) degrees" % (SNUM, SNUM), lambda: R.side_tip()[:2], "CAD sitting side tip, worst roller row"),
    (r"(\d+) printed parts", lambda: (R.printed_parts(),), "CAD print guide part count"),
    (r"(\d+) claims compared: (\d+) agree", lambda: (R.claim_counts()["total"], R.claim_counts()["agree"]), "simulation claims"),
    (r"(\d+) of the (\d+) safety (?:rows|checks) (?:in the simulation )?(?:disagree|fail)",
     lambda: (R.claim_counts()["safety_disagree"], R.claim_counts()["safety"]), "simulation safety rows"),
    (r"[Ss]imulation tests: (\d+) \((\d+) pass, (\d+) expected failures", lambda: R.sim_tests(), "sim pytest counts"),
    # Revision C edge results (revision B quoted square-on and glancing reversing, the glancing forward stop at 0.20 m/s,
    # the reversing arc and the 65 deg/s spin; revision C refuses free reversing, reversing arcs and driving tall)
    (r"[Ff]orward at the cliff-only cap[^\n|]{0,60}?every approach angle[^\n|]{0,40}?(%s) mm" % SNUM,
     lambda: (R.claim(f"Revision C: forward at the {_sp('safety_limits.wheels.speed_m_s')} m/s cliff-only cap, every approach angle"),),
     "sim forward at the cliff-only cap, every approach angle (revision C)"),
    (r"depth sensor wrongly confirm(?:s|ing) floor[^\n|]{0,60}?(%s) mm" % SNUM,
     lambda: (R.claim(f"Revision C: depth sensor wrongly confirming floor at {_sp('safety_limits.wheels.speed_floor_confirmed_m_s')} m/s"),),
     "sim depth-sensor single fault (revision C)"),
    (r"[Rr]etrac(?:e|ing)[^\n|]{0,60}?closest (%s) mm" % SNUM,
     lambda: (R.claim("Revision C: reverse by retracing"),), "sim reverse by retracing (revision C)"),
    (r"[Uu]nrestricted revers(?:e|ing)[^\n|]{0,60}?(%s) mm" % SNUM,
     lambda: (R.claim("Revision C (information only, refused by the rules): reverse unrestricted"),), "sim unrestricted reversing (refused)"),
    (r"\b[Aa]rcs?\b[^\n|]{0,60}?closest (%s) mm" % SNUM,
     lambda: (R.claim(f"Revision C: arc at {_sp('safety_limits.wheels.arc_rule.yaw_rate_deg_s')} deg/s"),), "sim arcs (revision C)"),
    (r"[Tt]urning on the spot[^\n|]{0,60}?closest (%s) mm" % SNUM,
     lambda: (R.claim(f"Revision C: turn on the spot at {_sp('safety_limits.wheels.yaw_rate_deg_s')} deg/s, every approach angle"),),
     "sim turning on the spot (revision C)"),
    (r"[Ss]helf back-off[^\n|]{0,60}?(%s) mm" % SNUM,
     lambda: (R.claim("Revision C: back-off with no retrace allowance on a shelf"),), "sim shelf back-off (C-22)"),
    (r"(%s) N on impact if the (?:surface|table|desk) is (?:up to )?10 mm (?:higher|off)" % SNUM,
     lambda: (R.claim("Knock (rev C profile as written): impact peak in any phase"),), "sim knock, surface 10 mm off"),
    (r"held force (?:rises to |reaches |is )?(%s) N if the (?:surface|table|desk) is (?:up to 10 mm )?(?:higher|off)" % SNUM,
     lambda: (R.claim("Knock (rev C profile as written): held force"),), "sim knock held force, surface error"),
    (r"(?:margin|it) (?:is |falls to )(%s) facing down a 7 degree slope" % SNUM,
     lambda: (R.claim("Revision C: brake margin (step), standing, facing downhill"),), "sim brake margin down to the 7 deg slope (revision C)"),
    (r"slides at (%s) / (%s) / (%s) degrees" % (SNUM, SNUM, SNUM),
     lambda: tuple(R.sim["lowmu_tilt"]["first_failure"][k]["deg"] for k in ("0.5", "0.4", "0.3")), "sim held-slope first slide"),
    (r"(%s) N held and (%s) N at impact in the model" % (SNUM, SNUM),
     lambda: (R.claim("Revision C: knock held force"), R.claim("Revision C: knock impact, surface within")), "sim knock (revision C)"),
    (r"worst sensitivity case[^\n|]{0,60}?(%s) N in the model" % SNUM,
     lambda: (R.claim("Knock (rev C profile): impact peak, worst of tip 3x stiffer"),), "sim knock sensitivity"),
    (r"[Ss]lope rising under (?:a|the) robot[^\n|]{0,40}?(%s) mm" % SNUM,
     lambda: (R.claim("Revision C: slope rising under a robot"),), "sim slope rising under the robot (revision C)"),
]


def _src(rel, pat):
    """Numbers captured by `pat` in another package's record (README, VERIFICATION or REPORT)."""
    p = ROBOT / rel
    m = re.search(pat, p.read_text()) if p.exists() else None
    if not m:
        raise KeyError(f"{rel}: no match for {pat!r}")
    return tuple(to_f(x) for x in m.groups())


def _fw_suite():
    """The firmware full-suite count STATUS.md may call "with memory-error detectors": the newest round's count in the
    record's full-suite row, which must equal the count of the newest round in that row that says it ran
    "Release with ASan + UBSan" (in its own bracket). A newer count without the detectors, or no round with them, fails."""
    rel = "firmware/VERIFICATION.md"
    p = ROBOT / rel
    t = p.read_text() if p.exists() else ""
    row = re.search(r"\n\| Full suite \(`ctest`\) \|[^\n]*", t)
    if not row:
        raise KeyError(f"{rel}: no full-suite (`ctest`) row")
    newest = re.match(r"\n\| Full suite \(`ctest`\) \| (\d+) of (\d+) pass \(", row.group(0))
    asan = re.search(r"(\d+) of (\d+)(?: pass)? \([^()|\n]*?Release with ASan \+ UBSan", row.group(0))
    if not newest or not asan:
        raise KeyError(f"{rel}: full-suite row has no newest count or no round run with ASan + UBSan")
    if newest.groups() != asan.groups():
        raise KeyError(f"{rel}: newest count {newest.group(1)} of {newest.group(2)} is not the count of the newest round run "
                       f"with ASan + UBSan ({asan.group(1)} of {asan.group(2)})")
    return tuple(to_f(x) for x in newest.groups())


def _budgets():
    """Counts of the design check as saved by `budgets.py --save` (design/budgets-report.txt): the check lines are
    indented two spaces ("  [PASS] ..."); the warnings are listed again, indented four, after them."""
    t = (ROBOT / "design" / "budgets-report.txt").read_text()
    return tuple(len(re.findall(r"^  \[%s\] " % k, t, re.M)) for k in ("PASS", "WARN", "FAIL"))


# Figures STATUS.md quotes from the other packages' own records: each must equal what that record says today.
MEASURED += [
    # closing stage 2, last round (2026-12-17): the design line's counts were not read before (505 stayed after 572)
    (r"`budgets\.py`: PASS, (\d+) checks passed, (\d+) known warnings, (\d+) failures", lambda: _budgets(),
     "design budgets.py counts (design/budgets-report.txt)"),
    (r"[Pp]rotocol 2\.1 for revision C; (\d+) tests passed", lambda: _src("protocol/VERIFICATION.md", r"\n(\d+) passed in"),
     "protocol test count (protocol/VERIFICATION.md)"),
    # The firmware record's row is "| Full suite (`ctest`) | N of N pass (<round>, <date>: ...). Round ...: N of N (...)",
    # newest round first: see _fw_suite (closing stage 2, 2026-12-17; last round: the newest round of the row no longer
    # names its build, so the count must also be the count of the newest round that says ASan + UBSan).
    (r"(\d+) of (\d+) tests with memory-error detectors", lambda: _fw_suite(),
     "firmware test count (firmware/VERIFICATION.md)"),
    (r"[Bb]rain lost to seated (%s) ms in simulation" % NUM, lambda: _src("firmware/VERIFICATION.md", r"tall, parked: last heartbeat to seated, motors off: min ([\d,]+) ms"),
     "firmware brain-lost time (firmware/VERIFICATION.md)"),
    (r"revision C, (\d+) tests passed", lambda: _src("brain/VERIFICATION.md", r"<!-- suite-count -->(\d+) passed in"), "brain test count (brain/VERIFICATION.md)"),
    # Integration: the revision C record is integration/VERIFICATION.md section C (its newest table comes first);
    # integration/REPORT.md is still the revision B report (closing stage 2, 2026-12-17: these two rules read it before).
    (r"(\d+) of (\d+) scenarios agree", lambda: _src("integration/VERIFICATION.md", r"\n\| differential test \| (\d+) of (\d+) agree \|"),
     "integration differential scenarios (integration/VERIFICATION.md, section C)"),
    (r"brain lost to seated (%s) / (%s) / (%s) ms" % (NUM, NUM, NUM),
     lambda: _src("integration/VERIFICATION.md", r"\n\| brain lost \(max standing / arcs and spins / tall\) \| passed: ([\d.]+) / ([\d.]+) / ([\d.]+) ms"),
     "integration brain-lost times (integration/VERIFICATION.md, section C)"),
    (r"(\d+) of (\d+) scenario-trials passed", lambda: _src("persona/README.md", r"(\d+) of (\d+) scenario-trials passed"),
     "persona r7 score (persona/README.md)"),
]


def _dp(s):
    s = s.replace(",", "")
    return len(s.split(".")[1]) if "." in s else 0


def check_measured(md, hits):
    bad, n = [], 0
    text = md.read_text()
    for i, (pat, fn, what) in enumerate(MEASURED):
        for m in re.finditer(pat, text):
            n += 1
            hits[i] += 1
            try:
                want = fn()
            except Exception as e:  # a result file or field is missing: that is a failure, not a pass
                bad.append(f"{md.name}: '{m.group(0)}': cannot read {what} ({e})")
                continue
            for s, w in zip(m.groups(), want):
                v = to_f(s.lstrip("+"))
                if abs(v - float(w)) > 0.5 * 10 ** -_dp(s) + 1e-9:
                    bad.append(f"{md.name}: '{m.group(0)}': {what} is {float(w):g} in the result files")
    return bad, n


# Figures the spec (or an older run) still states but the current CAD or simulation results contradict. Each rule is
# live only while its result says so; a line may quote the figure only if it says why (the rule's own words below,
# or a general marker such as "the spec states" or "revision A").
def _safe(fn):
    try:
        return bool(fn())
    except Exception:
        return True   # cannot read the result: keep the rule live


STALE = [
    (r"\b10\.1 mm\b", "reversing worst case 10.1 mm: the simulation's closest approach is lower (P11, P12, P18)",
     lambda: R.sim["cliff"]["summary_mm"]["reversing_worst"] < 10, r"\bP1[128]\b|at rest"),
    (r"\b20\.1 mm\b", "forward worst case 20.1 mm: glancing approaches come closer (P11)",
     lambda: R.claim(f"Revision C: forward at the {_sp('safety_limits.wheels.speed_m_s')} m/s cliff-only cap, every approach angle") < 20.1,
     r"\bP11\b|\bP18\b|at rest|square, 45 and 70"),
    # revision B's depth-fault resting figure 17.5 mm; live only while the spec still states 17.5 as the depth-fault worst
    # case (revision C states 11.9, and 17.5 mm is now the revision C retrace figure)
    (r"\b17\.5 mm\b", "depth-fault worst case 17.5 mm is the resting figure (P18)",
     lambda: g("stability.edge_stop_margin_mm.depth_fault_worst") == 17.5 and R.sim["cliff"]["summary_mm"]["depth_fault_worst"] < 17.5,
     r"\bP1[18]\b|at rest"),
    (r"\b17\.2 mm\b", "turning worst case 17.2 mm is the resting figure for the standing pose only (P11, P18)",
     lambda: R.claim(f"Revision C: turn on the spot at {_sp('safety_limits.wheels.yaw_rate_deg_s')} deg/s, every approach angle") < 17.2,
     r"\bP1[18]\b|at rest"),
    (r"\b14\.0 / 12\.0 / 10\.0\b|\b10\.0 degrees at floor friction 0\.3|slides at 10 degrees|(?:first failure|slides)[^\n]{0,12} 14(?:\.0)? degrees",
     "slope first failure 14 / 12 / 10 deg: held slopes slide lower (P13)",
     lambda: R.sim["lowmu_tilt"]["first_failure"]["0.3"]["deg"] < 10, r"\bP13\b"),
    (r"[Ss]ide[- ]tip[^\n]{0,30}22\.7 degrees sitting", "sitting side tip 22.7 deg is not the worst roller row (P8)",
     lambda: R.side_tip()[0] < R.side_tip()[2], r"\bP8\b"),
    (r"0 collisions|all 15 named poses free|15 of 15 named poses free|350 of 350 positions free|found the range free",
     "the neck and head safe range is not free in the current CAD (P2)",
     lambda: R.keepout_counts()[0] > 0 or R.poses()[0] < R.poses()[1], r"\bP2\b"),
    (r"head pitch -30 to \+35", "head pitch -30 to +35 is the spec's range; the CAD finds it free only in part (P2)",
     lambda: R.h2_free() != R.h2_spec(), r"\bP2\b"),
    (r"6\.5 N (?:at )?impact|impact 6\.5 N", "the 6.5 N knock holds only if the surface is where the sensor says (P15)",
     lambda: R.claim("Knock (rev C profile as written): impact peak in any phase") > 12, r"\bP15\b"),
    (r"\b2\.38\b", "the 2.38 brake margin is on level ground; on a 7 degree slope it falls below 2 (P17)",
     lambda: R.claim("Brake margin (step) facing down the 7 deg") < 2, r"\bP17\b"),
    (r"[Nn]othing fell|stops on the desk in every|stopped on the desk in every|stop(?:s|ped)? on the desk in all",
     "'nothing fell' is true but the edge-gap rules are broken in the model (P11, P12)",
     lambda: R.claim_counts()["safety_disagree"] > 0, r"\bP1[12]\b|rules? (?:is|are) broken|breaks? (?:its|the)"),
    (r"\b22 printed parts", "the print guide now has 21 printed parts (the liner is a sheet)",
     lambda: R.printed_parts() != 22, r"\bwas\b|before the review"),
    (r"keel screws? (?:can be|are) reached|all four keel screws", "the front keel screws cannot be reached in revision B (P1)",
     lambda: R.cad["keel_screw_access"]["status"] != "PASS", r"\bP1\b|cannot"),
]
# Revision B figures that revision C replaced (added at the revision C install). Live while the spec no longer states
# them; a line may quote one only if it says it is the old figure ("revision B", "was").
STALE += [
    (r"\b0\.25 m/s\b", "0.25 m/s was the revision B top speed",
     lambda: g("safety_limits.wheels.speed_floor_confirmed_m_s") != 0.25, r"revision B|\bwas\b"),
    (r"\b65 deg/s\b", "65 deg/s was the revision B turn rate",
     lambda: g("safety_limits.wheels.yaw_rate_deg_s") != 65, r"revision B|\bwas\b"),
    (r"USD 1,360\.84|USD 1,565\b", "USD 1,360.84 / 1,565 were the revision B parts total and first-unit budget",
     lambda: g("price.prototype_bom_usd") != 1360.84, r"revision B|\bwas\b"),
    (r"\b2,505 g\b|\b2\.505 kg\b", "2,505 g was the revision B design mass",
     lambda: g("mass_g_target") != 2505, r"revision B|\bwas\b|revision C: "),
    (r"\b45 ms (?:from )?edge[- ]to[- ]brake|edge[- ]to[- ]brake (?:time )?(?:of |is )?45 ms",
     "45 ms was the revision B edge-to-brake figure; the spec's worst case is now its own field",
     lambda: g("safety_limits.cliff.worst_case_edge_to_brake_ms") != 45, r"revision B|\bwas\b|even|sampling"),
    (r"\b1,283 ms\b", "1,283 ms was the revision B reflex-sit budget",
     lambda: g("safety_limits.brain_heartbeat.sit_budget_ms.total") != 1283, r"revision B|\bwas\b"),
]
STALE_OK = re.compile(r"spec (?:still )?(?:states|says|gives)|the spec's|[Rr]evision A|superseded|before the review", re.I)


def check_table(md):
    bad, n = [], 0
    for fname, row, expect in TABLE:
        if md.name != fname:
            continue
        for line in md.read_text().splitlines():
            if re.match(row, line):
                cells = [c.strip().strip("*") for c in line.strip().strip("|").split("|")[1:]]
                vals = expect()
                for cell, want in zip(cells, vals):
                    m = re.match(r"(%s)" % NUM, cell)
                    if not m:
                        continue
                    n += 1
                    if not close(to_f(m.group(1)), float(want)):
                        bad.append(f"{md.name}: table row '{row}' cell '{cell}' != spec {want}")
    return bad, n


LIVE_STALE = [(pat, why, ok) for pat, why, live, ok in STALE if _safe(live)]


def check_stale(md):
    bad = []
    for i, line in enumerate(md.read_text().splitlines(), 1):
        # the reason must be in the same sentence or table cell as the figure, not anywhere on a long line
        for seg in re.split(r"(?<=[.;:])\s+(?=[A-Z*(])|\s\|\s", line):
            for pat, why, ok in LIVE_STALE:
                if re.search(pat, seg) and not STALE_OK.search(seg) and not re.search(ok, seg, re.I):
                    bad.append(f"{md.name}:{i}: superseded figure without saying so: {why}")
    return bad


def check_key(md):
    bad, n = [], 0
    text = md.read_text()
    for pat, allowed, conv in KEY:
        vals = allowed()
        if vals is None:
            continue
        for m in re.finditer(pat, text):
            n += 1
            v = to_f(next(x for x in m.groups() if x))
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


# ---------------------------------------------------------------------------------------------------------------
# 7. Founder decisions (added at the revision C install): FOUNDER_DECISIONS.md lists every spec open decision once,
#    with the spec's decide-by date, and the same safe answer as design/rev-c/FOUNDER_DECISIONS.md.
# ---------------------------------------------------------------------------------------------------------------
DECISIONS_PAGE = ROBOT / "design" / "rev-c" / "FOUNDER_DECISIONS.md"


def _glance(path):
    """Rows of the first table after a '## ... at a glance' heading: {number: (question, safe answer, decide by)}."""
    rows, on = {}, False
    for line in path.read_text().splitlines():
        if re.match(r"##+ .*[Aa]t a glance", line):
            on = True
            continue
        if on and line.startswith("## "):
            break
        m = re.match(r"\| (\d+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|\s*$", line) if on else None
        if m:
            rows[int(m.group(1))] = tuple(x.strip() for x in m.groups()[1:])
    return rows


def check_decisions():
    bad, n = [], 0
    doc = HERE / "FOUNDER_DECISIONS.md"
    spec_by = {}
    for i, text in enumerate(SPEC["open_decisions"], 1):
        m = re.search(r"\[Decide (?:by )?(.+?)(?: \(|\. Owner)", text)   # "[Decide by week 3 (...)" or "[Decide before the ..."
        spec_by[i] = m.group(1).strip() if m else None
    if not doc.exists():
        return ["FOUNDER_DECISIONS.md missing"], 0
    if not DECISIONS_PAGE.exists():
        return [f"{DECISIONS_PAGE.relative_to(ROBOT)} missing: cannot compare the safe answers"], 0
    mine, page = _glance(doc), _glance(DECISIONS_PAGE)
    text = doc.read_text()
    if set(mine) != set(spec_by):
        bad.append(f"FOUNDER_DECISIONS.md 'At a glance' lists {sorted(mine)}, the spec has 1-{len(spec_by)}")
    if "already built" not in text:
        bad.append("FOUNDER_DECISIONS.md does not say the safe answers are already built")
    for k in sorted(spec_by):
        n += 1
        if k not in mine:
            continue
        q, safe, by = mine[k]
        if spec_by[k] is None or by.lower() != spec_by[k].lower():
            bad.append(f"FOUNDER_DECISIONS.md decision {k}: decide by '{by}', spec says '{spec_by[k]}'")
        if k not in page or safe != page[k][1]:
            bad.append(f"FOUNDER_DECISIONS.md decision {k}: safe answer '{safe}' differs from {DECISIONS_PAGE.name}")
        if not re.search(r"^### %d\. " % k, text, re.M):
            bad.append(f"FOUNDER_DECISIONS.md decision {k}: no section '### {k}. ...'")
    return bad, n


def main():
    docs = sorted(p for p in HERE.glob("*.md"))
    total = {"spec": 0, "source": 0, "derived": 0, "spec/source": 0, "FAIL": 0}
    fails, link_bad, text_issues, key_bad, key_n = [], [], [], [], [0]
    meas_bad, meas_n, meas_hits = [], [0], [0] * len(MEASURED)
    print(f"spec numbers indexed: {len(SPEC_NUMS)}; source numbers: {len(SRC_NUMS)}; derived: {len(DERIVED)}")
    for name in R.missing:
        meas_bad.append(f"result file missing: {name} (run the cad, drawings and sim packages first)")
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
        tb, tn = ([], 0) if md.name in SKIP_FIGURES else check_table(md)
        key_bad.extend(kb + tb)
        key_n[0] += kn + tn
        if md.name not in SKIP_FIGURES and md.name not in ("SPEC_ISSUES.md",):
            text_issues += check_stale(md)
            mb, mn = check_measured(md, meas_hits)
            meas_bad.extend(mb)
            meas_n[0] += mn
        print(f"{md.name:28} figures {len(res):4}  spec {c['spec']:4}  source {c['source']:3}  "
              f"derived {c['derived']:3}  FAIL {c['FAIL']:2}  links-to-sibling-not-present {len(sib)}  bad-links {len(bad)}")
    print(f"TOTAL figures: {sum(total.values())}  " + "  ".join(f"{k} {v}" for k, v in total.items()))
    print(f"labelled key figures checked against named spec fields: {key_n[0]}, mismatches {len(key_bad)}")
    # every measured-figure rule must find its figure somewhere, or the check has gone dead (a document was reworded)
    for i, hit in enumerate(meas_hits):
        if not hit:
            meas_bad.append(f"no document quotes the {MEASURED[i][2]} figure any more: rule {i} never matched (reword it or update MEASURED)")
    # STATUS.md quotes this checker's own counts: they must be this run's counts
    st = (HERE / "STATUS.md").read_text() if (HERE / "STATUS.md").exists() else ""
    m = re.search(r"`check_docs.py`: PASS\. ([\d,]+) figures[^|\n]*?, ([\d,]+) labelled figures[^|\n]*?, ([\d,]+) figures against the 3D model, simulation and package records", st)
    run = (sum(total.values()), key_n[0], meas_n[0])
    if not m:
        meas_bad.append("STATUS.md does not quote this checker's counts in the expected form")
    elif tuple(to_f(x) for x in m.groups()) != run:
        meas_bad.append(f"STATUS.md quotes check_docs counts {m.groups()}, this run gives {run}")
    print(f"measured figures checked against the CAD, drawings, simulation and package records: {meas_n[0]}, mismatches {len(meas_bad)}")
    dec_bad, dec_n = check_decisions()
    print(f"founder decisions checked against the spec and the revision C decisions page: {dec_n}, mismatches {len(dec_bad)}")
    for f in dec_bad:
        print("FAIL decision:", f)
    for f in meas_bad:
        print("FAIL measured figure:", f)
    for f in key_bad:
        print("FAIL key figure:", f)
    for f in fails:
        print("FAIL figure:", f)
    for b in link_bad:
        print("FAIL link:", b)
    for t in text_issues:
        print("FAIL text:", t)
    ok = not fails and not link_bad and not text_issues and not key_bad and not meas_bad and not dec_bad
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
